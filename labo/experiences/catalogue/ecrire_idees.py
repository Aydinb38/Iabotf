"""Ecrit dans docs/IDEES.md les lignes des hypotheses du catalogue de l'etape 3.

    python3 labo/experiences/catalogue/ecrire_idees.py [catalogue.json [IDEES.md]]

Ligne deja presente avant le catalogue : seule la cellule « Origine » recoit les fiches qui lui manquent. Lignes du catalogue : placees
apres toutes les autres, triees par etape, puis gain attendu decroissant, puis cout croissant ; leurs cellules « Resultat » et « Lecon »
sont reprises telles quelles. Une ligne du catalogue dont l'hypothese a disparu n'est retiree que si elle n'a encore ni resultat ni lecon.
Hypothese retiree par une decision (cle « retirees » du catalogue) : sa ligne sort du tableau et son identifiant est nomme sous le tableau ;
si la ligne a un resultat ou une lecon, le script refuse et n'ecrit rien.
Lance deux fois, le script donne le meme fichier.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from labo.experiences.catalogue.verifier import CATALOGUE, COLONNES, COUTS, GAINS, IDEES, LIGNE_RETRAIT, MARQUE, cellules, ligne_retrait, lignes_idees

ORIGINE, RESULTAT, LECON = 4, 7, 8
A_TESTER = "à tester"


def texte_cellule(x: str) -> str:
    """Une barre verticale couperait la cellule : « /x/ », comme dans les lignes deja ecrites."""
    return " ".join(x.replace("|", "/").split())


def ligne(c: list[str]) -> str:
    return "| " + " | ".join(c[:-1]) + (f" | {c[-1]} |" if c[-1] else " | |")


def nouvelle(h: dict, ancienne: list[str] | None) -> str:
    famille = h["famille"][0].upper() + h["famille"][1:]
    c = [h["id"], h["etape"], famille, h["titre"], f"complément de recherche, `docs/recherche/{MARQUE}` : {', '.join(h['fiches'])}",
         h["gain_attendu"], h["cout"], A_TESTER, ""]
    if ancienne:
        c[RESULTAT], c[LECON] = ancienne[RESULTAT] or A_TESTER, ancienne[LECON]
    return ligne([texte_cellule(x) for x in c[:RESULTAT]] + c[RESULTAT:])


def completer(texte: str, h: dict) -> str:
    """Ajoute a la cellule « Origine » les fiches qui n'y sont pas ; le reste de la ligne ne change pas d'un caractere."""
    morceaux = texte.split("|")
    manque = [n for n in h["fiches"] if n not in re.findall(r"\bN\d{3}\b", morceaux[ORIGINE + 1])]
    if manque:
        lien = ", " if re.search(r"complément de l'étape 3 : [N\d, ]+$", morceaux[ORIGINE + 1].rstrip()) else " ; complément de l'étape 3 : "
        morceaux[ORIGINE + 1] = morceaux[ORIGINE + 1].rstrip() + lien + ", ".join(manque) + " "
    return "|".join(morceaux)


def ecrire(cat: dict, texte: str) -> tuple[str, list[str]]:
    """Le nouveau texte et les remarques. Refuse (ValueError) plutot que de perdre une ligne."""
    remarques: list[str] = []
    par_id = {h["id"]: h for h in cat["hypotheses"]}
    if len(par_id) != len(cat["hypotheses"]):
        raise ValueError("identifiant en double dans le catalogue")
    lignes = texte.splitlines()
    tableau = [i for i, l in enumerate(lignes) if cellules(l)]
    if not tableau:
        raise ValueError("aucune ligne d'idee dans le tableau")
    for i in tableau:
        if len(cellules(lignes[i])) != COLONNES:
            raise ValueError(f"ligne {i + 1} : {len(cellules(lignes[i]))} cellules au lieu de {COLONNES}")
    presentes = lignes_idees(texte)
    if len(presentes) != len(tableau):
        raise ValueError("identifiant en double dans le tableau")
    for i, h in par_id.items():
        if h["ligne_existante"] and i not in presentes:
            raise ValueError(f"{i} : annoncee comme ligne existante, absente du tableau")
        if not h["ligne_existante"] and i in presentes and MARQUE not in presentes[i][ORIGINE]:
            raise ValueError(f"{i} : identifiant deja pris par une autre idee")

    retirees = set(cat["retirees"]["hypotheses"])
    if retirees & set(par_id):
        raise ValueError(f"identifiant retire present dans les hypotheses : {sorted(retirees & set(par_id))}")
    for i in sorted(retirees & set(presentes)):
        c = presentes[i]
        if MARQUE not in c[ORIGINE]:
            raise ValueError(f"{i} : identifiant retire, repris par une autre idee")
        if c[RESULTAT] not in ("", A_TESTER) or c[LECON]:
            raise ValueError(f"{i} : hypothese retiree, mais sa ligne a un resultat ou une lecon")

    gardees = []                                      # lignes qui ne viennent pas du catalogue, dans leur ordre
    orphelines = []
    for i in tableau:
        c = cellules(lignes[i])
        h = par_id.get(c[0])
        if MARQUE not in c[ORIGINE]:
            gardees.append(completer(lignes[i], h) if h else lignes[i])
        elif h is None:
            if c[RESULTAT] in ("", A_TESTER) and not c[LECON]:
                remarques.append(f"{c[0]} : hypothese {'retiree par decision' if c[0] in retirees else 'disparue du catalogue'}, ligne sans resultat retiree")
            else:
                orphelines.append(lignes[i])
                remarques.append(f"{c[0]} : hypothese disparue du catalogue, ligne gardee car elle a un resultat ou une lecon")
    ordre = sorted((h for h in cat["hypotheses"] if not h["ligne_existante"]),
                   key=lambda h: (h["etape"], GAINS.index(h["gain_attendu"]), COUTS.index(h["cout"])))
    blocs = gardees + orphelines + [nouvelle(h, presentes.get(h["id"])) for h in ordre]
    autres = [l for i, l in enumerate(lignes[tableau[0]:tableau[-1] + 1], tableau[0]) if i not in tableau]
    if autres:
        raise ValueError(f"le tableau est coupe par autre chose qu'une idee : {autres[0][:80]!r}")
    suite = lignes[tableau[-1] + 1:]                  # sous le tableau : la ligne des retraits, refaite a chaque fois
    for i in [i for i, l in enumerate(suite) if l.startswith(LIGNE_RETRAIT)][::-1]:
        del suite[i:i + 2 if suite[i + 1:i + 2] == [""] else i + 1]
    lignes[tableau[0]:] = blocs + (["", ligne_retrait(cat)] if retirees else []) + suite
    return "\n".join(lignes) + ("\n" if texte.endswith("\n") else ""), remarques


def principal(arguments: list[str]) -> int:
    chemins = [Path(a) for a in arguments] + [CATALOGUE, IDEES][len(arguments):]
    cat = json.loads(chemins[0].read_text(encoding="utf-8"))
    avant = chemins[1].read_text(encoding="utf-8")
    try:
        apres, remarques = ecrire(cat, avant)
    except ValueError as e:
        print("REFUS", e)
        return 1
    for r in remarques:
        print("note", r)
    if apres != avant:
        chemins[1].write_text(apres, encoding="utf-8")
    print(f"{chemins[1].name} : {len(lignes_idees(apres))} idees, dont {sum(not h['ligne_existante'] for h in cat['hypotheses'])} du catalogue ; "
          + ("fichier ecrit" if apres != avant else "rien a changer"))
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
