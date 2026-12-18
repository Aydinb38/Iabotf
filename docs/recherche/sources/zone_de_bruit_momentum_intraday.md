# Zone de bruit et momentum intrajournalier — recherche documentaire

Projet ScalpIA. Fichier de sources pour l'étape 3 (réserve d'occasions de scalping) et l'étape 4 (modèle d'IA).
Recherche faite le 18 décembre 2026.

Famille étudiée : la sortie de « zone de bruit » (Zarattini, Aziz, Barbon), le momentum « première demi-heure → dernière demi-heure » (Gao, Han, Li, Zhou), l'étude arXiv 2605.04004 (14 familles de signaux simples sur le Nasdaq-100 en barres 5 minutes), et les tests indépendants de 2025-2026 après frais.

## Comment lire ce fichier

- Tous les chiffres viennent de sources lues pendant cette session. Pour chaque source, la colonne « Lu » dit ce qui a vraiment été lu. Rien n'a été complété de mémoire.
- Ce sont les chiffres des auteurs, pas ceux du projet. Aucun n'est un résultat de test ScalpIA. Chaque hypothèse doit être mesurée sur les ticks Fusion Markets (REGLES §6).
- Aucune règle ne vient de souvenirs de l'histoire des marchés. Chaque règle renvoie à une source (S1, S2, …).
- Vocabulaire : 1 pb (point de base) = 0,01 % du prix. « Par côté » = à l'entrée ou à la sortie ; un aller-retour paie deux côtés. « Brut » = avant frais, « net » = après frais. « Win rate » = part des trades gagnants. « Sharpe » = gain moyen divisé par le risque (plus haut = mieux ; 1 est déjà bon).
- Recherche faite : 20 requêtes variées (alphaXiv, Exa, Tavily), 4 PDF téléchargés et convertis en texte, lecture directe des pages. 27 sources lues au moins en partie (18 en entier ou presque), plus 9 extraits courts.

## L'essentiel en dix points

1. La sortie de zone de bruit se reproduit bien sur le passé : plusieurs équipes indépendantes retrouvent les chiffres du papier presque à l'identique (S6, S8, S19, S3 ; S7 donne les mêmes chiffres que S8). Ce n'est pas une erreur de calcul.
2. Mais c'est l'inverse d'un scalping à win rate élevé : 1 à 2 trades par jour, tenus environ 2 heures, avec 37 à 44 % de trades gagnants le plus souvent (24 à 45 % selon la variante). Le gain vient de quelques grandes journées de tendance.
3. Le gain brut par trade est minuscule : 2,5 pb sur le CFD US500, 4,5 pb sur le CFD US100 (S3), 3,3 pb pour l'achat sur le future Nasdaq (S22). Les frais décident donc de tout.
4. Sur le S&P 500, la règle ne gagne plus depuis 2025 dans tous les tests hors échantillon lus (S19, S8, S6, S3, S23).
5. Sur le Nasdaq-100, elle tient mieux, mais les sources ne sont pas d'accord : positif pour S3, S5, S17, S18, S4 ; insuffisant ou négatif pour S22 et S23.
6. Elle ne marche que pendant la séance de New York. Dans les séances d'Asie et de Londres, elle perd sur les futures S&P et Nasdaq, parfois même avant frais (S5). Aucun test sérieux n'a été trouvé sur GER40, UK100, JP225, HK50 ou AUS200.
7. La règle « la première demi-heure annonce la dernière » (Gao) ne marche plus dans les données récentes : trois tests indépendants la trouvent nulle ou perdante avant frais (S5, S4, S24).
8. L'étude arXiv 2605.04004 : 14 familles de signaux simples sur le Nasdaq en barres 5 minutes, 5 critères à passer en même temps, aucune ne passe. Onze ont un gain brut (0,07 à 1,50 point) plus petit que les frais (2 points).
9. Les modèles d'IA nourris seulement de prix et de volume en barres donnent environ 50 % de bonnes directions sur le Nasdaq et le S&P (S13, S25), et un modèle appris par-dessus la zone de bruit ne bat pas la règle simple (E4).
10. Pour ScalpIA, la zone de bruit est donc plus utile comme contexte pour l'IA (où est le prix par rapport à son mouvement normal, à cette heure) que comme signal à trader seul. Les variantes « à win rate élevé » décrites par les sources (repli après cassure : 72 % de gagnants mais presque pas d'argent ; double signal de Gao : 77 %) montrent que le win rate seul ne dit pas si l'on gagne.

---

## 1) Sources lues

Fiabilité : « élevée » = revue scientifique à comité de lecture ; « moyenne » = prépublication ou chercheur indépendant avec méthode claire ; « moyenne-faible » = blog de praticien avec méthode décrite ; « faible » = extrait court, réseau social ou site vendeur.

