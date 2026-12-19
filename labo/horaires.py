"""Heures où un indice est ouvert chez le courtier visé (Fusion Markets), d'après ses tableaux officiels.

    ouvert(sym, sec)              -> True aux secondes où le courtier accepte les ordres
    bornes(sym, sec)              -> (ouvert, début de fenêtre UTC, fin de fenêtre UTC) à chaque instant
    fin_de_fenetre(sym, sec)      -> instant UTC où la fenêtre de cotation en cours se ferme (-1 si fermé)
    debut_de_fenetre(sym, sec)    -> instant UTC où la fenêtre en cours a ouvert (-1 si fermé)
    minutes_ouvertes_par_jour(sym, ete)

`sym` est le nom local du projet (USTEC, DE30, ...) ou le nom Fusion (NAS100, GER40, ...).
La journée du serveur commence à 17:00 à New York ; les fenêtres sont données en minutes depuis ce moment.
Pour les indices américains, l'arrêt anticipé des jours fériés (13:00 ou 13:15 à New York) raccourcit la fenêtre.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from labo import calendrier, couts
from outils.temps import JOUR, decalage_ny, heure_ete_us, jour_de_seance

CONFIG = Path(__file__).resolve().parent / "config" / "horaires_fusion.json"
INDICES_US = ("NAS100", "US500", "US30")


@lru_cache(maxsize=1)
def config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def nom_fusion(sym: str) -> str:
    c = couts.config()["symboles"]
    if sym in c:
        return c[sym]["fusion"]
    if sym in config()["indices"]:
        return sym
    raise KeyError(f"indice inconnu : {sym}")


def _min(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


@lru_cache(maxsize=64)
def fenetres(sym: str, ete: bool) -> tuple[tuple[int, int], ...]:
    """Fenêtres [début, fin[ en minutes depuis le début de la journée du serveur (17:00 à New York)."""
    f = config()["indices"][nom_fusion(sym)]["ete" if ete else "hiver"]
    return tuple((_min(a), _min(b)) for a, b in f)


def minutes_ouvertes_par_jour(sym: str, ete: bool) -> int:
    return int(sum(b - a for a, b in fenetres(sym, ete)))


def _contexte(sec: np.ndarray):
    sec = np.asarray(sec, dtype=np.int64)
    depuis17 = (sec + decalage_ny(sec) + 7 * 3600) % JOUR
    j = jour_de_seance(sec)                    # numéro du jour (date du serveur), 1970-01-01 = 0 (jeudi)
    jsem = (j + 3) % 7                         # 0 = lundi
    return sec, depuis17, j, jsem, heure_ete_us(sec)


def bornes(sym: str, sec: np.ndarray):
    """Pour chaque instant : (ouvert, début de fenêtre UTC, fin de fenêtre UTC)."""
    sec, depuis17, j, jsem, ete = _contexte(sec)
    ouvert = np.zeros(sec.shape[0], dtype=bool)
    debut = np.full(sec.shape[0], -1, dtype=np.int64)
    fin = np.full(sec.shape[0], -1, dtype=np.int64)
    base = sec - depuis17                      # instant UTC du début de la journée du serveur
    for saison in (False, True):
        m = (ete == saison) & (jsem < 5)
        if not m.any():
            continue
        for (a, b) in fenetres(sym, saison):
            dans = m & (depuis17 >= a * 60) & (depuis17 < b * 60)
            ouvert |= dans
            debut[dans] = base[dans] + a * 60
            fin[dans] = base[dans] + b * 60
    if nom_fusion(sym) in INDICES_US and ouvert.any():
        tot = calendrier.fin_de_seance_us(sec)
        court = ouvert & (tot < fin)
        fin[court] = tot[court]
        ferme = ouvert & (sec >= fin)
        ouvert[ferme] = False
        debut[ferme] = -1
        fin[ferme] = -1
    return ouvert, debut, fin


def ouvert(sym: str, sec: np.ndarray) -> np.ndarray:
    return bornes(sym, sec)[0]


def debut_de_fenetre(sym: str, sec: np.ndarray) -> np.ndarray:
    return bornes(sym, sec)[1]


def fin_de_fenetre(sym: str, sec: np.ndarray) -> np.ndarray:
    return bornes(sym, sec)[2]
