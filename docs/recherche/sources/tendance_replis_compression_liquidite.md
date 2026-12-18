# Tendance très court terme : replis, compression, prises de liquidité, niveaux et nombres ronds — recherche documentaire

Projet ScalpIA. Fichier de sources pour l'étape 3 (réserve d'occasions de scalping) et l'étape 4 (modèle d'IA).
Recherche faite le 18 décembre 2026.

Famille étudiée : le suivi de tendance à très court terme sur indices. Cela couvre le repli dans la tendance (pullback) ; la cassure après une compression de volatilité (squeeze, NR7, inside bar, contraction de range) ; les faux départs et les prises de liquidité (stop hunt, liquidity sweep, failed breakout) ; les niveaux de la veille, de la nuit et de la séance précédente (plus haut, plus bas, clôture, pivots) ; les nombres ronds.

## Comment lire ce fichier

- Tous les chiffres viennent de sources lues pendant cette session. Pour chaque source, la colonne « Lu » dit ce qui a vraiment été lu. Rien n'a été complété de mémoire.
- Ce sont les chiffres des auteurs, pas ceux du projet. Ils portent sur des contrats à terme américains (ES = S&P 500, NQ = Nasdaq-100, YM = Dow Jones), sur des CFD d'autres courtiers, sur des devises ou sur des actions. Aucun n'est un résultat de test ScalpIA. Chaque hypothèse doit être mesurée sur les ticks du projet (REGLES §6).
- Aucune règle ne vient de souvenirs de l'histoire des marchés. Chaque règle renvoie à une source.
- Codes des sources : **T** = tests de praticiens sur des sites divers ; **B** = pages du site RIP Backtest ; **K** = études du site KruegerAlgorithms ; **P** = articles scientifiques ou d'institution ; **E** = extraits courts, non lus en entier.
- Limite importante : 65 des 101 documents lus viennent de deux sites tenus chacun par un seul auteur (B : 32 pages ; K : 33 études). Ces deux sites sont les plus rigoureux trouvés (règles écrites avant le test, témoins au hasard, période cachée). Leurs conclusions vont dans le même sens que les 24 autres sites et les 12 articles. Mais ce ne sont pas 65 confirmations indépendantes.
- Vocabulaire :
  - 1 pb (point de base) = 0,01 % du prix. « Brut » = avant frais, « net » = après frais.
  - « Win rate » = part des trades gagnants. « PF » (profit factor) = total des gains divisé par total des pertes ; au-dessus de 1, la règle gagne.
  - « R » = le risque d'un trade, c'est-à-dire la distance entre l'entrée et le stop. Un gain de 0,1R vaut un dixième du risque. Une cible « 2R » est deux fois plus loin que le stop.
  - « t » = mesure de la solidité d'une moyenne. Sous 2, le hasard suffit à l'expliquer. Les sources demandent souvent 2,5 ou 3.
  - « ATR » = amplitude moyenne (plus haut moins plus bas). « ATR journalier » = amplitude moyenne d'une journée.
  - « Témoin » = la même mesure faite au hasard (autres jours, sens aléatoire, faux niveau) pour savoir ce que vaut le hasard.
  - « Période cachée » (holdout) = des données mises de côté, ouvertes une seule fois à la fin pour vérifier.
  - « PDH / PDL » = plus haut et plus bas de la veille. « Nuit » = entre la clôture de la séance de jour et l'ouverture suivante. « RTH » = séance de jour américaine, 09:30-16:00 à New York.
  - « Balayage » (sweep) = le prix dépasse un niveau connu puis revient de l'autre côté.
- Recherche faite : 16 requêtes variées (alphaXiv, Exa, Tavily), puis lecture directe des pages et des PDF. 101 documents lus au moins en partie : 62 en entier ou presque, 38 en partie (sections principales), 1 résumé seul. Plus une douzaine d'extraits courts.
- Frais : les tests sur futures comptent environ 0,79 point sur le Nasdaq et 0,62 point sur le S&P 500 par aller-retour (B21, T1). Le site K compte plus : DAX 2,5 points ; FTSE 1,5 ; Dow 4,0 ; Nasdaq 2,5 ; S&P 500 0,8 ; et 2,5 fois plus hors de la séance de jour (K7). Les spreads moyens annoncés par Fusion Markets sont plus bas (fiche projet 00_contexte : NAS100 0,80 ; US500 0,32 ; US30 1,74 ; GER40 1,29 ; UK100 1,20 point). Les coûts du site K valent donc 1,25 à 3 fois ces spreads annoncés (calcul fait ici : UK100 1,25 ; GER40 1,9 ; US30 2,3 ; US500 2,5 ; NAS100 3,1). Conséquence : un verdict « tué par les frais » chez K est à re-mesurer avec le spread réel. Un verdict « perd avant frais » ou « ne fait pas mieux que le témoin » reste valable.

## L'essentiel en dix points

