# Étape 2, banc : partie B1 (pièces de la porte, première moitié)

Aucun chiffre de ce rapport ne sert à choisir un indice ni une idée : tout vient d'un marché fabriqué ou du protocole « essai »
(mise au point), dans un bac à sable. Aucun banc « long » ou « court » n'a été lancé, rien n'a été inscrit au compteur, la zone de
contrôle et la zone scellée n'ont pas été lues, aucun juge n'a été modifié.

## Ce qui a changé

| Point | Où |
|---|---|
| 1. Levier par indice (D065) | `calculs.levier_de`, `calculs.retenir`, `etape2.officiel`, `labo/mesures/capital.py` |
| 2. Spread trop large | `calculs.spread_permis` ; `spread_trop_large` dans le rapport du banc ; `spread_median_pb` dans `_score.json` |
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
- `ia_filtre_regles` (80 réglages) : une règle simple perd surtout parce qu'elle joue aussi les mauvais moments. Si un modèle apprend
  dans quel état du marché cette règle paie ses frais, ne garder que ses meilleurs signaux doit faire passer le gain par trade au-dessus du coût.
- `ia_choix_du_trade` (16 réglages) : le bon objectif et le bon stop changent avec l'agitation et l'heure. Si le bot choisit à chaque
  minute le trade dont le gain attendu est le plus grand pour le risque pris, il doit gagner plus qu'avec un seul couple fixe.

