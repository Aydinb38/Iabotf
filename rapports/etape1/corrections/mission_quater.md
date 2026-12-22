# Mission « quater » — juges de mérite, score et compte des regards : restes des équipes « ter », « bis » et du banc

Équipe : un correcteur, un contre-vérificateur au contexte neuf (lecture seule), un réparateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/quater`, branche `corr/quater`. Verrou des calculs lourds : `lourd2.lock`.

## Pourquoi

Trois équipes viennent d'être réunies dans la branche principale : « ter » (machine à boucles, compteur, comparaison, score),
« bis » (témoin, causalité, rejeu au tick, stabilité, reproductibilité) et le banc de l'étape 2 (`labo/banc/`). Chacune a laissé
des points pour les fichiers des autres. Leurs rapports : `rapports/etape1/corrections/ter.md`, `rapports/etape1/corrections/bis.md`
(sections « À faire ailleurs » et « Après la contre-vérification ») et `rapports/etape2/pieces_partie_A.md` (section « Limites »).
Cette mission ferme ceux qui touchent les juges de mérite, le score et le compte des regards. Les juges seront gelés juste après :
ce qui n'est pas corrigé maintenant ne pourra plus l'être sans tout recalculer.

## Fichiers

- À toi : `outils/temoin.py`, `outils/causalite.py`, `outils/rejouer_ticks.py`, `outils/stabilite.py`, `outils/reproduire.py`,
  `outils/comparer.py`, `outils/boucle.py`, `outils/score.py`, `outils/interdits.py`, `outils/scelle.py`, `outils/tests_pieges.py`
  (pièges nouveaux, et retouche d'un piège existant seulement si tu prouves qu'il attrape toujours le défaut qu'il visait).
- Rapport : `rapports/etape1/corrections/quater.md`.
- Pas à toi (d'autres équipes y travaillent en ce moment) : `outils/porte.py`, `outils/verdict_final.py`,
  `outils/verifier_livraison.py` (équipe « portes »), `outils/essais.py` (équipe « ter2 »), tout `labo/banc/` (équipe du banc).
  Ce qui les concerne va dans la section « À faire ailleurs » de ton rapport, avec le nom exact de la fonction et du champ à lire.
- Ne valide jamais dans git un journal ou un registre modifié par tes essais (`rapports/scelle/registre.json`, `rapports/essais/`,
  `rapports/boucles/`) : tes essais travaillent dans des dossiers temporaires, comme le font les pièges.

## Point 0 — les familles de pièges sur le code réuni

La base de ton espace est la première tête où « ter », « bis » et le banc sont ensemble. Avant toute correction, relance les
familles D et I (derrière le verrou, en arrière-plan) puis A, B, F, J, E (hors verrou ; E2 a besoin de `donnees/scelle`, absent
exprès de ton espace : il rate, c'est attendu, dis-le seulement). Si un piège rate à cause de la réunion (une équipe a changé ce que
l'autre attend), cherche lequel des deux a raison, corrige le juge ou le piège, et écris-le. Aucun seuil de juge ne bouge.

Le contre-vérificateur de « bis » a vu le piège I23 rater une fois, machine chargée, sans retrouver la cause. Cherche-la (une
attente en secondes, un processus détaché qui n'a pas fini, un ordre de fichiers) et rends ce piège indépendant de la charge de la
machine : la batterie officielle doit donner le même résultat à chaque lancement.

## Point 1 — le levier de l'indice, dans tous les juges qui notent une liste

Aujourd'hui seuls `outils/score.py --indice` et le banc passent `levier_max=score.levier_du_compte(indice)`. Tous les autres appels
de `score.calculer` jugent avec le levier par défaut (20), même pour un petit indice où le compte ne donne que 10 (par exemple
HK50 et E35 ; la liste est dans `labo/config/indices_fusion.json`, champ `levier_retenu`) : `temoin.py` (liste du champion), `causalite.py`, `rejouer_ticks.py` (liste rapide et liste au tick),
`stabilite.py` (champion, liste de contrôle, voisins), `comparer.py` (candidat, champion, référence), `boucle.py` (fermeture d'un tour).

À faire :
1. Les juges de mérite connaissent déjà le symbole du marché qu'ils rejouent : chaque liste réelle y est notée avec
   `score.levier_du_compte(symbole)`. Les tirages du témoin gardent leur réglage actuel (levier infini : ce sont des tirages).
2. La machine à boucles : `ouvrir` reçoit un `--indice` facultatif (nom du courtier ou symbole du laboratoire), gardé dans le tour
   et dans l'empreinte de l'ouverture (le changer après coup = ouverture retouchée, donc `PANNE`). À la fermeture, le candidat est
   noté et comparé avec le levier de cet indice ; le champion couronné garde son indice, et il est comparé avec le sien. La
   comparaison reçoit donc un indice par liste (deux indices différents sont possibles : étape 2 et challenger de l'étape 8).
3. Sans indice : rien ne change (levier 20), mais le résultat le dit en clair (`indice: null`, `levier_max: 20`) dans le tour, le
   jugement et le rapport de chaque juge, pour que la porte puisse refuser un champion jugé sans son indice (à écrire dans
   « À faire ailleurs » pour `outils/porte.py`).
4. Un indice inconnu ou sans levier retenu est une entrée refusée, jamais un levier par défaut.
5. Pièges : une liste fabriquée dont l'exposition atteint 15 fois le capital est refusée par chacun de ces juges quand l'indice
   est un petit indice, et acceptée comme aujourd'hui sur un grand ; un tour ouvert sur un petit indice refuse la même liste ;
   l'indice changé après l'ouverture ferme le tour en `PANNE`. Chaque piège rate sur le code d'avant.

## Point 2 — le compte des regards sur la zone de contrôle

1. `boucle.compte_essais` ajoute un essai par regard (`_regards_distincts`). Depuis « bis », un jugement entier n'inscrit plus qu'un
   regard, mais quatre juges sur le même champion le même jour font encore quatre essais, et chaque relance en ajoute un. Règle
   voulue (décision D089, la même que `stabilite.rang_du_regard`) : les regards au nom d'un champion (motif « champion <12> : … »
   et empreinte) comptent, pour ce champion, autant que de journées de lecture distinctes, ou que de listes de contrôle distinctes
   si elles sont plus nombreuses. Une seule fonction, partagée par `stabilite.py` et `boucle.py`.
   Garde-fou : un regard n'est regroupé sous le nom d'un champion que si cette empreinte est celle d'une liste que la machine à
   boucles a jugée à cette étape (jugement d'un tour ou champion) ; sinon il compte pour un, comme aujourd'hui. Les regards de la
   machine à boucles gardent leur règle actuelle. Tout autre regard compte pour un.
2. `outils/score.py` en ligne de commande ne dit pas au gardien quel indice il lit (le registre écrit « ? ») : passe-lui
   `--indice` quand il est donné.
3. Pièges : témoin, causalité, rejeu et stabilité sur le même champion le même jour = un essai de plus au compte, pas quatre ;
   le même champion rejugé un autre jour = un de plus ; un autre champion = un de plus ; un regard qui prend le nom d'un champion
   inconnu du journal des boucles compte seul. Chaque piège rate sur le code d'avant.

## Point 3 — spread déclaré et frais gonflés (décision D093)

Le juge des interdits refuse une liste dont le spread déclaré dépasse 10 pb du prix en médiane (`SPREAD_MEDIAN_MAX`) ou 20 pb par
ordre (`SPREAD_MAX`). C'est une garde contre les erreurs de cotation. Mais l'épreuve finale rejoue le bot avec des frais multipliés
par 1,5 (`outils/verdict_final.py`, `frais_durs`) et note cette liste avec `score.calculer` : un indice au spread large (SPN35 :
7,2 pb en médiane) y est refusé pour ce seul plafond, alors que c'est le juge lui-même qui a gonflé les frais.

À faire : `score.calculer` (et `interdits` derrière lui) reçoit un facteur facultatif, par exemple `spread_x=1.0`, qui dit « les
frais de cette liste ont été multipliés exprès par ce facteur » : les deux plafonds de vraisemblance sont multipliés par lui, rien
d'autre ne change. La ligne de commande de `score.py` ne l'offre pas. Écris dans « À faire ailleurs » la ligne exacte à mettre dans
`verdict_final.frais_durs`. Pièges : une liste au spread médian de 7 pb, gonflée à 10,5 pb, est acceptée avec le facteur 1,5 et
refusée sans lui ; une liste à 12 pb aux frais réels reste refusée avec ou sans facteur (gonflée : 18 pb, au-dessus de 15) ; aucune
liste aujourd'hui refusée aux frais réels ne devient acceptée. Aucun seuil existant ne bouge.

## Point 4 — juger un champion sur une longue période sans dépasser deux heures

Une tâche de fond est tuée au bout de deux heures sur cette machine. Le juge de causalité a mis environ quinze minutes pour six
mois d'une liste d'IA (212 coupes, 361 essais) ; un champion du protocole « long » couvre 59 mois. Mesure, sur une liste longue
(voir plus bas), la durée et la mémoire de chacun des quatre juges de mérite (témoin, causalité, rejeu au tick, stabilité), un seul
fil. Pour tout juge qui dépasserait 90 minutes : soit tu l'accélères sans changer ce qu'il prouve, soit tu lui donnes un mode
« par morceaux » où le juge lui-même garde ses résultats partiels et les assemble :
- un morceau porte l'empreinte de la liste jugée, celle du générateur et celle du code des juges ; l'assemblage refuse un morceau
  qui n'est pas de ce jugement, un morceau manquant ou en double, et il ne rend alors aucun verdict (une panne n'est jamais une
  réussite) ;
- le verdict assemblé est le même, à l'identique, que celui du jugement d'un seul tenant (prouve-le sur une période courte) ;
- le compte des regards ne change pas : un jugement par morceaux reste un seul regard.

Liste longue pour les mesures : fabrique-la avec le banc (`labo/banc/`, en lecture seule ; commandes et durées dans
`rapports/etape2/pieces_partie_A.md`), sur USTEC, zone de recherche seulement, dans son mode d'essai qui n'écrit dans aucun vrai
journal. Aucune lecture de la zone de contrôle ni de la zone scellée. Les chiffres de gain de cette liste ne sont pas à publier.

## Règles de travail

- Lis d'abord `rapports/etape1/corrections/CONSIGNES.md` : elles valent en entier, sauf la liste des fichiers (celle de cette mission).
- Français simple. Aucun nom de modèle d'IA ni de son éditeur dans les fichiers ou les messages de commit.
- Un juge ne se modifie jamais pour faire passer un résultat : aucun seuil existant ne bouge. Un piège par correction, qui rate sur
  le code d'avant (vérifie-le sur une copie).
- Familles à relancer en entier à la fin : A, B, F, J, E hors verrou (B dure vingt minutes), D et I derrière le verrou. C, G, H, K
  ne sont pas à lancer.
- Commits sur la branche `corr/quater`, sans pousser. Messages en français.
- Si tu reprends un travail coupé : regarde `git log` et `git status` de l'espace, relis le rapport en cours, et continue.

## Rapport attendu (`rapports/etape1/corrections/quater.md`)

Pour chaque point : ce qui a changé, l'essai qui montre le défaut avant et sa disparition après, les pièges ajoutés. Puis : la
table des durées et de la mémoire des quatre juges sur la liste longue, les changements d'interface (noms exacts des arguments et
des champs nouveaux), « À faire ailleurs » (porte, verdict final, banc, compteur), les décisions à noter, les limites.
