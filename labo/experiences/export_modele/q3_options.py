"""Question 3 (suite) : les options de compilation de MetaEditor changent-elles les resultats ?

Par defaut MetaEditor compile pour « X64 Regular ». Avec /avx2 ou /avx512 il a le droit d'utiliser l'instruction qui fait a*b+c
avec un seul arrondi (FMA), ce qui changerait les derniers bits : on regarde s'il le fait sur nos calculs. /fast compile sans
optimisation : on regarde si l'optimiseur change l'ordre des operations."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import mt5, q3_fonctions, q4_chaines

OPTIONS = ("/avx", "/avx2", "/avx512", "/fast")
OPERATIONS = ("a * b + c", "a * b - c * a", "MathRound", "MathExp", "MathLog", "MathPow",
              "exponentielle portable (FonctionsPortables)", "logarithme portable (FonctionsPortables)")


def lancer(travail: Path) -> dict:
    d = q3_fonctions.entrees()
    ops = [x for x in q3_fonctions.operations() if x[0] in OPERATIONS]
    x4 = q4_chaines.series()["prix_a_deux_decimales"]
    calculs, w = list(q4_chaines.CALCULS), q4_chaines.FENETRES[0]
    reference = {}
    for k in calculs:
        reference[k] = np.zeros(q4_chaines.N)
        q4_chaines.NUMBA[k](x4, w, reference[k])
    prog3 = q3_fonctions._programme(ops, 0)
    prog4 = q4_chaines.PROGRAMME.replace("@TOURS@", str(q4_chaines.TOURS)).replace("@CALCULS@", ",".join(calculs)).replace("@FENETRES@", str(w))
    noms = sorted({v for x in ops for v in x[3]})
    sorties = {f"op{k}": x[2] for k, x in enumerate(ops)}
    normal, _, _ = mt5.faire("q3o_normal", prog3, {v: d[v] for v in noms}, sorties, travail)
    res = {}
    for o in OPTIONS:
        n = o.strip("/")
        try:
            lus, c, _ = mt5.faire(f"q3o_{n}", prog3, {v: d[v] for v in noms}, sorties, travail, options=(o,))
            serie, _, _ = mt5.faire(f"q4o_{n}", prog4, {"serie": x4}, {"chaines": np.float64}, travail, options=(o,))
        except mt5.Echec as e:
            res[o] = {"echec": str(e)[:1500]}
            continue
        t = serie["chaines"].reshape(len(calculs), q4_chaines.N)
        res[o] = {"resultat": c["resultat"],
                  "operations_contre_la_compilation_normale": {x[0]: mt5.comparer(normal[f"op{k}"], lus[f"op{k}"]) for k, x in enumerate(ops)},
                  "chaines_contre_numba": {k: mt5.comparer(reference[k], t[i]) for i, k in enumerate(calculs)}}
    return res
