#!/usr/bin/env python3
"""rapport_vers_csv.py — rend lisible un rapport du testeur de strategie MetaTrader 5.

Usage :
    python3 outils/mt5/rapport_vers_csv.py <rapport.htm | rapport.xml> <dossier_sortie>

Rapport .htm (test simple, ecrit en UTF-16 par MT5) :
    rapport_utf8.htm    le meme rapport en UTF-8
    resume.txt          les lignes "Nom: valeur" des parties Settings et Results
    ordres.csv          le tableau "Orders"
    transactions.csv    le tableau "Deals" (une ligne par transaction : c'est la liste des trades)

Rapport .xml (optimisation, format "XML Spreadsheet") :
    optimisation.csv    une ligne par passe (resultat, parametres...)

Limite connue : sans compte, le testeur ne demarre qu'en mode "calculs mathematiques",
ou les tableaux Orders et Deals sont vides. La lecture de tableaux NON vides n'a donc
pas pu etre verifiee sur un vrai rapport dans ce conteneur.
"""
import csv
import html
import os
import re
import sys


def lire_texte(chemin):
    """Lit un fichier MT5 : UTF-16 avec BOM le plus souvent, sinon UTF-8."""
    brut = open(chemin, "rb").read()
    if brut[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return brut.decode("utf-16")
    return brut.decode("utf-8-sig", errors="replace")


def nettoyer(cellule):
    """Enleve les balises et les espaces en trop d'une cellule HTML ou XML."""
    texte = re.sub(r"<[^>]+>", "", cellule)
    return re.sub(r"\s+", " ", html.unescape(texte)).strip()


def traiter_htm(texte, sortie):
    with open(os.path.join(sortie, "rapport_utf8.htm"), "w", encoding="utf-8") as f:
        f.write(texte)
    sans_style = re.sub(r"<style.*?</style>", "", texte, flags=re.S)
    lignes = []
    for ligne in re.findall(r"<tr[^>]*>(.*?)</tr>", sans_style, flags=re.S):
        cellules = [nettoyer(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", ligne, flags=re.S)]
        lignes.append(cellules)

    resume = []
    tableaux = {"Orders": [], "Deals": []}
    entetes = {}
    section = None          # None, "Orders" ou "Deals"
    for cellules in lignes:
        pleines = [c for c in cellules if c != ""]
        if len(pleines) == 1 and pleines[0] in tableaux:
            section = pleines[0]
            continue
        if section is None:
            # parties Settings / Results : des paires "Nom:" puis valeur
            i = 0
            while i < len(pleines):
                if pleines[i].endswith(":"):
                    valeur = pleines[i + 1] if i + 1 < len(pleines) and not pleines[i + 1].endswith(":") else ""
                    resume.append((pleines[i][:-1], valeur))
                    i += 2 if valeur != "" else 1
                else:
                    i += 1
            continue
        if section not in entetes:
            entetes[section] = pleines
            continue
        if not pleines:
            continue
        if cellules and cellules[0] != "":
            tableaux[section].append(cellules[: len(entetes[section])])
        else:
            # ligne de totaux en bas du tableau (commission, swap, profit, solde)
            resume.append(("Totaux " + section, " | ".join(pleines)))

    with open(os.path.join(sortie, "resume.txt"), "w", encoding="utf-8") as f:
        for nom, valeur in resume:
            f.write(f"{nom}: {valeur}\n")
    for section, fichier in (("Orders", "ordres.csv"), ("Deals", "transactions.csv")):
        with open(os.path.join(sortie, fichier), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(entetes.get(section, []))
            w.writerows(tableaux[section])
    cle = dict(resume)
    print(f"rapport lu : {len(tableaux['Orders'])} ordre(s), {len(tableaux['Deals'])} transaction(s)")
    for nom in ("Expert", "Symbol", "Period", "Inputs", "Initial Deposit", "Total Net Profit",
                "Total Trades", "Total Deals", "OnTester result"):
        if nom in cle:
            print(f"  {nom}: {cle[nom]}")


def traiter_xml(texte, sortie):
    lignes = []
    for ligne in re.findall(r"<Row[^>]*>(.*?)</Row>", texte, flags=re.S):
        lignes.append([nettoyer(c) for c in re.findall(r"<Cell[^>]*>(.*?)</Cell>", ligne, flags=re.S)])
    with open(os.path.join(sortie, "optimisation.csv"), "w", encoding="utf-8", newline="") as f:
        csv.writer(f, delimiter=";").writerows(lignes)
    print(f"rapport d'optimisation lu : {max(len(lignes) - 1, 0)} passe(s)")
    if lignes:
        print("  colonnes : " + ", ".join(lignes[0]))


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    chemin, sortie = sys.argv[1], sys.argv[2]
    os.makedirs(sortie, exist_ok=True)
    texte = lire_texte(chemin)
    if chemin.lower().endswith(".xml") or "<Workbook" in texte[:2000]:
        traiter_xml(texte, sortie)
    else:
        traiter_htm(texte, sortie)
    return 0


if __name__ == "__main__":
    sys.exit(main())
