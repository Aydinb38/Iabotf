# Le socle portable : heures, bougies et variables calculées à l'identique au laboratoire et dans MetaTrader 5

Mission : `mission_socle_portable.md`. Code : `labo/portable/`. Chiffres complets : `socle_portable.json`.
Commande qui refait tout : `python3 -m labo.portable.essais --verrou <fichier de verrou>` (le verrou n'est pris que pendant la lecture de vraies données).
Dernier passage : **TOUT TIENT**, 1 802 égalités jugées, MT5 build 6415 (passage refait en entier après la vérification indépendante : voir « Après la vérification »). Aucun gain, aucune étiquette, aucun trade, aucun score calculé.
« Égal » veut dire : les 64 bits sont les mêmes ; une valeur manquante vaut une valeur manquante.

## Conclusion

**Ce qui est portable.** Les heures, les bougies d'une minute et 103 variables (43 primitives). Toutes sont égales au bit près entre Python et le vrai MT5,
sur des séries tirées au sort, sur des séries difficiles et sur de vrais ticks lus un par un comme le fera le robot. Aucune n'a d'état caché, aucune ne lit l'avenir : c'est essayé en changeant les bougies **et les ticks** qui suivent la décision.
(La première version se trompait ici pour les 7 variables du second indice, `autre*` et `avance*` ; corrigé.)

**La règle des trous** (une seule, pour toutes les primitives ; texte complet en tête de `primitives.py`) :
1. une fenêtre compte des **bougies**, pas des minutes : « les K dernières bougies finies », quel que soit le temps qu'elles couvrent. Raison : le laboratoire et le
   robot n'ont de bougie que si un tick est arrivé ; compter en minutes obligerait à inventer des prix pour les minutes vides, et après une nuit une
   fenêtre en minutes serait vide. Les variables `trou_min`, `perdu60` et `perdu240` disent au modèle qu'une fenêtre enjambe un trou ;
2. une variation à travers un trou de plus de 3 minutes ne compte pas dans une volatilité ; il faut au moins la moitié de variations comptées, sinon la valeur manque ;
3. un prix « à telle heure » (même minute les jours passés, second indice) est celui de la dernière bougie connue à cette heure, vieille d'au plus 10 minutes ; sinon il manque ;
   Pour le second indice, « connue » veut dire connue **à l'instant de décision** : si son dernier tick est suspect et qu'aucun tick ne l'a encore jugé, il ne compte pas ;
4. une « journée précédente » est une journée de séance qui a au moins une bougie.

**La règle de l'instant de décision.** Le robot décide au premier tick valable d'une nouvelle minute. Ce tick finit la bougie d'avant et donne l'ouverture de la nouvelle.
**Exception :** si ce tick saute de plus de 0,3 % par rapport au dernier tick gardé (vieux de moins de deux minutes), il est suspect et le robot attend le tick suivant avant de décider. Une
variable lit les bougies finies et, de la bougie qui s'ouvre, seulement son heure et son ouverture. C'est la convention du laboratoire.

**L'historique à avoir avant de décider.** Pour toute la table : les 14 journées de séance précédentes, entières, la bougie d'avant elles, et au moins 2 400 bougies.
En pratique : demander au courtier un mois de ticks au démarrage. S'il en manque, les variables concernées sont **manquantes**, jamais fausses ;
`journees_connues` permet au robot de refuser de décider.

**Ce qui reste risqué :**
- **Les ticks du second indice peuvent arriver en retard.** Le laboratoire suppose qu'à la décision, tous les ticks du second indice datés d'avant la minute sont déjà arrivés. En direct, ils viennent
  d'un autre symbole et rien ne le garantit : un tick en retard donnerait une autre clôture, donc d'autres valeurs pour `autre*` et `avance*`. **Non essayable ici** (pas de compte). Façon prévue de les lire, à écrire
  et à essayer à l'étape 10 : à la décision, demander par `CopyTicksRange` les ticks du second indice depuis le dernier déjà lu jusqu'à la fin de la minute finie, les passer un par un au `Constructeur`, puis appeler `Apercu`. Ne
  jamais compter sur l'arrivée d'un événement de l'autre symbole. À mesurer sur le compte : relire la même minute 1, 5 et 60 secondes plus tard et compter les ticks apparus après coup, et combien de décisions
  auraient changé. Si ce n'est pas rare, retirer ces 7 variables du modèle ; elles ne sont nécessaires à aucune autre.
- **Le courtier n'est pas la source.** Le nombre de ticks et le spread d'Exness ne sont pas ceux de Fusion. Les variables de ticks (`vitesse*`, `rang_ticks60`, `deseq*`, `d_moyt_*`)
  et de spread (`cout_sigma`, `spread_hab3`) se calculent à l'identique, mais **sur d'autres ticks elles prendront d'autres valeurs**. Même les prix différeront un peu. À mesurer sur
  le compte avant de s'y fier (étape 10) ; d'ici là, un modèle qui en dépend beaucoup est fragile.
- **Les pics.** Le laboratoire retire un tick isolé en regardant le tick suivant (245 pics sur 662 438 604 ticks dans toute la zone de recherche : AUS200 101, CHINAH 3, DE30 1, FR40 8, HK50 26, JP225 39, NETH25 65, SPN35 1, US500 1 ; aucun ailleurs).
  Avec la règle du tick suspect, le robot ne décide jamais sur un prix retiré. Mais il agit alors un tick plus tard que l'ouverture supposée au laboratoire. Sur les vrais mois essayés : 33 décisions
  retardées sur 201 379 (au plus 38,4 s après le premier tick reçu dans la minute), 1 bougie sans décision ; toutes en mars et avril 2020, mois très agités : 26 sur AUS200, 7 sur UK100.
- **float32.** Le banc d'aujourd'hui range ses variables en `float32`. Un modèle appris ainsi ne verra pas les mêmes nombres que le robot en `double`. Garder `float64`, ou convertir des deux côtés.
- **Les jours fériés hors des États-Unis** ne sont pas dans le calendrier du laboratoire, donc pas dans celui du robot.
- **CA60** (dans le tableau du courtier, pas dans `couts.json`) : pas de séance principale connue, donc ses variables de séance manquent.
- **Prix à deux décimales.** Le socle compte en centièmes de point (`echelle` = 100), comme tous les mois de la zone de recherche. Si le courtier cote un indice à trois décimales, il faut changer ce paramètre et refaire l'essai.
- L'heure du serveur en direct et la vraie simulation d'ordres de MT5 n'ont pas pu être essayées sans compte. Une seule machine, un seul build.

## 1. Les heures (`heures.py`, `Heures.mqh`)

Heure de New York (heure d'été par l'arithmétique), journée de séance, minute de journée, jour de la semaine, séance principale (avant, pendant, après), fenêtres du courtier, arrêts des
jours fériés américains. Les tables viennent de `horaires_fusion.json`, `couts.json` et `calendrier.py` ; `generer.py` les écrit en MQL5 (`genere/Tables.mqh`).

| Comparaison | Instants | Différences |
|---|---|---|
| laboratoire contre Python, chaque minute de 2019 à 2027 | 4 733 280 × 14 indices | 0 |
| laboratoire contre Python, secondes tirées au sort et autour des changements d'heure (2019 à 2030) | 530 539 × 14 | 0 |
| Python contre MQL5, les mêmes instants et d'autres de 2017 à 2032 | 5 441 104 × 14 | 0 |

Contre-épreuve : 10 opérations changées une par une, toutes vues (au moins 13 instants différents).

- **Calendrier dépassé.** Les jours fériés embarqués vont de 2019 à 2030. En dehors, `fenetre` rend l'état -1 (ni ouvert ni fermé), les variables de fenêtre manquent, et le robot doit
  arrêter d'ouvrir des positions et l'écrire dans son journal. Il ne devine pas. Prolonger : changer `ANNEES` dans `heures.py` et relancer `python3 -m labo.portable.generer`.
- **Heure du serveur vers UTC** : `utc_du_serveur(heure, decalage)`, le décalage est une entrée. `decalage_regle(heure du serveur)` le donne pour un serveur réglé sur « New York + 7 heures » (c'est la
  règle publiée par Fusion). Une heure par an est double (premier dimanche de novembre, marché fermé) : 540 minutes sur neuf ans, où la première des deux est choisie.
- **Comment le robot connaît le décalage.** *En direct* : `TimeTradeServer() - TimeGMT()`, arrondi au quart d'heure (même méthode que `outils/mt5/ExporterTicks.mq5`), comparé à la règle ; s'ils
  diffèrent, le robot ne trade pas et le dit (horloge du PC fausse, ou règle du courtier changée). *Dans le testeur* : la documentation de MT5 dit que `TimeGMT()` y rend l'heure simulée du serveur ; le décalage mesuré y serait donc toujours nul. Il faut y prendre la règle, sans mesure
  (`MQLInfoInteger(MQL_TESTER)`). Ce point n'est **pas** prouvé par un essai : sans compte, le testeur ne marche ici qu'en mode calculs, où les trois horloges rendent 0 (GMT), 0 (serveur) et 0 (heure courante). La mesure en direct n'a pas pu être essayée : pas de compte.

## 2. Les bougies (`bougies.py`, `Bougies.mqh`)

Le robot reçoit les ticks un par un. La bougie finit à l'arrivée du premier tick valable d'une minute suivante, jamais « parce que l'heure tourne ».
Trois détails du laboratoire, qu'il fallait reproduire :
- le tick en doublon exact, au spread nul ou négatif, et le pic isolé ne comptent pas ; un tick attend donc le suivant avant d'entrer dans sa bougie ;
- le prix milieu se calcule sur des **entiers** (centièmes de point), sinon le dernier bit change ;
- le plus haut n'est **pas** le vrai plus haut du prix milieu : c'est (plus grand bid + plus grand ask) / 2 de chaque seconde. Écart mesuré au plus : 0,195 point.

| Indice | Mois | Ticks | Bougies | Bougies différentes (laboratoire, Python, MQL5) | Chaîne complète, différences | Doublons / pics retirés | Décisions retardées / absentes | Bougies dont le haut ou le bas n'est pas le vrai |
|---|---|---|---|---|---|---|---|---|
| USTEC (second : US500) | 2024-07, 2024-08 | 3 453 579 | 60 975 | 0 | 6 280 425 valeurs : 0 | 4028 / 0 | 0 / 0 | 46 |
| DE30 (second : USTEC) | 2023-10, 2023-11 | 1 167 505 | 57 974 | 0 | 5 971 322 valeurs : 0 | 0 / 0 | 0 / 0 | 0 |
| AUS200 (second : US500) | 2020-03, 2020-04 | 999 593 | 52 869 | 0 | 5 445 404 valeurs : 0 | 0 / 86 | 26 / 1 | 90 |
| UK100 (second : AUS200, un second indice à pics) | 2020-03 | 946 208 | 29 562 | 0 | 3 044 886 valeurs : 0 | 0 / 0 | 7 / 0 | 18 |

« Chaîne complète » : dans MT5, ticks des deux indices -> bougies -> toutes les variables à chaque décision, contre le laboratoire qui calcule d'un bloc. Les mois sont choisis difficiles : changements
d'heure décalés, forte agitation, pics de mars 2020. Les colonnes que le laboratoire n'avait pas (hausses, baisses, spreads) sont vérifiées par une seconde écriture vectorisée : 0 différence.

Ticks fabriqués (400 000, dont 8 263 doublons, 943 pics, 2 182 spreads invalides) : 0 différence. 13 opérations changées exprès, toutes vues.

**Défaut trouvé et corrigé par cet essai.** Une première écriture décidait toujours au premier tick : sur AUS200 (mars et avril 2020), 3 décisions sur 52 869 étaient prises sur un tick que le laboratoire retire ensuite comme pic
(passage d'avant la correction, non gardé dans le JSON). D'où la règle du tick suspect. L'égalité « décision du robot = ouverture du laboratoire » est maintenant dans le verdict, et revenir à l'ancienne règle est une contre-épreuve, vue. Sur les ticks fabriqués : 153 décisions retardées, 0 fausse.

**Départ des ticks n'importe où** (400 départs) : la première bougie est incomplète, à jeter ; à partir de la troisième, 0 différence sur 80 931 bougies.
Règle : le robot jette ses deux premières bougies. Chaque bougie est cherchée par son heure. 119 autres départs sont posés sur une minute que le laboratoire n'a pas (tous ses ticks sont des
pics) : la première bougie du robot est alors de trop à chaque fois, la deuxième est différente 35 fois, et à partir de la troisième : 0 différence sur 298 929 bougies.

**Second indice.** À l'ouverture de la minute t, le robot lit tous les ticks du second indice d'avant t, et rien d'après. Sa dernière bougie n'est pas encore fermée par un tick : `Apercu` la donne telle qu'elle
est connue. **Si son dernier tick est suspect** (plus de 0,3 % d'écart avec le dernier tick gardé, vieux de moins de 120 s), il ne compte pas : seul un tick suivant dira si c'est un pic. Si la bougie n'a que ce tick, elle
n'existe pas encore et la dernière bougie connue est celle d'avant. Le laboratoire fait la même chose grâce à deux colonnes de plus par bougie : `cp`, la clôture sans ce tick, et `tj`, la minute du tick qui l'a jugé.
Une décision à la minute t lit la clôture finale si `tj` < t, et `cp` sinon (primitive `vue`). Prix à payer : un vrai saut de plus de 0,3 % du second indice en toute fin de minute est vu une décision plus tard.

| Second indice à pics | Décisions | dont clôture encore provisoire | Chaîne complète dans MT5, différences |
|---|---|---|---|
| vrais ticks : UK100 avec AUS200, 2020-03 | 29 562 | 19 (14 où la clôture connue n'est pas la finale, 1 où la bougie n'existait pas encore) | 3 044 886 valeurs : 0 |
| ticks fabriqués : 15 % des minutes finissent par un écart suspect, pic ou vrai saut (graine 20270102) | 15 829 | 4 330 (4 119 et 1 589) | 1 630 387 valeurs : 0 |

**Conséquence pour l'étape 3 :** les bougies du second indice se lisent elles aussi avec `bougies.du_laboratoire`. La couche d'une seconde ne garde pas `cp` ni `tj` ; `serie(...)` refuse des bougies sans ces colonnes.

## 3. Les primitives (`primitives.py`, `Primitives.mqh`)

43 fonctions courtes, chacune en double écriture, avec sa formule, sa valeur neutre et son historique (`PRIMITIVES`, en bas du fichier). Historique insuffisant : valeur manquante. Résultat infini : valeur manquante.
`ARGUMENTS` dit ce que chaque argument a le droit d'être. Moyenne exponentielle : recalculée à chaque bougie sur 10 fois sa fenêtre. Logarithme : la version portable. Aucune somme entretenue. Ajout à la liste demandée : `fausse_cassure` (faux départ) et `temps_perdu`.

## 4. La table (`variables.py`)

103 variables, 135 lignes avec les niveaux et volatilités internes. Une variable s'écrit une fois ; l'évaluateur Python et le générateur MQL5 lisent la même ligne. MQL5 généré : 0 erreur, 0 avertissement.
Une ligne mal écrite arrête tout avant le calcul : fenêtre nulle, négative ou démesurée, code inconnu, nombre d'arguments ou d'unités faux, nom impossible en MQL5, nom en double. 24 lignes interdites essayées à chaque passage, 24 refusées.

Les 50 variables d'aujourd'hui (`labo/banc/indicateurs.py`) y sont toutes :

- **Même définition (17)** : `pos15`, `pos60`, `pos240`, `corps1`, `meche_h1`, `meche_b1`, `corps5`, `meche_h5`, `meche_b5`, `eff10`, `eff30`, `hausses5`, `hausses10`, `min_jour`, `jour_sem`, `min_heure`, `trou_min`. Mesuré sur 22 092 bougies fabriquées : écart au plus 6e-08 (l'arrondi `float32` d'aujourd'hui).
- **Même formule, nouvelle volatilité au diviseur (26)** : `z0`, `z1`, `z2`, `z3`, `z5`, `z10`, `z15`, `z30`, `z60`, `z120`, `z240`, `larg15`, `larg60`, `larg240`, `d_moy_jour`, `d_ouv_jour`, `d_haut_jour`, `d_bas_jour`, `d_clot_veille`, `d_haut_veille`, `d_bas_veille`, `lv_10_45`, `lv_45_360`, `l_sigma_pb`, `etendue1`, `etendue5`. Raison : les trois volatilités d'aujourd'hui sont des moyennes exponentielles entretenues depuis le premier jour
  du fichier ; elles gardent un état caché. Les nouvelles repartent de zéro à chaque bougie : demi-vies 10 et 45 -> `vol_expo` 29 et 130 ; demi-vie 360 -> moyenne simple sur 1 040 variations. Corrélation avec
  aujourd'hui : au moins 0,991, sauf `lv_45_360` (0,861).
  `d_clot_veille`, `d_haut_veille` et `d_bas_veille` sont aussi 30 fois plus grandes (diviseur fixe retiré).
- **Autre définition (7)** :

| Aujourd'hui -> socle | Ce qui change | Corrélation |
|---|---|---|
| `en_seance` -> `phase` | remplace en_seance (0 ou 1) : 0 avant la seance principale, 1 pendant, 2 apres | 0,699 |
| `min_seance` -> `min_seance` | manquante hors seance (-1 aujourd'hui) | 1,000 |
| `d_ouv_seance` -> `d_ouv_seance` | manquante hors seance (0 aujourd'hui) ; unite d'apres le nombre de bougies, plus d'apres les minutes | 0,998 |
| `z_bruit` -> `z_bruit` | manquante sans reference (0 aujourd'hui) ; les 14 journees precedentes doivent toutes etre dans l'historique ; une minute passee sans bougie prend la derniere bougie connue (10 minutes au plus) au lieu d'etre ignoree | 0,999 |
| `cout_sigma` -> `cout_sigma` | spread moyen de la derniere bougie finie, vu dans les ticks ; aujourd'hui : demi-spread du modele de couts, calcule avec une agitation entretenue de seconde en seconde depuis le debut du mois (etat cache) | 0,681 |
| `min_depuis_ouv` -> `min_depuis_ouv` | manquante courtier ferme (-1 aujourd'hui) ou calendrier depasse | 1,000 |
| `min_avant_ferm` -> `min_avant_ferm` | manquante courtier ferme (-1 aujourd'hui) ou calendrier depasse | 1,000 |

53 variables nouvelles, par famille de la fiche : compression (`comp*`), excès et retour (`score_z*`), repli dans la tendance (`d_expo*`, `pente*`), VWAP faute de volume (`d_moyt_*`), séance (`d_*_seance`), séance précédente et nuit
(`d_*_sp`, `d_*_nuit`), gaps (`gap_*`), zone de bruit (`z_bruit*`), faux départ (`faux_*`), ticks (`vitesse*`, `deseq*`, `spread_hab3`), autre indice (`autre*`, `avance*`), régimes (`lv_*`, `rang_*`, `eff120`).
Rien ne dit qu'elles sont utiles : seulement qu'elles sont calculables à l'identique.

## 5. L'essai d'égalité

- Séries fabriquées : 18 séries, 350 651 bougies, 47 337 885 valeurs comparées, **0 différence**. Hasard (cinq indices, changements d'heure), peu de ticks et longs trous, prix constant, presque constant, zéros, valeurs énormes
  (1e304), minuscules (1e-312), ordres de grandeur mélangés, historiques de 1, 2, 16 et 400 bougies, dates hors du calendrier. Une bougie sur vingt y a une clôture provisoire. Graines : 20261231 et 20270101.
- Vraies bougies : la colonne « chaîne complète » du point 2.
- Contre-épreuve : 49 opérations changées une par une, dont une par primitive ; plusieurs ne touchent que le dernier bit. Toutes vues (la moins visible : fausse_cassure, 2 valeurs).
- Le juge lui-même : chaque mesure attendue est abîmée, réduite à une seule valeur, puis effacée ; 0 dégât non vu sur 1 802. 20 autres exigences chiffrées sont abîmées de même : 0 non vue. Une mesure absente est un échec.
- Le verdict exige le **nombre** de valeurs : exact quand il se déduit d'ailleurs (toutes les bougies, toutes les décisions, tous les instants), sinon une borne écrite (`AU_MOINS`, `BOUGIES_AU_MOINS` dans `essais.py`).
  Bougies sans décision du robot : au plus 1 sur 10 000 sur vrais ticks (mesuré : 1 sur 201 380), 1 sur 1 000 sur ticks fabriqués (mesuré : 1 sur 4 153).

## 6. Partir de n'importe où

| Bougies | Instants | Comparaisons (variable × instant) | Différences |
|---|---|---|---|
| cinq séries fabriquées | 926 | 87 703 (dont 78 609 non manquantes) | 0 |
| DE30, 2022-01 à 2024-12, 985 931 vraies bougies d'un seul tenant ; second indice US500 | 350 | 35 967 (dont 32 977) | 0 |

Un départ encore plus tardif ne donne jamais un nombre faux. Une bougie de moins : 26 126 valeurs identiques, 88 612 manquantes, **0 fausse**.
Départ quelconque : 15 592 identiques, 99 146 manquantes, **0 fausse**. Un robot à l'historique trop court se tait ; il ne se trompe pas.

## 7. Rien ne lit l'avenir

**Bougies.** Toutes les bougies postérieures à la décision sont changées au hasard (heures comprises), la fin de la bougie en cours aussi, tout le second indice à partir de la minute en cours, et sa dernière bougie si elle
n'est jugée que plus tard : 143 994 comparaisons sur séries fabriquées et 11 124 sur vraies bougies, **0 différence**. Quatre tricheries fabriquées exprès sont toutes vues (266, 58, 187, 53 fois).

**Ticks.** L'essai sur les bougies ne suffisait pas : c'est un *tick* de l'avenir qui jugeait le dernier tick du second indice. À 240 instants, dont la moitié juste après un tick suspect, tous les ticks des deux indices que le robot
n'a pas encore reçus sont changés et les bougies refaites : 24 720 comparaisons, **0 différence**. L'ancienne règle, remise exprès, est vue 106 fois.

## 8. Vitesse et mémoire (un seul fil, machine partagée et chargée)

| | Bougies | Temps | Par bougie | Mémoire des 103 colonnes |
|---|---|---|---|---|
| Python, un mois | 28 249 | 2,57 s | 91 µs | 23 Mo |
| Python, six ans (mesuré, prix fabriqués) | 2 098 555 | 177 s | 84 µs | 1 729 Mo si tout est gardé ; 71 Mo par morceaux de 100 000 |
| MQL5, dans MT5 | 350 651 | | 32 à 57 µs (vrais ticks : 34 à 37) | |

Dans un passage précédent, machine plus chargée, MQL5 est monté jusqu'à 153 µs par bougie : sans gêne pour une décision par minute.
Plus 10 s de compilation numba par lancement. Le recalcul complet de chaque fenêtre ne coûte donc pas trop cher : environ 3 minutes pour six ans d'un indice, une fois. Aucune somme entretenue n'est nécessaire.
Si la table grossit beaucoup, l'écriture portable la plus rapide est : garder les colonnes déduites par bougie (`r`, `jour`, `ph`...), partager les niveaux et volatilités internes entre variables (déjà fait), et calculer par morceaux.
Une somme qui repart à l'ouverture de chaque journée est permise aussi : elle donne les mêmes bits que le recalcul. Les plus lentes : `n_expo240` 5,6 µs, `z_bruit_jour` 4,2 µs, `vitesse15` 3,4 µs, `etendue_hab5` 3,3 µs.
**Mémoire : ne pas garder six ans de toutes les colonnes en `float64` à la fois** (1,7 Go) sur cette machine ; `evaluer(..., noms=[...])` calcule seulement ce qui sert.

## Ajouter une variable ou un signal à l'étape 3

1. Si une primitive existe : ajouter une ligne à `TABLE` dans `variables.py` (nom, primitive, arguments). Un signal est une condition sur ces variables ; ses seuils s'écrivent en toutes lettres des deux côtés.
2. Sinon : écrire la primitive dans `primitives.py`, sa jumelle dans `Primitives.mqh` (mêmes opérations, même ordre), sa ligne d'historique dans `PRIMITIVES`, ses arguments permis dans `ARGUMENTS` et une contre-épreuve dans `essai_variables.MUTATIONS`.
3. `python3 -m labo.portable.generer` (écrit le MQL5 ; ne jamais le modifier à la main).
4. `python3 -m labo.portable.essais --parties variables --sortie /tmp/essai.json` pendant le travail : la partie demandée doit passer ; les autres sont dites absentes.
5. Avant de s'en servir : la commande entière, verdict « TOUT TIENT ». Une primitive sans contre-épreuve ou sans ligne dans la table arrête l'essai.

Pour les bougies complètes d'un indice, premier ou second (avec spreads, hausses, baisses et clôtures provisoires) : `bougies.du_laboratoire(indice, mois)`, qui relit les ticks un mois à la fois ; la couche d'une seconde ne suffit pas.

## Après la vérification

Un vérificateur indépendant a refait la commande et écrit ses propres essais. Il a trouvé cinq défauts, tous fondés. Tous sont repris ; quatre ont un essai dans la commande unique, le cinquième demande un compte.

| Défaut | Ce qui était faux | Correction | Essai ajouté |
|---|---|---|---|
| D1, important | Le laboratoire retirait un pic du second indice grâce à un tick arrivé après la décision. Vu sur UK100 avec AUS200 : 31 valeurs différentes | Une seule règle des deux côtés : un dernier tick encore suspect ne compte pas (point 2, « Second indice ») | UK100 avec AUS200 ; second indice fabriqué à pics ; avenir sur les ticks ; 7 contre-épreuves et une tricherie |
| D2 | La table acceptait 0, les nombres négatifs, des codes inconnus, un nom impossible | `verifier` dans `variables.py`, d'après `ARGUMENTS` | 24 lignes interdites, toutes refusées |
| D3 | Le verdict ne jugeait ni le nombre de valeurs, ni les bougies sans décision | Nombres exacts ou bornes écrites | Chaque mesure réduite à une valeur ; 20 autres exigences abîmées |
| D4 | Bougies d'un départ quelconque alignées par rang : fausse alerte | Cherchées par leur heure | 119 départs sur une minute que le laboratoire n'a pas |
| D5 | Le retard possible des ticks du second indice n'était pas écrit | Écrit dans « Ce qui reste risqué », avec la façon de les lire et la mesure à faire | Aucun : il faut un compte (étape 10) |

Les scripts du vérificateur, relancés sans les changer : `e_second.py` donnait 89 décisions différentes sur 1 801, il en donne 0 ; `g_absent.py` ne trouve plus de retrait non vu.

**Trouvé en plus pendant la reprise :**
- **Une contre-épreuve pouvait relancer la boucle compilée d'une autre.** Les boucles étaient rangées par un numéro (`id`) que Python réutilise. Aucune égalité n'était touchée, seulement des comptes de contre-épreuves
  (par exemple 61 au lieu de 187 dans un passage). Elles sont maintenant rangées par le module lui-même, et tout le passage a été refait.
- **Le second indice de l'essai de trois ans** venait de la couche d'une seconde, qui ne sait pas quels ticks étaient suspects. Il est maintenant relu dans les ticks.
- **Fin de mois.** Le laboratoire filtre les pics mois par mois ; le robot, sans coupure. Le tout premier et le tout dernier tick d'un mois peuvent donc être jugés autrement. Aucune différence sur les trois paires de mois essayées.

**Variables dont la valeur change :** `autre1`, `autre5`, `autre15`, `autre60`, `avance1`, `avance5`, `avance15`, seulement quand le dernier tick du second indice est suspect. Les 96 autres sont les mêmes au bit près
(essai à part : version d'avant contre version corrigée, 18 séries fabriquées, 350 651 bougies, 0 différence).

## Ce qui a été lancé

Le JSON vient d'un seul passage de la commande unique, 34 minutes, attentes des verrous comprises. Heures : 426 s ; variables : 537 s ; ticks fabriqués : 175 s ; vrais ticks : 526 s ; trois ans : 184 s ; vitesse : 202 s. Vraies données : seulement par `labo/donnees/acces.py`, avant le 2025-12-01. Les fichiers donnés à MT5 sont effacés après chaque passage.
