# Cycle 2 — résultats du test pré-enregistré (2026-12-12)

Protocole : `docs/PREREG.md`, addendum 2, et `docs/prereg_cycle2.json`. Les deux ont été commités avant tout calcul
de rendement (commit d372320), le code ensuite (commit 2b538c6), puis le test a été lancé une seule fois.
Programme : `outils/exp_c2.py`. Résultats détaillés : `reports/c2/resume.json` et `resume.md`, plus les trades de
chaque variante. Données : OANDA M1 jusqu'au 2025-11-30 ; holdout non chargé.

## Règle testée
Le « W » du dollar autour du benchmark européen, sur EURUSD, sans paramètre optimisé :
- vente d'EURUSD pendant les 15 minutes avant le benchmark ;
- achat d'EURUSD pendant les 15 minutes après.

Benchmark : 14:15 heure de Francfort jusqu'au 30/06/2016, puis 14:00. Sont exclus les jours de décision de la
BCE, les fermetures TARGET et la fin d'année. Stop de catastrophe à 3 σ. Coûts Fusion Zero : environ 0,57 pb par
aller-retour, commission comptée sur le notionnel en dollars.

## Contrôle de reproduction : nos données retrouvent la littérature
Rendement brut moyen par fenêtre de 15 minutes, en points de base, dans le sens de l'EURUSD.

| Période | Avant le benchmark (nous / KMW) | Après le benchmark (nous / KMW) |
|---|---|---|
| 2008-07 → 2016-06 (ancre 14:15) | −1,46 / −0,89 (KMW : 2000–2016) | +1,38 / +0,96 |
| 2016-07 → 2019-12 (ancre 14:00) | −1,18 / −1,33 | +0,99 / +1,04 |
| **2020-01 → 2025-11 (hors échantillon de KMW)** | **−0,88** | **+0,69** |

- **Le motif suit l'institution.** D5 applique chaque ancre à la mauvaise période (14:15 après 2016, 14:00 avant).
  - Résultat net de coûts : PF 0,65, t = −14,7 sur 2008–2025.
  - *Correction de la revue (constat recherche-3).* Ce t net mélange l'effet et les coûts : un effet brut nul
    donnerait déjà un t net d'environ −8 à −10.
  - Le bon test porte sur l'effet brut (colonne `rw_bp` de `reports/c2/D5_trades.csv`). Il change bien de signe :
    −0,37 pb par trade, t −5,1 (−4,4 en Newey-West) sur 2008–2025.
  - Le retournement suit donc l'heure du benchmark, avec une preuve solide mais moins écrasante que ne le laissait
    croire le t net.
- **L'effet persiste après l'échantillon de la littérature**, à environ 70 % de sa taille de 2016–2019. La
  prévision du §5.11 était juste : à 75 % de l'effet, t ≈ 2,4 et échec au DSR.

## Résultats nets de coûts

| Variante | Période | Trades | Réussite | PF | Espérance (R) | t | Gain moyen (R) | Perte moyenne (R) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| C6, jambe avant | 2020–2025 (décisive) | 1 444 | 51,9 % | 1,19 | +0,023 | 2,53 | 0,277 | −0,251 |
| C6 | 2008–2025 | 4 210 | 55,4 % | 1,25 | +0,029 | 5,33 | 0,258 | −0,257 |
| C7, jambe après | 2020–2025 | 1 444 | 52,1 % | 1,07 | +0,009 | 0,97 | 0,271 | −0,276 |
| C7 | 2008–2025 | 4 210 | 52,9 % | 1,16 | +0,020 | 3,54 | 0,272 | −0,262 |
| C8, les deux | 2020–2025 | 2 888 | 52,0 % | 1,13 | +0,016 | 2,47 | 0,274 | −0,263 |
| C8 | 2008–2025 | 8 420 | 54,1 % | 1,20 | +0,024 | 6,24 | 0,265 | −0,260 |

À 0,5 % de risque par trade sur 2020–2025 :

| Variante | Rendement annuel composé | DD max | DD p95 Monte Carlo |
|---|---:|---:|---:|
| C6 | 2,9 % | 6,5 % | 6,5 % |
| C8 | 4,0 % | 9,2 % | 9,4 % |

## Portes (période décisive 2020-01 → 2025-11)

