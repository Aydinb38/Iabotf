#!/usr/bin/env python3
"""Second regard, unique et déclaré d'avance, sur la période gardée de côté (2024 et après).

La boucle d'amélioration (tools/research/oprloop.py) ne lit que 2013-2023. Ce script est le seul à ouvrir la suite, pour
UNE configuration déclarée avant le lancement (DECLARED ci-dessous, figée par un commit antérieur au lancement), et il
ne sert qu'à confirmer ou à refuser : aucun réglage n'y est choisi.

Règle de décision, écrite avant de regarder : chaque étape de DECLARED est comparée à l'étape précédente sur la période
gardée de côté, aux coûts de référence. Elle est CONFIRMÉE si son Sharpe n'est pas inférieur à celui de l'étape
précédente ; sinon elle est REFUSÉE et la configuration retenue s'arrête à l'étape précédente. Les chiffres au spread
triplé et la part des tirages gagnants sont donnés pour information.

usage : opr_second_look.py [--symbol US100] [--out results/opr/second_regard.md]
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import oprlib as L          # noqa: E402
import oprdyn as D          # noqa: E402
import oprloop as B         # noqa: E402

# Étapes déclarées : (nom, réglages de oprloop.sim qui s'ajoutent à ceux de l'étape précédente)
DECLARED = [
    ("version 1 (zone de bruit mesurée depuis l'ouverture)", {}),
    ("zone de bruit mesurée depuis la clôture de la veille, 14 séances, largeur x1,1", {"anchor": "prev", "vm": 1.1}),
]


def md(df, index=False):
    if index:
        df = df.reset_index()
    cols = list(df.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r.values) + " |")
    return "\n".join(out)


def load_full(symbol, mult=1.0):
    base = L.load(symbol)
    return L.with_costs(base, "now", target_bps=L.NOW_BPS[symbol], mult=mult)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="US100")
    ap.add_argument("--out", default="")
    ap.add_argument("--essai-a-blanc", action="store_true", help="vérifie le script sur 2020-2023 (déjà vu) sans ouvrir la période gardée de côté")
    a = ap.parse_args()
    per = L.VALID if a.essai_a_blanc else L.HOLDOUT
    out = []
    w = out.append
    w(f"# Second regard sur la période gardée de côté ({per[0]} -> fin des données), {a.symbol}\n" if not a.essai_a_blanc
      else f"# ESSAI À BLANC du script sur {per[0]} -> {per[1]} (période déjà vue), {a.symbol}\n")
    w("Configuration déclarée avant le lancement, étape par étape ; profil Équilibré (2 % par jour, plafond x4).\n")
    series = {}
    for kind, mult in (("ref", 1.0), ("x3", B.STRESS_MULT)):
        data = B.load(a.symbol, "ref" if mult == 1.0 else "stress") if a.essai_a_blanc else load_full(a.symbol, mult)
        over = {}
        for name, add in DECLARED:
            over = dict(over, **add)
            series[(kind, name)] = B.to_daily(*B.sim(data, per, **over))
    rows = []
    prev = None
    kept = DECLARED[0][0]
    stop = False
    for name, _ in DECLARED:
        dr, dx = series[("ref", name)], series[("x3", name)]
        p = D.perf(dr)
        r = {"étape": name, "jours": len(dr), "Sharpe": round(B.sharpe(dr), 2), "rendement annuel %": p["cagr"], "creux max %": p["dd"],
             "Sharpe spread x3": round(B.sharpe(dx), 2)}
        if prev is not None:
            d = B.sharpe(dr) - B.sharpe(series[("ref", prev)])
            pw, lo, hi = B.paired_bootstrap(dr, series[("ref", prev)])
            r["écart de Sharpe"] = round(d, 2)
            r["écart spread x3"] = round(B.sharpe(dx) - B.sharpe(series[("x3", prev)]), 2)
            r["tirages gagnants %"] = round(pw * 100, 1)
            r["verdict"] = "sans objet (étape précédente refusée)" if stop else ("CONFIRMÉE" if d >= 0 else "REFUSÉE")
            if not stop and d >= 0:
                kept = name
            else:
                stop = True
        rows.append(r)
        prev = name
    df = pd.DataFrame(rows)
    w(md(df) + "\n")
    w(f"**Configuration retenue : {kept}.**\n")
    w("## Par année\n")
    tab = {}
    for k, (name, _) in enumerate(DECLARED, 1):
        dr = series[("ref", name)]
        tab[f"étape {k} : Sharpe"] = dr.groupby(dr.index.year).apply(B.sharpe).round(2)
        tab[f"étape {k} : rendement %"] = ((1 + dr).groupby(dr.index.year).prod() - 1).mul(100).round(1)
    yt = pd.DataFrame(tab)
    yt.insert(0, "année", [str(int(y)) for y in yt.index])
    w("Étapes : " + " ; ".join(f"{k} = {name}" for k, (name, _) in enumerate(DECLARED, 1)) + ".\n")
    w(md(yt) + "\n")
    text = "\n".join(out)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
