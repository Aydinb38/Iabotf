"""Exportateur : lit un modele LightGBM enregistre en texte et ecrit un morceau de code MQL5 autonome.

Usage :
  python3 -m labo.experiences.export_modele.exporter modele.txt morceau.mqh [--forme tableaux|si_sinon] [--prefixe Modele]
  python3 -m labo.experiences.export_modele.exporter modele.txt robot.mq5 --gabarit gabarit.mq5
      (le morceau est colle a la place de la ligne « //@MODELE@ » du gabarit : on obtient UN seul fichier .mq5)

Le morceau donne, pour le prefixe P :
  const int P_NB_VARIABLES                     nombre de variables d'entree, dans l'ordre du modele
  double    P_Score(const double &x[])         score brut (celui de LightGBM avec raw_score=True)
  double    P_Probabilite(const double score)  classification : 1/(1+exp(-sigmoide*score)), avec l'exponentielle portable
  double    P_Prevision(const double score)    regression : la prevision (le score, divise par le nombre d'arbres pour une foret)

Deux ecritures : « tableaux » (tableaux a plat parcourus par une boucle) et « si_sinon » (une fonction de if/else par arbre).
Ce qui n'est pas porte est refuse avec un message : plusieurs classes, feuilles lineaires, objectif transforme, categories pandas,
seuil egal au plus grand nombre (modele entraine avec des infinis). Liste essayee : q2_predictions.refus.

Regles de LightGBM reproduites (verifiees par essais.py) :
  - une entree de valeur absolue <= 1e-35 (en simple precision) vaut zero ;
  - « x <= seuil » va a gauche ; une valeur manquante (NaN) suit la direction par defaut si le noeud connait les valeurs
    manquantes, sinon elle vaut zero ; avec zero_as_missing, zero et NaN suivent la direction par defaut ;
  - seuil infini (« tout ce qui n'est pas manquant va a gauche ») : MQL5 n'a pas d'ecriture pour l'infini ; le seuil devient le
    plus grand nombre (DBL_MAX) et une entree +infini est ramenee a ce meme nombre, ce qui donne le meme chemin ;
  - variable categorielle : le nombre est coupe a l'entier (vers zero) ; NaN, negatif, trop grand ou inconnu : a droite ;
  - les feuilles sont additionnees arbre par arbre, dans l'ordre du fichier, a partir de 0 ; pour une foret (boosting=rf)
    LightGBM rend avec raw_score=True la SOMME, et divise par le nombre d'arbres seulement pour la sortie finale.
"""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

FORMES = ("tableaux", "si_sinon")
MARQUE = "//@MODELE@"
PLUS_GRAND = float(np.finfo(np.float64).max)
ZERO = float(np.float32(1e-35))            # le « zero » de LightGBM
OBJECTIFS_CLASSES = ("binary", "cross_entropy", "xentropy")
OBJECTIFS_REGRESSION = ("regression", "regression_l1", "huber", "fair", "quantile", "mape")


class NonPorte(ValueError):
    """Le modele utilise quelque chose que l'exportateur ne sait pas porter a l'identique."""


@dataclass
class Modele:
    nb_variables: int
    noms: list
    classes: bool                # True : classification a deux classes
    sigmoide: float
    moyenne: int                 # 0, ou nombre d'arbres si le score est une moyenne (foret)
    racine: np.ndarray           # par arbre : numero du premier noeud, ou ~feuille si l'arbre n'a qu'une feuille
    variable: np.ndarray         # par noeud
    seuil: np.ndarray            # par noeud (pour une categorie : 0)
    regle: np.ndarray            # par noeud : bit 0 categorie, bit 1 defaut a gauche, bits 2-3 : 0 rien, 1 zero, 2 NaN
    gauche: np.ndarray           # par noeud : numero de noeud, ou ~numero de feuille (negatif)
    droite: np.ndarray
    cat_debut: np.ndarray        # par noeud : premier mot de l'ensemble de categories
    cat_mots: np.ndarray         # par noeud : nombre de mots de 32 bits
    ensemble: np.ndarray         # mots de 32 bits
    feuille: np.ndarray          # valeurs des feuilles

    @property
    def nb_arbres(self) -> int:
        return int(self.racine.size)


