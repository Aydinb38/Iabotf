# Validation — IABot_Scalper v2.01, candidat livré C6

**Verdict : NON VALIDÉ.** Quatre portes sur onze échouent sur la période décisive 2020-2025, et le holdout est
perdant. L'argent réel est déconseillé.

Date : 2026-12-13. Chaque chiffre renvoie à un fichier du dépôt. Le backtest en ticks réels dans le testeur MT5
**n'a pas été exécuté par Claude dans MT5** (Wine et MT5 indisponibles, voir `docs/ENVIRONNEMENT.md`). Il reste à
faire par l'utilisateur ; les étapes sont dans `docs/GUIDE_INSTALLATION.md`, §4.

## 0. En bref

- **Trois cycles de conception, tous pré-enregistrés** (`docs/PREREG.md`, `docs/prereg_cycle2.json`,
  `docs/prereg_cycle3.json`) :
  - 10 candidats éligibles ;
  - 187 essais comptés pour le Sharpe dégonflé (DSR) ;
  - aucun candidat ne passe toutes les portes.
- **Candidat livré : C6**, désigné par la règle écrite avant le cycle 3 : la variante dont le DSR sur 2020-2025 est
  le plus élevé. C6 vend l'EURUSD de 13:45 à 14:00 heure de Francfort, juste avant le benchmark de change européen.
  Aucun paramètre n'est optimisé.
- **2020-2025** (hors de l'échantillon de la littérature) : 1 444 trades, PF 1,19, t 2,53. Mais le DSR vaut 0,41,
  et le PF tombe à 1,03 à coûts ×1,5.
- **Holdout** 2025-12-01 → 2026-12-11, mesuré une seule fois : 250 trades, PF 0,84, t −1,06. L'effet brut reste
  positif (+0,31 pb par trade), mais il est passé sous le coût d'un aller-retour (≈ 0,57 pb).
- **Code** : l'EA reproduit trade pour trade le simulateur qui a servi à la validation (parité exacte sur 4 329
  trades de C6). Les tests de fumée et de redémarrage sont propres.

## 1. Protocole

| Élément | Choix | Où |
|---|---|---|
| Pré-enregistrement | Hypothèses, règles, portes et règle de sélection commitées avant tout calcul de rendement | `docs/PREREG.md` §1-6, commits cités dans `docs/CYCLE2_RESULTATS.md` et `docs/CYCLE3_RESULTATS.md` |
| Données | OANDA M1 en prix moyens, bid = mid − spread/2, chargées jusqu'au 2025-11-30. Le holdout n'a pas été chargé avant le verdict | `docs/PREREG.md` §5.6 |
| Coûts (Fusion Zero, UE) | Spread moyen publié (EURUSD 0,03 pip) × profil horaire, glissement de 0,05 pip par côté (stops compris), commission de 4,50 USD par 100 000 USD de notionnel. Total ≈ 0,57 pb par aller-retour à 1,10 | `docs/PREREG.md` §5.5, `outils/couts_fusion.json` |
| Périodes | P_ancien 2008-07 → 2016-06 ; P_nouveau 2016-07 → 2019-12 ; **P_oos 2020-01 → 2025-11 (décisive)** ; holdout 2025-12-01 → 2026-12-11 | `docs/PREREG.md` §5.6 |
| Walk-forward | Cycle 1 : IS de 24 mois, OOS de 6 mois, pas de 6 mois, 35 fenêtres OOS, choix au centre du plateau. Cycles 2-3 : règles figées (rien à optimiser), 12 fenêtres OOS de 6 mois sur P_oos pour la WFE | `docs/CYCLE1_RESULTATS.md`, `docs/PREREG.md` §5.7 |
| Essais comptés (N) | 175 au cycle 1 (points de grille et diagnostics) + 10 au cycle 2 + 2 au cycle 3 = **187** | `docs/JOURNAL_ESSAIS.md`, `docs/PREREG.md` §5.7 et §6 |
| Monte Carlo et DSR | `outils/validation.py` (annexe B de la méthode) sur les trades convertis à 0,5 % de risque : 10 000 tirages, 10 % de trades sautés | `reports/c2/C6_P_oos_validation.csv`, `reports/c2/resume.json` |
| Holdout | Une seule fois, règles figées, avec une commande qui exige une confirmation explicite | `reports/c2/holdout_C6.json` |

## 2. Les trois cycles

