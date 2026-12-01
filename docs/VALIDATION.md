# Validation — IABot EURUSD v11

> Tous les chiffres viennent de tests réellement exécutés ; le chemin des fichiers est indiqué. Les tests « émulateur » exécutent
> le **vrai code MQL5** (traduit et compilé en C++) sur des bougies M1 réelles, **pas dans MetaTrader 5**. La référence finale reste
> votre testeur MT5 en ticks réels. Les performances passées ne garantissent rien ; ce n'est pas un conseil financier.

## 1. Verdict

**VALIDÉ** pour une incubation en démo puis un passage en réel au profil Prudent ou Équilibré, sur votre décision. Toutes les portes du §8.4 sont franchies (tableau 7). Deux réserves :
1. Les paramètres v10/v11 ont été choisis par les sessions précédentes en regardant 2007-2025 : les résultats « 19 ans » sont **en échantillon**. L'estimation honnête est celle du walk-forward (section 3), environ **deux fois moins** de rendement.
2. Le holdout (sept.-nov. 2026) est positif sur deux flux de données : HistData +5,4 % (PF 3,1) ; Dukascopy +2,3 % (PF 1,4). Mais il est court (71 à 102 positions) et dans une période où l'EURUSD a baissé, ce qui favorise un robot vendeur.

## 2. Résultats du vrai code (émulateur), 2007 → 2025, 2 000 au départ, levier 1:30, frais IC Markets Raw

Modèle de coûts : spread réel de chaque minute − 0,8 pip (plancher 0,1 pip), soit environ 0,3 pip médian, plus 7 USD de commission par lot aller-retour. Total d'environ 1,0 pip par trade, un peu plus prudent qu'IC Markets Raw (≈ 0,8 pip).

| Profil | Mise de base | Positions | Gagnantes (par position) | Profit factor | Résultat 19 ans | CAGR | Drawdown max | Ordres refusés |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Prudent | 0,20 % | 11 736 | 74,2 % | 1,42 | +1 000 % | 13,5 % | 8,4 % | 0 |
| **Équilibré** | **0,30 %** | 11 733 | 74,2 % | 1,39 | +3 131 % | 20,1 % | 10,4 % | 0 |
| Dynamique | 0,39 % | 11 437 | 74,0 % | 1,37 | +8 561 % | 26,6 % | 13,1 % | 0 |
| Maximum | 0,50 % | 10 784 | 73,8 % | 1,36 | +20 366 % | 32,5 % | 14,9 % | 0 |

Rapports : `reports/emu/v11_ic_2000_p{0,1,2,3}.txt` ; trades exportés par le robot lui-même : `reports/emu/files_p*/common/IABot_EURUSD_EURUSD_trades.csv`.

**Aucune année négative sur 19 ans**, quel que soit le profil. Pire année en Équilibré : +4,2 %. Environ 51 positions par mois (10 % des mois : moins de 34 ; 10 % : plus de 71). 71 % des mois sont positifs. Mois médian : +1,6 % ; 10 % des mois sont pires que −2,65 % ; pire mois : −5,4 %.

> **Attention aux montants composés** (+3 131 % = 2 000 → 64 600). Ils supposent que l'avantage se maintient 19 ans et que les paramètres choisis avec le recul restent les bons. Voir la section 3 pour l'estimation honnête.

## 3. Walk-forward (estimation honnête, hors échantillon)

Les 5 paramètres sont réoptimisés tous les 6 mois sur les 24 mois précédents, en prenant le centre du plateau, puis appliqués à l'aveugle aux 6 mois suivants. Il y a 34 fenêtres, de 2009 à 2025 (`tools/research/v14_wf.py`, `reports/wf_windows_*.csv`).

