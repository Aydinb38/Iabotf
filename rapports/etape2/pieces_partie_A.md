# Étape 2, banc : partie B1 (pièces de la porte, première moitié)

Aucun chiffre de ce rapport ne sert à choisir un indice ni une idée : tout vient d'un marché fabriqué ou du protocole « essai »
(mise au point), dans un bac à sable. Aucun banc « long » ou « court » n'a été lancé, rien n'a été inscrit au compteur, la zone de
contrôle et la zone scellée n'ont pas été lues, aucun juge n'a été modifié.

## Ce qui a changé

| Point | Où |
|---|---|
| 1. Levier par indice (D065) | `calculs.levier_de`, `calculs.retenir`, `etape2.officiel`, `labo/mesures/capital.py` |
| 2. Spread trop large | `calculs.spread_permis`, `labo/banc/spreads_admis.py` ; `spread_trop_large` dans le rapport du banc ; `spread_median_pb` dans `_score.json` |
| 3. Colonne `silence` | `etape2.table_officielle`, `labo/mesures/stop_cache.py` |
| 4. Recette du champion | `labo/banc/recettes.py` |
| 5. Générateur | `labo/banc/generateur.py`, modules dans `labo/banc/champions/` |
| 6. Trousse des pièces | `labo/banc/pieces.py` |
| 7. Deux autres familles | `variantes/ia_filtre_regles.json`, `variantes/ia_choix_du_trade.json` |
| 8. Durée et mémoire | commande `duree` de `labo/banc/etape2.py` |

**1. Levier.** Plus aucun plafond écrit dans le banc : il vient de `score.levier_de_taille` (9,75 pour HK50, SPN35 et les autres petits
indices, 19,5 pour les grands), et `score.calculer` reçoit `levier_max` = levier du compte pour cet indice.

**2. Spread.** Une décision dont le spread dépasse `interdits.SPREAD_MAX` n'est ni apprise, ni comptée, ni jouée. Même règle, même
constante, pour tous les indices et dans le générateur. Le rapport de chaque banc donne le nombre et la part des lignes écartées.

**3. Silence.** La liste officielle reçoit les secondes cotées : un ordre surpris par un arrêt imprévu de la source porte sa marque.

**4. Recette.** Pour chaque pli : dates, réglage retenu, seuil, modèle en texte, dans
`rapports/etape2/bancs/<variante>/recettes/<SYM>_<protocole>/`, avec l'empreinte SHA-256 de chaque fichier. Le banc relit sa propre
recette et s'arrête si elle ne redonne pas ses décisions. Un modèle retouché est refusé.

**Un seul fil d'apprentissage, c'est mesuré** : avec le même nombre de fils, réapprendre redonne le même fichier octet pour octet ; avec
deux fils au lieu d'un, le modèle est **différent**. `--fils 1` est donc le réglage de base, et le nombre de fils est écrit dans le
rapport du banc et dans la commande de relance.

**5. Générateur.** Il ne lit que le marché donné et la recette. `python3 -m labo.banc.generateur ecrire SYM --variante V --protocole P`
écrit `labo/banc/champions/etape2_<SYM>.py`.

**6. Trousse.** Une commande, une étape par programme :

    python3 -m labo.banc.pieces USTEC --variante V --protocole long
    python3 -m labo.banc.pieces USTEC --variante V --protocole essai --bac-a-sable DOSSIER       (répétition)

Réglages voisins : l'objectif, le stop, la durée, l'exigence du modèle (dans tous les plis à la fois) et le risque, à −10 % et +10 %,
sans réapprendre. Avec `--apprentissage`, aussi ceux du modèle et du choix : le banc entier est alors refait pour chaque voisin.

**7. Les paris des deux familles.**
- `ia_filtre_regles` (120 réglages ; 80 avant la relecture, voir D5) : une règle simple perd surtout parce qu'elle joue aussi les mauvais moments. Si un modèle apprend
  dans quel état du marché cette règle paie ses frais, ne garder que ses meilleurs signaux doit faire passer le gain par trade au-dessus du coût.
- `ia_choix_du_trade` (16 réglages) : le bon objectif et le bon stop changent avec l'agitation et l'heure. Si le bot choisit à chaque
  minute le trade dont le gain attendu est le plus grand pour le risque pris, il doit gagner plus qu'avec un seul couple fixe.

## Les spreads déclarés, indice par indice (protocole « essai »)

Listes officielles des deux variantes de mise au point, et toutes les minutes où le banc a le droit de décider (journées de test).
Plafond du juge pour la médiane d'une liste : 10 pb.

