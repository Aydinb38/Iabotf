# CHANGELOG — IABot_Scalper

Chaque version est identifiée par son numéro (`#property version` de l'EA) et par le commit qui l'a publiée.
Toute modification du code ou des réglages par défaut crée une **nouvelle stratégie**, à revalider sur des données
postérieures au 2026-12-11 (`docs/SPEC.md` §3.5).

## v2.03 — 2026-12-14 (EA : commit 9261716, sha256 `924a20e8…c24d5`) : corrections des deuxième et troisième revues et des vérifications

Détail des constats et de leurs corrections : `docs/REVUE.md` §5 à §8. **Les trades sont identiques à ceux des
v2.00, v2.01 et v2.02** : les corrections touchent le fonctionnement en démo et en réel (solde, verrou,
redémarrages, notifications), pas la logique de trading.

**À savoir avant de remplacer une v2.02 déjà installée :**
- **Remplacez toutes les instances en même temps.** Le battement du verrou d'instance est désormais en heure GMT,
  au lieu de l'heure locale du PC. Une instance v2.02 et une instance v2.03 sur le même compte se jugeraient mal :
  l'une pourrait prendre le relais de l'autre alors qu'elle tourne encore.
- Les noms des fichiers et des variables globales ne changent pas : le pic et un éventuel arrêt de sécurité de la
  v2.02 sont repris.
- **`InpResetHalt` ne vaut plus qu'une fois.** Laissé à `true`, il ne réarme plus à chaque redémarrage ; l'EA le
  signale. Pour réarmer de nouveau : `false`, puis `true`. Après un changement de compte, laissé à `true`, il ne
  réarme pas l'autre compte.
- **EURUSD seulement.** En démo et en réel, l'EA refuse de démarrer sur un symbole dont le nom ne contient pas
  `EURUSD`. Un suffixe du courtier (`EURUSD.a`) est accepté.
- **Un seul terminal par compte** (`docs/GUIDE_INSTALLATION.md` §5) : le verrou ne voit pas un second terminal.
- **Pas de dépôt ni de retrait juste avant la mise à jour.** Au premier démarrage, la v2.03 prend une référence du
  solde. Une opération en cours à cet instant est oubliée ou comptée deux fois sur le pic : faux arrêt de sécurité
  dans la minute, ou drawdown effacé. Avant : vérifiez que la dernière opération figure dans le solde et dans
  l'onglet `Historique`, et notez le pic (ligne `peak` du fichier `_etat.csv`, que la v2.03 réécrit dès son
  démarrage). Après : vérifiez que le pic affiché au démarrage (onglet `Experts`) est celui-là, décalé seulement
  par les lignes `SOLDE` (`docs/GUIDE_INSTALLATION.md` §5).

**EA :**
- **Solde contrôlé contre l'historique.** L'EA garde une référence : le solde (crédit compris) au premier
  démarrage ou au réarmement, enregistrée avec le pic. Le solde doit être égal à cette référence plus les deals datés
  d'après. Sinon (dépôt ou retrait pas encore dans l'historique, ou l'inverse), l'EA ne relève pas le pic, ne décide
  aucun arrêt et n'entre pas ; il prévient après 10 minutes. Un écart stable pendant 24 heures est traité comme un
  dépôt ou un retrait, avec les dépôts et retraits faits pendant l'attente, puis une nouvelle référence est
  enregistrée. Le début de l'écart est enregistré : un redémarrage ne relance pas les 24 heures. Avant une entrée,
  si le solde n'est pas encore expliqué (le plus souvent juste après une clôture : modules 1 et 2 activés, la jambe
  2 entre à la minute où la 1 sort), l'EA réessaie pendant 2 s au plus avant de refuser.
- **Dépôts et retraits du week-end vus.** L'historique est lu jusqu'à sa fin, et non plus jusqu'à la dernière
  cotation reçue, qui reste bloquée au vendredi soir. Un dépôt du dimanche n'est plus compté deux fois, un retrait
  du dimanche n'est plus pris pour une perte.
