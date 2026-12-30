#!/usr/bin/env python3
"""Banc d'essai de la boucle d'amélioration de l'OPR dynamique (IABot_OPR).

La boucle : une idée -> une variante -> ce banc d'essai -> accepté ou rejeté -> le registre -> l'idée suivante.
Le banc ne lit QUE 2013-2023 (fichiers tronqués `data/idx_dv`) : la période 2024-2026 a déjà servi une fois à juger la
version 1 et ne sert à choisir aucune variante.

Une variante est une fonction  f(data, period) -> pd.Series  de rendements journaliers (un par séance de la période,
zéros compris, profil Équilibré : 2 % visés, plafond x4, sauf si la variante change justement la taille).
`score(f)` la compare au champion sur les deux sous-périodes, avec les coûts de référence puis des coûts triplés.

Portes mesurées ici (les autres, plateau et réalisme, se jugent à la relecture) :
  P1  mieux que le champion sur la mise au point (2013-2019) ET sur la validation (2020-2023) ;
  P2  gain moyen de Sharpe d'au moins 0,10 ;
  P3  tirage au sort apparié des journées (blocs de 10 jours) : la variante bat le champion dans 90 % des tirages ;
  P4  toujours au moins aussi bonne que le champion avec un spread triplé.

usage :  python3 tools/research/oprloop.py            (contrôle : le champion contre lui-même, puis deux exemples)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import oprlib as L          # noqa: E402
import oprdyn as D          # noqa: E402

CFG = dict(lookback=14, vm=1.0, first=30, step=30, xstep=30, flat=5, trail=3, stop_k=1.0, vol_n=14, anchor="open")   # champion = version 1
TARGET, MAX_LEV = 0.02, 4.0                                                                           # profil Équilibré
PERIODS = {"D": L.DESIGN, "V": L.VALID}
DV_DIR = os.path.join(L.ROOT, "data", "idx_dv")
STRESS_MULT = 3.0
_cache = {}


def load(symbol="US100", kind="ref"):
    """Données 2013-2023 du symbole avec le modèle de coûts demandé : 'ref' = spread d'aujourd'hui, 'stress' = triplé,
    'zero' = sans frais."""
    key = (symbol, kind)
    if key not in _cache:
        path = os.path.join(DV_DIR, f"{symbol}.parquet")
        if not os.path.exists(path):
            raise FileNotFoundError(f"{path} : le banc d'essai ne lit que les fichiers tronqués fin 2023")
        if (symbol, "base") not in _cache:
            _cache[(symbol, "base")] = L.load(symbol, idx_dir=DV_DIR)
        base = _cache[(symbol, "base")]
        if kind == "zero":
            _cache[key] = L.with_costs(base, "zero")
        else:
            _cache[key] = L.with_costs(base, "now", target_bps=L.NOW_BPS[symbol], mult=STRESS_MULT if kind == "stress" else 1.0)
    return _cache[key]


def session(data):
    """Vue de la séance (bandes, volatilité) : mise en cache par jeu de données."""
    if not hasattr(data, "_loop_session"):
        data._loop_session = D.Session(data)
    return data._loop_session


def sim(data, period, **over):
    """Trades de la période avec les réglages du champion, modifiés par les mots-clés : lookback, vm, first, step, xstep,
    flat, trail, stop_k, vol_n, anchor ("open" = zone de la version 1, "prev" = zone mesurée depuis la clôture de la
    veille), et tout paramètre de oprdyn.run_dyn (min_hold, entry_avg, direction, max_trades,
    slip_bps, xfirst, use_vol, last_entry). Retourne (session, trades, masque des jours)."""
    c = dict(CFG)
    extra = {}
    for k, v in over.items():
        if k in c:
            c[k] = v
        else:
            extra[k] = v
    s = session(data)
    ub, lb = s.noise_bands(c["lookback"], c["vm"], anchor=c["anchor"])
    mask = data.subset(*period) & s.tradable(c["vol_n"])
    sd = c["stop_k"] * s.daily_vol(c["vol_n"]) * s.O if c["stop_k"] > 0 else None
    extra.setdefault("last_entry", data.close_min)
    tr = D.run_dyn(s, ub, lb, days_mask=mask, stop_dist=sd, first=data.open_min + c["first"], step=c["step"], xstep=c["xstep"],
                   flat_time=data.close_min - c["flat"], trail=c["trail"], **extra)
    return s, tr, mask


def leverage(s, target=TARGET, max_lev=MAX_LEV, vol_n=14):
    """Exposition du jour : volatilité visée / volatilité journalière des vol_n dernières séances, plafonnée."""
    return np.nan_to_num(np.minimum(max_lev, target / s.daily_vol(vol_n)), nan=0.0)


def to_daily(s, tr, mask, weights=None, target=TARGET, max_lev=MAX_LEV, vol_n=14):
    """Rendements journaliers à partir d'une liste de trades. weights : poids par trade (1 = taille normale) pour les
    variantes de taille ; l'exposition totale d'un trade reste plafonnée à max_lev."""
    data = s.data
    lev = leverage(s, target, max_lev, vol_n)
    day = np.zeros(len(data.days))
    if len(tr):
        e = lev[tr["day_idx"].values]
        if weights is not None:
            e = np.minimum(max_lev, e * np.asarray(weights, dtype=np.float64))
        np.add.at(day, tr["day_idx"].values, tr["ret"].values * e)
    m = s.ok & mask
    return pd.Series(day[m], index=pd.DatetimeIndex(data.days[m].astype("datetime64[ns]")))


def champion(data, period):
    return to_daily(*sim(data, period))


def variant(**over):
    """Fabrique une variante de réglages : variant(trail=2, xstep=15)."""
    return lambda data, period: to_daily(*sim(data, period, **over))


def sharpe(dr):
    sd = dr.std()
    return float(dr.mean() / sd * np.sqrt(252)) if sd > 0 else 0.0


def _boot_idx(n, n_paths, block, seed):
    rng = np.random.default_rng(seed)
    start = rng.integers(0, n, size=(n_paths, n))
    new = rng.random((n_paths, n)) < 1.0 / block
    idx = np.empty((n_paths, n), dtype=np.int64)
    idx[:, 0] = start[:, 0]
    for t in range(1, n):
        idx[:, t] = np.where(new[:, t], start[:, t], (idx[:, t - 1] + 1) % n)
    return idx


def paired_bootstrap(a, b, n_paths=2000, block=10, seed=11):
    """Part des tirages où la série a a un meilleur Sharpe que b (mêmes journées tirées pour les deux), et intervalle
    à 90 % de l'écart de Sharpe."""
    j = pd.concat([a, b], axis=1, sort=True).fillna(0.0).values
    idx = _boot_idx(len(j), n_paths, block, seed)
    A = j[:, 0][idx]; B = j[:, 1][idx]
    sa = A.mean(axis=1) / A.std(axis=1) * np.sqrt(252)
    sb = B.mean(axis=1) / B.std(axis=1) * np.sqrt(252)
    d = sa - sb
    d = d[np.isfinite(d)]
    return float((d > 0).mean()), float(np.percentile(d, 5)), float(np.percentile(d, 95))


