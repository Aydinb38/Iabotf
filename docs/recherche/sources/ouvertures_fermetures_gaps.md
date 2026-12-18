# Ouvertures et fermetures de séance, cassure du range d'ouverture (ORB), gaps, dernière demi-heure

> Projet ScalpIA — recherche documentaire pour l'étape 3 (réserve d'occasions) et l'étape 4 (modèle d'IA).
> Famille étudiée : ouvertures et fermetures de séance sur indices (cash US, Europe, Asie), cassure du range d'ouverture (ORB) dans la journée, gaps d'ouverture et leur comblement, dernière demi-heure, effets de la clôture et des enchères, première bougie de la séance.
> Rédigé le 18 décembre 2026.

## À retenir en dix points

1. **La cassure du range d'ouverture (ORB) simple ne passe pas les frais.** Avant frais elle gagne un peu (+0,01 à +0,14 R par trade selon l'indice), après frais elle est à zéro ou perdante : 0 version validée sur 225 (S43), 1 sur 144 (S33), 0 sur 24 (S24), net nul sur cinq indices en CFD (S34).
2. **L'heure d'ouverture n'apporte pas d'information propre.** Un range placé à une heure tirée au hasard fait aussi bien (S43), les mêmes trades avec le sens d'un autre jour gagnent autant (S24), et le bord de la première heure casse aussi souvent qu'un prix quelconque situé à la même distance (S53). Ce qui reste est un effet « jour agité, le mouvement continue » (S43, S11).
3. **Une seule règle de cette famille a passé un protocole strict et indépendant** : la sortie de la « zone de bruit » sur le Nasdaq en séance de New York (S25, S27). Elle fait environ un trade par jour, avec 41 à 46 % de trades gagnants. Elle échoue sur le S&P 500, le Dow et les séances d'Asie et de Londres.
4. **Gaps** : le taux de comblement dépend presque seulement de la distance comparée à la volatilité (S15). Jouer le comblement perd après frais (S1, S29, S18). Un win rate élevé obtenu avec un petit objectif et un grand stop ne prouve rien.
5. **Dernière demi-heure** : l'effet « le reste de la journée annonce la dernière demi-heure » était net jusqu'en 2020 sur beaucoup d'indices (S8, S12, S38). Trois tests sur 2020–2026 ne le retrouvent plus sur les indices américains (S13, S25, S9).
6. **Début de séance** : plusieurs études trouvent un retournement de la première demi-heure contre le mouvement de la nuit (S40, S54, S44, S21), affaibli depuis les années 2010. C'est la piste « win rate élevé » la plus sérieuse de la famille, mais les tests avec frais sur futures sont perdants (S1, S29).
7. **Deux règles ont à la fois un win rate élevé, un résultat net positif et un témoin battu, sans être prouvées** : le rejet du plus haut ou du plus bas de la veille juste après l'ouverture (65 % de gagnants, S31) et le retour dans la zone de valeur de la veille (55 à 62 %, S30). Elles donnent peu de trades (0,2 à 0,3 par jour).
8. **Frais** : les spreads moyens annoncés par le broker (S45 : NAS100 0,80 ; US500 0,32 ; US30 1,74 ; GER40 1,29 point) sont proches ou en dessous des frais utilisés dans les tests sur futures (0,79 ; 0,62 ; 3,15 ; 2 points). Les verdicts « tué par les frais » sont donc à re-mesurer sur le CFD avec le spread réel de l'ouverture. Les verdicts « perdant avant frais » ou « pas mieux que le témoin » restent valables.
9. **Cette famille donne peu d'occasions** : chaque règle fait au plus un trade par jour. Son meilleur usage pour ScalpIA : (a) des variables de contexte pour l'IA (section 5), (b) quelques trades « événement » par jour, (c) des fenêtres horaires où concentrer ou éviter le scalping.
10. **Aucun chiffre de ce document ne vient d'un test du projet.** Tous viennent des sources (autres instruments, autres frais, autres périodes). Tout est à mesurer sur les ticks du CFD, avec les témoins de la section 4.

---

## 0) Méthode, vocabulaire et limites

**Comment j'ai cherché.** Outils : alphaXiv (articles scientifiques), Exa et Tavily (recherche et lecture de pages), téléchargement de deux PDF lus avec `pdftotext` (S12, S34). 26 requêtes différentes : motifs intrajournaliers à l'ouverture et à la clôture ; articles ORB de Zarattini et Aziz ; « market intraday momentum » ; ORB de Holmberg et Lundström ; demande de couverture (Baltussen) ; zone de bruit ; probabilité de comblement des gaps ; Grant-Wolf-Yu et Caporale-Plastun ; disparition de l'effet après 2020 et options 0DTE ; ORB sur le DAX et l'Europe ; dérive de nuit ; TORB sur futures d'indices ; tests de praticiens (gap, Market Profile, niveaux de la veille, Crabel) ; momentum intrajournalier mondial ; enchère de clôture ; retournement nuit/séance ; Asie (Nikkei, Hang Seng, ASX) ; spreads des CFD d'indices du broker ; heure du plus haut et du plus bas du jour ; étude préenregistrée de Fetna ; clôture européenne ; texte de Gao et al. ; déséquilibre d'ordres à la clôture ; DAX à 15 h 30 ; heures de cotation du broker.

**Ce que « lu » veut dire dans le tableau.**
- *Entier* : j'ai lu tout le texte (ou presque tout).
- *Larges extraits* : j'ai lu les parties méthode, résultats et tableaux, pas tout.
- *Extraits* : j'ai lu quelques passages du document lui-même.
- *Résumé seul* : je n'ai lu que le résumé (abstract).
- Quand un chiffre vient d'un autre site qui cite la source, je l'écris « seconde main ».

Sur 60 sources citées : 53 lues en entier ou par extraits du document ; 5 par leur résumé seul (S5, S40, S56, S59, S60) ; 1 par son résumé et de courts extraits (S21) ; 1 par un simple extrait de moteur de recherche (S51).

**Vocabulaire.**
- *Séance cash* : heures de la bourse au comptant de l'indice (par exemple 09:30–16:00 à New York). Le CFD cote aussi en dehors.
- *Gap* : écart entre la clôture cash de la veille et l'ouverture cash du jour.
- *ORB* : cassure du plus haut ou du plus bas des premières minutes.
- *R* : distance entre le prix d'entrée et le stop. Un gain de 0,1 R veut dire un dixième du risque pris.
- *Brut / net* : avant frais / après frais.
- *Témoin* : test de contrôle. Exemples : mêmes trades déplacés sur d'autres jours, sens tiré au hasard, range ancré à une heure au hasard.
- *pb* : point de base, 0,01 %.
- *t* : statistique de Student. En dessous de 2 environ, le résultat peut venir du hasard.

**Limites.** Presque toutes les sources testent des futures ou des ETF, pas un CFD. Aucune ne travaille sur les ticks bid/ask d'un broker de détail. Les frais, les heures et le glissement à l'ouverture d'un CFD sont donc à mesurer nous-mêmes.

---

## 1) Sources lues

Fiabilité : **Élevée** = revue scientifique à comité de lecture ou banque centrale ; **Moyenne** = prépublication ou praticien avec protocole sérieux (règles écrites avant le test, frais, témoins, échecs publiés) ; **Faible** = site commercial, petit échantillon, pas de frais, ou texte non vérifiable.

