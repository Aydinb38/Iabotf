"""Outils communs aux questions : entrees d'essai, programme MQL5 d'essai, contre-epreuve."""
from __future__ import annotations

import re
import time
from pathlib import Path

import numpy as np

from ..export_modele import mt5
from .boucles import PLUS_GRAND
from .exportateur import Modele, bibliotheque, ecrire_normalisation

GRAINE = 20270101
BORNE = 8.0                  # entrees normalisees coupees entre -8 et +8 dans les essais (un reglage ordinaire, a choisir a l'etape 4)
LIMITES = np.array([0.0, -0.0, np.nan, np.inf, -np.inf, 5e-324, -5e-324, 2.2250738585072014e-308, 1e-300, -1e-300, 1e-35, 1e300, -1e300,
                    PLUS_GRAND, -PLUS_GRAND, 1.0, -1.0, 0.5, 1e18, -1e18])
FINIES = LIMITES[np.isfinite(LIMITES)]
PETITES = FINIES[np.abs(FINIES) <= 1.0]
GRANDES = np.array([1e6, -1e6, 1e18, -1e18, 1e100, -1e100])
REPRISES = []                # passages refaits apres un blocage de MT5 (essais.py les ecrit dans le resultat de la question)


def faire(nom: str, *a, **k):
    """mt5.faire, avec UN nouvel essai si MT5 s'est bloque (terminal arrete par le delai), et seulement dans ce cas. C'est dit et note."""
    for essai in (1, 2):
        cause = None
        try:
            r = mt5.faire(nom, *a, **k)
            if r[2]["code"] == 0:
                return r
            cause = mt5.Echec(f"execution de {nom} : {r[2]}")
            if not _bloque(cause):                               # tolerer_critique : l'appelant juge lui-meme
                return r
        except mt5.Echec as e:
            cause = e
        if essai == 2 or not _bloque(cause):
            raise cause
        REPRISES.append(nom)
        print(f"   ATTENTION : MT5 bloque pendant {nom} (arrete par le delai) ; passage refait une fois", flush=True)


def _bloque(e: Exception) -> bool:
    return re.search(r"pas fini en \d+ s", str(e)) is not None


def constat(attendu, obtenu) -> dict:
    """Une egalite jugee entre deux listes de nombres."""
    return mt5.comparer(np.asarray(attendu, np.float64).ravel(), np.asarray(obtenu, np.float64).ravel())


def allure(rng, F: int) -> tuple:
    """Echelle et decalage de chaque variable : les memes pour l'entrainement et pour l'essai."""
    return 10.0 ** rng.uniform(-4, 4, F), rng.uniform(-5, 5, F)


