# Corrections « pieces » : témoin au hasard, causalité, stabilité, reproductibilité

Branche `corr/pieces`. Fichiers : `outils/temoin.py`, `outils/causalite.py`, `outils/stabilite.py`, `outils/reproduire.py`,
`outils/tests_pieges.py` (famille I ; retouches G3 par sa fabrique, G12, G13, G14).
Commencé par un premier correcteur coupé par un redémarrage ; son travail (témoin, causalité) a été relu, relancé, puis fini.

Comment les pièges ont été vérifiés : `mutants.py` remet un à un les défauts d'origine dans une copie du projet et relance la
famille ; le piège visé doit rater (tableau en fin de rapport).

## 1. T105 = T203 — témoin lié à la stratégie : CORRIGÉE
- `temoin.lier` rejoue les décisions mois par mois et exige la liste d'ordres (`rejouer_ticks.meme_liste`), chaque décision
  exécutée, l'heure limite du laboratoire et les mêmes objectifs (colonne « tp », que `meme_liste` ne compare pas).
- Le rapport porte `sha256_decisions`, `sha256_champion`, la période, les graines, le nombre de tirages et de variantes, le scénario,
  les réglages du moteur : `juger_fichiers` se relance et redonne le même dictionnaire.
- Mesure (USTEC, 02 à 04/2024, 854 ordres sans talent, vraie valeur p 0,21) : avec un fichier gonflé à 4 812 décisions, l'ancien juge
  donnait p = 0,005 ; le nouveau refuse. Faux objectif : refusé.
- Piège I1.

## 2. S15 — essais multiples : CORRIGÉE
- `temoin.juger(..., n_variantes)` : seuil 1 − 0,99^(1/N). La commande prend le plus grand du compteur de l'étape (`outils/essais.py`) et de
  `--variantes`.
