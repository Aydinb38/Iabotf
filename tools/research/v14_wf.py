"""Walk-forward glissant (IS 24 mois, OOS 6 mois, pas 6 mois) sur les 5 parametres du robot :
RSI(3) mini, ecart Bollinger mini, stop (x ATR H1), amplitude de la veille mini (x ATR), filtre de volatilite.
Choix dans chaque fenetre IS = centre de plateau (score moyen des voisins a +-1 pas). Couts : modele IC Markets Raw.
usage : python3 v14_wf.py [cout]   cout = raw | data | raw150 | raw200"""
import sys, itertools, numpy as np, pandas as pd, v6lib as v, v14lib as F

COST = sys.argv[1] if len(sys.argv) > 1 else "raw"
X, m1 = v.build_features("MT5")
CK = {"data": dict(), "raw": dict(spread_add=-8, spread_floor=1, comm_pts=7),
      "raw150": dict(spread_add=-8, spread_floor=1, comm_pts=7 + 4.5), "raw200": dict(spread_add=-8, spread_floor=1, comm_pts=7 + 9)}[COST]
G = dict(rsi=[60, 65, 70, 75], bb=[1.0, 1.5, 2.0], slk=[2.5, 3.0, 3.5], prev=[0, 4, 6, 8], volr=[0.9, 1.0, 1.2, 0])
base = F.signals(X, rsi=min(G["rsi"]), bb=min(G["bb"]), prev=0, volr=0)
feat = {k: X[c].values for k, c in [("rsi", "rsi3"), ("bb", "bb"), ("prev", "prev_rng"), ("volr", "volr")]}
TT = {}
for s in G["slk"]:
    T = F.simulate(X, m1, base, slk=s, **CK)
    for k in feat: T[k] = feat[k][T.i]
    TT[s] = T.sort_values("entry_t").reset_index(drop=True)
combos = list(itertools.product(*G.values()))
names = list(G.keys())


def pick(T, c):
    rsi, bb, slk, prev, volr = c
    m = (T.rsi > rsi) & (T.bb > bb) & (T.prev >= prev)
    if volr > 0: m &= T.volr <= volr
    return T[m.values]


def score(P):
    if len(P) < 60: return -9.0
    rw = P.R * P.w; d = rw.groupby(P.day).sum()
    return d.mean() / d.std() * np.sqrt(len(d)) if d.std() > 0 else -9.0


months = pd.date_range("2007-01-01", "2026-01-01", freq="6MS")
rows, oos = [], []
for k in range(4, len(months) - 1):
    is0, is1, oo1 = months[k - 4], months[k], months[k + 1]
    a, b, c_ = [int(x.timestamp()) for x in (is0, is1, oo1)]
    sc = {}
    for c in combos:
        T = TT[c[2]]; T = T[(T.time >= a) & (T.time < b)]
        sc[c] = score(F.book(pick(T, c)))
    # centre de plateau : moyenne des voisins (+-1 pas dans chaque dimension)
    idx = {n: {val: i for i, val in enumerate(G[n])} for n in names}
    def neigh(c):
        out = []
        for d in itertools.product([-1, 0, 1], repeat=5):
            cc = []
            for n, val, dd in zip(names, c, d):
                j = idx[n][val] + dd
                if j < 0 or j >= len(G[n]): break
                cc.append(G[n][j])
            else: out.append(tuple(cc))
        return out
    plate = {c: np.mean([sc[x] for x in neigh(c)]) for c in combos}
    best = max(plate, key=plate.get)
    T = TT[best[2]]; Po = F.book(pick(T[(T.time >= b) & (T.time < c_)], best))
    Pi = F.book(pick(T[(T.time >= a) & (T.time < b)], best))
    Pv = F.book(pick(TT[3.0][(TT[3.0].time >= b) & (TT[3.0].time < c_)], (65, 1.5, 3.0, 6, 1.0)))
    Po["win"] = k; oos.append(Po)
    rows.append(dict(oos=str(is1.date())[:7], **dict(zip(names, best)), plateau=round(plate[best], 2), is_t=round(sc[best], 2),
                     is_Rw_an=round((Pi.R * Pi.w).sum() / 2, 1), oos_Rw_an=round((Po.R * Po.w).sum() * 2, 1),
                     oos_n=len(Po), v10_Rw_an=round((Pv.R * Pv.w).sum() * 2, 1)))
R = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(R.to_string())
O = pd.concat(oos, ignore_index=True)
O.to_csv(f"/home/user/Iabotf/reports/wf_oos_trades_{COST}.csv", index=False)
print(pd.DataFrame([F.summary(O, 0.39, f"WF OOS concatene ({COST})")]).to_string())
wfe = R.oos_Rw_an.mean() / R.is_Rw_an.mean()
print(f"WFE (R pondere annualise OOS / IS) = {wfe:.2f} ; fenetres OOS positives = {(R.oos_Rw_an > 0).mean()*100:.0f}% ; "
      f"v10 fixe sur les memes fenetres : {(R.v10_Rw_an > 0).mean()*100:.0f}% positives, moyenne {R.v10_Rw_an.mean():.1f} R/an vs WF {R.oos_Rw_an.mean():.1f}")
for n in names: print(n, R[n].value_counts().to_dict())
R.to_csv(f"/home/user/Iabotf/reports/wf_windows_{COST}.csv", index=False)
