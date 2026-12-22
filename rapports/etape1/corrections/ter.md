# Corrections « ter » — machine à boucles, compteur, comparaison, commande du score

Fichiers corrigés : `outils/boucle.py`, `outils/essais.py`, `outils/comparer.py`, `outils/interdits.py`, `outils/score.py` (commande
et notice), `outils/qualite_donnees.py`, familles de pièges A, B, F et J26.
`outils/stats.py` n'a pas changé : `labo/mesures/niveau_prudent.py` n'est donc pas à refaire.

**Comment les pièges ont été vérifiés** : le nouveau `tests_pieges.py` a été lancé sur une copie complète des juges d'avant
(commit 56e1454), puis sur les juges corrigés. Ratent sur l'ancien code : A45, A46, B17, B23, B24, B25, F10, F12, F35 à F39, J26
(et F11, par contrecoup de F10). Un seul nouveau piège passe déjà sur l'ancien code : A44, voir le point 4.

**Familles entières sur le code corrigé** : A 46/46, B 25/25 (25 minutes, machine chargée), F 39/39, J 26/26.
B24 a été durci après ce passage de B (banc de 1 000 variantes au lieu de 200) ; sa fonction a été relancée seule, sur les deux codes.
Les familles C, D, G et I n'ont pas été lancées (consigne).

## 1. Fiches des mois lues par le gardien — CORRIGÉE

- `qualite_donnees.controler` lit les fiches par `acces.meta_mois`. Un mois scellé ou de contrôle ne donne plus que ses comptes : ni
  prix ni spread. Le spread médian d'une année ne porte donc que sur ses mois de la zone de recherche ; une année sans aucun
  mois de recherche (2026) n'a plus de spread publié.
- Piège A46 (fiches fabriquées). Avant : spreads 2025 = 39 et 2026 = 88, faits avec les mois interdits. Après : 2025 = 1.
- **Reste** : le fichier `rapports/etape1/qualite_donnees.json` déjà publié contient encore l'ancien chiffre de 2026.

## 2. Deux programmes à la fois — CORRIGÉE

- `boucle._verrou` : l'ouverture entière et la fin de la fermeture (relecture, couronnement, git) se font sous un verrou. Les
  fichiers sont remplacés en entier (`essais.remplacer`), jamais écrits par morceaux.
- Fermeture ratée : le journal des essais n'est plus remis à son ancienne copie. `essais.retirer_couronnement` enlève la seule
  ligne écrite par cette fermeture. Pendant que git change de branche, le compteur des essais est verrouillé lui aussi.
- Le verrou des essais porte maintenant sur `rapports/` : git peut effacer puis refaire `rapports/essais/`.
- Trouvé en route : deux tours de la même étape jugés contre le même champion pouvaient être gardés tous les deux, le second
  effaçant le premier sans l'avoir battu. Si le champion change pendant un jugement, la fermeture est maintenant refusée.

| Piège | avant | après |
|---|---|---|
| F35 quatre programmes, 48 tours ouverts et fermés | 6 tours restent sur 48 | 48 |
| F36 essais inscrits pendant trois fermetures ratées | 169 gardés sur 450 | 450 |
| F37 le champion change pendant un jugement | effacé sans avoir été battu | fermeture refusée |

## 3. Commande du score — CORRIGÉE

- `score.main` demande `essais.etape_du_tour` avant de calculer. Sans tour qui permette de trancher : refus, code 4, aucun calcul. Sinon
  l'essai, le regard de contrôle et le rapport portent l'étape du tour ouvert.
- La notice disait déjà quelles colonnes sont obligatoires (équipe « silence ») : rien d'ajouté.
- Piège A45. Avant : le calcul était fait, puis la commande plantait.

## 4. Levier par indice (D065) — CORRIGÉE

