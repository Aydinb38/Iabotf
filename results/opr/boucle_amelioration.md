# IABot OPR : journal de la boucle d'amélioration

Demande : « améliorer tout ce qu'il y a à améliorer pour qu'il rapporte beaucoup plus », avec la méthode du Loop
Engineering : un objectif mesurable, une idée à la fois, un contrôle automatique qui dit oui ou non, un registre de
tout ce qui a été essayé, et une règle d'arrêt écrite d'avance.

**En bref**

- Le backtest MetaTrader a révélé **trois défauts réels**, sans rapport avec la stratégie. Ils sont corrigés et
  vérifiés (§2). Un quatrième, dans mon premier correctif, a été trouvé en rejouant 14 ans et corrigé lui aussi.
- Ces correctifs ont ensuite été confiés à huit agents chargés de les prendre en défaut. Ils ont trouvé **neuf défauts,
  tous dans mes corrections**, aucun dans la stratégie. Huit sont corrigés et ont leur test automatique ; le neuvième
  (un indice non américain) relève du guide (§2). Une dernière passe de quatre agents, sur ces corrections-là, en a
  trouvé deux de plus, mineurs : corrigés et testés eux aussi, à un cas étroit près (§2).
- **618 essais** ont été notés ([`boucle_registre.csv`](boucle_registre.csv)). Une seule amélioration de la stratégie
  en sort : mesurer la zone de bruit **depuis la clôture de la veille** au lieu de l'ouverture. Sur 2013-2023, au
  profil Équilibré : 19,2 % par an → 26,8 % par an, creux maximal 17,5 % → 12,0 % (§6).
- Cette amélioration ne devait entrer dans le robot que si la période gardée de côté (2024-2026) la confirmait. Le
  test a été déclaré au §7 **avant** d'être lancé. **Résultat (§8) : refusée.** Sur 2024-2026 la nouvelle zone fait
  moins bien que la version 1 (12,9 % par an contre 17,0 %). Le robot garde donc sa stratégie actuelle.
- Ce que la boucle apporte au robot : les trois correctifs, dont une taille de position enfin égale à celle du profil
  choisi. Ce qu'elle n'a pas trouvé : un moyen honnête de gagner plus sans risquer plus.

## 1. Les règles de la boucle

| Élément | Choix |
|---|---|
| Objectif mesuré | Le Sharpe : le gain par unité de risque, frais compris. À risque égal, +20 % de Sharpe = +20 % de rendement. Augmenter le levier n'est pas une amélioration. |
| Banc d'essai | [`tools/research/oprloop.py`](../../tools/research/oprloop.py). Il ne lit que 2013-2023 : mise au point (2013-2019) et validation (2020-2023). |
| Portes automatiques | P1 mieux que la version en place sur les deux périodes ; P2 gain moyen de Sharpe d'au moins 0,10 ; P3 mieux dans 90 % des tirages au sort des journées (2 000 tirages au tour 1 et pour le candidat, 1 000 aux tours 2 et 3) ; P4 pas moins bien avec un spread triplé. |
| Relecture contradictoire | Chaque idée qui passe les portes est confiée à un second agent chargé de la démolir : la refaire sans le code de l'auteur, chercher un regard vers le futur, essayer les réglages voisins, les années une à une, les autres indices. |
| Idée jugée « faible » | Elle n'entre pas dans le robot sur la seule foi de 2013-2023. Elle ne peut y entrer que par le second regard (§7), et seulement si l'objection est de celles qu'une période de plus peut trancher. |
| Fidélité au robot | Une idée retenue est codée dans l'EA, puis l'EA et le moteur de recherche doivent prendre les mêmes trades. |
| Règle d'arrêt | Deux tours de suite sans nouvelle amélioration acceptée. |
| Période gardée de côté | 2024-2026 n'a servi à choisir aucun réglage. Elle sert une seule fois, à la fin, à confirmer ou refuser la configuration déclarée d'avance. |

Dans les tableaux, « +0,40 / +0,24 » se lit : gain de Sharpe sur 2013-2019 / sur 2020-2023, contre la version en place.

## 2. Tour 0 : ce que le vrai MetaTrader a révélé

Le rapport du testeur de MetaTrader 5 (USTEC, MetaQuotes-Demo, 27/07/2022 au 28/06/2024, profil Maximum, 2 000 EUR :
+131,7 %, 402 trades, creux 13,8 %) a été comparé trade par trade à l'émulateur. Trois écarts entre ce que le robot
croyait faire et ce que ce courtier fait.

| Défaut | Ce qui se passait | Correctif | Contrôle |
|---|---|---|---|
| Le vendredi, le courtier s'arrête avant l'heure où le robot ferme tout | Sur 87 positions ouvertes un vendredi, 34 sont restées ouvertes tout le week-end et n'ont été fermées que le lundi vers 01:00 (heure du serveur). Effet sur ce test : -88 EUR au total, de -90 à +53 EUR par position. Un risque de week-end que la stratégie n'a jamais voulu prendre. | Le robot lit les horaires déclarés du symbole et l'heure où les cotations se sont réellement arrêtées les semaines précédentes. Ces jours-là il ferme plus tôt. | Scénario 36 : l'ancien robot échoue (15 positions gardées au-delà de leur journée), le nouveau passe (0). |
| La règle d'heure d'été du serveur n'était pas celle du réglage par défaut | Le serveur suit la règle européenne, le réglage par défaut était la règle américaine, et le testeur ne donne pas le décalage horaire du serveur. Environ quatre semaines par an (mars, fin octobre), le robot faisait tout une heure trop tard. | Le robot vérifie la règle d'après les cotations (le sursaut d'activité de l'ouverture de Wall Street) et se corrige seul (`InpAutoDST`). | Scénario 37 : exactement les trades du bon réglage, en test comme en réel. |
| La taille des positions était arrondie vers le bas | Sur un petit compte (2 000 EUR, pas de 0,1 lot), l'exposition réelle restait sous celle du profil choisi. | Arrondi au lot le plus proche, jamais au-dessus du levier maximal du profil. | Mêmes entrées et sorties ; exposition réelle / visée contrôlée sur trois profils. |

