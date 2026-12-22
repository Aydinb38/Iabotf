"""Refait tous les essais de la mission « export » et ecrit rapports/etape9/preparation/export_modele.json.

Usage : python3 -m labo.experiences.export_modele.essais [--questions 2,3,4,5,6] [--tailles ...] [--travail DOSSIER] [--sortie FICHIER]
Une question non demandee garde sa derniere reponse dans le fichier. Sans MetaTrader 5, rien de ce qui a besoin de lui n'est lance :
le programme verifie seulement l'exportateur et les fonctions portables en Python, dit ce qu'il saute et rend le code 3.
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


def attendus(r: dict) -> list:
    """Les egalites qui DOIVENT tenir (celles sur lesquelles s'appuient les regles du rapport). Rend celles qui ne tiennent pas."""
    rate = []

    def doit(nom, c):
        if not c.get("identique"):
            rate.append(nom)
    q = r.get("2", {})
    for m, x in q.get("modeles", {}).items():
        for k in ("score_brut_tableaux", "score_brut_si_sinon", "prevision", "probabilite_portable_python_contre_mql5"):
            if k in x:
                doit(f"2 {m} {k}", x[k])
    for m, x in q.get("contre_epreuve_une_regle_changee", {}).items():
        rate += [f"2 contre-epreuve non vue : {m} : {k}" for k, v in x.items() if v["vecteurs_differents"] == 0]
    for k, x in r.get("3", {}).get("operations", {}).items():
        if "portable" in k:
            doit(f"3 {k}", x["jumeau_python"])
    for s, x in r.get("4", {}).get("series", {}).items():
        for w, y in x.items():
            for k, c in y["meme_suite_d_operations"].items():
                doit(f"4 {s} {w} {k}", c)
    for e in r.get("5", {}).get("essais", []):
        if "score" in e:
            doit(f"5 {e['forme']} {e['arbres']}x{e['feuilles_par_arbre']}", e["score"])
    for k, x in r.get("6", {}).get("modeles", {}).items():
        if "MathTanh" not in k:
            doit(f"6 {k} score", x["score_boucle_numba"])
            doit(f"6 {k} probabilite", x["probabilite_portable"])
    return rate


def sans_mt5(travail: Path) -> int:
    print(f"MetaTrader 5 n'est pas installe dans {mt5.TERMINAL}.")
    for q, t in TITRES.items():
        print(f"  SAUTE : {t} (la comparaison demande le vrai MT5)")
    for nom, (reglages, arbres, cat) in modeles.MODELES.items():
        modeles.entrainer(travail / f"modele_{nom}.txt", reglages, min(arbres, 20), cat)
        m = exporter.lire(travail / f"modele_{nom}.txt")
        print(f"  exportateur, modele {nom} : " + ", ".join(f"{f} {len(exporter.ecrire(m, f))} octets" for f in exporter.FORMES))
    print("Seule l'ecriture du code MQL5 a ete essayee ; aucune egalite n'est verifiee, aucun rapport n'est ecrit.")
    return 3


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--questions", default=",".join(TITRES))
    a.add_argument("--tailles", help="question 5 : ne refaire que ces tailles, par exemple tableaux:5000x127,si_sinon:500x127")
    a.add_argument("--travail", default=str(Path(tempfile.gettempdir()) / "export_modele"))
    a.add_argument("--sortie", default=str(SORTIE))
    o = a.parse_args()
    travail, sortie = Path(o.travail), Path(o.sortie)
    travail.mkdir(parents=True, exist_ok=True)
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

    def noter():
        rap["egalites_attendues_non_tenues"] = attendus(rep)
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
    for q in o.questions.split(","):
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
    mt5.nettoyer()
    rate = rap["egalites_attendues_non_tenues"]
    print("Egalites attendues : " + ("toutes tenues" if not rate else "NON TENUES : " + " ; ".join(rate)))
    print(f"Resultats : {sortie}")
    return code or (1 if rate else 0)


if __name__ == "__main__":
    sys.exit(main())
