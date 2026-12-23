# OPR classique : range figé des premières minutes

Mêmes données M1 et même spread que pour l'OPR dynamique. R = risque du trade (distance entre l'entrée et le stop). Une entrée par jour au plus, dans les trois premières heures ; tout est fermé 5 minutes avant la clôture.

## 1. US100 : les variantes classiques, période par période

### Coûts de référence : spread de 0,5 pb, sans glissement

| variante | risque médian (pb du prix) | 2013-2019 : R par trade | 2013-2019 : t | 2013-2019 : Sharpe | 2020-2023 : R par trade | 2020-2023 : t | 2020-2023 : Sharpe | 2024-2026 : R par trade | 2024-2026 : t | 2024-2026 : Sharpe |
|---|---|---|---|---|---|---|---|---|---|---|
| pour comparaison : OPR dynamique (configuration retenue) | - | - | 2.7 | 1.06 | - | 2.94 | 1.86 | - | 1.76 | 1.17 |
| range 15 min, ordre stop sur la borne, stop borne opposée, objectif 2R (la version la plus enseignée) | 34.2 | 0.0075 | 0.25 | 0.09 | 0.0686 | 1.72 | 0.78 | 0.0736 | 1.62 | 0.84 |
| range 15 min, clôture M5 hors du range, stop borne opposée, objectif 2R | 40.2 | -0.0147 | -0.53 | -0.19 | 0.0711 | 1.95 | 0.88 | 0.0583 | 1.42 | 0.74 |
| range 15 min, clôture M5 hors du range, stop borne opposée, sortie en fin de séance | 40.2 | -0.0181 | -0.58 | -0.21 | 0.0763 | 1.92 | 0.86 | 0.0523 | 1.15 | 0.6 |
| range 30 min, ordre stop sur la borne, stop borne opposée, objectif 2R | 44.1 | -0.0145 | -0.55 | -0.2 | 0.0773 | 2.22 | 1.0 | 0.0682 | 1.78 | 0.93 |
| range 60 min, ordre stop sur la borne, stop borne opposée, objectif 2R | 55.1 | -0.0103 | -0.46 | -0.17 | 0.0587 | 2.03 | 0.91 | 0.0302 | 0.96 | 0.5 |
| range 5 min, sens de la première bougie, stop borne opposée, sortie en fin de séance | 15.7 | 0.1208 | 1.84 | 0.66 | 0.1243 | 1.64 | 0.74 | 0.1602 | 1.52 | 0.79 |
| range 5 min, ordre stop sur la borne, stop au milieu du range, sortie en fin de séance | 10.8 | 0.2382 | 2.87 | 1.04 | 0.1647 | 1.76 | 0.79 | 0.131 | 1.25 | 0.65 |

### Coûts durcis : spread de 1 pb et glissement de 0,5 pb sur chaque ordre

