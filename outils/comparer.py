"""JUGE — comparaison d'un candidat avec le champion en place, sur les MÊMES journées (§5, « Décider »).

    garde si le score monte au-delà du bruit ; sinon, annule entièrement.

UNE COMPARAISON NE COMPTE QUE SI ELLE PASSE PAR LA MACHINE À BOUCLES (outils/boucle.py fermer). Cette commande lancée seule
donne une mesure, inscrite au compteur des essais, et rien d'autre : elle ne sait pas si la période donnée est celle sur
laquelle le champion a été jugé, si les reculs étaient annoncés, ni si la liste donnée comme champion en est bien un. La
machine le vérifie, et écrit au journal la période du champion (`champion_battu.periode`) : la porte la contrôle.

* Les deux listes d'ordres passent par le juge du score (outils/score.py), sur la même période :
    - candidat rejeté ou trop court  → le champion reste ;
    - champion rejeté ou trop court  → décision « indeterminee » : la comparaison n'a pas eu lieu, le candidat ne
      gagne jamais par forfait.
* On compare la croissance du capital réinvesti, journée par journée (log(1 + gain du jour)), par un test apparié
  (outils/stats.py). La valeur p est corrigée deux fois de l'effet de sélection :
    - par le nombre de variantes parmi lesquelles le candidat a été choisi (toutes les variantes et listes notées
      dans l'étape depuis son début, couronnements ou non, outils/essais.py) ; un candidat déjà inscrit à une étape
      antérieure porte aussi le compte de cette étape, variantes et comparaisons (D078) ;
    - par le rang de la comparaison dans l'étape : la k-ième doit passer le seuil 5 % / (k × (k + 1))
      (5 % pour le test du score et 5 % pour celui du départage : 10 % en tout sur une étape entière).
  Ces deux nombres viennent du compteur automatique, pas de l'appelant.
* Il faut au moins 30 journées où les gains des deux versions diffèrent vraiment : en dessous, rien ne peut être conclu.
  Couper les trades du champion en morceaux ne fait pas une nouvelle version : cela ne déplace le gain r d'un trade de
  taille f que d'un demi r² / f au plus (chaque morceau est rapporté à son propre prix d'entrée). Deux gains du jour plus
  proches que la somme des r² / f du champion ce jour-là sont donc tenus pour égaux.
* PERTES RARES. Une stratégie qui gagne presque toujours et perd rarement mais gros paraît sûre tant que ses pertes ne sont pas
  venues : sans garde, à 99,5 % de trades gagnants (10 par jour) sur 100 journées, 64 % des étapes de bruit voient un faux
  progrès, pour 10 % annoncés. La décision est donc « indeterminee » (les mesures restent rendues, rien n'est couronné) :
    - quand le candidat ou le champion a moins de JOURNEES_DE_PERTE_MIN journées de pertes sur la période ;
    - quand l'écart entre les deux a trop peu de journées où le candidat perd face au champion, et que son avance totale
      ne dépasse pas AVANCE_MIN_EN_STOPS stops (un module à pertes rares ajouté à un champion ordinaire). Au-delà, l'avance est
      trop grande pour venir seulement de stops qui auraient dû tomber et ne sont pas tombés.
    - quand le candidat, ou l'écart, a montré moins de STOPS_ENTIERS_MIN stops entiers, sauf avec cette même avance : une
      stratégie qui perd souvent un peu et rarement son stop entier a beaucoup de journées de pertes, mais son vrai risque
      n'a pas été vu.
  On compte des journées ÉQUIVALENTES, (Σ pertes)² / Σ pertes², sur les trades perdants de chaque journée : dix pertes de
  poussière à côté d'un seul vrai stop comptent pour une. Une journée gagnante où des trades ont perdu compte : on y a vu des
  stops. De même on compte des stops entiers équivalents, Σ (perte / stop)² : le nombre de stops entiers qui agiteraient
  autant le résultat ; une perte d'un dixième de stop en vaut un centième. Le stop est la plus grande perte possible si tous
  les stops ouverts en même temps sont touchés (couper un ordre en dix ne le réduit pas) ; pour l'écart, celui de ce que le
  candidat a en plus (ordres nouveaux, surplus de taille). Seuils choisis par la mesure (rapports/etape1/corrections/ter.md, point 8). Une période
  plus longue lève le doute.
* SCORE OFFICIEL du champion : celui de la dernière vraie hausse. Il est rendu dans `score_officiel` (après la décision)
  et `score_officiel_avant` ; le score mesuré de chaque table est dans `candidat` et `champion`. C'est le score officiel
  que doivent afficher la machine à boucles, la porte et le tableau de bord.
* Départage (§3, « à score équivalent, le plus de trades gagnants par jour ») : le candidat ne remplace le champion que si
    (a) la comparaison des scores ne tranche pas (ni hausse au-delà du bruit, ni gain moyen plus bas) ;
    (b) son surplus de trades gagnants (de taille normale) par jour est au-delà du bruit, avec le même seuil corrigé ;
    (c) son score n'est pas sous le score officiel du champion.
  Une victoire au départage est marquée « par_departage » et NE CHANGE PAS le score officiel : parmi des versions
  équivalentes, seules les plus chanceuses passent (c), et leur score mesuré monte par pur hasard. Pour la même raison,
  une vraie hausse contre un champion venu d'un départage n'ajoute au score officiel que l'écart mesuré avec lui.
* Tout ce qui recule (nombre de trades, win rate, journées gagnantes, perte maximale, dépendance aux meilleurs
  jours) est listé dans « reculs » : quand deux objectifs s'opposent, le gain du jour tranche (§2), mais la machine
  à boucles n'accepte un tour qui recule ailleurs que si ce recul était annoncé à l'ouverture du tour (outils/boucle.py).
* La zone scellée ne sert jamais à choisir entre deux versions, même ouverte. La zone de contrôle exige un regard
  déclaré (`regard_controle=(étape, motif)`), inscrit au registre.
* Un candidat qui ne peut pas être comparé (refusé, trop court, trop peu de journées différentes) est quand même inscrit
  au compteur des essais. La décision est inscrite aussi. Étape hors de 1 à 11 ou journal des essais abîmé : décision « indeterminee ».
* L'étape est celle du tour de boucle ouvert, lue dans le journal des boucles : un autre numéro est remplacé par le bon
  (champ `etape` du résultat), et refusé si aucun tour ne permet de trancher.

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

from outils import essais, interdits, scelle, score, stats  # noqa: E402

JOURS_DIFFERENTS_MIN = 30
JOURNEES_DE_PERTE_MIN = 5                            # journées de pertes équivalentes : en dessous, le risque n'a pas été vu
STOPS_ENTIERS_MIN = 5                                # stops entiers équivalents : en dessous, seules de petites pertes ont été vues
AVANCE_MIN_EN_STOPS = 15                             # avance sur le champion, en stops, qui se passe de pertes vues face à lui
ORDRE = ["t_entree", "t_sortie", "sens", "prix_entree", "prix_sortie", "sl_initial"]                  # ce qui fait qu'un ordre est le même (à la taille près)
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


def _empreinte(tr) -> str | None:
    """Empreinte d'une table ; None si ce n'en est pas une (le juge du score dira pourquoi)."""
    try:
        return score.empreinte_table(tr)
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return None


def _journees_differentes(sc: dict, sh: dict) -> int:
    """Nombre de journées où les gains des deux listes diffèrent de plus que ce que déplace un simple découpage."""
    tolerance = np.zeros(sh["_jours"].shape[0])
    if len(sh["_trades"]):
        r, taille = (sh["_trades"][c].to_numpy(np.float64) for c in ("r", "taille"))
        np.add.at(tolerance, np.searchsorted(sh["_jours"], sh["_trades"]["jour"].to_numpy(np.int64)), r ** 2 / taille)
    return int((np.abs(sc["_gains"] - sh["_gains"]) > tolerance + 1e-12).sum())


def _equivalentes(pertes: np.ndarray) -> float:
    """Nombre équivalent de journées de pertes (`pertes` : montants positifs par journée) ; 0 s'il n'y en a aucune."""
    carres = float((pertes ** 2).sum())
    return float(pertes.sum()) ** 2 / carres if carres > 0 else 0.0


def _pertes_par_jour(s: dict) -> np.ndarray:
    """Somme des trades perdants de chaque journée, en positif."""
    pertes, r = np.zeros(s["_jours"].shape[0]), s["_trades"]["r"].to_numpy(np.float64)
    np.add.at(pertes, np.searchsorted(s["_jours"], s["_trades"]["jour"].to_numpy(np.int64)), np.maximum(0.0, -r))
    return pertes


def _stop(tr: pd.DataFrame) -> float:
    """Perte, en part du capital, si tous les stops ouverts en même temps sont touchés (au pire moment)."""
    if not len(tr):
        return float("inf")                          # aucun ordre : aucun risque vu
    te, ts, pe, sl, taille = (tr[c].to_numpy(np.float64) for c in ("t_entree", "t_sortie", "prix_entree", "sl_initial", "fraction"))
    return interdits._somme_ouverte_max(te, ts, taille * np.abs(pe - sl) / pe)


def _ajoute(tr_candidat: pd.DataFrame, tr_champion: pd.DataFrame) -> pd.DataFrame:
    """Ce que le candidat a en plus : ses ordres que le champion n'a pas, et le surplus de taille de ceux qu'ils ont tous les deux."""
    a, b = (tr[[*ORDRE, "fraction"]].astype(np.float64).groupby(ORDRE)["fraction"].sum() for tr in (tr_candidat, tr_champion))
    surplus = a - b.reindex(a.index).fillna(0.0)
    return surplus[surplus > 1e-9 * a].reset_index()


def _pertes_rares(sc: dict, sh: dict, tr_candidat: pd.DataFrame, tr_champion: pd.DataFrame, gagnant: bool) -> tuple[dict, str | None]:
    """(mesures, raison de ne pas conclure ou None) : a-t-on vu assez de pertes pour connaître le risque ? `gagnant` : le
    candidat l'emporterait sans cette garde."""
    ecart, stop = sc["_gains"] - sh["_gains"], _stop(tr_candidat)
    neufs = _ajoute(tr_candidat, tr_champion)
    stop_neuf = _stop(neufs) if len(neufs) else None                               # None : des ordres retirés ou réduits, rien de neuf
    perdu, avance = np.maximum(0.0, -ecart), float(ecart.sum())
    vues = {"candidat": _equivalentes(_pertes_par_jour(sc)), "champion": _equivalentes(_pertes_par_jour(sh)), "ecart": _equivalentes(perdu),
            "minimum": JOURNEES_DE_PERTE_MIN, "avance_en_stops": avance / stop, "avance_min_en_stops": AVANCE_MIN_EN_STOPS,
            "stops_entiers_candidat": float((np.minimum(0.0, sc["_trades"]["r"].to_numpy(np.float64)) ** 2).sum()) / stop ** 2,
            "stops_entiers_ecart": float((perdu ** 2).sum()) / stop_neuf ** 2 if stop_neuf else None, "stops_entiers_min": STOPS_ENTIERS_MIN}
    for nom, qui in (("candidat", "le candidat"), ("champion", "le champion")):
        if vues[nom] < JOURNEES_DE_PERTE_MIN:
            return vues, (f"pertes trop rares : {qui} n'a que {vues[nom]:.1f} journée(s) de pertes équivalente(s) sur la période (minimum {JOURNEES_DE_PERTE_MIN}) ; "
                          f"son risque n'a pas été vu, il faut une période plus longue")
    if not gagnant and avance <= 0:                  # il ne gagne pas et n'est pas devant : ses pertes manquantes n'y changeraient rien
        return vues, None
    suite = f"et son avance ne vaut que {{:.1f}} stops (minimum {AVANCE_MIN_EN_STOPS}) ; il faut une période plus longue"
    if avance <= AVANCE_MIN_EN_STOPS * stop:
        if vues["ecart"] < JOURNEES_DE_PERTE_MIN:
            return vues, (f"pertes trop rares : le candidat ne perd face au champion que {vues['ecart']:.1f} journée(s) équivalente(s) (minimum {JOURNEES_DE_PERTE_MIN}), "
                          + suite.format(avance / stop))
        if vues["stops_entiers_candidat"] < STOPS_ENTIERS_MIN:
            return vues, (f"pertes trop rares : le candidat n'a montré que {vues['stops_entiers_candidat']:.1f} stop(s) entier(s) équivalent(s) (minimum {STOPS_ENTIERS_MIN}), "
                          + suite.format(avance / stop))
    if stop_neuf and vues["stops_entiers_ecart"] < STOPS_ENTIERS_MIN and avance <= AVANCE_MIN_EN_STOPS * stop_neuf:
        return vues, (f"pertes trop rares : ce que le candidat change n'a montré que {vues['stops_entiers_ecart']:.1f} stop(s) entier(s) équivalent(s) (minimum {STOPS_ENTIERS_MIN}), "
                      + suite.format(avance / stop_neuf))
    return vues, None