def entrees(rng, n: int, F: int, limites: float = 0.03, forme: tuple | None = None) -> np.ndarray:
    """n lignes de F variables d'echelles tres differentes (`forme` = allure). Un tiers sans cas limite, un tiers avec une part `limites` de cas limites, un tiers
    avec dix fois plus (au plus une valeur sur deux)."""
    echelle, decalage = forme or allure(rng, F)
    x = (rng.standard_normal((n, F)) + decalage) * echelle
    part = np.array([0.0, limites, min(10 * limites, 0.5)])[np.arange(n) * 3 // n]
    cases = rng.random((n, F)) < part[:, None]
    x[cases] = rng.choice(LIMITES, int(cases.sum()))
    return x


def repartir(x: np.ndarray, n: int) -> np.ndarray:
    """n lignes prises regulierement dans toute la serie : les trois tiers (0, 3 et 30 % de cas limites) y sont a parts egales."""
    return x[np.arange(n) * len(x) // n]


def entrees_fortes(rng, n: int, F: int) -> np.ndarray:
    """Lignes finies pour le reseau SANS normalisation, moins violentes que les valeurs de FINIES : ordre de grandeur propre a chaque ligne (de
    0.001 a 1 000), 30 % de zeros et de nombres minuscules, et une ligne sur deux avec 5 % de valeurs de 1e6 a 1e100."""
    x = rng.standard_normal((n, F)) * 10.0 ** rng.uniform(-3, 3, (n, 1))
    cases = rng.random((n, F)) < 0.3
    x[cases] = rng.choice(PETITES, int(cases.sum()))
    cases = rng.random((n, F)) < 0.05
    cases[::2] = False
    x[cases] = rng.choice(GRANDES, int(cases.sum()))
    return x


def _finis(labo: np.ndarray) -> dict:
    fini = np.isfinite(labo)
    return {"scores_finis_distincts": int(np.unique(labo[fini]).size), "scores_non_finis": int((~fini).sum())}


PROGRAMME = """
double Travail_Un(const double &x[],const long debut,double &z[],const int act)
  {
   P_Entrees(x,(int)debut,z);
   return(@APPEL@);
  }
double OnTester()
  {
   double x[],s[],z[],gros[],seul[],bidon=0.0;
   if(!Lire("export_vecteurs.bin",x)) return(-1);
   ArrayResize(z,@TAILLE_Z@);
   ArrayResize(s,@NB_ACT@*@N@+@BRUTS@*@NB_ACT@);
   ArrayResize(gros,8388608);
   ArrayInitialize(gros,1.0);
   ArrayResize(seul,31);
   string texte="EXPORT";
   for(int q=0;q<@NB_ACT@;q++)
     {
      const int act=@ACTS@;
      ulong t0=GetMicrosecondCount();
      for(int i=0;i<@N@;i++) s[q*@N@+i]=Travail_Un(x,(long)i*@PAS@,z,act);
      texte+=" us_boucle_"+(string)act+"="+DoubleToString((double)(GetMicrosecondCount()-t0)/@N@,4);
      // le robot predit une fois par bougie : la memoire rapide du processeur est videe (lecture de 64 Mo) avant chaque prediction
      for(int k=0;k<31;k++)
        {
         for(int i=0;i<8388608;i+=8) bidon+=gros[i];
         t0=GetMicrosecondCount();
         bidon+=Travail_Un(x,(long)(k%@N@)*@PAS@,z,act);
         seul[k]=(double)(GetMicrosecondCount()-t0);
        }
      ArraySort(seul);
      texte+=" us_isolee_"+(string)act+"="+DoubleToString(seul[15],1);
@BRUT@     }
   if(!Ecrire("export_scores.bin",s)) return(-1);
   Print(texte," bidon=",bidon);
   return(1);
  }
"""
BRUT = """      for(int i=0;i<@BRUTS@;i++) s[@NB_ACT@*@N@+q*@BRUTS@+i]=P_Reseau(x,@N@*@F@+i*@F@,act);
"""


def programme(m: Modele, centre, echelle, n: int, bruts: int = 0, acts=(0,), borne: float = BORNE) -> str:
    d = m.dims
    T, F = (1, d["tailles"][0]) if m.famille == "couches" else (d["T"], d["F"])
    s = bibliotheque() + ecrire_normalisation(centre, echelle, borne, "P", T) + m.ecrire("P") + PROGRAMME.replace("@BRUT@", BRUT if bruts else "")
    choix = str(acts[0]) if len(acts) == 1 else "".join(f"(q=={i}) ? {a} : " for i, a in enumerate(acts[:-1])) + str(acts[-1])
    for k, v in {"APPEL": "P_Reseau(z,0,act)" if m.famille == "couches" else "P_Sequence(z)", "TAILLE_Z": T * F, "NB_ACT": len(acts),
                 "N": n, "BRUTS": bruts, "ACTS": choix, "PAS": F, "F": F}.items():
        s = s.replace(f"@{k}@", str(v))
    return s


def mesurer(nom: str, m: Modele, x: np.ndarray, centre, echelle, n: int, travail: Path, bruts=None, acts=(0,), changer=None, options=()) -> dict:
    """Compile, execute, compare. x : lignes d'entree brutes (sequences : la serie, fenetres decalees d'une ligne) ; bruts : {nom:
    lignes finies donnees au reseau SANS normalisation} (cas extremes de calcul). `changer` = (avant, apres) : contre-epreuve sur le texte MQL5."""
    from .boucles import ACTIVATIONS, normaliser
    bruts = bruts or {}
    nb = sum(map(len, bruts.values()))
    s = programme(m, centre, echelle, n, nb, acts)
    if changer:
        if changer[0] not in s:
            raise ValueError(f"contre-epreuve : « {changer[0]} » introuvable dans le programme")
        s = s.replace(*changer)
    lus, c, p = faire(nom[:40], s, {"vecteurs": x if nb == 0 else np.vstack([x, *bruts.values()])}, {"scores": np.float64}, travail, options=options)
    z = normaliser(x, centre, echelle, BORNE)
    res = {"poids": m.nb_poids, "vecteurs": n, "compilation_s": c.get("duree_s"), "source_octets": c.get("source_octets"), "ex5_octets": c.get("ex5_octets"),
           "memoire_metaeditor_mo": c.get("memoire_metaeditor_mo"), "avertissements": c["avertissements"], "passage_mt5_s": p["duree_s"],
           "build_mt5": p["build"]}
    tout = {}
    for i, a in enumerate(acts):
        m.act = a
        nom_a = ACTIVATIONS[a] if m.famille == "couches" else "score"
        with np.errstate(all="ignore"):
            t0 = time.perf_counter()
            labo = m.scores(z) if m.famille == "couches" else m.scores(z, n)
            duree = time.perf_counter() - t0
            e = {"score": mt5.comparer(labo, lus["scores"][i * n:(i + 1) * n]) | _finis(labo),
                 "us_boucle": mt5.valeur(p, f"us_boucle_{a}"), "us_isolee": mt5.valeur(p, f"us_isolee_{a}"), "us_labo": round(duree / n * 1e6, 3)}
            d = len(acts) * n + i * nb
            for nom_b, b in bruts.items():
                labo = m.scores(b)
                e[nom_b] = mt5.comparer(labo, lus["scores"][d:d + len(b)]) | _finis(labo)
                d += len(b)
        tout[nom_a] = e
    return res | tout
