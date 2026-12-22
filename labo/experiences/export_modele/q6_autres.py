"""Question 6 : regression logistique et petit reseau de neurones, portes en MQL5 : egaux au bit pres ou non, et pourquoi ?"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
from numba import njit
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier

from . import mt5
from .modeles import LIMITES
from .exporter import code_fonctions_portables, nombre, tableau
from .fonctions_portables import exp_portable, probabilite

GRAINE = 20261225
N, NV = 200_000, 20
N_LIMITES = 60_000           # vecteurs de plus : 30 % des entrees remplacees par NaN, infinis, zeros signes, nombres extremes
COUCHES = (16, 8)            # deux couches cachees, puis une sortie


@njit(error_model="numpy")
def tanh_portable(x):
    return 1.0 - 2.0 / (exp_portable(2.0 * x) + 1.0)


@njit(error_model="numpy")
def logistique(x, moyenne, echelle, poids, biais):
    s = np.empty(x.shape[0])
    for i in range(x.shape[0]):
        t = biais
        for j in range(x.shape[1]):
            t += poids[j] * ((x[i, j] - moyenne[j]) / echelle[j])
        s[i] = t
    return s


def _reseau(activation):
    @njit(error_model="numpy")
    def f(x, moyenne, echelle, tailles, poids, biais):
        s = np.empty(x.shape[0])
        e, r = np.empty(64), np.empty(64)
        for i in range(x.shape[0]):
            for j in range(x.shape[1]):
                e[j] = (x[i, j] - moyenne[j]) / echelle[j]
            p = b = 0
            for c in range(tailles.size - 1):
                for k in range(tailles[c + 1]):
                    t = biais[b]
                    b += 1
                    for j in range(tailles[c]):
                        t += poids[p] * e[j]
                        p += 1
                    r[k] = activation(t) if c < tailles.size - 2 else t
                for k in range(tailles[c + 1]):
                    e[k] = r[k]
            s[i] = e[0]
        return s
    return f


@njit(error_model="numpy")
def redresseur(x):
    return x if x > 0.0 else 0.0


@njit(error_model="numpy")
def tanh_systeme(x):
    return np.tanh(x)


PROGRAMME = """
double Activation(const double t) { return(@ACTIVATION@); }
double Score(const double &x[],const int debut)
  {
   double e[64],r[64];
   for(int j=0;j<R_NV;j++) e[j]=(x[debut+j]-R_moyenne[j])/R_echelle[j];
   int p=0,b=0;
   for(int c=0;c<R_NC;c++)
     {
      for(int k=0;k<R_tailles[c+1];k++)
        {
         double t=R_biais[b++];
         for(int j=0;j<R_tailles[c];j++) t+=R_poids[p++]*e[j];
         r[k]=(c<R_NC-1) ? Activation(t) : t;
        }
      for(int k=0;k<R_tailles[c+1];k++) e[k]=r[k];
     }
   return(e[0]);
  }
double OnTester()
  {
   double x[],s[];
   if(!Lire("export_vecteurs.bin",x)) return(-1);
   const int n=ArraySize(x)/R_NV;
   ArrayResize(s,3*n);
   ulong t0=GetMicrosecondCount();
   for(int i=0;i<n;i++) s[i]=Score(x,i*R_NV);
   const double us=(double)(GetMicrosecondCount()-t0)/n;
   for(int i=0;i<n;i++)
     {
      s[n+i]=1.0/(1.0+R_Exp(-1.0*s[i]));
      s[2*n+i]=1.0/(1.0+MathExp(-s[i]));
     }
   if(!Ecrire("export_scores.bin",s)) return(-1);
   Print("EXPORT us=",DoubleToString(us,4));
   return(1);
  }
