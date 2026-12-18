# Tendance très court terme : replis, compression, prises de liquidité, niveaux et nombres ronds — recherche documentaire

Projet ScalpIA. Fichier de sources pour l'étape 3 (réserve d'occasions de scalping) et l'étape 4 (modèle d'IA).
Recherche faite le 18 décembre 2026.

Famille étudiée : le suivi de tendance à très court terme sur indices. Cela couvre le repli dans la tendance (pullback) ; la cassure après une compression de volatilité (squeeze, NR7, inside bar, contraction de range) ; les faux départs et les prises de liquidité (stop hunt, liquidity sweep, failed breakout) ; les niveaux de la veille, de la nuit et de la séance précédente (plus haut, plus bas, clôture, pivots) ; les nombres ronds.

## Comment lire ce fichier

- Tous les chiffres viennent de sources lues pendant la recherche du 18 décembre 2026. Elle s'est faite en deux passes. Première passe : 16 requêtes, 101 documents lus, notes chiffrées prises pendant la lecture. Seconde passe : relecture complète de ces notes, contrôle des chiffres sur les copies enregistrées des pages, puis 17 nouvelles requêtes et 31 nouveaux documents. Pour chaque source, la colonne « Lu » dit ce qui a vraiment été lu. Rien n'a été complété de mémoire.
- Ce sont les chiffres des auteurs, pas ceux du projet. Ils portent sur des contrats à terme américains (ES = S&P 500, NQ = Nasdaq-100, YM = Dow Jones), sur des CFD d'autres courtiers, sur des devises ou sur des actions. Aucun n'est un résultat de test ScalpIA. Chaque hypothèse doit être mesurée sur les ticks du projet (REGLES §6).
- Aucune règle ne vient de souvenirs de l'histoire des marchés. Chaque règle renvoie à une source.
- Codes des sources : **T** = tests de praticiens sur des sites divers (T26 à T36 viennent d'un même site, TraderInput) ; **B** = pages du site RIP Backtest ; **K** = études du site KruegerAlgorithms ; **P** = articles scientifiques ou d'institution ; **E** = extraits courts, non lus en entier.
- Limite importante : 77 des 132 documents lus viennent de trois sites (B : 32 pages ; K : 34 études ; TraderInput : 11 pages). Ce sont les plus rigoureux trouvés (règles écrites avant le test, témoins au hasard, période cachée ou deux moitiés). Leurs conclusions vont dans le même sens que les autres sites et que les 18 articles. Mais ce ne sont pas 77 confirmations indépendantes : chaque site a une seule équipe et un seul jeu de données.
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
  - « Faux niveau », « placebo » ou « miroir » = un prix sans histoire, placé à la même distance qu'un vrai niveau, pour mesurer ce que la distance seule explique.
  - « Marché aléatoire » ou « marche aléatoire » = des prix fabriqués qui gardent la volatilité du vrai marché mais n'ont plus de sens de marche. Une règle honnête doit y perdre exactement ses frais.
- Recherche faite : 33 requêtes variées (16 puis 17 ; alphaXiv, Exa, Tavily), puis lecture directe des pages et des PDF. 132 documents lus au moins en partie : 81 en entier ou presque, 48 en partie (sections principales), 3 résumés seuls. Plus une vingtaine d'extraits courts.
- Frais : les tests sur futures comptent environ 0,79 point sur le Nasdaq et 0,62 point sur le S&P 500 par aller-retour (B21, T1). Le site K compte plus : DAX 2,5 points ; FTSE 1,5 ; Dow 4,0 ; Nasdaq 2,5 ; S&P 500 0,8 ; et 2,5 fois plus hors de la séance de jour (K7). Les spreads moyens annoncés par Fusion Markets sont plus bas (fiche projet 00_contexte : NAS100 0,80 ; US500 0,32 ; US30 1,74 ; GER40 1,29 ; UK100 1,20 point). Les coûts du site K valent donc 1,25 à 3 fois ces spreads annoncés (calcul fait ici : UK100 1,25 ; GER40 1,9 ; US30 2,3 ; US500 2,5 ; NAS100 3,1). Conséquence : un verdict « tué par les frais » chez K est à re-mesurer avec le spread réel. Un verdict « perd avant frais » ou « ne fait pas mieux que le témoin » reste valable.

## L'essentiel en dix points

1. **Aucune règle de la famille ne passe tous les contrôles d'une source sérieuse.** Le site B a testé 557 variantes dans 110 tests : 6 survivent, aucune dans cette famille (B2). Le site K a testé des milliers de règles de niveaux, de balayages, de replis et de figures sur des CFD d'indices : aucune ne garde un gain net confirmé sur sa période cachée (K7, K8, K9, K22, K33). Un article de revue a testé 7 846 règles techniques sur le S&P 500 en 5 minutes, dont 1 220 règles de support et résistance et 2 040 de cassure de canal : aucune n'est significative une fois corrigé le fait d'en avoir essayé beaucoup (P13). Un autre site a comparé 240 règles de « liquidité » à des entrées au hasard : aucune ne survit (T44).
2. **Les niveaux connus sont touchés très souvent, mais c'est surtout de la géométrie.** La séance de New York casse un extrême de la nuit environ 94 % des jours (T7, T8). Le niveau le plus proche part en premier 78 % du temps (T4), et 92 % du temps quand il est au moins quatre fois plus près que l'autre (T1). Ce qui décide si un niveau est touché, c'est sa distance : sur le S&P 500, un pivot à moins d'un quart d'ATR de l'ouverture est touché 80 % des jours, un pivot à plus d'un ATR 7 % (T28). Après le contact, c'est pile ou face : la journée clôture au-delà du niveau 50 à 52 % du temps (K32, T4).
3. **Un vrai niveau n'attire pas plus et n'arrête pas plus qu'un faux niveau placé à la même distance. Il est même traversé un peu plus souvent.** Zones de stops atteintes en premier 49,6 % du temps, pour 50 % attendus (K2). Sur 16 marchés, aucun niveau n'est touché plus souvent que son « miroir » de plus de 1,1 point de pourcentage (T27). Clôture au-delà du plus haut ou du plus bas de la veille : 50,4 %, contre 51,1 % pour un niveau inventé (T6). Au premier contact, le plus haut ou le plus bas de la veille est traversé 56,0 % du temps, contre 50,1 % pour un faux niveau (T41). Aux nombres ronds, le prix rebondit moins souvent qu'ailleurs : 1,5 à 5,1 points de pourcentage de moins sur ES et NQ (T25 ; même sens sur devises et or chez K7 ; rien de mesurable sur le Micro Nasdaq chez T37). Mais l'écart est plus petit que les frais : parier sur la traversée perd aussi (T41, K34).
4. **Les balayages portent une petite information, de la taille des frais.** Sur futures, chaque règle de balayage bat son témoin au hasard mais perd après frais (T1 ; B1 : environ 16 $ d'avance par trade pour 15,76 $ de frais). Sur CFD d'indices, ils font comme le hasard (K8, T3). Sur 23 718 balayages de 7 futures, le prix se retourne 49,9 % du temps, contre 50,0 % après le balayage d'un faux niveau (T41). Les cases positives qui reviennent dans plusieurs sources : la soirée et la nuit (B1, T2, T4) et l'achat après le balayage d'un plus bas (B1, T4).
5. **Les entrées sur repli ne choisissent pas de meilleurs moments que le hasard.** Gain brut nul ou négatif sur ES, NQ, DAX et CFD (B8, B9, B11, B12, B25, T15, T17, K1, K9). Sur le DAX, attendre le repli fait pire qu'entrer tout de suite (K1). En barres 1 minute, les frais font 96 % de la perte (B12). Le premier repli du mouvement d'ouverture repart depuis sa moitié dans 49,0 % des cas sur le S&P 500 : il en faudrait 50 % pour être à zéro avant frais (T29). Aucun niveau de Fibonacci ne ressort (T29, T37, K28).
6. **Une compression annonce un marché plus calme, pas une explosion.** Quatre mesures indépendantes : amplitude du lendemain d'un jour NR7 égale à 0,87 fois la normale (B6 ; T16 trouve 0,867) ; mouvement deux fois plus petit après un squeeze journalier (P2) ; range d'ouverture plus petit après un NR7 (T21). Le filtre « range serré » n'améliore pas les cassures (B7, K16, K33, T21). Un range étroit est cassé plus souvent seulement parce que ses bords sont plus près : à distance égale, c'est le range large qui casse le plus (T33). Le squeeze en 5 minutes sur le Nasdaq perd sur 18,8 ans (T39).
7. **La taille du mouvement se prévoit, pas son sens.** L'heure de la journée et l'activité récente prévoient l'amplitude des 2 heures suivantes avec 40 % d'erreur, contre 65 % pour l'ATR journalier. Résultat confirmé sur période cachée (K14). Le range de la journée se prévoit aussi : après la première heure, 51 % (S&P 500) et 56 % (Nasdaq) de sa variation sont expliqués, hors échantillon (T35). Après une première heure large, 31,5 % des jours du Nasdaq deviennent des jours de tendance, contre 8,5 % après une première heure étroite (T40).
8. **Un win rate élevé s'achète avec une cible proche, et ne dit rien du gain.** Le hasard seul donne `stop / (stop + cible)` de gagnants (K17). Des règles à 63-71 % de gagnants perdent, parce que leur cible vaut 0,18 à 0,31 fois le risque (B18). Ajouter une cible monte le win rate dans tous les cas et baisse le résultat dans 86 % des cas (B22).
9. **En scalping, le coût en R décide.** Avec un stop de moins de 5 points sur le Nasdaq, les frais valent 0,29 fois le risque (B12). Un stop de 0,1 ATR journalier donne −0,371R net par trade, un stop de 0,3 ATR −0,094R (K25). Avec des entrées au hasard sur le Micro Nasdaq, un stop de 5 points et une cible de 5 points demandent 59,5 % de gagnants pour être à zéro après frais ; un stop et une cible de 40 points, 51,2 % (T37).
10. **Ce qui reste à tester en priorité** (candidats, aucun n'est prouvé) : rejet du plus haut ou du plus bas de la veille à l'ouverture (B3) ; cassure du canal de Keltner (B13) ; retour dans la zone de valeur (B17, contredit par T32) ; premier croisement EMA9-VWAP du jour (K10) ; balayages de nuit côté achat (B1, T2, T4) ; suivre, et non contrer, le premier contact d'un niveau récent ou d'un nombre rond (T41, T25, T26) ; retest du milieu d'un petit mouvement sur le S&P 500 (T30) ; bougie d'échec à 1 minute comme filtre (P16) ; persistance après un mouvement de 0,3 ATR (K25). Pour l'IA, la famille donne surtout des variables de contexte (distance aux niveaux, côté le plus proche, âge du niveau, taille attendue, coût en R) et une liste de pièges de backtest.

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
| T25 | Do levels at round numbers hold? | OHLCV (auteur non relevé), 20 oct. 2026 | https://ohlcv.io/posts/round-numbers/ | En entier | Moyenne-faible à moyenne : six futures, barres 1 seconde, 2010-2026, grilles placebo, correction pour tests multiples ; aucune règle testée avec frais |
| T26 | Round Number Support & Resistance Backtest (16 Markets) | TraderInput (auteur non relevé), données jusqu'au 4 déc. 2026 | https://traderinput.com/research/round-numbers/ | En grande partie | Moyenne-faible à moyenne (voir la note sous le tableau) |
| T27 | Support and resistance tested: overnight high, low, VPOC (« Levels are not magnets ») | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/levels/ | En entier | Idem |
| T28 | Pivot point statistics: how often R1–R3 and S1–S3 trade | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/pivots/ | En grande partie | Idem |
| T29 | First pullback: odds at the 38, 50 and 62% retracements | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/opening-pullback/ | En entier | Idem |
| T30 | Do moves follow through? The 10-handle rule, tested | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/rotations/ | En entier | Idem |
| T31 | Midpoint retest trade, tested on 11 futures markets | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/mid-trade/ | Résumé de la page seulement | Idem, lecture partielle |
| T32 | Market Profile 80% Rule Backtest Stats (16 Futures) | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/80-percent-rule/ | Partie principale | Idem |
| T33 | First hour of trading: statistics in 16 futures markets | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/first-hour/ | Résumé de la page seulement | Idem, lecture partielle |
| T34 | Trend and neutral days: how often each day type happens | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/day-types/ | En entier | Idem |
| T35 | Daily range statistics: what predicts the day's range | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/range/ | En entier | Idem |
| T36 | Futures trading edges: what holds in about 10,000 tests | TraderInput, consulté le 18 déc. 2026 | https://traderinput.com/research/edges/ | En grande partie | Idem |
| T37 | Quatre pages du « lab » : (a) Are round numbers support and resistance on the Nasdaq? ; (b) Asian, London and previous day highs and lows: does the Nasdaq hunt them? ; (c) Do Fibonacci retracements work on the Nasdaq? ; (d) What risk/reward ratio should you use? 40,000 random entries on the Nasdaq | FondeoReal (auteur non relevé), oct. 2026 | https://fondeoreal.com/en/lab/round-numbers-support-resistance-nasdaq ; https://fondeoreal.com/en/lab/nasdaq-asian-london-previous-day-high-low ; https://fondeoreal.com/en/lab/do-fibonacci-retracements-work-nasdaq ; https://fondeoreal.com/en/lab/risk-reward-ratio-win-rate-nasdaq | Les quatre en entier | Moyenne-faible : site sur les sociétés de trading financé ; Micro Nasdaq, 1 813 séances 2019-2026 ; témoins et marges d'erreur donnés ; pages courtes |
| T38 | Round numbers: reading whether a level is being defended (ES) (note de recherche 2026-02) | Sigmantra, nov. 2026 | https://sigmantra.com/research/round-numbers/ | En entier | Faible pour nous : vendeur d'indicateur ; carnet d'ordres (niveau 2), que nous n'avons pas ; pas de frais simulés |
| T39 | The squeeze on NQ | Thinridge, testé le 16 nov. 2026 | https://thinridge.io/s/squeeze-nq | En entier | Moyenne-faible : barres 1 minute sur 18,8 ans, frais comptés, témoin « pile ou face » |
| T40 | Spotting a Trend Day on NQ From the First Hour: 2,156 Days Tested | M. Kant (Trading Decisions Lab), mis à jour le 31 oct. 2026 | https://www.tradingdecisionslab.com/research/trend-day-first-hour-nq | En entier (page courte) | Moyenne-faible : fréquences seules, pas de règle testée ; vendeur d'indicateur |
| T41 | Liquidity Sweeps — Does Price Reverse After One? | Telonics Research (auteur non relevé), sept. 2026 | https://telonicstrading.com/research-liquidity-sweeps.html | En entier | Moyenne-faible à moyenne pour les mesures (faux niveau apparié, vérification 2025-2026, prédictions écrites avant) ; faible pour la stratégie privée « T-812 » que le site vend |
| T42 | (a) Asian Range Breakout: Follow or Fade? Backtest Results With Costs ; (b) Does the Asian Range Break Fade or Follow? 23,520 Days Measured | Vasil K. (FxBacktest), 29 nov. 2026 et sept. 2026 | https://fxbacktest.app/asian-range-breakout/ ; https://fxbacktest.app/research/asian-range-break/ | (a) en entier ; (b) en grande partie | Moyenne-faible : (a) devises et or seulement, spread payé, témoin au hasard ; (b) 4 indices, sans frais, prix bid seul |
| T43 | Does London Sweep the Asian Range and Reverse? 9,037 Days Measured | CRTLAB, 2 nov. 2026 | https://crtlab.pro/answers/does-london-sweep-the-asian-range-and-reverse | En entier | Moyenne-faible : vendeur ; sans frais ; marges d'erreur données ; DAX depuis 2025 seulement |
| T44 | ICT Asia Range Sweep Backtested: Hourly Crypto Version | Tickfloor, mis à jour le 5 nov. 2026 | https://tickfloor.com/research/claims/ict-asia-session-liquidity-sweep | En grande partie | Moyenne-faible : la page teste des cryptomonnaies ; les chiffres sur les CFD d'indices viennent du rappel d'une étude antérieure du site, non lue ; le site a corrigé un bug le 6 oct. 2026 |

Note sur TraderInput (T26 à T36). Un seul site de formation, auteur non relevé. Données : barres 1 minute du contrat le plus proche sur 16 marchés à terme (dont ES, NQ, YM et RTY = Russell 2000), toutes les séances régulières disponibles. Témoins : un prix « miroir » à la même distance de l'ouverture, une marche aléatoire au rythme de volatilité de chaque séance, deux moitiés d'historique, correction de Benjamini-Hochberg. Frais comptés quand une règle est testée : 2 ticks (4 sur le NQ). Le site ne publie que des statistiques, pas ses prix. « ATR » y désigne l'amplitude moyenne d'une journée. Fiabilité : moyenne-faible à moyenne.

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
| K34 | Seven Published Anomalies Replicated: Gross at 40–80% of the Paper Size, None Survives Costs | 27 sept. | published-anomalies-net-of-costs | En entier |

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
| P13 | Does intraday technical analysis in the U.S. equity market have value? (Journal of Empirical Finance 15(2), 199-210) | B. R. Marshall, R. H. Cahan, J. M. Cahan, 2008 | https://repec.udesa.edu.ar/pub/Finanzas/Journals/Journal%20of%20Empirical%20Finance/Vol15_2008/Issue%202/Does-intraday-technical-analysis-in-the-U.S.-equity-market-have-value_Marshall_2008.pdf | Presque en entier | Élevée : revue à comité de lecture, correction pour le grand nombre de règles essayées ; mais données de 2002-2003 et aucun frais |
| P14 | Support for Resistance: Technical Analysis and Intraday Exchange Rates (FRBNY Economic Policy Review 6(2), 53-68) | C. L. Osler, 2000 | https://www.newyorkfed.org/research/epr/00v06n2/0007osle.pdf | Données, méthode, résultats, conclusion | Élevée ; mais devises de 1996 à 1998 et aucun test de rentabilité |
| P15 | Profitability of Technical Stock Trading: Has it Moved from Daily to Intraday Data? (WIFO Working Papers n° 323) | S. Schulmeister, juil. 2008 | https://www.wifo.ac.at/wp-content/uploads/upload-9748/WP_2007_323_.pdf | Résumé, méthode des coûts, section 4.2, sous-périodes, conclusion | Moyenne à élevée : document de travail d'un institut ; barres 30 minutes ; coût supposé très bas ; un chiffre se contredit dans le texte (voir 2.7) |
| P16 | Loss of directional continuity in intraday markets: Evidence from NASDAQ-100 futures (Investment Management and Financial Innovations 23(4), doi 10.21511/imfi.23(4).2026.25) | A. Castillo Perdomo, E. A. F. Castaneda Huaman, C. Gama, L. García, G. Casa, 19 nov. 2026 | https://doi.org/10.21511/imfi.23(4).2026.25 | Presque en entier (texte obtenu par l'outil de lecture Exa ; le téléchargement direct a échoué) | Moyenne : revue à comité de lecture, seuils fixés sur une première partie puis appliqués à la seconde ; mais 3 mois de données, un seul contrat, aucun test de rentabilité |
| P17 | Stop Orders in Select Futures Markets (CFTC, Office of the Chief Economist, Staff Paper 2017-009) | N. Fett, L. McPhail, août 2017 | https://www.cftc.gov/sites/default/files/Stoploss_final_ada.pdf | Résumé, données, sections 4.1 et 4.8, conclusion | Élevée pour les faits (registre complet des ordres du CME, 2014-2016) ; ne teste aucune règle |
| P18 | Harvesting the Value Area: Auction Geometry as a Durable Intraday Edge in Nasdaq-100 Futures (prépublication SSRN, doi 10.2139/ssrn.7546200) | M. Alqaydi, 2026 | https://doi.org/10.2139/ssrn.7546200 | En grande partie (texte obtenu par l'outil de lecture Exa) | Faible : prépublication d'un auteur seul, rédaction assistée par IA déclarée, frais peu détaillés, résultats très au-dessus de toutes les autres sources et contredits par B17 et T32 |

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
| E12 | Tsao, Lee et Shyu (2017), Journal of Behavioral Finance 18(4), 427-447 | https://www.tandfonline.com/doi/full/10.1080/15427560.2017.1344675 | Résumé seul : au franchissement des niveaux « 00 » du S&P 500, la tendance continue après le franchissement ; la volatilité est plus haute pendant et plus basse après |
| E13 | Osler (2003), Journal of Finance 58(5) : version publiée de P7 | (résumé vu dans un extrait de recherche) | Résumé seul : les ordres de prise de gain se groupent aux nombres ronds, les ordres stop juste au-delà |
| E14 | Krüger, étude sur la 2e bougie d'ouverture et les jours de tendance | https://kruegeralgorithms.com/en/research/second-candle-trend-day | Seulement la note de l'auteur du 21 oct. 2026 : l'ancienne chaîne de calcul donnait du positif même sur un marché aléatoire ; verdict retiré |
| E15 | L. Polledro (2018), mémoire, Central European University, sur les jours de tendance du S&P 500 | https://www.etd.ceu.edu/2018/polledro_luca.pdf | Extrait de recherche seul (le PDF n'a pas pu être récupéré) : ES de sept. 2016 à sept. 2017, 41 jours de tendance ; 61 % sont précédés d'un jour étroit, mais 25 jours étroits sur 148 seulement (17 %) sont suivis d'un jour de tendance ; conclusion « no edge » |
| E16 | Perfiltrade, types d'ouverture de l'ES (2022-2026) | https://www.perfiltrade.com/en/tradingview-indicators/open-type | Page et fichier vus en extrait ; aucun chiffre repris |
| E17 | Fetna, prépublication SSRN 7428398 sur la cassure du range d'ouverture (225 cases, aucune positive) | https://doi.org/10.2139/ssrn.7428398 | Extrait seul ; sujet de la famille « ouvertures » (fichier frère) |
| E18 | Gava, McNeal et Turc (2021), doi 10.3905/joi.2021.1.209 | https://doi.org/10.3905/joi.2021.1.209 | Résumé seul ; aucun chiffre repris |
| E19 | Documentation sur le bid et l'ask dans MetaTrader : FXVPS, Darwinex Zero, NordFX, DailyForex, et un message LinkedIn de barmenteros | https://fxvps.biz/blog/bid-ask-stop-loss-hit-chart-never-touched ; https://www.darwinexzero.com/docs/what-is-the-bid/ask-spread ; https://nordfx.com/en-IN/how-trading-works/stop-loss-not-touched-but-trade-closed ; https://www.dailyforex.com/forex-articles/stop-loss-triggered-before-price-reached/252236 | Extraits concordants : les graphiques sont tracés au bid ; le stop d'un achat se déclenche sur le bid, le stop d'une vente sur l'ask ; un Buy Limit ou un Buy Stop s'exécute sur l'ask, un Sell Limit ou un Sell Stop sur le bid ; exemple donné d'un spread de CFD passant de 37,30 à 63,18 à la réouverture |
| E20 | Autres pages vues seulement dans les résultats de recherche | https://www.loomiai.io/learn/bollinger-band-squeeze-strategy-backtest ; https://ungeracademy.com/blog/dax-trading-strategies-breakout-bias ; https://www.kagels-trading.de/dax-open-range-strategie ; https://research-api.cbs.dk/ws/portalfiles/portal/58453504/georg_boudonx.pdf ; https://saeb.feaa.uaic.ro/index.php/saeb/article/download/1162/193/225 ; https://doi.org/10.2139/ssrn.7293038 | Non lues, aucun chiffre repris |
| E21 | Articles alphaXiv repérés mais non lus dans cette passe : 2402.07536, 2611.12141, 2601.08974, 2504.02249, 2609.35063 | https://arxiv.org/abs/2402.07536 ; https://arxiv.org/abs/2611.12141 ; https://arxiv.org/abs/2601.08974 ; https://arxiv.org/abs/2504.02249 ; https://arxiv.org/abs/2609.35063 | Titres seuls |
| E22 | TraderInput, statistiques de comblement des gaps | https://traderinput.com/research/gaps/ | Page téléchargée mais non lue (sujet du fichier frère sur les ouvertures) |
| E23 | Deux articles déjà lus et cités dans les fichiers frères, non relus ici : arXiv 2605.04004 (14 familles de signaux sur le Micro Nasdaq) et arXiv 2501.16772 | voir `zone_de_bruit_momentum_intraday.md` | Renvoi seulement |

---

## 2) Ce qu'on y apprend

Rappel : ce sont les chiffres des auteurs, mesurés surtout sur des futures américains. Quand deux fréquences sont comparées, « points » veut dire points de pourcentage. « ATR » désigne l'amplitude moyenne d'une journée, sauf mention contraire.

### 2.1 Niveaux de la veille, de la nuit et de la séance précédente

**a) Ils sont touchés très souvent.**

- La séance de New York casse un extrême de la nuit 94,2 % des jours sur le Nasdaq (T7 : 2 827 jours, 2015-2025) ; 94,7 % sur le Nasdaq et 93,8 % sur le S&P 500 (T8 : 2020 à mi-2026). Détail de T8 : le haut 63,2 % et 61,5 %, le bas 56,3 % et 53,4 %, les deux 24,8 % et 21,0 %. Même ordre de grandeur ailleurs : haut 63 %, bas 56 %, les deux 24 % (T37) ; haut 60,1 %, bas 54,8 % sur le S&P 500 en 2026 (T10).
- La première cassure arrive tôt : médiane 11 minutes après 09:30 ; 33,5 % dans les 5 premières minutes ; 68,7 % en 30 minutes ; 81,1 % en 60 minutes (T7).
- Le plus haut ou le plus bas de la veille est pris 84,9 % des jours quand la journée va de 18:00 à 17:00 à New York ; les deux 11,2 % (T4 ; Nasdaq 87 %, DAX 85 %). Pendant la seule séance de jour : plus haut 56 %, plus bas 44 %, les deux 9 % sur le Micro Nasdaq (T37) ; 53,5 % et 49,1 % sur le S&P 500 en 2026 (T10).
- 85,8 % des séances du Nasdaq balaient au moins un niveau entre 09:30 et 11:30, presque toujours le haut ou le bas de la nuit (1 652 balayages sur 1 757 ; B4).
- DAX : 86 % des jours ouvrent dans le range de la veille ; un côté est pris 85 % des jours, les deux 12 % (T5, 420 jours seulement). 32 % des jours ont déjà pris un côté avant 02:00 à New York et 73 % avant 07:00, c'est-à-dire pendant la matinée de Francfort ; les indices américains attendent leur ouverture (T4).
- Les deux côtés du range asiatique (00:00-06:59 UTC) sont cassés le même jour 68,1 % des jours sur US30, 62,8 % sur US100 et US500, 47,3 % sur GER40 (T42).

**b) Le côté qui part en premier dépend de la distance.**

- Le côté le plus proche de l'ouverture part en premier 78,4 % du temps (T4 ; 79 % sur le DAX, T5). Ouverture dans la moitié haute du range de la veille : plus haut pris 70 %, plus bas 27 % ; moitié basse : 67 % et 28 % (T4).
- Ouverture au-dessus du milieu du range de nuit : le haut casse en premier 76,2 % du temps (n = 1 605) ; en dessous : le bas, 75,6 % (n = 1 211) (T7).
- Quand le niveau proche est au moins quatre fois plus près que le niveau éloigné, il est pris en premier 92,0 % (S&P 500) et 91,7 % (Nasdaq) du temps ; entre deux et quatre fois plus près : 79 % ; puis 66 % et 65 % ; puis 55 % quand les deux distances sont presque égales (T1). Cinq signaux ont été essayés pour faire mieux que la distance, dont « le sens de la dernière cassure de structure » : aucun n'ajoute 2 points (T1).
- Probabilité d'être touché dans la séance selon la distance à l'ouverture, sur le S&P 500. Pivot central : 80 % à moins de 0,25 ATR, 47 % entre 0,25 et 0,5 ATR, 24 % entre 0,5 et 1 ATR, 7 % au-delà (T28). Nombre rond le plus proche : 74 %, 39 %, 15 %, 1 % (T26).
- Un niveau pas encore touché après 4 heures de séance l'est rarement ensuite : 11 % pour la première résistance pivot du S&P 500, contre 45 % sur la séance entière (T28).
- Un « biais » connu avant l'ouverture (position de l'ouverture par rapport aux zones pivots des jours précédents) fait varier la fréquence de contact du plus haut de la veille de 13 % à 69 %. Mais les jours de fort biais, le niveau est atteint en médiane 13 minutes après l'ouverture : « l'information est consommée par l'approche » (K32).

