"""wf.py - optimisation en grille, choix au centre d'un plateau et walk-forward glissant.

Principe : chaque combinaison de parametres est simulee UNE fois sur tout l'historique (bt.run) ; les
statistiques d'une fenetre sont obtenues en decoupant les trades par date d'entree.  Pour chaque fenetre
walk-forward, on choisit sur l'IS le centre d'un plateau (score moyen des voisins a +/-1 pas dans chaque
dimension), puis on garde les trades OOS de cette combinaison, parametres figes.
"""
import itertools
import math

import numpy as np
import pandas as pd


def make_grid(spec):
    """spec : dict ordonne nom -> liste de valeurs.  Rend (noms, liste de dicts, forme)."""
    names = list(spec.keys())
    vals = [list(spec[k]) for k in names]
    combos = [dict(zip(names, v)) for v in itertools.product(*vals)]
    return names, combos, tuple(len(v) for v in vals)


def window_r(tr, t0, t1):
    m = (tr["t_in"] >= t0) & (tr["t_in"] < t1)
    return tr["r"][m], tr["t_out"][m]


def score_t(r, min_trades):
    """Score robuste : t-stat de l'esperance en R (0 si trop peu de trades ou esperance <= 0)."""
    n = len(r)
    if n < min_trades:
        return 0.0
    m = r.mean()
    s = r.std(ddof=1)
    if s <= 0 or m <= 0:
        return 0.0 if m <= 0 else 10.0
    return float(m / s * math.sqrt(n))


def neighbours(idx, shape):
    """Indices (a plat) des voisins a +/-1 pas dans chaque dimension (voisinage de Chebyshev, soi inclus)."""
    coords = np.unravel_index(idx, shape)
    rng = [range(max(0, c - 1), min(s, c + 2)) for c, s in zip(coords, shape)]
    return [int(np.ravel_multi_index(p, shape)) for p in itertools.product(*rng)]


def plateau_scores(raw, shape):
    raw = np.asarray(raw, float)
    out = np.empty_like(raw)
    for i in range(len(raw)):
        nb = neighbours(i, shape)
        out[i] = raw[nb].mean()
    return out


def neighbour_positive_share(exp_r, idx, shape):
    nb = [j for j in neighbours(idx, shape) if j != idx]
    if not nb:
        return 1.0
    return float(np.mean([exp_r[j] > 0 for j in nb]))


def windows(start, end, is_months=24, oos_months=6, step_months=6):
    """Fenetres glissantes (epoch UTC) : liste de (is0, is1, oos0, oos1)."""
    out = []
    a = pd.Timestamp(start, unit="s", tz="UTC")
    end_ts = pd.Timestamp(end, unit="s", tz="UTC")
    while True:
        is0 = a
        is1 = a + pd.DateOffset(months=is_months)
        oos1 = is1 + pd.DateOffset(months=oos_months)
        if is1 >= end_ts:
            break
        out.append((int(is0.timestamp()), int(is1.timestamp()), int(is1.timestamp()),
                    int(min(oos1, end_ts).timestamp())))
        if oos1 >= end_ts:
            break
        a = a + pd.DateOffset(months=step_months)
    return out


def walk_forward(trades, shape, wins, min_trades_is=60):
    """trades : liste (une par combinaison) de dicts bt.run.  Rend le detail par fenetre + R OOS concatenes."""
    rows = []
    oos_r = []
    oos_t = []
    for (is0, is1, o0, o1) in wins:
        raw = []
        exp_is = []
        for tr in trades:
            r, _ = window_r(tr, is0, is1)
            raw.append(score_t(r, min_trades_is))
            exp_is.append(r.mean() if len(r) else -1.0)
        pl = plateau_scores(raw, shape)
        tie = np.flatnonzero(pl >= pl.max() - 1e-12)          # egalite de plateau : meilleur score propre
        best = int(tie[np.argmax(np.asarray(raw)[tie])])
        r_is, _ = window_r(trades[best], is0, is1)
        r_oos, t_oos = window_r(trades[best], o0, o1)
        flat = bool(pl[best] <= 0.0)          # aucun reglage positif en IS -> a plat pendant l'OOS
        if flat:
            r_oos, t_oos = r_oos[:0], t_oos[:0]
        yrs_is = (is1 - is0) / (365.25 * 86400)
        yrs_oos = max((o1 - o0) / (365.25 * 86400), 1e-9)
        rows.append(dict(is0=is0, is1=is1, oos0=o0, oos1=o1, choix=best, a_plat=flat, score_plateau=round(pl[best], 2),
                         voisins_pos=round(neighbour_positive_share(np.asarray(exp_is), best, shape), 2),
                         n_is=len(r_is), exp_is=round(float(r_is.mean()), 4) if len(r_is) else np.nan,
                         R_an_is=round(float(r_is.sum()) / yrs_is, 2) if len(r_is) else np.nan,
                         n_oos=len(r_oos), exp_oos=round(float(r_oos.mean()), 4) if len(r_oos) else np.nan,
                         R_an_oos=round(float(r_oos.sum()) / yrs_oos, 2) if len(r_oos) else 0.0))
        oos_r.append(r_oos)
        oos_t.append(t_oos)
    det = pd.DataFrame(rows)
    r = np.concatenate(oos_r) if oos_r else np.array([])
    t = np.concatenate(oos_t) if oos_t else np.array([], np.int64)
    wfe = float(det["R_an_oos"].sum() / det["R_an_is"].sum()) if len(det) and det["R_an_is"].sum() > 0 else np.nan
    share_pos = float((det["R_an_oos"] > 0).mean()) if len(det) else np.nan
    return det, r, t, wfe, share_pos
