# CHANGELOG — IABot_Scalper

Chaque version est identifiée par son numéro (`#property version` de l'EA) et par le commit qui l'a publiée.
Toute modification du code ou des réglages par défaut crée une **nouvelle stratégie**, à revalider sur des données
postérieures au 2026-12-11 (`docs/SPEC.md` §3.5).

## v2.03 — 2026-12-13 : corrections des deuxième et troisième revues

Détail des constats et de leurs corrections : `docs/REVUE.md` §5 à §7. **Les trades sont identiques à ceux des
v2.00, v2.01 et v2.02** : les corrections touchent le fonctionnement en démo et en réel (solde, verrou,
redémarrages, notifications), pas la logique de trading.

**À savoir avant de remplacer une v2.02 déjà installée :**
- **Remplacez toutes les instances en même temps.** Le battement du verrou d'instance est désormais en heure GMT,
  au lieu de l'heure locale du PC. Une instance v2.02 et une instance v2.03 sur le même compte se jugeraient mal :
  l'une pourrait prendre le relais de l'autre alors qu'elle tourne encore.
- Les noms des fichiers et des variables globales ne changent pas : le pic et un éventuel arrêt de sécurité de la
  v2.02 sont repris.
- **`InpResetHalt` ne vaut plus qu'une fois.** Laissé à `true`, il ne réarme plus à chaque redémarrage ; l'EA le
  signale. Pour réarmer de nouveau : `false`, puis `true`.
- **EURUSD seulement.** En démo et en réel, l'EA refuse de démarrer sur un symbole dont le nom ne contient pas
  `EURUSD`. Un suffixe du courtier (`EURUSD.a`) est accepté.
- **Un seul terminal par compte** (`docs/GUIDE_INSTALLATION.md` §5) : le verrou ne voit pas un second terminal.

**EA :**
- **Solde contrôlé contre l'historique.** Tant que le solde n'est pas expliqué par l'historique des deals (dépôt ou
  retrait pas encore arrivé dans l'historique), l'EA ne relève pas le pic, ne décide aucun arrêt et n'entre pas.
  Un écart figé pendant 10 minutes (historique archivé ou incomplet) devient la référence, avec une ligne
  `ATTENTION`. Juste après sa propre clôture, l'EA attend jusqu'à 2 s que l'historique rattrape le solde avant de
  refuser une entrée (modules 1 et 2 activés : la jambe 2 entre à la minute où la 1 sort).
- **Dépôts et retraits du week-end vus.** L'historique est lu jusqu'à sa fin, et non plus jusqu'à la dernière
  cotation reçue, qui reste bloquée au vendredi soir. Un dépôt du dimanche n'est plus compté deux fois, un retrait
  du dimanche n'est plus pris pour une perte.
- **Pic décalé en proportion** de l'equity. Un retrait pendant un drawdown ne fait plus monter le drawdown en %.
- **Nouvel état** (premier démarrage, ou état perdu) : les opérations de solde sont suivies depuis une heure avant
  le démarrage, pour compter un retrait déjà dans le solde mais arrivé plus tard dans l'historique.
- **Relais d'instance.** L'instance passive qui prend le relais relit l'état (arrêt de sécurité, pic) au lieu de
  garder celui de son démarrage, ouvre le journal et le notifie avec son profil de risque. Une instance passive
  n'écrit plus dans le journal. Un battement figé n'est tenu pour abandonné qu'au second constat.
- **Fichier d'état** écrit à part, puis remplacé d'un coup. Illisible : copie `_etat.bak`, ligne `ANOMALIE`,
  notification et arrêt de sécurité par prudence.
- **Notifications** : 255 caractères au plus (MT5 refuse les messages plus longs) ; une seule par position et par
  motif (stop absent, clôture impossible, position sans module). Nouvelles notifications : fermeture d'urgence
  d'une position sans stop (avec « AVANT la duree minimale » si elle a moins de 330 s), position de l'EA sans
  module libre (souvent un second terminal), `InpResetHalt` laissé à `true`, démarrage refusé (paramètre ou
  symbole), modèle appliqué au graphique avec une position ouverte.
- **Onglet Experts** : les lignes `ERREUR_ORDRE`, `ANOMALIE` et `ATTENTION` du journal y sont aussi affichées.
- **Entrée manquée** : la ligne `REFUS` donne le vrai motif (jour exclu, démarrage ou relais après l'heure d'entrée,
  entrée manquée), et n'est plus écrite les jours sans entrée prévue.
- **Dates BCE ajoutées** : une date à plus d'un an de la précédente (faute sur l'année) est refusée.
- **Export** : risque initial (`risk_money`) calculé au cours d'entrée au lieu du cours du jour (compte en EUR) ;
  export retenté chaque minute tant qu'il échoue (fichier ouvert dans un tableur).
- **Changement de symbole ou de compte** : l'état et l'export restent ceux du contexte chargé.

**Outils :**
- `surveillance.py suivi` : la règle du drawdown (critère 2) est calculée en R au risque du profil, comme la
  simulation. Les dépôts et retraits ne la faussent plus ; le drawdown en argent n'est plus qu'affiché. Nouvelle
  anomalie « journal coupé » si des trades de l'export n'ont pas de ligne `ENTREE`.
- `validation.py` : plus de trades sautés par défaut (`--skip 0`) : avec des tirages de longueur fixe, sauter des
  trades abaissait un peu le drawdown simulé. Alerte de commission alignée sur Fusion (4,5 × le cours EURUSD par
  lot).
- Garde du holdout étendue à tous les chargeurs de prix (`data.py`), à `spread_profile.py` (`--fin`,
  `--autoriser-holdout`) et à `scan.py` (`--avec-holdout`).

**Émulateur** (`tools/mql5emu`) : week-end sans cotation avec minuteur (`--idle-timer`), retard de l'historique
(`--balance-lag`, `--close-deal-lag-ms`), variables globales posées en cours de run (`--gv-at`), compte changé à
l'arrêt (`--deinit-login`), suffixes de symbole, dépôt initial inscrit dans l'historique, `OnDeinit` appelé après un
échec d'`OnInit`.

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
