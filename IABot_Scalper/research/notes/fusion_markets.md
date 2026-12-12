# Fusion Markets : conditions de trading MetaTrader 5 (relevé du 12/12/2026)

Contexte : client particulier résidant dans l'UE, Expert Advisor de scalping sur MT5.

Règles suivies :
- Seuls figurent des faits lus pendant cette session, chacun avec sa source (codes [S..], [P..], [E..], [T..] définis en section 0).
- « non trouvé » signifie que la valeur n'est pas publiée, ou que je ne l'ai pas trouvée sur une page lisible.
- Les lignes « calcul » sont de l'arithmétique faite à partir de valeurs publiées. Ce ne sont pas des chiffres de Fusion.
- Les sources tierces sont signalées « TIERS ».
- Toutes les pages ont été consultées le 12/12/2026. La date affichée sur la page est indiquée quand elle existe.

---

## 0. Sources

### Site officiel global (lu en direct le 12/12/2026)

| Code | URL | Date affichée / remarque |
|---|---|---|
| S1 | https://fusionmarkets.com/Trading/Trading-conditions | Onglets lus : spreads, commissions, marges et levier, horaires, spécifications de contrat, « Higher margin requirements », actions US. Spreads : « Average Spreads from 12th to 16th of October 2026 » |
| S2 | https://fusionmarkets.com/au/Trading/Trading-conditions | Version Australie (tableaux de levier ASIC retail et pro) |
| S3 | https://fusionmarkets.com/Trading/Zero-Trading-Account | - |
| S4 | https://fusionmarkets.com/Trading/Classic-Trading-Account | - |
| S5 | https://fusionmarkets.com/faq/trading-questions | - |
| S6 | https://fusionmarkets.com/faq/general-information | - |
| S7 | https://fusionmarkets.com/faq/mt4-mt5-questions | - |
| S8 | https://fusionmarkets.com/faq/gold-trading-questions | - |
| S9 | https://fusionmarkets.com/faq/negative-balance-protection | - |
| S10 | https://fusionmarkets.com/faq/account-opening | - |
| S11 | https://fusionmarkets.com/Platforms/Metatrader-5 | - |
| S12 | https://fusionmarkets.com/Platforms/Virtual-private-server | - |
| S13 | https://fusionmarkets.com/Trading/Forex-cfd-spreads | Outil de spreads live et historiques |
| S14 | https://fusionmarkets.com/Trading/Crypto-CFD | - |
| S15 | https://fusionmarkets.com/Trading/Precious-Metals | - |
| S16 | https://fusionmarkets.com/About-us/Regulations | - |
| S17 | https://fusionmarkets.com/posts/weekly-index-dividends | Billet du 30/11/2026. Image : https://dtokjwo2y5tee.cloudfront.net/Dividends_30_Nov_2026_261294ac06.png |
| S18 | https://fusionmarkets.com/posts/upcoming-holidays | Billet du 01/12/2026. Image : https://d3rd6d4xrqp354.cloudfront.net/December_2026_FM_HH_1caa98ab04.png |
| S19 | https://fusionmarkets.com/Trading/Trading-calculators | La liste des instruments est chargée par la page depuis https://fusionmarkets.com/api/fm-api/trading-calculators/symbol (JSON public, 498 symboles), lu le 12/12/2026. Champs : contractSize, digits, pipValue, maxLeverage, marginPercentage |
| S20 | https://fusionmarkets.com/posts/how-to-use-fusions-trading-calculators | Extrait vu en recherche (Exa) : le calculateur affiche la taille de contrat ; « For XAU/USD it reads 1 lot = 100 » |
| S21 | https://fusionmarkets.com/Trading/Swap-Free-Accounts | - |
| S22 | https://fusionmarkets.com/Trading/Premium-Program | - |
| S23 | https://fusionmarkets.com/faq/high-frequency-trading-hft | Page pédagogique, sans règle propre à Fusion |

### Documents légaux du site global (PDF lus en direct)

| Code | URL | Date |
|---|---|---|
| P1 | https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf | PDS VFSC, « Date: December 2026 » |
| P2 | https://d3rd6d4xrqp354.cloudfront.net/VFSC_Terms_and_Conditions_December_2026_88561ef071.pdf | Conditions générales VFSC, décembre 2026 |
| P3 | https://d3rd6d4xrqp354.cloudfront.net/FSA_Client_Services_Agreement_December_2026_e7da42e2ac.pdf | Contrat client FSA Seychelles, décembre 2026 |
| P4 | https://d3rd6d4xrqp354.cloudfront.net/FM_NBP_Policy_SEY_VFSC_23_7_26_677577c94c_a3c37b27df.pdf | Politique de protection contre le solde négatif SEY/VFSC, 23/07/2026 |

### Entité UE

| Code | URL | Remarque |
|---|---|---|
| E1 | https://www.cysec.gov.cy/en-GB/entities/investment-firms/cypriot/98248/ | Registre CySEC, lu en direct |
| E2 | https://fusionmarkets.com/eu | « Oops! This page has gone missing » (404) en accès direct le 12/12/2026. Contenu lu seulement en copie cache Exa, date de capture inconnue |
| E3 | https://fusionmarkets.com/eu/About-us/Regulations | 404 en direct. Copie cache Exa |
| E4 | https://fusionmarkets.com/eu/Trading/Trading-conditions | Copie cache Exa. Données anciennes : « Average Spreads from 11th to 15th September 2023 » |
| E5 | https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf | Contrat client UE, version 3, juillet 2026. 404 en direct ; lu via cache ou extraction |
| E6 | https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Markets_Costs_and_Associated_Charges_July_2026.pdf | « Last Updated on July 2026 ». Copie cache |
| E7 | https://fusionmarkets.com/eu/samples/_production_cysec/assets/Key_Information_Document-Forex_CFD_July_2026.pdf (et Indices_CFD, Commodities_CFD, Cyptos_CFD _July_2026) | Extraits Exa. Les métadonnées indiquent « Template of Key Information Document… », auteur « AMF Global Ltd » |
| E8 | https://hub.fusionmarkets.com/static/media/FM_EU_Client_Agreement_March_2025.a2258cff28bac4eed25a.pdf | Contrat client UE, mars 2025, lu en direct |
| E9 | https://hub.fusionmarkets.com/eu/auth/sign-up | La page d'inscription UE existe (application JS ; seul l'avertissement de risque est lisible) |

