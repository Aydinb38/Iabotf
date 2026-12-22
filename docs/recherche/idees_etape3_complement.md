# Idées de l'étape 3 : liste courte du complément

Projet ScalpIA. 258 idées gardées par la recherche complémentaire, mises en forme le 22 décembre 2026 : 219 aux tours 1 à 6 (N001 à N219), 37 aux tours 7 à 18 (N220 à N256) et 2 à la reprise, tours 19 à 23 (N257 et N258).

- Le détail, les chiffres des auteurs, les limites et les sources sont dans `docs/recherche/sources/complement_etape3.md`, section 3, à la fiche indiquée.
- La recherche s'est arrêtée au tour 23 sur sa règle d'épuisement : deux tours de suite sans idée nouvelle confirmée. Ces deux tours n'avaient que deux angles, puis un : ce n'est pas une preuve qu'il ne reste rien (section 7 du même fichier).
- Aucune idée n'est prouvée pour nos indices. Ce sont des situations à mesurer sur nos ticks bid/ask.
- Le classement en blocs, familles et tranches d'heures est le nôtre. « Occasions par jour » vient de la source ou d'une estimation du chercheur, par indice sauf mention contraire.
- Une idée « fréquente » a, selon la source ou l'estimation, plus d'une occasion certains jours. Cela ne dit rien de son gain.

## Heures d'ouverture × familles d'occasions

Nombre d'idées par tranche. Une idée qui couvre deux tranches compte dans les deux. La ligne « Toutes les heures » n'est pas répétée dans les autres. N257 vise la matinée locale de n'importe quel indice : elle compte en Asie, en Europe et aux États-Unis.

