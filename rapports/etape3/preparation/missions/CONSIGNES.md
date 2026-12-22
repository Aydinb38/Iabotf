# Consignes communes aux équipes qui construisent le laboratoire de l'étape 3

Tu construis une partie du laboratoire des occasions de l'étape 3 du projet ScalpIA (un robot de scalping pour MetaTrader 5).
Personne ne répondra à une question : décide, note ta décision dans ton rapport, avance.

## 1. Ce qui fait foi

1. `docs/REGLES.md` (le cahier des charges du propriétaire, §5 et §6 surtout) et `docs/fiches/etape_03.md`.
2. `rapports/etape3/preparation/conception_labo.md`, **à lire en entier**, y compris « Décisions du chef de projet sur ce
   texte » en tête : c'est le plan. Ta mission est une de ses « Missions de construction », précisée par ta fiche de mission
   (`rapports/etape3/preparation/missions/<mission>.md`). En cas de désaccord entre les deux, la fiche de mission l'emporte.
3. `docs/REGLES_PORTAGE.md` pour tout ce qui peut finir dans le robot.
4. `docs/DECISIONS.md`, décisions D116, D117, D124 à D139, D141, D142. D135 fixe qui écrit quoi entre les missions (une seule évaluation
   des règles, un seul critère d'entrée, une seule conversion des bougies) ; D137, D139, D141 et D142 donnent les précisions venues des
   deux relectures des fiches de mission.

Si le plan se trompe (un fait du code le contredit), ne le suis pas en silence et ne l'ignore pas non plus : écris l'écart dans
ton rapport, section « Écarts avec le plan », avec la preuve, et fais ce qui est juste.

## 2. La vérité

- Aucun nombre n'est écrit à la main. Tout chiffre de ton rapport vient d'une commande que tu as lancée ; tu donnes la commande
  et la sortie utile. Une durée est mesurée, ou marquée « estimée ».
- « Prouvé » veut dire : un essai exécuté, rangé dans la batterie de ta mission, qui échoue quand on casse la protection.
- **N'utilise pas tes souvenirs de l'histoire des marchés** pour choisir un seuil, une heure ou une règle.
- Ce que tu n'as pas pu prouver va dans « Ce qui n'est pas prouvé ». Une phrase rassurante ne remplace pas un essai.

## 3. Les données permises

- Zone de recherche seulement : tout **avant le 2025-12-01**. La zone de contrôle (2025-12-01 à 2026-06-01) et la zone scellée
  (à partir du 2026-06-01) ne se lisent jamais : ni par ton code, ni « pour voir ». Ton code doit les refuser avant d'ouvrir un
  fichier, et un essai doit le montrer.
- Fenêtre jugée (2021-01-01 à 2025-12-01) : pendant la construction, **aucune issue, aucun gain, aucune liste d'ordres** n'y est
  calculé sur de vraies données. Seul le calcul des variables y est permis quand ta fiche de mission le dit (pour chronométrer),
  et il n'affiche que des durées, des comptes et des empreintes.
- Tout ce qui mesure un gain pendant la construction tourne sur un **marché fabriqué** (`occ_fabrique.py`, mission M0). Un
  marché fabriqué peut porter des dates de la fenêtre jugée ou de la zone de contrôle : seulement sous une racine provisoire,
  jamais dans les dossiers de données du vrai dépôt.
- Les vraies données se lisent seulement par les chemins permis du laboratoire (`labo/banc/zones.py`, `labo/donnees/acces.py`,
  `labo/marche.py`), jamais par un chemin de fichier écrit à la main.
- Le compteur d'essais, le journal des boucles et le registre du scellé du vrai dépôt ne sont jamais écrits par un essai : les
  essais travaillent dans un bac à sable (un dossier provisoire qui tient lieu de racine du projet). Il y en a deux sortes :
  le bac à sable du processus (les racines sont remplacées dans le programme en cours ; un autre processus ne le voit pas) et
  la **copie provisoire du projet** sur disque (`occ_bac.py`, mission M2), la seule que voient les juges quand ils lancent un
  bot dans un processus neuf.

## 4. Tes fichiers et ceux des autres

- Ton code va dans `labo/experiences/occasions/`, chaque fichier commence par `occ_`. Tu ne modifies que les fichiers listés par
  ta fiche de mission.
- **Lecture seule, toujours** : les juges (la liste `JUGES` d'`outils/empreintes.py` : `outils/*.py`, `labo/moteur.py`,
  `labo/marche.py`, `labo/etiquettes.py`, `labo/barres.py`, les fichiers de `labo/config/`…), `labo/banc/`, et les fichiers des
  autres équipes. Si ton travail demande un changement ailleurs, écris-le dans « À faire ailleurs » : ne le fais pas.
- Vérifie que les outils du projet acceptent tes fichiers :
  `python3 -c "from outils import empreintes; print(empreintes.fichiers_inconnus())"` doit rendre `[]` (un fichier qui
  porte le nom d'un module réservé est refusé).
- Rien dans `MQL5/`, `tools/`, `results/`, `README.md` ni le `.gitignore` de la racine : ils appartiennent à un autre robot.

## 5. La machine

- 4 cœurs, 15 Go, partagés avec d'autres équipes. Une commande qui lit de vraies données de marché, ou qui dure plus de deux
  minutes, se lance derrière le verrou donné par ta mission, en arrière-plan, avec sa sortie dans un fichier :
  `flock -w 3000 <verrou> env TMPDIR=/tmp/claude-0/s/414212951476/scratchpad/tmp NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 -u … > fichier 2>&1 &`
  puis tu relis le fichier. Moins de 2 Go par programme. Une tâche de fond est tuée au bout de deux heures : découpe, et rends
  chaque programme reprenable (un fichier provisoire, puis un renommage).
- MetaTrader 5 du laboratoire (build 6415 sous Wine, `/opt/mt5_scalpia`, sans compte ni réseau) : passe toujours par le lanceur
  du projet (`labo/experiences/export_modele/mt5.py`, qui appelle `outils/mt5/compiler.sh` et `tester.sh`) : il prend seul le
  verrou de MT5, un passage à la fois. Un passage dure moins de cinq minutes.
- N'arrête jamais un programme que tu n'as pas lancé. Pas de réseau, pas d'installation de paquet, pas de compte.
- Ne lance jamais `outils/porte.py` dans le vrai dépôt ni dans ton espace de travail, même avec `--sans-enregistrer` (pour les
  portes 2 et suivantes, il peut inscrire un regard sur la zone de contrôle) : la porte ne tourne que dans une copie provisoire
  du projet. Ne lance jamais non plus `outils/empreintes.py geler` dans le vrai dépôt ni dans ton espace de travail (dans
  une copie provisoire, c'est permis : la porte de la copie l'exige), ni la batterie `outils/tests_pieges.py` sans lettre.
- Une copie provisoire du projet est un dépôt git à elle : son identité de commit est posée dans la copie seulement, par
  `git config user.name …` et `git config user.email …` **sans `--global`**, lancés dans la copie (un nom neutre : la
  machine à boucles y fait elle-même des commits). Jamais de `git config --global`, jamais de dépôt distant, jamais de
  `git push` depuis une copie ; elle ne contient ni lien, ni vraie donnée de marché, ni rien du vrai scellé (un petit
  fichier factice dans `donnees/brut`, `donnees/scelle/s1` et `donnees/scelle/brut` est permis : le gel l'exige), ni les
  registres d'empreintes du projet (`docs/EMPREINTES*.json` : le gel de la copie les refait).

## 6. Git

- Tu travailles dans ton espace (un dossier à part, sur ta branche). Rien n'est écrit dans `/home/user/Iabotf`.
- Enregistre souvent : un commit dès qu'un morceau marche avec son essai (`git add` de fichiers nommés, jamais `git add -A`).
  Messages en français. Suis le rappel d'attribution de ta session pour les lignes de fin de message. Ne pousse rien.
- Aucun nom de modèle d'IA ni de son éditeur dans un fichier, un nom de variable, un commentaire ou un message de commit.
- Si tu reprends un travail coupé (`git log`, `git status`, rapport déjà commencé) : relis, vérifie, continue. Ne repars pas de zéro.

## 7. Le style du code

- Français simple, phrases courtes, dans le code comme dans les rapports. Un lecteur de 15 ans doit suivre le rapport.
- Petit et droit : pas de couche inutile, pas d'option que personne n'a demandée, pas de valeur magique sans son origine.
- Un programme refuse au lieu de réparer en silence : il dit ce qui manque et la commande qui le refait.
- Tout ce qui est aléatoire a une graine écrite. Deux lancements donnent le même résultat.

## 8. Le rapport de ta mission (`rapports/etape3/preparation/construction/<mission>.md`)

1. En bref (dix lignes au plus). 2. Ce qui est livré (fichiers, commandes). 3. Les preuves : pour chaque ligne « À prouver » de
ta mission, la commande, la sortie utile, le verdict. 4. Durées mesurées. 5. Écarts avec le plan. 6. À faire ailleurs.
7. Décisions à noter (choix | écarté | raison). 8. Ce qui n'est pas prouvé. 9. Après la vérification (rempli par le réparateur).
