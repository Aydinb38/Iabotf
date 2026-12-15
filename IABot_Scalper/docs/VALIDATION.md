# Validation — IABot_Scalper v2.03, candidat livré C6

**Verdict : NON VALIDÉ.** Cinq portes sur onze échouent sur la période décisive 2020-2025, et le holdout est
perdant. Sans la correction pour la dépendance entre trades, apportée par la revue, quatre portes échouaient.
L'argent réel est déconseillé.

Date : 2026-12-13. Chaque chiffre renvoie à un fichier du dépôt.

Le backtest en ticks réels dans le testeur MT5 **n'a pas été exécuté par Claude dans MT5** : Wine et MT5 sont
indisponibles (voir `docs/ENVIRONNEMENT.md`). Il reste à faire par l'utilisateur ; les étapes sont dans
`docs/GUIDE_INSTALLATION.md`, §4.

## 0. En bref

- **Trois cycles de conception, tous pré-enregistrés** (`docs/PREREG.md`, `docs/prereg_cycle2.json`,
  `docs/prereg_cycle3.json`) :
  - 10 candidats éligibles ;
  - 187 essais comptés pour le Sharpe dégonflé (DSR) ;
  - aucun candidat ne passe toutes les portes.
- **Candidat livré : C6**, désigné par la règle écrite avant le cycle 3 : la variante dont le DSR sur 2020-2025 est
  le plus élevé.
  - C6 vend l'EURUSD de 13:45 à 14:00 heure de Francfort, juste avant le benchmark de change européen.
  - Aucun paramètre n'est optimisé.
