# Relecture adverse de `conception_labo.md`

Lecture seule. Aucun juge lancé, aucune donnée de marché lue. Les chemins partent de la copie figée du dépôt. « § » = section de la conception.
Les fiches 219 et `outils/tests_pieges.py` n'ont pas été relues ; les juges ont été lus par leur en-tête et par les fonctions citées.

## Avis
Base sérieuse : juges respectés, zones fermées, essais inscrits avant la mesure. Mais elle n'est pas prête à construire. Cinq trous bloquent : le champion hérité de l'étape 2, le niveau B qui accepte presque tout, le plan qui laisse des familles obligatoires de côté, une réserve dont les seuils ne passent plus les portes suivantes, et un motif « trou » qui lit l'avenir.

## Défauts bloquants
- **R1. Aucun bot de règles ne bat le champion hérité : cas non traité.** Le tour 1 reprend le champion de l'étape 2 (§6.2). S'il reste en place, `rapports/etape3/champion.json` doit porter SON générateur, ses modèles, ses voisins (2 à 4 h avec apprentissage), sa liste de contrôle, ses relances (`outils/porte.py`, `_fiche`, `_champion_recalcule`). `occ_pieces.py`, la répétition (§9) et le budget (1,7 à 2,3 h) ne prévoient que le bot `occ_` à cinq réglages.
- **R2. Le niveau B accepte presque tout, bruit compris, et ouvre la pièce de la porte.** Voir le calcul plus bas. `reserve.json` compte A et B dans `occasions_par_jour` ; `_reserve` exige seulement une valeur > 0. La phrase « on ne met rien dedans pour l'ouvrir » (§6.4) est donc fausse en pratique. Rien n'exclut les deux signaux de bruit.
- **R3. Huit familles au plan, treize exigées** (`docs/fiches/etape_03.md`, « Explore au moins »). Avec 120 variantes par tour, 6 par signal et 2 signaux de bruit : 18 signaux-sens, soit 9 hypothèses à deux sens. Huit tours : environ 72 hypothèses. L'état « non essayée, faute de budget » satisfait la condition d'arrêt (1).
- **R4. Une réserve large est impossible à juger ensuite.** Tout seuil mesuré doit être dans la config (décision 4) et `outils/stabilite.py` demande deux voisins par nombre. 50 signaux à 2 seuils : 200 voisins. Au rythme du budget de la conception (0,09 à 0,13 h par voisin) : 18 à 27 h par porte.
- **R5. Le motif `trou` n'existe pas dans `calculs.eligibles` et lirait l'avenir.** `labo/banc/calculs.py` : `t_trou` « lit le futur, il ne sert ni à admettre ni à décider ». La §1, le cache (motif 3) et l'entonnoir en font un filtre d'admission.

## Défauts importants
- **R6. `motif.npy` unique, alors que l'admission dépend de la durée** (300, 900, 3 600 s) : `eligibles(d, duree_s)`, `marche.limites(...)["admis"]`.
- **R7. « Mêmes codes » que le moteur : impossible.** L'échelle rend 0, 1, 2, 4, 7 ; le moteur rend aussi 3, 5, 6 (`labo/etiquettes.py`, `issue`). `outils/verif_moteur.py` regroupe les codes et dit que l'échelle ne connaît pas l'heure limite.
- **R8. Étiquette « neuve : jamais montrée par signal » fausse.** Une liste du pari à un seul signal montre son gain 2021-2025 ; `outils/stabilite.py` le donne par blocs. L'étape 2 a déjà classé des règles sur des plis qui apprennent jusqu'en 2024 (`rapports/etape2/signaux/USTEC_long.json`, champ `dix_meilleures_en_apprentissage`).
- **R9. Plis « courts » incohérents.** Données depuis 2024-03, validation de six mois : le premier pli n'a qu'environ trois mois pour apprendre ; la validation du deuxième (2024-10 à 2025-03) contient trois mois d'amorce, donc « dès le deuxième pli, la validation est neuve » est faux.
- **R10. Aucun recul annoncé par défaut : la montée peut être bloquée pour toujours.** Six mesures suivies ; un seul recul annule la victoire (`outils/boucle.py`), le tour ne compte pas au plateau (`outils/porte.py`, `_recul_non_annonce`) et D119 interdit de l'annoncer ensuite.
- **R11. Une tranche vue bonne devient une hypothèse retestée sur la même amorce** (§5.2). Le choix de la tranche n'est pas compté, et l'interdit 4 de la §7 dit le contraire.
- **R12. Variante retenue non définie.** Le champ `retenue` existe, sa règle non : seuils et sortie d'un signal admis dépendent d'un choix libre parmi 12.
- **R13. Marché fabriqué et signaux de bruit : personne ne les construit.** M1, M2 et M3 en ont besoin ; aucune ne possède le fichier. Un signal « aux journées permutées » ne s'écrit pas dans le langage de la §2.
- **R14. M3 trop grosse** : sept programmes, plan, défi, limite, contrôle, batterie et répétition de la porte. Le même travail pour l'étape 2 est une mission entière (`rapports/etape2/mission_banc_B2b.md`).
- **R15. Saisonnalité pure non jugeable.** `outils/causalite.py` refuse une stratégie qui ne regarde jamais les prix. Une règle sur `min_jour` ou `jour_sem` seule serait donc « jouable » dans la réserve et refusée comme champion.

