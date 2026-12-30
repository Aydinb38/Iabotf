# Mission « commun » — une seule liste par indice, et les journées communes pour comparer deux indices (D152)

Lis d'abord `rapports/etape1/corrections/CONSIGNES.md`, puis le rapport de l'équipe « union »
(`rapports/etape1/corrections/union.md`, sections « Point 5 », « Après la contre-vérification », « Décisions à noter » et « Limites ») et
celui de l'équipe « limite » (`rapports/etape1/corrections/limite.md`, section « Après la contre-vérification »). Ta base est la tête de
`corr/union`, qui contient déjà le travail des deux équipes.

## Pourquoi

Les indices n'ont pas tous le même historique. Dix se jugent sur le protocole « long », trois (historique court) sur le protocole
« court » (`labo/config/periodes_jugees.json`). Les juges d'aujourd'hui comparent mal deux indices de classes différentes :

1. **Une impasse** (défaut N3 du contre-vérificateur d'« union ») : un indice long qui bat un champion à historique court est couronné
   sur « court ». La porte le refuse ensuite pour toujours, et aucune commande ne le rejuge sur « long ».
2. **Le sens inverse est interdit** : un indice à historique court ne peut jamais être jugé face à un champion long. À l'étape 8, un
   challenger à historique court ne pourrait donc jamais « repasser l'épreuve » (§7), et la porte 8 resterait fermée. De même, le §2
   (« aucune version ne gagne : change de famille d'idées, puis d'indice ») ne peut pas être suivi entre deux classes.
3. **Une seconde liste à croire** : un indice long a deux listes au classement, la longue et une liste « court » faite à part. Rien ne
   prouve qu'elles viennent du même réglage, et la seconde peut être affaiblie (défaut N1 du même contre-vérificateur).
4. **La ligne du challenger est fausse quand le challenger gagne.** Le §7 dit : « s'il gagne, il prend sa place ». Aujourd'hui la ligne
   « le challenger de l'étape 2 a repassé l'épreuve » n'est vraie que si le champion l'emporte : une issue prévue par le propriétaire
   ne passerait que par une « limite atteinte ».
5. **Le classement n'est pas refait à partir du marché** : seules la liste du champion et quelques listes « court » le sont. Une liste
   affaiblie d'un autre indice changerait l'indice du bot sans que la porte 2 le voie.
6. **Verdict final** : un réglage placé à une limite déclarée n'a de voisin que d'un côté ; si ce voisin est sans effet sur la zone
   scellée, le verdict est « NON VALIDÉ » pour une raison vide.

## La règle (décision D152)

**A. Une seule liste par indice.** Chaque indice n'a qu'une liste d'ordres par réglage : celle de son propre protocole. Le score
« court » d'un indice à historique long est **celui de sa liste longue, restreinte aux journées de la période courte** :

- la restriction garde les trades entiers (tels que le juge du score les reconstruit : des ordres fractionnés font un seul trade) dont
  tous les ordres sont dans la période courte, au sens où le juge du score l'entend déjà (son contrôle des « ordres hors de la période
  annoncée ») ; un trade à cheval sur un bord est écarté en entier, et leur nombre est dit dans le détail ;
- la liste restreinte est ensuite notée par `score.calculer` comme n'importe quelle liste jugée sur la période courte (capital de
  référence au début, levier de l'indice, contrôle des interdits) ;
- **une seule fonction** fait cette restriction ; le classement, la machine à boucles et la porte l'appellent tous les trois ;
- la période courte doit être tout entière dans la période longue (c'est le cas aujourd'hui) ; sinon la comparaison est refusée avec
  une raison claire.

Au classement de l'étape 2, un indice long n'a donc plus de liste « court » : `table_court` et `sha256_table_court` écrits pour lui
sont refusés. Son score et son verdict « court », quand ils sont exigés (un indice à historique court est classé), sont annoncés et
comparés à ceux que le juge refait par restriction. La règle de rang D052 ne change pas.

**B. Tout le classement est refait à partir du marché.** Chaque liste d'ordres nommée au classement doit figurer dans « relances » de
`champion.json` ; la ligne de reproductibilité les refait toutes. Plus d'exception écrite avec des mots pour ces listes.

**C. Deux indices de classes différentes se comparent sur les journées communes**, à toutes les étapes de 2 à 8 :

