# Changelog

## v12.00 — 1er décembre 2026

- Nouveau mode **v12 Multi** (par défaut) : comité de 12 variantes (tendance H1 oui/non × veille ≥ 4/5/6 ATR × Bollinger > 1,5/2,0). La mise vaut risque × votes/12, avec 3 votes minimum.
- Résultat : environ 24 % de positions en plus. À risque égal (Monte Carlo p95), 34,5 % par an contre 30,0 % pour la v14 sur 2007-2025 ; égalité sur 2015-2025.
- Clôture partielle désactivée par défaut : elle est moins bonne à risque égal avec des exécutions réalistes (l'émulateur la flattait).
- Profils v12 (mise à 12/12 votes) : 0,28 / 0,45 / 0,60 / 0,80 %, coupe-circuit 18 / 20 / 25 / 30 %. Les profils v11 (0,20 / 0,30 / 0,39 / 0,50 %) s'appliquent automatiquement en mode v11 Classique (`InpUseCommittee=false`).
- Préréglages : `IABot_EURUSD_{Prudent,Equilibre,Dynamique,Maximum}.set` (v12), `IABot_EURUSD_v11_*.set`, `IABot_EURUSD_HautePrecision.set` (v11).
- Données jamais vues (28/09-30/11/2026) : +4,5 % (HistData) et −1,6 % (Dukascopy). Résultat mitigé, à incuber en démo.
- Émulateur : `ArrayCopy`, `ArraySort`, `MathRand`. Outil `outils/compare_equal_risk.py`.

## v11.00 — 1er décembre 2026

- Revalidation complète :
  - walk-forward 2009-2025 : WFE 0,76, 79 % de fenêtres positives ;
  - voisinage : 100 % des réglages voisins rentables ;
  - Monte Carlo par journées, Sharpe dégonflé avec 500 essais, coûts +50/+100 % ;
  - holdout 28/09-13/11/2026 : PF 3,12, +5,4 %.
- Profils recalibrés : Prudent 0,20 %, Équilibré 0,30 %, Dynamique 0,39 %, Maximum 0,50 %. Préréglages avec coupe-circuit 15/20/25/30 % et nouveau préréglage « Haute précision ».
- Budget de perte du jour vérifié avant chaque entrée (`FitDailyBudget`).
- Pause des fêtes du 24/12 au 2/01 (`InpSkipYearEnd`).
- Commission par défaut de 6,5 (IC Markets Raw, compte EUR).
- Robustesse (revue indépendante, `docs/REVUE.md`) :
  - pas de renvoi après un timeout ;
  - réarmement sur front montant ;
  - suivi des dépôts et retraits ;
  - initialisation à la connexion ;
  - verrou d'un graphique par numéro magique ;
  - nouvel essai de fermeture et notification push à l'arrêt ;
  - bonne position retrouvée après l'ouverture ;
  - SL manquant reposé ;
  - validation des paramètres renforcée ;
  - partielle arrondie au plus proche.
- `OnTester` exporte les positions (dossier commun) pour `outils/validation.py`.
- Dates de la Fed jusqu'en mars 2027.
- Étudiés et rejetés : module BTC 7j/7, réoptimisation semestrielle, stop 3,5-4 ATR, niveaux ronds, veto des jours de forte hausse, plafond de risque ouvert.

## v10.1 — 20 novembre 2026

- Réinitialisation d'un sommet d'equity incohérent au démarrage.
