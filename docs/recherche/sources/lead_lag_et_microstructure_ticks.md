# Avance/retard entre marchés et signaux tirés des seuls ticks bid/ask — recherche documentaire

Projet ScalpIA. Fichier de sources pour l'étape 3 (réserve d'occasions de scalping) et l'étape 4 (modèle d'IA).
Recherche faite le 18 décembre 2026.

Famille étudiée : avance/retard entre indices et marchés liés (futures contre CFD, S&P contre Nasdaq contre Dow, DAX contre Euro Stoxx, indices contre VIX, taux, dollar), corrélations à haute fréquence, effet Epps ; et signaux tirés des seuls ticks bid/ask : vitesse des ticks, déséquilibre des ticks, intensité des mises à jour de cotation, dynamique du spread, bruit de microstructure. Question posée : qu'est-ce qui reste exploitable par un particulier qui a 100 à 300 ms de latence, **sans arbitrage de latence** (interdit dans ce projet) ?

## Comment lire ce fichier

- Tous les chiffres viennent de sources lues pendant cette session. Pour chaque source, la colonne « Lu » dit ce qui a vraiment été lu. Rien n'a été complété de mémoire. Quand le nom d'un auteur n'apparaissait pas dans le texte lu, c'est écrit.
- Ce sont les chiffres des auteurs, pas ceux du projet. Aucun n'est un résultat de test ScalpIA. Chaque hypothèse doit être mesurée sur les ticks du projet (REGLES §6).
- Aucune règle ne vient de souvenirs de l'histoire des marchés. Chaque règle renvoie à une source : S1, S2, … pour les sources lues ; E1, E2, … pour les extraits courts et les résumés.
- Quand un calcul a été fait ici à partir des chiffres d'une source (une division, un seuil), c'est écrit : « calcul fait ici ».
- Les « faits du projet » (spreads de Fusion, origine des ticks) viennent de `docs/recherche/fusion_indices.md` et de `docs/DECISIONS.md`. Ils sont signalés comme tels. Ce ne sont pas des sources de recherche.
- Vocabulaire :
  - 1 pb (point de base) = 0,01 % du prix. « Brut » = avant frais, « net » = après frais. « Win rate » = part des trades gagnants.
  - « Avance/retard » (en anglais *lead-lag*) : un marché (le meneur) bouge un peu avant un autre (le suiveur).
  - « Prix milieu » (*mid*) = (bid + ask) / 2. « Tick » = une mise à jour du bid ou de l'ask envoyée par le courtier. Ce n'est pas une transaction.
  - « Arbitrage de latence » : acheter ou vendre chez un courtier dont la cotation a quelques millisecondes de retard sur le vrai marché. Interdit dans ce projet, et interdit par Fusion Markets (S28, E23).
  - « HY » = estimateur de Hayashi-Yoshida : une façon de mesurer la corrélation entre deux marchés qui ne cotent pas aux mêmes instants. « LLR » = rapport de force de l'avance : au-dessus de 1, le premier marché cité mène.
  - « Effet Epps » : plus on mesure la corrélation sur des pas de temps courts, plus elle paraît faible, sans que le lien entre les deux marchés ait changé.
  - « pp » = point de pourcentage. « t » = force statistique d'un résultat ; autour de 2 c'est le minimum habituel ; quand on a fait des milliers de tests il faut bien plus.
  - « Témoin » = la même mesure refaite là où il ne peut rien y avoir (entrées au hasard, marché rendu aléatoire), pour voir ce que le hasard seul produit.
  - « Holdout » = période gardée de côté et regardée une seule fois à la fin.
  - « Markout » = où est le prix quelques secondes après notre exécution, comparé au prix payé.
  - « Carnet d'ordres » = la liste des ordres en attente à chaque prix. Un CFD chez un courtier de détail n'en a pas : on ne voit que le bid et l'ask.
- Recherche faite : 23 requêtes variées (alphaXiv, Exa, Tavily), puis lecture directe des pages et des PDF. 32 sources lues en entier ou en grande partie, plus 41 extraits ou résumés. Les dernières requêtes ne ramenaient plus que des sources déjà vues.

## L'essentiel en dix points

1. L'avance/retard entre marchés liés existe, mais elle vit entre la microseconde et environ 2 secondes : 98 à 349 ms entre futures S&P, FTSE et DAX (E1), 10 à 30 ms entre l'indice S&P et ses ETF (E2), moins d'une microseconde entre futures Euro Stoxx et DAX (E5), 0,2 à 0,95 s pour la plupart des couples de futures et d'actions européens (S1), ± 2 s entre futures VIX et futures S&P (S6).
2. À la minute, il ne reste presque rien, et de moins en moins : entre futures Nasdaq et S&P, l'avance mesurée était de 1,86 pp en 2016-2019 et vaut zéro depuis 2022 ; plus de 90 % de la réaction arrive dans la même minute (S2). Sur actions, une règle d'avance/retard à la minute est passée de plus de 120 % par an à −20 % par an après frais, et à −34 % par an si on attend une minute avant d'exécuter (S4).
3. Ce qui reste vaut moins que le coût. Sur CFD d'indices à la minute : au mieux 0,58 fois le coût (S3). Entre futures Nasdaq et S&P : 0,05 pb de rattrapage contre 0,26 pb de coût (S2). Dès qu'on paie le spread, toutes les stratégies lues perdent (S1, S5, S6, S8).
4. Le « suiveur » est presque toujours un marché dont la bourse est fermée : cotations de nuit rares, frais 2,5 fois plus élevés (S3). Chez certains courtiers, le prix hors séance est même calculé à partir d'autres marchés ouverts (S29) : ce retard est une construction du courtier, pas une occasion.
5. Exploiter le retard d'une cotation à la milliseconde, c'est de l'arbitrage de latence : interdit par le projet et par Fusion Markets, qui range les « retards de cotation » dans les erreurs dont on n'a pas le droit de profiter (S28, E23). Les courtiers le repèrent par les gains concentrés sur des trades très courts (E20, E22).
6. Les signaux tirés des seuls ticks (saut de spread, balayage, silence de ticks, rafale) se détectent bien, mais le sens ensuite est un pile ou face : 24 cas sur 24 sans effet sur l'or (S10) ; sur l'EUR/USD, aucun des 1 443 réglages n'est gagnant à la fois en entraînement et en test (S9). Après frais, chaque trade perd à peu près le spread.
7. Même un vrai carnet d'ordres ne suffit pas : sur le future S&P, le meilleur signal de déséquilibre du carnet prévoit 0,18 tick sur une minute, quand un CFD d'indice coûte 3,2 ticks (S11). Et un CFD ne donne pas de carnet.
8. La latence n'est pas l'obstacle. Passer de 0 à 250 ms change peu les résultats (S20, S31) ; un particulier est exécuté en 286 ms en moyenne (S9). L'obstacle est la taille du mouvement comparée au coût : à 1 seconde, 0,4 % des mouvements de l'EUR/USD dépassent le coût ; à 1 minute 31 % ; à 5 minutes 52 % (S9).
9. Ce qui se prévoit, c'est la **taille** du mouvement à venir, pas son sens : l'heure de la journée, l'activité récente, la courbe du VIX, les annonces (S16, S17, S18, S19). Cela sert à choisir les heures, à régler les distances et à nourrir le modèle d'IA.
10. Pour ScalpIA : cette famille ne donne aucune règle gagnante prête à l'emploi. Elle donne (a) une carte « mouvement contre coût » pour choisir l'indice, les heures et la durée des trades ; (b) des protections : garde de spread relatif, pause après un événement de liquidité, fenêtres d'annonces, test du délai contre l'arbitrage de latence ; (c) des variables de contexte pour le modèle ; (d) une longue liste de pièges de mesure. Deux alertes propres au projet : le nombre de ticks et le spread de l'archive Exness ne sont pas ceux de Fusion (2.17).

---

## 1) Sources lues

Fiabilité : « élevée » = revue scientifique à comité de lecture ou document officiel ; « moyenne » = prépublication ou document de travail avec méthode claire ; « moyenne-faible » = site de praticien avec méthode décrite ; « faible » = extrait court, site vendeur ou résultats sans frais.

| N° | Titre | Auteurs, année | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| S1 | High Frequency Lead/lag Relationships – Empirical facts | N. Huth, F. Abergel, nov. 2011 (version 2 : janv. 2012) | https://arxiv.org/abs/1111.7103 | Texte complet sauf les annexes de calcul | Moyenne : prépublication, méthode claire, spread pris en compte ; 3 mois de données de 2010, futures et actions européens |
| S2 | Who Moves First? Information Diffusion between Nasdaq-100 and S&P 500 Markets | U. Fueyo Montalvo, 2026 | https://github.com/unaifmm/information-diffusion-nasdaq-sp500 | README en entier ; article PDF : sections 5, 8, 9 et 10 | Moyenne-faible : travail d'étudiant non relu par des pairs ; mais code et tests publics, données jusqu'à oct. 2026, pièges de mesure démontrés |
| S3 | Does One Market Lead Another? Lead-Lag Is Real, but at Most 0.58 Times the Cost | Krüger Algorithms, 27 sept. 2026 | https://kruegeralgorithms.com/en/research/lead-lag-between-index-markets | Page en entier ; PDF allemand de 8 pages non lu | Moyenne-faible, mais la plus proche de notre cas : CFD d'indices à la minute, frais, témoin « marché aléatoire », holdout |
| S4 | Statistical arbitrage with optimal causal paths on high-frequency data of the S&P 500 | J. Stübinger, 2018 (FAU Discussion Paper 01/2018) | https://www.econstor.eu/bitstream/10419/173658/1/1011561689.pdf | Résumé, données, méthode (4.2-4.3), résultats par période, robustesse (5.4) | Moyenne : document de travail ; actions, pas indices |
| S5 | The Profitability of Lead-Lag Arbitrage at High-Frequency | C. Poutré, G. Dionne, G. Yergeau, sept. 2022 (CIRRELT-2022-29) | https://www.cirrelt.ca/documentstravail/cirrelt-2022-29.pdf | Résumé, introduction, revue de littérature, latence, résultats clés | Moyenne : document de travail ; actions allemandes, échelle de la milliseconde |
| S6 | The Lead-Lag Relationship between VIX Futures and SPX Futures | C. Bangsgaard, T. Kokholm ; brouillon, résumé SSRN (janv. 2022), version publiée (2023) | https://acfr.aut.ac.nz/__data/assets/pdf_file/0010/544519/VIX_leadlag-2.pdf ; https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4003464 ; https://doi.org/10.1016/j.finmar.2023.100851 | Brouillon en entier ; résumé SSRN ; résumé et points clés de la version publiée | Élevée pour la mesure ; la partie « stratégie et frais » n'a été lue que dans les résumés |
| S7 | Stock Market Interactions and the Impact of Macroeconomic News – Evidence from High Frequency Data of European Futures Markets | B. Canto, R. Kräussl, juin 2006 (CFS Working Paper 2006/25, version préliminaire) | https://gfk-cfs.de/media/06_25.pdf | Résumé, données, résultats (IV.1), annonces, corrélations, conclusion | Moyenne : document de travail ; données anciennes (2 mois de 2001) |
| S8 | Forex on a retail CFD account: 3,100 tests, no edge after costs ; et la page « The cost hurdle » | P. Šubík (site « After Costs »), 30 sept. 2026 | https://raysize.eu/forex.html ; https://raysize.eu/cost-hurdle.html | Forex : résultats clés, grille intrajournalière, grille « entre paires » ; cost hurdle : en entier | Moyenne-faible : praticien indépendant ; méthode décrite, entraînement / validation / coffre ; devises, pas indices |
| S9 | Scalping EUR/USD live: fast fills, no edge | P. Šubík, 30 sept. 2026, mis à jour le 2 oct. 2026 | https://raysize.eu/scalping.html | En entier | Moyenne-faible : praticien ; ticks réels, comptes de démonstration seulement ; EUR/USD, pas indice |
| S10 | Liquidity Withdrawal Without an Order Book: Detectable on Gold Ticks, Then the Direction Is a Coin Flip | Krüger Algorithms, 10 nov. 2026 | https://kruegeralgorithms.com/en/research/liquidity-withdrawal-gold-ticks-detectable-no-direction | Page en entier ; PDF allemand non lu | Moyenne-faible ; le seul test sérieux lu sur des signaux « ticks seuls » chez un courtier de détail ; écrit avant le calcul ; or, pas indice |
| S11 | Market maker traces in the ES order book: the mechanics are visible, a direction is not | Krüger Algorithms, 13 nov. 2026 | https://kruegeralgorithms.com/en/research/market-maker-traces-es-order-book-mechanics-visible-no-direction | Page en entier | Moyenne-faible : 40 jours de carnet complet du future S&P |
| S12 | Push-response anomalies in high-frequency S&P 500 price series | D. Vlasiuk, M. Smirnov, nov. 2025 | https://arxiv.org/abs/2511.06177 | En entier | Moyenne : prépublication ; aucun frais, aucune stratégie |
| S13 | Emergence of Randomness in Temporally Aggregated Financial Tick Sequences | S. Onofri, A. Shternshis, S. Marmi, version de nov. 2026 | https://arxiv.org/abs/2511.17479 | Résumé, introduction, données, résultats (5.2), conclusions | Moyenne : prépublication ; prix de transaction, pas prix milieu ; aucun frais |
| S14 | Optimal Trading of Microstructure Mean Reversion | L. Rabechini Amaral, version de juil. 2026 | https://arxiv.org/abs/2608.00885 | Résumé, introduction, discussion, conclusion | Moyenne : théorie pure, rien n'est calibré sur des données |
| S15 | Returns and Order Flow Imbalances: Intraday Dynamics and Macroeconomic News Effects | M. Takahashi, version d'oct. 2025 | https://arxiv.org/abs/2508.06788 | Résumé, introduction, données, résultats autour des annonces, réponses aux chocs | Moyenne : prépublication ; future S&P 2008-2013 ; utilise les tailles au meilleur prix |
| S16 | How Large Will the Range of the Next Two Hours Be? The Time of Day Says Most, the Last Hours Only a Little | Krüger Algorithms, 16 nov. 2026 | https://kruegeralgorithms.com/en/research/range-forecast-next-two-hours-time-of-day-holdout-confirmed | Page presque entière | Moyenne-faible : formule simple, confirmée sur holdout, 7 marchés dont 5 indices |
| S17 | VIX Curve, VVIX and Dealer Gamma Predict the Width of the Next US Session, Not Its Direction | Krüger Algorithms, 3 oct. 2026 | https://kruegeralgorithms.com/en/research/vix-term-structure-vvix-gamma-predict-range-not-direction | Page en entier | Moyenne-faible : recherche + holdout |
| S18 | Which Expected Move Is Right? VIX1D Beats VIX9D Beats VIX, and All Three Overstate | Krüger Algorithms, 12 nov. 2026 | https://kruegeralgorithms.com/en/research/expected-move-vix1d-vix9d-vix-shorter-maturity-forecasts-better | Page en entier | Moyenne-faible : description, sans règle ni frais |
| S19 | FOMC, NFP, CPI and ECB Intraday: 29 of 580 Tests Are Significant, as Many as Chance Delivers | Krüger Algorithms, 27 sept. 2026 | https://kruegeralgorithms.com/en/research/macro-events-fomc-nfp-cpi-intraday | Page en entier | Moyenne-faible : 11 marchés, frais, minute « bid » |
| S20 | News Trading in Gold and Bitcoin: The Minute Backtest Earns on NFP and CPI, a Random Market Earns the Same, Real Ticks Leave No Proven Edge | Krüger Algorithms, 30 sept. 2026 | https://kruegeralgorithms.com/en/research/news-trading-gold-bitcoin-fill-artifact | Sections 1 à 3 | Moyenne-faible : compare barres minute et ticks réels ; or et bitcoin |
| S21 | The Volume Filter That Invented an Edge: Phantom Edges in Low-Volume Windows | Krüger Algorithms, 19 août 2026, corrigé les 29 sept. et 5 oct. 2026 | https://kruegeralgorithms.com/en/research/volume-gate-phantom-edges | Page en entier | Moyenne-faible : erreur de test avouée et expliquée ; indices américains |
| S22 | Machine Learning for Intraday Trading: Out-of-Sample IC of +0.004, None of 79 Combinations Usable Net | Krüger Algorithms, 27 sept. 2026 | https://kruegeralgorithms.com/en/research/machine-learning-intraday-out-of-sample | Page en entier | Moyenne-faible : 10 marchés en CFD, 98 variables dont les marchés voisins |
| S23 | When the FTSE Runs Ahead — Does the DAX Catch Up? | Krüger Algorithms, 7 juil. 2026 | https://kruegeralgorithms.com/en/research/dax-does-not-catch-up-with-ftse | Page en entier | Moyenne-faible : sans frais ; horizon de plusieurs heures |
| S24 | When DAX and FTSE Show the Same Candle Colour — Is the Break Stronger? | Krüger Algorithms, 13 juil. 2026 | https://kruegeralgorithms.com/en/research/cross-market-colour-agreement | Page en entier | Moyenne-faible : l'auteur signale que ses niveaux en « R » viennent d'une ancienne chaîne de calcul biaisée |
| S25 | US Treasury Auctions: After Weak or Strong Results the Stock Indices Do Not Follow Through Usably | Krüger Algorithms, 21 oct. 2026 | https://kruegeralgorithms.com/en/research/treasury-auctions-us-indices-no-edge | Page en entier | Moyenne-faible : écrit avant le calcul ; CFD d'indices américains |
| S26 | After the EU Close: How Often Does a US Sell-Off Actually Turn Around? | Krüger Algorithms, 27 juil. 2026 | https://kruegeralgorithms.com/en/research/after-the-eu-close | Page en entier | Moyenne-faible : description, sans frais |
| S27 | Do Time-Series Foundation Models Forecast Index-Futures Returns? A Preregistered Evaluation of Models, Metrics, and Input Representations | R. Upadhyay, nov. 2026 | https://arxiv.org/abs/2611.12141 | Résumé, introduction, données, protocole | Moyenne : prépublication, protocole écrit avant le test |
| S28 | FAQ « Trading questions » et FAQ « General information » | Fusion Markets (pages lues le 18 déc. 2026) | https://fusionmarkets.com/faq/trading-questions ; https://fusionmarkets.com/faq/general-information | Pages en entier | Élevée : parole officielle du courtier du projet (mais une FAQ n'est pas un contrat) |
| S29 | Our Platform Pricing (politique de prix) | CMC Markets | https://assets.ctfassets.net/vl2kvsmutclx/6FzjKyaATI9eQyQCr5ESgJ/004ef10529469dad4f42b5c3c56a0be4/cmc_markets_pricing_policy.pdf | Passages sur les indices et sur les prix hors séance | Élevée (document officiel), mais d'un autre courtier que le nôtre |
| S30 | Where your backtest stops being real (Part 2): Matching real-tick and generated-tick trades one by one | Ayaz (article MQL5), 8 déc. 2026 | https://www.mql5.com/en/articles/25486 | En grande partie | Moyenne-faible : praticien, mesures recomptables ; or et EUR/USD sur deux serveurs de démonstration |
| S31 | Tick-based XAUUSD scalping: how to identify a statistical edge after execution costs? (fil de forum) | Plusieurs auteurs, forum MQL5, 28 nov.-1er déc. 2026 | https://www.mql5.com/en/forum/522134 | Fil en entier | Faible : témoignages non vérifiables, mais concordants avec S9 et S10 |
| S32 | Comparing Expert Advisor Behavior in Demo and Tester Runs | Ayaz (article MQL5), 10 déc. 2026 | https://www.mql5.com/en/articles/25493 | Introduction, comptage des ticks, horloges, limites | Moyenne-faible : un seul portable, un serveur de démonstration |

