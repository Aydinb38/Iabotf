#!/usr/bin/env python3
"""Rejeu de la règle C1G sur les cotations réelles tick par tick (cours acheteur / vendeur horodatés à la milliseconde).

Les décisions restent celles du robot (clôtures M1, contrôles toutes les 30 minutes) ; seule l'exécution change :
  * ordre au marché exécuté au premier tick reçu `latence` secondes après l'heure de décision, au cours vendeur (achat)
    ou acheteur (vente) réellement cotés ;
  * stop de protection : premier tick où le cours acheteur (position longue) ou vendeur (courte) franchit le stop,
    exécution au cours de ce tick (le glissement réel du stop est donc inclus) ;
  * objectif : exécuté à son prix dès que le cours l'atteint.
Aucun coût modélisé : l'écart et les sauts de cours sont ceux du flux. Sert à vérifier le modèle de coût du moteur M1
et à mesurer la sensibilité au délai d'exécution.

usage: tick_replay.py [--start 2021-06-01] [--end 2025-07-01] [--lat 0,0.3,1,3,10,60] [--json sortie.json]
"""
import argparse
import glob
import json
import os
import numpy as np
import pandas as pd
from nasdata import ROOT, HOLDOUT_START, holdout_opened
from engine import load_prep, run
from wf import simulate_all, walk, kw_of, GRID, FIXED

TICKS = os.path.join(ROOT, "data", "raw", "ustech-ticks")


def month_days(y, m):
    """Ticks de séance (09:30-16:00 New York) du mois, par jour : {date: (secondes depuis 09:30, bid, ask)}."""
    files = sorted(glob.glob(os.path.join(TICKS, f"year={y}", f"month={m:02d}", "*.parquet")))
    if not files:
        return {}
    t = pd.concat([pd.read_parquet(f, columns=["timestamp", "bid_price", "ask_price"]) for f in files], ignore_index=True)
    t = t[(t.bid_price > 0) & (t.ask_price >= t.bid_price)].sort_values("timestamp", kind="stable")
    ny = t.timestamp.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    sec = (ny.dt.hour * 3600 + ny.dt.minute * 60 + ny.dt.second + ny.dt.microsecond / 1e6 - 9.5 * 3600).values
    keep = (sec >= 0) & (sec < 6.5 * 3600)
    day = ny.dt.normalize().values[keep]
    sec, bid, ask = sec[keep], t.bid_price.values[keep], t.ask_price.values[keep]
    out = {}
    if len(day) == 0:
        return out
    cut = np.flatnonzero(day[1:] != day[:-1]) + 1
    for a, b in zip(np.r_[0, cut], np.r_[cut, len(day)]):
        out[pd.Timestamp(day[a])] = (sec[a:b], bid[a:b], ask[a:b])
    return out


