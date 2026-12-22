# Corrections « compteur » — score, statistiques, comparaison, compteur d'essais

Fichiers corrigés : `outils/stats.py`, `outils/score.py`, `outils/comparer.py`, `outils/essais.py`,
`labo/mesures/niveau_prudent.py`, familles de pièges A et B. Le travail a été commencé par un premier correcteur, coupé
par un redémarrage ; tout a été relu et remesuré.

**Comment les pièges ont été vérifiés** : le nouveau `tests_pieges.py` a été lancé sur une copie des juges d'avant
(commit e15591f) puis sur les juges corrigés. Sur l'ancien code A32 à A35, B14, B16 et B18 ratent. Les autres s'y
arrêtent sur un paramètre ou un champ qui n'existait pas ; le même défaut a donc été reproduit à part, sans rien de
nouveau dans l'appel (tableau à la fin). B11 calcule lui-même l'ancien test à côté du nouveau.

## 1. A01 = T101 = T201 — nombre de variantes — CORRIGÉE

- `essais.enregistrer_comparaison` : variantes = toutes celles des bancs et toutes les listes notées (empreintes
  distinctes) de l'étape depuis le dernier champion couronné **par une vraie hausse**. Une comparaison perdue ne remet
  rien à zéro.
- `essais.couronner` (nouveau) écrit le repère du couronnement. Un premier champion et une victoire au départage ne
  remettent rien à zéro : aucun des deux n'a passé le seuil corrigé. Tant que `boucle.py` ne l'appelle pas, rien n'est
  jamais remis à zéro (prudent).
- `essais.compte` compte toutes les comparaisons, plus les bancs, plus les listes notées qui n'ont pas été comparées.
- `comparer` inscrit aussi au compteur un candidat refusé, trop court ou pas assez différent.
- Pièges B16 (vrai juge, 300 journées, 12 étapes par ligne) et B17 (les règles de remise à zéro).

| Étapes avec un faux progrès (B16) | avant | après |
|---|---|---|
| 200 variantes, un mauvais candidat puis le meilleur | 2/12 | 0/12 |
| 1 000 variantes, un mauvais candidat puis le meilleur | 7/12 | 0/12 |
| 200 variantes, les dix meilleures l'une après l'autre | 5/12 | 0/12 |

## 2. T102 — départage — CORRIGÉE

- `comparer` accorde le départage si (a) le score est indécis, (b) le surplus de gagnants par jour passe le même test
  avec le même seuil (Šidák et rang), (c) le score du candidat n'est pas sous le score officiel.
- Le score officiel est rendu à part (`score_officiel_avant`, `score_officiel`) ; un départage ne le change pas.
- Une vraie hausse contre un champion venu d'un départage n'ajoute au score officiel que l'écart mesuré avec lui :
  sinon la chance accumulée par les départages y entrerait à la première hausse.
- Pièges B18 (40 tours de bruit avec un gagnant de plus par jour) et B19 (les conditions une par une).
  B18, après : 17 départages, score mesuré −0,59 → 1,65, score officiel inchangé (−0,59).
  Avant : 13 départages et une hausse, score annoncé −0,26 → 2,49.
- G15 et G16 (famille G) portent aussi sur ce juge. Ils n'ont pas été relancés (consigne) : à surveiller à la réunion.

## 3. T114 + T202 — test de comparaison — CORRIGÉE

- `stats.p_student_par_blocs` : blocs deux fois plus longs ; variance augmentée de 1 / longueur du bloc (liens entre
  blocs voisins) ; correction d'asymétrie de Hall, retenue seulement quand elle rend le test plus sévère.
- Seuil hors de portée du bootstrap : la valeur p est celle du test par blocs, à condition qu'aucun tirage ne soit
  nul ou négatif. Le résultat le dit (`hors_de_portee`, `methode`). Piège B13.
- Piège B11 : B7 pour des scalpeurs et des journées liées.

