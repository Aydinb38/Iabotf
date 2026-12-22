"""Refait tous les essais de la mission « export » et ecrit rapports/etape9/preparation/export_modele.json.

Usage : python3 -m labo.experiences.export_modele.essais [--questions 2,3,4,5,6] [--tailles ...] [--travail DOSSIER] [--sortie FICHIER]
Une question non demandee garde sa derniere reponse dans le fichier. Sans MetaTrader 5, rien de ce qui a besoin de lui n'est lance :
le programme verifie seulement l'exportateur et les fonctions portables en Python, dit ce qu'il saute et rend le code 3.
Le verdict final juge une liste ecrite d'egalites (mesures_attendues), fonctions sures et options de compilation comprises ; une mesure
absente compte comme non tenue ; avant de conclure, chaque mesure est abimee puis effacee pour verifier que le verdict le voit.
Code 0 : tout a tourne et les egalites attendues tiennent ; 1 : une egalite attendue ne tient pas ; 2 : un essai n'a pas tourne.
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
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import lightgbm  # noqa: E402
import numba  # noqa: E402
import numpy as np  # noqa: E402
import pandas  # noqa: E402
import sklearn  # noqa: E402

from . import exporter, modeles, mt5, q2_predictions, q3_fonctions, q3_options, q4_chaines, q5_taille, q6_autres  # noqa: E402
from .fonctions_portables import exp_tableau, log_tableau  # noqa: E402

SORTIE = mt5.RACINE / "rapports" / "etape9" / "preparation" / "export_modele.json"
TITRES = {"2": "questions 1 et 2 : predictions", "3": "question 3 : fonctions", "4": "question 4 : calculs en chaine",
          "5": "question 5 : tailles et vitesse", "6": "question 6 : autres modeles"}


def mesures_attendues(questions=tuple(TITRES)) -> list:
    """La liste ecrite de toutes les egalites sur lesquelles s'appuient les regles du rapport : [(question, chemin dans la reponse)]."""
    r = []
    if "2" in questions:
        for m, (reglages, _, _) in modeles.MODELES.items():
            fin = "probabilite_portable_python_contre_mql5" if reglages["objective"] == "binary" else "prevision"
            r += [("2", ("modeles", m, k)) for k in ("score_brut_tableaux", "score_brut_si_sinon", fin)]
        r.append(("2", ("modeles", "regression", "ordre_des_arbres", "meme_ordre")))
    if "3" in questions:
        r += [("3", ("operations", k, m)) for k, manieres in q3_fonctions.SURES.items() for m in manieres]
        for o in q3_options.OPTIONS:
            r += [("3", ("options_de_compilation", o, "operations_contre_la_compilation_normale", k)) for k in q3_options.OPERATIONS]
            r += [("3", ("options_de_compilation", o, "chaines_contre_numba", k)) for k in q4_chaines.CALCULS]
    if "4" in questions:
        for s, fenetres in [(k, q4_chaines.FENETRES) for k in q4_chaines.series()] + [("difficile", q4_chaines.FENETRES_DURES)]:
            r += [("4", ("series", s, f"fenetre_{w}", "meme_suite_d_operations", k)) for w in fenetres for k in q4_chaines.CALCULS]
    if "5" in questions:
        r += [("5", ("essais", ("tableaux", a, f), "score")) for a in q5_taille.ARBRES for f in q5_taille.FEUILLES]
    if "6" in questions:
        for m in ("regression_logistique", "reseau_redresseur", "reseau_tanh_portable"):
            r += [("6", ("modeles", m, k)) for k in ("score_boucle_numba", "probabilite_portable", "score_boucle_numba_entrees_limites",
                                                       "probabilite_portable_entrees_limites")]
    return sorted(r, key=str)


def _trouver(x, chemin):
    """Suit le chemin dans la reponse ; None si la mesure manque. Dans une liste d'essais, l'etape est (forme, arbres, feuilles)."""
    for k in chemin:
        if isinstance(x, list):
            x = next((e for e in x if (e.get("forme"), e.get("arbres"), e.get("feuilles_par_arbre")) == k), None)
        else:
            x = x.get(k) if isinstance(x, dict) else None
        if x is None:
            return None
    return x