def replay_day(sec, bid, ask, O, sig, avg, c, okb, side, sld, tpd, k, max_tr, lat, t_last=330, t_exit=385, antic=0.0):
    """Une journée, un jeu de paramètres. Renvoie la liste (t_entrée s, t_sortie s, sens, entrée, sortie, raison).
    antic < 0 : la décision est prise |antic| secondes AVANT l'heure de contrôle, sur le dernier cours acheteur connu à cet
    instant (au lieu de la clôture M1), puis exécutée `lat` secondes plus tard."""
    trades = []
    n = len(sec)
    pos, ent, stop, tp, t_in = 0, 0.0, 0.0, 0.0, 0.0
    ntr = 0
    i_from = 0                               # premier tick non encore examiné pour le stop / l'objectif

    def scan(i0, i1):
        """Stop / objectif entre les ticks i0 (inclus) et i1 (exclu). Renvoie (indice, prix, raison) ou None."""
        if i1 <= i0:
            return None
        if pos > 0:
            hs = np.flatnonzero(bid[i0:i1] <= stop)
            ht = np.flatnonzero(bid[i0:i1] >= tp) if tp > 0 else hs[:0]
        else:
            hs = np.flatnonzero(ask[i0:i1] >= stop)
            ht = np.flatnonzero(ask[i0:i1] <= tp) if tp > 0 else hs[:0]
        js = hs[0] if len(hs) else 1 << 60
        jt = ht[0] if len(ht) else 1 << 60
        if js == jt == 1 << 60:
            return None
        if js <= jt:
            j = i0 + js
            return j, (bid[j] if pos > 0 else ask[j]), 3
        return i0 + jt, tp, 4

    checks = list(range(30, 361, 30)) + [t_exit]
    for tt in checks:
        T = tt * 60.0 + antic
        i_dec = int(np.searchsorted(sec, T, side="left"))            # premier tick à partir de l'heure de décision
        i_exe = int(np.searchsorted(sec, T + lat, side="left"))      # premier tick exécutable
        if pos != 0:
            hit = scan(i_from, i_dec)
            if hit:
                trades.append((t_in, sec[hit[0]], pos, ent, hit[1], hit[2]))
                pos = 0
            i_from = i_dec
        if tt == t_exit:
            if pos != 0:
                hit = scan(i_from, i_exe)
                if hit:
                    trades.append((t_in, sec[hit[0]], pos, ent, hit[1], hit[2]))
                elif i_exe < n:
                    trades.append((t_in, sec[i_exe], pos, ent, bid[i_exe] if pos > 0 else ask[i_exe], 1))
                else:                                                  # plus aucun tick : dernier cours connu
                    trades.append((t_in, sec[-1], pos, ent, bid[-1] if pos > 0 else ask[-1], 1))
                pos = 0
            break
        t = tt - 1
        cl = c[t]
        av = avg[t]
        if antic < 0:                                                  # décision anticipée : dernier cours connu, bougie en cours
            if i_dec == 0:
                continue
            cl = bid[i_dec - 1]
            av = (avg[t - 1] * t + cl) / (t + 1)
        ub = O * (1.0 + k * sig[t])
        lb = O * (1.0 - k * sig[t])
        want_exit = False
        if pos > 0 and cl < max(ub, av):
            want_exit = True
        elif pos < 0 and cl > min(lb, av):
            want_exit = True
        want = 0
        if pos == 0 and ntr < max_tr and tt <= t_last and okb[t] and (okb[t + 1] or antic < 0):
            if cl > ub and side > 0:
                want = 1
            elif cl < lb and side < 0:
                want = -1
        if want_exit:
            hit = scan(i_from, i_exe)                                  # le stop peut être touché pendant le délai
            if hit:
                trades.append((t_in, sec[hit[0]], pos, ent, hit[1], hit[2]))
            elif i_exe < n:
                trades.append((t_in, sec[i_exe], pos, ent, bid[i_exe] if pos > 0 else ask[i_exe], 2))
            else:
                trades.append((t_in, sec[-1], pos, ent, bid[-1] if pos > 0 else ask[-1], 2))
            pos = 0
            i_from = i_exe
        if want != 0 and i_exe < n and sec[i_exe] < T + lat + 60.0:    # pas d'entrée si aucune cotation dans la minute
            pos = want
            ent = ask[i_exe] if want > 0 else bid[i_exe]
            stop = ent - sld if want > 0 else ent + sld
            tp = (ent + tpd if want > 0 else ent - tpd) if tpd > 0 else 0.0
            t_in = sec[i_exe]
            ntr += 1
            i_from = i_exe + 1
    return trades


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2021-06-01")
    ap.add_argument("--end", default="2025-07-01")
    ap.add_argument("--lat", default="0,0.3,1,3,10,60")
    ap.add_argument("--antic", default="0", help="décisions anticipées (secondes, négatif), ex. 0,-2,-5")
    ap.add_argument("--json", default=None)
    ap.add_argument("--unlock-holdout", action="store_true")
    ap.add_argument("--trades-csv", default=os.path.join(ROOT, "reports", "nas100", "ticks_rejeu_trades.csv"),
                    help="liste des trades rejoués (première combinaison décision / délai)")
    a = ap.parse_args()
    DEFAULT_CSV = os.path.join(ROOT, "reports", "nas100", "ticks_rejeu_trades.csv")
    if pd.Timestamp(a.end) > HOLDOUT_START and not a.unlock_holdout:
        raise SystemExit("fin dans le holdout : --unlock-holdout requis (test final unique)")
    if a.unlock_holdout:
        # période de réserve : seulement après holdout.py (le chargeur de données le vérifie), et jamais en écrasant les
        # fichiers publiés de la période de décision
        if not holdout_opened():
            raise SystemExit("refus : la période de réserve ne s'ouvre que par tools/nas100/holdout.py --unlock-holdout")
        if not a.json or os.path.abspath(a.trades_csv) == os.path.abspath(DEFAULT_CSV):
            raise SystemExit("refus : avec --unlock-holdout, donner --json et --trades-csv vers de NOUVEAUX fichiers "
                             "(les fichiers publiés de la période de décision ne doivent pas être écrasés)")
        for f in (a.json, a.trades_csv):
            if os.path.exists(f):
                raise SystemExit(f"refus : {f} existe déjà (le rejeu de la réserve ne se fait qu'une fois)")
    lats = [(float(x), float(y)) for y in a.antic.split(",") for x in a.lat.split(",")]
    d0, d1 = pd.Timestamp(a.start), pd.Timestamp(a.end)

    # sélection de la marche avant de base (coût réel du flux)
    combos, res, dates = simulate_all("hist", a.end, journal=False, unlock=a.unlock_holdout)
    tab, oos = walk(combos, res, dates, last=a.end)
    wins = [(pd.Timestamp(w.oos), min(pd.Timestamp(w.oos) + pd.DateOffset(months=6), d1), (w.k, w.sl, int(w.nlook), w.tp, int(w.max_tr)))
            for _, w in tab.iterrows() if pd.Timestamp(w.oos) + pd.DateOffset(months=6) > d0]
    P = {nl: load_prep("2011-01-01", a.end, nlook=nl, cost="hist", unlock_holdout=a.unlock_holdout) for nl in GRID["nlook"]}
    P0 = P[14]
    didx = {d: i for i, d in enumerate(P0.dates)}

    def combo_of(day):
        for w0, w1, c in wins:
            if w0 <= day < w1:
                return c
        return None

    rows = {L: [] for L in lats}
    months = pd.period_range(d0, d1 - pd.Timedelta(days=1), freq="M")
    nd = 0
    for pm in months:
        days = month_days(pm.year, pm.month)
        for day in sorted(days):
            if not (d0 <= day < d1) or day not in didx:
                continue
            c = combo_of(day)
            if c is None:
                continue
            k, sl, nl, tpm, mtr = c
            Pn = P[nl]
            i = didx[day]
            if not Pn.ok[i]:
                continue
            g = Pn.gap[i] / Pn.dv[i]
            side = 1 if g >= FIXED["gap_min"] else (-1 if g <= -FIXED["gap_min"] else 0)
            if side == 0:
                continue
            sec, bid, ask = days[day]
            nd += 1
            for L in lats:
                for tr in replay_day(sec, bid, ask, Pn.O[i], Pn.sig[i], Pn.avg[i], Pn.c[i], Pn.okb[i], side,
                                     sl * Pn.dv[i] * Pn.O[i], tpm * Pn.dv[i] * Pn.O[i], k, mtr, L[0], antic=L[1]):
                    rows[L].append((day, *tr, sl * Pn.dv[i] * Pn.O[i]))
        print(f"  {pm} : {nd} jours rejoués", flush=True)

    eng = oos[(oos.date >= d0) & (oos.date < d1)]
    eng = eng[eng.date.isin(set(d for d in P0.dates if any(True for _ in [0])))]

    def stat(r, R, lab):
        r, R = np.asarray(r), np.asarray(R)
        return dict(label=lab, n=len(r), pf=float(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-12)), bp=float(r.mean() * 1e4),
                    t=float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), win=float(100 * (r > 0).mean()), sumR=float(R.sum()))

    out = {}
    s = stat(eng.ret.values, eng.R.values, "moteur M1, coût modélisé (écart du flux + glissement 0,25 / 0,5 pt)")
    out["moteur"] = s
    print(f"\n== {a.start} -> {a.end} : {nd} jours avec un sens autorisé ==")
    fmt = lambda s: f"  {s['label']:<70s} n={s['n']:4d}  PF={s['pf']:.2f}  moy={s['bp']:+6.2f} pb  t={s['t']:+5.2f}  gagnants={s['win']:4.1f}%  somme={s['sumR']:+6.1f} R"
    print(fmt(s))
    out["ticks"] = {}
    frames = {}
    for L in lats:
        T = pd.DataFrame(rows[L], columns=["date", "t_in", "t_out", "dir", "entry", "exit", "reason", "sld"])
        T["ret"] = T.dir * (T.exit - T.entry) / T.entry
        T["R"] = T.dir * (T.exit - T.entry) / T.sld
        frames[L] = T
        s = stat(T.ret.values, T.R.values, f"ticks réels, décision {L[1]:+g} s, délai d'exécution {L[0]:g} s")
        out["ticks"][f"{L[1]:g}|{L[0]:g}"] = s
        print(fmt(s))
    # glissement réel : écart payé à l'entrée et dépassement du stop
    T = frames[lats[0]]
    stp = T[T.reason == 3]
    over = (stp.dir * (stp.entry - stp.exit) - stp.sld)                 # points perdus au-delà du stop
    print(f"\n  stops : {len(stp)} ; dépassement moyen du prix de stop {over.mean():.2f} pt (médiane {over.median():.2f}, 95e centile {over.quantile(0.95):.2f}, max {over.max():.2f})")
    out["stop_depassement"] = dict(n=int(len(stp)), moy=float(over.mean()), med=float(over.median()), q95=float(over.quantile(0.95)), max=float(over.max()))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1, default=float)
    frames[lats[0]].to_csv(a.trades_csv, index=False)


if __name__ == "__main__":
    main()
