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

*Repris depuis : voir « Après la contre-vérification », à la fin. En cas de différence, c'est la fin qui vaut.*

- `boucle.compte_essais` : la même liste rejugée dans le même tour (même étape) compte pour un seul regard, quel que soit le jour ou
  la phrase du motif. Le registre du gardien garde toutes ses lignes.
- Toute autre lecture compte comme avant, y compris hors de la boucle : là, la liste n'est pas nommée, on ne peut rien réunir.
- Piège F38 : regards comptés 1, 3, 7, 9, 11 avant ; 1, 2, 2, 3, 5 après.
- **Limite** : deux contrôles de stabilité du même champion comptent toujours deux fois. Le piège G14 l'exige.

## 6. « AMÉLIORÉ » aux étapes 1, 9, 10, 11 — CORRIGÉE

*Repris depuis : voir « Après la contre-vérification », à la fin. En cas de différence, c'est la fin qui vaut.*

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

*Repris depuis : voir « Après la contre-vérification », à la fin. En cas de différence, c'est la fin qui vaut.*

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
| 99,5 % | 500 | 0 % (0,5 %) | 0 % (0,5 %) | non mesuré | non mesuré |
| 99 % | 100 | 2 % (1,8 %) | 0 % | 1 % (1,5 %) | 0 % |
| 99 % | 150 à 300 | 0 à 0,5 % | 0 à 0,5 % | 0 à 0,5 % | 0 à 0,5 % |
| 99 % | 500 | 2,8 % (2,5 %) | 2,8 % (2,5 %) | non mesuré | non mesuré |
| 98 % | 100 à 500 | 0 à 4 % | 0 à 4 % | non mesuré | non mesuré |

Autres cas mesurés :
- champion de même loi que le candidat (98 % à 99,5 %, 100 à 500 journées) : 4 % au plus, avec ou sans garde ;
- 200 variantes par tour, 100 journées, liées : 100 % à 99,5 % de gagnants et 75,5 % à 99,2 %, ramenés à 0 % ;
- module à 99,7 % et 99,8 % : jusqu'à 100 % sans garde, 0 % avec. Avec 200 variantes : jusqu'à 100 %, ramené à 0 %.

**Choix des seuils.** Dans ces tables, 2 journées suffisent déjà contre un champion sans trade. 5 laisse une marge et ne coûte presque
rien. Pour l'avance, 5, 8, 10 et 12 stops laissent passer jusqu'à 100 %, 32,5 %, 12 % et 4 % ; 15 est le premier à 0,5 % au plus partout.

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

*Repris depuis : voir « Après la contre-vérification », à la fin. En cas de différence, c'est la fin qui vaut.*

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

## Après la contre-vérification

Le contre-vérificateur a classé les points 5, 6, 8 et 9 « partiels » et a trouvé onze défauts (V1 à V11). Tous sont fondés : aucun n'est écarté.
Dix sont corrigés ; V8 est une décision du chef de projet. Aucun seuil existant n'a bougé, `stats.py` non plus.

**Comment les nouveaux pièges ont été vérifiés** : le nouveau `tests_pieges.py` a été lancé sur une copie des juges de a40f0be. Y ratent :
A44, B26, F10, F12, F40, F41, F42, J27 (et F11, par contrecoup de F10). Tous sont attrapés sur le code corrigé.

**Familles entières sur le code corrigé** : A 46/46, B 26/26 (20 minutes), F 42/42, J 27/27. C, D, G et I n'ont pas été lancées (consigne).

### V1 (point 8). Petites pertes fréquentes, stop entier jamais vu — CORRIGÉ

La garde comptait des journées de pertes. Une stratégie à 29,8 % de petites pertes et 0,2 % de stops entiers en a beaucoup, et son vrai
risque n'a pas été vu. Nouvelle mesure : les **stops entiers équivalents**, Σ (perte / stop)². Il en faut 5 (`STOPS_ENTIERS_MIN`), pour le
candidat et pour l'écart avec le champion, sauf avance de plus de 15 stops (seuil inchangé).

