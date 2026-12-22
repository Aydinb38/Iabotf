# Étape 2, banc d'essai — partie B2b : du banc à la porte 2

**Brouillon du chef de projet (2026-12-22). Le point 0 se complète à la réunion du banc B2a ; la mission part ensuite.**

Tu travailles dans ton espace git (branche `etape2/porte`). Code de recherche seulement : `labo/banc/`, `labo/mesures/`,
`rapports/etape2/`. **Aucun juge n'est modifié** (les juges sont la liste `JUGES` de `outils/empreintes.py`) ; si un juge te bloque,
écris-le dans ton rapport avec l'essai qui le montre.

À lire d'abord, en entier : `docs/REGLES.md` (§2, §3, §5, §6 et « La porte »), `docs/fiches/etape_02.md`,
`rapports/etape2/pieces_partie_A.md`, `rapports/etape2/tours_partie_B2a.md`, la notice des portes dans
`rapports/etape1/corrections/portes.md` (formats de `champion.json`, `classement.json`, `defi.json`, `limite_atteinte.json`), puis
dans `outils/porte.py` : `criteres` de l'étape 2, `LIGNES_DU_BOT`, `_classement`, `_refaire_l_indice`, `_defi`, `limite_atteinte`,
`_essais_inscrits`. Décisions : `docs/DECISIONS.md`, D052, D058, D085, D093 à D112.

## Pourquoi cette mission

Dès que les juges seront gelés, l'étape 2 officielle se jouera une seule fois, sur treize indices, sur une machine partagée où
une tâche de fond est tuée au bout de deux heures. À la fin, `python3 outils/porte.py 2` doit dire oui ou non sur des pièces que
le banc a fabriquées seul, sans retouche à la main. Aujourd'hui le banc sait faire ses bancs, ses tours et les pièces d'un champion
dans son dossier ; il ne sait pas encore donner à la porte ce qu'elle lit, ni dérouler toute l'étape d'un bout à l'autre.

## Point 0 — restes du banc B2a

(À compléter par le chef de projet à la réunion du banc B2a : sa section « ce qui reste pour la partie B2b » et « à voir par le
chef de projet ».)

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
   Une autre équipe (« dernière ») change en ce moment la porte pour les décisions D099 et D108 à D110 ; le chef de projet
   refera cette répétition sur le code réuni : écris la commande exacte.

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
