"""Voisinage du candidat L (comite, 15 min, 8-15h, sans partiel) : votes minimum 2/3/4 x ecart 10/15/20 min x Bollinger de base 1,25/1,5/1,75,
a la mise calibree de L. Porte : >= 70 % de voisins rentables sur chaque periode."""
import itertools, numpy as np, pandas as pd, v6lib as v, v14lib as F
from v15_multi import ddp95, cagr
CK = dict(spread_add=-8, spread_floor=1, comm_pts=7, pc_f=0.0)
cache = {}
def base(src, bb0):
    if (src, bb0) not in cache:
        X, m1 = v.build_features(src)
        T = F.simulate(X, m1, F.signals(X, prev=4.0, bb=bb0), **CK)
        prev = X.prev_rng.values[T.i]; z = X.bb.values[T.i]; tr = X.h1_d50.values[T.i] < 0; n = np.zeros(len(T))
        for t in (0, 1):
            for p in (4.0, 5.0, 6.0):
                for b in (bb0, bb0 + 0.5):
                    ok = (prev >= p) & (z > b)
                    if t: ok &= tr
                    n += ok
        T["v"] = n; cache[(src, bb0)] = T
    return cache[(src, bb0)]
def run(src, minv, gap, bb0):
    T = base(src, bb0); P = F.book(T[T.v >= minv], 10, 10, gap); P["w"] = P.w * P.v / 12.0; return P
risk = 0.477
rows = []
for minv, gap, bb0 in itertools.product((2, 3, 4), (600, 900, 1200), (1.25, 1.5, 1.75)):
    P = run("MT5", minv, gap, bb0); P = P[P.time < 1767225600]; Q = run("2026", minv, gap, bb0)
    rows.append(dict(votes=minv, ecart_min=gap // 60, bb=bb0, pos_an=round(len(P) / 19), c0718=round(cagr(P[P.year <= 2018], risk), 1),
                     c1925=round(cagr(P[P.year >= 2019], risk), 1), dd_p95=round(ddp95(P, risk), 1),
                     g26=round((np.prod(1 + Q.R.values * Q.w.values * risk / 100) - 1) * 100, 1)))
R = pd.DataFrame(rows); pd.set_option("display.width", 200); print(R.to_string(index=False))
print(f"rentables 2007-2018 : {(R.c0718 > 0).mean()*100:.0f} % ; 2019-2025 : {(R.c1925 > 0).mean()*100:.0f} % ; 2026 : {(R.g26 > 0).mean()*100:.0f} % ; "
      f"CAGR 07-18 median {R.c0718.median():.1f} (min {R.c0718.min():.1f}) ; 19-25 median {R.c1925.median():.1f} (min {R.c1925.min():.1f})")
