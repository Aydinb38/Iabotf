"""JUGE — construit le « marché » complet donné au moteur : prix milieu par seconde + coûts du compte visé.

    marche = charger("USTEC", "2024-01-01", "2024-07-01")            # scénario de coûts « base »
    marche["sec"]                                    secondes cotées (UTC)
    marche["mo"], ["mh"], ["ml"], ["mc"]             prix milieu de la seconde : ouverture, haut, bas, clôture (points)
    marche["n"]                                      nombre de ticks de la seconde
    marche["agitation"]                              agitation du marché (1 = normale), connue AVANT la seconde
    marche["demi"]                                   demi-spread du compte visé (points) : heure, agitation, scénario
    marche["gliss"]                                  glissement de stop attendu (points), selon la volatilité du moment
    marche["spread_source"]                          spread de la source à la clôture de la seconde (information seule)

CE QU'UN GÉNÉRATEUR D'ORDRES A LE DROIT DE LIRE pour décider à la seconde i (premier tick de la seconde) :
toutes les colonnes des secondes strictement antérieures, et pour la seconde i elle-même seulement `sec`, `mo`,
`agitation` et `demi`. Les colonnes `mh`, `ml`, `mc`, `n`, `gliss` et `spread_source` de la seconde i contiennent déjà
toute la seconde : les lire est une lecture du futur (détectée par outils/causalite.py).

Fin de cotation : la source de ticks s'arrête parfois avant la fermeture officielle du courtier visé (pause quotidienne
plus longue, jours spéciaux, pannes). On ne simule pas un trade à travers un silence de la source : `limites` donne,
pour chaque décision, la fin utilisable (la plus proche de la fin de la fenêtre du courtier et du prochain silence de
plus de `trou_s` secondes), l'heure limite à donner au moteur et le masque des décisions admises pour une durée.

Toute lecture passe par labo/donnees/acces.py, donc par le gardien des données scellées et de la zone de contrôle.
"""
from __future__ import annotations

import datetime as _dt
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from labo import couts, horaires, moteur
from labo.donnees import acces

CONFIG = Path(__file__).resolve().parent / "config" / "moteur.json"
COLONNES = ("sec", "mo", "mh", "ml", "mc", "n", "spread_source", "agitation", "demi", "gliss")
COLONNES_LISIBLES_A_LA_DECISION = ("sec", "mo", "agitation", "demi")


@lru_cache(maxsize=1)
def config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def parametres_moteur() -> dict:
    """Paramètres d'exécution figés (les mêmes pour toutes les expériences), à passer à moteur.simuler.

    dist_min : distance minimale stop/objectif imposée par le courtier ; aucune valeur officielle publiée pour les
    indices de Fusion (labo/config/indices_fusion.json) : 0 en attendant la lecture sur le compte.
    gliss_marche : glissement supplémentaire des ordres au marché (0 : le délai d'exécution est déjà dans le moteur)."""
    c = config()
    return {"gliss_marche": float(c["gliss_marche"]), "dist_min": float(c["dist_min"])}


def habiller(m: dict, sym: str, scenario: str = "base", multiplicateur_gliss: float = 1.0) -> dict:
    """Ajoute les coûts (agitation, demi-spread, glissement de stop) à un marché brut, par une seule récurrence qui part
    du premier instant du tableau (marchés fabriqués, marchés modifiés par outils/causalite.py). Les marchés réels
    passent par `charger`, qui ancre la récurrence au début du mois précédent."""
    c = config()
    m["agitation"] = couts.agitation(m)
    m["demi"] = couts.demi_spread(sym, m["sec"], scenario, m["agitation"])
    m["gliss"] = moteur.glissement_stop(m, c["k_gliss"], c["demi_vie_gliss"]) * float(multiplicateur_gliss)
    m["symbole"] = sym
    m["scenario"] = scenario
    m["multiplicateur_gliss"] = float(multiplicateur_gliss)
    return m


def _debut_mois(y: int, mo: int) -> int:
    """Minuit UTC du premier jour d'un mois civil, en secondes Unix."""
    return (_dt.date(y, mo, 1) - _dt.date(1970, 1, 1)).days * 86400