- Le stop est la plus grande perte possible si tous les stops ouverts ensemble sont touchés : couper un ordre en dix n'aide pas. Pour
  l'écart, c'est celui de ce que le candidat a en plus : ses ordres nouveaux et le surplus de taille des ordres communs (`_ajoute`). S'il a
  seulement retiré ou réduit des ordres, cette mesure ne s'applique pas.
- La formule proposée par le contre-vérificateur (Σ pertes / stop ≥ 5) ne suffit pas, voir la colonne « somme ».

Part des étapes de bruit (20 tours × 8 variantes, espérance nulle, 60 étapes par case) avec un faux progrès, champion sans trade :

| Petites pertes / stops | Journées | a40f0be | somme ≥ 5 | retenu |
|---|---|---|---|---|
| 29,8 % / 0,20 % | 100 ; 150 ; 300 ; 500 | 100 ; 100 ; 37 ; 2 % | 0 ; 0 ; 0 ; 2 % | 0 % partout |
| 39,8 % / 0,20 % | 100 ; 150 ; 300 ; 500 | 100 ; 98 ; 20 ; 0 % | 0 ; 98 ; 20 ; 0 % | 0 % partout |
| 44,9 % / 0,11 % | 100 ; 150 ; 300 ; 500 | 92 ; 100 ; 100 ; 52 % | 13 ; 100 ; 100 ; 52 % | 0 % partout |
| 47,0 % / 0,08 % | 100 ; 150 ; 300 ; 500 | 47 ; 72 ; 80 ; 65 % | 47 ; 72 ; 80 ; 65 % | 0 % partout |

Dix lois, trois champions et quatre durées ont été essayés (120 cases). Avec la règle retenue, 118 cases sont à 5 % au plus. Les deux
autres (12 % et 7 %, 29 % / 1 %, 500 journées) venaient du petit nombre d'étapes : refaites avec 400 étapes, 1,8 % et 1,5 %.

Puissance (une comparaison, une variante, 200 tirages, avantage de 5 petits gains par jour), a40f0be → maintenant :

| Petites pertes / stops | 100 j | 150 j | 300 j | 500 j |
|---|---|---|---|---|
| 40 % / 2 % | 100 → 100 % | 100 → 100 % | 100 → 100 % | 100 → 100 % |
| 29,8 % / 1 % | 64 → 60 % | 94 → 94 % | 100 → 100 % | 100 → 100 % |
| 40 % / 0,5 % | 46 → 18 % | 98 → 98 % | 100 → 100 % | 100 → 100 % |
| 0 % / 1 % | 4 → 2 % | 30 → 29 % | 57 → 57 % | 84 → 84 % |

**Prix à connaître** : une stratégie avec un stop de secours très loin, presque jamais touché, aura souvent « indéterminée ». Si ses pertes
valent un dixième du stop, il en faut 500. C'est voulu : le risque déclaré n'a pas été vu. Un stop plus proche des vraies pertes suffit.
Autre cas touché : une sortie modifiée sur tous les trades, qui rapporte un peu et régulièrement sans jamais montrer de perte d'un stop face au
champion. Tant que l'avance ne dépasse pas 15 stops, on ne peut pas la distinguer d'un risque rare pas encore vu.

**B24 modifié** : son « petit progrès vrai » était justement ce dernier cas, avec un stop à 3 % pour des journées de 0,4 % ; la nouvelle garde le
bloquait (0 progrès couronné sur 30) et le piège ratait. Le progrès retire maintenant 80 petites pertes et 10 petits gains, et les listes d'un
trade par jour de la famille B ont leur stop à 1,5 %, pour que la garde ne fasse pas le travail à la place du compte des variantes. Le piège
garde sa force : sur 56e1454, 15 étapes de bruit sur 30 passent encore ; 0 sur 30 maintenant, avec 30 vrais progrès couronnés. Ce même passage a
montré qu'une simple hausse de taille de 5 % était bloquée à tort : corrigé (surplus de taille), et vérifié par B26.

