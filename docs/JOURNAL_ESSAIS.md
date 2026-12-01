# Journal des essais

Une ligne par variante testée. On ne supprime jamais un essai raté : leur nombre sert au Sharpe dégonflé (DSR).

## Comptage des essais pour le DSR

| Période | Essais indépendants estimés | Détail |
|---|---:|---|
| Sessions précédentes (v1 à v10.1, 16-20 nov. 2026) | ~450 | Environ 110 scripts de recherche dans `tools/research/`. Ils couvrent un balayage 24 h × 19 paires (`season24_all.csv`, 2 106 fenêtres), des grilles de paramètres v6-v7, de l'IA (GBM, logistique), des filtres de régime, des sorties, des modules d'après-midi (72 variantes) et des ordres limites. Des passes voisines très corrélées comptent pour une. |
| Cette session (v11, 1er déc. 2026) | ~40 | Détail ci-dessous. Les 576 combinaisons du walk-forward forment une seule famille déjà en place : elles comptent comme 1 essai de processus plus 4 paramètres réellement nouveaux. |
| **Total retenu pour le DSR** | **500** | Valeur prudente, arrondie vers le haut. |

## Essais de cette session

Les coûts suivent le modèle IC Markets Raw : spread des données − 0,8 pip, plancher 0,1 pip, plus 7 USD de commission par lot aller-retour. Le simulateur rapide est `tools/research/v14lib.py`, et R est pondéré par l'heure. Les périodes sont 2007-2018 (apprentissage historique de la v9), 2019-2025 et 2026 (avril-septembre).

