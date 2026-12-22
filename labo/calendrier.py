"""Calendrier : séances, journées, jours fériés et demi-séances américains (règles calculées, connues d'avance).

Rien ici ne lit le futur : les fermetures anticipées viennent de règles de calendrier publiques
(les mêmes règles sont recopiées dans l'EA), pas de l'observation des trous dans les données.
"""
from __future__ import annotations

import datetime as _dt

import numpy as np

from outils.temps import JOUR, debut_journee, decalage_ny, fin_journee, jour_de_seance, secondes_ny


def _paques(annee: int) -> _dt.date:
    a = annee % 19
    b, c = divmod(annee, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mois = (h + l - 7 * m + 114) // 31
    jour = (h + l - 7 * m + 114) % 31 + 1
    return _dt.date(annee, mois, jour)


def _nieme(annee: int, mois: int, jsem: int, n: int) -> _dt.date:
    """n-ième jour de semaine `jsem` (0 = lundi) du mois ; n = -1 pour le dernier."""
    if n > 0:
        d = _dt.date(annee, mois, 1)
        d += _dt.timedelta(days=(jsem - d.weekday()) % 7 + 7 * (n - 1))
        return d
    d = _dt.date(annee + (mois == 12), mois % 12 + 1, 1) - _dt.timedelta(days=1)
    return d - _dt.timedelta(days=(d.weekday() - jsem) % 7)


def _observe(d: _dt.date) -> _dt.date:
    if d.weekday() == 5:
        return d - _dt.timedelta(days=1)
    if d.weekday() == 6:
        return d + _dt.timedelta(days=1)
    return d


def feries_us(annee: int) -> dict[_dt.date, str]:
    """Jours fériés boursiers américains et demi-séances (date de New York -> 'ferie' ou 'demi')."""
    f: dict[_dt.date, str] = {}
    f[_observe(_dt.date(annee, 1, 1))] = "ferie"
    f[_nieme(annee, 1, 0, 3)] = "ferie"                       # Martin Luther King
    f[_nieme(annee, 2, 0, 3)] = "ferie"                       # Presidents Day
    f[_paques(annee) - _dt.timedelta(days=2)] = "ferie"       # Vendredi saint
    f[_nieme(annee, 5, 0, -1)] = "ferie"                      # Memorial Day
    if annee >= 2022:
        f[_observe(_dt.date(annee, 6, 19))] = "ferie"         # Juneteenth
    f[_observe(_dt.date(annee, 7, 4))] = "ferie"
    f[_nieme(annee, 9, 0, 1)] = "ferie"                       # Labor Day
    merci = _nieme(annee, 11, 3, 4)
    f[merci] = "ferie"                                        # Thanksgiving
    f[merci + _dt.timedelta(days=1)] = "demi"
    f[_observe(_dt.date(annee, 12, 25))] = "ferie"
    veille = _dt.date(annee, 12, 24)
    if veille.weekday() < 5 and veille not in f:
        f[veille] = "demi"
    j3 = _dt.date(annee, 7, 3)
    if j3.weekday() < 5 and j3 not in f:
        f[j3] = "demi"
    return f


def fermeture_anticipee_us(jours_seance: np.ndarray) -> np.ndarray:
    """Pour chaque journée de séance (jours Unix), secondes depuis minuit NY de l'arrêt anticipé des contrats
    sur indices américains (13:00 les jours fériés, 13:15 les demi-séances), ou -1 s'il n'y en a pas."""
    res = np.full(jours_seance.shape[0], -1, np.int64)
    cache: dict[int, dict] = {}
    for i, j in enumerate(jours_seance):
        d = _dt.date(1970, 1, 1) + _dt.timedelta(days=int(j))
        if d.year not in cache:
            cache[d.year] = feries_us(d.year)
        typ = cache[d.year].get(d)
        if typ == "ferie":
            res[i] = 13 * 3600
        elif typ == "demi":
            res[i] = 13 * 3600 + 15 * 60
    return res


def dernieres_minutes_us(sec: np.ndarray, minutes: int) -> np.ndarray:
    """Instants situés dans les `minutes` dernières minutes avant un arrêt anticipé PLUS TÔT que celui de
    `fermeture_anticipee_us` : 9:15 à New York le Vendredi saint (les années où le marché ouvre ce jour-là, pour le
    rapport sur l'emploi : 2021, 2023), 13:00 les demi-séances. 13:00 est l'arrêt le plus tôt observé, pas l'arrêt
    habituel : deux fois de 2019 à 2025 (29 novembre 2019, 24 décembre 2020), les autres demi-séances vont jusque vers
    13:15 ; ces jours-là le spread est donc élargi cinq minutes de plus, par prudence. Règles connues d'avance. Elles servent à élargir le spread (labo/couts.py), jamais à écarter un ordre."""
    sec = np.asarray(sec, dtype=np.int64)
    res = np.zeros(sec.shape[0], dtype=bool)
    if sec.shape[0] == 0:
        return res
    for jour in range(int(sec.min()) // JOUR, int(sec.max()) // JOUR + 1):
        d = _dt.date(1970, 1, 1) + _dt.timedelta(days=jour)
        if d == _paques(d.year) - _dt.timedelta(days=2):
            arret = 9 * 3600 + 15 * 60
        elif feries_us(d.year).get(d) == "demi":
            arret = 13 * 3600
        else:
            continue
        fin = jour * JOUR - int(decalage_ny(jour * JOUR + 12 * 3600)) + arret
        res |= (sec >= fin - 60 * minutes) & (sec < fin)
    return res


def seances(sec: np.ndarray, trou_min_s: int = 900) -> dict:
    """Découpe une suite de secondes actives en séances séparées par des trous d'au moins `trou_min_s`.

    Sert aux contrôles de qualité et aux statistiques ; les règles de trading, elles, utilisent l'horaire
    connu d'avance (voir `horaire`)."""
    if sec.shape[0] == 0:
        return {"debut": np.zeros(0, np.int64), "fin": np.zeros(0, np.int64), "i0": np.zeros(0, np.int64), "i1": np.zeros(0, np.int64)}
    saut = np.where(np.diff(sec) >= trou_min_s)[0]
    i0 = np.concatenate([[0], saut + 1])
    i1 = np.concatenate([saut, [sec.shape[0] - 1]])
    return {"debut": sec[i0], "fin": sec[i1], "i0": i0, "i1": i1}


def journees(sec: np.ndarray, min_secondes: int = 3600) -> np.ndarray:
    """Journées de séance présentes dans les données (au moins `min_secondes` secondes actives)."""
    js = jour_de_seance(sec)
    u, n = np.unique(js, return_counts=True)
    return u[n >= min_secondes]


def horaire_modal(sec: np.ndarray, pas_min: int = 5) -> dict:
    """Horaire habituel observé sur une période (en minutes depuis 17:00 NY, début de la journée de séance) :
    première et dernière minute où la cotation est présente au moins une journée sur deux."""
    t = (np.asarray(sec, dtype=np.int64) + decalage_ny(sec) + 7 * 3600) % JOUR      # secondes depuis 17:00 NY
    js = jour_de_seance(sec)
    nj = np.unique(js).shape[0]
    cases = (t // (pas_min * 60)).astype(np.int64)
    cle = js * 1000 + cases
    presents = np.unique(cle) % 1000
    compte = np.bincount(presents, minlength=JOUR // (pas_min * 60))
    actif = compte >= 0.5 * nj
    idx = np.where(actif)[0]
    if idx.shape[0] == 0:
        return {"debut_min": 0, "fin_min": 0, "actif": actif, "pas_min": pas_min}
    return {"debut_min": int(idx[0] * pas_min), "fin_min": int((idx[-1] + 1) * pas_min), "actif": actif, "pas_min": pas_min}


def fin_de_seance_us(t_utc: np.ndarray) -> np.ndarray:
    """Instant UTC où la journée de séance en cours s'arrête pour un contrat sur indice américain :
    17:00 à New York, ou l'arrêt anticipé connu d'avance (13:00 les jours fériés, 13:15 les demi-séances)."""
    t = np.asarray(t_utc, dtype=np.int64)
    j = jour_de_seance(t)
    fin = fin_journee(j)
    u, inv = np.unique(j, return_inverse=True)
    tot = fermeture_anticipee_us(u)[inv]
    minuit_ny = j * JOUR - decalage_ny(j * JOUR + 12 * 3600)
    return np.where(tot >= 0, minuit_ny + tot, fin)
