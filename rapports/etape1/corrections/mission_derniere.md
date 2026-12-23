# Mission « dernière » — dernière passe sur les juges avant le gel : portes, verdict final, scellé, reproductibilité, restes de toutes les équipes

Équipe : un correcteur, un contre-vérificateur au contexte neuf (lecture seule), un réparateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/derniere`, branche `corr/derniere`. Verrou des calculs lourds : `lourd2.lock`.
Base : `c080c9d` = la branche principale (`557944d`) **plus la réunion provisoire de `corr/quater`** (tête de son correcteur,
`95d4732`). L'équipe « quater » n'a pas fini : son contre-vérificateur travaille, son réparateur ajoutera des commits. Tu pars de
son code tel qu'il est ; le réparateur de cette mission réunira la tête finale de `corr/quater` (voir le point 6 bis).

## Pourquoi

Les équipes de correction « ter », « ter2 », « bis » et « portes » sont réunies dans la branche principale, et ta branche a en plus le
travail du correcteur de « quater ». Chacune a laissé des points pour les fichiers des autres, écrits dans la section « À faire
ailleurs » de son rapport (`rapports/etape1/corrections/{ter,ter2,bis,portes,quater}.md`, `rapports/etape2/pieces_partie_A.md`). Un
contrôle de cinq relecteurs neufs a revérifié les 119 remarques de la relecture d'origine et en a laissé trois ouvertes et dix cas
voisins (point 6). Cette mission ferme tout ce qui touche un juge. **Les juges sont gelés juste après** : ce qui n'est pas corrigé
maintenant ne pourra plus l'être sans tout recalculer.

## Fichiers

- À toi : tous les juges de `outils/` (`porte.py`, `verdict_final.py`, `verifier_livraison.py`, `scelle.py`, `reproduire.py`,
  `qualite_donnees.py`, `temoin.py`, `boucle.py`, `essais.py`, `comparer.py`, `stabilite.py`, `rejouer_ticks.py`, `causalite.py`,
  `score.py`, `interdits.py`, `empreintes.py`, `verif_mt5.py`) et `outils/tests_pieges.py` (pièges nouveaux ; retouche d'un piège
  existant seulement si tu prouves qu'il attrape toujours le défaut qu'il visait). Plus aucune autre équipe ne travaille sur ces fichiers.
- Rapport : `rapports/etape1/corrections/derniere.md`.
- Fichiers du groupe « moteur » d'`outils/empreintes.py` (`labo/moteur.py`, `labo/moteur_ticks.py`, `labo/marche.py`, `labo/couts.py`,
  `labo/horaires.py`, `labo/donnees/acces.py`, `outils/temps.py`, `outils/verif_moteur.py`, `outils/calibrer_moteur.py`, `labo/config/`…),
  `outils/stats.py` et `labo/mesures/niveau_prudent.py` : le calibrage du moteur (plusieurs heures de calcul) et le niveau de prudence
  sont liés à leur empreinte. Le point 6.8 te demande de toucher `labo/moteur.py` et `labo/moteur_ticks.py` : fais-le. Tout autre
  changement dans ces fichiers ne se fait que sur un défaut prouvé ; écris alors en tête de ton rapport « PIÈCES À REFAIRE », avec le
  fichier et la raison. Le calibrage sera refait par le chef de projet après ta mission.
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
   (journal des boucles, rapport du juge qu'elle a lancé), jamais dans `limite_atteinte.json`. Depuis « quater », la machine à
   boucles écrit l'indice du tour à son ouverture (`ouvrir --indice`, champ `indice` du tour, du jugement et du champion) : sers-t'en ;
   un tour sans indice ne compte pour aucun indice. À l'étape 2, le classement de tous les indices (`classement.json`, déjà
   exigé) tient lieu de cette condition.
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
  champ « bon » est écrit à la main. Ce piège rate aujourd'hui pour une autre raison : voir le point 6.1.
- Chaque nom de piège déclaré dans `outils/tests_pieges.py` doit figurer une seule fois ; la batterie entière doit pouvoir tourner
  d'un seul tenant et donner le même résultat deux fois de suite (aucune attente en secondes dont dépend un résultat).

## Point 6 — ce que le contrôle avancé des 119 remarques a laissé ouvert

Cinq contrôleurs ont revérifié les 119 remarques sur le code réuni. Leur compte rendu, mot pour mot, est dans
`rapports/etape1/corrections/restes_controle_avance.md` : lis-le en entier. Trois remarques sont ouvertes, dix gardent un cas voisin
nouveau. Chaque point ci-dessous est une décision du chef de projet (D108 à D112), à appliquer avec son piège.

1. **Piège F12 cassé par la réunion** (A20, S13, T205). Sur le code réuni la famille F donne 41/42 : le cas honnête de F12 lance
   `verdict_final.py --sans-marche` sans le bot de l'étape 8 ni verdict inscrit, que ce juge exige depuis « portes ». Le juge est bon ;
   refais la fabrique du piège (`_f_etapes_sans_liste`) comme celle de G26, sans retirer aucune des douze tricheries.
2. **Périodes jugées figées** (A05, décision D108). Les protocoles de D052 — long `2021-01-01` → `2025-12-01`, court `2025-01-01` →
   `2025-12-01` — valent pour toutes les étapes 2 à 8. Le fichier existe déjà : `labo/config/periodes_jugees.json` (écrit par le chef de
   projet ; le banc de l'étape 2 le lira aussi). Ajoute-le aux juges (`empreintes.JUGES`), sans toucher à `labo/config/decoupage.json`, et
   fais-le lire par la porte : aucune date de protocole n'est écrite ailleurs dans un juge. La porte refuse un champion, un classement
   (`classement.json`, « periodes ») ou une pièce jugés sur une autre fenêtre ; un indice à historique court n'a que le protocole
   court. Si c'est possible sans casser les fabriques des pièges, la machine à boucles refuse aussi d'ouvrir le premier tour jugé
   d'une étape sur une autre fenêtre ; sinon la porte seule, et dis-le. Piège : champion honnête jugé sur une fenêtre choisie
   (par exemple 2023 seul) → porte fermée, ligne jamais négociable.
3. **Journal des essais raccourci** (A10). `outils/essais.py` (`lire`) et `outils/comparer.py` ne disent rien quand le journal des
   essais a été effacé ou raccourci : 500 variantes inscrites, journal effacé, le compte revient à 0 et une comparaison rend
   « candidat ». Seule la porte le voit, plus tard. Fais-le voir tout de suite : la machine à boucles garde à chaque tour le compte lu,
   et une comparaison est une panne (pas un verdict) quand le compte lu est plus petit que le dernier compte gardé. Piège.
4. **Familles vraiment différentes** (A15, décision D109). `boucle.meme_nom(« cassure », « cassure matinale »)` est faux : un mot
   ajouté suffit à faire une famille. Un script ne peut pas juger le sens ; le sous-agent du défi le peut. `defi.json` doit donc
   porter « familles » : pour chaque nom de famille des tours jugés de l'étape, son groupe (deux noms pour une même idée = un seul
   groupe) et une raison. La porte compte les groupes (jamais plus que ce que `meme_nom` compte déjà) pour les alternatives, le
   plateau et la « limite atteinte ». Format commun avec le banc de l'étape 2 (qui écrira ce fichier) :
   `"familles": [{"groupe": "cassure d'un niveau", "noms": ["cassure", "cassure matinale"], "raison": "même idée : …"}, …]`,
   un nom dans un seul groupe, une raison d'au moins 20 caractères par groupe. Sans ce champ la ligne du défi est fausse. Une
   famille de tour jugé absente de tous les groupes n'ajoute rien au compte (les tours qui essaient les propositions du défi
   viennent après lui : ils ne peuvent pas y être) ; la porte l'affiche. Pièges : quatre noms regroupés en deux par le défi →
   alternatives insuffisantes ; champ absent ; famille absente des groupes → pas comptée ; un nom dans deux groupes → refus ;
   deux noms que `meme_nom` dit identiques, séparés en deux groupes → un seul compté.
5. **Un tour jugé dit ses essais** (T106, T206, A01, décision D110). Aux étapes 2 à 8, le rapport de chaque tour jugé dit combien
   de variantes il a essayées (au moins 1), et le compteur les porte sous le numéro de ce tour : un rapport muet, ou un compte que
   le compteur n'a pas, est un refus de la porte (ligne jamais négociable). `score.calculer` reste une fonction sans effet de bord.
   Piège : 40 listes notées par un script, la meilleure présentée dans un tour au rapport muet → porte fermée ; le même tour avec
   ses 40 essais inscrits → ligne vraie.
6. **L'épreuve finale refait elle-même la liste aux frais durs** (T107, décision D111). Une liste « durcie » dont entrées et
   sorties sont décalées du même quart de spread ne paie rien au total, et `frais_durs` dit oui. Pendant l'ouverture du scellé,
   `verdict_final` (`_juger_sur_le_marche`) rejoue donc lui-même les décisions inscrites avec le moteur et le spread × 1,5
   (`FACTEUR_FRAIS_DURS`), note cette liste, et ne croit plus celle qu'on lui présente (égale à la sienne, ou refusée). Les
   contrôles ordre par ordre de D101 restent comme contrôle de cohérence. Piège : la liste décalée d'un quart de spread → refusée.
7. **Verdict relu après coup** (T205). Après un verdict « NON VALIDÉ » inscrit, un `temoins.json` réécrit à la main fait dire
   « VALIDÉ », code 0, à `verdict_final.py <dossier> --sans-marche`, et la machine à boucles ferme alors un tour de l'étape 10
   « AMÉLIORÉ ». `_exiger_les_pieces_inscrites` doit comparer **toutes** les pièces (dont `temoins.json`) aux empreintes du
   registre, et le verdict refait au verdict inscrit : un écart est un refus, sans rien montrer, code différent de 0. Piège.
8. **Ordres sans heure limite et prix non finis** (M13, P7, décision D112). `labo/moteur.py` (`simuler`) accepte `t_limite=None`
   (l'ordre reçoit `SANS_LIMITE` sans erreur, position encore ouverte à la fin des données) alors que `simuler_ticks` le refuse ;
   une heure limite NaN n'est qu'un avertissement ; des prix `mo`, `mh`, `ml`, `mc` NaN sont acceptés, et `simuler_ticks` accepte un
   demi-spread NaN. Les deux moteurs refusent ces cas de la même façon (erreur claire, sauf `sans_limite=True` pour l'heure
   limite). Cas à ajouter aux pièges C12 ou D46. Mesure que la vitesse du moteur ne change pas (même banc avant et après).
9. **Piège I9 raté sur le code réuni, corrigé par le chef de projet (D113).** `outils/verif_mt5.py` demandait le nom de
   l'utilisateur au système à son import ; le juge de causalité ferme les fichiers pendant qu'il importe le module d'un générateur, et
   celui des pièges importe tous les juges. Le dossier commun de MT5 est maintenant calculé à l'usage (`mt5_commun()`). Vérifie
   qu'aucun autre module importé par `outils/tests_pieges.py` ne lit ou n'interroge le système à son import, et que la famille I
   passe en entier ; si un de tes changements ajoute un import en tête d'un juge, relance I.
10. Les autres restes de l'annexe (sections 3 et 4) : pour chacun, dis en une ligne s'il est fermé par un point de cette mission,
   par « quater », ou s'il reste une limite écrite (avec la décision ou le rapport qui la porte). N'en corrige aucun de plus sans
   un essai qui montre un faux résultat.

## Point 6 bis — restes de « quater »

Le correcteur de « quater » (rapport `rapports/etape1/corrections/quater.md`, sections « Changements d'interface » et « À faire
ailleurs ») a donné à chaque juge de mérite le levier de l'indice, regroupé les regards par champion (`scelle.compter_regards`) et
ajouté le facteur des frais gonflés (`spread_x`, décision D093). Il laisse aux portes :

1. `outils/porte.py`, là où le score du champion est recalculé (ligne 122 dans sa version) : le levier de l'indice du champion,
   `levier_max=score.compte_de(c.get("indice"))["levier_max"]`. Cherche tous les autres appels de `score.calculer` des portes et du
   verdict final : aucun ne doit noter une vraie liste avec le levier 20 par défaut.
2. `outils/porte.py` refuse, aux étapes 2 à 8, un champion, un tour jugé ou un rapport de juge de mérite (témoin, causalité, rejeu au
   tick, stabilité) dont `indice` est `null`, ou dont `indice` et `levier_max` ne sont pas ceux du champion (un tour jugé sur un
   autre indice que celui du champion garde le sien : c'est permis, c'est même demandé par le point 1.2). Ligne jamais négociable.
   Pièges : champion sans indice ; rapport du témoin fait pour un autre indice ; petit indice jugé avec le levier d'un grand.
3. `outils/verdict_final.py`, `frais_durs` : la seconde liste est notée avec
   `score.calculer(table_durs, periode, levier_max=levier, spread_x=FACTEUR_FRAIS_DURS)` — le même facteur 1,5 que celui qui fabrique
   la liste (point 6.6) — et les autres notes du verdict (liste jugée, voisins) avec `levier_max=levier`,
   `levier = score.compte_de(indice)["levier_max"]`. C'est le point 3 de cette mission : dis ce qui en reste.
4. **Réunion finale de « quater » (réparateur de cette mission).** Quand l'équipe « quater » a fini, sa branche `corr/quater` a des
   commits de plus que `95d4732` (`git log 95d4732..corr/quater`). Réunis-les dans ta branche (`git merge --no-ff corr/quater`),
   résous les conflits en gardant les deux intentions, relis son rapport mis à jour (« À faire ailleurs », défauts du
   contre-vérificateur : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/quater_verif/RAPPORT.md`), traite ce qui te
   revient, puis relance les familles touchées. Si la branche n'a pas avancé, écris-le : le chef de projet fera la réunion.

Les restes du banc B2a pour un juge, s'il y en a, seront traités à part par le chef de projet.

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
