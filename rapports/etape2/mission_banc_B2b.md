# Étape 2, banc d'essai — partie B2b : du banc à la porte 2

**Base de ton espace** : la branche principale (banc B2a et socle réunis), plus deux réunions **provisoires** : la branche `corr/derniere`
(dernière passe sur les juges, encore en cours de vérification) et la tête finale de `corr/quater` (levier par indice, `ouvrir --indice`).
Les juges que tu vois peuvent donc encore bouger un peu : le réparateur de cette mission réunira leur version finale et refera la
répétition du point 8. Si un juge te paraît faux, ne le corrige pas : écris-le dans « à voir par le chef de projet », avec l'essai.

Tu travailles dans ton espace git (branche `etape2/porte`). Code de recherche seulement : `labo/banc/`, `labo/mesures/`,
`rapports/etape2/`. **Aucun juge n'est modifié** (les juges sont la liste `JUGES` de `outils/empreintes.py`) ; si un juge te bloque,
écris-le dans ton rapport avec l'essai qui le montre.

À lire d'abord, en entier : `docs/REGLES.md` (§2, §3, §5, §6 et « La porte »), `docs/fiches/etape_02.md`,
`rapports/etape2/pieces_partie_A.md`, `rapports/etape2/tours_partie_B2a.md`, la notice des portes dans
`rapports/etape1/corrections/portes.md` (formats de `champion.json`, `classement.json`, `defi.json`, `limite_atteinte.json`), puis
dans `outils/porte.py` : `criteres` de l'étape 2, `LIGNES_DU_BOT`, `_classement`, `_refaire_l_indice`, `_defi`, `limite_atteinte`,
`_essais_inscrits`. Décisions : `docs/DECISIONS.md`, D052, D058, D085, D093 à D120.

## Pourquoi cette mission

Dès que les juges seront gelés, l'étape 2 officielle se jouera une seule fois, sur treize indices, sur une machine partagée où
une tâche de fond est tuée au bout de deux heures. À la fin, `python3 outils/porte.py 2` doit dire oui ou non sur des pièces que
le banc a fabriquées seul, sans retouche à la main. Aujourd'hui le banc sait faire ses bancs, ses tours et les pièces d'un champion
dans son dossier ; il ne sait pas encore donner à la porte ce qu'elle lit, ni dérouler toute l'étape d'un bout à l'autre.

## Point 0 — restes du banc B2a

Décisions à lire avant : D114 et D118 à D120.

0.1 **L'indice à l'ouverture du tour (D114, équipe « quater »).** `tour_etape2._ouvrir` donne `indice=` à `boucle.cmd_ouvrir` ;
    `tour_etape2.juger` passe `indice`, `indice_champion=champion.get("indice")` et
    `indice_reference=(champion.get("reference") or {}).get("indice")` à `comparer.comparer`. Depuis « quater », un tour ouvert sans
    indice ne juge plus aucune liste contre un champion qui en a un, et le tour qui reprend un champion s'ouvre sur son indice.
0.2 **Noms des tours (D120 a).** Famille = la famille du banc ; approche = « <famille> sur <indice> » ; les tours vont indice par
    indice en faisant tourner les familles (la machine impose une autre famille après trois tours de la même sans progrès, et
    interdit une approche après deux échecs identiques : montre sur marché fabriqué que la marche entière passe sans refus
    d'ouverture). Le pari de chaque tour s'écrit avant son banc ; l'annonce d'un recul se décide par famille, avant son premier
    tour, et elle est la même pour tous les indices de la famille.
0.3 **Règles d'usage (D120 b et c)**, à faire respecter par la marche elle-même : le tour s'ouvre avant tout banc de ses
    réglages ; aucun protocole jugé (« long », « court ») dans un bac à sable avant le vrai tour de la même variante ; une liste
    notée par « officiel » hors d'un tour compte un essai (c'est le cas des bancs « court » du classement : dis combien d'essais
    le classement ajoute).
