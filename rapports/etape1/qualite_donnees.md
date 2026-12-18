# Qualité de l'historique de ticks

Source : archive publique de ticks Exness (ticks.ex2archive.com). Verdict : **A_REVOIR**.

| Indice (Fusion) | Mois | Manquants | Ticks lus | Hors ordre | Doublons retirés | Aberrants retirés | Ticks/s 2019 → dernier | Horaire (min depuis 17:00 NY) | Mois décalés | Trous > 30 min en séance |
|---|---|---|---|---|---|---|---|---|---|---|
| USTEC (NAS100) | 89 (2019-08 → 2026-12) | 0 | 392 078 265 | 0 | 284 509 | 2 | 1.03 → 12.27 | [60  1440] | 36 | 39 |
| US500 (US500) | 89 (2019-08 → 2026-12) | 0 | 149 268 647 | 0 | 103 066 | 1 | 1.04 → 4.92 | [60  1440] | 36 | 31 |
| US30 (US30) | 89 (2019-08 → 2026-12) | 0 | 195 546 734 | 3 | 142 990 | 0 | 1.03 → 5.34 | [60  1440] | 36 | 30 |
| DE30 (GER40) | 89 (2019-08 → 2026-12) | 0 | 78 742 598 | 0 | 90 232 | 1 | 1.03 → 2.87 | [90  1440] | 82 | 28 |
| UK100 (UK100) | 89 (2019-08 → 2026-12) | 0 | 51 513 952 | 0 | 37 798 | 1 | 1.04 → 2.18 | [60  1440] | 44 | 26 |
| FR40 (FRA40) | 89 (2019-08 → 2026-12) | 0 | 59 757 276 | 0 | 55 547 | 20 | 1.08 → 2.44 | [90  1380] | 46 | 55 |
| STOXX50 (EUSTX50) | 89 (2019-08 → 2026-12) | 0 | 31 910 262 | 0 | 21 109 | 0 | 1.47 → 2.17 | [60  1380] | 82 | 364 |
| AUS200 (AUS200) | 89 (2019-08 → 2026-12) | 0 | 28 645 372 | 0 | 13 573 | 104 | 1.3 → 1.63 | [60  1440] | 48 | 1360 |
| JP225 (JP225) | 89 (2019-08 → 2026-12) | 0 | 96 971 163 | 0 | 82 514 | 43 | 1.38 → 3.57 | [120  1440] | 82 | 28 |
| HK50 (HK50) | 89 (2019-08 → 2026-12) | 0 | 59 125 829 | 0 | 27 935 | 26 | 1.02 → 1.2 | [120  1380] | 46 | 2863 |

Indices de Fusion sans historique de ticks public trouvé : NETH25, CA60, E35, CHINAH.

Détails complets : `rapports/etape1/qualite_donnees.json`.

## Points à revoir

- USTEC : 36 mois à l'horaire décalé
- US500 : 36 mois à l'horaire décalé
- US30 : 36 mois à l'horaire décalé
- DE30 : 82 mois à l'horaire décalé
- UK100 : 44 mois à l'horaire décalé
- FR40 : 46 mois à l'horaire décalé
- STOXX50 : 82 mois à l'horaire décalé
- AUS200 : 48 mois à l'horaire décalé
- JP225 : 82 mois à l'horaire décalé
- HK50 : 46 mois à l'horaire décalé