| Coûts | Trades OOS | PF (R) | t (par jour) | WFE | Fenêtres positives | CAGR à 0,39 % | Drawdown |
|---|---:|---:|---:|---:|---:|---:|---:|
| IC Raw (≈1,0 pip) | 7 067 | 1,34 | 4,8 | 0,76 | 79 % | 12,8 % | 23,9 % |
| +50 % | 5 643 | 1,36 | 4,5 | 0,77 | 76 % | 10,6 % | 13,5 % |
| +100 % | 5 118 | 1,31 | 3,8 | 0,72 | 76 % | 8,3 % | 14,7 % |

- Monte Carlo par journées des trades OOS (2 000, 0,39 %) : PF journalier 1,26 ; **DSR 0,951 avec 500 essais** ; drawdown p95 27,5 % (`reports/validation_wf_oos_raw_039.json`).
- Conclusion : **l'avantage existe hors échantillon**, mais les paramètres optimaux changent d'une fenêtre à l'autre. Les réglages fixes v10/v11 sont sur un plateau où tous les voisins sont rentables (section 4). Ils font mieux que la réoptimisation, qui n'est donc pas utilisée. Pour vos attentes, retenez plutôt **≈ 10 % par an en Équilibré** (WF à 0,30 %), pas 20 %.

## 4. Robustesse des paramètres

- **Voisinage** (±1 pas sur RSI, Bollinger, stop, amplitude de la veille, volatilité : 243 réglages). **100 % sont rentables** et positifs sur 2007-2012, 2013-2018 et 2019-2025. PF de 1,14 à 1,45 (médiane 1,34). Porte : ≥ 70 %.
- **Coûts** (paramètres fixes, simulateur prudent) :

| Coût par trade | PF | t (par jour) | Années négatives sur 19 |
|---|---:|---:|---:|
| ≈ 1,0 pip (IC Raw) | 1,36 | 6,4 | 0 |
| ≈ 1,45 pip (+50 %) | 1,30 | 5,4 | 1 |
| ≈ 1,9 pip (+100 %) | 1,24 | 4,4 | 2 |
| ≈ 2,4 pip (+150 %) | 1,18 | 3,4 | 2 |

- **Stop 3,5 ou 4 ATR** au lieu de 3 : pas mieux de façon fiable (19 et 14 semestres gagnés sur 38). Paramètre conservé.
- **Autres paires** : sans objet. L'hypothèse (faiblesse de l'euro en heures européennes) est propre à l'EUR, et le robot refuse de trader un autre symbole. Les balayages 24 h × 19 paires des versions précédentes (`tools/research/season24_all.csv`) n'avaient rien trouvé de stable ailleurs.

## 5. Monte Carlo par journées (les positions d'un même jour sont liées)

Méthode : on tire au hasard des journées entières avec remise (`outils/validation.py --par-jour`, `outils/mc_horizon.py`). Tirer les trades un par un sous-estimerait fortement le drawdown. Pour la v10.1 à 0,39 %, le drawdown historique était de 13,8 %, contre un p95 Monte Carlo de 30 % : la v10.1 était trop agressive, d'où la baisse des mises en v11.

| Profil (coupe-circuit) | Drawdown p95 sur 19 ans | p99 | Coupe-circuit touché en 19 ans | **1 an : gain médian** | 1 an : 5 % des cas pires que | 1 an : drawdown p95 | 1 an : probabilité de perte | 2 ans : gain médian |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Prudent (15 %) | 13,8 % | 16,4 % | 2,4 % | +13,8 % | +1,0 % | 8,1 % | 3,8 % | +28,8 % |
| **Équilibré (20 %)** | **19,6 %** | 23,4 % | 4,3 % | **+20,7 %** | +1,2 % | 11,7 % | 4,0 % | +44,3 % |
| Dynamique (25 %) | 24,7 % | 29,2 % | 4,3 % | +27,3 % | +1,7 % | 14,7 % | 3,9 % | +59,9 % |
| Maximum (30 %) | 29,6 % | 34,4 % | 4,3 % | +33,2 % | +0,8 % | 18,5 % | 4,5 % | +76,2 % |

Ces chiffres utilisent les paramètres choisis avec le recul. **Divisez les gains par deux** pour vos attentes, et comptez un drawdown plutôt vers le p95.

