"""Banc d'essai de signaux simples, le même pour tous les indices (étape 2, puis réserve de l'étape 3).

Chaque règle donne un sens (+1 achat, −1 vente, 0 rien) à chaque ouverture de bougie M1, à partir des seuls
indicateurs v1 (labo/banc/indicateurs.py). Les seuils sont en écarts-types : aucune règle n'est réglée sur un indice.
Chaque famille existe en version « suivre » et en version « contre » (sens opposé).
"""
from __future__ import annotations

import numpy as np


def regles(X: np.ndarray, noms: list[str], seulement: str | None = None) -> dict[str, tuple[str, np.ndarray]]:
    """Renvoie {nom de la règle: (famille, sens)} ; sens est un tableau int8. `seulement` : ne garder que cette règle."""
    c = {n: X[:, i] for i, n in enumerate(noms)}
    R: dict[str, tuple[str, np.ndarray]] = {}

    def ajoute(nom: str, famille: str, sens: np.ndarray, contre: bool = True) -> None:
        if seulement is not None and not seulement.startswith(nom + "_"):
            return
        s = sens.astype(np.int8)
        R[nom + "_suivre"] = (famille, s)
        if contre:
            R[nom + "_contre"] = (famille, (-s).astype(np.int8))

    # 1. élan : la variation des k dernières bougies dépasse θ écarts-types
    for k in (5, 15, 60, 240):
        z = c[f"z{k}"]
        for th in (1.0, 2.0):
            ajoute(f"elan{k}_{th:g}", "elan", np.where(z >= th, 1, np.where(z <= -th, -1, 0)))
    # 2. cassure de la fourchette des K dernières bougies
    for K in (15, 60, 240):
        p = c[f"pos{K}"]
        ajoute(f"cassure{K}", "cassure", np.where(p >= 1.0, 1, np.where(p <= 0.0, -1, 0)))
    # 3. zone de bruit (séance principale) : le mouvement depuis l'ouverture dépasse θ fois l'habitude
    zb = c["z_bruit"]
    for th in (1.0, 1.5, 2.0):
        ajoute(f"bruit_{th:g}", "zone_de_bruit", np.where(zb >= th, 1, np.where(zb <= -th, -1, 0)))
    # 4. écart à la moyenne de la journée
    dm = c["d_moy_jour"]
    for th in (0.5, 1.0):
        ajoute(f"moyenne_jour_{th:g}", "moyenne_du_jour", np.where(dm >= th, 1, np.where(dm <= -th, -1, 0)))
    # 5. niveaux de la veille : au-dessus du plus haut / au-dessous du plus bas
    ajoute("veille", "niveaux_veille", np.where(c["d_haut_veille"] > 0, 1, np.where(c["d_bas_veille"] < 0, -1, 0)))
    # 6. départ de séance : 90 premières minutes de la séance principale
    ms = c["min_seance"]
    do = c["d_ouv_seance"]
    debut = (ms >= 5) & (ms < 90)
    ajoute("depart_seance", "ouverture", np.where(debut & (do >= 1.0), 1, np.where(debut & (do <= -1.0), -1, 0)))
    # 7. cassure après compression de la volatilité
    comp = c["lv_10_45"] < -0.3
    ajoute("compression", "compression", np.where(comp & (c["pos15"] >= 1.0), 1, np.where(comp & (c["pos15"] <= 0.0), -1, 0)))
    # 8. rejet : grande mèche sur une bougie large (« contre » = on suit la mèche)
    large = c["etendue1"] >= 1.5
    ajoute("rejet_meche", "faux_depart", np.where(large & (c["meche_h1"] >= 0.6), -1, np.where(large & (c["meche_b1"] >= 0.6), 1, 0)))
    # 9. cinq bougies de suite dans le même sens
    h5 = c["hausses5"]
    ajoute("suite5", "exces", np.where(h5 >= 0.999, 1, np.where(h5 <= 0.001, -1, 0)))
    # 10. témoins : toujours acheter / toujours vendre
    R["toujours_acheter"] = ("temoin", np.ones(X.shape[0], np.int8))
    R["toujours_vendre"] = ("temoin", -np.ones(X.shape[0], np.int8))
    if seulement is not None and seulement not in R:
        raise ValueError(f"règle inconnue : {seulement}")
    return R


FILTRES = ("toutes_heures", "seance_principale", "hors_seance")


def filtre(X: np.ndarray, noms: list[str], nom: str) -> np.ndarray:
    en = X[:, noms.index("en_seance")] > 0.5
    if nom == "toutes_heures":
        return np.ones(X.shape[0], bool)
    if nom == "seance_principale":
        return en
    if nom == "hors_seance":
        return ~en
    raise ValueError(nom)