- `score.levier_du_compte` et `levier_de_taille` relues : justes, inchangées. Le défaut était dans la commande, qui jugeait tout à 20.
- Option `--indice` : le levier du juge est celui de l'indice, écrit dans le rapport (`indice`, `levier_max`). Sans elle : 20.
- Piège A44 : les 14 indices et les symboles du laboratoire ; indice inconnu et fiches douteuses = erreur ; exposition de 15 refusée
  sur HK50, acceptée sur NAS100. **Il passe aussi sur l'ancien code** : il garde des fonctions déjà justes. C'est A45 (la commande) qui
  ratait. Un indice inconnu lève `KeyError`, une fiche douteuse `ValueError`.

## 5. Regard de contrôle refait un autre jour — CORRIGÉE

- `boucle.compte_essais` : la même liste rejugée dans le même tour (même étape) compte pour un seul regard, quel que soit le jour ou
  la phrase du motif. Le registre du gardien garde toutes ses lignes.
- Toute autre lecture compte comme avant, y compris hors de la boucle : là, la liste n'est pas nommée, on ne peut rien réunir.
- Piège F38 : regards comptés 1, 3, 7, 9, 11 avant ; 1, 2, 2, 3, 5 après.
- **Limite** : deux contrôles de stabilité du même champion comptent toujours deux fois. Le piège G14 l'exige.

## 6. « AMÉLIORÉ » aux étapes 1, 9, 10, 11 — CORRIGÉE

- `boucle fermer --juge "outils/….py ses arguments"` : la machine lance elle-même le juge (`_lancer_juge`). Il faut à la fois un code de
  retour 0, un rapport écrit pendant ce lancement à l'endroit donné par `--rapport`, et le bon mot dans ce rapport.
- La liste `JUGES_LANCES` dit quel champ lire pour chaque juge : le code seul ne suffit pas, car `verdict_final.py` rend 0 même pour
  « NON VALIDÉ ». Les commandes qui ne jugent pas sont refusées (`essais.py`, `boucle.py`, `comparer.py`...).
- Un juge différent de celui du gel est refusé. Ce qu'il a dit est gardé dans `rapports/boucles/juges/tNNN.json` et dans le tour (`juge_lance`).
- F12 réécrit : il consacrait le défaut (un fichier écrit à la main passait). Huit tricheries refusées ; un vrai juge lancé qui dit
  « bon » passe.
- **Limite** : les arguments restent libres (par exemple un seul symbole pour `calibrer_moteur.py`). Ils sont inscrits au tour.

## 7. Le compte des variantes ne repart jamais à zéro (T201, D071) — CORRIGÉE

- `essais.nombre_variantes` et la correction donnée au comparateur comptent toute l'étape, couronnements ou non.
- B17 et B23 consacraient la remise à zéro : réécrits. B24 : un petit progrès vrai est couronné, puis les trois meilleures d'un banc
  de 1 000 variantes de bruit se présentent. Avant : 7 étapes sur 30 en couronnent une. Après : 0 sur 30.

Prix en puissance : part des vrais progrès reconnus à la 2ᵉ comparaison d'une étape, pour une idée choisie parmi 8 (300 tirages
par case, gains du jour normaux de 0,4 %). La première colonne est l'ancien compte, remis à zéro.

| Journées | Avantage par jour, en écarts-types | 8 | 58 | 208 | 1 008 variantes |
|---|---|---|---|---|---|
| 300 | 0,20 | 45 % | 22 % | 12 % | 5 % |
| 300 | 0,30 | 89 % | 69 % | 54 % | 35 % |
| 300 | 0,40 | 100 % | 96 % | 91 % | 78 % |
| 1 250 | 0,10 | 59 % | 37 % | 23 % | 12 % |
| 1 250 | 0,15 | 98 % | 89 % | 80 % | 67 % |

Le prix est réel : sur 300 journées, un gros banc fait perdre à peu près la moitié des progrès moyens. Ce qui aide : des périodes longues
et des bancs courts. Un banc de 1 000 réglages se paie jusqu'à la fin de l'étape.

## 8. Pertes rares (T202, D072) — CORRIGÉE

