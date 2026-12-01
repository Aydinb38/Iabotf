"""Stop 3,0 vs 3,5 ATR (choisi 26 fois sur 34 par le walk-forward) et variante haute precision, par semestre + 2026 avr-sep."""
import numpy as np, pandas as pd, v6lib as v, v14lib as F
CK = dict(spread_add=-8, spread_floor=1, comm_pts=7)
V = {"v10 SL3.0": dict(), "SL3.5": dict(slk=3.5), "SL3.5 partiel +0.7R": dict(slk=3.5, pc_r=0.7),
     "SL3.0 partiel +0.7R": dict(pc_r=0.7), "SL4.0": dict(slk=4.0)}
out = {}
for src in ("MT5", "2026"):
    X, m1 = v.build_features(src); mask = F.signals(X)
    for name, kw in V.items():
        P = F.book(F.simulate(X, m1, mask, **{**CK, **kw}))
        out[(src, name)] = P
rows = []
for name in V:
    P = out[("MT5", name)]; P = P[P.time < 1767225600]; rw = P.R * P.w
    half = pd.to_datetime(P.time, unit="s").dt.year * 2 + (pd.to_datetime(P.time, unit="s").dt.month > 6)
    sem = rw.groupby(half.values).sum()
    Q = out[("2026", name)]; q = Q.R * Q.w
    rows.append(dict(variante=name, PF=round(rw[rw > 0].sum() / -rw[rw < 0].sum(), 3), Rw_par_an=round(rw.sum() / 19, 1),
                     sem_pos=f"{(sem > 0).sum()}/{len(sem)}", win_pos=round((P.R > 0).mean() * 100, 1),
                     win_deals=round(P.wins.sum() / P.deals.sum() * 100, 1), n26=len(Q), Rw26=round(q.sum(), 1),
                     PF26=round(q[q > 0].sum() / -q[q < 0].sum(), 2), win26=round(Q.wins.sum() / Q.deals.sum() * 100, 1)))
    out[name] = sem
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string())
b = out["v10 SL3.0"]
for name in ["SL3.5", "SL4.0", "SL3.5 partiel +0.7R"]:
    d = out[name] - b
    print(f"{name} bat v10 sur {(d > 0).sum()}/{len(d)} semestres (2007-2025)")
