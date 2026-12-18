"""Indicateurs v1 : ce que le bot sait à l'ouverture d'une bougie M1 (premier tick de la minute).

Règle absolue : à l'ouverture de la bougie j, on n'utilise que les bougies TERMINÉES (i <= j-1) et le prix
d'ouverture de la bougie j (le tick qui déclenche la décision). Vérifié par outils/causalite.py.

Tous les indicateurs sont sans unité (rapportés à la volatilité du moment) : le même jeu sert aux 13 indices,
et chaque formule se recopie telle quelle en MQL5 (bougies M1 du prix milieu, heure du serveur).

Volatilité : moyenne exponentielle des carrés des variations d'une bougie à la suivante (demi-vies de 10, 45 et
360 bougies), sans les sauts entre deux bougies séparées de plus de 3 minutes, chaque carré plafonné à 25 fois
la variance courante. L'« unité » de distance d'un trade est s45 × prix (un écart-type d'une minute, en points).
"""
from __future__ import annotations

import numpy as np
from numba import njit

from labo import couts, horaires
from outils.temps import JOUR, decalage_ny, jour_de_seance

NOMS = [
    # variations récentes, en écarts-types (k bougies)
    "z0", "z1", "z2", "z3", "z5", "z10", "z15", "z30", "z60", "z120", "z240",
    # place dans la fourchette des K dernières bougies et largeur de cette fourchette
    "pos15", "pos60", "pos240", "larg15", "larg60", "larg240",
    # moyenne des clôtures depuis le début de la journée du serveur
    "d_moy_jour",
    # niveaux de la journée et de la veille
    "d_ouv_jour", "d_haut_jour", "d_bas_jour", "d_clot_veille", "d_haut_veille", "d_bas_veille",
    # séance principale de l'indice
    "en_seance", "min_seance", "d_ouv_seance", "z_bruit",
    # régime de volatilité et coût
    "lv_10_45", "lv_45_360", "cout_sigma", "l_sigma_pb",
    # forme des dernières bougies
    "corps1", "meche_h1", "meche_b1", "etendue1", "corps5", "meche_h5", "meche_b5", "etendue5",
    # efficacité du mouvement et part de bougies haussières
    "eff10", "eff30", "hausses5", "hausses10",
    # heure
    "min_jour", "min_depuis_ouv", "min_avant_ferm", "jour_sem", "min_heure", "trou_min",
]
DIRECTIONNELS_SIGNE = ["z0", "z1", "z2", "z3", "z5", "z10", "z15", "z30", "z60", "z120", "z240", "d_moy_jour", "d_ouv_jour",
                       "d_clot_veille", "d_ouv_seance", "z_bruit", "corps1", "corps5"]
DIRECTIONNELS_MIROIR = ["pos15", "pos60", "pos240", "hausses5", "hausses10"]            # x -> 1 - x
DIRECTIONNELS_ECHANGE = [("d_haut_jour", "d_bas_jour"), ("d_haut_veille", "d_bas_veille"), ("meche_h1", "meche_b1"),
                         ("meche_h5", "meche_b5")]                                       # (a, b) -> (-b, -a) ou (b, a)
HL = (10.0, 45.0, 360.0)
SAUT_MAX_S = 180
PLAFOND = 25.0


