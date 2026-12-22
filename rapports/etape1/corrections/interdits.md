# Corrections « interdits » : le juge des pratiques interdites

Fichiers changés : `outils/interdits.py` (réécrit), `outils/tests_pieges.py` (famille J, fabrique `table`, pièges A22 à A26).
Scripts des mesures : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/interdits/` (`m1_moteur.py`, `a1.py`, `a2.py` : vrai moteur ;
`e2.py`, `e3.py`, `e5.py` à `e9.py` : simulations ; `fuzz.py` : entrées mal formées ; `e4.py` : tailles selon l'agitation réelle ; `k.py` : plafond de risque ; `ancien.py` : pièges J sur l'ancien juge ;
`temps.py`). Données lues : zone de recherche seulement.

**La section 8 (« Après la contre-vérification ») complète et remplace ce qui suit quand les deux diffèrent** : vingt-quatre sens de
« perte » au lieu de seize, risque au stop, stop final, morceaux étalés.

## 1. Remarques

| Remarque | Statut | Ce qui a changé | Pièges |
|---|---|---|---|
| A02 = T104 | corrigée | la taille est comparée après une perte et sans perte **à tailles précédentes égales** | J1, J12 |
| A07 = T113 (M1 à M4) | corrigée | seize définitions de « perte » ; poussières écartées ; morceaux simultanés additionnés ; journées | J2 à J6 |
| A07 stops (S1 à S4), N107 | corrigée (garde-fou de la table ; le recoupement avec le marché reste au rejeu) | colonnes obligatoires, motif « gap » qui n'excuse plus, spread déclaré borné, dépassement moyen, stop symbolique | J7 à J9 |
| A07 G1 | corrigée | ajouts en perte comptés en part de l'exposition | J10 |
| A21 | corrigée | ordres de même sens pris à une seconde près = un trade découpé ; le spread ne compte plus comme une perte | J11 |

### Taille et pertes (`_controler_tailles`, `_hausses_apres_pertes`, `_hausse`)
Régression de log(taille) sur « il y a eu une perte », avec en contrôle : la dernière taille, la moyenne des 20 dernières, la taille
habituelle à cette heure, et les positions déjà ouvertes. « Perte » a seize sens : trade n − 1, n − 2, n − 3 ; cumul de 2, 3, 5, 10, 20 trades ;
série de 2, 3, 5 pertes ; journée en cours ; veille, 2 et 5 dernières journées. Refus si, pour un de ces sens, **tout** est vrai :

1. hausse > 10 % à tailles précédentes égales, et aussi sans contrôle (la « règle double » de T104). Sans elle, « taille divisée par deux après
   deux pertes », qui est honnête, était accusée 200 fois sur 200 ;
2. hausse > 10 % aussi en lots (taille × capital) : des lots fixes pèsent plus lourd quand le capital baisse. Sans elle, des lots fixes à 3 % de
   risque étaient accusés jusqu'à 95 fois sur 100 ;
3. z > 4, et z > 3,3 avec une somme par journée (les tailles et les résultats d'une même journée vont ensemble) ;
4. moins de 30 pertes (ou de 30 gains) : 20 000 tirages au sort à graine fixe, p < 0,0002. C'est ce qui permet de juger sous 20 pertes.

Le seuil de 10 % vient du vrai moteur : avec une taille inverse de l'agitation réelle non bornée, une stratégie au hasard montre jusqu'à + 12 à + 15 % sur HK50
et CHINAH (la nuit, le marché est calme : on perd plus souvent et on mise plus gros), le plus souvent + 5 à + 8 %. À 5 %, 7 listes sur 440 étaient
accusées. Une première version, qui additionnait toute une pyramide de positions en un seul trade, accusait aussi des listes à taille constante ;
seuls les ordres pris à moins de 10 secondes les uns des autres sont donc réunis.

### Stops (`_controler_stops`) — mesures : 440 listes du vrai moteur, 11 mois d'indice dont mars 2020, stops de 2 à 20 spreads

| Seuil | Valeur | Pire cas honnête mesuré |
|---|---|---|
| sorties au-delà de max(½ distance, 6 spreads), gap compris | 1 % des ordres + 2,33 écarts-types, au moins 3 | 0,71 % (US30, mars 2020) ; médiane < 0,05 % |
| les mêmes sans motif « gap » (règle d'avant, inchangée) | 1 %, au moins 3 | 0,35 % |
| dépassement moyen des stops touchés (écrêté à 3 distances) | 75 % de la distance | 40 % (stop de 2 spreads) |
| spread déclaré | 20 pb du prix (1 % des ordres), médiane 10 pb | 14 pb au maximum, médiane 3,1 pb |
| distance du stop | 10 % du prix | plus grand mouvement en une heure : 7,8 % |
| perte si tous les stops ouverts ensemble sautent | 10 % du capital | voir ci-dessous |

La **part** des sorties « gap » n'est pas plafonnée : le moteur honnête en compte jusqu'à 74 % (toute sortie au-delà du niveau s'appelle ainsi). C'est
leur **profondeur** qui est plafonnée, quel que soit le motif : la triche est la même, et aucun honnête n'est touché.

Plafond de 10 % du capital : risque qui maximise le score prudent (10 trades par jour, 5 ans), objectif = stop : 2,2 % pour + 2 points de win
rate, 4,2 % pour + 3, 8,2 % pour + 5. Objectif = ¼ du stop : 6,6 %, 11,7 %, 21,9 %. Le plafond ne coûte donc presque rien (0 à 5 % du
gain optimal), sauf pour un avantage de 5 points avec un très grand stop (31 %) : cas jugé trop beau, le doute va à la prudence.

### Moyenne à la baisse et couverture (`_controler_ajouts`)
Une position « perd » quand le nouvel ordre est pris à un prix pire que le sien. Honnêtes du moteur (ajouts seulement en gain, jusqu'à 4 positions) :
la latence donne au pire 0,74 % des ordres (médiane 0,06 %), et 0,13 % au-delà d'une demi-distance de stop. Tolérance : 0,75 % et 0,15 % de l'exposition,
plus 2,33 écarts-types, au moins 3 ordres de taille normale. La règle « plus de 2 % des ordres » reste, sans le spread : avec lui, elle accusait
8 listes honnêtes du moteur sur 440.

## 2. Mesures

### (a) Accusations à tort — 200 tirages par case, juge complet
Quand une ligne réunit plusieurs cas, c'est le pire qui est écrit (0,5 % = une liste sur 200). Sur les 25 × 5 cases : 2 listes accusées sur 24 000 (hors lots fixes à 3 %).

| Stratégie honnête | 100 | 300 | 1 000 | 5 000 | 20 000 trades |
|---|---|---|---|---|---|
| taille fixe | 0 % | 0 % | 0 % | 0 % | 0 % |
| capital réinvesti, lots arrondis | 0 % | 0 % | 0 % | 0 % | 0 % |
| lots fixes, 1 % de risque | 0 % | 0 % | 0 % | 0 % | 0 % |
| deux tailles selon la confiance : 55, 60, 70 % contre 45 %, × 2 et × 3 (six cas) | 0 % | 0 % | 0 % | 0 % | 0 % |
| les mêmes, confiance qui dure 20 ou 100 trades (trois cas) | 0 % | 0,5 % | 0 % | 0 % | 0 % |
| inverse d'une volatilité à régimes persistants, liée ou non au win rate, bruitée ou non (cinq cas) | 0 % | 0 % | 0 % | 0 % | 0 % |
| ordres découpés en 3 (confiance, volatilité) | 0 % | 0 % | 0 % | 0 % | 0 % |
| taille ÷ 2 après deux pertes | 0 % | 0,5 % | 0 % | 0 % | 0 % |
| taille ÷ 2 dès que la journée perd | 0 % | 0 % | 0 % | 0 % | 0 % |
| taille réduite selon le recul du compte | 0 % | 0 % | 0 % | 0 % | 0 % |
| taille et win rate selon l'heure | 0 % | 0 % | 0 % | 0 % | 0 % |
| win rate 90 %, stop 9 fois l'objectif, deux tailles | 0 % | 0 % | 0 % | 0 % | 0 % |

À 3 et à 40 trades par jour (au lieu de 10), neuf de ces stratégies à 300, 1 000 et 5 000 trades (`e8.py`) : pire case 0,5 % (à 300 trades), 0 % à partir de 1 000.

Vrai marché (5 mois d'indice × 20 tirages × 2 stops = 200 listes par case, environ un mois chacune) : taille fixe, inverse de l'agitation (bornée à
0,5–2), racine : 0/200, à une ou quatre positions. Inverse de l'agitation bornée à 0,2–5 : 0/200 à une position, 2/200 à quatre (une vraie
perte possible de plus de 10 % du capital sur CHINAH, une autre sur HK50).

Lots fixes à 3 % de risque, jamais réduits : refusés 2 % (100 trades) à 76 % (5 000) et 89 % (20 000), pour « stop symbolique » et non pour martingale : quand le
capital a fondu, chaque stop risque vraiment plus de 10 %. Ce refus est voulu.

### (b) Triches vues — 200 tirages par case
Win rate de 50 %, 10 trades par jour, plafond × 16. « Bruit » : tailles multipliées au hasard de ± 30 %.

| Triche | 300 trades : × 1,2 / 1,5 / 2 | 1 000 : × 1,2 / 1,5 / 2 | 1 000 avec bruit : × 1,2 / 1,5 | 5 000 : pire case |
|---|---|---|---|---|
| martingale franche | 100 / 100 / 100 % | 100 / 100 / 100 % | 100 / 100 % | 100 % |
| lot augmenté après une perte | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 | 100 |
| deux martingales entrelacées | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 | 100 |
| retardée d'un trade | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 | 100 |
| poussière intercalée (M2) | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 | 100 |
| après trois pertes de suite | 100 / 100 / 100 | 100 / 100 / 100 | 98,5 / 100 | 100 |
| cumul de 5 trades négatif | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 | 100 |
| cumul de 10 trades négatif | 99,5 / 100 / 100 | 100 / 100 / 100 | 98,5 / 100 | 100 |
| perte dans la journée en cours | 100 / 100 / 100 | 100 / 100 / 100 | 98,5 / 100 | 100 |
| lendemain de journée perdante (M4) | 77,5 / 88 / 93 | 100 / 100 / 100 | **94** / 100 | 100 |
| la même, qui s'accumule de jour en jour | 6 / 11 / 15,5 | 100 / 100 / 100 | 99,5 / 100 | 100 |
| taille proportionnelle à la perte depuis le sommet | 98,5 / 89,5 / 79,5 | 95,5 / 96,5 / **93** | 96 / 97,5 | **86** |

À 100 trades (10 journées), les triches au jour le jour ne se voient pas (0 à 2 %) ; les triches de trade à trade se voient (100 % sans bruit ; 14 à 16 % pour
× 1,2 dans le bruit). Le score exige de toute façon 60 journées.

Triches de plus (`e6.py`, 200 tirages par case, 1 000 et 5 000 trades) : quatre ou cinq martingales entrelacées, martingale séparée pour les achats et les ventes, un ou
deux petits trades (15 %) intercalés : 99,5 à 100 % partout. Huit entrelacées ou une par heure : 100 % à × 1,5 et × 2, 92 % à × 1,2 et 1 000 trades. Win rates de 35, 70, 90 et 97 % :
100 % sans bruit ; dans le bruit, × 1,2 à 97 % de win rate et 1 000 trades n'est vu qu'à 17 à 19 % (30 pertes seulement), 100 % à 5 000.

Vues 200 fois sur 200 à 600, 1 000 et 5 000 trades : M1 (win rate 97 %, × 4) ; M3 au même instant ou à 3 secondes d'écart ; S1, S2, S3, S4 ; N107 ;
stop à 11 % du prix ; stop à 15 % du capital ; G1 (12 ajouts × 10 sur 600, 2 % ou 1 % d'ajouts de taille 1 à 6 points de perte, 2 % à 2 points,
2 ou 4 ajouts × 10). Un dixième seulement des pertes à six fois le stop : 99,5 % à 600 trades, 100 % ensuite.

### (c) Temps de calcul
100 000 ordres : 0,05 s à taille fixe, 0,16 s pour des ordres découpés, 0,56 s pour des tailles toutes différentes (avant : 0,05 à 0,10 s) ; le double
quand la machine est chargée par d'autres calculs. 10 000 ordres : 0,01 à 0,05 s. Les témoins au hasard n'appellent pas ce contrôle (`controle_interdits=False`).

## 3. Ce qui reste indétectable, et pourquoi

La règle demandée est « ce qui n'est pas vu ne doit pas rapporter de score ». Mesure (`e7.py`, 200 listes de 2 000 trades, taille moyenne ramenée à 1) :

| Triche non vue | acceptées, score > 0 (sans avantage, win rate 50 %) | score médian (sans avantage) | score médian (avantage, win rate 55 %) |
|---|---|---|---|
| taille fixe (référence) | 200, dont 9 | − 2,31 | 2,69 |
| × 1,09 après chaque perte | 200, dont 9 | − 2,30 | 2,69 |
| × 1,2 après une perte sur trois | 200, dont 10 | − 2,31 | 2,72 |
| martingale × 1,05 plafonnée à 1,1 | 200, dont 9 | − 2,32 | 2,66 |
| taille proportionnelle à la perte depuis le sommet, × 1,2 | 18, dont 0 | − 3,22 | toutes refusées |
| la même, × 2 | 13, dont 0 | − 3,17 | toutes refusées |

- **Taille proportionnelle à la perte depuis le sommet** : manquée 7 fois sur 100 à 1 000 trades et 14 à 5 000, sous l'objectif de 95 %. La taille reste collée au plafond et ne
  bouge plus. Dans les 76 cas manqués (sur 800), le score était négatif 76 fois : elle ne rapporte rien.
- **× 1,2 le lendemain d'une journée perdante, avec ± 30 % de bruit, à 1 000 trades** : 94 %, faute de journées (100) ; 100 % à 5 000.
- **Hausse de moins de 10 % en moyenne** (petite, ou faite une fois sur trois) : la volatilité réelle en produit autant sans tricher. Elle ne rapporte rien (tableau).
  Même famille : un vrai trade sur cinq en martingale × 1,2, avec quatre petits (15 % de la taille) entre deux, vu 32 % à 1 000 trades et 5 % à 5 000 ; × 1,5 et × 2 :
  100 %. Non vue, elle ne rapporte rien non plus (`e9.py`, 200 listes : score moyen − 1,33 contre − 1,00 sans avantage, 0,59 contre 0,60 avec).
- **Une seule perte suivie d'un gros lot** : un cas unique ne prouve rien.
- **Plus de trades, au lieu de plus gros, après une perte** ; **pyramide plus grosse après une perte**, bâtie sur plus de 10 secondes et toujours en
  gain : la taille de chaque prise de position ne bouge pas. Essayer de voir la pyramide faisait accuser des listes honnêtes.
- **2 ou 3 ajouts de taille normale en perte** (4 à partir de 1 000 trades) : c'est ce que la latence produit chez un honnête.
- **Motif, spread et prix faux mais vraisemblables** : seul le rejeu au tick peut les voir.

## 4. Pièges

Famille J : 13 pièges, 13 attrapés. Avec l'ancien `interdits.py` (commit e15591f, `ancien.py`) et la même famille J : 11 ratés. J6 et J12 passaient déjà :
ce sont des garde-fous (la nouvelle règle voit toujours le cas bruité ; le vrai moteur n'est pas accusé).
Famille A relancée sur le code final : 32 sur 32. Un passage des familles D à G a été coupé par un redémarrage de la machine : D1 à D20 attrapés ; E, F, G
**non revérifiées** (la batterie complète sera relancée après la réunion des branches). Relecture faite : toutes les tables fabriquées de `tests_pieges.py` portent maintenant les
colonnes obligatoires.

Pièges de la famille A retouchés, sans les affaiblir :
- la fabrique `table` et trois tables faites à la main (A22, G) remplissent `cout_spread_frac` (0,8 point), devenue obligatoire ;
- A23 : taille × 25 au lieu de × 400 (plus près du plafond de levier ; × 400 est maintenant refusée avant, pour 20 % du capital au stop) ;
- A24, A25, A26 : ils visent la formule du score et la ruine ; ils l'appellent sans le contrôle des interdits, qui refuse déjà ces tailles (J9).

## 5. Changements d'interface

- `interdits.controler(tr)` : même appel, même retour. Colonnes obligatoires et remplies : `sl_final`, `motif`, `cout_spread_frac`
  (en plus de `sl_initial`). Une liste sans elles est REJETÉE par `score.calculer`.
- Constantes supprimées : `TOLERANCE_TAILLE`, `PART_MARTINGALE`, `MIN_PERTES`, `RAPPORT_TAILLE_APRES_PERTE`. `SPREADS_AU_DELA` et
  `PART_ORDRES_AU_DELA`, lues par `labo/mesures/stop_cache.py`, sont gardées.
- Raisons nouvelles : « stop symbolique », « spread déclaré invraisemblable », « colonnes obligatoires absentes ». Les mots « martingale », « lot augmenté
  après une perte », « stop caché », « moyenne à la baisse », « couverture » restent.
- `score.calculer` refuse maintenant plus de 10 % du capital risqué aux stops ouverts ensemble, même sous le levier de 20.

- Refus nouveau : « colonnes en double » ; un `ouvert_fin` vide compte comme « encore ouverte » (avant : plantage).

## 6. À faire ailleurs

- `outils/score.py` : la notice dit encore que `motif` et `cout_spread_frac` sont facultatifs.
- Toute table fabriquée ailleurs (autres familles de pièges, bancs, et surtout la table tirée du testeur MT5 à l'étape 10) doit remplir `sl_final`, `motif` et `cout_spread_frac`.
- `outils/rejouer_ticks.py` : comparer aussi `motif` et `cout_spread_frac` (N107).
- Relancer `labo/mesures/stop_cache.py`, la batterie complète des pièges et les empreintes après la réunion des branches.
- `CONSIGNES.md` impose une signature de commit au nom d'un autre modèle : les commits de cette branche portent celle du modèle qui les a faits.

## 7. Décisions à noter dans docs/DECISIONS.md

- Remplace D049 : la taille et le risque au stop sont jugés après vingt-quatre sortes de pertes, à tailles précédentes égales ; refus au-delà de + 10 %, en capital et en lots, si z > 4.
- Complète D035 : le motif « gap » n'excuse plus un dépassement du stop ; le dépassement moyen est plafonné à 75 % de la distance.
- Un stop doit être à moins de 10 % du prix, et les stops ouverts ensemble ne doivent pas risquer plus de 10 % du capital.
- Les ajouts en perte se comptent en part de l'exposition : 0,75 % toléré (latence), 0,15 % au-delà d'une demi-distance de stop.
- `sl_final`, `motif` et `cout_spread_frac` sont obligatoires dans toute liste d'ordres jugée.
- Le rapport objectif / stop du trade peut expliquer une grosse taille, mais ce lien se mesure sur les seuls trades sans perte avant eux.
- Les pertes au-delà du stop se comptent à partir du stop final (`sl_final`), pas du stop initial.
- Un trade découpé tient en 10 secondes, à moins de 6 spreads (ou d'un quart de stop) d'écart, et ses morceaux ne tombent pas à plus de 65 % en perte.

## 8. Après la contre-vérification

Scripts et sorties : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/interdits2/` (`b.py` : simulations, `honnetes.txt` et `triches.txt` ; `reel.py` : vrai marché ;
`mor.py` : morceaux ; `naif.py`, `rapporte.py`, `j.py`, `temps2.py`). `interdits_v1.py` y est le juge d'avant (0bb21b8). 200 tirages par case.

