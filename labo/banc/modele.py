"""Modèle d'IA simple, le même pour tous les indices (étape 2) : arbres boostés, marche en avant.

Ce que le modèle apprend : l'avantage de direction D(x) = (résultat net d'un achat − résultat net d'une vente) / 2,
en unités de volatilité, pour un trade donné (objectif, stop, durée). Chaque situation est aussi montrée « en miroir »
(vue par un vendeur, cible opposée), avec une colonne `cote` (+1 / −1) qui laisse le modèle apprendre une dissymétrie
entre hausse et baisse. Le coût attendu c(x) (spread + glissement, en unités) est ajusté à part : c = a + b × cout_sigma.

Décision : sens = signe de D ; avantage net attendu = |D| − c ; on prend le trade si l'avantage dépasse un seuil θ.
Le seuil θ (et le trade lui-même, parmi ceux proposés) est choisi sur la période de validation, jamais sur le test.

Deuxième usage, `entrainer_filtre` : la règle simple donne le sens, le modèle apprend le gain net de SON trade et dit s'il vaut
la peine. Il n'apprend que sur les minutes où la règle donne un signal, vues dans le sens du trade (miroir pour une vente).

Un modèle appris est tout de suite écrit en texte puis relu (`figer`) : le banc, la recette et le générateur du champion prédisent
donc avec le même objet, au bit près.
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
LIGNES_FILTRE = 3000                                   # signaux d'une règle exigés pour apprendre à les filtrer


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


def _predire(modele, A: np.ndarray) -> np.ndarray:
    return np.asarray(modele.predict(A, num_threads=getattr(modele, "fils_de_prediction", 1)), dtype=np.float64)


def predire_direction(modele, X: np.ndarray) -> np.ndarray:
    n = X.shape[0]
    A = np.empty((n, X.shape[1] + 1), np.float32)
    A[:, :-1] = X
    A[:, -1] = 1.0
    pa = _predire(modele, A)
    A[:, :-1] = indicateurs.miroir(X)
    A[:, -1] = -1.0
    pv = _predire(modele, A)
    return 0.5 * (pa - pv)


def relire(texte: str, fils: int = 1):
    """Modèle relu de son texte. Le nombre de fils ne change que la vitesse."""
    import lightgbm as lgb
    m = lgb.Booster(model_str=texte)
    m.fils_de_prediction = int(fils)
    return m


def figer(m, fils: int = 1) -> tuple:
    """(texte, modèle relu de ce texte), réduit aux arbres gardés par l'arrêt anticipé."""
    texte = m.model_to_string(num_iteration=m.best_iteration or -1)
    return texte, relire(texte, fils)


def _reglages(reglages: dict | None, fils: int) -> tuple[dict, int, int, int]:
    """(paramètres du modèle, arbres au plus, patience de l'arrêt, une ligne sur combien).

    Les clés `tours_max`, `arret` et `un_sur` de la variante règlent l'entraînement, les autres remplacent celles de PARAMS."""
    r = dict(reglages or {})
    tours_max, arret, un_sur = int(r.pop("tours_max", TOURS_MAX)), int(r.pop("arret", ARRET)), int(r.pop("un_sur", UN_SUR))
    p = PARAMS | r
    for cle in ("num_leaves", "min_data_in_leaf", "max_bin", "bagging_freq", "seed"):
        p[cle] = int(p[cle])
    return p | {"num_threads": int(fils)}, tours_max, arret, un_sur


def _apprendre(p: dict, noms: list[str], A, ya, V, yv, tours_max: int, arret: int):
    import lightgbm as lgb
    da = lgb.Dataset(A, ya, feature_name=noms, free_raw_data=True)
    dv = lgb.Dataset(V, yv, reference=da)
    return lgb.train(p, da, num_boost_round=tours_max, valid_sets=[dv], callbacks=[lgb.early_stopping(arret, verbose=False)])