- **Pic décalé en proportion** de l'equity. Un retrait pendant un drawdown ne fait plus monter le drawdown en %.
- **Nouvel état** (premier démarrage, état perdu, réarmement) : pic = equity et référence prise à cet instant ; une
  opération encore en transit y est déjà comprise. **État d'une version précédente** : les dépôts et retraits déjà
  visibles sont reportés sur le pic, puis la référence est prise.
- **Relais d'instance.** L'instance passive qui prend le relais relit l'état (arrêt de sécurité, pic) au lieu de
  garder celui de son démarrage, ouvre le journal et le notifie avec son profil de risque. Une instance passive
  n'écrit plus dans le journal. Un battement figé n'est tenu pour abandonné qu'au second constat. Relais dans la
  minute si l'instance active est retirée, au bout de 4 à 5 minutes si elle se tait sans s'arrêter.
- **Fichier d'état** écrit à part, puis remplacé : une coupure pendant l'écriture laisse l'ancien intact.
  Illisible : copie `_etat.bak` si elle peut être écrite (sinon la notification le dit), ligne `ANOMALIE`,
  notification et arrêt de sécurité par prudence.
- **Notifications** : 255 caractères au plus (MT5 refuse les messages plus longs) ; une seule par position et par
  motif (stop absent, clôture impossible, position sans module). Nouvelles notifications : fermeture d'urgence
  d'une position sans stop (avec « AVANT la duree minimale » si elle a moins de 330 s), position de l'EA sans
  module libre (souvent un second terminal), `InpResetHalt` laissé à `true`, démarrage refusé (paramètre ou
  symbole), modèle appliqué au graphique avec une position ouverte.
- **Onglet Experts** : les lignes `ERREUR_ORDRE`, `ANOMALIE` et `ATTENTION` du journal y sont aussi affichées.
- **Entrée manquée** : la ligne `REFUS` donne le vrai motif (jour exclu, démarrage ou relais après l'heure d'entrée,
  entrée manquée), et n'est plus écrite les jours sans entrée prévue.
