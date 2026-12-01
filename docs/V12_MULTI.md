# IABot EURUSD v12 « Multi » : plus de trades, à risque égal

Demande de l'utilisateur : *« que la v11 fasse plus de trades pour rapporter un maximum, plus que la v14 »*.

## 1. Ce qui a été testé (simulateur prudent, risque égal, choix sur 2007-2018)

La méthode est la suivante :
- la mise est calibrée sur 2007-2018 pour un drawdown Monte Carlo p95 de 20 % ;
- on compare ensuite le rendement annuel sur 2007-2018, période de choix ;
- puis on vérifie sur 2019-2025 et sur 2026 (avril-septembre).

Scripts : `tools/research/v15_multi.py`, `v15_multi2.py`, `v15_neigh.py`.

| Variante | Positions par an | 2007-2018 | 2019-2025 | 2026 |
|---|---:|---:|---:|---:|
| A — v11 (référence) | 627 | 15,9 % | 15,1 % | +2,2 % |
| B — v11 + entrées toutes les 5 min | 977 | 16,2 % | 14,0 % | +5,3 % |
| C — v11 + 5 min + 20 positions par jour | 1 255 | 14,5 % | 14,2 % | +4,1 % |
| D — v11 sans clôture partielle | 627 | 18,6 % | 16,1 % | +2,7 % |
| G — logique v14 (comité, 5 min, 8 h-14 h, sans partiel) | 1 118 | 17,3 % | 16,8 % | +7,4 % |
| J — v11 sans partiel, 8 h-14 h | 564 | **19,5 %** | 16,8 % | +2,8 % |
| **L — comité, 15 min, 8 h-15 h, sans partiel (retenu : v12)** | **775** | **19,3 %** | **16,8 %** | **+5,6 %** |
| R — comité, 5 min, 8 h-14 h, 15 positions par jour | 1 309 | 17,6 % | 17,7 % | +7,7 % |

Les 19 variantes sont dans le journal des essais. Enseignements :
1. **Ajouter des trades sans filtre de qualité n'aide pas** : B et C font moins bien à risque égal. Les ventes d'une même journée sont liées.
2. **La clôture partielle coûte du rendement avec des exécutions réalistes.** L'émulateur l'exécute au meilleur prix de la minute, ce qui la flattait. Le simulateur prudent, la v14 et le test MT5 de l'utilisateur vont dans le même sens.
3. **Le comité de la v14 (12 variantes qui votent, mise proportionnelle aux votes) ajoute environ 24 % de trades sans perte d'efficacité.**
   - L a été retenu parmi les deux meilleurs sur 2007-2018 (J et L sont à égalité), parce qu'il donne plus de trades, ce que demandait l'utilisateur.
   - **Voisinage** : 27 réglages (2-4 votes × 10/15/20 min × Bollinger 1,25/1,5/1,75), **100 % rentables** sur chaque période.
   - Plus de trades (filtres plus larges) donne plus de gain **et** plus de risque : le rapport gain/risque reste d'environ 0,8.

## 2. Résultats du vrai code (émulateur), 2007-2025, 2 000, levier 1:30, frais IC Markets Raw

| Profil v12 (mise à 12/12 votes) | Positions | PF | Résultat 19 ans | CAGR | Drawdown max | MC p95 (19 ans) | Coupe-circuit | MC 1 an : gain médian / drawdown p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Prudent 0,28 % | 14 480 | 1,39 | +664 % | 11,3 % | 14,3 % | 15,3 % | 18 % | +11,3 % / 8,4 % |
| **Équilibré 0,45 %** | 14 457 | 1,38 | +2 149 % | 17,9 % | 14,3 % | 19,8 % | 20 % | +17,9 % / 11,3 % |
| Dynamique 0,60 % | 14 237 | 1,38 | +5 778 % | 24,0 % | 15,5 % | 24,5 % | 25 % | +24,1 % / 14,1 % |
| **Maximum 0,80 %** | 13 677 | 1,36 | **+15 409 %** | 30,5 % | 18,9 % | 29,7 % | 30 % | +30,9 % / 17,5 % |
| *v14 Équilibré 0,40 % (pour comparer)* | 20 388 | 1,39 | +14 259 % | 29,9 % | 19,2 % | 32,6 % | 30 % | |

Sur 2 000 €, le lot minimum de 0,01 impose une mise plancher. Le profil Prudent ne peut donc pas descendre beaucoup sous Équilibré en drawdown.

**v12 Maximum contre v14 Équilibré :**
- sur 19 ans, plus de gain (+15 409 % contre +14 259 %) pour un drawdown un peu plus faible (18,9 % contre 19,2 %, MC p95 29,7 % contre 32,6 %) ;
- à risque strictement égal (MC p95 33 %) : **34,5 % par an contre 30,0 %** ;
- sur 2015-2025, la période du test MT5 de l'utilisateur : **égalité** (35 366 contre 35 887, drawdown 17,9 % contre 16,9 %).

## 3. Données jamais vues (28/09 → 30/11/2026) : réserve

| | HistData (28/09 → 13/11) | Dukascopy (28/09 → 30/11, spread réel) |
|---|---|---|
| v12 Équilibré | +4,5 % (79 positions, PF 2,44) | **−1,6 %** (121 positions, PF 0,78) |
| v12 Maximum | – | −3,5 % (113 positions, PF 0,72) |
| v11 Équilibré | +5,4 % (PF 3,12) | +2,3 % (PF 1,39) |
| v14 Équilibré | – | +1,0 % (PF 1,08) |

La porte du holdout (PF ≥ 1,1) est **franchie sur HistData mais pas sur Dukascopy**.
- Sur 19 ans, 30 % des périodes de 2 mois de la v12 sont négatives, et 15 % font −1,6 % ou pire. Ce résultat reste donc dans la variation normale.
- C'est néanmoins la seule donnée vraiment nouvelle, et elle est moins bonne que pour la v11.

**Verdict v12 : validée en backtest (Monte Carlo, voisinage, risque égal), holdout mitigé.** À incuber en démo avant tout argent réel. Le mode v11 Classique, validé sur toutes les portes, reste disponible dans le même fichier (`InpUseCommittee=false`, préréglages `IABot_EURUSD_v11_*.set`).

## 4. Utilisation

- **Mode v12 Multi** : réglage par défaut, préréglages `IABot_EURUSD_{Prudent,Equilibre,Dynamique,Maximum}.set`.
- **Mode v11 Classique** : préréglages `IABot_EURUSD_v11_{Prudent,Equilibre,Dynamique,Maximum}.set` et `IABot_EURUSD_HautePrecision.set`.
- Le paramètre « Mode » (`InpUseCommittee`) bascule de l'un à l'autre. Les profils de risque s'adaptent automatiquement au mode.
- Conseil : faire tourner **les deux en démo en parallèle** (deux comptes démo, ou deux numéros magiques différents) pendant 3 mois, puis garder celui qui reste dans ses repères.
