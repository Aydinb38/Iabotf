# OPR dynamique sur US100 : résultats de la configuration retenue

Configuration : zone de bruit apprise sur 14 séances (largeur x1), décisions toutes les 30 minutes à partir de 30 minutes après l'ouverture, sortie suiveuse, tout est fermé 5 minutes avant la clôture (pour Wall Street : de 10h00 à 15h30, fermeture à 15h55, heure de New York), stop de protection à 1 x la volatilité journalière. Profil Équilibré : volatilité visée 2 % par jour, exposition plafonnée à x4.

Coûts : spread médian de séance de 0.5 pb du prix (niveau d'aujourd'hui), payé à chaque aller-retour, sans glissement sauf mention contraire. Rendements composés, sans frais de financement (aucune position n'est gardée la nuit).

## 1. Par période

|  | trades | gagnants % | gain moyen (pb) | PF | rendement annuel % | Sharpe | drawdown max % | mois positifs % | mois médian % | pire mois % | pire jour % | années positives |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mise au point 2013-2019 | 1414 | 37.5 | 3.34 | 1.265 | 14.8 | 1.06 | 17.5 | 59.3 | 1.5 | -9.3 | -3.99 | 4/7 |
| Validation 2020-2023 | 898 | 43.8 | 6.15 | 1.337 | 27.22 | 1.86 | 7.9 | 72.9 | 2.41 | -3.8 | -4.12 | 4/4 |
| Hors échantillon 2024-2026 | 634 | 39.9 | 4.59 | 1.302 | 16.97 | 1.17 | 16.4 | 63.9 | 1.66 | -8.0 | -3.48 | 3/3 |

## 2. Par année

| année | trades | rendement % | Sharpe | drawdown max % | mois positifs | pire mois % | meilleur mois % |
|---|---|---|---|---|---|---|---|
| 2013 | 129 | -3.0 | -0.25 | 14.6 | 4/9 | -6.8 | 6.4 |
| 2014 | 215 | 26.2 | 1.68 | 8.4 | 9/12 | -5.9 | 7.6 |
| 2015 | 219 | 15.9 | 1.19 | 10.1 | 7/12 | -4.1 | 8.0 |
| 2016 | 223 | -0.8 | 0.02 | 17.5 | 6/12 | -9.3 | 7.7 |
| 2017 | 202 | 22.2 | 1.3 | 7.0 | 7/12 | -4.5 | 14.4 |
| 2018 | 225 | 52.7 | 2.62 | 9.8 | 9/12 | -5.7 | 11.1 |
| 2019 | 201 | -0.0 | 0.05 | 7.9 | 6/12 | -4.4 | 6.1 |
| 2020 | 219 | 23.4 | 1.47 | 7.9 | 8/12 | -3.3 | 7.3 |
| 2021 | 219 | 33.6 | 2.08 | 6.5 | 9/12 | -3.2 | 7.9 |
| 2022 | 256 | 20.6 | 1.59 | 4.9 | 8/12 | -1.4 | 4.9 |
| 2023 | 204 | 31.4 | 2.44 | 5.3 | 10/12 | -3.8 | 7.1 |
| 2024 | 217 | 32.1 | 2.36 | 5.7 | 10/12 | -3.0 | 8.2 |
| 2025 | 206 | 6.3 | 0.43 | 16.4 | 5/12 | -8.0 | 9.3 |
| 2026 | 211 | 13.4 | 1.13 | 7.2 | 8/12 | -7.1 | 6.0 |

## 3. Mois par mois (rendement en %)

| année | janv | févr | mars | avr | mai | juin | juil | août | sept | oct | nov | déc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2013 | -6.8 | 4.4 |  |  |  | -2.1 | -4.2 | -4.7 | -1.9 | 4.4 | 6.4 | 2.4 |
| 2014 | 3.1 | 3.9 | 2.2 | 6.5 | 0.4 | 1.1 | 7.6 | -2.9 | 5.4 | 4.9 | -5.9 | -2.0 |
| 2015 | -2.3 | -0.1 | 8.0 | -1.0 | 2.9 | 4.7 | 0.7 | 3.4 | -3.1 | -4.1 | 4.7 | 1.7 |
| 2016 | -2.5 | 1.5 | 3.9 | -0.6 | 4.7 | -9.3 | -1.2 | -5.6 | 7.7 | -4.4 | 3.3 | 2.8 |
| 2017 | -2.9 | 0.2 | 6.0 | -4.5 | 4.2 | 14.4 | -0.9 | 5.8 | -2.6 | 2.4 | 2.6 | -3.0 |
| 2018 | 6.1 | 3.4 | 6.9 | 4.5 | -5.7 | -1.9 | 8.9 | 3.0 | -3.3 | 11.1 | 5.2 | 6.2 |
| 2019 | 0.2 | -0.7 | 3.6 | -3.6 | -0.4 | 6.1 | -4.4 | 1.6 | 1.3 | -1.3 | -3.1 | 1.1 |
| 2020 | 3.4 | 3.0 | -3.0 | 0.9 | -3.3 | 5.8 | 3.6 | 1.5 | 7.3 | 5.1 | -0.7 | -1.6 |
| 2021 | 6.7 | -1.2 | 4.8 | 3.6 | 3.8 | 3.2 | 7.9 | -0.8 | -3.2 | 0.1 | 0.6 | 4.3 |
| 2022 | 0.1 | 2.3 | 0.5 | 4.3 | 4.9 | -0.9 | 2.4 | 3.2 | -0.7 | 4.7 | -0.4 | -1.4 |
| 2023 | 2.9 | 0.3 | 2.7 | 2.4 | 5.9 | 5.1 | 4.4 | 7.1 | -0.9 | 0.6 | 1.6 | -3.8 |
| 2024 | 3.4 | 0.1 | -0.9 | 6.5 | 0.7 | 0.3 | 8.2 | -3.0 | 3.2 | 3.4 | 0.8 | 6.2 |
| 2025 | -0.6 | 2.0 | 2.4 | 8.8 | -1.8 | -1.5 | -2.9 | -1.8 | -8.0 | 9.3 | 2.6 | -1.2 |
| 2026 | -7.1 | 2.4 | 6.0 | -0.6 | -2.8 | 3.5 | -3.1 | 2.2 | 3.0 | 5.1 | 3.5 | 1.3 |

Sur 165 mois : 106 positifs (64 %), médiane +1.7 %, meilleur +14.4 %, pire -9.3 %.

## 4. Résistance aux coûts d'exécution

| hypothèse | Mise 2013-2019 : gain moyen (pb) | Mise 2013-2019 : Sharpe | Mise 2013-2019 : rendement annuel % | Validation 2020-2023 : gain moyen (pb) | Validation 2020-2023 : Sharpe | Validation 2020-2023 : rendement annuel % | Hors 2024-2026 : gain moyen (pb) | Hors 2024-2026 : Sharpe | Hors 2024-2026 : rendement annuel % |
|---|---|---|---|---|---|---|---|---|---|
| spread 0.5 pb (référence) | 3.34 | 1.06 | 14.8 | 6.15 | 1.86 | 27.22 | 4.59 | 1.17 | 16.97 |
| spread 0,75 pb | 3.1 | 0.97 | 13.36 | 5.91 | 1.8 | 26.11 | 4.33 | 1.1 | 15.75 |
| spread 1 pb | 2.85 | 0.88 | 11.94 | 5.67 | 1.73 | 25.02 | 4.07 | 1.02 | 14.55 |
| spread 1,5 pb | 2.37 | 0.7 | 9.15 | 5.2 | 1.6 | 22.86 | 3.56 | 0.88 | 12.19 |
| spread 0.5 pb + glissement 0,25 pb par ordre | 2.85 | 0.88 | 11.85 | 5.65 | 1.73 | 24.88 | 4.09 | 1.03 | 14.58 |
| spread 0.5 pb + glissement 0,5 pb par ordre | 2.35 | 0.69 | 8.97 | 5.15 | 1.59 | 22.58 | 3.59 | 0.88 | 12.24 |
| spread 0.5 pb + glissement 1 pb par ordre | 1.36 | 0.31 | 3.42 | 4.15 | 1.31 | 18.11 | 2.6 | 0.59 | 7.71 |
| spread 1 pb + glissement 0,5 pb par ordre | 1.86 | 0.51 | 6.25 | 4.67 | 1.46 | 20.46 | 3.08 | 0.73 | 9.93 |
| spreads enregistrés à l'époque | 1.27 | 0.26 | 2.66 | 5.63 | 1.73 | 24.94 | 4.51 | 1.15 | 16.55 |
| sans aucun coût (brut) | 3.84 | 1.25 | 17.81 | 6.62 | 1.99 | 29.46 | 5.11 | 1.33 | 19.5 |

## 5. Profils de risque

|  | rendement annuel % | Sharpe | drawdown max % | mois positifs % | mois médian % | pire mois % | pire jour % | années positives |
|---|---|---|---|---|---|---|---|---|
| Prudent (1 %/jour, max x2) - Mise au point 2013-2019 | 7.42 | 1.06 | 9.1 | 59.3 | 0.76 | -4.7 | -2.0 | 5/7 |
| Prudent (1 %/jour, max x2) - Validation 2020-2023 | 13.04 | 1.86 | 4.0 | 72.9 | 1.21 | -1.9 | -2.06 | 4/4 |
| Prudent (1 %/jour, max x2) - Hors échantillon 2024-2026 | 8.42 | 1.17 | 8.5 | 63.9 | 0.84 | -4.1 | -1.74 | 3/3 |
| Équilibré (2 %/jour, max x4) - Mise au point 2013-2019 | 14.8 | 1.06 | 17.5 | 59.3 | 1.5 | -9.3 | -3.99 | 4/7 |
| Équilibré (2 %/jour, max x4) - Validation 2020-2023 | 27.22 | 1.86 | 7.9 | 72.9 | 2.41 | -3.8 | -4.12 | 4/4 |
| Équilibré (2 %/jour, max x4) - Hors échantillon 2024-2026 | 16.97 | 1.17 | 16.4 | 63.9 | 1.66 | -8.0 | -3.48 | 3/3 |
| Dynamique (3 %/jour, max x6) - Mise au point 2013-2019 | 22.09 | 1.06 | 25.2 | 59.3 | 2.22 | -13.6 | -5.99 | 4/7 |
| Dynamique (3 %/jour, max x6) - Validation 2020-2023 | 42.55 | 1.86 | 11.6 | 72.9 | 3.6 | -5.7 | -6.17 | 4/4 |
| Dynamique (3 %/jour, max x6) - Hors échantillon 2024-2026 | 25.59 | 1.17 | 23.7 | 63.9 | 2.46 | -11.9 | -5.22 | 3/3 |
| Maximum (4 %/jour, max x8) - Mise au point 2013-2019 | 29.21 | 1.06 | 32.3 | 59.3 | 2.92 | -17.8 | -7.99 | 4/7 |
| Maximum (4 %/jour, max x8) - Validation 2020-2023 | 59.03 | 1.86 | 15.3 | 72.9 | 4.79 | -7.6 | -8.23 | 4/4 |
| Maximum (4 %/jour, max x8) - Hors échantillon 2024-2026 | 34.23 | 1.17 | 30.5 | 63.9 | 3.24 | -15.6 | -6.96 | 3/3 |

## 6. Variantes (pour mémoire : aucune n'est retenue pour sa performance)

| variante | Mise 2013-2019 : trades | Mise 2013-2019 : Sharpe | Mise 2013-2019 : drawdown % | Validation 2020-2023 : trades | Validation 2020-2023 : Sharpe | Validation 2020-2023 : drawdown % | Hors 2024-2026 : trades | Hors 2024-2026 : Sharpe | Hors 2024-2026 : drawdown % |
|---|---|---|---|---|---|---|---|---|---|
| configuration retenue | 1414 | 1.06 | 17.5 | 898 | 1.86 | 7.9 | 634 | 1.17 | 16.4 |
| sans stop de protection | 1412 | 1.05 | 19.0 | 897 | 1.88 | 7.1 | 634 | 1.13 | 17.5 |
| stop à 0,5 x volatilité | 1443 | 1.11 | 14.5 | 907 | 1.92 | 7.4 | 643 | 1.11 | 14.2 |
| stop à 2 x volatilité | 1412 | 1.05 | 19.0 | 897 | 1.88 | 7.1 | 634 | 1.13 | 17.5 |
| tout fermer à 15h59 | 1414 | 1.13 | 17.7 | 898 | 1.59 | 11.3 | 634 | 1.24 | 16.3 |
| zone apprise sur 10 séances | 1457 | 0.93 | 19.7 | 897 | 1.96 | 6.7 | 650 | 0.93 | 18.1 |
| zone apprise sur 20 séances | 1378 | 1.22 | 18.1 | 852 | 1.81 | 7.2 | 632 | 1.02 | 13.3 |
| zone x0,8 | 1697 | 0.95 | 22.6 | 1046 | 2.05 | 5.7 | 735 | 0.78 | 16.8 |
| zone x1,2 | 1185 | 1.14 | 17.2 | 760 | 1.55 | 7.5 | 543 | 1.08 | 15.7 |
| décisions toutes les 15 minutes | 1905 | 1.2 | 11.8 | 1221 | 1.57 | 8.6 | 821 | 0.76 | 17.8 |
| décisions toutes les 60 minutes | 1054 | 1.21 | 16.9 | 664 | 1.73 | 9.6 | 465 | 1.33 | 15.9 |

## 7. Et si le robot décidait à d'autres minutes ?

Les décisions sont prises aux heures et demi-heures rondes (10h00, 10h30...). Pour mesurer ce que cela doit au hasard, la même stratégie est rejouée avec une grille décalée de 1 à 29 minutes (10h01, 10h31... puis 10h02, 10h32...). Le décalage d'une minute sert aussi de test de retard d'exécution.

| grille | Mise 2013-2019 : Sharpe | Mise 2013-2019 : gain moyen (pb) | Validation 2020-2023 : Sharpe | Validation 2020-2023 : gain moyen (pb) | Hors 2024-2026 : Sharpe | Hors 2024-2026 : gain moyen (pb) |
|---|---|---|---|---|---|---|
| grille retenue (minutes rondes) | 1.06 | 3.34 | 1.86 | 6.15 | 1.17 | 4.59 |
| décalée d'une minute | 0.77 | 2.51 | 1.78 | 5.77 | 0.81 | 3.54 |
| moyenne des 30 grilles | 0.89 | 3.02 | 1.64 | 5.19 | 0.84 | 3.34 |
| la moins bonne des 30 | 0.48 | 2.12 | 1.18 | 3.23 | 0.48 | 1.77 |
| la meilleure des 30 | 1.18 | 4.0 | 2.04 | 6.81 | 1.2 | 5.0 |
| rang de la grille retenue (1 = meilleure) | 2/30 | 5/30 | 6/30 | 6/30 | 2/30 | 3/30 |

## 8. Achats et ventes séparément

| sens | Mise 2013-2019 : trades | Mise 2013-2019 : gain moyen (pb) | Mise 2013-2019 : Sharpe | Mise 2013-2019 : rendement annuel % | Validation 2020-2023 : trades | Validation 2020-2023 : gain moyen (pb) | Validation 2020-2023 : Sharpe | Validation 2020-2023 : rendement annuel % | Hors 2024-2026 : trades | Hors 2024-2026 : gain moyen (pb) | Hors 2024-2026 : Sharpe | Hors 2024-2026 : rendement annuel % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| achats et ventes (retenu) | 1414 | 3.34 | 1.06 | 14.8 | 898 | 6.15 | 1.86 | 27.22 | 634 | 4.59 | 1.17 | 16.97 |
| achats seulement | 748 | 3.4 | 0.99 | 8.1 | 476 | 9.79 | 2.13 | 18.78 | 329 | 3.76 | 0.92 | 7.55 |
| ventes seulement | 666 | 3.28 | 0.59 | 6.2 | 422 | 2.04 | 0.7 | 7.11 | 305 | 5.48 | 0.77 | 8.74 |

## 9. Les autres indices avec exactement les mêmes règles

Chaque indice est testé sur sa propre séance (ouverture de sa bourse), puis les indices européens sur la séance de Wall Street. Spread : niveau d'aujourd'hui de chaque indice.

| indice | spread (pb) | Mise 2013-2019 : trades | Mise 2013-2019 : gain moyen (pb) | Mise 2013-2019 : Sharpe | Mise 2013-2019 : rendement annuel % | Mise 2013-2019 : drawdown % | Validation 2020-2023 : trades | Validation 2020-2023 : gain moyen (pb) | Validation 2020-2023 : Sharpe | Validation 2020-2023 : rendement annuel % | Validation 2020-2023 : drawdown % | Hors 2024-2026 : trades | Hors 2024-2026 : gain moyen (pb) | Hors 2024-2026 : Sharpe | Hors 2024-2026 : rendement annuel % | Hors 2024-2026 : drawdown % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US100 | 0.5 | 1414 | 3.34 | 1.06 | 14.8 | 17.5 | 898 | 6.15 | 1.86 | 27.22 | 7.9 | 634 | 4.59 | 1.17 | 16.97 | 16.4 |
| US500 | 0.75 | 1470 | 0.5 | 0.3 | 3.13 | 28.2 | 881 | 3.83 | 1.65 | 25.63 | 12.4 | 697 | 0.91 | 0.31 | 3.45 | 24.1 |
| US30 | 0.45 | 1424 | 0.24 | 0.1 | 0.5 | 21.6 | 937 | -0.11 | 0.27 | 2.82 | 29.7 | 692 | 0.85 | 0.23 | 2.12 | 22.4 |
| US2000 | 1.38 | 180 | -2.61 | -0.87 | -11.91 | 15.2 | 1029 | -5.91 | -1.01 | -13.16 | 46.8 | 699 | -4.1 | -0.81 | -12.17 | 43.8 |
| GER40 | 0.56 | 1398 | -0.58 | -0.03 | -1.15 | 24.0 | 1083 | -0.73 | 0.19 | 1.82 | 25.9 | 860 | 1.78 | 0.97 | 13.65 | 14.1 |
| FRA40 | 1.37 | 1515 | -1.66 | -0.58 | -8.35 | 51.1 | 1146 | -2.33 | -0.76 | -12.26 | 40.6 | 879 | -1.73 | -0.67 | -10.05 | 35.9 |
| UK100 | 1.11 | 1536 | -0.17 | 0.03 | -0.51 | 38.7 | 1087 | -2.09 | -1.1 | -17.21 | 58.5 | 822 | -0.43 | -0.07 | -2.01 | 22.8 |
| JP225 | 1.35 | 463 | 0.9 | 0.23 | 0.73 | 12.7 | 784 | 2.5 | 1.11 | 11.43 | 12.1 | 573 | -0.56 | -0.09 | -1.54 | 20.7 |
| GER40 (séance de Wall Street) | 0.56 | 929 | 0.69 | 0.46 | 3.16 | 13.2 | 777 | -0.48 | -0.17 | -2.18 | 19.5 | 608 | 1.09 | 0.47 | 4.17 | 13.8 |
| FRA40 (séance de Wall Street) | 1.37 | 942 | -1.78 | -0.9 | -7.06 | 45.2 | 741 | -0.8 | -0.26 | -2.67 | 20.8 | 584 | -1.21 | -0.7 | -7.56 | 27.3 |
| UK100 (séance de Wall Street) | 1.11 | 967 | -1.07 | -0.58 | -4.78 | 41.5 | 810 | -2.25 | -1.47 | -13.42 | 47.9 | 626 | -1.05 | -0.8 | -8.57 | 31.3 |

## 10. À quoi s'attendre sur 3 ans : 5 000 tirages au sort

Les journées du backtest (toutes périodes réunies) sont tirées au sort par blocs d'une dizaine de jours pour fabriquer 5 000 parcours de 3 ans. « Avantage divisé par deux » : la même chose en retirant à chaque journée la moitié du gain moyen, pour le cas où le réel ferait deux fois moins bien que le backtest.

| hypothèse | profil | rendement annuel médian % | 1 cas sur 20 fait moins de (% par an) | 1 cas sur 20 fait plus de (% par an) | 3 ans perdants (% des cas) | années perdantes % | mois perdants % | creux médian % | creux dépassé 1 fois sur 20 % |
|---|---|---|---|---|---|---|---|---|---|
| comme le backtest | Prudent | 9.5 | 3.2 | 16.2 | 0.6 | 7.2 | 34.4 | 5.8 | 10.4 |
| comme le backtest | Équilibré | 19.4 | 6.0 | 34.3 | 0.7 | 7.7 | 34.7 | 11.5 | 20.0 |
| comme le backtest | Dynamique | 29.5 | 8.4 | 54.3 | 0.8 | 8.2 | 35.0 | 16.8 | 28.8 |
| comme le backtest | Maximum | 39.8 | 10.4 | 76.4 | 0.9 | 8.7 | 35.3 | 21.9 | 36.8 |
| avantage divisé par deux | Prudent | 4.5 | -1.5 | 10.9 | 11.5 | 23.9 | 43.4 | 7.8 | 14.5 |
| avantage divisé par deux | Équilibré | 8.7 | -3.4 | 22.4 | 12.8 | 25.1 | 43.7 | 15.2 | 27.3 |
| avantage divisé par deux | Dynamique | 12.6 | -5.8 | 34.2 | 14.1 | 26.4 | 44.1 | 22.1 | 38.7 |
| avantage divisé par deux | Maximum | 16.1 | -8.4 | 46.4 | 15.3 | 27.6 | 44.4 | 28.7 | 48.4 |

## 11. Et si le robot fermait à une autre minute ?

Le robot ferme tout 5 minutes avant la clôture (15h55 à New York). Pour mesurer ce que ce choix doit au hasard, la même stratégie est rejouée avec une fermeture à chaque minute de 15h30 à 15h59.

| fermeture | Mise 2013-2019 : Sharpe | Mise 2013-2019 : gain moyen (pb) | Validation 2020-2023 : Sharpe | Validation 2020-2023 : gain moyen (pb) | Hors 2024-2026 : Sharpe | Hors 2024-2026 : gain moyen (pb) |
|---|---|---|---|---|---|---|
| fermeture retenue (15h55) | 1.06 | 3.34 | 1.86 | 6.15 | 1.17 | 4.59 |
| fermeture à 15h59 | 1.13 | 3.61 | 1.59 | 5.08 | 1.24 | 4.87 |
| fermeture à 15h50 | 1.06 | 3.26 | 1.69 | 5.02 | 1.12 | 4.48 |
| fermeture à 15h45 | 1.1 | 3.37 | 1.54 | 4.33 | 1.34 | 5.33 |
| moyenne des 30 minutes | 1.05 | 3.24 | 1.65 | 4.9 | 1.29 | 4.97 |
| la moins bonne des 30 | 0.95 | 2.89 | 1.48 | 4.05 | 1.01 | 4.05 |
| la meilleure des 30 | 1.13 | 3.61 | 1.86 | 6.15 | 1.45 | 5.49 |
| rang de la fermeture retenue (1 = meilleure) | 14/30 | 13/30 | 1/30 | 1/30 | 25/30 | 25/30 |

