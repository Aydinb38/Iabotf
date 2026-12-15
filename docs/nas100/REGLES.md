# Règles du projet IABot NAS100 (« preuve avant promesse »)

Ces règles priment sur tout le reste. Elles sont relues au début de chaque phase.

## 1. Règles d'or (non négociables)

1. **La vérité avant le spectacle.** Chaque chiffre annoncé vient d'un test réellement exécuté, chemin du rapport à
   l'appui. On sépare toujours in-sample (IS), out-of-sample (OOS) et holdout. Si aucun avantage robuste n'existe, on
   le dit : c'est un résultat, pas un échec.
2. **Le win rate n'est pas l'objectif.** Espérance = WR × gain moyen − (1 − WR) × perte moyenne. Win rate d'équilibre
   = 1 / (1 + R), avec R = gain moyen / perte moyenne : R = 0,5 → 66,7 % ; R = 1 → 50 % ; R = 2 → 33,3 % (avant
   coûts). On affiche toujours ensemble : win rate, gain et perte moyens, profit factor, drawdown, nombre de trades.
3. **Interdits par défaut :** martingale ; grille ou moyenne à la baisse sans stop global dur ; absence de stop loss ;
   multiplicateur de lot après perte ; « recovery » ; couverture pour ne jamais encaisser une perte ; arbitrage de
   latence ou exploitation d'erreurs de cotation ; tout ce qui enfreint les conditions du broker. Ces systèmes
   affichent 90 %+ de trades gagnants jusqu'au mouvement qui vide le compte.
4. **Une raison d'exister.** Chaque stratégie part d'une hypothèse écrite avant tout test (comportement des acteurs,
   microstructure, flux, saisonnalité intrajournalière) — jamais d'un indicateur retenu parce qu'il « marche » sur
   l'historique.
5. **Parcimonie.** 5 paramètres optimisés au maximum ; distances en multiples d'ATR plutôt qu'en points fixes ; un
   module n'entre que s'il améliore le hors-échantillon.
6. **Le holdout ne se touche qu'une fois.** Les 12 à 18 derniers mois restent intacts jusqu'au verdict. Le souvenir
   de l'histoire des marchés ne sert jamais à concevoir ou régler une règle (biais d'anticipation mémorisé) ; le
   holdout est placé si possible après la date de connaissances du modèle.
7. **Sécurité d'abord.** Compte démo, forward test, garde-fous codés en dur. Jamais d'argent réel sans décision
   explicite de l'utilisateur.
8. **Aucune promesse.** Jamais « garanti », « invincible » ni « sans risque ». Le rapport final rappelle les risques
   et précise que ce n'est pas un conseil financier.

## 2. Déroulé

| Phase | Objectif | Livrable | Porte de sortie |
|---|---|---|---|
| 0 Cadrage | Besoins et environnement | `docs/nas100/ENVIRONNEMENT.md` | Infos complètes ou défauts notés |
| 1 Recherche | ≥ 60 sources lues | `research/nas100/RAPPORT_RECHERCHE.md`, `research/nas100/sources.csv` | Hypothèses classées, pièges listés |
| 2 Conception | 3–4 candidats | `docs/nas100/SPEC.md` | Hypothèse écrite, ≤ 5 paramètres |
| 3 Code | EA MQL5 | `MQL5/Experts/IABot/IABot_NAS100.mq5` | 0 erreur, 0 warning, test de fumée propre |
| 4 Validation | Protocole complet | `docs/nas100/VALIDATION.md`, `reports/nas100/` | Toutes les portes ci-dessous |
| 5 Réglages | Paramètres robustes | `MQL5/Presets/IABot_NAS100_*.set` | Centre de plateau, 3 profils |
| 6 Déploiement | Démo, VPS, suivi | `docs/nas100/GUIDE_INSTALLATION.md`, `docs/nas100/SURVEILLANCE.md` | Forward test planifié |
| 7 Revue | Audit indépendant | `docs/nas100/REVUE.md`, `docs/nas100/RAPPORT_FINAL.md` | Points bloquants corrigés |

## 8.4 Portes de validation (seuils par défaut — on peut seulement les durcir)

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

**En cas d'échec :** retour à la conception (3 cycles complets au maximum, tous les essais journalisés). Si rien ne
passe : livrer le meilleur candidat marqué **NON VALIDÉ**, déconseiller l'argent réel et proposer les pistes
suivantes. C'est une conclusion honnête et utile.
