"""Socle portable : heures, bougies et variables calculees a l'identique au laboratoire et dans MetaTrader 5.

Chaque calcul existe en deux ecritures qui sont la meme suite d'operations : une boucle simple en Python (numba) et son jumeau MQL5.
    heures.py      / Heures.mqh       heure de New York, journee de seance, fenetres du courtier, seance principale
    bougies.py     / Bougies.mqh      ticks -> bougies d'une minute du prix milieu
    primitives.py  / Primitives.mqh   fonctions courtes sur les bougies
    variables.py                      la table des variables, lue par l'evaluateur Python et par le generateur MQL5
    generer.py                        ecrit genere/Tables.mqh et genere/Variables.mqh (jamais modifies a la main)
Tout refaire : python3 -m labo.portable.essais. Rapport : rapports/etape3/preparation/socle_portable.md.
"""
