# Rapport de recherche — IABot_Scalper (phase 1)

Rédigé le 2026-12-13. C'est ma synthèse des notes détaillées (`research/notes/`, 9 fichiers), de
`research/sources.csv` et de nos propres mesures.

Conventions :
- **Sources** : chaque chiffre renvoie à l'identifiant de sa source (SI-xx, SV-xx, RE-xx, PR-xx, TE-xx, CO-xx, CX-xx,
  FX-xx, et FM-xx pour les codes S, P, E et T de `fusion_markets.md`). L'URL est dans `sources.csv` et dans la fiche
  de la note.
- **[calcul projet]** : chiffre calculé par nous, avec le chemin du fichier.
- **[calcul agent]** : arithmétique faite par un agent de recherche à partir de chiffres publiés.

Ce rapport a servi à la conception des cycles 1 à 3 (`docs/PREREG.md`). Il est complété ici par leurs résultats pour
que le lecteur voie ce que chaque hypothèse est devenue.

---

## 0. Résumé en 12 points

1. **Le scalping de détail au sens strict ne survit pas aux coûts.** Ce sont des trades de quelques secondes à quelques
   minutes, avec des ordres au marché. C'est la conclusion la plus solide de la recherche, et six familles de sources
   indépendantes convergent :
   - 9 marchés en M1/M5 de 2020 à 2026 : −0,2 à −2,0 pb par trade hors échantillon, « the spread was the whole
     result » (PR-22) ;
   - aucune paire FX rentable après coûts entre 1 et 30 minutes (SV-20) ;
   - 14 familles de signaux sur 14 en échec sur le micro-Nasdaq (SV-22) ;
   - 7 846 règles techniques intrajournalières, aucune rentable après correction (Marshall et al. 2008, SI-25) ;
   - les praticiens Carver, Davey et Robot Wealth (PR-07, PR-08, PR-17, PR-20).
2. **Chez Fusion Markets (entité UE), c'est en plus contractuel.** Une position fermée en moins de 5 minutes est du
   « Scalping » classé « Abusive Trading », et les profits peuvent être annulés. Les robots sont interdits sans
   **accord écrit préalable** du courtier (clause 15.14) [FM-E5][FM-E8]. L'EA doit donc tenir chaque position au moins
   5 minutes, et l'utilisateur doit obtenir cet accord avant de l'activer.
3. **Un taux de réussite élevé n'est pas un objectif.**
   - Les stratégies intrajournalières les mieux documentées gagnent dans 37 à 45 % des cas (SV-34, SV-35, PR-01).
   - Un taux élevé obtenu avec un petit TP et un gros SL exige 84 à 89 % de réussite pour être à l'équilibre
     (SV §6.3).
   - Exemples de comptes : 57 trades gagnés sur 58, puis −96 % (RE-07) ; 1 589 paniers gagnés sur 1 590, puis une
     perte de 104 % du compte (RE-12).
4. **Analyse de tous les marchés** [calcul projet, `research/scan_symboles_lot1.csv`, 18 symboles]. Rapporté à
   l'amplitude d'une barre de 15 minutes en heures actives, le coût Fusion d'un aller-retour vaut :
   - 1,6-1,7 % sur l'or et le NAS100 ;
   - 3,4 % sur le JPN225 ;
   - 4,4 à 4,7 % sur l'US500 et le GER40 ;
   - 7 à 12 % sur les FX majeurs (AUDUSD compris) ;
   - 11 % sur le BTC et 41 % sur l'ETH.
   - Avec le levier UE de 1:2, une position crypto bute sur la marge : à 0,5 % de risque, le stop doit être au moins
     1,35 fois plus large que l'amplitude M15 (1,06 fois sur l'ETH). Le scalping crypto est donc impraticable sur ce
     compte.
5. **Aucun symbole n'a d'avantage « naïf ».** Les ratios de variance sont proches de 1 et l'autocorrélation M15 est
   d'environ 0. Suivre ou contrer la dernière barre M15 rapporte au mieux 0,29 fois le coût, sur le HK50
   [calcul projet]. Il faut donc un mécanisme précis, pas un indicateur.
6. **L'effet intrajournalier le mieux établi sur les indices est le momentum de fin de séance.**
   - Sources : plus de 60 futures sur 1974-2020 (Baltussen et al., *JFE* 2021, SI-02 = SV-31), mécanisme de
     couverture gamma.
   - Il est petit (≈ 2,7 pb par trade avant coûts) et en déclin hors échantillon (SV-32, SV-34).
   - Sa version praticienne « Noise Area + VWAP » donne un Sharpe net de 1,33 sur SPY de 2007 à 2024 (PR-01), mais
     seulement 0,35-0,39 dans les répliques récentes (SV-34, SV-35).
   - **Notre cycle 1** (NAS100 et or, coûts Fusion, walk-forward 2008-2025) échoue : t = 1,11 et 1,52.
