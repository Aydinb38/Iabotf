# Recherche — que sait-on vraiment du trading intrajournalier sur le Nasdaq 100 ?

*État au 15 décembre 2026. Ce document résume une recherche documentaire ; il ne contient aucun résultat du robot.
Les résultats du robot sont dans `docs/nas100/JOURNAL_ESSAIS.md` et `docs/nas100/VALIDATION.md`.*

## 1. En une page

1. **Aucune source ne montre un scalping rentable, frais compris, sur un CFD Nasdaq 100.** Aux horizons de 1 à
   30 minutes, les effets mesurés existent mais sont environ dix fois plus petits que l'écart achat/vente
   (1 à 2 points d'indice, soit 0,4 à 0,8 point de base par aller-retour).
2. **Une seule règle intrajournalière a des preuves répliquées, frais compris, sur le Nasdaq** : le momentum de séance
   dit « zone de bruit » (Zarattini, Aziz, Barbon, 2024). On n'entre que lorsque le prix sort d'une bande calculée sur
   les séances précédentes, on suit la position, on sort avant la clôture. C'est environ un trade tous les deux
   jours, tenu une à deux heures : **ce n'est pas du scalping**.
3. **Cette règle n'est pas une martingale** : elle a perdu en 2013-2014 et 2016-2017, a été plate en 2019 et 2025, et sa
   version S&P 500 a reculé d'environ 8 % entre septembre 2025 et août 2026. Les gains viennent d'un petit nombre de
   journées de forte tendance.
4. **Les autres idées populaires échouent une fois les frais comptés** : cassure de la fourchette d'ouverture sur
   5 minutes (résultat net proche de zéro sur CFD), momentum de la dernière demi-heure (disparu hors échantillon),
   retour à la moyenne sur quelques minutes, règles à base de VWAP, RSI, MACD ou moyennes mobiles.
5. **Les taux d'échec des particuliers sont très élevés** : 74 à 89 % des comptes CFD européens perdent ; au Brésil,
   97 % des personnes ayant fait du day trading plus de 300 jours ont perdu de l'argent.
6. **Conséquence pour le robot** : il est bâti sur la seule famille qui a des preuves, avec un filtre original (le sens
   de l'écart d'ouverture), des coûts mesurés puis aggravés, et un journal d'exécution pour vérifier sur le compte
   réel que les coûts supposés sont les bons. Rien dans cette recherche ne garantit un gain.

## 2. Méthode

- **Sept axes**, chacun confié à un agent de recherche distinct : A1 momentum et cassures, A2 retour à la moyenne et
  microstructure, B praticiens, C échecs en compte réel, D technique MetaTrader 5, E coûts des courtiers,
  F contexte 2026.
- **462 sources recensées (420 adresses distinctes)**, listées dans `research/nas100/sources.csv` avec leur type, leur
  note et **l'état de lecture réel** : 124 lues en entier, 275 partiellement, 52 par leur résumé seulement,
  7 par transcription, 4 par leur titre seulement. Une source « partielle » ou « résumé » n'a pas été lue en entier et
  ne doit pas être citée comme telle.
- **Note de fiabilité** : A = article publié dans une revue à comité de lecture, document officiel d'un régulateur,
  d'une bourse, d'un courtier ou de MetaQuotes (166) ; B = document de travail ou réplication indépendante avec
  méthode publiée (86) ; C = blog, forum, vidéo, avis (197) ; D = source non vérifiable ou intéressée (13).
- **Vérification contradictoire** : 45 affirmations sur les stratégies (axes A1, A2, B) ont été confiées à un agent
  chargé de les réfuter en rouvrant les sources. Résultat : **12 confirmées, 33 partiellement confirmées, 0 réfutée**.
  Les corrections sont reprises au § 5.
- **Limite importante** : la même vérification contradictoire des affirmations sur les courtiers et sur MetaTrader 5
  (axes D et E) a été interrompue par une limite d'usage de l'outil et **n'a pas abouti**. Les § 4.4 et 4.5 reposent
  donc sur la lecture d'un seul agent, non contre-vérifiée. Les points qui comptent pour le robot ont été soit testés
  dans l'émulateur, soit transformés en lecture au démarrage des caractéristiques du courtier.
- Les résultats bruts de chaque agent (résumé, sources, constats, pièges, questions ouvertes) sont conservés dans
  `research/nas100/brut/`.
- Les chiffres marqués « calcul dérivé » sont des conversions faites par les agents à partir de chiffres publiés ; ils
  ne figurent pas tels quels dans les sources.

## 3. Ce qui a des preuves

### 3.1 Le momentum de séance « zone de bruit »

Principe publié : à chaque demi-heure à partir de 10:00 (New York), entrer dans le sens du mouvement si le prix est
sorti d'une bande autour de l'ouverture — bande égale au déplacement moyen, à la même heure, des 14 séances
précédentes — et au-delà du prix moyen pondéré de la séance ; sortie suiveuse sur la bande ou sur ce prix moyen ;
tout est fermé à la clôture.

| Instrument, période | Résultat publié | Auteur, nature |
|---|---|---|
| SPY, 2007 → 2024 | Sharpe 1,33 ; frais 0,0035 USD + 0,001 USD par action | Zarattini, Aziz, Barbon — document de travail |
| QQQ, 2000 → 2026, règle inchangée | Sharpe 0,99 ; +14,5 %/an ; perte maximale −30,3 % | Delgado — réplication indépendante |
| Contrat à terme NQ, 2020 → sept. 2026 | 1 504 trades ; facteur de profit 1,28 ; positif chaque année | RIP Backtest — blog avec méthode |
| CFD US100, cotations achat/vente, 2013 → nov. 2026 | Sharpe 0,67 à l'écart coté | Curupira — blog avec méthode |
| QQQ, 2021 → 2025 | Sharpe 1,00 à 1 point de base par côté | HelioQuant — blog avec méthode |

Ce sont **tous des backtests**, aucun n'est un historique de compte réel. RIP Backtest précise que sa période de
réserve avait déjà servi et que 18 variantes avaient été essayées.

Ordres de grandeur utiles : gain brut d'environ 4,5 points de base par position (environ 8,5 points d'indice), 210 à
230 allers-retours par an dans la version publiée, positions tenues environ deux heures. Le résultat disparaît vers
2,3 à 2,9 points de base de frais par côté (calcul dérivé).

