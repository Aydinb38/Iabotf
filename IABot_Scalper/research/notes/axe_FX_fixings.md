# Axe FX — Fixings de change : le « W » du dollar autour de Tokyo 9:55, BCE / WM-R 14:00 et Londres 16:00. Règles pré-enregistrables pour EURUSD et USDJPY

- Date : 2026-12-12
- Axe : `FX_fixings` (hypothèse du 2e cycle, pré-enregistrée).
- Contexte :
  - EA MetaTrader 5 intrajournalier sur compte particulier Fusion Markets (entité UE), compte « Zero ».
  - EURUSD : spread moyen ≈ 0,03 pip, commission 4,50 USD par lot aller-retour. Coût total aller-retour ≈ 0,5–0,7 pb glissement compris (hypothèse de cadrage du projet).
  - Détention minimale contractuelle : 5 minutes.
  - Le 1er cycle (indices actions intrajournaliers) a échoué hors échantillon.
  - **Les règles ci-dessous viennent de la littérature seule. Elles sont fixées avant tout regard sur nos données.**
- Méthode :
  - Lecture des documents originaux : PDF de working papers et de manuscrits acceptés, textes officiels. Texte extrait localement avec pdftotext.
  - Calculs de contrôle en Python, avec la base de fuseaux horaires IANA.
  - Aucune donnée de marché du projet n'a été ouverte.
  - Sites qui ont refusé l'accès automatisé (HTTP 403 : Wiley, SSRN, CBS, NBER) : abandonnés, sans contournement.
