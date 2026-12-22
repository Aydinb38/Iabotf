"""Modèle d'IA simple, le même pour tous les indices (étape 2) : arbres boostés, marche en avant.

Ce que le modèle apprend : l'avantage de direction D(x) = (résultat net d'un achat − résultat net d'une vente) / 2,
en unités de volatilité, pour un trade donné (objectif, stop, durée). Chaque situation est aussi montrée « en miroir »
(vue par un vendeur, cible opposée), avec une colonne `cote` (+1 / −1) qui laisse le modèle apprendre une dissymétrie
entre hausse et baisse. Le coût attendu c(x) (spread + glissement, en unités) est ajusté à part : c = a + b × cout_sigma.

Décision : sens = signe de D ; avantage net attendu = |D| − c ; on prend le trade si l'avantage dépasse un seuil θ.
Le seuil θ (et le trade lui-même, parmi ceux proposés) est choisi sur la période de validation, jamais sur le test.
"""
from __future__ import annotations

import numpy as np

from labo.banc import calculs, indicateurs

PARAMS = dict(objective="regression", learning_rate=0.05, num_leaves=31, min_data_in_leaf=800, feature_fraction=0.6,
              bagging_fraction=0.7, bagging_freq=1, lambda_l2=10.0, max_bin=63, verbose=-1, seed=20261218,
              deterministic=True, force_row_wise=True)
TOURS_MAX = 400
ARRET = 40
UN_SUR = 3                                             # sous-échantillon d'entraînement : une décision sur trois


def cibles(d: dict, tp: float, sl: float, duree: int) -> dict:
    """Résultats nets (en points) d'un achat et d'une vente, durées, et lignes utilisables."""
    pa, ca, da = calculs.issue(d, tp, sl, duree, +1)
    pv, cv, dv = calculs.issue(d, tp, sl, duree, -1)
    u = d["unite"].astype(np.float64)
    ok = calculs.eligibles(d, duree) & np.isfinite(pa) & np.isfinite(pv) & (u > 0)
    return {"pa": pa, "pv": pv, "da": da, "dv": dv, "ok": ok, "tp": tp, "sl": sl, "duree": duree}


def _empiler(X: np.ndarray, y_dir: np.ndarray):
    n = X.shape[0]
    A = np.empty((2 * n, X.shape[1] + 1), np.float32)
    A[:n, :-1] = X
    A[:n, -1] = 1.0
    A[n:, :-1] = indicateurs.miroir(X)
    A[n:, -1] = -1.0
    return A, np.concatenate([y_dir, -y_dir]).astype(np.float32)


def predire_direction(modele, X: np.ndarray, n_arbres: int | None = None) -> np.ndarray:
    n = X.shape[0]
    A = np.empty((n, X.shape[1] + 1), np.float32)
    A[:, :-1] = X
    A[:, -1] = 1.0
    pa = modele.predict(A, num_iteration=n_arbres)
    A[:, :-1] = indicateurs.miroir(X)
    A[:, -1] = -1.0
    pv = modele.predict(A, num_iteration=n_arbres)
    return 0.5 * (pa - pv)


def entrainer(d: dict, c: dict, ajust: np.ndarray, valid: np.ndarray, reglages: dict | None = None, fils: int = 2):
    """Entraîne le modèle de direction sur `ajust`, arrêt sur `valid`. Renvoie (modèle, coût (a, b)).

    reglages : réglages de la variante du banc (labo/banc/variantes/*.json) ; les clés `tours_max`, `arret` et `un_sur`
    règlent l'entraînement, les autres remplacent les paramètres de PARAMS."""
    import lightgbm as lgb
    r = dict(reglages or {})
    tours_max, arret, un_sur = int(r.pop("tours_max", TOURS_MAX)), int(r.pop("arret", ARRET)), int(r.pop("un_sur", UN_SUR))
    p = dict(PARAMS)
    p.update(r)
    for cle in ("num_leaves", "min_data_in_leaf", "max_bin", "bagging_freq", "seed"):
        p[cle] = int(p[cle])
    p["num_threads"] = fils
    X = d["X"]
    u = d["unite"].astype(np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):         # les lignes sans unité ne sont pas « ok » : jamais lues
        ya_u, yv_u = c["pa"] / u, c["pv"] / u                    # résultats en unités
    y = 0.5 * (ya_u - yv_u)
    borne = max(c["tp"], c["sl"]) + 1.0
    y = np.clip(y, -borne, borne)
    ia = np.where(ajust & c["ok"])[0][::un_sur]
    iv = np.where(valid & c["ok"])[0][::un_sur]
    noms = list(d["noms"]) + ["cote"]
    A, ya = _empiler(X[ia], y[ia])
    V, yv = _empiler(X[iv], y[iv])
    da = lgb.Dataset(A, ya, feature_name=noms, free_raw_data=True)
    dv = lgb.Dataset(V, yv, reference=da)
    m = lgb.train(p, da, num_boost_round=tours_max, valid_sets=[dv], callbacks=[lgb.early_stopping(arret, verbose=False)])
    # coût attendu (spread + glissement) en unités : droite ajustée sur les lignes d'entraînement
    cs = X[ia, d["noms"].index("cout_sigma")].astype(np.float64)
    s = -0.5 * (ya_u[ia] + yv_u[ia])
    b, a = np.polyfit(cs, s, 1)
    return m, (float(a), float(b))


def avantage(d: dict, modele, cout: tuple, masque: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(sens, avantage net attendu en unités) pour les lignes du masque."""
    X = d["X"][masque]
    D = predire_direction(modele, X, modele.best_iteration or None)
    cs = X[:, d["noms"].index("cout_sigma")].astype(np.float64)
    return np.where(D >= 0, 1, -1).astype(np.int8), np.abs(D) - (cout[0] + cout[1] * cs)


def trades(d: dict, c: dict, idx: np.ndarray, sens: np.ndarray, avant: np.ndarray, seuil: float,
           risque: float = calculs.RISQUE) -> dict:
    """Trades pris (une position à la fois) parmi les lignes `idx` dont l'avantage attendu dépasse `seuil`."""
    cand = (avant >= seuil) & c["ok"][idx]
    duree = np.where(sens > 0, c["da"][idx], c["dv"][idx])
    pris = calculs.une_a_la_fois(d["t_dec"][idx], duree, cand)
    k = idx[pris]
    s = sens[pris]
    pnl = np.where(s > 0, c["pa"][k], c["pv"][k])
    sous = {key: d[key][k] for key in ("prix", "unite")}
    r = calculs.rendement(sous, pnl, c["sl"], risque=risque)
    return {"k": k, "sens": s, "pnl": pnl, "r": r, "jour": d["jour"][k].astype(np.int64), "duree": duree[pris]}
