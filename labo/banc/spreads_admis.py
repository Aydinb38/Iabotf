"""Spread des minutes où le banc a le droit de décider : médiane par indice, et part des mois dont la médiane dépasserait le plafond du
juge (`interdits.SPREAD_MEDIAN_MAX`) si les coûts étaient multipliés par 1,5. Journées de test d'un protocole ; aucun gain n'est calculé.

    python3 -m labo.banc.spreads_admis USTEC SPN35 ... --protocole essai
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo.banc import calculs, etape2, jeu  # noqa: E402
from outils import interdits  # noqa: E402


def mesurer(sym: str, protocole: str) -> dict:
    a, b = etape2.periode_du_juge(sym, protocole)
    fin = (np.datetime64(b) - np.timedelta64(1, "D")).astype("datetime64[M]").astype(str)
    tout, mois = [], []
    for y, m in jeu.mois_entre(a[:7], fin):
        x = f"{y:04d}-{m:02d}"
        d = jeu.charger(sym, x, x)
        ok = calculs.eligibles(d, 1800)
        s = 2.0 * d["demi"][ok] / d["prix"][ok]
        if s.shape[0]:
            tout.append(s)
            mois.append(float(np.median(s)))
    return {"symbole": sym, "periode": [a, b], "spread_median_pb": round(1e4 * float(np.median(np.concatenate(tout))), 2),
            "mois": len(mois), "mois_au_dessus": sum(x > interdits.SPREAD_MEDIAN_MAX for x in mois),
            "mois_au_dessus_a_une_fois_et_demie": sum(1.5 * x > interdits.SPREAD_MEDIAN_MAX for x in mois)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("symboles", nargs="+")
    p.add_argument("--protocole", default="essai", choices=("long", "court", "essai"))
    q = p.parse_args()
    for nom in q.symboles:
        print(json.dumps(mesurer(nom, q.protocole), ensure_ascii=False), flush=True)
