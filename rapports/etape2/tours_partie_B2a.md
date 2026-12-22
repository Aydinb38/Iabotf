# Étape 2, banc d'essai — partie B2a : le banc suit la nouvelle machine à boucles et les juges réunis

Code : `labo/banc/` seulement. Aucun juge n'a été modifié. Tout ce qui suit est de la mise au point (protocole « essai », bacs à
sable) : **aucun chiffre de gain de ce rapport n'est un résultat du projet**. Les corrections faites après la relecture indépendante sont à la fin.

## Ce qui a changé

**1. Les tours (`tour_etape2.py`).**
- Un recul s'annonce à l'ouverture ou jamais : `mesures_en_recul` (noms exacts, trois au plus) et `reculs_acceptes` (la raison), dans
  le fichier du pari ou par les options du même nom. L'un sans l'autre est refusé avant l'ouverture.
- L'acceptation après coup et le « tour laissé ouvert en attendant une phrase » n'existent plus. Une liste qui gagne au score mais
  recule sur une mesure non annoncée ferme le tour « RIEN DE MIEUX ».
- Le verdict est relu au journal après la fermeture. Le rapport garde les deux : `verdict_demande` (ce que le programme a demandé) et
  `verdict` (ce que la machine a inscrit), avec `raison_de_la_fermeture`. La ligne affichée et le code retour suivent le journal.
- Ouverture retouchée : le tour se ferme en « PANNE », sans rien mesurer de plus.
- `--reprendre` ne sert qu'à un tour coupé ou mis en pause.

**2. Coupures, pauses, deux programmes (`tour_etape2.py`, `etape2.py`, `recettes.py`).**
- Un banc fini pendant ce tour est relu seulement si tout est intact : variante, code du banc, juges, données, nombre de fils,
  chiffres du rapport, décisions, recette et chaque fichier de modèle. Sinon il est refait. Ses lignes du compteur sont redemandées : le compteur les
  reconnaît, rien n'est compté deux fois, et une ligne perdue dans la coupure est remise.
- La reprise est refusée si le pari, les indices, les protocoles, les fils, le code du banc ou les juges ont changé.
- `--pause-apres SECONDES` : s'arrête proprement après le banc en cours (code retour 5), pour rendre le verrou de la machine.
- `--aider ID` : un second programme prend les bancs du même tour en partant du dernier. Aucun banc n'est fait deux fois ; seul le
  premier programme choisit, fait la liste officielle et ferme le tour.

**3. IA qui filtre des règles (D085)** : 18 règles (un représentant de chacune des neuf familles, dans les deux sens), 180 réglages.

