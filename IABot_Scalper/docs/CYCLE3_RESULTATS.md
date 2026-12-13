# Cycle 3 (le dernier) — W asymétrique : résultats sur la période de développement

Règles écrites avant tout calcul : `docs/PREREG.md` §6 et `docs/prereg_cycle3.json` (commit 0d5045c).
Outils : `outils/exp_c2.py` et `outils/strat_fix.py` (commit 0507041).
Exécution : `python3 -I outils/exp_c2.py --spec docs/prereg_cycle3.json` (61 s).
Sorties : `reports/c3/` (trades, walk-forward, CSV de validation, `resume.json`, `resume.md`) et lignes `c3_*` dans
`docs/JOURNAL_ESSAIS.md`.

Contrôle préalable : avec le code généralisé, le cycle 2 se reproduit à l'identique (`resume.json` sans aucun écart
numérique, fichiers de trades identiques octet pour octet).

## Verdict

- **Aucune des deux variantes ne passe les portes.** C9 et C10 échouent sur le profit factor, le DSR et les coûts × 1,5.
- Les trois cycles sont épuisés. La règle §6.5, écrite avant le calcul, s'applique :
  - le candidat livré est la variante des cycles 2 et 3 dont le DSR sur 2020–2025 est le plus élevé (N = 187) ;
  - c'est **C6**, la jambe S de 15 minutes seule : vendre l'EURUSD de 13:45 à 14:00 heure de Francfort (régime
    actuel) ;
  - il est marqué **NON VALIDÉ** ;
  - son holdout est mesuré une seule fois, pour information. L'argent réel est déconseillé.

## Résultats sur la période décisive (P_oos, 2020-01 → 2025-11, nets de tous les coûts)

| Mesure | C9 (S30) | C10 (S30 + L15) | Seuil |
|---|---:|---:|---|
| Trades | 1 443 | 2 887 | ≥ 200 |
| Taux de réussite | 51,3 % | 51,7 % | — |
| Gain moyen / perte moyenne (R) | 0,278 / −0,250 | 0,274 / −0,263 | — |
| Profit factor | **1,171** | **1,118** | ≥ 1,25 |
| Espérance (R) | 0,0208 | 0,0150 | > 0 |
| t | 2,21 | 2,25 (journalier 2,17) | ≥ 2 |
| DSR (N = 187) | **0,296** | **0,311** | ≥ 0,95 |
| WFE (12 fenêtres) | 1,02 | 1,18 | ≥ 0,5 |
| Fenêtres OOS positives | 75 % | 75 % | ≥ 60 % |
| Drawdown MC p95 (risque 0,5 %) | 7,1 % | 10,0 % | ≤ 20 % |
| PF coûts × 1,5 | **1,053** | **0,987** | ≥ 1,1 |
| Voisins positifs | 100 % (8) | 100 % (26) | ≥ 70 % |
| Alarme (PF > 3 ou Sharpe annualisé > 3) | non (Sharpe 0,92) | non (0,91) | — |
| P_complet 2008–2025 : espérance > 0 | oui (t 6,18) | oui (t 6,81) | > 0 |
| Rapport : coût fixe 1 pb | PF 0,995 | PF 0,924 | sans porte |
| Rapport : exécution retardée d'une minute | PF 1,157 | PF 1,073 | sans porte |
| CAGR / drawdown max (risque 0,5 %, intérêts composés) | 2,5 % / 5,4 % | 3,6 % / 8,1 % | sans porte |

En gras : les portes en échec.

## Par période (PF, t)

| Période | C6 (S15, cycle 2) | C9 (S30) | C8 (S15 + L15, cycle 2) | C10 (S30 + L15) |
|---|---|---|---|---|
| P_ancien 2008-07 → 2016-06 | 1,322 (t 4,46) | 1,519 (t 6,68) | 1,278 (t 5,50) | 1,366 (t 6,97) |
| P_nouveau 2016-07 → 2019-12 | 1,183 (t 1,82) | 1,086 (t 0,89) | 1,171 (t 2,37) | 1,124 (t 1,75) |
| **P_oos 2020-01 → 2025-11** | **1,194 (t 2,53)** | **1,171 (t 2,21)** | **1,129 (t 2,47)** | **1,118 (t 2,25)** |
| P_complet 2008-07 → 2025-11 | 1,249 (t 5,33) | 1,297 (t 6,18) | 1,203 (t 6,24) | 1,224 (t 6,81) |

## Ce que montre la jambe de 30 minutes (rendement brut de la fenêtre, pb, sens de la jambe)

| Période | S15 (C6) | S30 (C9) | Apport des 15 premières minutes |
|---|---:|---:|---:|
| Régime 14:15 (2008–2016) | 1,46 | 2,29 | +0,83 (KMW, 2000–2016 : +0,61) |
| Régime 14:00, 2016–2019 | 1,18 | 0,89 | **−0,29** |
| Régime 14:00, 2020–2025 | 0,88 | 1,05 | +0,17 |

- **H7 tient dans l'ancien régime** : la pression commençait bien 30 minutes avant le benchmark de 14:15.
- **Elle ne tient pas dans le régime actuel** : la tranche 13:30–13:45 n'apporte presque rien (+0,17 pb en 2020–2025,
  négatif en 2016–2019). Elle ajoute surtout du bruit (fenêtre deux fois plus longue).
