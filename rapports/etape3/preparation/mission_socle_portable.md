# Mission « socle » — heures, bougies et variables calculées à l'identique au laboratoire et dans MetaTrader 5

Préparation de l'étape 3, faite en avance pendant la fin de l'étape 1. **Aucun gain n'est calculé ici** : ni étiquette, ni trade,
ni score. On ne construit que ce que le robot et le laboratoire devront calculer exactement de la même façon.

## Pourquoi

Le robot final sera un seul fichier `ScalpIA.mq5`. La préparation de l'étape 9 a prouvé qu'un modèle se porte en MQL5 avec des
scores égaux au bit près, **à condition que ses entrées soient elles aussi égales au bit près** (`docs/REGLES_PORTAGE.md`, à lire en
entier ; rapport `rapports/etape9/preparation/export_modele.md`). Décision D094 : dès l'étape 3, toute variable et tout signal qui
peut finir dans le robot s'écrit dans ce style, avec son jumeau MQL5 essayé dans le vrai MT5.

Les variables du banc de l'étape 2 (`labo/banc/indicateurs.py`) ont été écrites avant ces règles : moyennes exponentielles
entretenues d'une barre à l'autre, calculs vectorisés. L'étape 3 va construire « la plus grande réserve possible d'occasions de
scalping » (`docs/fiches/etape_03.md`) : il lui faut un socle sur lequel chaque variable est portable dès sa naissance.

## Ton espace

Espace git : `/tmp/claude-0/s/414212951476/scratchpad/wt/socle` (branche `prep/socle`). Essais jetables :
`/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/socle/`.
Tes fichiers : `labo/portable/` (nouveau dossier : code Python, sources MQL5, essais) et tes rapports
`rapports/etape3/preparation/socle_portable.md` et `socle_portable.json`. Rien d'autre.

À lire sans les modifier : `labo/banc/indicateurs.py` (les variables d'aujourd'hui), `labo/barres.py`, `labo/horaires.py`,
`labo/calendrier.py`, `outils/temps.py`, `labo/config/horaires_fusion.json`, `labo/donnees/acces.py` (le seul chemin permis vers
les données), `labo/experiences/export_modele/` (le lanceur `mt5.py`, `fonctions_portables.py`, `FonctionsPortables.mqh`,
`q4_chaines.py` : reprends-les, ne les recopie pas), `outils/mt5/` et `outils/verif_mt5.py`.

MetaTrader 5 du laboratoire : build 6415 sous Wine, dans `/opt/mt5_scalpia`, sans compte ni réseau, verrou
`/opt/mt5_scalpia/verrou`. Chaque passage dans MT5 dure moins de cinq minutes. N'arrête jamais un processus que tu n'as pas lancé.

## Ce qu'il faut construire

1. **Les heures** (`labo/portable/heures.py` et son jumeau MQL5). À partir d'un instant UTC en secondes : heure de New York
   (heure d'été américaine calculée par l'arithmétique, sans appel au système), journée de séance (elle commence à 17:00 à
   New York), minute dans la journée de séance, jour de la semaine, fenêtres d'ouverture de l'indice et séance principale d'après
   `labo/config/horaires_fusion.json`, fermetures anticipées des jours fériés. Les tables (horaires, jours fériés) sont écrites en
   constantes MQL5 par un générateur, à partir des fichiers du laboratoire : jamais recopiées à la main. Égalité exigée avec
   `outils/temps.py` et `labo/horaires.py` sur **chaque minute** de 2019 à 2027, pour les 14 indices : 0 différence.
   Dis ce que fait le robot quand son calendrier embarqué est dépassé (il doit le savoir et le dire, pas deviner).
   Côté robot, l'heure d'un tick est celle du serveur : écris la conversion vers UTC avec un décalage donné en entrée, et dis dans
   le rapport comment le robot pourra connaître ce décalage en direct et dans le testeur (où l'heure GMT de MT5 n'est pas fiable).

2. **Les bougies** (`labo/portable/bougies.py` et son jumeau MQL5). Le robot reçoit des ticks (bid, ask, heure) ; il reconstruit
   ses bougies d'une minute sur le prix milieu, comme le laboratoire : une bougie n'existe que si un tick est arrivé dans la
   minute. Avec chaque bougie : nombre de ticks, hausses et baisses du prix milieu, spread moyen, plus grand spread, dernier spread.
   Égalité exigée avec les bougies du laboratoire sur de vrais ticks : trois indices, deux mois chacun, zone de recherche
   seulement, chaque bougie identique (heure, quatre prix au bit près, compteurs). Dis exactement à quel instant une bougie est
   « finie » pour le robot, et vérifie que c'est la convention du laboratoire (décision à l'ouverture de la bougie suivante).

