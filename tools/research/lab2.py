#!/usr/bin/env python3
"""Banc d'essai de la boucle d'amélioration n°2 d'IABot (pistes hors de l'OPR dynamique).

La boucle n°1 (oprloop.py) a épuisé les réglages de l'OPR dynamique. La boucle n°2 cherche des sources de gain
NOUVELLES : les idées du groupe de trading suivi par l'utilisateur (prises de liquidité, zones de retracement,
déséquilibres, scalps d'ouverture sur DAX / Dow / Nasdaq), les positions gardées la nuit, et le réglage du risque.

Règles du banc
  * il ne lit QUE les fichiers tronqués fin 2023 (`data/idx_dv`) : 2024-2026 n'a jamais servi à ces familles et reste
    réservé à un seul regard final, déclaré avant d'être lancé ;
  * mise au point D = de la première année complète du flux (START) à fin 2019, validation V = 2020-2023 ;
  * les prix sont des bougies M1 au BID avec le spread réel de chaque minute ; un achat se fait à l'ask (bid + spread),
    une vente au bid ; un long est stoppé quand le bid touche son stop, un short quand l'ask le touche ;
  * coûts de référence 'ref' = spread d'aujourd'hui ; 'stress' = spread doublé (ajouter slip_bps=STRESS_SLIP aux
    simulations de stress) ; 'hist' = spreads tels qu'enregistrés ; 'zero' = sans frais (pour mesurer un effet brut) ;
  * la simulation est pessimiste par défaut : si le stop et l'objectif sont tous deux touchés dans la même minute, c'est
    le stop ; sur la minute d'entrée d'un ordre limite, l'objectif ne compte que si la minute clôture au-delà ;
  * une fiche par essai, échecs compris, écrite dans `results/opr/boucle2_registre.csv` par fiche().

Portes mesurées par fiche() (plateau, placebo et réalisme se jugent à la relecture par un sceptique) :
  P1  gagne sur les deux périodes : Sharpe net >= 0,5 sur D ET sur V, coûts de référence ;
  P2  résiste aux frais : Sharpe >= 0,25 sur D ET sur V avec spread doublé et glissement ;
  P3  pas le hasard : tirage au sort des journées par blocs de 10 jours (2 000 tirages), Sharpe positif dans 97,5 % ;
  P4  assez de matière : au moins 250 trades sur D+V et au moins 60 % d'années civiles gagnantes ;
  P5  ajoute au robot actuel : Sharpe (version 1 + candidat, à risque égal) >= Sharpe (version 1) + 0,10 sur D ET sur V.

usage :  python3 tools/research/lab2.py        (auto-contrôle rapide du banc)
"""
import fcntl
import json
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import oprlib as L          # noqa: E402
import oprloop as O         # noqa: E402

DV_DIR = O.DV_DIR
LEDGER = os.path.join(L.ROOT, "results", "opr", "boucle2_registre.csv")
START = {"US100": "2014-01-01", "US500": "2014-01-01", "US30": "2014-01-01", "GER40": "2016-01-01"}   # flux complet à partir de là
D_END, V_END = "2020-01-01", "2024-01-01"
STRESS_MULT, STRESS_SLIP = 2.0, 0.2          # spread x2, et 0,2 pb de glissement sur chaque ordre au marché ou stop
MARKUP, STRESS_MARKUP = 0.025, 0.035         # marge du courtier sur le financement d'une nuit (par an)
REASONS = {1: "stop", 2: "objectif", 3: "heure"}
_cache = {}
_v1 = {}


# ---------------------------------------------------------------------------------------------------------------------
# données
# ---------------------------------------------------------------------------------------------------------------------
def periods(symbol):
    return {"D": (START[symbol], D_END), "V": (D_END, V_END)}


