"""Modeles LightGBM d'essai, entraines sur des nombres tires au sort (aucune donnee de marche), et vecteurs d'entree."""
from __future__ import annotations

from pathlib import Path

import lightgbm as lgb
import numpy as np

from .exporter import Modele

GRAINE = 20261222
NB_VARIABLES = 20
CATEGORIES = [18, 19]                  # colonnes traitees comme categories dans le modele « categories »
LIMITES = np.array([0.0, -0.0, np.nan, np.inf, -np.inf, 1e-35, -1e-35, float(np.float32(1e-35)), 1.1e-35, -1.1e-35, 5e-324,
                    -5e-324, 2.2250738585072014e-308, 1e-300, -1e-300, 1e300, -1e300, 1.7976931348623157e308,
                    -1.7976931348623157e308, 1e-20, -1e-20, 1.0, -1.0, -0.5, 0.5, 31.0, 32.0, 63.9, 1e6, 2147483647.0,
                    2147483648.0, 1e18, -2147483649.0])

# numeros de categorie tres grands : au-dela de 2 097 151, un ensemble de categories depasse 65 535 mots de 32 bits
GRANDES = np.array([3, 70000, 2097151, 2097152, 2100000, 3000000, 9000001])
AVEC_GRANDES = {"grandes_categories"}

BASE = {"verbosity": -1, "num_threads": 1, "seed": GRAINE, "deterministic": True, "force_row_wise": True,
        "learning_rate": 0.05, "num_leaves": 31, "min_data_in_leaf": 5, "min_sum_hessian_in_leaf": 0.0}
# nom : (reglages, nombre d'arbres, colonnes de categories)
MODELES = {
    "classes": ({"objective": "binary"}, 300, []),
    "regression": ({"objective": "regression"}, 300, []),
    "zero_absent": ({"objective": "binary", "zero_as_missing": True, "sigmoid": 0.7}, 200, []),
    "sans_absent": ({"objective": "binary", "use_missing": False}, 200, []),
    "categories": ({"objective": "regression_l1", "min_data_per_group": 5, "cat_smooth": 1.0}, 200, CATEGORIES),
    "foret": ({"objective": "binary", "boosting": "rf", "bagging_fraction": 0.6, "bagging_freq": 1}, 100, []),
    "foret_regression": ({"objective": "regression", "boosting": "rf", "bagging_fraction": 0.6, "bagging_freq": 1}, 60, []),
    "grandes_categories": ({"objective": "regression", "num_leaves": 15, "min_data_per_group": 1, "cat_smooth": 0.1}, 20, [19]),
}


def nombres(rng, n: int, grandes: bool = False) -> np.ndarray:
    """Entrees d'allure variee : gaussiennes, entiers, prix a deux decimales, tres grandes et tres petites echelles, trous."""
    x = rng.standard_normal((n, NB_VARIABLES))
    x[:, 4:7] = rng.integers(-5, 30, size=(n, 3))
    x[:, 7:10] = np.round(20000 + 50 * x[:, 7:10], 2)
    x[:, 10] = np.exp(8 * x[:, 10])
    x[:, 11] = x[:, 11] * 1e-9
    x[:, 18:20] = rng.integers(0, [12, 70], size=(n, 2))
    x[rng.random(x.shape) < 0.05] = 0.0
    x[rng.random(x.shape) < 0.05] = np.nan
    if grandes:
        x[:, 19] = np.where(np.isnan(x[:, 19]), np.nan, rng.choice(GRANDES, n))
    return x


def cible(rng, x: np.ndarray) -> np.ndarray:
    v = np.nan_to_num(x)
    s = v[:, 0] - 0.5 * v[:, 1] * v[:, 2] + 0.1 * v[:, 4] + (v[:, 7] > 20010) + np.isin(v[:, 18], [2, 5, 7]) + 0.02 * v[:, 19]
    return s + rng.standard_normal(x.shape[0])


def entrainer(chemin: Path, reglages: dict, arbres: int, categories=(), lignes: int = 20000, grandes: bool = False):
    rng = np.random.default_rng(GRAINE)
    x = nombres(rng, lignes, grandes)
    y = cible(rng, x)
    if grandes:
        y += 2.0 * np.isin(x[:, 19], [3, 2100000, 9000001])
    p = BASE | reglages
    if p["objective"] == "binary":
        y = (y > np.median(y)).astype(float)
    jeu = lgb.Dataset(x, y, categorical_feature=list(categories), params={"verbosity": -1})
    lgb.train(p, jeu, arbres).save_model(chemin)
    return lgb.Booster(model_file=str(chemin))


def vecteurs(rng, m: Modele, n: int, grandes: bool = False):
    """n vecteurs : un tiers tires au sort, un tiers avec des valeurs exactement sur un seuil du modele ou juste a cote,
    un tiers avec des valeurs limites. Rend (vecteurs, compte des valeurs de chaque sorte)."""
    x = nombres(rng, n, grandes)
    if grandes:                                             # aussi des numeros voisins, inconnus du modele
        x[:, 19] += rng.integers(-1, 2, n) * (rng.random(n) < 0.3)
    noeuds = np.flatnonzero((m.regle & 1) == 0)
    tiers = n // 3
    # valeurs sur un seuil : dans chaque vecteur du deuxieme tiers, huit noeuds tires au sort imposent la valeur de leur variable
    lignes = np.repeat(np.arange(tiers, 2 * tiers), 8)
    q = rng.choice(noeuds, size=lignes.size)
    q[:noeuds.size] = noeuds[:q.size]                       # tous les noeuds passent au moins une fois
    cote = rng.integers(-1, 2, size=lignes.size)
    s = m.seuil[q]
    with np.errstate(over="ignore"):                        # au-dessus du plus grand nombre : l'infini
        x[lignes, m.variable[q]] = np.where(cote == 0, s, np.nextafter(s, np.where(cote > 0, np.inf, -np.inf)))
    cases = rng.random((n - 2 * tiers, x.shape[1])) < 0.3
    x[2 * tiers:][cases] = rng.choice(LIMITES, size=int(cases.sum()))
    return x, {"vecteurs": n, "tires_au_sort": tiers, "avec_valeurs_sur_un_seuil_ou_juste_a_cote": tiers,
               "valeurs_posees_sur_ou_a_cote_d_un_seuil": int(lignes.size), "avec_valeurs_limites": n - 2 * tiers,
               "valeurs_limites_posees": int(cases.sum()), "seuils_du_modele": int(noeuds.size)}
