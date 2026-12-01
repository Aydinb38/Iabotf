# Comparaison v14 (autre branche de développement) / v11

La v14 (fichier fourni par l'utilisateur, non versionné ici) a été traduite et compilée dans l'émulateur MQL5 du dépôt, en mode strict, sans erreur. Elle a ensuite été exécutée **dans les mêmes conditions que la v11** :
- EURUSD M1 réel 2007-2025 ;
- frais IC Markets Raw (≈ 1 pip) ;
- 2 000 au départ, levier 1:30.

Les rapports sont dans `reports/v14/`. Comparaison à risque égal : `outils/compare_equal_risk.py`.

## Ce qui différencie la v14

- **« Comité » de 12 variantes** : tendance H1 oui/non × amplitude de la veille ≥ 4/5/6 ATR × Bollinger > 1,5/2,0. La mise vaut risque × votes/12, avec 3 votes minimum. Les filtres sont plus larges, donc il y a **environ 1,75 fois plus de positions**.
- **Mise plus élevée** : Équilibré 0,40 % (contre 0,30 %), Maximum 0,60 %.
- **Pas de clôture partielle**, 5 min entre deux entrées (contre 15), pas d'entrée à 14 h, coupe-circuit à 30 %.
- **Sans les corrections de sécurité de la v11** :
  - renvoi d'ordre après un timeout (doublons possibles) ;
  - réarmement à chaque démarrage si le paramètre est resté sur true ;
  - pas de budget de perte journalière avant l'entrée ;
  - dépôts et retraits non suivis ;
  - pas de verrou de graphique.

## Résultats bruts (2007-2025, profils par défaut)

| | Positions | Profit factor | Résultat 19 ans | Drawdown max |
|---|---:|---:|---:|---:|
| v14 Prudent (0,25 %) | 18 997 | 1,41 | +2 097 % | 11,6 % |
| **v14 Équilibré (0,40 %)** | 20 388 | 1,39 | +14 259 % (≈ 30 %/an) | 19,2 % |
| v14 Maximum (0,60 %) | 20 855 | 1,37 | +123 809 % | 26,8 % |
| v11 Équilibré (0,30 %) | 11 733 | 1,39 | +3 131 % (≈ 20 %/an) | 10,4 % |
| **v11 Maximum (0,50 %)** | 10 784 | 1,36 | +20 366 % (≈ 32 %/an) | 14,9 % |

## À risque égal (mise ajustée pour un drawdown Monte Carlo p95 de 20 %)

| Période | v11 : rendement annuel | v14 : rendement annuel |
|---|---:|---:|
| 2007-2025 (19 ans) | **20,2 %** | 16,5 % |
| 2007-2014 | **29,3 %** | 17,8 % |
| 2015-2025 (période du test MT5 de l'utilisateur) | 19,0 % | 18,5 % |

Pour atteindre le même risque que la v11 Équilibré, la v14 doit être ramenée à **0,57 fois** sa mise Équilibré. Autrement dit, la v14 Équilibré prend environ 1,75 fois plus de risque.

## Risque de la v14 aux réglages par défaut (Monte Carlo par journées)

| | Drawdown p95 sur 2 ans | Probabilité d'un recul ≥ 20 % en 2 ans | Drawdown p95 sur 19 ans |
|---|---:|---:|---:|
| v14 Équilibré 0,40 % | 23,2 % | 11,3 % | 33,0 % |
| v11 Équilibré 0,30 % | 14,0 % | 0,5 % | 19,7 % |

## Données jamais vues (Dukascopy, 28/09 → 30/11/2026, profils Équilibré par défaut)

| | Positions | Profit factor | Résultat | Drawdown |
|---|---:|---:|---:|---:|
| v14 | 171 | 1,08 | +1,0 % | 6,5 % |
| v11 | 102 | 1,39 | +2,3 % | 3,3 % |

## Conclusion

Le solde plus élevé de la v14 vient de son exposition plus forte : plus de positions et une mise plus grosse. Il ne vient pas d'un meilleur avantage.
- À risque égal, la v14 fait au mieux jeu égal avec la v11 (2015-2025, sa période de réglage) et moins bien ailleurs.
- La v11 en **profil Maximum** dépasse la v14 Équilibré sur 19 ans : ≈ 32 %/an contre ≈ 30 %/an, avec un drawdown max de 14,9 % contre 19,2 %, et un Monte Carlo p95 de 29,6 % contre 33,0 %.
- L'idée du comité (moyenne de variantes voisines) est saine. Elle pourra être testée dans la v11 en walk-forward, à risque égal, avant toute adoption.