### Extraits courts et résumés (non lus en entier)

« Passages affichés » = seuls les passages renvoyés par le moteur de recherche ont été lus.

| N° | Titre | Auteurs, année | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| E1 | Ultra-High-Frequency Algorithmic Arbitrage Across International Index Futures (Journal of Forecasting) ; thèse « Essays in statistical arbitrage » | H. Alsayed, F. McGroarty, 2014 ; H. Alsayed, 2014 | https://doi.org/10.1002/for.2298 ; https://eprints.soton.ac.uk/366275/1/Hamad_20Alsayed_20PhD_20Thesis.pdf | Résumé de l'article ; passages affichés de la thèse (le PDF n'a pas pu être téléchargé) | Faible ici (extrait) ; l'article est en revue |
| E2 | Ultra-high-frequency lead-lag relationship and information arrival | T. M. Dao | https://ntu.eprints-hosting.org/id/eprint/35549/1/13112_Dao.pdf | Passages affichés | Faible (extrait) |
| E3 | Inference for time-varying lead–lag relationships from ultra-high-frequency data | Y. Koike, 2021 (Japanese Journal of Statistics and Data Science) | https://link.springer.com/article/10.1007/s42081-021-00106-2 | Passage « illustration empirique » | Faible (extrait) |
| E4 | Interaction Between the London and New York Stock Markets During Common Trading Hours | P. Kofman, M. Martens, 1995 | https://doi.org/10.22004/ag.econ.267773 | Une phrase de résultat | Faible (extrait, données anciennes) |
| E5 | Lead-Lag Relationships in Market Microstructure | J. Schmidt, T. Cestonaro, M. Bender, 2024 (SSRN) | https://doi.org/10.2139/ssrn.5043260 | Résumé et passages de résultats | Faible (extrait) |
| E6 | Multiple-limit trades: empirical facts and application to lead-lag measures | F. Pomponio, F. Abergel, 2012 | https://hal.science/hal-00745317v1/document | Sections 2.2.1 (données) et 6.2 (avance/retard) | Moyenne, lu en partie |
| E7 | Multi-scale analysis of lead-lag relationships in high-frequency financial markets | T. Hayashi, Y. Koike, version de mai 2020 | https://arxiv.org/abs/1708.03992 | Résumé et section empirique | Moyenne, lu en partie |
| E8 | Cross-Asset Market Order Flow, Liquidity, and Price Discovery (OFR Working Paper 19-04) | R. Garrison, P. Jain, M. Paddrik, oct. 2019 | https://www.financialresearch.gov/working-papers/files/OFRwp-19_04_cross-asset-market-order-flow-liquidity-and-price-discovery.pdf | Résumé et un passage de résultats | Moyenne, lu en partie |
| E9 | Event definition and the branching ratio: Hawkes estimates of price-change clustering in the consolidated quote feed | Hyoeun Lee, oct. 2026 | https://arxiv.org/abs/2610.36317 | Résumé et introduction | Moyenne, lu en partie |
| E10 | Cross-Impact of Order Flow Imbalance in Equity Markets | R. Cont, M. Cucuringu, C. Zhang, version de juin 2023 | https://arxiv.org/abs/2112.13213 | Résumé et passage sur les frais | Moyenne, lu en partie ; demande un carnet d'ordres |
| E11 | High-frequency lead-lag relationships in the Chinese stock index futures market: tick-by-tick dynamics of calendar spreads | G. Li, X. Chen, Y. Liu, janv. 2025 | https://arxiv.org/abs/2501.03171 | Résumé et passage du test | Moyenne, lu en partie ; non transposable |
| E12 | The role of uncertainty and sentiment for intraday volatility connectedness between oil and financial markets | K. Szafranek, M. Rubaszek, G. S. Uddin, nov. 2023 | https://doi.org/10.33119/kaewps2023095 | Résumé et description des données | Faible (extrait) |
| E13 | Safe Haven Currencies | A. Ranaldo, P. Söderlind (document de travail 2007-17 de la Banque nationale suisse) | https://www.snb.ch/public/asset/en/www-snb-ch/publications/research/working-papers/2007/working_paper_2007_17/publications0_en/working_paper_2007_17.n.pdf | Passages affichés | Faible (extrait) |
| E14 | Sequential Structure in Intraday Futures Data: LSTM vs Gradient Boosting on MNQ ; Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures | M. Mesfin, mai 2026 (deux prépublications) | https://arxiv.org/abs/2605.17724 ; https://arxiv.org/abs/2605.04004 | Premier : résumé, introduction, données ; second : résumé seulement | Faible à moyenne : chercheur indépendant |
| E15 | Enhancing OHLC Data with Timing Features: A Machine Learning Evaluation | R. Tepelyan (Bloomberg), sept. 2025 | https://arxiv.org/abs/2509.16137 | Résumé, univers, cible, exactitude | Moyenne, lu en partie |
| E16 | A Frequency-Controlled Comparison of Tick- and Minute-Based Information Bars for Cryptocurrency Markets | M. T. Fayyaz, A. Jabbar, F. A. Qureshi, S. Q. Jalil, juil. 2026 | https://arxiv.org/abs/2608.26158 | Résumé seulement | Faible : résumé, crypto, aucun test de gain |
| E17 | Intelligent trading strategy based on improved directional change and regime change detection | B. Wu, X. Han, sept. 2023 | https://arxiv.org/abs/2309.15383 | Résumé, données, protocole, résultat principal | Faible : aucun frais compté |
| E18 | Hidden Order in Trades Predicts the Size of Price Moves | M. Singha, fin 2025 | https://arxiv.org/abs/2512.15720 | Seulement le rapport automatique d'alphaXiv sur l'article, pas l'article | Faible : lu de seconde main ; 36 jours de données |
| E19 | How Long Do Stale Quotes Last? Measuring Latency Arbitrage Windows on XAUUSD at Three Retail Brokers | A. Vinsky, 2026 (Academia) | https://www.academia.edu/178953350/How_Long_Do_Stale_Quotes_Last_Measuring_Latency_Arbitrage_Windows_on_XAUUSD_at_Three_Retail_Brokers | Résumé, données, méthode, résultats, limites (passages affichés) | Faible : auteur lié à un vendeur de logiciels d'arbitrage ; utile pour l'ordre de grandeur des délais |
| E20 | How Brokers Detect Latency Arbitrage: Rules and Limits | S. Berezhnov (Westernpips), 2 nov. 2026 | https://westernpips.com/broker-arbitrage-restrictions.html | Passages affichés | Faible : site vendeur ; utile pour savoir ce que les courtiers surveillent |
| E21 | Persistence of Latency Arbitrage Opportunities in Retail Forex Markets | B. Fesenko (BJF Trading Group) | https://bjftradinggroup.com/Research-Papers/arbitrage-persistence-paper.pdf | Un passage de résultats | Faible : site vendeur |
| E22 | Latency Arbitrage in Retail Foreign Exchange: Mechanisms, Detection, and the Broker Response | S. Lutsak (Academia) | https://www.academia.edu/167546372/Latency_Arbitrage_in_Retail_Foreign_Exchange_Mechanisms_Detection_and_the_Broker_Response | Passages affichés | Faible |
| E23 | Fusion Markets : Financial Product Service Terms (entité VFSC, 28 févr. 2022) ; Product Disclosure Statement VFSC (déc. 2026) ; Client Agreement de l'entité européenne (juil. 2026) | Fusion Markets | https://fusionmarkets.com/static_images/V2_Financial_Product_Service_Terms_EN_VFSC_e35bd4a9e6.pdf ; https://fusionmarkets.com/static_images/VFSC_Product_Disclosure_Statement_December_2026_89e3e60836.pdf ; https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf | Extraits seulement (les PDF n'ont pas pu être ouverts directement) | Élevée (documents officiels), mais extraits : à relire en entier pour l'entité réelle du compte |
| E24 | Equity Index CFDs – Facts and Q&A ; document d'information d'Interactive Brokers Australia | Interactive Brokers | https://www.interactivebrokers.com/support/faq/content/equity-index-cfds-facts-q-1353322385 ; https://gdcdyn.interactivebrokers.com/Universal/servlet/Registration_v2.formSampleView?formdb=3332 | Passages affichés | Moyenne : documents officiels d'un autre courtier, extraits |
| E25 | How Capital.com Prices Markets ; « Our products, pricing, fees and credits » (OANDA Europe) ; Best Execution Policy (OANDA TMS, 30 juin 2026) ; Best Execution Policy (City Index) | Capital.com ; OANDA ; City Index | https://capital.com/en-eu/about-us/how-our-markets-are-priced ; https://www.oanda.com/assets/documents/178/OANDA_Europe_Pricing_and_Charges.pdf ; https://www.oanda.com/eu-en/sites/default/files/document_files/2026_06_30_en_best-execution-policy.pdf ; https://www.cityindex.com/en-uk/terms-and-policies/best-execution/ | Passages affichés | Moyenne : documents officiels d'autres courtiers, extraits |
| E26 | Are price updates a good proxy for actual traded volume in FX? | FX Trader Magazine, avril-juin 2011 (auteur non affiché) | https://varianse.com/wp-content/uploads/2022/07/fxvolume-tick-volume-vs-real-volume-study-1.pdf | Passages affichés (tableau de corrélation, conclusion) | Faible : article de magazine ; devises ; rien sous l'heure |
| E27 | Do Reuters spreads reflect currencies' differences in global trading activity? (LSE Financial Markets Group, Discussion Paper 265) | P. Hartmann, 1997 | https://researchonline.lse.ac.uk/id/eprint/119148/1/dp265.pdf | Passages affichés (section V, tableau 4) | Moyenne, extrait ; données de 1989 et 1992 |
| E28 | Tick Test Accuracy in Foreign Exchange ECN Markets | W. Ben Omrane, R. Welch, janv. 2013 | http://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2014-Rome/papers/EFMA2014_0302_fullpaper.pdf | Résumé | Faible (résumé) |
| E29 | Order Flow Imbalance and Short-Horizon FX Returns: A Multiple-Testing-Corrected Double Machine Learning Analysis | C. Glah, 2026 (SSRN) | https://doi.org/10.2139/ssrn.7326538 | Passages de méthode et de résultats | Faible à moyenne : flux de détail OANDA, barres de 30 minutes |
| E30 | Foreign Exchange Volume | G. Cespa, A. Gargano, S. Riddiough, L. Sarno, 2021 (Review of Financial Studies) | https://doi.org/10.1093/rfs/hhab095 | Une phrase de résultat | Faible (extrait) |
| E31 | Information Contents of Trade and Quote Imbalances, and the Hypothesis of Reverse Liquidity: Evidence from a Fully Automated Exchange | C. H. A. Ting, 2004 (SSRN) | https://doi.org/10.2139/ssrn.565327 | Passages de définition et de résultats | Faible (extrait ; données journalières d'actions) |
| E32 | The Epps effect revisited (Quantitative Finance, vol. 9, n° 7) | Auteurs non affichés dans l'extrait | https://www.tandfonline.com/doi/abs/10.1080/14697680802595668 | Résumé | Faible (résumé) |
| E33 | Impact of the tick-size on financial returns and correlations | Auteurs non affichés dans l'extrait | https://arxiv.org/html/1001.5124v4 | Section 3.4 | Faible (extrait) |
| E34 | Fourier instantaneous estimators and the Epps effect | Auteurs non affichés dans l'extrait | https://pmc.ncbi.nlm.nih.gov/articles/PMC7508410 | Passages des sections 4.3 et 5 | Faible (extrait) |
| E35 | Intraday and Intraweek VIX Behaviors, résumé par CXO Advisory de l'article « The Intraday Properties of the VIX and the VXO » (A. Fernandez-Perez, B. Frijns, A. Tourani-Rad, R. Webb, déc. 2016) | CXO Advisory | https://www.cxoadvisory.com/volatility-effects/intraday-and-intraweek-vix-behaviors | Résumé de seconde main | Faible |
| E36 | High-Frequency Causality in the VIX Index and its derivatives: Empirical Evidence | Farokhnia, Osterrieder, juin 2022 | https://arxiv.org/pdf/2206.13138v1 | Résumé | Faible (résumé) |
| E37 | Essays on Intraday Volatility and Market Microstructure (thèse, Université de Reading) | Zhang (nom lu dans l'adresse du fichier) | https://centaur.reading.ac.uk/72225/1/200061333_Zhang_thesis.pdf | Un passage de revue de littérature qui cite Bollerslev et Domowitz (1993) | Faible : citation de seconde main |
| E38 | Intraday foreign exchange rate volatility forecasting: univariate and multilevel functional GARCH models | Auteurs non affichés dans l'extrait, nov. 2023 | https://arxiv.org/pdf/2311.18477v1 | Un passage de l'introduction | Faible (extrait) |
| E39 | Scalping systems based on the rate of quotes! Ping in Data Center | Expforex (auteur non affiché), janv. 2025 | https://expforex.com/scalping-systems-based-on-the-rate-of-quotes-underwater-rocks/ | Passages affichés | Faible : site vendeur de robots |
| E40 | Modeling bid and ask price dynamics with an extended Hawkes process and its empirical applications for high-frequency stock market data ; A Spread-Gated Hawkes-Flocking Model for Best Bid and Ask Dynamics, with an Application to Limit Order Placement | K. Lee, B. K. Seo, janv. 2022 ; Hyoeun Lee, Kiseop Lee, sept. 2026 | https://arxiv.org/abs/2201.10173 ; https://arxiv.org/abs/2609.36631 | Résumés et introductions | Moyenne, lus en partie ; modèles pour actions avec carnet |
| E41 | Measuring broker execution quality in MQL5: Why your live account doesn't match the backtest | W. M. Rando (article MQL5), 11 août 2026 | https://www.mql5.com/en/articles/22998 | Parcouru | Faible : article d'outillage, aucun résultat repris ici |

Sources d'une autre famille croisées en chemin (momentum intrajournalier : articles de Gao et coauteurs, de Baltussen et coauteurs) : elles n'ont été vues qu'en extraits ici et sont traitées dans `zone_de_bruit_momentum_intraday.md`. Elles ne sont pas reprises dans ce fichier.

---

## 2) Ce qu'on y apprend

### 2.1 L'avance/retard existe, mais elle se joue en millisecondes ou en quelques secondes

- Futures et actions européens (S1 ; ticks du 1er mars au 31 mai 2010, première et dernière demi-heures retirées) : entre le future CAC 40 et le future SMI, la corrélation croisée est maximale à 0,2 s de décalage et passe sous 5 % à 30 s (LLR 1,26). Le future CAC mène l'action Total de 0,6 s (LLR 2,12). Les actifs les plus liquides mènent.
- Le meneur n'est pas toujours le future : dans S1, l'action Nestlé mène le future SMI (LLR 0,69, décalage de 17 s, mesure très dispersée) ; les auteurs pensent que c'est parce que Nestlé pèse environ 25 % de cet indice.
- Futures d'indices de pays différents (E1 ; cotations à la milliseconde, 35 jours de début 2012) : le S&P 500 mène le FTSE 100 de 98 ms et le DAX de 349 ms en moyenne ; le FTSE mène le DAX de 33 ms.
- Indice S&P 500 et ses deux grands ETF (E2 ; août 2014 à juillet 2015) : 10 à 30 ms.
- Futures Euro Stoxx 50 et DAX (E5 ; données à la nanoseconde, janvier à juin 2021) : la relation la plus forte trouvée est « prix de transaction du future Euro Stoxx → prix milieu du future DAX », et la réaction du DAX prend en moyenne moins d'une microseconde.
- Mêmes actions cotées sur plusieurs bourses (S5 ; actions allemandes, février à juillet 2013) : le retard est borné par le temps de transport du signal, 4 à 5 ms entre deux bourses, 0 à 1 ms entre deux autres. (E7 ; actions américaines, août 2015) : 0,1 à 0,3 ms, plus une seconde avance, souvent de sens opposé, aux échelles de 0,8 à 12,8 ms.
- Futures VIX et futures S&P (S6 ; transactions à la milliseconde, janvier 2013 à septembre 2020, 9h30-16h15 à New York) : la corrélation croisée est proche de zéro au-delà d'environ 20 s de décalage ; dans une fenêtre de ± 2 s, les futures VIX mènent la plupart des jours.
- Futures américains contre futures européens (E6 ; décembre 2009 à mi-mars 2010, 15h30-17h30 à Paris) : les États-Unis bougent en premier dans 51,3 % des cas contre 48,7 % (118 207 cas). L'effet est sûr (8 écarts-types) et minuscule.
- Futures et ETF américains à la seconde (S2 ; juillet à octobre 2026, secondes où les deux marchés ont traité) : avance du future Nasdaq sur le future S&P visible 91 % des jours (asymétrie de corrélation +0,035) ; avance de chaque future sur son ETF visible 100 % des jours (+0,077 et +0,042).
- Données anciennes à la minute : dans une étude publiée en 1995, corrélation de 0,133 dans la même minute et de 0,210 avec une minute d'avance du future S&P sur le future FTSE (E4). En 2001, entre futures DAX, Euro Stoxx et FTSE, la réponse à un choc venu d'un autre marché est maximale une minute après et dure jusqu'à 4 ou 5 minutes (S7).

À retenir : plus les données sont récentes et les marchés liquides, plus le retard est court. Il se compte en minutes dans les études anciennes (E4, S7, et les actions de S4 avant 2003 : voir 2.2), et en secondes ou moins entre marchés liquides dans tout ce qui a été lu depuis 2010.

### 2.2 À la minute, il ne reste presque rien, et cela diminue avec les années

- Futures Nasdaq (NQ) et S&P (ES), barres 1 minute, mai 2016 à octobre 2026 (S2) : en 2016-2019 le S&P menait de 1,86 pp [1,14 ; 2,58] ; en 2022-2026 l'écart est de −0,10 pp [−0,38 ; 0,17], c'est-à-dire zéro. Plus de 90 % de la réaction de chaque marché arrive dans la même minute. Avec des barres de 2 à 30 minutes, l'avance n'est pas plus grande (−1,7 à +1,0 pp). Future contre ETF : +0,62 et +1,82 pp en 2016-2019, +0,10 et +0,21 pp en 2022-2026.
- La part du Nasdaq dans le volume « NQ + ES » est passée d'environ 10 % (2016) à environ 35 % (2026), et l'avance suit la liquidité : chaque gain de 10 points de part de volume ajoute environ 1,3 pp d'avance (S2). Le meneur n'est donc pas fixe.
- Actions du S&P 500, prix à la minute, 1998-2015 (S4) : le retard utile était d'environ 120 minutes en 1998-2001 et d'environ 20 minutes fin 2002. Rendement annoncé après 4 pb de frais par aller-retour : plus de 120 % par an (1998 à mi-2003), 59,70 % (mi-2003 à 2008), 14,66 % (2009 à 2015). Sur 2012-2015 seul : +43,95 % par an avant frais, −20,07 % après frais. Avec une minute d'attente avant d'exécuter : 12,23 % par an de 1998 à 2011, puis −34,04 % par an de 2012 à 2015. Des paires tirées au hasard donnent −0,0010 par jour contre +0,0018 pour la règle.
- Futures DAX, Euro Stoxx 50 et FTSE 100, juillet-août 2001, rendements 1 minute (S7) : aucun meneur net ; les trois équations n'expliquent que 1,2 à 2,4 % des mouvements ; les débordements disparaissent en 5 minutes ; conclusion des auteurs : pas d'occasion de profit.
- 15 marchés en CFD à la minute, 2015-2022 (S3) : la structure est réelle (291 cas avec |t| > 4, contre 3 sur un marché rendu aléatoire), mais trop petite pour payer les frais (2.3).
- Paires de devises, barres 1 minute, 2016-2026 (S8) : « sur des barres d'une minute il n'y a pas d'avance/retard exploitable entre paires de devises ».
- Futures Nasdaq et S&P, barres 1 minute, horizons de 5 à 120 minutes (S27) : sur la période aveugle (janvier 2025 à mai 2026), aucune des 160 combinaisons « modèle × horizon » ne bat la prévision « pas de changement » ; aucune ne passe les critères économiques avec des frais de 0,85 point (NQ) et 0,75 point (ES) par aller-retour.

### 2.3 Ce que l'avance/retard rapporte, comparé au coût

| Source | Marchés et pas de temps | Ce que rapporte l'avance/retard | Coût | Verdict |
|---|---|---|---|---|
| S1 | futures → actions françaises, tick par tick, 2010 | sens du prochain mouvement du prix milieu prévu à 60,3 % et 63,6 % ; +0,40 et +0,54 pb par trade au prix milieu | avec le spread : −2,73 et −3,44 pb par trade | perd |
| S5 | actions allemandes entre bourses, millisecondes, 2013 | plus de 80 % de bons sens hors échantillon | avec des ordres au marché, « les gains bruts ne couvrent jamais le spread » | perd, sauf avec des ordres limites envoyés d'un serveur placé dans la bourse (arbitrage de latence, 2.7) |
| S6 | futures VIX → futures S&P, secondes | positif si on suppose une exécution au prix milieu | au bid et à l'ask, le gain est « mangé par les frais » | perd |
| S2 | future S&P → future Nasdaq, 1 minute, après les 1 % plus grands mouvements du meneur | 0,40 pb (2016-2019) ; 0,05 pb (2022-2026) | 0,73 pb ; 0,26 pb | 55 % du coût, puis environ 20 % |
| S2 | future → ETF, 1 seconde, après les 0,1 % plus grandes secondes | Nasdaq : 0,27 pb à 2 s ; S&P : 0,18 pb à 2 s | 0,24 pb ; 0,22 pb | au niveau du coût seulement si on exécute dans la seconde ; avec 1 s de retard il reste 0,07 et 0,06 pb |
| S2 | future S&P → future Nasdaq, 1 seconde | 0,10 pb à 1 s | 0,15 pb | perd ; avec 1 s de retard : environ zéro |
| S3 | 15 marchés en CFD, 1 à 60 minutes | le plus souvent 0,03 à 1,2 pb brut par décision | 1,2 à 5,4 pb, multiplié par 2,5 hors séance | plus grand rapport gain/coût : 0,58 (l'auteur exige au moins 2) |
| S8 | paires de devises, 1 minute, 360 réglages de « rattrapage » | −0,11 pb (entraînement) et −0,12 pb (validation) après spread, avant commission | 1 pb de commission en plus | perd avant même la commission |
| S4 | actions du S&P 500, 1 minute | 2012-2015 : +43,95 % par an avant frais | 4 pb par aller-retour : −20,07 % par an ; −34,04 % avec une minute d'attente | perd depuis 2012 |
| E1 | futures S&P, FTSE, DAX, millisecondes, 2012 | plus de 85 % de bons sens | la moitié des gains disparaît si 20 % des ordres sont servis au prix suivant ; les meilleurs trades existent rarement plus de 300 ms | hors de portée, et interdit pour nous |
| E2 | indice S&P → ETF, millisecondes | — | — | « la stratégie n'est pas rentable » |

Comparaison avec nos coûts (fait du projet, `docs/recherche/fusion_indices.md`) : le spread moyen annoncé par Fusion vaut, en pb du prix, 0,29 (NAS100), 0,35 (US30), 0,44 (US500), 0,51 (GER40), 0,98 (JP225), 1,12 (UK100), 1,13 (AUS200), 1,29 (FRA40), 1,92 (HK50), 2,34 (EUSTX50). Le rattrapage à la minute mesuré depuis 2022 entre futures S&P et Nasdaq (0,05 pb : S2) vaut donc environ 17 % du spread du NAS100 et 11 % de celui du US500 (calcul fait ici : 0,05 / 0,29 et 0,05 / 0,44).

### 2.4 Qui suit qui : surtout le marché dont la bourse est fermée

- Dans la grande grille de S3 (210 paires ordonnées × 5 longueurs de signal × 5 durées de 1 à 60 minutes × 12 tranches de deux heures = 58 070 cas), les suiveurs sont presque tous des marchés hors de leur propre séance : le FTSE la nuit (65 cas), le HK50 après la clôture de Hong Kong (29), le DAX pendant la nuit d'Asie (14). 56 cas continuent le mouvement du meneur, 76 l'inversent. Exemple donné : après une baisse du S&P de 1,2 pb sur 5 minutes, vendre le FTSE pendant 60 minutes perd en moyenne 0,72 pb par décision : le FTSE a tendance à **inverser** les mouvements américains.
- Phrase de l'auteur (S3) : « Presque partout, le marché ouvert mène le CFD dont la séance au comptant est fermée. Cela décrit la façon dont de rares cotations de nuit digèrent l'information, pas un écart négociable. » Il prévient aussi que les cotations de nuit de sa source « se périment » et créent une avance/retard qui peut ne pas exister chez un autre courtier.
- Comment un courtier fabrique le prix d'un CFD d'indice : à partir du future le plus proche, corrigé des dividendes et des taux, plus son spread (E24, E25, S29). « Quand le future se rafraîchit, le CFD d'indice se rafraîchit aussi » (E24). Hors des heures du marché sous-jacent, CMC dit utiliser « une méthode qui prend comme substitut le prix d'instruments qui sont dans leurs heures de marché », avec comme exemples ses indices UK 100 et Germany 30 (S29). Le spread est « le plus large quand le marché des futures est fermé et le plus serré pendant la séance principale des actions » (E25). Fusion écrit que le niveau de l'indice vient de son calculateur officiel « ou, s'il n'est pas disponible, de la détermination de Fusion Markets », et que ses cotations sont « indicatives » (E23).
- Conséquence : hors séance, le prix d'un CFD d'indice peut être **calculé** à partir d'autres marchés. L'avance de ces marchés est alors une construction du courtier. Vouloir en profiter, c'est exploiter une caractéristique de sa cotation : exactement ce que Fusion interdit (2.7).
- Passages de relais entre séances (Asie → Europe → États-Unis), 1 192 tests (S3) : impossibles à distinguer du hasard (plus grand |t| : 3,71 contre 3,68 sur le marché aléatoire). Le seul candidat envoyé en holdout (HK50 contre le sens d'une forte journée américaine, 09h31-11h55 à Hong Kong) : +10,96 pb net (t 2,86, 373 trades) en recherche, +4,13 pb (t 0,55, 177 trades) en holdout, médiane −3,11 pb, alors que « toujours acheter » les mêmes jours rapportait +8,75 pb. Non confirmé.
- Le DAX ne rattrape pas le FTSE (S23 ; 2 892 jours, sans frais) : on classe les jours selon l'écart « FTSE − DAX » entre 09h00 et 10h30 à Berlin (les deux rendements sont corrélés à 0,73). De 10h30 à 17h30, le DAX fait +0,063 % quand le FTSE était en retard et −0,030 % quand il était en avance (base : +0,010 %), aucun groupe n'atteint |t| = 2, et la pente va dans le sens **contraire** d'un rattrapage. Explication de l'auteur : l'écart vient de la composition des indices, pas d'un retard.
- L'indice partenaire n'ajoute rien (S24 ; 7 108 épisodes, Nasdaq + Dow et DAX + FTSE) : les deux indices ont la même couleur de bougie de référence 70 % des jours ; « aligné » contre « divergent » : |t| ≤ 1,0 dans les quatre cas. « L'indice partenaire ne contient aucune information sur son propre marché que ce marché ne montre pas déjà. »
- Valeur relative entre marchés liés (S3 ; 10 paires, écart couvert par un bêta, frais des deux jambes) : CAC/FTSE rapporte 1,40 pb brut pour 4,76 pb de frais ; aucun des 160 tests n'atteint un t net de 1,5.
- Rattrapage après un mouvement de 3 à 4 écarts-types (S3) : le deuxième marché suit vraiment (180 cas « suivre » avec |t| > 3 contre 14 sur le marché aléatoire), mais seuls deux cas dépassent leur coût en brut et ils échouent aux contrôles : Nasdaq → bitcoin (+1,6 pb net, t 0,55, 2 années sur 6) et JPN225 → DAX (+7,4 pb net, t 2,08, mais c'est un pic isolé : les réglages voisins donnent +0,6, +0,4 et −1,4, et sans les cinq meilleurs jours il reste +1,4).
- Après la clôture européenne (S26 ; description sans frais, 2 944 jours) : quand le Nasdaq a baissé de 1 à 2 % entre l'ouverture américaine et 17h30 à Berlin (179 jours, 6,1 % des jours), il finit au-dessus de son niveau de 11h30 dans 45,3 % des cas, contre 56,2 % tous jours confondus. Le « rebond quand l'Europe s'en va » n'apparaît pas. Horizon de plusieurs heures : contexte seulement.

### 2.5 Quand l'avance/retard est la plus forte : annonces, ouvertures, grands mouvements, forte volatilité

- Elle est plus marquée et plus rapide à 14h30 et 16h00 heure de Paris (chiffres américains) et à 15h30 (ouverture américaine) (S1). L'avance du S&P sur le FTSE et le DAX augmente aux annonces, à l'ouverture de la bourse américaine et à la clôture européenne (E1). Entre l'indice S&P et son future, le retard est plus court à l'ouverture et à la clôture, plus long en milieu de journée (E3).
- Elle est plus nette après un grand mouvement du meneur : en passant le seuil de 0,5 à 3 ticks, la corrélation double à peu près (S1). Mais après un saut du future, l'écart de cotation de l'action plafonne au bout d'environ 1 s et reste en général sous un demi-tick (S1).
- En forte volatilité, les futures VIX mènent plus nettement les futures S&P (LLR autour de 0,8) et la corrélation négative est plus forte, mais l'avance est très brève ; en volatilité basse les deux marchés sont peu liés (S6).
- Autour de 453 annonces américaines (S2) : la minute de l'inflation (CPI) est 9,5 fois plus agitée que la normale, celle de l'emploi 6,3 fois, celle de la Fed 5,7 fois ; l'agitation en excès s'efface en 15 à 30 minutes ; **aucun** des deux marchés ne mène dans les 20 minutes qui suivent ; la corrélation dans la même minute monte à 0,95-0,97 (contre 0,91-0,93).
- Autour des annonces britanniques en 2001 (S7) : le saut se fait dans la minute de publication, avec peu de mouvement ensuite (jamais plus de 2 minutes) ; l'effet initial est toujours inférieur à 0,07 %. La corrélation FTSE-DAX vaut 0,432 hors annonces, 0,776 la minute juste **avant** une publication programmée (tout le monde attend), 0,459 pendant la minute de publication (les avis divergent), puis 0,702 la minute suivante.
- Juste avant une annonce, la liquidité se retire : sur le future S&P, l'effet d'un ordre sur le prix monte juste avant la publication, l'activité d'ordres baisse, puis volatilité et spread bondissent à la publication (S15). Plusieurs « cascades de liquidité » du future S&P commencent à 09h59, une minute avant les annonces de 10h00 (S11).

### 2.6 Pièges de mesure : effet Epps, cotations périmées, faux meneurs

- **Effet Epps.** L'indice S&P 500 et ses ETF sont corrélés à 99,9 % en données journalières et à environ 20 % seulement tick par tick (0,19 à 0,24) (E2). La courbe ne change pas d'échelle quand le marché est plus actif : l'échelle de temps serait celle du temps de réaction des intervenants (E32). Le pas de cotation (prix arrondis) explique jusqu'à 40 % de l'effet (E33). Dans des simulations, il faut échantillonner toutes les 60, 100 ou 220 secondes selon le degré de désynchronisation pour retrouver la corrélation complète, et l'échelle « doit être vérifiée au cas par cas » (E34). Pour nous : une corrélation faible entre deux indices mesurée sur des barres d'une seconde ne veut pas dire qu'ils sont déliés, et ne signale aucun écart à trader.
- **Série complétée par le dernier prix connu.** Si on remplit les trous de chaque série avec sa dernière cotation, l'actif le plus actif semble toujours mener. C'est un artefact du calcul (S1).
- **Piège de la cotation périmée.** Une copie du future Nasdaq qui ne traite que dans 83 % des secondes, sans aucun vrai retard, paraît « en retard » de 7,4 pp : plus que toute avance réelle trouvée à la minute. En ne gardant que les secondes où les deux marchés ont traité, l'écart tombe à −0,0001 (S2). Un CFD coté plus rarement que son voisin paraîtra donc toujours « suiveur ».
- **Test de Granger.** Sur des données construites sans aucune avance mais avec une grille de prix plus grossière d'un côté, le test conclut « le Nasdaq mène » 11 années sur 11 (S2).
- **Le sens de l'avance dépend de l'échelle et de l'horodatage** utilisé (heure de la bourse ou heure du flux consolidé) (E7).
- **Clôtures non synchrones.** Pour ne pas créer un faux retard, l'entrée se fait sur la barre suivante du marché traité (S8).
- **États de cotation très brefs.** Environ la moitié des changements de la meilleure cotation des actions américaines sont des états qui durent 0,4 à 0,7 ms en médiane. Un modèle qui les compte y voit trois fois plus d'« enchaînements » dans la première seconde, et trois fois plus de continuation de prix, qu'il n'y en a vraiment. Remède de l'auteur : ne compter qu'un niveau de prix milieu qui tient au moins 1 ms (E9).
- **Barres minute « bid seul ».** Les études S3, S19 et S22 utilisent des barres minute au bid, avec un modèle de frais fixe ajouté ensuite : le vrai spread n'y est pas visible. S3 signale que les cotations de nuit y sont rares et se périment ; S22 écrit que « les frais réels sont probablement plus élevés ».

### 2.7 L'arbitrage de latence : ce que c'est, et pourquoi nous n'y touchons pas

- Ce qui gagne dans la littérature est exactement cela. La version gagnante de S5 passe des ordres limites depuis un serveur placé dans la bourse qui mène : 83,83 % et 81,74 % de trades gagnants nets, gain moyen de 1,79 et 1,95 euro par gagnant, perte moyenne de 8,20 et 5,51 euros par perdant, durée médiane d'un trade 1,02 s et 1,44 s. À noter, la forme du résultat : win rate très haut, gains minuscules, pertes plus grosses, trades d'une seconde.
- Chez des courtiers de détail (E19 ; or, 3 courtiers, source peu fiable) : 240 à 824 « fenêtres de cotation en retard » par heure, durée médiane 34 à 56 ms, 19 à 31 % encore ouvertes après 100 ms, 90ᵉ centile autour de 200 ms. Un ordre simulé qui arrive 30 ms après le signal gagne +22, +12 ou +2 points bruts selon le courtier ; le gain moyen tombe à zéro pour un délai d'environ 40 ms à plus de 150 ms. Sur l'EUR/USD chez 7 courtiers, la fenêtre médiane dure 60 à 180 ms (E21). Avec 100 à 300 ms, nous arriverions après la plupart de ces fenêtres. Mais la vraie raison de ne pas y aller est la suivante.
- **C'est interdit par Fusion Markets.** FAQ (S28) : « Nous n'autorisons pas les stratégies d'arbitrage qui cherchent à exploiter des prix hors marché ou des caractéristiques de notre environnement de trading. L'arbitrage de latence, l'arbitrage de swap, ou toute stratégie conçue pour exploiter les caractéristiques techniques, de prix ou d'exécution de notre environnement de trading est strictement interdit. » L'arbitrage statistique « fondé sur une véritable analyse de marché » est accepté.
- Conditions de l'entité VFSC (E23, extrait) : parmi les fautes que Fusion peut retenir « à sa seule discrétion » figurent « sniping », « causer une Erreur Matérielle, y contribuer ou en bénéficier », « scalping » et « arbitrer des prix hors marché ». Et l'« Erreur Matérielle » comprend « un prix hors marché […] et inclut les retards de cotation ». Profiter d'une cotation en retard est donc une faute contractuelle, quel que soit notre délai.
- **Contradiction à lever.** La FAQ dit que le scalping est permis, « sans restriction sur la durée de détention » (S28). L'extrait des conditions VFSC cite le « scalping » parmi les fautes possibles, et le contrat de l'entité européenne range dans le « trading abusif » le scalping (défini là comme trop de positions fermées en moins de cinq minutes), l'arbitrage, « une combinaison de flux plus rapides et plus lents » et l'usage de robots sans accord écrit (E23, extraits). Il faut lire en entier le contrat de l'entité réelle du compte et demander un accord écrit. REGLES prévoit ce cas : sans accord du courtier sur le scalping, on construit quand même et le compte réel reste verrouillé.
- **Comment les courtiers repèrent l'arbitrage** (E20, E22) : le prix part dans le sens du client quelques millisecondes à quelques secondes après chaque exécution ; beaucoup de trades fermés en quelques secondes ; un win rate très élevé sur des trades courts ; des entrées groupées lors des mouvements brusques et des annonces. Réponses : re-vérification du prix avant exécution (*last look*), tolérance de prix, spread élargi, durée minimale de détention, annulation de trades, fermeture du compte. Et : « un scalpeur discrétionnaire habile peut en présenter certains » (E22).
- Conséquence pour ScalpIA : notre objectif (beaucoup de trades, win rate le plus haut possible) ressemble, vu de loin, au profil surveillé. Il faut pouvoir prouver que nos gains ne viennent pas de cotations en retard. C'est l'objet du test du délai (H15).

### 2.8 Signaux tirés des seuls ticks : ce qui a été testé

**Événements de liquidité sur l'or, ticks réels d'un courtier de détail (S10).** 452 jours (avril 2023 à décembre 2024), 07h55-12h05 à New York, grille d'une seconde, tout mesuré contre la médiane des 300 secondes précédentes. Entrée 100 ms après l'événement, sortie après 30, 120 ou 600 s, dans le sens des 5 dernières secondes ou contre. Frais : spread réel à l'entrée et à la sortie, plus 0,07 dollar par once. Tout était écrit avant le calcul. Les quatre événements sont notés ici L1 à L4 (l'auteur les numérote autrement ; ce changement évite de les confondre avec nos extraits E1 à E41).

| Événement | Définition | Nombre (hors annonces) | Brut à 120 s dans le sens du mouvement | Net « suivre » / net « contrer » |
|---|---|---|---|---|
| L1 saut de spread | plus grand spread ≥ 3 fois la base et ≥ 0,15 dollar au-dessus | 1 143 | −0,07 pb (t −0,26) | −1,16 / −1,03 pb |
| L2 balayage, spread normal | mouvement sur 2 s ≥ 8 fois l'habituel et ≥ 0,50 dollar | 7 456 | −0,11 pb (t −1,45) | −1,14 / −0,93 pb |
| L3 balayage, spread large | même mouvement, spread ≥ 2 fois la base | 1 085 | +0,04 pb (t 0,15) | −1,11 / −1,19 pb |
| L4 silence de ticks | d'habitude ≥ 3 ticks par seconde, maintenant 3 s sans tick | 3 191 | +0,11 pb (t 1,39) | −0,90 / −1,11 pb |

- Dans les fenêtres d'annonces (autour de 08h30, 09h30 et 10h00), le saut de spread donne −0,96 pb brut (317 cas) et −3,00 / −1,08 pb net. Sur les 24 cas testés, aucun |t| brut ne dépasse 2,02. Une seconde tirée au hasard le même jour et des ticks à signe aléatoire font pareil. « Après un événement de liquidité, le sens est un pile ou face. Suivre comme contrer perd à peu près le spread plus la commission. »
- Ce que le détecteur montre quand même : hors annonces, 2,54 sauts de spread par jour ; le spread vaut alors 0,45 dollar contre 0,13 en temps normal, et revient à la normale en 1 s (médiane) ou 13 s (90 % des cas). Pendant les annonces : 0,65 contre 0,16 dollar, retour en 12 s (médiane) ou 39 s. « Un ordre au marché au milieu de l'événement coûte trois à quatre fois le spread normal. Attendre quelques secondes évite en général ce surcoût. » L'auteur en fait une **protection** (une garde de spread relatif plutôt qu'une limite fixe en points), pas un signal.
- Limites dites par l'auteur : flux de démonstration (pics peut-être lissés), or seulement, « les indices ne sont pas testés faute de ticks », délai fixe de 100 ms, seuils non balayés, et « on n'a pas mesuré si attendre fait gagner plus que cela ne coûte ».

**Rafales sur l'EUR/USD, grille d'une seconde (S9).** Deux idées (suivre une rafale, la contrer) × 4 fenêtres (5 à 60 s) × 4 déclencheurs (1 à 5 pips) × 4 durées maximales (1 à 15 minutes) × 4 plans de sortie × 3 séances = 1 536 réglages ; exécution à la seconde suivante à l'ask ou au bid ; stop servi d'abord si l'objectif et le stop tombent dans la même seconde ; coût d'un aller-retour environ 0,7 pip.

- Sur 1 443 réglages avec au moins 50 trades : 14 gagnants en entraînement (environ 86 jours), 72 en test (environ 43 jours), **aucun dans les deux**. Moyenne : −0,71 pip par trade en entraînement, −0,72 en test, soit le coût. Les 15 meilleurs en entraînement : +0,19 pip, puis −1,45 pip en test. 90 variantes de stop suiveur : aucune gagnante. « Les sorties ne peuvent pas réparer des entrées sans avantage. »
- En conditions réelles (deux comptes de démonstration, environ 28 heures, 201 trades) : les quatre stratégies essayées perdent ; au total −0,98 pip par trade et 45,3 % de trades gagnants. L'essentiel des trades vient de la stratégie à ordres limites ; les autres n'ont que 2 à 15 trades, trop peu pour juger.
- La même grille en barres 5 minutes sur neuf instruments (S8) : −0,20 pb en entraînement et −0,17 pb en validation, avant commission.

**Fil de forum sur l'or (S31, fiabilité faible).** Des signaux de « micro-range » et de « momentum de ticks » sont parfois positifs avant frais et perdants après spread et commission ; « ajouter 250 ms de délai n'a pas changé ces résultats » ; réponse d'un autre membre : l'or sous la minute « échoue sur le rapport coût / mouvement, pas sur la vitesse d'exécution » ; conseil : mesurer d'abord le mouvement brut à coût zéro. Un test de continuation de 7 minutes sur l'or y rapporte −0,18 pb par trade brut sur 1 826 trades.

**Avec un vrai carnet d'ordres (S11, future S&P, 40 jours de carnet complet).**

- Après une rafale d'ordres dans un seul sens (817 minutes où le flux dépasse le niveau atteint 95 % du temps pendant l'heure précédente), le mouvement dans le sens du flux vaut +0,13, −0,02 et +0,26 tick après 1, 5 et 15 minutes (t ≤ 0,4) : pile ou face.
- Le déséquilibre des 10 meilleurs niveaux du carnet (dixième extrême, entrée une seconde plus tard) prévoit +0,02 tick à 5 s, +0,05 à 10 s, +0,10 à 30 s et +0,18 à 60 s (t 2,3). « Le meilleur signal prévoit 0,18 tick sur une minute. Le future coûte un tick, un CFD 3,2. »
- Sur l'EUR/USD, le déséquilibre du premier niveau du carnet est un vrai prédicteur (t 16,2 à 1 s) mais minuscule : 0,014 pip à 1 s et 0,042 pip à 60 s entre les dixièmes extrêmes ; utilisé avec 250 ms de délai : +0,01 à +0,02 pip avant frais, −0,87 pip après (S9). Et le flux de profondeur du courtier de démonstration était une échelle **fixe** (1 000 unités des deux côtés dans 99,75 % des états) : un déséquilibre nul par construction (S9).

**Substituts du flux d'ordres sans carnet.**

- Sur le flux de détail d'OANDA, en barres de 30 minutes (E29) : indicateur = (clôture − ouverture) / (haut − bas) × ln(1 + volume). 128 tests ; 15 à 17 « significatifs » sans correction (6,4 attendus par hasard) ; **zéro** après correction du nombre de tests.
- Le volume seul n'apprend rien sur le rendement à venir des devises (E30). Le déséquilibre des mises à jour de cotation (mises à jour du bid moins mises à jour de l'ask), mesuré sur une journée d'actions, est lié **négativement** au rendement du jour (E31) : loin de notre cas, mais cela montre que « plus de mises à jour au bid » ne veut pas dire « achat ».
- Classer chaque tick en « acheteur » ou « vendeur » d'après le sens du dernier changement de prix : juste dans 66 % des cas sur des transactions de devises ; appliqué aux changements de cotation, juste à 96 % quand la cotation monte et à 29 % quand elle baisse (E28). Un « déséquilibre de ticks » construit ainsi est donc peu fiable.
- Les signaux de flux d'ordres croisés entre actifs améliorent la prévision à très court terme, mais demandent un carnet et « la stratégie ignore les frais » (E10). Entre deux échéances de futures d'indices chinois, l'échéance proche mène d'un tick et le test annonce plus d'un tick par trade après frais, mais « sans tenir compte du risque d'exécution », avec des images du carnet toutes les 500 ms (E11) : non transposable à un CFD.
- Entre les ETF S&P et le future E-mini, à la seconde, les corrélations de flux d'ordres avec une seconde d'avance ou de retard sont toutes deux négatives (E8).

### 2.9 Dépendance des signes et retournement à très court terme

- Signes des variations de prix du SPY et d'actions à petit pas de cotation (S13 ; 80 jours de 2022, prix de transaction) : l'autocorrélation d'ordre 1 des signes est positive tick par tick (0,05 à 0,24), maximale pour des blocs de 1 ou 2 transactions, et vaut encore 0,03 à 0,06 pour des blocs de 100 transactions (un prix toutes les 12 à 76 secondes). Pour les actions à gros pas de cotation, elle est négative ou nulle tick par tick (−0,08 à +0,01) et maximale (+0,06 à +0,12) pour des blocs de 5 à 13 transactions. Le manque d'aléa décroît comme 1/ℓ² quand on regroupe ℓ transactions. Aucune stratégie, aucun frais.
- Surface « poussée → réponse » sur le SPY (S12 ; prix milieu, 2018 à 2023, 2,6 milliards d'événements, temps compté en événements) : la poussée est `p(L) = m(t) − m(t − L)`, la réponse `r(L) = m(t + L) − m(t)`. Pour L de 1 à 5 000 événements, la réponse moyenne est proche de zéro. Pour L d'environ 5 000 à 150 000 événements, les grandes poussées (plus d'un écart-type environ, surtout entre 1,3 et 3) sont suivies d'un **retour** ; les grandes poussées à la baisse sont suivies de réponses à la hausse plus fortes que l'inverse. Ordre de grandeur (calcul fait ici : 2,6 milliards d'événements sur environ 1 512 séances de 6 h 30, soit environ 73 événements par seconde) : 5 000 événements ≈ une minute, 150 000 ≈ une demi-heure. Aucun frais, aucun chiffre en pb, aucune stratégie testée.
- Future S&P à la seconde (S15 ; 1 490 jours de 2008 à 2013) : un choc se dissipe presque entièrement en une seconde, et la réponse du rendement à son propre passé d'une seconde est négative dans plus de 95 % des estimations : le prix milieu se retourne un peu d'une seconde à l'autre.
- Rendements 1 minute en 2001 (S7) : autocorrélation d'ordre 1 de +0,030 (DAX), +0,035 (Euro Stoxx) et −0,014 (FTSE) : presque rien.
- Prévoir le prochain mouvement du prix milieu d'une action avec son seul passé donne 56,7 % et 59 % de bons sens (S1), au prix milieu : non négociable une fois le spread payé.
- Sur des cotations nettoyées, la mémoire des changements de prix se situe entre environ 10 ms et 30 s ; elle monte avec l'activité, est plus forte à l'ouverture, les rafales durent moins de 5 minutes et il y a plus de retournements qu'un modèle symétrique n'en produit (E9).
- Dynamique du bid et de l'ask : tendance du spread à se resserrer après s'être écarté, et événements qui s'enchaînent (E40, résumés seulement).

### 2.10 Le retour du prix milieu vers un prix « lissé » : ce que dit la théorie (S14)

- Idée : à l'échelle des secondes, le prix milieu observé porte une erreur qui revient vers un prix « efficient » qu'on ne voit pas. On note `G` l'écart, `sG` son écart-type, `alpha` sa vitesse de retour, `phi` le demi-spread.
- Règle optimale : une bande symétrique. Acheter quand `G` atteint `−theta`, vendre à `+theta`, avec `theta* × (theta* − phi) = sG²`. Rythme de gain : `R* = alpha × sG × racine(2/π) × exp(−theta*² / (2 sG²))`.
- Deux phrases à retenir : « Trader dès que l'écart couvre le spread rapporte zéro : tout le gain est la valeur d'attendre. » Et un seul nombre gouverne tout : `gamma = phi / sG`. Si `gamma` est grand, la bande est profonde et le rythme de gain est exponentiellement petit.
- L'optimum pardonne : une erreur `e` sur le seuil coûte de l'ordre de `e²`.
- Limites dites par l'auteur : l'écart n'est pas observable (il faut estimer le prix efficient), les teneurs de marché peuvent réagir, rien n'est calibré sur des données ; le cadre est un actif liquide avec carnet, pas un CFD.

### 2.11 Vitesse des ticks et « volume de ticks » : ce que cela mesure vraiment

- À l'heure, le nombre de mises à jour de prix suit bien le volume réellement échangé sur les devises : corrélation de 0,958 à 0,989 selon la paire. Mais « il faut plus de recherche pour des pas de temps plus courts » (E26).
- La relation n'est pas stable dans le temps (pente de 0,536 en 1989 et de 1,212 en 1992) et, dans les moments agités, les teneurs de marché peuvent être « trop occupés pour envoyer de nouvelles cotations » : moins de ticks quand il se passe plus de choses (E27).
- « Le volume de ticks est nul sur de longues plages et n'a qu'un intérêt limité comme variable » (S22, CFD à la minute).
- Le flux d'un courtier de détail est bridé : 2,7, 9,2 et 6,2 mises à jour par seconde chez trois courtiers sur l'or, contre 12 à 28 par seconde pour un flux rapide ; la plus longue pause du flux d'un courtier va de 4 s à 130 s (E19, source peu fiable).
- Deux terminaux branchés chez le même courtier ne reçoivent pas exactement le même flux de ticks ; un robot fondé sur la vitesse des cotations n'y ouvre pas les mêmes trades (E39, site vendeur).
- Dans MetaTrader 5, un robot ne reçoit pas tous les ticks en direct : un nouvel événement « tick » n'est pas mis en file tant que le précédent est en cours de traitement. Mesure sur un compte de démonstration : 13 minutes sur 27 avec moins d'appels que de ticks pendant une session avec coupures réseau ; 55 ticks manqués sur 4 492 dans un fonctionnement normal. Dans le testeur, les deux comptes sont égaux à chaque minute (S32). Un compteur de ticks tenu dans `OnTick` ne donne donc pas le même nombre en test et en réel ; il faut relire l'historique des ticks (`CopyTicksRange`).
- Un silence de ticks peut être une simple pause de séance : la dernière cotation d'un CFD d'indice de Hong Kong est restée figée 30 minutes pendant sa pause (S32).
- Fait du projet (`docs/DECISIONS.md`, D005) : dans l'archive Exness, il y a environ 1 tick par seconde de 2019 à 2024, et jusqu'à 150 ticks par seconde en 2025-2026. Le nombre de ticks y mesure donc d'abord le réglage du flux du courtier, pas l'activité du marché.

### 2.12 Le spread : quand il saute, pour combien de temps, et ce qu'il annonce

- Sauts de spread sur l'or : 2,54 par jour hors annonces, spread multiplié par 3 à 4, retour à la normale en 1 s (médiane) et 13 s (90 %) ; pendant les annonces, retour en 12 s et 39 s (S10).
- Jours d'emploi et d'inflation sur l'or (S20) : spread médian de 2,00 dollars au moment du déclenchement contre 0,14 les jours calmes ; exécution en moyenne 4,20 dollars au-delà du niveau visé contre 0,35. « Une latence plus courte n'aide guère : de 0 à 250 ms, l'exécution reste 3,9 à 4,5 dollars derrière le niveau. »
- EUR/USD (S9) : spread médian de 0,1 pip à toutes les heures, sauf à 21h00 UTC (changement de journée) : 3,8 pips en médiane, 7,4 pips au 90ᵉ centile.
- Première minute de la journée de trading sur l'or (S30) : le plus grand spread réel de la minute a une médiane de 489 points, contre 14 points dans les ticks « générés » du testeur.
- Autour des annonces, le spread et la volatilité bondissent pendant que l'activité d'ordres baisse (S15).
- Hors séance, les frais d'un CFD d'indice sont comptés 2,5 fois plus élevés par S3 et S19 (c'est une hypothèse de l'auteur, pas une mesure). Certains courtiers imposent un spread minimal quand celui du marché est plus petit (E25).
- Le spread annonce de la volatilité : le spread de la période précédente a un effet positif fort sur la variance, alors que le nombre de mises à jour de cotation et la durée entre deux mises à jour jouent peu (E37, citation de seconde main) ; ajouter le spread améliore la prévision de volatilité intrajournalière des devises (E38).
- Sur un future très liquide, le spread ne dit presque rien : il vaut un tick dans 97 % des secondes sur le future S&P (S11). Sur un CFD, c'est le courtier qui le fixe.

### 2.13 Ce qui se prévoit : la taille du mouvement, pas son sens

- **Heure de la journée et activité récente (S16).** Sept marchés (DAX, FTSE 100, Nasdaq 100, S&P 500, Dow, or, EUR/USD), barres minute, toutes heures ; prévision, toutes les 30 minutes, de l'amplitude haut-bas des 2 heures suivantes. Formule : `prévision = normale horaire × (activité 2 h)^0,30 × (activité 6 h)^0,24 × 1,006`. La « normale horaire » est la médiane de l'amplitude de la même tranche de 2 heures sur les 20 derniers jours valides ; l'« activité » est l'amplitude des 2 (ou 6) dernières heures divisée par sa propre normale horaire. Erreur typique : 40,1 % en recherche (2017-2022) et 39,5 % en holdout (2023-2026), contre 47,0 % et 45,6 % pour la normale horaire seule, 64 % pour « les 2 prochaines heures seront comme les 2 dernières », 65 à 71 % pour l'amplitude journalière moyenne (ATR). La fourchette à 80 % va de 0,59 à 1,74 fois la prévision. Lecture : si le marché a été deux fois plus actif que d'habitude depuis 2 heures, on attend « un bon 20 % de plus » que d'habitude, pas le double. Phrase de l'auteur : « La taille des une à deux prochaines heures se prévoit, le sens non. » Son détecteur « tendance ou range » avait fini par un non.
- **Courbe du VIX, connue la veille (S17).** Quand le VIX à 9 jours est au-dessus du VIX à 30 jours, la séance américaine suivante est plus large de +0,27 « amplitude typique » (t 6,7) en recherche et +0,26 (t 5,4) en holdout ; VIX au-dessus du VIX à 3 mois : +0,35 et +0,33 ; VVIX dans son tiers haut : +0,12 et +0,21 ; gamma des teneurs de marché dans son tiers bas : +0,25 et +0,20. Le DAX du lendemain matin est plus large aussi. Sur le sens : rien (aucun |t| au-dessus de 1,5 après 2 pb de frais).
- **VIX à 1 jour (S18).** Part de l'amplitude du jour expliquée (R²) en 2023-2026 : 0,53 pour le VIX1D, 0,49 pour le VIX9D, 0,42 pour le VIX, 0,14 pour la volatilité réalisée sur 20 jours. Les trois surestiment : mouvement réel / mouvement annoncé = 0,89, 0,79 et 0,75.
- **Annonces (S19).** 11 marchés, 3 016 événements, 660 tests : 29 tests sur 580 sont « significatifs » à 5 %, exactement ce que donne le hasard. « La volatilité suit les événements, le sens non » : avant le communiqué de la Fed le mouvement vaut 0,67 à 0,86 fois l'habituel, dans l'heure d'après 2,7 à 3,0 fois.
- **Adjudications du Trésor américain (S25).** 914 jours, entrée à 13h05 contre une adjudication faible ou avec une forte : −2,94 pb par trade (139 jours), pas mieux que des sens tirés au hasard (−3,17 pb). Les jours d'adjudication sont un peu plus actifs (37,5 contre 32,9 pb jusqu'à la clôture), sans direction. Les taux ne donnent pas le sens des indices à cet horizon.
- **Désordre du flux (E18, lu de seconde main).** Sur 36 jours de SPY à la seconde, quand l'entropie des transitions d'états « sens du prix × tranche de volume » est très basse (sous son 5ᵉ centile), le mouvement absolu des 5 minutes suivantes vaut 15,3 pb contre 5,29 pb en moyenne (2,89 fois plus, t 12,41). Le sens n'est prévu qu'à 45,0 % (pas différent de 50 %).
- **Gamma et retour à la moyenne (S11, S17).** L'autocorrélation des rendements 5 minutes baisse quand le gamma monte (−0,08 dans le tiers haut, +0,04 dans le tiers bas) ; le rapport de variance 30 minutes / 5 minutes est plus haut de 0,071 quand le gamma est bas (t 3,9 ; holdout +0,069, t 2,0).
- **Transmission entre marchés (E12).** En données de 5 minutes (2018 à 2022), la volatilité part surtout du marché des actions et elle est absorbée par les obligations et le dollar : les actions ne « suivent » pas les taux et le dollar, c'est plutôt l'inverse.

### 2.14 Le mur des coûts ; la latence n'est pas l'obstacle

Part des mouvements absolus du prix milieu de l'EUR/USD plus grands que le coût d'un aller-retour (0,7 pip), grille d'une seconde, 07h00-16h00 UTC, 8,7 millions de ticks (S9) :

| Durée | 1 s | 2 s | 5 s | 10 s | 15 s | 30 s | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plus grand que le coût | 0,4 % | 1,0 % | 3,3 % | 7,5 % | 11,3 % | 20,5 % | 31,1 % | 41,4 % | 46,6 % | 51,8 % | 57,3 % | 59,8 % |
| Plus grand que 2 fois le coût | | | | | | | 12,3 % | | | 36,1 % | | 49,4 % |

- « Les avantages que nous avons trouvés se mesurent en centièmes de pour cent par trade, et un aller-retour coûte des dixièmes. » « Les frais décident du signe de la plupart des stratégies, et le test hors échantillon décide du reste. » (S8)
- « Une stratégie au hasard perd exactement ses frais » : pour chaque rapport objectif/stop, le win rate obtenu est celui que prévoit une marche au hasard, et les 36 combinaisons perdent le coût (S8).
- **Le win rate ne dit rien** : des règles de retour sur oscillateur gagnent 54 à 70 % de leurs trades et perdent toutes par trade ; acheter les chutes brutales en barres 1 minute gagne environ 80 % des trades en holdout et perd quand même 6 % (S8).
- Latence d'un particulier (S9, sur 21 ordres au marché) : 286 ms en moyenne entre l'ordre et l'exécution (médiane 276 ms, de 224 à 397 ms), identique depuis un PC à la maison et depuis un serveur ; glissement moyen de −0,06 pip (légèrement favorable) : 43 % des ordres sans glissement, 43 % meilleurs, 14 % pires.
- La latence ne change pas le verdict : 250 ms de plus ne modifient pas les résultats sur l'or (S31) ; de 0 à 250 ms, l'exécution aux annonces reste aussi mauvaise (S20). Ce qui compte est le rapport entre le mouvement à prendre et le coût.
- Ordres limites chez un courtier de CFD (S9) : « un ordre limite se comporte comme un ordre déclenché : il est servi quand la cotation du courtier l'atteint ». Au moment de l'exécution le prix milieu avait déjà dépassé le prix de l'ordre d'environ 0,03 pip : aucun spread n'est capté. Le premier jour, le prix a ensuite continué contre la position (−0,14 pip à 30 s, −0,22 pip à 2 minutes) ; le second jour il a légèrement dérivé dans le bon sens, sans que cela se distingue du hasard (42 exécutions).
- Sur le micro-future Nasdaq en barres 5 minutes, 11 familles de signaux sur 14 échouent parce que leur plus grand gain brut par trade (0,07 à 1,50 point) est sous le plancher de frais de 2,0 points (E14).

### 2.15 Apprentissage automatique avec ces variables

- 10 marchés en CFD à la minute, 98 variables sans regard vers le futur (chemin de la journée, **marchés voisins**, données journalières, calendrier), 79 combinaisons marché × heure × horizon (S22) : corrélation entre prévision et résultat hors échantillon de +0,0037 (régression) et +0,0064 (arbres), contre −0,0050 et −0,0070 sur le marché aléatoire ; la règle tirée du modèle perd 1,37 et 1,64 pb net par trade ; aucune des 79 combinaisons n'a un t net au-dessus de 2. Les meilleures cases sont la dernière heure des indices américains, mais avec +0,8 à +2,2 pb net et t < 1,3. Variable par variable : 6 921 tests, 50 avec |t| > 3 contre 20 sur le marché aléatoire, 6 survivent à la correction.
- Modèles de fondation pour séries temporelles sur futures Nasdaq et S&P (S27) : 0 case sur 160 ne bat « pas de changement ». Pièges de mesure signalés : la corrélation entre niveau de prix prévu et réel dépasse 0,9996 pour tous les modèles alors que « pas de changement » fait mieux ; un indicateur de classement calculé à l'intérieur de la journée récompense une règle triviale de retour à la moyenne (+0,35 à 30 minutes) et un témoin à signe aléatoire en reproduit environ 95 %.
- Micro-future Nasdaq en barres 5 minutes (E14) : exactitude hors échantillon de 50,00 à 50,89 % (arbres) et 50,59 % (réseau LSTM), contre une base de 51,8 % ; l'importance des variables change d'une période à l'autre.
- Cible mal choisie (E15) : en prévoyant le rendement du **prix moyen** (VWAP) de la barre suivante, on obtient 71,9 à 72,3 % de bons sens sur des actions en barres 1 minute. L'auteur prévient : savoir que le VWAP de la prochaine barre sera plus haut ne rapporte rien si on n'a pas déjà acheté près du VWAP actuel. Une cible faite de prix moyennés se prévoit mécaniquement sans être négociable.
- Événements « changement de direction » (E17) : sur 8 paires de devises en ticks, la règle de base à seuil fixe perd en moyenne 24,36 % **sans aucun frais** ; la version optimisée affiche +58,76 %, toujours sans frais.
- Barres « d'information » (E16, résumé seulement) : des barres construites sur les ticks réduisent la dépendance en série (−69 % pour les barres de volatilité) ; rien n'est dit sur un gain de trading.

### 2.16 Erreurs de test avouées par les auteurs

- **Le filtre d'activité qui invente un avantage (S21).** Cassure d'une bougie de référence sur Nasdaq, Dow et S&P, 2015-2026. Avec un filtre « volume ≥ moyenne de 20 périodes » : 7 941 trades, +0,90 R, win rate 59,8 %. Sans filtre : 8 816 trades, −0,11 R, win rate 29,3 %. La cause : le signal attend la bougie où le volume suffit (retard médian de 100 minutes), mais le test enregistre l'entrée **au niveau cassé**, alors que le prix est déjà plus loin (+0,35 R en médiane). Corrigé : −0,10 à −0,17 R. « Un win rate de 60 % sur une cassure n'est pas une découverte, c'est un bug. »
- **Exécution « au niveau » dans les barres minute (S20).** Un test sur barres minute « gagne » +0,40 R les jours d'emploi et d'inflation ; le marché aléatoire gagne +0,47 R avec le même code. Une stratégie d'encadrement « gagne » +9,92 pb net (t 5,9) sur barres minute, +9,47 et +10,13 pb sur des marchés aléatoires, et −4,32 pb sur ticks réels.
- **Ticks « générés » du testeur MT5 (S30).** Ils utilisent un seul spread fixe par minute. Sur l'or d'un premier serveur, ce spread était le plus **petit** spread réel de la minute dans 99,96 % des minutes (test trop favorable) ; sur l'EUR/USD du même serveur il était au-dessus du plus grand spread réel dans 87,3 % des minutes. En ticks réels, un stop est servi en moyenne 11,6 points au-delà de son niveau (505 au pire). Et un test « en ticks réels » peut avoir utilisé, sans le dire clairement, des ticks générés pour 86,7 % de ses minutes : le journal du testeur compte les minutes « écartées ou absentes ».
- **Le testeur ne reproduit pas le direct (S32).** Ticks manqués en direct, horloges différentes, coupures réseau : rien de cela n'existe en test.
- **Nombre de tests.** 29 tests sur 580 significatifs à 5 % = le hasard (S19) ; 50 variables avec |t| > 3 dont 20 attendues sur un marché aléatoire (S22) ; 291 cas contre 3 dans S3 montre au contraire une vraie structure, mais trop petite.
- **Chaîne de calcul biaisée.** L'auteur de S24 signale que ses niveaux de gain viennent d'une ancienne chaîne de calcul biaisée ; seules les différences entre groupes sont à lire.

### 2.17 Ce que cela change pour ScalpIA (faits du projet, pas des sources)

Ces points viennent de `docs/DECISIONS.md` et de `docs/recherche/fusion_indices.md`.

- **Les ticks sont ceux d'Exness, pas de Fusion** (D003). Leur cadence a changé d'échelle en cours d'historique : environ 1 tick par seconde de 2019 à 2024, jusqu'à 150 par seconde en 2025-2026 (D005). Toute variable « vitesse des ticks » ou « silence de ticks » change donc de sens au milieu des données. Elle doit être mesurée par rapport à sa propre normale récente, et rien ne garantit qu'elle se retrouve dans le flux de Fusion (2.11).
- **Le spread des tests est simulé** : spread annoncé de Fusion posé autour du prix milieu d'Exness (D006). Le spread propre à Exness (2,75 points en 2023, 0,78 point **fixe** en 2026 sur son indice Nasdaq) n'est pas celui du compte visé. La « dynamique du spread » de Fusion (sauts, retours, heures) ne peut donc pas s'apprendre sur l'historique : la garde de spread relatif (H3) devra être réglée sur le flux réel du compte.
- **Le coût à battre** : un aller-retour coûte un spread, soit 0,29 à 2,34 pb selon l'indice (2.3). Les gains bruts d'avance/retard lus ici vont de 0,03 à 1,2 pb.
- **Le délai** : REGLES §6 impose un délai égal au ping mesuré, avec une marge. Les sources donnent 224 à 397 ms entre ordre et exécution pour un particulier (S9). Aucune règle de la réserve ne doit dépendre d'une exécution en moins d'une seconde.
- **L'accord du courtier sur le scalping** reste à obtenir par écrit (2.7).

---

## 3) Hypothèses testables

Chaque hypothèse vient d'une source lue. Aucune ne vient d'un souvenir de l'histoire des marchés. Les chiffres « annoncés » sont ceux des sources, sur leurs marchés ; ils ne disent rien de sûr sur un CFD d'indice chez Fusion : c'est ce que les tests diront.

Avertissement honnête : dans cette famille, presque toutes les sources concluent « pas de gain après frais ». La plupart des hypothèses ci-dessous sont donc des **mesures**, des **filtres**, des **protections** ou des **variables pour le modèle**, et quelques règles de sens à tester surtout pour fermer la piste proprement.

### Conventions communes (à figer avant tout test)

- **Prix du signal** : le prix milieu, (bid + ask) / 2. Jamais le bid seul (2.6).
- **Pas de temps** : barres d'une seconde et barres d'une minute. Dans le moteur du projet, la décision se prend au premier tick d'une bougie M1 et l'exécution se fait à la première cotation nouvelle qui suit la seconde de décision (D013). Les signaux « à la seconde » décrits ici sont donc calculés sur les secondes qui précèdent ce tick. Une variante qui décide à chaque seconde doit être signalée comme telle.
- **Exécution** : achat à l'ask, vente au bid, délai d'au moins 300 ms (2.14), stop servi d'abord si l'objectif et le stop tombent dans la même seconde (S9 ; D013). Objectifs et stops en multiples du spread du moment (D016). Quatre scénarios de coûts : annoncé, base, dur, très dur (D017).
- **Coût** `c` : un aller-retour = un spread (pas de commission chez Fusion).
- **Mesure entre deux marchés** : seulement sur les barres où les **deux** marchés ont reçu une cotation nouvelle pendant la barre (S2). Entrée sur la barre suivante du marché traité (S8). Aucune série complétée par le dernier prix connu (S1).
- **Notations** :
  - `r_X(t)` : rendement du prix milieu du marché X sur la barre t, en pb.
  - `sigma_X(t)` : écart-type glissant de `r_X` sur d barres ; `z_X(t) = r_X(t) / sigma_X(t)`.
  - `beta = cov(r_F, r_L) / var(r_L)` : pente du suiveur F sur le meneur L, estimée sur la période de recherche seulement (S8).
  - `rattrapage(h) = signe(r_L(t)) × [ (p_F(t+h) − p_F(t)) − beta × (p_L(t+h) − p_L(t)) ]`, en pb (S2).
  - `asymétrie = corr(r_L(t), r_F(t+1)) − corr(r_F(t), r_L(t+1))` (S2).
  - `normale horaire(T)` : médiane, sur les 20 derniers jours valides, de l'amplitude haut-bas de la même tranche horaire de durée T (S16).
  - `activité(w)` : amplitude des w dernières minutes divisée par sa propre normale horaire (S16).
  - `spread_rel(t)` : spread du moment divisé par la médiane du spread des 300 secondes précédentes (S10).
  - `part_k(h)` : part des mouvements absolus du prix milieu sur la durée h qui dépassent k fois le coût `c` (S9).
  - `g = phi / sG` : demi-spread divisé par l'écart-type de l'écart entre le prix milieu et le prix lissé (c'est le « gamma » de S14 ; ne pas confondre avec le gamma des options de S11 et S17).
  - Win rate d'équilibre pour un objectif et un stop de même taille `d` : `(d + c) / (2 d)` (calcul fait ici : on gagne `d − c`, on perd `d + c`).
- **Témoins**, lancés avec le même code que la règle :
  - une seconde tirée au hasard le même jour dans la même fenêtre horaire (S10) ;
  - un « marché aléatoire » : chaque bougie minute est retournée en miroir autour de son ouverture avec une chance sur deux, pour tous les marchés en même temps (S3, S20, S22) ;
  - « toujours acheter » et « toujours vendre » aux mêmes moments (S3) ; des sens tirés au hasard (S25) ; des ticks à signe aléatoire (S10) ;
  - pour tout test d'avance/retard : une **copie périmée** du meneur (la même série, privée d'une partie de ses cotations), qui doit donner zéro (S2).
- **Comptage** : compter tous les tests lancés, corriger pour leur nombre, garder un holdout (S3, S8, E29). Exiger un rapport gain brut / coût d'au moins 2 avant d'aller plus loin (S3). Exiger que les réglages voisins donnent un résultat proche : un pic isolé ne compte pas (S3).
- **Échelle de coût de test** : faible = quelques heures de code sur les barres minute d'un indice ; moyen = barres d'une seconde, plusieurs indices ou plusieurs séances ; élevé = données externes (VIX, calendrier, autre courtier) ou modèle lourd.
- **Échelle de gain attendu** : faible = les sources annoncent un gain nul ou inférieur au coût ; moyen = effet réel et utile de façon indirecte (filtre, protection, taille) ; élevé = effet réel qui décide de la suite du projet.
- **Interdit** : toute règle qui a besoin d'un flux de prix plus rapide que celui du courtier, ou qui ne gagne que dans la première seconde après le mouvement d'un autre marché. Elle sort de la réserve (H15).

### H1 — Carte du « mur des coûts » : quelles durées et quelles heures laissent assez de mouvement

- **Sources** : S9 (tableau du 2.14), S8, S31, E14.
- **Mesure (pas une règle)** : pour chaque indice candidat, chaque heure de la journée et chaque durée h, calculer `part_k(h)` = part des |variation du prix milieu sur h| supérieures à k × spread.
- **À balayer** : h ∈ {1, 2, 5, 10, 15, 30 s ; 1, 2, 3, 5, 10, 15 min} ; k ∈ {1, 2, 3} ; spread dans les quatre scénarios de coûts.
- **Sens. Horizon. Heures** : aucun sens. Toutes les heures, pour choisir ensuite.
- **Annoncé** : sur l'EUR/USD avec 0,7 pip de coût, 0,4 % des mouvements d'une seconde dépassent le coût, 31,1 % à 1 minute, 51,8 % à 5 minutes ; 12,3 % dépassent deux fois le coût à 1 minute, 36,1 % à 5 minutes (S9). Sur l'or, les mouvements de 10 à 60 secondes ne paient pas le coût (S31). Sur le micro-future Nasdaq, 11 familles sur 14 ont un gain brut maximal sous le plancher de frais (E14).
- **Décision à en tirer** : ne chercher des occasions que sur les couples (indice, heure, durée) où `part_2(h)` est assez grande (seuil à balayer : 20, 30, 40 %). Cela donne aussi la taille réaliste des objectifs.
- **Échecs connus** : beaucoup de mouvement ne veut pas dire sens prévisible : une stratégie au hasard perd exactement ses frais (S8).
- **Coût de test** : faible.
- **Gain attendu** : élevé comme outil de sélection (il dit où chercher et où ne pas perdre de temps), nul comme signal.

### H2 — Amplitude prévue rapportée au spread (filtre d'entrée et variable)

- **Sources** : S16 (formule), S17, S18, S19, S15, E18, E37, E38.
- **Signal** : `prévision(T) = normale horaire(T) × activité(a)^p × activité(b)^q × c0`. S16 utilise T = 2 heures, a = 2 heures, b = 6 heures, p = 0,30, q = 0,24, c0 = 1,006. Pour le scalping on transpose à T plus court et on **ré-estime** p, q et c0 par régression log-linéaire sur la période de recherche. Puis `R = prévision(T) / spread`.
- **Règle** : n'autoriser une occasion (de n'importe quelle autre famille) que si R ≥ R_min ; sinon donner R au modèle comme variable.
- **À balayer** : T ∈ {5, 15, 30, 60 min} ; (a, b) ∈ {(T, 3T), (2T, 6T)} ; nombre de jours de la normale horaire ∈ {10, 20, 40} ; R_min par quantiles (30, 50, 70 %).
- **Variables de veille** (connues avant l'ouverture) : VIX à 9 jours au-dessus du VIX ; VIX au-dessus du VIX à 3 mois ; niveau du VIX à 1 jour ; VVIX ; gamma (S17, S18).
- **Sens. Horizon. Heures** : aucun sens. Toutes les heures.
- **Annoncé** : erreur typique de 40,1 % (recherche) et 39,5 % (holdout), contre 47,0 % et 45,6 % pour la normale horaire seule ; fourchette à 80 % de 0,59 à 1,74 fois la prévision ; 7 marchés sur 7 (S16). Séance plus large de +0,26 à +0,35 « amplitude typique » selon l'état de la courbe du VIX (S17).
- **Échecs connus** : cela prévoit la taille, pas le sens (S16, S17, S19). « Les 2 prochaines heures comme les 2 dernières » et l'ATR journalier sont de mauvais prédicteurs (64 à 71 % d'erreur : S16). S16 teste des fenêtres de 2 heures ; les durées plus courtes sont notre transposition et restent à prouver. Le VIX à 30 jours surestime (rapport 0,75 : S18).
- **Coût de test** : faible sur barres minute ; élevé pour la partie VIX (données externes).
- **Gain attendu** : moyen, indirect. Il ne crée pas d'avantage, il évite les moments où le mouvement possible est trop petit devant le spread et il sert à dimensionner objectif et stop.

### H3 — Garde de spread relatif et pause après un événement de liquidité

- **Sources** : S10 (détecteur), S20, S15, S11, S9, E37, E40.
- **Définition** (grille d'une seconde ; base = médiane des 300 secondes précédentes) :
  - L1 saut de spread : plus grand spread de la seconde ≥ m × base **et** ≥ base + a ;
  - L2 balayage à spread normal : mouvement sur 2 s ≥ 8 fois le mouvement habituel sur 2 s **et** ≥ b ;
  - L3 balayage à spread large : même mouvement avec spread ≥ 2 × base ;
  - L4 silence : d'habitude au moins 3 ticks par seconde, et maintenant 3 secondes sans tick.
  - Dans S10 (or) : m = 3, a = 0,15 dollar et b = 0,50 dollar, pour un spread normal de 0,13 dollar, soit a ≈ 1,2 fois et b ≈ 3,8 fois le spread normal (calcul fait ici). Pour un indice, a et b s'écrivent en multiples du spread normal.
- **Règle** : (a) pas d'entrée si `spread_rel` > m ; (b) pas d'entrée pendant un événement ni pendant P secondes après.
- **À balayer** : m ∈ {1,5 ; 2 ; 3} ; a ∈ {1 ; 1,2 ; 2} × spread normal ; b ∈ {3 ; 4 ; 6} × spread normal ; P ∈ {1, 2, 5, 13, 40 s} (S10 : retour à la normale en 1 s en médiane, 13 s pour 90 % des cas ; 12 s et 39 s pendant les annonces).
- **Test demandé** (question laissée ouverte par S10) : pour les mêmes occasions, comparer « entrer tout de suite » et « entrer après P secondes » : spread économisé contre mouvement manqué.
- **Sens. Horizon. Heures** : suivre ou contrer l'événement est attendu **nul** (24 cas sur 24 sans effet dans S10). Toutes les heures ; à part : les fenêtres d'annonces (H13), l'ouverture et le changement de journée (S9, S30).
- **Annoncé** : entrer pendant l'événement coûte 3 à 4 fois le spread normal (S10) ; aux annonces, spread médian de 2,00 dollars contre 0,14 (S20).
- **Échecs connus** : mesuré sur l'or seulement, flux de démonstration, seuils fixés une fois (S10). Impossible à régler sur l'historique du projet : le spread d'Exness n'est pas celui de Fusion (2.17). Le silence de ticks (L4) dépend de la cadence du flux (D005) et des pauses de séance (S32).
- **Coût de test** : moyen (ticks ; enregistrement du flux réel de Fusion pour le réglage).
- **Gain attendu** : moyen comme protection, nul comme signal.

### H4 — Rattrapage entre indices à la minute après un grand mouvement du meneur

- **Sources** : S2, S4, S3, S8, S7, E1, E4.
- **Signal** (barres 1 minute où les deux indices ont une cotation nouvelle ; meneur L, suiveur F). Trois déclencheurs tirés des sources :
  - (a) S4 : `r_L(t) > c` **et** `r_L(t) > mu(t) + k × sigma(t)`, moyenne et écart-type sur d = 20 minutes, k = 2,5 (symétrique à la baisse) ;
  - (b) S2 : `|r_L(t)|` parmi les 1 % (ou 0,1 %) plus grands de la période de recherche ;
  - (c) S3 : `|r_L|` ≥ 3 ou 4 écarts-types.
  - Variante (non testée par les sources) : exiger en plus que F n'ait pas encore bougé, `|r_F(t)| < q × |beta × r_L(t)|`, q ∈ {0,25 ; 0,5}.
- **Sens** : acheter F si L a monté, vendre F si L a baissé ; entrée à la barre suivante de F.
- **Sortie** : au temps, h ∈ {1, 2, 3, 5 min} (S2 mesure sur la minute suivante ; S3 de 1 à 60 minutes) ; stop en multiples du spread.
- **À balayer** : d ∈ {10, 20, 60 min} ; k ∈ {2 ; 2,5 ; 3 ; 4} ; paires US500 ↔ NAS100, US30 ↔ US500, GER40 ↔ EUSTX50, GER40 ↔ FRA40, US500 → GER40, **dans les deux sens** (le meneur change avec la liquidité : S2).
- **Heures** : quand les deux bourses au comptant sont ouvertes ; à part, 14h30, 15h30 et 16h00 heure de Paris, où l'avance/retard est la plus forte (S1, E1), en tenant compte de H13.
- **Annoncé** : 0,05 pb de rattrapage pour 0,26 pb de coût depuis 2022 entre futures S&P et Nasdaq (S2) ; au mieux 0,58 fois le coût sur 15 CFD (S3) ; −0,11 et −0,12 pb sur les devises (S8) ; −20,07 % par an après frais sur les actions depuis 2012, −34,04 % avec une minute d'attente (S4) ; « pas d'occasion de profit » (S7).
- **Échecs connus** : piège de la cotation périmée (le témoin « copie périmée » est obligatoire) ; l'effet diminue avec les années ; le meneur n'est pas fixe ; avec une seule jambe on porte le risque du marché entier, avec deux jambes on paie deux coûts (S3 : 4,76 pb de frais pour 1,40 pb de gain).
- **Coût de test** : moyen.
- **Gain attendu** : faible. Test utile pour confirmer le « non » sur nos données et fermer la piste.

### H5 — Mouvement isolé, non confirmé par l'indice partenaire : le contrer

- **Sources** : S8 (famille « mouvement idiosyncratique » : contrer un mouvement qui se produit sans la paire liée), S24, S7, S3.
- **Signal** : sur une fenêtre w, `|z_F| ≥ k` **et** `|z_L| ≤ 0,5`, les deux marchés ayant des cotations nouvelles. Les seuils exacts de S8 n'ont pas été relevés : ceux-ci sont à balayer.
- **Sens** : contre le mouvement de F.
- **Sortie** : au temps, h ∈ {1, 2, 5, 10 min}, ou retour au prix d'avant le mouvement ; stop de même taille que le mouvement.
- **À balayer** : w ∈ {1, 2, 5 min} ; k ∈ {2 ; 2,5 ; 3} ; mêmes paires que H4.
- **Heures** : les deux bourses au comptant ouvertes.
- **Annoncé** : sur les devises, −0,20 pb (entraînement) et −0,15 pb (validation) après spread et avant commission, sur 160 réglages (S8). L'indice partenaire n'ajoute pas d'information (S24). En 2001, les rendements d'un marché tendent à inverser ceux des minutes précédentes, mais l'effet est minuscule (S7). Dans S3, 76 cas inversent le mouvement du meneur, sans dépasser le coût.
- **Échecs connus** : un mouvement « isolé » peut venir d'une vraie nouvelle propre à l'indice (composition différente : S23).
- **Coût de test** : moyen.
- **Gain attendu** : faible.

### H6 — Écart de valeur relative entre deux indices liés (une seule jambe)

- **Sources** : S3 (10 paires couvertes par un bêta), S23, S8, S4.
- **Signal** : `e(t) = ln p_F(t) − beta × ln p_L(t)`, centré sur sa moyenne glissante de W minutes ; `z_e = e / écart-type de e sur W`. Entrée si `|z_e| ≥ k`.
- **Sens** : contre l'écart, sur F seul (vendre F si `z_e` > k, acheter si `z_e` < −k).
- **Sortie** : retour de `z_e` à zéro, ou durée maximale H ; stop en multiples du spread.
- **À balayer** : W ∈ {30, 60, 120, 390 min} ; k ∈ {2 ; 2,5 ; 3} ; H ∈ {15, 30, 60 min} ; paires GER40/EUSTX50, GER40/FRA40, US500/NAS100, US500/US30.
- **Heures** : les deux bourses au comptant ouvertes.
- **Annoncé** : CAC/FTSE 1,40 pb brut pour 4,76 pb de frais ; EUR/USD contre GBP/USD 1,95 pour 1,88 ; aucun des 160 tests n'atteint un t net de 1,5 (S3). Le DAX ne rattrape pas le FTSE dans la journée (S23). Retour d'écart entre paires de devises : −0,66 et −0,24 pb (S8).
- **Échecs connus** : l'écart vient de la composition des indices, pas d'un retard (S23) ; une jambe = risque de marché, deux jambes = double coût.
- **Coût de test** : moyen.
- **Gain attendu** : faible.

### H7 — Suiveur hors séance : mesurer, ne pas trader

- **Sources** : S3, S29, E24, E25, S28, E23.
- **Mesure** : pour chaque indice et chaque tranche de deux heures, l'`asymétrie` à 1 minute avec le marché ouvert à ce moment-là (cotations nouvelles des deux côtés seulement), la part de minutes sans cotation nouvelle, et le spread.
- **Pourquoi pas une règle** : dans S3 le meilleur rapport gain/coût est 0,58 avec des frais comptés 2,5 fois plus cher hors séance. Hors séance, le prix du CFD peut être calculé à partir d'autres marchés (S29) : en profiter reviendrait à exploiter la cotation du courtier, ce que Fusion interdit (S28).
- **Usage** : une variable « bourse au comptant ouverte ou fermée » pour l'indice traité et pour ses voisins ; retirer du réservoir les heures hors séance si le coût y est trop haut (H1).
- **Coût de test** : faible.
- **Gain attendu** : faible ; négatif si on en faisait une règle.

### H8 — Rafale sur les ticks : suivre ou contrer

- **Sources** : S9 (grille complète), S8, S10, S31, S12, S15, E17.
- **Signal** (grille d'une seconde) : le prix milieu a bougé d'au moins D en L secondes.
- **Sens** : deux versions, « suivre » la rafale et la « contrer ».
- **Sortie** : durée maximale de 1 à 15 minutes ; plans de sortie : objectif et stop fixes en multiples du spread, sortie au temps, stop suiveur.
- **À balayer** : L ∈ {5, 15, 30, 60 s} ; D ∈ {1,5 ; 3 ; 5 ; 7} × spread (S9 : 1 à 5 pips pour un coût de 0,7 pip, soit environ 1,4 à 7 fois le coût, calcul fait ici) ; durée maximale ∈ {1, 2, 5, 15 min} ; par tranche horaire.
- **Annoncé** : sur 1 443 réglages, aucun n'est gagnant à la fois en entraînement et en test ; moyenne −0,71 et −0,72 pip par trade, soit le coût ; les 15 meilleurs en entraînement passent de +0,19 à −1,45 pip (S9). En barres 5 minutes : −0,20 et −0,17 pb (S8). Après un balayage sur l'or : pas de sens (S10). Sans frais, un retour apparaît après de grandes poussées à l'échelle d'une minute à une demi-heure sur le SPY (S12).
- **Échecs connus** : « les sorties ne peuvent pas réparer des entrées sans avantage » (S9) ; des milliers de réglages = correction obligatoire pour le nombre de tests.
- **Coût de test** : moyen.
- **Gain attendu** : faible seul. Intérêt : c'est un réservoir d'occasions très nombreuses, dont le taux de réussite de base attendu est celui du hasard ; c'est au modèle d'IA (avec les variables du point 5) de dire lesquelles valent mieux, si certaines valent mieux.

### H9 — Persistance des signes et surface « poussée → réponse » (mesure, puis variables)

- **Sources** : S13, S12, S15, E9, S7.
- **Mesure 1** : nettoyer les ticks en fusionnant les états de cotation trop brefs (E9 : moins de 1 ms sur les actions ; pour notre flux, durée minimale à balayer). Garder les changements non nuls du prix milieu. Calculer l'autocorrélation d'ordre 1 des signes des rendements par blocs de ℓ changements, ℓ ∈ {1, 2, 5, 10, 20, 50, 100}.
- **Mesure 2** : poussée `p(L) = m(t) − m(t − L)`, réponse `r(L) = m(t + L) − m(t)`, poussée normalisée `z_p` ; moyenne de la réponse par tranche de `z_p`, **en pb et en multiples du spread**, pour L en temps ∈ {5 s, 30 s, 1, 5, 15, 30 min} et en nombre de ticks.
- **Règle candidate** (seulement si la réponse moyenne dépasse deux fois le coût) : contrer les poussées avec `|z_p|` entre 1,3 et 3 à l'échelle L où le retour apparaît ; sortie après L.
- **Annoncé** : autocorrélation des signes de +0,05 à +0,24 tick par tick sur le SPY et les actions à petit pas, encore +0,03 à +0,06 pour des blocs de 100 transactions (S13) ; retour après les grandes poussées pour L d'environ 5 000 à 150 000 événements (S12) ; réponse négative à une seconde dans plus de 95 % des estimations (S15). **Aucune** de ces sources ne donne un gain en pb ni ne compte de frais.
- **Échecs connus** : mesures faites sur le SPY et le future S&P, pas sur un flux de courtier ; le temps « en événements » dépend de la cadence du flux, qui a changé dans nos données (D005) ; les états brefs faussent tout (E9).
- **Coût de test** : moyen.
- **Gain attendu** : faible (variables de contexte), à confirmer.

### H10 — Bande de retour du prix milieu : mesurer `g` d'abord

- **Sources** : S14 (théorie), S15, S1.
- **Définition** : `m*(t)` = moyenne mobile exponentielle du prix milieu, de demi-vie tau (S14 ne dit pas comment estimer le prix « efficient » : ce choix est le nôtre) ; `G = m − m*` ; `sG` = écart-type de G sur l'heure écoulée ; `phi` = demi-spread ; `g = phi / sG` ; bande `theta* = (phi + racine(phi² + 4 sG²)) / 2` (solution de `theta × (theta − phi) = sG²`, calcul fait ici).
- **Étape 1 (mesure)** : calculer `g` par indice et par heure. Le rythme de gain théorique contient le facteur `exp(−theta*² / (2 sG²))`, qui vaut 0,27 pour g = 1, 0,054 pour g = 2 et 0,004 pour g = 3 (calcul fait ici). Si `g` dépasse 2, abandonner.
- **Étape 2 (règle, seulement si g est petit)** : acheter quand G ≤ −theta*, vendre quand G ≥ +theta*. Sortie : retour de G à zéro, ou durée maximale ; stop en multiples du spread.
- **À balayer** : tau ∈ {2, 5, 10, 30 s} ; durée maximale ∈ {30 s, 1, 2, 5 min} ; seuil = theta* × {0,8 ; 1 ; 1,2} (l'optimum pardonne : S14).
- **Sens. Horizon. Heures** : contre l'écart ; quelques secondes à quelques minutes ; heures où le spread est le plus bas.
- **Annoncé** : rien de chiffré, « rien n'est calibré » (S14). « Trader dès que l'écart couvre le spread rapporte zéro. »
- **Échecs connus** : l'écart n'est pas observable ; une moyenne mobile prend une vraie tendance pour une « erreur » ; sur le future S&P un choc se dissipe en une seconde (S15) et l'écart de cotation après un saut reste sous un demi-tick (S1) : avec 300 ms de délai et un spread payé en entier, il reste peu.
- **Coût de test** : faible pour la mesure, moyen pour la règle.
- **Gain attendu** : faible.

### H11 — Vitesse et déséquilibre des ticks comme filtre

- **Sources** : S21, S22, S31, S11, S32, E19, E26, E27, E28, E29, E30, E31, E39.
- **Définition** :
  - vitesse `v(t)` = nombre de ticks des w dernières secondes divisé par sa normale horaire (médiane des 20 derniers jours, même tranche) ;
  - déséquilibre `imb(t)` = (hausses − baisses) / (hausses + baisses) parmi les N derniers changements du prix milieu ;
  - déséquilibre de cotation = (mises à jour du bid seul − mises à jour de l'ask seul) / total (E31).
- **Règle** : occasion si `v ≥ v_min` **et** `|imb| ≥ i_min` ; sens = signe de `imb` (version « suivre ») ou l'inverse (version « contrer »). Entrée **au prix disponible au moment où le filtre est vrai**, jamais à un niveau antérieur (S21).
- **Sortie** : durée ∈ {30 s, 1, 2, 5 min} ou objectif et stop en multiples du spread.
- **À balayer** : w ∈ {5, 15, 60 s} ; N ∈ {10, 20, 50} ; v_min ∈ {1,5 ; 2 ; 3} ; i_min ∈ {0,4 ; 0,6 ; 0,8}.
- **Annoncé** : rien de positif. Momentum de ticks perdant après frais (S31) ; rafale de flux d'ordres réel : pile ou face (S11) ; substitut du flux d'ordres sur flux de détail : 0 test sur 128 après correction (E29) ; règle du tick juste à 66 %, et à 29 % seulement pour les baisses de cotation (E28).
- **Échecs connus** : le « filtre d'activité » qui fabrique 60 % de win rate par erreur d'exécution (S21) ; le nombre de ticks mesure le réglage du flux du courtier (D005, E19, E39) ; un compteur tenu dans `OnTick` diffère entre test et réel (S32) ; volume de ticks nul sur de longues plages (S22).
- **Coût de test** : moyen.
- **Gain attendu** : faible.

### H12 — Désordre (entropie) du flux de ticks → amplitude à venir, et une règle « flux ordonné + mouvement naissant »

- **Sources** : E18 (lu de seconde main), S13, S16.
- **Définition** : chaque seconde reçoit un état = sens du mouvement × tranche d'activité (5 tranches ; faute de volume réel, on prend le nombre de ticks), soit 15 états. Sur 120 secondes glissantes, on calcule l'entropie des transitions d'un état au suivant. Variable = rang de cette entropie dans sa distribution récente.
- **Hypothèse** : entropie très basse (flux très ordonné, sous le 5ᵉ centile) → mouvement absolu plus grand dans les 5 minutes suivantes. L'entropie seule ne donne aucun sens.
- **Usage principal** : variable pour la taille (objectif, stop, R de H2).
- **Règle candidate, transposée de E18** : entrée quand l'entropie est sous son 5ᵉ centile **et** l'activité au-dessus de son 95ᵉ centile **et** le mouvement des 5 dernières minutes est compris entre A et B. Sens : celui du mouvement des 5 dernières minutes. Sortie : stop S, objectif fixé sur la période de recherche, ou 300 secondes au plus tard. Dans E18 : A = 5 pb, B = 20 pb, S = 5 pb, pour un coût de 0,57 pb par aller-retour, soit environ 9, 35 et 9 fois le coût (calcul fait ici) ; pour un indice, A, B et S s'écrivent en multiples du spread.
- **À balayer** : fenêtre ∈ {60, 120, 300 s} ; seuil d'entropie ∈ {5ᵉ, 10ᵉ, 20ᵉ centile} ; horizon ∈ {1, 5, 15 min} ; pour la règle : A ∈ {5, 9, 15} × spread, B ∈ {20, 35, 50} × spread, S ∈ {5, 9, 15} × spread, durée maximale ∈ {120, 300, 600 s}.
- **Annoncé** (E18) : 15,3 pb de mouvement absolu sur 5 minutes contre 5,29 pb en moyenne (2,89 fois plus) ; sens juste à 45,0 % seulement. La règle annonce +1 125,6 pb sur 240 trades hors échantillon, soit environ +4,7 pb par trade (calcul fait ici), avec moins d'un trade gagnant sur deux : le gain vient de quelques grands mouvements. 38,5 % du gain vient d'une seule journée.
- **Échecs connus** : 36 jours, un seul actif, un seul régime de volatilité, exécution supposée immédiate à coût fixe, source lue par un compte rendu automatique ; il faut du volume réel, que nous n'avons pas (le nombre de ticks le remplace mal : 2.11). Un win rate sous 50 % va à l'opposé de ce que vise ScalpIA.
- **Coût de test** : moyen.
- **Gain attendu** : faible à moyen pour la taille du mouvement ; faible pour la règle, tant la source est fragile. C'est pourtant la seule règle de sens lue dans cette famille qui annonce un gain net sur des données récentes sans demander une vitesse d'exécution hors de portée : elle mérite un test, avec tous les témoins et le test du délai (H15).

### H13 — Fenêtres d'annonces : pas d'entrée, et variables de calendrier

- **Sources** : S2, S7, S15, S19, S20, S25, S10, S11, E1.
- **Définition** : un calendrier des publications programmées, chargé comme un fichier de données officiel et connu à l'avance (pas de mémoire). Variables : minutes avant la prochaine publication, minutes depuis la dernière, type de publication. Règle : aucune nouvelle entrée de x minutes avant à y minutes après.
- **À balayer** : x ∈ {1, 2, 5 min} ; y ∈ {1, 2, 5, 15, 30 min}.
- **Sens** : aucun.
- **Annoncé** : le saut se fait dans la minute (S7) ; l'agitation en excès s'efface en 15 à 30 minutes (S2) ; aucun marché ne mène dans les 20 minutes qui suivent (S2) ; la liquidité se retire juste avant (S15, S11) ; le spread met 12 s (médiane) à 39 s à revenir (S10) ; exécution 4,20 dollars au-delà du niveau sur l'or (S20) ; pas de sens exploitable (S19 : 29 tests sur 580 = le hasard ; S25).
- **Test utile** : comparer les autres familles dans et hors de ces fenêtres ; vérifier si l'heure qui suit, plus agitée (2,7 à 3,0 fois l'habituel après le communiqué de la Fed : S19) avec un spread redevenu normal, offre plus de mouvement par unité de coût (lien avec H1 et H2).
- **Échecs connus** : tester sur barres minute avec exécution « au niveau » fabrique de faux gains (S20).
- **Coût de test** : moyen (calendrier à charger).
- **Gain attendu** : moyen comme protection.

### H14 — VIX, taux et dollar comme signal de sens : attendu nul

- **Sources** : S6, S25, S22, S24, S17, S18, E8, E12, E13, E35, E36.
- **Signal candidat** : rendement d'un marché lié (VIX, taux américains, dollar) sur les 1 à 5 dernières minutes → sens de l'indice sur les 1 à 5 minutes suivantes.
- **À balayer** : fenêtre du signal ∈ {1, 2, 5 min} ; horizon ∈ {1, 2, 5, 15 min}.
- **Annoncé** : les futures VIX mènent les futures S&P de moins de 2 secondes et le gain est « mangé par les frais » (S6) ; les adjudications du Trésor ne donnent pas mieux que le hasard (S25) ; les variables de marchés voisins ne donnent rien de net (S22) ; à 5 minutes, la volatilité part des actions vers les obligations et le dollar, pas l'inverse (E12) ; la corrélation VIX-S&P à la minute est d'environ −0,50, dans la même minute (E35) ; l'indice au comptant est en retard sur son propre future (E36), mais le CFD est construit sur le future (E24).
- **Usage** : contexte de volatilité (H2), pas de règle de sens.
- **Échecs connus** : synchronisation des horloges entre sources de données ; effet Epps.
- **Coût de test** : élevé (données externes).
- **Gain attendu** : faible.

### H15 — Contrôle « pas d'arbitrage de latence » : le test du délai (garde-fou obligatoire)

- **Sources** : S28, E23, E19, E20, E21, E22, S5, E1, S2, S4, S9.
- **Définition** : pour chaque règle de la réserve et pour le robot final, quatre mesures :
  1. le gain avec un délai d'exécution de 0, 300, 1 000 et 2 000 ms (et avec une minute d'attente pour les règles à la minute : S4) ;
  2. la durée de détention : part des trades fermés en moins de 5 s, de 60 s, de 5 minutes ;
  3. le « markout » : mouvement du prix milieu dans le sens du trade à +100 ms, +1 s, +5 s et +30 s après l'entrée ;
  4. la part des entrées prises dans la seconde qui suit un saut d'un marché lié (si la donnée existe).
- **Rejet** : toute règle dont le gain à 300 ms disparaît à 1 ou 2 secondes (comme dans S2 : 0,27 pb à temps, 0,07 pb une seconde plus tard), dont l'essentiel du gain est déjà dans le markout à +1 s, ou dont les trades se concentrent sous quelques secondes.
- **Pourquoi** : c'est le profil que les courtiers surveillent (E20, E22), c'est interdit chez Fusion (S28, E23), et c'est le profil exact de la seule stratégie gagnante de S5 (plus de 80 % de trades gagnants, durée médiane d'une seconde).
- **Échecs connus** : un bon scalpeur honnête peut présenter certains de ces signes (E22) : d'où l'intérêt de garder ces mesures comme preuve.
- **Coût de test** : faible (à intégrer au moteur).
- **Gain attendu** : aucun gain direct ; protection du compte et de l'honnêteté des résultats.

### Ordre de test conseillé

1. **H1** (carte des coûts) : elle dit sur quels indices, heures et durées chercher.
2. **H15** (test du délai) : à intégrer au moteur avant toute règle.
3. **H2** (amplitude prévue / spread) puis **H3** (garde de spread) : les deux filtres les mieux appuyés par les sources.
4. **H8** et **H11** : réservoir d'occasions sur ticks, jugées par le modèle.
5. **H10** (mesure de `g`), **H9** et **H12** : mesures et variables.
6. **H4**, **H5**, **H6** : pour fermer proprement la piste « avance/retard à la minute ».
7. **H13** (annonces), puis **H14** si des données externes sont disponibles.
8. **H7** : mesure seulement, jamais une règle.

---

## 4) Échecs et pièges documentés

**Pièges de mesure de l'avance/retard**

1. **Effet Epps.** Une corrélation faible à très haute fréquence ne signale ni un marché « délié » ni un écart à trader : 99,9 % en journalier, environ 20 % tick par tick pour le même couple (E2 ; E32, E33, E34).
2. **Cotation périmée.** Un marché coté moins souvent paraît toujours « en retard » : +7,4 pp pour une simple copie privée d'une partie de ses cotations (S2). Remède : ne mesurer que sur les barres où les deux marchés ont une cotation nouvelle, et lancer le témoin « copie périmée ».
3. **Faux meneur du test de Granger** : 11 années sur 11 sur des données sans aucune avance (S2).
4. **Série complétée par le dernier prix connu** : l'actif le plus actif semble mener (S1).
5. **Sens de l'avance qui change** avec l'échelle de temps, l'horodatage (E7) et, d'une année à l'autre, avec la liquidité (S2).
6. **Clôtures non synchrones** entre deux marchés : entrer sur la barre suivante du marché traité (S8).
7. **États de cotation très brefs** qui gonflent les enchaînements d'un facteur trois (E9).

**Pièges de gain**

8. **Gain « au prix milieu »** qui s'inverse dès qu'on paie le spread : +0,40 pb devient −2,73 pb (S1) ; même constat dans S5 et S6.
9. **Une seconde, ou une minute, de retard efface tout** : 0,27 pb devient 0,07 pb (S2) ; −34,04 % par an avec une minute d'attente (S4) ; les meilleurs trades durent moins de 300 ms (E1).
10. **L'effet s'use avec les années** : plus de 120 % par an, puis 14,66 %, puis négatif après frais depuis 2012 (S4) ; 1,86 pp d'avance en 2016-2019, zéro en 2022-2026 (S2).
11. **Suiveurs hors séance** : cotations rares, périmées ou calculées par substitution (S3, S29) ; ce qui ressemble à une avance/retard est la façon de coter du courtier.
12. **Win rate élevé et perte d'argent** : 54 à 70 % de trades gagnants et perte par trade ; 80 % de gagnants et −6 % (S8) ; 83,83 % de gagnants avec des gains de 1,79 euro et des pertes de 8,20 euros (S5). Pour ScalpIA, qui vise un win rate élevé : juger sur le gain net par trade, jamais sur le win rate seul.
13. **Taille n'est pas sens** : tout ce qui prévoit bien (heure, activité, VIX, annonces, entropie) prévoit l'amplitude et rien sur la direction (S16, S17, S18, S19, E18).
14. **Même un vrai carnet d'ordres ne suffit pas** : 0,18 tick prévu sur une minute pour un coût de 3,2 ticks en CFD (S11) ; −0,87 pip après frais (S9). Et la profondeur affichée par un courtier de détail peut être une échelle fixe sans information (S9).
15. **Ordres limites chez un courtier de CFD** : ils sont servis comme des ordres déclenchés, sans capter le spread ; le premier jour de l'essai, le prix a ensuite continué contre la position (−0,14 pip à 30 s, −0,22 pip à 2 minutes : S9).
16. **Les sorties ne réparent pas une entrée sans avantage** : 90 variantes de stop suiveur, aucune gagnante (S9).
17. **Pics isolés et journées isolées** : un seul réglage gagnant entouré de voisins nuls (S3) ; 38,5 % du gain venant d'un seul jour (E18) ; un candidat battu par « toujours acheter » en holdout (S3).
18. **Résultats non transposables** : les tests sur ticks portent sur l'or (S10, S20, S31) et l'EUR/USD (S8, S9) ; « les indices ne sont pas testés faute de ticks » (S10).

**Pièges de test**

19. **Barres minute au bid seul** : le spread n'y est pas visible (S3, S19, S22).
20. **Exécution « au niveau »** sur barres minute, surtout aux annonces : +0,40 R en test, +0,47 R sur un marché aléatoire avec le même code, −4,32 pb sur ticks réels pour la stratégie d'encadrement (S20).
21. **Filtre d'activité avec regard vers l'avant** : 59,8 % de win rate par erreur d'enregistrement de l'entrée (S21).
22. **Ticks générés du testeur MT5** : un spread fixe par minute, parfois le plus petit de la minute ; ticks générés substitués sans avertissement clair aux ticks réels (S30).
23. **Le robot ne reçoit pas tous les ticks en direct** et les horloges du testeur ne sont pas celles du réel (S32).
24. **Cible faite de prix moyennés** (VWAP de la barre suivante) : prévisible à 72 % et non négociable (E15).
25. **Indicateurs trompeurs** : corrélation de niveaux de prix supérieure à 0,9996 pour un modèle qui ne bat pas « pas de changement » ; classement dans la journée qui récompense une règle triviale (S27).
26. **Frais ignorés** dans beaucoup d'articles (S12, S13, E10, E11, E17) : on ne peut rien en conclure pour le trading.
27. **Nombre de tests** : 29 tests sur 580 significatifs à 5 % = le hasard (S19) ; 14 réglages gagnants en entraînement et 72 en test, aucun en commun (S9) ; 0 sur 1 442 (S8) ; 0 sur 128 après correction (E29).

**Pièges propres aux ticks d'un courtier de détail**

28. **Flux bridé et différent d'un courtier à l'autre et d'un terminal à l'autre** (E19, E39) ; le nombre de ticks mesure d'abord le réglage du flux (D005).
29. **Volume de ticks** : nul sur de longues plages (S22) ; relation avec le vrai volume instable et vérifiée seulement à l'heure (E26, E27).
30. **Données du projet** : ticks et spread d'Exness, pas de Fusion (D003, D005, D006). Les signaux fondés sur la cadence des ticks ou sur les sauts de spread ne sont pas garantis chez Fusion (2.17).
31. **Latence** : elle se mesure avec de vrais ordres, pas avec un ping (E19) ; 224 à 397 ms entre ordre et exécution chez un courtier de détail (S9). La « marge » ajoutée au ping dans le projet doit couvrir cet ordre de grandeur.

**Pièges de contrat**

32. **Arbitrage de latence interdit** chez Fusion ; un « retard de cotation » y est une « Erreur Matérielle » dont on ne doit pas bénéficier (S28, E23).
33. **Scalping** : permis selon la FAQ, cité parmi les fautes possibles dans un autre document, défini comme « positions fermées en moins de cinq minutes » par l'entité européenne, robots soumis à accord écrit (S28, E23). À vérifier pour l'entité réelle du compte.
34. **Faux positif** : un scalpeur honnête peut ressembler à un arbitragiste aux yeux du courtier (E22). Garder les mesures de H15 comme preuve.

---

## 5) Variables utiles pour le modèle d'IA (features)

Toutes sont calculables à partir des seuls ticks bid/ask de l'indice traité, sauf mention contraire. Aucune ne doit utiliser un prix ou une information qui n'existe pas encore au moment de la décision (S21). Les sources disent que ces variables prévoient surtout la **taille** du mouvement et le **coût** ; il ne faut pas en attendre un sens.

**A. État du coût et du spread**

- `spread_rel` : spread du moment / médiane du spread des 300 secondes précédentes (S10).
- Spread en pb du prix, et en multiples du spread annoncé.
- Secondes écoulées depuis le dernier saut de spread ; nombre de sauts sur les 5 et 30 dernières minutes (S10).
- Spread de la période précédente, comme annonce de volatilité (E37, E38).
- `R` = amplitude prévue / spread (H2 ; S16).
- `part_k(h)` de la tranche horaire, lue dans la carte de H1 (S9).
- Indicateur « première minute de la journée de trading » et « changement de journée » (S9, S30).

**B. Activité et amplitude**

- `normale horaire(T)`, `activité(2T)`, `activité(6T)`, `prévision(T)` (S16).
- Amplitude des 1, 5 et 15 dernières minutes rapportée à sa normale horaire.
- Vitesse des ticks rapportée à **sa propre normale récente** (jamais le nombre brut : D005, E19).
- Âge de la dernière cotation, en secondes ; indicateur de silence de ticks (S10, S32).
- Rang de l'entropie des transitions d'états sur 120 secondes (E18).
- Moment du plus haut et du plus bas à l'intérieur de la minute précédente (E15 : gain faible, +0,4 point d'exactitude sur une cible non négociable).

**C. Direction des ticks (peu d'espoir, coût de calcul faible)**

- Déséquilibre `imb` des N derniers changements du prix milieu (E28 : fiabilité limitée).
- Autocorrélation d'ordre 1 des signes sur les dernières minutes, pour ℓ = 1 et ℓ = 10 (S13).
- Poussée normalisée `z_p(L)` à plusieurs échelles, de quelques secondes à 30 minutes (S12).
- Rendement de la dernière seconde et des 5 dernières secondes (retour à une seconde : S15).
- Écart au prix lissé en unités de `sG` et en demi-spreads ; valeur de `g` (S14).
- Taille de la dernière rafale en multiples du spread, et temps écoulé depuis (S9).
- Temps écoulé depuis le dernier « changement de direction » de seuil theta (E17 ; la règle de base construite dessus perd, même sans frais).

**D. Contexte entre marchés (seulement avec des cotations nouvelles des deux côtés)**

- Bourse au comptant ouverte ou fermée, pour l'indice traité et pour ses voisins (S3).
- Corrélation glissante des rendements 1 minute avec l'indice partenaire sur 30 et 60 minutes (elle change autour des annonces : S7, S2).
- Rendement normalisé du partenaire sur 1 à 5 minutes ; écart de valeur relative `z_e` (S3, S8).
- Indicateur « mouvement confirmé par le partenaire » ou « isolé » (S8, S24).
- Âge de la dernière cotation du partenaire (garde contre le piège de la cotation périmée : S2).
- Mise en garde : les variables de marchés voisins n'ont rien donné de net dans S22, et « l'indice partenaire ne contient aucune information » de plus dans S24. À garder comme contexte, sans attente.

**E. Contexte de volatilité connu avant l'ouverture (données externes, journalières)**

- VIX à 9 jours au-dessus du VIX ; VIX au-dessus du VIX à 3 mois (S17).
- Niveau du VIX à 1 jour, du VIX à 9 jours, du VIX (S18).
- VVIX (tiers haut ou non) ; gamma des teneurs de marché (tiers bas ou non) (S17, S11).
- Toutes ces valeurs sont celles de la veille : pas de regard vers l'avant.

**F. Calendrier et heure**

- Minutes avant la prochaine publication programmée, minutes depuis la dernière, type de publication (S2, S7, S15, S19).
- Minute qui précède une publication (S7, S11).
- Jour d'adjudication du Trésor américain (S25 : un peu plus d'activité, pas de sens).
- Heure de la journée ; minutes depuis l'ouverture et avant la clôture de la bourse au comptant (S1, E3, S15).

**G. Étiquettes et garde-fous (pas des variables d'entrée)**

- Étiquette d'apprentissage = résultat **net** de l'occasion aux règles d'exécution du projet (ask à l'achat, bid à la vente, délai, stop prioritaire). Jamais un prix moyenné (E15), jamais le prix milieu (S1).
- Markout à +1 s et +5 s, durée de détention, sensibilité au délai : diagnostics de H15, à suivre pour chaque version du modèle.
- Témoins à entraîner aussi : marché aléatoire et sens aléatoires (S22 : le modèle sur marché aléatoire donne la référence du « rien »).

---

## 6) Pistes non trouvées ou non vérifiées

- **Aucune étude de l'avance/retard à la seconde entre CFD d'indices chez un courtier de détail.** S3 dit explicitement ne pas avoir testé la seconde ni les conditions de calendrier.
- **Aucune mesure du retard des cotations d'indices de Fusion** par rapport aux futures. Nous ne la ferons pas pour en profiter (interdit) ; elle servirait seulement à savoir de quoi rester éloigné.
- **Aucune étude sur ticks de CFD d'indices** : S10 porte sur l'or, S9 sur l'EUR/USD. Tout ce qui concerne les sauts de spread, les rafales et les silences reste à mesurer sur indices.
- **Transposition de la prévision d'amplitude (S16) à des fenêtres de 5 à 60 minutes** : non testée par la source.
- **« Attendre après un saut de spread fait-il gagner plus que cela ne coûte ? »** : non mesuré (S10 le dit).
- **Surface « poussée → réponse » (S12) en pb sur un indice** : la source ne donne ni pb ni frais.
- **Yen et Nikkei, dollar et indices, taux et indices en intrajournalier** : aucune source chiffrée et positive trouvée ; seulement des résultats nuls (S25, S22) et un sens de transmission inverse (E12).
- **DAX contre Euro Stoxx** : seulement à la microseconde (E5) et sur des données minute de 2001 (S7). Rien de récent à la minute.
- **Sources non lues en entier** : la thèse et l'article d'Alsayed et McGroarty (E1) et l'article de Dao (E2) n'ont pas pu être ouverts ; nous n'avons pas insisté (règle D004). Les documents juridiques de Fusion n'ont été lus que par extraits (E23) : l'entité du compte et le texte en vigueur sont à vérifier. L'article sur l'entropie (E18) n'a été lu que par un compte rendu automatique. La version publiée de S5 n'a été vue que dans un résultat de recherche. Les versions PDF en allemand des pages de Krüger n'ont pas été lues.
- **Auteurs non relevés** pour E32, E33, E34 et E38 (non affichés dans les extraits).
- **Chiffres écartés faute de revérification** : une plage de corrélations à 5 minutes entre actions, obligations et dollar (E12) et deux chiffres de latence d'un article MQL5 (E41).
- **Flux réel de Fusion** : cadence des ticks, profil horaire du spread, existence d'un spread minimal (mécanisme décrit chez un autre courtier, E25) : inconnus tant qu'ils ne sont pas enregistrés sur le compte.
- **Instruments de Fusion sur le VIX, le dollar ou les obligations** : non vérifié.
