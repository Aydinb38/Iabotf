# Axe SI — Science : prévisibilité intrajournalière exploitable (scalping / day trading), toutes classes d'actifs

- Date : 2026-12-12
- Axe : `science_intraday`
- Contexte : EA MetaTrader 5, particulier, compte CFD ECN (type IC Markets Raw). Question : quels symboles et quelles régularités intrajournalières ont une chance réelle de rester rentables après spread, commission et glissement ?
- Méthode : recherche web (WebSearch, Exa, Tavily), puis lecture des pages d'abstract (EconPapers, IDEAS/RePEc, SSRN, NBER, dépôts universitaires) et, quand c'était accessible, du texte intégral (versions auteur / working papers). Seules les sources réellement ouvertes dans cette session sont listées.
- Conventions : pb = point de base = 0,01 %. « Brut » = avant coûts. « Calcul de l'agent » = chiffre dérivé par moi à partir des chiffres publiés (jamais présenté comme un chiffre des auteurs).
- Niveau de lecture : `integral` = texte lu en entier ou dans ses sections principales (précisé) ; `resume_abstract` = abstract/résumé (avec parfois l'introduction, précisé).

---

## 0. Conclusions en une page (verdict honnête)

1. **L'effet intrajournalier le mieux établi est le « momentum intrajournalier de marché »** : le rendement de la journée jusqu'à 30 min avant la clôture (depuis la clôture de la veille) prédit le signe des 30 dernières minutes. Il est documenté sur plus de 60 futures de 1974 à 2020 (Baltussen et al. 2021, JFE) et sur 16 marchés actions développés (Li, Sakkas, Urquhart 2022). Il est **le plus fort sur les indices actions** (Sharpe brut 1,73 pour le portefeuille de futures d'indices, R² hors échantillon 2,88 %). Le moteur principal identifié est **structurel** : la couverture gamma des teneurs de marché d'options et des ETF à levier (le momentum n'existe que lorsque leur gamma net est négatif).
2. **Mais l'edge par trade est minuscule** : 6,86 %/an sur ~252 trades, soit ≈ 2,7 pb par trade en moyenne (calcul de l'agent), avant coûts. Les auteurs ne comptent pas les coûts ; ils indiquent seulement un Sharpe net positif sur le future S&P 500 avec un coût d'un tick. Sur CFD, tout se joue sur le spread réel à 15h30 ET.
3. **La version « première demi-heure → dernière demi-heure » (Gao et al. 2018) s'est dégradée** : Rosa (2022) trouve que la prévisibilité disparaît hors échantillon et que seule une version avec seuils garde de la valeur ; Baltussen trouve un R² hors échantillon négatif (−1,71 %) pour ce prédicteur sur l'échantillon étendu.
4. **Extensions praticiennes (Zarattini, Aziz, Barbon)** : la cassure d'une « zone de bruit » dépendant de l'heure, avec stop suiveur VWAP et ciblage de volatilité, donne sur SPY 19,6 %/an net, Sharpe 1,33, max drawdown 25 % (2007-2024, commission 0,0035 $/action + glissement 0,001 $). **Taux de réussite 43 % par jour, 37 % par trade** : ce n'est pas un système à haut taux de réussite. Point mort ≈ 0,034-0,036 $/action de commission.
5. **L'ORB 5 minutes (Opening Range Breakout)** : l'edge brut est réel (+0,13 R par trade), mais une réplication indépendante sur 5 CFD d'indices (2015-2026) le ramène à **≈ 0 net** (NQ +0,002 R ; 4 marchés sur 5 négatifs). Raison : avec un stop très serré, le coût représente 6 à 12 % du risque. À n'utiliser que comme filtre.
6. **FX (EURUSD…)** : il existe une saisonnalité horaire structurelle (la devise locale se déprécie pendant ses heures de bureau ; l'USD s'apprécie avant les fixings de Tokyo, de la BCE et de Londres puis se déprécie, en « W »). Mais l'amplitude est d'environ 2,5 pb par fenêtre, et **la plupart des profits disparaissent avec les coûts** (Krohn et al. 2024, JF). Seule EUR/USD restait rentable nette sur EBS en 1997-2007 (Sharpe 1,3 et 0,9). Le momentum intrajournalier sur futures de devises n'est **pas significatif en 2000-2020**, et les règles techniques intrajournalières FX ne battent pas les coûts (Neely & Weller 2003).
7. **Or (XAUUSD)** : volatilité très périodique et fortes réactions aux annonces US (emploi, PIB, IPC), absorbées pour l'essentiel en ~90 secondes. La découverte de prix se fait surtout sur les futures de New York. Les études sur les fuites du fixing de Londres portent sur un régime disparu (fixing remplacé le 20/03/2015). **Je n'ai trouvé aucune preuve forte de prévisibilité directionnelle intrajournalière exploitable sur l'or au comptant** : le momentum « matières premières » est faible (R² hors échantillon 0,07 %).
8. **Crypto (BTCUSD)** : momentum ET renversements intrajournaliers documentés jusqu'en 2020 (Shen et al. 2022 ; Wen et al. 2022), mais pas d'effet horaire persistant sur les rendements (Baur et al. 2019). Ce qui est fortement périodique, c'est la volatilité et le volume. Avec les coûts et swaps des CFD crypto, c'est une priorité basse.
9. **Data-snooping et usure** : 7 846 règles techniques intrajournalières testées, aucune rentable après correction (Marshall et al. 2008). Les rendements des anomalies baissent de 58 % après publication (McLean & Pontiff 2016). Le drift pré-FOMC a disparu après 2015 (Kurov et al. 2021).
10. **Scalping au sens strict (quelques ticks, quelques secondes)** : aucun appui académique pour un particulier. À très court terme, le renversement vient du rebond bid-ask et de déséquilibres de liquidité de moins d'une heure (Heston et al. 2010). L'autocorrélation haute fréquence a été réduite par les algorithmes fournisseurs de liquidité (Chaboud et al. 2014). **Recommandation science : du « day trading intrajournalier » avec des positions de 30 min à quelques heures, sur US500/NAS100 en priorité, plutôt que du scalping de ticks.**

Classement des symboles MT5 (vue science, détail en §4) :
1. US500, NAS100 (US30) ;
2. GER40 / UK100 / EU50 sur leur séance cash ;
3. XAUUSD (volatilité et news, pas d'edge directionnel prouvé) ;
4. EURUSD (seulement en saisonnier horaire, très sensible aux coûts) ;
5. BTCUSD (preuves anciennes, coûts CFD).

---

## 1. Tableau récapitulatif des études

| ID | Étude | Marché | Période | Horizon | Taille de l'effet (valeurs exactes lues) | Hors échantillon | Coûts | Après publication |
|---|---|---|---|---|---|---|---|---|
| SI-01 | Gao, Han, Li, Zhou 2018 (JFE) | SPY + 10 ETF (+ futures FTSE 100 et EuroStoxx 50 dans le WP) | 01/02/1993-31/12/2013 | 1re demi-heure (clôture veille → 10h00) → dernière demi-heure | WP 2015 : R² 1,6 % (2,6 % avec la 12e demi-heure ; 3,3 % si la vol. de la 1re demi-heure est élevée) ; stratégie de timing 6,67 %/an, écart-type 6,19 %, Sharpe 1,08 (B&H 0,29) | R² hors échantillon 1,2 % (1,8 % combiné) | WP : « reste significatif après coûts raisonnables » (non chiffré dans la partie lue) | Rosa 2022 : disparaît hors échantillon ; Baltussen : R² hors échantillon −1,71 % pour ce prédicteur |
| SI-02 | Baltussen, Da, Lammers, Martens 2021 (JFE) | 17 indices actions, 16 obligations, 21 matières premières, 8 devises (futures) | 12/1974-05/2020 | ROD → 30 dernières min | Actions : β_ROD = 4,18 (t = 7,29), R² hors échantillon 2,88 % ; η(rROD) actions 6,86 %/an, σ 3,96 %, SR 1,73, succès 55 % ; obligations SR 1,62 ; matières premières SR 1,42 ; devises SR 0,87 | Oui (fenêtre expansive, ≥ 500 obs., test de Clark-West) ; stable 1974-99 et 2000-20, **sauf devises 2000-2020 : β = 0,33 (t = 1,45), R² 0,04 %** | **Non comptés** ; ES : Sharpe net positif avec coût = 1 tick | Données jusqu'à 05/2020 |
| SI-03 | Zarattini, Aziz, Barbon 2024 (SFI WP 24-97) | SPY, 1 minute | 05/2007-04/2024 | Décisions à HH:00/HH:30 à partir de 10h00 ; tout est soldé à 16h00 | Vol-target : 1 985 %, 19,6 %/an, vol 14,3 %, SR 1,33, MDD 25 %, réussite 43 % ; 7 668 trades (1,8/jour) | Pas de vrai hors-échantillon ; VM = 1 gardé « non optimisé » | 0,0035 $/action + 0,001 $/action de glissement ; point mort ≈ 0,034-0,036 $/action | Stratégie publiée en 2024 |
| SI-04 | Zarattini & Aziz 2023 (SSRN 4416622) | QQQ / TQQQ, ORB 5 min | 2016-2023 | Intrajournalier | Alpha annualisé 33 % net de commissions ; TQQQ 1 484 % vs QQQ 169 % | Non | Commissions seulement (pas de spread ni glissement selon SI-43) | Réplication CFD : net ≈ 0 (SI-43) |
| SI-05 | Zarattini, Barbon, Aziz 2024 (SFI WP 24-98) | > 7 000 actions US | 2016-2023 | ORB 5/15/30/60 min | Top 20 « Stocks in Play » : > 1 600 % net, Sharpe 2,81, alpha 36 %/an (S&P 500 : 198 %) | Non indiqué | « même après coûts de transaction » | n/d |
| SI-06 | Elaut, Frömmel, Lampaert 2018 (JFM) | RUB-USD, MICEX | 2005-2014 | 1re → dernière demi-heure | Momentum significatif ; plus fort en crise ; lié à l'aversion des fournisseurs de liquidité au risque de nuit | n/d | n/d | n/d |
| SI-07 | Ranaldo 2009 (JBF) | FX spot, plusieurs paires | « plusieurs années » | Heures de bureau domestiques vs étrangères | La devise domestique se déprécie pendant ses heures de bureau et s'apprécie pendant les heures étrangères | n/d | n/d | Confirmé par SI-08 et SI-09 |
| SI-08 | Breedon & Ranaldo 2013 (JMCB) + WP | 6 paires, EBS | 01/1997-06/2007 | Session | **EUR/USD : Sharpe 1,3 (short le matin européen) et 0,9 (long l'après-midi US), nets du bid/ask EBS** ; les autres paires ne sont pas rentables nettes | Stabilité année par année (exception : 2004) | Oui (prix fermes EBS) | Données arrêtées en 2007 |
| SI-09 | Krohn, Mueller, Whelan 2024 (JF) + WP BoC | 9 devises du G10 contre l'USD | 1999-2019 | Fenêtres autour des fixings (Tokyo 9h55, BCE 14h15, Londres 16h00) | ≈ 2,5 pb d'appréciation de l'USD avant chaque fix, puis dépréciation équivalente ; t de 4,5 à 11,7 ; 1 $ → 27 $ (EUR, fixings européens, brut) | Robuste dans le temps | **« la plupart des profits disparaissent avec les coûts »** | n/d |
| SI-10 | Melvin & Prins 2015 (JFM) | FX / actions | n/d | Fin de mois, fix de Londres 16h | Une hausse des actions sur le mois prédit une dépréciation de la devise avant le fix de fin de mois | n/d | n/d | n/d |
| SI-11 | Andersen, Bollerslev, Diebold, Vega 2003 (AER) | USD contre DEM, GBP, JPY, CHF, EUR | 6 ans | Minutes | Les surprises d'annonces créent des sauts de la moyenne conditionnelle ; les mauvaises nouvelles ont plus d'impact | — | — | — |
| SI-12 | Andersen & Bollerslev 1997 (JEF) | FX et actions | — | Intrajournalier | Périodicité intrajournalière de la volatilité omniprésente ; il faut la modéliser | — | — | — |
| SI-13 | Andersen & Bollerslev 1998 (JF) | DM/$, 5 min, 1 an | — | Intrajournalier | Cycle d'activité + annonces + ARCH expliquent une part substantielle de la variabilité | — | — | — |
| SI-14 | Heston, Korajczyk, Sadka 2010 (JF) | Actions US (coupe transversale) | TAQ | Demi-heures | Continuation à la même demi-heure les jours suivants, pendant au moins 40 jours ; le renversement de court terme vient de déséquilibres de moins d'une heure et du rebond bid-ask | — | Choisir l'heure d'exécution économise l'équivalent du spread effectif | — |
| SI-15 | Ito & Hashimoto 2006 (JJIE) | EBS, USD/JPY et EUR/USD | — | Intrajournalier | Plus il y a de transactions, plus le spread est étroit ; U d'activité à Tokyo et Londres | — | — | — |
| SI-16 | Shen, Urquhart, Wang 2022 (Financial Review) | BTC, 5 bourses | depuis 2013 | 1re demi-heure (pic de volume) → dernière demi-heure avant 17h EST | Stratégies : 7,82 %/an (ONFH), 17,32 % (SLH), 16,69 % (combiné) ; portefeuille moyenne-variance : 13,95 %/an, Sharpe 1,15, CER 8,09 % | Dans et hors échantillon | Non vus | n/d |
| SI-17 | Wen, Bouri, Xu, Zhao 2022 (NAJEF) | BTC (+ ETH, LTC, XRP) | 03/03/2013-31/05/2020 | Intrajournalier | Momentum ET renversement ; dépend des sauts, du FOMC, de la liquidité, du COVID | n/d | n/d | n/d |
| SI-18 | Baur, Cahill, Godfrey, Liu 2019 (FRL) | BTC, 7 bourses | > 15 M d'observations | Heure, jour, mois | Anomalies de rendement **non persistantes** ; volume persistant (creux le soir local et le week-end) | — | — | — |
| SI-19 | Eross, McGroarty, Urquhart, Wolfe 2019 (RIBAF) | BTC, 5 min, 4 ans | — | Heure (GMT) | Le volume monte jusqu'à ~16h puis baisse jusqu'à minuit ; volatilité maximale aux ouvertures des 3 grandes bourses actions ; marché peu liquide tôt le matin | — | — | — |
| SI-20 | Hansen, Kim, Kimbrough 2021 (arXiv) | BTC/ETH (Coinbase, Binance, Uniswap) | — | Jour, heure, minute | Périodicité de la volatilité et du volume, qui se renforce ; liée aux algorithmes et aux heures de funding | — | — | — |
| SI-21 | Caminschi & Heaney 2014 (JFutM) | Or (GC, GLD) | avant 2015 | Minutes | Rendements significatifs dans les 4 min suivant le début du fixing de l'après-midi ; direction du fixing prédite à plus de 90 % dans certains cas | — | — | Régime disparu (fixing remplacé le 20/03/2015, SI-44) |
| SI-22 | Cai, Cheung, Wong 2001 (JFutM) | Or, COMEX GC | — | Intrajournalier | Sur 23 annonces US : emploi, PIB, IPC et revenu personnel ont l'impact le plus fort ; mémoire longue de la volatilité | — | — | — |
| SI-23 | Smales & Yang 2015 (IRFA) | Or (futures) | — | Secondes | L'essentiel de la réaction aux annonces est fait en 90 s ; chômage et PIB dominent | — | — | — |
| SI-24 | Hauptfleisch, Putniņš, Lucey 2016 (JFutM) | Or : Londres comptant vs New York futures | 17 ans | Intrajournalier | New York pèse plus dans la découverte de prix malgré moins d'un dixième du volume de Londres | — | — | — |
| SI-25 | Marshall, Cahan, Cahan 2008 (JEF) | Actions US | — | Intrajournalier | 7 846 règles techniques : aucune rentable après correction du data-snooping | — | — | — |
| SI-26 | Neely & Weller 2003 (JIMF) | FX | — | Intrajournalier | Aucun rendement excédentaire après coûts et horaires réalistes | Oui | Oui | — |
| SI-27 | Grant, Wolf, Yu 2005 (JBF) | Futures S&P 500 | 11/1987-09/2002 | Intrajournalier | Renversements significatifs après de grosses variations à l'ouverture, surtout à la hausse | Résultats par année et par jour | Significativité « fortement réduite » avec un proxy bid-ask | — |
| SI-28 | Holmberg, Lönnbark, Lundström 2013 (FRL) | Futures de pétrole brut | — | Intrajournalier | ORB : rendements significativement > 0, taux de succès supérieur à un jeu équitable | — | n/d | — |
| SI-29 | Rosa 2022 (JFutM) | US, nuit → dernière demi-heure | — | Dernière demi-heure | **La prévisibilité disparaît hors échantillon** ; une stratégie avec seuils bat la version toujours active | Oui (négatif) | — | Exemple de dégradation |
| SI-30 | Li, Sakkas, Urquhart 2022 (JFinMkts) | 16 marchés développés | — | Intrajournalier | Momentum intrajournalier significatif dans et hors échantillon dans la plupart des pays ; plus fort quand la liquidité est faible et la volatilité élevée | Oui | n/d | — |
| SI-31 | Jin, Kearney, Li, Yang 2020 (JFutM) | Futures chinois (cuivre, acier, soja, tourteau) | — | 1re → dernière demi-heure | Significatif sur les 4 contrats ; pour les métaux, plus fort après une 1re séance à fort volume ou forte volatilité | n/d | n/d | — |
| SI-32 | Ye, Lv, Xue, Luo 2023 (FRL) | Or chinois (volatilité) | — | Dernière demi-heure | La volatilité réalisée du reste de la journée prédit celle de la dernière demi-heure ; l'or US est informatif | Oui | — | — |
| SI-33 | Lucca & Moench 2015 (JF) | Actions US | 09/1994-03/2011 (selon SI-35) | 24 h avant le FOMC | Forts rendements excédentaires avant les décisions du FOMC ; plus élevés quand la volatilité implicite est haute et la courbe des taux plate | — | — | Voir SI-34 et SI-35 |
| SI-34 | Lucca & Moench 2018 (blog Fed de New York) | idem | jusqu'en 2018 | idem | L'effet persiste seulement pour les réunions avec conférence de presse | — | — | — |
| SI-35 | Kurov, Wolfe, Gilbert 2021 (FRL) | idem | jusqu'en 12/2019 | idem | **« essentiellement disparu après 2015 »** | — | — | Disparition après publication |
| SI-36 | Kurov, Sancetta, Strasser, Wolfe 2019 (JFQA) | Futures d'indices et de Treasuries | — | 30 min avant l'annonce | 9 annonces sur 20 : les prix bougent ~30 min avant la publication ; ≈ 40 % de l'ajustement total | — | — | — |
| SI-37 | McLean & Pontiff 2016 (JF) | 97 prédicteurs actions | — | — | Rendements −26 % hors échantillon, −58 % après publication | — | — | — |
| SI-38 | Chaboud, Chiquoine, Hjalmarsson, Vega 2014 (JF) | FX interbancaire | Longue série haute fréquence | Haute fréquence | Le trading algorithmique réduit les arbitrages triangulaires et l'autocorrélation des rendements haute fréquence | — | — | — |
| SI-39 | Osler 2003 (JF) | Ordres stop et take-profit FX | — | Intrajournalier | Take-profit regroupés sur les chiffres ronds → retournements ; stops juste au-delà → accélérations | — | — | — |
| SI-40 | Heimer & Simsek 2019 (JFE) | FX des particuliers aux États-Unis | Réforme de 2010 | — | Plafond de levier : volume −23 %, pertes des traders très levés −40 %, capital des courtiers −25 % ; bid-ask inchangé | — | — | — |
| SI-41 | Dim, Eraker, Vilkov 2023/2025 (SSRN 4692190) | Options 0DTE sur le S&P 500 | — | Intrajournalier | Gamma net des teneurs de marché positif en moyenne et lié négativement à la volatilité future ; gamma positif → renversements, gamma négatif → momentum | — | — | — |
| SI-42 | Zarattini & Aziz 2023 (VWAP) | QQQ / TQQQ | 02/01/2018-28/09/2023 | Intrajournalier | QQQ : 671 % net de commissions, MDD 9,4 %, Sharpe 2,1 ; TQQQ : 8 242 % | Non | Commissions seulement | — |
| SI-43 | Krueger 2026 (blog MQL5, réplication) | CFD NQ, SPX, Dow, DAX, FTSE | 01/2015-06/2026 | ORB 5 min | Brut NQ +0,131 R (t 2,9) ; **net NQ +0,002 R** ; SPX −0,081, Dow −0,081, DAX −0,038, FTSE −0,079 | 2021-2026 : au mieux +0,06 R (NQ) | Spread + glissement aller-retour : NQ 2,5 ; SPX 0,8 ; Dow 4,0 ; DAX 2,5 ; FTSE 1,5 points | Effet du papier non reproduit après coûts |
| SI-44 | ICE 2015 (communiqué officiel) | Or | 20/03/2015 | — | Le LBMA Gold Price remplace le fixing de 1919 : enchères électroniques à 10h30 et 15h00 (heure UK), prix recalculé toutes les 45 s | — | — | Contexte pour SI-21 |

---

## 2. Fiches détaillées

### SI-01 — Gao, Han, Li & Zhou (2018), « Market intraday momentum », Journal of Financial Economics 129(2), 394-414
- URL de l'abstract : https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414 ; WP déc. 2015 (copie non officielle) : https://c.mql5.com/forextsd/forum/173/intraday_momentum_-_the_first_half-hour_return_predicts_the_last_half-hour_return.pdf
- Lecture : abstract publié ; WP 2015 lu de l'introduction à la section 2.1. Note A.
- Données : SPY (TAQ), 01/02/1993 au 31/12/2013. 13 demi-heures par jour ; la 1re demi-heure va de la clôture de la veille à 10h00 ET.
- Résultats (WP 2015) : pente (×100) = 6,94 ; R² = 1,6 % ; avec la 12e demi-heure, R² = 2,6 % ; quand la volatilité de la 1re demi-heure est élevée, R² = 3,3 % (deux prédicteurs). Hors échantillon : R² 1,2 % (1,8 % combiné). Gain d'équivalent certain : 6,35 % et 6,44 %/an (aversion au risque 5). Stratégie de timing sur le signe de la 1re demi-heure : 6,67 %/an, écart-type 6,19 %, Sharpe 1,08, contre 0,29 pour l'achat-conservation quotidien (6,04 %/an, écart-type 20,57 %).
- Conditions : effet plus fort les jours volatils, à fort volume, en récession, les jours d'annonces macro (abstract publié). Effet aussi présent sur 10 autres ETF et sur les futures FTSE 100 et EuroStoxx 50 (WP).
- **Point clé pour le choix du symbole** : le WP indique que l'effet **n'apparaît pas sur les principales paires de devises ni sur les futures de matières premières**, faute d'ouverture et de clôture claires.
- Coûts : le WP dit que l'effet « reste significatif après coûts de transaction raisonnables » (montant non vu dans la partie lue).
- Après publication : voir SI-29 (disparaît hors échantillon) et SI-02 (R² hors échantillon −1,71 % pour ce prédicteur sur 17 indices).
- Symboles MT5 : US500 en premier ; NAS100, US30, UK100, EU50 par extension.

### SI-02 — Baltussen, Da, Lammers & Martens (2021), « Hedging demand and market intraday momentum », JFE 142(1), 377-403
- URL (version auteur) : https://www3.nd.edu/~zda/intramom.pdf ; abstract : https://econpapers.repec.org/RePEc:eee:jfinec:v:142:y:2021:i:1:p:377-403
- Lecture : intégrale de l'introduction jusqu'à la section 4.1 (tableaux 1 à 6). Note A.
- Données : plus de 60 futures, de 12/1974 à 05/2020 : 17 indices actions, 16 obligations, 21 matières premières (dont 5 métaux), 8 devises. Les heures d'ouverture et de clôture suivent la séance du sous-jacent (S&P E-mini 9h30-16h00) ou les pics de volume (or COMEX : 8h20-13h30).
- Définitions : ROD = de la clôture de la veille à 30 min avant la clôture ; LH = 30 dernières minutes.
- Résultats poolés : actions β_ROD = 4,18 (t = 7,29), R² hors échantillon 2,88 % (contre −1,71 % pour la version « 1re demi-heure ») ; obligations β_ROD = 1,90 (t = 5,97) ; matières premières 1,21 (t = 3,63), R² hors échantillon 0,07 % ; devises 0,72 (t = 4,57).
- Sous-périodes 2000-2020 : actions β_ROD = 3,98 (t = 6,65) ; matières premières 1,04 (t = 2,86) ; **devises 0,33 (t = 1,45, non significatif), R² 0,04 %**.
- Stratégie η(rROD), long ou short sur les 30 dernières minutes selon le signe de ROD (tableau 6, brut) :
  - actions : 6,86 %/an, σ 3,96 %, SR 1,73, succès 55 % ;
  - obligations : 2,16 %, 1,33 %, SR 1,62 ;
  - matières premières : 4,34 %, 3,05 %, SR 1,42, succès 56 % ;
  - devises : 0,85 %, 0,98 %, SR 0,87, succès 53 %.
- Mécanisme : sur le S&P 500, le momentum n'est présent que les jours où l'exposition gamma nette des teneurs de marché est négative. Aucun momentum significatif les jours où elle est positive. Les ETF à levier renforcent l'effet. L'effet s'inverse sur les 3 jours suivants (pression de prix transitoire). La prévisibilité ne s'étend pas au future S&P après 16h00.
- Coûts : **non pris en compte** ; « Sharpe net positif sur le future S&P 500 en supposant un coût égal à un tick ».
- Calcul de l'agent (edge brut moyen par trade) : actions 6,86/252 ≈ **2,7 pb** ; matières premières ≈ 1,7 pb ; devises ≈ 0,34 pb (inexploitable).
- Symboles MT5 : US500, NAS100, US30, GER40, UK100, EU50, JP225 (indices). XAUUSD seulement en test. EURUSD déconseillé pour cet effet.

### SI-03 — Zarattini, Aziz & Barbon (2024, version du 03/02/2025), « Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY) », Swiss Finance Institute RP 24-97
- URL : https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content (abstract : https://ideas.repec.org/p/chf/rpseri/rp2497.html)
- Lecture : intégrale. Note B (working paper ; deux auteurs sur trois sont des praticiens liés à la formation au trading, d'où un conflit d'intérêts possible).
- Données : SPY et VIX en barres 1 minute (IQFeed), 05/2007 à 04/2024, sous Matlab.
- Règles :
  - Zone de bruit : moyenne sur 14 jours de |Close(HH:MM)/Open(9:30) − 1| pour chaque heure de la journée.
  - Bornes : max(Open, Close de la veille) × (1 + VM·σ) en haut, min(Open, Close de la veille) × (1 − VM·σ) en bas.
  - Entrée long au-dessus de la zone et short en dessous, seulement à HH:00 et HH:30.
  - Stop : max(borne supérieure, VWAP) pour un long ; min(borne inférieure, VWAP) pour un short.
  - Clôture forcée à 16h00.
  - Taille : ciblage d'une volatilité quotidienne de 2 % (écart-type des rendements sur 14 jours), levier plafonné à 4.
- Résultats (commission 0,0035 $/action ; glissement 0,001 $/action mesuré sur plus de 1 000 ordres réels pour plus de 50 M$ de notionnel, médiane 0,0005 $) :
  - base (stop à la borne opposée) : 178 %, 6,2 %/an, vol 10,9 %, SR 0,61, MDD 21 % ;
  - stop borne courante + VWAP : 380 %, 9,7 %/an, vol 7,7 %, SR 1,24, réussite 43 %, MDD 12 % ;
  - même chose avec ciblage de volatilité : **1 985 %, 19,6 %/an, vol 14,3 %, SR 1,33, MDD 25 %, alpha 19,6 %, bêta −0,07** ;
  - SPY en achat-conservation : 227 %, 7,2 %/an, SR 0,45, MDD 56 %.
- Trades : 7 668 en 17 ans (1,8/jour), réussite par trade 37 %, gain moyen 0,09 $/action. Pire trade −2,9 %, meilleur +9,1 % (version vol-target).
- Analyses complémentaires :
  - Le Sharpe monte avec le VIX à l'ouverture (≈ 1,5 si VIX > 6 ; ≈ 3,5 si VIX > 40).
  - Moyenne non conditionnelle : 12 pb/jour (t = 5,34, 2 620 obs.). Jours NR4 : 22 pb (t = 5,14). Jours « trend » : −2 pb.
  - Mercredi : 18 pb (t = 3,42).
  - Régression des rendements sur le RSI(5) de la veille : β = −3,25 (p = 0,001), donc moins de momentum quand le marché vient de monter.
  - Multiplicateur VM : Sharpe maximal ≈ 1,5 vers VM 1,3-1,5 ; rendement total décroissant au-delà de 1,6.
  - **Point mort ≈ 0,034-0,036 $/action de commission** (graphique 10).
- Limites : pas de hors-échantillon formel ; ciblage de volatilité avec levier jusqu'à 4 ; données de SPY seulement.
- Symboles MT5 : US500 (direct), NAS100 (à tester), GER40 (séance 9h00-17h30 CET, à tester).

### SI-04 — Zarattini & Aziz (2023), « Can Day Trading Really Be Profitable? », SSRN 4416622
- URL : https://papers.ssrn.com/abstract=4416622 (abstract lu via Tavily) ; page des auteurs : https://concretumgroup.com/can-day-trading-really-be-profitable/
- Lecture : abstract. Catégorie praticien. Note B.
- Contenu : ORB 5 minutes sur QQQ, 2016-2023 (deux marchés baissiers). Alpha annualisé 33 % net de commissions. Avec TQQQ, 1 484 % contre 169 % pour QQQ.
- Signaux d'alarme : performance obtenue grâce au levier (×3/×4) ; période inférieure à 8 ans ; pas de spread ni de glissement selon SI-43 ; pas de hors-échantillon.

### SI-05 — Zarattini, Barbon & Aziz (2024), « A Profitable Day Trading Strategy For The U.S. Equity Market », SFI RP 24-98 (SSRN 4729284)
- URL : https://ideas.repec.org/p/chf/rpseri/rp2498.html
- Lecture : abstract. Note B.
- Contenu : plus de 7 000 actions US, 2016-2023. Les meilleurs profits viennent d'un ORB à 5 minutes, limité aux « Stocks in Play » (activité anormale, souvent liée à une news). Le portefeuille des 20 premiers « Stocks in Play » fait plus de 1 600 % net, Sharpe 2,81, alpha 36 %/an ; le S&P 500 fait 198 %. Les horizons 15, 30 et 60 min sont aussi comparés.
- Transposition MT5 : faible (le CFD sur indice n'est pas une action « en jeu »). L'idée transférable est le filtre de **volume relatif** (activité anormale) pour sélectionner les jours de tendance.

### SI-06 — Elaut, Frömmel & Lampaert (2018), « Intraday momentum in FX markets: Disentangling informed trading from liquidity provision », Journal of Financial Markets 37, 35-51
- URL : https://econpapers.repec.org/RePEc:eee:finmar:v:37:y:2018:i:c:p:35-51 — abstract — A.
- RUB-USD sur le MICEX, données de transactions 2005-2014. La 1re demi-heure prédit la dernière. L'effet vient de l'aversion des fournisseurs de liquidité aux positions de nuit. Il dépend d'**heures de marché explicites** et il est plus fort en crise.
- Implication : sur le FX OTC 24h/24 (EURUSD), il n'y a pas de clôture naturelle ; l'effet est attendu faible (cohérent avec SI-01 et SI-02).

### SI-07 — Ranaldo (2009), « Segmentation and time-of-day patterns in foreign exchange markets », Journal of Banking & Finance 33(12), 2199-2206
- URL : https://econpapers.repec.org/RePEc:eee:jbfina:v:33:y:2009:i:12:p:2199-2206 — abstract — A.
- Les devises domestiques s'apprécient pendant les heures de bureau étrangères et se déprécient pendant les heures domestiques, sur de nombreuses années et plusieurs paires, au-delà des effets calendaires. Explication : les agents domestiques sont acheteurs nets de devises étrangères et traitent surtout pendant leurs propres heures (liquidité et inventaire).

### SI-08 — Breedon & Ranaldo (2013), « Intraday patterns in FX returns and order flow », Journal of Money, Credit and Banking 45(5), 953-965 ; WP SNB 2011-04 / QMUL 2012
- URL : https://econpapers.repec.org/RePEc:wly:jmoncb:v:45:y:2013:i:5:p:953-965 ; texte du WP : https://econpapers.repec.org/RePEc:snb:snbwpa:2011-04 ; résumé SNB : https://www.snb.ch/en/mmr/papers/id/working_paper_2011_04
- Lecture : intégrale du WP (sections 1 à 5) et abstract publié. Note A.
- Données : EBS (bid/ask fermes), 01/1997 à 06/2007, six paires (EUR/USD, USD/JPY, GBP/USD, EUR/JPY, USD/CHF, AUD/USD). Ordres de banque complémentaires (BNP Paribas, 2005-2007).
- Résultat : les devises se déprécient pendant leurs heures locales ; le motif se retrouve dans le flux d'ordres.
- Stratégie simple : short la devise de base pendant ses heures, long pendant les heures de la contrepartie, avec les prix bid/ask. **La plupart des paires ne sont pas rentables nettes. Exception : EUR/USD, Sharpe 1,3 (short le matin européen) et 0,9 (long l'après-midi US)**, sans aucune optimisation (jours fériés non retirés).
- L'écart de rendement entre sessions est stable année après année, sauf en 2004.
- Limites : données anciennes (jusqu'en 2007) ; coûts interbancaires EBS, inférieurs à ceux d'un particulier.

### SI-09 — Krohn, Mueller & Whelan (2024), « Foreign Exchange Fixings and Returns around the Clock », Journal of Finance 79(1), 541-578 ; WP Banque du Canada 2021-48
- URL : https://econpapers.repec.org/RePEc:bla:jfinan:v:79:y:2024:i:1:p:541-578 ; WP : https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf
- Lecture : abstract publié, abstract et introduction du WP. Note A.
- Données : 9 devises contre l'USD (AUD, CAD, EUR, GBP, JPY, NZD, NOK, SEK, CHF), 1999-2019.
- Motif : l'USD s'apprécie avant les fixings (Tokyo 9h55, BCE 14h15 heure de Francfort, Londres 16h00) puis se déprécie, d'où un « W » sur 24 h.
- Sur un portefeuille équipondéré de devises contre USD :
  - −5,0 %/an avant le fix de Tokyo, +5,3 % ensuite ;
  - −4,2 %/an de l'ouverture européenne au fix BCE ;
  - +4,6 %/an du fix de Londres à la clôture de New York ;
  - statistiques t de 4,5 à 11,7.
- Amplitude : ≈ 2,5 pb avant chaque fix, puis inversion d'ampleur égale. Un choc d'un écart-type sur le déséquilibre d'ordres avant le fix entraîne un renversement de 2,5 à 3,5 pb après.
- Stratégies brutes autour des fixings européens (USD long avant le fix BCE, devise long après le fix de Londres) : 1 $ en 1999 → 27 $ (EUR), 14 $ (GBP), 6 $ (portefeuille). Autour de Tokyo : 12 $ (JPY), 9 $ (EUR et portefeuille), 5 $ (GBP). Le JPY autour des fixings européens perd environ 6 %.
- **Coûts : « la plupart des profits disparaissent quand on intègre les coûts de transaction ».**
- Les renversements sont plus forts quand le VIX est élevé.
- Symboles MT5 : EURUSD (spreads les plus fins), GBPUSD ; sur USDJPY, pas de fenêtre européenne.

### SI-10 — Melvin & Prins (2015), « Equity hedging and exchange rates at the London 4p.m. fix », Journal of Financial Markets 22, 50-72
- URL : https://econpapers.repec.org/RePEc:eee:finmar:v:22:y:2015:i:c:p:50-72 — abstract — A.
- La couverture de change des gérants actions internationaux se concentre au fix de 16h de Londres. Une hausse des actions sur le mois prédit une dépréciation de la devise avant le fix de fin de mois.
- Piste testable : un signal mensuel (une fois par mois) sur EURUSD ou GBPUSD, de très faible fréquence.

### SI-11 — Andersen, Bollerslev, Diebold & Vega (2003), « Micro Effects of Macro Announcements: Real-Time Price Discovery in Foreign Exchange », American Economic Review 93(1), 38-62
- URL : https://www.nber.org/papers/w8959 — abstract — A.
- Six ans de cotations en temps réel. Les surprises d'annonces provoquent des sauts de la moyenne conditionnelle, avec des effets de calendrier et de signe : les mauvaises nouvelles pèsent plus que les bonnes.
- Implication pour l'EA : filtrer les annonces (spreads larges et sauts) ou s'appuyer explicitement sur la surprise (impossible sans flux de consensus fiable dans MT5).

### SI-12 — Andersen & Bollerslev (1997), « Intraday periodicity and volatility persistence in financial markets », Journal of Empirical Finance 4(2-3), 115-158
- URL : https://www.kellogg.northwestern.edu/academics-research/research/detail/1997/intraday-periodicity-and-volatility-persistence-in-financial-markets/ — abstract — A.
- La périodicité intrajournalière de la volatilité (FX et actions) est omniprésente et déforme les dynamiques haute fréquence ; il faut la modéliser explicitement.
- Pour l'EA : tous les seuils (ATR, bandes) doivent être **normalisés par heure de la journée**. La zone de bruit de SI-03 en est une application.

### SI-13 — Andersen & Bollerslev (1998), « Deutsche Mark-Dollar Volatility: Intraday Activity Patterns, Macroeconomic Announcements, and Longer Run Dependencies », Journal of Finance 53(1), 219-265
- URL : https://www.nber.org/papers/w5783 — abstract — A.
- Un an de rendements 5 minutes DM/$. Le cycle d'activité intrajournalier, les annonces macro et la persistance ARCH expliquent ensemble une part substantielle de la variabilité, en intrajournalier comme en quotidien.

### SI-14 — Heston, Korajczyk & Sadka (2010), « Intraday Patterns in the Cross-section of Stock Returns », Journal of Finance 65(4), 1369-1407
- URL : https://econpapers.repec.org/RePEc:bla:jfinan:v:65:y:2010:i:4:p:1369-1407 — abstract — A.
- Continuation des rendements à la même demi-heure les jours suivants, pendant au moins 40 jours. Le volume, les déséquilibres, la volatilité et les spreads ont le même profil mais n'expliquent pas l'effet.
- Le renversement de court terme vient de déséquilibres de liquidité de moins d'une heure et du rebond bid-ask. Choisir l'heure de ses trades réduit les coûts d'environ un spread effectif.
- Attention : Baltussen (SI-02) trouve que cette saisonnalité ne se transpose pas au niveau de l'indice (coefficient négatif sur les indices actions).

### SI-15 — Ito & Hashimoto (2006), « Intraday seasonality in activities of the foreign exchange markets: Evidence from the electronic broking system », J. Japanese & International Economies 20(4), 637-664
- URL : https://www.nber.org/papers/w12413 — abstract — A.
- EBS, USD/JPY et EUR/USD. Activité et volatilité en U pour Tokyo et Londres, mais pas pour New York.
- Corrélation négative entre nombre de transactions et largeur du spread ; corrélation négative entre volatilité et spread.
- Pour l'EA : ne trader le FX que dans les fenêtres d'activité forte (Londres et chevauchement Londres-New York) ; éviter les fins de séance de New York et le rollover.

### SI-16 — Shen, Urquhart & Wang (2022), « Bitcoin intraday time-series momentum », Financial Review 57(2), 319-344
- URL : https://centaur.reading.ac.uk/100181 ; https://research.birmingham.ac.uk/en/publications/bitcoin-intraday-time-series-momentum/
- Lecture : abstract et extraits du manuscrit accepté (via Tavily). Note A.
- Données : Bitfinex, Bitstamp (actif à partir de 2013), CEX.IO, Coinbase, Kraken.
- Définitions : ouverture = pic de volume ; clôture = 17h00 EST, dernière période de trading significatif.
- Résultats : la 1re demi-heure prédit la dernière, dans et hors échantillon ; prévisibilité maximale quand la 1re séance a le plus fort volume ou la plus forte volatilité.
- Stratégies de timing (brutes) :
  - 7,82 %/an avec la 1re demi-heure ;
  - 17,32 % avec l'avant-dernière demi-heure ;
  - 16,69 % en combinant (règle de l'extrait : long si rONFH > 0 et rSLH < 0 ; short si rONFH ≤ 0 et rSLH ≥ 0 ; sinon hors marché).
- Portefeuille moyenne-variance combiné : 13,95 %/an, Sharpe 1,15, CER 8,09 %.
- Gains plus forts en marché baissier. L'effet vient de la fourniture de liquidité, pas d'informés tardifs.

### SI-17 — Wen, Bouri, Xu & Zhao (2022), « Intraday return predictability in the cryptocurrency markets: Momentum, reversal, or both », North American Journal of Economics and Finance 62, 101733
- URL : https://ideas.repec.org/a/eee/ecofin/v62y2022ics1062940822000833.html — abstract — A.
- BTC du 03/03/2013 au 31/05/2020 : on observe à la fois du momentum et des renversements intrajournaliers.
- Les motifs changent avec les sauts de prix, les annonces du FOMC, le niveau de liquidité et le COVID ; ils sont aussi présents sur ETH, LTC et XRP.
- Le timing bat l'achat permanent et l'achat-conservation.
- Interprétation des auteurs : investisseurs tardifs pour le momentum, sur-réaction et excès de confiance pour les renversements.

### SI-18 — Baur, Cahill, Godfrey & Liu (2019), « Bitcoin time-of-day, day-of-week and month-of-year effects in returns and trading volume », Finance Research Letters 31, 78-92
- URL : https://econpapers.repec.org/RePEc:eee:finlet:v:31:y:2019:i:c:p:78-92 — abstract — A.
- Plus de 15 millions d'observations sur 7 bourses. Des anomalies horaires de rendement apparaissent mais **ne persistent pas**. En revanche, l'activité est durablement plus faible le soir (heure locale) et le week-end.

### SI-19 — Eross, McGroarty, Urquhart & Wolfe (2019), « The intraday dynamics of bitcoin », Research in International Business and Finance 49, 71-81
- URL : https://econpapers.repec.org/RePEc:eee:riibaf:v:49:y:2019:i:c:p:71-81 — abstract — A.
- 4 ans de ticks agrégés en 5 minutes (GMT). Le volume augmente au fil de la journée puis baisse de ~16h à minuit.
- Volatilité réalisée assez stable, mais maximale aux ouvertures des trois grandes bourses actions ; liquidité maximale à ces moments ; marché peu liquide tôt le matin.

### SI-20 — Hansen, Kim & Kimbrough (2021), « Periodicity in Cryptocurrency Volatility and Liquidity », arXiv:2109.12142
- URL : https://arxiv.org/abs/2109.12142 — abstract et introduction — B (prépublication).
- BTC et ETH sur Coinbase Pro, Binance et Uniswap V2. Périodicité de la volatilité et du volume selon le jour, l'heure et même la minute. Elle se renforce avec les années, probablement à cause des algorithmes et des heures de funding des perpétuels. Les prix se forment sur les plateformes centralisées.
- Rappel tiré de l'introduction : environ 75 % de la volatilité quotidienne du S&P 500 se produit pendant les 6,5 heures de séance US (citation de Hansen et al. 2012).

### SI-21 — Caminschi & Heaney (2014), « Fixing a Leaky Fixing: Short-Term Market Reactions to the London PM Gold Price Fixing », Journal of Futures Markets 34(11), 1003-1039
- URL : https://ideas.repec.org/a/wly/jfutmk/v34y2014i11p1003-1039.html — abstract — A.
- Sur GC et GLD, volume et volatilité montent dès le début du fixing, bien avant la publication. Les traders informés obtiennent des rendements significatifs dans les 4 minutes qui suivent le début du fixing. Les trades des premières minutes prédisent la direction du fixing, parfois à plus de 90 %. Aucun effet après la publication.
- **Régime disparu** : le fixing téléphonique a été remplacé le 20/03/2015 par une enchère électronique (SI-44). Effet historique, à ne pas exploiter tel quel.

### SI-22 — Cai, Cheung & Wong (2001), « What moves the gold market? », Journal of Futures Markets 21(3), 257-278
- URL : https://econpapers.repec.org/RePEc:wly:jfutmk:v:21:y:2001:i:3:p:257-278 — abstract — A.
- Volatilité intrajournalière de GC (COMEX) : les motifs intrajournaliers dominent sa dynamique. Sur 23 annonces US, emploi, PIB, IPC et revenu personnel ont l'impact le plus fort. Volatilité à mémoire longue.

### SI-23 — Smales & Yang (2015), « The importance of belief dispersion in the response of gold futures to macroeconomic announcements », International Review of Financial Analysis 41, 292-302
- URL : https://econpapers.repec.org/RePEc:eee:finana:v:41:y:2015:i:c:p:292-302 — abstract — A.
- Volume, rendements et volatilité réagissent vite : **l'essentiel de la réaction est terminé en 90 secondes**. Les surprises sur le chômage et le PIB comptent le plus. L'or réagit davantage aux « bonnes » nouvelles économiques (négatives pour l'or). La réaction est plus forte quand les anticipations sont dispersées.
- Pour l'EA : il n'y a rien à rattraper après une news pour un particulier ; un blackout est préférable.

### SI-24 — Hauptfleisch, Putniņš & Lucey (2016), « Who Sets the Price of Gold? London or New York », Journal of Futures Markets 36(6), 564-586
- URL : https://econpapers.repec.org/RePEc:wly:jfutmk:v:36:y:2016:i:6:p:564-586 — abstract — A.
- Sur 17 ans de données intrajournalières, les futures de New York contribuent davantage à la découverte de prix, alors que leur volume représente moins d'un dixième de celui de Londres. La part varie selon l'heure, l'heure d'été et les annonces macro.
- Pour XAUUSD : les heures COMEX (matin de New York) sont la fenêtre informationnelle principale.

### SI-25 — Marshall, Cahan & Cahan (2008), « Does intraday technical analysis in the U.S. equity market have value? », Journal of Empirical Finance 15(2), 199-210
- URL : https://econpapers.repec.org/RePEc:eee:empfin:v:15:y:2008:i:2:p:199-210 — abstract — A.
- Avec deux méthodes de bootstrap, **aucune des 7 846 règles techniques populaires** testées en intrajournalier n'est rentable après prise en compte du biais de data-snooping. Pas d'inefficience à cet horizon.
- Remarque : la consigne citait cette étude comme portant sur le FX intrajournalier ; elle porte en fait sur les actions US. L'équivalent FX est SI-26.

### SI-26 — Neely & Weller (2003), « Intraday technical trading in the foreign exchange market », Journal of International Money and Finance 22(2), 223-237
- URL : https://gpbib.cs.ucl.ac.uk/gp-html/neely_2003_JIMF.html ; WP : https://econpapers.repec.org/RePEc:fip:fedlwp:1999-016 — abstract — A.
- Des règles intrajournalières sélectionnées par programmation génétique ou par prévision linéaire optimisée, testées hors échantillon, ne donnent **aucun rendement excédentaire après coûts et horaires réalistes**. Elles détectent pourtant des motifs « remarquablement stables ».

### SI-27 — Grant, Wolf & Yu (2005), « Intraday price reversals in the US stock index futures market: A 15-year study », Journal of Banking & Finance 29(5), 1311-1327
- URL : https://researchwith.montclair.edu/en/publications/intraday-price-reversals-in-the-us-stock-index-futures-market-a-1/ — abstract — A.
- Futures S&P 500 de 11/1987 à 09/2002 : renversements intrajournaliers très significatifs après de grosses variations à l'ouverture, plus marqués après les ouvertures en forte hausse.
- **La significativité est fortement réduite quand on applique un proxy de coût bid-ask.**

### SI-28 — Holmberg, Lönnbark & Lundström (2013), « Assessing the profitability of intraday opening range breakout strategies », Finance Research Letters 10(1), 27-33
- URL : https://ideas.repec.org/a/eee/finlet/v10y2013i1p27-33.html — abstract — A.
- ORB fondé sur l'hypothèse de rendements normaux (mots-clés : futures de pétrole brut). Rendements significativement supérieurs à zéro et taux de succès supérieur à un jeu équitable. Coûts non mentionnés dans l'abstract.

### SI-29 — Rosa (2022), « Understanding intraday momentum strategies », Journal of Futures Markets 42(12), 2218-2234
- URL : https://econpapers.repec.org/RePEc:wly:jfutmk:v:42:y:2022:i:12:p:2218-2234 — abstract — A.
- **La prévisibilité de la dernière demi-heure par le rendement de nuit disparaît sur la période hors échantillon.** Un modèle de Markov à changement de régime identifie deux régimes : la prévisibilité dépend de la force du signal. Une stratégie avec **seuils** rapporte plus qu'une stratégie toujours active.
- Pour l'EA : n'activer le signal que quand il est fort (|rROD| > k·σ).

### SI-30 — Li, Sakkas & Urquhart (2022), « Intraday time series momentum: Global evidence and links to market characteristics », Journal of Financial Markets 57, 100619
- URL : https://ideas.repec.org/a/eee/finmar/v57y2022ics138641812100001x.html — abstract — A.
- Le momentum intrajournalier est économiquement important et significatif, dans et hors échantillon, dans la plupart des 16 marchés développés étudiés. Il est plus fort quand la liquidité est faible, la volatilité élevée et l'information discrète.

### SI-31 — Jin, Kearney, Li & Yang (2020), « Intraday time-series momentum: Evidence from China », Journal of Futures Markets 40(4), 632-650
- URL : https://ideas.repec.org/a/wly/jfutmk/v40y2020i4p632-650.html — abstract — A.
- Cuivre, acier, soja, tourteau : la 1re demi-heure prédit la dernière sur les 4 contrats. Pour les métaux, l'effet est le plus fort quand la 1re séance a un fort volume ou une forte volatilité. La stratégie bat l'achat permanent et l'achat-conservation.

### SI-32 — Ye, Lv, Xue & Luo (2023), « Intraday volatility predictability in China gold futures market: The case of last half-hour realized volatility forecasting », Finance Research Letters 58, 104022
- URL : https://ideas.repec.org/a/eee/finlet/v58y2023ipas154461232300394x.html — abstract — A.
- Porte sur la volatilité, pas sur la direction. La volatilité réalisée du reste de la journée prédit celle de la dernière demi-heure ; la séance de nuit et l'or américain sont informatifs.
- Utile pour dimensionner les stops et les positions sur XAUUSD.

### SI-33 — Lucca & Moench (2015), « The Pre-FOMC Announcement Drift », Journal of Finance 70(1), 329-371
- URL : https://econpapers.repec.org/RePEc:bla:jfinan:v:70:y:2015:i:1:p:329-371 ; NY Fed SR 512 : https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr512.html — abstract — A.
- Forts rendements excédentaires des actions US avant les décisions du FOMC. Ils sont plus élevés quand la pente de la courbe est faible et la volatilité implicite forte. Rien de tel sur les Treasuries ni avant les autres annonces macro.

### SI-34 — Lucca & Moench (2018), « The Pre-FOMC Announcement Drift: More Recent Evidence », Liberty Street Economics (Fed de New York)
- URL : https://libertystreeteconomics.newyorkfed.org/2018/11/the-pre-fomc-announcement-drift-more-recent-evidence.html — résumé — B.
- Les rendements excédentaires persistent, mais seulement pour les réunions suivies d'une conférence de presse.

### SI-35 — Kurov, Wolfe & Gilbert (2021), « The disappearing pre-FOMC announcement drift », Finance Research Letters 40, 101781
- URL : https://ideas.repec.org/a/eee/finlet/v40y2021ics1544612320315956.html — abstract — A.
- Échantillon prolongé jusqu'en décembre 2019 : **le drift a essentiellement disparu après 2015**, avec ou sans conférence de presse. Explication avancée : moins d'incertitude.
- Cas d'école de la disparition d'une anomalie intrajournalière après publication.

### SI-36 — Kurov, Sancetta, Strasser & Wolfe (2019), « Price Drift Before U.S. Macroeconomic News: Private Information about Public Announcements? », JFQA 54(1), 449-479
- URL : https://econpapers.repec.org/RePEc:cup:jfinqa:v:54:y:2019:i:01:p:449-479_00 — abstract — A.
- Futures d'indices et de Treasuries autour de 30 annonces. Pour 9 des 20 annonces qui font bouger le marché, les prix partent dans le « bon » sens environ 30 minutes avant la publication, soit ≈ 40 % de l'ajustement total.
- Pour l'EA : un blackout commençant 30 minutes avant les annonces majeures limite le risque d'être en face de flux informés.

### SI-37 — McLean & Pontiff (2016), « Does Academic Research Destroy Stock Return Predictability? », Journal of Finance 71(1), 5-32
- URL : https://www.gwern.net/doc/economics/2016-mclean.pdf (copie du PDF publié) ; https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:1:p:5-32 — abstract — A.
- 97 prédicteurs de rendements : rendements de portefeuille −26 % hors échantillon et −58 % après publication, soit un effet « publication » estimé à 32 %. Les baisses sont plus fortes pour les prédicteurs aux rendements initiaux les plus élevés.
- Pour l'EA : prévoir un edge futur égal à environ 40-50 % de l'edge publié (extrapolation de l'agent, qui suppose que cet ordre de grandeur s'applique à l'intrajournalier).

### SI-38 — Chaboud, Chiquoine, Hjalmarsson & Vega (2014), « Rise of the Machines: Algorithmic Trading in the Foreign Exchange Market », Journal of Finance 69(5), 2045-2084
- URL : https://econpapers.repec.org/RePEc:bla:jfinan:v:69:y:2014:i:5:p:2045-2084 — abstract — A.
- Le trading algorithmique réduit la fréquence des arbitrages triangulaires (algorithmes preneurs de liquidité) et l'autocorrélation des rendements haute fréquence (algorithmes fournisseurs de liquidité). Les stratégies algorithmiques sont très corrélées entre elles.
- Pour l'EA : les micro-régularités de quelques secondes du FX sont arbitrées par des acteurs bien plus rapides qu'un EA retail.

### SI-39 — Osler (2003), « Currency Orders and Exchange Rate Dynamics: An Explanation for the Predictive Success of Technical Analysis », Journal of Finance 58(5), 1791-1819
- URL : https://econpapers.repec.org/RePEc:bla:jfinan:v:58:y:2003:i:5:p:1791-1819 — abstract — A.
- Premières données d'ordres individuels. Les take-profit se regroupent fortement sur les chiffres ronds, ce qui explique les retournements sur supports et résistances. Les stop-loss se regroupent juste au-delà des chiffres ronds, ce qui explique l'accélération après franchissement.
- Pour l'EA : placer ses TP juste avant les chiffres ronds ; éviter de placer ses stops juste derrière (zone de cascades) ; possibilité d'un filtre « cassure de niveau rond ».

### SI-40 — Heimer & Simsek (2019), « Should retail investors' leverage be limited? », Journal of Financial Economics (NBER w24176)
- URL : https://www.nber.org/papers/w24176 — abstract — A.
- Le plafonnement du levier FX des particuliers aux États-Unis en 2010 a réduit le volume de 23 %, les pertes des traders très levés de 40 % et le capital d'exploitation des courtiers de 25 %, sans changer les bid-ask relatifs.
- Pour l'EA : un levier faible est une protection documentée.

### SI-41 — Dim, Eraker & Vilkov (2023, révisé 2025), « 0DTEs: Trading, Gamma Risk and Volatility Propagation », SSRN 4692190
- URL : https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4692190 — abstract (via Tavily) — B.
- Le gamma net d'inventaire des teneurs de marché sur les options 0DTE du S&P 500 est positif en moyenne et lié négativement à la volatilité intrajournalière future. **Un gamma positif renforce les renversements intrajournaliers, un gamma négatif renforce le momentum.** Cohérent avec la couverture delta, pas avec un trading informé.
- Pour l'EA : un commutateur de régime momentum / retour à la moyenne est justifié ; il faudra des proxys (VIX, RSI(5), drawdown récent).

### SI-42 — Zarattini & Aziz (2023), « Volume Weighted Average Price (VWAP) The Holy Grail for Day Trading Systems » (page de résumé des auteurs)
- URL : https://concretumgroup.com/volume-weighted-average-price-vwap-the-holy-grail-for-day-trading-systems/
- Lecture : résumé des auteurs (le papier lui-même n'a pas été lu). Catégorie praticien. Note C.
- Règle : long au-dessus du VWAP, short en dessous ; QQQ et TQQQ du 02/01/2018 au 28/09/2023.
- Résultats annoncés : QQQ 25 000 $ → 192 656 $ net de commissions (671 %), MDD 9,4 %, Sharpe 2,1 ; achat-conservation 126 %, MDD 37 %, Sharpe 0,7. TQQQ : 2 085 417 $ (8 242 %, ~116 %/an).
- **Signaux d'alarme** : période de moins de 6 ans ; commissions seulement ; auteurs vendeurs de formation ; rendements extraordinaires obtenus grâce au levier ; pas de hors-échantillon.

### SI-43 — Krueger (25/09/2026), « The opening-range breakout paper, replicated on five indices: gross reproduced, net zero », blog MQL5
- URL : https://www.mql5.com/en/blogs/post/776235 — lecture intégrale — retour d'expérience — C.
- Réplication de la règle de SI-04 sans modification : direction de la 1re bougie 5 min, entrée à l'ouverture de la 2e, stop de l'autre côté, cible 10 R ou clôture.
- Données : CFD NQ, SPX, Dow, DAX et FTSE, séance cash, 01/2015 à 06/2026, 2 899 à 2 937 séances par marché.
- Brut : NQ +0,131 R (t = 2,9), réussite 23,2 % ; SPX +0,119 R ; DAX +0,116 R.
- Net : NQ +0,002 R ; SPX −0,081 ; Dow −0,081 ; DAX −0,038 ; FTSE −0,079. Coûts aller-retour en points : NQ 2,5 ; SPX 0,8 ; Dow 4,0 ; DAX 2,5 ; FTSE 1,5. Le risque initial doit être au moins le double du coût aller-retour.
- La règle bat une direction aléatoire de +0,10 à +0,13 R (|t| ≥ 2) sur NQ, DAX et FTSE : il y a de l'information, mais elle a la taille du spread.
- 2015-2017 négatif sur tous les marchés ; 2021-2026 : au mieux +0,06 R (NQ).
- Limites : données CFD propres à l'auteur ; blog non revu par des pairs.

### SI-44 — ICE (23/03/2015), communiqué : lancement du LBMA Gold Price
- URL : https://ir.theice.com/press/news-details/2015/ICE-Benchmark-Administration-Launches-LBMA-Gold-Price-Transitions-Gold-Price-to-Transparent-Electronic-Auction-Process/default.aspx — lecture intégrale — contexte — A.
- Lancement le 20/03/2015, en remplacement du London Gold Fix de 1919. Deux enchères électroniques physiques par jour, à 10h30 et 15h00 (heure UK) ; prix recalculé toutes les 45 secondes ; benchmark régulé par la FCA à partir du 01/04/2015.

---

## 3. Lecture transversale : ce qui marche, ce qui ne marche pas, et pourquoi

1. **Les sources d'edge intrajournalier robustes sont des flux contraints, pas des motifs graphiques** :
   - couverture gamma et rééquilibrage des ETF à levier en fin de séance (SI-02, SI-41) ;
   - aversion au risque de nuit des fournisseurs de liquidité (SI-06, SI-16) ;
   - demande structurelle d'USD aux fixings et couverture préalable des dealers (SI-09, SI-10) ;
   - flux de change pendant les heures locales (SI-07, SI-08).
   Ces flux sont prévisibles dans le temps : on sait *quand* ils arrivent.
2. **Ce qui échoue** :
   - les règles techniques génériques en masse (SI-25, SI-26) ;
   - les effets publiés sans mécanisme (SI-35, SI-37) ;
   - les micro-régularités de quelques secondes (SI-14, SI-38) ;
   - les stratégies à stop très serré, qu'un coût fixe par trade étouffe (SI-43).
3. **Taille de l'edge par trade** (calculs de l'agent, bruts) :
   - momentum de fin de séance sur indices ≈ 2,7 pb/trade (SI-02) ou 2,6 pb (SI-01 : 6,67 %/252) ;
   - fixings FX ≈ 2,5 pb par fenêtre (SI-09) ;
   - ORB ≈ 0,1 R, soit l'équivalent du spread (SI-43).
   **Conclusion : le coût aller-retour réel du symbole doit être nettement inférieur à 1 pb** (spread + commission + glissement), sinon l'edge disparaît. C'est le critère n°1 du choix du symbole, avant tout indicateur.
4. **L'horizon compte** : un edge qui croît avec la durée de détention (tendance intrajournalière de plusieurs heures, SI-03) supporte mieux un coût fixe qu'un scalping de 2-5 minutes. À très court terme, l'aléa du spread et du glissement domine.
5. **Le taux de réussite des meilleures stratégies documentées est modeste** : 37-43 % (SI-03), 23-24 % (ORB, SI-04 et SI-43), 53-56 % (SI-02). Viser un taux de réussite très élevé conduit en général à une asymétrie négative (petits gains fréquents, grosses pertes rares).
6. **Régimes** : le momentum est plus fort quand la volatilité est élevée (SI-01, SI-03, SI-30), quand le gamma des teneurs de marché est négatif (SI-02, SI-41) et en crise (SI-06, SI-16). Le renversement domine en gamma positif (SI-41). D'où un EA « adaptatif » qui commute de régime, plutôt qu'un empilement d'indicateurs.

---

## 4. Classement des symboles MT5 (vue science uniquement ; les coûts réels sont traités par un autre axe)

| Rang | Symbole(s) | Preuves pour | Preuves contre / risques | Verdict |
|---|---|---|---|---|
| 1 | **US500**, **NAS100** (US30) | Momentum de fin de séance le plus fort sur les indices actions (SI-01, SI-02, SI-30) ; mécanisme structurel (gamma, ETF à levier : SI-02, SI-41) ; zone de bruit + VWAP sur SPY, nets de coûts (SI-03) ; ORB sur QQQ (SI-04) | Edge brut ≈ 2,7 pb/trade ; version Gao dégradée (SI-29) ; ORB net ≈ 0 sur CFD (SI-43) ; régime 0DTE à gamma moyen positif (SI-41) | **Priorité 1** : momentum de fin de séance et zone de bruit, séance cash US |
| 2 | **GER40**, UK100, EU50 | Momentum dans les futures européens (SI-02 : DAX, FTSE, Euro Stoxx…) et dans 16 marchés développés (SI-30) ; FTSE 100 et EuroStoxx 50 (SI-01, WP) | ORB net négatif sur DAX et FTSE (SI-43) ; moins d'options 0DTE et d'ETF à levier qu'aux États-Unis, donc canal gamma probablement plus faible (hypothèse de l'agent) | Priorité 2 : mêmes stratégies, séance cash 9h00-17h30 CET (DAX) |
| 3 | **XAUUSD** | Volatilité très périodique, annonces (SI-22, SI-23) ; découverte de prix à New York (SI-24) ; momentum « matières premières » brut SR 1,42 en portefeuille (SI-02) ; métaux chinois (SI-31) | R² hors échantillon 0,07 % pour la classe ; aucune étude directionnelle intrajournalière sur l'or au comptant trouvée ; fuites du fixing = régime disparu (SI-21, SI-44) ; réaction aux news en 90 s (SI-23) | Priorité 3 : exploratoire (momentum de fin de séance COMEX), blackout news |
| 4 | **EURUSD** | Saisonnalité horaire (SI-07, SI-08 : Sharpe 1,3 et 0,9 nets EBS) ; « W » autour des fixings (SI-09) ; fin de mois (SI-10) | Momentum non significatif en 2000-2020 (SI-02), absent chez Gao (SI-01, WP) ; règles techniques battues par les coûts (SI-26) ; profits des fixings effacés par les coûts (SI-09) ; algorithmes (SI-38) | Priorité 4 : seulement un saisonnier horaire, à condition que le coût aller-retour soit inférieur à ~0,5-1 pb |
| 5 | **BTCUSD** (ETHUSD) | Momentum et renversements intrajournaliers (SI-16, SI-17) | Échantillons qui s'arrêtent en 2020 ; pas d'effet horaire persistant (SI-18) ; coûts et swaps des CFD crypto ; marché 24/7 sans clôture | Priorité 5 : test optionnel |
| — | Pétrole (WTI) | ORB sur pétrole (SI-28) ; momentum matières premières (SI-02) | Preuves anciennes, coûts non mentionnés | Hors priorité |

---

## 5. Hypothèses de stratégies candidates

### H1 — Momentum de fin de séance « ROD → dernière demi-heure » sur indices
- Source de l'avantage : couverture gamma (teneurs de marché d'options, ETF à levier) et déstockage avant la nuit, concentrés dans les 30 dernières minutes de la séance cash (SI-02, SI-41) ; rééquilibrages et informés tardifs (SI-01).
- Symboles : US500, NAS100 (priorité), US30 ; puis GER40, UK100, EU50 sur leur séance cash.
- Unité de temps : M1 pour mesurer ROD ; une seule décision à T−30 min avant la clôture cash (15h30 ET pour les indices US).
- Horizon : 30 min, sortie à la clôture cash. Sur CFD, sortir 1 à 2 minutes avant la fin de la séance cash pour éviter l'écartement du spread (à valider sur les ticks).
- Sensibilité aux coûts : **très forte**. Edge brut ≈ 2,7 pb par trade (calcul de l'agent). Un coût aller-retour de 1 pb en mange ≈ 37 %.
- Fréquence : au plus 1 trade par jour et par indice (~250/an), moins avec un seuil.
- Paramètres :
  - signal = rendement de la clôture de la veille à T−30 (SI-02 : meilleur que la 1re demi-heure, R² hors échantillon 2,88 % contre −1,71 %) ;
  - seuil |rROD| ≥ k·σ60(rROD), avec k ∈ {0 ; 0,25 ; 0,5 ; 1} (SI-29 : les seuils battent la version toujours active) ;
  - filtres de régime : volatilité réalisée ou VIX élevé, RSI(5) quotidien bas (SI-02, SI-03, SI-30) ;
  - stop catastrophe de 1 à 2 × ATR(M30), sans take-profit (sortie au temps) ;
  - taille par ciblage de volatilité.
- Preuves : SI-01, SI-02 (SR brut 1,73 ; net positif sur ES avec un coût d'un tick), SI-29, SI-30, SI-41. Contre-preuve : effet non significatif sur les devises en 2000-2020.

### H2 — Cassure de la « zone de bruit » horaire + stop suiveur VWAP + ciblage de volatilité
- Source de l'avantage : déséquilibres d'offre et de demande persistants dans la journée (sous-réaction, couverture gamma négative). Capte la tendance plus tôt que H1.
- Symboles : US500, NAS100 ; GER40 en test ; XAUUSD en exploratoire, sans preuve directe.
- Unité de temps : M1 pour les bornes et le VWAP ; décisions sur une grille M30 (HH:00/HH:30) à partir de 10h00 ET.
- Horizon : de quelques dizaines de minutes à ~6 h ; tout est soldé à la clôture cash.
- Sensibilité aux coûts : moyenne à forte. ~1,8 trade/jour ; point mort ≈ 0,034-0,036 $/action sur SPY ; il faut convertir en pb du CFD.
- Fréquence : ~1,8 trade/jour ; réussite 37-43 %.
- Paramètres :
  - fenêtre de calcul de σ = 14 jours (tester 10-20) ;
  - multiplicateur VM entre 1,0 et 1,5 (Sharpe maximal ≈ 1,5 ; au-delà de 1,6, le rendement chute) ;
  - grille de décision de 30 min (tester 15 et 60) ;
  - stop = max(borne, VWAP) pour un long, min(borne, VWAP) pour un short ;
  - cible de volatilité de 2 %/jour sur SPY, à convertir en risque du compte ;
  - levier maximal à réduire nettement par rapport au ×4 du papier ;
  - modulateurs : jours NR4 (22 pb contre 12), VIX haut, RSI(5) bas.
- Preuves : SI-03 (2007-2024 net, SR 1,33), SI-02, SI-41, SI-42 (praticien, signaux d'alarme). Pas de hors-échantillon formel, donc walk-forward obligatoire.

### H3 — ORB 5-15 min utilisé comme filtre directionnel, pas comme système autonome
- Source de l'avantage : la 1re bougie résume les flux d'ouverture et les news de la nuit ; elle bat une direction aléatoire de +0,10 à +0,13 R (SI-43).
- Symboles : NAS100, GER40, US500.
- Unité de temps : M5 (tester M15 et M30).
- Horizon : jusqu'à la clôture cash.
- Sensibilité aux coûts : **extrême** en autonome. Avec un stop serré, le coût représente 6 à 12 % du risque et l'edge net tombe à ≈ 0 (SI-43).
- Fréquence : 1 par jour et par indice.
- Paramètres : range d'ouverture de 5, 15 ou 30 min ; exiger un risque au moins égal au double du coût aller-retour ; filtre de volume relatif (SI-05) ; servir de biais ou de confirmation pour H2.
- Preuves : SI-04, SI-05, SI-28 pour ; SI-43 contre (net nul sur 5 CFD de 2015 à 2026).

### H4 — Saisonnalité horaire d'EURUSD autour des fixings et des heures locales
- Source de l'avantage : demande inconditionnelle d'USD aux fixings et gestion d'inventaire des dealers (SI-09) ; vente de la devise locale pendant ses heures de bureau (SI-07, SI-08).
- Symboles : EURUSD ; GBPUSD en test.
- Unité de temps : M15 ou H1.
- Horizon : 1 à 6 heures.
- Sensibilité aux coûts : **très forte**. ≈ 2,5 pb brut par fenêtre ; la plupart des profits disparaissent avec les coûts (SI-09).
- Fréquence : jusqu'à 2 trades par jour.
- Paramètres :
  - short EURUSD de l'ouverture européenne (7h-8h Londres) jusqu'au fix BCE de 14h15 CET ;
  - long EURUSD du fix de Londres (16h00) jusqu'à 17h00 New York ;
  - fenêtres à décaler de ±30-60 min ;
  - filtre VIX haut ;
  - signal mensuel de fin de mois (SI-10).
- Preuves : SI-07, SI-08 (Sharpe 1,3 et 0,9 nets, 1997-2007), SI-09, SI-10. Contre : SI-02, SI-26, SI-38.

### H5 — Momentum de fin de séance COMEX sur l'or, avec blackout des annonces
- Source de l'avantage : flux de fin de séance COMEX (couverture, inventaires). La classe matières premières a un SR brut de 1,42 en portefeuille mais un R² hors échantillon de seulement 0,07 %.
- Symboles : XAUUSD (XAGUSD en test).
- Unité de temps : M1/M5 ; séance de référence 8h20-13h30 ET (horaires GC de SI-02).
- Horizon : 30 min (13h00-13h30 ET).
- Sensibilité aux coûts : très forte. Edge brut de la classe ≈ 1,7 pb/jour (calcul de l'agent).
- Fréquence : au plus 1 par jour.
- Paramètres : seuil |rROD| ≥ k·σ avec k entre 0,5 et 1 ; filtre de volume ou volatilité de la 1re demi-heure élevée (SI-31) ; blackout de −30 min à +5 min autour de l'emploi, de l'IPC et du PIB (SI-22, SI-23, SI-36).
- Preuves : faibles à modérées (SI-02 classe, SI-31 Chine, SI-22, SI-23, SI-24). Aucune étude dédiée à l'or au comptant trouvée.

### H6 — Momentum intrajournalier sur BTCUSD
- Source de l'avantage : fourniture de liquidité et aversion au risque de détention (SI-16) ; investisseurs tardifs (SI-17).
- Symboles : BTCUSD (ETHUSD en test).
- Unité de temps : M1/M5.
- Horizon : 30 min (16h30-17h00 EST).
- Sensibilité aux coûts : forte (spreads et swaps des CFD crypto).
- Fréquence : au plus 1 par jour, 7 jours sur 7.
- Paramètres : 1re demi-heure ancrée sur le pic de volume ; clôture à 17h00 EST ; règle combinée de SI-16 (long si rONFH > 0 et rSLH < 0 ; short si rONFH ≤ 0 et rSLH ≥ 0) ; prudence le week-end (SI-18).
- Preuves : SI-16, SI-17. Contre : SI-18 ; échantillons arrêtés en 2020.

### H7 — Commutateur de régime « gamma » : momentum ou retour à la moyenne (indices US)
- Source de l'avantage : gamma positif des teneurs de marché → renversements ; gamma négatif → momentum (SI-41, SI-02). Un RSI(5) élevé va avec moins de momentum (SI-03).
- Symboles : US500, NAS100.
- Unité de temps : M5 à M30.
- Horizon : de 30 min à la fin de séance.
- Sensibilité aux coûts : moyenne en mode momentum ; forte en mode retour à la moyenne, dont les cibles sont plus courtes (SI-27 : significativité fortement réduite après coûts).
- Fréquence : 1 à 2 par jour.
- Paramètres :
  - proxys de régime : RSI(5) quotidien (seuils de 30 et 70 à tester), volatilité réalisée sur 14 jours rapportée à celle sur 1 an, VIX si disponible ;
  - en « gamma + » : jouer le retour vers le VWAP des écarts supérieurs à k·σ(heure de la journée), avec k entre 1 et 2 ;
  - en « gamma − » : appliquer H1 et H2.
- Preuves : SI-41 (WP), SI-02, SI-03 (β = −3,25, p = 0,001), SI-27. Les proxys de régime restent à valider.

### H8 — Couche de filtres transverses (pas une stratégie autonome)
- Source de l'avantage : réduire les coûts et le risque d'antisélection.
- Symboles : tous.
- Unité de temps : M1.
- Contenu :
  - seuils normalisés par heure de la journée (SI-12, SI-13) ;
  - trading limité aux fenêtres de forte activité (SI-15, SI-19) ;
  - blackout des annonces de −30 min à +5 min (SI-23, SI-36) ;
  - TP juste avant les chiffres ronds et stops hors des zones de cascade (SI-39) ;
  - levier faible (SI-40) ;
  - choix de l'heure d'exécution (SI-14).

---

## 6. Briques transverses pour l'EA (issues de la science)

- **Seuils dépendants de l'heure de la journée** : estimer chaque jour, sur N jours glissants, la volatilité moyenne pour chaque créneau horaire, puis en déduire des bandes (SI-03, SI-12).
- **Filtre de séance** : trader les indices sur leur séance cash seulement ; le FX pendant Londres et le chevauchement Londres-New York (SI-15) ; pas de trading pendant le rollover (17h00 New York), heure à vérifier selon l'heure serveur du courtier.
- **Calendrier économique** : utiliser le calendrier économique intégré à MQL5 (fonctions `Calendar*` ; signatures à vérifier dans la documentation officielle au moment du codage, point non vérifié dans cette recherche). Bloquer les nouvelles entrées 30 minutes avant les annonces à fort impact et quelques minutes après (SI-36, SI-23).
- **Régime** : volatilité réalisée, RSI(5) quotidien, VIX si le courtier le propose (SI-02, SI-03, SI-41).
- **Exécution** : réserver les ordres au marché aux moments où la liquidité est maximale. Le glissement mesuré sur SPY (0,001 $/action) n'est pas transposable à un CFD.

---

## 7. Pièges et signaux d'alarme relevés

1. **Brut ou net** : SI-02 ne compte aucun coût ; SI-04 et SI-42 ne comptent que les commissions ; SI-09 perd l'essentiel de ses profits une fois les coûts intégrés ; SI-27 perd sa significativité avec un proxy bid-ask.
2. **Effets de 2 à 4 pb par trade** : ils ne tiennent qu'avec un coût aller-retour inférieur à 1 pb. Il faut mesurer le spread *à l'heure exacte du signal* (15h30 ET), pas un spread moyen.
3. **Évaluation en temps calendaire d'une anomalie dont l'intensité varie** (SI-29) : il faut des seuils et des régimes.
4. **Obsession du taux de réussite** : les meilleures stratégies documentées réussissent 23 à 56 % du temps.
5. **Effet de levier trompeur** : TQQQ à 1 484 % et 8 242 %, levier ×4 pour le résultat à 19,6 %/an (SI-03, SI-04, SI-42).
6. **Data-snooping** : 7 846 règles, zéro survivante (SI-25). Recours obligatoire au Sharpe déflaté, à une période réservée et au walk-forward.
7. **Usure après publication** : −58 % en moyenne (SI-37) ; drift pré-FOMC disparu après 2015 (SI-35) ; Gao non reproduit hors échantillon (SI-29).
8. **Échantillons anciens** : EBS 1997-2007 (SI-08), MICEX 2005-2014 (SI-06), BTC 2013-2020 (SI-16, SI-17), fixing de l'or d'avant 2015 (SI-21).
9. **Correspondance des horaires sur MT5** : l'heure serveur (souvent GMT+2/+3) et les changements d'heure, décalés entre les États-Unis et l'Europe, déplacent les fenêtres ; or les effets dépendent de l'heure exacte (fixings, clôture cash).
10. **Le FX n'a pas de clôture naturelle** : les effets de type momentum exigent des heures explicites (SI-06, SI-01).
11. **News** : réaction en moins de 90 s (SI-23), dérive informée 30 minutes avant (SI-36), écartement des spreads. N'achetez pas un « robot news » sans preuve.
12. **Biais de backtest sur barres M1** : rebond bid-ask (SI-14), stops et cibles atteints dans la même barre (SI-43 recommande de comparer à une direction aléatoire). Utiliser les vrais ticks bid/ask.
13. **Stocks in Play** (SI-05) : la sélection d'actions n'est pas transposable aux CFD d'indices.
14. **Conflits d'intérêts** : les papiers ORB et VWAP sont co-écrits par des vendeurs de formation au trading. Le papier « Beat the Market » a un co-auteur académique et a été distingué par Quantpedia (selon la recherche web, non vérifié en détail).

---

## 8. Questions ouvertes et tests à prévoir (Phase 4)

1. H1 sur US500 et NAS100 avec les vrais ticks IC Markets : quel spread moyen entre 15h29 et 16h00 ET ? L'edge brut reste-t-il d'environ 2,5 pb de 2015 à 2026, y compris pendant l'ère 0DTE (2022-2026), où SI-41 indique un gamma moyen positif qui pourrait atténuer le momentum ?
2. Le CFD US500 suit-il le future ES pendant les 30 dernières minutes ? Sa cotation continue-t-elle après 16h00 ET (période où SI-02 ne trouve plus de prévisibilité) ?
3. H2 survit-il sur GER40 et UK100 ? Quel est le meilleur VM en walk-forward ?
4. Quel proxy de gamma est disponible dans MT5 : un symbole VIX chez le courtier ? Le RSI(5) et la volatilité réalisée suffisent-ils ?
5. H4 sur EURUSD : l'effet existe-t-il encore en 2020-2026, et survit-il au coût Raw (spread + commission) ?
6. Or : le momentum de la dernière demi-heure COMEX existe-t-il sur XAUUSD au comptant ? Aucune étude dédiée n'a été trouvée : à tester directement, avec une correction de data-snooping.
7. BTCUSD : quel coût total (spread + swap) pour un CFD ? Le résultat dépend-il du week-end ?
8. Quelle part de l'edge reste après une décote d'usure de 50 % (SI-37) ?

---

## 9. Échecs, limites de cette recherche

- Page SSRN 4416622 : délai dépassé avec Exa ; abstract finalement lu avec Tavily.
- PDF de Shen et al. (Reading) : erreur Exa ; seuls des extraits ont été lus via Tavily, le texte intégral non.
- Gao et al. (JFE) : article publié payant ; seuls l'abstract et le WP de 2015 (copie non officielle sur mql5.com) ont été lus.
- Grant, Wolf & Yu : abstract absent d'EconPapers, lu sur le dépôt de Montclair.
- McLean & Pontiff : abstract absent d'EconPapers, lu sur une copie du PDF publié (gwern.net).
- Pas d'étude trouvée sur le momentum première/dernière demi-heure appliqué spécifiquement à l'or COMEX ou au comptant aux États-Unis.
- Pas d'étude à comité de lecture de 2023-2026 trouvée sur la saisonnalité horaire des *rendements* du BTC.
- Lucca & Moench : la magnitude en pb ne figure pas dans les abstracts lus, elle n'est donc pas citée.
- Marshall, Cahan & Cahan (2008) porte sur les actions US, pas sur le FX intrajournalier comme indiqué dans la consigne ; l'équivalent FX est Neely & Weller (2003).
- Baltussen et al. : sections 4.2 à 5 et annexes non lues.
- Le papier VWAP (SI-42) n'a pas été lu lui-même, seulement le résumé des auteurs.
