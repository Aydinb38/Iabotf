# Synthèse de la recherche bibliographique

Ce document résume les 8 fichiers de `docs/recherche/sources/`. Il ne cite que ce qui est écrit dans ces fichiers. Aucun test n'a été fait ici : les chiffres sont ceux **annoncés par les sources**, sauf mention « calcul du fichier ».

## 0) Comment lire ce document

### L'essentiel en dix lignes

1. Aucune source lue ne montre un scalping d'indice très fréquent, à win rate élevé, sans martingale, gagnant net pendant longtemps en réel (PRA §6 ; TEND §6 ; IA §6). Ce n'est pas la preuve que c'est impossible.
2. Le sens du prochain petit mouvement est presque imprévisible avec les prix seuls. La **taille** du mouvement, elle, se prévoit bien.
3. Le coût décide de presque tout. Plus la cible est petite, plus le win rate exigé monte.
4. Un win rate élevé ne prouve rien : il se fabrique avec une petite cible et un grand stop.
5. Un filtre d'IA multiplie un avantage qui existe déjà. Il n'en crée pas.
6. Piste principale : partir de réservoirs d'occasions nombreuses, prévoir la taille du mouvement, puis ne trader que si la chance de gain prévue dépasse nettement le seuil de coût.
7. Les règles qui semblent gagner (zone de bruit, rejet du plus haut ou du plus bas de la veille) donnent au plus un ou deux trades par jour. Elles servent surtout de contexte.
8. arXiv 2605.04004 : **confirmé**. 14 familles testées, aucune ne remplit tous les critères.
9. Zone de bruit gagnante sur le Nasdaq-100 en 2026 : **confirmé, mais contesté** par deux autres tests.
10. Le banc d'essai doit d'abord prouver qu'il ne gagne rien sur un marché au hasard.

### Abréviations

| Code | Fichier |
|---|---|
| OUV | `sources/ouvertures_fermetures_gaps.md` |
| ZDB | `sources/zone_de_bruit_momentum_intraday.md` |
| PRA | `sources/pratique_scalping_cfd_execution.md` |
| LEAD | `sources/lead_lag_et_microstructure_ticks.md` |
| RET | `sources/retour_moyenne_vwap_exces.md` |
| IA | `sources/ia_selection_de_trades.md` |
| SAIS | `sources/saisonnalite_regimes_annonces.md` |
| TEND | `sources/tendance_replis_compression_liquidite.md` |

`RET S3` veut dire « source S3 du fichier RET ». `RET H3` veut dire « hypothèse H3 du fichier RET ». Les numéros sont **propres à chaque fichier** : `S1` n'est pas la même source dans `RET` et dans `IA`. Les références complètes et les liens sont dans les fichiers.

Petit lexique :

- **pb** : point de base, 0,01 %.
- **R** : le risque d'un trade (distance du stop). `0,1R` = un dixième de ce risque.
- **brut / net** : avant / après coûts.
- **t** : force d'une preuve statistique. Sous 2, on ne peut pas conclure.
- **PF** : gains totaux divisés par pertes totales. Au-dessus de 1, on gagne.
- **AUC** : qualité de tri d'un modèle. 0,50 = hasard.
- **SD** : écart-type. **ATR** : amplitude moyenne. **VWAP** : prix moyen pondéré depuis l'ouverture.
- **Témoin** : la même mécanique avec des entrées au hasard. Il faut le battre.

### Réserves générales

- Beaucoup de sources sont des sites de praticiens de 2026, non relus. Les fichiers les notent souvent « moyenne-faible ».
- Plusieurs tests viennent du même site (KruegerAlgorithms), avec des coûts d'environ 1,25 à 3 fois les spreads annoncés par Fusion Markets (calcul des fichiers). Ses verdicts « tué par les frais » sont donc **à re-mesurer**. Ses verdicts « perd avant frais » ou « ne bat pas le témoin » restent valables.
- Beaucoup de tests portent sur des futures, pas sur des CFD. Les volumes réels et les carnets d'ordres ne sont pas disponibles pour nous.
- Plusieurs fichiers citent la même étude. Cela ne fait pas plusieurs preuves.

## 1) Les faits les plus solides

### 1.1 Les règles simples ne passent presque jamais les frais

| Fait | Source |
|---|---|
| 14 familles de signaux sur le micro-future Nasdaq-100 en 5 minutes : aucune ne remplit les cinq critères | Mesfin 2026, arXiv 2605.04004 (ZDB S1, OUV S1, PRA S24, IA S2, SAIS S32, RET S21) |
| 7 846 règles techniques sur le S&P en 5 minutes : aucune significative | Marshall, Cahan et Cahan 2008 (TEND P13) |
| Cassure d'ouverture : 0 case gagnante sur 225 ; environ +1,57 M$ brut mais −6,49 M$ net | Fetna 2026 (OUV S43) |
| Cassure d'ouverture : 125 cases sur 144 positives avant frais, 1 après (541 179 trades) | Viprasol 2026 (OUV S33) |
| 34 stratégies publiées, 172 versions : 2 passent | RIP Backtest 2026 (OUV S26) |
| 21 idées de scalping sur le DAX : aucune gardée | Yousafzai 2026 (PRA S21) |
| 25 règles de cassure : aucune ne bat un marché au hasard | Krüger 2026 (PRA S28, TEND K16) |
| 3 308 règles « smart money » : cibles touchées comme au hasard | Krüger 2026 (TEND K8) |
| 963 fenêtres horaires sur indices : aucune positive après frais | Krüger 2026 (SAIS S10) |

### 1.2 Un bon win rate ne veut rien dire tout seul