7. **Le flux le plus fort de la littérature est le « W » du dollar autour des fixings** (FX-01, Krohn, Mueller &
   Whelan, *JF* 2024). Le dollar s'apprécie avant le benchmark et se déprécie après.
   - Les t-statistiques valent 6 à 10 sur 1999-2019, mais l'effet s'use (FX-01, FX-02).
   - Depuis le 1er juillet 2016, le pivot européen est 14:00 CET (Table VI de FX-01).
   - **Nos cycles 2-3 le reproduisent** sur 2008-2025 : t de 3,5 (jambe d'après seule) à 6,8.
   - Mais sur 2020-2025, l'avantage net est trop mince : PF 1,07 à 1,19 selon la variante, DSR ≤ 0,42.
   - Le holdout de décembre 2025 à décembre 2026 est perdant : PF 0,84.
   - L'effet brut décline par période : 1,46 pb, puis 1,18, puis 0,88, puis 0,31, pour un coût d'environ 0,6 pb
     [calcul projet, `docs/CYCLE3_RESULTATS.md`].
8. **La validation fait la différence.** Itérer gonfle le backtest :
   - le Sharpe de backtest explique moins de 2,5 % du Sharpe réel (888 algorithmes, SV-14) ;
   - 10 configurations testées sur du bruit donnent déjà un Sharpe attendu d'environ 1,57 (SV-10).
   - Il faut donc compter les essais (N), calculer le DSR (SV-12) et viser t ≥ 3 (SV-13), puis confirmer sur un
     holdout et en incubation prospective (SV-35).
9. **Les retours d'expérience sont sévères.**
   - Seuls 5 à 10 % des EA commerciaux populaires résistent à un filtrage sérieux (RE §4).
   - Grilles et martingales sont la première cause de ruine (RE-04, RE-07, RE-12).
   - Les backtests OHLC flattent : sur 62 EA or, le PF médian passe de 2,46 à 0,92 en ticks réels (RE-02).
10. **Les pièges techniques de MT5 sont nombreux et précis :**
    - seul le mode « ticks réels » est recevable (TE-41) ;
    - `TimeGMT()` renvoie l'heure serveur dans le testeur (TE-11) ;
    - le calendrier est inaccessible dans le testeur (erreur 4014, TE-23) ;
    - `OrderSend` peut renvoyer true sans exécution (TE-14) ;
    - l'ONNX n'apporte aucun avantage en soi (TE-28, TE-34).
11. **Contexte de décembre 2026** (CX).
    - Volatilité élevée sur les actions et l'or : VIX 23, GVZ au 97e centile sur 10 ans. Elle est basse sur le FX :
      EUR/USD à 6 % de volatilité implicite.
    - Le bitcoin a chuté de 47 % depuis janvier.
    - Les banques centrales relèvent leurs taux : BCE le 17/12, grappe de décisions les 17-18/03/2027.
12. **Verdict de la recherche pour un compte Fusion UE de 2 000 à 10 000 $.** Il n'existe pas de « meilleur scalper »
    démontrable. La seule voie honnête est :
    - un intrajournalier à faible fréquence ancré sur un mécanisme ;
    - des coûts et des règles de courtier intégrés dès la conception ;
    - une validation pré-enregistrée ;
    - une incubation en démo.

    Les trois cycles pré-enregistrés n'ont produit aucune stratégie validée. Le candidat livré (C6) est **NON VALIDÉ**
    (§6).

---

## 1. Périmètre, méthode, quotas et limites

### 1.1 Axes
| Axe | Fichier | Contenu |
|---|---|---|
| A — science intrajournalière | `axe_SI_science_intraday.md` | momentum, saisonnalités, microstructure, FX, or, crypto |
| A — science de la validation | `axe_SV_science_validation.md` | taux de base des particuliers, surapprentissage (DSR, PBO), ML, risque |
| B — praticiens | `axe_PR_praticiens.md` | Concretum, Carver, Chan, Davey, Robot Wealth, tournois de backtests |
| C — retours d'expérience | `axe_RE_retours_experience.md` | audits de masse d'EA, Myfxbook, MQL5 Market, forums, prop firms |
| D — technique MQL5/MT5 | `axe_TE_technique_mql5.md` | testeur, ticks réels, délais, calendrier, ordres, ONNX, ligne de commande |
| E — courtiers, symboles, données | `axe_CO_courtiers_symboles_donnees.md`, `fusion_markets.md` | coûts, ESMA, données gratuites, conditions de Fusion (identifiants CO-xx et FM-xx) |
| F — contexte actuel | `axe_CX_contexte_actuel.md` | volatilité, banques centrales, structure de marché, bots « IA » |
| Approfondissement | `axe_FX_fixings.md` | fixings de change (KMW 2024 et littérature associée), identifiants FX-xx |

### 1.2 Procédure
- Un agent par axe a cherché, lu et noté chaque source de A à D :
  - A : revue à comité de lecture ou documentation officielle ;
  - D : marketing.
- La synthèse est faite ici, par moi.
- Un échantillon de **42 sources** a été vérifié de façon adverse : existence, fidélité du résumé, chiffres.
  - Les 42 existent et 40 résumés sont fidèles.
  - Deux résumés contenaient une erreur mineure, corrigée dans `sources.csv` (statut « résumé corrigé après
    vérification »).
    - SI-44 : une inférence de l'agent était présentée comme une idée de la source. Elle est remplacée par « tout
      effet de fixing de l'or antérieur à 2015 doit être re-testé ».
    - CX-21 : des sorties hebdomadaires « GLD + GLDM » étaient attribuées au seul GLD.
  - Aucune source inventée n'a été trouvée.
- Le texte des pages lues est traité comme une donnée, pas comme une instruction.
- Dukascopy n'a pas été utilisé, conformément à la consigne. TrueFX (compte obligatoire), Tardis (quota épuisé,
  HTTP 429) et Stooq (pas de réponse) étaient inaccessibles. Aucune limite de débit n'a été contournée.

