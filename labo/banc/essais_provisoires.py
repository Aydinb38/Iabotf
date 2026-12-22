"""Décompte des essais des bancs provisoires de l'étape 2, et inscription au compteur (décisions D054 et D073).

Le banc de signaux et le modèle simple ont tourné une première fois avant la correction des juges. Leurs résultats ne
valent plus (ils seront refaits), mais ces essais ont eu lieu sur la zone de recherche : ils sont comptés (§6 : « tous les
essais sont comptés, ratés compris »).

Les rapports de ces bancs sont relus dans git, au commit écrit ci-dessous : le décompte reste donc le même quand les bancs
officiels auront remplacé ces fichiers. Deux décomptes sont faits (le nombre de variantes, et le nombre d'essais que chaque
rapport annonce : variantes × plis) ; c'est le plus grand qui est inscrit.

    python3 -m labo.banc.essais_provisoires              # compte, écrit rapports/etape2/essais_provisoires.json
    python3 -m labo.banc.essais_provisoires --inscrire   # inscrit en plus le total au compteur des essais, une seule fois
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from outils import essais

RACINE = Path(__file__).resolve().parents[2]
COMMIT = "f43915b"                                    # dernier commit où les rapports provisoires sont tels qu'ils ont été produits
BANCS = ("ia", "signaux")
RAPPORT = RACINE / "rapports" / "etape2" / "essais_provisoires.json"
ORIGINE = "bancs provisoires de l'étape 2 (faits avant la correction des juges ; D054, D073)"


def _git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(RACINE), *args], check=True, capture_output=True).stdout


def compter() -> dict:
    fichiers = []
    for banc in BANCS:
        noms = _git("ls-tree", "-r", "--name-only", COMMIT, f"rapports/etape2/{banc}/").decode("utf-8").split()
        for nom in sorted(n for n in noms if n.endswith(".json")):
            octets = _git("show", f"{COMMIT}:{nom}")
            d = json.loads(octets)
            n_essais = d.get("essais")
            if not isinstance(n_essais, int) or n_essais < 1:
                raise ValueError(f"{nom} : nombre d'essais absent ou illisible")
            n_var = d.get("n_variantes")
            fichiers.append({"fichier": nom, "banc": banc, "sha256": hashlib.sha256(octets).hexdigest(), "essais": n_essais,
                             "n_variantes": n_var if isinstance(n_var, int) else None})
    if not fichiers:
        raise ValueError("aucun rapport provisoire trouvé")
    par_banc = {b: sum(f["essais"] for f in fichiers if f["banc"] == b) for b in BANCS}
    # second décompte : les variantes seules (quand le rapport les donne, sinon son nombre d'essais)
    variantes = sum(f["n_variantes"] if f["n_variantes"] is not None else f["essais"] for f in fichiers)
    total = sum(par_banc.values())
    return {"quoi": "essais des bancs provisoires de l'étape 2, relus dans git", "commit": COMMIT, "n_fichiers": len(fichiers),
            "essais_par_banc": par_banc, "decompte_essais_annonces": total, "decompte_variantes": variantes,
            "a_inscrire": max(total, variantes), "fichiers": fichiers}


def deja_inscrit() -> dict | None:
    for x in essais.lire():
        if x.get("origine") == ORIGINE:
            return x
    return None


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--inscrire", action="store_true", help="inscrire le total au compteur des essais (une seule fois)")
    a = p.parse_args()
    r = compter()
    ligne = deja_inscrit()
    if a.inscrire and ligne is None:
        ligne = essais.noter(2, ORIGINE, n=r["a_inscrire"])
    if ligne is not None and ligne.get("n") != r["a_inscrire"]:
        print(f"ÉCART : le compteur porte {ligne.get('n')} essais provisoires, le décompte en trouve {r['a_inscrire']}")
        return 1
    r["inscrit_au_compteur"] = ligne
    RAPPORT.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{r['n_fichiers']} rapports, essais annoncés : {r['decompte_essais_annonces']} {r['essais_par_banc']}, "
          f"variantes : {r['decompte_variantes']}, à inscrire : {r['a_inscrire']}, "
          f"{'inscrit' if ligne else 'pas encore inscrit'} ; rapport : {RAPPORT.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