**Réserves documentées :**

- années perdantes 2013-2014 et 2016-2017, années plates 2019 et 2025 ; l'essentiel du gain vient de 2018-2024 ;
- version S&P 500 : Sharpe 0,39 hors échantillon (mai 2024 → mars 2026), −8,1 % de septembre 2025 à août 2026 ;
- sur le Nasdaq, la période récente est contrastée : contrat NQ positif en 2025 et en 2026 jusqu'au 25 septembre
  (RIP Backtest) ; QQQ à +4,7 % en 2025 et +4,1 % du 30 mars au 24 novembre 2026, pendant que QQQ montait de 13,4 %,
  avec un mois de novembre 2026 à −1,7 % (HelioQuant) ;
- pertes maximales de −24 % à −39 % avec le réglage de risque publié (cible de volatilité 2 %, levier plafonné à 4) ;
- côté vendeur instable sur le Nasdaq ; la règle ne fonctionne que pendant la séance de New York (elle échoue en
  séance d'Asie et de Londres, ainsi que sur ES, YM, l'or et le bitcoin dans la batterie RIP Backtest) ;
- l'optimisation n'aide pas : les paramètres publiés sont sur un plateau, une resélection en marche avant a fait
  moins bien dans une étude indépendante (0,57 contre 0,92), et la probabilité de surajustement mesurée est
  d'environ 40 % ;
- puissance statistique : avec environ deux ans de trades, la probabilité de détecter l'avantage n'est que de 38 %.

### 3.2 Ce qui est prévisible sans être exploitable directement

- **La volatilité** est bien plus prévisible que la direction : profil en U au cours de la séance (variation absolue
  sur 5 minutes d'environ 0,095 % à l'ouverture, 0,055 % à midi, 0,105 % en fin de séance). Dimensionner le risque
  selon la volatilité réduit les extrêmes sans améliorer nettement le rendement ajusté du risque.
