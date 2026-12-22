# Mission « banc de l'étape 2 » (partie A) — accorder le banc commun aux juges corrigés

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/etape2` (branche `etape2/banc`).
Essais jetables : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/etape2/`.
Ce travail est du **code de recherche** (dossiers libres `labo/banc/`, `labo/mesures/`, `labo/experiences/`), pas un juge.
Tu ne modifies **aucun juge** (`outils/*.py`, `labo/*.py`, `labo/donnees/`, `labo/config/`) : si un juge te gêne, écris-le dans ton
rapport, rubrique « à voir par le chef de projet », et contourne proprement dans le banc.

## À lire d'abord
1. `docs/REGLES.md` (règles du projet, surtout §3 score, §5 machine à boucles, §6 règles de vérité) et `docs/fiches/etape_02.md`.
2. `rapports/etape1/corrections/CONSIGNES.md` : seules valent pour toi les rubriques « Interdits » et le style (français simple).
3. Les « changements d'interface » des rapports `rapports/etape1/corrections/{compteur,boucles,interdits,scelle,moteur}.md`
   (et `pieces.md`, `silence.md` s'ils sont là) : le banc doit suivre les juges tels qu'ils sont maintenant.
4. Le banc existant : `labo/banc/etape2.py` (commandes `mesures`, `banc`, `officiel`, `classement`), `labo/banc/calculs.py`,
   `labo/banc/jeu.py` (jeu de données v3), `labo/banc/modele.py`, `labo/banc/signaux.py`, `labo/banc/indicateurs.py`,
   `labo/banc/variantes/*.json`, et les décisions D054 à D057 de `docs/DECISIONS.md`.

## Ce que demande la fiche de l'étape 2 (rappel)
Tester tous les indices de Fusion à chaque heure où ils sont ouverts ; comparer pour chacun : coût réel heure par heure, mouvement
exploitable, nombre d'occasions de scalping par jour, résultat d'un même banc d'essai de signaux et d'un même modèle d'IA simple,
stabilité selon les périodes, compatibilité avec le capital (2 000 USD) ; les classer selon le score du §3 ; garder le deuxième
comme challenger. CA60 n'a aucune source publique de ticks : il reste « sans données » (constaté par
`rapports/etape1/qualite_donnees.json`).

## Travail demandé

1. **Liste d'ordres officielle** (`etape2.table_officielle`, `officiel`) :
   - tailles fixées par `score.plafonner_tailles` (19,5 fois le capital restant du jour) ; ces tailles sont reportées dans le
     fichier des décisions (c'est lui que relisent le rejeu au tick et le témoin au hasard) ; un ordre de taille 0 est retiré ;
   - colonnes exigées par les juges présentes et justes (`frais_frac`, `sl_initial`, `sl_final`, `tp`, `motif`,
     `cout_spread_frac`, `ouvert_fin`, `groupe`) : garde celles de `moteur.vers_table` ; si `vers_table` accepte les secondes
     cotées du marché pour écrire la colonne `silence` (travail en cours ailleurs), donne-les-lui, sinon n'invente rien ;
   - la fin de lecture d'un mois suit la règle du rejeu au tick (`rejouer_ticks.JOURS_DE_SUITE`, suite doublée tant qu'un ordre
     reste ouvert, jamais au-delà de la zone de recherche) ;
   - vérifie par l'exécution (protocole « essai », un indice) que `score.calculer` rend un verdict « OK » sans raison de refus
     pour une liste honnête du banc, et dis sinon quelle règle la refuse.
2. **Niveau prudent** : `labo/banc/calculs.py` ne garde aucun niveau en dur ; il suit `stats.niveau_prudent` / `stats.borne_basse`
   (1 % sous 500 journées, 2,5 % au-dessus, pas de score sous 100 journées).
3. **Gardien des zones** : le banc ne lit jamais la zone de contrôle ni la zone scellée ; `jeu.charger` et `marche.charger` sont
   appelés avec des dates de la zone de recherche seulement (fin 2025-12-01 exclue). Ajoute un contrôle qui refuse d'avance.
