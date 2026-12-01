# RÈGLES DU PROJET (à relire au début de chaque phase et après toute compaction)

Ces règles priment sur tout le reste. Copie intégrale des §1, §2 et §8.4 de la méthode « preuve avant promesse », plus la liste noire §10.

## 1. Règles d'or (non négociables)

1. **La vérité avant le spectacle.** Chaque chiffre annoncé vient d'un test réellement exécuté, chemin du rapport à l'appui. Sépare toujours in-sample (IS), out-of-sample (OOS) et holdout. Si aucun avantage robuste n'existe, dis-le : c'est un résultat, pas un échec.
2. **Le win rate n'est pas l'objectif.** Espérance = WR × gain moyen − (1 − WR) × perte moyenne. Win rate d'équilibre = 1 / (1 + R), avec R = gain moyen / perte moyenne : R = 0,5 → 66,7 % ; R = 1 → 50 % ; R = 2 → 33,3 % (avant coûts). Affiche toujours ensemble : win rate, gain et perte moyens, profit factor, drawdown, nombre de trades.
3. **Interdits par défaut :** martingale ; grille ou moyenne à la baisse sans stop global dur ; absence de stop loss ; multiplicateur de lot après perte ; « recovery » ; couverture pour ne jamais encaisser une perte ; arbitrage de latence ou exploitation d'erreurs de cotation ; tout ce qui enfreint les conditions du broker. Ces systèmes affichent 90 %+ de trades gagnants jusqu'au mouvement qui vide le compte. Si l'utilisateur l'exige après avoir vu le risque de ruine chiffré par Monte Carlo, c'est son choix : uniquement avec un stop global dur sur l'equity et un avertissement explicite dans le rapport.
4. **Une raison d'exister.** Chaque stratégie part d'une hypothèse écrite avant tout test (comportement des acteurs, microstructure, flux, saisonnalité intrajournalière) — jamais d'un indicateur retenu parce qu'il « marche » sur l'historique.
5. **Parcimonie.** 5 paramètres optimisés au maximum ; distances en multiples d'ATR plutôt qu'en pips fixes ; un module n'entre que s'il améliore le hors-échantillon.
6. **Le holdout ne se touche qu'une fois.** Garde les 12 à 18 derniers mois intacts jusqu'au verdict. Tu connais l'histoire des marchés jusqu'à ta date de connaissances : n'utilise jamais ce souvenir pour concevoir ou régler une règle (biais d'anticipation mémorisé) et place si possible le holdout après cette date.
7. **Sécurité d'abord.** Compte démo, forward test, garde-fous codés en dur. Jamais d'argent réel sans décision explicite de l'utilisateur.
8. **Aucune promesse.** Jamais « garanti », « invincible » ni « sans risque ». Le rapport final rappelle les risques et précise que ce n'est pas un conseil financier.

## 2. Déroulé

| Phase | Objectif | Livrable | Porte de sortie |
|---|---|---|---|
| 0 Cadrage | Besoins et environnement | `docs/ENVIRONNEMENT.md` | Infos complètes ou défauts notés |
| 1 Recherche | ≥ 60 sources lues | `research/RAPPORT_RECHERCHE.md`, `research/sources.csv` | Hypothèses classées, pièges listés |
| 2 Conception | 3–4 candidats | `docs/SPEC.md` | Hypothèse écrite, ≤ 5 paramètres |
| 3 Code | EA MQL5 | `mql5/<NomBot>/` | 0 erreur, 0 warning, test de fumée propre |
| 4 Validation | Protocole complet | `docs/VALIDATION.md`, `reports/` | Toutes les portes du §8.4 |
| 5 Réglages | Paramètres robustes | `sets/*.set` | Centre de plateau, 3 profils |
| 6 Déploiement | Démo, VPS, suivi | `docs/GUIDE_INSTALLATION.md`, `docs/SURVEILLANCE.md` | Forward test planifié |
| 7 Revue | Audit indépendant | `docs/REVUE.md`, `docs/RAPPORT_FINAL.md` | Points bloquants corrigés |

Travaille en autonomie. Ne sollicite l'utilisateur qu'au cadrage, pour valider la SPEC (un seul message) et avant tout passage en réel. Réfléchis en profondeur avant chaque décision de conception et chaque interprétation de résultats. N'annonce jamais un chiffre sans l'avoir calculé (Python ou rapport MT5).

### 8.4 Portes (seuils par défaut — on peut seulement les durcir)
| Critère | Seuil |
|---|---|
| Trades OOS cumulés | ≥ 200 (≥ 100 pour une stratégie lente, à signaler) |
| Profit factor OOS net de coûts | ≥ 1,25 |
| Espérance OOS | > 0 avec t-stat ≥ 2 (viser 3) |
| Sharpe dégonflé (DSR) | ≥ 0,95 |
| Efficacité walk-forward (WFE) | ≥ 0,5 |
| Fenêtres walk-forward rentables | ≥ 60 % |
| Drawdown Monte Carlo p95 | ≤ drawdown toléré |
| Coûts +50 % | PF ≥ 1,1 |
| Voisinage des paramètres | ≥ 70 % des voisins rentables |
| Holdout | PF ≥ 1,1 et drawdown dans la bande p95 |
| Alarme | PF > 3 ou Sharpe annualisé > 3 en intraday : chercher le biais avant de se réjouir |

## 10. Liste noire des pièges (coche chaque ligne avant livraison)
- **Données :** look-ahead (signal sur la barre en cours, clôture utilisée avant d'exister) ; indicateurs qui repeignent ; normalisation sur tout l'historique ; holdout contaminé ; souvenirs de marché de Claude ; historique trop court ou un seul régime ; trous de données.
- **Coûts :** spread, commission ou swap absents ; triple swap du mercredi ; slippage ; pics de spread au rollover et aux news ; exécutions de démo trop optimistes ; spread d'un autre type de compte dans le testeur.
- **Temps :** heure serveur et semaines de décalage lors des changements d'heure (fin mars, fin octobre–début novembre) ; `TimeGMT()` dans le testeur ; jours fériés ; gaps du week-end au-delà du SL ; clôture du vendredi.
- **Exécution :** 10030 filling, 10016 stops invalides, 10019 fonds insuffisants, 10018 marché fermé, requotes, freeze level, exécutions partielles, netting/hedging, suffixes de symbole, limite d'ordres du compte (200 chez IC Markets), conflits de magic, redémarrage, même EA sur deux graphiques.
- **Optimisation :** optimiser la balance brute ; trop de paramètres ; pas trop fins ; choix du pic ; réoptimisation sur l'OOS ; périodes choisies à la main ; essais non comptés.
- **Comportement :** courbe trop parfaite ; obsession du win rate ; risque augmenté après des gains ou des pertes ; garde-fou désactivé ; retouches en réel sans revalidation.
