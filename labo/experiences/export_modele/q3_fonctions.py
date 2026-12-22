"""Question 3 : chaque operation utile aux indicateurs, comparee entre MQL5 et Python (numpy, numba) au bit pres."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from numba import njit

from . import mt5
from .fonctions_portables import exp_tableau, log_tableau

GRAINE = 20261223
N = 1_050_000
D, F, L = np.float64, np.float32, np.int64
TYPES_MQL5 = {D: "double", F: "float", L: "long"}
SPECIAUX = np.array([0.0, -0.0, np.nan, np.inf, -np.inf, 5e-324, -5e-324, 2.2250738585072014e-308, 1.7976931348623157e308,
                     -1.7976931348623157e308, 0.5, -0.5, 1.5, 2.5, -2.5, 0.49999999999999994, -0.49999999999999994, 1.0, -1.0,
                     4503599627370495.5, 4503599627370497.0, 9007199254740993.0, 1e-35, 0.1, 0.2, 0.3])


def entrees() -> dict:
    """a, b, c : reels de toutes tailles ; e : exposants ; p : positifs ; q : petites puissances ; i, j : entiers ; k : j non nul."""
    r = np.random.default_rng(GRAINE)

    def melange():
        x = r.standard_normal(N) * 10.0 ** r.uniform(-4, 4, N)
        k = N // 5
        with np.errstate(all="ignore"):
            x[:k] = r.integers(0, 2**64, k, dtype=np.uint64).view(np.float64)          # tous les nombres a virgule possibles
        x[k:2 * k] = np.round(r.uniform(15000, 45000, k), 2)                            # prix a deux decimales
        x[2 * k:2 * k + k // 2] = r.integers(-10**6, 10**6, k // 2) + 0.5               # demis exacts
        x[-5000:] = r.choice(SPECIAUX, 5000)
        return x
    d = {"a": melange(), "b": melange(), "c": melange()}
    d["b"], d["c"] = d["b"][r.permutation(N)], d["c"][r.permutation(N)]
    d["e"] = np.where(r.random(N) < 0.5, r.uniform(-750, 712, N), r.standard_normal(N) * 3)
    d["p"] = np.where(r.random(N) < 0.5, np.exp(r.uniform(-700, 700, N)), r.uniform(0.5, 2.0, N))
    d["q"] = np.where(r.random(N) < 0.3, r.integers(-4, 5, N) / 2.0, r.standard_normal(N))
    d["g"] = r.standard_normal(N) * 100                                                 # angles
    d["i"] = np.where(r.random(N) < 0.5, r.integers(-10**6, 10**6, N), r.integers(-2**62, 2**62, N))
    d["j"] = r.integers(-1000, 1000, N)
    d["j"][d["j"] == 0] = 7
    d["d"] = np.where(d["b"] == 0, 3.0, d["b"])                                         # diviseur jamais nul
    d["n"] = np.clip(np.nan_to_num(d["a"]), -2e9, 2e9)                                  # reels qui tiennent dans un entier de 32 bits
    return d


def boucle(expression: str, arguments: str, sortie, fastmath=False):
    """Fonction numba : une boucle simple qui applique l'expression a chaque element."""
    espace = {"np": np, "math": math, "arrondi_c": arrondi_c, "arrondi_demi": arrondi_demi}
    corps = "\n".join(f"        {v}={v}_[t]" for v in arguments)
    exec(f"def f({','.join(v + '_' for v in arguments)}, s):\n    for t in range(s.size):\n{corps}\n        s[t]={expression}\n", espace)
    g = njit(espace["f"], error_model="numpy", fastmath=fastmath)

    def appel(d):
        s = np.empty(N, sortie)
        g(*(d[v] for v in arguments), s)
        return s
    return appel