## 6. Holdout : données jamais vues, testées une fois

EURUSD M1 HistData du **28/09/2026 au 13/11/2026**. Les versions précédentes s'arrêtaient au 25/09/2026. Spread fixe 0,3 pip + 7 USD de commission, 2 000, levier 1:30 (`reports/holdout/`).

| Version | Positions | Gagnantes | PF | Résultat | Drawdown max |
|---|---:|---:|---:|---:|---:|
| **v11 Équilibré (code final), HistData 28/09 → 13/11** | 71 | 76,1 % | 3,12 | **+5,4 %** (+108) | 2,5 % |
| v10.1 (0,39 %, pour comparaison, sans sélection), HistData | 71 | 76,1 % | 2,86 | +7,2 % | 4,2 % |
| **v11 Équilibré, Dukascopy 28/09 → 30/11** (flux ECN, spread réel bid/ask : médiane 0,3 pip, p95 0,5 pip aux heures de trading) | 102 | 68,6 % | 1,39 | **+2,3 %** (+46) | 3,3 % |

Sur Dukascopy, octobre est à l'équilibre (+0,9 sur 49 positions) et novembre à +44,6 (53 positions). **Deux flux de données différents sur la même période donnent 71 et 102 positions et des PF de 3,1 et 1,4.** Les bougies M5 diffèrent légèrement, donc les signaux aussi. Le résultat Dukascopy, proche de la moyenne sur 19 ans (PF 1,39), est le plus représentatif.

Porte (PF ≥ 1,1, drawdown dans la bande p95) : **franchie sur les deux flux**. Réserves :
- 71 positions, c'est peu ;
- l'EURUSD est passé de 1,17 à 1,10 sur la période, un régime favorable aux ventes ;
- un PF supérieur à 3 n'est pas durable : la moyenne sur 19 ans est de 1,4.

Données : `data/fresh/` (régénérables avec `tools/data/dukascopy_m1.py` et HistData) ; rapports : `reports/holdout/`.

## 7. Portes du §8.4

| Critère | Seuil | Mesure | Statut |
|---|---|---|---|
| Trades OOS cumulés | ≥ 200 | 7 067 (walk-forward) | OK |
| Profit factor OOS net de coûts | ≥ 1,25 | 1,34 par trade / 1,26 par jour | OK |
| Espérance OOS, t-stat | > 0, t ≥ 2 | +0,075 R, t = 4,8 par jour | OK |
| Sharpe dégonflé (500 essais) | ≥ 0,95 | 0,951 (WF OOS) ; 1,000 (19 ans) | OK, de justesse en OOS |
| WFE | ≥ 0,5 | 0,76 | OK |
| Fenêtres WF rentables | ≥ 60 % | 79 % | OK |
| Drawdown Monte Carlo p95 ≤ toléré | coupe-circuit du profil | 13,8 / 19,6 / 24,7 / 29,6 % pour 15 / 20 / 25 / 30 % | OK |
| Coûts +50 % | PF ≥ 1,1 | 1,30 (fixe) ; 1,36 (WF) | OK |
| Voisinage | ≥ 70 % rentables | 100 % | OK |
| Holdout | PF ≥ 1,1, drawdown dans la bande | HistData PF 3,12, drawdown 2,5 % ; Dukascopy PF 1,39, drawdown 3,3 % | OK (petits échantillons) |
| Alarme PF > 3 ou Sharpe > 3 | à expliquer | PF 3,12 sur le seul holdout | Expliqué : 71 trades dans une baisse de l'EURUSD ; 1,4 sur 19 ans |

## 8. Vérification du code (19 scénarios automatiques)

Voir `tools/verify/last_report_eurusd.md` : compilation stricte, SL/TP sur 100 % des trades, risque conforme, horaires, requotes, modes de remplissage, compte netting, petit capital, perte journalière, coupe-circuit, news, redémarrage en pleine position, AddressSanitizer et UBSan.
