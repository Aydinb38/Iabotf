# Mission « silence » — ordres piégés par un arrêt imprévu de la source

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/silence` (branche `corr/silence`).
Essais jetables : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/silence/`.
Lis d'abord `rapports/etape1/corrections/CONSIGNES.md` (règles communes), puis ce fichier.

## Tes fichiers
- `outils/interdits.py` (juge des pratiques interdites) ;
- `labo/moteur.py` : **seulement** la fonction `vers_table` (la simulation ne change pas) ;
- `outils/rejouer_ticks.py` (rejeu au tick : `table_au_tick`, comparaison des listes, rapport) ;
- `outils/score.py` : **seulement** la notice des colonnes (texte), aucun calcul ;
- `labo/mesures/horaire_habituel.py` et son rapport `rapports/etape1/horaire_habituel.json` (à régénérer) ;
- `outils/tests_pieges.py` : familles J et D (C seulement si c'est indispensable) ;
- ton rapport `rapports/etape1/corrections/silence.md`.

`labo/marche.py` reste au chef de projet : lis-le, utilise `marche.traverse_silence` et `marche.limites` tels quels, ne le modifie pas.
Les branches `corr/compteur`, `corr/interdits`, `corr/moteur` et `corr/scelle` sont déjà réunies dans ta base : leurs rapports sont
dans `rapports/etape1/corrections/` (`interdits.md`, `moteur.md`, `compteur.md`, `scelle.md`) — lis `interdits.md` et `moteur.md`.

## Le défaut
`outils/interdits.py` refuse **toute** position gardée d'une séance à l'autre, même une seule (« perte laissée ouverte : N positions
gardées d'une séance à l'autre »). Or le moteur admet un ordre d'après l'horaire **habituel** de la source (`labo/marche.py`,
`limites`), sans lire le futur : quand la source s'arrête plus tôt que d'habitude (panne, clôture avancée non prévue), un ordre honnête
reste piégé et ne sort qu'au premier prix coté après le silence, souvent à la séance suivante. Mesure déjà faite
(`rapports/etape1/horaire_habituel.json`, ordres de 1 800 s) : 0,2159 % des ordres admis sont piégés en moyenne sur 13 indices,
1,221 % sur le pire (STOXX50). Avec des milliers de trades, tout champion honnête serait donc rejeté. Le relecteur du groupe moteur
l'a signalé (« à faire ailleurs » de `moteur.md`).

Le robot réel vit la même chose : si le flux du courtier s'arrête, la position reste ouverte avec son stop chez le courtier et sort
au premier prix disponible. Ce n'est pas une « perte laissée ouverte » : la perte est payée, au vrai prix, et comptée dans le score.

## Ce qui est demandé

1. **Colonne `silence` dans les listes d'ordres.** Booléen : vrai si l'ordre a traversé un silence imprévu de la source (définition
   unique : `marche.traverse_silence(sec, t_entree, t_sortie)`, celle que le rejeu au tick utilise déjà pour son rapport). Elle est écrite
   par `moteur.vers_table` (ajoute le moyen le plus simple de lui donner les secondes cotées du marché ; sans elles, pas de colonne) et par
   `rejouer_ticks.table_au_tick`. Rien ne change dans la simulation ni dans les prix.

2. **Juge des interdits.** Une position gardée d'une séance à l'autre n'est tolérée que si `silence` est vrai pour elle, et si la part de
   ces positions dans la liste reste sous un plafond **mesuré** (point 4). Colonne absente, valeur fausse ou absente : refus, comme
   aujourd'hui. Au-delà du plafond : refus avec une raison claire (l'horaire habituel n'est pas fiable pour cet indice, ou la stratégie
   vise les arrêts). Vérifie aussi, par l'exécution, qu'aucune **autre** règle du juge n'accuse à tort une liste honnête du vrai moteur
   qui contient de tels ordres (sortie loin au-delà du stop après le silence, motif `stop_gap`, perte plus grosse que prévu, etc.) ;
   si c'est le cas, corrige avec le même principe : tolérance réservée aux ordres marqués, part bornée par la mesure. La perte de ces
   ordres reste comptée entièrement par le score : ne touche à aucun calcul de `outils/score.py`.

3. **Rejeu au tick.** `silence` fait partie des colonnes comparées entre la liste du champion et la liste rejouée : une liste dont les
   marques sont fausses (ordre marqué qui n'a traversé aucun silence, ordre non marqué qui en a traversé un) est refusée avec une raison
   qui le dit. Le champ `silences_imprevus_traverses` du rapport reste.

4. **Mesure, et rapport périmé (remarque V8 du contre-vérificateur du moteur).** Complète `labo/mesures/horaire_habituel.py` pour qu'il
   donne aussi, avec le réglage en vigueur (`labo/config/moteur.json`, clé `habitudes`), par indice et par durée d'ordre : la part des
   ordres admis qui traversent un silence imprévu, et la part de ceux qui sortent à une autre séance que celle de leur entrée. Relance la
   mesure entière avec la configuration actuelle (le champ `reglage_en_vigueur` du rapport est périmé : il doit redevenir égal à la
   configuration, qui est bien le réglage choisi). Elle durait 28 minutes pour 13 indices : lance-la indice par indice derrière le
   verrou (moins de 10 minutes sous le verrou à chaque fois), en gardant les résultats partiels. Le plafond du point 2 vient de cette
   mesure (un peu au-dessus du pire indice à la plus longue durée mesurée) ; écris le calcul dans ton rapport. Ne change pas le réglage
   `habitudes`.

5. **Notice du score** (`outils/score.py`, texte seulement) : `sl_final`, `motif` et `cout_spread_frac` sont obligatoires (le juge des
   interdits rejette sans eux) ; `tp` est facultative mais évite des accusations à tort quand la stratégie a plusieurs genres de trades ;
   `silence` est facultative et ne se remplit que par les moteurs.

6. **Pièges** (chacun appelle les vrais juges et RATE sur le code d'avant) :
   - J : une liste du vrai moteur avec des ordres piégés par un silence (fabrique un silence en retirant des cotations d'un vrai mois,
     comme le piège D28) n'est pas accusée ; la même liste sans la colonne, ou avec la colonne à faux, est refusée ; une liste où trop
     de positions marquées passent d'une séance à l'autre est refusée ; une position gardée d'une séance à l'autre et non marquée,
     au milieu de marques honnêtes, est refusée ;
   - D : le rejeu au tick refuse une liste aux marques falsifiées (dans les deux sens) et reconnaît la liste honnête.

## Limites à respecter
- N'affaiblis rien d'autre : tous les pièges J (20), D (42) et A doivent rester attrapés (`python3 outils/tests_pieges.py J A` hors
  verrou ; `D` derrière le verrou, en arrière-plan).
- Les fichiers `outils/temoin.py`, `outils/stabilite.py`, `outils/causalite.py`, `outils/reproduire.py` sont en cours de correction
  ailleurs : n'y touche pas ; s'ils doivent changer, écris-le dans « à faire ailleurs ».
- `outils/porte.py` sera corrigé après : écris dans « à faire ailleurs » ce que la porte doit recouper (par exemple le nombre d'ordres
  marqués de la liste contre `silences_imprevus_traverses` du rapport de rejeu).
