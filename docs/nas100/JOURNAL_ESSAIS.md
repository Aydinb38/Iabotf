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
| Facteur de profit net | ≥ 1,25 | 1,33 | franchie |
| Espérance, statistique t | ≥ 2 | +5,0 pb/trade, t = 2,93 | franchie |
| **Sharpe dégonflé (DSR)** | **≥ 0,95** | **0,585** (406 essais, rendements en % du prix) ; 0,727 (rendements en R) ; 0,742 (102 familles d'essais) | **non franchie** |
| Efficacité de la marche avant | ≥ 0,5 | 0,64 | franchie |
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
résultat ne dépend plus du délai d'exécution. Le robot décide donc 5 secondes avant (`InpAnticipationSec = 5`).
Ce choix a été fait sur 2021-2025 : il est favorable et doit être compté comme un degré de liberté supplémentaire
(les 22 rejeux ne passent pas par `engine.run` et ne sont pas dans `essais.csv` ; avec eux le compte serait de 428).
Dépassement réel du prix de stop (176 stops) : 0,70 pt en moyenne, médiane 0,31, 95e centile 1,78, maximum 31,96 —
le modèle (0,5 pt) est légèrement optimiste sur la moyenne, sans effet visible sur le total.

### 3.6 Le robot reproduit le moteur

Dans l'émulateur MQL5 du dépôt, sur 2019-01 → 2025-06, lot fixe, paramètres (1,2 ; 0,5 ; 60 ; 1,0 ; 2) :
**761 trades sur 761 appariés** avec le moteur, mêmes sens, prix d'entrée et de sortie à 0,01 point près, une seule
sortie décalée d'une minute (arrondi du stop, même prix). Idem avec (1,0 ; 0,35 ; 14 ; 0 ; 1) : 599 sur 599.
31 scénarios de pannes et de cas limites passent (`reports/nas100/scenarios_emulateur.json`) : 27 d'origine, plus 4
ajoutés avec le journal d'exécution du robot (glissement injecté retrouvé à 0,25 et 0,50 point, année entière en
horloge réelle identique au mode test, journal coupé ou fichier inaccessible sans effet sur les ordres). Après
l'ajout du journal, l'équivalence avec le moteur a été refaite : 761 trades sur 761.

### 3.7 Lecture honnête avant le test final

1. **La porte DSR n'est pas franchie**, dans aucune lecture stricte : avec 406 essais journalisés, un Sharpe de cette
   taille peut encore être en partie le fruit de la recherche. Le verdict final ne pourra donc pas être « VALIDÉ » au
   sens du §8.4, quel que soit le résultat de la période de réserve. Toutes les autres portes sont franchies.
2. Le gain repose sur **peu de grosses journées** : sans les 5 % de meilleurs trades, la stratégie perd.
3. Les **ventes** sont à l'équilibre depuis 2019 ; l'essentiel du gain vient des achats (marché haussier sur la période).
4. La re-sélection des paramètres apporte peu : la marche avant fait à peu près comme la médiane de la grille
   (FP 1,33 contre 1,32). Les écarts entre combinaisons sont surtout du bruit.
5. Le résultat est **irrégulier** : 2019, 2022 et 2023 sont presque nuls, 2021 et 2024 font l'essentiel.
6. La période 2019-2025 a été regardée trois fois (v1 figée, marche avant, puis correction du calendrier) ; aucun
   paramètre ni aucune règle n'a été modifié d'après ces résultats, mais ce n'est plus un test vierge.

### 3.8 Informations extérieures connues avant le test final (transparence)

- La recherche documentaire (`research/nas100/RAPPORT_RECHERCHE.md`) a rapporté que des variantes publiées de cette
  famille de stratégies ont mal performé sur une partie de la période de réserve (version sur SPY en recul de l'ordre
  de 8 % entre septembre 2025 et août 2026 ; un test sur QQQ à −1,7 % en novembre 2026). **Aucun paramètre, aucune
  règle, aucun seuil n'a été modifié à cause de cette information**, et le protocole ci-dessous a été écrit sans y
  toucher.
- La date de connaissances du modèle qui a conduit ce travail est juin 2026 : les mois 2025-07 → 2026-06 de la période
  de réserve sont antérieurs à cette date, les mois 2026-07 → 2026-11 lui sont postérieurs. La conception vient de
  l'exploration 2011-2018 et de la littérature, pas d'un souvenir de la période ; le segment 2026-07 → 2026-11 sera
  néanmoins rapporté à part comme le plus propre.

