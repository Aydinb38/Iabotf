"""Hypothese pre-enregistree (recherche A : A08, A09) : les sur-reactions journalieres en FX se prolongent ; vendre un rebond
un jour ou l'euro monte deja fortement est moins bon. Veto si (cloture - ouverture du jour) > k ATR H1, k = 2 ou 3 (fixe a l'avance).
Apprentissage 2007-2018, verification 2019-2025 et 2026. 2 essais."""
import numpy as np, pandas as pd, v6lib as v, v14lib as F
CK = dict(spread_add=-8, spread_floor=1, comm_pts=7)
for src in ("MT5", "2026"):
    X, m1 = v.build_features(src); base = F.signals(X)
    for k in (None, 3.0, 2.0):
        m = base if k is None else base & (X.d_open.values <= k)
        P = F.book(F.simulate(X, m1, m, **CK)); rw = P.R * P.w
        per = np.where(P.year <= 2018, "07-18", np.where(P.year <= 2025, "19-25", "2026"))
        g = rw.groupby(per).agg(["size", "sum", "mean"]).round(3)
        print(src, "aucun veto" if k is None else f"veto si hausse du jour > {k} ATR", g.to_dict("index"))
