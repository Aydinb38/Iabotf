# Tests de fumée et scénarios de l'EA IABot_Scalper v2.03

Date : 2026-12-14.

**Non exécuté par Claude dans MetaTrader 5** : Wine et MT5 ne sont pas disponibles dans le conteneur (voir
`docs/ENVIRONNEMENT.md`). Le test complet en ticks réels dans le testeur MT5 reste à faire par l'utilisateur ; les
étapes sont dans `docs/GUIDE_INSTALLATION.md`.

## Méthode

L'EA a été compilé puis exécuté dans l'émulateur MQL5 du projet (`tools/mql5emu`). La compilation comporte quatre
étapes :
1. lint MQL5 ;
2. compilation C++ stricte, sans aucun avertissement accepté (conversions, masquage, signe, formats) ;
3. compilation optimisée ;
4. version instrumentée AddressSanitizer + UBSan, avec détection des divisions flottantes par zéro.

- Commande de compilation : `bash tools/mql5emu/build.sh IABot_Scalper/mql5/IABot_Scalper/IABot_Scalper.mq5 <dossier>`.
- Source testée : `IABot_Scalper.mq5` v2.03 finale, sha256 `924a20e8…c24d5`, en ASCII pur.
- Les runs des sections 1 à 3 et ceux des profils `.set` utilisent la version instrumentée. Ceux de la
  non-régression (section 4), sur près de 18 ans, utilisent la version optimisée : même traduction de l'EA, sans
  instrumentation.

Le mode « réel simulé » de l'émulateur (`--live`) reproduit ce que le testeur ne montre pas :
- `TimeGMT()` indépendant de l'heure serveur ;
- variables globales et fichiers persistants ;
- arrêt et reprise du terminal avec positions ouvertes (`--save-state`, `--load-state`) ;
- dépôts et retraits (`--balance-op`) ;
- compte connecté en retard (`--login-from`) ;
- raisons d'arrêt de l'EA (`--deinit-reason`) ;
- requotes (`--requote-prob`) ;
- courtier qui ignore ou refuse le stop (`--ignore-sltp-on-open`, `--reject-sltp`), Algo Trading coupé (`--algo-off`) ;
- compte en netting (`--netting`).

Ajouts de la v2.03 (deuxième et troisième revues, vérification ciblée et contre-vérification) :
- week-end sans cotation, minuteur seul (`--idle-timer`), et phase du minuteur (`--timer-phase`) ;
- historique en retard sur le solde (`--balance-lag`, `--close-deal-lag-ms`) ;
- opérations de compte typées : dépôt, crédit, bonus, correction, avec ou sans retard (`--acct-op`), et deal visible
  dans l'historique à une heure choisie (`--hist-deal`) ;
- variables globales posées ou effacées en cours de run, comme par une autre instance (`--gv-at`) ;
- compte changé avant `OnDeinit` (`--deinit-login`) et changement de paramètre en cours de run (`--reinit-at`) ;
- dépôt initial inscrit dans l'historique, comme sur un vrai compte ;
- cotations fines : N cotations par tranche de 15 s du trajet de la minute, prix interpolés et normalisés aux
  chiffres du symbole (`--fine-ticks N`) ; par défaut, 4 cotations par minute (ouverture, extrêmes, clôture) ;
- début, fin et arrêt du run à la seconde (`--from`, `--to`, `--stop-at`).

## 1. Testeur, un mois (octobre 2025), réglages par défaut

Fichier : `testeur_1mois.txt`.

Commande : `emu_san --data par_eurusd.csv --symbol EURUSD --from 2025-10-01 --to 2025-11-01 --deposit 5000 --leverage 30`.

Résultats :
- 22 trades, 44 requêtes, **0 rejet**, 22 sorties à l'heure (`exit reasons : EA=22`) ;
- aucune erreur de l'assainisseur, aucun calcul invalide, code retour 0 ;
- fichiers créés : `IABot_Scalper_EURUSD_26120101_tester_log.csv` et `IABot_Scalper_EURUSD_26120101_tester_trades.csv`.
  Ils portent le suffixe `_tester` : un backtest ne se mélange plus jamais aux fichiers de la démo.