### Sources tierces (TIERS)

| Code | URL | Remarque |
|---|---|---|
| T1 | https://www.compareforexbrokers.com/low-commissions | Extrait de recherche |
| T2 | https://brokerchooser.com/broker-reviews/fusion-markets-review/fusion-markets-fees | Lu (Tavily). « Fusion Markets fees at a glance in December 2026 » |
| T3 | https://brokerchooser.com/broker-reviews/fusion-markets-review/xauusd-spread | Page illisible (échec du téléchargement) ; extrait de recherche seulement |
| T4 | https://www.compareforexbrokers.com/reviews/fp-markets-vs-fusion-markets | Extrait de recherche |
| T5 | https://www.compareforexbrokers.com/our-methodology/forex-fees/standard-spreads | Extrait de recherche |
| T6 | https://thefxgeek.com/reviews/fusion-markets | Extrait de recherche |
| T7 | https://opesadvisors.com/fusion-markets | Extrait de recherche |
| T8 | https://tradingbusinessreview.com/audits/fusion-markets-2026/ | Cache Exa, « mis à jour le 16/11/2026 » |
| T9 | https://wikilix.com/en/brokers/fusion-markets/licenses/cyprus-securities-and-exchange-commission/444-24 | « vérifié le 23/10/2026 » selon la page |
| T10 | https://fintrev.com/forex/brokers/fusion-markets | 10/11/2026 |
| T11 | https://investingoal.com/fusion-markets-review | - |
| T12 | https://fx-brokers.eu/brokers/fusion-markets et https://forex.eu.com/brokers/fusion-markets/ | Affirment qu'il n'y a pas d'entité UE, ce que contredit le registre CySEC [E1] |
| T13 | https://newyorkcityservers.com/blog/fusion-markets-review | Extrait de recherche |
| T14 | https://hercules-finance.com/faq/what-markets-symbols-can-i-trade-on-fusionmarkets-mt4-and-mt5/ | Extrait de recherche (noms de symboles) |
| T15 | https://www.fxranking.com/broker-reviews/fusion-markets-review | Moyennes non vérifiables, non retenues |

---

## 1. Synthèse pour un EA de scalping (client UE)

1. **Entité UE : elle existe**, avec des limites. Fusion Markets EU Ltd est agréée CySEC (licence 444/24 du 29/04/2024), domaine approuvé www.fusionmarkets.com/eu [E1].
   - Le registre ne liste que **3 États pour la prestation transfrontalière : Italie, Pologne, Portugal** [E1]. Chypre est l'État d'origine de la licence.
   - Le site UE est **en 404 le 12/12/2026** [E2]. Le site global refuse notamment l'**Espagne** [S1][S10]. Le contrat UE exclut notamment la **Belgique** [E8].
   - **Non trouvé** : quelle entité ouvre le compte d'un résident UE hors IT/PL/PT/CY (France, Allemagne, etc.).
   - Pour les non-Australiens, le site global ne présente que les entités offshore VFSC (Vanuatu) et FSA (Seychelles) [S1][S16]. Leurs documents ne parlent ni de l'UE ni de l'ESMA.
2. **Levier** :
   - FSA/VFSC : 1:500 sur FX et or, 1:100 sur indices, 1:20 sur BTC/ETH [S1].
   - UE (KID, copie cache) : 1:30 FX, 1:20 indices et or, 1:2 crypto [E7].
   - ASIC retail : 1:30 / 1:20 / 1:2 [S2].
3. **Commissions, compte Zero** :
   - FX et métaux : **4.50 USD aller-retour par lot** (2.25 par côté) ; **4.05 EUR aller-retour** sur un compte en EUR [S1][S3].
   - Indices, énergies, crypto et actions US : **0 commission**, le coût est entièrement dans le spread [S1][S11].
   - Compte Classic : sans commission, spreads « from 0.9 pips », MT4/MT5 seulement [S4].