def entrainer(d: dict, c: dict, ajust: np.ndarray, valid: np.ndarray, reglages: dict | None = None, fils: int = 2):
    """Entraîne le modèle de direction sur `ajust`, arrêt sur `valid`. Renvoie (modèle, coût (a, b))."""
    p, tours_max, arret, un_sur = _reglages(reglages, fils)
    X = d["X"]
    u = d["unite"].astype(np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):         # les lignes sans unité ne sont pas « ok » : jamais lues
        ya_u, yv_u = c["pa"] / u, c["pv"] / u                    # résultats en unités
    y = 0.5 * (ya_u - yv_u)
    borne = max(c["tp"], c["sl"]) + 1.0
    y = np.clip(y, -borne, borne)
    ia = np.where(ajust & c["ok"])[0][::un_sur]
    iv = np.where(valid & c["ok"])[0][::un_sur]
    m = _apprendre(p, list(d["noms"]) + ["cote"], *_empiler(X[ia], y[ia]), *_empiler(X[iv], y[iv]), tours_max, arret)
    # coût attendu (spread + glissement) en unités : droite ajustée sur les lignes d'entraînement
    cs = X[ia, d["noms"].index("cout_sigma")].astype(np.float64)
    s = -0.5 * (ya_u[ia] + yv_u[ia])
    b, a = np.polyfit(cs, s, 1)
    return m, (float(a), float(b))


def avantage(X: np.ndarray, noms: list[str], modele, cout) -> tuple[np.ndarray, np.ndarray]:
    """(sens, avantage net attendu en unités) de chaque ligne ; `modele` vient de `figer` ou de `relire`."""
    if X.shape[0] == 0:
        return np.zeros(0, np.int8), np.zeros(0)
    D = predire_direction(modele, X)
    cs = X[:, noms.index("cout_sigma")].astype(np.float64)
    return np.where(D >= 0, 1, -1).astype(np.int8), np.abs(D) - (cout[0] + cout[1] * cs)


def _dans_le_sens(X: np.ndarray, sens: np.ndarray) -> np.ndarray:
    """Situations vues par celui qui prend le trade : miroir pour une vente, et une colonne `cote` avec le vrai sens."""
    A = np.empty((X.shape[0], X.shape[1] + 1), np.float32)
    A[:, :-1] = np.where((sens < 0)[:, None], indicateurs.miroir(X), X)
    A[:, -1] = sens
    return A


def entrainer_filtre(d: dict, c: dict, sens: np.ndarray, ajust: np.ndarray, valid: np.ndarray, reglages: dict | None = None, fils: int = 2):
    """Modèle qui prédit le gain net (en unités) du trade d'une règle, appris sur les seules minutes où elle signale.
    Rend None s'il n'y a pas assez de signaux (LIGNES_FILTRE en apprentissage, un dixième en validation)."""
    p, tours_max, arret, un_sur = _reglages(reglages, fils)
    ia, iv = (np.where(m & c["ok"] & (sens != 0))[0][::un_sur] for m in (ajust, valid))
    if ia.shape[0] < LIGNES_FILTRE or iv.shape[0] < LIGNES_FILTRE // 10:
        return None
    borne = max(c["tp"], c["sl"]) + 1.0

    def cible(i):
        return np.clip(np.where(sens[i] > 0, c["pa"][i], c["pv"][i]) / d["unite"][i], -borne, borne).astype(np.float32)

    return _apprendre(p, list(d["noms"]) + ["cote"], _dans_le_sens(d["X"][ia], sens[ia]), cible(ia), _dans_le_sens(d["X"][iv], sens[iv]), cible(iv),
                      tours_max, arret)


def gain_attendu(modele, X: np.ndarray, sens: np.ndarray) -> np.ndarray:
    """Gain net attendu (en unités) du trade de sens donné, ligne par ligne."""
    return _predire(modele, _dans_le_sens(X, sens))
