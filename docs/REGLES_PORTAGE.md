# Règles d'écriture pour tout ce qui finira dans le robot (à relire dès l'étape 3)

Origine : la préparation de l'étape 9, mesurée dans le vrai MetaTrader 5 du laboratoire (build 6415). Rapport complet et chiffres :
`rapports/etape9/preparation/export_modele.md` et `export_modele.json`. Code : `labo/experiences/export_modele/`.
Commande qui refait toutes les mesures (environ 50 minutes, 260 égalités jugées) : `python3 -m labo.experiences.export_modele.essais`.

## Ce qui est prouvé

- Un modèle LightGBM (deux classes ou régression, valeurs manquantes, variables catégorielles, forêt) se porte dans un seul fichier
  MQL5 avec des scores **égaux au bit près** : 8 modèles, 240 000 vecteurs chacun, 0 différence.
- Une régression logistique et un petit réseau de neurones se portent aussi à l'identique, si le laboratoire calcule le score avec sa
  propre boucle (pas avec la bibliothèque).
- Moyenne, écart-type, score z, variation, somme cumulée, plus haut, plus bas, moyenne exponentielle sur fenêtre finie : 0 différence
  quand la même suite d'opérations est écrite des deux côtés.

## Les règles

1. **Décider sur le score brut** (`score >= seuil`), jamais sur la probabilité. Le seuil est écrit en toutes lettres des deux côtés.
2. **Indicateurs en boucles simples** compilées par `njit(error_model="numpy")`, sans `fastmath` ni `parallel=True`, tout en `float64`,
   et la même suite d'opérations recopiée en MQL5. Pas de `numpy.sum`, `mean`, `std`, ni de fenêtres glissantes de pandas dans ce qui
   sera porté. Le diviseur est testé de la même façon des deux côtés.
3. **Chaque fenêtre est recalculée en entier à chaque barre.** Pas de somme glissante entretenue : elle dépend du jour où le calcul a commencé.
4. **Moyenne exponentielle** : même écriture (`e += k*(x-e)`) et même point de départ, obligatoire (recalcul sur 10 fois la fenêtre à
   chaque barre, ou reprise à heure fixe). Aucune longueur de mise en route ne garantit l'égalité.
5. **Exponentielle et logarithme** : seulement les versions portables (`fonctions_portables.py`, `FonctionsPortables.mqh`). Pas de
   `MathExp`, `MathLog`, `MathPow`, `MathTanh`, sinus, cosinus, arctangente. `x*x` au lieu d'une puissance.
6. **Arrondis** : `arrondi_c` ou `MathFloor`. Jamais `round` de Python ou de numpy (les demis ne tombent pas du même côté).
7. **Entiers** : division et reste sur des nombres positifs seulement, diviseur testé (une division entière par zéro arrête le robot).
8. **Valeurs manquantes** : `NaN` tel quel pour LightGBM, jamais d'infini, ni à l'entraînement ni ensuite. Minimum et maximum écrits
   `(a<b) ? a : b` ; test de `NaN` par `x != x`. Refuser les `NaN` avant une régression logistique ou un réseau.
9. **Tout en `double`.** Convertir un `float` en `double` avant toute fonction mathématique.
10. **Catégories** : petits numéros entiers (0, 1, 2...), jamais une date ni un identifiant, pas de catégories pandas.
11. **Modèle exporté en tableaux**, jusqu'à 2 000 arbres de 63 feuilles (2,5 Mo de programme, environ 0,2 ms par prédiction), arbres
    additionnés dans l'ordre du fichier.
12. **Avant la livraison et après chaque mise à jour** (MT5, LightGBM, numba) : refaire l'essai d'égalité avec le vrai modèle et ses
    vrais seuils, exiger 0 différence et 0 avertissement de MetaEditor, et relancer la commande entière.

## Ce qui reste risqué (à traiter aux étapes 3, 9 et 10)

- **Les données d'entrée.** Le modèle est exact, mais un indicateur qui change d'un seul bit au bord d'un seuil change de branche. Les
  prix du courtier, l'heure des barres et l'historique du robot doivent être ceux du laboratoire : le robot reconstruit ses bougies M1
  sur le prix milieu à partir des ticks, comme le laboratoire.
- **Les indicateurs tout faits de MT5** (`iMA`, `iATR`...) n'ont pas pu être essayés : ne pas s'en servir.
- **Une seule machine et un seul build essayés.** Les fonctions portables n'utilisent que des opérations de base, pour éviter ce doute.

## Conséquence pour le laboratoire

À partir de l'étape 3, toute variable et tout signal qui peut finir dans le robot s'écrit dans ce style, avec son jumeau MQL5 essayé au
bit près dans le vrai MT5 (décision D094). Le banc de l'étape 2 ne sert qu'à classer les indices : il reste tel qu'il est.
