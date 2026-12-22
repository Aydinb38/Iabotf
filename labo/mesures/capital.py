"""Compatibilité d'un indice avec le capital du propriétaire (§4 : 2 000 USD) : peut-on y prendre les trades du banc ?

Rien n'est lu ici sur le marché : le prix et les stops viennent des mesures du banc (labo/banc/etape2.py). La taille d'un
contrat et sa devise viennent de labo/config/indices_fusion.json, les changes de labo/banc/change_indicatif.json.
Fusion ne publie pas le lot minimal des indices : deux hypothèses sont jugées (0,01 et 0,1 lot, le pas étant supposé égal au
lot minimal) ; la vraie valeur sera lue sur le compte par outils/mt5/MesureCompte.mq5.

Pour chaque hypothèse et chaque stop, la « finesse » est le plus petit ordre rapporté à la taille que le banc veut prendre
(`risque` du capital perdu au stop, levier plafonné comme la liste officielle). Le robot arrondit sa taille vers le bas au pas
de lot : il perd donc, à chaque trade, entre 0 et « finesse » de sa taille, soit la moitié en moyenne. Verdict :
    incompatible              le plus petit ordre dépasse le levier du compte sur cet indice (champ `levier_retenu` de
                              indices_fusion.json : 20 ou 10), ou dépasse la taille visée
                              (finesse > 100 % : aucun trade du banc ne peut être pris sans risquer plus que prévu) ;
    compatible avec réserve   finesse entre 10 et 100 % : les trades passent, mais avec une taille nettement rabotée ;
    compatible                finesse d'au plus 10 % (en moyenne, au plus 5 % de la taille perdue à l'arrondi ; 10 % est aussi
                              l'écart de taille que outils/interdits.py tient pour négligeable).
La frontière des 10 % ne sépare que « compatible » et « avec réserve » : elle ne change jamais le classement.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from outils import score

RACINE = Path(__file__).resolve().parents[2]
CONFIG = RACINE / "labo" / "config" / "indices_fusion.json"
CHANGE = RACINE / "labo" / "banc" / "change_indicatif.json"
CAPITAL = score.CAPITAL_REFERENCE
LOTS_MIN = (0.01, 0.1)
FINESSE_BONNE = 0.10
OK, RESERVE, NON = "compatible", "compatible avec réserve", "incompatible"
GRAVITE = {OK: 0, RESERVE: 1, NON: 2}


@lru_cache(maxsize=1)
def _indices() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))["indices"]


@lru_cache(maxsize=1)
def _changes() -> dict:
    return json.loads(CHANGE.read_text(encoding="utf-8"))["usd_par_unite"]


def valeur_du_lot_usd(fusion: str, prix: float) -> float:
    """Notionnel d'un lot en USD (prix × taille du contrat × change) ; `fusion` : nom de l'indice chez Fusion."""
    x = _indices()[fusion]
    return float(prix) * float(x["taille_contrat"]) * float(_changes()[x["devise"]])


def _pct(x: float) -> str:
    return f"{100 * x:.3g}".replace(".", ",") + " %"


def juger(fusion: str, prix: float, stops: dict[str, float], risque: float, lot_min: float, capital: float = CAPITAL) -> dict:
    """Verdict pour un lot minimal supposé. `stops` : {nom: distance du stop en part du prix} ; le plus exigeant l'emporte."""
    if not stops or not prix > 0 or not all(s > 0 for s in stops.values()):
        raise ValueError(f"{fusion} : prix et stops positifs exigés")
    ordre = lot_min * valeur_du_lot_usd(fusion, prix)
    levier, permis, plafond = ordre / capital, score.levier_du_compte(fusion), score.levier_de_taille(fusion)
    par_stop, pire = {}, OK
    for nom, s in stops.items():
        visee = min(risque / s, plafond)
        finesse = levier / visee
        if levier > permis:
            v, raison = NON, f"le plus petit ordre demande un levier de {levier:.1f}, au-dessus de {permis:g}"
        elif finesse > 1.0:
            v, raison = NON, (f"le plus petit ordre ({levier:.2f} × le capital) dépasse la taille visée ({visee:.2f}) : il perdrait "
                              f"{_pct(levier * s)} du capital au stop au lieu de {_pct(risque)}")
        elif finesse > FINESSE_BONNE:
            v, raison = RESERVE, f"le pas de lot vaut {_pct(finesse)} de la taille visée ({visee:.2f} × le capital)"
        else:
            v, raison = OK, f"le pas de lot ne vaut que {_pct(finesse)} de la taille visée ({visee:.2f} × le capital)"
        par_stop[nom] = {"stop_part_du_prix": s, "taille_visee": visee, "perte_au_stop_pct": 100.0 * levier * s, "finesse": finesse,
                         "pas_dans_la_taille_visee": int(1.0 / finesse + 1e-9), "verdict": v, "raison": raison}
        pire = v if GRAVITE[v] > GRAVITE[pire] else pire
    dur = max(par_stop.values(), key=lambda x: x["finesse"])
    return {"lot_min": lot_min, "levier_du_compte": permis, "plus_petit_ordre_usd": ordre, "levier_du_plus_petit_ordre": levier, "par_stop": par_stop, "verdict": pire,
            "raison": dur["raison"], "perte_au_stop_pct": dur["perte_au_stop_pct"], "finesse": dur["finesse"],
            "capital_pour_prendre_les_trades_usd": capital * max(dur["finesse"], levier / permis),
            "capital_pour_etre_compatible_usd": capital * dur["finesse"] / FINESSE_BONNE}


def compatibilite(fusion: str, prix: float, stops: dict[str, float], risque: float, capital: float = CAPITAL) -> dict:
    """Verdicts pour les deux lots minimaux supposés. « exclu » : incompatible dans les deux hypothèses."""
    x = _indices()[fusion]
    hyp = {f"{lot:g}": juger(fusion, prix, stops, risque, lot, capital) for lot in LOTS_MIN}
    petits = sorted(nom for nom, v in x["levier_par_entite"].items() if v["levier"] == "1:10")
    return {"capital_usd": capital, "prix": float(prix), "devise": x["devise"], "taille_contrat": x["taille_contrat"],
            "usd_par_unite": _changes()[x["devise"]], "valeur_du_lot_usd": valeur_du_lot_usd(fusion, prix), "risque_par_trade": risque,
            "hypotheses": hyp, "verdicts": {k: v["verdict"] for k, v in hyp.items()}, "exclu": all(v["verdict"] == NON for v in hyp.values()),
            "a_verifier": f"levier de 1:10 seulement annoncé pour {', '.join(petits)}" if petits else None}