| Cycle | Candidats | Résultat | Détail |
|---|---|---|---|
| 1 | C1 zone de bruit + VWAP, C2 momentum de fin de séance, C3 retour au VWAP, C4 cassure du range d'ouverture (NAS100) ; C5 zone de bruit (or) | Aucun t ≥ 2. C3 et C4 perdent sur toutes les combinaisons de la grille. Le meilleur est C5 : PF 1,13, t 1,52 | `docs/CYCLE1_RESULTATS.md` |
| 2 | Le « W » du dollar autour du benchmark européen sur EURUSD : C6 (jambe avant), C7 (jambe après), C8 (les deux) ; diagnostics D1-D6 | Effet réel et causal (ancres inversées : PF 0,65, t −14,7 sur 2008-2025), mais aucune variante ne passe | `docs/CYCLE2_RESULTATS.md` |
| 3 (dernier) | C9 (jambe avant de 30 min), C10 (C9 + jambe après) | Échec : PF, DSR et coûts ×1,5. La règle de livraison désigne C6 | `docs/CYCLE3_RESULTATS.md` |

## 3. Portes de C6 sur la période décisive (P_oos, 2020-01 → 2025-11)

Source : `reports/c2/resume.json` (variante C6).

| Porte (§8.4, seuils parfois durcis) | Seuil | C6 | Résultat |
|---|---|---|---|
| Trades OOS | ≥ 200 | 1 444 | OK |
| Profit factor net | ≥ 1,25 | **1,194** | **ÉCHEC** |
| Espérance et t | > 0, t ≥ 2 | +0,0234 R, t 2,53 | OK |
| DSR (N = 185 à l'évaluation ; 187 après le cycle 3) | ≥ 0,95 | **0,416 (0,414)** | **ÉCHEC** |
| WFE (12 fenêtres) | ≥ 0,5 | 0,934 | OK |
| Fenêtres OOS positives | ≥ 60 % | **58,3 %** | **ÉCHEC** |
| Drawdown Monte Carlo p95 (risque 0,5 %) | ≤ 20 % | 6,47 % | OK |
| Coûts ×1,5 | PF ≥ 1,10 | **1,032** | **ÉCHEC** |
| Voisinage (L ∈ {10, 15, 20} min × k ∈ {2,4 ; 3 ; 3,6}) | ≥ 70 % des voisins positifs | 100 % (8 sur 8) | OK |
| Alarme (PF > 3 ou Sharpe annualisé > 3) | aucune | PF 1,19 ; Sharpe annualisé 1,06 | OK |
| Espérance > 0 sur 2008-2025 | > 0 | t 5,33 | OK |

Ce que donne un trade moyen sur 2020-2025 :
- **Taux de réussite** : 51,9 % ;
- **Gain moyen et perte moyenne** : 0,277 R et −0,251 R ;
- **Taux de réussite d'équilibre** : 47,6 %.

**Pourquoi le DSR échoue** : 187 idées ont été essayées. Le hasard de la sélection suffit alors à expliquer un t de
2,5. Il faudrait t ≈ 4,4 pour un DSR de 0,95 (`docs/CYCLE3_RESULTATS.md`).

## 4. Résistance aux coûts et à l'exécution (P_oos)

Source : `reports/c2/resume.json`.

| Scénario | PF | Espérance (R) | t |
|---|---:|---:|---:|
| Coûts modélisés (≈ 0,57 pb) | 1,194 | +0,0234 | 2,53 |
| Coûts ×1,5 | 1,032 | +0,0041 | 0,44 |
| Coût fixe de 1 pb par aller-retour | 0,958 | −0,0057 | −0,62 |
| Exécution retardée d'une minute | 1,130 | +0,0163 | 1,76 |
| Voisins L = 10 min (k = 2,4 / 3 / 3,6) | 1,005 / 1,016 / 1,015 | ≈ 0 | ≤ 0,23 |
| Voisins L = 20 min (k = 2,4 / 3 / 3,6) | 1,205 / 1,207 / 1,199 | +0,020 à +0,031 | 2,56 à 2,66 |

**Lecture.** L'avantage net tient à une marge d'environ 0,3 pb par trade. Il disparaît entre 0,85 et 1 pb de coût
par aller-retour. La qualité d'exécution décide donc de tout.

## 5. Robustesse

Source : `reports/c2/resume.json`, sections `periodes`, `rapports_P_oos` et `rapports_P_complet`.

### 5.1 Par période

| Période | Trades | Réussite | PF | t | Effet brut de la fenêtre (pb) | Net par trade (pb) |
|---|---:|---:|---:|---:|---:|---:|
| 2008-07 → 2016-06 (ancre 14:15) | 1 918 | 57,7 % | 1,322 | 4,46 | 1,46 | 0,92 |
| 2016-07 → 2019-12 (ancre 14:00) | 848 | 55,9 % | 1,183 | 1,82 | 1,18 | 0,49 |
| **2020-01 → 2025-11** | 1 444 | 51,9 % | **1,194** | 2,53 | 0,88 | 0,32 |
| Holdout 2025-12 → 2026-12 | 250 | 45,6 % | **0,841** | −1,06 | 0,31 | −0,30 |

L'effet décroît régulièrement : 1,46, puis 1,18, 0,88 et 0,31 pb. C'est le schéma classique d'une anomalie publiée
qui s'érode : KMW, *Journal of Finance* 2024 (McLean et Pontiff : −58 % après publication en moyenne).

### 5.2 Par année (PF ; 2020-2025)

2020 : 0,89 ; 2021 : 1,49 ; 2022 : 1,53 ; 2023 : 1,55 ; 2024 : 0,90 ; 2025 : 1,06.
- Deux années sur six sont perdantes.
- Sur 2008-2025, 5 années sur 18 sont perdantes : 2013, 2015, 2018, 2020 et 2024.

### 5.3 Par jour de la semaine (P_oos)

| Jour | Trades | PF | t |
|---|---:|---:|---:|
| Lundi | 294 | 0,84 | −1,18 |
| Mardi | 301 | 1,14 | 0,85 |
| Mercredi | 301 | 1,22 | 1,32 |
| Jeudi | 253 | 1,10 | 0,60 |
| Vendredi | 295 | 1,84 | 3,70 |

**Le vendredi porte une grande part de l'avantage.** Sur 2008-2025 : PF 1,74, t 5,92. Le lundi est le plus faible.
C'est une **observation faite après coup**. Elle n'est **pas** transformée en règle : filtrer sur le jour maintenant
serait du sur-ajustement, puisque la période a déjà été vue. Elle pourra devenir une hypothèse pré-enregistrée,
testée seulement sur des données futures (`docs/RAPPORT_FINAL.md`, prochaines étapes).

### 5.4 Par tercile de volatilité de la fenêtre (σ sur 20 jours)

- P_oos : bas PF 1,30 (t 2,19) ; moyen 1,08 (t 0,61) ; haut 1,21 (t 1,53).
- 2008-2025 : bas 1,12 ; moyen 1,24 ; haut 1,46.

Aucun régime de volatilité n'est systématiquement perdant. Aucun filtre de régime n'a donc été ajouté
(`docs/SPEC.md` §5).

### 5.5 Contrôles de calendrier (P_oos)

- **Semaines de décalage des heures d'été US/UE** : 100 trades, PF 1,06. Le reste de l'année : 1 344 trades,
  PF 1,21. Les règles horaires sont exprimées en heure de Francfort, et les semaines de décalage ne cachent pas de
  problème d'horloge.
- **Fins de mois** : 64 trades, PF 1,24. Le reste : PF 1,19.

### 5.6 Autres paires et expérience naturelle (diagnostics du cycle 2)

- **GBPUSD** (D3), mêmes fenêtres : PF 0,92 en 2020-2025.
- **USDJPY** (D4) : PF 0,87.
- L'avantage brut y est plus petit que les coûts. C'est cohérent avec la littérature : l'effet est le plus fort sur
  l'euro.
- **Ancres inversées** (D5, l'ancre 14:15 appliquée après 2016 et l'ancre 14:00 avant) : PF 0,65, t −14,7 sur
  2008-2025. Le motif suit l'heure du benchmark, ce n'est pas un artefact.

## 6. Monte Carlo

### 6.1 Validation (méthode, 10 % de trades sautés)

Source : `reports/c2/resume.json`, `monte_carlo_P_oos` ; risque 0,5 %, 1 444 trades.

- **Drawdown** : p50 3,65 % ; p95 6,47 % ; p99 8,36 %.
- **Rendement sur la période** : p05 +4,55 % ; p50 +16,37 %.
- **Probabilité de perte** : 1,1 %.
- **Rendement annuel composé réalisé** : 2,87 % ; drawdown maximal réalisé : 6,54 %.

### 6.2 Par profil de risque (sans trade sauté)

Source : `reports/surveillance/calibration_C6.json`, produit par `outils/surveillance.py calibrer`.

| Profil | Risque par trade | Arrêt de l'EA | DD p95 / p99 sur 250 trades (≈ 1 an) | DD p95 / p99 sur 1 444 trades | Rendement sur 250 trades p05 / p50 / p95 | P(perte) sur 1 an |
|---|---:|---:|---|---|---|---:|
| Prudent | 0,25 % | 10 % | 2,07 % / 2,67 % | 3,37 % / 4,32 % | −0,81 % / +1,43 % / +3,80 % | 14,7 % |
| Standard | 0,5 % | 15 % | 4,11 % / 5,27 % | 6,65 % / 8,50 % | −1,63 % / +2,86 % / +7,73 % | 15,0 % |
| Dynamique | 1 % | 20 % | 8,09 % / 10,31 % | 12,97 % / 16,38 % | −3,30 % / +5,72 % / +15,97 % | 15,3 % |

**Attention.** Ces bandes supposent que l'avenir ressemble à 2020-2025. Le holdout ne lui ressemble pas : son PF
de 0,84 correspond à un rendement d'environ −3 % en un an au profil Standard. La prudence recommandée par la méthode
(diviser l'attente par deux) ne suffit pas ici. Il faut **compter sur une espérance nulle ou négative** tant
qu'une démo n'a pas montré mieux.

## 7. Holdout (mesuré une seule fois)

Source : `reports/c2/holdout_C6.json` ; commande et détail mensuel dans `docs/CYCLE3_RESULTATS.md`.

| Mesure | 2025-12-01 → 2026-12-11 | Dont après le 2026-07-01 | Seuil |
|---|---:|---:|---|
| Trades | 250 | 114 | — |
| Taux de réussite | 45,6 % | 42,1 % | — |
| Gain moyen / perte moyenne (R) | 0,275 / −0,274 | 0,273 / −0,261 | — |
| Profit factor | **0,841** | 0,760 | ≥ 1,10 |
| Espérance (R) / t | −0,024 / −1,06 | −0,036 / −1,17 | — |
| Drawdown (risque 0,5 %) | 3,36 % | — | ≤ bande p95 : 4,07 % (OK) |
| Effet brut de la fenêtre / net par trade (pb) | +0,31 / −0,30 | +0,22 / −0,37 | — |

La partie postérieure au 2026-07-01 est la seule totalement à l'abri des souvenirs de marché du modèle (date de
connaissances : juin 2026). C'est aussi la plus mauvaise.

## 8. Code : parité, fumée, garde-fous

- **Parité EA ↔ simulateur** (`reports/parite/LISEZMOI.md`). Même fichier de barres, 2008-2025 :
  - C6 : 4 329 trades = 4 329, sorties à l'heure identiques à 100 % ;
  - C8 : 8 658 trades, parité exacte ;
  - C10 : un seul écart, expliqué par l'arrondi du stop au tick.
  - La v2.01 donne des trades identiques octet pour octet à la v2.00.
- **Tests de fumée** (`reports/fumee/LISEZMOI.md`) :
  - un mois dans le testeur avec la version instrumentée ASan/UBSan : 0 rejet, aucune erreur ;
  - mode réel simulé avec redémarrage pendant une position ouverte : position reprise et clôturée à l'heure,
    journal complété, export à jour.
- **Profils `.set`** (`sets/`, générés par `outils/genere_sets.py`) :
  - chargés dans l'émulateur : les 48 paramètres sont reconnus ;
  - le profil Standard reproduit exactement les défauts ;
  - Prudent et Dynamique ne changent que le volume.
- **Garde-fous durs codés dans l'EA** :
  - stop loss obligatoire ;
  - perte du jour maximale ;
  - drawdown maximal avec arrêt définitif et réarmement manuel ;
  - plafond d'entrées par jour et filtre de spread ;
  - durée minimale de 330 s avant toute clôture volontaire (contrat UE de Fusion) ;
  - état reconstruit au redémarrage.

## 9. Limites de cette validation

1. **Pas de passage dans le testeur MT5.** Ni ticks réels, ni spreads réels de Fusion, ni rapport `.htm`. Le
   simulateur et l'émulateur reproduisent les règles, pas le flux de prix du courtier.
2. **Données OANDA, pas Fusion.** Les prix moyens OANDA servent de référence et les coûts de Fusion sont modélisés
   à partir des spreads moyens publiés. Le spread réel à 13:45 Francfort, et surtout le glissement, sont les deux
   inconnues qui décident du résultat. La démo doit les mesurer (`docs/SURVEILLANCE.md`).
3. **Biais de mémoire.** L'effet a été publié (KMW 2024) bien avant la date de connaissances du modèle. Les cycles 2
   et 3 ont donc été conçus d'après une littérature connue. P_oos reste hors de l'échantillon de cette littérature.
   La partie du holdout postérieure à juin 2026 est la seule vraiment vierge.
4. **Le holdout est consommé.** Toute nouvelle variante devra être jugée sur des données postérieures au
   2026-12-11 (démo ou historique futur).
5. **Barres M1.** Le stop est testé sur les plus hauts et plus bas des barres d'une minute. Le simulateur
   python et l'émulateur appliquent la même convention. Les sorties au stop représentent environ 1 % des trades.
