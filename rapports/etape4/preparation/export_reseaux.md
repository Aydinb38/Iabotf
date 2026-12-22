# Porter des réseaux de neurones et des modèles de séquences dans un seul fichier MQL5, à l'identique

Mission : `mission_export_reseaux.md`. Code : `labo/experiences/export_reseaux/`. Résultats complets : `export_reseaux.json`.
Tout a été exécuté dans le vrai MetaTrader 5 du laboratoire (build 6415, sous Wine, sans compte ni réseau), sur des nombres tirés au sort avec
des graines écrites. Aucune donnée de marché, aucun gain, aucun trade.

Commande qui refait tout : `python3 -m labo.experiences.export_reseaux.essais` (2 à 3 heures sur la machine partagée, hors attente du verrou).
« Au bit près » : les 64 bits du nombre sont les mêmes. « Labo » : la boucle Python compilée par numba. Le mot « bougie » désigne une minute.

## 7. Conclusion pour l'étape 4

**Toutes les familles essayées, sauf ONNX, se portent à l'identique : zéro score différent.** 451 égalités jugées, toutes tenues. 19 contre-épreuves
(un défaut mis exprès) : toutes vues.

| Famille | Taille prouvée | Taille conseillée pour l'étape 4 | Prédiction dans MT5 à cette taille | Une passe d'entraînement ici (2 fils) |
|---|---|---|---|---|
| Réseau à couches | 6 × 256, et jusqu'à 3 × 1024 | jusqu'à 6 × 256 | 0,2 ms | 2 à 28 s (2 millions de lignes × 60) |
| Convolutions (avec dilatations) | 128 pas × 64 variables, 128 canaux | 64 pas × 32 variables, 32 à 64 canaux | 0,2 à 1,8 ms | 58 à 355 s (500 000 séquences) |
| GRU | 128 × 64, mémoire 128 | 64 × 32, mémoire 32 à 64 | 0,5 à 1,6 ms | 47 à 232 s |
| LSTM | 128 × 64, mémoire 128 | 64 × 32, mémoire 32 | 1,0 ms | 68 à 90 s |
| Bloc d'attention | 128 × 64, largeur 128, 8 têtes | 64 × 32, largeur 32 | 1,3 ms | 121 à 282 s |
| Ensemble (moyenne, moyenne pondérée, vote) | 2 LightGBM + réseau + GRU | la somme des durées de ses membres | moins de 0,1 ms dans l’essai | - |
| ONNX | **rien de prouvé** | ne pas s'en servir | non mesuré | - |

- **Les durées ne gênent pas le robot.** Une décision par bougie : même le plus gros modèle essayé (31 ms) passe largement. La vraie limite est ailleurs :
  rejouer 500 000 bougies dans le testeur de MT5 prend environ 8 minutes à 1 ms par prédiction, et 4 h 20 à 31 ms. C'est la raison des tailles conseillées.
- **Outil d'entraînement : JAX** (325 Mo, processeur seul), dans un environnement à part, pour toutes les familles de réseaux. scikit-learn suffit pour les
  réseaux à couches. Compter 10 à 30 passes par modèle, fois le nombre de périodes de validation : un GRU 64 × 32 demande donc de 8 minutes à
  près de 2 heures par période, selon sa taille et la charge de la machine. C'est l'entraînement, pas le portage, qui limitera l'étape 4.
- **Qui décide.** Toujours la boucle portable, au laboratoire comme dans le robot. La bibliothèque ne sert qu'à trouver les poids.

