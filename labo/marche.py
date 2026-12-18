"""Construit le « marché » complet donné au moteur : prix milieu par seconde + coûts du compte visé.

    marche = charger("USTEC", "2024-01-01", "2024-07-01")            # scénario de coûts « base »
    marche["sec"], ["mo"], ["mh"], ["ml"], ["mc"]   prix milieu (points)
    marche["n"]                                      nombre de ticks de la seconde
    marche["demi"]                                   demi-spread du compte visé (points), selon l'heure et le scénario
    marche["gliss"]                                  glissement de stop attendu (points), selon la volatilité du moment

Toute lecture passe par labo/donnees/acces.py, donc par le gardien des données scellées.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from labo import couts, moteur
from labo.donnees import acces

CONFIG = Path(__file__).resolve().parent / "config" / "moteur.json"


@lru_cache(maxsize=1)
def config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def parametres_moteur() -> dict:
    """Paramètres d'exécution figés (les mêmes pour toutes les expériences)."""
    c = config()
    return {"attente_max": int(c["attente_max"])}


def habiller(m: dict, sym: str, scenario: str = "base", multiplicateur_gliss: float = 1.0) -> dict:
    """Ajoute les coûts (demi-spread, glissement de stop) à un marché brut."""
    c = config()
    m["demi"] = couts.demi_spread(sym, m["sec"], scenario)
    m["gliss"] = moteur.glissement_stop(m, c["k_gliss"], c["demi_vie_gliss"]) * float(multiplicateur_gliss)
    m["symbole"] = sym
    m["scenario"] = scenario
    return m


def charger(sym: str, debut: str, fin: str, scenario: str = "base", motif: str = "", multiplicateur_gliss: float = 1.0) -> dict:
    return habiller(acces.charger_milieu(sym, debut, fin, motif or f"marche {sym} {debut} {fin}"), sym, scenario, multiplicateur_gliss)


def journees(m: dict, min_secondes: int = 3600) -> np.ndarray:
    """Journées de séance présentes (au moins `min_secondes` secondes cotées)."""
    from labo.calendrier import journees as _j
    return _j(m["sec"], min_secondes)
