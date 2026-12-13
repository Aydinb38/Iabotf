# Axe CX : contexte actuel des marchés (décembre 2026)

- **Date de rédaction** : samedi 12/12/2026. Marchés fermés. Les dernières clôtures sont celles du vendredi 11/12/2026.
- **Axe** : contexte actuel. Régimes de volatilité, niveaux de prix, banques centrales et calendrier, changements de structure 2025-2026, marketing des « robots de scalping IA » face aux résultats vérifiés.
- **Contexte projet** : EA MT5 de scalping/intraday pour un particulier, compte CFD ECN de type IC Markets Raw, client résidant dans l'UE (ESMA). Objectif : repérer les couples symbole + stratégie qui gardent une chance réelle d'être rentables après spread, commission et glissement.
- **Méthode** :
  1. Recherche web (Exa, Tavily, WebSearch), puis lecture des pages (Exa web_fetch).
  2. Téléchargement de séries officielles ou brutes : Cboe (VIX, GVZ), FRED (VXN, S&P 500, Nasdaq-100, EUR/USD et USD/JPY H.10), BCE (taux de référence), Twelve Data, Alpha Vantage, CoinGecko.
  3. Calculs en Python : volatilités réalisées, amplitudes journalières, centiles, ratios coût/volatilité. Fichiers de travail hors dépôt, dans le scratchpad de session.
- **Conventions** :
  - Chaque fait porte un identifiant de source `[CX-nn]` (section 1).
  - « **calcul de l'agent** » signale une arithmétique faite par moi à partir de données sourcées. Ce n'est le chiffre d'aucune source.
  - Statut de lecture : `integral` = document lu en entier, au pied de page près. `resume_abstract` = lecture partielle (début ou extrait) ; la partie lue est précisée.
  - Notes de qualité : A = documentation officielle ; B = données officielles, agence de presse ou presse financière majeure, documentation courtier ; C = blog ou analyse sérieuse, retour d'expérience détaillé, données d'agrégateurs commerciaux non officielles ; D = marketing, affirmations invérifiables.
  - Heures en UTC sauf mention contraire. ET = heure de New York : UTC−5 en hiver, UTC−4 en été (à partir du 14/03/2027).

---

## 0. Conclusions en une page

1. **Volatilité actions élevée, en décrue après le choc de novembre.**
   - Le VIX a clôturé à 23,25 le 11/12. C'est le 90e centile des 6 derniers mois (moyenne 17,95 ; médiane 16,68). Le pic de clôture est 35,89 et le pic intrajournalier 40,03, tous deux le 20/11 [CX-47][CX-14].
   - Le VXN (vol implicite du Nasdaq-100) était à 34,14 le 10/12, 94e centile sur 6 mois [CX-48].
   - Le marché des options ne croit pas au rebond. Fin novembre, le skew restait au 78e centile, la vol réalisée du S&P sur 1 mois était de 33 %, et la vol implicite à 1 mois de QQQ se traitait 21 points sous la réalisée [CX-13].
2. **Or : régime de volatilité exceptionnel à l'échelle de la décennie.**
   - GVZ = 29,47 le 11/12. C'est le 97e centile de 2016-2026, dont la médiane est 16,25 (calcul de l'agent sur [CX-47]).
   - Le prix a perdu environ 33 % depuis le record intrajournalier proche de 5 600 $ du 29/01/2026 [CX-20]. Le plus bas 2026 est d'environ 3 430 $ fin novembre [CX-20] (3 426,48 $ le 25/11 selon [CX-49]).
   - L'or se comporte comme un actif risqué. Corrélations sur 3 mois : +0,54 avec le S&P 500, +0,89 avec l'argent, −0,23 seulement avec le DXY [CX-21].
3. **FX : volatilité basse.**
   - Vol implicite à 1 mois le 09/12 : EUR/USD 5,97 %, USD/JPY 6,87 % [CX-25]. Réalisée EUR/USD sur 6 mois : 5,1 % (calcul de l'agent sur [CX-50]).
   - L'euro est au plus bas de l'année : 1,0752 le 10/12 [CX-50], soit environ 1,075 selon les sources [CX-49].
   - USD/JPY est autour de 161, dans la zone où le Japon est déjà intervenu. Le 30/07/2026, l'amplitude a été de 577 pips (calcul de l'agent sur [CX-50]). Pour la BoJ, 170 yens par dollar est le seuil de risque [CX-11].