**Un quatrième défaut, dans mon premier correctif.** En rejouant 14 ans avec l'horloge de ce courtier, j'ai vu le
robot corrigé tout fermer à 15h10 (New York) au lieu de 15h55 pendant 48 journées : les deux semaines qui suivent le
changement d'heure européen, les années où il arrive trois semaines après l'américain (2019, 2020, 2024, 2025, 2026).

- Cause : pendant ces trois semaines, Wall Street ferme une heure plus tôt à l'horloge du serveur. Le robot comparait
  ensuite « à la même heure du serveur » et prenait ces journées pour un arrêt des cotations 45 minutes avant la
  clôture.
- Correction : les journées où le serveur avait le même écart avec New York qu'aujourd'hui font foi.
- Contrôle ajouté au scénario 36 (printemps 2020) : l'ancien code échoue (76 trades sur 78), le nouveau passe (78 sur
  78). Aucun scénario ne couvrait une année à trois semaines d'écart.

**Avant et après, sur la période du test et dans les conditions de ce courtier** (émulateur : horloge européenne,
cotations arrêtées le vendredi à 22h55, 2 000 de départ, lot minimum 0,1) :

| Profil | Ancien robot | Ancien robot, mis à la bonne heure | Robot corrigé | Creux avant → après | Positions gardées au-delà de leur journée |
|---|---:|---:|---:|---:|---:|
| Prudent | +19,0 % | +16,4 % | +24,4 % | 2,8 % → 3,8 % | 39 → 0 |
| Équilibré | +50,0 % | +46,8 % | +52,6 % | 6,8 % → 7,3 % | 40 → 0 |
| Dynamique | +87,4 % | +78,7 % | +89,0 % | 11,2 % → 10,8 % | 40 → 0 |
| Maximum | +135,0 % | +114,9 % | +130,2 % | 14,2 % → 14,2 % | 40 → 0 |

L'émulateur retrouve le vrai testeur avec l'ancien robot : +135,0 %, 409 trades, facteur de profit 1,46, creux 14,2 %,
34 positions du vendredi gardées le week-end, contre +131,7 %, 402 trades, 1,48, 13,8 % et 34 positions dans
MetaTrader. Les cours et les spreads de MetaQuotes-Demo ne sont pas ceux de mes données.

**Ces corrections ne font pas bondir ce backtest-là, et je préfère le dire.**

- **L'horloge fausse a eu de la chance sur ces deux ans** (deuxième colonne : l'ancien robot avec la bonne règle
  d'heure d'été saisie à la main). La corriger coûte 3 à 20 points ici. Sur 2013-2026 c'est l'inverse : 10 000
  deviennent 89 088 avec l'heure fausse et 111 481 avec la bonne (profil Équilibré, même horloge de courtier,
  cotations jusqu'à la clôture). Je corrige parce qu'un robot qui se trompe d'heure tient des positions à des heures
  que personne n'a testées, pas pour embellir un test.
- **L'arrondi et le vendredi rapportent 6 à 15 points** (de la deuxième à la troisième colonne) : c'est l'exposition
  que le profil demandait et n'obtenait pas. Le gain et le creux montent ensemble, ce n'est pas un gain gratuit.
- Contrôle croisé au profil Maximum : le robot corrigé avec la correction de l'horloge désactivée fait +144,7 %,
  contre +135,0 % pour l'ancien dans les mêmes conditions.

**Les positions gardées le week-end étaient un pari que personne n'avait choisi.** Sur 14 ans dans les conditions de
ce courtier, l'ancien robot affiche plus que le robot corrigé (10 000 → 117 628 contre 107 324). L'écart vient des 249
positions qu'il gardait au-delà de leur journée, dont 204 du vendredi au lundi :

- 138 gagnantes sur 249 (55 %). Effet moyen : +0,08 % de la valeur de la position (achats -0,02 %, ventes +0,18 %),
  avant les frais de financement de trois nuits, que l'émulateur ne compte pas.
- **Un seul week-end fait 42 % de leur gain total** : du 4 au 7 avril 2025, une vente gardée pendant le krach.
- La pire (un achat gardé le 13 mars 2020) coûte 2,5 % de la valeur de la position. Le stop ne protège pas d'une
  ouverture en écart le lundi.
- Dans le vrai test, les 34 positions du week-end ont coûté 88 EUR au total. Dans l'émulateur, les 40 positions
  gardées sur la même période coûtent 58.

Sur un courtier dont le serveur suit la règle américaine et cote jusqu'à la clôture (le cas de tous les tests du
guide), rien ne change : 2 948 trades identiques sur 2013-2026, seule la taille diffère (10 000 → 111 343 avant,
111 481 après). Sur un serveur à heure d'été européenne, le robot corrigé trouve la règle seul et prend exactement ces
2 948 trades.

**Les correctifs ont été relus par huit agents chargés de les prendre en défaut.** Quatre relecteurs (taille des
positions, arrêt du courtier, horloge, régressions), puis quatre vérificateurs qui ont rejoué chaque constat pour
essayer de le réfuter. Aucun défaut dans la stratégie ni dans le calcul de la taille. **Neuf défauts dans mes
correctifs**, un sérieux et huit mineurs, plus des phrases du guide devenues fausses.

