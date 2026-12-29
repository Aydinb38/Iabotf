# Mission « union » : faire tenir ensemble « ultime » et la dernière passe, puis D143

> Écrite par le chef de projet à 04:31 UTC le 23 décembre 2026. Décisions D143, D145 et D146 dans `docs/DECISIONS.md`.
> Règles de travail : `rapports/etape1/corrections/CONSIGNES.md`. Rapport attendu : `rapports/etape1/corrections/union.md`.

## Pourquoi

Deux équipes ont fini de corriger les juges, chacune de son côté :

- la **dernière passe** (branche `corr/derniere`, tête `c1751ec`, rapport `rapports/etape1/corrections/derniere.md`), déjà dans la
  branche principale ;
- **« ultime »** (branche `corr/ultime`, tête `421d241`, rapport `rapports/etape1/corrections/ultime.md`) : règles D118 (réglage
  sans effet d'un seul côté), D119 (recul annoncé trop tard), D121 (essais des étapes d'avant).

« ultime » est partie de la dernière passe à `59a4bda` ; la dernière passe a continué après (réparation qui a suivi sa
contre-vérification : `38ead87`, `049970d`, `c233d57`). Aucune des deux n'a vu la fin du travail de l'autre.

Le chef de projet les a réunies dans ta branche `corr/union` (commit `1ce61e5`). Un seul conflit de texte, trois lignes de la
notice de `outils/porte.py` (« 7. Nombre d'essais » vient d'« ultime », « Périodes jugées » de la dernière passe). Mais deux
règles écrites séparément se contredisent. Familles rapides sur `1ce61e5` (sortie complète :
`/tmp/claude-0/s/414212951476/scratchpad/tmp/union_rapides.log`) :

| Famille | A | C | E | F | H | J | K |
|---|---|---|---|---|---|---|---|
| attrapés | 49/49 | 23/23 | 10/11 (E2 attendu) | **51/54** | 1/1 | 28/28 | 11/11 |

Ratés : **F71, F73, F74** (tous d'« ultime »). La famille G a été lancée derrière le verrou sur ce même commit (sortie :
`/tmp/claude-0/s/414212951476/scratchpad/tmp/union_G.log`, peut-être encore en attente). B, D et I n'ont pas été lancées.

**Diagnostic du chef de projet, à vérifier et non à croire** (lu dans le code, pas encore essayé) :

1. dans `_f_recul_deja_vu` de `outils/tests_pieges.py`, la fonction `refuse()` ouvre un tour puis remet les octets du journal des
   boucles et du journal des essais, « pour oublier le tour ». Depuis la dernière passe (défaut D4 de son contre-vérificateur,
   piège F49), `rapports/essais/temoin.json` garde la longueur et l'empreinte du journal des essais : remis à ses anciens octets
   sans son témoin, le journal est « abîmé », et toute ouverture suivante rend le code 4 pour cette raison, pas pour « recul
   annoncé trop tard ». D'où, dans F71, `'sans annonce': (0, False)` puis `(4, False)` partout ;
2. F74 retire du journal des essais les lignes de genre « decision » (« sans la décision au compteur : ce que disent le tour et
   ses rapports suffit ») : c'est maintenant un journal abîmé, refusé pour cela.

## Reprise du 29 décembre (à lire d'abord)

Un premier correcteur a tenu ce rôle le 23 décembre. Une limite d'usage l'a coupé après six commits (`2be8678` à `df7459b`) et un
rapport écrit pour les points 1 à 3 (`rapports/etape1/corrections/union.md`). La machine a redémarré depuis : tout programme lancé
en arrière-plan est perdu, les fichiers sont intacts. Ce qui est demandé maintenant au correcteur, dans cet ordre :

1. relire ce travail sans le croire et sans le refaire : le rapport, puis `git diff 23b398c df7459b -- outils` ; relancer ses pièges
   nouveaux (famille F ; G75 et G90 à G95) ; corriger ce qui ne tient pas ;
2. **renuméroter** ses pièges G90 à G95 en **G100 à G105** : l'équipe « limite » a pris D85 à D88 et G85 à G93 pour D124, et ses
   pièges arrivent à la réunion. Les pièges nouveaux se numérotent désormais **à partir de 110** dans leur famille ;
3. faire le **point 5** (nouveau, décision D148), plus bas ;
4. faire le point 4 (toutes les familles) et finir le rapport.

