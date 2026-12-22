"""Question 4 : calculs en chaine (moyenne, ecart-type, moyenne exponentielle, somme, extremes glissants), 100 000 valeurs.

Les fonctions numba ci-dessous et le programme MQL5 sont la MEME suite d'operations, ecrite dans le meme ordre.
Tant que la fenetre n'est pas pleine, le resultat vaut 0 des deux cotes."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from . import mt5

GRAINE = 20261224
N = 100_000
FENETRES = (20, 200)
DEPART = 50_000              # le robot demarre plus tard que le laboratoire : meme calcul commence ici


def _moyenne(x, w, r):
    for i in range(w - 1, x.size):
        s = 0.0
        for j in range(i - w + 1, i + 1):
            s += x[j]
        r[i] = s / w


def _moyenne_glissante(x, w, r):
    s = 0.0
    for i in range(x.size):
        s += x[i]
        if i >= w:
            s -= x[i - w]
        if i >= w - 1:
            r[i] = s / w


def _ecart_type(x, w, r):
    for i in range(w - 1, x.size):
        s = 0.0
        for j in range(i - w + 1, i + 1):
            s += x[j]
        m = s / w
        c = 0.0
        for j in range(i - w + 1, i + 1):
            c += (x[j] - m) * (x[j] - m)
        r[i] = np.sqrt(c / w)


def _ecart_type_carres(x, w, r):
    s = 0.0
    c = 0.0
    for i in range(x.size):
        s += x[i]
        c += x[i] * x[i]
        if i >= w:
            s -= x[i - w]
            c -= x[i - w] * x[i - w]
        if i >= w - 1:
            v = c / w - (s / w) * (s / w)
            r[i] = np.sqrt(v) if v > 0.0 else 0.0


def _expo(x, w, r):
    k = 2.0 / (w + 1.0)
    e = x[0]
    r[0] = e
    for i in range(1, x.size):
        e += k * (x[i] - e)
        r[i] = e


def _expo_deux_produits(x, w, r):
    k = 2.0 / (w + 1.0)
    e = x[0]
    r[0] = e
    for i in range(1, x.size):
        e = k * x[i] + (1.0 - k) * e
        r[i] = e


def _cumul(x, w, r):
    s = 0.0
    for i in range(x.size):
        s += x[i]
        r[i] = s


def _plus_haut(x, w, r):
    for i in range(w - 1, x.size):
        m = x[i - w + 1]
        for j in range(i - w + 2, i + 1):
            if x[j] > m:
                m = x[j]
        r[i] = m


def _plus_bas(x, w, r):
    for i in range(w - 1, x.size):
        m = x[i - w + 1]
        for j in range(i - w + 2, i + 1):
            if x[j] < m:
                m = x[j]
        r[i] = m


def _score_z(x, w, r):
    for i in range(w - 1, x.size):
        s = 0.0
        for j in range(i - w + 1, i + 1):
            s += x[j]
        m = s / w
        c = 0.0
        for j in range(i - w + 1, i + 1):
            c += (x[j] - m) * (x[j] - m)
        d = np.sqrt(c / w)
        r[i] = (x[i] - m) / d if d > 0.0 else 0.0


CALCULS = {"moyenne": _moyenne, "moyenne_glissante": _moyenne_glissante, "ecart_type": _ecart_type,
           "ecart_type_carres": _ecart_type_carres, "expo": _expo, "expo_deux_produits": _expo_deux_produits,
           "cumul": _cumul, "plus_haut": _plus_haut, "plus_bas": _plus_bas, "score_z": _score_z}
NUMBA = {k: njit(f) for k, f in CALCULS.items()}
RAPIDE = {k: njit(f, fastmath=True) for k, f in CALCULS.items()}

PROGRAMME = r"""
double x[];
void moyenne(const int w,double &r[])
  {
   for(int i=w-1;i<ArraySize(x);i++)
     { double s=0.0; for(int j=i-w+1;j<=i;j++) s+=x[j]; r[i]=s/w; }
  }
void moyenne_glissante(const int w,double &r[])
  {
   double s=0.0;
   for(int i=0;i<ArraySize(x);i++)
     { s+=x[i]; if(i>=w) s-=x[i-w]; if(i>=w-1) r[i]=s/w; }
  }
void ecart_type(const int w,double &r[])
  {
   for(int i=w-1;i<ArraySize(x);i++)
     {
      double s=0.0; for(int j=i-w+1;j<=i;j++) s+=x[j];
      const double m=s/w;
      double c=0.0; for(int j=i-w+1;j<=i;j++) c+=(x[j]-m)*(x[j]-m);
      r[i]=MathSqrt(c/w);
     }
  }
