"""Robustesse : voisinage (+-1 pas sur chacun des 5 parametres) des reglages v10 et des reglages medians du walk-forward,
sur 2007-2025 (couts IC Markets Raw) et par periode. Porte : >= 70 % des voisins rentables."""
import itertools, numpy as np, pandas as pd, v6lib as v, v14lib as F
X, m1 = v.build_features("MT5")
CK = dict(spread_add=-8, spread_floor=1, comm_pts=7)
G = dict(rsi=[55, 60, 65, 70, 75, 80], bb=[0.5, 1.0, 1.5, 2.0, 2.5], slk=[2.0, 2.5, 3.0, 3.5, 4.0], prev=[0, 4, 6, 8, 10], volr=[0.8, 0.9, 1.0, 1.2, 0])
base = F.signals(X, rsi=55, bb=0.5, prev=0, volr=0)
TT = {}
for s in G["slk"]:
    T = F.simulate(X, m1, base, slk=s, **CK)
    for k, c in [("rsi", "rsi3"), ("bb", "bb"), ("prev", "prev_rng"), ("volr", "volr")]: T[k] = X[c].values[T.i]
    TT[s] = T.sort_values("entry_t").reset_index(drop=True)
def run(c):
    rsi, bb, slk, prev, volr = c; T = TT[slk]
    m = (T.rsi > rsi) & (T.bb > bb) & (T.prev >= prev)
    if volr > 0: m &= T.volr <= volr
    P = F.book(T[m.values]); rw = P.R * P.w
    per = lambda a, b: round(rw[(P.year >= a) & (P.year <= b)].sum(), 1)
    return dict(c=c, n=len(P), PF=round(rw[rw > 0].sum() / -rw[rw < 0].sum(), 3), Rw=round(rw.sum(), 1), R07_12=per(2007, 2012),
                R13_18=per(2013, 2018), R19_25=per(2019, 2025), win=round((P.R > 0).mean() * 100, 1), dd=round(F.equity(P, 0.39)[1], 1))
names = list(G)
for label, c0 in [("v10", (65, 1.5, 3.0, 6, 1.0)), ("WF median", (65, 2.0, 3.5, 8, 0.9)), ("WF derniere fenetre", (60, 2.0, 3.5, 4, 0.9))]:
    rows = []
    for d in itertools.product([-1, 0, 1], repeat=5):
        cc = []
        for n, val, dd in zip(names, c0, d):
            j = G[n].index(val) + dd
            if j < 0 or j >= len(G[n]): break
            cc.append(G[n][j])
        else: rows.append(run(tuple(cc)))
    R = pd.DataFrame(rows); me = R[R.c == c0].iloc[0]
    print(f"== {label} {c0}: n={me.n} PF={me.PF} Rw={me.Rw} (07-12 {me.R07_12} / 13-18 {me.R13_18} / 19-25 {me.R19_25}) win={me.win}% dd={me.dd}%")
    print(f"   voisins: {len(R)} ; rentables {100*(R.Rw>0).mean():.0f}% ; PF>=1.1 {100*(R.PF>=1.1).mean():.0f}% ; positifs sur les 3 periodes {100*((R.R07_12>0)&(R.R13_18>0)&(R.R19_25>0)).mean():.0f}% ; PF median {R.PF.median():.3f} ; PF min {R.PF.min():.3f}")
