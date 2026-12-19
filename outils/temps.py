"""JUGE — fonctions de temps communes (heure de New York, journée de séance).

Convention du projet : la « journée de séance » d'un CFD sur indice commence à 17:00 heure de New York
(heure de la pause quotidienne et du changement de jour des serveurs « clôture de New York ») et finit
à 17:00 le lendemain. Son identifiant est la date de New York de (instant + 7 heures), en jours Unix.
Les changements d'heure américains (2ᵉ dimanche de mars, 1ᵉʳ dimanche de novembre, à 02:00 locales)
sont calculés ici, sans dépendance externe, pour pouvoir être recopiés à l'identique dans le code MQL5.
"""
from __future__ import annotations

import numpy as np

JOUR = 86400


def _jours_civils(a, m, j):
    """(année, mois, jour) -> jours depuis 1970-01-01 (vectorisé)."""
    a = np.asarray(a, dtype=np.int64)
    m = np.asarray(m, dtype=np.int64)
    j = np.asarray(j, dtype=np.int64)
    a = a - (m <= 2)
    ere = np.floor_divide(a, 400)
    yoe = a - ere * 400
    mp = (m + 9) % 12
    doy = (153 * mp + 2) // 5 + j - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return ere * 146097 + doe - 719468


def _annee_de(jours):
    """jours Unix -> année civile (vectorisé)."""
    z = np.asarray(jours, dtype=np.int64) + 719468
    ere = np.floor_divide(z, 146097)
    doe = z - ere * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + ere * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    m = np.where(mp < 10, mp + 3, mp - 9)
    return y + (m <= 2)


def _nieme_dimanche(annee, mois, n):
    """Jour Unix du n-ième dimanche du mois (vectorisé sur l'année)."""
    premier = _jours_civils(annee, mois, 1)
    jsem = (premier + 4) % 7          # 0 = dimanche (le 1970-01-01 était un jeudi)
    return premier + (7 - jsem) % 7 + 7 * (n - 1)


def heure_ete_us(t_utc):
    """Vrai si l'heure d'été américaine est en vigueur à l'instant UTC donné (secondes Unix)."""
    t = np.asarray(t_utc, dtype=np.int64)
    annee = _annee_de(np.floor_divide(t, JOUR))
    debut = _nieme_dimanche(annee, 3, 2) * JOUR + 7 * 3600    # 02:00 EST = 07:00 UTC
    fin = _nieme_dimanche(annee, 11, 1) * JOUR + 6 * 3600     # 02:00 EDT = 06:00 UTC
    return (t >= debut) & (t < fin)


def decalage_ny(t_utc):
    """Décalage de New York par rapport à UTC, en secondes (-4 h en été, -5 h en hiver)."""
    return np.where(heure_ete_us(t_utc), -4 * 3600, -5 * 3600).astype(np.int64)


def heure_ete_ue(t_utc):
    """Vrai si l'heure d'été européenne est en vigueur (dernier dimanche de mars -> dernier dimanche d'octobre, 01:00 UTC)."""
    t = np.asarray(t_utc, dtype=np.int64)
    annee = _annee_de(np.floor_divide(t, JOUR))

    def dernier_dimanche(mois):
        dernier = _jours_civils(annee, mois, 31)
        jsem = (dernier + 4) % 7
        return dernier - jsem

    debut = dernier_dimanche(3) * JOUR + 3600
    fin = dernier_dimanche(10) * JOUR + 3600
    return (t >= debut) & (t < fin)


def heure_ete_sydney(t_utc):
    """Vrai si l'heure d'été de Sydney est en vigueur (1ᵉʳ dimanche d'octobre -> 1ᵉʳ dimanche d'avril ;
    les deux bascules tombent le samedi à 16:00 UTC)."""
    t = np.asarray(t_utc, dtype=np.int64)
    annee = _annee_de(np.floor_divide(t, JOUR))
    debut = _nieme_dimanche(annee, 10, 1) * JOUR - 8 * 3600
    fin = _nieme_dimanche(annee, 4, 1) * JOUR - 8 * 3600
    return (t >= debut) | (t < fin)


def decalage_local(fuseau: str, t_utc):
    """Décalage (secondes à ajouter à UTC) de l'heure locale d'une place : NY, UE (Paris, Francfort : UTC+1/+2),
    SYD (Sydney), UTC (places sans changement d'heure : leurs séances sont données en heures UTC)."""
    t = np.asarray(t_utc, dtype=np.int64)
    if fuseau == "NY":
        return decalage_ny(t)
    if fuseau == "UE":
        return np.where(heure_ete_ue(t), 7200, 3600).astype(np.int64)
    if fuseau == "SYD":
        return np.where(heure_ete_sydney(t), 11 * 3600, 10 * 3600).astype(np.int64)
    if fuseau == "UTC":
        return np.zeros(t.shape, dtype=np.int64)
    raise ValueError(f"fuseau inconnu : {fuseau}")


def secondes_ny(t_utc):
    """Secondes écoulées depuis minuit, heure de New York."""
    t = np.asarray(t_utc, dtype=np.int64)
    return (t + decalage_ny(t)) % JOUR


def jour_semaine_ny(t_utc):
    """Jour de la semaine à New York : 0 = lundi ... 6 = dimanche."""
    t = np.asarray(t_utc, dtype=np.int64)
    return (np.floor_divide(t + decalage_ny(t), JOUR) + 3) % 7


def jour_de_seance(t_utc):
    """Identifiant de la journée de séance (jours Unix de la date de New York de l'instant + 7 h)."""
    t = np.asarray(t_utc, dtype=np.int64)
    return np.floor_divide(t + decalage_ny(t) + 7 * 3600, JOUR)


def debut_journee(jour_ids):
    """Instant UTC (secondes) du début de chaque journée de séance : 17:00 à New York, la veille de la date `jour`."""
    j = np.asarray(jour_ids, dtype=np.int64)
    approx = j * JOUR - 2 * 3600                      # proche de 17:00 NY la veille (22:00 UTC en hiver)
    return j * JOUR - decalage_ny(approx) - 7 * 3600


def fin_journee(jour_ids):
    """Instant UTC de la fin de chaque journée de séance : 17:00 à New York, le jour `jour`."""
    return debut_journee(np.asarray(jour_ids, dtype=np.int64) + 1)


def date_iso(jour_unix) -> str:
    import datetime as _dt
    return (_dt.date(1970, 1, 1) + _dt.timedelta(days=int(jour_unix))).isoformat()


def secondes_depuis_date(iso: str) -> int:
    """'AAAA-MM-JJ' -> secondes Unix à 00:00 UTC."""
    import datetime as _dt
    d = _dt.date.fromisoformat(iso)
    return (d - _dt.date(1970, 1, 1)).days * JOUR