Fait par le chef de projet depuis : la famille G sur le code d'avant (`1ce61e5`) attrape 50 pièges sur 50
(`/tmp/claude-0/s/414212951476/scratchpad/tmp/union_G.log`) ; seuls F71, F73 et F74 rataient sur la réunion brute.

Une troisième équipe, « dispersion » (branche `corr/dispersion`, décision D147), corrige `outils/stats.py` (la correction du nombre
d'essais), ajoute des pièges A60 et suivants et UNE ligne de la porte 1 dans `outils/porte.py` : n'y touche pas. Le chef de projet
réunira sa branche.

## Fichiers

À toi : `outils/boucle.py`, `outils/essais.py`, `outils/comparer.py`, `outils/temoin.py`, `outils/stabilite.py`,
`outils/verdict_final.py`, `outils/tests_pieges.py`, et dans `outils/porte.py` tout **sauf** ce que l'équipe « limite » est en
train de changer : `LIGNES_DU_BOT`, `limite_atteinte`, la lecture de `rejeu_ticks.json` et les portes 9, 10 et 11. Si tu trouves
un défaut dans ces parties-là ou dans `outils/rejouer_ticks.py`, écris-le dans « À faire ailleurs » avec son essai : ne le
corrige pas. Rien dans `labo/`, rien dans `docs/`.

Numérote tes pièges nouveaux à partir de **110** dans chaque famille (F110, G110…) : « ultime » a pris 70 à 75, « limite » 85 à 93
(D85 à D88, G85 à G93), le premier correcteur de cette mission F90 et suivants, G75 et G90 à G95 (ces six derniers deviennent
G100 à G105, voir « Reprise »).

Pour le point 5 seulement : tu peux créer dans `outils/` un module commun pour la règle du classement (D052) et l'inscrire dans
`outils/empreintes.py` (la liste des juges, rien d'autre dans ce fichier). `outils/stats.py`, les pièges A60 et suivants et la
ligne nouvelle de la porte 1 sont à l'équipe « dispersion » (D147). L'équipe « limite » corrigera de son côté, dans
`outils/porte.py`, la façon dont les lignes des pièces d'une étape sont rendues négociables (une pièce absente ne doit pas
s'excuser) : toi, tu ne changes que le **contenu** du contrôle du classement.

## Point 1 — les deux règles tiennent ensemble

- **D119 (« ultime »)** : une approche annulée pour un recul non annoncé ne peut plus l'annoncer dans la même étape ; retirer les
  traces n'ouvre rien.
- **D4 (dernière passe)** : le journal des essais ne peut que s'allonger ; s'il ne prolonge plus son témoin, plus rien ne
  s'inscrit, ne se compare ni ne se ferme.

Sur le code réuni, chaque cas de F70 à F74 doit être refusé quand il doit l'être, ouvert quand il doit l'être, et **pour la bonne
raison**. Attendu :

a. Refais le diagnostic toi-même : lance la famille F sur `1ce61e5`, puis fais dire à chaque ouverture refusée sa phrase de
   refus. Écris la cause vraie, même si elle n'est pas celle du chef de projet.
b. Le montage d'un piège qui « oublie » un tour ouvert remet le journal **et** son témoin (et retire le témoin s'il n'existait
   pas avant). C'est un changement du montage, pas de la règle : dis-le pour chaque piège retouché.
c. Quand le piège retire des lignes du journal des essais pour cacher une décision, deux cas, à prouver séparément :
   (i) lignes retirées sans toucher au témoin : refus pour journal abîmé (D4 suffit) ; le texte du piège le dit ;
   (ii) lignes retirées **et témoin refait pour aller avec** (le tricheur connaît le témoin ; c'est la limite écrite par la
   dernière passe, « le journal et son témoin remis ensemble à un ancien état ») : le cas doit encore être refusé, par D119 (ce
   que disent le tour et ses rapports suffit) ou par le total que le tour a gardé (`temoin_des_essais`). Dis lequel le voit. Si
   aucun ne le voit, c'est un défaut du juge : corrige `outils/boucle.py`, pas le piège.
d. Chaque piège retouché rate encore quand on éteint sa règle. Sur une copie jetable : (1) D119 éteinte (les reculs déjà vus
   rendus vides) : F70, F72, F73 et F74 ratent ; (2) le contrôle du témoin éteint : F49 rate ; (3) l'ancien `refuse()` remis : F71
   rate. Donne la sortie.

## Point 2 — chercher les autres contradictions

Les deux équipes ont travaillé à l'aveugle l'une de l'autre après `59a4bda`. Compare ce que chacune a fait sans l'autre :
`git diff 59a4bda c1751ec -- outils labo` (la fin de la dernière passe) et `git diff b5edba4 421d241 -- outils` (« ultime »).
Pour chaque règle de l'une, regarde ce que l'autre a changé sur le même terrain. Au moins :

a. **Nombre d'essais.** D121 (« ultime ») : la ligne 7 de la porte compte les variantes de l'étape plus celles des étapes d'avant
   où cette liste a déjà été inscrite, et le témoin au hasard reçoit le même nombre. La dernière passe a écrit de son côté
   `essais.variantes_d_origine`, `temoin.juger_fichiers(..., n_variantes, variantes_d_origine=0)` (« `n_variantes` du rapport est
   la somme »), `porte._essais_inscrits`, la ligne « Essais inscrits » (D110), le compte entier (D11), et un rapport de causalité
   dont `n_coupes` n'est plus lu comme un compte. Sur le code réuni, une variante est-elle comptée **une fois**, jamais deux,
   jamais zéro : à la ligne 7, au témoin, à « Essais inscrits » ? Écris d'abord le nombre attendu d'après les règles (D078, D110,
   D121), puis fabrique le cas (une liste inscrite à l'étape 2 avec 40 variantes, présentée à l'étape 3 avec 10) et montre les
   trois nombres.
b. **Ouverture d'un tour.** Le code 4 de D119, puis ce que la dernière passe a ajouté à l'ouverture : la fenêtre
   (`boucle.refus_de_fenetre(periode, indice, racine, compare_a)`, D2), `--indice` (D114), `temoin_des_essais`, `nb_essais_lus`
   (F47), les reculs vus au banc (F48). Un refus en cache-t-il un autre au point de laisser passer une tricherie (un tour refusé
   pour sa fenêtre, rouvert avec une annonce tardive) ? Chaque refus laisse-t-il les deux journaux et le témoin octet pour octet
   comme avant ?
c. **Stabilité.** D118 (`reglages_sans_effet_d_un_cote`, `bornes`) face à la dernière passe : `periode` obligatoire dans chaque
   pièce chiffrée, le regard sur la zone de contrôle qui porte l'empreinte (G45), aucun frais gonflé par la stabilité (D093). Une
   fiche de stabilité avec un réglage sans effet d'un seul côté porte-t-elle tout ce que la porte réunie exige, et passe-t-elle la
   ligne « Périodes jugées » ?
d. **Plateau, familles et limite.** « ultime » : une liste gagnante au score mais annulée pour un recul non annoncé n'est ni un
   progrès ni un tour du plateau. Dernière passe : `_ligne_plateau(n, racine)`, `_familles(tours, n, racine)` (D6 : union des
   groupes), `_alternatives(n, racine)`. Un tel tour annulé compte-t-il dans les tours jugés, dans le plateau, dans les familles,
   dans les tours qu'exige la « limite atteinte » ? Une seule réponse partout ; écris-la.
e. Toute fonction que les deux équipes ont changée (fais-en la liste par fichier, y compris les aides de `tests_pieges.py` :
   `_tour`, `_champion_de_depart`, `_args`, `bac_a_sable`…) : relis le résultat réuni de chacune.

Pour chaque contradiction trouvée : la plus petite correction qui garde **les deux** règles ; si deux règles se contredisent
vraiment, la plus sévère gagne (celle qui refuse le plus), et tu l'écris dans « Décisions à noter ». Un piège par correction,
qui rate sur `1ce61e5`.

## Point 3 — D143 : le verdict final suit D118, et le réglage sans effet des deux côtés

« ultime » laisse deux choses dans `outils/verdict_final.py`, qu'elle n'avait pas le droit de toucher. Tu les fais dans cet ordre,
après les points 1 et 2. Section « D143 » dans ton rapport : A et B, l'essai avant et après, les pièges.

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

Pièges (famille G, à partir de G90), chacun raté sur le code d'avant :
1. un réglage mort des deux côtés, les autres tiennent : ligne 7 vraie, réglage nommé, part calculée sans lui ;
2. un réglage fragile (un voisin perdant) et trois réglages morts des deux côtés : ligne 7 **fausse** (0 sur 1). Une
   écriture qui compterait les morts comme « tient » donnerait 3 sur 4 et passerait : montre que ce piège la rate ;
3. tous les réglages morts des deux côtés : ligne vraie, et le texte le dit ;
4. à une porte (2 à 8), la même fiche avec un réglage mort des deux côtés reste refusée (cite le piège existant qui le
   montre, ou ajoute le cas).

## Point 5 — à l'étape 2, le premier du classement devient champion (D148, ajouté le 29 décembre)

**Le constat** (banc de l'étape 2, rapport `/tmp/claude-0/s/414212951476/scratchpad/wt/etape2d/rapports/etape2/porte_partie_B2b.md`, point 1
« Indice à historique court », et « À voir par le chef de projet », points 2 et 5 ; à lire, sans rien modifier dans cet espace).
La porte 2 (`outils/porte.py`, `_classement`) exige que le champion joue l'indice premier du classement, une fois tous les scores
refaits et rangés par la règle D052 (`_ordre_des_indices`). Mais la machine à boucles ne couronne qu'au-delà du bruit
(`outils/comparer.py`), sur la même période que le champion (`_refus_de_periode`), et chaque indice a sa fenêtre
(`refus_de_fenetre`). Deux impasses, toutes deux vues sur marché fabriqué :

- **indice à historique court premier par D052** (NETH25 dans la répétition) : trois refus. (a) sa liste « court » : « la période du
  candidat n'est pas celle du champion […] rejouer d'abord le champion » ; (b) la liste « court » du champion lui-même, donc le
  conseil donné en (a) : refusée aussi ; (c) `--premier` : « un champion existe déjà pour cette étape » ;
- **premier qui ne dépasse le champion que dans le bruit** : la comparaison rend « RIEN DE MIEUX », le champion reste sur un autre
  indice, et la porte reste fermée sur « le champion joue X, le premier du classement est Y ». Aucune commande n'en sort.

La demande du propriétaire (§7, étape 2) : « Classe-les selon ce qui compte : le score du §3. Le premier devient l'indice du bot. »
Le classement est donc la règle qui choisit l'indice ; la règle du bruit, elle, juge les améliorations d'un bot.

**La règle (D148).** À l'étape 2 **seulement**, la machine sait couronner « par le classement » :

1. c'est un tour comme les autres : ouvert sur l'indice premier (`--indice`), pari écrit avant, essais comptés, fermé par un mot
   clair, journal et état tenus. À toi de choisir la forme (une option de `juger`, une commande à part…) : la plus simple à vérifier ;
2. le juge **refait lui-même** tous les scores de `rapports/etape2/classement.json` (comme la porte le fait) et range les indices
   par D052. **Un seul code** pour la porte et pour la machine : pas de copie de la règle. Si tu déplaces `_refaire_l_indice`,
   `_ordre_des_indices` et `_peut_etre_premier` dans un module commun, inscris-le parmi les juges (`outils/empreintes.py`) et dis-le
   dans « Changements d'interface » ;
3. le couronnement se fait si, et seulement si : le classement est complet et fait avec les juges en place (`empreinte_juges`) ;
   l'indice du tour est le premier refait ; la liste présentée est exactement celle du classement pour cet indice (`table_long` d'un
   indice à historique long, `table_court` d'un indice à historique court ; même empreinte) ; elle passe le juge du score et
   `_peut_etre_premier` ; **la liste du champion en place est celle de son indice dans ce classement**, sur son propre protocole
   (même empreinte : sinon le classement ne décrit pas le champion en place) ; le champion en place joue un AUTRE indice (s'il joue
   déjà le premier : rien à couronner, la machine le dit, « RIEN DE MIEUX ») ;
4. le nouveau champion garde la période de sa liste (« court » pour un indice à historique court). Les règles existantes
   s'appliquent ensuite (un indice long face à un champion court se juge sur le court, et la porte demande de le rejuger) ;
5. le couronnement est **marqué** (« par le classement », avec les deux scores et l'empreinte du classement) dans le journal des
   boucles et dans l'état : la porte et un lecteur doivent le distinguer d'un couronnement au-delà du bruit. Les reculs annoncés
   (D119) ne s'y appliquent pas : le classement est le score du §3 seul ; écris-le dans le journal du tour ;
6. **la porte** exige en plus que la liste du champion soit celle du classement pour son indice (même empreinte). Regarde si
   elle le fait déjà ; sinon ajoute-le : aujourd'hui un champion faible pourrait jouer l'indice premier pendant qu'une AUTRE liste,
   meilleure, lui gagne ce rang dans le classement ;
7. rien ne change aux étapes 3 à 8.

**Ce qui doit marcher, de bout en bout, en bac à sable sur marché fabriqué** (les aides de `outils/tests_pieges.py` savent
fabriquer une étape 2 honnête) : (1) champion sur X, classement premier Y, tous deux à historique long, écart dans le bruit :
couronné, et la ligne du classement de la porte devient vraie ; (2) premier à historique court : couronné sur le protocole court,
les lignes « Périodes jugées » et du classement sont vraies ; (3) le champion joue déjà le premier : rien ne change.

**Ce qui doit être refusé** (un piège par cas, chacun raté sur le code d'avant quand il y a un « avant » ; numérotés à partir de
110) : la liste du deuxième du classement ; un score, un verdict ou un rang modifié à la main dans `classement.json` ; la liste du
champion remplacée dans le classement par une liste plus faible (empreinte différente de celle du champion) ; la liste du premier
retouchée après le classement ; un classement fait avec d'autres juges, ou incomplet ; la même demande à l'étape 3 ; un tour ouvert
sur un autre indice que le premier ; le même couronnement demandé deux fois ; un champion dont la liste n'est pas celle du
classement présenté à la porte.

**Limite à écrire si tu ne la fermes pas** : la liste « court » de l'indice à historique long qu'un indice court déplace n'est pas
refaite par le juge (c'est le banc qui l'écrit). Dis ce qui la vérifie aujourd'hui (la ligne de reproductibilité relance-t-elle le
classement ?) ; si un contrôle peu coûteux existe, ajoute-le avec son piège.

## Point 4 — relance, par familles

À la fin, relance chaque famille en entier sur ta branche : A, E, F, H, J et K hors verrou ; B, C, D, G et I derrière le verrou,
en arrière-plan (B dix-sept minutes, D treize, G quatorze, I treize, C quelques secondes, sans compter l'attente). Donne le compte
et la durée de chaque famille (E2 rate exprès : `donnees/scelle` est absent de ton espace). La machine a changé de noyau au
redémarrage de 02:10 UTC : la famille I (relances enfermées par le système) est à regarder de près. La batterie officielle
(`python3 outils/tests_pieges.py` sans lettre) n'est pas à lancer.

## Règles de travail

- Aucun seuil ne bouge. Un juge n'est jamais affaibli pour faire passer un piège. Le montage d'un piège ne change que s'il
  contredit une règle décidée par l'autre équipe ; chaque changement de ce genre est dans le rapport : ce que faisait le piège,
  pourquoi il contredit, ce qu'il fait maintenant, et la preuve qu'il rate encore quand on éteint sa règle.
- Chaque piège nouveau rate sur le code d'avant (`1ce61e5`, ou la variante fautive que tu décris), vérifié sur une copie.
- Tout ce qui touche un fichier hors de ta liste va dans « À faire ailleurs ».

## Réunion finale avec « limite » (travail du réparateur, à la fin)

L'équipe « limite » (branche `corr/limite`, espace `/tmp/claude-0/s/414212951476/scratchpad/wt/limite`, rapport
`rapports/etape1/corrections/limite.md`) finit de son côté la règle D124 dans `outils/rejouer_ticks.py` et `outils/porte.py`. Elle a
reçu la consigne de réunir ta branche si tu as fini avant elle. À la fin de ton travail, regarde :

- `corr/limite` contient déjà ta branche (`git merge-base --is-ancestor corr/union corr/limite`) : rien à faire, dis-le ;
- sinon, si « limite » a fini (son rapport sur sa branche a une section « Après la contre-vérification » :
  `git show corr/limite:rapports/etape1/corrections/limite.md` ; et `pgrep -af wt/limite` ne montre rien) : réunis `corr/limite` dans
  ta branche (attendu : trois zones en conflit dans `outils/porte.py` ; garde les deux travaux, le sien sur le rejeu et la
  limite, le tien sur le reste), relance toutes les familles, et vérifie que les pièges des trois équipes sont attrapés ensemble ;
- sinon écris « RÉUNION À FAIRE : corr/limite » en tête de ton rapport : le chef de projet réunira.

## Rapport attendu (`rapports/etape1/corrections/union.md`)

Une section par point (ce qui était faux, la cause, la correction, le piège, « avant » et « après » mesurés), puis « Changements
d'interface », « À faire ailleurs », « Décisions à noter », « Limites, et ce qui n'est pas prouvé ». Le réparateur ajoute « Après
la contre-vérification », avec les têtes réunies, le compte et la durée de chaque famille.
