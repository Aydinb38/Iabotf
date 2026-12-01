# Rapport final — IABot EURUSD v11 (1er décembre 2026)

## Verdict : VALIDÉ pour la démo, puis le réel au profil Prudent ou Équilibré (sur votre décision)

Toutes les portes de validation sont franchies (`docs/VALIDATION.md`, section 7) :
- walk-forward hors échantillon ;
- Sharpe dégonflé avec 500 essais comptés ;
- Monte Carlo par journées ;
- coûts +50 % ;
- voisinage des paramètres ;
- données jamais vues.

**Ce n'est pas une garantie.** C'est un avantage statistique réel mais modeste, qui dépend des frais et peut s'éroder.

## Le robot en 5 lignes

1. Il **vend l'EURUSD** sur les rebonds rapides et « étirés » de 8 h à 15 h, heure serveur (7 h-14 h à Paris), du mardi au vendredi. C'est le moment où l'euro tend à faiblir face au dollar, un effet mesuré par 5 équipes de chercheurs entre 1977 et 2026.
2. **Avant chaque trade, il vérifie 10 conditions en temps réel** : calendrier (Fed, fin de mois, fêtes), annonces économiques, volatilité, amplitude de la veille, spread, RSI, Bollinger, positions ouvertes, budget de perte du jour.
3. Chaque position a un **stop loss posé immédiatement** (3 ATR). Le robot passe au break-even à +0,7 R, **encaisse 70 % à +1 R** et vise 2 R ; il sort au plus tard à 17 h.
4. La mise est **pondérée selon l'heure** (×1,5 à 8 h … ×0,2 à 14 h). Les profils vont de 0,20 % à 0,50 % de base, et une journée ne peut jamais perdre plus de 3 %, même si tous les stops sont touchés.
5. **Coupe-circuit** : arrêt définitif, positions fermées et notification sur votre téléphone si le capital recule de 15, 20, 25 ou 30 % (selon le profil) depuis son plus haut.

## Ce que vous m'avez demandé, et la réponse honnête

| Votre demande | Réponse |
|---|---|
| « Le meilleur bot du monde », « me rendre millionnaire » avec 2 000 € | **Impossible à promettre, et personne ne le peut honnêtement.** Les régulateurs (CFTC, AMF, FCA) considèrent les promesses de 5 à 15 % par mois comme un signe d'escroquerie. Les fonds professionnels font 10 à 20 % par an. Même à 20 % par an, sans aucune mauvaise surprise, 2 000 € deviennent 1 000 000 € en **34 ans** environ. Aller plus vite oblige à prendre plus de risque, ce qui finit par vider le compte (martingales, grilles : 90 % de trades gagnants jusqu'au jour de la ruine). |
| Win rate de plus de 80 % | Le robot gagne **environ 74 % de ses positions**. MT5 en affiche 78-79 %, car il compte chaque encaissement partiel comme un trade. Le préréglage **« Haute précision »** affiche environ **81 %**, mais rapporte environ 11 % de moins par an. Un win rate élevé n'est pas un gage de gain : le robot est rentable parce que l'ensemble gains moins pertes est positif. |
| Rendement mensuel maximal | Profil Équilibré, 2 000 € : sur 19 ans (en échantillon), mois médian **+1,6 %**, 7 mois sur 10 positifs, pire mois −5,4 %. Le test le plus honnête (walk-forward) donne environ **la moitié**. Les profils Dynamique et Maximum rapportent plus, avec des reculs plus durs. |
| Analyse en temps réel de tout (graphique, annonces, indicateurs) et prédictions | Le panneau affiche en direct : tendances M5/H1/H4/D1, ADX, MACD, RSI, Bollinger, pivots, volatilité, calendrier MT5, statistique de réussite selon l'heure, et la liste des 10 contrôles. Les « prédictions » sont des **règles statistiques apprises sur 19 ans et vérifiées sur des données jamais vues**. Des modèles d'apprentissage automatique ont été testés : leur pouvoir prédictif est trop faible (AUC 0,52-0,54). Dans une expérience en argent réel (Alpha Arena), 4 grands modèles d'IA sur 6 ont perdu de 30 à 63 % en 17 jours. |
| 24 h/24, 7 j/7 | Le robot tourne en continu sur un VPS et surveille le marché, mais il **ne trade que lorsque l'avantage existe**. La nuit, l'après-midi américain et le week-end sont perdants ou fermés. Un **module crypto BTC 7j/7** a été étudié (3 hypothèses, 9 variantes) : **aucune n'est rentable hors échantillon**, donc il n'est pas ajouté. |
| Tout étudier (forums, articles, vidéos) | Environ 110 sources réellement lues sur 126 listées : articles scientifiques, praticiens, régulateurs, retours d'expérience, documentation MQL5 et IC Markets (`research/RAPPORT_RECHERCHE.md`). Aucune vidéo n'a pu être « regardée » ; seules des notes d'émission étaient disponibles. |
| Tester et optimiser chaque étape | 20 variantes ont été testées et journalisées dans cette session (`docs/JOURNAL_ESSAIS.md`), environ 500 en tout. Seules les améliorations prouvées sont gardées. Elles portent surtout sur le **risque** : mises recalibrées, budget journalier, pause des fêtes, 13 corrections de robustesse. La logique de trading de la v10 reste la meilleure trouvée. |