4. **Bitcoin : krach début décembre, queues épaisses.**
   - −10,3 % le 03/12 et −13,9 % le 04/12, plus bas à 40 832,87 $ le 05/12 (calcul de l'agent sur [CX-49]).
   - −46,6 % depuis le 1er janvier [CX-24].
   - Volatilité réalisée : 72,7 % sur 30 jours [CX-24], 84,7 % selon mon calcul sur [CX-49]. On compte 15 journées « 3 sigma » en 2026, autant qu'en 2016 [CX-23].
5. **Banques centrales : cycle de hausse synchronisé, dû au choc énergétique de la guerre avec l'Iran (depuis fin février 2026).**
   - Fed : 4,00-4,25 % depuis le 09/12 (vote 12-0) [CX-01]. Deux hausses supplémentaires sont projetées pour 2027 [CX-16].
   - BCE : 2,50 → 2,75 % attendu le 17/12 par les 73 économistes interrogés [CX-08].
   - BoE : Bank Rate à 4 %, prochaine décision le 17/12 [CX-09][CX-10].
   - BoJ : 1,25 → 1,50 % attendu à la réunion du 17-18/12 [CX-11].
   - **17-18/03/2027** est une grappe de risque majeure : FOMC le 17, puis BCE, BoE et BoJ le 18 [CX-02][CX-07][CX-10][CX-12].
6. **Structure de marché.**
   - Nasdaq cote 23/5 depuis le 06/12/2026, avec une pause de 20 h à 21 h ET [CX-29].
   - La compensation NSCC tourne en 24x5 depuis le 29/06/2026 [CX-30].
   - CME ouvre les futures et options crypto 24/7 depuis le 29/05/2026 [CX-31].
   - Pour l'ESMA, les « perpétuels » relèvent des mesures d'intervention sur les CFD (levier, marge, protection contre le solde négatif) [CX-32].
   - Aucune règle spécifique aux prop firms dans l'UE, au Royaume-Uni ou aux États-Unis au 04/11/2026 [CX-34].
7. **Coût par rapport à la volatilité (calcul de l'agent, coûts « moyens » publiés par IC [CX-44][CX-45]).**
   - En coût/σ journalier, l'or est environ 8 fois plus favorable que l'EUR/USD : 0,25 % contre 2,0 %.
   - À 1-5 minutes, un aller-retour EUR/USD coûte 33 à 75 % d'un écart-type. Le scalping M1-M5 sur FX majeurs est donc quasi impossible.
   - Sur l'or ou le Nasdaq-100 (coût Fusion pour ce dernier, voir section 8), le coût tombe à 2-4 % d'un σ à 5-15 minutes.
8. **Jours d'événement.** L'amplitude journalière passe à 1,5-2,6 fois la médiane les jours de FOMC, CPI ou NFP. Exemple : EUR/USD le 10/12 (CPI) à 145 pips, 2,64 fois la médiane ; or à 157 $, 1,77 fois (calcul de l'agent sur [CX-49][CX-50]). Les CFD voient leurs spreads s'élargir à 19:00 GMT les jours de FOMC [CX-20].
9. **« Robots IA ».**
   - Promesses typiques de 2026 : « 99,6 % de précision » [CX-36], « 94,7 % » et « 88 % de trades gagnants » [CX-38], « premier robot or vérifié par Claude » [CX-39].
   - Résultats vérifiés : sur 91 EA audités, 28 notés F et 20 notés D ; les profits apparaissent sur des historiques courts, avec du grid [CX-41]. Sur 10 best-sellers, les signaux payants ont tous 0 abonné et environ 80 % du profit tombe dans les 1 à 7 premiers jours [CX-40].
   - Cas réels : une perte = 29 gains moyens [CX-42] ; un compte a perdu 92 % en 7 heures sur une baisse de l'or de 1,78 % [CX-43].
10. **Implications directes pour l'EA.**
    - Calendrier d'exclusion obligatoire.
    - Paramètres exprimés en multiples d'ATR, jamais en $ ou pips absolus, à cause d'un changement de régime de 1,5 à 2 fois.
    - Pas de moyenne à la baisse.
    - Plafond strict de positions simultanées.
    - Vérification systématique du taux de réussite d'équilibre.
    - Priorité à l'or (et éventuellement aux indices US) sur des horizons de 15 minutes à quelques heures, plutôt qu'au FX M1.

---

## 1. Sources (ouvertes et lues dans cette session)

| Id | Date | Titre / émetteur | URL | Catégorie | Note | Lecture (portion) | Drapeaux |
|---|---|---|---|---|---|---|---|
| CX-01 | 09/12/2026 | Fed, « Federal Reserve issues FOMC statement » | https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm | contexte | A | integral | - |
| CX-02 | 12/11/2026 | Fed, calendrier FOMC 2027 révisé | https://www.federalreserve.gov/newsevents/pressreleases/monetary20261112a.htm | contexte | A | integral | - |
| CX-03 | consulté 12/12/2026 | Fed, Meeting calendars (2021-2027) | https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm | contexte | A | resume_abstract (sections 2026, 2025, 2024 lues) | - |
| CX-04 | 10/12/2026 | BLS, CPI novembre 2026 (USDL-26-1764) | https://www.bls.gov/news.release/archives/cpi_12102026.htm | contexte | A | resume_abstract (résumé + Table A + début « Food ») | - |
| CX-05 | consulté 12/12/2026 | BLS, calendrier Employment Situation | https://www.bls.gov/schedule/news_release/empsit.htm | contexte | A | integral | - |
| CX-06 | consulté 12/12/2026 | BLS, calendrier CPI | https://www.bls.gov/schedule/news_release/cpi.htm | contexte | A | integral | - |
| CX-07 | consulté 12/12/2026 | BCE, calendrier du Conseil des gouverneurs | https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html | contexte | A | resume_abstract (12/2026 à 06/2028 lus) | - |
| CX-08 | 09/12/2026 | Reuters (via Investing.com), sondage BCE, I. Ghosh | https://www.investing.com/news/economy-news/ecb-to-hike-rates-on-december-17-and-again-next-quarter-economists-say-reuters-poll-5076229 | contexte | B | integral | - |
| CX-09 | 05/11/2026 | BoE, Monetary Policy Summary et minutes de novembre 2026 | https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes/2026/november-2026 | contexte | A | resume_abstract (résumé entier, minutes jusqu'au §7) | - |
| CX-10 | MAJ 21/09/2026 | BoE, dates MPC 2026-2027 | https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates | contexte | A | integral | - |
| CX-11 | 07/12/2026 | Reuters (via Investing.com), BoJ, L. Kihara et T. Wada | https://www.investing.com/news/economy-news/boj-set-to-raise-rates-in-december-cautious-of-backtoback-hike-sources-say-5070070 | contexte | B | integral | sources anonymes |
| CX-12 | 31/07/2026 | BoJ, calendrier des MPM 2027 (PDF) | https://www.boj.or.jp/en/mopo/mpmsche_minu/m_ref/mref260731a.pdf | contexte | A | integral | - |
| CX-13 | 30/11/2026 | Cboe Insights, « Week of 11/30/2026 », M. Xu | https://www.cboe.com/insights/posts/week-of-11-30-2026-vix-falls-but-the-options-market-isnt-buying-the-rebound/ | contexte | B | integral | émetteur = bourse |
| CX-14 | 07/12/2026 | FXStreet / Sigmanomics, « 2026 year-end volatility outlook » | https://www.fxstreet.com/news/2026-year-end-volatility-outlook-sp-500-russell-2000-and-the-vix-202612070334 | contexte | C | integral | vendeur de signaux |
| CX-15 | 03/12/2026 | IBTimes, VIX « six-session reversal », M. Civita | https://www.ibtimes.com/vix-rare-six-session-volatility-reversal-3810447 | contexte | C | integral | - |
| CX-16 | 11/12/2026 | CNBC, « Stock market news for Dec. 11, 2026 » | https://www.cnbc.com/2026/12/10/stock-market-today-live-updates.html | contexte | B | resume_abstract (7 000 premiers caractères du direct) | - |
| CX-17 | 20/11/2026 | CNBC, « Stock market news for Nov. 20, 2026 » | https://www.cnbc.com/2026/11/19/stock-market-today-live-updates.html | contexte | B | resume_abstract (7 000 premiers caractères) | - |
| CX-18 | 07/10/2026 | portfolio-terminal, « S&P 500 Record High October 6, 2026 », J. Esnault | https://portfolio-terminal.com/blog/sp-500-record-high-october-6-2026 | contexte | C | resume_abstract (résumé + tableau des clôtures) | - |
| CX-19 | 11/12/2026 | Morningstar / Dow Jones, « DAX Ends the Week 2.32% Lower » | https://www.morningstar.com/news/dow-jones/202612115288/dax-ends-the-week-232-lower-at-2531560-data-talk | contexte | B | integral | dépêche automatique |
| CX-20 | 09/12/2026 | Admiral Markets, « Gold Price Today, 9 December 2026 » | https://admiralmarkets.com/analytics/traders-blog/gold-price-today-9-december-2026 | contexte | C | integral (seule la fin de la liste de références est non lue) | courtier CFD, conflit d'intérêts ; texte assisté par outils automatiques |
| CX-21 | 25/11/2026 | GoldSquawk, « Gold is trading like risk, not just rates » | https://goldsquawk.com/opinion/gold-trading-like-risk-not-just-rates | contexte | C | integral | opinion |
| CX-22 | données au 11/12/2026 | Investing.com, GVZ historical data | https://www.investing.com/indices/cboe-gold-volatitity-historical-data | courtier_donnees | B | integral (1 mois affiché) | - |
| CX-23 | 07/12/2026 | CoinDesk, extrêmes du Bitcoin, O. Godbole | https://www.coindesk.com/markets/2026/12/07/bitcoin-s-volatility-is-down-but-tail-risk-isn-t-going-away-here-s-why-it-matters | contexte | B | integral | - |
| CX-24 | 12/12/2026 | YouHodler Blog, BTC price prediction | https://www.youhodler.com/blog/bitcoin-price-prediction-2026-2030 | contexte | C | resume_abstract (début + tableau « Bitcoin Price Today ») | prêteur crypto, prévisions de modèle maison |
| CX-25 | 09/12/2026 | Minkabu FX, vol des options de change (16:28 JST) | https://fx.minkabu.jp/news/386674 | contexte | B | integral | valeurs « de référence » |
| CX-26 | 14/11/2026 | CrossVol Research, EUR/USD et EUR/JPY, D. Djouad | https://newsletter.crossvolresearch.com/p/eur-usd-eur-jpy-forecast-euro-falling-fx-volatility | contexte | C | resume_abstract (7 000 premiers caractères) | newsletter, vue directionnelle |
| CX-27 | données au 11/12/2026 | BCE, taux de référence EUR/USD (4 mois) | https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html | contexte | B | integral | - |
| CX-28 | 11/12/2026 | PriceOfOil.com, actualités Brent | https://priceofoil.com/news?tag=brent | contexte | C | resume_abstract (titres du 11/11 au 11/12) | - |
| CX-29 | consulté 12/12/2026 | Nasdaq, 23/5 Trading Information Hub | https://www.nasdaq.com/23-5-trading | contexte | A | resume_abstract (6 000 premiers caractères, FAQ incluse) | - |
| CX-30 | 29/06/2026 | DTCC, NSCC 24x5 | https://www.dtcc.com/press-releases/2026/nscc-now-live-with-clearing-hours-extended | contexte | A | resume_abstract (environ 6 000 caractères) | - |
| CX-31 | 01/06/2026 | CME Group, crypto 24/7 | https://www.cmegroup.com/media-room/press-releases/2026/6/01/cme-group-announceslaunchof247cryptocurrencyfuturesandoptionstra | contexte | A | integral | communiqué d'entreprise |
| CX-32 | 24/02/2026 | ESMA, CFD et « perpetual futures » | https://www.esma.europa.eu/press-news/esma-news/esma-reminds-firms-their-obligations-under-cfd-product-intervention-measures | contexte | A | integral | - |
| CX-33 | 30/10/2025 | FCA, « investors in CFDs risk losing out on protections » | https://www.fca.org.uk/news/press-releases/fca-warns-investors-cfds-risk-losing-out-protections | contexte | A | resume_abstract (corps entier, notes aux rédactions tronquées) | - |
| CX-34 | 04/11/2026 | semporlabs, « Are prop firms regulated? » | https://semporlabs.com/guides/fintech/are-prop-firms-regulated | contexte | C | resume_abstract (réponse courte + chronologie) | site de marketing pour opérateurs |
| CX-35 | 03/11/2026 | Alberta Securities Commission, alerte « AI trading scams » | https://www.asc.ca/en/news-and-publications/news-releases/2026/11/03-investor-alert-asc-warns-investors-about-ai-trading-scams | contexte | A | integral | - |
| CX-36 | 2026 (déposée après le 29/09/2026) | SEC c. BG Wealth Sharing Ltd et DSJ Exchange (plainte) | https://www.sec.gov/files/litigation/complaints/2026/comp-pr2026-110.pdf | contexte | A | resume_abstract (pages 1-3) | allégations non jugées |
| CX-37 | 2026 (date non visible dans la partie lue) | ASIC, 26-063MR, escroqueries « IA » | https://www.asic.gov.au/about-asic/news-centre/find-a-media-release/2026-releases/26-063mr-asic-ramps-up-action-to-protect-consumers-from-ai-powered-online-investment-scams | contexte | A | resume_abstract (environ 5 500 caractères) | - |
| CX-38 | 11/12/2026 | Business & Accountancy Daily, « Legacy Alpha GPT », J. Grattage | https://www.accountancydaily.co/chancellor-appears-fake-ps8k-investment-ad | contexte | C | integral | - |
| CX-39 | 01/05/2026 (v52.0, MAJ 18/05/2026) | MQL5 Market, « Premium AI Gold Scalper » | https://www.mql5.com/en/market/product/175233 | contexte | D | integral | marketing ; pas de signal réel sur la page ; 490 USD |
| CX-40 | 07/10/2026 | MQL5 Traders' Blogs, audit de 10 EA best-sellers, Phan Van Khoa | https://www.mql5.com/en/blogs/post/777027 | retour_experience | C | integral | petit échantillon, produits non nommés |
| CX-41 | 05/12/2026 | dev.to, audit de 91 EA du MQL5 Market, « crescent » | https://dev.to/crxscent/i-audited-91-mql5-market-expert-advisors-from-their-sellers-own-live-signals-572n | retour_experience | C | integral | outil de l'auteur (stratatester), conflit d'intérêts |
| CX-42 | 21/09/2026 | ForexCracked, revue « Mavrik Scalper EA », « Silent » | https://www.forexcracked.com/forex-ea/mavrik-scalper-ea-free-download-mt5-xauusd-ai-robot-review/ | retour_experience | C | integral | **site diffusant des EA piratés** ; test réel détaillé ; signal à 999 $/mois sans abonné |
| CX-43 | 18/08/2026 | note.com, Kastor, « 10 EAs for a year » | https://note.com/kastor_2501/n/n61b253c36c09?hl=en | retour_experience | C | resume_abstract (jusqu'au §4) | sans affiliation, chiffres Myfxbook selon l'auteur |
| CX-44 | consulté 12/12/2026 | IC Markets (EU) Ltd, Trading Costs | https://www.ic.com/eu/en/trading-pricing/trading-costs | courtier_donnees | B | integral | spreads « moyens » auto-déclarés |
| CX-45 | consulté 12/12/2026 | IC, Help Centre (entité globale, FSA Seychelles) | https://www.ic.com/en/help-resources/help-centre | courtier_donnees | B | resume_abstract (environ 23 000 caractères) | entité non UE |
| CX-46 | consulté 12/12/2026 | IC, Forex Spreads (entité globale) | https://www.ic.com/en/trading-pricing/spreads | courtier_donnees | B | resume_abstract (tables FX ; métaux non lus) | colonnes des majeures incohérentes |
| CX-47 | données au 11/12/2026 | Cboe, VIX_History.csv et GVZ_History.csv | https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv | courtier_donnees | B | integral (fichiers traités) | - |
| CX-48 | données au 11/12/2026 (FX au 04/12) | FRED (St. Louis Fed) : VIXCLS, GVZCLS, VXNCLS, SP500, NASDAQ100, DEXUSEU, DEXJPUS | https://fred.stlouisfed.org/graph/fredgraph.csv?id=VXNCLS | courtier_donnees | B | integral (séries depuis le 01/05/2026) | - |
| CX-49 | 12/12/2026 | Twelve Data : cotations et séries quotidiennes XAU/USD, BTC/USD (+ cotations EUR/USD, USD/JPY) | outil MCP Twelve Data (get_quote, get_time_series) | courtier_donnees | C | integral | agrégateur commercial, non officiel ; barres de week-end sur l'or (artefact) |
| CX-50 | données au 11/12/2026 | Alpha Vantage FX_DAILY EUR/USD (5 000 jours) et USD/JPY (100 jours) | outil MCP Alpha Vantage (FX_DAILY) | courtier_donnees | C | integral | agrégateur commercial, non officiel ; USD/JPY limité à 100 jours |
| CX-51 | 12/12/2026 | CoinGecko, marchés BTC et ETH | outil MCP CoinGecko (get-coin-markets) | courtier_donnees | C | integral | agrégateur commercial, non officiel |

Quota « au moins 6 sources récentes de catégorie contexte » : atteint. 38 sources « contexte », dont 23 datées d'octobre à décembre 2026 et 6 pages officielles consultées le 12/12/2026 ou à données du 11/12/2026 (CX-03, 05, 06, 07, 27, 29). Répartition des notes sur les 51 sources : 18 A, 15 B, 17 C, 1 D.

---

## 2. Régimes de volatilité : niveau actuel et 6 derniers mois

### 2.1 Indices de volatilité implicite

| Indice | Dernier | Moy. 6 mois | Médiane 6 mois | Min-max 6 mois (clôtures) | Centile du dernier | Remarques |
|---|---|---|---|---|---|---|
| VIX (S&P 500) [CX-47] | 23,25 (11/12) | 17,95 | 16,68 | 14,21 (22/09) - 35,89 (20/11) ; intrajournalier 40,03 le 20/11 | 90e (6 mois), 86e (12 mois), 82e (2016-2026) | 10/12 : 26,23 ; 09/12 : 20,73 ; 04/12 : 21,67 ; 03/12 : 18,46 |
| VXN (Nasdaq-100) [CX-48] | 34,14 (10/12) | 26,06 | 25,96 | 19,29 (18/09) - 45,25 (20/11) | 94e (6 mois) | série FRED depuis le 01/05/2026 seulement |
| GVZ (or, options GLD) [CX-47][CX-22] | 29,47 (11/12) | 25,90 | 25,58 | 21,36 (21/10) - 35,84 (25/11) | 90e (6 mois), 73e (12 mois), **97e (2016-2026)** | pic sur 12 mois : 46,02 le 29/01/2026 ; médiane 2016-2026 : 16,25 |
| Vol implicite FX 1 mois [CX-25] (09/12, 16:28 JST) | EUR/USD 5,97 ; USD/JPY 6,87 ; GBP/USD 5,93 ; AUD/USD 7,94 ; EUR/JPY 7,39 | - | - | - | - | à 1 semaine : USD/JPY 7,75, EUR/USD 7,80, au-dessus du 1 mois (courbe inversée par FOMC et BoJ) ; risk reversal 1 mois USD/JPY −1,355 |
| EUR/USD vol 1 mois [CX-26] (13/11) | 6,10 % | moyenne 1 an 5,80 % | - | - | - | « FX vol sleeps » |

Moyennes mensuelles (calcul de l'agent sur [CX-47]) :
- **VIX** : 12/2025 15,1 ; 01/2026 16,2 ; 02 19,2 ; **03 25,6** (début de la guerre fin février) ; 04 19,8 ; 05 17,2 ; 06 17,9 ; 07 17,1 ; 08 15,2 ; 09 15,8 ; 10 16,9 ; **11 23,7** ; 12 (au 11) 21,4.
- **GVZ** : 12/2025 22,8 ; 01 28,3 ; **02 34,3 ; 03 35,9** ; 04 30,4 ; 05 26,0 ; 06 27,4 ; 07 25,2 ; 08 25,7 ; 09 25,3 ; 10 23,0 ; 11 28,0 ; 12 29,7.
- Clôtures du VIX > 30 sur 12 mois : 27/03 (31,05), 30/03 (30,61), 20/11 (35,89). Seule clôture du GVZ > 35 sur 6 mois : 25/11 (35,84).

Centiles servant à calibrer des filtres de régime (calcul de l'agent sur [CX-47]) :
- **VIX, 6 mois** : p10 14,90 ; p25 15,49 ; p50 16,68 ; p75 18,73 ; p90 23,25 ; p95 26,30.
- **VIX, 2016-2026** : p50 16,87 ; p90 26,94 ; p95 30,5.
- **GVZ, 6 mois** : p25 23,95 ; p50 25,58 ; p75 27,23 ; p90 29,51 ; p95 30,73.
- **GVZ, 12 mois** : p90 35,22 ; p95 38,12.
- **GVZ, 2016-2026** : p50 16,25 ; p90 24,46 ; p95 27,65.

### 2.2 Volatilités réalisées (calcul de l'agent, close-to-close annualisé)

| Actif | 1 mois | 3 mois | 6 mois | Source des données |
|---|---|---|---|---|
| S&P 500 | 26,5 % (21 rendements, au 11/12) | 20,7 % | 16,9 % | FRED SP500 [CX-48] |
| Nasdaq-100 | 39,4 % | 31,9 % | 27,4 % | FRED NASDAQ100 [CX-48] |
| XAU/USD | 28,8 % | 25,3 % | 25,1 % (depuis le 02/07) | Twelve Data [CX-49] |
| EUR/USD | 5,7 % | 5,5 % | 5,1 % | Alpha Vantage [CX-50] (H.10 au 04/12 : 6,4 % sur 21 j) |
| USD/JPY | 4,4 % | 5,4 % | 7,9 % (depuis le 27/07, intervention incluse) | Alpha Vantage [CX-50] |
| BTC/USD (√365) | 84,7 % (30 j) | 58,9 % (90 j) | 49,0 % (183 j) | Twelve Data / Binance [CX-49] |

Points de recoupement :
- Cboe donnait 33 % de vol réalisée à 1 mois pour le S&P à la fin novembre [CX-13]. Ma fenêtre au 11/12 (26,5 %) a déjà perdu une partie du choc de début novembre.
- YouHodler donne 72,7 % de vol BTC sur 30 jours au 12/12 [CX-24]. L'écart avec mon 84,7 % vient de la série et de la fenêtre.
- CoinDesk : vol historique BTC moyenne d'environ 49 % en 2026, contre une moyenne 2015-2025 proche de 67 %. Le seuil « 3 sigma » ne vaut plus que 5,1 % de mouvement quotidien [CX-23].

### 2.3 Amplitudes journalières (haut-bas, calcul de l'agent)

| Actif | Moyenne 1 mois | Médiane 1 mois | Moyenne sur environ 5-6 mois | Plus grandes amplitudes récentes |
|---|---|---|---|---|
| XAU/USD [CX-49] | 109,8 $ (2,97 % du prix) | 102,0 $ | 94,6 $ (médiane 88,7 $), depuis le 02/07 | 05/08 202,5 $ ; 19/08 200,2 $ ; 20/11 169,2 $ ; 04/12 158,0 $ ; 10/12 157,0 $ |
| EUR/USD [CX-50] | 67,1 pips | 60 pips | 60,0 pips (médiane 56), 6 mois | 10/12 145 pips ; 17/06 139 ; 23/11 125 ; 01/10 122 |
| USD/JPY [CX-50] | 79,9 pips | 77 pips | 107,5 pips (médiane 88), depuis le 27/07 | **30/07 577 pips** (163,73 → 157,96) ; 03/09 368 ; 31/07 330 |
| BTC/USD [CX-49] | 6,65 % | - | 3,45 % (183 j) | 04/12 −13,9 % en clôture ; 03/12 −10,3 % |

### 2.4 Chronologie des épisodes de volatilité 2026 (sources lues)

- **29/01** : record de l'or, près de 5 600 $ en intrajournalier [CX-20] ; GVZ à 46,02 [CX-47]. L'EUR/USD fait son plus haut annuel le 27/01 : 1,2078 [CX-50] (clôture la plus haute 1,2041 selon [CX-26]).
- **Fin février** : début de la guerre États-Unis/Israël contre l'Iran. Le pétrole prend 30 % depuis [CX-08]. Le VIX moyen de mars est de 25,6 [CX-47]. Le DAX touche son plus bas annuel le 27/03 à 22 300,75 [CX-19].
- **16/09** : première hausse de la Fed en 2026, à 3,75-4,00 %, vote 12-0 [CX-20].
- **06/10** : records du S&P 500 (7 818,93), du Nasdaq-100 (31 224,69) et du Nasdaq Composite (27 599,89), avec le 10 ans à 5,27 % [CX-18].
- **05/11** : le S&P 500 perd 4,36 % et le Nasdaq-100 6,36 % (calcul de l'agent sur [CX-48]).
- **12/11** : record de clôture du DAX à 26 771,88 [CX-19].
- **19-20/11** : introduction en bourse d'Anthropic (+17 % le premier jour, puis −8,5 % le 20/11), rapport sur une enquête de la SEC visant Nvidia, éviction de Jensen Huang, victoires démocrates aux élections de mi-mandat [CX-17].
  - Le 20/11, le S&P perd 3,7 % à 6 910,39 (correction), le Nasdaq-100 5,6 % (marché baissier en intrajournalier). Sur la semaine, le S&P a perdu 8,6 % [CX-17].
  - Le VIX touche 40,03 en intrajournalier [CX-47][CX-14].
- **23-25/11** : l'or COMEX passe de 3 690,40 $ à 3 458,00 $ (−6,3 %), trois fois le mouvement journalier implicite de ±75,81 $ [CX-21]. Le Nasdaq-100 reprend 6,86 % le 23/11 (calcul de l'agent sur [CX-48]).
- **25/11 → 03/12** : le VIX recule de près de 35 % (28,29 → 18,46) [CX-14]. Selon Bilello, c'est la deuxième plus forte baisse sur six séances de l'histoire (−46 %), soutenue par les achats de couverture des teneurs de marché sur les E-mini (effet vanna) [CX-15].
- **03-05/12** : krach du BTC, de 58 934 $ (clôture du 02/12) à un plus bas de 40 832,87 $ le 05/12 [CX-49].
- **04/12** : NFP de novembre à −6 000 (attendu +90 000), révisions de −78 000, chômage à 4,0 % [CX-20]. Le VIX remonte de 17,39 % à 21,67 [CX-14].
- **09/12** : la Fed relève de 25 pb à 4-4,25 % [CX-01] ; deux hausses supplémentaires projetées pour 2027 [CX-16].
- **10/12** : CPI de novembre à −0,1 % sur le mois et +3,7 % sur un an [CX-04]. Nscale suspend un data center lié à Anthropic : le S&P perd 2,91 % (calcul de l'agent sur [CX-48]) et le VIX monte à 26,23 [CX-47].
- **11/12** : Brent à −5,6 %, 85,11 $ (plus bas depuis août), après le remplacement de Netanyahou par Eisenkot et un vote de la Chambre des représentants pour encadrer la guerre avec l'Iran [CX-28].

---

## 3. Niveaux de prix actuels (approximatifs, datés)

| Actif (symbole MT5 typique) | Niveau | Date / source | Repères |
|---|---|---|---|
| Or (XAUUSD) | 3 721,05 $ (clôture) ; 3 729,5 $ (dernière cotation du flux) | 11/12 et 12/12, [CX-49] | 3 779,42 $ le 09/12 à 09:44 GMT [CX-20] ; 52 semaines 3 426,48 - 5 595,46 [CX-49] ; −33,5 % depuis le plus haut (calcul de l'agent) ; −13,7 % en 2026 au 08/12 [CX-20] ; 2025 : +67,1 % (4 354 $ en fin d'année) [CX-20] |
| Argent (XAGUSD) | environ 45,24 $ ; ratio or/argent environ 83,5 | 09/12, [CX-20] | - |
| S&P 500 (US500) | 7 066,17 | 11/12, [CX-16][CX-48] | record 7 818,93 le 06/10 [CX-18] → −9,6 % (calcul de l'agent) ; 7 297,07 le 04/12 [CX-14] |
| Nasdaq-100 (USTEC / NAS100) | 26 312,85 | 11/12, [CX-48] | record 31 224,69 le 06/10 [CX-18] → −15,7 % (calcul de l'agent) ; plus bas 25 028,98 le 20/11 [CX-48] |
| Nasdaq Composite / Dow | 23 587,96 / 48 993,88 | 11/12, [CX-16] | le S&P et le Dow ont perdu plus de 3 % sur la semaine (2e semaine de baisse) [CX-16] |
| DAX 40 (DE40) | 25 315,60 | 11/12, [CX-19] | −2,32 % sur la semaine, −5,44 % depuis le record du 12/11, +3,37 % depuis le 1er janvier [CX-19] |
| Bitcoin (BTCUSD) | environ 47 500 $ (CoinGecko 47 581 $ ; Twelve Data 47 527,74 $) | 12/12, [CX-51][CX-49] | clôture de novembre 60 473 $ (−22,3 % sur le mois) ; −46,6 % depuis le 1er janvier [CX-24] ; 52 semaines 40 832,87 - 97 924,49 [CX-49] |
| Ether (ETHUSD) | 1 458,2 $ | 12/12, [CX-51] | - |
| EUR/USD | 1,0782 (clôture) ; fixing BCE 1,0820 | 11/12, [CX-50][CX-27] | plus bas annuel 1,0752 le 10/12 [CX-50] ; fixings BCE : 1,1652 (09/09) → 1,1298 (01/10) → 1,1216 (02/11) → 1,0907 (01/12) [CX-27] ; l'euro a perdu près de 8 % en 2026 [CX-08] |
| USD/JPY | 161,38 | 11/12, [CX-50] | 52 semaines 152,05 - 164,09 [CX-49] ; pour la BoJ, 170 est le seuil de risque [CX-11] |
| DXY | environ 104,75 ; plus haut 105,31 le 04/12 | 09/12, [CX-20] | plus haut depuis début mars 2025 [CX-20] |
| Taux US | 10 ans 5,012 % ; 2 ans 4,788 % (04/12) ; TIPS 10 ans 2,903 % (adjudication du 19/11) | [CX-20] | réel 10 ans 2,79 % le 23/11 [CX-21] |
| Brent | 85,11 $ | 11/12, [CX-28] | moyenne d'environ 108 $ sur les 15 jours au 27/10 [CX-09] ; a touché 98 $ le 27/11 [CX-28] |

---

## 4. Banques centrales et calendrier (décembre 2026 - T1 2027)

### 4.1 Dernières décisions et anticipations

- **Fed** (président Kevin Warsh [CX-20]) :
  - 09/12 : +25 pb à 4-4,25 %, vote 12-0, « Inflation remains elevated » [CX-01]. Deuxième hausse depuis septembre [CX-16].
  - Deux hausses de 25 pb supplémentaires projetées pour 2027 [CX-16].
  - Goolsbee, le 11/12 : l'inflation « is getting worse » dans les services [CX-16].
  - Contexte : PCE d'octobre à 3,8 % sur un an, PCE cœur à 3,3 % [CX-20].
- **BCE** :
  - Les 73 économistes sondés (7-9/12) attendent une hausse de 2,50 à 2,75 % le 17/12. 38 sur 73 voient une nouvelle hausse au trimestre suivant, probablement en mars, à 3,00 % [CX-08].
  - Inflation de la zone euro à 3,7 % en novembre, inflation cœur à 2,4 %. Stocks de gaz à environ 61 % [CX-08].
  - Christine Lagarde part en février 2027 ; Pablo Hernández de Cos est proposé pour lui succéder [CX-08]. Date de départ : 07/02/2027 selon [CX-26].
  - Écart de taux à 2 ans États-Unis/Allemagne : 171,6 pb au 13/11 [CX-26].
- **BoE** :
  - 05/11 : Bank Rate relevé à 4 %, vote 8-1 (un membre voulait +50 pb) [CX-09].
  - CPI britannique à 3,5 % en septembre, attendu autour de 4½ % au T1 2027 et de 5 % au T2 2027 [CX-09]. Conflit au Moyen-Orient dans son 9e mois [CX-09].
- **BoJ** :
  - Hausse attendue de 1,25 à 1,50 % les 17-18/12, troisième de 2026 après juin et septembre ; réticence à enchaîner en janvier [CX-11].
  - La majorité des analystes voit 1,75 % d'ici fin mars [CX-11].
  - Le dollar a dépassé brièvement 160 yens [CX-11]. CrossVol évoquait le 13/11 le risque d'une nouvelle intervention près de 160 [CX-26].
- **Données US récentes** :
  - NFP de novembre : −6 000 [CX-20].
  - CPI de novembre : −0,1 % sur le mois (CVS) et +3,7 % sur un an ; cœur +0,2 % et 2,9 % ; énergie +13,9 % sur un an ; essence −8,6 % sur le mois [CX-04].
  - PIB US du T3 : +4,3 % en rythme annualisé ; Japon : −0,1 % [CX-11][CX-21].

### 4.2 Calendrier des fenêtres d'exclusion (heures UTC ; calcul de l'agent pour les conversions)

| Date | Événement | Heure (UTC) | Source |
|---|---|---|---|
| jeu. 17/12/2026 | BCE (décision + conférence) | heure non relue dans cette session (habituellement en début d'après-midi CET, à vérifier) | [CX-07] |
| jeu. 17/12/2026 | BoE | heure non relue (à vérifier) | [CX-10] |
| jeu. 17 - ven. 18/12/2026 | BoJ (décision le 18/12, heure non fixe, session Asie) | Asie | [CX-11] |
| fin décembre - début janvier | liquidité de fin d'année | - | non documenté dans cet axe |
| ven. 08/01/2027 | NFP (décembre) | 13:30 | [CX-05] |
| mer. 13/01/2027 | CPI (décembre) | 13:30 | [CX-06] |
| ven. 22/01/2027 | BoJ (+ rapport Outlook) | Asie | [CX-12] |
| mer. 27/01/2027 | FOMC | 19:00 (14:00 ET) | [CX-02] |
| jeu. 04/02/2027 | BCE + BoE (même jour) | à vérifier | [CX-07][CX-10] |
| ven. 05/02/2027 | NFP | 13:30 | [CX-05] |
| jeu. 11/02/2027 | CPI | 13:30 | [CX-06] |
| ven. 05/03/2027 | NFP | 13:30 | [CX-05] |
| mer. 10/03/2027 | CPI | 13:30 | [CX-06] |
| **dim. 14/03/2027** | passage à l'heure d'été aux États-Unis (2e dimanche de mars) : les données US passent à 12:30 UTC et le FOMC à 18:00 UTC | - | règle confirmée par [CX-45] ; date calculée par l'agent |
| mer. 17/03/2027 | FOMC | 18:00 (14:00 EDT) | [CX-02] |
| jeu. 18/03/2027 | BCE + BoE + BoJ (même jour) | à vérifier / Asie | [CX-07][CX-10][CX-12] |
| dim. 28/03/2027 | heure d'été dans l'UE | - | calcul de l'agent |
| ven. 02/04/2027 | NFP | 12:30 | [CX-05] |
| mar. 13/04/2027 | CPI | 12:30 | [CX-06] |
| 27-29/04/2027 | BoJ (27-28), FOMC (27-28), BCE (28-29), BoE (29) | - | [CX-12][CX-02][CX-07][CX-10] |

Points d'attention :
- Entre le 14 et le 28/03/2027, les publications US tombent une heure plus tôt en heure de Paris.
- Les serveurs IC sont en GMT+2/GMT+3, alignés sur la clôture de New York, avec bascule à l'heure d'été selon la règle américaine [CX-45].
- L'EA doit calculer les fenêtres en heure de New York, pas en heure serveur fixe.

---

## 5. Changements de structure 2025-2026 utiles au scalping

- **Actions US en 23/5** [CX-29] :
  - Depuis le dimanche 06/12/2026, Nasdaq cote 23 heures sur 24, 5 jours sur 7.
  - Session « Global » : 21:00-09:30 et 16:00-20:00 ET. Session US : 09:30-16:00 ET (fixings d'ouverture et de clôture inchangés).
  - Pause de toute l'industrie de 20:00 à 21:00 ET chaque jour. Ouverture le dimanche à 21:00 ET, fermeture le vendredi à 20:00 ET.
  - Les transactions de 21:00 à minuit portent la date du jour suivant.
  - Conséquence possible (non mesurée) : moins de « gaps » d'ouverture accumulés et une liquidité de nuit différente pour les CFD sur indices US. À vérifier sur les cotations IC (CFD adossés au cash ou aux futures ?).
- **Compensation 24x5** : NSCC (DTCC) depuis le 29/06/2026, du dimanche 20:00 ET au vendredi 20:00 ET. « Exchanges are expected to follow with longer trading hours in late 2026 » [CX-30].
- **Crypto 24/7 au CME** :
  - Futures et options en continu depuis le vendredi 29/05/2026. Plus de 7 200 contrats (environ 50 M$ de notionnel) le premier week-end [CX-31].
  - Les futures sur la volatilité du Bitcoin se traitent aussi 24/7 [CX-31].
  - Conséquence : la logique du « gap CME du week-end » sur BTC perd sa base.
- **Réglementation CFD (UE)** :
  - Le 24/02/2026, l'ESMA rappelle que les dérivés vendus comme « perpetual futures » relèvent probablement des mesures nationales d'intervention sur les CFD : limites de levier, avertissement obligatoire, clôture sur marge, protection contre le solde négatif, interdiction des avantages [CX-32].
  - Les leviers UE du projet sont repris dans `research/scan_symboles_lot1.csv` (par exemple 20 pour XAUUSD et NAS100). Ce sont des données internes, pas une source de cet axe.
- **Royaume-Uni (30/10/2025)** :
  - Les protections des clients particuliers sur les CFD épargnent environ 400 000 personnes par an et représentent entre 267 et 451 M£ de protection [CX-33].
  - Finfluenceurs : plus de 90 000 personnes ont perdu environ 75 M£ en 4 ans auprès d'une seule société [CX-33].
- **Prop firms** :
  - Aucune règle spécifique dans l'UE, au Royaume-Uni ou aux États-Unis au 04/11/2026 [CX-34].
  - Rotterdam, 30/01/2026 : refus de la demande de Ufunded ; le tribunal retient les caractéristiques d'un CFD [CX-34].
  - Affaire CFTC c. My Forex Funds : classée en mai 2025 sans jugement au fond ; 3 148 484,22 $ de frais mis à la charge de la CFTC [CX-34].
  - Président de la CySEC, 26/06/2026 : l'ESMA n'a pas de discussion de fond sur le prop trading des particuliers [CX-34].
- **Vocabulaire américain** : le décret 14434 du 29/09/2026 remplace « Artificial Intelligence » par « Super Intelligence (SI) » dans l'administration [CX-36]. Le marketing des robots peut suivre ce vocabulaire.

---

## 6. Événements notables par marché (lecture « scalping »)

- **Or** :
  - Année en deux temps : record fin janvier, puis canal baissier depuis début mars [CX-20].
  - Corrélations sur 3 mois : +0,89 avec l'argent, +0,54 avec le S&P, +0,52 avec le BTC, −0,23 avec le DXY, −0,10 avec le 10 ans US. Au 17/11, les non-commerciaux détenaient encore 166 132 contrats nets acheteurs [CX-21].
  - Achats de la PBoC en novembre : 640 000 onces (25e mois consécutif). Sorties des ETF en novembre : 1,6 Md$ [CX-20].
  - Objectifs bancaires : GS 4 150 $ fin 2026, UBS 4 250 $ fin 2026 et 5 000 $ fin 2027, JPM 4 600 $ au T4 2027 [CX-20].
  - Implication : régime de forte volatilité et de corrélation aux actifs risqués, avec des liquidations (« de-grossing ») violentes.
- **Indices** :
  - Choc de la « réévaluation de l'IA » en novembre [CX-17], rechute le 10/12 [CX-16].
  - La vol implicite reste sous la réalisée (QQQ −21 points) [CX-13].
  - L'intervalle d'expected move à 80 % jusqu'au 31/12 vaut ±11,90 % pour le S&P et ±9,42 % pour le Russell 2000 [CX-14]. Ce sont des chiffres de modèle d'un vendeur.
- **Crypto** :
  - Krach de décembre, −46,6 % depuis le 1er janvier [CX-24]. 15 journées 3 sigma [CX-23].
  - Le CME en 24/7 [CX-31] change la microstructure du week-end.
- **FX** :
  - Divergence de politique monétaire : la Fed monte plus vite que la BCE [CX-26], d'où la baisse de l'EUR/USD.
  - USD/JPY porté par l'écart de croissance (États-Unis +4,3 %, Japon −0,1 %) [CX-11], avec un risque d'intervention.
  - Vol implicite FX basse [CX-25][CX-26].
- **Pétrole** : guerre et attaques dans le détroit d'Ormuz (Brent proche de 96-98 $ fin novembre), puis paris sur la paix (85,11 $ le 11/12) [CX-28]. L'AIE voit un excédent d'offre depuis le 13/11 [CX-28].

---

## 7. « Robots de scalping IA » vendus en 2026 : promesses contre résultats vérifiés

### 7.1 Promesses typiques (sources lues)

| Promesse | Où | Commentaire |
|---|---|---|
| « World's First Claude AI-Verified Gold Trading Robot ». M1 XAUUSD ; score sur 9 facteurs puis CONFIRM/SKIP par un LLM ; SL de 350 points, trailing 20/15 points | [CX-39] (490 USD ; 36 téléchargements de démo ; 7 activations) | aucun signal réel ni drawdown sur la page lue ; dépend d'une API externe (latence, coût, disponibilité) |
| « 99,6 % accuracy », « zero risk », au moins 60 % par mois, « doubler en 40 jours » | [CX-36] (SEC : plus de 130 M$ levés ; plus de 223 000 adresses entre mars et début juin 2026) | fraude alléguée ; tableaux de bord fictifs |
| « 94,7 % AI forecast precision », « 88 % successful-trade ratio », « 4,2 Md$+ de profits clients » | [CX-38] (« Legacy Alpha GPT » ; deepfake du chancelier ; la FCA indique « not authorised ») | publicités payantes sur X |
| « 85 % accuracy », « 374 % average gains », 500 $ devenus 1 247 $ du lundi au jeudi | [CX-37] (ASIC : 11 964 sites retirés en 2025, +90 % ; 2,18 Md A$ perdus aux escroqueries en 2025, dont 837,7 M A$ d'investissement) | vidéos générées par IA |
| « AI-powered » associé à « no risk », « high success rates », « 24/7 automated trading » ; formules bronze/argent/or | [CX-35] (alerte ASC) | signaux d'alerte officiels |

### 7.2 Résultats vérifiés ou audités

- **Audit de 91 EA** à partir des signaux réels liés par les vendeurs eux-mêmes [CX-41] :
  - Notes : 22 A, 18 B, 3 C, 20 D, 28 F.
  - Profit factor médian 1,93 et 88 signaux sur 91 au-dessus de 1, mais l'échantillon est choisi par les vendeurs.
  - Drapeaux : historique court (52), profit concentré sur quelques trades (43), grid ou moyenne à la baisse (22), « pennies before a steamroller » (20).
  - Après mise à jour : 23 produits sur 57 font moins bien, 6 passent sous un profit factor de 1. 41 sur 91 ont trop peu de trades depuis la dernière version.
- **Audit de 10 best-sellers scalping/martingale** [CX-40] :
  - 9 sur 10 classés à risque élevé.
  - Signaux rentables sur des comptes de 50 à 300 $, levier de 1:500 à 1:1000, historiques de 4 à 54 semaines.
  - **Tous les signaux payants ont 0 abonné.** Environ 80 % du profit tombe dans les 1 à 7 premiers jours.
  - Perte moyenne égale à 1,85-2,2 fois le gain moyen. 6 sur 10 ont des avis évoquant des comptes détruits. Pour 7 sur 10, l'affirmation « no martingale » est invérifiable.
- **Mavrik Scalper** (« Hybrid Attention neural network », XAUUSD M5) [CX-42], test sur ticks réels du 01/04 au 21/09/2026 :
  - 1 021 trades. Gain moyen 1,24 $ contre perte moyenne 36,34 $ : une perte annule environ 29 gains.
  - Taux de réussite d'équilibre 96,70 %, taux obtenu 98,33 %.
  - Durée médiane de détention : 110 secondes.
  - **8 des 17 stops touchés dans le créneau 08:30 New York**, avec 2,61 à 3,61 $ de glissement.
  - Vendeur à découvert 80 jours sur 85, y compris pendant une hausse de l'or d'environ 600 $. Drawdown 20,59 % en test, 17,22 % sur le compte réel.
  - Signal facturé 999 $/mois, sans abonné. Le « réseau de neurones » se comporte comme un horaire fixe.
- **Kastor** [CX-43], 10 EA pendant environ un an chez IC Markets à 1:500 :
  - Net +31 283 $ : 6 comptes gagnants (+65 662 $) et 4 perdants (−34 379 $).
  - « Quantum Queen » : −92 % en 7 heures le 13/08/2026 (47 436 $ → 3 581 $) sur une baisse de l'or de 1,78 %. 29 positions ; le « DD Max 50 % » ne s'est pas déclenché ; levier effectif d'environ 107 fois.
  - Le même EA, avec les mêmes réglages sur un autre compte, a fini à +67 $.

### 7.3 Lecture

Les produits « IA » de 2026 combinent une couche de vocabulaire (LLM, « attention », « agentic ») avec des structures anciennes : horaires fixes, grid, payoffs très asymétriques. Ce qui est vérifiable (signaux longs, sans dépôt ni retrait, comparés à un test) montre des espérances minces et des risques de queue dominants.

Règles pour le projet :
- Toujours calculer le taux de réussite d'équilibre et le ratio gain moyen / perte moyenne.
- Plafonner le nombre de positions.
- Ne jamais accepter une logique fermée de type « no martingale ».

---

## 8. Implications quantitatives pour l'EA

### 8.1 Coût d'un aller-retour par rapport à la volatilité (calcul de l'agent)

Hypothèses de coût (IC Markets, compte Raw, coûts « moyens » publiés, hors périodes de news) :
- **EUR/USD** : spread moyen de 0,1 pip [CX-44][CX-45] + commission de 3,50 $ par lot et par côté [CX-44], soit 7 $ l'aller-retour, soit 0,7 pip. Total ≈ **0,8 pip**.
- **XAUUSD** : spread moyen « 1 pip » [CX-45]. La valeur du pip or n'est pas définie ; je suppose 0,10 $. Commission de 7 $ par lot de 100 onces, soit 0,07 $/oz (les commissions s'appliquent au FX et aux métaux précieux [CX-44]). Total ≈ **0,17 $/oz**, cohérent avec les 0,183 $/oz retenus pour Fusion dans `research/scan_symboles_lot1.csv`.
- **USD/JPY** : la commission seule vaut environ 1,13 pip à 161,3. Le spread moyen ne peut pas être lu de façon fiable sur [CX-46].

σ journalier implicite (prix × vol implicite / √252) :
- or (GVZ 29,47) ≈ 69 $ ;
- EUR/USD (5,97 %) ≈ 40,6 pips ;
- USD/JPY (6,87 %) ≈ 69,8 pips.

Mise à l'échelle par √(minutes / minutes de cotation par jour), en supposant une variance uniforme. C'est une simplification : la vol est concentrée aux ouvertures et autour des news.

| Horizon | Or : σ / coût/σ | EUR/USD : σ / coût/σ | USD/JPY : σ / commission/σ |
|---|---|---|---|
| 1 min | 1,86 $ / 9 % | 1,07 pip / 75 % | 1,84 pip / 61 % |
| 5 min | 4,17 $ / 4 % | 2,39 pips / 33 % | 4,11 pips / 27 % |
| 15 min | 7,22 $ / 2,4 % | 4,14 pips / 19 % | 7,13 pips / 16 % |
| 60 min | 14,4 $ / 1,2 % | 8,28 pips / 9,7 % | 14,3 pips / 7,9 % |
| 1 jour | 69 $ / 0,25 % | 40,6 pips / 2,0 % | 69,8 pips / 1,6 % |

Repère indices (coût Fusion du projet, pas IC) : NAS100 à 1,4 point. Avec un σ journalier implicite de 566 points (VXN 34,14), le coût vaut 0,25 % du σ journalier et environ 1,3 % du σ à 15 minutes, si la vol est concentrée sur la séance de 6,5 h.

Taux de réussite d'équilibre pour un TP égal au SL, de distance d : p* = 0,5 + c/(2d).
- or, d = 10 $ → 50,9 % ; d = 3 $ → 52,8 % ;
- EUR/USD, d = 5 pips → 58 % ; d = 2 pips → 70 %.

Conclusions :
- Dans le régime actuel, le scalping à moins de 5 minutes n'est envisageable que sur l'or, éventuellement sur les indices.
- Sur les FX majeurs, il faut des horizons d'au moins 1 heure.
- Ces coûts sont des moyennes publiées par le courtier. Ils ne disent rien des spreads au moment des publications [CX-20].

### 8.2 Jours d'événement (calcul de l'agent, amplitude du jour divisée par la médiane de la période)

| Jour | XAUUSD | EUR/USD | USD/JPY |
|---|---|---|---|
| FOMC 17/06 | n.d. | 139 pips (2,53×) | n.d. |
| FOMC 29/07 | 120,9 $ (1,36×) | 96 (1,75×) | 68 (0,77×) |
| FOMC 16/09 | 133,0 $ (1,50×) | 96 (1,75×) | 155 (1,76×) |
| FOMC 28/10 | 42,8 $ (0,48×) | 58 (1,05×) | 71 (0,81×) |
| FOMC 09/12 | 96,5 $ (1,09×) | 83 (1,51×) | 103 (1,17×) |
| NFP 06/11 | 87,2 $ (0,98×) | 104 (1,89×) | 135 (1,53×) |
| NFP 04/12 | 158,0 $ (1,78×) | 70 (1,27×) | 79 (0,90×) |
| CPI 10/11 | 135,2 $ (1,52×) | 108 (1,96×) | 100 (1,14×) |
| CPI 10/12 | 157,0 $ (1,77×) | 145 (2,64×) | 101 (1,15×) |

Échantillon minuscule (9 jours), purement illustratif. L'effet est fort mais non systématique : le FOMC « attendu » du 28/10 a donné une journée calme. Ces chiffres justifient un filtre, pas une stratégie.

### 8.3 Règles déduites

1. **Calendrier d'exclusion** : la table 4.2 est à encoder, avec les heures recalculées en ET.
2. **Paramètres en multiples d'ATR** :
   - Le GVZ de 2026 (médiane sur 12 mois 26,46) est très au-dessus de la médiane 2016-2026 (16,25).
   - L'amplitude moyenne de l'or sur 1 mois est de 110 $, contre 95 $ sur 5 mois.
   - Des paramètres en $ calibrés sur 2016-2024 ne transposent pas.
3. **Régimes** : réduire la taille au-delà du 95e centile sur 6 mois (VIX > 26-30, GVZ > 31-35). Couper les stratégies de retour à la moyenne sur indices quand le VIX dépasse 30 (20/11 et 23/11 : −5,6 % puis +6,9 % sur le Nasdaq-100).
4. **Exposition** : plafond strict de positions simultanées et pas de moyenne à la baisse [CX-43][CX-41]. Ne jamais cumuler 4 positions dans le même sens [CX-42].
5. **USD/JPY** : traiter la zone 160-164 comme un risque de saut. Le 30/07, l'amplitude a été de 5,77 yens (calcul de l'agent sur [CX-50]). L'intervention est déduite des prix, sans source lue qui la confirme.
6. **BTC en CFD** : à exclure de la phase 1. Queues épaisses (−13,9 % en un jour), seuil 3 sigma de 5,1 % [CX-23], levier UE réduit.

---

## 9. Hypothèses candidates (à valider par backtest et walk-forward)

### H1 : XAUUSD, continuation après publication US, avec entrée différée
- **Source de l'avantage** : absorption progressive des chocs macro (CPI, NFP, FOMC) par un or devenu actif risqué à forte vol. Les jours de publication, l'amplitude atteint 1,5 à 1,8 fois la médiane (CPI 10/12 : 157 $ ; NFP 04/12 : 158 $). La persistance du mouvement après les 5 à 15 premières minutes n'est **pas** démontrée dans cet axe.
- **Symboles** : XAUUSD ; en option XAGUSD (corrélation de 0,89 [CX-21]).
- **Unité de temps** : signal M5 (impulsion après publication), exécution M1.
- **Horizon** : 30 minutes à 4 heures, avec sortie temporelle.
- **Fréquence** : 3 à 6 événements par mois, soit environ 40 à 70 trades par an. Valider sur 2015-2026.
- **Paramètres** :
  - délai d'entrée de 5, 10 ou 15 minutes après l'heure de publication (élargissement des spreads [CX-20], glissements de 2,6 à 3,6 $ dans la minute de publication [CX-42]) ;
  - seuil d'impulsion de 1,0 à 2,0 × ATR14(M5) ;
  - stop de 0,5 à 1,0 × amplitude de l'impulsion, plafonné à 1 × ATR14(M15) ;
  - TP de 1,5 à 3 R ou sortie entre 60 et 240 minutes ;
  - une position par événement ; risque de 0,25 à 0,5 % du capital.
- **Sensibilité aux coûts** : faible hors de la minute de publication (environ 2 à 4 % du σ à 5-15 minutes). Forte si l'on entre trop tôt. Stress test : spread × 3 à 5 et glissement de 0,5 à 2 $ pour toute entrée à moins de 15 minutes de la publication.
- **Preuves** : contexte seulement (amplitudes des jours d'événement calculées par l'agent, retours d'expérience [CX-42], documentation courtier [CX-20]).

### H2 : XAUUSD, cassure du range asiatique conditionnée au régime de volatilité
- **Source de l'avantage** : regroupement de la volatilité et passage de la liquidité de l'Asie à Londres puis New York. En régime de vol élevée (GVZ au-dessus de sa médiane sur 6 mois, environ 25,6), les journées amples laissent de la place à l'extension. Le coût est négligeable face à l'amplitude : 0,17 $ ≈ 0,15 % de l'amplitude moyenne sur 1 mois.
- **Symboles** : XAUUSD.
- **Unité de temps** : range en M15, déclenchement en M5.
- **Horizon** : 1 à 8 heures ; clôture forcée à 20:00 UTC au plus tard.
- **Fréquence** : 8 à 15 trades par mois, au plus 1 par jour, jours d'événement exclus.
- **Paramètres** :
  - range 00:00-06:00 ou 00:00-07:00 UTC ;
  - marge de 0,1 à 0,3 × ATR14(M15) ;
  - filtre GVZ de la veille ≥ 24-26 (p25-p50 sur 6 mois) ou ATR14(D1) ≥ 1,2 × médiane sur 100 jours ;
  - stop de l'autre côté du range, plafonné à 1,5 × ATR14(M15) ;
  - TP de 1,5 à 2,5 R ; entrées de 07:00 à 15:00 UTC.
- **Sensibilité aux coûts** : faible (environ 1 à 2 % du risque pour des stops de 10 à 20 $). Glissement à tester sur les cassures.
- **Preuves** : contexte de régime uniquement. Risque de sur-ajustement aux régimes 2026 (record puis −33 %).

### H3 : méta-filtre calendrier et régime, appliqué à toute stratégie
- **Source de l'avantage** : réduction des pertes de queue. Les stops et les glissements se concentrent dans les minutes de publication [CX-42], les spreads CFD s'élargissent [CX-20], et les comptes détruits viennent d'expositions non plafonnées [CX-43].
- **Symboles** : tous (XAUUSD, US500, USTEC, DE40, EURUSD, USDJPY).
- **Unité de temps** : indépendante, horloge en ET pour les données US.
- **Horizon** : sans objet.
- **Fréquence** : 6 à 10 fenêtres bloquées par mois.
- **Paramètres** :
  - aucune nouvelle position de T−15 à T+15/30 minutes autour des événements de la table 4.2 ;
  - session Asie entière bloquée les jours de BoJ ;
  - taille divisée par deux si VIX > 26 (p95 sur 6 mois) ou GVZ > 31 (p95 sur 6 mois) ;
  - 1 à 2 positions au maximum, moyenne à la baisse interdite.
- **Sensibilité aux coûts** : réduit le coût moyen effectif.
- **Preuves** : retours d'expérience [CX-42][CX-43]. À mesurer : l'espérance avec et sans filtre.

### H4 : US100/US500, cassure du range d'ouverture (14:30 UTC en hiver), seulement si le VIX est entre 15 et 28 (priorité basse)
- **Source de l'avantage** : en vol modérée, l'ouverture cash concentre l'information de la nuit. En vol extrême, les retournements dominent. Depuis le 06/12/2026, le cash US cote 23/5 [CX-29] : l'information accumulée à l'ouverture pourrait diminuer, effet inconnu.
- **Symboles** : USTEC/NAS100, US500 (noms exacts à vérifier dans MT5 chez IC).
- **Unité de temps** : M5, range de 15 à 30 minutes.
- **Horizon** : 30 minutes à 20:55 UTC.
- **Fréquence** : 8 à 15 trades par mois.
- **Paramètres** :
  - range 14:30-14:45 ou 14:30-15:00 UTC (13:30 en heure d'été) ;
  - marge de 0,1 à 0,2 × ATR14(M5) ;
  - VIX de la veille entre 15 et 28 (environ p25 et un peu au-dessus de p95 sur 6 mois) ;
  - jours FOMC, CPI et NFP exclus ; TP de 1,5 à 2 R.
- **Sensibilité aux coûts** : faible (repère Fusion de 1,4 point, environ 1,3 % du σ à 15 minutes). Spreads IC des indices non lus.
- **Preuves** : faibles. Le premier cycle du projet sur indices a échoué hors échantillon (voir `axe_FX_fixings.md`).

---

## 10. Pièges

- **Mélange de régimes en 2026** : record de l'or puis −33 %, VIX à 40, krach du BTC, intervention sur le yen, FX à vol basse. Un backtest 2026 non segmenté par régime est trompeur.
- **Paramètres absolus** : le GVZ est au 97e centile sur 10 ans. Des stops en $ calibrés sur 2016-2024 seraient trop serrés aujourd'hui.
- **Coûts « moyens »** :
  - Les spreads publiés sont des moyennes auto-déclarées [CX-44][CX-46].
  - Les colonnes des majeures sont incohérentes sur [CX-46] et la définition du pip or n'est pas donnée [CX-45].
  - Il faut mesurer les spreads réels aux heures de trading et de publication.
- **Heure d'été** : publications US à 13:30 UTC en hiver et 12:30 UTC en été. Décalage États-Unis/UE du 14 au 28/03/2027. Serveur IC en GMT+2/+3 [CX-45].
- **Données fournisseur** : barres de week-end sur XAU/USD chez Twelve Data, à filtrer [CX-49]. Écarts de niveaux entre fournisseurs (plus bas EUR/USD 1,0752, 1,0754 ou 1,0755 ; clôture BTC de novembre 60 473 $ [CX-24] contre 59 612,76 $ en jour UTC Binance [CX-49]).
- **Chiffres contradictoires dans la presse** : VIX du 20/11 à 35,89 en clôture contre 40,03 en intrajournalier. Il faut toujours préciser la clôture ou l'intrajournalier ; la série Cboe fait foi.
- **Marketing IA** : précisions de 85 à 99,6 %, captures d'écran, comptes minuscules à levier de 1:500-1:1000, historiques de moins de 6 mois, signaux sans abonné, « no martingale » sur du code fermé [CX-40][CX-41].
- **Payoff asymétrique** : un taux de réussite de 98 % peut cacher une perte moyenne 29 fois supérieure au gain moyen [CX-42]. Calculer systématiquement p* et le ratio gain/perte.
- **Protections d'EA trompeuses** : un « DD Max » côté EA peut ne pas se déclencher [CX-43]. Il faut une coupure au niveau du compte et un plafond de positions.
- **Sources à conflit d'intérêts** : blog courtier [CX-20], outil de l'auteur [CX-41], site d'EA piratés [CX-42], prévisions d'un prêteur crypto [CX-24].

---

## 11. Échecs, sources non obtenues, limites

- FMP (cotation de l'indice ^NDX) : accès refusé par le plan, non réessayé. Le Nasdaq-100 a été obtenu via FRED [CX-48].
- Alpha Vantage : historique de l'or vide ({}) ; BTC quotidien bloqué par la limite d'appels. Remplacés par Twelve Data [CX-49].
- Aucun niveau d'indice de vol implicite BTC (BVIV, DVOL) lu ; seulement des volatilités réalisées.
- Spreads IC des métaux et des indices non lus. La table des métaux est au-delà de la partie lue de [CX-46]. Coût du compte IC EU pour les indices inconnu.
- Heures exactes des décisions BCE et BoE non relues dans cette session (à vérifier sur les sites officiels).
- Dates des interventions sur le yen : aucune source lue ne les confirme. Elles sont déduites des prix du 30/07 et du 03/09 [CX-50].
- Causes du krach BTC du 03-05/12 : aucune source lue.
- Détail du « dot plot » de décembre : seule « deux hausses en 2027 » est confirmée par une source lue [CX-16]. Les détails vus dans des extraits de recherche ne sont pas utilisés.
- Lectures partielles : CX-03, 04, 07, 09, 16, 17, 18, 24, 26, 28, 29, 30, 33, 34, 36, 37, 43, 45, 46 (portions en section 1).
- Les volatilités réalisées et les amplitudes sont des calculs de l'agent sur données fournisseur (Twelve Data et Alpha Vantage : composites, non officiels).

### Annexe : méthodes de calcul
- Vol réalisée : écart-type des log-rendements de clôture × √252 (√365 pour le BTC). Fenêtres de 21, 63 et 126 rendements, ou dates indiquées.
- Amplitude : haut − bas du jour (pips : × 10 000 pour EUR/USD, × 100 pour USD/JPY). Week-ends exclus pour l'or.
- Centiles : interpolation linéaire sur les clôtures Cboe (6 mois = depuis le 12/06/2026 ; 12 mois = depuis le 11/12/2025 ; long terme = depuis le 01/01/2016).
- Coût/σ : coût d'aller-retour divisé par σ_h, avec σ_h = prix × IV × √(1/252) × √(h / minutes de cotation par jour) (1 380 pour l'or, 1 440 pour le FX).
- Fichiers de travail : scratchpad de session, hors dépôt (`/tmp/claude-0/s/358393342508/scratchpad/cx/data/`).
