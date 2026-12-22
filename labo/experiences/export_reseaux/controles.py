"""Question 0 : la commande elle-meme. Un passage bloque de MT5 est refait ; un historique trop court ne fait pas tomber le robot ; toutes les
versions de l'environnement d'entrainement sont figees."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np

from ..export_modele import mt5
from . import passage, q6_entrainement
from .exportateur import bibliotheque, ecrire_normalisation, gru_au_hasard

DELAI_COURT_S, OCCUPE_S = 25, 60                 # le premier passage est arrete au bout de 25 s ; le programme en demande au moins 60
T, F, LIGNES_EN_PLUS = 16, 8, 3
SANS_GARDE = "l'historique trop court n'est plus refuse"
CONTRE = (SANS_GARDE,)

LENT = """
double OnTester()
  {
   double x[];
   if(!Lire("export_x.bin",x)) return(-1);
   const ulong t0=GetMicrosecondCount();
   while(GetMicrosecondCount()-t0<@DUREE@) { }
   for(int i=0;i<ArraySize(x);i++) x[i]=2.0*x[i];
   if(!Ecrire("export_y.bin",x)) return(-1);
   return(1);
  }
"""
COURT = """
double OnTester()
  {
   double serie[],x[],z[],o[];
   if(!Lire("export_x.bin",serie)) return(-1);
   const int n=ArraySize(serie)/@F@;
   ArrayResize(z,@T@*@F@);
   ArrayResize(o,3*(n+1));
   for(int l=0;l<=n;l++)                                     // l : lignes connues du robot
     {
      ArrayResize(x,l*@F@);
      for(int i=0;i<l*@F@;i++) x[i]=serie[i];
      z[0]=-7.0;
      o[3*l]=P_Entrees(x,(l-@T@)*@F@,z) ? 1 : 0;            // les T dernieres lignes ; debut negatif s'il en manque
      o[3*l+1]=(o[3*l]>0) ? P_Sequence(z) : z[0];           // refuse : z n'est pas touche
      o[3*l+2]=P_Entrees(x,@F@,z) ? 1 : 0;                  // debut une ligne trop loin quand l=T
     }
   if(!Ecrire("export_o.bin",o)) return(-1);
   return(1);
  }
"""


def reprise(travail: Path) -> dict:
    """Un vrai blocage : le premier passage est arrete par le delai (raccourci ici), le deuxieme va au bout. Puis, sans MT5 : un passage bloque
    deux fois est un echec, et une autre panne n'est jamais refaite."""
    vrai, appels = mt5.executer, []

    def raccourci(expert, nom, dossier, delai=mt5.DELAI_S):
        appels.append(nom)
        return vrai(expert, nom, dossier, DELAI_COURT_S if len(appels) == 1 else delai)
    x, avant = np.arange(1000, dtype=np.float64), len(passage.REPRISES)
    mt5.executer = raccourci
    try:
        lus, _, _ = passage.faire("r0_bloque", LENT.replace("@DUREE@", str(OCCUPE_S * 1_000_000)), {"x": x}, {"y": np.float64}, travail)
    finally:
        mt5.executer = vrai
    res = {"sortie": mt5.comparer(2 * x, lus["y"]), "passages": passage.constat([2, 1], [len(appels), len(passage.REPRISES) - avant])}
    faire, compte = mt5.faire, []

    def panne(texte):
        def f(*a, **k):
            compte.append(1)
            raise mt5.Echec(texte)
        return f
    obtenu = []
    try:
        for texte in ("[mt5] ERREUR : le test n'a pas fini en 280 s (terminal arrete de force)", "compilation refusee"):
            mt5.faire = panne(texte)
            compte.clear()
            try:
                passage.faire("r0_simule")
            except mt5.Echec:
                obtenu += [len(compte), 1]
    finally:
        mt5.faire = faire
    del passage.REPRISES[avant:]                      # ces blocages sont voulus : ils ne comptent pas parmi les vrais
    return res | {"pannes_simulees": passage.constat([2, 1, 1, 1], obtenu)}