- **Le calendrier** (décisions de la Réserve fédérale, inflation, emploi) est un filtre de risque, pas une source de
  gain : la dérive d'avant décision de la Réserve fédérale, de 49 points de base sur 1994-2011, tombe à 4,7 points de
  base, non significatifs, sur 2011-2019.
- **La dérive de nuit** (autour de l'ouverture européenne) a été en moyenne proche de zéro depuis 2021 selon la
  Réserve fédérale de New York (juillet 2026). Les sources se contredisent sur ce qu'il en reste après frais.

## 4. Ce qui échoue, et pourquoi

### 4.1 Le scalping et le retour à la moyenne sur quelques minutes

- Sur les contrats à terme sur indices, le retour à la moyenne à 1-15 minutes est réel mais tient surtout au rebond
  entre prix acheteur et prix vendeur ; les auteurs concluent que les marchés « semblent efficients à l'échelle de la
  minute » (Safari, Schmidhuber, données 2010-2023).
- Étude de réfutation sur le micro-contrat MNQ : 11 familles de signaux à 5 minutes sur 14 gagnent 0,07 à 1,5 point
  brut pour 2 points de frais.
- Test préenregistré de modèles de prévision : 0 cellule sur 160 bat la prévision « pas de changement » entre 5 et
  120 minutes.
- Aucune preuve nette de frais pour le pari contre un écart au prix moyen pondéré de la séance ; le système de
  tendance publié sur ce prix moyen gagne moins d'un point de base par trade sans aucun glissement compté.

### 4.2 La cassure de la fourchette d'ouverture (5 minutes)

- Le résultat brut se réplique sur le Nasdaq (+0,11 à +0,15 fois le risque par trade, 23 à 25 % de trades gagnants).
  Il ne se réplique pas sur le Dow Jones ni sur le FTSE.
- Net sur un CFD Nasdaq à 2,5 points par aller-retour : +0,002 fois le risque sur 2 638 trades (Krueger). Avant
  frais, le même auteur mesure +0,124 fois le risque de mieux qu'une direction tirée au hasard (t = 2,1).
- Sur contrats NQ, deux batteries ne le distinguent pas d'une direction aléatoire avec le même stop et le même
  objectif ; le gain tient à une dizaine de journées de tendance ; une étude préenregistrée obtient 0 succès sur
  225 configurations ; la mise à jour de novembre 2026 des auteurs eux-mêmes montre la version publiée perdante sur
  douze mois.

### 4.3 Le momentum de la dernière demi-heure

Significatif dans les régressions 1993-2020 (Gao et al. ; Baltussen et al.), y compris après frais selon les auteurs.
Hors échantillon, il disparaît après 2013 sauf de mars à décembre 2020, et il est négatif avant frais sur NQ et ES en
2020-2026 dans les réplications lues. Il dépend de la position de couverture des teneurs de marché d'options, que
le particulier ne peut pas observer.

### 4.4 Pourquoi les robots perdent en compte réel *(non contre-vérifié)*

Par ordre de solidité des preuves :

1. **Avantage par trade trop petit face au coût total.** À 2 points de frais, un objectif et un stop de 5 points
   exigent 70 % de trades gagnants, 10 points 60 %, 20 points 55 % (calcul dérivé).
2. **Le coût n'est pas constant.** Exemple d'un courtier : 1 point pendant la séance américaine, 2 points le reste du
   temps, 5 points pendant l'heure de report, 16 points le week-end.
3. **Un stop est un ordre au marché** : 57,42 % des ordres stop ont subi un glissement défavorable chez un courtier
   qui publie ses statistiques (2025). En exécution « au marché », MetaTrader 5 ignore l'écart maximal demandé.
4. **Backtests trop optimistes** : un seul écart par bougie d'une minute, exécution au prix demandé dans les modes
   simplifiés, ordres à cours limité supposés exécutés. Un cas documenté : 9 % de trades gagnants en réel contre
   37 à 47 % en backtest.
5. **Le compte de démonstration n'est pas le compte réel**, et chaque courtier a son propre flux pour le même indice
   (le même robot a fait 77 %, puis 32 %, du résultat sur un second courtier).
6. **Surajustement** : dix essais suffisent à espérer un Sharpe de 1,57 en échantillon sans aucun avantage réel.
7. **Taux de réussite élevé masquant une espérance négative** (grilles, martingales) : dans un concours, des trades
   NAS100 gagnants à 82 % mais avec une perte moyenne 10,5 fois supérieure au gain moyen.
8. **Pannes d'exploitation** : redémarrages, ordres en double, erreurs d'horloge.

Taux de base (sources notées A ou B) : 97 % de perdants parmi les personnes ayant fait du day trading plus de
300 jours sur les contrats sur indice au Brésil ; moins de 1 % de day traders durablement gagnants à Taïwan ;
74 à 89 % de comptes CFD perdants dans l'Union européenne ; 16,8 % d'évaluations réussies et 0,71 % de traders
arrivés au capital réel chez une société de trading pour compte propre en 2025.

Aucune source lue ne montre un robot de scalping NAS100 ou US30 pour particulier avec un gain net vérifié de façon
indépendante sur une longue période en compte réel.

### 4.5 Coûts et caractéristiques du CFD *(non contre-vérifié)*

- **Rien ne doit être écrit en dur** : taille du contrat, pas de cotation, valeur du point, lot minimal, niveau
  minimal des stops, mode de remplissage et frais de report varient d'un courtier à l'autre pour le même indice.
  Des erreurs de paramétrage de courtiers ont produit des tailles de position 10 et 100 fois trop grandes.
- La plupart des courtiers MetaTrader 5 cotent 1 lot = 1 USD par point d'indice ; deux font exception à 10 USD.
  Lot minimal de 0,01 à 0,2. Pas de commission sur l'indice le plus souvent.
- **Écarts** : de 0,6 à 2,9 points selon le courtier. Meilleure mesure indépendante trouvée (comptes réels, relevés
  toutes les 5 minutes du 15 novembre au 14 décembre 2026) : médianes de 0,8 à 2,9 points selon le courtier, avec des
  maximums de 9 à 10 points. Médiane de 137 courtiers sur un jour : 1,74 point.
- **Aucune mesure fiable** de l'écart et du glissement à l'ouverture de 09:30 ou pendant les annonces n'a été
  trouvée. Il faut les relever sur le compte visé : c'est le rôle du journal d'exécution du robot.
- Modèle de coût proposé par l'agent (synthèse, pas un chiffre publié) : 1,5 à 2,0 points par aller-retour en base,
  4 points ou plus en scénario pessimiste.
- Séances : la plupart des serveurs sont à l'heure de New York + 7 heures ; les changements d'heure américain et
  européen sont décalés de deux à trois semaines en mars et d'une semaine à l'automne. Dans le testeur, l'heure GMT
  renvoyée est celle du serveur : une détection de décalage par l'heure GMT y échoue en silence.

### 4.6 Contexte de fin 2026

- Nasdaq 100 à 25 951,63 le 14 décembre 2026, après un record de clôture à 31 224,47 le 6 octobre et un recul de
  19,84 % jusqu'au 20 novembre. Indice de volatilité du Nasdaq à 25,3 en moyenne sur 2026 (22,1 en 2025), pic à 45,25.
- En points, l'amplitude d'une séance est quatre à cinq fois celle de 2019 : tout paramètre exprimé en points fixes
  est périmé ; un écart de 1,2 à 1,5 point ne pèse plus qu'environ 0,3 % de l'amplitude médiane d'une séance.
- Les actions américaines se négocient 23 heures sur 24, cinq jours sur sept, depuis le 6 décembre 2026 ; la séance
  régulière et ses enchères sont inchangées.
- Levier des particuliers sur les grands indices inchangé en Europe, au Royaume-Uni et en Australie : 20 pour 1.
- Jours fériés et clôtures anticipées 2026 et 2027 relevés sur les pages officielles : ils correspondent au
  calendrier calculé par le robot (vérifié le 15 décembre 2026).

## 5. Corrections apportées par la vérification contradictoire

| Affirmation initiale | Ce que disent réellement les sources |
|---|---|
| « Le momentum de fin de séance n'a jamais été testé net de frais » | Faux : Gao et al. rapportent un résultat significatif après frais ; Baltussen et al. un Sharpe net positif au coût d'un échelon de cotation. |
| « La cassure d'ouverture ne se distingue pas du hasard » | Vrai dans deux batteries seulement ; Krueger mesure +0,124 fois le risque de mieux que le hasard, avant frais. |
| « La cassure d'ouverture se réplique brute partout » | Faux sur le Dow Jones et le FTSE. |
| « Il faut environ deux ans pour confirmer l'avantage » | Sous-estimé : 38 % de puissance à deux ans ; plus de quatre ans pour la cassure d'ouverture. |
| « La dérive de nuit ne survit aux frais que conditionnée » | Résultat d'un seul article ; un autre soutient que le rendement non conditionné reste élevé après frais. |
| « Stratégie longue en volatilité, propre au Nasdaq » | Trop général : le tableau SPY de l'article montre de bonnes années calmes ; la règle a été conçue et répliquée sur le S&P 500. |
| « Seuils de rentabilité de 2,3 et 2,9 points de base par côté » | Chiffres dérivés, non publiés. |

Chiffres **non vérifiables** dans les documents accessibles : plusieurs valeurs de tableaux de l'article de la Réserve
fédérale de New York sur la dérive de nuit, les coefficients d'un article sur le rendement autour de l'horloge,
certaines plages de paramètres de Harvey et al., et le détail de quelques sources lues seulement par leur résumé.
Ils ne sont pas repris dans ce rapport.

## 6. Ce que le robot en retient

| Constat | Traduction dans le robot |
|---|---|
| Seule la famille « zone de bruit » a des preuves | Elle sert de base ; les règles exactes sont dans `docs/nas100/SPEC.md` § 4. |
| Côté vendeur instable, journées de tendance rares | Filtre original : la journée n'est jouée que dans le sens de l'écart d'ouverture ; option « achats seulement ». |
| Paramètres sur un plateau, optimisation inutile | Peu de paramètres ; grille courte ; la stabilité des voisins est une porte de validation. |
| Coût variable, glissement des stops | Écart réel minute par minute dans les tests, coûts aggravés ×1,5 à ×3, journal d'exécution sur le compte. |
| Points fixes périmés | Tout est proportionnel au prix et à la volatilité mesurée ; aucune distance en points. |
| Caractéristiques du contrat variables | Lues au démarrage ; taille de position par le calcul de perte du courtier ; contrôle de la marge. |
| Changements d'heure décalés | Séances codées à l'heure de New York ; calendrier des jours fériés calculé. |
| Surajustement | Journal de tous les essais, marche avant, période de réserve ouverte une seule fois, Sharpe dégonflé. |
| Pannes d'exploitation | Reconstruction de l'état au redémarrage, protections persistantes, 31 scénarios de panne rejoués. |

**Chronologie, pour la transparence.** La règle de base était connue avant cette recherche et a servi de point de
départ. La recherche approfondie s'est terminée après le gel des règles de trading (`SPEC.md` § 4). Elle n'a modifié
**aucune règle ni aucun paramètre de trading** ; elle a conduit à des ajouts d'ingénierie (journal d'exécution, tests
de glissement, contrôle du calendrier 2026-2027) et elle encadre le verdict. Elle a aussi apporté une information
gênante, consignée dans `docs/nas100/JOURNAL_ESSAIS.md` § 3.8 : des variantes publiées de cette famille ont mal
performé pendant une partie de la période de réserve du projet.

