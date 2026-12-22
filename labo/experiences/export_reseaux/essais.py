"""Refait tous les essais de la mission « reseaux » et ecrit rapports/etape4/preparation/export_reseaux.json.

Usage : python3 -m labo.experiences.export_reseaux.essais [--questions 0,1,2,3,4,5,6] [--travail DOSSIER] [--sortie FICHIER] [--env DOSSIER] [--reunir FICHIER]
La question 0 essaie la commande elle-meme : reprise apres un blocage de MT5, historique trop court, versions figees.
Une question non demandee garde sa derniere reponse dans le fichier (c'est dit a la fin).
--env : environnement de la bibliotheque d'entrainement (installer.sh) ; sinon la variable RESEAUX_ENV, sinon /tmp/scalpia_reseaux_env. S'il
manque, la partie facultative de la question 6 est sautee et c'est dit.
--reunir : les questions non demandees et absentes du fichier de sortie sont reprises d'un autre fichier de resultats (passage coupe en deux).
La variable VERROU_LOURD (chemin d'un fichier) fait passer chaque mesure d'entrainement derriere ce verrou (machine partagee).

Un passage arrete par le delai de MT5 est refait une seule fois ; c'est affiche et ecrit (« reprises »).
Le verdict juge une liste ecrite d'egalites (mesures_attendues) ; une mesure absente compte comme un echec ; chaque contre-epreuve (une
operation changee expres) doit etre vue ; enfin chaque mesure est abimee puis effacee pour verifier que le verdict le voit.
Codes : 0 tout a tourne et tout tient ; 1 une egalite attendue ne tient pas ; 2 un essai n'a pas tourne ; 3 pas de MetaTrader 5 ;
4 toutes les egalites attendues tiennent, mais ONNX n'a pas pu etre mesure dans MT5 (moteur absent de cette installation).
"""
from __future__ import annotations

import os