void ecart_type_carres(const int w,double &r[])
  {
   double s=0.0,c=0.0;
   for(int i=0;i<ArraySize(x);i++)
     {
      s+=x[i]; c+=x[i]*x[i];
      if(i>=w) { s-=x[i-w]; c-=x[i-w]*x[i-w]; }
      if(i>=w-1) { const double v=c/w-(s/w)*(s/w); r[i]=(v>0.0) ? MathSqrt(v) : 0.0; }
     }
  }
void expo(const int w,double &r[])
  {
   const double k=2.0/(w+1.0);
   double e=x[0]; r[0]=e;
   for(int i=1;i<ArraySize(x);i++) { e+=k*(x[i]-e); r[i]=e; }
  }
void expo_deux_produits(const int w,double &r[])
  {
   const double k=2.0/(w+1.0);
   double e=x[0]; r[0]=e;
   for(int i=1;i<ArraySize(x);i++) { e=k*x[i]+(1.0-k)*e; r[i]=e; }
  }
void cumul(const int w,double &r[])
  {
   double s=0.0;
   for(int i=0;i<ArraySize(x);i++) { s+=x[i]; r[i]=s; }
  }
void plus_haut(const int w,double &r[])
  {
   for(int i=w-1;i<ArraySize(x);i++)
     { double m=x[i-w+1]; for(int j=i-w+2;j<=i;j++) if(x[j]>m) m=x[j]; r[i]=m; }
  }
void plus_bas(const int w,double &r[])
  {
   for(int i=w-1;i<ArraySize(x);i++)
     { double m=x[i-w+1]; for(int j=i-w+2;j<=i;j++) if(x[j]<m) m=x[j]; r[i]=m; }
  }
void score_z(const int w,double &r[])
  {
   for(int i=w-1;i<ArraySize(x);i++)
     {
      double s=0.0; for(int j=i-w+1;j<=i;j++) s+=x[j];
      const double m=s/w;
      double c=0.0; for(int j=i-w+1;j<=i;j++) c+=(x[j]-m)*(x[j]-m);
      const double d=MathSqrt(c/w);
      r[i]=(d>0.0) ? (x[i]-m)/d : 0.0;
     }
  }
// Fonctions toutes faites de MQL5 sur les vecteurs : pour voir si elles additionnent dans l'ordre
void vecteur_moyenne(const int w,double &r[])
  {
   vector v(w);
   for(int i=w-1;i<ArraySize(x);i++) { for(int j=0;j<w;j++) v[j]=x[i-w+1+j]; r[i]=v.Mean(); }
  }
void vecteur_ecart_type(const int w,double &r[])
  {
   vector v(w);
   for(int i=w-1;i<ArraySize(x);i++) { for(int j=0;j<w;j++) v[j]=x[i-w+1+j]; r[i]=v.Std(); }
  }
typedef void (*Calcul)(const int,double&[]);
double OnTester()
  {
   if(!Lire("export_serie.bin",x)) return(-1);
   const int n=ArraySize(x);
   double tout[],r[];
   ArrayResize(r,n);
   Calcul c[]={@CALCULS@};
   const int w[]={@FENETRES@};
   ArrayResize(tout,n*ArraySize(c)*ArraySize(w));
   int k=0;
   for(int a=0;a<ArraySize(w);a++)
      for(int b=0;b<ArraySize(c);b++)
        { ArrayInitialize(r,0.0); Calcul f=c[b]; f(w[a],r); ArrayCopy(tout,r,n*k,0,n); k++; }
   if(!Ecrire("export_chaines.bin",tout)) return(-1);
   Print("EXPORT series=",k);
   return(1);
  }
