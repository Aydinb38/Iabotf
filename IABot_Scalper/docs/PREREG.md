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
  *[Note de la revue, 2026-12-13 : seul un stop de catastrophe peut fermer une position avant 5 minutes, toujours
  en perte. Pour C6, cela concerne 10 trades sur 5 037 de 2005 à 2025 (`docs/SPEC.md` §1).]*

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

## 5. Addendum 2 — cycle 2 : le « W » du dollar autour du benchmark européen (écrit le 2026-12-12, AVANT tout test de rendement du cycle 2)

État au moment de l'écriture : aucun rendement de change n'a été calculé ni regardé. Seules la densité des
données OANDA FX (barres par année) et la parité des horaires entre l'EA et le simulateur ont été vérifiées.
Spécification lisible par machine : `docs/prereg_cycle2.json` (mêmes règles ; en cas d'écart, ce texte prime).

### 5.1 Pourquoi une seule famille
- Le cycle 1 a testé 4 familles (zone de bruit, fin de séance, retour au VWAP, ORB) sur Nasdaq et or : échec.
- La recherche (`research/notes/axe_FX_fixings.md`, 28 sources) désigne un seul effet intrajournalier documenté
  qui puisse survivre aux coûts du compte Zero : le renversement du dollar autour des fixings de change (Krohn,
  Mueller & Whelan, Journal of Finance 2024, « KMW » ; Breedon & Ranaldo 2013 ; Ranaldo 2009). Les autres pistes
  sont déjà testées (cycle 1), trop rares pour 200 trades (BCE, FOMC), disparues (renversements de quelques
  minutes au fixing de Londres depuis 2015, dérive de nuit depuis 2021) ou écrasées par les coûts.
- Les jambes de plusieurs heures (règles (a), (a′), (b′) des notes) sont inéligibles a priori : il faut un Sharpe
  net par trade ≥ 0,09 pour PF ≥ 1,25 (PF ≈ (0,798 + SR)/(0,798 − SR)), et même avec l'effet historique complet
  elles restent en dessous (PF ≤ 1,23, calcul des notes). Elles sont rapportées en diagnostic seulement.

### 5.2 Hypothèse H6 (écrite avant tout test)
Les entreprises règlent et couvrent leurs flux en devises au taux du benchmark européen. Les banques qui leur
garantissent ce taux achètent d'avance les dollars à livrer : le dollar monte dans les minutes qui précèdent le
benchmark, puis le mouvement se retourne juste après (KMW). L'heure d'ancrage est fixée par les institutions,
pas par les données :
- jusqu'au 30/06/2016 : instantané BCE de 14:15 CET ;
- à partir du 01/07/2016 : publication BCE repoussée à 16:00 CET (communiqué du 07/12/2015) et lancement du
  benchmark WM/Reuters de 14:00 CET ; KMW : « moves the turning point to 8:00 ET ».
Chiffres publiés (KMW Table VI, EUR, pb par fenêtre de 15 min, t) :
- 01/2000–06/2016 : 14:00–14:15 CET −0,89 (−7,31), puis 14:15–14:30 +0,96 (7,53) ;
- 07/2016–12/2019 : 13:45–14:00 CET −1,33 (−6,08), puis 14:00–14:15 +1,04 (5,93).
Signe négatif = baisse de l'EURUSD (dollar en hausse).

### 5.3 Règles (aucun paramètre optimisé)
- Symbole : EURUSD (Fusion Zero). Fuseau des horaires : Europe/Berlin (« frankfurt » ; heure d'été UE). KMW
  mesurent en heure de New York ; on suit le fuseau du benchmark. Les deux ne diffèrent que pendant les 2 à 3
  semaines par an de décalage entre les heures d'été US et UE.
- Ancre A : 14:15 pour les jours locaux antérieurs au 2016-07-01, 14:00 à partir du 2016-07-01. Durée L = 15 min.
- **Jambe S** (achat de dollars = vente d'EURUSD) : entrée à A − L, sortie à A.
- **Jambe L** (vente de dollars = achat d'EURUSD) : entrée à A, sortie à A + L. Exception, régime 14:15 seulement :
  une sortie qui tomberait à 14:30 Berlin est avancée à 14:29. Les publications américaines de 08:30 New York
  tombent à 14:30 Berlin presque toute l'année ; un ordre exécuté à cet instant subit un spread que nos données ne
  permettent pas de modéliser. Le régime 14:00 (fenêtres 13:45–14:15) n'est pas concerné.
- Exécution : conventions de `outils/strat_window.py`, identiques à l'EA (entrée à l'ouverture de la barre M1 qui
  s'ouvre exactement à l'heure prévue, sortie à l'ouverture de la première barre ≥ heure de sortie, une position
  par jambe).
- Stop de catastrophe placé avec l'ordre : k = 3 × σ × prix. σ = racine de la moyenne des carrés des rendements
  log de la même fenêtre sur les 20 derniers jours ouvrés valides ; les jours exclus du trading restent dans ce
  calcul, comme dans l'EA. R = distance du stop.
- Jours : lundi à vendredi. Exclus :
  - jours de décision de politique monétaire de la BCE (`outils/donnees/bce_decisions.csv`, 216 dates 2005–2026,
    téléchargées le 2026-12-12) : l'annonce tombait à 13:45 CET jusqu'au 21/07/2022 et tombe à 14:15 CET depuis,
    pile sur une borne de fenêtre ;
  - jours de fermeture TARGET : Vendredi saint, lundi de Pâques, 1er mai (Pâques calculée par l'algorithme
    grégorien ; 25-26/12 et 1/1 sont déjà couverts par la pause du 24/12 au 02/01) ;
  - pause de fin d'année (24/12 → 02/01).
- Pas de filtre de news (le calendrier historique disponible n'a pas d'heures fiables) ni de filtre de volatilité.
- Toujours actif. La règle « à plat après un IS négatif » de l'addendum 1 n'a pas d'objet sans paramètre à
  choisir ; sa variante est rapportée en diagnostic (D6).

### 5.4 Variantes éligibles (3 essais)
- **C6** : jambe S seule. **C7** : jambe L seule. **C8** : les deux jambes (le « W »).

### 5.5 Coûts
- Spread = spread moyen publié par Fusion (EURUSD 0,03 pip ; `outils/couts_fusion.json`) × multiplicateur horaire :
  ×1 de 07:00 à 20:00 heure de Londres, ×2,5 sinon, ×6 à moins de 60 min de minuit serveur.
- Commission : 4,50 USD par 100 000 USD de notionnel, aller-retour, soit 0,45 pb du notionnel. C'est le barème
  du document de l'entité UE (exemple : 2 lots EURUSD = 9,9 USD) ; le site général indique 4,50 USD par lot. On
  retient le plus coûteux. Correction : `couts_fusion.json` comptait 4,5e-5 en unité de prix pour les paires
  cotées en dollars (0,45 pip quel que soit le cours), soit 10 à 37 % de moins selon le cours de l'EURUSD. Le
  cycle 1 n'est pas concerné (indices sans commission, or compté par lot).
- Glissement : 0,05 pip par côté, ordres au marché comme stops.
- Total ≈ 0,57 pb par aller-retour à 1,10. Stress : coûts × 1,5 (porte) ; coût fixe de 1,0 pb par aller-retour
  (rapporté).

### 5.6 Périodes
- Données : OANDA M1 (prix moyens, bid = mid − spread/2), chargées jusqu'au 2025-11-30. Le holdout n'est pas
  chargé avant le verdict.
  *[Note de la revue, 2026-12-13 : en pratique, le chargeur lisait aussi en mémoire les fichiers mensuels du
  holdout, puis écartait ces barres avant tout calcul. Corrigé en v2.02 : le chargeur ne lit plus ces fichiers, et les
  trades recalculés sont identiques (`docs/VALIDATION.md` §1).]*
- P_ancien = 2008-07-01 → 2016-06-30 (ancre 14:15, dans l'échantillon de KMW).
- P_nouveau = 2016-07-01 → 2019-12-31 (ancre 14:00, échantillon où KMW ont trouvé le motif).
- **P_oos = 2020-01-01 → 2025-11-30 : période décisive**, postérieure à l'échantillon de la littérature.
- P_complet = 2008-07-01 → 2025-11-30.
- Holdout = 2025-12-01 → 2026-12-11, touché une seule fois. Sous-bilan séparé après le 2026-07-01.

### 5.7 Portes (sur P_oos, pour chaque variante éligible ; seuils du §8.4, parfois durcis)
1. ≥ 200 trades.
2. PF net ≥ 1,25.
3. Espérance > 0 avec t ≥ 2. Pour C8, t ≥ 2 aussi sur les sommes journalières des deux jambes.
4. DSR ≥ 0,95 : `validation.py` sur les trades convertis à 0,5 % de risque par trade. N = total des essais du
   journal au moment de l'évaluation : chaque point de grille compte 1, chaque variante ou diagnostic du cycle 2
   compte 1, une reprise à coûts différents compte 0. Soit 175 (cycle 1) + 10 (cycle 2) = 185 si rien d'autre
   n'est lancé.
5. WFE ≥ 0,5. Fenêtres OOS de 6 mois de 2020-01 à 2025-11 (12 fenêtres) ; IS = les 24 mois précédents, même règle
   figée ; définition de `wf.py` (somme des R annualisés OOS / somme des R annualisés IS ; IS ≤ 0 → échec).
6. ≥ 60 % des 12 fenêtres OOS positives.
7. Drawdown Monte Carlo p95 ≤ 20 % à 0,5 % de risque (10 000 tirages, 10 % de trades sautés).
   *[Note de la seconde revue, 2026-12-13 : depuis la v2.02, les tirages gardent leur longueur et sauter des
   trades abaisse un peu le drawdown simulé. Les chiffres publiés sont donc calculés sans trade sauté, plus
   prudents : p95 10,56 % par blocs de 60 trades au lieu de 10,35 %. La porte et son seuil ne changent pas.]*
8. Coûts × 1,5 : PF ≥ 1,10.
9. Voisinage : L ∈ {10, 15, 20} × k ∈ {2,4 ; 3,0 ; 3,6} ; au moins 6 des 8 voisins avec une espérance nette > 0.
10. Alarme : PF > 3 ou Sharpe annualisé > 3 → chercher le biais avant toute conclusion.
11. Cohérence avec l'histoire : espérance nette > 0 sur P_complet.

### 5.8 Sélection et suite
- Parmi les variantes qui passent toutes les portes : t le plus élevé sur P_oos ; égalité à 0,01 près → C8.
- La variante retenue passe ensuite au holdout, une seule fois : PF ≥ 1,10 et drawdown (à 0,5 %) ≤ p95 du Monte
  Carlo pour un échantillon de même nombre de trades.
- Si aucune variante ne passe : cycle 2 en échec, retour en conception pour le cycle 3 (le dernier).

### 5.9 Diagnostics (non éligibles, comptés dans N, résultats rapportés)
- D1, règle (a′) : vente d'EURUSD de 08:00 à A (Berlin).
- D2, règle (a), version Fusion : D1 + achat d'EURUSD de 16:00 Londres à 16:00 New York.
- D3 : W sur GBPUSD. D4 : W sur USDJPY. Mêmes fenêtres, sens exprimé en dollar et converti pour chaque paire.
- D5, expérience naturelle : fenêtres de l'ancre 14:15 appliquées après le 01/07/2016, et celles de l'ancre 14:00
  avant. Si le mécanisme est le bon, le motif doit suivre l'ancre.
- D6 : variante retenue, à plat pendant 6 mois après un IS de 24 mois négatif.
- Rapports sans porte : par année, par jour de semaine, par tercile de σ, hors semaines de décalage US/UE, fins
  de mois à part, exécution retardée d'une minute (entrée et sortie), coût fixe de 1 pb.

### 5.10 Contrôle de reproduction (pas une porte)
Rendement brut moyen par jambe (pb) sur P_ancien et P_nouveau, comparé à KMW (−0,89/+0,96 et −1,33/+1,04).
Un signe opposé sur P_nouveau déclenche une recherche de bug (données, horloge), sans toucher aux fenêtres.
Toute correction sera datée ici, et le cycle entier relancé.

### 5.11 Attentes (calcul de puissance fait avant le test)
Écarts-types déduits des t publiés : ≈ 6,6 pb (jambe S) et 5,3 pb (jambe L) par fenêtre ; coût 0,57 pb.
- Effet 2016–2019 intact : t ≈ 4,2 (C6), 3,3 (C7), 5,3 (C8) sur P_oos ; PF ≈ 1,29 à 1,34.
- 75 % de l'effet : t ≈ 2,4 / 1,5 / 2,8, donc échec au DSR.
- 50 % de l'effet : environ le point mort.
Le DSR (N ≈ 185, ≈ 1 300 trades par jambe) demande t ≈ 4,4. Les effets publiés perdent en moyenne 58 % après
publication (McLean & Pontiff 2016) : **un échec est le résultat le plus probable**, et il serait rapporté tel quel.

### 5.12 EA si une variante passe
Modules à heure fixe en heure de Francfort, défauts = variante retenue, filtre de news désactivé par défaut (non
testé), exclusions BCE et TARGET, contrôle de parité EA ↔ simulateur relancé avant le holdout.

## 6. Addendum 3 — cycle 3 (le dernier) : W asymétrique (écrit le 2026-12-12, après le cycle 2, AVANT tout calcul du cycle 3)

Spécification lisible par machine : `docs/prereg_cycle3.json` (en cas d'écart, ce texte prime).

### 6.1 Ce qui a été vu avant d'écrire
- **Vu** : tous les résultats agrégés du cycle 2 (`docs/CYCLE2_RESULTATS.md`), par période, y compris la période
  décisive 2020–2025, les 8 voisins (L 10/15/20 × k) et les diagnostics D1 à D6.
- **Pas regardé** : les ventilations par année, jour, tercile de σ, semaines de décalage et fins de mois.
- **Jamais calculé seul** : le rendement de la fenêtre 13:30–13:45 du régime 14:00. Elle n'apparaît que partiellement,
  dans le voisin L = 20 (13:40–14:00) et dans D1 (08:00–14:00).
- **Conséquence** : la période 2020–2025 n'est plus vierge pour cette famille. Le DSR compte tous les essais
  (N = 187), et le holdout, jamais chargé, devient le juge décisif. *[Note de la revue, 2026-12-13 : « jamais
  chargé » est inexact. Ses fichiers étaient lus en mémoire, puis écartés avant tout calcul ; voir
  `docs/VALIDATION.md` §1.]*

### 6.2 Hypothèse H7 (tirée de la littérature)
- Le coût est fixe par aller-retour, environ 0,57 pb. Une jambe de 15 minutes ne laisse qu'une marge mince :
  environ 0,9 pb brut en 2020–2025.
- KMW, Table VI, panel B (ancre 14:15, 2000–2016) : la pression acheteuse de dollars s'étale sur les 30 minutes
  qui précèdent le benchmark. 13:45–14:00 : −0,61 (t −4,76) ; 14:00–14:15 : −0,89 (t −7,31).
- Après le benchmark, le retournement tient dans les 15 premières minutes. Panel C, après la bascule de 2016 :
  14:15–14:30 = −0,07.
- Le motif suit l'ancre (D5). Si sa forme a suivi aussi, une jambe « avant » de 30 minutes capte environ 1,7 fois
  plus d'avantage brut pour environ 1,4 fois plus de bruit, au même coût : le Sharpe net par trade doit nettement
  monter. La jambe « après » reste à 15 minutes.

### 6.3 Règles
Identiques au cycle 2 (§5.3), sauf :
- **Jambe S de 30 minutes** : [A − 30, A), soit 13:45–14:15 avant le 01/07/2016 et 13:30–14:00 ensuite.
- **Jambe L de 15 minutes** : [A, A + 15).
- **Règle d'exécution générale**, qui remplace l'exception du §5.3 : aucun ordre à 08:30 heure de New York (heure
  des publications US). Une entrée qui tomberait à 08:30 NY passe à 08:31 ; une sortie passe à 08:29. Effets :
  - régime 14:15, sortie de la jambe L à 14:30 Berlin → 14:29, hors semaines de décalage (comme au cycle 2) ;
  - régime 14:00, entrée de la jambe S à 13:30 Berlin pendant les semaines de décalage (= 08:30 NY) → 13:31.
- Variantes éligibles (2 essais) : **C9** = jambe S30 seule ; **C10** = S30 + L15. Pas de nouveau diagnostic.

### 6.4 Périodes, coûts et portes
- Identiques au cycle 2 (§5.5 à 5.7) : période décisive 2020-01 → 2025-11 (déjà utilisée au cycle 2 pour cette
  famille) ; cohérence sur 2008–2025 ; N = 185 + 2 = 187.
- Voisinage :
  - C9 : L_S ∈ {20, 30, 40} × k ∈ {2,4 ; 3,0 ; 3,6}, soit 8 voisins ;
  - C10 : L_S ∈ {20, 30, 40} × L_L ∈ {10, 15, 20} × k ∈ {2,4 ; 3,0 ; 3,6}, soit 26 voisins ;
  - au moins 70 % des voisins doivent avoir une espérance nette > 0.

### 6.5 Sélection et livraison
- Parmi C9 et C10, celles qui passent toutes les portes : t le plus élevé ; égalité → C10. Holdout une seule fois.
- Si aucune ne passe, les cycles sont terminés (3 sur 3) :
  - le candidat livré est la variante éligible des cycles 2 et 3 (C6 à C10) dont le DSR sur 2020–2025 est le plus
    élevé, marquée **NON VALIDÉ** ;
  - son holdout est mesuré une seule fois, pour information ; le verdict reste NON VALIDÉ quel que soit le
    résultat ;
  - l'argent réel est déconseillé.

### 6.6 Attentes
- Si 13:30–13:45 porte la même part de pression qu'en régime 14:15 (environ 40 % de la jambe de 30 minutes), la jambe
  S30 pourrait atteindre t ≈ 4 à 5 sur 2020–2025. Estimation de puissance à partir des proportions du panel B, non
  vérifiée.
- Si la pression ne commence qu'à 13:45 dans le nouveau régime, S30 revient à S15 plus du bruit, et fait moins bien
  que C6.
- Les deux issues sont possibles.
