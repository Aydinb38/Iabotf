# ENVIRONNEMENT — cadrage (phase 0)

Date : 2026-12-12. Projet : **IABot_Scalper**, nouvel EA de scalping MetaTrader 5, dans le dépôt existant
(qui contient déjà IABot_EURUSD v10.1, validé par l'utilisateur dans MT5 : ne pas le modifier).

## Réponses de l'utilisateur (questions de cadrage)

| Sujet | Réponse | Conséquence |
|---|---|---|
| Courtier | **Fusion Markets** | Coûts et symboles de Fusion (compte « Zero » = spread brut + commission). Détails sourcés : `research/notes/fusion_markets.md`. |
| Entité / levier | **Entité UE** (règles de type ESMA) | Levier max : 1:30 forex majeurs, 1:20 or et grands indices, 1:2 crypto. Contrainte forte sur le scalping à stops serrés : la marge doit rester raisonnable. Entité UE vérifiée : Fusion Markets EU Ltd (CySEC 444/24). On retient ces limites, les plus contraignantes. |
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

## Fusion Markets : conditions retenues (recherche du 12/12/2026, `research/notes/fusion_markets.md`)

- **Compte Zero** : forex et métaux 4,50 USD de commission aller-retour par lot ; indices, pétrole et crypto sans
  commission (tout est dans le spread). Spreads moyens publiés (12–16/10/2026) : NAS100 0,80 pt, US500 0,32,
  US30 1,74, GER40 1,29, UK100 1,20, JPN225 6,00 ; XAUUSD 0,078 $ ; EURUSD 0,03 pip ; BTC 17,59 $.
  Table des coûts utilisée par les tests : `outils/couts_fusion.json` (spread + commission + glissement estimé).
- **Contrats** : indices US et européens 1 lot = 1 unité de devise par point ; XAUUSD 100 oz ; forex 100 000.
  Lots min et pas : 0,01 (forex, métaux, crypto) ; indices non publiés (à lire dans MT5). Max 100 lots par ordre,
  200 positions + ordres. Exécution au marché, serveurs Equinix NY4, compte MT5 hedging.
- **Heure serveur MT5 de Fusion** : UTC+2, UTC+3 pendant l'heure d'été américaine (clôture de New York).
  Pause quotidienne indices US et or 23:59–01:00 serveur ; GER40 23:00–03:15.
- **ATTENTION — contrat de l'entité UE** : le scalping y est défini comme des positions fermées en **moins de
  5 minutes** et classé « abusive trading » (profits annulables) ; la clause 15.14 **interdit les robots sans accord
  écrit préalable** de Fusion. Conséquences pour le projet : (1) l'EA ne ferme jamais volontairement une position
  avant 5 minutes et ses stops sont dimensionnés pour que les sorties de moins de 5 minutes restent rares ;
  (2) l'utilisateur doit **obtenir l'accord écrit de Fusion Markets EU avant d'activer l'EA** (rappelé dans le guide
  d'installation et le rapport final). L'entité mondiale (FSA/VFSC) autorise les EA mais pas avec le levier UE.

## Horloge des données (vérifiée)

Les deux serveurs dont viennent les barres M1 (FundedNext-Server-3, FivePercentOnline-Real) sont à
**heure de New York + 5 h** (UTC+0 l'hiver américain, UTC+1 l'été américain) — vérifié sur la coupure quotidienne
17:00–18:00 New York, l'ouverture du cash US (9:30 NY), les annonces de 8:30 NY et l'ouverture de Francfort, y compris
pendant les semaines où les heures d'été américaine et européenne divergent. FundedNext a avancé son horloge d'une
heure le 2024-07-08 vers 10:37 (trou d'exactement 1 h sur tous les symboles). Conversion codée dans
`outils/data.py` (`SERVER_CLOCK`) ; contrôle : les deux sources donnent les mêmes prix minute par minute en
décembre 2026 (corrélation des rendements 1 min 0,99 à 0,998). Toutes les stratégies sont définies en heure locale
de la bourse (New York, Francfort), donc indépendantes de l'heure serveur du courtier.
Le symbole « WTI » de MetaQuotes-Demo est l'action W&T Offshore (séance NYSE 9:30–16:00), pas le pétrole : écarté.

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
