# Saisonnalité intrajournalière, régimes de marché et annonces économiques — recherche documentaire

Projet ScalpIA. Fichier de sources pour l'étape 3 (réserve d'occasions de scalping) et l'étape 4 (modèle d'IA).
Recherche faite le 18 décembre 2026.

Famille étudiée : saisonnalité des indices par heure et par jour de la semaine (profil en U de la volatilité, effets d'heure, périodicité à 30 minutes, nuit contre journée) ; régimes de marché (calme, tendance, nerveux : détection par la volatilité réalisée, modèles à états cachés, changements de régime) ; effet des annonces économiques programmées (FOMC, CPI, NFP) sur la volatilité, le spread et la prévisibilité à court terme. Question posée : comment un scalpeur doit-il adapter ses règles à l'heure, au régime et au calendrier ?

## Comment lire ce fichier

- Tous les chiffres viennent de sources lues pendant cette session. Pour chaque source, la colonne « Lu » dit ce qui a vraiment été lu. Rien n'a été complété de mémoire. Quand le nom d'un auteur n'apparaissait pas dans le texte lu, c'est écrit.
- Ce sont les chiffres des auteurs, sur leurs marchés. Aucun n'est un résultat de test ScalpIA. Chaque hypothèse doit être mesurée sur les ticks du projet (REGLES §6).
- Aucune règle ne vient de souvenirs de l'histoire des marchés. Chaque règle renvoie à une source : S1, S2, … pour les sources lues dans leur propre texte ; E1, E2, … pour les résumés et les extraits courts.
- Quand un calcul a été fait ici à partir des chiffres d'une source (une conversion d'heure, une division), c'est écrit : « calcul fait ici ».
- Les « faits du projet » viennent de `docs/ETAT.md`, de `docs/recherche/fusion_indices.md`, de `labo/calendrier.py` et des fichiers voisins de ce dossier. Ils sont signalés comme tels. Ce ne sont pas des sources de recherche.
- Les heures sont données dans le fuseau de la source, toujours nommé : heure de New York, heure de Chicago (une heure de moins que New York), heure d'Europe centrale (Paris, Berlin), heure de Londres. Une heure sans fuseau n'existe pas dans ce fichier.
- Vocabulaire :
  - 1 pb (point de base) = 0,01 % du prix. « Brut » = avant frais, « net » = après frais. « Taux de réussite » = part des trades gagnants.
  - « Amplitude » = plus haut moins plus bas sur une durée donnée. « Volatilité » = taille habituelle des variations, sans tenir compte du sens.
  - « Profil horaire » = la volatilité moyenne à chaque heure (ou minute) de la journée. « Profil en U » = forte à l'ouverture, faible à midi, forte à la clôture.
  - « Séance comptant » = les heures où la bourse des actions de l'indice est ouverte (09:30-16:00 à New York pour les indices américains).
  - « Régime » = un état du marché qui dure un certain temps (calme, nerveux, en tendance, sans direction).
  - « Volatilité réalisée » = volatilité mesurée sur les prix passés. « Volatilité implicite » (VIX) = volatilité attendue par le marché des options.
  - « HMM » (modèle de Markov caché) = modèle statistique qui suppose que le marché passe d'un état caché à un autre. Probabilité « filtrée » = calculée avec les seules données passées (honnête). Probabilité « lissée » = calculée avec aussi les données futures (triche involontaire dans un test).
  - « t » = force statistique d'un résultat. Autour de 2 c'est le minimum habituel ; quand on a essayé des centaines de cases, il faut bien plus.
  - « Témoin » = la même mesure refaite là où il ne peut rien y avoir : cases mélangées au hasard, marché rendu aléatoire, filtre tiré au sort. Il montre ce que le hasard seul produit.
  - « Holdout » (test final) = période gardée de côté et regardée une seule fois.
  - « Ratio de variance » = variance des rendements sur q minutes divisée par q fois la variance sur 1 minute. Au-dessous de 1, les mouvements se retournent ; au-dessus, ils se prolongent.
  - « R » = unité de risque : 1 R = la perte prévue si le stop est touché.
  - « FOMC » = décision de taux de la banque centrale américaine. « NFP » = rapport mensuel sur l'emploi américain. « CPI » et « PPI » = indices des prix américains. « ISM » = enquête mensuelle auprès des entreprises.
- Recherche faite : 26 requêtes variées (alphaXiv, Exa, Tavily), puis lecture directe des pages et des PDF (curl, pdftotext). 48 sources lues en entier ou en partie dans leur propre texte, plus 37 résumés ou extraits courts. Les dernières requêtes ne ramenaient plus que des confirmations.

## À retenir en dix points

1. **Ce qui se répète d'un jour à l'autre, c'est la taille des mouvements selon l'heure, pas leur sens.** Toutes les sources sérieuses le disent, de 1992 à 2026, sur futures comme sur CFD (S3, S5, S6, S7, S9, S10, S11).
2. **Le profil horaire est fort et mesurable.** Sur le future S&P 500 : une forme en U dans chacune des trois zones du monde (Asie, Europe, Amérique), de plus en plus ample d'une zone à la suivante (S1) ; l'écart-type par heure vaut 10 à 21 pb la nuit contre 29 à 51 pb pendant la séance américaine (S12) ; l'amplitude moyenne par demi-heure passe de 14,91 points à l'ouverture à 8,41 points à 12:30 puis 12,19 points à 15:30, heure de New York (S9). En Europe le profil n'est pas un U : il décroît jusqu'à 14:30 puis saute à 14:35, 15:35 et 16:05, heure d'Europe centrale, à cause des annonces américaines et de l'ouverture de New York (S6, S29).
3. **Ce profil n'est pas fixe.** Il dépend du niveau de volatilité : en période calme la fin de séance est presque plate, en période nerveuse elle est raide (S2). Il change avec les années (S1, S44), avec les horaires de la bourse (S7), et pour les indices européens il suit l'horloge de New York, pas l'horloge locale (S10). Il faut donc un profil glissant, recalculé sur les dernières semaines.
4. **Aucune heure ni aucun jour ne donne un sens exploitable après frais.** Sur dix CFD d'indices, aucune des 963 fenêtres de 15 et 30 minutes testées n'est positive après frais (S10). Sur le future S&P, la meilleure demi-heure a un t de 1,33 quand des données mélangées au hasard donnent 1,97 en moyenne (S9). Les 22 effets de calendrier testés ne survivent pas au comptage (S22), comme les 9 452 règles de calendrier de la littérature (S21). Le signe de la première heure ne dit rien sur la dernière (S17).
5. **La hausse de nuit est réelle mais inutilisable.** L'heure 02:00-03:00 (New York) rapportait 1,48 pb par jour de 1998 à 2020 ; après le spread le ratio de Sharpe passait de 1,1 à −0,5 (S12). Depuis 2021 cette heure vaut zéro en moyenne (S13). Avec un CFD, le spread et le coût de portage mangent toute la prime (S15, S16).
6. **La « périodicité à 30 minutes » n'existe pas pour un indice.** Elle a été mesurée entre actions (une action par rapport aux autres), et elle est négative après le spread (S20). Sur les futures d'indices le coefficient est même négatif (E2). Les bornes d'horloge (heure ronde, quart d'heure) concentrent l'activité, pas une direction (S28, E24, S10).
7. **Annonces programmées : tout se joue en une à cinq minutes, et le sens ne se prévoit pas.** L'ajustement principal se fait dans la minute (S24) ou dans la barre de 5 minutes (S25). Avant l'annonce le marché est anormalement calme et la liquidité se retire (S27, S28, E13) ; après, la volatilité reste élevée 15 à 40 minutes (S24, S29). Avant le communiqué de la Fed le mouvement vaut 0,67 à 0,86 fois la normale ; dans l'heure qui suit, 2,7 à 3,0 fois (S31). Sur 580 tests de règles autour des annonces, 29 passent le seuil habituel : exactement ce que donne le hasard (S31). Le sens même de la réaction à une bonne nouvelle change selon l'état de l'économie (S25).
8. **Régimes : la taille des mouvements a de la mémoire, leur forme n'en a pas.** L'amplitude d'un jour est corrélée à +0,65 à +0,78 avec celle de la veille (S37, S42, S43). Mais après deux heures de tendance, une tendance suit dans 32,7 % des cas, et après deux heures sans direction dans 33,3 % des cas : le hasard (S39). Un jour de tendance est suivi d'un jour de tendance 30,0 % du temps contre 33,3 % attendus (S37). Basculer vers « le style qui a gagné hier » a perdu 294 894 dollars en douze ans et demi sur le future S&P (S37).
9. **Les détecteurs de régime arrivent en retard, et les tests qui les montrent gagnants trichent souvent sans le vouloir.** Un modèle à états cachés passe d'un Sharpe de 1,84 (ajusté sur tout l'historique) à 0,59 (version honnête), sous le simple achat-conservation à 0,67 (S34). Un filtre sans information qui garde la moitié des trades fait perdre 29 % du Sharpe (S45). Ce qui se prévoit honnêtement, c'est l'amplitude des prochaines heures : erreur typique de 40 % avec « normale de l'heure × activité récente amortie », contre 46 % avec l'heure seule, 64 % avec « comme les deux dernières heures » et 71 % avec l'amplitude journalière moyenne (S11).
10. **Pour ScalpIA** : cette famille ne donne aucune règle de sens gagnante. Elle donne (a) une carte « mouvement attendu contre spread » par minute de la journée, par jour et par régime, pour choisir quand trader et régler stops et objectifs ; (b) des protections : fenêtres d'annonces, heure du roulement, séances creuses ; (c) des variables de contexte pour le modèle d'IA, qui servent à prévoir la taille et le coût, pas le sens ; (d) des tests témoins obligatoires (mélange des cases, marché aléatoire, filtre tiré au sort) et une liste de pièges. Un scalpeur adapte au régime **ses distances, sa taille, son seuil de coût et ses fenêtres d'interdiction** ; les sources ne soutiennent pas l'idée de changer de style (suivre ou contrer) selon un pronostic de régime.

---

## 0) Méthode, vocabulaire et limites

**Requêtes** (26, sur trois moteurs) : forme en U de la volatilité intrajournalière des futures d'indices ; périodicité intrajournalière qui varie dans le temps ; rendement de nuit contre rendement de jour ; périodicité à la demi-heure ; effet « quart d'heure » et bornes d'horloge ; effets du jour de la semaine en intrajournalier ; effets d'heure testés hors échantillon ; annonces macroéconomiques et vitesse d'ajustement ; spread et profondeur autour des annonces ; dérive avant la décision de la Fed ; comportement récent autour de CPI, FOMC et NFP ; détection de régime (HMM, fenêtres glissantes) ; filtres de régime testés par des praticiens ; biais de regard vers le futur des HMM ; saisonnalité intrajournalière des indices européens ; autocorrélation intrajournalière selon la volatilité ; indices asiatiques ; spread des CFD d'indices selon l'heure ; élargissement du spread des CFD pendant les annonces et le roulement ; type de journée (tendance ou range) ; volatilité par jour de semaine et par heure ; plus des recherches ciblées sur deux sites de praticiens qui publient des tests avec coûts et témoins.

**Niveaux de lecture** (colonne « Lu ») :
- « Entier » : tout le texte lu.
- « Larges extraits » : résumé, données, méthode, tableaux de résultats et conclusion lus ; pas chaque page.
- « Extraits » : quelques sections lues dans le document lui-même.
- « Résumé » ou « extrait de moteur » : seulement le résumé, ou des passages renvoyés par le moteur de recherche. Ces sources sont dans la liste E et ne portent jamais seules une hypothèse.

**Fiabilité** (colonne « Fiab. ») :
- « Haute » : article de revue à comité de lecture, document de travail de banque centrale ou de régulateur, auteurs universitaires reconnus.
- « Moyenne » : praticien qui publie données, coûts, témoins et erreurs ; ou document de travail récent non encore publié.
- « Faible » : page commerciale, blog sans méthode vérifiable, simulation sans données réelles.

**Limites de cette recherche** :
- La plupart des études portent sur des **futures** ou des indices comptant, pas sur des CFD. Les seules études sur CFD d'indices lues ici sont celles d'un praticien (S10, S11, S15 à S17, S31, S33, S39 à S41, S47, S48), sur données Dukascopy à la minute, **côté bid seulement** : elles ne voient pas les pointes de spread.
- Plusieurs sources « moyennes » viennent de deux sites de praticiens (un vendeur de données, un vendeur d'algorithmes). Leur intérêt : ils publient surtout des échecs, avec coûts et témoins. Leur limite : pas de relecture par des pairs, et les études complètes en PDF (en allemand pour l'un) n'ont pas été lues, seulement les pages web.
- Les études universitaires les plus solides sont anciennes ou s'arrêtent avant 2021 (S1 à S6, S12, S20 à S29). Les faits de structure (profil horaire, vitesse des annonces) ont été retrouvés dans les sources récentes ; les chiffres exacts, eux, changent avec les années (S1, S13, S30).
- Aucune source ne mesure le spread de Fusion Markets selon l'heure ou autour des annonces. Les pages de comparaison de courtiers lues sont peu fiables (E34).
- Rien n'a été trouvé de solide et récent sur les indices asiatiques (JP225, HK50, AUS200) : un rapport de bourse jusqu'en 2012 (S7) et des résumés anciens (E35).

---

## 1) Sources lues

### Sources lues dans leur propre texte (S)

