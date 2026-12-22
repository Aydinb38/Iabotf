# Mission M3c — la batterie entière et les répétitions de la porte 3

À relire par le chef de projet au moment du lancement (rapports de M0 à M3b, juges gelés).
Elle part quand M3a **et** M3b sont réunies : elle assemble ce que personne ne pouvait prouver seul.
Équipe : un auteur, un vérificateur au contexte neuf, un réparateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/occ_m3c`, branche `etape3/m3c`. Verrou : celui du texte qui t'a lancé.

## À lire d'abord

`rapports/etape3/preparation/missions/CONSIGNES.md` ; `rapports/etape3/preparation/conception_labo.md` en entier (sections
6.5, 6.6, 8 et 9 surtout : le tableau des essais et les quatre répétitions) ; les rapports de construction `m0.md` à
`m3b.md` et tout le code de `labo/experiences/occasions/` ; `outils/porte.py` en entier ; `labo/banc/repetition_porte.py` et
le rapport du banc B2b ; les décisions D099, D118, D120, D124, D130, D132, D133, D135 à D139, D141, D142.

## Tes fichiers

`labo/experiences/occasions/occ_essais.py`, `occ_essais_porte.py`, et ton rapport
`rapports/etape3/preparation/construction/m3c.md`. Tu ne modifies pas le code des autres missions : un défaut trouvé chez
elles va dans ton rapport, section « À faire ailleurs », avec l'essai qui le montre.

## Le bac à sable

Deux copies provisoires du projet, jamais le vrai dépôt.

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
C'est la fabrique écrite par M3b (dans `occ_essais_pieces.py`) : tu la reprends, tu ne la récris pas. Elle sert aux
répétitions (a), (b) et (c) et aux essais de bout en bout ; pour (a), (c) et ces essais, les tours sont faits par les
programmes de M3a.

**Copie B, celle de la répétition de la porte 2** (banc B2b, `labo/banc/repetition_porte.py`), pour (d) seulement : ses
fenêtres sont courtes (son `periodes_jugees.json` est raccourci, et c'est un juge), donc les programmes de M3a n'y tournent
pas. La porte 2 y est repassée **avec enregistrement** et `porte_2.json` est mis dans le git de la copie ; les tours jugés
de la limite atteinte y sont ouverts et fermés par `outils/boucle.py` avec des listes du moteur.

Dans les deux copies, la porte tourne en vrai, **avec** enregistrement.

## Ce que tu livres

1. **`occ_essais.py`** : toute la section 9 du plan en une commande. Elle appelle les batteries de toutes les missions
   (`occ_essais_socle`, `occ_essais_mesures`, `occ_essais_regles`, `occ_essais_tours`, `occ_essais_pieces`) et ajoute les
   essais de bout en bout :
   - **bruit pur complet** : trois marchés entiers sans aucun avantage, la chaîne complète (tours, réserve, liste, juges)
     jusqu'au verdict : aucun gagnant, réserve A vide ou au niveau des faux attendus écrits par l'étalonnage ;
   - **signal planté retrouvé de bout en bout** : de la règle à la mesure, à la réserve, à la liste du bot, au verdict des
     juges, à la porte, au jeu livré ;
   - **une occasion suivie** : la même minute, le même sens et le même prix dans la règle, la ligne MQL5, le cache,
     l'issue, la mesure, la liste du bot et le jeu livré.
   Elle finit par « TOUT TIENT », ou nomme l'échec. Chaque ligne du tableau de la section 9 du plan y a son essai : le rapport
   donne la correspondance ligne par ligne, et dit lesquelles manquent.
2. **`occ_essais_porte.py`** : les quatre répétitions de la porte 3.

## À prouver

1. **Les quatre répétitions chronométrées de la porte 3**, ligne par ligne :
   a. bot en mode court, cinq réglages, dix voisins, gagnant : la porte s'ouvre ;
   b. le même, négatif au tick : refusé sans limite atteinte ; ouvert par la limite atteinte quand la ligne du score exact y est
      nommée avec ses preuves ; **jamais** ouvert si le rejeu lui-même est faux (« ordres non retrouvés » : une liste
      changée d'un ordre ; « ticks manquants » : un mois de ticks enlevé **avant** le gel de la copie ; à chaque fois,
      l'essai exige que la ligne fausse soit bien celle du rejeu) ;
   c. bot en mode réserve, vingt signaux, huit voisins ;
   d. champion hérité avec modèles appris, repris de la répétition de la porte 2 (copie B), réserve A vide : la porte
      s'ouvre par la limite atteinte, avec la ligne de la réserve citée.
   Seules (a) et (c), faites aux vraies dates, fixent le nombre de réglages permis (au-delà de 3 h, un champion neuf en mode
   court passe à quatre réglages) ; (d) prouve seulement que la porte s'ouvre.
2. Après (a) : `occ_livrer.py` livre le jeu dans la copie, sans afficher un gain ; avant la porte, il refuse.
3. Bruit pur complet : aucun gagnant. Signal planté : retrouvé de bout en bout, jusqu'à la porte et au jeu.
4. `occ_essais.py` : « TOUT TIENT », durée mesurée, partie par partie ; chaque protection du tableau de la section 9 a sa
   mutation, et la mutation fait échouer la batterie.
5. Ce que la porte écrit : la liste des fichiers créés ou changés par une porte entière dans la copie (pour que le chef de
   projet sache quoi enregistrer dans git après la vraie porte), et le compte des regards sur la zone de contrôle.
6. Rien n'a été écrit dans le vrai dépôt pendant tout cela (empreinte de l'arbre avant et après).

## Ce que le vérificateur attaque

Une répétition qui passe parce que la copie est trop gentille (il la rejoue avec un champion truqué de sa main : une liste
qui ne vient pas du bot, un voisin identique, un modèle changé d'un octet, un rejeu faux) ; une ligne de la porte vraie pour
une mauvaise raison ; un essai de bout en bout qui ne traverse pas vraiment tous les programmes (un raccourci, un remplaçant
resté en place) ; une ligne du tableau de la section 9 sans essai, ou dont l'essai ne casse pas quand on retire la
protection ; un bruit pur qui passe parce que le seuil a été relâché ; une durée annoncée et non mesurée ; un fichier écrit
dans le vrai dépôt.

## Interdits (en plus des consignes)

Lire la vraie zone de contrôle ; lancer `outils/porte.py` dans le vrai dépôt, sous quelque forme que ce soit ; ouvrir un
vrai tour ; modifier `labo/banc/`, un juge ou le code d'une autre mission.