@njit(error_model="numpy")
def arrondi_c(x):
    """Arrondi au plus proche, demis loin de zero, sans l'erreur de x+0.5 (celui du langage C)."""
    t = math.trunc(x) * 1.0 if abs(x) < 4503599627370496.0 else x
    if abs(x - t) >= 0.5:
        t = t + (1.0 if x > 0 else -1.0)
    return math.copysign(t, x)


@njit(error_model="numpy")
def arrondi_demi(x):
    return np.floor(x + 0.5)


# (nom, expression MQL5, type de sortie, arguments, {maniere Python : fonction des entrees ou expression numba})
def operations() -> list:
    o = []

    def ajoute(nom, mql5, args, sortie=D, numpy=None, **numba):
        o.append((nom, mql5, sortie, args, ({"numpy": numpy} if numpy else {}) | {k: boucle(v, args, sortie) for k, v in numba.items()}))
    ajoute("a + b", "a+b", "ab", numpy=lambda d: d["a"] + d["b"], numba="a+b")
    ajoute("a - b", "a-b", "ab", numpy=lambda d: d["a"] - d["b"], numba="a-b")
    ajoute("a * b", "a*b", "ab", numpy=lambda d: d["a"] * d["b"], numba="a*b")
    ajoute("a / b (b non nul)", "a/d", "ad", numpy=lambda d: d["a"] / d["d"], numba="a/d")
    ajoute("a / b (b peut etre nul)", "a/b", "ab", numpy=lambda d: d["a"] / d["b"], numba="a/b")
    ajoute("a / constante (3 ; 100 ; 0,1)", "a/3.0+a/100.0+a/0.1", "a", numpy=lambda d: d["a"] / 3.0 + d["a"] / 100.0 + d["a"] / 0.1,
           numba="a/3.0+a/100.0+a/0.1")
    ajoute("a * b + c", "a*b+c", "abc", numpy=lambda d: d["a"] * d["b"] + d["c"], numba="a*b+c")
    ajoute("a * b - c * a", "a*b-c*a", "abc", numpy=lambda d: d["a"] * d["b"] - d["c"] * d["a"], numba="a*b-c*a")
    ajoute("(a + b) + c, puis - b", "a+b+c-b", "abc", numpy=lambda d: d["a"] + d["b"] + d["c"] - d["b"], numba="a+b+c-b")
    ajoute("MathSqrt", "MathSqrt(a)", "a", numpy=lambda d: np.sqrt(d["a"]), numba="np.sqrt(a)")
    ajoute("MathAbs", "MathAbs(a)", "a", numpy=lambda d: np.abs(d["a"]), numba="abs(a)")
    ajoute("MathFloor", "MathFloor(a)", "a", numpy=lambda d: np.floor(d["a"]), numba="np.floor(a)")
    ajoute("MathCeil", "MathCeil(a)", "a", numpy=lambda d: np.ceil(d["a"]), numba="np.ceil(a)")
    ajoute("MathRound", "MathRound(a)", "a", numpy=lambda d: np.round(d["a"]), numba="np.rint(a)",
           arrondi_c="arrondi_c(a)", floor_x_plus_demi="arrondi_demi(a)")
    ajoute("MathMod (fmod)", "MathMod(a,d)", "ad", numpy=lambda d: np.fmod(d["a"], d["d"]), numba="np.fmod(a,d)",
           python_modulo="a%d")
    ajoute("MathMin", "MathMin(a,b)", "ab", numpy=lambda d: np.minimum(d["a"], d["b"]), numba="min(a,b)", comparaison="a if a<b else b")
    ajoute("MathMax", "MathMax(a,b)", "ab", numpy=lambda d: np.maximum(d["a"], d["b"]), numba="max(a,b)", comparaison="a if a>b else b")
    ajoute("min ecrit a la main : (a<b) ? a : b", "(a<b) ? a : b", "ab", numba="a if a<b else b")
    ajoute("max ecrit a la main : (a>b) ? a : b", "(a>b) ? a : b", "ab", numba="a if a>b else b")
    ajoute("comparaisons (<, <=, ==, !=)", "(double)((a<b)+2*(a<=b)+4*(a==b)+8*(a!=b)+16*(a!=a))", "ab",
           numba="(a<b)+2.0*(a<=b)+4.0*(a==b)+8.0*(a!=b)+16.0*(a!=a)")
    ajoute("MathExp", "MathExp(e)", "e", numpy=lambda d: np.exp(d["e"]), numba="math.exp(e)")
    ajoute("MathLog", "MathLog(p)", "p", numpy=lambda d: np.log(d["p"]), numba="math.log(p)")
    ajoute("MathLog10", "MathLog10(p)", "p", numpy=lambda d: np.log10(d["p"]), numba="math.log10(p)")
    ajoute("MathPow", "MathPow(p,q)", "pq", numpy=lambda d: np.power(d["p"], d["q"]), numba="p**q")
    ajoute("MathPow(a, parametre reel valant 2)", "MathPow(a,InpDeux)", "a", numba="a*a")
    ajoute("MathPow(a, parametre entier valant 2)", "MathPow(a,InpDeuxEntier)", "a", numba="a*a")
    ajoute("MathPow(a,2), 2 en toutes lettres", "MathPow(a,2.0)", "a", numpy=lambda d: d["a"] ** 2, numba="a*a")
    ajoute("MathTanh", "MathTanh(q)", "q", numpy=lambda d: np.tanh(d["q"]), numba="math.tanh(q)")
    ajoute("MathSin", "MathSin(g)", "g", numpy=lambda d: np.sin(d["g"]), numba="math.sin(g)")
    ajoute("MathCos", "MathCos(g)", "g", numpy=lambda d: np.cos(d["g"]), numba="math.cos(g)")
    ajoute("MathArctan", "MathArctan(q)", "q", numpy=lambda d: np.arctan(d["q"]), numba="math.atan(q)")
    ajoute("NormalizeDouble(x,2)", "NormalizeDouble(n,2)", "n", numpy=lambda d: np.round(d["n"], 2),
           arrondi_c_sur_x_fois_100="arrondi_c(n*100.0)/100.0")
    o.append(("exponentielle portable (FonctionsPortables)", "F_Exp(e)", D, "e", {"jumeau_python": lambda d: exp_tableau(d["e"])}))
    o.append(("logarithme portable (FonctionsPortables)", "F_Log(p)", D, "p", {"jumeau_python": lambda d: log_tableau(d["p"])}))
    o.append(("logarithme portable, tous les nombres", "F_Log(a)", D, "a", {"jumeau_python": lambda d: log_tableau(d["a"])}))
    # float contre double
    f32 = lambda d, v: d[v].astype(F)  # noqa: E731
    ajoute("(float)a", "(float)a", "a", F, numpy=lambda d: f32(d, "a"), numba="np.float32(a)")
    ajoute("float + float", "(float)a+(float)b", "ab", F, numpy=lambda d: f32(d, "a") + f32(d, "b"), numba="np.float32(a)+np.float32(b)")
    ajoute("float * float", "(float)a*(float)b", "ab", F, numpy=lambda d: f32(d, "a") * f32(d, "b"), numba="np.float32(a)*np.float32(b)")
    ajoute("float / float", "(float)n/(float)j", "nj", F, numpy=lambda d: f32(d, "n") / f32(d, "j"), numba="np.float32(n)/np.float32(j)")
    ajoute("float * double", "(float)a*b", "ab", numpy=lambda d: f32(d, "a").astype(D) * d["b"], numba="np.float64(np.float32(a))*b")
    o.append(("MathSqrt(float)", "(double)MathSqrt((float)MathAbs(n))", D, "n",
              {"racine_calculee_en_double": lambda d: np.sqrt(np.abs(f32(d, "n")).astype(D)),
               "racine_calculee_en_float": lambda d: np.sqrt(np.abs(f32(d, "n"))).astype(D)}))
    o.append(("MathSqrt((double)float)", "MathSqrt((double)(float)MathAbs(n))", D, "n",
              {"numpy": lambda d: np.sqrt(np.abs(f32(d, "n")).astype(D))}))
    # entiers
    ajoute("entier vers reel : (double)i", "(double)i", "i", numpy=lambda d: d["i"].astype(D), numba="float(i)")
    ajoute("reel vers entier : (int)n", "(long)(int)n", "n", L, numpy=lambda d: d["n"].astype(np.int32).astype(L), numba="int(n)")
    ajoute("reel vers entier : (long)n", "(long)n", "n", L, numpy=lambda d: d["n"].astype(L), numba="int(n)")
    ajoute("reel hors bornes ou NaN vers entier : (int)a", "(long)(int)a", "a", L, numpy=lambda d: d["a"].astype(np.int32).astype(L))
    ajoute("reel hors bornes ou NaN vers entier : (long)a", "(long)a", "a", L, numpy=lambda d: d["a"].astype(L))
    ajoute("entier / entier", "i/j", "ij", L, numpy=lambda d: d["i"] // d["j"],
           vers_zero="(abs(i)//abs(j))*(1 if (i<0)==(j<0) else -1)")
    ajoute("entier % entier", "i%j", "ij", L, numpy=lambda d: d["i"] % d["j"], fmod_entier="(abs(i)%abs(j))*(1 if i>=0 else -1)")
    return o


