"""Hypothese ecrite AVANT le test (Osler 2000, 2003) : les ordres take-profit se regroupent sur les niveaux ronds (xx00, xx50) ;
un rebond qui cale juste SOUS un niveau rond devrait mieux se retourner ; un prix qui vient de FRANCHIR un niveau rond vers le haut
(stops d'achat declenches) devrait continuer -> ventes moins bonnes. Test : apprentissage 2007-2018, verification 2019-2025 et 2026.
Un seul essai (2 seuils fixes a l'avance : 5 pips sous / 5 pips au-dessus)."""
import numpy as np, pandas as pd, v6lib as v, v14lib as F
CK = dict(spread_add=-8, spread_floor=1, comm_pts=7)
for src in ("MT5", "2026"):
    X, m1 = v.build_features(src)
    T = F.simulate(X, m1, F.signals(X), **CK)
    c = X.close.values[T.i]
    lvl = np.floor(c / 0.005) * 0.005          # niveau rond (50 pips) juste en dessous
    above = (c - lvl) * 1e4                     # pips au-dessus du dernier niveau rond
    below = (lvl + 0.005 - c) * 1e4             # pips sous le prochain niveau rond
    T["zone"] = np.select([below <= 5, above <= 5], ["juste sous un niveau rond", "juste au-dessus (franchi)"], "ailleurs")
    P = F.book(T)
    P["per"] = np.where(P.year <= 2018, "2007-2018", np.where(P.year <= 2025, "2019-2025", "2026"))
    g = P.groupby(["per", "zone"]).apply(lambda d: pd.Series(dict(n=len(d), expR=round((d.R * d.w).mean(), 4),
                                                                    win=round((d.R > 0).mean() * 100, 1))))
    print(src); print(g.to_string())