| variante | risque médian (pb du prix) | 2013-2019 : R par trade | 2013-2019 : t | 2013-2019 : Sharpe | 2020-2023 : R par trade | 2020-2023 : t | 2020-2023 : Sharpe | 2024-2026 : R par trade | 2024-2026 : t | 2024-2026 : Sharpe |
|---|---|---|---|---|---|---|---|---|---|---|
| pour comparaison : OPR dynamique (configuration retenue) | - | - | 1.5 | 0.51 | - | 2.24 | 1.46 | - | 1.18 | 0.73 |
| range 15 min, ordre stop sur la borne, stop borne opposée, objectif 2R (la version la plus enseignée) | 35.2 | -0.0321 | -1.09 | -0.39 | 0.0489 | 1.24 | 0.56 | 0.0408 | 0.9 | 0.47 |
| range 15 min, clôture M5 hors du range, stop borne opposée, objectif 2R | 41.2 | -0.0468 | -1.7 | -0.61 | 0.0509 | 1.41 | 0.63 | 0.0303 | 0.74 | 0.39 |
| range 15 min, clôture M5 hors du range, stop borne opposée, sortie en fin de séance | 41.2 | -0.0497 | -1.64 | -0.59 | 0.0521 | 1.33 | 0.6 | 0.0252 | 0.57 | 0.29 |
| range 30 min, ordre stop sur la borne, stop borne opposée, objectif 2R | 45.2 | -0.0424 | -1.63 | -0.59 | 0.0582 | 1.69 | 0.76 | 0.0437 | 1.15 | 0.6 |
| range 60 min, ordre stop sur la borne, stop borne opposée, objectif 2R | 55.9 | -0.0295 | -1.33 | -0.48 | 0.0412 | 1.44 | 0.65 | 0.0139 | 0.44 | 0.23 |
| range 5 min, sens de la première bougie, stop borne opposée, sortie en fin de séance | 16.7 | 0.0162 | 0.27 | 0.1 | 0.057 | 0.79 | 0.35 | 0.0805 | 0.82 | 0.43 |
| range 5 min, ordre stop sur la borne, stop au milieu du range, sortie en fin de séance | 11.8 | 0.0849 | 1.13 | 0.41 | 0.0731 | 0.83 | 0.37 | 0.0287 | 0.29 | 0.15 |

Les deux dernières lignes ont un stop très serré : leur résultat dépend beaucoup du coût réel d'exécution (le coût se compte en fraction du risque, donc un stop deux fois plus serré double le poids des frais).

## 2. La version la plus enseignée (range 15 minutes, objectif 2R) sur chaque indice

| indice | 2013-2019 : trades | 2013-2019 : gagnants % | 2013-2019 : R par trade | 2013-2019 : t | 2013-2019 : Sharpe | 2020-2023 : trades | 2020-2023 : gagnants % | 2020-2023 : R par trade | 2020-2023 : t | 2020-2023 : Sharpe | 2024-2026 : trades | 2024-2026 : gagnants % | 2024-2026 : R par trade | 2024-2026 : t | 2024-2026 : Sharpe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US100 | 1666 | 39.6 | 0.0075 | 0.25 | 0.09 | 1002 | 42.2 | 0.0686 | 1.72 | 0.78 | 746 | 43.7 | 0.0736 | 1.62 | 0.84 |
| US500 | 1629 | 35.7 | -0.073 | -2.38 | -0.86 | 999 | 40.2 | 0.0598 | 1.43 | 0.64 | 746 | 39.0 | 0.0429 | 0.9 | 0.47 |
| US30 | 1627 | 38.8 | -0.0409 | -1.38 | -0.5 | 994 | 43.3 | 0.0652 | 1.66 | 0.75 | 740 | 40.5 | 0.0082 | 0.19 | 0.1 |
| US2000 | 196 | 39.8 | 0.0028 | 0.03 | 0.03 | 995 | 44.1 | 0.0375 | 1.03 | 0.46 | 740 | 42.0 | 0.0067 | 0.16 | 0.08 |
| GER40 | 1317 | 37.8 | 0.0021 | 0.06 | 0.02 | 1020 | 38.9 | 0.0206 | 0.52 | 0.25 | 766 | 37.7 | 0.0157 | 0.33 | 0.19 |
| FRA40 | 1376 | 36.7 | -0.0654 | -1.93 | -0.76 | 1009 | 38.5 | -0.0203 | -0.52 | -0.26 | 749 | 40.3 | 0.0118 | 0.25 | 0.15 |
| UK100 | 1363 | 40.3 | 0.0286 | 0.85 | 0.32 | 1000 | 38.2 | -0.0591 | -1.55 | -0.71 | 747 | 37.5 | -0.0511 | -1.13 | -0.59 |
| JP225 | 643 | 40.3 | -0.0371 | -0.81 | -0.29 | 1019 | 45.4 | 0.0628 | 1.74 | 0.78 | 755 | 42.9 | -0.0056 | -0.14 | -0.07 |