`comparer._pertes_rares` : la comparaison reste inscrite (rang, essai) et ses mesures sont rendues, mais la décision est « indeterminee »,
départage compris, avec sa raison, dans deux cas :

1. le candidat ou le champion a moins de **5 journées de pertes équivalentes** (`JOURNEES_DE_PERTE_MIN`) ;
2. l'écart candidat − champion a moins de 5 journées équivalentes où le candidat perd face au champion, **et** son avance totale ne
   dépasse pas **15 stops** (`AVANCE_MIN_EN_STOPS`).

**Pourquoi des journées équivalentes** : (Σ pertes)² / Σ pertes², sur les trades perdants de chaque journée. Compter les journées au
gain négatif refuserait des stratégies honnêtes qui perdent souvent mais finissent rarement un jour dans le rouge. Et dix pertes de
poussière ne remplacent pas un vrai stop.

**Pourquoi la règle 2** (elle va plus loin que la demande) : un scalpeur à pertes rares AJOUTÉ à un champion ordinaire a beaucoup de
journées de pertes, celles du champion. La règle 1 ne le voit pas, et l'erreur est la même.

Part des étapes de bruit (20 tours × 8 variantes) avec un faux progrès, au test du score. 400 étapes par case, 200 pour le module.
« Liées » : corrélation de 0,3 d'une journée à la suivante. 10 trades par jour.

| Gagnants | Journées | Champion sans trade : sans garde (liées) | avec garde | Module ajouté : sans garde (liées) | avec garde |
|---|---|---|---|---|---|
| 99,5 % | 100 | 63,7 % (64,2 %) | 0 % | 59 % (72 %) | 0 % |
| 99,5 % | 150 | 7,8 % (10 %) | 0 % | 12,5 % (11 %) | 0 % |
| 99,5 % | 200 | 5,5 % (3,2 %) | 0 % | 4,5 % (4 %) | 0 % |
| 99,5 % | 300 | 0 % (0 %) | 0 % | 0 % (0 %) | 0 % |
| 99 % | 100 | 2 % (1,8 %) | 0 % | 1 % (1,5 %) | 0 % |
| 99 % | 150 à 300 | 0 à 0,5 % | 0 à 0,5 % | 0 à 0,5 % | 0 à 0,5 % |
| 99 % | 500 | 2,8 % (2,5 %) | 2,8 % (2,5 %) | non mesuré | non mesuré |
| 98 % | 100 à 500 | 0 à 4 % | 0 à 4 % | non mesuré | non mesuré |

Autres cas mesurés :
- champion de même loi que le candidat (98 % à 99,5 %, 100 à 500 journées) : 4 % au plus, avec ou sans garde ;
- 200 variantes par tour, 100 journées, liées : 100 % à 99,5 % de gagnants et 75,5 % à 99,2 %, ramenés à 0 % ;
- module à 99,7 % et 99,8 % : jusqu'à 100 % sans garde, 0 % avec. Avec 200 variantes : jusqu'à 100 %, ramené à 0 %.

La case « 99,5 %, 500 journées liées, champion sans trade » de la table à 400 étapes n'a pas été menée au bout ; un premier passage de
100 étapes y donnait 0 %.

**Choix des seuils.** Dans ces tables, 2 journées suffisent déjà contre un champion sans trade. 5 laisse une marge et ne coûte presque
rien. Pour l'avance, 5, 8, 10 et 12 stops laissent passer jusqu'à 83 %, 32,5 %, 12 % et 4 % ; 15 est le premier à 0,5 % au plus partout.

**Puissance restante** (une comparaison, une variante, 400 tirages ; avantage en petits gains par jour, un trade gagnant = 1) :