| Défaut trouvé | Ce qui pouvait arriver | Ce qui a été fait | Contrôle |
|---|---|---|---|
| **Sérieux.** Une règle d'heure d'été juste remplacée par une fausse | Serveur sans heure d'été, bien réglé. Une seule séance aux cotations incomplètes (17 octobre 2013) suffisait : règle américaine adoptée le 29 octobre, puis l'européenne, et retour à la bonne le 2 avril 2014. Cinq séances traitées une heure trop tard. | La preuve se fait séance par séance : 3 séances lisibles sur les 6 dernières doivent montrer l'ouverture à l'heure de l'autre règle, et une seule qui montre l'inverse arrête tout. Une séance aux cotations trouées ne compte pas. | Scénario 38 (octobre 2013) : il échoue sur l'ancien code, passe sur le nouveau. Les cas des relecteurs, rejoués : plus aucune règle adoptée à tort, mêmes trades que sans le contrôle. |
| Seuil du contrôle calé sur des cotations tronquées | Mes données s'arrêtent 15 minutes après la clôture, un vrai CFD cote une heure de plus. Sur les quelque 370 séances de mes données qui cotent jusqu'à 17h00 (New York), la correction ratait une fois sur six, au lieu d'une sur 75. | Seuil remesuré sur ces séances. Une seconde mesure, qui ne dépend pas de ce que le courtier cote après la clôture, doit confirmer. | Scénario 38 (mars 2015) : règle corrigée dès la première cotation, mêmes trades que le bon réglage. Il échoue sur l'ancien code. |
| Faux avertissement « Wall Street ouvre une heure plus tôt » | Quand le flux s'arrête une heure avant la clôture (2 au 5 novembre 2015), le robot conseillait de changer un réglage juste. | Le calme d'une heure sans cotation ne passe plus pour une ouverture : le début de séance doit le confirmer. | Scénario 38 (novembre 2015) : il échoue sur l'ancien code, passe sur le nouveau. |
| Avertissement mensuel jamais réarmé | Après un changement de paramètres dans le mois, l'avertissement ne revenait pas : on pouvait croire le réglage enfin juste. | Remis à zéro à chaque initialisation : l'avertissement est redonné aussitôt. | Scénario 38 : sans la correction il échoue, avec elle il passe. |
| Fuseau horaire de l'ordinateur faux d'une heure | Sur un compte, le robot « expliquait » cette erreur par l'heure d'été : 9 changements de règle en 18 mois, chacun avec le conseil de modifier un réglage juste. | Aucune règle n'est adoptée quand les séances où les règles sont d'accord montrent elles aussi une heure d'écart. Une alerte dit de vérifier le fuseau de l'ordinateur. | Scénario 38 : sur un an, dans les deux sens, 0 changement de règle et 12 alertes mensuelles. Il échoue sur l'ancien code. |
| Règle apprise puis oubliée (réglage manuel) | À chaque relance du terminal, la règle devait être retrouvée dans l'historique. S'il est trop court : 3 séances une heure trop tard à chaque changement d'heure. | La règle adoptée est mémorisée par le terminal et reprise au lancement. | Scénario 37 : après un redémarrage, mêmes trades que le bon réglage. Il échoue sur l'ancien code. |
| Indice non américain | Sur le DAX, le contrôle adoptait une règle fausse dès la première cotation. | Le cas rejoué ne se produit plus. Le guide demande de désactiver le contrôle sur un indice non américain, que le robot n'est pas fait pour trader. | Rejeu du cas : aucune règle adoptée, mêmes trades que sans le contrôle. |
| Fermeture avancée à tort après un changement d'heure | C'est le quatrième défaut décrit plus haut. Deux relecteurs l'ont retrouvé de leur côté. | Le correctif décrit plus haut. | Scénario 36 (printemps 2020). Les 10 rejeux de protection du vérificateur, refaits sur le robot final : mêmes trades que son propre correctif dans les 5 cas d'horloge européenne, aucune position gardée au-delà de sa journée dans les 10. |
| Entrée prise juste avant une fermeture avancée | Les jours où le courtier s'arrête tôt, la dernière décision pouvait tomber 1 à 5 minutes avant la fermeture : le spread payé pour rien, quelques fois par an. | Plus d'entrée à moins de 15 minutes de la fermeture. Le réglage « pas d'entrée dans les X dernières minutes » se compte depuis la fermeture avancée. | Scénario 36 : il échoue sur l'ancien code, passe sur le nouveau. |

**Dernière passe : quatre agents sur ces corrections-là.** Deux des vérificateurs (horloge, régressions) ont d'abord
rejoué leurs propres cas sur le code corrigé : ils n'y retrouvent aucun des défauts qu'ils avaient confirmés. Puis
deux nouveaux relecteurs et deux vérificateurs ont relu les corrections elles-mêmes, sans rien lire après 2023.

- **Ce qui tient.** Sur 2013-2023, quand le serveur suit la règle américaine et cote jusqu'à la clôture, le robot
  prend exactement les mêmes trades qu'avant ces corrections (2 112 trades, fichiers identiques, aux profils Équilibré
  et Maximum). Sur un serveur à heure d'été européenne, les entrées sont les mêmes et trois trades se ferment
  45 minutes plus tard : ceux que l'ancien code fermait trop tôt (avril 2019, mars et avril 2020). Sur ce même serveur
  laissé sur le réglage par défaut (votre cas), 456 départs de test répartis sur dix ans : la règle est corrigée à la
  première cotation les 456 fois.