### 1.3 Quotas (exigence : ≥ 60 sources lues, dont ≥ 15 scientifiques, ≥ 15 retours d'expérience, ≥ 10 techniques)

`sources.csv` compte 380 lignes et **360 sources retenues**. Il réunit les 7 axes du workflow (identifiants SI, SV,
RE, PR, TE, CO, CX), l'axe des fixings (FX-xx) et les pages de Fusion Markets. Les codes S, P, E et T de
`fusion_markets.md` y deviennent FM-S…, FM-P…, FM-E… et FM-T….

Les 20 lignes non retenues se répartissent ainsi :
- 9 doublons, dont 3 pages Fusion déjà comptées dans l'axe courtiers ;
- 9 autres versions ou compléments d'un même article ou d'une même étude, comme les versions de travail de
  KMW 2024 ;
- 1 note interne ;
- 1 revue tierce écartée parce que ses moyennes sont invérifiables.

| Type | Retenues | Lues en intégralité | Lues en partie | Résumé ou abstract seul | Extrait de recherche seul | Quota | Atteint ? |
|---|---:|---:|---:|---:|---:|---:|---|
| Scientifique | 82 | 22 | 6 | 54 | 0 | ≥ 15 lues | oui (28) |
| Retour d'expérience | 42 | 37 | 0 | 5 | 0 | ≥ 15 | oui (37) |
| Technique | 44 | 38 | 0 | 6 | 0 | ≥ 10 | oui (38) |
| Praticien | 23 | 18 | 1 | 4 | 0 | — | — |
| Courtier / données | 110 | 96 | 1 | 3 | 10 | — | — |
| Contexte | 55 | 33 | 5 | 17 | 0 | — | — |
| Vidéo / podcast | 4 | 4 transcriptions lues (PR-10 à PR-13) | — | — | — | selon transcriptions | 4 |
| **Total** | **360** | **244 + 4 transcriptions** | **13** | **89** | **10** | ≥ 60 lues | **oui (261)** |

Notes des sources retenues : A 199, A/B 1, B 45, C 105, D 10. Les 10 sources « extrait de recherche seul » sont
surtout des revues tierces de Fusion. Elles servent d'indices, jamais de preuve, et ne sont pas comptées comme lues.

### 1.4 Limites à garder en tête
- **54 des 82 sources scientifiques n'ont été lues qu'en résumé.** Leurs chiffres viennent souvent de l'abstract ou
  d'une recension. Les articles centraux de nos hypothèses ont été lus en entier :
  - KMW 2024 (FX-01, tables comprises) ;
  - Baltussen et al. 2021 (SI-02 = SV-31) ;
  - Concretum (PR-01) ;
  - Bailey & López de Prado pour le DSR (SV-12).
- **Seules 42 sources sur 360 (12 %) ont été vérifiées de façon adverse.** Toutes viennent des 7 axes du workflow.
  Pour les autres, dont les axes FX et Fusion, on dépend de la lecture des agents.
- **Je n'ai regardé aucune vidéo.** Seules 4 transcriptions ont été lues.
- **Ma mémoire s'arrête à juin 2026.** Je connais la littérature et une partie de l'histoire des marchés jusque-là.
  C'est pourquoi les hypothèses ont été pré-enregistrées et le holdout placé après le 1er décembre 2025.
- **Les données gratuites ne sont pas celles du compte réel** (CO §9). Les barres M1 sont en bid seul ou en prix
  moyens, et aucun flux tick gratuit ne reflète un compte Raw. Nos coûts sont donc modélisés : spread publié par
  Fusion × profil horaire, plus commission, plus glissement. Ils devront être confirmés sur le flux Fusion enregistré
  en démo.

---

## 2. Analyse de tous les marchés : quel symbole ?

### 2.1 Mesure
Fichier : `research/scan_symboles_lot1.csv`, produit par `outils/scan.py`.