**c) Un vrai niveau n'est pas touché plus souvent qu'un faux niveau à la même distance.**

- 16 marchés, chaque niveau contre un prix « miroir » à la même distance de l'ouverture, de l'autre côté : haut de nuit 52,8 % contre 52,7 % ; bas de nuit 53,0 contre 52,9 ; plus haut de la veille 40,8 contre 41,2 ; plus bas 40,1 contre 40,1 ; milieu de la veille 49,4 contre 48,4 ; clôture officielle de la veille 54,4 contre 54,0. L'écart le plus grand est de 1,1 point. 27 cases marché-niveau sur 192 sortent du hasard après correction (T27).
- Indices actions seuls (T27) : plus bas de la veille +3,3 points (S&P 500 +2,7 ; Nasdaq +3,1 ; Dow +3,1 ; Russell 2000 +5,3) ; milieu de la veille +2,4 ; clôture de la veille +2,0 ; bas de la zone de valeur +2,5 ; plus haut de la veille −1,6. Plus haut et plus bas pris ensemble : +0,9. L'auteur prévient qu'une partie de ces écarts vient de la différence entre mouvements de hausse et de baisse, pas des niveaux.
- CFD d'indices : la zone de stops est touchée avant son placebo 49,6 % du temps ; pour les niveaux de la veille 51,7 % (t = 2,3) ; pour les hauts ou bas « égaux » 49,2 % (K2). Sur 30 tests, le taux de contact réel moins celui du placebo va de −4,5 à +5,4 points, presque toujours sans signification (K7).
- Micro Nasdaq, par tranche de distance croissante : 92 % contre 92 % ; 76 contre 76 ; 56 contre 59 ; 34 contre 32 ; 15 contre 12 (T37).
- Haut de la première heure : cassé 63,4 % du temps, contre 62,6 % pour un prix aussi loin de l'autre côté (T33).
- Plus haut et plus bas de la semaine précédente : pris moins souvent que la distance ne le prédit (−5,4 points sur le S&P 500, −3,9 sur le Nasdaq) ; niveaux d'Asie un peu plus (+1,2 et +2,7) (T1).

**d) Après le contact : pile ou face, avec une légère avance à la traversée.**

- La journée clôture au-delà du niveau 50,4 % du temps, contre 51,1 % pour un niveau inventé (T6). Par indice : NAS100 53,2 contre 52,1 ; SPX500 52,2 contre 52,5 ; US30 50,1 contre 50,6 ; GER40 51,0 contre 52,3 ; UK100 45,6 contre 47,4. Autres mesures : 47,8 à 49,1 % selon le niveau, pareil pour le miroir (T27) ; 50 à 52 % (K32).
- Après la prise d'un côté du range de la veille, l'autre côté n'est pris que 13 % des jours. Clôture au-delà du côté pris 50 %, retour dans le range 43 %, traversée complète 7 %. Le prix va au moins un quart du range de la veille plus loin 64 % des jours (T4).
- Les retournements se groupent près du haut de nuit et de la clôture de la veille, mais tout autant sur un marché aléatoire. Par visite, il y a même un peu moins de retournements au vrai niveau : 36,8 % contre 38,5 % au placebo (t = −3,5 ; période cachée 37,2 contre 39,3) (K6).
- Premier contact, 7 futures, 52 902 cas (T41). Mesure : le prix traverse-t-il le niveau d'un ATR avant de rebondir d'un ATR ? Ici l'ATR est l'amplitude moyenne d'une bougie de 5 minutes. Plus haut et plus bas de la veille : 56,0 % contre 50,1 % pour un faux niveau. Asie : 53,3 contre 49,0. Londres : 55,4 contre 51,7. Semaine précédente : 61,9 contre 50,3. Sur la période de vérification 2025-2026 : plus bas de la veille +5,8 points, plus haut +4,4. Les prix d'ouverture de 09:30 ne montrent rien.
- L'effet dépend de l'âge du niveau : +6,4 points pour un niveau formé le jour même, +5,1 à un jour, +4,8 entre 2 et 4 jours, +2,6 entre 5 et 9 jours, −0,2 au-delà de 20 jours (T41).
- Il vient des ordres stop. Le volume de la première seconde vaut 8,4 fois celui des 30 secondes d'avant (5,5 fois à un faux niveau), 70,5 % dans le sens de la cassure, et tout est fini en 5 secondes (T41). Même image dans le carnet du S&P 500 : l'extrême du jour est traversé de 4 ticks en 60 secondes 61,5 % du temps contre 47,4 % ; le prix revient dans les 5 minutes 50,0 % du temps contre 68,4 % ; après 5 minutes il n'y a plus de différence (K2, 40 jours seulement).
- Ce n'est pas un trade pour autant. Parier sur la traversée avec un stop et une cible égaux perd après frais : −0,36R sur la période de construction, −0,22R ensuite (T41). Suivre le prix à travers le plus haut ou le plus bas de la veille sur les indices américains : −1,54 pb net à 15 minutes (t = −3,34) (K7). Une clôture au-delà du niveau ne se prolonge pas plus qu'à un faux niveau (T41).
- Sur le Dow, la première barre de 15 minutes atteint le plus bas de la veille 26,5 % des jours et le plus haut 33,8 %. Quand le plus bas de la veille casse plus tard dans la séance, le prix atteint le plus bas précédent 53,8 % des jours et ne remonte au plus haut de la veille que 8,0 % (B3).
- Quand le S&P 500 balaie un niveau avant le Nasdaq, le Nasdaq prend le sien dans les 2 heures bien plus souvent (+28 à +47 points). Mais trader l'indice en retard perd dans 10 cases sur 10 (T1).

**e) Ce que disent les articles scientifiques.**

- Devises, 1996-1998 : aux supports et résistances publiés chaque matin par six sociétés, le cours rebondit 60,8 % du temps à 15 minutes, contre 56,2 % à des niveaux arbitraires. L'effet dure au moins 5 jours. 96 % de ces niveaux finissent par 0 ou 5. Aucun test de rentabilité (P14).
- Données 1 minute de 2018 (EURUSD, une action, le pétrole Brent) : la probabilité de rebond dépasse 0,5 et monte avec le nombre de rebonds déjà vus ; elle retombe à 0,5 quand le niveau vieillit (P4). Mais la bande mesurée est très étroite et il n'y a pas de frais.
- Sur CFD d'indices, le nombre de contacts ne change rien : en bougies de 4 heures, 44,4 % de cassures au 2e contact, 43,4 % au 3e, 42,9 % aux 4e et 5e (K3) ; au TWAP, 52 %, 49 % et 50 % (K1).

### 2.2 Balayages, faux départs, prises de liquidité

**a) Le retour après une cassure est la règle, pas un signal.**

- Après une clôture 5 minutes au-delà du plus haut de la nuit, le S&P 500 revient dedans dans l'heure 63 % du temps (n = 2 116), le Nasdaq 65 %. Pour le range de la première heure : 67 % et 65 % (T1). Les trades construits dessus perdent après frais.
- 97 % des contacts cassent le niveau, et 96 % de ces cassures reviennent (T41).
- « 80 % des cassures de range échouent » : 80,3 % sur les indices européens, 79,1 % sur les américains ; un marché aléatoire donne 80,3 à 80,4 % (K9). C'est le chiffre du hasard.
- Sur le Nasdaq à 1 minute, la cassure du plus haut ou du plus bas des 20 minutes précédentes est suivie d'un nouvel extrême dans les 5 minutes environ 73 % du temps (P16).

**b) Le retournement après un balayage ne dépasse pas le hasard.**

- 23 718 balayages (veille, Asie, Londres, semaine précédente) sur 7 futures : retournement d'un ATR avant un ATR dans l'autre sens 49,9 % du temps, contre 50,0 % après le balayage d'un faux niveau. Aucun des 97 couples marché-niveau ne ressort (T41).
- 20 335 balayages sur 22 instruments, avec reprise confirmée : 48,67 % contre 49,42 % pour le témoin (z = −1,60). Indices : US30 49,2 contre 49,0 ; US100 48,8 contre 48,8 ; US500 46,1 contre 49,1 ; GER40 46,3 contre 49,6 (T3, sans frais).
- CFD d'indices : taux de réussite au niveau du hasard ; indices américains −2,76 pb net (n = 682) (K8).
- Les règles construites battent quand même leur témoin « minute au hasard » : −0,102R contre −0,197R (T1, z = 2,65) ; 16 $ d'avance par trade pour 15,76 $ de frais (B1). L'instant qui suit un balayage est donc un peu meilleur qu'un instant quelconque, mais de la taille des frais.

**c) Les confirmations évitent un mauvais trade ; elles ne créent pas d'avantage.**

- Sans confirmation (vendre dès le contact) : 40,87 % de gagnants sur 18 088 trades à 1 pour 1, nettement sous le hasard (T3) ; 45,4 % et −0,23R (T41) ; 14,3 % de gagnants contre 27,7 % avec confirmation (T2).
- Avec cassure de structure ou « fair value gap » : −0,14R. Une seule combinaison gagne sur 263 avec les vrais niveaux, et jusqu'à 28 avec de faux niveaux (T41). La cassure de structure à 1 minute suit 99,6 % des balayages : elle ne trie rien (T41). « Changement de caractère » sur le Nasdaq : l'entrée au marché est au 46,2e centile du témoin (B4). Exiger un retournement de structure : 70 % de trades en moins et −0,254R (T1).
- Balayage puis retournement de structure sur le Nasdaq : +0,06R contre −0,002R pour un sens tiré au hasard, soit 1,4 écart-type ; 5 années gagnantes sur 10 ; les 8 meilleures variantes d'avant 2023 perdent ensuite (T12).
- Attendre que le prix reprenne le niveau : environ 2 points de mieux qu'à un faux niveau, soit +0,02 à +0,05R avant frais (T41). +0,07R par trade de 2023 à 2026, 30 % de moins en exécutant à l'ouverture de la minute suivante, et perdant de 2014 à 2020 (T11). Indices européens dans les 90 premières minutes, sortie à 120 minutes : +4,18 pb net (t = 2,28) en recherche, +0,75 pb (t = 0,34) en période cachée (K8).
- Entrer sur le retour au niveau balayé : −0,83R et 24 % de gagnants (T41).
- Plus un balayage est « absorbé » (gros volume sans mouvement de prix), moins il se retourne : 2,4 à 2,9 points de moins (T41).

**d) Où cela penche un peu.**

- La nuit et la soirée. +38,52 $ par trade et PF 1,27 de 16:01 à 03:00, contre PF 0,99 en séance de New York et 0,86 pendant Londres (B1). +0,138R de 17:00 à 02:00 contre −0,125R de 10:00 à 17:00 sur les indices américains (T2). +0,09R ± 0,09 en soirée asiatique (T4).
- L'achat après le balayage d'un plus bas. Plus bas de la veille : PF 1,21, contre 0,89 pour la vente au plus haut de la veille (B1). +0,05R contre 0,00R (T4). T2 trouve l'inverse sur les indices américains (ventes +0,038R, achats −0,023R).
- Ces trades gagnent rarement : 21,7 % de gagnants (B1), 25 % sur le Nasdaq en 5 minutes (T2), 8,1 % avec la cible à l'autre bout du range (T4). 412 trades sur 14 229 font plus de 5R ; sans eux, la moyenne passe de −0,061R à −0,293R (T2).

**e) Range asiatique et séance de Londres.**

- 13 marchés, 9 037 jours : après que Londres a pris un côté du range asiatique, l'autre côté vient en premier 41,1 % du temps, une extension de même taille 44,7 %. Vendre le balayage : −0,01R ± 0,02 avant frais (T43). Par indice : Nasdaq 45,2 contre 48,5 ; S&P 500 44,6 contre 46,5 ; Dow 44,3 contre 48,1 ; DAX 52,4 contre 35,9, mais sur 103 balayages seulement.
- 22 instruments, « course » entre deux cibles à égale distance : retournement 51,6 % (US30), 50,5 % (US500), 50,4 % (US100) ; GER40 46,3 % de retournements et 53,7 % de continuations (z = −2,26, insuffisant une fois corrigé pour 22 tests) (T42). Les deux sources se contredisent donc sur le DAX.
- Devises et or, spread payé : suivre la cassure du range asiatique jusqu'à 16:00 à Londres donne +0,029R (t = 3,9) ; la contrer −0,193R. Le coût vaut 0,201R pour le trade contre la cassure, dont le stop est serré, et 0,037R pour le trade avec la cassure (T42). Pas d'indice dans ce test.
- Modèle « accumulation, manipulation, distribution » sur le Nasdaq : 6 trades valides en 4 ans. Après le balayage du haut d'Asie, la journée finit au-dessus du milieu du range 60,1 % du temps : c'est l'inverse de la thèse. Le signal reflète seulement la tendance journalière (P1).

**f) Grandes revues de règles.**

- 240 règles de liquidité, 1 057 couples règle-marché, 1 376 544 trades comparés à des entrées au hasard à la même heure : aucun ne survit. Sur les CFD d'indices, 141 règles sur 230 perdent avant frais (T44, rappel d'une étude antérieure du site).
- 3 308 règles « smart money » sur CFD (order block, fair value gap, Silver Bullet, Judas swing…) : brut au niveau du marché aléatoire, net −2,15 à −2,69 pb. La cible 1R est atteinte 48 à 52 % du temps, la cible 2R 27 à 33 % (K8).
- Turtle Soup (contrer un nouveau plus bas de 20 jours) : −0,38 $ par trade et 12,4 % de gagnants sur le S&P 500 (B5) ; PF 0,96 en bougies d'une heure (T13) ; −1,91 pb net (K33). Silver Bullet : le coût, 0,075 à 0,115R, vaut ce que le setup gagne avant frais (B19). Deuxième cassure du jour : négative dans les 8 cases (K12, ancienne chaîne de calcul). Balayage du plus bas de la semaine le vendredi : +1,67 pb net, t = 0,09 (K31).
- Annonces de vendeurs, non vérifiables : 55 % de gagnants et PF 1,41 « hypothétiques » (T14) ; stratégie privée à 60,0 % puis 61,8 % de gagnants, PF 1,276 puis 1,589 (T41).