4. **Tailles de contrat** [S19] :
   - FX : 100 000.
   - XAUUSD : 100 oz ; XAGUSD : 5 000 oz ; XTIUSD : 1 000 barils.
   - NAS100, US500, US30, GER40, UK100 : **1** (1 lot = 1 unité de devise de cotation par point d'indice).
   - **JPN225 : 10** (1 lot = 10 JPY par point).
   - BTCUSD et ETHUSD : 1 (1 lot = 1 BTC ou 1 ETH).
5. **Heure serveur** : GMT+2, et GMT+3 pendant l'heure d'été américaine (clôture de New York) [S1][S6][S7].
   - Pauses quotidiennes en heure serveur : FX 23:59–00:02 ; or, argent, WTI, US500, NAS100, US30 et JPN225 23:59–01:00 ; GER40 23:00–03:15 ; UK100 23:00–03:00 [S1].
   - Crypto : 24/7, avec maintenance possible le dimanche, « usually between 10:00 and 12:00 server time » [S5].
6. **Exécution** : « Market Execution » sans requote, NDD/ECN [S6].
   - Serveurs à **Equinix NY4 (New York)** [S11] ; « Server location New York » [S3] ; 4–34 ms en moyenne selon un rapport interne d'octobre 2026 [S1].
   - Compte MT5 en mode **Hedging** [S11].
   - VPS MT5 sponsorisé, ou NYCServers, offert au-delà de 20 lots FX ou métaux sur 30 jours [S7][S12].
7. **Scalping : contradiction entre documents**. C'est le point critique.
   - La FAQ globale l'autorise sans durée minimale [S6].
   - Les CGV VFSC rangent « scalping » parmi les fautes possibles d'un « Default Event », laissé à la seule discrétion de Fusion [P2].
   - Le contrat UE définit le scalping comme des positions **fermées en moins de 5 minutes**. Il le classe en « Abusive Trading » et **interdit les robots sans accord écrit préalable** (clause 15.14), avec annulation possible des profits [E5][E8].
8. **Limites utiles pour un EA** :
   - 200 positions et ordres en attente au total [S5].
   - 100 lots maximum par ordre [S5].
   - Environ 5 lots disponibles au prix affiché sur les majeures FX [S5].
   - Trailing stop non exécuté côté serveur [S7].
   - Levier sur l'argent réduit le vendredi (HMR) [S1] ; levier hors FX limitable le vendredi 21:00–24:00 (GMT+3) et avant les annonces majeures [P3 §9.3].

---

## 2. Entités juridiques, entité pour un résident UE, levier

### 2.1 Entités

| Entité | Régulateur / n° | Clients visés | Source |
|---|---|---|---|
| Gleneagle Securities Pty Limited (t/a Fusion Markets) | VFSC Vanuatu, société n° 40256 | International | [S1] (pied de page), [S16], [P1] |
| Fusion Markets International Ltd | FSA Seychelles, licence SD096 | International | [S1], [S16], [P3] |
| FMGP Trading Group Pty Ltd | ASIC, AFSL 385620 | « Australian Clients Only » | [S1] |
| **Fusion Markets EU Ltd** | **CySEC, licence 444/24** (29/04/2024), HE 434563, Matrix Tower II, Limassol | Clients UE. Passeport transfrontalier : **Italy, Poland, Portugal** uniquement | [E1] |

Détails du registre CySEC [E1] :
- Services autorisés : réception-transmission et exécution d'ordres sur CFD (instrument 9).
- Domaine : www.fusionmarkets.com/eu.
- Courriel : help@fusionmarkets.com.cy.

### 2.2 Quelle entité pour un résident UE ?

- **Une entité régulée UE (ESMA) existe : OUI**, Fusion Markets EU Ltd, CySEC 444/24 [E1].
- Passeports déclarés : **Italie, Pologne, Portugal seulement** [E1]. Un résident français, allemand, etc. n'y figure pas comme couvert par la prestation transfrontalière.
- Site UE : https://fusionmarkets.com/eu, sa page Regulations et ses PDF répondent en **404** le 12/12/2026 [E2][E3]. Cause inconnue (retrait ou géo-restriction). L'inscription UE existe sur hub.fusionmarkets.com/eu/auth/sign-up [E9].
- La copie cache (non datée) de la page d'accueil UE affiche [E2] :
  - « Europe's low cost broker » ;
  - « €2 per side commission » à un endroit, « €2.03 per side commission » à un autre ;
  - plateforme MetaTrader 5 uniquement, « In built VPS », « Regulated by CySEC ».
- Pays exclus :
  - Site global : Afghanistan, Canada, Congo, Iran, Iraq, Japan, Myanmar, New Zealand, North Korea, Palestine, Russia, **Spain**, Somalia, Sudan, Syria, Ukraine, Yemen, US [S1][S10].
  - Contrat UE de mars 2025 : US, Australia, Israel, Japan, Canada, North Korea, **Belgium** [E8].
- Les documents FSA et VFSC [P1][P2][P3][P4] ne mentionnent ni l'UE ni l'ESMA.
- **Non trouvé sur une source officielle accessible** : quelle entité ouvre réellement le compte d'un résident UE d'un pays non passeporté.
  - TIERS : investingoal affirme « Residents of the EU open their account with Fusion Markets EU Ltd » [T11].
  - TIERS : fx-brokers.eu et forex.eu.com affirment à tort qu'il n'y a pas d'entité UE [T12].
  - TIERS : wikilix confirme CySEC 444/24 actif, avec passeports Italy, Poland, Portugal [T9].
- TIERS, audit tradingbusinessreview (16/11/2026) [T8] :
  - le contrat FSA contient un « [TO BE ADDED] » ;
  - l'adresse au registre FSA (Office 4C) diffère de celle publiée par Fusion (9A) ;
  - la JFSA (Japon) a émis un avertissement visant Gleneagle en avril 2025 (marque FXTRADING.com) ;
  - Fusion figure sur l'Alert List de la RBI (Inde).

### 2.3 Levier maximal par classe d'actifs

| Classe d'actifs | FSA & VFSC (international) [S1] | ASIC Retail (FMGP) [S2] | ASIC Pro [S2] | UE CySEC, retail (KID, cache) [E7][E8] |
|---|---|---|---|---|
| FX majeures | 1:500 | 1:30 | = FSA/VFSC | 1:30 (marge 3.33 %), « default 1:30 » en annexe 7.1 [E8] |
| FX mineures | 1:500 | 1:20 | = FSA/VFSC | non trouvé (maxima CySEC/ESMA selon l'annexe 7.1 [E8]) |
| FX exotiques (DKK, HKD) | 1:20 | non détaillé | - | non trouvé |
| Or | 1:500 (« Precious Metals ») | 1:20 | = FSA/VFSC | 1:20 (KID Commodities, exemple XAU/USD, marge 5 %) |
| Argent | 1:500 ; **50:1 le vendredi** à partir d'1 h avant la clôture (HMR) [S1] | 1:10 [S2] | - | non trouvé |
| Indices majeurs (AUS200, EUSTX50, FRA40, GER40, JPN225, NAS100, UK100, US30, US500) | 1:100 | 1:20 | = FSA/VFSC | 1:20 (KID Indices, marge 5 %) |
| Autres indices | 1:100 | 1:10 (USDX 1:5) | - | non trouvé |
| Énergie (hors XNGUSD) | 1:500 (XNGUSD 1:50) | 1:10 | - | non trouvé |
| Crypto majeures (BCHUSD, BTCUSD, ETHUSD, SOLUSD) | 1:20 | 1:2 | - | 1:2 (KID Crypto, marge 50 %, « 20/07/2025 ») |
| Autres crypto | 1:10 | 1:2 | - | 1:2 |
| Actions US | 1:20 | 1:5 | - | non trouvé |
| Appel de marge / stop out | 90 % / 20 % | 100 % / 50 % | 90 % / 20 % | KID Forex : liquidation sous 50 % de la marge initiale |

Remarques sur le levier :
- **Incohérence, calculateur [S19]** : BTCUSD et ETHUSD y sont à maxLeverage 10 (marge 10 %), alors que le tableau [S1] indique 1:20 pour les cryptos majeures.
- Le calculateur liste aussi des symboles suffixés « .r ». Leurs leviers correspondent au tableau ASIC Retail : FX 30, XAUUSD 20, indices 20, BTC/ETH 2, XAGUSD/XTIUSD 10. Leur usage exact n'est pas documenté.
- Paliers de levier selon les fonds propres (FAQ) [S5] : jusqu'à 1:500 entre 0 et 50k ; 1:300 de 50k à 100k ; 1:200 de 100k à 250k ; 1:150 de 250k à 500k ; 1:100 de 500k à 1M ; 1:50 au-delà de 1M.
- PDS VFSC [P1] : « The Leverage Rates … is set at the default being 1:100 … Clients can request to have the Leverage Rates increased up to 1:500 ».
- Stop out VFSC sur MT : « Margin Closeout Level being 20% » [P1], cohérent avec [S1].
- **Incohérence, contrat FSA §9.1 [P3]** : clôture possible sous 100 % de la marge requise et automatique à 50 % ou moins, alors que le site indique 90 %/20 %.
- FSA §9.3 [P3] : « On every Friday and between the hours of 21:00 till 24:00 (GMT+3) and occasionally before the release of major economic news, the Company may maintain a maximum leverage on remaining instruments other than FX for any new positions ».
- Protection contre le solde négatif (NBP) :
  - automatique pour les clients éligibles VFSC/FSA [S9][P4] ; pays exclus : Brazil, HK, Indonesia, Mongolia, PRC, Russia, Taiwan, Türkiye, UAE, Vietnam [S9] ;
  - contrat UE §23.4 [E8].

---

## 3. Types de comptes et commissions

### 3.1 Comptes

| Compte | Spread | Commission | Plateformes | Source |
|---|---|---|---|---|
| Zero | « From 0.0 pips » | « $2.25 per side ($4.50 round turn) » | MT5, MT4, TradingView, cTrader | [S3] |
| Classic | « From 0.9 pips » | « $0.00 (zero commission) », incluse dans le spread | MT5, MT4 uniquement | [S4] |
| Swap-free | - | Frais administratifs tous les 7 jours par position. Non disponible pour FX exotiques, crypto, actions US, matières premières agricoles et énergies | - | [S21] |
| Premium Program | - | Sur invitation, à partir de 100M+ de notionnel par mois ; remises « from 15.11% » | - | [S22] |

Autres points (compte Zero) :
- Pas de dépôt minimum ; micro-lots acceptés [S3].
- Sur MetaTrader, la commission est facturée par lot dans la devise du compte ; sur cTrader, elle est calculée sur le notionnel [S3].
- Les 250+ produits, actions US comprises, sont disponibles sur MT5 [S3].

### 3.2 Commissions du compte Zero par devise de compte

Barème « Commission rates per standard lot (1.0 in MT4 / MT5) » [S1] :

| Devise du compte | Forex & métaux (aller-retour par lot standard) | Par côté (calcul) | Indices, énergie, matières premières agricoles, crypto, actions US |
|---|---|---|---|
| USD | $4.50 | $2.25 (publié [S3]) | Free |
| **EUR** | **€4.05** | €2.025 | Free |
| GBP | £3.55 | £1.775 | Free |
| AUD | $4.50 | $2.25 | Free |
| CHF | Fr4.50 | - | Free |
| CAD 6.00 · SGD 6.20 · NZD 6.90 · HKD 35.30 · JPY ¥495 · THB 140 · NOK 50 · SEK 50 · CZK 100 · HUF 1600 · DKK 30 | aller-retour | - | Free |

Précisions :
- Métaux : « $2.25 per side » sur Zero pour tous les métaux [S15]. L'or est au même tarif [S8].
- FAQ [S5] : 2.25 USD par lot standard (4.50 aller-retour) ; mini-lot 0.45 USD ; micro-lot 0.04 USD.
- « $0 commission on Oil, Crypto, US share, and index CFDs » [S11].
- **Aucune exception par instrument trouvée** pour XAUUSD, XAGUSD, indices ou crypto, au-delà de ce barème.
- **Entité UE (copie cache, juillet 2026) [E6]** :
  - « Commission Zero : USD 4.5 for USD 100,000 transaction », calculée sur le notionnel ; exemple : 2 lots EURUSD = 9.9 USD ;
  - exemple FX : « Commission: EUR 2.03 per side per lot », levier 1:30 ;
  - exemple or : « USD 1 per side per lot » mais calcul « 2 x -EUR 3 ». Le document se contredit.

---

## 4. Spécifications par symbole

**Légende des colonnes**
- **Contrat** : taille de contrat. Champ `contractSize` du calculateur officiel [S19], recoupé avec les spécifications [S1] et le PDS [P1].
- **Pip** : champ `pipValue` du calculateur (taille d'un pip en prix). La FAQ indique « one pip is equal to 10 points » [S7].
- **Spread min / moy** : moyennes publiées pour la période du **12 au 16 octobre 2026**, compte Zero [S1]. Unité : pips pour le FX, les métaux et le pétrole ; devise de cotation pour les indices (« measured in the currency each index is quoted in ») et en USD pour la crypto [S1].
- **Horaires** : heure serveur [S1].
- **Lot min / pas** : PDS [P1]. FX : « minimum Lot size … 0.01 Lot (step 0.01 Lot(s)) » ; or : « 0.01 Lot (step 0.01 Lot) » ; crypto : « 0.01 Lot (step 0.01 Lot) ». Pour les indices, la FAQ dit seulement « may be as low as 0.01 lots, though this can vary » [S5].

| Symbole Fusion | Instrument | Contrat (1.00 lot) | Chiffres / pip | Lot min / pas | Spread min / moy (12–16/10/2026) | Horaires serveur ; pause quotidienne | Stops level |
|---|---|---|---|---|---|---|---|
| XAUUSD | Or | 100 oz [S19][S1][P1][S20] (« $100 / $1 USD movement ») | 2 / 0.10 | 0.01 / 0.01 [P1] | 0.50 / **0.78 pip** | Lun 01:00 – Ven 23:59 ; 23:59–01:00. FAQ or : « from 01:01 on Mondays » [S8] | non trouvé |
| XAGUSD | Argent | 5 000 oz [S19][S1] | 3 / 0.01 | 0.01 / 0.01 (PDS, métaux) | 0.50 / **2.57 pips** | Lun 01:00 – Ven 23:59 ; 23:59–01:00 | non trouvé |
| NAS100 | Nasdaq 100 (« US Tech 100 ») | **1** (USD par point) [S19] | 2 / 0.1 | non trouvé (« may be as low as 0.01 ») | 0.80 / **0.80 USD** | Lun 01:00 – Ven 23:59 ; 23:59–01:00 | non trouvé |
| US500 | S&P 500 | **1** (USD par point) | 2 / 0.1 | non trouvé | 0.30 / **0.32 USD** | Lun 01:00 – Ven 23:59 ; 23:59–01:00 | non trouvé |
| US30 | Dow (« Wall Street 30 ») | **1** (USD par point) | 2 / 0.1 | non trouvé | 1.20 / **1.74 USD** | Lun 01:00 – Ven 23:59 ; 23:59–01:00 | non trouvé |
| GER40 | DAX (« Germany 40 ») | **1** (EUR par point) | 2 / 0.1 | non trouvé | 0.80 / **1.29 EUR** | Lun 03:15 – Ven 23:00 ; 23:00–03:15 | non trouvé |
| UK100 | FTSE 100 | **1** (GBP par point) | 2 / 0.1 | non trouvé | 0.30 / **1.20 GBP** | Lun 03:00 – Ven 23:00 ; 23:00–03:00 | non trouvé |
| JPN225 (« JP225 » dans le tableau des spreads) | Nikkei 225 | **10** (JPY par point) [S19] | 2 / 0.1 | non trouvé | 6.00 / **6.00 JPY** | Lun 01:00 – Ven 23:59 ; 23:59–01:00 | non trouvé |
| BTCUSD (« BTC/USD » dans le tableau des spreads) | Bitcoin | **1 BTC** [S19] ; PDS : « 1 Lot of Bitcoin being equivalent to 1 Bitcoin contract » [P1] | 2 / 0.1 | 0.01 / 0.01 [P1] | 14.00 / **17.59 USD** | 24/7 [S1][S14] ; maintenance possible le dimanche 10:00–12:00 serveur [S5] | non trouvé |
| ETHUSD (« ETH/USD ») | Ether | **1 ETH** [S19] | 2 / 0.1 | 0.01 / 0.01 (PDS, crypto) | 2.41 / **2.70 USD** | 24/7 | non trouvé |
| EURUSD | - | 100 000 EUR [S19][S1][P1] | 5 / 0.0001 (10 USD par pip) | 0.01 / 0.01 [P1] | 0.00 / **0.03 pip** | Lun 00:02 – Ven 23:59 ; 23:59–00:02 | non trouvé |
| GBPUSD | - | 100 000 | 5 / 0.0001 | 0.01 / 0.01 | 0.00 / **0.06 pip** | idem FX | non trouvé |
| USDJPY | - | 100 000 (« ¥1,000 » par pip) | 3 / 0.01 | 0.01 / 0.01 | 0.00 / **0.06 pip** | idem FX | non trouvé |
| AUDUSD | - | 100 000 | 5 / 0.0001 | 0.01 / 0.01 | 0.00 / **0.02 pip** | idem FX | non trouvé |
| EURGBP | - | 100 000 | 5 / 0.0001 | 0.01 / 0.01 | 0.00 / **0.20 pip** | idem FX | non trouvé |
| USDCAD | - | 100 000 (« C$10 » par pip) | 5 / 0.0001 | 0.01 / 0.01 | 0.00 / **0.12 pip** | idem FX | non trouvé |
| XTIUSD | WTI (« Crude Oil ») | **1 000 barils** [S19][S1] (« $1,000 / $1 », mini $100, micro $10) | 3 / 0.01 | non trouvé (le PDS donne « minimum quantity … 100 barrels » [P1]) | 1.00 / **2.86 pips** | Lun 01:00 – Ven 23:59 ; 23:59–01:00 | non trouvé |
| (XBRUSD, pour info) | Brent | 1 000 barils [S19] | 3 / 0.01 | - | 1.00 / 3.31 pips | Lun 03:00 – Ven 23:59 ; 23:59–03:00 | non trouvé |

Notes :
- **Noms des symboles** :
  - Le calculateur [S19], le tableau des horaires [S1], l'image des dividendes [S17] et celle des jours fériés [S18] utilisent NAS100, US500, US30, GER40, UK100, **JPN225**, BTCUSD, ETHUSD, XTIUSD.
  - Seul le tableau des spreads affiche « JP225 », « BTC/USD » et « ETH/USD ».
  - Je n'ai pas eu accès au terminal MT5 : nom exact, suffixe éventuel, lot min, pas et stops level sont à confirmer dans la « Spécification » du Market Watch, comme le recommande la FAQ [S5].
- **Stops level** :
  - Seul le tableau des actions US publie « Stop/level 0 » (contrat 1.00, volume min 1.00, max 500) [S1].
  - Le PDS indique seulement que la plateforme « does not allow you to place limit orders at a specified price within a certain number of points of the current price », sans chiffre [P1].
- **Lot maximal** : « 100 lots on all asset classes, except for US Equities where the maximum is 500 lots » [S5].
- **Devises de cotation des indices** (image dividendes, 30/11/2026) [S17] : US30, NAS100, US500 en USD ; GER40 en EUR ; UK100 en GBP ; JPN225 en JPY. C'est cohérent avec le calculateur.
- **Spreads indicatifs** : l'outil de spreads utilise des données tierces pour le compte Zero, mises à jour toutes les heures, et « non garanti » [S13].

### 4.1 Coût d'un aller-retour par lot (calcul à partir des valeurs publiées)

Hypothèses :
- spread moyen du 12 au 16/10/2026 [S1] × taille de contrat [S19] × taille du pip [S19] ;
- commission d'un compte en USD [S1] ;
- slippage et swap non compris.

| Symbole | Coût du spread par lot (calcul) | Commission aller-retour | Total par lot (calcul) |
|---|---|---|---|
| EURUSD | 0.03 × $10 = $0.30 | $4.50 | **$4.80** |
| GBPUSD | 0.06 × $10 = $0.60 | $4.50 | $5.10 |
| AUDUSD | 0.02 × $10 = $0.20 | $4.50 | $4.70 |
| USDJPY | 0.06 × ¥1 000 = ¥60 | $4.50 | ¥60 + $4.50 |
| USDCAD | 0.12 × C$10 = C$1.20 | $4.50 | C$1.20 + $4.50 |
| EURGBP | 0.20 × £10 = £2.00 | $4.50 | £2.00 + $4.50 |
| XAUUSD | 0.78 pip × (0.10 × 100 oz) = $7.80 (soit 0.078 USD de prix) | $4.50 | **$12.30** |
| XAGUSD | 2.57 × (0.01 × 5 000) = $128.50 | $4.50 | $133.00 |
| XTIUSD | 2.86 × (0.01 × 1 000) = $28.60 | 0 | $28.60 |
| US500 | 0.32 × 1 = $0.32 | 0 | $0.32 |
| NAS100 | 0.80 × 1 = $0.80 | 0 | $0.80 |
| US30 | 1.74 × 1 = $1.74 | 0 | $1.74 |
| GER40 | 1.29 × 1 = €1.29 | 0 | €1.29 |
| UK100 | 1.20 × 1 = £1.20 | 0 | £1.20 |
| JPN225 | 6.00 × 10 = ¥60 | 0 | ¥60 |
| BTCUSD | 17.59 × 1 = $17.59 | 0 | $17.59 |
| ETHUSD | 2.70 × 1 = $2.70 | 0 | $2.70 |

Attention : avec un contrat de 1, **1 lot de NAS100 ne vaut que 1 USD par point**. Pour une exposition comparable au FX, un EA devra donc traiter beaucoup de lots, dans la limite de 100 lots par ordre [S5].

---

## 5. Heure serveur, sessions, jours fériés

- **Fuseau serveur MT5** : « Server time (GMT+2, or GMT+3 during US daylight saving) » [S1]. FAQ : « New York Close » (GMT+2 en heure standard US, GMT+3 en heure d'été US) [S6][S7].
- Bougies : graphiques « New York Close », 5 bougies journalières par semaine [S6].
- Serveurs : **FusionMarkets-Live** et **FusionMarkets-Demo**, réponse donnée pour un compte VFSC [S7].
- Le 12/12/2026 (heure d'hiver aux États-Unis), le serveur est donc en GMT+2.
- **Conversion vers l'heure de Paris (calcul, non publié par Fusion)** :
  - le serveur a 1 h d'avance sur Paris la plupart de l'année ;
  - il a **2 h d'avance** pendant les semaines où les États-Unis sont déjà ou encore à l'heure d'été et pas l'Europe (de mi-mars à fin mars, et de fin octobre à début novembre).

Horaires en heure serveur [S1] (le site les donne aussi en GMT, GMT+7, +8, +10 et +11) :

| Symboles | Ouverture – clôture hebdo | Pause quotidienne |
|---|---|---|
| Tout le Forex | Lundi 00:02 – Vendredi 23:59 | 23:59 – 00:02 |
| XAUUSD, XAGUSD, XTIUSD, NAS100, US500, US30, JPN225 | Lundi 01:00 – Vendredi 23:59 | 23:59 – 01:00 |
| GER40 | Lundi 03:15 – Vendredi 23:00 | 23:00 – 03:15 |
| UK100 | Lundi 03:00 – Vendredi 23:00 | 23:00 – 03:00 |
| XBRUSD | Lundi 03:00 – Vendredi 23:59 | 23:59 – 03:00 |
| BTC/USD, ETH/USD | 24/7 [S1][S14] | Pas de pause publiée ; maintenance possible le dimanche, « usually between 10:00 and 12:00 server time » [S5] |

Le même tableau en GMT, heure standard [S1] : FX du dimanche 22:02 au vendredi 21:59 ; or et indices US du dimanche 23:00 au vendredi 21:59 ; GER40 du lundi 00:15 au vendredi 21:00.

**Jours fériés de décembre 2026** (image en GMT+2, billet du 01/12/2026) [S18] :
- 24/12 : clôture anticipée à 20:15 pour US30, US500, NAS100, US2000 et JPN225 ; 20:45 pour XTIUSD et les métaux précieux ; 15:00 pour UK100 ; GER40 fermé.
- 25/12 et 01/01 : tout est fermé, FX compris.
- 28/12 : UK100 fermé.
- 31/12 : UK100 ferme à 15:00 ; GER40 et EUSTX50 fermés.
- La crypto n'apparaît pas dans ce tableau.

---

## 6. Exécution, plateforme, VPS, infrastructure

| Élément | Valeur | Source |
|---|---|---|
| Modèle | « We execute via Market Execution » (sans requote) ; non-dealing desk, ECN | [S6] |
| Entité UE | Exécution en agent STP (clause 15.1 du contrat UE) | [E5][E8] |
| Mode de compte MT5 | « Hedging » ; la couverture est autorisée | [S11][S5] |
| Localisation des serveurs | « Fusion Markets runs on Equinix NY4 servers in New York » ; « Server location: New York » | [S11][S3] |
| Vitesse d'exécution | 4–34 ms en moyenne, tous instruments (rapport interne d'octobre 2026) | [S1][S3] |
| VPS | Sponsored MT5 VPS, intégré à MT5 (MT5 uniquement, « powered by MetaQuotes »), ou NYCServers pour toutes les plateformes. Frais payés d'avance, remboursés ou annulés au-delà de 20 lots FX/métaux sur 30 jours. Le site UE (cache) mentionne « In built VPS » | [S7][S12][E2] |
| EA | « Automate trades with expert advisors (EAs) », « Full EA functionality with MQL5 » (site global). Contrat FSA §12.6 : EA « at the Client's own risk » ; compte suspendu possible si des plug-ins nuisent au bon fonctionnement des systèmes | [S11][P3] |
| Positions maximum | 200 positions ouvertes et ordres en attente au total sur MT4/MT5 | [S5] |
| Liquidité au prix affiché | Environ 5 lots sur les FX majeures | [S5] |
| Taille maximale par ordre | 100 lots (actions US : 500) | [S5] |
| Exposition nette maximale | 50 000 000 USD sur MT4 | [S5] |
| Trailing stop | Ne fonctionne pas côté serveur : le terminal doit rester ouvert | [S7] |
| Types d'ordres MT5 | Buy limit, sell limit, buy stop, sell stop, buy stop limit, sell stop limit | Extrait Exa de https://fusionmarkets.com/Trading/Products-and-accounts |
| FIX API | Seulement sur cTrader et TradingView | [S6] |
| Stops et gaps | Stop et stop loss exécutés au prochain prix disponible pendant les annonces et sur les gaps. TP/SL retirés si la stratégie est jugée abusive (« riskless profit ») | [P3 §8.10] |

---

## 7. Scalping, EA, actualités, couverture : ce que disent les textes

| Source | Texte (extrait) | Portée |
|---|---|---|
| FAQ globale [S6] | « Do you allow scalping? Yes, you can enter trades and exit them as quickly as you would like with no restrictions on hold time or where you set your stop loss or take profit. » | Autorisé, sans durée minimale |
| FAQ trading [S5] | Pas de limite de trades « regardless of the hold time … Except in cases of deliberately taking advantage of platform faults ». Arbitrage interdit (latence, swap, exploitation de l'environnement) ; arbitrage statistique accepté. Couverture autorisée | Arbitrage de latence interdit |
| CGV VFSC, déc. 2026 [P2], définition de « Default Event » | « …which in Fusion Market's sole discretion, are deemed as being: … c) wilful misconduct including: 1. commission churning; 2. sniping; … **5. scalping**; 6. arbitraging off-market pricing; … 11. use of excessive leverage … f) taking advantage of what Fusion Markets considers to be abnormal trading conditions … h) Market Manipulation … 2. placing Orders during periods of low liquidity or abnormal market conditions … 3. placing Orders shortly before sudden price movements… » | **Contredit la FAQ.** En cas de Default Event, §30.1 permet notamment de fermer des positions, refuser des ordres, suspendre le compte ou résilier |
| Contrat FSA, déc. 2026 [P3] | §13.3 abus de marché : « placing excessive or unusually large orders within a short timeframe ; placing orders during periods of low liquidity … ; placing orders shortly before sudden price movements… ». §13.2 : annulation possible des transactions abusives | Risque pour un EA très actif ou orienté actualités |
| Contrat UE, mars 2025 (lu en direct) [E8] et juillet 2026 (cache) [E5] | « "Scalping" shall mean the situation where the Client opens too many positions in CFDs at the same time and closes them for **less than five minutes** or buying at Bid price and selling at Ask price… ». « Abusive Trading » couvre notamment « pip-hunting, scalping, arbitrage … use of any robots, spiders or other automated data entry system … (unless the Client receives express written consent…) ». **§15.14 : « Use of any robots … is expressly prohibited, unless you receive express written consent by the Company prior to activating the robot. All Transactions must be completed manually by you. »** §27.1(o) : un soupçon d'Abusive Trading vaut Event of Default. §27.2 : annulation des positions (b) et « Cancel of profits gained through Abusive Trading » (g). §29(j) : pas de transaction « for the purposes of arbitrage, Scalping… » | **Un EA de scalping sous l'entité UE exige un accord écrit préalable, et les trades de moins de 5 minutes sont exposés à l'annulation** |
| Annonces économiques | Aucune interdiction explicite du trading d'annonces trouvée dans la FAQ. Restent le §9.3 FSA (levier hors FX limitable avant les annonces majeures), le §8.10 FSA et les clauses d'abus de marché ci-dessus | Prudence |
| Durée minimale de détention | FAQ globale : aucune [S6]. Contrat UE : moins de 5 minutes = « Scalping » abusif [E5][E8] | Contradiction selon l'entité |
| Couverture | Autorisée [S5] ; compte MT5 en Hedging [S11] | OK |

---

## 8. Swaps, rollover, crypto le week-end

- **Heure du rollover** : 17:00 heure de New York, soit 00:00 heure serveur [S5]. PDS VFSC : « Overnight means end of a Trading Day at 17:00 New York local time » [P1].
- **Triple swap** :
  - FX : le mercredi [S5] ; PDS : « tripled for positions held over the Wednesday to Thursday rollover period » pour le FX et les métaux [P1] ;
  - indices : le vendredi [S5] ; PDS : « tripled for positions held over the Friday to Saturday rollover period » [P1] ;
  - crypto : PDS : « The swap or rollover rate that is applied will be for positions held over the end of a Trading Day » [P1].
  - **Non trouvé** : si le swap crypto est facturé le samedi et le dimanche.
- **Crypto le week-end sur MT5** : oui, 24/7 [S1][S14]. La FAQ confirme le trading le week-end, avec maintenance possible le dimanche de 10:00 à 12:00 heure serveur [S5]. La crypto n'est pas disponible en swap-free [S21].
- **Entité UE (copie cache)** [E6] : rollover à 22:00 GMT. Le texte parle d'un « 2-day rollover on Tuesdays », alors que le tableau indique un triple swap le mercredi : le document se contredit.
- **Swap-free** : frais administratifs une fois tous les 7 jours par position. Montants « Admin fee per lot per 7 days / USD » [S21] : EURUSD 60, GBPUSD 20, USDJPY 120, AUDUSD 15, USDCAD 50, EURGBP 70, XAUUSD 500, XAGUSD 350, US500 10, NAS100 30, US30 50, GER40 25, UK100 15, JPN225 5.
- **Valeur courante des swaps par symbole** : non trouvée. Elle se lit dans la spécification MT5.

---

## 9. Mesures indépendantes des spreads et de l'exécution (TIERS)

| Source TIERS | Date | Mesure | Remarque |
|---|---|---|---|
| CompareForexBrokers [T1] | Barème lu le 27/09/2026 ; données du 27/08 au 25/09/2026 | EUR/USD : moyenne non pondérée de 515 moyennes horaires publiées par Fusion = **0.0268 pip**. Coût total $0.30 + $4.50 = **$4.80 par lot** | Recalcul à partir des données de Fusion, pas une mesure indépendante en direct |
| BrokerChooser [T2] | Page « December 2026 » | EURUSD 0.0 et GBPUSD 0.0 (moyenne des courtiers comparés : 0.6 et 1.2) ; **S&P 500 CFD 0.30** ; **Nasdaq-100 CFD 0.80**. « 0 pips is the average spread cost during peak trading hours » (EURUSD) ; « 0.3 points » (S&P 500). Spreads relevés « at similar times during the trading day » | Relevé ponctuel aux heures de pointe |
| BrokerChooser, page XAU/USD [T3] | - | Extrait de recherche : « the XAU/USD spread is 0.03 » | Unité non précisée, page illisible : **non exploitable** |
| CompareForexBrokers, FP Markets vs Fusion [T4] | 2026 | Spread brut moyen : EUR/USD 0.03, GBP/USD 0.06, AUD/USD 0.03. Compte Standard (Classic) : EUR/USD 0.83 | Extrait de recherche |
| CompareForexBrokers, méthodologie [T5] | 2026 | Compte Standard (lot de test ASIC) : Fusion 1.19 pip, soit $11.07 | Extrait de recherche |
| TheFXGeek [T6] | - | EUR/USD mesuré « 0.0 to 0.04 pips », soit $4.50 à $4.90 l'aller-retour | Extrait de recherche |
| Opes Advisors [T7] | - | EUR/USD sur Zero : environ 0.1 pip en séance de Londres, soit environ $5.20 l'aller-retour | Extrait de recherche |
| NYC Servers [T13] | Trustpilot 4.5 au 26/11/2026 | Serveur à New York ; VPS offert au-delà de 20 lots | Partenaire VPS de Fusion (non neutre) |

Bilan :
- Aucune mesure indépendante datée 2025-2026 trouvée pour les spreads de XAUUSD, XAGUSD, GER40, UK100, JPN225, XTIUSD, BTC ou ETH, ni pour le slippage ou la latence réels.
- La vitesse de 4–34 ms est un chiffre interne à Fusion [S1].
- Le site cite aussi une étude CompareForexBrokers sur la vitesse d'exécution « verified on 1 November 2026 », sans chiffre [S23].

---

## 10. Non trouvé, incohérences, limites

**Non trouvé** :
- Stops level (FX, métaux, indices, crypto, pétrole).
- Lot minimum et pas pour les indices et le pétrole.
- Nom MT5 exact et suffixes éventuels, à confirmer dans le terminal.
- Valeur des swaps.
- Facturation du swap crypto le week-end.
- Entité qui ouvre le compte d'un résident UE d'un pays non passeporté.
- Spreads actuels publiés par l'entité UE : la seule page en cache date de septembre 2023 [E4].

**Incohérences relevées** :
1. Scalping : autorisé par la FAQ [S6], « wilful misconduct » dans les CGV VFSC [P2], abusif sous 5 minutes et robots interdits sans accord écrit dans le contrat UE [E5][E8].
2. Appel de marge et stop out : 90 %/20 % sur le site [S1] et dans le PDS [P1], contre 100 %/50 % dans le contrat FSA §9.1 [P3].
3. Levier crypto : 1:20 sur le site [S1], contre maxLeverage 10 dans le calculateur [S19].
4. Japon 225 : « JP225 » dans le tableau des spreads, « JPN225 » partout ailleurs [S1][S17][S18][S19].
5. WTI : 1 lot = 1 000 barils, « $1,000 / $1 » [S1][S19]. La page UE en cache indique « $100/$1 » [E4], et le PDS parle d'une « minimum quantity … 100 barrels » [P1].
6. Documents UE (copie cache) [E6][E7] :
   - les métadonnées indiquent « Template… » et « AMF Global Ltd » ;
   - exemples de commission contradictoires (USD 1 contre EUR 3 par côté sur l'or ; EUR 2.03 par côté) ;
   - « 2-day rollover on Tuesdays » contre triple swap le mercredi.
7. PDS VFSC [P1] : levier par défaut 1:100, relevable à 1:500 sur demande, alors que le site annonce 1:500 [S1].

**Limites** :
- Pas d'accès à un terminal MT5 ni à un compte : aucune spécification n'a pu être lue directement dans MT5.
- Le site UE est en 404 en direct : son contenu ne vient que de copies cache non datées.
- Aucun contournement (géo-restriction, connexion) n'a été tenté.