@njit(cache=True)
def _coeur(t, o, h, l, c, jour, hl10, hl45, hl360):
    n = t.shape[0]
    a10 = 1.0 - 0.5 ** (1.0 / hl10)
    a45 = 1.0 - 0.5 ** (1.0 / hl45)
    a360 = 1.0 - 0.5 ** (1.0 / hl360)
    v10 = np.zeros(n)        # variances APRÈS la bougie i (donc connues à l'ouverture de i+1)
    v45 = np.zeros(n)
    v360 = np.zeros(n)
    x10 = 0.0
    x45 = 0.0
    x360 = 0.0
    init = False
    for i in range(n):
        if i > 0 and t[i] - t[i - 1] <= SAUT_MAX_S and c[i - 1] > 0 and c[i] > 0:
            r = np.log(c[i] / c[i - 1])
            r2 = r * r
            if not init:
                x10 = r2
                x45 = r2
                x360 = r2
                init = True
            else:
                if x45 > 0 and r2 > PLAFOND * x45:
                    r2 = PLAFOND * x45
                x10 += a10 * (r2 - x10)
                x45 += a45 * (r2 - x45)
                x360 += a360 * (r2 - x360)
        v10[i] = x10
        v45[i] = x45
        v360[i] = x360
    # niveaux de la journée du serveur (connus à la fin de la bougie i) et de la veille
    ouv_j = np.zeros(n)
    haut_j = np.zeros(n)
    bas_j = np.zeros(n)
    som_j = np.zeros(n)
    nb_j = np.zeros(n)
    clot_v = np.zeros(n)
    haut_v = np.zeros(n)
    bas_v = np.zeros(n)
    cv = 0.0
    hv = 0.0
    bv = 0.0
    for i in range(n):
        if i == 0 or jour[i] != jour[i - 1]:
            if i > 0:
                cv = c[i - 1]
                hv = haut_j[i - 1]
                bv = bas_j[i - 1]
            ouv_j[i] = o[i]
            haut_j[i] = h[i]
            bas_j[i] = l[i]
            som_j[i] = c[i]
            nb_j[i] = 1.0
        else:
            ouv_j[i] = ouv_j[i - 1]
            haut_j[i] = max(haut_j[i - 1], h[i])
            bas_j[i] = min(bas_j[i - 1], l[i])
            som_j[i] = som_j[i - 1] + c[i]
            nb_j[i] = nb_j[i - 1] + 1.0
        clot_v[i] = cv
        haut_v[i] = hv
        bas_v[i] = bv
    return v10, v45, v360, ouv_j, haut_j, bas_j, som_j, nb_j, clot_v, haut_v, bas_v


@njit(cache=True)
def _table(t, o, h, l, c, jour, v10, v45, v360, ouv_j, haut_j, bas_j, som_j, nb_j, clot_v, haut_v, bas_v, F):
    """Remplit les colonnes « prix » (0 à 23 et 28 à 43). Les colonnes de séance et d'heure sont faites à part."""
    n = t.shape[0]
    X = np.full((n, F), np.nan, np.float32)
    ks = np.array([1, 2, 3, 5, 10, 15, 30, 60, 120, 240])
    Ks = np.array([15, 60, 240])
    for j in range(241, n):
        s = np.sqrt(v45[j - 1])
        if not (s > 0):
            continue
        O = o[j]
        cp = c[j - 1]
        X[j, 0] = np.log(O / cp) / s
        for q in range(ks.shape[0]):
            k = ks[q]
            X[j, 1 + q] = np.log(O / c[j - 1 - k]) / (s * np.sqrt(k))
        for q in range(3):
            K = Ks[q]
            hi = h[j - 1]
            lo = l[j - 1]
            for i in range(j - K, j):
                if h[i] > hi:
                    hi = h[i]
                if l[i] < lo:
                    lo = l[i]
            X[j, 11 + q] = (O - lo) / (hi - lo) if hi > lo else 0.5
            X[j, 14 + q] = np.log(hi / lo) / (s * np.sqrt(K))
        nouveau = jour[j] != jour[j - 1]
        s360 = np.sqrt(v360[j - 1])
        if s360 > 0:
            if nouveau:
                # première bougie de la journée : la « veille » est la journée qui vient de finir
                X[j, 17] = 0.0
                X[j, 18] = 0.0
                X[j, 19] = 0.0
                X[j, 20] = 0.0
                X[j, 21] = np.log(O / cp) / (s360 * 30.0)
                X[j, 22] = np.log(O / haut_j[j - 1]) / (s360 * 30.0)
                X[j, 23] = np.log(O / bas_j[j - 1]) / (s360 * 30.0)
            else:
                nb = nb_j[j - 1]
                X[j, 17] = np.log(O / (som_j[j - 1] / nb)) / (s360 * np.sqrt(nb))
                X[j, 18] = np.log(O / ouv_j[j - 1]) / (s360 * np.sqrt(nb))
                X[j, 19] = np.log(O / haut_j[j - 1]) / (s360 * np.sqrt(nb))
                X[j, 20] = np.log(O / bas_j[j - 1]) / (s360 * np.sqrt(nb))
                if clot_v[j - 1] > 0:
                    X[j, 21] = np.log(O / clot_v[j - 1]) / (s360 * 30.0)
                    X[j, 22] = np.log(O / haut_v[j - 1]) / (s360 * 30.0)
                    X[j, 23] = np.log(O / bas_v[j - 1]) / (s360 * 30.0)
        s10 = np.sqrt(v10[j - 1])
        X[j, 28] = np.log(s10 / s) if s10 > 0 else 0.0
        X[j, 29] = np.log(s / s360) if s360 > 0 else 0.0
        X[j, 31] = np.log(s * 1e4)
        # forme de la dernière bougie et des 5 dernières
        i = j - 1
        et = h[i] - l[i]
        if et > 0:
            X[j, 32] = (c[i] - o[i]) / et
            X[j, 33] = (h[i] - max(o[i], c[i])) / et
            X[j, 34] = (min(o[i], c[i]) - l[i]) / et
        else:
            X[j, 32] = 0.0
            X[j, 33] = 0.0
            X[j, 34] = 0.0
        X[j, 35] = np.log(h[i] / l[i]) / s
        h5 = h[i]
        l5 = l[i]
        for q in range(j - 5, j):
            if h[q] > h5:
                h5 = h[q]
            if l[q] < l5:
                l5 = l[q]
        o5 = o[j - 5]
        et5 = h5 - l5
        if et5 > 0:
            X[j, 36] = (c[i] - o5) / et5
            X[j, 37] = (h5 - max(o5, c[i])) / et5
            X[j, 38] = (min(o5, c[i]) - l5) / et5
        else:
            X[j, 36] = 0.0
            X[j, 37] = 0.0
            X[j, 38] = 0.0
        X[j, 39] = np.log(h5 / l5) / (s * np.sqrt(5.0))
        # efficacité : mouvement net / chemin parcouru
        for q in range(2):
            K = 10 if q == 0 else 30
            chemin = 0.0
            for i2 in range(j - K, j):
                chemin += abs(np.log(c[i2] / c[i2 - 1]))
            net = abs(np.log(c[j - 1] / c[j - 1 - K]))
            X[j, 40 + q] = net / chemin if chemin > 0 else 0.0
        for q in range(2):
            K = 5 if q == 0 else 10
            nb_h = 0
            for i2 in range(j - K, j):
                if c[i2] > o[i2]:
                    nb_h += 1
            X[j, 42 + q] = nb_h / K
    return X


