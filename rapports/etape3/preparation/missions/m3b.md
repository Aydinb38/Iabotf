# Mission M3b — pièces de la porte 3, défi, limite atteinte, livraison du jeu, répétition de la porte

À relire par le chef de projet au moment du lancement (rapports de M0, M1, M2 et du banc B2b, juges gelés, D124 écrit dans les juges).
Elle part quand M1, M2 et le banc B2b sont réunis et que les juges sont gelés, **en même temps que M3a**, avec laquelle elle
n'échange que par les formats de `occ_formats.py`. La répétition de la porte vient en dernier, quand M3a est réunie.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/occ_m3b`, branche `etape3/m3b`. Verrou : celui du texte qui t'a lancé.

## À lire d'abord

`rapports/etape3/preparation/missions/CONSIGNES.md` ; `rapports/etape3/preparation/conception_labo.md` en entier (ta
mission : « M3b » ; sections 0, 6.4, 6.5, 6.6, 7, 8 et 9) ; les rapports de M0, M1 et M2 et leur code ; `outils/porte.py` en
entier (formats de `champion.json`, `defi.json`, `limite_atteinte.json` ; pièces et critères de l'étape 3 ; lignes du bot ;
les deux lignes du rejeu au tick, D124), `outils/stabilite.py`, `outils/reproduire.py`, `outils/rejouer_ticks.py`,
`outils/temoin.py`, `outils/causalite.py`, `outils/scelle.py` (regards sur la zone de contrôle) ; `labo/banc/pieces.py`, les
programmes et le rapport du banc B2b (fiche du champion, répétition de la porte 2, lancement d'une porte de plus de deux
heures) ; les rapports `rapports/etape1/corrections/derniere.md`, `ultime.md` et `limite.md` (changements d'interface) ; les
décisions D099, D106, D108, D118, D120, D124, D130, D132, D133.

## Tes fichiers

`labo/experiences/occasions/occ_pieces.py`, `occ_defi.py`, `occ_limite.py`, `occ_livrer.py`, `occ_essais.py` (qui appelle les
batteries de toutes les équipes), `occ_essais_porte.py`, et ton rapport `rapports/etape3/preparation/construction/m3b.md`.

## Ce que tu livres

1. **`occ_pieces.py`** (6.5) : la fiche du champion et toutes les pièces de la porte 3 — pour un champion **neuf** (bot de
   règles, mode court ou réserve : générateur, config, voisins, relances, témoin, causalité, rejeu au tick, zone de contrôle
   regardée **une fois**, après le défi) et pour un champion **hérité** (`--herite` : fiche de l'étape 2 recopiée, `etape` à 3,
   rien de réappris, refus si un octet a changé).
2. **`occ_defi.py`** : le dossier donné aux relecteurs neufs, puis `defi.json` avec ses familles regroupées, au format que la
   porte lit.
3. **`occ_limite.py`** : `limite_atteinte.json`, **tiré de ce que la porte affiche** (lignes fausses, tours jugés, familles,
   indices, preuves) ; refus si une ligne fausse n'est pas négociable ; jamais écrit avant que les conditions soient réunies.
4. **`occ_livrer.py`** (7) : après la porte 3 seulement, le jeu pour l'étape 4 (une ligne par situation, colonnes du plan,
   plis, zone, fraîcheur par signal, `variantes_triees`), sans afficher **aucun** gain : des comptes de lignes et des empreintes.
5. **`occ_essais.py`** : toute la section 9 du plan en une commande, batteries des autres équipes comprises, et les essais
   croisés que personne d'autre ne peut faire : **bot contre cache** avec les vrais fichiers de M1 ; bruit pur complet (trois
   marchés entiers, chaîne complète jusqu'au verdict : aucun gagnant) ; signal planté retrouvé de bout en bout.
6. **`occ_essais_porte.py`** : les quatre répétitions de la porte 3.

## À prouver (tout en bac à sable, sur le marché fabriqué ; la porte y tourne en entier, avec `--sans-enregistrer`)

1. **Les quatre répétitions chronométrées de la porte 3**, ligne par ligne :
   a. bot en mode court, cinq réglages, dix voisins, gagnant : la porte s'ouvre ;
   b. le même, négatif au tick : refusé sans limite atteinte ; ouvert par la limite atteinte quand la ligne du score exact y est
      nommée avec ses preuves ; **jamais** ouvert si le rejeu lui-même est faux (ordres non retrouvés, ticks manquants) ;
   c. bot en mode réserve, vingt signaux, huit voisins ;
   d. champion hérité avec modèles appris, repris du bac à sable de la répétition de la porte 2, réserve A vide : la porte
      s'ouvre par la limite atteinte, avec la ligne de la réserve citée.
   La durée mesurée fixe le nombre de réglages permis (au-delà de 3 h, un champion neuf en mode court passe à quatre réglages).
2. Fiche héritée refusée si un octet a changé (générateur, config, modèle, liste, voisin).
3. Zone de contrôle : jamais lue avant les pièces ; **aucun regard inscrit deux fois le même jour** ; une reprise un autre jour
   compte un regard de plus, et c'est écrit ; en bac à sable seulement : jamais la vraie zone pendant la construction.
4. `limite_atteinte.json` refusé si : onze tours jugés ; trois familles ; un seul indice ; une preuve qui n'est pas un rapport
   de tour jugé ; une ligne non négociable fausse ; une ligne fausse non nommée.
5. Livraison : colonnes, types, plis et validations de la section 7 ; règle neutre marquée sur le bon pli ; fraîcheur par
   signal ; **aucun gain affiché ni écrit hors du jeu** ; refus avant la porte 3 ; refus de toute date de la zone de contrôle.
6. Bruit pur complet : aucun gagnant. Signal planté : retrouvé de bout en bout, jusqu'à la porte.
7. `occ_essais.py` : « TOUT TIENT », durée mesurée ; chaque protection a sa mutation.
8. Le lancement d'une porte de plus de deux heures, fait comme celui de la porte 2 (programme du banc B2b), réussi une fois en
   bac à sable.

## Ce que le vérificateur attaque

Un chiffre écrit à la main dans une pièce ; une pièce que la porte accepte alors qu'elle ne vient pas du bot (liste, voisin,
relance) ; un champion hérité dont un fichier a bougé ; une limite atteinte écrite trop tôt, recopiée, ou qui excuse une
vérité ; la ligne de la réserve vraie avec une réserve gonflée (niveau B compté, bruit compté) ; un regard sur la zone de
contrôle avant l'heure ou compté de travers ; un gain qui fuit à la livraison (journal, nom de fichier, ordre des lignes) ;
une issue de la fenêtre jugée fabriquée avant la porte ; un pli qui apprend sur une ligne dont l'issue n'était pas connue ;
une répétition qui passe parce que le bac à sable est trop gentil (rejoue-la avec un champion truqué de ta main).

## Interdits (en plus des consignes)

Lire la vraie zone de contrôle ; modifier `labo/banc/` ou un juge ; écrire un chiffre à la main dans une pièce ; lancer la
vraie porte.