## Défauts mineurs
- **R16.** « Chaque action dure moins de 20 minutes » : causalité mesurée à 24 min, porte à 2 h.
- **R17.** Seconde ligne d'essais : même empreinte = ligne ignorée si n est plus petit ou égal (`outils/essais.py`, `noter`). L'étape 2 écrit une ligne sans empreinte, n = 1. À écrire. Le budget ne compte pas les Sharpe calculés par le juge pour 120 variantes.
- **R18.** Front puis tranche : une condition déjà vraie à l'ouverture de la tranche ne donne aucune occasion. À trancher par écrit.
- **R19.** `episode` et `poids` dépendent d'une durée non dite parmi trois, et ne doivent pas être donnés au modèle.
- **R20.** Seuil de pause des signaux de bruit : « plus souvent que prévu » n'est pas chiffré.

## Calcul de puissance (R2)
Source : `docs/fiches/00_contexte.md`, amplitude médiane de 5 minutes / spread : 70 (NAS100), 33 (US500). Hypothèse : marche au hasard, amplitude = 1,6 × écart-type, donc u = 19,6 et 9,2 spreads. Objectif = stop : écart-type d'un trade proche du stop. Six variantes corrigées, puissance 80 %, trades indépendants (favorable à la conception), 330 journées.

| Indice, sortie | Trades pour voir 1 spread | Par jour |
|---|---|---|
| NAS100 courte | 16 000 | 49 |
| NAS100 moyenne | 64 000 | 194 |
| US500 courte | 3 600 | 11 |
| US500 moyenne | 14 000 | 43 |

Avec 1 000 occasions, le plus petit effet visible va de 1,9 à 16 spreads. « Refusé » demande un effet visible plus petit qu'un aller-retour : presque jamais atteint. Tout signal sans avantage, dont la borne haute est au-dessus de zéro, finit en B. C'est un ordre de grandeur de séance américaine, pas une mesure.

## Les trois scénarios
- **Aucun signal admis** : la liste du pari est jugée, c'est honnête ; mais la réserve se remplit de B et la pièce s'ouvre (R2), et la fiche du champion hérité n'est faite par personne (R1).
- **Un seul, sur une seule tranche** : la conception continue et le dit. Mais les B gonflent le compte, et la tranche peut venir d'un choix non compté (R11).
- **Cinquante** : le bot de l'étape 3 n'en joue qu'un ou deux (cinq réglages). L'effet d'ensemble n'est jamais mesuré, et les portes suivantes deviennent trop longues (R4).

## Ce qui tient
Périodes jugées, indice à l'ouverture, inscription avant mesure, score au tick non négociable, limite atteinte à 12 tours, 4 familles et 2 indices, 12 variables hors du marché de la causalité, config lue par son nom, dossier `labo/experiences/` : vérifiés dans le code et exacts. Aucun juge n'est à modifier. Disque (22 Mo par mois) et durée des tours : ordres de grandeur refaits, plausibles.