- Win rate du hasard, sans coût : `SL / (SL + TP)`. Win rate nécessaire : `(SL + coût) / (SL + TP)`. Ne pas compter le spread deux fois si les distances partent déjà du prix d'exécution.
- 62,8 % des trades étaient gagnants, mais 16,2 % des traders gagnaient de l'argent (PRA S41).
- Un robot sur US100 a 66,7 % de gagnants ; il lui en fallait 84,3 % (PRA S25).
- Prendre de petits gains fait monter le win rate dans 68 cas sur 68, et perd dans 68 cas sur 68 (PRA S9).
- Contrer le VWAP : 61 à 72 % de gagnants, et une perte (RET S4, S5, E7).
- Jouer un comblement de gap au hasard, petite cible et grand stop : 77,7 % de gagnants, et une perte (OUV S15).
- Ajouter une cible monte le win rate et baisse le résultat dans environ 86 % des cas (TEND B22).

### 1.3 Le coût décide

- Win rate nécessaire pour un trade 1:1 sur le Nasdaq, selon la cible (TEND T37) :

| Cible et stop | 5 points | 10 points | 20 points | 40 points |
|---|---|---|---|---|
| Win rate nécessaire | 59,5 % | 54,8 % | 52,4 % | 51,2 % |

- Coût rapporté au risque sur le Nasdaq : 0,294R pour un stop sous 5 points, 0,112R entre 5 et 10, 0,058R entre 10 et 20, 0,026R au-delà (TEND B12).
- Part des mouvements plus grands que le coût, sur l'EUR/USD : 0,4 % en 1 seconde, 31,1 % en 1 minute, 51,8 % en 5 minutes, 59,8 % en 15 minutes (LEAD S9). À refaire sur nos indices.
- Coût divisé par le mouvement de 30 minutes : GER40 5,3 %, NAS100 6 %, US500 10,9 % (PRA S22).
- Le spread change beaucoup selon l'heure : de 2 à 17 fois. Sur le DAX, 1,302 point en journée et 8,0 points à 21 h UTC (PRA S16 à S18).
- Au-delà de 185 trades par an, les frais mangent 122 % du gain brut ; sous 55 trades, 23 % (TEND B21).

### 1.4 La taille du mouvement se prévoit, pas le sens

- L'amplitude des 2 prochaines heures se prévoit avec la normale de l'heure, corrigée par l'activité récente. Erreur d'environ 40 %, contre environ 46 % avec l'heure seule et environ 65 à 71 % avec l'ATR du jour (LEAD S16, SAIS S11, TEND K14 : même étude).
- Une moyenne mobile exponentielle des rendements au carré bat tous les modèles lourds pour la volatilité (IA S3).
- Pour le sens, sur US100 : +0,26 pb, t = 0,16 (IA S41). 98 variables et 79 combinaisons : aucune utilisable après frais (IA S42, LEAD S22). Grands modèles de séries temporelles : 0 sur 160 (IA S3, ZDB S25). LSTM sur le micro-future Nasdaq : 50,59 % (IA S1). 16 ans de Nasdaq : aucun avantage de sens ne survit (IA S4).
- La volatilité suit une horloge très stable, forte à l'ouverture et creuse à midi (SAIS S9, S12). En Europe, les pics de l'après-midi suivent l'horloge de New York (SAIS S6, S10).

### 1.5 Ticks et avance d'un indice sur l'autre

- Un retrait de liquidité se voit sur les ticks, mais le sens qui suit est un pile ou face (LEAD S10).
- 1 443 réglages de scalping sur ticks EUR/USD : aucun ne gagne à la fois en entraînement et en test (LEAD S9).
- L'avance entre indices existe de quelques millisecondes à 2 secondes. À la minute, elle vaut environ 0,05 pb depuis 2022 (LEAD S2). Au mieux, 0,58 fois le coût (LEAD S3).
- L'arbitrage de latence est interdit par Fusion Markets (LEAD S28, E23).

### 1.6 Retour à la moyenne

- Contrer la bande à 2 SD du VWAP perd **avant** les frais sur le Nasdaq en 1 minute (RET S3).
- Un scalping en 2 minutes sur le S&P : 18,5 trades par jour, 49,3 % de gagnants en 1:1, −2,32 $ brut et −33,08 $ net par trade (RET S12).
- Au contact d'une bande, un pari 1:1 revient d'abord dans 44 à 54 % des cas, décidé en 24 à 53 secondes en médiane (RET S2).
- Le VWAP n'est pas un aimant : il fait moins bien qu'un niveau miroir (RET S6).
- Les petits mouvements reviennent un peu, les grands continuent un peu (RET S18). L'effet est minuscule.
- Environ trois quarts du retour mesuré sur des prix de transaction est un simple va-et-vient entre bid et ask (RET E14).

### 1.7 Niveaux, cassures et compression

- La **distance** décide si un niveau est touché : 80 %, 47 %, 24 %, 7 % selon la tranche (TEND T28). De faux niveaux à la même distance font pareil (TEND T27, K2).
- Après un balayage de niveau : 49,9 % contre 50,0 % pour le témoin (TEND T41).
- Une compression annonce un marché **plus calme**, pas une explosion : 0,87 fois l'amplitude normale après un NR7 (TEND B6, T16).
- Les nombres ronds ne freinent pas le prix sur les indices : moins de rebonds que sur des grilles témoins (TEND T25).

### 1.8 Exécution et gestion

- Délai médian mesuré : 289 ms, et 644 ms pour les 10 % les plus lents (PRA S4). Autre mesure : 224 à 397 ms (LEAD S9).
- Un robot perd 11,8 % de son gain avec 500 ms de retard et 53,5 % avec 2 s (PRA S9).
- Une entrée limite sur CFD paie quand même le spread (PRA S54), et elle est surtout servie quand le prix part contre nous (PRA S51, S52).
- Déplacer le stop change très peu le résultat : 0,02R au plus (PRA S46). 3 780 façons de gérer un trade ne créent pas d'avantage (TEND K25).

### 1.9 Survie des particuliers

