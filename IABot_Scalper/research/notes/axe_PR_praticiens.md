# Axe PR — Praticiens et podcasts (lus via transcriptions)

> Projet : Expert Advisor MetaTrader 5 de scalping / trading intrajournalier pour un particulier, compte CFD ECN (type IC Markets Raw : spread brut + commission).
> Rédigé le 2026-12-12 par le sous-agent de recherche de l'axe « praticiens ».
>
> **Règles suivies.**
> - Ne sont citées que les **30 sources ouvertes et lues dans cette session** (PR-01 à PR-30).
> - Aucune vidéo n'a été regardée. Les 4 podcasts retenus ont été lus via leur transcription écrite.
> - Les chiffres sont recopiés avec leur unité, leur période et leurs conditions.
> - Mes propres calculs sont signalés **[calcul perso]** ; mes déductions non sourcées, **[inférence]**.
>
> **Ce fichier remplace une version antérieure** écrite par une autre session (35 sources annoncées). Les pistes de cette version que je n'ai pas relues ici ne sont pas citées (voir annexe B).
>
> **Échelle de lecture.**
> - integral : page ou PDF lu en entier.
> - transcription_lue : transcription écrite d'un podcast lue.
> - resume_abstract : seul le résumé public était accessible (contenu payant).
>
> **Échelle de fiabilité.**
> - A : documentation officielle ou revue à comité de lecture.
> - B : working paper sérieux, livre de praticien reconnu.
> - C : blog ou forum sérieux, retour d'expérience détaillé.
> - D : marketing ou affirmations invérifiables.

---

## 0. Synthèse en 12 points

1. **Sous 30 minutes, avec des ordres au marché, les coûts sont tout le résultat.** C'est la conclusion la mieux étayée de cet axe ; six sources indépendantes convergent :
   - Schuch (PR-22), sur 9 marchés FTMO en M1/M5 de 2020 à oct. 2026 : scalps de −0,2 à −2,0 bp par trade hors échantillon, environ 0 avant coûts, « The spread was the whole result » ;
   - Carver (PR-07, PR-08), Robot Wealth (PR-17), Davey (PR-20) et Baraja (PR-23) vont dans le même sens.
2. **La meilleure piste intrajournalière documentée est le momentum « Noise Area » + VWAP sur indices US** (Concretum, PR-01) :
   - SPY, mai 2007–avr. 2024 : Sharpe 1,33 net de coûts, CAGR 19,6 %, MDD 25 % ;
   - future S&P 500 : Sharpe 1,32 ; Nasdaq : 1,23 ;
   - mais le premier exercice post-publication est plat : 2025, janvier–août, +1,0 %.
3. **L'ORB n'est spectaculaire que sur des actions « in play » et sans glissement modélisé** (PR-02 : Sharpe 2,81). Ailleurs :
   - indices et ETF : l'avantage est faible ou effacé par les coûts (PR-03, PR-22) ;
   - Nasdaq-100 : échec hors échantillon (PR-06, Sharpe −0,33 en 2015–2019, Sharpe déflaté 0,83 sous le seuil de 0,95).
4. **Le modèle de remplissage peut inverser le signe d'un backtest.** Trois exemples :
   - TP ou SL servi en premier dans la même barre : Sharpe ≈ +8 contre −9 (PR-07, commentaire d'un lecteur) ;
   - stop rempli au prix suivant au lieu du niveau : Sharpe de +28,9 à −120 (PR-07) ;
   - données minute contre données seconde : glissement 0,16 R contre 0,04 R (PR-06).
5. **Choisir le meilleur réglage en échantillon revient à jouer à pile ou face :**
   - meilleur réglage positif hors échantillon seulement 49 % du temps (PR-22) ;
   - meilleure variante en échantillon classée 925e sur 1 000 hors échantillon (PR-21).
6. **Une référence (baseline) est indispensable :** autres heures d'entrée, entrée aléatoire, direction aléatoire. Elle a démasqué :
   - les entrées SMC (PR-22) ;
   - un modèle de scalping de l'or (PR-23) ;
   - l'ORB du Nasdaq (PR-06) ;
   - l'achat de repli de type RSI(2) (PR-22).
7. **Sur l'or, la seule règle survivante d'un tournoi de 49 000 backtests est un achat de 9 heures à 18:00, heure de New York** (PR-22) :
   - +2,74 bp par nuit après coûts et swap, t 2,86 (2011–oct. 2026) ;
   - effet récent : nul de 2012 à 2018 ;
   - c'est un trade de nuit tenu 9 h, pas du scalping.
8. **Les stratégies vieillissent, et vite :**
   - buy-on-gap de Chan : APR 19 % puis −6 % (PR-16) ;
   - RSI(2) de Connors sur le S&P 500 : CAR/MDD 0,60 puis 0,10 après 2008 (PR-28) ;
   - système « golf » de Raschke cassé par les gaps en 1997 (PR-11).
9. **Un taux de gain élevé ne garantit rien :**
   - 2 à 4 ticks gagnés 85 % du temps, « Are you going to make a living off that? Probably not » (PR-11) ;
   - fade de cassure à 63,1 % de gains, mais −0,051 R par trade (PR-22) ;
   - quelques trades font l'essentiel : 10 % des trades donnent 60 % des profits (PR-11) ; les 10 meilleurs trades font 66 % du profit (PR-06).
10. **Détection de régime et ML : gains modestes et fragiles.**
    - HMM sur XAUUSD H1 : PF 1,73 contre 1,48 sur 2024, mais PF 1,10 en walk-forward 2004–2025 ; l'auteur admet qu'un simple filtre de volatilité ferait peut-être aussi bien (PR-24).
    - Plus prometteurs : les conditionnements simples (NR4, VIX, RSI(5) de la veille) sur la stratégie Noise Area (PR-01, PR-04).
11. **L'exécution compte :**
    - ne pas envoyer l'ordre pile à l'ouverture de la bougie ; délai suggéré de 5 s en FX, 1–2 s sur indices (PR-29) ;
    - spread de l'or plus que doublé autour du rollover (PR-22) ;
    - fractionner un lot minimal double le risque (PR-29, PR-30).
12. **Horizons (Safari & Schmidhuber, relus par Carver, PR-08 et PR-10) :**
    - retour à la moyenne de 2 à 30 min, maximum vers 4–8 min, exploitable seulement avec des ordres limites passifs ;
    - tendance de 1 h à environ 2 ans, de moins en moins efficace quand l'horizon raccourcit ;
    - Carver : « One hour to several days: Nothing ».

---

## 1. Inventaire des sources

| ID | Catégorie | Note | Lecture | Titre (abrégé) | Auteur | Date | URL |
|---|---|---|---|---|---|---|---|
| PR-01 | praticien | B | integral | Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY) | C. Zarattini, A. Aziz, A. Barbon (Concretum) | 2024-05-10 (version lue 2025-09-22) | https://concretumgroup.com/beat-the-market-an-effective-intraday-momentum-strategy-for-sp500-etf-spy/ (PDF : https://concretumgroup.com/wp-content/uploads/2026/02/Beat-the-Market.pdf) |
| PR-02 | praticien | B | integral | A Profitable Day Trading Strategy For The U.S. Equity Market (SSRN 4729284) | C. Zarattini, A. Barbon, A. Aziz | 2024-02-16 | https://www.alexandria.unisg.ch/server/api/core/bitstreams/3c2989c4-688d-4d78-8a71-f02690990d51/content |
| PR-03 | praticien | C | resume_abstract | Improving the Opening Range Breakout Strategy on SPY | Pagani (Concretum) | 2026-07-08 | https://concretumgroup.com/improving-the-opening-range-breakout-strategy-on-spy/ |
| PR-04 | praticien | C | resume_abstract | Can VIX Improve Intraday Trend Following? | Pagani (Concretum) | 2026-07-22 | https://concretumgroup.com/can-vix-improve-intraday-trend-following/ |
| PR-05 | praticien | C | integral | Opening Range Breakout for Stocks in Play (QuantConnect Research) | Derek Melchin | 2024-12-13 | https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/ |
| PR-06 | retour_experience | C | integral | Opening range breakout on Nasdaq-100 futures: pre-registered, replicated with real orders, failed out-of-sample (forum QuantConnect) | Ludwig J. Marx | 2026-11-22 | https://www.quantconnect.com/forum/discussion/21814/opening-range-breakout-on-nasdaq-100-futures-pre-registered-replicated-with-real-orders-failed-out-of-sample/ |
| PR-07 | praticien | C | integral | Can I build a scalping bot? A blogpost with numerous double digit SR | Rob Carver | 2025-05-05 | https://qoppac.blogspot.com/2025/05/can-i-build-scalping-bot-blogpost-with.html |
| PR-08 | praticien | C | integral | Very.... slow... mean reversion .... and some thoughts on trading at different speeds | Rob Carver | 2025-03-04 | https://qoppac.blogspot.com/2025/03/very-slow-mean-reversion-and-some.html |
| PR-09 | praticien | C | integral | How fast should we trade? | Rob Carver | 2020-04-02 | https://qoppac.blogspot.com/2020/04/how-fast-should-we-trade.html |
| PR-10 | video_podcast | C | transcription_lue | Top Traders Unplugged, Systematic Investor 335 : Trend Following or Mean Reversion – What Works Best When (avec R. Carver) | Niels Kaastrup-Larsen / Rob Carver | 2025-02-15 | https://www.toptradersunplugged.com/podcast/trend-following-or-mean-reversion-what-works-best-when-ft-rob-carver/ |
| PR-11 | video_podcast | C | transcription_lue | Better System Trader, épisode 49 : Linda Raschke (transcription PDF, 22 p.) | Andrew Swanscott / Linda Raschke | 2016 | http://downloads.bettersystemtrader.com/transcripts/BetterSystemTrader-Episode49-LindaRaschke.pdf |
| PR-12 | video_podcast | C | transcription_lue | Top Traders Unplugged ép. 75 : Competing in the Short Term Space | Niels Kaastrup-Larsen / Barnaby Cardwell | 2015-03-02 | https://www.toptradersunplugged.com/podcast/competing-in-the-short-term-space-barnaby-cardwell-cardwell-investment-technologies/ |
| PR-13 | video_podcast | C | transcription_lue | Flirting with Models S6E5 : Managing a Mid-Frequency Crypto Prop Desk | Corey Hoffstein / Macrocephalopod | 2023-05-29 | https://www.flirtingwithmodels.com/episodes/4kGccf3znLs |
| PR-14 | praticien | C | integral | Beware of Low Frequency Data | Ernest Chan | 2015-04-13 | http://epchan.blogspot.com/2015/04/beware-of-low-frequency-data.html |
| PR-15 | praticien | C | integral | Mean reversion, momentum, and volatility term structure | Ernest Chan | 2016-04-07 | http://epchan.blogspot.com/2016/04/mean-reversion-momentum-and-volatility.html |
| PR-16 | retour_experience | C | integral | The life and death of a strategy | Ernest Chan | 2012-04-20 | http://epchan.blogspot.com/2012/04/life-and-death-of-strategy.html |
| PR-17 | praticien | C | integral | Trading FX using Autoregressive Models | Kris Longmore (Robot Wealth) | 2020-11-24 | https://robotwealth.com/trading-fx-using-autoregressive-models/ |
| PR-18 | praticien | C | integral | The Seasonality of Bitcoin | Quantpedia | 2023-09-13 | https://quantpedia.com/the-seasonality-of-bitcoin/ |
| PR-19 | praticien | C | integral | Building and Testing Trend-Following Strategies on One-Minute SPY Data | Quantpedia | 2026-09-22 | https://quantpedia.com/building-and-testing-trend-following-strategies-on-one-minute-spy-data |
| PR-20 | praticien | C | integral | 3 Common Mistakes in Algorithmic Trading | Kevin Davey | non daté | https://kjtradingsystems.com/3-huge-algo-trading-mistakes.html |
| PR-21 | praticien | C | integral | Out-of-sample testing and luck | Cesar Alvarez | 2017-07-12 | https://alvarezquanttrading.com/blog/out-of-sample-testing-and-luck/ |
| PR-22 | retour_experience | C | integral | Is your edge real? Testing 49,000 rule variants after spread and swap - and the one gold timing rule that survived (blog MQL5) | Istvan Oldemar Schuch Schuch | 2026-11-06 | https://www.mql5.com/en/blogs/post/779464 |
| PR-23 | retour_experience | C | integral | A gold scalping model with half a million views, coded step by step (blog MQL5) | Richard Baraja | 2026-12-09 | https://www.mql5.com/en/blogs/post/783797 |
| PR-24 | technique | C | integral | Hidden Markov Models for Trend-Following Volatility Prediction (article MQL5) | Zhuo Kai Chen | 2025-01-16 | https://www.mql5.com/en/articles/16830 |
| PR-25 | technique | A | integral | ONNX models - MQL5 Reference | MetaQuotes | non daté (consulté 2026-12-12) | https://www.mql5.com/en/docs/onnx |
| PR-26 | praticien | C | integral | RSI(2) - ChartSchool | StockCharts.com | 2024-03-18 | https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2 |
| PR-27 | praticien | C | integral | Why RSI May Be One of the Best Short-Term Indicators (TradingMarkets) | Larry Connors | 2008-12-09 (orig. 2007) | https://tradingmarkets.com/recent/why_rsi_may_be_one_of_the_best_short-term_indicators_-673367 |
| PR-28 | praticien | C | integral | Testing The RSI 2 Trading Strategy On US Stocks | Joe Marwood | 2016-01-20 | https://stocksoftresearch.com/rsi-2-trading-strategy/ |
| PR-29 | courtier_donnees | C | integral | How to improve your DARWIN's capacity: a practical guide | Darwinex (équipe) | 2026-04-14 | https://blog.darwinex.com/how-to-improve-your-darwin-capacity |
| PR-30 | retour_experience | C | integral | The Fifty-Million-Dollar Question: Trading Capacity | Kieran Duff | 2026-09-17 | https://kieranduff.substack.com/p/the-fifty-million-dollar-question |

