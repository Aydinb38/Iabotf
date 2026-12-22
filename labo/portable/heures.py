"""Les heures, par la seule arithmetique des entiers. Jumeau MQL5 : Heures.mqh (memes fonctions, memes noms, meme ordre).

Entree : un instant UTC en secondes Unix (toujours positif). References du laboratoire : outils/temps.py, labo/horaires.py,
labo/calendrier.py ; egalite verifiee sur chaque minute de 2019 a 2027 pour les 14 indices (essais.py).
Les tables viennent des fichiers du laboratoire (jamais recopiees a la main) : generer.py en ecrit la version MQL5.
"""
from __future__ import annotations

import datetime as _dt

import numpy as np
from numba import njit

from labo import calendrier, couts, horaires

portable = njit(error_model="numpy")
JOUR = 86400
ANNEES = (2019, 2030)             # calendrier embarque : du 1er janvier de la premiere annee au 31 decembre de la derniere

# ----------------------------------------------------------------------------------------------------------- tables
INDICES = tuple(horaires.config()["indices"])                  # noms du courtier, dans l'ordre du fichier
FUSEAUX = ("NY", "UE", "SYD", "UTC")
MAX_FENETRES = 3


def _tables():
    nb = np.zeros((len(INDICES), 2), np.int64)
    fen = np.zeros((len(INDICES), 2, MAX_FENETRES, 2), np.int64)
    us = np.array([n in horaires.INDICES_US for n in INDICES], np.int64)
    seance = np.full((len(INDICES), 3), -1, np.int64)          # fuseau, debut, fin (minutes locales) ; -1 : inconnue du laboratoire
    c = couts.config()
    for i, nom in enumerate(INDICES):
        for ete in (0, 1):
            f = horaires.fenetres(nom, bool(ete))
            nb[i, ete] = len(f)
            for q, (a, b) in enumerate(f):
                fen[i, ete, q] = a, b
        for v in c["symboles"].values():
            if v["fusion"] == nom:
                s = c["seances_principales"][v["seance"]]
                seance[i] = FUSEAUX.index(s["fuseau"]), s["debut_min"], s["fin_min"]
    epoque, feries = _dt.date(1970, 1, 1), {}
    for a in range(ANNEES[0], ANNEES[1] + 1):
        # la journee de seance d'une date cherche les feries de l'annee de cette date (labo/calendrier.py) : meme regle ici
        feries |= {(d - epoque).days: (1 if t == "ferie" else 2) for d, t in calendrier.feries_us(a).items() if d.year == a}
    jours = np.array(sorted(feries), np.int64)
    bornes = np.array([(_dt.date(ANNEES[0], 1, 1) - epoque).days, (_dt.date(ANNEES[1], 12, 31) - epoque).days], np.int64)
    return nb, fen, us, seance, jours, np.array([feries[int(j)] for j in jours], np.int64), bornes


NB_FENETRES, FENETRES, INDICE_US, SEANCE, FERIE_JOUR, FERIE_TYPE, CALENDRIER = _tables()


def numero(sym: str) -> int:
    """Numero de l'indice dans les tables (nom du laboratoire ou nom du courtier)."""
    return INDICES.index(horaires.nom_fusion(sym))


# --------------------------------------------------------------------------------------------------- dates et saisons
@portable
def jours_civils(a, m, j):
    if m <= 2:
        a = a - 1
    ere = a // 400
    yoe = a - ere * 400
    doy = (153 * ((m + 9) % 12) + 2) // 5 + j - 1
    return ere * 146097 + yoe * 365 + yoe // 4 - yoe // 100 + doy - 719468


@portable
def annee_de(jour):
    z = jour + 719468
    ere = z // 146097
    doe = z - ere * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    a = yoe + ere * 400
    if (5 * doy + 2) // 153 >= 10:
        a = a + 1
    return a


@portable
def nieme_dimanche(annee, mois, n):
    premier = jours_civils(annee, mois, 1)
    return premier + (7 - (premier + 4) % 7) % 7 + 7 * (n - 1)


@portable
def dernier_dimanche(annee, mois):          # mois de 31 jours seulement (mars, octobre)
    dernier = jours_civils(annee, mois, 31)
    return dernier - (dernier + 4) % 7