- **2020-2025** (hors de l'échantillon de la littérature) : 1 444 trades, PF 1,19.
  - Le t vaut 2,53 si l'on suppose les trades indépendants. Il tombe à 1,79 une fois corrigé de leur dépendance
    (Newey-West).
  - Le DSR vaut 0,41, et le PF tombe à 1,03 à coûts ×1,5.
- **Holdout** 2025-12-01 → 2026-12-11, mesuré une seule fois : 250 trades, PF 0,84, t −1,06.
  - L'effet brut mesuré vaut +0,31 pb par trade. Son intervalle de confiance à 95 % va d'environ −0,45 à
    +1,07 pb.
  - On ne peut donc le distinguer ni de zéro, ni du coût d'un aller-retour (≈ 0,57 pb).
- **Code** :
  - l'EA reproduit trade pour trade le simulateur qui a servi à la validation : parité exacte sur les 4 329 trades
    de C6 ;
  - les v2.02 et v2.03, qui corrigent les constats des revues indépendantes (`docs/REVUE.md`), donnent des trades
    identiques ;
  - ses scénarios de robustesse (T1 à T64) sont propres.

## 1. Protocole

| Élément | Choix | Où |
|---|---|---|
| Pré-enregistrement | Hypothèses, règles, portes et règle de sélection commitées avant tout calcul de rendement | `docs/PREREG.md` §1-6, commits cités dans `docs/CYCLE2_RESULTATS.md` et `docs/CYCLE3_RESULTATS.md` |
| Données | OANDA M1 en prix moyens, bid = mid − spread/2, jusqu'au 2025-11-30 (détail sous le tableau) | `docs/PREREG.md` §5.6, `outils/data.py` |
| Coûts (Fusion Zero, UE) | Spread moyen publié (EURUSD 0,03 pip) × profil horaire, glissement de 0,05 pip par côté (stops compris), commission de 4,50 USD par 100 000 USD de notionnel. Total ≈ 0,57 pb par aller-retour à 1,10 | `docs/PREREG.md` §5.5, `outils/couts_fusion.json` |
| Périodes | P_ancien 2008-07 → 2016-06 ; P_nouveau 2016-07 → 2019-12 ; **P_oos 2020-01 → 2025-11 (décisive)** ; holdout 2025-12-01 → 2026-12-11 | `docs/PREREG.md` §5.6 |
| Walk-forward | Cycle 1 : IS de 24 mois, OOS de 6 mois, pas de 6 mois, 35 fenêtres OOS, choix au centre du plateau. Cycles 2-3 : règles figées (rien à optimiser), 12 fenêtres OOS de 6 mois sur P_oos pour la WFE | `docs/CYCLE1_RESULTATS.md`, `docs/PREREG.md` §5.7 |
| Essais comptés (N) | 175 au cycle 1 (points de grille et diagnostics) + 10 au cycle 2 + 2 au cycle 3 = **187** | `docs/JOURNAL_ESSAIS.md`, `docs/PREREG.md` §5.7 et §6 |
| Monte Carlo et DSR | `outils/validation.py` (annexe B de la méthode) sur les trades convertis à 0,5 % de risque : 10 000 tirages, sans trade sauté (le préenregistrement en prévoyait 10 %, ce qui rend le calcul un peu moins prudent, §6.1). Depuis la revue : **bootstrap circulaire par blocs de 60 trades** et t de Newey-West à 60 retards (§6) | `reports/c2/C6_P_oos_validation.csv`, `reports/revue/` |
| Holdout | Une seule fois, règles figées, avec une commande qui exige une confirmation explicite | `reports/c2/holdout_C6.json` |

**Données et holdout : correction de la revue (constat recherche-4).**
- Jusqu'à la revue, le chargeur lisait en mémoire tous les fichiers mensuels, y compris ceux du holdout, puis
  écartait les barres postérieures au 2025-11-30 avant tout calcul. Aucun calcul de développement n'a utilisé ces
  prix, mais ils étaient chargés, contrairement à ce que disaient les documents.
- Depuis la v2.02, le chargeur des données de la validation (`data.load_oanda`) ne lit plus les fichiers du
  holdout. Il refuse toute date à partir du 2025-12-01 sans autorisation explicite (test
  `test_load_oanda_ne_lit_jamais_le_holdout`).
- Depuis la v2.03 (seconde revue, constat outils_docs-3), la même garde couvre les autres chargeurs de prix
  (`load_bnq`, `load_binance`, `load_cache`), `outils/spread_profile.py` et `outils/scan.py`, avec un test pour
  chacun. Avant, ils lisaient tout l'historique disponible.
- Le scan des symboles de la phase 1 (`outils/scan.py`, barres FundedNext) couvrait janvier 2024 → décembre 2026,
  période du holdout comprise. Il a été fait avant la définition du holdout, pour des mesures descriptives (coûts,
  amplitudes, ratios de variance), sans le signal de C6. L'option `--avec-holdout` le reproduit tel quel ; sans elle,
  le scan s'arrête au 2025-11-30.
- Les trades de C6 recalculés avec ce chargeur sont identiques octet pour octet à `reports/c2/C6_trades.csv`.
- Le fichier de barres de l'émulateur, régénéré de même, est identique à celui de la parité.

## 2. Les trois cycles

| Cycle | Candidats | Résultat | Détail |
|---|---|---|---|
| 1 | C1 zone de bruit + VWAP, C2 momentum de fin de séance, C3 retour au VWAP, C4 cassure du range d'ouverture (NAS100) ; C5 zone de bruit (or) | Aucun t ≥ 2. C3 et C4 perdent sur toutes les combinaisons de la grille. Le meilleur est C5 : PF 1,13, t 1,52 | `docs/CYCLE1_RESULTATS.md` |
| 2 | Le « W » du dollar autour du benchmark européen sur EURUSD : C6 (jambe avant), C7 (jambe après), C8 (les deux) ; diagnostics D1-D6 | Effet réel et lié à l'heure du benchmark : avec les ancres inversées, l'effet brut change de signe, t −5,1 sur 2008-2025 (§5.6). Mais aucune variante ne passe | `docs/CYCLE2_RESULTATS.md` |
| 3 (dernier) | C9 (jambe avant de 30 min), C10 (C9 + jambe après) | Échec : PF, DSR et coûts ×1,5. La règle de livraison désigne C6 | `docs/CYCLE3_RESULTATS.md` |

## 3. Portes de C6 sur la période décisive (P_oos, 2020-01 → 2025-11)

Sources : `reports/c2/resume.json` (variante C6) et, pour les corrections de la revue,
`reports/revue/validation_C6_P_oos_bloc60.txt`.

| Porte (§8.4, seuils parfois durcis) | Seuil | C6 | Résultat |
|---|---|---|---|
| Trades OOS | ≥ 200 | 1 444 | OK |
| Profit factor net | ≥ 1,25 | **1,194** | **ÉCHEC** |
| Espérance et t | > 0, t ≥ 2 | +0,0234 R. t 2,53 si les trades sont indépendants ; **1,79** avec la correction de Newey-West (60 retards ; 2,07 à 20 retards, 1,59 à 120) | **ÉCHEC** (avec la correction) |
| DSR (N = 185 à l'évaluation ; 187 après le cycle 3) | ≥ 0,95 | **0,416 (0,414)** | **ÉCHEC** |
| WFE (12 fenêtres) | ≥ 0,5 | 0,934 | OK |
| Fenêtres OOS positives | ≥ 60 % | **58,3 %** | **ÉCHEC** |
| Drawdown Monte Carlo p95 (risque 0,5 %) | ≤ 20 % | 10,56 % par blocs (6,62 % en tirage indépendant) | OK |
| Coûts ×1,5 | PF ≥ 1,10 | **1,032** | **ÉCHEC** |
| Voisinage (L ∈ {10, 15, 20} min × k ∈ {2,4 ; 3 ; 3,6}) | ≥ 70 % des voisins positifs | 100 % (8 sur 8) | OK |
| Alarme (PF > 3 ou Sharpe annualisé > 3) | aucune | PF 1,19 ; Sharpe annualisé 1,06 | OK |
| Espérance > 0 sur 2008-2025 | > 0 | t 5,33 | OK |

Ce que donne un trade moyen sur 2020-2025 :
- **Taux de réussite** : 51,9 % ;
- **Gain moyen et perte moyenne** : 0,277 R et −0,251 R ;
- **Taux de réussite d'équilibre** : 47,5 %.

**Pourquoi corriger le t.**
- Les résultats de C6 ne sont pas indépendants d'un trade à l'autre : les bonnes et les mauvaises périodes durent.
- Sur 2020-2025, la variance de la somme de 60 trades vaut 2,0 fois celle de 60 trades indépendants (2,6 fois sur
  120 trades ; `reports/surveillance/calibration_C6.txt`).
- Le t classique surestime donc la précision. Le t de Newey-West en tient compte (`outils/validation.py`, fonction
  `t_hac`).

**Pourquoi le DSR échoue.**
- 187 idées ont été essayées. Le hasard de la sélection suffit alors à expliquer un t de 2,5.
- Il faudrait t ≈ 4,4 pour un DSR de 0,95 (`docs/CYCLE3_RESULTATS.md`).
- Sensibilité :
  - en comptant aussi les points de voisinage (N = 245), le DSR vaut 0,38 ;
  - la formule par défaut fixe la variance des Sharpe des essais à 1/(T−1), ce qui suppose des essais indépendants
    de Sharpe nul ;
  - avec la variance empirique des essais, la revue obtient de 0,00 à 0,71 selon les essais retenus (constat
    recherche-2, jugé incertain).
- Dans tous les cas, on reste loin de 0,95.

## 4. Résistance aux coûts et à l'exécution (P_oos)

Source : `reports/c2/resume.json`.

| Scénario | PF | Espérance (R) | t |
|---|---:|---:|---:|
| Coûts modélisés (≈ 0,57 pb) | 1,194 | +0,0234 | 2,53 |
| Coûts ×1,5 | 1,032 | +0,0041 | 0,44 |
| Coût fixe de 1 pb par aller-retour | 0,958 | −0,0057 | −0,62 |
| Exécution retardée d'une minute | 1,130 | +0,0163 | 1,76 |
| Voisins L = 10 min (k = 2,4 / 3 / 3,6) | 1,005 / 1,016 / 1,015 | ≈ 0 | ≤ 0,23 |
| Voisins L = 20 min (k = 2,4 / 3 / 3,6) | 1,205 / 1,207 / 1,199 | +0,020 à +0,031 | 2,56 à 2,66 |

**Lecture.**
- L'avantage net tient à une marge d'environ 0,3 pb par trade. Il disparaît entre 0,85 et 1 pb de coût par
  aller-retour. La qualité d'exécution décide donc de tout.
- Contrôle indépendant : l'EA, rejoué dans l'émulateur avec 0,72 pb de coût mesuré, ne donne plus que PF 1,10
  (`reports/surveillance/suivi_emulateur_2020_2025.txt`).
- Les t de ce tableau supposent des trades indépendants. Pour la ligne des coûts modélisés, la correction de
  Newey-West les fait passer de 2,53 à 1,79 (§3).

## 5. Robustesse

Source : `reports/c2/resume.json`, sections `periodes`, `rapports_P_oos` et `rapports_P_complet`.

### 5.1 Par période

| Période | Trades | Réussite | PF | t | Effet brut de la fenêtre (pb) | Net par trade (pb) |
|---|---:|---:|---:|---:|---:|---:|
| 2008-07 → 2016-06 (ancre 14:15) | 1 918 | 57,7 % | 1,322 | 4,46 | 1,46 | 0,92 |
| 2016-07 → 2019-12 (ancre 14:00) | 848 | 55,9 % | 1,183 | 1,82 | 1,18 | 0,49 |
| **2020-01 → 2025-11** | 1 444 | 51,9 % | **1,194** | 2,53 | 0,88 | 0,32 |
| Holdout 2025-12 → 2026-12 | 250 | 45,6 % | **0,841** | −1,06 | 0,31 | −0,30 |

L'effet décroît régulièrement : 1,46, puis 1,18, 0,88 et 0,31 pb.
- C'est le schéma classique d'une anomalie publiée qui s'érode : KMW, *Journal of Finance* 2024. McLean et Pontiff
  mesurent en moyenne −58 % après publication.
- Le dernier point repose sur 250 trades. Son intervalle de confiance à 95 % (≈ −0,45 à +1,07 pb) est compatible
  avec la tendance comme avec le bruit : il ne prouve pas à lui seul que l'effet a disparu.

### 5.2 Par année (PF ; 2020-2025)

2020 : 0,89 ; 2021 : 1,49 ; 2022 : 1,53 ; 2023 : 1,55 ; 2024 : 0,90 ; 2025 : 1,06.
- Deux années sur six sont perdantes.
- Sur 2008-2025, 5 années sur 18 sont perdantes : 2013, 2015, 2018, 2020 et 2024.

### 5.3 Par jour de la semaine (P_oos)

| Jour | Trades | PF | t |
|---|---:|---:|---:|
| Lundi | 294 | 0,84 | −1,18 |
| Mardi | 301 | 1,14 | 0,85 |
| Mercredi | 301 | 1,22 | 1,32 |
| Jeudi | 253 | 1,10 | 0,60 |
| Vendredi | 295 | 1,84 | 3,70 |

**Le vendredi porte une grande part de l'avantage.** Sur 2008-2025 : PF 1,74, t 5,92. Le lundi est le plus faible.
- C'est une **observation faite après coup**. Elle n'est **pas** transformée en règle : filtrer sur le jour
  maintenant serait du sur-ajustement, puisque la période a déjà été vue.
- Elle pourra devenir une hypothèse pré-enregistrée, testée seulement sur des données futures
  (`docs/RAPPORT_FINAL.md`, prochaines étapes).

### 5.4 Par tercile de volatilité de la fenêtre (σ sur 20 jours)

- P_oos : bas PF 1,30 (t 2,19) ; moyen 1,08 (t 0,61) ; haut 1,21 (t 1,53).
- 2008-2025 : bas 1,12 ; moyen 1,24 ; haut 1,46.

Aucun régime de volatilité n'est systématiquement perdant. Aucun filtre de régime n'a donc été ajouté
(`docs/SPEC.md` §5).

### 5.5 Contrôles de calendrier (P_oos)

- **Semaines de décalage des heures d'été US/UE** : 100 trades, PF 1,06. Le reste de l'année : 1 344 trades,
  PF 1,21. Les règles horaires sont exprimées en heure de Francfort, et les semaines de décalage ne cachent pas de
  problème d'horloge.
- **Fins de mois** : 64 trades, PF 1,24. Le reste : PF 1,19.

### 5.6 Autres paires et expérience naturelle (diagnostics du cycle 2)

- **GBPUSD** (D3), mêmes fenêtres : PF 0,92 en 2020-2025.
- **USDJPY** (D4) : PF 0,87.
- L'avantage brut y est plus petit que les coûts. C'est cohérent avec la littérature : l'effet est le plus fort sur
  l'euro.
- **Ancres inversées** (D5) : l'ancre 14:15 est appliquée après 2016 et l'ancre 14:00 avant.
  - Net de coûts : PF 0,65, t −14,7 sur 2008-2025. Ce t net mélange l'effet et les coûts : un effet brut nul
    donnerait déjà un t net d'environ −8 à −10.
  - **L'effet brut seul change de signe** : −0,37 pb par trade sur 2008-2025, t −5,1 (−4,4 en Newey-West) ;
    −0,26 pb sur 2020-2025, t −2,5 (−2,2).
  - Le motif suit donc bien l'heure du benchmark, mais la preuve est moins écrasante que ne le laissait croire le
    t net, publié avant la revue (constat recherche-3).
  - Calcul : `reports/c2/D5_trades.csv`, colonne `rw_bp`.

## 6. Monte Carlo

**Changement de méthode après la revue (constat recherche-1).**
- Les tirages se font par blocs de 60 trades consécutifs (bootstrap circulaire de Politis et Romano), et non plus
  trade par trade.
- Le tirage trade par trade supposait des trades indépendants. Il sous-estimait les drawdowns et la probabilité de
  perte.
- La longueur de 60 trades correspond à environ 3 mois. La méthode automatique de Politis et White ne donne ici rien
  d'utilisable : elle propose des blocs d'un seul trade, alors que la variance des sommes croît jusqu'à 120-250
  trades.

### 6.1 Validation (méthode, sans trade sauté)

Sources : `reports/revue/validation_C6_P_oos_bloc60.txt` (par blocs) et `reports/revue/validation_C6_P_oos_bloc1.txt`
(tirage indépendant). Risque 0,5 %, 1 444 trades.

| Mesure | Par blocs de 60 trades | Tirage indépendant |
|---|---:|---:|
| Drawdown p50 / p95 / p99 | 5,64 % / 10,56 % / 13,81 % | 3,78 % / 6,62 % / 8,40 % |
| Rendement sur la période p05 / p50 | +1,11 % / +18,26 % | +5,68 % / +18,13 % |
| Probabilité de perte | 3,86 % | 0,75 % |

- **Réalisé** : rendement annuel composé 2,87 % ; drawdown maximal 6,54 %.
- **Plus de trades sautés (seconde revue, constat outils_docs-2).** Le préenregistrement prévoyait 10 % de trades
  sautés au hasard. Depuis la v2.02, les tirages gardent leur longueur de 1 444 trades, et sauter un trade ne fait
  que couper les blocs : la dépendance baisse et le drawdown simulé aussi (p95 10,35 %, p99 13,13 % avec 10 % de
  sauts). Ce n'est donc pas un stress. `validation.py` ne saute plus aucun trade par défaut (`--skip 0`), et on
  retient les chiffres sans saut, un peu plus prudents.
- La v2.01, en tirage indépendant avec des tirages raccourcis par les sauts, publiait un drawdown p95 de 6,47 %
  (`reports/c2/resume.json`).

### 6.2 Par profil de risque (sans trade sauté, par blocs)

Source : `reports/surveillance/calibration_C6.json`, produit par
`python3 -I outils/surveillance.py calibrer --json reports/surveillance/calibration_C6.json`. L'ancienne
version en tirage indépendant reste dans `reports/surveillance/calibration_C6_bloc1.txt`.

| Profil | Risque par trade | Arrêt de l'EA | DD p95 / p99 sur 250 trades (≈ 1 an) | DD p95 / p99 sur 1 444 trades | Rendement sur 250 trades p05 / p50 / p95 | P(perte) sur 1 an |
|---|---:|---:|---|---|---|---:|
| Prudent | 0,25 % | 10 % | 2,93 % / 3,83 % | 5,43 % / 6,91 % | −1,77 % / +1,52 % / +4,71 % | 22,9 % |
| Standard | 0,5 % | 15 % | 5,79 % / 7,52 % | 10,61 % / 13,38 % | −3,53 % / +3,04 % / +9,63 % | 23,1 % |
| Dynamique | 1 % | 20 % | 11,28 % / 14,53 % | 20,22 % / 25,16 % | −7,00 % / +6,08 % / +20,09 % | 23,4 % |

- Au profil Dynamique, la probabilité d'atteindre l'arrêt de 20 % en 1 444 trades (environ 6 ans) vaut 5,3 %, même
  si l'avenir ressemble à 2020-2025.
- **Attention.** Ces bandes supposent que l'avenir ressemble à 2020-2025. Le holdout ne lui ressemble pas : son PF
  de 0,84 correspond à un rendement d'environ −3 % en un an au profil Standard.
- La prudence recommandée par la méthode (diviser l'attente par deux) ne suffit pas ici. Il faut **compter sur une
  espérance nulle ou négative** tant qu'une démo n'a pas montré mieux.

## 7. Holdout (mesuré une seule fois)

Source : `reports/c2/holdout_C6.json` ; commande et détail mensuel dans `docs/CYCLE3_RESULTATS.md`.

| Mesure | 2025-12-01 → 2026-12-11 | Dont après le 2026-07-01 | Seuil |
|---|---:|---:|---|
| Trades | 250 | 114 | — |
| Taux de réussite | 45,6 % | 42,1 % | — |
| Gain moyen / perte moyenne (R) | 0,275 / −0,274 | 0,273 / −0,261 | — |
| Profit factor | **0,841** | 0,760 | ≥ 1,10 |
| Espérance (R) / t | −0,024 / −1,06 | −0,036 / −1,17 | — |
| Drawdown (risque 0,5 %) | 3,36 % | — | ≤ bande p95 : 4,07 % en tirage indépendant, 5,78 % par blocs (OK dans les deux cas) |
| Effet brut de la fenêtre / net par trade (pb) | +0,31 / −0,30 | +0,22 / −0,37 | — |

La partie postérieure au 2026-07-01 est la seule totalement à l'abri des souvenirs de marché du modèle (date de
connaissances : juin 2026). C'est aussi la plus mauvaise.

**Ce que le holdout peut dire, et ce qu'il ne peut pas dire (constat recherche-6).**
- Sur 250 trades, la porte « PF ≥ 1,10 » a peu de puissance. La revue estime qu'elle passerait dans environ 28 % des
  cas avec un avantage nul.
- Inversement, l'échec ne prouve pas que l'effet a disparu. L'effet brut (+0,31 pb, intervalle de confiance à 95 %
  d'environ −0,45 à +1,07 pb, t 0,80) ne se distingue ni de zéro ni du coût.
- Ce que le holdout montre, c'est qu'**aucun avantage net n'est visible** sur l'année la plus récente. Avec un
  effet en baisse continue depuis 2008, c'est la lecture prudente.
- Pour un futur holdout, la porte devrait être posée comme un test (par exemple, borne basse de l'intervalle de
  confiance de l'espérance nette > 0), avec sa puissance publiée avant usage.
- La bande de drawdown a été recalculée par blocs sans recharger les données du holdout : seul le drawdown déjà
  enregistré (3,36 %) est comparé (`reports/revue/bande_dd_holdout_blocs.json`).

## 8. Code : parité, fumée, garde-fous

- **Parité EA ↔ simulateur** (`reports/parite/LISEZMOI.md`). Même fichier de barres, 2008-2025 :
  - C6 : 4 329 trades = 4 329, sorties à l'heure identiques à 100 % ;
  - C8 : 8 658 trades, parité exacte ;
  - C10 : un seul écart, expliqué par l'arrondi du stop au tick.
  - Les v2.01, v2.02 et v2.03 donnent des trades identiques octet pour octet à la v2.00
    (`reports/parite/emulateur_runs_v202.txt`, `reports/parite/emulateur_runs_v203.txt`).
- **Tests de fumée et scénarios** (`reports/fumee/LISEZMOI.md`), avec la version instrumentée ASan/UBSan :
  - un mois dans le testeur : 0 rejet, aucune erreur ;
  - mode réel simulé avec redémarrage pendant une position ouverte : position reprise et clôturée à l'heure, journal
    complété, export à jour ;
  - scénarios de robustesse T1 à T64, tous conformes. Ils couvrent les dépôts et retraits (y compris le week-end,
    avec un historique en retard ou pendant une attente, et les bonus), une correction de solde (comptée dans le
    résultat, T41b), l'écart durable entre le solde et l'historique, l'arrêt de sécurité sous requotes ou pendant
    une position sans stop, la sortie d'urgence à la seconde, le netting, le stop refusé, le verrou d'instance et sa
    prise de relais, l'horloge décalée, les dates BCE, la barre manquante, les variables globales effacées, le
    fichier d'état illisible, le réarmement, le changement de compte ou de paramètre et le symbole refusé.
- **Profils `.set`** (`sets/`, générés par `outils/genere_sets.py` ; runs dans `reports/fumee/profils_set_v203.txt`) :
  - chargés dans l'émulateur : les 48 paramètres sont reconnus ;
  - le profil Standard reproduit exactement les défauts (trades identiques octet pour octet à un run sans
    paramètre) ;
  - Prudent et Dynamique ne changent que le risque par trade (0,25 % et 1 %) et le seuil d'arrêt (10 % et 20 % de
    drawdown). En octobre 2025, les trois profils donnent les mêmes 22 trades (heures, sens, prix, stop, tp, R,
    motif de sortie) ; seuls les volumes, donc les montants, changent ;
  - perte du jour maximale de 2 % dans les trois profils.
- **Garde-fous durs codés dans l'EA** :
  - stop loss obligatoire, vérifié et reposé s'il manque ;
  - drawdown maximal avec arrêt définitif et réarmement manuel. L'arrêt est anticipé d'un trade, retenté jusqu'à la
    fermeture des positions et durable : variables globales et fichier d'état ;
  - pic d'equity décalé en proportion des dépôts et retraits, une fois le solde expliqué par l'historique du compte ;
  - perte du jour maximale. Elle n'agit qu'entre deux entrées du même jour serveur, donc jamais pour C6, qui n'entre
    qu'une fois par jour ;
  - plafond d'entrées par jour et filtre de spread ;
  - durée minimale de 330 s avant toute clôture volontaire (contrat UE de Fusion) ;
  - une seule instance active par compte, symbole et magic ;
  - contrôle de l'horloge du serveur avant chaque entrée ;
  - état reconstruit au redémarrage, positions reprises par leur résultat d'ordre ou leur heure d'ouverture.

## 9. Limites de cette validation

1. **Pas de passage dans le testeur MT5 ni dans MetaEditor.**
   - Ni ticks réels, ni spreads réels de Fusion, ni rapport `.htm`. Le simulateur et l'émulateur reproduisent les
     règles, pas le flux de prix du courtier.
   - La compilation par MetaEditor et le comportement réel de MT5 n'ont pas été vérifiés : variables globales,
     fichier d'état, calendrier économique, notifications.
2. **Données OANDA, pas Fusion.**
   - Les prix moyens OANDA servent de référence, et les coûts de Fusion sont modélisés à partir des spreads moyens
     publiés.
   - Le spread réel à 13:45 Francfort, et surtout le glissement, sont les deux inconnues qui décident du résultat.
     La démo doit les mesurer (`docs/SURVEILLANCE.md`).
3. **Biais de mémoire.** L'effet a été publié (KMW 2024) bien avant la date de connaissances du modèle.
   - Les cycles 2 et 3 ont donc été conçus d'après une littérature connue.
   - P_oos reste hors de l'échantillon de cette littérature.
   - La partie du holdout postérieure à juin 2026 est la seule vraiment vierge.
4. **Le holdout est consommé.** Toute nouvelle variante devra être jugée sur des données postérieures au 2026-12-11
   (démo ou historique futur).
5. **Barres M1.** Le stop est testé sur les plus hauts et plus bas des barres d'une minute. Le simulateur Python et
   l'émulateur appliquent la même convention. Les sorties au stop représentent environ 1,6 % des trades.
6. **Dépendance entre trades.** Les blocs de 60 trades sont un choix raisonnable, pas une vérité. Avec des blocs de
   120 trades, la bande de drawdown du holdout passerait de 5,78 % à 6,01 % et le t de 1,79 à 1,59. Les conclusions
   ne changent pas.
