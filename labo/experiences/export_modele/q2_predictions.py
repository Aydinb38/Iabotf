"""Questions 1 et 2 : le modele ecrit en MQL5 rend-il au bit pres le score et la probabilite de LightGBM ?"""
from __future__ import annotations

from pathlib import Path

import lightgbm as lgb
import numpy as np

from . import exporter, modeles, mt5
from .fonctions_portables import probabilite

PROGRAMME = """
//@MODELE@
double OnTester()
  {
   double x[],s[],v[];
   if(!Lire("export_vecteurs.bin",x)) return(-1);
   const int nv=TAB_NB_VARIABLES,n=ArraySize(x)/nv;
   ArrayResize(v,nv);
   ArrayResize(s,5*n);
   for(int i=0;i<n;i++)
     {
      ArrayCopy(v,x,0,i*nv,nv);
      s[i]=TAB_Score(v);
      s[n+i]=SI_Score(v);
      s[2*n+i]=PROBA_MATHEXP;
      s[3*n+i]=PROBA_PORTABLE;
      s[4*n+i]=(double)(float)s[i];
     }
   if(!Ecrire("export_scores.bin",s)) return(-1);
   Print("EXPORT vecteurs=",n);
   return(n);
  }
"""


def programme(m: exporter.Modele) -> str:
    c = m.classes
    moyenne = f"/{m.moyenne}.0" if m.moyenne else ""
    p = PROGRAMME.replace("PROBA_MATHEXP", f"1.0/(1.0+MathExp({exporter.nombre(-m.sigmoide)}*(s[i]{moyenne})))" if c else "TAB_Prevision(s[i])")
    p = p.replace("PROBA_PORTABLE", "TAB_Probabilite(s[i])" if c else "SI_Prevision(s[n+i])")
    return exporter.assembler(p, exporter.ecrire(m, "tableaux", "TAB") + exporter.ecrire(m, "si_sinon", "SI"))


def decisions(python: np.ndarray, mql5: np.ndarray, seuils) -> int:
    """Nombre de decisions « valeur >= seuil » qui changent, sur tous les seuils donnes."""
    return int(sum(((python >= s) != (mql5 >= s)).sum() for s in seuils))


