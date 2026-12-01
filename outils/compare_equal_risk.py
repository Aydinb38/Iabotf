#!/usr/bin/env python3
"""Compare deux robots A RISQUE EGAL : rendements journaliers reels (P&L du jour / capital du debut de journee),
multiplicateur de mise m calibre pour que le drawdown Monte Carlo p95 (journees tirees au hasard, horizon = historique)
atteigne la cible ; puis rendement annuel historique et Monte Carlo 1 an a ce meme risque.
usage : compare_equal_risk.py --cible 20 nom1=trades1.csv nom2=trades2.csv   (CSV emulateur : close_time, profit)"""
import argparse, numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--cible", type=float, default=20.0); ap.add_argument("--depot", type=float, default=2000.0)
ap.add_argument("--depuis", default=None); ap.add_argument("--jusqua", default=None); ap.add_argument("fichiers", nargs="+")
a = ap.parse_args(); rng = np.random.default_rng(11)
def daily(path):
    T = pd.read_csv(path); col = "profit" if "profit" in T else "net_pnl"
    t = pd.to_datetime(T.close_time, format="%Y.%m.%d %H:%M:%S"); T = T.assign(t=t).sort_values("t")
    if a.depuis: T = T[T.t >= a.depuis]
    if a.jusqua: T = T[T.t < a.jusqua]
    eq = a.depot + T[col].cumsum().shift(fill_value=0.0)
    d = T.t.dt.normalize(); r = (T[col].groupby(d).sum() / eq.groupby(d).first())
    yrs = (T.t.max() - T.t.min()).days / 365.25
    return r.values, yrs, len(T)
def mcdd(r, m, sims=1500, n=None):
    n = n or len(r); idx = rng.integers(0, len(r), (sims, n)); x = r[idx] * m
    eq = np.cumprod(1 + x, axis=1); dd = (1 - eq / np.maximum.accumulate(np.maximum(eq, 1.0), axis=1)).max(axis=1)
    return np.percentile(dd, 95) * 100, eq[:, -1]
rows = []
for spec in a.fichiers:
    name, path = spec.split("=", 1); r, yrs, n = daily(path)
    lo, hi = 0.05, 5.0
    for _ in range(22):
        mid = (lo + hi) / 2
        if mcdd(r, mid, 600)[0] > a.cible: hi = mid
        else: lo = mid
    m = lo; p95, _ = mcdd(r, m)
    eq = np.cumprod(1 + r * m); hdd = (1 - eq / np.maximum.accumulate(eq)).max() * 100
    _, fin1 = mcdd(r, m, 4000, int(len(r) / yrs))
    rows.append(dict(robot=name, positions=n, jours=len(r), mult_mise=round(m, 2), cagr_hist=round((eq[-1] ** (1 / yrs) - 1) * 100, 1),
                     dd_hist=round(hdd, 1), dd_p95_MC=round(p95, 1), gain_1an_med=round((np.median(fin1) - 1) * 100, 1),
                     gain_1an_p05=round((np.percentile(fin1, 5) - 1) * 100, 1), perte_1an_proba=round((fin1 < 1).mean() * 100, 1)))
pd.set_option("display.width", 220); print(f"Cible : drawdown Monte Carlo p95 = {a.cible} % (horizon = historique complet)")
print(pd.DataFrame(rows).to_string(index=False))
