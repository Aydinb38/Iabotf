# Porter des réseaux de neurones et des modèles de séquences dans un seul fichier MQL5, à l'identique

Mission : `mission_export_reseaux.md`. Code : `labo/experiences/export_reseaux/`. Résultats complets : `export_reseaux.json`.
Tout a été exécuté dans le vrai MetaTrader 5 du laboratoire (build 6415, sous Wine, sans compte ni réseau), sur des nombres tirés au sort avec
des graines écrites. Aucune donnée de marché, aucun gain, aucun trade.

Commande qui refait tout : `python3 -m labo.experiences.export_reseaux.essais` (1 h 45 à 2 h 30 sur la machine partagée, hors attente du verrou).
« Au bit près » : les 64 bits du nombre sont les mêmes. « Labo » : la boucle Python compilée par numba. Le mot « bougie » désigne une minute.

## 7. Conclusion pour l'étape 4

**Toutes les familles essayées, sauf ONNX, se portent à l'identique : zéro score différent.** 296 égalités jugées, toutes tenues. 13 contre-épreuves
(une opération changée exprès) : toutes vues.

| Famille | Taille prouvée | Taille conseillée pour l'étape 4 | Prédiction dans MT5 à cette taille | Une passe d'entraînement ici (2 fils) |
|---|---|---|---|---|
| Réseau à couches | 6 × 256, et jusqu'à 3 × 1024 | jusqu'à 6 × 256 | 0,2 ms | 3 à 18 s (2 millions de lignes × 60) |
| Convolutions (avec dilatations) | 128 pas × 64 variables, 128 canaux | 64 pas × 32 variables, 32 à 64 canaux | 0,2 à 1,8 ms | 58 à 118 s (500 000 séquences) |
| GRU | 128 × 64, mémoire 128 | 64 × 32, mémoire 32 à 64 | 0,7 à 1,6 ms | 53 à 121 s |
| LSTM | 128 × 64, mémoire 128 | 64 × 32, mémoire 32 | 0,9 ms | 89 s |
| Bloc d'attention | 128 × 64, largeur 128, 8 têtes | 64 × 32, largeur 32 | 1,3 ms | 121 s |
| Ensemble (moyenne, moyenne pondérée, vote) | 2 LightGBM + réseau + GRU | la somme des durées de ses membres | moins de 0,1 ms dans l’essai | - |
| ONNX | **rien de prouvé** | ne pas s'en servir | non mesuré | - |

- **Les durées ne gênent pas le robot.** Une décision par bougie : même le plus gros modèle essayé (25 ms) passe largement. La vraie limite est ailleurs :
  rejouer 500 000 bougies dans le testeur de MT5 prend environ 8 minutes à 1 ms par prédiction, et 3 h 30 à 25 ms. C'est la raison des tailles conseillées.
- **Outil d'entraînement : JAX** (325 Mo, processeur seul), dans un environnement à part, pour toutes les familles de réseaux. scikit-learn suffit pour les
  réseaux à couches. Compter 10 à 30 passes par modèle, fois le nombre de périodes de validation : un GRU 64 × 32 demande donc 10 à 60 minutes
  par période. C'est l'entraînement, pas le portage, qui limitera l'étape 4.
- **Qui décide.** Toujours la boucle portable, au laboratoire comme dans le robot. La bibliothèque ne sert qu'à trouver les poids.