def score(fn, name="variante", symbol="US100", verbose=True, n_paths=2000, base=None):
    """Fiche de la variante contre le champion (ou contre `base`, une autre fonction (data, period) -> rendements
    journaliers, pour mesurer ce qu'une idée ajoute à un nouveau chef de file). Retourne un dictionnaire (et l'affiche)."""
    base = base or champion
    out = {"nom": name, "symbole": symbol}
    series = {}
    for kind in ("ref", "stress"):
        data = load(symbol, kind)
        for p, pr in PERIODS.items():
            new = fn(data, pr)
            ch = base(data, pr)
            series[(kind, p)] = (new, ch)
            pn, pc = D.perf(new), D.perf(ch)
            out[f"{kind}_{p}"] = dict(sharpe=round(sharpe(new), 2), champion=round(sharpe(ch), 2), ecart=round(sharpe(new) - sharpe(ch), 2),
                                      rdt=pn["cagr"], rdt_champion=pc["cagr"], creux=pn["dd"], creux_champion=pc["dd"],
                                      vol_jour=round(float(new.std() * 100), 3), jours_actifs=int((new != 0).sum()))
    new_all = pd.concat([series[("ref", "D")][0], series[("ref", "V")][0]])
    ch_all = pd.concat([series[("ref", "D")][1], series[("ref", "V")][1]])
    pwin, lo, hi = paired_bootstrap(new_all, ch_all, n_paths=n_paths)
    out["tirages_gagnants"] = round(pwin, 3)
    out["ecart_ic90"] = [round(lo, 2), round(hi, 2)]
    out["correlation"] = round(float(np.corrcoef(new_all.values, ch_all.reindex(new_all.index).fillna(0).values)[0, 1]), 3) if new_all.std() > 0 else 0.0
    eD, eV = out["ref_D"]["ecart"], out["ref_V"]["ecart"]
    sD, sV = out["stress_D"]["ecart"], out["stress_V"]["ecart"]
    gates = {"P1": bool(eD > 0 and eV > 0), "P2": bool((eD + eV) / 2 >= 0.10), "P3": bool(pwin >= 0.90), "P4": bool(sD + sV >= 0)}
    out["portes"] = gates
    out["verdict"] = "CANDIDAT" if all(gates.values()) else "REJETÉ"
    if verbose:
        print(f"== {name} [{symbol}] : {out['verdict']}  portes {''.join(k if v else k.lower() + '✗' for k, v in gates.items())}")
        for kind, lab in (("ref", "coûts de référence"), ("stress", "spread triplé")):
            for p in PERIODS:
                r = out[f"{kind}_{p}"]
                print(f"   {lab:<18} {p} : Sharpe {r['sharpe']:5.2f} (champion {r['champion']:5.2f}, écart {r['ecart']:+5.2f}) | rendement {r['rdt']:6.2f} % "
                      f"(champion {r['rdt_champion']:6.2f} %) | creux {r['creux']:4.1f} % ({r['creux_champion']:4.1f} %) | vol/jour {r['vol_jour']:.3f} %")
        print(f"   tirages où la variante bat le champion : {pwin * 100:.1f} % | écart de Sharpe, intervalle 90 % : [{lo:+.2f} ; {hi:+.2f}] | corrélation {out['correlation']}")
    return out


if __name__ == "__main__":
    r0 = score(champion, "champion contre lui-même")
    assert r0["ref_D"]["ecart"] == 0 and r0["ref_V"]["ecart"] == 0
    score(variant(trail=2), "sortie sur le prix moyen seul")
    score(variant(trail=2, xstep=15), "sortie sur le prix moyen seul, contrôlée toutes les 15 minutes")