Les départages honnêtes gardent leurs décisions (B19, F27). Les dix listes de G15 et G16, recopiées
dans un essai à part, aussi. Piège B26.

### V2 et V3 (point 6). Le rapport d'un autre fichier, un module changé après le gel — CORRIGÉS

- La machine choisit elle-même où le juge écrit : `--sortie` vers un fichier neuf, ou la place fixe connue du juge. `--sortie` et un autre
  `--rapport` donnés par l'appelant sont refusés. Le contenu est lu une seule fois, et gardé dans `rapports/boucles/juges/tNNN_rapport.json`.
- Chaque juge n'est accepté qu'aux étapes où il prouve quelque chose (`JUGES_LANCES`), avec le numéro d'étape du tour. `reproduire.py` sort
  de la liste : il juge un champion, et ces étapes n'en ont pas.
- Le même juge avec les mêmes arguments ne sert pas deux fois si rien n'a changé dans le projet (hors `rapports/` et `docs/IDEES.md`).
  Hors d'un dépôt git, il ne sert qu'une fois.
- Si le registre du gel existe, tout le gel est vérifié avant le lancement : un module importé et changé suffit à tout refuser.
- F12 réécrit avec `verdict_final.py` et un programme qui réécrit sans cesse un bon rapport pendant la fermeture. Aucune tricherie
  vérifiée avant n'est perdue. Sur a40f0be, trois passent (code 0).
- **Limites** : les autres arguments restent libres (par exemple un seul symbole) et sont inscrits au tour. « Quelque chose a changé »
  ne veut pas dire « le bot est meilleur » : seul un lecteur peut le dire.

### V4, V5, V6 (point 9). Annonces retouchées, tardives ou trop larges — CORRIGÉS

- **V6** : `ouvrir --mesures-en-recul` prend les noms exacts des mesures, trois au plus ; `--reculs-acceptes` ne sert plus qu'à dire pourquoi.
  L'un sans l'autre est refusé, et une raison faite de noms de mesures aussi. Trois, car le départage de F27 en fait reculer trois.
- **V4** : l'ouverture laisse au compteur des essais une ligne « ouverture » avec l'empreinte de ce qui est annoncé. Un tour retouché au
  journal ne se ferme plus qu'en « PANNE ». Sans cette ligne, aucune annonce ne vaut.
- **V5** : la première fois que la liste a été notée ou comparée est cherchée dans tout le compteur, à toutes les étapes, commande du
  score comprise. Si c'est avant l'ouverture, seule vaut l'annonce du tour d'alors. Une liste au même Sharpe journalier (à 1e-6 près) sur autant
  de journées est la même stratégie.
- Pièges F10 et F40. F10 se servait d'une même stratégie au stop bougé, ce qui est justement interdit : il utilise maintenant trois listes
  vraiment différentes, et vérifie la même chose en plus des nouvelles annonces refusées.
- **Limites** : quelqu'un qui retouche les deux journaux à la main (git le montre) ; une liste dont on change assez d'ordres pour bouger le Sharpe.

### V7 (point 5). Un motif qui imite celui de la boucle — CORRIGÉ

Un regard n'est réuni à un autre que si le tour cité existe à cette étape et a jugé cette liste. Piège F41 : 1 regard compté au lieu
de 3 avant, 3 maintenant. **Limite** : un motif qui recopie un vrai tour et une vraie liste.

### V8. Le rang des comparaisons repart à 1 à chaque étape — À DÉCIDER

D071 dit « dans une étape » : le code fait ce qui est écrit. Prix d'un compte cumulé, au vrai test (8 variantes, 400 tirages) :

| Journées | Gain vrai par jour, en écarts-types | rang 1 | 10 | 30 | 60 | 120 | 210 |
|---|---|---|---|---|---|---|---|
| 300 | 0,20 | 64 % | 13 % | 4 % | 0 % | 0 % | 0 % |
| 300 | 0,30 | 96 % | 62 % | 33 % | 21 % | 12 % | 6 % |
| 500 | 0,20 | 92 % | 48 % | 23 % | 15 % | 7 % | 4 % |
| 500 | 0,30 | 100 % | 97 % | 89 % | 78 % | 63 % | 51 % |

