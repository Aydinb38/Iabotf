# Journal des essais — IABot NAS100

Chaque configuration évaluée par le moteur (`tools/nas100/engine.py`) est ajoutée automatiquement à
`research/nas100/essais.csv` (date, candidat, période, coûts, paramètres, résultat). Ce fichier est la source du nombre
d'essais utilisé par le Deflated Sharpe Ratio. Ce journal en donne la lecture : ce qui a été testé, dans quel ordre,
ce qui a été gardé, **ce qui a été abandonné**.

Découpage (fixé avant tout test, `tools/nas100/nasdata.py`) :

| Période | Rôle |
|---|---|
| 2011-01 → 2018-12 | **Exploration** : choix de la structure de la stratégie |
| 2019-01 → 2025-06 | **Hors échantillon** (marche avant) : jamais regardé pendant l'exploration |
| 2025-07 → 2026-11 | **Holdout** : verrouillé dans le code, ouvert une seule fois à la fin |

Deux conventions de coût :
- **coût réel du flux** (`hist`) : écart en points de chaque minute (1,4 pt en séance), + 0,25 pt de glissement par ordre, 0,5 pt sur stop ;
- **coût actuel transposé** (`rel`) : 0,65 pb d'écart + 0,1 pb de glissement par ordre (0,2 pb sur stop). C'est la
  structure de coût de 2025 (1,46 pt sur un indice à ~22 500) appliquée à tout l'historique. Raison : de 2011 à 2018
  l'indice valait 2 200 à 7 000 points, l'écart de 1,4 pt y pesait 2 à 6 pb par aller-retour, soit plus que
  l'avantage brut mesuré ; ce coût relatif n'existe plus (0,45 à 0,65 pb en 2025-2026).

## 1. Exploration (2011-2018) — 15/12/2026

| # | Script | Question | Résultat | Décision |
|---|---|---|---|---|
| E1 | `explore1.py` | Carte brute : fin de séance (C3), bande de bruit (C1), cassure d'ouverture (C2) | C3 : +0,9 à +1,6 pb/jour brut (t ≈ 2). C1 : +3,5 pb/jour brut. C2 : négatif | C2 **abandonné** ; C3 trop faible seul |
| E2 | `explore2.py` | Où vit le momentum ? | Seulement au-delà de 1,5 « bruit », nul en volatilité basse ; pas de retour à la moyenne hors tendance (C4) ; replis : +0,7 pb / 15 min | C4 **abandonné** ; C5 (scalping de repli) **abandonné** : gain < coût |
| E3 | `explore3.py` | Dérive horaire, écart d'ouverture, arbres boostés à 15/30/60 min | Dérive 02:00-03:00 +1,5 pb (t = 4,8) < coût de nuit (C6 **abandonné**) ; modèle appris : corrélation hors échantillon 0,02-0,05, +1,2 à +1,7 pb/trade à 15-30 min, soit le coût | Scalping « rapide » par apprentissage **abandonné** |
| E4 | `explore4.py` | Sensibilité de C1 (règles publiées) — 56 essais | FP 1,1-1,37 partout, Sharpe 0,5-1,2 ; 1er trade du jour et matinée meilleurs ; entrées plus fréquentes = pire | Avantage réel mais modeste |
| E5 | `explore5.py` + décomposition | Référence du signal : ouverture, veille, écart d'ouverture — 40 essais | **Trades dans le sens de l'écart d'ouverture : +6,0 pb, FP 1,58, t = 4,8 ; à contre-sens : −0,3 pb ; sans écart : −2,8 pb** | Nouvelle règle **C1G** |
| E6 | `explore6.py` | Sensibilité de C1G — 58 essais | FP 1,33-1,79 sur toute la grille, t = 3,1-5,1 | Plateau large : k 1,0-1,5 ; écart mini 0-0,3 ; stop 0,35-0,5 |
| E7 | (en ligne) | Décalage des contrôles (0 à 29 min) ; contrats à terme NQ et ES | Tous les décalages rentables (FP 1,37-1,74). NQ : FP 1,66 (t = 5,0) ; ES : FP 1,25 (t = 2,1) ; à contre-sens de l'écart : FP 1,04 (NQ), 0,93 (ES) | Effet confirmé sur deux autres sources de données |
| E8 | (en ligne) | Heure de sortie 15:45-15:59 ; filtre appris C7 (régression logistique, arbres boostés, marche avant 2014-2018) | Sortie : indifférent. **C7 : les trades écartés par le modèle font mieux que les trades gardés** | Sortie 15:55 ; C7 **abandonné** |

Total à ce stade : **174 essais** journalisés.

### Lecture
- Le Nasdaq est très efficient aux horizons de 1 à 30 minutes : aucun avantage mesuré n'y dépasse le coût d'un
  aller-retour. Le « scalping » à haute fréquence n'a pas de base statistique sur ce marché avec un écart de CFD.
- Le seul avantage net est le **momentum des journées directionnelles**, et il est concentré dans un cas précis :
  **l'écart d'ouverture (la nuit) et le mouvement de séance vont dans le même sens**. Mécanisme : les couvertures de
  fin de journée (gamma des options, ETF à levier) dépendent du rendement depuis la clôture de veille ; quand la nuit et
  la séance s'additionnent, ces flux poussent dans le sens du mouvement jusqu'à la clôture.

## 2. Protocole du test hors échantillon (écrit AVANT de regarder 2019-2025)

Règle **C1G v1**, paramètres figés au centre des plateaux de l'exploration (pas à l'optimum) :

| Paramètre | Valeur | Plateau observé |
|---|---|---|
| Sens autorisé | sens de l'écart d'ouverture, si \|écart\| ≥ 0,1 mouvement typique | 0 à 0,3 |
| Entrée | clôture M1 au-delà de ouverture × (1 ± k·σ(m)), contrôles toutes les 30 min de 10:00 à 15:00 | k = 1,0 (1,0-1,5) |
| Mémoire de σ(m) | 14 séances | 14-60 (plus long = mieux) |
| Sortie suiveuse | clôture repassée sous max(bande, moyenne de séance), contrôles toutes les 30 min | toutes variantes équivalentes |
| Stop de protection | 0,5 mouvement typique ouverture→clôture | 0,35-0,5 |
| Sortie horaire | 15:55 | 15:45-15:59 |
| Trades par jour | 2 au plus | 1-3 |

Prédictions si l'hypothèse est vraie : (1) FP > 1,2 hors échantillon au coût réel ; (2) sur la règle publiée, les trades
dans le sens de l'écart restent nettement meilleurs que les trades à contre-sens ; (3) le résultat ne dépend pas du
décalage d'horaire.

Marche avant (après ce premier regard, structure gelée) : fenêtres d'apprentissage de 24 mois, test de 6 mois,
pas de 6 mois ; 5 paramètres optimisés : k ∈ {1,0 ; 1,2 ; 1,5}, stop ∈ {0,35 ; 0,5 ; 0,75}, mémoire ∈ {14 ; 30 ; 60},
objectif de gain ∈ {aucun ; 1,0}, trades/jour ∈ {1 ; 2} (108 combinaisons) ; critère : Sharpe des résultats
journaliers en R sur la fenêtre d'apprentissage. Seuils de décision : `docs/nas100/REGLES.md` §8.4, appliqués aux
fenêtres de test 2019-01 → 2025-06 au **coût réel du flux**.

## 3. Hors échantillon 2019-01 → 2025-06 — résultats (15/12/2026)

### 3.1 Premier regard : règle v1 figée (`oos1.py`, 16 essais)

