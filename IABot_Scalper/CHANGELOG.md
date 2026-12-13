# CHANGELOG — IABot_Scalper

Chaque version est identifiée par son numéro (`#property version` de l'EA) et par le commit qui l'a publiée.
Toute modification du code ou des réglages par défaut crée une **nouvelle stratégie**, à revalider sur des données
postérieures au 2026-12-11 (`docs/SPEC.md` §3.5).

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
