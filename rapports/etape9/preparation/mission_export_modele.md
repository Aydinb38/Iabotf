# Mission « export » — porter un modèle d'IA dans un seul fichier MQL5, à l'identique

Préparation de l'étape 9, faite en avance pendant la fin de l'étape 1. Rien ici ne lit de données de marché : tout se fait sur
des nombres tirés au sort avec une graine écrite.

## Pourquoi
À l'étape 9, le robot sera UN seul fichier `ScalpIA.mq5`, avec le modèle d'IA « intégré dans le code » (aucun fichier à côté).
Le laboratoire calcule en Python ; le robot calculera en MQL5. Si les deux ne donnent pas exactement les mêmes décisions, tout ce
qui a été mesuré au laboratoire ne vaut plus pour le robot. Avant de choisir le modèle (étape 4) et ses indicateurs, il faut donc
savoir ce qui se porte à l'identique, ce qui ne se porte pas, et ce que cela coûte.

## Ton espace
Espace git : `/tmp/claude-0/s/414212951476/scratchpad/wt/export` (branche `prep/export`). Essais jetables :
`/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/export/`.
Tes fichiers : `labo/experiences/export_modele/` (code Python et sources MQL5 d'essai) et tes rapports
`rapports/etape9/preparation/export_modele.md` et `export_modele.json`. Rien d'autre.

MetaTrader 5 du laboratoire : build 6415 sous Wine, dans `/opt/mt5_scalpia`, piloté par les scripts de `outils/mt5/`
(`commun.sh`, `compiler.sh`, `tester.sh`) et par `outils/verif_mt5.py`, qui montre comment faire exécuter du code MQL5 par MT5 sans
compte et sans réseau, et comment relire ses fichiers de sortie. LIS ces fichiers, sers-t'en, mais ne les modifie pas (une autre
équipe y travaille) : s'il te manque un lanceur, écris le tien dans ton dossier en reprenant leur modèle (même préfixe Wine, même
verrou `/opt/mt5_scalpia/verrou`, mode portable, sans réseau). Chaque passage dans MT5 dure moins de cinq minutes : une autre équipe
peut en avoir besoin. N'arrête jamais un processus que tu n'as pas lancé.

## Questions (chacune reçoit une réponse mesurée par un essai exécuté dans le vrai MT5)
1. **Exportateur.** Écris `labo/experiences/export_modele/exporter.py` : il lit un modèle LightGBM enregistré en texte
   (classification à deux classes et régression, valeurs manquantes comprises) et écrit un morceau de code MQL5 autonome (tableaux
   et fonction de prédiction) qu'un script d'assemblage pourra coller dans un fichier `.mq5` unique. Deux écritures à comparer :
   (a) tableaux à plat parcourus par une boucle ; (b) code en `if / else` imbriqués. Dis si les variables catégorielles se portent.
2. **Égalité des prédictions.** Sur au moins 200 000 vecteurs d'entrée (tirés au sort, plus les cas limites : valeur exactement
   sur un seuil, juste au-dessus et juste au-dessous, +0 et −0, valeur manquante, infinis, très grands et très petits nombres), la
   sortie de MQL5 est-elle égale AU BIT PRÈS à celle de Python (score brut, puis probabilité) ? Sinon : l'écart le plus grand, sa
   cause (ordre d'addition des arbres, exponentielle), et l'écriture qui rend l'égalité exacte. Donne la règle de décision la plus
   sûre (par exemple comparer le score brut à un seuil, sans passer par la probabilité).
3. **Fonctions mathématiques.** Pour chaque opération utile aux indicateurs (`+ − × ÷`, `MathSqrt`, `MathLog`, `MathExp`,
   `MathPow`, `MathAbs`, `MathFloor`, `MathCeil`, `MathRound`, `fmod`, `MathMin`, `MathMax`, conversions entier ↔ réel, `float`
   contre `double`), compare MQL5 et Python (numpy et numba) sur au moins un million de valeurs : égal au bit près, ou écart en
   unités de dernière position. Rends deux listes : « sûres » (identiques) et « à éviter ou à entourer d'une marge ».
4. **Calculs en chaîne.** Moyenne mobile, écart-type mobile, moyenne exponentielle, somme cumulée, plus haut et plus bas glissants,
   sur 100 000 valeurs : mêmes résultats au bit près quand on écrit la même suite d'opérations des deux côtés ? Montre les pièges
   du côté Python (`numpy.sum` et `mean` n'additionnent pas dans l'ordre, fenêtres glissantes de pandas, options de numba comme
   `fastmath`) et donne la règle d'écriture qui garantit l'égalité (par exemple : boucles simples compilées par numba, mêmes
   opérations dans le même ordre, aucune somme vectorisée).
5. **Limites et vitesse.** Pour des modèles de 100, 500, 2 000 et 5 000 arbres de 31, 63 et 127 feuilles (entraînés sur des
   nombres au hasard : seule la taille compte) : le fichier se compile-t-il (durée, taille du `.ex5`, messages de MetaEditor) ?
   Combien de microsecondes par prédiction dans MT5, pour chaque écriture ? Quelle est la plus grande taille raisonnable ?
6. **Autres modèles.** Même question, plus vite, pour une régression logistique et un petit réseau de neurones (deux couches) :
   égalité au bit près ou non, et pourquoi.
7. **Conclusion pour le projet.** Une page : quel modèle et quels indicateurs peuvent être portés avec des décisions identiques ;
   quelles règles d'écriture le laboratoire doit suivre dès l'étape 3 ; ce qui reste risqué.

## Règles
- Chaque chiffre du rapport vient d'un essai exécuté, avec la commande. Une commande refait tout :
  `python3 -m labo.experiences.export_modele.essais` (elle dit clairement ce qu'elle saute si MT5 n'est pas installé).
- Graines écrites, résultats reproductibles. Aucun réglage chiffré caché.
- Français simple. Aucun nom de modèle de langage ni d'outil d'écriture dans les fichiers.
- Interdits : rien dans `MQL5/`, `tools/`, `results/`, `README.md` ni le `.gitignore` de la racine (autre robot) ; aucun juge
  modifié (`outils/`, `labo/*.py`, `labo/donnees/`, `labo/config/`) ; aucune donnée de marché ; aucun compte, mot de passe ni
  réseau ; aucun `git push`.