| Avantage | Gagnants | 100 j | 150 j | 200 j | 300 j | 500 j | 1 000 j |
|---|---|---|---|---|---|---|---|
| 5 | 98 % | 36 → 36 % | 58 → 58 % | 70 → 70 % | 90 → 90 % | 99 → 99 % | 100 → 100 % |
| 5 | 99 % | 7 → 5 % | 22 → 22 % | 36 → 36 % | 60 → 60 % | 83 → 83 % | 99 → 99 % |
| 5 | 99,5 % | 0,8 → 0 % | 0,2 → 0 % | 8 → 5 % | 28 → 28 % | 52 → 52 % | non mesuré |
| 3 | 99,5 % | 1 → 0 % | 0,5 → 0 % | 0,8 → 0 % | 11 → 10,5 % | 22 → 22 % | 48 → 48 % |

(sans garde → avec garde.) La garde ne coûte presque rien : avant 200 journées, un scalpeur à 99,5 % n'était de toute façon pas
reconnaissable. **Pour ce genre de stratégie, il faut au moins 300 journées, mieux 1 000.**

- Piège B25 au vrai juge, avec des listes d'ordres. Avant : 4/12, 6/12 (pertes en grappes), 12/12 (module) étapes avec un faux progrès.
  Après : 0/12 partout, et 10 vrais avantages reconnus sur 10 à 300 journées.
- Progrès honnêtes revérifiés à part avec des listes fabriquées : moitié des pertes évitées, un quart des trades en moins, départage par
  petits trades ajoutés. Tous sont encore acceptés.
- **Conséquence** : un champion qui a trop peu de pertes ne peut plus être remplacé sur cette période (D072). Il faut l'allonger.
- **Limite** : la puissance d'un module ajouté à un champion n'a pas été mesurée. La règle 2 suppose un stop connu, ce que le juge exige déjà.

## 9. Reculs annoncés à l'ouverture (D071) — CORRIGÉE

- `boucle ouvrir --reculs-acceptes "…"` : la phrase doit nommer la mesure (« moins de trades », `win_rate`, « perte maximale »...) et dire
  pourquoi. Elle est gardée dans `reculs_annonces`. L'option disparaît de `fermer`.
- Un recul non annoncé, ou d'une autre mesure, ferme le tour « RIEN DE MIEUX » même si « AMÉLIORÉ » est demandé ; la raison est dans
  `raison_de_la_fermeture`. Sans branche, il faut d'abord annuler ses changements, comme pour tout échec.
- La liste est marquée « recul non annoncé » : elle ne peut pas revenir dans un autre tour qui l'annoncerait, cette fois, en
  connaissant le résultat. Une comparaison déjà vue avant l'ouverture du tour ne donne pas droit à une annonce non plus.
- F10 réécrit : il consacrait l'acceptation après coup. F23 et F27 adaptés (annonce à l'ouverture), sans rien perdre de ce qu'ils vérifient.

## 10. Une comparaison ne compte que par la machine (S06/T108) — CORRIGÉE

- Écrit en tête de `outils/comparer.py`. Le tour inscrit la période sur laquelle le champion avait été jugé : `champion_battu.periode`.
- Piège F39. La vérification par la porte est à faire ailleurs.

## 11. Pertes encore ouvertes à la fin, en part de l'exposition — CORRIGÉE

- `interdits.controler` : la règle en nombre ne bouge pas. S'y ajoute la part de l'exposition (`PART_OUVERTES_FIN`), à partir de trois positions.
- Mesure : 20 000 listes honnêtes tirées au sort par ligne, 300 à 10 000 ordres, chaque position de la fin perdante une fois sur deux.

| Listes accusées à tort | ancienne règle | nouvelle |
|---|---|---|
| au plus 2 positions ouvertes à la fin, toutes tailles | 0 % | 0 % |
| au plus 4 ou 8, tailles égales ou variables (écart-type du log 0,5) | 4,2 à 18,3 % | les mêmes, aucune de plus |
| au plus 4, tailles très variables (1,0) | 4,10 % | 4,12 % (5 listes sur 20 000) |
| au plus 8, tailles très variables (1,0) | 18,38 % | 18,48 % (20 listes sur 20 000) |

  Les accusations n'augmentent donc que pour des tailles très inégales, d'au plus 0,1 point. Le taux de base vient de l'ancienne règle, qui
  refuse déjà plus de deux positions laissées en perte.
