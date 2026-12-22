"""Question 5 : jusqu'a quelle taille le modele se compile-t-il, et combien de microsecondes coute une prediction ?"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import exporter, modeles, mt5

ARBRES = (100, 500, 2000, 5000)
FEUILLES = (31, 63, 127)
VECTEURS = 2000
MEMOIRE_MAX_MO = 6000        # machine partagee : on n'essaie pas une compilation qui en demanderait sans doute plus

PROGRAMME = """
//@MODELE@
double OnTester()
  {
   double x[],s[],v[],gros[];
   if(!Lire("export_vecteurs.bin",x)) return(-1);
   const int nv=M_NB_VARIABLES,n=ArraySize(x)/nv;
   ArrayResize(v,nv);
   ArrayResize(s,n);
   int tours=0;
   ulong t0=GetMicrosecondCount(),t1=t0;
   while(tours<2 || t1-t0<1000000)
     {
      for(int i=0;i<n;i++) { ArrayCopy(v,x,0,i*nv,nv); s[i]=M_Score(v); }
      tours++;
      t1=GetMicrosecondCount();
     }
   const double en_boucle=(double)(t1-t0)/((double)tours*n);
   // le robot predit une fois de temps en temps : on vide le cache du processeur (lecture de 64 Mo) avant chaque prediction
   ArrayResize(gros,8388608);
   ArrayInitialize(gros,1.0);
   double seul[],bidon=0.0;
   ArrayResize(seul,101);
   for(int k=0;k<101;k++)
     {
      for(int i=0;i<8388608;i+=8) bidon+=gros[i];
      ArrayCopy(v,x,0,(k%n)*nv,nv);
      t0=GetMicrosecondCount();
      bidon+=M_Score(v);
      seul[k]=(double)(GetMicrosecondCount()-t0);
     }
   ArraySort(seul);
   if(!Ecrire("export_scores.bin",s)) return(-1);
   Print("EXPORT us_en_boucle=",DoubleToString(en_boucle,4)," us_isolee_mediane=",seul[50]," us_isolee_max=",seul[100]," bidon=",bidon);
   return(1);
  }
"""


def lancer(travail: Path, noter=None, ancien: dict | None = None, seulement: set | None = None) -> dict:
    """`noter(resultat)` est appele apres chaque essai : la question est longue, rien n'est perdu si elle est coupee.
    `seulement` = {(forme, arbres, feuilles)} ne refait que ces essais et garde les autres de `ancien`."""
    gardes = {(e["forme"], e["arbres"], e["feuilles_par_arbre"]): e for e in (ancien or {}).get("essais", [])} if seulement else {}
    res = {"vecteurs": VECTEURS, "delai_max_compilation_s": mt5.DELAI_S, "memoire_max_mo": MEMOIRE_MAX_MO, "essais": []}
    boosters = {}
    for f in FEUILLES:
        if seulement and not any(s[2] == f for s in seulement):
            continue
        # toujours reentraine : un modele laisse par un ancien passage n'est jamais repris
        boosters[f] = modeles.entrainer(travail / f"modele_taille_{f}.txt", {"objective": "regression", "num_leaves": f}, max(ARBRES))
    for forme in exporter.FORMES:
        rates, faits = [], []                 # tailles (en feuilles) deja refusees ; (feuilles, memoire) deja compilees
        for a in ARBRES:
            for f in FEUILLES:
                total = a * f
                garde = gardes.get((forme, a, f))
                if seulement and (forme, a, f) not in seulement:
                    if not garde:
                        continue
                    res["essais"].append(garde)
                    if "memoire_metaeditor_mo" in garde:
                        faits.append((total, garde["memoire_metaeditor_mo"]))
                    if "echec" in garde:
                        rates.append(total)
                    continue
                e = {"forme": forme, "arbres": a, "feuilles_par_arbre": f}
                res["essais"].append(e)
                t_max, mo_max = max(faits, default=(1, 0))              # proportion depuis le plus gros essai deja fait
                prevu = mo_max * total / t_max if t_max >= 10000 else 0
                if rates and total >= min(rates):
                    e["saute"] = f"une taille plus petite ({min(rates)} feuilles en tout) a deja echoue dans cette ecriture"
                elif prevu > MEMOIRE_MAX_MO:
                    e["saute"] = f"compilation estimee a {prevu:.0f} Mo de memoire (proportion du plus gros essai deja fait)"
                else:
                    chemin = travail / "modele_coupe.txt"
                    boosters[f].save_model(chemin, num_iteration=a)
                    m = exporter.lire(chemin)
                    e["feuilles_en_tout"] = int(m.feuille.size)
                    x, _ = modeles.vecteurs(np.random.default_rng(modeles.GRAINE + 5), m, VECTEURS)
                    try:
                        lus, c, p = mt5.faire(f"q5_{'t' if forme == 'tableaux' else 's'}_{a}_{f}",
                                              exporter.assembler(PROGRAMME, exporter.ecrire(m, forme, "M")),
                                              {"vecteurs": x}, {"scores": np.float64}, travail)
                        faits.append((total, c["memoire_metaeditor_mo"]))
                        e |= {k: c[k] for k in ("resultat", "duree_s", "memoire_metaeditor_mo", "source_octets", "ex5_octets")}
                        e |= {k: mt5.valeur(p, k) for k in ("us_en_boucle", "us_isolee_mediane", "us_isolee_max")}
                        e["passage_mt5_s"], res["build_mt5"] = p["duree_s"], p["build"]
                        e["score"] = mt5.comparer(boosters[f].predict(x, raw_score=True, num_iteration=a, num_threads=1), lus["scores"])
                    except mt5.Echec as err:
                        rates.append(total)
                        e["echec"] = str(err)[:1500]
                print("  ", {k: v for k, v in e.items() if k != "score"}, e.get("score", {}).get("identique"), flush=True)
                if noter:
                    noter(res)
    return res