for _v in ("NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numba  # noqa: E402
import numpy as np  # noqa: E402

from ..export_modele import mt5  # noqa: E402
from . import controles, passage, q1_couches, q2_normalisation, q3_sequences, q4_ensembles, q5_onnx, q6_entrainement  # noqa: E402
from .boucles import ACTIVATIONS  # noqa: E402

SORTIE = mt5.RACINE / "rapports" / "etape4" / "preparation" / "export_reseaux.json"
TITRES = {"0": "question 0 : la commande elle-meme", "1": "question 1 : reseaux a couches", "2": "question 2 : normalisation", "3": "question 3 : sequences", "4": "question 4 : ensembles",
          "5": "question 5 : ONNX", "6": "question 6 : entrainement"}


FINIS_DISTINCTS, PART_FINIE = 1000, 0.9     # un score presque constant, infini ou NaN ne prouverait rien


def mesures_attendues(questions=tuple(TITRES)) -> list:
    """Toutes les egalites sur lesquelles s'appuie le rapport : [(question, chemin dans la reponse)]."""
    r = []
    if "0" in questions:
        r += [("0", ("reprise_apres_blocage", k)) for k in ("sortie", "passages", "pannes_simulees", "groupe_d_entrainement")] + [("0", ("historique_court",))]
    if "1" in questions:
        r += [("1", ("repartition", str(n))) for n in q1_couches.REPARTITIONS]
        r += [("1", ("tailles", f"{c}x{l}", a, k)) for c in q1_couches.PROFONDEURS for l in q1_couches.LARGEURS for a in ACTIVATIONS
              for k in ("score", q1_couches.VIOLENTES, q1_couches.FORTES)]
        r += [("1", ("ecritures", f"{c}x{l}", e, ACTIVATIONS[0], "score")) for c, l in q1_couches.ECRITURES
              for e in ("entree_par_entree", "neurone_par_neurone", "entree_par_entree_avx2")]
    if "2" in questions:
        r += [("2", ("essais", e, k)) for e in ["moyenne_ecart_type_borne_8"] + [f"mediane_quartiles_borne_{b:g}" for b in q2_normalisation.BORNES]
              for k in ("entrees", "temoins")]
        r += [("2", ("colonnes_constantes", k)) for m in q2_normalisation.METHODES for k in (m, f"{m}, dans l'essai")]
        r += [("2", ("colonnes_constantes", k)) for k in ("petite_variation_gardee", "demesurees_refusees", "echelles_refusees_a_l_export")]
    if "3" in questions:
        r += [("3", ("familles", f, q3_sequences.nom_cas(c), "score", "score")) for f, (_, cas) in q3_sequences.CAS.items() for c in cas]
        r += [("3", ("depart_libre", f)) for f in q3_sequences.CAS]
    if "4" in questions:
        r += [("4", ("essais", s)) for s in q4_ensembles.SORTIES]
    if "5" in questions:
        r += [("5", (k, m)) for k in ("octets_recus", "comparaison_simulee") for m in q5_onnx.MODELES]
    if "6" in questions:
        r += [("6", ("chaine_complete", m, "mql5_contre_labo")) for m in q6_entrainement.CHAINE_TOUJOURS]
    return r


def contre_epreuves(questions=tuple(TITRES)) -> list:
    r = []
    if "0" in questions:
        r += [("0", ("contre_epreuve", k)) for k in controles.CONTRE]
    if "1" in questions:
        r += [("1", ("contre_epreuve", k)) for k in q1_couches.CONTRE]
    if "2" in questions:
        r += [("2", ("contre_epreuve", k)) for k in (*q2_normalisation.CONTRE, q2_normalisation.ANCIENNE_REGLE)]
    if "3" in questions:
        r += [("3", ("contre_epreuve", k)) for k in q3_sequences.CONTRE]
    if "4" in questions:
        r += [("4", ("contre_epreuve", f"modeles additionnes a l'envers, {k}")) for k in ("moyenne", "moyenne_ponderee", "moyenne_probabilites")]
    if "5" in questions:
        r += [("5", ("contre_epreuve", k)) for k in q5_onnx.MODELES]
    return r


def chiffres_attendus(questions) -> list:
    """Chiffres du rapport qui ne sont pas des egalites mais qui ne doivent pas manquer."""
    r = []
    if "1" in questions:
        r += [("1", ("scores_sans_normalisation", k, "non_finis")) for k in (q1_couches.VIOLENTES, q1_couches.FORTES)]
    if "5" in questions:
        r += [("5", ("modeles", m, "python_onnx_contre_labo", "part_sous_leur_propre_valeur")) for m in q5_onnx.MODELES]
    return r


def _exige_des_scores(q, chemin) -> bool:
    """Les egalites de scores de modeles doivent porter sur des scores finis et varies ; les entrees violentes sont la seule exception, dite."""
    return chemin[-1] in ("score", q1_couches.FORTES) or (q, chemin[0]) == ("6", "chaine_complete")


def _trouver(x, chemin):
    for k in chemin:
        x = x.get(k) if isinstance(x, dict) else None
    return x


def facultatives(r: dict, questions) -> list:
    """Egalites de la chaine complete avec la bibliotheque facultative : jugees seulement si elle est installee."""
    s = []
    if "0" in questions and (r.get("0") or {}).get("bibliotheque_presente"):
        s += [("0", ("versions_figees",))]
    if "6" in questions and (r.get("6") or {}).get("bibliotheque_presente"):
        s += [("6", ("chaine_complete", m, "mql5_contre_labo")) for m in q6_entrainement.CHAINE_BIBLIOTHEQUE]
        s += [("6", ("nombre_de_paquets", m)) for m in q6_entrainement.JAX] + [("6", ("refait", q6_entrainement.REFAIT))]
    return s


def non_tenues(r: dict, questions=tuple(TITRES)) -> list:
    rate = []
    for q, chemin in mesures_attendues(questions) + facultatives(r, questions):
        c, nom = _trouver(r.get(q), chemin), f"{q} " + " / ".join(map(str, chemin))
        if not isinstance(c, dict) or c.get("identique") is None or not c.get("valeurs"):
            rate.append("ABSENTE : " + nom)
        elif c["identique"] is not True or c.get("differentes") != 0:
            rate.append("DIFFERENTE : " + nom)
        elif _exige_des_scores(q, chemin) and (c.get("scores_finis_distincts", 0) < FINIS_DISTINCTS
                                               or c.get("scores_non_finis", c["valeurs"]) > (1 - PART_FINIE) * c["valeurs"]):
            rate.append("SCORE CONSTANT OU NON FINI : " + nom)
    for q, chemin in chiffres_attendus(questions):
        if not isinstance(_trouver(r.get(q), chemin), (int, float)):
            rate.append(f"CHIFFRE ABSENT : {q} " + " / ".join(chemin))
    for q, chemin in contre_epreuves(questions):
        c = _trouver(r.get(q), chemin)
        if not isinstance(c, dict) or not c.get("differentes"):
            rate.append(f"CONTRE-EPREUVE NON VUE : {q} {chemin[-1]}")
    return rate


def controle_du_juge(r: dict, questions) -> dict:
    """Abime puis efface, une par une, chaque mesure et chaque contre-epreuve : le verdict doit changer a chaque fois."""
    egales, contre = mesures_attendues(questions) + facultatives(r, questions), contre_epreuves(questions)
    base, vues, non_vues = len(non_tenues(r, questions)), 0, []
    for q, chemin in egales + contre:
        c = _trouver(r.get(q), chemin)
        if not isinstance(c, dict):
            continue                                                 # deja signalee absente
        garde = dict(c)
        deja = not garde.get("identique") if (q, chemin) in egales else not garde.get("differentes")
        c.update({"identique": False, "differentes": 1} if (q, chemin) in egales else {"identique": True, "differentes": 0})
        abimee = len(non_tenues(r, questions)) > base
        c.clear()
        effacee = len(non_tenues(r, questions)) > base
        c.update(garde)
        if (q, chemin) in egales and _exige_des_scores(q, chemin):   # tous les scores infinis, puis tous pareils
            for faux in ({"scores_non_finis": c["valeurs"]}, {"scores_finis_distincts": 1}):
                c.update(faux)
                abimee = abimee and len(non_tenues(r, questions)) > base
                c.update(garde)
        if (abimee and effacee) or deja:
            vues += 1
        else:
            non_vues.append(f"{q} {chemin}")
    for q, chemin in chiffres_attendus(questions):
        c = _trouver(r.get(q), chemin[:-1])
        if isinstance(c, dict) and chemin[-1] in c:
            garde = c.pop(chemin[-1])
            effacee = len(non_tenues(r, questions)) > base
            c[chemin[-1]] = garde
            vues += effacee
            non_vues += [] if effacee else [f"{q} {chemin}"]
    return {"egalites_jugees": len(egales), "contre_epreuves": len(contre),
            "chiffres": len(chiffres_attendus(questions)), "vues": vues, "non_vues": non_vues}


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--questions", default=",".join(TITRES))
    a.add_argument("--travail", help="dossier de travail (par defaut : un dossier neuf, efface a la fin)")
    a.add_argument("--sortie", default=str(SORTIE))
    a.add_argument("--env", default=os.environ.get("RESEAUX_ENV", "/tmp/scalpia_reseaux_env"))
    a.add_argument("--reunir")
    o = a.parse_args()
    if o.travail:
        Path(o.travail).mkdir(parents=True, exist_ok=True)
        return refaire(o, Path(o.travail), Path(o.sortie))
    with tempfile.TemporaryDirectory(prefix="export_reseaux_") as t:
        return refaire(o, Path(t), Path(o.sortie))


def refaire(o, travail: Path, sortie: Path) -> int:
    demandees = o.questions.split(",")
    if any(q not in TITRES for q in demandees):
        print(f"question inconnue : {o.questions}")
        return 2
    if not mt5.installe():
        print(f"VERDICT : RIEN N'EST PROUVE. MetaTrader 5 n'est pas installe dans {mt5.TERMINAL} ; toutes les questions sont sautees.")
        return 3
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    rap = json.loads(sortie.read_text(encoding="utf-8")) if sortie.exists() else {}
    rap["commande"] = "python3 -m labo.experiences.export_reseaux.essais"
    rap["versions"] = {"python": platform.python_version(), "numpy": np.__version__, "numba": numba.__version__}
    rep = rap.setdefault("questions", {})
    if o.reunir:
        autre = json.loads(Path(o.reunir).read_text(encoding="utf-8")).get("questions", {})
        rep |= {q: autre[q] for q in TITRES if q in autre and q not in rep and not autre[q].get("en_cours")}
    jugees = [q for q in TITRES if q in demandees or q in rep]
    pannes = []

    def ecrire():
        sortie.parent.mkdir(parents=True, exist_ok=True)
        sortie.write_text(json.dumps(rap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    fonctions = {"0": lambda t, noter: controles.lancer(t, noter, Path(o.env)), "1": q1_couches.lancer, "2": q2_normalisation.lancer, "3": q3_sequences.lancer, "4": q4_ensembles.lancer, "5": q5_onnx.lancer,
                 "6": lambda t, noter: q6_entrainement.lancer(t, noter, Path(o.env))}
    for q in demandees:
        print(f"{TITRES[q]}...", flush=True)
        t0 = time.time()

        def noter(r, q=q):
            rep[q] = r | {"en_cours": True}
            ecrire()
        passage.REPRISES.clear()
        rep.pop(q, None)                                             # une ancienne reponse ne cache jamais un essai rate
        try:
            r = fonctions[q](travail, noter)
            r.pop("en_cours", None)
            rep[q] = r | {"date": time.strftime("%Y-%m-%d %H:%M"), "duree_s": round(time.time() - t0), "reprises": list(passage.REPRISES),
                          "charge_machine": [round(v, 1) for v in os.getloadavg()]}
        except Exception as e:  # noqa: BLE001  (une question en panne ne doit pas empecher les autres ; elle est comptee et dite)
            pannes.append(q)
            print(f"  ESSAI NON TERMINE : {str(e)[:1500]}", flush=True)
            if not isinstance(e, mt5.Echec):
                traceback.print_exc()
        ecrire()
        print(f"  fini en {time.time() - t0:.0f} s", flush=True)
    controle = controle_du_juge(rep, jugees)
    rate = non_tenues(rep, jugees) + [f"juge aveugle : {x}" for x in controle["non_vues"]]
    onnx_mesure = bool(_trouver(rep.get("5"), ("moteur_present_dans_mt5",)))
    for q in TITRES:
        if q not in jugees:
            print(f"NON JUGE : {TITRES[q]} (jamais mesure dans ce fichier)")
        elif q not in demandees:
            print(f"ATTENTION : {TITRES[q]} : reponse gardee du {rep[q].get('date')} ; pas refaite ici")
    for x in (rep.get("6") or {}).get("sautes", []):
        print(f"SAUTE (question 6) : {x}")
    for q in jugees:
        if (rep.get(q) or {}).get("reprises"):
            print(f"ATTENTION : {TITRES[q]} : refait une fois apres un blocage ou un arret : {' ; '.join(rep[q]['reprises'])}")
    if "5" in jugees and not onnx_mesure:
        print("SAUTE (question 5) : comparaison d'ONNX dans MT5 : le moteur ONNX manque dans cette installation "
              f"({_trouver(rep.get('5'), ('sonde', 'message'))})")
    print(f"Juge : {controle['egalites_jugees']} egalites et {controle['contre_epreuves']} contre-epreuves, {controle['chiffres']} chiffres ; abimes puis effaces un par un : "
          f"{controle['vues']} vues")
    if rate:
        code, verdict = 1, "NON TENU : " + " ; ".join(rate)
    elif pannes:
        code, verdict = 2, "ESSAIS NON TERMINES : " + ", ".join(TITRES[q] for q in pannes)
    elif "5" in jugees and not onnx_mesure:
        code, verdict = 4, "EGALITES TOUTES TENUES pour les boucles portables ; ONNX NON MESURE dans MT5 (rien n'est prouve pour cette voie)"
    else:
        code, verdict = 0, "EGALITES TOUTES TENUES"
    if len(jugees) < len(TITRES):
        verdict += f" (questions jugees : {', '.join(jugees)} seulement)"
    rap |= {"questions_jugees": jugees, "controle_du_juge": controle, "non_tenues": rate, "verdict": verdict, "code": code}
    ecrire()
    print(f"VERDICT (code {code}) : {verdict}\nResultats : {sortie}")
    return code


if __name__ == "__main__":
    sys.exit(main())