0.4 **Stabilité : réglage sans effet d'un seul côté (D118).** Le juge changera (équipe « ultime ») : un voisin égal au champion sera
    accepté d'un seul côté, à 15 % au moins ou à la valeur entière d'à côté, si l'autre côté change la liste. La trousse présente
    donc, pour un tel réglage, la valeur la plus éloignée qu'elle a essayée, et la nomme ; elle ne déclare jamais `bornes` pour
    ce cas. D'ici là, l'étape stabilité sort en code 1 pour ce cas : c'est attendu, écris-le sans le contourner.
0.5 **Causalité d'un champion « long »** : pas de mode par morceaux (mesure de « quater » : 23,6 minutes au plus sur 59 mois) ;
    la commande d'un seul tenant de la trousse reste, et c'est une exception admise à la règle des dix minutes sous le verrou.
    Répète la trousse entière sur un champion « long » d'USTEC fabriqué par le banc dans un bac à sable **seulement si** la règle
    0.3 le permet (sinon sur le protocole « essai », et donne l'estimation).
0.6 **Voisins de l'apprentissage** : ils ne sont pas inscrits au compteur (D087 confirmé, D120 d).
0.7 **Coupure entre l'inscription du champion et celle du tour** : elle est vue et refusée avec son remède (rapport B2a). Écris ce
    remède dans la marche (message clair, commande à lancer), sans toucher au juge.

## Points à traiter

1. **La marche officielle de l'étape 2, d'un bout à l'autre, qui survit aux coupures.** Une commande
   (`python3 -m labo.banc.marche_etape2 --suite`, ou le nom que tu choisis) qui fait la prochaine chose à faire et s'arrête ;
   relancée, elle reprend là où elle en était, sans rien recompter ni rien refaire de ce qui est fini et intact (empreintes du
   code, de la recette et des données vérifiées). L'ordre :
   - les mesures officielles des treize indices (coût réel heure par heure, mouvement exploitable, nombre d'occasions par jour,
     compatibilité avec un capital de 2 000 USD : lot minimal, marge au levier de l'indice) ;
   - les tours de boucle avec `labo/banc/tour_etape2.py`, **un tour par indice et par famille de variantes** (décision D114) :
     la machine à boucles fige l'indice à l'ouverture (`ouvrir --indice`, équipe « quater »), le levier est donc connu avant le
     test ; le candidat du tour est la liste de cet indice sur le protocole « long », comparée au champion du moment, qui peut
     être sur un autre indice (`comparer` reçoit l'indice du candidat, celui du champion et celui de sa référence). Le pari de
     chaque tour est écrit avant son banc. Dix indices à historique long × les familles du banc : au moins trois familles
     vraiment différentes, et de quoi dépasser douze tours jugés dans quatre familles si rien ne gagne (règle « limite
     atteinte » du §2). Aucun champion, aucun tour, aucun rapport de juge ne doit sortir avec « indice : null » ;
   - les bancs du protocole « court » des treize indices, hors des tours : ils servent au classement (règle D052). Cas à
     prouver sur marché fabriqué : un indice à historique court qui gagne par cette règle doit pouvoir devenir le champion de
     l'étape (la machine à boucles refuse aujourd'hui une liste jugée sur une autre période que celle du champion) ; si ce
     n'est pas possible sans toucher à un juge, écris exactement ce qui bloque et ce qu'il faudrait ;
   - le classement (point 2), les pièces du premier (point 3), la zone de contrôle (point 4), la fiche (point 3).
   Chaque calcul lourd passe derrière un des deux verrous de la machine (`flock` sur le fichier donné par l'option `--verrou`),
   un fil par programme, deux programmes au plus en même temps. Un journal d'état dit ce qui est fait, en cours, à faire, avec les
   durées. Preuve demandée : sur marché fabriqué puis sur le protocole « essai », la marche tuée à trois endroits différents puis
   reprise donne les mêmes fichiers, à l'octet près, et le même compte d'essais qu'une marche d'un seul tenant.

2. **Le classement que la porte relit.** `rapports/etape2/classement.json` au format de `outils/porte.py` (`_classement`) :
   empreinte des juges, `complet`, `periodes` (celles de `labo/config/periodes_jugees.json`, décision D108 : le banc lit ce
   fichier, il n'écrit plus ses dates lui-même), une ligne par indice avec la liste d'ordres que la porte renote elle-même, les
   indices sans données (CA60) nommés d'après `rapports/etape1/qualite_donnees.json`, le premier et le challenger selon la règle
   D052 (les deux meilleurs scores du protocole long ; un indice à historique court ne prend une place que si son score du
   protocole court bat, sur ce même protocole, celui de l'indice qu'il déplace). Un indice que le capital exclut ne peut pas être
   premier. Le classement affiche aussi, pour le propriétaire, les colonnes de la fiche de l'étape : coût, mouvement, occasions
   par jour, résultat du banc de signaux, résultat de l'IA simple, stabilité par période, trades par jour, win rate, part de
   journées gagnantes. Essais : un classement dont on change une liste, un score, l'ordre, ou dont on retire un indice, est
   refusé par la porte (montre-le sur marché fabriqué).

3. **La fiche du champion et ses pièces, aux noms que la porte lit.** `rapports/etape2/champion.json` (étape, commit, symbole,
   période, liste et décisions avec leurs empreintes, scénario, latence, positions, générateur `module:decider`, configuration,
   voisins, bornes, réglages sans voisin, liste et décisions de la zone de contrôle, relances) et chaque pièce à sa place :
   témoins au hasard, causalité, rejeu au tick, stabilité, reproductibilité. Le générateur respecte le contrat de la porte
   (`decider(m, config=None)`, chaque réglage lu par son nom dans `config`, `decider.fichiers`, `decider.portefeuille`). Une
   seule commande fait la fiche à partir des pièces de la trousse (`labo/banc/pieces.py`) ; rien n'y est écrit à la main.

4. **La zone de contrôle, regardée une seule fois.** La liste du champion sur la zone de contrôle vient du générateur (le bot),
   avec un regard déclaré au registre (motif reconnu par les juges), inscrit une fois, puis la stabilité complète. Preuve sur
   marché fabriqué et bac à sable : un second lancement n'ajoute aucun regard ; une liste de contrôle qui ne vient pas du bot
   est refusée par la porte. **Dans cette mission, la vraie zone de contrôle n'est jamais lue** : tout se répète sur un marché
   fabriqué ou dans un bac à sable dont le découpage est déplacé.

5. **Le défi.** Un outil prépare le dossier du sous-agent du défi (ce qu'il doit lire, en lecture seule : tours, rapports,
   classement, pièces ; ce qu'il doit rendre) et transforme son rapport en `rapports/etape2/defi.json` au format de la porte :
   date, rapport, propositions (chacune reliée au tour qui l'a essayée), erreurs signalées (corrigée ou infondée, avec preuve),
   et le regroupement des familles (décision D109) :
   `"familles": [{"groupe": "…", "noms": ["…", "…"], "raison": "…"}, …]`, un nom dans un seul groupe, une raison d'au moins 20
   caractères. L'outil refuse un rapport de défi qui ne classe pas toutes les familles des tours jugés.

6. **La « limite atteinte » (décision D099).** Si la porte reste fermée sur des lignes négociables après douze tours jugés dans
   quatre familles, un outil écrit `rapports/etape2/limite_atteinte.json` (`lignes`, `explication`, `preuves`) à partir de ce que
   la porte affiche et des rapports des tours jugés, sans aucun chiffre tapé à la main. Il refuse de l'écrire si une ligne fausse
   n'est pas négociable.

7. **Chaque tour dit ses essais (décision D110).** Le rapport de chaque tour jugé dit combien de variantes il a essayées, et ce
   compte est celui que le compteur porte sous le numéro de ce tour. Vérifie-le sur tous les chemins : tour d'un seul tenant, tour
   coupé puis repris, tour fermé en panne, famille « IA qui filtre des règles ».

8. **Répétition générale de la porte 2.** Sur marché fabriqué et bac à sable (aucun vrai journal touché), déroule toute la
   marche puis `python3 outils/porte.py 2 --sans-enregistrer` : chaque ligne doit avoir une vraie réponse, et chaque « non » doit
   être un vrai non (le marché fabriqué n'a rien à gagner), jamais une pièce absente, mal nommée ou illisible. Refais-la avec
   un champion fabriqué qui gagne vraiment : la porte doit alors s'ouvrir. Donne la durée de chaque ligne de la porte.
   Les juges de ton espace sont ceux de la dernière passe, pas encore vérifiés : note la tête de `corr/derniere` avec laquelle la
   répétition a été faite, et écris la commande exacte pour la refaire sur le code final.

9. **Durées et plan de marche.** D'après tes mesures : la durée de chaque partie de la marche officielle sur les treize indices,
   ce qui peut tourner à deux en même temps, et l'ordre qui donne le classement le plus tôt.

10. **Essais et rapport.** `python3 -m labo.banc.essais_banc` vert (marché fabriqué), `--reel` vert sur USTEC, rapport
    `rapports/etape2/porte_partie_B2b.md` : ce qui a changé, les essais, les durées, les limites, « à voir par le chef de projet ».

## Limites

- Rien n'est inscrit dans les vrais journaux (`rapports/essais/`, `rapports/boucles/`, `rapports/scelle/registre.json`) : ils
  doivent être identiques à la fin, et tu ne les valides jamais dans git. Aucun chiffre de gain de cette mission n'est un résultat
  du projet. Jamais `outils/porte.py` sans `--sans-enregistrer`.
- Aucune lecture de la zone de contrôle (2025-12-01 à 2026-06-01) ni de la zone scellée (à partir du 2026-06-01).
- Un seul fil par programme ; moins de dix minutes sous le verrou à chaque fois quand c'est possible.
- Français simple. Aucun nom de modèle d'IA ni de son éditeur dans les fichiers ou les messages de commit.

## Complément du chef de projet (ajouté à 20:06 UTC, pendant le travail de l'équipe)

La dernière passe sur les juges vient d'écrire ce qu'elle attend du banc. Son rapport est dans ton espace :
`rapports/etape1/corrections/derniere.md`, sections « Changements d'interface » et « À faire ailleurs ». Lis-les. Pour le banc de
l'étape 2, sans quoi la porte 2 restera fermée :

1. chaque tour s'ouvre avec `--indice` (c'est le point 0.1), et son rapport porte `essais` au premier niveau, égal à ce que le
   compteur porte sous ce tour (c'est le point 7) ;
2. `defi.json` porte `familles` (point 5) ; les dates se lisent dans `labo/config/periodes_jugees.json` (point 2) ;
3. pour NETH25, SPN35 et CHINAH : protocole court seulement, donc ni `table_long`, ni `score_long`, ni `verdict_long` dans
   `classement.json` ;
4. les reculs s'annoncent (`mesures_en_recul`, `reculs_acceptes`) **avant** de voir la liste au banc (point 0.3) ;
5. les Sharpe des bancs s'inscrivent au compteur avec `jours` et en précision entière ;
6. les relances de la reproductibilité n'ont ni réseau, ni lecture hors du projet et de `donnees/` : le générateur et tout ce
   qu'il importe ne lisent rien d'autre (pas de fichier du dossier temporaire, pas de cache hors du projet) ;
7. chaque pièce chiffrée porte `periode`, égale à celle du champion.

Un point déjà fait se prouve par son essai. La répétition générale (point 8) doit passer par chacun : un classement fabriqué avec au
moins un indice à historique court, et un champion fabriqué dont la ligne « Reproductibilité » passe vraiment.

## Second complément du chef de projet (ajouté à 23:13 UTC le 22 décembre, pour le relecteur et le second développeur)

Dans la copie de la répétition (`repetition_porte.preparer`), le `.gitignore` de la racine s'écrit `/donnees/` (avec la
barre devant) et `__pycache__/`. Écrit `donnees/` tout court, il cache aussi `labo/donnees/`, du code où sont six juges
(`acces.py`, `convertir.py`, `exness.py`, `alpari.py`, `telecharger_secondaire.py`, `__init__.py`) : ils ne sont alors pas
enregistrés dans le git de la copie, et la machine à boucles n'y verrait pas un changement. Essai à ajouter : dans la copie,
`git check-ignore` ne retient aucun fichier de `empreintes.JUGES`, et `git ls-files labo/donnees` les montre tous.