def _bloc(texte: str) -> dict:
    return dict(x.split("=", 1) for x in texte.splitlines() if "=" in x)


def lire(chemin) -> Modele:
    texte = Path(chemin).read_text(encoding="utf-8")
    morceaux = re.split(r"^Tree=\d+\s*$", texte.split("end of trees")[0], flags=re.M)
    tete = _bloc(morceaux[0])
    if tete.get("num_class", "1") != "1" or tete.get("num_tree_per_iteration", "1") != "1":
        raise NonPorte("plusieurs classes : non porte")
    objectif = tete.get("objective", "regression").split()
    if objectif[0] not in OBJECTIFS_CLASSES + OBJECTIFS_REGRESSION or "sqrt" in objectif:
        raise NonPorte(f"objectif « {' '.join(objectif)} » : non porte (sortie transformee ou inconnue)")
    pandas = re.search(r"^pandas_categorical:(.*)$", texte, re.M)
    if pandas and pandas.group(1).strip() not in ("", "null", "[]"):
        raise NonPorte("categories pandas : donner au modele des numeros entiers de categorie")
    sigmoide = next((float(x.split(":")[1]) for x in objectif if x.startswith("sigmoid:")), 1.0)
    c = {k: [] for k in ("racine", "variable", "seuil", "regle", "gauche", "droite", "cat_debut", "cat_mots", "ensemble", "feuille")}
    nn = nf = ne = 0
    for m in morceaux[1:]:
        b = _bloc(m)
        if b.get("is_linear", "0") != "0":
            raise NonPorte("feuilles lineaires (linear_tree) : non porte")
        t = lambda k, f: np.array([f(v) for v in b.get(k, "").split()])  # noqa: E731,B023
        feuilles = t("leaf_value", float)
        k = feuilles.size - 1
        c["feuille"].append(feuilles)
        if k == 0:
            c["racine"].append(~nf)
        else:
            c["racine"].append(nn)
            regle, seuil = t("decision_type", int), t("threshold", float)
            cat = (regle & 1) == 1
            debut, mots = np.zeros(k, np.int64), np.zeros(k, np.int64)
            if cat.any():
                bornes, ens = t("cat_boundaries", int), t("cat_threshold", int)
                quel = seuil[cat].astype(np.int64)
                debut[cat], mots[cat] = bornes[quel] + ne, bornes[quel + 1] - bornes[quel]
                seuil = np.where(cat, 0.0, seuil)
                c["ensemble"].append(ens)
                ne += ens.size
            for cote, cle in (("gauche", "left_child"), ("droite", "right_child")):
                e = t(cle, int)
                c[cote].append(np.where(e >= 0, e + nn, ~(~e + nf)))
            c["variable"].append(t("split_feature", int))
            c["seuil"].append(seuil)
            c["regle"].append(regle)
            c["cat_debut"].append(debut)
            c["cat_mots"].append(mots)
        nn += k
        nf += k + 1
    colle = lambda k, t: np.concatenate(c[k]).astype(t) if c[k] else np.zeros(0, t)  # noqa: E731
    mod = Modele(int(tete["max_feature_idx"]) + 1, tete["feature_names"].split(), objectif[0] in OBJECTIFS_CLASSES, sigmoide,
                 len(c["racine"]) if "average_output" in morceaux[0].splitlines() else 0, np.array(c["racine"], np.int32),
                 colle("variable", np.int32), colle("seuil", np.float64), colle("regle", np.int32), colle("gauche", np.int32),
                 colle("droite", np.int32), colle("cat_debut", np.int32), colle("cat_mots", np.int32),
                 colle("ensemble", np.uint32), colle("feuille", np.float64))
    if (np.abs(mod.seuil) == PLUS_GRAND).any() or (mod.seuil == -np.inf).any():
        raise NonPorte("seuil egal au plus grand nombre (positif ou negatif) ou a moins l'infini : le modele a ete entraine avec des infinis ou "
                       "des nombres enormes ; les remplacer par NaN avant l'entrainement")
    if np.isnan(mod.seuil).any() or not np.isfinite(mod.feuille).all():
        raise NonPorte("seuil ou feuille manquant ou infini")
    mod.seuil[mod.seuil == np.inf] = PLUS_GRAND          # voir « seuil infini » en tete de fichier
    return mod