- Sur le Nasdaq, l'information extérieure est contrastée : une batterie de tests indépendante donne la règle publiée
  positive sur le contrat NQ en 2025 et en 2026 jusqu'au 25 septembre ; un test sur QQQ donne +4,7 % en 2025 et
  +4,1 % du 30 mars au 24 novembre 2026. Ces chiffres portent sur d'autres instruments, d'autres règles et d'autres
  coûts que ceux du projet : ils ne disent pas ce que donnera le test ci-dessous.
- L'agent de recherche chargé du contexte 2026 a calculé, sans que cela lui soit demandé, des statistiques
  **descriptives** sur les données locales de 2026 (amplitude médiane d'une séance, écart moyen). Aucun résultat de
  stratégie n'a été calculé et aucune règle n'en dépend, mais ces données font partie de la période de réserve : le
  fait est consigné ici.
- Le régime de 2026 est connu de l'auteur par la recherche (année de forte volatilité, record début octobre puis
  recul de près de 20 % jusqu'au 20 novembre). Là encore, rien n'a été ajusté en conséquence.

## 4. Pré-enregistrement du test final (écrit AVANT d'ouvrir la période de réserve)

*Rédigé le 15/12/2026. Ce texte et le script `tools/nas100/holdout.py` sont enregistrés dans git **avant**
l'exécution ; le script refuse de tourner si ce n'est pas le cas, note l'empreinte du commit et refuse toute seconde
exécution (`reports/nas100/holdout_ouverture.json`).*

### 4.1 Ce qui est figé

| Élément | Valeur figée |
|---|---|
| Règles de trading | `docs/nas100/SPEC.md` § 4, sans changement |
| Procédure | Marche avant de `wf.py`, inchangée : apprentissage 24 mois, test 6 mois, pas de 6 mois, grille de 108 combinaisons, critère = Sharpe des résultats journaliers en R sur l'apprentissage, 60 trades au moins |
| Coûts | « hist » : écart réel du flux minute par minute, + 0,25 point par ordre au marché, + 0,5 point sur stop |
| Données | `data/nas100/cfd_m1.parquet`, du 01/07/2025 à la fin du fichier (dernière séance fin novembre 2026), sans nouveau téléchargement ni retraitement |
| Compte simulé | Dépôt 10 000, risque 0,5 % des capitaux par trade, gains réinvestis |
| Code | `engine.py`, `wf.py`, `nasdata.py`, `robust.py`, `holdout.py` : empreintes notées à l'ouverture |

Le script vérifie d'abord que les fenêtres de décision 2019-01 → 2025-06, recalculées avec l'historique prolongé,
sont **identiques** à celles du rapport publié (`reports/nas100/wf_hist.json`). Si ce n'est pas le cas, il s'arrête
avant d'afficher le moindre résultat de la période de réserve.

### 4.2 Résultat principal : un seul

L'agrégat des trois fenêtres de test de la marche avant poursuivie :

| Fenêtre de test | Paramètres choisis sur |
|---|---|
| 2025-07 → 2025-12 | 2023-07 → 2025-06 |
| 2026-01 → 2026-06 | 2024-01 → 2025-12 |
| 2026-07 → fin des données (2026-11) | 2024-07 → 2026-06 |

Deux mesures, définies comme pour la période de décision : le **facteur de profit** des rendements des trades, et le
**repli maximal** du compte simulé.

| Issue | Condition |
|---|---|
| **RÉUSSI** | facteur de profit ≥ 1,10 **et** repli maximal ≤ 95ᵉ centile de la bande attendue |
| **ÉCHEC** | facteur de profit < 1,00 |
| **NON CONCLUANT** | tous les autres cas |

La bande attendue du repli est calculée par le script pour le nombre de trades obtenu : 10 000 tirages avec remise
dans les 762 trades de la période de décision, graine 20261215 (fonction `dd_band`).

### 4.3 Ce que ce test peut prouver

Calculé avant l'ouverture, sur la période de décision seulement (`holdout.py --puissance`) :

| Trades | Réussite si l'avantage est intact | … s'il est divisé par deux | … s'il n'existe pas | Échec si intact / s'il n'existe pas | Repli p95 |
|---|---|---|---|---|---|
| 120 | 78 % | 57 % | 34 % | 12 % / 50 % | 8,3 % |
| 140 | 81 % | 58 % | 33 % | 10 % / 51 % | 8,6 % |
| 160 | 82 % | 59 % | 32 % | 9 % / 50 % | 9,0 % |
| 180 | 84 % | 59 % | 31 % | 7 % / 50 % | 9,3 % |
| 200 | 85 % | 59 % | 30 % | 6 % / 50 % | 9,6 % |

(« Réussite » = facteur de profit ≥ 1,10 ; « Échec » = facteur de profit < 1,00 ; environ 150 à 200 trades attendus.)

Lecture : **ce test ne peut pas prouver l'avantage.** Une stratégie sans aucun avantage le réussit environ une fois
sur trois. Une réussite ne multiplie les chances de « l'avantage est intact » par rapport à « il n'existe pas » que
par 2,6 environ. Un échec est plus parlant : il est environ cinq fois plus probable sans avantage qu'avec. C'est la
raison pour laquelle le verdict au sens strict ne dépend pas de ce test (§ 4.5).

### 4.4 Analyses secondaires, déclarées d'avance

Elles sont descriptives et **ne changent pas l'issue** du § 4.2 :

1. détail par fenêtre et par mois ; achats et ventes séparés ; répartition des motifs de sortie ;
2. segment 2026-07 → 2026-11, postérieur à la date de connaissances du modèle (le plus propre) ;
3. résultat sans les 5 % de meilleurs trades ;
4. paramètres fixes v1 ; part des 108 combinaisons rentables et facteur de profit médian de la grille ;
5. coûts ×1,5, ×2 et ×3 ; exécution retardée de 1, 2 et 5 minutes (mêmes paramètres choisis) ;
6. mêmes règles et mêmes paramètres sur les contrats à terme NQ et ES (autres flux de données) ;
7. piste hors échantillon complète 2019-01 → 2026-11 ;
8. le robot dans l'émulateur, fenêtre par fenêtre, avec les paramètres choisis : équivalence trade par trade avec le
   moteur (lot fixe), puis compte de 10 000 avec les protections par défaut ;
9. rejeu sur les cotations tick par tick (disponibles jusqu'au 24/05/2026) avec décision anticipée de 5 secondes.

### 4.5 Ce qui sera conclu dans chaque cas

Le verdict au sens des règles du projet (`REGLES.md` § 8.4) est **déjà acquis : NON VALIDÉ**, parce que la porte du
Sharpe dégonflé n'est pas franchie (§ 3.3, § 3.7). Le test de réserve ne peut pas le transformer en « VALIDÉ ».
Il décide seulement de la recommandation d'usage :

| Issue du test de réserve | Conclusion annoncée d'avance |
|---|---|
| RÉUSSI | NON VALIDÉ au sens strict, mais candidat sérieux : compte de démonstration d'abord ; un petit compte réel à risque réduit ne se décide que par l'utilisateur, le journal d'exécution servant de juge des coûts. |
| NON CONCLUANT | NON VALIDÉ. Robot livré comme outil d'étude : compte de démonstration uniquement. |
| ÉCHEC | NON VALIDÉ, et le test contredit l'avantage mesuré : ne pas l'utiliser avec de l'argent réel. Le constat figure en tête du rapport final. |

### 4.6 Engagements

- **Une seule exécution.** Aucune règle, aucun paramètre, aucun seuil, aucun coût n'est modifié après avoir vu le
  résultat. Toute modification ultérieure serait une nouvelle version, à juger sur des données futures.
- **Paramètres livrés** : ceux que la marche avant a choisis pour la fenêtre en cours (2026-07 → 2026-12,
  apprentissage 2024-07 → 2026-06). Ce choix est mécanique et fait partie du résultat principal ; il n'y a pas de
  nouvelle optimisation après le test. Achats et ventes restent tous deux actifs ; « achats seulement » reste une
  option du robot, rapportée à titre secondaire.
- **Tout est publié**, quel que soit le résultat : `reports/nas100/holdout.json`, `holdout_trades.csv`,
  `docs/nas100/VALIDATION.md`.
- Les simulations du test final ne sont pas ajoutées au compte des essais (`research/nas100/essais.csv`) : ce ne
  sont pas des essais de recherche, et le compte de 406 reste celui qui a servi au Sharpe dégonflé.
