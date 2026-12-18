# Retour à la moyenne intrajournalier, VWAP et excès — recherche documentaire

Projet ScalpIA. Fichier de sources pour l'étape 3 (réserve d'occasions de scalping) et l'étape 4 (modèle d'IA).
Recherche faite le 18 décembre 2026.

Famille étudiée : le retour à la moyenne dans la journée sur indices boursiers. Retour au VWAP, excès puis retour, bandes de Bollinger, RSI court, z-score de l'écart au VWAP, rebond après un mouvement extrême de quelques minutes, liquidité et rebond ; quand cela marche (régime calme) et quand cela échoue (tendance).

## Comment lire ce fichier

- Tous les chiffres viennent de sources lues pendant cette session. Pour chaque source, la colonne « Lu » dit ce qui a vraiment été lu. Rien n'a été complété de mémoire.
- Ce sont les chiffres des auteurs, pas ceux du projet. Aucun n'est un résultat de test ScalpIA. Chaque hypothèse doit être mesurée sur les ticks du projet (REGLES §6).
- Aucune règle ne vient de souvenirs de l'histoire des marchés. Chaque règle renvoie à une source : S1, S2, … pour les sources lues ; E1, E2, … pour les extraits courts et les résumés.
- Quand un calcul a été fait ici à partir des chiffres d'une source (une division, un seuil), c'est écrit : « calcul fait ici ».
- Vocabulaire :
  - 1 pb (point de base) = 0,01 % du prix. « Brut » = avant frais, « net » = après frais. « Win rate » = part des trades gagnants.
  - « Contrer » (en anglais *fade*) = vendre ce qui vient de monter, acheter ce qui vient de baisser, en pariant sur un retour.
  - « VWAP » = prix moyen de la séance pondéré par le volume. « SD » = écart-type. « Bande 2 » = VWAP ± 2 SD. « Pas de bande » = 1 SD.
  - « PF » (profit factor) = total des gains divisé par total des pertes ; sous 1, la règle perd.
  - « R » = le risque d'un trade (distance jusqu'au stop) ; +0,05R = gain moyen égal à 5 % du risque.
  - « t » = force statistique d'un résultat ; autour de 2 c'est le minimum habituel.
- Recherche faite : 18 requêtes variées (alphaXiv, Exa, Tavily), lecture directe des pages et des PDF. 31 sources lues en entier ou en grande partie (22 en entier), plus 24 extraits ou résumés.

## L'essentiel en dix points