- **Données** : barres MT5 M1 d'un serveur tiers, FundedNext-Server-3, de janvier 2024 à décembre 2026. Pour la
  crypto, OANDA/FivePercent depuis 2019. Voir `docs/ENVIRONNEMENT.md`.
- **Coûts** : spread moyen publié par Fusion pour le compte Zero (12-16/10/2026, FM-S1 = CO-26), plus la
  commission de 4,50 USD par lot aller-retour sur le FX et les métaux. Les indices et la crypto n'ont pas de
  commission.
- **Indicateur** : coût d'un aller-retour divisé par l'amplitude vraie (TR) médiane des barres M5, M15 et H1,
  pendant les heures actives de chaque symbole.

| Symbole | Classe | Levier UE | Coût / TR M5 | Coût / TR M15 | Coût / TR H1 | Ratio de variance M15 | Stop minimal imposé par la marge / TR M15 |
|---|---|---:|---:|---:|---:|---:|---:|
| NAS100 | indice | 20 | 2,8 % | **1,6 %** | 0,8 % | 1,04 | 0,17 |
| XAUUSD | métal | 20 | 2,9 % | **1,7 %** | 0,8 % | 0,98 | 0,19 |
| JPN225 | indice | 20 | 6,0 % | 3,4 % | 1,7 % | 0,93 | 0,11 |
| US500 | indice | 20 | 7,5 % | 4,4 % | 2,2 % | 1,01 | 0,32 |
| GER40 | indice | 20 | 8,4 % | 4,7 % | 2,3 % | 0,87 | 0,29 |
| US2000* | indice | 20 | 11,6 % | 6,6 % | 3,2 % | 1,00 | 0,20 |
| GBPUSD | forex | 30 | 12,9 % | 7,3 % | 3,6 % | 0,96 | 0,53 |
| USDJPY | forex | 30 | 15,7 % | 8,7 % | 4,1 % | 0,97 | 0,52 |
| EURUSD | forex | 30 | 15,8 % | 8,9 % | 4,3 % | 0,96 | 0,59 |
| HK50* | indice | 10 | 16,4 % | 8,9 % | 5,0 % | 1,14 | 0,18 |
| AUS200* | indice | 20 | 16,3 % | 9,2 % | 5,1 % | 0,93 | 0,25 |
| BTCUSD | crypto | 2 | 20,8 % | 11,3 % | 5,3 % | 0,96 | **1,35** |
| AUDUSD | forex | 20 | 20,4 % | 11,5 % | 5,6 % | 0,96 | 0,71 |
| XAGUSD | métal | 10 | 21,4 % | 12,0 % | 5,8 % | 0,99 | 0,20 |
| FRA40* | indice | 20 | 22,3 % | 12,5 % | 6,1 % | 0,93 | 0,29 |
| EUSTX50* | indice | 20 | 39,4 % | 22,0 % | 10,7 % | 0,92 | 0,30 |
| ETHUSD | crypto | 2 | 74,1 % | 40,7 % | 19,5 % | 0,96 | **1,06** |
| XPTUSD* | métal | 10 | 50,3 % | 28,8 % | 14,3 % | 0,86 | 0,23 |

\* Spread non publié par Fusion : c'est une estimation du projet, à vérifier dans MT5.

Lecture de la dernière colonne : avec un risque de 0,5 % par trade et une marge plafonnée à 50 % du capital, le
stop doit être au moins aussi large que cette valeur, exprimée en amplitudes M15.

### 2.2 Lecture
- **L'or et le NAS100 sont les moins pénalisés** : ≈ 1,6-1,7 % de l'amplitude M15. Viennent ensuite le JPN225, l'US500
  et le GER40.
  - L'axe courtiers trouve le même classement avec une autre source de données (HistData) et d'autres courtiers
    (CO §4) : XAUUSD 2,5-4,3 %, NAS100 3,2-7,8 %, EURUSD 8,0-13,3 % sur toute la journée.
  - L'axe contexte trouve un coût sur σ journalier environ 8 fois plus favorable sur l'or que sur l'EUR/USD (CX §7).
- **Les FX majeurs coûtent 7 à 9 % d'une barre M15, et 33 à 75 % d'un écart-type à 1-5 minutes (CX §7).** Le scalping
  M1-M5 des paires majeures est donc exclu.
- **La crypto est disqualifiée sur ce compte**, pour trois raisons :
  - le levier UE de 1:2 impose des stops plus larges qu'une barre M15 ;
  - le coût de l'ETH est élevé ;
  - les preuves d'effets intrajournaliers sont anciennes (jusqu'en 2020) ou faibles (SI §0.8, PR H5).
- **Aucun symbole n'offre d'avantage mécanique gratuit.** Ratios de variance ≈ 1, autocorrélation M15 ≈ 0, sondes
  « suivre » et « contrer » entre −0,29 et +0,29 fois le coût. Le choix doit donc partir d'un **mécanisme documenté**,
  le symbole le moins cher n'étant qu'un point de départ.