- France : 89,4 % de perdants, −10 887 € en moyenne ; pour les plus de 5 000 ordres, −75 394 € (AMF 2014, PRA S36).
- Brésil : 97 % de perdants parmi les day traders persistants (PRA S39).

### 1.10 Les effets de calendrier s'usent

- La dérive de nuit du S&P a disparu depuis 2021 (SAIS S13).
- La tendance de la dernière demi-heure est morte sur les indices américains depuis 2020 (OUV S13, S25, S9 ; ZDB S5, S4, S24).
- Annonces économiques : 580 tests, 29 réussites, soit ce que donne le hasard (SAIS S31).

## 2) Hypothèses testables, dédupliquées et classées

Ordre : ce qui aide un scalpeur qui trade beaucoup d'abord. « Gain attendu » veut dire **utilité attendue pour ScalpIA**, pas profit prouvé. Les idées semblables de plusieurs fichiers sont fusionnées.

Règles communes à toutes : signal calculé sur le prix milieu ; achat à l'ask, vente au bid ; entrée après la fin de la barre du signal ; achat et vente mesurés à part ; vrai résultat pour les sorties au temps ; chaque réglage essayé est compté.

**Chronologie.** Le classement dit l'intérêt, pas l'ordre. Les garde-fous (bloc F) se font **en premier**, puis COUT-1 et AMP-1, puis les réservoirs, puis le modèle.

### Bloc A. Mesures et décision : utiles à tous les trades

| Prio | ID | Famille | Définition précise | Origine | Gain | Coût |
|---|---|---|---|---|---|---|
| 1 | COUT-1 | Coût | Pour chaque indice, minute et durée T ∈ {1, 2, 5, 10, 15, 30 min} : amplitude médiane ÷ spread, et part des mouvements ≥ 2, 3 et 5 spreads. À l'heure de l'indice et à celle de New York. Garder les heures et durées qui paient le coût. | SAIS H1 ; LEAD H1 (S9) ; PRA H2, H17 (S22) | élevé | faible |
| 2 | AMP-1 | Amplitude | `prévue = normale de l'heure × activité 2 h^a × activité 6 h^b × k`. Trade seulement si prévue ÷ spread ≥ θ ∈ {2, 3, 5, 8}. SL et TP en multiples de l'amplitude prévue. À réajuster aux horizons du scalp (5 à 30 min). | SAIS H2, H3, H14 (S11) ; LEAD H2 (S16) ; TEND H22 (K14) ; PRA H16 ; ZDB H13 ; IA H13 (S3) | élevé | moyen |
| 3 | IA-1 | Décision IA | Avec `rr = TP/SL` et `p` calibrée : trader si `p × rr − (1 − p) − coût_R > m`, m ∈ {0 ; 0,05 ; 0,1 ; 0,2 ; 0,3}. Jamais un seuil fixe de 50 %. | IA H9 (S11) ; PRA H3 | élevé | faible |
| 4 | IA-2 | Décision IA | Seuil mobile : quantile des scores des ℓ derniers jours, ℓ ∈ {14, 21, 28, 60}, réglé pour 3 à 40 trades par jour. Tracer la courbe trades par jour → win rate → R net. | IA H23 (S39) | moyen | faible |
| 5 | IA-3 | Filtre IA | Modèle qui trie un réservoir d'occasions. Référence : la chance donnée par la seule géométrie et le coût. Témoin : filtres au hasard gardant la même part de trades. | IA H1, H2 (S4, S6, S31) ; TEND H24 ; RET H15 ; ZDB H14 | moyen | moyen |
| 6 | COUT-2 | Coût | Pas d'entrée si spread > q × normale de la même heure (q à balayer), ni de 16:45 à 18:30 New York. Reprendre quand le spread est redevenu normal. | LEAD H3 ; PRA H4, H5, H6 (S16 à S18) ; SAIS H15 ; TEND K26 | moyen | faible |

### Bloc B. Réservoirs d'occasions fréquentes

Aucun n'est annoncé gagnant seul. L'idée est de les donner à trier au modèle.