- Piège J26 : huit positions perdantes ouvertes, noyées dans 9 000 ordres poussières. Avant : acceptées. Après : refusées.

## Changements d'interface

- `boucle.cmd_ouvrir` lit `reculs_acceptes` (facultatif) ; nouveau champ `reculs_annonces`. `boucle.cmd_fermer` ignore `reculs_acceptes` et lit
  `juge` (étapes 1, 9, 10, 11). `boucle._preuve_sans_score` n'existe plus.
- Un tour demandé « AMÉLIORÉ » peut se fermer « RIEN DE MIEUX » avec le code 0 : **relire le verdict dans le journal**.
- Nouveaux champs du tour : `raison_de_la_fermeture`, `juge_lance`, `champion_battu.periode`. Nouvelle décision dans `jugements` : « recul non annoncé ».
- `essais.nombre_variantes(etape)` : le paramètre `depuis_champion` disparaît, et `depuis_le_dernier_champion` dans la commande `variantes`. Les repères
  de champion n'ont plus `remise_a_zero`. Nouvelles fonctions : `essais.remplacer`, `essais.retirer_couronnement`.
- `comparer.comparer` : nouvelle raison d'« indeterminee » (pertes rares) et champ `journees_de_perte`.
- `score.py` : option `--indice`, champs `indice` et `levier_max`, code 4 sans tour ouvert.

## À faire ailleurs

- **`labo/banc/tour_etape2.py`** (équipe du banc) : passer `reculs_acceptes` à `cmd_ouvrir` (aujourd'hui, la phrase n'est écrite que dans
  `sans_branche`, donc tout recul ferme le tour en échec) ; retirer l'acceptation après coup (`_acceptation_apres_coup`,
  `reculs_acceptes_apres_coup`) ; après la fermeture, prendre le verdict du journal, car le rapport écrit celui qui a été demandé.
  Adapter `labo/banc/essais_banc.py`, lignes 440 à 460 et 607 (cette phrase ne nomme aucune mesure : elle sera refusée).
- **Portes** (`outils/porte.py`) : contrôler que `champion_battu.periode` couvre les mêmes journées que `periode` ; ne croire une comparaison que si elle
  est au journal des boucles (pièces `ia_contre_sans_ia.json` et `challenger.json`) ; relire `juge_lance` pour les tours « AMÉLIORÉ » sans liste.
- **Portes, verdict, banc** : appeler `score.calculer(..., levier_max=score.levier_du_compte(indice))`. Sans cela, ils jugent à 20 des indices à 10.
- **Famille G** : à relancer à la réunion. D'après la lecture, G15 et G16 gardent leurs décisions ; ils n'ont pas été lancés.
- **Chef de projet** : relancer `outils/qualite_donnees.py` (il lit de vraies données) pour retirer le spread de 2026 du rapport publié.
- **À décider** : `qualite_donnees.analyser_mois` lit directement les fichiers de prix des mois de contrôle, sans regard déclaré. C'était
  déjà le cas et hors de la mission.
- **S'attendre à** : un compte des variantes plus grand pour toute l'étape 2 (D073 compris), donc une étape plus sévère après de gros bancs.

## Décisions à noter dans docs/DECISIONS.md

- Pertes rares : au moins 5 journées de pertes équivalentes pour le candidat et le champion ; sinon « indéterminée ».
- Pertes rares, écart : sans 5 journées équivalentes perdues face au champion, il faut une avance de plus de 15 stops.
- Une liste écartée pour un recul non annoncé ne peut pas être représentée dans un autre tour de la même étape.
- Une fermeture est refusée si le champion a changé pendant le jugement.
- La même liste rejugée dans le même tour ne compte que pour un regard sur la zone de contrôle.
- Pertes ouvertes à la fin : la part de l'exposition compte à partir de trois positions.