- Conventions :
  - pb = point de base = 0,01 %. EURUSD entre 1,10 et 1,20 : 1 pip ≈ 0,83–0,91 pb. USDJPY entre 140 et 160 : 1 pip ≈ 0,63–0,71 pb (calcul de l'agent).
  - « Calcul de l'agent » = chiffre que j'ai dérivé de chiffres publiés. Il n'est jamais présenté comme un chiffre des auteurs.
  - Signes de KMW (version JF) : s = log du prix de la devise étrangère en USD. Un rendement négatif signifie que l'USD s'apprécie.
    - EUR : s = log(EURUSD), donc « EUR −3,53 pb » = EURUSD baisse de 3,53 pb.
    - JPY : s = log(1/USDJPY), donc « JPY −1,61 pb » = USDJPY monte de 1,61 pb.
  - ET = heure de New York (America/New_York), heure d'été comprise. CET = heure de Francfort (Europe/Berlin), heure d'été comprise.
  - Statut de lecture : `intégral` = texte et tableaux lus ; `partiel` = sections précisées ; `abstract` = résumé seulement.
  - Notes de qualité :
    - A = revue à comité de lecture, ou document officiel (banque centrale, régulateur, texte légal, institut de métrologie) ;
    - B = working paper académique, ou document de l'administrateur d'indice ;
    - C = réplication de praticien non revue, mais transparente (code et données décrits) ;
    - D = blog ou marketing.

---

## 0. Conclusions en une page

1. **Le motif existe, et il était fort sur 1999–2019** [FX-01].
   - L'USD s'apprécie avant chaque fixing et se déprécie après : c'est le « W ».
   - EUR : −3,53 pb (t −7,25) de 02:00 à 08:15 ET (avant le fixing BCE) ; +2,73 pb (t 6,78) de 11:00 à 17:00 ET (après le fixing de Londres).
   - Renversement « Europe » sur l'EUR : 6,26 pb/jour (t 9,95). Renversement « Tokyo » sur le JPY : 4,76 pb/jour (t 10,12).
   - Le motif se retrouve dans les données fermes : Refinitiv Matching, futures CME, futures ICE.
   - Des expériences naturelles le relient aux fixings eux-mêmes : jours fériés japonais, absence d'heure d'été au Japon, période d'avant la création des fixings.
2. **Il s'use** [FX-01][FX-02].
   - Portefeuille dollar (DOL) en 2014–2019 : avant BCE −1,25 pb (t −2,28) ; après Londres +0,86 pb (t 1,62, non significatif) ; avant Tokyo −0,63 (t −2,64) ; après Tokyo +0,82 (t 2,25).
   - En 1999–2003, les mêmes fenêtres donnaient −3,43 / +2,80 / −1,64 / +2,48.
   - Tokyo : ≈ 5 %/an ou moins depuis 2013, première année négative en 2018. Europe : moins de 5 %/an en 2018–2019.
   - Les sous-périodes par devise (EUR seul, JPY seul) ne sont pas publiées.
3. **Ce que veut dire « la plupart des profits disparaissent »** [FX-02][FX-03][FX-01].
   - Avec 100 % du spread indicatif RTH (≈ 2,7–2,9 pb par aller-retour sur EUR/USD, ≈ 3,6–3,8 pb sur USD/JPY, calcul de l'agent) :
     - Tokyo perd sur l'EUR (−5,14 %/an), la GBP (−6,92) et le JPY (−6,54) ;
     - Europe : EUR ≈ 0 (+1,52 %/an, SR 0,05), GBP −1,51, JPY −18,23.
   - Avec 50 % du spread : Europe EUR 8,64 %/an (SR 1,03), GBP 5,47 (SR 0,60) ; Tokyo EUR 2,65 (SR 0,39), JPY 2,73 (SR 0,29).
   - Un client « preneur de liquidité » sur le marché courtier-client perd sur 2006–2019 : AUD −7,34 pb/jour (t −7,72), GBP −0,98 (t −1,19).
   - Seul l'EUR survit au spread ferme complet des futures CME (2009–2018) : +6,11 %/an, SR 0,65. **Ce résultat vient presque entièrement de la jambe du matin** (avant BCE : 5,53 %/an, SR 0,99 ; après : 0,58 %/an, SR 0,08).
4. **Le coût Fusion** (0,5–0,7 pb par aller-retour) vaut ≈ 17–26 % du spread indicatif RTH sur EUR/USD (calcul de l'agent). C'est mieux que le scénario « 50 % » de KMW.
   - Sur les moyennes 1999–2019, le renversement Europe sur l'EUR rapporterait ≈ 4,9–5,3 pb/jour net.
   - Avec le proxy 2014–2019, il rapporterait ≈ 0,7–1,1 pb/jour net (calcul de l'agent).
5. **Après 2019, la seule réplication trouvée est négative** [FX-25][FX-26] (note C).
   - EURUSD, CFD d'un courtier particulier MT5, janvier 2021 à juillet 2026, 1 170 jours.
   - Brut : −0,43 pip/jour (t −0,31) pour la variante BCE ; +0,04 (t 0,03) pour la variante Londres. Net : −2,87 et −2,40.
   - Des ancres décalées de ±1 à 3 h (placebos) font aussi bien.
   - Deux limites : elle termine la jambe du matin à 08:15 NY (14:15 CET), alors que le retournement est à 14:00 CET depuis juillet 2016 (point 6) ; et elle sort à 17:00 NY, en plein rollover.
6. **Depuis le 1er juillet 2016, le retournement européen est à 14:00 CET** [FX-01, Table VI].
   - C'est l'heure du benchmark WM/Reuters 14:00 CET, et non plus 14:15.
   - EUR, juillet 2016 à décembre 2019 : 13:45–14:00 −1,33 pb (t −6,08) ; 14:00–14:15 +1,04 pb (t 5,93) ; 14:15–14:30 −0,07 (non significatif).
   - Depuis le 1/7/2016, la BCE publie ses cours vers 16:00 CET. Elle les déclare « for information purposes only » et décourage leur usage pour des transactions [FX-20][FX-21].
7. **Le renversement de quelques minutes autour de Londres 16:00 est mort.**
   - Selon la FCA, il décroît sur 2012–2017 et « disparaît à partir de 2015 » [FX-16].
   - Confirmé sur 2015–2023, avec des exceptions surtout en 2020–2021 [FX-18].
   - Moins de 0,5 pb juste après le fixing en 2010–2013 [FX-17].
   - La fenêtre WM/R est passée le 15/02/2015 de 1 min (15:59:30–16:00:30) à 5 min (15:57:30–16:02:30, heure de Londres).
   - La stratégie contrarienne de fin de mois d'Evans supposait une entrée gratuite au prix du fixing, avec l'ancienne fenêtre [FX-15].
   - L'effet de fin de mois de Melvin–Prins (72 % du mouvement de 15:00–16:00 annulé avant midi le lendemain, 2004–2012) oblige à garder la position la nuit [FX-13].
8. **Tokyo.**
   - Jour férié japonais = pas de fixing = pas de renversement : JPY 1,31 pb (t 0,92), contre 4,97 (t 10,12) les jours ouvrés [FX-01, Table V].
   - Micro-stratégie d'Ito & Yamada [FX-11] : long USDJPY pendant les 5 min avant 9:55 JST, short pendant les 5 min après. Gain brut moyen de 1,8 pb (EBS, 1999–2013).
   - Le gain est plus fort les jours « gotobi » (5, 10, 15, 20, 25, 30) et en fin de mois, mais seulement montré en figure, pas chiffré.
   - Deux allers-retours par jour, donc point mort ≈ 0,9 pb par aller-retour. Des jambes de 5 min pile sont à la limite de la détention minimale de 5 min.
9. **Fusion** [FX-28].
   - Heure serveur = New York + 7 h (GMT+2, et GMT+3 pendant l'heure d'été US).
   - Pause FX quotidienne : 23:59–00:02 serveur, soit 16:59–17:02 à New York.
   - **La sortie à 17:00 NY de KMW est donc impossible pile à l'heure.** De plus, les spreads sont au plus haut vers 17:00 ET [FX-03].
   - KMW ferment eux-mêmes la jambe d'après Londres à 16:00 ET dans leur test de coûts [FX-01, Table X].
10. **Heure d'été.**
    - États-Unis : du 2e dimanche de mars au 1er dimanche de novembre [FX-23]. UE : du dernier dimanche de mars au dernier dimanche d'octobre, à 01:00 GMT [FX-24]. Japon : pas d'heure d'été [FX-01].
    - Il y a donc 3 à 4 semaines par an où les ancres européennes sont décalées d'1 h en heure de New York et en heure serveur : 2 à 3 semaines en mars, 1 semaine fin octobre / début novembre.
    - Pendant ces semaines, les annonces US de 8:30 ET [FX-01][FX-11] tombent à 13:30 CET, **à l'intérieur** de la jambe courte du matin.
11. **BCE** [FX-22].
    - Décisions de politique monétaire publiées à 13:45 CET jusqu'au 20/07/2022, puis à 14:15 CET depuis le 21/07/2022 (conférence de presse à 14:45).
    - Elles tombent dans les fenêtres de 15 minutes autour de 14:00. Il faut donc exclure ces ≈ 8 jours par an de la règle (c), par un filtre pré-enregistré.
12. **Puissance statistique** (calcul de l'agent, à partir des t publiés).
    - Si l'effet est au niveau de 2014–2019, les jambes de plusieurs heures demandent de ≈ 9 000 à plus de 100 000 jours pour atteindre t = 2 net. Elles sont donc pratiquement intestables sur nos données.
    - La micro-paire autour de 14:00 CET (effet de 2016–2019) demanderait ≈ 150–300 jours.
13. **Décision proposée pour le pré-enregistrement** (détail au §5) :
    - **règle principale (c)** : EURUSD, short 13:45–14:00 Europe/Berlin, puis long 14:00–14:15. Brut 2,37 pb/jour (2016–2019). Point mort ≈ 1,2 pb par aller-retour.
    - **règle secondaire (a′)** : jambe du matin seule, short EURUSD 08:00–14:00 Europe/Berlin. Brut 3,53 pb (1999–2019), ou ≈ 1,25 pb (proxy 2014–2019).
    - **règle (b′)** : USDJPY, jambe d'après Tokyo seule, short de 09:55 Asia/Tokyo à 08:00 Europe/Berlin, jours ouvrés japonais seulement. Brut 3,15 pb, ou ≈ 0,82 pb (proxy récent).
    - **à ne pas retenir** :
      - jambe d'après Londres jusqu'à 17:00 NY (rollover ; non significative en 2014–2019) ;
      - scalping autour de 16:00 Londres ;
      - stratégie de fin de mois sur 16:00 ;
      - micro-stratégie de Tokyo en 5 + 5 minutes (marge trop mince, conflit avec la détention minimale).

---

## 1. Sources (ouvertes et lues dans cette session)

| ID | Source | Type | Note | Lecture | URL |
|---|---|---|---|---|---|
| FX-01 | Krohn, Mueller, Whelan, « Foreign Exchange Fixings and Returns Around the Clock », manuscrit accepté (« Journal of Finance forthcoming »). Publié au JF 79(1), 2024, p. 541–578, DOI 10.1111/jofi.13306 | Article revu | A | intégral (texte + tableaux). Internet Appendix non obtenu | https://wrap.warwick.ac.uk/id/eprint/177333/1/WRAP-foreign-exchange-fixings-returns-around-clock-Mueller-2023.pdf (notice : https://wrap.warwick.ac.uk/id/eprint/177333) |
| FX-02 | Idem, Banque du Canada, Staff Working Paper 2021-48 (oct. 2021) | WP de banque centrale | B | intégral | https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf |
| FX-03 | Idem, version INSEAD (juin 2020), échantillon 1999–2018 | WP | B | partiel (intro, liquidité, coûts, Table 8) | https://sites.insead.edu/facultyresearch/research/file.cfm?fid=66802 |
| FX-04 | Idem, version VSFX Vienne (juillet 2022) | WP | B | partiel (vérification) | https://www.wu.ac.at/fileadmin/wu/d/ri/isk/VSFX_2022/Paper/Session_III_1a_Krohn__foreign_Exchange_Fixings_Returns_Around_The_Clock_0712.pdf |
| FX-05 | Idem, version Paris December (mai 2022) | WP | B | partiel (vérification ; pas d'annexe) | https://www.paris-december.eu/sites/default/files/papers/2022/1868_phmueller_2022_complete.pdf |
| FX-06 | Breedon & Ranaldo, « Intraday patterns in FX returns and order flow », BNS Working Paper 2011-04 | WP de banque centrale | B | intégral | https://www.snb.ch/public/asset/en/www-snb-ch/publications/research/working-papers/2011/working_paper_2011_04/publications0_en/working_paper_2011_04.n.pdf |
| FX-07 | Idem, Queen Mary WP 694 (avril 2012) | WP | B | intégral | https://www.qmul.ac.uk/sef/media/econ/research/workingpapers/2012/items/wp694.pdf |
| FX-08 | Idem, Journal of Money, Credit and Banking 45(5), 2013, p. 953–965 | Article revu | A | abstract | https://econpapers.repec.org/RePEc:wly:jmoncb:v:45:y:2013:i:5:p:953-965 |
| FX-09 | Ranaldo, « Segmentation and time-of-day patterns in foreign exchange markets », BNS Working Paper 2007-03 | WP de banque centrale | B | partiel (sections 2–3, Table 4) | https://www.snb.ch/public/asset/en/www-snb-ch/publications/research/working-papers/2007/working_paper_2007_03/publications0_en/working_paper_2007_03.n.pdf |
| FX-10 | Idem, Journal of Banking & Finance 33(12), 2009, p. 2199–2206 | Article revu | A | abstract | https://econpapers.repec.org/RePEc:eee:jbfina:v:33:y:2009:i:12:p:2199-2206 |
| FX-11 | Ito & Yamada, « Puzzles in the Forex Tokyo "Fixing": Order Imbalances and Biased Pricing by Banks », Columbia CJEB Working Paper 352 (juin 2016) | WP | B | partiel (sections 2–5, figures 1 et 6) | https://business.columbia.edu/sites/default/files-efs/imce-uploads/Research/Research_Papers/WP_352.Ito-Yamada.Tokyo_Fixing_Puzzles.pdf |
| FX-12 | Ito & Yamada, « Did the reform fix the London fix problem? », Journal of International Money and Finance 80, 2018, p. 75–95 | Article revu | A | abstract | https://econpapers.repec.org/RePEc:eee:jimfin:v:80:y:2018:i:c:p:75-95 |
| FX-13 | Melvin & Prins, « Equity hedging and exchange rates at the London 4pm Fix », WP présenté à l'atelier FX de la BCE (nov. 2013) | WP | B | partiel (données, équations 3–5) | https://ecb.eu/events/pdf/conferences/131216/Third_FX_Workshop_MELVIN_PRINS_Equity%20hedging%20and%20exchange%20rates%20Nov%202013.pdf |
| FX-14 | Idem, Journal of Financial Markets 22, 2015, p. 50–72 | Article revu | A | abstract | https://econpapers.repec.org/RePEc:eee:finmar:v:22:y:2015:i:c:p:50-72 |
| FX-15 | Evans, « Forex Trading and the WMR Fix », MPRA 81583 (sept. 2017), version « forthcoming » au Journal of Banking & Finance (2018) | Version auteur d'un article revu | A/B | partiel (données, section stratégies, Table 6) | https://mpra.ub.uni-muenchen.de/81583/1/MPRA_paper_81583.pdf |
| FX-16 | FCA Occasional Paper 46, « Fixing the Fix? Assessing the Effectiveness of the 4pm Fix » (Evans, O'Neill, Rime, Saakvitne, oct. 2018) | Régulateur | A | partiel (résumé exécutif, méthode de la fenêtre) | https://www.fca.org.uk/publication/occasional-papers/occasional-paper-46.pdf |
| FX-17 | Marsh, Panagiotou, Payne, « The WMR Fix and its Impact on Currency Markets » (sept. 2017, conférence Norges Bank) | WP | B | partiel (sections données et dynamique autour du fixing) | https://www.norges-bank.no/contentassets/619c8b75e1ed4ba691e8ad6a006855e6/39-panagiotou---the-wmr-fix-and-its-impact-on-currency-markets-.pdf |
| FX-18 | Benenchia, Galati, Lepone, « To fix or not to fix, the Fix… A pre-registered study », Pacific-Basin Finance Journal 93, 2025, 102652 | Article revu, pré-enregistré | A | partiel (données, analyse de renversement, conclusions) | https://cris.unibo.it/bitstream/11585/1001540/5/1-s2.0-S0927538X24004049-main.pdf |
| FX-19 | LSEG / FTSE Russell, « FX benchmark windows: Finding the balance » (déc. 2026) | Administrateur de l'indice (conflit d'intérêts possible) | B | partiel | https://www.lseg.com/content/dam/ftse-russell/en_us/documents/research/fx-benchmark-windows-finding-the-balance.pdf |
| FX-20 | BCE, page « Euro foreign exchange reference rates » | Officiel | A | partiel (texte de méthode) | https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html |
| FX-21 | BCE, communiqué du 7/12/2015 (heure de publication des cours de référence) | Officiel | A | intégral | https://www.ecb.europa.eu/press/pr/date/2015/html/pr151207.en.html |
| FX-22 | BCE, communiqué du 27/06/2022 (« New times for ECB's monetary policy decisions and press conference ») | Officiel | A | intégral | https://www.ecb.europa.eu/press/pr/date/2022/html/ecb.pr220627~73acedf868.en.html |
| FX-23 | NIST, page « Daylight Saving Time » | Officiel | A | partiel (règle US) | https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst |
| FX-24 | Directive 2000/84/CE (heure d'été dans l'UE) | Texte légal | A | partiel (art. 2–3) | https://eur-lex.europa.eu/eli/dir/2000/84/oj |
| FX-25 | Dépôt GitHub « market-anomaly-replications », README (étude 01, renversement autour des fixings FX) | Réplication de praticien | C | intégral (README) | https://github.com/talalmalikllc-debug/market-anomaly-replications |
| FX-26 | Idem, FINDINGS.md de l'étude 01 | Réplication de praticien | C | intégral | https://github.com/talalmalikllc-debug/market-anomaly-replications/blob/main/01-fx-fixing-reversal/FINDINGS.md |
| FX-27 | Substack « Profiting from FX Fixes » (mars 2025) | Blog | D | partiel (partie gratuite ; résultats payants) | https://defitrading.substack.com/p/profiting-from-fx-fixes |
| FX-28 | Note interne `fusion_markets.md`, qui cite les pages officielles de Fusion, dont https://fusionmarkets.com/Trading/Trading-conditions | Note interne (sources du courtier, non rouvertes ici) | — | intégral (sections 4–5 de la note) | `/home/user/Iabotf/IABot_Scalper/research/notes/fusion_markets.md` |

Renvois internes :
- `axe_SI_science_intraday.md` : fiches SI-07 à SI-10. Elles couvraient KMW, Ranaldo et Melvin–Prins au niveau de l'abstract. La présente note les remplace sur ce sujet.
- `axe_SV_science_validation.md` : fiche SV-15, déclin des anomalies après publication (McLean & Pontiff 2016). Non relue ici.

---

## 2. Krohn, Mueller & Whelan (KMW)

### 2.1 Versions lues
- **FX-01, référence principale.** Manuscrit accepté au Journal of Finance (dépôt WRAP).
  - Résumé (traduit) : « Le dollar US s'apprécie à l'approche des fixings de change et se déprécie ensuite, ce qui dessine un W autour de l'horloge. […] À l'aide d'expériences naturelles, nous montrons que l'existence d'un taux de référence publié détermine le moment des renversements intrajournaliers. »
  - La page Wiley et SSRN (3521370) ont renvoyé 403 : la version publiée n'a pas été lue.
- **FX-02.** Working paper de la Banque du Canada (2021). Mêmes données, mais rendements annualisés en %.
  - Il contient deux tests absents de la version JF : coûts sur EUR, GBP et JPY (Table IX), et régression sur le VIX (Table VIII).
- **FX-03.** Version de juin 2020, échantillon 1999–2018 (5 009 observations).
  - Elle contient un test de coûts sur futures CME (2009–2018) et la description des spreads intrajournaliers.
- **FX-04, FX-05.** Versions de 2022, vérifiées partiellement. Elles sont proches de la version JF.
- **Non obtenu :** l'Internet Appendix (Online Appendix), qui contient les tests calendaires et les jours d'annonces.

### 2.2 Données et convention de cotation [FX-01][FX-02]
- **Source principale :** cotations indicatives bid/ask de Refinitiv Tick History (RTH), de janvier 1999 à décembre 2019, soit 5 264 jours.
  - Rendements = variations du log du milieu de fourchette.
  - Positif = la devise étrangère s'apprécie contre l'USD (note 1 des tableaux de FX-01).
- **Univers :** 9 devises contre USD (AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, SEK), soit ≈ 75 % du volume au comptant selon la BRI 2019 [FX-02].
  - « DOL » = moyenne équipondérée des 9 devises.
- **Données de contrôle** [FX-01, Table III] : forwards RTH, futures CME, futures ICE sur l'indice dollar, VWAP de Refinitiv Matching (juin 2006–décembre 2019).
- **Avant 1999** [FX-01, Table VI] : données Olsen pour 1986–1998.
- **Annualisation :** 5 264 jours / 21 ans = 250,7 jours/an. Les % annualisés du WP valent ≈ 251 × les pb/jour de la version JF. Exemple : EUR avant BCE, −8,87 %/an contre −3,53 pb/jour (calcul de l'agent).

### 2.3 Fenêtres exactes, fuseaux, heure d'été [FX-01, p. 6–10, notes 1–2 des tableaux]
Les trois fixings sont pris en heure locale : Tokyo 9:55, BCE 14:15, Londres 16:00. Toutes les fenêtres sont exprimées en heure de New York, « taking into account daylight saving time ».

| Fenêtre | Début | Fin | Remarques |
|---|---|---|---|
| pré-T | 17:00 ET | 9:55 Tokyo = 19:55 ET en hiver US, 20:55 ET en été US | Le Japon n'a pas d'heure d'été : l'écart New York–Tokyo est de 14 h en hiver et de 13 h en été |
| post-T | 9:55 Tokyo | 02:00 ET = « 8:00 Frankfurt time », début de la journée FX européenne | |
| pré-E | 02:00 ET | 08:15 ET = fixing BCE de 14:15 heure locale | |
| E-L | 08:15 ET | 11:00 ET = fixing de Londres de 16:00 heure locale | Fenêtre retirée des portefeuilles de renversement (« The three-hour period between the two fixes is dropped ») |
| post-L | 11:00 ET | 17:00 ET | 17:00 ET = fin de la journée FX |

- La journée FX new-yorkaise est supposée commencer à 8:00 ET.
- Les annonces macro US tombent habituellement à 8:30 ET, donc pas au même moment que le fixing BCE.
- Note 5 de FX-01 : « il y a quelques semaines dans l'année où l'écart horaire entre New York et Londres et le reste de l'Europe est d'une heure plus court ».
  - Le texte ne détaille pas le traitement des fenêtres européennes pendant ces semaines.
  - La note 2 des tableaux dit seulement que la position est tenue « de 2:00 ET jusqu'au fixing BCE à 14:15 heure locale », puis « du fixing de Londres à 16:00 heure locale jusqu'à 17:00 ET ».
  - Lecture de l'agent : les fixings sont pris en heure locale ; les bornes 02:00 et 17:00 sont en heure de New York.
- Le WP [FX-02] écrit « 9:55 a.m. local time which is 8:55 p.m. ET (or 7:55 p.m. depending on DST) » ; 8:55 p.m. = 20:55 ET. C'est cohérent.

### 2.4 Rendement moyen par fenêtre et par devise (FX-01, Table I ; pb/jour ; t entre parenthèses ; 1999–2019)

| Devise | pré-T | post-T | pré-E | E-L | post-L | Clôture à clôture |
|---|---|---|---|---|---|---|
| AUD | −2,84 (−8,24) | 1,85 (3,94) | −0,41 (−0,78) | −0,05 (−0,11) | 1,93 (3,75) | 0,47 (0,44) |
| CAD | −1,52 (−8,75) | 1,50 (7,14) | −0,77 (−1,94) | −0,41 (−0,89) | 1,55 (3,81) | 0,34 (0,45) |
| CHF | −1,24 (−5,57) | 1,25 (4,93) | −2,55 (−4,19) | 1,27 (2,55) | 2,24 (5,19) | 0,96 (1,00) |
| **EUR** | −1,80 (−8,84) | 2,34 (9,29) | **−3,53 (−7,25)** | 0,63 (1,36) | **2,73 (6,78)** | 0,36 (0,43) |
| GBP | −1,89 (−9,12) | 1,27 (5,03) | −2,31 (−4,65) | 0,42 (1,03) | 2,64 (7,43) | 0,13 (0,17) |
| **JPY** | **−1,61 (−5,88)** | **3,15 (8,22)** | −1,04 (−2,37) | 0,62 (1,43) | −1,16 (−3,03) | −0,04 (−0,04) |
| NOK | −1,94 (−7,52) | 2,95 (9,67) | −1,40 (−2,20) | −2,01 (−3,76) | 2,14 (4,48) | −0,26 (−0,25) |
| NZD | −3,39 (−8,42) | 2,29 (4,00) | −0,35 (−0,61) | 0,56 (1,10) | 1,81 (3,30) | 0,92 (0,84) |
| SEK | −1,80 (−6,53) | 2,16 (7,06) | −3,08 (−4,95) | −0,05 (−0,09) | 2,60 (5,38) | −0,16 (−0,15) |
| DOL | −1,99 (−11,69) | 2,10 (9,19) | −1,68 (−4,51) | 0,14 (0,38) | 1,84 (5,48) | 0,40 (0,58) |

Lecture :
- **EURUSD**
  - Baisse moyenne de 3,53 pb entre l'ouverture européenne et le fixing BCE.
  - Hausse moyenne de 2,73 pb entre le fixing de Londres et 17:00 ET.
  - La période entre les deux fixings (+0,63 pb) n'est pas significative.
- **USDJPY**
  - Hausse de 1,61 pb avant Tokyo, puis baisse de 3,15 pb après.
  - Le yen n'a pas de renversement européen : son post-L est de signe opposé (USDJPY +1,16 pb).
- **Clôture à clôture :** aucune devise ne bouge de plus de 1 pb/jour, et rien n'est significatif. C'est une saisonnalité purement intrajournalière.

### 2.5 Portefeuilles de renversement (FX-01, Table IV ; pb/jour ; 1999–2019)
Définitions :
- « Tokyo » = long USD en pré-T, puis short USD en post-T.
- « Europe » = long USD en pré-E, puis short USD en post-L (E-L exclue).

| Devise | Tokyo : moyenne (t) ; écart-type ; part de jours > 0 | Europe : moyenne (t) ; écart-type ; part de jours > 0 |
|---|---|---|
| AUD | 4,69 (8,03) ; 42,36 ; 0,56 | 2,34 (3,20) ; 53,11 ; 0,51 |
| CAD | 3,02 (10,68) ; 20,52 ; 0,57 | 2,31 (4,01) ; 41,76 ; 0,52 |
| CHF | 2,49 (7,19) ; 25,10 ; 0,55 | 4,79 (6,81) ; 51,09 ; 0,54 |
| **EUR** | 4,14 (12,60) ; 23,85 ; 0,57 | **6,26 (9,95) ; 45,61 ; 0,56** |
| GBP | 3,15 (9,87) ; 23,17 ; 0,56 | 4,95 (7,96) ; 45,15 ; 0,55 |
| **JPY** | **4,76 (10,12) ; 34,14 ; 0,57** | −0,12 (−0,21) ; 42,66 ; 0,51 |
| NOK | 4,89 (11,93) ; 29,75 ; 0,58 | 3,54 (4,51) ; 56,96 ; 0,52 |
| NZD | 5,68 (9,29) ; 44,37 ; 0,56 | 2,16 (2,70) ; 57,95 ; 0,51 |
| SEK | 3,96 (9,56) ; 30,05 ; 0,56 | 5,68 (7,25) ; 56,81 ; 0,55 |
| DOL | 4,09 (14,46) ; 20,50 ; 0,59 | 3,51 (7,03) ; 36,23 ; 0,55 |

- **Indices de rendement total, 1 USD investi en 1999, fin 2019, avant coûts** [FX-02, §IV.B] :
  - Tokyo : JPY « over 12.2 », EUR 8,9, GBP 5,3, DOL 8,6.
  - Europe : EUR 26,9, GBP 13,5, DOL 6,4 ; le JPY perd ≈ 6 %.
- **Fenêtres décalées** [FX-01, Figure 5] : si l'on décale le point de renversement par pas de 5 minutes, le rendement maximal est obtenu exactement au fixing. Il décroît de façon presque monotone avec la distance au fixing.

### 2.6 Stabilité et déclin
Portefeuille dollar par sous-période [FX-01, Table II] (pb/jour, t) :

| Période | pré-T | post-T | pré-E | E-L | post-L |
|---|---|---|---|---|---|
| 1999–2003 | −1,64 (−5,15) | 2,48 (6,63) | −3,43 (−4,84) | 1,32 (1,98) | 2,80 (4,57) |
| 2004–2009 | −2,67 (−6,92) | 2,91 (5,88) | −1,50 (−1,80) | −0,11 (−0,13) | 2,29 (3,09) |
| 2010–2013 | −3,49 (−8,38) | 2,31 (3,87) | −0,35 (−0,40) | 0,11 (0,14) | 1,43 (1,80) |
| **2014–2019** | **−0,63 (−2,64)** | **0,82 (2,25)** | **−1,25 (−2,28)** | −0,60 (−1,02) | **0,86 (1,62)** |

- **Année par année** [FX-02, §IV.B] :
  - les renversements montent à « around 20% per year » (WP), « over 20% per year » (JF), en 2001 et pendant la crise du crédit ;
  - Tokyo est « around 5% or below since 2013 », avec une première année négative en 2018 ;
  - Europe est ≈ 10 %/an après la crise, puis « below 5% during the last two years » (2018–2019).
- **Explications avancées par les auteurs** [FX-01, p. 14–15][FX-02] :
  - du capital d'arbitrage alloué au motif (preuve « anecdotique », selon des conversations avec des traders) ;
  - les réformes après le scandale du fixing de 2013. Les auteurs ajoutent qu'« aucune preuve claire » ne relie le niveau des renversements au scandale ou aux réformes : certains des plus gros renversements européens datent de 2015 et 2016 ;
  - les années faibles coïncident avec une volatilité faible [FX-02].
- **Lacune pour notre décision :** les sous-périodes ne sont publiées que pour DOL. Pour EURUSD et USDJPY, il n'y a pas de chiffre 2014–2019 publié.

### 2.7 Robustesse aux jeux de données (FX-01, Table III ; juin 2006–déc. 2019 ; portefeuille de 6 devises CHF, CAD, EUR, GBP, JPY, SEK ; pb/jour)

| Données | pré-T | post-T | pré-E | E-L | post-L |
|---|---|---|---|---|---|
| RTH comptant | −1,58 (−8,16) | 1,88 (7,32) | −1,65 (−3,73) | −0,04 (−0,10) | 1,20 (3,08) |
| Futures CME | −1,46 (−8,94) | 1,80 (9,37) | −1,64 (−4,76) | 0,11 (0,30) | 0,64 (2,20) |
| Futures ICE (DX) | −1,27 (−3,55) | 1,37 (4,40) | −1,70 (−4,27) | 0,10 (0,26) | 1,12 (3,56) |
| VWAP Refinitiv Matching | −0,87 (−6,12) | 1,18 (5,63) | −1,10 (−2,70) | −0,45 (−1,16) | 1,14 (3,35) |

- Le motif existe dans des prix fermes et transactionnels. Il n'est donc pas un artefact des cotations indicatives.
- Mais il est plus petit : par exemple, pré-E −1,10 en VWAP contre −1,65 en RTH.

### 2.8 Expériences naturelles [FX-01, §V]
- **Japon sans heure d'été :** le pic d'activité et le renversement de Tokyo se déplacent d'une heure en heure de New York quand les États-Unis changent d'heure. C'est attendu si le fixing de 9:55 JST est la cause.
- **Jours fériés japonais** (304 jours, contre 4 958 jours ouvrés ; Table V ; pb/jour) :
  - renversement Tokyo : DOL 0,89 (t 0,76) contre 4,28 (t 14,71) ; JPY 1,31 (0,92) contre 4,97 (10,12) ; EUR 2,26 (1,67) contre 4,26 (12,57) ;
  - le renversement Europe n'est pas plus faible ces jours-là : EUR 8,94 contre 6,09 ; GBP 8,98 contre 4,71.
- **Avant et après la création des fixings** (Londres 1994, BCE 1999) : avant 1999, le point de retournement européen n'est pas « épinglé » à une heure précise (Table VI, panel A).
- **Changement BCE de juillet 2016** [FX-01, Table VI ; 15 minutes ; pb ; t] :

| Période | Devise | 13:45–14:00 CET (07:45–08:00 ET) | 14:00–14:15 CET (08:00–08:15 ET) | 14:15–14:30 CET (08:15–08:30 ET) |
|---|---|---|---|---|
| 02/1986–12/1998 | EUR | −0,05 (−0,47) | 0,50 (3,89) | 0,22 (1,47) |
| 01/2000–06/2016 | EUR | −0,61 (−4,76) | −0,89 (−7,31) | **0,96 (7,53)** |
| | GBP | −0,38 (−3,61) | −0,19 (−1,74) | 0,50 (4,19) |
| | JPY | −0,14 (−1,39) | −0,32 (−2,84) | 0,20 (1,53) |
| **07/2016–12/2019** | **EUR** | **−1,33 (−6,08)** | **1,04 (5,93)** | −0,07 (−0,44) |
| | GBP | −0,33 (−1,48) | 0,97 (3,69) | −0,50 (−2,21) |
| | JPY | −0,36 (−2,34) | 0,51 (3,27) | −0,38 (−1,87) |

Les auteurs relient le panel C au report de la publication BCE à 16:00 CET et au « new WM/Reuters 14:00 CET benchmark which moves the turning point to 8:00 ET ». Les heures CET de ce tableau supposent l'écart habituel de 6 h ; le tableau est donné en ET.

### 2.9 Coûts : ce que « la plupart des profits disparaissent » veut dire, devise par devise

**a) Test du WP** [FX-02, §V et Table IX ; 1999–2019 ; % annualisés ; SR entre crochets]
- Méthode : achat de la devise au prix demandé (ask) et vente au prix offert (bid). Jambes : pré = −s^a(1) + s^b(2) ; post = +s^b(2) − s^a(3). Le test est fait à 100 %, 50 % et 0 % du spread indicatif RTH.
- Fenêtres : Tokyo = long USD 17:00–20:55 ET, puis short 20:55–02:00 ; Europe = long USD 02:00–08:15, puis short 11:00–17:00.

| Fenêtre | Devise | Jambe | 100 % du spread | 50 % | 0 % |
|---|---|---|---|---|---|
| Tokyo | EUR | pré / post / total | −3,51 / −1,63 / −5,14 [total −1,66] | 0,52 / 2,13 / 2,65 [0,39] | 4,55 / 5,89 / 10,44 [2,45] |
| Tokyo | GBP | pré / post / total | 0,29 / −0,58 / −6,92 [−2,19] | 4,18 / 2,96 / 0,51 [−0,18] | 4,75 / 3,18 / 7,94 [1,84] |
| Tokyo | JPY | pré / post / total | −5,52 / −1,02 / −6,54 [−1,42] | −0,73 / 3,46 / 2,73 [0,29] | 4,06 / 7,93 / 12,00 [1,99] |
| Europe | **EUR** | pré / post / total | **2,02 [0,15]** / −0,50 / 1,52 [0,05] | **5,45 [0,76]** / 3,19 / **8,64 [1,03]** | 8,88 [1,37] / 6,88 / 15,75 [2,01] |
| Europe | GBP | pré / post / total | −0,86 / −0,66 / −1,51 [−0,38] | 2,46 / 3,00 / 5,47 [0,60] | 5,79 / 6,66 / 12,45 [1,57] |
| Europe | JPY | pré / post / total | −6,04 / −12,19 / −18,23 [−2,86] | −1,71 / −7,56 / −9,27 [−1,54] | 2,61 / −2,92 / −0,31 [−0,22] |

- **Anomalie :** les lignes GBP / Tokyo à 100 % et 50 % sont incohérentes (la somme des jambes ne donne pas le total). Elles ne sont pas utilisées.
- **Ce que disent les auteurs** [FX-02, p. 34–36] :
  - avec le spread complet, « average returns for most windows turn negative » ;
  - avec 50 % du spread, les rendements sont positifs pour la plupart des fenêtres, avec des Sharpe de 0,12 à 1,03 ;
  - avec 50 % du spread, 1 USD devient 6,08 USD (EUR) ou 3,13 USD (GBP) sur le renversement Europe ; sur Tokyo, il « almost doubles » avec le JPY ou l'EUR, et reste à plat avec la GBP ;
  - conclusion des auteurs : « it is not obvious that this can be exploited by the average trader ».
- **Spreads indicatifs vs spreads réels :** les auteurs citent Cespa, Gargano, Riddiough & Sarno (2021). Selon eux, les spreads indicatifs surestiment les coûts des gros intervenants, et il faudrait les réduire « by up to 75% » [FX-02, p. 33].
- **Spread complet implicite par aller-retour** (calcul de l'agent : écart entre les colonnes 0 % et 100 %, divisé par 250,7) :
  - EUR / Europe : 2,74 pb (jambe pré) et 2,94 pb (jambe post) ;
  - EUR / Tokyo : 3,22 et 3,00 pb ;
  - JPY / Tokyo : 3,82 et 3,57 pb ;
  - GBP / Europe : 2,65 et 2,92 pb.

**b) Version INSEAD** [FX-03, Table 8 ; 1999–2018 ; % annualisés ; SR entre crochets]
- Fenêtres : trade « BCE » sur l'EUR = long USD 02:00–08:15, puis short USD 08:15–17:00 ; trade « Londres » sur la GBP = long USD 02:00–11:00, puis short 11:00–17:00 ; trade Tokyo sur le JPY.
- Résultats :
  - EUR : −0,55 [−0,06] à 100 % ; 6,60 [0,70] à 50 % ; 13,75 [1,47] à 0 % ;
  - GBP : −2,74 [−0,33] ; 4,24 [0,50] ; 11,23 [1,32] ;
  - JPY : −6,13 [−1,12] ; 3,37 [0,60] ; 12,87 [2,33].
- **Futures CME, spread ferme complet, 2009–2018 :**
  - EUR : total 6,11 [0,65] ; **jambe pré 5,53 [0,99]** ; jambe post 0,58 [0,08] ;
  - GBP −4,83 [−0,51] ; JPY −8,82 [−1,27].
  - Le texte donne un Sharpe de 0,61 pour le trade BCE en futures, et la table 0,65. L'introduction parle d'un capital « more than triple » de 1999 à 2018, avec un Sharpe de 0,65.
  - En pb/jour net du spread CME (calcul de l'agent, 251,5 jours/an) : jambe pré ≈ 2,20 ; jambe post ≈ 0,23.

**c) Version JF : preneur ou fournisseur de liquidité** [FX-01, Table X ; 2006–2019 ; pb/jour ; t]
- Le « preneur » (LD) traite sur le marché courtier-client au bid/ask. Le « fournisseur » (LP) s'approvisionne sur le marché interbancaire et sert le client au fixing.
- La jambe post-L est fermée à **16:00 ET**, « due to low liquidity on Reuter's platforms ».

| | AUD LP | AUD LD | GBP LP | GBP LD |
|---|---|---|---|---|
| pré-E | 0,60 (0,87) | −4,51 (−6,59) | 1,89 (2,86) | −0,54 (−0,81) |
| post-L (jusqu'à 16:00 ET) | 1,85 (2,68) | −2,83 (−4,14) | 2,06 (4,61) | −0,44 (−0,98) |
| pré-E + post-L | 2,45 (2,55) | **−7,34 (−7,72)** | 3,95 (4,83) | **−0,98 (−1,19)** |
| pré-L + post-L | 3,08 (2,74) | −6,53 (−5,86) | 4,21 (4,32) | −0,73 (−0,74) |

Les auteurs concluent : « the unconditional return patterns cannot easily be arbitraged in the client market », alors que la fourniture de liquidité est rémunérée.

**d) Synthèse par devise, et position de Fusion**
- **EUR/USD :**
  - au spread indicatif complet : ≈ 0 sur le renversement Europe, mais la jambe du matin reste positive (+2,02 %/an) ;
  - à 50 % : SR 1,03 ;
  - au spread ferme CME complet (2009–2018) : SR 0,65, porté par la jambe du matin.
- **GBP/USD :** négatif au spread complet ; positif à 50 %. Le preneur de liquidité est à ≈ 0 (−0,98 pb, non significatif).
- **USD/JPY :** Tokyo négatif au spread complet ; à 50 %, la jambe post-Tokyo seule est positive (3,46 %/an, SR 0,52) ; en futures CME, fortement négatif. Le renversement Europe est sans objet pour le yen.
- **Fusion :** EURUSD 0,03 pip + 4,50 USD/lot ≈ 0,41 pb hors glissement ; USDJPY 0,06 pip + 4,50 USD/lot ≈ 0,49 pb hors glissement [FX-28] (calcul de l'agent).
  - Avec 0,5–0,7 pb glissement compris, Fusion paie ≈ 17–26 % du spread indicatif RTH d'EUR/USD (calcul de l'agent).
  - Mais ce spread RTH est une moyenne 1999–2019. Le spread de Fusion aux minutes exactes des fixings n'est pas publié.

### 2.10 Variables conditionnelles
- **VIX** [FX-02, Table VIII ; régression en panel avec effets fixes devise ; renversement en pb/jour] :
  - VIX(t−1) : 0,24 (t 9,54) pour Tokyo et 0,14 (t 3,39) pour Europe ; R² ajusté 0,00 ;
  - différentiel de taux (t−1) : 7,91 (t 6,71) pour Tokyo, 3,08 (t 2,31) pour Europe ; rendement actions US : 0,85 (t 3,67) pour Tokyo, 2,84 (t 1,96) pour Europe ;
  - lecture (calcul de l'agent) : un VIX à 30 au lieu de 15 ajoute ≈ 3,6 pb (Tokyo) et ≈ 2,1 pb (Europe) au renversement moyen. Mais le R² nul montre que le VIX n'explique presque rien d'un jour à l'autre.
- **Volatilité FX de la veille × demande de dollars avant le fixing** [FX-01, Table VIII ; AUD et GBP ; 2006–2019 ; renversement Europe en pb] :
  - jours de forte demande de dollars : de 15,99 à 29,96 (AUD) et de 22,12 à 29,40 (GBP), de la volatilité faible à la volatilité forte ;
  - jours de faible demande : −14,60 à −24,89 (AUD) et −11,89 à −23,94 (GBP).
  - Moyenne simple des trois tertiles (calcul de l'agent) : AUD 0,67 (volatilité faible) contre 2,54 (forte) ; GBP 4,27 contre 4,09.
  - Donc **la volatilité seule n'améliore pas nettement le renversement**. C'est le sens de la demande de dollars avant le fixing qui compte, et un particulier ne l'observe pas.
- **Flux d'ordres** [FX-01, Table IX ; VWAP de Refinitiv Matching ; juin 2006–déc. 2019 ; 3 406 obs.] :
  - le rendement après le fixing est régressé sur le flux avant le fixing (en milliards USD) ;
  - AUD : −7,22 (t −2,79) avant BCE, −9,28 (t −5,88) avant Londres ;
  - GBP : −3,54 (t −3,78) et −4,16 (t −5,67) ;
  - R² ajusté 0,30 (AUD) et 0,21 (GBP), surtout grâce au flux contemporain.
- **Calendrier et annonces** [FX-02, §IV.C ; détail dans l'Online Appendix, non lu] :
  - le renversement est positif tous les jours de la semaine, toutes les semaines du mois et tous les mois ;
  - « not driven by an end-of-month equity hedging channel » (Melvin–Prins), ni par la 3e semaine (options), ni par les fins de trimestre ;
  - « virtually no difference » entre tous les jours et les jours sans annonce monétaire ou macro.

### 2.11 Explication économique [FX-01, introduction et §VI.E–F]
- **Mécanisme proposé :** le risque d'inventaire des courtiers (cadre de Grossman & Miller 1988).
  - Les clients ont une demande **inconditionnelle** de dollars aux fixings.
  - Les courtiers montent progressivement leurs prix en streamant leurs cotations avant le fixing, puis le prix se renverse ensuite.
- **Arguments des auteurs :**
  - les renversements sont plus forts quand les déséquilibres d'ordres sont grands et quand l'incertitude est élevée ;
  - la fourniture de liquidité est rémunérée (Table X) ;
  - les annonces ne l'expliquent pas, donc l'asymétrie d'information seule est « an implausible explanation » ;
  - c'est l'existence d'un taux de référence publié qui fixe le moment du renversement (expériences naturelles).

---

## 3. Breedon & Ranaldo (2013) et Ranaldo (2009)

### 3.1 Breedon & Ranaldo [FX-06][FX-07] (JMCB : abstract seulement [FX-08])
- **Données :** prix fermes EBS (transactions et meilleures limites), agrégés en données horaires (bid/ask de fin d'heure), de janvier 1997 à début juin 2007.
  - Paires : EUR/USD, USD/JPY, GBP/USD, EUR/JPY, USD/CHF, AUD/USD.
  - Week-ends exclus du vendredi 24:00 au samedi 24:00 GMT ; jours fériés inclus.
- **Sessions** (Table 1, heure locale) : États-Unis 08:00–16:00 ; Europe 07:00–15:00 (« +5 hours » par rapport à New York) ; Japon 08:00–15:00 ; Australie 10:00–16:00.
  - Le décalage des dates d'heure d'été par rapport à New York est pris en compte.
  - Pour EUR/USD, la session européenne va de 2:00 à 8:00 heure de New York (« 2am to 8am NY time », FX-07). C'est un rendement d'ouverture à ouverture.
  - La session USD va de l'ouverture à la clôture US (08:00–16:00 NY, lecture de l'agent).
- **Résultats** (Table 2 ; rendements log annualisés ; dernière colonne = stratégie au bid/ask EBS) :
  - EUR/USD, session EUR : −0,084** (GARCH −0,095**) ; part de jours > 0 : 0,44 ; stratégie +0,06.
  - EUR/USD, session USD : +0,100** (GARCH +0,111**) ; part de jours > 0 : 0,53 ; stratégie +0,07.
  - Stratégies nettes négatives ailleurs :
    - USD/JPY −0,13 / −0,05 ;
    - GBP/USD −0,12 / −0,08 ;
    - EUR/JPY −0,05 / −0,42 ;
    - USD/CHF −0,08 / −0,02 ;
    - AUD/USD −0,51 / −0,50.
  - Ce que disent les auteurs : « most of these simple time-of-day trading strategies are not profitable when trading costs are included ». Mais EUR/USD a été rentable, « with Sharpe Ratios of 1.3 and 0.9 respectively for the morning short and afternoon long ».
  - Aucun ajustement pour les jours fériés, pour limiter le data-mining.
- **Stabilité :** l'écart entre les sessions est significatif et du bon signe chaque année, sauf en 2004 (Figure 2).
- **Note 6 :** l'USD s'est apprécié contre l'EUR (ou le DM) pendant le férié du 4 juillet lors de 15 des 20 dernières occurrences.
- **Calculs de l'agent** (facteur d'annualisation non précisé, donc ÷ 250 à 260) :
  - brut ≈ 3,2–3,4 pb par trade (session EUR) et 3,8–4,0 pb (session USD) ;
  - coût EBS implicite ≈ 0,9–1,2 pb par aller-retour.
- **Incohérence d'unités :** le texte de FX-07 annonce « −0.88 » et dit que la Table 2 montre « −0.84 », alors que la table imprime −0,084 (rendement annualisé en fraction).

### 3.2 Ranaldo [FX-09] (JBF : abstract seulement [FX-10])
- **Données :** cotations indicatives Reuters FXFX (milieu de fourchette), agrégées en intervalles de 5 minutes.
  - EUR/USD : janvier 1999 à août 2005. CHF/USD et JPY/USD : 1993–2005.
  - Heures en GMT, heure d'été neutralisée (« expressing time in terms of GMT »). Blocs de 4 heures. Annualisation × 260.
- **Constat :** la devise domestique se déprécie pendant ses propres heures de bureau.
  - EUR/USD : l'USD monte de 8:00 à 12:00 GMT ; l'EUR monte de 16:00 à 22:00 GMT.
- **Stratégies EUR/USD** (Table 4) :

| Règle | Moyenne | Écart-type | SR | Point mort | Spread Reuters |
|---|---|---|---|---|---|
| Long USD 8:00–12:00 GMT | 10,32 %/an | 5,12 % | 2,02 | 4,0 pips | 3,1 pips |
| Short USD 16:00–20:00 GMT | 6,39 %/an | 4,63 % | 1,38 | 2,5 pips | 2,9 pips |
| Les deux | 16,71 %/an | 6,95 % | 2,41 | 3,2 pips par aller-retour | — |
| Les deux, le lundi seulement | 19,48 %/an | — | 2,92 | 18,7 pips | — |
| Les deux, le jeudi seulement | 18,01 %/an | — | 2,51 | 17,3 pips | — |

- **JPY/USD :** long USD 0:00–4:00 GMT : 2,73 %/an, SR 0,57, point mort 1,1 pip ; short 12:00–16:00 : 3,97 %, SR 0,78, point mort 1,5 ; les deux : 6,70 %, SR 0,96.
- **Point mort :** c'est le coût maximal avant perte. L'auteur note que les spreads Reuters surestiment les coûts interbancaires.
- **Calcul de l'agent :** ≈ 3,97 pb brut par trade (8–12 GMT) et ≈ 2,46 pb (16–20 GMT).
- **Portage :** « a spot trading position opened after 21:00 GMT of the previous day and closed before 21:00 GMT of the current day pays no interest rates » (note 9).
- **Attention :** des blocs fixes en GMT se décalent d'une heure en heure locale entre l'été et l'hiver. Ce n'est pas la même définition que KMW, dont les fixings sont en heure locale.

---

## 4. Preuves complémentaires et preuves après 2019

### 4.1 BCE : juillet 2016, et heures des décisions de politique monétaire
- **Cours de référence aujourd'hui** [FX-20] :
  - la concertation entre banques centrales « normally takes place around 14:10 CET » ;
  - publication « at around 16:00 CET every working day, except on TARGET closing days » ;
  - « published for information purposes only » ; « Using the rates for transaction purposes is strongly discouraged ».
- **Communiqué du 7/12/2015** [FX-21] :
  - la publication passe « from around 14:30 CET to around 16:00 CET as of 1 July 2016 » ;
  - le calcul reste « based on a point-in-time snapshot at 14:15 CET » ;
  - l'usage pour des transactions est « strongly discouraged ».
- **Selon KMW** [FX-01, p. 6] : « In direct response, Thomson Reuters launched the WM/Reuters 14:00 CET benchmark to target corporates who had previously valued, hedged, and settled cross-border transactions using the ECB fix. »
  - Le communiqué de Thomson Reuters n'a pas pu être lu (l'URL renvoie une page d'index). La méthode exacte du benchmark de 14:00 (fenêtre, sources) n'est donc pas vérifiée.
- **Décisions de politique monétaire** [FX-22] : « Starting from 21 July, monetary policy decisions will be published at 14:15 CET (instead of 13:45) ». Les conférences de presse commencent à 14:45 CET (au lieu de 14:30).
  - Conséquence 1 : sur la période du panel C de KMW (2016–2019), les jours de décision tombaient à 13:45 CET, exactement au début de la fenêtre 13:45–14:00.
  - Conséquence 2 : depuis juillet 2022, la décision tombe à 14:15 CET, exactement à la fin de la fenêtre 14:00–14:15.
  - KMW ne séparent pas ces jours dans la Table VI.
  - Le calendrier BCE liste 8 réunions de politique monétaire pour 2027 (3–4 février, 17–18 mars, 28–29 avril, 9–10 juin, 21–22 juillet, 8–9 septembre, 27–28 octobre, 15–16 décembre ; page https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html, qui ne donne pas les heures).

### 4.2 Londres 16:00 : fenêtre WM/R et renversements de quelques minutes
- **Fenêtre WM/R :**
  - avant le 15/02/2015 : 1 minute, de 3:59:30 à 4:00:30 ;
  - ensuite : 5 minutes, « from 3:57:30 to 4:02:30 London local time » [FX-16] (même description dans FX-01, note 4) ;
  - selon l'administrateur, la fenêtre de 5 minutes a été introduite en 2015 « following client consultation », en cohérence avec les recommandations du FSB de 2014 [FX-19].
- **Ordres « fill-at-fix »** : ils doivent être transmis aux banques avant 15:45 [FX-17].
- **FCA, données 2012–2017** [FX-16] :
  - « short-term price reversals in prices around the fix decrease steadily throughout our sample period, and disappear from 2015 onwards » ;
  - les courtiers traitent moins avant le fixing et plus pendant ; le volume des courtiers ensuite sanctionnés baisse d'un cinquième ; les coûts directs baissent de 5 à 10 % par rapport aux autres heures ;
  - avec la fenêtre plus longue, l'erreur de suivi des utilisateurs du fixing est 2 à 5 fois plus grande ; la robustesse à la manipulation augmente, mais l'impact simulé reste inférieur à 1 pb ;
  - après 2015, spreads affichés et impact prix en hausse, profondeur en baisse ; les traders haute fréquence deviennent plus « agressifs » autour de la fenêtre.
- **Marsh, Panagiotou & Payne, 2010–2013** (Reuters Dealing ; GBP/USD, AUD/USD, NZD/USD) [FX-17] :
  - les jours où l'USD monte entre 15:45 et 16:00, la hausse moyenne est d'environ 6,5 pb (GBP/USD) ;
  - « a tiny reversal […] soon after the Fix of the order of less than one-half of a basis point », avec un léger sous-ajustement sur les 30 minutes suivantes.
- **Ito & Yamada 2018** (abstract) [FX-12] : après la réforme de 2015, le pic de volume dans la fenêtre a disparu. Mais les anomalies de prix persistent, et le trading passif des banques crée une autre prévisibilité.
- **Benenchia, Galati & Lepone 2025** (pré-enregistrée) [FX-18] :
  - carnets d'ordres Refinitiv Matching, EBS et Currenex, du 15/02/2015 au 31/12/2023 ;
  - GBP/USD, EUR/USD, USD/CAD, AUD/USD, NZD/USD, JPY/USD ;
  - corrélation entre la variation des 15 minutes avant et celle des 15 minutes après le fixing : l'absence de dépendance sérielle d'Evans et al. est confirmée « in every quarter […] excluding a few exceptions mainly in 2020 and 2021 » (formulation ambiguë sur le sens des exceptions) ;
  - la fenêtre de 5 minutes reste « broadly effective » ;
  - « In early 2023, $85 billion in trading volume in just one currency pair (GBP/USD) ».
- **LSEG 2026** [FX-19] :
  - modèle de couverture des courtiers avant le fixing (d'après Muhle-Karbe, Oomen & Weber 2025), calibré sur les ticks LSEG Matching de juillet 2024 à juin 2026 (GBP/USD, AUD/USD) ;
  - une fenêtre plus longue ne réduit pas forcément la couverture avant le fixing ;
  - aucune mesure de rendement.
- **À ne pas confondre :** la dérive de KMW après Londres porte sur plusieurs heures (11:00–17:00 ET). Ce n'est pas le renversement de quelques minutes étudié par la FCA et Benenchia. En 2014–2019, la dérive DOL après Londres vaut encore +0,86 pb, mais n'est pas significative (t 1,62).

### 4.3 Fin de mois : Melvin & Prins (2015), Evans (2018)
- **Melvin & Prins** [FX-13] (JFM : abstract [FX-14]) :
  - 10 devises, 2004–2012 ; données intrajournalières du 28/04/2004 au 31/12/2012 ;
  - le rendement de 15:00–16:00 le dernier jour du mois est régressé sur le rendement actions relatif du mois (démoyenné en coupe) : coefficient −0,0142, R² 0,03. Soit « a 10% equity appreciation leads to 14 basis points of currency depreciation » dans l'heure avant le fixing ;
  - le rendement de 16:00 à midi le lendemain est régressé sur celui de 15:00–16:00 : −0,339, plus −0,387 en fin de mois (R² 1,9 %). Donc « 72% of the price movement in the hour leading up to the fix has been reversed before noon of the next day » en fin de mois ;
  - le texte écrit « 1600 GMT », alors que le fixing est à 16:00 heure de Londres ;
  - la stratégie impose de garder la position la nuit. Hors cadre pour un EA intrajournalier.
- **Evans** [FX-15] :
  - 21 paires, 2004–2013, données Gain Capital (« the spread between Gain's bid and ask prices is roughly twice as large as the inside spreads » interbancaires) ; ancienne fenêtre de 1 minute ;
  - stratégie contrarienne de fin de mois : entrer au fixing contre le mouvement des h minutes précédentes et tenir h minutes ;
  - coûts : zéro au fixing (hypothèse d'exécution au prix du fixing), plus un demi-spread EBS à la sortie ;
  - EUR/USD, « annual percent » : 3,965 (h = 15), 0,486 (h = 5), 0,068 (h = 1) ; SR 1,881 / 0,222 / 0,042. JPY/USD et USD/GBP négatifs ;
  - après 2010, pour les paires au meilleur SR avant 2010 : 3,25 % en moyenne ;
  - conversion en pb par trade impossible (base d'annualisation ambiguë pour 12 trades par an) ;
  - non transposable : un particulier ne peut pas être exécuté gratuitement au prix du fixing, la fenêtre a changé en 2015, et la FCA ne voit plus de renversement depuis 2015.
- **KMW :** leurs renversements ne sont pas portés par la fin de mois (§2.10).

### 4.4 Tokyo 9:55 : Ito & Yamada (2016) et les jours « gotobi » [FX-11]
- **Données :** EBS « Level 2 » (USD/JPY, 1999–2005, pas d'une seconde) et « Level 5 » (2006–2013).
- **Mécanique du fixing :**
  - chaque banque fixe son propre taux à partir de ses transactions « at around JST 9:55:00 », sans fenêtre ni formule commune ;
  - annonce à 10:00 JST (GMT 1:00) ;
  - « fixing rates are not available on Japanese national holidays » ;
  - selon KMW, le taux de Tokyo s'applique aussi aux ordres clients passés après 10:00 [FX-01, p. 6].
- **Demande des importateurs :**
  - selon les intervenants, les achats de devises (USD, EUR) par les importateurs dépassent régulièrement les ventes des exportateurs avant le fixing ;
  - c'est « more evident » les jours d'échéance (5, 10, 15, 20, 25, 30 ; « 5th and 10th days ») et le dernier jour ouvré du mois ;
  - « Hedge trades start 30 minutes before the fixing, said one market participant » ;
  - le prix monte légèrement de 9:53 à 9:55, puis baisse après 9:55.
- **Pas de renversement statistique** (corrélation négative avant / après) à Tokyo, contrairement à Londres.
- **Stratégie :**
  - long USD/JPY 5 minutes, puis short 5 minutes, bascule à 00:55 GMT (9:55 JST) ;
  - janvier 1999–décembre 2013, 4 111 jours, 1 % des extrêmes tronqués de chaque côté : moyenne **1,8 pb**, « slightly above the transaction cost from the bid-ask spread » ;
  - la légende de la figure 6 précise : « the transaction cost is not considered » ;
  - le rendement est « particularly high » les 5 et 10 (sauf près de la fin de mois) et en fin de mois. Ce n'est montré qu'en figure, sans chiffre lu.
- **Après 2019 :** aucune mesure quantitative de l'effet gotobi trouvée dans les sources ouvertes. Des pages de courtiers n'ont été vues qu'en extraits de recherche ; elles ne sont pas utilisées.

### 4.5 Réplications et tests de praticiens après 2019
- **Dépôt GitHub, étude 01** [FX-25][FX-26] (note C : transparent mais non revu).
  - Données : EURUSD, CFD d'un seul courtier particulier, barres de 5 minutes MT5 avec colonne de spread. Horodatage du serveur en heure d'Athènes (EET/EEST), converti par la base tz.
    - L'auteur note qu'un décalage fixe de 3 h était faux environ 4 semaines par an (« clock bug » corrigé).
  - Échantillon : du 04/01/2021 au 29/07/2026, n = 1 170 jours.
  - Règles en heure de New York :
    - variante BCE : short 02:00–08:15, puis long 08:15–17:00 ;
    - variante Londres : short 02:00–11:00, puis long 11:00–17:00 ;
    - aucune des deux n'exclut la fenêtre entre les fixings comme KMW, et la jambe de Tokyo n'est pas testée.
  - Brut (pips/jour) : BCE −0,43 (t −0,31) ; Londres +0,04 (t +0,03). Le README attribue au papier un brut d'environ +6 pips/jour.
  - Net :
    - spread seul : −2,87 (t −2,07) et −2,40 (t −1,76) ;
    - avec 3 $/lot : −3,47 et −3,00 ;
    - avec 7 $/lot : −4,27 et −3,80.
  - Spread à la barre du fixing : médiane 0,40 pip, moyenne 1,65, 90e centile 10,0. Distribution bimodale : ≈ 2 points le plus souvent, ≈ 50 points dans ≈ 14 % des barres.
  - Barre de 17:00 NY : spread moyen 2,40 pips, médiane 2,10, volume de ticks au minimum de la journée.
  - Année par année (Londres, pips) : +1,16, −2,80, +3,94, +3,18, −4,38, −1,58. Aucune année n'atteint |t| > 1,4.
  - Test du mécanisme conditionnel : corrélation −0,013 (BCE) et −0,006 (Londres).
  - Placebos (ancre décalée de ±1 à 3 h) aussi bons ou meilleurs.
  - Verdict de l'auteur : effet absent, pas seulement affaibli. Il déconseille de déplacer la sortie de 17:00 pour rendre le net positif (sur-ajustement).
  - **Limites relevées par l'agent :**
    - l'ancre BCE à 08:15 NY (14:15 CET) ignore le passage à 14:00 CET en 2016 [FX-01, Table VI] ;
    - l'ancre en heure de New York décale le fixing d'1 h pendant les semaines de décalage d'heure d'été ;
    - CFD d'un seul courtier ;
    - l'auteur dit lui-même que l'échec montre une non-transposition au marché CFD, pas que le papier est faux.
- **Substack** [FX-27] (note D) : fenêtres de 15 minutes ; sens inverse de la littérature (achat d'EURUSD avant le fixing) ; règle d'heure d'été approximative (« March through November ») ; résultats payants, non lus.
- **Quantpedia :** aucune page trouvée sur ce sujet.

### 4.6 Synthèse du déclin

| Période | Preuve | Ce qu'elle dit |
|---|---|---|
| 1997–2007 | B&R [FX-06] | EUR/USD net positif au bid/ask EBS (SR 1,3 et 0,9) |
| 1999–2005 | Ranaldo [FX-09] | EUR/USD : point mort 2,5–4,0 pips par trade |
| 1999–2013 | Ito & Yamada [FX-11] | Tokyo 5 + 5 min : 1,8 pb brut |
| 1999–2019 | KMW [FX-01] | Motif fort dans toutes les G9 ; net seulement pour les coûts bas |
| 2009–2018 | KMW CME [FX-03] | EUR, jambe du matin nette du spread ferme complet : ≈ 2,2 pb/jour (calcul de l'agent) |
| 2014–2019 | KMW DOL [FX-01] | Effets divisés par 2 à 3 ; post-L non significatif |
| 2015–2023 | FCA, Benenchia [FX-16][FX-18] | Plus de renversement de quelques minutes autour de 16:00 Londres |
| 07/2016–2019 | KMW Table VI [FX-01] | Retournement à 14:00 CET, t ≈ 6 sur l'EUR |
| 2021–2026 | Réplication CFD [FX-26] | Brut ≈ 0 sur EURUSD (ancres 14:15 CET et 17:00 NY) |

---

## 5. Règles pré-enregistrables

### 5.0 Cadre commun à toutes les règles

**Horloge.**
- Calculer chaque ancre dans son fuseau IANA :
  - Europe/Berlin pour l'ouverture européenne (08:00) et le benchmark de 14:00 ;
  - Europe/London pour 16:00 ;
  - America/New_York pour 16:00 et 17:00 NY ;
  - Asia/Tokyo pour 9:55.
- Convertir ensuite en UTC, puis en heure serveur Fusion.
- Heure serveur Fusion = « GMT+2, or GMT+3 during US daylight saving », soit New York + 7 h toute l'année [FX-28].
- Règles d'heure d'été :
  - États-Unis : « begins at 2:00 a.m. on the second Sunday of March », « ends at 2:00 a.m. on the first Sunday of November » [FX-23] ;
  - UE : du dernier dimanche de mars au dernier dimanche d'octobre, à 01:00 GMT [FX-24] ;
  - Japon : pas d'heure d'été [FX-01].

**Table de conversion** (calcul de l'agent, vérifié avec la base tz sur des dates de 2027) :

| Ancre | Fuseau | Heure NY (semaines normales) | Heure serveur (semaines normales) | Heure serveur (semaines de décalage US/UE) |
|---|---|---|---|---|
| 08:00 Francfort | Europe/Berlin | 02:00 | 09:00 | 10:00 |
| 13:45 / 14:00 / 14:15 Francfort | Europe/Berlin | 07:45 / 08:00 / 08:15 | 14:45 / 15:00 / 15:15 | 15:45 / 16:00 / 16:15 |
| 16:00 Londres | Europe/London | 11:00 | 18:00 | 19:00 |
| 16:00 New York | America/New_York | 16:00 | 23:00 | 23:00 |
| 17:00 New York | America/New_York | 17:00 | 00:00 (pause FX 23:59–00:02) | 00:00 |
| 09:50 / 09:55 / 10:00 Tokyo | Asia/Tokyo | 19:50 / 19:55 / 20:00 (hiver US) ; 20:50 / 20:55 / 21:00 (été US) | 02:50 / 02:55 / 03:00 (hiver US) ; 03:50 / 03:55 / 04:00 (été US) | Comme en été US |

Semaines de décalage (calcul de l'agent, base tz) :
- 2016–2018 et 2021–2023 : du 2e dimanche de mars au samedi précédant le dernier dimanche de mars (14 jours), puis du dernier dimanche d'octobre au samedi précédant le 1er dimanche de novembre (7 jours) ;
- 2019, 2020 et 2024–2026 : 21 jours en mars ;
- 2027 : du 14 au 27 mars, et du 31 octobre au 6 novembre.

**Calendrier.**
- Jours ouvrés seulement. Le FX Fusion est fermé le 25/12 et le 01/01 [FX-28].
- Règles (a) et (c) : exclure les jours de fermeture TARGET (pas de cours BCE [FX-20] ; liste à importer depuis la BCE).
- Règle (c) : exclure en plus les jours de décision de politique monétaire BCE [FX-22]. C'est un filtre motivé par les heures de publication, pas par les données.
- Règle (b) : exclure les jours fériés nationaux japonais (pas de fixing [FX-11] ; renversement nul [FX-01, Table V] ; calendrier officiel à importer).
- Ne **pas** filtrer les fins de mois ni les jours d'annonces dans le test principal : KMW ne trouvent pas d'effet. Les marquer et les rapporter à part.

**Exécution.**
- Ordres au marché à la seconde :00 des heures prévues. Notionnel constant.
- Pas de stop dans le test d'hypothèse, comme KMW. En production, seulement un stop de catastrophe fixé à l'avance.

**Coûts dans le backtest.**
- Spread réel tick par tick + 4,50 USD/lot aller-retour + glissement.
- Sensibilité à 0,5 / 0,7 / 1,0 pb par aller-retour.
- **Avant tout test de rendement**, mesurer sur nos ticks le spread de Fusion aux minutes exactes des ancres (13:45, 14:00, 14:15 Berlin ; 9:55 Tokyo ; 16:00 Londres ; 16:00–17:02 NY), sans regarder les rendements.

**Échantillon.** Données Fusion à partir du 01/01/2020, postérieures à l'échantillon de KMW (fin 2019) et jamais regardées.

**Critère proposé** (à figer avant le test) :
- moyenne nette par jour > 0 avec t ≥ 2 (Newey-West), sur toute la période ;
- et moyenne brute ≥ 50 % du chiffre de la littérature pour la même fenêtre ;
- sinon, rejet de la règle, sans ré-optimisation des heures.

### 5.1 Règle (a) — EURUSD « Europe » (KMW, version littérale)
**Définition (FX-01, note 2 des tableaux, plus l'ancre de 2016 de la Table VI)**
- **Jambe 1, short EURUSD (long USD) :**
  - de 08:00 Europe/Berlin (= 02:00 ET hors semaines de décalage) jusqu'au fixing européen ;
  - fixing = **14:00 Europe/Berlin pour les données postérieures au 01/07/2016** [FX-01, Table VI] ; KMW utilisent 14:15 sur 1999–2019 ;
  - en heure serveur : 09:00 → 15:00 (semaines de décalage : 10:00 → 16:00).
- **Neutre** de 14:00 Berlin à 16:00 Londres.
- **Jambe 2, long EURUSD :**
  - de 16:00 Europe/London jusqu'à 17:00 America/New_York dans KMW ;
  - **version Fusion : sortie à 16:00 America/New_York.** Raisons : précédent de KMW eux-mêmes (Table X) ; pause FX 16:59–17:02 NY ; spreads au plus haut vers 17:00 ET [FX-03] ; spread moyen de 2,40 pips à la barre de 17:00 NY chez un autre courtier [FX-26] ;
  - en heure serveur : 18:00 → 23:00 (semaines de décalage : 19:00 → 23:00).

**Edge brut attendu par trade**
- Jambe 1 : 3,53 pb (t 7,25 ; 1999–2019 ; jusqu'à 14:15). Proxy 2014–2019 (DOL) : 1,25 pb (t 2,28). Pas de chiffre EUR récent publié.
- Jambe 2 : 2,73 pb (t 6,78 ; jusqu'à 17:00 ET). Proxy 2014–2019 (DOL) : 0,86 pb (t 1,62). Le brut avec une sortie à 16:00 ET n'est pas publié.
- Après 2019 (C) : brut ≈ 0 sur les deux variantes testées [FX-26].

**Point mort par aller-retour** = brut de la jambe : ≈ 3,5 pb et ≈ 2,7 pb sur l'échantillon complet ; ≈ 1,25 pb et ≈ 0,86 pb sur le proxy récent.

**Net attendu chez Fusion** (calcul de l'agent, 0,5–0,7 pb par aller-retour) :
- échantillon complet : ≈ 4,9–5,3 pb/jour pour les deux jambes ;
- proxy récent : ≈ 0,7–1,1 pb/jour.

**Écart-type et puissance** (calcul de l'agent, déduits des t sur 5 264 jours) :
- écart-type : ≈ 35 pb (jambe 1) et ≈ 29 pb (jambe 2) par jour ;
- t = 2 net avec l'effet de l'échantillon complet : ≈ 580 jours (jambe 1) et ≈ 750 jours (jambe 2) ;
- avec le proxy récent : ≈ 8 900–16 500 jours (jambe 1) et ≈ 26 000–133 000 jours (jambe 2) ;
- donc pratiquement intestable si l'effet a décliné comme le portefeuille DOL.

**Variante (a′), jambe 1 seule, à retenir en secondaire :** short EURUSD 08:00 → 14:00 Europe/Berlin. C'est la jambe la plus robuste aux coûts :
- encore +2,02 %/an au spread indicatif complet [FX-02] ;
- +5,53 %/an, SR 0,99, au spread ferme CME complet en 2009–2018 [FX-03] ;
- un seul aller-retour par jour, pas de rollover.

### 5.2 Règle (b) — USDJPY autour du fixing de Tokyo (9:55 JST)
**(b1) KMW, version littérale**
- Long USDJPY de 17:00 America/New_York à 09:55 Asia/Tokyo, puis short USDJPY de 09:55 Asia/Tokyo à 08:00 Europe/Berlin. Jours ouvrés japonais seulement.
- En heure serveur :
  - long 00:00 → 02:55 (hiver US) ou 03:55 (été US). En pratique, l'entrée est possible au plus tôt à 00:02, après la pause ;
  - short 02:55 / 03:55 → 09:00 (10:00 en semaines de décalage).
- Edge brut : jambe pré-T 1,61 pb (t 5,88), jambe post-T 3,15 pb (t 8,22). Renversement 4,76 pb/jour (t 10,12 ; écart-type 34,14).
- Proxy 2014–2019 (DOL) : 0,63 et 0,82 pb.
- Coûts :
  - spread indicatif RTH complet sur JPY ≈ 3,8 et 3,6 pb par aller-retour (calcul de l'agent) ;
  - à 100 % du spread : −6,54 %/an ; à 50 % : 2,73 %/an (SR 0,29) [FX-02] ; futures CME : −8,82 %/an [FX-03].
- **Problème :** l'entrée de 17:00 ET tombe sur le rollover, où les spreads sont au plus haut [FX-03], avec la pause Fusion de 16:59–17:02.

**(b′) Recommandé : jambe post-Tokyo seule**
- Short USDJPY de 09:55:00 Asia/Tokyo à 08:00 Europe/Berlin, jours ouvrés japonais seulement.
- En heure serveur : 02:55 (hiver US) ou 03:55 (été US) → 09:00 (10:00 en semaines de décalage).
- Edge brut : 3,15 pb (t 8,22 ; 1999–2019) ; proxy récent ≈ 0,82 pb (t 2,25).
- Coûts [FX-02, Table IX, jambe post JPY] : −1,02 %/an à 100 % du spread ; 3,46 %/an (SR 0,52) à 50 % ; 7,93 %/an (SR 1,53) à 0 %.
- Point mort = 3,15 pb (échantillon complet) ou ≈ 0,8 pb (récent).
- Net attendu chez Fusion (calcul de l'agent, coût USDJPY ≈ 0,49 pb hors glissement) : ≈ 2,5–2,65 pb sur l'échantillon complet ; ≈ 0,1–0,3 pb sur le proxy récent.
- Puissance (calcul de l'agent ; écart-type ≈ 28 pb/jour) : t = 2 net en ≈ 480 jours avec l'effet complet, mais ≈ 30 000 jours ou plus avec le proxy récent.

**(b3) Micro-stratégie d'Ito & Yamada (exploratoire, non recommandée)**
- Long USDJPY de 09:50:00 à 09:55:00 JST, puis short de 09:55:00 à 10:00:00 JST.
- En heure serveur : 02:50 / 02:55 / 03:00 (hiver US) ou 03:50 / 03:55 / 04:00 (été US).
- Brut : 1,8 pb par jour pour la paire (EBS, 1999–2013) [FX-11], plus fort les jours gotobi et en fin de mois (non chiffré).
- Point mort ≈ 0,9 pb par aller-retour (deux allers-retours). Net Fusion ≈ 0,4–0,8 pb/jour avant usure et avant le coût réel à 9:55 (calcul de l'agent).
- Jambes de 5 min pile : pour respecter la détention minimale, il faudrait par exemple entrer à 09:49:30 et sortir à 10:00:30. C'est une déviation de l'agent, à déclarer.
- Aucune preuve après 2013.

### 5.3 Règle (c) — variante la plus forte : EURUSD autour du benchmark de 14:00 CET (règle principale proposée)
**Définition** [FX-01, Table VI, panel C]
- Short EURUSD de 13:45:00 à 14:00:00 Europe/Berlin, puis long EURUSD de 14:00:00 à 14:15:00 Europe/Berlin.
- Jours ouvrés, hors jours de fermeture TARGET et hors jours de décision BCE.
- En heure serveur : 14:45 → 15:00 → 15:15 (semaines de décalage : 15:45 → 16:00 → 16:15).

**Edge brut attendu** (juillet 2016–décembre 2019)
- Short : 1,33 pb (t −6,08). Long : 1,04 pb (t 5,93). Total : 2,37 pb/jour.
- Pour comparaison : GBP 0,33 (non significatif) + 0,97 (t 3,69) ; JPY (en USDJPY) +0,36 (t −2,34 en convention KMW) puis −0,51 (t 3,27).

**Point mort par aller-retour :** 1,33 pb (short) et 1,04 pb (long), soit ≈ 1,2 pb en moyenne. En pips, à 1,17 : ≈ 1,6 et ≈ 1,2 pip (calcul de l'agent).

**Net attendu chez Fusion** (calcul de l'agent) : ≈ 0,97–1,37 pb/jour.

**Écart-type et puissance** (calcul de l'agent ; ≈ 913 jours de semaine de juillet 2016 à décembre 2019) :
- écart-type ≈ 6,6 pb (short) et ≈ 5,3 pb (long) par trade ;
- en supposant les deux jambes indépendantes, t = 2 net est atteint en ≈ 150–300 jours ouvrés, soit un test décisif en 1 à 1,5 an de données Fusion postérieures à 2019 ;
- Sharpe annualisé net ≈ 1,8–2,6, si l'effet de 2016–2019 persiste. C'est une borne haute, et non une prévision.

**Pourquoi c'est la variante la plus forte :**
- la preuve revue la plus récente (jusqu'à fin 2019) avec t ≈ 6 ;
- une exposition de 15 minutes, donc un risque par trade ≈ 5 à 7 fois plus petit que les jambes de plusieurs heures ;
- pas de rollover, et une durée ≥ 5 minutes ;
- un mécanisme explicite (demande de couverture des entreprises, passée du fixing BCE au benchmark WM/R de 14:00) ;
- une seule heure d'ancrage, imposée par un changement institutionnel daté.

**Faiblesses :**
- un seul tableau, 3,5 ans de données, conçu comme diagnostic et non comme stratégie ;
- milieux de fourchette indicatifs (Olsen / RTH) ;
- aucune preuve après 2019 ;
- les décisions BCE de 13:45 CET sont incluses dans le panel C ;
- la méthode du benchmark de 14:00 n'a pas été vérifiée ;
- la fenêtre a été choisie parmi 3 fenêtres × 3 devises × 3 périodes, mais l'hypothèse du retournement à 14:00 était dictée par l'institution.

**Variante (c-bis), robuste sur longue période :** la règle (a′) du §5.1, short 08:00 → 14:00 Berlin. Elle contient le segment 13:45–14:00 de (c). Ne pas faire tourner (a′) et (c) en même temps sur le même compte de test : le segment 13:45–14:00 serait compté deux fois.

### 5.4 Tableau récapitulatif (pb ; coût Fusion 0,5–0,7 pb par aller-retour ; « récent » = proxy DOL 2014–2019, ou 2016–2019 pour (c))

| Règle | Fenêtre (fuseau IANA) | Allers-retours / jour | Brut littérature | Brut récent | Point mort par aller-retour | Net Fusion / jour (calcul) | Jours pour t = 2 net (calcul) | Statut proposé |
|---|---|---|---|---|---|---|---|---|
| (c) EURUSD autour de 14:00 | short 13:45–14:00, long 14:00–14:15 Europe/Berlin | 2 | — | 1,33 + 1,04 (2016–2019) | 1,33 / 1,04 | 0,97–1,37 | ≈ 150–300 | **Principale** |
| (a′) EURUSD jambe du matin | short 08:00–14:00 Europe/Berlin | 1 | 3,53 (1999–2019) | ≈ 1,25 | 3,53 / ≈ 1,25 | 2,8–3,0 / 0,55–0,75 | ≈ 580 / 8 900–16 500 | Secondaire |
| (a) EURUSD Europe littérale | (a′) + long 16:00 Europe/London → 17:00 NY (Fusion : 16:00 NY) | 2 | 3,53 + 2,73 | ≈ 1,25 + 0,86 | ≈ 3,1 en moyenne / ≈ 1,05 | 4,9–5,3 / 0,7–1,1 | jambe 2 : ≈ 750 / 26 000+ | Rapportée, non décisionnelle |
| (b′) USDJPY après Tokyo | short 09:55 Asia/Tokyo → 08:00 Europe/Berlin | 1 | 3,15 | ≈ 0,82 | 3,15 / ≈ 0,82 | 2,5–2,65 / 0,1–0,3 | ≈ 480 / 30 000+ | Secondaire |
| (b1) USDJPY Tokyo littérale | long 17:00 NY → 09:55 Tokyo, puis (b′) | 2 | 1,61 + 3,15 | ≈ 0,63 + 0,82 | ≈ 2,4 en moyenne / ≈ 0,7 | 3,4–3,8 / 0,05–0,45 | — | Écartée (rollover) |
| (b3) Ito–Yamada | long 09:50–09:55, short 09:55–10:00 Asia/Tokyo | 2 | 1,8 (1999–2013) | — | ≈ 0,9 | 0,4–0,8 avant usure | — | Exploratoire |

### 5.5 Variantes écartées
- **Scalping de quelques minutes autour de 16:00 Londres :** renversements disparus depuis 2015 [FX-16][FX-18] ; < 0,5 pb en 2010–2013 [FX-17].
- **Contrarien de fin de mois sur 16:00 (Evans) :** suppose une exécution gratuite au prix du fixing et l'ancienne fenêtre de 1 minute [FX-15].
- **Melvin–Prins (16:00 → midi le lendemain) :** il faut garder la nuit, la direction dépend des performances actions du mois, et il n'y a pas de test après 2012 [FX-13].
- **Filtres VIX ou volatilité :** effet moyen réel, mais R² ≈ 0 [FX-02]. Sans la demande de dollars, invisible pour un particulier, la volatilité seule n'améliore pas le renversement (§2.10). À ne tester qu'en analyse secondaire.
- **Sessions de Ranaldo et B&R (blocs GMT fixes) :** même phénomène, mais des échantillons arrêtés en 2005–2007, et des fenêtres qui ne suivent pas les fixings en heure locale.
- **Renversement Europe sur USDJPY :** nul (−0,12 pb, t −0,21) [FX-01, Table IV].

---

## 6. Pièges

1. **Fuseau des données.**
   - Le serveur Fusion est en New York + 7 h [FX-28]. Chaque ancre européenne ou japonaise doit être convertie par les règles officielles d'heure d'été [FX-23][FX-24], jamais par un décalage fixe.
   - La réplication GitHub a eu exactement ce bug (décalage fixe de 3 h, faux ≈ 4 semaines par an) [FX-26].
   - MQL5 n'embarque pas la base IANA : coder les règles US / UE et l'absence d'heure d'été au Japon, puis tester la conversion sur les dates de bascule.
2. **Semaines de décalage US / UE** (2 à 3 semaines en mars, 1 semaine en octobre-novembre ; §5.0).
   - Les ancres européennes passent à 03:00 / 09:00 / 12:00 ET (au lieu de 02:00 / 08:00 / 11:00) et à +1 h en heure serveur.
   - Les annonces US de 8:30 ET [FX-01][FX-11] tombent alors à 13:30 CET, dans la jambe (a′).
   - KMW signalent ces semaines sans détailler leur traitement [FX-01, note 5]. Choix pré-enregistré : ancres en heure locale du fixing.
3. **Heure de Tokyo en heure serveur.** Elle change avec l'heure d'été US (02:55 en hiver, 03:55 en été), alors que Tokyo ne change pas.
4. **Jours fériés.**
   - Japon : pas de fixing, renversement nul [FX-01, Table V][FX-11].
   - TARGET : pas de cours BCE [FX-20].
   - États-Unis : flux atypiques (note du 4 juillet de B&R [FX-06]).
   - Fusion : 25/12 et 01/01 fermés ; horaires réduits sur d'autres instruments le 24/12 [FX-28].
   - Les jours de pont et les séances écourtées rendent les volumes atypiques. Les marquer.
5. **Fin de mois.**
   - Les flux de couverture des gérants actions se concentrent sur le fixing de 16:00 du dernier jour [FX-13]. La volatilité avant le fixing y est atypique [FX-15]. Les jours gotobi et la fin de mois renforcent la demande de dollars à Tokyo [FX-11].
   - KMW ne trouvent pas que la fin de mois porte leurs résultats [FX-02].
   - À rapporter à part, sans filtrer après coup.
6. **Jours d'annonces (BCE, FOMC, emploi US).**
   - Décisions BCE : à 13:45 CET jusqu'au 20/07/2022, à 14:15 CET depuis [FX-22]. Elles collent aux fenêtres de la règle (c) : exclusion pré-enregistrée.
   - Emploi et macro US : à 8:30 ET [FX-01][FX-11].
   - Heure des décisions FOMC : non vérifiée dans cette session (à prendre dans le calendrier officiel de la Fed). Elle tombe a priori dans la jambe d'après Londres.
   - KMW ne trouvent « virtually no difference » sur les moyennes sans les jours d'annonces [FX-02].
7. **Rollover de 17:00 NY.**
   - Pause FX Fusion de 16:59 à 17:02 NY [FX-28].
   - Spreads au plus haut vers 17:00 ET, puis en hausse à partir de 14:00 ET [FX-03].
   - Spread moyen de 2,40 pips à la barre de 17:00 chez un autre courtier [FX-26].
   - Toute position encore ouverte au rollover paie le swap du courtier. Aucun portage dans la journée si l'on ouvre après et ferme avant la coupure [FX-09, note 9].
   - D'où la sortie à 16:00 NY (KMW Table X) et le rejet de l'entrée de 17:00 en (b1).
8. **Spreads aux minutes exactes des fixings.**
   - Le spread moyen publié (0,03 pip, semaine du 12 au 16/10/2026 [FX-28]) n'est pas le spread de 13:45–14:15 Berlin, 9:55 Tokyo ou 16:00 Londres.
   - Chez un autre courtier CFD, le spread à la barre du fixing est bimodal (médiane 0,40 pip, 90e centile 10 pips) [FX-26].
   - À mesurer avant le test.
9. **Données indicatives et données CFD.**
   - Les chiffres de KMW viennent de cotations indicatives RTH (et Olsen pour la Table VI). En prix transactionnels, ils sont plus petits [FX-01, Table III].
   - Un flux CFD de courtier peut lisser ou retarder les mouvements autour des fixings. La seule réplication CFD est négative [FX-26].
10. **Ancre BCE de 2016.** Tester 14:15 sur des données d'après juillet 2016 revient à tester l'ancien régime (Table VI).
11. **Fenêtre WM/R de 2015.** Les heures 16:00 et 15:57:30–16:02:30 ne doivent pas servir à des stratégies de quelques minutes (morts depuis 2015). Seule la dérive de plusieurs heures de KMW reste à tester.
12. **Usure après publication.**
    - Le motif est public depuis la version de 2020 (INSEAD [FX-03] ; SSRN 3521370), puis publié au JF en 2024.
    - Les auteurs observent déjà une baisse en fin d'échantillon et du capital d'arbitrage [FX-01][FX-02].
    - Prévoir un effet futur inférieur aux chiffres de 1999–2019 (voir aussi la fiche SV-15 de `axe_SV_science_validation.md`, non relue ici).
13. **Data-snooping.**
    - La littérature a examiné 9 devises × 5 fenêtres × plusieurs fixings et sous-périodes.
    - Notre test : une règle principale (c), une paire (EURUSD), un échantillon défini (2020 et après), un seuil, tout figé avant de regarder.
    - Les variantes (a′) et (b′) sont rapportées comme secondaires et ne servent pas à « sauver » un échec de (c).
14. **Détention minimale de 5 minutes.**
    - Sans objet pour les jambes de plusieurs heures. Respectée par (c), en 15 minutes.
    - Incompatible en pratique avec (b3), dont les jambes font 5 minutes pile.
    - Vérifier que la plateforme mesure la durée à la seconde près, de l'exécution d'entrée à la demande de sortie.
15. **Modèles de coûts de la littérature.**
    - « 50 % du spread » chez KMW correspond à ≈ 1,4–1,5 pb par aller-retour sur EUR/USD (calcul de l'agent), soit plus que le coût Fusion.
    - Mais le spread de Fusion à 16:00–17:00 NY et à 9:55 Tokyo peut être bien supérieur à sa moyenne (pièges 7 et 8).

---

## 7. Sources non obtenues, limites, points à vérifier

- **Non obtenus (accès refusé ou introuvable) :**
  - version publiée de KMW chez Wiley (403) ;
  - SSRN 3521370 (403) ;
  - Internet / Online Appendix de KMW (tests calendaires, jours d'annonces, autres paires) : non trouvé ;
  - page CBS (403) ;
  - transparents BIS (404) ;
  - papier SBFC (404) ;
  - NBER w23327 (Ito & Yamada, 403) ;
  - textes intégraux publiés de B&R (JMCB), Ranaldo (JBF), Melvin–Prins (JFM) et Ito–Yamada 2018 (JIMF) : abstracts seulement.
- **Consultés sans contenu utile :**
  - communiqué Thomson Reuters sur le benchmark de 14:00 (page d'index) ;
  - communiqué FSB du 30/09/2014 (https://www.fsb.org/2014/09/pr_140930/, sans détail sur la fenêtre) ;
  - brouillon d'Evans de 2014 (vérification seulement).
- **Non vérifié :**
  - méthode exacte du benchmark WM/R de 14:00 CET (fenêtre, sources) ;
  - heure des décisions FOMC ;
  - liste des jours de fermeture TARGET ;
  - calendrier des fériés japonais ;
  - heure exacte du swap Fusion ;
  - spreads de Fusion aux ancres.
- **Limites des calculs de l'agent :**
  - écarts-types déduits des t publiés (hypothèse d'erreurs standard simples) ;
  - proxy « récent » = moyennes du portefeuille DOL appliquées à l'EUR ou au JPY (les écarts-types par devise sont plus grands que ceux de DOL) ;
  - indépendance supposée des deux jambes de (c) ;
  - les nombres de jours pour t = 2 sont des ordres de grandeur.
- **Aucune donnée de marché du projet n'a été regardée** pour établir ces règles.
