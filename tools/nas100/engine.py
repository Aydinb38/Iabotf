#!/usr/bin/env python3
"""Moteur de backtest M1 du Nasdaq 100 (recherche) — même modèle d'exécution que l'Expert Advisor.

Modèle (docs/nas100/SPEC.md §3) :
  * décision à la CLÔTURE d'une bougie M1, ordre au marché à l'OUVERTURE suivante ;
  * achat au cours vendeur (acheteur + écart de la minute) + glissement ; vente au cours acheteur - glissement ;
  * stop de protection chez le courtier : long touché si plus bas <= stop, short si plus haut + écart >= stop ;
    exécution au stop (ou à l'ouverture si elle le dépasse) avec glissement de stop ;
  * objectif : long si plus haut >= objectif, short si plus bas + écart <= objectif ; stop d'abord si les deux dans la même bougie ;
  * tout est soldé à l'ouverture de la bougie `t_exit` (avant la clôture au comptant).

Chaque évaluation passée par `run()` avec journal=True est ajoutée à research/nas100/essais.csv (compte des essais du DSR).
"""
import json
import os
import time
import numpy as np
import pandas as pd
from numba import njit
from nasdata import load_days, M_OPEN, M_CLOSE, ROOT

BP = 1e4
ESSAIS = os.path.join(ROOT, "research", "nas100", "essais.csv")


# ----------------------------------------------------------------------------------------------- préparation
class Prep:
    """Tableaux de séance [jour, 390] + grandeurs connues à l'ouverture du jour."""

    def __init__(self, D, nlook=14, cost="hist", spread_bp=0.65):
        s = slice(M_OPEN, M_CLOSE)
        self.dates = D.dates
        self.year = D.year
        self.dow = D.dow
        self.o, self.h, self.l, self.c = (np.ascontiguousarray(a[:, s]) for a in (D.o, D.h, D.l, D.c))
        self.sp_hist = np.ascontiguousarray(D.sp[:, s])
        self.okb = np.ascontiguousarray(D.ok[:, s])                  # bougie M1 réellement cotée
        self.full = D.full
        self.kind = D.kind
        self.tradable = "cal"                                        # "cal" = calendrier (causal) ; "full" = séance complète (a posteriori)
        self.O = self.o[:, 0].copy()
        Cl = self.c[:, -1]
        n = len(self.O)
        # clôture de la dernière séance complète précédente
        self.PC = np.full(n, np.nan)
        last = np.nan
        for i in range(n):
            self.PC[i] = last
            if self.full[i]:
                last = Cl[i]
        self.set_nlook(nlook)
        self.set_cost(cost, spread_bp)

    def set_nlook(self, nlook):
        """Bruit sig[j, m] = moyenne, sur les nlook séances COMPLÈTES précédant le jour j, de |clôture(m)/ouverture - 1|."""
        idx = np.where(self.full)[0]
        nfull_before = np.concatenate(([0], np.cumsum(self.full)[:-1]))          # séances complètes strictement avant j

        def rolling(move_rows):
            cs = np.vstack([np.zeros((1, move_rows.shape[1])), np.cumsum(move_rows, axis=0)])
            out = np.full((len(self.O), move_rows.shape[1]), np.nan)
            okj = nfull_before >= nlook
            k = nfull_before[okj]
            out[okj] = (cs[k] - cs[k - nlook]) / nlook
            return out

        move = np.abs(self.c / self.O[:, None] - 1)
        sig = rolling(move[idx])
        self.nlook = nlook
        self.sig = sig
        movepc = np.abs(self.c / self.PC[:, None] - 1)                 # mouvement depuis la clôture de veille (écart d'ouverture inclus)
        mp = movepc[idx]
        mp = np.where(np.isnan(mp), 0.0, mp)                           # 1re séance complète : pas de veille (négligeable)
        self.sigpc = rolling(mp)
        self.gap = self.O / self.PC - 1
        self.dv = sig[:, -1].copy()                                    # mouvement typique ouverture -> clôture
        dvs = pd.Series(self.dv).ffill()
        self.volreg = (dvs / dvs.rolling(250, min_periods=120).median()).values   # régime de volatilité (1 = normal)
        self.avg = np.cumsum((self.h + self.l + self.c) / 3, axis=1) / np.arange(1, self.c.shape[1] + 1)[None, :]
        self.set_tradable(self.tradable)

    def set_tradable(self, mode="cal"):
        """cal : jour négociable = séance normale d'après le calendrier (connu à l'avance, comme l'EA).
        full : ancienne définition (séance complète constatée après coup) — gardée pour mesurer l'écart."""
        self.tradable = mode
        base = (self.kind == 0) if mode == "cal" else self.full
        self.ok = base & ~np.isnan(self.PC) & ~np.isnan(self.dv) & ~np.isnan(self.O)

    def set_cost(self, cost="hist", spread_bp=0.65):
        """hist : écart réel du flux en points. rel : écart = spread_bp du prix (structure de coût actuelle transposée)."""
        self.cost = cost
        self.spread_bp = spread_bp
        self.sp = self.sp_hist if cost == "hist" else self.c * (spread_bp / BP)