def attendus(r: dict, questions=tuple(TITRES)) -> list:
    """Les egalites qui DOIVENT tenir et qui ne tiennent pas. Une mesure attendue mais absente compte comme non tenue."""
    rate = []
    for q, chemin in mesures_attendues(questions):
        c, nom = _trouver(r.get(q), chemin), f"{q} " + " / ".join(map(str, chemin))
        if not isinstance(c, dict) or c.get("identique") is None or not c.get("valeurs"):
            rate.append("ABSENTE : " + nom)
        elif c["identique"] is not True or c.get("differentes") != 0:
            rate.append(nom)
    if "2" in questions:
        for m, regles in q2_predictions.REGLES_CHANGEES.items():
            for regle in regles:
                if not (_trouver(r.get("2"), ("contre_epreuve_une_regle_changee", m, regle[0], "vecteurs_differents")) or 0) > 0:
                    rate.append(f"2 contre-epreuve absente ou non vue : {m} : {regle[0]}")
        refus = (r.get("2") or {}).get("refus") or {}
        rate += [f"2 modele a refuser accepte ou non essaye : {k}" for k in q2_predictions.REFUS if not refus.get(k)]
    if "3" in questions:
        cas = (r.get("3") or {}).get("cas_speciaux") or {}
        rate += [f"3 cas special : {k}" for k, arret in q3_fonctions.ARRETS.items() if (cas.get(k) or {}).get("programme_arrete") is not arret]
    if "4" in questions:
        for s in q4_chaines.series():
            for w in q4_chaines.FENETRES:
                for k in ("moyenne", "expo_fenetre"):          # la regle dit : independants du jour ou le calcul commence
                    d = _trouver(r.get("4"), ("series", s, f"fenetre_{w}", "depart_plus_tard", k))
                    if not d or d["differentes"] != 0:
                        rate.append(f"4 depart plus tard : {s} {w} {k}")
    if "5" in questions:                                       # si/sinon : juge seulement ce qui s'est compile
        rate += [f"5 si_sinon {e['arbres']}x{e['feuilles_par_arbre']}" for e in (r.get("5") or {}).get("essais", [])
                 if e["forme"] == "si_sinon" and "score" in e and not e["score"]["identique"]]
    return rate


def controle_du_juge(r: dict, questions=tuple(TITRES)) -> dict:
    """Abime puis efface, une par une, chaque mesure attendue : le verdict doit changer a chaque fois. Donne aussi les egalites
    mesurees que le verdict ne regarde pas."""
    liste, vues_abimees, vues_effacees, non_vues = mesures_attendues(questions), 0, 0, []
    base = attendus(r, questions)
    for q, chemin in liste:
        c = _trouver(r.get(q), chemin)
        if not isinstance(c, dict):
            continue                                           # deja signalee absente
        garde = dict(c)
        c.update({"identique": False, "differentes": 1})
        abimee = len(attendus(r, questions)) > len(base) or not garde.get("identique")
        c.clear()
        effacee = len(attendus(r, questions)) > len(base) or not garde.get("identique")
        c.update(garde)
        vues_abimees, vues_effacees = vues_abimees + abimee, vues_effacees + effacee
        if not (abimee and effacee):
            non_vues.append(f"{q} {chemin}")
    juges = {id(_trouver(r.get(q), chemin)) for q, chemin in liste}
    hors = []

    def parcourir(x, ou):
        if isinstance(x, dict):
            if x.get("identique") is True and id(x) not in juges:
                hors.append(ou)
            for k, v in x.items():
                parcourir(v, f"{ou} / {k}")
        elif isinstance(x, list):
            for v in x:
                parcourir(v, f"{ou} / {v.get('forme')} {v.get('arbres')}x{v.get('feuilles_par_arbre')}" if isinstance(v, dict) else ou)
    for q in questions:
        parcourir(r.get(q), q)
    return {"mesures_jugees": len(liste), "abimees_et_vues": vues_abimees, "effacees_et_vues": vues_effacees, "non_vues": non_vues,
            "egalites_mesurees_mais_non_jugees": hors}