| Indice | Médiane, liste à règles (pb) | Médiane, liste d'IA (pb) | Médiane, minutes permises (pb) | Lignes écartées (spread > plafond) | Coûts × 1,5 : liste refusée | Coûts × 1,5 : mois au-dessus |
|---|---|---|---|---|---|---|
| USTEC | 0,98 | 1,30 | 1,27 | 0 | non | 0 sur 6 |
| US500 | 1,18 | 1,54 | 1,49 | 0 | non | 0 sur 6 |
| US30 | 0,75 | 1,02 | 0,93 | 0 | non | 0 sur 6 |
| DE30 | 1,17 | 1,29 | 1,43 | 0 | non | 0 sur 6 |
| UK100 | 2,00 | 2,17 | 2,40 | 0 | non | 0 sur 6 |
| FR40 | 2,33 | aucun ordre | 2,41 | 0 | non | 0 sur 6 |
| STOXX50 | aucun ordre | 5,11 | 5,65 | 2 (0,001 %) | non | **2 sur 6** |
| AUS200 | aucun ordre | aucun ordre | 2,33 | 0 | pas de liste | 0 sur 6 |
| JP225 | 3,03 | 3,36 | 3,98 | 0 | non | 0 sur 6 |
| HK50 | 2,05 | aucun ordre | 2,38 | 0 | non | 0 sur 6 |
| CHINAH | aucun ordre | 3,19 | 4,10 | 0 | non | 0 sur 3 |
| NETH25 | 1,94 | 1,90 | 1,85 | 0 | non | 0 sur 3 |
| SPN35 | aucun ordre | **7,51** (21 ordres) | 6,96 | **842 (0,74 %)** | **oui** | **2 sur 3** |

- Part des listes refusées à coûts × 1,5 : 1 sur 19 (SPN35). Aucune n'est refusée aux coûts normaux.
- Écarté = part de toutes les lignes lues, apprentissage compris. « Aucun ordre » : aucun réglage n'était positif avant le test.
- Aucun seuil n'a été touché. Une liste par indice et par variante, c'est peu : la colonne « mois » complète.

## La répétition des pièces : USTEC, `essai_ia` (2 189 ordres, perdant)

| Étape | Avec les juges de cette base | Avec les juges réparés par l'équipe « bis » |
|---|---|---|
| Générateur | mêmes décisions et même liste, **au bit près** (45 s) | idem |
| Rejeu au tick | liste reconnue ; « ne tient pas » : score négatif (-57,60 au tick, -58,16 au moteur) | idem |
| Reproductibilité | **identique**, aucun écart (35 s), dans une copie du projet | non refait |
| Témoins au hasard | **panne du juge** : `KeyError : 'iso_b'` | liste reconnue ; ne bat pas le hasard, p = 0,20 (193 s) |
| Causalité | **panne du juge** : même cause | **causal**, mêmes décisions, 60 coupes, 110 essais, 60 changements sur 60 (454 s), sur la semaine du 3 au 8 mai 2020 |
| Stabilité | 10 voisins lus, aucun refusé ; « pas stable » : tous perdent, comme le champion ; pas de liste de contrôle, donc arrêt avant cette zone | idem |

- La colonne de droite vient d'une **copie** du projet, hors du dépôt, avec les fichiers de l'équipe « bis » (état de son travail au
  commit a03c4f3 ou juste avant). Ici, aucun juge n'a été touché. **À refaire après la réunion des deux branches.**
- La causalité sur les six mois entiers a dépassé les 10 minutes permises sous le verrou, deux fois : coupée, **sans réponse**. Seule
  une semaine a été jugée. L'étape « générateur » couvre, elle, les six mois.
- Reproductibilité : `outils/reproduire.py` déplace des fichiers pendant la relance, dont l'historique git. À la porte, rien d'autre
  ne doit travailler dans le projet au même moment.

Le générateur a aussi redonné les décisions et la liste au bit près pour les **26 bancs** du tableau des spreads (13 indices, deux
variantes, dont 7 sans aucun ordre), et pour `ia_choix_du_trade` sur DE30 (1 179 ordres, choix à la moyenne). `ia_filtre_regles` n'a retenu
aucun réglage sur le réel : pour elle, l'égalité n'est montrée que sur marché fabriqué.

## Durée et mémoire (USTEC, un seul fil, machine partagée)

La commande `duree` s'arrête avant les journées de test et ne montre aucun gain.