# Les egalites sur lesquelles s'appuient les regles du rapport : {operation : manieres Python qui doivent donner 0 difference}.
# essais.attendus les juge une par une ; une mesure absente compte comme non tenue.
_DEUX = ("numpy", "numba")
SURES = {k: _DEUX for k in (
    "a + b", "a - b", "a * b", "a / b (b non nul)", "a / b (b peut etre nul)", "a / constante (3 ; 100 ; 0,1)", "a * b + c",
    "a * b - c * a", "(a + b) + c, puis - b", "MathSqrt", "MathAbs", "MathFloor", "MathCeil", "MathMod (fmod)",
    "MathPow(a,2), 2 en toutes lettres", "(float)a", "float + float", "float * float", "float / float", "float * double",
    "entier vers reel : (double)i", "reel vers entier : (int)n", "reel vers entier : (long)n")} | {
    "min ecrit a la main : (a<b) ? a : b": ("numba",), "max ecrit a la main : (a>b) ? a : b": ("numba",),
    "comparaisons (<, <=, ==, !=)": ("numba",), "MathRound": ("arrondi_c",), "MathMin": ("comparaison",), "MathMax": ("comparaison",),
    "entier / entier": ("vers_zero",), "entier % entier": ("fmod_entier",),
    "MathSqrt(float)": ("racine_calculee_en_float",), "MathSqrt((double)float)": ("numpy",),
    "exponentielle portable (FonctionsPortables)": ("jumeau_python",), "logarithme portable (FonctionsPortables)": ("jumeau_python",),
    "logarithme portable, tous les nombres": ("jumeau_python",)}
