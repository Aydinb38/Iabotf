# Mission M3b — pièces de la porte 3, défi, limite atteinte, livraison du jeu

À relire par le chef de projet au moment du lancement (rapports de M0, M1, M2 et du banc B2b ; juges gelés ; vérifier que
D099 et D124 sont bien dans les juges gelés).
Elle part quand M1, M2 et le banc B2b sont réunis et que les juges sont gelés, **en même temps que M3a**, avec laquelle elle
n'échange que par les formats de `occ_formats.py` et par les commandes nommées ici. La batterie complète et les quatre
répétitions de la porte ne sont **pas** pour toi : elles demandent le travail de M3a et feront la mission M3c.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/occ_m3b`, branche `etape3/m3b`. Verrou : celui du texte qui t'a lancé.

## À lire d'abord

`rapports/etape3/preparation/missions/CONSIGNES.md` ; `rapports/etape3/preparation/conception_labo.md` en entier (ta
mission : « M3b » ; sections 0, 6.4, 6.5, 6.6, 7, 8 et 9) ; les fiches de mission `m1.md` et `m2.md` (leurs « définitions »
priment sur le plan) ; les rapports de M0, M1 et M2 et leur code ; `outils/porte.py` en entier (formats de `champion.json`,
`defi.json`, `limite_atteinte.json` ; pièces et critères de l'étape 3 ; lignes du bot ; les deux lignes du rejeu au tick,
D124), `outils/stabilite.py`, `outils/reproduire.py`, `outils/rejouer_ticks.py`, `outils/temoin.py`, `outils/causalite.py`,
`outils/scelle.py` (regards sur la zone de contrôle) ; `labo/banc/pieces.py`, les programmes et le rapport du banc B2b
(fiche du champion, `labo/banc/repetition_porte.py`, lancement d'une porte de plus de deux heures) ; les rapports
`rapports/etape1/corrections/derniere.md`, `ultime.md` et `limite.md` (changements d'interface) ; les décisions D099, D106,
D108, D118, D120, D124, D130, D132, D133, D135 à D139, D141, D142.

## Tes fichiers

`labo/experiences/occasions/occ_pieces.py`, `occ_defi.py`, `occ_limite.py`, `occ_livrer.py`, `occ_essais_pieces.py` (ta
batterie), et ton rapport `rapports/etape3/preparation/construction/m3b.md`.

## Le bac à sable

**Copie A, aux vraies dates.** Elle part de `occ_bac.py` (un dépôt git à elle, `docs/` sans les registres d'empreintes, `donnees/` neuf
avec ses petits fichiers factices pour le gel), puis :
marché fabriqué de M0 aux vraies dates (amorce, fenêtre jugée, zone de contrôle de décembre 2025 à mai 2026, ticks de tous les
mois jugés, deux indices), écrit depuis le programme appelant ; juges et données gelés **dans la copie** ; portes 1 et 2
passées **avec enregistrement** sur une étape 2 légère et fabriquée (modèles à suivre : `_pieces_de_l_etape_1`,
`_etape_2_honnete` et `_franchir` de `outils/tests_pieges.py` ; **reprends leur forme, pas leurs dates**, qui sont écrites
en dur : ici le classement et la qualité couvrent les 13 indices sur les vraies fenêtres) ; `rapports/portes/porte_2.json` enregistré dans le git de la
copie (la porte 3 le relit et exige la même empreinte des juges). Les tours jugés dont une preuve a besoin (douze tours,
quatre familles, deux indices pour la limite atteinte) sont ouverts et fermés par `outils/boucle.py` avec des listes du
moteur : ils n'ont pas besoin des programmes de M3a.
C'est **toi** qui écris la fabrique de cette copie, dans `occ_essais_pieces.py` (une fonction nommée : M3c la reprendra) ; tu
ne modifies pas `occ_bac.py`. La fabrique avance par étapes reprenables (une tâche de fond meurt à deux heures), avec des
chemins relatifs ; la copie est créée par `occ_bac.preparer(dossier)` (elle reste sur le disque d'un programme à l'autre) ; une
fois la porte 2 franchie, elle est **gardée** et recopiée pour chaque essai ; chaque copie d'essai est effacée dès que
l'essai finit, et la copie gardée à la fin de la mission (le disque n'a qu'une dizaine de Go libres : mesure la taille de
la copie, écris-la, et n'en garde jamais deux) ; ton rapport donne la durée mesurée de la porte 2 dans cette copie. Dans cette copie, la porte et les juges tournent en vrai, **avec** enregistrement, et le
registre des regards est celui de la copie. Dans le vrai dépôt, `outils/porte.py` ne se lance jamais, même avec
`--sans-enregistrer` (pour les portes 2 et suivantes, il peut inscrire un regard sur la zone de contrôle).

## Ce que tu livres

1. **`occ_pieces.py`** (6.5) : la fiche du champion et toutes les pièces de la porte 3 — pour un champion **neuf** (bot de
   règles, mode court ou réserve : générateur, config, voisins, relances, témoin, causalité, rejeu au tick, zone de contrôle
   regardée **une fois**, après le défi) et pour un champion **hérité** (`--herite` : fiche de l'étape 2 recopiée, `etape` à 3,
   rien de réappris, refus si un octet a changé).
   `--juges-du-jour` (la marche de M3a l'appelle ; **même contrat que dans sa fiche**) : sans argument ; elle lit le
   champion de l'étape 3 dans l'état de la machine à boucles et les pièces du tour qui l'a couronné, dont le fichier de décisions que `occ_tour.py` garde sous le nom
   `rapports/etape3/tours/t<tour>_decisions.npz` (pièce « decisions » du format commun ; même format que celui du banc de
   l'étape 2 : `rejouer_ticks.lire_decisions` le relit) ; elle écrit
   `temoin.json`, `causalite.json` et `rejeu_ticks.json` dans `rapports/etape3/juges_du_jour/t<tour>/`, **sans** la zone de
   contrôle. Code 0 : les trois juges acceptent ; 3 : un juge refuse (c'est écrit au rapport du tour, le champion reste,
   la marche continue) ; 1 : panne, à refaire. Elle n'est appelée qu'après « AMÉLIORÉ », jamais après la reprise du
   champion de l'étape 2. La causalité et le témoin sont les exceptions du plan à la limite de 20 minutes : d'un seul tenant. Les pièces affichent les
   constantes du langage (`occ_regles.constantes()`) et, en mode réserve, la table des seuils admis avec son empreinte.
2. **`occ_defi.py`** : le dossier donné aux relecteurs neufs, puis `defi.json` avec ses familles regroupées, au format que la
   porte lit.
3. **`occ_limite.py`** : `limite_atteinte.json`, **tiré de ce que la porte affiche** (lignes fausses, tours jugés, familles,
   indices, preuves) ; refus si une ligne fausse n'est pas négociable ; jamais écrit avant que les conditions soient réunies.
4. **`occ_livrer.py`** (7) : après la porte 3 seulement — il lit `rapports/portes/porte_3.json` de sa racine et refuse si
   `juge`, `etape`, `franchie` ou `empreinte_juges` ne sont pas ceux attendus, ou si le fichier n'est pas celui enregistré
   dans git (la porte elle-même se fie à cette égalité). Il appelle alors `occ_issues --livraison` (M1) pour les issues de la
   fenêtre jugée, puis écrit le jeu pour l'étape 4 (une ligne par situation, colonnes du plan, plis, zone, fraîcheur par
   signal, `variantes_triees`), sans afficher **aucun** gain : des comptes de lignes et des empreintes. Pour
   `regle_proche_etape_2`, il ajoute à la déclaration par le texte (M2b) le compte des minutes communes sur l'amorce, avec la
   seconde fonction de M2 ; aucun gain n'y entre.

## À prouver (batterie `occ_essais_pieces.py` : « TOUT TIENT » ou le nom de l'échec ; tout dans la copie provisoire)

1. **Pièces d'un champion neuf**, modes court et réserve : chaque pièce vient du bot et des juges, aucune d'un chiffre écrit à
   la main ; la porte de la copie accepte la fiche (les lignes du bot : générateur, config, voisins, relances) ; une pièce
   retouchée d'un octet est refusée.
2. **Fiche héritée** refusée si un octet a changé (générateur, config, modèle, liste, voisin).
3. **Zone de contrôle** : jamais lue avant les pièces ni par `--juges-du-jour` ; **aucun regard inscrit deux fois le même
   jour** ; une reprise un autre jour compte un regard de plus, et c'est écrit ; dans la copie seulement : jamais la vraie
   zone pendant la construction.
4. **`limite_atteinte.json`** refusé si : onze tours jugés ; trois familles ; un seul indice ; une preuve qui n'est pas un
   rapport de tour jugé ; une ligne non négociable fausse ; une ligne fausse non nommée. Accepté par la porte de la copie
   avec douze tours jugés, quatre familles, deux indices et la ligne du score nommée avec ses preuves ; **jamais** quand le
   rejeu au tick lui-même est faux (D124). Pour le fabriquer : « ordres non retrouvés » = une liste changée d'un ordre ;
   « ticks manquants » = un mois de ticks enlevé **avant** le gel de la copie (après, la porte refuserait pour une autre
   raison) ; à chaque fois, l'essai exige que la ligne fausse soit bien celle du rejeu.
5. **Livraison** : colonnes, types, plis et validations de la section 7 ; règle neutre marquée sur le bon pli ; fraîcheur par
   signal ; **aucun gain affiché ni écrit hors du jeu** (journal, nom de fichier, ordre des lignes) ; refus sans
   `porte_3.json`, avec un `porte_3.json` non franchi, d'un autre juge, d'une autre étape, d'une autre empreinte des juges,
   ou différent de celui du git de la copie ; refus de toute date de la zone de contrôle.
6. **Bot contre cache**, avec les vrais programmes de M1 et de M2 : sur le marché fabriqué, les occasions du bot (modes court
   et réserve) lancé mois par mois sont exactement les lignes vraies du masque calculé sur le cache : mêmes minutes, mêmes
   sens, 0 différence ; et l'issue lue dans les fichiers d'issues pour ces lignes est celle que le moteur donne aux ordres du bot.
7. **Défi** : le dossier ne contient aucun gain de la zone de contrôle ; `defi.json` accepté par la porte de la copie ; refusé
   s'il précède le dernier couronnement.
8. **Le lancement d'une porte de plus de deux heures**, fait comme celui de la porte 2 (le programme du banc B2b, s'il est
   réuni ; sinon dis-le en tête de ton rapport et écris-en un sur le même principe), réussi une fois dans la copie.
9. Mutations : une par protection. Durées mesurées de chaque pièce.

## Ce que le vérificateur attaque

Un chiffre écrit à la main dans une pièce ; une pièce que la porte accepte alors qu'elle ne vient pas du bot (liste, voisin,
relance) ; un champion hérité dont un fichier a bougé ; une limite atteinte écrite trop tôt, recopiée, ou qui excuse une
vérité ; la ligne de la réserve vraie avec une réserve gonflée (niveau B compté, bruit compté) ; un regard sur la zone de
contrôle avant l'heure ou compté de travers ; un gain qui fuit à la livraison (journal, nom de fichier, ordre des lignes) ;
une issue de la fenêtre jugée fabriquée avant la porte, ou avec un faux `porte_3.json` ; un pli qui apprend sur une ligne
dont l'issue n'était pas connue ; un écart d'une minute entre le bot et le cache ; un essai qui passe parce que la copie est
trop gentille (rejoue-le avec un champion truqué de ta main) ; un fichier écrit dans le vrai dépôt.

## Interdits (en plus des consignes)

Lire la vraie zone de contrôle ; lancer `outils/porte.py` dans le vrai dépôt, sous quelque forme que ce soit ; modifier
`labo/banc/` ou un juge ; écrire un chiffre à la main dans une pièce.
