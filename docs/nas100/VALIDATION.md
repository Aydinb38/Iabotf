# Validation — IABot NAS100

Ce document rassemble toutes les mesures faites sur la stratégie et sur le robot, dans l'ordre où elles ont été
faites. Chaque chiffre vient d'un calcul exécuté dans ce dépôt ; le fichier ou la commande qui le produit est indiqué.
Le détail chronologique (y compris les pistes abandonnées) est dans [`JOURNAL_ESSAIS.md`](JOURNAL_ESSAIS.md).

**Verdict : NON VALIDÉ au sens des règles du projet** ([`REGLES.md`](REGLES.md) §8.4). La porte du Sharpe dégonflé
n'est pas franchie (0,585 pour 0,95 exigé), et le test final sur la période de réserve, pré-enregistré et lancé une
seule fois, se solde par un **ÉCHEC** : facteur de profit 0,92 sur 153 trades. Selon les règles fixées avant ce test,
le test contredit l'avantage mesuré et **la stratégie ne doit pas être utilisée**, ni en réel ni en démonstration
(§ 6 et § 7).

## 1. Ce qui est mesuré

| Élément | Choix |
|---|---|
| Stratégie | C1G « momentum de séance confirmé par l'écart d'ouverture » ([`SPEC.md`](SPEC.md) §4) |
| Données | CFD Nasdaq 100, bougies M1, 2011 → novembre 2026 (sources publiques, [`ENVIRONNEMENT.md`](ENVIRONNEMENT.md) §3) |
| Exécution simulée | Décision à la clôture d'une bougie M1, ordre au marché à l'ouverture suivante ; stop avant objectif s'ils sont dans la même bougie |
| Coûts | Écart réel du flux minute par minute (1,4 point en séance) + 0,25 point de glissement par ordre au marché, 0,5 point sur stop |
| Unités | Rendements en points de base du prix (pb) et en multiples du risque (R = perte au stop) |

Découpage, fixé avant le premier test et verrouillé dans le code (`tools/nas100/nasdata.py`) :

| Période | Rôle | Regardée |
|---|---|---|
| 2011-01 → 2018-12 | Exploration : choix de la structure | librement (174 essais) |
| 2019-01 → 2025-06 | Décision : marche avant hors échantillon | à de nombreuses reprises (liste au journal § 3.7) ; aucune règle ni aucun paramètre du moteur n'a changé d'après les résultats, mais deux choix d'exécution du robot en dépendent (décision anticipée de 5 s, filtre d'écart maximal) |
| 2025-07 → 2026-11 | Réserve | **une seule fois**, après pré-enregistrement (§6) |

## 2. Marche avant sur la période de décision (2019-01 → 2025-06)

Procédure (`tools/nas100/wf.py`) : tous les six mois, les cinq réglages sont choisis sur les 24 mois précédents
(grille de 108 combinaisons, critère = Sharpe des résultats journaliers), puis appliqués tels quels aux six mois
suivants. Seuls ces six mois « jamais vus » comptent dans le résultat.