def _seance(sym: str, t: np.ndarray) -> np.ndarray:
    """Vrai aux instants de la séance principale (au comptant) de l'indice."""
    cfg = couts.config()
    se = cfg["seances_principales"][cfg["symboles"][sym]["seance"]]
    mn = couts._minutes_locales(t, se["fuseau"])
    return (mn >= se["debut_min"]) & (mn < se["fin_min"]), mn - se["debut_min"]


def _bruit(t, o, c, jour, en_seance, min_seance, n_jours: int = 14, min_jours: int = 5):
    """Zone de bruit : mouvement depuis l'ouverture de la séance principale, rapporté au mouvement absolu moyen
    observé à la même minute de séance pendant les `n_jours` séances précédentes (jamais la séance en cours)."""
    n = t.shape[0]
    z = np.full(n, np.nan)
    d_ouv = np.full(n, np.nan)
    idx = np.where(en_seance)[0]
    if idx.shape[0] == 0:
        return d_ouv, z
    jj = jour[idx]
    mm = min_seance[idx].astype(np.int64)
    jours_u, j_inv = np.unique(jj, return_inverse=True)
    duree = int(mm.max()) + 1
    # prix d'ouverture de la séance de chaque jour : ouverture de la première bougie de la séance
    premier = np.full(jours_u.shape[0], -1, np.int64)
    for a in range(idx.shape[0] - 1, -1, -1):
        premier[j_inv[a]] = idx[a]
    ouv = o[premier]
    # mouvement absolu à la clôture de chaque bougie de séance : matrice jour × minute
    M = np.full((jours_u.shape[0], duree), np.nan)
    M[j_inv, mm] = np.abs(np.log(c[idx] / ouv[j_inv]))
    # moyenne des n_jours séances précédentes, minute par minute
    S = np.full_like(M, np.nan)
    for d in range(jours_u.shape[0]):
        a = max(0, d - n_jours)
        if d - a >= min_jours:
            bloc = M[a:d]
            nb = np.isfinite(bloc).sum(axis=0)
            som = np.nansum(bloc, axis=0)
            S[d] = np.where(nb >= min_jours, som / np.maximum(nb, 1), np.nan)
    # à l'ouverture de la bougie j (minute m) : mouvement connu = ouverture de j par rapport à l'ouverture de séance,
    # comparé au mouvement habituel à la fin de la minute précédente (m - 1), d'après les jours précédents
    mouv = np.log(o[idx] / ouv[j_inv])
    d_ouv[idx] = mouv
    ref = np.where(mm >= 1, S[j_inv, np.maximum(mm - 1, 0)], np.nan)
    ok = np.isfinite(ref) & (ref > 0)
    z[idx[ok]] = mouv[ok] / ref[ok]
    return d_ouv, z