Sept étapes de 30 comparaisons font un rang 210 au lieu de 30 au plus.

**Recommandation** : garder le compte par étape. Cumuler sur les étapes 2 à 8 rendrait presque tout progrès moyen impossible à voir, et
l'épreuve finale scellée compte déjà tous les essais du projet (Deflated Sharpe Ratio). En contrepartie, l'écrire : le risque de 5 % vaut
par étape, donc jusqu'à environ 30 % d'avoir au moins un faux progrès sur sept étapes.

### V9. Un lecteur voyait un journal vide pendant un changement de branche — CORRIGÉ

Les lecteurs du compteur, du journal des tours et de l'état prennent le verrou des essais, que la machine tient pendant que git travaille.
Ce verrou peut être repris par celui qui le tient. Piège F42 : un vrai autre programme lit pendant quatre fermetures. Sur a40f0be, il plante
(journal absent) ; maintenant, aucune lecture fausse sur plus de mille.

### V10. Fiche des indices mal formée — CORRIGÉ

Une liste à la place d'un objet donnait un plantage ; c'est une erreur claire (`ValueError`). A44 complété : il rate enfin sur l'ancien code.

### V11. Des ordres poussières relevaient le nombre permis de pertes ouvertes — CORRIGÉ

Les ordres de taille normale (au moins 10 % de la taille de référence, seuil existant) sont aussi comptés entre eux, avec la même règle : plus
de deux, et plus de 0,2 %. Piège J27 : 3 et 5 ouvertes noyées dans 9 000 poussières, acceptées avant, refusées maintenant ; 2 restent permises.

| 20 000 listes honnêtes par ligne, accusées à tort | avant | maintenant |
|---|---|---|
| au plus 2 ouvertes, toutes tailles | 0 % | 0 % |
| au plus 4 : tailles égales ; très variables ; une moitié d'ordres 20 fois plus petits | 3,94 ; 4,28 ; 4,18 % | 3,94 ; 4,45 ; 4,36 % |
| au plus 8 : les mêmes | 18,25 ; 18,45 ; 18,11 % | 18,25 ; 19,23 ; 19,20 % |

### Changements d'interface (en plus)

- `boucle ouvrir` : option `--mesures-en-recul` ; `cmd_ouvrir` lit `mesures_en_recul`. Le champ `reculs_annonces` devient `{"mesures", "raison"}`.
- `boucle fermer` : pour les étapes sans liste, ne plus donner ni `--sortie` ni `--rapport` (sauf la place fixe exacte). Le champ `rapport` du tour est la
  copie gardée. `juge_lance` gagne `projet` et `ecrit_dans`.
- `essais` : nouveau genre `ouverture` (ne compte aucun essai), fonction `inscrire_ouverture`, `_verrou(lecture=...)`.
- `comparer` : `journees_de_perte` gagne `stops_entiers_candidat`, `stops_entiers_ecart` (parfois vide), `stops_entiers_min`.

### À faire ailleurs (en plus)

- **`labo/banc/tour_etape2.py`** et `essais_banc.py` : passer aussi `mesures_en_recul` (noms exacts) à `cmd_ouvrir` ; une phrase seule est refusée.
- **Portes** : `juge_lance.projet` et la copie du rapport permettent de contrôler un tour sans liste. Vérifier aussi que chaque tour a sa
  ligne « ouverture » au compteur, avec la bonne empreinte.
- **Tours déjà ouverts** avec l'ancienne machine : sans ligne « ouverture », leurs annonces ne valent plus. Les fermer avant la réunion.
- **Famille G** : à relancer à la réunion.

### Décisions à noter (en plus)

- Pertes rares : au moins 5 stops entiers équivalents, pour le candidat et pour l'écart, sauf avance de plus de 15 stops.
- Reculs : trois mesures au plus par tour, par leur nom exact, annoncées avant d'avoir vu la liste, à n'importe quelle étape.
- Rang des comparaisons : confirmer qu'il se compte par étape (V8).
