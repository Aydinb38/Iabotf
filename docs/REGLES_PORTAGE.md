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

## Le socle des heures, des bougies et des variables (préparation de l'étape 3, décision D117)

Origine : `rapports/etape3/preparation/socle_portable.md` et `socle_portable.json`. Code : `labo/portable/` (chaque partie écrite deux
fois, Python et MQL5). Commande qui refait tout (34 minutes, **1 802 égalités jugées, 0 différence**, vrai MT5 build 6415, chaque
mesure abîmée exprès pour contrôler le juge de l'essai) : `python3 -m labo.portable.essais --verrou <fichier de verrou>`.

Ce que le socle fournit : les heures des 14 indices (calendrier embarqué de 2019 à 2030), les bougies d'une minute reconstruites
tick par tick sur le prix milieu, 43 primitives et une table de 103 variables, lue par l'évaluateur Python et par le générateur MQL5.

Règles à suivre à partir de l'étape 3 :

1. **Toute variable passe par la table** (`labo/portable/variables.py`). Ajouter une variable : une ligne dans `TABLE` ; si la
   primitive est nouvelle, l'écrire dans `primitives.py` et `Primitives.mqh` (mêmes opérations, même ordre), avec son historique dans
   `PRIMITIVES`, ses arguments permis dans `ARGUMENTS` et une contre-épreuve dans `essai_variables.MUTATIONS` ; puis
   `python3 -m labo.portable.generer` ; puis la commande entière, verdict « TOUT TIENT ». Ne jamais modifier `labo/portable/genere/` à la main.
2. **Une fenêtre compte des bougies finies, jamais des minutes.** Une variation à travers un trou de plus de 3 minutes ne compte pas
   dans une volatilité ; il faut au moins la moitié de variations comptées, sinon la valeur manque.
3. **Un prix « à telle heure »** est celui de la dernière bougie connue, vieille d'au plus 10 minutes ; sinon il manque.
4. **Instant de décision** : le premier tick valable d'une nouvelle minute. Si ce tick saute de plus de 0,3 % par rapport au dernier
   tick gardé (vieux de moins de deux minutes), il est suspect : le robot attend le tick suivant. Une variable lit les bougies finies
   et, de la bougie qui s'ouvre, seulement son heure et son ouverture.
5. **Second indice** : seulement ses ticks d'avant la minute ; son dernier tick ne compte pas s'il est encore suspect et qu'aucun tick
   suivant ne l'a jugé. Ses bougies se lisent avec `bougies.du_laboratoire` (relecture des ticks), jamais avec la couche d'une seconde.
6. **Historique avant de décider** : les 14 journées de séance précédentes entières et au moins 2 400 bougies, pour les deux indices
   (en pratique : un mois de ticks au démarrage, et jeter les deux premières bougies). Sinon la valeur est manquante, jamais fausse.
7. **Une valeur qui manque reste manquante** : jamais remplacée par 0 ou −1.
8. **Variables en `float64`** du jeu de données jusqu'au modèle (le banc de l'étape 2 rangeait en `float32` : ne pas le reprendre).
9. **Six ans se calculent par morceaux** ou avec `noms=[...]` (1,7 Go si toutes les colonnes sont gardées, 71 Mo par morceaux).

Ce qui reste risqué, à mesurer sur le compte (étape 10) :

- les ticks du second indice peuvent arriver en retard en direct : les 7 variables `autre*` et `avance*` en dépendent, et elles
  seules (voir D117 : le modèle est aussi jugé sans elles) ;
- les ticks et le spread de la source ne sont pas ceux du courtier : les variables de ticks (`vitesse*`, `rang_ticks60`, `deseq*`,
  `d_moyt_*`) et de spread (`cout_sigma`, `spread_hab3`) prendront d'autres valeurs chez lui ;
- le décalage de l'heure du serveur, en direct et dans le testeur, n'a pas pu être essayé sans compte ;
- un indice coté à trois décimales demande de changer l'échelle du socle (centièmes de point) et de refaire l'essai ;
- les jours fériés hors des États-Unis ne sont pas dans le calendrier ; le CA60 n'a pas de séance principale connue.

## Réseaux de neurones, modèles de séquences et ensembles (préparation de l'étape 4, décision D140)

Origine : `rapports/etape4/preparation/export_reseaux.md` et `export_reseaux.json`. Code : `labo/experiences/export_reseaux/`
(boucles de référence `boucles.py`, jumeaux MQL5 `modele_*.mqh` et `Reseaux.mqh`, exportateur `exportateur.py`). Commande qui refait
tout (2 à 3 heures, vrai MT5 build 6415) : `python3 -m labo.experiences.export_reseaux.essais`. Résultat : **451 égalités jugées,
toutes tenues, 19 contre-épreuves toutes vues** ; code 4 et non 0, parce que la voie ONNX n'a pas pu être mesurée dans MT5.
Un vérificateur indépendant a refait l'égalité avec 152 modèles à lui : 0 différence.

Ce qui est prouvé égal au bit près, et jusqu'à quelle taille :