| Tranche | Retour, contre-pied | Suite, cassure | Repli dans la tendance | Calendrier, annonces | Autre marché ou autre indice | Flux, enchères, options | Nouvelles, chocs | Modèle appris, étiquette | Total | dont fréquentes (bloc B) | État |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Nuit américaine (18:00-03:00 New York) | 7 | 3 | – | 5 | 5 | – | 3 | – | 23 | 2 | Maigre. Beaucoup de cas rares. Le spread de nuit n'est compté par aucune source sur CFD. |
| Asie (séances de Tokyo, Sydney, Hong Kong) | 6 | 8 | 1 | 9 | 9 | 3 | 1 | 2 | 39 | 3 | Des idées, mais surtout JP225, AUS200 et HK50, souvent rares. Aucun réservoir quotidien prouvé. |
| Ouverture et matin de l'Europe (08:00-11:30 Francfort) | 12 | 10 | 2 | 3 | 6 | – | 3 | 2 | 38 | 2 | Correct pour GER40. Faible pour FRA40, EUSTX50, NETH25 et E35. |
| Midi européen (11:30-14:30 Francfort) | 4 | 6 | 1 | 2 | 2 | 1 | 3 | – | 19 | 2 | **Très maigre.** Surtout des idées rares ou partagées avec le matin ; deux fréquentes : l'une connue sur DAX seulement, l'autre sur JP225 et sans aucun chiffre (N232). |
| Ouverture et matin des États-Unis (08:30-11:30 New York) | 30 | 26 | 3 | 14 | 6 | 4 | 4 | 10 | 97 | 13 | **La tranche la mieux fournie**, à l'achat comme à la vente. |
| Après-midi des États-Unis (11:30-15:30 New York) | 14 | 11 | 2 | 10 | 3 | 1 | 3 | 7 | 51 | 10 | Bien fournie, avec des idées fréquentes sur US500 et NAS100. |
| Clôture (dernière demi-heure locale) | 2 | 2 | – | 2 | – | 4 | 1 | – | 11 | 0 | Peu d'idées, au plus une par jour. Aucune fréquente. |
| Après clôture (jusqu'à la reprise de nuit) | 1 | 2 | – | 5 | 2 | 3 | – | – | 13 | 0 | **Presque vide.** Aucune idée fréquente. Deux idées de plus sur GER40, à l'achat et rares (N220, N237). Rien de solide pour Londres, Tokyo et Hong Kong. |
| Toutes les heures | 25 | 10 | 4 | 2 | 1 | – | 7 | 12 | 61 | 25 | Réservoir pour l'IA. Les sources mesurent surtout les heures américaines : à découper par heure. |

**Tranches qui restent vides ou presque** : le midi européen, l'heure après la clôture du comptant hors États-Unis et la soirée du GER40. Aucune idée n'y est à la fois fréquente et chiffrée après frais. Ni les tours 7 à 18, ni la reprise (tours 19 à 23) n'ont changé ce constat. La colonne « Repli » reste vide la nuit américaine, à la clôture et après, hors idées « toutes les heures ». En Asie et à midi, elle ne tient qu'à une seule idée, le repli de JP225 en soirée (N232), que sa source ne chiffre pas. Pour remplir ces trous, le plus sûr est de mesurer nous-mêmes les idées fréquentes « toutes les heures » dans chaque tranche, avec le vrai spread de l'heure.

| Bloc | Nombre |
|---|---|
| A. Mesures et décision | 16 |
| B. Réservoirs d'occasions fréquentes | 41 |
| C. Contexte | 36 |
| D. Règles à peu de trades par jour | 154 |
| E. Témoins négatifs | 5 |
| F. Garde-fous | 6 |

## Bloc A. Mesures et décision

Elles aident tous les trades : étiquettes, prévision, confirmation, sortie.

| Fiche | Idée | Famille | Occasions par jour | Heures | Données nécessaires |
|---|---|---|---|---|---|
| N093 | Après 20 minutes calmes, sorties différentes à l'achat et à la vente | Modèle appris, étiquette | Ne crée pas d'occasion ; s'applique aux signaux existants. | Séance américaine régulière | ticks de l'indice |
| N094 | Sortie : prendre le gain quand l'indicateur est au plus fort dans le sens du trade | Modèle appris, étiquette | Dépend des entrées ; aucune entrée ajoutée | Non précisé | ticks de l'indice |
| N119 | Entrée confirmée : attendre que le trade parte de 0,15 à 0,25 R | Modèle appris, étiquette | Moins que le signal de base ; non chiffré | Toutes | ticks de l'indice |
| N122 | Prévision du panier d'indices à 5-15 min, avec position gardée en zone neutre | Modèle appris, étiquette | Une décision par barre. Rotation ~90 % à l'ouverture, ~10 % l'après-midi (T1-1) | Séance de New York ; plus fort de 10:00 à 15:00 (T1-2) | ticks de plusieurs indices |
| N124 | Creux ou sommet imminent, avec confirmation | Modèle appris, étiquette | 0,2 dans la source | 9:30-16:00 New York ; mieux dans les minutes 31 à 200 (10:00-12:50) | ticks et données d'options (absentes) |
| N125 | Étiquette sans sauts : apprendre sur la partie continue | Modèle appris, étiquette | Sans objet (étiquette) | Toutes | ticks de l'indice |
| N126 | Trajet du trade vers le stop comme variable de sortie | Modèle appris, étiquette | Sans objet (gestion du trade) | Toutes | ticks de l'indice |
| N128 | US30 : modèle spécialiste de la vente, séparé de l'achat | Modèle appris, étiquette | environ 36 (déduction : 6 603 trades sur environ 180 séances) | Essai voisin (3h) : gains surtout 00:00-06:00 UTC ; pertes 08:00-14:00 et 19:00-23:00 UTC | ticks de l'indice |
| N130 | Vote de trois modèles ré-entraînés à des dates décalées | Modèle appris, étiquette | filtre ; enlève environ 30 % des trades | 09:31-10:00 New York dans la source | ticks de l'indice |
| N163 | US500 : prévision de l'heure suivante avec toute la courbe des futures VIX | Autre marché ou autre indice | Jusqu'à une par heure de cotation avant le filtre de coût | Toutes les heures cotées par le futur S&P 500 | ticks et indice ou futures VIX |
| N216 | Règle du jour, évoluée le matin et suivie l'après-midi | Modèle appris, étiquette | Au plus 8 entrées dans l'article | Après-midi de chaque séance | ticks de l'indice |
| N229 | Sortie selon la taille de l'écart de départ : grand écart, tenir jusqu'à l'échéance ; petit écart, objectif tôt | Retour, contre-pied | Aucune en plus : règle de sortie | Toutes | ticks de l'indice |
| N239 | Sortie propre à chaque cas, tirée des matins semblables | Modèle appris, étiquette | 1 au plus par indice | Après-midi de chaque séance | ticks de l'indice |
| N241 | Le modèle choisit lui-même la minute de sa décision (attendre ou agir) | Modèle appris, étiquette | Au plus 1 par séance et par indice | Première heure ou premières heures de chaque séance | ticks de l'indice |
| N249 | Sortie au temps comptée en durées d'événements | Modèle appris, étiquette | Aucune entrée ajoutée | Toutes | ticks de l'indice |
| N258 | Ordre de repli gardé après un départ manqué : entrer au retour même si +2 R a déjà été fait sans nous | Repli dans la tendance | Dépend de la règle de signal ; inconnu | Toutes (transposition) | ticks de l'indice |

## Bloc B. Réservoirs d'occasions fréquentes

Plusieurs occasions certains jours. À mesurer d'abord : elles peuvent nourrir l'IA.

| Fiche | Idée | Famille | Occasions par jour | Heures | Données nécessaires |
|---|---|---|---|---|---|
| N032 | Retournement rapide 2 minutes du matin, seulement si l'ADX montre une tendance | Suite, cassure | environ 0,4 (2 min) ; environ 2 (4 min, jour et nuit) | 09:30-11:30 New York ; 4 min : toute heure | ticks de l'indice |
| N041 | Écart de 3 à 4 ATR à une ligne ancrée sur l'extrême récent, cible la ligne figée | Retour, contre-pied | plusieurs par jour (calcul : ~9 par réglage et par jour, fortement redondantes) | Toutes ; effet plus fort hors 08:00-15:59 Chicago | ticks de l'indice |
| N042 | Contrer l'écart au VWAP seulement s'il est très tendu et tout frais | Retour, contre-pied | ~1 à 3 par jour selon les seuils (ordre de grandeur, à compter) | Toutes les séances ; la source SPY couvre 10:00-15:00 New York | ticks de l'indice |
| N043 | Séance qui va et vient (volatilité haut-bas contre clôture) : contrer un écart de 1,5 à 2 ATR | Retour, contre-pied | ~2,9 par jour (calcul : 308 trades / 105 jours) | 09:00-17:30 Berlin dans la source ; à essayer partout | ticks de l'indice |
| N055 | Contact conjoint US500 + NAS100 : suivre la traversée | Suite, cassure | Environ 3 (302 en 5 mois) | Toutes | ticks de plusieurs indices |
| N056 | Cassure de boîte : contrer si la clôture est à peine dehors, suivre si elle est nette | Retour, contre-pied | 3,3 cassures, toutes catégories | Toutes | ticks de l'indice |
| N057 | Retour lent, venu de loin, vers une petite zone : contrer au premier contact | Retour, contre-pied | 4 à 6 zones avant filtre, environ 1 après | Toutes | ticks de l'indice |
| N058 | Heure comprimée : contrer la première cassure | Retour, contre-pied | Non dit ; 80 à 89 % des boîtes comprimées cassent dans l'heure | Toutes | ticks de l'indice |
| N060 | Niveau défendu avant contact : demi-tour sans toucher | Retour, contre-pied | Environ 17 | Toutes | ticks de l'indice |
| N064 | Bord d'un creux du profil du jour : jouer le demi-tour en 5 minutes | Retour, contre-pied | Non donné par indice ; à mesurer | 10:00-16:00 New York | ticks de l'indice |
| N065 | Première cassure après 3 ou 5 plus bas montants, en 1 minute | Repli dans la tendance | Non donné ; sans doute très nombreuses en 1 minute | 24 h sur 24 | ticks de l'indice |
| N070 | Repli d'une heure : acheté ou vendu selon l'heure (NAS100) | Repli dans la tendance | 0 à 2 (chaque case : environ 25 à 30 fois par an) | 10:00, 11:00, 12:30, 14:00 New York | ticks de l'indice |
| N071 | Suivre l'heure finie de 11:00 à 14:30, la contrer de la nuit jusqu'à 09:30 | Retour, contre-pied | Jusqu'à une par demi-heure ; quelques-unes utiles | Toutes ; suite 11:00-14:30, retour 18:30-09:30 New York | ticks de l'indice |
| N072 | Barre d'excès contredite en deux barres (retournement en V) | Retour, contre-pied | 0 à 2, à mesurer | Toutes, surtout ouvertures et annonces | ticks de l'indice |
| N073 | Mèche mangée : suivre à travers la mèche | Suite, cassure | 1 à 2 en 5 minutes ; plus en 1 minute | Séance active, pas les heures creuses | ticks de l'indice |
| N076 | Reprise après retour sur le bord de la première heure, si le dépassement a été petit | Repli dans la tendance | 0 à 2 par indice | 10:30-14:00 New York ; mieux avant 12:00. À transposer à la 2e et 3e heure de chaque bourse | ticks de l'indice |
| N081 | Cassure du range d'ouverture jouée seulement après acceptation dehors | Suite, cassure | Environ 1,5 (6 163 trades sur 4 004 jours, notre calcul) | De la fin des 30 premières minutes à la clôture | ticks de l'indice |
| N088 | Suivre la force du NAS100 contre l'US500 à heure fixe | Autre marché ou autre indice | environ 1 à 1,5 (calcul sur 3 291 trades en dix ans), 3 au plus | 10:30, 12:30, 13:30 New York ; fin 14:00 | ticks de plusieurs indices |
| N112 | HK50 : suivre la traversée d'une zone dense de barrières CBBC | Flux, enchères, options | 0 à 3 (estimation) | 09:30-12:00 et 13:00-16:00 Hong Kong | ticks et donnée extérieure à trouver |
| N113 | HK50 : contrer après épuisement de la zone de barrières | Flux, enchères, options | 0 à 2 (estimation) | Séance de Hong Kong | ticks et donnée extérieure à trouver |
| N123 | Bougie large prévue : entrer du premier côté touché | Modèle appris, étiquette | Environ 6 par jour actif (2 022 trades sur 321 jours) | 9:30-15:30 New York | ticks de l'indice |
| N176 | Cassure du canal des 5 dernières minutes, stop court et stop suiveur | Suite, cassure | 19 à 22 par séance (calcul simple) | Séance américaine, 09:30-15:50 New York | ticks de l'indice |
| N180 | Contrer un nouvel extrême de séance petit et précoce | Retour, contre-pied | environ 7,7 extrêmes par séance sur NQ, part des petits non dite | nuit et début de séance ; à mesurer par heure | ticks de l'indice |
| N184 | NAS100 M5 : croisement MACD et RSI dans le sens de l'EMA200 en M15 | Suite, cassure | 1,42 | 09:35-15:30 New York | ticks de l'indice |
| N189 | Après une heure de hausse, reprendre son haut ; après une heure de baisse, son bas | Suite, cassure | Plusieurs par jour (estimé), avant tri | Toutes ; en nuit, préférer 02:00-08:00 New York | ticks de l'indice |
| N190 | Côté loin de l'heure en cours : contrer son approche après la mi-heure | Retour, contre-pied | Moins de 1 à quelques-unes par indice (estimé) | Toutes ; à lire à part pour la nuit et le midi | ticks de l'indice |
| N210 | Trace des algorithmes à la seconde 0 de chaque minute | Suite, cassure | Plusieurs ; règle à seuil, non chiffré par la source | Toutes les heures ouvertes | ticks de l'indice |
| N213 | Prendre le contraire d'une foule simulée à partir du prix | Modèle appris, étiquette | 1,7 à 2,5 changements par jour et par action dans la source, en version avec mémoire | toute la séance (239 min par jour dans la source) | ticks de l'indice |
| N217 | Suites monotones d'écarts énumérées par la machine | Modèle appris, étiquette | Non donné ; sans doute nombreuses | Toutes | ticks de l'indice |
| N218 | Excès de force relative « par visibilité » sur M1, M5 et M30 ensemble | Modèle appris, étiquette | environ 3,5 sur DJI30 (par semaine, environ 10 longs et 8 courts) | toutes | ticks de l'indice |
| N231 | Repli sur grille de prix : bord du canal de 20 briques, dans le sens de la moyenne à 200 briques | Repli dans la tendance | Environ 9,6 sur DAX (calcul du chercheur : 1 397 sur ~145 séances) | Toutes les heures cotées ; non découpé par la source | ticks de l'indice |
| N232 | JP225 le soir : acheter le repli quand le S&P 500 monte | Repli dans la tendance | 0 à 3 (estimé) | 20:00-23:00 Japon | ticks de plusieurs indices |
| N238 | Compte de bougies d'une minute (GFTD), stop à l'extrême de la formation | Suite, cassure | Environ 2 à 3 (calcul du chercheur : 1443 trades sur environ 540 séances) | Toute la séance ; fin 15:00 en Chine | ticks de l'indice |
| N242 | Fin d'une rampe régulière : reprendre un tiers, en un temps égal à la rampe | Retour, contre-pied | Non donné ; à compter. Sans doute de 0 à quelques-unes par indice | Toutes les séances ; il faut au moins T avant la clôture | ticks de l'indice |
| N243 | Suivre la rampe seulement tant qu'elle est jeune | Suite, cassure | Non donné ; à compter | Toutes ; surtout début de séance, où beaucoup d'ordres commencent (T7-1) | ticks de l'indice |
| N247 | Demi-retour dans la plage : le mouvement avorté annonce le côté de la sortie | Suite, cassure | Non chiffré ; partial decline vu dans 29 % des rectangles de la source | Non précisées par la source ; à mesurer à midi européen, en soirée et la nuit d'Asie | ticks de l'indice |
| N250 | Contre-pied à un dépassement profond (seuil appris), sortie à la confirmation suivante | Retour, contre-pied | Environ 12 à 22 par paire (déduction : trades sur 7 mois) | Non précisées (devises, 24 h) | ticks de l'indice |
| N251 | Deux seuils : contrer tout de suite au petit seuil, ou attendre la confirmation au grand | Retour, contre-pied | Environ 10 à 28 par paire (déduction) | Non précisées | ticks de l'indice |
| N252 | Figures Point et Figure sur future d'indice en ticks (double, triple sommet, triangle, lignes) | Suite, cassure | Environ 2 toutes figures réunies à 0,8/4 ; triple sommet bien moins de 1 (déduction) | Toute la séance du future | ticks de l'indice |
| N254 | Contrer une hausse (ou une baisse) faite quand l'activité est faible | Retour, contre-pied | Non donné ; sans doute plusieurs par jour en M5 (estimation, à compter) | Toutes. T16-2 : suite de 1 à 60 s la première demi-heure, retour à tous les pas la dernière | ticks de l'indice |
| N256 | Contre-pied de cycle : retournement de l'onde EBSW au-delà de 0,7 | Retour, contre-pied | Environ 8 en M30 pour les deux modes ensemble (calcul du chercheur) | Toutes (transposition) | ticks de l'indice |

## Bloc C. Contexte

Elles ne donnent pas d'entrée seules. Elles servent de variables ou de filtres.

| Fiche | Idée | Famille | Occasions par jour | Heures | Données nécessaires |
|---|---|---|---|---|---|
| N014 | US500 : la chute d'après-clôture à Sydney comme alerte de vente | Autre marché ou autre indice | environ 0,1 (estimation) | 16:30 Sydney jusqu'à la séance américaine | ticks de plusieurs indices |
| N028 | Mercredi : la clôture de mardi annonce le premier bord cassé de la plage lundi-mardi | Calendrier, annonces | environ 0,6 par semaine | mercredi, séance au comptant | ticks de l'indice |
| N033 | Jours calmes : la fin de matinée annonce la dernière demi-heure | Suite, cassure | environ 0,5 | signal 11:30-12:30 ; trade 15:30-16:00 New York | ticks de l'indice |
| N044 | Trier les chocs : contrer le mouvement progressif, refuser le saut d'une seule barre | Retour, contre-pied | ~2 à 3 par jour (calcul sur DAX) | Toutes | ticks de l'indice |
| N046 | Indicateur « cet indice revient de ses excès » (Fmin et Fmax) | Retour, contre-pied | Aucune en plus : c'est un filtre | Toutes ; calculé une fois par jour | ticks de l'indice |
| N047 | US500, NAS100, US30 : place de la clôture d'hier comme biais du jour | Retour, contre-pied | Un biais par jour | Séance américaine du lendemain | ticks de l'indice |
| N061 | Cassure vers une zone peu fréquentée du profil de prix (résumé seul lu) | Suite, cassure | Non dit | Non dit | ticks de l'indice |
| N068 | Départ d'ouverture démenti par une barre plus grosse que lui | Retour, contre-pied | 0 à 1 par ouverture | Première à deuxième heure de chaque séance | ticks de l'indice |
| N075 | Rang du repli selon l'unité de temps | Repli dans la tendance | 1 à 4 | Toutes | ticks de l'indice |
| N079 | Largeur de la bande centrale : suivre ou contrer | Retour, contre-pied | Environ 97 par an sur un indice | Séance locale, première moitié | ticks de l'indice |
| N082 | Petite zone traversée une seule fois la veille, prise comme objectif | Retour, contre-pied | Moins de 1 | Toute la séance | ticks de l'indice |
| N083 | Range d'ouverture dedans ou dehors du profil des trois derniers jours | Modèle appris, étiquette | 1 à 2 (notre estimation) | Après les 30 premières minutes | ticks de l'indice |
| N089 | Après des sommets ou creux égaux résolus à la minute, s'attendre au calme | Retour, contre-pied | non donné | séance américaine ; à vérifier en Europe | ticks de l'indice |
| N092 | Quel côté referme le spread après une ouverture brusque | Retour, contre-pied | Inconnu. À compter sur les ticks ; zéro si le spread du courtier est fixe. | Non dites pour un indice. À découper par heure ; ouvertures et nouvelles à part. | ticks de l'indice |
| N135 | Biais de sens des 3 jours avant la fin du mois, contre les 5 jours précédents | Calendrier, annonces | 3 à 8 séances par mois | Toutes les séances, T-3 à T-1 puis T+4 à T+8 | ticks de l'indice, calendrier daté |
| N137 | JP225, semaine du grand SQ : préférer les retours à la tendance | Calendrier, annonces | environ 20 séances par an | Séance de Tokyo, semaine du 2e vendredi du trimestre | ticks de l'indice, calendrier daté |
| N144 | US500 : une hausse pendant laquelle les puts deviennent chers s'arrête | Flux, enchères, options | Non donné ; 471 jours sur 506 ont au moins un cas apparié | Surtout premier tiers de la séance américaine | ticks et données d'options (absentes) |
| N160 | US500, NAS100 : 13:00-13:30, contre la barre 10:30-11:00 | Retour, contre-pied | 1 | 13:00-13:30 New York | ticks de l'indice |
| N161 | US500 : écart matinal du VIX comme biais de séance | Autre marché ou autre indice | biais actif environ 1 jour sur 5 (552 jours sur 2 512, somme du tableau) | Dès 9:15 Paris ; séance américaine | ticks et indice ou futures VIX |
| N164 | US500 : matinée défensive ou risquée à 11:00, biais de l'après-midi | Autre marché ou autre indice | Moins d'une ; environ 9 jours défensifs sur 20 dans la source | Signal à 11:00, entrée vers 13:00, sortie au plus tard 16:00 New York | ticks et donnée extérieure à trouver |
| N167 | JP225 : trouver la parution japonaise sans heure fixe | Calendrier, annonces | 8 jours par an | 9:00-14:00 JST | ticks de l'indice |
| N174 | US500 : le premier niveau de nuit touché après 9:30 donne le biais | Suite, cassure | Environ 1 jour sur 2 pour un bord touché en premier (27 % haut, 19 % bas) | À partir de 9:30 New York | ticks de l'indice |
| N193 | JP225 : saut à la réouverture du soir, puis calme jusqu'à 21:00 du Japon | Calendrier, annonces | 1 pour la réouverture ; zone calme à mesurer | 16:30-21:00 Japon | ticks de l'indice |
| N194 | Variable « ère du marché de nuit » des actions américaines | Calendrier, annonces | sans objet (variable) | 21:00 à 04:00 New York | ticks de l'indice, calendrier daté |
| N199 | Trier un choc par le nombre d'indices qui sautent dans la même minute | Nouvelles, chocs | Sans objet (filtre) | Heures où plusieurs indices sont ouverts | ticks de plusieurs indices |
| N200 | Usure d'un thème : le n-ième choc semblable compte moins | Nouvelles, chocs | Sans objet (filtre) | Toutes | ticks et journal daté des nouvelles |
| N202 | Lire l'heure d'avant le saut : choc soudain ou choc préparé | Nouvelles, chocs | Filtre ; s'applique à chaque saut | Toutes ; mesuré de 9:45 à 15:45 New York dans la source | ticks de l'indice |
| N207 | Une deuxième vague presque aussi grosse que la première | Nouvelles, chocs | Environ un choc par jour au seuil de la source, sur le marché américain | Séance, hors 90 premières et dernières minutes dans la source | ticks de l'indice |
| N211 | Contrer le lundi après-midi américain du mardi au vendredi | Calendrier, annonces | 1 biais par semaine | Mardi à vendredi, séance américaine | ticks de l'indice |
| N212 | Foule remise en gain : le mouvement freine, 2 à 45 min | Retour, contre-pied | non donné par la source | non précisées | ticks de l'indice |
| N224 | US500/NAS100 : range de nuit intact à 10:00, la journée finit plus souvent dedans (contexte) | Retour, contre-pied | Environ 0,44 jour sur 1 marqué (ES) | 10:00-16:00 New York | ticks de l'indice |
| N233 | Signe du matin : taille de l'après-midi (variable de taille, pas une entrée) | Modèle appris, étiquette | Aucune en plus : c'est un filtre, une fois par jour | 13:00 à la clôture américaine ; autres séances à vérifier | ticks de l'indice |
| N240 | Barres isolées (points de bruit d'un regroupement) comme points d'entrée, triées selon les frais | Modèle appris, étiquette | Non dit | Non dites | ticks de l'indice |
| N244 | Occasion de nuit vraie ou fabriquée : mesurer quelle part du prix n'est que l'US500 | Autre marché ou autre indice | Aucune ajoutée : filtre | Après-clôture et nuit, surtout GER40, UK100, FRA40, EUSTX50, NETH25, JP225, HK50 | ticks de plusieurs indices |
| N246 | Contrer seulement dans une fenêtre : ni trop près du bord, ni trop près du stop | Retour, contre-pied | Filtre : n'ajoute pas d'occasion, en retire | Heures calmes visées (la source n'en parle pas) | ticks de l'indice |
| N248 | Suivre ou non selon la longueur des dépassements récents (R = dépassement moyen / seuil) | Suite, cassure | Inconnu ; zéro au seuil 1,25 dans la source | Toutes | ticks de l'indice |

## Bloc D. Règles à peu de trades par jour

Au plus une occasion par jour, souvent bien moins. Utiles seulement en les additionnant.

| Fiche | Idée | Famille | Occasions par jour | Heures | Données nécessaires |
|---|---|---|---|---|---|
| N001 | UK100 : vendre avant l'enchère de clôture les jours de révision d'indices | Calendrier, annonces | environ 8 dates par an | 15:30-16:40 Londres | ticks de l'indice, calendrier daté |
| N002 | JP225 : retournement pendant la pause de midi de Tokyo | Retour, contre-pied | 1 | 11:30-12:30 Tokyo | ticks de l'indice |
| N003 | Pause quotidienne : retour au prix d'avant la pause dans l'heure | Retour, contre-pied | 1 par indice coté la nuit | première heure après la reprise de cotation du broker | ticks de l'indice |
| N004 | GER40 et UK100 : suivre une forte poussée d'avant ouverture | Suite, cassure | environ un jour sur trois par indice | 09:00-11:00 Berlin | ticks de l'indice |
| N005 | Cassure du bas d'avant ouverture : prévoir la reprise avant la fermeture de la bougie | Retour, contre-pied | environ 1 par marché (200 à 230 trades par an et par marché) | première heure des séances européenne et américaine, puis la suite | ticks de l'indice |
| N006 | Indices US : poursuite de baisse après 11:30 New York | Suite, cassure | rare : 179 jours en onze ans et demi sur le NQ | 11:30-16:00 New York | ticks de l'indice |
| N007 | Oops avec grand écart seulement | Retour, contre-pied | rare : 100 trades en près de 17 ans sur ES | 09:30-15:00 New York | ticks de l'indice |
| N008 | US500 : première séance du trimestre, achat de 15:00 à 16:00 | Calendrier, annonces | 4 dates par an | 15:00-16:00 New York | ticks de l'indice, calendrier daté |
| N009 | Gap relatif aux autres indices : contrer la part propre à l'indice | Autre marché ou autre indice | 0 à 1 par indice | 09:30 New York pour NAS100, US500, US30 ; ouverture de Tokyo pour JP225, à part | ticks de plusieurs indices |
| N010 | GER40 17:00-20:00 : suivre la force horaire après la clôture de Francfort | Suite, cassure | environ 0,2 pour l'achat | 17:00-20:00 Francfort | ticks de l'indice |
| N011 | AUS200 : achat 9:50-10:00 après une nuit de baisse | Retour, contre-pied | environ 0,05 (estimation) | 9:50-10:00 Sydney | ticks de l'indice |
| N012 | AUS200 : vente 10:00-10:15 après nuit et veille faibles | Suite, cassure | moins de 0,02 avec ces seuils | 10:00-11:00 Sydney | ticks de l'indice |
| N013 | AUS200 : fin de mois vendue dans l'enchère, premier jour acheté | Calendrier, annonces | environ 3 par an et par indice | 17:10 Sydney, puis 10:00-16:00 | ticks de l'indice, calendrier daté |
| N015 | GER40 : achat à 17:30 après une journée faible et un S&P qui ouvre en hausse | Autre marché ou autre indice | environ 0,25 par sens (estimation) | 17:30-22:00 Francfort | ticks de plusieurs indices |
| N016 | UK100 : vente le lendemain d'un jour férié britannique | Calendrier, annonces | environ 8 par an (estimation) | 8:00-12:00 Londres | ticks de l'indice, calendrier daté |
| N018 | AUS200, lundi soir : achat sous le prix de 16:00 | Retour, contre-pied | environ 0,1 | 16:00-22:00 Sydney | ticks de l'indice |
| N019 | Dernière minute du comptant : aller contre une tendance sans pause pendant 5 à 11 minutes | Retour, contre-pied | Moins de 1 par indice ; l'auteur dit que le cas est très rare | 17:29 à 17:41 à Francfort (16:29 à 16:41 à Londres) ; dernière minute de New York pour US30 | ticks de l'indice |
| N020 | GER40 : cassure de l'extrême de la veille après un excès du stochastique du jour | Suite, cassure | Environ 3 trades par mois selon la source | 9:00 à 17:30 à Francfort ; la source peut tenir plusieurs jours | ticks de l'indice |
| N021 | US500 : l'Asie vend, Londres ouvre en hausse, achat à 08:15 Londres | Autre marché ou autre indice | environ 2 par an aux seuils de la source ; plus avec des seuils bas | 08:15-10:15 Londres | ticks de plusieurs indices |
| N022 | US500 : veille du CPI, suivre la première heure de réouverture du soir | Calendrier, annonces | environ 10 par an | 19:00-02:00 New York | ticks de l'indice, calendrier daté |
| N023 | US500 : jour baissier fini loin de son creux, achat à la réouverture de 18:00 | Retour, contre-pied | environ 6 par an, les trois réunies | 18:00-07:00 New York | ticks de l'indice |
| N024 | AUS200 : soir d'un CPI américain, achat après la clôture de Sydney | Calendrier, annonces | environ 4 par an | 16:00-07:00 Sydney | ticks de l'indice, calendrier daté |
| N025 | US500 : vente du soir quand Londres a chuté mais Wall Street a fini en hausse | Autre marché ou autre indice | environ 2 par an ; plus avec un seuil bas | 18:00-10:00 New York | ticks de plusieurs indices |
| N026 | AUS200 : vente de la première heure quand bitcoin et or ont chuté et que les futures ont peu réagi | Autre marché ou autre indice | environ 2 à 3 par an | 10:00-11:00 Sydney | ticks et donnée extérieure à trouver |
| N027 | US500, vendredi d'emploi après une veille à −40 points : préférer la vente | Calendrier, annonces | environ 2 par an | nuit du jeudi et vendredi 08:30-16:00 New York | ticks de l'indice, calendrier daté |
| N029 | US500 : New York perd 100 points, l'Asie tient, achat à la fin de l'Asie | Autre marché ou autre indice | environ 5 par an | 02:00-09:25 New York | ticks de plusieurs indices |
| N030 | Mardi : achat de séance si lundi a clos sous vendredi | Calendrier, annonces | Environ 0,07 | 9:35-16:00 New York, mardi | ticks de l'indice |
| N031 | Cassure M5 à cinq conditions : zone de bruit + plus haut de 8 barres + chemin propre | Suite, cassure | environ 0,6 par indice | 09:40 à 15:00 New York ; sortie 15:55 | ticks de l'indice |
| N034 | Relais de nuit à 06:00 NY : suivre le côté cassé si le prix est du bon côté du milieu | Suite, cassure | 0,9 avant filtre du milieu | 06:00 à 12:00 NY (12:00 à 18:00 Paris) | ticks de l'indice |
| N035 | Prévoir quel côté de la bande « charnière » sera franchi d'abord, et entrer avant la cassure | Modèle appris, étiquette | 0 à 1 par indice | premières minutes du comptant, tous indices | ticks de l'indice |
| N036 | GER40 : achat à cours limité d'un recul après 09:00 quand la veille est rouge | Repli dans la tendance | moins de 0,2 | 09:00-09:30 Francfort, sortie fin de séance | ticks de l'indice |
| N037 | Lendemain d'une nuit plus grande que la séance | Retour, contre-pied | environ 0,4 (calcul à partir de 790 séances sur 8 ans) | 09:30-16:00 New York | ticks de l'indice |
| N038 | Plage d'ouverture, seulement du côté choisi par la nuit (NAS100, US500) | Suite, cassure | Au plus 1 ; environ 100 par an selon la source | 09:45-15:30 New York (déduit) | ticks de l'indice |
| N039 | Retournement horaire 2-2, côté vente d'abord (US500) | Retour, contre-pied | Environ 0,33 (569 trades sur 1 737 jours, déduit) | 09:31-15:00 New York | ticks de l'indice |
| N040 | Contrer un excès monté en dérive régulière (drift burst) sur 5 minutes | Retour, contre-pied | ~0,27 par jour sur ES au seuil 4 (calcul : 549 / 2 053 jours) ; plus à seuil plus bas | Source : 01:00-15:15 Chicago. À mesurer sur toutes les heures. | ticks de l'indice |
| N049 | CHINAH : vente courte à 14:40-14:45, heure de Pékin | Suite, cassure | Une | 14:40-14:45 Hong Kong | ticks de l'indice |
| N050 | AUS200 : vendre à 10:00 quand le S&P a monté mais que Globex rouvre en baisse | Autre marché ou autre indice | environ 3 par an aux seuils de la source, plus avec des seuils relatifs | signal au début de Globex ; entrée 10:00 Sydney | ticks de plusieurs indices |
| N053 | AUS200, jours de banque centrale : hausse des 10 dernières minutes suivie, puis vente le lendemain après la première heure | Calendrier, annonces | huit à onze réunions par an, moins après filtre | 10:00-14:30 le mardi, 11:00-16:00 le mercredi (Sydney) | ticks, taux court, calendrier daté |
| N054 | Vendre la cassure du VWAP après une forte avant-séance en hausse | Suite, cassure | environ 0,15 (58 en 401 séances) | séance US, premier contact après 09:30 New York | ticks de l'indice |
| N059 | Cassure des niveaux H4/L4 de Camarilla sur NAS100 | Suite, cassure | 0,6 | 09:30-15:00 New York | ticks de l'indice |
| N062 | Cassure de boîte à chemin libre : compter les niveaux entre l'entrée et l'objectif | Suite, cassure | 1 au plus par indice pour cette boîte ; davantage si le compte est appliqué aux autres cassures | 09:45-12:00 New York ; transposable aux autres ouvertures | ticks de l'indice |
| N063 | DAX M5 : barre englobante restée sans suite, jouer contre la tendance | Retour, contre-pied | Environ 0,5 sur le DAX en M5 (notre estimation) | Toute la séance ; les auteurs conseillent de ne pas entrer après 19:00 | ticks de l'indice |
| N066 | Cassure d'ouverture quand le marché contredit ses cinq derniers jours | Suite, cassure | 0 ou 1, seulement certains jours | Ouverture de New York ; à essayer aux autres ouvertures | ticks de l'indice |
| N067 | Après deux ou trois heures de baisse, acheter le Nasdaq pour 1 à 3 heures | Retour, contre-pied | Environ 0,9 par jour sur NQ avec trois clôtures (notre calcul) | Séance de New York pour T3-25 ; toutes heures pour T3-8 | ticks de l'indice |
| N069 | Pic d'activité à la fin d'un mouvement contraire de 25 à 35 minutes | Repli dans la tendance | 0 ou 1 par séance | Une à trois heures après chaque ouverture | ticks de l'indice |
| N074 | Lundi : signe du prix contre la clôture de vendredi | Calendrier, annonces | 1 à 2 le lundi | Lundi 04:30 et 09:30-09:45 New York | ticks de l'indice |
| N077 | Vente au premier contact d'une bande centrale jamais touchée | Retour, contre-pied | Environ 30 par an et par indice | Matinée locale de chaque bourse | ticks de l'indice |
| N078 | Achat au-dessus du haut de la première grosse bougie rouge de la veille | Suite, cassure | Environ 9 à 11 par an et par indice | Séance locale | ticks de l'indice |
| N080 | Cassure ratée, petite zone de l'autre côté, puis sortie de cette zone | Retour, contre-pied | Rare : 519 trades filtrés sur environ 16 ans | Toute la séance de jour | ticks de l'indice |
| N084 | JP225 : contre la journée américaine, à l'ouverture de Tokyo | Autre marché ou autre indice | Au plus 1 ; moins avec le seuil de 0,8 % | Ouverture du comptant à Tokyo et les deux heures suivantes | ticks de plusieurs indices |
| N085 | Suivre la dernière demi-heure américaine à l'ouverture des autres places | Autre marché ou autre indice | 1 par indice | Première demi-heure locale de chaque indice | ticks de plusieurs indices |
| N086 | Suivre la largeur du marché en début de séance | Suite, cassure | 1 par indice et par jour dans la source | 09:45 New York pour les indices US ; 09:40 à 11:00 Shanghai pour CHINAH et HK50 | ticks de plusieurs indices |
| N087 | Vente générale extrême : acheter, sans vente miroir | Retour, contre-pied | Non donné ; rare par construction | Séance US, 09:30 à 16:00 New York | ticks et donnée extérieure à trouver |
| N090 | JP225 la nuit contre le sens de la séance de jour | Retour, contre-pied | 1 | séance de nuit de Tokyo | ticks de l'indice |
| N091 | Euro Stoxx figé pendant un choc : suivre le sens d'avant à la reprise | Nouvelles, chocs | Très rare, quelques cas par an au mieux (à compter) | Séance européenne | ticks de l'indice |
| N095 | CPI et emploi : contrer après 09:30 le mouvement de 08:30 à 09:30 | Calendrier, annonces | environ 8 à 9 par an dans la source ; 24 jours d'annonce par an au plus | 09:30-10:30 New York | ticks de l'indice, calendrier daté |
| N096 | Conférence de la Fed de 14:30 : contrer ou suivre la réaction de 14:00 selon le régime | Calendrier, annonces | 8 par an et par indice | 14:30-15:30 New York | ticks de l'indice, calendrier daté |
| N097 | Résultats des très grandes sociétés : suivre la réaction de l'indice | Calendrier, annonces | concentré sur les saisons de résultats, à compter | 16:00-18:00 et 06:00-09:30 New York | ticks de l'indice, calendrier daté |
| N098 | Achat à l'ouverture US après une séance de baisse d'au moins un ATR | Retour, contre-pied | environ 16 jours par an | 09:30-16:00 New York | ticks de l'indice |
| N099 | Contrer les 24 heures d'avant la Fed, de 13:50 à 15:50 | Calendrier, annonces | Huit jours par an et par indice US | 13:50-15:50 New York, jours de Fed | ticks de l'indice, calendrier daté |
| N100 | Spread de la veille : acheter ou vendre le jour de la Fed | Calendrier, annonces | Huit jours par an et par indice US | 13:50-15:50 New York, jours de Fed | ticks de l'indice, calendrier daté |
| N101 | CPI : suivre la première minute si elle baisse et si le marché est nerveux | Calendrier, annonces | environ 12 jours par an | 08:31 à 09:00 New York | ticks de l'indice, calendrier daté |
| N102 | JP225 : acheter la seconde moitié de la séance américaine, surtout le lundi | Suite, cassure | 1 par jour | 00:30 à 05:00 heure du Japon | ticks de l'indice |
| N103 | Acheter US500 dans les heures qui précèdent NFP, PIB et ISM | Calendrier, annonces | environ 3 jours par mois | 16:00 à 08:25 NY (NFP, PIB) ; 16:00 à 09:55 NY (ISM) | ticks de l'indice, calendrier daté |
| N104 | Première heure de la nuit après une journée extrême : suivre | Suite, cassure | environ 10 cas par an | première heure du jour de la source ; fuseau à retrouver (sans doute autour de la reprise ou de l'ouverture asiatique) | ticks de l'indice |
| N105 | Production industrielle à 09:15 NY : mesurer la baisse qui suit | Calendrier, annonces | 12 cas par an | 09:10 à 10:10 NY | ticks de l'indice, calendrier daté |
| N106 | Jour de la Fed : vendre la séance à partir de l'ouverture | Calendrier, annonces | 8 par an | 09:30-13:00 ou 09:30-16:00 New York | ticks de l'indice, calendrier daté |
| N107 | Ancien haut tout juste dépassé : jouer les allers-retours autour du niveau | Retour, contre-pied | plusieurs les jours concernés | séance au comptant | ticks de l'indice |
| N108 | Jour de BCE : retour au prix d'avant l'annonce | Calendrier, annonces | environ 8 jours par an | 14:15 à 16:15 CET, jours de décision de la BCE | ticks de l'indice, calendrier daté |
| N109 | DAX : écart fixe depuis 08:00 et 22:00, entrée au retour | Retour, contre-pied | Environ 1 (181 trades du matin en 7 mois) | 08:00-13:00 Francfort | ticks de l'indice |
| N110 | DAX : contre-pied sur les corps de bougies du matin après 14:45 | Retour, contre-pied | Environ 0,6 (89 trades en 7 mois) | 14:45-22:00 Francfort, surtout avant et après 15:30 | ticks de l'indice |
| N111 | DAX : grand gap comblé, puis retour vers l'ouverture de 08:00 | Retour, contre-pied | Rare : seulement les jours de grand gap comblé | 08:00-13:00 Francfort | ticks de l'indice |
| N114 | Heures de sortie forcée des comptes de futures US (16:08 New York surtout) | Flux, enchères, options | Au plus 1 par indice à 16:08 | 16:07-16:25 New York ; 16:45 et 16:58 en mesure seulement ; plus tôt les demi-journées | ticks de l'indice |
| N116 | GER40 à midi : contrer la cassure d'une petite bougie | Retour, contre-pied | Une par bougie choisie, dans la fenêtre | 11:50-12:55 Francfort | ticks de l'indice |
| N117 | FRA40 : entrer juste avant l'extrême du jour, après un repli | Suite, cassure | 0 à 2 | 09:15-17:15 Paris | ticks de l'indice |
| N118 | HK50 : jour déjà plus ample que la veille, suivre le nouvel extrême | Suite, cassure | 0 à 1 | 09:15-16:00 Hong Kong | ticks de l'indice |
| N121 | AUS200 : achat le jour de l'inflation australienne après une baisse du S&P | Calendrier, annonces | quelques-unes par an | 10:00-16:00 Sydney, surtout après 11:30 | ticks de l'indice, calendrier daté |
| N127 | Acheter la contre-attaque après une forte vague de baisse, seulement les jours lus comme hausse | Retour, contre-pied | Environ 0,4 sur QQQ d'après 784 trades en huit ans (ordre de grandeur) | Séance américaine. La séance asiatique a été testée et rejetée par la source | ticks de l'indice |
| N129 | NAS100 de 10:01 à midi : le sens dépend de la veille et du calme du matin | Modèle appris, étiquette | 0 à 1 (299 trades sur 334 séances) | 10:01-12:00, New York | ticks de l'indice |
| N131 | EUSTX50 : retour à 12:00 CET les jours d'expiration | Flux, enchères, options | environ 12 par an | 12:00-13:00 CET, 3e vendredi | ticks de l'indice, calendrier daté |
| N132 | NAS100 : suivre un gros 15:55-16:00 pendant cinq minutes | Flux, enchères, options | 0,2 environ (un jour sur cinq) | 16:00-16:05 New York | ticks de l'indice |
| N133 | JP225 : ventes des ETF les 8 et 10 juillet | Calendrier, annonces | 2 jours par an | après-midi de Tokyo, 8 et 10 juillet | ticks de l'indice, calendrier daté |
| N134 | Jour limite de liquidités de fin de mois : prendre le contraire du matin à 11:00 | Calendrier, annonces | 12 séances par an | New York : 11:00 à 15:55 | ticks de l'indice, calendrier daté |
| N136 | JP225, dernier jour avec droit au dividende : achat à la reprise de l'après-midi | Calendrier, annonces | 2 à 4 séances par an | Tokyo : 12:30 à la clôture ; lendemain 09:00 à 12:30 | ticks de l'indice, calendrier daté |
| N138 | US500 et NAS100 : contrer le mouvement du jour de 15:30 à 15:59:30, les jours calmes | Retour, contre-pied | moins de 1 (estimation : 0,5 à 0,8) | 15:30-15:59:30 New York | ticks de l'indice |
| N139 | FRA40 et NETH25 : contrer l'excès de l'enchère de clôture à 17:31:30 | Flux, enchères, options | 1 au plus par indice | 17:30-17:36 heure de Paris | ticks de l'indice |
| N140 | JP225 : les titres en retard ouvrent plus loin, suivre le gap quelques minutes | Suite, cassure | quelques-unes par semaine au plus ; à compter | 09:00-09:10 Tokyo | ticks de l'indice |
| N141 | CHINAH : suivre à l'achat la poussée de 14:30-14:57 un jour de baisse | Flux, enchères, options | bien moins de 1 ; par grappes de jours | 14:30-15:00, heure de Pékin et Hong Kong | ticks de l'indice |
| N142 | US500 : clôture forte, vendre l'extension de la nuit | Retour, contre-pied | moins de 1 | de 17:00 à 09:30 Chicago, soit nuit et première heure américaine | ticks de l'indice |
| N145 | US500 : contre l'excès de puts ou de calls de la veille | Flux, enchères, options | Au plus 1 par jour ; environ 30 par an au seuil 1,5 | Entrée 09:30, sortie 16:00 New York | ticks et données d'options (absentes) |
| N146 | Forte chute depuis l'ouverture avec ruée sur les puts : achat | Flux, enchères, options | Environ 3,7 par jour actif sur 100 actions ; bien plus rare sur un indice seul | Séance américaine | ticks et données d'options (absentes) |
| N147 | US500 et NAS100 : contrer la fausse sortie de la clôture officielle de la veille | Retour, contre-pied | environ 14 par mois pour SPY et QQQ réunis (règle des zones) ; cadence de la clôture seule non donnée | 09:30-16:00 New York, surtout 10:00-11:30 | ticks de l'indice |
| N148 | US500 : ouverture juste sous le plus haut de la nuit, achat vers la cassure | Suite, cassure | environ 29 par an sur ES, donc 0,1 par jour | 09:30-10:00 New York surtout | ticks de l'indice |
| N149 | Couverture de fin de séance des produits VIX | Flux, enchères, options | 1 au plus, bien moins avec le filtre | 16:00-16:15 New York (variante dès 15:30) | ticks et indice ou futures VIX |
| N150 | JP225 de jour contre le dollar-yen de la nuit | Autre marché ou autre indice | 1 | 8:45-15:15 Tokyo | ticks de l'indice et ticks de change |
| N151 | Réouverture du dimanche face aux cryptos du week-end | Autre marché ou autre indice | 1 par semaine | dimanche 18:00-18:15 New York | ticks et donnée extérieure à trouver |
| N152 | Gap local comparé à la nuit américaine : suivre la différence | Autre marché ou autre indice | 1 par indice au plus ; environ la moitié avec filtre | Ouverture locale de chaque indice ; sortie à la clôture, ou 15 h 30 (Francfort, Paris) et 14 h 30 (Londres) | ticks de plusieurs indices |
| N153 | Saut de l'indice avec volatilité implicite en hausse : suivre 6 à 8 minutes | Nouvelles, chocs | Non donné ; dépend du seuil de saut | Surtout l'heure d'ouverture et la fin de séance | ticks et indice ou futures VIX |
| N154 | JP225 autour du fixing de change de Tokyo, 9 h 55 (idée déduite) | Autre marché ou autre indice | 1 à 2 | 9 h 45 à 10 h 30, heure de Tokyo | ticks de l'indice et ticks de change |
| N155 | NAS100 : suivre à 09:30 le mouvement du bon du Trésor à 10 ans de 09:00 à 09:30 | Autre marché ou autre indice | environ 0,15 (756 jours sur 5 107) | 09:00-10:00 New York | ticks de l'indice et d'une obligation |
| N156 | Indices de la zone euro : jour d'adjudication allemande, à l'inverse du Bund | Calendrier, annonces | environ 28 par an (536 sur 19 ans) | 11:00-13:30 CET | ticks, obligation, calendrier daté |
| N157 | EUSTX50 et GER40 : le Bund casse sa première heure, l'indice ne suit pas | Autre marché ou autre indice | non donné ; au plus une ou deux | après la première heure de la séance européenne | ticks de l'indice et d'une obligation |
| N158 | US500, NAS100, US30 : jour d'adjudication américaine, suivre l'obligation de 13:30 à 14:00 | Autre marché ou autre indice | environ 0,37 (513 jours sur 1 370) | 13:30-14:00 New York | ticks, obligation, calendrier daté |
| N159 | US500, NAS100 : 15:00-15:30, suivre la barre 13:00-13:30 | Suite, cassure | 1 | 15:00-15:30 New York | ticks de l'indice |
| N162 | VIX au-dessus du VIX3M : cassure ratée de 09:30-09:45, jouer le retour dans la plage | Retour, contre-pied | rare : jours de tension seulement | 09:45-11:00 New York (fin à fixer) | ticks et indice ou futures VIX |
| N165 | Congé américain : acheter l'Europe si New York a fini en hausse | Calendrier, annonces | Environ 6 jours par an, moins ceux qui suivent une baisse | 9:00-17:30 CET ; Londres 8:00-16:30 | ticks de l'indice, calendrier daté |
| N166 | JP225 le jour de la Banque du Japon : dans le sens du dollar-yen | Calendrier, annonces | 8 réunions par an, une occasion au plus chacune | 11:00-14:00 JST, surtout 12 h | ticks, change, calendrier daté |
| N168 | HK50 et CHINAH : impulsion à 10:00 Pékin les jours de chiffres chinois | Calendrier, annonces | Environ une date par mois | 10:00 heure de Chine | ticks de l'indice, calendrier daté |
| N169 | CHINAH et HK50 : achat à 13:00, sortie 13:15, à la reprise du continent | Suite, cassure | Une | 13:00-13:15 heure de Chine | ticks de l'indice |
| N170 | E35 : retour après un choc qui fige les gros titres espagnols | Nouvelles, chocs | Rare : quelques-unes par mois au plus (estimation à vérifier) | Séance de Madrid, 9:00 à 17:30 | ticks de l'indice |
| N171 | CA60 à 15:50 : publication du déséquilibre de clôture de Toronto | Flux, enchères, options | Une au plus | 15:50 à 16:00, heure de New York | ticks de l'indice |
| N172 | JP225 : vendre quand le dollar-yen s'effondre à lui seul (intervention du Japon) | Autre marché ou autre indice | Très rare pour une vraie intervention (9 en 4 ans) ; plus souvent si l'on prend tout effondrement isolé du dollar-yen, nombre à compter | Jour et nuit ; heures vues au Japon : 0 h, 5 h, 8 h, 12 h, 13 h, 17 h, 19 h, 21 h | ticks de l'indice et ticks de change |
| N173 | NAS100 : achat le jour du CPI américain, 8:00 à 10:00 New York | Calendrier, annonces | 1 par mois | 8:00 à 10:00 New York | ticks de l'indice, calendrier daté |
| N175 | Nasdaq : boîte 09:00-09:30 New York, entrée sur clôture 5 minutes hors boîte | Suite, cassure | 0,5 avec filtre, environ 1 sans | Boîte 09:00-09:30, entrée 09:35-10:30, fin 16:00, heure de New York | ticks de l'indice |
| N177 | Petite bougie noire à longue mèche basse : ne pas croire au rebond, vendre 30 minutes | Suite, cassure | 0,2 à 0,5 (division) | 9:40 à 19:45, heure de Francfort | ticks de l'indice |
| N178 | Deux creux de clôture au même niveau en 5 minutes : acheter 50 minutes (« matching low ») | Retour, contre-pied | non dit ; environ 0,5 par action (division) | séance américaine | ticks de l'indice |
| N179 | NAS100 : trois bougies de 5 minutes en escalier, à suivre | Suite, cassure | environ 1 | 09:45-15:30 New York | ticks de l'indice |
| N181 | NAS100 : vendredi après-midi après une forte semaine de hausse | Calendrier, annonces | environ 16 par an | vendredi, début d'après-midi à 16:00 New York | ticks de l'indice, calendrier daté |
| N182 | Extrême du jour posé dans la dernière heure : retour le lendemain matin (achat et vente) | Retour, contre-pied | au plus 1 ; fréquence non donnée par la source | 9:30-11:30, heure de New York | ticks de l'indice |
| N183 | Du dimanche 20:00 au lundi 09:30 : achat seul, jamais de vente | Calendrier, annonces | 1 par semaine | Dimanche 20:00 à lundi 09:30 New York | ticks de l'indice |
| N185 | Nuit US500 : divergence RSI loin de la moyenne 200, retour vers la moyenne | Retour, contre-pied | Environ 0,6 (calculé : 432 trades sur 33 mois) ; plus avec un écart demandé plus faible, mais ce n'est pas prouvé | 00:00-08:00 New York | ticks de l'indice |
| N186 | Heure 08:00-09:00 : contrer la première sortie, avec un vrai stop | Retour, contre-pied | Au plus 1 | Fourchette 08:00-09:00, entrée 09:00-13:00 New York | ticks de l'indice |
| N187 | Fourchette asiatique : forte sortie qui recule, reprendre dans le sens de la sortie | Suite, cassure | Moins de 1 (au plus 1 par indice et par nuit) | 02:00-08:00 New York | ticks de l'indice |
| N188 | Zone morte 00:00-02:00 : à Londres, le même extrême est repris | Suite, cassure | Environ 0,6 (calculé : 34 % + 27 % des nuits) | Entrée 02:00-05:00 New York | ticks de l'indice |
| N191 | 20:00-20:15 : l'ordre du haut et du bas désigne le bord cassé d'abord | Suite, cassure | 1 par indice | 20:15-24:00 New York | ticks de l'indice |
| N192 | Vers minuit : suivre le sens de l'heure d'avant | Suite, cassure | 0,2 à 1 selon le seuil | 23:00-01:00 New York | ticks de l'indice |
| N195 | Suivre un choc hors calendrier en 5 à 30 secondes, sortie fixe à 15 minutes | Nouvelles, chocs | Environ 0,6 (297 trades en deux ans dans la source) | Toutes ; surtout séance américaine et soirée | ticks de l'indice |
| N196 | Bond de rumeur puis démenti : contrer quand le mouvement commence à être rendu | Nouvelles, chocs | Très rare | Toutes ; cas cités avant et après l'ouverture américaine | ticks de l'indice |
| N198 | Pétrole ou dollar saute, l'indice n'a pas encore bougé | Nouvelles, chocs | Rare | Toutes, surtout hors séance américaine | ticks, pétrole et change |
| N201 | Trou d'air régional sans nouvelle : acheter la reprise des indices européens | Nouvelles, chocs | Très rare : un cas daté dans la source. Abaisser le seuil donnerait des cas plus nombreux, à compter. | Séance européenne ; plus probable quand une grande place est fermée (Londres l'était) | ticks de plusieurs indices |
| N203 | JP225, AUS200, UK100 : krach éclair d'une devise en heure creuse et sans nouvelle, jouer le retour | Nouvelles, chocs | Exceptionnel : quelques cas en plusieurs années | Heures creuses : fin de New York, matin d'Asie | ticks de l'indice et ticks de change |
| N204 | NAS100, US500 : nuit de dépouillement électoral, suivre la levée d'incertitude | Nouvelles, chocs | Quelques nuits en plusieurs années | Nuit électorale, à partir de 18:00 New York | ticks de l'indice, calendrier daté |
| N205 | Choc de menace après une montée, vendre ; après une baisse, s'abstenir | Nouvelles, chocs | Rare ; non chiffré par la source pour un repérage par le prix | Séance américaine dans la source ; autres séances à vérifier | ticks et journal daté des nouvelles |
| N206 | Creux de choc politique, achat tardif de T+30 à T+120 | Nouvelles, chocs | Rare | Séance américaine dans la source | ticks et journal daté des nouvelles |
| N208 | GER40 17:15-17:30 : revente des calls par les traders du jour | Flux, enchères, options | 1 | 17:15-17:30 Berlin | ticks de l'indice |
| N209 | Acheteurs de la baisse coincés : deuxième jambe environ une heure après | Retour, contre-pied | Moins d'une par indice ; plus en cumulant les indices. Non chiffré par la source | Toutes les heures de séance ; pour une nuit très négative, contrôle à 10:30 New York (US500, NAS100, US30) | ticks de l'indice |
| N214 | Chemins semblables à quatre heures du matin | Modèle appris, étiquette | 0 à 1 dans la source ; plus avec un pas de 30 minutes | Heures fixes, transposables à toutes les séances | ticks de l'indice |
| N215 | Formule évoluée évaluée à heure fixe | Modèle appris, étiquette | 0,33 à 1 par formule | Ouverture (09:30) pour Y001 ; heures des autres non lues | ticks de l'indice |
| N219 | Matin lisse : suivre le sens depuis l'ouverture à la 41e minute | Suite, cassure | environ 0,6 par séance et par indice (402 trades en 2,8 ans) | 41 min après l'ouverture ; à essayer à l'ouverture de chaque séance | ticks de l'indice |
| N220 | GER40 : achat du soir après la clôture de Francfort, quand une barre étroite récente précède un marché calme | Suite, cassure | Environ 0,4 (97 par an annoncés) | Entrées 17:00-20:00 Francfort, sortie au plus tard 22:00 | ticks de l'indice |
| N221 | La bougie de 5 min d'avant l'ouverture confirme la première bougie | Suite, cassure | 0 à 1 | 09:35 New York à la clôture | ticks de l'indice |
| N222 | JP225 : acheter quand le prix penche vers le haut et que les ticks sont rares pour l'heure (matin d'Europe) | Suite, cassure | Environ 0,25 (65 par an) | 04:15-10:00 New York (heure serveur 11:15-17:00, GMT+2/+3) | ticks de l'indice |
| N223 | Jour de décision de la Fed : le gap d'ouverture se comble plus souvent que sa taille ne le prévoit | Calendrier, annonces | 8 jours par an et par indice | 09:30-14:00 New York | ticks de l'indice, calendrier daté |
| N225 | Suivre une cassure que l'indice voisin ne confirme pas | Autre marché ou autre indice | Environ 0,16 (41 par an) ; variante : un trade par jour au plus | 09:30-10:30 New York (variante : toute la séance) | ticks de plusieurs indices |
| N226 | Grand gap d'ouverture : achat dans le dernier quart d'heure | Flux, enchères, options | Au plus 1 ; environ 1 jour sur 5 à 0,5 % dans la source, achats et gaps des deux sens confondus moins de 0,4 | 15 dernières minutes du comptant | ticks de l'indice |
| N227 | CHINAH (et HK50) : contrer la première demi-heure chinoise | Retour, contre-pied | 1 au plus par indice | 10:00-11:00 heure de Chine | ticks de l'indice |
| N230 | Retour vers une moyenne que la séance de la veille n'a jamais touchée | Retour, contre-pied | Environ 33 par an et par indice (calcul : 463 trades sur 14 ans) | Ouverture du comptant (New York dans la source ; à transposer en Europe et en Asie) | ticks de l'indice |
| N234 | GER40 : suivre à 15:15 et 17:15 le sens du début d'après-midi après l'enchère de 13:00 | Suite, cassure | 1 à 2 | Signal 13:18-13:30 CET ; entrées 15:15 et 17:15 CET | ticks de l'indice |
| N235 | Prix d'ouverture recroisé plusieurs fois, puis au-dessus à 10:30 | Suite, cassure | Environ 0,15 | 10:31-11:16 New York | ticks de l'indice |
| N236 | Clôture de Londres : retour vers un extrême du jour entre 11:15 et 11:30 New York | Flux, enchères, options | 1 au plus par indice | 11:15-11:30 New York | ticks de l'indice |
| N237 | GER40, vendredi soir : achat vers 20:00, sortie avant la clôture de 22:00 | Calendrier, annonces | Environ 1 par semaine | 20:00-22:00 Francfort, vendredi | ticks de l'indice |
| N253 | Saturation : trois dépassements du même côté, aucun de l'autre | Suite, cassure | Inconnu en ticks ; rare en journalier | Toutes | ticks de l'indice |
| N255 | Pente ajustée sur les dernières minutes, avec seuil, dans les deux sens | Suite, cassure | Moins de 1 (2 à 3 ordres par semaine active sur ES, 19 au plus) | Source : séance de New York ; autres tranches à tester (transposition) | ticks de l'indice |
| N257 | Jour d'expiration : grand écart baissier, pointe contraire dans les premières minutes, puis repli jusqu'à la clôture | Retour, contre-pied | Bien moins de 1 ; au plus les jours d'expiration | Matinée locale, sortie à la clôture | ticks de l'indice, calendrier daté |

## Bloc E. Témoins négatifs

La source les voit perdre, les contredit ou s'appuie sur une erreur. Elles servent à vérifier notre banc de test.

| Fiche | Idée | Famille | Occasions par jour | Heures | Données nécessaires |
|---|---|---|---|---|---|
| N017 | US500 : vente quand Londres ouvre en chute | Suite, cassure | environ 0,1 (estimation) | 8:15-12:00 Londres | ticks de l'indice |
| N045 | Choc avec volatilité en expansion et rendements 1 min asymétriques | Retour, contre-pied | ~1,6 par jour (calcul : 132 trades / 82 jours) | Séance 09:00-20:00 Berlin dans la source | ticks de l'indice |
| N052 | CAC40 et UK100 : vente après cinq bougies très pleines à la hausse | Retour, contre-pied | très rare en 1 heure, plus fréquent en M5 | séance européenne, heures non précisées | ticks de l'indice |
| N115 | Accélération en courbe sur 60 minutes : contrer ou suivre | Retour, contre-pied | 0 à 2 (estimation) | Toute la séance | ticks de l'indice |
| N143 | US500 et NAS100 : creux de 14:00-15:00 New York puis rebond | Retour, contre-pied | bien moins de 1 | 14:00-16:00 New York | ticks de l'indice |

## Bloc F. Garde-fous

Elles retirent des trades dangereux.

| Fiche | Idée | Famille | Occasions par jour | Heures | Données nécessaires |
|---|---|---|---|---|---|
| N048 | Après un coupe-circuit américain : pas d'achat à la reprise, achat vers la 10e minute | Nouvelles, chocs | Presque jamais : quatre cas dans la source | Séance américaine, après un arrêt | ticks de l'indice |
| N051 | Après un retour perdu, ne pas rentrer dans le même sens ; tester le sens inverse | Retour, contre-pied | zéro à deux par indice, estimation à vérifier | séance américaine dans la source, toutes séances à tester | ticks de l'indice |
| N120 | Filtre : refuser le troisième signal de même sens dans l'heure | Modèle appris, étiquette | Filtre, retire des trades | Toutes ; exemple de la source 14:03-16:04 UTC | ticks de l'indice |
| N197 | Écart de week-end : ne pas viser le comblement en une heure, suivre après normalisation | Nouvelles, chocs | Au plus une par semaine | Réouverture du dimanche soir, New York | ticks de l'indice |
| N228 | Garde-fou « aimant » : pas d'achat de retour quand l'indice approche du seuil de coupe-circuit | Retour, contre-pied | Presque jamais : quelques jours en plusieurs années | Séance au comptant | ticks de l'indice |
| N245 | Garde-fou : marches de prix aux jours de changement d'échéance et de dividende | Calendrier, annonces | Aucune : retire de fausses occasions, quelques jours par mois au plus (estimation non vérifiée) | Autour du changement de jour et à l'ouverture du comptant de chaque indice | ticks de l'indice, calendrier daté |
