# Vérification du moteur exact au tick contre MetaTrader 5 (rejeu en MQL5)

Rapport de l'agent « rejeu-mql5 », écrit le 18 décembre 2026.
Chaque chiffre vient d'une commande lancée dans ce conteneur. Les chiffres des essais sont dans
`rapports/etape1/verif_mt5_rejeu.json`, écrit par `python3 outils/verif_mt5.py` (lancé le 2026-12-18 à 21:36:43 UTC).
Pour les autres chiffres, la commande est donnée dans le texte.

## 1. Résumé

| Question | Réponse |
|---|---|
| Le moteur Python `labo/moteur_ticks.py` et le programme MQL5 exécuté par le testeur de MetaTrader 5 donnent-ils les mêmes trades ? | **Oui : 264 000 ordres identiques sur 264 000**, dans 22 essais. Même état, mêmes instants, mêmes prix. Les prix sont même identiques au bit près. Statut : **IDENTIQUE**. |
| Avec quel MetaTrader 5 ? | Build 6415 (terminal et agent de test), sous Wine, hors ligne, sans compte. |
| Est-ce la simulation d'ordres officielle de MT5 qui a été vérifiée ? | **Non.** Elle refuse de démarrer sans compte. Ce qui tourne dans MT5 est une deuxième écriture des règles, faite par nous en MQL5. |
| Des défauts trouvés dans `labo/moteur_ticks.py` ? | Aucun qui change ce résultat. Cinq remarques au §7, dont une sur des fichiers de ticks de US30 qui ne sont pas dans l'ordre du temps. Rien n'a été modifié. |

En clair : les règles écrites dans le moteur Python sont bien calculées comme elles sont écrites.
Une deuxième écriture, faite à part, dans un autre langage, compilée par le vrai MetaEditor et
exécutée par le testeur de MT5, tombe sur les mêmes trades. Cela ne prouve pas que ces règles sont
celles du vrai testeur de MT5. Cette question reste ouverte. Elle ne peut être fermée que sur le PC
du propriétaire, avec un compte (§8).

## 2. Ce qui a été vérifié exactement

1. **Compilation.** `outils/mt5/VerifMoteur.mq5` est compilé par le vrai MetaEditor (build 6415)
   avec `outils/mt5/compiler.sh`. Résultat écrit par MetaEditor : `Result: 0 errors, 0 warnings, 1488 ms elapsed, cpu='X64 Regular'`.
2. **Exécution.** Le programme compilé (`VerifMoteur.ex5`, 18 428 octets) est exécuté par le
   testeur de stratégie de MetaTrader 5 en mode « calculs mathématiques » (Model=3), lancé par
   `outils/mt5/tester.sh --modele 3`. Ligne du journal : `MetaTrader 5 x64 build 6415 started for MetaQuotes Ltd.`.
3. **Mêmes données des deux côtés.** Le moteur Python reçoit des tableaux de ticks et d'ordres. Les
   mêmes tableaux sont écrits dans deux fichiers binaires que l'EA relit. La dernière ligne du CSV de
   l'EA (`FIN`) donne le nombre de ticks lus, le nombre d'ordres, la latence et la distance minimale :
   le script refuse l'essai si ces valeurs ne sont pas celles qu'il a envoyées.
4. **Comparaison ordre par ordre.** Pour chaque ordre : état identique, instant d'entrée identique
   (à la milliseconde), instant de sortie identique, prix d'entrée, prix de sortie et prix de référence
   identiques à 1e-9 près. Résultat : 264 000 ordres identiques sur 264 000.
   En plus : les trois prix ont exactement les mêmes 64 bits pour 264 000 ordres, et le nombre
   écrit en décimal par l'EA redonne les mêmes bits pour 264 000 ordres.
5. **Autres égalités.** La raison de non-exécution est la même pour 264 000 ordres (pas de tick
   dans la minute, distance trop petite, niveau déjà atteint). Le total rendu par `OnTester` est égal
   au bit près au total recalculé en Python dans 22 essais sur 22.
6. **Toutes les règles sont passées par l'essai.** Le §5.3 compte les ordres passés par chaque cas.
   Le §5.4 montre que, si on change une règle, la comparaison le voit : 23 règles
   changées sur 23 sont vues.
7. **Les ordres de la famille `verif_moteur` sont ceux de `outils/verif_moteur.py`** (§5.5).

Le moteur vérifié est le fichier `labo/moteur_ticks.py` dont l'empreinte sha256 est
`e09917fbdaac7ba5524d7e893935bc39de1e14ffbc7978cb2e8465478dabf9d6`. Celle du fichier MQL5 est `0015965df5d21e347736e7a62c7113bea848451c2728d9979f86e4c3be0902e0`.

## 3. Ce qui n'a PAS été vérifié

1. **La simulation d'ordres officielle du testeur MT5** (modes 0, 1, 2 et 4, ceux qui passent de
   vrais ordres). Elle refuse de démarrer sans compte, voir `docs/recherche/mt5_linux.md` §6.
   Essai refait le 18/12/2026 à 21:48 avec cet EA :
   `outils/mt5/tester.sh --expert 'ScalpIA\mt5\VerifMoteur' --modele 4 --symbole ESSAI_SC --du 2025.01.06 --au 2025.01.10`
   (avec un dossier de sortie hors du dépôt) rend le code 3 et le journal dit `tester not started because the account is not specified`.