| Mesure (coût réel du flux) | Trades | FP | pb/trade | t | Sharpe (R/jour) |
|---|---|---|---|---|---|
| C1G v1, premier calcul | 843 | 1,26 | +4,04 | 2,31 | 0,98 |
| **C1G v1 après correction du calendrier (§3.2)** | **849** | **1,20** | — | **1,85** | **0,91** |
| Règle publiée sans filtre d'écart | 1 314 | 1,16 | +2,62 | 1,81 | 0,75 |
| … dont trades dans le sens de l'écart | 841 | 1,26 | +3,95 | 2,26 | 0,97 |
| … dont trades à contre-sens ou sans écart | 473 | 1,01 | +0,25 | 0,10 | −0,05 |
| C1G v1, contrôles décalés de 5 à 29 min (6 essais) | 770-853 | 1,13-1,31 | +2,1 à +4,6 | 1,2-2,5 | 0,6-1,1 |

Prédictions de la §2 : (1) FP > 1,2 : **tenue de justesse** (1,20 après correction) — la règle v1 seule ne franchit pas
la porte de 1,25 ; (2) le sens de l'écart reste nettement meilleur que le contre-sens : **tenue** (FP 1,26 contre 1,01) ;
(3) indépendance au décalage d'horaire : **tenue** (6 décalages sur 6 rentables, dont un faible à 1,13).

### 3.2 Un biais d'anticipation trouvé et corrigé pendant la validation

Le moteur définissait d'abord un « jour négociable » comme une séance **complète** (au moins 380 bougies M1 cotées).
Or cela ne se sait qu'après la clôture. Conséquence : les quatre journées de coupe-circuit de mars 2020
(9, 12, 16 et 18 mars, 6 stops, −6 R) disparaissaient du test sans raison légitime. Correction : le jour négociable
est désormais défini par un **calendrier par règles** (jours fériés et clôtures anticipées de la Bourse de New York),
connu à l'avance et identique dans le robot. Contrôle : aucune séance complète n'est classée « fermée » ; 43 jours
normaux sont incomplets, dont 7 entre 2019 et 2025 (les quatre de mars 2020, 02/06/2023, 12/08/2024, 09/01/2025).

Effet mesuré : v1 passe de FP 1,26 (t = 2,31) à **1,20 (t = 1,85)** ; la marche avant de FP 1,34 (732 trades) à
**1,33 (762 trades)**. Les 108 combinaisons de la grille ont été rejouées et journalisées une seconde fois
(« WF grille x1.0 cal ») : le compte des essais passe de 298 à **406**, lecture volontairement sévère pour le DSR.

### 3.3 Marche avant (`wf.py`, 2 × 108 essais) — état des portes

Fenêtres de test 2019-01 → 2025-06 (13 fenêtres de 6 mois), coût réel du flux, calendrier causal
(`reports/nas100/wf_hist.json`, `reports/nas100/wf_oos_hist.csv`, `reports/nas100/validation_wf_hist.json`).