@portable
def ete_us(t):
    a = annee_de(t // JOUR)
    return 1 if t >= nieme_dimanche(a, 3, 2) * JOUR + 25200 and t < nieme_dimanche(a, 11, 1) * JOUR + 21600 else 0


@portable
def ete_ue(t):
    a = annee_de(t // JOUR)
    return 1 if t >= dernier_dimanche(a, 3) * JOUR + 3600 and t < dernier_dimanche(a, 10) * JOUR + 3600 else 0


@portable
def ete_sydney(t):
    a = annee_de(t // JOUR)
    return 1 if t >= nieme_dimanche(a, 10, 1) * JOUR - 28800 or t < nieme_dimanche(a, 4, 1) * JOUR - 28800 else 0


@portable
def decalage_ny(t):
    return -14400 if ete_us(t) == 1 else -18000


@portable
def decalage_local(fuseau, t):              # 0 New York, 1 Paris et Francfort, 2 Sydney, 3 UTC
    if fuseau == 0:
        return decalage_ny(t)
    if fuseau == 1:
        return 7200 if ete_ue(t) == 1 else 3600
    if fuseau == 2:
        return 39600 if ete_sydney(t) == 1 else 36000
    return 0


# ------------------------------------------------------------------------------------------------- journee de seance
@portable
def journee(t):                             # numero de la journee de seance (elle commence a 17:00 a New York)
    return (t + decalage_ny(t) + 25200) // JOUR


@portable
def seconde_journee(t):                     # secondes depuis 17:00 a New York
    return (t + decalage_ny(t) + 25200) % JOUR


@portable
def jour_semaine(jour):                     # 0 = lundi ... 6 = dimanche
    return (jour + 3) % 7


@portable
def debut_seance(ind, jour):                # instant UTC du debut de la seance principale de cette journee ; -1 : inconnue
    fuseau = SEANCE[ind, 0]
    if fuseau < 0:
        return -1
    local = jour * JOUR + SEANCE[ind, 1] * 60
    return local - decalage_local(fuseau, local)


@portable
def minute_seance(ind, t):                  # minutes depuis le debut de la seance principale de la journee (negatif avant)
    d = debut_seance(ind, journee(t))
    if d < 0:
        return -100000
    return (t - d) // 60 if t >= d else -((d - t + 59) // 60)


@portable
def phase_seance(ind, t):                   # 0 avant la seance principale, 1 pendant, 2 apres ; -1 : seance inconnue
    if SEANCE[ind, 0] < 0:
        return -1
    m = minute_seance(ind, t)
    if m < 0:
        return 0
    return 1 if m < SEANCE[ind, 2] - SEANCE[ind, 1] else 2


# ------------------------------------------------------------------------------------- fenetres d'ouverture du courtier
@portable
def type_ferie(jour):                       # jour ferie americain : 0 non, 1 ferie (arret 13:00), 2 demi-seance (13:15)
    a, b = 0, FERIE_JOUR.shape[0]
    while a < b:
        m = (a + b) // 2
        if FERIE_JOUR[m] < jour:
            a = m + 1
        else:
            b = m
    if a < FERIE_JOUR.shape[0] and FERIE_JOUR[a] == jour:
        return FERIE_TYPE[a]
    return 0


@portable
def calendrier_valide(t):                   # 0 : l'instant est hors du calendrier embarque
    j = journee(t)
    return 1 if j >= CALENDRIER[0] and j <= CALENDRIER[1] else 0


@portable
def fenetre(ind, t):
    """(etat, debut, fin) : etat 1 ouvert, 0 ferme, -1 calendrier depasse (le robot ne decide plus rien) ; bornes UTC ou -1."""
    if calendrier_valide(t) == 0:
        return -1, -1, -1
    j = journee(t)
    if jour_semaine(j) >= 5:
        return 0, -1, -1
    s = seconde_journee(t)
    ete = ete_us(t)
    for q in range(NB_FENETRES[ind, ete]):
        a = FENETRES[ind, ete, q, 0] * 60
        b = FENETRES[ind, ete, q, 1] * 60
        if s >= a and s < b:
            debut = t - s + a
            fin = t - s + b
            if INDICE_US[ind] == 1:
                f = type_ferie(j)
                if f > 0:
                    arret = j * JOUR - decalage_ny(j * JOUR + 43200) + (46800 if f == 1 else 47700)
                    if arret < fin:
                        fin = arret
                    if t >= fin:
                        return 0, -1, -1
            return 1, debut, fin
    return 0, -1, -1


# --------------------------------------------------------------------------------------------------- heure du serveur
@portable
def utc_du_serveur(serveur, decalage):      # decalage = heure du serveur - UTC, en secondes
    return serveur - decalage


@portable
def decalage_regle(serveur):                # serveur regle sur « New York + 7 heures » : 7200 en hiver, 10800 en ete
    return 10800 if ete_us(serveur - 10800) == 1 else 7200          # heure doublee de novembre : la premiere des deux


# ---------------------------------------------------------------------------------------- tableaux (pour les essais)
@portable
def tableau(ind, t, r):
    """Toutes les reponses pour chaque instant ; r : (n, 13) entiers. Meme ordre que HeuresTableau du programme d'essai."""
    for i in range(t.shape[0]):
        x = t[i]
        e, d, f = fenetre(ind, x)
        r[i, 0] = decalage_ny(x)
        r[i, 1] = journee(x)
        r[i, 2] = seconde_journee(x)
        r[i, 3] = jour_semaine(journee(x))
        r[i, 4] = phase_seance(ind, x)
        r[i, 5] = minute_seance(ind, x)
        r[i, 6] = e
        r[i, 7] = d
        r[i, 8] = f
        r[i, 9] = decalage_regle(x + 25200 + decalage_ny(x))
        r[i, 10] = ((x + decalage_ny(x)) // JOUR + 3) % 7
        r[i, 11] = ete_ue(x)
        r[i, 12] = ete_sydney(x)
