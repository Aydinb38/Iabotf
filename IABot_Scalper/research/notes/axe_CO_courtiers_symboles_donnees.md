# Axe CO : courtiers, symboles et données historiques (scalping et intraday sur MT5, compte Raw/ECN)

Date de rédaction : 12/12/2026. Rédigé par le sous-agent de recherche de l'axe CO.
Périmètre : les conditions réelles de trading publiées par les courtiers ECN/Raw sur MT5 (2025-2026), le levier ESMA comparé aux entités internationales, et les données historiques gratuites accessibles sans authentification pour backtester 2019-2026.

Règles suivies : je ne cite que des pages et des fichiers ouverts et lus dans cette session. Les chiffres sont recopiés avec leur unité, leur période et leur définition. Tout ce qui est marqué **[calcul]** est mon arithmétique, pas un chiffre publié. Dukascopy n'a pas été utilisé (consigne : réponse 429). Aucune limite d'accès n'a été contournée : quand un site exigeait un compte ou refusait la requête, je l'ai noté et je suis passé à autre chose.

---

## 0. Résumé exécutif

1. **Commissions Raw sur MT5 (par lot et par côté) :**
   - 3,50 USD chez IC Markets (entités globale et UE), Pepperstone Razor (« from $3.50 ») et Exness Raw (« up to $3.50 ») ;
   - 3,00 USD chez FP Markets, Tickmill et Vantage ;
   - 2,25 USD chez Fusion Zero (4,50 USD aller-retour) et Axi Premium/Pro (4,5 USD aller-retour) ;
   - 1,0 à 1,5 USD sur les comptes « pro » soumis à un dépôt minimum : IC Raw Pro+ et Raw Pro, Vantage Pro ECN, Axi Elite (3,5 USD aller-retour).

   Les CFD sur indices et sur crypto sont presque toujours **sans commission** : le coût est le spread seul. Exness fait exception et facture une commission par lot sur les indices.
2. **Coût complet aller-retour de l'or (XAUUSD) sur compte Raw** (spread moyen ou typique publié + commission aller-retour / 100 oz) : **0,11 à 0,19 USD/oz** selon le courtier **[calcul]**.
3. **Amplitude médiane d'une barre de 15 min en 2025** (HistData M1 bid, converti en UTC) :

   | Symbole | Toute la journée | Heure de pointe (UTC) |
   |---|---|---|
   | XAUUSD | 4,45 USD | 7,87 USD (14 h) |
   | NAS100 | 24,76 pts | 59,4 pts (15 h) |
   | US500 | 5,24 pts | 11,48 pts (15 h) |
   | GER40 | 23,98 pts | 51,88 pts (8 h) |
   | EURUSD | 6,0 pips | 11,2 pips (15 h) |
   | BTCUSDT (Binance spot, nov. 2026) | 196 USD | 381 USD (15 h) |

   Le pic de séance vaut 1,8 à 2,4 fois la médiane de la journée **[calcul]**.
4. **Ratio coût complet / amplitude médiane 15 min [calcul]** (du courtier le moins cher au plus cher parmi ceux lus) :

   | Symbole | Toute la journée | Au pic |
   |---|---|---|
   | XAUUSD | 2,5 à 4,3 % | 1,4 à 2,4 % |
   | NAS100 | 3,2 à 7,8 % | 1,3 à 3,2 % |
   | GER40 | 3,8 à 8,6 % | 1,8 à 4,0 % |
   | US500 | 4,8 à 9,4 % | 2,2 à 4,3 % |
   | BTCUSD | 3,3 à 12,7 % | 1,7 à 6,5 % |
   | EURUSD | 8,0 à 13,3 % | 4,3 à 7,1 % |

   **L'or et le NAS100 (et le GER40 à l'ouverture de Xetra) sont les moins pénalisés. Les FX majeurs sont les plus pénalisés.** Le choix du courtier pèse autant que celui du symbole : sur BTC, le coût varie d'un facteur 4 entre courtiers.
5. **Les spreads publiés ne sont pas comparables tels quels.** Selon le courtier, c'est une moyenne, une médiane ou un minimum, mesuré sur un mois, sur 5 jours ou sur 30 jours « heures principales », ou sans période indiquée, et exprimé en pips ou en prix. Un même courtier publie même des chiffres différents selon la page : IC USTEC 1,807 en moyenne sur la page web contre 1,24 sur la fiche PDF.
6. **ESMA (clients de détail UE) :**
   - 30:1 sur les paires FX majeures ;
   - 20:1 sur l'or, les indices majeurs et les FX non majeures ;
   - 10:1 sur les autres matières premières et les indices non majeurs ;
   - 5:1 sur les actions ;
   - 2:1 sur les crypto ;
   - clôture des positions à 50 % de marge et protection contre le solde négatif.

   AUDUSD n'est **pas** une paire majeure, donc 20:1. Les entités hors UE proposent de 1:200 à « illimité », mais elles ne sont en principe pas destinées aux résidents de l'UE.
7. **Données gratuites vérifiées :**
   - **HistData :** M1 en bid seul pour XAUUSD (depuis 2009-03), SPX, NSX et GRX (depuis 2010-11), à jour jusqu'à 2026-11 ; ticks bid/ask pour XAUUSD de 2009 à 2026. Téléchargement par le formulaire du site, testé avec succès sur 5 fichiers.
   - **Binance (data.binance.vision) :** BTC et ETH en 1m, spot depuis 2017-08 et futures UM depuis 2020-01. L'or XAUUSDT perpétuel n'existe que depuis 2025-12.
   - **Hugging Face :**
     - ticks bid/ask XAUUSD du 2021-05-24 au 2026-05-24 (286,8 millions de lignes), mais avec un spread médian de 0,61 USD, ce qui n'est pas un flux Raw, et une provenance floue ;
     - un miroir parquet de HistData arrêté au 2025-03-21 ;
     - des futures NQ en 1m de 2015 à 2025-07.
8. **Accès refusés ou impossibles :**
   - TrueFX : compte obligatoire ;
   - Tardis.dev : HTTP 429, quota de transfert épuisé ;
   - Stooq : aucune réponse ;
   - historique de ticks Exness : connexion obligatoire ;
   - Dukascopy : exclu par consigne.
9. **Conséquence pour le backtest.** Les M1 gratuites sont en bid seul, et les flux tick gratuits ne reflètent pas un compte Raw. Il faut donc un **modèle de spread par heure** : spread publié multiplié par un profil horaire, plus la commission, plus une marge de slippage. Il faut ensuite valider sur le flux réel du courtier choisi, à enregistrer soi-même dans MT5.

---

## 1. Méthode, définitions et limites

**Lecture des pages :**
- curl puis extraction texte en Python pour IC Markets, Pepperstone, Tickmill et Fusion ;
- l'API JSON publique que la page Tickmill appelle elle-même ;
- le JSON du calculateur Fusion ;
- Exa pour FP Markets et Vantage (403 avec curl) ;
- Tavily pour Exness (403 avec curl, CRAWL_NOT_FOUND avec Exa), Axi et Darwinex.

**Lecture des données :**
- une requête HTTP simple par fichier ;
- sommes SHA-256 vérifiées chez Binance ;
- statistiques calculées en Python sur des échantillons ;
- empreintes (footers) parquet lues à distance par requêtes HTTP Range pour obtenir les dates sans tout télécharger.

**Définitions utilisées :**
- **Coût complet aller-retour (AR)** = spread publié (moyen ou typique, voir la définition propre à chaque courtier) + commission aller-retour / taille du contrat. **Le slippage n'est pas inclus.**
- **Amplitude 15 min** = plus haut moins plus bas de barres de 15 min reconstruites depuis les barres M1. Je prends la médiane, toutes barres confondues, puis par heure UTC de début de barre.
- **Ratio coût/amplitude** = coût complet AR / amplitude médiane 15 min. C'est un indicateur de **friction**, pas de rentabilité. Un scalpeur qui vise environ la moitié de l'amplitude d'une barre de 15 min paie, en proportion de son objectif, environ le double de ce ratio.

**Limites :**
- Le spread moyen n'est pas le spread au moment de l'entrée. Il s'élargit aux ouvertures de séance, au rollover et aux annonces.
- Les M1 de HistData viennent d'un flux inconnu, en bid seul et avec un volume toujours nul.
- En 2025, l'or est passé d'environ 2 625 à 4 318 USD. Les amplitudes en dollars croissent avec le niveau de prix, donc la médiane 2025 sous-estime l'amplitude actuelle. Sur un flux tick de novembre 2025, j'obtiens 5,96 USD, et sur XAUUSDT en novembre 2026, 5,93 USD.

---

## 2. Sources lues (identifiants CO-xx)

