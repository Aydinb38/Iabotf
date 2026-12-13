# Tests de fumée et scénarios de l'EA IABot_Scalper v2.03

Date : 2026-12-13.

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
- Source testée : `IABot_Scalper.mq5` v2.03 finale, sha256 `003d04b5…78270`, en ASCII pur.
- Tous les runs ci-dessous utilisent la version instrumentée.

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

Ajouts de la v2.03 (deuxième et troisième revues) :
- week-end sans cotation, minuteur seul (`--idle-timer`), et phase du minuteur (`--timer-phase`) ;
- historique en retard sur le solde (`--balance-lag`, `--close-deal-lag-ms`) ;
- opérations de compte typées : dépôt, crédit, bonus, correction, avec ou sans retard (`--acct-op`), et deal visible
  dans l'historique à une heure choisie (`--hist-deal`) ;
- variables globales posées ou effacées en cours de run, comme par une autre instance (`--gv-at`) ;
- compte changé avant `OnDeinit` (`--deinit-login`) et changement de paramètre en cours de run (`--reinit-at`) ;
- dépôt initial inscrit dans l'historique, comme sur un vrai compte.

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
2. Reprise depuis cet état jusqu'au 2025-10-15, avec le même dossier de fichiers.

Ce qui est vérifié :
- **Notification à l'arrêt.** L'EA s'arrête avec une position ouverte : il prévient que seul le stop la protège.
- **Reprise de la position.** Après redémarrage, l'EA retrouve la position (ligne `REPRISE`) et la clôture à 15:00,
  à l'heure prévue (ligne `SORTIE` du 2025-10-08, 6e trade de l'export).
- **Journal.** Il est complété en fin de fichier, avec un seul en-tête. Chaque `ENTREE` et chaque `SORTIE`
  enregistre le bid, l'ask et le prix exécuté : `outils/surveillance.py` en déduit le coût réel par aller-retour.
- **Export des trades.** Il est réécrit après chaque clôture, chaque jour à 00:05 (heure serveur) et à l'arrêt de
  l'EA. Il contient les 10 trades, ceux d'avant le redémarrage compris. Il est identique octet pour octet à celui des
  v2.01 et v2.02.
- **Fichiers du réel.** Leur nom porte le numéro de compte (`…_5012345_…`). Le fichier d'état `_etat.csv` garde le
  pic d'equity, le début du suivi, les opérations de solde, l'arrêt de sécurité et la marque du réarmement
  (`rst`).
- Bilan quotidien envoyé par notification. 0 rejet, code retour 0.

## 3. Scénarios de robustesse T1 à T48

Script : `scenarios_v203.sh`, prérequis dans son en-tête. Sortie complète : `scenarios_v203.txt`. Le numéro T16
n'est pas utilisé. T1 à T22 viennent de la première revue, T23 à T36 de la deuxième, T37 à T48 de la troisième.

Bilan : **tous les scénarios donnent le résultat attendu**. Aucune erreur de l'assainisseur (ASan, UBSan) dans les
69 runs. Les codes retour non nuls (3) sont les démarrages refusés voulus : T5, T11, T28, T31, T43 et T47.