- Avec 200 tirages la plus petite valeur p de rang est 0,005 : dès N = 3 le seuil est hors de portée. Il faut alors qu'aucun tirage
  ne fasse aussi bien ET que `p_calculee` passe le seuil (la plus grande de Student et d'une loi gamma de même asymétrie, l'asymétrie
  étant majorée d'une erreur type ; Student seul laissait passer 4 % des meilleures de 100 avec un objectif lointain).
- Mesure (4 000 essais par ligne, deux témoins de 200 tirages) : part des « meilleures de N » sans talent qui battent le hasard.

| Forme des gains | N = 1 | 20 | 50 | 100 |
|---|---|---|---|---|
| sans correction (toutes formes) | 0,5 à 0,8 % | 11 à 12 % | 25 à 26 % | 41 à 44 % |
| objectif = stop, 300 ordres | 0,8 % | 0,3 % | 0,4 % | 0,2 % |
| petit objectif, grand stop | 0,6 % | 0,0 % | 0,1 % | 0,0 % |
| objectif lointain, stop serré, 100 ordres | 0,7 % | 0,4 % | 0,3 % | 0,2 % |
| journées liées, queues très épaisses | 0,5 % | 0,5 % | 0,9 % | 1,2 % |

- Une vraie bonne stratégie (7 écarts types au-dessus du hasard) reste reconnue 98 à 100 fois sur 100, pour N de 1 à 100 (piège I2).
- Limite : pour N = 2 000 et des queues très épaisses, 8 % passent encore (98 % avant). Le Deflated Sharpe du verdict final reste nécessaire.
- Piège I2.

## 3. T205 — tirages : CORRIGÉE dans le témoin, reste à fermer dans le verdict final
- `outils/temoin.py` n'a aucune option qui lise des tirages ; les graines sont figées (`stats.GRAINE` et + 1) et écrites.
- `juger` accepte encore un dictionnaire de tirages (le verdict final en a besoin tant qu'il a `--sans-marche`), mais le dit :
  `tirages_du_juge` ne vaut vrai que pour la sortie directe de `tirer`. Ce champ est la prise donnée à `verdict_final.py` (voir « à faire ailleurs »).
- Piège I4.

## 4. N101 — causalité liée au champion : CORRIGÉE
- `causalite.juger_champion` et `juger_fichiers` : les décisions doivent d'abord redonner la liste d'ordres (`temoin.lier`) ; puis 25 journées
  tirées (une par tranche de toute la période, graine écrite) et les 5 journées les plus gagnantes ; dans chacune, le générateur relancé doit
  donner EXACTEMENT les ordres du champion après les règles d'admission et de portefeuille.
- Plus strict que la remarque : une décision du générateur que le champion n'a pas prise est aussi un refus (liste dont on a retiré des pertes).
- L'« élan » vient du générateur : `f.elan_jours` ; de même `f.portefeuille` et `f.fichiers` (voir l'en-tête).
- Au moins 50 coupes : 132 à 142 pour quatre générateurs fréquents mesurés, 84 pour une stratégie d'un trade par jour.
- Toute règle qui écarte des décisions (première heure des données, pause après une perte) doit être dans le générateur ou dans
  `f.portefeuille`, sinon le champion est refusé : ma propre fabrique de pièges s'y est fait prendre.
- Pièges I5, I6, I9.

## 5. N102 et N103 = M03 — contrôle inverse et liste blanche : CORRIGÉES
- La sortie doit changer après la coupe dans au moins 10 % des essais, sinon refus ; `debut` et `fin` ne sont plus dans les copies ; toute
  lecture par `labo/donnees/acces.py` pendant les appels est refusée et inscrite, même si le générateur rattrape l'erreur.
- Au juge du champion, le premier appel de chaque journée se fait sur un marché entièrement faux : une mémoire ne contient donc plus les bonnes réponses.
- Écart avec la mission, qui disait « la plupart des essais » : une stratégie honnête à objectif fixe, un trade par jour, ne change que dans
  un tiers des essais ; exiger la moitié la refuserait. Mesure par `juger_champion` (USTEC, 01 à 04/2024) :

| Générateur | ordres | essais où la sortie change |
|---|---|---|
| suit la dernière minute, objectif en spreads | 9 230 | 216 / 216 |
| toutes les demi-heures | 3 411 | 210 / 210 |
| 10 h à New York, objectif en spreads | 78 | 52 / 52 |
| tendance de 5 jours, objectif fixe, un trade par jour | 73 | 17 / 40 (43 %) |
| 10 h à New York, objectif fixe, un trade par jour | 78 | 14 / 46 (30 %) |
| calendrier seul (achat à l'heure pile) | 1 773 | 0 / 226 |
| réponses gardées en mémoire | 9 230 | 0 / 216 |

  À 20 % (premier choix), le cas honnête à 30 % serait refusé à tort 7 fois sur 100 ; à 10 %, 0,04 %. Les tricheurs sont exactement à 0.
- Ce seuil n'arrête pas une mémoire mélangée à quelques vraies décisions : c'est la comparaison des coupes, et non lui, qui voit ce cas en partie.
- Conséquence voulue : une stratégie qui ne regarde jamais les prix (acheter à heure fixe, objectif fixe) est refusée, il n'y a rien à prouver chez elle.
- `cles_refusees` : liste blanche des colonnes (un nombre par seconde) et des renseignements simples ; toute autre clé → refus avant tout calcul.
- Pièges I7, I8 (et D14, inchangé).

## 6. T110 = A03 (a3) = S10 — stabilité jugée sur des listes d'ordres : CORRIGÉE
- Le juge reçoit des listes d'ordres et calcule les gains avec `score.calculer` : chaque journée a sa date, l'ordre du fichier ne compte plus.
- La période du champion doit être dans la zone de recherche. La zone de contrôle n'est pas choisie : c'est TOUTE la zone de
  `labo/config/decoupage.json`. Une liste dont plus de la moitié des ordres ont le sens et les deux prix d'un ordre de la recherche est refusée.
  Coïncidences honnêtes (simulation : 20 000 ordres de recherche, prix au dixième, objectif et stop fixes) : 7 % si les prix de la recherche
  s'étalent sur ±4 000 points, 22 % sur ±1 000, 56 % sur ±300 (étendue impossible sur des années d'un indice) ; le seuil de 50 % laisse de la marge.
- Nouveau : le dernier tiers de la période garde au moins la moitié de la croissance moyenne. Mesure (1 300 journées, écart-type 50 pb,
  2 500 séries), part acceptée par la ligne « périodes » :

| Gain vrai (deux premiers tiers, dernier tiers) | avant | dernier tiers > 0 | ≥ 1/3 | ≥ 1/2 (retenu) |
|---|---|---|---|---|
| +5, +5 (honnête) | 93,5 % | 92,3 % | 89,1 % | 84,1 % |
| +8, +8 (honnête) | 100 % | 100 % | 99,3 % | 97,1 % |
| +8, 0 (éteint) | 80,1 % | 49,5 % | 20,1 % | 9,4 % |
| +15, 0 (éteint) | 98,4 % | 50,1 % | 7,1 % | 1,0 % |
| +8, −3 (devenu perdant) | 39,2 % | 10,0 % | 1,9 % | 0,6 % |

- Regards répétés : niveau de la borne basse 1 − 0,8^(1/k) au k-ième regard. Le rang est lu dans le registre du gardien : lectures antérieures
  à la première inscription de CE jugement (motif avec l'empreinte du champion et celle de sa liste de contrôle), lui compris. Relancer retrouve donc
  le même rang et le même verdict, même après d'autres regards.
- Mesure (128 journées, 1 500 séries) : au moins une stratégie sans valeur passe le contrôle après k candidats :

| Candidats | 1 | 3 | 10 |
|---|---|---|---|
| avant | 21 % | 50 % | 90 % |
| après | 21 % | 35 % | 52 % |

- Le prix payé par une stratégie honnête à la ligne « contrôle » (gain vrai par jour ; rang du regard) :

| Gain vrai | k = 1 | 2 | 4 | 7 | 10 |
|---|---|---|---|---|---|
| 5 pb/j | 65 % | 49 % | 36 % | 26 % | 23 % |
| 8 pb/j | 82 % | 73 % | 59 % | 51 % | 45 % |
| 10 pb/j | 87 % | 84 % | 77 % | 68 % | 62 % |
| 15 pb/j | 95 % | 95 % | 95 % | 93 % | 92 % |

  Il faut donc être avare de regards. 52 % après dix candidats reste élevé : ce contrôle n'est pas une preuve à lui seul.
- Pièges I10 (avantage éteint, liste mélangée), I11 (contrôle recopié), I12 (gains inventés, périodes), I13 (regards), I15.

## 7. T111 = T204 = A19, et T107 (voisins recopiés) — réglages : CORRIGÉE
- `_constantes` n'écarte que des nombres entiers nommés « graine » ou « version » (`CONSTANTES_ADMISES`) ; les autres déclarations sont sans effet et
  listées (`constantes_refusees`). Un nombre écrit en texte et une clé « _nom » qui contient un nombre sont des réglages.
- Réglage nul : voisin à 0,05 au moins en valeur absolue (l'équivalent des 5 % des autres réglages, dans l'unité du fichier).
- Borne : `{"cote": "basse" | "haute", "raison": "..."}`, raison d'au moins 20 caractères.
- Un voisin qui a exactement les gains du champion, ou d'un autre voisin, est refusé (plus fort que l'empreinte : une colonne
  changée ne suffit pas). Un réglage honnête sans aucun effet est donc refusé aussi : il faut le retirer de la configuration.
- `reglages_voisins` est appelé par `verdict_final.py` : sa ligne 7 en profite sans changement.
- Limite : un voisin copié du champion et à peine retouché (un prix) reste accepté. Seule la relance des listes des voisins, par la porte, le montrerait.
- Pièges I14, G13, G14.

## 8. A03 — reproductibilité : CORRIGÉE
(Le lieu de la sauvegarde, le sort de `.git` et l'arrêt des processus détachés ont changé : voir PV3 plus bas.)
- Pendant chaque relance, le fichier enregistré et toutes ses copies dans le projet (mêmes octets sous n'importe quel nom ; même liste d'ordres
  dans un autre `.parquet` ou `.csv`) sont retirés, et `GIT_DIR` pointe vers rien. Les octets sont gardés compressés dans
  `rapports/.hors_d_atteinte/`, avec un manifeste écrit avant tout retrait ; ils sont remis à la fin, ou au prochain appel si la machine s'est arrêtée.
- Les processus du groupe de la commande sont arrêtés avant la remise. Cela ne suffisait pas pour un processus détaché (`setsid`) : corrigé en PV3.
- Limite, écrite dans l'en-tête : une commande qui porterait le résultat en elle, ou le lirait dans une copie transformée, ou irait
  exprès décompresser la sauvegarde, n'est pas vue.
- Pièges I16, I17, I18, G12 (son cas « bon » était un `cp` : il refait maintenant la liste).

## 9. Mémoire : CORRIGÉE
- Témoin : un mois de marché en mémoire à la fois, chaque mois lu une seule fois pour toutes les listes d'un lot. Causalité : une journée et son élan.
- Identité vérifiée : piège I3 (tous les champs du verdict, 400 tirages, égaux à ceux d'un marché de trois mois d'un seul tenant) ; et, sur 40 tirages, les
  tableaux du nouveau `tirer` sont égaux au bit près à ceux de l'ancien.

## 10. S23 (restes) : CORRIGÉE
- Les quatre fonctions de jugement de fichiers rendent un refus avec sa raison pour toute pièce absente, illisible ou mal formée. Pièges I4, I9, I15, I18.

## Pièges réécrits parce qu'ils consacraient l'ancien comportement
- G12 : le cas « relance fidèle » était `cp tables/champion.parquet {sortie}`. G3 et G4 : même chose dans `_etape_honnete`, et des gains tout faits.
- G13 : les 16 refus et 4 acceptations sont gardés, avec des listes d'ordres ; la borne sans raison n'est plus acceptée. G14 : `"_note": 3` est maintenant un réglage.

## Changements d'interface
- `temoin.juger(..., n_variantes=1)` ; `temoin.juger_fichiers(..., *, n_variantes)` obligatoire ; `tirer` rend un `Tirages` (dictionnaire) avec `graine` ;
  nouveaux : `temoin.lier`, `rejouer_listes`, `p_calculee` ; `tirer` refuse un nombre de décisions différent de celui de la table.
  Rapport : + `n_variantes`, `seuil`, `seuil_corrige`, `p_calculee`, `graines`, `tirages_du_juge`, `memes_ordres_que_le_champion`, `raison`.
- `causalite` : commande : `--decisions`, `--champion`, `--etape` obligatoires, `--periodes`, `--regard-controle` ; fonctions `juger_champion`, `juger_fichiers` ;
  `verifier` refuse les clés inconnues et les sorties qui ne changent pas ; champ `controle_inverse`.
- `stabilite.juger(entree, etape, noter_regard, racine)` : l'entrée contient des listes d'ordres (tableaux ou chemins), `periode` et
  `config_champion` ; plus de gains, plus de « reglages » écrits à la main. Nouveau `juger_fichiers(entree, etape, noter_regard, racine)`.
  `bornes` : {nom: {cote, raison}}. `zone_controle(gains, croissance, rang=1)`. `borne_basse_20pct_pb` devient `borne_basse_pb` (+ `niveau_de_la_borne`, `rang_du_regard`).
  Le motif du regard porte les empreintes : deux champions jugés le même jour comptent maintenant pour deux regards (avant : un).
- `reproduire.reproduire` : même signature. Nouveaux `remettre`, `copies_de`, `hors_d_atteinte` ; option `--remettre` ; champ `copies_mises_hors_d_atteinte`.

## À faire ailleurs
- `outils/porte.py` : relancer `temoin.juger_fichiers`, `causalite.juger_fichiers`, `stabilite.juger_fichiers(..., noter_regard=False)` avec les entrées écrites dans les
  rapports et exiger le même verdict ; exiger le même `sha256_decisions` dans témoin, causalité et rejeu au tick, la période du champion, `n_coupes` ≥ 50,
  `n_variantes` ≥ compteur, `controle.regard_inscrit` vrai, et `periode` de la stabilité = période du champion.
- `outils/porte.py` et la fiche `champion.json` : exiger que la liste de contrôle et les listes des voisins soient parmi les fichiers relancés par `reproduire.py`
  (c'est la seule preuve qu'elles viennent du même bot).
- `outils/verdict_final.py` : exiger `tirages_du_juge` (T205) ; donner aux bornes le nouveau format `{cote, raison}` dans l'en-tête et `epreuve.json`.
- Code du champion (étapes 3 à 8) : un générateur `f(marche)` dont les décisions ne dépendent pas du premier instant du marché, avec `f.elan_jours`.
- Lectures de la zone de contrôle faites pour un champion : écrire « champion <12 premiers caractères de l'empreinte de sa liste> » dans le motif, sinon chacune compte.

## Décisions à noter dans docs/DECISIONS.md
- Le seuil du témoin (1 %) est corrigé par Šidák du nombre de variantes de l'étape ; hors de portée des 200 tirages, il faut zéro tirage meilleur et une valeur p calculée sous le seuil.
- La causalité est jugée avec le générateur du champion, sur 25 journées tirées dans toute sa période et ses 5 meilleures ; ses décisions doivent être exactement celles du champion.
- Un générateur dont la sortie change dans moins de 10 % des essais après la coupe est refusé ; une stratégie qui ne regarde jamais les prix ne peut donc pas être championne.
- La stabilité est jugée sur des listes d'ordres ; le dernier tiers garde la moitié de la croissance ; le contrôle porte sur toute la zone et son niveau est corrigé par Šidák selon le rang du regard.
- Seuls « graine » et « version » (entiers) peuvent être déclarés constantes ; une borne exige sa raison écrite.
- Une relance de reproductibilité se fait sans le fichier attendu, ses copies ni l'historique git.

## Résultats
- Famille I : 18/18 attrapés (420 à 490 s) ; famille D : 27/27 ; famille G : 17/17. Les autres familles n'ont pas été lancées (consigne) : la batterie
  entière reste à lancer après la réunion des branches.
- Défauts d'origine remis un à un dans une copie du projet ; le piège visé rate à chaque fois :

| Défaut remis | Piège qui rate |
|---|---|
| témoin : décisions jamais comparées à la liste ; objectifs non comparés | I1 |
| témoin : seuil non corrigé du nombre de variantes | I2 |
| témoin : tirages lus d'un fichier non signalés | I4 |
| causalité : générateur jamais comparé au champion | I5 |
| causalité : coupes sans comparaison | I6 |
| causalité : pas de contrôle inverse ; lectures permises ; dates laissées dans les copies | I7 |
| causalité : clés inconnues acceptées | I8 |
| stabilité : dernier tiers non contrôlé | I10 |
| stabilité : contrôle recopié non vu | I11 |
| stabilité : période du champion non vérifiée | I12 |
| stabilité : contrôle jamais durci | I13 |
| stabilité : toute constante admise ; texte ignoré ; clé « _nom » ignorée ; voisin recopié ; réglage nul sans écart minimal | I14 |
| stabilité : voisin mal formé | I15 |
| reproductibilité : rien hors d'atteinte ; archive oubliée ; historique git lisible | I16 |
| reproductibilité : pas de remise après un arrêt | I17 |

- Non essayés ainsi : I3 (identité mois par mois), I9 et I18 (entrées mal formées) ; ils comparent ou refusent directement.
- Coût : `temoin.juger_fichiers` 46 s pour trois mois et 200 tirages ; `causalite.juger_fichiers` 1 à 3 min 40 s pour 26 à 30 journées.

## Après la contre-vérification
Un contre-vérificateur indépendant a rejoué ces corrections et trouvé neuf défauts (PV1 à PV9). Tous étaient fondés.

### PV1, PV2 et PV8 (plantages) — causalité : lire les fichiers de cours, ou garder ses réponses en mémoire : CORRIGÉE (N102)
- Avant : un oracle qui lisait `donnees/s1/*.npz` avec numpy, ou qui gardait chaque réponse par instant et passé récent, était « causal ».
- Chaque appel du générateur se fait maintenant dans un processus neuf, son module chargé à neuf : rien ne passe d'un appel à l'autre.
- Pendant l'appel, module compris, toute ouverture de fichier est refusée, sauf le code Python, `labo/config/*.json` et les fichiers déclarés dans
  `f.fichiers` (jamais sous `donnees/`). Sous-commandes, réseau et sqlite aussi. Une bibliothèque compilée (pyarrow, polars, C) ne peut
  pas ouvrir de fichier du tout : un modèle se lit avec `open(...).read()` (`np.load` d'un `.npy` échoue aussi) puis se donne en octets ou en texte à la bibliothèque.
- Mesure (USTEC, 02 à 04/2024) : l'oracle à mémoire (apparent 99,8 pb/j, 63 % de réussite) est refusé dès la première coupe ; un champion honnête à règles de pause
  est accepté (135 coupes, sortie changée dans 215 essais inverses sur 216, 114 s). LightGBM, onnx et pickle déclarés : acceptés, 0,17 s par appel.
- `SystemExit`, `os._exit` et une règle de portefeuille illisible donnent un refus écrit.
- Limites : des réponses recopiées dans le code du générateur ne se voient pas (son empreinte est au rapport), ni une fouille de la mémoire du juge.
- Pièges I7 (réécrit : la mémoire est maintenant vue par les coupes, et le cas « 0 changement » est tenu par un calendrier), I9 (étendu), I19.

### PV6 — pires journées effacées de la liste du champion : CORRIGÉE
- Avant : seules les journées tirées étaient comparées. Maintenant le générateur est relancé sur TOUTE la période, mois par mois, et doit
  redonner exactement les ordres du champion ; le rapport donne chaque mois (`mois`). Les 25 + 5 journées ne servent plus qu'aux coupes.
- La fabrique du piège écartait la première heure du marché : le juge l'a vu (3 à 7 ordres sur 2 340). C'est la fabrique qui a été corrigée.
- Piège I20 : une seule journée effacée, choisie hors de toutes les journées tirées.

### Contrôle inverse : seuls l'instant et le sens comptent
- Avant, un calendrier dont l'objectif suit le spread passait : l'objectif changeait, pas la décision. Il est refusé (I7).
- Mesure refaite (USTEC, 02 à 04/2024, seuil 10 %) :

| Générateur | ordres | essais où un instant ou un sens change |
|---|---|---|
| toutes les demi-heures | 2 622 | 193 / 208 |
| cassure du premier quart d'heure, un trade par jour | 60 | 35 / 49 |
| tendance d'un jour sur l'autre, 10 h | 60 | 20 / 48 (42 %) |
| 10 h à New York, objectif fixe | 60 | 14 / 49 (29 %) |
| 10 h à New York, objectif en spreads | 60 | 10 / 44 (23 %) |
| oracle qui répond sans lire le marché donné | 7 330 | 0 / 222 |

  Le tableau de la section 5 comptait aussi l'objectif (52 / 52 pour l'avant-dernière ligne honnête). Au seuil de 10 %, un champion honnête à 23 %
  serait refusé à tort 1,7 fois sur 100 : accepté, les tricheurs étant à 0.

### PV3 — reproductibilité, voies détournées : CORRIGÉE (A03)
- Avant : la sauvegarde `rapports/.hors_d_atteinte` se lisait, `remettre()` pouvait être appelée par la commande, `git --git-dir` et `env -u GIT_DIR`
  relisaient l'historique, `donnees/` et `__pycache__/` n'étaient pas fouillés, et un processus `setsid` copiait le fichier après la remise.
- Le coffre est à côté du projet, sous un nom tiré au hasard ; `.git` y est déplacé ; la date de dernière lecture de son contenu est surveillée :
  s'il est ouvert, la relance est refusée. Tous les dossiers sont fouillés.
- La sortie est mise de côté avant la remise, et tous les processus nés de la commande sont arrêtés, même détachés.
- Coffre détruit par la commande : les fichiers reviennent quand même, le juge en garde les octets en mémoire. `.git`, trop gros, n'a pas cette deuxième copie.
- Limites : une copie transformée, une lecture hors du projet (dont le dépôt commun d'un worktree), un disque monté en `noatime`
  (`ouvertures_du_coffre_surveillees` vaut alors faux). Ne rien faire d'autre dans le projet, git compris, pendant une relance.
- Piège I23 : neuf voies, aucune ne redonne le fichier ; la relance honnête réussit.

### PV4 — chiffres cachés dans les textes : CORRIGÉE (T111 = T204 = A19)
- « 1 000 », « −20 » (signe de l'imprimerie) sont lus comme des nombres. Un chiffre mêlé à autre chose (« 10 pts », « 10:30 », « tp=10;sl=20 »), un nom de
  réglage qui contient un chiffre, un `_constantes` qui n'est pas une liste de noms : refus, avec la liste des fautifs.
- Exceptions : nom d'indice (« US500 ») et chemin d'un fichier existant du projet, dont l'empreinte va au rapport. Tous les textes sont listés dans
  le rapport : un nombre écrit en lettres (« dix ») ne se voit qu'à la lecture.
- Piège I21.

### PV5 et PV7 — liste de contrôle : copie retouchée, regard non inscrit : CORRIGÉE (T110 = A03 (a3) = S10)
- Avant : ajouter 1e-7 aux prix d'une copie de la recherche suffisait, et `noter_regard=False` rendait un verdict sans rien inscrire.
- L'entrée porte maintenant `symbole` et `decisions_controle` ; le juge rejoue ces décisions sur les vrais cours de la zone et exige la même liste
  (`temoin.lier`). Sans regard inscrit au registre, refus sans aucun chiffre.
- Dans les pièges, la zone de contrôle n'est jamais lue : le rejeu au moteur est remplacé par des cours fictifs, les comparaisons sont les vraies. L'appel réel sur la
  zone de contrôle n'a donc PAS été essayé ; la même fonction `lier` l'est sur la recherche (I1).
- Que ces décisions viennent bien du bot se prouve avec `causalite.py --regard-controle` sur la zone de contrôle : à exiger par la porte.
- Refaire un autre jour le même jugement ne compte plus un regard de plus pour les candidats suivants.
- 52 à 55 % de faux acceptés après dix candidats : gardé. Le contrôle vient après le score, le témoin et la causalité, et avant la zone scellée ; un niveau
  plus dur refuserait trop de bons candidats (tableau de la section 6).
- Pièges I22, I11, I13.

### PV8 — appels directs tordus de la stabilité : CORRIGÉE
- Nombre de 400 chiffres, champion en dictionnaire ou d'un seul nombre, étape en texte ou absente : refus écrits. Piège I15 (22 cas).

### PV9 — « rate sur l'ancien code »
- Exact : I3, I6 et I18 passaient déjà sur l'ancien code ou ne le comparent pas. I3 garde une identité de calcul, I6 un oracle déjà refusé, I18 des
  entrées mal formées. Ils sont utiles contre un recul, ils ne prouvent pas une correction.
- Nouveaux défauts remis un à un dans une copie du projet, piège visé :

| Défaut remis | Piège qui rate |
|---|---|
| texte à chiffres ignoré ; clé à chiffres ignorée ; espaces et signe moins non lus ; `_constantes` de toute forme | I21 |
| décisions de contrôle non rejouées ; regard non inscrit jugé | I22 |
| relance d'un autre jour comptée | I13 |
| tableaux illisibles | I15 |
| coffre non surveillé ; `.git` laissé ; `donnees/` oublié ; `__pycache__` oublié ; processus détachés laissés et sortie lue après la remise | I23 |
| causalité : lecture des fichiers permise | I19 |
| causalité : période entière non comparée | I20 |
| causalité : objectif compté dans le contrôle inverse | I7 |
| causalité : appels dans le même processus | I7, I19 |

### Compléments aux remarques jugées corrigées
- S15 : avec des queues très épaisses sur 60 journées, 4,8 à 5,2 % des meilleures de 100 sans talent passent encore. Avec un avantage de 5 écarts types
  et N = 100, la reconnaissance va de 9 à 83 % selon la forme des gains (4 % en lognormale) : le « 98 à 100 % » de la section 2 vaut pour 7 écarts types.
  Mesures du contre-vérificateur, non refaites ici.
- T105 : `duree_max` n'est pas liée par le témoin (une durée gonflée jamais atteinte ne change pas la liste). La causalité la compare au générateur : la porte
  doit exiger la même `sha256_decisions` dans les deux rapports.

### Changements d'interface de cette reprise
- `stabilite.juger` : entrée + `symbole`, `decisions_controle` (obligatoires pour le contrôle) ; rapport + `sha256_decisions_controle`, `memes_ordres_que_ses_decisions`,
  `textes_de_la_configuration`, `fichiers_de_la_configuration` ; `reglages_chiffres(config, racine)` peut rendre des valeurs « nan » (= chiffre caché).
- `causalite` : le générateur se donne de préférence en « module:fonction » ; rapport + `mois` ; pas de lecture de fichier non déclaré ; `f.fichiers` hors de `donnees/`.
- `reproduire` : `coffres(racine)` remplace `DOSSIER_CACHE` ; `hors_d_atteinte` rend une fonction ; rapport + `ouvertures_du_coffre_surveillees` ; Linux obligatoire.

### À faire ailleurs, en plus
- `outils/porte.py` : `n_variantes` ≥ compteur ; même `sha256_decisions` partout ; causalité lancée aussi sur la zone de contrôle avec
  `sha256_decisions` = `sha256_decisions_controle` ; inscrire le regard une fois, puis relancer avec `noter_regard=False` ; relancer les listes des voisins.
- Pièces écrites par l'étape 3 et suivantes : `rapports/.hors_d_atteinte/` n'existe plus, rien à ajouter au `.gitignore`.
- `outils/boucle.py` : `compte_essais` compte encore la relance d'un même regard un autre jour.
- Étapes 3 à 8 : modèles hors de `donnees/`, déclarés dans `f.fichiers`, lus avec `open` ; fonctions numba en `cache=True` ; réglages en nombres seuls, sous des
  noms sans chiffre.

### Résultats de cette reprise
- Famille I : 23/23 attrapés (628 s).
- Famille D : 27/27 (606 s) ; famille G : 17/17 (29 s). Les autres familles n'ont pas été lancées (consigne).
- Les scripts d'essai (`mutants.py`, `mut4.py`, `mut6.py`) sont hors du dépôt, comme demandé ; les tableaux ci-dessus en gardent le résultat. Les garder dans `outils/` est
  une décision du chef de projet.