def load_prep(start=None, end=None, nlook=14, cost="hist", spread_bp=0.65, name="cfd", unlock_holdout=False):
    return Prep(load_days(name, start, end, unlock_holdout), nlook, cost, spread_bp)


# ----------------------------------------------------------------------------------------------- noyau
@njit(cache=True)
def _kernel(o, h, l, c, okb, sp, hi0a, lo0a, sig, avg, sldp, tpp, daymask, sidemask,
            k_in, k_out, P_in, P_out, t_first, t_last, t_exit, trail, max_tr, allow_rev, off,
            side, slip_pts, slip_rel, sslip_pts, sslip_rel, sp_mult, xlag):
    n, T = c.shape
    cap = n * max(max_tr, 1) + 8
    out = np.zeros((cap, 9))            # jour, t_entrée, t_sortie, sens, prix entrée, prix sortie, dist. stop, raison, écart payé
    nt = 0
    for d in range(n):
        if not daymask[d]:
            continue
        hi0 = hi0a[d]
        lo0 = lo0a[d]
        sd = sidemask[d]
        pos = 0
        ent = 0.0
        stop = 0.0
        tp = 0.0
        sld = 0.0
        t_in = 0
        ntr = 0
        pend = 0            # 0 rien, 2 = sortie en attente
        want = 0            # entrée en attente (+1 / -1)
        pend_t = 0          # bougie d'exécution de la sortie en attente
        want_t = 0          # bougie d'exécution de l'entrée en attente
        spc = 0.0
        for t in range(T):
            spt = sp[d, t] * sp_mult
            # ---- exécution des ordres en attente à l'ouverture de la bougie t
            if pos != 0 and ((pend == 2 and t >= pend_t) or t >= t_exit):
                px = o[d, t] - slip_pts - slip_rel * o[d, t] if pos > 0 else o[d, t] + spt + slip_pts + slip_rel * o[d, t]
                out[nt, 0] = d; out[nt, 1] = t_in; out[nt, 2] = t; out[nt, 3] = pos; out[nt, 4] = ent; out[nt, 5] = px
                out[nt, 6] = sld; out[nt, 7] = 1.0 if t >= t_exit else 2.0; out[nt, 8] = spc + (spt if pos < 0 else 0.0)
                nt += 1
                pos = 0
            if pend == 2 and (t >= pend_t or pos == 0):
                pend = 0
            if t >= t_exit:
                break
            if want != 0 and t >= want_t and pos == 0:
                if want > 0:
                    ent = o[d, t] + spt + slip_pts + slip_rel * o[d, t]
                    sld = sldp[d]
                    stop = ent - sld
                    tp = ent + tpp[d] if tpp[d] > 0 else 0.0
                    spc = spt
                else:
                    ent = o[d, t] - slip_pts - slip_rel * o[d, t]
                    sld = sldp[d]
                    stop = ent + sld
                    tp = ent - tpp[d] if tpp[d] > 0 else 0.0
                    spc = 0.0
                pos = want
                t_in = t
                ntr += 1
            if want != 0 and t >= want_t:
                want = 0
            # ---- stop / objectif dans la bougie t
            if pos > 0:
                if l[d, t] <= stop:
                    px = min(stop, o[d, t]) - sslip_pts - sslip_rel * o[d, t]
                    out[nt, 0] = d; out[nt, 1] = t_in; out[nt, 2] = t; out[nt, 3] = pos; out[nt, 4] = ent; out[nt, 5] = px
                    out[nt, 6] = sld; out[nt, 7] = 3.0; out[nt, 8] = spc
                    nt += 1
                    pos = 0
                elif tp > 0.0 and h[d, t] >= tp:
                    out[nt, 0] = d; out[nt, 1] = t_in; out[nt, 2] = t; out[nt, 3] = pos; out[nt, 4] = ent; out[nt, 5] = tp
                    out[nt, 6] = sld; out[nt, 7] = 4.0; out[nt, 8] = spc
                    nt += 1
                    pos = 0
            elif pos < 0:
                if h[d, t] + spt >= stop:
                    px = max(stop, o[d, t] + spt) + sslip_pts + sslip_rel * o[d, t]
                    out[nt, 0] = d; out[nt, 1] = t_in; out[nt, 2] = t; out[nt, 3] = pos; out[nt, 4] = ent; out[nt, 5] = px
                    out[nt, 6] = sld; out[nt, 7] = 3.0; out[nt, 8] = spc + spt
                    nt += 1
                    pos = 0
                elif tp > 0.0 and l[d, t] + spt <= tp:
                    out[nt, 0] = d; out[nt, 1] = t_in; out[nt, 2] = t; out[nt, 3] = pos; out[nt, 4] = ent; out[nt, 5] = tp
                    out[nt, 6] = sld; out[nt, 7] = 4.0; out[nt, 8] = spc + spt
                    nt += 1
                    pos = 0
            # ---- décisions à la clôture de la bougie t (exécutées à l'ouverture de t+1)
            tt = t + 1                               # minutes écoulées depuis 09:30 à la clôture de la bougie
            cl = c[d, t]
            ub = hi0 * (1.0 + k_in * sig[d, t])
            lb = lo0 * (1.0 - k_in * sig[d, t])
            if pos != 0 and trail > 0 and (tt - off) % P_out == 0:
                ubx = hi0 * (1.0 + k_out * sig[d, t])
                lbx = lo0 * (1.0 - k_out * sig[d, t])
                if pos > 0:
                    lvl = ubx if trail == 1 else (max(ubx, avg[d, t]) if trail == 2 else avg[d, t])
                    if cl < lvl:
                        pend = 2
                        pend_t = t + 1 + xlag
                else:
                    lvl = lbx if trail == 1 else (min(lbx, avg[d, t]) if trail == 2 else avg[d, t])
                    if cl > lvl:
                        pend = 2
                        pend_t = t + 1 + xlag
            if (pos == 0 or (pend == 2 and allow_rev)) and ntr < max_tr and (tt - off) % P_in == 0 and tt >= t_first and tt <= t_last \
                    and okb[d, t] and t + 1 < T and okb[d, t + 1] and want == 0:
                if cl > ub and side >= 0 and sd >= 0 and not (pos > 0):
                    want = 1
                    want_t = t + 1 + xlag
                elif cl < lb and side <= 0 and sd <= 0 and not (pos < 0):
                    want = -1
                    want_t = t + 1 + xlag
            if pos != 0 and want != 0 and pend != 2:
                want = 0
    return out[:nt]


