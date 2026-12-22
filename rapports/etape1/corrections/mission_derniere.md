# Mission « dernière » — dernière passe sur les juges avant le gel : portes, verdict final, scellé, reproductibilité, restes de toutes les équipes

Équipe : un correcteur, un contre-vérificateur au contexte neuf (lecture seule), un réparateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/derniere`, branche `corr/derniere`. Verrou des calculs lourds : `lourd2.lock`.

## Pourquoi

Toutes les équipes de correction sont réunies dans la branche principale : « ter », « ter2 », « bis », « portes », « quater », et
le banc de l'étape 2. Chacune a laissé des points pour les fichiers des autres, écrits dans la section « À faire ailleurs » de son
rapport (`rapports/etape1/corrections/{ter,ter2,bis,portes,quater}.md`, `rapports/etape2/pieces_partie_A.md`,
`rapports/etape2/tours_partie_B2a.md`). Cette mission ferme tous ceux qui touchent un juge. **Les juges sont gelés juste après** :
ce qui n'est pas corrigé maintenant ne pourra plus l'être sans tout recalculer.

## Fichiers

- À toi : tous les juges de `outils/` (`porte.py`, `verdict_final.py`, `verifier_livraison.py`, `scelle.py`, `reproduire.py`,
  `qualite_donnees.py`, `temoin.py`, `boucle.py`, `essais.py`, `comparer.py`, `stabilite.py`, `rejouer_ticks.py`, `causalite.py`,
  `score.py`, `interdits.py`, `empreintes.py`, `verif_mt5.py`) et `outils/tests_pieges.py` (pièges nouveaux ; retouche d'un piège
  existant seulement si tu prouves qu'il attrape toujours le défaut qu'il visait). Plus aucune autre équipe ne travaille sur ces fichiers.
- Rapport : `rapports/etape1/corrections/derniere.md`.
- À ne pas toucher sans défaut prouvé : les fichiers du groupe « moteur » d'`outils/empreintes.py` (`labo/moteur.py`, `labo/moteur_ticks.py`,
  `labo/marche.py`, `labo/couts.py`, `labo/horaires.py`, `labo/donnees/acces.py`, `outils/temps.py`, `outils/verif_moteur.py`,
  `outils/calibrer_moteur.py`, les fichiers de `labo/config/`…), ni `outils/stats.py`, ni `labo/mesures/niveau_prudent.py` : le calibrage
  du moteur (plusieurs heures de calcul) et le niveau de prudence sont liés à leur empreinte et viennent d'être refaits. Si l'un d'eux a
  un vrai défaut, corrige-le, et écris en tête de ton rapport « PIÈCES À REFAIRE » avec le fichier et la raison.
- Pas à toi : `labo/banc/` (équipe du banc), `labo/portable/`, `labo/experiences/`, `docs/`. Ce qui les concerne va dans
  « À faire ailleurs », avec le nom exact de la fonction et du champ.
- Ne valide jamais dans git un journal ou un registre modifié par tes essais (`rapports/scelle/registre.json`, `rapports/essais/`,
  `rapports/boucles/`) : tes essais travaillent dans des dossiers temporaires, comme le font les pièges. Le dépôt a maintenant un vrai
  journal des essais (`rapports/essais/journal.jsonl`, 40 384 essais des bancs provisoires) : aucun piège ne doit le lire ni l'écrire.

## Point 0 — l'état de chaque point sur le code réuni

Plusieurs points ci-dessous ont peut-être déjà été faits par une autre équipe sans qu'elle le sache. Pour chacun, regarde d'abord le
code réuni : s'il est déjà fait, écris « déjà fait » avec la ligne du code et le piège qui le prouve ; sinon, corrige. Relance aussi,
avant toute correction, les familles A, F, J, K, E (hors verrou) et C (derrière le verrou), toutes courtes, pour partir d'un état connu (E2 a besoin de `donnees/scelle`, absent
exprès de ton espace : il rate, c'est attendu).

## Point 1 — le témoin au hasard et la « limite atteinte » (décision D099, à appliquer)

Aujourd'hui `outils/porte.py` range « Pièce : le champion bat les deux témoins au hasard » parmi les lignes jamais négociables. Le
propriétaire a écrit : la porte « renvoie 0 seulement si tout est vrai, ou si la « limite atteinte » du §2 est prouvée », et au §2 :
« Aucune version ne gagne : change de famille d'idées, puis d'indice » ; « Une porte reste fermée après des tentatives nombreuses et
variées : garde la meilleure version, écris « limite atteinte » avec les preuves, continue ; le verdict final en tient compte ».
Battre le hasard dit si le bot est bon, pas si le chiffre est vrai. Donc :

1. Aux étapes 2 à 8, la ligne du témoin devient négociable : elle peut être excusée par `limite_atteinte.json`, aux conditions qui
   existent (`LIMITE_TOURS` tours jugés dans `LIMITE_FAMILLES` familles, lignes déclarées, explication, preuves = rapports de tours jugés).
2. À partir de l'étape 3, quand la ligne du témoin fait partie des lignes excusées, les tours jugés de l'étape doivent couvrir **au
   moins deux indices** (celui du champion et un autre). L'indice d'un tour se lit dans ce que la machine à boucles a écrit elle-même
   (journal des boucles, rapport du juge qu'elle a lancé), jamais dans `limite_atteinte.json`. S'il n'y est pas aujourd'hui, fais-le
   écrire par `outils/boucle.py` à l'ouverture ou au jugement du tour, à partir du symbole des listes jugées. À l'étape 2, le
   classement de tous les indices (`classement.json`, déjà exigé) tient lieu de cette condition.
3. Restent jamais négociables : la fiche du champion, le futur (causalité, recherche et contrôle), le rejeu au tick, la
   reproductibilité, « la configuration pilote le bot, et chaque voisin sort du même bot », « la liste de la zone de contrôle vient du
   bot », les juges intacts, les journaux, les essais comptés, la porte précédente, le défi, un tour ouvert, un progrès caché.
4. La porte affiche en clair chaque ligne excusée ; `porte_N.json` garde la mention ; `outils/verifier_livraison.py` exige que
   `VERDICT.md` cite en tête chaque étape passée par « limite atteinte » **avec ses lignes excusées** (vérifie ce qui existe déjà).
5. Rien ne change à l'étape 10 : battre nettement les entrées au hasard et résister à la correction du nombre d'essais restent deux
   des dix lignes du verdict, sans excuse possible.
6. La notice en tête de `outils/porte.py` est mise à jour.

Pièges (famille G), chacun raté sur le code d'avant ou sur la variante fautive que tu décris :
- étape 2 honnête où aucun bot ne bat le hasard, 12 tours jugés dans 4 familles, `limite_atteinte.json` complet → franchie « par
  limite atteinte », la ligne du témoin citée ;
- la même avec 11 tours, ou 3 familles, ou la ligne du témoin absente de `lignes`, ou une preuve qui n'est pas un rapport de tour
  jugé → fermée ;
- la même avec un champion qui lit le futur, ou qui ne se rejoue pas au tick, ou qui ne se reproduit pas → fermée ;
- étape 3 : tours sur un seul indice → fermée ; avec un tour jugé sur un second indice → franchie par « limite atteinte » ;
- des trades au hasard présentés comme champion, sans fichier de limite → fermée (le piège existant doit toujours le prendre) ;
- livraison : `VERDICT.md` qui ne cite pas l'étape ou ses lignes excusées → refusée.
Si des pièges existants supposaient « le témoin ne se négocie jamais », réécris-les à la règle nouvelle et dis lesquels.

## Point 2 — `outils/porte.py` : accords avec les juges réunis

Relevés dans les rapports de « ter » et de « bis » (détail dans leurs sections « À faire ailleurs ») :
- tours des étapes sans liste d'ordres : relire `juge_lance` (projet, copie du rapport) ; un fichier présenté n'est jamais cru ;
- vérifier la ligne « ouverture » de chaque tour au compteur des essais ;
- contrôler `champion_battu.periode` ; ne croire une comparaison que si elle est au journal des boucles ;
- exiger l'empreinte du champion dans les regards de contrôle de ses pièces ;
- lire `ordres_moyens` (et non `trades_moyens`) dans le rapport du témoin ; accepter `compare_a` du juge de reproductibilité ;
- ne pas attendre un motif de regard qui commence par `MOTIF_REGARD`, ni un nombre exact de copies retirées ;
- refuser un champion jugé sans son indice ;
- quand la porte relance le témoin d'un champion venu d'une étape antérieure, elle lui passe `variantes_d_origine` (lisible dans sa
  ligne « comparaison » du compteur) et `outils/temoin.py` l'ajoute au nombre de variantes (reste de « ter2 ») ;
- `outils/boucle.py` (`_reculs_annonces`) reconnaît aussi une liste vue seulement parmi les Sharpe d'un banc (reste de « ter2 »).

## Point 3 — le levier de l'indice et les frais gonflés, partout

- Chaque appel à `score.calculer` d'un juge passe le levier de l'indice (`score.levier_du_compte(indice)`) : contrôle-les tous
  (`grep -n "score.calculer(" outils/*.py`). Pour les tirages du témoin, dis quelle règle est la bonne (mêmes tailles que la
  stratégie) et prouve-la par un piège : un champion qui ne gagne que par un levier interdit ne doit battre aucun témoin.
- Décision D093 : le plafond de vraisemblance du spread déclaré se juge aux frais réels. Quand un juge gonfle lui-même les frais
  (stabilité, `verdict_final.frais_durs` aux frais × 1,5), il passe au score le facteur que « quater » a ajouté : une liste honnête
  d'un indice au spread large (SPN35, STOXX50) ne doit plus être refusée pour ce seul plafond, et une liste au spread inventé doit
  toujours l'être. Un piège pour chaque sens.

## Point 4 — scellé, reproductibilité, qualité des données

- `outils/scelle.py` : `inscrire_verdict` reçoit lui-même les pièces et les lignes fausses, et les écrit au registre dans la même
  opération que le verdict. Aujourd'hui `verdict_final.py` les écrit juste avant ; un appel direct ne les écrit pas (la porte 10 le
  refuse, mais le registre reste incomplet). Piège : appel direct sans pièces → refusé, rien d'inscrit.
- `outils/reproduire.py` : une commande de relance qui lit un fichier hors du projet est refusée pour **toutes** les pièces (défaut
  V5 du contre-vérificateur des portes : encore acceptée pour les pièces autres que le champion et ses voisins). Dis ce qui est
  permis (le projet, `donnees/` par le gardien, les dossiers temporaires que la relance crée elle-même) et prouve-le par un piège :
  une commande qui recopie un résultat tout fait depuis l'extérieur doit être refusée.
- `outils/qualite_donnees.py` : le rapport garde l'empreinte des juges (`empreinte_juges`) et la porte 1 la compare ; un rapport fait
  avec d'anciens juges est refusé. Vérifie que toutes les lectures passent par `acces.meta_mois`.

## Point 5 — pièges qui manquent

- Décision D098 (`outils/essais.py` lancé comme un script) : dans une copie jetable du projet, `python outils/essais.py noter …`,
  `variantes --etape 2` et `compte --etape 2`, lancés depuis le projet puis depuis un autre dossier, chacun avec une limite de temps.
  Le piège doit rater sur le code d'avant (erreur d'import) et sur la demi-correction (chemin ajouté seul : `noter` attend sans fin).
  Fais le même contrôle pour chaque juge qui a une ligne de commande : lancé comme l'indique sa notice, il répond.
- Piège F12 : un tour d'une étape sans liste d'ordres (1, 9, 10, 11) ne peut pas être fermé « AMÉLIORÉ » avec un rapport dont le
  champ « bon » est écrit à la main. Si F12 le prend déjà, dis-le avec la preuve.
- Chaque nom de piège déclaré dans `outils/tests_pieges.py` doit figurer une seule fois ; la batterie entière doit pouvoir tourner
  d'un seul tenant et donner le même résultat deux fois de suite (aucune attente en secondes dont dépend un résultat).

## Point 6 — restes de « quater » et du banc B2a

(À compléter par le chef de projet à la réunion de ces deux équipes : leurs sections « À faire ailleurs ».)

## Point 7 — relance de tout, par familles

À la fin, relance chaque famille en entier sur ta branche : A, F, J, K, H et E hors verrou ; B, C, G, D, I derrière le verrou, en
arrière-plan (B vingt minutes, G neuf, D quinze, I douze, C quelques secondes). Donne le compte de chaque famille et sa durée. La batterie officielle
(`python3 outils/tests_pieges.py` sans lettre, qui écrit `rapports/etape1/pieges.json`) n'est pas à lancer : le chef de projet la lance
après la réunion.

## Règles de travail

- Lis d'abord `rapports/etape1/corrections/CONSIGNES.md` : elles valent en entier, sauf la liste des fichiers (celle de cette mission).
- Français simple. Aucun nom de modèle d'IA ni de son éditeur dans les fichiers ou les messages de commit.
- Un juge ne se modifie jamais pour faire passer un résultat : aucun seuil existant ne bouge. Un piège par correction, qui rate sur
  le code d'avant (vérifie-le sur une copie).
- Ne lance jamais `python3 outils/porte.py <N>` sans `--sans-enregistrer` dans le vrai dépôt, ni aucun gel (`outils/empreintes.py geler`).
- Commits sur la branche `corr/derniere`, sans pousser. Messages en français.
- Si tu reprends un travail coupé : regarde `git log` et `git status` de l'espace, relis le rapport en cours, et continue.

## Rapport attendu (`rapports/etape1/corrections/derniere.md`)

Pour chaque point : « déjà fait » avec sa preuve, ou ce qui a changé, l'essai qui montre le défaut avant et sa disparition après, les
pièges ajoutés. Puis : le compte et la durée de chaque famille, les changements d'interface (noms exacts des arguments et des champs
nouveaux), « À faire ailleurs » (banc de l'étape 2, étapes 9 à 11), les décisions à noter, les limites, ce qui n'est pas prouvé.