- **Défaut mineur 1 : une séance trouée bloquait la correction de la règle.** Une séance passée dont la première heure
  n'est pas cotée était lue comme « Wall Street a ouvert une heure plus tard » : à elle seule, elle donnait raison à
  la règle en vigueur. Mesuré sur un serveur sans heure d'été laissé sur le réglage par défaut : pour un test lancé
  entre le 21 octobre 2013 et le 2 avril 2014, le plus souvent trois séances traitées une heure trop tard (quatre ou
  cinq pour un départ du 21 au 28 octobre 2013). Une seule séance de ce genre en dix ans et demi de cotations (le
  17 octobre 2013), aucune dans votre configuration. Corrigé : cette séance ne compte plus. Scénario 38 : il échoue
  sur l'ancien code, passe sur le nouveau.
- **Défaut mineur 2 : un arrêt nouveau ignoré après un changement d'heure.** Ce défaut venait de mon correctif de la
  fermeture avancée. Sur un serveur à heure d'été européenne, un arrêt des cotations apparu autour d'un changement
  d'heure était ignoré jusqu'à trois vendredis de plus, position gardée le week-end. Un arrêt permanent n'était pas
  touché : sur onze ans, plus de 500 vendredis fermés en avance, aucune position gardée à cause de lui. Corrigé pour
  un arrêt réglé sur l'heure de New York, le cas rejoué par les relecteurs : les quatre dernières semaines, lues à
  l'heure de New York, comptent aussi. Scénario 36 : il échoue sur l'ancien code, passe sur le nouveau. Un
  vérificateur avait proposé cette correction à la passe précédente et je l'avais jugée superflue : j'avais tort. Un
  arrêt réglé sur l'heure du serveur, plus d'une heure avant la clôture, n'est pas couvert : voir « Ce qui reste ».
- **Une phrase du guide était trop optimiste** (« 45 minutes trop tôt » : c'est jusqu'à une heure, selon le
  courtier). Corrigée ci-dessous et dans le guide.

Chacune des deux corrections a été écrite et rejouée séparément par le relecteur et par son vérificateur, puis
intégrée avec son test. Avec elles, le robot prend les mêmes trades qu'avant dans tous les rejeux de ce journal et
dans les dix rejeux de protection cités plus haut.

**Contrôle de l'intégration (trois agents).** Un contrôleur pour le code et ses tests, un autre pour le guide et ce
journal, puis un vérificateur pour les constats du second, toujours sans rien rejouer après 2023.

- **Code et tests : rien à reprendre.** Les deux corrections telles que les vérificateurs les avaient testées,
  appliquées au code précédent, donnent le même programme que le code intégré, octet pour octet : seuls des
  commentaires diffèrent. Chaque nouveau contrôle échoue sans sa correction et passe avec elle ; l'autre correction
  n'y change rien. Dans un cas construit pour mettre en jeu les deux corrections à la fois, le robot prend les mêmes
  121 trades que le bon réglage et apprend l'arrêt le même vendredi ; avec une seule des deux, la règle ou l'arrêt
  est trouvé en retard.
- **Guide et journal : sept défauts de rédaction, tous confirmés et corrigés.** Le plus important, dans le guide
  comme dans ce journal : j'avais sous-estimé le cas qui reste (j'écrivais un vendredi de plus, c'est jusqu'à trois :
  voir ci-dessous). Deux phrases promettaient trop : « mêmes trades qu'avant » ne vaut tel quel que sur un serveur à
  règle américaine, et la correction du défaut mineur 2 ne couvre qu'un arrêt réglé sur l'heure de New York. Le
  reste : un chiffre tiré d'un seul rejeu, et deux phrases du guide à préciser.

Je m'arrête là : chaque passe trouve moins, et dans des cas plus étroits.

**Ce qui reste, et pourquoi je l'ai laissé.**

- **Une dizaine de séances par an fermées jusqu'à une heure trop tôt, sur un seul type de serveur** : celui qui n'a
  pas d'heure d'été et dont les cotations s'arrêtent moins d'une heure après la clôture, pendant les deux semaines qui
  suivent le retour à l'heure d'hiver américaine (45 minutes trop tôt quand le courtier cote encore un quart d'heure
  après la clôture). Le vérificateur propose de se fier à une seule journée comparable pour diviser ce
  délai par deux. Je garde le choix prudent : fermer trop tôt coûte peu, garder une position la nuit est le défaut
  qu'on corrige. Ces jours-là, le journal du robot dit désormais que c'est une précaution et qu'elle cessera
  d'elle-même ; un test fige ce comportement.
- **Un arrêt nouveau réglé sur l'heure du serveur, apparu autour d'un changement d'heure.** Si le courtier se met à
  arrêter l'indice plus d'une heure avant la clôture, à heure fixe du serveur, pendant une période d'écart entre les
  changements d'heure américain et européen ou dans les deux semaines qui la précèdent, la correction du défaut
  mineur 2 ne change rien : après la période, le robot ferme encore environ une heure trop tard. L'arrêt est manqué
  jusqu'à trois vendredis de plus que les trois habituels, position gardée le week-end quand il y en a une. Rejoué
  avec un arrêt à 21h55 (heure du serveur) : au pire trois vendredis de plus en mars 2019 (écart de trois semaines),
  deux en mars 2022 (deux semaines), un à l'automne 2022 (une semaine). C'est le prix du correctif du quatrième
  défaut (plus haut) : avant lui, le robot ne manquait ici que les trois vendredis habituels, mais il fermait à tort
  48 journées en 14 ans. Le couvrir demanderait de relire les semaines d'écart à l'heure du serveur, la lecture même
  qui fermait à tort : je le signale dans le guide (§14) plutôt que de la réintroduire.
