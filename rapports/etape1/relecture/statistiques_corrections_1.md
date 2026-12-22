# Contre-vérification des corrections S01 à S11 — relecteur corr_stats_a (contexte vierge)

Essais lancés dans une copie du dépôt, jamais dans le dépôt lui-même. Scripts : `/tmp/claude-0/s/414212951476/scratchpad/relecture2/corr_stats_a/essais/` (`t01.py` à `t11.py`, base commune `base.py`). Lancer : `cd /tmp/claude-0/s/414212951476/scratchpad/relecture2/corr_stats_a/essais && NUMBA_NUM_THREADS=1 python3 t01.py`. Aucune donnée scellée ni de contrôle n'a été lue.

## En bref

- 2 remarques corrigées (S08, S11), 1 corrigée avec restes mineurs (S09), 8 partielles (S01 à S07, S10).
- À régler avant le gel, par ordre : **T101** (le nombre de variantes est oublié après la première comparaison : jusqu'à 99 % de faux progrès), **T102** (le départage reste un cliquet : le bruit pur finit avec un score positif), **T103** (périodes trouées acceptées), **T104** (le contrôle anti-martingale rejette une stratégie honnête qui mise plus quand elle est plus sûre).
- Les pièges existants passent dans la copie (A 32/32, F 13/13, G 17/17), mais aucun ne couvre les défauts T101 à T113.

## Fichiers lus

En entier : docs/REGLES.md, docs/fiches/etape_01.md, docs/DECISIONS.md, outils/score.py, stats.py, comparer.py, essais.py, temoin.py, stabilite.py, verdict_final.py, interdits.py, boucle.py, scelle.py, temps.py, labo/config/decoupage.json.
En partie : rapport statistiques.md (S01 à S11 ; quelques longues lignes coupées à l'affichage), porte.py (étapes 2 à 8 et 10), tests_pieges.py (A, une partie de B, D, F, G), moteur.py (`vers_table`), calendrier.py, rejouer_ticks.py.

## Verdict par remarque

| Remarque | Verdict | Preuve | Reste à faire |
|---|---|---|---|
| S01 frais vides, négatifs, absents | PARTIELLE | t01 : frais NaN, −5 pb, −inf, prix NaN, groupe NaN, sens 1,9 et NaN → tous REJET. Mais SANS la colonne `frais_frac` : score −7,445 → +0,555, verdict OK, et `comparer` rend « candidat, score au-delà du bruit ». Idem si la colonne s'appelle « commission ». | Mettre `frais_frac` dans `score.COLONNES` (score.py:69, 171). Piège : colonne retirée ou mal nommée. |
| S02 score qui monte avec la taille | PARTIELLE | t01 : taille 20,1, 100, 400, 1500 → REJET ; sans plafond, taille 400 → −431 ; taille 1500 → compte ruiné. Reste : la table recopiée deux fois passe sans message (1,495 → 2,979) et `comparer` rend « candidat » (seul recul listé : perte_max). Le piège A21 accepte ce cas. | Refuser, ou au moins signaler, des lignes identiques. |
| S03 faux progrès tour après tour | PARTIELLE | t06, 50 tours de bruit, 1300 journées, 25 chaînes : sans surplus de gagnants, 4 à 8 % de chaînes ont un faux progrès, score > 0 dans 0 % (avant : 84 à 100 %). Avec +3 % de gagnants sans gain : départage accordé dans 100 % des chaînes (7,4 à 7,6 fois), score > 0 dans 96 à 100 %. | Voir T101 et T102. |
| S04 nombre d'essais déclaré à la main | PARTIELLE | Plancher de variance présent (B2) et registre illisible : erreur au lieu de 0 (lecture du code). Mais t05 : 40 variantes notées par `score.calculer()` → compteur 0 ; 6 tours « RIEN DE MIEUX » fermés sans `--candidat` → compteur 0 ; comparaison à moins de 30 journées différentes ou candidat rejeté → compteur 0. | Voir T106. |
| S05 verdict sur chiffres tout faits | PARTIELLE | Score, DSR, voisins et registre sont bien recalculés ; les cas de G7 et G9 sont refusés. Mais t09 : la MÊME table avec la seule colonne `cout_spread_frac` × 1,5 rend la ligne 4 vraie → VALIDÉ ; quatre copies de la table du champion comme « voisins » → VALIDÉ. | Voir T105, T107, T112. |
| S06 liste des journées | PARTIELLE | t01 : liste trouée → REJET ; période vide → REJET ; 2 jours → TROP_COURT. Mais le même trou écrit en liste de paires → verdict OK. Et une période élargie fait gagner la même stratégie (t10 : 40 cas sur 40). | Voir T103 et T108. |
| S07 groupes et tailles déclarés | PARTIELLE | t03 : groupes à cheval → 50/50 rejetés ; découpe au même instant → 800 trades et gagnants inchangés ; poussière ignorée (A22). Reste : découpe bout à bout (la fin de l'un = le début du suivant) → 800 trades deviennent 1600, gagnants par jour 2,265 → 4,53 ; ligne 5 « sans 1 % » 0,10 → 1,435 en 10 morceaux ; départage gagné 14 fois sur 30 (t10). | Voir T109. |
| S08 victoire par forfait | CORRIGEE | t02 : champion sans stop → « indeterminee » ; champion vide → « champion » (le candidat perdant ne gagne pas). La machine à boucles refuse alors AMÉLIORÉ ; piège G15. | — |
| S09 réglages voisins | CORRIGEE | t07 : les cinq cas du rapport (phrase seule, un seul côté, 299/301, une seule journée, réglage fragile noyé) → tous refusés ; piège G13. | Restes mineurs : T111. |
| S10 périodes et zone de contrôle | PARTIELLE | Seuil du contrôle durci : avantage éteint accepté 13 % (avant 40 %). Mais t07 : dans l'ordre False, liste mélangée True ; contrôle = 120 meilleures journées de recherche recopiées → True ; stratégie nulle : 19 % avec 1 regard, 51 % avec 3, 90 % avec 10. | Voir T110. |
| S11 témoin au sens tiré | CORRIGEE | t08 : toujours acheteur, 24 marchés qui montent : p < 0,01 face à « jour et sens » 24/24, face à « jour seul » 0/24 ; « bat le hasard » 0/24. Les journées sont permutées en bloc (la variante bien calibrée). Piège D17. | Facultatif : 1000 tirages au lieu de 200 (le premier rapport chiffrait 5 points de puissance perdus à 200). Contournement par le fichier des décisions : T105. |

## Défauts nouveaux

### T101 — BLOQUANT — `outils/essais.py:93-100` — Les variantes ne corrigent que la première comparaison
`en_attente` s'arrête à la comparaison précédente. Après un banc de 200 variantes, la première liste présentée porte `variantes = 200`, les suivantes `variantes = 1`. Il suffit de présenter un mauvais candidat, puis le meilleur. Présenter honnêtement les meilleurs l'un après l'autre suffit aussi.

t05, bruit pur, 400 journées, 300 étapes par ligne (au plus 5 % annoncés pour ce test) :

| Variantes du banc | 5 meilleurs présentés dans l'ordre | un mauvais, puis le meilleur |
|---|---|---|
| 20 | 3,7 % | 15,0 % |
| 200 | 39,0 % | 71,0 % |
| 1000 | 96,0 % | 99,3 % |

Avec les vraies tables et `comparer()` : second présenté → « candidat », score 0,35 contre −1,73, rang 2, variantes 1, p = 0,0018, seuil 0,0083.
**Correction** : `variantes` = toutes les variantes inscrites dans l'étape depuis le dernier champion couronné (ou depuis le début de l'étape), sans remise à zéro. Piège : un banc, un mauvais candidat, puis le meilleur.

### T102 — BLOQUANT — `outils/comparer.py:121-124` — Le départage reste un cliquet
Chaque départage demande un écart ≥ 0 : seuls les tirages chanceux passent, et le score affiché monte. La référence empêche de descendre, pas de monter. Avec le vrai `comparer()` et de vraies tables (t11, 4 chaînes seulement, 40 tours, ajouts de taille 0,2 sans aucun gain) : 8,25 départages par chaîne, score moyen −1,11 → +1,27 pb/j, score final > 0 dans 4 chaînes sur 4 (1 sur 4 au départ). t06 donne la même chose sur 25 chaînes par ligne.
**Correction** : après un départage, le score officiel du champion reste celui de la référence (porte, tableau de bord et `score_avant` compris) ; et limiter ou confirmer les départages sur des journées non utilisées. Piège : 40 tours de bruit avec des gagnants en plus.

### T103 — IMPORTANT — `outils/score.py:113-117` — Période trouée acceptée sous forme de paires
Le contrôle « liste trouée » ne vise que les listes de journées. Une liste de paires (`--periodes`) peut sauter les mauvaises journées. t10, 200 stratégies sans avantage : score > 0 dans 6 % des cas avec la période pleine, 58 % quand environ 10 % des pires journées sont retirées par des périodes trouées. De plus, des ordres qui tombent dans un trou sont comptés sans message, alors que l'en-tête annonce un refus. L'étape 10 n'est pas touchée (période annoncée unique).
**Correction** : refuser tout jour ouvrable manquant entre la première et la dernière journée, quelle que soit la forme ; refuser tout ordre hors des paires. Piège : A27 avec des paires.

### T104 — IMPORTANT — `outils/interdits.py:127-141` — Rejet à tort : miser plus quand on est plus sûr
La variation est mesurée par rapport au trade précédent. Si les gros trades gagnent plus souvent, un gain vient plus souvent d'un gros trade, donc la taille « baisse » après un gain et « monte » après une perte, sans aucun lien avec la perte. t04, tirages indépendants, gros à 65 %, petits à 50 % de réussite : rejet 38/40 (2000 trades, taille × 3), 40/40 (5000 et 10 000 trades) ; taille × 2 : 27 à 36 sur 40. C'est la taille réglée sur la confiance de l'IA, normale à l'étape 7.
**Correction essayée** (t10) : exiger la hausse sur la variation ET sur la taille elle-même. Rejets à tort 38/40 → 0/40 ; 0/40 aussi avec deux régimes persistants ; hausse × 1,5 après perte vue 40/40 ; montée lente × 1,15 vue 40/40. Piège : deux tailles, tirages indépendants → OK.

### T105 — IMPORTANT — `outils/temoin.py:93-100`, `outils/porte.py`, `outils/verdict_final.py` (ligne 2) — Les décisions données au témoin ne sont pas liées à la stratégie
Seules la présence des ordres et leur taille sont vérifiées. t08, stratégie sans talent (p = 0,96, ne bat pas le hasard) : avec deux décisions fantômes perdantes par ordre → « bat le hasard », p = 0,005 (1320 trades par témoin contre 660) ; avec un objectif déclaré de 1 point au lieu de 60 → p = 0,005 aussi. Le rejeu au tick vérifie les décisions, mais la porte ne compare pas son `sha256_decisions` à celui du témoin ; l'étape 10 ne vérifie rien.
**Correction** : le témoin refait la liste d'ordres à partir des décisions et la compare à la table (`rejouer_ticks.meme_liste`) ; la porte exige la même empreinte de décisions. Pièges : décisions fantômes ; faux objectif.

### T106 — IMPORTANT — `outils/score.py` (`calculer`), `outils/boucle.py:210-213`, `outils/comparer.py:86-103` — Des essais ne sont pas comptés
Voir S04 : `score.calculer()` appelé depuis un script, tours ratés sans `--candidat`, candidats rejetés, comparaisons trop courtes. Le compte peut rester à 0 après des dizaines d'essais, contre §6 (« ratés compris ») et D040.
**Correction** : tout tour fermé compte au moins pour 1 ; `comparer` inscrit l'essai avant tout retour ; `calculer` inscrit un essai hors témoin et hors porte, ou bien la porte exige un journal de banc pour chaque tour.

### T107 — IMPORTANT — `outils/verdict_final.py` (`frais_durs`) — La ligne 4 croit la colonne du spread
Voir S05 : prix identiques et colonne multipliée par 1,5 → VALIDÉ. `pas_mieux` accepte l'égalité.
**Correction** : vérifier sur les ordres communs que le rendement baisse d'environ le surcoût de spread annoncé. Refuser aussi un voisin dont l'empreinte est celle du champion.

### T108 — IMPORTANT — `outils/boucle.py:172-178` (`_periode`), `outils/comparer.py` — Champion comparé sur une période où il n'a jamais été testé
Une période donnée à la commande remplace celle du champion sans contrôle ; les journées ajoutées valent 0 pour lui. t10 : la MÊME stratégie (win rate 60 %, 100 journées), testée 100 journées de plus, est déclarée meilleure 40 fois sur 40. t02 : `boucle.py` ferme bien le tour « AMÉLIORÉ » avec une période élargie (candidat meilleur sur la partie ajoutée).
**Correction** : refuser une période différente de celle du champion ; pour l'élargir, rejouer d'abord le champion. Piège : même stratégie, période plus longue.

### T109 — MINEUR — `outils/score.py:192` — Trades découpés bout à bout
`e >= fin_avant` compte comme deux trades une sortie et une entrée à la même seconde. Le moteur ne produit jamais ce cas (piège C13), donc seule une table fabriquée est visée ; le rejeu au tick la refuserait à partir de l'étape 4.
**Correction** : fusionner quand `e <= fin_avant` pour un même sens.

### T110 — IMPORTANT — `outils/stabilite.py` (`main`, `juger`), `outils/porte.py` (ligne 4) — Gains sans lien avec le champion
t07 : avec un champion perdant (score −9,85) passé par `--champion` et une entrée fabriquée, la commande répond STABLE et note la bonne empreinte du champion ; la porte ne vérifie que cette empreinte. Le contrôle ne se durcit pas non plus quand les regards se répètent.
**Correction** : recevoir les tables d'ordres (recherche, contrôle, voisins), calculer les gains avec `score.calculer`, vérifier les dates de zone ; appliquer Šidák selon les regards déjà faits. Pièges : liste mélangée ; contrôle copié de la recherche.

### T111 — MINEUR — `outils/stabilite.py:98-126, 183-188` — Réglages qui échappent aux voisins
t07 : réglage nul testé à ±1e-12 → accepté ; valeur écrite en texte (`"tp": "12"`) → ignorée ; `_constantes: ["tp", "sl"]` → aucun réglage ; borne « haute » déclarée à tort → un seul côté suffit.
**Correction** : écart minimal absolu pour un réglage nul ; refuser les nombres en texte ; limiter `_constantes` à une liste fermée (graine, version) ; exiger une raison pour chaque borne.

### T112 — MINEUR — `outils/verdict_final.py` (`main`) — Le code de sortie est toujours 0
t09 : bot perdant → « VERDICT : NON VALIDÉ », code 0. D046 annonce 1. Un script qui lit le code de sortie croirait l'épreuve réussie.
**Correction** : `return 0 if res["verdict"] == VALIDE else 1`. Piège sur le code de sortie.

### T113 — IMPORTANT — `outils/interdits.py:102-141` — Martingales cachées
Seul le dernier trade clôturé est regardé. t04 : la martingale franche (× 2, plafond 16) est rejetée, mais quatre variantes passent (verdict OK) : retardée d'un trade ; avec un trade minuscule intercalé ; deux martingales entrelacées ; taille doublée après une journée perdante. Sur 300 stratégies sans avantage, le score > 0 passe de 2,3 % (taille fixe) à 7 % (martingale retardée).
**Correction** : ignorer les trades de poussière, et comparer aussi la taille au résultat cumulé des derniers trades et de la veille (avec la règle double de T104). Quatre pièges.

### T114 — IMPORTANT — `outils/stats.py` (`N_TIRAGES_MAX`, `comparaison_appariee`) — Au-delà d'un certain rang, aucun progrès ne peut être accepté
La valeur p du bootstrap ne descend pas sous 1/2 000 001. t11 : avec 1000 variantes par présentation, plus rien ne passe dès le rang 10 ; avec 200, rang 22 ; avec 24, rang 65 ; avec 40 384 (la taille du banc de l'étape 2), dès le rang 2. Un écart énorme (Sharpe journalier de 10, p de Student 5e-80) est refusé. Le résultat le dit (`hors_de_portee`), mais la décision reste « champion » et la ligne « Plateau » de la porte s'ouvre alors toute seule. La correction de T101 rendra ce cas plus fréquent : traiter les deux ensemble.
**Correction** : quand le seuil est hors de portée du bootstrap, décider avec une valeur p calculable (Student par blocs, ou queue ajustée), et ne pas compter un tour hors de portée dans le plateau.

## Questions (i) à (iii)

- **(i) §3** : suivi pour la formule (A1), le capital réinvesti, le bas de l'intervalle, le gagnant net de frais, les ordres découpés qui se chevauchent, la perte ouverte, les jours sans trade et la part de journées gagnantes. Écarts : colonne de frais absente (S01), périodes trouées (T103).
- **(ii) Nouvelles façons de gonfler** : périodes trouées (T103), période élargie (T108), départages en chaîne (T102), martingales cachées (T113), découpe bout à bout (T109). Essayé sans succès : relier les trades par un ordre minuscule (rejeté comme moyenne à la baisse), groupes à cheval, taille au-dessus du levier.
- **(iii) Rejet à tort** : oui pour une taille réglée sur la confiance (T104) et pour les progrès à un rang élevé (T114). La règle de comparaison est aussi sévère pour les petits progrès : un vrai +3 pb/j est accepté 89 % au rang 1, 65 % au rang 5, 51 % au rang 10, 35 % au rang 20 (t06, 80 essais par case). Stops serrés : non refait, couvert par D3 et D4.

## Vérifié et trouvé correct

- Toutes les valeurs absentes ou absurdes testées dans les colonnes présentes sont rejetées ; compte ruiné et levier dépassé aussi.
- Seuils k × (k + 1) et Šidák : le taux annoncé est tenu quand le nombre de variantes est juste (t06 : 4 à 8 % ; t05 : 3,7 % avec 20 variantes).
- Verdict final : bot mince refusé (lignes 3 et 4), témoins absents, origine autre que MT5, copie simple comme frais durs : tous refusés.
- 25 décembre : un trade ce jour-là rendrait la comparaison « indéterminée », mais aucun des 5 indices essayés n'a de journée ce jour-là ni le 1er janvier (2023 et 2024).

## Limites

- t06 utilise moins de tirages bootstrap (2 000, plafond 20 000 à 40 000) : les acceptations aux rangs élevés y sont sous-estimées ; le chiffre du rang 50 est un effet de ce plafond et n'est pas utilisé.
- t11 : 4 chaînes seulement (arrêt au temps prévu) ; t08 : 24 marchés, un seul type de marché.
- Les pièges B et D n'ont pas été relancés ; ils sont cités d'après le code.
- Non prouvé : l'exposition est rapportée au capital du début de journée ; après une perte dans la journée, le levier réel pourrait dépasser 20. Lu dans le code, pas essayé.
