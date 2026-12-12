# Pré-enregistrement des candidats (écrit le 2026-12-12, AVANT tout test de stratégie)

Ce document fige, avant de regarder le moindre résultat, les hypothèses, les règles, les grilles de paramètres,
le protocole et les critères de décision. Toute modification ultérieure sera datée, motivée et comptée comme un
nouvel essai dans `JOURNAL_ESSAIS.md` (elle augmente N dans le Sharpe dégonflé).

## 0. Constats qui orientent le choix (phase 1)

- **Symbole** : le scan coût/volatilité (`research/scan_symboles_lot1.csv`, coûts Fusion Markets compte Zero)
  place **NAS100** (coût aller-retour ≈ 2,8 % du range M5 actif) et **XAUUSD** (2,9 %) loin devant
  JPN225 (6,0 %), US500 (7,5 %), GER40 (8,4 %), forex majeurs (13–20 %), BTC (21 %), ETH (74 %).
  NAS100 et XAUUSD ont aussi le plus long historique M1 disponible (OANDA, 2003/2006 → 2026).
- **Science** (`research/notes/axe_SI_*`, `axe_SV_*`) : le « scalping » de quelques secondes à quelques minutes
  n'a aucun appui pour un particulier (coûts) ; les seuls avantages intrajournaliers documentés sur plusieurs
  marchés sont des **flux contraints** : momentum intrajournalier / de fin de séance sur indices (couverture gamma,
  ETF à levier), zone de bruit + VWAP ; ils sont faibles et en déclin récent (répliques 2026 : Sharpe hors
  échantillon 0,35–0,39 sur SPY depuis mai 2024 ; QQQ meilleur que SPY). La dérive de nuit (2h–3h ET) a disparu
  depuis 2021 (auteurs, Fed de New York, 07/2026) : écartée. Effets horaires de l'or : fragiles, écartés comme
  stratégie autonome.
- **Contrat Fusion Markets UE** : positions fermées en moins de 5 minutes = « scalping abusif » ; robots soumis à
  accord écrit. Toutes les règles ci-dessous détiennent les positions bien plus de 5 minutes par construction.

Conséquence : on cherche un **EA intrajournalier « scalping » au sens large** (analyse M1 en temps réel, positions de
quelques dizaines de minutes à quelques heures, toujours à plat en fin de séance), sur NAS100 en priorité.

## 1. Données, coûts et découpage (communs)

- NAS100 : OANDA M1 (UTC) pour l'historique long ; FundedNext/FivePercent M1 (2024–2026, prix MT5) en contrôle.
  Contrôle croisé : US500, GER40 (2024–2026), XAUUSD (OANDA long) — **sans réoptimisation**.
- Prix : bid = prix source (mid OANDA − spread/2) ; ask = bid + spread. Spread = spread moyen publié par Fusion ×
  multiplicateur horaire mesuré sur ticks (quantile 75 %, `outils/spread_profile.py`), glissement 0,3 pt par côté
  sur NAS100 (et un glissement supplémentaire sur les sorties stop), commission 0 (indices).