- chaque liste se présente sur le protocole de son indice, sans exception : « long » pour un historique long, « court » pour un
  historique court (la règle F120 reste, et sa symétrique s'ajoute : un indice long ne présente jamais une liste « court ») ;
- quand l'indice du candidat et celui du champion n'ont pas la même classe d'historique, la comparaison se fait sur les journées de
  la période courte : celle des deux listes qui est longue (candidat ou champion) est restreinte par la fonction du point A ;
- tout le reste de la comparaison est inchangé : règle du bruit, reculs annoncés (D119), compte des essais, journaux, témoin ;
- si le candidat gagne, **sa liste entière, sur son propre protocole,** devient le champion, et son score sur son propre protocole
  devient le score officiel, même s'il est plus bas ;
- un tour ainsi jugé compte comme tout tour jugé (alternatives, plateau, limite, second indice à partir de l'étape 3) ;
- la ligne « Comparaison du tour couronné refaite » de la porte refait ces comparaisons avec la même fonction.

L'impasse n'existe donc plus : un champion long n'est jamais sur « court ». Retire `_impasse`, ses messages et l'exception
`compare_a`, et garde un piège qui le montre. Le couronnement par le classement (D148) reste réservé à l'étape 2.

**D. L'épreuve du challenger (porte 8) est une vérité, plus un résultat.** La ligne « le challenger de l'étape 2 a repassé
l'épreuve » est vraie si, et seulement si, `challenger.json` cite un tour **jugé** de l'étape 8 :

- qui oppose le champion en place à l'indice du challenger du classement de l'étape 2 ; si le champion en place joue déjà cet indice,
  à l'indice du premier de ce classement ;
- jugé **après le dernier couronnement de l'étape 8** autre que le sien : l'épreuve se fait « avec le bot complet » ; si un tour
  couronne ensuite une autre liste, l'épreuve est à refaire.

Peu importe qui gagne : si le challenger l'emporte, la machine l'a couronné et il a pris la place. Cette ligne n'est plus excusable
par « limite atteinte » : elle sort de la liste des résultats excusables (restent la calibration et « l'IA contre le bot sans IA »).

**E. Verdict final (complément de D143).** Un réglage dont la valeur du champion est à une limite déclarée (`bornes`) n'a de voisin
que d'un côté. Si ce seul voisin est sans effet sur la zone scellée, le réglage est « sans effet », exactement comme s'il l'était des
deux côtés. Restent refusés : un voisin exigé manquant ou illisible ; un seul voisin présenté alors que la valeur du champion n'est
pas à une limite déclarée ; un voisin sans effet d'un côté et fragile de l'autre.

## Ce qui ne change pas

Aucun seuil. La règle du bruit, D119, le compte des essais. La règle de rang D052. Le couronnement par le classement (D148), à
l'étape 2 seulement ; après lui le plateau et le défi repartent (lecture la plus sévère, confirmée). Le score mesuré du nouveau champion
devient le score officiel. `capital.exclu` se refait avec la convention du banc. Les règles de l'équipe « limite » (D151).

## Ce qu'il faut prouver

Chaque cas est joué de bout en bout en bac à sable, sur marché fabriqué, et gardé par un piège qui rate quand sa règle est éteinte
(dis lequel, règle par règle, comme l'a fait « union » avec `mutants.py`).

1. **Restriction** : ton calcul direct, écrit à part, donne le même score que la fonction du juge ; trade à cheval sur le début de la
   période courte ; liste longue sans aucun trade dans la période courte ; liste longue rejetée par le juge du score une fois
   restreinte ; période courte hors de la période longue.
2. **Classement** : un indice à historique court premier puis challenger (porte 2 franchie) ; `table_court` écrite pour un indice
   long : refus ; score « court » annoncé différent du score refait : refus ; liste du classement absente de « relances » : porte
   fermée ; liste d'un indice ni premier ni challenger affaiblie : démentie par la reproductibilité.
3. **Tours entre classes** : à l'étape 2 après le couronnement d'un indice à historique court, et à l'étape 3 : un indice long
   gagne (couronné sur « long », score officiel « long », « Périodes jugées » vraie) ; il perd ; un indice à historique court gagne
   face à un champion long ; il perd. Un indice long qui présente une liste « court » : refusé. Un indice court qui présente une
   liste « long » : refusé (F120). Le journal des essais, le témoin et le compte de la ligne 7 restent justes.
4. **Challenger** : jamais présenté : porte 8 fermée, non excusable ; présenté et battu : vraie ; présenté et vainqueur : couronné,
   vraie ; présenté avant le dernier couronnement de l'étape : fausse ; tour sur un autre indice : fausse ; challenger d'une autre
   classe d'historique, dans les deux sens ; champion qui joue déjà l'indice du challenger.
5. **Verdict final** : limite déclarée à la valeur du champion et voisin sans effet : accepté ; même cas sans limite déclarée :
   refusé ; limite déclarée ailleurs qu'à la valeur du champion : refusé ; voisin illisible : refusé.
6. **Rien ne recule** : les trois cas de D148 (premier dans le bruit, premier à historique court, champion déjà premier), le chemin
   du pire jusqu'à la livraison (G92), les pièges des équipes « union » et « limite ». Un piège devenu sans objet (liste « court » d'un
   indice long, impasse) est transformé ou retiré avec sa raison écrite ; aucun autre cas n'est retiré.
7. **Toutes les familles** relancées une par une sur ta tête finale (E2 attendu : `donnees/scelle` est absent de ton espace).

## Fichiers

`outils/classement.py`, `outils/score.py` (une fonction ajoutée, `calculer` inchangée), `outils/boucle.py`, `outils/porte.py`,
`outils/verdict_final.py`, `outils/tests_pieges.py` (pièges nouveaux **à partir de 130** : F130…, G130…), et ton rapport
`rapports/etape1/corrections/commun.md`. Tu ne touches ni à `outils/stats.py` ni à la famille A des pièges (équipe « dispersion », qui
travaille en ce moment sur sa branche), ni à `labo/`.

## Rapport attendu

`rapports/etape1/corrections/commun.md` : ce qui était faux, la règle écrite, le tableau des pièges (avant, après, règle éteinte),
les changements d'interface (ce que le banc de l'étape 2 et les laboratoires doivent écrire autrement), « À faire ailleurs », les
décisions prises, les limites, les durées des familles.