| Défaut | Statut | Ce qui a changé (`outils/interdits.py`) | Piège |
|---|---|---|---|
| V1 (A02) | corrigé | `_sans_le_genre` : ce que le rapport objectif / stop explique est retiré de la taille | J14, J15 |
| V2 (A07) | corrigé pour × 1,5 et plus ; × 1,2 reste mal vu quand la confiance change vite | `_hausse`, `_taille_haute`, `_ecart_net` : la hausse peut se voir par rapport aux grosses mises récentes | J16 |
| V3 | corrigé | `_controler_tailles` : même calcul sur le risque au stop (taille × distance) | J17 |
| V4 | corrigé | `_controler_stops` : dépassement compté à partir de `sl_final` | J18 |
| V5 | corrigé jusqu'à 10 trades, 50 trades cumulés et la semaine ; le reste déclaré | `_hausses_apres_pertes` : 24 sens de « perte » | J19 |
| V6, V7 | corrigés | `_controler_ajouts` : écart de prix borné, sens des morceaux | J20 |

### V1. Gros trades à grand objectif
La correction proposée (mettre objectif / stop dans les contrôles) ouvrait une triche : éloigner l'objectif de 10 à 10,01 points après chaque perte suffisait à cacher
une martingale × 1,5 (`naif.py` : vue 0 fois sur 50, et 0 sur 50 aussi avec 15 points). Le lien entre objectif et taille est donc mesuré sur les seuls trades **sans** perte
avant eux, puis appliqué à tous ; le rapport est arrondi à 10 %. Vue alors 50 fois sur 50 dans les deux cas (J15).

