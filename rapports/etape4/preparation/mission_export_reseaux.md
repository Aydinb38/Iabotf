# Mission « réseaux » — quels réseaux de neurones et quels modèles de séquences le robot peut-il porter à l'identique ?

Préparation de l'étape 4, faite en avance pendant la fin de l'étape 1. Rien ici ne lit de données de marché : tout se fait sur
des nombres tirés au sort avec une graine écrite. Aucun gain, aucun trade, aucun score.

## Pourquoi

La fiche de l'étape 4 (`docs/fiches/etape_04.md`) demande de comparer plusieurs familles de modèles : arbres boostés, réseaux de
neurones de tailles variées, modèles de séquences, ensembles de modèles. Le robot final est UN seul fichier `ScalpIA.mq5`, modèle
compris, qui tourne seul dans MT5. Décision D094 : le modèle sera choisi parmi les familles qui se portent **à l'identique**
(mêmes décisions au laboratoire et dans le robot).

La préparation de l'étape 9 (`rapports/etape9/preparation/export_modele.md`, règles dans `docs/REGLES_PORTAGE.md`, à lire en
entier) a prouvé l'égalité au bit près pour LightGBM, une régression logistique et un petit réseau à deux couches. Il reste à
savoir, avant l'étape 4 : jusqu'à quelle taille de réseau, quels modèles de séquences, quels ensembles ; si la voie ONNX de MT5
vaut mieux ; et avec quel outil on entraîne ces modèles ici (aucune bibliothèque de réseaux profonds n'est installée).

## Ton espace

Espace git : `/tmp/claude-0/s/414212951476/scratchpad/wt/reseaux` (branche `prep/reseaux`). Essais jetables :
`/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/reseaux/`.
Tes fichiers : `labo/experiences/export_reseaux/` (code Python, sources MQL5 d'essai) et tes rapports
`rapports/etape4/preparation/export_reseaux.md` et `export_reseaux.json`. Rien d'autre.

À lire et à réutiliser sans les modifier : `labo/experiences/export_modele/` (le lanceur `mt5.py`, `fonctions_portables.py`,
`FonctionsPortables.mqh`, `q6_autres.py`, et `essais.py` pour la méthode : égalités nommées, contre-épreuve, verdict).
MetaTrader 5 du laboratoire : build 6415 sous Wine, dans `/opt/mt5_scalpia`, sans compte ni réseau, verrou
`/opt/mt5_scalpia/verrou` (pris par le lanceur). Chaque passage dans MT5 dure moins de cinq minutes : d'autres équipes s'en
servent. N'arrête jamais un processus que tu n'as pas lancé.

## Questions (chacune reçoit une réponse mesurée par un essai exécuté dans le vrai MT5)

1. **Réseaux à couches.** De 1 à 6 couches cachées, de 8 à 256 neurones par couche ; activations ReLU, ReLU à fuite, tanh et
   sigmoïde (écrites avec l'exponentielle portable). Référence du laboratoire : sa propre boucle (boucles simples, additions dans
   un ordre fixe, tout en `float64`). Jumeau MQL5 écrit par un exportateur (poids en tableaux dans le fichier). Égalité au bit
   près du score brut sur au moins 200 000 vecteurs, cas limites compris (zéros, valeurs énormes et minuscules). Pour chaque
   taille : durée de compilation, taille du programme, microsecondes par prédiction dans MT5. Plus grande taille raisonnable.
2. **Normalisation.** Moyenne et écart-type (ou médiane et écart entre quartiles, avec écrêtage) appris sur l'entraînement seul
   et écrits en constantes dans le fichier : les entrées normalisées sont-elles égales au bit près ? Écris la règle pour une
   valeur manquante (un réseau ne reçoit jamais de `NaN`) : la même des deux côtés.
3. **Modèles de séquences.** Cellule GRU, cellule LSTM, convolutions à une dimension (avec dilatations), et un petit bloc
   d'attention si c'est faisable. Entrée : une fenêtre de T pas (16 à 128) × F variables (8 à 64), recalculée en entier à chaque
   bougie (aucun état gardé d'une bougie à l'autre : le robot doit pouvoir démarrer à n'importe quelle heure). Boucle du
   laboratoire contre jumeau MQL5 : égalité au bit près, microsecondes par prédiction, taille. Dis lesquels sont portables, et
   à quel prix.
4. **Ensembles.** Moyenne ou vote de plusieurs modèles (arbres et réseau) : avec un ordre d'addition fixe, l'égalité tient-elle ?
5. **La voie ONNX.** MT5 sait exécuter un modèle ONNX. Peut-on le mettre DANS le source `.mq5` unique, sous forme d'un tableau
   d'octets (aucun fichier à côté), le charger et l'exécuter sans compte ? Ses sorties (simple précision) sont-elles égales au
   bit près à celles d'`onnxruntime` en Python sur les mêmes entrées, pour un modèle LightGBM converti, un réseau à couches et
   un GRU ? Sinon : plus grand écart, et part des décisions qui changent à un seuil. Durée de compilation, taille,
   microsecondes par prédiction. Conclusion : boucle écrite à la main ou ONNX, et pour quelle famille.
6. **L'outil d'entraînement.** Mesure ce qui est possible ici :
   (a) scikit-learn (déjà installé) pour un réseau à couches : durée d'entraînement sur 2 millions de lignes × 60 variables ;
   (b) une bibliothèque de réseaux profonds pour processeur seul, installée dans un environnement à part du dossier d'essais
       (`python3 -m venv --system-site-packages …/essais/reseaux/env`), depuis l'index officiel des paquets Python seulement,
       sans compte ni paiement, moins de 1,5 Go installés. Si le réseau refuse le téléchargement, ne contourne pas : écris-le
       et essaie une bibliothèque plus légère, puis arrête cette branche. Mesure alors l'entraînement d'un petit GRU et d'un
       réseau à convolutions sur une taille réaliste (500 000 séquences de 64 pas × 32 variables), sur 2 fils ;
   (c) le passage des poids appris (simple précision) dans la boucle portable (double précision) : au laboratoire comme dans le
       robot, c'est TOUJOURS la boucle portable qui décide, jamais la bibliothèque. Montre l'écart entre les deux (attendu :
       le bruit de la simple précision) et dis pourquoi il est sans conséquence.
   Écris `labo/experiences/export_reseaux/installer.sh`, qui refait l'environnement (la machine peut être remplacée).
7. **Conclusion pour l'étape 4.** Une page : quelles familles peuvent entrer dans la comparaison (portables à l'identique),
   jusqu'à quelle taille, en combien de temps elles s'entraînent ici ; les règles à ajouter à `docs/REGLES_PORTAGE.md` ; ce qui
   reste risqué.

## Règles

- Chaque chiffre du rapport vient d'un essai exécuté, avec la commande. Une commande refait tout :
  `python3 -m labo.experiences.export_reseaux.essais`. Elle dit clairement ce qu'elle saute si la bibliothèque facultative du
  point 6 manque ; pour les égalités dans MT5, une mesure absente est un échec.
- Contre-épreuve à chaque lancement : une opération changée exprès d'un côté doit être vue.
- Graines écrites, résultats reproductibles. Aucun réglage chiffré caché.
- Les règles de `docs/REGLES_PORTAGE.md` s'appliquent. Si l'une d'elles te gêne, mesure et dis-le : ne la contourne pas en silence.
- Mesures d'entraînement lourdes : derrière le verrou `lourd2.lock`, 2 fils au plus, moins de dix minutes chacune, en arrière-plan.
- Français simple. Aucun nom de modèle de langage ni d'outil d'écriture dans les fichiers ou les messages de commit.
- Interdits : rien dans `MQL5/`, `tools/`, `results/`, `README.md` ni le `.gitignore` de la racine (autre robot) ; aucun juge
  ni code d'une autre équipe modifié (`outils/`, `labo/*.py`, `labo/donnees/`, `labo/config/`, `labo/banc/`, `labo/portable/`,
  `labo/experiences/export_modele/`) ; aucune donnée de marché ; aucun compte ni mot de passe ; aucun autre téléchargement
  que celui du point 6 (b) ; aucun fichier du système modifié ; aucun `git push`.