"""


def series() -> dict:
    r = np.random.default_rng(GRAINE)
    marche = np.cumsum(r.standard_normal(N))
    return {"prix_a_deux_decimales": np.round(20000 + marche * 2, 2),
            "rendements": r.standard_normal(N) * 1e-4 * np.exp(r.standard_normal(N))}


def _glisse(x, w, f):
    r = np.zeros(x.size)
    r[w - 1:] = f(np.lib.stride_tricks.sliding_window_view(x, w))
    return r


@njit
def _numba_mean(x, w, r):
    for i in range(w - 1, x.size):
        r[i] = np.mean(x[i - w + 1:i + 1])


def pieges(x: np.ndarray, w: int) -> dict:
    """Les raccourcis courants de Python : {nom : (calcul de reference, resultat)}."""
    s = pd.Series(x)
    d = lambda v: np.nan_to_num(np.asarray(v, dtype=np.float64)) * (np.arange(N) >= w - 1)  # noqa: E731
    nm = np.zeros(N)
    _numba_mean(x, w, nm)
    p = {"numpy mean sur fenetre": ("moyenne", _glisse(x, w, lambda v: v.mean(axis=1))),
         "numpy mean, une tranche a la fois": ("moyenne", d([x[max(0, i - w + 1):i + 1].mean() for i in range(N)])),
         "numpy sum / w, une tranche a la fois": ("moyenne", d([x[max(0, i - w + 1):i + 1].sum() / w for i in range(N)])),
         "numba np.mean": ("moyenne", nm),
         "pandas rolling mean": ("moyenne", d(s.rolling(w).mean())),
         "pandas rolling mean contre somme glissante": ("moyenne_glissante", d(s.rolling(w).mean())),
         "numpy std sur fenetre": ("ecart_type", _glisse(x, w, lambda v: v.std(axis=1))),
         "pandas rolling std(ddof=0)": ("ecart_type", d(s.rolling(w).std(ddof=0))),
         "pandas ewm(adjust=False)": ("expo", np.asarray(s.ewm(span=w, adjust=False).mean())),
         "pandas ewm(adjust=False) contre deux produits": ("expo_deux_produits", np.asarray(s.ewm(span=w, adjust=False).mean())),
         "numpy cumsum": ("cumul", np.cumsum(x)),
         "moyenne par difference de cumsum": ("moyenne", d((np.cumsum(x) - np.concatenate([np.zeros(w), np.cumsum(x)[:-w]])) / w)),
         "pandas rolling max": ("plus_haut", d(s.rolling(w).max())),
         "pandas rolling min": ("plus_bas", d(s.rolling(w).min()))}
    for k, f in RAPIDE.items():
        r = np.zeros(N)
        f(x, w, r)
        p[f"numba fastmath : {k}"] = (k, r)
    return p


def depart_tardif(x: np.ndarray, w: int, nom: str) -> dict:
    """Le meme calcul commence DEPART valeurs plus tard rend-il un jour les memes bits ?"""
    a, b = np.zeros(N), np.zeros(N - DEPART)
    NUMBA[nom](x, w, a)
    NUMBA[nom](x[DEPART:], w, b)
    d = np.flatnonzero(a[DEPART + w:] != b[w:])
    return {"comparees": int(N - DEPART - w), "differentes": int(d.size), "derniere_difference_apres_n_valeurs": int(d[-1] + w) if d.size else 0}


def lancer(travail: Path) -> dict:
    noms = list(CALCULS)
    prog = PROGRAMME.replace("@CALCULS@", ",".join(noms + ["vecteur_moyenne", "vecteur_ecart_type"])).replace(
        "@FENETRES@", ",".join(map(str, FENETRES)))
    res = {"valeurs": N, "fenetres": list(FENETRES), "graine": GRAINE, "series": {}}
    for nom_serie, x in series().items():
        lus, _, p = mt5.faire(f"q4_{nom_serie[:4]}", prog, {"serie": x}, {"chaines": np.float64}, travail)
        res["build_mt5"] = p["build"]
        t = lus["chaines"].reshape(len(FENETRES), len(noms) + 2, N)
        r = res["series"][nom_serie] = {}
        for iw, w in enumerate(FENETRES):
            mq = dict(zip(noms + ["vecteur_moyenne", "vecteur_ecart_type"], t[iw]))
            meme = {}
            for k in noms:
                py = np.zeros(N)
                NUMBA[k](x, w, py)
                meme[k] = mt5.comparer(py, mq[k])
            pi = {}
            for k, (ref, v) in pieges(x, w).items():
                c = mt5.comparer(v, mq[ref])
                c["contre"] = ref
                if ref.startswith(("moyenne", "expo")):
                    c["decisions_x_superieur_a_la_moyenne_changees"] = int(((x > v) != (x > mq[ref]))[w - 1:].sum())
                pi[k] = c
            pi["MQL5 vector.Mean()"] = mt5.comparer(mq["moyenne"], mq["vecteur_moyenne"]) | {"contre": "moyenne"}
            pi["MQL5 vector.Std()"] = mt5.comparer(mq["ecart_type"], mq["vecteur_ecart_type"]) | {"contre": "ecart_type"}
            r[f"fenetre_{w}"] = {"meme_suite_d_operations": meme, "pieges": pi,
                                 "depart_plus_tard": {k: depart_tardif(x, w, k) for k in ("moyenne", "moyenne_glissante", "ecart_type_carres", "expo")}}
    return res