## 7. Limites de cette recherche

- La plupart des réplications datent de 2026 et sont des blogs ou des prépublications avec méthode, non relus par
  des pairs.
- Les conversions de frais de contrats à terme ou de fonds indiciels en points de CFD sont des calculs dérivés.
- Les exemples d'échecs en compte réel ont été trouvés en cherchant des échecs : ils illustrent des mécanismes, ce ne
  sont pas des taux de base.
- Reddit n'a été lu qu'à travers un miroir tiers d'un seul forum.
- Les affirmations des axes D (MetaTrader 5) et E (courtiers) n'ont pas été contre-vérifiées (§ 2).
- L'agent chargé du contexte 2026 a calculé, sans que cela lui soit demandé, des statistiques descriptives
  d'amplitude et d'écart sur les données locales de 2026, qui font partie de la période de réserve. Aucun résultat de
  stratégie n'a été calculé. Le fait est consigné dans le journal des essais.

## 8. Sources principales

Stratégie de base et réplications :

- Zarattini, Aziz, Barbon (2024), *Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)* —
  https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4824172
- Delgado (2026), *'Beat the Market' Revisited: An Independent Replication and Statistical Audit* —
  https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7323419
- RIP Backtest (2026), *Noise Area Breakout Backtest: NQ Futures* — https://ripbacktest.com/posts/noise-area-breakout-nq/
- Curupira (2026), *The Noise-Area Intraday Momentum Rule on 13 Years of Bid/Ask Data* —
  https://curupira.dev/blog/noise-area-intraday-momentum/