| Prio | ID | Famille | Définition précise | Origine | Gain | Coût |
|---|---|---|---|---|---|---|
| 7 | VWAP-1 | Retour à la moyenne | Premier contact du milieu avec VWAP ± 2 ou ± 3 SD après une barre close dedans. Qui vient d'abord : +d ou −d, d ∈ {0,25 ; 0,5 ; 1} pas de bande, sur barres 1 s. Tester aussi le sens inverse. | RET H9 (S2, S12) | moyen | moyen |
| 8 | VWAP-2 | Retour à la moyenne | Contrer la bande seulement dans des contextes fixés d'avance : 1er quart de séance, 30 premières minutes étroites, VWAP non plat. Stop ≥ un pas de bande. La règle sans contexte sert de témoin. | RET H1, H3 (S2, S3, S6) | moyen | faible |
| 9 | MVT-1 | Taille du mouvement | Pour T ∈ {2, 4, 8, 16, 32, 64} min, ranger la force du mouvement en dix tranches. Attendu : petits mouvements → retour ; grands → suite. Mesurer à +1, +5 et +15 min. | RET H4 (S18, S11) ; TEND H13 (T30, K25) ; SAIS H5 (S23) | moyen | faible |
| 10 | RET-1 | Retournement court | Si le rendement d'une minute dépasse k × la normale de cette minute (k ∈ {1 ; 1,5 ; 2 ; 3}), contrer pendant 2, 5 ou 10 min. Découper par heure : attendu plus fort en fin de matinée qu'à l'ouverture. | SAIS H4 (S5) | moyen | faible |
| 11 | CUSUM-1 | Entrées trouvées par l'IA | Événement quand le mouvement cumulé dépasse un seuil (2 à 6 spreads). Étiquette TP/SL/temps sur 10 à 60 min. Trader si p ≥ 0,60 ou ≤ 0,40, puis avec IA-1. Témoin : « prochaine bougie ». | IA H5 (S10) ; ZDB H14 | moyen | moyen |
| 12 | TICK-1 | Ticks | Rafale : le milieu bouge d'au moins D ∈ {1,5 ; 3 ; 5 ; 7} spreads en L ∈ {5, 15, 30, 60 s}. Tester « suivre » et « contrer », durée max 1 à 15 min. | LEAD H8 (S9, S10, S12) | faible | moyen |
| 13 | BOU-1 | Fausses cassures | Bougie 1 min qui dépasse l'extrême des 20 précédentes, clôture dans le range des 5 dernières, corps ≤ 30,43 %, mèche ≥ 43,64 %. Attendu : moins de nouveaux extrêmes ensuite. Filtre contre les entrées de cassure. | TEND H7 (P16) | moyen | faible |
| 14 | BOL-1 | Retour à la moyenne | Sortie de Bollinger(20, 2) en 1, 5 et 15 min, cible bande médiane, stop 1,5 ATR(14). Comparer RSI(14) entre 30 et 70 avec RSI extrême. | RET H2 (S11, S1) | faible | faible |
| 15 | VWAP-3 | Porte de coût | Écart G à une moyenne courte ou au VWAP ; s = écart-type de G. Contrer seulement si `abs(G) ≥ theta* = (demi + racine(demi² + 4s²)) / 2`, avec demi = demi-spread. Mesurer d'abord demi ÷ s par indice et par heure ; abandonner si > 2. | RET H5 (S19) ; LEAD H10 (S14) | faible | faible |
| 16 | IA-4 | Filtre IA | Troisième réponse du modèle : « le mouvement ne paiera pas les frais », si le mouvement à venir < k spreads, k de 1 à 4. | IA H24 (S40) | moyen | moyen |
| 17 | TICK-2 | Ticks | Vitesse ≥ 1,5 à 3 fois la normale horaire récente **et** déséquilibre hausses/baisses ≥ 0,4 à 0,8 sur les 10 à 50 derniers changements. Suivre ou contrer. | LEAD H11 (S21, S31, S11) | faible | moyen |
| 18 | TICK-3 | Ticks | Courbe « poussée → réponse » : mouvement des L dernières secondes contre celui des L suivantes (5 s à 30 min). Contrer si la réponse dépasse 2 fois le coût. | LEAD H9 (S12, S13, S15) | faible | moyen |
| 19 | TICK-4 | Ticks | Désordre (entropie) des ticks sur 120 s. Très faible désordre → grand mouvement à venir, sans dire le sens. Règle candidate : suivre le mouvement des 5 dernières minutes s'il est déjà lancé et l'activité forte. | LEAD H12 (E18, seconde main, 36 jours) | faible | moyen |

### Bloc C. Contexte pour les autres trades

| Prio | ID | Famille | Définition précise | Origine | Gain | Coût |
|---|---|---|---|---|---|---|
| 20 | ZDB-1 | Zone de bruit | À chaque minute, position z du prix par rapport à la zone de bruit, côté du VWAP, sortie déjà faite ou non. Attendu : rien pour abs(z) < 1 ; suite sur 30 à 60 min pour abs(z) > 1 du même côté que le VWAP. N'accepter des scalps que dans ce sens. | ZDB H3 (S2, S16, S1) | moyen | faible |
| 21 | REG-1 | Régime | Calme, normal, nerveux selon l'amplitude récente, avec deux seuils pour ne pas changer sans cesse. Règle distances, taille et seuil de coût, pas le style. | SAIS H11 (S37, S45) ; RET H10 (S29, S30) ; ZDB H11 | moyen | faible |
| 22 | ANN-1 | Annonces | Pas d'entrée de x min avant à y min après une annonce importante ; x et y mesurés sur notre spread. Donner aussi au modèle les minutes avant et depuis l'annonce. | SAIS H6, H7 (S24, S25, S31) ; LEAD H13 ; PRA H6 | moyen | moyen |
| 23 | NIV-1 | Niveaux | Table : chance de toucher un niveau selon distance ÷ amplitude restante et l'heure, contre un faux niveau à même distance. Règle les cibles. | TEND H4, H5 (T28, T1, T27) | moyen | faible |
| 24 | EUR-1 | Heures Europe | GER40, UK100, FRA40, EUSTX50 : trois blocs selon l'horloge de New York ; lundi et jours fermés aux États-Unis à part. | SAIS H8 (S6, S10) ; OUV H16 | faible | faible |
| 25 | MULTI-1 | IA | Entraîner sur plusieurs indices, trader un seul ; comparer au modèle d'un seul indice. | IA H26 | moyen | moyen |

### Bloc D. Règles à peu de trades par jour