DEFAULTS = dict(k_in=1.0, k_out=1.0, P_in=30, P_out=30, t_first=30, t_last=360, t_exit=389, trail=2, sl_mult=1.0, tp_mult=0.0,
                max_tr=3, allow_rev=1, side=0, slip_pts=0.25, slip_rel=0.0, sslip_pts=0.5, sslip_rel=0.0, sp_mult=1.0,
                vol_min=0.0, vol_max=99.0, anchor="pub", gap_min=-1.0, gap_mode=1, gap_max=99.0, off=0, xlag=0)


def trades_frame(P, raw):
    t = pd.DataFrame(raw, columns=["day", "t_in", "t_out", "dir", "entry", "exit", "sld", "reason", "sp_paid"])
    t["day"] = t["day"].astype(int)
    t["date"] = P.dates[t["day"].values]
    t["year"] = P.year[t["day"].values]
    t["ret"] = t["dir"] * (t["exit"] - t["entry"]) / t["entry"]           # rendement net du trade (fraction du prix)
    t["R"] = t["dir"] * (t["exit"] - t["entry"]) / t["sld"]                # multiple du risque initial
    t["dur"] = t["t_out"] - t["t_in"]
    return t


def stats(t, ndays=None, label=""):
    """Statistiques d'une liste de trades (rendements nets en fraction du prix et en R)."""
    if len(t) == 0:
        return dict(label=label, n=0, pf=np.nan, avg_bp=np.nan, t=np.nan, win=np.nan, avg_R=np.nan, sharpe=np.nan, tr_per_day=0.0)
    r = t["ret"].values
    R = t["R"].values
    gp = r[r > 0].sum()
    gl = -r[r < 0].sum()
    dR = t.groupby("day")["R"].sum()
    nd = ndays if ndays else dR.shape[0]
    full = np.zeros(nd)
    full[:len(dR)] = dR.values                                  # jours sans trade = 0
    sharpe = full.mean() / full.std(ddof=1) * np.sqrt(252) if full.std() > 0 else np.nan
    return dict(label=label, n=len(t), pf=gp / gl if gl > 0 else np.inf, avg_bp=r.mean() * BP,
                t=r.mean() / r.std(ddof=1) * np.sqrt(len(r)) if len(r) > 2 else np.nan,
                win=100 * (r > 0).mean(), avg_R=R.mean(), pf_R=R[R > 0].sum() / max(-R[R < 0].sum(), 1e-12),
                sharpe=sharpe, tr_per_day=len(t) / nd, dur=t["dur"].mean())