| Date | Idée (hypothèse écrite avant le test) | Paramètres | Période | Trades | PF | Résultat / verdict |
|---|---|---|---|---:|---:|---|
| 01/12 | Référence v10.1 (émulateur, vrai code, spread des données, sans commission) | défauts | 2007-2025 | 11 902 | 1,36 | 72,9 % de gagnants, drawdown 13,6 %. Reproduit le README. |
| 01/12 | Fidélité du simulateur rapide face à l'émulateur | défauts | 2007-2025 | 11 919 | 1,36 | Nombre de trades et win rate identiques. Le simulateur rapide est plus prudent sur les sorties « dès que le seuil est atteint » (−0,026 R par trade). Il sert de référence prudente. |
| 01/12 | Walk-forward : réoptimisation tous les 6 mois sur les 24 mois précédents, centre de plateau | RSI {60..75}, Bollinger {1..2}, SL {2,5..3,5}, veille {0..8}, volatilité {0,9..1,2, off} | 2009-2025 OOS | 7 067 | 1,34 | WFE 0,76 ; 79 % des fenêtres positives ; t = 4,8 par jour. **L'avantage existe hors échantillon.** Réglages instables d'une fenêtre à l'autre, donc on ne réoptimise pas : les réglages fixes v10 font mieux (88 % des fenêtres positives). |
| 01/12 | Walk-forward, coûts +50 % | idem | 2009-2025 OOS | 5 643 | 1,36 | WFE 0,77 ; 76 % des fenêtres positives. Résiste aux coûts. |
| 01/12 | Voisinage de la v10 (±1 pas sur les 5 paramètres, 243 réglages) | 65 / 1,5 / 3,0 / 6 / 1,0 | 2007-2025 | – | 1,14 à 1,45 | **100 % des voisins rentables** et positifs sur les 3 sous-périodes. Plateau robuste (porte ≥ 70 %). |
| 01/12 | Médiane des choix du walk-forward | 65 / 2,0 / 3,5 / 8 / 0,9 | 2007-2025 | 3 079 | 1,55 | Gain total 2,7 fois plus faible ; à drawdown égal, moins bon que la v10. Rejeté. |
| 01/12 | Stop 3,5 ATR (choisi 26 fois sur 34 par le walk-forward) | SL 3,5 | 2007-2025 | 11 919 | 1,40 | Bat la v10 sur 19 semestres sur 38 seulement (pile ou face) ; 2026 : PF 1,05 contre 1,12. Rejeté. |
| 01/12 | Stop 4,0 ATR | SL 4,0 | 2007-2025 | 11 919 | 1,43 | Bat la v10 sur 14 semestres sur 38. Rejeté. |
| 01/12 | Haute précision : encaisser 70 % dès +0,7 R | partiel 0,7 R | 2007-2025 | 11 919 | 1,32 | **80,8 % de sorties gagnantes** (affichage MT5), mais −11 % de gain par an et −19 % de rendement à drawdown égal. Gardé comme **option** (préréglage « Haute précision »), pas par défaut. |
| 01/12 | Encaisser 70 % dès +0,5 R | partiel 0,5 R | 2007-2025 | 11 919 | 1,30 | 82,5 % de sorties gagnantes, −29 % de rendement à drawdown égal. Rejeté. |
| 01/12 | Encaisser 80 % dès +0,7 R | partiel 80 % / 0,7 R | 2007-2025 | 11 919 | 1,31 | Moins bon que 70 % / 0,7 R. Rejeté. |
| 01/12 | Partiel +0,7 R et break-even à 0,5 R | | 2007-2025 | 11 919 | 1,32 | 76,3 % par position, 82 % par sortie, −24 % de rendement. Rejeté. |
| 01/12 | Take profit 1 R sans partiel | TP 1 R | 2007-2025 | 11 919 | 1,33 | −14 % de rendement. Rejeté. |
| 01/12 | Take profit 0,7 R sans partiel | TP 0,7 R, BE 0,5 R | 2007-2025 | 11 919 | 1,28 | −36 % de rendement. Rejeté. |
| 01/12 | Sortie de 15 h dès +0,15 R (au lieu de +0,05 R) | minp 0,15 | 2007-2025 | 11 919 | 1,34 | Identique (−0,9 point de CAGR). Rejeté. |
| 01/12 | Niveaux ronds (Osler) : mieux vendre juste sous xx00/xx50, moins bien juste au-dessus | zones de 5 pips | 2007-2018 → 2019-2025 → 2026 | 11 919 | – | Effet favorable en 2007-2018 (+0,017 R), **inversé** en 2019-2025 (−0,025 R) et en 2026. Instable : rejeté. |
| 01/12 | Plafond de risque ouvert total (les 10 positions d'un jour sont un seul pari) | 3 à 8 × la mise | 2007-2025 | 7 492 à 11 749 | 1,33-1,36 | À drawdown Monte Carlo p95 égal (15 %), CAGR de 9,5 à 10,3 % contre 9,8 % sans plafond : bruit. Rejeté. |
| 01/12 | Veto « jour de forte hausse de l'euro » (sur-réactions qui se prolongent, A08/A09) | hausse du jour > 2 ou 3 ATR | 2007-2018 → 2019-2025 → 2026 | 9 000 à 10 300 | – | 2007-2018 : +0,001 R par trade ; 2019-2025 : −0,002 à −0,005 R ; 2026 : mieux (+0,04 à +0,08 R sur 200-250 trades). Sans effet sur 19 ans : rejeté, à **surveiller** au prochain contrôle trimestriel. |
| 01/12 | BTC 7j/7 — H1 saisonnalité horaire (3 meilleures / 3 pires heures) | | 2018-2022 → 2023-2026 | 10 917 / 8 399 | – | Apprentissage +1,2 pb (t 1,4), vérification **−3,2 pb (t −5,1)**. Rejeté. |
| 01/12 | BTC — H2 cassure de canal 24/48/96 h, achats ou deux sens, stop suiveur 2 ATR | 6 variantes | 2018-2022 → 2023-2026 | 320 à 1 588 | – | Négatif sur l'apprentissage (−6 à −16 pb), faiblement positif ensuite (t < 1,3). Rejeté. |
| 01/12 | BTC — H3 contre-tendance après une heure extrême (> 2 ou 3 ATR) | 2 variantes | 2018-2022 → 2023-2026 | 168 à 696 | – | Négatif partout. Rejeté. |
| 01/12 | Profils de risque recalibrés par Monte Carlo par journées (émulateur, 2 000, levier 1:30) | 0,20 / 0,30 / 0,39 / 0,50 % | 2007-2025 | ~11 900 | 1,34-1,38 | Voir `docs/VALIDATION.md`. Équilibré passe de 0,39 % à 0,30 %. |
| 01/12 | **Holdout** (une seule fois, réglages finaux) — HistData | Équilibré v11 | 28/09 → 13/11/2026 | 71 | 3,12 | +5,4 %, drawdown 2,5 %. Période favorable aux ventes (EURUSD de 1,17 à 1,10). |
| 01/12 | **Holdout complémentaire** — Dukascopy (spread réel) | Équilibré v11 | 28/09 → 30/11/2026 | 102 | 1,39 | +2,3 %, drawdown 3,3 % ; octobre à l'équilibre, novembre +2,2 %. |
| 01/12 | **v14 (autre branche)** dans l'émulateur, mêmes conditions | profils v14 | 2007-2025 | 20 388 | 1,39 | Équilibré +14 259 %, drawdown 19,2 %. À risque égal (MC p95 20 %) : 16,5 %/an contre 20,2 % pour la v11 (émulateur). Voir `docs/COMPARAISON_V14.md`. |
| 01/12 | « Plus de trades » à risque égal, simulateur prudent (19 variantes : 5 min, 20 positions par jour, sans partiel, comité v14, 8 h-14 h, 2/3/4/6 votes, 10 min…) | voir `docs/V12_MULTI.md` | 2007-2018 → 2019-2025 → 2026 | 564 à 1 539 par an | 1,33-1,45 | Plus de trades sans filtre : moins bien. Sans partiel : mieux (+2,7 points sur 2007-2018). **Comité + sans partiel (L) retenu**, à égalité avec J (v11 sans partiel) ; L donne plus de trades. |
| 01/12 | Voisinage de L (27 réglages) | votes 2-4 × 10/15/20 min × Bollinger 1,25-1,75 | idem | 405 à 1 222 par an | – | 100 % rentables sur chaque période ; rapport gain/risque stable (≈ 0,8). |
| 01/12 | **v12 (L dans le vrai code), 4 profils** | 0,28 / 0,45 / 0,60 / 0,80 % | 2007-2025 | ~14 000 | 1,36-1,39 | MC p95 15,3 / 19,8 / 24,5 / 29,7 %. Maximum : +15 409 % contre +14 259 % pour la v14 Équilibré ; à risque égal, 34,5 contre 30,0 %/an. |
| 01/12 | **Holdout v12** (une fois) | Équilibré / Maximum | 28/09 → 30/11/2026 | 121 / 113 | 0,78 / 0,72 | Dukascopy : −1,6 % / −3,5 %. HistData (jusqu'au 13/11) : +4,5 %, PF 2,44. Mitigé : porte franchie sur HistData seulement. |
