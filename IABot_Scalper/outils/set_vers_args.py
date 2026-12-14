#!/usr/bin/env python3
"""set_vers_args.py - convertit un profil .set de MT5 en options --set de l'emulateur MQL5 du projet.

Lit un .set (UTF-16 LE avec BOM, fins de ligne CRLF, lignes "Nom=valeur||debut||pas||fin||N" ou "Nom=valeur") et
ecrit sur la sortie standard une option "--set" puis "Nom=valeur" par parametre, chaque mot termine par un octet
nul (lecture en bash : mapfile -d '' A < <(python3 -I outils/set_vers_args.py profil.set)). Le nombre de
parametres lus est ecrit sur la sortie d'erreur.

Usage : python3 -I outils/set_vers_args.py sets/IABot_Scalper_Prudent.set
"""
import sys


def main():
    if len(sys.argv) != 2:
        sys.exit("usage : python3 -I outils/set_vers_args.py profil.set")
    texte = open(sys.argv[1], "rb").read().decode("utf-16")
    n = 0
    for ligne in texte.splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith(";") or "=" not in ligne:
            continue
        nom, reste = ligne.split("=", 1)
        sys.stdout.write("--set\0%s=%s\0" % (nom, reste.split("||", 1)[0]))
        n += 1
    sys.stderr.write("%d parametres\n" % n)


if __name__ == "__main__":
    main()
