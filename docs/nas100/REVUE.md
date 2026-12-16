# Revue indépendante — robot Nasdaq 100

Ce document dit **ce qui a été relu, par qui, avec quel résultat, et ce qui ne l'a pas été**. Il complète le journal
des essais (`JOURNAL_ESSAIS.md`), qui reste la référence pour les chiffres.

## 1. Vue d'ensemble

| Objet relu | Relecteur | État | Résultat |
|---|---|---|---|
| Recherche documentaire, affirmations sur les stratégies (axes A1, A2, B) | agent de vérification, sans accès aux conclusions du projet | terminé | 45 affirmations : 12 confirmées, 33 partiellement confirmées, 0 réfutée ; corrections reportées dans le rapport de recherche |
| Recherche documentaire, affirmations sur MetaTrader 5 et sur les courtiers (axes D, E) | — | **non fait** (coupure) | Ces sections reposent sur la lecture d'un seul agent |
| Statistiques et protocole du test final | relecteur statisticien | terminé | Aucun constat bloquant ; 4 majeurs, 9 mineurs, 8 informations ; 16 recommandations, toutes appliquées |
| Moteur de recherche : réécriture indépendante | relecteur, d'après la spécification seule | calculs terminés, rapport interrompu ; rejoué par l'auteur | 146 309 trades des deux côtés, 0 trade d'un seul côté |
| Moteur de recherche : fuites du futur | relecteur | 22 scripts écrits, rapport interrompu ; rejoués par l'auteur | Aucune fuite ; deux dépendances au futur sans effet, décrites au § 4 |
| Robot MQL5 : logique en conditions réelles et conformité au langage | deux relecteurs puis un vérificateur | terminé | 1 constat bloquant, 2 majeurs, 10 mineurs ; tous corrigés sauf les points de spécification et de documentation (§ 5) |
| Corrections du robot (contre-revue) | deux nouveaux relecteurs (conformité MQL5 ; attaques dans un émulateur à pannes), puis un vérificateur par relecteur | terminé | 12 constats : 3 majeurs, 8 mineurs, 1 information ; tous corrigés sauf trois trous du journal d'exécution dans des cas très rares (§ 5) ; testeur inchangé |
| Documents de clôture (rapport final, validation, guide, journal § 5, README, ENVIRONNEMENT, SPEC, revue, en-tête du robot, outils de réglages) | cinq tours de deux vérificateurs : chiffres recalculés depuis les fichiers de résultats ; conformité au protocole et au code ; aux tours 4 et 5, deux contradicteurs ont en plus tenté de réfuter chaque constat | terminé | Tour 1 : 36 constats, 27 distincts : 7 erreurs (chiffre de la réécriture du moteur, conclusion du § 4.5 citée inexactement, usage en démonstration après un ÉCHEC, dépôt du testeur, fourchette du Sharpe dégonflé, usage de la période de décision, effet de la décision anticipée), 15 imprécisions, 5 suggestions. Tour 2, sur les corrections : 21 constats, 17 distincts : 3 erreurs (porte de la statistique t comptée à tort parmi celles qui tombaient sans 2021, alors que t = 2,02 sans 2021 ; deux passages du guide contraires au code : lignes de journal jamais écrites au testeur, message cité avec un faux préfixe), 11 imprécisions, 3 suggestions. Tour 3 : 25 constats, 21 distincts : 1 erreur (le guide disait qu'une position dont la clôture échoue garde son stop, ce qui est faux quand la clôture a été demandée faute de stop), 11 imprécisions, 9 suggestions ; l'équivalence 2019-2025 est désormais refaite par un script qui en garde les résultats (`tools/nas100/equivalence_emu.py`). Tour 4 : 14 constats, 13 distincts (CP5 et conf4-04 visent le même commentaire d'ENVIRONNEMENT.md), tous confirmés par les contradicteurs, qui en ont ramené un d'imprécision à suggestion : aucune erreur, 2 imprécisions (le guide disait la position fermée quand le robot n'a fait qu'en demander la fermeture, qui peut échouer ; le rejeu conseillé au § 7 omettait le glissement du modèle), 11 suggestions, dont la fin d'une correction du tour 3 restée partielle (l'outil de re-sélection annonçait encore une prochaine re-sélection). Tour 5, ciblé sur les corrections du tour 4 : 12 constats, 11 distincts (ch5-06 et T5-CONF-06 visent les mêmes fichiers) ; les contradicteurs en ont confirmé 10 et réfuté 2 (T5-CONF-04 ; T5-CONF-06, jugé hors du périmètre du tour, est traité avec ch5-06) : 1 erreur antérieure au diff (onze anciens scripts de recherche d'un projet précédent, dans `tools/research/`, contenaient le chemin absolu du dépôt sur la machine ; ils prennent désormais le dossier du script), 1 imprécision (le rejeu du § 7 du guide taisait les commissions, qui peuvent en inverser le sens), 8 suggestions. Deux sorties brutes, publiées telles que produites, gardent ce chemin absolu : `reports/nas100/holdout_console.txt` (l. 36, sortie console du test final) et `research/nas100/brut/research_F-current-context.json` (l. 798). Tous corrigés ; aucun chiffre du test final n'a changé. Sorties : `reports/nas100/relecture_cloture_tour1.txt`, `relecture_cloture_tour2.txt`, `relecture_cloture_tour3.txt`, `relecture_cloture_tour4.txt`, `relecture_cloture_tour5.txt` |
| Compilation dans MetaEditor, essai sur un compte de démonstration | — | **non fait** (impossible depuis cet environnement) | Essai en démonstration exclu depuis l'échec du test final (ne pas utiliser le robot, ni en réel ni en démonstration) ; la compilation dans MetaEditor reste à faire pour qui veut l'étudier dans le testeur (guide d'installation) |

**Limite à connaître.** Les relectures ont été lancées trois fois ; une limite d'utilisation de la session a coupé
les relecteurs en cours de travail à chaque fois. La revue statistique et la vérification de la recherche se sont
terminées normalement. Pour le moteur de recherche, les relecteurs avaient écrit leurs scripts et fait leurs calculs
mais n'avaient pas rendu leur rapport : **l'auteur du projet a rejoué lui-même leurs scripts** et a relevé les
résultats. C'est un contrôle réel (les scripts ont été écrits par d'autres, sans consigne sur le résultat attendu),
mais ce n'est pas une conclusion indépendante. Les scripts sont dans `tools/nas100/verif/` pour être rejoués.

## 2. Vérification de la recherche documentaire

Détail : `research/nas100/RAPPORT_RECHERCHE.md` § 5 et `research/nas100/brut/verify_strategy-claims.json`.

- Presque tous les chiffres cités ont été retrouvés dans leur source ; les faiblesses étaient dans la formulation
  autour des chiffres.
- Corrections qui comptent pour le projet : (a) les articles sur l'élan de fin de séance testent bien des résultats
  après coûts, contrairement à ce qu'un agent avait écrit ; (b) « la cassure de la plage d'ouverture ne se distingue
  pas d'un sens tiré au hasard » ne vaut que pour deux des tests lus ; (c) la durée nécessaire pour juger une
  stratégie de ce type est plus longue que les « deux ans » annoncés (puissance de 38 % à deux ans) ; (d) le
  caractère « spécifique au Nasdaq » et « favorable à la volatilité » de la règle de bande de bruit était
  sur-généralisé : la règle a été construite et répliquée sur des instruments du S&P 500.
- Quatre références étaient mal identifiées (un article cité soutenait en réalité la thèse inverse) ; plusieurs
  chiffres n'ont pas pu être vérifiés faute d'accès au document. Ils sont listés dans le rapport de recherche.
- **Non fait** : la même vérification pour MetaTrader 5 et pour les courtiers. Ce qui compte pour le robot a été soit
  testé dans l'émulateur (modes de remplissage, distances minimales, compte à position unique ou non), soit laissé
  en paramètre à contrôler par l'utilisateur sur son propre courtier (écart, heures, taille du contrat).

## 3. Revue statistique et protocole du test final

Le relecteur a d'abord **reproduit les rapports publiés** depuis une copie de travail : marche avant (fichier des
trades identique octet pour octet), robustesse, validation, rejeu sur ticks. Il a recalculé le Sharpe dégonflé (DSR)
par une formule indépendante : 0,585 avec les 406 essais comptés, 0,742 en comptant 102 familles — dans tous les cas
sous le seuil de 0,95. **Aucun constat bloquant** : rien ne fausse les résultats de recherche.

| N° | Gravité | Constat | Suite donnée |
|---|---|---|---|
| C01 | majeur | Le verrou de la période de réserve ne protégeait que `holdout.py` ; trois autres chemins pouvaient la lire | Verrou placé dans `nasdata.load_bars` (témoin d'ouverture exigé) ; fichier de l'émulateur coupé au 30/06/2025 (`USTEC_MT5.csv`), le fichier complet étant à part |
| C02 | majeur | Les données du test n'étaient figées par aucune empreinte | `holdout.py --figer` écrit les empreintes SHA-256 (`tools/nas100/entrees_figees.json`) ; le test réel refuse de partir si un fichier a changé |
| C03 | majeur | La conclusion annoncée en cas de réussite était plus permissive que les règles du projet | Journal § 4.5 : verdict **NON VALIDÉ** et argent réel déconseillé dans les trois issues ; une réussite n'autorise qu'un essai à blanc en démonstration |
| C04 | majeur | Le pré-enregistrement laissait des choix libres (fin du test, première fenêtre, mesure) | Commande unique sans argument, réglages de la première fenêtre écrits d'avance et contrôlés par le script, une seule mesure principale |
| C05 | mineur | Rejeu sur ticks de la réserve : délais, période et fichiers non fixés | Commande exacte au journal § 4.4 ; `tick_replay.py` refuse d'écraser un fichier publié |
| C06 | mineur | Le tableau de puissance ne correspondait pas exactement à l'issue RÉUSSI | Recalculé avec les deux critères (facteur de profit et repli) ; lecture graduée d'une réussite |
| C07 | mineur | Le garde-fou git passait en silence si git échouait et ne vérifiait pas la publication | Toute erreur git arrête le script ; le commit doit être présent sur le dépôt distant |
| C08 | mineur | Transparence incomplète sur ce qui est déjà connu de la réserve | Journal § 3.8 réécrit : chronologie, chiffres connus, statistiques descriptives calculées par erreur sur 2026, pronostic de l'auteur |
| C09 | mineur | « Regardée trois fois » sous-estimait l'usage de la période de décision | Liste complète des usages au journal § 3.7 |
| C10 | mineur | Les portes facteur de profit, t et efficacité tiennent à deux années | Tableau « une année retirée » au journal § 3.7 (sans 2021 : facteur de profit 1,245, t 2,02, efficacité 0,40 ; sans 2024 : efficacité 0,495, arrondie à 0,50 dans ce tableau) |
| C11 | mineur | DSR : formule juste, entrées hétérogènes | Fourchette 0,58 à 0,94 selon la lecture, publiée ; la porte reste non franchie |
| C12 | mineur | « Le résultat ne dépend plus du délai » : vrai seulement si l'ordre part avant l'heure pile | Texte corrigé (journal § 3.5, SPEC) ; le robot mesure désormais l'instant d'exécution par rapport à l'heure pile (colonne `ecart_heure_pile_s`) |
| C13 | mineur | Les réglages livrés expirent le 31/12/2026 et la suite n'était pas écrite | Règle de re-sélection semestrielle écrite (journal § 4.6) et outillée (`reselect.py`) |
| C14 à C21 | information | Portée réelle du test, t non faussé par l'autocorrélation, test de permutation correct, pas de fuite dans le rejeu sur ticks, vocabulaire | Reportés au journal ; « prix vendeur » corrigé en « cours acheteur » |

## 4. Contrôles du moteur de recherche

Trois contrôles indépendants, rejouables (`tools/nas100/verif/README.md`) :

1. **Réécriture indépendante.** La règle réécrite en Python pur d'après `SPEC.md` seulement, comparée au moteur sur
   les 108 combinaisons de la grille, de 2011-01 à 2025-06 : 146 309 trades des deux côtés, 146 221 identiques,
   aucun trade présent d'un seul côté. Les 88 écarts portent sur le prix de sortie d'un stop (0,10 à 0,56 point),
   sur cinq dates de janvier-février 2013 où la distance du stop était inférieure à l'écart achat/vente ; le moteur
   y est le plus pessimiste. Un second simulateur de référence, écrit par un autre relecteur : 9 432 trades appariés
   sur 9 432 sur les données réelles, 2 005 sur 2 005 sur des données synthétiques violentes.
2. **Perturbation du futur.** 720 coupures, 9 configurations, environ 1,4 million de trades et de décisions
   comparés : rien de ce qui précède une coupure ne change. Deux dépendances au futur existent dans le code, sans
   effet mesurable : l'écart achat/vente des minutes **non cotées** est rempli par la médiane de la minute sur tout
   l'échantillon (en séance : 5 jours, dont un seul jour de bourse normal) ; le moteur exige que la bougie qui suit
   la décision soit cotée (6 cas de 2011 à 2025, 0 trade modifié sur 146 309 quand on retire la condition).
3. **Causalité de la marche avant.** Pour chacune des 25 fenêtres, la sélection refaite sur des données coupées au
   début de la fenêtre de test est identique (2 700 séries comparées). C'est le contrôle que `holdout.py` refait
   à l'ouverture de la réserve.

Contrôles annexes : alignement des horloges (décalage optimal nul entre le CFD et le contrat à terme, chaque année
de 2011 à 2025 ; bougies reconstruites depuis les ticks identiques), changements d'heure, calendrier par règles
(aucun jour ouvré manquant), jours de changement de contrat à terme (31 jours, effet négligeable), nettoyage des
pointes de cotation (18 bougies, 0 trade modifié).

Un test du relecteur (`t11_cost`, coûts) s'arrête sur une colonne absente après avoir affiché ses tableaux
principaux ; il n'a pas été corrigé ni versé. Ce qu'il affiche avant l'erreur : l'écart mesuré au premier tick des
minutes d'exécution est de 1,29 point, contre 1,43 point utilisé par le moteur — le moteur est légèrement pessimiste.

## 5. Revue du robot (Expert Advisor MQL5)

**Méthode.** Deux relecteurs ont lu le robot en entier : l'un pour la conformité au langage MQL5 et à sa
documentation, l'autre pour la logique en conditions réelles (contre la spécification, avec une vingtaine
d'exécutions dans l'émulateur, pannes injectées). Un vérificateur a ensuite tenté de réfuter chaque constat en le
reproduisant, puis a codé et testé ses propres corrections. L'auteur a corrigé le robot d'après ces verdicts ; une
contre-revue des corrections a suivi (fin de section).

**Ce que la revue confirme.** Le cœur de la stratégie est conforme à `SPEC.md` § 4 : σ(t), dv, clôture de veille,
sens du jour, bandes, moyenne de séance, entrées, sortie suiveuse, sortie horaire, calendrier 2019-2028 (comparé
aux fermetures connues de la Bourse de New York). Les signes des glissements sont justes dans tous les cas testés ;
le journal d'exécution ne perturbe jamais les ordres ; la version instrumentée (mémoire, comportements indéfinis)
ne signale rien ; le chemin « décision anticipée » a été exercé (anticipation de 20 s). Aucune erreur de compilation
MetaEditor n'a été trouvée à la lecture (appels de formatage, signatures, mots réservés), sans pouvoir le prouver
hors de MetaEditor.

| N° | Gravité retenue | Constat | Suite donnée |
|---|---|---|---|
| L1, C1 | bloquant | Aucun garde-fou permanent sur le stop. Si la position n'est pas encore visible au retour de l'ordre (cas documenté : l'exécution peut suivre la réponse), le robot ne vérifie ni ne recale le stop ; après un redémarrage, une position sans stop le reste. Reproduit : 17 trades sur 17 sans stop avec une panne injectée | Courte attente de la position (1 s au plus, compte réel) ; sinon entrée « en attente », terminée au battement suivant (journal, recalage du stop) ; garde-fou permanent : un stop manquant est reposé à la distance du jour, sinon la fermeture de la position est demandée (renouvelée toutes les 2 secondes si elle échoue). Tests : panne injectée 22 sur 22 terminées, stop refusé 23 sur 23 fermées ; redémarrage sans stop : stop reposé dans la seconde. Complété par la contre-revue (A4 ci-dessous) |
| L2 | majeur | Horloge automatique : le décalage serveur - New York du jour était appliqué à toutes les séances passées. Faux sur un serveur à l'heure d'été européenne ou à GMT fixe pendant les semaines qui suivent un changement d'heure (53 entrées sur 63 identiques dans le test du relecteur) | Le régime du serveur est appris par la mesure, au premier changement d'heure qui distingue les cas, puis chaque séance est lue avec son décalage ; alerte si le serveur ne suit pas New York ; avertissement tant que le régime n'est pas mesuré. Test : serveur européen d'octobre 2023 à juin 2024, 92 trades sur 92 identiques à la référence |
| L3 | majeur (réserve : non observé dans MetaTrader) | Décision possible sur un historique M1 troué au démarrage : ouverture et clôture de veille prises sur des bougies anciennes, sens du jour inversé dans le test | Compte réel : pas de décision tant que l'historique n'est pas synchronisé ; ouverture de repli refusée si le dernier cours a plus de 15 minutes ; clôture de veille inhabituelle signalée (le robot fait alors comme le moteur). Tests : historique troué, journée sans trade avec un message ; séance de la veille absente, avertissement et trades identiques |
| L9, C4, C5 | mineur (révisé) | Colonne `ecart_heure_pile_s` biaisée de 0 à 1 s (heure du terminal à la seconde) ; compteurs non remis à zéro | Heure d'exécution du serveur à la milliseconde ; compteurs remis à zéro au démarrage |
| L4 | mineur | Clôture partielle tenue pour complète | Clôture acquise seulement quand la position a disparu |
| L5, C2 | mineur | Ouverture du jour lue avant l'arrivée de la bougie 09:30 | Attente d'une minute au plus |
| L6, C3 | mineur | Contrôle perdu si les données M1 manquent à cet instant | Nouvel essai pendant une minute, puis message ; nombre de bougies exigé |
| L7 | mineur | Clôture refusée : journal inondé (5 083 lignes en un jour), aucune alerte | Une ligne toutes les 10 minutes au plus ; alerte après une minute, puis toutes les heures (même test : 212 lignes, alerte à la 90e seconde) |
| L8 | mineur | Après un arrêt, lecture de l'historique à chaque tick | Corrigé |
| L10 | mineur (hypothèse) | Entrée renvoyée après une réponse perdue (délai dépassé, connexion) alors qu'elle a pu être exécutée | Jamais renvoyée ; le robot regarde si la position existe et relit le compte du jour. Complété par la contre-revue (R3-MQL5-5 ci-dessous) : entrée mise en attente une minute |
| L11 | mineur (reproduit) | Arrêt « perte journalière » perdu par un redémarrage dans la journée : un trade de plus | Arrêt conservé dans une variable du terminal ; test : plus aucun trade après le redémarrage |
| C1 suppl. | information | Ligne « AUTRE » en double si une position fermée reste visible un instant | Évitée |
| auteur | mineur | Le terminal efface une variable globale restée 4 semaines sans accès : un robot arrêté par le coupe-circuit aurait pu repartir après un redémarrage lointain | Sommet de capital, arrêt et régime d'horloge réécrits chaque jour |
| L12 | information (spécification) | Ouverture de repli sans limite d'âge (le 16/03/2020 : cours vieux de 15 heures, 2 trades perdants) | Testeur inchangé (règle du moteur) ; compte réel : limite de 15 minutes |
| L13, C7 | information | Classement de quelques cas limites dans le journal d'exécution | Inchangé, sans effet sur les ordres |
| C6, C8, C9, L14 | information | Forme du fichier journal sur un vrai terminal ; l'émulateur n'exerce jamais l'anticipation de 5 s ; points que seul MetaEditor tranche ; points pour le guide (réarmement de la protection, horloge de l'ordinateur, risque au lot minimal, coupe-circuits sur tout le compte) | Repris dans le guide d'installation |

**Effet sur les résultats : aucun au testeur.** Trades et journal d'exécution identiques à l'octet près à la version
d'avant les corrections, 2019-01 → 2025-06 : 761 sur 761 à lot fixe, 748 sur 748 avec les réglages par défaut ; la
comparaison avec le moteur donne toujours 761 trades sur 761. En compte réel simulé (horloge américaine exacte),
2023 → 2025-06 : 286 trades identiques. Les règles propres au compte réel (historique synchronisé, ouverture de
repli récente, apprentissage de l'horloge) sont des écarts assumés avec le moteur, décrits dans `SPEC.md` § 4.4.

**Tests des corrections.** Douze tests ciblés (pannes injectées, redémarrages avec une position sans stop, trading
algorithmique coupé, serveur à l'heure européenne, historique troué, arrêt journalier, version instrumentée), puis
six scénarios ajoutés au banc d'essai du dépôt : redémarrage avec une position sans stop (stop reposé ; pose refusée :
position fermée), clôture refusée pendant 30 heures (journal limité, alertes), arrêt « perte journalière » conservé
après un redémarrage, serveur à l'heure d'été européenne (mêmes trades que la référence), historique troué sans
bougie 09:30 (pas de décision sur un cours périmé), séance de la veille absente (avertissement, mêmes trades qu'au
testeur).

**Contre-revue des corrections.** Deux nouveaux relecteurs ont relu les corrections, différentiel et fichier complet :
l'un pour la conformité au langage, documentation officielle à l'appui ; l'autre en attaquant le robot dans une
copie de l'émulateur enrichie de pannes (position invisible pendant N secondes, stop refusé K fois, réponse perdue à
l'entrée ou à la clôture, trading coupé sur une plage horaire, serveur à GMT fixe, historique non synchronisé
pendant N secondes). Un vérificateur par relecteur a ensuite tenté de réfuter chaque constat, puis a codé et testé
ses propres corrections. **Ce qui tient** : le garde-fou du stop et l'entrée en attente (position invisible 45 s,
90 s, 28 min), le redémarrage pendant une entrée en attente (pas de double entrée), les clôtures refusées, et
l'horloge une fois apprise : mêmes trades que le testeur pour un serveur à GMT fixe, un serveur européen, ou un
robot arrêté pendant les changements d'heure ; aucun faux apprentissage sur un serveur à l'heure de New York.
Aucune construction que MetaEditor refuserait n'a été trouvée à la lecture.