| N° | Titre | Auteurs, année | URL | Lu | Fiabilité |
|---|---|---|---|---|---|
| S1 | Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study (arXiv 2605.04004v3) | M. Mesfin, mai 2026 | https://arxiv.org/abs/2605.04004 | En entier (17 pages) | Moyenne : chercheur indépendant, non relu par des pairs ; protocole clair ; une incohérence interne (voir 2.11) |
| S2 | Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY) (SSRN 4824172, Swiss Finance Institute 24-97) | C. Zarattini, A. Aziz, A. Barbon, 2024, version du 22 sept. 2025 | https://concretumgroup.com/wp-content/uploads/2026/02/Beat-the-Market.pdf | En entier (43 pages, FAQ comprise) | Moyenne : document de travail, auteurs qui exploitent la stratégie, frais très bas ; mais reproduit par d'autres |
| S3 | Free Alpha, Fine Print: The Noise-Area Intraday Momentum Rule on 13 Years of Bid/Ask Data | T. Sucupira (blog Curupira), 23 nov. 2026 | https://curupira.dev/blog/noise-area-intraday-momentum | En entier, code compris | Moyenne-faible, mais la plus proche de notre cas : CFD d'indices avec bid/ask ; un seul fournisseur (Dukascopy) |
| S4 | Intraday momentum on QQQ: one published rule held up, and trading costs decide it | HelioQuant AI, 25 nov. 2026 | https://www.helioquantai.com/en/insights/qqq-intraday-noise-area-momentum | En entier | Moyenne-faible : praticien, relecture par IA, bugs corrigés et déclarés |
| S5 | Intraday Momentum Strategy: 3 Research Papers Backtested ; Noise Area Breakout Backtest: ES Futures, 3 Sessions | RIP Backtest, 18 et 11 oct. 2026 | https://ripbacktest.com/posts/intraday-momentum-strategy-papers ; https://ripbacktest.com/posts/noise-area-breakout-es/ | Premier article en entier ; second : tableau des résultats et méthode | Moyenne-faible : praticien, protocole figé à l'avance, contrôle par directions aléatoires |
| S6 | Dépôt zarattini-2024-momentum-spy (README et docs/CONCLUSIONS.md) | G. Brusco, 2026 | https://github.com/giovannibrusco/zarattini-2024-momentum-spy | Les deux fichiers en entier | Moyenne-faible : praticien, code et protocoles publiés |
| S7 | SSRN 4824172 Replication: Does the Viral SPY Noise-Area Intraday Momentum Strategy Still Work in 2025–2026? | TestedAlpha, 14 déc. 2026 | https://testedalpha.com/en/research/ssrn-4824172-spy-noise-area-intraday-momentum | En entier (page courte) | Moyenne-faible : mêmes chiffres que S8 |
| S8 | "Beat the Market" Revisited: An Independent Replication and Statistical Audit of an Intraday Momentum Strategy (SSRN 7323419) | J. E. Delgado, 2026 | https://doi.org/10.2139/ssrn.7323419 | Texte entier (quelques tableaux mal rendus) | Moyenne : prépublication indépendante, très détaillée |
| S9 | Intraday Momentum: The First Half-Hour Return Predicts the Last Half-Hour Return (version de travail d'oct. 2014 de « Market intraday momentum », Journal of Financial Economics 129(2), 2018) | L. Gao, Y. Han, S. Z. Li, G. Zhou | https://smallake.kr/wp-content/uploads/2015/01/SSRN-id2440866.pdf | Corps du texte en entier + tableaux 5, 14, 15 ; résumé de la version publiée | Élevée (publié ensuite au JFE) ; données 1993-2013 |
| S10 | Hedging demand and market intraday momentum (Journal of Financial Economics 142(1), 2021) | G. Baltussen, Z. Da, S. Lammers, M. Martens | https://academicweb.nd.edu/~zda/intramom.pdf | En partie : résumé, introduction, données, tableaux 1, 2, 6, stratégie, note sur les frais | Élevée ; sans frais de transaction |
| S11 | Understanding intraday momentum strategies (Journal of Futures Markets 42(12), 2022) | C. Rosa | https://law-journals-books.vlex.com/vid/understanding-intraday-momentum-strategies-1049461706 | Résumé, introduction, section données seulement | Élevée, mais lecture partielle |
| S12 | Improvements to Intraday Momentum Strategies Using Parameter Optimization and Different Exit Strategies (SSRN 5095349) | Á. Maróy, 2025 | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5095349 | Résumé seul | Faible : très optimisé, un seul instrument, critiqué (E7, S6) |
| S13 | Sequential Structure in Intraday Futures Data: LSTM vs Gradient Boosting on MNQ (arXiv 2605.17724) | M. Mesfin, mai 2026 | https://arxiv.org/abs/2605.17724 | En entier | Moyenne |
| S14 | A Validated Volatility-Volume-Gap Classifier for Regime Identification in MNQ Intraday Data (arXiv 2605.11423v3) | M. Mesfin, mai 2026 | https://arxiv.org/abs/2605.11423 | Presque en entier (une page manquante) | Moyenne |
| S15 | Where Backtests and Live Trading Part Ways: Six Defects from One Intraday System (arXiv 2610.21846) | A. Vidovich, Z. Zerjal, oct. 2026 | https://arxiv.org/abs/2610.21846 | En entier (8 pages) | Moyenne ; système sur actions américaines |
| S16 | Regime-Dependent Opening Range Breakout Returns in Nasdaq-100 Futures: A Pre-Registered Study with a Complete Negative-Result Registry | J. Chuk, oct. 2026 | https://justinchuktrading.com/papers/orb_paper.pdf | Larges extraits (résumé, données, règle, résultats, placebo, registre, limites), pas tout le PDF | Moyenne : pré-enregistré, registre des échecs ; pas de test hors échantillon |
| S17 | Noise-Band Intraday Momentum in Nasdaq-100 Futures (SSRN 7609644) | J. Chuk, oct. 2026 | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7609644 | Résumé seul | Moyenne-faible : résumé seul |
| S18 | Intraday Momentum for ES and NQ | Quantitativo, 16 janv. 2025 | https://www.quantitativo.com/p/intraday-momentum-for-es-and-nq | Texte entier (graphiques non visibles) | Moyenne-faible |
| S19 | Out-of-Sample Evaluation of an Intraday Momentum Strategy for the S&P 500 ETF (SPY) (SSRN 7290621) ; article de L. Swedroe sur ce papier | S. Paz Serpa, juin 2026 ; L. Swedroe, 22 oct. 2026 | https://wato.it.com/papers/spy-intraday-momentum-oos-2026.pdf ; https://larryswedroe.substack.com/p/when-beat-the-market-meets-the-real | Papier : presque en entier ; article Swedroe : partie gratuite seulement | Moyenne : prépublication indépendante, courte et claire |
| S20 | Intraday time series momentum: Global evidence and links to market characteristics (Journal of Financial Markets 57, 2022 ; version acceptée) | Z. Li, A. Sakkas, A. Urquhart | https://centaur.reading.ac.uk/95566/1/Accepted-Version.pdf | En partie : résumé, introduction, données, stratégie, rôle des États-Unis, tableaux 1 à 5, 7, 8, 10, conclusion | Élevée ; indices au comptant 2005-2017 ; pas de frais trouvés dans le texte lu |
| S21 | Volume Weighted Average Price (VWAP) The Holy Grail for Day Trading Systems (SSRN 4631351) | C. Zarattini, A. Aziz, nov. 2023 | https://concretumgroup.com/wp-content/uploads/2026/02/Volume-Weighted-Average-Price.pdf | Larges extraits : résumé, règle, tableaux 1 à 5 | Moyenne-faible : auteurs vendeurs de formation, aucun slippage compté |
| S22 | Zarattini's intraday momentum on the Nasdaq: neither side holds up after costs | R. Eriksson (EdgeLab), 24 juil. 2026, corrigé le 17 déc. 2026 | https://edgelabtrading.com/blog/zarattini-intraday-momentum-nasdaq | En entier | Moyenne-faible : praticien qui publie ses propres erreurs |
| S23 | Noise Area Momentum: Clean Backtest, Failed Test | C. Bailey, 13 oct. 2026 | https://cbailey.uk/trading/noise-area-intraday-momentum | En entier | Moyenne-faible : test écrit à l'avance, un seul regard sur les données de validation |
| S24 | Is intraday momentum still alive? We measured it on 1,085 SPX sessions of the 0DTE era | FirmTape, 27 août 2026 | https://dev.to/firmtape/intraday-momentum-is-dead-in-the-0dte-era-we-measured-it-on-1085-spx-sessions-43g0 | Billet court en entier (l'article complet du site n'a pas été lu) | Moyenne-faible : vendeur de données |
| S25 | Do Time-Series Foundation Models Forecast Index-Futures Returns? A Preregistered Evaluation (arXiv 2611.12141) | R. Upadhyay, nov. 2026 | https://arxiv.org/abs/2611.12141 | Grande partie (pages 1 à 4, 6, 7, 11, 15 à 17) | Moyenne : pré-enregistrement local, audit automatique |
| S26 | Noise-Area Momentum (fiche R09 de la Orbital Strategy Library) | Orbital, 2026 | https://orbitalaip.com/strategies/r09 | Presque en entier | Faible à moyenne-faible : site vendeur, mais règle et frais décrits |
| S27 | Retail Trader's Ruin: An Anatomy of Popular Signal Failure (arXiv 2607.20093) | A. Darmanin, juil. 2026 | https://arxiv.org/abs/2607.20093 | Pages 1 à 10 | Moyenne ; signaux journaliers, donc en marge du sujet |

Extraits courts (résultat de moteur de recherche seulement, à ne pas prendre pour des lectures complètes) :

| N° | Source | URL | Ce qui a été lu |
|---|---|---|---|
| E1 | QuantPad (Instagram, 2026) | https://www.instagram.com/_y/reel/DfTymsXlR91 | Texte de la publication |
| E2 | Sean Seah (Instagram, 2026) | https://www.instagram.com/reel/DgwLfhahUD0 | Texte de la publication |
| E3 | Script TradingView « INTRADAY MOMENTUM DIGGA – Noise Area Breakout » | https://www.tradingview.com/script/jiwqijwC-INTRADAY-MOMENTUM-DIGGA-Noise-Area-Breakout | Description du script |
| E4 | Dépôt GitHub EmilOhligs, Case-Study-Intraday-Momentum-Strategy | https://github.com/EmilOhligs/Case-Study-Intraday-Momentum-Strategy | Extrait du README |
| E5 | Vidéo YouTube « The Only Day Trading Strategy I Couldn't Break » | https://www.youtube.com/watch?v=rnk-u1Wcn2A | Description de la vidéo |
| E6 | DanFin, The Last 30 Minutes of Trading | https://danfin.net/intraday-momentum-final-30-minutes | Extrait (résumé de S10) |
| E7 | L. Kann, lettre huntgathertrade, 13 févr. 2025 | https://newsletter.huntgathertrade.com/p/intraday-momentum-researched-based | Extrait (critique de S12) |
| E8 | Dim, Eraker, Vilkov, 0DTEs: Trading, Gamma Risk and Volatility Propagation (2025) | https://paperswithbacktest.com/strategies/dtes-trading-gamma-risk-and-volatility-propagation | Résumé seul |
| E9 | Do S&P 500 Options Increase Market Volatility? Evidence from 0DTEs | https://www.jean-sebastienfontaine.com/papers/0dte-options-volatility.pdf | Extrait |

---

## 2) Ce qu'on y apprend

### 2.1 La règle de la zone de bruit (S2)

**Idée.** Chaque jour, à chaque heure, le prix s'écarte « normalement » d'une certaine distance de son ouverture. Tant qu'il reste dans cette distance, c'est du bruit : les auteurs parlent d'une zone d'équilibre où le marché ne montre « aucune tendance intrajournalière exploitable ». S'il en sort, il y a un déséquilibre entre acheteurs et vendeurs, et on suit le mouvement.

**Formules (SPY, barres 1 minute, séance 09:30-16:00 New York).**

- Pour chacun des 14 jours précédents et chaque minute HH:MM : `move = | Close(HH:MM) / Open(09:30) − 1 |`.
- `sigma(HH:MM)` = moyenne de ces 14 valeurs.
- Borne haute = `max(Open du jour, Close de la veille) × (1 + VM × sigma)`.
- Borne basse = `min(Open du jour, Close de la veille) × (1 − VM × sigma)`. VM = 1 dans le papier. Le max/min sert à tenir compte du trou d'ouverture.
- Décisions seulement à HH:00 et HH:30, de 10:00 à 15:30 (pour éviter de trop trader sur des pointes passagères). Achat au-dessus de la borne haute, vente à découvert sous la borne basse. Tout est fermé à la clôture.
- Sortie de la version de base : passage de la borne opposée (la position est alors retournée).
- Sortie de la version finale : stop suiveur « borne courante + VWAP » : un achat est fermé si le prix passe sous `max(borne haute, VWAP)`, une vente si le prix passe au-dessus de `min(borne basse, VWAP)`. Le VWAP est le prix moyen de la séance pondéré par le volume.
- Taille : `actions = capital × min(4 ; 2 % / volatilité journalière sur 14 jours) / Open`. Donc un levier jusqu'à 4.
- Détail qui change tout, trouvé par les réplicateurs (S8, S19, S26) : le code public des auteurs n'entre à l'achat que si le prix est au-dessus de la borne **et** au-dessus du VWAP (l'inverse pour la vente), et calcule le VWAP avec le prix typique (haut + bas + clôture) / 3. Sans cette confirmation, il y a beaucoup plus de signaux et un résultat plus faible (S8).

**Résultats annoncés (mai 2007 à avril 2024, frais 0,0035 $ + 0,001 $ par action).**

| Version | Gain total | Par an | Sharpe | Jours gagnants | Pire baisse |
|---|---|---|---|---|---|
| Base (sortie à la borne opposée), taille 100 % | 178 % | 6,2 % | 0,61 | 54 % | 21 % |
| Stop borne courante + VWAP, taille 100 % | 380 % | 9,7 % | 1,24 | 43 % | 12 % |
| Idem avec taille dynamique (levier jusqu'à 4) | 1 985 % | 19,6 % | 1,33 | 43 % | 25 % |
| SPY simplement gardé | 227 % | — | 0,45 | — | — |

- Nombre de trades : 5 494 pour la base (1,3 par jour, 53 % de gagnants) ; 7 668 pour la version finale (1,8 par jour, **37 % de trades gagnants**, gain moyen 0,09 $ par action). Plus grosse perte sur un trade : −2,9 % ; plus gros gain : 9,1 %.
- Les frais du papier valent environ 0,18 pb par côté au prix moyen de SPY de 247 $ (calcul fait par S3).
- Sensibilité aux frais (figure 10 du papier) : gain total d'environ 2 850 % sans commission, environ 1 000 % à 0,01 $ par action, environ zéro vers 0,034 à 0,036 $ par action.
- Largeur de bande : le gain total baisse quand VM monte ; le meilleur Sharpe est vers VM ≈ 1,5 (1,55 contre 1,35).
- Nombre de jours de la moyenne : 5 jours Sharpe 1,31 ; 10 j 1,23 ; 14 j 1,35 ; 20 j 1,33 ; 25 j 1,35 ; 30 j 1,31 ; 60 j 1,31 ; 90 j 1,50. Donc un plateau, pas un pic.
- Volatilité : Sharpe d'environ 1,5 quand le VIX est au-dessus de 6, environ 3,5 quand il dépasse 40, puis baisse.
- Type de journée (gain moyen en pb par jour, t de Student) : toutes journées 12 pb (t 5,34) ; après un NR4 22 pb (t 5,14) ; après un NR7 16 pb (t 3,07) ; triangle 14 pb (t 3,19) ; « inside day » 5 pb (t 0,85) ; « outside day » 7 pb (t 1,05) ; après une journée de tendance −2 pb (t −0,24).
- Jour de la semaine : lundi 9 pb (t 1,84), mardi 9 (t 2,00), mercredi 18 (t 3,42), jeudi 12 (t 2,39), vendredi 13 (t 2,39).
- Indice de couverture des options : régression du gain du jour sur le RSI 5 jours de SPY à la clôture précédente : pente −3,25 (p = 0,001). Un RSI haut va avec moins de gain de momentum.
- Heures (FAQ Q18) : le gain monte régulièrement de 10:00 à midi, fait une pause au déjeuner, reprend fort de 14:00 à la clôture.
- Ventes à découvert (FAQ Q19 à Q21) : pas de lien entre VIX et gain des ventes (p = 0,91) ; ne vendre que sous une moyenne mobile 100/150/200 jours sacrifie beaucoup de gain.
- Stop au VWAP seul (FAQ Q22) : moins bon (Sharpe 1,35 → 1,17).
- Autres marchés (FAQ Q13) : sur 33 futures (21 matières premières, 12 indices actions), janvier 2007 à septembre 2024, seuls 2 sont négatifs, Sharpe moyen 0,60. Nasdaq : Sharpe 1,23, 16,8 % par an, pire baisse 26 % ; S&P 500 : Sharpe 1,32 ; Russell : 0,45 ; 8 autres indices actions non nommés : Sharpe 0,16 à 1,09.
- Années (FAQ Q24, en %) : 2007 4,5 ; 2008 63,4 ; 2009 19,6 ; 2010 1,3 ; 2011 25,7 ; 2012 21,1 ; 2013 9,6 ; 2014 12,6 ; 2015 18,4 ; 2016 −12,8 ; 2017 −6,9 ; 2018 61,1 ; 2019 6,9 ; 2020 26,8 ; 2021 34,8 ; 2022 24,4 ; 2023 37,2 ; 2024 32,2 ; 2025 (janvier à août) 1,0.
- Les auteurs écrivent que le risque d'usure du signal après publication est « minimal » (FAQ Q16). Les tests de 2.3 disent le contraire pour le S&P.

### 2.2 Les réplications confirment le passé

- S8 (Delgado, SPY 1 minute TradeStation) : 1 989,0 % contre 1 985 % ; Sharpe 1,317 contre 1,33 ; 7 742 trades contre 7 668.
- S19 (Paz Serpa, SPY IQFeed, 2015 à avril 2024) : 19,8 % par an, Sharpe 1,34, jours gagnants 44,8 %.
- S3 (Curupira, CFD US500) : sans frais, les années 2014-2024 sont corrélées à 0,96 avec celles du papier ; +565 % contre +619 %.
- S6 (Brusco, SPY 2020-2026) : Sharpe 1,11, +2,6 pb par trade, win rate 41 %, gain moyen / perte moyenne = 1,69.
- E4 (extrait) : années corrélées à 0,99 avec le tableau du papier.

Conclusion des sources : la règle est reproductible. Le doute porte sur les frais et sur l'avenir.

### 2.3 Après la publication : le S&P 500 ne gagne plus

| Source | Instrument, période | Résultat |
|---|---|---|
| S19 | SPY, mai 2024 à mars 2026 (480 jours) | +9,4 % au total contre +29,5 % pour SPY gardé ; Sharpe 0,39 ; 2025 : −2,7 % ; 2026 jusqu'à mars : −3,1 % ; gain moyen par jour non différent de zéro (t 0,54) |
| S8 | SPY, 2 sept. 2025 au 14 août 2026 | −8,1 %, Sharpe −0,461 ; année 2025 entière −2,6 % ; 2026 jusqu'au 14 août −4,2 % |
| S6 | SPY | 2025 : −4,9 % (Sharpe −0,27) ; 2026 en cours : −12,9 % (Sharpe −1,91) ; les frais ne l'expliquent pas |
| S3 | CFD US500, 10 mai 2024 au 20 nov. 2026, spread coté | −2,0 % par an, +0,05 pb par position (avant : +6,3 % par an, +1,23 pb) ; depuis janvier 2025 : −12,3 % |
| S23 | Micro future S&P, janv. 2025 à août 2026 | −0,051 R par trade sur 284 trades ; acheter aux mêmes instants faisait mieux (+0,003 R) |
| S26 | SPY sans levier, entrée sur la borne seule, 30 oct. 2023 au 30 oct. 2026, 0,05 % de frais par ordre | −46,27 %, 687 trades, win rate 24,2 % ; les frais valent 995 % du gain brut |
| E1 (extrait) | Future S&P, mai 2024 à oct. 2026 | −10 % contre +34 % en gardant |
| S2 (auteurs) | SPY, janv. à août 2025 | +1,0 % |

- S19 note que la part de jours gagnants reste la même (environ 45 %) : ce qui a baissé, c'est la taille des gains par rapport aux pertes. Le test de différence des moyennes n'est pas significatif (p = 0,255) : 480 jours, c'est peu. Deux années négatives de suite avaient déjà eu lieu (2016 : −13,4 % ; 2017 : −8,8 %).
- Explications proposées par S19 : options à échéance le jour même (0DTE) dont la couverture pousse au retour vers la moyenne, trop de gens sur la même règle, régime de marché, ou simple variation normale.
- S8 décrit les pertes de mai 2024 à août 2026 : 110 trades gagnants (environ +0,41 % en moyenne), 72 à peu près nuls, 167 perdants (environ −0,22 %) ; 91 % des perdants sortent par le stop suiveur. Schéma typique : cassure, repli à travers le stop, puis la tendance reprend sans nous.
- S6 : en 2024-2026, la sortie de base fait mieux que la sortie finale (Sharpe environ 0,7 contre environ 0), mais c'est un constat fait après coup.
- Verdicts : « pas allouable aujourd'hui, pas à enterrer » (S6) ; « dépend du régime, échec hors échantillon » (S7) ; « significatif sur le passé, pas validé pour l'avenir » (S8).

### 2.4 Nasdaq-100 : mieux, mais les sources se contredisent

Pour :

- S3 (CFD US100, 2013 au 20 nov. 2026) : +8,8 % par an au spread coté (Sharpe 0,67). Depuis la publication : +12,8 % par an (Sharpe 0,87, +3,98 pb par position). 2025 : +0,1 % (0,5 pb par côté) / +1,8 % (spread coté) ; 2026 : +9,5 % / +11,6 %.
- S5 (future NQ, séance de New York, 2020 au 25 sept. 2026, coût 15,76 $ par aller-retour) : achat et vente : 1 504 trades, +153,96 $ par trade net, positif chaque année ; achat seul : 747 trades, +203,78 $ par trade. Les 6 portes du protocole sont passées. Sans les 10 meilleurs trades, le total reste positif.
- S17 (résumé) : un micro contrat NQ, 2020 à juillet 2026 : +10,26 $ par jour net (intervalle à 95 % : +3,27 à +17,25 $), positif chacune des 7 années dont 2 de justesse. Un point de slippage sur les stops retire 22 % du gain. Pas de test en réel.
- S18 (future NQ, depuis 2010, moyenne sur 90 jours, levier jusqu'à 8) : 24,3 % par an, Sharpe 1,67, +6 pb par trade, win rate 38 %.
- S4 (QQQ, 5 minutes, 2021-2025, sans levier) : à 1 pb par côté, 8,9 % par an, Sharpe 1,00, toutes les années positives ; fenêtre du 30 mars au 24 nov. 2026 : +4,1 % (QQQ gardé : +13,4 %).
- S8 (QQQ) : Sharpe 0,987 ; sur IWM (petites valeurs) seulement 0,450. Les réglages trouvés sur SPY n'améliorent pas QQQ.
- E2 (extrait, CFD Nasdaq 100, mai 2024 à sept. 2026) : +31 % après frais, Sharpe 0,83, t de 1,3 (il faudrait 2).
- E5 (extrait, future Nasdaq) : 1 564 trades, +6,8 points par trade après frais, 41 % de gagnants ; Dow et Russell 2000 négatifs.

Contre :

- S22 (future NQ, juin 2010 à avril 2026, 1 pb par côté, stop au VWAP) : achat seul : Sharpe 0,48 avant 2018 et 0,26 après ; il perd à 2 pb par côté. De 2019 à avril 2026 l'achat a gagné 0,1 % au total. Depuis 2024, le trade d'achat moyen perd 1,58 pb avant frais. La vente a perdu chaque année avant 2018 (Sharpe −0,99) ; ensuite 2018 et 2022 font tout son gain. Les deux côtés ensemble : −21,4 % en 2010-2017, +62,8 % en 2018-2026.
- S23 (micro future Nasdaq, janv. 2025 à août 2026) : −0,015 R par trade sur 205 trades.
- S18 : sur le future S&P, « à plat de 2010 à 2017, puis ça marche à partir de 2018 ». E1 (extrait) dit la même chose. S26 rapporte un autre test (VigorTas, non lu directement) : Nasdaq significatif sur 2010-2026 (t 2,74) mais presque tout après 2018.

À retenir : le Nasdaq a un gain brut par trade plus grand que le S&P, mais le signe du résultat dépend de la période, des frais et de la règle de sortie. À trancher par nos propres mesures.

### 2.5 Sur des CFD d'indices avec vrai bid/ask (S3)

Données : bougies 1 minute bid et ask de Dukascopy, CFD US500 et US100, 2013 au 20 novembre 2026. VWAP calculé avec le volume de ticks. Ordre exécuté à l'ouverture de la minute suivante. Règle et réglages du papier (14 jours, VM 1, levier jusqu'à 4).

| Indice, frais | Par an | Sharpe | Pire baisse | Net par position |
|---|---|---|---|---|
| US500, 0,5 pb par côté | +8,2 % | 0,63 | −31,5 % | +1,52 pb |
| US500, demi-spread coté | +4,7 % | 0,39 | −46,8 % | +1,00 pb |
| US500, 1,0 pb par côté | +1,9 % | 0,20 | −42,7 % | +0,52 pb |
| US100, 0,5 pb par côté | +13,4 % | 0,98 | −23,5 % | +3,52 pb |
| US100, demi-spread coté | +8,8 % | 0,67 | −39,4 % | +2,75 pb |
| US100, 1,0 pb par côté | +8,4 % | 0,65 | −28,3 % | +2,52 pb |

- **Brut par position : 2,52 pb (US500), 4,52 pb (US100).** Calcul simple à partir de ces chiffres : le point mort est donc vers 1,26 pb par côté sur l'US500 et 2,26 pb par côté sur l'US100.
- Positions par an : 220 (US500), 209 (US100), donc moins d'une par jour. En position 60 % des séances. Durée moyenne 109 et 115 minutes. Levier moyen 2,7 et 2,2.
- **Win rate par position : 37,0 % (US500), 38,9 % (US100).**
- Demi-spread médian payé : US500 1,31 pb en 2013, 0,34 pb en 2026 ; US100 3,48 pb en 2013, 0,20 pb en 2026. Une partie du « mieux après 2021 » vient donc de spreads plus serrés : au spread coté, US500 fait −0,8 % par an en 2013-2020 et +12,2 % en 2021-2026 ; US100 +2,4 % puis +18,1 %.
- Années au demi-spread coté (US500 / US100, en %) : 2013 −6,4 / −15,3 ; 2014 −3,2 / −9,1 ; 2015 +7,0 / +6,1 ; 2016 −25,0 / −16,8 ; 2017 −19,8 / +7,1 ; 2018 +31,7 / +50,0 ; 2019 +3,3 / −2,1 ; 2020 +18,8 / +13,4 ; 2021 +22,6 / +16,5 ; 2022 +24,6 / +19,2 ; 2023 +28,3 / +29,6 ; 2024 +14,4 / +29,9 ; 2025 −9,1 / +1,8 ; 2026 (au 20 nov.) −3,5 / +11,6.
- VWAP à poids égaux au lieu du volume de ticks : 0,46 % (US500) et 0,30 % (US100) des décisions changent ; le rendement annuel passe de +4,7 à +4,1 % et de +8,8 à +8,7 %. Le volume de ticks n'est donc pas un point bloquant.
- Limites dites par l'auteur : un seul fournisseur, un CFD n'est pas l'ETF, 168 séances sur 3 497 écartées, pas de slippage au-delà du prix coté, levier.

### 2.6 Les frais décident

- S4 (QQQ, environ 220 allers-retours par an) : 0 pb : 13,9 % par an ; 1 pb par côté : 8,9 % ; 2 pb : 4,1 % ; 3 pb : −0,5 %. « Chaque point de base de plus par côté coûte environ cinq points de rendement annuel. »
- S22 (NQ) : l'achat fait 3,31 pb brut par trade ; l'aller-retour à 1 pb par côté en prend 2, soit 60 % du gain. Point mort à 0,0158 % par côté (0,0166 % sur tout l'historique).
- S5 : rapport « gain brut par trade / coût par trade » en séance de New York : **10,8 fois sur NQ, 1,8 fois sur ES, 0,9 fois sur l'or, rien sur le bitcoin**. Seul NQ passe. Les auteurs ajoutent qu'un spread fixe de CFD peut être aussi grand que tout l'avantage.
- S1 : 11 familles sur 14 ont un gain brut plus petit que les 2 points de frais du micro future Nasdaq.
- S2 : les frais du papier (0,18 pb par côté) sont environ 3 à 6 fois plus bas que ce que les praticiens supposent (0,5 à 1 pb).
- S26 : avec 0,10 % de frais par aller-retour, la règle sur SPY est ruinée.

### 2.7 Heures et séances

- S2 : continuation de 10:00 à midi, pause au déjeuner, reprise forte de 14:00 à la clôture.
- S3 : les tranches 12:00-13:30 gagnent environ zéro (−0,12 pb US500, +0,21 pb US100) contre +0,96 et +1,51 pb pour le reste de la journée. Sur l'US500, les entrées de 12:00 et 13:00 perdent (t −2,14 et −2,27), celles de 14:30 et 15:00 gagnent (t +2,25 et +2,06). L'auteur prévient que c'est du découpage de données et n'a pas filtré.
- S5 : la même règle appliquée à la séance d'Asie (09:00-15:00 Tokyo) et de Londres (08:00-16:30 Londres) perd sur les deux futures. ES Londres : 2 077 trades, −55,40 $ par trade, et déjà −24,64 $ **avant** frais. ES Asie : −26,14 $ par trade (brut +4,62 $). NQ Londres : 2 116 trades, −43,14 $ par trade. NQ Asie : −11,07 $ par trade.
- S1 : en séance d'Asie, après une barre d'expansion, le mouvement est déjà fini quand la barre se ferme (voir 2.11).
- S2 : le lundi est le jour le plus faible, le mercredi le plus fort.

### 2.8 Achat contre vente

- S8 : achat seul Sharpe d'environ 0,90, vente seule 0,56.
- S3 (spread coté) : US500 achats +1,22 pb, ventes +0,76 pb ; US100 achats +3,40 pb, ventes +2,05 pb. Mais sur l'US500 depuis la publication : achats −1,61 pb (301 positions), ventes +1,84 pb (278).
- S18 : achats +6 pb et 43 % de gagnants ; ventes +3 pb et 34 %.
- S5 : sur NQ, l'achat seul fait +203,78 $ par trade contre +153,96 $ pour achat et vente.
- S22 : la vente a perdu chaque année de 2010 à 2017 ; son gain ensuite tient à deux années.
- S16 (cassure d'ouverture) : le miroir à la vente perd (−7,39 $ par trade, négatif sur les deux moitiés).
- S23 (développement 2019-2024, micro S&P) : achats +0,093 R, ventes +0,059 R.

### 2.9 Les réglages : un plateau ; l'optimisation n'aide pas

- S8 : grille de 25 réglages (jours 7, 14, 21, 30, 60 × VM 0,7 à 2,0) : Sharpe de 0,82 à 1,20, meilleur à 30 jours et VM 1,3 ; probabilité de sur-ajustement du backtest : 38,5 à 40,9 %.
- S23 : 54 réglages sur 54 gagnent sur le micro Nasdaq et sur le micro S&P en 2019-2024 (26 sur 54 sur le micro Dow, 0 sur 54 sur le micro Russell). Le stop VWAP bat les autres, la bande 1,0 bat 1,5, le contrôle toutes les 30 minutes bat 15 et 60, le nombre de jours compte peu. Test de sélection multiple : p = 0,005. **Et pourtant échec sur les 20 mois suivants.**
- S6 : re-choisir le meilleur réglage chaque trimestre détruit de la valeur (Sharpe 0,57 contre 0,92 pour le réglage fixe ; 14 changements sur 19).
- S12 (résumé seul) annonce un Sharpe supérieur à 3 après optimisation de tout ; E7 le juge très sur-optimisé (un instrument, période courte) et S6 ne retrouve aucune amélioration avec une méthode disciplinée.
- S4 : environ 2 700 réglages optimisés de règles de tendance ont échoué hors échantillon ; Sharpe « dégonflé » de 0,09 pour 100 essais.
- S22 : avec 7, 14 ou 21 jours et des bandes un quart plus serrées ou plus larges, le Sharpe hors échantillon va de −0,04 à 0,37.
- S8, modifications gardées : bande plus large à la vente (VM 1,3 à l'achat, 1,6 à la vente, taille de vente 0,75) ; taille multipliée par le volume relatif borné entre 0,5 et 1,5 ; taille réduite à 0,7 quand c'est la borne (et non le VWAP) qui sert de stop ; taille 0,9 après 30 jours gagnants de la règle, 1,1 sinon. Résultat du candidat figé : Sharpe 1,274, win rate par trade 44,4 % (base 42,5 %).
- S8, modifications rejetées : filtre binaire de volume relatif ; taille selon le VIX ; filtre de persistance sur deux contrôles (divise à peu près par deux le rendement) ; verrouillage des gains ; stop remonté au prix d'entrée (plus de trades, coupe de vraies reprises) ; limite de perte par jour ; plafond de trades par jour ; plafond de perte par trade ; filtre de « régime de faux signaux » ; filtre binaire sur le stop VWAP (retire environ 90 % du gain) ; taille qui baisse dans la journée ; pari sur la série gagnante de la règle.

### 2.10 Première demi-heure → dernière demi-heure

**Gao, Han, Li, Zhou (S9).** SPY, 1993-2013, journée coupée en 13 demi-heures. r1 = rendement de la clôture de la veille à 10:00 ; r12 = 15:00-15:30 ; r13 = 15:30-16:00.

- Régression de r13 sur r1 : pente 0,069, R² 1,6 % ; avec r12 en plus : 2,6 %. Pendant la crise 2007-2009 : R² 3,7 % ; hors crise : 0,7 %.
- Stratégies : suivre le signe de r1 pendant la dernière demi-heure : 6,67 % par an, Sharpe 1,08, **54,37 % de réussite**. Ne trader que si r1 et r12 ont le même signe : 4,39 % par an, Sharpe 0,98, **77,05 % de réussite** (comptée sur les jours tradés). Toujours acheter la dernière demi-heure : −1,11 % par an.
- Plus fort quand la première demi-heure est volatile (rendement par tiers de volatilité : 0,54 % / 4,75 % / 14,73 % par an) et quand le volume est fort (1,67 % / 6,46 % / 11,87 %), en récession (16,79 % contre 2,35 %) et les jours de nouvelles.
- Frais selon les auteurs : au plus 3,78 % par an contre 6,85 % de gain, soit environ 3,07 % net.
- Autres ETF (tableau 15) : QQQ 7,75 % par an (t 3,65), DIA 3,46 %, IWM 11,72 %.

**Baltussen, Da, Lammers, Martens (S10).** Plus de 60 futures, 1974-2020, dont 17 indices actions (S&P 500, Nasdaq 100 09:30-16:00, Dow, DAX 09:00-17:30, EURO STOXX 50, CAC 40, FTSE 100 08:00-16:30, Nikkei 225, ASX SPI 200 10:00-16:00…).

- Le meilleur signal n'est pas la première demi-heure mais le rendement « du reste de la journée » r_ROD (clôture de la veille → 30 minutes avant la clôture). Indices actions regroupés : pente 4,18 (×100), t 7,29, R² 2,45 %, R² hors échantillon 2,88 % ; pour la première demi-heure, R² hors échantillon −1,71 %.
- Stratégie sur indices actions : suivre le signe de r_ROD : 6,86 % par an, Sharpe 1,73, 55 % de réussite ; suivre r_ONFH (nuit + première demi-heure) : 4,21 %, Sharpe 1,07, 55 % ; ne trader que si r_ONFH et r_ROD ont le même signe : 5,47 %, Sharpe 1,60, 61 % ; toujours acheter : 0,44 %, Sharpe 0,11.
- **« Nous ne considérons pas les frais de transaction »** ; les auteurs disent que ce n'est peut-être pas exploitable par beaucoup d'investisseurs.
- Mécanisme : couverture des options. L'effet existe quand l'exposition gamma des teneurs de marché est négative et grandit avec elle (E6 : jours de gamma négatif, pente 6,63, t 4,78 ; jours de gamma positif, rien ; test fait seulement sur le S&P 500). L'effet se retourne les jours suivants.

**Li, Sakkas, Urquhart (S20).** 16 indices au comptant de pays développés, barres 1 minute, 4 oct. 2005 au 29 déc. 2017, en dollars. Hong Kong et Singapour sont exclus de l'étude.

| Pays (indice, heures locales) | Pente ×100 (t) | R² | R² hors échantillon | Stratégie : par an, Sharpe |
|---|---|---|---|---|
| Allemagne (DAX, 09:00-17:30) | 2,97 (3,25) | 0,78 % | −0,64 % | 4,105 %, 0,734 |
| Royaume-Uni (FTSE 100, 08:00-16:30) | 4,18 (3,61) | 1,44 % | −1,25 % | 2,605 %, 0,507 |
| France (CAC 40, 09:00-17:30) | 4,83 (4,87) | 1,94 % | −0,35 % | 5,149 %, 0,870 |
| Japon (Nikkei 225, 09:00-15:00) | 4,14 (4,07) | 2,97 % | −0,20 % | 4,416 %, 0,719 |
| Australie (ASX 200, 10:00-16:00) | 3,98 (4,05) | 2,31 % | +1,23 % | 2,971 %, 0,510 |
| États-Unis (S&P 500, 09:30-16:00) | 9,57 (3,45) | 3,41 % | −3,10 % | 6,567 %, 1,115 |

- Prédiction significative dans 12 marchés sur 16, mais l'effet est bien plus fort pendant la crise financière (Allemagne : pente 5,14 en crise, 1,63 hors crise ; États-Unis : 18,28 contre 4,28).
- Je n'ai trouvé aucune prise en compte des frais dans le texte lu.
- La première demi-heure américaine aide à prévoir la dernière demi-heure locale : Allemagne pente 2,99 (t 2,05), Royaume-Uni 2,58 (t 2,17), France 4,64 (t 3,09), avec un gain de R² très petit (0,17 %, 0,34 %, 0,65 %). Rien de significatif pour le Japon et l'Australie (signal de la veille).
- Selon les auteurs, l'effet est plus fort quand le marché est peu liquide et volatil. Il dépend aussi de la façon dont l'information de la première demi-heure arrive. Mesure : `ID = signe(r première demi-heure) × (% de minutes en baisse − % de minutes en hausse)` ; un ID petit veut dire un mouvement régulier, un ID grand un mouvement par à-coups. Rendement par groupe ID petit / moyen / grand (tableau 10, chiffres doublés par construction) : 4,21 / 3,75 / 1,15. Attention : le résumé de la version publiée écrit que l'effet est plus fort quand l'information est « discrete » (par à-coups), alors que le corps du texte lu et ce tableau montrent l'inverse (plus fort quand elle arrive de façon régulière). Le sens est donc à vérifier sur nos données.

**Rosa (S11, lecture partielle).** Future S&P 500 en 5 minutes, 1997-2020. La prévision de la dernière demi-heure par le rendement de nuit « disparaît hors échantillon », « probablement à cause de la fouille de données », mais par régimes : entre 2014 et 2020, l'état de forte prévisibilité n'apparaît que de mars à décembre 2020. Ne trader que si le rendement de nuit dépasse un seuil en valeur absolue augmente le taux de réussite et le gain par trade, avec moins de jours actifs.

**Tests récents.**

- S5 : sur ES et NQ, 2020-2026, les 8 versions de la règle de Gao perdent avant frais (ES −15,67 à −6,85 $ par trade ; NQ −14,31 à −1,66 $).
- S4 : sur QQQ 2021-2025, −4,8 % par an même sans frais.
- S24 : sur 1 085 séances du S&P 500 (14 avril 2022 au 20 août 2026), pente de r_ROD vers la dernière demi-heure : +0,006 (t +0,6) ; par année : +0,009, +0,002, −0,016, +0,016, −0,012. L'effet ne réapparaît que les jours où les teneurs de marché sont « courts en gamma » à 15:30 (pente +0,055, t +3,1), soit 15 % des séances, avec une mesure faite à partir de données d'options signées que nous n'avons pas.
- S14 : les jours de classifieur VVG positif, la dernière demi-heure va plutôt contre le mouvement d'ouverture (pente −0,0416, p = 0,016).

### 2.11 L'étude arXiv 2605.04004 (S1) : critères et conclusions exactes

**Données.** Micro future Nasdaq-100 (MNQ), contrat continu, 72 604 barres 5 minutes prix-volume, séance 09:30-16:00 New York, décembre 2021 à août 2025, 947 jours complets. Source NinjaTrader. Contrats trimestriels mis bout à bout sans ajustement. Tests de séance d'Asie sur les barres 20:00-02:00. Or (MGC) pour un test.

**Exécution.** Signal à la clôture de la barre, entrée à l'ouverture de la barre suivante. Frais : 2,0 points par aller-retour sur MNQ (4 $ par micro contrat : spread, frais, slippage), soit environ 0,8 à 1,8 pb selon le niveau de prix ; 0,50 point sur MGC.

**Validation en marche avant, fenêtre qui s'agrandit.** Entraînement 2022 → test 2023 ; 2022-2023 → 2024 ; 2022-2024 → 2025 (janvier à août, partiel).

**Les cinq critères, à passer tous en même temps.**

1. t de Student d'au moins 2,0 sur les rendements nets hors échantillon (test à un échantillon, bilatéral, hypothèse nulle : gain net moyen = 0).
2. Au moins 30 trades par période de test.
3. Rendement net positif après frais.
4. Même sens en 2023, 2024 et 2025 (2022 exclue car année d'entraînement).
5. Test de permutation « quand il s'applique ». Attention : le résumé du papier écrit p < 0,05, le tableau 3 écrit p < 0,001. Ce test n'est appliqué qu'aux signaux qui passent les quatre premiers ; aucun des 14 n'y est arrivé.

**Les 14 familles** (découpage du papier) : cassure de la plage d'ouverture (3 variantes), expansion en séance d'Asie, « prise de liquidité » en séance d'Asie, comblement du trou d'ouverture, continuation du trou d'ouverture, pic de volume, assèchement du volume, classifieur VVG (retournement, continuation, fondu de clôture), tendance les jours d'annonces, retour à la moyenne sur l'or.

**Conclusion : aucune ne passe les cinq critères.** Trois causes différentes :

- Onze familles ont un gain brut maximal de 0,07 à 1,50 point par trade, sous le plancher de frais de 2,0 points.
- Trois passent les frais mais échouent ailleurs :
  - Cassure d'ouverture à l'achat tenue 15 barres (75 minutes) : brut +4,82, net +2,82 points, t 0,88, 447 trades ; années +2,43 / +7,04 / +15,05. Échec : t trop bas.
  - Retournement les jours VVG : net +13,49, t 1,26, 35 trades ; années −11,45 / +8,35 / −22,76. Échec : t et instabilité.
  - Continuation du trou d'ouverture à la vente (vitesse de Kalman > 2,5 sur les 30 premières minutes en 1 minute) : brut +16,53, net +14,52, t 1,46, 35 trades (environ 12 par période) ; années +14,53 / −11,87 / +10,27. Échec : instabilité et trop peu de trades. C'est le « presque réussi » le plus crédible selon l'auteur.

**Détails utiles.**

| Signal | Trades | Net (points) | t net |
|---|---|---|---|
| Cassure d'ouverture (plage 09:30-09:55), achat, sortie barre +1 | 447 | −0,82 | −0,82 |
| Idem, vente, barre +1 | 428 | −3,45 | −3,16 |
| Idem, vente, barre +15 | 428 | −2,16 | −0,58 |
| Entrée sur repli après cassure | 83 | −4,44 | −1,27 (80,7 % de stops touchés à 20 points) |
| Expansion Asie (amplitude > 1,5 × moyenne 20 barres), barre +1 | 1 955 | −2,27 (brut −0,27) | −11,52 |
| Prise de liquidité Asie, contre le mouvement | 6 442 événements | −2,20 | −14,12 |
| Prise de liquidité Asie, avec le mouvement | idem | −1,80 | −13,24 |
| Comblement du trou, entrée 09:30 / 09:45 / 10:00 | 766 / 721 / 721 | −1,92 / −1,05 / −1,43 | −0,44 / −0,26 / −0,38 |
| Pic de volume, hausse / baisse | 2 122 / 2 412 | −1,92 / −2,45 | −2,21 / −3,08 |
| Assèchement du volume | 1 060 / 723 | −2,42 / −1,99 | −5,28 / −3,59 |
| Jours d'annonces (993 événements), à partir de la barre +6 | — | — | 0,14 à 0,69 |

- En séance d'Asie, le mouvement d'expansion est réel mais « entièrement consommé dans la barre de cassure » : +32,24 points en moyenne de l'ouverture de la barre à l'ouverture suivante, −0,17 point de la clôture de la barre à l'ouverture suivante. Un signal calculé à la clôture d'une barre arrive donc trop tard.
- Pas de dérive durable après les annonces une fois les premières barres exclues.
- « Plafond de gain brut » : sur des barres 5 minutes d'un contrat aussi liquide, le gain brut d'équilibre d'un motif visible par tous est d'environ 1 à 2 points, à peu près le coût du participant marginal. Ce plafond vaut pour les prévisions de direction à une barre faites avec des données publiques prix-volume, pas pour toutes les stratégies.

**Contrôles positifs** (pour montrer que le protocole ne rejette pas tout) :

- Signal « RTH Confluence » : régime détecté par mélange gaussien + probabilité de transition + volume ; entrée sur repli ; sortie à la barre 13 ; hors échantillon t 3,11, +11,82 points nets, 196 trades ; win rate 61,0 % sur l'échantillon de réglage. Limites dites par l'auteur : 53 combinaisons de réglages essayées avant, un modèle ajusté sur 2022 qui contamine une période, une référence calculée avec un léger regard sur le futur.
- Signal « London B » : régime sur barres 15 minutes de 03:00 à 08:30 New York, achat à la barre suivante, sortie après 60 minutes, stop 20 points ; hors échantillon 247 trades, +4,09 points nets, t 4,30, **win rate 61,54 %**. **Un retard d'une seule barre (15 minutes) fait passer le t de +4,30 à −2,78.** L'auteur ne sait pas dire si c'est un artefact de barre ou un vrai avantage inaccessible à une exécution normale ; il faudrait des ticks.
- Ces deux signaux tiennent leurs positions 60 à 75 minutes et utilisent une détection de régime, pas un motif de prix simple.

### 2.12 Cassure de la plage d'ouverture (ORB)

- S16 (future NQ 1 minute, 6 juin 2010 au 3 juil. 2026, règle figée à l'avance) : plage = plus haut et plus bas de 09:30 à 10:00 ; on saute le jour si la plage dépasse 0,85 % du prix ; achat à l'ouverture de la barre qui suit la première barre 5 minutes clôturant au-dessus du haut après 10:00 ; stop au bas de la plage ; objectif égal au risque ; sortie à 13:55 ; achat seulement ; un trade par séance. Net par contrat : 2010-2019 : −2,29 $ (win rate 48,7 %, 1 349 trades) ; **2020-2026 : +129,20 $ (intervalle +50 à +219 $, win rate 54,5 %, 765 trades)**. Gain moyen et perte moyenne presque égaux (+1 180 $ / −1 186 $) : l'avantage vient du win rate.
- Décomposition (S16) : les 741 jours où la cassure a eu lieu plus tard, acheter dès 10:00 rapportait +60,43 $ (66,9 % de gagnants) ; les 423 jours sans cassure, −101,05 $ (20,3 %). Entrer après la cassure rapporte +26,19 $. Phrase de l'auteur : le signal « ne prédit pas la journée, il confirme une journée déjà en cours ». Acheter à 10:00 sans condition (placebo) rapporte environ 0.
- Variantes qui échouent face à la règle figée (S16) : objectif plus court (0,5 fois le risque) et stop suiveur, tous deux moins bons (−10,58 $ et −10,53 $ par trade dans le registre de l'auteur) ; stop remonté au prix d'entrée ; sortie plus tôt ; vente en miroir (−7,39 $ par trade) ; **entrée sur repli : le plus haut win rate du registre (72 %) mais moins d'argent (+6 $ et +15 $, intervalles qui contiennent zéro ; gain d'environ 0,3 fois le risque pour un risque de 0,7)** ; plage de 5 minutes (facteur de profit 0,99) ; même règle sur ES après 2020 (−4 $ par trade) et sur bitcoin (négatif). 57 à 60 % des trades finissent à la sortie horaire et portent l'essentiel du gain. C'est l'un des 2 survivants sur 144 tests pré-enregistrés.
- S5 : la cassure de la première bougie 5 minutes (règle de Zarattini et Aziz) sur NQ reproduit le papier (24,3 % de gagnants, +0,107 R par trade brut), mais des directions tirées au hasard avec les mêmes sorties gagnent aussi (+18,66 $ par trade en médiane), et sans ses 10 meilleurs trades elle perd (−35 116 $). Les frais prennent environ 28 % du brut.
- S4 : la même règle sur QQQ : 4,9 % par an sans frais, −0,2 % à 1 pb par côté, −3,8 % par an avec levier 4 et −47 % de baisse maximale.
- S1 : voir 2.11 (t de 0,88 pour la meilleure variante).

### 2.13 Suivi du VWAP à la minute (S21)

Règle : sur QQQ en barres 1 minute, être acheteur quand le prix clôture au-dessus du VWAP de la séance, vendeur en dessous ; on change de côté à chaque franchissement ; rien n'est gardé la nuit. Du 2 janvier 2018 au 28 septembre 2023.

- Annoncé : 671 % (43 % par an), Sharpe 2,1, pire baisse 9,4 %. **21 967 trades, win rate 17 %, gain moyen 5,7 fois la perte moyenne.** Pire jour −5,1 % (« journée de retour à la moyenne avec de nombreux faux franchissements »).
- Frais comptés : 0,0005 $ par action, **aucun slippage**.
- Mon calcul à partir de ces chiffres : environ 15 trades par jour. C'est la seule règle de la famille qui fait « beaucoup de trades », mais avec le win rate le plus bas.
- S22 dit avoir vu sur son propre test VWAP la même chose que pour la zone de bruit : un petit motif avant frais qui disparaît presque après.
- Même tableau, en remplaçant le VWAP par une moyenne mobile simple : SMA9 : 107 067 trades, 30 % de gagnants, Sharpe 1,3 ; SMA20 : 69 847 trades, 25 %, Sharpe 0,5 ; SMA100 : 30 924 trades, 18 %, Sharpe 0,7 ; SMA200 : 22 005 trades, 16 %, Sharpe 0,9. Plus la règle trade souvent, plus le win rate monte un peu, mais le résultat ne suit pas.

### 2.14 Pourquoi l'effet existerait, et pourquoi il change

- Déséquilibre durable entre acheteurs et vendeurs sur une séance (S2) ; opérateurs lents qui réagissent en fin de journée et opérateurs informés actifs à l'ouverture et à la clôture (S9).
- Couverture des options et des ETF à levier : quand les teneurs de marché sont « courts en gamma », ils achètent ce qui monte et vendent ce qui baisse, ce qui prolonge le mouvement ; quand ils sont « longs en gamma », ils font l'inverse et freinent (S10, E6).
- Options à échéance le jour même : E8 et E9 (extraits) disent que le gamma net des teneurs de marché est positif en moyenne, qu'un gamma plus haut annonce moins de volatilité, plus de retournements et moins de momentum à l'horizon de 30 minutes à 2 heures. S19 y voit une cause possible de la panne sur le S&P, sans la tester.
- Ces mesures de gamma demandent des données d'options que le projet n'a pas. S2 propose un substitut simple : le RSI 5 jours.

### 2.15 IA et prévision à court terme sur indices

- S13 : sur 944 jours de MNQ en 5 minutes, prédire si la clôture sera au-dessus de l'ouverture de 10:30 + 10 points. 29 variables journalières et 30 variables de la première heure. Arbres boostés : 50,00 à 50,89 % de bonnes réponses ; LSTM : 50,59 % ; taux de base 51,80 % ; tests de permutation tous ratés (p = 0,135 ; 0,390 ; 0,515). L'importance des variables change d'une période à l'autre. L'auteur conclut que 944 jours d'un seul instrument en barres prix-volume ne suffisent pas, et suggère les ticks et l'entraînement sur plusieurs instruments.
- S25 : cinq modèles de fondation pour séries temporelles (plus Kronos) sur futures NQ et ES en 1 minute, horizons 5 à 120 minutes. Sur l'échantillon aveugle (janvier 2025 à mai 2026), **0 case sur 160 ne bat la prévision « pas de changement »** ; 0 sur 120 sur l'échantillon suivant. Changer la forme des entrées (rendements, rendements divisés par la volatilité, horloge de volume) change la taille des prévisions, pas leur justesse. Une régression simple fait aussi bien. Les modèles font des paris de direction de même taille sur du bruit. Pièges de mesure : la corrélation des niveaux de prix dépasse 0,9996 mais « pas de changement » fait mieux ; le classement des prévisions à l'intérieur d'une même journée récompense une règle triviale de retour à la moyenne (+0,35 à 30 minutes) même sur une marche au hasard. En revanche la **volatilité** à 5 minutes se prévoit : un modèle bat la référence HAR, mais une simple moyenne exponentielle des rendements au carré fait encore mieux. Coût de trading retenu par l'auteur : 0,85 point sur NQ, 0,75 sur ES.
- E4 (extrait) : un modèle appris sur la zone de bruit de SPY obtient une AUC de 0,518 en test, Sharpe 0,59, sans corrélation avec la règle (−0,03) ; il ne bat pas la règle.
- S14 : le classifieur VVG repère 40 jours sur 947 où le comportement est vraiment différent (77,6 % de retournement depuis le pic avant la clôture), mais aucune des 8 stratégies de direction ne passe ; l'auteur conseille de s'en servir pour prévoir la volatilité ou comme filtre de régime.
- S1 : les deux signaux qui passent utilisent des régimes et annoncent 61 % de win rate, mais avec beaucoup de réserves (2.11).

### 2.16 Écarts entre backtest et réel, et bugs avoués

- S15 (six défauts trouvés sur un système réel) : flux de données différent entre test et réel ; prix ajustés des dividendes en test mais pas en réel ; taille d'ordre qui dépasse une limite ; **heures UTC lues comme des heures de New York** (129 jours d'hiver, 30 % de l'échantillon, mal lus ou perdus) ; une donnée que le réel télécharge et que la simulation n'avait pas (entrée restée à zéro pendant 4 mois) ; un réglage « activé » dans la configuration mais non branché dans le code. Liste de 10 contrôles, dont : une seule fonction d'heure de bourse testée un jour d'hiver et un jour d'été ; rejouer les trades réels et comparer les prix ; toute entrée manquante doit faire du bruit.
- S22 : dans sa première version, 138 achats sur 2 131 étaient vendus au VWAP alors que le VWAP était **au-dessus** du prix au moment de l'achat : le test encaissait un gain à un prix où le marché n'était pas (13,5 pb de faux gain moyen ; 0,1 pb au vrai prix). Autre erreur : frais comptés une fois au lieu de deux. Effet : Sharpe de l'achat de 0,99 / 0,70 à 0,48 / 0,26.
- S4 : heures décalées, demi-journées laissées dans la moyenne de 14 jours, ré-entrée immédiate dans le même sens après un stop ; la correction fait passer le résultat 2026 de 10,9 % à 6,4 % par an.
- S3 : l'horodatage d'une bougie est-il son début ou sa fin ? Une erreur décale toutes les décisions d'une minute.
- S17 : un point de slippage sur les stops retire 22 % du gain.
- S27 (signaux journaliers, en marge) : croisement de moyennes, RSI, chandeliers, volume, calendrier : 4 familles réfutées, 2 indécises, aucune validée ; avec le levier des CFD européens (5 pour 1), le risque de liquidation forcée devient réel pour les règles de tendance (11,2 % par trimestre).

---

## 3) Hypothèses testables

### Conventions communes (à figer avant tout test)

- Données : barres 1 minute bid et ask (ou ticks agrégés). Prix de signal = milieu (bid + ask) / 2. Exécution à l'ouverture de la minute suivante, à l'ask pour acheter, au bid pour vendre (comme S3). Frais = le spread réel à cet instant.
- Heure : fuseau de la bourse au comptant de l'indice, heure d'été gérée par une seule fonction testée (S15).
- Séance des indices américains : 09:30-16:00 New York, soit 390 minutes. `O` = premier prix de 09:30. `C` = dernier prix de la séance précédente (16:00). Jours écourtés et incomplets exclus des moyennes (S3, S4, S22).
- `sigma(m)` = moyenne sur les `L` dernières séances de `| P(m) / O − 1 |`, pour la minute `m` après l'ouverture.
- `BH(m) = max(O, C) × (1 + VM × sigma(m))`, `BB(m) = min(O, C) × (1 − VM × sigma(m))`.
- `VWAP(m)` = moyenne de la séance du prix typique, pondérée par le volume de ticks (ou à poids égaux : S3 montre que cela change peu).
- `z(m) = (P(m) / O − 1) / sigma(m)` : écart à l'ouverture, en « mouvements normaux pour cette heure ».
- Mesures à rendre pour chaque hypothèse : trades par jour, win rate après spread, gain brut par trade en pb, rapport brut / coût, résultat par année, résultat sans les 10 meilleurs trades, comparaison avec des directions tirées au hasard gardant les mêmes instants et les mêmes sorties (S5, S23).
- Coût de test : « faible » = quelques heures de code sur barres 1 minute d'un indice ; « moyen » = ticks, plusieurs indices ou plusieurs séances ; « élevé » = données extérieures ou modèle lourd.

### H1 — Sortie de zone de bruit, règle d'origine, séance de New York

- Sources : S2 (règle), S8, S19, S26 (entrée confirmée par le VWAP), S3 (CFD bid/ask).
- Signal : aux minutes 30, 60, …, 360 après 09:30 (10:00 à 15:30), sur la clôture de la minute qui finit au point de contrôle. Achat si `P > BH` et `P > VWAP`. Vente si `P < BB` et `P < VWAP`.
- Sortie : au contrôle suivant, un achat est fermé si `P < max(BH, VWAP)`, une vente si `P > min(BB, VWAP)`. Tout est fermé à la clôture. Si le prix a déjà passé le stop à l'entrée, sortie au prochain prix réel, jamais au niveau du stop (bug de S22).
- Sens : achat et vente. Horizon : environ 110 minutes en moyenne. Heures : 10:00-16:00 New York.
- À balayer : `L` ∈ {5, 7, 10, 14, 20, 30, 60, 90} ; `VM` ∈ {0,7 ; 1,0 ; 1,3 ; 1,5 ; 1,6 ; 2,0} ; stop ∈ {borne opposée, borne, VWAP, borne + VWAP} ; avec ou sans confirmation VWAP à l'entrée ; VWAP en volume de ticks ou à poids égaux.
- Annoncé : SPY 2007-2024 Sharpe 1,33 avec levier jusqu'à 4, 1,8 trade par jour, 37 % de trades gagnants (S2). CFD : brut 2,52 pb (US500) et 4,52 pb (US100) par position, environ 210-220 positions par an, win rate 37-39 % (S3).
- Échecs connus : frais (2.6) ; panne du S&P depuis 2025 (2.3) ; avis partagés sur le Nasdaq (2.4) ; à plat de 2010 à 2017 sur les futures (S18, S22) ; baisses maximales de 23 à 47 % avec le levier (S3).
- Coût de test : faible.
- Gain attendu : faible pour le score ScalpIA (moins de 2 trades par jour, win rate sous 45 %) ; moyen comme occasion « jour de tendance » sur le Nasdaq si le demi-spread réel est nettement sous 1 pb.

### H2 — Même règle, contrôle plus fréquent et ré-entrées : peut-on faire plus de trades ?

- Sources : S2 (les demi-heures servent à éviter le sur-trading), S23 (30 minutes bat 15 et 60 sur le développement), S17 (version 1 minute citée par l'auteur), E3 (les trades de moins de 30 minutes perdent environ 20 points en moyenne ; le 2e trade du jour et la ré-entrée après stop gagnent ; limiter à 2 trades par jour aurait coûté 596 points), S8 (filtre de persistance et plafond de trades rejetés), S4 (ré-entrée dans la même minute = bug).
- Signal : H1 avec un contrôle toutes les 1, 5, 15, 30 ou 60 minutes. Mesurer à part le 1er, le 2e, le 3e trade du jour et les ré-entrées dans le même sens après un stop (toujours à un contrôle ultérieur).
- Sens, sortie, heures : comme H1.
- Annoncé : pas de chiffre commun ; les sources suggèrent que plus de contrôles donnent plus de trades mais moins de gain par trade.
- Échecs connus : chaque trade de plus paie un spread ; les trades courts perdent (E3) ; le mouvement est souvent fini quand la barre de cassure se ferme (S1).
- Coût de test : faible. Gain attendu : faible (peu de chances que le brut par trade dépasse plusieurs fois le spread), mais le test répond directement à la demande « plus de trades ».

### H3 — La zone de bruit comme état continu, pas seulement comme déclencheur

- Sources : S2 (dedans = pas de tendance exploitable), S16 (la cassure « confirme une journée déjà en cours » : acheter à 10:00 gagne 66,9 % des jours où la cassure a lieu ensuite et 20,3 % des autres jours ; entrer après la cassure ne garde que +26 $ sur +60 $), S1 (mouvement consommé dans la barre de cassure).
- Mesure : à chaque minute, classer l'instant selon `z(m)` (tranches de 0,5 de −3 à +3), le côté du VWAP, la tranche horaire, et s'il y a déjà eu une sortie de zone ce jour. Pour chaque case, mesurer le rendement des `k` minutes suivantes (`k` ∈ {5, 15, 30, 60}) dans le sens de `z` : moyenne en pb, fréquence du bon signe, moyenne divisée par le spread.
- Hypothèses précises : (a) pour `|z| < 1` la moyenne est nulle ; (b) pour `|z| > 1` avec le prix du même côté du VWAP, la moyenne est positive dans le sens de `z` aux horizons de 30 à 60 minutes ; (c) aux horizons de 5 minutes juste après la sortie, elle est nulle ou négative.
- Usage : variable d'état pour le modèle d'IA et condition pour d'autres occasions (par exemple n'accepter des scalps d'achat que si la journée est déjà sortie par le haut).
- Coût de test : faible. Gain attendu : moyen, comme contexte : c'est la seule partie de la famille qui peut servir à beaucoup de trades.

### H4 — Entrée sur repli dans le sens de la cassure (la variante « win rate élevé »)

- Sources : S16 (repli : 72 % de gagnants, +6 $ et +15 $ seulement, gain 0,3 pour un risque 0,7), S8 (91 % des pertes : cassure, repli à travers le stop, puis reprise ; remonter le stop au prix d'entrée et verrouiller les gains sont rejetés), S1 (repli après cassure d'ouverture : −4,44 points, 80,7 % de stops touchés à 20 points ; mais le contrôle positif « RTH Confluence » entre lui aussi sur repli).
- Signal : après une sortie de zone validée dans le sens `d` à un contrôle, attendre un retour du prix d'une fraction `q` ∈ {25 %, 50 %, 75 %, 100 %} du chemin entre le prix de cassure et `max(BH, VWAP)` (ou `min(BB, VWAP)`). Entrée dans le sens `d` par ordre limite, compté comme exécuté seulement si le prix le dépasse (REGLES §6).
- Sortie : objectif = retour au prix de cassure, ou une fraction ; stop à `s × sigma(m)` de l'autre côté de la borne, `s` ∈ {0,25 ; 0,5 ; 1,0} ; durée maximale ∈ {5, 15, 30, 60 minutes}.
- Sens : celui de la cassure. Heures : 10:00-15:30 New York.
- Annoncé : win rate élevé mais gain moyen proche de zéro (S16).
- Échecs connus : gain petit devant la perte ; un stop serré est touché 4 fois sur 5 (S1).
- Coût de test : moyen (il faut les ticks pour l'ordre limite et le stop). Gain attendu : faible à moyen ; c'est le test direct du piège « win rate élevé, gain nul ».

### H5 — Traiter l'achat et la vente différemment

- Sources : 2.8 ; réglage de S8 (VM 1,3 à l'achat, 1,6 à la vente, taille de vente 0,75) ; S5 et S16 (achat seul).
- Signal : H1 avec `VM_achat` ∈ {1,0 ; 1,3} et `VM_vente` ∈ {1,0 ; 1,3 ; 1,6 ; 2,0} ; variantes achat seul et vente seule.
- Annoncé : Sharpe qui monte par étapes de 0,994 à 1,314 avec la bande et la taille asymétriques (S8) ; achat seul meilleur par trade sur NQ (S5).
- Échecs connus : sur l'US500 depuis la publication, c'est l'achat qui perd et la vente qui gagne (S3) ; sur NQ, S22 trouve l'inverse sur 2018-2026. L'asymétrie n'est donc pas stable.
- Coût de test : faible. Gain attendu : faible.

### H6 — Tranches horaires dans la séance

- Sources : S2 (Q18), S3.
- Signal : H1 ou H3 par tranche : 10:00-12:00, 12:00-13:30, 13:30-14:00, 14:00-15:30, 15:30-16:00 (New York). Hypothèse : gain nul entre 12:00 et 13:30, meilleur le matin et après 14:00.
- Annoncé : tranches 12:00-13:30 à −0,12 pb (US500) et +0,21 pb (US100) contre +0,96 et +1,51 pb ailleurs (S3).
- Échecs connus : l'auteur de S3 dit lui-même que c'est du découpage après coup, plus faible sur l'US100 (t −0,81 et −1,01).
- Coût de test : faible. Gain attendu : faible comme filtre, moyen comme variable « heure » donnée à l'IA.

### H7 — Dernière demi-heure : suivre le sens de la journée

- Sources : S9, S10, S11 ; tests récents S5, S4, S24.
- Signal à 15:30 New York : (a) signe de `r_ROD = P(15:30) / C − 1` ; (b) signe de `r1 = P(10:00) / C − 1` ; (c) ne trader que si `r1` et `r12 = P(15:30) / P(15:00) − 1` ont le même signe ; (d) ne trader que si `|r de nuit|` ou `|r_ROD|` dépasse un seuil (quantiles 50 %, 70 %, 90 %).
- Sens : celui du signal. Sortie : à la clôture (16:00), sans stop dans les sources (un stop réel est obligatoire dans le projet). Horizon : 30 minutes. Un trade par jour au plus.
- Annoncé : 54,37 % de réussite pour (b), **77,05 %** pour (c) sur SPY 1993-2013 (S9) ; 55 % et Sharpe 1,73 sans frais pour (a) sur les futures d'indices (S10) ; le seuil (d) augmente la réussite (S11).
- Échecs connus : perd avant frais sur ES et NQ en 2020-2026 (S5), sur QQQ en 2021-2025 (S4) ; pente nulle chaque année 2022-2026 sur le S&P (S24) ; surtout présent en crise et les jours de gamma négatif (S9, S10, S24).
- Coût de test : faible. Gain attendu : faible ; à tester parce que c'est bon marché et que la variante (c) est celle qui affiche le plus haut win rate de toute la famille.

### H8 — Autres indices, à leur propre séance, et signal venu des États-Unis

- Sources : S20, S10, S5.
- Signal : (a) H7 sur GER40 (séance 09:00-17:30), UK100 (08:00-16:30), FRA40 (09:00-17:30), JP225 (09:00-15:00), AUS200 (10:00-16:00), heures locales de S20 ; (b) pour les indices européens, ajouter le signe de la première demi-heure américaine du même jour ; (c) H1 sur ces indices avec leur propre ouverture et clôture au comptant.
- Annoncé : sans frais, 2005-2017 : 4,1 % par an (Sharpe 0,73) pour l'Allemagne, 2,6 % (0,51) pour le Royaume-Uni, 5,1 % (0,87) pour la France, 4,4 % (0,72) pour le Japon, 3,0 % (0,51) pour l'Australie (S20).
- Échecs connus : R² hors échantillon négatif pour l'Allemagne, le Royaume-Uni, la France et le Japon (S20) ; effet concentré dans la crise ; aucun frais compté ; la zone de bruit appliquée aux séances de Londres et d'Asie perd sur les futures américains (S5) ; aucun test de la zone de bruit trouvé sur ces indices.
- Coût de test : moyen (plusieurs indices et fuseaux). Gain attendu : faible.

### H9 — Cassure de la plage d'ouverture de 30 minutes, achat seulement

- Source : S16 ; contre-exemples S1, S5, S4.
- Signal : plage = plus haut et plus bas de 09:30 à 10:00 New York. Pas de trade si (haut − bas) / prix à 10:00 dépasse 0,85 %. Achat à l'ouverture de la barre qui suit la première barre 5 minutes clôturant au-dessus du haut, après 10:00.
- Sortie : stop au bas de la plage, objectif égal au risque, sinon sortie à 13:55. Un trade par séance.
- À balayer avec prudence : plage ∈ {5, 15, 30 minutes}, filtre de largeur ∈ {0,6 % ; 0,85 % ; 1,1 %}, heure de sortie.
- Annoncé : NQ 2020-2026 : +129,20 $ par trade, win rate 54,5 %, 765 trades ; 2010-2019 : −2,29 $ (S16).
- Échecs connus : nul avant 2020 ; nul sur ES ; miroir à la vente perdant ; sur MNQ 2023-2025 la variante proche a un t de 0,88 (S1) ; la version 5 minutes ne bat pas des directions au hasard (S5) ; pas de test hors échantillon chez S16.
- Coût de test : faible. Gain attendu : faible pour le score (un trade par jour), mais c'est le seul signal de la famille avec un win rate au-dessus de 50 % et un gain net documenté sur le Nasdaq récent.

### H10 — Suivi du VWAP à la minute (beaucoup de trades)

- Source : S21 ; réserve de S22.
- Signal : à chaque clôture de barre 1 minute à partir de 09:31, acheteur si `P > VWAP`, vendeur si `P < VWAP` ; retournement à chaque franchissement ; fermé à la clôture.
- À balayer : bande morte autour du VWAP ∈ {0 ; 0,25 ; 0,5 ; 1} × spread ; délai de confirmation ∈ {1, 3, 5 minutes}.
- Annoncé : QQQ 2018-2023 : Sharpe 2,1, 21 967 trades, win rate 17 %, gain / perte 5,7 ; commission minime, aucun slippage (S21).
- Échecs connus : aucun spread compté dans la source ; le pire jour est une journée de va-et-vient autour du VWAP ; win rate très bas.
- Coût de test : faible. Gain attendu : faible (environ 15 spreads payés par jour pour 17 % de gagnants), mais la distance au VWAP reste une variable utile.

### H11 — Régime du jour connu avant l'ouverture

- Sources : S2 (tableau 5, VIX, RSI, jour de la semaine), S14 (VVG), S9 (volatilité et volume de la première demi-heure, jours de nouvelles), S19 (régime).
- Signal : conditionner H1 ou H3 par : veille en NR4 ou NR7 (plus petite amplitude des 4 ou 7 derniers jours), triangle, lendemain de journée de tendance, RSI 5 jours de la veille, niveau de volatilité, jour de la semaine, volatilité et volume de ticks des 30 premières minutes (tiers), jour d'annonce, jour VVG (les trois mesures au-dessus de leur 66,7e centile : `|P(09:55) − O| / O`, `|O − C| / C`, volume de la première barre en écart-type sur 20 jours).
- Annoncé : 22 pb par jour après un NR4 contre 12 en moyenne ; pente RSI −3,25 ; Sharpe 3,5 quand le VIX dépasse 40 (S2) ; 14,73 % par an dans le tiers de forte volatilité contre 0,54 % dans le tiers calme (S9).
- Échecs connus : filtres trouvés sur le même échantillon que la règle ; S8 rejette la taille selon le VIX ; les jours VVG changent de comportement d'une année à l'autre (S14) ; S27 rappelle que le RSI seul est réfuté comme signal.
- Coût de test : faible. Gain attendu : moyen comme variables de contexte, faible comme filtres.

### H12 — Volume relatif comme poids, pas comme filtre

- Source : S8.
- Signal : `VR = volume de ticks cumulé depuis l'ouverture jusqu'au contrôle / moyenne sur 14 jours du même cumul`. Poids du trade = VR borné entre 0,5 et 1,5.
- Annoncé : améliore les quatre fenêtres de validation de S8 ; le filtre binaire (trader seulement si VR dépasse un seuil) est rejeté.
- Échecs connus : S8 utilise le vrai volume de SPY ; avec un CFD on n'a que le volume de ticks (S3 montre que le VWAP en souffre peu, mais rien n'est dit sur ce ratio) ; les pics de volume seuls ne prédisent rien (S1).
- Coût de test : faible. Gain attendu : faible à moyen, comme variable.

### H13 — Le profil `sigma(m)` pour régler objectifs, stops et « porte de coût »

- Sources : S2 (`sigma(m)` = mouvement normal à cette heure), S5 (rapport brut / coût), S1 (plancher de frais), S25 (la volatilité à 5 minutes se prévoit, la direction non), S14 (classifieur utile pour la volatilité).
- Signal : mouvement attendu sur les `k` prochaines minutes = fonction de `sigma(m + k) − sigma(m)` et d'une moyenne exponentielle des rendements 1 minute au carré (coefficient 0,05 dans S25). Porte : n'accepter une occasion que si mouvement attendu / spread dépasse un seuil `R` à balayer.
- Annoncé : seul le cas où le brut vaut environ 10 fois le coût passe (NQ) ; à 1,8 fois, échec (ES) (S5) ; à 1,66 fois (3,31 pb contre 2 pb), échec (S22).
- Échecs connus : une prévision de volatilité ne donne pas la direction.
- Coût de test : faible. Gain attendu : moyen (réduit les trades perdants par les frais, sert à toutes les occasions).

### H14 — Modèle d'IA de probabilité de gain sur ces occasions

- Sources : E4, S13, S25, S1.
- Signal : pour chaque occasion des H1 à H10, apprendre la probabilité de gagner après spread avec les variables de la section 5, en marche avant, sur plusieurs indices à la fois.
- Annoncé : AUC 0,518 pour un modèle sur la zone de bruit de SPY (E4) ; 50 à 51 % sur MNQ (S13) ; 0 sur 160 pour les modèles de fondation (S25) ; 61 % de win rate pour deux signaux à régimes, avec de fortes réserves (S1).
- Échecs connus : trop peu de jours pour un seul instrument ; variables instables ; mesures trompeuses (S25).
- Coût de test : élevé. Gain attendu : faible si l'on ne donne au modèle que prix et volume en barres ; à juger avec ce que les sources n'ont pas testé (spread, activité des ticks, plusieurs indices).

### Ordre de test conseillé

1. H3 et H13 d'abord : peu chers, et utiles à toutes les autres occasions.
2. H1 sur NAS100 et US500 avec le vrai spread, pour vérifier que nos données redonnent les chiffres de S3.
3. H2, H4, H9 pour voir si l'on peut gagner des trades ou du win rate sans perdre le gain.
4. H7, H8, H10, H5, H6, H11, H12 : bon marché, attente faible.
5. H14 seulement quand les variables et les juges sont figés.

---

## 4) Échecs et pièges documentés

1. **Frais sous-estimés.** Le papier compte 0,18 pb par côté ; les praticiens 0,5 à 1 pb. À 1 pb par côté l'US500 ne fait plus que +1,9 % par an ; à 3 pb par côté QQQ perd ; à 2 pb par côté l'achat sur NQ perd (S3, S4, S22).
2. **Panne hors échantillon sur le S&P 500 depuis 2025**, vue par cinq tests indépendants (S19, S8, S6, S3, S23) et par E1.
3. **Un backtest parfait peut échouer.** S23 : 108 réglages gagnants sur 108 (54 sur le micro Nasdaq, 54 sur le micro S&P), contrôles de direction propres, p de sélection multiple à 0,005, puis perte sur 20 mois de données neuves.
4. **Dépendance à la période.** Futures S&P et Nasdaq à plat de 2010 à 2017 (S18, S22, E1) ; ventes rentables seulement grâce à deux années (S22) ; années 2016 et 2017 négatives dans le papier lui-même (S2).
5. **Win rate bas par construction.** 37 % par trade (S2), 37,0 et 38,9 % (S3), 24,2 % sans confirmation VWAP et avec gros frais (S26), 17 % pour le suivi du VWAP (S21). Le gain vient de quelques grands jours : E3 affirme que sans les 5 meilleurs trades de chaque année, chaque période testée est négative.
6. **Win rate haut ne veut pas dire gain.** Repli après cassure : 72 % de gagnants pour presque rien (S16). Gao : 77 % de réussite sur 1993-2013, perdant avant frais en 2020-2026 (S9, S5).
7. **Peu de trades.** Moins d'une position par jour sur CFD (S3), 1,8 dans le papier (S2).
8. **Hors séance de New York, échec.** Asie et Londres perdent sur ES et NQ (S5).
9. **Autres marchés.** Échec sur l'or et le bitcoin (S5) ; perdant sur le micro Russell et mitigé à négatif sur le Dow (S23, E5) ; plus faible sur les petites valeurs (S8) ; échec sur la plupart des actions (S18).
10. **Règle de Gao morte dans les données récentes** (S5, S4, S24, S11).
11. **Signaux simples prix-volume en 5 minutes** : 11 familles sur 14 sous le plancher de frais, 0 sur 14 validée (S1).
12. **Arriver une barre trop tard change le signe.** Mouvement consommé dans la barre de cassure ; un retard de 15 minutes fait passer un t de +4,30 à −2,78 (S1).
13. **Directions au hasard qui gagnent aussi.** La cassure de la première bougie 5 minutes ne bat pas son contrôle et perd sans ses 10 meilleurs trades (S5). Il faut toujours un contrôle gardant les mêmes instants et les mêmes sorties.
14. **Optimisation et re-réglage.** Probabilité de sur-ajustement de 38,5 à 40,9 % (S8) ; re-choisir le réglage chaque trimestre détruit la valeur (S6) ; 2 700 réglages optimisés ont échoué (S4) ; Sharpe supérieur à 3 annoncé après optimisation totale et non confirmé (S12, S6, E7).
15. **« Améliorations » qui échouent** (S8, S16) : filtre de persistance, stop remonté au prix d'entrée, verrouillage des gains, plafond de pertes par jour ou par trade, plafond de trades, filtre binaire de volume, taille selon le VIX, stop suiveur et objectif plus court sur la cassure d'ouverture.
16. **Bugs qui fabriquent du gain** : vente au VWAP à un prix que le marché n'avait pas (S22) ; frais comptés une seule fois (S22) ; heures décalées, demi-journées dans la moyenne, ré-entrée immédiate (S4) ; horodatage début ou fin de bougie (S3) ; heures UTC lues comme heures de New York (S15).
17. **Levier.** La version vedette utilise jusqu'à 4 fois le capital ; baisses maximales de 23,5 à 46,8 % sur CFD (S3) ; −47 % pour la cassure d'ouverture avec levier 4 (S4).
18. **IA sur prix et volume seuls** : environ 50 % de bonnes directions (S13, S25) ; un modèle par-dessus la règle ne la bat pas (E4) ; mesures qui donnent l'illusion d'un talent (S25).
19. **Slippage sur les stops** : un point de slippage retire 22 % du gain sur NQ (S17) ; les sources supposent souvent un stop exécuté au prix exact (S1).
20. **Conflits d'intérêt et sources faibles.** Les auteurs de S2 et S21 exploitent ou enseignent ces règles ; S26, S24, S4 sont des sites commerciaux ; les extraits E1 à E9 n'ont pas été lus en entier.

---

## 5) Variables utiles pour le modèle d'IA (features)

Toutes se calculent sur des barres 1 minute bid/ask sans regarder le futur.

**Zone de bruit**

1. `z(m)` : écart à l'ouverture divisé par `sigma(m)` (S2).
2. Distance en pb à la borne haute et à la borne basse ; indicateur « hors zone par le haut / par le bas / dedans » (S2).
3. `sigma(m)` en pb, et `sigma(m)` divisé par le spread du moment (S2, S5).
4. Trou d'ouverture `O / C − 1`, signe et taille (S2, S14).
5. Côté du VWAP et distance au VWAP en pb (S2, S21).
6. Quel niveau sert de stop : la borne ou le VWAP (S8).
7. Minutes depuis la première sortie de zone du jour, sens de cette sortie, nombre de sorties et de stops déjà subis ce jour (S8, S16, E3).
8. Largeur de la plage d'ouverture de 30 minutes en % du prix ; plage déjà cassée ou non (S16).

**Momentum de séance**

9. `r1` (clôture de la veille → 10:00), `r_ROD` (clôture de la veille → instant présent), rendement de la demi-heure précédente, accord des signes (S9, S10).
10. Rendement de nuit en valeur absolue (S11).
11. Régularité du mouvement d'ouverture : `ID = signe(r) × (% de minutes en baisse − % de minutes en hausse)` sur les 30 premières minutes (S20).
12. Pour un indice européen : rendement de la première demi-heure américaine du jour (S20).

**Volatilité et activité**

13. Volatilité réalisée et volume de ticks des 30 premières minutes, en rang par rapport aux jours passés (S9, S14).
14. Volatilité journalière sur 14 jours (S2).
15. Moyenne exponentielle des rendements 1 minute au carré (S25).
16. Volume relatif cumulé `VR` (S8).
17. Nombre de ticks par minute, comme substitut du volume (S3).

**Régime du jour**

18. Veille en NR4, NR7, « inside day », « outside day », triangle, lendemain de journée de tendance (S2).
19. RSI 5 jours à la clôture précédente (S2).
20. Niveau de volatilité implicite à l'ouverture, si une série est disponible (S2).
21. Jour de la semaine ; jour d'annonce importante (S2, S9, S1).
22. Indicateur de jour VVG (S14).

**Heure et coût**

23. Minute de la séance et tranche horaire (S2, S3).
24. Spread en pb à l'instant, et son rang par rapport à l'heure passée (S3, S5).
25. Mouvement attendu divisé par le spread (H13).

**Surveillance, pas prédiction**

26. Résultat glissant de la règle de zone de bruit sur 12 mois, pour repérer une panne (S19) ; S8 montre que parier sur la série gagnante de la règle échoue.

Mises en garde tirées des sources : comparer toujours à « pas de changement » et à des directions au hasard (S25, S5) ; entraîner sur plusieurs instruments, car un seul ne suffit pas (S13) ; ne pas se fier à l'importance des variables d'une seule période (S13) ; la volatilité se prévoit mieux que la direction (S25, S14).

---

## 6) Pistes non trouvées ou non vérifiées

- **Zone de bruit sur GER40, UK100, FRA40, EUSTX50, JP225, HK50, AUS200** : aucun test sérieux trouvé, malgré deux recherches dédiées (en anglais et en allemand). Seul indice : la règle perd pendant les séances de Londres et d'Asie sur les futures américains (S5), et S2 annonce des Sharpe de 0,16 à 1,09 pour 8 indices non nommés.
- **Spreads de Fusion Markets** : non vérifiés ici. Tous les seuils de frais viennent de Dukascopy (S3) ou des futures.
- **Résultats en argent réel** : aucun relevé de compte réel trouvé. S2 ne publie qu'une mesure de slippage ; S5 et S23 annoncent des tests en avant sans résultat lu.
- **Lectures partielles** : S10, S11, S16, S20, S21, S25 ; S12 et S17 en résumé seul ; l'article complet de FirmTape (S24) ; le dépôt VigorTas cité par S26 ; le papier d'ouverture de Zarattini et Aziz sur la cassure 5 minutes, connu seulement par ses réplications (S5, S4).
- **Options à échéance le jour même et gamma** : seulement des extraits (E8, E9). Pas de mesure gamma utilisable avec nos données.
- **Volume de ticks d'un CFD** comme substitut du volume réel : seul S3 en parle, et seulement pour le VWAP.
- **Quelle « ouverture » prendre pour un CFD coté presque 24 heures** : les sources prennent l'ouverture du marché au comptant. Aucune ne teste une autre ancre.
- **Coupe du S&P entre « avant » et « après » 2025** : les sources proposent des causes, aucune ne les prouve.
- **Incohérence dans S1** sur le seuil du test de permutation (0,05 ou 0,001) : sans effet sur la conclusion, puisque aucun des 14 signaux n'a atteint ce test.
- **Désaccord entre sources sur le Nasdaq après 2024** (S3, S5, S17 contre S22, S23) : non résolu par la lecture. À trancher par nos mesures.