# Ce que font les cas speciaux : True = le programme MQL5 s'arrete
ARRETS = {"reel / 0.0": False, "0.0 / 0.0": False, "MathMod(1,0)": False, "MathLog(0)": False, "MathLog(-1)": False, "MathSqrt(-1)": False,
          "MathExp(1000)": False, "1e308*10": False, "entier / 0": True, "entier % 0": True}


# Ce qui arrete le programme ou rend une valeur speciale : chaque cas dans son propre passage s'il est mortel
CAS = [("reel / 0.0", "g_un/g_zero"), ("0.0 / 0.0", "g_zero/g_zero"), ("MathMod(1,0)", "MathMod(g_un,g_zero)"),
       ("MathLog(0)", "MathLog(g_zero)"), ("MathLog(-1)", "MathLog(-g_un)"), ("MathSqrt(-1)", "MathSqrt(-g_un)"),
       ("MathExp(1000)", "MathExp(1000.0*g_un)"), ("1e308*10", "1e308*g_un*10.0"), ("entier / 0", "(double)(g_i/g_i0)"),
       ("entier % 0", "(double)(g_i%g_i0)")]


def _programme(ops: list, prem: int) -> str:
    noms = sorted({v for x in ops for v in x[3]})
    s = Path(__file__).with_name("FonctionsPortables.mqh").read_text(encoding="ascii").replace("PREFIXE_", "F_")
    s += "input double InpDeux=2.0;\ninput int InpDeuxEntier=2;\n"
    s += "".join(f"{'long' if v in 'ij' else 'double'} g_{v}[];\n" for v in noms)
    for k, (_, expr, sortie, args, _) in enumerate(ops):
        locaux = " ".join(f"const {'long' if v in 'ij' else 'double'} {v}=g_{v}[t];" for v in args)
        s += (f"bool Op{k}()\n  {{\n   {TYPES_MQL5[sortie]} r[]; const int m=ArraySize(g_{args[0]}); ArrayResize(r,m);\n"
              f"   for(int t=0;t<m;t++) {{ {locaux} r[t]=({TYPES_MQL5[sortie]})({expr}); }}\n"
              f"   return(Ecrire(\"export_op{prem + k}.bin\",r));\n  }}\n")
    lit = "".join(f"   if(!Lire(\"export_{v}.bin\",g_{v})) return(-1);\n" for v in noms)
    fait = "".join(f"   if(!Op{k}()) return(-1);\n" for k in range(len(ops)))
    return s + f"double OnTester()\n  {{\n{lit}{fait}   Print(\"EXPORT fait={len(ops)}\");\n   return(1);\n  }}\n"