3. **Les primitives** (`labo/portable/primitives.py` et `Primitives.mqh`) : des fonctions courtes, chacune en double écriture
   (boucle simple `njit(error_model="numpy")` et MQL5), chacune avec sa formule, le nombre de bougies d'historique qu'elle demande,
   et ce qu'elle rend quand l'historique manque (une valeur manquante, la même des deux côtés). Au minimum :
   - variation sur k bougies ; moyenne, écart-type, score z sur une fenêtre ; plus haut, plus bas, place dans la fourchette ;
     étendue moyenne ; volatilité réalisée ; moyenne exponentielle sur fenêtre finie ; pente d'une droite ajustée ; rang d'une
     valeur dans sa fenêtre (quantile glissant) ;
   - ancres de séance : prix d'ouverture de la journée de séance et de la séance principale, plus haut et plus bas depuis
     l'ouverture, moyenne des prix depuis l'ouverture (pondérée ou non par le nombre de ticks, faute de volume) ;
   - niveaux passés : plus haut, plus bas, clôture de la veille, de la nuit (hors séance principale) et de la séance principale
     précédente ; écart d'ouverture (gap) ;
   - zone de bruit : mouvement habituel depuis l'ouverture à la même minute de séance sur les N dernières journées ;
   - compression : rapport entre une fourchette courte et une longue ; forme d'une bougie (corps, mèches) ; suite de bougies de
     même sens ; efficacité du mouvement ;
   - ticks : vitesse (ticks par minute) comparée à son habitude à cette minute, déséquilibre des hausses et des baisses, spread
     comparé à son habitude ;
   - saison : minute du jour, jour de la semaine, phase de séance, en petits numéros entiers ;
   - autre indice : variation d'un second indice sur k minutes, alignée sur la dernière bougie connue à l'instant de décision
     (écris la règle d'alignement : c'est elle qui doit être identique des deux côtés).
   Décide et écris une seule règle pour les trous (minutes sans tick, nuit, week-end) : fenêtres comptées en bougies ou en
   minutes, et pourquoi. La règle vaut pour toutes les primitives.

4. **La table des variables** (`labo/portable/variables.py`). Une variable = un nom, une primitive, ses arguments. La table est
   lue par un évaluateur Python (qui appelle les primitives) **et** par un générateur qui écrit le bloc MQL5 correspondant : on
   n'écrit jamais deux fois la même variable à la main. Première table : les variables d'aujourd'hui (`labo/banc/indicateurs.py`)
   récrites dans ce style — dis pour chacune si sa définition reste la même ou change, et pourquoi — plus celles que demandent
   les familles de la fiche de l'étape 3. Le MQL5 généré se compile avec 0 erreur et 0 avertissement.

5. **L'essai d'égalité** : une commande, `python3 -m labo.portable.essais`, qui refait tout. Pour chaque variable et chaque
   bougie : les 64 bits sont les mêmes des deux côtés (une valeur manquante vaut une valeur manquante). Sur des séries tirées au
   sort avec une graine écrite, sur des séries difficiles (prix constant, zéros, valeurs énormes ou minuscules, historique trop
   court, longs trous) et sur de vraies bougies (zone de recherche). Contre-épreuve à chaque lancement : une opération changée
   exprès d'un côté doit être vue (comme le fait `labo/experiences/export_modele/essais.py`). Une mesure absente est un échec.

6. **Partir de n'importe où.** Le robot démarre à une heure quelconque, avec un historique fini. Prouve que chaque variable
   calculée à une bougie donnée est la même, au bit près, (a) dans un calcul d'un seul tenant sur plusieurs années et (b) dans
   un calcul qui démarre à froid juste assez tôt pour avoir l'historique demandé. C'est l'essai le plus important : une variable
   qui ne le passe pas garde un état caché et ne peut pas aller dans le robot.

7. **Rien ne lit l'avenir.** Pour chaque variable : changer les bougies postérieures à l'instant de décision ne change pas sa
   valeur (essai par perturbation, sur toute la table).

8. **Vitesse et mémoire.** Python : temps et mémoire pour toute la table sur un mois, puis estimation mesurée pour six ans d'un
   indice, un seul fil. MQL5 : microsecondes par bougie pour toute la table. Si le recalcul complet de chaque fenêtre coûte trop
   cher, dis-le avec les chiffres et propose l'écriture portable la plus rapide (sans somme glissante entretenue).

## Règles

- Les règles de `docs/REGLES_PORTAGE.md` s'appliquent à tout ce que tu écris. Si l'une d'elles te gêne, mesure et dis-le : ne la
  contourne pas en silence.
- Données de marché : seulement par `labo/donnees/acces.py`, seulement la zone de recherche (avant le 2025-12-01), derrière le
  verrou `lourd.lock`, trois mois d'un indice au plus à la fois, en arrière-plan. Jamais la zone de contrôle ni la zone scellée.
  Les fichiers de ticks ou de bougies que tu donnes à MT5 sont effacés après chaque passage.
- Aucun gain, aucune étiquette, aucun trade, aucun score : cette mission ne compte aucun essai et n'en fait aucun.
- Chaque chiffre du rapport vient d'un essai exécuté, avec la commande. Graines écrites. Aucun réglage chiffré caché.
- Français simple. Aucun nom de modèle de langage ni d'outil d'écriture dans les fichiers ou les messages de commit.
- Interdits : rien dans `MQL5/`, `tools/`, `results/`, `README.md` ni le `.gitignore` de la racine (autre robot) ; aucun juge
  modifié (`outils/`, `labo/*.py`, `labo/donnees/`, `labo/config/`, `labo/banc/`) ; aucun compte, mot de passe ni réseau ; aucun
  `git push`.

## Rapport attendu (`rapports/etape3/preparation/socle_portable.md`)

Une page de conclusion en tête : ce qui est portable, la règle des trous, la règle de l'instant de décision, l'historique que le
robot doit avoir avant de décider, ce qui reste risqué. Puis, point par point : ce qui a été construit, la commande, les chiffres
(nombre de variables, de bougies comparées, de différences), les variables d'aujourd'hui dont la définition change, les durées.
Enfin : comment l'étape 3 ajoute une variable ou un signal (la marche à suivre en cinq lignes).