| ID | Catégorie | Titre / page | URL | Note | Lecture |
|---|---|---|---|---|---|
| CO-01 | courtier_donnees | IC Markets (Raw Trading Ltd), Spreads | https://www.ic.com/en/trading-pricing/spreads | A | integral |
| CO-02 | courtier_donnees | IC Markets, Trading accounts overview | https://www.ic.com/en/trading-accounts/overview | A | integral |
| CO-03 | courtier_donnees | IC Markets, Trading hours | https://www.ic.com/en/trading-pricing/trading-hours | A | integral |
| CO-04 | courtier_donnees | IC Markets, Indices Product Specification Sheet (FSA), PDF | https://cdn.ic.com/uploads/FSA/Indices-Product-Specification-Sheet-FSA.pdf | A | integral |
| CO-05 | courtier_donnees | IC Markets, Commodities CFDs | https://www.ic.com/en/trading-markets/commodities | A | integral |
| CO-06 | courtier_donnees | IC Markets, Indices CFDs | https://www.ic.com/en/trading-markets/indices | A | integral |
| CO-07 | courtier_donnees | IC Markets EU, Spreads and swaps | https://www.icmarkets.eu/en/trading-pricing/spreads-and-swaps | A | integral |
| CO-08 | courtier_donnees | IC Markets EU, Trading accounts overview | https://www.icmarkets.eu/en/trading-accounts/overview | A | integral |
| CO-09 | courtier_donnees | IC Markets EU, Trading costs | https://www.icmarkets.eu/en/trading-pricing/trading-costs | A | integral |
| CO-10 | courtier_donnees | Pepperstone (global), Trading accounts | https://pepperstone.com/en/trading/trading-accounts/ | A | integral |
| CO-11 | courtier_donnees | Pepperstone, Indices | https://pepperstone.com/en/markets/indices | A | integral |
| CO-12 | courtier_donnees | Pepperstone, Commodities spreads | https://pepperstone.com/en/markets/commodities/spreads | A | integral |
| CO-13 | courtier_donnees | Pepperstone, Forex pairs and spreads | https://pepperstone.com/en/markets/forex/pairs-and-spreads | A | integral |
| CO-14 | courtier_donnees | Pepperstone, Cryptocurrencies spreads | https://pepperstone.com/en/markets/cryptocurrencies/spreads | A | integral |
| CO-15 | courtier_donnees | Pepperstone EU, Pricing | https://pepperstone.com/en-eu/ways-to-trade/pricing | A | integral |
| CO-16 | courtier_donnees | Pepperstone Limited (UK), Costs and Charges, PDF de mars 2020 (daté) | https://files.pepperstone.com/Pepperstone-Limited-Cost-and-Charges.pdf | A | integral |
| CO-17 | courtier_donnees | FP Markets (global), Forex spreads | https://www.fpmarkets.com/forex-spreads/ | A | integral |
| CO-18 | courtier_donnees | FP Markets, Metals | https://www.fpmarkets.com/metals/ | A | integral |
| CO-19 | courtier_donnees | FP Markets (Australie), Forex spreads (inclut indices et crypto) | https://www.fpmarkets.com/en-au/forex-spreads/ | A | integral |
| CO-20 | courtier_donnees | Tickmill (global), Accounts overview | https://www.tickmill.com/trading/accounts-overview | A | integral |
| CO-21 | courtier_donnees | Tickmill Europe, Accounts overview | https://www.tickmill.com/eu/trading/accounts-overview | A | integral |
| CO-22 | courtier_donnees | Tickmill, Spreads & swaps (page + API JSON publique) | https://www.tickmill.com/conditions/spreads-swaps | A | integral |
| CO-23 | courtier_donnees | Tickmill, Stock indices | https://www.tickmill.com/instruments/stock-indices | A | integral |
| CO-24 | courtier_donnees | Vantage, Commission | https://www.vantagemarkets.com/trading/fees/commission/ | A | integral |
| CO-25 | courtier_donnees | Vantage Academy, article « low spread XAUUSD » (3 déc. 2026, conflit d'intérêts) | https://www.vantagemarkets.com/en/academy/low-spread-low-trading-cost-xauusd/ | D | integral |
| CO-26 | courtier_donnees | Fusion Markets, Trading conditions | https://fusionmarkets.com/Trading/Trading-conditions | A | integral |
| CO-27 | courtier_donnees | Fusion Markets, Zero account | https://fusionmarkets.com/Trading/Zero-Trading-Account | A | integral |
| CO-28 | courtier_donnees | Fusion Markets, API du calculateur (498 symboles) | https://fusionmarkets.com/api/fm-api/trading-calculators/symbol | A | integral |
| CO-29 | courtier_donnees | Exness Help Center, Raw Spread account | https://www.exness.com/link/help-center-article/17537767270556 | A | integral |
| CO-30 | courtier_donnees | Exness Help Center, Indices | https://www.exness.com/link/help-center/articles/17854383867548-Indices | A | integral |
| CO-31 | courtier_donnees | Exness Help Center, Commodities | https://get.exness.help/hc/en-us/articles/17854173039388-Commodities | A | integral |
| CO-32 | courtier_donnees | Axi, Trading account types | https://www.axi.com/int/trading-accounts | A | integral |
| CO-33 | courtier_donnees | Axi, Gold CFD (XAUUSD) | https://www.axi.com/int/trade/cfds/commodities/precious-metals/gold | A | integral |
| CO-34 | courtier_donnees | Axi blog, « What is a spread » (moyennes du 30/09/2025, 13-21 GMT) | https://www.axi.com/int/blog/education/spread-trading | C | integral (le tableau est une image, non capturée) |
| CO-35 | courtier_donnees | Darwinex Help, Execution costs | https://help.darwinex.com/execution-costs | A | integral |
| CO-36 | contexte | ESMA, communiqué du 27/03/2018 (interdiction des options binaires, restriction des CFD) | https://www.esma.europa.eu/press-news/esma-news/esma-agrees-prohibit-binary-options-and-restrict-cfds-protect-retail-investors | A | integral |
| CO-37 | contexte | ESMA, Questions and Answers on product intervention measures (esma71-98-125) | https://www.esma.europa.eu/sites/default/files/library/esma71-98-125_faq_esmas_product_intervention_measures.pdf | A | integral |
| CO-38 | courtier_donnees | Binance Data Collection (data.binance.vision et listing S3) | https://data.binance.vision/ | B | integral |
| CO-39 | courtier_donnees | HistData.com, pages de téléchargement M1 et ticks | https://www.histdata.com/download-free-forex-data/ | B | integral |
| CO-40 | courtier_donnees | HistData.com, Data files detailed specification | https://www.histdata.com/f-a-q/data-files-detailed-specification/ | B | integral |
| CO-41 | courtier_donnees | Hugging Face, CarlosSilva1/xauusd-ticks | https://huggingface.co/datasets/CarlosSilva1/xauusd-ticks | C | integral |
| CO-42 | courtier_donnees | Hugging Face, elthariel/histdata_fx_1m (et sa copie Analyxis/histdata_fx_1m) | https://huggingface.co/datasets/elthariel/histdata_fx_1m | C | integral |
| CO-43 | courtier_donnees | Hugging Face, mdelcristo/NQ-F_1min_OHLCV_Parquet | https://huggingface.co/datasets/mdelcristo/NQ-F_1min_OHLCV_Parquet | D | integral |
| CO-44 | courtier_donnees | Hugging Face, Khanhpham1992/es-futures-1m | https://huggingface.co/datasets/Khanhpham1992/es-futures-1m | D | integral |
| CO-45 | courtier_donnees | Hugging Face, karam1533/gold_1min_datset | https://huggingface.co/datasets/karam1533/gold_1min_datset | D | integral |
| CO-46 | courtier_donnees | Hugging Face, vaquum/binance_btcusdt_1m_klines | https://huggingface.co/datasets/vaquum/binance_btcusdt_1m_klines | C | integral |
| CO-47 | courtier_donnees | Hugging Face, Torch-Trade/btcusdt_perp_bookticker_features_1m_05_2023_to_03_2024 | https://huggingface.co/datasets/Torch-Trade/btcusdt_perp_bookticker_features_1m_05_2023_to_03_2024 | C | integral |
| CO-48 | courtier_donnees | FirstRate Data, Free intraday data samples (et readme du zip NQ) | https://firstratedata.com/free-intraday-data | B | integral |
| CO-49 | courtier_donnees | Bybit, public trading data (listing) | https://public.bybit.com/trading/ | B | integral |
| CO-50 | courtier_donnees | CryptoDataDownload, page Data | https://www.cryptodatadownload.com/data/ | C | integral |
| CO-51 | technique | GitHub, philipperemy/FX-1-Minute-Data (README) | https://raw.githubusercontent.com/philipperemy/FX-1-Minute-Data/master/README.md | C | integral |
| CO-52 | courtier_donnees | TrueFX, Historical downloads | https://www.truefx.com/truefx-historical-downloads/ | B | integral |

Cela fait 49 sources de catégorie courtier_donnees (quota : au moins 10). J'ai ouvert sans les retenir comme sources :
- les cartes Hugging Face ZombitX64/xauusd-gold-price-historical-data-2004-2025, fokan/xauusd-2009-2026 et Adhitiad/xauusd-2009-2026 : modèles de carte vides ou simples miroirs ;
- le listing de fichiers de Snail000/Tickmill-XAUUSD-Ticks : README vide.

---

## 3. Conditions par courtier (pages officielles)

### 3.1 IC Markets, entité globale (Raw Trading Ltd, Seychelles FSA SD018), sources CO-01 à CO-06

**Comptes (CO-02) :**

| Compte | Commission | Dépôt minimum |
|---|---|---|
| Raw Spread | 3,5 USD par côté | (non indiqué ici) |
| Raw Pro | 1,5 USD par côté | 5 000 USD |
| Raw Pro+ | 1,0 USD par côté | 100 000 USD |

Levier « up to 1:5000 », niveau de stop-out 50 %, 200 ordres au maximum, serveur NY4.

**Commission MetaTrader Raw (CO-01) :** 3,50 USD par côté (7,0 USD aller-retour). En EUR 3,25, en GBP 2,75. cTrader : 3 USD par 100k USD et par côté. « The commission only applies to Forex and Metals. »

**Spreads (CO-01), colonnes MIN/AVG, période non indiquée :**

| Symbole | MIN / AVG |
|---|---|
| EURUSD | 0 / 0,01 pip |
| GBPUSD | 0 / 0,04 |
| USDJPY | 0 / 0,03 |
| AUDUSD | 0 / 0,02 |
| USDCAD | 0 / 0,04 |
| EURGBP | 0 / 0,27 |
| XAUUSD (Raw) | 0,05 / 0,09 (USD) |
| XAGUSD | 0,03 / 0,03 |
| XTIUSD | 0,030 / 0,034 |
| BTCUSD | 12 / 12,01 |
| ETHUSD | 2,89 / 2,9 |
| US500 (tous comptes) | 0,200 / 0,492 |
| USTEC | 1,000 / 1,807 |
| US30 | 1,000 / 1,411 |
| DE40 | 0,500 / 1,338 |
| UK100 | 1,000 / 2,133 |
| JP225 | 6,000 / 8,858 |

Les mêmes valeurs d'indices apparaissent sur la page Indices (CO-06).

**Incohérence :** la page affiche pour les majeures du compte Standard « 0.8 / 0.1 », soit un minimum supérieur à la moyenne, et son texte annonce un « average EUR/USD spread of 0.1 pips » alors que le tableau Raw affiche 0,01. **À ne pas utiliser sans vérification dans la plateforme.**

**Fiche PDF des indices (CO-04), spread min / moyen en points d'indice :**

| Symbole | Min / moyen |
|---|---|
| US500 | 0,20 / 0,31 |
| USTEC | 0,10 / 1,24 |
| US30 | 0,00 / 0,77 |
| DE40 | 0,00 / 1,42 |
| UK100 | 0,40 / 1,26 |
| JP225 | 3,00 / 6,56 |

Autres paramètres de la fiche :
- MT5 : lot minimum 0,1 (1 pour JP225), maximum 250, tick 0,01, marge 0,2 % ;
- levier 1:500 jusqu'à certaines tailles, 1:200 en fin de journée, 1:100 le week-end, 1:200 pendant les annonces ;
- financement calculé à 17:00 ET selon f = (s×p×r)/360.

**Ces valeurs diffèrent de la page web**, avec une période non indiquée de part et d'autre.

**Autres pages :**
- Indices (CO-06) : « One contract is equal to $1 per index point » (exemple AUS200), « No commission is charged on Indices », levier « up to 1:500 ».
- Matières premières (CO-05) : or « up to 1:2000 », argent 1:1000, platine et palladium 1:500.

**Horaires (CO-03), heure serveur GMT+2/+3 :**

| Instrument | Horaires |
|---|---|
| FX | 00:01-23:59 (vendredi 23:57) |
| XAUUSD | 01:02-23:59 (vendredi 23:57) |
| XTIUSD | 01:00-23:59 |
| US500, USTEC, US30, JP225 | 01:00-23:59 |
| DE40 | 01:05-03:15 puis 03:16-23:59 (vendredi 22:59) |
| UK100 | 01:05-23:59 (vendredi 22:59) |
| Crypto | lundi-jeudi 00:05-23:59, vendredi 00:05-23:55, samedi 00:45-23:59, dimanche 00:05-23:59 |

### 3.2 IC Markets EU (IC Markets (EU) Ltd, CySEC 362/18), sources CO-07 à CO-09

**Compte (CO-08) :** « 73.46% of retail investor accounts lose money ». Raw Spread MetaTrader « $3.5 ($7.0 per lot round turn) », levier 1:30, stop-out 50 %, 200 ordres, serveur New York. Raw cTrader : 3,0 USD par 100k.

**Coûts (CO-09) :**
- « Spreads are quoted in pips » ;
- « IC Markets applies commissions in Forex and Precious Metals » ;
- « Most of our symbols have triple swap charges on Fridays, while forex pairs and metals have triple swaps on Wednesdays ».

**Spreads moyens Raw (CO-07), période non indiquée :**

| Symbole | Moyenne (min si indiqué) |
|---|---|
| EURUSD | 0,06 |
| GBPUSD | 0,26 |
| USDJPY | 0,22 |
| AUDUSD | 0,10 |
| EURGBP | 0,25 |
| USDCAD | 0,23 |
| XAUUSD | 0,08 (min 0,00) |
| XAGUSD | 0,01 |
| XTIUSD | 0,03 |
| US500 | 0,36 |
| USTEC | 1,57 |
| US30 | 1,09 |
| DE40 | 1,46 |
| UK100 | 1,50 |
| JP225 | 7,63 |
| BTCUSD | 6,46 (min 1,85) |
| ETHUSD | 2,97 |

### 3.3 Pepperstone

**Entité globale (Pepperstone Markets Ltd, Bahamas SIA-F217), sources CO-10 à CO-14 :**
- « 80% of retail investor accounts lose money » ; levier de détail 200:1.
- Razor : « FX & XAU/USD from $3.50/lot/side ». Pour 0,01 lot, la commission est arrondie à 0,030 USD. Spreads BTC « from $5 ».

**Spreads Razor (CO-12, CO-13, CO-14), moyenne du 01/08/2026 au 31/08/2026, « covering all trading sessions, including rollover periods » :**

| Symbole | Moyenne (min si indiqué) |
|---|---|
| EURUSD | 0,1 |
| GBPUSD | 0,3 |
| USDJPY | 0,3 |
| AUDUSD | 0,1 |
| USDCAD | 0,2 |
| Spot Gold | 0,12 (min 0,08) |
| Spot Silver | 0,029 |
| SpotCrude | 2,4 (min 2), unité non précisée sur la page |
| SpotBrent | 3,2 (min 2), unité non précisée sur la page |
| BTCUSD Razor | 9 (min 5) ; Standard 20,13 (min 20) |
| ETHUSD | 2,01 (min 2) |

Pas de commission sur les crypto.

**Indices (CO-11), min / moyen, période non indiquée :**

| Symbole | Min / moyen |
|---|---|
| US500 | 0,4 / 0,4 |
| NAS100 | 1 / 1 |
| US30 | 2 / 2 |
| GER40 | 0,9 / 1,1 |
| UK100 | 1,2 / 1,5 |
| JPN225 | 7 / 7,5 |

**Horaires des indices (CO-11),** en GMT+3 pendant l'heure d'été américaine, sinon GMT+2 :
- US500, NAS100, US30, JPN225 : 01:00-23:59 (vendredi 23:55) ;
- GER40 : 03:15-22:59 ;
- UK100 : 03:00-22:59.

Taille de lot BTCUSD : 1. Le levier crypto par paliers (400:1 au premier palier) est réservé aux clients professionnels.

**Contradiction :** la page Matières premières (CO-12) dit « We don't charge commission on commodity CFDs », alors que la page des comptes (CO-10) facture XAU/USD sur Razor. **À vérifier dans la plateforme : l'impact sur le coût de l'or est de 0,07 USD/oz.**

**Pepperstone EU (Pepperstone EU Ltd, CySEC 388/20), source CO-15 :**
- « 74.1% » des comptes de détail perdent de l'argent ;
- levier de détail : 30:1 FX majeures ; 20:1 indices majeurs, FX mineures et or ; 10:1 matières premières hors or et indices mineurs ; 5:1 actions ; 2:1 crypto ;
- financement des indices 2,5 % ± taux de référence ;
- cTrader 6 USD aller-retour, TradingView 7 USD aller-retour.

**PDF UK de mars 2020 (CO-16),** daté, à prendre comme illustration uniquement : les spreads d'indices y dépendent de l'heure. Par exemple US500 vaut 0,40 de 16:30 à 23:00, 0,60 le reste du temps et 1,50 de 00:00 à 01:00.

### 3.4 FP Markets, sources CO-17 à CO-19

**Entités :** FP Markets Ltd (Sainte-Lucie) et First Prudential Markets Ltd (FSA Seychelles SD130). Le site global précise qu'il ne sert pas les résidents de l'EEE.

**Commissions Raw :** 3 USD par côté (6 USD aller-retour), 2,75 EUR, 2,25 GBP, 3,5 AUD. Pas de commission sur les matières premières, les indices et les crypto. Levier maximum 1:500 (1:30 sur le site australien).

**Spreads :**
- Raw ECN (MT4, « December 2026 »), en pips : EURUSD 0,19 ; GBPUSD 0,31 ; USDJPY 0,55 ; AUDUSD 0,43 ; EURGBP 0,27 ; USDCAD 0,73.
- Métaux Raw (CO-18) : XAUUSD min 0,06, moyenne 0,09 (Standard 0,22) ; XAGUSD 0,05. 1 lot d'or = 100 oz. Stop-out à 20 % dans l'exemple.
- Site australien (CO-19), compte Standard, moyennes : US100 0,66 ; US500 0,25 ; US30 1,92 ; GER40 2,07 ; UK100 1,66 ; JP225 9,5 ; XTIUSD 0,05 ; BTCUSD 18,84 ; ETHUSD 4,42.

### 3.5 Tickmill, sources CO-20 à CO-23

**Entité globale :** Raw 3 USD par lot et par côté (3,5 USD sur TradingView Raw), levier maximum 1:1000, lot minimum 0,01.

**Tickmill Europe :** « 74% » des comptes de détail perdent de l'argent ; détail 1:30, professionnel 1:500 ; Raw 3 USD par côté.

**Définition du spread affiché (CO-22) :** « median spread observed during primary trading hours over the last 30 days ».

**Valeurs de l'API globale (page /api/instruments/spreads-swaps/{forex|stock-indices|commodities|cryptos}) :**

| Symbole | Typique (min si indiqué) |
|---|---|
| EURUSD | 0,1 |
| GBPUSD | 0,3 |
| USDJPY | 0,1 |
| AUDUSD | 0,1 |
| EURGBP | 0,4 |
| USDCAD | 0,2 |
| XAUUSD | 0,09 (min 0,08) |
| XAGUSD | 0,021 |
| XTIUSD | 0,04 |
| DE40 | 0,91 |
| UK100 | 0,9 |
| JP225 | 6,04 |
| US30 | 2,52 |
| US500 | 0,39 |
| USTEC | 1,93 |
| BTCUSD | 24,9 (min 12) |
| ETHUSD | 2,06 |

Swap crypto sur les positions longues : 10 % par an.

**Piège :** les horaires des indices sont étiquetés « (GMT) » mais ressemblent à l'heure serveur (US500 01:00-24:00).

### 3.6 Vantage, sources CO-24 et CO-25

**Commissions (CO-24) :** Raw ECN 3 USD par côté (6 USD aller-retour), 2,5 EUR, 2 GBP ; Pro ECN 1,5 USD par côté. Stop-out 20 %, appel de marge 50 %.

**Or :** XAUUSD de 100 oz, 01:01-23:58 heure serveur (GMT+2/+3). Le symbole XAUUSD247 fait 1 oz et cote 24 h sur 24, 7 jours sur 7. Vantage « does not publish a fixed average XAUUSD spread ».

**Article CO-25 (3 déc. 2026, note D : comparatif publié par un concurrent) :** Axi Premium or « from $0.09 » + 4,50 USD aller-retour ; Elite 3,50 USD aller-retour ; IC Raw coût complet 0,16 USD/oz. Seules les caractéristiques propres à Vantage sont exploitables.

### 3.7 Fusion Markets, sources CO-26 à CO-28

**Compte Zero :** 2,25 USD par côté (4,50 USD aller-retour), serveur à New York, exécution 4-34 ms (rapport interne d'octobre 2026, cité par le courtier).

**Spreads moyens du 12 au 16 octobre 2026.** Ils sont « measured in pips with the exception of Indices, US Stocks and Cryptocurrencies ».

| Symbole | Moyenne (min) | Conversion en prix |
|---|---|---|
| EURUSD | 0,03 pip | |
| GBPUSD | 0,06 | |
| USDJPY | 0,06 | |
| AUDUSD | 0,02 | |
| USDCAD | 0,12 | |
| XAUUSD | 0,78 pip (0,50) | pip de 0,1, donc 0,078 USD |
| XAGUSD | 2,57 pips (0,50) | pip de 0,01, donc 0,0257 USD |
| XTIUSD | 2,86 pips | pip de 0,01, contrat de 1000 |
| US500 | 0,32 (0,30) | |
| NAS100 | 0,80 (0,80) | |
| US30 | 1,74 (1,20) | |
| GER40 | 1,29 (0,80) | |
| UK100 | 1,20 | |
| JP225 | 6,00 (6,00) | |
| BTC/USD | 17,59 (14,00) | |
| ETH/USD | 2,70 (2,41) | |

Pour NAS100 et JP225, le minimum est égal à la moyenne, ce qui suggère un **spread plancher fixe**.

**JSON du calculateur (CO-28) :** XAUUSD contrat de 100 ; XAGUSD 5000 ; indices 1 ; crypto 1. Les variantes « .r » ont maxLeverage 20.

Une étude Fusion antérieure du projet existe dans `research/notes/fusion_markets.md`.

### 3.8 Exness, sources CO-29 à CO-31 (entités FSA Seychelles SD025, BVI et Vanuatu)

**Compte Raw Spread :** commission « up to $3.50 » par lot et par côté, levier « 1:Unlimited », appel de marge 30 %, stop-out 0 %.

**Métaux :**

| Symbole | Taille | Commission par côté (Raw / Zero) |
|---|---|---|
| XAUUSD | 100 oz, lot min 0,01 | 3,5 / 5,5 USD |
| XAGUSD | 5000 oz | 3,5 / 50 USD |

Triple swap le mercredi.

**Indices,** commission par lot et par côté (Raw / Zero) :

| Symbole | Commission | Volume minimum |
|---|---|---|
| US500 | 0,125 / 0,25 | 0,14 lot |
| USTEC | 0,3125 / 0,625 | 0,05 lot |
| US30 | 0,3125 / 0,625 | |
| DE30 | 0,3125 / 0,625 | 0,07 lot |
| UK100 | 0,375 / 0,75 | |
| JP225 | 0,02 / 0,02 | 3 lots |

Taille de contrat 1 ; triple swap le vendredi.

**[calcul]** Sur USTEC en Raw, la commission aller-retour vaut 0,625 USD par contrat de 1 point, soit l'équivalent de 0,625 point à ajouter au spread. Les spreads Raw d'Exness n'ont pas été obtenus.

### 3.9 Axi et Darwinex (les « autres » courtiers)

**Axi, entité internationale (CO-32 à CO-34) :**
- Standard : EURUSD « from 0.68 pips », or « 16 cents », sans commission ;
- Premium : « from 0 pips », or « 9 cents », 4,5 USD aller-retour ;
- Elite : 3,5 USD aller-retour, dépôt recommandé de 25 000 USD ;
- BTCUSD/ETHUSD « from $12 / $1.25 » ; levier « up to 1000:1 ».

**Page or d'Axi (CO-33) :**
- compte Pro, « tightest average spreads ($0.065 on XAUUSD) » avec 4,5 USD aller-retour ;
- MT4/MT5 : 100 oz, lot de 0,01 à 20, 01:01-23:58 heure serveur, pause 23:59-01:01, financement triple le mercredi (le vendredi sur la plateforme Axi).

**Incohérence Axi :** un minimum (« from 9 cents », compte Premium) supérieur à une moyenne (« 0.065 », compte Pro). Ce sont soit des comptes tarifés différemment, soit des chiffres non comparables.

**Blog Axi (CO-34) :** les moyennes sont mesurées pendant la séance US (13:00-21:00 GMT) du 30/09/2025 ; le tableau est une image que je n'ai pas pu lire. Le blog conseille d'éviter « 4–9 PM EST ».

**Darwinex (CO-35) :** commission forex et matières premières « around 0.005% of the trade's nominal value » ; exemple : 1 lot EURUSD = 100 000 EUR, coût aller-retour de 5 EUR.

**[calcul]** Si cette règle s'applique à XAUUSD (non vérifié sur leur tableau d'actifs) : à 4 200 USD l'once, 1 lot vaut 420 000 USD de nominal, soit environ 21 USD aller-retour, c'est-à-dire 0,21 USD/oz. Une commission en pourcentage du nominal **augmente avec le prix de l'or**, contrairement à une commission fixe par lot.

---

## 4. Tableau croisé des spreads publiés

Avant de lire le tableau, il faut noter que **les statistiques ne sont pas homogènes** :
- IC et IC EU : « AVG », période non indiquée ;
- Pepperstone : moyenne d'août 2026, rollover compris (FX, métaux, crypto), sans période pour les indices ;
- FP : MT4, « December 2026 » pour le Raw ; Standard australien pour les indices et les crypto, sans commission ;
- Tickmill : médiane sur 30 jours pendant les heures principales ;
- Fusion : moyenne du 12 au 16 octobre 2026.

Unités : pips pour les FX ; dollars pour les métaux, les indices et les crypto. Les valeurs Fusion de l'or et de l'argent sont converties.

| Symbole | IC (web) | IC (PDF) | IC EU | Pepperstone | FP | Tickmill | Fusion | Commission AR (Raw) |
|---|---|---|---|---|---|---|---|---|
| XAUUSD | 0,09 | - | 0,08 | 0,12 | 0,09 | 0,09 | 0,078 | 6 à 7 USD par lot de 100 oz (Fusion et Axi 4,5) |
| XAGUSD | 0,03 | - | 0,01 | 0,029 | 0,05 | 0,021 | 0,0257 | idem, par lot de 5000 oz chez IC, Fusion et Exness |
| US100/USTEC/NAS100 | 1,807 | 1,24 | 1,57 | 1 | 0,66 (Std AU) | 1,93 | 0,80 | 0, sauf Exness 0,625 |
| US500 | 0,492 | 0,31 | 0,36 | 0,4 | 0,25 (Std AU) | 0,39 | 0,32 | 0, sauf Exness 0,25 |
| US30 | 1,411 | 0,77 | 1,09 | 2 | 1,92 (Std AU) | 2,52 | 1,74 | 0, sauf Exness 0,625 |
| GER40/DE40 | 1,338 | 1,42 | 1,46 | 1,1 | 2,07 (Std AU) | 0,91 | 1,29 | 0, sauf Exness 0,625 |
| UK100 | 2,133 | 1,26 | 1,50 | 1,5 | 1,66 (Std AU) | 0,9 | 1,20 | 0, sauf Exness 0,75 |
| JP225 | 8,858 | 6,56 | 7,63 | 7,5 | 9,5 (Std AU) | 6,04 | 6,00 | 0, sauf Exness 0,04 |
| BTCUSD | 12,01 | - | 6,46 | 9 | 18,84 (Std AU) | 24,9 | 17,59 | 0 en général |
| ETHUSD | 2,9 | - | 2,97 | 2,01 | 4,42 (Std AU) | 2,06 | 2,70 | 0 en général |
| EURUSD (pips) | 0,01 (douteux) | - | 0,06 | 0,1 | 0,19 | 0,1 | 0,03 | 0,45 à 0,7 pip |
| GBPUSD | 0,04 | - | 0,26 | 0,3 | 0,31 | 0,3 | 0,06 | idem |
| USDJPY | 0,03 | - | 0,22 | 0,3 | 0,55 | 0,1 | 0,06 | idem |
| AUDUSD | 0,02 | - | 0,10 | 0,1 | 0,43 | 0,1 | 0,02 | idem |
| EURGBP | 0,27 | - | 0,25 | n/d | 0,27 | 0,4 | n/d | idem |
| USDCAD | 0,04 | - | 0,23 | 0,2 | 0,73 | 0,2 | 0,12 | idem |
| XTIUSD | 0,034 | - | 0,03 | 2,4 (unité ?) | 0,05 (Std AU) | 0,04 | 0,0286 (contrat 1000) | 0 en général |

Pour Exness, je n'ai obtenu que les commissions. Pour Vantage, aucun spread moyen n'est publié pour l'or. Pour Axi, l'or est à 0,065 en moyenne sur le compte Pro (CO-33).

---

## 5. Levier : ESMA comparé aux entités internationales

**Règles ESMA de 2018 pour les clients de détail (CO-36, CO-37) :**
- leviers : 30:1 FX majeures ; 20:1 FX non majeures, or et indices majeurs ; 10:1 matières premières hors or et indices non majeurs ; 5:1 actions ; 2:1 crypto ;
- clôture des positions à 50 % de marge, par compte ;
- protection contre le solde négatif ;
- avertissements de risque normalisés : 74 à 89 % des comptes de détail perdent de l'argent selon le communiqué de 2018.

Le FAQ (CO-37) définit les **paires majeures** comme toute paire formée de deux devises parmi USD, EUR, JPY, GBP, CAD et CHF : **AUDUSD est donc une paire non majeure (20:1)**. Les **indices majeurs** sont FTSE 100, CAC 40, DAX30, DJIA, S&P 500, NASDAQ Composite, NASDAQ 100, Nikkei 225, ASX 200 et EURO STOXX 50.

Taux de comptes perdants publiés en 2026 par les entités UE : IC Markets EU 73,46 % ; Pepperstone EU 74,1 % ; Tickmill Europe 74 %.

**Entités internationales lues :**

| Courtier | Levier maximal publié |
|---|---|
| IC global | compte jusqu'à 1:5000 ; or jusqu'à 1:2000 ; indices jusqu'à 1:500 |
| Pepperstone Bahamas | 200:1 en détail |
| FP global | 1:500 |
| Tickmill global | 1:1000 |
| Exness | « Unlimited », stop-out 0 % |
| Axi | 1000:1 |

Ces entités hors UE ne sont en principe pas destinées aux résidents de l'UE : le site global de FP Markets l'écrit explicitement.

**Conséquences de marge sous ESMA [calcul] :**
- XAUUSD à 4 200 USD l'once : 1 lot vaut 420 000 USD de nominal, la marge à 1:20 est de 21 000 USD, et de 2 100 USD pour 0,1 lot.
- NAS100 à 26 000 points, à 1 USD par point : marge de 1 300 USD par contrat.
- BTC (1 lot = 1 BTC chez Pepperstone) : marge de 33 000 à 45 000 USD par BTC pour un prix de 66 000 à 90 000 USD. Avec un compte modeste, seuls les micro-lots sont utilisables.
- EURUSD : marge d'environ 3 333 EUR par lot à 1:30.

Le levier ESMA ne gêne pas un scalpeur qui risque 0,5 à 1 % par trade avec des stops courts. Il limite en revanche la taille des positions si le stop est très serré et le compte petit.

---

## 6. Coût complet et volatilité intrajournalière (mes calculs)

### 6.1 Coût complet aller-retour de l'or, en USD/oz [calcul]

| Courtier et compte | Spread | Commission AR / 100 oz | Coût complet |
|---|---|---|---|
| Axi Pro | 0,065 (moyenne) | 0,045 | 0,110 |
| Fusion Zero | 0,078 (moyenne du 12 au 16/10/2026) | 0,045 | 0,123 |
| IC EU Raw | 0,08 | 0,07 | 0,150 |
| FP Raw | 0,09 | 0,06 | 0,150 |
| Tickmill Raw | 0,09 (médiane) | 0,06 | 0,150 |
| IC global Raw | 0,09 | 0,07 | 0,160 (même chiffre que CO-25) |
| Pepperstone Razor | 0,12 | 0,07 | 0,190 |

### 6.2 Amplitude médiane de 15 min par heure UTC (début de barre)

Les chiffres de 2025 viennent de HistData M1 bid, horodaté en EST fixe et converti en UTC par +5 h.

- **XAUUSD 2025** (354 011 barres) : 1m 1,05 ; 15m 4,45. Par heure :
  - 0 h 3,57 ; 1 h 5,03 ; 2 h 5,5 ; 3 h 4,36 ; 4 h 3,6 ; 5 h 3,39 ;
  - 6 h 4,35 ; 7 h 4,66 ; 8 h 4,98 ; 9 h 4,33 ; 10 h 4,25 ; 11 h 3,98 ;
  - 12 h 4,33 ; **13 h 6,54 ; 14 h 7,87 ; 15 h 7,26** ; 16 h 5,2 ; 17 h 4,41 ;
  - 18 h 3,83 ; 19 h 3,26 ; 20 h 3,44 ; 21 h 2,67 ; 22 h 2,64 ; 23 h 3,42.
- **NSXUSD (Nasdaq 100) 2025** (340 553 barres) : 1m 5,79 ; 15m 24,76 ; **14 h 53,3 ; 15 h 59,4**.
- **SPXUSD 2025** (339 136 barres) : 1m 1,212 ; 15m 5,241. Par heure :
  - 13 h 6,07 ; **14 h 10,15 ; 15 h 11,48** ; 16 h 9,84 ; 20 h 9,02 ;
  - 4-5 h 2,53-2,55.
- **GRXEUR (DAX) 2025** (335 900 barres) : 1m 5,1 ; 15m 23,98. Par heure :
  - 7 h 31,12 ; **8 h 51,88** ; 9 h 37,44 ; 14 h 37,53 ; 15 h 38,59 ;
  - 3-4 h 12,0-12,5.
- **EURUSD 2025** (372 084 barres) : 1m 1,3 pip ; 15m 6,0 pips. Par heure :
  - 7 h 7,8 ; 8 h 8,7 ; 13 h 9,0 ; 14 h 9,8 ; **15 h 11,2** ;
  - 22 h 3,2.
- **Contrôles croisés :**
  - futures NQ 2025 du 1er janvier au 25 juillet (CO-43) : 15m 27,5 ; 14 h 60,75 ; 15 h 57,12 ;
  - futures ES du 17/11/2020 au 19/07/2024 (CO-44) : 15m 3,75 ; 14 h 8,5 ;
  - SPXUSD 2024 (miroir CO-42) : 15m 3,548 ; 15 h 8,86 ;
  - GRXEUR 2024 : 15m 16,03 ; 8 h 31,99.
- **Or, autres flux :**
  - XAUUSDT perpétuel Binance de novembre 2026 : 15m 5,93 ; pics à 13-15 h (environ 8,9 à 9,3) et à 1 h (10,76) ;
  - flux tick HF de novembre 2025 (CO-41), bid : 15m 5,96.
- **BTCUSDT spot Binance, novembre 2026 :** 1m 40,06 ; 15m 195,98 ; **15 h 381**.

### 6.3 Ratio coût complet / amplitude médiane 15 min [calcul]

| Symbole (période des amplitudes) | Coûts retenus (du moins cher au plus cher) | Toute la journée | Au pic |
|---|---|---|---|
| XAUUSD (2025 ; pic à 14 h) | 0,110 à 0,190 USD | 2,5 à 4,3 % | 1,4 à 2,4 % |
| NAS100 (2025 ; pic à 15 h) | 0,80 (Fusion) à 1,93 (Tickmill) | 3,2 à 7,8 % | 1,3 à 3,2 % |
| GER40 (2025 ; pic à 8 h) | 0,91 (Tickmill) à 1,46 (IC EU) ; 2,07 en FP Standard | 3,8 à 6,1 % (8,6 %) | 1,8 à 2,8 % (4,0 %) |
| US500 (2025 ; pic à 15 h) | 0,25 (FP Std) / 0,32 (Fusion) à 0,492 (IC web) | 4,8 à 9,4 % | 2,2 à 4,3 % |
| BTCUSD (nov. 2026 ; pic à 15 h) | 6,46 (IC EU) à 24,9 (Tickmill) | 3,3 à 12,7 % | 1,7 à 6,5 % |
| EURUSD (2025 ; pic à 15 h) | 0,48 pip (Fusion) à 0,8 pip (Pepperstone) | 8,0 à 13,3 % | 4,3 à 7,1 % |

**Cohérence avec une donnée interne du projet.** Le fichier `research/scan_symboles_lot1.csv` est calculé sur un flux MT5 de prop firm et sur Binance. Il utilise le coût Fusion majoré d'une marge et l'amplitude vraie moyenne en heures actives. Son classement est le même : cout/tr_m15 vaut 0,0163 pour NAS100, 0,0165 pour XAUUSD, 0,0341 pour JPN225, 0,0436 pour US500, 0,0474 pour GER40, 0,089 pour EURUSD et 0,1129 pour BTCUSD. C'est une donnée interne, pas une source externe.

### 6.4 Spread par heure sur un flux tick or (CO-41, novembre 2025, 1,47 million de ticks)

**Spread ask-bid :**
- médiane 0,610 USD ; moyenne 0,783 ;
- 10e centile 0,520 ; 90e centile 0,787 ;
- maximum 14,99.

**Médiane par heure UTC :** 0,60 à 0,65 la plupart des heures, 0,697 à 0 h, **0,92 à 23 h** (réouverture après la pause ; l'heure 22 est absente) et 0,747 à 11 h.

**Moyennes par heure :** **1,527 à 8 h, 1,768 à 9 h**, 1,194 à 11 h. Ces pointes ponctuelles sont invisibles dans une médiane.

Ce flux n'est pas un flux Raw : sa médiane de 0,61 est environ 5 à 7 fois les moyennes Raw publiées. Il sert à établir un **profil horaire relatif**, pas un niveau de spread.

---

## 7. Données historiques gratuites (accès vérifié par requête HTTP simple)

### 7.1 HistData.com (CO-39, CO-40, CO-51)

- **Accès :**
  - gratuit, sans compte, via le formulaire du site (POST vers `/get.php` avec un jeton de page) ;
  - robots.txt n'interdit que /wp-admin/ ;
  - FTP et mises à jour automatiques payants (7 USD par mois et par format) ;
  - « DataFiles Last Updated at: 2026-11-16 ».
- **Instruments :** 66. M1 depuis 2009/mars pour XAU/USD ; depuis 2010/novembre pour SPX/USD, NSX/USD, GRX/EUR (DAX), UKX/GBP, JPX/JPY, WTI/USD et BCO/USD ; depuis 2009/mai pour XAG/USD.
- **Ticks :** XAUUSD de 2009 à 2026, avec bid et ask.
- **Format M1 :**
  - lignes `YYYYMMDD HHMMSS;O;H;L;C;V` en **bid uniquement** ;
  - volume toujours à 0 ;
  - « Eastern Standard Time (EST) time-zone WITHOUT Day Light Savings adjustments », soit UTC-5 fixe.
- **Format ticks :** `YYYYMMDD HHMMSSNNN,Bid,Ask,Volume`.
- **Téléchargements vérifiés :**
  - NSXUSD 2025 : 5,3 Mo, 340 553 barres, avec un rapport d'état des trous ;
  - XAUUSD 2025 : 354 011 barres ;
  - SPXUSD 2025 : 339 136 ;
  - GRXEUR 2025 : 335 900 ;
  - EURUSD 2025 : 372 084.

  Sur les indices, on observe une pause quotidienne d'environ 16:15 à 18:00 EST.
- **Verdict :** c'est la meilleure base gratuite pour M1 2019-2026 sur l'or, le Nasdaq 100, le S&P 500 et le DAX. Il faut ajouter un **modèle d'ask** (spread) et garder à l'esprit que le flux source n'est pas documenté. Pour l'or, des ticks bid/ask sont disponibles pour calibrer un profil de spread propre à ce flux.

### 7.2 Binance Data Collection (CO-38)

**Accès :** sans authentification. Listing via `https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=...`, fichiers via `https://data.binance.vision/data/...`. Une somme de contrôle .CHECKSUM accompagne chaque zip.

**Klines 1m :**

| Marché | Symbole | Période |
|---|---|---|
| Spot | BTCUSDT, ETHUSDT | 2017-08 à 2026-11 (zips mensuels) |
| Spot | PAXGUSDT | 2020-08 à 2026-11 |
| Futures UM | BTCUSDT, ETHUSDT | 2020-01 à 2026-11 |
| Futures UM | **XAUUSDT** | **2025-12 à 2026-11** (aggTrades sur la même période) |
| Futures UM | XAGUSDT | 2026-01 à 2026-11 |
| Futures UM | PAXGUSDT | 2025-03 à 2026-11 |

**bookTicker (meilleur bid/ask) en futures UM :**
- BTCUSDT : quotidien du 2023-05-16 au 2024-03-30, mensuel de 2023-05 à 2024-04 ;
- ETHUSDT : mensuel de 2023-05 à 2024-04 ;
- XAUUSDT : aucun.

La carte CO-47 confirme que le fichier 2024-04 fait 0 octet et que tout ce qui suit 2024-05 renvoie 404.

**Vérification :** la somme SHA-256 de XAUUSDT-1m-2026-11.zip correspond à son fichier .CHECKSUM. 43 200 lignes par mois de 30 jours (aucun trou en novembre 2026).

**Formats :**
- depuis 2025, les klines spot ont des **horodatages en microsecondes** (16 chiffres) ;
- les klines futures sont en millisecondes avec une ligne d'en-tête.

**Verdict :** c'est la référence pour BTC et ETH de 2019 à 2026. Pour l'or, l'historique est trop court (XAUUSDT : 12 mois). PAXG est un jeton adossé à l'or qui cote 24 h sur 24, 7 jours sur 7, avec une prime ou une décote : c'est un indicateur approché, pas un substitut au CFD.

### 7.3 Hugging Face (API publique et datasets-server, sans jeton)

| Jeu de données | Contenu vérifié | Période vérifiée | Spread / bid-ask | Remarques et signaux d'alarme |
|---|---|---|---|---|
| **CarlosSilva1/xauusd-ticks** (CO-41) | timestamp en ms UTC, bid_price, ask_price, bid_volume, ask_volume ; parquet partitionné par année et mois ; 286 823 542 lignes ; 2,65 Go | du 2021-05-24 au 2026-05-24 (carte) ; échantillons de novembre 2025 lus | **oui (bid et ask)** | Licence CC-BY-4.0 selon l'auteur, mais provenance « reconstructed from broker data », courtier non nommé. Spread médian de 0,61 USD, donc **pas un flux Raw**. Les volumes de type 0,00012 et les prix à 3 décimales évoquent un flux de banque ou d'ECN de détail (mon inférence, non vérifiée). |
| **elthariel/histdata_fx_1m** et **Analyxis/histdata_fx_1m** (CO-42) | parquet `ts, open, high, low, close, volume` (UTC) plus un fichier `gaps.parquet` par symbole ; 66 symboles dont xauusd, nsxusd, spxusd, grxeur ; 385 211 492 lignes | footer lu : xauusd du 2009-03-15 au **2025-03-21** ; nsxusd et spxusd du 2010-11-14 au 2025-03-21 ; grxeur du 2010-11-15 au 2025-03-21 | non (bid HistData) | « License: unknown » écrit par l'auteur. Le fichier xauusd fait exactement la même taille dans les deux dépôts (66 576 288 octets) : ce sont des copies. Pratique, mais **14 mois de retard** sur HistData. |
| **mdelcristo/NQ-F_1min_OHLCV_Parquet** (CO-43) | OHLCV 1m, futures NQ, horodatage UTC (1380 barres par jour) ; 3 666 771 lignes | de 2015 au 2025-07-25 (fichiers annuels) | non | **Aucune carte, aucune provenance** (licence MIT seulement). Série **non ajustée** : saut de 445 points le 2025-06-20 à 13:42 (roulement de juin) et de 404,5 points le dimanche 2025-04-13. |
| **Khanhpham1992/es-futures-1m** (CO-44) | `es_continuous_1m.parquet` : instrument_id (identifiants de type Databento), OHLCV et colonnes ajustées | du 2020-11-17 au 2024-07-19 | non | **Couverture trouée** : 528 jours seulement sur environ 3,7 ans. Colonnes « adj_* » **négatives** (ajustement arrière par différence). Pas de carte (« Entry not found »). Le dépôt msj-21/es-futures-1m contient les mêmes noms de fichiers. |
| **karam1533/gold_1min_datset** (CO-45) | xauusd_m1 : timestamp, OHLC, volume (ticks), **spread** (en prix) ; 3 533 684 lignes | du 2016-09-01 01:05 au 2026-09-25 22:59 (heure serveur probable) | spread d'export MT5 | **Aucune carte, courtier inconnu.** Spread médian par an incohérent (0,34 en 2016 ; 0,05 en 2022 ; 0,16 en 2025 ; 0,04 en 2026), ce qui suggère un changement de flux ou de type de compte. À n'utiliser qu'en contrôle grossier. |
| **vaquum/binance_btcusdt_1m_klines** (CO-46) | parquet 1m BTCUSDT spot avec plus de 17 colonnes ; 3 650 780 lignes | du 2020-01-01 au 2026-12-11 (footer lu) | non | Export quotidien d'une base « origo.binance_spot_klines », UTC. Doublon pratique de Binance. |
| **Torch-Trade/btcusdt_perp_bookticker_features_1m_05_2023_to_03_2024** (CO-47) | caractéristiques 1m issues du bookTicker : spread en points de base, déséquilibre, microprix ; 460 265 lignes | du 2023-05-16 11:49 au 2024-03-31 23:59 | **oui (spread en pb)** | Documente l'arrêt des dumps bookTicker de Binance après 2024-03. « Data © Binance. Redistributed under fair use » selon l'auteur. |

**Recherches sans résultat utile :** « DAX 1m », « sp500 1 minute », « nasdaq minute », « forex tick ». Pour l'or, il existe beaucoup de miroirs (« xauusd-gold-price-historical-data-2004-2025 », copie d'un jeu Kaggle ; fichiers `DAT_MT_XAUUSD_M1_*`, copies de HistData au format MetaTrader jusqu'à 2026-01).

### 7.4 Autres sources

- **FirstRate Data (CO-48) :**
  - échantillons gratuits « No sign-up needed », 746 tickers, 1m, 5m, 30m, 1h et 1d, « two weeks » ;
  - la page annonce « 21 Sep 2026 – 2 Oct 2026 », mais **le zip NQ téléchargé couvre du 2026-11-27 au 2026-12-11** (14 595 barres 1m, plus une ligne d'en-tête) et contient aussi le contrat NQZ26 complet en 1m (6,99 Mo) ;
  - futures : « Unadjusted continuous front-month series », heure de l'Est américain, barres sans volume omises ;
  - le jeu complet NQ commence le 2008-01-02, mais il est payant ;
  - verdict : utile pour valider un format, **inutile pour 2019-2026**.
- **Bybit public trading data (CO-49) :** listing public de fichiers de transactions quotidiens `.csv.gz`. BTCUSDT du 2020-03-25 au 2026-12-11 (2 453 fichiers) ; XAUTUSDT (jeton or) du 2025-04-03 au 2026-12-11 (618 fichiers). Ce sont des transactions, pas des cotations : il faut reconstruire les barres.
- **CryptoDataDownload (CO-50) :** « No login », OHLCV 1d, 1h et 1m sur plus de 20 sources. Licence **CC BY-NC-SA 4.0 (non commerciale)**.
- **GitHub philipperemy/FX-1-Minute-Data (CO-51) :** outil et API de téléchargement HistData (`pip install histdata`), lien Google Drive « All instruments - 1Minute - 2000 / 2024 » de 3 Go. Rappel du format bid en EST sans heure d'été.
- **TrueFX (CO-52) :** ticks institutionnels (Integral OCX), mais « Please log in or register for free access to the historical data downloads ». **Exclu : authentification requise.**
- **Refus et échecs :**
  - Tardis.dev : fichier gratuit du premier du mois, HTTP 429 « This account has reached its data transfer limit » ;
  - Stooq (`stooq.com/db/h/`) : aucune réponse HTTP ;
  - historique de ticks Exness : « Please sign in or register for full access » ;
  - Dukascopy : non utilisé (consigne).

### 7.5 Recommandation de pile de données par symbole

| Symbole | Base M1 2019-2026 | Bid/ask ou spread | À ajouter |
|---|---|---|---|
| XAUUSD | HistData M1 (bid), du 2019-01 au 2026-11 | ticks HistData (bid/ask) ou HF CarlosSilva1 de 2021 à 2026 pour le **profil horaire** du spread | spread Raw publié (0,08 à 0,12) multiplié par le profil horaire, commission de 0,045 à 0,07 USD/oz, slippage |
| NAS100 / US500 / GER40 | HistData NSX, SPX, GRX M1 (bid), du 2019 au 2026-11 | aucune source gratuite | spread publié (section 4) multiplié par un profil horaire, élargissement hors séance cash à mesurer |
| BTC / ETH | Binance klines 1m spot (dès 2017-08) ou futures UM (dès 2020-01) | bookTicker BTC de 2023-05 à 2024-04 seulement | spread CFD du courtier (6,46 à 24,9 USD) ; week-ends ; swap |
| Validation finale | historique de ticks réels du courtier dans le testeur MT5, plus 2 à 4 semaines d'**enregistrement du spread en démo et en réel** aux heures visées | | |

---

## 8. Pièges

1. **Unités :**
   - Fusion publie l'or en pips de 0,1 (0,78, soit 0,078 USD), l'argent en pips de 0,01 et XTIUSD en pips de 0,01 avec un contrat de 1000 ;
   - les autres courtiers publient l'or en dollars ;
   - MT5 affiche des points (1 pip = 10 points en FX) ;
   - SpotCrude chez Pepperstone : unité non précisée.
2. **Statistiques différentes :**
   - moyenne (IC, Pepperstone, Fusion, FP) contre médiane (Tickmill) contre « from » ou minimum (Axi, comptes) ;
   - mois complet rollover compris (Pepperstone) contre 5 jours (Fusion) contre 30 jours « heures principales » (Tickmill) contre période non dite (IC) ;
   - une médiane en heures principales paraît mécaniquement meilleure qu'une moyenne sur toutes les heures.
3. **Un même courtier, plusieurs chiffres :**
   - IC USTEC 1,807 (web) contre 1,24 (PDF) ; US30 1,411 contre 0,77 ;
   - IC Standard « 0.8 / 0.1 » (minimum supérieur à la moyenne) ;
   - EURUSD Raw 0,01 dans le tableau contre « 0.1 » dans le texte ;
   - Axi : minimum de 0,09 contre moyenne de 0,065.
4. **Commission de l'or chez Pepperstone :** contradiction entre la page Matières premières et la page Comptes (0,07 USD/oz d'écart).
5. **Commissions sur indices chez Exness** (0,625 USD aller-retour par contrat USTEC en Raw) et **volumes minimums inhabituels** (USTEC 0,05 ; US500 0,14 ; DE30 0,07 ; JP225 3 lots).
6. **Tailles de contrat :** XAG = 5000 oz (IC, Fusion, Exness) ; indices = 1 USD par point par contrat (IC, Fusion, Exness) ; lot minimum MT5 des indices IC = 0,1 (JP225 : 1). Une erreur de taille de contrat fausse le dimensionnement et le coût par lot.
7. **Heure serveur GMT+2/+3** (clôture alignée sur 17:00 New York) chez IC, Pepperstone, Vantage et Axi. **Pause quotidienne de l'or** à 23:59-01:01 heure serveur (Axi), avec ouverture à 01:01 ou 01:02 selon le courtier. Tickmill étiquette « GMT » des horaires qui ressemblent à l'heure serveur.
8. **Heure d'été :** les ouvertures cash bougent en UTC (US : 13:30 l'été, 14:30 l'hiver ; Xetra : 07:00 ou 08:00 UTC). HistData est en EST **fixe**, sans heure d'été, et Binance est en UTC. Les filtres horaires de l'EA doivent être calés sur l'heure du marché, pas sur une heure UTC fixe.
9. **Rollover :** le spread s'élargit et le marché fait une pause (heure 22 UTC absente du flux or, médiane de 0,92 à 23 UTC contre 0,61). Les moyennes « including rollover » de Pepperstone sont gonflées par rapport à la séance active. Ne pas scalper de 21 h à 23 h UTC.
10. **Moyenne ou médiane :** sur le flux tick or, la moyenne horaire atteint 1,5 à 1,8 USD à 8-9 h UTC alors que la médiane est d'environ 0,62. Les pointes de spread lors des annonces sont invisibles dans une médiane, d'où la nécessité d'un filtre de spread en temps réel.
11. **HistData M1 = bid seul,** volume nul, flux non documenté. Un backtest sans modèle d'ask surestime les gains des achats et les pertes des ventes de manière asymétrique.
12. **Binance :**
    - horodatages en microsecondes depuis 2025 (spot), en millisecondes avec en-tête (futures) ;
    - marché ouvert 24 h sur 24, 7 jours sur 7, y compris XAUUSDT, alors que l'or CFD est fermé le week-end : il faut filtrer les barres du week-end ;
    - PAXG et XAUT sont des jetons, avec prime ou décote et une liquidité plus faible.
13. **Futures contre CFD :** séries NQ et ES non ajustées, avec des sauts de roulement de 445 points ; colonnes ajustées négatives ; trous de couverture (ES : 528 jours sur environ 925 jours de bourse). Le cash CFD intègre un financement et n'a pas de roulement trimestriel, mais il est soumis au calendrier propre au courtier.
14. **Provenance et licence des jeux Hugging Face :** « License: unknown » (elthariel), courtier non nommé (CarlosSilva1), aucune carte (mdelcristo, Khanhpham1992, karam1533). À usage de recherche interne seulement, avec recoupement systématique.
15. **Spread d'un flux gratuit ≠ spread de votre compte :** le flux tick or HF a une médiane de 0,61 USD alors que les comptes Raw publient 0,065 à 0,12. Il ne faut pas copier le niveau, seulement la forme horaire.
16. **Commission en pourcentage du nominal** (Darwinex, environ 0,005 % aller-retour) : son coût en USD/oz double quand l'or double.
17. **Prix de l'or en forte hausse :** l'amplitude en dollars croît avec le prix. Il faut exprimer stops et objectifs en ATR ou en pourcentage, pas en dollars fixes.
18. **Swaps :** triple le mercredi pour FX et métaux, le vendredi pour les indices (IC, Exness) ; 10 % par an sur les crypto longues chez Tickmill. C'est sans effet en intrajournalier pur, mais coûteux si une position passe la nuit.
19. **Levier UE sur les crypto (2:1)** et marge de l'or (21 000 USD par lot à 1:20) : de petits comptes ne peuvent pas trader 1 lot.
20. **Comparatifs publiés par des courtiers** (Vantage, CO-25) : conflit d'intérêts. Les chiffres concurrents sont invérifiables (note D).
21. **Entités offshore :** levier de 1:500 à illimité, stop-out de 0 à 20 % (Exness, FP, Vantage), mais en principe pas de clients UE. Ne pas calibrer la gestion de risque sur des conditions inaccessibles au trader.
22. **Page FirstRate et contenu réel du zip** ne correspondent pas (période annoncée contre période livrée) : il faut toujours inspecter les fichiers.

---

## 9. Hypothèses de stratégies issues de cet axe (à tester, aucune n'est validée)

Ces hypothèses découlent seulement des **coûts publiés** et de la **structure horaire de la volatilité** que j'ai mesurée. L'avantage directionnel lui-même doit être démontré par backtest (autres axes : momentum et cassures intrajournalières, validation). Les statistiques ci-dessus sont descriptives, pas des résultats de stratégie.

### H1. Cassure ou momentum d'ouverture cash US sur NAS100 (US500 en contrôle)

- **Avantage :** la volatilité et les flux se concentrent à l'ouverture cash (13:30 UTC l'été, 14:30 UTC l'hiver). L'amplitude 15 min y est 2,4 fois plus grande, donc le coût pèse 2 à 3 fois moins que sur la journée.
- **Symboles :** NAS100, USTEC, US100 (Fusion NAS100 0,80 ; Pepperstone 1 ; IC EU 1,57 ; IC 1,807 ; Tickmill 1,93). US500 en symbole de contrôle.
- **Unité de temps et horizon :** signal M5, exécution M1. Position de 5 à 90 min, sortie forcée avant 16:00-17:00 UTC (heure d'été à recaler).
- **Fréquence :** 0 à 1 trade par séance US, soit environ 150 à 250 par an.
- **Paramètres :**
  - opening range de 5 à 30 min : au-delà, le pic est consommé (sur NQ 2025 S1, amplitude 15 min médiane de 60,75 points à 14 h UTC et 57,1 à 15 h, contre 46,0 à 16 h et 45,25 à 17 h) ;
  - stop de 0,5 à 1,5 fois l'opening range, ou de 0,5 à 1 fois l'ATR(M5,14) ;
  - sortie à 1 à 3 fois le risque ou sortie temporelle à 30-120 min ;
  - filtre : spread courant ≤ 2 fois le spread moyen publié.
- **Sensibilité aux coûts :** modérée. Le coût de 0,8 à 1,93 point représente 1,3 à 3,2 % de l'amplitude 15 min au pic. Avec un stop de 15 à 30 points, le coût vaut 3 à 13 % du risque, plus un slippage d'ouverture non publié.
- **Preuves :** descriptives, issues de mes calculs (HistData NSXUSD 2025 ; NQ 2025 S1 ; classement interne cohérent).

### H2. Or : cassure ou momentum pendant le chevauchement Londres-New York

- **Avantage :** l'amplitude 15 min de l'or vaut 6,5 à 7,9 USD à 13-15 h UTC contre 4,45 sur la journée (2025), et environ 9 USD sur XAUUSDT en novembre 2026. Le coût complet Raw (0,11 à 0,19 USD/oz) est le plus faible relativement à l'amplitude : 1,4 à 2,4 % au pic.
- **Symboles :** XAUUSD (Axi Pro, Fusion Zero, IC, FP, Tickmill, Pepperstone).
- **Unité de temps et horizon :** M1 à M5 ; position de 5 à 60 min.
- **Fréquence :** 0 à 2 trades par jour.
- **Paramètres :**
  - range de référence de 15 à 60 min avant 13:30 UTC ;
  - entrée sur cassure entre 13:30 et 16:00 UTC ;
  - stop de 0,5 à 1,5 fois l'ATR(M5,14), **et au moins 10 fois le coût aller-retour** (environ 1,5 à 2 USD), pour que le coût reste sous 10 % du risque ;
  - sortie temporelle à 30-90 min ;
  - aucune entrée de 21 h à 01 h UTC.
- **Sensibilité aux coûts :** faible à modérée ; le choix du compte fait varier le coût de 0,11 à 0,19.
- **Preuves :** descriptives (HistData XAUUSD 2025, Binance XAUUSDT novembre 2026, flux tick HF novembre 2025).

### H3. GER40 : ouverture de Xetra

- **Avantage :** l'amplitude 15 min atteint 51,9 points à 8 h UTC contre 24,0 sur la journée (2025). Le coût de 0,91 à 1,46 point (sans commission) représente 1,8 à 2,8 % au pic.
- **Symboles :** GER40, DE40, DE30.
- **Unité de temps et horizon :** M1 à M5 ; position de 5 à 60 min, sortie avant 10:00-11:00 UTC.
- **Fréquence :** 0 à 1 trade par jour.
- **Paramètres :**
  - opening range de 5 à 15 min après 07:00 UTC (été) ou 08:00 UTC (hiver) ;
  - stop de 0,5 à 1 fois l'ATR M5 ;
  - aucune entrée avant l'ouverture cash : les spreads hors séance sont probablement plus larges, illustré par le PDF Pepperstone de 2020, non mesuré pour 2026.
- **Sensibilité aux coûts :** modérée ; écart de 1 à 2,3 entre courtiers (0,91 à 2,07).
- **Preuves :** descriptives (HistData GRXEUR 2025 et 2024).

### H4. Couche de filtrage coût/volatilité et sessions (ce n'est pas une stratégie)

- **Avantage :** ne pas trader quand le coût relatif est élevé :
  - rollover ;
  - creux asiatique (or : 3,39 USD à 5 h UTC contre 7,87 à 14 h) ;
  - pointes de spread lors des annonces.
- **Symboles :** tous.
- **Règles :**
  - entrée seulement si (spread courant + commission) / ATR(M15) ≤ X %, avec X entre 3 et 8 % selon le symbole, calibré sur la section 6.3 ;
  - fenêtre horaire par symbole ;
  - blocage de 2 à 5 min autour des annonces majeures.
- **Sensibilité aux coûts :** c'est l'objet même de la couche.
- **Preuves :** profil horaire des spreads (CO-41), conseil du blog Axi d'éviter « 4–9 PM EST » (C), mesure Pepperstone « including rollover ».

### H5. BTCUSD : momentum de la séance US, uniquement chez un courtier à spread bas

- **Avantage :** l'amplitude 15 min vaut 381 USD à 15 h UTC contre 196 sur 24 h (Binance spot, novembre 2026). Le coût de 6,46 (IC EU) à 24,9 (Tickmill) représente 1,7 à 6,5 % au pic.
- **Symboles :** BTCUSD, ETHUSD.
- **Unité de temps et horizon :** M1 à M5 ; position de 5 à 60 min.
- **Fréquence :** 0 à 2 trades par jour.
- **Paramètres :**
  - fenêtre de 13:30 à 17:00 UTC ;
  - stop de 0,5 à 1,5 fois l'ATR(M5) ;
  - **seuil de coût strict :** pas de trade si le spread dépasse 2 fois la moyenne publiée par le courtier.
- **Sensibilité aux coûts :** élevée ; écart de 1 à 4 entre courtiers.
- **Contraintes :** levier UE 2:1 (micro-lots) ; week-ends ouverts chez IC ; swap élevé si la position passe la nuit.
- **Preuves :** descriptives (Binance 2026). Données longues disponibles (Binance depuis 2017-08 et 2020-01 ; Bybit depuis 2020-03).

### H6. Hypothèse négative : pas de scalping des FX majeurs en dessous de M15

- **Constat :** même sur compte Raw, le coût de l'EURUSD représente 8,0 à 13,3 % de l'amplitude 15 min sur la journée et 4,3 à 7,1 % au pic. Il faudrait un avantage 2 à 4 fois plus grand que sur l'or ou le NAS100.
- **Symboles :** EURUSD, GBPUSD, USDJPY, AUDUSD, EURGBP, USDCAD.
- **Unité de temps et horizon :** si l'on trade du FX, M15 à H1 et seulement entre 07 h et 16 h UTC.
- **Fréquence :** faible.
- **Paramètres :** horizon d'au moins 1 h ; objectif d'au moins 15 à 20 pips pour que le coût reste sous 5 %.
- **Sensibilité aux coûts :** très élevée.
- **Preuves :** mes calculs (HistData EURUSD 2025 et spreads publiés) et la donnée interne du projet (cout/tr_m15 de 0,089 pour EURUSD contre 0,0165 pour XAUUSD).

---

## 10. Questions ouvertes

1. Quels sont les spreads **réels** à 13:30-15:00 UTC (or, NAS100) et à 07:00-09:00 UTC (GER40) chez le courtier retenu ? Aucun courtier ne publie de profil horaire actuel. Il faut enregistrer le spread en démo et en réel pendant 2 à 4 semaines.
2. Quel est le slippage des ordres au marché ou stop à l'ouverture cash ? Il n'est publié par aucun courtier et doit être mesuré.
3. Quelle entité le trader utilisera-t-il ? Une entité UE (1:20 sur l'or et les indices, 1:2 sur les crypto) ou une entité offshore change le dimensionnement et le stop-out.
4. Pepperstone Razor facture-t-il une commission sur XAUUSD ? Les deux pages se contredisent.
5. Quelle profondeur d'historique de ticks réels le testeur MT5 offre-t-il chez le courtier retenu (or et indices, 2019-2026) ? Je n'ai pas pu le vérifier ici.
6. Le flux HistData (source non documentée) est-il assez proche du flux du courtier ? Il faut comparer quelques semaines M1 bid avec l'export MT5 du courtier.
7. Quelles sont les conditions juridiques de réutilisation des jeux Hugging Face (licence inconnue ou non vérifiable) ? Les cantonner à un usage interne de recherche.
8. Les moyennes « AVG » d'IC sont-elles pondérées par le temps ou par les ticks, et sur quelle période ?
9. Quels spreads Raw publie Exness (les commissions seules ont été obtenues) et quelle est la moyenne Vantage sur l'or (non publiée) ?

---

## 11. Échecs, refus et limites rencontrés

- **Dukascopy :** non utilisé (consigne : 429).
- **TrueFX :** historique accessible uniquement après inscription. Exclu.
- **Tardis.dev :** HTTP 429 « This account has reached its data transfer limit » sur un fichier gratuit. Pas de nouvel essai.
- **Stooq (`stooq.com/db/h/`) :** aucune réponse HTTP (code 000).
- **Historique de ticks Exness :** connexion requise. Le site Exness répond 403 à curl et Exa renvoie CRAWL_NOT_FOUND ; lu via Tavily pour le centre d'aide seulement.
- **FP Markets et Vantage :** 403 avec curl ; lus via Exa. Tavily a renvoyé une page brésilienne géolocalisée pour FP.
- **EUR-Lex :** 202 avec un corps vide, puis « Page Not Found » avec Tavily. J'ai utilisé le FAQ PDF de l'ESMA à la place.
- **URL 404 :**
  - IC : leverage-and-margin, metals, digital-currency ;
  - IC EU : spreads, leverage ;
  - Pepperstone : pricing, commodities/gold, metals, indices/spreads, en-eu/trading-accounts ;
  - Tickmill : /conditions/spreads, /trading-conditions, /conditions/trading-hours, /conditions/contract-specifications, ainsi que l'API /eu/api et le chemin « cryptocurrencies » (le bon chemin est « cryptos »).
- **Binance :** aucun bookTicker XAUUSDT ; bookTicker BTCUSDT arrêté en 2024-04 (fichier vide) ; XAUUSDT n'existe que depuis 2025-12.
- **Axi :** le tableau des spreads moyens du blog est une image que je n'ai pas pu lire.
- **Vantage :** ne publie pas de spread moyen sur l'or.
- **Exness :** spreads Raw non obtenus.
- **Hugging Face :** aucun jeu DAX 1m pertinent ; les cartes de plusieurs jeux sont vides (modèle par défaut) ou absentes.

---

## 12. Signaux d'alarme relevés

- **CO-25 (Vantage) :** comparatif de concurrents par un courtier, conflit d'intérêts, chiffres invérifiables (note D).
- **Axi :** « from 9 cents » contre « average $0.065 », incohérent ; tableau en image (CO-34).
- **IC :** minimum supérieur à la moyenne (Standard) ; texte et tableau EURUSD contradictoires ; page web et PDF divergents.
- **Pepperstone :** contradiction sur la commission de l'or.
- **Hugging Face :**
  - jeux sans carte ni provenance (CO-43, CO-44, CO-45) ;
  - « License: unknown » (CO-42) ;
  - flux non nommé (CO-41) ;
  - colonnes ajustées négatives et couverture trouée (CO-44) ;
  - spreads annuels incohérents (CO-45).
- **FirstRate :** période affichée et période livrée différentes (CO-48).
- **Fusion :** exécution « 4–34ms » tirée d'un rapport interne « available upon request », non vérifiable ; « Lowest Spread Forex Broker » est une récompense marketing.