| Porte (REGLES.md §8.4) | Seuil | Mesure | État |
|---|---|---|---|
| Trades hors échantillon | ≥ 200 | 762 | franchie |
| Facteur de profit net | ≥ 1,25 | 1,33 | franchie, mais dépend de 2021 (§ 3.7) |
| Espérance, statistique t | ≥ 2 | +5,0 pb/trade, t = 2,93 | franchie, mais dépend de 2021 (§ 3.7) |
| **Sharpe dégonflé (DSR)** | **≥ 0,95** | **0,585** (406 essais, rendements en % du prix) ; 0,727 (rendements en R) ; 0,742 (102 familles d'essais) ; 0,58 à 0,94 selon la lecture (§ 3.7) | **non franchie** |
| Efficacité de la marche avant | ≥ 0,5 | 0,64 | franchie, mais dépend de 2021 (§ 3.7) |
| Fenêtres de test rentables | ≥ 60 % | 11 sur 13 (85 %) | franchie |
| Drawdown Monte Carlo p95 | ≤ 20 % toléré | 12,6 % à 0,5 % de risque par trade (p99 : 15,8 %) | franchie |
| Coûts +50 % | FP ≥ 1,1 | 1,27 (1,20 en re-sélectionnant les paramètres) | franchie |
| Voisinage des paramètres | ≥ 70 % rentables | 108 combinaisons sur 108 (FP médian 1,32, minimum 1,17) | franchie |
| Alarme « trop beau » | FP > 3 ou Sharpe > 3 | FP 1,33, Sharpe 1,26 | pas d'alarme |
| Période de réserve | FP ≥ 1,1, drawdown dans la bande | voir §4 | **à faire, une seule fois** |

Paramètres choisis par la marche avant et résultat de chaque fenêtre de test :

| Fenêtre | k | stop | mémoire | objectif | trades/jour | Trades | Somme (R) | FP |
|---|---|---|---|---|---|---|---|---|
| 2019 S1 | 1,0 | 0,75 | 30 | 1,0 | 1 | 46 | +1,0 | 1,10 |
| 2019 S2 | 1,0 | 0,75 | 60 | 1,0 | 1 | 46 | +0,5 | 0,99 |
| 2020 S1 | 1,0 | 0,75 | 30 | 1,0 | 1 | 47 | +7,2 | 1,41 |
| 2020 S2 | 1,2 | 0,50 | 30 | 1,0 | 1 | 36 | +3,5 | 1,35 |
| 2021 S1 | 1,0 | 0,35 | 60 | 1,0 | 2 | 72 | +27,5 | 1,89 |
| 2021 S2 | 1,0 | 0,35 | 60 | 1,0 | 2 | 73 | +28,8 | 1,90 |
| 2022 S1 | 1,0 | 0,35 | 60 | 1,0 | 2 | 78 | −3,1 | 1,04 |
| 2022 S2 | 1,0 | 0,35 | 30 | 1,0 | 2 | 73 | +7,8 | 1,22 |
| 2023 S1 | 1,2 | 0,35 | 14 | 1,0 | 2 | 53 | +10,8 | 1,24 |
| 2023 S2 | 1,0 | 0,35 | 14 | 1,0 | 1 | 43 | −5,3 | 0,87 |
| 2024 S1 | 1,0 | 0,50 | 30 | 1,0 | 2 | 75 | +14,6 | 1,51 |
| 2024 S2 | 1,2 | 0,50 | 60 | 0 | 2 | 63 | +18,3 | 1,92 |
| 2025 S1 | 1,2 | 0,50 | 60 | 1,0 | 2 | 57 | +2,5 | 1,17 |

(Le FP est calculé sur les rendements en % du prix, la somme en multiples du risque : une fenêtre peut avoir une somme
négative et un FP légèrement supérieur à 1.) Sur toutes les fenêtres 2013 → 2025 : 1 229 trades, FP 1,25, t = 2,84.

### 3.4 Robustesse (`robust.py`, `reports/nas100/robustesse.json`)

| Épreuve | Résultat |
|---|---|
| Coûts × 1,5 / × 2 / × 3 | FP 1,27 / 1,22 / 1,11 |
| Exécution retardée de 1 / 2 / 5 minutes | FP 1,23 / 1,16 / 1,09 |
| Sans les 10 meilleurs trades | FP 1,18 (t = 1,78) |
| Sans les 5 % meilleurs trades | FP 0,90 ; le 1 % des meilleurs trades fait 32 % du gain |
| Achats / ventes | achats FP 1,75 (t = 4,19) ; **ventes FP 1,04 (t = 0,30)** |
| Par motif de sortie | sortie horaire 112 trades (+119,9 R) ; objectif 125 (+278,6 R) ; sortie suiveuse 290 (−46,6 R) ; stop 235 (−237,8 R) |
| Par année (R) | 2019 +1,5 · 2020 +10,7 · 2021 +56,2 · 2022 +4,7 · 2023 +5,5 · 2024 +32,9 · 2025 S1 +2,5 |
| Tirage au hasard du sens du jour (500 tirages) | réel +38,3 % contre médiane +11,0 % ; **p = 0,006** |
| Autres données, même règle | contrat à terme NQ : FP 1,37 (t = 3,24) ; contrat à terme ES : FP 1,51 (t = 4,09) |
| Pire creux cumulé | 20,7 R ; 189 séances sans nouveau sommet |

### 3.5 Rejeu sur ticks réels et décision anticipée (`tick_replay.py`)

Période couverte par les ticks achat/vente : 2021-06 → 2025-06 (891 jours avec un sens autorisé).

| Mode | Trades | FP | pb/trade | t |
|---|---|---|---|---|
| Moteur M1, coût modélisé | 521 | 1,30 | +4,48 | 2,25 |
| Ticks, décision à l'heure pile, délai d'exécution 0 s | 520 | 1,32 | +4,74 | 2,38 |
| … délai 0,3 s / 1 s / 3 s / 10 s / 60 s | 521-526 | 1,26 / 1,20 / 1,18 / 1,21 / 1,22 | +4,0 à +2,8 | 2,0 à 1,4 |
| Ticks, décision anticipée de 1 à 10 s, délai 0 à 1 s (15 essais) | 512-517 | 1,35 à 1,39 | +5,1 à +5,7 | 2,6 à 2,8 |

Lecture : à l'heure pile (10:00:00, 10:30:00…), d'autres acteurs agissent au même instant ; une seconde de retard
coûte environ 1,5 pb par trade. En décidant quelques secondes **avant** l'heure pile sur le dernier cours connu, le
résultat devient **insensible au délai tant que l'ordre est exécuté avant l'heure pile — et seulement dans ce cas** :

| Décision 5 s avant l'heure pile, délai d'exécution | 0,3 s | 1 s | 3 s | 4,9 s | 6 s | 10 s |
|---|---|---|---|---|---|---|
| pb/trade | +5,69 | +5,53 | +5,36 | +5,08 | **+3,63** | +3,54 |
| FP | 1,39 | 1,38 | 1,37 | 1,34 | **1,23** | 1,23 |

(Mesure demandée par la relecture statistique indépendante et refaite par l'auteur le 16/12 : `tick_replay.py
--antic=-5 --lat 0.3,1,3,4.9,6,10`, 514 à 519 trades.) Le robot décide donc 5 secondes avant
(`InpAnticipationSec = 5`), mais **une latence, un gel du terminal ou une horloge décalée de plus de 5 secondes
supprime cet avantage** : à l'heure pile avec 1 s de délai, le relecteur mesure −4,2 R sur 2022-2023 contre +19,0 R
en anticipé. C'est pourquoi le robot note, pour chaque ordre, l'instant d'exécution par rapport à l'heure pile
(colonne `ecart_heure_pile_s` de son journal d'exécution) : c'est un critère du test à blanc (§ 4.5). Le moteur M1
qui sert au test final correspond à une exécution à l'heure pile en moins de 0,3 s (+4,48 pb contre +4,74 et +4,00
sur ticks) : il ne profite pas de l'anticipation.
Le choix de 5 secondes a été fait sur 2021-2025 : il est favorable et doit être compté comme un degré de liberté
supplémentaire (les 22 rejeux ne passent pas par `engine.run` et ne sont pas dans `essais.csv` ; avec eux le compte
serait de 428).
Dépassement réel du prix de stop (176 stops) : 0,70 pt en moyenne, médiane 0,31, 95e centile 1,78, maximum 31,96 —
le modèle (0,5 pt) est légèrement optimiste sur la moyenne, sans effet visible sur le total.

### 3.6 Le robot reproduit le moteur

Dans l'émulateur MQL5 du dépôt, sur 2019-01 → 2025-06, lot fixe, paramètres (1,2 ; 0,5 ; 60 ; 1,0 ; 2) :
**761 trades sur 761 appariés** avec le moteur, mêmes sens, prix d'entrée et de sortie à 0,01 point près, une seule
sortie décalée d'une minute (arrondi du stop, même prix). Idem avec (1,0 ; 0,35 ; 14 ; 0 ; 1) : 599 sur 599.
31 scénarios de pannes et de cas limites passent (`reports/nas100/scenarios_emulateur.json`) : 27 d'origine, plus 4
ajoutés avec le journal d'exécution du robot (glissement injecté retrouvé à 0,25 et 0,50 point, année entière en
horloge réelle identique au mode test, journal coupé ou fichier inaccessible sans effet sur les ordres). Après
l'ajout du journal, l'équivalence avec le moteur a été refaite : 761 trades sur 761. Elle l'a été une dernière fois le
16/12, après l'ajout de la colonne `ecart_heure_pile_s` et sur le fichier de données coupé avant la réserve :
31 scénarios sur 31, 761 trades sur 761. (Le moteur compte 762 trades avec le glissement modélisé et 761 sans : le
30/12/2024, le glissement d'entrée avance un stop de 25 minutes et libère une seconde entrée. La comparaison avec
le robot se fait sans glissement des deux côtés.)

**Revue du robot et corrections (16/12).** Deux relecteurs (langage MQL5 ; logique en conditions réelles), puis un
vérificateur qui a tenté de réfuter chaque constat en le reproduisant (détail : `docs/nas100/REVUE.md` § 5). Le cœur
de la stratégie est conforme à la spécification ; les constats portent sur la tenue en compte réel. Un constat
bloquant : aucun garde-fou permanent sur le stop (position pas encore visible au retour de l'ordre, ou redémarrage
avec une position sans stop). Deux majeurs : horloge automatique fausse sur un serveur qui ne suit pas l'heure de New
York ; décision possible sur un historique troué au démarrage. Corrections : garde-fou du stop (reposé à la distance
du jour, sinon position fermée), entrée « en attente » terminée au battement suivant, régime d'horloge du serveur
appris par la mesure, historique synchronisé exigé et ouverture de repli trop ancienne refusée en compte réel, heure
d'exécution du serveur à la milliseconde dans le journal, et huit corrections mineures. **Au testeur, rien ne
change** : trades et journal d'exécution identiques à l'octet près, 761 sur 761 à lot fixe et 748 sur 748 avec les
réglages par défaut (2019-01 → 2025-06) ; en compte réel simulé, 2023 → 2025-06 : 286 trades identiques. Douze tests
des nouveaux chemins (pannes injectées, redémarrages, serveur à l'heure européenne, historique troué, version
instrumentée) passent, et six scénarios ont été ajoutés au banc (redémarrage avec une position sans stop, clôture
refusée pendant 30 heures, arrêt journalier après un redémarrage, serveur à l'heure européenne, historique troué,
séance de la veille absente). **Contre-revue des corrections** : deux nouveaux relecteurs (conformité MQL5 ; attaques
dans un émulateur enrichi de pannes), puis un vérificateur par relecteur. Douze constats, aucun bloquant, trois
majeurs : la première alerte d'horloge conseillait un réglage manuel faux à un serveur à GMT fixe ; le drapeau de
synchronisation de l'historique était lu avant toute demande de données M1 ; le régime d'horloge était décidé sur une
seule mesure, peut-être prise hors connexion. Huit mineurs et une information. Tous corrigés, sauf trois trous du
journal d'exécution dans des cas très rares, sans effet sur les ordres. Sur la version finale, le testeur reste
identique à l'octet près, les 761 trades restent appariés avec le moteur, les 12 tests ciblés passent et les 37
scénarios du banc sont conformes.

**Le moteur lui-même a été contrôlé de trois façons indépendantes** (détail dans `docs/nas100/REVUE.md` ;
scripts rejouables dans `tools/nas100/verif/`) :

- *Réécriture indépendante.* Un relecteur a réécrit la règle en Python pur d'après `SPEC.md` seulement, sans lire
  `engine.py`, puis comparé les 108 combinaisons de la grille sur 2011-01 → 2025-06 : **146 309 trades des deux
  côtés, 146 221 identiques, aucun trade présent d'un seul côté**. Les 88 écarts portent sur le seul prix de sortie
  d'un stop (0,10 à 0,56 point), sur cinq dates de janvier-février 2013 où la distance du stop était inférieure à
  l'écart achat/vente ; le moteur y est le plus pessimiste des deux. Un second simulateur de référence, écrit par un
  autre relecteur, donne 9 432 trades appariés sur 9 432 (six combinaisons, écart de prix maximal 7 × 10⁻¹² point)
  et 2 005 sur 2 005 sur des données synthétiques violentes (sauts, bougies manquantes, écarts variables).
- *Perturbation du futur.* Tout ce qui suit un instant donné est remplacé par du bruit, supprimé ou tronqué (720
  coupures, 9 configurations, 1,4 million de trades et de décisions comparés) : aucun trade ni aucune décision
  antérieurs à la coupure ne changent. Deux dépendances au futur existent néanmoins dans le code, sans effet
  mesurable : (a) les écarts achat/vente des
  minutes **non cotées** sont remplis par la médiane de la minute sur tout l'échantillon — en séance cela ne concerne
  que 5 jours, dont un seul jour de bourse normal (02/06/2014), et la médiane des minutes de séance ne peut pas
  bouger en ajoutant la période de réserve (il faudrait 1 948 jours) ; (b) le moteur exige que la bougie qui suit la
  décision soit cotée — 6 cas de 2011 à 2025, zéro trade modifié sur 146 309 quand on retire la condition.
  Le nettoyage des pointes de cotation, qui regarde la bougie suivante, a modifié 18 bougies (une en séance) :
  zéro trade modifié.
- *Marche avant.* Pour chacune des 25 fenêtres, la sélection refaite sur des données coupées au début de la fenêtre
  de test est identique (2 700 séries d'apprentissage comparées, aucune différence) ; les trades antérieurs à 2024
  sont identiques pour les 108 combinaisons que l'historique s'arrête fin 2023 ou mi-2025 (130 085 trades). C'est
  le contrôle que `holdout.py` refait à l'ouverture de la réserve.

Ces relectures ont été coupées par une limite d'usage avant leur rapport écrit ; leurs scripts ont été relancés par
l'auteur le 16/12 et les chiffres ci-dessus sont ceux de ces relances. Seule la relecture statistique a rendu un
rapport complet ; ses constats sont traités dans les sections 3.7, 3.8 et 4.

### 3.7 Lecture honnête avant le test final

1. **La porte DSR n'est pas franchie.** La lecture stricte donne 0,585 (406 essais). Selon le compte des essais et
   l'unité, les lectures défendables vont de **0,58 à 0,94** (30 essais « effectifs » : 0,86 ; 102 familles : 0,74 ;
   fréquence journalière en R : 0,75 à 0,94 — calculs de la relecture statistique indépendante). Le DSR ne
   dépasserait 0,95 qu'avec **8 essais indépendants au plus**, ce qui est indéfendable après sept familles de
   candidats. Le compte de 406 n'est pas exact : la grille de la marche avant y figure deux fois (+108), mais
   `explore1.py` à `explore3.py` (une quarantaine de configurations), le filtre appris C7 et les 22 rejeux sur ticks
   n'y sont pas ; les deux écarts se compensent à peu près et aucune lecture ne franchit la porte. Le verdict final
   ne pourra donc pas être « VALIDÉ » au sens du §8.4, quel que soit le résultat de la période de réserve.
2. Le gain repose sur **peu de grosses journées** : sans les 5 % de meilleurs trades, la stratégie perd.
3. Les **ventes** sont à l'équilibre depuis 2019 (361 trades, FP 1,04, t = 0,30, +9,4 R) ; l'essentiel du gain vient
   des achats (401 trades, FP 1,75, t = 4,19, +104,6 R), dans un marché haussier sur la période.
4. La re-sélection des paramètres apporte peu : la marche avant fait à peu près comme la médiane de la grille
   (FP 1,33 contre 1,32) ; la règle v1 figée est 102ᵉ sur 108. Les écarts entre combinaisons sont surtout du bruit :
   la sélection de la première fenêtre de la réserve s'est jouée à 0,009 de Sharpe.
5. **Les portes FP, t et efficacité sont franchies, mais elles tiennent à 2021** (recalcul de l'auteur le 16/12,
   identique à celui du relecteur) :

   | Piste de décision | Trades | FP | t | Efficacité de la marche avant | Somme |
   |---|---|---|---|---|---|
   | complète | 762 | 1,33 | 2,93 | 0,64 | +114,0 R |
   | sans 2021 | 617 | **1,245** | 2,02 | **0,40** | +57,8 R |
   | sans 2024 | 624 | 1,27 | 2,29 | 0,50 | +81,1 R |
   | sans 2021 ni 2024 | 479 | **1,17** | **1,27** | **0,19** | +24,9 R |

   Le t calculé sur les 7 résultats annuels vaut 2,09 (2,91 sur les 13 semestres). La médiane des rapports
   test / apprentissage par fenêtre est 0,34, contre 0,64 pour le rapport des moyennes utilisé par la porte. Les
   trades pris après le premier de la journée (187) ont un t de 1,29. L'intervalle à 95 % du facteur de profit par
   rééchantillonnage va de 1,11 à 1,60, avec une chance sur quatre qu'il soit inférieur à 1,25. **Conséquence : le
   cas de référence du test final est « avantage divisé par deux », pas « avantage intact ».**
6. La période 2019-2025 n'est plus un test vierge. Elle a servi à : la règle v1 figée (16 essais), la marche avant
   et sa reprise après la correction du calendrier (2 × 108), `robust.py` (coûts, retards, 500 permutations, contrats
   à terme), `grid_report.py` (rang des réglages), les 22 rejeux sur ticks, l'évaluation du filtre d'écart du robot
   et les comparaisons avec l'émulateur. **Aucune règle ni aucun paramètre du moteur n'a changé après ces regards**
   (la piste se reproduit octet pour octet, et la grille de la marche avant a été lancée une minute après le
   premier regard : elle était prête avant). **Deux choix d'exécution du robot en dépendent** : la décision anticipée
   de 5 secondes et le filtre d'écart maximal. La décision de poursuivre a été prise après avoir vu un bon résultat.

### 3.8 Ce qui est déjà connu de la période de réserve (transparence)

La période de réserve est **partiellement dévoilée : son régime de volatilité et ses coûts sont connus de l'auteur ;
aucun résultat de stratégie n'y a été calculé.** Le détail :

1. **Chronologie.** Les horodatages de `research/nas100/essais.csv` datent le gel de la règle v1 et le premier
   regard hors échantillon du 15/12 à 10:14, et la grille de la marche avant de 10:15. Les agents de recherche
   documentaire ont rendu leurs résultats après : 10:15 et 10:17 (momentum, retour à la moyenne), 10:35, 10:42
   (échecs documentés), 10:52, puis 15:17 et 15:19 (coûts, contexte 2026) ; leur vérification à 15:40. **La famille
   de stratégies et l'instrument ont donc été choisis avant ces résultats**, d'après les connaissances générales de
   l'auteur et l'exploration 2011-2018. Limite : ces connaissances générales s'arrêtent en juin 2026 et peuvent
   contenir, sans que l'auteur puisse le vérifier, des échos du comportement de cette famille entre juillet 2025 et
   juin 2026. L'historique git ne prouve rien pour cette journée (premier commit à 22:08) ; les seuils des portes
   (`REGLES.md` § 8.4) datent de 05:47, avant toute donnée.
2. **Littérature.** La recherche (`research/nas100/RAPPORT_RECHERCHE.md`) rapporte, pour des variantes publiées de
   cette famille : une version sur SPY en recul de l'ordre de 8 % entre septembre 2025 et août 2026 ; des tests
   sur QQQ à −1,7 % en novembre 2026, à +4,7 % sur 2025 et à +4,1 % du 30 mars au 24 novembre 2026 ; la règle publiée
   positive sur le contrat NQ en 2025 et en 2026 jusqu'au 25 septembre. Autres instruments, autres règles, autres coûts : ces
   chiffres ne disent pas ce que donnera le test.
3. **Statistiques descriptives calculées sur les données locales de la réserve.** L'agent chargé du contexte 2026
   a calculé, sans que cela lui soit demandé : l'amplitude de séance par année de 2019 à 2026 (moyenne et médiane,
   en points et en %) et l'amplitude sur 24 heures ; l'amplitude moyenne des 5 et des 30 premières minutes en 2024,
   2025 et 2026 ; l'écart d'ouverture absolu moyen de 2026 ; l'amplitude moyenne de séance de chaque mois de 2026 ;
   l'amplitude de quelques séances isolées (dont le 23/11/2026) ; l'écart achat/vente par tranche horaire jusqu'à
   mai 2026 ; cinq clôtures comparées aux clôtures publiées. Ces chiffres sont dans
   `research/nas100/brut/research_F-current-context.json` (repris en partie dans le rapport de recherche) ; ils ont
   été vus par cet agent et par l'auteur, qui a lu son rapport ; l'agent de vérification a pu en voir une partie. L'amplitude des 30 premières minutes est la
   grandeur qui dimensionne la bande de bruit au premier contrôle ; la règle étant exprimée en multiples de cette
   grandeur, aucun paramètre n'en dépend et aucun n'a été modifié.
4. **Coûts.** Le contrôle de qualité des ticks (2021-05 → 2026-05) a mesuré l'écart achat/vente sur toute la série,
   mois de réserve compris : c'est l'origine du « 0,45 à 0,65 pb en 2025-2026 » de l'en-tête de ce journal, du
   « mesuré sur ticks 2021-2026 » de `SPEC.md`, et de la convention de coût « rel » utilisée pour les contrats à
   terme (analyse secondaire n° 6).
5. **Régime.** L'auteur sait par la recherche que 2026 est une année de forte volatilité (record début octobre puis
   recul de près de 20 % jusqu'au 20 novembre).
6. **Date de connaissances.** Les mois 2025-07 → 2026-06 sont antérieurs à la date de connaissances du modèle qui a
   conduit ce travail (juin 2026) ; les mois 2026-07 → 2026-11 lui sont postérieurs, mais leur régime est connu par
   le point 5. Ce segment sera rapporté à part, à titre descriptif : il ne peut rien départager (environ 45 trades).

**Attente de l'auteur, notée avant l'ouverture :** RÉUSSI environ 50 %, NON CONCLUANT environ 20 %, ÉCHEC environ
30 % (le cas « avantage divisé par deux » du § 4.3, légèrement dégradé par le point 2).

**Engagements liés à ces informations :** aucun seuil, aucun segment, aucune règle n'a été ni ne sera choisi d'après
elles ; le niveau de risque du compte simulé (0,5 %), les unités de mesure et les seuils restent ceux du protocole ;
aucune explication par le régime de marché ne sera admise pour requalifier une issue ; la période de réserve ne
sera pas redécoupée.

## 4. Pré-enregistrement du test final (écrit AVANT d'ouvrir la période de réserve)

*Rédigé le 15/12/2026 ; amendé le 16/12/2026 après la relecture statistique indépendante, dont les 16 recommandations
sont reprises ici, toujours avant l'ouverture. Ce texte, le script `tools/nas100/holdout.py` et les empreintes des
données sont enregistrés dans git **et publiés sur le dépôt distant avant l'exécution** ; le script le vérifie, note
l'identifiant du commit et refuse toute seconde exécution (`reports/nas100/holdout_ouverture.json`).*

### 4.1 Ce qui est figé

| Élément | Valeur figée |
|---|---|
| Règles de trading | `docs/nas100/SPEC.md` § 4, sans changement |
| Procédure | Marche avant de `wf.py`, inchangée : apprentissage 24 mois, test 6 mois, pas de 6 mois, grille de 108 combinaisons, critère = Sharpe des résultats journaliers en R sur l'apprentissage, 60 trades au moins |
| Coûts | « hist » : écart réel du flux minute par minute, + 0,25 point par ordre au marché, + 0,5 point sur stop |
| Données | `data/nas100/cfd_m1.parquet`, du 01/07/2025 à la fin du fichier (dernière séance fin novembre 2026), sans nouveau téléchargement ni retraitement ; empreintes ci-dessous |
| Compte simulé | Dépôt 10 000, risque 0,5 % des capitaux par trade, gains réinvestis |
| Code | `engine.py`, `wf.py`, `nasdata.py`, `robust.py`, `holdout.py`, `tick_replay.py`, `holdout_ea.py`, l'Expert Advisor et ce journal : empreintes notées par le témoin à l'ouverture |
| **Commande** | `cd tools/nas100 && python3 holdout.py --unlock-holdout` — **sans aucun autre argument**. La fin du test (2026-12-01, soit toutes les données du fichier) est une constante du script. La sortie console complète est enregistrée (`reports/nas100/holdout_console.txt`). |

Fichiers d'entrée (SHA-256 et taille, `tools/nas100/entrees_figees.json`, écrit par `holdout.py --figer`) ; le script
les recalcule à l'ouverture et refuse de tourner si un seul diffère :

| Fichier | Octets | SHA-256 |
|---|---|---|
| `data/nas100/cfd_m1.parquet` | 110 605 625 | `5bba5cd8777d4507dd7d7a9c4b545491625a36e37bf2c0c75627d2727f16e5df` |
| `data/nas100/nq_m1.parquet` | 84 746 413 | `d8295fe72c6403afb44428b925f1436ba8dc9d4b9830822127d7f44b297d1399` |
| `data/nas100/es_m1.parquet` | 69 331 706 | `2bd906d02ee190de577695f953b6161eb917929d09004a6e88c3dba3c6d877c0` |
| `data/nas100/ticks_m1.parquet` | 86 686 136 | `1208e7c4977dc41a20b4087dfeb4e3ae82b7764d6169c720a54756b85100a2dc` |
| `data/m1/USTEC_MT5.csv` | 235 394 074 | `dde5e08022084234708759b91ed24f1c4c043b81a40126e93503735e9cabd9cf` |
| `data/m1/USTEC_MT5_complet.csv` | 260 115 962 | `26dc3830594ae34fb7c343172f95c744250f0e5f3731673d7ba4ae5693c7b98c` |
| `reports/nas100/wf_hist.json` | 9 427 | `695e97d27606ceab8d1fc84183d851053b125a2061a0482988f4713bd1d5549b` |
| `data/raw/ustech-ticks` (212 fichiers) | 3 936 721 231 | `65e8edb1947ea2a33b34ce8cb9d7543af5b79e3d82ed5d1a2fc765f084f6e105` |

Le résultat est donc une fonction déterministe du commit, de ces fichiers et de cette commande ; un tiers qui les
possède peut le recalculer à l'identique.

**Verrou jusqu'à l'ouverture.** Le chargeur de données (`nasdata.load_bars`, dont dépendent `wf.py`,
`tick_replay.py`, `compare_emu.py` et `reselect.py`) refuse de lire la réserve tant que le témoin d'ouverture
n'existe pas ; l'émulateur travaille sur un fichier coupé au 30/06/2025 (`data/m1/USTEC_MT5.csv`), le fichier
complet n'étant lu que par `holdout_ea.py` après l'ouverture. Aucun agent ni aucun script ne lit de donnée datée du
01/07/2025 ou après avant l'ouverture, même à titre descriptif.

**Deux contrôles de procédure précèdent tout affichage.** (1) Les 25 fenêtres 2013-01 → 2025-01, recalculées avec
l'historique prolongé, doivent être **identiques** à celles du rapport publié (`reports/nas100/wf_hist.json`).
(2) La première fenêtre de la réserve doit utiliser les réglages **écrits ici d'avance** : k 1,2 ; stop 0,5 ;
mémoire 60 séances ; objectif 1,0 ; 2 trades par jour au plus (choisis sur 2023-07 → 2025-06, Sharpe d'apprentissage
1,960 contre 1,952 pour la combinaison suivante). Si l'un des deux échoue, c'est une anomalie de procédure : le
script s'arrête sans rien afficher de la réserve (règle d'incident du § 4.6).

### 4.2 Résultat principal : un seul

L'agrégat des trois fenêtres de test de la marche avant poursuivie :

| Fenêtre de test | Paramètres choisis sur |
|---|---|
| 2025-07 → 2025-12 | 2023-07 → 2025-06 |
| 2026-01 → 2026-06 | 2024-01 → 2025-12 |
| 2026-07 → fin des données (2026-11) | 2024-07 → 2026-06 |

**Mesure principale, une seule paire de chiffres** : le champ `principal.pf` de `reports/nas100/holdout.json`
(facteur de profit des rendements des trades en % du prix, coût « hist ») et le champ `principal.repli_max_pct`
(repli maximal, sur trades clos, du compte composé : dépôt 10 000, risque 0,5 %). Le facteur de profit en R, celui du
compte, le Sharpe et la statistique t sont secondaires. `validation.py` n'est pas utilisé pour cette issue.

| Issue | Condition |
|---|---|
| **RÉUSSI** | facteur de profit ≥ 1,10 **et** repli maximal ≤ 95ᵉ centile de la bande attendue |
| **ÉCHEC** | facteur de profit < 1,00 |
| **NON CONCLUANT** | tous les autres cas |

NON CONCLUANT et ÉCHEC signifient tous deux « porte de la période de réserve **non franchie** » au sens de
`REGLES.md` § 8.4.

La bande attendue du repli est calculée par le script pour le nombre de trades obtenu : 10 000 tirages avec remise
dans les 762 trades de la période de décision, graine 20261215 (fonction `dd_band`). Son 95ᵉ centile vaut 8,3 % pour
120 trades, 8,6 % pour 140, 9,0 % pour 160, 9,3 % pour 180, 9,6 % pour 200. (Avec un tirage par blocs, qui respecte
les séries de pertes, 6,6 à 8,9 % des pistes dépassent cette borne au lieu de 5 % : elle est légèrement étroite.)

**Anomalie.** On attend environ 350 séances et 166 trades (9 cas sur 10 entre 138 et 195). Moins de 100 trades ou
moins de 300 séances est une anomalie : l'issue est NON CONCLUANT quelle que soit la valeur des critères, sans
changement de règle. Aucune séance n'est exclue ni corrigée après l'ouverture.

### 4.3 Ce que ce test peut prouver

Calculé avant l'ouverture, sur la période de décision seulement (`holdout.py --puissance`), avec les **deux**
critères. Chaque case donne la probabilité en % si l'avantage est intact / divisé par deux / inexistant :

| Trades | RÉUSSI | NON CONCLUANT | ÉCHEC | Repli p95 |
|---|---|---|---|---|
| 120 | 77 / 56 / 32 | 11 / 16 / 17 | 12 / 28 / 50 | 8,3 % |
| 140 | 79 / 56 / 30 | 11 / 17 / 19 | 10 / 27 / 51 | 8,6 % |
| 160 | 80 / 56 / 30 | 11 / 19 / 20 | 9 / 25 / 50 | 9,0 % |
| 180 | 82 / 56 / 28 | 11 / 20 / 22 | 7 / 24 / 50 | 9,3 % |
| 200 | 83 / 55 / 27 | 10 / 21 / 24 | 6 / 23 / 50 | 9,6 % |

Lecture graduée d'une réussite, pour 160 trades :

| | Avantage intact | Divisé par deux | Inexistant |
|---|---|---|---|
| RÉUSSI avec un facteur de profit de 1,10 à 1,25 | 19 % | 23 % | 17 % |
| RÉUSSI avec un facteur de profit ≥ 1,25 | 62 % | 33 % | 13 % |

**Ce test ne peut pas prouver l'avantage.** Une stratégie sans aucun avantage le réussit près d'une fois sur trois,
et il ne distingue presque pas « avantage intact » de « avantage divisé par deux » (80 % contre 56 %), qui est le
cas de référence (§ 3.7). Une réussite avec un facteur de profit entre 1,10 et 1,25 n'a **aucune valeur probante**
(17 % sans avantage contre 19 % avec). Une réussite avec un facteur de profit d'au moins 1,25 est un **soutien
modéré** (13 % contre 62 %, soit un rapport de 4,8). Un échec est plus parlant : il est cinq à six fois plus
probable sans avantage qu'avec. Dans aucun cas le test ne lève l'échec du Sharpe dégonflé ni ne valide l'exécution
réelle ; c'est pourquoi le verdict au sens strict n'en dépend pas (§ 4.5).

### 4.4 Analyses secondaires : liste fermée, lecture annoncée

Elles sont descriptives et **ne changent pas l'issue** du § 4.2. Aucun sous-ensemble ne peut sauver ni condamner le
résultat principal. Aucune analyse conditionnelle à la volatilité, au mois ou au régime de marché ne sera ajoutée.

1. détail par fenêtre et par mois ; achats et ventes séparés ; répartition des motifs de sortie ;
2. segment 2026-07 → 2026-11, postérieur à la date de connaissances du modèle mais dont le régime est connu
   (§ 3.8) : environ 45 trades, facteur de profit ≥ 1,1 dans 40 % des cas sans avantage et 68 % avec — il ne peut
   rien départager ;
3. résultat sans les 5 % de meilleurs trades : un facteur de profit inférieur à 1 y est attendu dans 67 % des cas
   même si l'avantage est intact (97 % s'il est nul) ;
4. paramètres fixes v1 ; part des 108 combinaisons rentables et facteur de profit médian de la grille ;
5. coûts ×1,5, ×2 et ×3 ; exécution retardée de 1, 2 et 5 minutes (mêmes paramètres choisis) ;
6. mêmes règles et mêmes paramètres sur les contrats à terme NQ et ES (autres flux de données) ;
7. piste hors échantillon complète 2019-01 → 2026-11, descriptive : **aucune porte du § 8.4 (FP, t, DSR,
   efficacité) n'y est recalculée**, puisque 82 % de ses trades sont déjà connus ;
8. le robot dans l'émulateur, fenêtre par fenêtre, avec les paramètres choisis et l'Expert Advisor du commit noté
   par le témoin : équivalence trade par trade avec le moteur (lot fixe), puis compte de 10 000 avec les protections
   par défaut. Commande : `python3 holdout_ea.py --emu-dir <build de cet EA> --out ../../reports/nas100/holdout_robot.json` ;
9. rejeu sur les cotations tick par tick, disponibles jusqu'au 24/05/2026. Commande :
   `python3 tick_replay.py --start 2025-07-01 --end 2026-06-01 --antic 0,-5 --lat 0,0.3,1 --unlock-holdout
   --json ../../reports/nas100/holdout_ticks.json --trades-csv ../../reports/nas100/holdout_ticks_trades.csv`.
   La configuration du robot est « décision 5 s avant, délai 0,3 s » ; la référence est « heure pile, délai 1 s ».

Les analyses 8 et 9 ne se lancent qu'après `holdout.py` ; les fichiers publiés de la période de décision ne sont
pas écrasés (le script le refuse).

### 4.5 Ce qui sera conclu dans chaque cas

Le verdict au sens des règles du projet (`REGLES.md` § 8.4) est **déjà acquis : NON VALIDÉ**, parce que la porte du
Sharpe dégonflé n'est pas franchie (§ 3.3, § 3.7). **Dans les trois cas, l'argent réel est déconseillé.**
Le test de réserve décide seulement de la suite :

| Issue du test de réserve | Conclusion annoncée d'avance |
|---|---|
| RÉUSSI | NON VALIDÉ. Porte de la réserve franchie — sans valeur probante si le facteur de profit est entre 1,10 et 1,25, soutien modéré s'il atteint 1,25. Autorise **uniquement** le test à blanc en compte de démonstration défini ci-dessous. |
| NON CONCLUANT | NON VALIDÉ, porte de la réserve non franchie. Robot livré comme outil d'étude : compte de démonstration uniquement. |
| ÉCHEC | NON VALIDÉ, porte de la réserve non franchie, et le test contredit l'avantage mesuré : ne pas l'utiliser. Le constat figure en tête du rapport final. |

**Test à blanc, défini maintenant.** Compte de démonstration chez le courtier visé, réglages livrés, risque de
0,5 % par trade au plus, pendant **au moins 6 mois et au moins 60 trades clos**. Il ne prouve pas l'avantage (60
trades ne prouvent rien, § 4.3) : il vérifie que l'exécution réelle ressemble aux hypothèses. Mesures, lues dans le
journal d'exécution du robot :

| Mesure | Hypothèse de la recherche | Seuil du test à blanc |
|---|---|---|
| Écart achat/vente moyen aux contrôles | 1,4 à 1,5 point | ≤ 2,2 points |
| Glissement moyen des ordres au marché | 0,25 point | ≤ 0,5 point |
| Glissement moyen des stops | 0,5 point (0,7 mesuré sur ticks) | ≤ 1,0 point |
| Entrées exécutées à l'heure pile ou après (`ecart_heure_pile_s` ≥ 0) | aucune | ≤ 10 % des entrées |
| Repli maximal du compte | p95 de 6,5 % pour 60 trades | arrêt au-delà de 8,5 % (p99) |

Un seuil d'exécution dépassé signifie que le robot ne doit pas être utilisé chez ce courtier dans cette
configuration. Le facteur de profit du test à blanc est noté, sans seuil : sur 60 trades il ne départage rien.
Passer ensuite à un compte réel reste une décision de l'utilisateur, déconseillée par ce protocole tant que le
verdict est NON VALIDÉ.

### 4.6 Engagements

- **Une seule exécution, une seule commande.** Aucune règle, aucun paramètre, aucun seuil, aucun coût n'est modifié
  après avoir vu le résultat. Toute modification ultérieure serait une nouvelle version, à juger sur des données
  futures. La période 2025-07 → 2026-11 est consommée pour toute variante future : les 108 combinaisons y auront
  été vues.
- **Incidents.** Le témoin est écrit avant toute lecture de la réserve. Si le script s'arrête avant d'avoir
  enregistré le résultat principal (erreur de lecture, contrôle de procédure en échec), le témoin est conservé,
  l'incident est décrit dans ce journal, la correction est enregistrée dans git et relue, puis le script est relancé
  avec `--apres-incident` (il garde la trace du lancement interrompu). Dès que le résultat principal est enregistré,
  il est **définitif** et le script refuse toute nouvelle exécution ; une erreur trouvée ensuite serait publiée avec
  le résultat corrigé à côté, **l'issue retenue étant la moins favorable des deux**.
- **Pas de prolongation.** Le test porte sur 2025-07-01 → fin du fichier figé. Aucune donnée postérieure n'y sera
  ajoutée pour « conclure » ; les données futures relèvent du test à blanc, qui a ses propres critères.
- **Paramètres livrés** : ceux que la marche avant a choisis pour la fenêtre en cours (2026-07 → 2026-12,
  apprentissage 2024-07 → 2026-06), valables jusqu'au 31/12/2026. Ce choix est mécanique et fait partie du résultat
  principal ; il n'y a pas de nouvelle optimisation après le test. Achats et ventes restent tous deux actifs ;
  aucune option du robot n'est activée d'après le résultat de la réserve.
- **Règle de janvier 2027, écrite maintenant.** Tous les six mois, les réglages se re-sélectionnent mécaniquement,
  par la même procédure, sur les 24 mois qui précèdent (`tools/nas100/reselect.py`, avec de nouvelles données, hors
  test). Tant que cette re-sélection n'a pas été faite, les réglages livrés restent inchangés : la grille entière est
  rentable sur la période de décision et les écarts entre combinaisons sont surtout du bruit (§ 3.7).
- **Tout est publié aussitôt**, quel que soit le résultat : `reports/nas100/holdout.json`, `holdout_trades.csv`,
  `holdout_console.txt`, le témoin `holdout_ouverture.json`, puis `docs/nas100/VALIDATION.md`. En tête du rapport
  final : l'issue, le facteur de profit, le repli, le nombre de trades, la phrase « NON VALIDÉ : porte du Sharpe
  dégonflé non franchie » et les probabilités du § 4.3.
- Les simulations du test final ne sont pas ajoutées au compte des essais (`research/nas100/essais.csv`) : ce ne
  sont pas des essais de recherche, et le compte de 406 reste celui qui a servi au Sharpe dégonflé.

## 5. Résultat du test final (16/12/2026, écrit après l'ouverture de la réserve)

Rien de ce qui précède n'a été modifié après l'ouverture.

**Déroulement.** Pré-enregistrement enregistré et publié avant le lancement (commit `dc68e62`). Une seule exécution
de `holdout.py --unlock-holdout`, le 16/12/2026 à 14:41 UTC, sans incident : le témoin
(`reports/nas100/holdout_ouverture.json`) ne mentionne aucun lancement interrompu. Contrôles de procédure passés :
8 fichiers d'entrée conformes aux empreintes figées, 25 fenêtres antérieures de la marche avant identiques au
rapport publié, réglages de la première fenêtre conformes à ceux annoncés. Résultat publié aussitôt (commit
`7706e3b`), puis les analyses 8 et 9 du § 4.4 (commit `1d0af21`).

**Résultat principal (§ 4.2) : ÉCHEC.**

| Mesure | Condition | Résultat |
|---|---|---|
| Facteur de profit (rendements en % du prix, coût « hist ») | RÉUSSI ≥ 1,10 ; ÉCHEC < 1,00 | **0,92** |
| Repli maximal du compte (dépôt 10 000, risque 0,5 %) | RÉUSSI ≤ p95 de la bande (8,9 % pour 153 trades) | **10,2 %** (médiane attendue 4,7 %, p99 11,8 %) |
| Trades, séances | anomalie sous 100 trades ou 300 séances | 153 trades, 353 séances : pas d'anomalie |

Autres mesures : −1,34 pb par trade, t = −0,45, 36,6 % de trades gagnants, somme +0,8 R (facteur de profit en R
1,01) ; compte simulé 10 000 → 10 015 (+0,15 %).

| Fenêtre | k | stop | mémoire | objectif | trades/jour | Trades | Somme (R) | Facteur de profit |
|---|---|---|---|---|---|---|---|---|
| 2025-07 → 2025-12 | 1,2 | 0,5 | 60 | 1,0 | 2 | 58 | +6,1 | 1,16 |
| 2026-01 → 2026-06 | 1,5 | 0,5 | 60 | 1,0 | 1 | 29 | −9,8 | 0,36 |
| 2026-07 → 2026-11 | 1,0 | 0,5 | 30 | 1,0 | 2 | 66 | +4,5 | 1,03 |

**Conclusion annoncée d'avance (§ 4.5) : NON VALIDÉ, porte de la réserve non franchie, et le test contredit
l'avantage mesuré : ne pas utiliser la stratégie.** D'après le § 4.3, pour environ 150 trades, un échec arrive 9 à
10 fois sur 100 si l'avantage mesuré est intact, environ 25 fois sur 100 s'il est divisé par deux, une fois sur deux
s'il n'existe pas.

**Analyses secondaires (§ 4.4, descriptives, sans effet sur l'issue).**

| Analyse | Trades | Facteur de profit | Remarque |
|---|---|---|---|
| Achats / ventes | 81 / 72 | 0,81 / 1,00 | achats en perte, ventes à l'équilibre (+5,0 R) |
| Motifs de sortie | | | stop : 60 trades, −60,4 R ; objectif : 29, +58,0 R ; sortie suiveuse : 46, −10,8 R ; 15:55 : 18, +14,0 R |
| 2026-07 → fin (après la date de connaissances) | 66 | 1,03 | ne départage rien (§ 4.4) |
| Sans les 5 % de meilleurs trades | 145 | 0,65 | inférieur à 1 dans 67 % des cas même avec un avantage intact |
| Paramètres fixes v1 | 190 | 1,28 | t = 1,10 |
| Grille complète (108 combinaisons) | | médiane 1,12 (0,84 à 1,59) | 88 % des combinaisons rentables |
| Coûts ×1,5 / ×2 / ×3 | 153 | 0,91 / 0,88 / 0,86 | |
| Exécution retardée de 1 / 2 / 5 min | 152 / 152 / 153 | 0,98 / 0,89 / 0,86 | |
| Contrats à terme NQ (jusqu'au 24/11/2026) / ES (jusqu'au 31/07/2026) | 150 / 94 | 0,89 / 0,67 | autres flux de données |
| Piste hors échantillon complète 2019-01 → 2026-11 | 915 | 1,26 | t = 2,61 ; 762 trades sur 915 (83 %) déjà connus, aucune porte recalculée |
| 8. Robot dans l'émulateur (EA du commit `dc68e62`) | 153 | | 153 trades appariés avec le moteur sur 153 (lot fixe, sans glissement, sans décision anticipée, sans filtre d'écart ni coupe-circuits), dont un à un prix de sortie différent : 0,70 point sur une sortie à l'objectif du 16/10/2026, lu dans la sortie console de `compare_emu.py` (non conservée) et recalculé par la relecture des documents, `holdout_robot.json` ne gardant que le nombre d'écarts ; compte avec les protections par défaut 10 000 → 10 026,21 |
| 9. Rejeu tick par tick, 2025-07-01 → 2026-06-01 | 80 à 82 | 0,87 (configuration du robot), 0,82 (référence), 0,87 (moteur M1) | dépassement moyen des stops 0,68 point (30 stops) |

**Lecture, sans changer l'issue.**

- Sur la partie couverte par les ticks (juillet 2025 → 24/05/2026, 81 trades du moteur sur 153), l'exécution
  simulée n'explique pas l'échec : rejeu sur ticks et moteur y donnent le même facteur de profit (0,87), et le
  robot reproduit le moteur trade par trade. L'exécution chez un courtier réel n'a pas été testée. Les contrats à
  terme NQ (jusqu'au 24/11/2026) et ES (jusqu'au 31/07/2026 seulement), autres flux de données, sont aussi sous 1 :
  ce n'est pas un défaut des données du CFD.
- La re-sélection semestrielle a fait moins bien que la règle figée v1 et que la médiane de la grille, qui tombe
  pourtant de 1,32 (2019-2025) à 1,12. Le premier semestre 2026, avec le réglage choisi (k = 1,5, un trade par
  jour), perd 9,8 R ; le repli maximal, du 24/11/2025 au 30/07/2026 (dates tirées de `holdout_trades.csv`),
  comprend aussi décembre 2025 (−4,2 R) et juillet 2026 (−7,5 R). Retenir maintenant la règle v1 ou la grille
  d'après ce constat serait un choix fait après avoir vu le résultat : ce n'est pas un résultat, et aucune de ces
  lectures n'atteint une statistique t de 2.
- Le Sharpe dégonflé (0,585) signalait que l'avantage de la période de décision pouvait venir du nombre d'essais.
  Le test final contredit l'avantage mesuré, comme ce signal le laissait craindre.

**Conséquences.**

- **Ne pas l'utiliser, ni en réel ni en démonstration** (§ 4.5) : l'usage en démonstration était la suite prévue
  pour l'issue NON CONCLUANT, pas pour un ÉCHEC. Le robot reste dans le dépôt, marqué NON VALIDÉ comme le demande
  `REGLES.md` § 8.4, comme documentation du code ; son guide n'est conservé qu'à ce titre, avec cet avertissement en
  tête, et un rejeu dans le testeur de stratégie, à titre d'étude, n'a aucune valeur de validation. Après le test,
  seuls le commentaire d'en-tête et la description du robot ont changé (avertissement de l'échec) ; la traduction
  de l'émulateur est identique hors commentaires, le comportement est inchangé.
- **Écart au § 4.6, assumé.** Le § 4.6 prévoyait de livrer les réglages choisis pour la fenêtre en cours (k 1,0 ;
  stop 0,5 ; mémoire 30 ; objectif 1,0 ; 2 trades par jour, valables jusqu'au 31/12/2026), et la phase 5 de
  `REGLES.md` trois profils de risque. L'issue ÉCHEC (§ 4.5 : « ne pas l'utiliser ») prime : ni ces réglages ni
  aucun profil ne sont livrés, et la règle de re-sélection de janvier 2027 est sans objet, puisqu'il n'y a plus de
  réglages à tenir à jour. Les valeurs par défaut du robot (réglages de la première fenêtre) ne sont pas une
  recommandation. La phase 6 de `REGLES.md` (déploiement : démonstration, VPS, suivi) n'est pas engagée.
- **Écart à `REGLES.md` § 8.4, déclaré.** En cas d'échec, les règles prévoient un retour à la conception (trois
  cycles au plus) avant de livrer le meilleur candidat marqué NON VALIDÉ, de déconseiller l'argent réel et de
  proposer des pistes. L'échec au sens du § 8.4 était acquis avant le test final (§ 3.7, § 4.5) : le retour à la
  conception était dû dès ce moment. Le projet a préféré soumettre le candidat existant au test final ; cette
  décision est notée au § 3.7, mais pas comme un écart à cette règle. Depuis l'ouverture de la réserve, toutes les
  données du dépôt ont été vues : un nouveau cycle ne pourrait être jugé que sur des données postérieures au
  30/11/2026. Les pistes sont au § 6 de `RAPPORT_FINAL.md`.
- **Rectificatifs aux § 3.3 et § 3.7, figés.** La porte t y est dite dépendre de 2021 : sans 2021, t vaut 2,02 et
  la porte reste franchie, de justesse. Le tableau « une année retirée » arrondit à 0,50 l'efficacité de la marche
  avant sans 2024 : elle vaut 0,495, sous le seuil de 0,5 (relectures des documents de clôture, tours 2 et 3).
- La période 2025-07 → 2026-11 est consommée : toute nouvelle variante devra être jugée sur des données postérieures
  au 30/11/2026.