def load(symbol="US100", kind="ref"):
    """Données du symbole jusqu'à fin 2023 avec le modèle de coûts : 'ref', 'stress', 'hist' ou 'zero'.
    Un seul indice reste en mémoire : charger un autre indice libère le précédent.
    Champs : ts (UTC), o/h/l/c (bid), so/sh/sl/sc (spread à l'ouverture / au plus haut / au plus bas / à la clôture de
    la minute, en unités de prix), vol, mod (minute locale de la place), days, i0/i1 (bornes des jours), bar_day,
    key (jour x 1440 + minute, croissant) et dix (indice du jour de chaque bougie)."""
    k = (symbol, kind)
    if k not in _cache:
        for other in [c for c in _cache if c[0] != symbol]:          # un seul indice en mémoire à la fois (environ 0,6 Go chacun)
            del _cache[other]
        path = os.path.join(DV_DIR, f"{symbol}.parquet")
        if not os.path.exists(path):
            raise FileNotFoundError(f"{path} : le banc ne lit que les fichiers tronqués fin 2023")
        if (symbol, "base") not in _cache:
            base = L.load(symbol, idx_dir=DV_DIR)
            assert str(base.days[-1]) < "2024-01-01", "données après 2023 interdites dans le banc"
            _cache[(symbol, "base")] = base
        base = _cache[(symbol, "base")]
        if kind == "hist":
            d = L.with_costs(base, "hist")
        elif kind == "zero":
            d = L.with_costs(base, "zero")
        elif kind in ("ref", "stress"):
            d = L.with_costs(base, "now", target_bps=L.NOW_BPS[symbol], mult=STRESS_MULT if kind == "stress" else 1.0)
        else:
            raise ValueError(kind)
        d.kind = kind
        d.dix = np.repeat(np.arange(len(base.i0)), base.i1 - base.i0).astype(np.int64)
        d.key = d.dix * 1440 + base.mod
        _cache[k] = d
    return _cache[k]


def free():
    """Vide la mémoire du banc (à appeler avant de changer d'indice dans un long script)."""
    _cache.clear()


def minutes(d, tz):
    """Minute de la journée de chaque bougie dans un autre fuseau (ex. "Europe/Paris")."""
    loc = pd.to_datetime(d.ts, unit="s", utc=True).tz_convert(tz)
    return (loc.hour * 60 + loc.minute).values.astype(np.int64)


def bar_at(d, day_idx, minute):
    """Indice de la première bougie du jour day_idx dont la minute locale est >= minute (len(d.ts) s'il n'y en a pas ;
    peut tomber sur le jour suivant si la séance est finie : vérifier d.dix[b] == day_idx)."""
    return np.searchsorted(d.key, np.asarray(day_idx, dtype=np.int64) * 1440 + np.asarray(minute, dtype=np.int64)).astype(np.int64)


def session_days(d, period=None):
    """Indices des jours avec séance (ni week-end ni férié du calendrier US pour les indices US), dans la période."""
    m = d.flatcap >= 0
    if period is not None:
        m &= d.subset(*period)
    return np.flatnonzero(m)


