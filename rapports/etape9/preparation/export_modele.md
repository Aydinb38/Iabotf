# Porter un modèle d'IA dans un seul fichier MQL5, à l'identique

Mission : `mission_export_modele.md`. Code : `labo/experiences/export_modele/`. Résultats complets : `export_modele.json`.
Tout a été exécuté dans le vrai MetaTrader 5 du laboratoire (build 6415, sous Wine, sans compte ni réseau), sur des nombres tirés
au sort avec des graines écrites. Aucune donnée de marché.

Commande qui refait tout : `python3 -m labo.experiences.export_modele.essais` (environ 50 minutes ; sans MT5, elle dit ce qu'elle saute).
« Au bit près » veut dire : les 64 bits du nombre sont les mêmes. « udp » = unité de dernière position (l'écart le plus petit possible).

## Conclusion pour le projet (question 7)

**Un modèle LightGBM se porte avec des décisions identiques.** Sept modèles, 240 000 vecteurs chacun, deux écritures : zéro score différent.

Ce qui peut être porté avec des décisions identiques :
- LightGBM à deux classes ou en régression, avec valeurs manquantes, variables catégorielles, ou forêt (`boosting=rf`) ;
- régression logistique et petit réseau de neurones, **si** le laboratoire calcule le score avec sa propre boucle (pas avec la
  bibliothèque) et, pour un réseau à `tanh`, avec l'exponentielle portable ;
- moyenne, écart-type, score z, moyenne exponentielle, somme cumulée, plus haut et plus bas : même boucle des deux côtés.

Règles d'écriture à suivre dès l'étape 3 :
1. **Décider sur le score brut** : `score >= seuil`, jamais sur la probabilité. Un seuil de probabilité P se traduit une fois pour toutes
   en seuil de score, écrit en toutes lettres dans le code des deux côtés.
2. **Calculer les indicateurs avec des boucles simples compilées par numba**, sans `fastmath`, en `float64`, et recopier la même suite
   d'opérations en MQL5. Pas de `numpy.sum`, `numpy.mean`, `numpy.std`, ni de fenêtres glissantes de pandas dans ce qui sera porté.
3. **Recalculer chaque fenêtre en entier à chaque barre.** Une somme glissante (ajouter le nouveau, retirer l'ancien) dépend du jour où le
   calcul a commencé : le robot et le laboratoire ne commencent pas au même endroit.
4. **Moyenne exponentielle : une seule écriture** (`e += k*(x-e)`), et une longue mise en route : le plus sûr est le même
   point de départ des deux côtés ; sinon au moins 30 fois la fenêtre (mesuré : bits identiques après 19 fois la fenêtre au plus).
5. **Exponentielle et logarithme : prendre les versions portables** (`fonctions_portables.py` et `FonctionsPortables.mqh`), pas `MathExp`,
   `MathLog`, `numpy.exp` ni `math.exp`. Éviter `MathPow`, `MathTanh`, sinus, cosinus, arctangente ; `x*x` au lieu d'une puissance.
6. **Arrondis** : `MathRound` éloigne les demis de zéro, Python les met au pair. Utiliser `arrondi_c` (dans `q3_fonctions.py`) ou `MathFloor`.
7. **Entiers** : diviser et prendre le reste seulement sur des nombres positifs. Tester le diviseur : une division entière par zéro arrête le robot.
8. **Valeur manquante** : la donner telle quelle au modèle (`NaN`). Écrire minimum et maximum avec `(a<b) ? a : b`, et tester `x != x`.
9. **Avant livraison**, refaire l'essai de la question 2 avec le vrai modèle et ses vrais seuils : exiger zéro différence.

Taille conseillée : jusqu'à 2 000 arbres de 63 feuilles, en tableaux (2,5 Mo de programme, environ 0,2 ms par prédiction).

Ce qui reste risqué :
- **Les données d'entrée.** Le modèle est exact, mais un indicateur qui change d'un seul bit au bord d'un seuil change de branche. Les prix du
  courtier, l'heure des barres et l'historique du robot doivent être les mêmes qu'au laboratoire ; ce n'est pas mesuré ici.
- **Les fonctions natives sur une autre machine.** Tout a tourné sur un seul processeur (Intel Xeon), sous Wine. `MathExp` et les autres
  pourraient donner d'autres derniers bits ailleurs ; les fonctions portables n'utilisent que des opérations de base et évitent ce doute.
- **Les indicateurs tout faits de MT5** (`iMA`, `iATR`...) n'ont pas pu être essayés : ils demandent un graphique avec des prix, et le testeur
  sans compte ne permet que les calculs. Règle prudente : ne pas s'en servir.
- **Les versions.** Un autre build de MT5, de LightGBM ou de numba peut changer un détail : relancer la commande après chaque mise à jour.

## 1. L'exportateur

`exporter.py` lit un modèle LightGBM en texte et écrit un morceau MQL5 autonome ; l'option `--gabarit` le colle dans un modèle de robot pour
donner **un seul** fichier `.mq5` (essayé avec un modèle de 300 arbres : 0 erreur, 0 avertissement).

    python3 -m labo.experiences.export_modele.exporter modele.txt robot.mq5 --gabarit gabarit.mq5 --forme tableaux

- Les variables catégorielles **se portent** : modèle « categories », 2 222 nœuds catégoriels, 0 différence. Condition : donner à LightGBM
  des numéros entiers, pas des catégories pandas.
- Refusés avec un message : plusieurs classes, feuilles linéaires, objectifs transformés (Poisson, racine...), catégories pandas.
- Deux pièges trouvés en route : LightGBM écrit parfois un seuil **infini**, que MQL5 ne sait pas écrire (l'exportateur le remplace par le plus
  grand nombre et ramène l'entrée infinie à ce nombre) ; et pour une forêt, `raw_score=True` rend la **somme** des arbres, pas la moyenne.

## 2. Égalité des prédictions

240 000 vecteurs par modèle : un tiers au hasard, un tiers avec des valeurs exactement sur un seuil ou juste à côté (640 000 valeurs posées,
chaque nœud numérique visé au moins une fois), un tiers avec des valeurs limites (±0, manquant, ±infini, très grands et très petits
nombres).

| Modèle | Arbres | Score brut, tableaux | Score brut, si/sinon | Probabilité portable | Probabilité LightGBM contre `MathExp` |
|---|---|---|---|---|---|
| deux classes | 300 | 0 différence | 0 | 0 | 480 (au plus 2 udp) |
| régression | 300 | 0 | 0 | - | - |
| zéro = manquant | 200 | 0 | 0 | 0 | 510 (2 udp) |
| sans valeurs manquantes | 200 | 0 | 0 | 0 | 457 (2 udp) |
| catégories | 200 | 0 | 0 | - | - |
| forêt, deux classes | 100 | 0 | 0 | 0 | 307 (2 udp) |
| forêt, régression | 60 | 0 | 0 | - | - |

« Probabilité portable » compare l'exponentielle portable en Python et en MQL5, à partir du même score.

- **Cause des écarts de probabilité : l'exponentielle seule.** Chaque bibliothèque arrondit la sienne à sa façon. Écart le plus grand : 2,2e-16.
- **Effet sur les décisions.** Avec environ 2 000 seuils pris parmi les probabilités du modèle lui-même (le pire cas), `MathExp` change 0, 0, 2 et 2
  décisions selon le modèle. Avec le score brut : 0 partout.
- **L'ordre d'addition compte.** Les mêmes feuilles additionnées à l'envers changent 18 432 scores sur 20 000, et avec `numpy.sum` 18 399 sur 20 000
  (écart jusqu'à 1,3e-14). Il faut additionner les arbres un par un, dans l'ordre du fichier.
- **La comparaison voit bien les erreurs.** En changeant une règle à la fois dans le code MQL5, on obtient de 1 359 à 222 597 vecteurs différents :
  par exemple 46 338 si `<=` devient `<`, 60 152 si les nombres minuscules (sous 1e-35) ne valent plus zéro.

## 3. Fonctions mathématiques

1 050 000 valeurs par opération, dont un cinquième tiré parmi tous les nombres à virgule possibles, plus des prix, des demis exacts et des
valeurs spéciales. Comparé à numpy et à numba.

**Sûres (0 différence)** : `+ − × ÷` (aussi enchaînées : `a*b+c`, `a+b+c-b`, division par une constante), `MathSqrt`, `MathAbs`, `MathFloor`, `MathCeil`,
`MathMod` (= `numpy.fmod`), `MathPow(a,2)` (= `a*a`), comparaisons, conversions entier vers réel et réel vers entier (coupe vers zéro), `float` :
conversion, addition, produit, quotient. Exponentielle et logarithme portables : 0 différence entre MQL5 et Python.

**À éviter ou à entourer d'une marge** :

| Fonction | Différences avec numpy | avec numba | Remarque |
|---|---|---|---|
| `MathExp` | 48 727 | 5 390 | au plus 1 udp |
| `MathLog` | 2 633 | 1 550 | au plus 1 udp |
| `MathLog10` | 2 824 | 153 996 | au plus 2 udp |
| `MathPow` | 48 662 | 621 | au plus 1 udp |
| `MathTanh` | 225 343 | 229 256 | au plus 2 udp |
| `MathSin` | 32 813 | 32 813 | au plus 1 udp |
| `MathCos` | 32 890 | 32 890 | au plus 1 udp |
| `MathArctan` | 30 920 | 30 238 | au plus 1 udp |
| `MathRound` | 54 245 | 54 245 | écart de 1 sur les demis ; `arrondi_c` : 0 différence |
| `MathMin`, `MathMax` | 302 | 609 | seulement avec `NaN` ; `a if a<b else b` : 0 différence |
| `NormalizeDouble(x,2)` | 121 534 | non essayé | 117 076 sont le signe du zéro, le reste 1 udp |
| entier `/` et `%` | 521 900 | - | Python arrondit vers le bas, MQL5 vers zéro : signes contraires |
| reste réel `%` de Python | 503 509 | - | ce n'est pas `MathMod` : utiliser `numpy.fmod` |

- Dans MQL5, une division **réelle** par zéro rend l'infini ou `NaN` et le programme continue ; une division **entière** par zéro (ou `%`) l'arrête.
- Les options de compilation `/avx`, `/avx2`, `/avx512` et `/fast` (sans optimisation) ne changent aucun bit sur les huit opérations et les dix
  calculs en chaîne essayés. Par prudence, garder l'option normale (« X64 Regular »).
- Les fonctions portables restent précises : au plus 1 udp d'écart avec numpy (exponentielle : 109 687 valeurs ; logarithme : 40 824).

## 4. Calculs en chaîne

100 000 valeurs, deux séries (prix à deux décimales ; rendements), fenêtres de 20 et 200. **Même suite d'opérations des deux côtés : 0 différence
sur les dix calculs**, y compris écart-type, score z et sommes glissantes.

Les raccourcis de Python, sur les prix (nombre de valeurs différentes sur 100 000, contre la boucle simple en MQL5) :

| Raccourci | Fenêtre 20 | Fenêtre 200 |
|---|---|---|
| `numpy.mean`, `numpy.sum` | 37 608 | 78 582 |
| `numpy.std` | 29 803 | 76 385 |
| pandas `rolling().mean()` | 49 924 | 78 538 |
| pandas `rolling().std()` | 99 981 (jusqu'à 1,7e-7 d'écart) | 99 801 |
| moyenne par différence de `cumsum` | 99 330 | 99 555 |
| pandas `ewm(adjust=False)` contre `e += k*(x-e)` | 67 180 | 99 996 |
| numba `fastmath`, moyenne | 61 127 | 80 312 |
| numba `fastmath`, score z | 75 038 | 94 897 |

- Sans différence : numba `np.mean`, `numpy.cumsum`, maximum et minimum glissants de pandas, `ewm(adjust=False)` contre l'écriture
  `k*x + (1-k)*e`, et `vector.Mean()` et `vector.Std()` de MQL5. C'est vrai pour ces versions ; la boucle simple reste la règle.
- Ces écarts minuscules changent déjà des décisions : jusqu'à 3 sur 100 000 pour « le prix est au-dessus de sa moyenne ».
- **Départ du calcul.** Le même calcul commencé 50 000 valeurs plus tard : moyenne recalculée, 0 différence ; somme glissante, **toutes** les valeurs
  diffèrent et cela ne se corrige jamais ; moyenne exponentielle, différente puis identique après 261 à 381 valeurs (fenêtre 20) et 2 867 à 3 623
  valeurs (fenêtre 200), soit moins de 20 fois la fenêtre.

## 5. Limites et vitesse

Délai de compilation fixé à 280 secondes. Temps par prédiction en microsecondes : « en boucle » (prédictions à la suite) et « isolée » (médiane, mémoire
rapide du processeur vidée avant, comme un robot qui prédit une fois par minute). Machine partagée et chargée : les temps varient facilement de moitié.

| Arbres × feuilles | Tableaux : compilation | `.ex5` | en boucle | isolée | Si/sinon : compilation | `.ex5` | en boucle | isolée |
|---|---|---|---|---|---|---|---|---|
| 100 × 31 | 10 s | 0,07 Mo | 10,8 | 10 | 11 s | 0,13 Mo | 2,6 | 14 |
| 100 × 63 | 10 s | 0,13 Mo | 12,3 | 16 | 16 s | 0,25 Mo | 3,5 | 22 |
| 100 × 127 | 10 s | 0,26 Mo | 19,5 | 28 | 32 s | 0,50 Mo | 4,1 | 30 |
| 500 × 31 | 10 s | 0,32 Mo | 37 | 28 | 40 s | 0,62 Mo | 8,1 | 40 |
| 500 × 63 | 12 s | 0,63 Mo | 43 | 63 | 80 s | 1,23 Mo | 11,9 | 54 |
| 500 × 127 | 14 s | 1,27 Mo | 67 | 141 | pas finie en 280 s | - | - | - |
| 2000 × 31 | 12 s | 1,23 Mo | 89 | 100 | pas finie en 280 s | - | - | - |
| 2000 × 63 | 12 s | 2,50 Mo | 141 | 205 | non lancée | - | - | - |
| 2000 × 127 | 17 s | 5,05 Mo | 343 | 555 | non lancée | - | - | - |
| 5000 × 31 | 14 s | 3,05 Mo | 230 | 259 | non lancée | - | - | - |
| 5000 × 63 | 21 s | 6,23 Mo | 594 | 526 | non lancée | - | - | - |
| 5000 × 127 | 21 s | 12,62 Mo | 1052 | 1182 | non lancée | - | - | - |

- MetaEditor ne donne ni erreur ni avertissement sur ce qui se compile, et les scores sont égaux au bit près à toutes les tailles compilées.
- **Tableaux** : toutes les tailles passent, jusqu'à 635 000 feuilles (source de 39 Mo, 2,3 Go de mémoire pour MetaEditor).
- **Si/sinon** : 3 à 5 fois plus rapide en boucle, à peu près égal ou jusqu'à 1,4 fois plus lent en prédiction isolée sur les petites tailles. La
  compilation devient vite trop longue : 80 s pour 31 500 feuilles, pas finie en 280 s vers 62 000. Les cinq tailles au-dessus n'ont pas été lancées.
- **Choix : les tableaux.** Même à la plus grande taille, une prédiction isolée prend 1,2 ms, négligeable pour une décision par minute.
  La limite conseillée (2 000 arbres de 63 feuilles) tient à la taille du source : 7,5 Mo, contre 15 Mo pour 2 000 × 127 et 39 Mo pour 5 000 × 127.

## 6. Autres modèles

200 000 vecteurs, 20 variables ; réseau à deux couches cachées de 16 et 8 neurones.

| Modèle | Score, même boucle numba | Score de la bibliothèque | µs par prédiction |
|---|---|---|---|
| régression logistique | 0 différence | 148 460 | 0,07 |
| réseau, activation redresseur | 0 | 159 903 | 0,54 |
| réseau, `MathTanh` | 105 831 | 160 039 | 0,93 |
| réseau, `tanh` portable | 0 | 165 407 | 1,46 |

- **Pourquoi la bibliothèque diffère** : elle multiplie les matrices avec un calcul vectorisé qui n'additionne pas dans l'ordre. L'écart reste sous
  1e-14 et n'a changé aucune décision « score positif » ici, mais rien ne le garantit.
- **Pourquoi `MathTanh` diffère** : la tangente hyperbolique n'est pas arrondie pareil (question 3).
- Règle : entraîner avec la bibliothèque, puis recalculer les scores du laboratoire avec la boucle simple de `q6_autres.py`.

## Ce qui a été lancé

Le JSON vient d'un passage complet de la commande unique, puis de deux reprises : la question 5 pour les tailles que la première estimation de mémoire
avait écartées à tort (`--questions 5 --tailles ...`), et la question 6. Chaque
passage dans MT5 est limité à 280 secondes.
