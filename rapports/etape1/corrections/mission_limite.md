# Mission « limite » — un champion perdant passe une porte en le disant ; un chiffre faux ne passe jamais

Équipe : un correcteur, un contre-vérificateur au contexte neuf (lecture seule), un réparateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/limite`, branche `corr/limite`. Verrou des calculs lourds : `lourd2.lock`
(partagé avec la dernière passe et l'équipe « réseaux » : calculs courts, par familles).
Base : `a2935fa` = la branche principale (`99dac3a`) **plus la réunion provisoire de la dernière passe sur les juges**
(`corr/derniere`, code final de son correcteur ; son contre-vérificateur puis son réparateur travaillent encore) et la tête finale de
« quater ». Une autre équipe, « ultime » (`corr/ultime`), part de la même base et travaille en même temps que toi. Le réparateur de
cette mission réunit les deux (point 0). Décision D124 (et D122 pour la méthode).

## Pourquoi

Le cahier des charges du propriétaire dit (docs/REGLES.md, §2) : « Une porte reste fermée après des tentatives nombreuses et variées
| garde la meilleure version, écris « limite atteinte » avec les preuves, continue ; le verdict final en tient compte ». Et la fiche
de l'étape 3 prévient qu'un signal simple ne couvre pas les frais : « c'est le rôle de l'étape 4 ». Le projet doit donc pouvoir
passer les portes 2 et 3 avec un champion qui perd encore, **en le disant**, puis arriver à la livraison avec un verdict honnête,
même « NON VALIDÉ ».

Aujourd'hui ce n'est pas possible. La ligne « Pièce : le champion tient quand ses ordres sont rejoués au tick » n'est jamais
excusée (D099), et `outils/rejouer_ticks.py` la rend fausse dès que le score exact est nul ou négatif. Avec un champion perdant,
la porte 2 ne s'ouvrirait donc jamais, la porte 3 non plus (ligne 0), et le projet resterait bloqué pour toujours. La conception
du laboratoire de l'étape 3 l'a relevé (`rapports/etape3/preparation/conception_labo.md`, section 0 et question A).

Cette ligne mélange deux choses :

- une **vérité** : les ordres rejoués sont bien ceux du champion, tous les ticks sont là, le score exact est connu. Cela ne
  s'excuse jamais : un chiffre faux reste un chiffre faux ;
- un **résultat** : ce score exact est positif et garde la moitié du score rapide. Un résultat mauvais mais vrai doit pouvoir
  passer par la « limite atteinte », et seulement par elle.

**Les juges sont gelés juste après cette mission.** C'est la dernière retouche : deux points, leurs pièges, rien d'autre.

## Fichiers

- À toi : `outils/rejouer_ticks.py`, `outils/porte.py` (les lignes du rejeu au tick, `limite_atteinte`, et ce que le point 2
  trouve), `outils/tests_pieges.py` (pièges nouveaux ; retouche d'un piège existant seulement si tu prouves qu'il attrape toujours
  le défaut qu'il visait). Seulement si le point 1 ou le point 2 le demande, et en le justifiant dans le rapport :
  `outils/boucle.py` (la table `JUGES_LANCES` et ce qui la lit), `outils/verifier_livraison.py`, `outils/verdict_final.py`.
- **Ne touche pas** aux parties que l'équipe « ultime » modifie en ce moment : `outils/stabilite.py` ; dans `outils/porte.py`, la
  stabilité et la ligne « 7. Correction du nombre d'essais » ; dans `outils/boucle.py`, l'ouverture des tours.
- **Numérote tes pièges nouveaux à partir de 85 dans chaque famille** (G85, I85…) : les autres équipes en ajoutent encore de leur
  côté (« ultime » à partir de 70), et deux pièges du même numéro sont refusés (piège K10).
- Rapport : `rapports/etape1/corrections/limite.md`.
- Interdits : les fichiers du groupe « moteur » d'`outils/empreintes.py`, `outils/stats.py`, `labo/mesures/niveau_prudent.py` (le
  calibrage du moteur est lié à leur empreinte), `labo/banc/`, `labo/portable/`, `labo/experiences/` (d'autres équipes y
  travaillent). `outils/rejouer_ticks.py` n'est pas dans le groupe « moteur » : tu peux le modifier.

## Point 0 — réunir les deux autres équipes (travail du réparateur)

Quand le réparateur commence, il regarde où en sont la dernière passe et « ultime » :

- fini = la section « Après la contre-vérification » existe dans le rapport de l'équipe, sur sa branche
  (`git show corr/derniere:rapports/etape1/corrections/derniere.md`, `git show corr/ultime:rapports/etape1/corrections/ultime.md`),
  et aucun programme ne tourne dans son espace (`pgrep -af wt/derniere`, `pgrep -af wt/ultime`) ;
- si la branche principale contient déjà l'équipe (`git merge-base --is-ancestor corr/derniere claude/festive-feynman-gg4nok`,
  idem pour `corr/ultime`), réunis la branche principale (`git merge --no-ff claude/festive-feynman-gg4nok`) ; sinon réunis la
  branche de l'équipe finie ;
- conflits : garde les pièges des deux côtés ; dans `outils/porte.py`, garde les deux travaux (le tien sur le rejeu et la limite,
  le leur sur la stabilité, les essais et le reste) ; relance les familles touchées ;
- une équipe travaille encore : écris « RÉUNION À FAIRE : <nom de l'équipe> » en tête du rapport, et continue.

## Point 1 — le rejeu au tick en deux lignes (D124)

**Le défaut, à refaire d'abord au vrai juge.** Fabrique un champion honnête mais perdant (ses ordres se retrouvent au tick, son
score exact est négatif), avec douze tours jugés dans quatre familles et un `limite_atteinte.json` en règle : la porte reste
fermée, et aucune écriture honnête ne peut l'ouvrir.

**La règle décidée.**

1. `outils/rejouer_ticks.py` range ses raisons en deux listes, écrites dans le rapport :
   - `raisons_de_verite` : tout ce qui existe aujourd'hui sauf les deux raisons de résultat ci-dessous (décisions qui ne redonnent
     pas la liste du champion, positions en trop, mois sans ticks, ticks manquants ou en trop, heures limites, score exact ou
     score rapide rejeté par le juge du score, entrée mal formée…) ;
   - `raisons_de_resultat` : « score au tick négatif ou nul », et « le score au tick garde moins de la moitié du score rapide » ;
   - un champ nouveau `rejeu_fidele` : vrai si `raisons_de_verite` est vide ;
   - `tient_au_tick` garde son sens (aucune raison du tout), `raisons` reste la réunion des deux listes, et le code de retour ne
     change pas : rien ne casse pour ceux qui les lisent déjà. `tient_au_tick` vrai entraîne toujours `rejeu_fidele` vrai ;
   - une liste sans aucun ordre ne peut pas être « fidèle » : dis ce que le juge fait aujourd'hui de ce cas, et s'il le laisse
     passer, range-le dans les raisons de vérité (avec son piège).
2. `outils/porte.py` remplace la ligne actuelle par deux lignes :
   - « Pièce : les ordres du champion sont rejoués au tick, son score exact est connu » : jamais négociable. Elle lit
     `rejeu_fidele` avec les mêmes contrôles qu'aujourd'hui (pièce liée au champion, à sa période, au moteur au tick actuel) ;
   - « Pièce : le score exact au tick est positif et garde la moitié du score rapide » : négociable, donc excusable par la
     « limite atteinte » seulement, **aux mêmes conditions que la ligne du témoin** (D099) : au moins `LIMITE_TOURS` tours jugés
     dans `LIMITE_FAMILLES` familles, ligne nommée dans `limite_atteinte.json`, explication, preuves parmi les rapports des tours
     jugés, et, à partir de l'étape 3, des tours jugés sur `LIMITE_INDICES` indices dont celui du dernier champion couronné. Son
     détail donne toujours le score exact et le score rapide, même quand elle est excusée : le chiffre doit se voir ;
   - si la première ligne est fausse, la seconde l'est aussi (on ne sait rien d'un score qui n'est pas fidèle), et rien ne
     s'excuse ;
   - tout ce qui cite l'ancien nom de la ligne suit : `noms_des_lignes_lourdes`, la relecture par liens, `porte_N.json`, la table
     des pièces lues (`rejeu_ticks.json`), les textes d'aide.
3. Cherche **tous** ceux qui lisent `tient_au_tick` (`grep -rn tient_au_tick outils labo`) et dis pour chacun, dans le rapport,
   s'il lui faut la vérité (`rejeu_fidele`) ou le résultat (`tient_au_tick`), et pourquoi. En particulier la table `JUGES_LANCES`
   d'`outils/boucle.py` (à l'étape 9, que doit prouver un tour jugé par le rejeu ?). Ce qui est dans `labo/banc/` n'est pas à
   toi : écris-le dans « À faire ailleurs ».
4. Vérifie, sans les changer si elles sont déjà justes : `outils/verdict_final.py` n'écrit jamais « VALIDÉ » avec un résultat
   exact nul ou négatif, quoi que disent les portes ; `outils/verifier_livraison.py` exige en tête de `VERDICT.md` la ligne
   excusée, sous son nouveau nom.

**Ce qui ne doit pas bouger.** `PART_GARDEE`, `LIMITE_TOURS`, `LIMITE_FAMILLES`, `LIMITE_INDICES`, les autres lignes jamais
excusées (futur, reproductibilité, juges intacts, journaux, essais comptés, porte précédente, défi, fiche, configuration, zone de
contrôle). Un champion positif passe exactement comme avant.

**Pièges** (famille G pour la porte, et la famille qui porte déjà les pièges du rejeu au tick pour le juge) :

- champion perdant et fidèle, sans `limite_atteinte.json` : porte fermée, seule la ligne du résultat est fausse des deux ;
- le même avec une limite en règle qui nomme la ligne : porte ouverte, mention affichée, `porte_N.json` porte la ligne excusée
  (ce piège rate sur le code d'avant) ;
- limite en règle mais ligne non nommée ; onze tours jugés ; trois familles ; preuve absente : fermée à chaque fois ;
- étape 3, tours jugés sur un seul indice : fermée ; sur deux indices dont celui du champion : ouverte ;
- rejeu infidèle (décisions qui ne redonnent pas la liste ; ticks manquants ; positions en trop ; score exact rejeté) avec une
  limite qui nomme **les deux** lignes : fermée, à chaque fois ;
- score exact positif mais sous la moitié du score rapide : raison de résultat, jamais de vérité ;
- une pièce retouchée à la main (`rejeu_fidele: true` avec une raison de vérité, ou raison déplacée d'une liste à l'autre) :
  attrapée ;
- verdict final : résultat exact négatif, jamais « VALIDÉ » ; livraison : `VERDICT.md` sans la ligne excusée en tête, refusée.

## Point 2 — le chemin du pire, joué jusqu'à la livraison

Question : **si aucun bot ne gagne jamais, le projet peut-il aller honnêtement de la porte 2 à la livraison ?** Le propriétaire
veut un robot livré avec un verdict vrai, « VALIDÉ » ou « NON VALIDÉ » ; il ne veut ni un blocage, ni un chiffre arrangé.

1. Dans un bac à sable (un projet fabriqué, comme le font déjà les pièges de la famille G ; jamais le vrai dépôt, jamais les
   vrais journaux), joue le chemin d'un champion fidèle mais perdant : portes 2 et 3 en entier (tours jugés, limite atteinte,
   pièces), puis ce qui est propre aux portes 4 à 8 (leurs pièces, la ligne 0, la relecture par liens d'une porte passée par la
   limite), puis les portes 9, 10 et 11 (verdict « NON VALIDÉ » inscrit une fois, livraison).
2. Rends un tableau dans le rapport : étape | ligne | vérité ou résultat | passable avec un champion perdant ? | par quoi.
3. Pour chaque ligne qui bloque : si c'est une **vérité**, elle reste, et tu l'écris ; si c'est un **résultat** qui ne peut ni
   être vrai ni être excusé, c'est le même défaut qu'au point 1. Corrige-le de la même façon (excusable par la limite atteinte
   aux étapes 2 à 8 ; aux étapes 9 à 11, une ligne ne doit pas exiger que le bot gagne, seulement que le travail soit fait et que
   le verdict vienne du calcul), avec son piège. À regarder sans faute : ce que `JUGES_LANCES` attend aux étapes 9 à 11
   (`tient_au_tick`, `bat_le_hasard`, `stable`, verdict « VALIDÉ ») et ce qu'un tour de ces étapes peut conclure quand la réponse
   honnête est non ; la ligne « l'IA bat nettement le bot sans IA » de l'étape 4 ; le challenger de l'étape 8 ; les pièces des
   étapes 5, 6 et 7.
4. Si une correction demande un choix qui n'est pas écrit ici, **ne corrige pas** : décris la ligne, le blocage et les options
   dans « Décisions à noter », pour le chef de projet.
5. Un piège de la famille G rejoue ce chemin, au moins pour les portes 2 et 3 en entier : il n'ouvre que par la limite atteinte,
   lignes nommées, et se referme dès qu'une vérité est fausse.

Ne rends jamais une vérité excusable pour faire passer ce chemin. En cas de doute, c'est une vérité.

## Point 3 — relance, par familles

À la fin, relance chaque famille en entier sur ta branche : A, F, J, K, H et E hors verrou ; B, C, G, D, I derrière le verrou, en
arrière-plan (B vingt minutes, G neuf, D quinze, I douze, C quelques secondes). Donne le compte et la durée de chaque famille
(E2 rate exprès : `donnees/scelle` est absent de ton espace). La batterie officielle (`python3 outils/tests_pieges.py` sans
lettre) n'est pas à lancer : le chef de projet la lance après la réunion.

## Règles de travail

- Lis d'abord `rapports/etape1/corrections/CONSIGNES.md` : elles valent en entier, sauf la liste des fichiers (celle de cette mission).
- Français simple. Aucun nom de modèle d'IA ni de son éditeur dans les fichiers ou les messages de commit.
- Un juge ne se modifie jamais pour faire passer un résultat : aucun seuil existant ne bouge. Un piège par correction, qui rate
  sur le code d'avant (vérifie-le sur une copie).
- Ne lance jamais `python3 outils/porte.py <N>` sans `--sans-enregistrer` dans le vrai dépôt, ni aucun gel.
- Commits sur la branche `corr/limite`, sans pousser. Messages en français.
- Si tu reprends un travail coupé : regarde `git log` et `git status` de l'espace, relis le rapport en cours, et continue.

## Rapport attendu (`rapports/etape1/corrections/limite.md`)

Pour chaque point : ce qui a changé, l'essai qui montre le défaut avant et sa disparition après, les pièges ajoutés. Puis : le
tableau du chemin du pire, la liste de ceux qui lisent `tient_au_tick` avec la décision prise pour chacun, le compte et la durée de
chaque famille, les changements d'interface (noms exacts des champs et des lignes), « À faire ailleurs » (banc de l'étape 2 :
ce que `labo/banc/pieces.py` et la répétition de la porte 2 doivent suivre ; laboratoire de l'étape 3), « Décisions à noter », les
limites, ce qui n'est pas prouvé.

## Ajout du chef de projet, pour le réparateur (écrit à 01:27 UTC le 23 décembre ; décision D143)

L'équipe « ultime » a fini (branche `corr/ultime`, tête `421d241`, rapport `rapports/etape1/corrections/ultime.md` sur sa
branche) : réunis-la au point 0. Elle laisse deux choses dans un juge qu'elle n'avait pas le droit de toucher,
`outils/verdict_final.py`. Tu les fais **après** la réunion, dans cet ordre. Le contre-vérificateur n'a pas à les chercher
dans le travail du premier correcteur : elles n'y sont pas.

**A. Le verdict final suit D118, comme les portes** (défaut N1 du contre-vérificateur de « ultime », bloquant).
`calculer_verdict` retire encore les gains de tout voisin qui a la liste du champion (variable `recopie`) : un champion
admis aux portes grâce à D118 raterait la ligne 7 de l'épreuve finale, qui ne se joue qu'une fois. Le correctif est prêt,
essayé sur une copie par le réparateur de « ultime » :
`/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/ultime_rep/verdict_final.patch` (deux fichiers : `outils/verdict_final.py` et
`outils/tests_pieges.py` ; il supprime `recopie`, nomme dans la ligne 7 les réglages sans effet d'un seul côté, remplace un
cas de `_cas_du_verdict` par une copie des deux côtés et ajoute le piège G75). Applique-le avec `git apply --3way`, ou à la
main s'il ne s'applique plus (quatre petits morceaux, décrits dans `ultime.md`). Preuve attendue : G75 rate avant, est
attrapé après ; tout `_g_verdict` est attrapé.

**B. À l'épreuve finale seulement : un réglage sans effet des deux côtés sur la zone scellée (D143).** La zone scellée est
courte (quelques mois) : un réglage qui joue rarement peut n'y changer aucun ordre, ni vers le bas ni vers le haut. Avec la
règle des portes (« égal des deux côtés : refusé »), un champion stable raterait la ligne 7, et personne ne peut plus retirer
le réglage à ce moment-là. Règle décidée, **pour `verdict_final.py` seulement** (aux portes 2 à 8 rien ne change : refus, le
réglage se retire de la configuration) :

- un réglage dont **tous** les voisins lus, des deux côtés, ont exactement la liste du champion (même empreinte de table)
  est **écarté du compte** : ni « tient », ni « ne tient pas », ni « incomplet », ni « invalide ». La ligne 7 le nomme
  (« sans effet sur la zone scellée : … ») ;
- la part des réglages qui tiennent se calcule sur les **autres** réglages, avec le même seuil : un réglage mort ne compte
  jamais comme « tient », il ne peut donc pas couvrir un réglage fragile ;
- « au moins deux voisins » se lit sur les voisins des réglages gardés ; si **tous** les réglages sont écartés, la ligne
  est vraie et le dit (rien ne contredit la stabilité prouvée à la porte 8 ; les autres lignes jugent le reste) ;
- copie d'un seul côté : règle D118 (point A) ; le lien avec le bot de l'étape 8 et ses voisins, refaits pendant
  l'ouverture, reste exigé ; aucun seuil ne bouge.

Écris-le au plus simple (un paramètre de `stabilite.reglages_voisins` que seul `verdict_final.py` passe, la valeur par
défaut gardant la règle des portes ; ou dans `verdict_final.py`, avant l'appel), sans changer un seul résultat des portes :
les familles G et I le montrent.

Pièges (famille G, numéros libres à la suite des tiens), chacun raté sur le code d'avant :
1. un réglage mort des deux côtés, les autres tiennent : ligne 7 vraie, réglage nommé, part calculée sans lui ;
2. un réglage fragile (un voisin perdant) et trois réglages morts des deux côtés : ligne 7 **fausse** (0 sur 1). Une
   écriture qui compterait les morts comme « tient » donnerait 3 sur 4 et passerait : montre que ce piège la rate ;
3. tous les réglages morts des deux côtés : ligne vraie, et le texte le dit ;
4. à une porte (2 à 8), la même fiche avec un réglage mort des deux côtés reste refusée (cite le piège existant qui le
   montre, ou ajoute le cas).

**C. Rapport.** Une section « Ajout D143 » dans `limite.md` : A et B, l'essai avant et après, les pièges. Si le temps ou la
place te manque, fais A d'abord, et écris en tête du rapport « D143 (B) À FAIRE ». Dans ta réponse finale, dis aussi ce que
le banc de l'étape 2 doit suivre de « ultime » (déjà noté : pour un réglage sans effet d'un seul côté, ne présenter que la
valeur la plus éloignée de ce côté, sans déclarer `bornes` ; code 4 à l'ouverture d'un tour, rouvrir sans l'annonce).
