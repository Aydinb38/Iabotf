"""Le lanceur mt5.py est-il sur ? Usage : python3 -m labo.experiences.export_modele.essai_simultane

1. Deux passages de meme nom, lances en meme temps avec des nombres differents : chacun doit relire SES resultats.
2. Un programme dont MetaEditor tronque un nombre (simple avertissement) doit etre refuse.
Code 0 si les deux tiennent."""
from __future__ import annotations

import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

from . import mt5

PROGRAMME = """double OnTester()
  {
   double x[];
   if(!Lire("export_x.bin",x)) return(-1);
   for(int i=0;i<ArraySize(x);i++) x[i]=x[i]*3.0+1.0;
   if(!Ecrire("export_y.bin",x)) return(-1);
   return(1);
  }
"""


def main() -> int:
    if not mt5.installe():
        print("SAUTE : MetaTrader 5 n'est pas installe")
        return 3
    reponses, bon = {}, True
    with tempfile.TemporaryDirectory(prefix="export_modele_") as t:
        def un(k):
            x = np.random.default_rng(k).standard_normal(100_000 + k)
            try:
                lus, _, _ = mt5.faire("simultane", PROGRAMME, {"x": x}, {"y": np.float64}, Path(t))
                reponses[k] = mt5.comparer(x * 3.0 + 1.0, lus["y"])
            except mt5.Echec as e:
                reponses[k] = {"identique": False, "echec": str(e)[:500]}
        fils = [threading.Thread(target=un, args=(k,)) for k in (1, 2)]
        for f in fils:
            f.start()
        for f in fils:
            f.join()
        for k, c in sorted(reponses.items()):
            print(f"passage {k} : {c}")
            bon &= c["identique"]
        try:
            mt5.faire("tronque", PROGRAMME.replace("double x[];", "const ushort k[2]={70000,1}; double x[];"), {"x": np.ones(3)},
                      {"y": np.float64}, Path(t))
            print("nombre tronque : ACCEPTE A TORT")
            bon = False
        except mt5.Echec as e:
            vu = "avec avertissement" in str(e)
            print("nombre tronque : " + ("refuse, avertissement vu" if vu else f"echec pour une autre raison : {e}"))
            bon &= vu
    return 0 if bon and len(reponses) == 2 else 1


if __name__ == "__main__":
    sys.exit(main())