- **La première correction de la règle a besoin de séances où les règles diffèrent.** Dans le testeur, MetaTrader
  fournit l'historique depuis le début de l'année précédente : la règle est trouvée dès le premier jour. Sur un compte
  en réglage manuel dont le terminal n'aurait que quelques semaines d'historique, elle attend la troisième séance du
  changement d'heure suivant, puis elle est mémorisée. Forcer le terminal à télécharger huit mois d'historique peut
  le bloquer jusqu'à 45 secondes par appel, et l'émulateur ne peut pas le vérifier : je l'écris dans le guide plutôt
  que d'ajouter du code non testé.
- **Sur la période de votre test, un seul de ces défauts jouait** : la fermeture avancée à tort, sur deux trades
  d'avril 2024 fermés à 22h10 au lieu de 22h55 (heure du serveur). Les 417 autres trades sont les mêmes avant et après
  la relecture. Au profil Maximum : +125,3 % avant, +130,2 % après. Les tableaux de ce journal sont ceux du robot
  final.

Vérification du robot final : 27 tests unitaires, 38 scénarios sur 38 (206 contrôles), mêmes trades que le moteur de
recherche sur 2013-2026 (2 926 trades identiques, 99,29 %), compilation par le vrai MetaEditor sans erreur ni
avertissement ([rapport](../../tools/verify/last_report_opr.md)).

## 3. Tour 1 : neuf familles d'idées, 525 fiches

Neuf agents ont exploré chacun une famille sur le même banc, avec la consigne de tout noter, échecs compris. Sept
agents sceptiques ont relu les familles qui défendaient un candidat. « Passent les portes » compte les fiches, pas les
idées : une même idée y figure avec ses réglages voisins et sur plusieurs indices.

| Famille | Fiches | Passent les portes | Ce qui en sort | Avis du sceptique |
|---|---:|---:|---|---|
| Zone de bruit | 88 | 25 | Mesurer la zone depuis la clôture de la veille (14 séances, largeur x1,2 : +0,55 / +0,32). Tout le reste de la famille : rien de fiable. | Faible, « à la limite haute ». Détail au §6. |
| Taille des positions | 41 | 14 | Ventes à 0,65 de la taille (+0,07 / +0,22) ; volatilité par moyenne exponentielle (+0,12 / +0,13) ; taille selon la volatilité déjà vue dans la séance (+0,06 / +0,28). | Rendu après la déclaration (§8). Ventes réduites : faible. Volatilité de séance : faible. Moyenne exponentielle : **confirmée**, mais « attendre +0,03 à +0,06, pas +0,12 ». |
| Sorties | 111 | 14 | Sortie des achats sur le prix moyen seul (+0,12 / +0,25 avec des contrôles toutes les 15 minutes). La sortie « prix moyen seul, toutes les 15 minutes », que j'avais avancée avant la boucle, passe les portes mais l'explorateur la démonte : elle ne tient plus quand la grille des entrées est décalée de 10 ou 20 minutes. | Rendu après la déclaration (§8). Faible : sur les 30 décalages possibles des heures de décision, le gain moyen tombe à +0,10 / +0,11, et 3e sur 96 combinaisons voisines essayées. |
| Contexte du jour | 73 | 30 | Ne pas vendre le lendemain d'une séance finie en baisse hors de la zone (+0,08 / +0,59). | Faible : gain dans le bruit sur 2013-2019, tout vient de la période où la règle a été trouvée, et elle renonce aux ventes dans les baisses en cascade. « Ne pas l'intégrer telle quelle. » |
| Volume et événements | 38 | 14 | Miser plus quand les 30 minutes d'avant l'entrée sont calmes (+0,07 / +0,42). Le volume lui-même n'apporte rien (filtre de volume : -0,38 / -0,41). | Faible : la moitié du gain vient de la seule année 2021 ; c'est un déplacement d'exposition, pas un avantage nouveau. |
| Idées publiées | 35 | 9 | Ventes à demi-taille (+0,09 / +0,31). Les trois pistes tirées des articles ne donnent rien de fiable. | Faible : rien d'établi sur 2013-2019 ; surtout un penchant acheteur dans un indice qui montait ; perd quand les ventes portent l'année (2018 : -0,49). |
| Apprentissage automatique | 40 | 13 | Aucun modèle appris fiable. Sous-produit : la même règle des ventes à demi-taille. | Faible : « à proposer en option, pas comme amélioration acquise ». |
| Entrées | 62 | 11 | Aucun candidat : les 30 règles d'entrée posées seules sont toutes rejetées. Les 11 fiches qui passent sont des combinaisons avec la sortie « 15 minutes ». | Pas de candidat à relire. |
| Indice et marchés | 37 | 2 | Rien pour le Nasdaq 100 : un second indice en confirmation ne trie pas mieux qu'un tirage au sort. Les deux fiches qui passent ne concernent que le Dow Jones. | Pas de candidat à relire. |

## 4. Tour 2 : chaque idée restante, posée sur la nouvelle zone (75 fiches)

Une idée qui aidait la version 1 peut ne plus rien ajouter une fois la zone changée. Chaque candidat du tour 1 a donc
été refait par un code indépendant, posé sur la nouvelle zone et mesuré contre elle.

La nouvelle zone elle-même, contre la version 1 (2 000 tirages) :