def _inscrire_non_compare(etape: int, tr: pd.DataFrame, sc: dict, tour: int | None = None) -> None:
    """Un candidat jugé mais pas comparé reste un essai (§6 : tous les essais sont comptés)."""
    if isinstance(tr, pd.DataFrame):                 # sinon ce n'est pas une liste d'ordres : rien à compter
        essais.noter(etape, "outils/comparer.py (candidat non comparé)", 1, sharpes=sc.get("sharpe_jour"), jours=sc.get("n_jours"),
                     empreinte=_empreinte(tr), genre="score", tour=tour)


def comparer(tr_candidat: pd.DataFrame, tr_champion: pd.DataFrame, periode, etape: int,
             tr_reference: pd.DataFrame | None = None, score_officiel: float | None = None,
             regard_controle: tuple | None = None, tour: int | None = None, indice: str | None = None,
             indice_champion: str | None = None, indice_reference: str | None = None) -> dict:
    """Renvoie la décision ('candidat', 'champion' ou 'indeterminee') et toutes les mesures.

    periode : celle du juge du score (début, fin) ; etape : étape du projet (1 à 11), pour le compteur des essais ;
    tr_reference : liste d'ordres du dernier champion couronné par une vraie hausse du score (à donner dès que le
    champion en place a gagné au départage) ; score_officiel : le score officiel gardé par la machine à boucles, s'il
    est plus bas que celui de la référence. Sans l'un ni l'autre, le score officiel est celui du champion.
    regard_controle : (étape, motif) si la période touche la zone de contrôle ; tour : le tour de boucle ouvert, quand
    la machine à boucles appelle le juge.
    indice, indice_champion, indice_reference : l'indice de chaque liste (nom du courtier ou symbole du laboratoire) ; elle est
    notée avec le levier du compte sur cet indice. Sans indice : 20, et le rapport le dit (`indice: null`)."""
    res: dict = {"juge": "outils/comparer.py", "etape": etape,
                 "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "candidat": None, "champion": None, "reculs": [], "par_departage": False,
                 "score_officiel_avant": None, "score_officiel": None, "indice": None, "levier_max": None}
    levier: dict = {}

    def rendre(decision: str, raison: str, rejets=None) -> dict:
        res.update({"decision": decision, "raison": raison, **({} if rejets is None else {"raisons_rejet": rejets})})
        return res

    try:
        etape, tour_ouvert = essais.etape_du_tour(etape, tour, _empreinte(tr_candidat), _empreinte(tr_champion))
        res["etape"] = etape
        essais.exiger_rien_perdu()                   # journal illisible ou raccourci : une panne, jamais un verdict
        annonce = None if score_officiel is None else float(score_officiel)
        if annonce is not None and not np.isfinite(annonce):
            raise ValueError("score officiel non fini")
        for suffixe, x in (("", indice), ("_champion", indice_champion), *([] if tr_reference is None else [("_reference", indice_reference)])):
            compte = score.compte_de(x)
            res.update({k + suffixe: v for k, v in compte.items()})
            levier[suffixe] = compte["levier_max"]
    except (OSError, TypeError, ValueError) as e:
        res["panne"] = True                          # rien n'a été comparé : ni gagnant, ni perdant
        return rendre("indeterminee", f"aucune comparaison possible : {e}", [str(e)])
    sc = score.calculer(tr_candidat, periode, detail=True, levier_max=levier[""], regard_controle=regard_controle)
    sh = score.calculer(tr_champion, periode, detail=True, levier_max=levier["_champion"], regard_controle=regard_controle)
    res.update({"candidat": _resume(sc), "champion": _resume(sh)})
    if sh.get("verdict") != "OK":
        _inscrire_non_compare(etape, tr_candidat, sc, tour)
        return rendre("indeterminee", "champion refusé par le juge du score : aucune comparaison possible", sh.get("raisons", []))
    if scelle.zone_de_jour(int(sh["_jours"][-1])) == "scelle":
        _inscrire_non_compare(etape, tr_candidat, sc, tour)
        return rendre("indeterminee", "les données scellées ne servent jamais à choisir entre deux versions")
    officiels = [sh["score"]] if tr_reference is None and annonce is None else [] if annonce is None else [annonce]
    if tr_reference is not None:
        sr = score.calculer(tr_reference, periode, levier_max=levier["_reference"], regard_controle=regard_controle)
        if sr.get("verdict") != "OK":
            _inscrire_non_compare(etape, tr_candidat, sc, tour)
            return rendre("indeterminee", "champion de référence refusé par le juge du score : score officiel inconnu", sr.get("raisons", []))
        officiels.append(sr["score"])
    officiel, barre = min(officiels), max(officiels)      # on annonce le plus bas, on exige le plus haut
    res.update({"score_officiel_avant": officiel, "score_officiel": officiel})
    if sc.get("verdict") != "OK":
        _inscrire_non_compare(etape, tr_candidat, sc, tour)
        return rendre("champion", "candidat refusé par le juge du score", sc.get("raisons", []))
    if not np.array_equal(sc["_jours"], sh["_jours"]):
        _inscrire_non_compare(etape, tr_candidat, sc, tour)
        return rendre("indeterminee", "les deux tables ne couvrent pas les mêmes journées")
    n_diff = _journees_differentes(sc, sh)
    res["n_jours_differents"] = n_diff
    if n_diff < JOURS_DIFFERENTS_MIN:
        if sc["empreinte_table"] != sh["empreinte_table"]:
            _inscrire_non_compare(etape, tr_candidat, sc, tour)
        return rendre("champion", f"trop peu de journées différentes ({n_diff}, minimum {JOURS_DIFFERENTS_MIN}) : "
                                  f"rien ne peut être conclu")
    place = essais.enregistrer_comparaison(etape, sc["empreinte_table"], sh["empreinte_table"], sharpe=sc.get("sharpe_jour"),
                                           jours=sc.get("n_jours"), tour=tour)
    # deux tests par comparaison (score, puis départage) : chacun reçoit la moitié du risque d'erreur
    commun = dict(rang=place["rang"], variantes=place["variantes"], niveau=NIVEAU_PAR_TEST)
    cmp_ = stats.comparaison_appariee(sc["_croissances"], sh["_croissances"], **commun)
    cmp_g = stats.comparaison_appariee(sc["_gagnants_jour"], sh["_gagnants_jour"], **commun)
    for cle, signe in SUIVIS:
        a, b = sc.get(cle), sh.get(cle)
        if a is None or b is None or not (np.isfinite(a) and np.isfinite(b)):
            continue
        if signe * (a - b) < -1e-12:
            res["reculs"].append({"mesure": cle, "champion": float(b), "candidat": float(a)})
    hausse = bool(cmp_["au_dela_du_bruit"] and sc["score"] > max(sh["score"], barre))
    score_indetermine = bool(not cmp_["au_dela_du_bruit"] and cmp_["ecart_moyen"] >= 0)
    if hausse:
        rendre("candidat", "score au-delà du bruit")
        res["score_officiel"] = sc["score"] if officiel >= sh["score"] else officiel + sc["score"] - sh["score"]
    elif score_indetermine and cmp_g["au_dela_du_bruit"] and sc["score"] >= barre:
        rendre("candidat", "écart de score dans le bruit, mais plus de trades gagnants par jour, au-delà du bruit (§3) ; "
                           "le score officiel ne change pas")
        res["par_departage"] = True
    else:
        rendre("champion", "pas d'amélioration au-delà du bruit")
    res["journees_de_perte"], rares = _pertes_rares(sc, sh, tr_candidat, tr_champion, res["decision"] == "candidat")
    if rares:                                        # la comparaison compte (rang, essai), mais elle ne tranche rien
        rendre("indeterminee", rares)
        res.update({"par_departage": False, "score_officiel": officiel})
    essais.inscrire_decision(etape, sc["empreinte_table"], sh["empreinte_table"], res["decision"], res["par_departage"], tour=tour_ouvert)
    res.update({
        "comparaison": {"ecart_croissance_pb": cmp_["ecart_moyen"] * score.PB, "borne_basse_pb": cmp_["borne_basse"] * score.PB,
                        "p_valeur": cmp_["p_valeur"], "p_ajustee": cmp_["p_ajustee"], "seuil": cmp_["seuil"],
                        "rang_dans_l_etape": cmp_["rang"], "variantes_du_candidat": cmp_["variantes"],
                        "au_dela_du_bruit": cmp_["au_dela_du_bruit"], "n_tirages": cmp_["n_tirages"],
                        "hors_de_portee": cmp_["hors_de_portee"], "methode": cmp_["methode"],
                        "comparaison_deja_vue": place["deja_vue"]},
        "departage": {"surplus_gagnants_par_jour": cmp_g["ecart_moyen"], "p_valeur": cmp_g["p_valeur"],
                      "p_ajustee": cmp_g["p_ajustee"], "seuil": cmp_g["seuil"], "au_dela_du_bruit": cmp_g["au_dela_du_bruit"],
                      "score_indetermine": score_indetermine, "score_de_reference": barre},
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
    p.add_argument("--reference", default=None, help="liste d'ordres du champion de référence, si le champion a gagné au départage")
    p.add_argument("--score-officiel", type=float, default=None, help="score officiel du champion, s'il est plus bas que celui de la référence")
    p.add_argument("--indice", default=None, help="indice du candidat (NAS100, USTEC, HK50...) : il est noté avec le levier de cet indice")
    p.add_argument("--indice-champion", default=None, help="indice de la liste du champion")
    p.add_argument("--indice-reference", default=None, help="indice de la liste de référence")
    p.add_argument("--regard-controle", default=None, help="motif du regard si la période touche la zone de contrôle")
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    periode = score.lire_periode(a.periode[0], a.periode[1], a.periodes)
    res = comparer(score.lire_table(a.candidat), score.lire_table(a.champion), periode, a.etape,
                   tr_reference=score.lire_table(a.reference) if a.reference else None, score_officiel=a.score_officiel,
                   regard_controle=(a.etape, a.regard_controle) if a.regard_controle else None,
                   indice=a.indice, indice_champion=a.indice_champion, indice_reference=a.indice_reference)
    res["entrees"] = {"candidat": a.candidat, "champion": a.champion, "periode": periode,
                      "sha256_candidat": empreinte_fichier(a.candidat), "sha256_champion": empreinte_fichier(a.champion)}
    res["empreinte_juges"] = empreintes.empreinte_globale()
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("decision", "raison", "par_departage", "score_officiel") if k in res}, ensure_ascii=False))
    return 4 if res.get("panne") else 0


if __name__ == "__main__":
    sys.exit(main())
