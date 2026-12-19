"""JUGE — comparaison d'un candidat avec le champion en place, sur les MÊMES journées (§5, « Décider »).

    garde si le score monte au-delà du bruit ; sinon, annule entièrement.

* Les deux listes d'ordres passent par le juge du score (outils/score.py), sur la même période :
    - candidat rejeté ou trop court  → le champion reste ;
    - champion rejeté ou trop court  → décision « indeterminee » : la comparaison n'a pas eu lieu, le candidat ne
      gagne jamais par forfait.
* On compare la croissance du capital réinvesti, journée par journée (log(1 + gain du jour)), par bootstrap
  stationnaire apparié (outils/stats.py). La valeur p est corrigée deux fois de l'effet de sélection :
    - par le nombre de variantes parmi lesquelles le candidat a été choisi (variantes inscrites pour l'étape
      depuis la comparaison précédente, outils/essais.py) ;
    - par le rang de la comparaison dans l'étape : la k-ième doit passer le seuil 5 % / (k × (k + 1))
      (5 % pour le test du score et 5 % pour celui du départage : 10 % en tout sur une étape entière).
  Ces deux nombres viennent du compteur automatique, pas de l'appelant.
* Il faut au moins 30 journées où les deux versions diffèrent : en dessous, rien ne peut être conclu.
* Départage (§3) : si l'écart de score est dans le bruit, le candidat ne remplace le champion que si son score
  n'est pas plus bas ET que son surplus de trades gagnants (de taille normale) par jour est lui-même au-delà du
  bruit, avec le même seuil. Une victoire au départage n'est pas une hausse du score : elle est marquée
  « par_departage » et le score de référence de l'étape ne monte pas.
* Tout ce qui recule (nombre de trades, win rate, journées gagnantes, perte maximale, dépendance aux meilleurs
  jours) est listé dans « reculs » : quand deux objectifs s'opposent, le gain du jour tranche (§2), mais la machine
  à boucles n'accepte un tour qui recule ailleurs que si ce recul est accepté par écrit (outils/boucle.py).

Ce que ce juge ne peut pas voir dans une liste d'ordres : si les journées jugées ont servi à régler le candidat.
Les tables doivent venir de la marche en avant (hors échantillon) ; la zone de contrôle, puis la zone scellée,
sont là pour attraper ce qui passerait quand même.

    python outils/comparer.py --candidat c.parquet --champion h.parquet --periode 2021-01-01 2025-12-01 --etape 3 \
           --sortie rapports/etape3/t012_comparaison.json
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import essais, score, stats  # noqa: E402

JOURS_DIFFERENTS_MIN = 30
NIVEAU_PAR_TEST = stats.NIVEAU_BRUIT / 2.0
RESUME = ["score", "croissance_jour_pb", "gain_jour_moyen_pb", "trades_par_jour", "gagnants_par_jour", "win_rate",
          "win_rate_equilibre", "part_journees_gagnantes", "perte_max", "sharpe_jour", "n_trades", "n_jours",
          "gain_jour_sans_5pct_meilleurs_trades_pb", "gain_jour_sans_5pct_meilleurs_jours_pb", "empreinte_table"]
SUIVIS = [("trades_par_jour", +1), ("gagnants_par_jour", +1), ("win_rate", +1), ("part_journees_gagnantes", +1),
          ("perte_max", +1), ("gain_jour_sans_5pct_meilleurs_jours_pb", +1)]      # +1 : plus grand = mieux


def empreinte_fichier(chemin: str | Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def _resume(s: dict) -> dict:
    if s.get("verdict") != "OK":
        return {"verdict": s.get("verdict"), "raisons": s.get("raisons", [])}
    return {k: s.get(k) for k in RESUME}


def comparer(tr_candidat: pd.DataFrame, tr_champion: pd.DataFrame, periode, etape: int,
             tr_reference: pd.DataFrame | None = None) -> dict:
    """Renvoie la décision ('candidat', 'champion' ou 'indeterminee') et toutes les mesures.

    periode : celle du juge du score (début, fin) ; etape : étape du projet, pour le compteur automatique des essais ;
    tr_reference : dernier champion couronné par une vraie hausse du score (facultatif) : une victoire au départage
    n'est accordée que si le score du candidat n'est pas plus bas que le sien non plus."""
    sc = score.calculer(tr_candidat, periode, detail=True)
    sh = score.calculer(tr_champion, periode, detail=True)
    res: dict = {"juge": "outils/comparer.py", "etape": int(etape),
                 "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "candidat": _resume(sc), "champion": _resume(sh), "reculs": [], "par_departage": False}
    if sh.get("verdict") != "OK":
        res.update({"decision": "indeterminee", "raison": "champion refusé par le juge du score : aucune comparaison possible",
                    "raisons_rejet": sh.get("raisons", [])})
        return res
    if sc.get("verdict") != "OK":
        res.update({"decision": "champion", "raison": "candidat refusé par le juge du score",
                    "raisons_rejet": sc.get("raisons", [])})
        return res
    if not np.array_equal(sc["_jours"], sh["_jours"]):
        res.update({"decision": "indeterminee", "raison": "les deux tables ne couvrent pas les mêmes journées"})
        return res
    cc, ch = sc["_croissances"], sh["_croissances"]
    n_diff = int((sc["_gains"] != sh["_gains"]).sum())
    res["n_jours_differents"] = n_diff
    if n_diff < JOURS_DIFFERENTS_MIN:
        res.update({"decision": "champion", "raison": f"trop peu de journées différentes ({n_diff}, minimum "
                                                      f"{JOURS_DIFFERENTS_MIN}) : rien ne peut être conclu"})
        return res
    place = essais.enregistrer_comparaison(etape, sc["empreinte_table"], sh["empreinte_table"], sharpe=sc.get("sharpe_jour"),
                                           jours=sc.get("n_jours"))
    # deux tests par comparaison (score, puis départage) : chacun reçoit la moitié du risque d'erreur
    cmp_ = stats.comparaison_appariee(cc, ch, rang=place["rang"], variantes=place["variantes"], niveau=NIVEAU_PAR_TEST)
    cmp_g = stats.comparaison_appariee(sc["_gagnants_jour"], sh["_gagnants_jour"], rang=place["rang"],
                                       variantes=place["variantes"], niveau=NIVEAU_PAR_TEST)
    score_reference = None
    if tr_reference is not None:
        sr = score.calculer(tr_reference, periode)
        score_reference = sr.get("score") if sr.get("verdict") == "OK" else None
    for cle, signe in SUIVIS:
        a, b = sc.get(cle), sh.get(cle)
        if a is None or b is None or not (np.isfinite(a) and np.isfinite(b)):
            continue
        if signe * (a - b) < -1e-12:
            res["reculs"].append({"mesure": cle, "champion": float(b), "candidat": float(a)})
    if cmp_["au_dela_du_bruit"] and sc["score"] > sh["score"]:
        decision, raison = "candidat", "score au-delà du bruit"
    elif cmp_["ecart_moyen"] >= 0 and sc["score"] >= sh["score"] and cmp_g["au_dela_du_bruit"] \
            and (score_reference is None or sc["score"] >= score_reference):
        decision, raison = "candidat", "écart de score dans le bruit, mais plus de trades gagnants par jour, au-delà du bruit (§3)"
        res["par_departage"] = True
    else:
        decision, raison = "champion", "pas d'amélioration au-delà du bruit"
    res.update({
        "decision": decision, "raison": raison,
        "comparaison": {"ecart_croissance_pb": cmp_["ecart_moyen"] * score.PB, "borne_basse_pb": cmp_["borne_basse"] * score.PB,
                        "p_valeur": cmp_["p_valeur"], "p_ajustee": cmp_["p_ajustee"], "seuil": cmp_["seuil"],
                        "rang_dans_l_etape": cmp_["rang"], "variantes_du_candidat": cmp_["variantes"],
                        "au_dela_du_bruit": cmp_["au_dela_du_bruit"], "n_tirages": cmp_["n_tirages"],
                        "hors_de_portee": cmp_["hors_de_portee"], "comparaison_deja_vue": place["deja_vue"]},
        "departage": {"surplus_gagnants_par_jour": cmp_g["ecart_moyen"], "p_valeur": cmp_g["p_valeur"],
                      "p_ajustee": cmp_g["p_ajustee"], "seuil": cmp_g["seuil"], "au_dela_du_bruit": cmp_g["au_dela_du_bruit"],
                      "score_de_reference": score_reference},
    })
    return res


def main() -> int:
    from outils import empreintes
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--candidat", required=True)
    p.add_argument("--champion", required=True)
    p.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=(None, None))
    p.add_argument("--periodes", default=None)
    p.add_argument("--etape", type=int, required=True)
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    periode = score.lire_periode(a.periode[0], a.periode[1], a.periodes)
    res = comparer(score.lire_table(a.candidat), score.lire_table(a.champion), periode, a.etape)
    res["entrees"] = {"candidat": a.candidat, "champion": a.champion, "periode": periode,
                      "sha256_candidat": empreinte_fichier(a.candidat), "sha256_champion": empreinte_fichier(a.champion)}
    res["empreinte_juges"] = empreintes.empreinte_globale()
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("decision", "raison", "par_departage") if k in res}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
