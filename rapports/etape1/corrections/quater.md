# Corrections « quater » — juges de mérite, score, compte des regards

Fichiers corrigés : `outils/temoin.py`, `causalite.py`, `rejouer_ticks.py`, `stabilite.py`, `comparer.py`, `boucle.py`, `score.py`,
`interdits.py`, `scelle.py`, `tests_pieges.py`. `outils/reproduire.py` n'a pas changé (voir le point 0).
Aucun seuil de juge n'a bougé.

**Comment les pièges ont été vérifiés** : le nouveau `tests_pieges.py` a été lancé sur une copie complète des juges d'avant
(commit 226ca09), puis sur les juges corrigés. Ratent sur l'ancien code et passent sur le nouveau : A47, J28, F43, F44, F45, I31.

## 0. Les familles sur le code réuni — FAIT

Lancées avant toute correction, sur le commit 226ca09 :

| Famille | A | B | D | E | F | I | J |
|---|---|---|---|---|---|---|---|
| attrapés | 46/46 | 26/26 | 48/48 | 10/11 | 42/42 | 30/30 | 27/27 |

E2 rate parce que `donnees/scelle` n'est pas dans cet espace : c'est attendu. La réunion n'a donc rien cassé.

**Le piège I23, qui avait raté une fois.** La cause n'est pas une attente en secondes : c'est le dossier temporaire partagé avec les autres
batteries. `reproduire` range ses coffres à côté du projet ; pour le piège, c'est ce dossier-là. Deux défauts, reproduits un par un :

| Voisin posé exprès dans le dossier temporaire | avant | après |
|---|---|---|
| coffre étranger (batterie en cours ou tuée) : la triche fabriquée prenait le premier coffre venu, qui contient la même liste | raté, 8 voies fermées sur 9 | attrapé, 9 sur 9 |
| programme étranger qui nomme ce dossier : compté comme un processus détaché du piège | raté, « processus restants : 1 » | attrapé |

Le juge avait raison, seul le piège a changé : il a son dossier temporaire à lui et ne cherche que ses propres coffres et processus. Il
éprouve toujours les neuf voies. Je ne peux pas prouver laquelle des deux causes avait joué le jour du contre-vérificateur.

## 1. Le levier de l'indice dans tous les juges — CORRIGÉE

- `score.compte_de(indice)` rend `{"indice": nom du courtier, "levier_max": levier}`. Sans indice : `null` et 20. Indice inconnu ou sans
  `levier_retenu` : erreur, donc refus écrit par chaque juge.
- Témoin (liste du champion), causalité, rejeu au tick (liste rapide et liste au tick), stabilité (champion, contrôle, voisins) :
  notés avec le levier du symbole rejoué. Les tirages du témoin gardent un levier infini.
- Comparaison : un indice par liste (candidat, champion, référence).
- Boucle : `ouvrir --indice` est gardé dans le tour et dans l'empreinte d'ouverture. Le changer ensuite : le tour ne se ferme plus
  qu'en `PANNE`. Le champion couronné garde son indice, et reste comparé avec lui.
- L'empreinte d'un tour sans indice est la même qu'avant : les tours déjà ouverts restent valides.

| Piège | avant | après |
|---|---|---|
| I31 exposition de 15 fois, quatre juges de mérite | acceptée sur HK50 et E35 | refusée ; acceptée sur NAS100 |
| F43 la même à la boucle, et l'indice changé après l'ouverture | option absente | refusée ; `PANNE` seulement |
| F44 la même à la comparaison, liste par liste | option absente | refusée du côté du petit indice |

## 2. Le compte des regards — CORRIGÉE

- `scelle.compter_regards` est la seule règle, partagée par `stabilite.rang_du_regard` et `boucle._regards_distincts` : par champion, le
  plus grand des deux nombres « journées de lecture » et « listes de contrôle ».