Étapes de 20 tours × 8 variantes de bruit, la meilleure moyenne présentée à chaque tour : part des étapes avec au moins
un faux progrès, en %. Premier nombre : niveau 0,10 ; second : un seul test du comparateur, niveau 0,05. 1 000 étapes
par case (erreur de mesure au plus 0,9 point).

| Loi | n = 60 | n = 150 | n = 300 | avant (niveau 0,10 ; T202) |
|---|---|---|---|---|
| normale | 3,6 / 1,7 | 6,4 / 2,7 | 7,2 / 4,0 | 8,2 à 8,5 |
| journées liées 0,3 | 6,4 / 3,0 | 6,8 / 3,4 | 7,2 / 3,8 | 13,1 à 16,1 |
| Student 3 | 3,6 / 1,6 | 4,9 / 2,2 | 6,6 / 3,3 | 11,3 à 12,8 (avec liens) |
| scalpeur 90 % | 4,5 / 2,3 | 4,9 / 1,9 | 6,0 / 3,0 | 12,5 à 14,0 |
| scalpeur 95 % | 0,2 / 0,0 | 3,6 / 1,4 | 4,0 / 1,3 | 20,2 à 37,5 |
| scalpeur 98 % | 0,4 / 0,4 | 2,5 / 0,8 | 4,0 / 1,6 | 20,8 à 45,2 |
| scalpeur 98 % et liens 0,3 | 1,2 / 0,8 | 4,5 / 2,0 | 6,1 / 2,3 | non mesuré |
| rares gros gains | 1,2 / 0,5 | 1,9 / 0,5 | 2,6 / 1,1 | non mesuré |

Le niveau annoncé (10 % par étape, 5 % par test) est tenu dans toutes les cases : il ne change pas.

Même essai avec 200 variantes par tour (400 étapes par case, erreur de mesure jusqu'à 1,3 point) : 0,0 à 6,8 % au niveau 0,10
et 0,0 à 4,8 % au niveau 0,05 ; le plus haut est « journées liées » à 300 journées.

**Puissance** : part des vrais écarts acceptés, en % (nouveau test / ancien test), au niveau 0,05 du comparateur ; 400
séries par case, 150 à 1 250 journées.

| Journées, loi, écart de Sharpe annuel | rang 1, 1 variante | rang 1, 8 var. | rang 5, 8 var. | rang 20, 8 var. | rang 1, 200 var. |
|---|---|---|---|---|---|
| 60, normale, 4 | 34 / 45 | 8 / 16 | 0 / 3 | 0 / 0 | 0 / 3 |
| 60, scalpeur 98 %, 4 | 19 / 46 | 0 / 20 | 0 / 6 | 0 / 2 | 0 / 6 |
| 150, normale, 4 | 76 / 80 | 40 / 53 | 10 / 19 | 2 / 5 | 7 / 16 |
| 150, scalpeur 98 %, 4 | 62 / 79 | 20 / 51 | 2 / 26 | 0 / 9 | 0 / 22 |
| 300, normale, 2 | 48 / 53 | 18 / 22 | 4 / 6 | 0 / 1 | 2 / 4 |
| 300, normale, 4 | 98 / 99 | 84 / 94 | 46 / 66 | 18 / 34 | 42 / 61 |
| 300, scalpeur 98 %, 2 | 46 / 55 | 15 / 30 | 2 / 12 | 0 / 4 | 1 / 10 |
| 300, scalpeur 98 %, 4 | 94 / 96 | 70 / 84 | 26 / 62 | 4 / 39 | 19 / 58 |
| 1 250, normale, 2 | 99 / 99 | 94 / 95 | 73 / 79 | 40 / 53 | 67 / 73 |
| 1 250, liées 0,3, 2 | 90 / 91 | 69 / 75 | 33 / 43 | 13 / 17 | 28 / 35 |
| 1 250, scalpeur 98 %, 2 | 99 / 100 | 91 / 97 | 67 / 79 | 33 / 50 | 61 / 75 |
| 1 250, toutes, 4 | 100 / 100 | 100 / 100 | 99 à 100 | 97 à 100 | 99 à 100 |

Sur la marche en avant (1 250 journées), la perte est modérée. Sur 300 journées ou moins, elle est forte dès que le rang ou
le nombre de variantes monte : c'est le prix du taux tenu, une partie des acceptations de l'ancien test étant de la chance.

**D039 doit devenir** : voir « décisions » plus bas.
**Limite** : une perte trop rare pour figurer dans les journées jugées n'est vue par aucun test (écrit dans l'en-tête).