| Prio | ID | Famille | Définition précise | Origine | Gain | Coût |
|---|---|---|---|---|---|---|
| 26 | NIV-2 | Rejet de niveau | La 1re barre de 15 min touche le plus bas de la veille (ou s'en approche à moins de 10 % de l'amplitude moyenne). Achat au-dessus du haut de la 1re barre verte parmi les 2 suivantes, avant T0 + 60 min. Stop sous le bas du jour, cible haut de la 1re barre. Miroir en vente. | OUV H12 (S31) ; TEND H1 (B3) ; RET H13 (E4) | moyen | faible |
| 27 | ZDB-2 | Zone de bruit | NAS100, contrôle chaque demi-heure de 10:00 à 15:30 New York : achat au-dessus de la zone et du VWAP, vente en dessous. Sortie au retour sous max(borne, VWAP), au plus tard à la clôture. Zone sur 14 jours. | ZDB H1, H5, H6 (S2, S3, S5) ; OUV H1 (S25, S27) | moyen | faible |
| 28 | ZDB-3 | Zone de bruit | Même règle, contrôle toutes les 1, 5, 15, 30 ou 60 min. Mesurer à part 1er, 2e, 3e trade et ré-entrées. | ZDB H2 (S23, E3) | faible | faible |
| 29 | ZDB-4 | Zone de bruit | Après une sortie validée, entrer sur repli de 25 à 100 % vers la borne, cible = prix de cassure, durée max 5 à 60 min. | ZDB H4 (S16, S8, S1) | faible | moyen |
| 30 | KEL-1 | Cassure | Barres 5 min. Canal = EMA20 ± 2 ATR(10). Achat quand une barre clôture au-dessus alors que la précédente était dedans ; miroir en vente. Sortie : retour sur la ligne du milieu, ou clôture de séance. Ajouter un stop de sécurité. | TEND H14 (B13) | moyen | faible |
| 31 | ORB-1 | Ouverture | Achat après clôture 5 min au-dessus du range 09:30-10:00 New York. Stop au bas, cible 1:1, sortie 13:55. Pas de trade si range > 0,85 %. Variantes 5 et 15 min, et vente, comme témoins. | ZDB H9 (S16) ; OUV H2, H3, H4 (S34, S43, S33) | faible | faible |
| 32 | IB-1 | Ouverture | Première cassure du range des 60 premières minutes, entre 10:30 et 13:30 New York (NAS100) ; même chose à la première heure sur GER40. | OUV H5 (S28) ; PRA H15 (S23) | faible | faible |
| 33 | DAX-1 | Ouverture Europe | Achat GER40 à 08:00 Francfort, sortie 09:00, si le GER40 a baissé la veille de 15:00 à 16:00 New York. | PRA H12 (S21) | faible | faible |
| 34 | GAP-1 | Gap | Contrer le gap, cible 25 ou 50 % du gap, stop 0,25 à 1 gap, durée 5 à 60 min. Comparer à la base de hasard. | OUV H6, H7 (S16, S15, S29) | faible | moyen |
| 35 | NUIT-1 | Ouverture | Contrer le mouvement de nuit s'il dépasse 0,5 à 2 écarts-types, à T0 + 0 à 10 min, sortie 15 à 60 min. | OUV H9 (S40, S54, S44) | faible | moyen |
| 36 | VAL-1 | Zone de valeur | Ouverture hors de la zone de valeur de la veille, puis deux périodes de 30 min closes dedans : viser le bord opposé. | OUV H13 (S30) ; TEND H20 (B17) | faible | moyen |
| 37 | EXT-1 | Excès | Mouvement de 10 à 120 min dépassant 4 à 10 fois la volatilité normale de l'heure : contrer 10 à 60 min, sauf spread anormal. | RET H6 (S23, S24) | faible | moyen |
| 38 | EXT-2 | Excès | Corps d'une barre 5 min ≥ 3 à 5 fois la médiane des 50 dernières : contrer 1 à 6 barres. | PRA H14 (S21, S24) | faible | faible |
| 39 | VWAP-4 | Tendance | Bougies 5 min. Premier croisement du jour entre EMA9 et VWAP : entrer dans ce sens, sortir à la clôture. Annoncé : +3,86 pb brut, +1,35 pb net (t 1,12). | TEND H21 (K10) | faible | faible |
| 40 | MIL-1 | Repli | US500 : après un mouvement de 0,15 à 0,3 amplitude du jour terminé, ordre limite au premier retour sur son milieu, dans le sens du mouvement. Cible juste après l'extrême, stop juste après le départ. | TEND H12 | faible | moyen |
| 41 | LIQ-1 | Niveaux | Balayage d'un niveau entre 16:01 et 03:00 New York, puis entrée contre le balayage. Achat au plus bas en priorité, vente mesurée à part. | TEND H2 (B1, T2, T4) | faible | faible |
| 42 | LIQ-2 | Niveaux | Suivre, au lieu de contrer, le premier contact d'un niveau récent. | TEND H3 (T41) | faible | faible |
| 43 | ROND-1 | Niveaux | Nombres ronds : ne pas contrer ; peut-être suivre ; ne pas mettre le stop juste derrière. | TEND H18 (T25, T26, T37) | faible | faible |
| 44 | ASIE-1 | Range asiatique | GER40 : range de 00:00 à 06:59 UTC. Première barre 15 min qui le traverse : suivre, cible une hauteur de range, stop au côté opposé. | TEND H23 (T42, T43) | faible | faible |
| 45 | H1-1 | Type de jour | Première heure ≥ 1,5 fois sa médiane : le jour a plus de chances d'être en tendance. Variable d'abord, trade ensuite. | TEND H17 (T40) | faible | faible |
| 46 | FIN-1 | Fin de séance | Suivre le sens de la journée dans la dernière demi-heure, sur GER40, UK100, FRA40, EUSTX50 (pas de test après 2020 trouvé). Indices américains en témoin nul. | OUV H10, H11 (S12, S13) ; ZDB H7, H8 (S20) | faible | faible |

### Bloc E. Témoins négatifs : on s'attend à un échec

Ils vérifient que le banc d'essai ne voit pas de gain là où les sources n'en voient pas.

| Prio | ID | Définition précise | Origine | Gain | Coût |
|---|---|---|---|---|---|
| 47 | NEG-1 | Repli EMA9/EMA20 et VWAP en 1 min (12,9 trades par séance annoncés, −0,67 $ brut). | TEND H11 (B12) | faible | faible |
| 48 | NEG-2 | Meilleure heure, meilleur jour, dérive de nuit, contre des jours mélangés. | SAIS H9 (S9, S10, S12, S13, S21, S22) ; OUV H15 | faible | faible |
| 49 | NEG-3 | Balayage puis reprise du niveau de la veille ; premier repli du mouvement d'ouverture. | TEND H6, H10 (T41, K8) ; RET H12 | faible | faible |
| 50 | NEG-4 | Squeeze, NR7 et étirement de Crabel comme signaux de cassure. | TEND H15, H16 (B6, B7, T16) ; OUV H14 | faible | faible |
| 51 | NEG-5 | Rattrapage entre indices à la minute. Contrôle seulement : la version ultra-rapide est interdite. | LEAD H4, H5, H6 (S2, S3) | faible | moyen |
| 52 | NEG-6 | Suivre le VWAP à chaque minute (17 % de gagnants annoncés). | ZDB H10 (S21) | faible | faible |
| 53 | NEG-7 | Détecteur « tendance ou range », modèle à états cachés, pivots. | SAIS H12, H13 (S39, S34) ; TEND H19 | faible | moyen |