| Famille | Taille prouvée | Taille conseillée à l'étape 4 | Une prédiction dans MT5 |
|---|---|---|---|
| Réseau à couches (redresseur, redresseur à fuite, tanh, sigmoïde) | 6 × 256, essayé jusqu'à 3 × 1024 | jusqu'à 6 × 256 | 0,2 ms |
| Convolutions à une dimension, avec dilatations | 128 pas × 64 variables, 128 canaux | 64 × 32, 32 à 64 canaux | 0,2 à 1,8 ms |
| GRU | 128 × 64, mémoire 128 | 64 × 32, mémoire 32 à 64 | 0,5 à 1,6 ms |
| LSTM | 128 × 64, mémoire 128 | 64 × 32, mémoire 32 | 1,0 ms |
| Bloc d'attention | 128 × 64, largeur 128, 8 têtes | 64 × 32, largeur 32 | 1,3 ms |
| Ensemble (moyenne, moyenne pondérée, moyenne des probabilités, vote) | 2 LightGBM + réseau + GRU | la somme de ses membres | moins de 0,1 ms en plus |
| ONNX | rien de prouvé | ne pas s'en servir | non mesuré |

Les tailles conseillées viennent du testeur de MT5 : rejouer 500 000 bougies prend environ 8 minutes à 1 ms par prédiction, et plus de
4 heures à 31 ms (le plus gros modèle essayé).

Règles (elles continuent la première liste) :

13. **Réseaux et séquences** : le score vient de la boucle de `boucles.py` au laboratoire et de son jumeau MQL5 écrit par
    `exportateur.py`, jamais de la bibliothèque d'entraînement. Ordre fixe : le biais d'abord, puis les entrées dans l'ordre 0, 1, 2...
    Les poids appris en simple précision sont convertis en `double` une fois pour toutes, puis écrits en toutes lettres.
14. **Normalisation** : centre, échelle et borne appris sur l'entraînement seul et écrits en constantes. `(x-centre)/echelle` (une
    division, jamais une multiplication par l'inverse), puis coupe entre −borne et +borne. Une colonne constante se reconnaît à
    **plus grand = plus petit**, jamais à un écart-type nul (celui d'une colonne de 1,1 vaut 2,2e-16) : son échelle est 1. Même
    traitement si l'échelle est sous un milliardième du centre (constante `NEGLIGEABLE`) : une grandeur très grande qui varie très peu
    doit d'abord être ramenée à une référence. Toujours passer par `apprendre_normalisation` ; le mieux est de retirer une telle colonne.
15. **Valeur manquante à l'entrée d'un réseau** : dans le jeu de données, elle reste manquante (règle 7 du socle). C'est seulement à
    l'entrée du réseau, après normalisation, que `NaN` ou infini devient 0, la valeur centrale ; si l'absence peut informer, ajouter
    une entrée témoin (1 = absente, 0 = présente). Test : `!(v>=-DBL_MAX && v<=DBL_MAX)`. Cette règle remplace, pour les réseaux,
    la fin de la règle 8 ; LightGBM garde son `NaN`.
16. **Valeurs démesurées** : les écarter avant d'apprendre la moyenne et l'écart-type (une seule valeur de 1e300 les rend
    inutilisables ; l'apprentissage refuse alors un résultat infini).
17. **Fenêtre recalculée en entier à chaque bougie**, état de départ à zéro (GRU, LSTM) : aucun état gardé d'une bougie à l'autre.
    **Historique trop court** (moins de T bougies) : aucune décision, aucun remplissage inventé ; `ValueError` au laboratoire,
    `P_Entrees` rend `false` dans MT5, et le robot doit tester ce `false` et attendre.
18. **Ensembles** : les modèles s'additionnent dans un ordre écrit. Vote : on compte les `score >= seuil`.
19. **Pas de matrices de MQL5** (`matrix`, `vector`, `MatMul`) : dans notre installation, un programme qui en contient ne démarre pas.
20. **Pas d'ONNX dans le robot.** Son moteur n'était pas dans notre MT5, donc rien n'est mesuré dans MT5. Mais ONNX calcule en simple
    précision, et hors de MT5 il s'écarte déjà du laboratoire : jusqu'à 0,19 sur le score d'un LightGBM converti ; un seuil posé
    exactement sur un score du laboratoire est franchi environ une fois sur deux ; le même modèle LightGBM donne d'autres scores avec
    deux fils qu'avec un. L'égalité au bit près ne peut donc pas tenir par cette voie.
21. **Avant la livraison** : refaire l'égalité avec le vrai modèle appris et ses vrais seuils (règle 12), et vérifier qu'aucun score
    n'est constant.
22. **Entraînement coupé à un nombre de paquets écrit d'avance**, jamais à une durée : sinon les poids dépendent de la charge de la machine.

Outil d'entraînement : scikit-learn suffit pour les réseaux à couches ; pour les autres familles, JAX pour processeur seul, dans un
environnement à part que `labo/experiences/export_reseaux/installer.sh` refait depuis l'index officiel des paquets Python, toutes
versions figées (325 Mo, jamais dans le dépôt). Même graine, mêmes poids : un modèle peut être refait. La bibliothèque ne sert qu'à
trouver les poids.

Ce qui reste risqué :

- **Le temps d'entraînement**, pas le portage, limitera l'étape 4 : 10 à 30 passes d'un GRU de 64 pas × 32 variables demandent de
  8 minutes à près de 2 heures par période de validation, selon la taille et la charge de la machine (durées mesurées sur une machine
  partagée : elles varient du simple au triple).
- **Les entrées** : un modèle de séquences lit 64 bougies d'un coup ; une seule bougie différente change 64 prédictions de suite.
- **Une seule machine et un seul build de MT5 essayés** ; MT5 s'est bloqué une fois pendant un essai, sans cause trouvée (l'essai a été refait).
- **Portable ne veut pas dire utile** : rien ici ne dit qu'une de ces familles gagne, et le risque de surapprentissage croît avec la taille.
