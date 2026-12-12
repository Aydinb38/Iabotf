# Axe PR — Praticiens, retours d'expérience et podcasts (lus via transcriptions)

> Projet : IABot_Scalper (Expert Advisor MetaTrader 5, scalping / intraday) — Phase 1, recherche.
> Rédigé le 2026-12-12. Cible d'exécution : trader particulier, broker CFD ECN type IC Markets Raw (spread brut + commission), serveur MT5 de type « New York close » (GMT+2 l'hiver, GMT+3 l'été, soit New York + 7 h toute l'année).
>
> Règles appliquées :
> - seules figurent les sources ouvertes et lues dans cette session (35 sources) ;
> - les chiffres sont recopiés tels que publiés (unité, période, conditions) ; quand je fais un calcul moi-même, il est marqué « calcul personnel » ;
> - pour chaque résultat, j'indique si les coûts sont inclus ;
> - un podcast ne compte que si sa transcription a été lue (5 transcriptions lues : PR-08, PR-09, PR-10, PR-11, PR-12) ;
> - notes de fiabilité : A = revue à comité / doc officielle ; B = working paper sérieux, livre de praticien reconnu, données officielles ; C = blog ou forum sérieux, retour d'expérience détaillé ; D = marketing ou invérifiable.

---

## 0. Verdict en bref

1. **Le coût décide du signe en dessous d'une heure.** Tous les praticiens lus convergent : sur M1-M15, le mouvement capté par une règle simple a la même taille que le coût aller-retour. Les preuves les plus parlantes :
   - 432 versions de règles intraday testées sur 9 marchés FTMO (2020-oct. 2026) : aucune ne reste significative hors échantillon. Les scalps M5 perdent entre −0,2 et −2,0 bp par trade sur les 9 marchés, avec un résultat avant coûts proche de zéro. « The spread was the whole result » (PR-28).
   - Le bot de scalping de Carver sur le micro S&P perd 78 % du gain brut en coûts selon l'auteur (mon calcul donne 88 %). Il a échoué en réel après deux jours (PR-05).
   - Un scalper ES qui gagne 300 $/jour avant coûts passe à −50 $/jour après 5 $ de commission et 1 tick de glissement par aller-retour (PR-26).
   - Un AR(10) sur AUD/USD en minute rapporte 0,1 pip par trade avant coûts (PR-20).
2. **La meilleure piste intraday documentée n'est pas du scalping au sens strict.** C'est le momentum intraday « Noise Area + VWAP » sur les indices actions US (PR-01). Il prend environ 1,8 trade par jour et garde la position plusieurs heures.
   - SPY 2007-2024, net de 0,0035 $/action de commission et 0,001 $/action de glissement : Sharpe 1,33, MDD 25 %.
   - Futures, janv. 2007-sept. 2024 : Sharpe 1,32 sur le S&P 500, 1,23 sur le Nasdaq. Le portefeuille de 33 marchés atteint 1,65.
   - Résultat non démontré sur CFD. C'est l'hypothèse n°1 à tester (H-PR1).
3. **L'Opening Range Breakout (ORB) est fragile.**
   - Une réplication pré-enregistrée sur Nasdaq échoue hors échantillon : 2015-2019 en futures NQ réels, −4,0 %/an, Sharpe −0,33 (PR-14).
   - Une réplication QQQ devient nulle avec environ 2,2 cents par action de glissement (PR-16).
   - La version « vanille » sur SPY 2008-2025 ne fait que 1,0 % de CAGR et un Sharpe de 0,14 net (PR-03).
   - Le meilleur ORB testé sur CFD FTMO plafonne à +3,9 bp avec un t de 1,35 (PR-28).
4. **Le modèle de remplissage et la résolution des données peuvent inverser le résultat.**
   - Chez Carver, le même scalper passe d'un Sharpe annualisé de +28,9 (stop rempli à son niveau) à −120 (stop rempli au prix suivant) (PR-05).
   - Chez Chan, un momentum sur l'or affiche un Sharpe de 1 en données 1 minute et devient négatif en données à la milliseconde (PR-17).
   - Chez Marx, le glissement moyen vaut 0,16 R en données minute contre 0,04 R en données seconde (PR-14).
5. **Un win rate élevé est un choix de géométrie, pas un avantage.**
   - Raschke : on obtient 2 à 4 ticks 85 % du temps en cassure de barre 15 min, « probably not » de quoi vivre. Un système à 70 % de gagnants aura six pertes d'affilée à un moment (PR-12).
   - Les EA marketing à 82-91 % de gagnants montrent une perte moyenne supérieure au gain moyen et des « Sharpe » MT5 de 36 à 94 (PR-33). Ce sont des signaux d'alarme.
   - Les stratégies qui tiennent le mieux dans les sources lues gagnent moins d'un trade sur deux : 37 % par trade et 43 % par jour pour Concretum (PR-01), moins de 45 % pour le système de Davey (PR-27).
6. **Or (XAUUSD) :** légère persistance intraday (exposant de Hurst 0,505 sur GLD) mais retour à la moyenne sur plusieurs jours (0,469) (PR-18).
   - Les mèches punissent les cassures à stop serré et les scalps à petit objectif (PR-30, qualitatif).
   - Un modèle de scalping « structure de marché » codé ne bat pas des entrées aléatoires (PR-29).
   - La seule règle « or » qui survit chez Schuch n'est pas du scalping : achat à 18:00 New York, vente 9 h plus tard (+2,74 bp par trade après coûts et swap, 2011-2026, t 2,86, effet récent) (PR-28).
7. **Forex :** scalping déconseillé aux particuliers (PR-21, PR-20, PR-10, PR-28).
8. **Crypto :** la saisonnalité BTC 21:00-23:00 UTC affiche 40,64 %/an sans coûts publiés (PR-22). Elle est contredite par des tests CFD avec spread et swap, où toutes les règles de session crypto sont négatives (PR-28). Preuve faible.
9. **Le processus compte autant que l'idée.** Règles simples, peu de paramètres (au plus 2 variables + 1 filtre chez Raschke). On garde un échantillon de test fermé et on compare à des entrées de direction aléatoire. On compte toutes les variantes dans le Sharpe déflaté. On incube avec peu d'argent réel, et on contrôle en continu l'écart entre réel et backtest (PR-12, PR-26, PR-27, PR-14, PR-24, PR-28, PR-02, PR-09). Davey : il faut « approx 100-200 trading ideas to yield 1 tradable system » (PR-27).
10. **Conséquences pour l'EA :**
    - Viser une fréquence basse (0 à 2 trades par jour et par symbole) et des détentions de dizaines de minutes à plusieurs heures.
    - Choisir les indices US en priorité et imposer un budget de coûts (au plus 1/3 du gain brut attendu).
    - Tester en « Every tick based on real ticks », compter le stop en premier en cas d'ambiguïté intra-barre, et ajouter des filtres d'heure et de spread.
    - Prévoir un arrêt automatique si le réel décroche du backtest.
    - Annoncer à l'utilisateur que « le plus haut win rate possible » et « la plus haute rentabilité » sont deux objectifs en tension.

---

## 1. Inventaire des sources

| ID | Catégorie | Auteur / média | Date | Titre (abrégé) | Note | Lecture | URL |
|---|---|---|---|---|---|---|---|
| PR-01 | praticien | C. Zarattini, A. Aziz, A. Barbon (Concretum) | v. 22/09/2025 | Beat the Market — An Effective Intraday Momentum Strategy for S&P500 ETF (SPY), PDF + FAQ | B | integral | https://concretumgroup.com/wp-content/uploads/2026/02/Beat-the-Market.pdf |
| PR-02 | praticien | Concretum Group (entretien C. Zarattini) | 04/11/2024 | Exclusive Interview with Carlo Zarattini: Combining Quantitative and Discretionary Trading | C | integral | https://concretumgroup.com/exclusive-interview-with-carlo-zarattini-combining-quantitative-and-discretionary-trading/ |
| PR-03 | praticien | A. Pagani (Concretum) | 08/07/2026 | Improving the Opening Range Breakout Strategy on SPY | C | resume_abstract (payant) | https://concretumgroup.com/improving-the-opening-range-breakout-strategy-on-spy/ |
| PR-04 | praticien | Concretum Group | 22/07/2026 | Can VIX Improve Intraday Trend Following? | C | resume_abstract (payant) | https://concretumgroup.com/can-vix-improve-intraday-trend-following/ |
| PR-05 | praticien | Rob Carver (qoppac) | 05/05/2025 | Can I build a scalping bot? A blogpost with numerous double digit SR | C | integral | https://qoppac.blogspot.com/2025/05/can-i-build-scalping-bot-blogpost-with.html |
| PR-06 | praticien | Rob Carver | 04/03/2025 | Very.... slow... mean reversion .... and some thoughts on trading at different speeds | C | integral | https://qoppac.blogspot.com/2025/03/very-slow-mean-reversion-and-some.html |
| PR-07 | praticien | Rob Carver | 02/04/2020 | How fast should we trade? | C | integral | https://qoppac.blogspot.com/2020/04/how-fast-should-we-trade.html |
| PR-08 | video_podcast | Top Traders Unplugged, Systematic Investor 335 (avec R. Carver) | 15/02/2025 | Trend Following or Mean Reversion: What Works Best When? | C | transcription_lue | https://www.toptradersunplugged.com/podcast/trend-following-or-mean-reversion-what-works-best-when-ft-rob-carver/ |
| PR-09 | video_podcast | Top Traders Unplugged ép. 75 (Barnaby Cardwell) | 02/03/2015 | Competing in the Short Term Space | C | transcription_lue | https://www.toptradersunplugged.com/podcast/competing-in-the-short-term-space-barnaby-cardwell-cardwell-investment-technologies/ |
| PR-10 | video_podcast | Flirting with Models S6E5 (Macrocephalopod) | 29/05/2023 | Managing a Mid-Frequency Crypto Prop Desk | C | transcription_lue | https://www.youtube.com/watch?v=5qo5gxmGEt8 |
| PR-11 | video_podcast | Flirting with Models S5E5 (David Sun) | 27/06/2022 | Expectancy Hacking | C | transcription_lue (partielle) | https://www.youtube.com/watch?v=ymiv20qxHJ0 |
| PR-12 | video_podcast | Better System Trader ép. 49 (Linda Raschke) | 15/05/2016 | Trading Edges with Linda Raschke (transcription PDF) | C | transcription_lue | http://downloads.bettersystemtrader.com/transcripts/BetterSystemTrader-Episode49-LindaRaschke.pdf |
| PR-13 | praticien | M. Etzkorn, Active Trader (entretien L. B. Raschke) | août 2000 | Linda Bradford Raschke: The rituals of trading | C | integral | https://lindaraschke.net/wp-content/uploads/2026/01/rituals.pdf |
| PR-14 | retour_experience | Ludwig J. Marx (forum QuantConnect) | 22/11/2026 | Opening range breakout on Nasdaq-100 futures: pre-registered, replicated with real orders, failed out of sample | C | integral | https://www.quantconnect.com/forum/discussion/21814/opening-range-breakout-on-nasdaq-100-futures-pre-registered-replicated-with-real-orders-failed-out-of-sample/ |
| PR-15 | technique | D. Melchin (QuantConnect Research) | 13/12/2024 | Opening Range Breakout for Stocks in Play | C | integral | https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/ |
| PR-16 | retour_experience | mohitbgupta75 (GitHub) | 2026 | zarattini-2023-orb-qqq — réplication et stress test d'exécution | C | integral | https://github.com/mohitbgupta75/zarattini-2023-orb-qqq |
| PR-17 | praticien | Ernie Chan | 13/04/2015 | Beware of Low Frequency Data | C | integral | http://epchan.blogspot.com/2015/04/beware-of-low-frequency-data.html |
| PR-18 | praticien | Ernie Chan | 07/04/2016 | Mean reversion, momentum, and volatility term structure | C | integral | http://epchan.blogspot.com/2016/04/ |
| PR-19 | retour_experience | Ernie Chan | 20/04/2012 | The life and death of a strategy | C | integral | http://epchan.blogspot.com/2012/04/life-and-death-of-strategy.html |
| PR-20 | praticien | Kris Longmore (Robot Wealth) | 24/11/2020 | Trading FX using Autoregressive Models | C | integral | https://robotwealth.com/trading-fx-using-autoregressive-models/ |
| PR-21 | praticien | Kris Longmore (FXEmpire) | 25/07/2025 | How To Trade Forex: A No-Nonsense FX Guide for Retail Traders | C | integral | https://www.fxempire.com/education/article/how-to-trade-forex-a-no-nonsense-fx-guide-for-retail-traders-1536537 |
| PR-22 | praticien | Quantpedia | 13/09/2023 | The Seasonality of Bitcoin | C | integral | https://quantpedia.com/the-seasonality-of-bitcoin/ |
| PR-23 | courtier_donnees | Darwinex | 14/04/2026 | How to improve your DARWIN's capacity: a practical guide | C | integral | https://blog.darwinex.com/how-to-improve-your-darwin-capacity |
| PR-24 | praticien | Cesar Alvarez | 12/07/2017 | Out-of-sample testing and luck | C | integral | https://alvarezquanttrading.com/blog/out-of-sample-testing-and-luck/ |
| PR-25 | contexte | StockCharts ChartSchool | 18/03/2024 | RSI(2) (stratégie de Larry Connors) | C | integral | https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2 |
| PR-26 | praticien | Kevin J. Davey | non daté | 3 Common Mistakes in Algorithmic Trading | C | integral | https://kjtradingsystems.com/3-huge-algo-trading-mistakes.html |
| PR-27 | praticien | Kevin J. Davey | ~2012 | All That Glitters is Gold (webinaire, système or + euro) | C | integral | https://kjtradingsystems.com/EXPO_Glitter_Gold.pdf |
| PR-28 | retour_experience | Istvan O. Schuch Schuch (blog MQL5) | 06/11/2026 | Is your edge real? Testing 49,000 rule variants after spread and swap | C | integral | https://www.mql5.com/en/blogs/post/779464 |
| PR-29 | retour_experience | Richard Baraja (blog MQL5) | 09/12/2026 | A gold scalping model with half a million views, coded step by step | C | integral | https://www.mql5.com/en/blogs/post/783797 |
| PR-30 | retour_experience | Kenichiro Sakamoto (blog MQL5) | 18/08/2026 | A Year of Real-Tick Testing on Gold: Why Most XAUUSD Backtests Flatter You | D | integral | https://www.mql5.com/en/blogs/post/774275 |
| PR-31 | retour_experience | Ngoc Bich Dao (blog MQL5, Harvester Gold) | 07/12/2026 | Why 0ms XAUUSD Backtests Bleed Live | D | integral | https://www.mql5.com/en/blogs/post/783391 |
| PR-32 | retour_experience | Soolmaz Baramakeh (blog MQL5) | 03/12/2026 | Tooraj Scalper MT5 – Gold Scalper Tested on Real Ticks | D | integral | https://www.mql5.com/en/blogs/post/782991 |
| PR-33 | retour_experience | Lo Thi Mai Loan (blog MQL5) | 14/09/2026 | $2.3M in One Mode, 91% Win Rate in Another: The Full Diamond Scalper Backtest | D | resume_abstract (tableau + modes 1-5 et 7) | https://www.mql5.com/en/blogs/post/775822 |
| PR-34 | technique | Zhuo Kai Chen (article MQL5) | 16/01/2025 | Hidden Markov Models for Trend-Following Volatility Prediction | C | integral | https://www.mql5.com/en/articles/16830 |
| PR-35 | technique | Adewumi B. Gbadebo (article MQL5) | 28/09/2026 | Hidden Semi-Markov Models for Duration-Aware Regime Detection in MQL5 | C | integral | https://www.mql5.com/en/articles/24460 |