# ---------------------------------------------------------------------------------------------------------------------
# simulateur d'ordres à stop et objectif
# ---------------------------------------------------------------------------------------------------------------------
@njit(cache=True)
def _sim(o, h, l, c, so, sh, sl_, sc, sig, side, kind, px, stop, tp, fill_until, exit_at, slip, pess, single):
    n = len(sig); nb = len(o)
    out = np.zeros((n, 9))
    busy = -1
    for k in range(n):
        b = sig[k]
        if single and b < busy:
            continue
        s = side[k]
        last = min(nb - 1, fill_until[k]); xat = min(nb - 1, exit_at[k])
        e_bar = -1; e = 0.0; mode = 0                    # mode 0 rempli à l'ouverture, 1 limite en cours de minute, 2 stop en cours de minute
        for j in range(b + 1, last + 1):
            if j >= xat:
                break
            ao = o[j] + so[j]; ah = h[j] + sh[j]; al = l[j] + sl_[j]
            if kind[k] == 0:
                e = ao * (1 + slip) if s > 0 else o[j] * (1 - slip); e_bar = j; mode = 0
                break
            if kind[k] == 1:
                if s > 0:
                    if ao <= px[k]:
                        e = ao; e_bar = j; mode = 0
                    elif al <= px[k]:
                        e = px[k]; e_bar = j; mode = 1
                else:
                    if o[j] >= px[k]:
                        e = o[j]; e_bar = j; mode = 0
                    elif h[j] >= px[k]:
                        e = px[k]; e_bar = j; mode = 1
            else:
                if s > 0:
                    if ao >= px[k]:
                        e = ao * (1 + slip); e_bar = j; mode = 0
                    elif ah >= px[k]:
                        e = px[k] * (1 + slip); e_bar = j; mode = 2
                else:
                    if o[j] <= px[k]:
                        e = o[j] * (1 - slip); e_bar = j; mode = 0
                    elif l[j] <= px[k]:
                        e = px[k] * (1 - slip); e_bar = j; mode = 2
            if e_bar >= 0:
                break
        if e_bar < 0:
            if single:
                busy = max(busy, last)
            continue
        x = 0.0; x_bar = -1; reason = 0
        mae = 0.0; mfe = 0.0
        for j in range(e_bar, xat):
            first = j == e_bar
            if s > 0:
                if not first:
                    if stop[k] > 0 and o[j] <= stop[k]:
                        x = o[j] * (1 - slip); x_bar = j; reason = 1; break
                    if tp[k] > 0 and o[j] >= tp[k]:
                        x = o[j]; x_bar = j; reason = 2; break
                hit_s = stop[k] > 0 and l[j] <= stop[k]
                hit_t = tp[k] > 0 and h[j] >= tp[k]
                if first and mode == 1:
                    hit_t = tp[k] > 0 and c[j] >= tp[k]
                lo = l[j] / e - 1; hi = h[j] / e - 1
            else:
                ao = o[j] + so[j]
                if not first:
                    if stop[k] > 0 and ao >= stop[k]:
                        x = ao * (1 + slip); x_bar = j; reason = 1; break
                    if tp[k] > 0 and ao <= tp[k]:
                        x = ao; x_bar = j; reason = 2; break
                hit_s = stop[k] > 0 and h[j] + sh[j] >= stop[k]
                hit_t = tp[k] > 0 and l[j] + sl_[j] <= tp[k]
                if first and mode == 1:
                    hit_t = tp[k] > 0 and c[j] + sc[j] <= tp[k]
                lo = 1 - (h[j] + sh[j]) / e; hi = 1 - (l[j] + sl_[j]) / e
            if not (first and mode != 0):
                if lo < mae:
                    mae = lo
                if hi > mfe:
                    mfe = hi
            if hit_s and hit_t:
                if pess or (first and mode != 0):
                    hit_t = False
                elif s > 0:
                    if o[j] - l[j] <= h[j] - o[j]:
                        hit_t = False
                    else:
                        hit_s = False
                else:
                    if h[j] - o[j] <= o[j] - l[j]:
                        hit_t = False
                    else:
                        hit_s = False
            if hit_s:
                x = stop[k] * (1 - slip) if s > 0 else stop[k] * (1 + slip); x_bar = j; reason = 1; break
            if hit_t:
                x = tp[k]; x_bar = j; reason = 2; break
        if x_bar < 0:
            x_bar = xat
            x = o[xat] * (1 - slip) if s > 0 else (o[xat] + so[xat]) * (1 + slip)
            reason = 3
        out[k, 0] = 1; out[k, 1] = e_bar; out[k, 2] = x_bar; out[k, 3] = e; out[k, 4] = x; out[k, 5] = reason
        out[k, 6] = s * (x - e) / e; out[k, 7] = mae; out[k, 8] = mfe
        if single:
            busy = x_bar
    return out