| N° | Gravité après vérification | Constat | Suite donnée |
|---|---|---|---|
| A1 | majeur | Serveur à GMT fixe (ou GMT+1 à l'heure d'été européenne) : la première alerte d'horloge, au changement d'heure américain, conseillait un réglage manuel faux ; appliqué, il coupait l'apprentissage et décalait les séances d'une heure dès le changement européen | L'alerte ne donne le réglage manuel qu'une fois le régime entièrement mesuré. Test : serveur GMT+2 fixe 2023-2024, première alerte sans conseil, seconde juste, trades inchangés |
| R3-MQL5-1, A3 | majeur, non vérifiable ici | Le drapeau de synchronisation était lu avant toute demande de données M1 : sur un graphique d'une autre période, la série pourrait ne pas être construite (ou être libérée la nuit) et la journée perdue sans alerte | Une bougie est copiée avant la lecture du drapeau, comme dans l'exemple de la documentation ; alerte après 5 minutes ; le robot continue d'attendre (il ne décide pas sur un historique incomplet). Test : 40 minutes sans synchronisation, alerte à la 5e minute |
| R3-MQL5-4 | majeur (conditionnel) | Régime d'horloge décidé sur une seule mesure par jour, peut-être prise avant la connexion : une mesure fausse au mauvais moment faisait apprendre un faux régime, sans retour (29 trades perdus sur 63 dans le test du vérificateur) | Aucune mesure hors connexion ; une mesure n'est retenue que si une seconde, une heure plus tard, la confirme ; aucune décision avant la première mesure |
| A2 | mineur | Redémarrage en séance pendant la synchronisation : le contrôle rejoué pour la sortie suiveuse était sauté (sortie retardée de 30 minutes) | Les contrôles attendent que la journée soit prête, puis seul le plus récent est rejoué. Test : sortie à 18:30:30 au lieu de 19:00 |
| R3-MQL5-2 | mineur | Nouveaux essais de clôture et alerte « clôture impossible » réglés sur l'heure de la dernière cotation, qui se fige sans connexion | En compte réel, réglés sur l'heure GMT de l'ordinateur |
| R3-MQL5-3 | mineur | Variables du terminal (arrêts, sommet, capital du début de journée, horloge) écrites sur le disque seulement à la fermeture normale du terminal | Écrites tout de suite, à chaque modification |
| R3-MQL5-5, A7 b | mineur | Réponse perdue à l'entrée, position apparue ensuite : ni ligne d'entrée au journal d'exécution, ni recalage du stop ; message « échec » inexact | Entrée mise en attente une minute, terminée si la position apparaît ; message « résultat inconnu ». Test : 5 lignes d'entrée pour 5 trades (2 avant) |
| A4 | mineur | Un seul refus de pose du stop fermait la position, et le robot rentrait au contrôle suivant | Deux nouveaux essais à 0,3 seconde d'intervalle, puis fermeture ; ensuite plus de nouvelle entrée ce jour-là, avec une alerte. La proposition « 10 secondes sans stop » n'a pas été retenue |
| A5 | mineur | Réponse perdue sur une clôture exécutée : faux « échec clôture », sortie notée AUTRE | Clôture tenue pour exécutée si la position a disparu, transaction relue dans l'historique. Une position soldée au même instant par le stop du courtier reste notée STOP : la correction d'abord proposée l'aurait perdue (relevé par le vérificateur) |
| A6 | mineur | Serveur à GMT fixe installé en hiver : des semaines sans trade (un mois dans le test du relecteur), avec un remède trompeur (« Barres max ») | Le message donne la cause probable : horloge pas encore mesurée |
| A8 | information | Premier échec d'une clôture écrit deux fois | Corrigé |
| A7 a, c, d | mineur | Trous du journal d'exécution dans des cas très rares : position stoppée avant d'avoir jamais été visible (pas de ligne STOP), redémarrage pendant une entrée en attente (pas de ligne d'entrée), note « position jamais visible » même si elle apparaît après la minute | **Non corrigé** : sans effet sur les ordres ni sur le stop ; limite connue du journal |

Après ces corrections : testeur toujours identique à l'octet près (761 trades sur 761 à lot fixe, 748 sur 748 avec
les réglages par défaut, trades et journaux), 761 trades sur 761 appariés avec le moteur, mêmes résultats en compte
réel simulé (286 trades 2023-2025, serveur européen 92 sur 92), version instrumentée sans défaut sur les chemins
attaqués ; les 12 tests ciblés passent, et les 37 scénarios du banc d'essai sont conformes sur la version finale
(`tools/nas100/emu_scenarios.py`, résultats dans `reports/nas100/scenarios_emulateur.json`).

