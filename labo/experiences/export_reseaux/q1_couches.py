"""Question 1 : reseaux a couches, de 1 a 6 couches cachees et de 8 a 256 neurones, quatre activations : egaux au bit pres ? a quel prix ?"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from ..export_modele import mt5
from . import passage
from .boucles import ACTIVATIONS, apprendre_normalisation
from .exportateur import couches_au_hasard

NV = 60                      # variables d'entree
PROFONDEURS, LARGEURS = (1, 2, 3, 4, 5, 6), (8, 32, 64, 128, 256)
N, N_LARGE = 200_000, 60_000           # vecteurs par activation ; 60 000 a 256 neurones, soit 240 000 pour les quatre (passage sous cinq minutes)
BRUTS = 20_000               # vecteurs aux valeurs extremes finies donnes sans normalisation
GRANDS = ((6, 512), (3, 1024))         # au-dela de la mission : ou s'arrete la compilation ?
N_GRANDS = 5_000
ECRITURES = ((2, 64), (4, 256))        # comparaison de trois ecritures de la couche
N_ECRITURES = 20_000
TOUTES = tuple(range(len(ACTIVATIONS)))

COLONNE = "for(int k=0;k<ns;k++) r[dr+k]+=w[q+k]*x;"
CONTRE = {       # contre-epreuves : une operation changee expres dans le MQL5 ; (avant, apres, activation)
    "additions dans l'ordre inverse": ("for(int j=0;j<ne;j++)", "for(int j=ne-1;j>=0;j--)", 0),
    "0.01*t devient t/100": ("0.01*t", "t/100.0", 1),
    "tangente du systeme": ("1.0-2.0/(L_Exp(2.0*t)+1.0)", "MathTanh(t)", 2),
    "exponentielle du systeme": ("1.0/(1.0+L_Exp(-t))", "1.0/(1.0+MathExp(-t))", 3),
}
PAR_NEURONE = """void L_Couche(const double &e[],const int de,const int ne,const double &w[],const int pw,double &r[],const int dr,const int ns)
  {
   for(int k=0;k<ns;k++)
     {
      double t=r[dr+k];
      for(int j=0;j<ne;j++) t+=w[pw+j*ns+k]*e[de+j];
      r[dr+k]=t;
     }
  }
"""
MATRICES = """matrix L_mat[8];
int L_places[8],L_nb=0;
void L_Couche(const double &e[],const int de,const int ne,const double &w[],const int pw,double &r[],const int dr,const int ns)
  {
   int m=0;
   while(m<L_nb && L_places[m]!=pw) m++;
   if(m==L_nb)
     {
      L_mat[m].Init(ne,ns);
      for(int j=0;j<ne;j++) for(int k=0;k<ns;k++) L_mat[m][j][k]=w[pw+j*ns+k];
      L_places[L_nb++]=pw;
     }
   vector v(ne);
   for(int j=0;j<ne;j++) v[j]=e[de+j];
   const vector y=v.MatMul(L_mat[m]);
   for(int k=0;k<ns;k++) r[dr+k]+=y[k];
  }
"""


def _couche_mql5() -> str:
    from .exportateur import bibliotheque
    return re.search(r"void L_Couche.*?\n  }\n", bibliotheque(), re.S).group(0)


def donnees(rng, n: int):
    forme = passage.allure(rng, NV)
    centre, echelle = apprendre_normalisation(passage.entrees(rng, 20000, NV, 0.0, forme))
    return passage.entrees(rng, n, NV, forme=forme), centre, echelle, rng.choice(passage.FINIES, (BRUTS, NV))


def lancer(travail: Path, noter=None) -> dict:
    rng = np.random.default_rng(passage.GRAINE + 1)
    x, centre, echelle, bruts = donnees(rng, N)
    res = {"variables": NV, "vecteurs_par_activation": N, "vecteurs_par_activation_256": N_LARGE, "vecteurs_bruts": BRUTS, "borne": passage.BORNE,
           "tailles": {}, "au_dela": {}, "ecritures": {}, "contre_epreuve": {}}

    def dire(quoi, r):
        egal = all(v["score"]["identique"] for v in r.values() if isinstance(v, dict) and "score" in v)
        print(f"   {quoi} : {'identique' if egal else 'DIFFERENT'}, compile en {r['compilation_s']} s, " +
              ", ".join(f"{k} {v['us_boucle']:.1f} us" for k, v in r.items() if isinstance(v, dict)), flush=True)
        res["build_mt5"] = r["build_mt5"]
        if noter:
            noter(res)
    for c in PROFONDEURS:
        for l in LARGEURS:
            n = N_LARGE if l >= 256 else N
            m = couches_au_hasard(rng, NV, [l] * c)
            res["tailles"][f"{c}x{l}"] = r = passage.mesurer(f"r1_{c}x{l}", m, x[-n:], centre, echelle, n, travail, bruts, TOUTES)
            dire(f"{c} x {l}", r)
    for c, l in GRANDS:
        m = couches_au_hasard(rng, NV, [l] * c)
        try:
            res["au_dela"][f"{c}x{l}"] = r = passage.mesurer(f"r1g_{c}x{l}", m, x[-N_GRANDS:], centre, echelle, N_GRANDS, travail, bruts[:1000], (0,))
            dire(f"au-dela : {c} x {l}", r)
        except mt5.Echec as e:
            res["au_dela"][f"{c}x{l}"] = {"echec": str(e)[:600]}
    couche = _couche_mql5()
    for c, l in ECRITURES:
        m = couches_au_hasard(rng, NV, [l] * c)
        e = res["ecritures"][f"{c}x{l}"] = {}
        for nom, autre, options in (("entree_par_entree", None, ()), ("neurone_par_neurone", PAR_NEURONE, ()), ("matrices_mql5", MATRICES, ()),
                                    ("entree_par_entree_avx2", None, ("/avx2",))):
            try:
                e[nom] = r = passage.mesurer(f"r1e_{c}x{l}_{nom}", m, x[-N_ECRITURES:], centre, echelle, N_ECRITURES, travail, None, (0,),
                                             (couche, autre) if autre else None, options)
            except mt5.Echec as err:
                if nom != "matrices_mql5":
                    raise
                trouve = re.search(r"OpenBLAS[^\\\n]*", str(err))
                if not trouve:
                    raise
                e[nom] = {"refus_de_mt5": trouve.group(0).strip()}      # le programme entier ne demarre pas
                print(f"   ecriture {nom}, {c} x {l} : {e[nom]['refus_de_mt5']}", flush=True)
                continue
            dire(f"ecriture {nom}, {c} x {l}", r)
    m = couches_au_hasard(rng, NV, [32, 32])
    for nom, (avant, apres, act) in CONTRE.items():
        r = passage.mesurer("r1_contre", m, x[-20000:], centre, echelle, 20000, travail, None, (act,), (avant, apres))
        res["contre_epreuve"][nom] = r[ACTIVATIONS[act]]["score"]
        print(f"   contre-epreuve, {nom} : {r[ACTIVATIONS[act]]['score']['differentes']} scores differents", flush=True)
    return res