## Résultats

| | Positions | Gagnantes | Profit factor | Résultat | Drawdown max |
|---|---:|---:|---:|---:|---:|
| 2007-2025, Équilibré, 2 000 au départ, frais IC Raw (en échantillon) | 11 733 | 74,2 % | 1,39 | +3 131 % (≈ 20 % par an) | 10,4 % |
| Walk-forward 2009-2025 (hors échantillon, réglages réoptimisés à l'aveugle) | 7 067 | 74,9 % | 1,34 | ≈ 10 % par an à 0,30 % | – |
| **Holdout HistData 28/09 → 13/11/2026** (jamais vu, testé une fois) | 71 | 76,1 % | 3,12 | **+5,4 %** (+108 €) | 2,5 % |
| **Holdout Dukascopy 28/09 → 30/11/2026** (flux ECN, spread réel) | 102 | 68,6 % | 1,39 | **+2,3 %** (+46 €) | 3,3 % |

Le holdout est positif sur les deux flux de données, mais court, et l'EURUSD a baissé pendant cette période, ce qui aide un robot vendeur. Le résultat Dukascopy (octobre à l'équilibre, novembre positif) est le plus représentatif. Il ne faut pas en tirer un rendement « normal ».

### Monte Carlo (journées tirées au hasard, 2 000 €, sur 1 an)

| Profil | Gain médian sur 1 an | 5 % des cas pires que | Drawdown p95 | Probabilité de finir l'année en perte | Coupe-circuit |
|---|---:|---:|---:|---:|---:|
| Prudent (0,20 %) | +13,8 % | +1,0 % | 8,1 % | 3,8 % | 15 % |
| **Équilibré (0,30 %)** | **+20,7 %** | +1,2 % | 11,7 % | 4,0 % | 20 % |
| Dynamique (0,39 %) | +27,3 % | +1,7 % | 14,7 % | 3,9 % | 25 % |
| Maximum (0,50 %) | +33,2 % | +0,8 % | 18,5 % | 4,5 % | 30 % |

**Attentes réalistes : divisez ces gains par deux.** En Équilibré, c'est environ **+10 % par an**, soit environ **+200 € la première année sur 2 000 €**, avec des reculs de 10 à 20 % possibles et une année négative possible. Ce sont des ordres de grandeur, pas des promesses.

## Mon conseil de réglage pour vous

1. **Démo IC Markets Raw (EUR, 2 000 €), profil Équilibré, pendant au moins 3 mois** et 50 positions. Comparez chaque mois aux repères de `docs/SURVEILLANCE.md`.
2. Si la démo est dans les repères et **si vous le décidez**, passez en réel en **profil Prudent** les 3 premiers mois, puis en Équilibré.
3. N'utilisez **Dynamique** que si un recul de 25 % (500 €) ne vous fait pas arrêter le robot au pire moment. **Maximum** est réservé à un capital que vous acceptez de perdre en grande partie.

## Risques principaux

- **Avantage mince** : environ +0,1 R par trade (2-3 pips). Un courtier plus cher (> 1,5 pip par trade) en mange une grande partie.
- **Érosion** : l'effet de séance a déjà diminué de moitié depuis sa publication ; 2024 a été faible.
- **Positions liées** : jusqu'à 10 ventes le même jour forment un seul pari. Une mauvaise journée les touche toutes, d'où le budget journalier de 3 %.
- **Exécution réelle** : glissement, coupures, VPS. Les résultats de démo sont souvent meilleurs qu'en réel.
- **Changements d'heure** (du 14 au 28 mars 2027, puis fin octobre) : le robot garde l'heure serveur, comme dans les tests.
- **Statistique générale** : 73 % des comptes CFD de particuliers perdent de l'argent chez IC Markets EU.

## Installation

Pas à pas : `docs/GUIDE_INSTALLATION.md` (10 minutes). Préréglages : `MQL5/Presets/IABot_EURUSD_{Prudent,Equilibre,Dynamique,Maximum,HautePrecision}.set`.

## Quand arrêter le robot

Voir `docs/SURVEILLANCE.md` :
- coupe-circuit atteint (ne pas réarmer tout de suite) ;
- drawdown au-delà du p99 (Équilibré : 23 %) ;
- 6 mois négatifs de suite ;
- PF glissant sur 200 positions inférieur à 0,9 ;
- fréquence anormale.

**Ne jamais** augmenter la mise après des pertes, ni désactiver le stop ou le coupe-circuit.

## Prochaines étapes

1. Vous : compiler (F7), lancer le testeur MT5 en ticks réels (2019 → aujourd'hui) avec `IABot_EURUSD_Equilibre.set`, puis m'envoyer le rapport et le fichier `IABot_EURUSD_EURUSD_trades.csv`. Je calcule le Monte Carlo sur **vos** données de courtier.
2. Démo pendant 3 mois.
3. Contrôle trimestriel avec `outils/validation.py`, sans retoucher les réglages pour « coller » au dernier trimestre.
4. Refaire un holdout tous les 3 mois sur les nouvelles données (`tools/data/dukascopy_m1.py`).

*Les performances passées ne garantissent pas les performances futures. Ce document n'est pas un conseil en investissement. Le trading de CFD sur marge comporte un risque élevé de perte en capital.*