1. Contrer les bandes du VWAP, de Bollinger, du RSI ou d'erreur standard sur un indice : tous les tests sérieux lus perdent après frais, et la plupart perdent déjà avant frais, en barres de 1, 2, 5 et 15 minutes (S1, S3, S4, S5, S7, S8, S10, S11, S12).
2. Le win rate trompe. Ces règles affichent 61 à 72 % de trades gagnants et perdent quand même, jusqu'à vider le compte (S4, S5, E7). Les gains sont petits parce que le VWAP ou la bande médiane vient vers le prix ; les pertes sont grandes.
3. Le gain brut par signal est sous 1 pb : −0,43 à −0,54 pb sur le Nasdaq en 1 minute (S3), −0,8 à +0,8 pb sur des CFD d'indices en 15 minutes (S1). Un aller-retour coûte 1,6 à 3,4 pb dans l'étude sur CFD (S1).
4. À l'échelle des minutes, les petits mouvements se retournent un peu et les mouvements forts continuent (S18). Sur CFD d'indices américains, les signaux de bande avec un RSI extrême vont plus souvent jusqu'au stop (S11). « Être étiré de 2 écarts-types sur le Nasdaq en 1 minute n'est pas assez rare pour vouloir dire épuisé » (S3).
5. Au contact d'une bande, c'est pile ou face : le prix revient d'abord dans 44 à 54 % des cas, et cela se décide en 24 à 53 secondes (médiane). Un scalp 1:1 est sous son seuil de rentabilité dans presque tous les marchés (S2, S12).
6. Le prix revient souvent au VWAP avant la clôture (74 à 84 % sur le S&P), mais lentement (médiane 28 à 42 minutes), et le niveau du VWAP est atteint moins souvent qu'un niveau « miroir » placé à la même distance de l'autre côté (S2, S6). Les chances changent avec le contexte : début de séance, pente du VWAP, 30 premières minutes étroites, nuit calme, bande basse (S2).
7. Indices européens : après ±2 SD du VWAP le prix continue. Indices américains : léger retour d'ici la clôture. Aucun de ces tests ne passe après frais (S1).
8. Presque tout ce qui est positif vient du côté achat, donc de la hausse des indices sur la période testée ; la vente perd (S13, S12, S9, S16). Un bon témoin doit partir du même état d'entrée que le signal (S13).
9. Régime : une séance calme ne rend pas le fade gagnant (la séance d'Asie est la pire : S10). Une première heure large donne 31,5 % de jours de tendance contre 8,5 % après une première heure étroite (S30). VIX haut ou en hausse : moins de jours de range (S29). C'est « une inclinaison, pas un interrupteur ». Le vrai rebond documenté suit des mouvements très rares (6 à 10 fois la volatilité normale de l'heure) et seulement sur des actions, pendant que le spread s'élargit (S23, S24).
10. Pour ScalpIA : cette famille ne donne aucune règle gagnante prête à l'emploi. Elle donne (a) un réservoir d'occasions très nombreuses (contacts de bandes : 8 à 18 par jour dans S3 et S12) dont l'issue est presque 50/50, (b) des variables de contexte qui déplacent les chances, (c) des garde-fous de test. Le modèle d'IA devra faire passer le win rate d'environ 50 % au-dessus du seuil `(d + c) / (2d)`. Jusqu'ici, les filtres ont surtout donné « moins de trades, pas moins de perte par trade » (S7, S11, S31).

---

## 1) Sources lues

Fiabilité : « élevée » = revue scientifique à comité de lecture ; « moyenne » = prépublication ou document de travail avec méthode claire ; « moyenne-faible » = site de praticien avec méthode décrite ; « faible » = extrait court, site vendeur ou résultats sans frais.

| N° | Titre | Auteurs, année | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| S1 | VWAP and Indicators Intraday: Outside Bitcoin, Nothing Is Left After Costs | T. Krüger (Krüger Algorithms), 27 sept. 2026 | https://kruegeralgorithms.com/en/research/vwap-and-indicators-intraday | Page web en entier ; le PDF allemand de 9 pages n'a pas été lu | Moyenne-faible, mais la plus proche de notre cas : CFD d'indices (Dukascopy), coûts spread + glissement, 56 114 tests, témoin « marché aléatoire » ; pas d'échantillon de réserve |
| S2 | VWAP and band statistics: how often price tests them | TraderInput, données jusqu'au 4 déc. 2026 | https://traderinput.com/research/vwap/ | En entier (environ 80 000 caractères) | Moyenne-faible : site de praticien, méthode décrite, 16 marchés à terme depuis 2008 ; l'étude à 15 secondes ne couvre que 149 séances |
| S3 | VWAP strategies on Nasdaq futures: 16 years of one-minute data | R. Eriksson (EdgeLab), 10 nov. 2026, corrigé le 18 déc. 2026 | https://edgelabtrading.com/blog/vwap-strategy-nasdaq-futures/ | En entier | Moyenne-faible : praticien ; règles écrites avant le calcul ; découpage 2010-2017 / 2018-2026 |
| S4 | VWAP Strategy Backtest: ES Futures, 5-Minute Bars | RIP Backtest, 14 oct. 2026 | https://ripbacktest.com/posts/vwap-strategy-es-futures/ | En entier | Moyenne-faible : praticien ; contrôle par « entrée déplacée » (500 tirages), trois périodes |
| S5 | VWAP reversion strategy backtest on ES and NQ | Atlantive, 6 nov. 2026 | https://atlantive.ai/strategies/vwap-reversion | En entier | Moyenne-faible : praticien ; frais et glissement détaillés ; règle sans stop |
| S6 | Does price always return to VWAP? 37,000 cases on the Nasdaq | FondeoReal, oct. 2026 | https://fondeoreal.com/en/lab/does-price-return-to-vwap-nasdaq | En entier | Moyenne-faible : praticien ; idée de contrôle utile (niveau miroir) |
| S7 | VWAP Pullback and Reversion: 115 of 116 Lost | C. Bailey, 6 oct. 2026 | https://cbailey.uk/trading/vwap-strategy-backtest/ | En entier | Moyenne-faible : praticien ; barres 1 minute, 116 réglages |
| S8 | TR-26-0008, Two tests at the VWAP band | Thinridge, 20 sept. 2026 | https://thinridge.io/tr-26-0008 | En entier | Moyenne-faible : praticien ; 18,6 ans de données, 5 000 tirages au hasard |
| S9 | Mean reversion and bands on NQ & ES: 12 strategies (et fiche « VWAP 2 standard deviation fade ») | CE Market Solutions, 26 oct. 2026 | https://cemarketsolutions.com/research/families/mean-reversion-and-bands ; https://cemarketsolutions.com/research/strategies/vwap-2-standard-deviation-fade | Page de la famille en entier ; fiche VWAP : long extrait | Faible à moyenne-faible : résultats BRUTS (sans frais), 2 ans seulement, réglages par défaut |
| S10 | Twelve Rule-Session Cells on ES, Twelve Losses, and the One That Looked Like an Exception | tickstream (auteur non nommé), 26 sept. 2026 | https://tick-stream.xyz/blog/session-audit-es-sp500-asia-london-new-york | En entier | Moyenne-faible : auteur anonyme ; méthode décrite, bug avoué et corrigé |
| S11 | RSI + Bollinger Bands strategy backtest | BacktestingMax, 2 nov. 2026 | https://www.backtestingmax.com/backtests/rsi-bollinger-bands | En entier | Moyenne-faible, mais très proche de notre cas : prix de CFD, coût = spread seul, 10 marchés dont Nasdaq 100, S&P 500 et DAX |
| S12 | Standard Error Bands Scalping Strategy on ES | RIP Backtest, 9 nov. 2026 | https://ripbacktest.com/posts/standard-error-bands-scalping-strategy-es/ | En entier | Moyenne-faible : praticien ; règles figées avant le calcul ; le seul vrai « scalping à beaucoup de trades » de la liste |
| S13 | Bollinger Band Reversal Backtest on ES Futures | RIP Backtest, 7 oct. 2026 | https://ripbacktest.com/posts/bollinger-band-reversal/ | Presque tout (20 000 premiers caractères ; la fin, des corrections, n'a pas été lue) | Moyenne-faible ; barres 60 minutes (hors scalping) |
| S14 | The strategy graveyard | C. Bailey, page tenue à jour en 2026 | https://cbailey.uk/trading/strategy-graveyard/ | En entier | Moyenne-faible : praticien ; très nombreux réglages, témoins |
| S15 | Three Textbook Edges Meet the Spread: A Mean-Reversion Replication on Index CFDs | R. S. Parmeshwar, juin 2026 | https://rahulsp.com/papers/mean-reversion-replication | En entier | Moyenne-faible : auteur seul ; CFD US30, US500, NASDAQ avec spread ; horizon journalier |
| S16 | Trend Following vs Mean Reversion: 537 Backtests Compared | RIP Backtest, 22 oct. 2026, mis à jour le 7 déc. 2026 | https://ripbacktest.com/posts/trend-following-vs-mean-reversion/ | En entier | Moyenne-faible : synthèse des tests d'un seul site |
| S17 | Findings (page de synthèse : 557 variantes, 110 tests) | RIP Backtest, 2026 | https://ripbacktest.com/findings/ | En entier | Moyenne-faible : même site |
| S18 | Trends and Reversion in Financial Markets on Time Scales from Minutes to Decades (arXiv 2501.16772v2) | Safari, Schmidhuber, 2025 | https://arxiv.org/abs/2501.16772 | Grande partie : pages 1-4, 6, 8, 10-22, 30-31, 35 | Moyenne : prépublication scientifique ; futures 2010-2023 ; prix de dernière transaction |
| S19 | Optimal Trading of Microstructure Mean Reversion (arXiv 2608.00885) | Rabechini Amaral, août 2026 | https://arxiv.org/abs/2608.00885 | Pages 1-3, 9, 11-17 | Moyenne : théorie pure, « rien n'est calibré » selon l'auteur |
| S20 | Short-horizon mean reversion in cryptocurrency markets: a matched cross-market measurement (arXiv 2608.21888v1) | Kitron, Wengrowicz, août 2026 | https://arxiv.org/abs/2608.21888 | Pages 1-3, 5-6, 12-13, 19, 24 | Moyenne : prépublication ; utile ici pour ses témoins sur indices américains (QQQ, SPX) |
| S21 | Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study (arXiv 2605.04004v3) | M. Mesfin, mai 2026 | https://arxiv.org/abs/2605.04004 | En entier (17 pages) | Moyenne : chercheur indépendant, protocole clair |
| S22 | A Validated Volatility-Volume-Gap Classifier for Regime Identification in MNQ Intraday Data (arXiv 2605.11423v3) | M. Mesfin, mai 2026 | https://arxiv.org/abs/2605.11423 | En entier (13 pages) | Moyenne : seulement 40 jours dans la classe étudiée |
| S23 | Short-term market reaction after extreme price changes of liquid stocks (arXiv cond-mat/0406696v1) | Zawadowski, Andor, Kertész, 2004 | https://arxiv.org/abs/cond-mat/0406696 | En entier (19 pages, version arXiv) | Moyenne à élevée : une fiche RePEc vue dans les résultats de recherche indique une parution dans Quantitative Finance 6(4), 2006, p. 283-295 ; mais actions, années 2000-2002 |
| S24 | Short-term stock price reversals after extreme downward price movements (Quarterly Review of Economics and Finance 81, p. 123-133) | Rif, Utz, 2021 | https://opus.bibliothek.uni-augsburg.de/opus4/frontdoor/deliver/index/docId/94257/file/1-s2.0-S1062976921000922-main.pdf | Environ 39 000 premiers caractères (la fin n'a pas été lue) | Élevée (revue à comité de lecture) ; actions du Nasdaq 100, pas l'indice |
| S25 | Implied Variance and Market Index Reversal | Jones, Pyun, Wang, mars 2016 | https://faculty.marshall.usc.edu/Christopher-Jones/pdf/jones_pyun_wang_2016.pdf | Pages 1, 4-6, 14-19, 22-23 et tableaux | Moyenne : document de travail universitaire ; S&P 500, 1990-2015 |
| S26 | Evaluating the Predictive Validity of ICT's Accumulation-Manipulation-Distribution (AMD) Model on CME E-Mini NASDAQ-100 Futures (arXiv 2610.35887v1) | V. Taylor, juillet 2026 | https://arxiv.org/abs/2610.35887 | En entier (25 pages) | Moyenne : auteur seul, code publié, correction des comparaisons multiples |
| S27 | Is Trend Still Your Friend? (arXiv 2607.01550) | Kurth, Eisler, Rej, Bouchaud, juil. 2026 | https://arxiv.org/abs/2607.01550 | Pages 1-3, 5, 8, 11-15, 17 | Moyenne : prépublication ; données journalières, donc contexte seulement |
| S28 | The End-of-Day Reversal After 2019 (arXiv 2611.09286) | Vidovich, Zerjal, nov. 2026 | https://arxiv.org/abs/2611.09286 | Pages 1-6, 12-13 | Moyenne : prépublication ; actions du S&P 500, pas l'indice |
| S29 | Breakouts Need High Volatility, Fades Need Low — a Regime You Know Before the Open | T. Krüger (Krüger Algorithms), 28 août 2026, notes du 29 sept. et du 5 oct. 2026 | https://kruegeralgorithms.com/en/research/volatility-regime-momentum-vs-fade | Page web en entier ; le PDF allemand de 7 pages n'a pas été lu | Moyenne-faible : CFD d'indices ; l'auteur dit lui-même que ses valeurs en R ne sont pas prouvées (ancienne chaîne de calcul) |
| S30 | Can you spot an NQ trend day from the first hour? | M. Kant (Trading Decisions Lab), mis à jour le 31 oct. 2026 | https://www.tradingdecisionslab.com/research/trend-day-first-hour-nq | En entier (page et fichier CSV) | Moyenne-faible : site qui vend un indicateur ; étude descriptive, données publiées |
| S31 | Does Meta Labeling Add to Signal Efficacy? | A. Singh, J. Joubert (Hudson & Thames), 30 avril 2019 | https://hudsonthames.org/does-meta-labeling-add-to-signal-efficacy-triple-barrier-method | En entier (les tableaux de performance sont des images, non lisibles) | Moyenne-faible : projet d'étudiants, 2 stratégies, 1 an hors échantillon, frais non mentionnés |

### Extraits courts et résumés (non lus en entier)

| N° | Référence | URL | Ce qui a été lu |
|---|---|---|---|
| E1 | RIP Backtest, « RSI(2) Dip Buyer » (7 oct. 2026) | https://ripbacktest.com/posts/the-rsi2-dip-buyer/ | Long extrait : règles, résultats, contrôle |
| E2 | RIP Backtest, « How Much Do Trading Costs Eat? » (22 oct. 2026) | https://ripbacktest.com/posts/trading-costs-backtests/ | Long extrait |
| E3 | RIP Backtest, « Reverse a Losing Trading Strategy? 537 Backtests Flipped » (2 nov. 2026) | https://ripbacktest.com/posts/reverse-losing-trading-strategy/ | Long extrait |
| E4 | RIP Backtest, « Previous Day High and Low Strategy: Dow Futures » (23 oct. 2026) | https://ripbacktest.com/posts/previous-day-high-low-strategy-ym/ | Long extrait : règles et résultats |
| E5 | RIP Backtest, « Market Profile 80% Rule on ES » (13 nov. 2026) | https://ripbacktest.com/posts/market-profile-80-percent-rule-es/ | Extrait : résultats |
| E6 | RIP Backtest, « Liquidity Sweep Reversal Strategy: NQ 2010-2019 » (16 nov. 2026) | https://ripbacktest.com/posts/liquidity-sweep-reversal-strategy-nq/ | Extrait : règles et résultats |
| E7 | Atlantive, « Bollinger band reversion strategy backtest » (6 nov. 2026) | https://atlantive.ai/strategies/bollinger-band-reversion | Long extrait |
| E8 | L. Seeck, « Volatility as a Signal Switch: Regime-dependent Intraday Mean Reversion in Nasdaq-100 Futures » (SSRN 7364204 ; données 2018-2026 ; date affichée incertaine) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7364204 | Résumé seul |
| E9 | Grant, Wolf, Yu (2005), « Intraday price reversals in the US stock index futures market: A 15-year study », Journal of Banking & Finance 29(5), p. 1311-1327 | https://researchwith.montclair.edu/en/publications/intraday-price-reversals-in-the-us-stock-index-futures-market-a-1 | Résumé seul |
| E10 | Fung, Mok, Lam (2000), « Intraday price reversals for index futures in the US and Hong Kong », Journal of Banking & Finance 24(7), p. 1179-1201 | https://doi.org/10.1016/S0378-4266(99)00072-2 | Résumé seul |
| E11 | Baltussen, Da, Lammers, Martens (2021), « Hedging demand and market intraday momentum », Journal of Financial Economics | https://doi.org/10.1016/j.jfineco.2021.04.029 | Extrait |
| E12 | Barbon, Buraschi, « Gamma Fragility » | https://www.abarbon.com/assets/Barbon_Buraschi_2021_Gamma_Fragility.pdf | Extrait |
| E13 | Bianco, Renò, « Dynamics of intraday serial correlation in the Italian futures market », Journal of Futures Markets 26, p. 61-84 | https://doi.org/10.1002/fut.20182 | Résumé seul |
| E14 | Preis, Paul, Schneider (2008), « Fluctuation patterns in high-frequency financial asset returns », EPL | https://tobiaspreis.de/publications/pps_epl_2008.pdf | Extrait |
| E15 | « The Term Structure of Intraday Return Autocorrelations », CESA Working Paper 14 (FernUniversität in Hagen) | https://www.fernuni-hagen.de/igas/docs/cesa_wp_14.pdf | Extrait |
| E16 | Heston, Korajczyk, Sadka, « Intraday Patterns in the Cross-section of Stock Returns » | https://www.bauer.uh.edu/departments/finance/documents/Heston_Korajczyk_Sadka_paper_UH.pdf | Extrait |
| E17 | S. Wang (2002), « Dependence of the Intraday Nikkei Stock Index Futures » (SSRN 314888) ; « Intraday return patterns and the extension of trading hours » (conférence ABEF 2017, futures Nikkei 225 et TOPIX) | https://papers.ssrn.com/sol3/Delivery.cfm?abstractid=314888 ; https://www.abef.jp/conf/2017/common/doc/oral/07_C1_PR0002.pdf | Résumé seul ; extrait |
| E18 | Caporale, Gil-Alana, Plastun (2018), Computational Economics 51(4), p. 913-940 ; Caporale, Plastun, « Daily abnormal price changes and trading strategies in the FOREX », Journal of Economic Studies 48(1), p. 211-222 ; Plastun et al. (2020) | https://paperswithbacktest.com/strategies/short-term-price-overreaction-identification-testing-exploitation ; https://www.emerald.com/jes/article/48/1/211/224523/Daily-abnormal-price-changes-and-trading ; https://businessperspectives.org/images/pdf/applications/publishing/templates/article/assets/13094/IMFI_2020_01_Plastun.pdf | Résumés et extraits |
| E19 | Braun, Fiegen, Wagner, Krause, Guhr (2018), « Impact and Recovery Process of Mini Flash Crashes: An Empirical Study » ; F. Cingöz (2021), mémoire METU sur le BIST 100 | https://pmc.ncbi.nlm.nih.gov/articles/PMC5962080/ ; https://open.metu.edu.tr/bitstream/handle/11511/89731/12626166.pdf | Extraits |
| E20 | Zhang, Chang, Zhang, Wang, « Evaluating Interpretable Meta-Labeling for Intraday Futures Trend Following » (SSRN 7356724, août 2026) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7356724 | Résumé seul |
| E21 | Edge or Myth, « Overnight reversal: does it work? 3 stock indices tested » (2 nov. 2026) | https://edgeormyth.com/tests/overnight-reversal/ | Long extrait |
| E22 | Trading Decisions Lab, « Candle Range Theory (CRT) Backtest » et « FOMC and Jobs Report Days on NQ » | https://www.tradingdecisionslab.com/research/candle-range-theory-backtest ; https://www.tradingdecisionslab.com/research/fomc-and-jobs-report-days-nq | Extraits |
| E23 | Perfiltrade, tableau « Day types on the regular session » (ES, 2010-2026) ; Astreka, « Why the First Hour of the Market Is So Different » (28 juil. 2026) | https://www.perfiltrade.com/datos/en/tipos-de-dia-sesion.csv ; https://www.astreka.com/market-insights/why-first-hour-market-is-different | Extraits |
| E24 | pinescriptforge, « FDAX VWAP Scalp Backtest » | https://pinescriptforge.com/fdax/vwap-scalp/backtest | Extrait d'une page vendeur, méthode non visible : PF 1,01, 40,5 % de gagnants, 798 trades, baisse maximale 62,9 %. Non utilisé comme preuve |

---

## 2) Ce qu'on y apprend

### 2.1 Contrer les bandes du VWAP : tous les tests perdent, souvent avant frais

| Source | Marché, barres, période | Règle | Trades | Gagnants | Résultat |
|---|---|---|---|---|---|
| S3 | Future Nasdaq, 1 minute, 2010-2026 (4 046 séances) | Clôture au-delà de VWAP ± 2 SD : contrer ; cible VWAP ; stop à 3 SD | 32 437 (8 par séance) | 26,7 % (2010-2017), 25,9 % (2018-2026) | Avant frais −0,43 pb puis −0,54 pb par trade ; net −2,43 et −2,54 pb ; perd 17 années sur 17 après frais et 16 sur 17 avant frais ; 66,6 % des trades finissent au stop |
| S4 | Future S&P, 5 minutes, 2020-2026 (1 737 séances) | « VW-REV » : miroir exact de la règle qui suit le croisement du VWAP | 11 707 (6,7 par jour) | 72,5 % | Brut −9,06 $ par trade ; net −39,82 $ ; PF 0,79 |
| S4 | Même marché | « VW-BANDS » : achat entre −2 et −3 SD, stop sous 3 SD, sortie au VWAP | 7 803 (4,5 par jour) | 22,4 % | Brut −11,75 $ ; net −42,51 $ ; 75 % des trades au stop ; pire que tous les tirages du contrôle « entrée déplacée » |
| S5 | Futures S&P et Nasdaq, 1 minute, 2016-2026 | Clôture au-delà de ± 2 SD : contrer ; sortie au VWAP ou à 15h45 ; pas de stop | 2 758 et 2 649 (290 à 312 par an) | 62 % et 64 % | Avant frais −20 938 $ et −36 715 $ ; deux comptes de 100 000 $ liquidés ; PF 0,87 et 0,91 |
| S8 | Futures Nasdaq et S&P, 5 minutes, 18,6 ans | Double test de la bande basse à 2 SD, cible 2R, 1 trade par jour | 1 047 et 1 510 | 26,6 % et 25,2 % | −48,03 $ et −47,61 $ par trade ; 64 % et 62 % finissent au stop ; 4 945 et 4 934 tirages au hasard sur 5 000 font aussi bien ou mieux |
| S7 | Micro-futures S&P et Nasdaq, 1 minute, 2019-2024 | « Mouvement raté » : barre qui dépasse 2 SD et clôture dedans, seulement si le VWAP est plat ; cible VWAP | 48 réglages, puis 116 | — | 0 réglage gagnant sur 48 ; le meilleur : +0,002R avant frais, −0,040R après ; 115 lignes perdantes sur 116 |
| S10 | Future S&P, 5 minutes, 2014-2026, trois séances | Contrer le premier contact à 2 SD de la moyenne de la séance ; stop 1,5 SD plus loin ; cible la moyenne | 2 913 à 3 691 par séance | 43,6 à 50,7 % | New York −0,78 $ par trade (t −0,09) ; Londres −5,76 $ ; Asie −22,55 $ (t −8,16) |
| S2 | 16 futures depuis 2008 | Vente à la bande, cible VWAP, stop à la bande suivante | — | Atteint le VWAP d'abord : 56 à 59 % (S&P, Nasdaq) | PF après coûts sur toute la période : S&P 0,67 (bande 2) et 0,78 (bande 3) ; Nasdaq 0,70 et 0,76 ; PF sous 1 dans 16 marchés sur 16 à la bande 3 |
| S9 | Futures Nasdaq et S&P, 5 / 15 / 60 minutes, 2 dernières années, SANS frais | Clôture au-delà de 2 SD : contrer ; sortie au contact du VWAP | Nasdaq : 472 / 358 / 209 | 64,0 % ; 65,1 % ; 62,7 % | Brut Nasdaq : 5 minutes −651,75 points ; 15 minutes +2 325,5 points ; 1 heure +3 218,75 points |

- Le seul résultat positif (S9) est brut, sur deux ans, en barres de 15 minutes et 1 heure. En 5 minutes il est négatif même sans frais.
- S2, sur les deux dernières années seulement, quelques cases passent au-dessus de 1 après coûts (par exemple Nasdaq bande 3 : 1,11 ; S&P bande 4 : 1,29 ; Dow bande 4 : 1,11), alors que les mêmes cases sont sous 1 sur toute la période. Deux ans ne font pas une preuve.
- S3 : « the fade is wrong on average, not just too expensive » (le fade a tort en moyenne, il n'est pas seulement trop cher). Les bandes à 1,5, 2,5 et 3 SD perdent aussi.
- S3 : 44,5 % des entrées se font avant 10h00, quand les bandes sont encore étroites. En n'autorisant les entrées qu'après 10h00, le Sharpe passe de −4,34 à −2,82 : toujours perdant.
- S3 a essayé un « menu » d'améliorations sur 2010-2017 (Sharpe de départ −5,96) : filtre de tendance (moyenne 200 jours) −3,72 ; seulement quand le VIX dépasse sa moyenne 20 jours −5,07 ; achat seulement −3,48 ; pas de trade les jours de la Fed −5,93 ; tenue fixe de 10 barres −5,82 ; stop en ATR −5,97 ; taille ajustée à la volatilité −6,27. Tout reste très négatif.
- S3, jour violent pris en exemple : 24 trades, 21 au stop ; 11 sont stoppés au prix d'entrée, parce que la barre suivante ouvre déjà au-delà du stop. « Son stop est à la même distance que la journée soit calme ou historique. »
- S4, résultat brut par année du fade des bandes : une seule année positive sur sept (2020).

### 2.2 Le win rate trompe

- S4 : la règle qui contre le VWAP a 72,5 % de gagnants et perd 39,82 $ par trade ; son miroir exact (suivre le VWAP) a 20,5 % de gagnants et perd moins (21,70 $). « The mirror shows how little a win rate says. »
- S5 : 62 à 64 % de gagnants, deux comptes liquidés (règle sans stop).
- E7 : Bollinger en 5 minutes sur le future S&P, sans stop : 61 % de gagnants, 916 trades par an, +43 675 $ avant frais et −99 536 $ après (glissement : 126 000 $).
- S9 : achat sous la bande basse de Bollinger en 15 minutes : 62,6 % de gagnants et −988 points sur le Nasdaq, sans frais.
- S2 donne la raison : « a winner is a shrinking distance to a VWAP that moves toward price, a loser is a full band step or more ». Le gain est une distance qui rétrécit ; la perte est un pas de bande entier ou plus.
- S11, découpage par niveau de RSI : RSI sous 20, la cible est 2,3 fois plus loin que le stop : 45,3 % de gagnants, −0,084R. RSI au-dessus de 40, la cible est à 0,65 fois le stop : 56,0 % de gagnants, −0,040R. Le win rate monte quand la cible se rapproche, sans que le résultat devienne positif.
- S12 : avec un stop deux fois plus loin que la cible, 65,1 % de gagnants ; il en fallait 66,7 %.
- Règle utile (S2) : un trade 1:1 de `d` ticks avec `c` ticks de coût aller-retour demande `(d + c) / (2d)` de gagnants. Chiffres de S2 sur le S&P : avec un quart de pas de bande, 96 % ou impossible ; un demi-pas, 73 à 79 % ; un pas entier, 62 à 65 %. Sur la dernière année, un demi-pas de la bande 3 vaut environ 12 ticks : il faut 59 % de gagnants.

### 2.3 Le prix revient-il au VWAP ?

- S2, retour au VWAP avant la clôture après un premier contact de bande (VWAP de la séance de jour) :

| Marché | Bande 2 | Bande 3 |
|---|---|---|
| S&P (ES) | 83,9 % ; 29 % en 15 minutes, 59 % en 60 minutes ; médiane 28 minutes | 74,1 % ; 17 % et 46 % ; médiane 42 minutes |
| Nasdaq (NQ) | 79,9 % ; 24 % et 54 % ; 33 minutes | 71,5 % ; 15 % et 43 % ; 44 minutes |
| Dow (YM) | 81,2 % ; 25 % et 55 % ; 33 minutes | 70,6 % ; 14 % et 41 % ; 47 minutes |

- Avec un VWAP calculé sur 24 heures, c'est moins : S&P 77,1 % (bande 2) et 64,9 % (bande 3, médiane 56 minutes).
- Quand le prix ne revient pas (S&P, bande 3 : 1 003 cas sur 3 874) : 26 % vont jusqu'à la bande 4 ; 81 % finissent la séance au-delà du prix du contact ; médiane 0,18 fois l'amplitude journalière normale plus loin.
- S6 (micro-future Nasdaq, 2019-2026, 37 348 instants pris toutes les 15 minutes de 10h00 à 15h00). La distance au VWAP est mesurée en multiples de l'amplitude journalière médiane des 20 séances précédentes :

| Distance au VWAP | Cas | Touche le VWAP (qui bouge) | Atteint le niveau du VWAP (fixe) | Atteint le niveau miroir |
|---|---|---|---|---|
| 0 à 0,05 | 5 519 | 95 % | 93 % | 94 % |
| 0,05 à 0,1 | 5 558 | 86 % | 81 % | 82 % |
| 0,1 à 0,2 | 9 694 | 71 % | 62 % | 66 % |
| 0,2 à 0,35 | 9 209 | 52 % | 41 % | 47 % |
| plus de 0,35 | 7 368 | 34 % | 24 % | 24 % |

- S6 : le niveau du VWAP est atteint 3,0 points de pourcentage moins souvent que le niveau miroir (marge ± 1,7). Le VWAP qui bouge est touché 65 % du temps, son niveau fixe 57 %. Donc une partie des « retours au VWAP » vient du VWAP qui rejoint le prix, pas du prix qui revient. Le VWAP n'est pas un aimant.
- S6, en argent : trade vers le VWAP (cible = niveau du VWAP, stop = niveau miroir) : −5,09 $ par trade (± 2,78), négatif 7 années sur 8. Dans l'autre sens (avec le mouvement) : +1,10 $ par trade (± 2,78), donc non distinguable de zéro.
- S2 : être au-dessus ou au-dessous du VWAP à un moment donné n'annonce pas la suite de la séance : 50,7 % à 30 minutes, 50,3 % à 60 minutes, 51,9 % à 120 minutes (S&P). Une pièce.
- S2, fréquence des occasions : la bande 2 est testée dans 99,4 % des séances du S&P, la bande 3 dans 68,4 % (57,2 % la dernière année), la bande 4 dans 20,2 %. Nasdaq : bande 3 55,8 % (42,4 % la dernière année).
- S2 : étirement maximal du prix par rapport au VWAP dans une séance : médiane 0,38 à 0,39 fois l'amplitude journalière normale (S&P, Nasdaq, Dow).

### 2.4 Ce qui change les chances de retour au VWAP (S2)

S&P, VWAP de la séance de jour. Chaque case : retour au VWAP en 60 minutes / avant la clôture.

| Condition au moment du contact | Bande 2 | Bande 3 |
|---|---|---|
| Tous les contacts | 59 % / 84 % | 46 % / 74 % |
| 1er quart de la séance | 68 % / 91 % | 60 % / 89 % |
| 2e quart | 31 % / 73 % | 21 % / 66 % |
| Ensuite, jusqu'à 80 % de la séance | 32 % / 59 % | 28 % / 54 % |
| Dernier cinquième | 20 % / 21 % | 9 % / 11 % |
| VWAP qui va vers le contact | 66 % / 91 % | 51 % / 82 % |
| VWAP plat | 45 % / 74 % | 36 % / 64 % |
| VWAP qui s'éloigne du contact | 77 % / 94 % | 69 % / 92 % |
| 30 premières minutes étroites | 69 % / 89 % | 55 % / 81 % |
| 30 premières minutes normales | 59 % / 84 % | 43 % / 73 % |
| 30 premières minutes larges | 49 % / 78 % | 33 % / 65 % |
| Bande haute | 55 % / 80 % | 44 % / 69 % |
| Bande basse | 63 % / 88 % | 47 % / 78 % |

- Avec le VWAP sur 24 heures (bande 3) : tous 35 % / 65 % ; 1er quart 46 % / 79 % ; 2e quart 15 % / 57 % ; VWAP plat 28 % / 54 % ; VWAP qui s'éloigne 69 % / 88 % ; bande haute 32 % / 58 % ; bande basse 38 % / 71 %.
- Après une grosse nuit (amplitude de nuit au moins 1,5 fois l'habituelle des 20 séances) : retour en 60 minutes 24 % au lieu de 35 %.
- Attention : ce sont des chances de retour, pas des gains. La même source trouve un PF sous 1 pour le fade dans les 16 marchés à la bande 3, et écrit : « At the touch it is a coin » (2.5). Et S3 trouve que le tout début de séance est le pire moment pour sa règle (2.1).
- Lecture faite ici (non donnée par la source) : le VWAP plat est le pire cas ; un VWAP qui bouge, dans un sens ou dans l'autre, change la partie. À vérifier sur les données du projet.

### 2.5 Au contact d'une bande : pile ou face, décidé en moins d'une minute

- S2, barres 1 minute : au contact, le prix fait-il un demi-pas de bande en arrière AVANT un demi-pas au-delà ? S&P : 50,7 % (bande 2 ; 3 550 cas sur 7 006), 53,6 % (bande 3), 56,7 % (bande 4). Nasdaq : 48,2 %, 50,3 %, 56,0 %. Dow : 49,6 %, 50,7 %, 53,3 %.
- Vitesse (bande 3, demi-pas) : 67 % des cas décidés en 1 minute, 90 % en 5 minutes, 94 % en 15 minutes.
- Dans les 15 minutes après un test de la bande 3, le prix va typiquement 1,08 pas de bande au-delà ET 1,08 pas à l'intérieur. « Un stop plus serré qu'un pas de bande est dans le bruit. » Pas de bande du S&P sur la dernière année : 5,8 points (4,2 à 7,9).
- S2, bougies de 15 secondes construites trade par trade (149 séances depuis mai 2026, marge ± 10 points de pourcentage) :

| Marché, bande | Retour d'abord | Médiane de décision | PF d'un trade 1:1 après coûts : contrer / suivre |
|---|---|---|---|
| S&P, bande 2 | 48,4 % (103 sur 213) | 38 secondes | 0,64 / 0,91 |
| S&P, bande 3 | 43,7 % (38 sur 87) | 24 secondes | 0,46 / 1,13 |
| Nasdaq, bande 2 | 51,5 % (101 sur 196) | 53 secondes | 1,11 / 0,77 |
| Nasdaq, bande 3 | 50,0 % (29 sur 58) | — | 0,89 / 0,94 |
| Dow, bande 2 | 46,8 % | — | 0,83 / 0,93 |

- S2 conclut pour le scalpeur : un trade 1:1 au contact est sous son seuil de rentabilité dans les deux sens, dans presque tous les marchés.
- S2, S&P, toute la période, PF d'un fade 1:1 après coûts : bande 2 : 0,15 (quart de pas), 0,35 (demi-pas), 0,54 (pas entier) ; bande 3 : 0,14, 0,37, 0,58.
- S12, le vrai test de scalping de la liste. Future S&P en barres 2 minutes, 2020-2026. Bandes d'erreur standard : droite des moindres carrés sur les 21 dernières clôtures, ± 2 erreurs standard, lissage sur 3 barres. Ordre limite à la bande, de 09h46 à 15h45 ; cible = la ligne du milieu ; coût 30,76 $ par trade, soit 0,62 point.

| Variante | Trades | Gagnants | Brut par trade | Net par trade | PF |
|---|---|---|---|---|---|
| SEB-1 : stop aussi loin que la cible | 32 145 (18,5 par jour) | 49,3 % (seuil avant frais 50,0 %) | −2,32 $ | −33,08 $ | 0,80 |
| SEB-2 : stop deux fois plus loin | 18 610 (10,7 par jour) | 65,1 % (seuil avant frais 66,7 %) | −1,58 $ | −32,34 $ | 0,85 |
| SEB-1F : SEB-1 avec filtre de tendance | 23 273 (13,4 par jour) | 49,7 % | −0,17 $ | −30,93 $ | 0,82 |

- S12 : cible médiane 4,7 à 5,0 points ; le coût vaut 12,4 à 13,1 % de la cible. Toutes les années de 2020 à 2026 perdent, pour les trois variantes. Achats : brut +12 128 $ ; ventes : −86 708 $ (SEB-1). L'ordre limite est supposé rempli dès le contact, ce qui est optimiste. Plus d'un tiers des trades 1:1 sont des ré-entrées juste après un stop. Contrôle « jour déplacé » : la règle fait à peu près comme le hasard (13e, 51e et 52e centiles).
- S12 : « A touch of the band was followed by a return to the middle line about as often as by a move to the stop. »

### 2.6 Sur CFD d'indices : l'étude la plus proche de notre cas (S1)

- Données : CFD Dukascopy à la minute (prix bid) sur DAX, FTSE, CAC, Dow, Nasdaq, S&P, plus or, devises et Bitcoin ; bougies de 5 minutes, 15 minutes et 1 heure ; 2015-2022 ; pas d'échantillon de réserve.
- Pas de volume réel : le VWAP journalier est pondéré par l'activité de ticks. Témoin avec une moyenne pondérée par le temps : la distance médiane entre les deux est d'environ 0,2 SD.
- Coûts aller-retour retenus (spread + glissement) : DAX 2,5 points ; FTSE 1,5 ; CAC 1,5 ; Dow 4 ; Nasdaq 2,5 ; S&P 0,8. En pb, au prix médian 2015-2022 : indices européens 2,02 à 2,83 pb ; indices américains 1,58 à 3,43 pb.
- 3 088 tests sur le VWAP : aucun n'atteint t net 3. Les 9 tests qui atteignent t net 2 sont tous sur Bitcoin.
- Après un contact à ± 2 SD, rendement BRUT dans le sens du retour :

| Sortie | Indices européens | Indices américains |
|---|---|---|
| Après 60 minutes | −0,81 pb | +0,16 pb |
| À la fin de la journée | −1,70 pb | +3,06 pb |

- S1 : « In the EU indices and in Bitcoin price tends to run on. In the US indices it returns by 1.25 to 4.17 bps gross by the end of the day, depending on the band, but no US test reaches net t 2. »
- Indicateurs en bougies de 15 minutes, position tenue 45 minutes, rendement brut (t entre parenthèses) : RSI(2) sous 10 avec filtre EMA 200 : indices européens +0,27 pb (0,6), américains +0,16 pb (0,3). Clôture sous la bande basse de Bollinger : +0,40 pb (0,8) et +0,77 pb (1,0).
- Combinaisons : RSI(2) sous 10 ET clôture sous la bande basse, DAX 15 minutes, tenue 45 minutes : 3 917 trades, net −1,68 pb (t −3,39). « No combination is better than its parts. »
- Sur 5 760 tests d'indicateurs, 40 atteignent t net 2 (5 sur le marché aléatoire témoin) ; 36 de ces 40 sont sur Bitcoin ; hors Bitcoin il en reste 4 (DAX 3, Nasdaq 1 ; maximum 2,68 avec 90 trades). Seuil corrigé pour 56 114 tests : t d'environ 4,8.
- S1 : « An indicator recomputes price history. It can only predict what is already in it. »
- Limites dites par l'auteur : paramètres standards seulement ; sorties à l'heure et brackets fixes seulement ; HK50, JPN225, AUS200 non testés.
- Comparaison avec les spreads annoncés par Fusion Markets (fiche de contexte du projet), en points : NAS100 0,80 contre 2,5 dans S1 ; US500 0,32 contre 0,8 ; US30 1,74 contre 4 ; GER40 1,29 contre 2,5 ; UK100 1,20 contre 1,5 ; FRA40 1,05 contre 1,5. Calcul fait ici : si les spreads réels sont proches des spreads annoncés, le coût du projet vaudrait entre un tiers et quatre cinquièmes de celui de S1. Les gains bruts de S1 (−0,8 à +0,8 pb à 45-60 minutes) restent du même ordre ou plus petits. À mesurer sur les ticks du projet.

### 2.7 Bollinger + RSI sur CFD, avec le spread seul (S11)

- 10 marchés en prix de CFD, 2020-2025, bougies de 15 minutes, 1 heure et 4 heures. Coût = le spread seul : 1,5 point sur le Nasdaq 100, 0,4 sur le S&P 500, 1,0 sur le DAX.
- Règle : une bougie clôture sous la bande basse de Bollinger(20, 2) avec RSI(14) sous 30, la suivante re-clôture dans les bandes ; entrée à l'ouverture suivante ; sortie à la bande médiane ; stop à 1,5 ATR(14).
- La règle perd dans 25 tests sur 30. Les 20 tests en 15 minutes et 1 heure perdent tous.

| Indice, 15 minutes | Trades | Gagnants | PF |
|---|---|---|---|
| Nasdaq 100 | 2 773 | 44,9 % | 0,89 |
| S&P 500 | 2 687 | 44,3 % | 0,84 |
| DAX | 2 620 | 45,5 % | 0,92 |

- Trade moyen avant frais : −0,006R (15 minutes), −0,026R (1 heure), +0,025R (4 heures). Après frais : −0,090R, −0,067R, +0,005R. Les frais valent environ 0,08R par trade en 15 minutes. Durée médiane d'un trade en 15 minutes : 75 minutes.
- Trois versions en 15 minutes, sur les 10 marchés : bandes seules : 53 567 trades, 49,5 % de gagnants, −0,077R ; RSI seul : 32 485, 48,9 %, −0,081R ; bandes + RSI : 25 280, 45,3 %, −0,090R. « RSI cut the number of trades, not the loss per trade. »
- Indices américains, découpage par niveau de RSI (barres 1 heure et 4 heures) : signaux de bande avec un RSI entre 30 et 70 : +0,040R par trade (Nasdaq 100) et +0,036R (S&P 500). Avec un RSI sous 30 ou au-dessus de 70 : −0,079R et −0,068R ; environ 52 % touchent le stop contre 44 %. « after the moves that pushed RSI below 30 or above 70, price more often kept going until it reached the stop-loss ».
- Variantes : RSI 20/80 (84 % de trades en moins, trade moyen pire en 15 minutes et 4 heures) ; sortie à la bande opposée (33,2 % de gagnants). Aucune ne rend la règle rentable dans la majorité des tests.

### 2.8 Les petits mouvements reviennent, les grands continuent

- S18 : 16 marchés à terme dont S&P 500, Eurostoxx 50, FTSE 100 et Nikkei 225, 2010-2023, prix de fin de minute. La « force de tendance » `phi` est la statistique t d'une moyenne pondérée des rendements passés sur `T` minutes, plafonnée à ± 2,5. Le rendement de la minute suivante est expliqué par `a + b·phi + c·phi³ + d·phi⁵ + e·signe(phi)`.

| Horizon `T` | `b` | `c` | `e` | R² |
|---|---|---|---|---|
| 16 minutes ou moins | −0,912 % (t −13,6) | +0,259 % (t +4,6) | −0,282 % (t −12,5) | 0,43 pb |
| 1 heure ou plus | +0,132 % (t 2,9) | −0,039 % (t −2,8) | −0,071 % (t −3,9) | 0,012 pb |

- Lecture de S18 : à l'échelle des minutes, les petites tendances se retournent (`b` négatif) et les tendances fortes persistent en moyenne (`c` positif). Ce régime s'arrête vers 30 minutes. Au-delà (heures, jours), c'est l'inverse.
- S18 : le terme `e` vient du pas de cotation (rebond entre deux ticks) : il « peut servir à réduire les coûts, mais guère à bâtir une stratégie rentable ». Aux horizons courts, les coefficients ne sont pas universels : ils changent selon la classe d'actif et le fuseau horaire. Conclusion des auteurs : difficile d'exploiter ces effets faibles face aux coûts.
- S20, bougies de 15 minutes, 2025-2026 : l'inversion de signe d'une bougie à l'autre est significative pour 90 % des paires de cryptomonnaies et pour 2,7 % des actions et ETF américains. Qualité de prévision (AUC, 0,5 = hasard) : QQQ 0,501 ; SPX 0,492. Même en crypto le gain brut maximal est d'environ 1,3 pb par trade. « Thresholding cannot rescue it, because trading fewer, better bars shrinks the opportunity count faster than it grows the edge. »
- S20, mécanisme : le retour se concentre après les mouvements poussés par des ordres agressifs ; c'est le salaire de celui qui fournit la liquidité. Sur les actions américaines, ce retour a été réduit par la concurrence des intermédiaires professionnels.
- S21, micro-future Nasdaq en 5 minutes, 947 jours, frais 2 points : 11 familles de signaux sur 14 ont un gain brut de 0,07 à 1,50 point, sous les frais. Exposant de Hurst 0,59 : persistance, pas retour. Contrer une mèche qui perce un extrême de la séance d'Asie : −2,20 points nets (t −14,12). Contrer le gap d'ouverture : −1,05 à −1,92 point net, t entre −0,26 et −0,44. Après une barre d'expansion en séance d'Asie, la barre suivante repart un peu à l'envers : 0,27 à 0,35 point brut, loin des 2 points de frais.
- S27 (données journalières, contexte seulement) : le suivi de tendance rapide a perdu son efficacité sur les indices d'actions et les devises (Sharpe 0,84 avant 2009, 0,12 après) ; « anti-trend (i.e. mean-reversion) trades have become dominant in the recent period ». Horizon en jours ; ne dit rien de la rentabilité intrajournalière.

### 2.9 Le seuil d'entrée quand on paie le spread (S19, théorie)

- Modèle : écart `G` = prix milieu − prix « efficient », qui revient vers zéro ; écart-type de long terme `s`. Coût = un demi-spread `demi` par ordre au marché. Règle : acheter quand `G ≤ −theta`, vendre quand `G ≥ +theta`.
- Seuil optimal : `theta* × (theta* − demi) = s²`, soit `theta* = (demi + racine(demi² + 4·s²)) / 2`. Il est toujours au moins égal à `s`.
- Un seul nombre gouverne : `gamma = demi / s`. Quand `gamma` est grand, le profit devient exponentiellement petit.
- « Trading as soon as the gap covers the spread earns zero: all profit is the option value of waiting. » Entrer dès que l'écart couvre le spread rapporte zéro.
- L'optimum est plat : une petite erreur sur le seuil coûte peu. En simulation, le vrai optimum est environ un cinquième plus serré que la formule.
- Exemples (calcul fait ici) : si `s` = 4 demi-spreads, `theta*` ≈ 4,5 demi-spreads ; si `s` = 2 demi-spreads, `theta*` ≈ 2,6 ; si `s` = 1 demi-spread, `theta*` ≈ 1,6.
- Limites dites par l'auteur : le prix efficient ne s'observe pas ; rien n'est calibré sur des données.

### 2.10 Achat contre vente

- S13 (future S&P, barres 60 minutes, Bollinger(20, 2), 2020-2026) : achats +102 780 $ (PF 1,21) ; ventes −55 252 $ (PF 0,89). Mais « random long entries below the middle band earn +$77 a trade against +$125 for the real signal » : des achats au hasard sous la bande médiane gagnent déjà 77 $ par trade. Achat seul : PF 1,16 en développement, t 1,12, 81e centile contre un témoin apparié.
- S12 (2 minutes) : achats +12 128 $ brut, ventes −86 708 $.
- S9 (VWAP, 5 minutes, Nasdaq, sans frais) : achats +410,25 points, ventes −1 062 points.
- S3 (1 minute) : l'achat seul améliore le Sharpe (−3,48 au lieu de −5,96 ; −3,00 sur 2018-2026) sans le rendre positif.
- S16 : parmi les règles de retour à la moyenne, 92 % des versions « achat seul » sont positives avant frais, contre 63 % des versions « achat + vente ». S17 : dans la première étude du site sur le S&P, le côté vente perd dans 14 variantes sur 14.
- E1 (RSI(2) en 60 minutes, achat seul) : +26 102 $ sur 412 trades, t 1,26. « being in a dip inside an uptrend explains a good part of the result, and the RSI(2) extreme itself has not been shown to add the rest. »
- S14 : pour les divergences RSI / MACD, acheter aux mêmes moments sans le signal rapporte +0,053R contre +0,022R pour le meilleur réglage : c'est le marché qui monte.
- S22 : les jours « VVG », l'inversion de l'ouverture gagne +5,20 points côté achat et perd 2,38 points côté vente.
- S25 (S&P, données journalières) : le retournement suit surtout les rendements négatifs ; les rendements positifs ont tendance à continuer quand le VIX dépasse environ 19.
- S2 : la bande basse a de meilleures chances de retour que la bande haute (bande 2 : 63 % contre 55 % en 60 minutes).
- S17 : « Hints did not travel » : le côté achat de Bollinger, meilleur indice sur le S&P, finit au-dessus de zéro dans 0 résultat sur 16 sur quatre paires de devises.

### 2.11 Heures et séances

- S10 (future S&P, 5 minutes, 2014-2026, même code et même coût de 29,50 $ dans les trois séances) : contrer le premier contact à 2 SD de la moyenne de la séance :

| Séance (heure de New York) | Trades | Gagnants | Par trade | t |
|---|---|---|---|---|
| New York 09h30-16h00 | 2 913 | 48,5 % | −0,78 $ | −0,09 |
| Londres 03h00-08h00 | 2 988 | 50,7 % | −5,76 $ | −1,32 |
| Asie 20h00-03h00 | 3 691 | 43,6 % | −22,55 $ | −8,16 |

- La séance la plus calme (Asie, volume médian de 452 contrats par barre contre 11 674 à New York) est la pire pour le fade. Le fade à New York est « une pièce posée sur la tranche, pas une découverte ». Les douze cases testées (4 règles × 3 séances) perdent.
- S4 (future S&P, 5 minutes) : le fade du VWAP perd à toutes les heures de la séance de jour. Calcul fait ici (total divisé par le nombre de trades) : la tranche la moins mauvaise est 11h-12h (environ −18 $ par trade), les pires 12h-13h (environ −70 $) et 14h-15h (environ −64 $).
- S2 : les chances de retour au VWAP sont les meilleures au 1er quart de la séance et tombent ensuite ; au dernier cinquième il ne reste plus le temps (9 à 20 % de retours en 60 minutes).
- S3 : 44,5 % des entrées de sa règle se font avant 10h00, quand les bandes sont étroites.
- S14 : la version de nuit des mêmes règles paie 0,066R de frais par trade contre 0,026R aux heures régulières.
- E23 (Astreka) : spread moyen du future Nasdaq de 2,52 ticks la première heure contre 2,02 à midi.
- Aucune source lue ne teste HK50, JP225 ou AUS200 à leurs propres heures.

### 2.12 Régime du jour : calme ou agité

- S30 (future Nasdaq, 2 156 jours, 2017-2026). Jour de tendance = clôture dans les 10 % hauts ou bas de l'amplitude du jour, et amplitude au moins égale à sa médiane 60 jours.

| Première heure (09h30-10h30) | Jours | Deviennent un jour de tendance |
|---|---|---|
| Tous les jours | 2 156 | 17,8 % |
| Large : au moins 1,5 fois sa médiane 60 jours | 426 | 31,5 % |
| Étroite : au plus 0,75 fois | 482 | 8,5 % |
| Clôture dans les 20 % extrêmes de son amplitude | 1 042 | 20,7 % |
| Clôture au milieu | 519 | 14,6 % |
| Large et près d'un extrême | 260 | 29,6 % |

- S30 : les jours de tendance vont dans le sens de la première heure 69 % du temps. Mais la plupart des premières heures larges ne donnent pas un jour de tendance.
- S29 (CFD DAX, FTSE, Nasdaq, Dow ; 11 513 jours-marché). VIX de la veille, du tiers bas au tiers haut : probabilité d'un jour de tendance 10,0 % → 14,1 % (t +5,6) ; d'un jour de range (« chop ») 33,3 % → 25,4 % (t −7,9). VIX en hausse la veille : range 33,9 % → 21,9 % (t −11,7). Le niveau du VIX marche aussi pour les indices européens. L'ATR propre de l'indice ne prédit pas les jours de tendance.
- S29 : « Even in the best regime, 86% of days are not trend days. This is a tilt, not a switch. » Et : mesuré avec le régime réellement réalisé, l'effet est bien plus grand qu'avec le régime prévu la veille ; « environ un huitième de l'effet vu après coup est exploitable ».
- S29, résultat des fades par tiers d'amplitude récente (amplitude moyenne des 5 derniers jours comparée à ses 250 derniers jours) : bas +0,130R, moyen +0,138R, haut +0,099R. Mais l'auteur avertit que ces valeurs en R viennent d'une ancienne chaîne de calcul qui gagnait même sur un marché aléatoire : elles sont trop hautes et « non prouvées ». Sur son autre chaîne (sortie suiveuse), le résultat s'inverse : le fade du matin est meilleur en forte volatilité (+0,235R). « La partie fade dépend de la sortie et n'est pas tranchée. »
- S29 : le signe du gamma des options, testé comme régime de plus, est rejeté (16 002 cas, t 0,4) : il n'ajoute rien à la volatilité. E11 et E12 (extraits) disent pourtant que les jours de gamma négatif renforcent la tendance de fin de journée (coefficient 6,63, t 4,78, contre 0,82 les jours de gamma positif) et que l'autocorrélation intrajournalière est plus négative quand les teneurs de marché sont « longs gamma ». Sources en désaccord, et donnée non disponible pour le projet.
- S2 : après des 30 premières minutes étroites, retour au VWAP en 60 minutes dans 55 % des cas (bande 3) contre 33 % après des 30 premières minutes larges ; après une grosse nuit, 24 % contre 35 %.
- E8 (résumé seul) : bande = clôture de la veille ± VXN/16 sur le future Nasdaq ; 860 franchissements de 2018 à 2026 ; 85,2 % reviennent dans la séance ; avec une sortie à 30 minutes le Sharpe n'est positif qu'aux extrêmes (VXN sous 20 : 0,38 ; VXN à 30 ou plus : 0,64) ; sur 2010-2017, sans filtre de régime, Sharpe −0,94.
- E13 (résumé seul, future italien FIB30) : l'autocorrélation intrajournalière est surtout négative sous 20 minutes, principalement à cause du rebond bid-ask ; elle devient positive en forte volatilité.
- S22 (micro-future Nasdaq, 5 minutes, 947 jours). Jour « VVG » = rendement des 30 premières minutes, gap de nuit et volume de la première barre tous dans leur tiers supérieur : 40 jours (4,2 %). Ces jours-là, 77,6 % des séances reculent depuis leur sommet avant la clôture, mais la part de séances positives reste autour de 50 % à chaque heure, et le parcours change d'une année à l'autre. Huit stratégies testées, aucune ne passe. La meilleure : 127 trades, +7,80 points nets, t 1,46, 52,0 % de gagnants. Conclusion de l'auteur : identifier un comportement n'est pas l'exploiter.
- E23 (Perfiltrade, S&P 2010-2026) : le type de jour n'est connu qu'à la clôture ; à mi-séance, la classe en cours n'était la bonne qu'environ une fois sur deux.
- E22 : les jours de décision de la Fed, la fenêtre 14h00-14h30 fait 2,7 fois l'amplitude normale ; ensuite le reste de la journée inverse le premier mouvement 53 % du temps (50 % les autres jours) : ni suivre ni contrer n'est une règle.

### 2.13 Rebond après un mouvement extrême (surtout des actions)

- S23 : actions liquides du NYSE et du NASDAQ, 2000-2002, données à la minute. Événement = variation de 2 à 6 % en 10 à 120 minutes ET égale à 6 à 10 fois la volatilité normale de la même tranche horaire (moyenne des 60 jours précédents). Les 5 premières et les 60 dernières minutes de la séance sont exclues. Un seul événement par jour et par action.

| Marché (filtre 4 %, 8 fois, 60 minutes) | Après une baisse : 0-10 min | 0-30 min | 0-60 min | Après une hausse : 0-10 min |
|---|---|---|---|---|
| NYSE (222 baisses, 175 hausses) | +0,777 % (t 5,61) | +1,061 % | +1,022 % | −0,698 % |
| NASDAQ (215 baisses, 273 hausses) | +0,916 % | +1,685 % | +1,931 % | −1,140 % |

- S23 : plus le filtre est strict, plus le rebond est grand (NYSE : 0,507 % avec 2 % et 6 fois, 628 cas ; 1,317 % avec 6 % et 10 fois, 94 cas). Un mouvement trop court (10 minutes) ne donne pas de rebond significatif après une hausse. Les grands écarts d'ouverture (clôture → ouverture) ne montrent pas d'effet stable.
- S23, après frais : achat au prix ask à la minute 0, vente au prix bid 30 à 60 minutes plus tard : +2,686 % (t 4,02) sur le NASDAQ après des baisses de 120 minutes (159 événements) ; encore +2,149 % en entrant 2 minutes plus tard. Sur le NYSE le spread est multiplié par 6 après l'événement et le profit devient faible ou non significatif. Le volume est multiplié par 8 à 9.
- S24 : actions du Nasdaq 100, 2014-2019. « Krach » d'une minute = rendement sous le quantile 0,1 % : −72,03 pb en moyenne ; 31 % sont repris à la minute suivante ; le spread passe de 5,72 à 14,67 pb ; volume multiplié par 7,5. Pas de stratégie nette de frais dans la partie lue.
- E19 : moins de 40 % des mini-krachs d'actions se referment entièrement.
- E9 et E10 (résumés seuls, futures d'indices) : retournements intrajournaliers significatifs après de grandes variations à l'ouverture, de 1987 à 2002, plus forts après de grandes hausses ; la significativité est « fortement réduite » une fois le spread pris en compte (E9). Sur les futures S&P 500 et Hang Seng, retournements exploitables après frais « même s'ils ne sont pas très significatifs » (E10).
- E18 (résumés) : après une variation anormale, la stratégie contrarienne par robot n'est pas rentable ; le prix continue dans le sens du mouvement anormal le jour même et repart en sens inverse le lendemain.
- À retenir : il y a deux choses différentes. Un mouvement « fort » au sens courant (2 SD, RSI sous 30) continue plutôt (2.7, 2.8). Un mouvement vraiment rare (6 à 10 fois la volatilité normale de l'heure, sur 60 à 120 minutes) rebondit sur des actions. Rien de tel n'a été trouvé pour un indice.

### 2.14 Niveaux et balayages

- S26 (future Nasdaq, 15 minutes, 2022-2026) teste l'idée répandue : Londres casse la plage de la séance d'Asie, re-clôture dedans, puis New York va vers l'autre bord. Le signal apparaît 43,9 % des jours. Le signal haussier (bas balayé) a raison 46,9 % du temps (p 0,352, comme une pièce). Le signal baissier (haut balayé) a raison 39,9 % du temps (p 0,002) : il est inversé.

| Signal et tendance journalière (moyenne exponentielle 20 jours ± 0,5 %) | Jours | Signal correct |
|---|---|---|
| Haussier, tendance haussière | 112 | 61,6 % |
| Haussier, tendance baissière | 71 | 29,6 % |
| Baissier, tendance haussière | 153 | 24,8 % |
| Baissier, tendance baissière | 72 | 70,8 % |
| En range (haussier / baissier) | 43 / 33 | 37,2 % / 42,4 %, non significatif |

- S26 : « le signal reflète la direction de la tendance, et c'est la tendance qui prédit ». 57 % des signaux valides atteignent leur cible avant 9h40, heure d'entrée prévue par la méthode ; la règle mécanique complète ne donne que 6 trades en 4 ans.
- E6 : balayage d'un niveau puis retour, future Nasdaq 2010-2019 : 3 179 trades, 21,7 % de gagnants, +18,94 $ brut et +3,18 $ net par trade, PF 1,02 ; classé « fragile » par l'auteur.
- E22 : « Candle Range Theory » (une bougie fixe une plage, la suivante balaye un côté et re-clôture dedans), future Nasdaq, bougies de 4 heures : 3 383 trades, 49,3 % de gagnants, −11 $ par trade après frais ; les mêmes trades pris dans un sens tiré au hasard perdent moins (−5 $). En 1 heure : 15 454 trades, 47,5 %, −19 $.
- E4 : plus haut / plus bas de la veille touché à la première barre de 15 minutes (future Dow, 2020-2026) : 281 trades, 65,5 % de gagnants, +68 $ brut et +52 $ net par trade, PF 1,33 (variante stricte, cible proche) ; 536 trades, 44,0 %, PF 1,26 (cible lointaine). L'auteur classe quand même toutes les variantes « enterrées » (la meilleure échoue à une porte sur six). La même règle sur l'or : 0 sur 4.
- E5 : règle des 80 % du Market Profile (future S&P, 30 minutes) : 270 trades, 61,9 % de gagnants, +100,86 $ net par trade, PF 1,32 ; la zone de valeur est traversée 61,5 % du temps, pas 80 % ; « enterrée » aussi.
- S16 : sur les futures d'indices américains, le retour à la moyenne s'en sort mieux que la tendance (57 % des tests positifs après frais contre 45 %), l'inverse de l'or et des devises. Mais les quatre versions qui passent toutes les portes sont en données journalières, hors scalping.

### 2.15 Gaps et retournement nuit → jour (voir le fichier voisin)

Ce sujet appartient au fichier `ouvertures_fermetures_gaps.md`. Ce qui a été lu ici en passant :

- S15 (CFD avec spread) : les gaps se comblent 89 à 91 % du temps, mais ceux de moins de 0,1 % se comblent environ 97 % du temps, et ceux de 0,5 à 1 % sur le Nasdaq 16 % du temps. « The fillable gaps are not tradable and the tradable gaps do not fill. » US30, tous les gaps : 1 412 trades, 93,0 % de gagnants, PF 1,00.
- S21 : contrer le gap sur le micro-future Nasdaq échoue aux trois heures d'entrée testées.
- E21 : une réplique récente du retournement nuit → jour sur S&P 500, Nasdaq 100 et Nikkei 225 trouve +1,91 pb par jour (2015-2026) là où l'article d'origine annonçait +36,40 pb ; négatif après un spread de détail.
- S25 : prendre à la clôture une position contraire au rendement des 30 dernières minutes et la garder jusqu'à 30 minutes après l'ouverture suivante : un peu plus de 12 pb par jour (stratégie normalisée, 1990-2015, frais non comptés), davantage quand le VIX est haut.
- S28 : le retournement de fin de journée existe entre actions du S&P 500 (environ 3 pb par jour brut) ; pour l'indice entier : 0,74 pb (t 0,55).
- E17 : sur les futures Nikkei, lien négatif entre le rendement de la nuit et celui de la journée suivante, plus fort quand la séance de nuit est longue.

### 2.16 Les coûts

- S16 : les coûts prennent en médiane 84 % du gain brut des règles de retour à la moyenne (80 % pour la tendance). E2 : sur 537 versions, 32 % gagnent avant frais et perdent après ; part des coûts 46 % sur les futures d'indices, 108 % sur l'or, 126 % sur les devises ; 122 % pour les versions à plus de 182 trades par an, 23 % sous 60 trades par an.
- S17 : première étude du site sur le S&P (28 variantes, 41 226 trades) : +1 264 564 $ avant frais, −3 548 $ après.
- S12 : « Express the cost as a share of the target before trading a scalp: here it was more than a tenth. »
- S7 : un aller-retour de 3,00 à 4,50 $ par micro-contrat pour 20 à 60 $ de risque : 5 à 22 % du risque est parti avant de commencer. Des stops serrés veulent dire plus de contrats, donc plus de frais.
- S15 : dans ses données de courtier, le spread du US500 et du NASDAQ est bien plus large que celui du Dow, et c'est « la contrainte » de toute règle de retour à haute fréquence. À vérifier chez Fusion avec les spreads mesurés, indice par indice.
- S3 : la règle inverse (suivre 5 clôtures du même côté du VWAP) gagne +1,25 puis +1,73 pb brut par trade et devient rentable sous 0,0086 % de coût par côté ; 4 trades par séance, 26 % de gagnants. E3 : inverser une règle perdante ne suffit pas : sur 144 versions inversées, 34 sont positives ensuite et aucune ne passe toutes les portes. « Reversing flips the result, not the costs. »

### 2.17 Le rebond bid-ask : un faux retour à la moyenne

- E14 (future DAX) : autocorrélation d'un pas à l'autre de −0,306 sur les prix de transaction, −0,133 sur le dernier prix du meilleur niveau, −0,082 sur le milieu de fourchette. Calcul fait ici : 0,082 / 0,306 ≈ 27 % ; près des trois quarts du « retour » mesuré sur les prix de transaction viennent donc du va-et-vient entre bid et ask.
- E15 (actions américaines, milieu de fourchette) : −0,66 % à 1 seconde, −0,03 % à 20 secondes, minimum −2,70 % à 15 minutes.
- E16 : les retournements disparaissent quand on calcule les rendements de bid à bid ou d'ask à ask.
- S24 : hors krach, chaque minute reprend environ 10 % de la minute précédente, mais sur des prix de transaction.
- S20 : laisser une barre d'écart entre la dernière donnée des variables et le début de l'étiquette enlève ces effets de bord.
- Pour ScalpIA : des barres faites du dernier tick, quand il saute du bid à l'ask, montrent un retour à la moyenne qu'on ne peut pas encaisser. Des rendements de bid à bid n'ont pas ce défaut (E16), mais une barre « bid seul » cache le spread payé à l'achat (remarque faite ici). Donc : signal sur le milieu, exécution au bid et à l'ask.

### 2.18 Filtres et méta-modèles

- S31 : future S&P, modèle de base = Bollinger à 1,5 SD (retour à la moyenne), puis une forêt aléatoire qui décide « trader ou non » (variables : RSI 14, volatilité, moyennes mobiles, autocorrélation, momentum). Hors échantillon (2018) : la précision, c'est-à-dire la part des trades pris qui gagnent, passe de 0,17 à 0,20 ; l'« exactitude » passe de 17 % à 63 %, surtout parce que le modèle dit « ne pas trader » la plupart du temps. Frais non mentionnés. Les auteurs : si le modèle de base est mauvais, le méta-modèle ne fait sans doute que réduire la perte.
- E20 (résumé seul) : méta-modèle sur un suivi de tendance en 15 minutes (futures chinois) : AUC d'environ 0,5 ; le méta-modèle n'accepte que 1,44 à 6,76 % des événements.
- S7 : des filtres plus stricts « améliorent » régulièrement le résultat, mais seulement en réduisant le nombre de trades (chaque trade reste une petite perte). « The best VWAP strategy is the one that never trades. »
- S11 : le RSI « coupe le nombre de trades, pas la perte par trade ». S20 : monter le seuil réduit le nombre d'occasions plus vite que le gain n'augmente. S1 : aucune combinaison ne fait mieux que ses parts.
- S14 : 294 réglages de RSI survendu sur micro-futures (RSI 2 ou 14 ; barres 1, 5 ou 15 minutes ; seuils 10, 20, 30) : aucun ne bat la stratégie de base ; le meilleur (+0,087R sur 1 051 trades) a p = 0,62 contre un témoin corrigé. 188 réglages de « confluence » d'indicateurs : meilleur +0,100R, p = 0,079.
- S21 : les deux seuls signaux validés de cette étude ne sont pas des fades mais des signaux de régime (modèle à mélange gaussien) avec entrée sur repli : +11,82 points (t 3,11, 196 trades) et +4,09 points (t 4,30, 247 trades, 61,54 % de gagnants). Un retard d'une barre de 15 minutes fait passer le second de t +4,30 à t −2,78.

### 2.19 Erreurs avouées par les auteurs

- S10 : une première version annonçait +46,90 $ par trade (t 13,74) pour une règle de repli. C'était un bug : le code regardait le futur de chaque ordre limite et supprimait les ordres touchés plus tôt, c'est-à-dire les perdants. Corrigé : −23,99 $. « A good explanation attached to an artefact is harder to dislodge than a bad one. »
- S29 : l'ancienne chaîne de calcul de l'auteur donnait des gains même sur un marché aléatoire. Recalcul : aucune de ses 25 combinaisons de cassure ne bat le marché aléatoire ; −0,08R par trade après coûts.
- S13 et S14 : un témoin mal choisi flatte le signal. Le témoin doit partir du même état d'entrée (même distance à la moyenne).
- S3 : la page porte une correction datée du 18 décembre 2026 (le détail de la correction n'a pas été noté).

---

## 3) Hypothèses testables

### Conventions communes (à figer avant tout test)

- Données : barres 1 minute bid et ask ; barres 1 seconde bid et ask pour H9. Prix de signal = milieu, (bid + ask) / 2. Exécution à l'ouverture de la barre suivante, à l'ask pour acheter, au bid pour vendre. Frais = le spread réel à cet instant. Jamais de barres « dernier tick » pour mesurer un retour, ni de barres « bid seul » pour compter un gain (2.17).
- Une barre d'écart entre la dernière barre utilisée par les variables et le début de l'étiquette (S20).
- Heure : fuseau de la bourse au comptant de l'indice. Séance de jour des indices américains : 09h30-16h00 New York.
- `VWAP(m)` : depuis l'ancre, moyenne cumulée du prix typique (haut + bas + clôture) / 3 des barres 1 minute, pondérée par le nombre de ticks de chaque minute (S1). Variante témoin à poids égaux (S1 : écart médian d'environ 0,2 SD). Deux ancres à comparer : l'ouverture de la séance de jour (S2, S3, S4) et la réouverture du soir, soit un VWAP de 24 heures (S2, S5, S8).
- `SD(m)` : deux formules (S2). A : écart-type des écarts « clôture − VWAP de la même minute » depuis l'ancre. B : écart-type des clôtures autour du VWAP actuel (bandes plus larges). `bande k = VWAP ± k × SD`. « Pas de bande » = 1 SD.
- `z(m) = (P(m) − VWAP(m)) / SD(m)` : l'écart au VWAP en écarts-types.
- `ADR20` : médiane de l'amplitude (plus haut − plus bas) des 20 séances précédentes (S6).
- `phi_T(m)` : force de tendance de S18 : statistique t d'une moyenne pondérée des rendements 1 minute des `T` dernières minutes, plafonnée à ± 2,5.
- `sigma_w(h)` : volatilité normale pour l'heure : moyenne, sur les 60 jours précédents, de la valeur absolue du rendement sur `w` minutes à la même tranche horaire `h` (S23).
- `demi` : demi-spread à l'instant. `gamma = demi / s`, où `s` est l'écart-type de l'écart à la référence (S19).
- Seuil de rentabilité d'un trade 1:1 : `(d + c) / (2d)` de gagnants, avec `d` = distance de la cible et `c` = coût aller-retour, dans la même unité (S2). Avec un stop `k` fois plus loin que la cible : `(k·d + c) / ((k + 1)·d)` (calcul fait ici avec la même logique ; pour `k` = 2 et `c` = 0 on retrouve les 66,7 % de S12).
- Mesures à rendre pour chaque hypothèse : trades par jour ; win rate après spread ; gain brut par trade en pb et en multiples du spread ; seuil de rentabilité ; achat et vente séparés ; résultat par année ; résultat sans les 10 meilleurs trades (S17).
- Témoins à passer pour chaque hypothèse : (a) entrées au hasard prises dans le même état d'entrée (même distance à la moyenne, même heure), sans le signal (S13) ; (b) « jour déplacé » : mêmes règles, instants d'entrée pris un autre jour (S4, S12) ; (c) marché aléatoire : les mêmes barres avec un sens tiré au hasard (S1, S29) ; (d) plancher de bruit : le meilleur réglage d'un balayage comparé au meilleur réglage du même balayage sur des données mélangées (S14).
- Coût de test : « faible » = quelques heures de code sur les barres 1 minute d'un indice ; « moyen » = barres 1 seconde, plusieurs indices ou plusieurs séances ; « élevé » = données extérieures (VIX, VXN, gamma) ou modèle lourd.
- Gain attendu : jugé pour l'objectif ScalpIA (beaucoup de trades, win rate haut, net positif).

### H1 — Contrer la bande du VWAP (z-score) : la règle de base, à reproduire comme témoin

- Sources : S3 (règle en 1 minute), S5, S4, S8, S2, S1, S10 ; variantes d'entrée S7, S9.
- Signal : en séance de jour, à partir de 30 minutes après l'ouverture (S2), sur la clôture d'une barre 1 minute : vente si `z ≥ +k`, achat si `z ≤ −k`.
- Sortie : cible = le VWAP ; stop = la bande `k + 1` (S3, S2) ; à plat 5 minutes avant la clôture. Comparer la cible « VWAP qui bouge » et la cible « niveau du VWAP au moment de l'entrée » (S6).
- Sens : achat et vente, mesurés à part. Horizon : 10 à 45 minutes (S4 : médiane 10 à 15 minutes ; S2 : 28 à 44 minutes pour revenir au VWAP). Heures : toute la séance de jour, puis par tranche (H11).
- À balayer : `k` ∈ {1,5 ; 2 ; 2,5 ; 3} ; formule de SD A ou B ; ancre séance ou 24 heures ; poids ticks ou égaux ; déclencheur ∈ {clôture au-delà de la bande ; contact avec un ordre limite ; « mouvement raté » = barre qui dépasse la bande et clôture dedans (S7) ; re-clôture dans la bande à la barre suivante (S9)} ; stop ∈ {bande k + 1 ; miroir 1:1 ; 1,5 SD plus loin (S10) ; aucun, avec sortie à l'heure} ; seulement le premier contact du jour (S10) ou tous les contacts (S3).
- Annoncé : voir 2.1. Avec stop à 3 SD : 26 à 27 % de gagnants, −0,43 à −0,54 pb brut par trade, 8 trades par séance (S3). Sans stop ou avec stop large : 62 à 72 % de gagnants et perte quand même (S5, S4). PF 0,67 à 0,89 sur le S&P selon la bande et la période ; 0,70 à 1,11 sur le Nasdaq, les valeurs au-dessus de 1 ne concernant que les deux dernières années (S2).
- Échecs connus : perd avant frais ; le stop est touché deux fois sur trois ; sans stop le compte est liquidé ; ré-entrées en rafale les jours violents ; entrées trop tôt quand les bandes sont étroites (S3).
- Coût de test : faible.
- Gain attendu : faible (résultat négatif attendu). À faire quand même : c'est le témoin qui valide la chaîne de calcul du projet, et il produit la liste d'événements dont H3, H10, H11 et H15 ont besoin.

### H2 — Bollinger et RSI court : contrer la sortie de bande

- Sources : S11 (CFD, spread seul), S1 (CFD), S9, S14, E7, E1.
- Signal, sur barres de 1, 5 ou 15 minutes du prix milieu : (a) clôture sous la bande basse de Bollinger(20, 2) : achat ; au-dessus de la bande haute : vente (S9, E7) ; (b) la même chose, confirmée par une re-clôture dans les bandes à la barre suivante (S11) ; (c) RSI(2) sous 10 avec clôture au-dessus de l'EMA 200 : achat (S1) ; RSI(2) sous 20 ou RSI(14) sous 30 (S14, S11) ; (d) z-score sur 20 barres ≤ −2 (S9) ; (e) Keltner : EMA 20 ± 2 ATR (S9).
- Sortie : bande médiane (qui bouge) ; stop à 1,5 ATR(14) (S11) ; ou sortie à l'heure après 45 minutes (S1).
- Sens : achat et vente, mesurés à part. Horizon : 45 à 75 minutes en barres de 15 minutes (S1, S11). Heures : toute la séance.
- À balayer : barre ∈ {1 ; 5 ; 15} minutes ; largeur de bande ∈ {1,5 ; 2 ; 2,5} ; seuil RSI(2) ∈ {5 ; 10 ; 20} ; RSI(14) au signal « entre 30 et 70 » contre « extrême » (S11).
- Annoncé : CFD en 15 minutes : Nasdaq 100 44,9 % de gagnants, PF 0,89 ; S&P 500 44,3 %, PF 0,84 ; DAX 45,5 %, PF 0,92 ; trade moyen −0,006R avant frais et −0,090R après (S11). CFD en 15 minutes, tenue 45 minutes, brut : RSI(2) sous 10 : +0,27 pb (Europe) et +0,16 pb (États-Unis) ; sous la bande basse : +0,40 et +0,77 pb ; RSI + Bollinger sur le DAX : net −1,68 pb, t −3,39 (S1). Futures en 15 minutes sans frais : 56 à 63 % de gagnants et perte en points (S9). Micro-future Nasdaq en 1 minute : aucun des 294 réglages de RSI ne bat la stratégie de base (S14).
- Échecs connus : gain brut sous 1 pb ; le RSI réduit le nombre de trades, pas la perte par trade ; sur les indices américains les signaux à RSI extrême continuent jusqu'au stop ; les combinaisons ne font pas mieux que leurs parts.
- Coût de test : faible.
- Gain attendu : faible (négatif attendu). Sert de second témoin et donne des variables (niveau du RSI au contact).

### H3 — Retour au VWAP selon le contexte du contact

- Sources : S2 (tableau 2.4), S6, S7 (VWAP plat), S3 (début de séance).
- Événement : le premier contact du jour de chaque bande et de chaque côté (`k` ∈ {2 ; 3}), comme dans H1.
- Classement de chaque événement : (a) part de la séance écoulée : 1er quart, 2e quart, jusqu'à 80 %, dernier cinquième ; (b) pente du VWAP sur les `n` dernières minutes : vers le contact, plate, à l'opposé ; (c) largeur des 30 premières minutes : étroite, normale, large (les seuils de S2 n'ont pas été notés ; proposition faite ici : la comparer à sa médiane des 20 dernières séances) ; (d) amplitude de la nuit au moins 1,5 fois l'habituelle, ou non ; (e) bande haute ou basse ; (f) distance au VWAP en fraction d'`ADR20`, avec les tranches de S6 : 0,05 ; 0,1 ; 0,2 ; 0,35.
- Trade : contrer seulement dans les cases favorables de S2 (par exemple 1er quart, 30 premières minutes étroites, VWAP non plat). Cible ∈ {demi-pas de bande ; niveau fixe du VWAP ; VWAP qui bouge}. Stop : au moins un pas de bande (S2 : plus serré, c'est dans le bruit).
- Sens : achat et vente à part (S2 : la bande basse revient plus souvent). Horizon : 15 à 60 minutes. Heures : surtout le 1er quart de la séance ; rien dans le dernier cinquième.
- À balayer : `n` ∈ {15 ; 30 ; 60} minutes ; seuil de « pente plate » ; seuils « étroit » et « large » ∈ {0,75 ; 1 ; 1,5} fois la médiane ; cible ∈ {0,5 SD ; 1 SD ; VWAP}.
- Annoncé : chances de retour au VWAP en 60 minutes de 9 % à 77 % selon la case (S2). Aucun résultat en argent par case dans la source.
- Échecs connus : « revenir au VWAP » n'est pas « gagner », car le VWAP vient vers le prix (S6, S2) ; au contact c'est pile ou face (2.5) ; choisir les cases après coup, c'est du sur-ajustement : figer les cases avant, garder la période de contrôle ; S3 trouve que le début de séance est le pire moment pour sa règle.
- Coût de test : faible.
- Gain attendu : moyen comme variables de contexte pour l'IA (c'est la variation conditionnelle la mieux documentée de la famille) ; faible comme règle seule.

### H4 — Petits écarts : retour ; grands écarts : continuation

- Sources : S18 (forme de la relation), S11 (RSI extrême à la bande = continuation), S3, S6, S20, E3.
- Mesure d'abord, sans trade : pour `T` ∈ {2 ; 4 ; 8 ; 16 ; 32 ; 64} minutes, calculer `phi_T` à chaque minute ; ranger sa valeur absolue en dix tranches ; mesurer le rendement du milieu sur les 1, 5 et 15 minutes suivantes (avec une barre d'écart), compté dans le sens de `phi`.
- Hypothèse : rendement négatif (retour) quand `phi` est petit ou moyen ; rendement positif (continuation) quand `phi` est grand ; bascule vers 30 minutes d'horizon.
- Deux occasions à en tirer : (a) contrer quand `phi` est dans la zone de retour ET que l'écart dépasse le seuil de H5 ; (b) ne pas contrer, ou suivre, quand `phi` dépasse un seuil haut, ou quand RSI(14) est sous 30 ou au-dessus de 70 au contact d'une bande (S11).
- Sens : les deux. Sortie : à l'heure (1, 5 ou 15 minutes) pour la mesure ; cible et stop d'un pas de bande pour le trade. Horizon : 1 à 15 minutes. Heures : à mesurer par heure et par indice.
- À balayer : `T` ; bornes des tranches ; indice (S18 : à court terme les coefficients changent selon la classe d'actif et le fuseau).
- Annoncé : pour l'ensemble des futures, `b` = −0,912 % (t −13,6), `c` = +0,259 % (t 4,6), R² de 0,43 pb : effet très petit (S18). CFD d'indices américains : +0,040R et +0,036R par trade quand le RSI est entre 30 et 70, −0,079R et −0,068R quand il est extrême (S11). Aller avec le mouvement plutôt que vers le VWAP : +1,10 $ contre −5,09 $ par trade (S6).
- Échecs connus : S18 utilise des prix de dernière transaction (son terme de rebond `e` est fort) : il faut refaire la mesure sur le milieu ; « difficile à exploiter face aux coûts » (S18) ; pas d'inversion de signe exploitable sur QQQ et SPX en 15 minutes (S20) ; suivre au lieu de contrer ne règle pas les frais (E3).
- Coût de test : faible.
- Gain attendu : faible comme règle. Moyen à élevé comme information pour l'IA : elle fixe le sens de base, ne pas contrer les extrêmes.

### H5 — Seuil d'entrée fixé par le spread

- Sources : S19 (théorie), S2 (seuil de rentabilité), S12 (coût = 13 % de la cible).
- Définition : référence `M` = moyenne courte du milieu (EMA de 5, 10 ou 20 minutes) ou VWAP ; écart `G = P − M` ; `s` = écart-type de `G` sur 30, 60 ou 120 minutes ; `demi` = demi-spread à l'instant. Seuil `theta* = (demi + racine(demi² + 4·s²)) / 2`.
- Signal : achat si `G ≤ −theta`, vente si `G ≥ +theta`.
- Sortie : quand `G` revient à zéro ; sinon sortie à l'heure (durée à balayer : 5, 15 ou 30 minutes ; ce choix n'est pas dans la source).
- Sens : les deux. Horizon : quelques minutes à 30 minutes. Heures : celles où `gamma` est le plus petit.
- Mesures : (1) `gamma = demi / s` par indice et par heure : c'est le classement des indices et des heures où un retour à la moyenne a une chance ; (2) gain net par trade selon `theta / theta*` ∈ {0,6 ; 0,8 ; 1 ; 1,2 ; 1,5}.
- Annoncé : rien de mesuré (« nothing is calibrated »). La théorie dit : entrer dès que l'écart couvre le spread rapporte zéro ; l'optimum est plat ; en simulation le vrai optimum est environ un cinquième plus serré que la formule.
- Échecs connus : le modèle suppose que l'écart revient vraiment vers `M` ; les mesures sur indices disent que ce retour est faible ou nul à 5-15 minutes (S20 ; S21 : Hurst 0,59) ; le « prix efficient » ne s'observe pas.
- Coût de test : faible.
- Gain attendu : faible à moyen. Utile surtout comme « porte de coût » (pas de trade de retour si l'écart est sous `theta*`) et pour choisir l'indice par son `gamma`.

### H6 — Rebond après un mouvement anormal pour l'heure

- Sources : S23 (règle), S24, E19, E9, E10 ; contre-exemples S18, E18.
- Signal : événement quand la valeur absolue du rendement sur `w` minutes dépasse `m × sigma_w(h)`, avec `w` ∈ {10 ; 30 ; 60 ; 120} et `m` ∈ {4 ; 6 ; 8 ; 10} (S23 utilise 6 à 10 ; la valeur 4 est ajoutée ici pour avoir plus de cas). Exclure les 5 premières et les 60 dernières minutes de la séance ; un événement par jour ; événements espacés d'au moins 60 minutes (S23). Les seuils en pourcentage de S23 (2 à 6 %) valent pour des actions et ne sont pas repris.
- Trade : sens contraire au mouvement ; entrée à la minute 0 ou 2 minutes après (S23) ; sortie à l'heure après 10, 30 ou 60 minutes.
- Filtre de coût : pas d'entrée si le spread dépasse `q` fois son niveau normal pour l'heure, `q` ∈ {1,5 ; 2 ; 3}.
- Sens : les deux, à part (S23 : rebond après une baisse et repli après une hausse). Heures : hors début et fin de séance.
- Annoncé (actions, 2000-2002) : +0,78 % à 10 minutes et +1,06 % à 30 minutes après une baisse (NYSE) ; +1,69 % à 30 minutes (NASDAQ) ; après frais de spread +2,69 % (t 4,02) sur le NASDAQ après des baisses de 120 minutes ; plus le filtre est strict, plus le rebond est grand ; les mouvements de 10 minutes ne donnent pas de rebond significatif. Actions du Nasdaq 100 (2014-2019) : 31 % d'un krach d'une minute est repris à la minute suivante, et le spread passe de 5,72 à 14,67 pb (S24).
- Échecs connus : aucune étude sur un indice n'a été trouvée ; un indice bouge moins qu'une action, donc peu d'événements ; le spread s'élargit au pire moment (multiplié par 6 au NYSE) ; les jours d'annonce, ni suivre ni contrer (E22) ; les mouvements forts « ordinaires » continuent (S18, S11) ; moins de 40 % des mini-krachs se referment entièrement (E19).
- Coût de test : moyen (profil de volatilité par heure, série de spread).
- Gain attendu : faible pour le nombre de trades (événements rares). Moyen comme occasion rare de bonne qualité, et comme variable « mouvement divisé par la volatilité normale de l'heure ».

### H7 — Acheter les replis seulement

- Sources : S13, S12, S9, S3, S16, E1, S14, S22.
- Signal : les entrées « achat » de H1 et H2 seulement, avec ou sans filtre de tendance : clôture au-dessus de la moyenne de 200 barres (E1) ou au-dessus du pivot de la veille (S14). Barres de 1, 5, 15 et 60 minutes.
- Sortie : bande médiane ou moyenne de 5 barres (E1) ; stop à 2 ATR(14) (S13) ou 3 ATR (E1) ; limite de 24 barres.
- Sens : achat seulement. Horizon : de quelques minutes à 24 barres. Heures : barres closes entre 10h00 et 16h00 dans E1.
- Témoin obligatoire : des achats au hasard sous la bande médiane, aux mêmes heures (S13 : +77 $ contre +125 $ pour le signal) ; et « acheter aux mêmes moments sans le signal » (S14).
- Annoncé : future S&P en 60 minutes, achat seul : PF 1,16 en développement, t 1,12, 81e centile contre le témoin apparié (S13). RSI(2) achat seul : +26 102 $ sur 412 trades, t 1,26 (E1). Retour à la moyenne en achat seul : positif avant frais dans 92 % des versions contre 63 % en achat + vente (S16).
- Échecs connus : ce gain est en bonne partie la hausse du marché sur la période testée (S14, E1) ; rien de significatif (t autour de 1) ; en 1 à 5 minutes les frais l'effacent (S3 : l'achat seul reste négatif) ; ne se transporte pas à d'autres marchés (S17) ; peu de trades en 60 minutes.
- Coût de test : faible.
- Gain attendu : faible à moyen. C'est surtout une consigne : toujours mesurer achat et vente à part, et ne pas prendre la dérive de l'indice pour un signal.

### H8 — Europe : continuation ; États-Unis : léger retour, après ± 2 SD du VWAP

- Source : S1.
- Mesure : pour chaque indice (GER40, UK100, FRA40, EUSTX50, US500, NAS100, US30), au premier contact de ± 1, ± 2 et ± 3 SD du VWAP journalier (poids ticks, série de 24 heures comme S1 ; puis avec l'ancre de séance), rendement du milieu dans le sens du retour après 5, 15, 30 et 60 minutes, et jusqu'à la clôture.
- Occasions possibles : sur les indices européens, ne pas contrer, ou suivre ; sur les indices américains, retour lent jusqu'à la clôture (1 à 2 trades par jour au plus).
- Sens : les deux. Sortie : à l'heure. Horizon : 60 minutes à la fin de la journée. Heures : séance au comptant de chaque indice.
- Annoncé : à 60 minutes, −0,81 pb brut (Europe) et +0,16 pb (États-Unis) ; à la clôture −1,70 pb et +3,06 pb (1,25 à 4,17 pb selon la bande) ; aucun test américain n'atteint t net 2.
- Échecs connus : gain brut plus petit que le coût (1,58 à 3,43 pb dans S1) ; période 2015-2022 sans réserve ; paramètres standards seulement ; HK50, JP225, AUS200 non testés.
- Coût de test : moyen (plusieurs indices).
- Gain attendu : faible. Sert à choisir l'indice et le sens par défaut.

### H9 — Le contact de bande à la seconde : un réservoir d'occasions

- Sources : S2 (étude à 15 secondes), S12 (bandes d'erreur standard en 2 minutes).
- Événement : premier contact du prix milieu avec une bande, après une barre close à l'intérieur. Bandes à tester : VWAP ± 2 SD et ± 3 SD (S2) ; bandes d'erreur standard de S12 (droite des moindres carrés sur 21 clôtures de barres 2 minutes, ± 2 erreurs standard, lissage sur 3 barres).
- Étiquette : lequel est atteint en premier, `+d` (retour) ou `−d` (poursuite), mesuré sur les barres 1 seconde bid et ask, avec `d` ∈ {0,25 ; 0,5 ; 1} pas de bande (S2), ou `d` = distance jusqu'à la ligne du milieu (S12). Noter aussi le temps jusqu'à la décision.
- Trade testé : contre le contact, cible `d`, stop `d` (1:1) ou `2d` (S12) ; et son miroir « avec le contact ».
- Sens : achat et vente à part (S12 : la vente perd, l'achat est à peine positif avant frais). Horizon : de quelques secondes à quelques minutes (médiane de décision 24 à 53 secondes dans S2). Heures : 09h46-15h45 dans S12 ; à découper ensuite par H11.
- À balayer : bande ; `d` ; rapport stop / cible ∈ {1 ; 2} ; ré-entrée après un stop permise ou non ; entrée au contact (ordre limite) ou à la barre suivante (ordre au marché).
- Annoncé : retour d'abord dans 44 à 54 % des cas ; PF après coûts de 0,46 à 1,13 selon le marché et le sens, sur 149 séances seulement (S2). S12 : 18,5 trades par jour, 49,3 % de gagnants en 1:1, 65,1 % avec un stop double (il en fallait 66,7 %), brut −2,32 $ et −1,58 $ par trade, toutes les années perdantes.
- Seuil à battre (calcul fait ici avec les spreads annoncés par Fusion, à remplacer par les spreads mesurés) : pour une cible de 4,7 points d'indice S&P (médiane de S12) et un coût de 0,32 point (spread annoncé du US500), un trade 1:1 demande (4,7 + 0,32) / 9,4 ≈ 53,4 % de gagnants. Avec le coût de S12 (0,62 point) : 56,6 %.
- Échecs connus : pile ou face ; un ordre limite « rempli au contact » est optimiste (S12) ; les ré-entrées après stop font plus d'un tiers des trades de S12 ; l'étude à 15 secondes ne couvre que 149 séances.
- Coût de test : moyen (barres 1 seconde).
- Gain attendu : faible comme règle. Moyen comme réservoir d'occasions pour l'IA : beaucoup d'événements par jour, issue binaire presque équilibrée, seuil de rentabilité connu d'avance.

### H10 — Régime du jour, connu avant l'occasion

- Sources : S29, S30, S2, S22, S25, E8, E11, E12, E13.
- Variables, toutes connues avant l'événement : (a) amplitude moyenne des 5 derniers jours, classée en tiers de sa distribution sur 250 jours (S29) ; (b) largeur de la première heure divisée par sa médiane 60 jours : au plus 0,75 ; entre les deux ; au moins 1,5 (S30) ; clôture de la première heure dans les 20 % extrêmes de son amplitude, ou non (S30) ; (c) largeur des 30 premières minutes (S2) ; (d) amplitude de la nuit au moins 1,5 fois l'habituelle (S2) ; (e) jour « VVG » : rendement absolu des 30 premières minutes, gap absolu et activité de la première barre tous dans leur tiers supérieur (S22 utilise le volume ; ici le nombre de ticks) ; (f) si la donnée existe : niveau du VIX la veille, VIX en hausse la veille (S29), VXN (E8).
- Hypothèse : les contacts de bande (H1, H9) reviennent plus souvent les jours à première heure étroite, à nuit calme, en amplitude récente basse ou moyenne ; ils échouent plus souvent les jours à première heure large et proche d'un extrême.
- Trade : celui de H1 ou H9, pris ou non selon le régime. Sens : les deux. Sortie et horizon : ceux de H1 ou H9. Heures : après la première heure pour les variables (b), dès 10h00 pour (c).
- À balayer : seuils 0,75 et 1,5 de S30 ; fenêtres 5 jours / 250 jours de S29 ; régime utilisé comme filtre ou comme simple variable du modèle.
- Annoncé : 31,5 % de jours de tendance après une première heure large contre 8,5 % après une étroite (S30) ; jours de range 33,3 % → 25,4 % du tiers bas au tiers haut du VIX (S29) ; retour au VWAP en 60 minutes 55 % contre 33 % selon la largeur des 30 premières minutes (S2).
- Échecs connus : « une inclinaison, pas un interrupteur » : même au mieux, 86 % des jours ne sont pas des jours de tendance (S29) ; un huitième seulement de l'effet vu après coup est exploitable (S29) ; les chiffres en R des fades par régime ne sont pas prouvés et changent de sens selon la sortie (S29) ; sources en désaccord sur le gamma (S29 contre E11, E12) ; la séance la plus calme est la pire pour le fade (S10) ; à mi-séance le type de jour n'est juste qu'une fois sur deux (E23) ; les jours VVG se retournent depuis leur sommet (77,6 %) mais sans sens exploitable (S22).
- Coût de test : faible avec les seules données du projet ; élevé avec le VIX, le VXN ou le gamma.
- Gain attendu : moyen. C'est le conditionnement le mieux appuyé, mais il ne déplace les chances que de quelques points.

### H11 — Tranches horaires et séances

- Sources : S10, S4, S2, S3, S14, S21.
- Mesure : la règle H1 et l'événement H9, découpés par séance (Asie 20h00-03h00, Londres 03h00-08h00, New York 09h30-16h00, en heure de New York : S10) et par heure de la séance de jour, avec le spread réel de chaque heure.
- Sens, sortie, horizon : ceux de H1 ou H9.
- Annoncé : sur le future S&P, le fade du premier contact à 2 SD : New York −0,78 $ par trade (t −0,09), Londres −5,76 $, Asie −22,55 $ (t −8,16) (S10) ; toutes les heures de la séance de jour perdent (S4) ; frais de nuit 0,066R par trade contre 0,026R aux heures régulières (S14).
- Échecs connus : la « séance calme » n'aide pas ; avec un volume 26 fois plus faible, le résultat d'une règle change à peine (S10) ; en fin de séance il ne reste plus le temps de revenir (S2).
- Coût de test : faible.
- Gain attendu : faible. Sert à fixer les heures permises et à vérifier que le spread de nuit du CFD n'efface pas tout.

### H12 — Balayage d'une plage puis retour dedans : suivre la tendance du jour, pas le retour

- Sources : S26, E6, S21, E22.
- Événement (S26, heures à adapter à chaque indice) : plage de la séance d'Asie, 19h00-00h00 New York. Entre 02h00 et 05h00, une barre de 15 minutes dépasse la plage d'au moins `delta`, avant 04h00, puis une barre re-clôture dans la plage avant 05h00.
- Régime : tendance journalière haussière si la clôture est à plus de 0,5 % au-dessus de sa moyenne exponentielle 20 jours ; baissière si elle est à plus de 0,5 % au-dessous ; sinon « range ».
- Trade à tester : dans le sens de la tendance journalière, et non dans le sens du « retour » ; entrée à la barre de re-clôture ou à 05h00 ; sortie au milieu de la plage, au bord opposé ou à 16h00. Pas de trade en range.
- Sens : celui de la tendance. Horizon : quelques heures. Heures : entrée pendant la séance de Londres.
- Témoin indispensable : la même entrée dans le sens de la tendance, sans le balayage.
- À balayer : `delta` ∈ {5 ; 10 ; 15 ; 20} points Nasdaq, ou 15 % de la plage ; moyenne de 10, 20 ou 50 jours.
- Annoncé : signal 43,9 % des jours ; dans le sens de la tendance, la clôture finit du bon côté du milieu de la plage 61,6 % et 70,8 % du temps ; contre la tendance 29,6 % et 24,8 % ; rien en range. Aucune entrée ni sortie testée, pas de frais.
- Échecs connus : « c'est la tendance qui prédit » (S26) : le balayage n'ajoute peut-être rien ; 57 % des cibles sont atteintes avant l'heure d'entrée de la méthode ; ailleurs, contrer un balayage donne PF 1,02 « fragile » (E6), −2,20 points nets (S21), ou moins bien que le hasard (E22) ; la mesure de S26 (clôture du jour) est grossière.
- Coût de test : faible.
- Gain attendu : faible à moyen ; au plus 0,4 événement par jour.

### H13 — Niveaux de la veille (extraits seulement : relire la source avant de coder)

- Sources : E4 (plus haut et plus bas de la veille à l'ouverture), E5 (zone de valeur), E8 (clôture ± VXN/16).
- (a) E4 : la première barre de 15 minutes de la séance atteint le plus bas de la veille, ou s'en approche à moins de 10 % de l'amplitude moyenne des 20 jours. Achat 1 tick au-dessus du plus haut de la première barre verte parmi les barres 2 et 3, avant la fin de la barre 4. Stop sous le plus bas du jour. Cible 1 = plus haut de la première barre ; cible 2 = plus haut de la veille ; sinon sortie à la clôture. Miroir au plus haut de la veille. Un trade par jour.
- (b) E5 : règle des 80 % du Market Profile, en barres de 30 minutes (règles exactes non lues).
- (c) E8 : franchissement de « clôture de la veille ± VXN/16 », puis retour ; sortie à 30 minutes.
- Sens : contre le mouvement qui a touché le niveau. Horizon : 15 minutes à la fin de la séance. Heures : la première heure pour (a).
- Annoncé : (a) future Dow 2020-2026 : 281 trades, 65,5 % de gagnants, +52 $ net par trade, PF 1,33 ; (b) 270 trades, 61,9 % de gagnants, PF 1,32 ; (c) 85,2 % de retours dans la séance, Sharpe positif seulement si le VXN est sous 20 ou à 30 et plus.
- Échecs connus : très peu de trades (moins d'un par semaine pour (a), calcul fait ici : 281 trades en 1 709 jours) ; (a) et (b) sont classées « enterrées » par leur auteur ; (a) ne marche pas sur l'or ; (c) demande le VXN et perdait sur 2010-2017 sans filtre.
- Coût de test : faible pour (a), moyen pour (b), élevé pour (c).
- Gain attendu : faible en nombre de trades ; moyen comme variables (distance aux niveaux de la veille).

### H14 — Retournement du mouvement de fin de séance vers l'ouverture suivante (contexte, hors scalping)

- Sources : S25, E21, S28, S22, E17.
- Règle de S25 : position contraire au rendement des `N` dernières minutes de la séance, prise à la clôture, gardée jusqu'à `N` minutes après l'ouverture suivante ; `N` entre 20 et 60.
- Sens : contraire à la fin de séance. Horizon : une nuit. Heures : clôture → début de la séance suivante.
- Annoncé : un peu plus de 12 pb par jour pour `N` = 30 (stratégie normalisée, 1990-2015, frais non comptés), davantage quand le VIX est haut et après des rendements négatifs (S25). Une réplique récente du retournement nuit → jour trouve +1,91 pb par jour au lieu de +36,40 pb, et un résultat négatif après un spread de détail (E21). Pour l'indice S&P entier, le retournement de fin de journée vaut 0,74 pb (t 0,55) (S28). Les jours VVG, le sens de l'ouverture prédit négativement les 30 dernières minutes (coefficient −0,0416, p = 0,016, R² 0,046) (S22).
- Échecs connus : position gardée la nuit (frais de portage du CFD, gap) ; effet devenu très petit ; ce n'est pas du scalping.
- Coût de test : faible.
- Gain attendu : faible. À laisser au fichier `ouvertures_fermetures_gaps.md` ; ici seulement comme variable (sens des 30 dernières minutes de la veille).

### H15 — Un modèle d'IA qui trie les occasions de retour (méta-modèle)

- Sources : S31, E20, S7, S11, S20, S1, S21.
- Événements : contacts de bandes (H1, H2, H9) et mouvements anormaux (H6).
- Étiquette : triple barrière (cible, stop, limite de temps) exprimée en pas de bande, calculée au bid et à l'ask, nette du spread. Le modèle donne la probabilité que la cible soit touchée avant le stop.
- Variables : celles de la section 5.
- Décision : trader si la probabilité dépasse le seuil de rentabilité `(k·d + c) / ((k + 1)·d)` plus une marge.
- À rendre : précision (part des trades pris qui gagnent) comparée au taux de base ; gain net par trade pris ; nombre de trades gardés par jour ; les mêmes mesures sur le témoin apparié ; stabilité par année.
- Annoncé : précision hors échantillon de 0,17 à 0,20 seulement pour un Bollinger de retour sur le future S&P (S31) ; AUC d'environ 0,5 dans une étude de 2026 (E20) ; les filtres simples réduisent le nombre de trades sans réduire la perte par trade (S7, S11) ; combiner des indicateurs ne fait pas mieux que chacun d'eux (S1) ; les seuls signaux validés de S21 viennent d'un modèle de régime, et un retard d'une barre les détruit.
- Échecs connus : si le signal de départ est mauvais, le méta-modèle ne fait que réduire la perte (S31) ; une « exactitude » qui monte parce que le modèle dit presque toujours « ne pas trader » ne prouve rien ; quand on essaie des milliers de variantes, le seuil de preuve monte (t d'environ 4,8 pour 56 114 tests : S1).
- Coût de test : élevé.
- Gain attendu : moyen. C'est le cœur de l'étape 4, mais les sources lues ne montrent que de petits progrès. L'espoir vient des variables que les règles simples n'utilisent pas ensemble : contexte du contact (H3), force du mouvement (H4), coût relatif (H5), régime (H10), heure (H11).

### Ordre de test conseillé

1. H1, H2 et H9 ensemble : les témoins, la liste d'événements, les quatre contrôles. Si le projet ne retrouve pas « perdant, proche du hasard », c'est la chaîne de calcul qu'il faut vérifier d'abord.
2. H4 et H5 : deux mesures simples (forme de la relation entre force du mouvement et suite ; `gamma` par indice et par heure). Elles décident du sens par défaut et de l'indice.
3. H3, H10, H11 : contexte, régime et heures, sur les événements du point 1.
4. H8 : Europe contre États-Unis.
5. H7 : achat seul, avec son témoin apparié.
6. H6 : mouvements anormaux pour l'heure.
7. H12 puis H13 : balayages et niveaux.
8. H15 : le méta-modèle, quand événements et variables sont prêts.
9. H14 : laissé au fichier voisin.

---

## 4) Échecs et pièges documentés

1. Un win rate élevé ne dit pas qu'on gagne. 61 à 72 % de gagnants et de grosses pertes, jusqu'à des comptes vidés (S4, S5, E7) ; 65,1 % de gagnants quand il en fallait 66,7 % (S12). Toujours comparer le win rate au seuil `(k·d + c) / ((k + 1)·d)`.
2. « Le prix revient au VWAP » ne dit pas qu'on gagne. Le VWAP vient vers le prix ; le niveau du VWAP est atteint moins souvent que le niveau miroir (S6) ; « un gagnant est une distance qui rétrécit, un perdant un pas de bande entier ou plus » (S2).
3. Le fade perd avant frais dans plusieurs tests : il a tort en moyenne, il n'est pas seulement trop cher (S3, S4, S5, S12).
4. Les extrêmes continuent. À l'échelle des minutes, les mouvements forts persistent (S18) ; avec un RSI extrême, plus de trades vont au stop (S11) ; 2 SD en 1 minute n'est pas un signe d'épuisement (S3).
5. Sans stop : comptes liquidés (S5, E7) ; pire trade de −21 006 $ sur un contrat S&P en barres 60 minutes (S13). Avec stop : il est touché dans 45 à 75 % des trades (S13, S3, S8, S4) et ne réduit pas la baisse maximale (S13). Un stop plus serré qu'un pas de bande est dans le bruit (S2). Les jours violents, la barre suivante ouvre déjà au-delà du stop (S3).
6. Les frais mangent 80 à 84 % du gain brut en médiane (S16), et 13 % de la cible d'un scalp de 2 minutes (S12). Plus on trade, plus leur part monte : 122 % au-dessus de 182 trades par an (E2). Frais et glissement suffisent à inverser un résultat : +43 675 $ avant, −99 536 $ après, dont 126 000 $ de glissement (E7).
7. Ordre limite supposé rempli dès le contact : optimiste (S12). Ordres limites dont le remplissage regarde le futur : un bug a transformé −23,99 $ en +46,90 $ par trade (S10).
8. Une chaîne de calcul peut gagner sur un marché aléatoire (S29). Passer toujours le marché aléatoire avant de croire un résultat.
9. Un témoin mal choisi flatte le signal. Il doit partir du même état d'entrée (S13). Plusieurs « signaux » d'achat n'étaient que la hausse du marché (S14, E1).
10. Plancher de bruit des balayages : 0 réglage sur 294 ne bat la stratégie de base (S14) ; 1 gagnant sur 116, entouré de perdants (S7) ; seuil t d'environ 4,8 quand on a fait 56 114 tests (S1).
11. Les filtres « améliorent » surtout en tradant moins : la perte par trade reste (S7, S11, S3, S20). Combiner des indicateurs ne fait pas mieux que chacun (S1).
12. Les résultats ne voyagent pas : du S&P aux devises, 0 sur 16 (S17) ; du Dow à l'or, 0 sur 4 (E4) ; États-Unis et Europe n'ont pas le même sens après ± 2 SD (S1) ; à court terme les coefficients changent selon l'actif et le fuseau (S18).
13. Les résultats en barres de 15 minutes ou 1 heure ne descendent pas en 1 à 5 minutes : même règle négative en 5 minutes et positive en 15 minutes et 1 heure, sans frais (S9) ; seul le 4 heures frôle zéro sur CFD (S11).
14. Deux ans de résultats bruts, sans frais, ne prouvent rien (S9) ; les cases « gagnantes » de S2 ne le sont que sur les deux dernières années.
15. Rebond bid-ask : sur le future DAX, près des trois quarts du « retour » mesuré sur les prix de transaction disparaissent sur le milieu de fourchette (E14, calcul fait ici) ; sur des actions, des retournements disparaissent quand on calcule de bid à bid (E16). Mesurer le signal sur le milieu, jamais sur le dernier tick.
16. Jours violents : rafale de stops (24 trades, 21 stops : S3). Sur un même mois très agité, une variante gagne et les deux autres perdent (S12) : instable.
17. Le régime vu après coup paraît huit fois plus fort que le régime prévu la veille (S29). Le type de jour n'est sûr qu'à la clôture : à mi-séance, la classe en cours n'est la bonne qu'environ une fois sur deux (E23).
18. « Séance calme » ne veut pas dire « fade gagnant » : l'Asie est la pire séance (S10) ; la nuit, les frais pèsent environ 2,5 fois plus en proportion du risque (S14 : 0,066R contre 0,026R ; rapport calculé ici).
19. Taux de comblement des gaps : dominé par les gaps minuscules, qu'on ne peut pas trader (S15).
20. Latence : un retard d'une barre a suffi à inverser un résultat validé (S21 : t +4,30 → −2,78). Au contact d'une bande, la moitié des cas est décidée en 24 à 53 secondes (S2).
21. Instabilité d'une année à l'autre : 2 années gagnantes sur 10 (S5) ; 1 année sur 7 avant frais pour chacune des deux règles de fade de S4 (2026 pour l'une, 2020 pour l'autre) ; parcours opposés en 2024 et 2025 les jours VVG (S22).
22. Méta-modèle : une « exactitude » de 63 % avec une précision de 0,20 veut seulement dire que le modèle refuse presque tout (S31).
23. Effets anciens devenus petits : +36,40 pb annoncés, +1,91 pb retrouvés pour le retournement nuit → jour (E21) ; sur les actions américaines, le retour à court terme a été réduit par la concurrence (S20).
24. Rebond après mouvement extrême : le spread s'élargit au même moment, de 5,72 à 14,67 pb (S24), ou 6 fois au NYSE (S23). L'occasion et le coût arrivent ensemble.

---

## 5) Variables utiles pour le modèle d'IA (features)

Toutes calculées sur le prix milieu, avec des données connues au moment de la décision.

**A. Position par rapport à la moyenne**
- `z` : écart au VWAP en écarts-types ; avec les deux formules de SD et les deux ancres (séance, 24 heures) (S2).
- Distance au VWAP en fraction d'`ADR20` (tranches 0,05 ; 0,1 ; 0,2 ; 0,35 de S6) et en multiples du spread.
- Côté (au-dessus ou au-dessous), bande touchée (1 à 4), premier contact du jour ou non, nombre de contacts déjà faits ce jour (S2, S10).
- Nombre de barres passées au-delà de la bande ; temps écoulé depuis le contact (S2 : décision en moins d'une minute).
- Pente du VWAP sur 15, 30 et 60 minutes : vers le contact, plate, à l'opposé (S2).
- Écart entre VWAP pondéré par les ticks et VWAP à poids égaux (S1).
- Position dans les bandes de Bollinger(20, 2) ; écart aux bandes d'erreur standard (S12) ; écart à une moyenne courte (H5).

**B. Coût relatif de l'occasion**
- Pas de bande (1 SD) en points et en multiples du spread.
- `gamma` = demi-spread divisé par l'écart-type de l'écart (S19) ; écart divisé par `theta*`.
- Coût en part de la cible (S12 : 13 %) ; seuil de rentabilité `(d + c) / (2d)` de l'occasion (S2).
- Spread à l'instant ; spread divisé par son niveau normal pour l'heure (S23, S24) ; variation du spread sur la dernière minute.
- Nombre de ticks par minute divisé par son niveau normal (activité).

**C. Force et forme du mouvement qui a mené à l'occasion**
- `phi_T` pour `T` = 2, 4, 8, 16, 32, 64 minutes, et son cube (S18).
- RSI(2) et RSI(14) au contact ; indicateur « RSI extrême » (S11).
- Rendement absolu sur 10, 30, 60, 120 minutes divisé par `sigma_w(h)` (S23) ; durée du mouvement.
- Taille de la dernière barre divisée par la moyenne des 20 barres précédentes (barre d'expansion : S21).
- Nombre de clôtures consécutives dans le même sens, ou du même côté du VWAP (S9, S3).

**D. Heure et séance**
- Part de la séance écoulée ; quart de séance (S2) ; minutes depuis l'ouverture ; minutes avant la clôture.
- Séance : Asie, Londres, New York (S10) ; avant ou après 10h00 (S3).
- Jour d'annonce (Fed, emploi) et minutes avant ou après l'annonce (E22, S3).

**E. Régime du jour**
- Largeur des 30 premières minutes : étroite, normale, large (S2 ; seuils à fixer) ; largeur de la première heure divisée par sa médiane 60 jours ; clôture de la première heure près d'un extrême (S30).
- Amplitude de la nuit divisée par l'habituelle (S2).
- Amplitude moyenne des 5 derniers jours, en tiers de ses 250 derniers jours (S29).
- Gap d'ouverture en pourcentage (S15) et en tiers de son historique (S22) ; indicateur « jour VVG » (S22).
- Tendance journalière : clôture comparée à sa moyenne exponentielle 20 jours, ± 0,5 % (S26) ; prix comparé à sa moyenne 200 jours (S3) ou 200 barres (E1, S1).
- Si la donnée existe : niveau du VIX ou du VXN la veille et sa variation (S29, E8, S25). Sinon : volatilité réalisée de l'indice lui-même.

**F. Niveaux**
- Distance au plus haut, au plus bas et à la clôture de la veille (E4, E8).
- Distance au milieu et aux bords de la plage de la séance d'Asie ; « balayage puis retour dans la plage » oui ou non (S26).
- Position par rapport au plus haut et au plus bas de la nuit (E6).

**G. Sens et marché**
- Achat ou vente (S13, S12) ; indice ; indice européen ou américain (S1).
- Sens des 30 dernières minutes de la veille (S25).

**H. Étiquettes conseillées**
- Cible touchée avant le stop, en 1:1 et en 2:1, en pas de bande, au bid et à l'ask.
- Temps jusqu'à la décision.
- Retour au niveau fixe du VWAP, séparé du contact avec le VWAP qui bouge (S6).
- Rendement du milieu à 1, 5, 15 et 60 minutes dans le sens du retour, avec une barre d'écart.

Avertissement : avec des prix en barres seulement, la direction à 15 minutes est presque imprévisible sur les indices américains (S20 : AUC de 0,49 à 0,50 ; S21 : 11 familles sur 14 sous les frais). Ces variables peuvent déplacer les chances de quelques points, pas davantage d'après les sources lues.

---

## 6) Pistes non trouvées ou non vérifiées

- Aucun test trouvé sur HK50, JP225 ou AUS200 en CFD. S1 le dit pour sa propre étude. Pour le Nikkei : des résumés (E17), un extrait (E21), et S18 qui le mêle à 15 autres futures ; pour le Hang Seng, seulement le résumé de E10.
- Aucune étude sur CFD à la seconde. L'étude à 15 secondes de S2 porte sur des futures et sur 149 séances.
- Aucun test de retour à la moyenne avec le spread réel d'un courtier de détail, variable heure par heure. S1 prend un coût fixe par indice ; S11 et S15 un spread fixe.
- Rebond après un mouvement extrême : seulement des actions (S23, S24). Les deux articles sur les futures d'indices (E9, E10) n'ont été lus qu'en résumé ; à lire en entier si H6 avance.
- E8 (bande « clôture ± VXN/16 ») : résumé seul, chiffres non vérifiés, date affichée douteuse. Demande le VXN, que le projet n'a pas.
- Gamma des teneurs de marché : extraits seulement (E11, E12), contredits par S29 ; donnée non disponible pour le projet.
- Les deux PDF allemands de Krüger (9 pages pour S1, 7 pages pour S29) n'ont pas été lus ; seules les pages web l'ont été.
- Lus en partie seulement : S13 (la fin, des corrections), S24 (la fin de l'article), S18, S19, S20, S25, S27, S28 (pages indiquées dans le tableau).
- E4, E5, E6 : extraits ; les règles exactes sont à relire à la source avant de coder H13.
- S3 : la page a été corrigée le 18 décembre 2026 ; le détail de la correction n'a pas été noté.
- Page « The control that lied » de C. Bailey : introuvable à l'adresse essayée ; les faits viennent de S14.
- Un PDF sur le Nikkei et l'allongement de la séance (site ACFR) n'a pas pu être téléchargé.
- Méta-modèle : une seule étude lue en entier (S31), de 2019, frais non mentionnés. Le chiffre « 17 % → 63 % » vu ailleurs a été vérifié à la source : c'est l'exactitude, pas la précision.
- Non trouvé : une mesure du rôle du nombre de ticks comme remplaçant du volume dans les signaux de retour (seul S1 s'en sert, pour le VWAP).
- Non trouvé : une règle de retour à la moyenne intrajournalière sur indice qui passe un test net de frais hors échantillon. Les « presque » sont à basse fréquence : plus haut / plus bas de la veille (E4), zone de valeur (E5), RSI(2) journalier (S16).
- Non vérifié : la conversion des spreads annoncés par Fusion en pb (elle dépend du prix de l'indice dans les données) et les spreads réels par heure.
- Les sites de praticiens cités publient leurs règles et souvent leurs contrôles, mais ne sont pas relus par des pairs. Trois ont corrigé des erreurs pendant l'année 2026 (S3, S10, S29) : leurs chiffres peuvent encore changer.
