"""Question 4 : moyenne ou vote de plusieurs modeles (deux LightGBM, un reseau a couches, un GRU) : l'egalite tient-elle ?"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from numba import njit

from ..export_modele import exporter, mt5
from ..export_modele.exporter import nombre, tableau
from ..export_modele.fonctions_portables import probabilite
from . import passage
from .boucles import apprendre_normalisation, normaliser
from .exportateur import bibliotheque, couches_au_hasard, ecrire_normalisation, gru_au_hasard

N, F, T = 200_000, 20, 16
POIDS = np.array([0.4, 0.3, 0.2, 0.1])                 # moyenne ponderee : memes constantes des deux cotes
ARBRES = 200
SEUILS_VOTE = np.array([0.1, 0.0, -0.1, 0.05])
SORTIES = ("arbres_1", "arbres_2", "couches", "gru", "moyenne", "moyenne_ponderee", "moyenne_probabilites", "vote")


@njit(error_model="numpy")
def reunir(s, poids, seuils, p):
    """s : (modeles, lignes) scores bruts ; p : leurs probabilites. Additions dans l'ordre des modeles."""
    m, n = s.shape
    r = np.empty((4, n))
    for i in range(n):
        a = b = c = 0.0
        v = 0
        for k in range(m):
            a += s[k, i]
            b += poids[k] * s[k, i]
            c += p[k, i]
            if s[k, i] >= seuils[k]:
                v += 1
        r[0, i], r[1, i], r[2, i], r[3, i] = a / m, b, c / m, v
    return r


PROGRAMME = """
double OnTester()
  {
   double x[],o[],z[],zf[],v[],s[4];
   if(!Lire("export_vecteurs.bin",x)) return(-1);
   const int n=ArraySize(x)/@F@-@T@+1;
   ArrayResize(o,8*n);
   ArrayResize(z,@F@*@T@);
   ArrayResize(v,@F@);
   ulong t0=GetMicrosecondCount();
   for(int i=0;i<n;i++)
     {
      const int derniere=(i+@T@-1)*@F@;                      // les modeles sans memoire regardent la derniere bougie de la fenetre
      ArrayCopy(v,x,0,derniere,@F@);
      P_Entrees(x,i*@F@,z);
      s[0]=A_Score(v);
      s[1]=B_Score(v);
      s[2]=R_Reseau(z,(@T@-1)*@F@,0);
      s[3]=G_Sequence(z);
      double a=0.0,b=0.0,c=0.0;
      int votes=0;
      for(int k=0;k<4;k++)
        {
         a+=s[k];
         b+=E_poids[k]*s[k];
         c+=1.0/(1.0+L_Exp(-1.0*s[k]));
         if(s[k]>=E_seuils[k]) votes++;
         o[k*n+i]=s[k];
        }
      o[4*n+i]=a/4;
      o[5*n+i]=b;
      o[6*n+i]=c/4;
      o[7*n+i]=votes;
     }
   const double us=(double)(GetMicrosecondCount()-t0)/n;
   if(!Ecrire("export_scores.bin",o)) return(-1);
   Print("EXPORT us=",DoubleToString(us,3));
   return(1);
  }
"""


def _arbres(rng, x, y, chemin, graine):
    import lightgbm as lgb
    p = {"objective": "binary", "num_leaves": 31, "learning_rate": 0.05, "verbosity": -1, "num_threads": 1, "seed": graine, "deterministic": True,
         "force_row_wise": True, "feature_fraction": 0.7}
    lgb.train(p, lgb.Dataset(x, y, params={"verbosity": -1}), ARBRES).save_model(chemin)
    return lgb.Booster(model_file=str(chemin)), exporter.lire(chemin)


def lancer(travail: Path, noter=None) -> dict:
    rng = np.random.default_rng(passage.GRAINE + 4)
    forme = passage.allure(rng, F)
    x = passage.entrees(rng, N + T - 1, F, 0.02, forme)
    x[~np.isfinite(x)] = np.nan                                     # regle 8 : jamais d'infini pour LightGBM
    app = passage.entrees(rng, 20000, F, 0.01, forme)
    app[~np.isfinite(app)] = np.nan
    app[np.abs(app) > 1e17] = np.nan
    centre, echelle = apprendre_normalisation(app)
    za = normaliser(app, centre, echelle, passage.BORNE)
    y = (za[:, 0] - za[:, 1] * za[:, 2] + rng.standard_normal(len(za)) > 0).astype(float)
    b1, m1 = _arbres(rng, app, y, travail / "ensemble_1.txt", 1)
    b2, m2 = _arbres(rng, app, y, travail / "ensemble_2.txt", 2)
    reseau, gru = couches_au_hasard(rng, F, [32, 16]), gru_au_hasard(rng, T, F, 16)
    s = (bibliotheque() + ecrire_normalisation(centre, echelle, passage.BORNE, "P", T) + exporter.ecrire(m1, "tableaux", "A")
         + exporter.ecrire(m2, "tableaux", "B") + reseau.ecrire("R") + gru.ecrire("G") + tableau("double", "E_poids", POIDS, nombre)
         + tableau("double", "E_seuils", SEUILS_VOTE, nombre) + PROGRAMME.replace("@F@", str(F)).replace("@T@", str(T)))
    z = normaliser(x, centre, echelle, passage.BORNE)
    der = x[T - 1:]
    scores = np.vstack([b1.predict(der, raw_score=True, num_threads=1), b2.predict(der, raw_score=True, num_threads=1), reseau.scores(z[T - 1:]),
                        gru.scores(z, N)])
    labo = np.vstack([scores, reunir(scores, POIDS, SEUILS_VOTE, np.vstack([probabilite(v, 1.0) for v in scores]))])
    res = {"vecteurs": N, "modeles": list(SORTIES[:4]), "essais": {}, "contre_epreuve": {}}
    lus, c, p = passage.faire("r4_ensemble", s, {"vecteurs": x}, {"scores": np.float64}, travail)
    res |= {"build_mt5": p["build"], "us_par_prediction": mt5.valeur(p, "us"), "ex5_octets": c["ex5_octets"], "compilation_s": c["duree_s"]}
    o = lus["scores"].reshape(8, N)
    for i, nom in enumerate(SORTIES):
        res["essais"][nom] = mt5.comparer(labo[i], o[i])
    avant = "for(int k=0;k<4;k++)"
    lus, _, _ = passage.faire("r4_contre", s.replace(avant, "for(int k=3;k>=0;k--)"), {"vecteurs": x[:20000 + T - 1]}, {"scores": np.float64}, travail)
    o = lus["scores"].reshape(8, 20000)
    for i in (4, 5, 6):
        res["contre_epreuve"][f"modeles additionnes a l'envers, {SORTIES[i]}"] = mt5.comparer(labo[i][:20000], o[i])
    res["numpy_mean"] = mt5.comparer(labo[4], np.mean(scores, axis=0))
    return res
