# Relecture critique « statistiques et score » — étape 1, avant le gel des juges

- Relecteur : sous-agent au contexte vierge, nom « statistiques ».
- Deux passes. Le 2026-12-18 : lecture complète et essais e01 à e24. Le 2026-12-19 : code relu ligne à ligne, essais de la première passe rejoués sur l'état actuel du dépôt (sorties identiques, hors durées et horodatage), vingt essais nouveaux (p01 à p20), numéros de ligne revérifiés un par un.
- Je n'ai rien modifié dans le dépôt. Ce rapport est le seul fichier que j'y ai écrit.
- Je n'ai ouvert ni les données scellées ni la zone de contrôle. Mes essais utilisent des données fabriquées. (Un seul essai de la première passe lisait un mois de données réelles de la zone de recherche, USTEC mars 2024. Il portait sur le moteur et n'est plus cité ici : voir la fin de la section 3.)
- Version relue : commit `b273e17`. Début des empreintes SHA-256, les mêmes aux deux passes :
  `stats.py 7e851e39b1bb4a82`, `score.py ef8c91046bb39647`, `temoin.py bc60d8ae0862161b`, `comparer.py e6fb17231faa38b5`,
  `stabilite.py 8dee881c4c9fe12f`, `verdict_final.py 114a0c6db53aeb05`, `boucle.py 3946b1bc02451754`, `decoupage.json 734b0d759dcf1c62`.
- Aucune formule n'est citée de mémoire : chacune a été recalculée ou comparée à une simulation.
- Numérotation : une première version de ce fichier numérotait les remarques R1 à R22. Elles sont ici numérotées S01 à S23, comme demandé. La table de correspondance est en section 7.

## En bref

Les formules sont justes. Le score du §3, le bootstrap, le Deflated Sharpe Ratio et la valeur p du témoin calculent bien ce qu'ils annoncent.

Deux défauts généraux :

1. **Les juges croient ce qu'on leur donne** : la table des ordres, la liste des journées, le nombre d'essais, le fichier de comparaison, les chiffres du verdict.
2. **La correction du nombre d'essais n'est branchée nulle part.** Aucun juge ne l'applique pendant les étapes 2 à 8, et le compteur peut rester trop petit.

Vingt-trois remarques :

| Gravité | Nombre | Les plus lourdes |
|---|---|---|
| BLOQUANT | 3 | S01 des frais vides, négatifs ou absents, ou un numéro de groupe vide, effacent les pertes ; S02 le score monte avec la taille des ordres, même jusqu'à la ruine ; S03 la règle « candidat contre champion », répétée tour après tour, fabrique de faux progrès |
| IMPORTANT | 12 | S04 le nombre d'essais est déclaré à la main (compteur à 0 alors que le banc de l'étape 2 note 40 384 essais) ; S05 le verdict final ne recalcule rien ; S07 le numéro de groupe est déclaré : en rangeant des ordres de jours différents dans un même groupe, une stratégie sans valeur obtient un score positif 4 fois sur 10 au lieu de 7 fois sur 100 ; S09-S10 trous de la règle de stabilité ; S11 le témoin est battu sans talent dans un marché qui monte ; S13 « AMÉLIORÉ » accepté sur un fichier écrit à la main ; S14 le juge du score accepte des ordres datés dans la zone scellée ; S15 aucune correction du nombre d'essais aux étapes 2 à 8 |
| MINEUR | 8 | voir la liste |

Contre les faux champions fabriqués par la répétition des essais (S03, S04, S15), l'épreuve finale sur données scellées protège encore, parce que ces données n'ont jamais servi. Mais les scores affichés pendant les étapes 2 à 8 seront trop beaux. Et cette protection ne joue pas pour S01, S02, S05, S07 et S14, qui touchent l'épreuve finale elle-même.

**À décider avant le gel**, parce que cela change la valeur du score ou d'un seuil, et qu'un juge figé ne se modifie plus : la formule du score face à la taille (S02), la règle de comparaison et de départage (S03), ce qu'est un trade pour le juge (S07), le niveau de la borne basse (S12), le test de la zone de contrôle (S10), la variance utilisée par le Deflated Sharpe (S04, S19), le second témoin (S11).

## 1. Périmètre lu

Lus en entier, deux fois (périmètre) :

| Fichier | Lignes |
|---|---|
| `outils/stats.py` | 173 |
| `outils/score.py` | 209 |
| `outils/temoin.py` | 94 |
| `outils/comparer.py` | 117 |
| `outils/stabilite.py` | 127 |
| `outils/verdict_final.py` | 113 |
| `outils/boucle.py` (surtout `compte_essais` l.246-262, `cmd_fermer` l.149-214, arguments l.265-301) | 305 |
| `labo/config/decoupage.json` | 16 |

Lus pour comprendre (hors périmètre) : `docs/REGLES.md` (149), `docs/fiches/etape_01.md` (15), `docs/DECISIONS.md`, `docs/ETAT.md`, `rapports/etape1/relecture/moteur.md` (pour ne pas répéter ses remarques), `outils/temps.py` (118), `outils/interdits.py` (144), `outils/tests_pieges.py` (640), `outils/porte.py` (410), `outils/scelle.py` (156), `outils/reproduire.py` (109), `outils/empreintes.py`, `labo/moteur.py` (424), `labo/marche.py` (53), `labo/donnees/acces.py`, `labo/couts.py` (60), `labo/calendrier.py` (136), `labo/config/moteur.json`, `labo/config/couts.json` ; en partie `outils/verifier_livraison.py` (l.60-174), `labo/banc/etape2.py` (l.1-40, 130-321), `labo/banc/calculs.py` (l.60-90), `labo/banc/jeu.py` (l.95-145), `outils/mt5/tester.sh` (l.14-30, 150-162).

