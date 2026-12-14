#!/usr/bin/env python3
"""genere_sets.py - ecrit les trois profils de reglages (.set) de l'EA a partir de ses inputs.

Toutes les valeurs viennent des defauts du code source (le candidat C6 tel que valide), sauf les trois parametres
de risque propres a chaque profil. Format et encodage d'un .set enregistre par MT5 : UTF-16 LE avec BOM, fins de
ligne CRLF, lignes "Nom=valeur||debut||pas||fin||N" pour les nombres, "Nom=valeur" pour les textes.

Usage : python3 -I outils/genere_sets.py [--ea mql5/IABot_Scalper/IABot_Scalper.mq5] [--sortie sets]
"""
import argparse
import os
import re

ENUMS = {"DIR_LONG": 1, "DIR_SHORT": -1, "ZONE_NEW_YORK": 0, "ZONE_LONDON": 1, "ZONE_FRANKFURT": 2,
         "ZONE_TOKYO": 3, "ZONE_SERVER": 4, "DST_US": 0, "DST_EU": 1, "DST_NONE": 2}

PROFILS = {
    "Prudent": {"InpRiskPct": "0.25", "InpMaxDDPct": "10.0", "InpMaxDailyLossPct": "2.0"},
    "Standard": {"InpRiskPct": "0.50", "InpMaxDDPct": "15.0", "InpMaxDailyLossPct": "2.0"},
    "Dynamique": {"InpRiskPct": "1.00", "InpMaxDDPct": "20.0", "InpMaxDailyLossPct": "2.0"},
}

LIGNE = re.compile(r'^input\s+(\w+)\s+(\w+)\s*=\s*(.+?);\s*//\s*(.*)$')


def lire_inputs(path):
    out = []
    with open(path, encoding="ascii") as f:
        for ligne in f:
            m = LIGNE.match(ligne.strip())
            if m:
                typ, nom, val, com = m.groups()
                out.append((typ, nom, val.strip().strip('"'), com.strip()))
    return out


def ligne_set(typ, nom, val):
    if typ == "string":
        return f"{nom}={val}"
    if typ == "bool":
        return f"{nom}={val}||false||0||true||N"
    if typ.startswith("ENUM_"):
        v = ENUMS[val] if val in ENUMS else int(val)
        return f"{nom}={v}||{v}||0||{v}||N"
    if typ in ("int", "long"):
        v = int(val)
        return f"{nom}={v}||{v}||1||{v * 10 if v else 10}||N"
    v = float(val)
    return f"{nom}={val}||{val}||{v / 10 if v else 0.1:.6f}||{v * 10 if v else 1:.6f}||N"


def lire_version(path):
    with open(path, encoding="ascii") as f:
        m = re.search(r'^#property\s+version\s+"([^"]+)"', f.read(), re.M)
    return m.group(1) if m else "?"


def main():
    ici = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--ea", default=os.path.join(ici, "..", "mql5", "IABot_Scalper", "IABot_Scalper.mq5"))
    ap.add_argument("--sortie", default=os.path.join(ici, "..", "sets"))
    a = ap.parse_args()
    inputs = lire_inputs(a.ea)
    version = lire_version(a.ea)
    noms = {n for _, n, _, _ in inputs}
    for p in PROFILS.values():
        assert set(p) <= noms, set(p) - noms
    os.makedirs(a.sortie, exist_ok=True)
    for prof, surcharge in PROFILS.items():
        lignes = [f"; IABot_Scalper v{version} - profil {prof} (candidat C6, NON VALIDE : demo uniquement)",
                  f"; risque {surcharge['InpRiskPct']} % par trade, arret definitif a {surcharge['InpMaxDDPct']} % de "
                  f"drawdown, perte du jour max {surcharge['InpMaxDailyLossPct']} %",
                  "; graphique : copier dans MQL5\\Presets puis Charger dans l'onglet Parametres de l'EA",
                  "; testeur : copier dans MQL5\\Profiles\\Tester puis Charger dans l'onglet Parametres"]
        for typ, nom, val, _ in inputs:
            lignes.append(ligne_set(typ, nom, surcharge.get(nom, val)))
        path = os.path.join(a.sortie, f"IABot_Scalper_{prof}.set")
        with open(path, "w", encoding="utf-16", newline="\r\n") as f:   # "utf-16" ecrit le BOM (LE sur x86)
            f.write("\n".join(lignes) + "\n")
        print(f"{path} : {len(inputs)} parametres")


if __name__ == "__main__":
    main()