def brackets(d, sig, side, stop, tp=None, exit_at=None, kind=0, px=None, fill_until=None, slip_bps=0.0, pess=True, single=True):
    """Simule une liste de signaux, triés par bougie de signal.
      sig        : indice de la bougie à la CLÔTURE de laquelle le signal est connu (l'ordre vit à partir de sig+1) ;
      side       : +1 achat, -1 vente ;
      kind       : 0 au marché à l'ouverture de sig+1 ; 1 ordre limite au prix px ; 2 ordre stop au prix px ;
      px         : prix de l'ordre limite / stop (prix auquel on achète à l'ask ou on vend au bid) ;
      stop, tp   : prix du stop de protection et de l'objectif (0 = aucun) ;
      fill_until : dernière bougie où l'ordre en attente peut être servi (défaut : sig+1) ;
      exit_at    : bougie à l'OUVERTURE de laquelle la position est fermée si elle vit encore (obligatoire) ;
      slip_bps   : glissement défavorable de chaque ordre au marché ou stop, en 1/10000 du prix ;
      pess       : stop d'abord quand stop et objectif sont touchés dans la même minute ;
      single     : une seule position (ou ordre en attente) à la fois : les signaux qui arrivent entre-temps sont ignorés.
    Retourne un DataFrame : sig, entry_bar, exit_bar, side, entry, exit, reason (1 stop, 2 objectif, 3 heure), ret (gain
    net en fraction du prix, spread compris), risk (distance du stop en fraction du prix), R, mae, mfe, day (jour local
    de l'entrée), dix (indice du jour), t_in, t_out (UTC)."""
    sig = np.asarray(sig, dtype=np.int64); n = len(sig)
    side = np.broadcast_to(np.asarray(side, dtype=np.int64), (n,)).copy()
    kind = np.broadcast_to(np.asarray(kind, dtype=np.int64), (n,)).copy()
    stop = np.broadcast_to(np.asarray(stop, dtype=np.float64), (n,)).copy()
    tp = np.zeros(n) if tp is None else np.broadcast_to(np.asarray(tp, dtype=np.float64), (n,)).copy()
    px = np.zeros(n) if px is None else np.broadcast_to(np.asarray(px, dtype=np.float64), (n,)).copy()
    fill_until = sig + 1 if fill_until is None else np.broadcast_to(np.asarray(fill_until, dtype=np.int64), (n,)).copy()
    if exit_at is None:
        raise ValueError("exit_at est obligatoire : toute position a une heure de fermeture")
    exit_at = np.broadcast_to(np.asarray(exit_at, dtype=np.int64), (n,)).copy()
    if n and (np.diff(sig) < 0).any():
        raise ValueError("signaux non triés")
    if n and (exit_at <= sig + 1).any():
        raise ValueError("exit_at doit être après la bougie d'entrée")
    r = _sim(d.o, d.h, d.l, d.c, d.so, d.sh, d.sl, d.sc, sig, side, kind, px, np.nan_to_num(stop), np.nan_to_num(tp), fill_until, exit_at,
             slip_bps * 1e-4, bool(pess), bool(single))
    ok = r[:, 0] > 0
    eb = r[ok, 1].astype(np.int64); xb = r[ok, 2].astype(np.int64)
    tr = pd.DataFrame({"sig": sig[ok], "entry_bar": eb, "exit_bar": xb, "side": side[ok], "entry": r[ok, 3], "exit": r[ok, 4],
                       "reason": r[ok, 5].astype(np.int64), "ret": r[ok, 6], "mae": r[ok, 7], "mfe": r[ok, 8]})
    st = stop[ok]
    tr["risk"] = np.where(st > 0, np.abs(tr["entry"].values - st) / tr["entry"].values, np.nan)
    tr["R"] = tr["ret"] / tr["risk"]
    tr["dix"] = d.dix[eb] if len(eb) else np.zeros(0, dtype=np.int64)
    tr["xdix"] = d.dix[xb] if len(xb) else np.zeros(0, dtype=np.int64)
    tr["day"] = d.days[tr["dix"].values] if len(eb) else np.zeros(0, dtype="datetime64[D]")
    tr["t_in"] = pd.to_datetime(d.ts[eb], unit="s") if len(eb) else pd.to_datetime([])
    tr["t_out"] = pd.to_datetime(d.ts[xb], unit="s") if len(xb) else pd.to_datetime([])
    return tr