| Porte ([`REGLES.md`](REGLES.md) §8.4) | Seuil | Mesure | État |
|---|---|---|---|
| Trades hors échantillon | ≥ 200 | 762 | franchie |
| Profit factor net de coûts | ≥ 1,25 | 1,33 | franchie, mais dépend de 2021 (journal § 3.7 : sans 2021, PF 1,245) |
| Espérance, statistique t | ≥ 2 | +5,0 pb par trade, t = 2,93 | franchie, de justesse sans 2021 (t = 2,02) |
| **Sharpe dégonflé (DSR)** | **≥ 0,95** | **0,585** avec les 406 essais journalisés (0,727 en R ; 0,742 en comptant 102 familles d'essais) | **non franchie** |
| Efficacité de la marche avant | ≥ 0,5 | 0,64 | franchie, mais dépend de 2021 (sans 2021 : 0,40) et de 2024 (sans 2024 : 0,495, que le journal arrondit à 0,50) |
| Fenêtres de test rentables | ≥ 60 % | 11 sur 13 | franchie |
| Drawdown Monte Carlo p95 | ≤ 20 % | 12,6 % à 0,5 % de risque par trade (p99 : 15,8 %) | franchie |
| Coûts +50 % | PF ≥ 1,1 | 1,27 (1,20 en re-sélectionnant les paramètres) | franchie |
| Voisinage des paramètres | ≥ 70 % rentables | 108 combinaisons sur 108 (PF médian 1,32, minimum 1,17) | franchie |
| Alarme « trop beau » | PF > 3 ou Sharpe > 3 | PF 1,33, Sharpe 1,26 | pas d'alarme |
| Période de réserve | PF ≥ 1,1 et drawdown dans la bande | PF 0,92 ; repli 10,2 % pour une borne de 8,9 % (§6) | **non franchie : ÉCHEC** |

Fichiers : `reports/nas100/wf_hist.json`, `wf_oos_hist.csv`, `validation_wf_hist.json`.

**Pourquoi la porte DSR compte.** 406 configurations ont été évaluées pendant la recherche. Quand on essaie
beaucoup de variantes, la meilleure paraît bonne même si aucune n'a d'avantage. Le Sharpe dégonflé estime la
probabilité que le Sharpe observé dépasse ce que le hasard seul aurait produit avec autant d'essais : 58 % dans la
lecture stricte (406 essais), de 58 % à 94 % selon le compte des essais et l'unité (journal § 3.7), toujours sous
les 95 % exigés. C'est la raison du verdict.

Compte simulé (10 000 de dépôt, 0,5 % de risque par trade, valeur par défaut du robot, gains réinvestis, 6,5 ans) :

| Mesure | Valeur |
|---|---|
| Résultat total | +74,2 % (9,0 % par an) |
| Drawdown maximal | 9,9 % |
| Trades | 762 (118 par an) |
| Trades gagnants | 40,7 % |
| Gain moyen ÷ perte moyenne | 1,96 |
| Pertes consécutives (maximum) | 13 |
| Monte Carlo (10 000 tirages) : drawdown médian / p95 / p99 | 7,6 % / 12,6 % / 15,8 % |

Résultat par semestre (paramètres choisis sur les 24 mois précédents) :

| Semestre | k | stop | mémoire | objectif | trades/jour | Trades | Somme (R) | PF |
|---|---|---|---|---|---|---|---|---|
| 2019 S1 | 1,0 | 0,75 | 30 | 1,0 | 1 | 46 | +1,0 | 1,10 |
| 2019 S2 | 1,0 | 0,75 | 60 | 1,0 | 1 | 46 | +0,5 | 0,99 |
| 2020 S1 | 1,0 | 0,75 | 30 | 1,0 | 1 | 47 | +7,2 | 1,41 |
| 2020 S2 | 1,2 | 0,50 | 30 | 1,0 | 1 | 36 | +3,5 | 1,35 |
| 2021 S1 | 1,0 | 0,35 | 60 | 1,0 | 2 | 72 | +27,5 | 1,89 |
| 2021 S2 | 1,0 | 0,35 | 60 | 1,0 | 2 | 73 | +28,8 | 1,90 |
| 2022 S1 | 1,0 | 0,35 | 60 | 1,0 | 2 | 78 | −3,1 | 1,04 |
| 2022 S2 | 1,0 | 0,35 | 30 | 1,0 | 2 | 73 | +7,8 | 1,22 |
| 2023 S1 | 1,2 | 0,35 | 14 | 1,0 | 2 | 53 | +10,8 | 1,24 |
| 2023 S2 | 1,0 | 0,35 | 14 | 1,0 | 1 | 43 | −5,3 | 0,87 |
| 2024 S1 | 1,0 | 0,50 | 30 | 1,0 | 2 | 75 | +14,6 | 1,51 |
| 2024 S2 | 1,2 | 0,50 | 60 | 0 | 2 | 63 | +18,3 | 1,92 |
| 2025 S1 | 1,2 | 0,50 | 60 | 1,0 | 2 | 57 | +2,5 | 1,17 |

## 3. Robustesse (période de décision)

`tools/nas100/robust.py` → `reports/nas100/robustesse.json`.

| Épreuve | Résultat | Lecture |
|---|---|---|
| Coûts × 1,5 / × 2 / × 3 | PF 1,27 / 1,22 / 1,11 | L'avantage résiste à un doublement des coûts, plus guère à un triplement |
| Exécution retardée de 1 / 2 / 5 minutes | PF 1,23 / 1,16 / 1,09 | Sensible au retard : voir §4 |
| Sans les 10 meilleurs trades | PF 1,18 | |
| **Sans les 5 % meilleurs trades** | **PF 0,90** | **Le gain repose sur peu de grosses journées** ; le 1 % des meilleurs trades fait 32 % du gain |
| Achats seuls / ventes seules | PF 1,75 / **1,04** | Depuis 2019, les ventes sont à l'équilibre |
| Paramètres fixes « v1 » (sans re-sélection) | 849 trades, PF 1,20, t = 1,85 | La règle figée seule ne franchit pas la porte de 1,25 |
| Sens du jour tiré au hasard (500 tirages) | réel +38,3 % contre médiane +11,0 %, p = 0,006 | Sur 2019-2025, le filtre par l'écart d'ouverture apportait quelque chose |
| Mêmes règles sur le contrat à terme NQ / ES | PF 1,37 (t = 3,2) / 1,51 (t = 4,1) | Sur 2019-2025, l'effet se retrouvait sur d'autres flux de données (sur la réserve : NQ 0,89, ES 0,67, § 6) |
| Par année (R) | 2019 +1,5 · 2020 +10,7 · 2021 +56,2 · 2022 +4,7 · 2023 +5,5 · 2024 +32,9 · 2025 S1 +2,5 | Résultat irrégulier : deux années font l'essentiel |
| Pire creux | 20,7 R ; 189 séances sans nouveau sommet | Neuf mois sans progrès sont possibles |

## 4. Rejeu sur cotations tick par tick

`tools/nas100/tick_replay.py` → `reports/nas100/ticks_rejeu.json`, `ticks_rejeu_anticipation.json`.
Période couverte par les ticks achat/vente : 2021-06 → 2025-06.

| Mode | Trades | PF | pb par trade |
|---|---|---|---|
| Moteur M1 (modèle) | 521 | 1,30 | +4,5 |
| Ticks, décision à l'heure pile, exécution immédiate | 520 | 1,32 | +4,7 |
| … exécution retardée de 0,3 s / 1 s / 3 s / 10 s / 60 s | 521-526 | 1,26 / 1,20 / 1,18 / 1,21 / 1,22 | +4,0 à +2,8 |
| Ticks, décision anticipée de 1 à 10 s, délai 0 à 1 s (15 essais) | 512-517 | 1,35 à 1,39 | +5,1 à +5,7 |
| … dont décision **5 secondes avant** (réglage du robot), délai 0 / 0,3 / 1 s | 515 / 514 / 514 | 1,36 / 1,39 / 1,38 | +5,3 / +5,7 / +5,5 |

À l'heure pile, d'autres acteurs agissent au même instant : une seconde de retard coûte environ 1,5 pb par trade.
En décidant 5 secondes avant, le résultat devient insensible au délai tant que l'ordre est exécuté avant l'heure
pile, et seulement dans ce cas : avec 4,9 s de délai, PF 1,34 ; avec 6 s, il retombe à 1,23 (+3,6 pb, journal § 3.5).
C'est le réglage du robot (`InpAnticipationSec`). Ce choix a été fait sur 2021-2025 : c'est un degré de liberté de
plus, absent du compte de 406 essais (428 avec les 22 rejeux, journal § 3.5).

Dépassement réel des stops (176 stops) : 0,70 point en moyenne (médiane 0,31, 95ᵉ centile 1,78, maximum 31,96) ;
le modèle (0,5 point) est un peu optimiste sur la moyenne.

## 5. Le robot fait-il ce que dit le moteur ?

| Contrôle | Résultat |
|---|---|
| Compilation dans l'émulateur MQL5 (`tools/mql5emu/`), tout avertissement traité comme une erreur | 0 erreur, 0 avertissement |
| AddressSanitizer et UBSan | Aucun défaut signalé |
| Équivalence trade par trade avec le moteur, 2019-01 → 2025-06 (`tools/nas100/compare_emu.py`), réglages de signal par défaut fixes (1,2 ; 0,5 ; 60 ; 1,0 ; 2), lot fixe, sans glissement, sans décision anticipée, sans filtre d'écart ni coupe-circuits (conventions de `tools/nas100/holdout_ea.py`, appliquées par `tools/nas100/equivalence_emu.py`) | **761 trades sur 761** : mêmes jours, mêmes minutes d'entrée, mêmes sens, prix à 0,01 point près (une sortie décalée d'une minute, au même prix : journal § 3.6). Avec tous ses réglages par défaut (dans l'émulateur, qui n'exerce pas la décision anticipée de 5 s), le robot prend 748 trades : son filtre d'écart refuse 14 des 761 trades, et l'un de ces refus en libère un autre plus tard dans la journée. Résultats : `reports/nas100/equivalence_emu_2019_2025.json`. C'est une autre simulation que la marche avant du § 2 (762 trades, réglages changés chaque semestre) : avec ces réglages fixes, le moteur compte 761 trades sans glissement et 762 avec |
| Scénarios de pannes et de cas limites (`tools/nas100/emu_scenarios.py`) | **37 scénarios sur 37 conformes** (`reports/nas100/scenarios_emulateur.json`) |
| Relectures indépendantes du code ([`REVUE.md`](REVUE.md)) | Revue (deux relecteurs, un vérificateur) : 1 bloquant, 2 majeurs, 10 mineurs. Contre-revue des corrections (deux relecteurs, deux vérificateurs) : 3 majeurs, 8 mineurs, 1 information. Tout corrigé, sauf des points de spécification et de documentation et trois trous rares du journal d'exécution |
| Compilation dans MetaEditor, testeur de stratégie de MetaTrader 5 | **Non faits** : pas de Windows ici ([`GUIDE_INSTALLATION.md`](GUIDE_INSTALLATION.md)) |

Les 37 scénarios couvrent : requotes, stop refusé ou ignoré à l'ouverture, niveau de stops élevé, modes de
remplissage IOC et RETURN, compte netting, capital trop faible, redémarrage en pleine position (y compris une
position revenue sans stop), coupe-circuits (perte journalière, drawdown) et leur mémoire après redémarrage, clôture
impossible pendant des heures, dépôts et retraits, horloges du serveur (dont un serveur à l'heure d'été européenne),
jours fériés, historique troué au démarrage, clôture de la veille inhabituelle, journal d'exécution avec glissement
injecté, fichier de journal inaccessible.

## 6. Test final sur la période de réserve (2025-07 → 2026-11)

Le protocole a été écrit et publié avant l'ouverture (`JOURNAL_ESSAIS.md` § 4, commit `dc68e62`) : une seule mesure
principale, des seuils, trois issues possibles et la conclusion attachée à chacune. Le test a été lancé **une seule
fois**, le 16/12/2026 (`tools/nas100/holdout.py --unlock-holdout`), et son résultat publié tel quel (commit
`7706e3b`). Contrôles de procédure passés : fichiers d'entrée conformes aux empreintes figées
(`tools/nas100/entrees_figees.json`), 25 fenêtres antérieures de la marche avant identiques au rapport publié,
réglages de la première fenêtre conformes à ceux annoncés. Fichiers : `reports/nas100/holdout.json`,
`holdout_trades.csv`, `holdout_console.txt`, `holdout_ouverture.json`.

Procédure : la même marche avant qu'au § 2, poursuivie sur trois fenêtres jamais testées (aucun résultat de
cette stratégie n'y avait été calculé ; leur régime de marché, leurs coûts et des résultats publiés de variantes de la
même famille étaient en partie connus, journal § 3.8), avec
des paramètres choisis chaque fois sur les 24 mois précédents.

| Mesure principale | Condition | Résultat |
|---|---|---|
| Facteur de profit (rendements en % du prix, coûts du § 1) | RÉUSSI ≥ 1,10 ; ÉCHEC < 1,00 | **0,92** |
| Repli maximal du compte (10 000, 0,5 % de risque par trade) | RÉUSSI ≤ p95 de la bande attendue : 8,9 % pour 153 trades | **10,2 %** (médiane attendue 4,7 %, p99 11,8 %) |
| Nombre de trades et de séances | anomalie sous 100 trades ou 300 séances | 153 trades, 353 séances : pas d'anomalie |
| **Issue** | | **ÉCHEC** |

Autres mesures : −1,34 pb par trade, t = −0,45, 36,6 % de trades gagnants, somme +0,8 R ; compte simulé
10 000 → 10 015 (+0,15 %) en un an et cinq mois.

| Fenêtre | k | stop | mémoire | objectif | trades/jour | Trades | Somme (R) | PF |
|---|---|---|---|---|---|---|---|---|
| 2025-07 → 2025-12 | 1,2 | 0,5 | 60 | 1,0 | 2 | 58 | +6,1 | 1,16 |
| 2026-01 → 2026-06 | 1,5 | 0,5 | 60 | 1,0 | 1 | 29 | −9,8 | 0,36 |
| 2026-07 → 2026-11 | 1,0 | 0,5 | 30 | 1,0 | 2 | 66 | +4,5 | 1,03 |

**Ce que vaut ce résultat** (probabilités calculées avant l'ouverture, `JOURNAL_ESSAIS.md` § 4.3) : pour environ 150
trades, un ÉCHEC arrive 9 à 10 fois sur 100 si l'avantage mesuré sur la période de décision est intact, environ
25 fois sur 100 s'il est divisé par deux, une fois sur deux s'il n'existe pas. Un tel résultat est donc cinq à six
fois plus probable sans avantage qu'avec l'avantage mesuré. Il ne prouve pas que tout avantage a disparu ; il
contredit celui qui a été mesuré.

Analyses secondaires, fixées d'avance et descriptives (aucune ne change l'issue) :

| Analyse | Trades | PF | Lecture |
|---|---|---|---|
| Achats / ventes | 81 / 72 | 0,81 / 1,00 | Achats en perte, ventes à l'équilibre (+5,0 R) : aucun des deux sens ne porte l'avantage mesuré |
| Sans les 5 % de meilleurs trades | 145 | 0,65 | Attendu sous 1 dans 67 % des cas même avec un avantage intact |
| Coûts ×1,5 / ×2 / ×3 | 153 | 0,91 / 0,88 / 0,86 | Déjà sous 1 au coût mesuré |
| Exécution retardée de 1 / 2 / 5 min | 152 / 152 / 153 | 0,98 / 0,89 / 0,86 | |
| Contrats à terme NQ (données jusqu'au 24/11/2026) / ES (jusqu'au 31/07/2026 seulement), autres flux de données | 150 / 94 | 0,89 / 0,67 | Pas un défaut des données du CFD |
| Rejeu tick par tick, 2025-07 → 2026-05 (ticks disponibles jusqu'au 24/05/2026) | 80 à 82 | 0,87 robot (décision 5 s avant, délai 0,3 s) ; 0,82 à l'heure pile avec 1 s de délai ; 0,87 moteur M1 | Sur cette partie de la réserve, l'exécution simulée n'explique pas l'échec ; dépassement moyen des 30 stops : 0,68 point |
| Robot dans l'émulateur (EA du commit `dc68e62`) | 153 | — | 153 trades appariés avec le moteur sur 153 (mêmes conventions qu'au § 5), dont un à un prix de sortie différent ; compte avec les protections par défaut 10 000 → 10 026,21 |
| Paramètres fixes v1 (sans re-sélection) | 190 | 1,28 | t = 1,10 |
| Grille complète de 108 combinaisons | — | médiane 1,12 (0,84 à 1,59) | 88 % des combinaisons rentables |
| Piste hors échantillon complète 2019-01 → 2026-11 | 915 | 1,26 | t = 2,61 ; 83 % de ces trades étaient déjà connus : aucune porte n'y est recalculée |

La règle figée v1 et la médiane de la grille font mieux que la marche avant, mais la médiane de la grille tombe de
1,32 (2019-2025) à 1,12. Le réglage choisi pour le premier semestre 2026 (k = 1,5, un trade par jour) a perdu
9,8 R ; le repli maximal, du 24/11/2025 au 30/07/2026 (dates tirées de `holdout_trades.csv`), comprend aussi décembre
2025 (−4,2 R) et juillet 2026 (−7,5 R, détail par mois dans `holdout.json`). Retenir maintenant v1 ou la grille
d'après ce constat serait un choix fait après avoir vu le résultat ; ce n'est pas un résultat, et aucune de ces
lectures n'atteint une statistique t de 2.

Fichiers des analyses secondaires : `reports/nas100/holdout.json` (champ `secondaires`), `holdout_robot.json`,
`holdout_ticks.json`, `holdout_ticks_trades.csv`.

## 7. Conclusion

| Question | Réponse |
|---|---|
| Verdict au sens de `REGLES.md` § 8.4 | **NON VALIDÉ** : porte du Sharpe dégonflé non franchie (acquis avant le test final), porte de la période de réserve non franchie |
| Issue du test final | **ÉCHEC** (PF 0,92, repli 10,2 %, 153 trades) |
| Conclusion fixée d'avance pour cette issue (journal § 4.5) | « NON VALIDÉ, porte de la réserve non franchie, et le test contredit l'avantage mesuré : **ne pas l'utiliser** », ni en réel ni en démonstration |
| Le robot fait-il ce que dit le moteur ? | Oui (émulateur, lot fixe, sans glissement, sans décision anticipée, sans filtre d'écart ni coupe-circuits) : 761 trades sur 761 sur la période de décision avec les réglages de signal par défaut fixes (1,2 ; 0,5 ; 60 ; 1,0 ; 2), 153 sur 153 sur la réserve avec les réglages de la marche avant |
| L'exécution explique-t-elle l'échec ? | Non, pour l'exécution simulée : sur la partie couverte par les ticks (2025-07 → 24/05/2026, 80 à 81 trades), rejeu sur ticks (configuration du robot) et moteur M1 au même facteur de profit (0,87). L'exécution chez un courtier réel n'a pas été testée |

La période 2019-2025 montrait un avantage net de coûts (PF 1,33, t = 2,93), mais trouvé après 406 essais, et le
Sharpe dégonflé avertissait qu'il pouvait venir du nombre d'essais. Le test final, sur une période jamais testée,
contredit l'avantage mesuré. Le § 4.6 du journal prévoyait de livrer les réglages choisis pour la fenêtre en cours ;
l'issue ÉCHEC prime : ni ces réglages ni aucun profil ne sont livrés, et la règle de re-sélection de janvier 2027 est
sans objet. La période 2025-07 → 2026-11 est consommée pour toute variante future.