| Séances, largeur | Gain 2013-2019 / 2020-2023 | Avec spread triplé | Tirages gagnants | Portes |
|---|---:|---:|---:|---|
| 14, x1,0 | +0,27 / +0,18 | +0,25 / +0,15 | 89,9 % | rejetée (P3, à 0,1 point) |
| **14, x1,1** | **+0,40 / +0,24** | +0,39 / +0,23 | 96,0 % | passe |
| 14, x1,2 | +0,55 / +0,32 | +0,55 / +0,32 | 99,3 % | passe |
| 14, x1,3 | +0,55 / +0,24 | +0,57 / +0,25 | 98,2 % | passe |
| 14, x1,4 | +0,57 / -0,04 | | | rejetée (P1) |
| 12, x1,1 | +0,30 / +0,35 | +0,27 / +0,33 | 95,4 % | passe |
| 17, x1,1 | +0,40 / +0,15 | +0,40 / +0,13 | 94,3 % | passe |
| 30, x1,0 | +0,64 / -0,19 | | | rejetée (P1) |

Autres indices, 14 séances x1,1 : Dow Jones +0,57 / +0,24 (passe) ; S&P 500 +0,80 / 0,00 (rejetée : rien sur
2020-2023) ; DAX +0,39 / +0,16. La carte complète (110 réglages, deux façons de mesurer la zone, 4 indices) est dans
[`boucle_carte_zone.csv`](boucle_carte_zone.csv).

Les autres idées, posées sur la nouvelle zone (largeur x1,0) et mesurées contre elle :

| Idée | Gain | Portes | Suite donnée |
|---|---:|---|---|
| Ventes à 0,65 de la taille | +0,14 / +0,12 | passe | Non retenue : même idée que les « ventes à demi-taille », jugée faible par deux sceptiques (pari sur un indice qui monte). |
| Pas de vente le lendemain d'une séance de baisse | +0,11 / +0,46 | passe | Non retenue : jugée faible au tour 1, pour les mêmes raisons. |
| Sorties contrôlées toutes les 15 minutes | +0,09 / +0,27 | passe | Non retenue : +0,02 seulement sur 2013-2019 avec un spread triplé, et perdante sur 3 grilles horaires décalées sur 10 en 2020-2023. |
| Volatilité par moyenne exponentielle (demi-vie 8) | +0,14 / +0,03 | rejetée | |
| Taille selon la volatilité du jour | +0,05 / +0,16 | rejetée | |
| Taille selon le calme des 30 minutes | +0,02 / +0,17 | rejetée | |
| Sortie des achats sur le prix moyen seul | -0,09 / +0,18 | rejetée | |
| 20 réglages changés un par un (heure de la première décision, pas, stop, filtres) | le meilleur : +0,09 / +0,20 | tous rejetés | Le meilleur (décisions toutes les 15 minutes) tombe à -0,05 / +0,11 avec un spread triplé. Rien à gagner à retoucher les réglages un par un. |

Aucune amélioration nouvelle acceptée à ce tour : ce qui passe les portes avait déjà été jugé faible.

## 5. Tour 3 : hypothèses nouvelles (18 fiches)

| Hypothèse | Meilleur résultat | Portes |
|---|---:|---|
| Deux grilles de décision décalées, demi-taille chacune | +0,05 / -0,11 | rejetée |
| Moitié ancienne zone, moitié nouvelle | -0,08 / +0,04 | rejetée |
| Demi-taille pour les cassures fortes | -0,22 / -0,14 | rejetée : les cassures fortes sont les meilleures |
| Demi-taille pour les cassures faibles | +0,01 / +0,13 | rejetée (83 % des tirages) |
| Pas de trade contre l'écart de la nuit | +0,09 / +0,02 | rejetée (88 %) |
| Deux indices à risque total égal (Nasdaq + Dow Jones ou S&P 500) | -0,02 / +0,01 | rejetée |

Aucune fiche ne passe. Deux tours de suite sans amélioration acceptée : **la règle d'arrêt est atteinte**.

## 6. Décision

**Candidat unique : la zone de bruit mesurée depuis la clôture de la veille, 14 séances, largeur x1,1.**

La règle, en clair. Version 1 : le robot mesure de combien le cours s'écarte d'habitude de l'**ouverture**, à chaque
minute de la séance, et n'entre que si le cours sort de cette zone. Nouvelle zone : il mesure l'écart depuis la
**clôture de la veille**, mouvement de la nuit compris, et la zone part de cette clôture. Rien d'autre ne change :
mêmes heures de décision, mêmes sorties, même stop, même taille.

Pourquoi cette largeur. La largeur x1,0 ne demande aucun réglage nouveau, mais elle échoue de 0,1 point à la porte P3.
La largeur x1,2 donne les plus beaux chiffres, et c'est justement pour cela que je ne la prends pas : le plus beau
chiffre d'une carte doit toujours une part à la chance. Sur dix grilles
horaires décalées de 5 minutes (première décision de 9h45 à 10h30) :

| Largeur | Gain moyen sur les 10 grilles | Pire grille | Grilles gagnantes (sur 10) |
|---|---:|---:|---:|
| x1,0 | +0,18 / +0,34 | -0,06 / +0,10 | 9 / 10 |
| **x1,1** | **+0,34 / +0,33** | **+0,04 / +0,08** | **10 / 10** |
| x1,2 | +0,45 / +0,26 | +0,01 / -0,09 | 10 / 9 |
| x1,3 | +0,41 / +0,21 | +0,10 / -0,32 | 10 / 7 |

x1,1 est le seul réglage qui gagne sur les dix grilles dans les deux périodes. Il est dans la plage que le sceptique
recommande (12 à 17 séances, x1,1 à x1,3) et c'est celui qui s'éloigne le moins du réglage d'origine.

Ce que le candidat change sur 2013-2023 :