def cas_speciaux(travail: Path) -> dict:
    """Chaque cas est lance seul : une erreur critique arrete le programme MQL5 et ne doit pas cacher les autres."""
    res = {}
    for k, (nom, expr) in enumerate(CAS):
        corps = ("input double InpUn=1.0;\ndouble g_un=0,g_zero=0; int g_i=7,g_i0=0;\ndouble OnTester()\n  {\n"
                 f"   g_un=InpUn; g_zero=InpUn-1.0; g_i0=(int)g_zero;\n   Print(\"EXPORT avant=1\");\n   const double v={expr};\n"
                 "   Print(\"EXPORT apres=1 valeur \",DoubleToString(v,3),\" classe=\",EnumToString(MathClassify(v)));\n   return(1);\n  }\n")
        _, _, p = mt5.faire(f"q3_cas{k}", corps, {}, {}, travail, tolerer_critique=True)
        suite = [x for x in p["lignes"] if "apres=1" in x]
        res[nom] = {"programme_arrete": not suite, "message": (p["critique"] or [None])[0] if not suite else suite[0].split("valeur ")[1]}
    return res


def lancer(travail: Path, par_passage: int = 15) -> dict:
    d, ops = entrees(), operations()
    res = {"valeurs_par_operation": N, "graine": GRAINE, "operations": {}}
    with np.errstate(all="ignore"):
        for prem in range(0, len(ops), par_passage):
            lot = ops[prem:prem + par_passage]
            noms = sorted({v for x in lot for v in x[3]})
            lus, c, p = mt5.faire(f"q3_lot{prem}", _programme(lot, prem), {v: d[v] for v in noms},
                                  {f"op{prem + k}": x[2] for k, x in enumerate(lot)}, travail)
            res["build_mt5"] = p["build"]
            for k, (nom, expr, _, _, manieres) in enumerate(lot):
                res["operations"][nom] = {"mql5": expr, **{m: mt5.comparer(f(d), lus[f"op{prem + k}"]) for m, f in manieres.items()}}
    res["cas_speciaux"] = cas_speciaux(travail)
    return res