- **Décision prise en conception** (`docs/PREREG.md`) :
  - cycle 1 : les symboles les moins chers (NAS100, or), avec les stratégies les mieux documentées ;
  - cycles 2-3 : le mécanisme le plus fort de la littérature (le W du dollar sur EURUSD). Le coût relatif y est plus
    élevé, mais l'effet est ancré à une heure précise et documenté avec t > 6.

---

## 3. Ce qui a des preuves (niveau et état)

| Effet | Marché | Preuve (note) | Taille publiée | Sensibilité aux coûts | État récent | Notre test |
|---|---|---|---|---|---|---|
| W du dollar autour des fixings | FX, EUR surtout | FX-01 *JF* 2024 (A) : t 6-10 sur 1999-2019, confirmé sur données fermes et par des expériences naturelles | Europe EUR 6,26 pb/jour ; micro-paire autour de 14:00 CET 2,37 pb brut (2016-2019) | Très forte : « la plupart des profits disparaissent » (FX-02, FX-03) ; seul l'EUR survit au spread ferme CME, surtout la jambe du matin | En usure : DOL 2014-2019 environ un tiers de 1999-2003 ; seule réplication après 2019 négative (FX-25, C) | Cycles 2-3 : reproduit sur 2008-2025 (t 3,5-6,8), échec des portes 2020-2025 et du holdout |
| Momentum de fin de séance | Indices actions | Baltussen et al., *JFE* 2021 (SI-02 = SV-31) ; Li, Sakkas & Urquhart 2022 (SI-30 = SV-33) (A) | ≈ 2,7 pb/trade brut [calcul agent] ; R² hors échantillon 2,9 % | Forte | Disparaît hors échantillon dans SV-32 ; options 0-DTE (SV-31 contre SV-34) | C2 (NAS100) : PF 1,045, t 0,56, échec |
| Noise Area + VWAP | SPY, NQ | PR-01 = SI-03 (B, document de praticiens) | Sharpe net 1,33 (2007-2024), 37 % de trades gagnants | Modérée (point mort ≈ 0,035 $/action) | 2025 à plat (+1,0 % sur janvier-août) ; répliques à Sharpe 0,35-0,39 (SV-34, SV-35) | C1 (NAS100) : t 1,11 ; C5 (or) : t 1,52, échec |
| ORB 5 min | Actions « in play », indices | PR-02 (B) : Sharpe 2,81 sur actions sans glissement | +0,13 R brut | Très forte avec un stop serré (coût = 6-12 % du risque) | ≈ 0 net sur 5 CFD d'indices (SI §0.5) ; Nasdaq-100 : Sharpe −0,33 hors échantillon (PR-06) | C4 : PF 0,97, échec |
| Volatilité périodique, réaction aux annonces | Or, indices, FX | SI-22, SI-23 (A) | Annonces absorbées en ≈ 90 s | — | Stable | Utilisé en filtre seulement (exclusion des jours BCE) |
| Achat de l'or à 18:00 NY, 9 h de détention | XAUUSD | PR-22 (C) : seul survivant d'un tournoi de 49 000 backtests | +2,74 pb/nuit, t 2,86 | Modérée (swap compris) | Nul de 2012 à 2018 | Non testé : trade de nuit, sélection par tournoi (N énorme), hors scalping |
| Fixing de Tokyo (USDJPY), jours gotobi | USDJPY | FX-11 (B) | 1,8 pb brut sur deux allers-retours | Très forte (point mort ≈ 0,9 pb par aller-retour) | Gotobi seulement en figure | Non testé : marge trop mince, jambes de 5 min contraires à la règle des 5 minutes |
| Outils de risque : ciblage de volatilité, Kelly fractionnaire, filtre de coûts ×2, hystérésis, régimes persistants | Tous | SV-19, SV-23 à SV-28 (A/B) | Moins de rotation, de drawdown et de queues | — | — | Taille au risque et stop en σ dans l'EA ; filtres de régime non appliqués faute de signal survivant |

---

## 4. Ce qui échoue (preuves négatives)

- **Scalping M1-M5 à ordres au marché.** Voir le point 0.1 : PR-22, SV-20, SV-22, SI-25.
- **Règles techniques intrajournalières en FX.** Elles ne battent pas les coûts (Neely & Weller 2003, SI-26).
  - Le momentum intrajournalier sur futures de devises n'est pas significatif sur 2000-2020 (SI §0.6).
- **Retour au VWAP sur indices.** Notre C3 : PF 0,78, t −2,78, aucune combinaison positive sur 24.
- **ML de direction.**
  - La précision de classification ne se traduit pas en profit (SV-20, SV-21).
  - Les exemples ONNX officiels plafonnent à 51,34 % de directions correctes (TE-28). Un modèle de TE-34 fait moins
    bien que la classe majoritaire.
  - HMM sur l'or : PF 1,73 sur 2024, mais 1,10 en walk-forward sur 2004-2025 (PR-24).
