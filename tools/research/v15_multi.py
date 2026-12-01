"""v15 : « plus de trades » - idees de la v14 (comite de 12 variantes, entrees toutes les 5 min, plus de positions/jour,
sans encaissement partiel) testees dans la v11, A RISQUE EGAL.
Methode : mise de base calibree sur 2007-2018 pour un drawdown Monte Carlo p95 (journees tirees au hasard) de 20 %,
puis rendement annuel 2007-2018 (choix), 2019-2025 et 2026 (verification). Couts IC Markets Raw."""
import numpy as np, pandas as pd, v6lib as v, v14lib as F
CK = dict(spread_add=-8, spread_floor=1, comm_pts=7)
rng = np.random.default_rng(3)

def votes(X, idx):
    prev = X.prev_rng.values[idx]; z = X.bb.values[idx]; tr = X.h1_d50.values[idx] < 0   # tendance H1 baissiere (cloture < EMA50)
    n = np.zeros(len(idx))
    for t in (0, 1):
        for p in (4.0, 5.0, 6.0):
            for b in (1.5, 2.0):
                ok = (prev >= p) & (z > b)
                if t == 1: ok &= tr
                n += ok
    return n

def run(src, comm=False, gap=900, maxday=10, maxpos=10, h1=15, pc=True, minv=3):
    X, m1 = v.build_features(src)
    if comm:
        m = F.signals(X, prev=4.0, bb=1.5, h1=h1)
    else:
        m = F.signals(X, h1=h1)
    kw = dict(CK) if pc else dict(CK, pc_f=0.0)
    T = F.simulate(X, m1, m, **kw)
    if comm:
        T["v"] = votes(X, T.i.values); T = T[T.v >= minv].copy()
    P = F.book(T, maxpos, maxday, gap)
    if comm: P["w"] = P.w * P.v / 12.0
    return P

def ddp95(P, risk, sims=500):
    d = (P.R * P.w * risk / 100).groupby(P.day).sum().values
    idx = rng.integers(0, len(d), (sims, len(d))); eq = np.cumprod(1 + d[idx], axis=1)
    return np.percentile((1 - eq / np.maximum.accumulate(np.maximum(eq, 1), axis=1)).max(axis=1), 95) * 100

def cagr(P, risk):
    if len(P) == 0: return np.nan
    Q = P.sort_values("exit_t"); eq = np.prod(1 + Q.R.values * Q.w.values * risk / 100)
    yrs = max((Q.time.max() - Q.time.min()) / 86400 / 365.25, 0.01)
    return (eq ** (1 / yrs) - 1) * 100

if __name__ == "__main__":
    V = {"A v11 (reference)": dict(),
         "B v11 + entrees toutes les 5 min": dict(gap=300),
         "C v11 + 5 min + 20 positions/jour": dict(gap=300, maxday=20, maxpos=20),
         "D v11 sans partiel": dict(pc=False),
         "E comite (v14) 15 min, 8-15h, partiel": dict(comm=True),
         "F comite 5 min, 8-15h, partiel": dict(comm=True, gap=300),
         "G comite 5 min, 8-14h, sans partiel (= v14)": dict(comm=True, gap=300, h1=14, pc=False),
         "H comite 5 min, 8-14h, partiel": dict(comm=True, gap=300, h1=14),
         "I comite 5 min, 20 pos/jour, partiel": dict(comm=True, gap=300, maxday=20, maxpos=20)}
    rows = []
    for name, kw in V.items():
        P = run("MT5", **kw); P = P[P.time < 1767225600]; Q = run("2026", **kw)
        tr = P[P.year <= 2018]
        lo, hi = 0.02, 3.0
        for _ in range(20):
            mid = (lo + hi) / 2
            if ddp95(tr, mid) > 20: hi = mid
            else: lo = mid
        r = lo; rw = P.R * P.w
        rows.append(dict(variante=name, pos_an=round(len(P) / 19), mise=round(r, 3), PF=round(rw[rw > 0].sum() / -rw[rw < 0].sum(), 3),
                         cagr_07_18=round(cagr(tr, r), 1), cagr_19_25=round(cagr(P[P.year >= 2019], r), 1),
                         ddp95_19_25=round(ddp95(P[P.year >= 2019], r), 1), gain_2026=round((np.prod(1 + Q.R.values * Q.w.values * r / 100) - 1) * 100, 1),
                         n26=len(Q)))
    pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False))