def essai(nom: str, travail: Path, n: int) -> dict:
    reglages, arbres, categories = modeles.MODELES[nom]
    fichier = travail / f"modele_{nom}.txt"
    booster = modeles.entrainer(fichier, reglages, arbres, categories)
    m = exporter.lire(fichier)
    x, compte = modeles.vecteurs(np.random.default_rng(modeles.GRAINE + 1), m, n)
    brut = booster.predict(x, raw_score=True, num_threads=1)
    lus, c, p = mt5.faire(f"q2_{nom}", programme(m), {"vecteurs": x}, {"scores": np.float64}, travail)
    tab, si, pexp, pport, _ = lus["scores"].reshape(5, n)
    res = {"modele": {"reglages": {k: v for k, v in reglages.items()}, "arbres": m.nb_arbres, "feuilles": int(m.feuille.size),
                      "noeuds_categoriels": int((m.regle & 1).sum()),
                      "noeuds_qui_connaissent_les_absents": int((((m.regle >> 2) & 3) > 0).sum())},
           "entrees": compte, "compilation": {k: c[k] for k in ("resultat", "duree_s", "source_octets", "ex5_octets")},
           "build_mt5": p["build"],
           "score_brut_tableaux": mt5.comparer(brut, tab), "score_brut_si_sinon": mt5.comparer(brut, si)}
    if m.classes:
        proba = booster.predict(x, num_threads=1)
        res["probabilite_lightgbm_contre_MathExp"] = mt5.comparer(proba, pexp)
        res["probabilite_portable_python_contre_mql5"] = mt5.comparer(probabilite(brut / m.moyenne if m.moyenne else brut, m.sigmoide), pport)
        res["probabilite_lightgbm_contre_portable"] = mt5.comparer(proba, pport)
        seuils = np.unique(proba)[:: max(1, np.unique(proba).size // 2000)]
        res["decisions_proba"] = {"seuils_essayes": int(seuils.size), "seuils": "des probabilites sorties du modele lui-meme (pire cas)",
                                  "decisions_changees_avec_MathExp": decisions(proba, pexp, seuils)}
        res["decisions_score_brut"] = {"seuils_essayes": int(seuils.size), "decisions_changees": decisions(brut, tab, np.unique(brut)[:: max(1, np.unique(brut).size // 2000)])}
    else:
        res["prevision"] = mt5.comparer(booster.predict(x, num_threads=1), pexp)
    # l'ordre d'addition des arbres : le meme modele, arbres additionnes a l'envers
    if nom == "regression":
        f = booster.predict(x[:20000], pred_leaf=True, num_threads=1)
        tailles = np.array([t["num_leaves"] for t in booster.dump_model()["tree_info"]])
        depart = np.concatenate([[0], np.cumsum(tailles)[:-1]])
        v = m.feuille[f + depart]
        endroit, envers = np.zeros(v.shape[0]), np.zeros(v.shape[0])
        for a in range(v.shape[1]):
            endroit += v[:, a]
        for a in range(v.shape[1] - 1, -1, -1):
            envers += v[:, a]
        res["ordre_des_arbres"] = {"meme_ordre": mt5.comparer(brut[:20000], endroit), "ordre_inverse": mt5.comparer(brut[:20000], envers),
                                   "numpy_sum": mt5.comparer(brut[:20000], v.sum(axis=1))}
    return res


# Contre-epreuve : une regle changee a la fois dans le code MQL5 ; la comparaison doit voir des differences.
REGLES_CHANGEES = {
    "classes": [("inferieur strict au lieu de inferieur ou egal", "a_gauche=(v<=", "a_gauche=(v<"),
                ("l'entree infinie n'est pas ramenee au plus grand nombre", "(v>DBL_MAX) ? DBL_MAX : v", "v"),
                ("une valeur manquante va toujours a droite", "a_gauche=((r&2)!=0)", "a_gauche=false")],
    "zero_absent": [("les nombres minuscules ne valent pas zero", f"(v>=-{exporter.ZERO!r} && v<={exporter.ZERO!r}) ? 0.0 : ", ""),
                    ("zero n'est pas une valeur manquante", "(absent==1 && v==0.0)", "false")],
    "sans_absent": [("une valeur manquante ne vaut pas zero", "v=0.0; vide=false;", "")],
    "categories": [("le nombre est coupe vers le bas et non vers zero", "const int c=(int)v;", "const int c=(int)MathFloor(v);"),
                   ("les arbres sont additionnes a l'envers", "score+=T_feuille[~n];", "@ENVERS@")],
}


def contre_epreuve(nom: str, travail: Path, n: int) -> dict:
    m = exporter.lire(travail / f"modele_{nom}.txt")
    x, _ = modeles.vecteurs(np.random.default_rng(modeles.GRAINE + 1), m, n)
    brut = lgb.Booster(model_file=str(travail / f"modele_{nom}.txt")).predict(x, raw_score=True, num_threads=1)
    morceaux, regles = "", REGLES_CHANGEES[nom]
    for k, (_, ancien, nouveau) in enumerate(regles):
        s = exporter.ecrire(m, "tableaux", "T")
        if s.count(ancien) != 1:
            raise mt5.Echec(f"contre-epreuve {nom} : « {ancien} » trouve {s.count(ancien)} fois")
        if nouveau == "@ENVERS@":
            s = s.replace("for(int a=0;a<", "for(int a=T_ARBRES-1;a>=0;a--) //").replace("score=0.0;", f"score=0.0; const int T_ARBRES={m.nb_arbres};")
        else:
            s = s.replace(ancien, nouveau)
        morceaux += s.replace("T_", f"T{k}_")
    corps = morceaux + ("double OnTester()\n  {\n   double x[],s[],v[];\n   if(!Lire(\"export_vecteurs.bin\",x)) return(-1);\n"
                        f"   const int nv={m.nb_variables},n=ArraySize(x)/nv;\n   ArrayResize(v,nv);\n   ArrayResize(s,{len(regles)}*n);\n"
                        "   for(int i=0;i<n;i++)\n     {\n      ArrayCopy(v,x,0,i*nv,nv);\n"
                        + "".join(f"      s[{k}*n+i]=T{k}_Score(v);\n" for k in range(len(regles)))
                        + "     }\n   if(!Ecrire(\"export_scores.bin\",s)) return(-1);\n   Print(\"EXPORT fini=1\");\n   return(1);\n  }\n")
    lus, _, _ = mt5.faire(f"q2c_{nom}", corps, {"vecteurs": x}, {"scores": np.float64}, travail)
    s = lus["scores"].reshape(len(regles), n)
    return {regle[0]: {"vecteurs_differents": mt5.comparer(brut, s[k])["differentes"]} for k, regle in enumerate(regles)}


def lancer(travail: Path, n: int = 240_000) -> dict:
    res = {"graine": modeles.GRAINE, "modeles": {k: essai(k, travail, n) for k in modeles.MODELES}}
    res["contre_epreuve_une_regle_changee"] = {k: contre_epreuve(k, travail, n) for k in REGLES_CHANGEES}
    return res