| Variante | Protocole | Durée | Mémoire au plus haut |
|---|---|---|---|
| `ia_direction` | long | 263 s | 1,69 Go |
| `ia_direction` | court | 66 s | 0,72 Go |
| `ia_filtre_regles` (12 règles, après la relecture) | long | 212 s (167 s avec 8 règles) | 1,12 Go |
| `ia_choix_du_trade` | long | 474 s | 1,87 Go |

- Estimation pour les 13 indices avec `ia_direction` (10 ont le protocole « long », tous le « court ») : **environ 1 heure** l'un après
  l'autre, listes officielles en plus (1 à 2 minutes par indice, estimé). USTEC a servi de mesure pour tous : c'est une supposition.
- Conseil : **un fil par programme** (sinon le modèle change), deux programmes à la fois au plus (environ 4 Go) tant que la machine est partagée.
- `ia_choix_du_trade` sur « long » est près des 10 minutes sous le verrou : le lancer seul.
- Pièces d'un champion « long » (59 mois) : réglages voisins 142 et 229 s pour six mois, donc 25 à 40 minutes ; égalité du générateur
  environ 10 minutes ; témoins et causalité à mesurer. **Tout cela dépasse 10 minutes** : prévoir un créneau.

## Essais

- `python3 -m labo.banc.essais_banc` : **tout est vert** (139 contrôles, 476 s, marché fabriqué, hors verrou).
- `python3 -m labo.banc.essais_banc --reel` : **tout est vert** (187 s) : USTEC, tour, juge, rejeu, générateur exact sur six mois.
- `python3 -m labo.banc.essais_banc --silence-reel STOXX50 2023-05` : **vert** : 149 ordres réels de 7 200 s, 14 marqués, exactement ceux qui
  traversent un arrêt ; acceptés avec la marque, refusés sans.
- Le modèle de `essai_ia` donne 2 189 ordres au lieu de 2 112 dans le rapport de la partie A : les seuils se calculent maintenant sur
  les seules minutes où une décision est permise.

## Limites, et ce que le chef de projet doit voir

1. **Sur cette base, les juges du témoin et de la causalité tombent en panne** (`outils/temoin.py` lit `iso_b`, que
   `rejouer_ticks._blocs` ne donne plus). Réparé dans la branche « bis » : la réunir avant toute porte.
2. Le témoin, le rejeu au tick, la stabilité et la comparaison appellent `score.calculer` **sans** `levier_max` : ils jugent les petits
   indices avec un levier de 20. Le banc, lui, plafonne à 9,75 : ses listes passent, mais ces juges ne verraient pas un dépassement.
3. Sur cette base, le témoin refait la liste sans la colonne `silence` : un champion dont un ordre porte la marque serait refusé.
   La branche « bis » le corrige aussi (13 ordres marqués dans la répétition, liste reconnue).
4. Les **réglages voisins ne sont pas inscrits au compteur** : ils ne servent qu'à juger le champion, jamais à le remplacer. À confirmer.
5. Les trades, les quantiles et les seuils des règles sont dans le fichier de la variante. Le juge n'en voit que les facteurs
   (objectif, stop, durée, exigence) : la fiche le dit, mais c'est un choix à valider.
6. Les voisins de l'apprentissage (`--apprentissage`) n'ont tourné que sur marché fabriqué (relecteur : 30 voisins, aucun invalide) : deux bancs entiers par réglage.
7. ~~La règle `observee` du banc n'a rien changé~~ : c'était **faux** sur JP225 le 28 novembre 2025. La règle est retirée (D1 plus bas).
8. SPN35 est le seul indice que des coûts × 1,5 feraient refuser ; STOXX50 est le suivant.

## Ce qui reste pour la partie B2

- Fiche du champion au format de la porte (`champion.json`), copie des pièces dans `rapports/etape2/` sous les noms que lit `outils/porte.py`.
- Liste de contrôle et ses décisions (zone de contrôle, une seule fois, avec le regard inscrit), puis la stabilité complète.
- Défi (`defi.json`).
- Relancer la répétition avec les juges réunis ; causalité d'un seul tenant sur une période « long » (hors des 10 minutes du verrou).
- Bancs « long » et « court » des quatre familles, dans des tours de boucle.

## Après la relecture

Un relecteur indépendant a trouvé sept défauts. Tous étaient fondés et sont corrigés, chacun avec son essai (`essais_banc.py`).