## 2. Mode réel simulé, avec redémarrage pendant une position ouverte

Fichiers :
- `reel_redemarrage.txt` ;
- `journal_apres_redemarrage.csv` ;
- `export_trades_reel.csv` ;
- `etat_apres_redemarrage.csv`.

Déroulé :
1. Du 2025-10-01 au 2025-10-08 à 14:50 (heure serveur). L'arrêt du terminal est simulé alors qu'une vente ouverte
   à 14:45 est en cours. L'état est sauvegardé : positions, historique, variables globales.
2. Reprise depuis cet état jusqu'au 2025-10-15, dans un nouveau dossier de fichiers où seul le journal est copié.
   L'EA y réécrit l'export des trades (depuis l'historique) et le fichier d'état (depuis les variables globales).

Ce qui est vérifié :
- **Notification à l'arrêt.** L'EA s'arrête avec une position ouverte : il prévient que seul le stop la protège.
- **Reprise de la position.** Après redémarrage, l'EA retrouve la position (ligne `REPRISE`) et la clôture à 15:00,
  à l'heure prévue (ligne `SORTIE` du 2025-10-08, 6e trade de l'export).
- **Journal.** Il est complété en fin de fichier, avec un seul en-tête. Chaque `ENTREE` et chaque `SORTIE`
  enregistre le bid, l'ask et le prix exécuté : `outils/surveillance.py` en déduit le coût réel par aller-retour.
- **Export des trades.** Il est réécrit après chaque clôture, chaque jour à 00:05 (heure serveur) et à l'arrêt de
  l'EA. Il contient les 10 trades, ceux d'avant le redémarrage compris. Il est identique octet pour octet à celui des
  v2.01 et v2.02 (comparaison affichée dans la sortie de T2, `scenarios_v203.txt`).
- **Fichiers du réel.** Leur nom porte le numéro de compte (`…_5012345_…`). Le fichier d'état `_etat.csv` garde le
  pic d'equity, la référence du solde (`ancb`) et l'heure qui la suit (`since`), les dépôts et retraits déjà
  reportés sur le pic (`balops`), l'arrêt de sécurité (`halt`) et la marque du réarmement (`rst`). L'observation
  d'un écart entre le solde et l'historique (début, valeur, alerte envoyée) n'est gardée que dans les variables
  globales (`gapt`, `gapv`, `gapn`).
- Bilan quotidien envoyé par notification. 0 rejet, code retour 0.

## 3. Scénarios de robustesse T1 à T64

Script : `scenarios_v203.sh`, prérequis dans son en-tête. Sortie : `scenarios_v203.txt`, c'est-à-dire la sortie du
script filtrée par `grep`, avec à la fin le bilan de chaque run (code retour, messages ASan/UBSan). Le numéro T16
n'est pas utilisé. T1 à T22 viennent de la première revue, T23 à T36 de la deuxième, T37 à T48 de la troisième,
T49 à T59 de la vérification ciblée (`docs/REVUE.md` §7), T60 à T64 de la contre-vérification (§8).