- La boucle ne regroupe que si l'empreinte entière est celle d'une liste jugée à cette étape. Sinon chaque regard compte. Les
  regards de la boucle gardent leur règle. Une liste présentée avec une `PANNE` (`candidat_non_juge`) n'est pas « jugée ».
- La commande du score passe `--indice` au gardien.

| Piège | avant | après |
|---|---|---|
| F45 quatre juges, même champion, même jour | +3 | +1 |
| F45 relancés le même jour, puis le lendemain | 6, puis 9 | 1, puis 2 |
| F45 nom d'une liste que la boucle n'a pas jugée | chaque regard compte | inchangé |
| A47 indice écrit au registre par la commande du score | « ? » | l'indice donné |

(« +3 » et non « +4 » avant : les quatre juges lisent bien la zone, mais dans ce piège le rejeu au tick lit d'autres journées que la
causalité sous le même motif ; le gardien prolonge alors la ligne au lieu d'en ouvrir une. C'est sa règle, elle n'a pas changé.)

## 3. Spread déclaré et frais gonflés (D093) — CORRIGÉE

- `score.calculer(..., spread_x=1.0)` et `interdits.controler(..., spread_x=1.0)` : seuls les deux plafonds de vraisemblance (10 pb en
  médiane, 20 pb par ordre) sont multipliés. Facteur absent, nul, infini, texte ou inférieur à 1 : refus. La commande ne l'offre pas.
- Piège J28 : 7 pb gonflés à 10,5 acceptés avec 1,5, refusés sans ; 12 pb gonflés à 18 refusés dans tous les cas ; un stop caché reste vu.

## 4. Durées sur une longue période

Aucun juge n'approche 90 minutes : ni accélération, ni mode « par morceaux ». Rien n'a donc été ajouté aux juges pour ce point.

Mesures sur USTEC, protocole « long », 59 mois de la zone de recherche, un seul fil, journaux dans un bac à sable. « Durée » : temps
passé, machine partagée et chargée (jusqu'à 16 programmes pour 4 cœurs pendant le témoin et au début de la causalité). « Calcul » :
temps de processeur, qui dépend moins des voisins.

| Juge | liste d'IA (1 059 ordres) : durée | calcul | liste dense (12 669 ordres) : durée | calcul | mémoire, au plus |
|---|---|---|---|---|---|
| témoin (400 tirages) | 15,2 min | 9,4 min | 10,7 min | 10,6 min | 1,9 Go |
| causalité (101 coupes, 126 essais) | 23,6 min | 18,4 min | non mesurée | — | 2,2 Go |
| rejeu au tick | 3,8 min | 3,2 min | 4,2 min | 4,0 min | 1,8 Go |
| stabilité (périodes et 10 voisins) | 0,1 min | 0,1 min | non mesurée | — | 0,3 Go |

- La liste dense est tirée au hasard, environ dix ordres par journée : elle sert à voir si la durée suit le nombre d'ordres. Douze
  fois plus d'ordres ne changent presque rien : c'est la lecture des mois qui coûte.
- Causalité : la durée a deux parties. Les 59 mois sont relus une fois chacun. Les coupes se font dans 30 journées au plus, quelle que soit
  la longueur de la période. Ici beaucoup de ces journées n'ont aucun ordre, donc 3 essais au lieu de 8. Pour une liste
  dense, on attend au plus deux fois plus d'appels du générateur dans ces journées : **estimation, non mesurée**, moins d'une heure.
  Un générateur bien plus lent que celui du banc allongerait d'autant : à remesurer à l'étape où le modèle grossit.
- Stabilité : mesurée sans la liste de contrôle, car cette zone ne se lit pas ici. À la porte s'ajoute le rejeu des décisions sur les six
  mois de contrôle. Rejouer 59 mois pour la liste dense a pris 3,4 minutes, on attend donc moins d'une minute de plus.
- Le banc lui-même (apprentissage, générateur, voisins) : 24,1 minutes, 1,9 Go.

## Interface : ce qui change

- `score.compte_de(indice)` : nouveau. `score.calculer(..., indice=None, spread_x=1.0)` : `indice` ne sert qu'au registre du gardien.
- `interdits.controler(tr, spread_x=1.0)`.
- `comparer.comparer(..., indice=None, indice_champion=None, indice_reference=None)` ; commande `--indice`, `--indice-champion`,
  `--indice-reference`. Rapport : `indice`, `levier_max`, `indice_champion`, `levier_max_champion`, `indice_reference`, `levier_max_reference`.
- `boucle.py ouvrir --indice`. Tour, jugement et champion : `indice` et `levier_max` ; référence du champion : `indice`.
- Rapports de `temoin`, `causalite`, `rejouer_ticks`, `stabilite` : `indice` et `levier_max` (tous deux `null` si l'indice est inconnu).
- `scelle.MOTIF_STABILITE`, `scelle.champion_du_motif`, `scelle.compter_regards` : nouveaux.

## À faire ailleurs

**`outils/porte.py` (équipe « portes »)**
- Ligne 122, le score du champion est recalculé avec un levier de 20. Mettre
  `score.calculer(score.lire_table(chemin), boucle._vers_periode(c["periode"]), levier_max=score.compte_de(c.get("indice"))["levier_max"])`.
- Refuser un champion, un tour ou un rapport de juge (témoin, causalité, rejeu, stabilité) dont `indice` est `null`, ou dont `indice` et
  `levier_max` ne sont pas ceux du champion.

**`outils/verdict_final.py` (équipe « portes »)**
- Ligne 94, dans `frais_durs` : `fd = score.calculer(table_durs, periode, levier_max=levier, spread_x=FACTEUR_FRAIS_DURS)`, avec la constante
  `FACTEUR_FRAIS_DURS = 1.5`, la même que celle qui fabrique et vérifie la seconde table. `levier` = `score.compte_de(indice)["levier_max"]`.
- Lignes 182 (liste jugée) et 250 (voisins) : ajouter `levier_max=levier`.

**`labo/banc/` (équipe du banc)**
- `tour_etape2._ouvrir` ouvre le tour AVANT de savoir quel indice gagne : il ne peut pas donner `--indice`, et le champion de l'étape 2
  aurait `indice: null`. **À décider** : ouvrir un tour par indice (la voie la plus sûre : le levier est fixé avant le test), ou
  annoncer l'indice par un tour final. Je n'ai pas permis de donner l'indice à la fermeture : la boucle ne peut pas
  savoir de quel marché vient une liste, et un petit indice jugé comme un grand passerait à 15 fois le capital.
- `tour_etape2.juger`, ligne 148 : ajouter `indice=<indice du candidat>`, `indice_champion=champion.get("indice")`,
  `indice_reference=(champion.get("reference") or {}).get("indice")` à `comparer.comparer`.

**`outils/essais.py`** : rien. Le compte passe toujours par `boucle.compte_essais`.

## Décisions à noter

- Un champion repris d'une étape à l'autre garde son indice. Le tour qui le reprend sans indice adopte le sien ; un tour ouvert
  sur un autre indice est refusé.
- Les juges de mérite ne passent pas `indice` à `score.calculer` : dans un jugement, le gardien réunit les regards par plage, et un nom de
  plage de plus aurait ouvert un regard de plus.

## Limites

- Le mode « par morceaux » n'existe pas. Une seule liste d'IA et un seul indice ont été mesurés pour la causalité.
- La boucle croit l'indice écrit à l'ouverture. Que la liste vienne bien de ce marché est prouvé par les juges de mérite, qui
  rejouent les décisions ; c'est à la porte de vérifier que leurs indices sont les mêmes.

## Familles entières à la fin

| Famille | A | B | D | E | F | I | J |
|---|---|---|---|---|---|---|---|
| attrapés | 47/47 | 26/26 | 48/48 | 10/11 (E2, attendu) | 45/45 | 31/31 | 28/28 |

C, G, H et K n'ont pas été lancées (consigne).
