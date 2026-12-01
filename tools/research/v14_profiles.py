"""Variantes de sortie (objectif utilisateur : > 80 % de trades gagnants) comparees a la v10, couts IC Markets Raw.
Comparaison a drawdown egal (mise de base calibree pour un drawdown historique de 15 %)."""
import numpy as np, pandas as pd, v6lib as v, v14lib as F
X, m1 = v.build_features("MT5")
CK = dict(spread_add=-8, spread_floor=1, comm_pts=7)
mask = F.signals(X)
V = {"v10 (70% a +1R, BE 0.7R, TP 2R)": dict(),
     "partiel 70% a +0.7R": dict(pc_r=0.7),
     "partiel 70% a +0.5R": dict(pc_r=0.5),
     "partiel 80% a +0.7R": dict(pc_r=0.7, pc_f=0.8),
     "partiel 70% a +0.7R, BE 0.5R": dict(pc_r=0.7, be_t=0.5),
     "TP 1R sans partiel": dict(tpR=1.0, pc_f=0.0),
     "TP 0.7R sans partiel": dict(tpR=0.7, pc_f=0.0, be_t=0.5),
     "v10 + sortie 15h des +0.15R": dict(minp=0.15),
     "v10 stop 3.5 ATR": dict(slk=3.5)}
rows = []
for name, kw in V.items():
    T = F.simulate(X, m1, mask, **{**CK, **kw}); P = F.book(T); P = P[P.time < 1767225600]
    lo, hi = 0.01, 3.0
    for _ in range(35):
        mid = (lo + hi) / 2
        if F.equity(P, mid)[1] > 15: hi = mid
        else: lo = mid
    s = F.summary(P, lo, name); s["mise_dd15"] = round(lo, 3)
    rw = P.R * P.w; s["R19_25"] = round(rw[P.year >= 2019].sum(), 1); s["R07_18"] = round(rw[P.year < 2019].sum(), 1)
    rows.append(s)
    if name.startswith("v10 (70%"): P.to_csv("/home/user/Iabotf/reports/v10_fixed_raw_trades.csv", index=False)
pd.set_option("display.width", 260)
print(pd.DataFrame(rows).drop(columns=["per_yr"]).to_string())
