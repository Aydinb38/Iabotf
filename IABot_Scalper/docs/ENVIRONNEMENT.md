# ENVIRONNEMENT — cadrage (phase 0)

Date : 2026-12-12. Projet : **IABot_Scalper**, nouvel EA de scalping MetaTrader 5, dans le dépôt existant
(qui contient déjà IABot_EURUSD v10.1, validé par l'utilisateur dans MT5 : ne pas le modifier).

## Réponses de l'utilisateur (questions de cadrage)

| Sujet | Réponse | Conséquence |
|---|---|---|
| Courtier | **Fusion Markets** | Coûts et symboles de Fusion (compte « Zero » = spread brut + commission, à confirmer par la recherche). |
| Entité / levier | **Entité UE** (règles de type ESMA) | Levier max : 1:30 forex majeurs, 1:20 or et grands indices, 1:2 crypto. Contrainte forte sur le scalping à stops serrés : la marge doit rester raisonnable. Fusion Markets n'a peut-être pas d'entité UE (à vérifier) ; on retient l'hypothèse la plus contraignante, qui reste valable avec un levier plus élevé. |
| Capital | **2 000 à 10  000 $** | Dépôt de référence des tests : 5 000 $ ; contrôle du lot minimum à 2 000 $. |
| Drawdown | « le meilleur compromis pour avoir le maximum de gain possible » | Seuil de la porte Monte Carlo : drawdown p95 ≤ **20 %** (maximum de la méthode). Le risque par trade par défaut sera calibré par Monte Carlo pour maximiser la croissance médiane sous cette contrainte ; 3 profils livrés (Prudent / Standard / Dynamique). |

Défauts pris sans question : compte **hedging** (comme pour IABot_EURUSD), machine learning autorisé (modèle ONNX)
puisque l'utilisateur demande un bot « IA », crypto incluse dans l'analyse des marchés.

## Contrainte de marge (levier UE) — calcul

Avec un risque r par trade, une part maximale m de l'equity immobilisée en marge et un levier L, la distance de stop
relative minimale est : SL / prix ≥ r / (m × L).
Avec r = 0,5 % et m = 50 % : forex (L = 30) ≥ 0,033 % ; or et indices (L = 20) ≥ 0,05 % ; crypto (L = 2) ≥ 0,5 %.
Exemples : or à 4 000 $ → SL ≥ 2 $ ; Nasdaq 100 à 21 000 → SL ≥ 10,5 points ; EURUSD → SL ≥ 3,7 pips ;
BTC à 90 000 $ → SL ≥ 450 $ (le scalping crypto à stops serrés est donc presque impossible avec un levier 1:2).

## Machine de travail

- Conteneur Linux (Ubuntu 24.04, 4 cœurs, 15 Go RAM). MetaTrader 5 n'y tourne pas nativement.
- Tentative d'installation de Wine + MT5 (installeur officiel MetaQuotes) pour compiler avec le vrai MetaEditor :
  voir le journal ci-dessous (mis à jour au fil du projet).
- Émulateur MQL5 du dépôt (`tools/mql5emu/`) : traduit l'EA en C++, compilation stricte (-Wall -Wextra -Werror),
  exécution tick par tick sur données M1 avec spread, versions AddressSanitizer/UBSan.
- Python 3.13 : numpy, pandas, numba, scipy, scikit-learn, lightgbm, onnx, onnxruntime, skl2onnx, onnxmltools,
  statsmodels, matplotlib, pyarrow.
- Les résultats « testeur MT5 » ne peuvent être produits que par l'utilisateur (ou par MT5 sous Wine si
  l'installation aboutit) ; ils seront marqués « non exécutés par Claude dans MT5 » le cas échéant.

## Données (sources publiques, téléchargement respectueux des limites de débit)

| Source | Contenu | Période | Remarque |
|---|---|---|---|
| Hugging Face `bnq-ii/MT5_FundedNext-Server-3_*` | Barres MT5 1 min (OHLC + volume, prix bid) : or, argent, platine, indices (NDX100, SPX500, US30, US2000, GER30, UK100, FRA40, EUSTX50, JP225, AUS200, HK50), forex | 2024-01 → 2026-12 | Pas de colonne spread : coûts modélisés à part. |
| Hugging Face `bnq-ii/MT5_FivePercentOnline-Real_*` | Barres MT5 1 min, serveur réel, dont crypto (BTC, ETH, SOL, XRP) | 1 à 12 mois | Historique court. |
| Hugging Face `bunqi/OANDA_*` | Bougies OANDA 1 min (et 5 s) : XAUUSD, NAS100 | 2006 → 2026-12 | Long historique (prix mid probables). |
| Hugging Face `CarlosSilva1/*-ticks` | Ticks bid/ask : XAUUSD, US Tech 100, US500 | 2021-05 → 2026-05 | Spread réel du flux source. |
| GitHub `lxloby/15-minute-quick-win-strategy` | Barres MT5 M1 avec spread réel : EURUSD, EURJPY, GBPJPY, CHFJPY | 2007 → 2025 | Déjà utilisé par IABot_EURUSD. |
| GitHub `riknv/fx-m1-data` (HistData) | M1 de 66 instruments (forex, or, argent, S&P 500, Nasdaq 100, DAX, pétrole…) | 2000/2010 → 2018-10 | Sans spread. |
| Binance `data.binance.vision` | Klines 1 min crypto (BTC, ETH…) | historique complet | Sert de référence de prix ; coûts CFD modélisés à part. |
| Dukascopy | — | — | Répond 429 (limite de débit) : non utilisé, aucun contournement. |

## Journal technique

- 2026-12-12 : Wine 9.0 (Ubuntu) : le chargeur de Wine plante (« free(): invalid pointer »), même avec `wine32`.
- 2026-12-12 : WineHQ 11.0 : Wine fonctionne (préfixe créé), mais l'installeur officiel MT5 affiche
  « A debugger has been found running in your system » (protection anti-débogage de MetaQuotes qui détecte le bac à
  sable du conteneur). **Décision : on ne contourne pas cette protection.** MT5/MetaEditor ne tourneront pas ici.
  Compilation et exécution vérifiées avec l'émulateur MQL5 strict du dépôt (méthode qui a déjà donné des EA compilant
  sans erreur chez l'utilisateur) ; compilation finale et testeur MT5 à faire par l'utilisateur, résultats marqués
  « non exécutés par Claude dans MT5 ».
- Conséquence de conception : l'EA est livré en **un seul fichier .mq5** auto-suffisant (pas d'`#include`, pas de
  classe `CTrade`), exigence de l'émulateur et installation plus simple pour l'utilisateur. Les fonctions de
  `SafeCore.mqh` (annexe A) y sont reprises et adaptées à l'API `OrderSend` brute.