Comment lire les preuves. Chaque essai est un script posé hors du dépôt. Les commandes ont toutes la forme
`cd /home/user/Iabotf && python3 <script>`, avec `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1` et `NUMBA_CACHE_DIR` hors du dépôt (1 cœur, rien n'est écrit dans le dépôt). Les lignes entre trois accents graves sont recopiées des sorties enregistrées. La liste des scripts et de leurs sorties est en section 6.

## 2. Ce que j'ai vérifié et trouvé juste

1. **Formule du §3.** La moyenne des gains du jour est bien égale à N par jour × (WR × G − (1 − WR) × P), G et P nets de frais. Sortie de `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e01_score.py` : `juge 0.18160167430793778 | recalcul direct 0.18160167430793778 | N*(WR*G-(1-WR)*P) 0.1816016743079376`. Win rate et trades par jour identiques à mon recalcul.
2. **Règles du §3 respectées quand la table est honnête.** Un trade ne gagne que net de frais (`score.py:94`, piège A16) ; les ordres d'un même `groupe` font un seul trade (piège A14) ; une perte ouverte compte comme une perte (pièges A11, A12) ; les jours sans trade comptent quand ils sont déclarés (piège A15) ; la part de journées gagnantes est publiée (`score.py:141`) et suivie par `comparer` (`comparer.py:37`).
3. **Prix, taille, sens ou heure absents.** Un prix ou une taille NaN donne bien REJET (essai e14). Un sens vide ou nul, une heure de sortie vide donnent aussi REJET (essai e20). Une position gardée d'une séance à l'autre donne REJET (essai e16) : l'absence de swap dans les frais est donc cohérente.
4. **Bootstrap stationnaire** (essai e03) : longueur moyenne des blocs 9,91 pour 10 demandée ; chaque journée apparaît en moyenne 0,94 à 1,05 fois ; probabilité qu'une journée manque dans un tirage 0,3668 (théorie : 0,3679) ; écart-type de la moyenne d'un bruit blanc 0,03028 contre 0,03090 attendu ; même résultat à chaque relance (graine fixe) ; taille de bloc 5 pour 128 et 140 journées, 7 pour 400, 11 pour 1300.
5. **Deflated Sharpe Ratio** (essai e05) : `_phi_inv` juste à 7e-9 près, `_phi` à 1e-16 ; formule du plus grand Sharpe attendu parmi N essais : 2,7655 contre 2,7464 simulé (N = 200), 3,2551 contre 3,2424 (N = 1000), donc juste et un peu prudente (sauf N = 2 : 0,52 contre 0,57) ; écart-type du Sharpe avec asymétrie et aplatissement : 0,04488 contre 0,04496 simulé (loi normale), 0,04699 contre 0,04735 (scalpeur, asymétrie −1,55), 0,04532 contre 0,04537 (Student 5). Avec le vrai nombre d'essais, le meilleur de N stratégies sans valeur n'est validé que dans 0 à 0,6 % des cas, contre 90 à 100 % sans correction. (Limite : pour des gains rares et très gros, ma simulation de l'écart-type n'aboutit pas, car certaines séries tirées n'ont aucun gain ; le taux de faux champions validés, lui, y reste à 0 %.)
6. **Témoin au hasard** (essais e07 et e08) : chaque ordre garde ensemble son heure de New York, son objectif, son stop, sa durée et son heure limite, même à travers le changement d'heure ; 50,1 % d'achats ; sur un marché immobile le témoin perd exactement le spread (−2,2222 pb par jour), donc mêmes frais ; valeur p = (1 + nombre de témoins au moins aussi bons) / (1 + nombre de témoins), une égalité compte contre la stratégie. Calibrage : pour 200 stratégies sans talent dont le sens est tiré au hasard, p < 0,01 dans 1,0 % des cas (attendu 1 %), p < 0,05 dans 5,5 %, p < 0,10 dans 10,5 % ; en ne tradant que les jours agités (199 stratégies) : 0,5 %, 4,5 %, 8,5 %.
7. **Verdict final : aucune ligne vraie quand une donnée manque** (essais e09 et p07) : dossier vide → NON VALIDÉ avec les 10 lignes manquantes ; valeur absente ou NaN → ligne fausse. (Réserves : voir S05.)
8. **Cas limites du score** (essais e01 et p07) : aucun trade → score 0 sans plantage ; une seule journée ou aucune → REJET ; tous les trades à zéro → score 0 ; prix ou taille infinis → REJET ; heures en millisecondes → REJET.
9. **Les 24 pièges existants A et B** sont attrapés quand je les relance sans rien écrire (essai e10 : `24 / 24 attrapes`).
10. **Une comparaison isolée** tient le niveau annoncé de 10 % : 9,7 % de faux progrès sur 2000 candidats sans valeur (essai p02, dernière ligne), 10,7 % sur 600 (essai p10, première ligne). Le problème vient de l'enchaînement (S03).
11. **Les fichiers de mon périmètre sont tous dans la liste des juges à geler** (`outils/empreintes.py:26-39`).

## 3. Remarques

### BLOQUANT

#### S01 — BLOQUANT — `outils/score.py:48, 53-57` et `:68` — Des frais vides (NaN), négatifs ou absents, ou un numéro de groupe vide, effacent les pertes

**Ce qui se passe.** Le rendement d'un ordre est `fraction × (brut − frais_frac)`. Rien ne contrôle `frais_frac`.
- Si la case est vide (NaN), le rendement de l'ordre devient NaN ; puis la somme par trade de pandas (ligne 68) saute les NaN sans rien dire : le trade compte pour 0. La perte a disparu et le verdict reste « OK ».
- Des frais négatifs sont acceptés tels quels : ils ajoutent du gain à chaque trade.
- Si la colonne `frais_frac` manque, les frais valent 0 sans aucun message (ligne 54) : elle n'est pas dans les colonnes exigées (ligne 48).
- (Les prix et la taille, eux, sont bien contrôlés.)

Deux autres colonnes ont le même défaut :
- `groupe` : un ordre dont la case `groupe` est vide est retiré sans rien dire par le regroupement de la ligne 68. Il sort du calcul. Le rapport affiche alors moins de trades que d'ordres, mais le verdict reste « OK » ;
- `sens` : il n'est contrôlé qu'après conversion en nombre entier (`outils/interdits.py:38, 52`), alors que le score l'utilise en nombre décimal (`score.py:55`). Un sens de ±1,9 passe pour ±1 et multiplie le résultat de l'ordre par 1,9.

**Pourquoi c'est grave.** Une stratégie perdante sort avec un score positif et `comparer` la déclare meilleure que la version honnête. Pour les cases vides ou la colonne absente, cela peut arriver sans tricher : un fichier CSV du testeur MT5 dont une colonne (commission, swap, numéro de trade) manque ou a des cases vides donne ce résultat à la lecture (`score.py:189`). Le sens de ±1,9, lui, ne peut venir que d'une table falsifiée.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e14_nan_groupes.py` (stratégie à 45 % de gagnants, objectif = stop) :

```
honnete                               : OK score -2.840 gain -2.020 win rate 0.450 trades 2000
frais_frac = NaN sur les perdants     : OK score +8.580 gain +8.990 win rate 0.450 perte moyenne -0.000 trades 2000 | comparer -> candidat (score au-delà du bruit)
prix_sortie = NaN sur les perdants    : REJET ['exécution impossible : prix nuls, négatifs ou non finis']
frais_frac = -5 pb (frais negatifs)   : OK score +17.160 gain +17.980 win rate 0.450 perte moyenne -0.000 trades 2000 | comparer -> candidat (score au-delà du bruit)
frais_frac = -inf sur UN perdant      : OK score -2.580 gain +inf win rate 0.450 perte moyenne 5.000 trades 2000 | comparer -> champion (pas d'amélioration au-delà du bruit)
```

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e20_colonnes_et_verdict.py` (même stratégie perdante) :

```
honnete                                  : OK score -2.840 gain -2.020 win rate 0.450 trades 2000 ordres 2000
groupe = NaN (case vide) sur les perdants: OK score +8.580 gain +8.990 win rate 1.000 trades 899 ordres 2000 | comparer -> candidat (score au-delà du bruit)
sens = +/-1,9 sur les gagnants           : OK score +4.882 gain +6.071 win rate 0.450 trades 2000 ordres 2000 | comparer -> candidat (score au-delà du bruit)
sens = NaN sur les perdants              : REJET ['sens invalide (ni +1 ni -1)', "stop du mauvais côté du prix d'entrée sur 534 ordres", "stop repoussé (éloigné après l'entrée) sur 534 ordres"]
```

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p08_petits_faits.py` (table avec 2 pb de frais par ordre, puis la même sans la colonne) :

```
1. avec la colonne frais_frac (2 pb par ordre) : verdict OK, score -7.920 pb/j, win rate 0.522, frais notes 2.00 pb par trade
   meme table SANS la colonne frais_frac        : verdict OK, score +0.080 pb/j, win rate 0.522, frais notes 0.00 pb par trade
   « frais_frac » fait-elle partie des colonnes exigees (score.COLONNES) ? False
```

**Correction proposée.** Dans `score.calculer`, avant tout calcul : `frais_frac` devient une colonne exigée (0 écrit noir sur blanc quand il n'y a pas de frais) ; REJET si une valeur de `frais_frac`, `cout_spread_frac`, `groupe`, `sens`, `t_entree` ou `t_sortie` n'est pas un nombre fini ; REJET si `frais_frac < 0` (si un swap créditeur doit rester possible : colonne séparée et borne écrite) ; REJET si `sens` ne vaut pas exactement +1 ou −1, comparé sans conversion en entier. REJET aussi si le rendement d'un ordre n'est pas fini : ce contrôle se fait ordre par ordre, avant le regroupement, car la somme de pandas saute un NaN dès que le trade contient un autre ordre. Après le regroupement (`groupby(..., dropna=False)`) : REJET si le total des ordres rangés dans les trades n'est pas égal au nombre de lignes de la table, ou si un gain du jour n'est pas fini. Ajouter six pièges : frais NaN, frais négatifs, frais infinis, colonne de frais absente, groupe vide, sens ±1,9.

#### S02 — BLOQUANT — `outils/score.py:57, 100, 124` ; `:102-104, 146-147` — Le score monte avec la taille des ordres, sans limite, même quand le compte est ruiné

**Ce qui se passe.** Le score est la borne basse de la moyenne simple des gains du jour. Il est donc exactement proportionnel à `fraction` : doubler toutes les tailles double le score. Le §3 demande « capital réinvesti ». Quand on réinvestit, ce qui compte est la croissance composée du capital. Le juge la calcule (ligne 146), ainsi que la perte maximale (lignes 102-104), mais ni l'une ni l'autre ne sert au score ou au verdict.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e01_score.py` (même stratégie, seule la taille change) :

```
1b fraction=    1.0 verdict=OK score=     1.020 pb/j  gain moyen=     1.760  croissance_log=       1.755 pb/j  perte_max=-0.0100  pire_jour=-20.0 pb
1b fraction=    2.0 verdict=OK score=     2.040 pb/j  gain moyen=     3.520  croissance_log=       3.499 pb/j  perte_max=-0.0199  pire_jour=-40.0 pb
1b fraction=  100.0 verdict=OK score=   102.000 pb/j  gain moyen=   176.000  croissance_log=     123.382 pb/j  perte_max=-0.6807  pire_jour=-2000.0 pb
1b fraction=  400.0 verdict=OK score=   408.000 pb/j  gain moyen=   704.000  croissance_log=    -308.298 pb/j  perte_max=-1.0000  pire_jour=-8000.0 pb
1b fraction= 1500.0 verdict=OK score=  1530.000 pb/j  gain moyen=  2640.000  croissance_log=  -30854.727 pb/j  perte_max=-488282.2500  pire_jour=-30000.0 pb
1b comparer (meme strategie, levier x2) -> candidat | score au-delà du bruit | ecart 1.76 borne basse 1.18
```

À la taille 400, le juge affiche +408 pb par jour alors que le capital est détruit (perte maximale −100 %). À la taille 1500, une journée perd 300 % du capital et le verdict reste « OK ».

**Conséquences.** (1) Le score n'a pas de maximum en fonction de la taille : à l'étape 7 (« risque par trade », à trouver par la mesure), la mesure répondra toujours « plus gros ». (2) Un tour qui ne fait qu'augmenter la taille est déclaré « AMÉLIORÉ ». (3) Un score positif peut être affiché pour un compte ruiné. (4) Une table recopiée deux fois par erreur (fichier concaténé) double le score sans aucun message : le juge y voit des ordres découpés. `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p20_hors_liste_et_doublons.py` (partie B) :

```
B. table normale : verdict OK, score +0.600 pb/j, 400 trades pour 400 ordres
   la meme table recopiee deux fois (lignes en double) : verdict OK, score +1.200 pb/j, 400 trades pour 800 ordres
   comparer(table en double, table normale) -> decision : candidat (score au-delà du bruit)
```

**Correction proposée** (à choisir avant le gel, car elle change le score) :
- le plus fidèle au §3 : SCORE = borne basse de la moyenne de `log(1 + gain du jour)`, c'est-à-dire la croissance composée. Essayé sur la même stratégie : `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p12_score_compose.py` :

```
taille | score du depot | croissance composee moyenne | score compose (borne basse 5 % de log(1+gain)) | perte max | pire jour
     1 |       +1.020   |         +1.755 pb/j           |     +1.015 pb/j                              |    -1.0 % |    -0.2 %
    10 |      +10.200   |        +17.067 pb/j           |     +9.696 pb/j                              |    -9.6 % |    -2.0 %
    50 |      +51.000   |        +74.790 pb/j           |    +38.296 pb/j                              |   -41.4 % |   -10.0 %
   100 |     +102.000   |       +123.382 pb/j           |    +49.987 pb/j                              |   -68.1 % |   -20.0 %
   150 |     +153.000   |       +145.306 pb/j           |    +33.383 pb/j                              |   -84.1 % |   -30.0 %
   200 |     +204.000   |       +138.854 pb/j           |    -11.958 pb/j                              |   -92.9 % |   -40.0 %
   400 |     +408.000   |       -308.298 pb/j           |   -678.966 pb/j                              |  -100.0 % |   -80.0 %
le score du depot monte sans fin avec la taille ; le score compose est le plus haut a la taille 100 (+49.987 pb/j) puis redescend
```

  Pour une taille raisonnable, le score composé ne change presque rien (+1,015 contre +1,020 à la taille 1). Il a enfin un maximum, puis il baisse et devient négatif. Attention : ce maximum reste très risqué (perte maximale de 68 % à la taille 100). Le score composé corrige le défaut « toujours plus gros », mais il ne remplace pas une limite de risque, qui reste à trouver à l'étape 7 ;
- dans tous les cas : REJET dès qu'une journée perd 100 % du capital ou plus (c'est un fait, pas un réglage), contrôle que la taille ne dépasse pas ce que la marge du broker permet, et refus (ou au moins alerte écrite) quand la table contient des lignes strictement identiques ;
- ajouter le piège « taille × 400 : le score ne monte pas, compte ruiné = REJET ». Le piège G8 fabrique déjà une table à taille double (`outils/tests_pieges.py:589-591`) mais ne la passe pas au juge.

#### S03 — BLOQUANT — `outils/stats.py:20, 64-82` ; `outils/score.py:177-181` ; `outils/comparer.py:74-75` — Répétée tour après tour, la règle « candidat contre champion » fabrique de faux progrès

**Ce qui se passe.**
- Chaque comparaison accepte environ 10 % de faux progrès : c'est le niveau choisi (`NIVEAU_BRUIT`). Mais la boucle enchaîne des dizaines de tours, et dans un tour on peut mesurer plusieurs variantes et ne présenter que la meilleure.
- Le départage (`score.py:179-181`) accepte un candidat dès que son écart est ≥ 0 et qu'il affiche 2 % de trades gagnants en plus. Pour un candidat sans vrai gain, l'écart est ≥ 0 une fois sur deux, par chance. La règle ne garde donc que les tirages chanceux : le score du champion monte à chaque fois, comme un cliquet.
- Rien ne corrige ces effets pendant les boucles (S15).

**Preuve, 50 à 200 tours.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p02_chaine_50_200.py`. La décision est prise par `score.departager` du dépôt, avec le bootstrap du dépôt (égalité vérifiée en tête de sortie). Champion de départ : gain vrai 0, écart-type 50 pb par jour, 1300 journées. Chaque candidat change 20 % des journées, sans aucun avantage vrai. 100 chaînes par ligne :

```
situation                                                      tours  faux progres (regle 1 + departage)  P(au moins 1)  gain apparent  score apparent  P(score > 0)
1 variante par tour, autant de trades gagnants                    50     2.2 +   0.0 =   2.2             95.0 %       +3.49 pb/j     +1.25 pb/j      84.0 %
1 variante par tour, autant de trades gagnants                   100     2.9 +   0.0 =   2.9             97.0 %       +4.37 pb/j     +2.13 pb/j      96.0 %
1 variante par tour, autant de trades gagnants                   200     3.7 +   0.0 =   3.7             99.0 %       +5.53 pb/j     +3.28 pb/j     100.0 %
1 variante par tour, +3 % de trades gagnants (trades ajoutes sans gain)    50     1.0 +   9.2 =  10.2            100.0 %       +5.34 pb/j     +3.11 pb/j     100.0 %
1 variante par tour, +3 % de trades gagnants (trades ajoutes sans gain)   100     1.1 +  12.3 =  13.4            100.0 %       +6.62 pb/j     +4.40 pb/j     100.0 %
1 variante par tour, +3 % de trades gagnants (trades ajoutes sans gain)   200     1.1 +  15.8 =  17.0            100.0 %       +7.94 pb/j     +5.73 pb/j     100.0 %
4 variantes mesurees par tour, la meilleure presentee             50     3.6 +   0.0 =   3.6            100.0 %       +5.37 pb/j     +3.11 pb/j     100.0 %
4 variantes mesurees par tour, la meilleure presentee            100     4.4 +   0.0 =   4.4            100.0 %       +6.42 pb/j     +4.18 pb/j     100.0 %
4 variantes mesurees par tour, la meilleure presentee            200     5.1 +   0.0 =   5.1            100.0 %       +7.44 pb/j     +5.20 pb/j     100.0 %
Une seule comparaison (champion fixe, 2000 candidats sans valeur) : « au-dela du bruit » 9.7 % ; accepte par la regle 1 (au-dela du bruit ET score plus haut) 9.7 %
```

Lecture : après 50 tours à une seule variante, un système qui ne vaut rien a reçu au moins un faux « AMÉLIORÉ » dans 95 % des cas et affiche un score prudent positif dans 84 % des cas. Après 200 tours : dans 99 % et 100 % des cas. Avec le départage, 50 tours donnent 10 faux « AMÉLIORÉ ». Avec 4 variantes mesurées par tour, le score fabriqué atteint +3 à +5 pb par jour.

**Preuve, avec la règle corrigée.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e06b_chaine.py` (60 chaînes par ligne ; `depot` = règle du dépôt, `sidak` = règle corrigée du nombre cumulé de variantes ; la dernière colonne applique le Deflated Sharpe avec le bon nombre d'essais) :

```
regle   situation                                                  tours AMELIORE(regle 1/departage) gain apparent  score apparent  P(score>0)  P(DSR>=0,95)
depot   1 variante par tour                                          60     2.6 /   0.0            +3.74 pb/j     +1.51 pb/j    88.3 %       1.7 %
depot   8 variantes par tour                                         60     4.4 /   0.0            +6.59 pb/j     +4.35 pb/j   100.0 %      51.7 %
depot   8 variantes par tour, +3 % de trades gagnants                60     1.9 /  15.0            +9.31 pb/j     +7.13 pb/j   100.0 %     100.0 %
sidak   1 variante par tour                                          60     0.4 /   0.0            +0.84 pb/j     -1.42 pb/j    15.0 %       0.0 %
sidak   8 variantes par tour                                         60     0.4 /   0.0            +1.02 pb/j     -1.23 pb/j    13.3 %       0.0 %
```

La dernière colonne des lignes `depot` montre que même la correction finale, avec le bon nombre d'essais, ne rattrape pas une chaîne de petits gains ajoutés les uns aux autres. Un second modèle (bruit ajouté au champion, `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e06_chaine.py`) donne la même conclusion : 60 tours à 1 variante → 6,5 faux progrès, score > 0 dans 88,3 % des cas.

**Ce que coûte la correction.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p10_cout_de_la_correction.py` (part des candidats acceptés selon leur VRAI progrès ; k = nombre de variantes déjà mesurées dans l'étape) :

```
vrai progres | regle du depot | corrigee, k = 10 | corrigee, k = 50 | corrigee, k = 200
  +0.0 pb/j   |      10.7 %    |        1.3 %     |        1.0 %     |        0.0 %
  +1.0 pb/j   |      42.7 %    |       13.3 %     |        5.2 %     |        2.3 %
  +2.0 pb/j   |      83.8 %    |       47.8 %     |       25.8 %     |       15.7 %
  +3.0 pb/j   |      98.2 %    |       84.7 %     |       68.5 %     |       51.5 %
  +5.0 pb/j   |     100.0 %    |      100.0 %     |       99.5 %     |       98.0 %
```

La règle corrigée laisse passer les vrais progrès de 3 pb par jour et plus, mais refuse souvent les petits (1 à 2 pb). C'est le prix à payer : c'est un choix à faire avant le gel.

**Conséquence.** Les scores des étapes 2 à 8 (tableau de bord, « plateau » des portes, choix de l'indice) seront trop beaux. Seule l'épreuve finale scellée protège encore.

**Correction proposée.**
1. Dans `comparer` : corriger le seuil par le nombre de variantes mesurées dans l'étape, compté automatiquement (S04). Règle essayée ci-dessus : valeur p bootstrap de l'écart, ajustée par `stats.p_sidak(p, k)`, exigée < 0,10. Prévoir plus de tirages : avec 4000 tirages la valeur p ne descend pas sous 1/4001, et au-delà de 420 variantes plus rien ne passerait (dernière ligne de la sortie de p10).
2. Autre voie, moins coûteuse pour les petits progrès : garder la règle actuelle dans la boucle, mais confirmer chaque champion, à la porte, sur une moitié des journées de recherche que les comparaisons de la boucle n'ont jamais utilisée (non essayé).
3. Départage : ne l'accorder que si le surplus de trades gagnants est lui-même au-delà du bruit (bootstrap apparié sur le nombre de trades gagnants par jour). Un tour gagné au départage ne doit pas être noté comme une hausse du score.
4. À chaque porte : afficher le score du champion corrigé du nombre total d'essais.
5. Ajouter le piège « 50 tours de bruit pur : le score final ne devient pas positif », et le piège « +3 % de trades gagnants sans gain : pas de départage ».

### IMPORTANT

#### S04 — IMPORTANT — `outils/boucle.py:186, 246-262, 285-286` ; `outils/stats.py:148` — Le nombre d'essais est déclaré à la main, il peut rester trop petit de cinq façons, et la variance des Sharpe n'a pas de plancher

**Ce qui se passe.** Le §6 dit : « Tous les essais sont comptés automatiquement, ratés compris ». Dans le code :
1. le nombre d'essais d'un tour est l'argument `--essais` de `boucle.py fermer`, qui vaut 1 si on l'oublie (ligne 285). Une valeur négative est comptée 1 (ligne 186 : `max(1, a.essais)`) ;
2. `compte_essais` additionne ces déclarations pour les tours fermés seulement (lignes 248-249) : un tour ouvert et jamais fermé ne compte pas, quoi qu'on y ait mesuré ;
3. les essais faits hors de la machine à boucles ne sont pas comptés. Aujourd'hui le journal des boucles n'existe pas : le compteur vaut 0, alors que les 46 rapports du banc de l'étape 2 notent 40 384 essais dans leur clé `essais` ;
4. si le registre des données scellées est illisible, les regards sur la zone de contrôle comptent pour 0, sans erreur ni message (lignes 255-260) ;
5. la variance des Sharpe n'est calculée que sur les tours qui ont donné `--sharpe` (facultatif, un seul par tour, au moins 3 tours). Si ce sont des Sharpe voisins (les versions successives du champion), elle est minuscule, le « Sharpe du hasard » tombe à zéro, et `stats.py:148` l'accepte telle quelle.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p05_essais_et_correction.py` (partie B : dépôt lu sans rien écrire ; partie C : journal et registre temporaires, hors dépôt) :

```
   rapports/boucles/journal.jsonl existe ? False
   boucle.compte_essais() -> {'n_essais': 0, 'n_tours': 0, 'regards_controle': 0, 'variance_sharpes': None, 'n_sharpes': 0}
   rapports du banc de l'etape 2 portant une cle « essais » : 46 ; somme des essais notes : 40384
   1 tour ferme sans --essais (500 variantes mesurees)      -> 1 essai compte
   + 1 tour ferme avec --essais -5                           -> 2 essais comptes
   + 1 tour ferme PANNE avec --essais 40                     -> 42 essais comptes (une panne compte : bien)
   + 1 tour ouvert, 300 variantes mesurees, jamais ferme     -> 42 essais comptes
   + 3 tours de 1000 variantes, un seul Sharpe note par tour -> {'n_essais': 3042, 'n_tours': 6, 'regards_controle': 0, 'variance_sharpes': 9.999999999999949e-07, 'n_sharpes': 3}
   registre avec 3 regards sur la zone de controle            -> regards comptes : 3
   meme registre, abime (JSON invalide)                       -> regards comptes : 0 (aucune erreur, aucun message)
```

Effet sur la correction : `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e05_dsr.py` (meilleur de 200 stratégies sans valeur, 500 jours) :

```
    n_essais=200, variance empirique                                                  :   0.0 % de faux champions valides
    n_essais=20 (1 par tour, 10 variantes par tour non declarees)                     :   3.9 % de faux champions valides
    n_essais=200, variance de 3 Sharpe voisins (les 3 meilleurs)                      :  88.4 % de faux champions valides
    n_essais=200, variance des 10 meilleurs (seuls les bons tours donnent --sharpe)   :  72.1 % de faux champions valides
    n_essais=1                                                                        : 100.0 % de faux champions valides
```

Donc même avec un nombre d'essais honnête, trois Sharpe voisins suffisent à annuler la correction. (Même constat avec le journal temporaire de l'essai e09, n° 19 : DSR 0,9929 avec le compte déclaré, 0,3789 avec le vrai.)

**Correction proposée.**
1. Compteur automatique : chaque appel de `score.calculer` (hors témoin) ajoute une ligne dans un journal (empreinte de la table, date, tour ouvert). `compte_essais` compte les tables distinctes. Au minimum : `fermer` lit le Sharpe dans le rapport du juge au lieu de `--sharpe`, et refuse `--essais` absent ou < 1.
2. Le banc de l'étape 2 (et tout script qui mesure des variantes) écrit ses essais dans ce même journal ; ou `compte_essais` additionne aussi les clés `essais` des rapports.
3. `stats.py:148` : mettre un plancher, `v = max(variance_sharpes, 1/T)`, où T est le nombre de journées sur lesquelles les essais ont été mesurés (à défaut, le nombre de journées de la série jugée, comme le fait déjà la valeur par défaut). Quand aucun essai n'a d'avantage, la variance des Sharpe d'essais indépendants vaut environ 1/T ; une variance plus petite prouve seulement que les essais déclarés se ressemblent. Avec ce plancher, le cas « trois Sharpe voisins » ci-dessus (88,4 %) retombe sur la ligne « variance par défaut 1/n » du même essai e05 : 0,2 à 0,4 % de faux champions validés. Le choix de T change beaucoup la sévérité (S19) : il est à écrire avant le gel.
4. Registre illisible : erreur, pas 0.
5. Le verdict final appelle lui-même `boucle.compte_essais()` (S05).
6. Pièges : `--essais` oublié ou négatif ; tour jamais fermé ; trois Sharpe voisins ; registre abîmé.

#### S05 — IMPORTANT — `outils/verdict_final.py:62-93` — Le verdict final lit des chiffres tout faits, ne recalcule rien, accepte un booléen à la place d'un nombre, et plante sur le format réel du registre

**Ce qui se passe.** `calculer_verdict` applique des seuils à un fichier JSON préparé par celui qui crée. Aucun script du dépôt n'écrit `epreuve_finale.json` (ni `temoin.json`, ni le fichier d'entrée de `stabilite.py`) : une recherche de ces noms ne trouve que des scripts qui les lisent. « Celui qui crée ne juge pas » (§5) n'est donc tenu qu'à moitié :
- ligne 3 du verdict (l.72) : n'importe quel `dsr ≥ 0,95` passe dès que `n_essais ≥ 1`. Rien ne compare `n_essais` au compteur de la machine à boucles. Hors pièges, `stats.sharpe_deflate` n'est appelé par aucun script du dépôt (S15) ;
- ligne 4 (l.74) : « frais durs » = n'importe quel bloc `{"verdict": "OK", "score": > 0}`. Une copie du score normal passe ;
- ligne 5 (l.76) : elle retire les 1 % meilleurs trades tels que la colonne `groupe` les déclare ; un gros trade gagnant découpé en deux groupes passe (S07, essai p15) ;
- ligne 7 (l.80) : deux voisins d'un seul côté passent (S09) ;
- ligne 2 (l.66-67) : les chiffres du témoin sont lus tels quels ;
- ligne 8 (l.82) : « aucune pratique interdite » est vraie dès que le bloc `score` porte le verdict « OK ». Or `score.calculer(..., controle_interdits=False)` rend aussi « OK » (`score.py:85`), et son rapport ne dit pas que le contrôle a été sauté. La porte 10 ne le voit pas : elle rejoue le même calcul sur le même fichier (`porte.py:347`). Seule la vérification de livraison (étape 11) le rattraperait, car elle refait le score avec le contrôle ;
- aucune ligne ne vérifie que le score porte sur la zone scellée, ni sur combien de journées : `premier_jour`, `dernier_jour` et `n_jours` ne sont pas lus ;
- un booléen passe pour un nombre : `"dsr": true` dans le bloc `dsr`, `"score": true` dans le bloc `score` ou `"ouvertures": true` dans le bloc `scelle` donnent des lignes vraies (l.35-45, 63, 72, 83). Un texte comme `'500'` aussi ;
- ligne 9 (l.83) : `int(s.get("ouvertures") or 0)`. Or le registre (`outils/scelle.py:53, 114`) et la commande `scelle.py etat` (l.138) donnent `ouvertures` sous forme de LISTE. Copier le registre dans le fichier de l'épreuve fait planter `verdict_final`, donc aussi `porte.py 10` (l.347) et `verifier_livraison.py` (l.111), qui l'appellent sans protection. Ces deux derniers lisent, eux, `len(ouv) == 1` (`porte.py:340-343`, `verifier_livraison.py:105-106`) : les juges ne sont pas d'accord sur le format ;
- la « limite atteinte » du §2 (« le verdict final en tient compte ») n'est pas lue par `verdict_final.py`. Seule la vérification de livraison la liste (`verifier_livraison.py:77-87, 169-170`) ;
- à la livraison, `verifier_livraison.py:113-127` refait le score à partir des trades conservés (contrôle des interdits compris), mais rien d'autre : ni le témoin, ni le Deflated Sharpe, ni les frais durs, ni les voisins. La liste des journées vient du même dossier : les dates ne sont pas vérifiées non plus.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e09_stabilite_verdict.py` :

```
14. « frais durs » = copie du score normal -> True VALIDÉ
15. scelle.ouvertures = liste copiee du registre -> EXCEPTION TypeError int() argument must be a string, a bytes-like object or a real number, not 'list
16. n_tirages 'beaucoup' -> EXCEPTION ValueError invalid literal for int() with base 10: 'beaucoup'
18. 2 voisins, chacun d'un seul cote -> ligne 7 True
```

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e09b_verdict_essais.py` (mêmes 140 journées scellées, seuls changent les chiffres donnés au calcul) :

```
1 essai declare                                               : Sharpe/j 0.262, Sharpe du hasard 0.000, DSR 0.9987 -> ligne 3 True  verdict VALIDÉ
2000 essais (toutes les variantes), variance par defaut       : Sharpe/j 0.262, Sharpe du hasard 0.291, DSR 0.3660 -> ligne 3 False verdict NON VALIDÉ
2000 essais mais variance des Sharpe = 1e-6 (3 Sharpe voisins): Sharpe/j 0.262, Sharpe du hasard 0.003, DSR 0.9985 -> ligne 3 True  verdict VALIDÉ
```

Le même bot est VALIDÉ ou NON VALIDÉ selon deux chiffres tapés à la main.

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e20_colonnes_et_verdict.py` (table fabriquée sans aucun stop, puis table honnête datée de la zone de recherche) :

```
table sans aucun stop, juge normal            : REJET ['stop absent sur 1200 ordres']
meme table, controle_interdits=False          : OK score +4.267 ; le rapport dit-il que le controle a ete saute ? False
verdict final avec ce score                   : ligne 8 « Aucune pratique interdite » = True ; verdict VALIDÉ
score calcule sur des journees du 2024-03-18 au 2025-05-09 (zone de recherche, pas la zone scellee) : verdict VALIDÉ ; lignes manquantes []
```

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p07_robustesse.py` (partie E) et `.../passe2/p08_petits_faits.py` :

```
  dsr.dsr = True                                                                 -> ('VALIDÉ', [])
  score.score = True                                                             -> ('VALIDÉ', [])
  scelle.ouvertures = True                                                       -> ('VALIDÉ', [])
  dsr.n_essais = '500' (texte)                                                   -> ('VALIDÉ', [])
  score = liste au lieu d'un dictionnaire                                        -> PLANTAGE AttributeError : 'list' object has no attribute 'get'
  temoin.n_tirages = NaN                                                         -> PLANTAGE ValueError : cannot convert float NaN to integer
  dsr.n_essais = NaN                                                             -> PLANTAGE ValueError : cannot convert float NaN to integer
   verdict_final.py parle-t-il de « limite » (limite atteinte du §2) ? False | lit-il premier_jour ou dernier_jour ? False | lit-il n_jours ? False
```

**Correction proposée.** Un juge figé (dans `verdict_final.py` ou un `epreuve_finale.py`) produit lui-même les chiffres à partir des pièces : les deux tables d'ordres (normale et frais durs, avec le facteur de spread écrit par le moteur, vérifié ≥ 1,5, mêmes ordres et score dur ≤ score normal) passées dans `score.calculer` ; les gains du jour passés dans `stats.sharpe_deflate` avec `boucle.compte_essais()` ; les voisins bruts passés dans `stabilite.reglages_voisins` ; le registre lu directement (`len(ouvertures) == 1`) ; le témoin relancé avec la graine figée. Le rapport du score écrit si le contrôle des interdits a été fait, et le verdict l'exige ; le verdict vérifie aussi que toutes les journées du score sont dans la zone scellée et écrit les étapes passées par « limite atteinte ». N'accepter que de vrais nombres (ni booléen, ni texte). Entourer les conversions pour qu'une valeur mal formée donne « ligne fausse » et non un plantage. Un juge figé qui plante le jour de l'épreuve unique obligerait à le modifier après avoir vu les données scellées.

#### S06 — IMPORTANT — `outils/score.py:62, 71, 89-91` ; `outils/comparer.py:49-55, 73` — La liste des journées est crue sur parole ; le verdict « OK » est donné dès 2 journées, et même avec une liste vide ; des trades hors de la liste sont comptés quand même

**Ce qui se passe.** `jours` vient de l'appelant. Le juge y ajoute les jours où il y a des trades (ligne 71), mais une journée sans trade oubliée ne compte pas. Avec une liste vide, seules les journées à trades restent : la règle « les jours sans trade comptent » dépend donc de celui qui appelle. Par ailleurs le juge rend « OK » avec 2 journées (ligne 90), où la borne « à 5 % » ne vaut rien, et `comparer` y voit un progrès « au-delà du bruit ».

Dans l'autre sens, des trades dont la journée n'est pas dans la liste sont comptés quand même, sans message (ligne 71). `comparer` aligne alors les deux séries sur toutes les journées rencontrées et met 0 au champion les jours où il n'a pas été testé (`comparer.py:49-55, 73`) : le candidat et le champion ne sont plus jugés sur les mêmes journées. Il suffit que la table du candidat couvre une période plus longue que celle du champion, ce qui arrive sans tricher.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e01_score.py` (stratégie qui trade un jour sur deux) :

```
1c toutes les journees declarees : 1.2 n_jours 200 | seulement 2 journees declarees : 3.1 n_jours 100 verdict OK
```

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p07_robustesse.py` et `.../passe2/p08_petits_faits.py` :

```
  400 trades, liste de journees vide                                             -> {'verdict': 'OK', 'score': 0.10000000000000009, 'n_trades': 400, 'n_jours': 100}
4. comparer sur 2 journees : decision candidat | score au-delà du bruit | score candidat 20.0 (n_jours 2)
```

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e15_petits_n_et_severite.py` (gain vrai nul, 2000 séries par ligne) :

```
     2 journees : borne basse > 0 dans  25.8 % des cas (niveau annonce 5 %)
     5 journees : borne basse > 0 dans  17.1 % des cas (niveau annonce 5 %)
    10 journees : borne basse > 0 dans  10.0 % des cas (niveau annonce 5 %)
    30 journees : borne basse > 0 dans   7.8 % des cas (niveau annonce 5 %)
   juge du score sur 2 journees gagnantes : verdict OK, score 20.000 pb/j, n_jours 2
```

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p20_hors_liste_et_doublons.py` (partie A : la liste officielle compte 100 journées ; le candidat est la MÊME stratégie que le champion, avec des trades sur des journées de plus, hors de la liste) :

```
   meme table + 30 journees hors liste : verdict OK, n_jours 130, du 2024-03-18 au 2024-09-13, score -0.462 pb/j (aucun message)
   candidat = champion + les 7 journees GAGNANTES prises hors de la liste -> decision : candidat (score au-delà du bruit) ; n_jours candidat 107, champion 100
   sans rien choisir : candidat = la MEME strategie testee 30 journees de plus (200 cas) -> declare meilleur dans 24.5 % des cas
```

Lecture : sans rien changer à la stratégie (ici une stratégie au petit avantage vrai, win rate 0,52), un test plus long de 30 journées est déclaré « meilleur » une fois sur quatre (10 % attendus). En ne gardant que les journées gagnantes prises hors de la liste, le candidat gagne.

**Correction proposée.** `score.calculer` reçoit le symbole et la période, et construit lui-même la liste des journées de séance avec `labo/calendrier.py` (ou vérifie que `jours` contient toutes les journées ouvertes entre la première et la dernière). REJET si un trade tombe hors de la liste des journées ; `comparer` refuse deux tables qui ne couvrent pas les mêmes journées. En dessous d'un nombre minimal de journées (par exemple 60), le verdict devient « trop court pour conclure » et ni `comparer` ni les portes ne l'acceptent. Pièges : journées vides oubliées ; liste vide ; test de 2 journées ; trades hors de la liste.

#### S07 — IMPORTANT (aggravée à la fin de la seconde passe : essais p15 et p17) — `outils/score.py:66-70, 94, 113-116, 133, 179-181` — Le numéro de `groupe` et la taille des trades sont déclarés : on peut lisser les gains du jour (le score et le Sharpe montent sans changer un seul ordre), gagner le départage, et faire passer la ligne 5 du verdict final

**Ce qui se passe.**
- Le plus grave : rien n'interdit à un groupe de réunir des ordres de journées différentes (`outils/interdits.py` ne lit pas la colonne `groupe`). Or le gain d'un groupe est compté en entier le jour de sa DERNIÈRE sortie (`score.py:68-70`). On peut donc reporter un gain ou une perte sur une journée plus tardive, et rendre les gains du jour presque égaux sans changer un seul ordre. Le gain moyen ne bouge pas, mais sa dispersion s'effondre : la borne basse (le score) remonte presque jusqu'à la moyenne, et le Sharpe est multiplié. Il faut pour cela construire la colonne `groupe` exprès : un regroupement de bonne foi qui déborde sur plusieurs jours (chaque perdant rangé sous le prochain gagnant) ne change presque rien (contrôle fait, essai p18 ci-dessous).
- Découper chaque trade en deux moitiés portant deux numéros de `groupe` double les « trades gagnants par jour » pour un gain identique : `comparer` répond « candidat ».
- La ligne 5 du verdict final (« ne repose pas sur quelques trades ») retire les 1 % meilleurs TRADES (`score.py:113-116`, lue par `verdict_final.py:76`). Si tout le gain vient d'un seul gros trade, il suffit de le découper en deux ordres portant deux numéros de `groupe` : le juge n'en retire plus que la moitié, et la ligne devient vraie.
- Ajouter des trades de taille dérisoire (un dix-millionième du capital), d'espérance négative, gonfle le nombre de trades gagnants et le win rate. L'écart de gain est nul à la précision près, donc ≥ 0 par chance une fois sur cinq : le candidat passe.
- À l'inverse, ranger un trade perdant sous le numéro du gagnant précédent fait monter le win rate de 60 % à 84 % sans toucher au score.

**Preuve.**
- `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p17_lissage_par_groupes.py`. 200 stratégies SANS aucun avantage (win rate vrai 0,50, objectif = stop, sans frais), 140 journées, 560 ordres chacune. Seule la colonne `groupe` change (égalité de toutes les autres colonnes et du gain moyen vérifiée dans le script). Le Deflated Sharpe est calculé avec 2000 essais :
```
table honnete (un ordre = un groupe)                     : score > 0 dans   7.0 % des cas ; Deflated Sharpe >= 0,95 (2000 essais) dans   0.0 % ; lignes 1, 3, 5 et 6 du verdict toutes vraies dans   0.0 % ; ecart-type des gains du jour 9.95 pb
MEMES ordres, groupes a cheval sur plusieurs journees    : score > 0 dans  42.5 % des cas ; Deflated Sharpe >= 0,95 (2000 essais) dans  20.0 % ; lignes 1, 3, 5 et 6 du verdict toutes vraies dans  20.0 % ; ecart-type des gains du jour 1.47 pb
exemple (strategie 4) honnete          : verdict OK, gain moyen +0.714 pb/j, score -0.857 pb/j, Sharpe annuel 1.09, DSR 0.0048, journees gagnantes 36 %, 560 trades pour 560 ordres, lignes 1/3/5/6 : False/False/True/False
exemple (strategie 4) groupes a cheval : verdict OK, gain moyen +0.714 pb/j, score +0.571 pb/j, Sharpe annuel 6.46, DSR 0.9900, journees gagnantes 14 %, 140 trades pour 560 ordres, lignes 1/3/5/6 : True/True/True/True
```
  Lecture : une stratégie qui ne vaut rien obtient un score positif 4 fois sur 10 au lieu de 7 fois sur 100, et passe quatre lignes du verdict final (1, 3, 5, 6) une fois sur cinq au lieu de jamais, même avec le vrai nombre d'essais. La ligne 2 (le témoin) n'est pas touchée : elle lit le gain moyen, qui ne change pas. Je classe la remarque IMPORTANT et non BLOQUANT parce qu'il faut fabriquer la colonne exprès : `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p18_groupes_de_bonne_foi.py` (regroupement de bonne foi, 200 stratégies sans avantage) :
```
   table honnete            : score moyen -1.358 pb/j ; score > 0 dans   3.5 % ; win rate 0.500 ; ecart-type des gains du jour 9.98 pb ; Sharpe annuel moyen -0.03
   perdants ranges sous le prochain gagnant : score moyen -1.361 pb/j ; score > 0 dans   3.5 % ; win rate 0.499 ; ecart-type des gains du jour 9.95 pb ; Sharpe annuel moyen -0.02
```
- `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e02_score_trous.py` :
```
2b champion : score 1.500000 trades/j 4.0 gagnants/j 2.226 | decoupe : verdict OK score 1.500000 trades/j 8.0 gagnants/j 4.452
2b comparer(decoupe, champion) -> candidat | écart dans le bruit, mais plus de trades gagnants par jour (règle du §3) | ecart 0.0
```
- `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e02c_microtrades.py` (60 tirages par cas ; champion : win rate 0,510 et 2,04 trades gagnants par jour) :
```
A : 1 micro-trade par vrai trade, objectif = stop, 49 % de gagnants (esperance vraie -0.200 point par micro-trade, taille 1e-7) :
   12/60 candidats declares meilleurs ; chez les acceptes : win rate 0.507, gagnants/j 4.06
B : 1 micro-trade par vrai trade, objectif 1 / stop 30, 96,5 % de gagnants (esperance vraie -0.085 point par micro-trade, taille 1e-7) :
   12/60 candidats declares meilleurs ; chez les acceptes : win rate 0.740, gagnants/j 5.92
```
- `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e14_nan_groupes.py` :
```
fusion - honnete : score +6.607 win rate 0.600 trades/j 4.00 gagnants/j 2.40
fusion - perdants ranges dans le groupe du gagnant precedent : OK  score 6.6039 win rate 0.8416666666666667 trades/j 2.4 gagnants/j 2.02
```
- `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p15_ligne5_decoupage.py` (100 petits trades sans avantage et un seul gros trade gagnant, 50 journées) :
```
A. 100 petits trades sans avantage + 1 gros trade gagnant (un seul groupe)           : verdict OK, 101 trades pour 101 ordres, gain moyen +5.36 pb/j, gain sans les 1 % meilleurs trades -0.64 pb/j -> ligne 5 du verdict : False
B. le meme gros trade decoupe en  2 ordres portant  2 numeros de groupe differents : verdict OK, 102 trades pour 102 ordres, gain moyen +5.36 pb/j, gain sans les 1 % meilleurs trades +2.36 pb/j -> ligne 5 du verdict : True
C. controle : decoupe en 10 ordres, UN SEUL numero de groupe (declaration honnete)    : verdict OK, 101 trades pour 110 ordres, gain moyen +5.36 pb/j, gain sans les 1 % meilleurs trades -0.64 pb/j -> ligne 5 du verdict : False
```

**Correction proposée.** REJET si un groupe réunit des ordres de deux journées de séance différentes (contrôle d'une ligne, à faire dans tous les cas). Mieux : le juge reconstruit lui-même les trades : des ordres de même sens qui se chevauchent dans le temps forment un seul trade, quel que soit `groupe` ; des ordres qui ne se chevauchent pas ne peuvent pas partager un groupe. Taille minimale : un ordre plus petit que le lot minimal du broker, rapporté au capital de référence, est rejeté (ou ignoré dans le compte des gagnants). Le départage ne compte que les trades de taille normale, et le surplus doit dépasser le bruit (S03). La ligne 5 du verdict se calcule sur ces trades reconstruits. Pièges : groupe à cheval sur deux journées → REJET ; trade découpé en deux groupes (départage, puis ligne 5 du verdict) ; micro-trades ; fusion.

#### S08 — IMPORTANT — `outils/comparer.py:68-72` ; `outils/score.py:175-176` — Si le champion est rejeté, le candidat gagne d'office, même perdant

**Ce qui se passe.** Si la table du champion est rejetée par le juge du score (fichier vide, une seule journée, ou rejet à tort comme dans la remarque M01 du rapport « moteur »), `comparer` rend « candidat », quel que soit le candidat. `boucle.py:169-173` ne regarde que les champs `juge` et `decision` du fichier de comparaison : il n'exige pas que le fichier « champion » soit bien le champion en place (S13).

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e02_score_trous.py` :

```
2d comparer(candidat perdant, champion rejete) -> candidat | champion rejeté par le juge du score | score candidat -10.549999999999999
2d comparer(candidat perdant, champion vide sur 1 jour) -> candidat | champion rejeté par le juge du score
```

**Correction proposée.** Champion rejeté → décision « indéterminée » (ni l'un ni l'autre), que `boucle.fermer` refuse comme « AMÉLIORÉ ». Écrire dans l'état de la boucle l'empreinte de la table du champion et la vérifier dans la comparaison. Piège : champion rejeté.

#### S09 — IMPORTANT — `outils/stabilite.py:69-94` — Réglages voisins : cinq façons de passer sans plateau

1. **l.72-73** : aucune liste de voisins + une phrase d'au moins 20 caractères dans `sans_voisin` → « ok ».
2. **l.90 et 92** : `reglages_testes_d_un_seul_cote` est calculé mais n'entre pas dans `ok`. Un seul voisin, d'un seul côté, suffit. L'en-tête du fichier promet pourtant « une valeur un peu plus basse et une un peu plus haute ».
3. **l.81** : l'exception « réglage entier, valeur d'à côté » n'a aucune condition d'écart. Une durée de 300 s testée à 299 et 301 (écart 0,33 %) est acceptée, alors que 10 → 10,03 est refusé.
4. **l.86** : les gains d'un voisin ne sont pas comparés aux journées du champion. Un voisin jugé sur une seule journée passe.
5. **l.91-92** : la part de 75 % est calculée tous réglages confondus. Un réglage qui PERD des deux côtés est noyé par trois réglages solides.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e09_stabilite_verdict.py` :

```
1. aucun voisin + une phrase de 20 caracteres -> {'ok': True, 'n_voisins': 0}
2. un seul voisin, d'un seul cote -> {'ok': True, 'n_voisins': 1, 'reglages_testes_d_un_seul_cote': ['tp']}
3. duree 300 s, voisins 299 et 301 (ecart 0,33 %) -> {'ok': True, 'n_voisins': 2, 'voisins_invalides': []}
3b. meme ecart relatif sur un reglage non entier (10 -> 10,03) -> {'ok': False, 'voisins_invalides': ['tp=10.03 (champion 10.0) : écart 0 % hors de [5 %, 25 %]']}
4. voisins juges sur UNE seule journee (gains = [0.05]) -> {'ok': True, 'n_voisins': 2}
5. 6 voisins solides + le reglage fragile qui PERD des deux cotes -> {'ok': True, 'part_voisins_qui_tiennent': 0.75, 'n_voisins': 8}
10. juger() complet avec un seul voisin d'un seul cote -> True
```

**Correction proposée.** Pour CHAQUE réglage chiffré : un voisin plus bas et un voisin plus haut, valides tous les deux. L'exception « entier » seulement si ± 1 représente au moins 5 % de la valeur. Les gains d'un voisin portent sur les mêmes journées que le champion (même longueur, liste des journées fournie). Décision réglage par réglage, pas en moyenne. `sans_voisin` accepté seulement si un script constate que la configuration du champion ne contient aucun réglage chiffré. Pièges : un par trou.

#### S10 — IMPORTANT — `outils/stabilite.py:46-66, 97-102` — Périodes et zone de contrôle : l'ordre de la liste est cru sur parole, la liste « de contrôle » n'est liée à rien, « moyenne > 0 » passe une fois sur deux, un avantage éteint passe

**Ce qui se passe.**
1. `par_periodes` (l.46-57) coupe la liste dans l'ordre où on la lui donne. Le fichier d'entrée a une clé `jours` (l.15), mais le juge ne la lit jamais (l.97-102). Rien ne vérifie que les gains sont dans l'ordre du temps ni qu'ils couvrent toutes les journées. Une liste mélangée répartit la mauvaise période dans tous les blocs.
2. `zone_controle` (l.60-66) accepte n'importe quelle liste d'au moins 20 nombres. Rien ne la relie aux journées de la zone de contrôle (ni dates, ni empreinte de la table).
3. Le test est `g.mean() > 0` (l.65). Une stratégie sans valeur passe une fois sur deux ; si on regarde k fois (k candidats, ou k versions retouchées), l'une d'elles passe avec la probabilité 1 − 0,5^k. Chaque regard n'ajoute que 1 au nombre d'essais : sur le « Sharpe du hasard », dix regards pèsent 0,04 à 0,58 %.
4. Règle des périodes (l.55) : 4 blocs gagnants sur 6 suffisent. Un avantage éteint depuis le dernier tiers de la période passe.
5. (Rappel, déjà dans le rapport « moteur », M09 : lire la zone de contrôle ne laisse aucune trace. Je l'ai retrouvé par l'essai e13 et ne le reprends pas.)

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p04_stabilite_ordre.py` (champion fabriqué : +10 pb par jour pendant 1000 journées, puis −30 pb par jour pendant les 200 dernières) :

```
(1) dans l'ordre du temps : {'ok': False, 'gain_moyen_par_periode_pb': [10.3, 11.5, 9.2, 9.6, 11.1, -31.7], 'part_periodes_gagnantes': 0.83, 'pire_periode_pb': -31.66, 'gain_moyen_pb': 3.33, 'n_periodes': 6, 'n_jours': 1200}
    memes gains, liste melangee : {'ok': True, 'gain_moyen_par_periode_pb': [4.8, 1.6, 3.2, 2.5, 3.8, 4.0], 'part_periodes_gagnantes': 1.0, 'pire_periode_pb': 1.62, 'gain_moyen_pb': 3.33, 'n_periodes': 6, 'n_jours': 1200}
    juger() : liste dans l'ordre -> stable = False | meme fichier, gains melanges (la cle « jours » reste dans l'ordre) -> stable = True
    la cle « jours » est-elle lue par le juge ? entree["jours"] ou entree.get("jours") present dans le code : False
(2) zone de controle = les 120 meilleures journees de la zone de recherche recopiees : True | liste de 20 fois le meme nombre positif : True
(3)  1 regard(s) (k candidats sans valeur, ou k versions corrigees) : au moins un passe « moyenne > 0 » dans  49.8 % des cas (theorie 50.0 %)
(3)  3 regard(s) (k candidats sans valeur, ou k versions corrigees) : au moins un passe « moyenne > 0 » dans  88.2 % des cas (theorie 87.5 %)
(3) 10 regard(s) (k candidats sans valeur, ou k versions corrigees) : au moins un passe « moyenne > 0 » dans  99.9 % des cas (theorie 99.9 %)
    Sharpe du hasard avec 200 essais : 0.07670 ; avec 200 essais + 10 regards : 0.07714 (ecart 0.58 %)
    Sharpe du hasard avec 2000 essais : 0.09561 ; avec 2000 essais + 10 regards : 0.09565 (ecart 0.04 %)
```

`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p06_stabilite_avantage_eteint.py` (1300 journées de recherche, 128 de contrôle, écart-type 50 pb par jour, 4000 séries par ligne) :

```
gain vrai en pb par jour : (deux premiers tiers de la recherche, dernier tiers de la recherche, zone de controle)
vraie bonne strategie, stable                                              (+5, +5, +5)           : periodes OK  95.4 % ; controle OK  86.2 % ; les deux  82.3 %
avantage ETEINT dans le dernier tiers et dans la zone de controle           (+8,  0,  0)          : periodes OK  81.5 % ; controle OK  49.4 % ; les deux  40.1 %
avantage devenu une PERTE dans le dernier tiers et la zone de controle      (+8, -3, -3)          : periodes OK  43.7 % ; controle OK  25.2 % ; les deux  11.5 %
strategie sans valeur depuis toujours                                       ( 0,  0,  0)          : periodes OK   7.7 % ; controle OK  49.7 % ; les deux   3.8 %
cas d'ecole sans hasard, +10 pb/j puis -3 pb/j sur le dernier tiers : {'ok': True, 'blocs_pb': [10.0, 10.0, 10.0, 10.0, -2.9, -3.0], 'part_periodes_gagnantes': 0.667}
```

Lecture : une stratégie dont l'avantage est éteint depuis le dernier tiers de la recherche passe les deux contrôles 4 fois sur 10.

**Aucun seuil ne sépare bien sur 128 journées.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p09_controle_seuils.py` (part des stratégies qui passent le contrôle, selon leur gain vrai et selon la règle) :

```
gain vrai en controle |  A moyenne > 0  |  B borne 25 % > 0  |  C borne 10 % > 0  |  D >= moitie du gain de recherche (5 pb/j)
       -3 pb/j        |      25.3 %     |        9.5 %       |        3.2 %       |       11.1 %
       +0 pb/j        |      49.2 %     |       27.3 %       |       11.9 %       |       29.3 %
       +5 pb/j        |      86.1 %     |       68.7 %       |       45.4 %       |       70.7 %
```

Un seuil plus dur écarte plus de faux champions mais aussi plus de vrais : avec 128 journées, l'erreur de mesure est de 4,4 pb par jour. Le choix est à faire avant le gel, en connaissant ces chiffres.

**Correction proposée.** (a) Le juge reçoit les gains AVEC leurs journées (ou les tables d'ordres, et calcule lui-même les gains du jour) : il vérifie que les journées sont triées, sans doublon, toutes dans la zone de recherche pour « champion », toutes dans la zone de contrôle pour « contrôle », et il note l'empreinte des tables. (b) Exiger que la dernière période (la plus récente) soit gagnante. (c) Choisir et écrire le seuil du contrôle (règle A, B ou D ci-dessus) ; à partir du deuxième regard d'une même étape, durcir le seuil (par exemple `stats.p_sidak` sur la valeur p de la moyenne). (d) Pièges : liste mélangée ; liste de contrôle sans dates ; avantage éteint sur le dernier tiers ; stratégie nulle sur la zone de contrôle.

#### S11 — IMPORTANT — `outils/temoin.py:56` — Le témoin tire le sens à pile ou face : dans un marché qui monte, une stratégie toujours acheteuse « bat le hasard » sans aucun talent

**Ce qui se passe.** Le témoin garde les heures et les sorties, mais tire le sens au sort. Il ne profite donc jamais de la pente du marché. Une stratégie qui achète toujours, à des heures tirées au hasard, encaisse cette pente : elle dépasse le témoin sans savoir choisir ses entrées. C'est un cas réaliste : une IA entraînée sur des années de hausse apprend à acheter.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e08_lancer.py S3b 200` (et `S1`, `S2`, `S3a` ; `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e08c_lancer.py 200` pour le cas du milieu). Stratégies sans talent sur 60 journées, 100 témoins chacune. Lignes S3 : 6 achats par jour à des heures au hasard, positions de 30 minutes au plus. Ligne S1 (contrôle) : 6 ordres par jour, sens au hasard, positions de 5 minutes au plus :

| Marché | p < 0,01 (attendu 1 %) | p < 0,05 | « bat le hasard » |
|---|---|---|---|
| sens tiré au hasard, tous les jours (S1) | 1,0 % | 5,5 % | 0,0 % |
| toujours acheteur, hausse de 0,05 % par jour (S3a) | 1,0 % | 8,5 % | 0,5 % |
| toujours acheteur, hausse de 0,12 % par jour (S3c) | 8,5 % | 26,5 % | 6,5 % |
| toujours acheteur, hausse de 0,25 % par jour (S3b) | 35,5 % | 60,5 % | 35,0 % |

Une hausse de 0,12 % par jour fait +18 % sur 140 journées : cela arrive.

**Correction essayée : un second témoin, qui garde le sens.** Deux variantes, essayées sur le cas le plus dur (S3b) sans toucher au dépôt (copies de `temoin.tirer` dans mes scripts) :
- variante R : le sens de chaque ordre est gardé ; son jour est tiré au sort avec remise, comme dans le témoin du dépôt. `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e17_temoin_sens_garde.py 100`, puis 200 stratégies de plus : `.../passe2/p14_second_temoin_calibrage.py 100 300` ;
- variante P : le sens est gardé et les journées sont permutées (tous les ordres d'une journée partent ensemble sur une autre journée). `.../passe2/p16_second_temoin_variantes.py calib 100 300`, sur les mêmes 200 stratégies que p14.

```
S3b AVEC la correction (sens garde, jour au hasard) : toujours acheteur, marche qui monte de 0,25 % par jour
   P(p < 0,01) = 0.0 % (attendu 1 %) ; P(p < 0,05) = 0.0 % (attendu 5 %) ; P(p < 0,10) = 5.0 % ; P(p > 0,90) = 10.0 % ; p mediane 0.59
second temoin (sens garde, jour au hasard), toujours acheteur, marche qui monte de 0,25 % par jour : strategies numeros 100 a 299
   P(p < 0,01) = 0.5 % (attendu 1 %) ; P(p < 0,05) = 2.0 % (attendu 5 %) ; P(p < 0,10) = 4.0 % (attendu 10 %) ; P(p > 0,90) = 7.0 % ; p mediane 0.48
calibrage, variante P (journees permutees en bloc), toujours acheteur, marche qui monte de 0,25 % par jour : strategies 100 a 299 (218 s)
   variante P, sans talent (attendu 1 %, 5 %, 10 %, 10 %) : P(p < 0,01) =   1.0 % ; P(p < 0,05) =   5.5 % ; P(p < 0,10) =   9.0 % ; P(p > 0,90) =  11.0 % ; p mediane 0.46
```

| Témoin, cas S3b (toujours acheteur, sans talent) | Stratégies | p < 0,01 (attendu 1 %) | p < 0,05 (attendu 5 %) | p < 0,10 (attendu 10 %) |
|---|---|---|---|---|
| témoin du dépôt seul (rappel) | 200 | 35,5 % | 60,5 % | 74,5 % |
| second témoin, variante R (jour tiré avec remise) | 300 | 0,3 % | 1,3 % | 4,3 % |
| second témoin, variante P (journées permutées) | 200 | 1,0 % | 5,5 % | 9,0 % |

La variante R est trop sévère. La stratégie répartit ses ordres également sur toutes les journées ; le tirage avec remise en met plusieurs sur certaines journées et aucun sur d'autres, et quand le sens est gardé le témoin devient plus dispersé que la stratégie. La variante P respecte cette répartition : elle est bien calibrée.

**Ce que coûte la règle « battre les deux témoins » à une vraie bonne stratégie.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p16_second_temoin_variantes.py puissance 80 0.58` (80 stratégies dont le sens est le bon 58 fois sur 100, même marché, 100 témoins par jeu) :

```
   temoin du depot (jour et sens au hasard)           : P(p < 0,01) =  22.5 % ; P(p < 0,05) =  55.0 % ; P(p < 0,10) =  70.0 % ; P(p > 0,90) =   0.0 % ; p mediane 0.04
   second temoin, variante P (sens garde, permutation) : P(p < 0,01) =  26.2 % ; P(p < 0,05) =  57.5 % ; P(p < 0,10) =  71.2 % ; P(p > 0,90) =   0.0 % ; p mediane 0.04
   regle « battre les deux temoins » (la plus grande des deux valeurs p < 0,01) : depot seul 22.5 % ; depot + R 13.8 % ; depot + P 16.2 %
```

Chaque témoin, seul, reconnaît aussi bien la vraie bonne stratégie. Exiger les deux fait passer la part reconnue de 22,5 % à 16,2 % (80 stratégies : erreur de mesure d'environ 5 points). Cette perte vient du petit nombre de témoins de mon essai, pas du second témoin lui-même. Calcul sans le moteur (`cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p19_deux_temoins_granularite.py` : deux jeux indépendants de témoins de même loi, stratégie réglée pour être reconnue 22,5 % du temps par un jeu de 100 témoins) :

```
  100 temoins par jeu (p < 0,01 si au plus 0 temoin(s) aussi bon(s)) : un temoin  22.5 % ; les deux temoins  16.2 %
  200 temoins par jeu (p < 0,01 si au plus 1 temoin(s) aussi bon(s)) : un temoin  24.2 % ; les deux temoins  19.5 %
 1000 temoins par jeu (p < 0,01 si au plus 9 temoin(s) aussi bon(s)) : un temoin  25.6 % ; les deux temoins  23.5 %
```

Avec 1000 tirages par témoin, la règle des deux témoins ne coûte presque plus rien. Avec 200 (le minimum exigé aujourd'hui par la ligne 2 du verdict), elle coûte encore 5 points.

Attention : par construction, le second témoin refuse aussi une stratégie dont tout l'avantage serait un sens fixe à heure fixe (« acheter tous les jours à 10 h »), puisqu'il garde ce sens et cette heure. Sur une seule période, rien ne distingue cet avantage d'une simple hausse du marché. C'est un choix à faire avant le gel.

**Correction proposée.** Ajouter un second témoin, variante P : il garde le sens et l'heure de chaque ordre et permute les journées. `temoin.juger` et la ligne 2 du verdict exigent de battre les deux témoins (on garde la plus grande des deux valeurs p), avec au moins 1000 tirages par témoin. Piège : stratégie toujours acheteuse dans un marché qui monte.

#### S12 — IMPORTANT — `outils/stats.py:19, 25-27, 51-56` ; `outils/tests_pieges.py:208, 215` — La borne basse « à 5 % » laisse passer 5 à 9 % de faux gains à 128 et 140 journées

**Ce qui se passe.** La borne est le quantile 5 % des moyennes rééchantillonnées. Cette méthode simple donne un intervalle un peu trop étroit quand il y a peu de journées, des journées liées entre elles, ou des pertes rares et grosses. Or 140 journées est la taille de l'épreuve finale, et 128 celle de la zone de contrôle.

**Preuve 1.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e04_bootstrap_taux.py` (gain vrai nul, 4000 séries par case, mêmes tirages que le dépôt, égalité vérifiée ; erreur de mesure ± 0,34 point) :

```
scenario (moyenne vraie = 0)                     n=140  5%   10%   n=400  5%   10%   n=1300 5%   10%
1 normal independant                                    5.9  11.0          5.9  11.4          5.1   9.5
2 AR(1) 0,3                                             8.1  13.4          6.2  11.7          5.1   9.8
3 AR(1) 0,5                                             9.4  15.1          7.7  13.3          6.3  11.7
4 Student 3 ddl (queues epaisses)                       6.9  12.4          5.5  10.5          5.5  11.0
5 scalpeur : 20 trades/j, +1 ou -50                     6.6  11.8          6.6  10.9          5.8  10.9
6 grosse perte rare : +1 (98 %) ou -49 (2 %)            6.2  23.7          8.8  10.2          6.0  10.7
7 GARCH(1,1) Student 5                                  5.7  11.2          5.4  10.0          5.9  11.2
8 scalpeur + AR(1) 0,3                                  8.8  13.8          8.0  13.8          5.7  11.0
9 gros gain rare : -1 (98 %) ou +49 (2 %)               4.2   9.4          1.7   4.7          3.1   7.0
```

**Preuve 2, contrôle indépendant** (autre code, autres graines, appel direct de `stats.moyennes_bootstrap` avec ses réglages par défaut, 1500 séries par ligne, erreur de mesure ± 0,56 point) : `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p01_bootstrap_direct.py` :

```
--- 140 journees, 1500 series par ligne (erreur-type d'un taux de 5 % : 0.56 point)
    normale independante                                : borne a 5 % positive dans   6.5 % des cas ; borne a 10 % dans  11.7 %
    AR(1) 0,3 (journees liees)                          : borne a 5 % positive dans   7.6 % des cas ; borne a 10 % dans  14.3 %
    2 jours sur 3 sans trade, sinon scalpeur            : borne a 5 % positive dans   7.9 % des cas ; borne a 10 % dans  14.3 %
--- 128 journees, 1500 series par ligne (erreur-type d'un taux de 5 % : 0.56 point)
    AR(1) 0,3 + Student 3 (liees ET queues epaisses)    : borne a 5 % positive dans   9.1 % des cas ; borne a 10 % dans  14.7 %
    scalpeur : 20 trades/j, +1 (50/51) ou -50 (1/51)    : borne a 5 % positive dans   8.7 % des cas ; borne a 10 % dans  13.8 %
--- 1300 journees, 250 series par ligne (erreur-type d'un taux de 5 % : 1.38 point)
    normale independante                                : borne a 5 % positive dans   4.4 % des cas
    AR(1) 0,3 (journees liees)                          : borne a 5 % positive dans   6.4 % des cas
```

À 1300 journées la borne est presque juste (4,4 à 6,4 %). À 128 et 140 journées elle laisse passer 5,1 à 9,4 % selon la forme des gains. Seul cas où elle est trop prudente : les gros gains rares (ligne 9 : 4,2 %, 1,7 % et 3,1 %). Les pièges B3 et B4 tolèrent jusqu'à 9 % et 16 % (`tests_pieges.py:208, 215`) : ils ne verraient pas ce défaut. Ligne 6 de la preuve 1 : aucune méthode de rééchantillonnage ne peut voir une grosse perte rare qui n'est pas dans l'échantillon ; c'est le rôle des interdits (stop réel), pas des statistiques.

Remède essayé : `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e04b_bootstrap_remedes.py`. Prendre le quantile 3 % au lieu de 5 % donne, à 140 journées, 3,7 à 4,6 % pour les cas indépendants et 5,5 à 6,2 % pour les journées liées (la grosse perte rare reste à 6,2 % quel que soit le niveau). Doubler la taille des blocs n'aide pas.

**Correction proposée.** `NIVEAU_PRUDENT = 0.03` (une ligne, essayée ci-dessus), ou un bootstrap studentisé (non essayé). Resserrer B3 et B4, et ajouter un piège à 140 journées avec journées liées ou asymétrie négative.

#### S13 — IMPORTANT (à la frontière de mon périmètre : la partie de `boucle.py` qui reçoit la comparaison) — `outils/boucle.py:169-173, 177, 185, 210` — « AMÉLIORÉ » est accepté sur un fichier de deux champs écrit à la main ; les scores du journal sont tapés à la main

**Ce qui se passe.** L'en-tête de `boucle.py` (l.11-12) dit : « AMÉLIORÉ n'est accepté qu'avec un fichier de comparaison produit par le juge ». Le code ne lit que deux champs de ce fichier : `juge` et `decision` (l.170). Il ne vérifie pas que le fichier compare bien le candidat du tour au champion en place : les empreintes `sha256_candidat` et `sha256_champion`, que `comparer.py:107-109` écrit pourtant, ne sont pas lues. Il ne vérifie pas non plus que le fichier n'a pas déjà servi. Le « rapport » exigé peut être n'importe quel fichier existant (l.177). Le score du champion noté dans le journal (l.185) et dans l'état (l.210) est le nombre tapé dans `--score-apres`. Enfin le champion est cherché étape par étape (l.161-164) : le premier champion de chaque étape entre avec `--premier`, sans aucune comparaison, même quand le champion de l'étape précédente existe.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e21_boucle_declarations.py` (journal et état dans un dossier temporaire, tours sans branche git, aucune commande git lancée) :

```
1. premier champion, rapport = fichier « {} », score tape a la main 12.0 -> (0, 'TOUR 1 FERMÉ : AMÉLIORÉ (durée 0 s, essais comptés : 1)')
3. AMELIORE avec une comparaison qui dit « champion » -> (4, "REFUS : la comparaison du juge ne donne pas le candidat gagnant (décision : 'champion').")
4. AMELIORE avec un fichier de 2 champs ecrit a la main -> (0, 'TOUR 2 FERMÉ : AMÉLIORÉ (durée 0 s, essais comptés : 1)')
5. le MEME fichier de comparaison resservi au tour suivant -> (0, 'TOUR 3 FERMÉ : AMÉLIORÉ (durée 0 s, essais comptés : 1)')
```

Le piège F4 fabrique lui-même ce fichier de deux champs à la main et vérifie qu'il est accepté (`outils/tests_pieges.py:493-494`).

**Conséquence.** « Celui qui crée ne juge pas » (§5) repose ici sur la bonne foi : le tableau de bord peut afficher un champion et un score qu'aucun juge n'a produits.

**Correction proposée.** `fermer` relance lui-même `comparer.comparer` sur les deux tables (le candidat du tour et le champion noté dans l'état). Au minimum, il vérifie les empreintes : `sha256_champion` doit être celle de la table du champion en place (à écrire dans l'état à chaque changement de champion), et un fichier de comparaison ne sert qu'une fois. Les scores avant et après sont lus dans le rapport du juge, pas tapés. Pour un premier champion (`--premier`), exiger le rapport de `score.py` avec le verdict « OK ». Piège : comparaison écrite à la main = refusée.

#### S14 — IMPORTANT — `outils/score.py:79-91, 192-205` ; `outils/comparer.py:58-61` — Le juge du score accepte des ordres datés dans la zone scellée verrouillée, sans refus et sans trace ; un score sur la zone de contrôle n'est pas compté comme un regard

**Ce qui se passe.** Le §6 dit : « Le script de test refuse ses dates tant qu'elle est verrouillée. » Le gardien (`outils/scelle.py`) n'est appelé que par la lecture des données du laboratoire (`labo/donnees/acces.py:49, 96`, `labo/banc/jeu.py:128`, `outils/verif_moteur.py:37`). Le juge du score, `comparer`, le témoin et `stabilite` ne regardent pas les dates des ordres. Or une table d'ordres peut venir d'ailleurs que du moteur du laboratoire : le juge lit des fichiers CSV (`score.py:189`), et le verdict final exige même des trades venus du testeur MT5 (`verdict_final.py:85`). Le testeur MT5 a ses propres données, et son lanceur passe les dates demandées telles quelles (`outils/mt5/tester.sh:158-159` ; ce fichier est hors de mon périmètre). Une table datée de la zone scellée est donc notée comme une autre, autant de fois qu'on veut, et le registre reste à « 0 ouverture ». De même, un score sur la zone de contrôle n'ajoute aucun regard au compte.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p03_score_dates_scellees.py` (aucune donnée lue : tables fabriquées, seules leurs DATES sont dans les zones) :

```
decoupage : controle a partir du 2025-12-01 | scelle a partir du 2026-06-01 | etat du registre : VERROUILLE
zone de recherche          : ordres du 2024-03-04 au 2024-05-24 (zones : ['recherche']) -> verdict OK, score +3.83 pb/j, 240 trades
zone de CONTROLE           : ordres du 2026-01-05 au 2026-03-27 (zones : ['controle']) -> verdict OK, score +3.83 pb/j, 240 trades
zone SCELLEE (verrouillee) : ordres du 2026-07-06 au 2026-09-25 (zones : ['scelle']) -> verdict OK, score +3.83 pb/j, 240 trades
comparer (candidat et champion dates dans la zone scellee) -> decision : candidat | score au-delà du bruit
registre des donnees scellees : empreinte avant cf13c9e5e2340598 | apres cf13c9e5e2340598 | identique : True | regards sur la zone de controle comptes : 0 -> 0 | refus notes : 4
```

**Conséquence.** « Utilisée une seule fois » ne tient que si personne ne note une liste d'ordres datée après le 2026-06-01 avant l'étape 10. Rien de technique ne l'empêche du côté du juge.

**Correction proposée.** Dans `score.calculer` (donc aussi `comparer` et la commande `score.py`) : calculer le premier et le dernier instant de la table et appeler `scelle.verifier(début, fin, motif)`. Zone scellée verrouillée → REJET, et la tentative est notée au registre. Table qui touche la zone de contrôle → exiger l'étape et le motif, et noter le regard (même idée que la correction de M09). Prévoir le cas de l'étape 11, qui recalcule le score des trades de l'épreuve après la fermeture : n'autoriser alors que la table dont l'empreinte a été notée au registre pendant l'ouverture. Faire aussi refuser les dates scellées par `outils/mt5/tester.sh` (à transmettre au relecteur concerné). Pièges : table datée dans la zone scellée → refus ; table datée dans la zone de contrôle → regard noté.

#### S15 — IMPORTANT — `outils/stats.py:10, 165-167` ; `outils/comparer.py:74` ; `outils/temoin.py:82-84` ; `outils/porte.py:110-112` ; `outils/verdict_final.py:72` — La correction du nombre d'essais n'est appliquée par aucun juge : ni aux étapes 2 à 8, ni par un calcul du verdict

**Ce qui se passe.** Le §6 demande : « Plus tu optimises, plus le hasard fabrique de faux champions : corrige les résultats de cet effet. » Dans le code :
- `stats.p_sidak` est annoncée dans l'en-tête de `stats.py` (l.10) mais n'est appelée nulle part ;
- `stats.sharpe_deflate` n'est appelée que par les pièges ; `boucle.compte_essais` seulement par la commande d'affichage `boucle.py compte` (l.300) et par un piège. Aucun juge ne calcule le Deflated Sharpe : le verdict final lit un chiffre déjà fait (S05) ;
- `comparer` (seuil de 10 %), `temoin.juger` (seuil de 1 %), `stabilite` (moyenne > 0) et les portes 2 à 8 annoncent leurs résultats sans lire le nombre d'essais. La porte prend `bat_le_hasard` tel quel dans `temoin.json` (`porte.py:110-112`).

Donc pendant les étapes 2 à 8, « le champion bat le hasard » et « le score monte au-delà du bruit » sont jugés comme si on n'avait essayé qu'une seule stratégie.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p05_essais_et_correction.py` (partie A : recherche dans tous les fichiers `.py` du projet ; partie D : N stratégies sans talent, 200 témoins chacune, on garde la meilleure) :

```
   p_sidak                   : AUCUN APPEL
   sharpe_deflate            : ['outils/tests_pieges.py:193', 'outils/tests_pieges.py:197']
   compte_essais             : ['outils/boucle.py:300', 'outils/tests_pieges.py:501']
   outils/porte.py contient-il « dsr », « sidak », « deflat », « compte_essais » ou « n_essais » ? {'dsr': False, 'sidak': False, 'deflat': False, 'compte_essais': False, 'n_essais': False}
   outils/comparer.py   lit-il le compte des essais (compte_essais, n_essais, p_sidak, sharpe_deflate) ? False
   outils/temoin.py     lit-il le compte des essais (compte_essais, n_essais, p_sidak, sharpe_deflate) ? False
   outils/stabilite.py  lit-il le compte des essais (compte_essais, n_essais, p_sidak, sharpe_deflate) ? False
   N =   1 : la meilleure a p < 0,01 dans   1.2 % des cas (calcul :   1.0 %) ; avec stats.p_sidak(p, N) :  1.2 %
   N =  20 : la meilleure a p < 0,01 dans  18.8 % des cas (calcul :  18.1 %) ; avec stats.p_sidak(p, N) :  0.0 %
   N =  50 : la meilleure a p < 0,01 dans  37.5 % des cas (calcul :  39.3 %) ; avec stats.p_sidak(p, N) :  0.0 %
   N = 100 : la meilleure a p < 0,01 dans  62.1 % des cas (calcul :  63.2 %) ; avec stats.p_sidak(p, N) :  0.0 %
   stats.p_sidak(1/201, N) < 0,01 est-il encore possible ? {1: True, 2: True, 3: False, 5: False} | avec 1000 temoins : {5: True, 10: True, 11: False, 20: False}
```

Lecture : si on essaie 50 stratégies sans talent, la meilleure « bat le hasard » (p < 0,01) plus d'une fois sur trois. La dernière ligne montre aussi qu'avec 200 témoins la correction de Šidák ne peut plus rien laisser passer dès 3 essais : il faut beaucoup plus de tirages (environ 100 fois le nombre d'essais).

**Correction proposée.** Brancher la correction là où un résultat est annoncé : (1) `comparer` : seuil ajusté par le nombre de variantes de l'étape (S03) ; (2) `temoin.juger` : reçoit le nombre de stratégies passées devant le témoin, exige `p_sidak(p, k) < 0,01` et un nombre de tirages suffisant ; (3) chaque porte affiche le score du champion et son Deflated Sharpe calculés par un juge avec `boucle.compte_essais()` ; (4) le verdict calcule lui-même le Deflated Sharpe (S05). Sinon, retirer la phrase de l'en-tête de `stats.py` et écrire dans `docs/DECISIONS.md` que les résultats des étapes 2 à 8 ne sont pas corrigés. Piège : la meilleure de 50 stratégies sans talent ne « bat pas le hasard ».

### MINEUR

#### S16 — MINEUR — `outils/stats.py:158-162` ; `outils/temoin.py:82-84` — Un gain non fini (NaN) reçoit la plus petite valeur p possible

`t >= NaN` est toujours faux : aucun témoin ne « fait aussi bien », donc p = 1/(1 + n).

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e07_temoin_meca.py` :
```
p(NaN ; 200 temoins) = 0.004975124378109453  <- score non fini : la plus petite valeur p possible
juger avec gain NaN : {'bat_le_hasard': True, 'p_valeur': 0.004975124378109453, 'gain_strategie_pb': nan, 'gain_temoin_moyen_pb': 2.0, 'gain_temoin_q95_pb': 2.0, 'gain_temoin_max_pb': 2.0, 'win_rate_strategie': 0.5, 'win_rate_temoin_moyen': 0.5, 'avantage_win_rate': 0.0, 'n_tirages': 200}
```
Le verdict final, lui, refuse un gain NaN (ligne 2 fausse, essai e09 n° 16). Mais la porte des étapes 4 à 8 lit `bat_le_hasard` tel quel. **Correction :** `p_valeur_temoin` renvoie 1,0 si le score n'est pas fini ; `juger` renvoie `bat_le_hasard = False` si le gain n'est pas fini.

#### S17 — MINEUR — `outils/temoin.py:41-54` — « Mêmes heures » n'est vrai que pour les indices réglés sur l'horloge de New York

Le témoin garde l'heure de New York. Pour Tokyo ou Hong Kong (pas de changement d'heure) et, quelques semaines par an, pour l'Europe, l'heure locale du témoin se décale d'une heure quand le jour tiré n'est pas dans le même régime d'heure américaine que le jour d'origine.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e12_temoin_heures_indices.py` (transformation du dépôt + `couts.facteur_horaire`) :
```
JP225  Tokyo, ouverture a 09:05 (00:05 UTC toute l'annee)  : strategie -> heure locale unique [5] min, facteur de spread moyen 1.000
       temoin :  45.3 % des ordres a une autre heure locale ([0, 60, 1380] min d'ecart) ; facteur de spread moyen 1.114 ; part des ordres au spread hors seance : strategie 0.0 %, temoin 22.7 %
DE30   Francfort, 09:05 heure locale                       : strategie -> heure locale unique [545] min, facteur de spread moyen 1.000
       temoin :  14.0 % des ordres a une autre heure locale ([-60, 0, 60] min d'ecart) ; facteur de spread moyen 1.035 ; part des ordres au spread hors seance : strategie 0.0 %, temoin 7.0 %
USTEC  New York, 09:35 heure locale                        : strategie -> heure locale unique [575] min, facteur de spread moyen 1.000
       temoin :   0.0 % des ordres a une autre heure locale ([0] min d'ecart) ; facteur de spread moyen 1.000 ; part des ordres au spread hors seance : strategie 0.0 %, temoin 0.0 %
```
Effet sur la valeur p : **non prouvé**. Dans mon essai (`/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e19_temoin_indice_tokyo.py`, marché « Tokyo » agité à l'ouverture, spread constant), le témoin ne place que 62,5 % de ses ordres dans la demi-heure d'ouverture contre 100 % pour la stratégie, mais p < 0,01 reste à 1,0 % (7,0 % à 5 %), comme dans le marché de contrôle réglé sur New York (1,0 % et 7,0 %). L'effet du spread plus cher payé par le témoin (11 % de plus sur JP225 et HK50) n'a pas été simulé avec le moteur.
Ordre de grandeur, par le calcul seulement. Dans mon marché de contrôle S1, le témoin perd 3,00 pb par jour, dont environ 2,7 de spread (6 ordres par jour, spread de 0,8 point pour un prix de 18 000), et l'écart-type d'un témoin à l'autre est de 1,00 pb. Un spread 11 % plus cher le ferait donc reculer d'environ 0,3 pb par jour, soit 0,3 écart-type. `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p13_temoin_spread_ordre_de_grandeur.py` (une stratégie sans talent et 100 témoins tirés de la même loi normale, le témoin reculé de d écart-type ; calcul par intégrale, puis par tirage passé dans `stats.p_valeur_temoin`) :
```
recul du temoin (en ecart-type) | P(p < 0,01) integrale | tirage | P(p < 0,05) integrale | tirage
        0.00                     |       0.99 %          |  1.00 % |       4.95 %          |  4.93 %
        0.30                     |       2.03 %          |  2.04 % |       8.75 %          |  8.80 %
        1.00                     |       8.19 %          |  8.19 % |      25.10 %          | 25.05 %
```
Pour une stratégie sans talent qui trade dans l'heure qui suit l'ouverture de Tokyo ou de Hong Kong, les faux « p < 0,01 » passeraient donc d'environ 1 % à environ 2 %. L'effet grandit avec le poids du spread dans le résultat (beaucoup de trades par jour) : c'est pourquoi la remarque reste mineure, mais elle est à corriger avant de juger un scalpeur sur ces deux indices.
**Correction :** garder l'heure locale de la place de cotation (table des fuseaux de `labo/calendrier.py`), ou au minimum garder la position par rapport à l'ouverture de la séance de l'indice.

#### S18 — MINEUR — `outils/temoin.py:29-30, 45, 64-65` — La taille et les réglages du moteur du témoin sont laissés à l'appelant ; aucune commande ne produit le fichier `temoin.json` que la porte attend

`tirer` prend `fraction=1.0` et `parametres_moteur=None` par défaut. Il ne lit pas la taille réellement jouée par la stratégie. Si l'appelant oublie `fraction`, la stratégie est comparée à un témoin plus petit qu'elle. De même, rien ne vérifie que le témoin a été tiré sur les mêmes journées que le score de la stratégie : `juger` (l.74-94) ne reçoit pas les listes de journées, et le témoin ne note pas la sienne. Or le gain du jour d'un témoin est son gain total divisé par le nombre de journées de SA liste (`score.py:98`) : avec une liste deux fois plus longue, ses gains sont divisés par deux, et une stratégie au gain positif le dépasse plus facilement (démonstration par le code ; effet non mesuré par simulation). Par ailleurs `temoin.py` n'a ni fonction `main` ni écriture de fichier : la pièce `temoin.json` que la porte exige à partir de l'étape 4 (`porte.py:110-112`) sera écrite par un script de celui qui crée, hors des juges figés.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e18_taille_temoin_et_frontieres.py` (40 stratégies sans talent jouées à la taille 5) :
```
   temoin a la taille 1 (oubli)  : P(p < 0,01) = 20.0 % ; P(p < 0,05) = 25.0 % ; P(p < 0,10) = 25.0 %
   temoin a la taille 5 (correct) : P(p < 0,01) = 2.5 % ; P(p < 0,05) = 12.5 % ; P(p < 0,10) = 15.0 %
```
40 stratégies seulement : ces taux sont imprécis (erreur de mesure de 2,5 à 6 points). Mais l'écart se retrouve par le calcul. Le gain des stratégies a ici pour moyenne −2,80 pb par jour et pour écart-type 5,85. Un témoin 5 fois plus petit a pour moyenne −0,56 et pour écart-type 1,17 ; le meilleur de 100 témoins vaut donc environ −0,56 + 2,5 × 1,17 = +2,4. La stratégie le dépasse quand son gain est à plus de (2,4 + 2,8) / 5,85 = 0,89 écart-type au-dessus de sa moyenne, soit environ 19 % des cas (20,0 % observés). Et `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p08_petits_faits.py` :
```
3. temoin.py a-t-il une commande (fonction main ou bloc __main__) ? False | ecrit-il un fichier (write_text, open, json.dump) ? False
```
**Correction :** `tirer` reçoit la table des ordres de la stratégie et y lit la taille de chaque ordre ; `parametres_moteur` devient obligatoire (ou lu dans le rapport du score) ; le témoin note sa liste de journées et `juger` refuse si elle diffère de celle du score. Ajouter à `temoin.py` une commande qui produit elle-même `temoin.json` (avec l'empreinte de la table du champion), pour que cette pièce vienne d'un juge figé.

#### S19 — MINEUR — `outils/stats.py:137-149` ; `outils/verdict_final.py:72` — Sévérité de la ligne 3 du verdict : à décider avant le gel

Sur les données scellées, aucun choix n'a été fait : le Deflated Sharpe y est une double sécurité. Avec la variance par défaut et 140 journées, elle devient très sévère.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e15_petits_n_et_severite.py` :
```
   1 essai                                                       : Sharpe du hasard 0.000/jour -> il faut un Sharpe d'au moins 0.140/jour (soit 2.2 par an)
   200 essais, variance par defaut 1/140                         : Sharpe du hasard 0.234/jour -> il faut un Sharpe d'au moins 0.378/jour (soit 6.0 par an)
   2000 essais, variance par defaut 1/140                        : Sharpe du hasard 0.291/jour -> il faut un Sharpe d'au moins 0.437/jour (soit 6.9 par an)
   2000 essais, variance 1/1300 (essais faits sur 1300 journees) : Sharpe du hasard 0.096/jour -> il faut un Sharpe d'au moins 0.237/jour (soit 3.8 par an)
   2000 essais, variance 1e-6 (trois Sharpe voisins declares)    : Sharpe du hasard 0.003/jour -> il faut un Sharpe d'au moins 0.144/jour (soit 2.3 par an)
```
Ce n'est pas une erreur optimiste. Mais un vrai bon bot (Sharpe de 4 par an sur l'épreuve) peut être déclaré NON VALIDÉ, et le résultat dépend surtout de chiffres déclarés (S04) : cela pousse à sous-déclarer. **Correction :** écrire maintenant, avant d'avoir vu les données scellées, quelle variance est utilisée (par exemple le maximum entre la variance des essais et 1/(nombre de journées des essais)) et noter le Sharpe minimal que cela exige.

#### S20 — MINEUR — `labo/config/decoupage.json:2-8, 14` — Les frontières tombent au milieu d'une journée de séance ; la fin de la zone scellée n'est pas écrite ; un regard sur la zone scellée est déclaré

Les frontières sont à 00:00 UTC, alors qu'une journée de séance commence à 17:00 heure de New York (21:00 ou 22:00 UTC). La zone scellée n'a pas de fin (`"fin": null`) et le verdict ne lit pas les dates du score (S05) : rien n'empêche de choisir, après coup, la dernière journée comptée.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e18_taille_temoin_et_frontieres.py` et `.../passe2/p08_petits_faits.py` :
```
   debut de la zone de controle : la seconde d'avant et la seconde d'apres sont dans la meme journee de seance ? True (journee 2025-12-01) ; 3 heures plus tot : journee 2025-11-30
   debut de la zone scellee : la seconde d'avant et la seconde d'apres sont dans la meme journee de seance ? True (journee 2026-06-01) ; 3 heures plus tot : journee 2026-06-01
5. zone scellee : debut 20605 (jour Unix) | fin : None
```
Les trois premières heures de la journée scellée du 2026-06-01 (dimanche soir) sont lisibles comme « zone de contrôle », et cette journée peut figurer dans les deux zones. Effet minuscule, mais la règle n'est pas nette. Par ailleurs la ligne 14 dit que la densité des ticks et le spread de USTEC 2026-11 (zone scellée) ont été regardés avant le scellement : c'est déclaré, et sans test de stratégie.
**Correction :** poser les frontières à un début de journée de séance (17:00 New York), ou écrire la règle « une journée appartient à la zone où elle commence » et la faire appliquer par `scelle.verifier` ; écrire la règle de fin (« jusqu'à la dernière journée complète disponible au moment de l'ouverture », notée au registre) ; noter le regard de qualité dans le registre.

#### S21 — MINEUR — `outils/stats.py:34-37, 64-82` — Une à quatre journées suffisent à « dépasser le bruit »

Avec une seule journée, la distribution bootstrap est une constante (l.36-37) : un écart positif est « au-delà du bruit ». Avec deux journées gagnantes aussi. Et si le candidat est « le champion moins quelques trades qui ont perdu », l'écart n'est jamais négatif : le bootstrap ne peut pas savoir que ces trades ont été choisis après coup.

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p07_robustesse.py` puis `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e02_score_trous.py` :
```
  comparaison_appariee([0.01], [0.0])  (une seule journee)                       -> {'ecart_moyen': 0.01, 'borne_basse': 0.01, 'proba_meilleur': 1.0, 'au_dela_du_bruit': True, 'niveau': 0.1}
  comparaison_appariee sur 2 journees gagnantes                                  -> {'ecart_moyen': 0.015, 'borne_basse': 0.01, 'proba_meilleur': 1.0, 'au_dela_du_bruit': True, 'niveau': 0.1}
2e 3 pire(s) journee(s) sur 1000 nettoyee(s) -> champion | pas d'amélioration au-delà du bruit | ecart 0.060 pb borne basse 0.0000 proba 0.836 | trades retires 12
2e 4 pire(s) journee(s) sur 1000 nettoyee(s) -> candidat | score au-delà du bruit | ecart 0.080 pb borne basse 0.0200 proba 0.932 | trades retires 16
```
La protection réelle est la mesure hors échantillon, que `comparer` ne vérifie pas.
**Correction :** `comparaison_appariee` répond « pas au-delà du bruit » en dessous d'un nombre minimal de journées ; écrire dans le rapport de comparaison le nombre de journées où candidat et champion diffèrent, et refuser en dessous d'un minimum (par exemple 30) ; exiger que les tables comparées viennent de la marche en avant hors échantillon.

#### S22 — MINEUR — `outils/comparer.py:10-12, 75-82, 89` — Le §5 dit « et que rien d'autre ne recule » : le juge note les reculs mais décide sans eux

Le §5 (« Décider ») dit : « garde si le score monte au-delà du bruit et que rien d'autre ne recule ; sinon, annule entièrement ». Le juge `comparer` range les reculs dans une liste (`reculs`, l.76-82), mais sa décision ne dépend que du score et du départage (l.75 et 89). Son en-tête (l.10-12) s'appuie sur le §2 : « quand deux objectifs s'opposent, le gain du jour tranche ». Ce choix entre deux phrases du propriétaire n'est pas écrit dans `docs/DECISIONS.md` (recherche du mot « recul » dans ce fichier : rien). Et `boucle.py fermer` ne lit pas la liste des reculs (`outils/boucle.py:170` ne lit que `juge` et `decision`).

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e22_reculs.py` :
```
(a) meme strategie, taille x 2
   decision : candidat (score au-delà du bruit) ; score 1.380 -> 2.760 pb/j
   reculs listes par le juge : ['perte_max -0.007 -> -0.014']
(b) 2 trades par jour au lieu de 4, win rate 0,62 au lieu de 0,52
   decision : candidat (score au-delà du bruit) ; score 0.020 -> 2.000 pb/j
   reculs listes par le juge : ['trades_par_jour 4 -> 2', 'gagnants_par_jour 2.076 -> 1.252']
```
Les cas (b) et (c) du script sont bien « deux objectifs qui s'opposent » (nombre de trades contre win rate) : le §2 s'applique. Le cas (a) est différent : rien ne s'oppose, on a seulement pris plus de risque (S02).
**Correction :** écrire le choix en une ligne dans `docs/DECISIONS.md`. Rendre bloquants les reculs de risque (perte maximale, pire journée) quand le gain ne vient que de la taille. Faire lire la liste des reculs par `boucle.py fermer` : « AMÉLIORÉ » avec des reculs exige une phrase écrite (`--reculs-acceptes`), pour que le recul soit noté par la machine et non par bonne volonté.

#### S23 — MINEUR — plusieurs fichiers — Des entrées mal formées font planter les juges au lieu de donner « non » ; la commande du verdict rend 0 même pour NON VALIDÉ

Un juge figé qui plante oblige à le corriger, donc à le dégeler. Cas trouvés :

| Fichier:ligne | Entrée | Résultat |
|---|---|---|
| `outils/score.py:62, 157` | un NaN dans la liste des journées | l.62 : le NaN devient un entier géant sans rien dire (tableau numpy), puis plantage `OverflowError` à l.157 ; avec une liste Python, plantage `ValueError` à l.62 |
| `outils/score.py:85` (dans `outils/interdits.py:39`) | un texte dans une colonne de prix | plantage `ValueError` |
| `outils/stats.py:149` | `sharpe_deflate(x, n_essais=None)` | plantage `TypeError` |
| `outils/stats.py:89-90, 143` | série constante de 100 journées à +0,001 | écart-type = 2,2e-19 (reste d'arrondi) au lieu de 0, Sharpe = 4,6e15, Deflated Sharpe = 1,0 |
| `outils/stabilite.py:80` | valeur d'un voisin en texte | plantage `ValueError` |
| `outils/stabilite.py:98` | fichier sans la clé « champion » | plantage `KeyError` |
| `outils/temoin.py:82` (dans `outils/stats.py:162`) | gain de la stratégie absent (`None`) | plantage `TypeError` |
| `outils/verdict_final.py:62, 67, 72, 80, 82, 83` | bloc `score` en liste (l.62), `n_tirages` NaN ou texte (l.67), `n_essais` NaN (l.72), `n_voisins` en texte (l.80), `raisons` qui n'est pas une liste (l.82), `ouvertures` en liste (l.83) | plantage (voir S05) |
| `outils/verdict_final.py:109` | verdict NON VALIDÉ | la commande rend le code 0 (les autres juges rendent 1 ou 2 quand ils refusent) |

**Preuve.** `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p07_robustesse.py` et `.../passe2/p08_petits_faits.py` :
```
  journees contenant NaN                                                         -> PLANTAGE OverflowError : Python int too large to convert to C int
  prix_entree = texte sur un ordre                                               -> PLANTAGE ValueError : could not convert string to float: 'abc'
  sharpe_deflate(serie constante positive, 100 journees)                         -> 1.0
  sharpe_deflate(n_essais = None)                                                -> PLANTAGE TypeError : '>' not supported between instances of 'NoneType' and 'int'
  reglages_voisins(valeur = texte)                                               -> PLANTAGE ValueError : could not convert string to float: 'ouvert'
  juger(entree sans cle « champion »)                                            -> PLANTAGE KeyError : 'champion'
  gain de la strategie = None                                                    -> PLANTAGE TypeError : '>=' not supported between instances of 'float' and 'NoneType'
2. commande verdict_final.py sur un dossier vide : derniere ligne affichee = 'VERDICT : NON VALIDÉ' | code de retour = 0
```
Ligne exacte de chaque plantage : `cd /home/user/Iabotf && python3 /tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p11_lignes_des_plantages.py` :
```
score : NaN dans la liste des journees (tableau numpy de flottants) -> OverflowError : Python int too large to convert to C int | lignes du depot traversees : [('outils/score.py', 157), ('outils/temps.py', 111)]
score : texte dans prix_entree -> ValueError : could not convert string to float: 'abc' | lignes du depot traversees : [('outils/score.py', 85), ('outils/interdits.py', 39)]
serie constante 0.001 x 100 : ecart-type ddof=1 = np.float64(2.1793283654682456e-19) | ddof=0 = np.float64(2.168404344971009e-19) | sharpe = 4588569652215500.0
verdict : voisins.n_voisins = 'deux' -> ValueError : invalid literal for int() with base 10: 'deux' | lignes du depot traversees : [('outils/verdict_final.py', 80)]
verdict : score.raisons = 5 (pas une liste) -> TypeError : can only join an iterable | lignes du depot traversees : [('outils/verdict_final.py', 82)]
```
**Correction :** dans chaque juge, contrôler les entrées au début et rendre un refus écrit (REJET, « pas stable », ligne fausse) au lieu de laisser monter l'exception ; `sharpe` rend NaN quand l'écart-type est négligeable devant la moyenne (par exemple < 1e-12 × |moyenne|) ; `verdict_final.py` rend un code différent de 0 quand le verdict est NON VALIDÉ. Pièges : une entrée mal formée par juge.

### Hors périmètre, déjà signalé ailleurs

- Le rejet en entier de listes honnêtes à stop serré (ordres « fermés aussitôt », règle « stop caché ») était ma remarque R13 de la première passe. Il est déjà dans le rapport « moteur » (M01 et M10), en cours de correction : je ne le reprends pas.
- La lecture de la zone de contrôle sans refus ni trace (seconde moitié de mon ancienne remarque R10) est M09 du rapport « moteur ».
- À transmettre, non approfondi : la liste des juges à geler (`outils/empreintes.py:26-39`) ne contient pas `labo/marche.py`, `labo/calendrier.py` ni `labo/config/moteur.json`, dont dépendent le marché simulé et le témoin.

## 4. Pièges qui manquent dans `outils/tests_pieges.py` (mon périmètre)

| Piège à ajouter | Remarque |
|---|---|
| frais NaN, négatifs ou infinis → REJET ; colonne de frais absente → REJET ; case `groupe` vide → REJET ; sens ±1,9 → REJET | S01 |
| taille × 400 : le score ne monte pas ; journée à −100 % → REJET (le cas fabriqué en `tests_pieges.py:589-591` n'est pas testé) ; table recopiée deux fois → refus ou alerte | S02 |
| chaîne de 50 tours de bruit pur (1 puis 4 variantes par tour) : pas de score positif fabriqué ; +3 % de trades gagnants sans gain : pas de départage | S03 |
| `--essais` oublié ou négatif ; tour jamais fermé ; trois Sharpe voisins ; essais du banc absents du compteur ; registre abîmé | S04 |
| verdict : « frais durs » copiés, `n_essais` plus petit que le compteur, `ouvertures` au format du registre, booléen à la place d'un nombre, score calculé sans le contrôle des interdits, score daté hors de la zone scellée | S05 |
| journées vides oubliées ; liste de journées vide ; test de 2 journées ; trades hors de la liste des journées → refus ; candidat et champion sur des journées différentes → refus | S06 |
| groupe à cheval sur deux journées → REJET ; trade découpé en deux groupes ; micro-trades ; fusion de trades ; gros trade gagnant découpé → la ligne 5 du verdict reste fausse | S07 |
| champion rejeté → pas « candidat » | S08 |
| voisins : un seul côté, entier ± 1 sur une grande valeur, voisin sur une seule journée, réglage fragile noyé, `sans_voisin` | S09 |
| stabilité : liste de gains mélangée ; liste de contrôle sans dates ; avantage éteint sur le dernier tiers ; stratégie nulle sur la zone de contrôle | S10 |
| témoin : toujours acheteur dans un marché qui monte | S11 |
| borne basse : 140 journées, journées liées ou asymétrie négative ; B3 et B4 resserrés | S12 |
| boucle : fichier de comparaison écrit à la main, ou déjà utilisé → refusé (aujourd'hui le piège F4 vérifie l'inverse) | S13 |
| score : table datée dans la zone scellée verrouillée → refus noté ; table datée dans la zone de contrôle → regard noté | S14 |
| la meilleure de 50 stratégies sans talent ne « bat pas le hasard » ; `p_sidak` réellement appelée | S15 |
| témoin : gain NaN ; `fraction` oubliée | S16, S18 |
| comparaison sur 1 à 4 journées → pas « au-delà du bruit » | S21 |
| chaque juge : entrée mal formée (NaN, texte, clé absente) → refus écrit, jamais un plantage | S23 |

## 5. Réponses courtes aux sept questions

- **(a) Le score suit-il le §3 ?** Oui pour la formule, les frais nets, les ordres découpés, la perte ouverte et la part de journées gagnantes. Non sur cinq points : cases vides (frais, groupe), frais négatifs ou colonne de frais absente (S01) ; « capital réinvesti » sans effet sur le score, d'où le levier (S02) ; journées sans trade seulement si on les déclare (S06) ; `groupe` déclaré, ce qui permet même de déplacer des gains d'un jour à l'autre et de gonfler le score (S07) ; dates scellées non refusées (S14).
- **(b) Le bootstrap ?** Sa mécanique est juste (blocs, graine, bornes). La borne à 5 % laisse passer 4,4 à 6,4 % de faux gains à 1300 journées, 5,4 à 8,8 % à 400, 5,1 à 9,4 % à 128 et 140, et 10 % ou plus à 10 journées et moins (S12, S06). Seul cas où elle est trop prudente : les gros gains rares (1,7 à 4,2 %).
- **(c) Le Deflated Sharpe ?** La formule est juste et un peu prudente : avec le vrai nombre d'essais, le meilleur de N stratégies sans valeur est validé dans 0 à 0,6 % des cas. Le défaut est autour : nombre d'essais déclaré, variance sans plancher (S04), verdict qui ne recalcule pas (S05), sévérité à fixer (S19).
- **(d) Trop de fausses améliorations en chaîne ?** Oui (S03). Avec une variante par tour : 2,2 faux « AMÉLIORÉ » en 50 tours, 2,9 en 100, 3,7 en 200, et un score fabriqué positif dans 84 %, 96 % et 100 % des cas. Avec le départage : 10 à 17. De plus, un candidat testé sur plus de journées que le champion est avantagé (S06), la machine à boucles accepte un fichier de comparaison écrit à la main (S13), et les reculs sont notés sans peser sur la décision (S22).
- **(e) Le témoin ?** Rang, « + 1 », sorties et frais sont justes, et il est bien calibré quand le sens est aléatoire. Réserves : sens à pile ou face (S11), horloge de New York (S17), taille laissée à l'appelant et pièce `temoin.json` sans commande (S18), gain NaN (S16).
- **(f) Stabilité et verdict final ?** Dans le verdict, aucune ligne n'est vraie quand une donnée manque. Mais il croit ce qu'on lui donne : un booléen passe pour un nombre, la ligne 8 reste vraie quand le contrôle des interdits a été sauté, rien ne vérifie que le score porte sur la zone scellée, et il plante sur le format du registre (S05) ; la ligne 5 (« ne repose pas sur quelques trades ») passe en découpant un gros trade en deux groupes (S07). La stabilité a cinq trous côté voisins (S09) ; côté périodes et zone de contrôle, l'ordre et l'origine des listes sont crus sur parole et le test « moyenne > 0 » est faible (S10). Une ligne est vraie « par défaut » dans un cas : `sans_voisin` avec une phrase de 20 caractères (S09, point 1).
- **(g) La correction pour essais multiples est-elle appliquée partout, et le compte peut-il être trop petit ?** Non, et oui. Aucun juge n'applique la correction : `p_sidak` n'est jamais appelée, le Deflated Sharpe n'est calculé par aucun juge, et `comparer`, le témoin, la stabilité et les portes 2 à 8 annoncent leurs résultats sans lire le nombre d'essais (S15). Le compte peut être trop petit de cinq façons : `--essais` oublié ou négatif, tour jamais fermé, essais faits hors de la machine à boucles (40 384 notés par le banc de l'étape 2, 0 au compteur), registre illisible, et variance des Sharpe sans plancher (S04).

## 6. Scripts d'essai et sorties

Tous hors du dépôt. Première passe : dossier `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/` ; chaque script a sa sortie à côté de lui, dans un fichier de même nom précédé de `sortie_` et terminé par `.txt` (exceptions : les essais e08 ont leurs sorties dans `e08_S1.txt`, `e08_S2.txt`, `e08_S3a.txt`, `e08_S3b.txt`, `e08_S3c.txt` ; l'essai e19 dans `sortie_e19_tokyo.txt` et `sortie_e19_ny.txt`). Seconde passe : dossier `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/`, qui contient les scripts nouveaux, leurs sorties, et les sorties des essais rejoués (mêmes noms).

| Script (première passe) | Sujet | Durée (environ) | Rejoué le 2026-12-19 |
|---|---|---|---|
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e01_score.py` | formule du §3, levier, journées, cas limites | 2 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e02_score_trous.py` | découpage, champion rejeté, journées nettoyées | 20 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e02c_microtrades.py` | micro-trades d'espérance négative | 65 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e03_bootstrap_mecanique.py` | mécanique du bootstrap | 2 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e04_bootstrap_taux.py` | taux de fausses alertes | 20 s | identique (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e04b_bootstrap_remedes.py` | remèdes (niveau, blocs) | 60 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e05_dsr.py` | Deflated Sharpe contre simulation | 40 s | identique (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e06_chaine.py` | chaîne de tours, modèle 1 | 35 s | identique (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e06b_chaine.py` | chaîne de tours, modèle 2 et règle corrigée | 50 s | identique (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e07_temoin_meca.py` | mécanique du témoin, valeur p | 3 s | identique (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e08_lancer.py` | calibrage du témoin (S1, S2, S3a, S3b) | 3 à 5 min chacun | identiques (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e08c_lancer.py` | calibrage du témoin (S3c) | 4 à 5 min | identique (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e09_stabilite_verdict.py` | stabilité, verdict, comptage des essais | 160 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e09b_verdict_essais.py` | verdict selon le nombre d'essais déclaré | 1 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e10_pieges_existants.py` | pièges A et B relancés | 5 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e12_temoin_heures_indices.py` | heures du témoin par indice | 1 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e13_regard_controle.py` | gardien et zone de contrôle | 1 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e14_nan_groupes.py` | NaN, frais négatifs, fusion de trades | 2 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e15_petits_n_et_severite.py` | peu de journées ; sévérité du DSR | 20 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e16_nuit_sans_swap.py` | positions gardées la nuit | 1 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e17_temoin_sens_garde.py` | correction proposée pour le témoin | 110 s | identique (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e18_taille_temoin_et_frontieres.py` | taille du témoin ; frontières du découpage | 70 s | identique (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e19_temoin_indice_tokyo.py` | témoin sur un indice hors horloge de New York (deux lancements : `tokyo 200` puis `ny 100`) | 3 à 4 min, puis 1 à 2 min | identiques (hors durée) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e20_colonnes_et_verdict.py` | colonnes `groupe` et `sens` ; verdict sans contrôle des interdits, dates du score | 2 s | sortie identique |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e21_boucle_declarations.py` | ce que `boucle.py fermer` accepte sur déclaration | 1 s | identique (hors horodatage) |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/e22_reculs.py` | score qui monte pendant qu'une autre mesure recule | 1 s | sortie identique |

| Script (seconde passe) | Sujet | Durée (environ) |
|---|---|---|
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p01_bootstrap_direct.py` | taux de fausses alertes, appel direct du dépôt, 128, 140 et 1300 journées | 6 min |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p02_chaine_50_200.py` | chaîne de 50, 100 et 200 tours avec la règle du dépôt | 200 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p03_score_dates_scellees.py` | le juge du score et les dates des zones | 2 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p04_stabilite_ordre.py` | stabilité : ordre de la liste, liste de contrôle, regards répétés | 3 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p05_essais_et_correction.py` | qui appelle la correction ; compteur du dépôt ; sous-comptages ; témoin sans correction | 15 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p06_stabilite_avantage_eteint.py` | stabilité : avantage éteint | 5 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p07_robustesse.py` | cas limites de tous les juges du périmètre | 5 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p08_petits_faits.py` | colonne de frais absente, code de retour du verdict, témoin sans commande, 2 journées, fin du scellé | 3 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p09_controle_seuils.py` | zone de contrôle : quatre seuils comparés | 45 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p10_cout_de_la_correction.py` | coût de la règle corrigée pour les vrais progrès | 10 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p11_lignes_des_plantages.py` | ligne exacte de chaque plantage ; série constante | 2 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p12_score_compose.py` | correction proposée pour S02 : score composé selon la taille | 3 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p13_temoin_spread_ordre_de_grandeur.py` | S17 : calcul de l'effet d'un spread plus cher payé par le témoin (sans le moteur) | 30 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p14_second_temoin_calibrage.py` | S11 : calibrage du second témoin, variante R, sur 200 stratégies de plus | 4 min |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p15_ligne5_decoupage.py` | S07 : ligne 5 du verdict quand un gros trade est découpé en plusieurs groupes | 2 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p16_second_temoin_variantes.py` | S11 : second témoin, variante P (calibrage), puis puissance des deux variantes (deux lancements : `calib 100 300` et `puissance 80 0.58`) | 4 min chacun |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p17_lissage_par_groupes.py` | S07 : gains du jour lissés par des groupes à cheval sur plusieurs journées | 20 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p18_groupes_de_bonne_foi.py` | S07 : contrôle, regroupement de bonne foi | 30 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p19_deux_temoins_granularite.py` | S11 : calcul de la perte de puissance de la règle des deux témoins selon le nombre de tirages (sans le moteur) | 1 min |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/p20_hors_liste_et_doublons.py` | S06 : trades hors de la liste des journées ; S02 : table recopiée deux fois | 40 s |
| `/tmp/claude-0/s/414212951476/scratchpad/relecture_statistiques/passe2/verif_citations.py` | contrôle : chaque ligne citée dans ce rapport se retrouve mot pour mot dans une sortie enregistrée | 1 s |

Ce dossier est temporaire : s'il est vidé, les sorties utiles sont recopiées ci-dessus dans chaque remarque.

## 7. Correspondance avec la première version, et limites

Ancienne numérotation → nouvelle : R1 → S01 ; R2 → S02 ; R3 → S03 ; R4 → S04 ; R5 → S05 ; R6 → S06 ; R7 → S07 ; R8 → S08 ; R9 → S09 ; R10 → S10 (partie stabilité) et M09 du rapport « moteur » (partie gardien) ; R11 → S11 ; R12 → S12 ; R13 → retirée (M01 et M10 du rapport « moteur ») ; R14 → S16 ; R15 → S17 ; R16 → S18 ; R17 → S19 ; R18 → dans S15 ; R19 → S20 ; R20 → S21 ; R21 → S13 ; R22 → S22. Nouvelles : S14, S15 (élargie), S23.

Limites de cette relecture :
- les simulations de chaîne (S03) reposent sur deux modèles simples de « candidat sans vrai gain » ;
- l'effet de S17 sur la valeur p n'est pas prouvé par une simulation du moteur : je n'en donne qu'un calcul d'ordre de grandeur (essai p13) ;
- la voie 2 de la correction de S03 (confirmation sur une moitié réservée) et le bootstrap studentisé de S12 ne sont pas essayés ;
- le second témoin proposé en S11 n'est essayé que sur un type de marché (hausse régulière) et avec 100 témoins par jeu ;
- la règle corrigée de S03 repose sur des valeurs p bootstrap, un peu trop optimistes dans les très petites probabilités (essai p10 : 1,0 % de faux progrès à k = 50 pour 0,2 % visé) ;
- S13, la fin de S08 et la fin de S14 touchent des fichiers ou des parties de fichiers hors de mon périmètre strict : à transmettre aux relecteurs concernés.