**g) La bougie d'échec à 1 minute (P16).**

- Définition (« loss of directional continuity ») : la bougie d'une minute dépasse le plus haut des 20 bougies précédentes ; elle clôture revenue dans le range des 5 bougies précédentes ; son corps vaut au plus 30,43 % de son amplitude ; sa mèche du côté de la cassure vaut au moins 43,64 % de son amplitude. Miroir pour le bas. Les deux seuils sont le 30e et le 70e centile de la première partie des données.
- Fréquence : 3 108 événements sur 86 731 bougies du Nasdaq (14 septembre au 11 décembre 2025), soit 3,58 % des bougies, donc environ une bougie sur 28.
- Résultat sur la seconde partie des données : après une bougie d'échec haussière, un nouveau plus haut suit dans les 5 minutes 56,54 % du temps, contre 80,31 % pour une cassure ordinaire appariée (−23,78 points) ; à 10 minutes 67,09 % contre 86,46 %. À la baisse : 59,94 % contre 76,29 % à 5 minutes, 69,66 % contre 81,44 % à 10 minutes.
- Ce qui compte : le retour dans le range (rapport de cotes 0,352) et la mèche (0,435). Le petit corps ne compte pas (1,212).
- Limites : aucun test de gain, trois mois, un seul contrat. Et la mesure peut être en partie mécanique : une bougie qui clôture loin de son extrême a plus de chemin à refaire pour marquer un nouvel extrême (remarque faite ici, pas par les auteurs).

### 2.3 Replis dans la tendance