Répartition : 20 praticien/technique/contexte (16 + 3 + 1), 9 retours d'expérience, 5 podcasts lus via transcription (ou YouTube auto-transcrit), 1 broker, soit 35 sources. Aucune note A dans cet axe : c'est normal pour des praticiens. Les papiers académiques sont traités dans les axes SI et SV.

---

## 2. Fiches par source

### 2.1 Momentum intraday sur indices US — Concretum

**PR-01 — Zarattini, Aziz, Barbon, « Beat the Market » (PDF Concretum avec FAQ, version du 22/09/2025)**

*Logique*
- La « Noise Area » est une zone autour de l'ouverture. Ses bornes viennent de la moyenne sur 14 jours du mouvement absolu ouverture → HH:MM, ajustée du gap de la veille.
- On entre quand le prix sort de la zone. Les décisions ne se prennent qu'à HH:00 et HH:30 ; la première position est prise à 10:00.
- Le stop suiveur est la bande courante combinée au VWAP. La sortie se fait à la clôture.
- Taille = AUM × min(4, 2 % / σ du SPY sur 14 jours) : volatilité visée 2 % par jour, levier plafonné à 4.

*Marché et horizon* : SPY, mai 2007-2024, intraday pur (aucune position overnight).

*Résultats publiés.* Coûts inclus : commission 0,0035 $/action (tarif d'entrée Interactive Brokers) et glissement 0,001 $/action. Le glissement a été mesuré en réel sur plus de 1 000 trades et plus de 50 M$ de notionnel : moyenne ≈ 0,001 $, médiane 0,0005 $.

| Variante | Rendement total | IRR | Vol | Sharpe | Hit | MDD | Trades |
|---|---|---|---|---|---|---|---|
| Stop à la bande opposée | 178 % | 6,2 % | 10,9 % | 0,61 | 54 % (jours) | 21 % | 5 494 |
| Bande courante + VWAP | 380 % | 9,7 % | 7,7 % | 1,24 | 43 % (jours), 37 % (trades) | 12 % | 7 668 |
| Idem + taille dynamique | 1 985 % | 19,6 % | 14,3 % | 1,33 | 43 % | 25 % | 7 668 |
| SPY buy & hold | 227 % | 7,2 % | 20,2 % | 0,45 | 54 % | 56 % | — |

- Variante bande courante + VWAP : 1,8 trade par jour et 0,09 $ de gain moyen par action. Le skew passe de −1,24 à 1,29 et le pire jour de −10,3 % à −4,8 %.
- Version dynamique : alpha annuel 19,6 %, bêta −0,07.

FAQ (données jusqu'à décembre 2024) :
- Version dynamique : rendement total 2 382 %, IRR 19,9 %, Sharpe 1,35.
- Stop VWAP seul : Sharpe 1,17, avec 6 728 trades contre 7 964.
- Lookback « optimal » de 90 jours : Sharpe 1,35 → 1,50. Multiplicateur de volatilité optimal 1,5 : → 1,55. Les auteurs s'en servent comme argument contre la sur-optimisation.
- Modèle d'impact I-Star (Kissell) : Sharpe 1,17 au lieu de 1,33, alpha annuel « well above 15 % ».
- Futures : 33 marchés (21 matières premières, 12 indices), janv. 2007-sept. 2024.
  - 2 marchés seulement ont un rendement total négatif.
  - Sharpe moyen 0,60 ; portefeuille diversifié 1,65.
  - S&P 500 : Sharpe 1,32, CAGR 19,8 %, MDD 23 %. Nasdaq : 1,23, 16,8 %, MDD 26 %. S&P 400 : 0,80. Russell : 0,45.
  - Matières premières anonymisées : Sharpe de −0,30 à 1,11.
- ETF et actions liquides 2018-août 2024 (dont BITO, l'ETF bitcoin) : un portefeuille diversifié « would have produced a Sharpe Ratio that exceeds 2 » (graphique seulement, pas de tableau).
- Heures : la tendance paie de 10:00 à midi, marque une pause au déjeuner, puis reprend de 14:00 à la clôture.
- Régime : la régression du rendement journalier de la stratégie sur le RSI(5) du SPY de la veille donne un bêta de −3,25 (bp par point de RSI), p = 0,001. Après une hausse récente, le momentum intraday rapporte moins. Les auteurs l'expliquent par la couverture en gamma des dealers.
- Le VIX ne prédit pas la rentabilité des shorts (p = 0,91).
- Volatilité : le Sharpe monte avec le VIX d'ouverture, environ 1,50 quand le VIX dépasse 6 et 3,50 au-delà de 40 ; il redescend plus haut, faute d'observations.
- Figures de la veille (tableau 5, sur 2 620 jours ; l'ensemble fait 12 bp/jour, t 5,34, hit 43 %, Sharpe 1,7) :

  | Figure | Jours | bp/jour | t | Sharpe |
  |---|---|---|---|---|
  | NR4 (plus petite étendue des 4 derniers jours) | 660 | 22 | 5,14 | 3,2 |
  | NR7 | 367 | 16 | 3,07 | 2,5 |
  | Triangle | 664 | 14 | 3,19 | 2,0 |
  | Jour de tendance | 215 | −2 | −0,24 | −0,3 |

  Les auteurs jugent le trading quotidien inconditionnel plus fiable, mais suggèrent d'augmenter la mise après NR4, NR7 ou Triangle.
- Jour de la semaine (tableau 6) : mercredi 18 bp (t 3,42), jeudi 12 bp (t 2,39), vendredi 13 bp (t 2,39), lundi 9 bp (t 1,84), mardi 9 bp (t 2,00).
- Pires trimestres du S&P 500, stratégie positive à chaque fois :

  | Trimestre | S&P 500 | Stratégie |
  |---|---|---|
  | T4 2008 | −22 % | +16 % |
  | T1 2020 | −19 % | +7 % |
  | T2 2022 | −16 % | +12 % |
  | T4 2018 | −14 % | +31 % |

- Années : 2008 +63,4 %, 2016 −12,8 %, 2017 −6,9 %, 2018 +61,1 %, 2024 +32,2 %, 2025 (janv.-août) +1,0 %.
- Les auteurs déclarent trader une version légèrement modifiée : signaux IQFeed, ordres envoyés via l'API Interactive Brokers depuis MATLAB.

*Limites et points d'attention*
- Ce sont les backtests des auteurs, sans audit indépendant dans ce que j'ai lu.
- Coûts propres à un ETF (commission par action) : il n'y a pas de spread CFD ni de financement.
- Levier possible jusqu'à 4×.
- 2025 est quasi plat et deux années de suite ont été négatives (2016-2017).
- Les commodities sont anonymisées, donc on ne peut pas savoir si l'or en fait partie.
- Co-auteur lié à une société de formation au day trading (Bear Bull Traders). La réplication PR-16 signale ce conflit d'intérêts pour l'autre papier des mêmes auteurs.

*Utilité pour l'EA* : c'est la meilleure candidate (H-PR1). Comme les décisions ne tombent que toutes les 30 minutes, elle est peu sensible au timing tick par tick. Il faut des données M1 propres et un VWAP, qu'on ne peut qu'approximer avec le volume tick des CFD.

**PR-02 — Entretien avec Carlo Zarattini (Concretum, 04/11/2024)**
- Il fait tourner 8 à 9 approches. L'ORB 5 minutes prend la direction de la première bougie et cible les « Stocks in Play » (volume relatif élevé).
- Filtres : par exemple, une divergence S&P 500 / Nasdaq-100 sert à éviter les faux signaux d'ORB.
- Signaux en MATLAB, exécution entièrement automatisée.
- Objectif : environ 10 % par an avec un drawdown faible, sans levier au niveau de chaque stratégie, avec une analyse du pire scénario.
- Chaque nouvelle stratégie passe d'abord en réel avec 100 000 $ pendant six mois.
- Loi des grands nombres : avec 60 % de gagnants à 1:1 et un trade par mois, on a environ 20 % de risque d'une année perdante, d'où « it's better to develop strategies that trade more frequently ».
- « I stopped focusing on fundamentals and news » : selon lui, ces éléments ajoutent du bruit et des biais dangereux aux systèmes automatisés.
- Coûts : non chiffrés. Note C (entretien, pas de données).

**PR-03 — « Improving the Opening Range Breakout Strategy on SPY » (A. Pagani, 08/07/2026) — résumé seulement (article payant)**
- ORB 5 minutes sur SPY, janv. 2008-déc. 2025.
- La version « plain vanilla » échoue une fois déduits commissions et impact.
- Filtres + gestion de position + taille dynamique : CAGR 1,0 % → 12,1 %, Sharpe 0,14 → 0,84, alpha 1,75 % (non significatif) → 12,80 %.
- Coûts : dits inclus (commissions et impact), détails inaccessibles.
- Limite : je n'ai pas pu lire les filtres. Le gain vient de l'ajout de règles, ce qui expose à la sur-optimisation.

**PR-04 — « Can VIX Improve Intraday Trend Following? » (Concretum, 22/07/2026) — résumé seulement**
- Breakout de volatilité intraday sur SPY : 17 % par an net, alpha ≈ 18 %, bêta −0,06.
- Le VIX remplace la volatilité réalisée pour calculer les bandes et la taille. C'est utile s'il n'ajoute pas de retard inutile.
- Testé sur les jours FOMC, CPI, ISM, inscriptions au chômage et NFP.
- Coûts : « net » selon le résumé. Le VIX n'est de toute façon pas directement disponible dans MT5 chez la plupart des brokers CFD.

### 2.2 Coûts, vitesse, « speed limit » — Carver et Davey

**PR-05 — Carver, « Can I build a scalping bot? » (05/05/2025)**

*Logique*
- Un bracket d'ordres limites symétriques à ± (R/2)·F autour du prix (F = 0,75), où R est l'étendue haut-bas sur un horizon H.
- Stop à (R/2)·K du prix initial, avec K > F.
- Cible : retour à la moyenne à 2-30 minutes, qui d'après Safari & Schmidhuber marche le mieux à 4-8 minutes.

*Simulation (pas un backtest)*
- Rendements iid, volatilité annualisée 20 % ramenée à une journée de 8 h, soit 71,25 points d'indice de volatilité quotidienne.
- Ticks toutes les 10 secondes, 5 000 jours simulés.
- Paramètres du micro S&P (MES) : multiplicateur 5 $, tick 0,25, commission 0,25 $ et autant pour annuler un ordre (c = 0,05).

*Résultats (unité : risque quotidien d'un contrat = 356,25 $)*
- Sans coûts, H = 300 s : K = 1,25 → −0,4 ; K = 0,85 → +0,36, avec un Sharpe journalier proche de 1 (« annualises to nearly 15 »).
- Avec coûts : H = 300, K = 1,25 → −0,60 ; H = 300, K = 0,85 → 0,044. L'auteur écrit « we lose 1 − (0.044/0.36) = 78% of our gross returns to costs ». **Calcul personnel : 1 − 0,044/0,36 = 0,878, soit environ 88 %.** Dans les deux cas, on est bien au-delà de la limite d'1/3.
- Sharpe annualisé avec coûts (lignes = H en secondes, colonnes = K) :

  | H \ K | 0,8 | 0,85 | 0,92 | 1,0 | 1,25 |
  |---|---|---|---|---|---|
  | 120 | 28,8 | 11,4 | −6,0 | −17,7 | −29,7 |
  | 300 | 13,9 | 1,77 | −7,5 | — | −14,6 |
  | 900 | 3,24 | −1,98 | — | — | −5,9 |

  Cases « — » : non publiées par l'auteur. Pour H = 300, le texte confirme que la dernière valeur correspond à K = 1,25. Pour H = 900, trois valeurs sont publiées sans que la colonne soit précisée : je les attribue à K = 0,8 / 0,85 / 1,25 d'après le tableau des écarts-types (calcul personnel). Lignes publiées mais omises ici : H = 240 → 17,0 / 3,8 / −7,7 / −14,1 / −17,7 ; H = 600 → 6,3 / −1,53.

- Hypothèses de remplissage (Sharpe annualisé, colonnes H/K = 120/0,8, 300/0,8, 900/0,8, 120/0,85, 300/0,85 ; autre tirage que le tableau précédent, les chiffres ne se comparent qu'entre eux ; variantes CLS2/CPS2 à glissement des deux côtés omises : 32,2 / 15,4 / 3,7 / 16,5 / 4,1 et −115 / −66 / −34 / −109 / −56) :

  | Hypothèse | 120/0,8 | 300/0,8 | 900/0,8 | 120/0,85 | 300/0,85 |
  |---|---|---|---|---|---|
  | Sans coûts | 48,6 | 23,9 | 7,5 | 29,6 | 10,4 |
  | CL (coûts, stop au niveau) | 28,9 | 14,1 | 3,2 | 11,9 | 2,5 |
  | CLS (stop au niveau + glissement) | 7,0 | 2,9 | −1,7 | −7,2 | −6,2 |
  | CP (stop au prix suivant) | −120 | −69 | −35 | −114 | −59 |
  | CPS (prix suivant + glissement) | −129 | −75 | −38 | −123 | −64 |

- Pour garder au moins 10 ticks entre l'objectif et le stop, il faut H = 900 et K = 0,87. C'est la version tradée en réel sur le S&P.
- **« Postscript: It didn't work »** : essai de « a couple of days ». Carver note qu'il faudrait essayer sur des instruments moins liquides, à spread plus large, puisqu'en remplissage passif on encaisse le spread.

*Commentaires de lecteurs*
- Un lecteur a testé sur données 1 minute réelles de futures. Si l'on suppose que l'objectif est touché avant le stop dans la barre, le Sharpe vaut environ 8 ; dans le cas inverse, environ −9.
- La performance positive du scénario CLS sur données iid est un artefact : en arrondissant les prix au tick, on crée un rebond bid-ask. Carver : « that's why the (phantom) performance of CLS only appears at the shortest time periods ».
- Un autre lecteur trouve un Sharpe de 1,4 sans coûts sur 5 ans de barres 10 secondes du NQ (H = 900, K = 0,87).

*Utilité* : c'est le cas d'école du scalping par ordres limites. Pour un particulier en CFD, sans priorité dans la file d'attente, c'est un contrôle négatif (H-PR5).

**PR-06 — Carver, « Very slow mean reversion… trading at different speeds » (04/03/2025)**

Carte des horizons, d'après Safari & Schmidhuber :
- au-delà de 2 ans, retour à la moyenne ;
- de 1 heure à 2 ans, la tendance marche ;
- de 2 à 30 minutes, retour à la moyenne, au mieux à 4-8 minutes.

Ce que Carver en retient pour trader :
- « One hour to several days: Nothing » (du moins pas en momentum ni en retour à la moyenne purs) ; « 1 hour to a few hours: … can't overcome the tick size effect. Avoid ».
- « Less than a 30 minute horizon: Mean reversion — the faster the better, but only with limit orders and with great care ». Sur ce créneau, « There is no possibility that you would be able to overcome trading costs unless you were passively filled ». Stratégie à skew négatif.

Coûts :
- Le future d'indice le moins cher coûte environ 0,2 bp en ordre au marché, soit environ 1 bp en unités de Sharpe (vol 20 %).
- Avec un budget de coûts de 0,07 de Sharpe (1/3 de 0,22), on pourrait trader « a couple of times a day » sur ce seul instrument.
- Le future médian coûte environ 20 fois plus et demande une détention d'environ deux semaines.
- En remplissage passif, on s'expose à la sélection adverse. Les meilleurs instruments pour un retour à la moyenne rapide pourraient être ceux à spread large.

Mea culpa : les stratégies de retour à la moyenne à environ une semaine de son livre AFTS avaient un biais d'anticipation (forward fill implicite) et ne montrent « basically no statistically significant return ».

Retour à la moyenne absolu sur 3 ans : Sharpe −0,48 (médiane par instrument −0,06).

**PR-07 — Carver, « How fast should we trade? » (02/04/2020)**
- « Speed limit » : ne pas dépenser en coûts plus d'1/3 du Sharpe attendu avant coûts. On exprime les coûts en unités de Sharpe (coût / volatilité annuelle).
- Un petit trader paie un demi-spread avec un ordre au marché, environ un quart de spread avec un algorithme simple.
- La loi de gestion active prévoit un Sharpe de 1,68 pour un croisement MAC 2/8, contre 0,07 réellement obtenu : la « largeur » théorique ne se transforme pas en Sharpe réel.
- Le tableau qui relie la taille du stop, en fraction X de la volatilité annuelle, au nombre de trades par an va de X = 0,025 → 97,5 trades/an à X = 1,0 → 1,7 trade/an.
- Un Sharpe raisonnable à attendre est d'environ 0,24 par instrument. Exemple Eurodollar : au maximum environ 9,3 trades par an.
- Pour le trading rapide, les coûts ne se prévoient pas : il faut des chiffres issus de trades réels.

**PR-08 — Top Traders Unplugged SI335 avec Rob Carver (15/02/2025) — transcription lue (passages sur les horizons et les coûts)**
- Moins d'une heure, surtout autour de 5 minutes : retour à la moyenne. « Do not do that » à la légère, cela demande une ingénierie lourde.
- De 1 heure à 1 an : momentum, mais aux horizons courts les coûts le rendent très difficile. Au-delà de 1-2 ans : retour à la moyenne.
- « Test what you trade and trade what you test ».
- Aucun chiffre de performance.

**PR-26 — Kevin Davey, « 3 Common Mistakes in Algorithmic Trading »**
- Erreur 1 : la complexité. « one simple entry rule is typically better than five or ten conditions ».
- Erreur 2 : supposer un trading sans friction. Exemple ES : 20 trades/jour × 15 $ = 300 $/jour avant coûts ; avec 5 $ de commission aller-retour et 1 tick de glissement, on tombe à −50 $/jour. Un système B à 1 trade/jour et 50 $/trade devient le seul valable.
- Point de départ conseillé : 5 $ de commission + 1 à 2 ticks de glissement par aller-retour.
- Erreur 3 : optimiser sur tout l'historique. Il faut un hors-échantillon ou un walk-forward, sachant qu'un hors-échantillon réutilisé n'en est plus un.

**PR-27 — Kevin Davey, « All That Glitters is Gold » (webinaire, ~2012)**
- Processus : idées → faisabilité → optimisation → walk-forward → Monte Carlo → incubation avec petit argent réel → taille normale. « It takes approx 100-200 trading ideas to yield 1 tradable system ».
- Système or + euro : ordres au marché à heure fixe (8:00 ET pour l'or, 8:20 ET pour l'euro), suivi de tendance, sortie temporelle, 4 paramètres. Stop au plus petit de 2 500 $ ou de 2 × ATR(15). « Limit orders can be deceiving ».
- Coûts modélisés : 35 $ par aller-retour (5 $ de commission + 30 $ de glissement).
- Coûts mesurés en incubation sur plus de 60 trades : euro 15,2 $, or 38,5 $ (« slightly worse than predicted »), ensemble 30,3 $.
- Résultats présentés comme hypothétiques (courbe 1/2006-7/2012 qui sépare « walkforward development testing » et « real time performance », 1 contrat de chaque, 35 $ de coûts inclus) : 248 215 $ au total, toutes les années positives (2008 : or +130 $ seulement). Win rate inférieur à 45 % pour chaque marché. Drawdown en trades clôturés de 25 855 $ sur l'or et 10 263 $ sur l'euro ; 27 325 $ pour l'ensemble en equity journalière. « Gold System makes very little on Short Side » ; « Walkforward period was primarily uptrend ». Les coûts d'incubation sont étiquetés « Actual (treat as hypothetical) ».
- Monte Carlo : avec 25 000 $ de départ, 29 % de ruine et 44,8 % de drawdown médian ; avec 50 000 $, 2 % et 26,9 %.
- Exemple ES 5 min : « System created in 5 minutes… but will NEVER work in real time ».
- Drapeau : webinaire commercial qui vend le code du système (200 $ de réduction).

### 2.3 Praticiens du court terme (discrétionnaires et systématiques)

**PR-12 — Better System Trader ép. 49, Linda Raschke (2016) — transcription PDF lue intégralement**

Ce qu'elle observe sur les sessions :
- La première heure fait aujourd'hui 60 % de l'étendue du jour sur le S&P, contre 45 % quand elle a commencé.
- Un jour de hausse fait le plus souvent son plus bas 25-30 minutes après l'ouverture. Un jour de baisse fait souvent son plus haut dans les 5-10 premières minutes.
- En cherchant des moments favorables dans la journée de chaque marché : « zero, zippo » significatif. En découpant par ouvertures de session (Asie, Europe, US, après-midi US), le plus haut ou le plus bas de la session tombe autour des 30 premières minutes.
- Les tendances finissent souvent à la clôture européenne (± 30 min). Quatre sessions de tendance consécutives sont rares.

Ce qui marche ou casse :
- Les « simple volatility breakout systems will always have an edge ». Problème : la friction, car on entre dans le sens du mouvement à des moments de moindre liquidité. On ne peut pas y mettre beaucoup de taille et c'est beaucoup de travail.
- Win rate : une cassure de canal avec un très petit objectif donne 70 % de gagnants. Une cassure de barre 15 minutes à certaines heures donne 2 à 4 ticks 85 % du temps (« Are you going to make a living off that? Probably not »). Un nouveau plus haut ou plus bas de taux de variation sur 30 barres donne « 0.5 ATR more in the direction of that about 70 percent of the time ». Un système à 70 % aura six pertes d'affilée à un moment.
- Persistance de tendance : 7 clôtures consécutives du même côté de la SMA 5, ce qui arrive 9-12 fois par an. Entrer à la clôture du jour 7 ne gagne qu'un peu plus d'une fois sur deux, mais sur un panier de 14 marchés ce n'a « never had a losing year » (déclaratif).
- 10 % des trades font environ 60 % des profits. Il faut augmenter le levier quand le volume et l'étendue confirment, et le réduire dans le « low volume chop ».

Méthode :
- Modèles à « no more than two variables and maybe one filter », échantillons de centaines de cas, tests multi-marchés, résultats découpés en segments de 5 et 10 ans. Pour un système, elle développe sur le milieu des données puis teste sur les blocs du début et de la fin.
- Retirer les 3 plus gros gains et les 3 plus grosses pertes pour vérifier la robustesse.
- Stops plus larges qu'avant (3 ATR contre 2,5) parce que les consolidations sont plus bruitées.

Expérience personnelle :
- Son meilleur système, « golf » (S&P, entrée à la clôture, sortie à un montant fixe), a cessé de marcher en 1997 à cause des gaps.
- Elle a dépensé environ 3,5 M$ en infrastructure de trading automatisé avant d'arrêter.
- Elle n'a « never been able to develop a mechanical system that I felt 100 percent confident to trade my own money on ».
- Réseaux de neurones : « pattern classifier », utile pour catégoriser le contexte, pas comme système.

Drapeaux : tout est déclaratif, sans chiffres audités.

**PR-13 — Active Trader, août 2000, entretien de Linda Bradford Raschke (« The rituals of trading »)**
- Sur le S&P, elle tient ses positions environ 10 minutes en moyenne, fait 2 à 6 trades par jour et 90 % au marché. En parallèle, elle garde des positions sur les futures Nasdaq « two weeks or so » (ils « trend more than the S&Ps » mais le spread y était d'environ 1 000 $).
- Règle : plus un marché est volatil, ou plus sa « intraday line » est longue (le chemin total parcouru dans la journée), plus on peut scalper court.
- Marché en tendance avec du volume : ordres au marché. Range ou « chop » : ordres limites, et l'objectif doit être placé à l'avance.
- Scalp de 2 à 4 points sur le S&P : 3 points de risque. Sur la plupart des autres marchés : 500 $ par contrat.
- « Your execution skills account for at least 50 percent of your bottom line ». En range, elle place l'ordre de sortie à l'avance (« If I buy the S&Ps at 1,420, I need to have an offer out there at 1,424 »).
- Sorties en deux morceaux (« I usually do my trades in two pieces… take half off »). Pas d'entrée progressive (« I usually don't average into trades »). Jamais de stop-and-reverse, mais elle cherche les signaux ratés, qui donnent souvent de forts mouvements en sens inverse.
- Beaucoup de traders gagnent le matin et rendent tout dans la dernière heure.
- « Ninety percent of what I do is price-based ». Les indicateurs servent à repérer de nouveaux plus hauts ou plus bas de momentum, signe de continuation ; elle utilise un simple taux de variation. Elle se sert du TICK NYSE comme d'un oscillateur de momentum.
- Pas de chiffres de performance.

**PR-09 — Top Traders Unplugged ép. 75, Barnaby Cardwell (2015) — transcription lue**
- CTA court terme entièrement automatisé : plus de 50 systèmes, environ 60 marchés futures, 3-4 jours de détention moyenne, drawdown visé 10 %, environ 100 M$ gérés, positif chaque année depuis novembre 2008 (déclaratif).
- Entrées : « burst » de momentum intraday suivi d'une pause de consolidation. Stop fixe et sorties temporelles. Les stops qui collent à la volatilité échouent en intraday à cause des faux départs.
- Effets d'ouverture et de gap : point de départ trouvé chez Toby Crabel (« the market moves differently on the open than it does in any other parts of the day »). « Our models have to trade, have to work on all markets… That's how we know our system is robust. »
- « Data is the biggest problem » en intraday (changements de tick, d'horaires, liquidité). Il conteste les backtests qui gagnent beaucoup autour de 13:30 (heure de Londres), heure de publication des chiffres économiques : « Is it realistic we're getting those prices? »
- Déploiement : simulateur, puis « very small size in the real market ». Garde-fous en couches : « We limit the amount of trades we can do per second, or minute, or market ». Au moins deux personnes surveillent l'exécution en permanence (« Anyone who says things don't go wrong with auto-execution is lying »).

**PR-02** (voir 2.1) : incubation de six mois avec 100 000 $ réels.

### 2.4 Opening Range Breakout : réplications et échecs

**PR-14 — L. J. Marx, ORB sur futures Nasdaq-100, pré-enregistré (forum QuantConnect, 22/11/2026)**

*Protocole*
- Règle, mesure et critère fixés avant le premier test.
- Développement sur 2020-nov. 2026. Échantillon 2015-2019 ouvert une seule fois, pour la règle finale.
- 51 variantes, toutes comptées dans le Sharpe déflaté (DSR).
- Chaque règle est comparée à 1 000 tirages de direction aléatoire, mêmes jours.

*Règle finale*
- Direction donnée par la première bougie 5 minutes du QQQ. On ne trade que si le volume des barres 9:31-9:34 est au moins égal à la moyenne des 14 séances précédentes.
- Buy stop au plus haut du range ou sell stop au plus bas, valable jusqu'à 11:30. Stop de l'autre côté du range, sortie à 15:55.
- Risque de 1 % par trade, notionnel au plus 4 × l'equity.

*Résultats en ordres réels QuantConnect*

| Période | Rendement/an | Sharpe (après taux sans risque) | Plus forte perte | Trades |
|---|---|---|---|---|
| 2020-nov. 2026 (MNQ) | 16,8 % | 0,63 | −16,6 % | 649 |
| 2015-2019 (NQ) | −4,0 % | −0,33 | −31,7 % | 426 |
| 2015-nov. 2026 (NQ) | 8,5 % | 0,31 | −31,7 % | 1 073 |

- En développement, la règle bat 99,8 % des tirages aléatoires, mais son DSR vaut 0,83 contre un seuil enregistré de 0,95.
- En test, elle échoue sur les trois critères : Sharpe −0,18 au prix de déclenchement, −0,005 R par trade, et elle ne bat que 30 % des tirages aléatoires. Seules 2017 et 2018 sont positives.
- Autres constats lus dans le post :
  - les 10 meilleurs trades font 66 % du profit ; le trade médian est −1 R ;
  - classées selon l'étendue du jour, les 24 règles de gap perdent 27 bp/jour dans le cinquième de jours le plus calme et gagnent 37 bp dans le plus large ; mais cette étendue n'est connue qu'après la clôture (« cannot be traded ») : le classement montre seulement d'où un avantage devrait venir ;
  - glissement 0,16 R en données minute contre 0,04 R en données seconde ;
  - la version qui prend signal et volume dans les futures a un Sharpe de −0,31 ;
  - le volume de la barre d'ouverture du fournisseur a sauté (×4 en mars 2025, ÷10 en mai 2026).

*Utilité* : c'est le modèle de protocole à copier (pré-enregistrement, DSR, direction aléatoire, échantillon de test fermé). Et la preuve que l'ORB Nasdaq n'est pas robuste.

**PR-15 — D. Melchin, « Opening Range Breakout for Stocks in Play » (QuantConnect Research, 13/12/2024)**
- Backtest sur la seule année 2016 (drapeau rouge : moins de 2 ans) : Sharpe 2,396 ; 17 des 25 combinaisons de paramètres battent le benchmark.
- Un filtre ATR supérieur à 1 % du prix donne un Sharpe de 2,237, PSR 97 %.
- Statistiques du backtest intégré (Sharpe 2,237, capital 10 M$) : CAR 15,248 %, drawdown 2,3 %, win rate 17 %, ratio gain/perte 6,14, frais 693 808 $, capacité estimée 1,8 M$.
- Commentaires de lecteurs : « The backtest doesn't look good for other years. Does it overfit? » ; un autre juge les coûts difficiles à contenir (« 25% that's only trading 6 symbols ») ; le placement du stop diffère selon que le backtest tourne en résolution minute ou seconde.

**PR-16 — Réplication GitHub de Zarattini & Aziz (2023), ORB 5 min sur QQQ, janv. 2016-févr. 2023**
- Reproduction : 1 775 trades contre 1 795 dans le papier, Sharpe 1,06 contre 1,12.
- Edge brut : 0,070 $/action. Le P&L net devient nul vers 2,2 cents par action de glissement (spread du QQQ ≈ 1 cent).
- Avec glissement (0,02 $ à l'entrée, +0,04 $ sur stop) : 4 860 $ net, Sharpe 0,23, CAGR 2,7 %, MDD 43,9 %.
- Filtre NQ 09:25 (avec glissement) : 0,125 $/action, t = 2,05, Sharpe 0,77, CAGR 15,6 %, MDD 31,1 %.
- Placebo (barre QQQ 09:25) : 0,079 $/action, t = 1,27.
- Buy & hold : Sharpe 0,72. Les intervalles de confiance bootstrap se chevauchent : NQ [0,05 ; 1,41], buy & hold [−0,03 ; 1,47].
- 2022 fait à elle seule 76 % du P&L filtré. L'objectif à +10 R n'est atteint que dans 2-3 % des cas ; environ 75 % des trades sortent au stop.
- Limites signalées par l'auteur : filtre choisi en échantillon, données arrêtées en 2023, conflit d'intérêts des auteurs originaux (formation au day trading).

**PR-03** (voir 2.1) : la version « vanille » échoue nette de coûts ; c'est l'ajout de règles qui la sauve.

### 2.5 Retours terrain MetaTrader 5 (blogs et articles MQL5)

**PR-28 — I. O. Schuch Schuch, « Is your edge real? Testing 49,000 rule variants after spread and swap » (06/11/2026)**

*Quatre règles d'un test honnête*
1. Les coûts viennent du terminal : le plus grand de 1,5 × le spread en direct et du spread de la barre d'entrée, plus la commission et le swap réel (triple le jour de rollover).
2. Règles figées à l'avance : 60 % de l'historique en échantillon, 40 % hors échantillon. On passe si le t hors échantillon vaut au moins 2 et si la moyenne en échantillon est positive.
3. Comparer à une référence : même détention lancée à chacune des autres heures, ou entrée aléatoire avec les mêmes stop et objectif.
4. Les marchés corrélés comptent une seule fois (US500, US100 et US30 regroupés par date).

*Exemples où sauter une règle change le signe*
- Spread instantané contre ticks réels sur les indices synthétiques Drift Switch : sur DSI30, spread moyen 0,069 %, soit environ 9 fois l'instantané. Il s'élargit avec la tendance : 0,038 % quand les 15 dernières minutes ont peu bougé, 0,120 % quand elles ont bougé de plus de 2 écarts-types. DSI30 15 min : +43,6 % brut, −20,6 % net sur 31 jours.
- Swap ignoré : un test or overnight dans le Strategy Tester Deriv (472 nuits, 2023-2026, achat 22:15 serveur, vente 07:00, 0,05 lot) gagne +1 136 $ (t 0,46 : non significatif ; à 17:15 New York l'hiver, cette version entrait avant la réouverture) ; le swap payé sur les mêmes nuits vaut environ 1 590 $, « more than half of the gross gain ». « Without swap the rule looks twice as good as it is. »
- Choisir le meilleur réglage en échantillon : positif hors échantillon seulement 49 % du temps. Même le 1 % des meilleurs Sharpe en échantillon (≥ 3,25) n'est positif hors échantillon que 50 % du temps.
- Sans référence : l'effet « Gotobi » fait +2,20 bp (t 5,1), mais les jours ordinaires font +1,56 bp. Le vrai apport n'est que d'environ 0,6 bp.

*Tournoi Deriv : 49 448 backtests*
- 208 symboles, M15/H1/D1, 13 familles × 96 réglages.
- Toutes les familles perdent en médiane hors échantillon après coûts. La moins mauvaise est le retour à la moyenne RSI(14) (Sharpe médian −0,15). Les pires : continuation de séries (−1,31) et cassure de session (−0,80).
- Les grilles martingale sont positives hors échantillon dans 39 % des cas : elles déplacent le risque vers la queue de distribution.
- 598 réglages significatifs en échantillon ; 36 le restent hors échantillon, contre environ 14 attendus par hasard. 26 de ces 36 sont des Drift Switch qui échouent au test de spread réel.

*Scalping et intraday : 9 marchés FTMO, M1/M5, 2020-oct. 2026*
- Coûts : 1,5 × le spread + commission, soit 0,7 à 1,6 bp par trade. Stop compté en premier en cas d'ambiguïté.
- Momentum intraday (le mouvement de début de séance prédit les 30 ou 60 dernières minutes) : négatif hors échantillon sur 8 marchés sur 9.
- ORB 5/15/30 minutes : faible. Le meilleur est US100 en range 30 minutes, +3,9 bp, t 1,35 ; rien n'atteint t = 2.
- Scalps M5 (cassure de N barres, retour à la moyenne RSI(2), fade du VWAP) : chaque meilleure version en échantillon perd hors échantillon sur les 9 marchés, de −0,2 à −2,0 bp par trade.
- 432 versions en tout : une seule significative en échantillon, aucune hors échantillon.

*Autres familles*
- Smart Money Concepts (BOS, MSS, sweep, FVG, order block) : 21 sur 50 battent l'entrée aléatoire, alors qu'un pile ou face en donnerait 25. Aucune n'est significative (t maximal 1,04). Sur le forex M5 de Deriv, le spread vaut 28-34 % de l'ATR 5 minutes.
- Cassure contre fade de la bougie 1 heure précédente (12 symboles FTMO, mai 2025-oct. 2026, rejoué en M5 avec le spread médian de la barre, 91 943 trades par variante ; extrait de 2 des 5 variantes) :

  | Variante | Win rate | R moyen |
  |---|---|---|
  | Cassure, stop au bord opposé, objectif 1 R | 48,6 % | −0,057 |
  | Fade, stop d'un range, objectif au milieu | 63,1 % | −0,051 |

  Le fade est le miroir de la cassure : le fade « objectif au bord opposé » (−0,044 R) et la cassure « stop au bord opposé » (−0,057 R) s'additionnent à « minus two spreads » (≈ −0,10 R). « A 63% win rate did not help: the losses were larger than the wins. »
- Effets lents :
  - Lundi long en séance cash sur 6 indices : +7,7 bp, t 2,37 sur 389 lundis ; hors échantillon +8,7 bp, t 2,34. « Small edge, watch ».
  - Achat de creux en tendance haussière (au-dessus de la SMA 200, RSI(2) < 10) : +40,7 bp hors échantillon mais −2,8 bp en échantillon. Une entrée aléatoire les jours de tendance fait aussi bien : c'est un pari sur le marché haussier.
  - Portefeuille de tendance sur 19 marchés : −2,4 %/an, négatif même avant coûts.
  - Paires : −37 bp par trade, t −2,3.
  - Overnight sur indices : de −2,1 à +3,3 bp.
  - Règles de jour, de week-end et de session sur crypto : « All negative after swap and spread ».

*Exécution* : 24 ordres au marché en démo, entrée à moins d'un spread à chaque fois. Forex et or en 0,2-0,36 s aller-retour. Sur les indices à pics, un stop a été exécuté 7 286 points plus loin.

*Le survivant : l'or à 18:00 New York*
- Règle : acheter XAUUSD à 18:00 New York, revendre 9 h plus tard (03:00 New York), du lundi au jeudi soir. Données Deriv, janv. 2011-oct. 2026, après coûts et swap :

  | Échantillon | Trades | Moyenne par trade | t |
  |---|---|---|---|
  | Tout | 2 489 | +2,74 bp | 2,86 |
  | 60 % initiaux | 1 261 | +0,07 bp | 0,06 |
  | 40 % finaux | 1 228 | +5,49 bp | 3,57 |
  | Avant swap | 2 489 | +4,44 bp | 4,63 |

- Par jour d'ouverture : lundi +3,02 bp, mardi +5,58 bp, mercredi −1,07 bp, jeudi +3,46 bp. Le mercredi soir porte le triple swap chez un broker GMT : l'auteur dit que l'exclure y est « a cost rule rather than a curve fit ». Le dimanche est exclu ; l'inclure ferait chuter le résultat à +1,56 bp (t 1,68), et l'auteur reconnaît que ce choix a été fait après avoir vu les données.
- Référence : la même détention de 9 h lancée à chacune des 23 autres heures « never did as well ». Mais les heures voisines sont proches de zéro (17:00 négatif, 19:00 à peine positif) : un pic sur une seule heure peut aussi être un résultat de fouille de données.
- L'effet n'apparaît que vers 2019 et n'est fort que depuis 2021 ; de 2012 à 2018, la simulation à lot fixe est à plat (−106 $ en sept ans). Écart-type d'environ 48 bp par nuit (l'avantage vaut environ 1/17 du bruit).
- Un stop d'urgence de 2 % transforme +1 136 $ en −83 $ (le test Strategy Tester à 22:15 serveur). La simulation monétaire de l'auteur utilise lundi, mardi et jeudi soir avec un stop de 2,3 %.
- Le spread de l'or vaut environ 15 points la majeure partie de la journée, mais 28 à 35 points autour du rollover quotidien sur un broker GMT. La version réelle attend jusqu'à 90 minutes un spread normal.
- Sur un serveur GMT+2/+3, la détention reste dans une seule journée serveur et ne paie aucun swap.

*Checklist et outils*
- Checklist en 7 points : coûts réels, données réservées, référence, indépendance, régime, taille au lot minimal, contrôle réel après 50-100 trades.
- Outils gratuits cités : SessionEdgeTester, SpreadClock, BotWatchdog.

*Note C* : retour d'expérience très détaillé, avec méthode et code publics, mais non revu par des pairs. Aucun produit payant dans l'article. **C'est la source la plus directement transposable à notre EA.**

**PR-29 — R. Baraja, « A gold scalping model with half a million views, coded step by step » (09/12/2026)**
- Codage des règles d'une vidéo YouTube de Brad Goh (The Trading Geek) vue plus d'un demi-million de fois ; l'auteur du blog se dit non affilié.
- Modèle « structure de marché » sur trois unités de temps : H1 pour la direction, M15 pour les zones en partie bon marché ou chère, M5 pour le déclencheur après un sweep. Objectif ≥ 2 R.
- Test : XAUUSD M5 de janv. 2021 à nov. 2026, environ 410 000 barres, spread réel des barres + commission, 1 % de risque, stop compté en premier.
- Entonnoir : 4 387 zones → 2 128 → 579 changements de structure → 247 remplissages → 222 trades (version B) et 118 (version A).
- Version B : 34,7 % de gagnants, +0,1 R, PF 1,00 ; les coûts prennent 8,8 R. Version A : −5,5 R, PF 0,93.
- L'année 2024 fait +12,0 R à elle seule ; 2022 fait −8,7 R et 2023 −6,5 R.
- Contre des entrées aléatoires : 3 tirages sur 10 font aussi bien que la version B, 5 sur 10 que la version A. Aucun avantage distinguable du hasard.
- Drapeau : l'article se termine par la publicité d'un EA payant (« Gold Axe », à partir de 299 $). Le test lui-même est honnête et négatif.

**PR-30 — K. Sakamoto, « A Year of Real-Tick Testing on Gold » (18/08/2026) — D**
- Qualitatif :
  - la fenêtre récente (2023-2026, or en hausse) « is doing most of the work » ;
  - en ticks réels, les retournements intraday punissent les cassures à stop serré et les scalps à petit objectif ;
  - ce qui survit travaille à plus grande échelle (étendues journalières, stops ATR larges) ;
  - plus la fenêtre horaire est fine, plus vite l'effet s'use, et plus les détails de fuseau du broker comptent ;
  - les spreads de l'or varient de plusieurs fois entre brokers et selon l'heure.
- Aucun chiffre. Publicité pour un produit. Note D, mais les constats qualitatifs rejoignent PR-28 et PR-29.

**PR-31 — Ngoc Bich Dao, « Why 0ms XAUUSD Backtests Bleed Live » (07/12/2026) — D (marketing)**
- Arguments :
  - glissement défavorable sur les ordres stop en réel (5-35 ms de transit sur un VPS) ;
  - « 22:00-02:00 Rollover Spread Widening » qui déclenche les ordres stop en attente ;
  - le chop qui fait faire des allers-retours aux décalages fixes en points.
- Résultats annoncés : 6 mois « OOS » (mai-oct. 2026, 100 ms de délai), PF 1,98, DD 1,09 %.
- Drapeaux : fenêtre courte, produit vendu 89 $, chiffres auto-déclarés. On ne retient que les mécanismes : supprimer les ordres en attente pendant le rollover, coupe-circuit sur glissement, paramètres mis à l'échelle de l'ATR.

**PR-32 — S. Baramakeh, « Tooraj Scalper MT5 » (03/12/2026) — D (marketing)**
- Test de deux jours (2-3 déc. 2026) en ticks réels sur XAUUSD M5 : 509 trades, 82,51 % de gagnants, PF 2,23, DD 1,20 %, 50 ms de délai.
- Le texte admet que « Every tick » donnait des chiffres plus hauts.
- Drapeaux : historique ridiculement court, panier de positions fermé sur objectif global, produit vendu. Exemple type de ce qu'il ne faut pas croire.

**PR-33 — Lo Thi Mai Loan, « Diamond Scalper » (14/09/2026) — D (lecture partielle)**
- XAUUSD M1, ticks réels VantageFX, 01/01/2025 à aujourd'hui, 2 % de risque par trade.
- 11 modes : win rate de 82,80 % à 91,29 % (67,26 % pour le mode 11), PF de 1,69 à 4,19.
- Mode 1 : gain moyen 474,38 $ contre perte moyenne −645,41 $, « Sharpe Ratio » MT5 de 93,85.
- Mode 7 : 90,30 % de gagnants, gain moyen 136,23 $ contre perte moyenne −504,78 $, « Sharpe » 36,96.
- Drapeaux : moins de 2 ans de données, toutes prises pendant la hausse de l'or ; perte moyenne bien supérieure au gain moyen (skew négatif) ; « Sharpe » absurdes ; produit vendu. Illustration du piège du win rate.

**PR-34 — Zhuo Kai Chen, « Hidden Markov Models for Trend-Following Volatility Prediction » (article MQL5, 16/01/2025)**
- Croisement de moyennes mobiles 15/25 sur XAUUSD H1, filtré par un HMM gaussien à 2 états (volatilité haute ou basse) appris sur l'écart-type des rendements sur 50 barres. Entraînement en Python, paramètres codés en dur dans l'EA, Viterbi en MQL5.
- Entraînement 2020-2023, test 2024 : le filtre écarte environ 70 % des trades ; PF 1,73 contre 1,48 pour la référence.
- Walk-forward glissant (4 ans d'entraînement, 1 an de test, depuis 2004) : PF 1,10, win rate 32,56 %, gain moyen 11,41 contre perte moyenne −5,01.
- L'auteur reconnaît que l'observation (volatilité glissante) et l'état caché sont corrélés : « similar results might have been achieved by simply using the observation data as filters ».
- Coûts : ceux du testeur, non détaillés. Utile comme gabarit technique, pas comme preuve.

**PR-35 — A. B. Gbadebo, « Hidden Semi-Markov Models for Duration-Aware Regime Detection in MQL5 » (28/09/2026)**
- HSMM à 4 états (TrendUp, TrendDown, Range, HighVolChop) sur 3 indicateurs sans échelle : écart de volatilité réalisée à l'ATR, efficiency ratio de Kaufman, skew des rendements.
- Durées en binomiale négative tronquée à 60 barres. Filtre avant en MQL5 natif, EM en Python hors ligne.
- Garde-fous : contrôle de contrat entre le manifeste et le code, filtre d'hystérésis (3 barres, seuil 0,55), une seule mise à jour par barre fermée.
- Test XAUUSD M5, 01/01-24/08/2026 :

  | Mesure | Valeur |
  |---|---|
  | Résultat net | −672,75 $ |
  | Profit factor | 0,99 |
  | Sharpe | −0,41 |
  | Drawdown | 32,26 % |
  | Trades | 2 336 |

- Les sorties gérées par la durée et le régime sont positives (+16,48 $ en moyenne, 59,3 % de gagnants). Les stops coûtent environ −61 370 $.
- L'auteur publie le résultat négatif tel quel et reconnaît que 8 mois ne suffisent pas.
- Utile techniquement (hystérésis, pas de double comptage de barres, OrderCalcProfit pour la taille), pas comme source d'avantage.

### 2.6 Retour à la moyenne court terme, artefacts de données, chance

**PR-17 — E. Chan, « Beware of Low Frequency Data » (13/04/2015)**
- Le retour à la moyenne sur gap d'ouverture donne en réel bien moins que le backtest. Il faut le vrai prix d'ouverture officiel et envoyer des ordres MOO/LOO avant 9:28.
- Momentum sur futures or (entrée au 95e percentile, sortie au 60e) : Sharpe 1 et APR 18,7 % en données 1 minute (sans coûts, 2010-2013). Le résultat devient négatif en données BBO à la milliseconde, à cause des « flip-flops ».
- Conseil : tester sur plusieurs jeux de barres décalés dans le temps.

**PR-18 — E. Chan, « Mean reversion, momentum, and volatility term structure » (07/04/2016)**
- Exposant de Hurst par fréquence :

  | Instrument | Intraday | Quotidien |
  |---|---|---|
  | SPY | 0,494 ± 0,003 | 0,469 ± 0,007 |
  | USO | 0,515 ± 0,001 | 0,56 ± 0,02 |
  | GLD | 0,505 ± 0,002 | 0,469 ± 0,007 |
  | AUDCAD | — | H = 0,43 |

- Pour l'or : « Momentum strategies on gold may work intraday, but mean reversion strategies certainly work better over multiple days ». La bascule se situe vers 16-32 jours. Un jour de bourse équivaut à environ 10 heures de trading pour le calcul des variances.
- Pas de coûts : c'est une mesure statistique.

**PR-19 — E. Chan, « The life and death of a strategy » (20/04/2012)**
- Achat sur gap baissier des actions du S&P 500 (gap inférieur à −1 écart-type sur 90 jours, sortie à la clôture).
- Du 03/01/2007 au 29/10/2008 : APR 19 %, Sharpe 1,4, MDD 4 %. Ensuite : APR −6 %.
- Règle : réduire le levier quand la durée du drawdown dépasse le maximum vu en backtest.

**PR-20 — K. Longmore (Robot Wealth), « Trading FX using Autoregressive Models » (24/11/2020)**
- AR(10) sur les prix minute d'AUD/USD (exemple de *Machine Trading* de Chan) : profit moyen avant coûts de 0,1 pip par trade.
- La version 10 minutes triple ce chiffre, mais reste loin des coûts.
- L'autocorrélation négative des rendements minute reflète un retournement bruité. Conclusion de l'auteur : « unlikely to yield profit after costs ».

**PR-21 — K. Longmore, « How To Trade Forex: A No-Nonsense FX Guide for Retail Traders » (FXEmpire, 25/07/2025)**
- 70 à 90 % des comptes forex de particuliers perdent. Désavantages d'exécution cités, dont le « last look » (le broker voit l'ordre puis l'accepte, le rejette ou le recote).
- « it makes no sense for retail traders to attempt "scalping" trades in FX. Even if you have an edge, you'll get eaten by costs ». « Trying to scalp retail FX is like trying to perform brain surgery on a roller coaster. » Il recommande des détentions de quelques jours à quelques semaines.
- Spreads : EUR/USD à 0,1 pip pendant le chevauchement Londres-New York (8-12 h EST) ; GBP/USD à 3-5 pips en séance asiatique contre 0,8 pip à Londres.
- Avantages faibles cités :
  - les devises étrangères tendent à s'apprécier contre l'USD pendant les heures ouvrées américaines (bruité, l'auteur a arrêté quand la volatilité FX était faible) ;
  - CHF et JPY se renforcent avant le week-end ;
  - saisonnalité du lait néo-zélandais pour le NZD, Sharpe 0,5.
- Un portefeuille forex à Sharpe 1 est « a win ». Mieux vaut combiner plusieurs avantages moyens.

**PR-24 — C. Alvarez, « Out-of-sample testing and luck » (12/07/2017)**
- Retour à la moyenne sur actions du S&P 500 avec ConnorsRSI, environ 1 000 variantes (AmiBroker, données Norgate). Découpage 1 : échantillon 2007-2016, test 2002-2006. Découpage 2 : échantillon 2002-2011, test 2012-2016.
- Découpage 1 : la variante n°1 en échantillon finit 925e sur 1 000 hors échantillon ; la n°50 finit 138e.
- Découpage 1 : le décile supérieur fait 26,52 % de CAR hors échantillon, soit 3,4 fois une stratégie SPY au-dessus de la MM200. Mais seulement 38 % de ses variantes restent dans les 20 % meilleures (« over a 60% chance of picking a variation that did not pass »), et 4 % tombent dans les 20 % pires.
- Découpage 2 : décile supérieur à 27,59 % de CAR (2,5 fois la référence), 34 % dans les 20 % meilleures, 8 % dans les 20 % pires ; seules 24 % des variantes du top 100 font plus de deux fois la référence, donc 76 % de risque d'en choisir une qui échoue.
- Méthode : juger le concept par décile, pas une variante unique. Une stratégie d'entrées et sorties aléatoires donne une droite de régression « basically flat ».

**PR-25 — StockCharts ChartSchool, « RSI(2) » (Larry Connors, 18/03/2024)**
- Filtre de tendance : SMA 200. Acheter si RSI(2) < 10 (mieux < 5), vendre si > 90 (mieux > 95). Sortie au passage au-dessus ou en dessous de la SMA 5.
- Connors a trouvé que les stops « hurt » la performance sur actions et indices, d'où un risque de gros drawdown.
- Aucun chiffre de rendement, de drawdown ni de coûts (drapeau). PR-28 montre que le RSI(2) en M5 perd hors échantillon sur 9 marchés CFD.

### 2.7 Crypto

**PR-22 — Quantpedia, « The Seasonality of Bitcoin » (13/09/2023)**
- Données horaires Gemini du 09/10/2015 au 30/06/2023, en UTC. Les heures 22:00 et 23:00 sont significativement meilleures, les heures 3:00 et 4:00 les pires.
- Règle : acheter à 21:00 UTC, vendre à 23:00 UTC. Rendement annualisé 40,64 %, MDD −22,7 % (contre plus de −70 % pour le BTC), Calmar 1,79.
- Le vendredi est le meilleur jour, puis le jeudi. Effet plus fort en tendance haussière (prix au-dessus des MM 10/20/50/200).
- Jours de forte volatilité seulement : 37,26 %/an, MDD −18,87 %, Calmar 1,97 (1,96 dans la conclusion).
- **Coûts non mentionnés.** Fenêtre où toutes les grandes places sont fermées.
- Limite : exchange spot, pas un CFD. Contredit par PR-28 (« Crypto weekday, weekend and session rules: All negative after swap and spread », sur CFD Deriv).
- **Calcul personnel** : sur un serveur GMT+2, 21:00-23:00 UTC correspond à 23:00-01:00 heure serveur en hiver. La position traverse donc le minuit serveur et paie un swap. En été (GMT+3), on est à 00:00-02:00, à vérifier selon l'heure exacte du rollover.

### 2.8 Exécution, capacité et infrastructure

**PR-23 — Darwinex, « How to improve your DARWIN's capacity » (14/04/2026)**
- Divergence = écart entre le prix de la stratégie et celui des investisseurs. Les problèmes commencent au-dessus d'environ 1 M de nominal par ordre. Au-delà d'une divergence négative de 0,2 % par mois, il faut agir.
- Conseil 1 : ne pas envoyer pile à l'ouverture de la bougie, où tout le monde se bouscule, d'autant plus que l'unité de temps est longue. Attendre 5 secondes sur le forex, 1-2 secondes sur les actifs liés aux futures (indices, matières premières).
- Conseil 2 : outil de « toxicité » qui mesure ce qu'aurait donné chaque ordre envoyé X secondes plus tard.
- Conseil 3 : fractionner les ordres sans augmenter le levier, ce qui est impossible au lot minimal.
- Conseil 4 : la latence est l'indicateur avancé. Elle fait des pics à l'ouverture des sessions européenne et américaine, aux publications macro et aux débuts de bougie.
- Aucune statistique publiée à l'appui des délais conseillés : note C.

**PR-10 — Flirting with Models S6E5, Macrocephalopod (2023) — transcription YouTube lue (≈ 20 premières minutes + segments sur moyenne fréquence et coûts)**
- « Mid-frequency » : de quelques minutes à quelques semaines. Le glissement peut dominer les coûts d'un ordre de grandeur.
- La loi d'impact en racine carrée crée, en simulation, un paradoxe d'arbitrage.
- Le backtest sert à valider, pas à chercher, et il est toujours optimiste. Il faut réconcilier chaque jour le backtest et le réel.
- Spreads du G10 forex inférieurs à 1 bp. En devises, les avantages sont « very very weak », au point qu'il devient « much easier to fool yourself and just find effects that are not really there ». Les papiers académiques ont 5-10 ans de retard sur l'industrie.
- Pas de chiffres de performance.

**PR-09** (voir 2.3) : garde-fous en couches, vérification des données autour des annonces, glissement réévalué en continu.

### 2.9 Win rate et skew

**PR-11 — Flirting with Models S5E5, David Sun, « Expectancy Hacking » (2022) — transcription partielle (≈ 25 premières minutes)**
- Vente d'options 0DTE sur le SPX, sans signal : le rapport gain/risque est fixé par les stops.
- Le win rate doit dépasser le point mort : risquer 2 pour gagner 1 exige 66,67 %. Le glissement sur les pertes (2,2-2,3 au lieu de 2) déplace ce seuil.
- Pas d'ordres au marché. Un win rate élevé concentre le risque dans la queue de distribution.
- On ne l'utilise que pour illustrer l'arithmétique du win rate. Pas de résultats audités.

---

## 3. Lecture croisée

### 3.1 Coûts et vitesse : convergence quasi totale

| Source | Constat | Chiffre clé |
|---|---|---|
| PR-05 | Scalper limite MES : le coût mange l'essentiel | 78 % du brut perdu selon l'auteur (≈ 88 % recalculé) ; échec réel |
| PR-06 / PR-08 | De 1 h à quelques jours : rien en momentum ni retour à la moyenne purs ; sous 30 min : seulement en remplissage passif | Coût du future le moins cher ≈ 0,2 bp ; future médian environ 20 × |
| PR-07 | « Speed limit » : coûts ≤ 1/3 du Sharpe brut | — |
| PR-26 | Scalper ES : +300 $/j → −50 $/j | 5 $ de commission + 1 tick |
| PR-27 | Coût réel mesuré en incubation | Or 38,5 $ contre 35 $ prévus par aller-retour |
| PR-28 | 432 règles intraday : aucune ne survit ; scalps M5 de −0,2 à −2,0 bp | Coûts de 0,7 à 1,6 bp par trade |
| PR-20 | AR minute forex : 0,1 pip avant coûts | — |
| PR-16 | ORB QQQ : nul à 2,2 cents par action | Spread QQQ ≈ 1 cent |
| PR-01 | Momentum intraday : edge ≈ 0,09 $/action (0,18 $ sur les 7 dernières années) | Ne survit qu'avec des coûts ETF très bas |

**Conséquence de conception** : pour chaque symbole et chaque stratégie, l'EA doit calculer le coût aller-retour attendu (spread médian de l'heure + commission + glissement estimé) et le rapporter au gain moyen attendu par trade, issu du backtest. On n'autorise la stratégie que si ce rapport reste sous 1/3 (règle de Carver).

### 3.2 Fiabilité des backtests intraday

Quatre mécanismes peuvent inverser le signe d'un résultat :
1. **Ordre des prix dans la barre** : objectif et stop touchés dans la même barre. Le Sharpe passe d'environ +8 à environ −9 sur données 1 minute réelles selon l'hypothèse (commentaire sous PR-05). Remède : ticks réels ; à défaut, compter le stop d'abord (comme PR-28 et PR-29).
2. **Remplissage du stop** : au niveau, au niveau + glissement, ou au prix suivant. Le Sharpe annualisé passe de +28,9 à −120 (PR-05).
3. **Résolution des données** : minute contre milliseconde pour le momentum sur l'or chez Chan (PR-17) ; minute contre seconde chez Marx, avec 0,16 R contre 0,04 R de glissement (PR-14) ; « Every tick » contre ticks réels (PR-32).
4. **Spread** : l'instantané ou le champ spread de la barre sous-estiment le vrai coût. Le spread s'élargit justement quand la tendance paie (PR-28) et au rollover (PR-28, PR-31).

### 3.3 Ce qui survit, ce qui casse

| Famille | Verdict des praticiens | Sources |
|---|---|---|
| Momentum intraday « Noise Area » sur indices US (détention de quelques heures, décisions toutes les 30 min) | **Meilleure piste** (backtests nets, futures et ETF, nombreuses vérifications de robustesse) ; non testé sur CFD | PR-01, PR-04 |
| Momentum intraday « début de séance → fin de séance » | Négatif hors échantillon sur 8 marchés sur 9 (CFD FTMO) | PR-28 |
| ORB 5-30 min | Fragile, dépendant d'une année (2022) et des coûts ; échec pré-enregistré | PR-03, PR-14, PR-15, PR-16, PR-28 |
| Scalps M1-M5 (cassure, RSI(2), fade du VWAP) | Perdants après spread | PR-28, PR-20, PR-26 |
| Retour à la moyenne rapide par ordres limites (2-30 min) | Possible seulement en remplissage passif, avec une ingénierie lourde ; a échoué en réel chez Carver | PR-05, PR-06, PR-08 |
| SMC et structure de marché codés | Pas mieux que l'aléatoire | PR-28, PR-29 |
| Cassures de volatilité « simples » | « Always have an edge » d'après Raschke, mais friction et peu de capacité | PR-12 |
| Effets de calendrier lents (lundi long) | Petit effet à surveiller | PR-28 |
| Saisonnalités horaires fines (or 18:00 NY, BTC 21-23 UTC) | Effets minces, récents, sensibles à l'heure exacte, au swap et au spread | PR-28, PR-22, PR-30 |

### 3.4 Heures et sessions

Ce que disent les sources :
- L'étendue et les extrêmes se concentrent dans les 30-60 premières minutes de chaque session (PR-12).
- La tendance paie de 10:00 à 12:00 puis de 14:00 à la clôture sur le SPY (PR-01).
- Les tendances finissent souvent à la clôture européenne ± 30 min (PR-12).
- Les spreads s'élargissent au rollover : 28-35 points contre environ 15 sur l'or chez un broker GMT (PR-28).
- La latence fait des pics à l'ouverture des sessions et aux publications macro (PR-23).
- Beaucoup de traders rendent leurs gains de la matinée dans la dernière heure (PR-13).

Traduction en heure serveur pour un serveur « New York close » (New York + 7 h toute l'année ; calcul personnel conforme au principe décrit dans PR-28) :

| Événement | Heure New York | Heure serveur |
|---|---|---|
| Ouverture cash US | 09:30 | 16:30 |
| Décisions Concretum | 10:00, 10:30… | 17:00, 17:30… |
| Sortie avant clôture | 15:55 | 22:55 |
| Clôture cash US | 16:00 | 23:00 |
| Réouverture des métaux | 18:00 | 01:00 |

### 3.5 Le « win rate maximal » demandé par l'utilisateur

Les praticiens sont unanimes : le win rate se règle par la géométrie objectif/stop.
- 2 à 4 ticks 85 % du temps (PR-12) ;
- fade à 63,1 % de gagnants mais R négatif (PR-28) ;
- EA à 82-91 % de gagnants avec une perte moyenne supérieure au gain moyen (PR-33) ;
- point mort à 66,67 % quand on risque 2 pour gagner 1 (PR-11).

Les stratégies qui tiennent le mieux dans les sources lues gagnent entre 32 % et 45 % des trades : 37 % par trade et 43 % par jour pour Concretum, moins de 45 % pour Davey, 32,56 % pour le walk-forward HMM (PR-34). Le modèle or de Baraja (34,7 % à 2 R) montre qu'un win rate bas n'est pas non plus un gage de qualité : il faut regarder l'espérance nette.

**Recommandation** : présenter le win rate comme un paramètre de profil (par exemple un profil « haut win rate » avec objectif proche et stop plus large), en avertissant du skew négatif. Ne jamais l'optimiser seul : optimiser l'espérance nette et le drawdown, puis choisir le profil.

### 3.6 Régimes

- **Praticiens :**
  - réduire l'activité dans le « low volume chop » et l'augmenter quand volume et étendue se dilatent (PR-12) ;
  - le contexte se détecte plus vite à l'œil qu'avec un modèle (PR-12) ;
  - le RSI(5) de la veille prédit négativement le momentum intraday (PR-01) ; le même momentum gagne davantage après un jour NR4 (22 bp/jour contre 12) et quand le VIX d'ouverture est élevé (PR-01) ;
  - les journées calmes sont perdantes pour les règles de gap et d'ORB (−27 bp/jour pour le cinquième le plus calme contre +37 bp pour le plus large), mais l'étendue du jour n'est connue qu'après la clôture : il faudrait un indicateur qui l'annonce à l'avance (PR-14) ;
  - les règles de régime ne marchent que dans leur régime (PR-28).
- **Modèles MT5 :**
  - HMM de volatilité : PF 1,73 contre 1,48 sur une seule année hors échantillon, mais seulement 1,10 en walk-forward depuis 2004 (PR-34) ;
  - HSMM à 4 états : PF 0,99 sur 8 mois (PR-35).
- Conclusion : un filtre de régime simple (volatilité réalisée relative, étendue de l'opening range, RSI court) est à tester comme filtre d'activité. Un classifieur complexe n'a pas, pour l'instant, prouvé qu'il apportait quelque chose.

### 3.7 Processus commun

Chaîne qui revient chez Davey (PR-27), Cardwell (PR-09), Zarattini (PR-02), Marx (PR-14), Schuch (PR-28), Alvarez (PR-24) et Chan (PR-19) :
1. Hypothèse avec un mécanisme, et règles fixées avant le test.
2. Règle la plus simple possible.
3. Coûts réels, ou pessimistes.
4. Échantillon de test fermé et walk-forward.
5. Référence : direction aléatoire ou autres heures.
6. Toutes les variantes comptées (DSR).
7. Résultats par année.
8. Incubation avec peu d'argent réel : 6 mois et 100 000 $ chez Zarattini, au moins 60 trades chez Davey, jusqu'à un nouveau plus haut d'equity chez Cardwell.
9. Contrôle continu de l'écart entre réel et backtest : après 50-100 trades chez Schuch, à la durée de drawdown chez Chan.

---

## 4. Classement des symboles du point de vue des praticiens (CFD MT5, ECN)

| Rang | Symbole (nom typique IC Markets) | Pour | Contre | Preuves | Verdict |
|---|---|---|---|---|---|
| 1 | **US500** (S&P 500) | Momentum intraday documenté sur SPY et le future (Sharpe 1,32-1,35) ; liquidité ; long chemin intraday | Coûts CFD à vérifier ; VWAP sur volume tick ; scalps M5 perdants sur US500 CFD (PR-28) | PR-01, PR-04, PR-12, PR-13, PR-28 | **Prioritaire**, mais seulement en intraday à quelques heures (pas en scalping M1) |
| 2 | **USTEC** (Nasdaq-100) | Momentum future Nasdaq Sharpe 1,23 ; ORB QQQ et NQ étudiés | ORB échoue hors échantillon (PR-14) ; dépend de 2022 (PR-16) | PR-01, PR-14, PR-16, PR-28 | Prioritaire avec US500 ; les deux comptent comme un seul pari corrélé (PR-28) |
| 3 | US30, DE40, UK100 | Diversification de sessions | Indices autres que S&P/Nasdaq anonymisés chez Concretum (Sharpe de 0,16 à 1,09) ; aucun avantage intraday hors échantillon chez Schuch | PR-01, PR-28 | Secondaire : en test, pas en cœur |
| 4 | **XAUUSD** | Légère persistance intraday (H = 0,505) ; seule règle survivante de PR-28 (overnight 18:00 → 03:00 NY) | Mèches, spreads variables, rollover cher, tendance 2023-2026 qui flatte les backtests ; scalping « structure » nul | PR-18, PR-28, PR-29, PR-30, PR-31 | Module séparé, prudent ; pas de scalping à stop serré |
| 5 | BTCUSD | Saisonnalité 21-23 UTC (40,64 %/an sans coûts) | Coûts et swap CFD ; contredit en CFD (PR-28) ; preuve faible | PR-22, PR-28 | Exploratoire uniquement |
| 6 | EURUSD, GBPUSD, USDJPY | Spreads bruts serrés à Londres et New York | « no sense for retail to attempt scalping in FX » ; scalps M5 perdants ; AR minute 0,1 pip | PR-20, PR-21, PR-10, PR-28 | Déconseillé pour du scalping |

---

## 5. Hypothèses candidates (à transmettre aux phases 2 et 4)

**H-PR1 — Momentum intraday « Noise Area » + stop VWAP sur US500 et USTEC**
- *Avantage invoqué* : continuation intraday, liée à la couverture en gamma des dealers d'après les auteurs, plus forte après une baisse récente (RSI(5) bas).
- *Règles de départ* :
  - bandes construites sur la moyenne de |close(HH:MM)/open − 1| sur N jours, ajustées du gap ;
  - décisions à HH:00 et HH:30 entre 10:00 et 15:30 New York ;
  - stop = max(bande, VWAP) pour un long et min(bande, VWAP) pour un short ;
  - sortie à la clôture cash (le papier sort à la clôture ; 15:55 New York = 22:55 serveur dans notre adaptation, pour éviter l'élargissement du spread de fin de séance — à tester) ;
  - taille visant 2 % de volatilité quotidienne, levier plafonné.
- *Paramètres à explorer en zones (pas en optimum)* : lookback de 14 à 90 jours ; multiplicateur de 1,0 à 1,5 ; option de filtre RSI(5) ; option de pause au déjeuner (12:00-14:00 NY).
- *Fréquence* : environ 1 à 2 trades par jour et par indice. *Unité de temps* : M1 pour les bandes et le VWAP, décision toutes les 30 min.
- *Sensibilité aux coûts* : moyenne à forte (edge de l'ordre de quelques bp par trade). Le test doit inclure le spread réel de l'heure et la commission.
- *Preuves* :
  - pour : PR-01 (SPY 2007-2024, Sharpe 1,33 net ; future S&P Sharpe 1,32 ; Nasdaq 1,23), PR-04 (17 %/an net) ;
  - contre : PR-28 (une définition voisine échoue sur CFD), années 2016 (−12,8 %) et 2017 (−6,9 %) négatives, 2025 quasi plat (+1,0 % de janvier à août).

**H-PR2 — ORB 5/15/30 min filtré, sur USTEC et US500 (secondaire, ou filtre de H-PR1)**
- *Règles* :
  - direction de la première bougie, ordre stop au bord du range valable jusqu'à 11:30 NY ;
  - stop de l'autre côté, sortie à 15:55 ;
  - filtre de volume relatif (volume tick des 4 premières minutes ≥ moyenne de 14 séances) ;
  - filtre d'accord entre US500 et USTEC ;
  - filtre d'étendue : éviter les journées calmes.
- *Fréquence* : au plus 1 trade par jour. *Sensibilité aux coûts* : très forte (point mort à 2,2 cents par action sur QQQ ; glissement de stop de 0,04 à 0,16 R selon la résolution).
- *Preuves* :
  - pour : PR-03 (Sharpe 0,14 → 0,84 avec filtres), PR-16 (filtre NQ, t = 2,05), PR-02 ;
  - contre : PR-14 (échec hors échantillon pré-enregistré), PR-28 (t ≤ 1,35), PR-15 (une seule année).

**H-PR3 — XAUUSD : module de session prudent**
- *a)* Règle overnight « réouverture des métaux » : achat à 18:00 New York (01:00 serveur), vente à 03:00 New York (10:00 serveur), du lundi au jeudi soir ; variante à tester sans le mercredi, comme dans la simulation monétaire de l'auteur. On attend que le spread redevienne normal (jusqu'à 90 min). Stop d'urgence large : l'auteur utilise 2,3 %, alors qu'un stop de 2 % a détruit le résultat dans son test au Strategy Tester. La règle s'écrit en heure de New York, pas en heure serveur fixe.
- *b)* Test d'un momentum intraday de type « Noise Area » sur l'or pendant la séance de Londres et de New York (H = 0,505 intraday).
- *Sensibilité aux coûts* : forte. *Preuves* : PR-28 (+2,74 bp par trade, t 2,86, effet depuis 2019-2021), PR-18 ; contre : PR-29, PR-30.
- Ce n'est pas du scalping. À présenter comme module de diversification, sous réserve de validation.

**H-PR4 — Saisonnalité BTCUSD 21:00-23:00 UTC (exploratoire)**
- Long seulement, éventuellement filtré par la tendance (prix > MM50) ou une volatilité au-dessus de sa médiane sur un an.
- Preuve faible : PR-22 sans coûts, contredit par PR-28. À ne tester que si le spread et le swap BTC du broker le permettent (attention au passage de minuit serveur l'hiver).

**H-PR5 — Contrôle négatif : retour à la moyenne rapide par bracket d'ordres limites (2-30 min) sur indices**
- À coder dans le banc de test pour vérifier que le moteur de simulation ne crée pas de profits fantômes (rebond bid-ask, ordre intra-barre). Preuves : PR-05, PR-06. Si ce contrôle sort très positif en ticks réels, le moteur ou le modèle de remplissage est suspect.

**H-PR6 — Filtre de régime « participation / volatilité » (transversal)**
- Variables candidates : étendue de l'opening range rapportée à sa moyenne sur 14 jours, volatilité réalisée relative, RSI(5) de la veille (Concretum), figure NR4/NR7 de la veille (Concretum), efficiency ratio (PR-35).
- But : moduler la taille ou couper l'activité dans le chop calme, pas prédire la direction.
- Preuves : PR-01 (RSI(5), p = 0,001 ; NR4 22 bp/jour, t 5,14, contre 12 bp inconditionnel ; Sharpe plus élevé quand le VIX est haut), PR-14 (cinquième de jours calme négatif, mais classement fait après la clôture), PR-12, PR-34 (faible).
- Attention : les figures de la veille et le VIX ont été testés par les auteurs sur le même échantillon que la stratégie. Ce sont des pistes de modulation, à revalider hors échantillon.

**H-PR7 — Module d'exécution et de budget de coûts (transversal, obligatoire)**
- Pas d'entrée si le spread courant dépasse k × le spread médian de l'heure (k de 1,5 à 2).
- Pas d'entrée ni d'ordre en attente pendant la fenêtre de rollover.
- Délai de 1-2 s après l'ouverture de barre (indices) ou de 5 s (forex).
- Stop compté en premier dans les tests.
- Budget de coûts ≤ 1/3 du gain brut attendu.
- Arrêt automatique si, après 50-100 trades réels, la moyenne par trade sort de l'intervalle du backtest, ou si la durée du drawdown dépasse le maximum historique.
- Preuves : PR-07, PR-23, PR-28, PR-19, PR-31.

**H-PR8 — Biais du lundi long en séance cash (petit effet, à surveiller)**
- +7,7 bp, t 2,37 sur 389 lundis (6 indices groupés par date) ; hors échantillon +8,7 bp, t 2,34 (PR-28).
- Usage possible : biais de taille ou de direction pour H-PR1 le lundi, à valider.

---

## 6. Pièges et garde-fous (checklist pour le code et les tests)

1. **Ambiguïté intra-barre** : tester en « Every tick based on real ticks » ; à défaut, compter le stop d'abord (PR-05, PR-28, PR-29).
2. **Remplissage du stop** : modéliser du glissement sur les stops ; le Sharpe peut passer de +28,9 à −120 (PR-05).
3. **Spread réel** : utiliser le spread des ticks, pas un instantané. Prendre au moins 1,5 × le spread en direct ; le champ spread de la barre est un minimum (PR-28).
4. **Rollover** : spreads doublés autour du rollover sur l'or (28-35 points contre environ 15) ; supprimer les ordres en attente (PR-28, PR-31).
5. **Swap et fuseau** : une détention qui traverse le minuit serveur paie un swap, triple le jour de rollover. Écrire les règles en heure de New York ou de Londres et convertir avec les changements d'heure (PR-28).
6. **Historique court et choisi** : refuser tout résultat sur moins de 2 ans, ou pris seulement pendant la hausse de l'or 2023-2026 (PR-32, PR-33, PR-31, PR-15, PR-30).
7. **Win rate marketing** : 80-90 % de gagnants avec une perte moyenne supérieure au gain moyen, ou des « Sharpe » MT5 de 36 à 94, sont des signaux d'alarme (PR-33).
8. **Choisir le meilleur réglage en échantillon** : le n°1 finit 925e sur 1 000 hors échantillon (PR-24) ; même le top 1 % des Sharpe en échantillon n'est positif hors échantillon qu'une fois sur deux (PR-28). Compter toutes les variantes dans le DSR (PR-14).
9. **Marchés corrélés** : US500, USTEC et US30 forment un seul échantillon par date (PR-28).
10. **Référence obligatoire** : direction aléatoire (PR-14, PR-29) ou même détention aux autres heures (PR-28).
11. **Biais d'anticipation** : forward fill implicite (PR-06) ; variables du filtre de régime corrélées à l'état (PR-34) ; ne jamais calculer un indicateur avec la barre en cours.
12. **Profits fantômes à très haute fréquence** : rebond bid-ask créé par l'arrondi au tick (PR-05).
13. **Données du fournisseur** : sauts de volume (×4, ÷10) (PR-14) ; un volume tick CFD n'est pas un volume de bourse.
14. **Timing d'envoi** : ne pas envoyer pile à l'ouverture de barre (PR-23).
15. **Lot minimal** : un avantage mince demande un compte assez gros, environ 3 000 $ par lot de 0,01 pour 1 % de risque par nuit sur l'or (PR-28).
16. **Stop d'urgence trop serré** : il détruit l'avantage (+1 136 $ → −83 $) (PR-28).
17. **Ordres limites en backtest** : le remplissage n'est pas garanti (« Limit orders can be deceiving », PR-27) et il y a sélection adverse (PR-06).
18. **Une seule année fait tout** : regarder les résultats par année. 2022 fait 76 % du P&L (PR-16), 2024 fait +12 R (PR-29).
19. **Surveillance** : l'EA peut s'arrêter sans prévenir (PC en veille, déconnexion, trading algorithmique désactivé). Prévoir un chien de garde et des alertes (PR-28).
20. **Complexité** : au plus 2 variables + 1 filtre par module (PR-12) ; une règle d'entrée simple vaut mieux que 5 à 10 conditions (PR-26).

---

## 7. Échecs documentés (mémoire du projet)

- Carver, bot de scalping MES (H = 900, K = 0,87) : « It didn't work » après deux jours de réel (PR-05).
- Carver, stratégies de retour à la moyenne à environ une semaine du livre AFTS : biais d'anticipation, pas de rendement significatif (PR-06). Retour à la moyenne absolu sur 3 ans : Sharpe −0,48 (PR-06).
- Chan, achat sur gap : APR 19 % (2007-oct. 2008) puis −6 % (PR-19). Retour à la moyenne sur gap d'ouverture bien plus faible en réel ; momentum or à Sharpe 1 en données 1 minute, négatif en données milliseconde (PR-17).
- Marx, ORB NQ : en développement 16,8 %/an, Sharpe 0,63 ; en test 2015-2019 −4,0 %/an, Sharpe −0,33, échec sur les 3 critères (PR-14).
- ORB Stocks in Play QuantConnect : une seule année (2016) ; les lecteurs disent que les autres années sont mauvaises (PR-15).
- ORB QQQ avec glissement : Sharpe 0,23, CAGR 2,7 %, MDD 43,9 % (PR-16).
- ORB SPY vanille 2008-2025 : CAGR 1,0 %, Sharpe 0,14 nets (PR-03).
- AR(10) AUD/USD minute : 0,1 pip par trade avant coûts (PR-20).
- Schuch :
  - 432 règles intraday, aucune significative hors échantillon ;
  - momentum début → fin de séance négatif sur 8 marchés sur 9 ;
  - SMC pas mieux que l'aléatoire ; cassure et fade autour de −0,05 R ;
  - portefeuille de tendance −2,4 %/an ; paires −37 bp ;
  - règles de session crypto négatives (PR-28).
- Baraja, modèle de scalping or « structure » : PF 1,00 et 0,93, entrées aléatoires équivalentes (PR-29).
- HSMM XAUUSD M5, janv.-août 2026 : −672,75 $, PF 0,99, drawdown 32,26 % (PR-35).
- Raschke : système « golf » cassé en 1997 (gaps) ; environ 3,5 M$ d'infrastructure automatisée abandonnée (PR-12).
- Davey : système ES 5 min construit en 5 minutes, « will NEVER work in real time » (PR-27).

---

## 8. Chiffres clés

| Quoi | Valeur | Source |
|---|---|---|
| Momentum intraday SPY, version dynamique, 2007-2024, net de 0,0035 + 0,001 $/action | Sharpe 1,33 ; IRR 19,6 % ; vol 14,3 % ; MDD 25 % | PR-01 |
| Momentum intraday, bande courante + VWAP | 7 668 trades ; 1,8 trade/jour ; hit 37 % par trade ; 0,09 $/action | PR-01 |
| Momentum intraday sur futures, janv. 2007-sept. 2024 | S&P 500 Sharpe 1,32 ; Nasdaq 1,23 ; portefeuille de 33 marchés 1,65 | PR-01 |
| RSI(5) de la veille contre rendement du momentum intraday | Bêta −3,25 bp par point ; p = 0,001 | PR-01 |
| ORB SPY 2008-2025, vanille → amélioré | CAGR 1,0 % → 12,1 % ; Sharpe 0,14 → 0,84 | PR-03 |
| Scalper MES : part du brut perdue en coûts (H = 300, K = 0,85) | 78 % selon l'auteur (0,36 → 0,044 unité de risque/jour ; 88 % recalculé) | PR-05 |
| Scalper MES : Sharpe selon le remplissage du stop (H = 120, K = 0,8) | +28,9 (au niveau) contre −120 (prix suivant) | PR-05 |
| Ordre intra-barre, données 1 min réelles (commentaire) | Sharpe ≈ 8 (objectif d'abord) contre ≈ −9 (stop d'abord) | PR-05 |
| Scalper ES de Davey : 20 trades/jour × 15 $ | +300 $/jour → −50 $/jour après 5 $ + 1 tick | PR-26 |
| Coût réel en incubation (plus de 60 trades) | Or 38,5 $ ; euro 15,2 $ ; ensemble 30,3 $ par aller-retour (35 $ prévus) | PR-27 |
| Idées nécessaires pour un système tradable | 100-200 | PR-27 |
| ORB NQ pré-enregistré, test 2015-2019, ordres réels | −4,0 %/an ; Sharpe −0,33 ; 426 trades | PR-14 |
| ORB NQ, Sharpe déflaté en développement | 0,83 contre un seuil de 0,95 (51 variantes) | PR-14 |
| Glissement de stop, données minute contre seconde | 0,16 R contre 0,04 R | PR-14 |
| ORB QQQ, glissement au point mort | ≈ 2,2 cents par action | PR-16 |
| Règles intraday CFD testées (9 marchés, 2020-2026) | 432 versions, 0 significative hors échantillon ; scalps M5 de −0,2 à −2,0 bp/trade | PR-28 |
| Meilleur ORB CFD | US100 range 30 min, +3,9 bp, t 1,35 | PR-28 |
| Or 18:00 → 03:00 NY, 2011-2026, après coûts et swap | +2,74 bp/trade, t 2,86, 2 489 trades | PR-28 |
| Spread XAUUSD broker GMT : normal contre rollover | ≈ 15 contre 28-35 points | PR-28 |
| Meilleur réglage en échantillon positif hors échantillon | 49 % (top 1 % des Sharpe ≥ 3,25 : 50 %) | PR-28 |
| Variante n°1 en échantillon, rang hors échantillon | 925e sur 1 000 | PR-24 |
| Hurst intraday contre quotidien, GLD | 0,505 ± 0,002 contre 0,469 ± 0,007 | PR-18 |
| Hurst intraday contre quotidien, SPY | 0,494 ± 0,003 contre 0,469 ± 0,007 | PR-18 |
| Part de l'étendue du jour faite dans la première heure (S&P) | 60 % (contre 45 % auparavant) | PR-12 |
| BTC long 21-23 UTC, 2015-2023, sans coûts | 40,64 %/an ; MDD −22,7 % ; Calmar 1,79 | PR-22 |
| Achat sur gap de Chan avant et après publication | APR 19 % → −6 % | PR-19 |
| Délai d'envoi conseillé après l'ouverture de barre | 5 s forex ; 1-2 s indices et matières premières | PR-23 |
| Point mort à 2 contre 1 | 66,67 % de gagnants | PR-11 |

---

## 9. Questions ouvertes

1. Le momentum « Noise Area + VWAP » survit-il aux coûts CFD d'IC Markets Raw sur US500 et USTEC (spread aux heures de décision, commission éventuelle), avec un VWAP calculé sur le volume tick ? Il faut le tester sur ticks réels, au moins sur toute la profondeur disponible chez le broker.
2. Comment réconcilier Concretum (PR-01) et l'échec du « momentum intraday » chez Schuch (PR-28) ? Les définitions diffèrent : bandes de bruit avec détention de plusieurs heures d'un côté, rendement du début de séance qui prédit la dernière demi-heure de l'autre. Il faut répliquer exactement les règles de PR-01 sur CFD.
3. Quelle profondeur d'historique en ticks réels le broker fournit-il pour US500, USTEC, XAUUSD et BTCUSD ? Les tests « 2021-2026 » mélangent souvent OHLC 1 minute et ticks réels (vu dans d'autres blogs MQL5).
4. Glissement réel des ordres stop à l'ouverture US et aux publications macro sur ces CFD : à mesurer en démo puis sur un petit compte réel (incubation).
5. Effet or 18:00 NY : est-il présent sur les données IC Markets, avec leur heure serveur (pas de swap si GMT+2/+3) ? Et après 2026 ?
6. BTC 21-23 UTC : survit-il au spread et au swap des CFD crypto du broker ?
7. Filtre de régime : un simple filtre « étendue de l'opening range / moyenne » ou RSI(5) suffit-il, ou un HMM apporte-t-il quelque chose une fois contrôlé par les variables brutes (PR-34 suggère que non) ?
8. Comment présenter à l'utilisateur l'arbitrage entre win rate élevé et espérance ou skew (profils .set) ?

---

## 10. Limites de cet axe

- Non lus (pas trouvés ou pas assez de temps) : les livres de Davey, de Raschke (*Street Smarts*) et de Connors (seulement le résumé ChartSchool) ; les transcriptions de Chat With Traders (vues seulement en extraits de recherche, non comptées) ; QuantCon ; l'agrégateur Quantocracy ; le texte complet des deux articles payants de Concretum (PR-03, PR-04) ; le working paper de Marx (seul son post forum est compté).
- Les performances de praticiens (Cardwell, Raschke, Zarattini) sont déclaratives : rien n'est audité ici.
- Les blogs MQL5 notés D servent surtout de contre-exemples, pas de preuves.
- Toutes les sources concernent des futures, des ETF ou d'autres brokers. Aucune ne mesure directement les coûts d'IC Markets Raw : la phase de test devra le faire.