Règles à ajouter à `docs/REGLES_PORTAGE.md` (proposition, le fichier n'a pas été touché) :

13. **Réseaux et séquences** : le score vient de `boucles.py` (labo) et de son jumeau MQL5 écrit par `exportateur.py`. Ordre fixe : biais d'abord, puis les
    entrées dans l'ordre 0, 1, 2... Poids appris en simple précision, convertis en `double` une fois pour toutes, puis écrits en toutes lettres.
14. **Normalisation** : centre, échelle et borne appris sur l'entraînement seul et écrits en constantes. `(x-centre)/echelle` (une division, jamais une
    multiplication par l'inverse), puis coupe entre −borne et +borne. Colonne constante : échelle 1.
15. **Valeur manquante pour un réseau** : `NaN` ou infini devient 0 après normalisation (la valeur centrale). Si l'absence peut porter une information, ajouter
    une entrée témoin (1 = absente, 0 = présente). Test : `!(v>=-DBL_MAX && v<=DBL_MAX)`. Cette règle précise la fin de la règle 8.
16. **Valeurs démesurées** : les écarter **avant** d'apprendre la moyenne et l'écart-type ; une seule valeur de 1e300 rend la moyenne ou l'écart-type inutilisable.
17. **Fenêtre recalculée en entier** à chaque bougie, état de départ à zéro (GRU, LSTM). Aucun état gardé d'une bougie à l'autre.
18. **Ensembles** : additionner les modèles dans un ordre écrit. Vote : compter des `score >= seuil`.
19. **Pas de produit de matrices de MQL5** (`matrix`, `vector`, `MatMul`) : ici, un programme qui en contient **ne démarre pas du tout**.
20. **Pas d'ONNX** dans le robot, sauf nouvelle décision après mesure.
21. **Avant livraison** : refaire l'égalité avec le vrai modèle appris et ses vrais seuils (déjà la règle 12), et vérifier qu'aucun score n'est constant.

Ce qui reste risqué :
- **Une seule machine, un seul build de MT5.** Les boucles n'utilisent que `+ − × ÷`, la racine carrée et l'exponentielle portable, ce qui limite ce doute
  sans le lever.
- **Les entrées.** Un modèle exact nourri avec d'autres prix donne d'autres décisions. Un modèle de séquences lit 64 bougies d'un coup : une seule bougie
  différente change 64 prédictions de suite.
- **Le risque de surapprentissage** croît avec la taille. « Portable » ne veut pas dire « utile » : rien ici ne dit qu'une de ces familles gagne.
- **La grandeur exacte des durées** : la machine était partagée (charge de 3 à 5 pour 4 cœurs) ; elles varient facilement du simple au double.

## 1. Réseaux à couches

60 variables d'entrée. 30 tailles (1 à 6 couches cachées de 8, 32, 64, 128 ou 256 neurones) × 4 activations. Pour chacune : 200 000 vecteurs par activation
(60 000 à 256 neurones, soit 240 000 par taille), dont un tiers sans cas limite, un tiers avec 3 % et un tiers avec 30 % de zéros signés, `NaN`, infinis,
nombres minuscules ou énormes. En plus, 20 000 vecteurs extrêmes donnés **sans** normalisation.
**Résultat : 20 640 000 scores et 2 400 000 scores extrêmes, 0 différence.**

Microsecondes par prédiction en boucle, normalisation comprise, redresseur / `tanh` ; puis, pour le redresseur, prédiction isolée (mémoire rapide vidée avant) :

| Taille | Poids | Compilation | Programme `.ex5` | En boucle | Isolée | Labo |
|---|---|---|---|---|---|---|
| 1 × 8 | 497 | 6,8 s | 0,02 Mo | 0,5 / 0,8 | 2 | 0,2 (fuite) |
| 2 × 32 | 3 041 | 9,0 s | 0,04 Mo | 1,7 / 5,0 | 3 | 0,8 |
| 2 × 64 | 8 129 | 8,5 s | 0,08 Mo | 3,9 / 9,5 | 7 | 3,9 |
| 3 × 128 | 40 961 | 8,8 s | 0,35 Mo | 13 / 26 | 26 | 6,8 |
| 4 × 128 | 57 473 | 7,2 s | 0,48 Mo | 19 / 39 | 27 | 13 |
| 4 × 256 | 213 249 | 10,1 s | 1,7 Mo | 82 / 124 | 240 | 67 |
| 6 × 256 | 344 833 | 10,7 s | 2,8 Mo | 192 / 247 | 133 | 143 |
| 6 × 512 (en plus) | 1 345 025 | 14,3 s | 10,8 Mo | 566 | 650 | - |
| 3 × 1024 (en plus) | 2 162 689 | 17,8 s | 17,4 Mo | 866 | 806 | - |

Les 30 tailles sont dans le JSON. Au labo, la première mesure (1 × 8, redresseur) contient la compilation de numba ; le tableau donne celle du redresseur à fuite.

- **Plus grande taille raisonnable : 6 × 256.** Rien ne casse au-delà (essayé jusqu'à 2,2 millions de poids, 5 000 vecteurs, 0 différence), mais le source passe
  à 46 Mo et MetaEditor prend 1,9 Go de mémoire, contre 7 Mo et 0,45 Go pour 6 × 256.
- **Écriture de la couche.** Ranger les poids entrée par entrée donne les mêmes bits que la boucle « neurone par neurone », environ deux fois plus vite dans
  MT5 (4 × 256 : 98 contre 220 µs). L'option `/avx2` donne aussi les mêmes bits ; elle n'est pas nécessaire.
- **Les matrices de MQL5 bloquent le programme** : « OpenBLAS initialization failed », puis « global initialization failed ». Le robot ne démarre pas. Ce
  peut être propre à cette installation, mais un robot livré ne doit pas dépendre de cela.

Contre-épreuves, scores différents sur 20 000 : additions à l'envers 16 744 ; `MathTanh` 16 209 ; `MathExp` 1 709 ; `0.01*t` écrit `t/100` 204.

## 2. Normalisation

200 000 lignes × 60 variables, dont 405 562 valeurs absentes ou infinies. Moyenne et écart-type (borne 8), médiane et écart entre quartiles (bornes 4, 8 et 20).
**12 millions d'entrées normalisées par essai : 0 différence. Aucune entrée `NaN` ni infinie après la règle.** Les témoins d'absence sont égaux aussi.

- **Règle de la valeur manquante** (`normaliser` dans `boucles.py`, `L_Normaliser` dans `Reseaux.mqh`) : absente ou infinie → 0 ; sinon `(x-centre)/echelle`, coupée
  à la borne. Un zéro veut donc dire « valeur ordinaire » ; le témoin permet au réseau de faire la différence.
- Multiplier par l'inverse au lieu de diviser change 2 693 913 entrées sur 12 millions (contre-épreuve vue).
- `StandardScaler` de scikit-learn donne les mêmes bits en `double`. En simple précision, 3 255 561 entrées sur 3 310 740 diffèrent (jusqu'à 2,5e-4) :
  normaliser d'abord en `double` avec la boucle portable, et convertir seulement ensuite pour l'entraînement.
- Piège rencontré en route : apprendre la moyenne sur des données contenant des valeurs de 1e300 donne une moyenne infinie. L'exportateur refuse alors le modèle.

## 3. Modèles de séquences

Fenêtre de T pas × F variables, recalculée en entier, 1 % et 10 % de cas limites dans deux tiers de la série. **0 différence partout.** Nombre de fenêtres : 200 000 pour les
petits modèles, moins pour les gros (pour rester sous cinq minutes dans MT5). H, C, D : taille interne.

| Modèle | T × F × taille | Poids | Fenêtres | `.ex5` | MT5 en boucle | MT5 isolée | Labo |
|---|---|---|---|---|---|---|---|
| GRU | 16 × 8 × 16 | 1 217 | 200 000 | 0,03 Mo | 34 µs | 27 µs | 22 µs |
| GRU | 32 × 16 × 32 | 4 737 | 100 000 | 0,05 | 278 | 218 | 81 |
| GRU | 64 × 32 × 32 | 6 273 | 40 000 | 0,07 | 697 | 610 | 244 |
| GRU | 64 × 32 × 64 | 18 689 | 20 000 | 0,17 | 1 633 | 1 367 | 614 |
| GRU | 128 × 64 × 64 | 24 833 | 10 000 | 0,22 | 4 178 | 2 700 | 1 176 |
| GRU | 128 × 64 × 128 | 74 241 | 5 000 | 0,61 | 9 095 | 9 153 | 2 363 |
| LSTM | 16 × 8 × 16 | 1 617 | 200 000 | 0,03 | 45 | 48 | 22 |
| LSTM | 32 × 16 × 32 | 6 305 | 100 000 | 0,07 | 333 | 401 | 109 |
| LSTM | 64 × 32 × 32 | 8 353 | 40 000 | 0,08 | 891 | 805 | 278 |
| LSTM | 64 × 32 × 64 | 24 897 | 20 000 | 0,22 | 2 339 | 2 020 | 625 |
| LSTM | 128 × 64 × 64 | 33 089 | 10 000 | 0,28 | 4 892 | 5 209 | 1 532 |
| LSTM | 128 × 64 × 128 | 98 945 | 5 000 | 0,81 | 13 603 | 13 910 | 3 508 |
| Convolutions | 16 × 8 × 16 | 2 001 | 200 000 | 0,03 | 16 | 18 | 10 |
| Convolutions | 32 × 16 × 32 | 10 945 | 200 000 | 0,10 | 150 | 127 | 59 |
| Convolutions | 64 × 32 × 32 | 15 585 | 100 000 | 0,14 | 189 | 167 | 196 |
| Convolutions | 64 × 32 × 64 | 55 745 | 40 000 | 0,46 | 1 845 | 1 641 | 604 |
| Convolutions | 128 × 64 × 64 | 74 241 | 15 000 | 0,61 | 3 799 | 3 258 | 1 574 |
| Convolutions | 128 × 64 × 128 | 271 361 | 5 000 | 2,20 | 13 248 | 8 668 | 5 787 |
| Attention, 2 têtes | 16 × 8 × 16 | 2 593 | 200 000 | 0,04 | 68 | 53 | 39 |
| Attention, 4 têtes | 32 × 16 × 32 | 10 049 | 50 000 | 0,10 | 453 | 483 | 184 |
| Attention, 4 têtes | 64 × 32 × 32 | 11 585 | 20 000 | 0,11 | 1 264 | 1 001 | 737 |
| Attention, 4 têtes | 64 × 32 × 64 | 39 553 | 10 000 | 0,34 | 2 967 | 2 900 | 1 197 |
| Attention, 4 têtes | 128 × 64 × 64 | 45 697 | 5 000 | 0,39 | 9 113 | 8 323 | 4 280 |
| Attention, 8 têtes | 128 × 64 × 128 | 156 929 | 2 000 | 1,28 | 24 971 | 22 867 | 8 753 |

- Compilation : 7 à 12 secondes dans tous les cas.
- **Départ à n'importe quelle heure** : 500 fenêtres par famille, calculées seules puis au milieu de la série : 0 différence.
- Convolutions : 3 points par couche, 3 à 6 couches, dilatations 1, 2, 4... ; elles ne regardent que le passé. À 32 canaux, c'est la famille de séquences la moins chère.
- Contre-épreuves, scores différents sur 5 000 : GRU, `(1-z)*n + z*h` écrit `n + z*(h-n)`, 3 557 ; LSTM, même genre de réécriture, 3 764 ; convolutions additionnées à l'envers
  3 062 ; attention sans retirer le maximum avant l'exponentielle 2 672.

## 4. Ensembles

Deux modèles LightGBM de 200 arbres, un réseau à couches et un GRU, dans un seul programme (0,30 Mo). 200 000 vecteurs. **0 différence** pour chaque modèle, pour la moyenne
des scores, la moyenne pondérée, la moyenne des probabilités (exponentielle portable) et le vote. 55 µs par prédiction (79 au passage précédent, machine plus chargée).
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
- **ONNX n'est pas toujours égal à lui-même** : le même modèle LightGBM avec 2 fils au lieu d'un donne 45 273 scores différents sur 50 000 (jusqu'à 2,6e-6). Les réseaux
  et le GRU n'ont pas montré cet effet.

**Conclusion : boucle écrite à la main pour toutes les familles.** Elle est prouvée au bit près et assez rapide, sans fichier extérieur. ONNX ferait dépendre le robot d'un
fichier installé à part chez l'utilisateur, d'une version inconnue. La comparaison dans MT5 est écrite (`q5_onnx.py`) et se lancera d'elle-même si le moteur est un jour présent ;
cette partie du code n'a donc **jamais pu être exécutée**.

## 6. L'outil d'entraînement

Deux fils, derrière le verrou de la machine, une passe sur des données inventées.

| Outil et modèle | Données | Une passe | Mémoire |
|---|---|---|---|
| scikit-learn, 64 + 32, paquets de 1 024 | 2 000 000 × 60 | 6,1 s | 0,7 Go |
| scikit-learn, 64 + 32, paquets de 8 192 | idem | 6,4 s | 0,7 Go |
| scikit-learn, 256 + 128, paquets de 8 192 | idem | 17,8 s | 0,7 Go |
| JAX, 2 × 64 | idem | 3,1 s | 1,6 Go |
| JAX, 3 × 256 | idem | 14,6 s | 1,6 Go |
| JAX, GRU 32 | 500 000 séquences de 64 × 32 | 53 s | 0,5 Go |
| JAX, GRU 64 | idem | 121 s | 0,5 Go |
| JAX, LSTM 32 | idem | 89 s | 0,5 Go |
| JAX, convolutions 32 canaux | idem | 58 s | 0,5 Go |
| JAX, convolutions 64 canaux | idem | 118 s | 0,5 Go |
| JAX, attention 32 | idem | 121 s | 0,7 Go |

- **Choix de JAX.** La version de PyTorch de l'index officiel (547 Mo à télécharger) exige les bibliothèques de cartes graphiques ; la version pour processeur seul est sur un autre site,
  que la mission n'autorise pas. JAX 0.12.2 s'installe depuis l'index officiel : 325 Mo, 9 secondes. `installer.sh` refait l'environnement avec les versions figées.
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
| JAX attention 32 | **0** | 1,0e-6 | 0 |

L'écart entre la bibliothèque et le labo est le bruit de la simple précision. Il est sans conséquence **parce que la bibliothèque ne décide jamais** : seuils, validation et robot utilisent
tous le score de la boucle portable. Il deviendrait un vrai défaut si un seuil ou un score était un jour calculé avec les sorties de la bibliothèque.

## Ce qui a été lancé

    labo/experiences/export_reseaux/installer.sh DOSSIER
    VERROU_LOURD=.../lourd2.lock RESEAUX_ENV=DOSSIER python3 -m labo.experiences.export_reseaux.essais

- Le JSON réunit **deux passages** du même code, pas un seul : questions 1, 2, 3 et 5, puis question 6 (à cause de l'attente du verrou) ; la question 4 a été refaite au moment de les
  réunir (`--reunir`). La date de chaque question est dans le fichier. La commande entière n'a pas été lancée d'une seule traite.
- Verdict : **code 4**, « égalités toutes tenues pour les boucles portables ; ONNX non mesuré dans MT5 ». Le code 0 n'est rendu que si ONNX est aussi mesuré : un point
  manquant ne doit pas passer pour une réussite.
- Le juge est contrôlé à chaque lancement : chaque mesure est abîmée puis effacée ; 309 vues sur 309.
- Chemins essayés aussi : sans MetaTrader 5 (code 3, rien n'est prouvé), sans la bibliothèque facultative (dit ce qui est sauté).
- Après l'essai de la question 1, la boucle du labo a été accélérée (numéros de case sans signe : jusqu'à quatre fois plus rapide, mêmes bits) ; toutes les questions ont ensuite été refaites.
