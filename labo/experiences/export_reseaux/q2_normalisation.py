"""Question 2 : la normalisation (constantes ecrites dans le fichier) donne-t-elle les memes entrees au bit pres, valeurs absentes comprises ?"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from sklearn.preprocessing import StandardScaler

from ..export_modele import mt5
from ..export_modele.exporter import nombre, tableau
from . import passage
from .boucles import NEGLIGEABLE, apprendre_normalisation, normaliser, temoins_absence
from .exportateur import NonPorte, bibliotheque, ecrire_normalisation

N, F = 200_000, 60
N_ENTRAINEMENT = 50_000
BORNES = (4.0, 8.0, 20.0)
COLONNES_TEMOINS = np.arange(0, F, 7)            # colonnes qui recoivent un temoin d'absence dans l'essai
# colonnes constantes : une valeur exacte en binaire (7.25) et des valeurs qui ne le sont pas ; plus une colonne qui ne varie que du dernier bit
CONSTANTES = {5: 7.25, 6: 1.1, 8: 18234.7, 9: -0.1}
COLONNE_BRUIT = 10
METHODES = {"moyenne_ecart_type": False, "mediane_quartiles": True}
ANCIENNE_REGLE = "colonne constante reconnue par l'ecart-type seul"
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
    lus, _, p = passage.faire(nom, s, {"vecteurs": x}, {"normalises": np.float64, "temoins": np.float64}, travail)
    return lus, p["build"]


def colonnes_constantes() -> tuple:
    """Une colonne constante recoit toujours centre = sa valeur et echelle 1, quelle que soit la valeur et le nombre de lignes ; une colonne
    qui varie vraiment, meme peu, garde son ecart-type ; des valeurs demesurees sont refusees."""
    rng = np.random.default_rng(passage.GRAINE + 12)
    v = np.r_[list(CONSTANTES.values()), 0.1, 1e-5, 3.3e5, 0.0, 1e-300, 5e-324, 1e100, rng.standard_normal(90) * 10.0 ** rng.uniform(-8, 8, 90)]
    res, ancienne = {}, 0
    for nom, robuste in METHODES.items():
        attendu, obtenu = [], []
        for n, w in ((3, v), (1000, v), (50_000, v), (2_000_000, v[:3])):
            x = np.tile(w, (n, 1))
            if not robuste:
                ancienne += int((np.nanstd(x, axis=0) > 0).sum())
            x[0] = np.nan                                      # une ligne absente
            c, e = apprendre_normalisation(x, robuste)
            un_peu = w * (1 + 1e-6)
            attendu += [w, np.ones(w.size), np.zeros(w.size), np.clip(un_peu - w, -8.0, 8.0)]
            obtenu += [c, e, *normaliser(np.vstack([w, un_peu]), c, e, 8.0)]
        res[nom] = passage.constat(np.concatenate(attendu), np.concatenate(obtenu))
    prix = 18234.7 + 0.01 * rng.standard_normal((50_000, 1))   # un millionieme de sa valeur : une vraie variation, gardee
    res["petite_variation_gardee"] = passage.constat(prix.std(axis=0), apprendre_normalisation(prix)[1])
    refus = 0
    for robuste, x in ((False, [1.0, 2.0, 1e300]), (False, [1.7e308, 1.7e308, 1.0]), (True, [-1.7e308, 1.7e308, 1.7e308])):
        try:
            apprendre_normalisation(np.array(x)[:, None], robuste)
        except ValueError:
            refus += 1
    res["demesurees_refusees"] = passage.constat([3], [refus])
    refus = 0
    for e in (0.0, -1.0, np.nan, np.inf, float(np.std(np.full(50_000, 1.1)))):       # la derniere vaut 2.2e-16 : du bruit, pas une echelle
        try:
            ecrire_normalisation(np.array([1.1]), np.array([e]), 8.0)
        except NonPorte:
            refus += 1
    res["echelles_refusees_a_l_export"] = passage.constat([5], [refus])
    return res, {"valeurs": 3 * v.size + 3, "differentes": ancienne, "identique": ancienne == 0}


def lancer(travail: Path, noter=None) -> dict:
    rng = np.random.default_rng(passage.GRAINE + 2)
    tout = passage.entrees(rng, N_ENTRAINEMENT + N, F, 0.05)
    autre = np.random.default_rng(passage.GRAINE + 13)
    for j, v in CONSTANTES.items():
        tout[:, j] = v
        tout[-1000:, j] = v * (1 + 1e-6)                   # apres l'entrainement, la colonne se met a bouger un peu
    tout[:, COLONNE_BRUIT] = 1.1 * (1 + autre.integers(0, 3, len(tout)) * np.finfo(np.float64).eps)
    for j in (*CONSTANTES, COLONNE_BRUIT):
        tout[autre.random(len(tout)) < 0.01, j] = np.nan
    app, x = tout[:N_ENTRAINEMENT].copy(), tout[N_ENTRAINEMENT:]
    # les nombres enormes ecrasent moyenne et ecart-type : l'apprentissage ne garde que les lignes sans cas limite fini demesure
    app[np.abs(app) > 1e17] = np.nan
    res = {"valeurs": int(x.size), "lignes_entrainement": N_ENTRAINEMENT, "absentes_ou_infinies": int((~np.isfinite(x)).sum()), "essais": {},
           "contre_epreuve": {}, "negligeable": NEGLIGEABLE}
    res["colonnes_constantes"], res["contre_epreuve"][ANCIENNE_REGLE] = colonnes_constantes()
    speciales = [*CONSTANTES, COLONNE_BRUIT]
    for nom, robuste in METHODES.items():
        centre, echelle = apprendre_normalisation(app, robuste)
        res["colonnes_constantes"][f"{nom}, dans l'essai"] = passage.constat(np.ones(len(speciales)), echelle[speciales])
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
