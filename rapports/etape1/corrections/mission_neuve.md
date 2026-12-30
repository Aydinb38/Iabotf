# Mission « neuve » — la correction du nombre d'essais sur des journées qui n'ont servi à choisir personne (décision D154)

> À lire avec `rapports/etape1/corrections/CONSIGNES.md`, le rapport `rapports/etape1/corrections/dispersion.md`
> (en entier : la mesure, la règle de choix, « Après la contre-vérification », « À faire ailleurs », « Limites »)
> et la décision D147. Base : la tête réunie des juges (« union », « limite », « commun », « dispersion »).

## Pourquoi

Le contre-vérificateur statisticien de « dispersion » a trouvé quatre défauts que cette équipe ne pouvait pas régler seule.

1. **V2 — l'épreuve finale est fermée sans raison.** À l'étape 10, le bot est jugé une seule fois sur les journées scellées
   (environ 140 aujourd'hui). Ces journées n'ont servi à choisir personne. Pourtant la ligne 3 du verdict final
   (`outils/verdict_final.py`, « Résiste à la correction du nombre d'essais ») corrige son Sharpe comme s'il avait été
   choisi parmi tous les essais **sur ces journées**. Résultat mesuré : il faut un Sharpe d'environ 0,64 à 0,70 par jour
   (10 à 11 par an) pour être vu neuf fois sur dix. Un bot vrai serait dit « NON VALIDÉ » : le juge ne dirait plus la vérité.
2. **V3 — à un, deux ou trois essais, le hasard passe trop souvent.** La dépendance entre journées n'entre que dans la
   barre du nombre d'essais, pas dans l'erreur du Sharpe du champion. Avec un seul essai et des journées liées
   (lien 0,3 à 0,5), 12 à 17 % de champions sans avantage passent, au lieu de 5 % au plus.
3. **V4 — une durée absurde au compteur abaisse la barre.** `outils/essais.py` accepte une ligne à un milliard de
   journées ; assez de lignes de ce genre gonflent la durée des essais et abaissent la barre.
4. **Restes de « dispersion »** : `labo/mesures/correction_essais.py` manque à `JUGES_LANCES` (`outils/boucle.py`) ;
   la pièce `correction_essais` manque aux listes de pièces des pièges G20 et G21.

## La règle (décision D154)

**A. Sur une fenêtre neuve, on compte les regards, pas les essais de la recherche.** L'effet que le §6 demande de corriger
(« plus tu optimises, plus le hasard fabrique de faux champions ») n'existe que là où un choix a été fait. Sur une fenêtre
qui n'a servi à choisir personne, le nombre d'essais qui entre dans la correction est **le nombre de regards sur cette
fenêtre** : le nombre d'ouvertures de la zone scellée inscrites au registre (`rapports/scelle/registre.json`), celle en
cours comprise. Une ouverture : un essai. Deux ouvertures : deux essais, et la barre monte.

**B. L'erreur du Sharpe porte la dépendance.** Sur une fenêtre neuve, l'erreur du Sharpe du champion est multipliée par
la racine du facteur prudent (dépendance entre journées, forme) de la règle retenue par « dispersion », pour que le test
tienne 5 % de faux champions même à un seul regard.

**C. La mesure choisit la règle exacte.** Même programme (`labo/mesures/correction_essais.py`), **même règle de choix**
que « dispersion » (une règle est admise si la borne haute de l'intervalle de Clopper-Pearson à 95 % de son taux de faux
champions ne dépasse 5 % dans aucun cas ; parmi les admises, celle qui voit le plus petit avantage neuf fois sur dix
gagne), graine nouvelle, toutes les familles de la dernière manche de « dispersion » (journées liées comprises).
Cas « fenêtre neuve » : au moins 100, 140, 180 et 250 journées ; 1, 2, 3 et 5 regards ; essais de la recherche 1 000,
10 000 et 50 000 pour les règles qui s'en servent. Règles candidates, **écrites et enregistrées dans git avant le premier
lancement complet** :

- N0 : la règle d'aujourd'hui (tous les essais, comme si le choix avait été fait sur la fenêtre) — le témoin ;
- N1 : la règle mixte proposée par le contre-vérificateur (1 / journées des essais × les facteurs de la règle retenue,
  tous les essais) ;
- N2 : la règle des regards (A et B) avec les facteurs de la règle retenue ;
- N3 et suivantes : les variantes que tu juges utiles (autre nombre d'erreurs types, autre facteur), déclarées avant.

Pour 2 regards et plus, la barre est le plus grand Sharpe attendu de ce nombre d'essais sans avantage ; pour un petit
nombre d'essais, la formule approchée ne vaut plus (elle n'a pas de valeur à 1) : calcule la valeur exacte et prouve-la.

**Pari écrit avant la mesure (chef de projet).** N2 tient 5 % dans toutes les familles et voit un avantage plus petit
que N1. Abandon de N2 si elle dépasse 5 % dans un seul cas : alors N1 si elle tient ; si aucune règle « neuve » ne tient,
N0 reste dans le juge, et tu écris clairement que l'épreuve finale reste presque fermée, avec les chiffres.

**D. Qui peut dire qu'une fenêtre est neuve.** Seul le verdict final, et le juge le vérifie : la période jugée est tout
entière dans la zone scellée, l'ouverture est inscrite au registre, et le nombre de regards est **lu** au registre,
jamais donné à la main. Registre absent, illisible ou sans ouverture : la ligne est fausse (jamais la règle la plus
douce par défaut). Une période qui n'est pas tout entière dans la zone scellée (répétition, marché fabriqué) est jugée
avec la règle générale et tous les essais, et la ligne le dit.

**E. Partout ailleurs, rien ne change.** Portes 2 à 8, stabilité, machine à boucles : la règle retenue par
« dispersion », avec **tous** les essais comptés. La correction avec tous les essais reste donc exigée là où le bot a été
choisi ; aucun autre juge que le verdict final ne peut obtenir la règle « neuve » (un piège le vérifie).

**F. La phrase du verdict.** La ligne 3 dit, en français simple : le nombre de regards sur les journées scellées, le
Sharpe, la probabilité, le nom de la règle ; et, pour information, le nombre de tous les essais comptés pendant la
recherche, avec le rappel que la correction avec tous ces essais a été appliquée par les portes sur les données où le
bot a été choisi. C'est cette phrase, mot pour mot, que `VERDICT.md` reprendra.

**G. Durée impossible au compteur (V4).** Tous les essais restent comptés, mais une ligne dont la durée est impossible
(plus de journées qu'il n'y a de jours ouvrés entre le premier jour des données et la fin de la zone de contrôle, ou
moins d'une journée) ne doit jamais abaisser la barre. Choisis la solution la plus simple qui tient (refus à
l'inscription, et durée ignorée à la lecture pour une ligne déjà là), prouve-la par un piège.

## Ce qui ne change pas

- `SEUIL_DSR` (0,95), le compte des essais, les autres lignes du verdict final (témoins au hasard, frais durs,
  quelques trades, quelques journées, réglages voisins), le juge du score, le classement, la machine à boucles.
- La règle générale retenue par « dispersion » et son choix : tu ne la rechoisis pas. La pièce
  `rapports/etape1/correction_essais.json` est à refaire puisque `outils/stats.py` et le programme changent ; ses cas
  généraux gardent leurs graines : si leur choix venait à changer, arrête-toi et écris-le.
- Aucun seuil ne bouge ; une vérité ne devient jamais excusable ; rien n'est rendu plus tendre pour faire passer un cas.

## Ce qu'il faut prouver

1. **Le défaut, refait sur le juge de la base** : (a) un champion à avantage vrai (0,3 par jour) sur 140 journées
   neuves, 47 000 essais au compteur : refusé presque toujours par la ligne 3 ; (b) un champion sans avantage, journées
   liées, un seul essai : accepté plus de 5 % des fois.
2. **La mesure** : programme, règles candidates et règle de choix dans git avant tout lancement complet ; pièce refaite ;
   choix sorti de la fonction, pas d'un rangement à la main ; taux, intervalles et plus petit avantage vu, cas par cas.
3. **Le juge** : la règle choisie est dans `outils/stats.py` sous un nom que la porte 1 compare à la pièce (comme la
   règle générale) ; `outils/verdict_final.py` l'applique selon D. Cas joués de bout en bout en bac à sable : registre à
   une, deux, trois ouvertures ; période à cheval sur la zone scellée ou hors d'elle ; registre absent, illisible, sans
   ouverture, retouché ; champion vrai accepté, champion sans avantage refusé ; journées liées.
4. **La phrase** de la ligne 3, dans chaque cas.
5. **V4** et les restes de « dispersion » (`JUGES_LANCES`, G20, G21).
6. **Rien ne recule** : les pièges A60 et suivants de « dispersion » ; la ligne de la porte 1 vraie sur la pièce refaite
   et fausse sur chaque falsification ; le chemin du pire (G92) va toujours jusqu'à « NON VALIDÉ » ; toutes les familles,
   une par une (E2 excepté dans un espace sans `donnees/scelle`).
7. **Chaque règle nouvelle, éteinte, fait rater au moins un piège.**

## Fichiers

- À toi : `outils/stats.py`, `outils/verdict_final.py` (la ligne 3 et ce qu'elle lit), `labo/mesures/correction_essais.py`,
  `outils/essais.py` (V4 seulement), `outils/boucle.py` (`JUGES_LANCES` seulement), `outils/porte.py` (la ligne de la
  porte 1 qui lit la pièce, seulement), `outils/tests_pieges.py`, `rapports/etape1/correction_essais.json`.
- Pièges : à la suite dans chaque famille, sans jamais reprendre un numéro existant (K10 le vérifie) ; statistiques en
  famille A, verdict final et porte en famille G à partir de G140, compteur en famille B.
- Jamais : `outils/score.py`, `outils/classement.py`, `outils/scelle.py` (tu lis le registre par ses fonctions, tu ne
  changes pas ses règles), le reste de `labo/`, `docs/`.

## Rapport attendu

`rapports/etape1/corrections/neuve.md` : le défaut refait ; la mesure (cas, taux, choix) ; la règle dans le juge ; les
cas joués ; la phrase ; V4 et les restes ; pièges ; familles ; changements d'interface ; à faire ailleurs ; décisions à
noter ; limites et ce qui n'est pas prouvé ; durées.

## Complément du 30 décembre (fin de « dispersion », décision D155) — à lire avant de commencer

1. **La règle générale est R5c**, retenue à la quatrième manche de « dispersion » et confirmée par D155
   (`REGLE_VARIANCE_DU_HASARD = "R5c"`, `ERREURS_DEPENDANCE = 5`, `BLOCS_DEPENDANCE = 4`, `LIEN_MAX` retirée,
   `stats.variance_du_hasard(x, jours_des_essais, forme)`). Partout où cette mission dit « la règle retenue par
   « dispersion » », lis R5c. **L'enveloppe des familles est close** : les 22 familles de la quatrième manche, ni plus ni
   moins, servent à ton choix ; aucune n'est écartée à la main ; un cas qu'aucune règle candidate ne tient va dans les
   limites de la pièce, avec ses chiffres.
2. **La pièce contient déjà des cas « fenêtre neuve »** (`fenetre_neuve` : 22 familles, 140 journées, règle mixte
   seulement) et des cas à un, deux ou trois essais (`hors_du_choix`). Ils montrent les défauts V2 et V3 ; ta mesure les
   remplace ou les complète (1, 2, 3 et 5 regards ; 100 à 250 journées).
3. **Les graines des cas généraux ne bougent pas.** Chaque lot a sa propre graine : celle de la manche (20270101), le rang
   de la famille dans `FAMILLES`, le rang de la fenêtre dans `FENETRES`, le nombre d'essais, le numéro du lot. Donc :
   n'insère rien au milieu de `FAMILLES` ni de `FENETRES` (ajoute à la fin), ne change ni `GRAINE` ni les tirages des cas
   généraux ; tes cas nouveaux prennent une graine nouvelle, à toi. Pour les 217 cas généraux, la pièce refaite doit
   rendre exactement les mêmes comptes que la pièce d'aujourd'hui : compare-les cas par cas et écris le résultat ;
   `regle_retenue` reste R5c.
4. **La mesure peut tourner sur deux processus à la fois.** Puisque chaque lot a sa graine, l'ordre des lots ne change
   aucun chiffre. Lance deux groupes de familles disjoints (`--famille`), l'un derrière `lourd3.lock`, l'autre derrière
   `lourd4.lock`, par lots reprenables ; jamais plus de deux. Prouve sur un cas que le résultat est le même qu'avec un
   seul processus.
5. **Le contrôle final tourne en même temps que toi** : onze contrôleurs, en lecture seule, sur la même base, chacun
   dans sa copie. Ils se servent de `lourd.lock` et de `lourd2.lock` pour leurs pièges : tes familles lourdes (B, C, D, G,
   I) attendent leur tour derrière `lourd.lock` (`flock -w 12000`). Les sorties de toutes les familles sur la base sont
   dans `/tmp/claude-0/s/414212951476/scratchpad/tmp/reunion/` (un fichier par famille) : lis-les au lieu de relancer
   une famille que tu n'as pas touchée ; à la fin seulement, toutes les familles, une par une, sur ton code final.
6. **À un seul regard, la barre du hasard vaut zéro** : tout repose alors sur l'erreur du Sharpe (point B). Le projet a
   déjà un test qui tient compte des liens entre journées, `stats.p_student_par_blocs` (c'est lui qui sert à l'estimation
   prudente du score, exigée par une autre ligne du verdict). Tu peux le déclarer candidat (par exemple N4 : la règle des
   regards avec l'erreur par blocs). Dans tous les cas, mesure-le sur les mêmes tirages et dis dans le rapport, à 140
   journées et un regard, laquelle des deux lignes du verdict est la plus sévère : la ligne 3 ou l'estimation prudente.