# ---------------------------------------------------------------------------------------------------------------------
# financement d'une position gardée la nuit (CFD au comptant)
# ---------------------------------------------------------------------------------------------------------------------
_USD = [("2008-12-16", 0.0013), ("2015-12-17", 0.0037), ("2016-12-15", 0.0066), ("2017-03-16", 0.0091), ("2017-06-15", 0.0116),
        ("2017-12-14", 0.0141), ("2018-03-22", 0.0168), ("2018-06-14", 0.0191), ("2018-09-27", 0.0218), ("2018-12-20", 0.0240),
        ("2019-08-01", 0.0213), ("2019-09-19", 0.0188), ("2019-10-31", 0.0158), ("2020-03-04", 0.0109), ("2020-03-16", 0.0008),
        ("2022-03-17", 0.0033), ("2022-05-05", 0.0083), ("2022-06-16", 0.0158), ("2022-07-28", 0.0233), ("2022-09-22", 0.0308),
        ("2022-11-03", 0.0383), ("2022-12-15", 0.0433), ("2023-02-02", 0.0458), ("2023-03-23", 0.0483), ("2023-05-04", 0.0508),
        ("2023-07-27", 0.0533)]
_EUR = [("2012-07-11", 0.0008), ("2014-06-11", 0.0003), ("2014-09-10", -0.0005), ("2015-12-09", -0.0022), ("2016-03-16", -0.0034),
        ("2019-09-18", -0.0045), ("2022-07-27", -0.0009), ("2022-09-14", 0.0066), ("2022-11-02", 0.0140), ("2022-12-21", 0.0190),
        ("2023-02-08", 0.0240), ("2023-03-22", 0.0290), ("2023-05-10", 0.0315), ("2023-06-21", 0.0340), ("2023-08-02", 0.0365),
        ("2023-09-20", 0.0390)]
_DIV = {"US100": 0.009, "US500": 0.018, "US30": 0.021, "GER40": 0.0}     # rendement du dividende (indices de prix) ; le DAX réinvestit


def bench_rate(symbol, dates):
    """Taux au jour le jour de la devise de l'indice (taux effectif des fonds fédéraux, EONIA/ESTR), par date."""
    tab = _EUR if symbol == "GER40" else _USD
    t0 = np.array([np.datetime64(a, "D") for a, _ in tab]); v = np.array([b for _, b in tab])
    i = np.searchsorted(t0, np.asarray(dates, dtype="datetime64[D]"), side="right") - 1
    return v[np.clip(i, 0, len(v) - 1)]