Bilan : **tous les scénarios donnent le résultat attendu**. Aucune erreur de l'assainisseur (ASan, UBSan) dans les
96 runs. Les runs à code retour non nul (code 3 : échec d'`OnInit`) sont les démarrages refusés voulus : T5, T11,
T28, T31, T43 et T47.

| # | Situation simulée | Résultat attendu et observé |
|---|---|---|
| T1 | Testeur, un mois | 22 trades, 0 rejet ; fichiers `_tester` |
| T2 | Arrêt du terminal à 14:50 avec une position ouverte, puis reprise | Notification à l'arrêt ; position reprise et fermée à 15:00 ; journal et export complétés ; export identique octet pour octet à celui des v2.01 et v2.02 |
| T3 | Deux retraits (600 puis 300 USD) en réel, profil Prudent | Pic décalé dans la proportion de l'equity (lignes `SOLDE`) ; aucun arrêt de sécurité à tort |
| T4 | Drawdown de 16,5 % (pic forcé à 6 000) avec une position ouverte et 90 % de requotes | Alerte, puis arrêt confirmé 45 s plus tard ; première clôture refusée (requotes), réussie au nouvel essai à 6 min de détention ; erreurs aussi dans l'onglet Experts ; état ARRETE |
| T5 | `InpComment` avec `\|` ou de plus de 24 caractères | Démarrage refusé avec un message |
| T6 | Compte en netting avec une position manuelle ouverte | Aucune entrée, refus journalisé |
| T7 | Courtier qui ignore le stop à l'ouverture, puis qui refuse sa pose | Stop posé par modification. En cas de refus : nouvel essai chaque minute et message « STOP ABSENT » |
| T8a | Verrou d'une autre instance, périmé (plus de 180 s) | L'instance devient active et trade |
| T8b | Verrou d'une autre instance encore vivant | Instance passive (notification), puis relais au second constat d'un battement figé (00:08), état relu |
| T8c | Verrou portant le jeton du même graphique | Pas de mode passif |
| T9 | EA retiré (raison 1), puis paramètres modifiés (raison 5), position ouverte | Notification pour le retrait ; aucune pour un simple changement de paramètres |
| T10 | Compte connecté à 10:00 seulement | Initialisation différée jusqu'à la connexion, puis trading normal |
| T11 | Date BCE inexistante (2028.02.30) ; dates valides avec `,` et `-` | Démarrage refusé avec un message ; dates valides ajoutées (227 dates) |
| T12 | Horloge mal réglée (`InpServerUtcWinter=3`) | Alerte au démarrage ; chaque entrée refusée avec notification |
| T13 | Barre de 14:45 absente (2019-12-04) | Pas de rattrapage ; ligne « entree manquee » au journal |
| T14 | Semaines de décalage des heures d'été (mars 2025) | 9 entrées à 14:45 et 15 à 15:45 serveur, toutes à 13:45 Francfort ; jour BCE exclu |
| T15 | Pic à 5 870 pour 5 000 d'equity (drawdown 14,8 %, arrêt à 15 %) | Arrêt anticipé à l'heure d'entrée : la marge avant l'arrêt (10,50) est plus petite que le risque du trade (25) |
| T17 | Position reprise dont le commentaire est illisible | Rattachée par son heure d'ouverture, puis fermée à l'heure |
| T18 | Position de l'EA sans module (achat à 10:00) | Fermée dès la durée minimale (10:06), notifiée, sans gêner l'entrée de 14:45 |
| T19 | Dépôt de 1 000 pendant l'arrêt de l'EA | Pic décalé de 5 026,77 à 6 029,23 au redémarrage |
| T19b | Retrait de 1 000 pendant l'arrêt de l'EA | Pic décalé de 5 026,77 à 4 024,32 : pas de faux arrêt de sécurité |
| T20 | Position reprise sans stop (stop perdu) | Stop recalculé et posé, puis sortie à l'heure |
| T21 | Variables globales effacées après l'arrêt de sécurité de T4 | État relu dans `_etat.csv` : arrêt maintenu, aucune entrée |
| T22 | Réarmement (`InpResetHalt=true`) | Pic remis à l'equity actuelle, trading repris (3 entrées), notification qui cite le compte ; marque `rst` écrite |
| T23 | Dépôt de 1 000 un dimanche, sans cotation (minuteur seul) | Pic décalé le jour même, une seule fois |
| T24 | Dépôt dans le solde 90 s avant l'historique | Pic et drawdown attendent ; un seul décalage, à l'arrivée du deal |
| T25 | Retrait de 2 500 en drawdown de 9,1 % (pic 5 500, solde 5 000) | Pic 5 500 → 2 750 : drawdown inchangé, pas d'arrêt |
| T26 | `InpResetHalt` laissé à `true`, nouvel arrêt, redémarrage | Arrêt maintenu, notification « rearmement deja fait (sans effet sur le compte 5012345) », aucune entrée ; `false` puis `true` réarme |
| T27 | Relais d'une instance arrêtée en arrêt de sécurité | Arrêt maintenu au relais, notifié |
| T28 | Démarrage refusé : paramètre invalide, symbole GBPUSD, position ouverte ; `EURUSD.a` | Refus notifiés, avec la position ouverte ; suffixe accepté |
| T29 | Fichier d'état illisible sans variables globales | Copie `.bak`, ligne `ANOMALIE`, arrêt par prudence, aucune entrée |
| T30 | Stop refusé puis franchi (30/11/2011, une cotation par seconde) | Fermeture par l'EA à la première cotation au-delà du stop voulu, 22 s après l'entrée, notifiée « AVANT la duree minimale » |
| T31 | Date BCE 2082 pour 2028 | Démarrage refusé |
| T32 | Vendredi saint 2019 sans barre de 13:45 | `REFUS` « jour ferie TARGET (barre de 13:45 absente) » |
| T33 | Changement de compte avec une position ouverte | Notification qui cite le compte chargé ; état écrit sous ce compte |
| T34 | Historique sans le dépôt initial (archivé) | Référence prise au démarrage : pas d'attente, entrées normales |
| T35 | Premier démarrage à 14:50 | `REFUS` « pas d'entree apres ce demarrage » ; entrée normale le lendemain |
| T36 | Modules 1 et 2, deal de clôture en retard dans l'historique | Retard de 0,8 s : la jambe 2 entre ; retard de 5 s : refus motivé |
| T37 | Position sans stop, stop voulu franchi (30/11/2011, pic 5 840). a-b) Une cotation par seconde : a) vente à 15:00:00 sans stop (pose refusée), puis EA arrêté ; b) reprise avec l'arrêt de sécurité posé. c) Sans arrêt posé, quatre cotations par minute | b) Sortie d'urgence maintenue pendant l'arrêt : fermeture à 15:00:22, -22,30 pour un risque prévu de 21,85 (0,05 lot, stop voulu à 1,33421 : ligne `ENTREE` du cas a ; calcul : `docs/REVUE.md` §7.1), notifiée « AVANT la duree minimale » ; rappel « ARRETE » qui compte la position sans stop dès la reprise. c) Fermeture à la première cotation au-delà du stop, 15:00:30, au plus haut de la minute, -47,35 ; l'arrêt de sécurité suit à 15:02:00, déclenché par cette perte |
| T38 | Sortie d'urgence impossible (Algo Trading coupé après un redémarrage) | À l'arrêt de l'EA : « 1 SANS STOP chez le courtier : poser un stop a la main ou relancer l'EA (fermeture apres 5 min 30) ». Après le redémarrage, échec de la sortie d'urgence notifié dès la cotation qui franchit le stop (15:00:22) : « AUCUN STOP chez le courtier : la fermer a la main » |
| T39 | Opération de solde en transit plus de 10 min : dépôt de 1 000, retrait de 600 en Prudent, dépôt fait EA arrêté, historique en avance | Entrées suspendues et notification à 10 min ; opération comptée une seule fois à son arrivée ; aucun faux arrêt |
| T40 | Premier démarrage, retrait de la veille pas encore dans l'historique | Pic = equity (4 000), référence prise au démarrage : pas d'attente, aucun faux arrêt |
| T41 | a) Bonus de 1 000, puis bonus retiré ; b) correction de solde de -300 (type `CORRECTION`) | a) Traités comme un dépôt et un retrait (lignes `SOLDE`), pas d'arrêt ; b) comptée dans le résultat, comme une perte : pas de ligne `SOLDE`, drawdown de 6,03 % le lendemain, entrées les 01, 02 et 03 |
| T42 | Changement de compte avec `InpResetHalt` laissé à `true` | Marque `rst` sans numéro de compte ; l'autre compte reste arrêté (« sans effet sur le compte 7000001 ») ; `false` puis `true` le réarme |
| T43 | Démarrage refusé sur un autre graphique pendant qu'une instance active tient la position | La notification ne dit plus que la position est abandonnée |
| T44 | Redémarrage après l'entrée du jour, déjà fermée au stop (16/04/2024) | Pas de ligne `REFUS` ; onglet Experts : « entree du jour deja faite avant ce demarrage » |
| T45 | Instance active retirée (verrou libéré à 00:10) | Relais à 00:10, dans la minute, notifié |
| T46 | Devise ajoutée à `InpNewsCurrencies` par un changement de paramètre | Annonces rechargées : `REFUS` pour l'annonce GBP |
| T47 | Date BCE ajoutée avec une année trop petite (2027.03.09 pour 2028.03.09) | Démarrage refusé : date hors de l'ordre |
| T48 | Fichier d'état illisible et copie `.bak` impossible | Notification « copie ... impossible, erreur 5004 », arrêt par prudence |
| T49 | Dépôt de 1 000 fait EA arrêté en drawdown de 14,6 % (pic 5 855), visible dans l'historique 15 min après le redémarrage | Attente et notification à 10 min ; pic 5 855 → 7 026 à l'arrivée : drawdown gardé, arrêt anticipé à 14:45 (marge 27,90 < risque 30) |
| T50 | Idem, avec un changement de paramètre pendant l'attente | Référence et attente gardées : une seule alerte (10:10), un seul report sur le pic (10:25), même arrêt anticipé |
| T51 | Deux opérations proches : dépôt en transit puis dépôt de 500 ; puis retrait de 500, historique 15 min en retard | a) deux lignes `SOLDE` (pic 5 000 → 6 000 → 6 500) ; b) une seule ligne `SOLDE` de +500 net (pic 5 000 → 5 500) |
| T52 | Dépôt de 1 000 et frais de 10, faits EA arrêté, arrivés ensemble dans l'historique | Une ligne `SOLDE` de 1 000 (pic 5 000 → 6 002) ; les frais restent dans le résultat |
| T53 | Premier démarrage sans historique, Prudent : retrait de 600 visible dans l'historique 15 min avant le solde | Attente, puis `SOLDE` -600 (pic 5 012,50 → 4 411,80) ; aucun faux arrêt |
| T54 | État d'une version précédente (sans référence), drawdown de 12,3 % (pic 5 700), dépôt visible avant le solde | Drawdown gardé ; `SOLDE` 1 000 : pic 5 700 → 6 836,73 |
| T55 | Relais pris pendant un retrait de 1 000 en transit | Notification et ligne `VERROU` : « drawdown en attente » ; `SOLDE` -1 000 à l'arrivée ; aucun faux arrêt |
| T56 | Dépôt en transit pendant l'arrêt de sécurité | Notification « aucune entree avant le rearmement » ; pic 6 000 → 7 200 à l'arrivée |
| T57 | Écart permanent de -100 (deal annulé par le courtier) | 24 h sans entrée, puis écart traité comme un retrait (pic 5 000 → 4 900) et nouvelle référence enregistrée ; après un redémarrage le 03 à 12:00, pas de nouvelle attente : entrée du 03 (le run compte 2 trades, avec celui du 02, d'avant le redémarrage) |
| T58 | Changement de compte avec une position sans stop (stop refusé) | « 1 SANS STOP chez le courtier : poser un stop a la main ou relancer l'EA (fermeture apres 5 min 30) » |
| T59 | Instance redevenue active après une période passive, pendant laquelle un dépôt a été reporté par l'autre instance | État relu au relais (pic 6 000, drawdown 0,00 %) ; dépôt non compté deux fois |
| T60 | Écart permanent de -100 et opération pendant l'attente de 24 h : a) retrait de 1 000 (pic 5 000) ; b) dépôt de 1 000 (pic 5 500) | Opération reportée avec l'écart à 24 h (« depots/retraits de l'attente ») : a) pic 5 000 → 3 900, drawdown 0,00 %, entrées les 02 et 03 ; b) pic 5 500 → 6 490, drawdown 9,09 % |
| T61 | Écart permanent de -100 : a) changement de paramètre à 18:30 ; b) EA arrêté à 00:09, avant l'alerte, et relancé à 00:30 | Attente reprise : une seule alerte (a : 00:14 ; b : 00:30, avec la durée réelle), décision le 02 à 00:04, entrées les 02 et 03 |
| T62 | Référence du solde prise dans la seconde de l'entrée : a) fin d'une attente de 24 h à 14:45:00 ; b) premier démarrage à 14:45:00 | `REFUS reference du solde datee de cette seconde ou d'apres`, entrées les jours suivants, aucun écart parasite |
| T63 | Changement de paramètre à 15:00:16 avec une position sans stop (30/11/2011, une cotation par seconde) | Sortie d'urgence à 15:00:22, -22,30 ; puis, changement de compte à 15:00:19 : « 1 SANS STOP chez le courtier » |
| T64 | Redémarrage à 15:00:40, dans la minute d'entrée, après une entrée déjà fermée (sortie d'urgence à 15:00:22) | « entree du jour deja faite avant ce demarrage » : une seule entrée |

