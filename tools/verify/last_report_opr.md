# Vérification automatique de IABot_OPR (OPR dynamique sur indice US)
**38/38 scénarios réussis**

## ✅ 1. Référence US100 2021-2023 : horaires, une position à la fois, stop de protection, taille, rien la nuit
_679 trades, solde final 19973 USD, drawdown max 10.1 %_
- OK  nombre de trades suffisant (679)
- OK  chaque entrée a lieu sur un repère de 30 minutes, de 10h00 à 15h30 New York
- OK  jamais deux positions en même temps
- OK  aucune position gardée la nuit : tout est fermé au plus tard à 15h55 New York (max 15h55)
- OK  aucun trade le week-end
- OK  chaque position a un stop de protection dès l'ouverture
- OK  exposition jamais supérieure au maximum du profil (max x4.00 pour x4)
- OK  risque au stop de l'ordre de la volatilité visée (max 2.06 % pour 2 %)
- OK  exposition = volatilité visée / volatilité de l'indice (à l'arrondi du lot près)
- OK  distance du stop = 1 x volatilité journalière (médiane 0.999, de 0.957 à 1.029 selon l'écart à l'ouverture)
- OK  aucun échec d'ordre dans le journal

## ✅ 2. Fidélité au moteur de recherche : mêmes trades, à la minute et au prix près (OPR dynamique et classique)
- OK  OPR dynamique : 1962 trades identiques (99.70 % du moteur de recherche, 99.64 % de l'EA)
- OK  OPR classique : 9282 trades identiques (99.95 % du moteur de recherche, 99.95 % de l'EA)

## ✅ 3. Calendrier de Wall Street 2013-2023 : jours fériés, demi-séances, fermetures exceptionnelles
_calendrier de référence : exchange_calendars (XNYS)_
- OK  séances préparées par l'EA : 2667
- OK  aucune séance un jour férié ou un week-end (0 en trop)
- OK  demi-séances reconnues : 23 (référence : 23) 
- OK  demi-séances : positions fermées au plus tard à 12h55 New York (10 trades, max 12h55)
- OK  fermeture exceptionnelle du 5 décembre 2018 (deuil national) respectée

## ✅ 4. Calendrier et heure d'été sur 2024-2031 (cotations synthétiques) : séances exactes, ouverture à 09h30 New York
_calendrier de référence : exchange_calendars (XNYS)_
- OK  séances de l'EA = séances du NYSE (1967 jours ; écarts : [])
- OK  demi-séances identiques (20 ; écarts : [])
- OK  niveaux calculés à la première cotation de 09h30 New York, été comme hiver
- OK  entrées sur les repères de New York toute l'année (1597 trades)

## ✅ 5. Autres horloges de courtier (GMT+2 heure d'été européenne, GMT+0, GMT+9) : mêmes trades qu'avec New York + 7 h
- OK  GMT+2 / heure d'été européenne : 679/679 trades identiques en heure universelle (679 trades)
- OK  GMT+0 sans heure d'été : 654/654 trades identiques en heure universelle (677 trades) ; dans les deux semaines qui suivent le retour à l'heure d'hiver américaine, 23/25 trades identiques ou fermés plus tôt par prudence (cotations du jeu de données arrêtées 15 minutes après la clôture)
- OK  GMT+9 (séance à cheval sur minuit) : 654/654 trades identiques en heure universelle (677 trades) ; dans les deux semaines qui suivent le retour à l'heure d'hiver américaine, 23/25 trades identiques ou fermés plus tôt par prudence (cotations du jeu de données arrêtées 15 minutes après la clôture)
- OK  GMT+9 avec 1 trade max par jour et perte journalière max : 444/446 trades identiques hors des deux semaines de novembre (462 trades)
- OK  limite de perte déclenchée les mêmes jours (335 fois contre 339 ; l'écart vient des fermetures avancées de novembre)

## ✅ 6. Compte réel ou démo simulé : détection automatique du décalage GMT du serveur
- OK  mêmes trades qu'en mode testeur (679 trades)
- OK  décalage GMT mesuré et journalisé
- OK  un réglage manuel erroné est ignoré quand la détection automatique est active

## ✅ 7. Compte netting : comportement identique
- OK  mêmes trades qu'en hedging (204)
- OK  mode netting détecté

## ✅ 8. Requotes fréquents (30 %) : nouvelles tentatives, stop toujours posé
- OK  requotes simulés (168)
- OK  trades quasi identiques (204 contre 204)
- OK  stop toujours posé malgré les requotes
- OK  aucune position gardée la nuit

## ✅ 9. Courtier qui ignore le stop à l'ouverture : l'EA le pose immédiatement
- OK  stop posé après ouverture sur chaque trade (204/204)
- OK  toutes les positions finissent protégées

## ✅ 10. Courtier qui refuse le stop : fermeture de sécurité immédiate (jamais de position sans stop)
- OK  fermeture de sécurité déclenchée à chaque fois (147 fois pour 147 trades)
- OK  chaque position non protégée est fermée dans la même seconde
- OK  plus aucune entrée le jour même après un refus

## ✅ 11. Stops level élevé et modes de remplissage FOK / IOC / RETURN : aucune requête invalide
- OK  le robot trade toujours (204)
- OK  aucun rejet 'invalid stops' ni 'frozen'
- OK  mode de remplissage FOK : mêmes trades (204)
- OK  mode de remplissage IOC : mêmes trades (204)
- OK  mode de remplissage RETURN : mêmes trades (204)

## ✅ 12. Limite de perte journalière : plus de trade le jour même ; coupe-circuit drawdown : arrêt, puis réarmement
- OK  limite journalière déclenchée (126 jour(s))
- OK  position fermée au déclenchement, aucun nouveau trade le jour même
- OK  coupe-circuit drawdown déclenché
- OK  position fermée à l'arrêt et plus aucun trade ensuite (1 trade(s) avant l'arrêt)
- OK  l'arrêt survit au redémarrage du terminal (aucun trade ensuite)
- OK  reprise après 'Réarmer le robot' (68 trades)

## ✅ 13. Petits capitaux : jamais d'exposition au-delà du maximum ; capital insuffisant = aucun trade
- OK  300 USD : 204 trades, exposition max x3.71 (<= x4)
- OK  25 USD : le lot minimum dépasserait l'exposition maximale, aucun trade
- OK  500 USD, lot minimum 0,1 : 163 trades, exposition jamais au-delà de 1,5 fois la cible (max x2.57), 163 signaux refusés avec le capital nécessaire indiqué
- OK  2 000 USD, lot minimum 0,1 : exposition prise égale à 1.02 fois la cible du jour en moyenne (entre 0.80 et 1.20), aucun signal refusé

## ✅ 14. Profils de risque : exposition proportionnelle (1 % / 2 % / 3 % / 4 % par jour), plafonds respectés
- OK  Prudent : exposition médiane x0.95, max x2.00 (plafond x2)
- OK  Équilibré : exposition médiane x1.90, max x3.99 (plafond x4)
- OK  Dynamique : exposition médiane x2.85, max x6.00 (plafond x6)
- OK  Maximum : exposition médiane x3.80, max x8.00 (plafond x8)
- OK  exposition proportionnelle au profil
- OK  réglage personnalisé : exposition plafonnée à x1 (max x1.00)

## ✅ 15. Options de la stratégie : sens unique, trades max par jour, dernière entrée, sorties, lot fixe
- OK  achats uniquement (116)
- OK  ventes uniquement (88)
- OK  un trade par jour au maximum (147 trades)
- OK  pas d'entrée dans les 2 dernières heures
- OK  sortie 'aucune' : positions gardées jusqu'à la fin de séance (ou stop)
- OK  lot fixe respecté
- OK  stop désactivable (avertissement journalisé)
- OK  OPR classique : range 09h30-09h45 calculé chaque jour (249), entrées à partir de 09h45 (1020 trades)

## ✅ 16. Jours fermés ajoutés par l'utilisateur
- OK  aucun trade les jours ajoutés (2023.01.31;2023.04.24)
- OK  dates illisibles signalées et ignorées

## ✅ 17. Algo Trading désactivé : aucun ordre, raison journalisée
- OK  aucun ordre envoyé
- OK  raison écrite dans le journal

## ✅ 18. Paramètres invalides : initialisation refusée
- OK  INIT_PARAMETERS_INCORRECT renvoyé pour 8 réglages incohérents

## ✅ 19. Redémarrage du terminal en pleine position : reprise exacte (niveaux recalculés, position gérée)
- OK  une position ouverte au moment de l'arrêt
- OK  mêmes trades après le redémarrage que sans interruption (125 trades)
- OK  solde final identique (12882.60 contre 12882.60)

## ✅ 20. Spread anormal : signal mis en attente puis abandonné, aucun ordre au-delà du spread maximum
- OK  aucun trade avec un spread 12 fois plus large (823 signaux bloqués)
- OK  filtre désactivable (204 trades)

## ✅ 21. Autres indices (US500, US30) : le robot fonctionne sans réglage propre au symbole
- OK  US500 : 220 trades, exposition max x4.00, aucun échec d'ordre
- OK  US30 : 233 trades, exposition max x4.00, aucun échec d'ordre

## ✅ 22. Dépôts et retraits (compte simulé) : ni gain ni perte pour les protections
- OK  retrait de 3 000 USD en pleine position : mêmes trades (204), aucune pause ni arrêt
- OK  dépôt de 5 000 USD en pleine position : mêmes trades (204), aucune pause ni arrêt
- OK  retrait visible dans l'historique avec 30 s de retard : mêmes trades (204), aucune pause ni arrêt
- OK  retrait pendant que le terminal est éteint (position ouverte) : reprise sans pause ni arrêt
- OK  dépôt fait le week-end avant le premier démarrage : mêmes trades qu'un compte ouvert avec ce capital (65)
- OK  retrait exécuté dans la seconde même d'un nouveau sommet du capital (2023.01.06 22:04:30) : retranché du sommet, aucun arrêt
- OK  limite journalière de 1,5 % déclenchée 39 fois sans dépôt
- OK  dépôt de 5 000 USD le matin du 2023.01.27 : la limite journalière se déclenche quand même, à la même minute (17:53)

## ✅ 23. Réarmement à usage unique : un paramètre laissé sur true ne réarme pas le robot une seconde fois
- OK  premier arrêt drawdown
- OK  réarmé une fois : le robot reprend (68 entrées)
- OK  second arrêt drawdown après la reprise
- OK  paramètre resté sur true au redémarrage : le second arrêt tient (aucune entrée)
- OK  paramètre remis sur false : toujours à l'arrêt
- OK  puis de nouveau sur true : réarmé (24 entrées)

## ✅ 24. Pannes d'exécution : réponse du serveur perdue, position visible en retard, clôture perdue
- OK  une réponse d'ouverture sur trois perdue (ordre exécuté quand même) : mêmes trades (204), aucune position en double
- OK  positions visibles avec 3 cotations de retard : mêmes trades (204), aucune position en double
- OK  une réponse de clôture sur deux perdue : mêmes trades (204), aucune position en double
- OK  prix d'exécution absent de la réponse : mêmes trades (204), aucune position en double
- OK  février 2021, positions visibles avec 3 cotations de retard : les 22 clôtures du robot sont journalisées « clôture du robot confirmée », seuls les 2 stops touchés sont dits « hors décision »
- OK  février 2021, une réponse de clôture sur deux perdue (ordre exécuté), liste en retard d'une cotation : les 22 clôtures du robot sont journalisées « clôture du robot confirmée », seuls les 2 stops touchés sont dits « hors décision »
- OK  ordre jamais renvoyé après une réponse perdue (journal)

## ✅ 25. Fermeture de fin de séance empêchée : Algo Trading coupé, puis coupure des cotations
- OK  Algo Trading coupé à l'heure de la fermeture : alerte après une minute d'échecs
- OK  position fermée dès que le trading est rétabli (23:10)
- OK  cotations coupées avant la fermeture : alerte donnée par le minuteur 2 minutes après l'heure de fermeture, sans attendre une cotation
- OK  même coupure, ordinateur en avance de 15 minutes : alerte à la même heure
- OK  même coupure, ordinateur en retard de 15 minutes : alerte à la même heure
- OK  au retour des cotations, la position de la veille est fermée aussitôt

## ✅ 26. Horloge du serveur (compte simulé) : panne passagère sans effet, heure non confirmée = aucun trade
- OK  contrôle de l'heure écrit dans le journal : ordinateur à l'heure de Paris, son horloge doit afficher 15h30 à l'ouverture
- OK  VPS réglé sur l'heure universelle : mêmes trades, le contrôle annonce 14h30 à son horloge (pas de fausse erreur)
- OK  fuseau horaire de Windows faux (horloge à l'heure de Paris) : le contrôle annonce 23h30, l'utilisateur voit l'erreur
- OK  semaines où les États-Unis changent d'heure avant l'Europe : le contrôle annonce 14h30 à Paris
- OK  décalage GMT réglé à la main et faux d'une heure : le contrôle annonce 17h30 à l'heure du serveur (qui affichera 16h30) et renvoie au réglage, pas à Windows
- OK  décalage GMT réglé à la main et juste, fuseau horaire de Windows faux : le contrôle annonce 16h30 à l'heure du serveur (pas de fausse erreur)
- OK  heure du terminal fausse pendant 10 minutes après la connexion : mêmes trades (204), aucune fausse alerte de fin de séance
- OK  première cotation vieille d'une heure : mêmes trades (204), aucune fausse alerte de fin de séance
- OK  ordinateur en avance de 3 minutes : mêmes trades (204), aucune fausse alerte de fin de séance
- OK  ordinateur en avance de 15 minutes : mêmes trades (204), aucune fausse alerte de fin de séance
- OK  ordinateur en retard de 15 minutes : mêmes trades (204), aucune fausse alerte de fin de séance
- OK  heure du terminal fausse d'une heure en permanence : aucun ordre, alerte « heure du serveur non confirmée »
- OK  ordinateur en avance de 25 minutes : aucun ordre, alerte « heure du serveur non confirmée »

## ✅ 27. Testeur : modélisation « Prix d'ouverture uniquement » refusée clairement, horloge utilisée journalisée
- OK  prix d'ouverture uniquement : aucun trade, le journal dit quelle modélisation choisir
- OK  l'horloge utilisée par le testeur est écrite au début du journal

## ✅ 28. Redémarrage avec une horloge d'ordinateur fausse : la position en cours reste surveillée
- OK  décalage GMT confirmé du serveur mémorisé d'un lancement à l'autre (GMT+2 en hiver, règle américaine)
- OK  redémarrage en pleine position, ordinateur en avance de 25 minutes : position fermée à l'heure normale (06/01 22:55)
- OK  aucune nouvelle entrée tant que l'heure du serveur n'est pas confirmée, aucune fausse alerte
- OK  heure du serveur jamais confirmée et position ouverte : alerte « elle n'est PAS surveillée »

## ✅ 29. Règle d'heure d'été du serveur mal réglée : alerte même si le terminal est relancé chaque week-end ; réglage manuel : contrôle redemandé
- OK  terminal éteint les week-ends des 11 et 25 mars, règle américaine (correction désactivée) sur un serveur à l'heure d'été européenne : alerte « le décalage GMT d'hiver du serveur a changé » aux deux changements d'heure de mars (2)
- OK  terminal éteint les week-ends des 11 et 25 mars, règle européenne (le bon réglage) : aucune alerte (0)
- OK  robot laissé en marche, règle américaine, correction désactivée : après chacune des 2 alertes, la ligne de contrôle de l'heure est réécrite et l'alerte demande de refaire le contrôle
- OK  réglage manuel, règle américaine, correction désactivée : la ligne du 13 mars annonce 16h30 au serveur, qui affiche 15h30 (l'erreur se voit) ; contrôle redemandé par une alerte les 13 et 27 mars
- OK  réglage manuel, règle européenne (le bon réglage) : la ligne du 13 mars annonce 15h30, mêmes trades qu'en détection automatique ; contrôle redemandé par une alerte les 13 et 27 mars
- OK  réglage manuel, terminal éteint le week-end du 11 mars : l'alerte de contrôle vient au lancement suivant (dernière heure annoncée mémorisée) ; premier lancement : ligne écrite sans alerte
- OK  réglage manuel, terminal éteint du 28 octobre au 5 novembre (les deux changements d'heure de l'automne) : la ligne annonce les mêmes heures qu'avant l'arrêt, l'alerte de contrôle vient quand même au lancement suivant ; terminal laissé en marche : alertes les 30 octobre et 6 novembre seulement

## ✅ 30. Compte netting : liste des positions en retard, réponse de clôture perdue - jamais de position inverse
- OK  position clôturée encore listée pendant 3 cotations : mêmes trades (48), aucune position inverse
- OK  une réponse de clôture sur cinq perdue (ordre exécuté), liste en retard d'une cotation : mêmes trades (48), aucune position inverse
- OK  même panne, cotation arrivée pendant l'envoi de l'ordre : mêmes trades (48), aucune position inverse
- OK  une réponse sur deux perdue, liste en retard de 3 cotations : mêmes trades (48), aucune position inverse
- OK  mêmes pannes sur un serveur netting qui refuse un numéro de position périmé : mêmes trades
- OK  ces 5 exécutions, aucun stop touché : les 240 clôtures sont journalisées « clôture du robot confirmée », aucune « hors décision (stop de protection ou intervention manuelle) », même après une réponse perdue
- OK  un ordre de clôture sur deux réellement perdu : renvoyé à la cotation suivante (retard maximal 30 s), aucune position gardée
- OK  un ordre de clôture sur trois accepté (réponse DONE sans transaction) puis jamais exécuté : renvoyé à la cotation suivante (retard maximal 30 s), aucune position gardée
- OK  un ordre de clôture sur trois exécuté 3 cotations plus tard (ordre encore actif chez le courtier) : aucun second ordre, aucune position inverse (retard maximal 60 s)
- OK  février 2021, chaque ordre de clôture exécuté 2 cotations après son acceptation : après « exécution à confirmer » (22), le journal écrit « clôture du robot confirmée » (22) ; seuls les 2 stops touchés sont dits « hors décision »
- OK  février 2021, une réponse de clôture sur deux perdue (11), ordre exécuté : les 22 clôtures du robot sont journalisées « clôture du robot confirmée », seuls les 2 stops touchés sont dits « hors décision »

## ✅ 31. Symbole du graphique ou numéro magique changé en cours de position : alerte immédiate
- OK  autre symbole glissé sur le graphique : alerte « il ne les surveille plus »
- OK  numéro magique modifié dans les paramètres : même alerte
- OK  symbole d'origine remis 10 minutes plus tard : la position est retrouvée et suivie normalement (mêmes trades)
- OK  aller-retour entre deux symboles avec une entrée prise entre-temps (1) : chaque position laissée derrière est signalée
- OK  unité de temps du graphique changée en cours de position : aucune alerte, mêmes trades
- OK  autre paramètre modifié en cours de position : aucune alerte, mêmes trades
- OK  paramètres refusés en cours de position : l'alerte précise que la position n'est plus surveillée

## ✅ 32. Compte identifié après le démarrage du robot (terminal pas encore connecté) : arrêt drawdown conservé
- OK  arrêt drawdown atteint, puis terminal fermé
- OK  numéro de compte inconnu pendant le démarrage : les protections sont relues à la première cotation, le robot reste à l'arrêt
- OK  même démarrage sans arrêt mémorisé : le robot trade normalement (21 entrées)

## ✅ 33. Dépôt fait pendant l'arrêt du robot, visible dans le solde avant l'historique : compté une seule fois
- OK  premier démarrage un week-end, dépôt de 10 000 USD du samedi absent de l'historique au démarrage du robot (présent dès la première cotation du lundi) : ni arrêt drawdown ni pause « perte journalière », mêmes 3 trades que sans retard (drawdown affiché 1.39 %)
- OK  premier démarrage un week-end, dépôt de 10 000 USD du samedi absent de l'historique au démarrage du robot puis pendant 2 cotations du lundi : ni arrêt drawdown ni pause « perte journalière », mêmes 3 trades que sans retard (drawdown affiché 1.39 %)
- OK  redémarrage, dépôt de 12 000 USD absent de l'historique au démarrage du robot puis à la cotation suivante : compté une fois, ni arrêt ni pause (drawdown affiché 1.39 %)
- OK  compte en drawdown renfloué de 4 000 USD pendant l'arrêt : sommet décalé de 13 000 à 17000, la perte en cours reste comptée

## ✅ 34. Terminal connecté à un autre compte en cours de position : alerte dès que le robot repart
- OK  autre compte ouvert dans le terminal pendant qu'une position est ouverte : alerte « elle n'est plus surveillée »
- OK  retour sur le premier compte 10 minutes plus tard : la position est retrouvée et suivie normalement (mêmes trades)
- OK  simple reconnexion au même compte en cours de position : aucune alerte, mêmes trades
- OK  changement de compte sans position ouverte : aucune alerte
- OK  le compte qui porte la position est mémorisé dans le terminal (variable commune à tous les comptes)

## ✅ 35. Exécution instrumentée (AddressSanitizer + UBSan + division par zéro) : 2013-2023, deux modes, incidents
- OK  san_dyn : aucune erreur mémoire / UB / division par zéro / NaN (2112 trades)
- OK  san_classic : aucune erreur mémoire / UB / division par zéro / NaN (1114 trades)
- OK  san_live_requote : aucune erreur mémoire / UB / division par zéro / NaN (204 trades)
- OK  san_reject : aucune erreur mémoire / UB / division par zéro / NaN (147 trades)
- OK  san_tiny : aucune erreur mémoire / UB / division par zéro / NaN (0 trades)
- OK  san_faults : aucune erreur mémoire / UB / division par zéro / NaN (204 trades)
- OK  san_clock : aucune erreur mémoire / UB / division par zéro / NaN (204 trades)
- OK  san_netting : aucune erreur mémoire / UB / division par zéro / NaN (48 trades)
- OK  san_reinit : aucune erreur mémoire / UB / division par zéro / NaN (11 trades)
- OK  san_ack : aucune erreur mémoire / UB / division par zéro / NaN (48 trades)
- OK  san_account : aucune erreur mémoire / UB / division par zéro / NaN (11 trades)

## ✅ 36. Courtier qui s'arrête avant la clôture de Wall Street (le vendredi) : aucune position gardée le week-end
- OK  courtier qui cote jusqu'à la clôture : fermeture à 15h55 New York comme avant, aucune ligne dans le journal
- OK  cotations arrêtées le vendredi à 22h55 (horaires annoncés) : tout est fermé à 22h50, rien n'est gardé le week-end (203 trades)
- OK  du mardi au jeudi, les trades sont exactement ceux du cas normal (118 trades ; le lundi part de la dernière cotation du vendredi)
- OK  horaires non annoncés : l'arrêt est lu dans les cotations des dernières semaines, mêmes trades
- OK  négociation fermée le vendredi à 22h40 : tout est fermé à 22h35, aucun ordre refusé pour marché fermé (204 trades)
- OK  du lundi au jeudi, les trades sont exactement ceux du cas normal
- OK  négociation fermée le vendredi à 22h36 : aucune entrée au repère de 22h30, qui serait refermée une minute plus tard (138 trades du vendredi sur 3 ans)
- OK  négociation fermée le vendredi à 22h00 et « pas d'entrée dans les 60 dernières minutes » : dernière entrée du vendredi à 13h30 New York, une heure avant les autres jours
- OK  serveur à heure d'été européenne, printemps 2020 (trois semaines d'écart entre les changements d'heure) : la fermeture n'est jamais avancée, 78/78 trades identiques à ceux du serveur de référence en heure universelle
- OK  même serveur, arrêt nouveau du vendredi à 15h55 New York apparu pendant la période d'écart de mars 2022 : appris en trois vendredis, fermeture avancée chaque vendredi du 8 avril à fin juin (11 séances), plus aucune position gardée le week-end
- OK  serveur sans heure d'été, novembre 2022 : fermeture avancée par prudence pendant les deux semaines qui suivent le changement d'heure américain (10 séances), jamais avant ni après, annoncée chaque fois comme une précaution, aucune position gardée la nuit

## ✅ 37. Testeur avec un mauvais réglage de l'heure d'été du serveur : la règle est corrigée d'après les cotations
- OK  bon réglage (2021-2023) : la règle n'est jamais changée, aucun avertissement d'horloge
- OK  serveur à heure d'été européenne, réglage par défaut : règle corrigée dès la première cotation, 204 trades identiques au bon réglage
- OK  serveur à heure d'été européenne, correction désactivée : le réglage est appliqué tel quel (20 trades décalés)
- OK  serveur à heure d'été aucune, réglage par défaut : règle corrigée dès la première cotation, 203 trades identiques au bon réglage
- OK  serveur à heure d'été aucune, correction désactivée : le réglage est appliqué tel quel (134 trades décalés)
- OK  historique trop court pour trancher au départ : règle corrigée le 18 mars 2021, 4e séance de la période d'écart (1 trades décalés sur 219)
- OK  compte sur un serveur à heure d'été européenne, réglage par défaut : règle corrigée, 204 trades identiques, pas de fausse alerte au changement d'heure
- OK  même compte en réglage manuel : règle corrigée d'après les cotations, 204 trades identiques au bon réglage
- OK  réglage manuel, terminal relancé sans les semaines d'écart dans l'historique : règle européenne reprise au démarrage, 14 trades de la semaine d'écart d'octobre identiques au bon réglage
- OK  même relance avec le contrôle désactivé : la règle mémorisée n'est pas reprise, le réglage s'applique tel quel (16h30 annoncé le 30 octobre, 15h30 avec la règle reprise)

## ✅ 38. Contrôle de l'heure d'été d'après les cotations : cotations incomplètes, flux arrêté tôt, courtier qui cote après la clôture, décalage GMT faux
- OK  serveur sans heure d'été bien réglé, cotations incomplètes d'octobre 2013 : la règle n'est jamais changée (75 trades identiques avec et sans le contrôle)
- OK  même serveur, réglage par défaut, une séance récente sans cotations dans sa première heure (17 octobre 2013) : règle corrigée dès la première cotation, 63 trades identiques au bon réglage
- OK  bon réglage, cotations arrêtées à 15h00 New York quatre jours de suite (novembre 2015) : ni changement de règle ni avertissement d'horloge
- OK  serveur à heure d'été européenne, flux coté jusqu'à 17h00 New York (mars 2015) : règle corrigée dès la première cotation, 54 trades identiques au bon réglage
- OK  décalage GMT du serveur réglé une heure trop à l'est : avertissement « Wall Street ouvre une heure plus tôt » dès les premiers jours, aucune règle d'heure d'été adoptée à la place
- OK  décalage GMT du serveur réglé une heure trop à l'ouest : avertissement « Wall Street ouvre une heure plus tard » dès les premiers jours, aucune règle d'heure d'été adoptée à la place
- OK  paramètres modifiés en cours de mois sans corriger le décalage : l'avertissement d'horloge est redonné aussitôt
- OK  compte, fuseau horaire de l'ordinateur faux d'une heure (-1) sur toute l'année 2022 : aucune règle adoptée, aucune alerte « le décalage a changé », alerte « Wall Street ouvre une heure plus tôt » chaque mois (12), 221 trades identiques avec et sans le contrôle
- OK  compte, fuseau horaire de l'ordinateur faux d'une heure (1) sur toute l'année 2022 : aucune règle adoptée, aucune alerte « le décalage a changé », alerte « Wall Street ouvre une heure plus tard » chaque mois (12), 249 trades identiques avec et sans le contrôle