### Bloc F. Garde-fous : à faire avant toute stratégie

| Prio | ID | Définition précise | Origine | Gain | Coût |
|---|---|---|---|---|---|
| 54 | GF-1 | Fuite du futur : modèle sur bruit pur (AUC attendue 0,50) ; variable « canari » ; décaler toutes les variables d'une minute. | IA H19, H27 (S15, S43) | élevé | faible |
| 55 | GF-2 | Marché au hasard : chaque bougie 1 min est retournée ou non à pile ou face, coûts gardés. La chaîne entière doit perdre à peu près le coût. | PRA H1 (S28) ; IA H20 ; TEND K16 | élevé | moyen |
| 56 | GF-3 | Étiquette honnête : sortie au temps à sa vraie valeur, jamais −1R ; test miroir achat/vente ; dérive retirée. | IA H3 (S4) | élevé | faible |
| 57 | GF-4 | Délai : rejouer avec 0,3 s, 1 s, 2 s et 1 min de retard ; glissement par type d'ordre et par heure. | IA H15 (S4) ; LEAD H15 ; PRA H7, H8 (S4, S9) | élevé | faible |
| 58 | GF-5 | Compter tous les essais (DSR, PBO) et calculer avant chaque test le plus petit gain visible. | IA H21, H22 (S14) | élevé | faible |
| 59 | GF-6 | Stabilité : par année, par régime, sans les 10 meilleurs trades, plusieurs graines, contre un filtre tiré au sort. | SAIS H17 (S45) ; IA H16 (S4) ; PRA H18, H19 | élevé | faible |
| 60 | GF-7 | Calibration : comparer aucune, sigmoïde, isotonique. Pas d'isotonique sous 1 000 exemples. | IA H8 (S19, S36) | moyen | faible |
| 61 | GF-8 | Même décision en Python et dans MT5 ; rejouer chaque journée de démo. Proposé : ≥ 90 % de trades appariés. | PRA H20 (S27, S10) ; IA S38 | élevé | moyen |
| 62 | GF-9 | Référence de sortie : TP, SL et durée fixes. Toute gestion de stop doit battre cette référence. | PRA H10, H11 (S46, S48) ; IA H4, H14 ; TEND K25 | moyen | faible |

Idées d'IA à garder pour l'optimisation finale : modèle de bout en bout (IA H6), course entre modèles (H7), seuil et volatilité (H10), poids des exemples selon le coût (H11), un modèle par régime (H12), cadence de ré-entraînement (H17), taille selon la probabilité (H18), pertes qui se suivent (H25).

### Règles séduisantes mais non prouvées

| ID | Annoncé | Pourquoi se méfier |
|---|---|---|
| NIV-2 | Future Dow : 281 trades, 65,5 % de gagnants, +52 $ net, PF 1,33 (OUV S31) | t de 1,58 au mieux ; environ 1 trade tous les 6 jours ; le hasard donnerait environ 68 % avec ces distances (calcul du fichier) |
| VAL-1 | S&P : 270 trades, 61,9 %, +100,86 $ (OUV S30) | Hasard d'environ 62 % (calcul du fichier) ; 90 à 93 % du gain dans 10 trades ; les achats perdent |
| ORB-1 | Nasdaq 2020-2026 : 54,5 %, +129,20 $ (ZDB S16) | −2,29 $ en 2010-2019 ; nul sur le S&P |
| KEL-1 | Nasdaq : +63,09 $, 39,8 %, PF 1,11 (TEND B13) | 77 % du gain dans 10 trades |
| DAX-1 | +1,45 pb, t = 1,75, 822 trades (PRA S21) | Une des 21 variantes essayées |
| IB-1 | Nasdaq : +85 et +105 $ (OUV S28) ; DAX : +2,03 pb, t ≈ 1,8 (PRA S23) | Non confirmé sur le S&P |

## 3) Variables recommandées pour le modèle d'IA

Tout doit être connu **avant** l'entrée. Diviser les distances par une amplitude ou par le spread. Ne jamais donner un prix brut.

