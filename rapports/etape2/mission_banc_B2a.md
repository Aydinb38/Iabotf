# Étape 2, banc d'essai — partie B2a : le banc suit la nouvelle machine à boucles et les juges réunis

Tu travailles dans ton espace git (branche `etape2/tours`). Code de recherche seulement : `labo/banc/`, `labo/mesures/`,
`rapports/etape2/`. **Aucun juge n'est modifié** (les juges sont la liste `JUGES` de `outils/empreintes.py`) ; si un juge te bloque,
écris-le dans ton rapport avec l'essai qui le montre.

À lire d'abord, en entier : `docs/REGLES.md` (§3, §5, §6), `docs/fiches/etape_02.md`, `rapports/etape2/pieces_partie_A.md` (le
rapport de la partie B1, y compris « Limites » et « Après la relecture »), les en-têtes de `labo/banc/etape2.py`,
`labo/banc/tour_etape2.py`, `labo/banc/pieces.py`, puis l'en-tête de `outils/boucle.py` et de `outils/essais.py`, et les sections
« Changements d'interface » de `rapports/etape1/corrections/ter.md` et de `rapports/etape1/corrections/bis.md`.
Décisions récentes : `docs/DECISIONS.md`, lignes D078 à D093.

## Pourquoi cette mission

Le banc (parties A et B1) a été écrit avant que deux équipes ne corrigent les juges. Leurs branches sont maintenant réunies avec la
tienne, et deux choses ne vont plus ensemble :
- `labo/banc/tour_etape2.py` ouvre et ferme ses tours avec l'ancienne machine à boucles. Sur le code réuni,
  `python3 -m labo.banc.essais_banc` s'arrête au point 4 (« le tour 5 n'est pas un tour ouvert de l'étape 2 ») ;
- la trousse des pièces (`labo/banc/pieces.py`) n'a jamais tourné en entier avec les juges réparés : le témoin et la causalité
  tombaient en panne sur la base de la partie B1.

Dès que les juges seront gelés, l'étape 2 officielle commencera : treize indices, quatre familles de variantes, deux protocoles.
Tout doit alors marcher du premier coup, sur une machine partagée où une tâche de fond est tuée au bout de deux heures.

## Points à traiter

1. **Tours avec la nouvelle machine à boucles** (décisions D080 et D081, `ter.md`).
   - Un recul accepté s'annonce à l'ouverture : `boucle.cmd_ouvrir` reçoit `mesures_en_recul` (noms exacts des mesures, trois au
     plus) avec `reculs_acceptes` (la raison). Le pari d'un tour porte donc ces deux champs, ensemble ou pas du tout.
   - L'acceptation après coup n'existe plus : retire `_acceptation_apres_coup`, `reculs_acceptes_apres_coup` et le chemin « tour
     laissé ouvert en attendant une phrase ». Une liste qui gagne au score mais recule sur une mesure non annoncée ferme le tour
     « RIEN DE MIEUX », et la machine ne la reprend pas dans la même étape.
   - Le verdict se lit au journal des boucles après la fermeture : un tour demandé « AMÉLIORÉ » peut se fermer « RIEN DE MIEUX »
     avec le code 0 ; une ouverture retouchée ferme en « PANNE ». Le rapport du tour et la ligne affichée disent le verdict du
     journal, jamais celui que le lanceur espérait.
   - `--reprendre` ne sert plus qu'à reprendre un tour coupé par une panne ou une coupure de la machine.
   - `labo/banc/essais_banc.py` : le point 4 est récrit pour ces règles (un recul annoncé qui passe, un recul non annoncé qui
     annule, la même liste représentée, une ouverture retouchée), et tout le script est vert sur le code réuni.

2. **Un tour coupé se reprend sans rien fausser.** Une tâche de fond est tuée au bout de deux heures, et un tour du protocole
   « long » sur treize indices peut durer plus. Prouve par un essai (tour tué au milieu, puis repris) que le tour repris donne le
   même rapport, la même liste officielle et **le même compte d'essais** qu'un tour d'un seul tenant : les bancs déjà finis sont
   relus (empreinte du code et de la recette vérifiée), aucun essai n'est compté deux fois, aucun n'est oublié. Si ce n'est pas le
   cas, corrige le banc. Donne aussi le moyen de faire tourner les bancs de deux indices en même temps (deux processus d'un fil,
   chacun derrière un des deux verrous de la machine) sans changer un seul chiffre : même rapport qu'en file, à l'octet près.

3. **Famille « IA qui filtre des règles »** (décision D085) : un représentant de chacune des neuf familles du banc de signaux
   (`labo/banc/signaux.py`), dans les deux sens, soit 18 règles. Garde les six représentants déjà là et ajoute `veille`,
   `compression` et `rejet_meche`. Le nombre de réglages comptés suit (180). Mesure la durée et la mémoire en « long » sur USTEC
   avec l'option qui s'arrête avant le test (aucun gain de test calculé ni montré).

4. **La trousse des pièces en entier, avec les juges réunis.** Répète `python3 -m labo.banc.pieces` de bout en bout, dans son mode
   d'essai qui n'écrit dans aucun vrai journal, sur un banc du protocole « essai » d'USTEC puis d'un indice court (NETH25, SPN35 ou
   CHINAH) : banc, générateur, rejeu au tick, témoin, causalité, stabilité avec ses voisins, reproductibilité. Chaque juge doit
   répondre par un vrai verdict (un « non » est permis, une panne ne l'est pas). Note la durée et la mémoire de chaque pièce.
   Relève tout ce que les juges réunis attendent et que la trousse ne donne pas encore (par exemple : le rapport du témoin écrit
   `ordres_moyens`, les regards sur la zone de contrôle portent le nom du champion, le juge de reproductibilité écrit `compare_a`)
   et corrige la trousse. La causalité d'une liste « long » dépasse deux heures d'un seul tenant : une autre équipe (« quater »)
   donne au juge un mode par morceaux ; d'ici là, garde la répétition sur le protocole « essai » et écris la commande qu'il faudra.

5. **Voisins de l'apprentissage sur le réel.** L'option `--apprentissage` de la trousse n'a tourné que sur marché fabriqué. Lance-la
   une fois sur le protocole « essai » d'USTEC (deux bancs entiers par réglage voisin) : durée, mémoire, et ce que le juge de
   stabilité en dit. Dis dans ton rapport combien de temps elle prendrait pour un champion « long ».

6. **Essais et rapport.** `python3 -m labo.banc.essais_banc` vert (marché fabriqué), `--reel` vert sur USTEC, rapport
   `rapports/etape2/tours_partie_B2a.md` : ce qui a changé, les essais, les durées, les limites, ce qui reste pour la partie B2b
   (fiche du champion au format de la porte, liste de contrôle, défi), et « à voir par le chef de projet ».

## Limites

- Rien n'est inscrit dans les vrais journaux (`rapports/essais/`, `rapports/boucles/`, `rapports/scelle/registre.json`) : ils
  doivent être identiques à la fin, et tu ne les valides jamais dans git. Le protocole « essai » ne compte pas comme une mesure
  officielle ; aucun chiffre de gain de cette mission n'est un résultat du projet.
- Aucune lecture de la zone de contrôle (2025-12-01 à 2026-06-01) ni de la zone scellée (à partir du 2026-06-01).
- Un seul fil par programme (`--fils 1`) ; moins de dix minutes sous le verrou à chaque fois quand c'est possible.
- Français simple. Aucun nom de modèle d'IA ni de son éditeur dans les fichiers ou les messages de commit.