4. **Compteur des essais et tours** : écris `labo/banc/tour_etape2.py`. Une commande = un tour de la machine à boucles :
   `ouvrir` (famille d'approche, pari écrit AVANT la mesure, lu dans un fichier ou une option) → banc de la variante sur les indices
   et protocoles demandés → inscription de **tous** les réglages essayés (`essais.noter`, ratés compris : chaque réglage de la
   grille de sélection, chaque indice, compte) → liste officielle du meilleur indice → comparaison avec le champion par le juge
   (`comparer.comparer`, mêmes journées que le champion) → `fermer` avec le verdict du juge (« POINT DE DÉPART » pour la première
   liste de l'étape, puis « AMÉLIORÉ », « RIEN DE MIEUX », « BLOQUÉ » ou « PANNE ») → `rapports/etape2/tours/<id>.json`.
   Lis `outils/boucle.py`, `outils/essais.py` et `outils/comparer.py` pour les appels exacts ; n'écris rien à leur place.
   Pendant la mise au point, **n'écris jamais dans les vrais journaux** (`rapports/boucles/`, `rapports/essais/`,
   `rapports/scelle/`) : utilise un bac à sable (voir `bac_a_sable` dans `outils/tests_pieges.py`) ; à la fin, `git status` ne doit
   montrer aucun changement dans ces dossiers.
5. **Compatibilité avec le capital** : ajoute à la commande `mesures` (ou dans `labo/mesures/capital.py`) et au classement, pour
   chaque indice, avec `labo/config/indices_fusion.json` (taille du contrat, devise) et `labo/banc/change_indicatif.json` :
   valeur en USD d'un lot et du plus petit ordre possible pour deux hypothèses de lot minimal (0,01 et 0,1 — la vraie valeur sera
   lue sur le compte par `outils/mt5/MesureCompte.mq5`) ; levier que représente ce plus petit ordre pour 2 000 USD (plafond 1:20
   en Europe) ; perte en % du capital quand le stop typique du banc est touché avec ce plus petit ordre ; finesse du réglage de la
   taille (pas du lot rapporté à la taille visée). Verdict par indice et par hypothèse : compatible / compatible avec réserve /
   incompatible, avec la raison chiffrée. Un indice incompatible dans les deux hypothèses ne peut pas être premier.
6. **Classement** : `classement` range les indices par le score officiel du §3 (borne prudente, jours sans trade comptés), dit
   sur quelle période commune chaque comparaison est faite (protocole « long » pour les dix indices à historique complet,
   « court » pour les treize), donne pour chacun le coût réel heure par heure, le mouvement exploitable, le nombre d'occasions par
   jour, le résultat des signaux et celui du modèle simple, la stabilité par année, la compatibilité avec le capital, et nomme le
   premier et le challenger. Un indice à historique court ne peut devancer un indice à historique long que sur la période commune.
7. **Essais** : un script `labo/banc/essais_banc.py` (tests rapides, sans données réelles : petit marché fabriqué ou jeu réduit)
   qui vérifie les points 1 à 6, plus une passe réelle du protocole « essai » sur un indice (USTEC), derrière le verrou.
8. **Rapport** `rapports/etape2/banc_partie_A.md` : ce qui a changé, résultats des essais, ce qui reste pour la partie B
   (manifeste du champion `rapports/etape2/champion.json`, pièces de la porte 2 : témoin, causalité, rejeu au tick, stabilité,
   reproductibilité, défi — après la correction des portes), et « à voir par le chef de projet ».

## Limites
- Le jeu de données v3 (`donnees/jeux/v3/`) est en cours de construction dans le dépôt principal (lien dans ton espace) : les
  mois arrivent peu à peu, USTEC d'abord. Ne le reconstruis pas, n'écris rien dans `donnees/`.
- Ne lance pas les bancs complets (treize indices, cinq ans) : le chef de projet les lancera quand les juges seront gelés.
  Limite-toi au protocole « essai » et à un indice ; au plus trois mois d'un indice chargés d'un bloc.
- N'utilise aucun souvenir de l'histoire des marchés pour régler quoi que ce soit ; aucun réglage choisi « au jugé ».
- Aucun nom de modèle d'IA dans les fichiers. Enregistre souvent (commits sur ta branche, jamais de `git push`).