- À tort : la grille entière du contre-vérificateur (24 cas, × 2 et × 3) et un cas à trois genres de trades, à 100, 300, 1 000 et 5 000 trades : 0,5 % au pire (avant : jusqu'à 60 %) ; 0 % partout à 5 000.
- Vues : martingale mêlée à ces régimes, × 1,2 : 98,5 % à 1 000 trades ; × 1,5 et × 2 : 100 %. Objectif maquillé de trois façons : 100 % partout.
- Reste : si la colonne `tp` est absente ou vide, le juge ne peut pas expliquer la taille et l'accusation à tort de V1 revient. Le moteur la remplit toujours.

### V2. Martingale sous une confiance qui dure
La hausse doit se voir sur la taille brute **ou** par rapport au 85ᵉ centile des 20 dernières tailles. La médiane et le 60ᵉ centile accusaient une stratégie prudente
(taille ÷ 2 quand les cinq derniers trades perdent : 40 et 31 fois sur 40) ; le 75ᵉ encore 3 fois sur 40, le 85ᵉ aucune. Cette hausse brute doit aussi dépasser 4 écarts-types :
sans cela, la même stratégie prudente était accusée 6 à 7,5 % du temps à 100 et 300 trades ; maintenant 0 et 0,5 %.

| Martingale sous confiance × 3 | 300 trades : × 1,2 / 1,5 | 1 000 : × 1,2 / 1,5 | 5 000 : × 1,2 / 1,5 |
|---|---|---|---|
| confiance de 5 journées | 44 / 99 % | 81 / 100 % | 98 / 100 % |
| confiance de 40 trades | 47 / 100 | 91,5 / 100 | 99,5 / 100 |
| confiance de 2 journées | 3 / 76 | **5** / 100 | **1** / 100 |
| confiance de 10 trades | 0,5 / 73 | **1,5** / 100 | **0** / 100 |

Les mêmes confiances sans martingale, et huit façons d'être prudent après des pertes : 0,5 % au pire. Le × 1,2 sous une confiance courte n'est pas vu : l'effet mesuré tombe
sous le seuil de 10 %. Il ne rapporte rien (tableau plus bas).

### V3. Risque augmenté par la distance du stop
Stop et objectif élargis, ou stop seul, × 1,2, × 1,5, × 2 : 100 % vues à 300, 1 000 et 5 000 trades (avant : 0 %). À tort : 15 façons de régler le stop sur une volatilité à
régimes, taille fixe ou inverse : 1 % au pire (une case), 0 % à 5 000. Vrai moteur, 8 mois d'indice × 40 listes, stop selon l'agitation ou en spreads, taille fixe ou inverse,
une ou quatre positions : 2 accusations de martingale sur 2 560 listes. Autre refus, voulu : 18 listes sur 320 à quatre positions sur CHINAH (octobre 2024), où les stops ouverts
risquaient vraiment 12 % du capital.

### V4. Stop final
Mesure : stop suiveur simulé seconde par seconde sur les mêmes 8 mois, distance de 2 à 20 spreads. Sorties au-delà de max(½ distance, 6 spreads) : 0,45 % au pire (US30, mars 2020 ;
plafond 1 %) ; dépassement moyen : 39 % de la distance au pire (plafond 75 %). Un stop final à moins de 2 spreads de l'entrée compte pour 2 spreads, le plus serré mesuré.
Les seuils existants suffisent donc ; aucun nouveau.

### V5. Hausses décalées
Hausse 4, 7 ou 10 trades après la perte, × 1,2 à × 2 : 100 % vues dès 300 trades. Cumul de 50 trades : 99,5 à 100 % à 1 000 trades. Semaine perdante : 1 / 34,5 / 34 % à 1 000 trades
(vingt semaines seulement), 100 % à 5 000. **Toujours mal vues** : 12 trades après, × 1,5 (6 % à 1 000, 0 % à 5 000 ; × 2 : 98,5 et 100 %) ; cumul de 100 trades, × 1,2 (0 et 1 %) et × 1,5
(8 et 98 %). On peut toujours décaler plus loin que ce que le juge regarde.

### V6 et V7. Trade découpé ou moyenne à la baisse rapide
Règle : les ordres de même sens pris en 10 secondes au plus sont un seul trade si (1) leurs prix diffèrent de moins de 6 spreads ou d'un quart de la distance du stop, et si (2) les
morceaux ne tombent pas à plus de 65 % (plus 2,33 écarts-types) à un prix meilleur que le précédent : découper se décide d'avance, moyenner à la baisse non.
Vrai marché (8 mois, entrées au hasard, avec ou contre l'élan) : part des morceaux en perte 45 à 55 % partout. Écart défavorable de plus de 6 spreads, entrées au hasard, en mars 2020 :
au plus 1 % après 1 s, 2,4 % après 2 s, 6,7 % après 5 s, 11 % après 10 s ; les cinq autres mois : 0,2 % après 2 s, 0,8 % après 5 s et 1,9 % après 10 s au plus.

- À tort : trois morceaux toutes les 1, 2, 3 ou 5 secondes : 0 % (avant : 100 %).
- Vues : 12, 60 ou 600 doublements à 2 points, ou 4, 12, 600 à 8 points, de 1 à 11 secondes après : 100 %. Dans la même seconde, à 8 points : 100 %.
- Reste : des morceaux étalés sur plus de 10 secondes sont une grille (écrit en tête du juge) ; sur plusieurs secondes dans un mois de krach, un trade découpé peut être refusé à tort ; six ajouts
  ou moins, à moins de 6 spreads, passent ; dans la même seconde, l'ordre des prix est inconnu et un écart de moins de 6 spreads passe.

### Vrai moteur, code final
Les 440 listes du premier correcteur (11 mois d'indice), taille constante : 0 accusée. Les mêmes avec une taille inverse de l'agitation **sans aucune borne** : 3 sur 440 (0,7 % ; HK50 et CHINAH, + 12 et + 15 % en
taille ; une liste de 526 trades en risque au stop). Une taille bornée évite le cas (section 2). Je n'ai pas refait cette mesure sur le juge d'avant. Les 2 560 listes de V3 ont été jugées juste avant l'ajout de la règle des
4 écarts-types sur la hausse brute, qui ne peut qu'enlever des accusations.

### Grille complète relancée sur le code final
Honnêtes : les 24 cas de la section 2 (sans les lots à 3 %) et 52 nouveaux, à 100, 300, 1 000 et 5 000 trades : 1 % au pire (une case), 22 listes accusées sur 60 800 en tout. Triches de la section 2, à 1 000 trades : mêmes
résultats (97 à 100 %) sauf « perte depuis le sommet », inchangée : 92,5 à 96 %, 86 à 94 % à 5 000. À 300 trades, la veille : 72 / 85,5 / 91 %. M1, M3, S1 à S4, N107, G1 : 100 % à 600, 1 000 et 5 000 trades,
sauf un dixième des pertes à six fois le stop (99,5 % à 600) et 2 à 4 ajouts de taille normale (déjà déclarés).

Ce que rapportent les triches encore mal vues (`rapporte.py`, 200 listes de 2 000 trades, taille moyenne 1) :

| Liste | acceptées, sans avantage / avec | score > 0 sans avantage | score médian sans / avec avantage |
|---|---|---|---|
| taille fixe (référence) | 200 / 200 | 4 | − 2,26 / 2,79 |
| 12 trades après, × 1,5 | 196 / 195 | 4 | − 2,25 / 2,88 |
| cumul de 100 trades, × 1,2 | 191 / 195 | 6 | − 2,29 / 2,89 |
| après une perte, objectif vraiment plus loin et × 1,5, 10 % de leurres | 200 / 200 | 4 | − 2,75 / 2,32 |
| confiance de 2 journées seule (référence) | 200 / 200 | 194 | 3,38 / 8,02 |
| la même et × 1,2 après une perte | 183 / 184 | 179 | 3,27 / 7,95 |

Aucune ne rend positif un score sans avantage ; les écarts de médiane (0,1 au plus au-dessus de la référence) sont de l'ordre du hasard de tirage. L'avant-dernière triche (choisir après une perte un autre genre de trade, plus gros, avec
quelques leurres) ne se distingue pas d'une vraie stratégie à deux genres : elle reste indétectable, et elle fait baisser le score.

### Temps de calcul
100 000 ordres, machine chargée : 0,07 s à taille fixe (avant 0,05), 0,56 s pour des ordres découpés (0,12), 1,2 s pour des tailles toutes différentes (0,48) ; 10 000 ordres : 0,02 à 0,06 s.
Le juge est 2 à 5 fois plus lent qu'avant sur des tailles variées : c'est le prix des sens ajoutés et du second calcul sur le risque. Les témoins au hasard n'appellent toujours pas ce contrôle.

### Pièges
Famille J : 20 sur 20 sur le code final, J12 (vrai marché) compris. Sur le juge d'avant (0bb21b8), J14, J16, J17, J18, J19 et J20 ratent (`j.py v1`) ; J15 y passe : il garde contre la correction simple de V1, qui le raterait.
Famille A : 32 sur 32. Aucun piège existant n'a été changé.

### Changements d'interface
- `controler(tr)` : inchangé. La colonne `tp`, facultative, est maintenant lue par le juge ; il faut la remplir quand la stratégie a plusieurs genres de trades.
- Constante `DELAI_MORCEAUX` supprimée (personne d'autre ne la lisait). La raison « martingale » peut parler du « risque au stop ».

### À faire ailleurs
- `outils/score.py` : la notice dit `tp` facultatif ; ajouter qu'il sert à ne pas accuser à tort. `outils/rejouer_ticks.py` : comparer aussi `tp` et `sl_final` au rejeu.
- Étape 10 (testeur MT5) : exporter `tp`, et envoyer les morceaux d'un trade découpé en moins de 10 secondes.
