"""JUGE — le témoin au hasard : mêmes heures, mêmes sorties, mêmes frais, entrées tirées au sort.

Pour chaque trade de la stratégie, on garde l'heure de la journée (à la minute près), l'objectif, le stop,
la durée maximale et la taille ; on tire au sort le JOUR (parmi les journées testées) et le SENS (pile ou face).
On rejoue ces ordres dans le même moteur, avec les mêmes coûts, et on calcule le même score.
Le témoin obéit aux mêmes règles d'admission que la stratégie (labo.marche.limites) : un ordre tiré à une heure où,
ce jour-là, le courtier est fermé ou la source cesse de coter avant la fin du trade n'est pas envoyé, et l'heure
limite de sortie est celle du jour tiré.
Répété `n_tirages` fois, cela donne la distribution du score « sans aucun talent d'entrée ».

    valeur p = part des témoins qui font au moins aussi bien que la stratégie.

Une stratégie n'a de mérite que si elle bat nettement ce témoin : un objectif minuscule avec un stop immense
donne un win rate énorme au témoin aussi.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import moteur  # noqa: E402
from outils import score, stats  # noqa: E402
from outils.temps import debut_journee as _debut_journee, decalage_ny, jour_de_seance  # noqa: E402


def tirer(marche: dict, ordres: dict, jours: np.ndarray, n_tirages: int = 200, graine: int = stats.GRAINE,
          fraction=1.0, parametres_moteur: dict | None = None) -> dict:
    """Rejoue les ordres avec des entrées au hasard.

    ordres : ceux réellement pris par la stratégie (t_dec, sens, tp, sl, duree_max, t_limite facultatif).
    jours  : journées de séance de la période testée (identifiants).
    """
    pm = parametres_moteur or {}
    rng = np.random.default_rng(graine)
    t_dec = np.asarray(ordres["t_dec"], dtype=np.int64)
    n = t_dec.shape[0]
    jours = np.unique(np.asarray(jours, dtype=np.int64))
    j0 = jour_de_seance(t_dec)
    debut0 = _debut_journee(j0)
    decal = t_dec - debut0                                   # position dans la journée de séance (secondes)
    debut_jours = _debut_journee(jours)
    frac = np.broadcast_to(np.asarray(fraction, dtype=np.float64), (n,))
    scores = np.empty(n_tirages)
    wr = np.empty(n_tirages)
    gains = np.empty(n_tirages)
    n_exec = np.empty(n_tirages)
    for b in range(n_tirages):
        tirage_j = rng.integers(0, jours.shape[0], size=n)
        t_new = debut_jours[tirage_j] + decal
        # l'heure locale de New York reste la même : on corrige si le changement d'heure diffère
        t_new = t_new - (decalage_ny(t_new) - decalage_ny(debut_jours[tirage_j]))
        ordre = np.argsort(t_new, kind="stable")
        o = {"t_dec": t_new[ordre], "sens": rng.choice(np.array([-1, 1]), size=n),
             "tp": np.broadcast_to(np.asarray(ordres["tp"], dtype=np.float64), (n,))[ordre],
             "sl": np.broadcast_to(np.asarray(ordres["sl"], dtype=np.float64), (n,))[ordre]}
        if "duree_max" in ordres:
            o["duree_max"] = np.broadcast_to(np.asarray(ordres["duree_max"]), (n,))[ordre]
        frac_b = frac[ordre]
        if "symbole" in marche:
            # marché du laboratoire : mêmes règles d'admission et même heure limite que pour la stratégie
            from labo import marche as _marche
            lim = _marche.limites(marche, o["t_dec"], marche["symbole"])
            admis = lim["admis"](o["duree_max"] if "duree_max" in o else 0)
            o = {k: v[admis] for k, v in o.items()}
            o["t_limite"] = lim["t_limite"][admis]
            frac_b = frac_b[admis]
        elif "t_limite" in ordres:
            ecart_lim = np.broadcast_to(np.asarray(ordres["t_limite"], dtype=np.int64), (n,)) - t_dec
            o["t_limite"] = (t_new + ecart_lim)[ordre]
        res = moteur.simuler(marche, o, sans_limite="t_limite" not in o, **pm)
        table = moteur.vers_table(res, o, fraction=frac_b)
        sc = score.calculer(table, jours, controle_interdits=False)
        scores[b] = sc["score"] if sc.get("score") is not None else np.nan
        wr[b] = sc.get("win_rate", np.nan)
        gains[b] = sc.get("gain_jour_moyen_pb", np.nan)
        n_exec[b] = sc.get("n_trades", 0)
    return {"scores": scores, "win_rates": wr, "gains_moyens_pb": gains, "n_trades": n_exec}


def juger(score_strategie: dict, temoin: dict) -> dict:
    """Compare la stratégie à la distribution du témoin."""
    s = score_strategie.get("score")
    g = score_strategie.get("gain_jour_moyen_pb")
    t_scores = temoin["scores"][np.isfinite(temoin["scores"])]
    t_gains = temoin["gains_moyens_pb"][np.isfinite(temoin["gains_moyens_pb"])]
    if s is None or t_scores.shape[0] == 0:
        return {"bat_le_hasard": False, "p_valeur": 1.0, "raison": "score absent"}
    p_gain = stats.p_valeur_temoin(g, t_gains)
    return {
        "bat_le_hasard": bool(p_gain < 0.01 and s > 0),
        "p_valeur": p_gain,
        "gain_strategie_pb": g,
        "gain_temoin_moyen_pb": float(t_gains.mean()),
        "gain_temoin_q95_pb": float(np.quantile(t_gains, 0.95)),
        "gain_temoin_max_pb": float(t_gains.max()),
        "win_rate_strategie": score_strategie.get("win_rate"),
        "win_rate_temoin_moyen": float(np.nanmean(temoin["win_rates"])),
        "avantage_win_rate": (score_strategie.get("win_rate") or 0.0) - float(np.nanmean(temoin["win_rates"])),
        "n_tirages": int(t_gains.shape[0]),
    }
