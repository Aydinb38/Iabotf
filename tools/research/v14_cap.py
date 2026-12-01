"""Plafond de risque ouvert total (somme des mises des positions ouvertes <= plafond x mise de base).
Les 10 positions d'une journee forment un seul pari correle (recherche B/C) : le plafond reduit-il la queue du drawdown
(Monte Carlo par journees) plus que le gain ? Couts IC Markets Raw, 2007-2025."""
import numpy as np, pandas as pd, v6lib as v, v14lib as F
from numba import njit
@njit(cache=True)
def select_cap(st, xt, day, w, maxpos, maxday, gap, cap):
    n = len(st); acc = np.zeros(n, np.bool_); ox = np.full(64, -1, np.int64); ow = np.zeros(64); last = -10**12; cday = -1; cnt = 0
    for k in range(n):
        if day[k] != cday: cday = day[k]; cnt = 0
        if cnt >= maxday or st[k] - last < gap: continue
        nopen = 0; s = 0.0
        for q in range(64):
            if ox[q] > st[k]: nopen += 1; s += ow[q]
        if nopen >= maxpos or s + w[k] > cap + 1e-9: continue
        for q in range(64):
            if ox[q] <= st[k]: ox[q] = xt[k]; ow[q] = w[k]; break
        acc[k] = True; last = st[k]; cnt += 1
    return acc
X, m1 = v.build_features("MT5")
T = F.simulate(X, m1, F.signals(X), spread_add=-8, spread_floor=1, comm_pts=7).sort_values("entry_t").reset_index(drop=True)
T["w"] = T.h.map(F.HWB).fillna(1.0); T = T[T.time < 1767225600].reset_index(drop=True)
rng = np.random.default_rng(1)
def mc_dd(P, risk, sims=2000):
    d = (P.R * P.w * risk / 100).groupby(P.day).sum().values; out = []
    for _ in range(sims):
        x = d[rng.integers(0, len(d), len(d))]; eq = np.cumprod(1 + x); out.append((1 - eq / np.maximum.accumulate(eq)).max())
    return np.percentile(out, 95) * 100
rows = []
for cap in (99, 8, 6, 5, 4, 3):
    acc = select_cap(T.entry_t.values, T.exit_t.values, T.day.values, T.w.values, 10, 10, 900, float(cap))
    P = T[acc]
    lo, hi = 0.01, 3.0
    for _ in range(25):
        mid = (lo + hi) / 2
        if mc_dd(P, mid, 600) > 15: hi = mid
        else: lo = mid
    eq, dd = F.equity(P, lo)
    rows.append(dict(plafond=("aucun" if cap == 99 else f"{cap} x mise"), n=len(P), mise_p95dd15=round(lo, 3), cagr=round((eq[-1] ** (1 / 19) - 1) * 100, 1),
                     dd_hist=round(dd, 1), PF=round((P.R * P.w)[P.R > 0].sum() / -(P.R * P.w)[P.R < 0].sum(), 3)))
print(pd.DataFrame(rows).to_string())
