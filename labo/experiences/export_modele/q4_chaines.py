"""Question 4 : calculs en chaine (moyenne, ecart-type, moyenne exponentielle, somme, extremes glissants), 100 000 valeurs.

Les fonctions numba ci-dessous et le programme MQL5 sont la MEME suite d'operations, ecrite dans le meme ordre.
Tant que la fenetre n'est pas pleine, le resultat vaut 0 des deux cotes.
numba est regle comme MQL5 pour la division par zero (error_model="numpy" : infini ou NaN, pas d'exception)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

from . import mt5

GRAINE = 20261224
N = 100_000
FENETRES = (20, 200)
FENETRES_DURES = (2, 20)     # pour la serie difficile (trous, infinis, zeros)
TOURS = 10                   # moyenne exponentielle recalculee : sur TOURS fois la fenetre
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


def _expo_fenetre(x, w, r):
    k = 2.0 / (w + 1.0)
    n = TOURS * w
    for i in range(n - 1, x.size):
        e = x[i - n + 1]
        for j in range(i - n + 2, i + 1):
            e += k * (x[j] - e)
        r[i] = e


def _variation(x, w, r):
    for i in range(w - 1, x.size):
        r[i] = (x[i] - x[i - w + 1]) / x[i - w + 1]


CALCULS = {"moyenne": _moyenne, "moyenne_glissante": _moyenne_glissante, "ecart_type": _ecart_type,
           "ecart_type_carres": _ecart_type_carres, "expo": _expo, "expo_deux_produits": _expo_deux_produits,
           "cumul": _cumul, "plus_haut": _plus_haut, "plus_bas": _plus_bas, "score_z": _score_z,
           "expo_fenetre": _expo_fenetre, "variation": _variation}
NUMBA = {k: njit(f, error_model="numpy") for k, f in CALCULS.items()}
RAPIDE = {k: njit(f, fastmath=True, error_model="numpy") for k, f in CALCULS.items()}
PAR_DEFAUT = {k: njit(f) for k, f in CALCULS.items()}          # division par zero : ce reglage leve une exception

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
void expo_fenetre(const int w,double &r[])
  {
   const double k=2.0/(w+1.0); const int n=@TOURS@*w;
   for(int i=n-1;i<ArraySize(x);i++)
     { double e=x[i-n+1]; for(int j=i-n+2;j<=i;j++) e+=k*(x[j]-e); r[i]=e; }
  }
void variation(const int w,double &r[])
  {
   for(int i=w-1;i<ArraySize(x);i++) r[i]=(x[i]-x[i-w+1])/x[i-w+1];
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


def serie_difficile() -> np.ndarray:
    """Zeros des deux signes, plus et moins un ; dans la deuxieme moitie, aussi des trous (NaN) et des infinis."""
    r = np.random.default_rng(GRAINE + 1)
    x = r.choice([0.0, -0.0, 1.0, -1.0], N)
    m = N // 2
    x[m:] = np.where(r.random(N - m) < 0.5, x[m:], np.round(r.standard_normal(N - m) * 100, 2))
    trous = np.flatnonzero(r.random(N) < 0.002)
    trous = trous[trous >= m]
    x[trous] = r.choice([np.nan, np.inf, -np.inf], trous.size)
    return x


def _glisse(x, w, f):
    r = np.zeros(x.size)
    r[w - 1:] = f(np.lib.stride_tricks.sliding_window_view(x, w))
    return r


@njit(error_model="numpy")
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
    v = TOURS * w if nom == "expo_fenetre" else w                    # valeurs necessaires avant le premier resultat
    d = np.flatnonzero(a[DEPART + v:] != b[v:])
    return {"comparees": int(N - DEPART - v), "differentes": int(d.size), "derniere_difference_apres_n_valeurs": int(d[-1] + v) if d.size else 0}


# --- mise en route de la moyenne exponentielle : deux departs differents finissent-ils par donner les memes bits ? ---
DEPARTS, SUITE = 400, 60     # nombre de departs tires au sort par cas ; on suit chacun pendant SUITE fenetres


@njit(error_model="numpy")
def _rejoint(x, longue, w, d, suite, apres):
    """(dernier rang apres le depart d ou les bits different, decisions x > moyenne changees au-dela de `apres` valeurs)"""
    k = 2.0 / (w + 1.0)
    e = x[d]
    dernier = change = 0
    for m in range(1, suite + 1):
        e += k * (x[d + m] - e)
        if e != longue[d + m]:
            dernier = m
            if m > apres and (x[d + m] > e) != (x[d + m] > longue[d + m]):
                change += 1
    return dernier, change


def mise_en_route() -> dict:
    r = np.random.default_rng(GRAINE + 2)
    n = 600_000
    pas = r.standard_normal(n)
    series_longues = {
        "prix a deux decimales": np.round(20000 + np.cumsum(pas) * 2, 2),
        "prix calme (bouge une fois sur 50)": np.round(20000 + np.cumsum(np.where(r.random(n) < 0.02, np.sign(pas), 0)), 2),
        "prix avec longs arrets": np.round(20000 + np.cumsum(np.where((np.arange(n) // 20000) % 2 == 0, pas, 0)), 2),
        "rendements": pas * 1e-4}
    res = {"departs_par_cas": DEPARTS, "suivis_pendant_n_fenetres": SUITE, "cas": {}}
    for nom, x in series_longues.items():
        for w in (5, 20, 200, 1000):
            longue = np.zeros(n)
            NUMBA["expo"](x, w, longue)
            v = [_rejoint(x, longue, w, int(d), SUITE * w, 30 * w) for d in r.integers(1000, n - SUITE * w - 10, DEPARTS)]
            f = np.array([a for a, _ in v]) / w
            res["cas"][f"{nom}, fenetre {w}"] = {
                "memes_bits_apres_n_fenetres_mediane": round(float(np.median(f)), 1), "memes_bits_apres_n_fenetres_max": round(float(f.max()), 1),
                "departs_encore_differents_apres_30_fenetres": int((f > 30).sum()),
                "decisions_changees_apres_30_fenetres": int(sum(c for _, c in v))}
    return res


def division_par_zero(x: np.ndarray) -> dict:
    """numba avec ses reglages par defaut, sur une serie qui contient des zeros : quels calculs levent une exception ?"""
    res = {}
    for k, f in PAR_DEFAUT.items():
        try:
            f(x, 2, np.zeros(N))
            res[k] = "finit"
        except ZeroDivisionError:
            res[k] = "leve ZeroDivisionError"
    return res


def lancer(travail: Path) -> dict:
    noms = list(CALCULS)
    tous = noms + ["vecteur_moyenne", "vecteur_ecart_type"]
    res = {"valeurs": N, "fenetres": list(FENETRES), "fenetres_serie_difficile": list(FENETRES_DURES), "graine": GRAINE, "series": {}}
    for nom_serie, x in (series() | {"difficile": serie_difficile()}).items():
        dure = nom_serie == "difficile"
        fenetres = FENETRES_DURES if dure else FENETRES
        prog = PROGRAMME.replace("@TOURS@", str(TOURS)).replace("@CALCULS@", ",".join(tous)).replace("@FENETRES@", ",".join(map(str, fenetres)))
        lus, _, p = mt5.faire(f"q4_{nom_serie[:4]}", prog, {"serie": x}, {"chaines": np.float64}, travail)
        res["build_mt5"] = p["build"]
        t = lus["chaines"].reshape(len(fenetres), len(tous), N)
        r = res["series"][nom_serie] = {}
        for iw, w in enumerate(fenetres):
            mq = dict(zip(tous, t[iw]))
            meme = {}
            for k in noms:
                py = np.zeros(N)
                NUMBA[k](x, w, py)
                meme[k] = mt5.comparer(py, mq[k])
            pi = {}
            for k, (ref, v) in ({} if dure else pieges(x, w)).items():
                c = mt5.comparer(v, mq[ref])
                c["contre"] = ref
                if ref.startswith(("moyenne", "expo")):
                    c["decisions_x_superieur_a_la_moyenne_changees"] = int(((x > v) != (x > mq[ref]))[w - 1:].sum())
                pi[k] = c
            pi["MQL5 vector.Mean()"] = mt5.comparer(mq["moyenne"], mq["vecteur_moyenne"]) | {"contre": "moyenne"}
            pi["MQL5 vector.Std()"] = mt5.comparer(mq["ecart_type"], mq["vecteur_ecart_type"]) | {"contre": "ecart_type"}
            r[f"fenetre_{w}"] = {"meme_suite_d_operations": meme, "pieges": pi}
            if not dure:
                r[f"fenetre_{w}"]["depart_plus_tard"] = {k: depart_tardif(x, w, k) for k in (
                    "moyenne", "moyenne_glissante", "ecart_type_carres", "expo", "expo_fenetre")}
                fin = np.abs(mq["expo_fenetre"] - mq["expo"])[TOURS * w:]
                r[f"fenetre_{w}"]["expo_fenetre_contre_expo_ecart_max_absolu"] = float(fin.max())
    res["numba_par_defaut_sur_la_serie_difficile"] = division_par_zero(serie_difficile())
    res["mise_en_route_moyenne_exponentielle"] = mise_en_route()
    return res