- **Bots « IA » et LLM traders.**
  - Alpha Arena : 31 comptes sur 38 perdants ; en saison 1, 4 modèles sur 6 perdent 30 à 64 % (SV-40).
  - La CFTC voit dans les promesses de « 100 % win rate » un signal de fraude (SV-08).
  - Promesses de 2026 : 88 à 99,6 % de précision (CX-36, CX-38). Audit de 91 EA : 28 notés F et 20 notés D (CX-41).
- **Grilles, martingales, moyenne à la baisse.** Ce sont 24 % des signaux audités, et la première cause de ruine
  totale (RE-04, RE-12).
- **Renversement de quelques minutes au fixing de Londres 16:00.** Il a disparu à partir de 2015 (FX-16, FX-18).
- **Drift pré-FOMC.** Il a disparu après 2015 (Kurov et al. 2021, SI-35).
- **Usure générale.** Les anomalies perdent 58 % de leur rendement après publication (McLean & Pontiff 2016, SV-15 = SI-37).
  Exemples : buy-on-gap, APR de 19 % puis −6 % (PR-16) ; RSI(2) sur le S&P 500 (PR-28).

---

## 5. Pièges : complément de la liste noire (§10 de `docs/REGLES.md`)

Les pièges ci-dessous ont été relevés dans les sources. Ceux marqués **[projet]** ont été traités dans notre code.

### 5.1 Données et temps
1. **La règle d'heure d'été américaine a changé en 2007.** Avant 2007, elle allait du 1er dimanche d'avril au dernier
   dimanche d'octobre. Le bug a été trouvé et corrigé dans `data.py` et dans l'EA **[projet]**.
2. **Il y a 3 à 4 semaines de décalage par an entre l'heure d'été américaine et européenne** (FX §10). Les annonces
   US de 08:30 NY tombent alors à 13:30 CET, dans la fenêtre du matin européen. Notre réponse est la règle « pas
   d'ordre à 08:30 New York » (entrée +1 min, sortie −1 min) **[projet]**.
3. **Le pivot du benchmark européen est passé de 14:15 à 14:00 CET le 1er juillet 2016** (FX-01, Table VI). L'ancre
   est datée en conséquence **[projet]**.
4. **L'heure des décisions BCE a changé** : 13:45 CET jusqu'au 20/07/2022, puis 14:15 CET (FX-22). Ces décisions
   tombent dans les fenêtres autour de 14:00, d'où l'exclusion des jours BCE **[projet]**.
5. **Horloge du serveur Fusion** : New York + 7 h, avec une pause FX de 23:59 à 00:02 heure serveur (`fusion_markets.md`, FM-S1, FM-S6,
   FM-S7). Une
   sortie à 17:00 NY est impossible pile à l'heure, et les spreads y sont au plus haut (FX-03). Notre réponse est une
   règle de rollover à ±60 min **[projet]**.
6. **Dans le testeur, `TimeGMT()`, `TimeLocal()` et `TimeTradeServer()` renvoient la même valeur** (TE-11, TE-26).
   Les heures sont donc calculées par règle à partir de `TimeCurrent()` **[projet]**.
7. **Le calendrier économique n'est pas disponible dans le testeur** (erreur 4014, TE-23). Les sources se contredisent
   sur la correction de l'heure d'été des événements passés (TE-24 contre TE-25). Notre réponse : une table de dates
   BCE intégrée à l'EA, et le calendrier en direct seulement hors testeur **[projet]**.
8. **Souvenirs de marché du modèle** (SV §9.11) : pré-enregistrement, holdout après décembre 2025 touché une seule
   fois, incubation prospective obligatoire **[projet]**.

### 5.2 Coûts et exécution
9. **Les spreads publiés ne sont pas comparables** : moyenne, médiane ou minimum, périodes différentes, pages
   contradictoires chez un même courtier (CO §5).
10. **Le modèle de remplissage peut inverser le signe du résultat** (PR-07) :
    - TP ou SL servi en premier dans la même barre : Sharpe +8 contre −9 ;
    - stop rempli au prix suivant au lieu du niveau : Sharpe de +28,9 à −120.

    Notre simulateur sort au prix du stop augmenté du glissement de stop, et à l'ouverture de la barre pour les
    sorties à l'heure. Le contrôle de parité avec l'EA est fait barre par barre **[projet]**.
11. **OHLC contre ticks réels.** Pour un même EA : +169 en OHLC M1, −467 en « Every tick », −97 en ticks réels
    (TE-41).
12. **Le « random delay » de MT5 est un stress extrême**, pas un modèle de latence : 0 à 8 s dans 90 % des cas,
    jusqu'à 18 s (TE-01).