def sans_mt5(travail: Path) -> int:
    print(f"MetaTrader 5 n'est pas installe dans {mt5.TERMINAL}.")
    for q, t in TITRES.items():
        print(f"  SAUTE : {t} (la comparaison demande le vrai MT5)")
    for nom, (reglages, arbres, cat) in modeles.MODELES.items():
        modeles.entrainer(travail / f"modele_{nom}.txt", reglages, min(arbres, 20), cat, grandes=nom in modeles.AVEC_GRANDES)
        m = exporter.lire(travail / f"modele_{nom}.txt")
        print(f"  exportateur, modele {nom} : " + ", ".join(f"{f} {len(exporter.ecrire(m, f))} octets" for f in exporter.FORMES))
    for k, v in q2_predictions.refus(travail).items():
        print(f"  refus, {k} : {v or 'ACCEPTE A TORT'}")
    print("Seule l'ecriture du code MQL5 a ete essayee ; aucune egalite n'est verifiee, aucun rapport n'est ecrit.")
    return 3


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--questions", default=",".join(TITRES))
    a.add_argument("--tailles", help="question 5 : ne refaire que ces tailles, par exemple tableaux:5000x127,si_sinon:500x127")
    a.add_argument("--travail", help="dossier de travail (par defaut : un dossier neuf, efface a la fin)")
    a.add_argument("--sortie", default=str(SORTIE))
    o = a.parse_args()
    if o.travail:
        Path(o.travail).mkdir(parents=True, exist_ok=True)
        return refaire(o, Path(o.travail), Path(o.sortie))
    with tempfile.TemporaryDirectory(prefix="export_modele_") as t:
        return refaire(o, Path(t), Path(o.sortie))


def refaire(o, travail: Path, sortie: Path) -> int:
    demandees = o.questions.split(",")
    if not mt5.installe():
        return sans_mt5(travail)
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    rap = json.loads(sortie.read_text(encoding="utf-8")) if sortie.exists() else {}
    rap["commande"] = "python3 -m labo.experiences.export_modele.essais"
    rap["versions"] = {"python": platform.python_version(), "numpy": np.__version__, "numba": numba.__version__,
                       "pandas": pandas.__version__, "lightgbm": lightgbm.__version__, "scikit-learn": sklearn.__version__}
    d = q3_fonctions.entrees()
    with np.errstate(all="ignore"):
        rap["fonctions_portables_contre_numpy"] = {"exp": mt5.comparer(np.exp(d["e"]), exp_tableau(d["e"])),
                                                   "log": mt5.comparer(np.log(d["p"]), log_tableau(d["p"]))}
    rep = rap.setdefault("questions", {})
    code = 0
    jugees = [q for q in TITRES if q in demandees or q in rep]        # demandees, ou deja dans le fichier

    def noter():
        rap["questions_jugees"] = jugees
        rap["egalites_attendues_non_tenues"] = attendus(rep, jugees)
        sortie.parent.mkdir(parents=True, exist_ok=True)
        sortie.write_text(json.dumps(rap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def question3():
        r = q3_fonctions.lancer(travail)
        r["options_de_compilation"] = q3_options.lancer(travail)
        return r

    def noter5(r):
        rep["5"] = r
        noter()
    seulement = {(t.split(":")[0], *map(int, t.split(":")[1].split("x"))) for t in o.tailles.split(",")} if o.tailles else None
    fonctions = {"2": lambda: q2_predictions.lancer(travail), "3": question3, "4": lambda: q4_chaines.lancer(travail),
                 "5": lambda: q5_taille.lancer(travail, noter5, rep.get("5"), seulement), "6": lambda: q6_autres.lancer(travail)}
    for q in demandees:
        print(f"{TITRES[q]}...", flush=True)
        t0 = time.time()
        try:
            r = fonctions[q]()
            r["date"], r["duree_s"] = time.strftime("%Y-%m-%d %H:%M"), round(time.time() - t0)
            rep[q] = r
        except mt5.Echec as e:
            print(f"  ESSAI NON TERMINE : {e}", flush=True)
            code = 2
        noter()
        print(f"  fini en {time.time() - t0:.0f} s", flush=True)
    rap["controle_du_juge"] = controle = controle_du_juge(rep, jugees)
    noter()
    rate = rap["egalites_attendues_non_tenues"] + [f"juge aveugle : {x}" for x in controle["non_vues"]]
    for q in TITRES:
        if q not in jugees:
            print(f"NON JUGE : {TITRES[q]} (jamais mesure dans ce fichier)")
        elif q not in demandees:
            print(f"ATTENTION : {TITRES[q]} : reponse gardee du {rep[q].get('date')}, MT5 build {rep[q].get('build_mt5')} ; pas refaite ici")
    print(f"Juge : {controle['mesures_jugees']} mesures attendues ; abimees une par une : {controle['abimees_et_vues']} vues ; "
          f"effacees une par une : {controle['effacees_et_vues']} vues")
    print("Egalites attendues : " + ("toutes tenues" if not rate else "NON TENUES : " + " ; ".join(rate)))
    print(f"Resultats : {sortie}")
    return code or (1 if rate else 0)


if __name__ == "__main__":
    sys.exit(main())