| Porte | C6 | C7 | C8 |
|---|---|---|---|
| ≥ 200 trades | OK | OK | OK |
| PF ≥ 1,25 | **1,19 ÉCHEC** | 1,07 ÉCHEC | 1,13 ÉCHEC |
| t ≥ 2 (C8 : aussi par jour) | 2,53 OK | 0,97 ÉCHEC | 2,47 / 2,40 OK |
| DSR ≥ 0,95 (N = 185) | **0,42 ÉCHEC** | 0,04 ÉCHEC | 0,39 ÉCHEC |
| WFE ≥ 0,5 | 0,93 OK | 1,96 OK | 1,09 OK |
| ≥ 60 % de fenêtres positives | 58 % ÉCHEC | 67 % OK | 75 % OK |
| DD Monte Carlo p95 ≤ 20 % | 6,5 % OK | 10,0 % OK | 9,4 % OK |
| Coûts × 1,5 : PF ≥ 1,10 | 1,03 ÉCHEC | 0,93 ÉCHEC | 0,98 ÉCHEC |
| Voisinage ≥ 70 % | 100 % OK | 62 % ÉCHEC | 62 % ÉCHEC |
| Pas d'alarme | OK | OK | OK |
| Espérance > 0 sur 2008–2025 | OK | OK | OK |

**Aucune variante ne passe. Le cycle 2 est en échec** (règle du §5.8). Retour en conception pour le cycle 3,
le dernier.

*Note de la revue (v2.02, `docs/VALIDATION.md` §3 et §6).* Les t et les Monte Carlo de ce tableau supposent des
trades indépendants.
- Corrigé de la dépendance entre trades (Newey-West, 60 retards), le t de C6 tombe de 2,53 à 1,79 : la porte t
  échoue aussi.
- Par blocs de 60 trades, le drawdown p95 de C6 passe de 6,5 % à 10,6 % sans trade sauté (10,4 % avec les 10 % de
  trades sautés du préenregistrement, qui rendent le calcul un peu moins prudent ; `docs/VALIDATION.md` §6.1).
- Le verdict du cycle n'en est pas changé.

## Diagnostics (non éligibles)
- D1, règle (a′), matinée 08:00 → benchmark : PF 1,09, t 1,29 en 2020–2025 (1,20 et 4,58 sur 2008–2025).
- D2, règle (a), avec la jambe de fin de journée : PF 1,02, t 0,30 en 2020–2025.
- D3, W sur GBPUSD : PF 0,92 ; D4, W sur USDJPY : PF 0,87. Négatifs après coûts : l'avantage brut y est plus petit
  que sur l'euro.
- D5, ancres inversées : PF 0,62, t net −9,7 en 2020–2025. Effet brut : −0,26 pb par trade, t −2,5 (−2,2 en
  Newey-West), alors qu'un effet brut nul donnerait déjà un t net d'environ −6. Confirme le mécanisme, avec la
  nuance ci-dessus.
- D6, C8 à plat 6 mois après un IS négatif : PF 1,11, t 1,82. Moins bien que la version toujours active.

## Lecture
- C'est une anomalie réelle, causale et documentée ; elle survit hors échantillon.
- Mais elle est mince face aux coûts d'un compte de détail. L'avantage brut tourne autour de 0,7 à 0,9 pb par
  jambe en 2020–2025, contre un coût de 0,57 pb par aller-retour.
- Le PF net reste sous 1,25, et le test de multiplicité (DSR, 185 essais comptés) n'est pas passé.
- Ce qui a été vu pendant ce cycle, à prendre en compte pour la suite :
  - jambes de 10 minutes : moins bonnes ;
  - jambes de 20 minutes : un peu meilleures (t 2,66 pour la jambe avant) ;
  - le multiple de stop k ne change presque rien ;
  - la jambe avant le benchmark est plus forte que la jambe après.
- Toute conception du cycle 3 tirée de ces observations a donc vu la période 2020–2025 : elle sera signalée comme
  telle, et le holdout (jamais chargé) reste le seul juge vraiment indépendant. *[Note de la revue, 2026-12-13 :
  ses fichiers étaient lus en mémoire puis écartés avant tout calcul ; voir `docs/VALIDATION.md` §1.]*