13. **Les commissions doivent être saisies explicitement dans le testeur**, et le calcul en pips supprime coûts et
    marge (TE-01). L'EA intègre donc la commission dans le calcul du lot **[projet]**.
14. **`OrderSend` peut renvoyer true sans exécution.** Il faut lire `retcode`. Un mauvais mode de remplissage
    renvoie 10030 (TE-13, TE-14, TE-16, TE-17).
15. **Les ordres stop glissent contre le trader** (57 à 76 % de glissements négatifs), alors que les ordres limite
    sont plutôt améliorés (RE-36, RE-37).
16. **Les heures calmes ont des queues épaisses** (RE-15, RE-27, RE-28) : spreads de rollover, gaps du week-end au-delà
    du stop, SNB 2015.

### 5.3 Méthode
17. **Changement de modèle de coûts en cours de route.** Notre commission avait d'abord été modélisée par lot ; elle
    est passée en proportion du notionnel au cycle 2. Le changement est documenté et n'a pas été choisi en fonction
    des résultats **[projet]**.
18. **Erreur d'implémentation du DSR** : confusion entre kurtosis brute et kurtosis en excès (SV-12, SV-35).
    `validation.py` est testé sur l'exemple publié (DSR = 0,9004) **[projet]**.
19. **Choisir le meilleur réglage revient à jouer à pile ou face** (PR-21, PR-22). D'où le centre de plateau, le
    voisinage ±20 % et un N déclaré **[projet]**.
20. **Ne pas confondre gestion du risque et alpha** (SV-24). Les filtres de régime n'ont pas été ajoutés aux candidats
    en échec, ce qui serait du sur-ajustement **[projet]**.
21. **Règles de prop firm** : durées minimales, fenêtres de news, interdiction du rollover (RE-31 à RE-34). Non visé
    ici, mais à revoir si l'EA devait servir en prop.

---

## 6. Hypothèses candidates classées et leur sort

Le classement est celui de la conception : force de la preuve, puis coût, puis compatibilité avec le compte Fusion
UE. « Fréquence » donne l'ordre de grandeur du nombre de trades par an.

| Rang | Hypothèse | Source de l'avantage | Horizon | Coût / avantage | Fréquence | Sort |
|---|---|---|---|---|---|---|
| 1 | W du dollar autour du benchmark européen, EURUSD (C6 à C10) | Couvertures et ordres au benchmark (FX-01) | 15-30 min par jambe | Élevé : brut 0,9-1,5 pb pour un coût de ≈ 0,6 pb | ≈ 240 par jambe | Reproduit sur 2008-2025 (t 3,5-6,8), échec des portes 2020-2025 (PF, DSR, coûts ×1,5), holdout PF 0,84. **Candidat livré : C6, NON VALIDÉ** |
| 2 | Noise Area + VWAP sur NAS100 (C1) | Couverture gamma, momentum intrajournalier (PR-01) | 30 min à 7 h | Modéré | ≈ 120 (≈ 230 sans fenêtre à plat) | Échec (t 1,11, 57 % de fenêtres positives) |
| 3 | Momentum de fin de séance NAS100 (C2) | Couverture gamma (SI-02) | 30 min | Élevé : ≈ 2,7 pb brut | ≈ 75 | Échec (t 0,56) |
| 4 | Noise Area sur l'or (C5, exploratoire) | Analogie | 30 min à quelques heures | Faible | ≈ 105 | Échec (t 1,52) |
| 5 | ORB comme système autonome (C4) | Ouverture du cash | 5-30 min | Très élevé | ≈ 95 | Échec (PF 0,97) |
| 6 | Retour au VWAP (C3) | Liquidité | 15-60 min | Élevé | ≈ 35 | Échec net (t −2,78) |
| 7 | Fixing de Tokyo USDJPY (règle b′ de FX §0.13) | Fixing de 9:55 JST (FX-01, FX-11) | Plusieurs heures | Élevé | ≈ 240 | Non testé : usure (première année négative en 2018), de 9 000 à plus de 100 000 jours nécessaires pour t = 2 selon la jambe [calcul agent, FX §0.12] |
| 8 | Or à 18:00 NY, 9 h (PR-22) | Inconnue, effet récent | Nuit | Modéré | ≈ 150 | Non testé : hors scalping, swap, sélection par tournoi |
| 9 | Momentum intrajournalier BTC | Momentum et renversement (SI H6) | 30 min à quelques heures | Coût 11 % de l'amplitude M15 ; contrainte de marge à 1:2 | — | Non testé : preuves jusqu'en 2020, compte UE inadapté |
| 10 | Couches transverses : régime, méta-labeling, coûts | SV-19, SV-25 à SV-28 | — | — | — | Réservées à un signal survivant ; aucun n'a survécu, donc non appliquées |

Fréquences des hypothèses testées : trades OOS divisés par les années OOS (`docs/CYCLE1_RESULTATS.md`, journal). Elles
sont réduites par les fenêtres laissées à plat quand aucun réglage n'était positif en IS. Fréquences des hypothèses non
testées : estimations (jours de cotation concernés).