1. **Aucune règle de la famille ne passe tous les contrôles d'une source sérieuse.** Le site B a testé 557 variantes dans 110 tests : 6 survivent, aucune dans cette famille (B2). Le site K a testé des milliers de règles de niveaux, de balayages, de replis et de figures sur des CFD d'indices : aucune ne garde un gain net confirmé sur sa période cachée (K7, K8, K9, K22, K33).
2. **Les niveaux connus sont touchés très souvent, mais c'est surtout de la géométrie.** La séance de New York casse un extrême de la nuit environ 94 % des jours (T7, T8). Le niveau le plus proche part en premier 78 % du temps (T4), et 92 % du temps quand il est au moins quatre fois plus près que l'autre (T1). Après le contact, c'est pile ou face : la journée clôture au-delà du niveau 50 à 52 % du temps (K32, T4).
3. **Un vrai niveau ne fait pas mieux qu'un faux niveau placé à la même distance.** Zones de stops atteintes en premier 49,6 % du temps, pour 50 % attendus (K2). Clôture au-delà du plus haut ou du plus bas de la veille : 50,4 %, contre 51,1 % pour un niveau inventé (T6). Les nombres ronds ne font pas mieux qu'une grille décalée (B15, K7).
4. **Les balayages portent une petite information, de la taille des frais.** Sur futures, chaque règle de balayage bat son témoin au hasard mais perd après frais (T1 ; B1 : environ 16 $ d'avance par trade pour 15,76 $ de frais). Sur CFD d'indices, ils font comme le hasard (K8, T3). Les cases positives qui reviennent dans plusieurs sources : la soirée et la nuit (B1, T2, T4) et l'achat après le balayage d'un plus bas (B1, T4).
5. **Les entrées sur repli ne choisissent pas de meilleurs moments que le hasard.** Gain brut nul ou négatif sur ES, NQ, DAX et CFD (B8, B9, B11, B12, B25, T15, T17, K1, K9). Sur le DAX, attendre le repli fait pire qu'entrer tout de suite (K1). En barres 1 minute, les frais font 96 % de la perte (B12).
6. **Une compression annonce un marché plus calme, pas une explosion.** Quatre mesures indépendantes : amplitude du lendemain d'un jour NR7 égale à 0,87 fois la normale (B6 ; T16 trouve 0,867) ; mouvement deux fois plus petit après un squeeze journalier (P2) ; range d'ouverture plus petit après un NR7 (T21). Le filtre « range serré » n'améliore pas les cassures (B7, K16, K33, T21).
7. **La taille du mouvement se prévoit, pas son sens.** L'heure de la journée et l'activité récente prévoient l'amplitude des 2 heures suivantes avec 40 % d'erreur, contre 65 % pour l'ATR journalier. Résultat confirmé sur période cachée (K14).
8. **Un win rate élevé s'achète avec une cible proche, et ne dit rien du gain.** Le hasard seul donne `stop / (stop + cible)` de gagnants (K17). Des règles à 63-71 % de gagnants perdent, parce que leur cible vaut 0,18 à 0,31 fois le risque (B18). Ajouter une cible monte le win rate dans tous les cas et baisse le résultat dans 86 % des cas (B22).
9. **En scalping, le coût en R décide.** Avec un stop de moins de 5 points sur le Nasdaq, les frais valent 0,29 fois le risque (B12). Un stop de 0,1 ATR journalier donne −0,371R net par trade, un stop de 0,3 ATR −0,094R (K25).
10. **Ce qui reste à tester en priorité** (candidats, aucun n'est prouvé) : rejet du plus haut ou du plus bas de la veille à l'ouverture (B3) ; retour dans la zone de valeur (B17) ; cassure du canal de Keltner (B13) ; premier croisement EMA9-VWAP du jour (K10) ; balayages de nuit côté achat (B1, T2, T4) ; persistance après un mouvement de 0,3 ATR (K25). Pour l'IA, la famille donne surtout des variables de contexte (distance aux niveaux, côté le plus proche, taille attendue, coût en R) et une liste de pièges de backtest.

---

## 1) Sources lues

Fiabilité : « élevée » = revue scientifique à comité de lecture ; « moyenne » = prépublication ou chercheur indépendant avec méthode claire et témoins ; « moyenne-faible » = praticien avec méthode décrite ; « faible » = site vendeur, échantillon court, méthode peu décrite ou extrait.

### 1.1 Tests de praticiens (sites divers)

| N° | Titre | Auteurs, année | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| T1 | Do Liquidity Sweeps Work? 16 Years of ES and NQ Tested | H. Fortuna (TradingEdge Journal), 2 nov. 2026 | https://tradingedgejournal.com/blog/do-liquidity-sweeps-work/ | En entier | Moyenne-faible à moyenne : praticien ; règles écrites avant, période cachée, témoin « minute au hasard », correction pour tests multiples |
| T2 | Liquidity sweep of the previous day's high and low: backtest | BacktestingMax, 23 nov. 2026 | https://www.backtestingmax.com/backtests/liquidity-sweep-of-previous-day-high-low | En entier, code compris | Moyenne-faible : vendeur d'outil ; spreads de CFD ; code publié ; pas de témoin au hasard |
| T3 | Does the Liquidity Grab Actually Work? We Tested 20,335 Sweeps | Vasil K. (FxBacktest), sept. 2026 | https://fxbacktest.app/research/liquidity-grab-win-rate/ | En entier | Moyenne-faible : témoin apparié ; aucun frais ; prix bid seul |
| T4 | Previous Day High & Low Statistics (PDH/PDL) | CRTLAB, données jusqu'au 6 nov. 2026 | https://crtlab.pro/tools/previous-day-high-low-statistics | Presque en entier | Moyenne-faible : vendeur ; sans frais ; marges d'erreur données |
| T5 | Backtest DAX (GER40) | CRTLAB, 2026 | https://crtlab.pro/backtest-dax | En entier | Faible à moyenne-faible : 420 jours seulement (futur DAX depuis mars 2025) |
| T6 | Does yesterday's high or low matter? 69,997 breaks, measured | Perfect Indicators, 27 août 2026 | https://perfectindicators.com/blog/does-yesterdays-high-or-low-matter | En entier (page courte ; la page de méthode détaillée n'a pas été lue) | Moyenne-faible : bon témoin (niveau inventé à la même distance) ; période et unité de temps non dites sur la page lue |
| T7 | 94% of Days, the Overnight Range Breaks — Here's Which Side (NQ Futures Study) | TradingStats, 3 févr. 2026 | https://tradingstats.net/overnight-high-low-breakout-strategy/ | Presque en entier | Faible à moyenne-faible : vendeur d'indicateurs ; fréquences seules, ni frais ni règle testée |
| T8 | How often does New York break the overnight range? NQ & ES | Florian (Steady Turtle), mis à jour le 10 juil. 2026 | https://steady-turtle.com/statistics/overnight-session-break-probability | En entier | Faible à moyenne-faible : fréquences seules |
| T9 | How Far Does Price Extend After Breaking the Previous Bar's High? | TradingStats, 7 juil. 2026 | https://tradingstats.net/price-extension-after-breakout/ | Presque en entier | Faible : mesure faite après coup sur la même bougie (les auteurs le disent) ; barres d'une heure et plus |
| T10 | ES Futures Statistics 2026 | J. Jusell (Jusell Trading Academy), mis à jour le 2 déc. 2026 | https://juselltradingacademy.com/es-futures-statistics-2026 | En entier | Faible : une seule année (228 séances) ; vendeur de formation ; méthode bien décrite |
| T11 | Liquidity Sweeps and ERL to IRL, Backtested on NQ | Holdout, 28 oct. 2026 | https://holdouttrading.com/learn/liquidity-sweep-backtest/ | En entier (page courte) | Faible à moyenne-faible : vendeur d'indicateurs ; peu de détails de méthode |
| T12 | Sweep, flip, delta: does the "smart money" setup work? 9 years of NQ (Myth Test #16) | M. Kant (Trading Decisions Lab), mis à jour le 31 oct. 2026 | https://www.tradingdecisionslab.com/research/liquidity-sweep-structure-flip | En entier | Moyenne-faible : témoin « sens au hasard », 380 variantes vérifiées sur des années récentes |
| T13 | Turtle Soup Strategy Backtest: Fading False Breakouts | WickCheck, 30 nov. 2026 | https://wickcheck.com/blog/turtle-soup/ | En entier | Faible à moyenne-faible : vendeur ; barres d'une heure |
| T14 | Liquidity sweep strategies: backtest results | Puravida Edge, 2026 | https://puravidaedge.com/blog/liquidity-sweep-strategies-backtest-results | En entier | Faible : vendeur de portefeuilles ; 12 mois ; chiffres dits « modélisés » ; frais non détaillés |
| T15 | The EMA 9/20 Pullback Loses Money on ES, and Our First Two Runs Hid It | tickstream, 10 sept. 2026 | https://tick-stream.xyz/blog/ema-9-20-pullback-es-two-ways-to-break-a-backtest | En entier | Moyenne-faible : vendeur de données qui publie ses propres erreurs ; barres d'une heure |
| T16 | The NR7 Breakout on ES Loses 74% of Its Profit to One Fill Rule | tickstream, 29 sept. 2026 | https://tick-stream.xyz/blog/narrow-range-breakouts-base-length-es-sp500 | Presque en entier | Moyenne-faible : témoin « jours au hasard » ; test en barres 5 minutes inclus |
| T17 | Moving-average pullback on NQ | Thinridge, testé le 16 nov. 2026 | https://thinridge.io/s/moving-average-pullback/nq | Presque en entier | Moyenne-faible : barres 1 minute sur 18,8 ans ; témoin « pile ou face » |
| T18 | 20 EMA pullback in a trend (NQ et ES) | CE Market Solutions, testé le 26 oct. 2026 | https://cemarketsolutions.com/research/strategies/ema-20-pullback-in-a-trend | Description, méthode, tableau des résultats | Faible : résultats bruts (sans frais), 2 ans, vendeur de rapports |
| T19 | Inside bar breakout (NQ et ES) | CE Market Solutions, testé le 26 oct. 2026 | https://cemarketsolutions.com/research/strategies/inside-bar-breakout?market=NQ&tf=5m | Description, méthode, tableau des résultats | Faible : idem |
| T20 | Bollinger Band squeeze, TTM style (NQ et ES) | CE Market Solutions, testé le 26 oct. 2026 | https://cemarketsolutions.com/research/strategies/bollinger-squeeze-ttm-style | Description, méthode, résumé chiffré ; tableau complet vu dans un extrait de recherche | Faible : idem |
| T21 | NR7 Strategy and Inside Day Breakouts: Toby Crabel's Idea Tested | S. Woods (Loomi.Ai), 27 juil. 2026, mis à jour le 28 sept. 2026 | https://www.loomiai.io/learn/nr7-inside-day-toby-crabel-strategy (adresse officielle indiquée par la page : northtape.com/learn/nr7-inside-day-toby-crabel-strategy/) | En entier | Moyenne-faible : 16 ans ; mais exécution supposée exactement au niveau (piège décrit par T16) |
| T22 | Price Breakout with NR7 Pattern | Oxfordstrat, sans date (données de 1980 à janvier 2016) | https://oxfordstrat.com/trading-strategies/price-breakout-nr7/ | Texte en entier ; graphiques non visibles | Faible pour nous : barres journalières, 42 marchés à terme |
| T23 | NR7 / Inside Day Breakout | Fractiz, sans date (données 2020-2024) | https://www.fractiz.com/strategies/nr7-inside-breakout/ | En entier | Faible : page d'outil ; barres journalières ; frais non dits |
| T24 | Pivot Point Strategy (projet de fin d'études EPAT) | T. García-Purriños (blog QuantInsti), 22 nov. 2019 | https://blog.quantinsti.com/pivot-point-strategy | En entier | Faible : 250 jours, 30 jours de vérification, sans frais |

### 1.2 Site RIP Backtest (B)

Un seul auteur (nom non relevé). Futures américains en barres 1 minute, frais comptés (ES 30,76 $ par aller-retour, soit 0,62 point ; NQ et YM 15,76 $, soit 0,79 point de NQ). Règles, variantes et « portes » écrites avant le test. Six portes (B32) : PF d'au moins 1,2 en validation ; au moins 50 trades par période ; t d'au moins 2,0 en développement (2,5 si plus de quatre variantes) ; résultat au-dessus du 95e centile d'entrées au hasard ; résultat encore positif sans les 10 meilleurs trades ; période cachée positive. Le témoin habituel : les mêmes trades déplacés sur d'autres jours, à la même heure. « Enterré » = au moins une porte échouée. Fiabilité : moyenne-faible à moyenne. Limites : auteur unique ; la période cachée a souvent déjà servi à d'autres tests du site ; plusieurs règles viennent de résumés de livres que l'auteur n'a pas pu vérifier.

Adresse d'une page = `https://ripbacktest.com/posts/` + la fin d'adresse du tableau (sauf B2 et B32).

| N° | Titre | Date | Fin d'adresse | Lu |
|---|---|---|---|---|
| B1 | Liquidity Sweep Reversal Strategy Backtest: Ten Unseen Years of NQ Futures | 16 nov. 2026 | liquidity-sweep-reversal-strategy-nq/ | En entier |
| B2 | What we've found so far (bilan du site) | mis à jour le 17 déc. 2026 | https://ripbacktest.com/findings/ | En entier |
| B3 | Sneaky Pivot Strategy Backtest: Previous Day High and Low Reversal on Dow Futures | 23 oct. 2026 | previous-day-high-low-strategy-ym/ | Corps entier et notes de données |
| B4 | Change of Character (ChoCh) Strategy Backtest: Market Structure Shift After a Liquidity Sweep on NQ | 26 oct. 2026 | change-of-character-choch-strategy-nq/ | Corps entier |
| B5 | Turtle Soup Trading Strategy: A 16-Year Backtest on ES Futures | 20 nov. 2026 | turtle-soup-trading-strategy-es-futures/ | Corps entier et notes de données |
| B6 | NR7 Trading Strategy Backtest: Does the Narrow Range Breakout Work on ES Futures? | 22 oct. 2026 | nr7-trading-strategy-es-futures | Corps entier et notes de données |
| B7 | Toby Crabel's Opening Range Breakout Backtest: the Stretch, NR7 and Inside Days on ES Futures | 25 nov. 2026 | toby-crabel-opening-range-breakout-es-futures | Corps entier et notes de données |
| B8 | Holy Grail Trading Setup: An Independent Intraday Backtest on ES Futures | 18 nov. 2026 | holy-grail-trading-setup-es-futures/ | Sections principales (sans annexes) |
| B9 | 9 EMA Strategy Backtest: NQ Futures, 5- and 15-Minute Bars, 2020 to 2026 | 2026 | 9-ema-strategy-nq-futures/ | Sections principales |
| B10 | Bull Flag Trading Strategy Backtest: Does It Work on NQ 5-Minute Charts? | 2026 | bull-flag-trading-strategy-nq/ | Sections principales |
| B11 | DAX Fibonacci Pullback Strategy Backtest: a YouTube Trend Day-Trading Rule, 2011 to 2026 | 7 nov. 2026 | dax-fibonacci-pullback-strategy/ | Sections principales |
| B12 | EMA 9/20 + VWAP Scalping Strategy Backtest: NQ Futures, 1-Minute Bars | 2026 | ema-vwap-scalping-strategy-nq/ | Sections principales |
| B13 | Keltner Channel Breakout Strategy Backtest: NQ Futures, 5-Minute Bars | 2026 | keltner-channel-breakout-strategy-nq/ | Sections principales |
| B14 | TTM Squeeze Strategy Backtest: Gold (XAUUSD), 1-Hour Bars, 2004 to 2026 | 2026 | ttm-squeeze-strategy-gold/ | Sections principales (sans annexes) |
| B15 | Round Number Trading Strategy Backtest: EUR/USD Psychological Levels | 2026 | round-number-trading-strategy-eurusd/ | Sections principales |
| B16 | Pivot Point Trading Strategy on GBP/USD: Classic Pivots Backtested on 15-Minute Bars | 2026 | pivot-point-trading-strategy-gbpusd/ | Sections principales |
| B17 | The Market Profile 80% Rule on ES Futures: Does the Value Area Fill? | 13 nov. 2026 | market-profile-80-percent-rule-es/ | Sections principales |
| B18 | TheStrat Trading Strategy Backtest: 2-1-2, 3-1-2 and 2-2 Reversals on 6 Years of ES Futures | 2026 | thestrat-trading-strategy-es-futures/ | Sections principales |
| B19 | ICT Silver Bullet Strategy Backtest: 6 Years of ES Futures, AM and PM Windows | 2026 | ict-silver-bullet-strategy-es/ | Sections principales |
| B20 | Trend Following vs Mean Reversion: 537 Backtests Compared | 22 oct. 2026, mis à jour le 7 déc. | trend-following-vs-mean-reversion/ | En entier (sauf la fin des questions-réponses) |
| B21 | How Much Do Trading Costs Eat? 537 Backtests Compared | 22 oct. 2026, mis à jour le 7 déc. | trading-costs-backtests/ | Sections 00 à 05 |
| B22 | Do Stop Losses Work? 188 Backtest Pairs With and Without | 22 oct. 2026, mis à jour le 30 nov. | do-stop-losses-work/ | Sections 00 à 04 |
| B23 | What Is a Good Risk-Reward Ratio? 1R vs 2R vs 3R in Our Backtests | 21 oct. 2026 | risk-reward-ratio-win-rate/ | Sections 00 à 04 |
| B24 | Day Trading Strategies Backtested: 34 Strategies, 44 Tests, One Survivor | 7 nov. 2026, mis à jour le 7 déc. | day-trading-strategies-backtested/ | Début seulement |
| B25 | Google AI's Fibonacci Scalping Strategy Backtest: ES | 2026 | fibonacci-scalping-strategy-es-futures/ | Verdict, données, résultats, déroulement des trades |
| B26 | EMA 5/8/13 Ribbon Backtest: NQ Futures, M5 and M15 | 2026 | ema-ribbon-5-8-13-nq/ | Verdict, données, résultats, part des frais |
| B27 | Trendline Trading Strategy: Does It Work? YM Backtest | 2026 | trendline-trading-strategy-ym-futures/ | Verdict, résultats, témoin |
| B28 | POC Trading Strategy on NQ: Volume Profile Backtest | 2026 | poc-trading-strategy-nq/ | Verdict, règle, résultats, déroulement, témoin |
| B29 | Donchian Channel Breakout Backtest on ES Futures | règles figées le 7 oct. 2026 | donchian-channel-breakout/ | Verdict, règles, résultats, témoins |
| B30 | What If You Do the Exact Opposite of a Losing Trading Strategy? 537 Backtests Reversed | 2 nov. 2026, mis à jour le 7 déc. | reverse-losing-trading-strategy/ | Début (réponse courte et section 01) |
| B31 | Does a Strategy Work on Other Markets? 682 Backtest Pairs | 22 oct. 2026 | cross-market-strategy-test/ | Début (réponse courte et section 01) |
| B32 | Backtesting Protocol: The 6 Gates Every Strategy Must Pass | 2026 | https://ripbacktest.com/protocol/ | Tableau des portes seulement |

### 1.3 Site KruegerAlgorithms (K)

Un seul auteur : Timon Krüger. C'est la source la plus proche de notre cas : des CFD d'indices (DAX, FTSE, CAC, Dow, Nasdaq, S&P 500, parfois JPN225, HK50, AUS200) en bougies 1 minute du fournisseur Dukascopy, prix bid. Recherche sur 2015-2022, période cachée 2023 à mi-2026, règles enregistrées avant. Deux témoins propres au site : un niveau « placebo » (faux niveau à la même distance) et un « marché aléatoire » (chaque bougie d'une minute est retournée autour de son ouverture une fois sur deux : la volatilité reste, le sens disparaît). Frais = spread plus glissement par marché (voir « Comment lire »). Fiabilité : moyenne-faible à moyenne. Limites : auteur unique ; études courtes ; l'auteur signale lui-même que cinq études anciennes (K12, K13, K20, K23, et la première partie de K32) viennent d'une ancienne chaîne de calcul trop favorable : leurs comparaisons sont « non prouvées ».

Adresse d'une étude = `https://kruegeralgorithms.com/en/research/` + la fin d'adresse du tableau. Toutes les études sont de 2026.

| N° | Titre | Date | Fin d'adresse | Lu |
|---|---|---|---|---|
| K1 | The TWAP on Trend Days: Pullback Entry, Fade and Touch Count Are a Coin Flip | 5 nov. | twap-on-trend-days-retracement-fade-touch-count-coin-flip | En entier |
| K2 | Liquidity Zones as a Magnet: Stop Levels Are Not Reached More Often Than a Level Without Stops | 16 nov. | liquidity-zones-as-magnet-stop-levels-not-reached-more-often | En entier |
| K3 | The More Often Tested, the Weaker? (niveaux en bougies 4 heures ; titre abrégé) | 16 nov. | support-resistance-touch-count-4h-does-not-change-break-rate | En entier |
| K4 | Channel Break Toward the Liquidity Side | 10 nov. | channel-break-toward-liquidity-side-no-edge | En entier |
| K5 | False Breakout of the Overnight Range and Double Tops as Filters | 11 oct. | overnight-range-false-breakout-double-top-filter-no-edge | En entier |
| K6 | Do Turning Points Cluster at the Overnight High and the Prior Close? Yes, but a Random Market Shows the Same | 28 sept. | overnight-range-prior-close-reversals | En entier |
| K7 | Gaps, Shocks, Levels: 2,435 Rules Without an Edge, and Round Numbers Break More Often Than Random Levels | 27 sept. | gaps-shocks-levels-round-numbers | En entier |
| K8 | Retest, Sweep, Order Block: Smart Money Patterns Hit Their Targets Like Chance | 27 sept. | smart-money-concepts-tested | En entier |
| K9 | 80% of Breakouts Fail, Just as in a Random Market: Al Brooks' Price Action Against Chance | 27 sept. | al-brooks-price-action-tested | En entier |
| K10 | EMA9 Crossing the VWAP: Real Direction Before Costs, No Edge After Costs | 20 oct., complété le 23 oct. | ema9-vwap-cross-index-cfds-costs-eat-the-edge | En entier |
| K11 | VWAP and Indicators Intraday: Outside Bitcoin, Nothing Is Left After Costs | 27 sept. | vwap-and-indicators-intraday | En entier |
| K12 | The Second Break Is Negative Everywhere | 6 juil., corrigé les 29 sept. et 5 oct. | second-break-is-negative-everywhere | En entier (ancienne chaîne) |
| K13 | Breakouts Need High Volatility, Fades Need Low — a Regime You Know Before the Open | 28 août, corrigé ensuite | volatility-regime-momentum-vs-fade | En entier (ancienne chaîne) |
| K14 | How Large Will the Range of the Next Two Hours Be? | 16 nov. | range-forecast-next-two-hours-time-of-day-holdout-confirmed | En entier |
| K15 | Trend or Range? A Regime Detector Does Not Predict the Next Hours | 16 nov. | trend-range-regime-detector-next-hours-not-predictable | En entier |
| K16 | Our own breakout rules, re-measured: none of 25 beats the random market | 30 sept. | breakout-setups-remeasured-random-market-real-ticks | En entier |
| K17 | The Random-Walk Yardstick: the Hit Rate You Would Have With No Edge at All | 9 sept. | random-walk-yardstick | En entier |
| K18 | RSI(2) and Other Pullback Rules on 15 Markets: Search Period Passed, 0 of 23 in the Holdout | 21 oct. | rsi2-pullbacks-15-markets-search-passed-holdout-0-of-23 | En entier (barres journalières) |
| K19 | A Calm Intraday Trend Gets Steeper: Going Along Loses, the Reversal Failed in the Holdout | 23 oct. | intraday-calm-trend-acceleration-reverses-fade-fails-holdout | En entier |
| K20 | Lock Out the Day After an Early Whipsaw? Late Breakouts Get Better Instead | 6 juil. | late-breakouts-after-early-whipsaw | En entier (ancienne chaîne) |
| K21 | Nasdaq Down at 8:00, Then Short the Retest? Not One of 1,392 Variants Is Significantly Positive | 28 sept. | nasdaq-morning-drop-retest-short | En entier |
| K22 | Chart Formations Intraday: the Price Target Is Reached Before the Stop in 46.5% of Trades, a Random Walk Manages 46.8% | 27 sept. | chart-formations-intraday-random-walk | En entier |
| K23 | Breakout Price Action: Does the Candle Shape Matter — or Only the Close? | 25 août | breakout-price-action-only-the-close-counts | Sections 1 à 6 (ancienne chaîne) |
| K24 | Does One Market Lead Another? Lead-Lag Is Real, but at Most 0.58 Times the Cost | 27 sept. | lead-lag-between-index-markets | En entier |
| K25 | Trade Management Creates No Edge: 3,780 Hougaard Variants End at Minus Costs on a Random Market | 27 sept. | hougaard-trade-management-tested | Sections 1 à 3 et début de la 4 |
| K26 | Time of Day and Calendar: No 15- or 30-Minute Index Window Is Net Positive | 27 sept. | time-of-day-and-calendar-effects-intraday | Sections 1 à 4 |
| K27 | Overnight Breakouts in Asia and Gold: All 18 Configurations Lose on Real Ticks | 30 sept. | night-session-breakouts-asia-gold-real-ticks | Sections 1 à 3 et début de la 4 |
| K28 | Fibonacci Zones as a Forecast — Do They Beat a Random Walk? | 6 juil. | fibonacci-zones-vs-random-walk | Sections 1 à 3 |
| K29 | Fibonacci Confluence: Where Retracement and Extension Meet, There Is No Edge | 30 oct. | fibonacci-confluence-retracement-meets-extension-no-edge | En entier (bougies d'une heure) |
| K30 | The Random Market as a Ruler: Our Own Backtest Chain Earned Up to 0.5 R per Trade on Candles Without Direction | 28 sept. | surrogate-market-backtest-ruler | Sections 1 à 3 (début) |
| K31 | Weak Week, Friday Long After a Sweep of the Weekly Low: No Edge, No Rebound | 23 oct. | weak-week-friday-low-sweep-long-no-edge | En entier |
| K32 | The Fisher Bias: A Useful Day Picture, a Useless Trade Filter | 7 juil. | fisher-bias-day-picture-not-trade-filter | En entier (comptages non touchés par l'ancienne chaîne) |
| K33 | None of the 16 Market Wizards Rules Earns Its Costs: 54 Hits at p < 0.05, 51 Expected | 27 sept. | market-wizards-intraday-rules-tested | En entier |

### 1.4 Articles scientifiques et d'institution (P)

| N° | Titre | Auteurs, année | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| P1 | Evaluating the Predictive Validity of ICT's AMD Model on CME E-Mini NASDAQ-100 Futures (arXiv 2610.35887) | V. Taylor, 2026 (texte daté de juillet 2026) | https://arxiv.org/abs/2610.35887 | En entier | Moyenne : prépublication, auteur seul ; 1 140 jours ; mesure grossière (clôture du jour) |
| P2 | Testing the Premises Behind Popular Technical-Analysis Scripts under Pre-Registration (arXiv 2612.02302) | H. Zhang, nov.-déc. 2026 | https://arxiv.org/abs/2612.02302 | En entier | Moyenne ; barres journalières, actions et ETF américains : hors de notre horizon |
| P3 | Do Round Numbers Hold Prices? Occupation Densities and Depth-Conditioned Hazards in the Limit Order Book (arXiv 2610.34787) | J. Jung, K. Lee, 27 oct. 2026 | https://arxiv.org/abs/2610.34787 | Résumé, introduction, données, résultats 6.2 et 6.3, conclusion, tableau 3 ; sections théoriques non lues | Moyenne ; 5 actions du Nasdaq, carnet d'ordres : utile seulement comme mécanisme |
| P4 | Evidence and Behaviour of Support and Resistance Levels in Financial Time Series (arXiv 2101.07410) | K. Chung, A. Bellotti, janv. 2021 | https://arxiv.org/abs/2101.07410 | Presque en entier | Moyenne ; données 1 minute de la seule année 2018 ; pas d'indice ; pas de frais |
| P5 | Push-response anomalies in high-frequency S&P 500 price series (arXiv 2511.06177) | D. Vlasiuk, M. Smirnov, 9 nov. 2025 | https://arxiv.org/abs/2511.06177 | En entier | Moyenne ; résultats qualitatifs, sans chiffre en pb ni frais |
| P6 | Stop-Loss Orders and Price Cascades in Currency Markets (Federal Reserve Bank of New York, Staff Report 150 ; publié dans Journal of International Money and Finance 24(2), 2005) | C. L. Osler, juin 2002 | https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf | Résumé, introduction, données, tests, section V, conclusions, tableaux III, V, VI ; annexe non lue | Élevée ; mais marché des changes de 1996 à 2000 |
| P7 | Currency Orders and Exchange-Rate Dynamics: Explaining the Success of Technical Analysis (Staff Report 125 ; publié dans Journal of Finance 58(5), 2003) | C. L. Osler, mars 2001 | https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf | Résumé et extraits seulement | Élevée, mais lecture très partielle |
| P8 | Looking for Psychological Barriers in nine European Stock Market Indices (Dutch Journal of Finance and Management 1:1, 39) | J. Lobão, C. Pereira, 2016 | https://www.djfm-journal.com/download/KY6S8CVM.pdf | Résumé, introduction, données et méthode, début des résultats, conclusion | Moyenne à élevée ; clôtures journalières |
| P9 | Psychological barriers in stock market indices: Evidence from four southern European countries (Cuadernos de Economía 40(114), 268-278) | J. Lobão, C. Pereira, 2017 | https://www.elsevier.es/en-revista-cuadernos-economia-329-articulo-psychological-barriers-in-stock-market-S0210026616300541 | Résumé, introduction, revue de la littérature, conclusion | Moyenne à élevée ; clôtures journalières ; Grèce, Italie, Portugal, Espagne |
| P10 | Stock market trading rule based on pattern recognition and technical analysis: Forecasting the DJIA index with intraday data (Expert Systems with Applications 42(14), 5963-5975 ; doi 10.1016/j.eswa.2015.03.017) | R. Cervelló-Royo, F. Guijarro, K. Michniuk, 2015 | https://riunet.upv.es/server/api/core/bitstreams/b49c5d1f-00ab-472c-b870-4c0b8cdcb81d/content | Version auteur : texte complet, sans les tableaux ni les figures | Élevée pour la revue ; mais aucun frais, pas de témoin aléatoire, données de 2000 à 2013 |
| P11 | A dynamic trading rule based on filtered flag pattern recognition for stock market price forecasting (Expert Systems with Applications, doi 10.1016/j.eswa.2017.03.028) | R. Arévalo, J. García, F. Guijarro, A. Peris, 2017 | https://riunet.upv.es/bitstreams/22139367-4e73-4c5d-a708-1930685dd8a5/download | Version auteur : résumé, section 4 (règle), section 5 (résultats, tableau 1, frais), conclusions | Élevée pour la revue ; frais = commission seule, sans spread |
| P12 | Retail Trader's Ruin: An Anatomy of Popular Signal Failure (arXiv 2607.20093) | A. Darmanin, juil. 2026 | https://arxiv.org/abs/2607.20093 | En entier | Moyenne ; barres journalières, hors de la famille (lu pour le contexte) |

### 1.5 Extraits courts (non lus en entier : à relire avant tout usage)

| N° | Source | URL | Ce qui a été vu |
|---|---|---|---|
| E1 | edgeful, « Trading pivot points: ultimate guide 2025 » (vendeur) | https://www.edgeful.com/blog/posts/trading-pivot-points-ultimate-guide-2025 | Seulement les phrases chiffrées : future Dow, 6 mois ; pivot central touché 23 jours sur 27 (85,2 %) quand l'ouverture est entre le pivot et le premier support |
| E2 | RIP Backtest, repli de tendance sur l'or en 5 minutes | https://ripbacktest.com/posts/gold-5-minute-trend-pullback-strategy/ | Verdict seul : achats −0,33 $ par once et par trade (2 423 trades, 2007-2026), ventes −0,21 $ (1 988 trades), après 0,30 $ de frais ; les achats perdent avant frais ; témoin entre le 48e et le 63e centile |
| E3 | RIP Backtest, repli de tendance sur le bitcoin en 15 minutes | https://ripbacktest.com/posts/intraday-trend-pullback-bitcoin/ | Verdict seul : 10 526 trades, +0,001 % brut par trade, −0,099 % net ; témoin aux 56,8e et 84,0e centiles |
| E4 | RIP Backtest, inside bar sur EURUSD en journalier | https://ripbacktest.com/posts/inside-bar-trading-strategy-eurusd/ | Verdict seul : 791 inside bars (13,4 % des jours), 399 trades à 1R, 49,4 % de gagnants, −0,014R avant frais |
| E5 | pinescriptforge, squeeze momentum sur ES | https://pinescriptforge.com/es/squeeze-momentum/backtest | Extrait de recherche : 36,3 % de gagnants sur 532 trades |
| E6 | Résumé publié de P10 | (page de l'éditeur, vue dans un extrait de recherche) | Le résumé dit que l'analyse est refaite sur le DAX et le FTSE avec des rendements plus élevés en Europe ; la version lue ne contient que le Dow |
| E7 | doesitrepeat, ICT Silver Bullet | https://doesitrepeat.com/blog/ict-silver-bullet-backtest | Page téléchargée mais non lue |
| E8 | Dépôts GitHub stellar-research/strategy-autopsy et RainbowHD/overnight-stock-probability-research | https://github.com/stellar-research/strategy-autopsy ; https://github.com/RainbowHD/overnight-stock-probability-research | Accès refusé (erreur 403) : non lus |
| E9 | Pages vues seulement dans les résultats de recherche | https://atlantive.ai/strategies/nr7-breakout ; https://blueville.capital/research/es-nq-session-statistics ; https://kruegeralgorithms.com/de/research/dax-reference-candle-study | Non lues, aucun chiffre repris |
| E10 | tradealgo, guide sur les points pivots | https://www.tradealgo.com/trading-guides/technical-analysis/pivot-points-how-floor-traders-calculate-daily-support-and-resistance-levels | Affirmations sans source vérifiable : non utilisées |
| E11 | Articles alphaXiv repérés mais non lus : 2512.15720 (« Hidden Order in Trades Predicts the Size of Price Moves ») et 2606.20145 (« Volatility Forecasts with Market Trends ») | https://arxiv.org/abs/2512.15720 ; https://arxiv.org/abs/2606.20145 | Titres seuls |

<!-- SUITE -->
