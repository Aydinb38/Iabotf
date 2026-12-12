# Axe RE : retours d'expérience — pourquoi les robots de scalping échouent (ou tiennent) en réel

- Date de rédaction : 2026-12-12
- Périmètre : EA MetaTrader 5 pour un particulier, compte CFD ECN de type IC Markets Raw (commission + spread brut).
- Rôle : chercheur quantitatif, axe « retours d'expérience » (avis MQL5 Market, signaux MQL5 et comptes Myfxbook via des audits tiers, forums, Forex Peace Army, règles des prop firms, plaintes d'exécution, statistiques d'exécution publiées par des courtiers).
- Règle suivie : seules les sources réellement ouvertes et lues dans cette session sont listées. Les chiffres sont recopiés tels quels (convertis seulement en virgule décimale française), avec leurs unités, périodes et conditions. Quand une page n'a été vue qu'en extrait, la lecture est notée `resume_abstract`.

---

## 0. Résumé exécutif

1. **Le backtest d'un scalper ment presque toujours dans le même sens.** Sur 62 EA or rentables en modèle OHLC 1 minute, un retest en ticks réels Dukascopy fait tomber le PF médian de 2,46 à 0,92. 38 sur 62 (61 %) deviennent perdants (RE-02). Un scalper M1 vendu 1 999 $ affiche PF 4,02 sur sa page ; il perd dans les 12 backtests en ticks réels d'un testeur indépendant, avec un PF de 0,73 à 0,94 (RE-09).
2. **En médiane, le live garde environ 90 % du PF du backtest et 70 à 80 % du gain par trade.** Cela ne vaut que pour les EA dont le signal survit (RE-03, RE-10). En 8 semaines, 12 EA d'une liste de 102 ont perdu un signal live, dont 2 comptes crashés confirmés (RE-03).
3. **Taux de réussite élevé et rentabilité sont presque sans rapport.**
   - Dans 96 signaux de 26 semaines ou plus, le pire trade médian vaut 7,8 fois le gain moyen (RE-06).
   - Un compte a gagné 57 trades sur 58 et perdu 96,10 % (RE-07).
   - Une grille a gagné 1 589 paniers sur 1 590 ; la seule perte valait 104 % du compte (RE-12).
4. **Les grilles, martingales et trades de rattrapage sont la première cause de ruine totale.** La seconde est le risque par défaut excessif : un SL égal à 13 % du compte, ou jusqu'à 12 à 18 positions simultanées (RE-07, RE-08, RE-10, RE-11, RE-12).
5. **Les coûts tuent les avantages minces.**
   - Parmi les sources lues, le seul night scalper à 6 ans de réel vérifié (Night Hunter Pro, IC Markets) a cédé 48,6 % de son profit avant frais en commission et swap. Il gagne environ 0,08 A$ par trade à 0,01 lot ; moins d'un pip de coût supplémentaire par trade aurait effacé le profit (RE-15).
   - Sur les données et coûts FTMO, avec des lots plus gros, il perd : PF 0,77 et 0,79 (RE-15).
6. **L'exécution est asymétrique selon le type d'ordre.**
   - Les ordres stop glissent surtout contre le trader : FXCM 57,42 % des stops en slippage négatif ; Saxo, stops au repos sur XAUUSD, 73,6 à 76,0 % négatifs selon le mois.
   - Les ordres limite reçoivent surtout une amélioration : FXCM 74,58 % ; Saxo, limites XAUUSD, 76,4 à 78,5 % (RE-36, RE-37).
   - Conséquence : un breakout par ordre stop paie plus que ce que montre le testeur.
7. **Les heures « calmes » des night scalpers ont des queues épaisses.**
   - Spreads de rollover : EURCHF, spread moyen 18 points et maximum moyen 106 (RE-28).
   - Stops franchis au rollover et après le week-end : 206 pips de perte contre un stop à 40 (RE-15).
   - SNB 2015 : spreads EURCHF de 2 000 à 3 000 pips, mouvement de 44 écarts-types (RE-27).
   - Flash crash AUD/JPY de janvier 2019 (RE-18).
8. **Les avis du premier mois n'ont pas de valeur prédictive.** « Reviews are written in month one. Drawdowns arrive in year three. » (RE-01). GoldenShot illustre ce cycle : avis 5 étoiles au bout de 2 semaines, puis −15 % au bout de 2 mois et « wiped out last month's profits » (RE-21).
9. **Seule une petite fraction des EA commerciaux passe un filtrage sérieux.** Environ 10 sur 102 franchissent quatre filtres empilés (RE-03) ; 2 sur 30 sont « Recommended » chez The Robotic Trader (RE-07). Les rares survivants partagent des traits nets (section 5).
10. **Les prop firms interdisent explicitement le scalping ultra-court et l'exploitation du rollover.**
    - FundedNext : trades de moins de 30 s, et fenêtre 00:00–02:00 heure serveur.
    - E8 : au plus 50 % des trades de moins d'une minute.
    - FTMO : 2 000 requêtes serveur par jour, et fenêtre de ±2 min autour des news sur les comptes financés.
    - The5ers : scalping du rollover interdit, code source exigé.

   Un EA « prop-compatible » doit être conçu pour ces règles dès le départ (RE-31 à RE-34).

---

## 1. Méthode, sources et limites

### 1.1 Comment les sources ont été trouvées et lues
- **Outils** : recherche web (Exa, Tavily, WebSearch) puis lecture des pages complètes avec un outil de récupération.
- **Pages longues** : lues jusqu'au bout par tranches successives quand c'était utile, par exemple la revue Night Hunter Pro (43 630 caractères) et le fil SNB de Forex Factory.
- **Avis MQL5 Market** :
  - lus sur la page produit elle-même ; l'URL `/reviews` renvoie 404 ;
  - pour Akali et CryonX, la page produit ne montrait pas les avis négatifs : ils n'ont été lus que dans les extraits de recherche (lecture notée `resume_abstract`).
- **Signaux et comptes Myfxbook** : consultés directement pour le signal MQL5 856907 ; les autres l'ont été à travers des audits tiers qui citent les numéros de compte. Aucun compte Myfxbook n'a été ouvert directement.

### 1.2 Barème de notes
| Note | Signification |
|---|---|
| A | Documentation officielle (règles de prop firm, régulateur). |
| B | Données officielles d'un courtier (statistiques d'exécution) ou page de signal vérifiée par la plateforme (MQL5). |
| C | Forum sérieux, retour d'expérience détaillé ou audit chiffré par un tiers, souvent avec conflit d'intérêts déclaré. |
| D | Marketing ou affirmations invérifiables. |

### 1.3 Conflits d'intérêts (importants dans cet axe)
- Presque tous les auditeurs MQL5 vendent aussi des EA : Sakamoto, Baasankhuu (Gold Compass Pro MAX), Arribas (DoItTrading), fxea365, Funk (Odysseus Gold), crescent (outil stratatester).
- Plusieurs ont des liens d'affiliation : Arribas avec Axi ; fxea365 avec Exness et XM ; The Robotic Trader avec ValeryTrading, qui vend Night Hunter Pro ; AlgoVerdict avec FTMO.
- Leurs chiffres restent utiles parce que leurs méthodes sont décrites et reproductibles. Leurs conclusions commerciales sont ignorées.

### 1.4 Limites majeures
- **Reddit inaccessible** :
  - la WebSearch restreinte à reddit.com renvoie « API Error: 400 … domains are not accessible to our user agent » ;
  - Tavily restreint à reddit.com renvoie 0 résultat ;
  - l'accès direct a été refusé par le classifieur de permission.
  - Je n'ai pas contourné ce refus (pas de miroir). r/algotrading et r/Forex ne sont donc pas couverts ; Forex Factory, le forum MQL5, Forex Peace Army et les blogs de testeurs les remplacent.
- **Biais de sélection** : les audits MQL5 portent sur les EA les plus populaires ou sur des signaux choisis par les vendeurs (88 signaux sur 91 avec PF > 1, RE-04).
- **Mesure du slippage** : aucune mesure indépendante du slippage d'IC Markets Raw sur XAUUSD n'a été trouvée. Seul un test de site affilié sur EURUSD est disponible (RE-38).

---

## 2. Registre des sources