- **Holdout** : 2025-12-01 → fin des données (2026-12), touché **une seule fois** à la fin. Sous-rapport séparé pour
  la partie postérieure au 2026-07-01 (après la date de connaissances de l'IA).
- **Walk-forward** : IS 24 mois, OOS 6 mois, pas 6 mois, sur la période de développement (avant 2025-12-01).
  Dans chaque fenêtre : grille complète sur l'IS, choix du **centre de plateau** (score moyen des voisins ±1 pas,
  score = t-stat de l'espérance en R, minimum de trades), paramètres figés sur l'OOS, trades OOS concaténés.
- Résultats en R net (R = distance du stop dur placé avec l'ordre).

## 2. Candidats

### C1 — Zone de bruit + VWAP (momentum intrajournalier) — NAS100
- Hypothèse : déséquilibres d'offre/demande persistants dans la séance (sous-réaction, couverture gamma négative) ;
  un mouvement qui sort de la « zone de bruit » propre à chaque minute de séance tend à se prolonger.
  Sources : Zarattini, Aziz & Barbon (2024) ; répliques Delgado (2026), Paz (2026) ; Baltussen et al. (2021).
- Séance 9:30–16:00 New York. σ(k) = moyenne sur `lookback` séances précédentes de |clôture(k)/ouverture − 1|.
  Borne haute = max(ouverture, clôture de la veille) × (1 + VM·σ(k)) ; borne basse = min(...) × (1 − VM·σ(k)).
- Décisions toutes les `step` minutes à partir de 10:00 : achat si clôture > borne haute ET > VWAP ; vente si
  clôture < borne basse ET < VWAP. Sortie : à une décision, si la clôture repasse sous max(borne haute, VWAP)
  (achat) / au-dessus de min(borne basse, VWAP) (vente), avec retournement possible ; sortie forcée à 15:59.
  Stop dur (avec l'ordre) à la borne opposée, minimum 0,1 % du prix.
- Grille : VM ∈ {0,7 ; 1,0 ; 1,3 ; 1,6 ; 2,0} ; lookback ∈ {7 ; 14 ; 21 ; 30} ; step ∈ {15 ; 30 ; 60} (60 points).
  Valeurs par défaut (papier) : VM 1,0 ; lookback 14 ; step 30.
- Fréquence attendue : ~1–2 trades par jour ; taux de réussite attendu 40–45 % (gains > pertes).

### C2 — Momentum de fin de séance — NAS100
- Hypothèse : couverture gamma des teneurs de marché et rééquilibrage des ETF à levier en fin de séance : le
  rendement depuis la clôture de la veille prédit le signe de la dernière demi-heure ; les seuils améliorent
  le résultat. Sources : Gao et al. (2018), Baltussen et al. (2021), Rosa (2022), Li, Sakkas & Urquhart (2022).
- À l'heure de décision D : r = clôture(D) / clôture de la veille − 1 ; position dans le sens de r si
  |r| ≥ k·σ(r sur les 60 séances précédentes) ; sortie à 16:00 (ouverture de la barre de 16:00).
  Stop dur = 2 × moyenne des |rendements D→16:00| des 20 séances précédentes × prix.
- Grille : D ∈ {15:00 ; 15:30 ; 15:45} ; k ∈ {0 ; 0,25 ; 0,5 ; 1,0} (12 points). Défaut : D 15:30, k 0,5.
- Fréquence : ≤ 1 trade par jour.

### C3 — Retour au VWAP (régime « gamma positif ») — NAS100
- Hypothèse : quand les teneurs de marché sont en gamma positif (options 0DTE), leurs couvertures font revenir le
  prix vers sa valeur moyenne de séance ; les écarts extrêmes au VWAP se résorbent.
  Sources : Dim, Eraker & Vilkov (2023, rév. 2025) ; Grant, Wolf & Yu (2005) ; Heston et al. (2010).
- Décisions toutes les `step` minutes de 10:30 à 15:00 : si clôture > VWAP + z·σ(k)·ouverture → vente ; si
  clôture < VWAP − z·σ(k)·ouverture → achat. Objectif = VWAP à l'entrée ; stop = entrée ± m × |écart au VWAP| ;
  sortie forcée à 15:59. Une position à la fois.
- Grille : z ∈ {0,75 ; 1,0 ; 1,5 ; 2,0} ; m ∈ {0,5 ; 1,0 ; 1,5} ; step ∈ {15 ; 30} (24 points).
  Défaut : z 1,0 ; m 1,0 ; step 30. Taux de réussite attendu élevé si l'hypothèse est vraie (objectif plus proche
  que le stop quand m ≥ 1).

### C4 — Cassure du range d'ouverture (ORB) — NAS100 (a priori faible : réplique 2026 nette ≈ 0 sur CFD)
- Hypothèse : le range d'ouverture résume les flux d'ouverture ; sa cassure indique le sens de la séance.
  Sources : Zarattini, Barbon & Aziz (2024) ; Holmberg et al. (2013) ; réplique Krueger (2026) défavorable.
- Range des `OR` premières minutes ; ensuite, première clôture M1 au-dessus du haut (achat) ou sous le bas (vente)
  avant l'heure limite ; stop à l'autre extrémité du range ; objectif `TP` R ou sortie à 15:59. Un trade par jour.
- Grille : OR ∈ {5 ; 15 ; 30} ; TP ∈ {2 ; 5 ; aucun} ; heure limite ∈ {11:00 ; 13:00} (18 points).

### C5 — Zone de bruit appliquée à l'or (contrôle exploratoire, XAUUSD)
- Même règle que C1, séance de référence 8:20–16:30 New York (ouverture COMEX). Aucune preuve académique
  directe : sert à savoir si l'avantage, s'il existe, est propre aux indices actions. Grille identique à C1.

### Couches transverses (testées seulement si un candidat primaire survit)
- **Régime** (adaptation) : bascule C1 ↔ C3 selon un indicateur fixé d'avance : volatilité réalisée 5 jours /
  médiane 1 an (forte → momentum, faible → retour au VWAP) ; variante : rendement récent de C1 lui-même.
- **Méta-labeling** (IA) : modèle LightGBM (exporté en ONNX) qui accepte ou refuse les signaux du candidat retenu,
  entraîné en walk-forward purgé avec embargo ; gardé seulement si l'OOS s'améliore.
- **Filtres** : annonces macro (±15–30 min), spread maximal, jours fériés, pas d'entrée après 15:30.

## 3. Critères de décision (fixés d'avance)

- Un candidat passe en validation complète s'il obtient, sur l'ensemble des fenêtres walk-forward OOS concaténées
  (2008 → 2025-11) : espérance nette > 0 avec t ≥ 2, PF ≥ 1,15, WFE ≥ 0,5, ≥ 60 % de fenêtres rentables.
- La validation complète applique ensuite toutes les portes de `REGLES.md` §8.4 (PF OOS ≥ 1,25, DSR ≥ 0,95 avec N
  = nombre d'essais du journal, coûts +50 % PF ≥ 1,1, voisins ≥ 70 %, Monte Carlo DD p95 ≤ 20 %, holdout PF ≥ 1,1).
- Si aucun candidat ne passe : retour en conception (3 cycles au maximum), puis, à défaut, livraison du meilleur
  candidat marqué **NON VALIDÉ**, argent réel déconseillé.

## 4. Addendum 1 — 2026-12-12, AVANT tout lancement du walk-forward (aucun résultat vu)

Précisions d'implémentation fixées avant le premier essai (elles ne dépendent d'aucun résultat) :
1. **Fenêtre WF sans réglage positif** : si, sur l'IS d'une fenêtre, le meilleur score de plateau est ≤ 0 (aucune
   combinaison à espérance positive avec assez de trades), le candidat reste à plat pendant l'OOS de cette fenêtre
   (0 trade, rendement 0) au lieu de trader la première combinaison par défaut.
2. **C4** : l'heure limite est absolue (11:00 ou 13:00 New York), pas « OR + durée ».
3. **Jours fériés et demi-séances** : les séances dont la dernière barre arrive plus de 10 minutes avant l'heure
   de fermeture de référence, ou qui comptent moins de 80 % des minutes attendues, sont exclues du trading et du
   calcul de σ (calendrier connu d'avance en réel ; l'EA aura un filtre équivalent).
4. **Données OANDA** : prix moyens (mid) ; bid = mid − spread/2 ; spread = spread moyen Fusion × multiplicateur
   horaire q75 mesuré sur les échantillons de ticks (profils `outils/profils/`).
5. **Égalité de plateau** : si plusieurs combinaisons ont le même score de plateau, on retient celle dont le score
   propre (t-stat IS) est le plus élevé.
6. **Départ** : premier IS 2006-07-01 → 2008-06-30 si la densité des données le permet (or : couverture ≥ 96 % des
   minutes de séance dès 2007 ; Nasdaq : à vérifier avant lancement), sinon premier IS repoussé et noté ici.
   Vérifié le 2026-12-12 avant lancement : Nasdaq OANDA couverture 95,5 % des minutes de séance en 2006 (3,5 % de
   barres figées), ≥ 96,6 % dès 2007 (< 2 % figées) → départ maintenu au 2006-07-01 pour les deux symboles.
7. **Profils de spread** (calculés avant tout test, ticks 2021-06, 2022-06, 2023-03, 2024-04, 2025-04) : Nasdaq
   ×1,03 (q75) de 9:30 à 16:00, ×2,44 hors séance cash (barème quasi fixe de la source : le pic réel des
   premières minutes n'est pas capté ; aucune entrée des candidats avant 9:36) ; or ×1,12–1,15 en journée,
   ×1,33 vers 8:30 et ×1,40 après 16:30. Spread de référence × moyenne publiée Fusion (journée entière) : prudent.