## 4. A05 = T103 — périodes trouées — CORRIGÉE

`score._lire_periode` : quelle que soit la forme (paires, liste de paires, journées), tout jour ouvrable manquant entre
la première et la dernière journée donne REJET ; tout ordre clôturé un jour hors des paires aussi. Deux périodes qui se
touchent restent permises et donnent le même score qu'une seule. Piège A33.

## 5. S14 — zones interdites — CORRIGÉE

`score.calculer` passe la période et les instants des ordres au gardien (`score._garde_des_zones`) ; paramètre
`regard_controle=(étape, motif)` sur `calculer` et `comparer`, option `--regard-controle MOTIF` sur les deux commandes.
Scellé verrouillé → REJET ; contrôle sans regard → REJET ; `comparer` répond « indéterminée » (et n'emploie jamais le
scellé, même ouvert). Une fois l'épreuve finie (état UTILISE), seule la période annoncée à l'ouverture peut être notée de
nouveau : la porte en a besoin pour recalculer le verdict. Piège A36 (ordres fabriqués, aucune donnée lue).

## 6. S01, S02, T109 — CORRIGÉES

- S01 : `frais_frac` est une colonne obligatoire. Piège A34. (`moteur.vers_table` et `rejouer_ticks` l'écrivent déjà.)
- S02 : lignes identiques répétées → REJET, même sous un autre `groupe`. Piège A32. **A21 réécrit** : il consacrait
  l'acceptation des doublons ; il double maintenant chaque ordre par un ordre simultané à l'objectif différent.
  **A14** : ses deux petits gains étaient identiques, ils diffèrent maintenant (2 et 3 points).
- T109 : sortie de l'un = entrée du suivant, même sens → un seul trade. Piège A35.

## 7. S12, T207 — borne basse sur peu de journées — CORRIGÉE

- Minimum pour annoncer un score : 100 journées au lieu de 60 (`score.JOURS_MIN`).
- Sous 500 journées, la borne est prise à 1 % (`stats.niveau_prudent(n)`) ; à partir de 500, elle reste à 2,5 %. La
  marche en avant (environ 1 250 journées) n'est pas touchée ; l'épreuve scellée (environ 140 journées) l'est.
- `labo/mesures/niveau_prudent.py` : dix lois, dont pertes rares ET journées liées et liens de 0,5 ; 100, 140, 500 et 1 250
  journées ; niveau retenu = le plus grand dont le taux + 2 erreurs de mesure reste sous 5 % ; empreintes de `stats.py`
  et de la mesure dans le rapport. **A24** passe à 600 journées et **A28** à la nouvelle limite. Piège B12.

Mesure enregistrée (`rapports/etape1/niveau_prudent.json`, 6 000 séries par loi, 3 000 à 1 250 journées), part de faux gains du pire scénario :

| Journées | niveau 2,5 % | niveau 1 % | niveau employé |
|---|---|---|---|
| 100 | 7,1 % | 4,2 % | 1 % |
| 140 | 6,5 % | 3,7 % | 1 % |
| 500 | 4,3 % | 2,3 % | 2,5 % |
| 1250 | 3,7 % | 1,7 % | 2,5 % |

Avec deux erreurs de mesure en plus : 4.75 % au niveau 1 % (séries courtes), 4.88 % au niveau 2,5 % (séries longues). Niveaux retenus : 1 % et 2,5 %, ceux du juge (`conforme` vrai).

Pourquoi 500 : à 2,5 %, une mesure séparée (8 000 séries, taux du pire cas) donne 5,2 % à 250 journées, 4,5 % à 400 et
4,3 % à 500. À 400, il ne reste presque pas de marge une fois l'erreur de mesure ajoutée. À 60 journées, 1 % ne suffit
pas (5,4 %, 4 000 séries) : c'est la raison du nouveau minimum.

## 8. S23 (restes) — CORRIGÉE

`sharpe` d'une série constante = NaN ; `sharpe_deflate` rend `dsr` NaN et une `raison` si le nombre d'essais est absent,
nul ou illisible ; texte dans `sl_initial`, `sl_final` ou `tp`, colonne en double, millisecondes, période absurde → REJET
avec raison ; journal des essais abîmé → `essais.JournalAbime` (jamais un compte plus petit, rien d'ajouté), `comparer`
répond « indéterminée ». Pièges A37, B14, B15.

## 9. N03 — étape hors de 1 à 11 — CORRIGÉE (partie compteur)

`essais.etape_valide` : refus dans `noter`, `enregistrer_comparaison`, `couronner`, `nombre_variantes` ; `comparer` répond
« indéterminée » ; les commandes rendent 4. Piège B15. Reste ailleurs : vérifier que l'étape déclarée est la bonne.

## 10. S15 — nombre de variantes d'une étape — FAITE

`essais.nombre_variantes(etape)` : toute l'étape (bancs, listes notées, listes comparées, empreintes distinctes) ;
`depuis_champion=True` : le nombre donné à Šidák par le comparateur. Commande `essais.py variantes --etape N`. Piège B17.

## 11. Levier réel après une perte — DÉFAUT CONFIRMÉ, CORRIGÉ

Essai : perte de 20 % du capital le matin, puis position de 18 × le capital du matin, soit 22,5 × ce qu'il en reste :
verdict OK avant. `score.exposition_reelle_max` rapporte maintenant l'exposition, à l'ouverture de chaque ordre, au
capital du matin moins les pertes nettes déjà encaissées dans la journée ; un gain ne donne droit à rien. Au-dessus de 20
→ REJET. Piège A38. Les pertes encore ouvertes (latentes) ne sont pas comptées : une liste d'ordres ne les montre pas.

## Défauts reproduits sur l'ancien code (même appel, ancien puis nouveau)

| Essai | avant | après |
|---|---|---|
| ordres scellés | OK | REJET |
| ordres de contrôle sans regard | OK | REJET |
| `comparer` sur des ordres scellés | « candidat » | « indeterminee » |
| texte dans `sl_initial` ou `sl_final` | plantage | REJET |
| levier réel 22,5 après une perte | OK | REJET |
| `noter` à l'étape 12, comparaison à l'étape 99 | acceptés | `ValueError` |
| journal des essais abîmé | plantage JSON | `JournalAbime` |

## Changements d'interface

- `score.calculer(..., regard_controle=None)` ; `frais_frac` obligatoire ; `JOURS_MIN` 60 → 100 ; champs ajoutés
  `niveau_borne`, `exposition_reelle_max` ; `unite_score` donne le niveau réellement employé.
- `comparer.comparer(..., score_officiel=None, regard_controle=None)` ; champs ajoutés `score_officiel_avant`,
  `score_officiel`, `comparaison.methode`. `departage.score_de_reference` est maintenant toujours un nombre (la barre à
  atteindre). `candidat` ou `champion` peut valoir `None` si l'étape ou le journal est refusé. Options `--reference`,
  `--score-officiel`, `--regard-controle`.
- `stats.borne_basse(niveau=None)` : par défaut `niveau_prudent(n)` ; `stats.niveau_prudent`, `NIVEAU_PRUDENT_COURT`,
  `JOURS_NIVEAU_PRUDENT`, `BLOCS_LONGS` ajoutés ; `comparaison_appariee` rend `methode` ; `sharpe_deflate` rend `raison`.
- `essais` : `couronner`, `nombre_variantes`, `etape_valide`, `JournalAbime` ; genre de ligne « champion » ; `lire` peut lever
  `JournalAbime` (une `ValueError`). `compte` compte plus qu'avant (toutes les comparaisons).
- `niveau_prudent.json` : `mesures` a de nouvelles clés, `pire_scenario_plus_deux_erreurs` remplace `pire_scenario_par_niveau` ;
  ajoutés : `niveau_retenu_series_courtes`, `niveau_du_juge_series_courtes`, `empreintes`. `conforme`, `niveau_retenu` et
  `niveau_du_juge` gardent leur nom.

## À faire ailleurs

`outils/boucle.py` (correcteur suivant) :
1. appeler `essais.couronner(etape, empreinte_table, par_departage=...)` à chaque couronnement, premier champion compris ;
2. passer à `comparer` le score officiel gardé dans l'état (`score_officiel=champion["score"]`) en plus de `tr_reference` ;
3. mettre `score_avant = res["score_officiel_avant"]` et `score_apres = res["score_officiel"]`, et garder dans l'état du champion ce
   score officiel (`score`) à côté du score mesuré de sa table (`candidat.score`) ;
4. attraper `essais.JournalAbime` et `ValueError` (étape) : REFUS propre ;
5. compter au moins un essai pour tout tour fermé sans candidat (T106) ; ne pas compter dans le plateau un tour dont la
   comparaison est `hors_de_portee` ; une période où le champion n'a pas été testé reste à refuser (T108).

Autres :
- `outils/porte.py`, `_champion` : après un départage, le score recalculé de la table n'est plus le score officiel ; comparer
  le recalcul au score mesuré, et afficher le score officiel. Ligne « Niveau de prudence » : exiger aussi
  `niveau_du_juge_series_courtes == stats.NIVEAU_PRUDENT_COURT` et `empreintes["outils/stats.py"]` à jour.
- `outils/rejouer_ticks.py`, `outils/temoin.py`, `labo/banc/etape2.py` : transmettre `regard_controle` à `score.calculer` quand la
  période touche la zone de contrôle, sinon REJET.
- `outils/stabilite.py` : minimum de 60 journées de contrôle à revoir (le score en demande 100) ; Šidák selon les regards.
- `outils/temoin.py`, `outils/porte.py` (S15) : corriger de `essais.nombre_variantes(etape)`.
- `outils/empreintes.py` : ajouter `labo/mesures/niveau_prudent.py` à `JUGES`.
- `labo/banc/` (T206) : appeler `essais.noter` avec le nombre de variantes ; inscrire les essais déjà faits à l'étape 2.
- `labo/banc/calculs.py` : `stats.borne_basse(g)` suit maintenant le niveau de la durée (1 % sous 500 journées).
- Pièges des autres familles : ceux qui notent moins de 100 journées ou une table sans `frais_frac` seraient à adapter.

## Décisions à noter dans docs/DECISIONS.md

- **D039, à remplacer** : « Au-delà du bruit » = la plus grande des deux valeurs p du bootstrap et d'un Student par blocs
  corrigé (blocs doublés, variance élargie, asymétrie de Hall retenue seulement si elle est plus sévère) ; hors de portée du
  bootstrap, le Student par blocs décide si aucun tirage n'est ≤ 0. Šidák sur les variantes de l'étape depuis le dernier
  champion couronné par une hausse, seuil 5 % / (k × (k + 1)) par test. Risque d'un faux progrès par étape : sous 10 %,
  mesuré sur six lois, scalpeurs compris (et non plus « quel que soit » le cas).
- D040, à compléter : toutes les comparaisons comptent ; un journal abîmé ou une étape hors de 1 à 11 est un refus.
- D042, à compléter : le score officiel ne change pas après un départage ; une hausse ensuite n'ajoute que l'écart mesuré.
- Borne basse : 2,5 % à partir de 500 journées, 1 % en dessous, pas de score sous 100 journées.
- Le levier (20) se juge aussi sur le capital restant après les pertes de la journée.
- `score` et `comparer` passent par le gardien des zones ; après l'épreuve, seule la période annoncée se recalcule.

## État des pièges

Familles A et B lancées ensemble sur les juges corrigés : 58/58 attrapés (16 minutes, machine partagée).
Les autres familles n'ont pas été lancées (consigne).

## Note sur les commits

La ligne « Co-Authored-By » des commits suit la consigne d'attribution de l'outil employé, pas celle de `CONSIGNES.md`.

## Après la contre-vérification

Reprise des points « partielle » et des défauts V1 à V7. Anciens juges de cette section : commit 256051c. Le nouveau
`tests_pieges.py` a été lancé sur leur copie : A35, A37, A39 à A42, B14, B20 à B23 y ratent, tous sont attrapés sur les juges
corrigés. Quand cette section contredit ce qui précède, c'est elle qui vaut.

### V1 et point 6 (T109) — trade coupé à une ou quelques secondes — CORRIGÉE, avec une limite écrite

Deux protections :
1. `score.reconstruire_trades` réunit deux ordres de même sens séparés de `ECART_MEME_TRADE` = 2 secondes au plus. Piège A35
   étendu à 0, 1 et 2 secondes (avant : 2,49 → 12,47 gagnants par jour).
2. `comparer` ne compte comme différentes que les journées dont le gain change de plus que ce que déplace une coupe (au plus la
   moitié de r² / f par trade ; tolérance : la somme des r² / f du champion). Un champion coupé n'a donc aucune journée
   différente, quel que soit l'écart de temps. Piège A39 (1 et 30 secondes, trades de 10 et de 90 points).

Essai du contre-vérificateur (`a_decoupe.py`) : couronné 0 fois sur 20 dans les quatre cas (avant : 7 sur 20 à une seconde).

**Pourquoi 2 secondes** : part des trades honnêtes réunis au précédent, listes du vrai moteur sur un marché fabriqué (120 journées,
une cotation par seconde, 2 500 à 30 000 trades). Le moteur décide à l'ouverture d'une minute, donc une ré-entrée rapide est rare.

| Stratégie (objectif = stop = 6 points) | 1 s | 2 s | 3 s | 5 s | 10 s |
|---|---|---|---|---|---|
| élan de la minute | 0,8 % | 1,6 % | 2,3 % | 3,8 % | 7,7 % |
| au hasard | 0,9 % | 1,7 % | 2,4 % | 4,0 % | 8,1 % |
| toujours à l'achat (pire cas) | 1,7 % | 3,4 % | 4,9 % | 8,1 % | 16,4 % |

À 2 secondes, les trades honnêtes réunis restent sous 4 % ; la même règle vaut pour le candidat et le champion.
Confirmé sur le vrai marché (USTEC, février 2024, derrière le verrou, 9 listes de 1 945 à 22 401 trades) : au plus 1,6 % à 2 secondes, 2,5 % à
3 secondes, 4,3 % à 5 secondes ; jamais une ré-entrée à la seconde même.

**Coût de la seconde protection** : objectif et stop déplacés de 1 % : 115 journées différentes sur 120 (120 au sens strict) ; de 5 % :
120 sur 120 ; une minute de décision sur 200 retirée : 29 (39 au sens strict) ; une sur 1 000 : 7 (8).

**Limite** : une liste fabriquée qui coupe ses trades à plus de 2 secondes ET change vraiment ses gains passe encore. Dans une vraie
liste chaque coupe paie le spread ; c'est le rejeu au tick qui doit refuser une liste qui ne le paie pas.

### V2 — taille d'un trade formé d'ordres qui se suivent — CORRIGÉE

`score.taille_des_trades` : la plus grande exposition ouverte à la fois, et non la somme. Essai du contre-vérificateur : 3,0
trades normaux par jour sur 3,0 (avant 0,33). Piège A40. Une chaîne de cinquante ordres collés reste un seul trade (c'est T109) :
elle compte un gagnant, pas cinquante.

### V3 et point 11 — plafond de levier — CORRIGÉE côté juge ; le banc reste à brancher

- La règle du juge ne change pas : un ordre à 20,2 fois le capital restant serait refusé par le courtier.
- `score.plafonner_tailles(table, levier=19,5)` rend la taille qu'un robot pourrait ouvrir : la demande, ramenée au capital du matin
  moins les pertes déjà encaissées ce jour-là. Elle ne regarde que des ordres déjà clôturés. Le refus du juge y renvoie.
- 19,5 et non 20 : une liste ramenée exactement à 20 serait refusée au rejeu au tick dès que ses pertes y sont un peu plus grosses.
  La marge couvre 2,5 % du capital d'écart par jour, soit cinq pertes entières au risque de 0,5 %.
- Piège A42, au plafond du banc (stop de 4 points, taille 20) : liste brute refusée ; plafonnée : tailles de 19,27 à 19,50, OK, score
  23,06 (23,68 sans plafond) ; toujours OK avec des pertes plus grosses de 20 %.
- `labo/banc/` n'est pas dans la liste des fichiers de cette mission : **tant que le banc n'appelle pas cette fonction, une liste au
  plafond est refusée**. Voir « à faire ailleurs ».
- Une position déjà ouverte n'est pas rejugée quand une perte survient ensuite : règle voulue (le courtier contrôle à l'ouverture),
  maintenant écrite dans l'en-tête.

### V4 et point 8 (S23) — le compteur n'écrit que ce qu'il sait relire — CORRIGÉE

- `_ajouter` contrôle la ligne avec les règles de la lecture ; sinon ValueError et rien n'est écrit. Journées non entières ou
  inférieures à 1, empreinte qui n'est pas un texte, nombre au-dessus d'un milliard : refusés.
- Dernière ligne sans fin de ligne : elle est ajoutée avant d'écrire.
- Défaut voisin trouvé ici : une origine contenant un séparateur Unicode (U+2028, U+0085) s'écrivait puis rendait le journal
  illisible. Corrigé (lecture coupée sur « \n » seulement).
- Piège B20 ; B15 étendu (empreinte en liste, Sharpe de 400 chiffres).

### V5 et point 8 (S23) — plantages restants — CORRIGÉE

- Liste ou dictionnaire dans une colonne : `empreinte_table` lève ValueError, `calculer` rend REJET, `comparer` garde le champion et
  compte l'essai. Piège A37 étendu.
- Journal des boucles abîmé : `essais` contrôle chaque tour, `comparer` répond « indéterminée » avec la raison. Piège B22.
- `sharpe_deflate` : plus de mille milliards d'essais → `dsr` NaN et une raison. Piège B14 étendu.
- Les essais du contre-vérificateur (`a_entrees`, `a_journal`, `a_plafond`) relancés : il ne reste que des ValueError avec raison.

### V6 — deux juges en même temps — CORRIGÉE

Verrou (`fcntl.flock` sur le dossier du journal, aucun fichier de plus) de la lecture à l'ajout, dans `noter`,
`enregistrer_comparaison`, `inscrire_decision`, `couronner`. Piège B21 : 4 processus, 160 comparaisons, 160 rangs différents (avant :
156). `course.py` : aucun rang en double.

### V7 et points 1, 5, 9 — CORRIGÉE

- `comparer` inscrit sa décision (`essais.inscrire_decision`, genre « decision », qui n'est pas un essai). `couronner` ne remet à zéro
  que si la dernière décision sur la liste est « candidat » sans départage, contre une liste déjà couronnée. Piège B23.
  B17 appelle maintenant `inscrire_decision` avant la vraie victoire : il écrivait le journal sans le juge.
- Regard de contrôle sous une étape hors de 1 à 11 : REJET, rien d'inscrit au registre. Piège A41.
- `essais.compte(99)` : ValueError.
- `score.gains_du_jour` : supprimée (aucun appelant ; elle calculait sans passer par le gardien).

### Point 2 — B19 sur l'ancien code — PREUVE REFAITE

B19 relancé sur les juges e15591f sans aucun champ nouveau : même victoire au départage, score annoncé −0,26 → 0,40 ; sur les
juges corrigés, −0,59 → −0,59. L'ancien code avait donc bien le défaut.

### Point 6 (S02) — doublon décalé de 1e-9 — ÉCARTÉ, essai à l'appui

La liste doublée avec ce décalage rend exactement les mesures d'une liste de taille 2 : score 6,781, 600 trades, 2,507 gagnants
par jour, exposition 2,0 dans les deux cas. Deux fois la taille 11 : REJET (22 fois le capital). Ce n'est pas un gain caché, c'est
une taille plus grosse, déclarée et bornée par le levier.

### Point 7 — pertes très rares et journées très liées (0,5) — LIMITE ÉCRITE ET MESURÉE

La loi est ajoutée à la mesure, à part (`limites` dans `niveau_prudent.json`), sans servir au choix du niveau : le niveau prudent est
une décision du projet. Au niveau employé : 5,1 % de faux gains à 100 journées, 4,6 % à 140, 4,8 % à 500, 3,8 % à 1 250 (6 000
séries, 3 000 à 1 250 journées ; erreur de 0,3 à 0,4 point) ; le contre-vérificateur trouve 5,6 % à 100 et 5,2 % à 800. Mesure relancée après la
retouche de `stats.py` : empreintes à jour, niveaux inchangés (1 % et 2,5 %), `conforme` vrai. Écrit aussi dans l'en-tête de `stats.py`.

### Point 3 — pertes trop rares pour être vues

Rien à corriger dans le test : aucune statistique ne voit une perte absente des journées. Le témoin au hasard doit couvrir ce cas.

### Changements d'interface (en plus)

- `score` : ajoutés `plafonner_tailles`, `taille_des_trades`, `ECART_MEME_TRADE`, `LEVIER_DE_TAILLE` ; supprimée `gains_du_jour` ;
  `empreinte_table` peut lever ValueError ; la commande écrit `empreinte_table` nulle si la table est illisible.
- `comparer` : `n_jours_differents` ne compte plus les journées égales à une coupe près.
- `essais` : `inscrire_decision`, genre de ligne « decision », `N_MAX` ; `compte` refuse une étape hors de 1 à 11 ; `couronner` ne remet à
  zéro qu'après une victoire inscrite par le juge ; `noter` et `enregistrer_comparaison` refusent des journées non entières.
- `stats` : `N_ESSAIS_MAX`. `niveau_prudent.json` : `limites`.

### À faire ailleurs (en plus)

1. **`labo/banc/etape2.py`, `table_officielle`** (V3, avant de relancer le banc) : après `pd.concat`, écrire
   `table["fraction"] = score.plafonner_tailles(table)` ; reporter ces tailles dans le fichier des décisions (rejeu au tick et témoin les
   relisent) ; retirer un ordre de taille 0. `calculs.rendement` garde la taille fixe, l'écart est du second ordre.
2. Robot MQL5 : même règle de taille (capital restant du jour × 19,5).
3. `outils/boucle.py` : `lire_journal` gagnerait à contrôler la forme des tours (les commandes de la boucle plantent encore sur un journal
   abîmé) ; ses écritures ne sont pas verrouillées, et le retour en arrière de `cmd_fermer` peut effacer une ligne du compteur écrite
   par un autre processus pendant la fermeture.
4. Familles F et G (F19, F27, G15, G16) : elles passent par `comparer` et `couronner` ; non relancées ici (consigne).

### Décisions à noter (en plus)

- Une ré-entrée de même sens dans les 2 secondes continue le même trade ; la taille d'un trade est sa plus grande exposition.
- Les bancs fixent les tailles avec `score.plafonner_tailles` (19,5 fois le capital restant) ; le juge refuse au-dessus de 20.
- Le nombre de variantes ne repart de zéro que sur une victoire inscrite par le juge.

### État des pièges

Familles A et B lancées sur la version finale : 66/66 attrapés (11 minutes). Aucune autre famille lancée (consigne).