**Quotas.**
- 21 sources « praticien » ou « video_podcast » (minimum demandé : 12).
- 4 transcriptions (PR-10, PR-11, PR-12, PR-13 ; minimum souhaité : 3).
- Chat With Traders : aucune transcription officielle trouvée, donc rien de cité.
- QuantCon : rien de lu.

---

## 2. Fiches par source

### PR-01 — Concretum, « Beat the Market » (momentum intrajournalier SPY) — B, integral

**Logique.**
- Une **« Noise Area »** délimite le bruit normal autour de l'ouverture :
  - borne haute = max(Open, Close de la veille) × (1 + σ) ;
  - borne basse = min(Open, Close de la veille) × (1 − σ) ;
  - σ = moyenne sur 14 jours du mouvement absolu entre l'ouverture et l'heure HH:MM.
- **Entrée** : long si le prix clôt au-dessus de la borne haute, short sous la borne basse. Contrôles seulement à HH:00 et HH:30 ; premier contrôle à 10:00.
- **Sortie** : tout est clôturé à 16:00.
- **Stop suiveur** : long → max(borne haute, VWAP) ; short → min(borne basse, VWAP).
- **Taille** : AUM × min(4, 2 % / σ_SPY sur 14 jours), soit une volatilité journalière ciblée de 2 % avec un levier maximal de 4.
- **Explications avancées** :
  - sous-réaction aux nouvelles ;
  - couverture delta des teneurs de marché : en gamma négatif, ils amplifient la tendance intrajournalière.
- **Proxy du gamma** : RSI(5) de la veille. Régression du rendement (en bp) sur ce RSI : bêta −3,25, p 0,001.

**Données et coûts.**
- Barres 1 min IQFeed, mai 2007–avril 2024.
- Commission 0,0035 $/action (Interactive Brokers, entrée de gamme) + glissement 0,001 $/action.
- Glissement réel mesuré par les auteurs « after executing over 1,000 trades, involving more than $50 million in notional value » : moyenne ≈ 0,001 $, médiane 0,0005 $.
- Avec le modèle d'impact I-Star (paramètres large caps) : Sharpe 1,17 au lieu de 1,33, alpha annuel « well above 15% ».

**Résultats (nets de coûts, mai 2007–avr. 2024).**

| Variante | Rendement total | CAGR | Vol | Sharpe | Gain (jours) | MDD | Alpha | Bêta |
|---|---|---|---|---|---|---|---|---|
| Stop à la bande opposée, taille 100 % | 178 % | 6,2 % | 10,9 % | 0,61 | 54 % | 21 % | — | — |
| Bande courante + VWAP, 100 % | 380 % | 9,7 % | 7,7 % | 1,24 | 43 % | 12 % | — | — |
| Bande courante + VWAP, taille dynamique | 1 985 % | 19,6 % | 14,3 % | 1,33 | 43 % | 25 % | 19,6 % | −0,07 |

**Trades et conditionnements.**
- 7 668 trades (1,8 par jour) ; 37 % gagnants par trade ; 0,09 $/action en moyenne. Avec le stop à la bande opposée : 5 494 trades, 53 %, 0,10 $/action.
- Asymétrie de la version dynamique : 1,22 ; pire jour −4,5 % ; meilleur jour +9,1 %.
- Selon le motif de la veille :
  - inconditionnel : 12 bp/jour (t 5,34 ; Sharpe 1,7 ; 2 620 obs.) ;
  - NR4 : 22 bp (t 5,14 ; Sharpe 3,2 ; 660 obs.) ;
  - NR7 : 16 bp (t 3,07) ;
  - Inside Day : 5 bp (t 0,85).
- Mercredi : 18 bp (t 3,42).
- Sharpe ≈ 1,50 quand le VIX à l'ouverture dépasse 6, 3,50 quand il dépasse 40 ; il baisse au-delà.

**Robustesse (questions-réponses du PDF).**
- Fenêtre de 90 jours : Sharpe 1,50 (contre 1,35). Multiplicateur de volatilité de 1,5 : 1,55 (contre 1,35). Les paramètres publiés ne sont donc pas les meilleurs, ce que les auteurs avancent contre la sur-optimisation.
- VWAP seul comme stop (mai 2007–déc. 2024), contre bande courante + VWAP :
  - Sharpe 1,17 contre 1,35 ;
  - 6 728 trades contre 7 964 ;
  - rendement total 1 846 % contre 2 382 % ;
  - MDD 27 % contre 25 %.

**Futures (33 marchés, janv. 2007–sept. 2024).**
- S&P 500 : Sharpe 1,32 (CAGR 19,8 %, MDD 23 %).
- Nasdaq : 1,23 (CAGR 16,8 %, MDD 26 %).
- S&P 400 MidCap : 0,80. Russell : 0,45.
- Moyenne : 0,60 ; portefeuille : 1,65 ; 2 marchés à rendement négatif.
- **Les 21 matières premières sont anonymisées (« \*\*\* »)** : leurs Sharpe vont de −0,30 à 1,11, mais on ne peut pas savoir si l'or fonctionne.

**Profil et calendrier.**
- Dans la journée : hausse régulière de 10:00 à midi, pause au déjeuner, reprise forte de 14:00 à la clôture.
- Années difficiles : 2016 −12,8 % ; 2017 −6,9 % (2018 : +61,1 %).
- Après publication :
  - 2024 : +32,2 % ;
  - 2025, janvier–août : +1,0 % (janv. −1,2 ; févr. +7,6 ; mars −0,2 ; avr. +4,3 ; mai −2,1 ; juin −2 ; juil. −2 ; août −2,9).

**Limites.**
- Les coûts du SPY (0,0045 $/action par côté) valent environ 0,1 à 0,3 bp par côté selon le prix du SPY (450 $ ou 150 $) [calcul perso]. C'est bien moins que les 0,7–1,6 bp par trade mesurés sur des CFD (PR-22).
- Levier jusqu'à 4.
- Publication en 2024, puis 2025 plat jusqu'en août ; plusieurs années négatives.
- Concretum vend des services de recherche : incitation à publier des résultats positifs.
- « Open » et « Close de la veille » sont ceux de la séance cash (9:30 / 16:00 NY). Sur un CFD coté presque 24 h sur 24, il faut les reconstruire **[inférence]**.

**Pour l'EA.** Candidat principal (H1). Le test sur le future S&P 500 est la référence la plus proche d'un CFD sur indice. Il reste à vérifier chez le courtier que le CFD suit bien le future **[inférence]**.

---

### PR-02 — Zarattini, Barbon, Aziz, ORB 5 minutes sur « stocks in play » (SSRN 4729284) — B, integral

**Logique.**
- On suit la direction de la première bougie de 5 minutes : ordre stop au plus haut (bougie haussière) ou au plus bas (baissière). Pas de trade sur un doji.
- Stop à 10 % de l'ATR sur 14 jours ; sortie à 16:00 ; risque de 1 % du capital ; levier maximal 4 (contrainte FINRA) ; capital de départ 25 000 $.
- Filtre « in play » : volume relatif des 5 premières minutes ≥ 100 % de la moyenne ; on retient les 20 plus forts volumes relatifs.

**Univers et coûts.**
- Plus de 7 000 actions US, 2016–2023. Filtres : prix > 5 $, volume moyen sur 14 jours ≥ 1 M d'actions, ATR sur 14 jours > 0,50 $.
- Coûts : **commission de 0,0035 $/action seulement. Le mot « slippage » n'apparaît pas une seule fois dans le PDF** (vérifié par recherche dans le texte).

**Résultats.**

| Variante | Rendement total | CAGR | Vol | Sharpe | Gain | MDD | Alpha | Bêta |
|---|---|---|---|---|---|---|---|---|
| ORB de base (5 min, sans filtre) | 29 % | 3,2 % | 6,6 % | 0,48 | 41,4 % | 13 % | — | — |
| 5 min + volume relatif ≥ 100 %, top 20 | 1 637 % | 41,6 % | 14,8 % | 2,81 | 48,4 % | 12 % | 35,8 % | 0,00 |
| 15 min + volume relatif | 272 % | 17,4 % | 12,2 % | 1,43 | 44,7 % | 11 % | 16,9 % | −0,01 |
| 30 min + volume relatif | 21 % | 2,3 % | 11,1 % | 0,21 | 42,4 % | 35 % | 2,8 % | 0,01 |
| 60 min + volume relatif | 39 % | 4,1 % | 10,2 % | 0,40 | 42,3 % | 21 % | 4,4 % | 0,01 |
| COMBO | 234 % | 15,8 % | 7,9 % | 1,99 | 47,3 % | 7 % | 15,0 % | 0,00 |
| S&P 500 (référence) | 198 % | 14,2 % | 18,3 % | 0,78 | 54,9 % | 34 % | — | 1,00 |

- Volume relatif < 100 % : −0,02 R par trade ; > 100 % : +0,08 R.

