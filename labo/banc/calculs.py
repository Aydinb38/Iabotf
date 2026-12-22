"""Calculs communs des bancs d'essai : issue d'un trade d'après l'échelle, une position à la fois, gains du jour.

Ces calculs servent au TRI rapide (des milliers de variantes). Les scores officiels d'un champion viennent toujours
du moteur (labo/moteur.py) et du juge (outils/score.py) : voir labo/banc/officiel.py.

Taille des positions (convention de l'étape 2, à optimiser à l'étape 7) : chaque trade risque la même part du
capital `risque` si son stop est touché ; fraction = risque × prix / distance du stop, plafonnée par le levier.
"""
from __future__ import annotations

import numpy as np
from numba import njit

from labo import etiquettes, marche

RISQUE = 0.005          # part du capital risquée par trade (convention de comparaison, voir docs/DECISIONS.md)
LEVIER_MAX = 20.0       # levier le plus bas annoncé pour les grands indices (entité européenne) : plafond prudent
MARGE_FERMETURE_S = int(marche.config()["marge_admission_s"])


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


def eligibles(d: dict, duree_s: int) -> np.ndarray:
    """Décisions admises pour un trade de durée maximale `duree_s` : il tient, avec la marge d'admission, avant la fin
    utilisable de `labo.marche.limites` (fenêtre du courtier visé et horaire habituel de la source, connus à la
    décision), et son échéance est observée dans les données lues (sinon son issue ne serait qu'une estimation)."""
    besoin = duree_s + MARGE_FERMETURE_S
    observee = d["t_ech"][:, indice_horizon(d, duree_s)] < etiquettes.JAMAIS - 1
    return d["valide"] & (d["sec_avant_fin"].astype(np.int64) >= besoin) & observee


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


def rendement(d: dict, pnl_points: np.ndarray, sl: float, risque: float = RISQUE, levier: float = LEVIER_MAX) -> np.ndarray:
    """Rendement de chaque trade en part du capital : fraction × résultat / prix."""
    prix = d["prix"].astype(np.float64)
    dist = sl * d["unite"].astype(np.float64)
    fraction = np.minimum(risque * prix / np.maximum(dist, 1e-12), levier)
    return fraction * pnl_points / prix


def gains_du_jour(jour: np.ndarray, r: np.ndarray, jours_tous: np.ndarray) -> np.ndarray:
    """Somme des rendements par journée de séance (0 les jours sans trade)."""
    g = np.zeros(jours_tous.shape[0])
    if r.shape[0]:
        pos = np.searchsorted(jours_tous, jour)
        np.add.at(g, pos, r)
    return g


def resume(g: np.ndarray, r: np.ndarray) -> dict:
    """Mesures rapides (tri) : la borne basse officielle vient de outils/score.py."""
    from outils import stats
    nj = g.shape[0]
    nt = r.shape[0]
    gagn = r > 0
    return {"score_pb": stats.borne_basse(g) * 1e4 if nj >= 2 else float("nan"), "gain_jour_pb": float(g.mean()) * 1e4 if nj else 0.0,
            "trades_par_jour": nt / nj if nj else 0.0, "win_rate": float(gagn.mean()) if nt else float("nan"),
            "gagnants_par_jour": float(gagn.sum()) / nj if nj else 0.0,
            "gain_par_trade_pb": float(r.mean()) * 1e4 if nt else 0.0, "n_trades": int(nt), "n_jours": int(nj),
            "part_jours_gagnants": float((g > 0).mean()) if nj else 0.0, "sharpe_jour": stats.sharpe(g) if nj > 2 else float("nan")}