- HelioQuant (2026), *Intraday momentum on QQQ* — https://www.helioquantai.com/en/insights/qqq-intraday-noise-area-momentum
- EdgeLab (2026), *Zarattini's intraday momentum on the Nasdaq* — https://edgelabtrading.com/blog/zarattini-intraday-momentum-nasdaq
- Quantitativo (2025), *Intraday Momentum for ES and NQ* — https://www.quantitativo.com/p/intraday-momentum-for-es-and-nq

Idées qui échouent :

- Zarattini, Aziz (2023), *Can Day Trading Really Be Profitable?* (cassure d'ouverture) —
  https://concretumgroup.com/wp-content/uploads/2026/02/Can-Day-Trading-Really-Be-Profitable.pdf
- Krueger (2026), *The ORB Paper, Replicated on Five Indices: Gross Reproduced, Net Zero* —
  https://kruegeralgorithms.com/en/research/opening-range-breakout-paper-replication
- RIP Backtest (2026), *Opening Range Breakout Backtest: The 5-Minute ORB on NQ Futures* —
  https://ripbacktest.com/posts/opening-range-breakout-nq-futures/
- Marx (2026), *Opening range breakout on Nasdaq-100 futures: pre-registered, replicated with real orders, failed* —
  https://www.quantconnect.com/forum/discussion/21814/opening-range-breakout-on-nasdaq-100-futures-pre-registered-replicated-with-real-orders-failed-out-of-sample
- Gao, Han, Li, Zhou (2018), *Market intraday momentum*, Journal of Financial Economics —
  https://www.sciencedirect.com/science/article/abs/pii/S0304405X18301351
- Baltussen, Da, Lammers, Martens (2021), *Hedging demand and market intraday momentum* —
  https://academicweb.nd.edu/~zda/intramom.pdf
- Safari, Schmidhuber (2025), *Trends and Reversion in Financial Markets on Time Scales from Minutes to Decades* —
  https://www.alphaxiv.org/abs/2501.16772
- Mesfin (2026), *Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures* —
  https://arxiv.org/abs/2605.04004

Méthode statistique :

- Bailey, López de Prado (2014), *The Deflated Sharpe Ratio* — https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf
- Bailey, Borwein, López de Prado, Zhu (2017), *The Probability of Backtest Overfitting* —
  https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf
- Harvey, Liu, Zhu (2016), *… and the Cross-Section of Expected Returns* —
  https://people.duke.edu/~charvey/Research/Published_Papers/P118_and_the_cross.PDF

Taux d'échec et exécution :

- Chague, De-Losso, Giovannetti (2019), *Day Trading for a Living?* —
  https://repec.eae.fea.usp.br/documentos/Chague_Losso_Giovannetti_47WP.pdf
- Barber, Lee, Liu, Odean (2014), *The cross-section of speculator skill: Evidence from day trading* —
  https://faculty.haas.berkeley.edu/odean/papers/Day%20Traders/The%20Cross-Section%20of%20Speculator%20Skill.pdf
- ESMA (2018), décision (UE) 2018/796 sur les CFD — https://eur-lex.europa.eu/eli/dec/2018/796/oj/eng
- MetaQuotes (2016), *The checks a trading robot must pass before publication in the Market* —
  https://www.mql5.com/en/articles/2555
- Réserve fédérale de New York (2026), *The Disappearing Overnight Drift* —
  https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift

La liste complète (462 lignes) est dans `research/nas100/sources.csv`.
