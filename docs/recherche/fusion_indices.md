# Fusion Markets — fiche des 14 indices CFD et règles pour le scalping

Relevé du **2026-12-18** par l'agent « fiche-broker » (projet ScalpIA). Chaque valeur vient d'une page ou d'un document réellement lu ce jour-là. La liste complète des URL, avec l'heure et le code HTTP, est à la fin (section 12).

Fichier de configuration associé : `labo/config/indices_fusion.json` (mêmes valeurs, mêmes sources).

**Comment lire cette fiche**

- **OFFICIEL** : lu sur le site du broker (site international `fusionmarkets.com`, site australien `/au`, site européen `/eu`), dans un document légal du broker, ou dans les données du calculateur officiel (page « Trading calculators »).
- **CALCUL** : chiffre déduit par l'agent à partir de valeurs officielles. La formule est donnée.
- **COMPARATIF** : lu sur un site tiers. Jamais utilisé pour remplir une valeur officielle.
- **null — à vérifier sur le compte** : valeur absente de toutes les pages lues. À lire dans MT5 : Market Watch, clic droit sur le symbole, « Spécification ».

## 1. L'essentiel

1. **Commission** : 0 sur les indices avec le compte Zero (OFFICIEL).
2. **Spreads** : les 14 spreads moyens donnés dans la demande sont exactement ceux du tableau officiel. **Aucun écart.** Ils sont exprimés dans la devise de cotation de chaque indice, mesurés du 12 au 16 octobre 2026, et ne sont pas garantis.
3. **Contrat** : d'après le calculateur officiel, 1 lot = 1 indice pour 13 indices, et 1 lot = 10 indices pour le Japon. Les prix ont 2 décimales.
4. **Lots** : 100 lots au maximum par ordre. Le lot minimum et le pas de lot ne sont pas publiés de façon ferme pour les indices.
5. **Levier** : 1:100 pour les entités VFSC et FSA (site international) ; 1:20 ou 1:10 pour un particulier ASIC ; 1:20 au plus pour l'entité européenne.
6. **Heure serveur** : GMT+2, ou GMT+3 pendant l'heure d'été américaine. Serveurs annoncés à New York, nommés `FusionMarkets-Live` et `FusionMarkets-Demo`.
7. **Swaps** : aucun tableau publié. Le calculateur officiel donne un montant par lot et par nuit. Triple swap le vendredi. Pas de financement si la position est ouverte et fermée le même jour (PDS de l'entité VFSC).
8. **Niveau de stops** : non publié.
9. **Scalping et robots** : la FAQ internationale dit oui. Les contrats VFSC et ASIC rangent pourtant le scalping parmi les fautes possibles. Le contrat européen interdit le scalping, et interdit les robots sans accord écrit préalable.
10. **Entité qui servirait un résident français** : non établie par les pages lues. C'est le premier point à vérifier sur le compte.
11. **Dividendes** : ajustement en espèces pour les positions tenues au détachement ; le long reçoit, le court paie. Le broker publie un tableau chaque semaine (section 4.6).
12. **Fêtes** : fermetures et clôtures avancées du 24 décembre 2026 au 1er janvier 2027 (section 8).

## 2. Vue d'ensemble des 14 indices

| Indice | Symbole | Devise | 1 lot = (indices) | Spread min | Spread moyen | Spread moyen / prix (points de base) | Swap long | Swap court | Levier VFSC/FSA | Levier ASIC particulier | Heures, heure serveur d'hiver (GMT+2) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| NAS100 | `NAS100` | USD | 1 | 0,80 | 0,80 | 0,29 | -4,53 | +1,19 | 1:100 | 1:20 | Monday 01:00 - Friday 23:59 |
| US500 | `US500` | USD | 1 | 0,30 | 0,32 | 0,44 | -1,20 | +0,31 | 1:100 | 1:20 | Monday 01:00 - Friday 23:59 |
| US30 | `US30` | USD | 1 | 1,20 | 1,74 | 0,35 | -8,15 | +2,14 | 1:100 | 1:20 | Monday 01:00 - Friday 23:59 |
| GER40 | `GER40` | EUR | 1 | 0,80 | 1,29 | 0,51 | -2,92 | -0,05 | 1:100 | 1:20 | Monday 02:15 - Friday 23:00 |
| UK100 | `UK100` | GBP | 1 | 0,30 | 1,20 | 1,12 | -1,79 | +0,49 | 1:100 | 1:20 | Monday 03:00 - Friday 23:00 |
| FRA40 | `FRA40` | EUR | 1 | 0,20 | 1,05 | 1,29 | -0,93 | -0,02 | 1:100 | 1:20 | Monday 09:00 - Friday 23:00 |
| EUSTX50 | `EUSTX50` | EUR | 1 | 0,40 | 1,43 | 2,34 | -0,70 | -0,01 | 1:100 | 1:20 | Monday 02:15 - Friday 23:00 |
| AUS200 | `AUS200` | AUD | 1 | 1,00 | 1,00 | 1,13 | -1,63 | +0,54 | 1:100 | 1:20 | Monday 00:50 - Friday 23:00 |
| JP225 | `JPN225` | JPY | 10 | 6,00 | 6,00 | 0,98 | -48,62 | -22,78 | 1:100 | 1:20 | Monday 01:00 - Friday 23:59 |
| HK50 | `HK50` | HKD | 1 | 4,20 | 4,23 | 1,92 | -3,05 | +0,39 | 1:100 | 1:10 | Monday 03:15 - 21:00 Friday |
| NETH25 | `NETH25` | EUR | 1 | 0,02 | 0,16 | 1,41 | -0,13 | 0,00 | 1:100 | 1:10 | 09:00 - 23:00 |
| CA60 | `CA60` | CAD | 1 | 0,20 | 0,52 | 2,52 | -0,26 | +0,01 | 1:100 | 1:10 | Monday 09:00 - Friday 23:30 |
| E35 | `E35` | EUR | 1 | 4,00 | 7,74 | 4,06 | -2,18 | -0,04 | 1:100 | 1:10 | Monday 09:00 - Friday 21:00 |
| CHINAH | `CHINAH` | HKD | 1 | 0,80 | 2,00 | 2,65 | -1,04 | +0,13 | 1:100 | 1:10 | Monday 03:15 - 21:00 Friday |

Spreads en points d'indice (devise de cotation). Swaps dans la devise de cotation, par lot et par nuit, relevés le 2026-12-18 dans le calculateur officiel. Lot minimum, pas de lot et niveau de stops : null pour les 14 indices.

La colonne « Spread moyen / prix » est un CALCUL : spread moyen annoncé divisé par le prix de référence du calculateur du 2026-12-18, multiplié par 10 000 (1 point de base = 0,01 % du prix). Elle sert seulement à comparer les indices entre eux : plus le chiffre est petit, moins le spread annoncé pèse par rapport au prix.

## 3. Un tableau par indice

Codes des sources utilisés dans les tableaux :

- [I] page Indices : https://fusionmarkets.com/Trading/Equity-Indices-CFD
- [TC] page Trading conditions (onglets spreads, commissions, levier, horaires) : https://fusionmarkets.com/Trading/Trading-conditions
- [CALC] calculateur officiel : https://fusionmarkets.com/Trading/Trading-calculators et ses données https://fusionmarkets.com/api/fm-api/trading-calculators/symbol (plus les adresses `.../swaps` et `.../pip-value` listées en section 12)
- [FAQ-T] FAQ trading : https://fusionmarkets.com/faq/trading-questions
- [FAQ-MT] FAQ MT4/MT5 : https://fusionmarkets.com/faq/mt4-mt5-questions
- [FAQ-G] FAQ générale : https://fusionmarkets.com/faq/general-information
- [DIV] dividendes des indices : https://fusionmarkets.com/posts/weekly-index-dividends (tableau en image : https://dtokjwo2y5tee.cloudfront.net/Dec_14_FM_Divi_2ed488cca6.png)
- [AU] conditions du site australien : https://fusionmarkets.com/au/Trading/Trading-conditions
- [UE-TC] conditions du site européen : https://fusionmarkets.com/eu/Trading/Trading-conditions
- [KID] document d'informations clés européen, CFD sur indices : https://fusionmarkets.com/eu/samples/_production_cysec/assets/Key_Information_Document-Indices_CFD_July_2026.pdf
- [PDS] Product Disclosure Statement de l'entité VFSC : https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf
- [FETES] horaires des fêtes : https://fusionmarkets.com/posts/upcoming-holidays (tableau en image : https://dtokjwo2y5tee.cloudfront.net/December_2026_FM_HH_1caa98ab04.png)
- [COMP] comparatif tiers : https://investingoal.com/broker/fusion-markets

### 3.1 NAS100 — US Tech 100 / Nasdaq 100

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `NAS100` (le calculateur officiel liste aussi `NAS100.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | USD | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 USD par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 USD pour un mouvement de 0,01 ; 0,10 USD pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 01:00 - Friday 23:59 | OFFICIEL [UE-TC], contrôlé avec [TC] ; identique en hiver et en été |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:59 - 01:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 01:00 - Friday 23:59 / Daily 23:59 - 01:00 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Sunday 23:00 - Friday 21:59 / Daily 21:59 - 23:00 | OFFICIEL [TC] |
| Swap long / swap court | -4,53 / +1,19 USD par lot et par nuit (relevé du 2026-12-18, prix 27597,57, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -5,91 % / +1,55 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 14/12 : 0,721 ; 15/12 : 1,297 ; 18/12 : 1,209 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,80 / 0,80 point d'indice (USD), soit 80 / 80 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 0,80 USD (ouverture + fermeture) ; spread moyen = 0,29 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 27601,69 / 27602,49, écart 0,80 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 20:15 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : horaire normal (case vide) ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.2 US500 — US 500 / S&P 500

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `US500` (le calculateur officiel liste aussi `US500.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | USD | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 USD par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 USD pour un mouvement de 0,01 ; 0,10 USD pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 01:00 - Friday 23:59 | OFFICIEL [UE-TC], contrôlé avec [TC] ; identique en hiver et en été |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:59 - 01:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 01:00 - Friday 23:59 / Daily 23:59 - 01:00 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Sunday 23:00 - Friday 21:59 / Daily 21:59 - 23:00 | OFFICIEL [TC] |
| Swap long / swap court | -1,20 / +0,31 USD par lot et par nuit (relevé du 2026-12-18, prix 7279,74, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -5,93 % / +1,53 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 14/12 : 0,239 ; 15/12 : 0,794 ; 16/12 : 0,486 ; 17/12 : 0,093 ; 18/12 : 0,213 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,30 / 0,32 point d'indice (USD), soit 30 / 32 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 0,32 USD (ouverture + fermeture) ; spread moyen = 0,44 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 7276,49 / 7276,79, écart 0,30 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 20:15 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : horaire normal (case vide) ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.3 US30 — Wall Street 30 / Dow Jones

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `US30` (le calculateur officiel liste aussi `US30.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | USD | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 USD par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 USD pour un mouvement de 0,01 ; 0,10 USD pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 01:00 - Friday 23:59 | OFFICIEL [UE-TC], contrôlé avec [TC] ; identique en hiver et en été |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:59 - 01:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 01:00 - Friday 23:59 / Daily 23:59 - 01:00 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Sunday 23:00 - Friday 21:59 / Daily 21:59 - 23:00 | OFFICIEL [TC] |
| Swap long / swap court | -8,15 / +2,14 USD par lot et par nuit (relevé du 2026-12-18, prix 49645,19, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -5,91 % / +1,55 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 15/12 : 5,23 ; 16/12 : 5,944 ; 17/12 : 2,615 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 1,20 / 1,74 point d'indice (USD), soit 120 / 174 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 1,74 USD (ouverture + fermeture) ; spread moyen = 0,35 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 49609,19 / 49610,39, écart 1,20 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 20:15 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : horaire normal (case vide) ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.4 GER40 — Germany 40 / DAX 40

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `GER40` (le calculateur officiel liste aussi `GER40.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | EUR (taux du calculateur le 2026-12-18 : 1 USD = 0,93649 EUR) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 EUR par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 EUR pour un mouvement de 0,01 ; 0,10 EUR pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 02:15 - Friday 23:00 | OFFICIEL [UE-TC], contrôlé avec [TC] ; le tableau « Server time » du site international donne l'horaire d'été ; l'horaire d'hiver ci-dessus vient du site /eu et du tableau GMT + 2 h |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:00 - 02:15 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 03:15 - Friday 23:00 / Daily 23:00 - 03:15 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Monday 00:15 - Friday 21:00 / Daily 21:00 - 00:15 | OFFICIEL [TC] |
| Swap long / swap court | -2,92 / -0,05 EUR par lot et par nuit (relevé du 2026-12-18, prix 25465,65, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -4,13 % / -0,07 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026 : « N/A » sur les cinq jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,80 / 1,29 point d'indice (EUR), soit 80 / 129 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 1,29 EUR (ouverture + fermeture), soit environ 1,38 USD ; spread moyen = 0,51 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 25461,65 / 25462,45, écart 0,80 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Closed ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : Closed ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.5 UK100 — UK 100 / FTSE 100

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `UK100` (le calculateur officiel liste aussi `UK100.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | GBP (taux du calculateur le 2026-12-18 : 1 USD = 0,78265 GBP) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 GBP par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 GBP pour un mouvement de 0,01 ; 0,10 GBP pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 03:00 - Friday 23:00 | OFFICIEL [UE-TC], contrôlé avec [TC] ; identique en hiver et en été |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:00 - 03:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 03:00 - Friday 23:00 / Daily 23:00 - 03:00 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Monday 01:00 - Friday 21:00 / Daily 21:00 - 01:00 | OFFICIEL [TC] |
| Swap long / swap court | -1,79 / +0,49 GBP par lot et par nuit (relevé du 2026-12-18, prix 10696,02, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -6,02 % / +1,65 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 17/12 : 0,957 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,30 / 1,20 point d'indice (GBP), soit 30 / 120 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 1,20 GBP (ouverture + fermeture), soit environ 1,53 USD ; spread moyen = 1,12 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 10692,02 / 10693,32, écart 1,30 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 15:00 ; 25/12 : Closed ; 28/12 : Closed ; 31/12 : Early Close 15:00 ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.6 FRA40 — France 40 / CAC 40

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `FRA40` (le calculateur officiel liste aussi `FRA40.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | EUR (taux du calculateur le 2026-12-18 : 1 USD = 0,93649 EUR) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 EUR par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 EUR pour un mouvement de 0,01 ; 0,10 EUR pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 09:00 - Friday 23:00 | OFFICIEL [UE-TC], contrôlé avec [TC] ; identique en hiver et en été |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:00 - 09:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 09:00 - Friday 23:00 / Daily 23:00 - 09:00 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Monday 07:00 - Friday 21:00 / Daily 21:00 - 07:00 | OFFICIEL [TC] |
| Swap long / swap court | -0,93 / -0,02 EUR par lot et par nuit (relevé du 2026-12-18, prix 8140,19, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -4,11 % / -0,09 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 14/12 : 0,24 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,20 / 1,05 point d'indice (EUR), soit 20 / 105 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 1,05 EUR (ouverture + fermeture), soit environ 1,12 USD ; spread moyen = 1,29 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 8137,69 / 8138,89, écart 1,20 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 15:00 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : Early Close 15:00 ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.7 EUSTX50 — Euro Stoxx 50 / Euro Stoxx 50

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `EUSTX50` (le calculateur officiel liste aussi `EUSTX50.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | EUR (taux du calculateur le 2026-12-18 : 1 USD = 0,93649 EUR) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 EUR par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 EUR pour un mouvement de 0,01 ; 0,10 EUR pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 02:15 - Friday 23:00 | OFFICIEL [UE-TC], contrôlé avec [TC] ; le tableau « Server time » du site international donne l'horaire d'été ; l'horaire d'hiver ci-dessus vient du site /eu et du tableau GMT + 2 h |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:00 - 02:15 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 03:15 - Friday 23:00 / Daily 23:00 - 03:15 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Monday 00:15 - Friday 21:00 / Daily 21:00 - 00:15 | OFFICIEL [TC] |
| Swap long / swap court | -0,70 / -0,01 EUR par lot et par nuit (relevé du 2026-12-18, prix 6119,22, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -4,12 % / -0,06 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026 : 0 sur les cinq jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,40 / 1,43 point d'indice (EUR), soit 40 / 143 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 1,43 EUR (ouverture + fermeture), soit environ 1,53 USD ; spread moyen = 2,34 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 6116,22 / 6117,62, écart 1,40 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Closed ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : Closed ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.8 AUS200 — Australia 200 / ASX 200

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `AUS200` (le calculateur officiel liste aussi `AUS200.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | AUD (taux du calculateur le 2026-12-18 : 1 USD = 1,54645 AUD) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 AUD par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 AUD pour un mouvement de 0,01 ; 0,10 AUD pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 00:50 - Friday 23:00 | OFFICIEL [UE-TC], contrôlé avec [TC] ; le tableau « Server time » du site international donne l'horaire d'été ; l'horaire d'hiver ci-dessus vient du site /eu et du tableau GMT + 2 h |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:00 - 00:50 and 07:30 - 08:10 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 02:50 - Friday 23:59 / Daily 23:59 - 02:50 and 09:30 - 10:10 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Sunday 22:50 - Friday 21:00 / Daily 21:00 - 22:50 and 05:30 - 06:10 | OFFICIEL [TC] |
| Swap long / swap court | -1,63 / +0,54 AUD par lot et par nuit (relevé du 2026-12-18, prix 8852,40, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -6,63 % / +2,20 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 16/12 : 0,415145 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 1,00 / 1,00 point d'indice (AUD), soit 100 / 100 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 1,00 AUD (ouverture + fermeture), soit environ 0,65 USD ; spread moyen = 1,13 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 8847,50 / 8848,50, écart 1,00 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 05:30 ; 25/12 : Closed ; 28/12 : Closed ; 31/12 : Early Close 05:30 ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.9 JP225 — Japan 225 / Nikkei 225

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `JPN225` dans le calculateur officiel, les horaires, les dividendes, le levier ASIC, les fêtes et le site /eu ; `JP225` dans le tableau des spreads. Nom exact et suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | JPY (taux du calculateur le 2026-12-18 : 1 USD = 161,689 JPY) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 10 indices, soit 10 JPY par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 10 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,10 JPY pour un mouvement de 0,01 ; 1,00 JPY pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:20 (marge 5 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 01:00 - Friday 23:59 | OFFICIEL [UE-TC], contrôlé avec [TC] ; identique en hiver et en été |
| Pause — heure serveur d'hiver (GMT+2) | Daily 23:59 - 01:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 01:00 - Friday 23:59 / Daily 23:59 - 01:00 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Sunday 23:00 - Friday 21:59 / Daily 21:59 - 23:00 | OFFICIEL [TC] |
| Swap long / swap court | -48,62 / -22,78 JPY par lot et par nuit (relevé du 2026-12-18, prix 61195,18, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -2,86 % / -1,34 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026 : 0 sur les cinq jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 6,00 / 6,00 point d'indice (JPY), soit 600 / 600 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 60,00 JPY (ouverture + fermeture), soit environ 0,37 USD ; spread moyen = 0,98 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 61170,18 / 61176,18, écart 6,00 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 20:15 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : horaire normal (case vide) ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.10 HK50 — Hong Kong 50 / Hang Seng

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `HK50` (le calculateur officiel liste aussi `HK50.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | HKD (taux du calculateur le 2026-12-18 : 1 USD = 7,8336 HKD) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 HKD par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 HKD pour un mouvement de 0,01 ; 0,10 HKD pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:10 (marge 10 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale. Le KID ne distingue pas les indices ; la variante `HK50.r` du calculateur affiche 10 % (1:10) : à vérifier sur le compte | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 03:15 - 21:00 Friday | OFFICIEL [UE-TC], contrôlé avec [TC] ; le tableau « Server time » du site international donne l'horaire d'été ; l'horaire d'hiver ci-dessus vient du site /eu et du tableau GMT + 2 h |
| Pause — heure serveur d'hiver (GMT+2) | Daily 06:00 - 08:00, 10:30 - 11:15, 21:00 - 03:15 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 04:15 - 22:00 Friday / Daily 07:00 - 08:00, 11:30 - 12:15, 22:00 - 04:15 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Monday 01:15 - Friday 19:00 / Daily 04:00 - 06:00, 08:30 - 09:15, 19:00 - 01:15 | OFFICIEL [TC] |
| Swap long / swap court | -3,05 / +0,39 HKD par lot et par nuit (relevé du 2026-12-18, prix 22086,10, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -4,97 % / +0,64 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 16/12 : 0,987 ; 17/12 : 6,814 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 4,20 / 4,23 point d'indice (HKD), soit 420 / 423 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 4,23 HKD (ouverture + fermeture), soit environ 0,54 USD ; spread moyen = 1,92 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 22073,10 / 22077,30, écart 4,20 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 06:00 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : Early Close 06:00 ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.11 NETH25 — Netherlands 25 / AEX

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `NETH25` (le calculateur officiel liste aussi `NETH25.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | EUR (taux du calculateur le 2026-12-18 : 1 USD = 0,93649 EUR) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 EUR par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 EUR pour un mouvement de 0,01 ; 0,10 EUR pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:10 (marge 10 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale. Le KID ne distingue pas les indices ; la variante `NETH25.r` du calculateur affiche 10 % (1:10) : à vérifier sur le compte | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | 09:00 - 23:00 | OFFICIEL [UE-TC], contrôlé avec [TC] ; identique en hiver et en été |
| Pause — heure serveur d'hiver (GMT+2) | 23:00 - 09:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | 09:00 - 23:00 / 23:00 - 09:00 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | 07:00 - 21:00 / 21:00 - 07:00 | OFFICIEL [TC] |
| Swap long / swap court | -0,13 / 0,00 EUR par lot et par nuit (relevé du 2026-12-18, prix 1134,71, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -4,12 % / 0,00 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026 : 0 sur les cinq jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,02 / 0,16 point d'indice (EUR), soit 2 / 16 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 0,16 EUR (ouverture + fermeture), soit environ 0,17 USD ; spread moyen = 1,41 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 1134,26 / 1134,43, écart 0,17 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 15:00 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : Early Close 15:00 ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.12 CA60 — Canada 60 / TSX 60

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `CA60` (le calculateur officiel liste aussi `CA60.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | CAD (taux du calculateur le 2026-12-18 : 1 USD = 1,44294 CAD) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 CAD par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 CAD pour un mouvement de 0,01 ; 0,10 CAD pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:10 (marge 10 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale. Le KID ne distingue pas les indices ; la variante `CA60.r` du calculateur affiche 10 % (1:10) : à vérifier sur le compte | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 09:00 - Friday 23:30 | OFFICIEL [UE-TC], contrôlé avec [TC] ; identique en hiver et en été |
| Pause — heure serveur d'hiver (GMT+2) | Daily 16:15 - 16:30 and 23:30 - 09:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 09:00 - Friday 23:30 / Daily 16:15 - 16:30 and 23:30 - 09:00 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Monday 07:00 - Friday 21:30 / Daily 14:15 - 14:30 and 21:30 - 07:00 | OFFICIEL [TC] |
| Swap long / swap court | -0,26 / +0,01 CAD par lot et par nuit (relevé du 2026-12-18, prix 2065,01, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -4,53 % / +0,17 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 15/12 : 1,443 ; 16/12 : 0,138 ; 17/12 : 0,133 ; 18/12 : 0,016 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,20 / 0,52 point d'indice (CAD), soit 20 / 52 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 0,52 CAD (ouverture + fermeture), soit environ 0,36 USD ; spread moyen = 2,52 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 2062,41 / 2062,81, écart 0,40 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 20:00 ; 25/12 : Closed ; 28/12 : Closed ; 31/12 : horaire normal (case vide) ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.13 E35 — Spain 35 / IBEX 35

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `E35` (le calculateur officiel liste aussi `E35.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | EUR (taux du calculateur le 2026-12-18 : 1 USD = 0,93649 EUR) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 EUR par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 EUR pour un mouvement de 0,01 ; 0,10 EUR pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:10 (marge 10 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale. Le KID ne distingue pas les indices ; la variante `E35.r` du calculateur affiche 10 % (1:10) : à vérifier sur le compte | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 09:00 - Friday 21:00 | OFFICIEL [UE-TC], contrôlé avec [TC] ; le tableau « Server time » du site international donne l'horaire d'été ; l'horaire d'hiver ci-dessus vient du site /eu et du tableau GMT + 2 h |
| Pause — heure serveur d'hiver (GMT+2) | Daily 21:01 - 09:00 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 10:00 - Friday 22:00 / Daily 22:01 - 09:59 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Monday 07:00 - Friday 19:00 / Daily 19:01 - 07:00 | OFFICIEL [TC] |
| Swap long / swap court | -2,18 / -0,04 EUR par lot et par nuit (relevé du 2026-12-18, prix 19041,40, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -4,12 % / -0,08 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 14/12 : 2,064 ; 15/12 : 2,601 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 4,00 / 7,74 point d'indice (EUR), soit 400 / 774 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 7,74 EUR (ouverture + fermeture), soit environ 8,26 USD ; spread moyen = 4,06 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 19034,40 / 19041,40, écart 7,00 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 15:00 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : Early Close 15:00 ; 01/01 : Closed | OFFICIEL [FETES] |

### 3.14 CHINAH — China H Shares / HSCEI

| Champ | Valeur | Statut et source |
|---|---|---|
| Symbole MT5 | `CHINAH` (le calculateur officiel liste aussi `CHINAH.r`, variante à levier réduit). Suffixe éventuel : à vérifier sur le compte | OFFICIEL [I] [TC] [CALC] |
| Devise de cotation | HKD (taux du calculateur le 2026-12-18 : 1 USD = 7,8336 HKD) | OFFICIEL [CALC] [DIV] |
| Taille de contrat | 1 lot = 1 indice, soit 1 HKD par point d'indice entier | OFFICIEL [CALC] (« Contract Size: 1 lot = 1 ») — à confirmer sur le compte |
| Décimales et point | 2 décimales, donc point = 0,01 | CALCUL à partir de « digits » [CALC] |
| Valeur du tick pour 1 lot | 0,01 HKD pour un mouvement de 0,01 ; 0,10 HKD pour 0,1 point d'indice | CALCUL (point × contrat) ; la valeur pour 0,1 point est OFFICIELLE (« pip value » du calculateur) [CALC] |
| Lot minimum | **null — à vérifier sur le compte** | FAQ : « may be as low as 0.01 lots, though this can vary » [FAQ-T] ; COMPARATIF : 0,1 lot [COMP] |
| Pas de lot | **null — à vérifier sur le compte** | non publié pour les indices |
| Lot maximum | 100 lots par ordre | OFFICIEL [FAQ-T] |
| Levier — VFSC et FSA (site international) | 1:100 (marge 1 %), appel de marge 90 %, stop out 20 % | OFFICIEL [TC] [FAQ-MT] [CALC] |
| Levier — ASIC (Australie) | particulier 1:10 (marge 10 %), appel de marge 100 %, stop out 50 % ; professionnel 1:100, 90 % / 20 % | OFFICIEL [AU] |
| Levier — entité européenne (CySEC) | 1:20 au maximum (marge initiale 5 %), clôture au plus tard à 50 % de la marge initiale. Le KID ne distingue pas les indices ; la variante `CHINAH.r` du calculateur affiche 10 % (1:10) : à vérifier sur le compte | OFFICIEL [KID] |
| Heures — heure serveur d'hiver (GMT+2) | Monday 03:15 - 21:00 Friday | OFFICIEL [UE-TC], contrôlé avec [TC] ; le tableau « Server time » du site international donne l'horaire d'été ; l'horaire d'hiver ci-dessus vient du site /eu et du tableau GMT + 2 h |
| Pause — heure serveur d'hiver (GMT+2) | Daily 06:00 - 08:00, 10:30 - 11:15, 21:00 - 03:15 | OFFICIEL [UE-TC] |
| Heures / pause — heure serveur d'été (GMT+3) | Monday 04:15 - 22:00 Friday / Daily 07:00 - 08:00, 11:30 - 12:15, 22:00 - 04:15 | OFFICIEL [UE-TC] [TC] |
| Heures / pause — tableau GMT (hiver) | Monday 01:15 - Friday 19:00 / Daily 04:00 - 06:00, 08:30 - 09:15, 19:00 - 01:15 | OFFICIEL [TC] |
| Swap long / swap court | -1,04 / +0,13 HKD par lot et par nuit (relevé du 2026-12-18, prix 7535,72, type « Interest ») | OFFICIEL [CALC] — change chaque jour, à vérifier sur le compte |
| Ordre de grandeur annuel du swap | -4,97 % / +0,62 % du notionnel | CALCUL (swap × 360 / (prix × contrat)) |
| Jour du triple swap | vendredi (rollover de 17:00 New York = 00:00 heure serveur) | OFFICIEL [FAQ-T] [PDS] |
| Dividendes | ajustement en espèces ; le long reçoit, le court paie ; montants publiés chaque semaine en points d'indice ; tableau de la semaine du 14/12/2026, en points d'indice : 17/12 : 3,583 ; 0 les autres jours | OFFICIEL [DIV] |
| Niveau de stops (distance minimale) | **null — à vérifier sur le compte** | non publié ; la FAQ annonce « no restrictions on ... where you set your stop loss or take profit » [FAQ-G] |
| Type d'exécution | Market Execution (sans requote d'après la FAQ) ; le broker est contrepartie | OFFICIEL [FAQ-G] [PDS] |
| Spread minimum / moyen annoncés | 0,80 / 2,00 point d'indice (HKD), soit 80 / 200 points MT5 de 0,01 | OFFICIEL [I] [TC] — écart avec la demande : aucun |
| Coût du spread moyen pour 1 lot | 2,00 HKD (ouverture + fermeture), soit environ 0,26 USD ; spread moyen = 2,65 point(s) de base du prix | CALCUL (spread moyen × contrat ; conversion au taux du calculateur ; spread moyen / prix de référence × 10 000) |
| Instantané achat/vente du calculateur | 7529,72 / 7531,52, écart 1,80 (le 2026-12-18 à 15:58 UTC) | OFFICIEL [CALC] — relevé ponctuel |
| Commission (compte Zero) | 0 (« Free ») | OFFICIEL [TC] [I] |
| Fêtes de décembre 2026 (heure serveur GMT+2) | 24/12 : Early Close 06:00 ; 25/12 : Closed ; 28/12 : horaire normal (case vide) ; 31/12 : Early Close 06:00 ; 01/01 : Closed | OFFICIEL [FETES] |

## 4. Règles communes aux 14 indices

### 4.1 Commission et compte Zero

- OFFICIEL — onglet « Commission rates on Zero », colonne « Indices, Energy & Soft Commodities, Cryptocurrency, US Shares » : **« Free »** pour toutes les devises de compte. Source : https://fusionmarkets.com/Trading/Trading-conditions
- OFFICIEL — « Pay $0 in commissions to trade any of the indices on Fusion Markets » ; « Fusion Markets charges $0 commission on index CFD trades. » Source : https://fusionmarkets.com/Trading/Equity-Indices-CFD
- OFFICIEL — « $0 commission on Oil, Crypto, US share, and index CFDs ». Source : https://fusionmarkets.com/Platforms/Metatrader-5
- OFFICIEL — la commission du compte Zero (« $2.25 per side ($4.50 round turn) ») concerne le Forex et les métaux. Source : https://fusionmarkets.com/Trading/Zero-Trading-Account
- OFFICIEL — entité européenne : le KID indices écrit seulement « Commission: Applicable in certain types of accounts. » sans chiffre. Source : https://fusionmarkets.com/eu/samples/_production_cysec/assets/Key_Information_Document-Indices_CFD_July_2026.pdf
- OFFICIEL — entité européenne : le tableau des commissions du compte Zero ne parle que du Forex et des métaux précieux (« Trade 1 Standard Lot (Volume 1.0 on MT4) of Forex & Precious Metals, you will pay » un montant aller-retour). Source : https://fusionmarkets.com/eu/Trading/Trading-conditions
- OFFICIEL — entité européenne : « Along with Forex, Indices and Commodities, we charge €0 commissions on Crypto CFD trades ». La phrase est ambiguë. Source : https://fusionmarkets.com/eu/About-us/Why-fusion
- Aucune phrase lue ne dit en toutes lettres « 0 commission sur les indices » pour l'entité européenne : à vérifier sur le compte si le compte est européen.

### 4.2 Spreads

- OFFICIEL — « The spreads in the table above are measured in the currency each index is quoted in ». Source : https://fusionmarkets.com/Trading/Equity-Indices-CFD
- OFFICIEL — « **Average Spreads from 12th to 16th of October 2026. The above table is measured in pips with the exception of Indices, US Stocks and Cryptocurrencies. » Source : https://fusionmarkets.com/Trading/Trading-conditions
- OFFICIEL — « the spreads listed on our product list are for the ZERO account ». Source : https://fusionmarkets.com/faq/trading-questions
- OFFICIEL — outil de spreads en direct : données d'un tiers pour le compte Zero, mises à jour chaque heure, en GMT ; « The figures are indicative and are not guaranteed executable prices. » Source : https://fusionmarkets.com/Trading/Forex-cfd-spreads
- La page européenne affiche une note plus ancienne (« Average Spreads from 11th to 15th September 2023 ») avec les mêmes valeurs pour les indices dans sa feuille de données.

### 4.3 Lots

- OFFICIEL — « For indices and other products, the minimum trade size may be as low as 0.01 lots, though this can vary. » Source : https://fusionmarkets.com/faq/trading-questions
- OFFICIEL — tableau du compte Zero : « Micro lot trading » : « Yes », sans préciser les produits concernés. Source : https://fusionmarkets.com/Trading/Zero-Trading-Account
- OFFICIEL — « The maximum lot size that you can trade is 100 lots on all asset classes, except for US Equities where the maximum is 500 lots. » Source : https://fusionmarkets.com/faq/trading-questions
- OFFICIEL — « The minimum trade size available for each Fusion Markets Product traded on the Online Trading Platform is displayed when the Order is placed ». Source : https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf
- COMPARATIF — « The minimum lot size for indices and some other assets is 0.1 lots. » Source : https://investingoal.com/broker/fusion-markets
- OFFICIEL — l'onglet « Contract specification » du site international ne décrit que 10 produits (XAUUSD, XAGUSD, XTIUSD et 7 paires de devises) : aucun indice. Source : https://fusionmarkets.com/Trading/Trading-conditions
- OFFICIEL — la feuille de données du site européen a des colonnes « digits », « stopLevel », « contractSize », « minVolumeClick » et « maxVolumeClick ». Elles sont remplies pour les 111 actions américaines (2, 0, 1, 1 et 500) et **vides pour les 15 lignes d'indices**. Source : feuille appelée par https://fusionmarkets.com/eu/Trading/Trading-conditions (adresse complète en section 12)
- Conclusion : lot minimum et pas de lot restent **null** dans le fichier JSON. Avec 2 000 USD de capital, c'est un point à lire sur le compte avant tout réglage de taille.

### 4.4 Levier, marge, appel de marge, stop out

- OFFICIEL — tableau « FSA & VFSC - Fusion Markets International Ltd & Gleneagle Securities Pty Ltd » : Indices 1:100, Margin Call Level 90 %, Margin Stop Out Level 20 %. Source : https://fusionmarkets.com/Trading/Trading-conditions
- OFFICIEL — « ASIC retail clients: 100% margin call, 50% stop out » ; « All other clients: 90% margin call, 20% stop out ». Source : https://fusionmarkets.com/faq/mt4-mt5-questions
- OFFICIEL — tableau « Australian Retail - FMGP Trading Group Pty Ltd » : « Major indices (AUS200, EUSTX50, FRA40, GER40, JPN225, NAS100, UK100, US30, US500) » 1:20 ; « Other indices (CA60, CHINAH, E35, HK50, NETH25, US2000) » 1:10 ; 100 % / 50 %. Tableau « Australian Pro » : Indices 1:100, 90 % / 20 %. Source : https://fusionmarkets.com/au/Trading/Trading-conditions
- OFFICIEL — entité européenne : « The required initial margin for CFDs on Indices is 5% and the Company is required to liquidate open position latest if the qualifying equity in your CFD account falls below 50% of the initial margin requirements for all CFD positions. The maximum leverage offered by the Company for CFDs on Indices is up to 1:20. » Source : https://fusionmarkets.com/eu/samples/_production_cysec/assets/Key_Information_Document-Indices_CFD_July_2026.pdf
- OFFICIEL — le calculateur confirme la marge de 1 % : 1 lot de NAS100 au prix 27642,32 demande 276,42 USD de marge ; la variante NAS100.r demande 1382,12 USD (5 %). Source : https://fusionmarkets.com/Trading/Trading-calculators
- OFFICIEL — contrat FSA, clause 9.3 : « On every Friday and between the hours of 21:00 till 24:00 (GMT+3) and occasionally before the release of major economic news, the Company may maintain a maximum leverage on remaining instruments other than FX for any new positions opened during such period ». Source : https://d3rd6d4xrqp354.cloudfront.net/FSA_Client_Services_Agreement_December_2026_e7da42e2ac.pdf
- OFFICIEL — l'onglet « Higher Margin Requirements » ne cite que XAGUSD et XAGEUR, aucun indice. Source : https://fusionmarkets.com/Trading/Trading-conditions
- Avec 2 000 USD : à 1:100, 1 lot de NAS100 immobilise environ 276 USD ; à 1:20, environ 1 382 USD (CALCUL à partir des deux lignes du calculateur ci-dessus).

### 4.5 Swaps, triple swap, financement

- OFFICIEL — aucun tableau de swaps n'est publié. « How do I find swap rates on MT5? Within the Market Watch, Right Click and Select Specification. » Source : https://fusionmarkets.com/faq/mt4-mt5-questions
- OFFICIEL — le calculateur donne, pour 1 lot, un « Daily Swap » long et court dans la devise de cotation, avec le type « Interest ». Les montants du 2026-12-18 sont dans les tableaux par indice. Source : https://fusionmarkets.com/Trading/Trading-calculators
- OFFICIEL — « For CFDs on Indices, triple swaps are generally applied at the Friday rollover, 5 PM New York time (00:00 server time), to account for positions held over the weekend when markets are closed. » Source : https://fusionmarkets.com/faq/trading-questions
- OFFICIEL — « The swap or rollover rate that is applied will be tripled for positions held over the Friday to Saturday rollover period. » Source : https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf
- OFFICIEL — formule : « F= CV x (FR/100) / D » (CV = valeur du contrat au prix de clôture, FR = taux de financement, D = 360 ou 365 jours selon le produit). Source : https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf
- OFFICIEL — signe : « F =Daily Finance Charge Adjustment (if negative) / Finance Credit Adjustment (if positive) ». Un montant négatif est débité du compte, un montant positif est crédité. Même source.
- OFFICIEL — le taux de financement est celui que le broker indique sur la plateforme. À défaut, pour une position longue sur indice : « the prevailing suitable inter-bank overnight reference offer rate plus a mark-up, up to a maximum of 25% » ; pour une position courte : le taux « bid » moins une marge, avec le même plafond. Même source.
- CALCUL — avec les montants du calculateur du 2026-12-18 et une base de 360 jours, le taux annuel implicite du côté long et celui du côté court s'écartent d'un même taux central d'environ 2,1 à 2,2 points de pourcentage, pour les 14 indices (détail dans chaque tableau, ligne « Ordre de grandeur annuel du swap »). C'est un ordre de grandeur, pas un barème officiel.
- OFFICIEL — « No Finance Charge Adjustment / Finance Credit Adjustment is paid or received if you open and close an Equity CFD, Commodity Derivatives, Indices or Cryptocurrency Contracts position on the same day. » Source : https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf
- Conséquence pour un bot qui ferme tout avant la fin de séance : aucun swap, d'après ce texte. Le fichier JSON garde quand même les montants relevés.

### 4.6 Dividendes

- OFFICIEL — « The dividend will appear as a cash adjustment on your account. If your base currency is different from the currency the dividend is paid out in, then it will be converted at the live FX rate to your base currency. » Source : https://fusionmarkets.com/posts/weekly-index-dividends
- OFFICIEL — « Traders shorting an index will pay the dividend, whereas traders who are long the index will be paid the dividend. » ; « *Please note these figures are quoted in the index point amount and are subject to change ». Source : https://fusionmarkets.com/posts/weekly-index-dividends
- OFFICIEL — « Indicative Dividend Adjustments for Indices: Week Starting December 14th, 2026. » Le tableau de cette semaine est publié en image (https://dtokjwo2y5tee.cloudfront.net/Dec_14_FM_Divi_2ed488cca6.png). Il est recopié ci-dessous, en points d'indice. Pour 1 lot, le montant en devise est la valeur multipliée par la taille de contrat (CALCUL).

| Symbole | Devise | 14/12/2026 | 15/12/2026 | 16/12/2026 | 17/12/2026 | 18/12/2026 |
|---|---|---|---|---|---|---|
| `NAS100` | USD | 0,721 | 1,297 | 0 | 0 | 1,209 |
| `US500` | USD | 0,239 | 0,794 | 0,486 | 0,093 | 0,213 |
| `US30` | USD | 0 | 5,23 | 5,944 | 2,615 | 0 |
| `GER40` | EUR | N/A | N/A | N/A | N/A | N/A |
| `UK100` | GBP | 0 | 0 | 0 | 0,957 | 0 |
| `FRA40` | EUR | 0,24 | 0 | 0 | 0 | 0 |
| `EUSTX50` | EUR | 0 | 0 | 0 | 0 | 0 |
| `AUS200` | AUD | 0 | 0 | 0,415145 | 0 | 0 |
| `JPN225` | JPY | 0 | 0 | 0 | 0 | 0 |
| `HK50` | HKD | 0 | 0 | 0,987 | 6,814 | 0 |
| `NETH25` | EUR | 0 | 0 | 0 | 0 | 0 |
| `CA60` | CAD | 0 | 1,443 | 0,138 | 0,133 | 0,016 |
| `E35` | EUR | 2,064 | 2,601 | 0 | 0 | 0 |
| `CHINAH` | HKD | 0 | 0 | 0 | 3,583 | 0 |

- La devise de chaque ligne du tableau est la même que dans le calculateur officiel (contrôle fait pour les 14 indices).
- `GER40` porte la mention « N/A » sur les cinq jours. La page cite, parmi les raisons de ne pas recevoir de dividende, « You are trading an index without dividend payments », sans nommer d'indice.
- Le tableau contient aussi `US2000`, qui ne fait pas partie des 14 indices demandés.
- L'ajustement concerne les positions tenues avant la date de détachement (« given you are holding your position before the ex-dividend date »). Un bot qui n'a aucune position ouverte à ce moment-là ne reçoit et ne paie rien.
- La page explique aussi que le prix de l'indice baisse en théorie du montant du dividende (« Share prices should theoretically fall by the amount of the dividend »). Exemple de cette semaine : 5,944 points sur `US30` le 16/12, soit plus de trois fois son spread moyen annoncé de 1,74 (CALCUL : 5,944 / 1,74 = 3,4).

### 4.7 Niveau de stops et type d'exécution

- OFFICIEL — « Yes, you can enter trades and exit them as quickly as you would like with no restrictions on hold time or where you set your stop loss or take profit. » Source : https://fusionmarkets.com/faq/general-information
- OFFICIEL — « The Online Trading Platform does not allow you to place limit orders at a specified price within a certain number of points of the current price. » Source : https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf
- OFFICIEL — contrat européen, annexe 2.10 : « Stop loss and Take Profit orders may be changed as long as they are higher in distance than a specific level (depending on the trading symbol). » Source : https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf
- Aucune valeur chiffrée n'est publiée pour les indices (la colonne « stopLevel » de la feuille du site européen est vide pour eux, voir 4.3) : `stops_level` reste **null**.
- OFFICIEL — « We execute via Market Execution. Market execution means taking whatever price is offered without any requotes ». La FAQ parle aussi d'exécution « non-dealing desk (NDD) » pour le Forex. Source : https://fusionmarkets.com/faq/general-information
- OFFICIEL — « Fusion Markets makes a market in its products since it regularly states the price at which it is prepared to deal with a client as principal. » Le broker se couvre auprès d'une contrepartie de couverture. Source : https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf
- OFFICIEL — entité européenne : « The Company is the sole Execution Venue » ; « The Company receives its prices from its two Liquidity Providers, FMGP Trading Group Pty Ltd and Gleneagle Securities (Aust) Pty Ltd » ; un re-quote est possible (contrat, annexe 2). Sources : https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Markets_Order_Execution_Policy_March_2026.pdf et https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf
- OFFICIEL — « Our average execution speed across all our instruments is 4–34ms. » Source : https://fusionmarkets.com/faq/trading-questions

### 4.8 Plafonds d'ordres et de volume

- OFFICIEL — « You have the flexibility to open and close as many trades as you wish within a day, regardless of the hold time of each trade. Except in cases of deliberately taking advantage of platform faults. » Source : https://fusionmarkets.com/faq/trading-questions
- OFFICIEL — « MT4 and MT5: Up to 200 open positions and pending orders combined. This limit helps maintain server performance. » Source : https://fusionmarkets.com/faq/trading-questions
- OFFICIEL — 100 lots au maximum par ordre (voir 4.3). « By default, Fusion Markets sets a limit on each MT4 account's net open exposure of 50,000,000 USD. » (phrase écrite pour MT4). Source : https://fusionmarkets.com/faq/trading-questions
- OFFICIEL — « We do not allow arbitrage trading strategies that aim to exploit off-market pricing or any features of our trading environment. Latency arbitrage, swap arbitrage, or any strategy designed to exploit the technical, pricing, or execution characteristics of our trading environment is strictly prohibited under our terms and conditions. » Source : https://fusionmarkets.com/faq/trading-questions
- Aucun plafond chiffré d'ordres par jour ou par seconde n'a été trouvé. Les contrats sanctionnent toutefois les ordres jugés excessifs (« placing excessive or unusually large Orders within a short timeframe », voir section 5).

## 5. Scalping et robots : ce que dit chaque entité

### 5.1 FAQ du site international

- OFFICIEL — « Do you allow scalping? Yes, you can enter trades and exit them as quickly as you would like with no restrictions on hold time or where you set your stop loss or take profit. » Source : https://fusionmarkets.com/faq/general-information
- OFFICIEL — page MT5 : « Full EA functionality with MQL5 » ; « Build and run expert advisors with full MQL5 functionality. » ; « Automate trades with expert advisors (EAs) ». Source : https://fusionmarkets.com/Platforms/Metatrader-5
- OFFICIEL — page des comptes sans swap : « Trade your way » — « Scalping, EAs and hedging allowed. » Source : https://fusionmarkets.com/Trading/Swap-Free-Accounts
- La page FAQ sur le trading haute fréquence est un texte d'explication général ; elle ne fixe pas de règle propre à Fusion.

### 5.2 Contrat de l'entité VFSC (Gleneagle Securities Pty Limited, Vanuatu, société n° 40256)

- OFFICIEL — « Default Event means any acts or omissions on the part of: a) the Client; b) an Authorised Person; or c) the Client or Authorised Person's employee, agent or assignee (whether or not known to us, and whether or not acting in concert with other natural persons or algorithmic tools) which in Fusion Market's sole discretion, are deemed as being: a) negligence; b) mistake; c) wilful misconduct including: 1. commission churning; 2. sniping; 3. causing or contributing to or benefiting from a Material Error; 4. moving the price of an Underlying Instrument; **5. scalping**; 6. arbitraging off-market pricing; [...] » Source : https://d3rd6d4xrqp354.cloudfront.net/VFSC_Terms_and_Conditions_December_2026_88561ef071.pdf
- OFFICIEL — la même définition vise la manipulation de marché, dont « 1. placing excessive or unusually large Orders within a short timeframe ». Même source.
- OFFICIEL — clause 30.1 : « If a Default Event occurs, Fusion Markets may take all or any of the following actions » : entre autres « terminate these Terms », « close any of your Open Positions », « refuse orders to establish new Contracts », « suspend the Account ». Même source.
- Lecture : la FAQ autorise, le contrat permet au broker de qualifier le scalping de faute, à sa seule appréciation. Le contrat prime sur une FAQ.

### 5.3 Contrat de l'entité FSA Seychelles (Fusion Markets International Ltd, licence SD096)

- OFFICIEL — le mot « scalping » n'apparaît pas dans ce contrat. Clause 8.10 : « a trading strategy is deemed as abusive, because it is aiming towards potential riskless profit or another strategy deemed by the Company to be abusive ». Source : https://d3rd6d4xrqp354.cloudfront.net/FSA_Client_Services_Agreement_December_2026_e7da42e2ac.pdf
- OFFICIEL — clause 13.3 a : est une manipulation « placing excessive or unusually large orders within a short timeframe ». Même source.
- OFFICIEL — clause 12.6 : un « expert advisor » s'utilise aux risques du client, sans garantie du broker (« at the Client's own risk »). Même source.
- OFFICIEL — clause 9.1 : positions fermées automatiquement quand la marge est « equal to or less than 50% of the Margin requirement » (le site annonce 20 % : écart noté en section 9).

### 5.4 Contrat de l'entité australienne (FMGP Trading Group Pty Ltd, ASIC, AFSL 385620)

- OFFICIEL — même définition du Default Event que le contrat VFSC, avec « 5. scalping ». Source : https://d3rd6d4xrqp354.cloudfront.net/ASIC_Terms_and_Conditions_December_2026_232ec92090.pdf

### 5.5 Contrat de l'entité européenne (Fusion Markets EU Ltd, CySEC, licence 444/24) — « Version 3, July 2026 »

Source des cinq citations : https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf

- OFFICIEL — « “Abusive Trading” shall mean the following actions, but not limited to, pip-hunting, scalping, arbitrage, manipulations or exploitation of any temporal and/or minor inaccuracy in any rate or price offered on the Trading Platform, a combination of faster/slower feeds, use of any robots, spiders or other automated data entry system with the Trading Platform (unless the Client receives express written consent by the Company prior to activating the robot), violation of the Client's obligations under paragraph 2 of Appendix. »
- OFFICIEL — « “Scalping” shall mean the situation where the Client opens too many positions in CFDs at the same time and closes them for less than five minutes or buying at Bid price and selling at Ask price, so as to gain the Bid/Ask difference. »
- OFFICIEL — « 15.14. Use of any robots, spiders or other automated data entry system with the Trading Platform is expressly prohibited, unless you receive express written consent by the Company prior to activating the robot. All Transactions must be completed manually by you. »
- OFFICIEL — déclaration du client : « (j) you will not enter into any Transaction for the purposes of arbitrage, Scalping or to exploit any temporal and/or minor inaccuracy in any rate or price offered on the Trading Platform; »
- OFFICIEL — l'Abusive Trading soupçonné est un cas de défaut (27.1) ; le broker peut alors, entre autres, annuler les gains obtenus (27.2 : « Cancel of profits gained through Abusive Trading. »).
- À noter : les pages commerciales du site /eu affichent pourtant « Full EA functionality with MQL5 » (https://fusionmarkets.com/eu/). Le contrat prime.

### 5.6 Quelle entité pour un résident français ?

Les pages lues ne permettent pas de trancher. Faits relevés :

- OFFICIEL — le site international liste les pays refusés : « Afghanistan, Canada, Congo, Iran, Iraq, Japan, Myanmar, New Zealand, North Korea, Palestine, Russia, Somalia, Sudan, Syria, Ukraine, Yemen, Spain and the United States or its territories ». La France n'y figure pas. Source : https://fusionmarkets.com/faq/account-opening
- OFFICIEL — « Fusion Markets EU Ltd provides investment and ancillary services to residents of the European Union. » Source : https://fusionmarkets.com/eu/
- OFFICIEL — le contrat européen refuse les clients de « the United States of America, Australia, Israel, Japan, Canada, North Korea (DPRK) or Belgium » (France non citée) et contient une clause propre à la France : « 18.7. Due to regulatory requirements imposed by the French Regulatory Authority Autorité des Marchés Financiers for Clients who reside in the territory of France, the Company will limit the maximum losses of each Open Position to the amount of Initial Margin [...] ». Source : https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf
- OFFICIEL (registre du régulateur) — CySEC : licence 444/24 du 29/04/2024, domaine approuvé www.fusionmarkets.com/eu, « Cross Border Services to Member States » : Italy, Poland, Portugal. La France n'est pas dans cette liste. Source : https://www.cysec.gov.cy/en-GB/entities/investment-firms/cypriot/98248/
- OFFICIEL — les documents d'informations clés du site /eu (« Download KIDs in your preferred language. ») sont proposés en quatre versions : EN, IT, PL et PT ; pas de version française. Source : https://fusionmarkets.com/eu/About-us/Regulations
- Conclusion : l'entité se lit sur le compte lui-même (contrat accepté à l'ouverture, nom de la société et du serveur dans MT5). Tant que ce n'est pas fait, il faut garder les deux hypothèses.

### 5.7 Conclusion par entité

| Entité | Régulateur | Scalping | Robots (EA) | Conclusion |
|---|---|---|---|---|
| Gleneagle Securities Pty Limited (site international) | VFSC, Vanuatu | FAQ : autorisé. Contrat : « 5. scalping » parmi les fautes possibles, à la seule appréciation du broker | mis en avant (MT5, FAQ) | possible d'après la FAQ, mais sans garantie contractuelle : demander l'accord écrit avant le réel |
| Fusion Markets International Ltd (site international) | FSA Seychelles | le mot n'apparaît pas ; stratégie jugée abusive et ordres excessifs sanctionnables (clauses 8.10 et 13.3) | aux risques du client (12.6) | pas d'interdiction écrite ; même prudence |
| FMGP Trading Group Pty Ltd (site /au) | ASIC, Australie | comme le contrat VFSC (« 5. scalping ») | non examiné en détail | entité des clients australiens ; même réserve contractuelle |
| Fusion Markets EU Ltd (site /eu) | CySEC, Chypre | interdit : « Abusive Trading » ; positions fermées en moins de cinq minutes visées par la définition | interdits sans accord écrit préalable (15.14) | un bot de scalping n'est pas permis par le contrat sans accord écrit du broker |

COMPARATIF (non officiel) — « scalping is allowed except at Fusion Markets EU Ltd » ; « Fusion Markets EU Ltd does not allow scalping ». Source : https://investingoal.com/broker/fusion-markets. Ce comparatif va dans le même sens que le contrat européen.

## 6. Serveurs MT5, heure serveur, heure d'été

- OFFICIEL — « Fusion Markets MT4/MT5 platforms run on New York Close time, which is GMT+2 during US standard time and GMT+3 during US daylight saving time. » Source : https://fusionmarkets.com/faq/mt4-mt5-questions
- OFFICIEL — « We use "New York Close" charts (GMT+2, or GMT+3 during US daylight saving time), which correspond with the market opening at 00:00 and closing at 23:59 server time. This creates five daily candles ». Le fuseau ne peut pas être changé. Source : https://fusionmarkets.com/faq/general-information
- OFFICIEL — serveurs : « Live Account - FusionMarkets-Live » ; « Demo Account - FusionMarkets-Demo ». Source : https://fusionmarkets.com/faq/mt4-mt5-questions
- OFFICIEL — « Server location » : « New York ». Source : https://fusionmarkets.com/Trading/Zero-Trading-Account
- CALCUL — l'heure serveur suit l'heure de New York (New York + 7 h). Heure de Paris = heure serveur moins 1 h, sauf pendant les semaines où seuls les États-Unis sont à l'heure d'été (de mi-mars à fin mars, de fin octobre à début novembre) : moins 2 h.
- Le serveur exact et la société du compte restent à lire dans MT5.

OFFICIEL — le site européen publie deux colonnes en heure serveur : « Trading Hours - MT4 Time (GMT+2) » (hiver) et « Daylight Savings Time (GMT+3) » (été). Elles sont identiques pour 8 des 14 indices et différentes pour 6 : `GER40`, `EUSTX50`, `AUS200`, `HK50`, `E35`, `CHINAH`. Source : https://fusionmarkets.com/eu/Trading/Trading-conditions

| Symbole | Heures, hiver (GMT+2) | Pause, hiver (GMT+2) | Heures, été (GMT+3) | Pause, été (GMT+3) |
|---|---|---|---|---|
| `GER40` | Monday 02:15 - Friday 23:00 | Daily 23:00 - 02:15 | Monday 03:15 - Friday 23:00 | Daily 23:00 - 03:15 |
| `EUSTX50` | Monday 02:15 - Friday 23:00 | Daily 23:00 - 02:15 | Monday 03:15 - Friday 23:00 | Daily 23:00 - 03:15 |
| `AUS200` | Monday 00:50 - Friday 23:00 | Daily 23:00 - 00:50 and 07:30 - 08:10 | Monday 02:50 - Friday 23:59 | Daily 23:59 - 02:50 and 09:30 - 10:10 |
| `HK50` | Monday 03:15 - 21:00 Friday | Daily 06:00 - 08:00, 10:30 - 11:15, 21:00 - 03:15 | Monday 04:15 - 22:00 Friday | Daily 07:00 - 08:00, 11:30 - 12:15, 22:00 - 04:15 |
| `E35` | Monday 09:00 - Friday 21:00 | Daily 21:01 - 09:00 | Monday 10:00 - Friday 22:00 | Daily 22:01 - 09:59 |
| `CHINAH` | Monday 03:15 - 21:00 Friday | Daily 06:00 - 08:00, 10:30 - 11:15, 21:00 - 03:15 | Monday 04:15 - 22:00 Friday | Daily 07:00 - 08:00, 11:30 - 12:15, 22:00 - 04:15 |

Le 2026-12-18, les États-Unis sont à l'heure d'hiver : c'est la colonne d'hiver (GMT+2) qui s'applique d'après ces tableaux. À confirmer dans les séances affichées par MT5.

CALCUL — séances d'hiver des 14 indices, lues mécaniquement dans ces textes : chaque jour du lundi au vendredi, en heure serveur (GMT+2) puis en heure de Paris (heure serveur moins 1 h, hors semaines de décalage citées plus haut). « veille » veut dire : la veille au soir.

| Symbole | Ouverture (serveur) | Fermeture (serveur) | Pauses en séance (serveur) | Ouverture (Paris) | Fermeture (Paris) | Pauses en séance (Paris) |
|---|---|---|---|---|---|---|
| `NAS100` | 01:00 | 23:59 | aucune | 00:00 | 22:59 | aucune |
| `US500` | 01:00 | 23:59 | aucune | 00:00 | 22:59 | aucune |
| `US30` | 01:00 | 23:59 | aucune | 00:00 | 22:59 | aucune |
| `GER40` | 02:15 | 23:00 | aucune | 01:15 | 22:00 | aucune |
| `UK100` | 03:00 | 23:00 | aucune | 02:00 | 22:00 | aucune |
| `FRA40` | 09:00 | 23:00 | aucune | 08:00 | 22:00 | aucune |
| `EUSTX50` | 02:15 | 23:00 | aucune | 01:15 | 22:00 | aucune |
| `AUS200` | 00:50 | 23:00 | 07:30 - 08:10 | 23:50 (veille) | 22:00 | 06:30 - 07:10 |
| `JPN225` | 01:00 | 23:59 | aucune | 00:00 | 22:59 | aucune |
| `HK50` | 03:15 | 21:00 | 06:00 - 08:00, 10:30 - 11:15 | 02:15 | 20:00 | 05:00 - 07:00, 09:30 - 10:15 |
| `NETH25` | 09:00 | 23:00 | aucune | 08:00 | 22:00 | aucune |
| `CA60` | 09:00 | 23:30 | 16:15 - 16:30 | 08:00 | 22:30 | 15:15 - 15:30 |
| `E35` | 09:00 | 21:00 | aucune | 08:00 | 20:00 | aucune |
| `CHINAH` | 03:15 | 21:00 | 06:00 - 08:00, 10:30 - 11:15 | 02:15 | 20:00 | 05:00 - 07:00, 09:30 - 10:15 |

## 7. Protection contre le solde négatif

- OFFICIEL — FAQ : « Yes! Eligible clients of our VFSC and FSA Seychelles entities have negative balance protection (NBP) applied automatically on their trading accounts. » Résidents exclus : « Brazil, Hong Kong SAR, Indonesia, Mongolia, the People's Republic of China, Russia, Taiwan, Türkiye, the United Arab Emirates and Vietnam » (France non citée). Remise à zéro « once per working day ». Source : https://fusionmarkets.com/faq/negative-balance-protection
- OFFICIEL — politique écrite (version 1.0, en vigueur le 23 juillet 2026) : « NBP IS NOT GUARANTEED, IS NOT AUTOMATIC, AND IS NOT A FEATURE OF EVERY ACCOUNT. » Elle prévoit des exclusions (par exemple exploitation de latence, positions opposées entre comptes liés). Source : https://d3rd6d4xrqp354.cloudfront.net/FM_NBP_Policy_SEY_VFSC_23_7_26_677577c94c_a3c37b27df.pdf
- OFFICIEL — entité australienne, clients particuliers : « Fusion Markets will relieve you of your obligations by returning your negative balance back to 0. » Source : https://d3rd6d4xrqp354.cloudfront.net/ASIC_Product_Disclosure_Statement_December_2026_7c31c68704.pdf
- OFFICIEL — entité européenne : « 23.4. It should be noted that the Company does operate on a “negative balance protection” basis. This means that the Client cannot lose more than his/her overall investment in each Trading Account. » ; pour un résident français, perte limitée à la marge initiale de chaque position (18.7). Source : https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf
- OFFICIEL — page du compte Zero : « Negative balance protection » : oui. Source : https://fusionmarkets.com/Trading/Zero-Trading-Account

## 8. Horaires des fêtes de décembre 2026

OFFICIEL — tableau « HOLIDAY HOURS DECEMBER 2026 », heures en « GMT +2 » (heure serveur). Source : https://fusionmarkets.com/posts/upcoming-holidays (image https://dtokjwo2y5tee.cloudfront.net/December_2026_FM_HH_1caa98ab04.png). Une case vide veut dire : pas de changement annoncé.

| Symbole | 24/12/2026 | 25/12/2026 | 28/12/2026 | 31/12/2026 | 01/01/2027 |
|---|---|---|---|---|---|
| `NAS100` | Early Close 20:15 | Closed | — | — | Closed |
| `US500` | Early Close 20:15 | Closed | — | — | Closed |
| `US30` | Early Close 20:15 | Closed | — | — | Closed |
| `GER40` | Closed | Closed | — | Closed | Closed |
| `UK100` | Early Close 15:00 | Closed | Closed | Early Close 15:00 | Closed |
| `FRA40` | Early Close 15:00 | Closed | — | Early Close 15:00 | Closed |
| `EUSTX50` | Closed | Closed | — | Closed | Closed |
| `AUS200` | Early Close 05:30 | Closed | Closed | Early Close 05:30 | Closed |
| `JPN225` | Early Close 20:15 | Closed | — | — | Closed |
| `HK50` | Early Close 06:00 | Closed | — | Early Close 06:00 | Closed |
| `NETH25` | Early Close 15:00 | Closed | — | Early Close 15:00 | Closed |
| `CA60` | Early Close 20:00 | Closed | Closed | — | Closed |
| `E35` | Early Close 15:00 | Closed | — | Early Close 15:00 | Closed |
| `CHINAH` | Early Close 06:00 | Closed | — | Early Close 06:00 | Closed |

Le même article prévient : « there will be reduced liquidity and some spreads may widen on some products during these periods ».

## 9. Écarts et incohérences relevés

1. **JP225 ou JPN225.** Le tableau des spreads écrit `JP225`. Le calculateur officiel, les horaires, les dividendes, le tableau de levier australien, le tableau des fêtes et le site /eu écrivent `JPN225`. Le fichier `labo/config/couts.json` (écrit par un autre agent) utilise `JP225` comme nom Fusion : à corriger par le chef de projet si le compte confirme `JPN225`.
2. **Japon : 1 lot = 10 indices.** Les 13 autres indices ont 1 lot = 1 indice. Le spread annoncé de 6,00 points coûte donc 60 JPY par lot (CALCUL).
3. **Horaires.** Pour AUS200, CHINAH, E35, EUSTX50, GER40 et HK50, le tableau « Server time » du site international est celui de la colonne d'été (GMT+3) du site européen. En hiver (GMT+2), les heures serveur de ces six indices sont différentes (tableau en section 6). Contrôle fait pour les 14 indices : tableau GMT du site international + 2 h = colonne « GMT+2 » du site européen. Autre bizarrerie : pour HK50 et CHINAH, la pause de mi-journée dure 2 h dans le tableau d'hiver (06:00 - 08:00) et 1 h dans le tableau d'été (07:00 - 08:00). Les colonnes « GMT » du site européen ne concordent pas toujours avec ses propres colonnes en heure serveur ; elles ne sont pas utilisées ici.
4. **Stop out.** 20 % sur le site (entités FSA et VFSC) ; 50 % dans le contrat FSA (clause 9.1).
5. **Scalping.** Autorisé dans la FAQ ; listé comme faute possible dans les contrats VFSC et ASIC ; interdit dans le contrat européen.
6. **Robots.** « Full EA functionality with MQL5 » sur le site /eu ; interdits sans accord écrit dans le contrat européen.
7. **Solde négatif.** « applied automatically » dans la FAQ ; « IS NOT AUTOMATIC » dans la politique écrite.
8. **France et entité européenne.** Le registre CySEC ne cite que l'Italie, la Pologne et le Portugal ; le contrat européen contient pourtant une clause pour les résidents français.
9. **Indices en plus.** `US2000` et `USDX` existent chez le broker (calculateur, tableau de levier australien, tableau des fêtes) mais ne font pas partie des 14 indices demandés. `US2000` n'est pas dans le tableau des spreads de la page Indices.
10. **Variantes « .r ».** Le calculateur liste chaque indice deux fois : `SYMBOLE` (marge 1 %) et `SYMBOLE.r` (marge 5 % ou 10 %, comme le tableau australien des particuliers). Les swaps relevés pour `NAS100.r` (-4,54 / +1,19 au prix 27642,32) et `GER40.r` (-2,92 / -0,05) sont pratiquement ceux de `NAS100` et `GER40`. Rien ne dit quelle variante un compte européen reçoit.
11. **Commission sur le site européen.** Aucune phrase explicite sur les indices dans les pages /eu lues : le tableau des commissions ne vise que « Forex & Precious Metals », et le KID écrit « Commission: Applicable in certain types of accounts. »
12. **Note de date du site européen.** La page /eu affiche encore « Average Spreads from 11th to 15th September 2023 ».

## 10. Ce qui reste à vérifier sur le compte

À relever dans MT5 (compte démo puis réel), symbole par symbole : Market Watch, clic droit, « Spécification ».

1. **Entité du compte** : nom de la société dans le contrat accepté et dans MT5, nom du serveur. C'est elle qui décide du levier et des règles de scalping.
2. **Accord écrit du broker** pour un robot de scalping, avant tout passage en réel (obligatoire si le compte est européen ; conseillé sinon).
3. **Nom exact des symboles** : suffixe éventuel (`.r` ou autre), et `JPN225` ou `JP225`.
4. **Lot minimum et pas de lot** de chaque indice.
5. **Taille de contrat, nombre de décimales, taille et valeur du tick** (confirmer les valeurs du calculateur).
6. **Niveau de stops** (distance minimale) et niveau de gel éventuel.
7. **Swaps long et court**, leur type de calcul, et le jour du triple swap.
8. **Séances de cotation et de trading** de chaque indice, en heure serveur, hiver et été.
9. **Levier réel et marge** par indice ; appel de marge et stop out du compte.
10. **Spread réel** par heure de la journée (les moyennes annoncées datent d'octobre 2026 et ne sont pas garanties).
11. **Commission réellement prélevée** sur un ordre d'indice (attendue : 0).
12. **Mode d'exécution** affiché par MT5 et glissement constaté.
13. **Protection contre le solde négatif** telle qu'elle s'applique au compte.

## 11. Sources comparatives (non officielles)

- https://investingoal.com/broker/fusion-markets — lu le 2026-12-18 (extraction du texte par l'outil de recherche). Phrases relevées : « The minimum lot size at Fusion Markets is 0.01 lots for forex pairs and metals. The minimum lot size for indices and some other assets is 0.1 lots. The maximum trade size per single order at Fusion Markets is 100 lots. » ; « Fusion Markets EU Ltd does not allow scalping. »
- Cette lecture est passée par l'outil de recherche de la session, pas par le journal de téléchargement de la section 12.
- D'autres comparatifs sont apparus seulement dans des résultats de recherche, sans lecture de la page ; ils ne sont pas utilisés ici.

## 12. URL lues le 2026-12-18

Format : heure UTC — code HTTP — URL. Les fichiers PDF ont été convertis en texte avant lecture ; les deux tableaux en image ont été lus à l'écran.

- 2026-12-18T15:45:11Z — HTTP 200 — https://fusionmarkets.com/Trading/Equity-Indices-CFD
- 2026-12-18T15:45:12Z — HTTP 200 — https://fusionmarkets.com/Trading/Trading-conditions
- 2026-12-18T15:45:13Z — HTTP 200 — https://fusionmarkets.com/Trading/Forex-cfd-spreads
- 2026-12-18T15:45:16Z — HTTP 200 — https://fusionmarkets.com/Trading/Zero-Trading-Account
- 2026-12-18T15:45:17Z — HTTP 200 — https://fusionmarkets.com/Trading/Classic-Trading-Account
- 2026-12-18T15:45:20Z — HTTP 200 — https://fusionmarkets.com/Trading/Products-and-accounts
- 2026-12-18T15:45:21Z — HTTP 200 — https://fusionmarkets.com/FAQ
- 2026-12-18T15:45:22Z — HTTP 200 — https://fusionmarkets.com/faq/trading-questions
- 2026-12-18T15:45:26Z — HTTP 200 — https://fusionmarkets.com/faq/mt4-mt5-questions
- 2026-12-18T15:45:29Z — HTTP 200 — https://fusionmarkets.com/faq/high-frequency-trading-hft
- 2026-12-18T15:45:31Z — HTTP 200 — https://fusionmarkets.com/faq/negative-balance-protection
- 2026-12-18T15:45:33Z — HTTP 200 — https://fusionmarkets.com/faq/general-information
- 2026-12-18T15:45:35Z — HTTP 200 — https://fusionmarkets.com/faq/about-fusion-markets
- 2026-12-18T15:45:37Z — HTTP 200 — https://fusionmarkets.com/faq/account-opening
- 2026-12-18T15:45:40Z — HTTP 200 — https://fusionmarkets.com/About-us/Regulations
- 2026-12-18T15:45:42Z — HTTP 200 — https://fusionmarkets.com/posts/weekly-index-dividends
- 2026-12-18T15:45:44Z — HTTP 200 — https://fusionmarkets.com/posts/upcoming-holidays
- 2026-12-18T15:45:45Z — HTTP 200 — https://fusionmarkets.com/posts/what-changes-when-you-trade-over-holidays
- 2026-12-18T15:45:47Z — HTTP 200 — https://fusionmarkets.com/Platforms/Metatrader-5
- 2026-12-18T15:45:48Z — HTTP 200 — https://fusionmarkets.com/Platforms/Virtual-private-server
- 2026-12-18T15:45:51Z — HTTP 200 — https://fusionmarkets.com/Trading/Swap-Free-Accounts
- 2026-12-18T15:45:52Z — HTTP 200 — https://fusionmarkets.com/Trading/Trading-calculators
- 2026-12-18T15:47:37Z — HTTP 200 — https://fusionmarkets.com/au/Trading/Trading-conditions
- 2026-12-18T15:47:40Z — HTTP 200 — https://fusionmarkets.com/au/Trading/Equity-Indices-CFD
- 2026-12-18T15:47:42Z — HTTP 200 — https://fusionmarkets.com/au/About-us/Regulations
- 2026-12-18T15:47:44Z — HTTP 200 — https://fusionmarkets.com/au/Trading/Zero-Trading-Account
- 2026-12-18T15:47:47Z — HTTP 200 — https://fusionmarkets.com/au/faq/trading-questions
- 2026-12-18T15:47:49Z — HTTP 200 — https://fusionmarkets.com/au/faq/negative-balance-protection
- 2026-12-18T15:48:16Z — HTTP 200 — https://fusionmarkets.com/eu/
- 2026-12-18T15:48:18Z — HTTP 200 — https://fusionmarkets.com/eu/About-us/Regulations
- 2026-12-18T15:48:21Z — HTTP 200 — https://fusionmarkets.com/eu/Trading/Trading-conditions
- 2026-12-18T15:48:23Z — HTTP 200 — https://fusionmarkets.com/eu/Trading/Products-and-accounts
- 2026-12-18T15:48:40Z — HTTP 200 — https://fusionmarkets.com/eu/javascripts/Trading-conditions.min.js
- 2026-12-18T15:48:55Z — HTTP 200 — https://docs.google.com/spreadsheets/d/e/2PACX-1vSjdodBuNrN42P2rBLMuWD7yJAVLW5_f0SYupWNBVbPT-06DTuEy81DE6SWNfnL0fdyh63F-yBAufV_/pub?gid=983465814&single=true&output=tsv (feuille Google publiée, appelée par la page /eu/Trading/Trading-conditions)
- 2026-12-18T15:48:56Z — HTTP 200 — https://docs.google.com/spreadsheets/d/e/2PACX-1vSjdodBuNrN42P2rBLMuWD7yJAVLW5_f0SYupWNBVbPT-06DTuEy81DE6SWNfnL0fdyh63F-yBAufV_/pub?gid=593720328&single=true&output=tsv (feuille Google publiée, appelée par la page /eu/Trading/Trading-conditions)
- 2026-12-18T15:48:58Z — HTTP 200 — https://docs.google.com/spreadsheets/d/e/2PACX-1vSjdodBuNrN42P2rBLMuWD7yJAVLW5_f0SYupWNBVbPT-06DTuEy81DE6SWNfnL0fdyh63F-yBAufV_/pub?gid=941035743&single=true&output=tsv (feuille Google publiée, appelée par la page /eu/Trading/Trading-conditions)
- 2026-12-18T15:50:05Z — HTTP 200 — https://dtokjwo2y5tee.cloudfront.net/Dec_14_FM_Divi_2ed488cca6.png
- 2026-12-18T15:50:46Z — HTTP 200 — https://d3rd6d4xrqp354.cloudfront.net/VFSC_Terms_and_Conditions_December_2026_88561ef071.pdf
- 2026-12-18T15:50:48Z — HTTP 200 — https://d3rd6d4xrqp354.cloudfront.net/VFSC_Product_Disclosure_Statement_December_2026_ac874ba729.pdf
- 2026-12-18T15:50:49Z — HTTP 200 — https://d3rd6d4xrqp354.cloudfront.net/FSA_Client_Services_Agreement_December_2026_e7da42e2ac.pdf
- 2026-12-18T15:50:51Z — HTTP 200 — https://d3rd6d4xrqp354.cloudfront.net/FM_NBP_Policy_SEY_VFSC_23_7_26_677577c94c_a3c37b27df.pdf
- 2026-12-18T15:50:54Z — HTTP 200 — https://d3rd6d4xrqp354.cloudfront.net/ASIC_Product_Disclosure_Statement_December_2026_7c31c68704.pdf
- 2026-12-18T15:50:57Z — HTTP 200 — https://d3rd6d4xrqp354.cloudfront.net/ASIC_Terms_and_Conditions_December_2026_232ec92090.pdf
- 2026-12-18T15:50:59Z — HTTP 200 — https://d3rd6d4xrqp354.cloudfront.net/FM_ASIC_TMD_4_July_2025_44a22acef0_28470ba7bf.pdf
- 2026-12-18T15:51:02Z — HTTP 200 — https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Client_Agreement_July_2026.pdf
- 2026-12-18T15:51:04Z — HTTP 200 — https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Markets_Order_Execution_Policy_March_2026.pdf
- 2026-12-18T15:51:06Z — HTTP 200 — https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Markets_Costs_and_Associated_Charges_July_2026.pdf
- 2026-12-18T15:51:08Z — HTTP 200 — https://fusionmarkets.com/eu/samples/_production_cysec/assets/Key_Information_Document-Indices_CFD_July_2026.pdf
- 2026-12-18T15:51:10Z — HTTP 200 — https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Markets-Risk_Disclosure_and_Warnings_Notice_July_2026.pdf
- 2026-12-18T15:51:13Z — HTTP 200 — https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Markets_Client_Categorisation_Policy_July_2026.pdf
- 2026-12-18T15:51:15Z — HTTP 200 — https://fusionmarkets.com/eu/samples/_production_cysec/assets/Fusion_Markets_EU_Company_Information_July_2026.pdf
- 2026-12-18T15:52:17Z — HTTP 200 — https://fusionmarkets.com/eu/Platforms/Metatrader-5
- 2026-12-18T15:52:19Z — HTTP 200 — https://fusionmarkets.com/eu/About-us/Why-fusion
- 2026-12-18T15:52:21Z — HTTP 200 — https://fusionmarkets.com/eu/About-us/Who-we-are
- 2026-12-18T15:52:22Z — HTTP 200 — https://fusionmarkets.com/eu/Trading/Demo-Trading-Account
- 2026-12-18T15:52:24Z — HTTP 200 — https://fusionmarkets.com/eu/Trading/Trading-Tools
- 2026-12-18T15:52:26Z — HTTP 200 — https://fusionmarkets.com/eu/Contact-us
- 2026-12-18T15:54:10Z — HTTP 200 — https://www.cysec.gov.cy/en-GB/entities/investment-firms/cypriot/98248/
- 2026-12-18T16:03:46Z — HTTP 200 — https://dtokjwo2y5tee.cloudfront.net/December_Holiday_Hours_1_09fc1fb574.png
- 2026-12-18T16:03:52Z — HTTP 200 — https://dtokjwo2y5tee.cloudfront.net/December_2026_FM_HH_1caa98ab04.png
- 2026-12-18T15:55:07Z à 2026-12-18T15:55:52Z — HTTP 200 — 24 fichiers de script publics de la page des calculateurs, sous https://fusionmarkets.com/_next/static/chunks/ : 0n9pszdcwhya_.js, 3xjx5m2ev7vhx.js, 03n7y45rzgomh.js, 05ldovh4knshs.js, 0cz1d0mv5g_q7.js, 0l_6xan97fpyr.js, 0nkzg1pppbkp3.js, 0sm-0d_yjp06g.js, 1481be8qfg95q.js, 19xty7_w18n2w.js, 1i1rxy07nl5p_.js, 1jlx2hcgcmlbp.js, 1kdd5xblbspu6.js, 1tp6vv4cpgo7_.js, 1zka7lybf4m0c.js, 217zddxkw7myw.js, 28mdb008bjl05.js, 2iytyfjfvr3d8.js, 2jxn3rdkf4gzj.js, 2obnbihd0__xi.js, 3dq3sv3vh61kf.js, 3el3rgop21b4_.js, 3slrrstmxpz80.js, turbopack-2u1d16houkiyo.js
- 2026-12-18T15:58:33Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/symbol
- 2026-12-18T15:59:06Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=NAS100&baseCurrency=usd&volumeInLots=1
- 2026-12-18T15:59:11Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=NAS100&baseCurrency=usd&volumeInLots=1
- 2026-12-18T15:59:16Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/margin?symbol=NAS100&baseCurrency=usd&volumeInLots=1&leverage=100
- 2026-12-18T15:59:35Z — HTTP 502 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=NAS100&baseCurrency=usd&volumeInLots=2
- 2026-12-18T15:59:39Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=NAS100&baseCurrency=eur&volumeInLots=1
- 2026-12-18T15:59:42Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=EURUSD&baseCurrency=usd&volumeInLots=1
- 2026-12-18T15:59:44Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=NAS100&baseCurrency=usd&volumeInLots=2
- 2026-12-18T16:00:06Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=US500&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:11Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=US500&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:16Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=US30&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:21Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=US30&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:26Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=GER40&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:30Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=GER40&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:35Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=UK100&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:39Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=UK100&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:45Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=FRA40&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:49Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=FRA40&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:54Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=EUSTX50&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:00:59Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=EUSTX50&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:03Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=AUS200&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:07Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=AUS200&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:14Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=JPN225&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:17Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=JPN225&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:23Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=HK50&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:28Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=HK50&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:33Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=NETH25&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:38Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=NETH25&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:42Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=CA60&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:46Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=CA60&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:50Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=E35&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:01:55Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=E35&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:02:00Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=CHINAH&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:02:05Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/pip-value?symbol=CHINAH&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:03:02Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=NAS100.r&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:03:08Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/swaps?symbol=GER40.r&baseCurrency=usd&volumeInLots=1
- 2026-12-18T16:03:12Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/margin?symbol=NAS100.r&baseCurrency=usd&volumeInLots=1&leverage=500
- 2026-12-18T16:03:20Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/margin?symbol=NAS100&baseCurrency=usd&volumeInLots=1&leverage=500
- 2026-12-18T16:03:23Z — HTTP 200 — https://fusionmarkets.com/api/fm-api/trading-calculators/margin?symbol=JPN225&baseCurrency=usd&volumeInLots=1&leverage=500

Remarques sur ce journal :

- Aucune page n'a été refusée par le proxy (aucun 403 ni 407). Un seul appel a échoué : un « 502: Bad gateway » passager du serveur de données du calculateur ; il n'a pas été relancé.
- Les adresses `https://fusionmarkets.com/api/fm-api/trading-calculators/...` sont celles que la page publique « Trading calculators » appelle elle-même ; aucun compte ni identifiant n'a été utilisé.
- Le journal brut et les copies des pages sont dans le dossier temporaire de la session : `/tmp/claude-0/s/414212951476/scratchpad/fiche-broker/` (fichier `logs/fetch.log`). Ce dossier peut être effacé ; la liste ci-dessus en est la copie durable.