def groupe_repris(travail: Path) -> dict:
    """Un groupe d'entrainements trop lent est arrete, puis repris : le premier modele n'est pas refait, le deuxieme recommence et finit."""
    d, avant = travail / "groupe_repris", len(passage.REPRISES)
    d.mkdir(exist_ok=True)
    sortie = json.dumps({"duree_d_une_passe_s": 0, "memoire_max_mo": 0, "charge_machine": 0})
    un = ["bash", "-c", f"echo x >> {d}/un.compte; echo '{sortie}'"]
    deux = ["bash", "-c", f"echo x >> {d}/deux.compte; [ $(wc -l < {d}/deux.compte) -gt 1 ] || sleep 60; echo '{sortie}'"]
    for f in d.glob("*.compte"):
        f.unlink()
    r = q6_entrainement._lancer({"un": un, "deux": deux}, d, limite_s=3)
    res = passage.constat([2, 1, 2, 1], [len(r), *(len((d / f"{n}.compte").read_text().split()) for n in ("un", "deux")), len(passage.REPRISES) - avant])
    del passage.REPRISES[avant:]
    return res


def historique_court(travail: Path) -> tuple:
    """Moins de T lignes : le laboratoire refuse (ValueError) et P_Entrees rend faux ; T lignes ou plus : meme score des deux cotes."""
    rng = np.random.default_rng(passage.GRAINE + 14)
    x, m = rng.standard_normal((T + LIGNES_EN_PLUS, F)), gru_au_hasard(rng, T, F, 8)
    centre, echelle = np.zeros(F), np.ones(F)
    attendu = []
    for n in range(len(x) + 1):
        try:
            s = [1.0, m.scores(np.clip(x[max(n - T, 0):n], -passage.BORNE, passage.BORNE), 1)[0]]
        except ValueError:
            s = [0.0, -7.0]
        attendu += [*s, float(n >= T + 1)]
    s = bibliotheque() + ecrire_normalisation(centre, echelle, passage.BORNE, "P", T) + m.ecrire() + COURT.replace("@T@", str(T)).replace("@F@", str(F))
    lus, _, _ = passage.faire("r0_court", s, {"x": x}, {"o": np.float64}, travail)
    garde = re.search(r"   if\(debut<0 .*?\n", s).group(0)
    lus2, _, p = passage.faire("r0_court_contre", s.replace(garde, ""), {"x": x}, {"o": np.float64}, travail, tolerer_critique=True)
    tombe = not lus2 and any("out of range" in c for c in p["critique"])
    return passage.constat(attendu, lus["o"]), {"valeurs": 1, "differentes": int(tombe), "identique": not tombe, "journal": p["critique"][:1]}


INTERROGER = """
import importlib.metadata as m, json, sys
from pip._vendor.packaging.requirements import Requirement
vus, reste = {}, sys.argv[1:]
while reste:
    n = reste.pop().lower().replace('_', '-')
    if n in vus: continue
    vus[n] = m.version(n)
    for r in map(Requirement, m.requires(n) or []):
        if r.marker is None or r.marker.evaluate({'extra': ''}): reste.append(r.name)
print(json.dumps(vus))
"""


def versions(env: Path) -> dict:
    """Toutes les dependances (en suivant celles des dependances) de jax, jaxlib et optax, contre la liste figee de installer.sh."""
    figees = dict(p.lower().replace("_", "-").split("==") for p in re.search(r'PAQUETS="(.*)"', Path(__file__).with_name("installer.sh").read_text()).group(1).split())
    r = subprocess.run([str(env / "bin" / "python"), "-I", "-c", INTERROGER, "jax", "jaxlib", "optax"], capture_output=True, text=True, check=True)
    presentes = json.loads(r.stdout)
    ecarts = {k: [figees.get(k), presentes.get(k)] for k in figees | presentes if figees.get(k) != presentes.get(k)}
    return {"valeurs": len(figees | presentes), "differentes": len(ecarts), "identique": not ecarts, "versions": presentes, "ecarts": ecarts}


def lancer(travail: Path, noter=None, env: Path | None = None) -> dict:
    res = {"reprise_apres_blocage": reprise(travail) | {"groupe_d_entrainement": groupe_repris(travail)}, "contre_epreuve": {}, "bibliotheque_presente": (env / "bin" / "python").exists()}
    res["historique_court"], res["contre_epreuve"][SANS_GARDE] = historique_court(travail)
    if res["bibliotheque_presente"]:
        res["versions_figees"] = versions(env)
    for k, v in (res["reprise_apres_blocage"] | {k: res[k] for k in ("historique_court", "versions_figees") if k in res}).items():
        print(f"   {k} : {'tenu' if v['identique'] else 'NON TENU'} ({v['valeurs']} valeurs)", flush=True)
    return res