| N° | Titre, auteurs, année | Marché et période | Lu | Fiab. | Adresse |
|---|---|---|---|---|---|
| S1 | *Intraday Periodic Volatility Curves* — Andersen, Su, Todorov, Zhang, 2023 (document de travail du 24 janvier 2023) | Future E-mini S&P 500, prix toutes les 30 s, 30 nov. 2005 – 30 nov. 2020, 3 379 jours | Larges extraits | Haute | https://www.kellogg.northwestern.edu/faculty/todorov/htm/papers/cal.pdf |
| S2 | *Time-Varying Periodicity in Intraday Volatility* — Andersen, Thyrsgaard, Todorov, 2018 (publié dans JASA) | E-mini S&P 500, 5 min, janv. 2005 – janv. 2015, 2 516 jours | Larges extraits | Haute | https://www.kellogg.northwestern.edu/faculty/todorov/htm/papers/tod.pdf |
| S3 | *Intraday periodicity and volatility persistence in financial markets* — Andersen, Bollerslev, 1997 (J. Empirical Finance 4) | Future S&P 500, 5 min, 1986–1989 | Extraits | Haute | https://finance.martinsewell.com/stylized-facts/volatility/AndersenBollerslev1997b.pdf |
| S4 | *Intraday and interday volatility in the Japanese stock market* — Andersen, Bollerslev, Cai, 2000 | Indice Nikkei 225 comptant, 5 min, 1994–1997 | Larges extraits | Haute | https://public.econ.duke.edu/~boller/Published_Papers/jifmim_00.pdf |
| S5 | *Intraday Patterns in the S&P 500 Index Futures Market* — Ekman, 1992 (J. Futures Markets 12(4)) | Future S&P 500 (criée), chaque changement de prix, 1983–1988 | Entier | Haute, mais ancien | https://repec.udesa.edu.ar/pub/Finanzas/Journals/Journal%20of%20Futures%20Markets/Volume%2012-1992/Issue%204/5915783.pdf |
| S6 | *Intraday Seasonalities and Macroeconomic News Announcements* — Harju, Hussain (lu dans la thèse de Hussain, *Intraday Dynamics of International Equity Markets*, 2009 ; article publié dans European Financial Management, 2011) | Indices comptant CAC 40, DAX, SMI, FTSE 100, 5 min, sept. 2000 – mars 2006 | Larges extraits | Haute | https://helda.helsinki.fi/server/api/core/bitstreams/24a3ddc2-7b70-4519-ab69-09bf6e24c3c3/content |
| S7 | Rapport JPX *Futures & Options Report*, novembre 2018 (en japonais) : périodicité intrajournalière des futures Nikkei 225 — Watanabe, 2018 | Futures Nikkei 225, 5 min, déc. 2009 – nov. 2012 (avant et après la fin de la pause de midi) | Entier | Moyenne à haute | https://www.jpx.co.jp/derivatives/market-report/futures-options-report/archives/nlsgeu000002x3xv-att/rerk1811.pdf |
| S8 | *Volume-driven time-of-day effects in intraday volatility models* — Martins, Virbickaitė, Nguyen, Lopes, 2025 (document de travail 14/2025, université d'Örebro) | Futures S&P 500, Nasdaq 100, euro, pétrole, 5 min, janv. 2016 – août 2024 | Extraits | Moyenne | https://www.oru.se/globalassets/oru-sv/institutioner/hh/workingpapers/workingpapers2025/wp-14-2025.pdf |
| S9 | *The Intraday Clock on the S&P Has Less In It Than Shuffled Data* — tickstream (auteur non nommé), 2026 | Future S&P 500, barres 1 min de la séance comptant, 2 janv. 2014 – 10 sept. 2026, 3 643 séances | Entier | Moyenne | https://tick-stream.xyz/blog/the-intraday-clock-es-sp500 |
| S10 | *Time of day and calendar effects intraday: 6,316 variants* — Krüger (KruegerAlgorithms), 2026 | 15 marchés dont 10 CFD d'indices (DAX, FTSE, CAC, SMI, Dow, Nasdaq, S&P, Japon, Hong Kong, Australie), minute, recherche 2015–2022, test final 2023 – juin 2026 | Entier (page web) | Moyenne | https://kruegeralgorithms.com/en/research/time-of-day-and-calendar-effects-intraday |
| S11 | *Range forecast for the next two hours: holdout confirmed* — Krüger, 2026 | DAX, FTSE 100, Nasdaq 100, S&P 500, Dow, or, EUR/USD ; 423 242 prévisions 2017–2022 et 257 080 en test final 2023 – juin 2026 | Entier (page web) | Moyenne | https://kruegeralgorithms.com/en/research/range-forecast-next-two-hours-time-of-day-holdout-confirmed |
| S12 | *The Overnight Drift* — Boyarchenko, Larsen, Whelan (rapport 917 de la Fed de New York ; publié dans Review of Financial Studies, 2023) | E-mini S&P 500, prix milieu, janv. 1998 – déc. 2020 | Larges extraits | Haute | https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf |
| S13 | *The Disappearing Overnight Drift* — Boyarchenko, Larsen, Whelan, 1er juillet 2026 (blog Liberty Street Economics) | E-mini S&P 500 (et futures Nasdaq, Dow), janv. 2021 – déc. 2025, 1 245 jours | Entier | Haute | https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/ |
| S14 | *The S&P Earns Its Return Overnight, and a Nightly Trade Costs Half of It* — tickstream, 2026 | Future S&P 500, 3 janv. 2014 – 10 sept. 2026, 3 642 séances | Larges extraits | Moyenne | https://tick-stream.xyz/blog/overnight-drift-es-sp500-real-but-not-tradeable |
| S15 | *Overnight effect with CFDs: nets about zero per night* — Krüger, 2026 | SPY, QQQ, DIA et DAX, journalier, 2000–2018 et test final 2019 – oct. 2026 ; coûts d'un CFD | Entier (page web) | Moyenne | https://kruegeralgorithms.com/en/research/overnight-effect-not-tradable-with-cfds |
| S16 | *Pre-FOMC drift overnight: lives on a few nights* — Krüger, 2026 (pré-enregistré le 30 oct. 2026, ajout du 9 nov. 2026) | CFD S&P 500, Nasdaq 100, Dow (et DAX dans l'ajout), minute, 2015–2022 ; ajout jusqu'en 2026 | Entier (page web) | Moyenne | https://kruegeralgorithms.com/en/research/overnight-calendar-effects-pre-fomc-few-nights-no-edge |
| S17 | *First hour vs last hour sign: 48.5 to 50.8% of days* — Krüger, 2026 | CFD DAX, FTSE, CAC, Dow, Nasdaq, S&P ; 2015–2022, test final 2023 – juin 2026 | Entier (page web) | Moyenne | https://kruegeralgorithms.com/en/research/first-hour-vs-last-hour |
| S18 | *Twelve Rule-Session Cells on ES, Twelve Losses, and the One That Looked Like an Exception* — tickstream, 2026 | Future S&P 500, 5 min, 2 janv. 2014 – 10 sept. 2026 ; séances Asie, Londres, New York | Larges extraits | Moyenne | https://tick-stream.xyz/blog/session-audit-es-sp500-asia-london-new-york |
| S19 | *Do Our Strategies Work in Asia and London? We Audited Our Own Book* — tickstream, 2026 | Future Nasdaq 100, 1 min, 23 h par jour, mars 2019 – févr. 2026, 2 089 jours | Extraits (début et méthode) | Moyenne | https://tick-stream.xyz/blog/do-trading-strategies-work-asia-london-session-audit |
| S20 | *Intraday Patterns in the Cross-section of Stock Returns* — Heston, Korajczyk, Sadka, 2010 (J. Finance) | 1 715 actions du NYSE, demi-heures, 2001–2005 | Larges extraits | Haute | https://arxiv.org/abs/1005.3535 |
| S21 | *Dangers of Data-Driven Inference: The Case of Calendar Effects in Stock Returns* — Sullivan, Timmermann, White, 2001 (J. Econometrics) | Dow Jones journalier 1897–1996 ; test sur S&P 500 comptant et futures jusqu'en 1996 | Extraits | Haute | https://escholarship.org/content/qt2z02z6d9/qt2z02z6d9.pdf |
| S22 | *Twenty-Two Calendar Effects on the S&P, and Not One Survives Being Counted* — tickstream, 2026 | Future S&P 500, journalier, 3 janv. 2014 – 10 sept. 2026, 3 223 séances | Larges extraits | Moyenne | https://tick-stream.xyz/blog/calendar-effects-es-sp500-nothing-survives-the-search |
| S23 | *Intraday LeBaron effects* — Bianco, Corsi, Renò, 2009 (PNAS 106(28)) | Future S&P 500, 5 min, 1993–2007, 4 344 jours | Larges extraits | Haute | https://pmc.ncbi.nlm.nih.gov/articles/PMC2710662/ |
| S24 | *How Markets Process Information: News Releases and Volatility* — Ederington, Lee, 1993 (J. Finance 48(4)) | Futures de taux et de change (pas d'indice actions), 1988–1991 | Larges extraits | Haute | https://repec.udesa.edu.ar/pub/Finanzas/Journals/Journal%20of%20Finance/48/4/2329034.pdf |
| S25 | *Real-Time Price Discovery in Global Stock, Bond and Foreign Exchange Markets* — Andersen, Bollerslev, Diebold, Vega, 2006 (document 871 de la Fed ; publié dans J. International Economics, 2007) | Futures S&P 500, FTSE 100, Euro Stoxx 50, 5 min, juil. 1998 – déc. 2002 | Larges extraits | Haute | https://www.federalreserve.gov/pubs/ifdp/2006/871/ifdp871.pdf |
| S26 | *Price drift before U.S. macroeconomic news* — Kurov, Sancetta, Strasser, Wolfe, 2016 (document de travail BCE 1901) | E-mini S&P 500 seconde par seconde, janv. 2008 – mars 2014, 30 annonces | Larges extraits | Haute | https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1901.en.pdf |
| S27 | *Macro News Announcements and Automated Trading* — Haynes, Roberts, 18 déc. 2015 (CFTC) | E-mini S&P 500 autour du rapport sur l'emploi, nov. 2012 – sept. 2015 | Extraits | Haute | https://cftc.gov/idc/groups/public/@economicanalysis/documents/file/oce_macroannouncement.pdf |
| S28 | *Speed, Algorithmic Trading, and Market Quality around Macroeconomic News Announcements* — Scholtus, van Dijk, Frijns, 2012 (Tinbergen DP 2012-121/III ; publié dans J. Banking & Finance, 2014) | ETF SPY sur le NASDAQ, janv. 2009 – déc. 2011, 707 annonces | Extraits | Haute | https://repub.eur.nl/pub/38199/2012-121.pdf |
| S29 | *Using intraday data to gauge financial market responses to Fed and ECB monetary policy decisions* — Andersson, 2007 (document de travail BCE 726) | Futures S&P 500 et Euro Stoxx 50, 5 min, avr. 1999 – mai 2006 | Extraits | Haute | https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp726.pdf |
| S30 | *The disappearing pre-FOMC announcement drift* — Kurov, Wolfe, Gilbert, 2021 (Finance Research Letters 40) | Future S&P 500, sept. 1994 – déc. 2019, 201 réunions | Entier | Haute | https://pmc.ncbi.nlm.nih.gov/articles/PMC7525326 |
| S31 | *FOMC, NFP, CPI and ECB intraday: 580 tests vs chance* — Krüger, 27 sept. 2026 | 11 marchés CFD dont DAX, CAC, FTSE, Dow, Nasdaq, S&P, Japon ; 3 016 événements ; recherche 2015–2022, test final 2023 – juin 2026 | Entier (page web) | Moyenne | https://kruegeralgorithms.com/en/research/macro-events-fomc-nfp-cpi-intraday |
| S32 | *Structural Limits of OHLCV-Based Intraday Momentum Signals in MNQ Futures: A Systematic Falsification Study* — Mesfin, mai 2026 (arXiv 2605.04004) | Micro-future Nasdaq 100, 5 min, 947 jours 2021–2025 | Extraits | Moyenne à faible (auteur indépendant, non relu) | https://arxiv.org/abs/2605.04004 |
| S33 | *Trend days and catalysts: calendar events vs book days* — Krüger, 2026 | CFD DAX, FTSE, Nasdaq, Dow, 2 949 jours, janv. 2015 – juin 2026 | Larges extraits | Faible à moyenne (l'auteur signale que ses gains en R viennent d'une chaîne de test biaisée) | https://kruegeralgorithms.com/en/research/trend-days-need-no-catalyst |
| S34 | *Hidden Markov Model Trading: Regime Detection Only Works When It Sees the Future* — tickstream, 2 juil. 2026 | Future Nasdaq 100, journalier, 2019–2026, 1 727 séances | Entier | Moyenne | https://tick-stream.xyz/blog/hidden-markov-model-trading-regime-detection-backtest |
| S35 | *Filtering vs. Smoothing: Why Backtests Lie About Regime Detection* — Iyer, 26 janv. 2026 (Substack) | Simulation (200 trajectoires), pas de données réelles | Entier | Faible à moyenne | https://kniyer.substack.com/p/regime-detection-part-2-the-latency |
| S36 | *Sliding-Window Detection of Hidden Regimes under Stochastic Switching* — Pambukyan, Nersisyan, 2026 (arXiv 2611.34905) | Théorie | Extraits (résumé et introduction) | Moyenne | https://arxiv.org/abs/2611.34905 |
| S37 | *Trading Yesterday's Winning Style Lost $294,894 on Twelve and a Half Years of ES* — tickstream, 2026 | Future S&P 500, séance comptant, 2 janv. 2014 – 10 sept. 2026, 3 224 séances | Larges extraits | Moyenne | https://tick-stream.xyz/blog/trend-day-or-reversion-day-es-regime-filter |
| S38 | *Can You Tell If Today Is a Trend Day or a Reversion Day? We Tested It on 7 Years of NQ* — tickstream, 2026 | Future Nasdaq 100, 2019–2026, environ 1 900 jours | Presque entier | Moyenne | https://tick-stream.xyz/blog/can-you-predict-trend-vs-reversion-day-nq |
| S39 | *Trend or range regime detector: next hours not predictable* — Krüger, 2026 (pré-enregistré le 16 nov. 2026) | CFD DAX, Nasdaq 100, S&P 500, Dow, or ; bougies 5 min ; 84 689 points de décision 2017–2022 | Entier (page web) | Moyenne | https://kruegeralgorithms.com/en/research/trend-range-regime-detector-next-hours-not-predictable |
| S40 | *Volatility regime: breakouts need high vol, fades low* — Krüger, 2026 (avec notes de correction des 29 sept. et 5 oct. 2026) | CFD DAX, FTSE, Nasdaq, Dow, S&P ; 171 180 trades, 2015 – juin 2026 | Entier (page web) | Moyenne (partie « gains » retirée par l'auteur) | https://kruegeralgorithms.com/en/research/volatility-regime-momentum-vs-fade |
| S41 | *VIX term structure, VVIX, gamma: range not direction* — Krüger, 2026 | SPY, QQQ, DIA journaliers et CFD d'indices ; recherche jusqu'à 2018, test final 2019 – oct. 2026 | Larges extraits | Moyenne | https://kruegeralgorithms.com/en/research/vix-term-structure-vvix-gamma-predict-range-not-direction |
| S42 | *Session Entropy Forecasts S&P Volatility and Still Loses to Yesterday's Volatility* — tickstream, 2026 | Future S&P 500, 3 078 séances, févr. 2014 – sept. 2026 | Larges extraits | Moyenne | https://tick-stream.xyz/blog/market-entropy-vs-realised-volatility-es-sp500 |
| S43 | *Negative Dealer Gamma Runs the S&P's Next Range 1.7 Times Wider and Still Loses to Yesterday's Range* — tickstream, 2026 | Future S&P 500 et options SPY, 1 848 séances, janv. 2019 – mai 2026 | Extraits (début) | Moyenne | https://tick-stream.xyz/blog/dealer-gamma-regime-es-sp500-volatility-not-direction |
| S44 | *Zero-Day Options Went From 8.6% to 53.8% of SPY Option Volume and the Last Hour Got Smaller* — tickstream, 2026 | Future S&P 500, 1 832 séances, janv. 2019 – mai 2026 | Larges extraits | Moyenne | https://tick-stream.xyz/blog/zero-dte-options-did-not-change-the-es-session |
| S45 | *Why Filters Usually Make Trading Strategies Worse* — tickstream, 2026 | Futures Nasdaq 100, S&P 500, or ; plus une simulation | Larges extraits | Moyenne | https://tick-stream.xyz/blog/why-filters-make-trading-strategies-worse |
| S46 | *Does Your Strategy Work Every Year? Testing Regimes* — tickstream, 2026 | Exemples sur futures Nasdaq 100, S&P 500, or | Larges extraits | Moyenne | https://tick-stream.xyz/blog/strategy-regime-stability-every-year-test |
| S47 | *Machine learning for intraday trading: out-of-sample test* — Krüger, 2026 | 10 marchés CFD dont DAX, FTSE, Nasdaq, S&P, Dow, Hong Kong, Japon ; 83 717 lignes, 98 variables ; tests 2018–2022 | Presque entier (page web) | Moyenne | https://kruegeralgorithms.com/en/research/machine-learning-intraday-out-of-sample |
| S48 | *Expected move from VIX1D, VIX9D and VIX compared* — Krüger, 2026 | Indice S&P 500 journalier, 2015–2022 et janv. 2023 – sept. 2026 | Extraits (début et tableau) | Moyenne | https://kruegeralgorithms.com/en/research/expected-move-vix1d-vix9d-vix-shorter-maturity-forecasts-better |

### Résumés et extraits courts (E) — non lus en entier

Ces sources n'ont été lues que par leur résumé ou par des passages renvoyés par le moteur de recherche. Elles complètent ; elles ne portent jamais seules une hypothèse. Quand je n'ai relevé que la revue, sans adresse, c'est écrit.

| N° | Référence | Ce qui a été lu | Adresse ou identifiant relevé |
|---|---|---|---|
| E1 | Bondarenko, Muravyev, *Market Return Around the Clock: A Puzzle*, JFQA 58(3), 2023 | Résumé et extraits du supplément | https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/abs/market-return-around-the-clock-a-puzzle/089E33AC0B4D3B9A02CBA31EDF6505B3 |
| E2 | Baltussen, Da, Lammers, Martens, *Hedging demand and market intraday momentum*, J. Financial Economics, 2021 | Extraits | doi 10.1016/j.jfineco.2021.04.029 |
| E3 | Gao, Han, Li, Zhou, *Market intraday momentum*, J. Financial Economics, 2018 | Résumé | https://www.sciencedirect.com/science/article/abs/pii/S0304405X18301351 |
| E4 | Li, Sakkas, Urquhart, momentum intrajournalier sur 16 marchés, J. Financial Markets, 2021 | Résumé | revue seulement |
| E5 | Rosa, *Understanding intraday momentum strategies*, J. Futures Markets, 2022 | Résumé | doi 10.1002/fut.22375 |
| E6 | Murphy, Thirumalai, J. Financial Research, 2017 (prévisibilité à la même demi-heure) | Résumé | https://onlinelibrary.wiley.com/doi/10.1111/jfir.12131 |
| E7 | Yu, Rentzler, Wolf, 2005 (futures Nasdaq 100, momentum et retournement selon la veille, la nuit, le lundi) | Résumé | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=712168 |
| E8 | Yu et autres, 2011 (indices Dow et Nasdaq, 10 min, 1997–2003) | Extraits de moteur (le PDF n'a pas pu être téléchargé) | https://businessperspectives.org/images/pdf/applications/publishing/templates/article/assets/4128/BBS_en_2011_03_Yu.pdf |
| E9 | Ozenbas, Zamanian, *Day Of The Week Effects In Intra-Day Volatility Patterns Of Equity Markets*, 2011 (actions de New York, Londres, Francfort, Paris ; juillet–décembre 2000) | Résumé et extraits | https://doi.org/10.19030/iber.v5i6.3485 |
| E10 | Buckle, ap Gwilym, Thomas, Woodhams, 1998 (futures FTSE 100, 5 min, nov. 1992 – oct. 1993) | Extraits | revue seulement |
| E11 | Alpha Architect, *Trading Costs Wipe Out the Overnight Return Anomaly* | Un extrait | adresse non relevée |
| E12 | *The Derivative Payoff Bias* (papier de conférence) | Un extrait | adresse non relevée |
| E13 | Lv, Li, Zhou, *Liquidity withdrawal before scheduled macroeconomic announcements*, Economics Letters, 2026 | Résumé et extraits | doi 10.1016/j.econlet.2026.113256 |
| E14 | Rosa, *Walking on thin ice: Market quality around FOMC announcements*, Economics Letters 138, 2016 | Résumé | https://ideas.repec.org/a/eee/ecolet/v138y2016icp5-8.html |
| E15 | Chordia, Green, Kottimukkalur, *Rent Seeking by Low-Latency Traders*, Review of Financial Studies, 2018 | Résumé | https://academic.oup.com/rfs/article-abstract/31/12/4650/4956248 |
| E16 | Aitken et autres, annonces macroéconomiques sur le marché à terme de Sydney, J. Banking & Finance, 2001 | Résumé | https://www.sciencedirect.com/science/article/abs/pii/S0378426600001321 |
| E17 | Erenburg, Lasser, 2009 (ETF Nasdaq autour de 10:00) | Résumé (cité aussi dans S28) | revue seulement |
| E18 | Ryu, Webb, Yu (futures KOSPI 200, janv. 2010 – juin 2014) | Extraits | revue seulement |
| E19 | Bondarenko, Muravyev, *Post-FOMC Announcement Reversal*, 2023 (CDI DR-23-01) | Extraits | https://cdi-icd.org/wp-content/uploads/2023/05/DR-23-01_Muravyev_Bondarenko.pdf |
| E20 | LSEG, *How Markets react to CPI Surprises* | Extraits | https://www.lseg.com/content/dam/data-analytics/en_us/documents/ebooks/lseg-tick-history-research-paper-how-markets-react-to-cpi-surprises.pdf |
| E21 | Hu, Pan, Wang, Zhu, J. Financial Economics, 2022 (rendements avant les annonces) | Résumé | doi 10.1016/j.jfineco.2021.09.015 |
| E22 | Chan, Chan, Karolyi, *Intraday Volatility in the Stock Index and Stock Index Futures Markets*, Review of Financial Studies 4(4), 1991 | Résumé et un extrait | https://repec.udesa.edu.ar/pub/Finanzas/Journals/Review%20of%20Financial%20Studies/1991/Vol.%204%20Issue%204%20-%201991/4233596.pdf |
| E23 | Christensen, Godsill, Turner, *Hidden Markov Models Applied To Intraday Momentum Trading With Side Information*, 2020 | Synthèse alphaXiv seulement (pas le PDF) | https://arxiv.org/abs/2006.08307 |
| E24 | Kim, Hansen, *The Quarter-Hour Effect: Periodic Algorithmic Trading and Return Predictability in Cryptocurrency Futures*, 2026 | Synthèse alphaXiv seulement (pas le PDF) | https://arxiv.org/abs/2607.09426 |
| E25 | Mähleke, mémoire de master (Aalborg) : régimes sur futures Nasdaq à la minute, LSTM contre Transformer | Extraits de moteur | https://projekter.aau.dk/projekter/files/784378028/Masters_Thesis.pdf |
| E26 | *Regime-Concentrated Edge and the Cost of In-Sample Selection* (cassure de canal sur le S&P avec filtre VIX, 19 ans hors échantillon ; auteur non relevé) | Extraits de moteur | https://wangziqiu.com/papers/donchian-post-selection.pdf |
| E27 | Shinde, *Backtesting Pattern Rotation across four setups*, 3 mai 2026 | Extraits de moteur | https://www.anupshinde.com/pattern-rotation-backtested/ |
| E28 | QuantStart, extrait du livre *Advanced Algorithmic Trading* (filtre HMM) | Extraits | https://www.quantstart.com/static/ebooks/aat/sample.pdf |
| E29 | SignalTrace wiki, pages sur les HMM et le biais des probabilités lissées | Extraits | https://www.signaltrace.wiki/markov-model/Models/Hidden-Markov-Model-Regime-Detection |
| E30 | quantrading.space, détection de régime par HMM | Extraits | https://quantrading.space/post.php?slug=regime-detection-hmm |
| E31 | riskhub.org, détection de régime par apprentissage automatique | Extraits | https://riskhub.org/blogs/regime-detection-with-machine-learning |
| E32 | Będowska-Sójka, 2010 et 2013 (CAC 40 et DAX, 5 min, 2007–2011) | Extraits | revue seulement |
| E33 | Bianco, Renò, 2006 (arXiv physics/0610023 et J. Futures Markets) ; Sentana, Wadhwani, 1992 ; Katsikas, 2007 | Résumés | https://arxiv.org/abs/physics/0610023 ; https://onlinelibrary.wiley.com/doi/10.1002/fut.20182 ; https://ideas.repec.org/a/ecj/econjl/v102y1992i411p415-25.html |
| E34 | Pages commerciales sur le spread des CFD d'indices : lowspreadbroker.com, forexspreadcompare.com, tradin.com, vantagemarkets.com, fxnx.com | Extraits de moteur — fiabilité faible | https://lowspreadbroker.com/artigos/lowest-spread-broker-indices ; https://forexspreadcompare.com/artigos/indices-spread-comparison ; https://tradin.com/blog/us30-nas100-trading-hours ; https://fxnx.com/en/blog/how-trade-fomc-day-index-cfds-gaps-spreads-sizing ; https://fxnx.com/en/blog/nas100-trading-hours-session-volatility-gap-risk-mapped |
| E35 | Asie et Australie : Tang, Lui, 2002 ; Fong, Frino, 2001 ; Tang, 1996 ; Aitken, Frino, Jarnecic, 1997 ; Hodgson, 1996 | Résumés | https://www.sciencedirect.com/science/article/abs/pii/S0927538X01000075 (Fong, Frino) ; revues seulement pour les autres |
| E36 | Autres pages de Krüger : dérive de nuit, réplication du momentum intrajournalier, heure d'avant-bourse, réplication de la cassure d'ouverture, « après la clôture européenne », « tenir le FTSE jusqu'à la clôture américaine », « onze ans, deux régimes », « persistance d'un avantage », « cassures de midi » | Extraits de moteur, ou début de page seulement | https://kruegeralgorithms.com/en/research (pages `overnight-drift-long-bias`, `intraday-momentum-paper-replication`, `strong-pre-open-hour-bigger-open-not-smaller`, `opening-range-breakout-paper-replication`, `after-the-eu-close`, `ftse-hold-to-us-close`, `eleven-years-breakout-book-two-regimes`, `edge-persistence-study`, `brunch-lunch-us-breakouts`) |
| E37 | *Components of Intraday Volatility and Their Prediction at Different Sampling Frequencies with Application to DAX and BUND Futures* (auteurs non visibles dans l'extrait) | Extraits de moteur | https://www.iwf.rw.fau.de/files/2016/03/15-2014.pdf |

---

## 2) Ce qu'on y apprend

### 2.1 Le profil horaire de la volatilité sur les indices américains

- **Trois U à la suite sur 24 heures.** Le future S&P 500 cote 22 h 45 par jour. Sur 3 379 jours (2005–2020), la volatilité dessine une forme en U dans chacune des trois zones : Asie, Europe, Amérique. L'ampleur du U « augmente plusieurs fois » de l'Asie à l'Amérique. Les bornes des zones sont 2:00, 8:30, 15:15 et 16:00, heure de Chicago (S1), soit 3:00, 9:30, 16:15 et 17:00, heure de New York (calcul fait ici : New York a une heure d'avance sur Chicago).
- **Écart-type par heure** du future S&P 500, 1998–2020, heure de New York (S12) : 10 à 21 pb par heure la nuit (par exemple 10,3 pb de 23:00 à 24:00 ; 15,8 pb de 02:00 à 03:00) ; 28,8 pb de 08:00 à 09:00 ; 36,1 pb de 09:00 à 10:00 ; 42,3 pb de 10:00 à 11:00 ; 33,0 pb de 11:00 à 12:00 ; 29,2 pb de 12:00 à 13:00 ; 30,5 pb de 13:00 à 14:00 ; 36,8 pb de 14:00 à 15:00 ; 50,8 pb de 15:00 à 16:00 ; 20,9 pb de 16:00 à 17:00 ; 9,2 pb de 17:00 à 18:00. La volatilité des heures américaines fait plus de deux fois celle des heures d'Asie.
- **Amplitude moyenne par demi-heure** du future S&P 500 pendant la séance comptant, 2014–2026, en points d'indice, heure de New York (S9) : 09:30 : 14,91 ; 10:00 : 13,12 ; 10:30 : 11,46 ; 11:00 : 10,44 ; 11:30 : 9,54 ; 12:00 : 8,80 ; 12:30 : 8,41 ; 13:00 : 8,82 ; 13:30 : 8,43 ; 14:00 : 9,46 ; 14:30 : 9,34 ; 15:00 : 9,64 ; 15:30 : 12,19. Le volume suit la même courbe : 163 950 contrats à 09:30, 56 095 à 13:30, 165 104 à 15:30. L'auteur en tire un usage : « un stop réglé pour 14,91 points d'amplitude typique à l'ouverture est trop large de près de moitié à 12:30 ».
- **Plus ancien, même forme.** Future S&P 500, 1986–1989 : la variation absolue moyenne sur 5 minutes passe de 0,095 % le matin à 0,055 % vers midi puis 0,105 % en fin de séance (S3). Future S&P 500, 1983–1988 : même U, avec un recul dans la dernière demi-heure, quand la bourse des actions est déjà fermée (S5). En moyenne 2005–2015, la volatilité à la clôture vaut environ 3 fois celle de l'heure du déjeuner (S2).
- **Par séance, sur le future Nasdaq 100** (2019–2026) : amplitude médiane de 200 points pendant la séance de New York, 104 points pendant celle de Londres, 78 points pendant celle d'Asie ; volume médian de 416 000, 67 000 et 35 000 contrats (S19). Sur le future S&P 500, le volume médian par barre de 5 minutes est de 11 674 contrats à New York, 1 230 à Londres, 452 en Asie (S18).
- **L'activité récente explique une grande part de la volatilité à un moment donné.** Dans un modèle sur futures S&P 500 et Nasdaq 100 (2016–2024), la composante horaire pilotée par le volume récent est la plus grosse part de la variance de la volatilité, « plus de 45 % » pour le Nasdaq ; les prévisions hors échantillon atteignent un R² de 0,65 à 0,75 contre moins de 0,55 pour le meilleur concurrent (S8). Limite pour nous : ce modèle utilise le vrai volume des futures ; un CFD n'a que le nombre de ticks.

### 2.2 En Europe, le profil suit l'horloge de New York

- Sur CAC 40, DAX, SMI et FTSE 100 (indices comptant, 2000–2006), la volatilité n'a pas la forme d'un U. Elle est très haute à l'ouverture, puis **décroît jusqu'à 14:30**, heure d'Europe centrale. Elle **saute à 14:35** (grandes annonces américaines de 8:30, heure de New York), **monte encore à 15:35** (ouverture de New York à 15:30) et reste haute jusqu'à la clôture, avec un **troisième pic à 16:05** (annonces américaines de 10:00, heure de New York) (S6). Même constat sur les futures Euro Stoxx 50 (1999–2006) : deux pics à 14:30 et 16:00 (S29), et sur CAC 40 et DAX en 2007–2011 (E32).
- Les jours **sans annonce américaine**, les pics de 14:35 et 16:05 sont nettement plus bas. Les jours où **les États-Unis sont fermés** (30 à 37 jours selon le marché), les deux pics et la marche de 15:35 disparaissent : on retrouve une simple décroissance (S6).
- **L'heure d'été le prouve.** Sur les 134 à 135 jours où l'écart entre New York et Berlin est de 5 heures au lieu de 6, le pic de volatilité du DAX passe de 15:30 à 14:30, heure de Berlin : « il suit l'ouverture américaine, pas l'horloge locale » (S10).
- Sur les futures DAX au premier semestre 2014, les pics réguliers sont à 9:00 et 15:30, heure d'Europe centrale (E37).

### 2.3 En Asie, le profil suit les horaires de la bourse

- Nikkei 225 comptant, 1994–1997 : **double U** à cause de la pause de midi ; la variation absolue moyenne sur 5 minutes vaut environ 0,11 % le matin, tombe à presque la moitié l'après-midi, remonte à environ 0,14 % en fin de séance. Les 5 premières minutes sont bien plus volatiles que tout le reste (S4).
- Futures Nikkei 225 : tant que la pause de midi existait (2009–2011), la volatilité avait une forme proche d'un W. Après sa suppression (février 2011), une bosse est restée vers 12:35, heure de Tokyo, et la volatilité après 15:00 (clôture du comptant), qui montait avant, s'est mise à baisser (S7). Leçon : le profil dépend des horaires de la place et **change quand ils changent**.
- Hang Seng et Australie : seulement des résumés anciens (E35). Rien de récent n'a été trouvé.

### 2.4 Le profil dépend du niveau de volatilité, et il change avec les années

- **Selon le niveau de volatilité** (S2, future S&P 500, 2005–2015) : la périodicité n'est pas constante. Ce ne sont pas les annonces qui l'expliquent : en retirant les jours de décision de la Fed, le résultat tient (« les annonces macroéconomiques programmées ne peuvent pas expliquer la variation de la composante périodique »). Le moteur est le niveau de volatilité, mesuré par le VIX à l'ouverture. Les deux profils (VIX haut, VIX bas) se ressemblent vers midi et diffèrent à l'ouverture et à la clôture : en régime calme le profil est « presque plat vers la clôture », en régime nerveux il est raide. Diviser par le profil moyen **surestime nettement** la part de l'heure en période calme, surtout avant la clôture. Même en tenant compte du VIX, les 90 premières et les 30 dernières minutes restent mal expliquées en régime calme.
- Les jours de forte volatilité, la fin de séance dépasse l'ouverture : le U devient un J (S3).
- **Selon les années** (S1) : les courbes de trois périodes de 5 ans diffèrent (p = 0,0001 ; 0,0025 ; 0,0992). Deux glissements entre 2005 et 2020 : une part croissante de la volatilité pendant les heures d'Asie, et en zone Amérique un déplacement du milieu de séance vers la clôture.
- **Mais pas toujours dans le même sens** (S44) : sur 2019–2026, la part de l'amplitude de la séance faite pendant la dernière heure (15:00-16:00, New York) est passée de 0,447 avant mai 2022 à 0,390 après (t = 7,27), alors que l'amplitude moyenne de la séance passait de 43,40 à 59,57 points. La dernière heure pèse donc moins qu'avant.
- Conséquence : un profil appris une fois pour toutes sur dix ans est faux aujourd'hui. Un praticien utilise la médiane des 20 derniers jours valides pour la même tranche horaire (S11).

### 2.5 Par jour de la semaine : la volatilité change un peu, surtout à cause des annonces

- Europe, 2000–2006 (S6) : le **lundi est le jour le plus calme** et n'a pas de pic à 14:35, parce que 7 % seulement des annonces américaines tombent un lundi. Sur la tranche 14:35-15:30 (Europe centrale), la volatilité dépasse celle du lundi de : CAC 40 +21 % le mardi, +37 % le mercredi, +53 % le jeudi, +60 % le vendredi ; FTSE 100 +15, +25, +44, +49 % ; SMI +12, +19, +31, +30 % ; DAX +19, +27, +47, +61 %. Le matin (9:00-14:30), l'écart avec le lundi n'est que de 0 à 12 %. Dans une version plus courte de la même étude (2000–2003, extrait de moteur), 28 annonces sur 392 tombaient un lundi (7 %) et 149 un vendredi (38 %).
- Futures DAX, 2014 : un effet « jour de la semaine » sur la volatilité n'est significatif que le lundi, et **il disparaît quand on tient compte des jours fériés bancaires britanniques et américains** (E37).
- Future S&P 500, 1983–1988 : peu de différences entre jours pour la volatilité. Seules ressortent le premier quart d'heure du lundi et le dernier du vendredi ; la différence du lundi vient surtout des deux premières minutes (S5). Actions américaines et européennes, second semestre 2000 : demi-heure d'ouverture du lundi et demi-heure de clôture du vendredi plus volatiles, milieu de journée comparable (E9). Indices Dow et Nasdaq, 10 minutes, 1997–2003 : le lundi est le jour le moins volatil, le jeudi et le vendredi les plus volatils (E8, extraits). Futures FTSE 100, 1992–1993 : volatilité plus forte à l'ouverture qu'à la clôture, troisième pic à l'heure des annonces américaines (13:30-13:35 GMT, le fuseau donné par la source), lundi moins volatil (E10, extraits).
- Part de la variance expliquée, Nikkei 5 minutes (S4) : le facteur de volatilité du jour explique 6,0 %, le profil horaire 3,5 %, **le jour de la semaine 0,1 %**, les annonces 0,1 % (modèle complet : 8,6 %).
- Lecture : le « jour de la semaine » est surtout un raccourci pour « jour avec ou sans annonce » et « jour où une grande place est fermée ». Il vaut mieux donner ces deux informations directement au modèle.

### 2.6 Le sens du marché selon l'heure : rien ne reste après frais

- **Dix CFD d'indices, 2015–2022** (S10) : avant frais, 41 fenêtres de 15 minutes sur 1 120 ont un |t| au-dessus de 3 (une seule sur un marché rendu aléatoire) : il y a donc une structure. Après frais, **aucune** des 1 675 fenêtres de 15 et 30 minutes n'atteint t ≥ 3, et sur les 963 fenêtres des dix indices **aucune n'est positive** (meilleur t : −0,9). Sur 2 665 blocs de 1 à 8 heures, un seul était stable (un bloc sur l'EUR/USD) ; au test final il passe de +1,86 pip net à −0,30 pip. Conclusion de l'auteur : « l'heure de la journée fait bouger la volatilité, pas une direction qui survit aux coûts ».
- **Future S&P 500, 2014–2026** (S9) : aucune des 13 demi-heures de la séance n'est significative (la meilleure : 14:30, t = 1,33). Le taux de hausse par demi-heure va de 48,6 % à 52,0 %. Le plus gros gain moyen est de 10,00 dollars par contrat (09:30) pour un aller-retour qui coûte 29,50 dollars. En mélangeant 500 fois les 13 cases de chaque séance, le meilleur |t| vaut 1,97 en moyenne (2,83 au 95e centile) : 93,2 % des mélanges font mieux que la vraie horloge.
- **Future S&P 500, 1998–2020** (S12) : après correction pour le nombre d'heures testées, une seule heure reste significative (02:00-03:00, voir 2.7). L'heure d'ouverture (09:00-10:00, New York) est négative en moyenne (−1,24 pb, t = −2,60), mais seulement pendant les récessions ; elle est plate sinon, et légèrement positive en 2011–2020.
- **Europe, 2000–2006** (S6) : les rendements moyens par heure sont « dispersés de façon imprévisible » ; les effets sur le rendement sont écrasés par ceux sur la volatilité. **Japon** (S7) : aucune périodicité des rendements.
- **L'effet « première demi-heure → dernière demi-heure », lu en résumé seulement** : sur un fonds coté S&P 500 (1993–2013), le rendement de la première demi-heure prévoit celui de la dernière avec un R² de 1,6 % ; la stratégie tirée de l'effet affiche 6,67 % par an et un Sharpe de 1,08 (E3). Sur 16 marchés développés, l'effet est significatif dans 12, mais le R² hors échantillon est négatif en Allemagne (E4). Un autre résumé dit que « la prévisibilité disparaît hors échantillon » (E5). Les tests récents avec frais, ci-dessous, ne le retrouvent pas.
- **Première heure et dernière heure** (S17, six CFD d'indices) : elles ont le même signe 48,5 à 50,8 % des jours (marché aléatoire : 48,9 à 51,9 %). La règle « dernière heure dans le sens de la première » perd 1,0 à 3,6 pb par trade partout, et 0,0 à 3,1 pb au test final. Sur le future S&P 500 (S9) : tenir le signe de 09:30-10:30 jusqu'à la clôture perd 10,84 dollars par séance (t = −0,45) ; le reste de la journée va dans le même sens 50,7 % du temps. La même règle gagnait sur le future Nasdaq chez le même auteur : elle **ne se reproduit pas d'un indice à l'autre**.
- En Europe, l'après-midi va légèrement contre les 30 premières minutes : corrélation −0,055 (DAX), −0,111 (FTSE), −0,077 (CAC), soit environ 1 pb brut, sous les frais de 2,0 à 2,8 pb (S17).

### 2.7 Nuit contre journée

- **Le fait** : l'indice monte surtout quand la bourse est fermée. Future S&P 500, 2014–2026 : 205 575 dollars gagnés la nuit (16:00 → 09:30, t = 2,77, 53,7 % de nuits en hausse) contre 83 375 dollars en séance (t = 0,92, 47,3 % de jours en hausse, jour médian à 0 dollar) ; 71,1 % du mouvement se fait hors séance (S14).
- **L'heure précise** : de 1998 à 2020, l'heure 02:00-03:00 (New York), au moment de l'ouverture européenne, rapportait 1,48 pb par jour (t = 7,13), soit 3,7 % par an, positive 20 années sur 23 (S12). Un résumé donne un constat voisin : les 4 heures autour de l'ouverture européenne feraient tout le rendement (E1).
- **Les frais tuent la règle** : acheter de 02:00 à 03:00 donne un Sharpe de 1,1 avant frais et **−0,5 après le spread** ; « avec les coûts de transaction, la dérive de nuit n'est pas rentable en pratique » (S12). Net d'un aller-retour par jour, la nuit du future S&P tombe à t = 1,32 (S14). Un autre extrait donne +717 % brut contre −32 % avec les coûts sur un ETF depuis 1993 (E11).
- **Elle a disparu** : de janvier 2021 à décembre 2025, la fenêtre 02:00-03:00 « est en moyenne proche de zéro » ; même constat sur les futures Nasdaq et Dow ; deux fonds cotés lancés en juin 2022 pour exploiter l'effet ont fermé 14 mois plus tard (S13).
- **Avec un CFD** (S15) : la nuit rapporte 3,2 à 4,3 pb bruts ; le portage coûte 1,5 à 2,1 pb par nuit et le spread 2 pb ; le net est de −0,68, −0,03, −0,96 et +0,19 pb selon le marché et la période (|t| ≤ 1,4). La pire nuit perd 8 à 10 %. Sur la fenêtre 02:00-06:00, heure de Berlin (S16) : +0,69 à +1,94 pb bruts, **−2,56 à −4,51 pb nets** (t de −2,7 à −4,5) ; au test final le brut tombe entre −0,39 et +0,98 pb et le net reste négatif (−2,20 à −3,69 pb).
- **Découpes plus fines = bruit** : la tranche 00:00-03:00 (New York) et les nuits du mercredi ressortent (t = 2,76 et 2,69), mais cinq tranches et cinq jours font dix tests ; l'auteur refuse de les retenir (S14). Un « jeudi faible » trouvé en recherche devient positif au test final (S16).
- Attention à la mesure : sur le marché à terme australien, le rendement de nuit positif venait surtout de la façon de mesurer (vendeurs à la clôture, acheteurs à l'ouverture : prix au bid puis à l'ask) (E35).

### 2.8 Périodicité à 30 minutes et bornes d'horloge

- **L'effet d'origine** (S20) : sur 1 715 actions du NYSE (2001–2005), le rendement d'une action pendant une demi-heure prévoit son rendement à la même demi-heure les jours suivants, jusqu'à 40 jours. L'écart entre actions gagnantes et perdantes vaut 3,01 pb. C'est un effet **entre actions**, pas sur l'indice. Après le spread, le résultat est négatif pour toutes les tailles d'actions à toutes les heures. Les auteurs concluent qu'il sert à mieux placer des ordres déjà décidés. Un résumé attribue cette répétition à des institutionnels qui passent leurs ordres aux mêmes heures chaque jour (E6).
- **Au niveau des indices, il n'existe pas** : sur les futures d'indices actions, le coefficient du rendement de la même demi-heure de la veille est négatif (E2). En change, l'effet existe mais vaut 0,1 à 0,5 pip brut contre 1,3 à 2,0 pips de frais ; les 150 règles testées sont négatives après frais (S10).
- **Bornes d'horloge** : sur des contrats de cryptomonnaies, l'activité bondit dans les 10 premières secondes de chaque quart d'heure (+26 % de trades, +32 % de volume, +26 % de variation absolue), et le gain brut prévisible est d'environ 0,5 pb par trade : utile pour l'exécution, pas pour spéculer (E24 ; non établi sur indices). Sur l'ETF S&P 500, la profondeur chute exactement à 10:00:00 même sans annonce, pendant environ 175 millisecondes (S28). Les fenêtres d'indices les plus marquantes de S10 sont aux bords de la séance comptant (avant-bourse, fixing de clôture, réouverture après la pause en Asie) et sont négatives après frais.

### 2.9 Jour de la semaine et calendrier : le sens ne survit pas au comptage

- **9 452 règles de calendrier** sur un siècle de Dow Jones (S21) : la meilleure (hors marché le lundi) a une probabilité nominale sous 0,002, mais 0,24 une fois qu'on tient compte du nombre de règles essayées. Hors échantillon sur les futures : 0,99. « La règle de calendrier qui était la meilleure en échantillon donne une performance inférieure hors échantillon. »
- **22 cases de calendrier** sur le future S&P 500, 2014–2026 (S22) : le lundi ressort (+223,19 dollars par séance, 58,6 % de hausses, t = 2,75). Mais sur 1 000 mélanges des dates, le meilleur |t| vaut 2,72 en moyenne : 41,1 % des mélanges font mieux. Le tournant du mois va même dans le mauvais sens.
- **CFD d'indices** (S10) : le calendrier montre plus de structure que le hasard avant frais (41 cases contre 5), mais les 12 succès nets tiennent sur moins de 40 jours. Tournant du mois : rien en séance (t : DAX −1,0 ; Dow 0,75 ; S&P 0,73) ; il est dans la nuit. Fin de mois : rien sur dix indices (t = 0,45).
- **Ancien** : sur le future S&P 500 de 1983 à 1988, le premier quart d'heure du lundi et le dernier du vendredi étaient négatifs ; les gains possibles étaient absorbés par les frais d'un trader hors du parquet (S5).
- **Jour d'échéance, lu en extrait seulement** : sur le future S&P 500 (2003–2021), un pic de prix autour de l'ouverture le troisième vendredi du mois, avec un ratio de Sharpe de 1,3 avant frais et 0,8 après, positif 16 années sur 19 (E12). Non vérifié ici. Sur le future S&P 500 de 2014 à 2026, la semaine d'échéance ne ressort pas (t = 0,72, S22).

### 2.10 Retournement à très court terme : selon l'heure et selon la volatilité

- **Selon l'heure** (S5, future S&P 500, 1983–1988, prix de transaction) : la part des changements de prix consécutifs de signe opposé a une forme en S. Elle vaut 51 à 52 % au premier quart d'heure, monte à 60–62 % en fin de matinée, redescend à 50–52 % en fin d'après-midi (quarts d'heure 20 à 23 sur 25), remonte à 59–60 % au dernier quart d'heure. L'autocorrélation des rendements à 1 minute va de −0,02 à −0,07 à l'ouverture, de −0,09 à −0,13 en milieu de journée, de −0,02 à −0,06 en fin d'après-midi, de −0,11 à −0,14 au dernier quart d'heure. Le vendredi après-midi a plus de retournements. Limite forte : ce sont des **prix de transaction**, qui sautent du bid à l'ask ; une partie du retournement est ce rebond, pas un vrai mouvement.
- Sur 5 minutes, les autocorrélations du future sont d'environ 0,01, « économiquement petites, de signe imprévisible » (S3). Sur un **indice comptant**, l'autocorrélation positive (0,144 sur le Nikkei) vient de cours périmés dans l'indice : c'est un artefact (S4, E22).
- **Selon la volatilité** (S23, future S&P 500, 1993–2007) : la corrélation entre mouvements successifs dans la journée est liée **négativement à la volatilité prévue** (coefficients de −6,3 à −7,8 millièmes) et **positivement à la volatilité inattendue** (+12,7 à +17,6 millièmes). En clair : quand l'agitation est forte mais attendue, les mouvements se retournent davantage ; quand elle dépasse ce qui était prévu, ils se prolongent. Mais l'effet est faible : il explique 1 à 5 % de la variance. Au niveau journalier, l'effet correspondant « a presque disparu ».
- Indice supplémentaire : quand le « gamma » des teneurs de marché d'options est bas, le ratio de variance entre 30 minutes et 5 minutes est plus haut de 0,071 (t = 3,9), confirmé au test final (+0,069, t = 2,0) : les mouvements se retournent moins (S41). Cette donnée d'options n'est pas disponible dans le projet.
- Un résumé sur les futures Nasdaq 100 dit que la prolongation ou le retournement dans la journée dépend du signe du rendement de la veille, de celui de la nuit, et du lundi (E7). Non lu en entier, non repris.

### 2.11 Annonces programmées : tout va très vite, puis l'agitation dure 15 à 40 minutes

- **Vitesse.** Sur futures de taux et de change (1988–1991) : « l'ajustement principal du prix se fait en une minute » ; le sens des ajustements suivants est indépendant de celui de la première minute. Les auteurs ajoutent : pour profiter de la première réaction il faudrait passer et exécuter un ordre en moins d'une minute, et « nous doutons que quelqu'un hors du parquet puisse le faire efficacement » (S24). Sur futures S&P 500, FTSE 100 et Euro Stoxx 50 (1998–2002) : « tout effet systématique est presque entièrement limité à l'intervalle de cinq minutes qui suit la publication » (S25). Sur le future S&P autour du rapport sur l'emploi (2012–2015) : « la majorité des changements de prix durables » se fait dans les minutes, « souvent les secondes », qui suivent (S27). Un résumé parle d'une réaction en 5 millisecondes sur l'ETF et le future S&P 500 (E15).
- **Taille.** Le jour du rapport sur l'emploi, l'écart-type de 8:30 à 8:35 (New York) d'un future de taux vaut environ 8 fois celui d'un jour sans annonce ; les jours de grande annonce, ces 5 minutes font 38,6 à 45,8 % de l'écart-type mesuré entre l'ouverture et la clôture (S24). Sur le future S&P 500 (2008–2014), une surprise d'un écart-type déplace le prix, entre 5 secondes avant et 5 minutes après, de : emploi 0,420 % ; ISM manufacturier 0,240 % ; confiance des consommateurs 0,196 % ; ADP 0,178 % ; première estimation du PIB 0,171 % ; ventes au détail 0,161 % ; CPI −0,111 % ; PPI 0,013 % (non significatif). Pour comparer : l'écart-type ordinaire sur 5 minutes vaut 0,12 % (S26). Dans les fenêtres d'annonce, les plus grands mouvements sur 5 minutes dépassent 2 %, soit 10 écarts-types ou plus (S25).
- **La seule présence d'une annonce**, quelle que soit la surprise, augmente la volatilité (S25).
- **Calme avant.** « Les mouvements de prix et le volume avant les annonces sont anormalement bas » : sur le future S&P, 48 contrats par 10 secondes juste avant le rapport sur l'emploi, 817 juste après, 62 un jour normal ; par 5 minutes : 26, 225 et 24 (S27). Avant le communiqué de la Fed, le mouvement vaut 0,67 à 0,86 fois la normale : « la pause avant la Fed est réelle, mais sans direction » (S31). Les jours de décision de la Fed, volatilité et volume sont plus bas que d'habitude avant, bondissent à 14:00 (New York) et restent élevés jusqu'à la clôture ; le lendemain tout est normal (E19).
- **Durée après.** La volatilité est nettement plus haute pendant environ 15 minutes, et un peu plus haute pendant des heures ; après le rapport sur l'emploi elle reste significative 40 à 45 minutes, après les autres annonces rarement plus de 25 à 30 minutes (S24). Après une décision de la Fed, un excès de volatilité se voit « jusqu'à 40 minutes » (S29). Dans l'heure qui suit le communiqué de la Fed, l'amplitude vaut 2,7 à 3,0 fois la normale (S31). Sur un micro-future Nasdaq (993 événements, 2022–2025), le mouvement mesuré est entièrement dans les 5 premières barres de 5 minutes ; à partir de la sixième, plus rien (t de 0,14 à 0,69) (S32).
- **Toutes les annonces ne se valent pas.** L'effet de l'ISM et de la confiance des consommateurs sur la volatilité est « bien plus petit » que celui de la Fed (S2). Au Japon, les annonces macroéconomiques n'ont pas d'effet moyen significatif : les plus importantes sont publiées hors séance (S4).
- **Le gâteau est petit, même pour qui sait tout.** Sur l'ETF S&P 500 (2009–2011), un trader qui connaîtrait le bon sens à l'avance gagnerait 9,99 pb sur la première minute (13,05 pb pour les annonces à fort impact, 6,27 pb les jours calmes) ; un retard de 300 millisecondes lui coûte 0,44 pb (S28).

### 2.12 Annonces : le spread s'élargit et la liquidité se retire

- **Carnet du future S&P 500, 78 annonces en 2024** (E13, résumé) : par rapport à la période qui va de 10 minutes à 1 minute avant, le spread est plus large de 1,9 % entre 60 et 10 secondes avant, et de 5,3 % dans les 10 dernières secondes ; la profondeur au meilleur prix baisse de 3,3 % puis de 8,7 %. Sur 58 fausses fenêtres appariées (mêmes heures, pas d'annonce), rien. Dans les 10 premières secondes après l'annonce, 31,2 % seulement du mouvement vient de vraies exécutions ; le reste vient d'annulations et de mises à jour de cotations.
- **ETF S&P 500, 707 annonces** (S28) : les jours d'annonce, la profondeur est plus basse toute la journée. Autour de 10:00 (New York), elle chute de 3 minutes avant à 3 minutes après, et le demi-spread passe de 0,50 pb à 0,65 pb sur la même fenêtre (soit +30 %, calcul fait ici).
- **Décisions de la Fed** (E14, résumé) : spread nettement plus haut dans les minutes qui précèdent, normal aussitôt après ; profondeur derrière les meilleurs prix au plus bas juste avant, environ 20 % du niveau des jours témoins.
- **Future S&P 500** (S12) : le spread saute à 8:30 et à 10:00 (New York), heures des annonces américaines, et il est plus large après 16:30.
- **Autres marchés** (résumés) : à Sydney, spread plus large 20 secondes avant et encore 30 secondes après, ajustement du prix en 240 secondes (E16) ; sur un ETF Nasdaq, ordres plus agressifs dès 3 minutes avant, maximum dans la première minute après (E17) ; en Corée, spread plus large de 15 minutes avant à 45 minutes après (E18). Une source citée par S27 donne un retour de la liquidité en 5 à 15 minutes.
- **CFD d'indices — sources commerciales, fiabilité faible** (E34) : spread de l'indice S&P 500 de 0,4 à 0,7 point pendant les heures américaines contre 2,0 à 3,2 points en heures d'Asie ; spreads « 3 à 5 fois plus larges » quand la bourse de l'indice est fermée ; pendant le roulement quotidien, pointes de 10 à 20 points, ou de 6 à 15 points et plus sur le Nasdaq entre 16:59 et 18:05 (New York) ; pendant le rapport sur l'emploi, 8 à 15 points sur le Nasdaq, avec un retour à la normale en 30 secondes chez les courtiers les plus rapides et en 2 à 5 minutes chez les autres ; avant la Fed, spreads « 3 à 10 fois » la normale, avec un retrait des cotations 30 à 60 secondes avant ; un stop peut être déclenché par le seul élargissement du spread. Une de ces pages se contredit sur ses dates (elle place un rapport sur l'emploi un samedi) : aucun de ces chiffres n'est à croire sans mesure sur le compte réel.
- **Ce que les tests sur CFD ne voient pas** : les données à la minute côté bid « n'ont pas de pointes de spread autour des publications, et les vraies exécutions sont pires » (S31). Autour du roulement de 17:00 (New York), le bid baisse puis remonte parce que le spread s'élargit : c'est « de la mécanique de cotation, pas un mouvement de prix », et cela fabrique de faux signaux (S10).

### 2.13 Annonces : le sens ne se prévoit pas

- **580 tests contre le hasard** (S31, 11 marchés CFD, 3 016 événements) : 29 tests passent le seuil de 5 %, et le hasard en donne 29. Sur 448 tests de réaction, aucun n'atteint un t net de 3. « La réaction au communiqué ne continue pas et ne se retourne pas (|t| ≤ 1,3). » Quatre pistes « contrer la réaction » ou « suivre la réaction » avaient un t de 2 à 3 : toutes rejetées, parce qu'elles dépendent de la durée exacte de 5 minutes (à 10 minutes, t proche de 0), de peu de jours, et qu'un marché aléatoire atteint t = 3,2. La meilleure trouvaille (l'or avant le CPI) : +15,7 pb nets et 63,8 % de réussite en recherche, puis −5,7 pb et 47,5 % au test final. Conclusions de l'auteur : « la volatilité suit les événements, la direction non » ; « les événements servent de filtre de risque, pas de signal ».
- **Pas de suite après la nouvelle** (S32) : à partir de la sixième barre de 5 minutes, rien. Sur ses deux signaux valides, un filtre « jour d'annonce ou non » ne change rien.
- **Le sens de la réaction dépend de l'état de l'économie** (S25) : une bonne nouvelle économique fait **baisser** les actions en période d'expansion et **monter** en période de contraction, aux États-Unis comme en Europe. Une règle « bonne nouvelle = achat » est donc fausse la moitié du temps.
- **Asymétrie et retours rapides** (E20, extrait) : sur 7 grandes surprises d'inflation, toutes en 2021–2022, le future S&P baisse de 0,31 % en quelques secondes quand l'inflation dépasse l'attente, ne bouge presque pas dans l'autre cas, et la première réaction s'inverse souvent vite.
- **La liste des annonces qui comptent change** d'une période à l'autre (S26). Certaines annonces « ambiguës » donnent des allers-retours (S27).
- **Le calendrier sert à exclure, pas à choisir** (S33, quatre CFD d'indices, 2015–2026 ; niveaux de gain non fiables d'après l'auteur lui-même) : 34 % des 50 meilleurs jours tombent un jour d'annonce ou la veille, contre 29 % de tous les jours ; 11 des 15 meilleurs jours n'ont aucune annonce programmée. La veille d'une annonce ne se distingue en rien d'un jour calme (379 jours). Les jours de Fed, la séance américaine est le plus mauvais environnement pour des règles de cassure (t = −2,9 contre les jours calmes) ; les jours de CPI, c'est la séance européenne (t = −2,3). Une **petite** réaction à l'annonce de 8:30 (moins de 0,151 % en 15 minutes sur le Nasdaq) est suivie d'un après-midi américain « haché » dans 23,0 % des cas, contre 13,5 % après une grande réaction et 18,9 % un jour calme ; la différence n'est pas significative (t d'environ 1,7).

### 2.14 Dérives avant les annonces : réelles autrefois, disparues ou introuvables à l'avance

- **Avant la Fed** (S30) : de 1994 à mars 2011, le future S&P gagnait 0,492 % dans les 24 heures avant l'annonce (131 réunions) contre 0,009 % les autres jours. D'avril 2011 à décembre 2019 (70 réunions) : 0,047 % contre 0,038 %. Avec conférence de presse : 0,445 % en 2011–2015 puis 0,092 % en 2016–2019, comme un jour normal (0,054 %). Sur 2005–2022, un extrait donne +0,298 % avant, puis −0,310 % le lendemain : les deux s'annulent (E19).
- **Sur CFD, 2015–2022** (S16) : +17,02 pb nets (t = 2,07) en achetant la veille à 14:00 (New York) ; toute la hausse est dans la nuit ; 4 années sur 8 seulement sont positives (2022 : +91 pb ; 2020 : +51 ; 2021 : −21). Après correction pour le nombre de tests, le seuil fixé d'avance n'est pas atteint. En version intrajournalière (ouverture → 13:55) : −2,2 à −0,4 pb nets (S31).
- **Les heures d'annonce changent** : pour la Fed, peu après 14:15 jusqu'en mars 2011, 12:30 ou 14:15 d'avril 2011 à janvier 2013, 14:00 depuis mars 2013, conférence de presse à 14:30, heure de New York (S30). Les heures citées dans S25 et S29 sont celles de leur époque. Un calendrier doit donc être chargé comme une donnée datée, jamais codé en dur.
- **Dérive avant certaines annonces de 10:00** (S26, future S&P, 2008–2014) : pour 7 annonces sur 21, le prix commence à bouger environ 30 minutes avant l'heure officielle, dans le sens de la surprise à venir : ISM non manufacturier (la dérive fait 69 % du mouvement total), promesses de ventes de logements (64 %), production industrielle (60 %), deuxième estimation du PIB (56 %), ventes de logements existants (49 %), ISM manufacturier (28 %), confiance des consommateurs (15 %). **Aucune dérive** avant l'emploi, le CPI, les ventes au détail, la première estimation du PIB. L'effet était « négligeable » de 2003 à 2007. Et il est mesuré en connaissant la surprise après coup : suivre simplement le flux d'ordres rapporte « un ordre de grandeur de moins ».

### 2.15 Régimes : la taille des mouvements a de la mémoire, leur forme n'en a pas

- **D'un jour à l'autre** (S37, future S&P 500, 3 224 séances). Le « caractère » d'un jour est mesuré par |clôture − ouverture| / (haut − bas) : au-dessus de 0,616 c'est un jour de tendance, en dessous de 0,326 un jour de retour. Autocorrélation à un jour : caractère −0,069 ; **amplitude +0,717** (encore +0,540 à cinq jours) ; variation absolue +0,379. Un jour de tendance est suivi d'un jour de tendance 30,0 % du temps (33,3 % attendus par hasard). Rien de connu la veille ou en début de séance ne prévoit le caractère du jour : toutes les corrélations sont entre −0,070 et +0,032 (caractère de la veille, amplitude de la veille, amplitude de la nuit, amplitude des 30 premières minutes). « Le marché se souvient de la taille pendant des semaines et oublie la forme pendant la nuit. »
- **Même chose sur le Nasdaq** (S38) : après 1, 2, 3 ou 4 jours de tendance, le suivant l'est 45, 41, 46 et 42 % du temps (le taux de base). En revanche, après un jour d'amplitude supérieure à la médiane, le suivant l'est 61 % du temps ; après deux, 67 % ; après trois ou quatre, 69 à 72 % (base : 50 %). « Le régime est réel, mais il n'est pas prévisible. » L'auteur garde le régime pour décider « combien » risquer, pas « quoi » trader.
- **Dans la journée, sur CFD d'indices** (S39, 84 689 points de décision) : après deux heures de tendance, une tendance suit dans 32,7 % des cas ; après deux heures sans direction, dans 33,3 % ; sur deux marchés rendus aléatoires : 33,9 et 33,0 %, 33,2 et 33,6 %. « Le régime n'a pas de mémoire. » Un modèle à 15 variables (ratio d'efficacité, ratio de variance, autocorrélation, ADX, amplitude rapportée à l'ATR, heure…) fait **moins bien** que la règle « le régime reste » (t = −2,9) ; un modèle plus souple fait pire encore (t = −8,0). Choisir la sortie selon la prévision perd 0,005 R par trade par rapport à la meilleure sortie fixe ; choisir le sens selon la prévision n'apporte rien (+0,012 R, t = 1,0).
- **Ce que le même modèle prévoit bien : la taille.** La probabilité d'une grande fenêtre qui clôture à son bord passe de 7,5 % à 38,2 % entre le dixième le plus bas et le plus haut de la prévision (t = 18,1). Sur les marchés aléatoires elle passe de 8,0 à 41,0 % : c'est donc la succession des phases calmes et agitées qui se prévoit, pas une direction (S39).
- **Ce qui prévoit l'amplitude du lendemain** : la volatilité de la veille (corrélation +0,7849) et l'amplitude de la veille (+0,7250) (S42) ; sur un autre échantillon, amplitude de la veille +0,6547, volatilité implicite +0,5261, gamma des options +0,4195, volatilité réalisée sur 20 jours +0,3580 (S43). La volatilité implicite à échéance courte fait mieux que la volatilité réalisée sur 20 jours : R² de 0,57 (VIX) et 0,63 (VIX à 9 jours) contre 0,38 en 2015–2022 ; 0,53 (VIX à 1 jour) contre 0,14 en 2023–2026 (S48). Quand le VIX à 9 jours dépasse le VIX, la séance suivante est plus large de 0,27 amplitude typique (0,26 au test final), y compris pour le DAX le lendemain matin (S41). Dans tous ces cas, **rien sur le sens** : aucun t au-dessus de 1,5 (S41), 52,4 à 57,2 % de séances en hausse quel que soit le régime (S43).
- **Le régime de volatilité connu avant l'ouverture** (S40) : quand le VIX de la veille est dans son tiers haut, la part de jours de tendance passe de 10,0 à 14,1 %, et celle de jours hachés de 33,3 à 25,4 %. Mais « même dans le meilleur régime, 86 % des jours ne sont pas des jours de tendance. C'est une inclinaison, pas un interrupteur. » L'amplitude moyenne propre à l'indice ne prévoit pas les jours de tendance.
- **Un classifieur de journée qui marche… sans rien rapporter** (S32) : une règle à trois conditions isole 4,4 % des jours, vraiment différents des autres. Mais contrer l'ouverture ces jours-là donne −11,45 points en 2023, +8,35 en 2024, −22,76 en 2025 ; la suivre donne −49,00, +37,00, +18,76. « Une stratégie calibrée sur une période de retournements échoue quand les prolongations dominent, et inversement. »

### 2.16 Détecteurs de régime : toujours en retard, et souvent testés en trichant sans le vouloir

- **Le piège du regard vers le futur** (S34, future Nasdaq, 2019–2026) : un modèle à deux états cachés ajusté sur tout l'historique, avec des probabilités lissées, donne un Sharpe de 1,84 et 19 bascules. La version honnête (ajustée seulement sur le passé, probabilités filtrées, position prise le lendemain) donne 0,59 et 65 bascules, sous le simple achat-conservation (0,67). « L'écart de Sharpe entre les deux versions est du pur regard vers le futur. » En temps réel le modèle sort après le début des dégâts et revient après la reprise : « toujours en retard ». Et : « si votre avantage n'existe qu'après un filtre de régime, vous n'avez en général pas d'avantage ». D'autres extraits vont dans le même sens : même avec les vrais paramètres, le filtre n'attrape que 30,0 % des mois de crise, et la version lissée gagne plus de 3 fois la version en temps réel (E31) ; l'avantage d'une variante plus riche « disparaît en grande partie hors échantillon » (E29) ; un filtre de ce type divise la perte maximale par deux mais laisse un Sharpe de 0,48 (E28).
- **Le retard est une loi, pas un défaut** (S35, simulation) : avec un seuil de probabilité de 0,5 le retard médian est de 2 à 3 observations (7 au 90e centile). Compromis entre vitesse et fausses alertes : seuil 0,3 → retard d'environ 1,5 observation et 20 % de fausses alertes ; 0,5 → 3 et 6 % ; 0,7 → 5 et 1 %. Remèdes proposés : exiger un signal qui dure, une **hystérésis** (entrer au-dessus de 0,6, sortir en dessous de 0,4), un signal de confirmation.
- **Sur des barres d'une minute** (E25, future Nasdaq) : le retard moyen de détection d'un changement de régime est de 9,4 barres (médiane 5, maximum 146), et les règles qui en découlent perdent (taux de réussite 48,84 % et 45,74 %). Sur un scalp de quelques minutes, le régime détecté arrive donc souvent après le trade.
- **La théorie** (S36) : une fenêtre plus longue réduit le bruit, mais elle a plus de chances de contenir un changement de régime, et dans ce cas l'erreur a une chance sur deux. Les moyennes exponentielles (qui pèsent plus le récent) font mieux que les fenêtres uniformes.
- **La coupe triviale suffit souvent** (E30) : séparer simplement « volatilité réalisée au-dessus ou en dessous de sa médiane glissante » capte l'essentiel de ce qu'un modèle à états cachés retrouve.
- **Un résultat positif, non confirmé** (E23, synthèse seulement) : sur une seule année (2011) de future S&P à la minute, un modèle à états cachés aidé par deux informations (rapport entre volatilité rapide et lente, heure de la journée) affiche un bon résultat avant frais. Une année, pas de taux de réussite lu : à ne pas reprendre.

### 2.17 Ce que coûte un filtre de régime

- **L'arithmétique** (S45) : un filtre sans information qui garde une part f des trades multiplie le Sharpe par la racine de f : 0,95 s'il garde 90 %, 0,87 pour 75 %, **0,71 pour 50 %**, 0,50 pour 25 %. Un filtre qui garde la moitié des trades doit donc améliorer le trade moyen d'environ 41 % rien que pour ne pas nuire. Dans les tests de l'auteur, 22 filtres sur 25 ont dégradé des stratégies rentables (20 sur 20 sur l'or).
- **Le filtre de volatilité sur CFD d'indices** (S40) : une fois la chaîne de test corrigée, le filtre apporte +0,068 R par trade (t = 2,7), mais la moitié de cet écart apparaît aussi sur un marché aléatoire (+0,033 R), et le seul candidat n'est pas confirmé au test final (+0,058 R, t = 0,3). Mesuré avec l'amplitude réelle du jour (connue seulement le soir), l'effet paraît bien plus grand : « environ un huitième de l'effet vu après coup est exploitable ». Le sens de variation de l'amplitude moyenne (en hausse ou en baisse) n'apporte rien (t = 0,3).
- **Un filtre VIX choisi en échantillon** (E26, extrait) : avec « VIX de la veille au moins égal à 18 », une règle de cassure affichait un facteur de profit de 2,35 sur 3 ans. Sur 19 ans hors échantillon elle finit 309 069e sur 460 800 réglages, avec un facteur de profit de 0,95. « Le filtre n'identifie pas le régime. » Deux mesures de volatilité implicite (30 jours et 1 jour) ne désignent pas les mêmes jours « agités » : recouvrement de 0,43 au mieux.
- **Un filtre « volatilité en expansion »** (E27, extrait) ne se transpose ni d'un indice à l'autre ni d'une unité de temps à l'autre (facteur de profit de 1,16, 1,05 et 1,10).
- **Les moyennes cachent des régimes** : un ensemble de règles de cassure ne gagnait rien de 2015 à 2017 puis gagnait chaque année depuis 2018, dans une chaîne de test que l'auteur a ensuite reconnue biaisée (E36). Sur 23 semestres, quand une règle s'écarte de sa norme pendant un semestre, 80 % de l'écart est du bruit (E36). Une règle peut devoir 78 % de son gain à une seule année : sans elle, son t tombe à 0,32 (S46).
- **La mauvaise façon** (S46) : « découvrir le régime après coup et ajouter un filtre qui coupe la stratégie pendant les mauvaises années ». Ce filtre est ajusté sur les mauvaises années par construction.

### 2.18 Prévoir l'amplitude à venir : ce qui marche

- **La formule** (S11, sept marchés dont cinq indices, toutes heures) : prévision de l'amplitude des deux prochaines heures = normale de l'heure × (activité des 2 dernières heures)^0,30 × (activité des 6 dernières heures)^0,24 × 1,006. La « normale de l'heure » est la médiane de l'amplitude de la même fenêtre sur les 20 derniers jours valides. L'« activité » est l'amplitude récente divisée par sa propre normale. Les exposants disent l'essentiel : si le marché a été deux fois plus actif que d'habitude pendant deux heures, on attend « un bon 20 % de plus » pour la suite, pas le double.
- **Erreurs typiques** (S11 ; 40 % veut dire que l'amplitude réelle est en moyenne 1,4 fois au-dessus ou au-dessous de la prévision) : modèle 40,1 % en recherche et 39,5 % au test final ; **heure seule 47,0 et 45,6 %** ; « comme les deux dernières heures » 64,3 et 64,0 % ; amplitude journalière moyenne (ATR) 65,1 et 70,9 %. Par indice au test final (modèle contre heure seule) : DAX 39,6 contre 45,9 % ; FTSE 38,0 contre 42,2 % ; Nasdaq 40,2 contre 47,9 % ; S&P 41,2 contre 51,0 % ; Dow 40,0 contre 47,0 %. À une heure : 39,4 contre 46,3 %. La bande qui contient 80 % des cas va de 0,59 à 1,74 fois la prévision.
- **Les deux surprises** (S11) : « ça va continuer comme maintenant » est une mauvaise prévision, parce qu'une heure calme à midi ne dit rien de l'heure qui suit l'ouverture américaine ; et l'amplitude journalière moyenne est pire encore, parce qu'elle ignore l'heure. Le plus gros gain est le passage à la normale de l'heure, « que chacun peut faire sans régression ».
- **Limites dites par l'auteur** (S11) : le modèle ignore les annonces programmées et sous-estime donc ces heures-là ; **aucun bénéfice de trading n'a été testé** (stops ou tailles réglés sur cette prévision).
- **Autour des événements**, les rapports mesurés donnent l'ordre de grandeur de la correction : 0,67 à 0,86 fois la normale avant la Fed, 2,7 à 3,0 fois dans l'heure qui suit (S31).
- **Le niveau du jour compte plus que l'heure** pour la variance à 5 minutes : 6,0 % expliqués par le facteur du jour contre 3,5 % par le profil horaire (S4). Et l'activité récente pèse lourd (S8, voir 2.1).
- **La règle de bon sens** (S42) : un indicateur de volatilité n'a pas à être inutile pour ne rien valoir ; il doit battre « ce qui est gratuit », c'est-à-dire la volatilité de la veille. Une mesure savante (l'entropie de la séance) est corrélée à +0,3385 avec la volatilité du lendemain, mais il n'en reste que +0,0641 une fois la volatilité de la veille retirée.

### 2.19 Séances : Asie, Londres, New York

- **Quatre règles, trois séances, douze pertes** (S18, future S&P 500, 2014–2026, frais de 29,50 dollars par aller-retour). Retour à la moyenne : −0,78 dollar par trade à New York (48,5 % de réussite), −5,76 à Londres (50,7 %), −22,55 en Asie (43,6 %). Cassure du début de séance : −28,87 à New York, −42,80 à Londres (t = −3,96), −29,52 en Asie. Momentum de la première heure : −11,90, −40,42 (t = −3,80), −9,79. Repli dans la tendance : −23,99, −26,58, −23,83, la même perte partout alors que le volume varie de 1 à 26. Londres est la pire séance pour trois règles sur quatre.
- **Un motif peut être réel et n'appartenir qu'à celui qui ne paie pas de spread** (S19, future Nasdaq) : en séance d'Asie, une règle de repli a un t de 3,6 sur 10 590 trades, mais ne gagne que 7,67 dollars par trade, soit environ 1,5 tick. Avec un tick de glissement de plus, le t tombe à 1,26 ; avec deux, le résultat est négatif. La même règle à New York résiste au même test. Les règles de cassure validées à New York (t = +2,9) donnent t = −1,4 à Londres et +0,8 en Asie.
- **Hors séance comptant, les coûts montent** : un praticien compte 2,5 fois les frais de la séance pour les indices (S10) ; des pages commerciales parlent de 3 à 5 fois (E34).
- **Erreurs de test avouées** : un résultat de +46,90 dollars par trade (t = 13,74) venait d'un défaut du moteur d'exécution (S18) ; un autre de +447 000 dollars (« t = 7,5 ») devient −70 000 dollars quand l'entrée est comptée au prix réel d'ouverture et non au niveau théorique (S19) ; une règle « de midi » à +0,90 R venait d'un filtre de volume qui plaçait l'entrée à un prix qui n'existait plus (E36).

### 2.20 Apprentissage automatique avec l'heure, le calendrier et le contexte

- **98 variables, 79 combinaisons marché × heure × horizon, CFD à la minute** (S47). Les variables : chemin du prix dans la journée, marchés voisins, données journalières publiques, calendrier et dates d'événements. Résultat hors échantillon : corrélation de rang de +0,0037 (régression pénalisée) et +0,0064 (arbres), contre −0,0050 et −0,0070 sur un marché aléatoire. La règle tirée du modèle perd 1,37 et 1,64 pb par trade ; aucune des 79 combinaisons n'a un t net au-dessus de 2. Les meilleures cases sont les indices américains pendant la dernière heure, mais avec +0,8 à +2,2 pb nets et un t sous 1,3. La seule règle « distillée » passe de +7,56 pb (t = 3,31) en recherche à +2,38 pb (t = 0,61) au test final. Remarque utile : dans ces données, le volume de ticks « vaut zéro sur de longues périodes » et sert peu.
- **Un modèle plus souple apprend plus de bruit** (S39) : pour prévoir « tendance ou range », les arbres font pire que la régression simple, qui fait pire que « le régime reste ».
- **Ordre de grandeur de ce qu'il y a à prendre** (S32) : sur des barres de 5 minutes d'un micro-future Nasdaq, 11 familles de signaux sur 14 ont un gain brut de 0,07 à 1,50 point par trade pour 2 points de frais ; l'auteur situe l'équilibre « autour d'un à deux points bruts ».
- Lecture pour ScalpIA : les variables d'heure, de régime et de calendrier sont de bonnes variables pour prévoir **la taille du mouvement et le coût**. Rien dans les sources ne montre qu'elles prévoient le sens. Le modèle d'IA doit donc être jugé contre des témoins (marché aléatoire, cibles mélangées entre jours), comme dans S47.

### 2.21 Comment un scalpeur adapte ses règles : ce que disent les sources

1. **Régler les distances sur l'heure.** Stops et objectifs proportionnels à l'amplitude attendue pour l'heure (S9, S11). La normale de l'heure fait mieux que l'amplitude journalière moyenne (S11).
2. **Poser un seuil de coût.** Ne trader que si le mouvement attendu vaut plusieurs fois le spread du moment (S10 : coûts comptés fenêtre par fenêtre ; S19 ; S32).
3. **Traiter les annonces comme un filtre de risque.** Pas d'entrée juste avant ni pendant ; les tests sérieux placent leurs entrées à au moins 2 minutes de tout événement et leurs trades de réaction au moins 5 minutes après (S31). Le spread qui s'élargit peut toucher un stop sans que le prix ait bougé (E34).
4. **Utiliser le régime pour la taille et l'agressivité, pas pour le sens.** « Combien », pas « quoi » (S38) ; réduire la taille quand l'amplitude propre et le VIX sont tous deux dans leur tiers bas, plutôt qu'allumer ou éteindre (S40) ; au plus une porte de volatilité grossière (S34).
5. **Ne pas changer de style selon un pronostic « tendance ou range ».** Les trois tests lus le montrent perdant ou nul (S37, S38, S39).
6. **Si l'on garde un indicateur de régime** : fenêtre courte, pondérée vers le récent (S36), avec hystérésis (S35), et jamais de probabilités calculées avec le futur (S34).
7. **Ne pas transposer une règle d'une séance ou d'un indice à l'autre sans la re-mesurer** (S9, S18, S19).
8. **Tester avec des témoins** : cases mélangées (S9, S22), marché aléatoire (S10, S39), filtre tiré au sort gardant la même part de trades (S45), test final regardé une seule fois (S10), tableau par année et résultats rapportés à la volatilité (S46).
9. **Ce qui manque** : aucune source lue ne mesure le gain net d'un stop ou d'une taille réglés sur la prévision d'amplitude (S11, S41 le disent). C'est à mesurer sur nos données.

### 2.22 Ce que cela change pour ScalpIA (faits du projet, pas des sources)

- **Deux horloges.** L'heure du serveur de Fusion est GMT+2, ou GMT+3 pendant l'heure d'été américaine (`docs/recherche/fusion_indices.md`), et la journée du serveur commence à 17:00 à New York (`labo/horaires.py`). L'heure du serveur suit donc l'horloge de New York. Pour un indice européen ou asiatique, il faut en plus l'heure locale de sa bourse, qui change d'heure d'été à d'autres dates. Les variables d'heure doivent exister dans les deux horloges (2.2).
- **Pas encore de calendrier d'annonces.** `labo/calendrier.py` ne contient que les jours fériés et les demi-séances américains. Un calendrier d'annonces daté (date, heure, fuseau, type) doit être ajouté comme fichier de données, tiré de sources officielles, jamais de mémoire (2.14).
- **Le spread historique n'est pas celui de Fusion.** Les ticks du projet viennent de l'archive publique d'Exness (`docs/ETAT.md`) ; d'après les fichiers voisins, le spread des tests est un spread de Fusion simulé autour du prix milieu. Le profil horaire de l'**amplitude** peut donc s'apprendre sur l'historique. Le profil horaire du **spread** et sa conduite pendant les annonces et le roulement ne peuvent se mesurer que sur le flux réel du compte Fusion.
- **Le nombre de ticks a changé d'échelle** au cours de l'historique (fichiers voisins). Toute variable d'activité fondée sur le nombre de ticks doit être rapportée à sa propre normale récente, sinon elle mesure surtout le calendrier (même piège que dans S44).
- **Découpage des données** (`docs/ETAT.md`) : recherche du 1er août 2019 au 30 novembre 2025, contrôle du 1er décembre 2025 au 31 mai 2026, période scellée ensuite. Les profils et seuils doivent être estimés sur la seule période de recherche, en fenêtre glissante.

---

## 3) Hypothèses testables

Chaque hypothèse vient d'une source lue. Aucune ne vient d'un souvenir de l'histoire des marchés. Les chiffres « annoncés » sont ceux des sources, sur leurs marchés ; ils ne disent rien de sûr sur un CFD d'indice chez Fusion : c'est ce que les tests diront.

Avertissement honnête : dans cette famille, les sources concluent presque toutes « la taille se prévoit, le sens non ». La plupart des hypothèses ci-dessous sont donc des **mesures**, des **réglages** (distances, taille, seuil de coût), des **protections** (fenêtres sans entrée) ou des **variables pour le modèle**. Les quelques règles de sens (H4, H5, H9, H12, H16) sont à tester surtout pour fermer la piste proprement, ou comme témoins du banc d'essai.

### Conventions communes (à figer avant tout test)

- **Prix du signal** : le prix milieu, (bid + ask) / 2. Jamais le bid seul (2.10, 2.12).
- **Exécution** : achat à l'ask, vente au bid, avec les mêmes conventions de délai et de coûts que dans les fichiers voisins de ce dossier. Coût `c` d'un aller-retour = un spread.
- **Deux horloges** : `m_NY` = minute de la journée à l'heure de New York ; `m_loc` = minute de la journée à l'heure locale de la bourse de l'indice (2.2, 2.22).
- **Notations** :
  - `r(t)` : rendement du prix milieu sur la minute t, en pb.
  - `amp(t, T)` : amplitude (plus haut − plus bas du prix milieu) sur les T minutes qui suivent t.
  - `normale(m, T)` : médiane de `amp` pour la même minute de départ m et la même durée T, sur les N derniers jours valides (N = 20 par défaut, comme S11).
  - `act(t, w)` : amplitude des w dernières minutes divisée par sa propre `normale` (S11).
  - `sigma_m` : écart-type de `r` à la minute m de la journée, sur les N derniers jours.
  - `fact_jour(d)` : amplitude journalière moyenne des 5 derniers jours, rapportée à ses terciles glissants sur 250 jours (S40) ; connu avant l'ouverture.
  - `prev(t, T)` : amplitude prévue pour les T prochaines minutes (H3).
  - `porte(t, T) = prev(t, T) / spread(t)` : mouvement attendu compté en spreads.
  - `VR(q)` : ratio de variance à q minutes (voir le vocabulaire).
  - `erreur typique` : moyenne de |log(amplitude réelle / amplitude prévue)|, reconvertie en pourcentage (S11).
  - Taux de réussite d'équilibre pour un objectif et un stop de même taille `d` : `(d + c) / (2 d)` (même calcul que dans le fichier voisin sur l'avance/retard).
- **Témoins**, lancés avec le même code que la mesure :
  - **mélange des cases** : permuter au hasard, 500 à 1 000 fois, les cases horaires à l'intérieur de chaque séance (ou les dates), et comparer le meilleur |t| réel au meilleur |t| des mélanges (S9, S22) ;
  - **marché aléatoire** : chaque bougie d'une minute est retournée en miroir avec une chance sur deux ; il garde la volatilité et ses phases, sans direction (S10, S39) ;
  - **filtre tiré au sort** : un filtre qui garde la même part de trades, tiré au moins 200 fois (S45) ;
  - **jour témoin** : même jour de la semaine, même heure, sans annonce (S29) ;
  - **règle sans filtre** : la règle de départ, toujours active.
- **Comptage** : compter tous les tests lancés ; erreurs-types calculées par jour et non par trade (S39 ; dans E36, des t de −2,95 et +2,54 deviennent −1,07 et +1,57 une fois regroupés par jour) ; test final regardé une seule fois (S10).
- **Estimation** : profils, seuils et coefficients estimés sur le passé seulement, en fenêtre glissante, sur la période de recherche (2.22).
- **Échelle de coût de test** : faible = quelques heures de code sur les barres d'une minute d'un indice ; moyen = données supplémentaires simples (calendrier d'annonces, plusieurs indices) ; élevé = modèle lourd ou données externes (VIX, options).
- **Échelle de gain attendu** : faible = les sources annoncent un gain nul ou inférieur au coût ; moyen = effet réel et utile de façon indirecte (filtre, réglage, taille) ; élevé = effet réel qui décide de la suite du projet.

### H1 — Carte « amplitude contre spread » par minute, par séance et par type de jour (mesure de base)

- **Sources** : S1, S9, S12, S19, S18, S6, S7, S10, E34.
- **Définition** : pour chaque indice candidat, chaque minute de la journée (dans les deux horloges) et chaque durée T ∈ {1, 2, 5, 10, 15, 30 min}, calculer sur fenêtre glissante : `A(m, T)` = médiane de `amp` ; `Sp(m)` = spread médian à cette minute ; `Q(m, T) = A(m, T) / Sp(m)` ; `part(m, T, k)` = part des fenêtres où l'amplitude vaut au moins k spreads, k ∈ {2, 3, 5}. Découper ensuite par séance (Asie, Europe, Amérique, après la clôture, heure du roulement), par jour de la semaine, par jour avec ou sans annonce américaine, par jour où les États-Unis sont fermés, et par tercile de `fact_jour`.
- **Ce qu'on vérifie** : (a) `Q` varie d'un facteur 2 ou plus dans la journée ; (b) le classement des tranches horaires selon `Q`, mesuré une année, se retrouve l'année suivante (critère proposé ici : corrélation de rang d'au moins 0,8) ; (c) les trois zones en U de S1 et les bornes de 2.1 se retrouvent sur le CFD.
- **Sens** : aucun (mesure). **Horizon** : 1 à 30 minutes. **Heures** : toutes.
- **Annoncé** : écart-type horaire de 10 à 21 pb la nuit contre 29 à 51 pb en séance américaine (S12) ; amplitude par demi-heure de 14,91 à 8,41 puis 12,19 points (S9) ; amplitude médiane par séance de 200, 104 et 78 points sur le Nasdaq (S19) ; spreads 3 à 5 fois plus larges hors séance d'après des pages commerciales (E34).
- **Échecs connus** : le profil change avec les années (S1, S44), avec le niveau de volatilité (S2), avec l'heure d'été (S10), avec les horaires de la bourse (S7). Le spread historique du projet est simulé (2.22) : le dénominateur de `Q` est à refaire avec le spread réel de Fusion.
- **Complète** : la carte du « mur des coûts » et la « porte de coût » des fichiers voisins (avance/retard, zone de bruit) ; ce qui est ajouté ici : les trois zones sur 24 heures, les deux horloges, le type de jour et le régime.
- **Coût de test** : faible. **Gain attendu** : élevé, parce que cette carte décide des heures, de l'indice et de la durée des trades avant toute règle.

### H2 — Profil glissant contre profil fixe, et profil par régime de volatilité

- **Sources** : S2, S3, S1, S44, S11.
- **Définition** : prévoir `amp(t, T)` pour T ∈ {5, 15, 30 min} avec quatre profils et comparer leur `erreur typique` : (a) profil fixe calculé sur toute la période de recherche ; (b) `normale(m, T)` glissante ; (c) un profil par régime : `normale` calculée seulement sur les N derniers jours du même tercile de `fact_jour` ; (d) le profil (b) multiplié par une correction par régime et par bloc de séance (90 premières minutes, milieu, 30 dernières minutes de la séance comptant : les blocs de S2).
- **À balayer** : N ∈ {10, 20, 40, 60 jours} ; 2 ou 3 régimes ; régime mesuré sur 1, 5 ou 20 jours.
- **Ce qu'on vérifie** : (b) fait mieux que (a) ; (c) ou (d) font mieux que (b) surtout à l'ouverture et à la clôture ; en régime calme, le rapport « fin de séance / milieu de séance » est plus bas qu'en régime nerveux.
- **Sens** : aucun. **Heures** : séance comptant surtout.
- **Annoncé** : en régime calme le profil est « presque plat vers la clôture », en régime nerveux il est raide ; diviser par le profil moyen « surestime nettement » en période calme (S2). Volatilité de clôture environ 3 fois celle de midi en moyenne (S2). Part de la dernière heure dans l'amplitude de la séance : 0,447 puis 0,390 (S44).
- **Échecs connus** : même avec le régime, les 90 premières et 30 dernières minutes restent mal expliquées en régime calme (S2) ; plus la volatilité est haute, plus l'estimation est incertaine (S1).
- **Coût de test** : faible. **Gain attendu** : moyen : des stops et des objectifs mieux réglés aux deux moments où le marché bouge le plus.

### H3 — Prévoir l'amplitude à l'horizon d'un scalp : normale de l'heure × activité récente amortie × niveau du jour

- **Sources** : S11, S8, S4, S39, S42, S31.
- **Définition** : `prev(t, T) = normale(m, T) × act(t, w1)^a × act(t, w2)^b × k`, où a, b et k viennent d'une régression linéaire des logarithmes des amplitudes, estimée sur les années précédentes seulement (méthode de S11). Variantes : ajouter `fact_jour` ; ajouter un coefficient par minute autour des annonces (rapports mesurés en H6) ; ajouter le nombre de ticks rapporté à sa propre normale (à la place du volume de S8).
- **À balayer** : T ∈ {5, 15, 30, 60, 120 min} ; w1 ∈ {15, 30, 60, 120 min} ; w2 ∈ {2 h, 6 h, séance précédente}.
- **Ce qu'on vérifie** : (1) à T = 120 minutes on retrouve l'ordre de S11 : modèle, puis heure seule, puis « comme la dernière fenêtre », puis amplitude journalière moyenne ; (2) l'ordre tient aux horizons courts ; (3) le modèle bat « heure seule » avec t ≥ 2 sur la période de contrôle ; (4) la bande censée contenir 80 % des cas en contient 80 %, à 2 points près.
- **Usage, à tester ensuite sur les règles des autres familles** : stop = `ks × prev`, objectif = `kc × prev`, avec ks et kc ∈ {0,25 ; 0,5 ; 0,75 ; 1} ; entrée seulement si `porte(t, T) ≥ θ`, θ ∈ {2, 3, 5, 8} ; taille de position inversement proportionnelle à `prev`.
- **Sens** : aucun. **Horizon** : 5 minutes à 2 heures. **Heures** : toutes.
- **Annoncé** : erreur typique de 40,1 % (39,5 % au test final) contre 47,0 % (45,6 %) pour l'heure seule, 64 % pour « comme les deux dernières heures », 65 à 71 % pour l'amplitude journalière moyenne ; exposants 0,30 et 0,24 ; bande à 80 % de 0,59 à 1,74 fois la prévision (S11). La taille d'une fenêtre se prévoit (de 7,5 à 38,2 % d'un dixième à l'autre, S39).
- **Échecs connus** : sous-estime les heures d'annonce (S11) ; « aucun bénéfice de trading testé » (S11, S41) ; un indicateur savant doit d'abord battre la volatilité de la veille, qui est gratuite (S42).
- **Coût de test** : faible à moyen. **Gain attendu** : élevé comme socle des distances, de la taille et du seuil de coût ; nul pour le sens.

### H4 — Retournement à une minute selon l'heure (la forme en S)

- **Sources** : S5, S3, S23, S17, S4, E22.
- **Définition** : par tranche de 15 minutes de la séance locale et par jour de la semaine, mesurer sur le prix milieu : `rho1` = autocorrélation des rendements d'une minute ; `P_ret` = part des variations d'une minute consécutives (non nulles) de signe opposé ; `VR(q)` pour q ∈ {2, 5, 10, 15}. Règle à tester : quand |r(t)| ≥ k × `sigma_m`, entrer contre ce mouvement à la cotation suivante ; objectif = x fois le mouvement ; stop = y fois le mouvement au-delà ; sortie au temps après H minutes ; seulement dans les tranches où `P_ret`, estimé sur les mois précédents, dépasse p0.
- **À balayer** : k ∈ {1 ; 1,5 ; 2 ; 3} ; x ∈ {0,3 ; 0,5 ; 1} ; y ∈ {0,5 ; 1 ; 1,5} ; H ∈ {2, 5, 10 min} ; p0 ∈ {0,52 ; 0,55}.
- **Sens** : contre le dernier mouvement d'une minute. **Heures** d'après S5 : fin de matinée et début d'après-midi de la séance américaine, et dernier quart d'heure ; pas le premier quart d'heure ni la fin d'après-midi ; plus de retournements le vendredi après-midi.
- **Annoncé** : 60 à 62 % de retournements en fin de matinée contre 51 à 52 % à l'ouverture ; autocorrélation à 1 minute de −0,09 à −0,13 en milieu de journée (S5, prix de transaction, 1983–1988, avant frais).
- **Échecs connus** : une partie du retournement mesuré par S5 est le rebond entre bid et ask ; sur 5 minutes l'autocorrélation du future est d'environ 0,01 (S3) ; l'effet était déjà moins net dans la seconde moitié de l'échantillon de S5 ; sur un indice comptant l'autocorrélation positive est un artefact (S4, E22). Avec un objectif et un stop égaux à 2 spreads, le taux de réussite d'équilibre est de 75 % (calcul fait ici avec la formule des conventions).
- **Coût de test** : faible. **Gain attendu** : faible comme règle (probablement sous le coût une fois mesuré sur le prix milieu) ; moyen comme variable (« le marché se retourne-t-il plus que d'habitude à cette heure ? »).

### H5 — Volatilité inattendue : un interrupteur « contrer ou suivre »

- **Sources** : S23, E33, S41.
- **Définition** : `surprise(t, w) = volatilité réalisée des w dernières minutes / volatilité prévue pour ces mêmes minutes` (prévue par H3, avec les données disponibles w minutes plus tôt). Étape 1 (mesure) : `VR(q)` et `rho1` par classes de volatilité prévue et de `surprise` ; on attend le signe de S23 : plus de retournements quand la volatilité prévue est haute, plus de prolongations quand la surprise est haute. Étape 2 (règles) : n'autoriser une règle de retournement (H4, ou celles du fichier voisin sur le retour à la moyenne) que si `surprise ≤ s_bas` ; n'autoriser une règle de suivi que si `surprise ≥ s_haut`.
- **À balayer** : w ∈ {15, 30, 60 min} ; s_bas ∈ {0,8 ; 1,0} ; s_haut ∈ {1,3 ; 1,5 ; 2,0}.
- **Sens** : contre le mouvement quand l'agitation est attendue, avec lui quand elle dépasse la prévision. **Horizon** : 5 à 30 minutes.
- **Annoncé** : lien négatif avec la volatilité prévue (−6,3 à −7,8 millièmes), positif avec la volatilité inattendue (+12,7 à +17,6 millièmes) ; 1 à 5 % de variance expliquée (S23, future S&P 500, 1993–2007, sans frais ni règle de trading).
- **Échecs connus** : effet faible ; l'effet journalier correspondant « a presque disparu » (S23) ; un filtre part avec un handicap (racine de f, S45) et doit battre un filtre tiré au sort ; aucune source lue ne l'a testé avec des frais.
- **Coût de test** : moyen (il faut H3 d'abord). **Gain attendu** : faible à moyen : plutôt une variable pour le modèle qu'une règle.

### H6 — Fenêtres d'annonces : mesurer le spread et l'amplitude, puis interdire les entrées

- **Sources** : S24, S25, S26, S27, S28, S29, S31, S32, E13, E14, E19, E34.
- **Définition** : un calendrier d'annonces daté, chargé comme fichier de données (date, heure, fuseau, type), connu à l'avance (2.14, 2.22). Classes : décision de la Fed (communiqué, puis conférence de presse), emploi, CPI, PPI, annonces de 10:00 (ISM, confiance des consommateurs…), autres ; pour un indice européen, ajouter la BCE et la Banque d'Angleterre. Mesures, minute par minute de −30 à +60 minutes, par rapport au **jour témoin** : rapport des spreads, rapport des amplitudes, nombre de ticks, temps mis par le spread pour revenir sous 1,2 fois sa normale. Règle : aucune nouvelle entrée de x minutes avant à y minutes après ; variante : fermer aussi les positions ouvertes z minutes avant.
- **À balayer** : x ∈ {1, 2, 3, 5, 10 min} ; y ∈ {1, 2, 5, 15, 30, 40 min} ; z ∈ {aucune fermeture, 1, 2 min}.
- **Sens** : aucun. **Heures** : 8:30, 10:00 et 14:00 à 14:30 (New York) aujourd'hui d'après les sources, mais à lire dans le calendrier, pas à coder en dur.
- **Annoncé** : ajustement en une minute (S24) ou dans la barre de 5 minutes (S25) ; volume de 48 à 817 contrats par 10 secondes (S27) ; calme avant (0,67 à 0,86 fois la normale avant la Fed) et 2,7 à 3,0 fois dans l'heure après (S31) ; excès de volatilité 15 minutes (S24) à 40 minutes (S29) ; spread +5,3 % dans les 10 dernières secondes sur le future (E13), +30 % de 3 minutes avant à 3 minutes après sur l'ETF (S28) ; sur CFD, 8 à 15 points sur le Nasdaq d'après des pages peu fiables (E34) ; pas de sens exploitable (S31, S32).
- **Test utile** : comparer chaque règle des autres familles dans et hors de ces fenêtres ; vérifier si l'heure qui suit l'annonce, plus ample avec un spread redevenu normal, offre plus de mouvement par spread (lien avec H1 et H3).
- **Échecs connus** : un test sur données côté bid ne voit pas les pointes de spread et embellit tout (S31, S10) ; un filtre « jour d'annonce » n'a rien changé aux deux signaux valides de S32 : la fenêtre est une **protection** contre le coût et le glissement, pas une source de gain. Le spread réel ne se mesure que sur le compte Fusion (2.22).
- **Complète** : l'hypothèse « fenêtres d'annonces » du fichier voisin sur l'avance/retard ; ce qui est ajouté ici : la mesure contre un jour témoin, les classes d'annonces, la fermeture avant l'annonce.
- **Coût de test** : moyen (calendrier à charger). **Gain attendu** : moyen, peut-être élevé pour un scalpeur à stops serrés, comme protection.

### H7 — Type de jour d'annonce et taille de la première réaction, comme variables de séance

- **Sources** : S33, S31, E19, S27, S26.
- **Définition** : variables connues au moment d'entrer : classe du jour (Fed, emploi, CPI, PPI, calme, veille d'annonce) ; avant ou après l'annonce ; `reaction = |variation du prix milieu sur les 15 minutes qui suivent l'annonce| / normale` de cette fenêtre. Mesures : amplitude, `porte` et résultat des règles des autres familles, par classe et par heure ; puis l'après-midi selon que `reaction` est au-dessus ou au-dessous de sa médiane.
- **Ce qu'on vérifie** : (a) avant le communiqué de la Fed, l'amplitude est sous la normale et la porte de coût (H3) s'ouvre moins souvent ; (b) la veille d'une annonce ne diffère pas d'un jour calme ; (c) après une petite réaction, le reste de la séance est plus « haché » (moins favorable aux règles de suivi).
- **Sens** : aucun.
- **Annoncé** : 0,67 à 0,86 fois la normale avant la Fed (S31) ; veille d'annonce identique à un jour calme sur 379 jours (S33) ; après une petite réaction, après-midi haché dans 23,0 % des cas contre 13,5 % après une grande (t d'environ 1,7, non significatif) (S33).
- **Échecs connus** : petits échantillons (90 à 136 jours par classe dans S33, 63 jours de Fed dans S31) ; les niveaux de gain de S33 viennent d'une chaîne de test que l'auteur a reconnue biaisée ; le résultat (c) n'est qu'une tendance.
- **Coût de test** : moyen. **Gain attendu** : faible à moyen (variables de contexte).

### H8 — Indices européens : trois blocs réglés sur l'horloge de New York, lundi, jours où les États-Unis sont fermés

- **Sources** : S6, S29, S10, E32, E37.
- **Définition** : pour GER40, FRA40, UK100 et EUSTX50, découper la séance en trois blocs définis par l'heure de New York : B1 = de l'ouverture européenne à 8:30 ; B2 = de 8:30 à 9:30 ; B3 = de 9:30 à la clôture européenne. Mesurer amplitude, spread et `Q` (H1) par bloc et par jour de la semaine ; selon qu'une annonce américaine tombe ou non à 8:30 ou à 10:00 ce jour-là ; les jours où les États-Unis sont fermés (le calendrier existe déjà dans `labo/calendrier.py`) ; et pendant les semaines où l'écart d'heure d'été entre l'Europe et New York est inhabituel.
- **Ce qu'on vérifie** : (a) en B2, mardi à vendredi dépassent le lundi de 12 à 61 % ; en B1 de 0 à 12 % seulement ; (b) sans annonce américaine, les pics de B2 et de 10:00 sont bien plus bas ; (c) les jours où les États-Unis sont fermés, les pics et la marche d'ouverture de New York disparaissent : l'après-midi européen offre moins de mouvement par spread ; (d) exprimées à l'heure de New York, ces mesures ne bougent pas quand l'écart d'heure d'été change.
- **Sens** : aucun.
- **Annoncé** : chiffres de 2.2 et 2.5 (S6, indices comptant, 2000–2006) ; le pic du DAX passe de 15:30 à 14:30 pendant les 134 à 135 jours d'écart inhabituel (S10) ; l'effet « lundi » disparaît quand on tient compte des jours fériés britanniques et américains (E37).
- **Échecs connus** : S6 date de 2000–2006 et porte sur des indices comptant ; la structure a été revue en 2007–2011 (E32) et sur CFD (S10), mais les pourcentages sont à remesurer.
- **Coût de test** : faible. **Gain attendu** : moyen si l'indice retenu est européen : bon axe du temps et bonnes variables de type de jour ; sinon faible.

### H9 — Témoins négatifs : cases horaires, jour de la semaine, nuit, même demi-heure, première heure contre dernière heure

- **Sources** : S9, S10, S12, S13, S14, S16, S17, S20, S21, S22, S5, E2.
- **Définition** : sur l'indice retenu, calculer le rendement moyen du prix milieu par case d'une demi-heure et par jour de la semaine, brut et net. Appliquer le **mélange des cases** et le **marché aléatoire**. Tester en plus, comme règles attendues nulles après frais : (1) acheter de 02:00 à 03:00 (New York) ; (2) acheter ou vendre selon le jour de la semaine ; (3) à la demi-heure h, prendre le sens du rendement de la même demi-heure la veille ; (4) dernière heure dans le sens de la première ; (5) acheter à la clôture, vendre à l'ouverture.
- **Sens** : celui de chaque règle. **Sortie** : fin de la case.
- **Annoncé** : (1) 1,48 pb brut (t = 7,13) de 1998 à 2020, Sharpe −0,5 après spread (S12), zéro depuis 2021 (S13), −2,56 à −4,51 pb nets sur CFD pour la fenêtre 02:00-06:00 de Berlin (S16) ; (2) lundi à t = 2,75 mais battu par 41,1 % des mélanges (S22), et rien hors échantillon (S21) ; (3) coefficient négatif sur les futures d'indices (E2), négatif après spread entre actions (S20) ; (4) même signe 48,5 à 50,8 % des jours, −1,0 à −3,6 pb par trade (S17), −10,84 dollars par séance (S9) ; (5) significatif avant frais, plus après (S14, S15).
- **À quoi cela sert** : d'abord à **valider le banc d'essai** : il doit répondre « rien » là où les sources disent « rien ». Ensuite à garder une trace : si le modèle d'IA se met à utiliser l'heure pour prévoir le sens, il doit battre le mélange des cases.
- **Échecs connus** : avant frais il y a bien une structure (41 fenêtres sur 1 120 contre 1 sur marché aléatoire, S10) : un test sans coûts donnera de faux espoirs. Les minutes de roulement et de fixing créent de faux effets avec des données côté bid (S10).
- **Coût de test** : faible. **Gain attendu** : faible en argent ; élevé comme garde-fou contre les fausses découvertes.

### H10 — Bornes d'horloge : une variable d'activité et de coût d'exécution

- **Sources** : E24, S28, S10.
- **Définition** : variables `minute mod 15`, `minute mod 30`, secondes écoulées depuis la dernière borne (heure ronde, demi-heure, quart d'heure). Mesurer, dans les 10, 30 et 60 secondes qui suivent chaque borne, par rapport aux autres secondes de la même heure : nombre de ticks, spread, variation absolue du prix milieu ; et l'autocorrélation de la minute qui précède la borne.
- **Ce qu'on vérifie** : l'activité est plus forte juste après la borne ; le spread payé par une entrée placée dans la minute qui suit une borne est-il plus large ?
- **Sens** : aucun.
- **Annoncé** : sur cryptomonnaies, +26 % de trades, +32 % de volume et +26 % de variation absolue dans les 10 premières secondes d'un quart d'heure ; gain brut prévisible d'environ 0,5 pb (E24, synthèse seulement) ; sur l'ETF S&P 500, chute de profondeur à 10:00:00 pendant environ 175 millisecondes (S28).
- **Échecs connus** : rien n'est établi sur les indices ; les effets vus sont à l'échelle de la seconde ou moins ; aucune fenêtre de 15 ou 30 minutes n'est rentable sur CFD d'indices (S10).
- **Coût de test** : faible. **Gain attendu** : faible (une variable d'exécution, au mieux).

### H11 — Régime d'amplitude (calme, normal, nerveux) avec hystérésis : il règle les distances, la taille et le seuil de coût

- **Sources** : S39, S37, S38, S40, S34, S35, S36, E27, E30.
- **Définition** : trois indicateurs de niveau d'agitation, tous connus au moment de décider : (a) au jour : `fact_jour` (S40) ; (b) dans la journée : `act(t, w)` (S11) ; (c) rapport entre une moyenne exponentielle rapide et une lente de |r| (E23, E27). Classement en régimes avec **hystérésis** : on entre en « nerveux » quand l'indicateur dépasse `h_haut`, on n'en sort que sous `h_bas` (S35) ; moyennes exponentielles plutôt que fenêtres uniformes (S36).
- **À balayer** : w ∈ {15, 30, 60, 120 min} ; demi-vies rapides ∈ {5, 15, 60 min} et lentes ∈ {1, 5, 20 jours} ; couples (h_haut, h_bas) ∈ {(1,2 ; 1,0), (1,5 ; 1,1), (2,0 ; 1,3)}.
- **Ce qu'on vérifie** : (1) l'amplitude de la fenêtre suivante diffère nettement selon le régime (attendu : oui) ; (2) appliqués aux règles des autres familles, des stops, objectifs, tailles et seuils de coût **proportionnels à l'amplitude prévue** font mieux que des valeurs fixes en points ; (3) tout réglage par régime bat la règle sans filtre, un **filtre tiré au sort**, et la coupe triviale « volatilité réalisée au-dessus ou au-dessous de sa médiane glissante » (E30) ; (4) l'effet n'apparaît pas à l'identique sur le **marché aléatoire** (dans S40, la moitié de l'effet y apparaissait).
- **Sens** : aucun : le régime ne choisit pas le sens du trade.
- **Annoncé** : amplitude du jour corrélée à +0,717 avec la veille (S37) ; jours d'expansion suivis d'un jour d'expansion 61 à 72 % du temps (S38) ; taille d'une fenêtre de deux heures prévisible (7,5 → 38,2 %, S39) ; filtre de volatilité : +0,068 R dont la moitié sur marché aléatoire, non confirmé au test final (S40) ; retard de détection de 2 à 3 observations, compromis vitesse contre fausses alertes (S35).
- **Échecs connus** : un filtre qui retire des trades perd d'abord la racine de la part gardée (S45) ; « un huitième de l'effet vu après coup est exploitable » (S40) ; un filtre d'expansion de volatilité ne se transpose pas d'un indice à l'autre (E27) ; un régime mesuré avec les données du jour même est une triche (S40, S34).
- **Coût de test** : faible à moyen. **Gain attendu** : moyen : contrôle du risque et du coût ; pas de gain de sens attendu.

### H12 — « Tendance ou range » des dernières heures : attendu nul

- **Sources** : S39, S37, S38, S32.
- **Définition** : ratio d'efficacité d'une fenêtre = |variation nette| / somme des |variations| par pas de 5 minutes ; « tendance » = tiers supérieur des fenêtres de même durée (S39). Au jour : |clôture − ouverture| / (haut − bas) (S37). Mesurer P(tendance sur les T prochaines minutes | tendance sur les T dernières) et P(tendance | range), pour T ∈ {15, 30, 60, 120 min}, et la même chose d'un jour au suivant. Règle à tester : suivre le mouvement des w dernières minutes si la fenêtre passée est une « tendance », le contrer sinon ; contre « toujours suivre », « toujours contrer » et le marché aléatoire.
- **Sens** : avec le mouvement après une tendance, contre lui après un range. **Sortie** : fin de la fenêtre T, ou stop à 1 R.
- **Annoncé** : 32,7 % contre 33,3 % (base : un tiers) dans la journée (S39) ; 30,0 % contre 33,3 % d'un jour à l'autre (S37) ; 45, 41, 46, 42 % après 1 à 4 jours de tendance, le taux de base (S38) ; basculer vers le style gagnant de la veille : −91,55 dollars par séance, t = −3,54 (S37) ; règles de bascule entre le 1er et le 30e centile de séquences de régimes tirées au sort (S38) ; sortie choisie par la prévision : −0,005 R (S39).
- **Échecs connus** : c'est l'échec lui-même qui est documenté. Un classifieur peut isoler des jours vraiment différents sans qu'aucune règle de sens n'en sorte (S32).
- **Coût de test** : faible. **Gain attendu** : faible ; l'intérêt est de fermer la piste avec nos données et d'éviter qu'un détecteur « tendance ou range » entre dans le robot sans preuve.

### H13 — Modèle à états cachés : seulement en version honnête, et contre la coupe triviale

- **Sources** : S34, S35, S36, S32, E23, E25, E28 à E31.
- **Définition** : modèle à 2 ou 3 états sur des variables d'agitation (logarithme de la volatilité réalisée, |r|, `act`), en barres de 1 ou 5 minutes. Ajusté sur une fenêtre qui finit **avant** la décision, ré-ajusté tous les n jours ; on n'utilise que les probabilités **filtrées** ; décision à la barre suivante. Comparer à la coupe triviale (E30) et à H11 sur : l'`erreur typique` de l'amplitude suivante, le nombre de bascules, le retard de détection en barres, et l'effet sur une règle par rapport à un filtre tiré au sort.
- **À balayer** : 2 ou 3 états ; fenêtre d'ajustement ∈ {20, 60, 250 jours} ; seuil de probabilité ∈ {0,5 ; 0,6 ; 0,7} avec ou sans hystérésis (0,6 / 0,4).
- **Sens** : aucun.
- **Annoncé** : Sharpe de 1,84 avec regard vers le futur contre 0,59 en version honnête, sous l'achat-conservation à 0,67 (S34) ; retard moyen de 9,4 barres d'une minute, règles perdantes (E25) ; la coupe triviale capte l'essentiel (E30) ; un résultat positif sur une seule année, non confirmé (E23) ; deux signaux « témoins positifs » à base de mélange gaussien et de probabilité de transition, que leur auteur dit lui-même contaminés (S32).
- **Échecs connus** : regard vers le futur par les probabilités lissées ou par un ajustement sur tout l'historique (S34, E31) ; retard (S35) ; avantage qui disparaît hors échantillon (E29).
- **Coût de test** : élevé. **Gain attendu** : faible. À faire en dernier, ou pas du tout si H11 suffit.

### H14 — Niveau du jour : la persistance de l'amplitude

- **Sources** : S37, S38, S42, S43, S48, S41, S40.
- **Définition** : prévoir l'amplitude de la séance du jour à partir de : amplitude de la veille ; moyenne des 5 derniers jours ; amplitude de la nuit ; amplitude des 30 premières minutes ; en option, données externes (VIX de la veille, VIX à 9 jours, VIX à 1 jour) si une source de données est ajoutée au projet. Indicateur « jour d'expansion » = amplitude au-dessus de sa médiane sur 60 jours ; longueur de la série de jours d'expansion.
- **Ce qu'on vérifie** : corrélation entre l'amplitude de la veille et celle du jour (attendue entre 0,65 et 0,78) ; ce que la nuit et les 30 premières minutes ajoutent ; comparaison avec la moyenne sur 20 jours, attendue moins bonne.
- **Usage** : facteur d'échelle du jour pour toutes les distances (H3) ; nombre de trades attendu (la porte de coût s'ouvre plus souvent un jour d'expansion).
- **Sens** : aucun : 52,4 à 57,2 % de séances en hausse quel que soit le régime (S43) ; aucun t au-dessus de 1,5 (S41).
- **Annoncé** : +0,717 (S37) ; +0,7849 et +0,7250 (S42) ; +0,6547 (S43) ; 61, 67 puis 69 à 72 % après un, deux, puis trois ou quatre jours d'expansion (S38) ; la volatilité implicite courte fait mieux que la volatilité réalisée sur 20 jours : R² de 0,53 contre 0,14 en 2023–2026 (S48) ; séance plus large de 0,26 amplitude typique quand le VIX à 9 jours dépasse le VIX (S41).
- **Échecs connus** : les variables d'options ne sont pas dans les données du projet ; l'amplitude propre à l'indice ne prévoit pas les jours de tendance (S40).
- **Coût de test** : faible (élevé avec des données externes). **Gain attendu** : moyen.

### H15 — Séances creuses et roulement : même règle, autre séance

- **Sources** : S18, S19, S10, S12, E34.
- **Définition** : pour chaque règle candidate des autres familles, donner le résultat net par bloc : Asie, Europe avant New York, séance comptant américaine, après la clôture, et une fenêtre de x minutes de part et d'autre du roulement et de la pause du courtier. Mettre en regard `Q` (H1) du même bloc.
- **À balayer** : x ∈ {5, 15, 30, 60 min} autour du roulement.
- **Ce qu'on vérifie** : (a) le résultat net d'une règle suit `Q` du bloc plus que la logique de la règle ; (b) une règle validée pendant la séance comptant ne l'est pas ailleurs ; (c) la fenêtre du roulement est toujours perdante.
- **Sens** : celui de la règle testée.
- **Annoncé** : douze cases perdantes sur douze, Londres pire pour trois règles sur quatre (S18) ; un motif à t = 3,6 qui ne vaut que 1,5 tick et meurt avec un tick de glissement de plus (S19) ; coûts hors séance comptant 2,5 fois plus élevés dans le modèle de S10 ; spread plus large après 16:30 (New York) sur le future (S12) ; pointes de 6 à 20 points pendant le roulement d'après des pages peu fiables (E34).
- **Échecs connus** : erreurs de moteur d'exécution qui fabriquent de faux gains, surtout avec des ordres en attente et des ouvertures en décalage (S18, S19, E36).
- **Coût de test** : faible. **Gain attendu** : moyen : évite de compter comme occasions des heures où le coût mange tout.

### H16 — Dérive avant les annonces de 10:00 : une variable descriptive, pas une règle

- **Sources** : S26, S24, S28, E21.
- **Définition** : pour les annonces de la classe « 10:00, heure de New York » (ISM, confiance des consommateurs, ventes de logements, production industrielle), `derive = variation du prix milieu sur les 30 minutes avant l'heure officielle / sigma` de cette fenêtre. Mesurer la part des cas où le signe de `derive` est celui de la variation des 1 à 5 minutes qui suivent l'annonce, par type d'annonce et par année.
- **Sens** (si on en faisait une règle) : celui de la dérive. **Sortie** : 1 à 5 minutes après l'annonce.
- **Annoncé** : pour 7 annonces, la dérive fait 15 à 69 % du mouvement total et commence environ 30 minutes avant ; rien avant l'emploi ni le CPI ; « négligeable » de 2003 à 2007 ; suivre le flux d'ordres rapporte un ordre de grandeur de moins que connaître la surprise (S26).
- **Échecs connus** : effet instable d'une période à l'autre (S26) ; il faudrait être en position pendant la minute de l'annonce, là où le spread saute (2.12) et où « personne hors du parquet » n'exécute à temps (S24) ; le gâteau entier de la première minute ne vaut que 10 pb pour qui connaît le sens (S28). Contredit H6 (pas de position pendant l'annonce).
- **Coût de test** : moyen. **Gain attendu** : faible.

### H17 — Protocole de stabilité pour toute règle retenue : par année, par régime, contre un filtre tiré au sort

- **Sources** : S46, S45, S44, S40, S1, S2, E26, E36.
- **Définition** : pour chaque règle qui entre dans la réserve : (a) tableau par année et par tercile de `fact_jour` : nombre de trades, gain net, taux de réussite, gain moyen ; part du gain total venant de la meilleure année et t sans elle (S46) ; (b) mêmes résultats exprimés en unités d'amplitude prévue (gain / `prev`) pour ne pas confondre volatilité et avantage (S46) ; (c) tout filtre ajouté doit battre au moins 200 filtres tirés au sort qui gardent la même part de trades, sur le gain moyen par trade et non sur le gain total (S45) ; (d) toute variable qui a une tendance avec le temps (nombre de ticks, niveau du spread) est rapportée à sa propre moyenne glissante avant d'être utilisée (S44) ; (e) un régime n'est jamais « découvert après coup » pour couper les mauvaises années (S46).
- **Critères proposés ici** (à figer avant de regarder) : pas plus de la moitié du gain dans une seule année ; même signe dans les deux moitiés de la période de recherche.
- **Sens** : aucun (protocole).
- **Annoncé** : une règle qui doit 78 % de son gain à une année tombe à t = 0,32 sans elle (S46) ; filtre gardant 50 % des trades : Sharpe multiplié par 0,71 s'il ne sait rien (S45) ; une variable corrélée à 0,79 avec le calendrier est corrélée à tout (S44) ; un filtre VIX choisi en échantillon finit 309 069e sur 460 800 hors échantillon (E26) ; 80 % d'un écart semestriel est du bruit (E36).
- **Coût de test** : faible. **Gain attendu** : élevé comme garde-fou.

### Ordre de test proposé

1. **H1 et H9** d'abord : la carte « amplitude contre spread », et les témoins négatifs qui valident le banc d'essai.
2. **H2, H3, H14** : la prévision d'amplitude (socle des distances, de la taille et du seuil de coût).
3. **H6** dès que le calendrier d'annonces est chargé ; **H15** ; **H8** si un indice européen reste candidat.
4. **H11 et H17**, appliqués aux règles venues des autres familles.
5. **H4, H5, H7, H10, H12** : mesures rapides, gain attendu faible ou nul, utiles pour fermer les pistes et pour les variables du modèle.
6. **H16 et H13** en dernier : coût élevé ou gain attendu faible.

---

## 4) Échecs et pièges documentés

Chaque ligne donne le piège, ce que la source a mesuré, et la parade. Les chiffres sont ceux des sources (détail en partie 2).

### 4.1 Règles qui ont échoué dans les sources (à ne pas refaire sans raison nouvelle)

1. **Choisir un sens selon l'heure ou la demi-heure.** Sur dix CFD d'indices, 0 fenêtre positive après frais sur 963 (S10). Sur le future S&P 500, la meilleure demi-heure a un t de 1,33 quand des cases mélangées donnent 1,97 en moyenne (S9). Parade : l'heure sert à prévoir la taille et le coût, jamais le sens.
2. **Acheter la nuit, ou l'heure 02:00-03:00 de New York.** 1,48 pb brut, Sharpe de −0,5 après le spread (S12) ; zéro en moyenne depuis 2021 (S13) ; sur CFD, −0,96 à +0,19 pb nets par nuit (S15) et −2,56 à −4,51 pb nets sur la fenêtre 02:00-06:00 de Berlin (S16). Le coût de portage d'un CFD s'ajoute au spread.
3. **Règles de calendrier** (jour de la semaine, tournant du mois, échéances, veilles de fêtes). Sur 9 452 règles, la meilleure tombe à une probabilité de 0,24 après comptage et de 0,99 hors échantillon (S21). Sur 22 cases, 41,1 % des mélanges font mieux que la meilleure (S22). Sur CFD, les 12 succès nets tiennent sur moins de 40 jours (S10).
4. **Rejouer la même demi-heure que la veille.** L'effet est entre actions, négatif après spread (S20) ; sur les futures d'indices le coefficient est négatif (E2) ; en change, les 150 règles sont négatives après frais (S10).
5. **Dernière heure dans le sens de la première, ou tenir le signe du début de séance.** Même signe 48,5 à 50,8 % des jours ; −1,0 à −3,6 pb par trade (S17) ; −10,84 dollars par séance sur le future S&P (S9). Une règle de ce type qui gagnait sur un indice ne s'est pas reproduite sur l'autre (S9).
6. **Acheter avant la décision de la Fed.** 0,492 % avant 2011, 0,047 % ensuite (S30) ; sur CFD, le gain tient sur 4 années sur 8 et ne passe pas le seuil fixé d'avance (S16) ; en version intrajournalière, −2,2 à −0,4 pb nets (S31).
7. **Contrer ou suivre la première réaction à une annonce.** 580 tests, 29 « réussites » : ce que donne le hasard (S31). La meilleure trouvaille passe de +15,7 pb à −5,7 pb au test final (S31). Plus rien après la sixième barre de 5 minutes (S32).
8. **« Bonne nouvelle = achat ».** Le signe de la réaction s'inverse selon l'état de l'économie (S25). Les tests sur CFD lus n'ont même pas de données de surprise (S31, S33).
9. **Trader la première minute d'une annonce.** Le prix s'ajuste en une minute (S24) ; un trader qui connaîtrait le sens gagnerait 9,99 pb, et 300 millisecondes de retard lui coûtent 0,44 pb (S28) ; dans les 10 premières secondes, 31,2 % seulement du mouvement vient de vraies exécutions (E13). Un robot de particulier arrive après, et paie un spread élargi.
10. **Changer de style (suivre ou contrer) selon « tendance ou range ».** Basculer vers le style gagnant de la veille : −91,55 dollars par séance, t = −3,54, soit −294 894 dollars (S37). Les indicateurs de bascule finissent entre le 1er et le 30e centile de séquences tirées au sort (S38). Dans la journée : 32,7 % contre 33,3 %, le hasard (S39).
11. **Modèle à états cachés comme signal.** Sharpe de 1,84 avec regard vers le futur, 0,59 en version honnête, sous l'achat-conservation (S34). Retard moyen de 9,4 barres d'une minute et règles perdantes (E25).
12. **Filtrer les trades par un régime de volatilité.** +0,068 R dont la moitié sur un marché aléatoire, non confirmé au test final (S40). Un filtre VIX choisi en échantillon finit 309 069e sur 460 800 hors échantillon (E26). 22 filtres sur 25 ont dégradé des stratégies rentables (S45).
13. **Transposer une règle à une autre séance ou à un autre indice.** Douze cases perdantes sur douze (S18) ; t de +2,9 à New York, −1,4 à Londres, +0,8 en Asie pour les mêmes règles (S19).
14. **Demander le sens à un modèle d'apprentissage nourri d'heures, de calendrier et de contexte.** Corrélation de rang hors échantillon de 0,0037 à 0,0064 ; la règle tirée du modèle perd 1,37 à 1,64 pb par trade (S47). Pour « tendance ou range », un modèle plus souple fait pire qu'un modèle simple (S39).
15. **Contrer chaque mouvement d'une minute aux heures « à retournements ».** L'effet mesuré en 1983–1988 l'était sur des prix de transaction ; les gains possibles étaient absorbés par les frais d'un trader hors du parquet (S5).

### 4.2 Pièges de mesure et de test

16. **Données côté bid.** Elles ne voient pas les pointes de spread autour des annonces ; autour du roulement, le bid baisse puis remonte sans vrai mouvement et fabrique de faux signaux (S31, S10). Parade : prix milieu pour le signal, spread réel mesuré pour l'exécution.
17. **Rebond entre bid et ask, cours périmés, prix mélangés.** Les prix de transaction exagèrent les retournements (S5). Un indice comptant montre une fausse autocorrélation positive (S4, E22). Un rendement de nuit mesuré du bid de clôture à l'ask d'ouverture est en partie un artefact (E35).
18. **Regard vers le futur.** Probabilités lissées ou modèle ajusté sur tout l'historique (S34, E31) ; régime classé avec l'amplitude du jour même : « un huitième de l'effet vu après coup est exploitable » (S40) ; profil horaire calculé sur toute la période, donc avec le futur. Parade : tout en fenêtre glissante, décision à la barre suivante.
19. **Moteur de test qui fabrique des gains.** Ordres limites mal résolus : +46,90 dollars par trade (t = 13,74), faux (S18). Entrée comptée au niveau théorique alors que la séance ouvrait au-delà : +447 000 dollars deviennent −70 000 (S19). Filtre de volume qui place l'entrée à un prix disparu : +0,90 R devient −0,17 et −0,16 R (E36). Une chaîne de test entière comptait un gain positif même sur un marché aléatoire ; une fois corrigée, aucune des 25 combinaisons n'a d'avantage, moyenne −0,08 R (S40). Parade : passer chaque règle sur le marché aléatoire ; il doit donner zéro.
20. **Compter ses essais.** Parmi des milliers de fenêtres il y en a toujours quelques-unes avec un grand t (S10, S21, S22). Cinq tranches et cinq jours font dix tests : deux t de 2,7 ne prouvent rien (S14). Parade : mélange des cases, seuil fixé d'avance, test final regardé une seule fois.
21. **Erreurs-types calculées par trade.** Les trades d'un même jour dépendent les uns des autres : des t de −2,95 et +2,54 deviennent −1,07 et +1,57 une fois regroupés par jour (E36) ; S39 regroupe ses erreurs par date. Parade : le jour est l'unité de comptage.
22. **Petits effectifs autour des annonces.** 63 jours de Fed, 47 conférences de presse, environ 95 rapports sur l'emploi et 95 CPI en huit ans (S31) ; classes de 90 à 136 jours (S33) ; les groupes de moins de 40 cas ne sont pas fiables (S10).
23. **Gain concentré sur une année ou une phase.** 78 % du gain dans une année, t de 0,32 sans elle (S46) ; 4 années positives sur 8 (S16) ; une règle qui gagne en 2024 et perd en 2023 et 2025 (S32) ; un ensemble de règles qui ne gagnait rien de 2015 à 2017 (E36). Parade : tableau par année (H17).
24. **Variables qui ont une tendance avec le temps.** Une variable corrélée à 0,79 avec le calendrier paraît corrélée à tout ; une fois la tendance retirée, il ne reste rien (S44). Dans le projet, le nombre de ticks est dans ce cas (2.22). Parade : rapporter chaque variable à sa propre normale récente.
25. **Profil horaire tenu pour fixe.** Il change avec les années (S1, S44), avec le niveau de volatilité (S2), avec les horaires de la bourse (S7), avec l'heure d'été (S10). Parade : profil glissant, deux horloges.
26. **Heures d'annonce codées en dur.** La décision de la Fed a connu trois horaires différents entre 1994 et 2019 (S30) ; les heures de la BCE citées dans S29 sont celles de 1999–2006. Parade : un calendrier daté, chargé comme une donnée.
27. **Croire les pages commerciales sur les spreads.** Elles se contredisent entre elles et l'une place un rapport sur l'emploi un samedi (E34). Parade : mesurer sur le compte réel.
28. **Le filtre qui « sauve » une règle.** « Si votre avantage n'existe qu'après un filtre de régime, vous n'avez en général pas d'avantage » (S34). Un filtre trouvé en regardant les mauvaises années est ajusté sur elles par construction (S46). Un filtre sans information coûte déjà la racine de la part gardée (S45).
29. **Confondre volatilité et avantage.** Un gain en dollars monte quand le marché bouge plus ; il faut le rapporter à l'amplitude (S46). La taille des mouvements se prévoit aussi bien sur un marché aléatoire : la prévoir ne dit rien du sens (S39).
30. **Prendre le jour de la semaine pour une cause.** Il résume surtout « jour avec ou sans annonce » et « jour où une grande place est fermée » (S6, E37) ; il explique 0,1 % de la variance sur le Nikkei (S4).
31. **Tester sans frais.** Avant frais, il y a bien une structure horaire (41 fenêtres sur 1 120 contre 1 par hasard, S10) et une prime de nuit (S12, S14). Après frais, plus rien. Un test sans coûts donne de faux espoirs.
32. **Résultats sans test final.** Dans S10, les résultats de calendrier, de périodicité et d'heure d'été sont des résultats de recherche, sans test final ; l'échantillon d'heure d'été inclut mars 2020. À relire comme des pistes, pas comme des preuves.

---

## 5) Variables utiles pour le modèle d'IA (features)

Règle générale tirée des sources : ces variables aident à prévoir **la taille du prochain mouvement et le coût du trade**, donc à savoir si une occasion vaut la peine et comment régler ses distances. Aucune source lue ne montre qu'elles prévoient le sens (2.6, 2.13, 2.15, 2.20). Toutes doivent être connues au moment de décider, et calculées en fenêtre glissante.

### 5.1 Heure (connue à l'avance)

| Variable | Définition | Sources |
|---|---|---|
| `min_NY` | Minute de la journée à l'heure de New York (ou tranche de 5 à 30 minutes) | S1, S9, S12 |
| `min_loc` | Minute de la journée à l'heure locale de la bourse de l'indice | S6, S7, S10 |
| `zone` | Asie, Europe, Amérique, après la clôture, roulement (bornes de S1 : 3:00, 9:30, 16:15, 17:00 à New York) | S1, S18, S19 |
| `depuis_ouverture`, `avant_cloture` | Minutes depuis l'ouverture de la séance comptant ; minutes avant sa clôture | S2, S9 |
| `depuis_ouverture_NY`, `depuis_0830_NY` | Pour un indice européen : minutes depuis 9:30 et depuis 8:30, heure de New York | S6, S10, S29 |
| `ecart_heure_ete` | 1 pendant les semaines où l'écart entre New York et l'Europe est inhabituel | S10 |
| `borne_horloge` | Minute modulo 15 et modulo 30 ; secondes depuis la dernière borne | E24, S28 |
| `autour_roulement` | Minutes avant ou après le roulement quotidien et la pause du courtier | S10, E34 |

### 5.2 Type de jour (connu à l'avance)

| Variable | Définition | Sources |
|---|---|---|
| `us_ferme`, `demi_seance_us` | Jour férié ou demi-séance aux États-Unis (déjà dans `labo/calendrier.py`) | S6 |
| `place_locale_fermee`, `uk_ferme` | Jour férié de la bourse de l'indice ; jour férié britannique | S6, E37 |
| `classe_jour` | Fed, emploi, CPI, PPI, annonce de 10:00, BCE, Banque d'Angleterre, jour calme | S31, S33, S6 |
| `nb_annonces_jour` | Nombre d'annonces programmées dans la journée | S6, S25 |
| `jour_semaine` | Lundi à vendredi. Faible une fois les deux lignes précédentes connues | S4, S6, E37 |

### 5.3 Annonces (calendrier daté, à charger)

| Variable | Définition | Sources |
|---|---|---|
| `min_avant_annonce` | Minutes jusqu'à la prochaine annonce, toutes classes, puis par classe | S24, S27, S31, E13 |
| `min_depuis_annonce` | Minutes depuis la dernière annonce, toutes classes, puis par classe | S24, S29, S32 |
| `coef_annonce` | Rapport d'amplitude habituel à cette distance de l'annonce (mesuré en H6 ; ordres de grandeur : 0,67 à 0,86 avant la Fed, 2,7 à 3,0 dans l'heure après) | S31, S29 |
| `reaction_15` | \|variation du prix milieu\| des 15 minutes après l'annonce de 8:30 (New York), divisée par sa normale ; connue 15 minutes après | S33 |
| `avant_ou_apres` | La grande annonce du jour est-elle déjà passée ? | S31, E19 |

Il n'y a pas de variable « surprise » (chiffre publié contre chiffre attendu) : le projet n'a pas ces données, et les tests sur CFD lus non plus (S31, S33).

### 5.4 Niveau d'agitation du jour (connu avant l'ouverture, ou tôt)

| Variable | Définition | Sources |
|---|---|---|
| `amp_veille_rel` | Amplitude de la veille divisée par sa médiane sur 60 jours | S37, S42, S43 |
| `fact_jour` | Amplitude moyenne des 5 derniers jours, en rang ou en tercile sur 250 jours | S40 |
| `serie_expansion` | Nombre de jours de suite où l'amplitude dépasse sa médiane | S38 |
| `amp_nuit_rel`, `amp_30min_rel` | Amplitude de la nuit, puis des 30 premières minutes, divisées par leur normale | S37, S11 |
| `vix_veille`, `vix9j_sur_vix`, `vix1j` | En option : volatilité implicite de la veille. Hors des données du projet | S48, S41, S40, S2 |

### 5.5 Activité dans la journée

| Variable | Définition | Sources |
|---|---|---|
| `act_15`, `act_30`, `act_60`, `act_120`, `act_360` | Amplitude des w dernières minutes divisée par sa normale de la même heure | S11 |
| `prev_T` | Amplitude prévue pour les T prochaines minutes (H3), T ∈ {5, 15, 30} | S11, S8 |
| `surprise_vol` | Volatilité réalisée récente divisée par la volatilité qui était prévue | S23 |
| `ewma_rapide_sur_lente` | Rapport de deux moyennes exponentielles de \|r\| (rapide, lente) | E23, S36 |
| `regime_amp` | Calme, normal ou nerveux, avec hystérésis (H11) | S35, S40 |
| `ticks_rel` | Nombre de ticks de la minute divisé par sa normale récente de la même heure | S8, S44, S47 |

### 5.6 Coût

| Variable | Définition | Sources |
|---|---|---|
| `spread_rel` | Spread du moment divisé par le spread médian de la même minute sur 20 jours | S12, S28, E13 |
| `porte_T` | `prev_T` divisé par le spread du moment : mouvement attendu compté en spreads | S10, S19, S32 |
| `spread_max_rel_5` | Plus grand spread des 5 dernières minutes, divisé par sa normale | E13, E14, E34 |
| `p_equilibre` | Taux de réussite qu'il faut pour ne pas perdre, à la distance choisie : `(d + c) / (2 d)` | calcul fait ici |

### 5.7 Retournement local (à garder surtout comme témoin)

| Variable | Définition | Sources |
|---|---|---|
| `rho1_w` | Autocorrélation des rendements d'une minute (prix milieu) sur les w dernières minutes | S5, S23 |
| `VR_5`, `VR_15` | Ratios de variance glissants à 5 et 15 minutes | S23, S41 |
| `p_ret_tranche` | Part habituelle de retournements dans cette tranche horaire (profil glissant) | S5 |
| `efficacite_w` | \|variation nette\| / somme des \|variations\| sur w minutes. Attendue sans pouvoir sur le sens | S39, S37 |

### 5.8 Mises en garde pour l'apprentissage

1. **Juger le modèle contre des témoins** : le même apprentissage sur un marché aléatoire et sur des cibles mélangées entre jours. Dans S47, le vrai marché donne +0,0037 à +0,0064 de corrélation de rang et le marché aléatoire −0,0050 à −0,0070 : presque le même zéro.
2. **Un modèle plus souple apprend plus de bruit** : pour « tendance ou range », les arbres font pire que la régression, qui fait pire que « rien ne change » (S39).
3. **Si une variable d'heure paraît prévoir le sens**, la soumettre au mélange des cases avant d'y croire (S9, S22).
4. **Pas de variable qui grandit avec le temps** sans la rapporter à sa normale : nombre de ticks, niveau du spread, niveau de l'indice (S44).
5. **Pas de valeur calculée avec le futur** : profil sur toute la période, régime lissé, amplitude du jour en cours (S34, S40).
6. **Séparer deux cibles** : (a) la taille du prochain mouvement et le coût, où ces variables sont utiles ; (b) le sens, où elles ne le sont pas d'après les sources. Un bon score sur (a) ne vaut pas preuve pour (b) (S39).
7. **Unité de comptage = le jour**, pas le trade, pour toute mesure de confiance (S39, E36).

---

## 6) Pistes non trouvées ou non vérifiées

1. **Spread de Fusion Markets selon l'heure et autour des annonces** : aucune source. Les pages de courtiers lues sont peu fiables (E34). À mesurer sur le compte, en priorité autour de 8:30, 10:00 et 14:00 (New York), du roulement, et pendant les heures d'Asie.
2. **Gain net de stops, d'objectifs ou de tailles réglés sur la prévision d'amplitude** : aucune source ne l'a mesuré ; S11 et S41 le disent elles-mêmes. C'est la suite logique de H3, à faire sur nos données.
3. **La forme en S des retournements (S5) et le lien avec la volatilité inattendue (S23)** n'ont été retrouvés dans aucune étude récente, ni sur prix milieu, ni sur CFD. H4 et H5 sont donc de vraies inconnues.
4. **Indices asiatiques (JP225, HK50, AUS200)** : un rapport de bourse qui s'arrête en 2012 (S7), une étude de 1994–1997 (S4), des résumés anciens (E35). Rien de récent, rien sur CFD en dehors des dix indices de S10.
5. **Volatilité par jour de semaine et par heure à la fois** : seulement S6 (2000–2006), E37 (un semestre de 2014) et E9 (un semestre de 2000). Pas d'étude récente sur futures ou CFD.
6. **Deux résumés tronqués, non lus** : une étude de 188 anomalies de calendrier sur les futures S&P 500, DAX et Nikkei (Carchano et Pardo, SSRN 1958587), et une étude de 2026 sur l'amplitude attendue de la séance du Nasdaq 100 selon le VIX de la veille (Backhaus, SSRN 7154758). Leurs résultats ne sont pas connus ici.
7. **Contradiction non levée sur la nuit** : le résumé E1 dit que les rendements autour de l'ouverture européenne « restent élevés après les coûts de transaction » ; S12 (Sharpe de −0,5 après le spread) et S13 (disparition depuis 2021) disent le contraire. E1 n'a été lu qu'en résumé. Les deux sources lues en entier l'emportent ici.
8. **Modèle à changement de régime sur le momentum intrajournalier** (E5, résumé) : il annonce qu'une stratégie « à seuils » fait mieux qu'une stratégie toujours active, tout en disant que la prévisibilité disparaît hors échantillon. Non lu en entier, non repris.
9. **Modèle à états cachés avec informations d'appoint** (E23) : lu en synthèse seulement, une seule année de données, avant frais. Non repris.
10. **Effet « quart d'heure »** (E24) : établi sur des cryptomonnaies, lu en synthèse seulement. Rien sur les indices. H10 est une simple vérification.
11. **Effets d'échéance et de jours fériés** : seulement des résultats de recherche à petit effectif dans S10, sans test final : DAX vendu dans l'heure avant le règlement Eurex, +8,7 points nets (t = 2,5, 96 cas) ; « triple échéance » sur le FTSE, t = 3,6 sur 32 cas ; FTSE après un jour férié, t = 3,3 sur 49 cas. L'auteur dit lui-même que les groupes de moins de 40 cas ne sont pas fiables. Un extrait annonce aussi un effet du troisième vendredi du mois sur le future S&P 500 (E12), non vérifié. Non repris comme hypothèses.
12. **Preuve par l'heure d'été** (2.2) : une seule source (S10), 134 à 135 jours, dont mars 2020. À confirmer sur nos données (H8).
13. **Banque centrale européenne et Banque d'Angleterre** : peu de matière. S29 (1999–2006) et S31 (une piste rejetée sur le DAX et le CAC après la BCE). Rien de lu sur l'effet de la Banque d'Angleterre sur le FTSE.
14. **Données de surprise** : les études universitaires les utilisent (S25, S26) ; les tests sur CFD n'en ont pas (S31, S33). Sans elles, on ne peut ni vérifier ni utiliser « grande surprise contre petite surprise » ; H7 utilise à la place la taille de la première réaction.
15. **Variables d'options** (VIX à 1 et 9 jours, gamma des teneurs de marché) : elles prévoient l'amplitude d'après S41, S43 et S48, mais elles demandent une source de données externe que le projet n'a pas.
16. **Études complètes de Krüger** (PDF en allemand) : non lues ; seules les pages web l'ont été. Plusieurs de ces pages portent des notes de correction de l'auteur (S33, S40, E36).
17. **Résultats annoncés sur futures, pas sur CFD** : presque tous les chiffres universitaires viennent de futures, d'indices comptant ou de fonds cotés (S1 à S6, S12, S20 à S30). Le passage au CFD (spread du courtier, pas de carnet, cotation propre au courtier) n'est documenté que par un praticien (S10, S11, S15 à S17, S31).
18. **Nombre de trades par jour** que laisse passer une porte de coût selon l'heure et le régime : aucune source ne le chiffre. C'est une mesure directe de H1 et H3, importante pour l'objectif du projet (beaucoup de trades par jour).
