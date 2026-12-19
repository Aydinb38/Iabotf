"""JUGE — modèle de coûts du compte visé : demi-spread (en points) à chaque seconde.

    bid = milieu − demi ;  ask = milieu + demi

Spread simulé = spread annoncé × facteur horaire × facteur d'agitation × multiplicateur du scénario.

* Facteur horaire : `facteur_seance` pendant la séance principale de l'indice, `facteur_hors_seance` en dehors,
  `facteur_bord` pendant les premières et les dernières minutes de chaque fenêtre de cotation du courtier visé
  (labo/horaires.py) et quand le courtier est fermé.
* Facteur d'agitation : 1 + pente × max(0, agitation − 1), plafonné. L'agitation d'une seconde est le rapport entre
  la volatilité récente (demi-vie 120 secondes de temps coté) et la volatilité lente (demi-vie 6 heures de temps coté),
  toutes deux calculées avec les secondes STRICTEMENT antérieures : le spread d'une seconde est connu dès son premier tick.

Aucune commission sur les indices (compte Zero) ; pas de swap car le bot ne garde rien d'une séance à l'autre.
Les scénarios (annonce, base, dur, tres_dur) sont dans labo/config/couts.json.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from numba import njit

from outils.temps import JOUR, decalage_ny, heure_ete_sydney, heure_ete_ue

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
    elif fuseau == "SYD":
        loc = sec + np.where(heure_ete_sydney(sec), 11 * 3600, 10 * 3600)
    elif fuseau == "UTC":
        loc = sec
    else:
        raise ValueError(f"fuseau inconnu : {fuseau}")
    return (loc % JOUR) // 60


def facteur_horaire(sym: str, sec: np.ndarray, scenario: str = "base") -> np.ndarray:
    """Facteur horaire × multiplicateur du scénario, à chaque seconde."""
    from labo import horaires          # import tardif : horaires lit la table des symboles de ce module
    c = config()
    sc = c["scenarios"][scenario]
    se = c["seances_principales"][c["symboles"][sym]["seance"]]
    sec = np.asarray(sec, dtype=np.int64)
    mn = _minutes_locales(sec, se["fuseau"])
    dans = (mn >= se["debut_min"]) & (mn < se["fin_min"])
    f = np.where(dans, sc["facteur_seance"], sc["facteur_hors_seance"]).astype(np.float64)
    ouvert, debut, fin = horaires.bornes(sym, sec)
    b = int(c["bord_minutes"]) * 60
    bord = ~ouvert | (sec - debut < b) | (fin - sec <= b)
    f = np.where(bord, np.maximum(f, sc["facteur_bord"]), f)
    return f * sc["multiplicateur"]


@njit(cache=True)
def _agitation(sec, mc, demi_vie_rapide, demi_vie_lente, silence_max):
    """Rapport entre la variance par seconde récente et la variance par seconde lente du prix milieu, racine carrée.

    Le temps compté est le temps coté : chaque intervalle entre deux secondes cotées compte pour sa durée, plafonnée
    à `silence_max` (les pauses et les week-ends ne font pas oublier le passé) ; les variations à travers un silence
    plus long ne sont pas comptées. La valeur de la seconde i n'utilise que les secondes strictement antérieures."""
    m = sec.shape[0]
    r = np.ones(m, np.float64)
    vf = 0.0     # somme pondérée des carrés des variations (rapide)
    wf = 0.0     # somme pondérée des durées (rapide)
    vs = 0.0
    ws = 0.0
    horloge = 0.0
    for i in range(m):
        if horloge >= demi_vie_lente and ws > 0.0 and wf > 0.0 and vs > 0.0:
            r[i] = np.sqrt((vf / wf) / (vs / ws))
        if i > 0:
            dt = sec[i] - sec[i - 1]
            if dt <= silence_max:
                d = mc[i] - mc[i - 1]
                kf = 0.5 ** (dt / demi_vie_rapide)
                ks = 0.5 ** (dt / demi_vie_lente)
                vf = vf * kf + d * d
                wf = wf * kf + dt
                vs = vs * ks + d * d
                ws = ws * ks + dt
                horloge += dt
            else:
                kf = 0.5 ** (silence_max / demi_vie_rapide)
                ks = 0.5 ** (silence_max / demi_vie_lente)
                vf *= kf
                wf *= kf
                vs *= ks
                ws *= ks
                horloge += silence_max
    return r


def agitation(marche: dict) -> np.ndarray:
    """Agitation du marché à chaque seconde (1 = normale), connue avant la seconde : volatilité des deux dernières
    minutes cotées divisée par la volatilité lente (six heures cotées). Vaut 1 tant que six heures n'ont pas été vues."""
    c = config()["agitation"]
    return _agitation(np.ascontiguousarray(marche["sec"], dtype=np.int64),
                      np.ascontiguousarray(marche["mc"], dtype=np.float64),
                      float(c["demi_vie_rapide"]), float(c["demi_vie_lente"]), float(c["silence_max"]))


def facteur_agitation(agit: np.ndarray, scenario: str = "base") -> np.ndarray:
    c = config()
    pente = float(c["scenarios"][scenario]["pente_agitation"])
    return np.minimum(1.0 + pente * np.maximum(np.asarray(agit, dtype=np.float64) - 1.0, 0.0), float(c["agitation"]["plafond"]))


def demi_spread(sym: str, sec: np.ndarray, scenario: str, agit: np.ndarray) -> np.ndarray:
    """Demi-spread en points du compte visé, à chaque seconde. `agit` : sortie de `agitation` (obligatoire)."""
    sec = np.asarray(sec, dtype=np.int64)
    agit = np.asarray(agit, dtype=np.float64)
    if agit.shape != sec.shape:
        raise ValueError("demi_spread : l'agitation doit avoir une valeur par seconde")
    return 0.5 * spread_annonce(sym) * facteur_horaire(sym, sec, scenario) * facteur_agitation(agit, scenario)
