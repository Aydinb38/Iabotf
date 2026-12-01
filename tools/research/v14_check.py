"""Controle de fidelite du simulateur rapide v14 face a l'emulateur (vrai code MQL5) sur 2007-2025."""
import sys, numpy as np, pandas as pd, v6lib as v, v14lib as F
X, m1 = v.build_features("MT5")
T = F.simulate(X, m1, F.signals(X))
P = F.book(T)
P = P[P.time < 1767225600]
print(pd.DataFrame([F.summary(P, 0.39, "rapide v14")]).to_string())
E = pd.read_csv(sys.argv[1])
E["R2"] = E.profit / E.risk_money
print("emulateur : n=%d win=%.1f%%  somme(profit/risque)=%.1f" % (len(E), (E.profit > 0).mean() * 100, E.R2.sum()))
print("rapide    : somme R pondere = %.1f, somme R non pondere = %.1f" % ((P.R * P.w).sum(), P.R.sum()))
y = P.groupby("year").apply(lambda g: (g.R * g.w).sum()).round(1)
E["year"] = E.open_time.str[:4].astype(int)
ye = E.groupby("year").apply(lambda g: (g.profit / g.risk_money * 1).sum()).round(1)
print(pd.DataFrame({"rapide_Rw": y, "emu_R_par_trade": ye, "n_rapide": P.groupby("year").size(), "n_emu": E.groupby("year").size()}).to_string())