**4. et 5. La trousse des pièces (`pieces.py`).**
- Le témoin reçoit le même nombre de variantes que par la commande du juge (le plus grand entre les essais comptés et les variantes
  de l'étape). Avant, la trousse n'en donnait que les variantes.
- Chaque pièce écrit l'étape, sa durée et sa mémoire au plus haut, programmes lancés par le juge compris. Le résumé montre
  `ordres_moyens` à côté de `ordres_strategie` pour le témoin, et `compare_a` pour la reproductibilité.
- Voisins de l'apprentissage : chaque voisin appris est gardé avec son empreinte. Une commande coupée ne refait que ce qui manque ;
  `--pause-apres` la découpe en morceaux.
- Un voisin sans effet d'un seul côté est essayé plus loin (15, 20, 25 %) ; un voisin qui ne passe plus d'ordre est nommé.
- Le protocole « essai » des indices courts allait d'août à fin octobre 2024 : 65 journées environ, moins que les 100 que demande le
  juge du score. Aucun juge n'aurait pu noter. Il va maintenant jusqu'à fin décembre 2024 (108 journées).

## Essais

`python3 -m labo.banc.essais_banc` : **tout est vert** (206 vérifications, 569 s, relancé après la dernière correction ; ne rien écrire dans `rapports/` pendant l'essai, il le voit et devient rouge). `--reel` sur USTEC : **tout est vert** (161 s).

- **Tours** : recul annoncé qui passe (AMÉLIORÉ, annonce au journal) ; recul non annoncé qui annule (AMÉLIORÉ demandé, RIEN DE MIEUX
  inscrit, champion inchangé) ; même liste représentée avec l'annonce après coup (RIEN DE MIEUX) ; quatre annonces mal faites
  refusées ; ouverture retouchée pendant le tour, et avant une reprise (PANNE) ; dix reprises avec quelque chose de changé, refusées.
- **Coupures** : le même tour est mené d'un seul tenant, puis tué net (SIGKILL) à cinq endroits et repris : au milieu du second banc ;
  quand le second banc allait écrire son rapport ; pendant la liste officielle ; pendant la fermeture, juste après le juge ; juste
  après la fermeture. Il est aussi mené en pauses, puis par deux programmes à la fois. Chaque fois, les 27 fichiers laissés
  (rapport du tour, bancs, modèles, décisions, liste officielle, journaux) sont **les mêmes octets**, et le compte d'essais est le même.
  Ce qui est mis à part : les heures et les durées, l'état git, l'empreinte d'ouverture (l'heure y entre), le champ `avant_reprise`
  qui raconte la coupure et, à deux programmes, l'ordre des lignes du compteur.
- Cet essai a trouvé un défaut, corrigé : après une coupure entre le juge et la fermeture, le rapport disait « comparaison déjà vue ».
- **Les mêmes essais sur le réel**, par la ligne de commande : un tour USTEC + NETH25 (protocole « essai »). D'un seul tenant (deux fois) ;
  tué par `kill -9` pendant le second banc puis repris par `--reprendre` ; mené par deux programmes, chacun derrière un des deux verrous
  de la machine (USTEC d'un côté, NETH25 par l'aide). Les 18 fichiers sont les mêmes octets et 51 essais sont inscrits dans tous les cas.
  À deux programmes, seul l'ordre des lignes du compteur change.
- Vérifié aussi, sur les treize indices, de décembre 2020 à novembre 2025 : le banc n'admet aucune décision les jours fériés que le juge du
  score ne compte pas. Un voisin a donc toujours les mêmes journées que le champion.

## Durées et mémoire (un fil)

**IA qui filtre des règles, « long », USTEC, arrêt avant le test** : 293 s, 1,12 Go (12 règles : 212 s, 1,12 Go). La machine était chargée.
Règles écartées faute de signaux d'apprentissage : `compression` (deux sens) pour les plis 2021, 2022 et 2023, `cassure60` pour 2021.

**La trousse, protocole « essai », variante `essai_ia`** :

| Pièce | USTEC (2 189 ordres, 6 mois) | NETH25 (93 ordres, 5 mois) | Réponse du juge |
|---|---|---|---|
| banc et liste officielle | 25 s, 0,98 Go | 6 s, 0,48 Go | liste acceptée |
| générateur | 50 s, 1,52 Go | 6 s, 0,62 Go | mêmes décisions au bit près, même liste |
| voisins du jeu (10) | 144 s, 1,55 Go | 11 s, 0,62 Go | aucun refusé |
| témoin | 81 s, 1,21 Go | 24 s, 0,52 Go | non : ne bat pas le hasard ; liste reconnue |
| rejeu au tick | 23 s, 1,00 Go | 7 s, 0,55 Go | non : score négatif ; liste reconnue |
| causalité | **1 597 s**, 1,95 Go (145 coupes, 230 essais) | 120 s, 0,72 Go (87 coupes, 101 essais) | causal, mêmes décisions, 0 écart |
| stabilité (sans la zone de contrôle) | 2 s, 0,33 Go | 2 s | non : perd de l'argent |
| relances | 0 s | 0 s | écrites |
| reproductibilité | 28 s, 0,98 Go | 10 s, 0,50 Go | identique, 0 écart ; `compare_a` rempli |

Chaque juge a rendu un vrai verdict, sans aucune panne. Les « non » sont normaux : la variante de mise au point perd de l'argent.
La causalité d'USTEC a tenu le verrou 27 minutes, plus que les 10 minutes demandées : le juge ne se découpe pas encore.

## Voisins de l'apprentissage sur le réel

USTEC, protocole « essai », 12 réglages, 24 voisins, chacun deux bancs entiers (développement et test) :
- 23 à 29 s par voisin (5 à 7 s quand le voisin ne joue plus rien), **10 minutes en tout** ; mémoire 1,0 Go pour l'apprentissage, 1,6 Go
  avec les voisins du jeu. Fait en deux fois (`--pause-apres 420`), les 19 premiers relus à la seconde.
- **Pour un champion « long »** (estimation, non mesurée) : le banc « long » d'`ia_direction` prend 263 s (B1), plus la liste officielle, soit
  5 à 6 minutes par voisin et **2 h à 2 h 30 pour 24 voisins** ; près de 4 h pour `ia_choix_du_trade` (474 s par banc). À lancer avec
  `--pause-apres 480`, relancé jusqu'au code 0. S'ajoutent les voisins du jeu (25 à 40 minutes, estimation de B1), refaits à la fin.
- Le juge de stabilité lit tout et répond non. Trois réglages sans aucun effet sont retirés et nommés (`min_trades`, `tours_max`,
  `arret`). 26 voisins acceptés, 2 refusés :
  - `num_leaves` à 34 donne exactement la liste du champion (31), alors que 28 la change. **La trousse essaie maintenant plus loin** du même côté,
    jusqu'aux 25 % que le juge admet. Sur USTEC, 35, 37 et 38 ne changent rien non plus. Le juge refuse donc ce côté, et l'étape le dit
    (code 1). Voir « à voir par le chef de projet », point 1.
  - `un_sur` à 2 et `feature_fraction` à 0,66 ne passent plus aucun ordre : deux listes vides, la seconde refusée comme copie. C'est un vrai
    « non » (le champion s'effondre) ; la trousse ne le compte plus comme une panne, et nomme ces voisins (`voisins_sans_ordre`).
- Ce champion est très fragile : selon le voisin, 0 à 5 111 ordres au lieu de 2 189.

## La causalité d'un champion « long »

Une fois le mode par morceaux du juge réuni (équipe « quater »), avec les options de découpage qu'il aura :

    python3 outils/causalite.py --generateur labo.banc.champions.etape2_USTEC:decisions --symbole USTEC \
        --periode 2021-01-01 2025-12-01 --etape 2 \
        --decisions rapports/etape2/bancs/VARIANTE/USTEC_long_decisions.npz --champion rapports/etape2/bancs/VARIANTE/USTEC_long.parquet \
        --sortie rapports/etape2/bancs/VARIANTE/pieces/USTEC_long/causalite.json

Le module `labo/banc/champions/etape2_USTEC.py` doit d'abord être écrit par `python3 -m labo.banc.pieces USTEC --variante VARIANTE
--protocole long --seulement generateur`. La trousse appelle encore `causalite.juger_fichiers` d'un seul tenant : il faudra lui faire
appeler le mode par morceaux (`faire_causalite`, une ligne) quand son interface sera connue.

## Limites

1. Coupure pendant les quelques millièmes de seconde entre l'inscription du champion dans `etat.json` et celle du tour au journal : la
   reprise le voit et refuse, en disant de remettre `etat.json` (git) puis de reprendre. Le corriger demanderait de changer un juge.
2. Un tour fermé en « PANNE » ne prête pas ses bancs au tour suivant : ils sont refaits, et comptés dans l'étape une seule fois.
3. Avec deux programmes, l'ordre des lignes du compteur dépend de qui finit le premier. Les comptes, eux, ne changent pas.
4. Les essais de coupure tuent le programme, pas la machine : une coupure de courant pendant une écriture disque n'est pas essayée.
5. `compression` ne peut servir qu'à partir du pli 2024 en « long » sur USTEC : la famille est représentée mais pèse peu.

## Ce qui reste pour la partie B2b

- Fiche du champion au format de la porte (`champion.json`), avec les pièces sous les noms que lit `outils/porte.py`.
- Liste de contrôle et ses décisions (une seule fois, regard inscrit au nom du champion), puis la stabilité complète.
- Défi (`defi.json`).
- Brancher la causalité par morceaux et répéter la trousse sur un champion « long ».

## À voir par le chef de projet

1. **Le juge de stabilité refuse un réglage qui ne change rien d'un seul côté.** Un champion parfaitement stable, mais dont un réglage
   d'apprentissage est sur un plateau d'un côté (`num_leaves` ci-dessus), ne pourra jamais être « stable » avec `--apprentissage`. Trois voies : le juge
   accepte une copie d'un seul côté quand l'autre côté change ; `bornes` est admis pour ce cas, avec la raison écrite ; ou ce réglage
   sort de la liste. Je n'ai rien déclaré à la place du juge. À trancher **avant** le gel.
2. **Le levier par indice de l'équipe « quater »** (pas encore réuni ici). Sa machine à boucles reçoit l'indice à l'ouverture
   (`ouvrir --indice`). Or un tour sur treize indices ne connaît son meilleur indice qu'après la mesure. Sans indice, le levier est
   20 et le champion porte `indice: null`, que la porte pourra refuser. À trancher à la réunion : un tour par indice, ou un tour qui
   choisit l'indice puis un autre qui le présente. Le banc plafonne déjà ses tailles sous le levier de chaque indice.
3. **Verrous** : un tour « long » dépasse les 10 minutes. Le lancer avec `--pause-apres 480`, puis `--reprendre` en boucle.
4. Les juges ou le code du banc ne doivent pas changer entre l'ouverture d'un tour et sa fin : la reprise serait refusée.
5. Les voisins de l'apprentissage ne sont pas inscrits au compteur (ils ne sont jamais candidats) : choix déjà signalé en B1, à confirmer.
6. Le protocole « essai » des indices courts a changé (août à fin décembre 2024) : les anciens chiffres « essai » de NETH25, SPN35 et CHINAH
   ne se comparent plus aux nouveaux.

## Après la relecture

Le relecteur a classé les points 1 et 6 « partiel » et trouvé six défauts. Aucun n'est infondé. D1 à D4 sont corrigés ; D5 et D6 sont dans
des juges, que cette mission n'a pas le droit de modifier : ils restent à trancher.

**D1 (important) : un recul pouvait encore s'annoncer après avoir vu le résultat.** Deux barrières :
- `etape2.officiel` inscrit la liste au compteur (genre « score », empreinte et Sharpe) avant d'écrire ou de rendre son score. La machine à
  boucles sait donc qu'elle a été vue, dans un tour ou non. La même liste n'est inscrite qu'une fois.
- À l'ouverture, un pari qui annonce un recul est comparé au compteur. Si un banc des mêmes réglages y est déjà, sur un des indices et
  protocoles demandés, seuls valent les reculs annoncés par le tour qui l'a mesuré la première fois ; sinon le tour ne s'ouvre pas (code 4).
  La comparaison ne tient compte ni du nom ni des textes de la variante, ni de l'empreinte du code : renommer ne suffit pas.
- Différence avec le remède proposé (refuser toute annonce dès qu'un banc est au compteur) : un tour honnête, qui avait annoncé son recul et
  qu'une panne a fermé, garde son annonce au tour suivant. C'est la règle que la machine à boucles applique déjà aux listes.

| Chemin du relecteur | Avant | Maintenant |
|---|---|---|
| « banc » puis « officiel » hors de tout tour, puis annonce | AMÉLIORÉ | tour non ouvert ; par des réglages réécrits : RIEN DE MIEUX |
| pause, lecture du banc, PANNE, puis annonce | AMÉLIORÉ | tour non ouvert ; sans l'annonce : RIEN DE MIEUX |
| coupé avant le juge, PANNE, puis annonce | AMÉLIORÉ | tour non ouvert ; par des réglages réécrits : RIEN DE MIEUX |
| recul annoncé dès le premier tour, coupé par une panne, même annonce | AMÉLIORÉ | AMÉLIORÉ |

**D2 : un juge qui n'a pas pu noter est une panne.** Rejeu au tick : seuls « score négatif ou nul » et « garde moins de … du score rapide » (avec
un score rapide) sont de vrais non. Causalité : « N coupes seulement » est une panne. Banc : une liste dont le verdict n'est pas OK aussi.
Ajouté de moi-même : la stabilité quand les périodes n'ont pas pu être jugées (trop peu de journées).

**D3 : les chiffres du rapport d'un banc ont leur empreinte** (`sha256_contenu`, durées mises à part). Un chiffre retouché : le banc est refait
à la reprise, et la liste officielle comme les pièces le refusent. C'est une protection contre un fichier abîmé ou retouché, pas contre
quelqu'un qui recalculerait aussi l'empreinte.

**D4 : essais ajoutés** : deux lignes du compteur effacées pendant une pause sont remises, et tout est identique à l'octet près ; un mois du
jeu de données changé fait refaire le banc.

**Essais relancés**
- `essais_banc` : TOUT EST VERT (226 vérifications, 637 s). `--reel` : TOUT EST VERT (157 s).
- Onze fautes remises exprès dans une copie, dont les deux que le relecteur voyait rester vertes : les onze font échouer le script.
- Essais du relecteur rejoués sur ce code. Ses trois chemins d'acceptation sont fermés (la suite de ce script, points 9 et 10, s'arrête sur un
  dossier que le script crée deux fois ; elle n'a pas été rejouée). Neuf tours tués au hasard et deux programmes tués : tous identiques,
  compte égal, aucun double.
- Réel, DE30 + SPN35 par la ligne de commande : tué par `kill -9` à trois moments puis repris, et mené par deux programmes à la
  fois, un verrou chacun (DE30 par le premier, SPN35 par l'aide) : 18 fichiers identiques et 51 essais à chaque fois (à deux programmes,
  l'ordre des lignes du compteur mis à part).
- Réel, trousse entière sur SPN35 : neuf étapes en code 0, dont la causalité (causal, 89 coupes, 131 s) et la reproduction (identique).
  La trousse d'USTEC et de NETH25, et les voisins de l'apprentissage, n'ont pas été relancés : leur calcul n'a pas changé.

**Ce que cela change à l'usage**
- Ouvrir le tour d'abord, toujours. Un banc lancé à la main avant l'ouverture interdit d'annoncer un recul pour ces réglages.
- `officiel` lancé à la main compte désormais un essai par liste, par exemple pour le classement des treize indices. Le témoin reçoit donc
  un essai de plus par liste notée hors comparaison : un peu plus sévère.
- Le protocole « essai » est refusé aussi par `officiel` quand le compteur est le vrai.

**Limites qui restent, trouvées en corrigeant (lues dans le code, non essayées)**
- Un bac à sable a son propre compteur : un banc « long » répété dans un bac à sable montre un résultat que le vrai compteur ignore. De même,
  `officiel --sortie` et les voisins de la stabilité ne comptent rien, exprès (D087). La règle à tenir : jamais de protocole « long » ou « court » dans
  un bac à sable avant le vrai tour de la même variante.

**À voir par le chef de projet, en plus de la liste ci-dessus**
- D5 : une liste refusée pour un recul non annoncé revient comme neuve si le risque passe de 0,005 à 0,00499. À décider avant le gel : le juge
  reconnaît-il une même suite d'ordres quelle que soit la taille ? Le banc pourrait le faire de son côté (ne pas compter `risque` dans les
  réglages comparés, une ligne), mais un vrai changement de risque ne pourrait alors plus annoncer son recul.
- D6 : confirmé par le relecteur sur SPN35 (`min_trades` 4 au lieu de 5). C'est le point 1 ci-dessus, à trancher avant le gel.
