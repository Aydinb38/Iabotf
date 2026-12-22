# Porter un modèle d'IA dans un seul fichier MQL5, à l'identique

Mission : `mission_export_modele.md`. Code : `labo/experiences/export_modele/`. Résultats complets : `export_modele.json`.
Tout a été exécuté dans le vrai MetaTrader 5 du laboratoire (build 6415, sous Wine, sans compte ni réseau), sur des nombres tirés
au sort avec des graines écrites. Aucune donnée de marché.

Commande qui refait tout : `python3 -m labo.experiences.export_modele.essais` (environ 50 minutes ; sans MT5, elle dit ce qu'elle saute).
Reprise après une vérification indépendante : ce qui a changé est dans la dernière section, « Après la vérification ».
« Au bit près » veut dire : les 64 bits du nombre sont les mêmes. « udp » = unité de dernière position (l'écart le plus petit possible).

## Conclusion pour le projet (question 7)

**Un modèle LightGBM se porte avec des décisions identiques.** Huit modèles, 240 000 vecteurs chacun, deux écritures : zéro score différent.

Ce qui peut être porté avec des décisions identiques :
- LightGBM à deux classes ou en régression, avec valeurs manquantes, variables catégorielles, ou forêt (`boosting=rf`) ;
- régression logistique et petit réseau de neurones, **si** le laboratoire calcule le score avec sa propre boucle (pas avec la
  bibliothèque) et, pour un réseau à `tanh`, avec l'exponentielle portable ;
- moyenne, écart-type, score z, variation, somme cumulée, plus haut et plus bas : même boucle des deux côtés ;
- moyenne exponentielle : même boucle **et** même point de départ (règle 4).

Règles d'écriture à suivre dès l'étape 3 :
1. **Décider sur le score brut** : `score >= seuil`, jamais sur la probabilité. Un seuil de probabilité P se traduit une fois pour toutes
   en seuil de score, écrit en toutes lettres dans le code des deux côtés.
2. **Calculer les indicateurs avec des boucles simples compilées par `njit(error_model="numpy")`**, sans `fastmath` ni `parallel=True`, tout en
   `float64`, et recopier la même suite d'opérations en MQL5. Pas de `numpy.sum`, `numpy.mean`, `numpy.std`, ni de fenêtres glissantes de pandas
   dans ce qui sera porté. Sans `error_model="numpy"`, une division par zéro lève une exception en Python alors que MQL5 rend l'infini ou `NaN` et
   continue. Tester quand même le diviseur dans chaque indicateur, de la même façon des deux côtés.
3. **Recalculer chaque fenêtre en entier à chaque barre.** Une somme glissante (ajouter le nouveau, retirer l'ancien) dépend du jour où le
   calcul a commencé : le robot et le laboratoire ne commencent pas au même endroit.
4. **Moyenne exponentielle : même écriture (`e += k*(x-e)`) et même point de départ, obligatoire.** Le plus simple : la recalculer à chaque barre
   sur un nombre fixe de barres (10 fois la fenêtre, fonction `expo_fenetre` de `q4_chaines.py`) ; ou repartir à une heure fixe. **Aucune mise en
   route, même longue, ne garantit l'égalité** : quand le prix s'arrête, les deux calculs restent bloqués sur des bits différents.
5. **Exponentielle et logarithme : prendre les versions portables** (`fonctions_portables.py` et `FonctionsPortables.mqh`), pas `MathExp`,
   `MathLog`, `numpy.exp` ni `math.exp`. Éviter `MathPow`, `MathTanh`, sinus, cosinus, arctangente ; `x*x` au lieu d'une
   puissance, même au carré (`MathPow(a,2)` ne vaut `a*a` que si le 2 est écrit en toutes lettres).
6. **Arrondis** : `MathRound` éloigne les demis de zéro, Python les met au pair. Utiliser `arrondi_c` (dans `q3_fonctions.py`) ou `MathFloor`.
7. **Entiers** : diviser et prendre le reste seulement sur des nombres positifs. Tester le diviseur : une division entière par zéro arrête le robot.
8. **Valeur manquante** : la donner telle quelle à LightGBM (`NaN`) ; ne jamais lui donner d'infini, ni à l'entraînement ni ensuite. Pour la
   régression logistique et le réseau, refuser les entrées `NaN` avant le calcul. Écrire minimum et maximum avec `(a<b) ? a : b`, et tester `x != x`.
9. **Tout en `double`.** `MathSqrt` d'un `float` calcule en `float` : convertir d'abord en `double`.
10. **Catégories** : des petits numéros entiers (0, 1, 2...), jamais une date ou un identifiant.
11. **Avant livraison**, refaire l'essai de la question 2 avec le vrai modèle et ses vrais seuils : exiger zéro différence, et zéro avertissement de
    MetaEditor (un nombre tronqué ne donne qu'un avertissement).

Taille conseillée : jusqu'à 2 000 arbres de 63 feuilles, en tableaux (2,5 Mo de programme, environ 0,2 ms par prédiction).

Ce qui reste risqué :
- **Les données d'entrée.** Le modèle est exact, mais un indicateur qui change d'un seul bit au bord d'un seuil change de branche. Les prix du
  courtier, l'heure des barres et l'historique du robot doivent être les mêmes qu'au laboratoire ; ce n'est pas mesuré ici.
- **Les fonctions natives sur une autre machine.** Tout a tourné sur un seul processeur (Intel Xeon), sous Wine. `MathExp` et les autres
  pourraient donner d'autres derniers bits ailleurs ; les fonctions portables n'utilisent que des opérations de base et évitent ce doute.
- **Les indicateurs tout faits de MT5** (`iMA`, `iATR`...) n'ont pas pu être essayés : ils demandent un graphique avec des prix, et le testeur
  sans compte ne permet que les calculs. Règle prudente : ne pas s'en servir.
- **Les versions.** Un autre build de MT5, de LightGBM ou de numba peut changer un détail : relancer la commande **en entier** après chaque mise à
  jour. Son verdict juge maintenant 260 égalités nommées, fonctions et options de compilation comprises, et compte une mesure absente comme un échec.
- **numba avec plusieurs fils** (`parallel=True`) : non mesuré, donc interdit dans ce qui sera porté.

## 1. L'exportateur

`exporter.py` lit un modèle LightGBM en texte et écrit un morceau MQL5 autonome ; l'option `--gabarit` le colle dans un modèle de robot pour
donner **un seul** fichier `.mq5` (essayé avec un modèle de 300 arbres : 0 erreur, 0 avertissement).

    python3 -m labo.experiences.export_modele.exporter modele.txt robot.mq5 --gabarit gabarit.mq5 --forme tableaux

- Les variables catégorielles **se portent** : modèle « categories », 2 222 nœuds catégoriels, 0 différence. Condition : donner à LightGBM
  des numéros entiers, pas des catégories pandas.
- Les très grands numéros de catégorie se portent aussi (essayé jusqu'à 9 000 001), mais coûtent cher : 20 arbres de 15 feuilles donnent 41 Mo de
  source pour les deux écritures ensemble. À éviter.
- Refusés avec un message (chaque cas est réessayé par la commande) : plusieurs classes, feuilles linéaires, objectifs transformés (Poisson, racine,
  `cross_entropy_lambda`), catégories pandas, et un seuil égal à plus ou moins 1,797e308. Ce dernier cas arrive quand le modèle a été entraîné
  avec des infinis ou des nombres énormes : les remplacer par `NaN` avant l'entraînement.
- Un objectif fait maison est accepté ; il est traité comme une régression (sortie = score brut).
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
| très grandes catégories (jusqu'à 9 000 001) | 20 | 0 | 0 | - | - |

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

**Sûres (0 différence)** : `+ − × ÷` (division par zéro comprise ; aussi enchaînées : `a*b+c`, `a+b+c-b`, division par une constante), `MathSqrt`,
`MathAbs`, `MathFloor`, `MathCeil`, `MathMod` (= `numpy.fmod`), comparaisons, conversions entier vers réel et réel vers entier (coupe vers zéro),
`float` : conversion, addition, produit, quotient. Côté Python, numba est réglé avec `error_model="numpy"`. Exponentielle et logarithme portables :
0 différence entre MQL5 et Python.

**À éviter ou à entourer d'une marge** :

| Fonction | Différences avec numpy | avec numba | Remarque |
|---|---|---|---|
| `MathExp` | 48 727 | 5 390 | au plus 1 udp |
| `MathLog` | 2 633 | 1 550 | au plus 1 udp |
| `MathLog10` | 2 824 | 153 996 | au plus 2 udp |
| `MathPow` | 48 662 | 621 | au plus 1 udp |
| `MathPow(a,2)`, 2 dans une variable ou un paramètre | - | 366 | contre `a*a`, 1 udp ; avec 2 écrit en toutes lettres : 0 |
| `MathSqrt` d'un `float` | 958 313 | - | contre la racine en `double` ; égal à la racine `float32` ; `MathSqrt((double)f)` : 0 |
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
- Les options de compilation `/avx`, `/avx2`, `/avx512` et `/fast` (sans optimisation) ne changent aucun bit sur les huit opérations et les douze
  calculs en chaîne essayés. Par prudence, garder l'option normale (« X64 Regular »).
- Les fonctions portables restent précises : au plus 1 udp d'écart avec numpy (exponentielle : 109 687 valeurs ; logarithme : 40 824).

## 4. Calculs en chaîne

100 000 valeurs, trois séries : prix à deux décimales et rendements (fenêtres de 20 et 200), et une série difficile faite de zéros des deux signes, de
±1, de trous et d'infinis (fenêtres de 2 et 20). **Même suite d'opérations des deux côtés : 0 différence sur les douze calculs**, y compris écart-type,
score z, sommes glissantes et variation divisée par zéro. Condition : `njit(error_model="numpy")`. Avec `njit` tout court, le calcul de variation
lève `ZeroDivisionError` en Python sur la série difficile, alors que MQL5 finit.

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

- Sans différence sur les prix et les rendements : numba `np.mean`, `numpy.cumsum`, maximum et minimum glissants de pandas, `ewm(adjust=False)` contre
  l'écriture `k*x + (1-k)*e`, et `vector.Mean()` et `vector.Std()` de MQL5. Mais `vector.Mean()` change le signe du zéro sur la série difficile
  (3 862 valeurs, fenêtre 2). La boucle simple reste la règle.
- Ces écarts minuscules changent déjà des décisions : jusqu'à 3 sur 100 000 pour « le prix est au-dessus de sa moyenne ».
- **Départ du calcul.** Le même calcul commencé 50 000 valeurs plus tard : moyenne recalculée, 0 différence ; somme glissante, **toutes** les valeurs
  diffèrent et cela ne se corrige jamais ; moyenne exponentielle recalculée sur 10 fois la fenêtre, 0 différence. Cette dernière s'écarte de la moyenne
  exponentielle « sans fin » d'au plus 1,3e-7 sur des prix autour de 20 000.
- **Moyenne exponentielle « sans fin », départs différents** : 400 départs tirés au sort par cas, suivis pendant 60 fenêtres (calcul en Python).

| Série | Fenêtre | Bits identiques après (en fenêtres) : médiane, maximum | Départs encore différents après 30 fenêtres | Décisions « prix au-dessus de la moyenne » changées ensuite |
|---|---|---|---|---|
| prix avec longs arrêts | 5 | 14,4 ; pas rejoint en 60 | 185 sur 400 | 5 430 |
| prix avec longs arrêts | 20 | 14,6 ; pas rejoint en 60 | 167 | 21 613 |
| prix avec longs arrêts | 200 | 14,9 ; pas rejoint en 60 | 148 | 344 391 |
| prix avec longs arrêts | 1 000 | 14,3 ; 23,1 | 0 | 0 |
| prix calme (bouge une fois sur 50) | 5 | 11,2 ; 47,2 | 20 | 65 |
| prix calme | 20 à 1 000 | 11,7 à 13,5 ; 17,1 | 0 | 0 |
| prix à deux décimales | 5 à 1 000 | 13,2 à 14,8 ; 17,3 | 0 | 0 |
| rendements | 5 à 1 000 | 18,2 à 19,6 ; 23,1 | 0 | 0 |

  Les décisions changent parce que, quand le prix ne bouge plus, la moyenne s'arrête à un cheveu du prix : au-dessus d'un côté, égale ou en dessous de l'autre.

## 5. Limites et vitesse

Délai de compilation fixé à 280 secondes. Temps par prédiction en microsecondes : « en boucle » (prédictions à la suite) et « isolée » (médiane, mémoire
rapide du processeur vidée avant, comme un robot qui prédit une fois par minute). Machine partagée et chargée : les temps varient facilement de moitié.

| Arbres × feuilles | Tableaux : compilation | `.ex5` | en boucle | isolée | Si/sinon : compilation | `.ex5` | en boucle | isolée |
|---|---|---|---|---|---|---|---|---|
| 100 × 31 | 9 s | 0,07 Mo | 8,4 | 12 | 9 s | 0,13 Mo | 1,9 | 11 |
| 100 × 63 | 9 s | 0,13 Mo | 11,5 | 19 | 12 s | 0,25 Mo | 2,8 | 17 |
| 100 × 127 | 9 s | 0,26 Mo | 11,7 | 36 | 20 s | 0,50 Mo | 4,1 | 27 |
| 500 × 31 | 9 s | 0,32 Mo | 24 | 36 | 32 s | 0,62 Mo | 7,1 | 40 |
| 500 × 63 | 10 s | 0,64 Mo | 39 | 68 | 74 s | 1,23 Mo | 9,5 | 50 |
| 500 × 127 | 10 s | 1,27 Mo | 42 | 138 | 182 s | 2,37 Mo | 24 | 80 |
| 2000 × 31 | 11 s | 1,23 Mo | 79 | 106 | pas finie en 280 s | - | - | - |
| 2000 × 63 | 12 s | 2,50 Mo | 127 | 197 | non lancée | - | - | - |
| 2000 × 127 | 15 s | 5,05 Mo | 429 | 544 | non lancée | - | - | - |
| 5000 × 31 | 16 s | 3,05 Mo | 187 | 227 | non lancée | - | - | - |
| 5000 × 63 | 13 s | 6,23 Mo | 442 | 554 | non lancée | - | - | - |
| 5000 × 127 | 20 s | 12,62 Mo | 1032 | 1415 | non lancée | - | - | - |

- MetaEditor ne donne ni erreur ni avertissement sur ce qui se compile, et les scores sont égaux au bit près à toutes les tailles compilées.
- **Tableaux** : toutes les tailles passent, jusqu'à 635 000 feuilles (source de 39 Mo, 2,3 Go de mémoire pour MetaEditor).
- **Si/sinon** : plus rapide en boucle, mais de façon très variable : de 1,4 à 5,8 fois selon la taille et le passage (trois séries de mesures, machine
  chargée). En prédiction isolée, aucun avantage net : de 0,6 à 1,7 fois la vitesse des tableaux. La compilation devient vite trop longue : 74 à 90 s
  pour 31 500 feuilles ; vers 62 000 feuilles, elle dépasse 280 s dans cinq essais sur six (une fois 182 s). Les cinq tailles au-dessus n'ont pas été
  lancées.
- **Choix : les tableaux.** Même à la plus grande taille, une prédiction isolée prend 1,2 à 1,4 ms, négligeable pour une décision par minute.
  La limite conseillée (2 000 arbres de 63 feuilles) tient à la taille du source : 7,5 Mo, contre 15 Mo pour 2 000 × 127 et 39 Mo pour 5 000 × 127.

## 6. Autres modèles

200 000 vecteurs, 20 variables ; réseau à deux couches cachées de 16 et 8 neurones.

| Modèle | Score, même boucle numba | Score de la bibliothèque | µs par prédiction |
|---|---|---|---|
| régression logistique | 0 différence | 148 460 | 0,05 |
| réseau, activation redresseur | 0 | 159 903 | 0,50 |
| réseau, `MathTanh` | 105 831 | 160 039 | 0,83 |
| réseau, `tanh` portable | 0 | 165 407 | 1,33 |

- **Entrées limites** : 60 000 vecteurs de plus avec `NaN`, infinis, zéros signés et nombres extrêmes. Même boucle numba, tangente portable : 0 différence,
  pour le score et pour la probabilité. Attention : le réseau à redresseur transforme un `NaN` en 0 et rend un score d'allure normale ; il faut donc
  refuser les entrées manquantes avant le calcul.
- **Pourquoi la bibliothèque diffère** : elle multiplie les matrices avec un calcul vectorisé qui n'additionne pas dans l'ordre. L'écart reste sous
  1e-14 et n'a changé aucune décision « score positif » ici, mais rien ne le garantit.
- **Pourquoi `MathTanh` diffère** : la tangente hyperbolique n'est pas arrondie pareil (question 3).
- Règle : entraîner avec la bibliothèque, puis recalculer les scores du laboratoire avec la boucle simple de `q6_autres.py`.

## Ce qui a été lancé

Le JSON vient d'un seul passage complet de la commande unique, code corrigé, sans aucune réponse gardée d'avant : 48 minutes, code 0, MT5 build 6415.
Verdict : 260 égalités attendues, toutes tenues. Comparé au JSON d'avant la vérification, sur 2 378 valeurs communes (hors temps, mémoire et tailles
de `.ex5`), aucune mesure d'égalité ne change ; seules changent la taille des sources (le programme d'essai contient un contrôle de plus) et un message
d'échec de compilation. Chaque passage dans MT5 est limité à 280 secondes.

Essai du lanceur, à part : `python3 -m labo.experiences.export_modele.essai_simultane` (deux passages de même nom lancés en même temps, puis un
programme qui tronque un nombre) : code 0.

## Après la vérification

Un second ingénieur a attaqué ce travail avec ses propres programmes. Il a confirmé l'affirmation centrale (13 autres modèles, 0 score différent) et
trouvé huit défauts. Tous étaient fondés ; aucun n'a été rejeté.

| Défaut trouvé | Correction | Mesure après correction |
|---|---|---|
| D1. Le verdict final ne jugeait ni les fonctions sûres ni les options de compilation | Liste écrite de 260 égalités (`essais.mesures_attendues`) ; une mesure absente compte comme un échec ; les réponses gardées d'un ancien passage sont signalées | À chaque lancement, chaque mesure est abîmée puis effacée : 260 vues sur 260 dans les deux cas. Les quatre dégâts essayés par le vérificateur (`a + b`, `MathSqrt`, `MathMod`, moyenne en `/avx2`) sont maintenant vus |
| D2. « 30 fenêtres de mise en route suffisent » est faux | Promesse retirée ; point de départ commun obligatoire ; `expo_fenetre` ajouté | Encore différents après 30 fenêtres : jusqu'à 185 départs sur 400, avec des décisions changées ; `expo_fenetre` : 0 différence entre MQL5 et numba, et entre deux départs |
| D3. `njit` tout court lève une exception sur une division par zéro | `error_model="numpy"` dans la règle et dans toutes les boucles ; série difficile ajoutée | 12 calculs, 2 fenêtres, 0 différence ; `njit` tout court : `ZeroDivisionError` |
| D4. Numéros de catégorie à partir de 2 097 152 : scores faux en tableaux | La taille du tableau suit les données ; tout avertissement de MetaEditor est un échec | Nouveau modèle jusqu'à 9 000 001 : 0 différence sur 240 000 vecteurs, 0 avertissement ; un programme qui tronque 70 000 est bien refusé |
| D5. `MathPow(a,2)` rangé parmi les sûres | Retiré ; règle `x*x` | Exposant en paramètre : 366 différences sur 1 050 000 ; en toutes lettres : 0 |
| D6. Noms de fichiers fixes, hors du verrou | Numéro tiré au sort dans tous les noms, jeton relu à la fin, chaque passage n'efface que ses fichiers, modèles de taille toujours réentraînés, dossier de travail neuf | Deux passages de même nom lancés en même temps : 0 différence chacun, aucun fichier oublié |
| D7. `MathSqrt` d'un `float` calcule en `float` | Écrit dans les règles et le tableau | 958 313 différences avec la racine en `double`, 0 avec la racine `float32` |
| D8. Refus d'un seuil de −1,797e308 absent du rapport | Écrit ; message plus clair ; les sept refus sont réessayés à chaque lancement | 7 refus sur 7 |

Autres points repris :
- « Si/sinon 3 à 5 fois plus rapide en boucle » n'était pas stable : remplacé par les bornes de trois séries de mesures. De même, « pas finie
  vers 62 000 feuilles » dépend de la charge de la machine : une compilation de 63 500 feuilles a fini cette fois, en 182 s.
- Les entrées `NaN`, infinies et extrêmes n'avaient été essayées ni sur la régression logistique ni sur les réseaux : c'est fait.
- Toujours pas mesuré : un autre processeur, un autre build de MT5, `parallel=True`, les indicateurs tout faits de MT5, et les vraies données d'entrée.