| N° | Auteurs, année | Titre | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| S1 | Mesfin M., 2026 | Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study (arXiv 2605.04004) | https://arxiv.org/abs/2605.04004 | Entier | Moyenne : auteur seul, non relu par des pairs, mais protocole strict et échecs publiés |
| S2 | Mesfin M., 2026 | A Validated Volatility-Volume-Gap Classifier for Regime Identification in MNQ Intraday Data (arXiv 2605.11423) | https://arxiv.org/abs/2605.11423 | Entier | Moyenne : mêmes données que S1, 40 jours classés seulement |
| S3 | Vidovich et Zerjal, 2026 | The End-of-Day Reversal After 2019: A Pre-Registered Test on S&P 500 Stocks Excluding Heavily Traded Names (arXiv 2611.09286) | https://arxiv.org/abs/2611.09286 | Extraits (résumé, introduction, début) | Moyenne : test préenregistré, mais actions et non indice |
| S4 | Zarattini et Aziz, 2023 (révisé 2025) | Can Day Trading Really Be Profitable? Evidence of Sustainable Long-term Profits from Opening Range Breakout (ORB) Day Trading Strategy vs. Benchmark in the US Stock Market (SSRN 4416622) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4416622 | Larges extraits | Moyenne-faible : auteurs praticiens, pas de glissement compté |
| S5 | Aziz et Zarattini, 2026 | Invested All Day, Trading All Morning: Combining QQQ buy-and-Hold with Intraday TQQQ Opening-range Trading (SSRN 7778440) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7778440 | Résumé seul | Moyenne-faible : résumé seulement ; a le mérite de chiffrer l'effet du glissement |
| S6 | Zarattini, Barbon et Aziz, 2024 | A Profitable Day Trading Strategy For The U.S. Equity Market (SSRN 4729284) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284 | Extraits (section 4, tableau 2) | Moyenne-faible : actions « en jeu », pas un indice |
| S7 | Zarattini, Aziz et Barbon, 2024 (révisé 2025) | Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY) (SSRN 4824172) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4824172 | Larges extraits | Moyenne : auteurs praticiens ; règle confirmée par un test indépendant (S25) sur un autre indice |
| S8 | Gao, Han, Li et Zhou, 2018 | Market Intraday Momentum (Journal of Financial Economics) ; version de travail « Intraday Momentum: The First Half-Hour Return Predicts the Last Half-Hour Return » | https://doi.org/10.1016/j.jfineco.2018.05.009 et https://smallake.kr/wp-content/uploads/2015/01/SSRN-id2440866.pdf | Larges extraits de la version de travail ; résumé de la version publiée | Élevée pour le fait statistique (1993–2013) ; frais traités de façon optimiste |
| S9 | zaid282802 (GitHub), 2026 | intraday-momentum-replication (README) | https://github.com/zaid282802/intraday-momentum-replication | Entier | Faible-moyenne : auteur anonyme, 2 ans de données, mais code public |
| S10 | Holmberg, Lönnbark et Lundström, 2013 | Assessing the profitability of intraday opening range breakout strategies (Finance Research Letters) | http://www.econ.umu.se/ueslpnr/ues845.pdf | Entier | Élevée pour la méthode ; pétrole et non indice ; sans frais |
| S11 | Lundström, 2013/2017 | Day trading returns across volatility states | https://www.diva-portal.org/smash/get/diva2:732318/FULLTEXT02.pdf | Larges extraits | Élevée-moyenne : données journalières seulement, sans frais dans les tableaux |
| S12 | Baltussen, Da, Lammers et Martens, 2021 | Hedging demand and market intraday momentum (Journal of Financial Economics 142) | https://academicweb.nd.edu/~zda/intramom.pdf | Larges extraits (résumé, données, tableaux 1, 2, 3, 5, 6, B1) | Élevée ; mais sans frais et s'arrête en 2020 |
| S13 | FirmTape, 2026 | Is intraday momentum still alive? We measured it on 1,085 SPX sessions of the 0DTE era | https://dev.to/firmtape/intraday-momentum-is-dead-in-the-0dte-era-we-measured-it-on-1085-spx-sessions-43g0 | Entier | Faible-moyenne : billet court ; il renvoie à un article complet que je n'ai pas lu |
| S14 | Quantpedia, 2026 | Do S&P500 0DTEs Options Increase Market Volatility? (résumé d'Adams et al., SSRN 5641974) | https://quantpedia.com/do-sp500-0dtes-options-increase-market-volatility | Entier (le résumé de Quantpedia, pas l'article) | Moyenne : résumé de seconde main |
| S15 | Thor Trade Copier (Phoenix Technologies), 2026 | Do Gaps Always Fill? ES and NQ Fill Rates vs a Random Walk | https://thortradecopier.com/blog/do-gaps-always-fill | Entier | Moyenne : site commercial, mais raisonnement vérifiable (base de hasard) |
| S16 | TradingStats, 2026 | Gap Fill Strategy: 2,791 Days of NQ Futures Data (2015–2025) | https://tradingstats.net/gap-fill-strategy/ | Larges extraits (la plus grande partie) | Faible-moyenne : beaucoup de chiffres, aucun gain ni frais, pas de base de hasard |
| S17 | TradingStats, 2026 | When Do Gaps Fill? ES & NQ Gap Fill Timing by 5-Minute Intervals | https://tradingstats.net/when-do-gaps-fill/ | Entier | Faible : ne compte que les gaps qui se comblent (biais de sélection) |
| S18 | Barot (MPM Markets), 2026 | Testing the "Gaps Always Fill" Myth Across Six Futures Markets | https://mpmmarkets.com/research/gaps-always-fill-myth-futures-markets | Entier | Faible-moyenne : conclusion claire, pas de chiffres précis |
| S19 | Mitchell C. (Trade That Swing), 2025–2026 | S&P 500 (SPY) Gap Fill Strategy and Statistics | https://tradethatswing.com/sp-500-spy-es-gap-fill-strategy-and-statistics | Entier | Faible : statistiques sur 6 mois qui changent à chaque mise à jour |
| S20 | Open Market Journal, 2026 | Does the S&P 500 Fill Its Gaps? It Depends Entirely on Size | https://openmarketjournal.com/research/sp500-gap-fill-probability | Entier | Faible : 418 séances, rédaction assistée par IA |
| S21 | Grant, Wolf et Yu, 2005 | Intraday price reversals in the US stock index futures market: A 15-year study (Journal of Banking & Finance) | https://www.sciencedirect.com/science/article/abs/pii/S0378426604000949 | Résumé et courts extraits | Élevée ; ancienne (1987–2002) |
| S22 | Caporale et Plastun, 2017 | Price gaps: Another market anomaly? (Investment Analysts Journal) | https://www.tandfonline.com/doi/full/10.1080/10293523.2017.1333563 | Larges extraits | Élevée ; données journalières |
| S23 | RIP Backtest, 2026 | DAX Opening Range Breakout Strategy Backtested (2011-2026) | https://ripbacktest.com/posts/dax-opening-range-breakout-strategy/ | Larges extraits | Moyenne : règles écrites et datées avant le test, frais, témoins, fichiers de règles et de résultats publiés ; auteur non indiqué |
| S24 | RIP Backtest, 2026 | Opening Range Breakout Strategy: 4 Backtests Compared | https://ripbacktest.com/posts/opening-range-breakout-strategy-backtests/ | Entier | Moyenne (comme S23) |
| S25 | RIP Backtest, 2026 | Intraday Momentum Strategy: 3 Research Papers Backtested | https://ripbacktest.com/posts/intraday-momentum-strategy-papers/ | Entier | Moyenne (comme S23) |
| S26 | RIP Backtest, 2026 | Day Trading Strategies That Work? 34 Backtested, 1 Survived | https://ripbacktest.com/posts/day-trading-strategies-backtested/ | Entier | Moyenne (comme S23) |
| S27 | RIP Backtest, 2026 | Noise Area Breakout Backtest: NQ Futures, 3 Sessions | https://ripbacktest.com/posts/noise-area-breakout-nq/ | Larges extraits (règle et résultats) | Moyenne ; période de réserve déjà utilisée, test en avant commencé le 12 octobre 2026 |
| S28 | RIP Backtest, 2026 | Initial Balance Breakout on ES Futures | https://ripbacktest.com/posts/initial-balance-breakout-es-futures/ | Larges extraits (règle et résultats) | Moyenne (comme S23) |
| S29 | RIP Backtest, 2026 | Gap Fill Strategy: Do ES Gaps Fill? 6-Year Backtest | https://ripbacktest.com/posts/es-gap-fill-strategy/ | Entier (presque) | Moyenne (comme S23) |
| S30 | RIP Backtest, 2026 | The Market Profile 80% Rule on ES Futures: Does the Value Area Fill? | https://ripbacktest.com/posts/market-profile-80-percent-rule-es/ | Entier (presque) | Moyenne (comme S23) |
| S31 | RIP Backtest, 2026 | Sneaky Pivot Strategy Backtest: Previous Day High and Low Reversal on Dow Futures | https://ripbacktest.com/posts/previous-day-high-low-strategy-ym/ | Entier | Moyenne (comme S23) |
| S32 | RIP Backtest, 2026 | Toby Crabel's Opening Range Breakout Backtest: the Stretch, NR7 and Inside Days on ES Futures | https://ripbacktest.com/posts/toby-crabel-opening-range-breakout-es-futures/ | Larges extraits | Moyenne (comme S23) |
| S33 | Viprasol Tech, 2026 | Opening Range Breakout Strategy: 541,179 Trades Tested | https://viprasol.com/blog/opening-range-breakout-strategy/ | Entier | Moyenne : données de type CFD, 16 ans, frais, pièges de données décrits ; site commercial |
| S34 | KruegerAlgorithms, 2026 | Das ORB-Paper auf fünf Indizes nachgebaut: brutto reproduziert, netto null | https://kruegeralgorithms.com/research/opening-range-breakout-paper-replication/Opening_Range_Breakout_Paper_Replication.pdf | Entier | Moyenne : données CFD minute, 11 ans, témoin au sens aléatoire ; un seul auteur |
| S35 | WICKVIPER, 2026 | The 60-minute opening range breakout on the DAX: a thin edge after costs | https://wickviper.com/en/lab/opening-range-breakout-dax-60-minutes/ | Entier | Faible-moyenne : écrit par des agents d'IA, glissement non compté |
| S36 | Tsai, Wu, Syu, Lei, Wu, Ho et Wang, 2019 | Assessing the Profitability of Timely Opening Range Breakout on Index Futures Markets (IEEE Access 7) | https://doi.org/10.1109/access.2019.2899177 | Résumé et extraits (méthode, résultats) | Moyenne-élevée : revue, mais meilleur réglage choisi dans l'échantillon, 2003–2013 |
| S37 | Boyarchenko, Larsen et Whelan, 2020 (révisé 2022) | The Overnight Drift (rapport n° 917 de la Fed de New York) | https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf | Larges extraits | Élevée |
| S38 | Li, Sakkas et Urquhart, 2021 | Intraday time series momentum: Global evidence and links to market characteristics (Journal of Financial Markets) | https://doi.org/10.1016/j.finmar.2021.100619 et https://centaur.reading.ac.uk/95566/1/Accepted-Version.pdf | Résumé et larges extraits des résultats | Élevée ; s'arrête en 2017, frais non vus dans les extraits |
| S39 | Bogousslavsky et Muravyev, 2023 | Who trades at the close? Implications for price discovery and liquidity (Journal of Financial Markets) | https://www.sciencedirect.com/science/article/abs/pii/S1386418123000502 et https://www.aeaweb.org/conference/2021/preliminary/paper/H9T4hef7 | Résumé et extraits (introduction, sections 3.1 à 3.3) | Élevée ; actions américaines, pas indice |
| S40 | Iwanaga et Sakemoto, 2026 | Does overnight return predict the first half-hour return for U.S. market indices? (North American Journal of Economics and Finance, vol. 86) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5807282 | Résumé seul | Élevée pour le sens de l'effet ; aucun chiffre lu |
| S41 | Limkriangkrai, Chai et Zheng, 2023 | Market intraday momentum: APAC evidence (Pacific-Basin Finance Journal) | https://doi.org/10.1016/j.pacfin.2023.102086 | Résumé et extraits | Élevée ; ETF parfois peu liquides |
| S42 | Jayawardena, Omura et Li, 2019 | The early bird and the late bird: which catches more worms in Australia? (International Journal of Managerial Finance) | https://doi.org/10.1108/ijmf-06-2018-0184 | Extraits | Moyenne : règle choisie dans l'échantillon, frais non vus |
| S43 | Fetna M., 2026 | Opening-Range Breakout Does Not Survive Trading Costs: A Pre-Registered 225-Cell Study on Sixteen Years of Futures Data (SSRN 7428398) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7428398 | Résumé et larges extraits | Moyenne-élevée : préenregistré, témoins, analyse de puissance ; auteur seul, non relu par des pairs |
| S44 | Auteurs non indiqués (copie anonyme), 2019 | Trading hours extension and intraday price behavior | https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/291654/Intraday_Overreaction_Extended_session_201907Blind.pdf | Extraits | Moyenne : document de travail anonyme |
| S45 | Fusion Markets (site du broker), 2026 | Pages « Indices » et « Trading conditions » ; avis « Upcoming Holidays » | https://fusionmarkets.com/Trading/Equity-Indices-CFD ; https://fusionmarkets.com/Trading/Trading-conditions ; https://fusionmarkets.com/posts/upcoming-holidays | Tableau des spreads lu ; onglet des heures non obtenu | Élevée pour le chiffre annoncé ; c'est une moyenne publicitaire, pas une mesure à l'ouverture |
| S46 | lowspreadbroker.com, 2026 | Lowest Spread Brokers for NAS100 and US30 Index Trading (2026) | https://lowspreadbroker.com/artigos/lowest-spread-broker-indices | Extraits | Faible : site d'affiliation ; seule source trouvée sur le spread selon l'heure |
| S47 | EID Trading Lab, 2026 | When Does NQ Set the High or Low of the Day? 511 Sessions Measured | https://eidtradinglab.com/research/session-high-low-timing | Entier | Moyenne : méthode détaillée, 2 ans seulement |
| S48 | Perfiltrade, 2026 | Market Profile in Futures: What It Is, Measured on 4,199 ES Sessions | https://www.perfiltrade.com/en/learn/what-is-market-profile | Extraits | Moyenne : 16 ans, intervalle de confiance donné |
| S49 | Atlantive, 2026 | Opening range and initial balance statistics | https://atlantive.ai/blog/opening-range-initial-balance-statistics | Entier | Moyenne : barres d'une seconde, 10 ans ; site commercial |
| S50 | TradingStats, 2026 | When Does the High of Day Form? 12,000+ Futures Days Analyzed | https://tradingstats.net/hod-lod-timing-research/ | Extraits | Faible-moyenne |
| S51 | Auteurs non affichés dans l'extrait (S37 attribue ce résultat à Bondarenko et Muravyev, 2022) | Market Return Around the Clock: A Puzzle | https://portal.northernfinanceassociation.org/viewp.php?n=2240010836 | Extrait de moteur de recherche seulement | Élevée a priori, mais presque pas lue |
| S52 | TraderInput, 2026 | What Time of Day Are Futures Highs & Lows Made? | https://traderinput.com/research/time-of-high-low/ | Entier | Moyenne : compare au hasard (loi de l'arcsinus), 16 marchés |
| S53 | TraderInput, 2026 | First hour of trading: statistics in 16 futures markets | https://traderinput.com/research/first-hour/ | Larges extraits (début, 18 000 caractères) | Moyenne : compare à un niveau miroir, 63 222 jours-marchés |
| S54 | Li Zeming, 2021 | Essays on Intraday Stock Return Predictability (thèse, Université de Southampton) | https://eprints.soton.ac.uk/452387/1/PhD_thesis.pdf | Extraits | Moyenne-élevée : thèse |
| S55 | Hussain S. M., 2011 | The Intraday Behaviour of Bid-Ask Spreads, Trading Volume and Return Volatility: Evidence from DAX30 (International Journal of Economics and Finance) | https://doi.org/10.5539/ijef.v3n1p23 | Résumé et extraits | Moyenne : 2004–2005 |
| S56 | Zwergel et Heiden, 2012 | Intraday futures patterns and volume–volatility relationships: the German evidence (Review of Managerial Science) | https://www.academia.edu/124414159/Intraday_futures_patterns_and_volume_volatility_relationships_the_German_evidence | Résumé seul | Élevée |
| S57 | Auteurs non relevés, document de travail n° 15-2014 (Université d'Erlangen-Nuremberg) | Components of Intraday Volatility and Their Prediction at Different Sampling Frequencies with Application to DAX and BUND Futures | https://www.iwf.rw.fau.de/files/2016/03/15-2014.pdf | Extraits | Moyenne : 125 jours seulement |
| S58 | Serikova E., 2019 | The Role of Daytime Stock Auctions in Intraday Return Seasonality (Université de Saint-Gall, document 2019/14) | https://ux-tauri.unisg.ch/RePEc/usg/sfwpfi/WPF-1914.pdf | Extraits | Moyenne : actions allemandes, sans frais |
| S59 | Cushing et Madhavan, 1999 | Stock Returns and Trading at the Close | http://www.chesler.us/resources/academia/trading_at_the_close.pdf | Résumé seul | Élevée ; ancienne (1997–1998), actions |
| S60 | Tang et Lui, année non relevée | Intraday and intraweek volatility patterns of Hang Seng index and index futures, and a test of the wait-to-trade hypothesis | https://scholars.hkbu.edu.hk/en/publications/intraday-and-intraweek-volatility-patterns-of-hang-seng-index-and-2/ | Résumé seul | Moyenne |

---

## 2) Ce qu'on y apprend (faits chiffrés, avec la source)

### 2.1 Les frais décident de presque tout

- **Spreads annoncés par le broker** (S45, minimum / moyenne, en points d'indice) : US500 0,30 / 0,32 ; NAS100 0,80 / 0,80 ; US30 1,20 / 1,74 ; GER40 0,80 / 1,29 ; UK100 0,30 / 1,20 ; FRA40 0,20 / 1,05 ; EUSTX50 0,40 / 1,43 ; AUS200 1,00 / 1,00 ; JP225 6,00 / 6,00 ; HK50 4,20 / 4,23. Le broker prévient que la liquidité baisse et que les spreads peuvent s'élargir les jours fériés (S45).
- **Le spread dépend de l'heure.** Un site d'affiliation (S46, fiabilité faible) dit avoir mesuré en mars 2026 chez ce broker : NAS100 1,5 point pendant la séance américaine, 2,8 pendant Londres, 5,5 pendant l'Asie ; US30 3,2 / 4,5 / 8,0. Sur les actions du DAX, le spread suit une courbe en « J renversé » : il est le plus large à l'ouverture (S55). À mesurer sur nos ticks.
- **Seuil de frais où l'ORB gagne zéro** (S33, données de type CFD, 2010–2026, range de 15 minutes, objectif 2 R) : S&P 500 0,27 point ; Nasdaq 100 0,73 ; DAX 0,28 ; FTSE 100 0,16. Avec le meilleur des 24 réglages : 0,44 ; 0,98 ; 1,73 ; 0,95. Rapprochement avec les spreads annoncés (ce n'est pas un test) : NAS100 à 0,80 et US500 à 0,32 sont dans la zone du zéro ; GER40 à 1,29 et UK100 à 1,20 sont au-dessus du seuil courant.
- **Coût exprimé en R.** Avec le stop à l'autre bord du range, le coût moyen passe de 0,18 R (range de 5 minutes) à 0,08 R (range de 60 minutes) (S33). Sur le Nasdaq en CFD, 2,5 points de frais font 6 % du risque pour un stop médian de 39 points depuis 2021 ; 12 % sur le S&P 500 et le FTSE (S34).
- **Frais des tests sur futures, convertis en points** (calcul simple à partir de chiffres lus : NQ vaut 20 $ le point, ES 50 $, YM 5 $, selon S43) : NQ 15,76 $ ÷ 20 = 0,79 point ; ES 30,76 $ ÷ 50 = 0,62 point ; YM 15,76 $ ÷ 5 = 3,15 points ; DAX 2 points (S23). Les spreads moyens annoncés du broker (0,80 ; 0,32 ; 1,74 ; 1,29) sont du même ordre ou plus bas, hors glissement.
- **Le glissement suffit à tout changer.** Un cent de glissement par côté fait passer le capital final d'une stratégie ORB sur TQQQ de 1 800 014 $ à 612 115 $ (S5). La dérive de nuit sur le S&P 500 a un ratio de Sharpe de 1,1 avant frais et de −0,5 après le spread (S37).
- **Puissance statistique.** Avec un écart-type par trade supérieur à 1 000 $, il faut environ 13 000 trades pour détecter un effet de 25 $ ; une règle à un trade par jour en donne environ 1 800 en sept ans (S43). Une règle seule de cette famille est donc presque impossible à prouver.

### 2.2 Cassure du range d'ouverture (ORB)

- **Article d'origine récent** (S4) : sur l'ETF QQQ, 2016–2023, sens de la première bougie de 5 minutes, stop à l'extrême de cette bougie, objectif 10 R : 1 795 trades, 24 % de gagnants, +0,13 R par trade, sans glissement. Version sur 2016–2026 (S5) : 2 701 trades, 24 % de gagnants, 0,12 R. Version sélective (S5) : 547 trades, 36 % de gagnants, 0,48 R.
- **Réplication sur cinq indices en CFD** (S34, 2015–2026) : brut +0,131 R sur le Nasdaq (t = 2,9 ; 23,2 % de gagnants), +0,119 R sur le S&P 500, +0,116 R sur le DAX, +0,048 R sur le Dow, +0,050 R sur le FTSE. Net : +0,002 R sur le Nasdaq, négatif ailleurs (−0,038 à −0,081 R). La première bougie de 5 minutes porte environ 0,1 R d'information de sens par rapport à un sens tiré au hasard (Nasdaq +0,124 R, t = 2,1 ; DAX +0,128 R, t = 2,5), soit à peu près le coût.
- **541 179 trades** (S33) : 125 cas sur 144 positifs avant frais, 1 sur 144 après. Sur les indices, range de 15 minutes, objectif 2 R : 38 à 42 % de gagnants, +0,01 à +0,03 R brut, −0,06 à −0,09 R net. Le gain par rapport à un tirage à pile ou face n'est que de +0,003 à +0,010 R.
- **Étude préenregistrée** (S43, neuf futures dont NQ, ES, RTY, YM, 2010–2026) : 0 case positive sur 225 ; la grille gagne +1,57 million de dollars avant frais et perd 6,49 millions à 25 $ l'aller-retour ; le gain brut médian est de −0,01 tick ; la fenêtre de 5 minutes est la pire ; les pertes diminuent quand le range s'allonge (−2,32 ; −1,71 ; −1,52 ; −0,74 million pour 5, 15, 30, 60 minutes) ; l'objectif « moitié du range » est le pire. Le NQ est le seul instrument dont la grille reste positive après frais (+548 000 $ sur 25 cases, meilleur t = 1,56).
- **Autres tests de praticiens.** 24 versions sur NQ, DAX, or et Dow : 24 positives avant frais, 12 après, 0 validée (S24). DAX, range de 15 minutes : 49,9 % de gagnants avec objectif 1 R, −0,052 R net (S23). DAX, range de 60 minutes en CFD : 44 % de gagnants, +2,03 pb net par trade, t ≈ 1,8 (S35). MNQ en barres de 5 minutes : aucune version valide ; achat tenu 75 minutes +2,82 points net, t = 0,88 (S1). Un éditeur d'outil de backtest annonce lui-même une perte de 28 379 $ sur ES et de 99 024 $ sur NQ, après frais, pour l'ORB de 30 minutes entre 2016 et 2026 (S49).
- **Ce que disent les témoins.** Un range de 60 minutes ancré à une heure au hasard gagne jusqu'à 113 $ par trade au 95e centile, plus que la meilleure case réelle (72,7 $) (S43). Sur le NQ, les mêmes trades avec le sens d'un autre jour gagnent +18,66 à +102,59 $ par trade (S24). Les gains viennent surtout du tiers des jours les plus volatils (exemple : 87 $ par trade dans ce tiers contre 5 $ dans le tiers du milieu) (S43).
- **Volatilité.** Sur le S&P 500 en données journalières, l'ORB perd dans les déciles de faible volatilité (1 à 3) et gagne dans les déciles 7 à 10 ; l'écart entre les déciles extrêmes est d'environ 150 pb par jour (S11). Les prévisions GARCH n'ont pas aidé, car les jours d'expansion arrivent sans prévenir (S11). Sur les CFD, 2015–2017 (période calme) est négatif partout (S34). Sur le pétrole, le résultat vient surtout de 2001–2011, la période la plus volatile (S10).
- **Durée du range** (S33, moyenne de six marchés, stop à l'autre bord, objectif 2 R) : 5 minutes : 36,3 % de gagnants, +0,03 R brut, −0,14 R net ; 15 minutes : 39,0 %, +0,03 R, −0,09 R ; 30 minutes : 41,1 %, +0,03 R, −0,07 R. L'entrée médiane se fait 15, 30 puis 45 à 55 minutes après l'ouverture.
- **Réglages.** Stop au milieu du range : pire dans 72 cas sur 72 après frais (S33) et −8 pb par jour sur le DAX (S35). Range étroit : pire dans 131 cas sur 144 (S33). Sortie à la clôture : c'est elle qui perd le moins (S33). Le meilleur réglage de la première moitié des données ne reste jamais le meilleur (S33).
- **Attendre la clôture de la bougie coûte cher.** Sur le Dow, entrer à la clôture de la bougie de 5 minutes coûte 19 points en médiane, soit 0,12 R (S24). En séance d'Asie sur MNQ, le mouvement est déjà fini quand la bougie de cassure se ferme : +32,24 points de l'ouverture de cette bougie à la suivante, −0,17 point de sa clôture à la suivante (S1).
- **Fréquences utiles** (S49, ES, 2016–2026, barres d'une seconde) : le range de 30 minutes casse plus de 99 % des jours ; les deux côtés cassent 46 % des jours (38 % sur NQ) ; après la première cassure, la séance clôture au-delà de ce côté 51 % des jours et de l'autre côté 23 %. Pour les ranges de 5, 15, 30, 60 minutes : deux côtés cassés 73, 59, 46, 28 % ; délai médian de la première cassure 6, 18, 36, 75 minutes après l'ouverture ; largeur médiane 6,75 ; 10 ; 13 ; 17,75 points.
- **Cassure très précoce (TORB)** (S36, futures DJIA, S&P 500, NASDAQ, HSI, TAIEX, 2003–2013, données minute) : plus de 8 % par an avec une valeur p inférieure à 3 % sur les cinq marchés. Meilleur temps d'observation : 4 minutes (DJIA), 1 minute (S&P 500), 1 minute (NASDAQ), 151 minutes (HSI), 37 minutes (TAIEX). Le meilleur réglage est choisi sur tout l'échantillon.
- **Première heure (initial balance)** (S28) : sur ES, trois versions entre −1 $ et +11 $ net par trade, toutes rejetées. Sur NQ : +85 $ et +105 $ par trade, témoin battu (97,2e et 95,4e centile), 4 portes sur 6. NQ et ES cassent dans le même sens 87,6 % des jours communs.
- **Étirement de Crabel** (S32, ES, 2010–2026, 4 172 trades) : +0,27 point brut, −17,15 $ net par trade, 40,8 % de gagnants. Le filtre « après un jour étroit NR7 » ne change pas le résultat plus que le hasard (t = 0,87).

### 2.3 Zone de bruit (sortie d'une bande calculée depuis l'ouverture)

- **Article d'origine** (S7, ETF SPY, données minute, mai 2007–avril 2024, frais 0,0035 $ par action plus 0,001 $ de glissement) : avec le stop à la bande opposée, +178 % au total, ratio de Sharpe 0,61, 54 % de gagnants ; avec le stop « bande ou VWAP », +380 %, Sharpe 1,24, 43 % de gagnants ; avec une taille de position réglée sur la volatilité, +1 985 %, Sharpe 1,33. Les gains viennent de 10:00–12:00 et de 14:00 à la clôture ; il y a une pause entre 12:30 et 14:00.
- **Test indépendant** (S25, S27, futures NQ, janvier 2020–septembre 2026, frais 15,76 $) : achat et vente, 1 504 trades, +153,96 $ net par trade, 41,4 % de gagnants, facteur de profit 1,28, t = 2,82 sur la période de mise au point ; achat seul, 747 trades, +203,78 $, 45,9 % de gagnants. Positif chaque année de 2020 à 2026, des deux côtés, et sans les 10 meilleurs trades. Le gain brut vaut 10,8 fois les frais sur NQ (1,8 fois sur ES).
- **Limites du même test** : échec sur ES (+24,91 $ par trade, t = 1,91, période de réserve perdante), sur l'or, le Bitcoin et le Dow ; les séances d'Asie et de Londres échouent sur tous les marchés (Londres perd avant frais) ; 22 versions essayées ; la période de réserve avait déjà servi ; les mêmes trades déplacés sur d'autres jours gagnent quand même 52,78 $ en médiane, ce qui montre qu'une partie du gain vient de la dérive générale de la séance.
- Sur 172 versions de 34 stratégies testées par ce site, seules ces deux versions passent toutes les portes ; 61 versions sont tuées par les frais et 53 perdent avant frais ; les cassures restent positives après frais dans 41 % des cas, les retours à la moyenne dans 25 % (S26).

### 2.4 Gaps d'ouverture

- **Fréquence de comblement le jour même, selon la taille.** NQ 2015–2025 (S16) : gap inférieur à 0,3 ATR : 77,8 % (1 711 jours) ; 0,3 à 0,7 ATR : 42,0 % ; 0,7 à 1,2 ATR : 25,6 % ; plus de 1,2 ATR : 8,2 %. ES 2020–2026 (S29) : 0,10 à 0,25 % du prix : 73,8 % ; 0,25 à 0,50 % : 52,3 % ; 0,5 à 1 % : 32,8 % ; 1 % et plus : 19,1 %. S&P 500, 418 séances de 2024 à 2026 (S20, fiabilité faible) : moins de 0,25 ATR : 94,4 % ; 0,25 à 0,5 ATR : 79,5 % ; 0,5 à 1 ATR : 56,6 % ; 1 à 2 ATR : 31,9 % ; plus de 2 ATR : 9,1 %. Les trois sources montrent la même pente : plus le gap est grand, moins il se comble.
- **Vitesse** (S16) : 25 % du gap est repris avant 10:30 dans 72,9 % des cas (temps médian 1 minute), 50 % dans 55,5 % (5 minutes), 100 % dans 43,3 %. Temps médian du comblement complet : 7 minutes pour les très petits gaps, 122 à 143 minutes pour les moyens et grands. Sur ES, les petits gaps comblés le sont en 22 à 26 minutes en médiane (S29).
- **C'est surtout de la géométrie** (S15). Une marche au hasard touche un niveau situé à 0,25 écart-type de séance dans 80,3 % des cas, à 0,5 dans 61,7 %, à 1 dans 31,7 %, à 2 dans 4,6 %. Comparé à cette base, le NQ comble un peu moins souvent les très petits gaps (77,8 % contre 81,3 %) et un peu plus les moyens (25,6 % contre 14,0 %, mais 31,8 % si la journée est 1,5 fois plus volatile). 78,1 % des touches d'un niveau proche par une marche au hasard arrivent dans les 30 premières minutes. Un fade au hasard (objectif 0,25 écart-type, stop 1,25) gagne 77,7 % du temps et perd quand même 0,0223 écart-type par trade avant frais.
- **Jouer le comblement perd.** ES (S29) : entrée à 09:30 contre le gap, objectif la clôture de la veille, stop à un gap : 1 391 trades, 50,0 % de gagnants, +17 $ brut, −14 $ net ; sans stop : 61,7 % de gagnants, −21 $ ; petits gaps seulement : 51,3 %, −22 $. Par taille : +22 $ (0,10–0,25 %), −65 $ (0,25–0,50 %), −43 $ (0,5–1 %), +96 $ (1 % et plus). Aucun témoin battu (68e à 77e centile). MNQ (S1) : −1,92 point à 09:30 (t = −0,44), −1,05 à 09:45, −1,43 à 10:00. Six marchés (S18) : huit variantes, aucune fiable après frais.
- **Détails qui changent le taux de comblement** (S16, sans gain ni frais publiés) : ouverture à l'intérieur du range de la veille 70,4 %, au-dessus 47,1 %, en dessous 44,1 % ; lundi 53,9 %, mercredi 63,5 % ; volatilité basse 63,2 %, haute 56,3 % ; première bougie de 15 minutes dans le sens du comblement avec un très petit gap : 93,1 % (773 cas) ; écart défavorable médian d'un fade : 44,2 points (0,34 ATR), 203 points au 90e centile ; après comblement, le prix dépasse la clôture de la veille de 39,5 points en médiane.
- **Recherche académique.** Futures S&P 500, 1987–2002 (S21) : après un gap d'au moins 0,20 %, dix minutes de continuation puis une longue série de retournements ; la significativité baisse fortement une fois le spread compté. Données journalières 2000–2015 (S22) : pas d'anomalie en général ; jusqu'à 80 % des grands gaps ne sont pas comblés dans les cinq jours ; sur le Dow Jones, les prix tendent à monter après un gap positif.
- **Instabilité.** Sur des fenêtres de six mois, les taux de comblement des petits gaps du SPY passent de 87–92 % à 62–82 % d'une mise à jour à l'autre (S19).

### 2.5 Début de séance : retournement contre le mouvement de la nuit

- Un rendement de nuit élevé prédit négativement la première demi-heure sur les indices américains ; l'effet est plus fort en période de forte volatilité, il s'est affaibli après les années 2010 et il n'apparaît pas sur les ETF d'indices internationaux (S40, résumé seul).
- Sur le marché américain, 2000–2017 : le retournement est significatif dans et hors échantillon, il est le plus fort dans la première demi-heure et dure moins d'une heure ; il se change en momentum juste avant la clôture ; rien entre les deux (S54).
- Futures TOPIX et Nikkei 225, 2002–2015 : lien négatif entre le rendement de nuit et le rendement de séance, plus fort quand la séance de nuit est plus longue (S44).
- L'heure d'ouverture américaine (09:00–10:00, heure de New York) a un rendement moyen de −1,2 pb (t = 2,6) sur 1998–2020, et les rendements restent négatifs jusqu'à midi (S37).
- Un achat sans condition à 09:30 sur MNQ perd 2,60 points (t = −0,75, 759 trades) (S1). Acheter à la fin du range de 15 minutes et vendre à la clôture perd sur les six marchés testés (S33).

### 2.6 Dernière demi-heure

- **Résultat fondateur** (S8, ETF SPY, 1993–2013) : le rendement de la première demi-heure (nuit comprise) prédit celui de la dernière ; pente 0,069, R² 1,6 %. Stratégie : +6,67 % par an, ratio de Sharpe 1,08, 54,37 % de réussite ; « toujours acheteur la dernière demi-heure » : −1,11 % par an. L'effet croît avec la volatilité (R² 0,6 % les jours calmes) et le volume (1,67 % par an les jours de faible volume, 11,87 % les jours de fort volume). Les auteurs estiment les frais à moins de 3,78 % par an, donc environ 3 % de gain net.
- **Extension à 60 futures** (S12, 1974–2020) : c'est le rendement « du reste de la journée » (clôture de la veille jusqu'à 30 minutes avant la clôture) qui prédit le mieux. Indices actions réunis : pente 4,18 (t = 7,29), R² 2,45 %. Stratégies sans frais : reste du jour +6,86 % par an, Sharpe 1,73, 55 % de réussite ; première demi-heure et reste du jour de même signe : +5,47 %, Sharpe 1,60, 61 % de réussite. Par indice (pente, t) : NQ 6,36 (7,97) ; ES 6,18 (4,97) ; Dow 5,02 (4,12) ; EuroStoxx 50 4,98 (7,61) ; FTSE 100 4,28 (7,35) ; CAC 4,07 (6,37) ; DAX 3,42 (6,28) ; Nikkei 2,70 (3,74) ; ASX 1,05 (1,73). L'effet s'inverse dans les deux jours. La dernière demi-heure de la veille a un coefficient négatif. Les auteurs ne comptent pas les frais : ils écrivent que la stratégie telle quelle n'est peut-être pas exploitable par beaucoup d'investisseurs, tout en disant obtenir un ratio de Sharpe net positif sur le futur S&P 500 avec un coût d'un tick.
- **Monde** (S38, 16 marchés développés, 2005–2017) : significatif dans 12 marchés sur 16 ; pente groupée 2,68 (t = 7,53) ; faible en Autriche, au Canada, en Irlande, en Nouvelle-Zélande ; R² hors échantillon négatif en Allemagne ; plus fort sur les marchés moins liquides et les jours de forte volatilité (8 marchés sur 16 dépassent 10 % par an ces jours-là). La première demi-heure américaine aide aussi à prévoir les autres pays.
- **Asie-Pacifique** (S41, ETF, jusqu'en avril 2021) : présent surtout en Chine et au Japon (R² 0,6 à 1,5 % au Japon), faible en Corée, absent à Hong Kong et à Singapour ; plus faible pendant la période du COVID.
- **Après 2020, l'effet a disparu sur les indices américains.** SPX 2022–2026 : pente +0,006 (t = 0,6) ; il ne reste que les jours où les teneurs de marché sont vendeurs de gamma sur les options du jour, soit 15 % des séances (S13). Futures ES et NQ 2020–2026 : les huit versions de la règle perdent avant frais (S25). SPY et QQQ 2024–2026 : 49,7 % et 51,1 % de réussite, résultat net négatif (S9). Explication proposée : les options à échéance le jour même réduisent la volatilité et renforcent les retournements à très court terme (S14).
- **Jours d'ouverture extrême** (S2, MNQ) : les 40 jours où le rendement des 30 premières minutes, le gap et le volume d'ouverture sont tous dans leur tiers supérieur montrent l'inverse : le rendement d'ouverture prédit négativement les 30 dernières minutes (t = −2,45) et 77,6 % de ces jours se retournent depuis leur sommet avant la clôture. Huit stratégies bâties dessus échouent.
- **Actions** (S3) : le retournement de fin de journée entre actions gagnantes et perdantes vaut environ 3 pb par jour, il était nul en 2020–2022 et il est revenu en 2023–2026 hors valeurs très traitées. Ce résultat porte sur des paniers d'actions, pas sur un indice.

### 2.7 Plus haut, plus bas et première heure : surtout du hasard

- Sur NQ, le plus haut ou le plus bas de la séance cash est en place après 30 minutes dans 63,6 % des séances et après 60 minutes dans 80,8 % ; les deux à la fois dans 3,5 % seulement ; un des deux se fait dans la dernière heure 39,7 % du temps (S47, 511 séances). Sur ES : 54,3 % après 30 minutes et 72,5 % après 60 minutes (S48, 4 199 séances) ; 72 % sur ES et 78 % sur NQ après une heure (S49).
- Ces chiffres sont presque ceux du hasard. Pour une marche au hasard dont l'horloge suit la volatilité du marché, 25,0 % des extrêmes tombent dans la première demi-heure sur ES ; la réalité est 26,7 %. Il reste un petit excès réel en début de séance (+1,7 point de pourcentage entre 09:30 et 10:00) et un déficit en fin de séance (−2,0 points entre 15:30 et 16:00) (S52).
- La définition change tout : si l'on compte la séance complète de 22 heures, seulement 22 à 34 % des extrêmes se forment pendant la première heure cash, et le plus haut de la nuit reste le plus haut du jour 36 à 39 % du temps (S50).
- Le bord de la première heure casse aussi souvent qu'un prix situé à la même distance de l'autre côté (écart −0,4 point de pourcentage, z = −2,3, sur 63 222 jours-marchés). Une première heure étroite casse plus souvent seulement parce que ses bords sont plus proches ; à distance égale, c'est la première heure large qui casse le plus (74,8 % contre 63,7 % entre 0,1 et 0,2 ATR) (S53).
- Sur ES, les deux bords de la première heure cassent 27,9 % des jours ; plus souvent quand la première heure est étroite (38,3 % contre 23,1 %) et le mercredi (34,6 %), moins souvent après un gap haussier d'au moins 0,25 ATR (23,3 %) ; la seconde cassure arrive tard (243 minutes après l'ouverture en médiane) (S53).

### 2.8 Clôture et enchères

- Aux États-Unis, l'enchère de clôture pèse 7,5 % du volume du jour en 2018 contre 3,1 % en 2010. Le prix d'enchère s'écarte en moyenne de 8,1 pb du prix milieu de 16:00 (plus de 63 pb dans 1 % des cas). Cet écart est repris à 85 % avant le lendemain matin (mesure à 09:45) ; pour les actions assez liquides après la clôture, un tiers à la moitié de cette reprise se fait dans la première demi-heure qui suit la clôture. En revanche, seulement 19 % du mouvement des cinq dernières minutes (15:55–16:00) est repris. Le volume d'enchère bondit les jours de rééquilibrage d'indice, d'échéance d'options et de fin de mois (S39).
- Sur la même période, le début de séance s'est dégradé pour les actions du S&P 500 : volume des 15 premières minutes −22 %, spread effectif +10 pb, profondeur −63 % (S39).
- Les cinq dernières minutes expliquent une part anormale de la variation du jour ; après un déséquilibre vendeur publié à la clôture, le rendement de nuit est positif, et l'inverse (S59, 1997–1998).
- Sur le futur S&P 500, un déséquilibre vendeur en fin de séance (15:15–16:15) annonce une hausse pendant la nuit : un écart-type de déséquilibre donne +1,15 pb entre 02:00 et 03:00 (S37).
- Un CFD ne donne accès ni à l'enchère ni aux données de déséquilibre. Ces faits servent surtout de variables de calendrier.

### 2.9 Europe

- DAX : la volatilité est la plus forte dans les dix premières minutes, baisse jusqu'à 14:30, puis fait trois sauts à 14:35, 15:35 et 16:05 (heure d'Europe centrale), liés aux statistiques américaines de 14:30 et 16:00 et à l'ouverture de New York à 15:30 (S55, S56). Sur le futur DAX, les pics réguliers sont à 08:00, 09:00, 15:30, 16:00 et 17:30 ; pendant les deux semaines de mars où l'heure d'été diffère, l'effet de l'ouverture américaine passe à 14:30 (S57).
- Actions allemandes (Xetra, août 2010–mai 2015) : la régularité des rendements est la plus forte à la clôture (17:15), à l'ouverture (9:00) et juste après l'enchère de mi-journée (vers 13:00) ; étude sans frais, sur actions et non sur l'indice (S58). Le spread des actions du DAX fait aussi une bosse après cette enchère de mi-journée (S55).
- Le momentum de dernière demi-heure existe en Europe jusqu'en 2020 (S12) et 2017 (S38). Je n'ai trouvé aucun test après 2020 pour l'Europe.
- ORB sur le DAX : proche de zéro ou négatif après frais (S23, S33, S34, S35). Le FTSE 100 a le seuil de frais le plus bas des quatre indices testés (0,16 point, S33) et un résultat net de −0,079 R (S34).

### 2.10 Asie

- Japon : momentum de fin de séance faible (S12, S41) ; retournement nuit/séance sur les futures (S44).
- Hong Kong : pas de momentum intrajournalier (S41) ; dans l'échantillon 2003–2013, la pause de midi (12:30–14:30) crée un second pic d'activité et le meilleur temps d'observation de la cassure est de 151 minutes (S36). L'indice au comptant est plus volatil que le futur pendant les 15 à 30 premières minutes (S60).
- Australie (S&P/ASX 200, 2000–2015) : les prix sont le plus souvent au plus bas dans les 30 premières minutes et au plus haut dans le dernier bloc ; acheter le premier bloc et vendre le dernier perd 1 % par an sans filtre et gagne 9,3 % par an (Sharpe 2,5) seulement les jours où la volatilité de nuit est inférieure à sa moyenne de 12 mois (S42). La pente de dernière demi-heure y est la plus faible (S12).
- Sur les futures américains, la séance d'Asie n'a donné aucun signal exploitable : gain brut de 0,20 à 0,80 point pour 2 points de frais (S1) ; zone de bruit perdante (S25).

### 2.11 La nuit : dérive à l'ouverture de l'Europe

- Sur le futur S&P 500 (1998–2020), l'heure 02:00–03:00 de New York rapporte +1,48 pb par jour (3,7 % par an, t = 7,1). Sharpe 1,1 avant frais, −0,5 après le spread ; sur 01:30–03:30, 1,3 avant et 0,3 après (S37).
- Selon un extrait d'une autre étude (S51, très peu lue), tout le rendement moyen de 2004–2018 se fait entre 23:30 et 03:30, heure de New York (7,6 % par an), le reste de la journée donnant −0,8 % par an.

### 2.12 Leçons de méthode tirées des sources

- Écrire et dater les règles avant de regarder un résultat (S3, S23 à S32, S43).
- Toujours un témoin : trades déplacés sur d'autres jours (S24 à S31), sens aléatoire (S5, S34), range ancré au hasard (S43), niveau miroir (S53), marche au hasard de même volatilité (S15, S52).
- Vérifier que le résultat reste positif sans les 10 meilleurs trades (S24, S30).
- Découper par année, par moitié d'historique et par tiers de volatilité (S33, S34, S43).
- Compter toutes les variantes essayées : 53 combinaisons dans S1, 22 dans S25, 172 dans S26.
- Un résultat peut dépendre d'une seule barre de délai : un signal « Londres » de S1 (t = 4,30) passe à t = −2,78 avec une barre de retard.

---

## 3) Hypothèses testables

### 3.0 Fiche commune

**Notations.**
- T0 = heure d'ouverture de la séance cash de l'indice ; T1 = heure de clôture. Les heures se donnent dans le fuseau de la bourse, puis se convertissent vers l'heure du serveur MT5 avec les règles d'heure d'été de chaque place.
- Prix milieu = (bid + ask) / 2. Les bougies de 1 minute sont construites sur le prix milieu. Les signaux se lisent à la clôture de la minute ; l'ordre part au tick suivant.
- O = premier prix milieu à T0. C_veille = dernier prix milieu à T1 la séance précédente.
- ATR14 = moyenne des 14 dernières amplitudes de séance cash (plus haut moins plus bas entre T0 et T1).
- Exécution : achat à l'ask, vente au bid, stop exécuté au prix suivant disponible. Frais = spread réel à l'entrée et à la sortie, plus le glissement.
- R = distance entre l'entrée et le stop. Coût en R = frais / R.

**Séances cash utilisées par les sources** (à revérifier sur le site de chaque bourse et dans MT5).

| Indice (CFD) | Séance cash dans les sources | Source |
|---|---|---|
| NAS100, US500, US30 | 09:30–16:00, heure de New York | S1, S12, S27 |
| GER40, EUSTX50, FRA40 | 09:00–17:30, heure locale | S12, S23, S35 |
| UK100 | 08:00–16:30, heure de Londres | S12, S27 |
| AUS200 | 10:00–16:00, heure de Sydney | S12, S42 |
| HK50 | 10:00–16:00 avec pause 12:30–14:30 dans l'échantillon 2003–2013 | S36 (ancien, à revérifier) |
| JP225 | 09:00–15:00 à Tokyo pour l'indice au comptant et le futur TOPIX dans S12 (le futur Nikkei de Singapour y est noté 8:00–14:00) ; S27 prend aussi 09:00–15:00 à Tokyo comme « séance d'Asie » | S12, S27 (à revérifier) |

**Juges à appliquer à chaque hypothèse** (tirés des sources) : résultat net par trade avec le spread réel ; comparaison à une marche au hasard de même volatilité (S15) ; mêmes trades déplacés sur d'autres jours (S24) ; sens aléatoire (S34) ; ancre horaire aléatoire (S43) ; résultat sans les 10 meilleurs trades ; découpage par année et par tiers de volatilité ; nombre de trades par jour et part de gagnants, pour le score du projet.

**Échelle.** Coût du test : *faible* = barres d'une minute et règle simple ; *moyen* = ticks, profil de marché ou filtre à coder ; *élevé* = données que MT5 ne fournit pas. Gain attendu : *faible*, *moyen*, *élevé*, avec la raison.

---

### H1 — Sortie de la zone de bruit en séance de New York

- **Sources** : S7 (règle d'origine), S25 et S27 (test indépendant sur NQ), S26.
- **Définition.**
  - Pour chaque minute m après T0 : sigma(m) = moyenne, sur les 14 séances précédentes, de la valeur absolue de (prix à la minute m ÷ ouverture − 1).
  - Bande haute(m) = le plus grand de (ouverture du jour, clôture de la veille) × (1 + sigma(m)). Bande basse(m) = le plus petit des deux × (1 − sigma(m)).
  - Points de contrôle toutes les 30 minutes, de T0 + 30 à T1 − 30. On décide sur la clôture de la minute du point de contrôle ; l'ordre s'exécute à l'ouverture de la minute suivante.
  - Entrée : clôture au-dessus de la bande haute → achat ; sous la bande basse → vente.
  - Sortie : un achat est fermé quand le prix clôture sous le plus haut de (bande haute, VWAP de la séance) ; une vente quand il clôture au-dessus du plus bas de (bande basse, VWAP). Sinon sortie à T1. Dans l'article d'origine, les stops ne se déclenchent eux aussi qu'aux points de contrôle. Après une sortie, le même point de contrôle peut ouvrir la position inverse.
  - Sur CFD il n'y a pas de volume réel : remplacer le VWAP par (a) la moyenne des prix pondérée par le nombre de ticks de chaque minute, ou (b) la moyenne simple des prix depuis T0. C'est un écart par rapport à la source, à mesurer.
- **Paramètres à balayer** : fenêtre de sigma (7 à 30 jours ; 14 dans la source) ; multiplicateur de sigma (0,8 à 1,5 ; 1 dans la source) ; pas des points de contrôle (5, 10, 15, 30, 60 minutes) ; heure de début et de fin ; stop (bande seule, bande ou VWAP, vérifié en continu ou aux points de contrôle) ; achat seul, vente seule ou les deux ; une ou plusieurs entrées par jour.
- **Sens** : achat et vente. **Sortie type** : stop suiveur ou clôture. **Horizon** : 30 minutes à 6 heures.
- **Heures** : 10:00–15:30 à New York ; gains concentrés entre 10:00 et 12:00 puis après 14:00 (S7).
- **Résultat annoncé** : SPY 2007–2024 : Sharpe 1,24 à 1,33, 43 % de gagnants (S7). NQ 2020–2026 : +153,96 $ net par trade (soit 7,7 points, calcul à 20 $ le point), 41,4 % de gagnants, 1 504 trades, environ 0,9 trade par jour ; achat seul 45,9 % (S25).
- **Raisons d'échec connues** : win rate bas ; moins d'un trade par jour ; échec sur ES, Dow, or, Bitcoin et sur les séances d'Asie et de Londres ; une partie du gain vient de la dérive de la séance (témoin à +52,78 $) ; 22 versions essayées ; test en avant seulement depuis octobre 2026.
- **Coût du test** : faible.
- **Gain attendu** : **moyen** sur NAS100 (seule règle de la famille validée par un test indépendant avec témoins, et dont les frais supposés, 0,79 point, sont proches du spread annoncé de 0,80 point) ; faible ailleurs. Elle ne sert pas directement l'objectif « beaucoup de trades et win rate élevé » : son intérêt principal est de donner à l'IA la position du prix par rapport aux bandes et le sens dominant de la séance.

### H2 — Sens de la première bougie de 5 minutes

- **Sources** : S4, S5 (règle), S34, S25, S43 (réplications).
- **Définition.** Bougie 1 = de T0 à T0 + 5 minutes. Si elle clôture au-dessus de son ouverture → achat ; en dessous → vente ; égalité → pas de trade. Entrée à l'ouverture de la bougie 2. Stop au plus bas de la bougie 1 pour un achat, au plus haut pour une vente. Objectif à 10 R, sinon sortie à T1.
  - Filtres de la version sélective (S5) : volume de l'ouverture supérieur à sa moyenne de 20 jours (sur CFD : nombre de ticks des 5 premières minutes comparé à sa moyenne de 20 jours) ; achat seulement au-dessus du VWAP, vente seulement en dessous ; corps de la bougie au moins égal à la moitié de son amplitude.
  - Filtre de coût (S34) : risque initial au moins égal à 2 fois le coût aller-retour.
- **Paramètres à balayer** : durée de la bougie (1, 2, 3, 5, 10, 15 minutes) ; objectif (1, 2, 3, 5, 10 R ou aucun) ; stop (extrême de la bougie ; 5 % ou 10 % de l'ATR14) ; rapport risque / coût minimal (2 à 20) ; seuil du corps (0,3 à 0,8) ; seuil de ticks relatifs (1 à 2) ; sortie au temps (30, 60, 120 minutes).
- **Sens** : celui de la bougie. **Horizon** : jusqu'à la clôture. **Heures** : entrée à T0 + 5 minutes.
- **Résultat annoncé** : 24 % de gagnants et +0,13 R sans glissement (S4) ; version sélective 36 % et 0,48 R sur 547 trades en près de 11 ans (S5). En CFD : brut +0,13 R sur le Nasdaq, net +0,002 R ; négatif sur S&P 500, Dow, DAX, FTSE (S34). Sur NQ : 24,3 % de gagnants, 79e centile du témoin, négatif sans les 10 meilleurs trades (S25).
- **Raisons d'échec connues** : win rate de 20 à 25 % ; gain du même ordre que les frais ; dépend de quelques grands jours ; années calmes négatives ; très sensible au glissement à l'ouverture.
- **Coût du test** : faible.
- **Gain attendu** : **faible** comme règle seule. **Moyen** comme variable : le sens de la première bougie porte environ 0,1 R d'information sur le Nasdaq et le DAX (S34).

### H3 — ORB classique de 15, 30 ou 60 minutes, conditionné par la volatilité

- **Sources** : S33, S23, S24, S35, S43, S10, S11, S49.
- **Définition.** Range = plus haut et plus bas entre T0 et T0 + N minutes. Signal : première clôture de bougie de 5 minutes au-delà du range (S33) ; variantes : première clôture d'une minute (S43), ordre stop un point au-delà du range (S23). Stop à l'autre bord du range. Sortie à 1 R, 2 R ou à T1. Un trade par jour. Pas d'entrée après une heure limite (midi, heure locale, dans S23).
- **Paramètres à balayer** : N (5, 15, 30, 60) ; type de déclenchement ; heure limite ; sortie ; filtre de régime (tiers de volatilité réalisée des jours précédents, ATR14 ÷ ATR50, décile d'amplitude) ; largeur du range ÷ ATR ; rapport risque / coût ; exclusion des jours où la bourse cash est fermée.
- **Sens** : celui de la cassure. **Horizon** : jusqu'à la clôture. **Heures** : première cassure, en médiane 18 à 75 minutes après l'ouverture (S49).
- **Résultat annoncé** : voir 2.2. Net négatif ou nul presque partout ; meilleurs cas : NQ (grille positive après frais mais non prouvée, S43) et DAX 60 minutes (+2,03 pb, t ≈ 1,8, S35).
- **Raisons d'échec connues** : gain logé dans le spread ; l'ancre « ouverture » n'apporte rien de plus qu'une ancre au hasard ; gain limité aux jours volatils, qui ne se prévoient pas bien (S11) ; le meilleur réglage change d'une période à l'autre. Le cas positif du DAX (S35) est la meilleure de dix stratégies testées en même temps, sans glissement compté.
- **Coût du test** : faible.
- **Gain attendu** : **faible**. À tester surtout pour confirmer l'échec sur nos données et pour fournir à l'IA les niveaux du range.

### H4 — Cassure très précoce (1 à 5 minutes)

- **Source** : S36.
- **Définition.** Période observée de T0 à T0 + p. Résistance = plus haut de la période, support = plus bas. Achat dès que le prix dépasse la résistance, vente dès qu'il passe sous le support. Sortie à T1. Les heures actives sont celles du marché au comptant.
- **Paramètres à balayer** : p de 1 à 10 minutes pour les indices américains et européens, 30 à 200 minutes pour l'Asie ; ajout d'un stop à l'autre bord ; sortie au temps (30, 60, 120 minutes).
- **Sens** : celui de la cassure. **Heures** : premières minutes de la séance cash.
- **Résultat annoncé** : plus de 8 % par an sur cinq futures, 2003–2013, meilleur p de 1 à 4 minutes aux États-Unis.
- **Raisons d'échec connues** : réglage choisi dans l'échantillon ; données anciennes ; sur 2018–2024 la fenêtre de 5 minutes est la pire (S43) ; ORB non valide sur MNQ (S1).
- **Coût du test** : faible.
- **Gain attendu** : **faible**.

### H5 — Cassure de la première heure (initial balance)

- **Sources** : S28, S26, S53, S49.
- **Définition.** Plus haut et plus bas des 60 premières minutes (09:30–10:30 à New York). À partir de 10:30 : ordre stop d'achat un tick au-dessus du haut et ordre stop de vente un tick sous le bas ; le premier touché est le trade. Un trade par jour, pas d'entrée après 13:30. Trois versions : stop un tick au-delà de l'autre bord et objectif à une fois la largeur ; stop au milieu et même objectif ; stop à l'autre bord, sans objectif, sortie à la clôture.
- **Variante « double cassure »** (extension à tester, la source mesure une fréquence et non un trade) : les jours de première heure étroite (moins de 0,3 ATR), après l'échec de la première cassure, viser l'autre bord.
- **Paramètres à balayer** : durée (30, 45, 60, 90 minutes) ; objectif (0,25 à 1,5 fois la largeur) ; heure limite ; largeur ÷ ATR20 ; taille et sens du gap ; ouverture dans ou hors du range de la veille.
- **Sens** : celui de la cassure. **Heures** : 10:30–13:30 à New York pour l'entrée.
- **Résultat annoncé** : ES : 51,3 %, 40,7 % et 47,5 % de gagnants, entre −1 $ et +11 $ net par trade. NQ : +85 $ et +105 $ par trade, témoin battu, 4 portes sur 6 (S28). Le bord casse aussi souvent qu'un niveau miroir (S53).
- **Raisons d'échec connues** : pas d'information propre au niveau ; frais ; résultat non confirmé sur ES.
- **Coût du test** : faible.
- **Gain attendu** : **faible à moyen** sur NAS100.

### H6 — Jouer le comblement des petits gaps

- **Sources** : S29, S16, S15, S17, S1, S18.
- **Définition.** Gap = O − C_veille. Taille = gap en pourcentage de C_veille, ou gap ÷ ATR14. Si la taille est dans la tranche choisie : à T0, vendre un gap haussier, acheter un gap baissier. Objectif = C_veille. Stop à un gap de l'entrée (version de S29) ou autre multiple. Sortie forcée à T1 ou après un délai.
- **Paramètres à balayer** : tranche (0,10–0,25 % ; 0,25–0,50 % ; moins de 0,3 ATR ; 0,3–0,7 ATR) ; délai d'entrée (0, 5, 15, 30 minutes) ; stop (0,5 à 3 gaps) ; délai maximal (30, 60 minutes, midi) ; filtres : ouverture à l'intérieur du range de la veille, première bougie de 15 minutes dans le sens du comblement, mouvement de nuit opposé au gap, ATR14 ÷ ATR50 sous 0,8, jour de la semaine.
- **Sens** : contre le gap. **Horizon** : quelques minutes à la séance. **Heures** : T0 à T0 + 60 minutes surtout.
- **Résultat annoncé** : 74 à 78 % de comblement pour les petits gaps, mais 50 % de gagnants et −14 $ net par trade une fois un stop symétrique posé (S29) ; brut +17 $, soit 0,34 point d'ES. Avec un spread de 0,32 point au lieu de 0,62 point de frais, le net serait autour de zéro (calcul simple, à mesurer).
- **Raisons d'échec connues** : le taux de comblement est celui d'une marche au hasard (S15) ; les gaps non comblés coûtent autant que les comblements rapportent ; statistiques instables (S19).
- **Coût du test** : faible.
- **Gain attendu** : **faible**. À tester honnêtement contre la base de hasard, car c'est le piège classique du « win rate élevé qui perd ».

### H7 — Comblement partiel et rapide du gap

- **Sources** : S16 (fréquences), S29 (cite cette piste comme non testée), S15 (base de hasard).
- **Définition.** Comme H6, mais objectif = 25 % ou 50 % du gap ; stop = 0,25 à 1 gap ; délai maximal 5, 15, 30 ou 60 minutes.
- **Paramètres à balayer** : part du gap visée ; stop ; délai ; tranche de taille ; mêmes filtres que H6.
- **Sens** : contre le gap. **Horizon** : 1 à 30 minutes. **Heures** : T0 à T0 + 30 minutes.
- **Résultat annoncé** : sur NQ, 25 % du gap repris avant 10:30 dans 72,9 % des cas (médiane 1 minute) et 50 % dans 55,5 % (médiane 5 minutes) ; aucun gain ni frais publiés (S16).
- **Raisons d'échec connues** : la rapidité est attendue par hasard (78,1 % des touches d'un niveau proche dans les 30 premières minutes, S15) ; un fade au hasard à petit objectif et grand stop gagne 77,7 % du temps et perd de l'argent (S15) ; le spread de l'ouverture pèse lourd sur un petit objectif.
- **Coût du test** : moyen (il faut les ticks et le spread réel des premières minutes).
- **Gain attendu** : **faible à moyen**. Win rate apparent élevé, mais aucune preuve de gain. C'est un bon candidat pour le tri par l'IA : elle doit trouver les cas où la probabilité dépasse nettement la base de hasard.

### H8 — Grand gap : continuation ou non-comblement

- **Sources** : S21, S1, S16, S29, S18, S22.
- **Définition.** Gap d'au moins 0,7 ATR14 (ou 1,2 ATR ; ou 0,5 % ; ou 1 %).
  - Variante A (S21) : suivre le sens du gap de T0 à T0 + 10 minutes, puis sortir ou inverser.
  - Variante B (S1) : gap baissier et vitesse très négative des 30 premières minutes (filtre de Kalman sur barres d'une minute, z supérieur à 2,5) → vente.
  - Variante C : à T0 + 30, si moins de 25 % du gap est comblé, entrer dans le sens du gap ; stop à l'extrême opposé des 30 premières minutes ; sortie à T1.
- **Paramètres à balayer** : seuil de taille ; délai (10, 30 minutes) ; seuil de vitesse ; stop ; sortie.
- **Sens** : celui du gap (variantes A début, B, C). **Horizon** : 10 minutes à la séance.
- **Résultat annoncé** : variante B : +14,52 points net, t = 1,46, mais 35 trades hors échantillon et une année négative, donc rejetée (S1). Les grands gaps se comblent rarement le jour même (8,2 % au-delà de 1,2 ATR, S16 ; 19,1 % au-delà de 1 %, S29). Pourtant, jouer contre les gaps d'au moins 1 % gagnait +96 $ par trade sur ES (152 trades), et jouer contre ceux de 0,25 à 1 % perdait 43 à 65 $ (S29) : la continuation serait donc plutôt à chercher dans la tranche 0,25–1 %.
- **Raisons d'échec connues** : huit variantes sans résultat fiable sur six marchés (S18) ; peu de cas ; significativité qui disparaît avec les frais (S21).
- **Coût du test** : faible (moyen pour la variante B).
- **Gain attendu** : **faible à moyen**, avec peu de trades.

### H9 — Retournement de la première demi-heure contre le mouvement de la nuit

- **Sources** : S40, S54, S44, S21, S37.
- **Définition.** Rendement de nuit = O ÷ C_veille − 1. Score z = rendement de nuit ÷ son écart-type sur 60 jours. Si z dépasse un seuil → vente à T0 + d ; si z est sous le seuil opposé → achat. Sortie à T0 + 30 minutes (horizon des sources), ou objectif égal à une part du mouvement de nuit, avec un stop en part du mouvement de nuit ou en ATR.
- **Paramètres à balayer** : seuil de z (0,5 à 2) ; délai d (0, 1, 5, 10 minutes ; S21 observe dix minutes de continuation avant les retournements) ; horizon (15, 30, 60 minutes) ; objectif (10 à 50 % du mouvement de nuit) ; régime de volatilité.
- **Sens** : contre le mouvement de la nuit. **Horizon** : 15 à 60 minutes. **Heures** : première demi-heure de la séance cash.
- **Résultat annoncé** : effet significatif aux États-Unis sur 2000–2017, concentré dans la première demi-heure (S54) ; plus fort en forte volatilité, affaibli après les années 2010, absent des ETF internationaux (S40) ; présent sur les futures japonais 2002–2015 (S44). Aucun gain net chiffré dans ce que j'ai lu.
- **Raisons d'échec connues** : faux retournement créé par des cotations d'ouverture aberrantes (ne compter que les prix réellement négociables) ; fade à l'ouverture perdant avec frais sur MNQ (S1) et ES (S29) ; effet en baisse.
- **Coût du test** : moyen (ticks de l'ouverture).
- **Gain attendu** : **faible à moyen**. C'est la piste la plus cohérente avec un win rate élevé en début de séance, mais elle recoupe H6 et H7 dont les tests sont perdants.

### H10 — Momentum de la dernière demi-heure

- **Sources** : S8, S12, S38, S41 (effet) ; S13, S25, S9 (disparition).
- **Définition.** Première demi-heure = prix à T0 + 30 ÷ C_veille − 1. Reste du jour = prix à T1 − 30 ÷ C_veille − 1. Avant-dernière demi-heure = prix à T1 − 30 ÷ prix à T1 − 60 − 1. À T1 − 30 : achat si le signal est positif, vente s'il est négatif ; sortie à T1.
  - Signaux : (a) signe de la première demi-heure ; (b) signe du reste du jour ; (c) trade seulement si (a) et (b) ont le même signe ; (d) première et avant-dernière demi-heures de même signe.
- **Paramètres à balayer** : choix du signal ; seuil sur la taille du signal (tiers supérieur) ; volatilité de la première demi-heure (tiers supérieur) ; nombre de ticks (remplace le volume) ; sortie quelques minutes avant T1 pour éviter l'élargissement du spread.
- **Sens** : celui du signal. **Horizon** : 30 minutes. **Heures** : dernière demi-heure cash.
- **Résultat annoncé** : jusqu'en 2020, 54 à 61 % de réussite et 4 à 7 % par an sans frais (S8, S12). Après 2020 : pente nulle sur le SPX, perte avant frais sur ES et NQ, 50 % de réussite sur SPY et QQQ (S13, S25, S9).
- **Raisons d'échec connues** : effet disparu sur les indices américains ; un trade par jour ; quelques pb de gain pour un spread à payer ; les données qui expliquent l'effet restant (position des teneurs de marché sur les options) ne sont pas dans MT5.
- **Coût du test** : faible.
- **Gain attendu** : **faible** sur les indices américains. **Inconnu** en Europe, où je n'ai trouvé aucun test après 2020 : un test rapide sur GER40, EUSTX50, UK100 et FRA40 est justifié par les pentes de S12.

### H11 — Fin de séance les jours d'ouverture extrême

- **Source** : S2.
- **Définition.** Jour « extrême » = trois mesures chacune dans le tiers supérieur de leur historique (fenêtre croissante) : valeur absolue du rendement des 30 premières minutes ; valeur absolue du gap ; score z sur 20 jours du volume de la première barre (sur CFD : nombre de ticks). Ces jours-là, à T1 − 30, prendre le sens opposé au rendement des 30 premières minutes, sortie à T1. Autre usage : interdire les trades de continuation en fin de séance ces jours-là.
- **Paramètres à balayer** : seuils (tiers, quart) ; fenêtre ; durée de la première période (15, 30, 60 minutes).
- **Sens** : contre le mouvement d'ouverture. **Heures** : dernière demi-heure.
- **Résultat annoncé** : 40 jours sur 947 ; pente négative (t = −2,45, R² 0,046) ; 77,6 % de retournements depuis le sommet ; mais huit stratégies échouent (meilleure : t = 1,46, 52 % de gagnants) et le sens change selon l'année.
- **Raisons d'échec connues** : très peu de jours ; instable.
- **Coût du test** : faible.
- **Gain attendu** : **faible** comme trade ; **moyen** comme variable de volatilité et comme filtre.

### H12 — Rejet du plus haut ou du plus bas de la veille après l'ouverture

- **Source** : S31 (aussi classé dans S26).
- **Définition** (barres de 15 minutes de la séance cash).
  - Niveaux : plus haut et plus bas de la séance cash de la veille.
  - Mise en place : la première barre (T0 à T0 + 15) atteint le plus bas de la veille (version stricte), ou s'en approche à moins de 10 % de l'amplitude journalière moyenne sur 20 jours (version proche) → achat en préparation. Même chose au plus haut pour une vente. Si la première barre atteint les deux niveaux : pas de trade.
  - Confirmation : la première barre verte (pour un achat) parmi les barres 2 et 3. Entrée un tick au-dessus de son plus haut, au plus tard à la fin de la barre 4 (T0 + 60). Stop un tick sous le plus bas depuis l'ouverture. Un nouveau plus bas avant l'entrée annule tout.
  - Objectifs : (1) le plus haut de la première barre ; (2) le plus haut de la veille. Sinon sortie à la clôture. Un trade par jour ; ventes en miroir.
- **Paramètres à balayer** : tolérance (0, 5, 10, 20 % de l'amplitude moyenne) ; durée des barres (5, 10, 15 minutes) ; nombre de barres de confirmation ; objectif ; niveaux supplémentaires (plus haut et plus bas de la nuit, hors source).
- **Sens** : achat au plus bas de la veille, vente au plus haut. **Horizon** : 15 minutes en médiane avec l'objectif 1, 210 minutes avec l'objectif 2. **Heures** : T0 + 15 à T0 + 60.
- **Résultat annoncé** (futur Dow, 2020–2026, frais 15,76 $) : version stricte, objectif 1 : 281 trades, 65,5 % de gagnants, +52 $ net par trade, facteur de profit 1,33, objectif médian 51 points pour un risque médian de 107 points. Objectif 2 : 536 trades, 44,0 %, +89 $. Mieux que 99,4 à 99,8 % des jours tirés au hasard ; positif sans les 10 meilleurs trades ; gagnant à l'achat et à la vente.
- **Raisons d'échec connues** : non prouvé (t de 1,58 au mieux sur 2020–2023, pour 2,5 exigé par la source) ; années perdantes ; échec de la même règle sur l'or ; 0,16 à 0,38 trade par jour ; petit objectif contre grand stop.
- **Coût du test** : faible.
- **Gain attendu** : **moyen**. C'est la seule règle de la famille qui réunit environ 65 % de gagnants, un résultat net positif et un témoin battu. À tester en priorité sur tous les indices.

### H13 — Retour dans la zone de valeur de la veille (« règle des 80 % »)

- **Source** : S30.
- **Définition.**
  - Zone de valeur de la séance cash précédente : partir du prix le plus fréquenté et ajouter des lignes d'un tick, deux à la fois, du côté le plus chargé, jusqu'à contenir 70 % de la séance. Profil « TPO » : la séance est coupée en périodes de 30 minutes et chaque période compte une fois à chaque prix touché. (Le profil par volume n'est pas faisable sur CFD ; la source trouve d'ailleurs le profil TPO meilleur.)
  - Mise en place : ouverture au-dessus du haut de la zone (→ vente, objectif le bas de la zone) ou sous le bas (→ achat, objectif le haut).
  - Acceptation : deux périodes de 30 minutes de suite clôturent dans la zone → entrée à l'ouverture de la minute suivante. Variante : deux périodes de suite traitent dans la zone → entrée dès que la seconde atteint la zone.
  - Stop : un tick au-delà du plus haut (vente) ou du plus bas (achat) de la séance avant l'entrée. Sortie : bord opposé de la zone, stop, ou clôture. Seule la première acceptation du jour compte. Pas de trade si le bord opposé a déjà été touché.
- **Paramètres à balayer** : part de la séance dans la zone (60 à 80 %) ; durée des périodes (15, 30 minutes) ; type d'acceptation ; objectif (bord opposé ou prix le plus fréquenté) ; ventes seules.
- **Sens** : vers l'intérieur de la zone. **Horizon** : une à plusieurs heures. **Heures** : par construction, pas d'entrée avant 30 à 60 minutes après l'ouverture (il faut deux périodes de 30 minutes) ; l'heure réelle des entrées n'est pas donnée dans ce que j'ai lu.
- **Résultat annoncé** (ES, 2020–2026, frais 30,76 $) : la zone est traversée le jour même 51,4 à 61,5 % du temps, pas 80 %. Version « deux clôtures » : 270 trades, 61,9 % de gagnants, +100,86 $ net par trade. Version « deux périodes » : 519 trades, 54,9 %, +69,60 $. Témoin battu (99,4e et 99,8e centile). Fin des trades de la version « deux clôtures » : objectif 49,6 %, stop 15,9 %, clôture 34,4 % ; brut +0,104 R pour 0,028 R de frais.
- **Raisons d'échec connues** : t de 0,19 et 1,43 sur la période de mise au point ; les achats perdent dans toutes les versions ; 90 % et 93 % du net viennent des 10 meilleurs trades ; stop plus large que l'objectif.
- **Coût du test** : moyen (profil à construire).
- **Gain attendu** : **faible à moyen**.

### H14 — Étirement de Crabel après un jour étroit

- **Source** : S32.
- **Définition.** Étirement = moyenne, sur les 10 séances précédentes, du plus petit de (plus haut − ouverture) et (ouverture − plus bas). Ordre stop d'achat à ouverture + étirement, ordre stop de vente à ouverture − étirement, valables toute la séance. Le premier touché est le trade, l'autre niveau est le stop. Pas d'objectif, sortie à la clôture. Filtres sur la veille : amplitude plus petite que les 6 précédentes (NR7) ; jour intérieur ; jour intérieur et amplitude plus petite que les 3 précédentes.
- **Paramètres à balayer** : longueur (5 à 20 jours) ; multiple de l'étirement (0,5 à 2) ; entrée limitée au matin ; sortie au temps.
- **Sens** : celui du premier ordre touché. **Heures** : entrée médiane 15 minutes après l'ouverture.
- **Résultat annoncé** : −17,15 $ net par trade sur ES (4 172 trades), 40,8 % de gagnants ; après NR7 : +15,00 $ (640 trades, 44,7 %), écart non significatif.
- **Raisons d'échec connues** : l'étirement est touché 99 jours sur 100, il ne filtre rien ; coût de 0,068 R ; aucun témoin battu.
- **Coût du test** : faible.
- **Gain attendu** : **faible**. Priorité basse ; l'étirement reste une bonne mesure de la distance habituelle parcourue depuis l'ouverture.

### H15 — Dérive de nuit à l'ouverture de l'Europe, sur les indices américains

- **Sources** : S37, S51.
- **Définition.** Achat de l'indice américain de 02:00 à 03:00, heure de New York (variante : 01:30–03:30). Condition : séance américaine précédente finie sur des ventes. La source utilise le déséquilibre d'ordres signé entre 15:15 et 16:15 ; sur CFD, le remplacer par le rendement de la dernière heure de la séance ou par un déséquilibre de ticks. Tester aussi la fenêtre ancrée sur l'heure de Francfort, car l'effet suit l'ouverture européenne.
- **Paramètres à balayer** : fenêtre ; seuil sur la clôture de la veille ; ancre horaire (New York ou Francfort).
- **Sens** : achat. **Horizon** : 1 à 2 heures. **Heures** : nuit américaine.
- **Résultat annoncé** : +1,48 pb par jour avant frais ; Sharpe 1,1 avant frais, −0,5 après le spread (S37).
- **Raisons d'échec connues** : effet très inférieur au spread, d'autant que le spread serait plus large la nuit (S46).
- **Coût du test** : faible.
- **Gain attendu** : **faible** comme trade. Utile comme variable de biais horaire.

### H16 — Europe : effet de l'ouverture de New York et des statistiques américaines

- **Sources** : S55, S56, S57 (volatilité) ; S43, S25 (témoins).
- **Définition.** Refaire H1, H3 et H9 sur GER40, EUSTX50, UK100 et FRA40 avec une seconde ancre à 09:30, heure de New York (15:30 à Francfort la plupart de l'année ; 14:30 pendant les semaines où l'heure d'été diffère). Exemple : range de 15:30 à 15:45, cassure suivie jusqu'à 17:30. Ajouter les minutes 14:30 et 16:00 (statistiques américaines) comme fenêtres à part.
- **Paramètres à balayer** : durée du range (5, 15, 30 minutes) ; sortie (30, 60 minutes, clôture) ; jours avec ou sans statistique.
- **Sens** : celui de la cassure. **Heures** : 15:30–17:30 à Francfort.
- **Résultat annoncé** : aucun gain publié ; seulement des sauts de volatilité à 14:35, 15:35 et 16:05.
- **Raisons d'échec connues** : une ancre au hasard fait aussi bien qu'une ancre d'ouverture (S43) ; la séance de Londres perd avant frais pour la zone de bruit sur NQ (S25).
- **Coût du test** : faible.
- **Gain attendu** : **faible**. Surtout utile comme variables d'heure.

### H17 — Asie : JP225, HK50, AUS200

- **Sources** : S12, S41, S42, S44, S36, S60.
- **Définition.**
  - JP225 : H10 (dernière demi-heure) et H9 (retournement contre la nuit).
  - HK50 : H4 avec une période d'observation longue, qui finit après la pause de midi ; pas de H10.
  - AUS200 : achat dans les 30 premières minutes et vente dans les 30 dernières, seulement si la volatilité de la nuit est inférieure à sa moyenne de 12 mois.
- **Paramètres à balayer** : durées ; seuil de volatilité de nuit ; heures de séance à revérifier.
- **Résultat annoncé** : AUS200 : −1 % par an sans filtre, +9,3 % par an avec le filtre (2000–2015, dans l'échantillon) (S42). Japon : pente 2,70 (S12). Hong Kong : 151 minutes (S36).
- **Raisons d'échec connues** : spreads élevés (JP225 6,00 points ; HK50 4,23 ; S45) ; résultats anciens et choisis dans l'échantillon ; momentum absent à Hong Kong.
- **Coût du test** : faible.
- **Gain attendu** : **faible**.

### H18 — Fin de séance et enchère : variables de calendrier

- **Sources** : S39, S59, S37, S12, S52.
- **Définition.** Pas de règle d'entrée. Mesurer sur le CFD : (a) le rendement des 10 et 5 dernières minutes et sa reprise dans les 30 minutes après T1 ; (b) l'effet des jours de fin de mois, d'échéance d'options et de rééquilibrage d'indice sur la volatilité et le spread de la dernière demi-heure ; (c) le lien entre la dernière heure de la veille et la nuit suivante.
- **Résultat annoncé** : pour les actions, l'écart de l'enchère est repris à 85 % mais le mouvement des cinq dernières minutes seulement à 19 % (S39) ; les extrêmes de séance sont moins fréquents que le hasard entre 15:30 et 16:00 (S52).
- **Raisons d'échec connues** : enchère et déséquilibres non accessibles par un CFD ; spread plus large après la clôture cash.
- **Coût du test** : faible.
- **Gain attendu** : **faible** comme trade ; utile pour l'IA et pour décider de l'heure d'arrêt du bot.

### 3.1 Ordre de test proposé

| Rang | Hypothèse | Pourquoi ce rang | Trades par jour (ordre de grandeur des sources) | Part de gagnants annoncée |
|---|---|---|---|---|
| 1 | H12 Rejet du plus haut / plus bas de la veille | Win rate élevé, net positif, témoin battu ; test peu coûteux | 0,2 à 0,4 | 65 % (objectif court) |
| 2 | H1 Zone de bruit | Seule règle validée par un test indépendant | 0,9 | 41 à 46 % |
| 3 | H9 + H7 Retournement d'ouverture et comblement partiel | Piste « win rate élevé », à juger contre le hasard | jusqu'à 1 | non publiée (72,9 % de reprise de 25 % du gap) |
| 4 | H13 Zone de valeur de la veille | Net positif, témoin battu, mais fragile | 0,2 à 0,3 | 55 à 62 % |
| 5 | H5 Première heure | Positif sur NQ seulement | 0,9 | 41 à 51 % |
| 6 | H10 Dernière demi-heure en Europe | Effet fort avant 2020, non retesté depuis en Europe | 1 | 54 à 61 % avant 2020 |
| 7 | H2, H3, H4, H6, H8 | Échecs documentés ; à refaire vite pour confirmer et pour fournir des variables | 1 chacun | 24 à 51 % |
| 8 | H11, H14, H15, H16, H17, H18 | Surtout des variables pour l'IA | — | — |

Au total, même en cumulant toutes ces règles, la famille donne quelques trades par jour au plus. Elle ne peut pas porter seule l'objectif « le plus de trades possible ».

---

## 4) Échecs et pièges documentés

**Échecs.**

1. **ORB tué par les frais.** 125 cas sur 144 positifs avant frais, 1 après (S33). 24 versions positives avant frais, 0 validée (S24). 0 case sur 225, +1,57 million avant frais contre −6,49 millions après (S43). Net nul sur cinq indices en CFD (S34). Aucune version valide sur MNQ (S1).
2. **L'ouverture n'est pas une information.** Range ancré au hasard aussi bon (S43) ; sens d'un autre jour aussi bon (S24) ; niveau miroir cassé aussi souvent (S53) ; heure du plus haut et du plus bas presque égale au hasard (S52).
3. **Les gaps ne se comblent pas « toujours »**, et jouer leur comblement perd après frais (S1, S29, S18). Les taux de comblement suivent une marche au hasard (S15).
4. **Momentum de dernière demi-heure disparu** sur les indices américains après 2020 (S13, S25, S9).
5. **Règle des 80 %** : la zone est traversée 51 à 62 % du temps, pas 80 % (S30).
6. **Étirement de Crabel et jours étroits** : pas mieux que le hasard (S32). Range étroit : pire dans 131 cas sur 144 (S33).
7. **Séances d'Asie et de Londres sur indices américains** : aucun signal exploitable (S1, S25) ; ancre à 18:00 perdante aussi (S43).
8. **Achat sans condition à l'ouverture** : perdant (S1, S33). L'heure d'ouverture américaine a un rendement moyen négatif (S37).
9. **Stratégies bâties sur les jours d'ouverture extrême** : huit échecs (S2).
10. **Dérive de nuit** : réelle mais plus petite que le spread (S37).

**Pièges de raisonnement.**

11. **Win rate élevé avec petit objectif et grand stop.** Un objectif de 4 points pour un stop de 20 points demande 83,33 % de gagnants pour être à zéro, 84,38 % avec un tick de frais (S15). Sans stop, le fade des gaps gagne 61,7 % du temps et perd de l'argent (S29).
12. **Confondre « ça arrive souvent » et « ça rapporte ».** 74 % de petits gaps comblés, et la règle perd (S29).
13. **Statistiques conditionnelles.** « 51 à 61 % des gaps sont comblés en 30 minutes » ne compte que les gaps qui se comblent (S17).
14. **Dépendance à quelques trades.** Plusieurs résultats deviennent négatifs sans les 10 meilleurs trades (S24, S25, S23, S30).
15. **Réglage instable.** Le meilleur réglage d'une moitié des données n'est jamais le meilleur de l'autre ; le Nasdaq passe de 0 réglage gagnant sur 24 à 12 sur 24 entre les deux moitiés (S33).
16. **Régime.** L'ORB perd en période calme et gagne en période agitée (S11, S34, S10) ; la volatilité du jour ne se prévoit pas bien (S11).
17. **Trop de variantes.** 53 combinaisons (S1), 22 versions (S25), 172 versions dont 2 validées (S26). Il faut compter tous les essais.
18. **Pas assez de trades pour conclure.** Une règle à un trade par jour ne peut presque jamais être prouvée (S43).
19. **Articles sans frais ou avec frais optimistes.** S12 sans frais ; S4 sans glissement ; S8 suppose aucun spread à la clôture.
20. **Fragilité d'exécution.** Une barre de retard inverse un résultat (S1). Attendre la clôture de la bougie coûte 0,12 R sur le Dow (S24).

**Pièges de données et de CFD.**

21. **Horloge des fichiers.** Les données HistData de type CFD sont à l'heure de New York jusqu'en 2018 puis décalées (S23, S33) ; le fichier du DAX contient l'Euro Stoxx 50 du 15 juin 2020 au 1er décembre 2023 ; des mois manquent en 2023 (S23, S33).
22. **Minutes manquantes.** 1 683 points du « gain » d'une version DAX venaient de 76 trades sur des jours à minutes manquantes (S23). N'accepter que les séances complètes (S47).
23. **Jours où la bourse cash est fermée mais où le CFD cote.** Les ranges minuscules donnent des pertes de −41,5 R et −82,6 R (S35).
24. **Heure d'été.** L'ouverture américaine tombe à 14:30 au lieu de 15:30 à Francfort pendant deux semaines en mars (S57). Calculer chaque ouverture dans le fuseau de sa bourse.
25. **Définition de la séance.** « Le plus haut ou le plus bas se fait dans la première heure » vaut 81 % sur la séance cash et 28 % sur la séance de 22 heures (S47, S50).
26. **Cotations d'ouverture.** Les premières cotations peuvent être aberrantes et créer un faux retournement ; le spread est le plus large à l'ouverture (S55).
27. **Volume.** Plusieurs règles utilisent le volume réel (S5, S6, S2, S30). Un CFD n'a que le nombre de ticks, ce qui n'est pas validé.
28. **Statistiques sur fenêtre courte.** Les taux publiés sur six mois changent fortement d'une mise à jour à l'autre (S19).

---

## 5) Variables utiles pour le modèle d'IA

Toutes sont connues au moment de la décision.

**Heure et calendrier**
- Minutes depuis l'ouverture cash de l'indice ; minutes avant sa clôture.
- Drapeaux : 5, 15, 30 et 60 premières minutes ; pause de milieu de séance (12:30–14:00 à New York, S7) ; dernière demi-heure.
- Minutes depuis l'ouverture des autres places (Europe pour les indices américains ; New York et statistiques de 14:30 et 16:00 pour les indices européens).
- Jour de la semaine ; fin de mois ; échéance d'options ; rééquilibrage d'indice (S39).
- Drapeau « heure d'été décalée » entre les États-Unis et l'Europe (S57) ; drapeau « bourse cash fermée » (S35).

**Ouverture**
- Gap en points, en pourcentage, en ATR14 et en écart-type de séance ; sens du gap.
- Ouverture à l'intérieur, au-dessus ou en dessous du range de la veille (S16, S53) et de la zone de valeur de la veille (S30).
- Rendement et amplitude de la nuit, rapportés à l'ATR ; score z du rendement de nuit (S40, S54).
- Sens de la nuit opposé ou non au gap (S16).

**Premières bougies**
- Sens de la première bougie de 1, 5 et 15 minutes ; rapport corps / amplitude (S5).
- Largeur du range de 5, 15, 30, 60 minutes rapportée à l'ATR (étroit sous 0,3 ; large au-dessus de 0,5 ; S53).
- Rendement des 30 premières minutes, nuit comprise (S8, S12) ; volatilité réalisée des 30 premières minutes.
- Nombre de ticks des 5 premières minutes comparé à sa moyenne de 20 jours (remplace le volume relatif de S5 et S6).
- Jour « extrême » : rendement d'ouverture, gap et activité tous dans leur tiers supérieur (S2).

**Position par rapport aux niveaux**
- Distance aux bords des ranges d'ouverture et de la première heure, en ATR.
- Distance au plus haut, au plus bas et à la clôture de la veille (S31) ; aux bords et au prix le plus fréquenté de la zone de valeur de la veille (S30).
- Distance aux bandes de la zone de bruit (S7) et à la moyenne de prix de la séance (remplace le VWAP).
- Distance au plus haut et au plus bas de la séance ; minutes depuis le dernier nouvel extrême (S52).
- Part du gap déjà comblée (S16) ; écart défavorable maximal depuis l'ouverture.
- Les deux côtés du range déjà cassés ou non (S49, S53).
- Étirement de Crabel : distance habituelle parcourue depuis l'ouverture (S32).

**Régime**
- ATR14 ÷ ATR50 (S16) ; tiers de volatilité réalisée des jours précédents (S43) ; décile d'amplitude (S11).
- Jour précédent étroit (NR7) ou intérieur (S32).
- Rendement depuis la clôture de la veille jusqu'à maintenant ; accord de signe entre la première demi-heure et le reste du jour (S12).
- Rendement de la dernière demi-heure de la veille (coefficient négatif dans S12) et de la dernière heure de la séance américaine précédente (S37).

**Coût**
- Spread du moment ; spread comparé à sa médiane à la même minute du jour.
- Spread rapporté au mouvement moyen par minute ; rapport risque / coût du trade envisagé (S34).

**Autres indices**
- Cassure dans le même sens sur NAS100 et US500 (87,6 % des jours, S28).
- Rendement de la première demi-heure américaine pour les indices d'Europe et d'Asie (S38).

**Mémoire du signal**
- Part de gagnants récente de chaque règle ; résultat de la même règle la veille.

---

## 6) Pistes non trouvées ou non vérifiées

**Rien trouvé.**
- Aucune étude sur des CFD d'indices avec les ticks bid/ask d'un broker de détail. Toutes les sources utilisent des futures, des ETF ou des barres d'une minute.
- Aucune mesure fiable du spread du broker minute par minute autour des ouvertures et des clôtures. Seules existent la moyenne annoncée (S45) et un site d'affiliation (S46).
- Les heures de cotation de chaque indice chez le broker : la page existe (S45) mais l'onglet des heures n'a pas pu être lu. À relever dans MT5.
- Effet de la clôture européenne sur les indices américains (vers 11:30 à New York) : aucune source chiffrée. Un seul billet sur le marché des changes, sans données vérifiables, non retenu.
- Momentum de dernière demi-heure en Europe après 2020 : aucun test trouvé.
- ORB, gaps ou zone de bruit testés avec frais sur JP225, HK50 ou AUS200 : rien trouvé.
- Déséquilibre d'ordres à la clôture appliqué aux dix dernières minutes d'un futur d'indice : seulement des études sur actions (S39, S59) et un mémoire universitaire (Imperial College, « Predicting US stock returns using closing auction imbalance data ») repéré mais non lu.
- Données de position des teneurs de marché sur les options du jour : non disponibles dans MT5, aucun remplaçant gratuit validé.

**Lu trop partiellement pour conclure.**
- S5, S40, S56, S59, S60 : résumé seul. S21 : résumé et courts extraits. S51 : un extrait de moteur de recherche.
- S8 : version publiée non lue (seulement la version de travail). S36, S38, S41 : tableaux complets non lus. S3 : début seulement.
- S53 : la seconde moitié de la page (autres affirmations testées) n'a pas été lue.

**Vu seulement de seconde main, donc non vérifié et non utilisé comme preuve.**
- Jours de gamma négatif : pente 6,63 (t = 4,78) contre 0,82 les jours de gamma positif, vu dans un extrait d'un site tiers à propos de S12.
- Une vidéo affirmant que 88,6 % de 4 574 gaps du SPY sont comblés en 20 séances, et que de faux gaps tirés au hasard le sont à 89,1 %.
- Une étude de gaps du SPY citée par un bulletin (50,5 % de comblement le jour même pour les gaps haussiers d'au moins 0,25 %).
- Deux tests d'ORB sur le DAX vus en extrait (l'un positif en barres d'une heure, l'autre à −4,3 % par an).
- Les statistiques d'Edgeful, de Linn Software, de BlackArbs, de Beyond Candlesticks et de StatOasis, citées par S15, S19, S50 et S53.
- Deux articles de Knuteson sur les rendements de nuit, repérés mais non ouverts.

**À faire avant de coder.**
- Vérifier sur les ticks réels le spread des cinq premières et des cinq dernières minutes de chaque séance : presque toutes les hypothèses en dépendent.
- Vérifier les heures de séance cash et les changements d'heure de chaque place.
- Pour H12 et H13, relire les fichiers de règles publiés par la source avant de reproduire, car quelques détails y sont laissés au choix du testeur.
