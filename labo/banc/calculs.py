"""Calculs communs des bancs d'essai : issue d'un trade d'après l'échelle, une position à la fois, gains du jour.

Ces calculs servent au TRI rapide (des milliers de variantes). Les scores officiels d'un champion viennent toujours
du moteur (labo/moteur.py) et du juge (outils/score.py) : voir labo/banc/etape2.py, commande « officiel ».

Taille des positions (convention de l'étape 2, à optimiser à l'étape 7) : chaque trade risque la même part du
capital `risque` si son stop est touché ; fraction = risque × prix / distance du stop, plafonnée par le levier DE L'INDICE
(`levier_de(sym)` : 19,5 sur les grands indices, 9,75 sur les petits, décision D065).

Spread trop large : aucune décision n'est proposée à un instant où le spread dépasse `interdits.SPREAD_MAX` (la constante du juge,
en part du prix). Le spread de l'instant est connu à la décision ; la règle est la même pour tous les indices.
"""
from __future__ import annotations

import numpy as np
from numba import njit

from labo import etiquettes, marche
from outils import interdits, rejouer_ticks, score, stats

RISQUE = 0.005          # part du capital risquée par trade (convention de comparaison, voir docs/DECISIONS.md)
MARGE_FERMETURE_S = int(marche.config()["marge_admission_s"])


def levier_de(sym: str) -> float:
    """Plafond des tailles sur cet indice : celui de sa liste officielle (`score.plafonner_tailles`)."""
    return score.levier_de_taille(sym)


def indice_mult(d: dict, valeur: float) -> int:
    i = int(np.argmin(np.abs(d["mult_tp"] - valeur)))
    if abs(d["mult_tp"][i] - valeur) > 1e-9:
        raise ValueError(f"multiple {valeur} absent de l'échelle {d['mult_tp']}")
    return i


def indice_horizon(d: dict, secondes: int) -> int:
    i = int(np.argmin(np.abs(d["horizons"] - secondes)))
    if d["horizons"][i] != secondes:
        raise ValueError(f"durée {secondes} absente de l'échelle {d['horizons']}")
    return i


def issue(d: dict, tp: float, sl: float, duree_s: int, sens: int):
    """(résultat net en points, code, durée en secondes) pour l'objectif `tp` et le stop `sl` (en unités)."""
    return etiquettes.issue(d, indice_mult(d, tp), indice_mult(d, sl), indice_horizon(d, duree_s), sens)


def spread_permis(prix: np.ndarray, demi: np.ndarray) -> np.ndarray:
    """Vrai quand le spread de l'instant ne dépasse pas le plafond du juge des interdits (part du prix)."""
    return 2.0 * np.asarray(demi, dtype=np.float64) <= interdits.SPREAD_MAX * np.asarray(prix, dtype=np.float64)


def eligibles(d: dict, duree_s: int) -> np.ndarray:
    """Décisions admises pour un trade de durée maximale `duree_s` : il tient, avec la marge d'admission, avant la fin
    utilisable de `labo.marche.limites` (fenêtre du courtier visé et horaire habituel de la source, connus à la
    décision), et le spread n'est pas au-dessus du plafond du juge.

    Rien ici ne lit l'avenir, et le générateur du champion (labo/banc/generateur.py) applique les mêmes règles. En particulier, une
    décision dont l'échéance n'est pas dans les données lues (la source s'arrête avant la fin de la période) est gardée : à la
    décision, personne ne le sait. Son trade est valorisé à la dernière cotation connue, par l'échelle comme par le moteur."""
    besoin = duree_s + MARGE_FERMETURE_S
    return d["valide"] & (d["sec_avant_fin"].astype(np.int64) >= besoin) & spread_permis(d["prix"], d["demi"])


def traverse_silence(d: dict, duree_s: int) -> np.ndarray:
    """Décisions dont le trade de durée `duree_s` rencontre un silence imprévu de la source avant son échéance
    (compte après coup : `t_trou` lit le futur, il ne sert ni à admettre ni à décider)."""
    return d["t_trou"].astype(np.int64) < duree_s


@njit(cache=True)
def _une_a_la_fois(t_dec, duree, candidat):
    n = t_dec.shape[0]
    pris = np.zeros(n, np.bool_)
    libre = -1
    for i in range(n):
        if candidat[i] and t_dec[i] >= libre:
            pris[i] = True
            libre = t_dec[i] + duree[i] + 60          # la position suivante part au plus tôt à la bougie d'après
    return pris