2. Donc **personne n'a encore vérifié que le vrai testeur applique ces règles**. La phrase en tête
   de `labo/moteur_ticks.py` (« Règles identiques à celles du testeur MT5 en mode chaque tick basé
   sur des ticks réels avec délai d'exécution ») reste une affirmation non vérifiée. Les points à
   contrôler en premier sont au §8.
3. **Une règle fausse serait recopiée des deux côtés.** L'EA a été écrit d'après le code Python et
   ses commentaires. Si une règle ne correspond pas à ce que fait le vrai MT5, les deux programmes se
   trompent de la même façon et cet essai ne le voit pas. Il voit les erreurs de programmation, pas
   les erreurs de règle.
4. **Les arrondis sont recopiés aussi.** L'EA calcule les prix avec les mêmes opérations que le
   moteur Python, pour retrouver les mêmes nombres au bit près. Quand un prix tombe pile sur un
   niveau, les deux programmes prennent donc la même décision, même quand cette décision dépend d'un
   arrondi (§7.2). Un EA réel, qui travaille sur des prix arrondis au pas de cotation, pourrait
   décider autrement sur ces ordres.
5. **Le reste du projet.** Le moteur rapide `labo/moteur.py` (vérifié à part par
   `outils/verif_moteur.py`), les coûts qui ne sont pas dans ce moteur (commission, swap), le futur
   EA `ScalpIA.mq5`, et MetaTrader 5 sous Windows (ici il tourne sous Wine).
6. **Les autres mois.** Les essais du rapport portent sur trois mois réels et sur des ticks fabriqués.
   Deux autres mois ont été essayés à part (§5.6). La commande du §6 marche pour tout mois de la zone
   de recherche.

## 4. Comment l'essai est fait

### 4.1 Les fichiers

| Fichier | Rôle |
|---|---|
| `outils/mt5/VerifMoteur.mq5` (+ `.ex5`) | L'EA. Il lit les ticks et les ordres, simule chaque ordre, écrit un CSV, rend un total par `OnTester`. Ce n'est pas un robot de trading. |
| `outils/verif_mt5.py` | Prépare les ticks et les ordres, lance le moteur Python, écrit les fichiers, compile l'EA, lance le testeur, compare, écrit le rapport. |
| `rapports/etape1/verif_mt5_rejeu.json` | Le rapport : par essai, nombre d'ordres, nombre d'ordres identiques, 20 premiers écarts s'il y en a, durées, build de MT5 ; champ `statut`. |

Formats échangés (dans `Common\Files\scalpia` du terminal, effacés à la fin de l'essai) :

- **ticks** : 24 octets par tick = temps en millisecondes (entier 64 bits), prix milieu (double),
  demi-spread (double). Bid = milieu − demi, ask = milieu + demi.
- **ordres** : 48 octets par ordre = minute de décision en secondes, sens (+1 achat, −1 vente),
  distance de l'objectif, distance du stop (doubles, en points), durée maximale en secondes
  (0 = aucune), instant limite en secondes.
- **résultats** : CSV, une ligne par ordre : numéro, état, raison de non-exécution, instant et prix
  d'entrée, instant et prix de sortie, prix de référence. Chaque prix est écrit deux fois : en décimal
  avec 17 chiffres, et sous forme de ses 64 bits en hexadécimal. Dernière ligne `FIN`.

### 4.2 Les règles réécrites en MQL5

Chaque ordre est simulé seul, sans lien avec les autres. Les sept règles sont écrites en tête de
`VerifMoteur.mq5`. En résumé :

1. Décision au premier tick de la minute, s'il arrive moins de 60 secondes après son début. Sinon pas d'ordre.
2. Prix de référence = cotation de ce tick (ask pour un achat, bid pour une vente). Objectif et stop
   sont comptés depuis ce prix. Si une distance est plus petite que la distance minimale : pas d'ordre.
3. L'ordre arrive « latence » millisecondes après le tick de décision. Il est exécuté à la cotation en
   vigueur à cet instant (dernier tick dont l'heure est inférieure ou égale). L'heure d'entrée notée
   est l'heure du tick de décision plus la latence.
4. Refus : si à cette cotation l'objectif ou le stop est déjà atteint (à la distance minimale près),
   l'ordre n'est pas exécuté.
5. Ensuite, à chaque tick : d'abord le stop (prix au niveau du stop ou au-delà, sortie au prix du
   tick), sinon l'objectif (seulement si le prix l'a strictement dépassé, sortie au prix de l'objectif).
6. Sortie au temps : au premier tick à partir de l'échéance (durée maximale comptée depuis le début
   de la minute, ou instant limite), la sortie est décidée. Elle est exécutée « latence »
   millisecondes plus tard, à la cotation en vigueur. Entre-temps le stop et l'objectif restent actifs.
7. Fin des données : une position encore ouverte est fermée à la cotation du dernier tick.

### 4.3 Une écriture vraiment différente

Le moteur Python prend chaque ordre, cherche son premier tick par dichotomie, puis avance dans le
tableau des ticks. L'EA fait l'inverse : il lit les ticks un par un, dans l'ordre du temps, comme un
EA qui reçoit `OnTick`. À chaque tick il fait avancer chaque ordre d'une étape à la suivante :
attend sa minute, ordre d'entrée en route, position ouverte, ordre de sortie en route, terminé.
Une erreur d'indice dans l'un n'a aucune raison de se retrouver dans l'autre.

Seuls les calculs de prix sont écrits sous la même forme des deux côtés (bid = milieu − demi,
niveau = prix de référence ± distance), pour obtenir les mêmes arrondis.

### 4.4 Trois familles d'essais

| Famille | Ticks | Ordres | À quoi elle sert |
|---|---|---|---|
| `verif_moteur` | Ticks réels du mois, demi-spread annoncé du courtier (constant). | Les mêmes que `outils/verif_moteur.py` : même graine (20261218), objectifs et stops de 2 à 40 spreads, durées de 2 minutes à 1 heure, pas d'instant limite, distance minimale 0. | C'est l'essai demandé : le moteur dans son usage normal. |
| `couverture` | Les mêmes ticks réels, avec le demi-spread horaire du modèle de coûts (scénario « base »). | Tirés au hasard pour passer partout : distance minimale d'environ 0,75 spread, instants limites, durées de 0 et de 20 secondes, minutes sans tick, ordres avant le premier tick et après le dernier, ordres en double, fichier non trié. | Les branches que la première famille ne touche jamais. |
| `artificiel` | 300 000 ticks fabriqués : heures sur une grille de 250 ms, beaucoup de ticks à la même milliseconde, trous jusqu'à 3 minutes, prix sur une grille de 0,25 point. | Distances sur la grille des prix, durées de 0 à 600 secondes, instants limites. | Les égalités exactes : tick pile à l'heure d'une échéance, prix pile sur un stop ou sur un objectif. Sur des ticks réels ces cas sont rares ou absents. |

Mois réels du rapport : USTEC 2025-04 (14 369 917 ticks), US500 2024-08 (1 015 440 ticks)
et DE30 2025-10 (1 800 743 ticks), tous dans la zone de recherche (avant 2025-12). Le script
refuse, avant de commencer, tout mois qui n'est pas dans cette zone. Chaque essai a 12 000 ordres. Chaque famille est jouée
avec les latences 250, 0 et 1000 ms ; la famille artificielle a un essai de plus (250 ms, distance
minimale 0).

Les ticks sont préparés comme dans `outils/verif_moteur.py` : même lecture
(`labo.donnees.acces.lire_ticks`), même filtre, prix milieu = (bid + ask) / 2. Une seule différence :
si un fichier a des ticks qui ne sont pas dans l'ordre du temps, le script les trie d'abord (§7.1).
Le script vérifie aussi que les secondes qui ont un tick sont celles de la couche S1 du projet :
c'est le cas pour les trois mois.

### 4.5 Les contre-épreuves

Un essai qui dit toujours « identique » ne vaut rien. Le script change donc une règle à la fois dans
une copie en mémoire du moteur Python (le fichier n'est jamais touché) et compare cette copie au
résultat de MT5. Il y a 23 règles changées, par exemple « l'objectif sort dès qu'il est
touché » ou « un tick à l'heure exacte d'arrivée de l'ordre ne compte pas ». Si une règle changée ne
produisait aucune différence, ce serait une règle que les essais ne vérifient pas.

## 5. Résultats

### 5.1 Les 22 essais

| Symbole | Mois | Famille | Latence (ms) | Distance minimale (points) | Ticks | Ordres | Identiques | Exécutés | Total des gains (points) | Calcul dans MT5 (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| USTEC | 2025-04 | verif_moteur | 250 | 0 | 14 369 917 | 12 000 | 12 000 | 11 491 | -9 391,1850 | 0,289 |
| USTEC | 2025-04 | verif_moteur | 0 | 0 | 14 369 917 | 12 000 | 12 000 | 11 998 | -9 898,9750 | 0,225 |
| USTEC | 2025-04 | verif_moteur | 1000 | 0 | 14 369 917 | 12 000 | 12 000 | 11 002 | -8 940,0200 | 0,370 |
| USTEC | 2025-04 | couverture | 250 | 0,625 | 14 369 917 | 12 000 | 12 000 | 6 587 | -7 398,3700 | 0,241 |
| USTEC | 2025-04 | couverture | 0 | 0,625 | 14 369 917 | 12 000 | 12 000 | 6 704 | -7 466,8650 | 0,236 |
| USTEC | 2025-04 | couverture | 1000 | 0,625 | 14 369 917 | 12 000 | 12 000 | 6 350 | -7 264,5000 | 0,231 |
| US500 | 2024-08 | verif_moteur | 250 | 0 | 1 015 440 | 12 000 | 12 000 | 11 919 | -4 926,4300 | 0,101 |
| US500 | 2024-08 | verif_moteur | 0 | 0 | 1 015 440 | 12 000 | 12 000 | 12 000 | -4 946,1600 | 0,108 |
| US500 | 2024-08 | verif_moteur | 1000 | 0 | 1 015 440 | 12 000 | 12 000 | 11 777 | -4 871,3450 | 0,112 |
| US500 | 2024-08 | couverture | 250 | 0,25 | 1 015 440 | 12 000 | 12 000 | 6 820 | -3 304,1500 | 0,086 |
| US500 | 2024-08 | couverture | 0 | 0,25 | 1 015 440 | 12 000 | 12 000 | 6 859 | -3 311,9450 | 0,088 |
| US500 | 2024-08 | couverture | 1000 | 0,25 | 1 015 440 | 12 000 | 12 000 | 6 765 | -3 284,7200 | 0,088 |
| DE30 | 2025-10 | verif_moteur | 250 | 0 | 1 800 743 | 12 000 | 12 000 | 11 910 | -16 669,0300 | 0,117 |
| DE30 | 2025-10 | verif_moteur | 0 | 0 | 1 800 743 | 12 000 | 12 000 | 11 994 | -16 675,2100 | 0,108 |
| DE30 | 2025-10 | verif_moteur | 1000 | 0 | 1 800 743 | 12 000 | 12 000 | 11 825 | -16 585,5600 | 0,114 |
| DE30 | 2025-10 | couverture | 250 | 1 | 1 800 743 | 12 000 | 12 000 | 6 761 | -13 731,9825 | 0,099 |
| DE30 | 2025-10 | couverture | 0 | 1 | 1 800 743 | 12 000 | 12 000 | 6 797 | -13 743,4175 | 0,127 |
| DE30 | 2025-10 | couverture | 1000 | 1 | 1 800 743 | 12 000 | 12 000 | 6 749 | -13 760,3625 | 0,106 |
| ARTIFICIEL | aucun | artificiel | 250 | 0,25 | 300 000 | 12 000 | 12 000 | 5 404 | -2 973,0000 | 0,061 |
| ARTIFICIEL | aucun | artificiel | 0 | 0,25 | 300 000 | 12 000 | 12 000 | 5 452 | -3 020,7500 | 0,055 |
| ARTIFICIEL | aucun | artificiel | 1000 | 0,25 | 300 000 | 12 000 | 12 000 | 5 293 | -2 888,0000 | 0,086 |
| ARTIFICIEL | aucun | artificiel | 250 | 0 | 300 000 | 12 000 | 12 000 | 6 930 | -3 796,5000 | 0,059 |
| **Total** | | | | | 104 316 600 | **264 000** | **264 000** | 189 387 | | 3,1 |

« Exécutés » : ordres exécutés par les deux programmes (les autres ont l'état 0 des deux côtés).
« Total des gains » : somme, en points, de sens × (prix de sortie − prix d'entrée). C'est la valeur
rendue par `OnTester`. Elle est négative parce que les ordres sont tirés au hasard et paient le spread.

Par famille : `verif_moteur` 108 000 ordres, `couverture` 108 000 ordres, `artificiel` 48 000
ordres, tous identiques. Aucun écart n'est listé dans le rapport.

L'essai complet a été lancé deux fois de suite (à 21:20 puis à 21:36 UTC) : mêmes nombres et mêmes
totaux dans les deux cas, seules les durées changent.

### 5.2 Durées

- Essai complet : 434,3 secondes, dont 9,6 s de compilation.
- Un lancement du testeur : de 16,1 à 20,2 s (381,9 s pour les 22).
  Presque tout ce temps est le démarrage et l'arrêt de MetaTrader 5 sous Wine.
- Calcul de l'EA dans MT5 : de 0,055 à 0,370 s par essai, 3,1 s en tout pour
  104 316 600 ticks rejoués.
- Moteur Python : 0,2 s en tout pour les 22 essais.

### 5.3 Les cas rencontrés

Nombre d'ordres passés par chaque cas, d'après le résultat du moteur Python (somme des essais de
chaque famille). Tous ces ordres sont identiques dans MT5.

| Cas | verif_moteur | couverture | artificiel | Total |
|---|---:|---:|---:|---:|
| sortie à l'objectif (état 1) | 34 917 | 18 165 | 3 286 | 56 368 |
| sortie au stop (état 2) | 46 792 | 20 415 | 4 634 | 71 841 |
| … dont stop touché exactement (prix du tick égal au stop) | 255 | 143 | 3 376 | 3 774 |
| sortie à la durée maximale (état 4) | 24 207 | 12 279 | 10 277 | 46 763 |
| sortie à l'instant limite (état 5) | 0 | 9 152 | 4 834 | 13 986 |
| … dont instant limite et fin de la durée au même instant | 0 | 4 060 | 3 438 | 7 498 |
| sorties au temps décidées sur un tick à l'heure exacte de l'échéance | 9 | 12 | 782 | 803 |
| stop ou objectif déclenché pendant le délai de la sortie au temps | 170 | 266 | 719 | 1 155 |
| position encore ouverte au dernier tick (état 6) | 0 | 381 | 48 | 429 |
| ordre d'entrée encore en route au dernier tick | 0 | 13 | 16 | 29 |
| ordre de sortie encore en route au dernier tick | 0 | 24 | 32 | 56 |
| ordre non exécuté (état 0) | 2 084 | 47 608 | 24 921 | 74 613 |
| … pas de tick dans la minute de décision | 0 | 10 266 | 7 768 | 18 034 |
| … … dont premier tick exactement 60 s après le début de la minute | 0 | 0 | 124 | 124 |
| … objectif ou stop plus près que la distance minimale | 0 | 20 436 | 5 718 | 26 154 |
| … objectif ou stop déjà atteint au moment de l'exécution | 2 084 | 16 906 | 11 435 | 30 425 |
| décision sur un tick à l'heure exacte du début de la minute | 297 | 261 | 2 624 | 3 182 |
| décision sur un tick suivi d'un autre tick à la même milliseconde | 4 398 | 3 729 | 5 344 | 13 471 |
| exécution à une autre cotation que celle de la décision | 37 450 | 20 102 | 11 054 | 68 606 |
| exécution avec un tick à l'heure exacte d'arrivée de l'ordre | 1 743 | 927 | 7 128 | 9 798 |

### 5.4 Les contre-épreuves

Nombre d'ordres qui ne sont plus identiques à MT5 quand on change une règle dans la copie du moteur
Python (somme des 22 essais).

| Règle changée dans la copie du moteur Python | Ordres qui ne sont plus identiques à MT5 | verif_moteur | couverture | artificiel |
|---|---:|---:|---:|---:|
| l'objectif sort dès qu'il est touché, sans être dépassé | 2 627 | 222 | 92 | 2 313 |
| l'objectif est exécuté au prix du tick au lieu de son propre prix | 56 197 | 34 842 | 18 069 | 3 286 |
| le stop ne sort que s'il est dépassé, pas s'il est seulement touché | 3 774 | 255 | 143 | 3 376 |
| le stop est exécuté à son propre prix au lieu du prix du tick | 67 811 | 46 296 | 20 257 | 1 258 |
| un tick à l'heure exacte du début de la minute ne compte pas | 2 117 | 271 | 182 | 1 664 |
| un premier tick exactement 60 secondes après le début est accepté | 64 | 0 | 0 | 64 |
| objectif et stop comptés depuis le prix d'exécution, pas depuis le prix de référence | 69 938 | 39 006 | 21 708 | 9 224 |
| l'ordre d'entrée est exécuté à la cotation du tick de décision | 132 321 | 71 989 | 41 822 | 18 510 |
| un tick à l'heure exacte d'arrivée de l'ordre d'entrée ne compte pas | 9 185 | 1 746 | 975 | 6 464 |
| l'heure d'entrée notée est celle du tick et non l'heure d'arrivée de l'ordre | 120 691 | 69 639 | 39 873 | 11 179 |
| l'ordre est exécuté même si l'objectif ou le stop est déjà atteint | 30 425 | 2 084 | 16 906 | 11 435 |
| le refus à l'exécution demande un niveau dépassé, pas seulement touché | 3 214 | 6 | 11 | 3 197 |
| le refus à l'exécution oublie la distance minimale | 9 189 | 0 | 6 883 | 2 306 |
| une distance égale à la distance minimale est refusée | 1 788 | 0 | 0 | 1 788 |
| la durée maximale est comptée depuis le tick de décision, pas depuis le début de la minute | 23 040 | 11 918 | 5 814 | 5 308 |
| si la durée maximale et l'instant limite tombent au même instant, c'est la durée qui est notée | 7 498 | 0 | 4 060 | 3 438 |
| un tick à l'heure exacte de l'échéance ne décide pas la sortie | 803 | 9 | 12 | 782 |
| la sortie au temps est exécutée à la cotation du tick où elle est décidée | 42 217 | 16 171 | 14 364 | 11 682 |
| un tick à l'heure exacte d'arrivée de l'ordre de sortie ne compte pas | 3 968 | 340 | 310 | 3 318 |
| l'heure de sortie au temps notée est celle du tick et non l'heure d'arrivée de l'ordre | 37 793 | 16 105 | 14 204 | 7 484 |
| le stop n'est plus surveillé entre la décision de sortie et son exécution | 801 | 89 | 171 | 541 |
| l'objectif n'est plus surveillé entre la décision de sortie et son exécution | 354 | 81 | 95 | 178 |
| la position encore ouverte au dernier tick est fermée au prix milieu | 429 | 0 | 381 | 48 |

Les 23 règles changées sont vues (23 sur 23). La moins visible change encore
64 ordres. Deux règles ne sont vues que par la famille artificielle (le premier tick
exactement 60 secondes après le début de la minute, et la distance égale à la distance minimale) :
sans cette famille, elles ne seraient pas vérifiées.

### 5.5 Recoupement avec `outils/verif_moteur.py`

Si les ticks et les ordres sont les mêmes que ceux de `outils/verif_moteur.py`, le moteur exact doit
exécuter le même nombre d'ordres que dans ses rapports (`rapports/etape1/verif_moteur_<SYMBOLE>_<MOIS>.json`).

| Symbole et mois | Latence (ms) | Exécutés d'après le rapport de `outils/verif_moteur.py` | Exécutés ici |
|---|---:|---:|---:|
| US500 2024-08 | 250 | 11 919 | 11 919 |
| US500 2024-08 | 0 | 12 000 | 12 000 |
| US500 2024-08 | 1000 | 11 777 | 11 777 |
| DE30 2025-10 | 250 | 11 910 | 11 910 |
| DE30 2025-10 | 0 | 11 994 | 11 994 |
| DE30 2025-10 | 1000 | 11 825 | 11 825 |

Il n'y a pas de rapport pour USTEC 2025-04. La fonction `outils.verif_moteur.verifier("USTEC", "2025-04")`
a donc été appelée en mémoire (elle n'écrit aucun fichier) : elle rend 12 000 ordres, 14 369 917 ticks
et 11 491, 11 998 et 11 002 ordres exécutés par le moteur exact à 250, 0 et 1000 ms. Ici :
11 491, 11 998 et 11 002.

### 5.6 Essais faits à part (ils ne sont pas dans le rapport)

| Essai | Commande | Résultat |
|---|---|---|
| Un mois dont le fichier n'est pas dans l'ordre du temps (§7.1) | `python3 outils/verif_mt5.py US30 2025-10 --familles verif_moteur,couverture --sortie /tmp/us30.json` | 72 000 ordres identiques sur 72 000 (6 essais). Le script annonce le recul du temps et trie les ticks. Sans la famille artificielle, 20 règles changées sur 23 sont vues. |
| Un indice de la deuxième source de données (Alpari) | `python3 outils/verif_mt5.py NETH25 2024-08 --latences 250 --familles verif_moteur,couverture --sortie /tmp/neth25.json` | 24 000 ordres identiques sur 24 000 (2 essais). 12 000 ordres exécutés à 250 ms, comme dans le rapport de `outils/verif_moteur.py`. |
| Le script sait-il dire non ? Moteur Python faussé exprès (latence + 1 ms) dans une copie en mémoire, 2 000 ordres | petit script de l'agent, hors du dépôt | Statut ECARTS, 18 ordres identiques sur 2 000, 20 écarts listés, code retour 1. Un écart d'une milliseconde sur une heure est donc vu. |
| MetaTrader 5 introuvable | `MT5_RACINE=/dossier/vide python3 outils/verif_mt5.py US500 2024-08 --sortie /tmp/echec.json` | Statut ECHEC, code retour 2, message « lancez d'abord outils/mt5/installer_mt5.sh ». |
| Mois hors de la zone de recherche | `python3 outils/verif_mt5.py USTEC 2025-12 --sortie /tmp/refus.json`, puis la même avec `2026-06` | Refus avant tout travail, code retour 2, aucun fichier écrit, rien d'ajouté au registre du scellé. |

## 6. Commandes pour refaire l'essai

```
cd /home/user/Iabotf

# seulement si /opt/mt5_scalpia n'existe plus (3 minutes) :
outils/mt5/installer_mt5.sh

# tout l'essai (7 minutes) : USTEC 2025-04, US500 2024-08, DE30 2025-10, puis les ticks artificiels
python3 outils/verif_mt5.py ; echo "code retour = $?"

# un seul symbole et un seul mois (zone de recherche : avant 2025-12), rapport écrit ailleurs
python3 outils/verif_mt5.py USTEC 2025-04 --sortie /tmp/verif_mt5_USTEC_2025-04.json

# compiler l'EA seul
outils/mt5/compiler.sh outils/mt5/VerifMoteur.mq5
```

Code retour : 0 = IDENTIQUE (tous les ordres de tous les essais), 1 = ECARTS, 2 = ECHEC (un essai
n'a pas pu tourner, ou mauvais usage).

Options : `--n 12000` (ordres par essai), `--latences 250,0,1000`,
`--familles verif_moteur,couverture,artificiel`, `--sortie fichier.json`, `--travail dossier`,
`--garder-fichiers` (ne pas effacer les fichiers de ticks et d'ordres), `--sans-contre-epreuves`.

Où regarder : le rapport `rapports/etape1/verif_mt5_rejeu.json`. Pour chaque essai, le dossier
`/opt/mt5_scalpia/rapports/verif_mt5/<nom de l'essai>/` garde `journal.txt` (lignes de MetaTrader 5,
dont la ligne `VERIF …` de l'EA et `OnTester result`) et `fichiers_ea/<nom>.csv` (le CSV de l'EA).

Attention : `--sortie` vaut par défaut le rapport officiel. Pour un essai partiel, donner un autre
fichier, sinon le rapport officiel est remplacé.

## 7. Remarques sur le moteur et sur les données

Rien n'a été modifié dans `labo/moteur_ticks.py` ni dans `outils/verif_moteur.py`. Aucune de ces
remarques ne crée d'écart entre le moteur Python et l'EA : les deux reçoivent les mêmes ticks et
font les mêmes calculs.

### 7.1 Des fichiers de ticks de US30 ne sont pas dans l'ordre du temps

- **Le défaut.** `labo/moteur_ticks.py` suppose que les ticks sont dans l'ordre du temps (recherche
  par dichotomie lignes 29 à 36, puis avance dans le tableau lignes 49, 69 et 103). Il ne le vérifie
  pas. `outils/verif_moteur.py` (lignes 40 à 42) lui donne les ticks du fichier sans les trier, alors
  que la couche S1 est construite sur des ticks triés (`labo/donnees/convertir.py`).
- **Exemple.** US30 2025-10, 7 034 407 ticks lus : après le tick du 29/10/2025 à 23:59:59,416 UTC
  (1761782399416 ms) vient un tick du 26/10/2025 à 22:00:02,331 UTC (1761516002331 ms), soit un recul
  de 266 397 085 ms. Un bloc de ticks n'est donc pas à sa place dans le fichier : 648 681 ticks viennent après
  ce recul, dont 5 822 sont plus anciens que le tick d'avant le recul.
- **Effet mesuré.** Sur les 12 000 ordres de `outils/verif_moteur.py`, 69 ordres changent de résultat
  à 0 ms et à 250 ms de latence, et 66 à 1000 ms, selon que les ticks sont triés ou non. À 250 ms le
  moteur exact exécute 11 839 ordres sans tri et 11 906 avec tri (11 933 et 12 000 à 0 ms ; 11 725
  et 11 789 à 1000 ms). Le rapport `rapports/etape1/verif_moteur_US30_2025-10.json` contient 11 839,
  11 933 et 11 725 : il a été calculé sur des ticks non triés.
- **Étendue.** D'après les fichiers de contrôle `donnees/s1/*/*.json` (champ `hors_ordre`), 3 fichiers
  mensuels sur les 823 de la zone de recherche (tous indices confondus) sont touchés : US30 2025-03,
  2025-04 et 2025-10, un recul chacun.
- **Ce que fait `outils/verif_mt5.py`.** Il trie les ticks (tri stable) avant le filtre, comme
  `labo/donnees/convertir.py`, et il l'écrit dans le rapport. L'EA, lui, refuse un fichier dont le
  temps recule.
- **Correction possible (non faite).** Trier les ticks dans `outils/verif_moteur.py` avant le filtre,
  et faire refuser par `simuler_ticks` un tableau de temps qui recule.

### 7.2 Quand un prix tombe pile sur un niveau, la décision dépend parfois de l'arrondi

- **Le défaut.** Les comparaisons `c2 <= niv_sl`, `c2 > niv_tp`, `c2 >= niv_sl` et `c2 < niv_tp`
  (lignes 78, 84, 91, 97, 115, 121, 128 et 134) portent sur des nombres à virgule calculés par deux
  chemins différents. Quand le prix est exactement égal au niveau en décimal, les deux nombres peuvent
  différer d'un cheveu, dans un sens ou dans l'autre.
- **Exemple.** US500 2024-08, latence 250 ms, ordre n° 778 des 12 000 ordres de la famille
  `verif_moteur` (achat, minute 1722584040, objectif à 0,96 point). En décimal exact : prix de
  référence = 5395,025 + 0,16 = 5395,185 ; objectif = 5396,145 ; bid du tick de 1722584198622 ms =
  5396,305 − 0,16 = 5396,145. L'objectif est touché, pas dépassé : d'après la règle, pas de sortie.
  En nombres à virgule, l'objectif vaut 5396.1449999999995 et le bid le dépasse de 9,1e-13 : le moteur
  sort à l'objectif sur ce tick.
- **Effet mesuré** (moteur tel quel contre une copie en mémoire qui applique la règle avec une
  tolérance de 1e-9, 12 000 ordres, 250 ms) :

  | Mois | Demi-spread | Ordres dont le résultat change | Dont issue différente | Écart sur le gain total |
  |---|---|---:|---:|---:|
  | US500 2024-08 | annoncé | 121 (1,01 %) | 10 | +16,710 points = +0,00435 spread par ordre |
  | US500 2024-08 | horaire « base » | 129 (1,07 %) | 5 | −3,725 points = −0,00097 spread par ordre |
  | USTEC 2025-04 | annoncé | 0 | 0 | 0 |
  | USTEC 2025-04 | horaire « base » | 75 (0,62 %) | 5 | +24,285 points = +0,00253 spread par ordre |
  | DE30 2025-10 | annoncé et « base » | 0 | 0 | 0 |

  Détail pour US500 2024-08 (demi-spread annoncé) : pour 90 ordres, un prix pile sur l'objectif change
  le résultat, et le moteur le compte comme dépassé 25 fois ; pour 160 ordres, un prix pile sur le stop
  change le résultat, et le moteur le compte comme non touché 96 fois.
- **Gravité.** Faible : au plus 0,0044 spread par ordre sur ces mois, loin de la tolérance de
  0,05 spread de `labo/config/moteur.json`. Mais environ 1 % des ordres de US500 ont une issue décidée
  par l'arrondi et non par la règle.
- **Correction possible (non faite).** Comparer avec une petite tolérance, ou calculer les prix en
  nombres entiers de centièmes de point.

### 7.3 Dépassement d'entier si l'instant limite est très grand

- **Le défaut.** Ligne 62, `t_fin = t_limite[k] * 1000` : au-delà de 9 223 372 036 854 775 secondes
  (`np.iinfo(np.int64).max // 1000`), le produit dépasse 64 bits et devient négatif, sans message.
- **Exemple.** 6 ticks espacés d'une seconde, prix plat, un achat avec objectif et stop à 50 points,
  sans durée maximale. Avec la valeur par défaut du moteur exact (`max // 4000`, ligne 161) : état 6,
  fin des données. Avec `t_limite = np.iinfo(np.int64).max // 2`, qui est la valeur « pas de limite »
  du moteur rapide (`labo/moteur.py`, ligne 291), le produit vaut −1000 : la position sort à l'état 5
  dès le premier tick après l'entrée (1000 ms après).
- **Gravité.** Aucun effet aujourd'hui : d'après une recherche de `t_limite` dans `labo/*.py` et
  `outils/*.py`, aucun script ne passe cette valeur au moteur exact (les instants limites passés sont de
  vraies heures). C'est un piège pour plus tard.

### 7.4 Ordre décidé tout à la fin des données

- **Le cas.** Lignes 47 à 61 et 141 à 144. Si les données s'arrêtent avant l'arrivée de l'ordre
  d'entrée, l'ordre est quand même exécuté, à la cotation du dernier tick, avec une heure d'entrée
  placée après ce tick. La position est aussitôt fermée à l'état 6, à l'heure du dernier tick.
- **Exemple.** 3 ticks, décision sur le dernier, latence 250 ms : heure d'entrée 1700000040250 ms,
  heure de sortie 1700000040000 ms. La sortie est notée 250 ms avant l'entrée, et le trade perd
  exactement le spread.
- **Gravité.** Très faible : seulement les ordres décidés dans les dernières millisecondes d'un
  fichier (au plus 29 ordres sur les 264 000 des essais, où des ordres sont placés
  exprès à la fin des données).

### 7.5 Trois choix du moteur à connaître (ce ne sont pas des erreurs)

- **Latence 0 et ticks à la même milliseconde.** Le prix de référence est celui du premier tick de la
  milliseconde, l'exécution se fait au dernier (ligne 49, `t[ie + 1] <= cible`). Exemple : deux ticks
  à la même milliseconde, prix milieu 100 puis 103, demi-spread 0,5 : prix de référence 100,5, prix
  d'entrée 103,5. Dans les essais à latence 0 : 323 sur 11 998 ordres exécutés pour USTEC 2025-04,
  11 sur 12 000 pour US500 2024-08, 1 124 sur 11 994 pour DE30 2025-10 (9,4 %).
- **Ordre refusé quand un niveau est déjà atteint** (lignes 53 à 58). Cette règle n'est pas écrite
  dans le texte en tête du fichier. Le moteur rapide fait autrement : il ouvre et ferme aussitôt la
  position. Nombre d'ordres refusés sur 12 000, famille `verif_moteur`, à 0, 250 et 1000 ms :
  USTEC 2025-04 2, 509 et 998
  (8,3 % à 1000 ms) ; US500 2024-08 0, 81 et
  223 ; DE30 2025-10 6, 90 et 175.
- **Objectif seulement s'il est strictement dépassé, stop dès qu'il est touché.** Si le vrai MT5
  déclenche l'objectif dès que le prix le touche, le nombre d'ordres concernés est petit. Par essai de
  12 000 ordres, famille `verif_moteur` : objectif touché sans être dépassé, 23 à 24 ordres pour
  USTEC 2025-04, 50 à 51 pour US500 2024-08, 0 pour DE30 2025-10 ; stop touché
  exactement, 30 à 32, 52 à 56 et 0. Ces nombres comptent les égalités exactes en
  nombres à virgule ; le §7.2 compte aussi les égalités « à un cheveu près ».

## 8. Ce qu'il reste à faire sur le PC du propriétaire

Le test officiel demande un compte : c'est une action du propriétaire (voir `docs/recherche/mt5_linux.md` §6.5).
Une fois le terminal connecté à son compte de démonstration, il faudra lancer le testeur en mode
« chaque tick basé sur des ticks réels » avec un délai d'exécution, sur les mêmes ticks et les mêmes
ordres, et comparer avec le CSV de cet essai. Les points à regarder en premier, parce que c'est là que
le vrai testeur peut faire autrement que nos règles :

1. Quelle cotation sert à exécuter un ordre après le délai, surtout quand plusieurs ticks ont la même milliseconde.
2. L'objectif : déclenché dès qu'il est touché, ou seulement s'il est dépassé ? À quel prix ?
3. Le stop : à quel tick et à quel prix exact ?
4. Un ordre dont l'objectif ou le stop est déjà atteint à l'arrivée : refusé (comme ici) ou exécuté ?
   Et que se passe-t-il quand la distance est exactement égale à la distance minimale du courtier ?
5. La sortie au temps : à quel tick et avec quel délai ?

Tant que ce test n'est pas fait, il faut dire : « le moteur exact calcule bien ses propres règles »,
et non « le moteur exact donne les résultats du testeur MT5 ».

## 9. Fichiers livrés

| Fichier | Contenu |
|---|---|
| `outils/mt5/VerifMoteur.mq5` | Source de l'EA de rejeu (mode 3). |
| `outils/mt5/VerifMoteur.ex5` | Sa version compilée par MetaEditor build 6415. Elle est refaite à chaque lancement de `outils/verif_mt5.py`. |
| `outils/verif_mt5.py` | Le script de vérification. |
| `rapports/etape1/verif_mt5_rejeu.json` | Le rapport de l'essai complet. |
| `docs/recherche/verif_mt5.md` | Ce document. |

Hors du dépôt : les dossiers de résultats de chaque essai dans `/opt/mt5_scalpia/rapports/verif_mt5/`.