def run(P, journal=True, cand="C1", note="", side_override=None, **kw):
    """side_override : tableau [jour] de sens imposés (+1 / -1 / 2 = pas de trade), pour les contrôles par tirage au hasard."""
    p = dict(DEFAULTS)
    p.update(kw)
    mask = P.ok & (P.volreg >= p["vol_min"]) & (P.volreg <= p["vol_max"]) if (p["vol_min"] > 0 or p["vol_max"] < 99) else P.ok.copy()
    if p["anchor"] == "pub":            # règle publiée : bande autour de max/min(ouverture, clôture veille), bruit depuis l'ouverture
        hi0, lo0, sig = np.fmax(P.O, P.PC), np.fmin(P.O, P.PC), P.sig
    elif p["anchor"] == "pc":           # bande autour de la clôture de veille, bruit mesuré depuis la veille (écart inclus)
        hi0, lo0, sig = P.PC, P.PC, P.sigpc
    else:                               # bande autour de l'ouverture seule
        hi0, lo0, sig = P.O, P.O, P.sig
    sidemask = np.zeros(len(P.O))
    if p["gap_min"] >= 0:               # ne trader que dans le sens de l'écart d'ouverture (>= gap_min mouvements typiques)
        g = P.gap / P.dv
        sidemask = np.where(g >= p["gap_min"], 1.0, np.where(g <= -p["gap_min"], -1.0, 2.0 if p["gap_mode"] == 1 else 0.0))
        sidemask = np.where(np.isnan(g) | (np.abs(g) > p["gap_max"]), 2.0, sidemask)
        mask = mask & (sidemask != 2.0)
    if side_override is not None:
        sidemask = np.asarray(side_override, dtype=np.float64)
        mask = (P.ok & (sidemask != 2.0))
    sldp = p["sl_mult"] * P.dv * P.O
    tpp = p["tp_mult"] * P.dv * P.O
    raw = _kernel(P.o, P.h, P.l, P.c, P.okb, P.sp, np.ascontiguousarray(hi0), np.ascontiguousarray(lo0), sig, P.avg, sldp, tpp, mask, sidemask,
                  p["k_in"], p["k_out"], p["P_in"], p["P_out"], p["t_first"], p["t_last"], p["t_exit"], p["trail"],
                  p["max_tr"], p["allow_rev"], p["off"], p["side"], p["slip_pts"], p["slip_rel"], p["sslip_pts"],
                  p["sslip_rel"], p["sp_mult"], p["xlag"])
    t = trades_frame(P, raw)
    s = stats(t, ndays=int(P.ok.sum()))
    if journal:
        log_trial(cand, p, P, s, note)
    return t, s


def log_trial(cand, p, P, s, note=""):
    os.makedirs(os.path.dirname(ESSAIS), exist_ok=True)
    new = not os.path.exists(ESSAIS)
    with open(ESSAIS, "a") as f:
        if new:
            f.write("horodatage;candidat;periode;cout;nlook;params;n;pf;avg_bp;t;sharpe_R;note\n")
        diff = {k: v for k, v in p.items() if DEFAULTS.get(k) != v}
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')};{cand};{P.dates[0].date()}>{P.dates[-1].date()};{P.cost}"
                f"{'' if P.cost == 'hist' else P.spread_bp};{P.nlook};{json.dumps(diff, sort_keys=True)};{s['n']};"
                f"{s['pf']:.4f};{s['avg_bp']:.3f};{s['t']:.3f};{s['sharpe']:.4f};{note}\n")


def n_trials():
    return sum(1 for _ in open(ESSAIS)) - 1 if os.path.exists(ESSAIS) else 0


def fmt(s):
    return (f"n={s['n']:5d} ({s['tr_per_day']:.2f}/j)  PF={s['pf']:.2f}  moy={s['avg_bp']:+6.2f} pb  t={s['t']:+5.2f}  "
            f"gagnants={s['win']:4.1f}%  R moy={s['avg_R']:+.3f}  Sharpe(R/jour)={s['sharpe']:+.2f}  durée={s.get('dur', 0):.0f} min")


def by_year(t):
    g = t.groupby("year")
    return "  ".join(f"{y}:{v['ret'].sum() * 100:+.1f}%/{len(v)}" for y, v in g)


if __name__ == "__main__":
    P = load_prep("2011-01-01", "2019-01-01")
    t, s = run(P, journal=False)
    print("réplique règles publiées (k=1, 30 min, suiveur max(bande, moyenne)), coûts historiques :")
    print(" ", fmt(s))
    print(" ", by_year(t))
    P.set_cost("rel", 0.65)
    t, s = run(P, journal=False, slip_pts=0.0, slip_rel=0.1e-4, sslip_pts=0.0, sslip_rel=0.2e-4)
    print("même règle, structure de coût actuelle (écart 0,65 pb + glissement 0,1 pb) :")
    print(" ", fmt(s))
    print(" ", by_year(t))