def financing(d, entry_bar, exit_bar, side, markup=MARKUP):
    """Coût de financement (fraction du prix, positif = coût) d'une position tenue de entry_bar à exit_bar : une nuit
    par passage de 17h00 New York, week-end compris ; un long paie (taux + marge) / 360, un short paie (marge - taux) / 360
    et les dividendes de l'indice. Zéro pour un aller-retour dans la même journée."""
    eb = np.asarray(entry_bar, dtype=np.int64); xb = np.asarray(exit_bar, dtype=np.int64)
    ny = lambda ts: (pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York") - pd.Timedelta(hours=17)).tz_localize(None).normalize().values.astype("datetime64[D]")
    n0 = ny(d.ts[eb]); n1 = ny(d.ts[xb])
    nights = (n1 - n0).astype(np.int64)
    r = bench_rate(d.symbol, n0)
    side = np.broadcast_to(np.asarray(side, dtype=np.int64), eb.shape)
    per_night = np.where(side > 0, (r + markup) / 360.0, (markup - r) / 360.0 + _DIV[d.symbol] / 365.0)
    return nights * per_night


def hold(d, entry_bar, exit_bar, side, slip_bps=0.0, markup=MARKUP):
    """Trades sans stop ni objectif : entrée à l'ouverture de entry_bar, sortie à l'ouverture de exit_bar, spread, glissement
    et financement des nuits compris. Retourne le même format que brackets()."""
    eb = np.asarray(entry_bar, dtype=np.int64); xb = np.asarray(exit_bar, dtype=np.int64)
    side = np.broadcast_to(np.asarray(side, dtype=np.int64), eb.shape).copy()
    s = slip_bps * 1e-4
    e = np.where(side > 0, (d.o[eb] + d.so[eb]) * (1 + s), d.o[eb] * (1 - s))
    x = np.where(side > 0, d.o[xb] * (1 - s), (d.o[xb] + d.so[xb]) * (1 + s))
    fin = financing(d, eb, xb, side, markup)
    tr = pd.DataFrame({"sig": eb - 1, "entry_bar": eb, "exit_bar": xb, "side": side, "entry": e, "exit": x, "reason": 3,
                       "ret": side * (x - e) / e - fin, "mae": np.nan, "mfe": np.nan, "risk": np.nan, "R": np.nan,
                       "dix": d.dix[eb], "xdix": d.dix[xb], "day": d.days[d.dix[eb]], "fin": fin,
                       "t_in": pd.to_datetime(d.ts[eb], unit="s"), "t_out": pd.to_datetime(d.ts[xb], unit="s")})
    return tr


# ---------------------------------------------------------------------------------------------------------------------
# des trades aux rendements journaliers
# ---------------------------------------------------------------------------------------------------------------------
def daily(d, tr, sizing="notional", lev=1.0, risk=0.005, lev_cap=20.0, weights=None, start=None, end=V_END):
    """Rendement journalier du compte (une valeur par jour de séance du symbole entre start et end, zéros compris).
      sizing="notional" : chaque trade engage lev fois le capital (lev peut être un tableau par trade) ;
      sizing="risk"     : chaque trade risque `risk` du capital à son stop, exposition plafonnée à lev_cap (x20 = plafond
                          légal des indices pour un particulier en Europe).
    Le gain est compté le jour de la sortie."""
    start = start or START[d.symbol]
    if sizing == "risk":
        e = np.minimum(lev_cap, risk / np.maximum(tr["risk"].values, 1e-9))
    else:
        e = np.broadcast_to(np.asarray(lev, dtype=np.float64), (len(tr),)).copy()
    if weights is not None:
        e = e * np.asarray(weights, dtype=np.float64)
    day = np.zeros(len(d.days))
    if len(tr):
        np.add.at(day, tr["xdix"].values, tr["ret"].values * e)
    m = (d.flatcap >= 0) & d.subset(start, end)
    # un gain sorti un jour sans séance (rare) est reporté au jour de séance suivant
    if len(tr) and (~m[tr["xdix"].values]).any():
        idx = np.flatnonzero(m)
        for k in np.flatnonzero(~m[tr["xdix"].values]):
            j = tr["xdix"].values[k]
            nxt = idx[np.searchsorted(idx, j)] if np.searchsorted(idx, j) < len(idx) else idx[-1]
            day[nxt] += day[j]; day[j] = 0.0
    return pd.Series(day[m], index=pd.DatetimeIndex(d.days[m].astype("datetime64[ns]")))


def sharpe(dr):
    sd = dr.std()
    return float(dr.mean() / sd * np.sqrt(252)) if len(dr) > 1 and sd > 0 else 0.0


def cut(dr, period):
    return dr[(dr.index >= pd.Timestamp(period[0])) & (dr.index < pd.Timestamp(period[1]))]


def boot_positive(dr, n_paths=2000, block=10, seed=11):
    """Part des tirages (blocs de 10 jours) où le Sharpe de la série est positif."""
    x = dr.values
    if len(x) < 50 or x.std() == 0:
        return 0.0
    idx = O._boot_idx(len(x), n_paths, block, seed)
    return float((x[idx].mean(axis=1) > 0).mean())


def perf(dr):
    """Rendement annuel composé (%), volatilité annuelle (%), Sharpe, creux maximal (%), part de mois gagnants (%)."""
    if len(dr) == 0:
        return dict(rdt=0.0, vol=0.0, sharpe=0.0, creux=0.0, mois_gagnants=0.0)
    eq = (1 + dr).cumprod()
    yrs = len(dr) / 252
    mon = (1 + dr).groupby([dr.index.year, dr.index.month]).prod() - 1
    return dict(rdt=round(float(eq.iloc[-1] ** (1 / yrs) - 1) * 100, 2) if eq.iloc[-1] > 0 else -100.0, vol=round(float(dr.std() * np.sqrt(252)) * 100, 2),
                sharpe=round(sharpe(dr), 2), creux=round(float((1 - eq / eq.cummax()).max()) * 100, 2),
                mois_gagnants=round(float((mon > 0).mean()) * 100, 1))


def v1_daily(kind="ref"):
    """Rendements journaliers de la version 1 du robot (US100, profil Équilibré) sur 2013-2023."""
    global _v1
    if kind not in _v1:
        path = os.path.join(DV_DIR, f"v1_daily_{kind}.csv")
        if not os.path.exists(path):
            data = O.load("US100", "ref" if kind == "ref" else "stress")
            v = pd.concat([O.champion(data, L.DESIGN), O.champion(data, L.VALID)])
            tmp = f"{path}.{os.getpid()}"
            v.rename("ret").to_csv(tmp, index_label="date")
            os.replace(tmp, path)
            O._cache.clear()
        v = pd.read_csv(path, index_col="date", parse_dates=True)["ret"]
        assert str(v.index[-1].date()) < "2024-01-01"
        _v1[kind] = v
    return _v1[kind]


def with_v1(dr, period, kind="ref"):
    """Sharpe de (version 1 + candidat) à risque égal sur la période, et Sharpe de la version 1 seule, et corrélation."""
    v = v1_daily(kind)
    j = pd.concat([v.rename("v"), dr.rename("c")], axis=1, sort=True).fillna(0.0)
    j = j[j.index >= dr.index[0]]
    sv, sc_ = j["v"].std(), j["c"].std()
    if sc_ == 0 or sv == 0:
        return 0.0, sharpe(cut(j["v"], period)), 0.0
    z = j["v"] / sv + j["c"] / sc_
    return sharpe(cut(z, period)), sharpe(cut(j["v"], period)), float(np.corrcoef(j["v"].values, j["c"].values)[0, 1])


# ---------------------------------------------------------------------------------------------------------------------
# fiche d'un essai + registre
# ---------------------------------------------------------------------------------------------------------------------
COLS = ["tour", "famille", "nom", "indice", "debut_D", "sharpe_D", "sharpe_V", "sharpe_D_stress", "sharpe_V_stress", "rdt_D", "rdt_V", "creux",
        "trades", "gagnants_pct", "gain_moyen_pb", "tirages_positifs_pct", "annees_gagnantes", "apport_D", "apport_V", "correlation_v1",
        "portes", "verdict", "reglages", "note"]


def fiche(nom, famille, symbol, ref, stress, trades=None, reglages=None, note="", tour=1, verbose=True, write=True):
    """Fiche d'un essai. ref / stress : rendements journaliers (pd.Series datée, zéros compris) du début de D à fin 2023,
    aux coûts de référence et aux coûts de stress. trades : DataFrame des trades aux coûts de référence (pour le nombre,
    le taux de réussite et le gain moyen). Écrit une ligne dans le registre et retourne le dictionnaire."""
    P = periods(symbol)
    out = {"tour": tour, "famille": famille, "nom": nom, "indice": symbol, "debut_D": P["D"][0]}
    sD, sV = sharpe(cut(ref, P["D"])), sharpe(cut(ref, P["V"]))
    tD, tV = sharpe(cut(stress, P["D"])), sharpe(cut(stress, P["V"]))
    allr = cut(ref, (P["D"][0], V_END))
    pb = boot_positive(allr)
    yr = (1 + allr).groupby(allr.index.year).prod() - 1
    ypos = int((yr > 0).sum()); ny = int(len(yr))
    n = int(len(trades)) if trades is not None else int((allr != 0).sum())
    win = float((trades["ret"] > 0).mean() * 100) if trades is not None and len(trades) else 0.0
    avg = float(trades["ret"].mean() * 1e4) if trades is not None and len(trades) else 0.0
    cD, vD, corr = with_v1(allr, P["D"]); cV, vV, _ = with_v1(allr, P["V"])
    aD, aV = cD - vD, cV - vV
    gates = {"P1": bool(sD >= 0.5 and sV >= 0.5), "P2": bool(tD >= 0.25 and tV >= 0.25), "P3": bool(pb >= 0.975),
             "P4": bool(n >= 250 and ny > 0 and ypos / ny >= 0.6), "P5": bool(aD >= 0.10 and aV >= 0.10)}
    out.update(sharpe_D=round(sD, 2), sharpe_V=round(sV, 2), sharpe_D_stress=round(tD, 2), sharpe_V_stress=round(tV, 2),
               rdt_D=perf(cut(ref, P["D"]))["rdt"], rdt_V=perf(cut(ref, P["V"]))["rdt"], creux=perf(allr)["creux"], trades=n,
               gagnants_pct=round(win, 1), gain_moyen_pb=round(avg, 2), tirages_positifs_pct=round(pb * 100, 1), annees_gagnantes=f"{ypos}/{ny}",
               apport_D=round(aD, 2), apport_V=round(aV, 2), correlation_v1=round(corr, 2),
               portes="".join(k if v else k.lower() + "x" for k, v in gates.items()),
               verdict="CANDIDAT" if all(gates.values()) else ("SEUL" if all(gates[k] for k in ("P1", "P2", "P3", "P4")) else "REJETÉ"),
               reglages=json.dumps(reglages or {}, ensure_ascii=False, sort_keys=True), note=note)
    if verbose:
        print(f"== {nom} [{famille} / {symbol}] : {out['verdict']}  portes {out['portes']}")
        print(f"   Sharpe D {sD:5.2f}  V {sV:5.2f} | stress D {tD:5.2f}  V {tV:5.2f} | rendement D {out['rdt_D']:6.2f} %  V {out['rdt_V']:6.2f} % | creux {out['creux']:5.1f} %")
        print(f"   trades {n}  gagnants {win:4.1f} %  gain moyen {avg:6.2f} pb | tirages positifs {pb * 100:5.1f} % | années gagnantes {ypos}/{ny} | "
              f"apport au robot D {aD:+.2f}  V {aV:+.2f} | corrélation {corr:+.2f}")
    if write:
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        with open(LEDGER, "a", newline="") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            if f.tell() == 0:
                f.write(",".join(COLS) + "\n")
            pd.DataFrame([[out[c] for c in COLS]], columns=COLS).to_csv(f, header=False, index=False)
            fcntl.flock(f, fcntl.LOCK_UN)
    out["gates"] = gates
    return out


if __name__ == "__main__":
    # auto-contrôle : la version 1 contre elle-même, puis un exemple de chaque simulateur (rien n'est écrit au registre)
    v = v1_daily()
    print("version 1, Sharpe D", round(sharpe(cut(v, L.DESIGN)), 2), "V", round(sharpe(cut(v, L.VALID)), 2))
    d = load("US100"); ds = load("US100", "stress")
    days = session_days(d, (START["US100"], V_END))
    b0 = bar_at(d, days, 600); b1 = bar_at(d, days, 955)
    ok = (b0 < len(d.ts)) & (b1 < len(d.ts)); ok[ok] &= (d.dix[b0[ok]] == days[ok]) & (d.dix[b1[ok]] == days[ok]) & (b1[ok] > b0[ok] + 1)
    sig = b0[ok] - 1; xat = b1[ok]
    res = {}
    for name, dd, slip in (("ref", d, 0.0), ("stress", ds, STRESS_SLIP)):
        tr = brackets(dd, sig, 1, stop=dd.c[sig] * 0.99, tp=dd.c[sig] * 1.01, exit_at=xat, slip_bps=slip)
        res[name] = (daily(dd, tr), tr)
    fiche("exemple : achat à 10h00, stop 1 %, objectif 1 %, sortie 15h55", "exemple", "US100", res["ref"][0], res["stress"][0], res["ref"][1], write=False)
    nb1 = bar_at(d, days[1:], 570); b1 = bar_at(d, days[:-1], 955)
    ok = (nb1 < len(d.ts)) & (b1 < len(d.ts)); ok[ok] &= (d.dix[nb1[ok]] == days[1:][ok]) & (d.dix[b1[ok]] == days[:-1][ok])
    res = {}
    for name, dd, slip, mk in (("ref", d, 0.0, MARKUP), ("stress", ds, STRESS_SLIP, STRESS_MARKUP)):
        tr = hold(dd, b1[ok], nb1[ok], 1, slip_bps=slip, markup=mk)
        res[name] = (daily(dd, tr), tr)
    fiche("exemple : achat à 15h55, vente à 9h30 le lendemain, financement payé", "exemple", "US100", res["ref"][0], res["stress"][0], res["ref"][1], write=False)