def une_a_la_fois(t_dec: np.ndarray, duree: np.ndarray, candidat: np.ndarray) -> np.ndarray:
    """Masque des trades pris quand une seule position peut être ouverte à la fois (ordre du temps)."""
    return _une_a_la_fois(np.ascontiguousarray(t_dec, dtype=np.int64), np.ascontiguousarray(duree, dtype=np.int64),
                          np.ascontiguousarray(candidat, dtype=np.bool_))


def fraction(prix: np.ndarray, unite: np.ndarray, sl, risque: float, levier: float) -> np.ndarray:
    """Taille demandée par trade (notionnel / capital) : `risque` perdu si le stop (`sl` unités, un nombre ou un par trade) est
    touché, sous le `levier` de l'indice (`levier_de`)."""
    prix = np.asarray(prix, dtype=np.float64)
    return np.minimum(risque * prix / np.maximum(np.asarray(sl, dtype=np.float64) * np.asarray(unite, dtype=np.float64), 1e-12), levier)


def rendement(d: dict, pnl_points: np.ndarray, sl, risque: float, levier: float) -> np.ndarray:
    """Rendement de chaque trade en part du capital : taille × résultat / prix."""
    return fraction(d["prix"], d["unite"], sl, risque, levier) * pnl_points / d["prix"].astype(np.float64)


def retenir(table, levier: float) -> tuple:
    """Ordres gardés d'une liste du moteur, avec leur taille : une position à la fois, tailles que le compte permet, ordres sans
    place retirés. Le banc et le générateur du champion passent tous les deux ici : ils gardent donc les mêmes ordres.
    Rend (liste, comptes). Rien n'y lit l'avenir : un ordre dépend de ceux qui étaient ouverts ou finis avant lui."""
    n = len(table)
    libre = rejouer_ticks.une_position_a_la_fois(table["t_dec"].to_numpy(np.int64), table["t_sortie"].to_numpy(np.int64), np.ones(n, bool))
    table = table[libre].reset_index(drop=True)
    demandees = table["fraction"].to_numpy(np.float64)
    tailles = score.plafonner_tailles(table, levier=levier) if len(table) else demandees
    place = tailles > 0
    return table.assign(fraction=tailles)[place].reset_index(drop=True), {
        "position_encore_ouverte": int((~libre).sum()), "sans_place": int((~place).sum()), "tailles_reduites": int((place & (tailles < demandees)).sum())}


def gains_du_jour(jour: np.ndarray, r: np.ndarray, jours_tous: np.ndarray) -> np.ndarray:
    """Somme des rendements par journée de séance (0 les jours sans trade)."""
    g = np.zeros(jours_tous.shape[0])
    if r.shape[0]:
        pos = np.searchsorted(jours_tous, jour)
        np.add.at(g, pos, r)
    return g


def score_rapide(g: np.ndarray) -> float | None:
    """Même formule que le score officiel, en points de base par jour, sur des gains du jour du tri : borne basse de la
    croissance du capital réinvesti. Le niveau de prudence est celui du juge pour cette durée (`stats.niveau_prudent`) et,
    comme chez lui, il n'y a pas de score sous `score.JOURS_MIN` journées. Compte ruiné : pas de score non plus."""
    if g.shape[0] < score.JOURS_MIN or (g <= -1.0).any():
        return None
    return float(np.expm1(stats.borne_basse(np.log1p(g))) * score.PB)


def resume(g: np.ndarray, r: np.ndarray) -> dict:
    """Mesures rapides (tri) : le score officiel vient de outils/score.py, sur la liste d'ordres du moteur."""
    nj = g.shape[0]
    nt = r.shape[0]
    gagn = r > 0
    return {"score_pb": score_rapide(g), "niveau_borne": stats.niveau_prudent(nj) if nj >= score.JOURS_MIN else None,
            "gain_jour_pb": float(g.mean()) * 1e4 if nj else 0.0,
            "trades_par_jour": nt / nj if nj else 0.0, "win_rate": float(gagn.mean()) if nt else float("nan"),
            "gagnants_par_jour": float(gagn.sum()) / nj if nj else 0.0,
            "gain_par_trade_pb": float(r.mean()) * 1e4 if nt else 0.0, "n_trades": int(nt), "n_jours": int(nj),
            "part_jours_gagnants": float((g > 0).mean()) if nj else 0.0, "sharpe_jour": stats.sharpe(g) if nj > 2 else float("nan")}