| Profil | Version | Rendement annuel | Creux maximal | Mois gagnants | Pire mois | Pire journée |
|---|---|---:|---:|---:|---:|---:|
| Prudent | version 1 | 9,4 % | 9,1 % | 64 % | -4,7 % | -2,1 % |
| Prudent | nouvelle zone | 12,9 % | 6,1 % | 68 % | -3,3 % | -2,1 % |
| Équilibré | version 1 | 19,2 % | 17,5 % | 64 % | -9,3 % | -4,1 % |
| Équilibré | nouvelle zone | 26,8 % | 12,0 % | 68 % | -6,4 % | -4,3 % |
| Dynamique | version 1 | 29,1 % | 25,2 % | 64 % | -13,6 % | -6,2 % |
| Dynamique | nouvelle zone | 41,7 % | 17,5 % | 68 % | -9,5 % | -6,4 % |
| Maximum | version 1 | 39,3 % | 32,3 % | 64 % | -17,8 % | -8,2 % |
| Maximum | nouvelle zone | 57,4 % | 22,7 % | 68 % | -12,5 % | -8,6 % |

Sharpe 1,35 → 1,70. 232 trades par an au lieu de 210, gain moyen par trade 5,8 points de base au lieu de 4,4.

Par année (profil Équilibré) :

| Année | Version 1 | Nouvelle zone |
|---|---:|---:|
| 2013 | -3,0 % | +2,6 % |
| 2014 | +26,2 % | +30,7 % |
| 2015 | +15,9 % | +37,8 % |
| 2016 | -0,8 % | +5,7 % |
| 2017 | +22,2 % | +36,4 % |
| 2018 | +52,7 % | +52,3 % |
| 2019 | 0,0 % | +2,4 % |
| 2020 | +23,4 % | +36,2 % |
| 2021 | +33,6 % | +52,2 % |
| 2022 | +20,6 % | +23,7 % |
| 2023 | +31,4 % | +27,9 % |

Meilleure 9 années sur 11. Moins bonne en 2018 et en 2023, les deux meilleures années de la version 1.

**Ce que le sceptique en dit** (relecture des réglages voisins 20 séances x1,0 et 14 séances x1,2). Verdict :
« faible, à la limite haute ».

- Ce qu'il n'a pas réussi à casser : résultats refaits au centième par un simulateur écrit à part ; aucun regard vers
  le futur (données coupées à 7 dates, trades antérieurs identiques) ; le gain vient du changement de point de départ
  et non d'une zone plus large ; une zone « miroir », décalée du mauvais côté de l'écart de la nuit, perd
  (-0,39 / -0,71) ; même sens sur le Dow Jones et le DAX.
- Ce qui reste fragile : 2020-2023 pris seul ne prouve rien (80 % des tirages) ; aucun gain sur 2022-2023 ; signe
  contraire sur le S&P 500 en 2020-2023 ; l'idée est née d'une statistique calculée sur les deux périodes, donc la
  validation n'est pas vierge.
- Sa conclusion : la preuve vient surtout de 2013-2021, et « si un seul réglage de cette famille va au test scellé
  2024-2026, c'est celui-ci ».

Je suis cet avis : 2013-2023 ne suffit pas à décider, et l'objection (« rien ne le confirme après 2021 ») est de
celles qu'une période de plus peut trancher. C'est le rôle du §7.

**Non retenu, bien que passant les portes :**

- **Réduire les ventes** (ventes à 0,65 ou à demi-taille ; pas de vente après une séance de baisse). Trois sceptiques
  sur trois : faible. Le gain est surtout un penchant acheteur pendant onze années de hausse. Les ventes sont ce qui
  fait gagner le robot quand le marché baisse (2018, 2022). Une période de plus, elle aussi haussière, ne lèverait pas
  cette objection : je ne dépense donc pas le second regard dessus.
- **Sorties toutes les 15 minutes** : ne résiste ni au spread triplé ni aux grilles décalées.
- **Volatilité exponentielle, taille selon le calme ou la volatilité du jour, grilles doubles, deux indices** :
  rejetées par le banc une fois posées sur la nouvelle zone.

## 7. Second regard sur 2024-2026 : déclaré avant d'être lancé

Écrit et poussé **avant** le lancement, dans le même commit que
[`tools/research/opr_second_look.py`](../../tools/research/opr_second_look.py) :

- **Configuration déclarée** : zone de bruit mesurée depuis la clôture de la veille, 14 séances, largeur x1,1 ; tout
  le reste identique à la version 1. Une seule configuration, aucun réglage choisi sur 2024-2026.
- **Règle** : sur 2024-2026, aux coûts de référence, profil Équilibré, la nouvelle zone est **confirmée** si son
  Sharpe n'est pas inférieur à celui de la version 1. Sinon elle est **refusée** et le robot garde la zone de la
  version 1. Les chiffres au spread triplé et la part des tirages gagnants sont donnés pour information.
- **Portée** : c'est un droit de veto, pas une preuve. Une idée sans effet réel passerait ce test une fois sur deux.
- **Engagement** : le résultat est écrit au §8 tel qu'il sort, quel qu'il soit. Commande :
  `python3 tools/research/opr_second_look.py --out results/opr/second_regard.md`.

Cette période avait déjà servi une fois, pour le test final de la version 1. Elle n'est donc plus vierge : c'est son
deuxième et dernier usage.

## 8. Résultat du second regard

Lancé une seule fois, après le commit de la déclaration. Sortie complète : [`second_regard.md`](second_regard.md).

