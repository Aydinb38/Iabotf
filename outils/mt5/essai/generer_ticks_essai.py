#!/usr/bin/env python3
"""Fabrique un petit fichier de ticks ARTIFICIELS pour essayer la chaine MT5.

Ce ne sont PAS des prix de marche : une marche aleatoire reproductible (graine fixe)
qui ressemble a un indice a 2 decimales. Elle sert seulement a verifier que
l'import CSV -> symbole personnalise -> testeur fonctionne.

Format ecrit (celui lu par ImporterTicks.mq5) : temps_ms,bid,ask
  temps_ms = millisecondes depuis le 01/01/1970.

Exemple :
  python3 generer_ticks_essai.py --sortie /tmp/ticks_essai.csv --debut 2026-11-02 --jours 5
"""
import argparse
import datetime as dt
import math
import random


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sortie", required=True, help="fichier CSV a ecrire")
    ap.add_argument("--debut", default="2026-11-02", help="premier jour (AAAA-MM-JJ), un lundi de preference")
    ap.add_argument("--jours", type=int, default=5, help="nombre de jours ouvres a fabriquer")
    ap.add_argument("--prix", type=float, default=20000.0, help="prix de depart")
    ap.add_argument("--ecart-moyen-s", type=float, default=0.8, help="temps moyen entre deux ticks (secondes)")
    ap.add_argument("--graine", type=int, default=20261218, help="graine du hasard (meme graine = meme fichier)")
    a = ap.parse_args()

    rnd = random.Random(a.graine)
    jour = dt.datetime.strptime(a.debut, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
    prix = a.prix
    nb = 0
    faits = 0
    with open(a.sortie, "w", encoding="ascii", newline="\n") as f:
        f.write("temps_ms,bid,ask\n")
        while faits < a.jours:
            if jour.weekday() >= 5:          # samedi, dimanche : pas de cotation
                jour += dt.timedelta(days=1)
                continue
            t = jour.timestamp() + 3600.0    # cotation de 01:00 a 23:00
            fin = jour.timestamp() + 23 * 3600.0
            while True:
                pas = max(0.001, rnd.expovariate(1.0 / a.ecart_moyen_s))
                t += pas
                if t >= fin:
                    break
                heure = (t - jour.timestamp()) / 3600.0
                # un peu plus de mouvement l'apres-midi (ouverture americaine)
                activite = 1.0 + 1.5 * math.exp(-((heure - 15.5) ** 2) / 8.0)
                prix += rnd.gauss(0.0, 0.9 * activite * math.sqrt(pas))
                ecart = 1.0 + abs(rnd.gauss(0.0, 0.35))      # ecart achat/vente en points d'indice
                bid = round(prix, 2)
                ask = round(prix + ecart, 2)
                f.write(f"{int(round(t * 1000))},{bid:.2f},{ask:.2f}\n")
                nb += 1
            faits += 1
            jour += dt.timedelta(days=1)
    print(f"{nb} ticks ecrits dans {a.sortie}")


if __name__ == "__main__":
    main()