- **Moyennes mobiles.** Repli sur l'EMA9 et le VWAP en 5 minutes : brut +1,40 $ par trade, net −14,36 $, 27,0 % de gagnants, témoin au 48,6e centile (B9). Repli EMA9/EMA20 + VWAP en 1 minute : 12,9 trades par séance, brut −0,67 $ (−0,013R), net −16,43 $, 39,4 % de gagnants pour une cible de 1,5R qui en demande 40 % ; les frais font 96 % de la perte (B12). Ruban 5/8/13 en 5 minutes : −0,01R sur 10 618 trades (B26). Reprise de l'EMA20 en 1 minute sur 18,8 ans : −42 $ par trade, 46,9 % de gagnants, 1 année positive sur 15, échec sur 11 marchés (T17). EMA9/20 en bougies d'une heure : 32,8 % de gagnants pour un seuil de 33,3 % (T15). Repli à l'EMA20 à la manière d'Al Brooks sur CFD : 50,4 %, 49,4 % et 51,4 % de gagnants selon le rang du repli, contre 50,5 à 51,4 % sur le marché aléatoire ; net −1,84 à −2,57 pb (K9). Résultats bruts d'un vendeur : +0,62 point par trade sur le Nasdaq en 5 minutes, avant tout frais (T18).
- **Holy Grail** (ADX au-dessus de 30, puis premier repli à l'EMA20) : perd avant frais dans les 4 versions ; 64 % des signaux n'atteignent pas l'entrée ; coût 0,35R en 5 minutes (B8).
- **TWAP les jours de tendance** : −0,090R net dans le sens de la tendance (t = −3,55), les 18 cases négatives. Seulement 42 à 51 % des trades revoient l'ancien extrême : « le repli est souvent déjà la fin de la tendance ». Sur le DAX, attendre le repli fait pire qu'entrer tout de suite (K1).
- **Fibonacci.** Repli de 61,8 % après cassure du plus haut de la veille sur le DAX : −3,32 points brut par trade, 40,7 % de gagnants, témoin au 8,8e centile (B11). Scalping Fibonacci sur le S&P 500 en 1 minute : 19,3 % de gagnants, PF 0,67, 55 % des trades stoppés en 5 minutes, coût égal à 20 % du stop (B25). Entrée à 50 % d'une jambe : 35,5 % contre 34,8 % pour le hasard (K28). Reprise depuis 61,8 % sur le Micro Nasdaq : 47,9 %, sur une courbe lisse qui va de 31,3 % (repli de 23,6 %) à 52,8 % (repli de 85 %) ; « effet Fibonacci » −0,5 ± 1,7 point (T37). En journalier, le niveau 0,618 est battu par ses deux voisins (P2).
- **Premier repli du mouvement d'ouverture** (T29). Le mouvement d'ouverture est le premier écart de 0,3 ATR depuis l'ouverture ; il existe 83 % des séances du S&P 500 et 86 % de celles du Nasdaq. Le premier repli rend en médiane 48 % du mouvement. Une fois qu'il a rendu un quart, il atteint 38,2 % dans 63 % des cas, 50 % dans 48 %, 61,8 % dans 37 %, 78,6 % dans 29 %, et revient à l'ouverture dans 22 % : la courbe baisse sans palier, aucun niveau n'arrête les replis. Reprise depuis 50 % : 49,0 % (S&P 500), 47,9 % (Nasdaq), 47,1 % (Dow), pour 50 % nécessaires. Depuis 38,2 % : environ 61 % pour 62 % nécessaires. Depuis 61,8 % : environ 34,6 % pour 38 % nécessaires. Trade « achat à 50 %, stop à l'ouverture, cible à l'extrême » sur le S&P 500 : −0,02R avant frais, 0,10R de frais, −0,11R après, PF 0,78 sur 1 878 trades. Une seule case positive après frais sur 191. Délais sur le S&P 500 : 12 minutes de l'extrême au repli de 50 %, puis 30 minutes jusqu'au résultat.
- **Rotations** (T30). Règle « mouvement d'un bloc, repli de trois dixièmes, puis nouveau sommet » : 72,5 % de reprises sur le S&P 500, contre 76,1 % pour une marche aléatoire au même rythme de volatilité. À toutes les tailles, la reprise fait moins bien que la marche sur 8 marchés (dont S&P 500, Nasdaq et Dow) et mieux sur aucun. Le repli réel est un peu plus profond : 42 % du mouvement en médiane, contre 36 %.
- **Petits mouvements** (T30). Un mouvement de 0,15 ATR revient à son point de départ, avant de doubler, un peu plus souvent que sur la marche aléatoire, hors échantillon : 52,8 % contre 50,2 % (S&P 500), 51,7 contre 49,5 (Nasdaq), 51,5 contre 49,8 (Dow). Rien de plus petit n'a été testé.
- **Retest du milieu d'un mouvement** (T30). Achat au premier retour sur le milieu du mouvement, cible juste au-delà de l'extrême, stop juste au-delà du départ. S&P 500 hors échantillon : 50,6 % contre 46,5 % pour la marche à 0,15 ATR, soit +0,033R avant frais pour 0,035R de frais (deux ticks) ; 52,1 % contre 46,9 % à 0,2 ATR, soit +0,057R avant frais pour 0,026R de frais. Nasdaq et Dow : −0,003R avant frais. Le milieu ne fait pas mieux qu'un retour à un prix tiré au hasard dans le mouvement.
- **« MID trade »** sur le milieu de la séance : 20 241 combinaisons testées sur 11 marchés, aucune ne tient hors échantillon ; S&P 500 PF 0,72 sur 1 875 trades et 15,0 % de gagnants, contre 0,76 pour la marche aléatoire (T31).
- **Drapeaux.** Nasdaq en 5 minutes : 0,27 signal par séance, net −23,42 $ par trade, 51,0 % de gagnants à 1R ; l'objectif « hauteur du mât » est atteint avant le stop 12,5 à 12,7 % du temps (B10). Sur CFD : 13,0 % contre 20,3 % attendus par le hasard (K22). Deux articles plus anciens sur le Dow en 15 minutes annoncent des gains (P10, P11), mais sans spread, avec une dégradation de 2007 à 2013 (P10), et 0,09 à 0,5 trade par jour.
- **Tendance calme qui accélère** : suivre l'accélération donne −10,05 pb net à 30 minutes (t = −3,37) ; la contrer gagnait en recherche (+5,24 pb) et perd en période cachée (−15,61 pb) (K19).
- **Persistance.** Sur CFD, après un mouvement de 0,3 ATR, le prix va encore 0,3 ATR plus loin avant de revenir au départ 52,4 % du temps, contre 50,5 % sur le marché aléatoire (t = 3,4, positif 8 années sur 8) ; 53,9 % à 0,5 ATR ; 50,6 % à 0,1 ATR, soit le hasard. Brut +0,02 à +0,03R, net −0,02 à −0,05R (K25). T30 ne retrouve cette persistance hors échantillon sur aucun marché à terme. Les deux sources ne sont pas d'accord.
- **Très haute fréquence** (S&P 500, 2018-2023) : aux horizons les plus courts la réponse à une poussée est proche de zéro ; aux horizons moyens elle est de sens contraire ; une forte poussée vendeuse est suivie d'un rebond plus fort qu'une forte poussée acheteuse (P5, sans chiffre en pb ni frais).

### 2.4 Compression et cassure

- **NR7 (journée la plus étroite des 7 dernières).** Le lendemain, l'amplitude vaut 0,87 fois la moyenne des 20 jours (médiane 0,77), contre 1,04 après un jour quelconque (B6). Autre mesure : 34,95 points contre 40,31, rapport 0,867 (T16). Le lendemain d'un NR7 casse les deux côtés du range de la veille 20,7 % des jours, contre 10,2 % après un jour quelconque (B6) : c'est le cas où le stop de l'autre côté est touché.
- **Cassure après NR7.** S&P 500 : 268 trades, 51,5 % de gagnants, net +93 $, PF 1,18, mais au 81,8e centile seulement du témoin « cassure du range d'un jour quelconque », négatif sans les 10 meilleurs trades, perdant en période cachée (B6). En journalier, 9,8 % des tirages de jours ordinaires battent le NR7 (T16). Cassure du range d'ouverture de 30 minutes sur le Nasdaq : PF 1,02 après un NR7, 1,09 après une journée « inside », 1,12 tous les jours (T21). 42 marchés, 1980-2016 : « pas tradable sans règles supplémentaires » (T22).
- **Stretch de Crabel** (ordre à l'ouverture plus ou moins un écart moyen). Tous les jours : net −17,15 $ par trade sur le S&P 500 ; après un NR7 : +15,00 $, PF 1,05 ; l'écart n'est pas significatif (t = 0,87). La séance qui suit un NR7 vaut 1,40 fois le range du jour NR7, mais elle n'est pas plus large qu'une séance ordinaire (21,75 points contre 24,50) : « l'expansion se mesure depuis une base basse » (B7). Sur CFD : après NR7 +0,28 pb net (t = 0,18) ; l'effet NR7 n'existe pas sur les indices (−1,56 pb en Europe, −2,10 aux États-Unis) (K33).
- **Un range étroit casse plus souvent, mais seulement parce que ses bords sont plus près.** Première heure étroite : un bord cassé 70,5 % du temps ; première heure large : 49,2 %. À distance égale (bord à 0,1-0,2 ATR), c'est la première heure large qui casse le plus : 74,8 % contre 63,7 % (T33). En 5 minutes, la longueur de la base ne change pas la taille du mouvement qui suit : corrélation −0,0006 sur 121 251 cassures (T16).
- **Filtre « range serré avant la cassure ».** DAX : +0,474R (t = 3,1) en recherche, −0,188R en période cachée. 86 filtres essayés sur des cassures : 6 passent en recherche, aucun n'est confirmé (K16). Or : −0,182R, pire que sans filtre (K27).
- **Inside bar.** Résultats bruts d'un vendeur : Nasdaq en 5 minutes PF 0,850, S&P 500 0,998, Nasdaq en 15 minutes 1,113 : le signe change avec l'unité de temps (T19). Inside bar plus VWAP sur le DAX : −1,64 pb net (t = −4,25, 4 747 trades) (K11). TheStrat 2-1-2 : 71,4 % de gagnants et net −30 $ par trade, parce que la cible vaut 0,18 à 0,31 fois le risque (B18).
- **Squeeze (bandes de Bollinger à l'intérieur du canal de Keltner).** Nasdaq en 5 minutes, 18,8 ans : 2 282 trades, −15,55 $ par trade, 47,1 % de gagnants ; les ventes perdent sur les deux périodes ; échec aussi sur 10 autres marchés (T39). Résultats bruts sur 2 ans : PF 1,169 (Nasdaq) et 1,150 (S&P 500) en 5 minutes, 0,922 pour le S&P 500 en 15 minutes (T20). Or en bougies d'une heure : la sortie décide (sortie rapide −0,02R, sortie patiente +0,12 à +0,25R) et 97 % du gain vient des années de hausse de l'or (B14). En journalier, le squeeze précède des mouvements deux fois plus petits : 67 pb contre 138 pb (P2).
- **Cassure du canal de Keltner en 5 minutes** : dans cette famille, c'est la seule règle de cassure sur indice qui bat nettement son témoin (le squeeze sur l'or en bougies d'une heure bat aussi le sien, B14 ; la zone de bruit du Nasdaq, seule cassure qui passe toutes les portes du site B, est traitée dans un fichier frère). Nasdaq : 2 962 trades, net +63,09 $ par trade, 39,8 % de gagnants, PF 1,11, 100e centile du témoin, encore +39,45 $ à 2,5 fois les frais. Mais le test de développement échoue (t = 0,54 à 1,12), 83 % du gain vient d'après 2023, 77 % des 10 meilleurs trades, et la barre de 09:35 fait 42 % du gain (B13).
- **Cassures simples.** 25 règles de cassure d'une bougie de référence sur CFD : 24 négatives, −0,078R par trade ; le vrai marché donne +0,024R de plus qu'un marché aléatoire (t = 2,3) pour 0,140R de frais (K16). Canal de Donchian sur le S&P 500 en bougies d'une heure : perd avant frais (B29). Cassures de nuit sur AUS200, HK50, JP225 et l'or : les 18 configurations perdent sur ticks réels ; le spread seul coûte 0,038 à 0,077R (K27).
- **Clôture de la bougie.** Une bougie de référence qui clôture du côté de la cassure donne +0,135R, contre −0,115R quand elle clôture à l'opposé (K23, ancienne chaîne, « non prouvé »). Bougie signal qui clôture au-delà du range de nuit dans le sens du trade : +0,025R contre −0,044R (t = 1,8) (K5). Mais filtrer ainsi ne monte pas le gain total par jour (K23).
- **Après un aller-retour précoce**, les cassures tardives seraient meilleures (indices américains : de +0,024R à +0,335R, t = 5,1) : résultat de l'ancienne chaîne, non validé (K20).

### 2.5 Nombres ronds

- **Le prix rebondit moins souvent à un nombre rond qu'à un prix ordinaire** (T25 : six futures, barres d'une seconde, 2010-2026, 19,2 millions de premiers contacts). Rebond = le prix recule de X avant d'avancer de X, avec X = 5 % de l'amplitude journalière médiane. Prix ordinaires : 53,9 % de rebonds sur le S&P 500, 50,4 % sur le Nasdaq. Niveaux ronds du S&P 500 : −3,6 points aux multiples de 100, −4,1 aux multiples de 50, −2,8 aux multiples de 10. Nasdaq : −5,1 aux multiples de 1 000, −3,0 aux multiples de 100, −1,5 aux multiples de 50. Grilles décalées (placebo) : +0,3. 16 différences sur 18 sont significatives après correction.
- **L'effet se réduit avec les années** : sur le S&P 500, environ 4 points en 2018-2022 et environ 2 points en 2024-2026 (T25).
- **Juste derrière le nombre rond, c'est pire** : un tick au-delà d'un multiple de 10 points du S&P 500, 50,4 % de rebonds contre 53,9 %. Les plus hauts et plus bas horaires tombent un tick au-delà d'un nombre rond 0,67 fois (S&P 500) et 0,64 fois (Nasdaq) ce qu'une répartition égale donnerait ; les extrêmes du jour 0,52 fois (T25). Conseil de la source : ne pas placer son stop juste derrière un nombre rond.
- **Seize marchés, barres 1 minute** (T26). Le prix se retourne d'abord dans 49,6 % des contacts aux multiples de 100 points du S&P 500, 47,7 % aux multiples de 100 du Nasdaq (1 821 sur 3 818), 47,6 % aux multiples de 500. PF du trade « contrer » et du trade « suivre », frais compris : S&P 500 0,832 et 0,861 ; Nasdaq (100 points) 0,842 et 1,012 ; Nasdaq (500 points) 0,844 et 1,038 ; Dow (500 points) 0,792 et 1,044. Contrer ne dépasse 1 dans aucune case ; suivre dépasse 1 dans 13 cases sur 71. Les plus hauts et plus bas du jour ne sont pas plus fréquents près des nombres ronds.
- **Micro Nasdaq** : rebond de 10 points avant cassure de 10 points aux centaines rondes 51,5 % (± 1,6), contre 51,0 % à un niveau quelconque ; rien de mesurable (T37).
- **Devises et or sur CFD** : rebond 43,8 % aux nombres ronds contre 47,5 % aux niveaux placebo (t = −5,3, les 8 années). Après le franchissement, le prix continue de 0,89 pb de plus qu'après un niveau placebo en 15 minutes (t = 4,0). Le trade correspondant finit à −1,63 pb net ; contrer le niveau à −2,8 pb. Franchissement dans le sens de la tendance, tenu 60 minutes : +2,00 pb brut, +0,18 pb net (t = 0,37) (K7, K34). Sur les indices, K7 ne voit « ni rebond ni cassure au-delà du placebo ».
- **EURUSD** : contrer les niveaux « 00 » donne 46,4 % de gagnants à 1 pour 1 et perd avant frais ; le nombre rond fait pire que 87 % des grilles décalées ; les clôtures minute finissent par 00 moins souvent qu'attendu (0,81 % contre 1 %) (B15).
- **Pourquoi : les ordres.** Dans le carnet d'une grande banque (devises, 1999-2000), les prises de gain se groupent exactement sur les nombres ronds et les stops juste au-delà : 14,3 % des stops d'achat exécutés sont juste au-dessus d'un nombre rond, contre 6,9 % juste en dessous (P6, P7). Après le franchissement d'un nombre rond, le cours va plus loin qu'après un niveau arbitraire (6,08 points contre 5,37 sur le mark en 15 minutes) (P6). Sur les futures, la taille affichée au carnet vaut 1,28 fois la normale aux multiples de 10 du S&P 500 et 1,83 fois aux multiples de 100 du Nasdaq (T25). Sur 5 actions, plus de liquidité affichée au nombre rond mais pas de séjour plus long du prix (P3).
- **Combien de stops ?** Sur le S&P 500 à terme, les ordres stop font 0,9 % du volume (22,8 millions de contrats sur 2,48 milliards, 2014-2016) ; ils sont exécutés plus souvent les jours volatils, dans le sens du mouvement. Le document ne dit rien d'une « chasse aux stops » (P17).
- **Avec le carnet d'ordres** (que nous n'avons pas) : le niveau tient 53,5 % du temps quand le carnet se renforce, 46,4 % sinon ; surtout avant 10:00 (T38).
- **Clôtures journalières des indices européens** : des « barrières » aux nombres ronds seulement sur quelques indices (DAX quand la bande est élargie ; rien de robuste sur le CAC 40 ni l'EURO STOXX 50) ; volatilité plus forte après un franchissement à la hausse (P8, P9).

### 2.6 Pivots, zone de valeur, point de contrôle

- **Pivots plancher** (formules : P = (H + B + C) / 3 ; R1 = 2P − B ; S1 = 2P − H, avec H, B, C le plus haut, le plus bas et la clôture de la veille ; B16, T24). Fréquences sur le S&P 500 : pivot central touché 57,4 % des jours, R1 44,9 %, S1 41,0 %, R2 22,6 %, R3 8,9 %. Premier contact du pivot central : 30 minutes après l'ouverture en médiane (21 sur le Nasdaq, 20 sur le Dow) (T28).
- **Au contact d'un pivot** (0,2 ATR contre 0,2 ATR) : retournement 46,9 % à R1, 52,0 % au pivot central, 51,9 % à S1 sur le S&P 500 ; Nasdaq 47,2, 49,8 et 49,0. PF « contrer » et « suivre » à R1 et S1 : S&P 500 0,84 et 0,94 ; Nasdaq 0,88 et 1,00 ; Dow 0,92 et 0,95. Contrer dépasse 1 dans 2 cases sur 96, suivre dans 16 sur 96. Suivre la cassure de R1 : 1,054 (S&P 500) et 1,015 (Nasdaq) (T28).
- **GBPUSD en 15 minutes** : rejet à S1 ou R1 53,5 % de gagnants mais +0,005R avant frais ; les trois règles perdent après frais ; témoin aux 81,6e, 49,6e et 11,0e centiles (B16). Niveaux célèbres contre un niveau aléatoire à la même distance de l'ouverture : aucune différence significative (K33).
- **Règle des 80 % (retour dans la zone de valeur de la veille).** S&P 500, 2020-2026 : 270 trades, net +100,86 $, 61,9 % de gagnants, PF 1,32, 99,4e centile du témoin ; mais le test de développement échoue (t = 0,19 à 1,43), les achats perdent, et 90 à 93 % du gain vient des 10 meilleurs trades (B17). Autre mesure sur 16 marchés : le bord opposé est atteint 50,0 % du temps sur le S&P 500 (788 sur 1 576), 49,9 % sur le Nasdaq ; compté après la fin du signal, 45,9 % contre 41,9 % pour un prix aussi loin dans l'autre sens ; version stricte 58,0 % (T32). Une prépublication annonce PF 2,37 et 59,0 % de gagnants sur 2 874 trades (P18) : non vérifié, et un autre tableau du même texte donne un total très différent pour la même règle.
- **Sans volume réel** : T32 calcule la zone de valeur avec le temps passé à chaque prix sur des barres 1 minute. C'est faisable avec nos données.
- **Point de contrôle (POC) sur le Nasdaq** : contrer une percée du POC donne −29,44 $ net par trade, PF 0,89 (B28).

### 2.7 Règles techniques intraday et grand nombre d'essais

- **7 846 règles sur le S&P 500 en 5 minutes** (ETF, 2002-2003) : filtres, moyennes mobiles, 1 220 règles de support et résistance, 2 040 de cassure de canal, 2 040 de volume. Prise seule, la meilleure règle de chaque famille paraît presque significative (p de 0,026 à 0,106). Une fois corrigé le fait d'avoir essayé toute la famille, plus rien : p = 0,764 pour les supports et résistances, 0,744 pour les canaux, 0,530 pour les moyennes mobiles. Les meilleures règles de support et de canal donnent 2,4 et 2,5 signaux par jour. Le tout sans frais : « avec eux, ce serait pire » (P13).
- **2 580 modèles sur le S&P 500 à terme en 30 minutes** (1983-2007) : 7,2 % par an brut, 2,6 % net avec un coût supposé de 0,01 % par transaction. Par période, le brut passe de 15,4 % (1989-1991) à 5,0 % (2001-2003) puis −0,7 % (2003-2007). Les modèles ont plus de trades perdants que gagnants ; le gain vient de la durée des positions gagnantes. Attention : le texte donne deux chiffres différents pour les règles de suivi de tendance (4,8 % dans le résumé et la conclusion, 6,8 % dans la section 4.2) contre 9,1 % pour les règles à contre-tendance (P15).
- **12 429 variantes de figures sur CFD** : la cible est atteinte avant le stop 46,5 % du temps, contre 46,8 % pour une marche aléatoire (K22). **16 règles de livres célèbres**, 2 058 tests : 54 résultats à p < 0,05 pour 51 attendus par hasard (K33).
- **Site B** : 557 variantes, 6 survivantes, aucune dans cette famille (B2). Sur les futures d'indices américains, 15 % des règles de tendance battent le témoin au hasard, contre 33 % des règles de retour à la moyenne (B20). Inverser une règle perdante ne marche pas : 0 version sur 537 passe les six portes, « inverser retourne le résultat, pas les frais » (B30). Une règle qui marche sur un marché ne se transporte pas mieux que le hasard (B31).

### 2.8 Taille du mouvement, jours de tendance, heures

- **Range des 2 heures suivantes** : la formule de K14 (normale de l'heure × activité des 2 dernières heures puissance 0,30 × activité des 6 dernières heures puissance 0,24) se trompe de 40,1 % en moyenne (39,5 % en période cachée), contre 47,0 % pour la normale de l'heure seule et 65,1 % pour l'ATR journalier. 80 % des cas tombent entre 0,59 et 1,74 fois la prévision.
- **Range de la journée** : part expliquée hors échantillon avant l'ouverture 34,4 % (S&P 500), 39,3 % (Nasdaq), 23,8 % (Dow) ; après la première heure 51,3 %, 56,3 %, 47,1 %. Le gap ajoute au plus 0,8 point, la nuit jusqu'à 7 points, la première heure 12 à 32 points. Variables : moyenne des 20 dernières séances, range de la veille, range de nuit, gap, range de la première heure. La moitié des jours tombe entre −21 % et +26 % de la prévision (T35).
- **Jours de tendance sur le Nasdaq** (clôture dans les 10 % extrêmes et range au moins égal à sa médiane) : 17,8 % des jours ; 31,5 % après une première heure d'au moins 1,5 fois sa médiane sur 60 jours ; 8,5 % après une première heure d'au plus 0,75 fois. Les jours de tendance vont dans le sens de la première heure 69 % du temps, mais on ne sait qu'après coup qu'un jour en était un (T40).
- **Les jours de tendance ne sont pas plus fréquents que sur une marche aléatoire** de même volatilité : 14,7 % contre 15,4 % (S&P 500), 11,6 contre 12,4 (Nasdaq) (T34). Un détecteur de régime ne prévoit pas les heures suivantes : 32,7 % de tendance après 2 heures de tendance, 33,3 % après 2 heures de range (K15).
- **Première heure** : elle fait 55,5 % du range de la séance sur le S&P 500 en 2026, 61,5 % sur le Nasdaq (T10).
- **Le coût fixe pèse plus quand le marché bouge peu** : sur le Nasdaq, le même coût valait 1,3 à 2,6 % du range médian du jour de 2010 à 2017, et 0,7 à 0,8 % en 2018-2019 (B1).

### 2.9 Coûts, win rate, stops et cibles

- **Le hasard fixe le win rate** : probabilité d'atteindre la cible avant le stop = stop / (stop + cible). Gain moyen du hasard avant frais : zéro, quel que soit le rapport. Après frais : moins le coût divisé par le stop (K17). Vérifié avec 39 886 entrées au hasard par réglage sur le Micro Nasdaq : 50 % de gagnants à 1 pour 1, un tiers à 1 pour 2, un quart à 1 pour 3 (T37).
- **Win rate d'équilibre** = (1 + c) / (1 + T), avec c le coût en R et T la cible en R. Pour une cible de 0,5R : 66,7 % sans frais, 73,3 % si le coût vaut 0,1R, 86,7 % s'il vaut 0,3R. Pour 1R : 50 %, 55 %, 65 % (B23).
- **Exemples chiffrés sur le Micro Nasdaq, frais compris** : stop 5 points et cible 2,5 points, il faut 78,7 % de gagnants ; stop 5 et cible 5 : 59,5 % ; 10 et 10 : 54,8 % ; 20 et 20 : 52,4 % ; 40 et 40 : 51,2 % (T37).
- **Coût en R selon la taille du stop** sur le Nasdaq : 0,294R sous 5 points, 0,112R de 5 à 10, 0,058R de 10 à 20, 0,026R au-dessus de 20 (B12). Sur CFD avec les coûts du site K : 0,17 à 0,27R par trade pour des scalps en 5 minutes, donc 59 à 64 % de gagnants nécessaires à 1 pour 1 (K9) ; 0,39 à 0,54R pour des stops très serrés (K4).
- **Une cible ajoutée monte le win rate et baisse le résultat** dans environ 86 % des paires testées (B22). Un stop seul améliore le résultat une fois sur deux, mais réduit la pire perte dans 94 % des cas (B22).
- **Plus on trade, plus les frais mangent** : les frais prennent 23 % du gain brut sous 55 trades par an, 86 % entre 60 et 182, 122 % au-delà de 185 (B21). Sur les futures d'indices, la médiane est de 46 % (B21).
- **L'information existe mais elle est petite** : le vrai marché donne +0,024R de plus qu'un marché aléatoire sur des cassures (K16) ; les règles célèbres captent 1 à 4 pb brut pour environ 2,2 pb de frais (K33) ; « un filtre fait passer 1 pb à environ 2 pb, les coûts sont de 2 à 3 pb » (K34).

---

## 3) Hypothèses testables

Rappel : chaque hypothèse vient d'une source, et aucune n'est prouvée pour ScalpIA. Les chiffres « annoncés » sont ceux des auteurs, sur leurs marchés. Plusieurs hypothèses sont des **contrôles négatifs** : la source dit que la règle ne gagne pas ; le test sert à vérifier notre chaîne de calcul et à donner des variables au modèle. C'est dit à chaque fois. La fréquence est donnée telle quelle : la plupart des candidats font moins de 2 trades par jour.

### Conventions communes (à figer avant tout test)

- Données : barres 1 minute bid et ask (ou ticks agrégés). Prix de signal = milieu (bid + ask) / 2. Entrée au marché : ouverture de la minute suivante, à l'ask pour acheter, au bid pour vendre. Frais = le spread réel à cet instant.
- Ordres en attente et stops : un ordre d'achat (stop ou limite) s'exécute sur l'ask, un ordre de vente sur le bid ; le stop d'un achat se déclenche sur le bid, le stop d'une vente sur l'ask (E19 : extraits concordants, à confirmer sur la plateforme). Un ordre stop d'entrée est exécuté au pire du niveau et du premier prix disponible, jamais « au niveau » si le prix a sauté (T16, K30). Un ordre limite n'est compté exécuté que si le prix le traverse (B15).
- Barre qui contient le stop et la cible : comptée comme une perte (T1, T15, T26, K17). Sur ticks, l'ordre réel est connu.
- Tous les trades comptent : un trade qui ne touche ni stop ni cible est fermé à l'heure limite et compté (K17).
- Heure : fuseau de la bourse au comptant de l'indice. Séance de jour des indices américains : 09:30-16:00 New York. DAX : 09:00-17:30 Francfort (K10). Autres indices : à fixer à l'étape 2. « Nuit » = de la clôture de la séance de jour à l'ouverture suivante. Tout signal qui a une jambe entre 16:45 et 18:30 New York est écarté (K26).
- `O` = premier prix de la séance de jour. `ATRj` = moyenne des amplitudes (plus haut − plus bas) des 20 dernières séances de jour, connue avant l'ouverture (T26 à T35). Les distances sont données en fraction d'`ATRj`, pour qu'une règle veuille dire la même chose sur tous les indices et toutes les années.
- Niveaux : `PDH`, `PDL`, `PDC` = plus haut, plus bas et clôture de la séance de jour de la veille ; `PDM` = (PDH + PDL) / 2 ; `ONH`, `ONL` = plus haut et plus bas de la nuit. Les sources utilisent deux définitions de la veille (séance de jour seule : B3, T28 ; journée entière de 18:00 à 17:00 New York : T4, B1) : tester les deux.
- Faux niveau (témoin obligatoire pour toute règle de niveau) : le « miroir » `2 × O − N`, à la même distance de l'ouverture, de l'autre côté (T27) ; ou un prix à la même distance du prix courant, de l'autre côté (K2) ; pour les nombres ronds, la même grille décalée d'un quart ou de trois quarts de pas (K7, T25, B15).
- Autres témoins : sens tiré au hasard aux mêmes instants (T12, T17, T39) ; mêmes trades déplacés sur d'autres jours à la même heure (site B) ; minute tirée au hasard dans la même séance (T1, K31) ; marché aléatoire, où la chaîne de calcul doit perdre exactement ses frais (K16, K30).
- Coût en R : `c = spread / distance entre l'entrée et le stop`. Win rate du hasard = `stop / (stop + cible)` (K17). Win rate d'équilibre = `(1 + c) / (1 + T)`, avec `T` la cible en R (B23).
- Mesures à rendre pour chaque hypothèse : trades par jour ; win rate après spread ; gain brut par trade en pb et en R ; coût en R ; écart au témoin ; résultat par année ; résultat sans les 10 meilleurs trades ; achats et ventes séparés ; somme par jour, et pas seulement moyenne par trade (K23).
- Coût de test : « faible » = quelques heures de code sur barres 1 minute d'un indice ; « moyen » = ticks, plusieurs indices ou plusieurs séances ; « élevé » = données extérieures ou modèle lourd.

### H1 — Rejet du plus haut ou du plus bas de la veille dans le premier quart d'heure

- Sources : B3 (règle « Sneaky Pivot » et résultats), B24 (classée 3e sur 44 tests du site), T27 (le plus bas de la veille est touché un peu plus souvent que son miroir).
- Signal : barres de 15 minutes de la séance de jour. Si la première barre (09:30-09:45 New York) atteint `PDL` (version stricte) ou s'en approche à moins de 10 % de l'amplitude moyenne des 20 derniers jours (version proche), on prépare un achat. La « bougie discrète » est la première barre haussière parmi les barres 2 et 3. Entrée : ordre stop 1 tick au-dessus de son plus haut, valable jusqu'à la fin de la barre 4 (10:30). Un nouveau plus bas avant l'entrée annule tout. Miroir pour la vente à `PDH`. Un trade par jour.
- Sortie : stop 1 tick sous le plus bas depuis l'ouverture. Cible courte = plus haut de la première barre ; cible longue = `PDH` ; sinon clôture de séance.
- Sens : achat à `PDL`, vente à `PDH`. Horizon : 15 minutes en médiane avec la cible courte, 210 minutes avec la cible longue. Heures : entrée entre 09:45 et 10:30 New York.
- À balayer : version stricte ou proche (5, 10, 15 % d'`ATRj`) ; durée de la barre (5, 10, 15 minutes) ; cible (courte, longue, moitié du chemin) ; fin de la fenêtre d'entrée ; indice (Dow d'abord, puis Nasdaq, S&P 500, et DAX à sa propre ouverture).
- Annoncé (future Dow, 2020-2026, frais compris) : version stricte à cible courte : 281 trades en 1 709 jours, soit environ un trade tous les 6 jours ; 65,5 % de gagnants ; net +52 $ par trade ; PF 1,33. Version stricte à cible longue : 536 trades, 44,0 %, PF 1,26. Versions proches : PF 1,29 et 1,20. Témoin « mêmes trades, autres jours » : 99,8e centile. Positif dans les 3 périodes, à l'achat comme à la vente, et sans les 10 meilleurs trades.
- Échecs connus : le test de développement est insuffisant (t de 1,32 à 1,58 pour 2,5 demandés) ; années perdantes 2021, 2023 et 2026 pour la cible courte ; la même règle perd sur l'or. Le win rate de 65 % ne prouve rien : la cible médiane est à 51 points et le stop médian à 107 points, et avec ces distances le hasard seul donnerait environ 68 % (calcul fait ici sur les médianes, avec la formule de K17). Seul l'écart au témoin compte.
- Coût de test : faible.
- Gain attendu : moyen. C'est la seule règle de niveau de la famille qui bat nettement son témoin dans les deux sens. Mais elle est rare, et elle n'est pas prouvée.

### H2 — Balayage d'un niveau pendant la soirée et la nuit, surtout côté achat

- Sources : B1 (règle et découpages), T2 (règle voisine, découpage par heure), T4 (découpage par séance), T11.
- Signal (B1) : heure de New York, journée de 18:00 à 17:00. `ADR` = moyenne des amplitudes des 14 derniers jours complets. Niveaux : plus haut et plus bas du jour complet précédent ; plus haut et plus bas de la nuit (18:01-09:30, ajoutés après 09:30) ; sommets et creux horaires (une heure dont le plus haut dépasse ceux des 3 heures d'avant et d'après). Un niveau à moins de 2 points d'un autre n'est pas ajouté ; un niveau vit 3 jours. Balayage : une barre dépasse le niveau. On abandonne si l'extrême va à plus de 0,5 `ADR` au-delà, ou si le prix n'est pas revenu en 240 minutes. Retour : une clôture de 5 minutes revenue du côté d'origine, après un dépassement d'au moins 0,02 `ADR`. Condition : le mouvement vers l'extrême, sur les 360 dernières minutes, vaut au moins 0,5 `ADR`. Entrée à l'ouverture de la barre suivante, contre le dépassement.
- Sortie : stop 2 ticks au-delà de l'extrême. B1 n'a pas de cible (sortie sur signal contraire). T2 vise l'autre côté du range de la veille. Pour un horizon de scalping, à balayer : cible 1R ou 2R, ou sortie après 30, 60 ou 120 minutes.
- Hypothèses précises : (a) les trades pris entre 16:00 et 03:00 New York font mieux que ceux de la séance de jour ; (b) l'achat après le balayage d'un plus bas fait mieux que la vente après le balayage d'un plus haut ; (c) les deux ensemble.
- Annoncé : B1 (Nasdaq, 2010-2019, années jamais vues avant le test) : tous trades net +3,18 $, 21,7 % de gagnants, PF 1,02, 6,1 signaux par semaine. Par niveau : achat au plus bas de la veille, 303 trades, +32,14 $, PF 1,21 ; vente au plus haut de la veille, −14,47 $, PF 0,89. Par heure : 16:01-03:00, 574 trades, +38,52 $, PF 1,27 ; New York PF 0,99 ; Londres PF 0,86. T2 (CFD, spread payé) : 17:00-02:00 +0,138R sur 1 735 trades ; 10:00-17:00 −0,125R. T4 : soirée asiatique +0,09R ± 0,09 avant frais ; achat après un bas balayé +0,05R, vente après un haut balayé 0,00R.
- Échecs connus : pour le sens, T2 trouve l'inverse (ventes +0,038R, achats −0,023R). Win rate très bas (21,7 %, 25 %, 8,1 % selon la cible). Gain porté par peu de trades : résultat négatif sans les 10 meilleurs (B1) ; 412 trades sur 14 229 font plus de 5R (T2). Stop médian de 6,75 points de Nasdaq, donc coût en R élevé. Les tranches d'heure et de sens ont été découpées après coup dans les trois sources. Hors séance, le spread d'un CFD est plus large (K7 compte 2,5 fois plus ; exemple en E19), et les données bid seules trompent autour de 17:00 New York (K26).
- Coût de test : moyen (il faut les ticks pour connaître le spread de nuit).
- Gain attendu : faible à moyen. Trois sources indépendantes penchent du même côté pour l'heure. Mais le win rate est très bas, ce qui est le contraire de l'objectif, et le coût de nuit chez Fusion n'est pas connu.

### H3 — Suivre le premier contact d'un niveau récent, au lieu de le contrer

- Sources : T41 (mesure principale), K2 (même image dans le carnet du S&P 500), T6, K7 (le trade perd), T25, T26, K34 (même sens aux nombres ronds).
- Mesure d'abord : au premier contact d'un niveau, lequel arrive en premier : `k × ATR5` au-delà du niveau (traversée) ou `k × ATR5` en arrière (rebond) ? `ATR5` = amplitude moyenne d'une bougie de 5 minutes (T41 ne dit pas sur combien de bougies : à fixer). Niveaux : `PDH`, `PDL`, plus haut et plus bas d'Asie, de Londres, de la nuit, de la semaine précédente, extrême du jour en cours. Même mesure sur un faux niveau apparié (même heure un autre jour, même distance au prix, volatilité proche, même côté).
- Trade à tester ensuite : ordre stop au niveau, dans le sens de l'approche ; stop à `k × ATR5` en arrière ; cible à `m × k × ATR5` au-delà ; durée maximale courte.
- À balayer : `k` ∈ {0,5 ; 1 ; 2 ; 3} ; `m` ∈ {0,5 ; 1 ; 2} ; âge du niveau (jour même, 1 jour, 2 à 4, 5 à 9, 10 et plus) ; type de niveau ; haut ou bas ; heure ; durée maximale (1, 5, 15 minutes).
- Annoncé (7 futures, 52 902 premiers contacts, `k` = 1) : traversée 56,0 % contre 50,1 % au faux niveau pour la veille ; 53,3 contre 49,0 pour l'Asie ; 55,4 contre 51,7 pour Londres ; 61,9 contre 50,3 pour la semaine précédente. En vérification 2025-2026 : plus bas de la veille +5,8 points, plus haut +4,4. L'écart vaut +6,4 points pour un niveau du jour même et −0,2 après 20 jours. Le volume en trop dure 5 secondes.
- Échecs connus : le pari simple « stop égal à la cible » perd après frais, −0,36R puis −0,22R (T41) ; suivre le prix à travers `PDH` ou `PDL` sur CFD : −1,54 pb net à 15 minutes (K7) ; une clôture au-delà du niveau ne se prolonge pas plus qu'à un faux niveau (T41). La source ne détaille pas son pari : l'écart entre +5,9 points de fréquence et −0,36R laisse penser que le coût en R est élevé (stop d'une seule bougie de 5 minutes) ou que l'entrée arrive trop tard (lecture faite ici). Sur un CFD, l'ordre stop paie le spread au moment où tout le monde traverse.
- Coût de test : moyen (ticks).
- Gain attendu : faible comme trade, parce que l'effet dure quelques secondes. Moyen comme règle et comme variable : ne pas contrer le premier contact d'un niveau frais ; ne pas placer son stop juste derrière.

### H4 — La distance décide : table de probabilité d'atteindre un niveau

- Sources : T28 et T26 (échelles selon la distance), T1 (rapport des deux distances), T27 (miroir), T4, T7, K32.
- Mesure : pour chaque niveau `N` (`PDH`, `PDL`, `PDC`, `PDM`, `ONH`, `ONL`, pivots, nombre rond le plus proche), `d = |N − O| / ATRj`. Fréquence « touché pendant la séance » par tranche de `d` (moins de 0,25 ; 0,25 à 0,5 ; 0,5 à 1 ; plus de 1), par indice. Puis à chaque instant : fréquence « touché avant la clôture » selon la distance au prix courant et le temps restant. Toujours à côté du miroir.
- Hypothèses précises : (a) la fréquence dépend de `d` et presque pas du type de niveau : moins de 2 points d'écart au miroir ; (b) exception à vérifier : `PDL` est touché environ 3 points plus souvent que son miroir sur les indices actions (T27) ; (c) un niveau pas encore touché après 4 heures de séance ne l'est presque plus (11 % contre 45 % sur la séance entière, T28) ; (d) entre deux niveaux, le plus proche part en premier 92 % du temps quand il est au moins quatre fois plus près (T1).
- Usage : ce n'est pas un trade. C'est une table pour placer une cible là où elle a une probabilité connue d'être atteinte, pour refuser un trade dont la cible est un niveau lointain, et pour nourrir le modèle.
- Annoncé : pivot central du S&P 500 touché 80 %, 47 %, 24 %, 7 % des jours selon la tranche ; nombre rond 74 %, 39 %, 15 %, 1 % ; côté le plus proche en premier 92 %, 79 %, 66 %, 55 % selon le rapport des distances.
- Échecs connus : « l'information est consommée par l'approche » : quand le niveau est très probable, il est atteint en 13 minutes en médiane et le trajet ne paie pas (K32). Trader l'indice en retard vers son niveau perd dans 10 cases sur 10 (T1). Cinq signaux essayés pour faire mieux que la distance : aucun n'ajoute 2 points (T1).
- Coût de test : faible.
- Gain attendu : moyen pour l'IA, parce que choisir la cible, c'est choisir le win rate. Nul comme signal de direction.

### H5 — Pari vers le côté le plus proche à l'ouverture (contrôle de géométrie)

- Sources : T7 (milieu du range de nuit), T4 et T5 (moitié du range de la veille), T1, K17.
- Signal : à l'ouverture de la séance de jour, `M` = (ONH + ONL) / 2. Si `O > M`, achat avec cible `ONH` ; si `O < M`, vente avec cible `ONL`. Stop : à la même distance que la cible (version pile ou face) ou à l'autre bord de la nuit (version range). Variante : moitié haute ou basse du range de la veille, cibles `PDH` et `PDL`.
- Hypothèse (négative) : le win rate observé vaut `stop / (stop + cible)` à 2 points près, et le gain moyen après spread est négatif. Sous-cas : quand la cible est au moins quatre fois plus près que le stop, environ 92 % de gagnants et un gain moyen nul ou négatif.
- À balayer : définition de la nuit ; écart minimal entre `O` et `M` ; stop ; heure limite (30, 60, 120 minutes, clôture).
- Annoncé (fréquences seules, aucune règle testée) : le haut casse en premier 76,2 % du temps quand l'ouverture est au-dessus du milieu, le bas 75,6 % en dessous (T7) ; le côté le plus proche part en premier 78,4 % du temps (T4), 79 % sur le DAX (T5) ; première cassure 11 minutes après 09:30 en médiane, 68,7 % en 30 minutes (T7).
- Échecs connus : c'est de la géométrie (T1, K17) ; aucune source ne montre un gain.
- Coût de test : faible.
- Gain attendu : faible. Mais le test est utile : c'est la façon la plus directe d'obtenir un win rate de 75 à 90 %, et il montre ce que ce chiffre vaut une fois le spread payé. Il cale aussi la table de H4.

### H6 — Balayage puis reprise du niveau de la veille (« sweep and reclaim »)

- Sources : K8 (CFD d'indices), T3 (règle en 15 minutes avec témoin), T11, T41, T12, T1.
- Signal (K8) : bougies de 5 ou 15 minutes. Le prix dépasse `PDH` (ou `PDL`) de 0,05 à 0,3 ATR, puis une bougie clôture revenue du bon côté dans les 3 bougies. Entrée contre le dépassement. Fenêtre : les 90 premières minutes de la séance. Sortie : après 120 minutes (la version stop et cible à 1R fait moins bien). Règle voisine (T3) : premier dépassement entre 07:00 et 21:00 UTC ; dépassements de plus de 0,5 ATR écartés ; clôture revenue en 8 barres de 15 minutes au plus ; stop à l'extrême ; cible 1R.
- À balayer : profondeur du dépassement ; délai de retour ; fenêtre horaire ; sortie (1R, 2R, 60 ou 120 minutes) ; indice ; achat ou vente.
- Annoncé : indices européens, 2015-2022 : n = 624, +4,18 pb net (t = 2,28, 6 années sur 8). Période cachée : n = 268, +0,75 pb (t = 0,34), achats +6,69 pb, ventes −4,52 pb, alors qu'acheter sans signal dans les mêmes fenêtres donne +5,44 pb. Indices américains : −2,76 pb (K8). T3 : 48,67 % de gagnants contre 49,42 % pour le témoin ; GER40 46,3 contre 49,6. T11 : +0,07R par trade de 2023 à 2026, 30 % de moins en exécutant à l'ouverture de la minute suivante, et perdant de 2014 à 2020. T41 : environ 2 points de mieux qu'à un faux niveau, soit +0,02 à +0,05R avant frais.
- Échecs connus : non confirmé en période cachée ; l'achat sans signal fait aussi bien ; sans attendre la reprise, c'est pire que le hasard (40,87 %, T3) ; le stop est serré, donc chaque tick compte.
- Coût de test : faible.
- Gain attendu : faible. À garder comme contrôle : si notre chaîne trouve un gros gain ici, il faut chercher un bug avant de se réjouir.

### H7 — Bougie d'échec à 1 minute : filtre contre les fausses cassures

- Source : P16 (définition et mesures) ; à rapprocher de K23 et T41.
- Signal : barres 1 minute. Cassure haussière = le plus haut de la barre dépasse le plus haut des 20 barres précédentes. Bougie d'échec haussière = cassure haussière, et clôture revenue dans le range des 5 barres précédentes, et corps au plus égal à 30,43 % de l'amplitude de la barre, et mèche haute au moins égale à 43,64 % de l'amplitude. Miroir à la baisse.
- Mesures : (a) après une bougie d'échec, fréquence d'un nouvel extrême dans les 5 et 10 minutes, à côté d'une cassure ordinaire appariée ; (b) rendement des 1, 3, 5 et 10 minutes suivantes dans le sens contraire à la cassure, en pb et en multiples du spread ; (c) comme filtre : interdire toute entrée dans le sens de la cassure pendant `n` minutes après une bougie d'échec, et voir l'effet sur H3, H14 et H18.
- Trade à tester seulement si (b) dépasse le spread : entrée contre la cassure à l'ouverture de la minute suivante ; stop au-delà de l'extrême de la bougie d'échec ; cible = retour au milieu du range des 20 barres ; durée maximale 5 ou 10 minutes.
- À balayer : fenêtre de cassure (10, 20, 30, 60 barres) ; fenêtre de retour (3, 5, 10 barres) ; seuil de mèche (30, 40, 50 %) ; avec ou sans la condition de corps (la source dit qu'elle ne compte pas) ; heure.
- Annoncé (future Nasdaq, 3 mois, seuils fixés sur la première partie et mesurés sur la seconde) : une barre sur 28 est une bougie d'échec, soit environ 14 par séance de 390 minutes si la fréquence est la même en séance (calcul fait ici). Après une bougie d'échec haussière, nouveau plus haut dans les 5 minutes 56,54 % du temps contre 80,31 % après une cassure ordinaire ; à 10 minutes 67,09 % contre 86,46 %. À la baisse : 59,94 % contre 76,29 % à 5 minutes.
- Échecs connus : aucun test de gain ; trois mois et un seul contrat ; la mesure est en partie mécanique (voir 2.2 g). « Moins de continuation » ne veut pas dire « retournement » : même après une bougie d'échec, un nouvel extrême suit plus d'une fois sur deux. Ailleurs, la forme de la bougie ne compte pas, seule la position de la clôture compte (K23), et attendre la reprise d'un niveau ne vaut qu'environ 2 points (T41).
- Coût de test : faible.
- Gain attendu : moyen comme variable et comme filtre : c'est fréquent, calculable sur nos barres, et mesuré hors de l'échantillon de réglage. Faible comme trade tant que le gain en pb n'est pas mesuré.

### H8 — Position de la clôture de la bougie avant une cassure

- Sources : K23 (mesure principale, ancienne chaîne de calcul), K5 (range de nuit), T9 (mesure après coup, à ne pas copier).
- Signal : bougie de référence de 5, 10 ou 15 minutes. `pc` = (clôture − plus bas) / (plus haut − plus bas). Cassure par le haut : la position de clôture vaut `pc` ; cassure par le bas : `1 − pc`. Hypothèse : une cassure du côté où la bougie a clôturé (position au-dessus de 0,75) donne plus qu'une cassure du côté opposé (position sous 0,25).
- Mesure à rendre : écart de gain moyen entre les deux groupes, et surtout somme des gains par jour avec et sans le filtre.
- À balayer : durée de la bougie ; seuils (0,5 ; 0,67 ; 0,75 ; 0,8) ; type de range cassé (bougie de référence, range de nuit, première heure).
- Annoncé : position sous 0,25 : −0,115R et 29,0 % de gagnants ; 0,25 à 0,5 : +0,041R ; 0,5 à 0,75 : +0,102R ; au-dessus de 0,75 : +0,135R et 38,3 % (K23). Écart de 0,25R stable entre les deux périodes. La taille du corps n'a pas d'effet. Bougie signal qui clôture au-delà du range de nuit dans le sens du trade : +0,025R contre −0,044R, t = 1,8 (K5).
- Échecs connus : K23 vient de l'ancienne chaîne de calcul du site, trop favorable : les niveaux sont trop hauts et l'auteur classe la comparaison « non prouvée ». Le filtre monte la moyenne par trade mais pas la somme par jour (hors échantillon : 932 R par an avec ou sans filtre). Deux règles à filtre de compression réagissent à l'envers.
- Coût de test : faible.
- Gain attendu : faible à moyen, comme variable : `pc` ne coûte rien à calculer et son effet est régulier dans la source.

### H9 — Cassures tardives après un aller-retour précoce

- Sources : K20 (mesure, ancienne chaîne de calcul), K12 (la deuxième cassure perd), K16 (les mêmes règles re-mesurées), B6.
- Signal : cassure d'une bougie de référence de la séance de jour (K20 en utilise quatre : la 2e bougie d'ouverture, la 7e, et deux plus tardives). Entrée à la cassure du plus haut ou du plus bas, stop de l'autre côté. « Aller-retour » = avant le déclenchement, une autre de ces règles a déjà vu ses deux côtés cassés le même jour. Hypothèse : une cassure tardive faite après un aller-retour précoce donne plus qu'une cassure tardive faite sans. Hypothèse liée (K12) : la deuxième cassure d'un même range perd ; donc une seule tentative par règle et par jour.
- À balayer : durée et heure de la bougie de référence ; définition de « tardif » (après 60, 120, 180 minutes de séance) ; sortie (clôture, durée fixe).
- Annoncé (ancienne chaîne, niveaux trop hauts) : indices américains, règle tardive C : +0,024R sans aller-retour, +0,335R après (t = 5,1) ; règle D : +0,254R et +0,332R (t = 2,0). Europe : +0,111R et +0,533R (t = 6,1) ; +0,477R et +0,612R (t = 3,3). Les règles précoces ne changent pas. Les deux côtés cassent le même jour 43 à 62 % des jours. Deuxième cassure : négative dans les 8 cases, de −0,028R à −0,377R (K12).
- Échecs connus : l'auteur classe ces comparaisons « non prouvées » et ne les a pas validées hors échantillon. Avec la chaîne corrigée, ces règles de cassure perdent −0,078R par trade en moyenne, 24 fois sur 25 (K16).
- Coût de test : faible.
- Gain attendu : faible, parce que la source est fragile. Le test donne une variable simple : le nombre de côtés déjà cassés aujourd'hui.

### H10 — Premier repli du mouvement d'ouverture (contrôle négatif)

- Source : T29.
- Signal : le mouvement d'ouverture commence quand le prix s'éloigne pour la première fois de 0,3 `ATRj` de `O` ; cela fixe le sens. L'extrême est le prix le plus loin avant qu'une minute ultérieure ne reprenne un quart de la distance entre `O` et lui. Entrée par ordre limite au niveau de repli `q` (38,2 %, 50 %, 61,8 % ou 78,6 % du mouvement), dans le sens du mouvement. Stop à `O`. Cible à l'extrême. Fermé à la clôture si rien n'est touché. Au plus un trade par séance.
- Hypothèse (négative) : la fréquence de reprise est égale à ce qu'il faut pour être à zéro (50 % depuis le repli de 50 %, 62 % depuis 38,2 %, 38 % depuis 61,8 %). Donc brut nul, net égal à moins le coût.
- À balayer : taille du mouvement (0,2 ; 0,3 ; 0,5 `ATRj`) ; `q` ; mouvement dans le sens du gap ou contre ; heure de l'extrême.
- Annoncé : le mouvement existe 83 % des séances du S&P 500 et 86 % de celles du Nasdaq. Reprise depuis 50 % : 49,0 % (S&P 500), 47,9 % (Nasdaq), 47,1 % (Dow). Trade à 50 % sur le S&P 500 : 1 878 trades sur 4 708 séances, −0,02R avant frais, 0,10R de frais, −0,11R après, PF 0,78. Nasdaq : −0,03R, 0,08R, −0,11R, PF 0,79. Dow : −0,05R, 0,05R, −0,10R, PF 0,81. Une seule case positive après frais sur 191.
- Échecs connus : aucun niveau de repli n'arrête le prix (la courbe 63 %, 48 %, 37 %, 29 %, 22 % baisse sans palier) ; les frais décident.
- Coût de test : faible.
- Gain attendu : faible. Intérêt : vérifier notre chaîne (on doit retrouver à peu près moins le coût) et fournir la variable « profondeur du repli en part du mouvement ».

### H11 — Repli EMA9/EMA20 et VWAP en barres 1 minute (contrôle négatif à beaucoup de trades)

- Sources : B12 (règle et résultats), B9 (version 5 minutes), T17, K9.
- Signal (B12) : barres 1 minute, de 09:35 à 15:30. Achat si EMA9 > EMA20, clôture au-dessus du VWAP de séance, le plus bas de la barre touche l'EMA9 et la clôture repasse au-dessus, et la barre d'avant ne touchait pas l'EMA9 (repli « frais »). Entrée à l'ouverture de la minute suivante. Miroir pour la vente.
- Sortie : stop 1 tick sous le plus bas des 5 dernières minutes ; cible 1,5R (autre version : sortie quand l'EMA9 repasse sous l'EMA20) ; fermé à la clôture.
- Hypothèse (négative) : brut nul, net égal à moins le coût, win rate égal au seuil d'équilibre sans frais (40 % pour une cible de 1,5R). Sous-hypothèse à vérifier : seuls les trades à stop large ont un brut positif.
- À balayer : cible (1R ; 1,5R ; 2R) ; taille minimale du stop (0,02 ; 0,05 ; 0,1 `ATRj`) ; heure ; VWAP au volume de ticks ou à poids égaux.
- Annoncé (future Nasdaq, 2020-2026) : 12,9 trades par séance ; brut −0,67 $ par trade (−0,013R) ; net −16,43 $ ; 39,4 % de gagnants ; PF 0,92 ; durée médiane 3 minutes ; stop médian 12 points ; les frais font 96 % de la perte. Par taille de stop : coût 0,294R sous 5 points, 0,112R de 5 à 10, 0,058R de 10 à 20, 0,026R au-dessus de 20, et dans cette dernière tranche le brut est de +5,37 $. Témoin : 79,0e centile.
- Échecs connus : aucune heure, aucune année, aucun côté n'est positif après frais. Version 5 minutes : brut +1,40 $, net −14,36 $, 27,0 % de gagnants (B9). EMA20 en 1 minute sur 18,8 ans : −42 $ par trade (T17). Sur CFD : 49,4 à 51,4 % de gagnants à 1R, comme le marché aléatoire (K9).
- Coût de test : faible.
- Gain attendu : faible. Intérêt : c'est la seule règle de la famille qui donne plus de 10 trades par jour. Elle mesure donc ce que coûte, chez Fusion, un trade pris à un moment quelconque, et elle sert de témoin au modèle d'IA.

### H12 — Retest du milieu d'un petit mouvement, sur le S&P 500

- Sources : T30 (règle et mesure), T31 (variante sur le milieu de la séance : échec).
- Signal : filtre de mouvements sur barres 1 minute de la séance de jour. Une jambe dure tant que le prix ne recule pas d'une « brique », égale à un cinquième de la taille `X`. Un mouvement de taille `X` est une jambe qui a parcouru au moins `X` depuis son départ ; un recul d'une brique le termine. `X` ∈ {0,15 ; 0,2} `ATRj`. Après la fin d'un mouvement haussier, achat par ordre limite au premier retour sur le milieu du mouvement, avant tout nouvel extrême. Un mouvement dont la minute de fin a déjà touché le milieu est ignoré. Miroir après un mouvement baissier.
- Sortie : cible 1 tick au-delà de l'extrême ; stop 1 tick au-delà du départ. Les deux sont à la même distance, à un tick près.
- À balayer : `X` (0,15 ; 0,2 ; 0,25 ; 0,3) ; brique ; heure ; achat ou vente ; indice.
- Annoncé (futures, seconde moitié de l'historique) : S&P 500 à 0,15 `ATRj` : 50,6 % de gagnants contre 46,5 % pour la marche aléatoire, soit +0,033R avant frais pour 0,035R de frais (2 ticks). À 0,2 `ATRj` : 52,1 % contre 46,9 %, +0,057R avant frais pour 0,026R de frais. Nasdaq et Dow : −0,003R avant frais.
- Avec le spread annoncé par Fusion sur US500 (0,32 point, contre 0,50 point pour les 2 ticks du test), le coût serait d'environ 0,022R et 0,017R (calcul fait ici, à vérifier avec le spread réel).
- Échecs connus : le milieu ne fait pas mieux qu'un retour à un prix tiré au hasard dans le mouvement ; battre la marche aléatoire n'est pas battre pile ou face ; seul le S&P 500 a un brut au-dessus des frais ; sur le milieu de la séance, 20 241 combinaisons testées et aucune ne tient (T31). La fréquence n'est pas donnée par la source.
- Coût de test : moyen (détecteur de mouvements, ordre limite à vérifier sur ticks).
- Gain attendu : faible à moyen. Un petit brut positif hors échantillon, sur un seul marché, avec un win rate proche de 50 %.

### H13 — Les petits mouvements reviennent-ils, les grands continuent-ils ?

- Sources : K25 (CFD d'indices), T30 (futures). Les deux ne sont pas d'accord.
- Mesure : un point de départ toutes les 30 minutes (K25), ou chaque mouvement détecté (T30). Quand le prix s'est éloigné de `x × ATRj`, va-t-il encore `x × ATRj` plus loin avant de revenir au départ ? `x` ∈ {0,1 ; 0,15 ; 0,2 ; 0,3 ; 0,5}. Le hasard donne 50 %.
- Hypothèses précises : (a) à 0,15 `ATRj`, le retour au départ gagne (T30) ; (b) à 0,3 et 0,5 `ATRj`, la poursuite gagne (K25).
- Trades correspondants : (a) contre le mouvement, stop et cible de 0,15 `ATRj` ; (b) avec le mouvement, stop au point de départ (0,3 `ATRj`), cible 0,3 `ATRj` plus loin.
- Annoncé : (a) retour au départ 52,8 % contre 50,2 % sur la marche aléatoire (S&P 500), 51,7 contre 49,5 (Nasdaq), 51,5 contre 49,8 (Dow), hors échantillon. (b) poursuite 52,4 % à 0,3 `ATRj` contre 50,5 % sur le marché aléatoire (t = 3,4, positif 8 années sur 8) ; 53,9 % à 0,5 `ATRj` ; 51,6 % à 0,2 ; 50,6 % à 0,1, soit le hasard. Brut +0,02 à +0,03R ; net −0,02 à −0,05R avec les coûts du site K ; il faudrait 52,3 à 54,2 % à 0,3 `ATRj` pour être à zéro.
- Échecs connus : T30 ne retrouve la poursuite hors échantillon sur aucun marché à terme ; sur le S&P 500, il trouve plutôt le retour à 0,2 et 0,25 `ATRj` (sur tout l'historique seulement, pas confirmé sur les deux moitiés). Chez K25, aucune des 96 cases nettes n'est significative.
- Coût de test : faible.
- Gain attendu : moyen pour (b), à une condition : que le spread réel soit proche du spread annoncé. Les coûts du site K valent 1,25 à 3 fois les spreads annoncés par Fusion (voir « Comment lire »), le stop est large, donc le coût en R est petit, et le win rate attendu est de 52 à 54 % à 1 pour 1. Faible pour (a).

### H14 — Cassure du canal de Keltner en 5 minutes

- Source : B13 (règle et résultats), B24.
- Signal : barres 5 minutes, calculées en continu avec la nuit ; trades pendant la séance de jour. Canal = EMA20 des clôtures ± 2 × ATR(10). Achat quand une barre clôture au-dessus de la ligne haute alors que la précédente a clôturé dans le canal. Miroir pour la vente. Barres finissant entre 09:35 et 15:30. Entrée à l'ouverture de la minute suivante.
- Sortie : ni stop ni cible. Version MID : première clôture revenue sur la ligne du milieu. Version CL : clôture de la séance.
- À balayer : multiplicateur (1,5 ; 2 ; 2,5) ; EMA (10, 20, 30) ; ATR (10, 14, 20) ; sortie (MID, CL, 30 ou 60 minutes) ; avec ou sans la barre de 09:35 ; ajout d'un stop de sécurité en multiple de l'ATR.
- Annoncé (future Nasdaq, 2020-2026, frais compris) : 5 543 signaux, soit 3,28 par séance. Achat et vente, sortie MID : 2 962 trades (1,85 par séance), net +63,09 $ par trade, 39,8 % de gagnants, PF 1,11, durée médiane 60 minutes. Achat seul, sortie CL : 57,5 % de gagnants, PF 1,12. Encore +39,45 $ par trade à 2,5 fois les frais. Témoin : 100e, 99,2e, 97,0e et 89,8e centiles. Achats et ventes gagnent.
- Échecs connus : test de développement insuffisant (t de 0,54 à 1,12) ; 83 % du gain vient d'après 2023 ; 77 % du gain vient des 10 meilleurs trades, dont un seul jour à +31 119 $ ; la barre de 09:35 fait 42 % du gain ; l'heure de 10:00 perd dans 3 versions sur 4 ; il n'y a pas de stop, et 34 % des trades MID voient une clôture au-delà de la ligne opposée ; win rate de 40 % dans la version principale.
- Coût de test : faible.
- Gain attendu : moyen. Dans cette famille, c'est la seule règle de cassure sur indice qui bat nettement son témoin, avec une fréquence correcte (environ 2 par séance). Mais le win rate est bas et le gain est concentré sur peu de jours.

### H15 — Squeeze en 5 minutes (contrôle négatif) et compression comme prévision de taille

- Sources : T39 (règle et résultats), T20, B14, P2, T16.
- Signal (T39) : barres 5 minutes. Squeeze = les bandes de Bollinger (20 ; 2) sont à l'intérieur du canal de Keltner (20 ; 1,5) pendant au moins 6 barres. Signal = première barre où elles en sortent. Sens = signe du momentum. Fenêtre 09:30-15:00 New York. Sortie 60 minutes après. Ni stop ni cible.
- Hypothèses : (a) négative : le trade perd après frais et ne fait pas mieux qu'un sens tiré au hasard ; (b) de taille : le mouvement absolu des 60 minutes qui suivent la sortie du squeeze n'est pas plus grand qu'après une barre quelconque à la même heure.
- À balayer : durée minimale du squeeze (3, 6, 12 barres) ; sortie (15, 30, 60 minutes) ; unité de temps (1, 5, 15 minutes).
- Annoncé : future Nasdaq, 18,8 ans : 2 282 trades, soit environ un trade tous les deux jours (calcul fait ici) ; −15,55 $ par trade ; 47,1 % de gagnants ; 1 270 tirages à pile ou face sur 5 000 font aussi bien ; les ventes perdent sur les deux périodes ; échec sur 10 autres marchés (T39). Résultats bruts sur 2 ans : PF 1,169 (Nasdaq) et 1,150 (S&P 500) en 5 minutes, 0,922 pour le S&P 500 en 15 minutes (T20). Or en bougies d'une heure : la sortie patiente gagne, mais 97 % du gain vient des années de hausse de l'or (B14). En journalier, le squeeze précède des mouvements deux fois plus petits (P2). En 5 minutes, la longueur de la base ne change pas la taille du mouvement : corrélation −0,0006 (T16).
- Coût de test : faible.
- Gain attendu : faible comme trade. Moyen comme variable de taille : « compression » veut dire « mouvement attendu plus petit », ce qui sert à refuser une cible lointaine.

### H16 — Stretch de Crabel et filtre NR7

- Sources : B7 (règle et résultats), B6 (prémisse du NR7), K33 (CFD), T16 (piège d'exécution), T21.
- Signal (B7) : `stretch` = moyenne sur 10 séances de min(plus haut − ouverture, ouverture − plus bas). À l'ouverture : ordre stop d'achat à `O + stretch` et ordre stop de vente à `O − stretch`. Le premier touché ouvre le trade ; l'autre sert de stop. Sortie à la clôture. Filtre : seulement le lendemain d'un jour NR7 (amplitude la plus petite des 7 derniers jours).
- Hypothèses : (a) sans filtre, le brut est légèrement positif et le net négatif ; (b) le filtre NR7 ne change pas le résultat plus que le hasard ; (c) fait de taille : le lendemain d'un NR7, l'amplitude vaut environ 0,87 fois la moyenne des 20 jours, et les deux côtés du range de la veille cassent deux fois plus souvent (20,7 % contre 10,2 %).
- À balayer : multiple du stretch (0,5 ; 1 ; 1,5 ; 2) ; NR4, NR7, NR10 ; sortie (clôture, 60 ou 120 minutes) ; indice.
- Annoncé (future S&P 500, 2010-2026) : tous les jours : 4 172 trades sur 4 214 séances, 40,8 % de gagnants, brut +13,61 $, net −17,15 $, PF 0,95, entrée médiane à 09:45. Après un NR7 : 640 trades, 44,7 %, net +15,00 $, PF 1,05 ; l'écart avec les autres jours n'est pas significatif (t = 0,87). 44,1 % des trades sont stoppés par l'autre ordre. Achats +42,29 $ brut, ventes −15,12 $. Sur CFD : tous les jours +1,10 pb brut et −1,09 pb net ; après NR7 +2,48 pb brut et +0,28 pb net (t = 0,18) ; sur les indices « l'effet NR7 n'existe pas » (K33).
- Échecs connus : sans les 10 meilleurs trades, aucune version n'est positive ; seuls les achats gagnent (indice qui monte) ; piège d'exécution : compter l'entrée « au niveau » fait passer le PF de 1,342 à 2,73 sur une cassure NR7 (T16), et T21 suppose justement cette exécution.
- Coût de test : faible.
- Gain attendu : faible. À garder pour (c), comme variable « veille étroite », et pour tester le piège d'exécution dans notre chaîne.

### H17 — Première heure large : jour de tendance et sens du reste de la journée

- Sources : T40 (fréquences), T33 (à distance égale, la première heure large casse plus), T34 (les jours de tendance ne dépassent pas le hasard), T35, T10.
- Mesure (T40) : première heure = 09:30-10:30 New York. `L1` = amplitude de la première heure divisée par sa médiane sur les 60 jours précédents. Jour de tendance = la séance clôture dans les 10 % extrêmes de son amplitude, et cette amplitude vaut au moins sa médiane sur 60 jours.
- Trade à tester : à 10:30, si `L1 ≥ 1,5` et si la première heure a clôturé dans ses 20 % extrêmes, entrée dans le sens de la première heure. Stop au milieu de la première heure, ou en multiple d'`ATRj`. Sortie à la clôture ou après une durée fixe.
- À balayer : seuil de `L1` (1,25 ; 1,5 ; 2) ; part extrême (10, 20, 30 %) ; durée de la « première heure » (30, 60, 90 minutes) ; sortie.
- Annoncé (future Nasdaq, 2 156 jours, fréquences seules, aucune règle testée) : 17,8 % de jours de tendance ; 31,5 % après `L1 ≥ 1,5` (426 jours, soit un jour sur cinq) ; 8,5 % après `L1 ≤ 0,75` ; 20,7 % après une clôture de première heure dans ses 20 % extrêmes, 14,6 % au milieu ; 29,6 % quand elle est large et extrême. Les jours de tendance vont dans le sens de la première heure 69 % du temps. À distance égale, le bord d'une première heure large casse plus souvent : 74,8 % contre 63,7 % (T33).
- Échecs connus : les 69 % sont mesurés sur les jours qui se révèlent être des jours de tendance, ce qu'on ne sait qu'après coup. Après une première heure large, environ 2 jours sur 3 ne sont pas des jours de tendance. Les jours de tendance ne sont pas plus fréquents que sur une marche aléatoire de même volatilité : 14,7 % contre 15,4 % sur le S&P 500 (T34). Un détecteur de régime ne prévoit pas les heures suivantes (K15).
- Coût de test : faible.
- Gain attendu : faible comme trade (au plus un par jour, non prouvé). Moyen comme variable de régime après 10:30, surtout pour la taille attendue du reste de la journée (T35).

### H18 — Nombres ronds : ne pas contrer, peut-être suivre, et ne pas mettre son stop juste derrière

- Sources : T26 (trade au contact, 16 marchés), T25 (mesure fine, barres d'une seconde), K7 et K34 (CFD de devises et or), P6 (ordres), B15, T37.
- Mesure (T26) : niveaux ronds les plus proches au-dessus et au-dessous de `O`. Grille principale = celle dont le pas est le plus proche d'un `ATRj` ; grilles plus fines en plus. Premier contact = première minute dont le plus haut et le plus bas encadrent le niveau. Depuis le prix du niveau, lequel arrive en premier : `d` en arrière (retournement) ou `d` au-delà (poursuite) ? `d` = 0,1 `ATRj`. Trade « suivre » : entrée au niveau dans le sens de l'approche, stop `d`, cible `d`. Trade « contrer » : l'inverse.
- Mesure fine (T25) : rebond = le prix recule de `X` avant d'avancer de `X`, avec `X` = 5 % de l'amplitude journalière médiane des 20 jours ; comparer aux prix ordinaires et à des grilles décalées.
- Hypothèses précises : (a) contrer un nombre rond perd partout ; (b) suivre est proche de zéro, et un peu au-dessus sur le Nasdaq et le Dow ; (c) un stop placé un tick derrière un nombre rond est touché plus souvent qu'un stop placé ailleurs ; (d) le franchissement dans le sens de la tendance donne plus que le franchissement contre elle.
- À balayer : grille (pas en points propre à chaque indice) ; `d` (0,05 ; 0,1 ; 0,2 `ATRj`) ; sens d'approche ; heure ; décalage du stop par rapport au nombre rond (−2, +1, +3, +5 ticks).
- Annoncé : PF après frais du trade « contrer » et du trade « suivre » : S&P 500 0,832 et 0,861 ; Nasdaq (100 points) 0,842 et 1,012 ; Nasdaq (500 points) 0,844 et 1,038 ; Dow (500 points) 0,792 et 1,044. Contrer ne dépasse 1 dans aucune case, suivre dans 13 sur 71 (T26). Rebonds en moins aux nombres ronds : −3,6 points aux multiples de 100 du S&P 500, −5,1 aux multiples de 1 000 du Nasdaq ; un tick au-delà d'un multiple de 10 du S&P 500 : 50,4 % de rebonds contre 53,9 % (T25). Devises et or : franchissement dans le sens de la tendance +2,00 pb brut et +0,18 pb net (t = 0,37) ; contrer −2,8 pb net ; conseil de la source : ne pas placer de stop juste derrière un nombre rond (K34).
- Fréquence : le nombre rond le plus proche est touché 74 % des jours s'il est à moins de 0,25 `ATRj` de l'ouverture, 15 % entre 0,5 et 1 `ATRj` (S&P 500, T26). Donc moins d'un trade par jour avec la grille principale ; plus avec des grilles fines, mais l'effet y est plus petit.
- Échecs connus : sur le Micro Nasdaq, rien de mesurable (51,5 % ± 1,6 contre 51,0 %, T37) ; sur CFD d'indices, « ni rebond ni cassure au-delà du placebo » (K7) ; l'effet rétrécit avec les années (environ 4 points en 2018-2022, environ 2 en 2024-2026 sur le S&P 500, T25) ; 13 cases sur 71 au-dessus de 1, c'est peu. La source prend les prix du contrat coté ce jour-là, « le nombre rond que l'écran montrait » (T26) ; un CFD cote un autre prix que le contrat à terme : il faudra vérifier quel nombre rond compte (remarque faite ici).
- Coût de test : faible pour la mesure sur barres 1 minute ; moyen pour la règle des stops (ticks).
- Gain attendu : faible comme trade. Moyen comme règle d'exécution (c) et comme variable.

### H19 — Pivots plancher : suivre la cassure de R1, ne pas contrer

- Sources : T28 (16 marchés), B16 (GBPUSD), T24, K33.
- Mesure (T28) : pivots calculés avec le plus haut, le plus bas et la clôture de la veille (formules en 2.6). Premier contact = première minute dont l'amplitude contient le niveau. Depuis le prix du niveau : `d` en arrière ou `d` au-delà d'abord, avec `d` = 0,2 `ATRj`. Trade : entrée au niveau, stop `d`, cible `d`, fermé à la clôture si rien n'est touché.
- Hypothèses précises : (a) contrer un pivot perd ; (b) suivre la cassure de R1 est légèrement positif sur le S&P 500 et le Nasdaq ; (c) le pivot central est une cible dont la probabilité se lit sur la distance (H4).
- À balayer : `d` (0,1 ; 0,2 ; 0,3 `ATRj`) ; veille = séance de jour ou journée entière ; niveau (pivot central, R1, S1, R2, S2) ; indice.
- Annoncé : retournement au premier contact : R1 46,9 %, pivot central 52,0 %, S1 51,9 % (S&P 500) ; 47,2 %, 49,8 %, 49,0 % (Nasdaq). PF « contrer » et « suivre », moyenne de R1 et S1 après frais : S&P 500 0,84 et 0,94 ; Nasdaq 0,88 et 1,00 ; Dow 0,92 et 0,95. Suivre la cassure de R1 : 1,054 (S&P 500) et 1,015 (Nasdaq). Contrer dépasse 1 dans 2 cases sur 96, suivre dans 16. Premier contact du pivot central 30 minutes après l'ouverture en médiane sur le S&P 500 (T28).
- Échecs connus : sur GBPUSD, les trois règles de pivots perdent après frais et ne font pas mieux que le témoin (B16) ; les niveaux célèbres ne se distinguent pas d'un niveau aléatoire à la même distance (K33) ; un PF de 1,05 est très petit, et l'écart entre R1 et S1 peut venir de la hausse des indices (les sources le disent pour les niveaux : T27, K3).
- Coût de test : faible. À faire avec H4 : ce sont les mêmes calculs.
- Gain attendu : faible.

### H20 — Retour dans la zone de valeur de la veille (« règle des 80 % »)

- Sources : B17 (règle et résultats), T32 (mesure sur 16 marchés, sans volume), P18 (variante annoncée, non vérifiée), B28, T7.
- Zone de valeur sans volume (T32) : pour la séance de jour de la veille, compter le temps passé à chaque prix sur les barres 1 minute. `POC` = prix le plus fréquenté. Zone de valeur = bande autour du `POC` qui contient 70 % du temps ; ses bords sont `VAH` (haut) et `VAL` (bas).
- Signal (B17) : la séance ouvre au-dessus de `VAH` (vente, cible `VAL`) ou sous `VAL` (achat, cible `VAH`), puis deux périodes de 30 minutes de suite clôturent dans la zone. Entrée ensuite. Stop 1 tick au-delà du plus haut (ou plus bas) de séance fait avant l'entrée. Sortie : bord opposé, stop ou clôture.
- Variante P18 : ouverture dans la zone de valeur, cible `POC`, stop au-delà du bord.
- À balayer : une ou deux périodes ; « clôturent dedans » ou « passent dedans » ; cible (bord opposé, `POC`, moitié) ; ventes seules ou achats seuls ; zone à 60, 70 ou 80 %.
- Annoncé : B17 (future S&P 500, 2020-2026) : 270 trades, soit moins d'un par semaine ; net +100,86 $ ; 61,9 % de gagnants ; PF 1,32 ; 99,4e centile du témoin. T32 : bord opposé atteint dans 50,0 % des cas (788 sur 1 576) ; compté après la fin du signal, 45,9 % contre 41,9 % pour un prix aussi loin dans l'autre sens, écart présent sur le seul S&P 500 parmi 16 marchés ; version « deux clôtures dedans » 58,0 %. P18 : PF 2,37 et 59,0 % de gagnants sur 2 874 trades.
- Échecs connus : test de développement échoué (t de 0,19 à 1,43) ; les achats perdent dans les 3 versions ; 90 à 93 % du gain vient des 10 meilleurs trades ; la version calculée au volume ne fait que PF 1,04 (B17). Le win rate de 62 % est à peu près celui du hasard : stop médian de 25,75 points pour une cible médiane de 16,00 points, soit environ 62 % attendus sans aucun avantage (calcul fait ici sur les médianes, avec la formule de K17). P18 n'est pas vérifiable et se contredit (voir 2.6). Contrer une percée du `POC` perd (B28).
- Coût de test : moyen (profil de temps par prix).
- Gain attendu : faible à moyen. Deux sources indépendantes voient un petit écart sur le S&P 500. Mais la règle est rare et ne gagne qu'à la vente.

### H21 — Premier croisement de l'EMA9 et du VWAP dans la journée

- Source : K10.
- Signal : bougies de 5 minutes de la séance de jour. VWAP de séance calculé avec l'activité de ticks du flux CFD. Au premier croisement du jour entre l'EMA9 des clôtures et le VWAP, entrée dans le sens du croisement. Sortie à la clôture. Un trade par jour.
- À balayer : unité de temps (1, 5, 15 minutes) ; EMA (5, 9, 20) ; sortie (clôture, 60 ou 120 minutes, croisement inverse) ; filtre de volatilité connu la veille.
- Annoncé (CFD Nasdaq, S&P 500, Dow, DAX, 2015-2022) : brut +3,86 pb par jour (t = 3,22) ; net +1,35 pb (t = 1,12) pour environ 2,54 pb de coût. Un sens tiré au hasard donne −2,49 pb, et aucun des 2 000 tirages ne fait aussi bien. Le VWAP bat « l'ouverture du jour » comme repère de +4,34 pb par jour (t = 2,34). Nasdaq +3,85 pb net (t = 1,8) ; DAX −0,15.
- Échecs connus : net positif seulement en 2015, 2018 et 2020, des années agitées. Le filtre « VIX au-dessus de 20 » n'est pas confirmé en période cachée, parce que le marché aléatoire et « toujours acheteur » y font autant (+9,06 pb). Trader chaque croisement perd : en 1 minute, −5,20 à −12,24 pb net par jour pour 5,1 à 6,4 trades par jour.
- Avec le spread Fusion : le coût du site K est plus haut que le spread annoncé par Fusion (voir « Comment lire »). C'est donc un cas « tué par les frais » à re-mesurer.
- Coût de test : faible.
- Gain attendu : faible pour le score (un trade par jour, win rate non donné). Moyen comme variable de sens du jour : côté du VWAP et sens du premier croisement.

### H22 — Prévoir la taille du mouvement pour régler le stop, la cible et la « porte de coût »

- Sources : K14 (2 heures suivantes, confirmé en période cachée), T35 (amplitude du jour), T40, B1 et B12 (coût en R).
- Modèle (K14) : amplitude prévue des 2 heures suivantes = normale de l'heure × (activité 2 h)^0,30 × (activité 6 h)^0,24 × 1,006. Normale de l'heure = médiane de l'amplitude de la même fenêtre de 2 heures sur les 20 derniers jours valides. Activité = amplitude des 2 (ou 6) dernières heures divisée par sa propre normale.
- Modèle du jour (T35) : régression de l'amplitude du jour, en logarithmes, sur la moyenne des 20 dernières séances, l'amplitude de la veille, l'amplitude de la nuit, le gap, puis l'amplitude de la première heure.
- Hypothèses précises : (a) nous retrouvons l'ordre de grandeur des erreurs : environ 40 % pour le modèle, 47 % pour l'heure seule, 65 % pour l'ATR journalier ; (b) la même forme de modèle marche aux horizons de 5, 15 et 30 minutes (non testés par la source) ; (c) « porte de coût » : en écartant les moments où `spread / amplitude prévue sur l'horizon du trade` est élevé, le gain net moyen de n'importe quelle règle de cette liste monte ; (d) un stop et une cible donnés en multiples de l'amplitude prévue font mieux que des points fixes.
- Annoncé : erreur moyenne 40,1 % en recherche et 39,5 % en période cachée ; 80 % des cas entre 0,59 et 1,74 fois la prévision ; par marché en période cachée : DAX 39,6 contre 45,9 pour l'heure seule ; Nasdaq 40,2 contre 47,9 ; S&P 500 41,2 contre 51,0 ; Dow 40,0 contre 47,0. Prévision à 1 heure : 39,4 % contre 46,3 % pour l'heure seule. Leçon de la source : si le marché a été deux fois plus actif que d'habitude pendant les 2 dernières heures, il faut attendre environ 20 % de plus, pas le double (K14). Amplitude du jour sur le S&P 500 : 20 % expliqués par la moyenne des 20 séances, 29 % avec la veille, 34 % avec la nuit, 51 % après la première heure ; le gap n'ajoute rien (T35).
- Échecs connus : cela ne dit rien du sens. Le régime tendance ou range n'a pas de mémoire (K15). L'ATR propre du marché ne prévoit pas les jours de tendance (K13).
- Coût de test : faible.
- Gain attendu : élevé pour l'IA et pour la gestion des trades : c'est le résultat positif le plus solide de la famille, confirmé sur une période cachée (K14) et retrouvé hors échantillon par une autre source (T35). Nul comme signal de direction.

### H23 — Range asiatique : première cassure, surtout sur le GER40

- Sources : T42 (course entre deux cibles ; test avec frais sur devises et or), T43 (Londres), K27 (indices d'Asie), P1, T4.
- Signal (T42) : range asiatique = plus haut et plus bas de 00:00 à 06:59 UTC. Cassure = première barre de 15 minutes qui traverse un côté entre 07:00 et 20:45 UTC. Course : « continuation » si le prix va une hauteur de range au-delà du côté cassé ; « retournement » s'il atteint d'abord le côté opposé. Définition voisine (T43) : range de 20:00 à 00:00 New York ; balayage = première bougie de Londres (02:00-05:00 New York) au-delà d'un côté ; jours déjà cassés entre 00:00 et 02:00 écartés.
- Hypothèses précises : (a) sur le GER40, la continuation est plus fréquente que le retournement ; (b) sur les indices américains, c'est pile ou face ; (c) un range étroit rend le trade « suivre » meilleur ; (d) contrer la cassure coûte beaucoup plus cher en R que la suivre.
- À balayer : heures du range ; unité de temps (1, 5, 15 minutes) ; cible (une hauteur, une demi-hauteur) ; largeur du range rapportée à `ATRj` ; indice.
- Annoncé : GER40 : 53,7 % de continuations contre 46,3 % de retournements sur 931 jours décidés (z = −2,26) ; US30 51,6 % de retournements, US500 50,5 %, US100 50,4 % (T42, prix bid, sans frais). Devises et or, spread payé : suivre +0,029R (t = 3,9), contrer −0,193R ; coût 0,037R pour suivre et 0,201R pour contrer ; range étroit +0,054R contre +0,024R pour un range large ; +0,048R de 2010 à 2017, +0,013R depuis 2018 ; −0,008R à deux fois le spread (T42). 13 marchés : autre côté d'abord 41,1 %, extension 44,7 % ; vendre le balayage −0,01R ± 0,02 avant frais (T43).
- Échecs connus : les deux sources se contredisent sur le DAX (T43 : autre côté d'abord 52,4 %, extension 35,9 %, mais sur 103 balayages depuis 2025). Le z de 2,26 ne suffit pas une fois corrigé pour 22 instruments (seuil 3,05). L'effet avec frais faiblit avec les années et aucun indice n'est dans ce test. Cassures de nuit sur AUS200, HK50 et JP225 : 18 configurations perdantes sur ticks réels (K27). Le modèle « accumulation, manipulation, distribution » complet ne donne que 6 trades en 4 ans (P1). Spread plus large hors séance.
- Coût de test : faible à moyen.
- Gain attendu : faible. À regarder surtout si l'indice retenu est le GER40, dont les niveaux partent pendant la matinée de Francfort (T4).

### H24 — Le modèle d'IA fait-il mieux que la géométrie ?

- Sources : K17 (formule du hasard), T37 (vérification avec 39 886 entrées au hasard par réglage), T1 (cinq signaux n'ajoutent pas 2 points à la distance), K14 et T35 (la taille se prévoit), K15 et K16 (le sens presque pas), K23 (somme par jour).
- Hypothèse : pour une occasion avec un stop `S` et une cible `T`, la probabilité de gain donnée par le modèle bat, sur une période cachée, la référence `S / (S + T)` corrigée du spread. Seuil proposé d'après T1 : au moins 2 points de win rate de mieux, à nombre de trades égal.
- Variables : celles de la section 5.
- Mesures : probabilité annoncée contre fréquence observée, par tranche ; gain net des trades gardés contre gain net de tous les trades ; somme par jour ; et le même test sur un marché aléatoire, où le modèle ne doit rien trouver.
- Annoncé : aucune source lue ne teste un modèle d'IA sur cette famille. Les sources disent que l'information de direction est petite (+0,024R par trade pour 0,140R de frais, K16) et que la taille se prévoit (K14).
- Échecs connus : tout filtre monte la moyenne par trade ; ce qui compte est la somme par jour (K23). 86 filtres essayés, 6 passent en recherche, aucun n'est confirmé (K16). 380 variantes : les meilleures d'avant 2023 perdent ensuite (T12). 472 conditions préalables essayées sur des cassures suivies d'un retest : aucune n'atteint t = 2 après frais (K8).
- Coût de test : élevé.
- Gain attendu : moyen. Le modèle peut surtout apprendre à refuser les trades trop chers en R et à choisir la cible. L'espoir d'un gain de direction est faible.

### Ordre de test conseillé

1. **Vérifier la chaîne de calcul avant toute règle.** Entrées au hasard (K17, T37) et marché aléatoire (K16, K30) : la chaîne doit perdre exactement le spread. Puis les contrôles négatifs H5, H10 et H11 : on doit retrouver un brut à peu près nul.
2. **Mesures de contexte**, peu coûteuses, utiles à toutes les règles et au modèle : H4 (table des distances), H22 (taille prévue et porte de coût), H13 (retour ou poursuite selon la taille du mouvement).
3. **Candidats à gain** : H14 (canal de Keltner), H1 (rejet du niveau de la veille à l'ouverture), H13 b (poursuite après 0,3 `ATRj`), H12 (retest du milieu sur US500), H20 (zone de valeur), H21 (premier croisement EMA9-VWAP).
4. **Variables et filtres** : H7 (bougie d'échec), H8 (position de la clôture), H9 (côtés déjà cassés), H17 (première heure), H18 (nombres ronds et placement des stops), H19 (pivots), H15 et H16 (compression comme prévision de taille).
5. **Hors séance et sur ticks** : H2 (nuit), H3 (premier contact), H23 (range asiatique), H6 (reprise du niveau).
6. **H24 en dernier**, quand les occasions et les variables sont mesurées.

Ce que la famille ne donne pas : aucune source ne montre une règle à beaucoup de trades par jour et à win rate élevé qui gagne après frais. Les règles fréquentes (H11 : 12,9 trades par séance) ont un brut nul. Les règles à win rate élevé (H1, H5, H20) ont une cible plus proche que le stop. Les règles qui battent leur témoin (H1, H14, H20) sont rares ou gagnent moins d'une fois sur deux.

---

## 4) Échecs et pièges documentés

Quatre parties : les idées de la famille qui échouent (4.1) ; les erreurs de mesure que les sources ont faites ou trouvées (4.2) ; les pièges propres au CFD et à MetaTrader (4.3) ; les chiffres qui ne veulent pas dire ce qu'on croit (4.4). Les lignes de 4.2 et 4.3 sont à transformer en contrôles automatiques de notre chaîne de test.

### 4.1 Les idées de la famille qui échouent, et pourquoi

- **Contrer un balayage ou une cassure.** Le stop est serré, donc le spread pèse lourd : 0,201R pour contrer la cassure du range asiatique, contre 0,037R pour la suivre (T42) ; 0,39 à 0,54R de coût médian avec des stops très serrés sur des cassures de canal (K4) ; stop médian de 6,75 points de Nasdaq (B1). Sans attendre de confirmation, le trade fait pire que pile ou face : 40,87 % de gagnants à 1 pour 1 (T3), −0,23R (T41).
- **Les confirmations « smart money »** (cassure de structure, changement de caractère, fair value gap, order block). Elles ne trient rien : la cassure de structure à 1 minute suit 99,6 % des balayages ; une seule combinaison gagne sur 263 avec les vrais niveaux, et jusqu'à 28 avec de faux niveaux (T41). 3 308 règles au niveau du marché aléatoire (K8). 240 règles de liquidité, aucune survivante (T44).
- **Acheter le repli.** Brut nul ou négatif sur les moyennes mobiles, le VWAP, le TWAP et les niveaux de Fibonacci (B8, B9, B11, B12, B25, T15, T17, T29, K1, K9, K28). Raisons données : « le repli est souvent déjà la fin de la tendance » (K1) ; aucun niveau n'arrête les replis (T29).
- **« La compression annonce l'explosion ».** C'est l'inverse : le marché est plus calme après un NR7 ou un squeeze (B6, T16, P2). Le filtre « range serré » échoue en période cachée (K16), sur l'or (K27), sur les indices (K33) et sur le Nasdaq (T21, T39).
- **Les niveaux « aimants » ou « murs ».** Un vrai niveau n'est ni touché plus souvent (T27, K2, K7, T37) ni mieux défendu (T6, K6, T41) qu'un faux niveau à la même distance. Contrer un nombre rond ou un pivot perd presque partout : aucune case au-dessus de 1 pour les nombres ronds, 2 sur 96 pour les pivots (T26, T28 ; même sens chez B15, B16, K7).
- **Les figures chartistes.** Cible atteinte avant le stop 46,5 % du temps, contre 46,8 % pour une marche aléatoire (K22). Drapeaux : 13,0 % contre 20,3 % attendus (K22) ; objectif « hauteur du mât » atteint 12,5 à 12,7 % du temps (B10).
- **Prévoir le régime ou le jour de tendance.** Le régime tendance ou range n'a pas de mémoire (K15). Les jours de tendance ne sont pas plus fréquents que sur une marche aléatoire (T34). Même dans le meilleur régime de volatilité, 86 % des jours ne sont pas des jours de tendance (K13).
- **Trader tous les signaux d'un indicateur.** Chaque croisement EMA9-VWAP en 1 minute : −5,20 à −12,24 pb net par jour (K10). 12,9 replis par séance : brut nul, net −16,43 $ par trade (B12). Au-delà de 185 trades par an, les frais prennent 122 % du gain brut (B21).
- **Réessayer le même jour.** La deuxième cassure d'un même range est négative dans les 8 cases (K12, ancienne chaîne). Les re-entrées de Turtle Soup perdent 71 $ par trade, alors que les premiers trades gagnent 50 $ (B5).
- **Compter sur la gestion du trade.** 3 780 politiques (stop initial, pyramidage, stop suiveur, re-entrée) : 92 à 98 % sont négatives et aucune n'est significative ; sur un marché aléatoire, elles finissent à moins les frais. Le stop initial de 0,1 ATR est le plus cher : −0,371R (K25).
- **Suivre une accélération.** −10,05 pb net à 30 minutes ; la contrer gagne en recherche et perd en période cachée (K19).
- **Inverser une règle perdante.** 0 version sur 537 passe les six portes : « inverser retourne le résultat, pas les frais » (B30).
- **Copier sur un autre marché.** Une règle qui marche sur un marché ne se transporte pas mieux que le hasard (B31). Trader l'indice « en retard » sur un autre perd dans 10 cases sur 10 (T1). L'avance d'un marché sur un autre existe, mais vaut au plus 0,58 fois le coût (K24).

### 4.2 Pièges de backtest relevés dans les sources

| Piège | Ce que la source a vu | Contrôle pour notre chaîne |
|---|---|---|
| Entrée comptée « au niveau » alors que le prix a sauté par-dessus | Cassure après NR7 : PF 2,73 au niveau, 1,342 en exécutant au pire du niveau et de l'ouverture ; 74 % du gain venait de séances ouvrant déjà au-delà du niveau (T16). Même erreur dans l'ancienne chaîne du site K (K16) et dans T21 | Ordre stop exécuté au pire du niveau et du premier prix disponible |
| Exécution dans la bougie du signal | Repli EMA9/20 : 50,1 % de gagnants et PF 1,821 ; avec l'entrée à l'ouverture de la bougie suivante, 32,8 % et PF 0,878 (T15). Reprise de niveau : 30 % de gain en moins à l'ouverture de la minute suivante (T11) | Signal sur une barre fermée, entrée à l'ouverture suivante |
| Confirmation tardive, exécution anticipée | La cassure n'est validée que par une bougie plus tardive, mais l'entrée est comptée au niveau : dans 39 à 40 % des trades le niveau était déjà cassé. +0,60R, qui tombe à +0,01R sans cette erreur (K30) | L'entrée ne peut pas précéder l'instant où toutes les conditions sont connues |
| Barre qui contient le stop et la cible | 1,4 % des trades en bougies d'une heure ; les compter comme gains fait passer le résultat de −37,90 $ à −24,85 $ par trade (T15). 8 % des trades avec un stop de 5 points et une cible de 10 points en barres 1 minute (T37) | Compter une perte, ou descendre aux ticks |
| Bougies presque aussi grandes que le stop | Une simulation de ce genre a « sorti de rien » +0,16R (K17) | Stop nettement plus grand qu'une barre typique, sinon ticks |
| Stop suiveur qui connaît l'ordre des prix dans la bougie | Une des 3 erreurs, toutes favorables, de l'ancienne chaîne du site K (K16). Le stop suiveur bat la cible fixe partout, même sur un marché aléatoire : effet mécanique (K15) | Stop suiveur mis à jour à la clôture de la barre, ou sur ticks |
| Ne compter que les trades « décidés » | Nasdaq, stop 40 et cible 200 : 6,6 % de gagnants au lieu de 16,7 % ; stop 80 et cible 40 : 71,7 % au lieu de 66,7 % (K17) | Tout trade est fermé à l'heure limite et compté |
| Chaîne de calcul qui gagne sur un marché sans direction | Ancienne chaîne du site K : +0,60R sur le vrai marché, +0,51R sur le marché aléatoire, pour −0,14R attendus (K30). Chaîne corrigée : 24 règles sur 25 négatives (K16). Un verdict retiré (E14) | Passer chaque règle sur un marché aléatoire : elle doit y perdre ses frais, ni plus ni moins |
| Témoin ou mesure mal construits | Copies au hasard qui fusionnaient des trades et payaient moins de frais que la règle : corrigé le 6 oct. 2026 (T44). Chronométrer le résultat depuis le niveau, au lieu du prix de fin de fenêtre, faisait croire à un effet de 18 points (T41, corrigé avant lecture des résultats) | Le témoin a le même nombre de trades, les mêmes durées et les mêmes frais que la règle |
| Sélection après coup | Comparer la règle à une entrée à 09:31 le même jour donne +62,64 pb (t = 4,23) : faux, car les jours de signal sont par construction des jours où le prix a d'abord baissé ; le bon témoin est une minute au hasard le même jour (K31). Mesure faite sur la bougie qui casse elle-même (T9). « 69 % dans le sens de la première heure », mais sur des jours reconnus après coup (T40) | Le témoin subit les mêmes conditions que la règle ; rien de ce qui est connu après l'entrée ne sert à trier |
| Horizon qui grandit avec la base | Mesurer le mouvement sur une durée proportionnelle à la longueur de la base fabrique un lien (+0,978 point à 72 bougies) ; sur un horizon fixe, rien (T16) | Horizon fixe pour comparer des groupes |
| Données fausses | Fichier contenant un autre indice pendant 3,5 ans (B11) ; horodatage décalé d'une heure pendant des années (B15) ; bougies journalières gratuites dont clôture et extrêmes ne viennent pas de la même fenêtre : t de 12 à 17 fantômes (K18) ; bid seul autour de 17:00 New York (K26) | Contrôles de données de l'étape 1 |
| Marchés corrélés comptés comme des confirmations | 17 marchés sur 19 penchent du même côté, mais les indices sont corrélés à 0,93 et 0,94 (T6). z = −2,26 pour un instrument parmi 22 : insuffisant (T42). « Les indices actions partagent leurs jours » : un test par marché, jamais regroupés (T30) | Un test par marché ; corriger pour le nombre de tests |
| Gain porté par quelques trades | 77 % du gain dans 10 trades, dont un jour à +31 119 $ (B13) ; 90 à 93 % (B17) ; 10 meilleurs trades +76 149 $, les 417 autres −76 310 $ (B5) ; 412 trades sur 14 229 font plus de 5R (T2) ; deux années font plus que le total (T12) | Toujours donner le résultat sans les 10 meilleurs trades, et par année |
| Indice qui monte | Seuls les achats gagnent (B5, B7). 9,8 % des tirages de jours ordinaires battent le NR7 : « règle à biais long dans un indice qui monte » (T16). Acheter sans signal dans les mêmes fenêtres fait aussi bien : +5,44 pb (K8) | Achats et ventes séparés ; témoin « même sens, autre instant » |
| Moyenne par trade au lieu de somme par jour | Tout filtre monte la moyenne par trade ; hors échantillon, la somme reste à 932 R par an avec ou sans filtre (K23) | Juger un filtre sur la somme par jour |
| Pic sans plateau | Drapeau haussier sur le DAX : +13,0 pb net, t = 3,56, positif 8 années sur 8 ; mais les réglages voisins sont nuls et le marché aléatoire donne +10,0 pb au premier tirage (K22). Prix dans le dixième haut ou bas du range du jour à 12:00 New York : +6,3 pb net jusqu'à la clôture (t = 2,21), mais la même règle est négative aux heures suivantes (K7) | Regarder les réglages voisins avant de croire un réglage |
| Beaucoup d'essais | p de 0,026 à 0,106 pour la meilleure règle prise seule, 0,530 à 0,764 après correction (P13) ; 54 résultats à p < 0,05 pour 51 attendus par hasard (K33) ; 86 filtres, 6 passent, aucun confirmé (K16) ; 380 variantes, les meilleures d'avant 2023 perdent ensuite (T12) ; 20 241 combinaisons, aucune ne tient (T31) | Compter tous les essais ; période cachée ouverte une seule fois |
| Période cachée déjà usée | Le site B le dit lui-même : sa période cachée a « déjà servi » à d'autres tests (B3, B4, B6, B16, B19, B26) | Une période cachée ne sert qu'une fois |
| Ordre limite servi au simple toucher | EURUSD : au premier toucher, brut −0,49 pip et 48,8 % de gagnants ; en exigeant que le prix traverse d'un pip, −1,42 pip et 46,4 % (B15) | Un ordre limite n'est servi que si le prix traverse le niveau |
| Résultats sans frais | Résultats bruts (T18, T19, T20) ; fréquences sans frais (T3, T4, T7, T43) ; articles sans spread (P10, P11) ou sans aucun frais (P13) | Toujours le spread réel de l'instant |

### 4.3 Pièges propres au CFD et à MetaTrader

- **Les barres sont tracées au bid.** Le stop d'un achat se déclenche sur le bid, celui d'une vente sur l'ask ; un ordre d'achat (limite ou stop) s'exécute sur l'ask, un ordre de vente sur le bid (E19 : extraits concordants de quatre sites, à confirmer sur la plateforme). Un test fait sur le bid seul ne voit ni le prix d'entrée des achats ni le prix de sortie des ventes. T3 et la partie (b) de T42 sont dans ce cas.
- **Autour de 17:00 à New York**, le spread s'élargit : sur des données bid seules, le bid baisse puis remonte, ce qui fabrique de faux signaux (t = −13). Règle de la source : tout signal avec une jambe entre 16:45 et 18:30 New York est suspect (K26).
- **Hors de la séance de jour, le coût monte.** Le site K compte 2,5 fois plus (K7 ; soit 6,25 points de Nasdaq chez K21). Un exemple montre un spread de CFD passant de 37,30 à 63,18 à la réouverture (E19, extrait). Sur les indices d'Asie en ticks réels, le spread seul coûte 0,038 à 0,077R par trade (K27). Les fenêtres horaires les plus marquées des indices sont hors de la séance de jour (avant l'ouverture, fixing de clôture, réouverture après la pause en Asie) et sont négatives après frais (K26).
- **Le spread se paie en R.** 0,294R pour un stop de moins de 5 points de Nasdaq (B12) ; −0,371R net par trade avec un stop de 0,1 ATR (K25) ; 59,5 % de gagnants nécessaires avec un stop et une cible de 5 points (T37). Le même coût pèse plus quand le marché bouge peu : 1,3 à 2,6 % du range médian du jour de 2010 à 2017, 0,7 à 0,8 % en 2018-2019 (B1).
- **Stops évidents.** Ne pas placer un stop un tick derrière un nombre rond, ni juste derrière l'extrême du jour ou de la veille : c'est là que les stops des autres sont exécutés (T25, K2, K34, P6, T41).
- **Le CFD n'est pas le contrat à terme.** Presque toutes les mesures viennent de futures. Le prix d'un CFD est décalé par rapport au contrat : le nombre rond « que l'écran montrait » (T26) n'est pas le même, et les plus hauts et plus bas de nuit dépendent des heures de cotation du courtier (remarque faite ici). À vérifier à l'étape 2.
- **Pas de volume réel.** Le VWAP de K10 est calculé avec l'activité de ticks du flux CFD. La zone de valeur de T32 est calculée avec le temps passé à chaque prix. Le choix compte : la règle des 80 % donne PF 1,32 avec le profil de temps et 1,04 avec le profil de volume (B17).
- **Mesures impossibles avec nos données** : celles qui demandent le carnet d'ordres (T38, P3, K2 sur 40 jours) ou le volume de chaque seconde (T41).

### 4.4 Ce que les chiffres ne veulent pas dire

- **« Win rate élevé »** veut dire « cible proche ». Le hasard donne `stop / (stop + cible)` (K17). Exemples : 71,4 % de gagnants et une perte (B18) ; 65,5 % de gagnants pour environ 68 % attendus par le hasard (B3, calcul fait ici) ; 54 à 59 % de gagnants et −0,68 à −0,89R net (K4). Une cible ajoutée monte le win rate dans tous les cas et baisse le résultat dans 86 % des cas (B22).
- **« 80 % des cassures échouent »** : 80,3 % sur le vrai marché, 80,3 à 80,4 % sur un marché aléatoire (K9).
- **« Le prix va chercher la liquidité »** : le niveau le plus proche part en premier 78 % du temps parce qu'il est plus près (T4 ; même logique chez T1 et T7) ; un faux niveau à la même distance fait pareil (K2, T27).
- **« 94 % des jours cassent le range de nuit »** : c'est une fréquence, pas un trade. Après la cassure, c'est pile ou face (T7, T8, T4, K32).
- **« Les retournements se font aux niveaux »** : un marché aléatoire en montre autant, parce que le prix passe plus de temps près de ces niveaux ; par visite, il y en a un peu moins au vrai niveau (K6).
- **« Moins de continuation » n'est pas « retournement »** : après une bougie d'échec, un nouvel extrême suit encore plus d'une fois sur deux (P16).
- **« Battre la marche aléatoire » n'est pas « battre pile ou face »** (T30). **« Significatif » n'est pas « rentable »** : +0,89 pb avec t = 4,0, mais sous les frais (K7) ; +0,024R avec t = 2,3, pour 0,140R de frais (K16) ; des rebonds plus fréquents aux niveaux publiés, sans aucun test de rentabilité (P14).
- **Annonces de vendeurs** : chiffres « modélisés » (T14), stratégie privée (T41), résultats bruts sans frais (T18, T19, T20), prépublication à PF 2,37 qui se contredit (P18). Aucun n'est repris comme attente.
- **« Tué par les frais » chez K** : les coûts du site K valent 1,25 à 3 fois les spreads annoncés par Fusion ; ces verdicts sont à re-mesurer. Mais « perd avant frais » et « ne bat pas le témoin » restent vrais quel que soit le spread.
- **132 documents ne sont pas 132 preuves** : 77 viennent de trois sites, chacun avec une seule équipe et un seul jeu de données.

---

## 5) Variables utiles pour le modèle d'IA (features)

Toutes se calculent sur des barres 1 minute bid et ask. `O`, `ATRj`, `PDH`, `PDL`, `PDC`, `PDM`, `ONH`, `ONL` sont définis dans les conventions de la section 3. Une variable ne doit utiliser que ce qui est connu au moment de la décision. Aucune n'est prouvée utile sur nos données : c'est une liste à mesurer. Les groupes sont rangés du plus solide au plus fragile d'après les sources. Les noms sont des propositions.

### 5.1 Coût et géométrie du trade

| Variable | Calcul | Sources | Ce que disent les sources |
|---|---|---|---|
| `cout_R` | spread du moment / distance entre l'entrée et le stop | B12, K25, K4, T37 | 0,294R sous 5 points de Nasdaq, 0,026R au-dessus de 20 points. En scalping, c'est ce qui décide |
| `wr_hasard` | stop / (stop + cible) | K17, T37 | Le win rate sans aucun avantage. Vérifié sur 39 886 entrées au hasard par réglage |
| `wr_equilibre` | (1 + `cout_R`) / (1 + cible en R) | B23 | Le win rate à dépasser pour gagner |
| `spread_rel` | spread du moment / spread médian à la même heure sur 20 jours (proposition faite ici) | K7, K26, E19 | Le coût monte hors séance et autour de 17:00 New York |
| `cout_sur_taille` | spread / amplitude prévue sur l'horizon du trade (voir 5.2) | K14, B1, B21 | Le même coût pèse plus quand le marché bouge peu. C'est la « porte de coût » de H22 |

### 5.2 Taille attendue du mouvement (ce qui se prévoit le mieux)

| Variable | Calcul | Sources | Ce que disent les sources |
|---|---|---|---|
| `norm_heure` | médiane, sur les 20 derniers jours, de l'amplitude de la même fenêtre horaire | K14 | L'heure seule se trompe de 47,0 %, contre 65,1 % pour l'ATR journalier |
| `act_2h`, `act_6h` | amplitude des 2 (ou 6) dernières heures / sa propre normale | K14 | Exposants 0,30 et 0,24 dans le modèle ; erreur 40,1 %, et 39,5 % en période cachée |
| `amp_prevue` | `norm_heure` × `act_2h`^0,30 × `act_6h`^0,24, à recaler pour 5, 15 et 30 minutes | K14 | 80 % des cas entre 0,59 et 1,74 fois la prévision. Testé à 2 heures et à 1 heure, pas en dessous |
| `amp_veille`, `amp_nuit`, `gap` | chacun divisé par `ATRj` | T35 | Part expliquée de l'amplitude du jour sur le S&P 500 : 20 % avec la moyenne des 20 séances, 29 % avec la veille, 34 % avec la nuit. Le gap n'ajoute rien |
| `L1` | amplitude de la première heure / sa médiane sur 60 jours | T40, T35 | 31,5 % de jours de tendance si `L1 ≥ 1,5`, 8,5 % si `L1 ≤ 0,75`. 51 % de l'amplitude du jour expliquée après la première heure |
| `veille_etroite` | 1 si l'amplitude de la veille est la plus petite des 7 derniers jours (NR7) ; variante NR4 | B6, T16 | Amplitude du lendemain : 0,87 fois la normale. Les deux côtés du range de la veille cassent 20,7 % des jours, contre 10,2 % |
| `squeeze`, `duree_squeeze` | bandes de Bollinger (20 ; 2) à l'intérieur du canal de Keltner (20 ; 1,5) ; nombre de barres | T39, P2, T16 | Variable de taille (mouvement plus petit), pas de sens. La longueur de la base ne change rien (corrélation −0,0006) |

### 5.3 Niveaux : distance, âge, contact

| Variable | Calcul | Sources | Ce que disent les sources |
|---|---|---|---|
| `d_N` | (N − prix) / `ATRj` pour chaque niveau N : `PDH`, `PDL`, `PDC`, `PDM`, `ONH`, `ONL`, pivot central, R1, S1, `VAH`, `VAL`, `POC`, haut et bas de la première heure, d'Asie, de Londres, nombre rond le plus proche. Aussi depuis l'ouverture : (N − O) / `ATRj` | T28, T26, T27 | La distance décide de la probabilité de contact : 80 %, 47 %, 24 %, 7 % selon la tranche. Le type de niveau ne change presque rien |
| `ratio_proche_loin` | distance au niveau le plus proche / distance au niveau opposé | T1 | Le plus proche part en premier 92 %, 79 %, 66 % ou 55 % du temps selon le rapport |
| `pos_ouv_veille`, `pos_ouv_nuit` | (O − bas) / (haut − bas) du range de la veille, puis du range de nuit | T4, T5, T7 | Ouverture au-dessus du milieu de la nuit : le haut casse en premier 76,2 % du temps |
| `age_niveau` | nombre de jours depuis la formation du niveau | T41 | Écart de traversée au premier contact : +6,4 points le jour même, −0,2 après 20 jours |
| `premier_contact`, `nb_contacts` | 1 si le niveau n'a pas encore été touché ; sinon nombre de contacts | T41, K3, K1, P4 | L'effet de T41 est mesuré au premier contact. Sur CFD d'indices, le nombre de contacts ne change rien (K3, K1) |
| `type_niveau`, `cote` | veille, nuit, Asie, Londres, semaine, pivot, rond ; haut ou bas | T27, T41 | Sur les indices actions, le plus bas de la veille est touché environ 3 points plus souvent que son miroir (T27) |
| `min_seance`, `non_touche_4h` | minutes depuis l'ouverture ; 1 si le niveau n'a pas été touché après 4 heures | T28, T7 | R1 du S&P 500 : 11 % de contacts quand il n'a pas été touché après 4 heures, contre 45 % sur la séance entière |
| `cotes_casses` | nombre de côtés déjà cassés aujourd'hui (0, 1 ou 2) pour la nuit, la veille, la première heure, le range asiatique | T4, T7, K12, K20, B6 | Après la prise d'un côté de la veille, l'autre ne l'est que 13 % des jours (T4). La deuxième cassure perd (K12). Les cassures tardives après un aller-retour seraient meilleures (K20, non prouvé) |
| `dist_rond`, `stop_derriere_rond` | distance au nombre rond le plus proche, en points et en `ATRj` ; 1 si le stop prévu tombe à quelques ticks derrière un nombre rond ou derrière l'extrême du jour | T25, T26, K34, P6, K2 | Moins de rebonds aux nombres ronds : −1,5 à −5,1 points. Un tick derrière : 50,4 % de rebonds contre 53,9 % |
| `autre_indice` | 1 si un indice lié a déjà pris son niveau équivalent | T1 | +28 à +47 points de fréquence dans les 2 heures. Mais le trade perd dans 10 cases sur 10 |

### 5.4 Mouvement en cours et forme des bougies

| Variable | Calcul | Sources | Ce que disent les sources |
|---|---|---|---|
| `taille_mvt` | distance parcourue depuis le dernier point de départ, en `ATRj` | K25, T30 | Poursuite 52,4 % à 0,3 ATR et 53,9 % à 0,5 ATR sur CFD (K25). Retour 52,8 % à 0,15 ATR sur le S&P 500 (T30). Les deux sources ne sont pas d'accord |
| `prof_repli` | part du mouvement déjà rendue, de 0 à 1 | T29, T30 | Courbe sans palier : 63 %, 48 %, 37 %, 29 %, 22 %. Aucun niveau de Fibonacci ne ressort |
| `cote_vwap`, `sens_croisement` | signe de (prix − VWAP de séance) ; sens du premier croisement EMA9-VWAP du jour | K10 | +3,86 pb brut par jour. Le VWAP bat l'ouverture du jour comme repère de +4,34 pb par jour |
| `pc` | (clôture − plus bas) / (plus haut − plus bas) de la dernière bougie de 5, 10 ou 15 minutes | K23, K5 | 0,25R d'écart entre une clôture du côté de la cassure et une clôture à l'opposé (ancienne chaîne, non prouvé) |
| `bougie_echec`, `min_depuis_echec` | définition de H7 ; minutes depuis la dernière | P16 | Nouvel extrême dans les 5 minutes 56,54 % du temps, contre 80,31 % après une cassure ordinaire |
| `retour_range5`, `part_meche` | 1 si la clôture est revenue dans le range des 5 barres précédentes ; mèche du côté de la cassure / amplitude de la barre | P16 | Les deux composantes qui comptent (rapports de cotes 0,352 et 0,435). La taille du corps ne compte pas (1,212) |
| `sens_approche`, `avec_tendance` | niveau abordé par le bas ou par le haut ; même sens que le mouvement du jour ou non | K34, T26 | Devises et or : franchissement d'un nombre rond dans le sens de la tendance +2,00 pb brut, +0,18 pb net |
| `sens_h1`, `cloture_h1` | sens de la première heure ; position de sa clôture dans son amplitude | T40 | Clôture dans les 20 % extrêmes : 20,7 % de jours de tendance, contre 14,6 % au milieu |

### 5.5 Heure, séance, sens

| Variable | Calcul | Sources | Ce que disent les sources |
|---|---|---|---|
| `heure` | tranche de 30 minutes, dans le fuseau de la bourse | K14, T7, T28 | L'heure dit l'essentiel de la taille. Première cassure du range de nuit 11 minutes après 09:30 en médiane |
| `seance` | nuit, Asie, Europe, New York, soirée | B1, T2, T4 | Balayages : PF 1,27 de 16:01 à 03:00, contre 0,99 en séance de New York |
| `rollover` | 1 entre 16:45 et 18:30 New York | K26 | À exclure plutôt qu'à apprendre |
| `sens` | achat ou vente | B1, T4, T2, B7, B17 | À garder pour contrôler la dérive : les sources ne sont pas d'accord sur le côté qui gagne |

### 5.6 Ce que le modèle ne doit pas espérer

- **Le sens du mouvement.** Le vrai marché ne donne que +0,024R de plus qu'un marché aléatoire, pour 0,140R de frais (K16). Les règles célèbres captent 1 à 4 pb brut pour environ 2,2 pb de frais (K33).
- **Le régime.** Tendance ou range : pas de mémoire (K15). Les jours de tendance ne sont pas plus fréquents que sur une marche aléatoire (T34).
- **Les signaux de structure** (cassure de structure, changement de caractère, fair value gap, order block) : ils ne trient rien (T41, K8, B4, T1).
- **Les détails sans effet** : niveaux de Fibonacci (T29, T37, K28) ; nombre de contacts sur CFD d'indices (K3, K1) ; taille du corps de la bougie (K23, P16) ; longueur de la base (T16).
- **Les empilements de filtres.** Cinq signaux ajoutés à la distance n'apportent pas 2 points (T1). 86 filtres, aucun confirmé (K16). 472 conditions préalables, aucune à t = 2 (K8).
- **Règle de jugement.** Tout filtre monte la moyenne par trade ; ce qui compte est la somme par jour (K23). La cible à apprendre est le gain net après spread d'un trade complet (stop, cible, heure limite), tous les trades comptés (K17). Le modèle doit battre la référence `stop / (stop + cible)` corrigée du spread (H24), et ne rien trouver sur un marché aléatoire (K16, K30).

### 5.7 Variables citées par les sources mais absentes de nos données

- **Carnet d'ordres** : le niveau tient 53,5 % du temps quand le carnet se renforce, 46,4 % sinon (T38) ; liquidité affichée aux nombres ronds (P3, T25) ; traversée de l'extrême du jour (K2).
- **Volume réel** : volume de la première seconde au contact d'un niveau, « absorption » (T41) ; profil de volume (B17).
- **VIX** : la part des jours de tendance passe de 10,0 % à 14,1 % entre le tiers bas et le tiers haut du VIX (K13, étude ancienne du site, à prendre avec prudence) ; le filtre « VIX au-dessus de 20 » n'est pas confirmé (K10). C'est une donnée extérieure à nos ticks.

---

## 6) Pistes non trouvées ou non vérifiées

### 6.1 Ce qui n'a pas été trouvé

- **Une règle fréquente, à win rate élevé, qui gagne après frais.** Aucune source n'en montre. La seule règle à plus de 10 trades par jour a un brut nul (B12). Pour l'objectif du projet, c'est le résultat le plus important de cette famille : le nombre de trades et le win rate n'y viennent pas ensemble.
- **Un test sur les ticks bid et ask d'un CFD de Fusion Markets.** Aucun. Deux études seulement passent par de vrais ticks de courtier dans le testeur de MetaTrader 5 (K16, K27), chez un autre courtier. Le spread réel de Fusion, en séance, hors séance et à l'ouverture, reste à mesurer sur nos ticks.
- **Les indices d'Asie (JP225, HK50, AUS200).** Trois études seulement, toutes du site K : niveaux et nombres ronds dans un panier de 15 marchés (K7), avance d'un marché sur l'autre (K24), cassures de nuit toutes perdantes sur ticks réels (K27). Coûts retenus par ce site : 7 points sur HK50 et 11 points sur JPN225 (K24). Rien sur les replis, la compression ou les balayages pendant leur séance.
- **UK100, FRA40, EUSTX50.** Le FTSE et le CAC sont dans les paniers du site K, et UK100 dans T6, mais aucune étude ne leur est propre. Les deux articles sur les indices européens portent sur des clôtures journalières (P8, P9).
- **Le très court terme (moins de 5 minutes).** Presque rien : un excès de volume qui dure 5 secondes (T41) ; des barres d'une seconde, pour une mesure sans règle (T25) ; une bougie d'échec suivie sur 5 et 10 minutes (P16) ; des trades de 3 minutes en médiane, qui perdent (B12). Aucune règle n'est testée sur ticks à cet horizon.
- **Un modèle d'IA appliqué à cette famille, avec frais.** Aucune source lue ici. Un article lu pour un fichier frère teste 14 familles de signaux sur le Micro Nasdaq (E23) ; il n'a pas été relu ici.
- **Les annonces économiques.** Aucune source lue ici ne mesure leur effet sur ces règles. Elles figurent seulement parmi les 472 conditions sans effet de K8.

### 6.2 Ce qui a été vu mais pas vérifié

- **Extraits courts (E1 à E23)** : non lus en entier, aucun chiffre repris comme attente. Les plus proches du sujet : un article de revue sur les niveaux « 00 » du S&P 500, vu en résumé seul (E12 : la tendance continuerait après le franchissement) ; la version publiée de l'article d'Osler de 2003 (E13) ; un mémoire sur les jours de tendance (E15) ; sept articles alphaXiv repérés par leur titre (E11, E21).
- **Règles d'exécution de MetaTrader (E19)** : extraits concordants de quatre sites ; la documentation officielle de la plateforme n'a pas été lue. À confirmer sur la plateforme avant d'écrire le simulateur.
- **Annonces sans contrôle possible** : PF 2,37 de la variante « zone de valeur » (P18) ; stratégie privée à 60,0 % puis 61,8 % de gagnants (T41) ; 55 % de gagnants et PF 1,41 « hypothétiques » (T14).
- **La bougie d'échec (P16)** : aucun test de gain, trois mois de données, un seul contrat.
- **Études lues en partie** (le détail est dans la colonne « Lu » de la section 1) : résumé seul pour T31, T33 et P7 ; début seulement pour B24, B30 et B31 ; une partie des sections pour K23, K25, K26, K27, K28 et K30 ; tableaux non visibles pour P10. L'étude antérieure de Tickfloor sur les CFD d'indices (rappelée dans T44) et la page de méthode de T6 n'ont pas été lues.
- **Détails que les sources ne donnent pas** : le nombre de bougies de l'`ATR5` (T41) ; la formule du « pivot range » (K32) ; la fréquence des trades du retest du milieu (T30) ; la période et l'unité de temps de T6 ; les chiffres de période cachée du « gap-and-go » (K25, non lus).
- **Livres d'origine non consultés.** Les règles de Crabel, de Raschke et Connors, de Dalton et de Steidlmayer sont connues ici par les sites qui les testent. Le site B dit lui-même qu'il a travaillé d'après des résumés pour Turtle Soup (B5) et que les textes laissent des points ouverts pour la règle des 80 % (B17).

### 6.3 Contradictions non tranchées (à trancher sur nos données)

- **DAX et range asiatique** : continuation 53,7 % (T42, 931 jours) contre « autre côté d'abord » 52,4 % (T43, 103 balayages depuis 2025).
- **Persistance après un mouvement** : oui à 0,3 et 0,5 ATR sur CFD (K25) ; non sur futures, avec plutôt un retour à 0,15 ATR (T30).
- **Niveaux de la semaine précédente** : pris moins souvent que la distance ne le prédit (T1), mais traversés plus souvent qu'un faux niveau au premier contact (T41). Les deux mesures ne sont pas les mêmes.
- **Règle des 80 %** : PF 1,32 (B17) ; pile ou face, avec un petit écart sur le seul S&P 500 (T32) ; PF 2,37 non vérifié (P18).
- **Sens des balayages** : l'achat après un plus bas balayé fait mieux chez B1 et T4 ; la vente fait mieux chez T2.
- **Nombres ronds** : effet clair sur futures en barres d'une seconde (T25) et dans le trade « suivre » sur le Nasdaq et le Dow (T26) ; rien de mesurable sur le Micro Nasdaq (T37) ni sur les CFD d'indices (K7).
- **Plus bas de la veille** : touché plus souvent que son miroir sur les indices actions (+3,3 points, T27) ; aucun écart sur les 16 marchés pris ensemble (T27) ; sur CFD, 51,7 % pour 50 % attendus (K2, t = 2,3) et de −4,5 à +5,4 points selon les tests (K7).

### 6.4 Pistes vues dans les sources mais non retenues comme hypothèses

- **Position du prix dans le range du jour à midi** : +6,3 pb net jusqu'à la clôture sur les indices américains (t = 2,21), mais la même règle est négative aux heures suivantes (K7). État « always-in » à midi : +3,37 pb brut, +0,88 pb net (t = 0,90) (K9). Relève plutôt de la famille « momentum intraday ».
- **Première cassure d'un micro-canal** : elle échoue 52,2 % du temps, contre 50,7 % sur le marché aléatoire ; +1,0 à +1,7 pb brut pour 2,4 pb de coûts. La source conclut que le sens est bon mais que la taille ne suffit pas (K9). À re-mesurer si le spread réel est nettement plus bas que les coûts du site K. La définition du micro-canal n'a pas été relevée.
- **Sortie à heure fixe plutôt que stop et cible** : meilleure dans plusieurs sources. Reprise du niveau de la veille : +4,18 pb net avec une sortie à 120 minutes, +0,80 pb avec stop et cible à 1R (K8). Tenir jusqu'à la clôture bat le stop suiveur dans 18 combinaisons sur 25 (K16). Sortie patiente sur le squeeze de l'or (B14). C'est un sujet pour l'étape des sorties.
- **Drapeaux en 15 minutes sur le Dow** (P10, P11) : gains annoncés, mais données de 2000 à 2013, sans spread, 0,09 à 0,5 trade par jour, et contredits par K22 et B10.
- **« Gap-and-go »** (cassure du range de 15 minutes dans le sens d'un gap d'au moins 0,3 ATR) : +0,167R en recherche (t = 2,85) ; ne tient pas en période cachée d'après la source (K25). Relève de la famille « ouvertures ».