def nombre(v) -> str:
    """Ecriture decimale la plus courte qui redonne le meme nombre a virgule."""
    r = repr(float(v))
    return r if "." in r or "e" in r else r + ".0"


def tableau(typ: str, nom: str, valeurs, ecrire=str) -> str:
    v = [ecrire(x) for x in (valeurs.tolist() if hasattr(valeurs, "tolist") else valeurs)] or ["0"]
    lignes, ligne = [], ""
    for x in v:
        if len(ligne) + len(x) > 118:
            lignes.append(ligne)
            ligne = ""
        ligne += x + ","
    lignes.append(ligne[:-1])
    return f"const {typ} {nom}[{len(v)}]=\n  {{\n" + "\n".join(lignes) + "\n  };\n"


# --- exponentielle et logarithme portables : seulement + - * / et des puissances de deux ; la meme suite d'operations existe en Python
#     dans fonctions_portables.py (exp_portable, log_portable). ---
def code_fonctions_portables(p: str) -> str:
    return (Path(__file__).with_name("FonctionsPortables.mqh")).read_text(encoding="ascii").replace("PREFIXE_", p + "_")


def _entrees(m: Modele, p: str) -> str:
    return f"""   double z[{m.nb_variables}];
   for(int j=0;j<{m.nb_variables};j++)
     {{
      const double v=x[j];
      z[j]=(v>=-{ZERO!r} && v<={ZERO!r}) ? 0.0 : (v>DBL_MAX) ? DBL_MAX : v;
     }}
"""


def _dans_ensemble(p: str) -> str:
    return f"""// La categorie v est-elle dans l'ensemble ? (nombre coupe a l'entier ; NaN, negatif ou trop grand : non)
bool {p}_DansEnsemble(const double v,const int debut,const int mots)
  {{
   if(!(v>-1.0) || v>=2147483648.0) return(false);
   const int c=(int)v;
   if((c>>5)>=mots) return(false);
   return((({p}_ensemble[debut+(c>>5)]>>(uint)(c&31))&1)!=0);
  }}
"""


def _tableaux(m: Modele, p: str) -> str:
    petit = lambda a: "uchar" if a.size == 0 or a.max() < 256 else "ushort" if a.max() < 65536 else "int"  # noqa: E731
    s = tableau("int", f"{p}_racine", m.racine) + tableau(petit(m.variable), f"{p}_variable", m.variable)
    s += tableau("double", f"{p}_seuil", m.seuil, nombre) + tableau("uchar", f"{p}_regle", m.regle)
    s += tableau("int", f"{p}_gauche", m.gauche) + tableau("int", f"{p}_droite", m.droite)
    s += tableau("double", f"{p}_feuille", m.feuille, nombre)
    cat = bool((m.regle & 1).any())
    if cat:
        s += tableau("uint", f"{p}_ensemble", m.ensemble) + tableau("int", f"{p}_cat_debut", m.cat_debut)
        s += tableau(petit(m.cat_mots), f"{p}_cat_mots", m.cat_mots) + _dans_ensemble(p)
    branche_cat = (f"         if((r&1)!=0)\n           {{\n"
                   f"            n={p}_DansEnsemble(v,{p}_cat_debut[n],{p}_cat_mots[n]) ? {p}_gauche[n] : {p}_droite[n];\n"
                   f"            continue;\n           }}\n") if cat else ""
    return s + f"""double {p}_Score(const double &x[])
  {{
{_entrees(m, p)}   double score=0.0;
   for(int a=0;a<{m.nb_arbres};a++)
     {{
      int n={p}_racine[a];
      while(n>=0)
        {{
         double v=z[{p}_variable[n]];
         const int r={p}_regle[n];
{branche_cat}         const int absent=(r>>2)&3;          // 0 : rien, 1 : zero, 2 : NaN
         bool vide=(v!=v);
         if(vide && absent!=2) {{ v=0.0; vide=false; }}
         bool a_gauche;
         if(vide || (absent==1 && v==0.0)) a_gauche=((r&2)!=0);
         else a_gauche=(v<={p}_seuil[n]);
         n=a_gauche ? {p}_gauche[n] : {p}_droite[n];
        }}
      score+={p}_feuille[~n];
     }}
   return(score);
  }}
"""


