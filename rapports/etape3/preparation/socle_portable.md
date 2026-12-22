# Le socle portable : heures, bougies et variables calculées à l'identique au laboratoire et dans MetaTrader 5

Mission : `mission_socle_portable.md`. Code : `labo/portable/`. Chiffres complets : `socle_portable.json`.
Commande qui refait tout : `python3 -m labo.portable.essais --verrou <fichier de verrou>` (le verrou n'est pris que pendant la lecture de vraies données).
Dernier passage : **TOUT TIENT**, 1 447 égalités jugées, MT5 build 6415. Aucun gain, aucune étiquette, aucun trade, aucun score calculé.
« Égal » veut dire : les 64 bits sont les mêmes ; une valeur manquante vaut une valeur manquante.

## Conclusion

**Ce qui est portable.** Les heures, les bougies d'une minute et 103 variables (43 primitives). Toutes sont égales au bit près entre Python et le vrai MT5,
sur des séries tirées au sort, sur des séries difficiles et sur de vrais ticks lus un par un comme le fera le robot. Aucune n'a d'état caché, aucune ne lit l'avenir.

**La règle des trous** (une seule, pour toutes les primitives ; texte complet en tête de `primitives.py`) :
1. une fenêtre compte des **bougies**, pas des minutes : « les K dernières bougies finies », quel que soit le temps qu'elles couvrent. Raison : le laboratoire et le
   robot n'ont de bougie que si un tick est arrivé ; compter en minutes obligerait à inventer des prix pour les minutes vides, et après une nuit une
   fenêtre en minutes serait vide. Les variables `trou_min`, `perdu60` et `perdu240` disent au modèle qu'une fenêtre enjambe un trou ;
2. une variation à travers un trou de plus de 3 minutes ne compte pas dans une volatilité ; il faut au moins la moitié de variations comptées, sinon la valeur manque ;
3. un prix « à telle heure » (même minute les jours passés, second indice) est celui de la dernière bougie connue à cette heure, vieille d'au plus 10 minutes ; sinon il manque ;
4. une « journée précédente » est une journée de séance qui a au moins une bougie.

**La règle de l'instant de décision.** Le robot décide au premier tick valable d'une nouvelle minute. Ce tick finit la bougie d'avant et donne l'ouverture de la nouvelle.
**Exception :** si ce tick saute de plus de 0,3 % par rapport au dernier tick gardé (vieux de moins de deux minutes), il est suspect et le robot attend le tick suivant avant de décider. Une
variable lit les bougies finies et, de la bougie qui s'ouvre, seulement son heure et son ouverture. C'est la convention du laboratoire.

**L'historique à avoir avant de décider.** Pour toute la table : les 14 journées de séance précédentes, entières, la bougie d'avant elles, et au moins 2 400 bougies.
En pratique : demander au courtier un mois de ticks au démarrage. S'il en manque, les variables concernées sont **manquantes**, jamais fausses ;
`journees_connues` permet au robot de refuser de décider.

**Ce qui reste risqué :**
- **Le courtier n'est pas la source.** Le nombre de ticks et le spread d'Exness ne sont pas ceux de Fusion. Les variables de ticks (`vitesse*`, `rang_ticks60`, `deseq*`, `d_moyt_*`)
  et de spread (`cout_sigma`, `spread_hab3`) se calculent à l'identique, mais **sur d'autres ticks elles prendront d'autres valeurs**. Même les prix différeront un peu. À mesurer sur
  le compte avant de s'y fier (étape 10) ; d'ici là, un modèle qui en dépend beaucoup est fragile.
- **Les pics.** Le laboratoire retire un tick isolé en regardant le tick suivant (245 pics sur 662 438 604 ticks dans toute la zone de recherche : AUS200 101, CHINAH 3, DE30 1, FR40 8, HK50 26, JP225 39, NETH25 65, SPN35 1, US500 1 ; aucun ailleurs).
  Avec la règle du tick suspect, le robot ne décide jamais sur un prix retiré. Mais il agit alors un tick plus tard que l'ouverture supposée au laboratoire. Sur les vrais mois essayés : 26 décisions
  retardées sur 171 817 (au plus 38,4 s après le premier tick reçu dans la minute), 1 bougie sans décision ; les 26 sont toutes sur AUS200 en mars et avril 2020, mois très agités.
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

« Chaîne complète » : dans MT5, ticks des deux indices -> bougies -> toutes les variables à chaque décision, contre le laboratoire qui calcule d'un bloc. Les mois sont choisis difficiles : changements
d'heure décalés, forte agitation, pics de mars 2020. Les colonnes que le laboratoire n'avait pas (hausses, baisses, spreads) sont vérifiées par une seconde écriture vectorisée : 0 différence.

Ticks fabriqués (400 000, dont 8 263 doublons, 943 pics, 2 182 spreads invalides) : 0 différence. 11 opérations changées exprès, toutes vues.

**Défaut trouvé et corrigé par cet essai.** Une première écriture décidait toujours au premier tick : sur AUS200 (mars et avril 2020), 3 décisions sur 52 869 étaient prises sur un tick que le laboratoire retire ensuite comme pic
(passage d'avant la correction, non gardé dans le JSON). D'où la règle du tick suspect. L'égalité « décision du robot = ouverture du laboratoire » est maintenant dans le verdict, et revenir à l'ancienne règle est une contre-épreuve, vue. Sur les ticks fabriqués : 153 décisions retardées, 0 fausse.

**Départ des ticks n'importe où** (400 départs) : la première bougie est incomplète, à jeter ; à partir de la troisième, 0 différence sur 80 931 bougies.
Règle : le robot jette ses deux premières bougies.

**Second indice.** À l'ouverture de la minute t, le robot lit tous les ticks du second indice d'avant t, et rien d'après. Sa dernière bougie n'est pas encore fermée par un tick : `Apercu` la donne telle qu'elle est.

## 3. Les primitives (`primitives.py`, `Primitives.mqh`)

43 fonctions courtes, chacune en double écriture, avec sa formule, sa valeur neutre et son historique (`PRIMITIVES`, en bas du fichier). Historique insuffisant : valeur manquante. Résultat infini : valeur manquante.
Moyenne exponentielle : recalculée à chaque bougie sur 10 fois sa fenêtre. Logarithme : la version portable. Aucune somme entretenue. Ajout à la liste demandée : `fausse_cassure` (faux départ) et `temps_perdu`.

## 4. La table (`variables.py`)

103 variables, 135 lignes avec les niveaux et volatilités internes. Une variable s'écrit une fois ; l'évaluateur Python et le générateur MQL5 lisent la même ligne. MQL5 généré : 0 erreur, 0 avertissement.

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

- Séries fabriquées : 18 séries, 350 651 bougies, 47 688 536 valeurs comparées, **0 différence**. Hasard (cinq indices, changements d'heure), peu de ticks et longs trous, prix constant, presque constant, zéros, valeurs énormes
  (1e304), minuscules (1e-312), ordres de grandeur mélangés, historiques de 1, 2, 16 et 400 bougies, dates hors du calendrier. Graines : 20261231 et 20270101.
- Vraies bougies : la colonne « chaîne complète » du point 2.
- Contre-épreuve : 47 opérations changées une par une, dont une par primitive ; plusieurs ne touchent que le dernier bit. Toutes vues (la moins visible : fausse_cassure, 2 valeurs).
- Le juge lui-même : chaque mesure attendue est abîmée puis effacée ; 0 dégât non vu sur 1 447. Une mesure absente est un échec.

## 6. Partir de n'importe où

| Bougies | Instants | Comparaisons (variable × instant) | Différences |
|---|---|---|---|
| cinq séries fabriquées | 926 | 87 703 (dont 78 609 non manquantes) | 0 |
| DE30, 2022-01 à 2024-12, 985 931 vraies bougies d'un seul tenant ; second indice US500 | 350 | 35 967 (dont 32 977) | 0 |

Un départ encore plus tardif ne donne jamais un nombre faux. Une bougie de moins : 26 160 valeurs identiques, 88 578 manquantes, **0 fausse**.
Départ quelconque : 15 593 identiques, 99 145 manquantes, **0 fausse**. Un robot à l'historique trop court se tait ; il ne se trompe pas.

## 7. Rien ne lit l'avenir

Toutes les bougies postérieures à la décision sont changées au hasard (heures comprises), la fin de la bougie en cours aussi, et tout le second indice à partir de la minute en cours :
117 832 comparaisons sur séries fabriquées et 11 124 sur vraies bougies, **0 différence**. Trois tricheries fabriquées exprès sont toutes vues (217, 154, 48 fois).

## 8. Vitesse et mémoire (un seul fil, machine partagée et chargée)

| | Bougies | Temps | Par bougie | Mémoire des 103 colonnes |
|---|---|---|---|---|
| Python, un mois | 28 249 | 2,21 s | 78 µs | 23 Mo |
| Python, six ans (mesuré, prix fabriqués) | 2 098 555 | 180 s | 86 µs | 1 729 Mo si tout est gardé ; 71 Mo par morceaux de 100 000 |
| MQL5, dans MT5 | 350 651 | | 25 à 44 µs (vrais ticks : 33 à 49) | |

Dans un passage précédent, machine plus chargée, MQL5 est monté jusqu'à 153 µs par bougie : sans gêne pour une décision par minute.
Plus 10 s de compilation numba par lancement. Le recalcul complet de chaque fenêtre ne coûte donc pas trop cher : environ 3 minutes pour six ans d'un indice, une fois. Aucune somme entretenue n'est nécessaire.
Si la table grossit beaucoup, l'écriture portable la plus rapide est : garder les colonnes déduites par bougie (`r`, `jour`, `ph`...), partager les niveaux et volatilités internes entre variables (déjà fait), et calculer par morceaux.
Une somme qui repart à l'ouverture de chaque journée est permise aussi : elle donne les mêmes bits que le recalcul. Les plus lentes : `n_expo240` 6,1 µs, `z_bruit_jour` 4,2 µs, `u45` 3,4 µs, `vitesse3` 3,4 µs.
**Mémoire : ne pas garder six ans de toutes les colonnes en `float64` à la fois** (1,7 Go) sur cette machine ; `evaluer(..., noms=[...])` calcule seulement ce qui sert.

## Ajouter une variable ou un signal à l'étape 3

1. Si une primitive existe : ajouter une ligne à `TABLE` dans `variables.py` (nom, primitive, arguments). Un signal est une condition sur ces variables ; ses seuils s'écrivent en toutes lettres des deux côtés.
2. Sinon : écrire la primitive dans `primitives.py`, sa jumelle dans `Primitives.mqh` (mêmes opérations, même ordre), sa ligne d'historique dans `PRIMITIVES` et une contre-épreuve dans `essai_variables.MUTATIONS`.
3. `python3 -m labo.portable.generer` (écrit le MQL5 ; ne jamais le modifier à la main).
4. `python3 -m labo.portable.essais --parties variables --sortie /tmp/essai.json` pendant le travail : la partie demandée doit passer ; les autres sont dites absentes.
5. Avant de s'en servir : la commande entière, verdict « TOUT TIENT ». Une primitive sans contre-épreuve ou sans ligne dans la table arrête l'essai.

Pour les bougies complètes d'un indice (avec spreads, hausses et baisses) : `bougies.du_laboratoire(indice, mois)`, qui relit les ticks un mois à la fois ; la couche d'une seconde ne suffit pas.

## Ce qui a été lancé

Le JSON vient d'un seul passage de la commande unique, 38 minutes, attentes des verrous comprises. Heures : 300 s ; variables : 497 s ; ticks fabriqués : 54 s ; vrais ticks : 1030 s ;
trois ans : 181 s ; vitesse : 204 s. Vraies données : seulement par `labo/donnees/acces.py`, avant le 2025-12-01. Les fichiers donnés à MT5 sont effacés après chaque passage.