Règles à ajouter à `docs/REGLES_PORTAGE.md` (proposition, le fichier n'a pas été touché) :

13. **Réseaux et séquences** : le score vient de `boucles.py` (labo) et de son jumeau MQL5 écrit par `exportateur.py`. Ordre fixe : biais d'abord, puis les
    entrées dans l'ordre 0, 1, 2... Poids appris en simple précision, convertis en `double` une fois pour toutes, puis écrits en toutes lettres.
14. **Normalisation** : centre, échelle et borne appris sur l'entraînement seul et écrits en constantes. `(x-centre)/echelle` (une division, jamais une
    multiplication par l'inverse), puis coupe entre −borne et +borne. Colonne constante : échelle 1, et on la reconnaît à **plus grand = plus petit**, jamais à un
    écart-type nul (celui d'une colonne de 1,1 vaut 2,2e-16). Même traitement si l'échelle est sous un milliardième du centre : ce n'est que du bruit
    d'arrondi. Toujours passer par `apprendre_normalisation` ; l'exportateur refuse une échelle négligeable. Le mieux est de retirer une telle colonne.
15. **Valeur manquante pour un réseau** : `NaN` ou infini devient 0 après normalisation (la valeur centrale). Si l'absence peut porter une information, ajouter
    une entrée témoin (1 = absente, 0 = présente). Test : `!(v>=-DBL_MAX && v<=DBL_MAX)`. Cette règle précise la fin de la règle 8.
16. **Valeurs démesurées** : les écarter **avant** d'apprendre la moyenne et l'écart-type ; une seule valeur de 1e300 rend la moyenne ou l'écart-type inutilisable
    (l'apprentissage refuse alors).
17. **Fenêtre recalculée en entier** à chaque bougie, état de départ à zéro (GRU, LSTM). Aucun état gardé d'une bougie à l'autre.
    **Historique trop court** (moins de T bougies) : aucune décision, aucun remplissage inventé. Des deux côtés le calcul refuse : `ValueError` au laboratoire,
    `P_Entrees` rend `false` dans MT5. Le robot doit tester ce `false` et attendre.
18. **Ensembles** : additionner les modèles dans un ordre écrit. Vote : compter des `score >= seuil`.
19. **Pas de produit de matrices de MQL5** (`matrix`, `vector`, `MatMul`) : ici, un programme qui en contient **ne démarre pas du tout**.
20. **Pas d'ONNX** dans le robot, sauf nouvelle décision après mesure.
21. **Avant livraison** : refaire l'égalité avec le vrai modèle appris et ses vrais seuils (déjà la règle 12), et vérifier qu'aucun score n'est constant.
22. **Entraînement coupé** : toujours à un nombre de paquets écrit d'avance, jamais à une durée ; sinon les poids dépendent de la charge de la machine.

Ce qui reste risqué :
- **Une seule machine, un seul build de MT5.** Les boucles n'utilisent que `+ − × ÷`, la racine carrée et l'exponentielle portable, ce qui limite ce doute
  sans le lever.
- **Les entrées.** Un modèle exact nourri avec d'autres prix donne d'autres décisions. Un modèle de séquences lit 64 bougies d'un coup : une seule bougie
  différente change 64 prédictions de suite.
- **Le risque de surapprentissage** croît avec la taille. « Portable » ne veut pas dire « utile » : rien ici ne dit qu'une de ces familles gagne.
- **La grandeur exacte des durées** : la machine était partagée (charge de 2 à 10 pour 4 cœurs) ; elles varient du simple au double, parfois au triple. Les
  fourchettes d'entraînement viennent de trois lancements complets.
- **MT5 se bloque parfois** (une fois en trois lancements complets, chez le vérificateur ; cause inconnue). La commande refait maintenant le passage ; le robot livré, lui,
  devra être surveillé.

## 1. Réseaux à couches

60 variables d'entrée. 30 tailles (1 à 6 couches cachées de 8, 32, 64, 128 ou 256 neurones) × 4 activations. Pour chacune : 200 000 vecteurs par activation
(60 000 à 256 neurones, soit 240 000 par taille), dont un tiers sans cas limite, un tiers avec 3 % et un tiers avec 30 % de zéros signés, `NaN`, infinis,
nombres minuscules ou énormes. Quand on prend moins de 200 000 vecteurs, ils sont choisis régulièrement dans les trois tiers (contrôlé par le juge).
**Résultat : 20 640 000 scores, tous finis, 0 différence.**

En plus, deux séries de 20 000 vecteurs par activation, données **sans** normalisation :
- **Entrées violentes** (jusqu'au plus grand nombre possible) : 2 400 000 scores, 0 différence, mais **27,5 % de ces scores (660 265) sont infinis ou `NaN`**, et
  jusqu'à 98 % pour certaines tailles avec le redresseur à fuite (deux `NaN` comptent comme égaux). Avec `tanh` ou la sigmoïde et 8 neurones, il ne reste que
  256 scores distincts. Cette série prouve seulement que les débordements se produisent aux mêmes endroits.
- **Entrées fortes** (jusqu'à 1e100, zéros et nombres minuscules) : 2 400 000 scores, **tous finis**, au moins 9 321 distincts par cas, 0 différence. Le juge
  exige ici au moins 1 000 scores finis distincts et 90 % de scores finis.

Microsecondes par prédiction en boucle, normalisation comprise, redresseur / `tanh` ; puis, pour le redresseur, prédiction isolée (mémoire rapide vidée avant) :

| Taille | Poids | Compilation | Programme `.ex5` | En boucle | Isolée | Labo |
|---|---|---|---|---|---|---|
| 1 × 8 | 497 | 8,7 s | 0,02 Mo | 0,6 / 0,8 | 2 | 0,2 (fuite) |
| 2 × 32 | 3 041 | 8,8 s | 0,04 Mo | 1,7 / 3,0 | 3 | 0,7 |
| 2 × 64 | 8 129 | 8,5 s | 0,08 Mo | 3,8 / 8,3 | 5 | 2,2 |
| 3 × 128 | 40 961 | 8,9 s | 0,35 Mo | 24 / 41 | 22 | 18 |
| 4 × 128 | 57 473 | 9,9 s | 0,48 Mo | 35 / 59 | 28 | 14 |
| 4 × 256 | 213 249 | 11,2 s | 1,7 Mo | 107 / 141 | 89 | 56 |
| 6 × 256 | 344 833 | 11,1 s | 2,8 Mo | 205 / 246 | 152 | 141 |
| 6 × 512 (en plus) | 1 345 025 | 16,2 s | 10,8 Mo | 1 130 | 630 | - |
| 3 × 1024 (en plus) | 2 162 689 | 26,0 s | 17,4 Mo | 1 813 | 1 158 | - |

Les 30 tailles sont dans le JSON. Au labo, la première mesure (1 × 8, redresseur) contient la compilation de numba ; le tableau donne celle du redresseur à fuite.

- **Plus grande taille raisonnable : 6 × 256.** Rien ne casse au-delà (essayé jusqu'à 2,2 millions de poids, 5 000 vecteurs, 0 différence), mais le source passe
  à 46 Mo et MetaEditor prend 1,9 Go de mémoire, contre 7 Mo et 0,45 Go pour 6 × 256.
- **Écriture de la couche.** Ranger les poids entrée par entrée donne les mêmes bits que la boucle « neurone par neurone », environ deux fois plus vite dans
  MT5 (4 × 256 : 64 contre 188 µs ; trois fois ici). L'option `/avx2` donne aussi les mêmes bits ; elle n'est pas nécessaire.
- **Les matrices de MQL5 bloquent le programme** : « OpenBLAS initialization failed », puis « global initialization failed ». Le robot ne démarre pas. Ce
  peut être propre à cette installation, mais un robot livré ne doit pas dépendre de cela.

Contre-épreuves, scores différents sur 20 000 : additions à l'envers 16 920 ; `MathTanh` 16 263 ; `MathExp` 2 011 ; `0.01*t` écrit `t/100` 232.

## 2. Normalisation

200 000 lignes × 60 variables, dont 388 318 valeurs absentes ou infinies. Moyenne et écart-type (borne 8), médiane et écart entre quartiles (bornes 4, 8 et 20).
**12 millions d'entrées normalisées par essai : 0 différence. Aucune entrée `NaN` ni infinie après la règle.** Les témoins d'absence sont égaux aussi.

- **Règle de la valeur manquante** (`normaliser` dans `boucles.py`, `L_Normaliser` dans `Reseaux.mqh`) : absente ou infinie → 0 ; sinon `(x-centre)/echelle`, coupée
  à la borne. Un zéro veut donc dire « valeur ordinaire » ; le témoin permet au réseau de faire la différence.
- **Colonne constante** : elle reçoit l'échelle 1 et son exacte valeur comme centre ; elle devient donc 0, et un écart infime reste infime. Essayé sur 102 valeurs
  (dont 1,1 ; 18234,7 ; 0,1), de 3 à 2 millions de lignes, avec les deux méthodes : 0 écart. L'ancienne règle (« écart-type nul ») se trompait dans 209 cas
  sur 306. Une vraie petite variation (18234,7 ± 0,01) garde son échelle. Dans l'essai MT5, quatre colonnes constantes et une colonne qui ne change que du dernier bit.
- Multiplier par l'inverse au lieu de diviser change 2 561 996 entrées sur 12 millions (contre-épreuve vue).
- `StandardScaler` de scikit-learn donne les mêmes bits en `double`. En simple précision, les 3 264 360 entrées comparées diffèrent toutes (jusqu'à 2,5e-4) :
  normaliser d'abord en `double` avec la boucle portable, et convertir seulement ensuite pour l'entraînement.
- Piège rencontré en route : apprendre la moyenne sur des données contenant des valeurs de 1e300 donne une moyenne ou un écart-type
  infini. `apprendre_normalisation` refuse maintenant dans les deux cas (avant, un écart-type infini devenait en silence une échelle de 1).

## 3. Modèles de séquences

Fenêtre de T pas × F variables, recalculée en entier, 1 % et 10 % de cas limites dans deux tiers de la série. **0 différence partout.** Nombre de fenêtres : 200 000 pour les
petits modèles, moins pour les gros (pour rester sous cinq minutes dans MT5). H, C, D : taille interne.

| Modèle | T × F × taille | Poids | Fenêtres | `.ex5` (Mo) | MT5 en boucle (µs) | MT5 isolée (µs) | Labo (µs) |
|---|---|---|---|---|---|---|---|
| GRU | 16 × 8 × 16 | 1 217 | 200 000 | 0,03 | 36 | 26 | 23 |
| GRU | 32 × 16 × 32 | 4 737 | 100 000 | 0,06 | 218 | 186 | 78 |
| GRU | 64 × 32 × 32 | 6 273 | 40 000 | 0,07 | 509 | 507 | 210 |
| GRU | 64 × 32 × 64 | 18 689 | 20 000 | 0,17 | 1 557 | 1 341 | 463 |
| GRU | 128 × 64 × 64 | 24 833 | 10 000 | 0,22 | 3 676 | 5 847 | 1 289 |
| GRU | 128 × 64 × 128 | 74 241 | 5 000 | 0,61 | 13 898 | 9 139 | 3 217 |
| LSTM | 16 × 8 × 16 | 1 617 | 200 000 | 0,03 | 44 | 45 | 31 |
| LSTM | 32 × 16 × 32 | 6 305 | 100 000 | 0,07 | 291 | 319 | 115 |
| LSTM | 64 × 32 × 32 | 8 353 | 40 000 | 0,08 | 959 | 814 | 389 |
| LSTM | 64 × 32 × 64 | 24 897 | 20 000 | 0,22 | 2 642 | 1 980 | 977 |
| LSTM | 128 × 64 × 64 | 33 089 | 10 000 | 0,28 | 7 472 | 10 517 | 2 738 |
| LSTM | 128 × 64 × 128 | 98 945 | 5 000 | 0,81 | 19 069 | 18 132 | 5 061 |
| Convolutions | 16 × 8 × 16 | 2 001 | 200 000 | 0,03 | 17 | 18 | 10 |
| Convolutions | 32 × 16 × 32 | 10 945 | 200 000 | 0,10 | 128 | 125 | 53 |
| Convolutions | 64 × 32 × 32 | 15 585 | 100 000 | 0,14 | 187 | 161 | 182 |
| Convolutions | 64 × 32 × 64 | 55 745 | 40 000 | 0,46 | 1 785 | 1 564 | 658 |
| Convolutions | 128 × 64 × 64 | 74 241 | 15 000 | 0,61 | 2 435 | 2 182 | 1 655 |
| Convolutions | 128 × 64 × 128 | 271 361 | 5 000 | 2,20 | 11 928 | 8 162 | 5 293 |
| Attention, 2 têtes | 16 × 8 × 16 | 2 593 | 200 000 | 0,04 | 64 | 52 | 39 |
| Attention, 4 têtes | 32 × 16 × 32 | 10 049 | 50 000 | 0,10 | 509 | 483 | 244 |
| Attention, 4 têtes | 64 × 32 × 32 | 11 585 | 20 000 | 0,11 | 1 308 | 1 278 | 737 |
| Attention, 4 têtes | 64 × 32 × 64 | 39 553 | 10 000 | 0,34 | 3 272 | 3 024 | 1 357 |
| Attention, 4 têtes | 128 × 64 × 64 | 45 697 | 5 000 | 0,39 | 9 603 | 7 191 | 5 615 |
| Attention, 8 têtes | 128 × 64 × 128 | 156 929 | 2 000 | 1,28 | 31 127 | 31 712 | 14 756 |

- Compilation : 7 à 12 secondes dans tous les cas.
- **Départ à n'importe quelle heure** : 500 fenêtres par famille, calculées seules puis au milieu de la série : 0 différence.
- **Historique trop court** : de 0 à 19 lignes pour une fenêtre de 16, le laboratoire et MT5 refusent exactement les mêmes cas, sans rien calculer. Sans cette garde,
  le programme MT5 s'arrête (« array out of range ») : contre-épreuve vue.
- Convolutions : 3 points par couche, 3 à 6 couches, dilatations 1, 2, 4... ; elles ne regardent que le passé. À 32 canaux, c'est la famille de séquences la moins chère.
- Contre-épreuves, scores différents sur 5 000 : GRU, `(1-z)*n + z*h` écrit `n + z*(h-n)`, 3 557 ; LSTM, même genre de réécriture, 3 764 ; convolutions additionnées à l'envers
  3 062 ; attention sans retirer le maximum avant l'exponentielle 2 672.

## 4. Ensembles

Deux modèles LightGBM de 200 arbres, un réseau à couches et un GRU, dans un seul programme (0,30 Mo). 200 000 vecteurs. **0 différence** pour chaque modèle, pour la moyenne
des scores, la moyenne pondérée, la moyenne des probabilités (exponentielle portable) et le vote. 55 à 79 µs par prédiction selon le passage.
Additionner les quatre modèles à l'envers change 9 040 moyennes sur 20 000, 8 930 moyennes pondérées et 6 388 moyennes de probabilités : l'ordre fait partie du modèle.

## 5. La voie ONNX

**La question centrale reste sans réponse : le moteur ONNX n'est pas dans MT5.** Le build 6415 cherche un fichier à part,
`C:\ProgramData\MetaQuotes\ML\onnxruntime.dll`, absent de notre installation sans réseau. Message du journal : « onnxruntime.dll load failed, 126 error » ; `OnnxCreateFromBuffer`
rend l'erreur 5801. Je n'ai pas cherché à me procurer ce fichier : la mission ne permet qu'un téléchargement (la bibliothèque d'entraînement), et le poser dans
l'installation de MT5 toucherait les autres équipes.

| Demandé | Réponse |
|---|---|
| Mettre le modèle dans le source `.mq5` (tableau d'octets) | **oui** : 0 erreur, 0 avertissement, tous les octets sont reçus par le programme |
| Le charger et l'exécuter sans compte | **non mesurable ici** (moteur absent) |
| Sorties égales à celles d'`onnxruntime` en Python, microsecondes dans MT5 | **non mesuré** |

| Modèle | ONNX | Source | Compilation | `.ex5` | ONNX en Python contre labo : plus grand écart | Décisions changées |
|---|---|---|---|---|---|---|
| LightGBM, 300 arbres | 0,69 Mo | 2,0 Mo | 9,8 s | 0,20 Mo | **0,19** (écart-type des scores : 1,0) | 39 sur 4 950 000 |
| Réseau 2 × 64 | 0,03 | 0,12 | 8,9 s | 0,04 | 2,0e-6 | 2 sur 4 950 000 |
| Réseau 4 × 256 | 0,85 | 3,1 | 8,9 s | 0,87 | 4,1e-6 | 1 sur 4 950 000 |
| GRU 64 × 32 × 32 | 0,03 | 0,09 | 7,1 s | 0,04 | 3,7e-7 | 0 sur 990 000 |

Ces deux dernières colonnes comparent, **en Python seulement**, ONNX (simple précision) au score du laboratoire, avec 99 seuils ordinaires. Elles montrent déjà :
- **LightGBM est le pire cas** : les seuils des arbres passent en simple précision, une entrée change de branche, et le score saute d'une feuille à l'autre.
- **Le cas défavorable est un seuil posé exactement sur un score du laboratoire** (ce qui arrive si le seuil est choisi parmi les scores) : ONNX passe dessous environ
  une fois sur deux pour ce score, 45 % avec LightGBM, 50 à 51 % avec les réseaux et le GRU ; 45 à 66 % sur les modèles du vérificateur. La décision devient un tirage au sort.
- **ONNX n'est pas toujours égal à lui-même** : le même modèle LightGBM avec 2 fils au lieu d'un donne 45 273 scores différents sur 50 000 (jusqu'à 2,6e-6). Les réseaux
  et le GRU n'ont pas montré cet effet.

**Conclusion : boucle écrite à la main pour toutes les familles.** Elle est prouvée au bit près et assez rapide, sans fichier extérieur. ONNX ferait dépendre le robot d'un
fichier installé à part chez l'utilisateur, d'une version inconnue. La comparaison dans MT5 est écrite (`q5_onnx.py`) et se lancera d'elle-même si le moteur est un jour présent ;
**elle n'a jamais tourné avec le vrai moteur**. Le calcul de la
comparaison, lui, est maintenant essayé avec des sorties simulées : copie exacte, 0 différence ; un seul bit changé, vu.

## 6. L'outil d'entraînement

Deux fils, derrière le verrou de la machine, une passe sur des données inventées. Trois lancements complets : premier ingénieur, vérificateur, après correction.

| Outil et modèle | Données | Une passe : 1er / vérificateur / après correction | Fourchette | Mémoire |
|---|---|---|---|---|
| scikit-learn, 64 + 32, paquets de 1 024 | 2 000 000 × 60 | 6,1 / 2,9 / 19 s | 3 à 19 s | 0,7 Go |
| scikit-learn, 64 + 32, paquets de 8 192 | idem | 6,4 / 2,6 / 14 s | 3 à 14 s | 0,7 Go |
| scikit-learn, 256 + 128, paquets de 8 192 | idem | 18 / 9,2 / 28 s | 9 à 28 s | 0,7 Go |
| JAX, 2 × 64 | idem | 3,1 / 2,3 / 2,9 s | 2 à 3 s | 1,6 Go |
| JAX, 3 × 256 | idem | 15 / 12 / 23 s | 12 à 23 s | 1,6 Go |
| JAX, GRU 32 | 500 000 séquences de 64 × 32 | 53 / 47 / 56 s | 47 à 56 s | 0,4 Go |
| JAX, GRU 64 | idem | 121 / 179 / 232 s | 121 à 232 s | 0,5 Go |
| JAX, LSTM 32 | idem | 89 / 68 / 90 s | 68 à 90 s | 0,5 Go |
| JAX, convolutions 32 canaux | idem | 58 / 130 / 194 s | 58 à 194 s | 0,4 Go |
| JAX, convolutions 64 canaux | idem | 118 / 281* / 355* s | 118 à 355 s | 0,5 Go |
| JAX, attention 32 | idem | 121 / 236* / 282* s | 121 à 282 s | 0,6 Go |

\* passe coupée, durée d'une passe entière **estimée** par proportion. Charge de la machine : 3 à 5, puis 2 à 8, puis 5 à 10 (pour 4 cœurs).
L'arrêt se fait maintenant à un nombre de paquets **fixé d'avance** (488 sur 976 pour les deux modèles les plus lents), plus jamais à 180 s d'horloge. L'attention 32, entraînée
deux fois dans deux processus sur une machine chargée : **0 poids et 0 score différents sur 31 585**. Un groupe trop lent est arrêté avant dix minutes et repris au modèle non fini.

- **Choix de JAX.** La version de PyTorch de l'index officiel (547 Mo à télécharger) exige les bibliothèques de cartes graphiques ; la version pour processeur seul est sur un autre site,
  que la mission n'autorise pas. JAX 0.12.2 s'installe depuis l'index officiel : 325 Mo, en 10 secondes à 5 min 30 selon le réseau. `installer.sh` fige toutes les versions,
  dépendances comprises (`absl-py`, `opt_einsum`, et `numpy`, `ml_dtypes` pris dans le système si la version est la bonne) ; la question 0 le contrôle.
- **Même graine, mêmes poids** : pour les 8 modèles JAX, recommencer les 20 premiers pas donne exactement les mêmes poids (même machine, 2 fils). Un modèle pourra donc être refait.
- La perte baisse pendant la passe pour tous les modèles JAX : l'outil apprend bien. Ce n'est qu'un contrôle, sur une cible inventée.
- Les séquences sont découpées à la volée dans une seule grande série : 500 000 fenêtres copiées à l'avance prendraient 4 Go.

**Des poids appris à la boucle portable.** Six modèles entraînés ont fait le chemin entier : bibliothèque → poids → boucle du labo → MT5, 20 000 entrées jamais vues.

| Modèle entraîné | MT5 contre labo | Bibliothèque contre labo : plus grand écart | Décisions changées sur 1 980 000 |
|---|---|---|---|
| scikit-learn 64 + 32 (probabilité) | **0 différence** | 3,7e-7 | 1 |
| JAX 2 × 64 | **0** | 2,3e-6 | 1 |
| JAX GRU 32 | **0** | 9,0e-7 | 0 |
| JAX LSTM 32 | **0** | 1,8e-6 | 1 |
| JAX convolutions 32 | **0** | 1,8e-6 | 1 |
| JAX attention 32 | **0** | 5,4e-7 | 0 |

L'écart entre la bibliothèque et le labo est le bruit de la simple précision. Il est sans conséquence **parce que la bibliothèque ne décide jamais** : seuils, validation et robot utilisent
tous le score de la boucle portable. Il deviendrait un vrai défaut si un seuil ou un score était un jour calculé avec les sorties de la bibliothèque.

## Ce qui a été lancé

    labo/experiences/export_reseaux/installer.sh DOSSIER
    VERROU_LOURD=.../lourd2.lock RESEAUX_ENV=DOSSIER python3 -m labo.experiences.export_reseaux.essais

- **La commande a été relancée en entier après les corrections, en trois morceaux et non d'une seule traite** (une tâche de fond est coupée au bout de deux heures ici) :
  questions 0, 2, 4, 5, 1 ; question 3 ; question 6. La question 4 a été refaite au moment de les réunir (`--reunir`). Même code pour tous. La date de chaque question est
  dans le fichier. Aucun blocage réel de MT5 pendant ces passages.
- Verdict : **code 4**, « égalités toutes tenues pour les boucles portables ; ONNX non mesuré dans MT5 ». Le code 0 n'est rendu que si ONNX est aussi mesuré : un point
  manquant ne doit pas passer pour une réussite.
- Le juge est contrôlé à chaque lancement : chaque mesure est abîmée puis effacée, et chaque série de scores rendue infinie puis constante ; 476 vues sur 476.
- Chemins essayés par le premier ingénieur, non refaits : sans MetaTrader 5 (code 3, rien n'est prouvé), sans la bibliothèque facultative (dit ce qui est sauté).

## Après la vérification

Une vérification indépendante a confirmé les égalités (152 modèles à elle, 0 différence) et trouvé sept défauts. Tous sont corrigés ou, pour ONNX dans MT5, dits :

| Défaut | Correction | Essai ajouté à la commande |
|---|---|---|
| D1. Colonne constante non reconnue si sa valeur n'est pas exacte en binaire (1,1 devenait ±1, un écart infime allait à la borne) | plus grand = plus petit, ou échelle sous un milliardième du centre : échelle 1, centre exact ; valeurs démesurées et échelle négligeable refusées | question 2, « colonnes_constantes » (7 égalités) ; contre-épreuve : l'ancienne règle se trompe 209 fois sur 306 |
| D2. Entraînement coupé à 180 s d'horloge, sans le dire à l'écran | nombre de paquets fixé d'avance ; l'écran dit « ESTIMEE : passe coupée » | question 6 : nombre de paquets des 8 modèles, et attention 32 entraînée deux fois (0 différence) |
| D3. 27,5 % des scores extrêmes infinis ou `NaN`, non dit | dit en section 1 ; seconde série, tous scores finis | question 1, « score_entrees_fortes » (120 égalités) ; le juge exige des scores finis et distincts |
| D4. Vecteurs pris dans le seul tiers à 30 % de cas limites (256 neurones, tailles au-delà, écritures, contre-épreuves) | vecteurs pris régulièrement dans les trois tiers | question 1, « repartition » (5 égalités) |
| D5. Un blocage de MT5 faisait perdre la question | le passage arrêté par le délai est refait une fois, et c'est écrit ; toute autre panne reste un échec | question 0 : vrai passage arrêté à 25 s puis refait ; panne double et panne d'un autre genre simulées ; groupe d'entraînements repris |
| D6. Seuil posé sur un score, absent du texte | ajouté en section 5 | le juge refuse le résultat si ce chiffre manque |
| D7. `absl-py` et `opt_einsum` non figés | toutes les versions figées | question 0 : liste des dépendances réelles contre `installer.sh` |

Aussi repris :
- **Historique trop court** : règle écrite (règle 17), garde dans le code MQL5 produit, essai et contre-épreuve (question 0).
- **ONNX** : les octets reçus par MT5 sont maintenant une égalité jugée, et la comparaison est essayée avec des sorties simulées. **L'exécution dans MT5 reste non mesurée** : il
  manque `onnxruntime.dll`, que la mission ne permet pas de se procurer.
- **Durées d'entraînement** : données en fourchettes de trois lancements.

Un reproche n'est pas fondé, sur un détail : `scipy` n'a pas à être figé. Aucun des paquets installés ne le demande et il n'est pas chargé quand on importe JAX et optax (vérifié dans
l'environnement) ; il n'est donc pas dans la liste.

Ce qui a changé dans les chiffres : 451 égalités au lieu de 296 et 19 contre-épreuves au lieu de 13, par les essais ajoutés. Les chiffres des contre-épreuves de la question 1 et ceux
de la question 2 changent parce que les vecteurs choisis et les colonnes constantes ont changé. Aucune conclusion sur les familles portables ne change.
