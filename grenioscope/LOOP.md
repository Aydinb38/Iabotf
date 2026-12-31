# Journal de boucle

Ce projet est construit en boucles : **objectif → action → contrôle → correction**, jusqu'à ce qu'un critère vérifiable
soit atteint. Ce fichier est la mémoire du projet : l'objectif de chaque boucle, son critère d'arrêt, et ce que les
contrôles ont vraiment trouvé, ratés compris.

| Boucle | Objectif | Critère d'arrêt (vérifiable) | État |
|---|---|---|---|
| 1. Cote | Prix de revente de référence, sourcés | `npm run verifier` sans erreur, puis relecture contradictoire sans gros écart | en cours |
| 2. Moteur | Calcul du prix, contrôles, boucle d'analyse | tests verts **et** aucune cassure volontaire non détectée | atteint |
| 3. Interface | Tout faire d'une main, sur un téléphone, debout | parcours complets joués par un navigateur, 360 px à ordinateur, clair et sombre | à faire |
| 4. Essais réels | Reconnaître et chiffrer de vraies photos | objets bien reconnus et prix dans la fourchette attendue sur le banc d'essai | à faire |
| 5. Relecture | Trouver les défauts restants | une passe complète sans nouveau défaut confirmé | à faire |

## Boucle 2 : moteur

1. **Tests écrits avant le code** : 36 cas. Une règle était fausse dès le test : le prix du neuf plafonnait aussi les ventes
   réelles, ce qui aurait bradé un vieux Levi's. Règle corrigée : le neuf ne plafonne que les annonces d'objets courants.
2. **Boucle d'analyse** : 62 tests verts du premier coup, ce qui ne prouve pas grand-chose.
3. **Cassures volontaires** : 41 règles du code cassées une par une ; **10 n'étaient pas détectées** par les tests.
4. **Tests renforcés** : 1 cassure non détectée, puis **0 sur 41**. 68 tests verts.