- **Dates BCE ajoutées** : après 2027.12.16 et dans l'ordre. Une date hors de cet ordre, ou à plus d'un an de la
  précédente (faute sur l'année), empêche le démarrage.
- **Export** : risque initial (`risk_money`) calculé au cours d'entrée au lieu du cours du jour (compte en EUR) ;
  export retenté chaque minute tant qu'il échoue (fichier ouvert dans un tableur).
- **Changement de symbole ou de compte** : l'état et l'export restent ceux du contexte chargé.

**Troisième revue** (`docs/REVUE.md` §6 ; scénarios T37 à T48 de `reports/fumee/scenarios_v203.txt`) :
- **Arrêt de sécurité (bloquant, défaut présent depuis la v2.02)** : le stop manquant est reposé et la sortie
  d'urgence d'une position sans stop reste active pendant l'arrêt. Le 30/11/2011, avec quatre cotations par minute,
  la position sortait à 15:05:30 pour -102,60 (reproduction de la revue, non archivée) ; après cette correction, à
  15:01:00 pour -46,35 (T37 au commit 04e7041). Depuis la vérification ciblée (sortie d'urgence à chaque cotation),
  elle sort pendant l'arrêt à 15:00:22 pour -22,30 avec une cotation par seconde (T37b) ; avec quatre cotations
  par minute, à 15:00:30 pour -47,35, au plus haut de la minute, avant que cette perte ne déclenche l'arrêt (T37c).
- **Sortie d'urgence impossible** (Algo Trading coupé, rejet) : notifiée tout de suite, avec « AUCUN STOP chez le
  courtier : la fermer a la main » (T38). Les messages d'arrêt de l'EA et de démarrage refusé comptent aussi les
  positions sans stop, comme le rappel « ARRETE », envoyé pendant l'arrêt de sécurité tant qu'une position de l'EA
  reste ouverte : au plus tôt une heure après la notification d'arrêt, puis toutes les heures, et dès la reprise
  après un redémarrage (T37b). La notification qui déclenche l'arrêt ne donne que le nombre de positions ouvertes.
- **Opération de solde en transit plus de 10 minutes** : elle n'est plus prise comme référence avant 24 heures, donc
  plus comptée deux fois à son arrivée (faux arrêt sur un dépôt en retard de 15 min, T39).
- **Premier démarrage avec un retrait en transit** : pic = equity, et non plus equity + retrait (faux drawdown, T40).
- **Bonus** : traités comme les dépôts et retraits (T41). Les corrections de solde restent dans le résultat.
- **Bilan quotidien et panneau** : « DD en attente » tant que le solde n'est pas expliqué par l'historique.
- **`InpResetHalt`** : la marque du réarmement déjà fait ne dépend plus du compte ; laissé à `true`, le paramètre ne
  réarme pas un autre compte (T42). Les notifications de réarmement citent le compte.
- **Démarrage refusé** : une position gérée par une instance active sur un autre graphique n'est plus annoncée comme
  abandonnée (T43).
- **Redémarrage après l'entrée du jour** : plus de ligne `REFUS` à tort (T44).
- **Changement de `InpNewsCurrencies`** sans redémarrer le terminal : annonces rechargées (T46).
- **Dates BCE ajoutées** : dans l'ordre (T47). **Copie `.bak`** : son échec est signalé (T48).

**Vérification ciblée des corrections** (`docs/REVUE.md` §7 ; scénarios T49 à T59) :
- **Référence du solde enregistrée** (3 constats importants). Elle remplace l'heuristique de l'« historique
  archivé », qui n'était gardée qu'en mémoire. Un redémarrage, un changement de paramètre ou un relais pendant une
  opération en transit ne provoquent plus de faux arrêt et n'effacent plus le drawdown (T49, T50, T55, T59). Deux
  opérations proches, un retrait visible dans l'historique avant le solde, un dépôt arrivé avec des frais : chacun
  est reporté une seule fois sur le pic (T51 à T53). Un écart durable n'impose qu'une attente de 24 h (T57).
- **Sortie d'urgence à chaque cotation**, au lieu d'une fois par minute : le 30/11/2011, avec une cotation par
  seconde, sortie à 15:00:22 pour -22,30, pour un risque prévu de 21,85 (T37b ; calcul du risque :
  `docs/REVUE.md` §7.1). Le gain dépend de la fréquence des cotations : avec quatre par minute, sortie à 15:00:30
  pour -47,35, au plus haut de la minute, contre -46,35 à 15:01:00 avec l'ancien contrôle (T37 au commit
  04e7041) : aucun gain dans cet exemple à cette densité, la perte est même plus forte de 1,00.
- **Messages.** Position sans stop au changement de compte ou à l'arrêt de l'EA : « poser un stop a la main ou
  relancer l'EA (fermeture apres 5 min 30) » (T38, T58). Drawdown « en attente » au relais pendant un écart (T55).
  Pendant l'arrêt de sécurité, la notification d'écart ne promet plus la reprise des entrées (T56).
- **Documents** : GUIDE §5 et §7, SURVEILLANCE §5-6 décrivent l'attente, l'écart durable, les cas rares et la
  conduite à tenir devant une position sans stop.

**Contre-vérification adversariale** (`docs/REVUE.md` §8 ; scénarios T60 à T64) :
- **Opérations pendant une attente de 24 heures** (important) : reportées sur le pic avec l'écart. Avant, un retrait
  de 1 000 fait pendant l'attente provoquait un faux arrêt de sécurité, et un dépôt effaçait le drawdown (T60).
- **Attente enregistrée** : début, valeur de l'écart et alerte envoyée sont gardés dans les variables globales. Un
  redémarrage, un changement de paramètre ou un relais ne relancent plus l'alerte ni les 24 heures ; l'alerte donne
  la durée réelle de l'écart (T61, T50).
- **Référence prise dans la seconde de l'entrée** : l'entrée du jour est refusée, au lieu d'un écart parasite égal à
  la commission puis d'un jour sans entrée (T62).
- **Sortie d'urgence après une réinitialisation** : les positions sans stop sont comptées dès l'activation, et non à
  la minute suivante (T63).
- **Pas de seconde entrée** après un redémarrage ou un relais pendant la minute d'entrée, quand l'entrée du jour a
  déjà été faite puis fermée (défaut ancien, T64).
- **Ligne de démarrage** : « pic d'equity … (reference du solde : …) » au lieu de « (suivi depuis le …) ».
- **Non retenu** : le rafraîchissement quotidien de la référence (raison : `docs/REVUE.md` §8.2). Limite
  documentée (GUIDE §5).

**Outils :**
- `surveillance.py suivi` : la règle du drawdown (critère 2) est calculée en R au risque du profil, comme la
  simulation. Les dépôts et retraits ne la faussent plus ; le drawdown en argent n'est plus qu'affiché. Nouvelle
  anomalie « journal coupé » si des trades de l'export n'ont pas de ligne `ENTREE`.
- `validation.py` : plus de trades sautés par défaut (`--skip 0`) : avec des tirages de longueur fixe, sauter des
  trades abaissait un peu le drawdown simulé. Alerte de commission alignée sur Fusion (4,5 × le cours EURUSD par
  lot).
- Garde du holdout étendue à tous les chargeurs de prix (`data.py`), à `spread_profile.py` (`--fin`,
  `--autoriser-holdout`) et à `scan.py` (`--avec-holdout`).
- `genere_sets.py` : la version écrite en tête des profils est lue dans l'EA (`#property version`). Profils
  régénérés : seul l'en-tête change (v2.03).
- `set_vers_args.py` (nouveau) : convertit un profil `.set` en options `--set` de l'émulateur.

**Tests et rapports** (`reports/fumee/`) : le script des scénarios donne à la fin le bilan de chaque run (code
retour, messages ASan/UBSan), compare l'export de T2 à `export_trades_reel.csv` octet pour octet, affiche l'alerte
de T50 et ajoute une correction de solde (T41b, comptée dans le résultat). T2b repart d'un dossier vide ; les runs
de T8 s'appellent t8a, t8b et t8c. Nouveau script `profils_set_v203.sh` : les trois profils chargés dans
l'émulateur, comparés entre eux (heures, sens, prix, stop, tp, R, motif de sortie) et à un run sans paramètre
(sortie `profils_set_v203.txt`). `reports/parite/emulateur_runs_v203.txt` : l'en-tête indique le binaire utilisé
(`emu`, compilation optimisée, sans instrumentation).

**Émulateur** (`tools/mql5emu`) : week-end sans cotation avec minuteur (`--idle-timer`), retard de l'historique
(`--balance-lag`, `--close-deal-lag-ms`), variables globales posées en cours de run (`--gv-at`), compte changé à
l'arrêt (`--deinit-login`), suffixes de symbole, dépôt initial inscrit dans l'historique, `OnDeinit` appelé après un
échec d'`OnInit`. Troisième revue : opérations de compte typées, avec ou sans retard de l'historique (`--acct-op`,
`--hist-deal`), crédit du compte, phase du minuteur (`--timer-phase`), changement de paramètre en cours de run
(`--reinit-at`). Vérification ciblée : cotations fines (`--fine-ticks N`, N cotations par tranche de 15 s) et
`--from` / `--stop-at` à la seconde. Contre-vérification : prix des cotations fines normalisés (plus de cotation en
double), `--to` à la seconde.

**Statistiques :** Monte Carlo sans trade sauté : drawdown p95 de 10,6 % par blocs (au lieu de 10,4 %) et 6,6 % en
tirage indépendant. Verdict inchangé : **NON VALIDÉ**.

## v2.02 — 2026-12-13 (commit c3a09e2) : corrections de la revue indépendante

Détail des 34 constats et de leurs corrections : `docs/REVUE.md`. **Les trades sont identiques à ceux de la v2.00
et de la v2.01** : les corrections ne changent rien en fonctionnement normal.

**À savoir avant de remplacer une v2.01 déjà installée :**
- **Noms de fichiers changés.** L'EA écrit désormais `IABot_Scalper_<symbole>_<magic>_<login>_trades.csv`,
  `..._log.csv` et `..._etat.csv` en réel, et `..._tester_...` dans le testeur. Les anciens fichiers de la v2.01 ne
  sont plus mis à jour, et le journal repart vide. Pour la surveillance, ne mélangez pas l'ancien et le nouveau
  journal.
- **Clés des variables globales changées** (numéro de compte ajouté). Le pic d'equity et un éventuel arrêt de
  sécurité de la v2.01 **ne sont pas repris**. Si la v2.01 était arrêtée, analysez la cause avant d'installer la
  v2.02 (`docs/SURVEILLANCE.md` §5).
- **Profil Dynamique** : perte du jour maximale ramenée de 3 % à 2 %, comme les deux autres profils. Rechargez le
  `.set`.

**EA :**
- fichiers séparés entre testeur et réel, et entre comptes ;
- dépôts et retraits reconnus (le pic est décalé, ligne SOLDE) ;
- en réel, un dépassement du drawdown doit se confirmer pendant 30 s (ligne ATTENTION) ;
- arrêt de sécurité préventif si une seule perte au stop suffirait à atteindre le seuil ;
- l'arrêt ne ferme jamais une position de moins de 330 s, retente chaque minute et notifie au plus une fois par
  heure ;
- état durable : variables globales écrites sur disque et copiées dans un fichier d'état ;
- positions de l'EA rattachées par commentaire ou par heure d'ouverture, sinon fermées dès la durée minimale ;
- une seule instance active par compte, symbole et magic (les autres restent passives) ;
- horloge du serveur contrôlée avant chaque entrée ; ligne « entrée manquée » ;
- dates BCE supplémentaires lues strictement ; fin de la liste BCE vérifiée chaque jour ;
- clôture partielle ou différée suivie jusqu'au bout ;
- en netting, aucune entrée si une position est déjà ouverte sur le symbole ;
- notification si l'EA est retiré avec une position ouverte.

**Outils :**
- bootstrap par blocs de 60 trades et t de Newey-West (`validation.py`, `surveillance.py`) ;
- `surveillance.py suivi` :
  - ne lit que la partie du journal qui correspond à l'export ;
  - code 2 pour les fichiers inattendus et les anomalies ;
  - options `--devise-compte` et `--entree-attendue` ;
- les fichiers de prix du holdout ne sont plus lus sans autorisation explicite.

**Statistiques :** t corrigé 1,79 (au lieu de 2,53) ; 5 portes sur 11 échouent ; drawdown Monte Carlo p95 10,4 %
au lieu de 6,5 %. Verdict inchangé : **NON VALIDÉ**.

## v2.01 — 2026-12-13 (commit c97a13e) : suivi en réel

- Export des trades après chaque clôture, chaque jour et à l'arrêt de l'EA.
- Bid, ask et prix exécuté de chaque ordre notés au journal des décisions (mesure du coût réel).
- Journal complété au redémarrage, au lieu d'être écrasé.
- Trades identiques à ceux de la v2.00.

## v2.00 — 2026-12-13 (commit dc7ba8f) : candidat C6 par défaut

- Vente EURUSD de 13:45 à 14:00, heure de Francfort (14:00-14:15 avant le 01/07/2016), sortie à l'heure, stop de
  3 σ.
- Jours de décision BCE exclus (table de dates intégrée et calendrier MT5 en réel), ainsi que les jours fériés
  TARGET et la période du 24/12 au 02/01.
- Aucun ordre à 08:30 New York (options C8 et C10, désactivées par défaut).
- Commission calculée sur le notionnel en USD.
- Parité exacte avec le simulateur de la validation pour C6 et C8.

## v1.00 — 2026-12-12 (commits 377b22f à 0a5195e) : infrastructure

- Modules intrajournaliers à heures fixes, configurables (fuseaux de New York, Londres, Francfort et Tokyo).
  Réglages par défaut provisoires, antérieurs au choix de C6.
- Fuseaux horaires et heures d'été (dont la règle américaine d'avant 2007), taille par le risque, exécution
  robuste, garde-fous.
- Garde netting, pas d'entrée si la sortie tombe après la clôture du vendredi.
- Parité avec le simulateur des modules à heures fixes (196 trades sur 196).

## Suivi de la démo

À remplir chaque trimestre (`docs/SURVEILLANCE.md` §2.4). Les chiffres viennent de `outils/surveillance.py suivi`
et de `outils/validation.py`, lancés sur l'export cumulé du compte de démo. Aucune conclusion avant 200 trades.

| Date | Version | Trades (cumul) | Coût mesuré (pb / aller-retour) | Effet brut (pb) | Somme des R | Verdict de `suivi` | Remarques |
|---|---|---:|---:|---:|---:|---|---|
| | | | | | | | |