- C'est la deuxième issue prévue au §6.6 : « S30 revient à S15 plus du bruit, et fait moins bien que C6 ». Par trade,
  le net en points de base monte (0,48 pb contre 0,32), mais l'espérance en R (risque fixe) baisse (0,0208 contre
  0,0234), et le t aussi (2,21 contre 2,53).
- Voisinage de C9 : S20 (13:40–14:00) fait mieux que S30 (t 2,66 contre 2,21), S40 un peu mieux (2,47). Ces voisins
  servent à la robustesse, pas à la sélection : aucun réglage n'est choisi d'après eux.

## Choix du candidat livré (règle §6.5, appliquée par le programme)

DSR sur P_oos recalculé pour les cinq variantes éligibles avec le même N = 187, à partir de leurs trades sauvegardés
(`reports/c2/*_trades.csv` et `reports/c3/*_trades.csv`) :

| Variante | Trades | PF | t | Sharpe par trade | DSR (N = 187) | DD MC p95 |
|---|---:|---:|---:|---:|---:|---:|
| **C6** (S15) | 1 444 | 1,188 | 2,53 | 0,0666 | **0,414** | 6,5 % |
| C8 (S15 + L15) | 2 888 | 1,125 | 2,47 | 0,0459 | 0,391 | 9,4 % |
| C10 (S30 + L15) | 2 887 | 1,116 | 2,25 | 0,0419 | 0,311 | 10,0 % |
| C9 (S30) | 1 443 | 1,167 | 2,21 | 0,0582 | 0,296 | 7,1 % |
| C7 (L15) | 1 444 | 1,067 | 0,97 | 0,0255 | 0,038 | 10,0 % |

Les PF de ce tableau sont calculés sur les montants (risque 0,5 % composé) par `validation.py`. Ils diffèrent
légèrement des PF en R du tableau précédent.

→ **Candidat livré : C6**, règles du cycle 2 (`docs/prereg_cycle2.json`, variante C6), verdict **NON VALIDÉ**.

## Lecture honnête

- L'effet du benchmark européen sur le dollar est réel et bien documenté. Notre simulation le reproduit, avec des
  ordres de grandeur proches de la littérature. Le test des ancres inversées (D5, cycle 2 : t −14,7) montre que le
  motif suit l'heure du benchmark.
- Sur 2008–2025, l'avantage est massif statistiquement (t de 5 à 7). Après 2016, il est plus faible, et en 2020–2025 il
  laisse environ 0,3 à 0,5 pb net par aller-retour : trop peu pour encaisser une hausse de 50 % des coûts.
- Avec 187 essais comptés, un t de 2,5 ne suffit pas pour écarter le hasard de la sélection (il faudrait t ≈ 4,4 pour
  un DSR de 0,95).
- Prochaine étape, pour information seulement : holdout du 2025-12-01 au 2026-12-11, avec les règles figées de C6,
  mesuré une seule fois.

## Holdout du candidat livré (mesuré une seule fois, pour information)

Commande : `python3 -I outils/exp_c2.py --spec docs/prereg_cycle2.json --holdout C6 --confirmer-holdout`
(`reports/c2/holdout_C6.json`, `reports/c2/holdout_C6_trades.csv`, ligne `c2_holdout_C6` du journal).
Données jamais utilisées dans un calcul avant celui-ci. Règles figées de C6, coûts et exclusions identiques.
*[Note de la revue, 2026-12-13 : le texte d'origine disait « jamais chargées ». C'est inexact : les fichiers du
holdout étaient lus en mémoire puis écartés avant tout calcul. Voir `docs/VALIDATION.md` §1.]*

| Mesure | Holdout 2025-12-01 → 2026-12-11 | Dont après le 2026-07-01 | Seuil |
|---|---:|---:|---|
| Trades | 250 | 114 | — |
| Taux de réussite | 45,6 % | 42,1 % | — |
| Gain moyen / perte moyenne (R) | 0,275 / −0,274 | 0,273 / −0,261 | — |
| Profit factor | **0,841** | 0,760 | ≥ 1,10 |
| Espérance (R) / t | −0,024 / −1,06 | −0,036 / −1,17 | — |
| Drawdown (risque 0,5 %) | 3,36 % | — | ≤ bande p95 : 4,07 % |
| Rendement brut de la fenêtre (pb, sens de la jambe) | +0,31 | +0,22 | — |
| Net par trade (pb) | −0,30 | −0,37 | — |

- **Échec de la porte du profit factor** (0,84 < 1,10). Le drawdown reste dans la bande attendue.
- Le motif brut garde le bon signe (+0,31 pb en moyenne, 9 mois sur 13 positifs), mais il est tombé sous le coût d'un
  aller-retour (environ 0,6 pb). En 2020–2025, il valait 0,88 pb.
- Mois par mois (somme des R) : 2025-12 −3,5 ; 2026-01 −0,2 ; 02 −0,6 ; 03 +0,8 ; 04 −0,2 ; 05 +2,3 ; 06 −0,4 ;
  07 +0,5 ; 08 −1,8 ; 09 −1,8 ; 10 +0,2 ; 11 −1,5 ; 12 (partiel) +0,2. Total −6,0 R, soit environ −3 % du capital au
  risque de 0,5 % par trade.
- Verdict définitif : **NON VALIDÉ**. L'argent réel est déconseillé. Le robot est livré pour la démonstration, la démo
  et le suivi de l'effet, pas pour gagner de l'argent.