def _mois_de(t: int) -> tuple[int, int]:
    d = _dt.date(1970, 1, 1) + _dt.timedelta(days=int(t) // 86400)
    return d.year, d.month


def _decale(y: int, mo: int, k: int) -> tuple[int, int]:
    i = y * 12 + (mo - 1) + k
    return i // 12, i % 12 + 1


def charger(sym: str, debut: str, fin: str, scenario: str = "base", motif: str = "", multiplicateur_gliss: float = 1.0,
            regard_controle: tuple | None = None, mois_absents: str = "erreur") -> dict:
    """Marché de [debut, fin) (dates ISO, UTC, fin exclue), coûts compris.

    ANCRAGE MENSUEL. Les moyennes des coûts ont de la mémoire (agitation : six heures cotées). Pour que le marché
    d'un instant ne dépende ni du début ni de la fin de la période demandée — au bit près —, l'agitation et le
    glissement d'un instant du mois civil M (UTC) sont toujours calculés par la même récurrence : elle part, à l'état
    neutre, du premier instant coté du mois M − 1 et ne lit rien d'autre que les mois M − 1 et M. Lire une période
    en une fois ou mois par mois donne donc exactement les mêmes prix, les mêmes spreads et les mêmes trades.
    Le mois qui précède la période est lu pour cela (toléré s'il est absent : début de l'historique).

    regard_controle=(étape, motif) est exigé si la période touche la zone de contrôle (le regard est compté).
    mois_absents : "erreur" (défaut) refuse une période dont un mois manque ; "tolerer" l'accepte et la liste
    des mois manquants est rendue dans marche["mois_absents"]."""
    c = config()
    d, f = acces._s(debut), acces._s(fin)
    if f <= d:
        raise ValueError(f"période vide ou à l'envers : {debut} → {fin}")
    y0, m0 = _mois_de(d)
    ancre = _debut_mois(*_decale(y0, m0, -1))
    elan = -((ancre - d) // 86400)                              # jours entiers, arrondis vers le haut, jusqu'à l'ancre
    m = acces.charger_milieu(sym, debut, fin, motif or f"marche {sym} {debut} {fin}", regard_controle=regard_controle,
                             mois_absents=mois_absents, elan_jours=elan)
    sec = m["sec"]
    agit = np.ones(sec.shape[0], np.float64)
    gliss = np.zeros(sec.shape[0], np.float64)
    y, mo = y0, m0
    while _debut_mois(y, mo) < f:
        i0 = int(np.searchsorted(sec, _debut_mois(*_decale(y, mo, -1)), side="left"))
        i1 = int(np.searchsorted(sec, _debut_mois(y, mo), side="left"))
        i2 = int(np.searchsorted(sec, _debut_mois(*_decale(y, mo, 1)), side="left"))
        if i2 > i1:
            morceau = {"sec": sec[i0:i2], "mc": m["mc"][i0:i2], "n": m["n"][i0:i2]}
            agit[i1:i2] = couts.agitation(morceau)[i1 - i0:]
            gliss[i1:i2] = moteur.glissement_stop(morceau, c["k_gliss"], c["demi_vie_gliss"])[i1 - i0:]
        y, mo = _decale(y, mo, 1)
    m["agitation"] = agit
    m["demi"] = couts.demi_spread(sym, sec, scenario, agit)
    m["gliss"] = gliss * float(multiplicateur_gliss)
    m["symbole"], m["scenario"], m["multiplicateur_gliss"] = sym, scenario, float(multiplicateur_gliss)
    a = int(np.searchsorted(sec, d, side="left"))
    for k in COLONNES:
        m[k] = m[k][a:]
    m["debut"], m["fin"] = debut, fin
    return m


def fin_cotation(sec: np.ndarray, t: np.ndarray, trou_s: int | None = None) -> np.ndarray:
    """Pour chaque instant de `t` : instant de la dernière cotation avant le prochain silence de plus de `trou_s`
    secondes (la dernière cotation des données s'il n'y en a pas ; -1 si `t` est après la dernière cotation)."""
    sec = np.asarray(sec, dtype=np.int64)
    t = np.asarray(t, dtype=np.int64)
    if trou_s is None:
        trou_s = int(config()["trou_s"])
    if sec.shape[0] == 0:
        return np.full(t.shape[0], -1, np.int64)
    fins = np.concatenate([sec[:-1][np.diff(sec) > trou_s], sec[-1:]])
    k = np.searchsorted(fins, t, side="left")
    res = np.full(t.shape[0], -1, np.int64)
    ok = k < fins.shape[0]
    res[ok] = fins[k[ok]]
    return res


def limites(m: dict, t_dec: np.ndarray, sym: str | None = None) -> dict:
    """Fin utilisable de chaque décision et heure limite à donner au moteur.

    fin        : min(fin de la fenêtre du courtier visé, fin de cotation de la source) ; -1 si le courtier est fermé
    t_limite   : fin − marge_limite_s (colonne « t_limite » des ordres : sortie forcée avant la fin)
    admis(d)   : décisions admises pour une durée maximale d : t_dec + d + marge_admission_s <= fin"""
    c = config()
    sym = sym or m["symbole"]
    t_dec = np.asarray(t_dec, dtype=np.int64)
    ouvert, _debut, fin_f = horaires.bornes(sym, t_dec)
    fin_c = fin_cotation(m["sec"], t_dec, int(c["trou_s"]))
    fin = np.where(ouvert & (fin_c >= 0), np.minimum(fin_f, fin_c), -1).astype(np.int64)
    marge_adm = int(c["marge_admission_s"])

    def admis(duree) -> np.ndarray:
        return (fin >= 0) & (t_dec + np.asarray(duree, dtype=np.int64) + marge_adm <= fin)

    return {"fin": fin, "t_limite": np.where(fin >= 0, fin - int(c["marge_limite_s"]), -1).astype(np.int64), "admis": admis}


def journees(m: dict, min_secondes: int = 3600) -> np.ndarray:
    """Journées de séance présentes (au moins `min_secondes` secondes cotées)."""
    from labo.calendrier import journees as _j
    return _j(m["sec"], min_secondes)