| Défaut | Correction | Preuve |
|---|---|---|
| **D1** Le banc écartait les décisions dont l'échéance n'était pas dans les données lues ; le générateur, non | La règle est **retirée du banc** (`calculs.eligibles`) : elle lisait l'avenir. Ces trades sont gardés et valorisés à la dernière cotation, par l'échelle comme par le moteur | Voir plus bas |
| **D2** Dates d'apprentissage et de validation absentes de la recette | Elles y sont (`ajust`, `valid`, `test`, fins exclues). Chaque lecture de la recette vérifie un jour d'isolement | 36 bancs (tous indices et protocoles) isolés ; trois recettes fausses refusées |
| **D3** Recette retouchée jouée sans refus | Son empreinte est comparée à celle du rapport du banc (`officiel`, toutes les étapes de la trousse) et écrite dans le module du champion | Seuil divisé par deux : refusé aux trois endroits |
| **D4** « PIÈCES FAITES » malgré un juge en panne | Code 1, étape et raison nommées, aussi dans `pieces.json`, quand un juge refuse l'entrée ou ne reconnaît pas la liste, ou quand le générateur ou la relance ne redonnent pas la liste. Un vrai « non » garde le code 0 et il est nommé | Sur cette base : « EN PANNE : temoin (… 'iso_b') ; causalite (…) », code 1. Avec les juges réunis : « PIÈCES FAITES. Le juge a répondu non : rejeu, temoin », code 0 |
| **D5** Choix des huit règles non expliqué | Chaque règle est dans **ses deux sens** : 12 règles, 120 réglages | Essai sur le fichier |
| **D6** L'en-tête de `duree` promettait trop | Il dit : chaque pli s'arrête avant **son propre** test ; sa validation peut être le test d'un pli précédent ; aucun gain montré | Deux plis fabriqués |
| **D7** Voisins de l'apprentissage appris avec les fils de la commande | Ils prennent les fils du banc jugé | Commande à 2 fils, banc à 1 : les voisins ont 1 fil |

**D1, sur les vraies données** (novembre 2025, règle « toujours acheter », aucun gain regardé) :

| Indice, durée | Banc avant | Banc après | Générateur |
|---|---|---|---|
| JP225, 10 min | non mesuré | 4 596 | 4 596 |
| JP225, 30 min | 1 550 | 1 551 | 1 551 |
| JP225, 2 h | 428 | 431 | 431 |
| SPN35, 30 min | non mesuré | 1 052 | 1 052 |
| SPN35, 2 h | 227 | 227 | 227 |
| DE30, 2 h | non mesuré | 431 | 431 |

- Égalité au bit près partout. Il reste au plus **un** ordre ouvert à la fin, sur JP225 ; le juge des interdits l'accepte.
- Juge de causalité sur JP225 à 2 h, dans une copie réunie avec corr/bis : **causal**, mêmes décisions, 118 coupes, 196 essais, 0 écart, 28 novembre
  compris. Le rejeu au tick et le témoin reconnaissent la liste (mais 20 journées sont trop peu pour un score).
- Ancienne règle remise exprès : le nouvel essai devient rouge.

**La causalité sur une période entière est maintenant vérifiée** : US500, `essai_ia`, six mois, 1 396 ordres, copie réunie. Les six mois
donnent les mêmes décisions (39 s), et les 29 journées tirées par le juge donnent 212 coupes, 361 essais, **0 écart** (251, 293 et 340 s). Ce sont les
fonctions du juge, lancées en quatre morceaux pour tenir sous le verrou. D'un seul tenant : environ 15 minutes ; une période « long » n'a pas été jugée.

**Essais** : `essais_banc` tout est vert (160 contrôles, 464 s) ; `--reel` tout est vert (194 s) ; `--silence-reel STOXX50 2023-05` vert.

**À savoir**
- **D5** : je n'ai pas écrit les huit règles d'origine et je ne peux pas dire pourquoi elles avaient été prises. Les deux sens enlèvent le choix du sens,
  pas celui des six règles : les niveaux de la veille, la compression et le rejet de mèche n'y sont pas. Une des quatre règles ajoutées,
  `moyenne_jour_1_suivre`, est celle que les bancs provisoires retenaient le plus : elle vient de la symétrie, mais il faut le savoir.
- Les bancs faits avant ce changement sont à refaire : l'empreinte du code et le format de la recette ont changé.
- `--fils` de la trousse ne sert plus qu'à l'étape « banc ».
- Les juges du témoin et de la causalité restent en panne sur cette branche seule : réunir corr/bis avant toute porte.