**Ce qui n'a pas pu être testé ici.** Les exécutions partielles (l'émulateur ne les simule pas), la synchronisation
réelle de l'historique par MetaTrader (toujours complète dans l'émulateur : le comportement du drapeau de
synchronisation sur une série M1 libérée reste une hypothèse), l'heure du serveur avant la connexion, les codes de
retour réels d'une coupure du réseau, le régime d'horloge d'un vrai courtier, et la compilation dans MetaEditor. La
plupart ne s'observent que sur un compte connecté, usage exclu depuis l'échec du test final ; seules la compilation
dans MetaEditor et l'heure du serveur dans l'historique du courtier se vérifient dans le testeur de stratégie.

## 6. Ce qui reste à la charge de l'utilisateur

Le test final a échoué (`RAPPORT_FINAL.md`). La conclusion fixée d'avance pour cette issue (`JOURNAL_ESSAIS.md`
§ 4.5) est de **ne pas utiliser ce robot, ni en réel ni en démonstration** : l'usage en démonstration était la suite
prévue pour l'issue NON CONCLUANT, et l'essai à blanc, prévu seulement en cas de réussite, n'a pas lieu. Le code reste
dans le dépôt, marqué NON VALIDÉ (`REGLES.md` § 8.4), comme documentation. Pour qui veut seulement l'étudier :

- **le compiler dans MetaEditor.** Il n'a jamais été compilé par le compilateur officiel : il l'a été par
  l'émulateur du dépôt (traduction puis compilation stricte), ce qui détecte la plupart des erreurs mais pas toutes ;
- **vérifier les caractéristiques du symbole chez son courtier** (nom, taille du contrat, pas de volume, distance
  minimale des stops, heures de cotation, écart en séance) : le guide d'installation donne la liste ;
- **le rejouer dans le testeur de stratégie seulement**, en sachant qu'un tel rejeu porte en tout ou partie sur des
  périodes déjà vues (jusqu'au 30/11/2026) et que, même sur des données postérieures, un rejeu sans protocole écrit
  d'avance n'a aucune valeur de validation.