## 4. Non-régression de la logique de trading

Les trois variantes ont été relancées avec la v2.03 finale sur 2008-01-01 → 2025-11-29 : C6 (défaut), C8 et C10.
Voir `../parite/emulateur_runs_v203.txt`. Leurs fichiers de trades sont **identiques octet pour octet** à ceux de
la v2.02, et ceux de C6 à la référence de la v2.00 (`cmp`). La parité avec le simulateur Python reste donc valable
(`../parite/LISEZMOI.md`).

Profils `.set` (script `profils_set_v203.sh`, sortie `profils_set_v203.txt`) : chargés dans l'émulateur en octobre
2025, avec leurs 48 paramètres reconnus (un paramètre inconnu arrête l'émulateur), code retour 0 et aucune erreur
de l'assainisseur. Le profil Standard donne exactement les trades d'un run sans paramètre, donc des défauts
de l'EA. Les trois profils donnent les mêmes 22 trades : mêmes heures, sens, prix, stop, tp, R et motif de sortie.
Seuls les volumes, donc les montants, changent (risque de 0,25 %, 0,5 % et 1 % par trade).

## 5. Historique des défauts trouvés par ces tests

La v2.02 corrige les constats de la première revue indépendante, la v2.03 ceux des deuxième et troisième revues et
des deux vérifications qui ont suivi (`docs/REVUE.md` §5 à §8).
Le détail est dans `docs/REVUE.md`.

Défauts corrigés en v2.01 :

| Défaut (v2.00) | Effet | Correction |
|---|---|---|
| Journal ouvert en `FILE_READ \| FILE_WRITE` sans `FileSeek` | Dans MT5, le fichier s'ouvre au début sans être tronqué. À chaque redémarrage, le journal écrasait ses premières lignes et laissait des restes de l'ancien contenu | Testeur : journal neuf à chaque passe. Réel : positionnement en fin de fichier, en-tête seulement si le fichier est vide |
| Détail des décisions contenant des virgules | Une ligne du CSV comptait plus de 5 colonnes | Les virgules du détail sont remplacées par des points-virgules ; format `cle=valeur` |
| Export des trades seulement dans `OnTester` | Aucun fichier pour suivre la démo | Export en réel après chaque clôture, chaque jour et à l'arrêt de l'EA |
| Émulateur : `FILE_READ \| FILE_WRITE` ouvert en mode ajout | Masquait le premier défaut | Émulateur aligné sur MT5, avec ajout de `FileSeek`, `FileSize`, `FileTell` et `HistoryDealSelect` |
