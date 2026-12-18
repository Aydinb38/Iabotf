"""Modèle de coûts du compte visé : demi-spread (en points) à chaque seconde.

    bid = milieu − demi ;  ask = milieu + demi

Le spread vaut : spread annoncé × facteur horaire × multiplicateur du scénario, où le facteur horaire vaut
`facteur_seance` pendant la séance principale de l'indice, `facteur_hors_seance` en dehors, et
`facteur_bord` pendant les premières et dernières minutes de la journée de séance (autour de la pause de 17:00 NY).
Aucune commission sur les indices (compte Zero) ; pas de swap car le bot ne garde rien d'une séance à l'autre.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from outils.temps import JOUR, decalage_ny, heure_ete_ue

CONFIG = Path(__file__).resolve().parent / "config" / "couts.json"


@lru_cache(maxsize=1)
def config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def spread_annonce(sym: str) -> float:
    return float(config()["symboles"][sym]["spread_annonce"])


def _minutes_locales(sec: np.ndarray, fuseau: str) -> np.ndarray:
    sec = np.asarray(sec, dtype=np.int64)
    if fuseau == "NY":
        loc = sec + decalage_ny(sec)
    elif fuseau == "UE":
        loc = sec + np.where(heure_ete_ue(sec), 7200, 3600)
    else:
        loc = sec
    return (loc % JOUR) // 60


def facteur_horaire(sym: str, sec: np.ndarray, scenario: str = "base") -> np.ndarray:
    c = config()
    sc = c["scenarios"][scenario]
    se = c["seances_principales"][c["symboles"][sym]["seance"]]
    mn = _minutes_locales(sec, se["fuseau"])
    dans = (mn >= se["debut_min"]) & (mn < se["fin_min"])
    f = np.where(dans, sc["facteur_seance"], sc["facteur_hors_seance"]).astype(np.float64)
    # bords de la journée de séance : minutes juste après 17:00 NY (réouverture ~18:00) et juste avant 17:00 NY
    depuis_17 = ((np.asarray(sec, dtype=np.int64) + decalage_ny(sec) + 7 * 3600) % JOUR) // 60
    b = c["bord_minutes"]
    bord = (depuis_17 < 60 + b) | (depuis_17 >= 1440 - b)
    f = np.where(bord, np.maximum(f, sc["facteur_bord"]), f)
    return f * sc["multiplicateur"]


def demi_spread(sym: str, sec: np.ndarray, scenario: str = "base") -> np.ndarray:
    """Demi-spread en points du compte visé, à chaque seconde."""
    return 0.5 * spread_annonce(sym) * facteur_horaire(sym, sec, scenario)
