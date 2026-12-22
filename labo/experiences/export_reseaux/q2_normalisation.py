"""Question 2 : la normalisation (constantes ecrites dans le fichier) donne-t-elle les memes entrees au bit pres, valeurs absentes comprises ?"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from sklearn.preprocessing import StandardScaler

from ..export_modele import mt5
from ..export_modele.exporter import nombre, tableau
from . import passage
from .boucles import apprendre_normalisation, normaliser, temoins_absence
from .exportateur import bibliotheque, ecrire_normalisation

N, F = 200_000, 60
N_ENTRAINEMENT = 50_000
BORNES = (4.0, 8.0, 20.0)
COLONNES_TEMOINS = np.arange(0, F, 7)            # colonnes qui recoivent un temoin d'absence dans l'essai
CONTRE = {"multiplier par l'inverse": ("(v-centre)/echelle", "(v-centre)*(1.0/echelle)"),
          "absent mis a la borne": ("if(!(v>=-DBL_MAX && v<=DBL_MAX)) return(0.0);", "if(!(v>=-DBL_MAX && v<=DBL_MAX)) return(borne);")}

PROGRAMME = """
double OnTester()
  {
   double x[],z[],un[],t[];
   if(!Lire("export_vecteurs.bin",x)) return(-1);
   const int n=ArraySize(x)/@F@;
   ArrayResize(z,n*@F@);
   ArrayResize(un,@F@);
   ArrayResize(t,n*@NT@);
   for(int i=0;i<n;i++)
     {
      P_Entrees(x,i*@F@,un);
      for(int j=0;j<@F@;j++) z[i*@F@+j]=un[j];
      for(int j=0;j<@NT@;j++) t[i*@NT@+j]=L_Temoin(x[i*@F@+P_temoins[j]]);
     }
   if(!Ecrire("export_normalises.bin",z) || !Ecrire("export_temoins.bin",t)) return(-1);
   return(1);
  }
"""


def _mql5(nom, x, centre, echelle, borne, travail, changer=None):
    s = (bibliotheque() + ecrire_normalisation(centre, echelle, borne) + tableau("int", "P_temoins", COLONNES_TEMOINS)
         + PROGRAMME.replace("@F@", str(F)).replace("@NT@", str(COLONNES_TEMOINS.size)))
    if changer:
        if changer[0] not in s:
            raise ValueError("contre-epreuve introuvable")
        s = s.replace(*changer)
    lus, _, p = mt5.faire(nom, s, {"vecteurs": x}, {"normalises": np.float64, "temoins": np.float64}, travail)
    return lus, p["build"]


def lancer(travail: Path, noter=None) -> dict:
    rng = np.random.default_rng(passage.GRAINE + 2)
    tout = passage.entrees(rng, N_ENTRAINEMENT + N, F, 0.05)
    tout[:, 5] = 7.25                                      # colonne constante : echelle 1
    app, x = tout[:N_ENTRAINEMENT].copy(), tout[N_ENTRAINEMENT:]
    # les nombres enormes ecrasent moyenne et ecart-type : l'apprentissage ne garde que les lignes sans cas limite fini demesure
    app[np.abs(app) > 1e17] = np.nan
    res = {"valeurs": int(x.size), "lignes_entrainement": N_ENTRAINEMENT, "absentes_ou_infinies": int((~np.isfinite(x)).sum()), "essais": {},
           "contre_epreuve": {}}
    for nom, robuste in (("moyenne_ecart_type", False), ("mediane_quartiles", True)):
        centre, echelle = apprendre_normalisation(app, robuste)
        for borne in BORNES if robuste else (passage.BORNE,):
            lus, res["build_mt5"] = _mql5(f"r2_{nom[:8]}", x, centre, echelle, borne, travail)
            z = normaliser(x, centre, echelle, borne)
            res["essais"][f"{nom}_borne_{borne:g}"] = {
                "entrees": mt5.comparer(z.ravel(), lus["normalises"]),
                "temoins": mt5.comparer(temoins_absence(x, COLONNES_TEMOINS).ravel(), lus["temoins"]),
                "non_finies_apres": int((~np.isfinite(z)).sum()), "coupees": int((np.abs(z) == borne).sum())}
    centre, echelle = apprendre_normalisation(app)
    z = normaliser(x, centre, echelle, passage.BORNE)
    for nom, changer in CONTRE.items():
        lus, _ = _mql5("r2_contre", x, centre, echelle, passage.BORNE, travail, changer)
        res["contre_epreuve"][nom] = mt5.comparer(z.ravel(), lus["normalises"])
    # le piege de l'entrainement : une bibliotheque normalise en simple precision
    s = StandardScaler().fit(np.nan_to_num(app))
    c, e = s.mean_, s.scale_
    fini = np.isfinite(x).all(axis=1) & (np.abs(x) < 1e17).all(axis=1)
    a = normaliser(x[fini], c, e, 1e300).ravel()
    res["bibliotheque"] = {"double": mt5.comparer(a, s.transform(x[fini]).ravel()),
                           "simple": mt5.comparer(a, s.transform(x[fini].astype(np.float32)).astype(np.float64).ravel())}
    res["exemple_constantes"] = {"centre": nombre(centre[0]), "echelle": nombre(echelle[0])}
    return res