| # | Situation simulée | Résultat attendu et observé |
|---|---|---|
| T1 | Testeur, un mois | 22 trades, 0 rejet ; fichiers `_tester` |
| T2 | Arrêt du terminal à 14:50 avec une position ouverte, puis reprise | Notification à l'arrêt ; position reprise et fermée à 15:00 ; journal et export complétés |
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
| T30 | Stop refusé puis franchi (30/11/2011) | Fermeture par l'EA 60 s après l'entrée, notifiée « AVANT la duree minimale » |
| T31 | Date BCE 2082 pour 2028 | Démarrage refusé |
| T32 | Vendredi saint 2019 sans barre de 13:45 | `REFUS` « jour ferie TARGET (barre de 13:45 absente) » |
| T33 | Changement de compte avec une position ouverte | Notification qui cite le compte chargé ; état écrit sous ce compte |
| T34 | Historique sans le dépôt initial (archivé) | Attente de 10 min, écart pris comme référence (`ATTENTION`), entrées normales |
| T35 | Premier démarrage à 14:50 | `REFUS` « pas d'entree apres ce demarrage » ; entrée normale le lendemain |
| T36 | Modules 1 et 2, deal de clôture en retard dans l'historique | Retard de 0,8 s : la jambe 2 entre ; retard de 5 s : refus motivé |
| T37 | Arrêt de sécurité pendant une position sans stop au-delà de son stop (30/11/2011, pic 5 840) | Sortie d'urgence maintenue : fermeture à 15:01:00, -46,35, notifiée « AVANT la duree minimale » |
| T38 | Sortie d'urgence impossible (Algo Trading coupé après un redémarrage) | À l'arrêt de l'EA : « 1 SANS STOP chez le courtier ». Après le redémarrage, échec de la sortie d'urgence notifié tout de suite : « AUCUN STOP chez le courtier : la fermer a la main » |
| T39 | Opération de solde en transit plus de 10 min : dépôt de 1 000, retrait de 600 en Prudent, dépôt fait EA arrêté, historique en avance | Entrées suspendues et notification à 10 min ; opération comptée une seule fois à son arrivée ; aucun faux arrêt |
| T40 | Premier démarrage, retrait de la veille pas encore dans l'historique | Pic = equity (4 000) ; bilan « DD en attente » ; aucun faux arrêt |
| T41 | Bonus de 1 000, puis bonus retiré | Traités comme un dépôt et un retrait (lignes `SOLDE`), pas d'arrêt |
| T42 | Changement de compte avec `InpResetHalt` laissé à `true` | Marque `rst` sans numéro de compte ; l'autre compte reste arrêté (« sans effet sur le compte 7000001 ») ; `false` puis `true` le réarme |
| T43 | Démarrage refusé sur un autre graphique pendant qu'une instance active tient la position | La notification ne dit plus que la position est abandonnée |
| T44 | Redémarrage après l'entrée du jour, déjà fermée au stop (16/04/2024) | Pas de ligne `REFUS` ; onglet Experts : « entree du jour deja faite avant ce demarrage » |
| T45 | Instance active retirée (verrou libéré à 00:10) | Relais à 00:10, dans la minute, notifié |
| T46 | Devise ajoutée à `InpNewsCurrencies` par un changement de paramètre | Annonces rechargées : `REFUS` pour l'annonce GBP |
| T47 | Date BCE ajoutée avec une année trop petite (2027.03.09 pour 2028.03.09) | Démarrage refusé : date hors de l'ordre |
| T48 | Fichier d'état illisible et copie `.bak` impossible | Notification « copie ... impossible, erreur 5004 », arrêt par prudence |

## 4. Non-régression de la logique de trading

Les trois variantes ont été relancées avec la v2.03 finale sur 2008-01-01 → 2025-11-29 : C6 (défaut), C8 et C10.
Voir `../parite/emulateur_runs_v203.txt`. Leurs fichiers de trades sont **identiques octet pour octet** à ceux de
la v2.02, et ceux de C6 à la référence de la v2.00 (`cmp`). Les trois profils `.set` chargés dans l'émulateur
(octobre 2025) donnent les mêmes 22 trades, aux mêmes heures et dans le même sens ; seuls les volumes changent. La
parité avec le simulateur Python reste donc valable (`../parite/LISEZMOI.md`).

## 5. Historique des défauts trouvés par ces tests

La v2.02 corrige les constats de la première revue indépendante, la v2.03 ceux des deuxième et troisième revues.
Le détail est dans `docs/REVUE.md`.

Défauts corrigés en v2.01 :

| Défaut (v2.00) | Effet | Correction |
|---|---|---|
| Journal ouvert en `FILE_READ \| FILE_WRITE` sans `FileSeek` | Dans MT5, le fichier s'ouvre au début sans être tronqué. À chaque redémarrage, le journal écrasait ses premières lignes et laissait des restes de l'ancien contenu | Testeur : journal neuf à chaque passe. Réel : positionnement en fin de fichier, en-tête seulement si le fichier est vide |
| Détail des décisions contenant des virgules | Une ligne du CSV comptait plus de 5 colonnes | Les virgules du détail sont remplacées par des points-virgules ; format `cle=valeur` |
| Export des trades seulement dans `OnTester` | Aucun fichier pour suivre la démo | Export en réel après chaque clôture, chaque jour et à l'arrêt de l'EA |
| Émulateur : `FILE_READ \| FILE_WRITE` ouvert en mode ajout | Masquait le premier défaut | Émulateur aligné sur MT5, avec ajout de `FileSeek`, `FileSize`, `FileTell` et `HistoryDealSelect` |
