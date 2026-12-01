"""v15 (2e lot, 9 variantes fixees a l'avance) : autour de la logique v14 sans partiel. Meme methode que v15_multi.py."""
import numpy as np, pandas as pd
from v15_multi import run, ddp95, cagr
V = {"G v14 : comite, 5 min, 8-14h, sans partiel, 3 votes": dict(comm=True, gap=300, h1=14, pc=False),
     "J v11 sans partiel, 8-14h": dict(pc=False, h1=14),
     "K v11 sans partiel, 5 min": dict(pc=False, gap=300),
     "L comite, 15 min, 8-15h, sans partiel": dict(comm=True, pc=False),
     "M comite, 5 min, 8-15h, sans partiel": dict(comm=True, gap=300, pc=False),
     "N comite 5 min 8-14h sans partiel, 2 votes": dict(comm=True, gap=300, h1=14, pc=False, minv=2),
     "O comite 5 min 8-14h sans partiel, 4 votes": dict(comm=True, gap=300, h1=14, pc=False, minv=4),
     "P comite 5 min 8-14h sans partiel, 6 votes": dict(comm=True, gap=300, h1=14, pc=False, minv=6),
     "Q comite 10 min 8-14h sans partiel, 3 votes": dict(comm=True, gap=600, h1=14, pc=False),
     "R comite 5 min 8-14h sans partiel, 15 pos/jour": dict(comm=True, gap=300, h1=14, pc=False, maxday=15, maxpos=15)}
rows = []
for name, kw in V.items():
    P = run("MT5", **kw); P = P[P.time < 1767225600]; Q = run("2026", **kw); tr = P[P.year <= 2018]
    lo, hi = 0.02, 3.0
    for _ in range(20):
        mid = (lo + hi) / 2
        if ddp95(tr, mid) > 20: hi = mid
        else: lo = mid
    r = lo; rw = P.R * P.w
    yr = rw.groupby(P.year).sum()
    rows.append(dict(variante=name, pos_an=round(len(P) / 19), mise=round(r, 3), PF=round(rw[rw > 0].sum() / -rw[rw < 0].sum(), 3),
                     win=round((P.R > 0).mean() * 100, 1), cagr_07_18=round(cagr(tr, r), 1), cagr_19_25=round(cagr(P[P.year >= 2019], r), 1),
                     ddp95_19_25=round(ddp95(P[P.year >= 2019], r), 1), gain_2026=round((np.prod(1 + Q.R.values * Q.w.values * r / 100) - 1) * 100, 1),
                     annees_neg=int((yr < 0).sum())))
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False))