| 2024-2026, profil Équilibré | Version 1 | Nouvelle zone (14 séances, x1,1) |
|---|---:|---:|
| Sharpe | 1,17 | 0,86 |
| Rendement annuel | 17,0 % | 12,9 % |
| Creux maximal | 16,4 % | 15,2 % |
| Sharpe avec spread triplé | 0,88 | 0,56 |
| Trades par an | 214 | 241 |
| Gain moyen par trade | 4,6 points de base | 2,9 points de base |

| Année | Version 1 | Nouvelle zone |
|---|---:|---:|
| 2024 | +32,1 % | +33,2 % |
| 2025 | +6,3 % | -0,7 % |
| 2026 | +13,4 % | +8,4 % |

Écart de Sharpe : -0,31 (-0,32 avec un spread triplé) ; la nouvelle zone ne fait mieux que dans 17 % des tirages.

**Verdict, selon la règle écrite d'avance : REFUSÉE. Le robot garde la zone de la version 1.**

Ce que cela veut dire :

- Le sceptique avait vu juste. Le gain mesuré sur 2013-2023 venait de 2013-2021 ; depuis 2022, la nouvelle zone prend
  plus de trades, et de moins bons.
- La boucle a fait son travail : sans ce garde-fou, le robot aurait été « amélioré » de +7 points par an sur le papier
  et aurait perdu 4 points par an sur les trois dernières années.
- Je n'essaie pas un autre réglage sur 2024-2026. Choisir un réglage en regardant cette période lui ôterait sa seule
  valeur : celle de n'avoir servi à rien choisir.
- La nouvelle zone n'est pas ajoutée au robot, même en option. Le code de recherche et ce journal permettent de la
  refaire.

Contrôle d'intégrité fait après coup, sans changer la configuration : aucune zone invalide, nombre de trades normal
dans les deux cas.

### Relectures rendues après la déclaration

Deux sceptiques (taille des positions, sorties) n'avaient pas rendu leur avis quand le second regard a été déclaré.
Leurs idées n'étaient pas dans la configuration déclarée.

| Idée (contre la version 1) | Gain mesuré | Avis | Raison principale |
|---|---:|---|---|
| Volatilité du jour par moyenne exponentielle (demi-vie 8 séances) au lieu de l'écart-type sur 14 jours | +0,12 / +0,13 | **Confirmée** | Significative sur chaque période prise seule, résiste à la correction pour les 41 essais de sa famille, même exposition moyenne. Réserves : effet nul sur les trois autres indices ; « attendre +0,03 à +0,06, pas +0,12 ». |
| Ventes à 0,65 de la taille | +0,07 / +0,22 | Faible | Non significative une fois comptés les essais ; rien sur 2013-2019 seul ; coûte quand les ventes paient (2018 : 36,0 % au lieu de 52,7 %). |
| Taille selon la volatilité déjà vue dans la séance | +0,06 / +0,28 | Faible | Rien sur 2013-2019 ; le gain de 2020-2023 tient à 2021 ; en partie une réduction déguisée des ventes. |
| Les trois ensemble | +0,19 / +0,63 | Confirmée à mise inchangée, pas comme moyen de gagner plus | L'ensemble réduit l'exposition d'un quart : il rapporte moins sur 2013-2019 (13,3 % contre 14,8 % par an) pour un creux plus faible. |
| Sortie des achats sur le prix moyen seul, contrôles toutes les 15 minutes | +0,12 / +0,25 | Faible | Voir §3. |
| La même, contrôles toutes les 30 minutes | +0,04 / +0,18 | Faible | Sur les 30 décalages horaires : +0,01 / +0,06. |

**La moyenne exponentielle est donc la seule idée des 618 fiches qu'un sceptique confirme. Je ne l'ajoute pas au robot :**

- son avis est arrivé après le second regard, et je me suis engagé au §7 à ne pas rouvrir 2024-2026. La nouvelle zone
  vient de montrer ce que vaut un gain qui n'a pas passé cette épreuve ;
- le gain attendu est petit : +0,03 à +0,06 de Sharpe, soit 3 à 5 % de rendement en plus à risque égal (17 % par an
  deviendraient 17,5 à 18 %) ;
- elle n'aide que sur le Nasdaq 100. Une meilleure mesure de la volatilité devrait aider partout.

C'est la première idée à essayer sur un compte de démonstration, à côté du robot actuel. Je peux l'ajouter en option
si vous voulez faire cet essai.

## 9. Limites

- **Beaucoup d'essais.** Sur 618 fiches, il est normal que certaines passent les portes par hasard. C'est pour cela
  que le candidat était le réglage du milieu et non le meilleur, et qu'il devait encore passer le second regard. Il ne
  l'a pas passé.
- **2024-2026 a servi deux fois.** Une idée nouvelle ne pourrait plus y être confirmée proprement. La seule preuve
  honnête qui reste est le temps : un compte de démonstration tenu plusieurs mois.
- **La preuve est surtout ancienne.** Le gain est net sur 2013-2021. Sur 2022-2023 il n'y en a pas : Sharpe 1,87 contre
  2,00 pour la version 1.
- **La grille de 10h00 a été chanceuse.** En moyenne sur dix grilles décalées, le Sharpe de la version 1 est de 0,95
  (2013-2019) et 1,54 (2020-2023), contre 1,06 et 1,86 à 10h00. Les tableaux de ce journal sont à 10h00 : il faut
  attendre moins en réel.
- **Un seul indice.** Sur le S&P 500 l'idée n'apporte rien en 2020-2023.
- **Aucune stratégie ne gagne tous les mois.** Avec la nouvelle zone, 68 % des mois sont gagnants sur 2013-2023, et le
  pire mois du profil Maximum est de -12,5 %.
- **Rendement et risque vont ensemble.** Passer d'un profil au suivant multiplie le gain et le creux dans la même
  proportion.