| Groupe | Variables | Origine |
|---|---|---|
| Coût (à mettre d'abord) | Spread ÷ normale de l'heure ; coût en R ; coût ÷ amplitude prévue ; chance donnée par la géométrie seule ; SL et TP en spreads | IA H2 ; PRA H2 à H4 ; LEAD H2 ; TEND B12 |
| Amplitude | Normale de l'heure ; activité des 15, 30, 60, 120, 360 dernières minutes ; amplitude prévue ; volatilité inattendue ; moyenne exponentielle des carrés ; amplitude de la veille, de la nuit, des 30 et 60 premières minutes | SAIS H2, H3, H5, H14 ; IA S3 ; TEND T35 |
| Compression | Squeeze, NR7 : comme prévision de **calme**, pas de cassure | TEND H15, B6, T16 |
| Temps | Minute à New York et heure locale ; minutes depuis l'ouverture et avant la clôture ; proximité du changement de jour ; écart d'heure d'été ; jours fériés | SAIS H1, H8, H15 |
| Annonces | Minutes avant et depuis l'annonce ; type de jour | SAIS H6, H7 |
| Mouvement | Rendements de 1 à 120 min divisés par leur normale ; force de tendance ; taille du mouvement en part d'amplitude du jour ; RSI ; autocorrélation courte ; efficacité du trajet | RET H4, S11 ; TEND H13 ; SAIS H4 |
| Position | Distance au VWAP en SD ; pente du VWAP ; position dans la zone de bruit ; place dans le range du jour | RET H3 ; ZDB H3 |
| Niveaux | Distance aux haut, bas et clôture de la veille et aux extrêmes de la nuit ; âge du niveau ; premier contact ou non ; distance au nombre rond | TEND H1 à H4, H18 |
| Bougie | Place de la clôture dans la bougie ; bougie d'échec ; profondeur du repli | TEND H7, H8, P16 |
| Ticks | Vitesse, déséquilibre, désordre, rafale : toujours **rapportés à la normale récente de la même heure** | LEAD H8, H9, H11, H12 |
| Régime | Calme, normal, nerveux | SAIS H11 ; RET H10 |
| Autre indice | Rendement et régime d'un indice lié, strictement décalé dans le temps | LEAD H4 à H6 ; IA H26 |
| Contexte du trade | Sens ; type d'occasion ; résultats des trades **déjà fermés** | IA H25 ; RET H15 |
| Contrôle | Une colonne de bruit ; une variable canari (dans les tests seulement) | IA H19 |

À éviter : nombre brut de ticks (la cadence de nos données a changé, voir LEAD, D005), prix brut, volume réel, carnet, VIX supposé en direct, Fibonacci et structures « smart money » (TEND K8, T37), et toute unité de temps supérieure non encore fermée.

## 4) Échecs et pièges à ne pas reproduire

### Données et fuite du futur

1. **Bougie supérieure non fermée.** Un mauvais alignement donnait une AUC de 0,75 ; corrigé, 0,482 (IA S43).
2. **Entrée et sortie dans la même bougie.** Dans une stratégie VWAP, 78,6 % des trades se fermaient dans la bougie d'entrée, et 71,7 % de ces gains avaient touché l'objectif **avant** l'entrée (IA E21).
3. **Mesurer un retour sur des prix de transaction.** On mesure le va-et-vient bid/ask (RET E14).
4. **Plis de validation mélangés dans le temps.** Ils inventent un signal sur du bruit (IA S15).
5. **Filtre d'activité calculé après l'entrée.** Il a fabriqué un avantage fantôme (LEAD S21).
6. **Heures d'annonce écrites en dur** et heure d'été oubliée (SAIS H6, H8).

### Exécution

7. **Entrée « au niveau » alors que le prix est déjà plus loin.** Le PF passe de 2,73 à 1,342 (TEND T16).
8. **Ordre limite servi dès que le prix touche.** Exiger que le prix dépasse le niveau (ZDB H4, RET S12).
9. **Croire le testeur sur les stops.** En ticks réels, MT5 remplit les stops au tick déclencheur ; le délai ne les change pas (PRA S1, S3).
10. **Bougies bid seules et heures de changement de jour** (PRA S16 à S18, RET conventions).

### Jugement

11. **Prendre la géométrie pour de l'intelligence.** La seule formule de géométrie faisait aussi bien qu'un modèle : AUC 0,7569 contre 0,7555 (IA S4).
12. **Compter les sorties au temps comme −1R.** Cela fausse de 0,13R (IA S4).
13. **Ne compter que les trades « décidés »** et oublier ceux coupés au temps (IA H3).
14. **Prendre la hausse du marché pour un signal d'achat** (RET H7, IA H3).
15. **Garder le meilleur de 50 essais.** Il paraît « significatif » dans 92,3 % des cas, même sans avantage (IA S14).
16. **Juger un filtre au gain par trade.** Regarder aussi la somme et le résultat par jour. Un filtre a monté le win rate de 1,88 point et baissé le gain total de 37 % (IA S6).
17. **Ajouter des filtres.** 22 filtres sur 25 dégradent la stratégie (SAIS S45).
18. **Croire un gain porté par 10 trades ou une seule année** (OUV S30, TEND B13).
19. **Tester trop peu de trades.** Voir 0,05R demande environ 8 000 trades (calcul du fichier IA, H22).
20. **Croire le PF du test.** Des robots à 1,55-13,65 en test ont fait 0,20-1,04 en réel (IA S43).

### Conception du robot

21. Seuil réglé sur un modèle qui fuit : le robot ne prend plus aucun trade en réel (IA S43).
22. Changer de style selon le régime a coûté 294 894 $ dans un test (SAIS S37).
23. Ré-entrer en rafale contre une forte tendance (RET S3, S12).
24. Cible trop petite face au coût (section 1.3).
25. Sur CFD, compter sur les ordres limites pour éviter le spread (PRA S54).

## 5) Contradictions entre sources

| Sujet | D'un côté | De l'autre | Conséquence |
|---|---|---|---|
| Zone de bruit sur Nasdaq | Gagne : ZDB S3, S5, S17, S18 | Échoue : ZDB S22, S23 | Refaire le test, avec nos coûts |
| Début de séance pour contrer le VWAP | Meilleur moment : RET S2 | Pire moment : RET S3 | Heure en variable, pas en règle |
| Suivre les mouvements moyens | Un peu favorable sur CFD : TEND K25 | Non sur futures : TEND T30 | MVT-1, par indice |
| Balayage de niveau | L'achat est meilleur : TEND B1, T4 | La vente est meilleure sur indices américains : TEND T2 | Mesurer les deux sens |
| Range asiatique sur DAX | 53,7 % : TEND T42 | 52,4 % dans l'autre sens, 103 cas : TEND T43 | Preuve très faible |
| Règle des 80 % | Version gagnante : TEND B17, OUV S30 | Non confirmé : TEND T32, P18 | Comparer au hasard géométrique |
| Nombres ronds | Moins de rebonds : TEND T25, T26 | Rien de spécial : TEND T37, K7 | Au mieux un filtre |
| Première bougie d'ouverture | Contient une information avant frais : OUV S34 | Non : OUV S43 | Variable seulement |
| Retour à la moyenne et volatilité | Mieux dans un régime : RET S29 ; IA S12, S39 | L'inverse : RET S10, E8 | Non tranché, laisser l'IA mesurer |
| Dérive de nuit | Existe : SAIS S12 (1998-2020), E1 | Disparue : SAIS S13 (2021-2025) | Témoin négatif |
| Retournement court | Présent sans frais : LEAD S12, S15 | Suite tick par tick : LEAD S13 | Dépend de l'échelle : TICK-3 |
| Europe et États-Unis après ± 2 SD | Suite en Europe : RET S1 | Léger retour aux États-Unis : RET S1 | Ne pas copier une règle d'un indice à l'autre |
| Validation | Validation croisée purgée : IA E15 | Marche en avant : IA S15 | Marche en avant pour juger |
| Trois classes au lieu de deux | Utile sur métaux : IA S40 | Retirer les petits mouvements fait perdre jusqu'à 2,9 points de win rate : IA S39 | IA-4 à tester |
| Scalping chez Fusion Markets | Autorisé dans la FAQ : LEAD S28 | Le contrat VFSC cite le scalping parmi les fautes possibles ; le contrat européen l'interdit, et les robots aussi sans accord écrit (LEAD E23) | Faire confirmer par écrit pour le compte utilisé |

## 6) Faits annoncés par le propriétaire

### (a) arXiv 2605.04004 : confirmé

« 14 familles de signaux simples sur le Nasdaq-100 en 5 minutes, aucune ne remplit tous ses critères. »

- **Confirmé** par six fichiers ; article lu en entier (17 pages) selon ZDB S1. Auteur : M. Mesfin, mai 2026.
- Données : micro-future MNQ, 72 604 barres de 5 minutes, 947 jours, de décembre 2021 à 2025.
- Cinq critères : t ≥ 2 ; au moins 30 trades par période ; net positif ; même signe en 2023, 2024 et 2025 ; test de permutation.
- 11 familles gagnent 0,07 à 1,50 point brut, sous les 2,0 points de coût. Les 3 autres sont positives après coût, mais non prouvées :

| Famille | Net par trade | t | Trades |
|---|---|---|---|
| Cassure d'ouverture, achat, 75 min | +2,82 points | 0,88 | 447 |
| Inversion volatilité-volume-gap | +13,49 points | 1,26 | 35 |
| Suite de gap, vente | +14,52 points | 1,46 | 35 |

**À nuancer :**

- C'est un future, pas un CFD. Les 2,0 points de coût dépassent le spread NAS100 annoncé par Fusion (0,80 point, OUV S45). Les signaux à 0,8-1,5 point brut sont donc à re-mesurer chez nous.
- Un seul auteur, article non relu. Son seuil de permutation varie dans le texte (0,05 et 0,001).
- « Aucune famille » ne veut pas dire « rien ne passe ». Deux signaux présentés comme contrôles positifs passent : « RTH Confluence » (+11,82 points, t 3,11, 61,0 %, 196 trades) et « London B » (+4,09 points, t 4,30, 61,54 %, 247 trades). Mais ils ont été choisis après plus de 53 essais, et le second devient perdant avec une barre de retard (t −2,78).

### (b) Zone de bruit gagnante sur le Nasdaq-100 en 2026 : confirmé, mais contesté

« Un test de 2026 trouve la sortie de zone de bruit (Zarattini, Aziz, Barbon 2024) gagnante après frais sur le Nasdaq-100 en séance de New York. »

**Le test existe bien** : RIP Backtest 2026 (OUV S25 et S27 ; ZDB S5).

| Mesure annoncée | Valeur |
|---|---|
| Période | 2020 à septembre 2026 |
| Trades | 1 504, soit moins d'un par jour |
| Gain net par trade | +153,96 $ (environ 7,7 points), coût de 15,76 $ déduit |
| Win rate | 41,4 % |
| PF | 1,28 |
| t | 2,82 |
| Achats seuls | 747 trades, +203,78 $, 45,9 % |

Il est positif chaque année et sans ses 10 meilleurs trades.

- **Vont dans le même sens** : US100 en CFD avec vrai bid/ask (ZDB S3), Nasdaq (ZDB S17, résumé seul ; ZDB S18), QQQ (ZDB S4).
- **Vont contre** : EdgeLab trouve −1,58 pb brut par trade depuis 2024 (ZDB S22) ; Bailey trouve −0,015R sur 205 trades de validation, de 2025 à août 2026 (ZDB S23).

**Limites :** 22 versions essayées ; période de réserve déjà utilisée ; test en avant commencé seulement en octobre 2026 ; des trades déplacés au hasard gagnent aussi +52,78 $ ; la règle échoue sur le S&P, le Dow et l'or, et aux séances de Londres et d'Asie ; elle ne marche plus sur le S&P depuis 2025.

**Pour ScalpIA :** ce n'est pas un scalping (moins de 2 trades par jour, win rate d'environ 41 %). L'utiliser d'abord comme contexte (ZDB-1), puis la rejouer telle quelle (ZDB-2).

### Ce qu'il reste à vérifier nous-mêmes

1. Le spread réel de Fusion par indice et par heure : les chiffres utilisés sont des moyennes annoncées.
2. L'écart entre nos ticks de recherche et le flux Fusion (cadence D005, spread simulé D006).
3. Les signaux à 0,8-1,5 point brut d'arXiv 2605.04004, avec le spread de 0,80 point.
4. La zone de bruit sur nos ticks NAS100, surtout depuis 2024, là où les sources se contredisent.
5. Les verdicts « tué par les frais » de KruegerAlgorithms, avec nos coûts.
6. L'accord de Fusion Markets sur le scalping automatique pour l'entité du compte.
7. Les sources lues en résumé ou de seconde main : ZDB S17, LEAD E18.