---

## 7. Plages de paramètres retenues, et pourquoi

| Paramètre | Valeur ou plage | Justification |
|---|---|---|
| Fenêtre de la jambe avant le benchmark | 15 min (C6), 30 min (C9, C10) | Granularité de 15 minutes de la Table VI de FX-01 ; pas de valeur publiée pour 13:30-13:45 depuis 2016 |
| Ancre | 14:15 Francfort avant le 2016-07-01, 14:00 après | FX-01, Table VI |
| Stop | k·σ·prix, k ∈ {2,4 ; 3 ; 3,6} (±20 %, centre 3) | Distance normalisée par la volatilité, demandée par les sources (CX §10) et par la règle de parcimonie ; le stop sert de garde-fou, la sortie se fait à l'heure |
| σ | Moyenne quadratique des rendements de la même fenêtre sur 20 jours ouvrés (au moins 10) | Volatilité propre à la fenêtre, sans regarder l'avenir |
| Durée minimale de détention | ≥ 300 s (330 par défaut) | Contrat Fusion UE : moins de 5 min = scalping abusif [FM-E5][FM-E8] |
| Exclusions | Jours de décision BCE, jours fériés TARGET, du 24/12 au 02/01, rollover ±60 min, vendredi soir | FX-22 et FX-01 (pas de fixing les jours fériés) ; règles de prudence de `REGLES.md` |
| Coûts | Commission 4,50 USD/lot aller-retour (0,45 pb du notionnel) ; spread moyen publié × profil horaire ; glissement 0,05 pip par côté ; stress ×1,5, 1 pb fixe, retard de 1 min | Fusion Zero (CO §1, FM-S1 = CO-26, FM-S3 = CO-27) |
| Risque par trade | 0,25 / 0,5 / 1 % | Profils Prudent, Standard et Dynamique (cadrage) ; jamais plus de 2 % |
| Arrêt sur drawdown | 10 / 15 / 20 % | Cadrage ; DD Monte Carlo p95 ≤ seuil |
| Cycle 1 (C1, C5) | vm 0,7-2,0 ; lookback 7-30 jours ; pas de décision 15-60 min | Plages de PR-01 ; 60 points de grille |

---

## 8. Questions ouvertes

1. **Spread réel de Fusion UE Zero entre 13:30 et 14:15 à Francfort**, et glissement réel sur EURUSD. Il faut
   l'enregistrer en démo avant toute décision : une hausse de 50 % des coûts suffit à annuler l'avantage de C6
   (PF 1,03).
2. **Profondeur et qualité de l'historique de ticks chez Fusion** (TE §0.2). Elle conditionne un backtest « ticks
   réels » dans MT5.
3. **Fusion accordera-t-il l'accord écrit exigé par la clause 15.14 pour un EA ?** Sans cet accord, l'EA ne doit pas
   tourner sur un compte réel de l'entité UE.
4. **Le W européen est-il en train de disparaître ?** L'effet brut est passé de 1,46 à 0,31 pb, et le holdout est
   négatif depuis juillet 2026. Seule une incubation prospective peut trancher (SV-35, SV §13.6).
5. **Dynamique du CFD d'indice face au future** (SV §13.2) et effet des options 0-DTE sur le momentum de fin de
   séance (SV §13.3). C'est à reprendre si l'on revient aux indices.
6. **Calendrier MQL5 et heure d'été des événements passés** : contradiction entre TE-24 et TE-25, à trancher
   empiriquement. Nous l'évitons avec une table de dates intégrée.
7. **Un « vrai » hors échantillon n'existe plus pour les données passées** : le holdout a été utilisé une fois.
   Toute évaluation future doit porter sur des données postérieures au 2026-12-13.

---

## 9. Index des fichiers de recherche

- `research/sources.csv` : 380 lignes, dont 360 sources retenues (2 résumés corrigés) ; le reste se compose de
  doublons, de versions d'un même article, d'une note interne et d'une revue écartée. Colonnes : id,
  axe, type, titre, auteur, date, url, note, lecture, idées clés, vérification (existe, conforme, commentaire),
  statut.
- `research/notes/*.md` : fiches détaillées par source (URL, chiffres exacts, citations), tableaux de synthèse,
  pièges et hypothèses par axe.
- `research/recherche_resultats.json` : sortie brute du workflow de recherche (sources, chiffres clés, verdicts de
  vérification).
- `research/scan_symboles_lot1.csv` : scan quantitatif des 18 symboles (coûts, amplitudes, ratios de variance,
  autocorrélations, profils horaires).
- Résultats des cycles : `docs/CYCLE1_RESULTATS.md`, `docs/CYCLE2_RESULTATS.md`, `docs/CYCLE3_RESULTATS.md` ; tous
  les essais : `docs/JOURNAL_ESSAIS.md`.