"""


def lancer(travail: Path) -> dict:
    r = np.random.default_rng(GRAINE)
    x = r.standard_normal((N, NV)) * 10.0 ** r.uniform(-3, 3, NV) + r.uniform(-5, 5, NV)
    r2, dur = np.random.default_rng(GRAINE + 1), x[:N_LIMITES].copy()
    cases = r2.random(dur.shape) < 0.3 * (np.arange(N_LIMITES)[:, None] % 2) + 0.02    # une ligne sur deux n'a que peu de cas limites
    dur[cases] = r2.choice(LIMITES, int(cases.sum()))
    app = x[:10000]
    moyenne, echelle = app.mean(axis=0), app.std(axis=0)
    z = (app - moyenne) / echelle
    y = (z[:, 0] - z[:, 1] * z[:, 2] + 0.5 * z[:, 3] + r.standard_normal(10000) > 0).astype(int)
    warnings.simplefilter("ignore")
    lr = LogisticRegression().fit(z, y)
    modeles = {"regression_logistique": (None, [lr.coef_.T], [lr.intercept_])}
    for a, nom in (("relu", "reseau_redresseur"), ("tanh", "reseau_tanh")):
        g = MLPClassifier(COUCHES, activation=a, max_iter=30, random_state=0).fit(z, y)
        modeles[nom] = (g, g.coefs_, g.intercepts_)
    res = {"vecteurs": N, "vecteurs_limites": N_LIMITES, "variables": NV, "couches": list(COUCHES), "graine": GRAINE, "modeles": {}}
    zz = (x - moyenne) / echelle
    for nom, (g, w, b) in modeles.items():
        tailles = np.array([NV] + [v.shape[1] for v in w])
        poids, biais = np.concatenate([v.T.ravel() for v in w]), np.concatenate(b)        # rangement : neurone par neurone
        acts = {"regression_logistique": {"": ("t", redresseur)}, "reseau_redresseur": {"": ("(t>0.0) ? t : 0.0", redresseur)},
                "reseau_tanh": {"_MathTanh": ("MathTanh(t)", tanh_systeme),
                                "_portable": ("1.0-2.0/(R_Exp(2.0*t)+1.0)", tanh_portable)}}[nom]
        h = zz                                                                            # ce que fait la bibliotheque Python
        for c in range(len(w)):
            h = h @ w[c] + b[c]
            if c < len(w) - 1:
                h = np.tanh(h) if nom == "reseau_tanh" else np.maximum(h, 0)
        biblio = h.ravel()
        for suffixe, (mq, act) in acts.items():
            donnees = (f"const int R_NV={NV},R_NC={tailles.size - 1};\n" + tableau("int", "R_tailles", tailles)
                       + tableau("double", "R_moyenne", moyenne, nombre) + tableau("double", "R_echelle", echelle, nombre)
                       + tableau("double", "R_poids", poids, nombre) + tableau("double", "R_biais", biais, nombre)
                       + code_fonctions_portables("R"))
            lus, c, p = mt5.faire(f"q6_{nom}{suffixe}"[:40], donnees + PROGRAMME.replace("@ACTIVATION@", mq), {"vecteurs": np.concatenate([x, dur])},
                                  {"scores": np.float64}, travail)
            t3 = lus["scores"].reshape(3, N + N_LIMITES)
            s, pport, pexp = t3[:, :N]

            def boucle(v):
                return logistique(v, moyenne, echelle, poids, biais[0]) if g is None else _reseau(act)(v, moyenne, echelle, tailles, poids, biais)
            jumeau, jumeau_dur = boucle(x), boucle(dur)
            res["build_mt5"] = p["build"]
            res["modeles"][nom + suffixe] = {
                "poids": int(poids.size + biais.size), "us_par_prediction": mt5.valeur(p, "us"),
                "score_boucle_numba": mt5.comparer(jumeau, s), "score_bibliotheque": mt5.comparer(biblio, s),
                "probabilite_portable": mt5.comparer(probabilite(jumeau, 1.0), pport),
                "score_boucle_numba_entrees_limites": mt5.comparer(jumeau_dur, t3[0, N:]) | {
                    "scores_non_finis": int((~np.isfinite(jumeau_dur)).sum())},
                "probabilite_portable_entrees_limites": mt5.comparer(probabilite(jumeau_dur, 1.0), t3[1, N:]),
                "probabilite_numpy_contre_MathExp": mt5.comparer(1.0 / (1.0 + np.exp(-s)), pexp),
                "decisions_score_positif_changees_bibliotheque": int(((biblio > 0) != (s > 0)).sum())}
    return res