**Limites et alarmes.**
- Aucun glissement, alors que le stop est très serré (10 % de l'ATR) et que l'on trade des actions en pleine agitation à l'ouverture.
- La performance se concentre sur l'ORB de 5 minutes ; à 30 minutes, elle disparaît.
- Non transposable tel quel à un CFD sur indice : pas de volume relatif par action, et le volume tick d'un CFD n'est pas le volume réel **[inférence]**.

---

### PR-03 — Pagani (Concretum), « Improving the Opening Range Breakout Strategy on SPY » — C, resume_abstract

- Contenu payant ; seul le résumé a été lu.
- ORB de 5 minutes « vanille » sur SPY, janv. 2008–déc. 2025 : les coûts « erode the gross edge almost entirely ».
- Avec filtres, gestion de position et dimensionnement :
  - CAGR de 1,0 % à 12,1 % ;
  - Sharpe de 0,14 à 0,84 ;
  - alpha de 1,75 % (non significatif) à 12,80 %.
- Alarme : il faut empiler plusieurs couches pour retrouver un rendement, ce qui multiplie les degrés de liberté ; détail invérifiable sans l'article complet.
- **Pour l'EA** : sur un indice, l'ORB brut n'a pas d'avantage net.

### PR-04 — Pagani (Concretum), « Can VIX Improve Intraday Trend Following? » — C, resume_abstract

- Seul le résumé a été lu. Cassure de volatilité intrajournalière sur SPY (famille de PR-01) : 17 % par an net de coûts, alpha ~18 %, bêta −0,06.
- L'article teste le VIX pour fixer les bandes et la taille, ainsi que les jours macro (FOMC, CPI, ISM, inscriptions au chômage, NFP).
- **Pour l'EA** : piste de filtre ou de dimensionnement pour H1 ; les chiffres détaillés ne sont pas vérifiables.

---

### PR-05 — QuantConnect Research (D. Melchin), « Opening Range Breakout for Stocks in Play » — C, integral

**Résultats (réplication de PR-02, sur l'année 2016 seulement).**
- Sharpe 2,396 ; bêta −0,042 (SPY : Sharpe 0,836).
- 17 des 25 combinaisons de paramètres battent la référence.
- Variante avec ATR > 1 % : Sharpe 2,237, PSR 97 %.

**Alarmes (commentaires sous l'article).**
- « doesn't look good for other years ».
- Taux de gain d'environ 17 % ; coûts d'environ 25 %.
- En backtest minute, le stop est posé avec retard par rapport au réel.

**Limite.** Une seule année d'échantillon.

**Pour l'EA.** Confirme la fragilité de l'ORB hors de la fenêtre étudiée.

---

### PR-06 — L. J. Marx, ORB Nasdaq-100 pré-enregistré, échec hors échantillon (forum QuantConnect) — C, integral

**Protocole.**
- Pré-enregistrement de 51 variantes ; Sharpe déflaté ; référence en direction aléatoire (1 000 tirages).
- Règle :
  - direction de la première bougie de 5 minutes du QQQ ;
  - volume ≥ moyenne sur 14 jours ;
  - ordre stop d'entrée valable jusqu'à 11:30 ;
  - stop de l'autre côté de la fourchette ;
  - sortie à 15:55 ; risque de 1 % ; levier 4.
- Exécution sur MNQ/NQ, avec réplication en ordres réels.

**Résultats.**

| Période | Rendement/an | Sharpe | Plus forte baisse | Trades |
|---|---|---|---|---|
| 2020–nov. 2026 (MNQ) | 16,8 % | 0,63 | −16,6 % | 649 |
| 2015–2019 (NQ, période de test) | −4,0 % | −0,33 | −31,7 % | 426 |
| 2015–2026 | 8,5 % | 0,31 | — | — |

- Sharpe déflaté 0,83, sous le seuil fixé de 0,95. Sur la période de test : −0,005 R par trade, mieux que seulement 30 % des tirages aléatoires.
- Les 10 meilleurs trades font 66 % du profit ; le trade médian vaut −1 R.
- Quintile de journées le plus calme : −27 bp/jour ; le plus large : +37 bp.
- Glissement de 0,16 R en données minute contre 0,04 R en données seconde.
- Avec le volume propre aux futures (au lieu de celui du QQQ) : Sharpe −0,31.
- Volume d'ouverture du fournisseur cassé : ×4 en mars 2025, ÷10 en mai 2026.

**Pour l'EA.** C'est l'exemple de méthode à copier : pré-enregistrement, Sharpe déflaté, baseline aléatoire, données fines. Il dégrade H2.

---

### PR-07 — Carver, « Can I build a scalping bot? » — C, integral

**Logique.**
- Des ordres limites « bracket » sont placés à ±(R/2)·F autour du prix, avec R = fourchette attendue sur un horizon H et F = 0,75.
- Une fois en position, stop à (R/2)·K du prix de départ (K > F).
- Seuil de gain avec coûts : environ 26,5 % de trades gagnants.

**Simulation, pas backtest.**
- Rendements iid, ticks de 10 s ; volatilité de 20 %/an ramenée à une journée de 8 h (71,25 points par jour).
- Paramètres du micro S&P : multiplicateur 5 $, tick 0,25, commission 0,25 $ (c = 0,05), annulation d'ordre au même coût.
- R mesuré en unités de volatilité journalière : 0,065 à 60 s ; 0,10 à 120 s ; 0,15 à 240 s ; 0,25 à 600 s ; 0,31 à 900 s.

**Sans coûts, remplissages optimistes.**
- H = 300 s, K = 1,25 : −0,4 unité de risque journalier.
- K = 0,85 : +0,36 (Sharpe annualisé « nearly 15 », que Carver qualifie lui-même de « bonkers »).

**Avec coûts.**
- H = 300, K = 0,85 : de 0,36 à 0,044, soit « 78% of our gross returns to costs ».
- Sharpe annualisés (stop rempli à son niveau) : 28,8 (120/0,8) ; 13,9 (300/0,8) ; 1,77 (300/0,85).

**Sensibilité au remplissage** (même graine aléatoire ; H/K en colonnes).

| Hypothèse | 120/0,8 | 300/0,8 | 900/0,8 | 120/0,85 | 300/0,85 |
|---|---|---|---|---|---|
| ZL (zéro coût, stop et TP à leur niveau) | 48,6 | 23,9 | 7,5 | 29,6 | 10,4 |
| CL (coûts, stop et TP à leur niveau) | 28,9 | 14,1 | 3,2 | 11,9 | 2,5 |
| CLS2 (stop + glissement, TP − glissement) | 32,2 | 15,4 | 3,7 | 16,5 | 4,1 |
| CLS (stop + glissement) | 7,0 | 2,9 | −1,7 | −7,2 | −6,2 |
| CP (stop rempli au prix suivant) | −120 | −69 | −35 | −114 | −59 |
| CPS2 | −115 | −66 | −34 | −109 | −56 |
| CPS | −129 | −75 | −38 | −123 | −64 |

- Avec K = 0,8 et H = 120, le stop n'est qu'à environ 0,3 point, « just over one tick ».

**Résultat réel.**
- Test prévu sur le S&P avec H = 900 et K = 0,87.
- Post-scriptum : « It didn't work ». En commentaire : « I tried it for a couple of days and it didn't work ».

**Commentaires utiles.**
- Un lecteur (données tick 1 min, plusieurs futures) : si le TP est toujours servi en premier, Sharpe ≈ 8 ; si c'est le SL, −9.
- Carver : la performance « fantôme » de CLS vient du rebond bid-ask créé par l'arrondi des données iid au tick.

**Pour l'EA.** Preuve centrale contre H4. Le moteur de backtest doit compter le SL avant le TP dans une même barre et simuler le glissement des stops.

### PR-08 — Carver, « Very slow mean reversion... trading at different speeds » — C, integral

**Synthèse de Safari & Schmidhuber (figure 10 de leur papier).**
- Plus de 2 ans : retour à la moyenne.
- 1 semaine à 2 ans : tendance, avec un maximum vers 1 an.
- 1 heure à 1 semaine : tendance, « getting gradually less effective as the time horizon shortens ».
- 2 à 30 minutes : retour à la moyenne, le plus efficace vers 4–8 minutes.

**Recommandations de Carver.**
- « There is no possibility that you would be able to overcome trading costs unless you were passively filled » ;
- « Less than a 30 minute horizon: Mean reversion - the faster the better, but only with limit orders and with great care » ;
- « One hour to several days: Nothing » ;
- le retour à la moyenne rapide a une asymétrie négative : il faut « deep pockets ».

**Coûts (mes notes de lecture).**
- Le future sur indice le moins cher coûte environ 0,2 bp ; le future médian environ 20 fois plus, ce qui imposerait des détentions d'environ deux semaines.

**Mea culpa.**
- Les stratégies de retour à la moyenne de son quatrième livre (AFTS) avaient un biais d'anticipation (forward fill) ; il parle ailleurs de stratégie « now discredited ».
- Retour à la moyenne absolu sur 3 ans : Sharpe −0,48.

**Pour l'EA.** Le scalping à ordres au marché est exclu. Une version à ordres limites passifs reste théoriquement possible, mais sa simulation est très délicate.

### PR-09 — Carver, « How fast should we trade? » — C, integral

**Cadre.**
- Coût annuel = coût de portage + coût par trade × nombre de trades, le tout normalisé en unités de Sharpe.
- Un petit trader paie la moitié du spread avec un ordre au marché.

**Speed limit.**
- Ne pas dépenser plus d'un tiers du Sharpe attendu en coûts.
- Nombre maximal de trades = [(SR/3) − portage] / coût par trade.

**Lien entre stop et fréquence.** Fraction X de volatilité du stop → trades par an :
- 0,025 → 97,5 ;
- 0,1 → 46,9 ;
- 0,5 → 5,4 ;
- 1,0 → 1,7.

**Mise en garde.** Pour le croisement de moyennes MAC 2/8, la loi de gestion active prévoit un Sharpe de 1,68 ; le Sharpe réel est 0,07. Plus de paris ne veut pas dire plus de Sharpe si les paris sont corrélés ou sans avantage.

**Pour l'EA.** Règle de conception : coûts estimés ≤ 1/3 de l'espérance brute, à vérifier pour chaque stratégie.

### PR-10 — TTU Systematic Investor 335, avec Rob Carver — C, transcription_lue (segment 01:02–01:09)

- Sur l'article de Safari & Schmidhuber : « You don't just now sit at your computer and look at charts and every five minutes do mean reversion trades. Do not do that, whatever you do. »
- « Trading costs, in particular, are going to be very hard to overcome if you were trend following in short time frequencies ».
- « If your time horizon is anywhere between one hour and one year, you should be a momentum trader » ; seuil vers 2 ans, « you might get away with 18 months ».
- Données remontant à 1692 (environ 330 ans).
- **Pour l'EA** : cohérent avec PR-08. La tendance intrajournalière de 1 h et plus existe, mais les coûts la rendent difficile aux horizons courts.

### PR-11 — Better System Trader 49, Linda Raschke — C, transcription_lue (22 p.)

**Méthode.**
- « no more than two variables and maybe one filter », avec des échantillons de « hundreds and hundreds ».
- « Ten percent of the trades are probably going to yield 60 percent of your profits ».

**Structure de séance.**
- Dans la première heure du S&P, la part de la fourchette du jour est passée de 45 % (à ses débuts) à 60 % (en 2016).
- Journée haussière : le plus bas arrive le plus souvent 25–30 minutes après l'ouverture ; côté vendeur, le plus haut arrive dans les 5–10 premières minutes.
- Modéliser des fonctions horaires sur tous les marchés n'a donné « zero, zippo » de significatif, sauf en découpant par ouverture de séance (Asie, Europe, matin US, après-midi US).
- Les tendances finissent souvent à la clôture européenne ± 30 minutes.
- Idée à tester : « break out about 15-minute or 30-minute bar off the first opening range ».

**Cassures.**
- « the simple volatility breakout systems will always have an edge », mais la friction est forte (entrée dans le sens du mouvement, faible liquidité) et elles demandent beaucoup de travail.
- Son système « golf » (S&P, entrée à la clôture, sortie à montant fixe) a été cassé vers 1997 par les gaps.

**Taux de gain.**
- « get 2 to 4 ticks 85 percent of the time. Are you going to make a living off that? Probably not ».
- Cassure de canal avec petit objectif : 70 % de gains.
- « any system that gets a 70 percent win-loss ratio I guarantee is going to have six losers in a row at some point ».

**Persistance.**
- Après 7 clôtures du même côté de la SMA5 (9 à 12 fois par an), entrer dans le sens de la tendance à la clôture du 7e jour et sortir 7 jours plus tard gagne « slightly better than 50 percent of the time ».
- Sur un panier de 14 marchés : « never had a losing year ».

**Gestion.**
- « I do subscribe to using very wide stops initially ».
- Les conditions qui justifient un stop suiveur « doesn't happen nearly as often as you might think ».
- Préfère les fonctions prix/ATR aux indicateurs dérivés.

**Limites.** Aucun chiffre audité ; anecdotes d'une trader discrétionnaire, en partie mécanisée.

### PR-12 — TTU 75, Barnaby Cardwell (Cardwell Investment Technologies) — C, transcription_lue

**La société.** Plus de 50 systèmes sur environ 60 marchés ; détention moyenne de 3–4 jours ; objectif de drawdown de 10 % ; équipe de 8 personnes.

**Stops.**
- « If you start using these hugging volatility stops, it doesn't work. There's too much whipsaw » en intrajournalier.
- « the only way to capture it, we think, is via time-based exits, letting it run but actually having some sort of trailing stop ».

**Momentum.**
- Le momentum intrajournalier seul : « You can make a little bit of money with that, but... It's not good enough to create a program on ».
- Mieux : une accélération suivie d'une pause ou d'une consolidation.

**Autres éléments.**
- Effets d'ouverture et de gap inspirés de Toby Crabel (livre acheté 1 000 $ sur eBay).
- Glissement réévalué en continu.

**Limites.** Pas de chiffres de performance.

**Pour l'EA.** Sorties temporelles, et pas de stop suiveur serré en M1–M5.

### PR-13 — Flirting with Models S6E5, Macrocephalopod (desk crypto de moyenne fréquence) — C, transcription_lue

- Moyenne fréquence : de quelques minutes à quelques semaines.
- Le glissement peut dominer les autres coûts « by an order of magnitude » ; l'impact suit une loi en racine carrée, modèle utile mais incomplet.
- Le backtest est toujours optimiste : il sert à valider et à comparer, et doit être réconcilié chaque jour avec le réel.
- FX G10 : spreads < 1 bp, alpha faible.
- Écart de 5 à 10 ans entre la pratique de l'industrie et les papiers publiés.
- Crypto : volatilité journalière de 5 à 15 % ; capital plafonné par plateforme.
- **Pour l'EA** : il faut un journal de réconciliation backtest/réel (glissement mesuré par trade).

### PR-14 — Chan, « Beware of Low Frequency Data » — C, integral

- Momentum sur futures : achat au-dessus du 95e percentile de la séance précédente, sortie sous le 60e (RB, GC).
- Les rendements sont bien pires en données BBO à 1 ms qu'en barres de 1 minute, à cause des « flip-flops ».
- GC 2010–2013 en barres 1 min, sans coûts : Sharpe 1, APR 18,7 %.
- Retour à la moyenne sur gap d'ouverture : nettement moins bon en réel qu'en backtest ; il faut les prix d'enchère officiels.
- Conseil : tester plusieurs jeux de barres décalés dans le temps.
- **Pour l'EA** : valider en mode « chaque tick basé sur les ticks réels » et sur des barres décalées.

### PR-15 — Chan, « Mean reversion, momentum, and volatility term structure » (exposant de Hurst) — C, integral

| Actif | H intrajournalier (1 min à 2^10 min) | H journalier (1 à 256 jours) |
|---|---|---|
| SPY | 0,494 ± 0,003 | 0,469 ± 0,007 |
| USO | 0,515 ± 0,001 | 0,56 ± 0,02 |
| GLD | 0,505 ± 0,002 | 0,469 ± 0,007 |
| AUDCAD | — | 0,43 |

- « mean reversion strategies on SPY should work better interday than intraday ».
- Sur GLD : « Momentum strategies on gold may work intraday, but mean reversion strategies certainly work better over multiple days ». Selon mes notes, la transition se situe vers 16–32 jours.
- **Pour l'EA** : léger caractère tendanciel de l'or en intrajournalier, retour à la moyenne de l'indice au-delà d'un jour. Ce sont des effets faibles, à ne pas surinterpréter.

### PR-16 — Chan, « The life and death of a strategy » — C, integral

- « Buy-on-gap » sur les actions du S&P 500 :
  - 2007/01–2008/10 : APR 19 %, Sharpe 1,4, MDD 4 % ;
  - ensuite : APR −6 %.
- Règle de Chan : réduire le levier quand la durée du drawdown dépasse la plus longue observée en backtest.
- **Pour l'EA** : coupe-circuit fondé sur la durée du drawdown, en plus de sa profondeur.

### PR-17 — Robot Wealth, « Trading FX using Autoregressive Models » — C, integral

- AR(10) sur AUD/USD en minute (2009–2020) : 0,1 pip par trade en moyenne avant coûts. Sur 10 minutes, environ trois fois plus, toujours insuffisant.
- Autocorrélation négative des rendements en minute, mais « no matter how we trade this effect, it's unlikely to yield profit after costs ».
- **Pour l'EA** : pas de scalping FX fondé sur l'autocorrélation minute.

### PR-18 — Quantpedia, « The Seasonality of Bitcoin » — C, integral

- Données horaires Gemini, du 9.10.2015 au 30.6.2023 (UTC).
- Achat à 21:00, vente à 23:00 : 40,64 % par an, MDD −22,7 %, Calmar 1,79.
- Version limitée aux jours de forte volatilité : 37,26 %, MDD −18,87 %, Calmar 1,97 (1,96 dans la conclusion : incohérence).
- Le vendredi est le meilleur jour.
- **Alarme : aucune mention des coûts.** PR-22 trouve toutes les règles crypto négatives après spread et swap (chez Deriv).
- Piège [calcul perso] : 21:00–23:00 UTC tombe sur 23:00–01:00 serveur en hiver (GMT+2), donc la position traverse minuit serveur et paie le swap.

### PR-19 — Quantpedia, « Trend-Following Strategies on One-Minute SPY Data » — C, integral

- Utilise le flux retail TRF d'Algoseek (avril 2021–avril 2026) ; positions sur la nuit ou sur un jour.
- Résultats chiffrés publiés en images, non récupérables ; coûts non discutés.
- **Peu transférable** : donnée indisponible dans MT5.

### PR-20 — Kevin Davey, « 3 Common Mistakes in Algorithmic Trading » — C, integral

- Scalping sur mini S&P : 20 trades par jour à 15 $ donnent 300 $/jour avant frais. Avec 5 $ de commission aller-retour et 1 tick de glissement, on tombe à −50 $/jour. Le système B (1 trade par jour à 50 $) gagne.
- Conseils : partir de 5 $ par aller-retour + 1–2 ticks de glissement ; rester simple ; garder un hors-échantillon ; faire du walk-forward.
- **Pour l'EA** : hypothèse de coût prudente par défaut dans tous les tests.

### PR-21 — Cesar Alvarez, « Out-of-sample testing and luck » — C, integral

- 1 000 variantes d'une stratégie de retour à la moyenne ConnorsRSI(3,2,100), détention d'environ 3 jours.
- La meilleure variante en échantillon finit 925e hors échantillon.
- Décile supérieur en échantillon : CAR moyen hors échantillon de 26,52 ; 38 % restent dans le top 20 %, 4 % tombent dans les 20 % du bas. Une variante isolée peut tomber à 14,4.
- Le découpage des données change la conclusion ; une stratégie aléatoire donne une régression plate.
- **Pour l'EA** : choisir des plateaux de paramètres (le décile supérieur), jamais le pic.

### PR-22 — Schuch, « Is your edge real? 49,000 rule variants after spread and swap » (blog MQL5) — C, integral

**Les quatre règles d'un test honnête.**
1. Coûts tirés du terminal : max(1,5 × spread live, spread de la barre d'entrée), plus commission, plus swap réel (triple le jour du rollover).
2. Règles fixées à l'avance : découpage 60/40 ; succès seulement si le t hors échantillon ≥ 2 et la moyenne en échantillon > 0.
3. Une référence : même détention depuis toutes les autres heures, ou entrée aléatoire avec les mêmes stop et objectif.
4. Les marchés corrélés comptent une seule fois (regroupement par date).

**Ce qui arrive quand on saute une règle.**
- Spread pris en instantané (indices Drift Switch) : spread réel ×9 (0,069 % contre 0,008 %), et il s'élargit dans les tendances. Sur DSI30 (15 min), +43,6 % brut devient −20,6 % net en 31 jours.
- Swap ignoré : un achat de nuit sur l'or (472 nuits, 2023–2026) gagne +1 136 $ avec 0,05 lot, mais le swap payé est d'environ 1 590 $.
- Meilleur réglage en échantillon : positif hors échantillon seulement 49 % du temps. Même le top 1 % des Sharpe en échantillon (≥ 3,25) : 50 %.
- Pas de baseline (« Gotobi » sur le yen) : +2,20 bp (t 5,1), contre +1,56 bp les jours ordinaires ; l'écart réel n'est que de 0,6 bp.

**Tournoi Deriv (49 448 backtests).**
- 208 symboles, M15/H1/D1, 13 familles de règles × 96 réglages.
- Toutes les familles ont un médian hors échantillon négatif : RSI(14) −0,15 ; session breakout −0,80 ; continuation de séries −1,31.
- 598 réglages significatifs en échantillon, 36 hors échantillon (le hasard en donnerait environ 14). 26 de ces 36 sont des Drift Switch, qui échouent ensuite au test sur ticks réels.

**Scalping (FTMO, M1/M5, 2020–oct. 2026, 9 marchés).**
- Marchés : US500, US100, US30, GER40, UK100, XAUUSD, EURUSD, GBPUSD, USDJPY. Coûts de 0,7 à 1,6 bp par trade. SL compté en premier si SL et TP tombent dans la même barre.
- Momentum intrajournalier (la première partie de séance prédit les 30–60 dernières minutes) : négatif hors échantillon sur 8 marchés sur 9.
- Meilleur ORB : US100 avec fourchette de 30 min, +3,9 bp, t 1,35.
- Scalps M5 : de −0,2 à −2,0 bp par trade ; environ 0 avant coûts ; « The spread was the whole result ».
- 432 versions testées, aucune significative hors échantillon.
- Par défaut, MT5 ne renvoie qu'environ 72 jours de M1 ; il faut régler « Max bars in chart » sur Unlimited.

**SMC (concepts « smart money »).**
- 21 tests sur 50 battent l'entrée aléatoire ; t maximal 1,04.
- Le spread vaut 28–34 % de l'ATR M5 sur le forex Deriv.

**Cassure ou fade sur la bougie H1 précédente (12 symboles, mai 2025–oct. 2026, 91 943 trades par variante).**
- Fade avec stop à 1 fourchette et objectif au milieu : 63,1 % de gains, mais −0,051 R.
- Cassure avec objectif 1 R : −0,057 R.
- Les deux additionnés valent environ −2 spreads.

**Effets plus lents.**
- Achat de repli en tendance (clôture > SMA200, RSI(2) < 10) : +40,7 bp hors échantillon, t 3,44, mais −2,8 bp en échantillon. Une entrée aléatoire les jours de tendance haussière fait aussi bien : c'est un pari sur le marché haussier.
- Échecs :
  - portefeuille de tendance sur 19 marchés : −2,4 % par an ;
  - paires : −37 bp ;
  - nuit sur indices : de −2,1 à +3,3 bp ;
  - fade du fixing de Londres ;
  - règles crypto.
- Seul effet « à surveiller » : achat le lundi en séance cash sur 6 indices, +7,7 bp, t 2,37 sur 389 lundis (en échantillon +7,0 bp, t 1,44 ; hors échantillon +8,7 bp, t 2,34).

**Exécution (24 ordres au marché sur compte démo Deriv).** Remplissages dans un spread ; aller-retour de 0,2 à 0,36 s pour le forex et l'or.

**Le survivant : achat XAUUSD à 18:00 New York, vente 9 h plus tard (soirs du lundi au jeudi), données Deriv, janv. 2011–oct. 2026, après coûts et swap.**

| Échantillon | Trades | Moyenne par trade | t |
|---|---|---|---|
| Tout | 2 489 | +2,74 bp | 2,86 |
| Premiers 60 % (2011–mi-2020) | 1 261 | +0,07 bp | 0,06 |
| Derniers 40 % (mi-2020–2026) | 1 228 | +5,49 bp | 3,57 |
| Avant swap | 2 489 | +4,44 bp | 4,63 |

- Par soir : lundi +3,02 ; mardi +5,58 ; mercredi −1,07 ; jeudi +3,46 bp.
- Aucune des 23 autres heures d'entrée ne fait aussi bien. Mais 17:00 est négatif et 19:00 à peine positif : c'est un pic sur une heure, « what an unlucky data-mined result looks like too ».
- Avec le dimanche : +1,56 bp, t 1,68.
- Écart-type d'environ 48 bp par nuit : l'avantage vaut environ 1/17 du bruit.
- Un stop de 2 % transforme +1 136 $ en −83 $.
- Spread de l'or chez un courtier GMT (7,6 M de ticks sur 20 jours) : environ 15 points la plupart du temps, 28–35 points autour du rollover. La version réelle attend donc jusqu'à 90 minutes un spread normal.
- Serveur GMT+2/+3 : entrée à 01:00, sortie à 10:00 serveur, sans swap.
- Simulation à 0,01 lot sur un compte de 1 000 $ (lundi, mardi, jeudi ; stop à 2,3 %) :
  - 2011–2026 : +1 791 $ (1 862 nuits), MDD 478 $ (16 %), 61 % de mois positifs ;
  - 2012–2018 : −106 $.
- Il faut environ 3 000 $ par 0,01 lot pour un risque de ~1 % par nuit.

**Pour l'EA.** C'est la base de H3, et le protocole de test à reprendre tel quel (outils gratuits SessionEdgeTester et SpreadClock). Aucune vente associée, ce qui est un bon signe.

### PR-23 — Baraja, modèle de scalping de l'or « Trading Geek » codé (blog MQL5) — C, integral

**Protocole.**
- Méthode multi-unités de temps (H1 direction, M15 zone, M5 déclencheur), objectif 2 R.
- XAUUSD M5, janv. 2021–nov. 2026 (environ 410 000 barres) ; spread réel de la barre + commission ; risque de 1 %.
- Si stop et objectif tombent dans la même bougie, le stop compte en premier.

**Résultats.**
- Entonnoir : 4 387 zones, puis 2 128, puis 579 changements de structure, puis 247 retours, puis 222 trades.
- Version B : 222 trades, 34,7 % de gains, +0,1 R après coûts, PF 1,00 (10 000 $ deviennent 9 789 $).
- Version A, « best case » : 118 trades, 33,1 %, −5,5 R, PF 0,93.
- Les coûts ont coûté 8,8 R à la version B.
- Une année fait tout : 2024 à +12,0 R ; 2022 −8,7 R ; 2023 −6,5 R.
- Référence aléatoire (10 tirages) : 3/10 font aussi bien que B, 5/10 aussi bien que A.

**Alarmes.**
- L'influenceur annonce plus d'un demi-million de dollars en un mois sur l'or (invérifiable).
- **L'article se termine par la vente d'un EA (« Gold Axe », de 299 $ à 1 499 $).**
- Le test lui-même est négatif et méthodique.

**Pour l'EA.** Pas de scalping « structure de marché » sur l'or.

### PR-24 — Zhuo Kai Chen, « Hidden Markov Models for Trend-Following Volatility Prediction » (article MQL5) — C, integral

**Méthode.**
- XAUUSD H1 ; croisement de moyennes 15/25 ; sortie quand le prix croise la moyenne lente ; 0,01 lot.
- HMM gaussien à 2 états entraîné en Python (hmmlearn) sur la volatilité de 50 barres, normalisée ; décodage de Viterbi recodé en MQL5.
- On n'entre que si l'état prédit est « volatilité haute ».

**Résultats.**
- Entraînement 2020–2024, test 2024 : le filtre supprime environ 70 % des trades ; PF 1,73 contre 1,48 sans filtre.
- Walk-forward depuis 2004 (4 ans d'entraînement, 1 an de test) : PF 1,10, MDD −313,17 (en devise du compte, à 0,01 lot), gain moyen 11,41, perte moyenne −5,01, taux de gain 32,56 %.

**Auto-critique de l'auteur.** Observation et état caché sont corrélés ; « similar results might have been achieved by simply using the observation data as filters ».

**Limites.** Coûts non discutés ; un seul marché.

**Pour l'EA.** Un filtre de régime de volatilité simple (sans HMM) est à tester d'abord.

### PR-25 — MetaQuotes, « ONNX models - MQL5 Reference » — A, integral

- MQL5 sait exécuter des modèles ONNX : OnnxCreate, OnnxCreateFromBuffer, OnnxRun, OnnxSetInputShape, etc.
- Conversion automatique des types d'entrée.
- Test possible dans le Strategy Tester « without using third-party tools ».
- **Pour l'EA** : un modèle ML entraîné hors ligne est techniquement intégrable et testable. Cela ne dit rien sur son utilité (voir PR-24).

### PR-26 — StockCharts ChartSchool, « RSI(2) » (stratégie de Connors) — C, integral

**Règles.**
- Tendance par la SMA 200.
- Achat si RSI(2) < 10 (mieux < 5) ; short si > 90 (mieux > 95), uniquement dans le sens de la tendance.
- Entrée juste avant la clôture (préférée par Connors) ou à l'ouverture suivante.
- Sortie au croisement de la SMA 5.

**Stops.** Connors « found that stops actually "hurt" performance » sur les actions et les indices. StockCharts avertit : « not using stops can result in outsized losses and large drawdowns ».

**Limites.** Aucun résultat chiffré ; exemples graphiques (DIA, AAPL, GOOG) ; gaps de résultats.

**Pour l'EA.** Stratégie de swing quotidienne, hors périmètre du scalping ; utile seulement comme filtre de contexte.

### PR-27 — Larry Connors, « Why RSI May Be One of the Best Short-Term Indicators » (TradingMarkets) — C, integral

**Données.** Mise à jour couvrant le 1/1/95–30/12/10 : 11 022 431 trades simulés (actions > 5 $, volume moyen sur 100 jours > 250 000).

**Surperformance moyenne par rapport à la référence** (1 jour / 2 jours / 1 semaine) :
- RSI(2) < 10 : +0,08 % / +0,20 % / +0,49 % ;
- < 5 : +0,14 / +0,32 / +0,61 ;
- < 2 : +0,24 / +0,48 / +0,75 ;
- < 1 : +0,30 / +0,62 / +0,84.

**Surachat.**
- RSI(2) > 98 : −0,04 / −0,12 / −0,14 % ;
- > 99 : −0,07 / −0,19 / −0,21 %.

**Alarmes.**
- Moyennes brutes, sans coûts, sans drawdown, sans test statistique.
- L'article vend un guide (« The 2-Period RSI Stock Strategy Guidebook ») et les « PowerRatings ».

### PR-28 — Joe Marwood, « Testing The RSI 2 Trading Strategy » — C, integral

**S&P 500 (au-dessus de la SMA200, RSI(2) < 5, achat à la clôture, sortie au-dessus de la SMA5, sans coûts).**
- 1995–2008 : 49 trades, 83,7 % de gains, 3,91 % par an, MDD −6,48 %, CAR/MDD 0,60. C'est presque identique au livre (49 trades, 83,6 %).
- 2008–2016 : 30 trades, 80 %, 1,35 % par an, MDD −13,19 %, CAR/MDD 0,10.

**SPY, RSI cumulé.**
- 1993–2008 : 127 trades, 74 %, MDD −7,25 % (le livre annonce 50 trades et 88 % : réplication non conforme).
- 2008–2016 : 1,76 % par an, MDD −19,38 %.

**Portefeuille S&P 1500 (1995–2016, 0,01 $/action).**
- 8 711 trades, 64,7 % de gains, 23,86 % par an, MDD −21,36 %.
- Mais les meilleures années sont au début (plus de 80 % en 1997, 1999 et 2000).

**Limites signalées par l'auteur.** Il faut pré-calculer le RSI à la clôture ; le glissement est incertain.

**Pour l'EA.** Exemple type de décroissance d'un avantage publié.

### PR-29 — Darwinex, « How to improve your DARWIN's capacity » — C, integral (blog de courtier)

**Mesures.**
- Divergence = (prix investisseur − prix stratégie) / prix stratégie × 1000, signe inversé pour un achat.
- À surveiller si elle dépasse −0,2 % par mois.
- Les problèmes apparaissent quand les ordres dépassent environ 1 M de nominal.

**Conseils.**
- « Don't operate exactly on the hour » : retarder l'ordre de 5 s après l'ouverture de la bougie en FX, de 1–2 s sur indices et matières premières.
- Utiliser l'outil de « toxicité », qui calcule la performance avec X secondes de retard.
- Fractionner les ordres seulement si le lot le permet : 2 × 0,01 au lieu de 0,01 double l'exposition.
- La latence est l'indicateur avancé.

**Limites.** Aucune statistique publique de l'effet du délai ; conseils de courtier.

**Pour l'EA.** Paramètre « délai d'exécution » de quelques secondes après HH:00/HH:30 ; ne jamais fractionner sous deux fois le lot minimal.

### PR-30 — Kieran Duff, « The Fifty-Million-Dollar Question: Trading Capacity » — C, integral

**Capacité.**
- Capacité théorique de 20–30 M$, mais environ 3 M$ d'après ses exécutions réelles.
- Après avoir abandonné 2–3 stratégies et fractionné les ordres (3 fractions, 3 s d'écart ; TP fractionné, stops non retardés) : pic à 100 M$, environ 50 M$ ensuite.

**Contre-exemple.** Une stratégie S&P achetée à l'ouverture du dimanche si le vendredi est baissier (TP 1:1 en moins d'une heure) : rentable, mais elle tue la capacité (heures illiquides).

**Or et métaux.** Pas de fractionnement, car le lot minimal de 0,01 triplerait le risque.

**Alarmes.** L'auteur travaille pour Darwinex (déclaré) ; chiffres de capacité non vérifiables ; l'anecdote du lundi n'a aucune statistique (« Always... That's the word that stuck with me »).

---

## 3. Lecture croisée

### 3.1 Coûts et vitesse : le facteur dominant

- **Convergence forte.** Toutes les sources qui ont testé des horizons de 1 à 30 minutes avec des ordres au marché trouvent un résultat net nul ou négatif. Le brut est parfois positif mais trop petit.
  - PR-22 : « The spread was the whole result » ; spread égal à 28–34 % de l'ATR M5 sur le forex Deriv.
  - PR-07 : 78 % du brut part en coûts, même avec des remplissages optimistes.
  - PR-17 : 0,1 pip par trade.
  - PR-20 : 20 trades par jour transforment 300 $ en −50 $.
  - PR-23 : 8,8 R de coûts ramènent un modèle de 222 trades à PF 1,00.
- **Règle de conception (PR-09)** : coûts ≤ 1/3 de l'espérance brute. Avec des coûts CFD de 0,7–1,6 bp par trade (PR-22), une stratégie doit viser une espérance brute d'au moins 2–5 bp par trade [calcul perso]. C'est hors de portée d'un scalp M1–M5 typique.
- **Seule exception théorique** : retour à la moyenne de 2 à 30 minutes avec ordres limites passifs (PR-08, PR-10). Mais la simulation d'une file d'attente d'ordres limites dans MT5 n'est pas fiable [inférence], et Carver a échoué en réel (PR-07).

### 3.2 Ce qui semble fonctionner en intrajournalier

- **Momentum « Noise Area » sur indices US** (PR-01) : 17 ans, coûts réalistes pour un ETF, bonne tenue sur les futures S&P et Nasdaq. Points de vigilance :
  - 2025 plat ;
  - 2016–2017 négatifs ;
  - transposition au CFD avec des coûts plus élevés.
- **Recoupements partiels.**
  - Tendance de 1 h à 1 semaine selon Safari & Schmidhuber (PR-08, PR-10).
  - Raschke : la fourchette se fait de plus en plus dans la première heure (PR-11).
  - Cardwell : momentum et pause plutôt que momentum seul (PR-12).
- **Contradiction.** PR-22 trouve négatif le momentum « fin de séance » (la première partie de séance prédit les 30–60 dernières minutes) sur 8 marchés sur 9. Ce n'est pas la même règle que PR-01, mais c'est un avertissement pour toute variante de momentum intrajournalier sur CFD.
- **ORB** : avantage seulement sur des actions « in play » (PR-02), fragile ailleurs (PR-03, PR-05, PR-06, PR-22). Raschke le cite comme idée à modéliser, pas comme système (PR-11).

### 3.3 Exécution et modélisation des remplissages

1. **Ordre TP/SL dans la même barre.** Compter le SL en premier (PR-22, PR-23). L'écart peut aller de +8 à −9 de Sharpe (PR-07).
2. **Remplissage des stops.** Niveau, niveau + glissement ou prix suivant : de +28,9 à −120 de Sharpe pour une même stratégie à stop serré (PR-07). Plus le stop est serré en ticks, plus le résultat dépend de cette hypothèse.
3. **Granularité des données.**
   - Barres minute contre ticks : « flip-flops » (PR-14).
   - Glissement 0,16 R en minute contre 0,04 R en seconde (PR-06).
   - Retard de pose du stop (PR-05).
4. **Spread.**
   - Un instantané sous-estime ×9 (PR-22).
   - Le champ spread d'une barre MT5 est un minimum intrabarre (PR-22).
   - Le spread de l'or double autour du rollover (PR-22).
   - Règle : max(1,5 × spread live, spread de la barre), validée sur ticks.
5. **Moment d'envoi.** Éviter l'instant exact de l'ouverture de bougie (PR-29).
6. **Swap et horloge serveur.**
   - Le swap peut dépasser la moitié du gain brut (PR-22).
   - Une détention qui reste dans le même jour serveur ne paie pas de swap.
   - Une règle définie en heure de New York doit être convertie à chaque date, heure d'été comprise (PR-22).

### 3.4 Robustesse, sélection et vieillissement

- **Sélection.**
  - Meilleur réglage en échantillon positif hors échantillon dans 49–50 % des cas (PR-22).
  - Meilleure variante classée 925e sur 1 000 (PR-21).
  - Décile supérieur nettement meilleur en moyenne (PR-21) : viser des plateaux, pas des pics.
- **Pré-enregistrement et Sharpe déflaté** (PR-06), baseline d'heures alternatives (PR-22), entrée aléatoire (PR-22, PR-23). Ce sont les trois garde-fous les plus efficaces relevés.
- **Vieillissement.**
  - Chan (PR-16) : 19 % puis −6 %.
  - RSI(2) (PR-28) : CAR/MDD 0,60 puis 0,10.
  - Concretum : 2025 plat (PR-01).
  - Raschke « golf » cassé en 1997 (PR-11).
  - Écart de 5 à 10 ans entre la pratique et la publication (PR-13).
- **Concentration.**
  - 10 % des trades donnent 60 % des profits (PR-11).
  - Les 10 meilleurs trades font 66 % du profit (PR-06).
  - Une seule année porte le résultat (PR-23, 2024).
  - Il faut donc beaucoup de trades et l'analyse année par année.

### 3.5 Régimes et ML

- **Filtres simples documentés sur PR-01** : NR4 la veille (22 bp/jour), VIX élevé (Sharpe 3,5 quand le VIX dépasse 40), RSI(5) de la veille bas, mercredi. Ce sont des résultats en échantillon des auteurs, non validés hors échantillon.
- **HMM** (PR-24) : gain en 2024, puis PF 1,10 en walk-forward ; probablement équivalent à un seuil de volatilité.
- **Hurst** (PR-15) : effets faibles (H de 0,49 à 0,52 en intrajournalier).
- **ONNX** (PR-25) : possible techniquement. Aucune source lue ici ne montre d'avantage net hors échantillon d'un modèle ML en scalping.

### 3.6 Or (XAUUSD)

- **Seul résultat positif robuste** : une détention de nuit de 9 h à partir de 18:00 NY (PR-22). Baseline solide, mais effet récent, pic sur une heure, très sensible au spread et au swap.
- **Échecs.**
  - Scalping « structure de marché » (PR-23).
  - SMC en M5/M15 : quand ils gagnent sur l'or (M15, 2025–2026), l'entrée aléatoire gagne aussi (PR-22).
- **Momentum sur l'or** : GC en barres 1 min, Sharpe 1 sans coûts, mais dégradé sur ticks (PR-14). HMM + croisement de moyennes en H1 : PF 1,10 en walk-forward (PR-24). GLD légèrement tendanciel en intrajournalier (PR-15).

### 3.7 Capacité et taille (petit compte)

- La capacité n'est pas un problème pour un particulier. En revanche, le lot minimal l'est :
  - environ 3 000 $ par 0,01 lot pour risquer ~1 % par nuit sur l'or (PR-22) ;
  - fractionner 0,01 lot double le risque (PR-29, PR-30).
- Les heures illiquides (ouverture du dimanche, rollover) dégradent les remplissages (PR-30, PR-22).

---

## 4. Hypothèses candidates

### H1 — Momentum intrajournalier « Noise Area » + VWAP sur indices US (CFD) — PRIORITÉ 1

- **Source de l'avantage** :
  - sous-réaction intrajournalière aux nouvelles ;
  - couverture delta des teneurs de marché en gamma négatif (amplification de tendance) ;
  - flux d'ouverture et de clôture.
  - Ce sont les explications avancées par PR-01 ; l'effet existe sur les futures S&P et Nasdaq.
- **Symboles** : US500 (priorité, proche du future S&P 500 : Sharpe 1,32), US100 (Nasdaq : 1,23). À éviter sans preuve : US2000 (Russell 0,45). GER40 et UK100 : non testés dans les sources de cet axe.
- **Preuves** :
  - PR-01 : SPY 2007–2024, net, Sharpe 1,33, MDD 25 % ; futures ; 2024 +32,2 % ; 2025 janv.–août +1,0 %.
  - PR-04 : variante VIX à 17 % par an net.
  - PR-08 et PR-10 : tendance de 1 h à 1 semaine.
  - Contre : PR-22 (momentum de fin de séance négatif sur CFD) et PR-12 (momentum seul : « a little bit of money »).
- **Unité de temps** : calculs en M1 (σ par minute depuis l'ouverture, VWAP) ; décisions sur M30 (HH:00 et HH:30, heure de New York).
- **Horizon** : intrajournalier, de 10:00 à la clôture cash (sortie au plus tard vers 15:55–16:00 NY, avant la fin de séance cash).
- **Sensibilité aux coûts** : modérée à élevée.
  - Gain moyen ≈ 0,09 $/action sur SPY, soit environ 2–6 bp par trade selon le prix du SPY [calcul perso].
  - Coûts CFD de 0,7–1,6 bp par trade (PR-22) : la marge peut être divisée par deux.
  - Envoyer les ordres 1–2 s après HH:00/HH:30 (PR-29).
- **Fréquence** : 0 à 2 trades par jour (1,8 en moyenne sur SPY avec stop VWAP).
- **Plages de paramètres** :
  - fenêtre σ : 14–90 jours (90 meilleur : Sharpe 1,50) ;
  - multiplicateur de bande : 1,0–1,5 (1,5 : Sharpe 1,55) ;
  - pas de décision : 30 min (tester 15 et 60) ;
  - stop : max(bande, VWAP) ;
  - cible de volatilité journalière : 1–2 %, levier ≤ 4 ;
  - filtres à tester : NR4/NR7 la veille, VIX, jours macro, RSI(5) de la veille.
- **À préciser avant de coder** :
  - reconstruire l'« Open » 9:30 et le « Close » 16:00 NY sur un CFD presque 24 h sur 24 ;
  - VWAP en volume tick (pas de volume réel sur CFD) [inférence] ;
  - heure d'été.

### H2 — ORB filtré sur US100/US500 (5–30 min) — PRIORITÉ 3, preuve fragile

- **Source de l'avantage** : déséquilibre d'ordres à l'ouverture cash et journées « in play » (volume relatif). Sur un indice, il n'existe pas d'équivalent direct du filtre par action.
- **Symboles** : US100, US500 ; éventuellement GER40/UK100 à l'ouverture européenne (non prouvé).
- **Preuves** :
  - Pour : PR-02 (actions, Sharpe 2,81, sans glissement) ; PR-11 (idée de Raschke).
  - Contre : PR-03 (SPY vanille effacé par les coûts ; Sharpe filtré de 0,14 à 0,84) ; PR-05 (bon en 2016 seulement) ; PR-06 (NQ : Sharpe −0,33 en 2015–2019, Sharpe déflaté 0,83 < 0,95) ; PR-22 (US100 30 min : +3,9 bp, t 1,35).
- **Unité de temps** : M1/M5.
- **Horizon** : intrajournalier, de l'ouverture à 15:55 NY.
- **Sensibilité aux coûts** : élevée. Stop étroit (10 % de l'ATR ou de l'autre côté de la fourchette) ; le glissement coûte 0,16 R en données minute (PR-06).
- **Fréquence** : au plus 1 trade par jour et par symbole.
- **Plages de paramètres** :
  - fourchette de 5/15/30 min ;
  - stop de l'autre côté de la fourchette, ou 5–20 % de l'ATR sur 14 jours ;
  - entrée possible jusqu'à 11:30 ;
  - filtre de volume tick ≥ moyenne sur 14 jours (fiabilité douteuse) ;
  - risque de 0,25–1 %.
- **Statut** : témoin, ou combinaison avec H1. À n'adopter que s'il passe un Sharpe déflaté et une baseline en direction aléatoire.

### H3 — Achat XAUUSD à 18:00 New York, 9 h de détention (lundi, mardi, jeudi) — PRIORITÉ 2, hors scalping strict

- **Source de l'avantage** : réouverture du marché des métaux après la pause quotidienne, et dérive de l'or pendant la séance asiatique depuis ~2019. Le mécanisme n'est pas démontré ; le pic sur une heure peut relever de la fouille de données.
- **Symboles** : XAUUSD.
- **Preuves** :
  - PR-22 : 2 489 trades, +2,74 bp net (t 2,86) ; hors échantillon +5,49 bp (t 3,57) ; en échantillon +0,07 bp (t 0,06) ; aucune autre heure ne fait aussi bien.
  - PR-15 : GLD légèrement tendanciel en intrajournalier.
- **Unité de temps** : H1 (entrée à l'ouverture de barre, attente d'un spread normal pendant au plus 90 min).
- **Horizon** : 9 heures de nuit (01:00–10:00 sur un serveur GMT+2/+3, ce qui évite le swap).
- **Sensibilité aux coûts** : très élevée.
  - L'avantage brut avant swap (+4,44 bp) n'est qu'environ 6 fois le spread normal de l'or (~15 points ≈ 0,4 bp) et environ 5 fois le spread de rollover (28–35 points ≈ 0,7–0,9 bp) [calcul perso : 2,7 bp ≈ 1,10 $ par 0,01 lot dans PR-22, d'où un or à ≈ 4 070 $/oz].
  - Le swap coûte 1,7 bp si la position traverse minuit serveur.
  - Un stop serré détruit le résultat.
- **Fréquence** : environ 3 trades par semaine (~150 par an).
- **Plages de paramètres** :
  - entrée à 18:00 NY (tester 18–19 h ; 17:00 est négatif) ;
  - durée de 8 à 10 h ;
  - jours : lundi, mardi, jeudi (mercredi à tester ; dimanche exclu) ;
  - stop d'urgence à 3σ, au moins ~2,3 % ;
  - spread maximal autour de 1,5 × la médiane horaire ;
  - attente maximale de 90 min ;
  - taille : ~1 % de risque par σ nocturne (≈ 3 000 $ par 0,01 lot).
- **Statut** :
  - à re-tester sur les ticks du courtier retenu avec SessionEdgeTester et SpreadClock (PR-22) ;
  - à décider avec le donneur d'ordre, car ce n'est pas du scalping ;
  - garder un auto-contrôle « vivant contre backtest » après 50–100 trades.

### H4 — Contre-hypothèse : scalping M1–M5 à ordres au marché (cassures, RSI(2), fade de VWAP, SMC, fade de cassure) — À REJETER PAR DÉFAUT

- **Source de l'avantage** : aucune après coûts. Le seul avantage théorique, le retour à la moyenne de 2 à 30 min, demande des remplissages passifs (PR-08).
- **Symboles** : tous (EURUSD, GBPUSD, USDJPY, XAUUSD, US500, US100, GER40…).
- **Preuves** :
  - PR-22 : −0,2 à −2,0 bp par trade sur 9 marchés ; 432 versions ; 0 significative.
  - PR-07 : « It didn't work » ; PR-17 ; PR-20 ; PR-23.
  - PR-11 : 85 % de gains sur 2–4 ticks, mais « Probably not ».
- **Unité de temps** : M1–M5.
- **Horizon** : 1 à 30 minutes.
- **Sensibilité aux coûts** : extrême (le spread égale le mouvement capturé).
- **Fréquence** : 5 à plus de 20 trades par jour.
- **Plages de paramètres** : sans objet. Ces règles servent de **test de non-régression du simulateur** : un scalp M5 générique doit sortir ≈ 0 avant coûts et négatif après. S'il sort positif, suspecter le modèle de remplissage (ordre TP/SL, spread).

### H5 — Saisonnalité BTC 21:00–23:00 UTC — PRIORITÉ 4 (preuve faible)

- **Source de l'avantage** : saisonnalité horaire de la crypto, sans mécanisme établi.
- **Symboles** : BTCUSD (CFD).
- **Preuves** : PR-18 (40,64 % par an, MDD −22,7 %, sans coûts, données Gemini 2015–2023) ; contredit par PR-22 (règles crypto négatives après spread et swap).
- **Unité de temps** : H1.
- **Horizon** : 2 heures.
- **Sensibilité aux coûts** : élevée ; spread CFD crypto large ; swap si la position traverse minuit serveur (cas d'un serveur GMT+2 l'hiver) [calcul perso].
- **Fréquence** : 1 trade par jour (ou seulement les jours de forte volatilité).
- **Plages de paramètres** : entrée 20–22 h UTC, durée 1–3 h, filtre de volatilité.
- **Statut** : test rapide éventuel ; ne pas investir de temps de développement.

### H6 — Module de filtre de régime (volatilité, NR4, VIX) appliqué à H1 ou H2 — PRIORITÉ 2 (module, pas une stratégie)

- **Source de l'avantage** : le momentum intrajournalier est plus fort quand la volatilité est élevée ou en expansion, après une compression (NR4), et quand le gamma des teneurs de marché est négatif (proxy RSI(5) de la veille bas).
- **Symboles** : US500, US100 ; XAUUSD (pour le croisement H1 de PR-24).
- **Preuves** :
  - PR-01 : NR4 22 bp contre 12 bp/jour ; Sharpe 3,5 si VIX > 40 ; bêta RSI(5) −3,25.
  - PR-04 : VIX pour les bandes et la taille.
  - PR-24 : HMM, PF 1,73 contre 1,48 sur 2024, mais 1,10 en walk-forward.
  - PR-15.
- **Unité de temps** : D1 (motif de la veille, volatilité) et H1/M30 (état courant).
- **Horizon** : intrajournalier (filtre d'entrée).
- **Sensibilité aux coûts** : réduit le nombre de trades, donc les coûts. Il faut toutefois prouver que le gain par trade filtré dépasse la perte de diversification.
- **Fréquence** : supprime 30–70 % des signaux (environ 70 % pour le HMM de PR-24).
- **Plages de paramètres** :
  - seuil de volatilité réalisée sur 20–50 barres (percentile 50–80) ;
  - NR4/NR7 ;
  - à défaut de VIX dans MT5, volatilité réalisée de l'indice ou ATR(14) relatif [inférence] ;
  - HMM à 2 états seulement si un seuil simple est battu.

### H7 — Achat le lundi en séance cash sur indices — À SURVEILLER (preuve unique)

- **Source de l'avantage** : effet calendaire, sans mécanisme clair. Une anecdote similaire « vendredi rouge → lundi haussier » circule (PR-30), sans statistiques.
- **Symboles** : US500, US100, US30, GER40, UK100 (regroupement par date).
- **Preuves** : PR-22, +7,7 bp, t 2,37 sur 389 lundis ; en échantillon +7,0 bp (t 1,44), hors échantillon +8,7 bp (t 2,34), avec le verdict « Small edge, watch ».
- **Unité de temps** : H1.
- **Horizon** : une séance cash.
- **Sensibilité aux coûts** : modérée (environ 1 trade par semaine ; marge de 7,7 bp face à 0,7–1,6 bp de coûts).
- **Fréquence** : 1 trade par semaine.
- **Plages de paramètres** : de l'ouverture à la clôture cash du lundi ; filtre éventuel « vendredi baissier » à tester sans le choisir a posteriori.

---

## 5. Échecs documentés

- **Carver, robot de scalping** (PR-07) : Sharpe simulés à deux chiffres, puis « It didn't work » après quelques jours en réel.
- **ORB Nasdaq-100 pré-enregistré** (PR-06) : Sharpe −0,33 et −4,0 % par an en 2015–2019 ; Sharpe déflaté 0,83 < 0,95.
- **ORB vanille SPY 2008–2025** (PR-03) : coûts « erode the gross edge almost entirely ».
- **ORB « stocks in play » répliqué par QuantConnect** (PR-05) : excellent en 2016, « doesn't look good for other years ».
- **Scalps M5 sur 9 marchés FTMO** (PR-22) : de −0,2 à −2,0 bp par trade hors échantillon ; 432 versions, 0 significative.
- **Momentum intrajournalier de fin de séance** (PR-22) : négatif sur 8 marchés sur 9.
- **Cassure et fade de la bougie H1** (PR-22) : 91 943 trades par variante, toutes négatives ; fade gagnant à 63,1 % mais −0,051 R.
- **SMC mécaniques** (PR-22) : 21 sur 50 battent l'aléatoire, t maximal 1,04.
- **Scalping de l'or « Trading Geek » codé** (PR-23) : PF 1,00 et 0,93 ; 3/10 et 5/10 tirages aléatoires font aussi bien.
- **AR(10) sur FX en minute** (PR-17) : 0,1 pip par trade avant coûts.
- **Buy-on-gap de Chan** (PR-16) : APR 19 % (2007–2008) puis −6 %.
- **Momentum sur futures en barres 1 min contre BBO à 1 ms** (PR-14) : performance surestimée par les données basse fréquence.
- **Système « golf » de Raschke** (PR-11) : cassé vers 1997 par les gaps.
- **RSI(2) sur le S&P 500** (PR-28) : CAR/MDD de 0,60 à 0,10 après 2008.
- **Achat de repli SMA200 + RSI(2) < 10** (PR-22) : −2,8 bp en échantillon ; hors échantillon, pas mieux qu'une entrée aléatoire les jours haussiers.
- **Concretum après publication** (PR-01) : 2025, janv.–août, +1,0 %.
- **HMM + croisement de moyennes sur XAUUSD H1** (PR-24) : PF 1,10 seulement en walk-forward.
- **Croisement MAC 2/8** (PR-09) : Sharpe prévu 1,68, réel 0,07.
- **Retour à la moyenne d'AFTS** (PR-08) : biais d'anticipation reconnu par l'auteur.
- **Autres échecs de PR-22** :
  - portefeuille de tendance sur 19 marchés : −2,4 % par an ;
  - paires : −37 bp ;
  - nuit sur indices ;
  - fade du fixing de Londres ;
  - tournant de mois : +5,8 bp, t 0,47 ;
  - crypto ;
  - indices synthétiques.
- **Stratégie S&P du dimanche soir de K. Duff** (PR-30) : rentable mais incompatible avec la montée en capacité (heures illiquides).

---

## 6. Pièges à intégrer au protocole de test de l'EA

1. **TP et SL dans la même barre** : compter le SL en premier (PR-22, PR-23) ; l'écart peut atteindre ±8–9 de Sharpe (PR-07).
2. **Remplissage des stops** : simuler un glissement, ou le prix suivant, pour les stops serrés (PR-07).
3. **Données** : barres minute contre ticks (PR-14, PR-06) ; tester sur ticks réels et sur barres décalées.
4. **Spread** :
   - pas d'instantané (×9, PR-22) ;
   - le champ spread des barres MT5 est un minimum ;
   - utiliser max(1,5 × live, spread de la barre) et vérifier sur ticks (PR-22).
5. **Spread de rollover de l'or** : plus que doublé (28–35 points contre ~15) (PR-22).
6. **Swap** :
   - triple le jour de rollover ;
   - nul si la position reste dans le même jour serveur ;
   - peut dépasser 50 % du gain brut (PR-22).
7. **Horloge serveur et heure d'été** : écrire les règles en heure de marché (New York, Londres) et convertir à chaque date (PR-22).
8. **Historique MT5 tronqué** : environ 72 jours de M1 par défaut ; « Max bars in chart » = Unlimited ; vérifier les dates de la première et de la dernière barre (PR-22).
9. **Sélection du meilleur réglage** : interdite. Plateaux, découpage 60/40 ou walk-forward, t ≥ 2 hors échantillon et moyenne en échantillon > 0 (PR-21, PR-22).
10. **Baseline obligatoire** : autres heures d'entrée, entrée aléatoire, direction aléatoire (PR-22, PR-23, PR-06).
11. **Marchés corrélés** : un seul compte par date pour US500, US100 et US30 (PR-22).
12. **Sharpe déflaté et pré-enregistrement** du nombre de variantes testées (PR-06).
13. **Volume** : volume d'ouverture du fournisseur cassé (PR-06) ; volume tick d'un CFD différent du volume réel [inférence].
14. **Artefacts de simulation** : rebond bid-ask créé par l'arrondi au tick (PR-07) ; biais d'anticipation (PR-08).
15. **Instant d'envoi** : pas pile à HH:00 ; délai de 1–2 s sur indices, 5 s en FX (PR-29).
16. **Lot minimal** :
    - ne pas fractionner un lot de 0,01 (PR-29, PR-30) ;
    - vérifier qu'une σ nocturne au lot minimal reste ≤ 1 % du compte (PR-22).
17. **Stop trop serré sur une détention de nuit** : +1 136 $ deviennent −83 $ (PR-22).
18. **Stop suiveur collé à la volatilité en intrajournalier** : coups de scie (PR-12) ; préférer les sorties temporelles.
19. **Taux de gain trompeur** : prévoir des séries de 6 pertes ou plus avec 70 % de gains (PR-11) ; juger sur l'espérance en R.
20. **Concentration temporelle** : présenter les résultats par année. Une seule année peut porter tout le résultat (PR-23) ; 2016–2017 étaient négatifs pour PR-01.
21. **Signal à la clôture** : le RSI de clôture n'est connu qu'après coup ; pré-calculer ou entrer à l'ouverture suivante (PR-28, PR-26).
22. **Gaps et ouvertures** : prix d'ouverture officiels (PR-14) ; gaps du lundi et des résultats (PR-26, PR-11).
23. **Durée du drawdown** comme coupe-circuit (PR-16), et auto-contrôle « vivant contre backtest » après 50–100 trades (PR-22).
24. **Données propriétaires inaccessibles dans MT5** (flux retail TRF, VIX) (PR-19, PR-01) : prévoir des substituts.

---

## 7. Chiffres clés

| Quoi | Valeur | Source |
|---|---|---|
| Noise Area SPY, version dynamique (mai 2007–avr. 2024, net de 0,0035 $ + 0,001 $/action) | total 1 985 %, CAGR 19,6 %, vol 14,3 %, Sharpe 1,33, MDD 25 % | PR-01 |
| Noise Area SPY, 2025 janv.–août (après publication) | +1,0 % | PR-01 |
| Noise Area, future S&P 500 / Nasdaq (2007–sept. 2024) | Sharpe 1,32 (CAGR 19,8 %, MDD 23 %) / 1,23 (CAGR 16,8 %, MDD 26 %) | PR-01 |
| Glissement réel mesuré sur SPY (> 1 000 trades, > 50 M$) | moyenne ≈ 0,001 $/action, médiane 0,0005 $ | PR-01 |
| Noise Area après NR4 la veille | 22 bp/jour, t 5,14 (inconditionnel : 12 bp, t 5,34) | PR-01 |
| ORB 5 min, actions « in play » (2016–2023, commissions seulement) | 1 637 %, CAGR 41,6 %, Sharpe 2,81, MDD 12 % | PR-02 |
| ORB 5 min de base, sans filtre | Sharpe 0,48, CAGR 3,2 % | PR-02 |
| ORB NQ pré-enregistré, test 2015–2019 | −4,0 %/an, Sharpe −0,33 ; Sharpe déflaté 0,83 (seuil 0,95) | PR-06 |
| Glissement en données minute contre seconde | 0,16 R contre 0,04 R | PR-06 |
| Part du brut perdue en coûts, robot de scalping (H = 300 s, K = 0,85) | 78 % | PR-07 |
| Sharpe selon le remplissage des stops (H = 120, K = 0,8) | +28,9 (au niveau) contre −120 (prix suivant) | PR-07 |
| Speed limit | coûts ≤ 1/3 du rendement attendu avant coûts | PR-09 |
| Coûts CFD M1/M5 (1,5 × spread live + commission), 9 marchés FTMO | 0,7 à 1,6 bp par trade | PR-22 |
| Scalps M5, hors échantillon | −0,2 à −2,0 bp par trade | PR-22 |
| Meilleur réglage en échantillon positif hors échantillon | 49 % des cas | PR-22 |
| Or, achat à 18:00 NY pendant 9 h (2011–oct. 2026, net coûts et swap) | +2,74 bp par nuit, t 2,86 ; hors échantillon +5,49 bp, t 3,57 | PR-22 |
| Écart-type d'une nuit sur l'or | ≈ 48 bp | PR-22 |
| Spread de l'or, journée normale contre rollover (broker GMT) | ≈ 15 points contre 28–35 points | PR-22 |
| Capital pour ~1 % de risque nocturne sur l'or | ≈ 3 000 $ par 0,01 lot | PR-22 |
| Achat le lundi en séance cash, 6 indices | +7,7 bp, t 2,37 (389 lundis) | PR-22 |
| Scalping de l'or codé, version B | 222 trades, PF 1,00, 8,8 R de coûts | PR-23 |
| Filtre HMM, XAUUSD H1 | PF 1,73 contre 1,48 (2024) ; walk-forward PF 1,10 | PR-24 |
| Meilleure variante en échantillon, rang hors échantillon | 925e sur 1 000 | PR-21 |
| Scalping sur mini S&P, 20 trades/jour | +300 $/jour avant frais, −50 $/jour après | PR-20 |
| Part de la fourchette du S&P faite en première heure | 45 % autrefois, 60 % en 2016 | PR-11 |
| Concentration des profits | 10 % des trades donnent 60 % des profits | PR-11 |
| Buy-on-gap (Chan) | APR 19 %, Sharpe 1,4 (2007–2008), puis −6 % | PR-16 |
| Exposant de Hurst de GLD, intrajournalier / journalier | 0,505 ± 0,002 / 0,469 ± 0,007 | PR-15 |
| AR(10) AUD/USD en minute | 0,1 pip par trade avant coûts | PR-17 |
| BTC, achat 21:00, vente 23:00 UTC (2015–2023, sans coûts) | 40,64 %/an, MDD −22,7 % | PR-18 |
| RSI(2) sur le S&P 500, avant / après 2008 | 3,91 %/an, MDD −6,48 % / 1,35 %/an, MDD −13,19 % | PR-28 |
| RSI(2) < 2, surperformance à 1 semaine (11 M de trades simulés) | +0,75 % | PR-27 |
| Délai d'envoi conseillé après l'ouverture de bougie | 5 s en FX, 1–2 s sur indices | PR-29 |
| Capacité de K. Duff avant / après fractionnement | ≈ 3 M$ / pic 100 M$, ≈ 50 M$ ensuite | PR-30 |
| ORB « stocks in play », réplication QuantConnect sur 2016 | Sharpe 2,396 | PR-05 |
| MAC 2/8 : Sharpe prévu contre réel | 1,68 contre 0,07 | PR-09 |

---

## 8. Questions ouvertes

1. La Noise Area (H1) tient-elle sur des CFD US500/US100 avec les coûts réels du courtier ? Questions liées : comment reconstruire l'ouverture 9:30 et la clôture 16:00 NY, et que vaut un VWAP en volume tick ? Il faut des ticks réels et une baseline.
2. L'aplatissement de 2025 de Concretum est-il passager ou marque-t-il l'usure d'un avantage publié en 2024 ? Il faudrait des données 2025–2026.
3. La règle de l'or à 18:00 NY tient-elle chez le courtier retenu (spread de rollover, fuseau serveur, swap) ? Le pic sur une heure est-il réel ou fouillé ?
4. Les filtres de régime (NR4, volatilité réalisée à la place du VIX, RSI(5) de la veille) ajoutent-ils de la valeur hors échantillon sur CFD, une fois comptés comme degrés de liberté ?
5. Peut-on simuler honnêtement dans le testeur MT5 un retour à la moyenne de 2 à 30 min à ordres limites (file d'attente, remplissages partiels) ? Sinon, faut-il abandonner définitivement cette piste ?
6. Quel substitut au volume réel pour les filtres de type « in play » sur CFD ?
7. L'effet « lundi en séance cash » (+7,7 bp, t 2,37) se confirme-t-il sur d'autres données ?
8. Quelle latence réelle (VPS) et quel délai d'envoi optimal pour des décisions M30 sur indices ? Faut-il mesurer la divergence par heure, comme le propose Darwinex ?
9. Quelle taille de compte minimale rend H1 et H3 viables au lot minimal sans dépasser ~1 % de risque par trade ?

---

## Annexe A — Signaux d'alarme relevés

- **Coûts ignorés ou incomplets** :
  - PR-02 (aucun glissement) ;
  - PR-18 (aucun coût) ;
  - PR-19 (coûts non discutés) ;
  - PR-24 (coûts non discutés) ;
  - PR-27 (moyennes brutes) ;
  - PR-28 (tests S&P sans coûts).
- **Échantillon court** : PR-05 (une seule année, 2016).
- **Liens commerciaux** :
  - PR-23 (vente de l'EA « Gold Axe ») ;
  - PR-27 (vente d'un guide et des PowerRatings) ;
  - PR-30 (auteur salarié de Darwinex) ;
  - PR-29 (blog de courtier) ;
  - PR-01 à PR-04 (Concretum vend de la recherche).
- **Affirmations invérifiables** :
  - « over half a million dollars on gold in a single month » (influenceur cité par PR-23) ;
  - « Monday is always bullish » (anecdote de PR-30) ;
  - chiffres de capacité (PR-30).
- **Incohérence** : PR-18 (Calmar 1,97 dans le tableau, 1,96 dans la conclusion).
- **Résultats en images seulement** : PR-19.
- **Taux de gain mis en avant** : TradingMarkets « 84% correct » (vu en extrait seulement, non compté) ; Raschke rappelle que cela ne dit rien de la rentabilité (PR-11).

## Annexe B — Vu sans être compté

- **Vus seulement en extraits de moteur de recherche, non ouverts en entier** :
  - Connors, « The Improved R2 Strategy: 84% Correct with Just 6 Rules » (TradingMarkets, 2007) ;
  - tradertoolkit.org, backtest RSI-2 (chiffres non vérifiés) ;
  - billets Darwinex « Expand Your DARWIN's capacity: Split your MT5 orders » et D-Zero « From 47% to 1% Used Capacity » ;
  - Robot Wealth, « FX in a Systematic Trading Portfolio », « Quant Signal Trade-Offs » et « no-trade buffer » ;
  - résumé du livre de Connors et Alvarez sur tradelosstracker.com.
- **Pistes de la version précédente de ce fichier, non relues dans cette session donc non citées** :
  - entretien Concretum avec Zarattini ;
  - PDF « rituals » de Raschke ;
  - dépôt GitHub de réplication ORB QQQ ;
  - guide FXEmpire de Longmore ;
  - PDF de Davey sur l'or (EXPO_Glitter_Gold) ;
  - billets MQL5 774275, 783391, 782991, 775822 ;
  - article MQL5 24460 (HSMM) ;
  - épisode Flirting with Models avec David Sun ;
  - Quantocracy.
