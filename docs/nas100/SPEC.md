# SPEC — IABot NAS100 (scalping intrajournalier du Nasdaq 100 sur MT5)

> Document écrit **avant** tout test (règle d'or n° 3 : l'hypothèse précède la mesure).
> Les sections 1 à 3 ont été rédigées le 15/12/2026 avant la première ligne de backtest ;
> la section 4 (conception retenue) est complétée après le tri des candidats, avec renvoi au journal des essais.

## 1. Cadre

| Élément | Choix (carte blanche de l'utilisateur) |
|---|---|
| Marché | Nasdaq 100 en CFD sur MetaTrader 5 (symboles courtiers : USTEC, NAS100, US100, USTECH…) |
| Style | Scalping / intrajournalier : positions de quelques minutes à quelques heures, **aucune position gardée la nuit** |
| Unité de temps | Signaux à la clôture des bougies M1, exécution au marché à l'ouverture suivante, SL/TP posés chez le courtier |
| Horaires | Séance au comptant américaine 09:30–16:00 New York (écart le plus serré, volatilité la plus forte) |
| Coûts modélisés | Écart réel du flux (1,4 pt en séance, 3,4 pts hors séance, mesuré sur ticks 2021-2026) + glissement |
| Données | CFD M1 2011 → nov. 2026 (5,3 M de bougies), ticks achat/vente 2021-05 → 2026-05, contrat à terme NQ et ES pour contre-épreuve |
| Découpage | Exploration 2011–2018 · hors échantillon glissant 2019 → 06/2025 · **holdout 07/2025 → 11/2026 touché une seule fois** |
| Paramètres | Sans unité (en % du prix, en volatilité, en minutes) : jamais en points fixes, l'indice est passé de 2 200 à 26 000 |

## 2. Hypothèses (écrites avant test)

Chaque hypothèse a un **mécanisme économique**, une règle testable et au plus 5 paramètres optimisables.
Un candidat est abandonné s'il n'a pas d'avantage **brut** nettement supérieur au coût d'un aller-retour sur la période d'exploration.

### C1 — Momentum hors « bande de bruit » (journées directionnelles)
- **Mécanisme** : quand l'indice s'écarte de l'ouverture plus que d'habitude à cette heure-là, les flux de couverture
  (gamma des teneurs de marché d'options, rééquilibrage des ETF à effet de levier, suiveurs de tendance) poussent dans
  le même sens jusqu'à la clôture (Baltussen, Da, Lammers, Martens 2021 ; Zarattini, Aziz, Barbon 2024).
- **Règle** : σ(m) = moyenne sur les 14 séances précédentes de |cours(m)/ouverture − 1| ;
  bande haute = max(ouverture, clôture veille) × (1 + k·σ(m)), bande basse = min(…) × (1 − k·σ(m)).
  Achat si clôture au-dessus de la bande haute, vente si sous la bande basse ; sortie quand le cours repasse le niveau
  suiveur (bande ou moyenne de séance) ; tout est soldé avant 16:00.
- **Paramètres** : k (0,8–1,5), pas de décision P (1, 5, 15, 30 min), niveau suiveur (bande / moyenne), heure de première entrée, stop de protection.
- **Attendu si l'hypothèse est vraie** : espérance nette positive, peu de trades (≈ 1/jour), gains concentrés sur les grosses journées.

### C2 — Cassure du range d'ouverture
- **Mécanisme** : les premières minutes concentrent le flux d'ordres de la nuit ; la sortie du range d'ouverture donne
  le sens de la journée (Zarattini & Aziz 2023).
- **Règle** : range des N premières minutes ; entrée à la clôture M1 hors du range (ou dans le sens de la première
  bougie) ; stop sur le côté opposé ; sortie à l'objectif (multiple du risque) ou à 15:59.
- **Paramètres** : N (5, 15, 30, 60), mode d'entrée, objectif en R, heure limite d'entrée.

### C3 — Momentum de fin de séance
- **Mécanisme** : couvertures de fin de journée et rééquilibrage des ETF à levier : le rendement depuis la veille prédit
  celui de la dernière demi-heure (Gao, Han, Li, Zhou 2018 ; Baltussen et al. 2021).
- **Règle** : à 15:30 (ou 15:00, 15:45), position dans le sens du rendement clôture veille → maintenant, sortie 15:59.
- **Paramètres** : heure d'entrée, seuil minimal du mouvement, variable de signal.

### C4 — Retour à la moyenne en milieu de séance
- **Mécanisme** : entre 11:30 et 14:00 le volume baisse, les excès sans nouvelle sont repris par les fournisseurs de liquidité.
- **Règle** : hors journée directionnelle (cours dans la bande de bruit), contre-pied des écarts de plus de z écarts-types
  à la moyenne de séance, objectif = moyenne, stop au-delà, sortie au temps.
- **Paramètres** : z, fenêtre horaire, horizon maximal, stop.

### C5 — Scalping de repli dans la tendance du jour
- **Mécanisme** : même moteur que C1, mais on entre sur les replis de quelques minutes plutôt que sur la cassure :
  meilleur prix d'entrée, stop serré, plusieurs trades par jour — la forme « scalping » de l'avantage C1.
- **Règle** : journée en état directionnel (au-delà de la bande, du bon côté de la moyenne de séance) ; achat après un
  repli de x·σ sur M1/M5 ; objectif = retour au dernier extrême ou multiple du risque ; stop en volatilité ; nombre maximal de trades par jour.
- **Paramètres** : profondeur du repli, stop, objectif, nombre maximal de trades, fenêtre horaire.

### C6 — Dérive nocturne à l'ouverture européenne (témoin)
- **Mécanisme** : Boyarchenko, Larsen, Whelan (2020) : l'essentiel de la prime actions est gagné vers 02:00–03:00 New York.
- **Règle** : achat 02:00, vente 03:00. **Attendu** : avantage brut inférieur à l'écart hors séance (3,4 pts) → non exploitable en CFD ; mesuré une fois pour le documenter.

### C7 — Filtre appris (« IA »)
- **Idée** : un modèle statistique (régression logistique ou arbres boostés) apprend, sur le passé seulement, quelles
  occurrences des signaux C1/C5 réussissent (heure, force du mouvement, volatilité, écart d'ouverture, tendance des jours précédents).
- **Condition d'adoption** : il n'est gardé que s'il améliore le résultat **hors échantillon** en marche avant ;
  sinon il est écarté et le rapport le dit. Poids figés, embarqués en MQL5 pur (aucune dépendance externe).

## 3. Règles de mesure (fixées avant test)

- Exécution : décision à la clôture d'une bougie M1, ordre au marché à l'ouverture suivante ; achat au cours vendeur
  (cours acheteur + écart de la minute), vente au cours acheteur. Stop touché si le plus bas (long) ou le plus haut + écart
  (short) l'atteint ; exécution au stop, ou à l'ouverture si l'ouverture le dépasse. Si stop et objectif sont dans la
  même bougie : le stop d'abord (hypothèse défavorable).
- Résultats en points de base du prix et en multiples du risque ; coûts toujours déduits ; glissement de base 0,25 pt par ordre au marché, 0,5 pt sur stop.
- Jours exclus : jours fériés américains et clôtures anticipées (séances incomplètes).
- Chaque configuration évaluée est comptée dans `research/nas100/essais.csv` (entrée du Deflated Sharpe Ratio).
- Seuils de validation : ceux de `docs/nas100/REGLES.md` (§8.4), non négociables.

## 4. Conception retenue — C1G « momentum de séance confirmé par l'écart d'ouverture »

Retenue après le tri des candidats (journal §1) : C2, C4, C5, C6 et C7 sont abandonnés, C3 est trop faible seul.
Cette section est la **référence unique** : le moteur de recherche (`tools/nas100/engine.py`) et l'Expert Advisor
(`MQL5/Experts/IABot/IABot_NAS100.mq5`) l'appliquent tous les deux, et leur équivalence est vérifiée trade par trade
(`tools/nas100/compare_emu.py`).

### 4.1 Définitions

Heure de New York. Une bougie M1 est repérée par son heure d'ouverture ; la « bougie t » (t = 0 … 389) couvre la minute
qui commence t minutes après 09:30. Le « contrôle tt » a lieu à la clôture de la bougie tt − 1, soit tt minutes après 09:30.

| Grandeur | Définition |
|---|---|
| Cours reporté | Une minute sans cotation prend comme ouverture, haut, bas et clôture la dernière clôture connue |
| Séance complète | Au moins 380 bougies M1 réellement cotées entre 09:30 et 15:59 |
| O | Ouverture de la bougie 09:30 du jour (si elle manque : dernière clôture connue avant 09:30) |
| PC | Clôture (reportée) de la bougie 15:59 de la dernière séance complète **précédente** |
| σ(t) | Moyenne, sur les N dernières séances complètes **strictement antérieures**, de \|clôture reportée(t) / O de cette séance − 1\| |
| dv | σ(389) : mouvement typique entre l'ouverture et la clôture |
| g | Écart d'ouverture normalisé : (O / PC − 1) / dv |
| Jour négociable | Lundi à vendredi hors jours fériés de la Bourse de New York et hors clôtures anticipées à 13:00, d'après un **calendrier par règles** (connu à l'avance), et N séances complètes disponibles |
| Sens du jour | Achats seulement si g ≥ g_min ; ventes seulement si g ≤ −g_min ; sinon **aucun trade ce jour-là** |
| UB(tt), LB(tt) | Bandes de bruit au contrôle tt : O × (1 + k·σ(tt − 1)) et O × (1 − k·σ(tt − 1)) |
| A(tt) | Moyenne de séance : moyenne de (haut + bas + clôture) / 3 des bougies 0 à tt − 1 (cours reportés) |
| C(tt) | Clôture (reportée) de la bougie tt − 1 |

### 4.2 Règles

1. **Contrôles** toutes les 30 minutes : tt = 30, 60, …, 360 (10:00 à 15:30).
2. **Entrée**, aux contrôles tt = 30 à 330 (10:00 à 15:00), si aucune position n'existait à ce contrôle, si le nombre
   de trades du jour est inférieur au maximum et si la bougie tt − 1 est réellement cotée : achat si C(tt) > UB(tt) un
   jour acheteur ; vente si C(tt) < LB(tt) un jour vendeur. Ordre au marché, exécuté à l'ouverture de la bougie tt.
3. **Stop de protection** (chez le courtier, dès l'entrée) : prix d'entrée ∓ s × dv × O.
   **Objectif** facultatif : prix d'entrée ± p × dv × O (p = 0 : pas d'objectif).
4. **Sortie suiveuse**, aux contrôles tt = 30 à 360, pour une position ouverte à un contrôle antérieur : un achat est
   soldé si C(tt) < max(UB(tt), A(tt)) ; une vente si C(tt) > min(LB(tt), A(tt)). Exécution à l'ouverture de la bougie tt.
   Pas de nouvelle entrée au contrôle où une position existait.
5. **Sortie horaire** : toute position est soldée à l'ouverture de la bougie 385 (15:55). Rien ne reste la nuit.
6. Une seule position à la fois ; le sens étant fixé pour la journée, il n'y a jamais de renversement.

### 4.3 Paramètres

| Paramètre | Rôle | Valeurs de la grille de marche avant |
|---|---|---|
| k | largeur de la bande de bruit | 1,0 · 1,2 · 1,5 |
| s | stop, en mouvements typiques | 0,35 · 0,5 · 0,75 |
| N | mémoire du bruit, en séances complètes | 14 · 30 · 60 |
| p | objectif, en mouvements typiques | 0 (aucun) · 1,0 |
| max | trades par jour au plus | 1 · 2 |

Cinq paramètres optimisés (108 combinaisons). Fixés une fois pour toutes après l'exploration : g_min = 0,1 ; pas des
contrôles 30 min ; entrées de 10:00 à 15:00 ; sortie horaire 15:55 ; niveau suiveur max(bande, moyenne).
Tout est sans unité (fractions du prix, minutes) : rien n'est exprimé en points fixes.

### 4.4 Écarts assumés entre le robot et le moteur de recherche

| Sujet | Moteur | Robot | Mesure |
|---|---|---|---|
| Instant de décision | clôture de la bougie, exécution à l'ouverture suivante | 5 secondes **avant** l'heure pile, sur le dernier cours connu (`InpAnticipationSec`) | Rejeu sur ticks réels 2021-2025 : résultat insensible au délai **tant que l'ordre est exécuté avant l'heure pile** (moins de 5 s), nettement dégradé au-delà et sans anticipation (`reports/nas100/ticks_rejeu_anticipation.json`, `JOURNAL_ESSAIS.md` § 3.5). Le robot note l'instant d'exécution de chaque ordre par rapport à l'heure pile (`ecart_heure_pile_s`) : heure d'exécution du serveur à la milliseconde (`POSITION_TIME_MSC`, `DEAL_TIME_MSC`) ; à défaut, instant de la décision (à la seconde près) plus le délai mesuré. L'émulateur n'a pas de délai et écrit 0,0 partout : cette mesure n'a donc pas été validée ; l'essai en démonstration prévu pour cela est exclu depuis l'échec du test final |
| Écart anormal | aucun filtre | entrée refusée si l'écart dépasse 8 % de la distance du stop | Émulateur, 2019-2025 : 14 des 761 trades refusés ; l'un de ces refus en libère un autre plus tard dans la journée (748 trades) ; somme en multiples du risque presque inchangée, +104,50 R → +106,05 R (`reports/nas100/equivalence_emu_2019_2025.json`) |
| Bougie d'exécution | l'entrée exige que la bougie tt soit cotée | l'ordre part au premier tick ; plus d'entrée 60 s après l'heure pile | 761 trades sur 761 identiques dans l'émulateur |
| Taille | résultats en multiples du risque | risque fixe en % des capitaux, arrondi au pas de volume | — |
| Historique au démarrage (compte réel) | données complètes | aucune décision tant que le terminal n'a pas fini de synchroniser l'historique M1 (`SERIES_SYNCHRONIZED`, après une demande de données qui fait construire la série) ; alerte après 5 minutes d'attente. Pendant l'attente, les contrôles ne sont pas sautés : dès que la journée est prête, le plus récent est rejoué (sortie suiveuse) | Sans effet au testeur |
| Ouverture de repli (bougie 09:30 absente) | dernière clôture connue avant 09:30, quel que soit son âge | en compte réel : attente d'une minute ; puis repli seulement si le dernier cours a moins de 15 minutes, sinon pas de trade ce jour-là | Au testeur, règle du moteur. Le 16/03/2020, le repli a pris un cours vieux de 15 heures (2 trades perdants). En compte réel simulé 2023-2025 : jamais déclenché |
| Clôture de veille | dernière séance complète précédente | même règle ; en compte réel, avertissement au journal quand ce n'est pas la dernière séance normale du calendrier (séance incomplète dans l'historique, fermeture exceptionnelle du marché) | Données 2023-2025 : 3 avertissements (deux séances incomplètes dans le flux, fermeture du 09/01/2025), trades inchangés |
| Horloge du serveur | données alignées sur New York | mode automatique : l'écart serveur - New York est mesuré en continu ; le régime du serveur (suit New York, suit l'heure d'été européenne, reste à GMT fixe) est appris au premier changement d'heure qui distingue ces cas, puis chaque séance passée est lue avec son propre décalage. Une mesure n'est retenue que si le terminal est connecté et si une seconde, une heure plus tard, la confirme. D'ici là, le robot suppose « New York + N h » (cas le plus courant) et écrit un avertissement si un changement d'heure tombe dans la mémoire du bruit ; l'alerte « le serveur ne suit pas New York » ne donne le réglage manuel qu'une fois le régime entièrement mesuré | Serveur européen simulé, octobre 2023 → juin 2024 : 92 trades sur 92 identiques à la référence |

### 4.5 Ce que la stratégie n'est pas

- Ce n'est **pas** du scalping à haute fréquence : environ un trade tous les deux jours, tenu 1 h 30 en moyenne.
  Aux horizons de 1 à 30 minutes, aucun avantage mesuré ne dépasse le coût d'un aller-retour en CFD (journal §1).
- L'« IA » se limite à un modèle statistique adaptatif (bruit σ recalculé chaque jour, paramètres re-sélectionnés par
  marche avant). Le filtre appris C7 (régression logistique, arbres boostés) a été testé et **rejeté** : il dégradait
  le résultat hors échantillon.
- Ni martingale, ni grille, ni moyenne à la baisse, ni position laissée sans stop : le stop part avec l'ordre, il est
  recalé sur le prix obtenu, et un garde-fou permanent le repose s'il manque. Si le courtier le refuse (après deux
  nouveaux essais à 0,3 seconde d'intervalle), le robot demande la fermeture de la position et ne prend plus de
  nouvelle entrée ce jour-là ; si cette fermeture échoue aussi (trading algorithmique coupé, connexion perdue), elle
  est redemandée toutes les 2 secondes et la position reste sans stop jusque-là.