def _condition(m: Modele, p: str, n: int) -> str:
    v, r, s = f"z[{m.variable[n]}]", int(m.regle[n]), m.seuil[n]
    if r & 1:
        return f"{p}_DansEnsemble({v},{m.cat_debut[n]},{m.cat_mots[n]})"
    absent, gauche, test = (r >> 2) & 3, bool(r & 2), f"{v}<={nombre(s)}"
    if absent == 0:                                      # NaN vaut zero
        return f"{test} || {v}!={v}" if 0.0 <= s else test
    if absent == 1:
        return f"{test} || {v}==0.0 || {v}!={v}" if gauche else f"{test} && {v}!=0.0"
    return f"{test} || {v}!={v}" if gauche else test


def _si_sinon(m: Modele, p: str) -> str:
    s = ""
    if (m.regle & 1).any():
        s += tableau("uint", f"{p}_ensemble", m.ensemble) + _dans_ensemble(p)
    lignes = []
    for a, r in enumerate(m.racine.tolist()):
        lignes.append(f"double {p}_a{a}(const double &z[])\n  {{")
        pile = [("", r)]                                 # parcours sans recursion : les arbres peuvent etre tres profonds
        while pile:
            debut, n = pile.pop()
            if n is None:
                lignes.append(debut)
            elif n < 0:
                lignes.append(f"{debut}return({nombre(m.feuille[~n])});")
            else:
                lignes.append(f"{debut}if({_condition(m, p, n)}) {{")
                pile += [("}", None), ("", int(m.droite[n])), ("} else {", None), ("", int(m.gauche[n]))]
        lignes.append("  }")
    s += "\n".join(lignes)
    appels = "\n".join(f"   score+={p}_a{a}(z);" for a in range(m.nb_arbres))
    return s + f"""
double {p}_Score(const double &x[])
  {{
{_entrees(m, p)}   double score=0.0;
{appels}
   return(score);
  }}
"""


def ecrire(m: Modele, forme: str = "tableaux", prefixe: str = "Modele") -> str:
    """Le morceau de code MQL5 (texte ASCII)."""
    if forme not in FORMES:
        raise ValueError(f"forme inconnue : {forme}")
    p = prefixe
    s = (f"// Modele porte par l'exportateur : {m.nb_arbres} arbres, {m.feuille.size} feuilles, {m.nb_variables} variables.\n"
         f"const int {p}_NB_VARIABLES={m.nb_variables};\n")
    s += _tableaux(m, p) if forme == "tableaux" else _si_sinon(m, p)
    s += code_fonctions_portables(p) if m.classes else ""
    moyen = f"score/{m.moyenne}.0" if m.moyenne else "score"
    nom, rendu = ("Probabilite", f"1.0/(1.0+{p}_Exp({nombre(-m.sigmoide)}*({moyen})))") if m.classes else ("Prevision", moyen)
    return s + f"double {p}_{nom}(const double score)\n  {{\n   return({rendu});\n  }}\n"


def assembler(gabarit: str, morceau: str) -> str:
    """Colle le morceau a la place de l'unique ligne « //@MODELE@ » : le resultat est un seul fichier .mq5."""
    if gabarit.count(MARQUE) != 1:
        raise ValueError(f"le gabarit doit contenir la marque {MARQUE} une fois")
    return gabarit.replace(MARQUE, morceau)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("modele")
    a.add_argument("sortie")
    a.add_argument("--forme", choices=FORMES, default="tableaux")
    a.add_argument("--prefixe", default="Modele")
    a.add_argument("--gabarit")
    o = a.parse_args()
    m = lire(o.modele)
    s = ecrire(m, o.forme, o.prefixe)
    if o.gabarit:
        s = assembler(Path(o.gabarit).read_text(encoding="utf-8"), s)
    Path(o.sortie).write_text(s, encoding="utf-8")
    print(f"{o.sortie} : {m.nb_arbres} arbres, {m.feuille.size} feuilles, {len(s)} octets")


if __name__ == "__main__":
    main()