def calculer(sym: str, b: dict, demi_ouv: np.ndarray) -> dict:
    """b : bougies M1 du prix milieu (labo.barres.bougies_m1). demi_ouv : demi-spread du compte visé à l'ouverture
    de chaque bougie (points). Renvoie X (n × F, float32), unite (points), s45, noms."""
    t = np.ascontiguousarray(b["t"], dtype=np.int64)
    o = np.ascontiguousarray(b["o"], dtype=np.float64)
    h = np.ascontiguousarray(b["h"], dtype=np.float64)
    l = np.ascontiguousarray(b["l"], dtype=np.float64)
    c = np.ascontiguousarray(b["c"], dtype=np.float64)
    n = t.shape[0]
    jour = jour_de_seance(t).astype(np.int64)
    F = len(NOMS)
    coeur = _coeur(t, o, h, l, c, jour, *HL)
    X = _table(t, o, h, l, c, jour, *coeur, F)
    v10, v45, v360 = coeur[0], coeur[1], coeur[2]
    s45 = np.zeros(n)
    s45[1:] = np.sqrt(v45[:-1])                     # volatilité connue à l'ouverture de la bougie j
    s360 = np.zeros(n)
    s360[1:] = np.sqrt(v360[:-1])
    col = {nom: i for i, nom in enumerate(NOMS)}
    # séance principale et zone de bruit
    en_seance, min_seance = _seance(sym, t)
    d_ouv, z = _bruit(t, o, c, jour, en_seance, min_seance)
    X[:, col["en_seance"]] = en_seance
    X[:, col["min_seance"]] = np.where(en_seance, min_seance, -1)
    with np.errstate(invalid="ignore", divide="ignore"):
        X[:, col["d_ouv_seance"]] = np.where(en_seance & (s360 > 0), d_ouv / (s360 * np.sqrt(np.maximum(min_seance, 0) + 1.0)), 0.0)
        X[:, col["z_bruit"]] = np.where(np.isfinite(z), z, 0.0)
        X[:, col["cout_sigma"]] = np.where(s45 > 0, 2.0 * demi_ouv / (s45 * o), np.nan)
    # heure
    depuis17 = (t + decalage_ny(t) + 7 * 3600) % JOUR
    ouvert, debut, fin = horaires._bornes(sym, t)
    X[:, col["min_jour"]] = depuis17 // 60
    X[:, col["min_depuis_ouv"]] = np.where(ouvert, (t - debut) // 60, -1)
    X[:, col["min_avant_ferm"]] = np.where(ouvert, (fin - t) // 60, -1)
    X[:, col["jour_sem"]] = (jour + 3) % 7
    X[:, col["min_heure"]] = (t // 60) % 60
    trou = np.zeros(n)
    trou[1:] = np.minimum((t[1:] - t[:-1]) // 60 - 1, 1000)
    X[:, col["trou_min"]] = trou
    valide = np.isfinite(X).all(axis=1) & (s45 > 0)
    return {"X": X, "noms": list(NOMS), "unite": s45 * o, "s45": s45, "ouvert": ouvert, "fin_fenetre": fin,
            "debut_fenetre": debut, "jour": jour, "valide": valide}


def miroir(X: np.ndarray, noms: list[str] | None = None) -> np.ndarray:
    """Même situation vue par un vendeur : les indicateurs de direction changent de signe (ou de côté)."""
    noms = noms or NOMS
    col = {nom: i for i, nom in enumerate(noms)}
    Y = X.copy()
    for nom in DIRECTIONNELS_SIGNE:
        if nom in col:
            Y[:, col[nom]] = -X[:, col[nom]]
    for nom in DIRECTIONNELS_MIROIR:
        if nom in col:
            Y[:, col[nom]] = 1.0 - X[:, col[nom]]
    for a, b_ in DIRECTIONNELS_ECHANGE:
        if a in col and b_ in col:
            if a.startswith("meche"):
                Y[:, col[a]] = X[:, col[b_]]
                Y[:, col[b_]] = X[:, col[a]]
            else:
                Y[:, col[a]] = -X[:, col[b_]]
                Y[:, col[b_]] = -X[:, col[a]]
    return Y