| ID | Titre (abrégé) | Auteur / date | Catégorie | Note | Lecture | Alertes |
|---|---|---|---|---|---|---|
| RE-01 | We Backtested 43 Popular Gold EAs on 11.5 Years… 1 in 5 Blew Up | K. Sakamoto, 26/07/2026 | retour_experience | C | integral | vendeur d'EA ; OHLC 1 min |
| RE-02 | 312 MQL5 EAs Tested: Real Ticks Cut Median PF 2.46→0.92 | fxea365, 2026 | retour_experience | C | integral | vendeur ; affiliation Exness/XM ; son EA affiche DD 91,3 % et qualité d'historique 5 % |
| RE-03 | EA Market 2026: Were the New EAs Built for 2025? | C. Kotschote, 30/11/2026 | retour_experience | C | integral | testeur ; échantillon de 102 EA |
| RE-04 | I audited 91 MQL5 Market EAs from their sellers' own live signals | crescent (dev.to), 05/12/2026 | retour_experience | C | integral | auteur de l'outil d'audit utilisé |
| RE-05 | What auditing 10 best-selling scalping/martingale EAs… taught me (forum) | Phan Van Khoa, 07/10/2026 | retour_experience | C | integral | anonymise les produits |
| RE-06 | 100+ MQL5 Signals & EAs | E. Funk, 01/12/2026 | retour_experience | D | integral | page de lancement d'Odysseus Gold |
| RE-07 | Best Forex Expert Advisors: 30 EAs Reviewed, Two Recommended | The Robotic Trader, 2026 | retour_experience | C | integral | affilié de ValeryTrading (selon RE-15) |
| RE-08 | What Backtests Don't Tell You: I Tested 6 Popular Gold EAs | B. Baasankhuu, 19/11/2026 | retour_experience | C | integral | développe Gold Compass Pro MAX |
| RE-09 | Scalping Robot Pro MT5 lost money in every year I tested | C. Kotschote, 23/11/2026 | retour_experience | C | integral | — |
| RE-10 | The Gold Reaper MT5 backtest: why $500 is not the same EA | C. Kotschote, 04/12/2026 | retour_experience | C | integral | — |
| RE-11 | My AI Gold Review: I Tried to Break It | D. Arribas Lopez, 11/11/2026 | retour_experience | C | integral | vendeur DoItTrading ; lien d'affiliation Axi |
| RE-12 | Quantum Queen X Review: I Tried to Break It | D. Arribas, 28/10/2026 | retour_experience | C | integral | idem |
| RE-13 | Best Gold EA 2026? I Tested Three of the Most Popular Ones | D. Arribas Lopez, 18/11/2026 | retour_experience | C | integral | idem |
| RE-14 | Seven Checks, Two False Passes: Auditing an EA Against Its Own Backtest | Y. Nakayama, 20/08/2026 | retour_experience | C | integral | journal d'incubation ; 6 trades live seulement |
| RE-15 | Night Hunter Pro EA Review: Inconclusive, Thin Edge | J. Slingsby, 02/11/2026 | retour_experience | C | integral | affilié déclaré de ValeryTrading |
| RE-16 | Signal MQL5 856907 « Night Hunter Pro All Pairs » | MQL5 / V. Mishchenko | retour_experience | B | integral | 0 abonné à 999 AUD/mois |
| RE-17 | EA review: SFE Night Scalper | ForexBenchmark (test 2019) | retour_experience | C | resume_abstract | lecture partielle (texte + 8 backtests) ; ancien |
| RE-18 | EA review: NightWalker EA | ForexBenchmark (test 2019) | retour_experience | C | resume_abstract | lecture partielle (texte + 4 backtests) ; ancien |
| RE-19 | TwisterPro Scalper (page produit et avis) | MQL5 Market, 2026 | retour_experience | C | integral | avis anecdotiques |
| RE-20 | Kingdom Saga Gold (page produit et avis) | MQL5 Market, 2026 | retour_experience | C | integral | qualité d'historique 5 % ; 500 $ → 16 214 584 $ |
| RE-21 | GoldenShot (page produit et avis) | MQL5 Market, 2026 | retour_experience | C | integral | avis anecdotiques |
| RE-22 | Akali (avis négatifs) | MQL5 Market, 2026 | retour_experience | C | resume_abstract | avis vus en extrait seulement |
| RE-23 | CryonX EA MT5 (avis négatifs) | MQL5 Market, 2026 | retour_experience | C | resume_abstract | avis vus en extrait seulement |
| RE-24 | Forex Fury review (FPA) | Forex Peace Army | retour_experience | C | integral | 1re page d'avis ; faux avis signalés en 2016 |
| RE-25 | ProForexEA.com review (FPA) | Forex Peace Army | retour_experience | C | integral | 1re page d'avis |
| RE-26 | How to solve slippage problem (FF, pages 1-2) | Forex Factory, fil ouvert le 30/12/2025 | retour_experience | C | integral | avis de forum |
| RE-27 | FXCM Releases Detailed Data on the SNB Flash Crash (FF) | Forex Factory, 2015 | retour_experience | C | integral | données FXCM relayées |
| RE-28 | Best solution for spread stretch at rollover period (forum MQL5 452674) | forum MQL5, 2023 | retour_experience | C | integral | — |
| RE-29 | How do you deal with widening spreads at the rollover? (FF) | Forex Factory, 2016-2017 | retour_experience | C | integral | anecdotique |
| RE-30 | EurChf EurGbp Scalping EA (FF) | Forex Factory, 2009-2010 | retour_experience | C | integral | très anecdotique |
| RE-31 | Forbidden Trading Practices | FTMO | contexte | A | integral | règles changeantes |
| RE-32 | What are the Restricted/Prohibited Trading Strategies? | FundedNext, 13/11/2026 | contexte | A | integral | — |
| RE-33 | Trading Conduct and Security Standards | FundingPips | contexte | A | integral | — |
| RE-34 | Prop Firm EA Rules: FTMO, The5ers, FundedNext and E8 Compared | P. Petruschke (AlgoVerdict), 07/11/2026 | contexte | C | integral | FTMO partenaire ; E8 non revérifié |
| RE-35 | Additional information on the agreed product intervention measures (CFD) | ESMA, 27/03/2018 | contexte | A | resume_abstract | extraits substantiels |
| RE-36 | Orders and Execution (statistiques d'exécution) | Saxo | courtier_donnees | B | resume_abstract | lecture partielle (3 jeux mensuels) ; mois non indiqués |
| RE-37 | Slippage Statistics | FXCM | courtier_donnees | B | integral | — |
| RE-38 | IC Markets Review (2026) | BrokersProfile, 30/05/2026 | courtier_donnees | D | resume_abstract | site d'avis commercial ; extrait |

Total : 38 sources, dont 30 de catégorie `retour_experience`.

---

## 3. Fiches détaillées (chiffres exacts)

### 3.1 Audits de masse

**RE-01 — Sakamoto, 43 EA or populaires sur 11,5 ans**
- URL : https://www.mql5.com/en/blogs/post/773167
- **Protocole** :
  - 43 EA or payants, de 50 à 1 999 $ (médiane 299 $), démos gratuites ;
  - données réelles MetaQuotes XAUUSD de janvier 2015 à juillet 2026, M15, modèle « 1-minute OHLC », qualité d'historique 99 % ;
  - dépôt de 10 000 $, levier 1:500, réglages par défaut.
- **Résultats** :
  - 40 % « genuinely excellent » (PF > 2, DD equity max < 15 %) ;
  - 26 % « decent » (profitables, DD < 40 %) ;
  - 19 % des EA mesurables ont ruiné le compte, avec des DD equity de 60 % à 102 %.
- **Prix et avis** :
  - prix médian de 299 $ pour les excellents, contre 499 $ pour les ruinés ;
  - l'EA le plus cher (1 999 $, plus de cent avis élogieux) finit à PF 0,23 avec un DD de 99 % ;
  - plusieurs EA à moins de 200 $ ont un PF > 4 et un DD < 5 % ;
  - « Review counts predicted nothing either. Reviews are written in month one. Drawdowns arrive in year three. »
- **Limite admise par l'auteur** : « a 1-minute OHLC model can flatter thin-take-profit scalpers ». Les 40 % « excellents » sont donc un plafond, pas une estimation.

**RE-02 — fxea365, 312 EA, puis retest de 78 EA or en ticks réels**
- URL : https://fxea365.com/en/blog/mql5-312-ea-realtick-reverification
- **Phase 1** (312 EA payants testés, dont 263 ont tradé) :
  - 86 perdants (33 %) ;
  - 70 avec un DD max de 90 % ou plus (27 %, quasi-perte totale) ;
  - 33 non mesurables (16 sans rapport, 9 en timeout, 8 arrêtés).
- **Premier filtre** : rentable en OHLC, PF ≥ 1,3, au moins 300 trades, taux de réussite < 90 %. Les taux de réussite ≥ 90 % sont exclus car « many high-win-rate EAs use averaging down and martingale ».
- **Retest des 78 EA or retenus** (ticks Dukascopy, qualité 100 %) :
  - 66 tests terminés ; 62 EA ont tradé sous les deux modèles ;
  - PF médian : de 2,46 à 0,92 ;
  - PF < 1 : de 0 à 38 (61 %) ;
  - PF ≥ 1,3 : de 62 à 18 ;
  - exemples : Vex Gold EA de 15,82 à 0,98 (DD 56,3 %) ; LNT Gold X100 de 5,31 à 0,12 (DD 99,97 %, −9 997 $).
- **Effet du spread** : les spreads Dukascopy sont plus larges que ceux de MetaQuotes (environ 0,47 $ contre environ 0,07 $ selon leurs mesures). Vex Gold refait un PF de 3,00 en ticks réels MetaQuotes sur 2020–2026. L'effondrement est donc en grande partie un effet de spread : c'est précisément la sensibilité aux coûts.
- **Survivants** :
  - 4 EA rentables les 12 années avec un DD ≤ 30 % : GOLD Dynamics Pro (PF 2,63, DD 8,9 %), Vortex Gold EA (2,67, 16,3 %), X Prime EA (1,71, 25,5 %), Gold Albatross (1,62, 3,3 %, lot quasi fixe, +8 324 $, soit +1,4 à 12 % par an) ;
  - GOLD Dynamics Pro atteint « +$1.29 billion on paper », avec un lot plafonné à 200 dès fin 2015 : la composition rend le profit du backtest irréaliste.
- **Exclusion** : Ghost Xau, PF 915,46 en ticks réels.
- **Alerte** : vendeur. Son propre « GOLD KING v6 » affiche un taux de réussite de 83,1 %, un DD max de 91,3 % et une « history quality 5% ».

**RE-03 — Kotschote, 102 EA et 1 447 backtests (ticks réels, compte raw)**
- URL : https://www.mql5.com/en/blogs/post/782623
- **Échantillon** :
  - 57 EA sur 102 ne tradent que l'or ; 66 sur 102 sont sortis en 2026, dont 49 au second semestre ;
  - prix médian 399 $, moyenne 536 $ (de 39 à 2 800 $).
- **Backtests 2022–2025** :
  - PF médian 1,74 ;
  - 18 EA au-dessus de 3,0 et 8 en dessous de 1,0 ;
  - 55 EA sur 93 rentables chaque année ; 6 jamais.
- **Petits comptes** : EA avec un DD equity ≥ 50 % au moins une année : 29 sur 500 $, 11 sur 3 000 $, 8 sur 10 000 $.
- **Grilles** : 12 anciens EA sur 33 et 9 nouveaux sur 58 tradent une grille (d'après les trades, pas les descriptions).
- **2026** :
  - 51 nouveaux EA sur 56 sont rentables en backtest 2026, contre 23 anciens sur 34 ;
  - le PF des anciens en 2026 vaut environ 0,84 fois celui de 2022–2025 (IC à 95 % : 0,52–0,96) ;
  - hypothèse de l'auteur : les nouveaux EA ont été construits sur la hausse de l'or de 2025.
- **Live contre backtest** (EA avec au moins 13 semaines de live) :
  - PF live ≈ 0,9 fois celui du backtest en médiane : 0,90 pour les anciens (IC 0,75–0,95) et 0,93 pour les nouveaux (0,76–1,03) ;
  - en 8 semaines depuis le 01/10/2026, 12 EA de la liste ont perdu un signal live ; 5 étaient en drawdown, dont 2 crashs de compte confirmés.
- **Entonnoir de 102 à 10** :
  - 92 EA avec backtest et signal ;
  - 55 rentables les 4 années ;
  - 20 avec au moins un an de signal ;
  - 15 avec un PF live ≥ 1,3 ;
  - 10 sous 35 % de DD en backtest comme sur le signal ;
  - 8 de ces 10 restent rentables en 2026.
- **Gain par trade conservé en live** : The Gold Reaper environ 80 % ; Gold House environ 70 %.
- **Contre-exemple Zoomini** : DD max live 77,8 % contre un DD backtest de 680 $ à 0,01 lot ; PF live 1,02 contre 1,44 en backtest 2026 (au 26/11/2026).
- **Prix** : médiane de 549 $ pour les « strong » (16 EA) contre 324 $ pour les « weak » (22). Scalping Robot Pro à 1 999 $ perd néanmoins dans ses 12 backtests.

**RE-04 — crescent (dev.to), 91 EA audités sur les signaux live des vendeurs**
- URL : https://dev.to/crxscent/i-audited-91-mql5-market-expert-advisors-from-their-sellers-own-live-signals-572n
- **Notes attribuées** : 22 A, 18 B, 3 C, 20 D, 28 F.
- **PF** : 256 trades et PF 1,93 pour le signal médian ; 88 signaux sur 91 ont un PF > 1. L'auteur souligne que c'est un échantillon choisi par les vendeurs.
- **Drapeaux** (sur 91, un signal peut en cumuler plusieurs) :
  - historique court : 52 ;
  - profit venant de quelques trades : 43 ;
  - peu de trades depuis la sortie de la version : 41 ;
  - pyramidage : 22 ;
  - grille et moyenne à la baisse : 22 ;
  - « pennies before a steamroller » : 20 ;
  - pertes gardées plus longtemps que les gains : 14 ;
  - petit échantillon : 13 ;
  - drawdown sous-estimé : 8 ;
  - échec après la sortie : 8 ;
  - « fast scalping » : 6.
- **Après mise à jour** (57 produits avec au moins 20 trades après la dernière mise à jour) : PF médian de 1,81 avant contre 1,77 après ; 23 sur 57 se dégradent, 6 passent sous un PF de 1.

**RE-05 — Phan Van Khoa (forum MQL5), audit de 10 best-sellers scalping et martingale**
- URL : https://www.mql5.com/en/forum/517767
- **Constats** :
  - 9 sur 10 ont une note de risque élevée ;
  - signaux sur comptes de 50 à 300 $ (ou 100 à 200 EUR), levier 1:500 à 1:1000, historiques de 4 à 54 semaines ;
  - zéro abonné payant ;
  - « Around 80% of the profit … earned in the first 1–7 days » ; dernier mois jusqu'à −46,94 % ;
  - perte moyenne de 1,85 à 2,2 fois le gain moyen ;
  - 3 sur 10 déclarent grille ou martingale ; les 7 autres se disent « no martingale », ce qui est invérifiable ;
  - 6 sur 10 ont des avis de comptes perdus ou ruinés ; des signaux sont supprimés puis un nouvel EA est lancé.
- **Commentaire de C. Kotschote (09/10/2026)** :
  - il a perdu « roughly $30,000 on bought EAs and prop challenges » ;
  - exemple d'un EA à PF ≈ 4 en backtest mais < 1 sur le signal live des mêmes mois, avec un DD < 4 % contre > 70 % ;
  - sa règle : des lots qui montent après les pertes, ou plusieurs positions ouvertes ou fermées en même temps, signent une martingale, quoi qu'en dise la description.

**RE-06 — Funk, « 100+ MQL5 Signals & EAs »** (note D, marketing)
- URL : https://www.mql5.com/en/blogs/post/782774
- **Données** (96 signaux de 26 semaines ou plus) :
  - le pire trade typique vaut 7,8 fois le gain moyen ; 10 fois ou plus pour 36 signaux sur 96 ; 20 fois ou plus pour 12 ;
  - signal typique : gain moyen 7 $, pire trade 54 $.
- **Les « gagnants » cités sont lents** :
  - signal de Hyu Nobu : 73 semaines, 731 trades, 47 % de gagnants, PF 1,67, détention d'environ un jour, pire trade égal à 3,4 gains moyens ;
  - signal d'Adrian Patrick Roth : 28 semaines, 133 trades, 61 % de gagnants, PF 1,58, détention d'environ 9 h, pire trade égal à 1,3 gain moyen.
- **Alerte** : page de lancement d'Odysseus Gold, dont les chiffres mêlent backtest et live.

**RE-07 — The Robotic Trader, 30 EA revus, 2 recommandés**
- URL : https://therobotictrader.com/best-expert-advisors
- **Recommandés** :
  - Happy Gold : DD de 5,19 % à 7,15 % et PF de 4,71 à 6,79 à 2 % de risque ; à environ 5 % de risque, deux comptes du vendeur atteignent 32,73 % et 32,94 % de DD ;
  - Gold Trade Pro : DD balance max 31,95 %, PF 1,59, 370 jours pour récupérer la baisse de 2024.
- **Inconclusive** :
  - Night Hunter Pro (voir RE-15) ;
  - The Gold Reaper : les trois autres comptes du développeur, non liés depuis la page produit, ont baissé de 18,82 %, 31,19 % et 45,64 %.
- **Not Recommended** (extraits). Depuis le 28/10/2026, toute grille ou tout rattrapage, déclaré ou non, est automatiquement « Not Recommended ».
  - Forex Fury : un compte gagne 57 trades sur 58 et perd 96,10 % (de 13 893,74 $ à 195,15 $) ; DD de 3,80 % à 98,60 % sur trois comptes ; PF de 0,65 à 1,47.
  - GPS Forex Robot : DD 89,97 % contre « Only A 13% Drawdown » annoncé ; 91 % de réussite ; chacune des 20 grosses pertes est suivie d'un trade de rattrapage à 7 fois le lot.
  - FX Scalper X / 4X : DD max 75,48 % ; 4 568 trades sur 8 856 ajoutés à une position ouverte à un prix pire, par groupes jusqu'à 78, alors que la page dit « No grid · no martingale ».
  - FX Stabilizer : 1 971 paniers gagnants sur 1 988, mais les 17 paniers perdants coûtent en moyenne 36 fois un panier gagnant.
  - Forex Truck : DD 99,99 %, PF 0,92 ; un compte passe de 9 005,89 $ à 4,59 $ en juin 2026.
  - Forex Flex : DD 75,15 %, PF 1,65 sur le seul compte profitable ; les deux autres comptes réels ont perdu 99,90 % et 90,55 % ; pas de SL par défaut ; grille martingale.
  - Forex Diamond : DD 61,55 %, PF 1,01 sur plus de six ans (14 270 trades), gain absolu 7,07 % ; compte supprimé de Myfxbook.
  - Waka Waka : DD equity 72,42 % ; second compte « Waka Close » à 90,58 %.
  - Perceptrader AI : DD de 21,96 % à 68,64 % sur 4 comptes réels ; ancien « Recommended » retiré le 27/09/2026.
  - NightVision : 7 174 trades sur 5,75 ans, PF 1,06, DD 48,38 %, 68,81 % de réussite.
  - Quantum Emperor : perte moyenne environ 4 fois le gain moyen.
  - Range Breakout : PF 1,16, deux marchés perdants sur cinq.
  - Dark Gold : DD Myfxbook 51,30 % ; « every month made a profit on closed trades », grâce à une grille qui garde les perdants ouverts.

### 3.2 Études de cas individuelles

**RE-08 — Baasankhuu, 6 EA or populaires reconstruits trade par trade (2018–2026)**
- URL : https://www.mql5.com/en/blogs/post/781308
- **Logiques dupliquées** :
  - deux EA de vendeurs différents : 99 % des entrées à moins de 5 s d'intervalle et 95 % de prix d'ordres identiques ; 0 % de correspondance une fois décalés de 3 jours ;
  - noyau commun : ordres stop au plus haut et au plus bas des N derniers jours.
- **Années non montrées par le vendeur** : un EA trend-pullback testé sur 2018–2019 à lot fixe 0,01 fait −509 $ sur 1 000 $, PF 0,38, 5 gagnants sur 51 (9,8 %), DD 52 %, 16 pertes d'affilée. Cause : SL de 15 $ et TP de 90 $, alors que l'or bougeait rarement de 90 $ avant 2020.
- **Mois cachés** :
  - un multi-stratégie à PF 1,48 sur 2018–2026 n'a passé aucun ordre pendant des mois entiers : 18 mois pour une stratégie, 14 pour une autre ;
  - avec les mois manquants, le PF tombe à 0,54 et 0,62 ;
  - PF « honnête » de 1,05 à 1,14.
- **Coût supplémentaire par côté** (stratégie qui gagne environ 2,50 $ par trade) : PF de 1,48 à 0 $, 1,29 à 0,10 $, 1,15 à 0,20 $, 1,01 à 0,30 $. « Breakout orders at the London open often fill a little worse… »
- **Avantage limité aux marchés rapides** : un pullback scalper a réalisé 75 % de son profit 2020–2023 en 2020 seul (PF 4,28), puis un PF de 0,84 en 2023. Ses seuils étaient en dollars fixes.
- **Exposition simultanée** : un signal à 53 % de DD, sans martingale, cumulait jusqu'à 12 positions simultanées. À lot fixe 0,01, la même logique tient à environ 5–7 % de DD.
- **EA « IA/GPT »** : ceux qui ont besoin d'internet ne sont pas reproductibles dans le testeur.

**RE-09 — Kotschote, Scalping Robot Pro (XAUUSD M1, 1 999 $)**
- URL : https://www.mql5.com/en/blogs/post/781846
- **Protocole** : ticks réels, compte raw démo Vantage, levier 1:500, version 7.2, lot fixe 0,01.
- **Résultats sur 3 000 $** :

  | Année | Trades | Résultat | PF | Mois positifs |
  |---|---|---|---|---|
  | 2022 | 2 015 | −522 $ | 0,76 | 2 sur 12 |
  | 2023 | 1 503 | −407 $ | 0,73 | 2 sur 12 |
  | 2024 | 4 247 | −231 $ | 0,94 | 2 sur 12 |
  | 2025 | 22 740 | −2 893 $ (−96 %) | 0,84 | 1 sur 10 |

- **Sur 500 $** : −80 %, −80 %, −46 %, −79 %.
- **Payoff 2025** : 59,7 % de gagnants, gain moyen 1,16 $, perte moyenne 2,03 $. Il faudrait environ 64 % de gagnants pour être à l'équilibre ; il en a obtenu 57 à 63 % selon l'année. 2024 : environ +24 $ avant commission.
- **Page produit** : PF 4,02, 44 206 trades, environ 2,7 M$ de profit ; l'axe des dates contient le 29/02/2026, un jour qui n'existe pas.

**RE-10 — Kotschote, The Gold Reaper (taille de compte)**
- URL : https://www.mql5.com/en/blogs/post/783046
- **Backtests 2022–2025** : 12 tests, tous rentables ; DD equity max de 9,6 % à 23,2 %. 2022 est faible : +239 $ sur 3 000 $, PF 1,07, 6 mois négatifs sur 12.
- **Nombre de trades par an selon le compte** :
  - 10 000 $ : de 1 056 à 1 382 ;
  - 3 000 $ : de 789 à 1 157 ;
  - 500 $ : de 78 à 101, alors que les 78, 96, 101 et 83 trades figurent tous dans le run à 3 000 $.
- **Exposition** : jusqu'à 18 positions simultanées.
- **Signal 2265877** (au 26/11/2026) : +347,6 % en 109 semaines, DD max 16,9 %. Par trade, le live garde environ 80 % du backtest de 2025.

**RE-11 — Arribas, My AI Gold (799,95 $)**
- URL : https://www.mql5.com/en/blogs/post/778259
- **Payoff** : gain moyen 14,92 $ contre perte moyenne 20,44 $ (et non un 1:2) ; seuil d'équilibre environ 58 % pour 75 % de gagnants. Un SL plein a coûté 40,22 $.
- **Risque par défaut** :
  - 0,01 lot par tranche de 300 $, soit un SL égal à 13 % du compte ; deux SL simultanés, 27 % ;
  - courbe composée : de 10 000 $ à 16 M$ avec un DD de 54 % (−39 % en 2020, −48 % en 2021).
- **Avantage réel de sélection** : PF 1,04 avec des entrées aléatoires, 1,01 avec une règle simple, 2,22 avec ses propres choix.
- **Années non montrées** : aucun trade avant le 04/01/2016 ; sur l'or 2012–2015 réétiqueté, PF 1,28 contre 2,25 depuis 2019.
- **Live de mai à octobre** : PF 1,84 contre 2,69 en backtest. 89 trades concordent ; 25 trades live sont absents de la version actuelle (PF 0,58 ensemble).
- **Autre courtier** : seulement 77 % d'entrées communes.

**RE-12 — Arribas, Quantum Queen X (1 199,99 $)**
- URL : https://doittrading.com/insights/strategies/quantum-queen-x-review/
- **Structure** : grille sans aucun SL (0 sur 2 767 trades) ; de 2020 à octobre 2026, 1 589 paniers gagnants sur 1 590 (99,94 %) ; la perte unique vaut 104 % du compte.
- **Nuit du 06/10/2026** :
  - 19 achats, prix moyen 4 160, or à 4 136, soit une baisse d'environ 1 % ;
  - un nouveau compte de 1 000 $ finit à 57 $ ;
  - les 5 préréglages perdent de 94 à 96 % ;
  - chaque niveau de risque automatique laisse entre 24 et 57 $ ;
  - le coupe-DD à 15 % (désactivé par défaut) aurait coupé à 9 achats, avec −152 $ et un compte final de 878 $.
- **Stress test** : ruine dans 20,4 % des histoires à 1 000 $ et 49,3 % à 500 $.
- **Historique du produit** : l'ancien Quantum Queen avait 4,97 étoiles sur plus de 400 notes ; après des comptes vidés en juillet, une nouvelle page est repartie de zéro avis. Le signal lié (dépôt initial de 100 $) affichait 21 % de DD en avril 2026, puis 85 % et un solde nul en octobre. L'auteur précise qu'un solde nul peut aussi venir d'un retrait et ne parle donc pas de faillite.

**RE-13 — Arribas, comparatif Gold Reaper / Quantum Queen X / My AI Gold**
- URL : https://www.mql5.com/en/blogs/post/778261
- **The Gold Reaper** :
  - SL sur chaque trade ; 53 années-stratégies positives sur 56 ;
  - pire DD historique 8,46 % à 0,01 lot fixe sur 4 000 $ ; 95e centile du stress test 14,34 % ;
  - avec les 8 stratégies au lot minimum, DD de stress d'environ 574 $, soit 95,6 % du minimum de 600 $ affiché.
- **My AI Gold** : SL sur 1 459 trades sur 1 459.
- **Conclusion de l'auteur** : les deux EA avec stop ont survécu aux stress tests ; celui sans stop perd le compte dans une histoire sur cinq.

**RE-14 — Nakayama, journal d'incubation honnête (Donchian 128 barres, XAUUSD M15)**
- URL : https://www.mql5.com/en/blogs/post/774460
- **Stratégie** : buy stop et sell stop au plus haut et au plus bas des 128 dernières barres M15, dans une fenêtre de session en UTC ; stop initial 0,5 ATR ; trailing.
- **Correction d'un double comptage** : chaque fill réel était compté 4,3 fois en moyenne. Après correction, et après celle d'un double comptage de barre terminale, l'espérance passe de +0,3181 R (36 409 lignes) à +0,0068 R (6 576 lignes), PF 1,011.
- **Hors échantillon** (depuis 2018-02) : −0,1172 R ; une année en ticks réels : −0,0355 R, PF 0,933. « after costs, the current configuration has no edge I can demonstrate ».
- **Piège de simulateur** : remplir « au niveau » alors que le prix l'a déjà dépassé produit un « fictitious R+7.34 with an 88% win rate ».
- **Coût en part de la largeur du stop** : 7,20 % mesuré sur barres ; 12,20 % au 1er fill réel ; médiane 6,38 % sur 6 fills. Hypothèse préenregistrée : les stops de breakout se remplissent quand le spread est le plus large.
- **Taille d'échantillon** : environ 200 trades, soit environ 7 mois, avant que le P&L ait un poids statistique.

**RE-15 — Slingsby (The Robotic Trader), Night Hunter Pro : seul night scalper à long historique réel vérifié**
- URL : https://therobotictrader.com/night-hunter-pro-ea-review
- **Compte** : signal MQL5 856907, Myfxbook 8562210 (vérifiés), IC Markets réel depuis le 23/10/2020.
- **Résultats** :
  - 2 171 trades, 67,3 % de gagnants, PF 1,22 ;
  - gain moyen +0,65 A$, perte moyenne −1,11 A$ (perte moyenne 1,7 fois le gain moyen) ;
  - net +170,41 A$ pour 259,32 A$ de dépôts nets.
- **Coûts** : avant commission et swap, les trades ont fait 331,86 A$. Commission 130,26 A$ et swap 31,19 A$, soit 161,45 A$ ou 48,6 %. Reste environ 0,08 A$ par trade, contre environ 0,07 A$ par trade de frais : « less than a pip of extra cost per trade, on average, would have erased the profit ».
- **Construction saine** :
  - aucune grille, moyenne à la baisse ou martingale ; tous les trades à 0,01 lot ;
  - SL sur chaque trade, entre 16 et 79 pips (médiane 60) ;
  - entrées surtout entre 23:00 et 01:00 heure serveur, par ordres limite ;
  - 568 des 704 perdants sont clôturés par l'EA avant le stop ;
  - détention moyenne de 11,4 h, maximum 53,0 h ;
  - environ 7 trades par semaine (2 171 trades en 314 semaines).
- **Queues** : 18 pertes ont dépassé le stop, 9 après un week-end (−86,90 A$) et 9 autour du rollover (23:29–01:02 serveur). La pire : 206 pips (USDCAD, week-end du 01–02/02/2025) contre un stop à 40 pips. 16 des 18 datent de 2025–2026.
- **Week-ends** : 430 trades ouverts le vendredi et gardés le week-end ont rapporté −1,13 A$ au total.
- **Dynamique** :
  - années perdantes : 2023 (−3,72 A$) et 2025 (−4,92 A$) ;
  - 399 jours sous un plus haut ;
  - PF 1,14 depuis le 24/05/2022 (1 507 trades, +83,65 A$) : environ la moitié du profit est venue des 19 premiers mois.
- **Concentration** : les 10 meilleurs trades font 43,7 % du profit ; le meilleur 1 %, 61,9 % ; les 10 meilleurs jours, 54,7 %. Le compte reste profitable sans eux (test réussi).
- **Par paire** : 7 paires sur 9 gagnent ; AUDCAD (−7,97 A$) et EURCHF (−29,04 A$) perdent.
- **Test FTMO** (MT5 v6.74, données FTMO, du 01/01/2025 au 09/11/2026, 10 000 £, 0,33 lot au départ) :
  - fichier 1-Step : 515 trades, −779,88 £, PF 0,77 ; +108,41 £ avant frais, pour 594,77 £ de commission et 293,52 £ de swap ;
  - fichier 2-Step : 535 trades, −672,95 £, PF 0,79 ;
  - les deux échouent au 2-Step et au 1-Step.
- **Prix** : à 0,01 lot le compte fait environ 28 A$ par an ; « the US$2,800 price is more than a century of that profit ».
- **Avis d'acheteurs** (26/02/2023, rapportés par RE-15) : un acheteur sur 4 courtiers (IC Markets, Pepperstone, Tickmill, Fusion Markets) « never made an overall profit » et met en cause les conditions nocturnes et le slippage.
- **Signaux disparus** : trois signaux liés depuis la page produit (856906, 1067804, 1046432), plus 1067812, renvoient « not found ».

**RE-16 — Signal MQL5 856907 (page de la plateforme)**
- URL : https://www.mql5.com/en/signals/856907
- **Statistiques MQL5** :
  - 320 semaines, PF 1,20, prévision annuelle −35,70 %, 0 abonné à 999 AUD/mois ;
  - « 80% of growth achieved within 33 days. This comprises 1.47% of days out of 2241 days ».
- **Slippage de copie** par serveur : ICMarketsSC-Live31 0,51 (318 exécutions) ; Live27 0,54 (160) ; Live24 0,95 (18 498).
- **Avis d'un abonné** (Ant_X, 21/07/2021) : slippage moyen de 1 point (0,1 pip) en entrée comme en sortie, soit « about 10 % of the profit made by author (in pips) » ; « about 15% less profit than signal author ».

**RE-17 — ForexBenchmark, SFE Night Scalper** (lecture partielle)
- URL : https://forexbenchmark.com/eas/reviews/sfe-night-scalper/
- **Logique** : retour à la moyenne M5, fin de la session NY et début de la session Asie. « The most important timeframe… is the hour directly after the rollover, when the spreads are the highest. »
- **Risques listés** : « News, flash crashes, broker dependent ». « Higher lot sizes will lead to more slippage… which could end up in a much lower profitable or even unprofitable result. » La v6.0 semble avoir été optimisée sur 2015.
- **Backtests à lot fixe 0,1** (2010–2019, every tick, M5) :
  - AUDCAD : PF 1,13 (heure 0) et 1,24 (heure 1) ;
  - AUDUSD : 1,09 et 0,96 ;
  - CADCHF : 1,16 et 1,03 ;
  - CHFJPY : 1,33 (heure 21) et 1,35 (heure 22) ;
  - gain moyen proche de la perte moyenne ; 48 à 60 % de gagnants. Avantage mince.

**RE-18 — ForexBenchmark, NightWalker EA** (lecture partielle)
- URL : https://forexbenchmark.com/eas/reviews/nightwalker-ea/
- **Logique** : night scalper, retour à la moyenne M1, 15 paires.
- **Filtres** : news, krach boursier (S&P 500), jours fériés japonais le lundi ; maxSpreadPips=5, maxSpreadRelativeToAverage=3.8 ; filtre de triple swap ; pause du 23 décembre au 7 janvier ; waitAfterLossMinutes=120 ; maxCurrencyPositionsFriday=1.
- **Live** : « The live signal had one big loss during the flash crash of AUD and JPY pairs in Jan 2019. »
- **Backtests Dukascopy à 0,1 lot** (2010–2019) : AUDCAD PF 2,20, AUDNZD 1,81, CHFJPY 2,05, EURCAD 1,86 ; 68 à 76 % de gagnants, perte moyenne > gain moyen (AUDCAD 6,89 contre −8,96 ; CHFJPY 10,22 contre −15,52).

### 3.3 Avis d'acheteurs MQL5 Market (anecdotiques, mais chiffrés)

**RE-19 — TwisterPro Scalper** (XAUUSD M15, environ 400 $)
- URL : https://www.mql5.com/en/market/product/166740
- **Test live sur TMGM** (17/08–24/09/2026) : 17 trades, −38,86 $, PF 0,30, 58,8 % de gagnants ; gain moyen +1,66 $, perte moyenne −7,92 $ (environ 4,8 fois). Le signal du vendeur lui-même fait +5,11 $ contre −10,51 $.
- **Autre acheteur** :
  - passé de FP Markets Raw à Vantage Raw ECN (compte TMGM ouvert mais non approvisionné), il constate : « The spread on these brokers is still 10 or 11 points for XAUUSD », même avec un VPS MQL à moins de 1 ms ;
  - pertes de 2 à 3 fois les gains ;
  - « backtests using all real ticks don't record most of the losing trades » ;
  - « until June the expert advisor was working well, but then with the new versions it started accumulating more losses ».
- **Troisième acheteur** : groupe Telegram en pertes pendant que le signal était positif ; courbe baissière sur 5 courtiers.

**RE-20 — Kingdom Saga Gold**
- URL : https://www.mql5.com/en/market/product/194901
- **Avis** : en ticks réels indépendants, −58,64 % sur janvier–octobre 2026 ; environ 3,56 $ gagnés en octobre sur 500 $.
- **Réponse du développeur** : les résultats 2016–2026 de la page ont une qualité de données de 5 %, car le serveur démo IC Markets n'a de données XAUUSD détaillées que depuis le 01/04/2026.
- **Promesses** : « Finale » à 5 % de risque, 500 $ → 16 214 584 $ ; DD 3,45 % au réglage par défaut ; 62 % des trades fermés en moins d'une minute.
- **Signal réel** : 500 $ → 809,80 $ (+61,96 %) du 08/09 au 30/11/2026, historique de moins de 3 mois.
- **Bonne pratique à retenir** : délai d'exécution simulé de 150 ms dans le testeur.

**RE-21 — GoldenShot** (249 $)
- URL : https://www.mql5.com/en/market/product/185207
- **Avis des 18–19/09/2026** : « 0 losses so far », « win rate close to 100% ».
- **Avis suivants** :
  - 24/09 : « dopo 2 mesi in reale sono sotto del 15% » ;
  - 29/09 : « hit stop loss and wiped out last month's profits » ;
  - 11/10 (Rizwan Ahmed) : solde à plat après 2 à 3 mois ;
  - 29/10 (Hans Moller) : 50 trades, 43 gagnants, +182,03 $, gain moyen 14,84 $ contre perte moyenne 65,13 $ ; une perte de 138,47 $ vaut plus de 9 gains.
- **Le vendeur lui-même** : « When hundreds of copies of the same EA stack orders on the same price, you get crowded fills, worse slippage, and stop hunts. »

**RE-22 — Akali** (avis vus en extrait)
- URL : https://www.mql5.com/en/market/product/160280
- **Avis** :
  - « In one month, I lost $98.74, but when I backtested that exact same date range… it says i should have made $294.37 » ; gains d'environ 7 % des pertes, d'où « you need to win over 90% of your trades just to BREAK EVEN » ;
  - « worked very well on a Vantage demo… Once I moved it to a Vantage real account it has been pitiful » ;
  - « 400 pip stops » ;
  - « 8 weeks. Only 2 with a small profit ».

**RE-23 — CryonX EA MT5** (avis vus en extrait)
- URL : https://www.mql5.com/en/market/product/157590
- **Avis** :
  - comptes IC Markets Raw perdants alors que le signal du vendeur gagne sur les mêmes trades ;
  - « I started with 1000… went up to 1238.87… by 3/6/27 the account went down to 513.38. Just shows that running a demo for 30 days is not enough » (date recopiée telle quelle) ;
  - « 3 positions and lost 2, so my account down 40% ».
- **Réponse du vendeur** : les écarts viennent de « broker execution, spread, commission, slippage, and liquidity, particularly on XAUUSD ».

### 3.4 Forums et Forex Peace Army

**RE-24 — FPA, Forex Fury** (2,558/5 sur 128 avis ; « multiple fake and highly suspicious positive reviews » en août–septembre 2016)
- URL : https://www.forexpeacearmy.com/forex-reviews/12226/forex-fury-review
- **Avis** :
  - les set files du vendeur n'ont pas de stop loss ;
  - « 12 good little trades, 1 big bad trade » ;
  - un groupe Telegram de 73 membres où « not one of us has managed to get this EA to work » ;
  - « The Myfxbook results is no SL and is demo » ;
  - TP de 5 pips, SL de 29 pips, 70 à 80 % de trades perdants à partir d'octobre ; equity de 1 000 $ à 100 $ et quelques en 7 mois ; « 93% winning was a boast ».

**RE-25 — FPA, ProForexEA / PRO VSA**
- URL : https://www.forexpeacearmy.com/forex-reviews/15505/proforexea-trading-robots
- **Avis** :
  - « EA fails on live does good on demo due to slippage » ;
  - comptes réels tombés à 0 chez ICM, Pepperstone, Tickmill et Renesource ;
  - 2 000 EUR payés ;
  - « promising on Demo but a complete loss of capital on live account ».
- **Incident** : ordres ouverts chaque seconde avec un lot multiplié par 10 (0,01 / 0,1 / 1 / 10 / 100 / 100 ; 211,11 lots au total sur USDJPY).
- **Règle de courtier rapportée** : AAFX interdit les trades de moins de 30 s et « delete all my profit ».
- **Réponse du développeur** : « If your broker has different trading conditions on a demo and on a live account - change the broker. »

**RE-26 — Forex Factory, « How to solve slippage problem »** (pages 1–2)
- URL : https://www.forexfactory.com/thread/1377048-how-to-solve-slippage-problem
- **Témoignages** :
  - EA rentable sur démo Exness, perdant en réel ;
  - « A -2 pip slip is enough to turn a winner into a loser » ;
  - « Even a 0.5–1 pip negative slip… can completely distort the edge » ;
  - XMT scalper : ne marchait qu'avec un courtier B-book (« saved 100-200 ms »), puis réacheminement vers le A-book une fois rentable.
- **Conseils récurrents** : VPS proche du courtier ; liquidité passive (« limit-on-touch ») hors news ; « During CPI/NFP, the best fix is often skipping the first minute ».

**RE-27 — Forex Factory, données FXCM sur la SNB** (15/01/2015)
- URL : https://www.forexfactory.com/thread/530555-fxcm-releases-detailed-data-on-the-snb-flash
- **Données FXCM** :
  - « almost no available liquidity for approximately 40 minutes » ; un autre post parle d'environ 45 minutes ;
  - spreads EURCHF moyens de 2 000 à 3 000 pips, range moyen de 6 000 pips, baisse de 40 % en quelques secondes ;
  - post #14 : plus de 3 000 clients FXCM détenaient un peu plus d'1 milliard de dollars de positions EURCHF pour environ 80 M$ de collatéral ; « 44 standard deviation moves » ; « negative equity balances owed to FXCM of over $225 million ».
- **Suite** : FXCM a cessé de proposer les devises arrimées. Selon un intervenant (post #16), EBS a fixé le plus bas valide d'EURCHF à 0,85.

**RE-28 — Forum MQL5 452674, spreads au rollover**
- URL : https://www.mql5.com/en/forum/452674
- **William Roeder (modérateur)** : « Most brokers with variable spreads widen considerably at end of day (5 PM ET) ± 30 minutes » ; GBPJPY spread moyen 26 points, maximum moyen 134 ; EURCHF 18 et 106.
- **Témoin** : NZDCHF à environ 20 pips au rollover « even my account is Raw Spread » ; « from a BE trade, it turns to a 2R lose trade ».
- **Conseil** : utiliser le spread maximum plutôt que le spread moyen dans le calcul du SL, ou calculer le spread max par heure.

**RE-29 — Forex Factory 604325, spreads au rollover** (2016–2017)
- URL : https://www.forexfactory.com/thread/604325-how-do-you-deal-with-widening-spreads-at
- **Témoignage** : prix qui « spike around 5PM, sometimes to 20 pips even on majors » (démo Oanda).
- **Consensus** : ne pas trader cette fenêtre ; les scalpers « with 20pip SL » devraient fermer avant la clôture de NY.

**RE-30 — Forex Factory 212390, EA de scalping EURCHF/EURGBP** (2009–2010)
- URL : https://www.forexfactory.com/thread/212390-eurchf-eurgbp-scalping-ea
- **Récit** : excellents backtests puis, dès le lancement en live, « Not a pretty picture ». Un intervenant prévient : « hopefully it doesn't blow up when price isn't ranging » ; l'auteur répond que c'est « notoriously the problem with EA's that scalp these pairs ». Anecdotique.

### 3.5 Prop firms et régulateur (catégorie contexte)

**RE-31 — FTMO, Forbidden Trading Practices**
- URL : https://ftmo.com/en/forbidden-trading-practices/
- **Interdits** :
  - utiliser « any software, artificial intelligence, ultra-high-speed tools, or mass data entry that might manipulate, abuse, or give you an unfair advantage » ;
  - le gap trading, dont l'ouverture de trades « two hours or less before a relevant financial market is closed for at least two hours » ;
  - les EA rendant le compte « hyperactive », soit « more than 2,000 server requests per day ».

**RE-32 — FundedNext, stratégies restreintes** (mise à jour du 13/11/2026)
- URL : https://help.fundednext.com/en/articles/8020351-what-are-the-restricted-prohibited-trading-strategies
- **Quick Strike** : positions fermées moins de 30 s après l'ouverture. Le critère est la part du profit total issue de ces trades : avertissement à 20 %, violation à 30 % ; sur compte financé, résiliation et confiscation du profit Quick Strike.
- **Autres interdits** : HFT, tick scalping, latence, arbitrage, grille.
- **Hyperactivité** : « 200 trades or 2,000 server messages in a single day » ; compte désactivé à 15 000 messages par jour.
- **Market Settlement Trading** : fenêtre de 00:00 à 02:00 heure serveur ; « positions opened during settlement periods are typically subject to slippage, requotes, or post-trade corrections that would eliminate or reverse any apparent gains ».
- **« Guarantee of profit during low liquidity »** : le « dead zone » de la transition US/Asie est explicitement visé.

**RE-33 — FundingPips, Trading Conduct and Security Standards**
- URL : https://help.fundingpips.com/hc/en-us/articles/34505029138449-Trading-Conduct-and-Security-Standards
- **EA tiers** : permis seulement « strictly as a trade or risk manager ».
- **Automatisation complète** : seulement avec son propre EA et une preuve de propriété (code source .mq5, historique de versions…) ; « A compiled binary on its own is not proof ».
- **Connexion** : VPN et VPS interdits.

**RE-34 — AlgoVerdict, règles EA de FTMO, The5ers, FundedNext et E8** (au 07/11/2026 ; E8 au 01/10/2026, non revérifié)
- URL : https://algoverdict.com/en/compare/prop-firm-ea-rules
- **FTMO** :
  - plafond de 400 000 $ par trader ou par stratégie, les trades identiques d'EA tiers comptant dans ce plafond ;
  - au plus 200 ordres ouverts et 2 000 positions ;
  - sur le Standard FTMO Account (compte financé), aucune exécution de 2 min avant à 2 min après certaines news, SL et TP déclenchés inclus ; challenge et comptes Swing exemptés.
- **The5ers** : code source requis, « scalping during the rollover night » interdit, bulk trading et bracketing autour des news interdits.
- **FundedNext** :
  - EA seulement en add-on payant, sur comptes de moins de 50 000 $ ;
  - plafond de 300 000 $ par stratégie EA, pas de trades identiques entre comptes ;
  - EA « pass » interdits (exemples cités : Prop Pilot EA, Forex Flex EA, X Pass Bot) ;
  - profits réalisés de 5 min avant à 5 min après une news comptés à 40 % seulement sur comptes financés.
- **E8** : au plus 50 % des trades de moins d'une minute ; 2 000 requêtes par jour ; « one strategy per user ».

**RE-35 — ESMA, mesures d'intervention sur les CFD** (27/03/2018)
- URL : https://www.esma.europa.eu/sites/default/files/library/esma35-43-1000_additional_information_on_the_agreed_product_intervention_measures_relating_to_contracts_for_differences_and_binary_options.pdf
- **Chiffres** : « 74-89% of retail investor accounts typically lose money on their investments, with average losses per investor ranging from €1,600 to €29,000 ».
- **Méthode** : le pourcentage par fournisseur est calculé tous les 3 mois sur 12 mois glissants, frais inclus.

### 3.6 Données d'exécution des courtiers

**RE-36 — Saxo, statistiques d'exécution FX publiées mensuellement** (trois jeux de tableaux lus, mois non indiqués dans le texte récupéré)
- URL : https://www.home.saxo/rates-and-conditions/forex/orders-and-execution
- **Ordres au marché, XAUUSD** : amélioration 42,5 % / zéro 13,4 % / négatif 44,1 % (moyenne nette −0,2) ; puis 43,1 / 13,1 / 43,8 (−0,2) ; puis 42,9 / 13,3 / 43,8 (−0,7).
- **Ordres au marché, EURUSD** : 21,0 / 57,5 / 21,4 (0,0).
- **Exécution** : vitesse moyenne de 12 à 15 ms.
- **Stops au repos, XAUUSD** :
  - 73,6 % négatifs (−8,1 « pips » en moyenne quand glissés ; nette 5,9) ;
  - puis 76,0 % (7,9 ; 5,9) ;
  - puis 75,6 % (6,4 ; 4,7).
- **Stops au repos, XAGUSD** : 93,0 % ou 91,3 % négatifs.
- **Stops au repos, FX** : EURUSD 10,8 % négatifs (0,2 pip) ; GBPJPY 41,5 % ; GBPUSD 25,5 %.
- **Limites au repos, XAUUSD** : améliorées dans 76,4 % des cas (+8,0 en moyenne quand améliorées ; nette 6,1), puis 78,5 % (6,9 ; 5,5).
- **Unité** : la valeur du « pip » de Saxo sur XAUUSD n'est pas précisée dans le texte lu. Ne pas convertir en dollars sans vérification.

**RE-37 — FXCM, statistiques de slippage** (période indiquée : « 1 January, 2025 to 31 December, 2026 »)
- URL : https://www.fxcm.com/markets/execution/slippage-statistics/
- **Tous ordres confondus** : 30,83 % de slippage positif, 14,64 % négatif.
- **Par type d'ordre** : 74,58 % des ordres limite et limite d'entrée en slippage positif ; 57,42 % des ordres stop et stop d'entrée en slippage négatif.
- **Conclusion de FXCM** : « Stop and stop entry orders are most likely to receive negative slippage » ; une limite d'entrée « may be a better option than using a stop entry order » autour des news, au prix d'une exécution non garantie.

**RE-38 — BrokersProfile, revue d'IC Markets** (extrait seulement ; site d'avis commercial, note D)
- URL : https://brokersprofile.com/forex-brokers/ic-markets-review
- **Protocole** : test de 28 jours en mars–avril 2026, deux comptes réels de 500 $.
- **Résultats déclarés** :
  - EURUSD sur Raw Spread MT5 : « average market order fill time of 36 ms » pendant le chevauchement Londres–New York ;
  - « Slippage was broadly symmetric… negative slippage when observed was typically under 0.3 pips » ;
  - « zero requotes across all 480 market orders ».
- **Limite** : invérifiable ; aucune donnée XAUUSD exploitable.

---

## 4. Causes d'échec récurrentes et fréquence approximative

Il est impossible de donner une fréquence globale rigoureuse : les échantillons sont biaisés et se recoupent. Les ordres de grandeur sont donc donnés par échantillon.

**Ordres de grandeur de survie** :
- 19 % des 43 EA or populaires ruinés en 11,5 ans de backtest optimiste (RE-01) ;
- 27 % des 263 EA qui tradent avec un DD ≥ 90 % (RE-02) ;
- 28 sur 91 notés F et 20 sur 91 notés D (RE-04) ;
- 10 sur 102 passent quatre filtres empilés (RE-03) ;
- 2 sur 30 « Recommended » (RE-07).

En retenant les filtres sérieux, seulement 5 à 10 % environ des EA commerciaux populaires résistent.

| # | Cause | Indices de fréquence (échantillon) | Mécanisme | Sources |
|---|---|---|---|---|
| 1 | Backtest flatteur : modèle de ticks, spread de démo ou de MetaQuotes, données de mauvaise qualité | 61 % des EA or rentables en OHLC deviennent perdants en ticks réels Dukascopy (38 sur 62) ; Scalping Robot Pro perd dans ses 12 backtests en ticks réels contre un PF de 4,02 affiché ; qualité d'historique de 5 % (Kingdom Saga) | TP serrés remplis en OHLC ; spread moyen de l'or d'environ 0,47 $ chez Dukascopy contre environ 0,07 $ chez MetaQuotes ; données incomplètes (qualité 5 %) | RE-02, RE-09, RE-20, RE-01 |
| 2 | Grille, martingale, moyenne à la baisse, trades de rattrapage | 22 sur 91 signaux (24 %) ; 12 sur 33 anciens EA et 9 sur 58 nouveaux ; 3 sur 10 best-sellers déclarés, 7 « sans martingale » invérifiables ; règle « grid = Not Recommended » chez The Robotic Trader | Taux de réussite de 99 % ou plus, puis une perte supérieure au compte (104 %) ; 17 paniers perdants coûtent 36 fois un panier gagnant | RE-04, RE-03, RE-05, RE-07, RE-12 |
| 3 | Payoff asymétrique (« pennies before a steamroller ») | 20 sur 91 (22 %) ; pire trade médian 7,8 fois le gain moyen ; au moins 10 fois pour 38 % des signaux ; perte moyenne de 1,85 à 2,2 fois le gain moyen chez 10 best-sellers | Seuil d'équilibre = perte moyenne / (gain moyen + perte moyenne) ; 64 % requis chez Scalping Robot Pro, plus de 90 % chez Akali | RE-04, RE-06, RE-05, RE-09, RE-19, RE-21, RE-22 |
| 4 | Coûts (commission, spread, swap) supérieurs à un avantage mince | Night Hunter : 48,6 % du profit avant frais ; PF de 1,48 à 1,01 avec +0,30 $ par côté ; Scalping Robot Pro : +24 $ avant commission en 2024 ; Donchian XAUUSD : PF 1,011 | Plus la fréquence est haute (22 740 trades par an), plus la commission domine | RE-15, RE-08, RE-09, RE-14 |
| 5 | Slippage et exécution : ordres stop, breakouts, latence, démo contre réel, B-book contre A-book | Stops XAUUSD chez Saxo : 73,6 à 76,0 % négatifs ; FXCM : 57,42 % des stops négatifs ; nombreux récits « démo gagnante, réel perdant » | Les stops se remplissent quand le spread est le plus large (7,20 % contre 12,20 % du stop) ; la démo ne simule pas la profondeur | RE-36, RE-37, RE-14, RE-24, RE-25, RE-26, RE-22, RE-23 |
| 6 | Dépendance au courtier ou au serveur | My AI Gold : 77 % d'entrées communes chez un autre courtier ; slippage de copie de 0,51 à 0,95 pip selon le serveur IC Markets ; CryonX perdant chez IC Markets Raw | Flux de prix différent, donc signaux différents | RE-11, RE-16, RE-23 |
| 7 | Changement de régime et surajustement à une période | 75 % du profit 2020–2023 réalisé en 2020 ; PF des anciens EA × 0,84 en 2026 ; trend-pullback à −509 $ sur 2018–2019 ; Night Hunter à PF 1,14 depuis 2022 contre 1,22 au total | Seuils en dollars fixes ; EA construits sur la hausse de l'or de 2025 | RE-08, RE-03, RE-15 |
| 8 | Périodes cachées et données triées | Mois perdants sautés (18 et 14 mois) ; aucun trade avant 2016 ; 25 trades live absents de la version actuelle (PF 0,58) | Le vendeur montre les années favorables | RE-08, RE-11 |
| 9 | Événements de queue : rollover, week-end, banques centrales, flash crash | 18 trades sur 2 171 au-delà du stop (206 pips contre un stop à 40) ; SNB 2015 ; flash crash AUD/JPY de janvier 2019 | SL non exécutable faute de liquidité ; spread de 20 pips au rollover | RE-15, RE-27, RE-18, RE-28, RE-29 |
| 10 | Sur-risque par défaut, petits comptes, positions simultanées | DD ≥ 50 % : 29 EA sur 500 $ contre 8 sur 10 000 $ ; 1 SL = 13 % du compte ; 12 positions simultanées donnent un DD de 53 % contre 5–7 % ; jusqu'à 18 positions | Le lot minimum de 0,01 est trop gros pour un petit compte ; risques corrélés | RE-03, RE-11, RE-08, RE-10, RE-13 |
| 11 | Historiques courts, signaux supprimés ou sélectionnés | 52 sur 91 avec historique court ; 12 EA ont perdu un signal en 8 semaines ; signaux « not found » ; comptes supprimés de Myfxbook | Biais de survie de la vitrine | RE-04, RE-03, RE-15, RE-07, RE-05 |
| 12 | Marketing trompeur, faux avis, résultats en démo | FX Scalper X dit « No grid » alors que 4 568 trades sur 8 856 sont des ajouts ; GPS annonce 13 % de DD pour 89,97 % ; faux avis Forex Fury en 2016 ; Myfxbook en démo sans SL ; 500 $ → 16 214 584 $ | — | RE-07, RE-24, RE-20, RE-09 |
| 13 | Encombrement (même logique, mêmes niveaux) | 99 % des entrées à moins de 5 s entre deux EA ; « hundreds of copies » ; plafonds par stratégie chez FTMO et FundedNext | Fills encombrés, stop hunts, rejet en prop firm | RE-08, RE-21, RE-34 |
| 14 | Règles de prop firm | Night Hunter échoue aux 2 challenges FTMO ; Quick Strike à 30 s ; E8 : 50 % des trades au-delà d'une minute ; FTMO : 2 000 requêtes par jour, news ±2 min | Compte résilié sans perte de marché | RE-15, RE-31, RE-32, RE-34 |
| 15 | Mises à jour fréquentes, version non validée en live | 41 sur 91 avec trop peu de trades après la sortie ; 23 sur 57 se dégradent après mise à jour ; « with the new versions it started accumulating more losses » | Le live publié valide une autre version | RE-04, RE-19, RE-15 |

---

## 5. Ce qu'ont en commun les rares systèmes durables

Les cas retenus sont des comptes réels longs et vérifiés, ou des EA qui passent des filtres sévères :
- Night Hunter Pro : 6 ans en réel (RE-15, RE-16) ;
- The Gold Reaper : signal de 107 à 109 semaines (RE-03, RE-10, RE-13) ;
- les 4 survivants sur 12 ans de RE-02 (backtests seulement) ;
- les « gagnants lents » de RE-06 ;
- les « Recommended » de RE-07.

Traits partagés :
1. **Aucune grille, martingale ni moyenne à la baisse. Un SL réel côté courtier sur chaque trade** : Night Hunter 2 171 sur 2 171 ; My AI Gold 1 459 sur 1 459 ; Gold Reaper. Les deux EA avec stop survivent aux stress tests ; celui sans stop perd le compte dans 20,4 % des histoires (RE-13).
2. **Lot fixe ou risque fixe modéré, sans composition agressive.** Gold Albatross, le seul à lot quasi fixe, fait +1,4 à 12 % par an pour un DD de 3,3 % (RE-02). Happy Gold reste à 5–7 % de DD à 2 % de risque, mais monte vers 33 % à environ 5 % de risque (RE-07).
3. **Exposition simultanée limitée** : une position par paire et par direction chez Night Hunter. À l'inverse, 12 à 18 positions empilées font exploser le DD (RE-08, RE-10).
4. **Historique réel de plus de 24 mois et de plus de 300 trades** (critère de RE-07), avec un live qui suit le backtest à environ 70–90 % (RE-03).
5. **Profit robuste au retrait des meilleurs trades** : Night Hunter reste profitable sans son meilleur 1 % (RE-15).
6. **Fréquence modérée et détention en heures plutôt qu'en secondes** : Night Hunter environ 7 trades par semaine pour 11,4 h de détention moyenne ; « gagnants lents » détenus 9 h à un jour, avec un pire trade égal à 1,3–3,4 gains moyens.
7. **PF modeste mais stable** : Night Hunter 1,22 (1,14 récemment) ; Gold Reaper 2,02 en live ; survivants de RE-02 de 1,62 à 2,67. Un PF de backtest très élevé (supérieur à 4, 15,82, 915,46) est un signal d'alarme, pas une qualité.
8. **Transparence** : signaux non supprimés, DD publié conforme à la réalité (Night Hunter : 13,91 % mesuré contre 13,92 % annoncé).

Fragilité des « durables » : leur avantage est mince et s'érode. Night Hunter passe de PF 1,22 à 1,14, échoue sur FTMO et a connu deux années légèrement négatives. Gold Reaper n'a qu'environ deux ans de live. Aucun cas lu ne montre un scalper « haute fréquence » (détention de quelques secondes ou minutes) rentable en réel sur plusieurs années chez un courtier retail.

---

## 6. Règles des prop firms à intégrer si l'EA doit servir en prop

À vérifier avant tout usage : ces règles changent souvent et sont datées de novembre–décembre 2026.

| Firme | Contrainte | Conséquence pour l'EA |
|---|---|---|
| FTMO | Plus de 2 000 requêtes serveur par jour = hyperactif ; outils IA ou ultra-rapides donnant un avantage indu interdits ; gap trading moins de 2 h avant une fermeture interdit ; Standard FTMO Account (financé) : aucune exécution de 2 min avant à 2 min après une news, SL et TP compris ; plafond de 400 000 $ par stratégie (les EA tiers identiques comptent) ; au plus 200 ordres ouverts | Limiter les modifications d'ordres (un trailing modifié à chaque tick peut dépasser le plafond de requêtes) ; filtre news qui annule aussi les ordres en attente ; fermer avant le week-end sur le Standard |
| FundedNext | Quick Strike : trades de moins de 30 s (avertissement à 20 %, violation à 30 % du profit) ; HFT, tick scalping, grille interdits ; 200 trades ou 2 000 messages par jour ; fenêtre 00:00–02:00 serveur ; EA en add-on sur comptes de moins de 50 000 $ ; news ±5 min comptées à 40 % | Durée minimale de détention de 30 s au moins, idéalement plus d'une minute ; pas d'avantage concentré au rollover |
| E8 | Au plus 50 % des trades de moins d'une minute ; 2 000 requêtes par jour ; une stratégie par utilisateur | Idem |
| The5ers | Code source requis ; SL visible ; scalping du rollover interdit ; trades identiques à d'autres utilisateurs interdits | EA maison avec code source ; pas de night scalper |
| FundingPips | EA tiers seulement comme gestionnaire ; automatisation complète seulement avec son propre EA et une preuve de propriété ; VPN et VPS interdits | Conserver le code source et l'historique git comme preuve |

---

## 7. Exécution : ce que disent les données (implications pour IC Markets Raw)

1. **Type d'ordre**. Chez deux courtiers qui publient leurs chiffres, les ordres stop subissent surtout du slippage négatif (FXCM 57,42 % ; Saxo XAUUSD 73,6 à 76,0 %), alors que les limites sont surtout améliorées (FXCM 74,58 % ; Saxo XAUUSD 76,4 à 78,5 %). Pour une entrée de breakout par buy stop ou sell stop, il faut donc compter un coût de slippage positif et structurel, en plus du spread.
2. **Fills au pire moment**. Nakayama mesure 12,20 % de la largeur du stop au 1er fill, contre 7,20 % estimés sur barres (RE-14). Le coût réel d'un breakout est sous-estimé par les échantillons de spread pris sur barres.
3. **Ordre de grandeur sur l'or**. Une stratégie qui gagne environ 2,50 $ par trade voit son PF passer de 1,48 à 1,01 avec 0,30 $ de coût supplémentaire par côté (RE-08). Spreads XAUUSD observés sur comptes raw : 10 à 11 points (RE-19). Spreads moyens selon la source de ticks : Dukascopy environ 0,47 $ contre MetaQuotes environ 0,07 $ (RE-02).
4. **Rollover**. Les spreads s'élargissent de 17 h ET ± 30 min (RE-28). Les SL peuvent être franchis de beaucoup (RE-15) et les prop firms ciblent cette fenêtre (RE-32, RE-34).
5. **Latence**. Un VPS proche du courtier est le conseil le plus cité (RE-26), mais il ne supprime pas le slippage : « there is no fix to this ». IC Markets EURUSD : 36 ms et slippage symétrique selon un site d'avis (RE-38, invérifiable).
6. **Démo contre réel**. Les démos remplissent instantanément, sans profondeur (RE-26) ; plusieurs EA gagnants en démo perdent en réel (RE-22, RE-24, RE-25). Seul un compte réel à petite taille valide l'exécution.

---

## 8. Hypothèses de stratégies candidates (issues des retours d'expérience)

Ce sont des pistes à tester, pas des recommandations. Chaque hypothèse doit passer :
- des ticks réels du courtier cible ;
- un stress de coûts (+0,10 / +0,20 / +0,30 $ par côté sur l'or, +0,2 à +0,5 pip sur le FX) ;
- un walk-forward ;
- un Monte Carlo sur l'ordre des trades ;
- une incubation réelle de 200 trades ou plus, journal de slippage à l'appui.

### H1 — Breakout de session sur XAUUSD, une position, stop réel, filtre de spread
- **Source d'avantage** : expansion de volatilité aux ouvertures de Londres et de New York, flux directionnels. C'est la logique commune des EA or qui durent : ordres aux extrêmes des N dernières barres ou des N derniers jours (RE-08). The Gold Reaper, multi-breakout, a 109 semaines de live et garde environ 80 % du backtest (RE-10).
- **Symboles** : XAUUSD (éventuellement XAGUSD, à exclure si le slippage des stops ressemble aux 91–93 % négatifs de Saxo).
- **Unité de temps** : M5–M15.
- **Horizon** : de quelques minutes à quelques heures, fermeture forcée avant le rollover (pas de position après 22:30 serveur).
- **Plages de paramètres** :
  - canal ou range de 20 à 128 barres M15 (Nakayama utilise 128) ;
  - SL de 0,5 à 1,0 ATR(14) ;
  - TP de 1,5 à 2,5 R ou trailing ;
  - seuils exprimés en ATR, jamais en dollars fixes (RE-08) ;
  - filtre de spread autour de 0,30–0,35 $ (à calibrer sur IC Markets) ;
  - pas d'entrée de 2 à 15 min avant ou après les news majeures.
- **Sensibilité aux coûts** : élevée. Un breakout Donchian bien fait n'a que +0,0068 R d'espérance (PF 1,011) après correction (RE-14). Exiger PF ≥ 1,3 avec +0,20 $ par côté et PF ≥ 1,15 avec +0,30 $ par côté.
- **Fréquence attendue** : 80 à 300 trades par an et par stratégie. Repère : Gold Reaper (8 stratégies) fait 78 à 101 trades par an sur 500 $ et 1 056 à 1 382 sur 10 000 $.
- **Preuves** : RE-08, RE-10, RE-13, RE-14, RE-36, RE-37, RE-02.

### H2 — Retour à la moyenne en fin de session NY et en Asie (« night scalper ») avec entrées limite et filtres de queue
- **Source d'avantage** : bruit de retour à la moyenne en liquidité faible. L'avantage est réel mais mince : Night Hunter à PF 1,22 sur 6 ans de réel IC Markets (RE-15) ; SFE à PF 1,03–1,35 en backtest à lot fixe (RE-17) ; NightWalker à PF 1,81–2,20 en backtest, avec une grosse perte en janvier 2019 (RE-18).
- **Symboles** : paires gagnantes de Night Hunter (GBPUSD, EURCAD, EURUSD, CHFJPY, EURAUD, USDCHF, USDCAD) ou classiques des night scalpers (AUDCAD, AUDNZD, EURGBP). EURCHF est exclu : −29,04 A$ chez Night Hunter et risque d'arrimage de type SNB 2015. Prudence sur AUDCAD (−7,97 A$).
- **Unité de temps** : M1–M5.
- **Horizon** : quelques heures (moyenne Night Hunter 11,4 h). Ce n'est pas du scalping de quelques secondes.
- **Plages de paramètres** :
  - SL de 16 à 79 pips (médiane 60 chez Night Hunter) ;
  - entrées par ordres limite ;
  - sortie anticipée des perdants (568 sur 704 fermés avant le stop) ;
  - spread maximum absolu de 2,5 à 5 pips, ou relatif de 3,8 fois la moyenne (NightWalker) ;
  - pas d'entrée de 23:55 à 00:10 serveur si le spread dépasse le seuil ;
  - fermeture ou interdiction le vendredi (les 430 trades de week-end de Night Hunter rapportent −1,13 A$ au total et contiennent le meilleur comme le pire trade de l'historique) ;
  - pause du 23 décembre au 7 janvier ;
  - filtres des lundis fériés japonais, du triple swap et des banques centrales.
- **Sensibilité aux coûts** : très élevée. Commission et swap prennent 48,6 % du profit avant frais ; moins d'un pip de coût supplémentaire efface le profit ; 0,1 pip de slippage coûte environ 10 % du profit en pips. Pas scalable : les gros lots glissent au rollover (RE-17).
- **Fréquence attendue** : environ 7 trades par semaine sur 9 paires.
- **Incompatibilités** : The5ers et FundedNext (fenêtre de règlement) ; test FTMO échoué (RE-15). À réserver à un compte personnel raw, et seulement si l'incubation confirme un PF net de 1,2 ou plus.
- **Preuves** : RE-15, RE-16, RE-17, RE-18, RE-27, RE-28, RE-32, RE-34.

### H3 — Momentum ou pullback intraday sur XAUUSD à détention de plusieurs heures (« gagnant lent »)
- **Source d'avantage** : persistance intraday de l'or en régime volatil. Moins de trades et des gains moyens plus gros réduisent le poids relatif des coûts. Les signaux « gagnants » relevés par RE-06 détiennent environ 9 h à un jour, avec un pire trade égal à 1,3–3,4 gains moyens, un PF de 1,58–1,67 et 47–61 % de gagnants.
- **Symboles** : XAUUSD ; éventuellement indices US500/US30 (non couverts par cet axe).
- **Unité de temps** : M15–H1.
- **Horizon** : 4 à 24 h ; sortie avant le week-end.
- **Plages de paramètres** :
  - pullback vers une EMA 20–50 dans le sens d'une tendance H1/H4 ;
  - SL de 1,0 à 1,5 ATR ;
  - TP de 2 à 3 R ou trailing ATR ;
  - seuils en ATR (le pullback scalper à seuils fixes de RE-08 a fait 75 % de son profit 2020–2023 en 2020).
- **Sensibilité aux coûts** : moyenne à faible, à vérifier avec le même stress que H1.
- **Fréquence attendue** : 100 à 400 trades par an (133 trades en 28 semaines ; 731 en 73 semaines).
- **Risque principal** : dépendance au régime. Le trend-pullback de RE-08 perd 509 $ sur 2018–2019, quand l'or bougeait peu. Il faut tester 2012–2019.
- **Preuves** : RE-06, RE-08, RE-11 (sélection d'entrées à PF 2,22 contre 1,04 au hasard pour les mêmes sorties).

### H4 — Couche d'exécution : entrées limite (retest ou « limit-on-touch ») plutôt que stop, journal de slippage
- **Source d'avantage** : microstructure. Les limites reçoivent surtout une amélioration de prix et les stops surtout du slippage négatif (RE-36, RE-37).
- **Application** : variante d'exécution pour H1 et H3, à comparer en A/B sur le même signal. Exemple : après la cassure, limite au niveau cassé ± 0,1 ATR, valide N minutes.
- **Symboles** : XAUUSD, EURUSD.
- **Coûts et risques** : réduit le coût par trade, mais crée une sélection adverse : on n'est rempli que si le prix revient, et l'on rate une partie des meilleurs breakouts.
- **Mesures obligatoires** : taux de remplissage, slippage signé par type d'ordre et par heure, écart live/backtest sur trades appariés.
- **Preuves** : RE-36, RE-37, RE-14, RE-26.

---

## 9. Pièges à éviter dans notre développement (checklist)

1. **Modèle de ticks** : ne jamais conclure sur l'OHLC 1 minute ni sur des ticks générés pour un scalper. Utiliser « Every tick based on real ticks » et vérifier la qualité d'historique : des données démo complètes depuis le 01/04/2026 seulement donnent 5 % de qualité sur 2016–2026 (RE-20).
2. **Spread et coûts** : stress obligatoire avec des coûts supplémentaires par côté. Le PF doit survivre (1,48 → 1,01 à +0,30 $, RE-08).
3. **Slippage des stops** : ajouter au testeur un slippage négatif sur les ordres stop d'entrée, et sur les SL au rollover ou après un week-end. Utiliser un délai simulé de 150 ms ou plus (RE-20).
4. **Ne pas optimiser le taux de réussite** : contrôler perte moyenne / gain moyen, pire trade / gain moyen et seuil d'équilibre. Un taux de réussite supérieur à 90 % est suspect (exclu par RE-02).
5. **Interdire grille, martingale, rattrapage et pyramidage non borné.**
6. **Exposition** : une position par symbole et par direction ; plafond global de risque simultané.
7. **Risque par trade** : fixe, de 0,25 à 1 % ; refuser de trader si le lot minimum dépasse le risque cible, comme sur les petits comptes (RE-03, RE-11).
8. **Composition** : rendre les backtests à lot fixe. Un backtest composé peut montrer « +$1.29 billion on paper » (RE-02).
9. **Bugs de recherche** : vérifier les fills dupliqués (4,3 fois, RE-14) et le remplissage « au niveau » quand le prix l'a dépassé (R +7,34 fictif, RE-14).
10. **Toute l'histoire** : tester 2012–2019 et 2020–2026 séparément. Pas de mois sautés. Walk-forward ancré.
11. **Seuils en ATR**, pas en dollars fixes (RE-08).
12. **Rollover et week-end** : aucune nouvelle position de 23:30 à 01:30 serveur ; fermeture le vendredi soir ; filtres des banques centrales et des fériés.
13. **Paires arrimées ou à risque de régime** : exclure EURCHF et surveiller CHF et JPY (RE-27, RE-18).
14. **Journal live** : slippage signé, spread à l'entrée, latence, écart sur trades appariés avec le backtest du même jour. En médiane, le live garde environ 0,9 fois le PF (RE-03) ; en dessous de 0,7, arrêter et analyser.
15. **Taille d'échantillon** : au moins 200 trades avant de juger (RE-14). Ne pas changer de version pendant l'incubation (41 sur 91 avec trop peu de trades après la sortie, RE-04).
16. **Requêtes serveur** : limiter les modifications d'ordres (FTMO, FundedNext et E8 plafonnent à 2 000 par jour).
17. **Durée minimale de détention** : au moins 30 s, idéalement plus d'une minute, si un usage prop est envisagé (RE-32, RE-34).
18. **Scalabilité** : un résultat à 0,01 lot ne prouve rien à 0,3 lot (Night Hunter : environ 28 A$ par an à 0,01 lot ; perte sur FTMO à 0,33 lot, RE-15).
19. **Ne pas se fier aux avis ni à la démo du premier mois** (RE-01, RE-21, RE-23).

---

## 10. Signaux d'alarme rencontrés dans les sources

- **Taux de réussite extrêmes** : « 93% winning » (Forex Fury), « 99.94% » (Quantum Queen X), « 0 losses so far » (GoldenShot), « win rate close to 100% ».
- **PF absurdes** : 915,46 (Ghost Xau) ; 15,82 (Vex Gold) ; 4,02 sur page contre moins de 1 en réel (Scalping Robot Pro).
- **Drawdown absent ou minimisé** : « Only A 13% Drawdown » (89,97 % réel, GPS) ; « every month made a profit on closed trades » (Dark Gold, pertes latentes non comptées).
- **Historiques courts** : 4 à 54 semaines (RE-05) ; moins de 3 mois (Kingdom Saga) ; 19 semaines (Zoomini).
- **Croissance concentrée** : « 80% of growth achieved within 33 days » (RE-16).
- **Qualité de données de 5 %** (Kingdom Saga, GOLD KING v6).
- **Captures et graphiques invérifiables** : axe des dates avec un 29 février 2026 (RE-09).
- **Signaux supprimés ou « not found »** ; produits relancés sur une nouvelle page à zéro avis (RE-12).
- **Liens d'affiliation et vendeurs concurrents** : quasi tous les auditeurs (section 1.3).
- **« No martingale » contredit par l'historique** (FX Scalper X).
- **Coûts ignorés** : Scalping Robot Pro conseille les comptes raw à commission, mais sa page n'affiche pas l'effet de la commission sur 22 740 trades par an.

---

## 11. Échecs de recherche et questions ouvertes

### Échecs
- **Reddit (r/algotrading, r/Forex)** : inaccessible. Erreur 400 sur la WebSearch, 0 résultat sur Tavily, accès direct refusé par le classifieur de permission. Non contourné.
- **Avis MQL5 Market** : l'URL `/reviews` renvoie 404 ; les avis négatifs d'Akali et de CryonX n'ont été vus qu'en extraits.
- **Comptes Myfxbook** : aucun ouvert directement ; seuls des chiffres relayés par des audits tiers sont disponibles.
- **FTMO** : la FAQ news n'a pas été lue directement (règle connue via RE-34).
- **E8** : les règles datent du 01/10/2026 et n'ont pas été revérifiées.
- **Slippage IC Markets** : aucune mesure indépendante sur XAUUSD.
- **Lectures partielles** : Saxo, SFE Night Scalper et NightWalker (pages très longues de tableaux).

### Questions ouvertes
1. Quel est le slippage signé réel des ordres stop et limite sur XAUUSD chez IC Markets Raw, aux ouvertures de Londres et de New York et autour des news ? Aucune donnée publiée n'a été lue : il faudra la mesurer nous-mêmes en incubation.
2. Quel est le spread XAUUSD réel chez IC Markets Raw au rollover et aux news ? Le chiffre de 10–11 points de RE-19 est-il représentatif ?
3. Quelle profondeur de ticks réels XAUUSD le compte cible fournit-il ? La démo IC Markets n'aurait des données détaillées que depuis le 01/04/2026 (selon le développeur de RE-20).
4. L'avantage « night scalper » survit-il après 2022 ? Night Hunter est à PF 1,14 depuis mai 2022. À retester sur ticks réels 2022–2026, coûts IC Markets inclus.
5. Quelle part de l'écart entre live et backtest vient de l'exécution, et quelle part des changements de version ? RE-11 montre 25 trades live absents de la version actuelle.
6. Comment la valeur du « pip » XAUUSD de Saxo se convertit-elle en dollars par once ? Unité non précisée.
7. Les règles des prop firms (2 000 requêtes, 30 s, 1 min, news ±2/5 min) seront-elles les mêmes au moment du déploiement ? À revérifier sur les pages officielles.
8. Les retours Reddit, non couverts, contredisent-ils ces conclusions ? Biais possible à garder en tête.
