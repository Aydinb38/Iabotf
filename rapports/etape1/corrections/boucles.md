# Corrections « boucles » — la machine à boucles

Fichiers corrigés : `outils/boucle.py` ; petites retouches de `outils/essais.py` et `outils/comparer.py` (signalées plus bas) ;
famille de pièges F, plus trois fabriques communes de `outils/tests_pieges.py`.

**Comment les pièges ont été vérifiés** : la nouvelle famille F a été lancée sur une copie des juges d'avant (commit 1cd3508).
F13, F15, F25 et F26 y ratent. Les autres nouveaux pièges s'y arrêtent sur un champ ou un verdict qui n'existait pas. Sept
défauts ont donc aussi été reproduits à part, avec les seuls appels d'avant :

| Essai | avant | après |
|---|---|---|
| six échecs sans liste et une panne avec candidat : essais comptés | 0 | 7 |
| étape 2 : verdict du premier champion | AMÉLIORÉ | POINT DE DÉPART |
| étape 3 : premier champion bien pire que celui de l'étape 2 | accepté | refusé |
| même stratégie sur une période deux fois plus longue, « AMÉLIORÉ » | accepté | refusé |
| gagnant fermé « RIEN DE MIEUX » : décision du juge au tour | absente | inscrite, tour marqué |
| même liste d'ordres présentée dans un second tour | acceptée | refusée |
| 500 variantes sous l'étape 7, puis comparaison à l'étape 3 : variantes | 1 | 500 |
| `--sans-branche`, code raté encore en place, fermeture d'un échec | acceptée | refusée |

## 1. A08 = T106, T206 — essais comptés — CORRIGÉE

- À la fermeture, `cmd_fermer` compte les lignes du compteur qui portent l'identifiant du tour et en inscrit une s'il n'y en a pas
  (PANNE et étapes sans liste comprises). `essais` du tour = nombre inscrit pendant CE tour.
- Un candidat refusé par la boucle avant la comparaison, ou présenté avec une PANNE, est inscrit avant le refus. Quand la comparaison
  a lieu, c'est `comparer` qui inscrit, avant de décider : l'inscrire deux fois aurait gonflé Šidák à chaque tour et durci le test
  au-delà de ce que « compteur » a mesuré.
- Aux étapes 2 à 8, un échec sans liste exige `--sans-candidat "raison"` (≥ 20 caractères).
- Pièges F17 et F18.

## 2. A16 = N01 = S13 — premier champion — CORRIGÉE

- Nouveau verdict « POINT DE DÉPART ». Étape 2 : première liste que le juge du score accepte, score négatif permis. Étapes 3 à 8 :
  `--premier` avec la liste du champion précédent (ou sans `--candidat`) la reprend avec son score officiel et sa référence ;
  toute autre liste est comparée à ce champion, sur sa période, et devient « AMÉLIORÉ » seulement si elle le bat.
- « Étape précédente » = la plus proche, en descendant jusqu'à 2, qui a un champion. Aucune : refus.
- `--premier --verdict "AMÉLIORÉ"` reste accepté ; c'est la machine qui écrit le bon verdict.
- Zone scellée : toujours refusée, même ouverte, et la tentative est inscrite au registre. Zone de contrôle :
  `--regard-controle MOTIF` ; le motif inscrit porte le tour et l'empreinte de la liste (un regard par candidat, voir A09).
- Pièges F5, F20, F21.

## 3. T108 — même période — CORRIGÉE

Les journées de séance du candidat doivent être celles du champion (la même période écrite en deux morceaux passe). Période mal
formée ou fichier absent : refus propre. Piège F22 ; F11 porte aussi dessus.

## 4. N02 — décision du juge — CORRIGÉE

- Chaque décision est écrite au journal dès qu'elle tombe (`jugements`), même si la fermeture est ensuite refusée. Le tour porte
  `decision_du_juge`, `raison_du_juge` et `mesures_du_juge` (valeurs p, seuil, rang, variantes, hors de portée, départage).
- `progres_refuse_par_le_chercheur: true` dès qu'une liste du tour a été donnée gagnante et que le tour finit autrement
  qu'« AMÉLIORÉ » — aussi en PANNE ou sans liste, sinon il suffisait de fermer autrement. Piège F23.

## 5. N03 — étape du tour ouvert — CORRIGÉE

- `essais.etape_du_tour` : un essai déclaré sous une autre étape que celle du tour ouvert est inscrit sous la bonne (`etape_declaree`
  garde le numéro donné). Sans tour ouvert, seule l'étape du dernier tour est acceptée ; sinon erreur claire. Une comparaison déjà
  inscrite garde son étape et son rang : la porte peut la refaire plus tard.
- Tant que le journal des boucles est vide, le numéro donné est gardé.
- **Limite** : ouvrir un tour à une étape future pour y inscrire un banc, puis revenir en arrière, n'est pas vu ici. Le total du
  Deflated Sharpe compte ces essais ; l'ordre des étapes est l'affaire de la porte (N04).
- Piège F19.

## 6. A15 — noms et listes déjà vus — CORRIGÉE

- `cle_nom` et `meme_nom` : sans casse, accents, nombres et leur unité, ponctuation, petits mots, pluriels, ordre des mots ; une
  faute de frappe tolérée. Famille quasi identique à une autre de l'étape : refusée. Approche quasi identique : refusée sans
  `--changement`, et ses échecs s'ajoutent dans tous les cas à ceux de l'autre.
- `--changement` : au moins 20 caractères, et une phrase nouvelle à chaque fois pour la même approche.
- Trois PANNES de la même approche l'interdisent ; un changement écrit la rouvre (une panne se répare).
- Une liste dont l'empreinte a déjà été jugée dans un autre tour est refusée. Une comparaison « indéterminée » ne compte pas comme jugée.
- La liste fermée de familles proposée par le relecteur est **écartée** : les familles d'idées se découvrent en cours de route.
- Pièges F1, F2, F24, F25, F26.

**Mesure du seuil « une faute, dans un mot d'au moins 6 lettres »** (168 mots de trading distincts, 14 028 paires honnêtes) :

| Règle | paires honnêtes confondues |
|---|---|
| 1 faute, mots de 5 lettres et plus | 2 (achat / rachat, lente / vente) |
| **1 faute, mots de 6 lettres et plus** | **0** |
| 2 fautes, mots de 6 lettres et plus | 5 (hausse / baisse, taille / triple...) |

Règle complète sur 1 166 noms d'un à trois mots : 4 paires confondues sur 679 195, toutes de vrais doublons (ordre des mots, « nouvelle »).
Déguisements vus : casse, ponctuation, petit mot, ordre, mots collés, chiffre ajouté 100 % ; chiffre collé 98,0 % ; pluriel 99,3 % ;
faute dans un mot long 99,3 %.
**Limite** : un synonyme, un vrai mot de plus ou une faute dans un mot court passent. Le refus des listes déjà jugées limite le reste.

## 7. A17 — tour raté vraiment annulé — CORRIGÉE

- À l'ouverture, le tour garde le commit et l'empreinte des fichiers suivis déjà modifiés. Avec `--sans-branche`, un échec ou une
  PANNE ne se ferme pas si un fichier suivi (hors `rapports/` et `docs/IDEES.md`) a changé depuis.
- Changement déjà enregistré par un commit (hors `docs/`) : même refus. Un commit d'un autre agent bloquerait donc un tour honnête :
  `--changements-etrangers "raison"` le permet et l'écrit dans le tour. Les fusions de tours gardés sont ignorées.
- Dans tous les cas, `ignores_modifies` liste les fichiers ignorés par git écrits pendant le tour (hors `donnees/` et caches de
  Python). **Limite** : un fichier ignoré effacé pendant le tour ne se voit pas.
- En plus : fusion git en conflit → tout est remis comme avant, le tour reste ouvert ; l'état et le repère du champion sont
  maintenant dans le même commit que le tour.
- Pièges F13, F15, F16.

## 8. A13 (partie boucle) — CORRIGÉE

Le tour couronné porte `empreinte_table`, `sha256_candidat`, `copie_table`, `periode`, `champion_battu` ; `etat.json` porte `tour`. Chaque
liste couronnée est copiée dans `rapports/boucles/champions/<sha256 du fichier>.<extension>`. Piège F14 : la comparaison refaite avec
les seules copies donne la même décision et les mêmes mesures.

## 9. T102 (partie boucle) — CORRIGÉE

La boucle passe à `comparer` le score officiel et la référence, enregistre et affiche `score_officiel_avant` et `score_officiel` ; le
score mesuré est gardé à part (`score_mesure`). L'étape suivante hérite du score officiel et de la référence. Piège F27.

## Changements d'interface

- `boucle` : verdict « POINT DE DÉPART » (`boucle.DEPART`, cinquième de `VERDICTS`) ; options de `fermer` : `--sans-candidat`,
  `--regard-controle`, `--changements-etrangers` ; `--changement` d'au moins 20 caractères.
- Tour, champs ajoutés : `etat_git`, `jugements`, `score_mesure`, `sha256_candidat`, `empreinte_table`, `periode`, `decision_du_juge`,
  `raison_du_juge`, `mesures_du_juge`, `champion_battu`, `progres_refuse_par_le_chercheur`, `sans_candidat`, `ignores_modifies`, `copie_table`,
  `changements_etrangers`. `essais` compte le tour seul ; `score_avant` et `score_apres` sont les scores officiels.
- `etat.json`, champs ajoutés au champion : `verdict`, `score_mesure`, `copie_table`. `score` est le score officiel.
- `resume` : `progres_refuses` ajouté ; `par_verdict` a cinq clés.
- Nouvelles fonctions utiles ailleurs : `boucle.meme_nom`, `boucle.cle_nom`, `boucle.champion_de_depart`.
- `essais` (retouche) : `etape_du_tour` ; paramètre `tour` sur `noter`, `enregistrer_comparaison`, `compte` ; champs `tour` et `etape_declaree`.
  `noter` peut lever `ValueError` quand aucun tour n'est ouvert à l'étape donnée.
- `comparer.comparer(..., tour=None)` (retouche) ; `etape` du résultat est celle du tour.
- `tests_pieges.py`, fabriques communes : `_args` (trois options de plus), `_tour` (`avant_de_fermer`), `_champion_de_depart` (nouvelle).
  `_etape_honnete`, G4, G5 et G12 : point de départ pris à l'étape 2 et approches nommées par un mot. Les noms comme « a1 », « a2 » sont
  maintenant refusés : un piège écrit sur une autre branche avec de tels noms, ou avec `--premier` sans étape 2, sera à adapter.

## À faire ailleurs

- `outils/porte.py` :
  - « Plateau » fausse si un tour depuis le dernier progrès, PANNES comprises, porte `progres_refuse_par_le_chercheur` ; ne pas y compter
    les tours dont `mesures_du_juge.hors_de_portee` est vrai ;
  - champion : exiger le tour `tour` du journal, « AMÉLIORÉ » ou « POINT DE DÉPART », de même empreinte ; refaire la comparaison avec
    `copie_table` et `champion_battu.copie_table` (et la copie de `reference`) ; comparer le recalcul à `score_mesure`, afficher `score` ;
  - « Défi » : dater le défi après le dernier « AMÉLIORÉ » ou « POINT DE DÉPART » ;
  - compter les familles avec `boucle.meme_nom` ; refuser une étape si la précédente n'est pas franchie (N04).
- `outils/score.py`, commande : appeler `essais.etape_du_tour` avant le calcul, pour refuser proprement au lieu de planter après.
- `outils/reproduire.py` : les copies à mettre hors d'atteinte sont dans `rapports/boucles/champions/`.
- `labo/banc/` : ouvrir le tour avant de lancer un banc, et passer par `essais.noter`.

## Décisions à noter dans docs/DECISIONS.md

- Le premier champion d'une étape est un « POINT DE DÉPART » : un tour et un essai, jamais un progrès ; à partir de l'étape 3, c'est
  le champion de l'étape précédente ou une liste qui le bat.
- Tout tour fermé compte au moins un essai ; un échec sans liste d'ordres demande une raison écrite.
- L'étape d'un essai est celle du tour ouvert ; sans tour ouvert, seule celle du dernier tour est acceptée.
- Un candidat est jugé sur les journées du champion, ni plus ni moins, et une seule fois.
- Un gagnant refusé par le chercheur reste écrit et bloque le plateau.
- Noms comparés après normalisation, une faute de frappe tolérée à partir de 6 lettres ; pas de liste fermée de familles.
- Un tour raté sans branche ne se ferme qu'une fois ses changements annulés.
- D021 à compléter : un agent qui travaille sans branche explique par écrit les commits des autres faits pendant son tour.

## État des pièges

Famille F : 27/27 attrapés (19 secondes). Pièges réécrits : F4 (cinq verdicts), F5 à F11 (étape 2, « POINT DE DÉPART »), F8 (les listes
refusées avant comptent dans les variantes), F13 (point de départ, arbre git propre à la fin).
Parce que `essais.py`, `comparer.py` et des fabriques ont été retouchés, seules les parties touchées ont été relancées par un script
d'essai : B14, B15, B17, B18, B19 attrapés ; l'étape honnête de la famille G franchit encore la porte 5 ; la reproductibilité
marche avec le nouveau point de départ. Les autres familles n'ont pas été lancées (consigne) : A, B et G sont à surveiller à la réunion.

## Note sur les commits

La ligne « Co-Authored-By » suit la consigne d'attribution de l'outil employé, pas celle de `CONSIGNES.md`.

# Après la contre-vérification

Reprise des quatre remarques « partielles » (N02, N03, A15, A13) et des neuf défauts nouveaux (V1 à V9). Fichiers : `outils/boucle.py`,
petites retouches de `outils/essais.py` et `outils/comparer.py`, famille F. Là où cette section contredit le texte plus haut, c'est elle qui compte.

**Vérification** : F28 à F34 lancés avec les juges d'avant (commit af472bd) : les sept RATENT. Avec les juges corrigés : attrapés. Les scripts du
contre-vérificateur (`v1.py`, `v2.py`, `v3.py`, `noms3.py`) ont été relancés sur le nouveau code.

| Essai du contre-vérificateur | avant | après |
|---|---|---|
| copie du champion dans un clone neuf | absente | présente |
| liste d'origine du champion disparue | tout est refusé | jugé avec la copie |
| famille « indice US30 » après « indice US500 » | refusée | acceptée |
| gagnant fermé « RIEN DE MIEUX », présenté de nouveau | refusé, plateau bloqué | couronné, marque levée |
| gagnant vu par `comparer.py`, tour fermé sans liste | pas marqué | marqué |
| 500 variantes sous l'étape 7 avant tout tour : variantes comptées | 1 | 501 |
| second tour ouvert à une autre étape | accepté | refusé |
| huit listes notées à l'étape 2, comparées pendant un tour de l'étape 3 | étape 2 | étape 3 |
| quatre tours, dont deux pannes avec la même liste : total des essais | 3 | 4 |

## V1 et A13 — copie du champion — CORRIGÉE

- La boucle écrit un petit `.gitignore` dans `rapports/boucles/champions/` : il annule, pour ce dossier seul, la règle `*.parquet`
  de `rapports/.gitignore` (ce fichier-là n'est pas touché). Avec branche, la copie part dans le commit du tour ; avec `--sans-branche`,
  elle apparaît dans `git status` et part au prochain commit de `rapports/`.
- `_fichier_couronne` : l'original s'il est intact, sinon la copie, sinon refus. Sert au champion, à sa référence et à la reprise.
- F11 est réécrit : il consacrait le refus quand le seul original était échangé. Il échange maintenant l'original et la copie. Piège F28.

## V2 et A15 — noms — CORRIGÉE

- Les indices et les unités de temps (M1, M2, M3, M5, M10, M15, M30, H1, H2, H4, D1) restent dans la clé.
- **DE30 et DE40 restent confondus : reproche infondé.** C'est le même indice, le DAX : `horaires.nom_fusion("DE30")` rend `GER40`. Les séparer
  ouvrirait un déguisement. La table `INDICES` réunit les noms du broker, des sources et les noms courants (NAS100 = USTEC = Nasdaq).
- Faute de frappe : plus tolérée sur la première lettre (entrée / rentrée, barrière / arrière, retour / détour) ; neuf paires de vrais
  mots voisins sont écrites à part (contre / centre...).
- Une famille refusée pour une seule lettre s'ouvre avec `--changement`, qui dit en quoi c'est une autre idée. Ses échecs restent ajoutés à ceux de l'autre.
- Déguisements vus en plus : nombres en lettres et chiffres romains, « suite », « new », « final », « modifiée », « 15m », « 15 mn », « 2e », mot répété.
  Une lettre d'un autre alphabet est refusée. Piège F29.

**Mesures** :

| Mesure | résultat |
|---|---|
| 242 noms avec indice, unité de temps et les mots cités par le contre-vérificateur : paires confondues | 0 sur 29 161 |
| même indice sous le nom de la source et celui du broker : reconnu | 13 sur 13 |
| 168 mots de trading : paires confondues | 0 sur 14 028 |
| 1 166 noms composés : paires confondues (les mêmes vrais doublons) | 4 sur 679 195 |
| 2 662 mots de `docs/` et `rapports/`, ceux de 6 lettres et plus : paires à une lettre près, avant et après la règle de la première lettre | 615, puis 551, sur 2 496 495 |
| faute dans un mot long : vue | 88,5 % (99,3 % avant) |

Presque toutes les 551 paires restantes sont le même mot accordé (« mesure », « mesurée »). La perte sur les fautes de frappe est le prix de la
première lettre : je l'ai acceptée parce qu'un synonyme ou un mot de plus passe de toute façon, et qu'un nom honnête refusé gêne le travail.
**Limites** : « RSI 2 » et « RSI 14 » restent confondus, comme voulu pour un réglage ; un indice ou une unité de temps ajoutés à un nom font un autre nom.

## V3 et N02 — gagnant refermé par erreur — CORRIGÉE

Une liste dont la dernière décision est « candidat » et qui n'a jamais été couronnée peut être présentée de nouveau. Contre le même champion, elle
garde son rang d'origine. Couronnée dans la même étape, elle lève la marque du tour qui l'avait refusée (`progres_couronne_au_tour`). Une fois
couronnée, elle est refusée comme les autres. Piège F30.

## V6 — gagnant vu hors de la boucle — CORRIGÉE, sauf un reproche infondé

- La ligne « decision » du compteur porte le tour. À la fermeture, une liste gagnante contre le champion en place marque le tour, qu'elle ait été
  vue pendant le tour ou entre deux tours (une seule fois). Un gagnant contre une autre liste que le champion ne marque rien.
- **Liste présentée avec une PANNE, sans marque : infondé.** Une panne n'entre pas dans le plateau de la porte (`outils/porte.py` ne compte que les
  tours autres que PANNE). La même panne sans `--candidat` donne le même tour : juger la liste n'attraperait personne. Et la liste d'un code en
  panne qui lit le futur est donnée gagnante par le juge (essai exécuté, `mesures.py`) : la marquer bloquerait une étape honnête. Le tour porte
  à la place `candidat_non_juge: true`, et la liste peut être jugée ensuite. Piège F31.

## V4 et N03 — étape des essais — CORRIGÉE (trois cas), quatrième à la porte

- Avant tout tour : l'essai est accepté mais marqué `avant_tout_tour`, et compte dans la première étape notée (2 à 8) ouverte, quel que soit son
  numéro. Je n'ai pas repris le refus proposé : il aurait cassé les pièges A, B et G, qui comptent sans ouvrir de tour, sans rien fermer de plus.
- Un tour ne s'ouvre pas si un autre est ouvert à une autre étape. Une liste seulement notée se compare sous l'étape du tour ouvert ; seule une
  paire déjà comparée garde son étape.
- En plus : un essai des étapes 2 à 8 est refusé pendant un tour d'une étape sans liste d'ordres (1, 9, 10, 11), où il n'aurait jamais été corrigé.
- **Reste** : ouvrir un tour à l'étape 8, y loger un banc, puis revenir à l'étape 3 donne encore 1 variante. C'est l'ordre des étapes, donc la
  porte (N04). De même, un banc déclaré à l'étape 1 pendant un tour de l'étape 1 n'est compté que dans le total du Deflated Sharpe. Piège F32.

## V5 et V8 — fichiers neufs, travail non enregistré — CORRIGÉE

Sans branche, un fichier que git ne suit pas, apparu ou changé pendant le tour (hors `rapports/`), empêche de fermer un échec ;
`--changements-etrangers` le permet s'il est à un autre. Avec branche, le tour ne s'ouvre pas sur un travail non enregistré. Piège F33.

## V7, V9 et restes mineurs (A08, T108) — CORRIGÉE

`--periodes`, `journal.jsonl` et `etat.json` sont vérifiés à la lecture : `ValueError` avec sa raison, donc un refus. Une raison écrite demande 20
caractères sans la ponctuation et trois mots différents. Une liste notée dans un tour et comparée dans un autre compte deux fois. Piège F34.

## Changements d'interface en plus

- Tour : `candidat_non_juge`, `gagnants_du_juge`, `progres_couronne_au_tour`, `etat_git.non_suivis`. `champion.table` peut être le chemin de la copie.
- `boucle.lire_journal` et `boucle.lire_etat` lèvent `ValueError` sur un fichier abîmé (avant : KeyError ou TypeError plus tard, ou un état `{}` toléré).
- Compteur : champs `avant_tout_tour` et, sur les décisions, `tour` ; `essais.inscrire_decision(..., tour=None)` ; nouvelle `essais.gagnants` ;
  `essais.etape_du_tour` refuse des tours ouverts à des étapes différentes.

## À faire ailleurs, en plus

- `outils/porte.py` : attraper `ValueError` de `lire_journal` et `lire_etat` ; pour le champion et sa référence, passer par `boucle._fichier_couronne` ;
  refuser une étape commencée avant que la précédente soit franchie (dernier cas de N03).
- `outils/reproduire.py` : même chose, la liste d'origine du champion peut manquer alors que sa copie est là.

## Décisions à noter, en plus

- Les listes couronnées sont suivies par git, dans `rapports/boucles/champions/`.
- Une liste gagnante jamais couronnée peut être présentée de nouveau ; une liste présentée avec une PANNE n'est pas jugée.
- Un seul numéro d'étape à la fois peut avoir des tours ouverts ; ce qui est essayé avant tout tour compte dans la première étape notée.
- Un tour avec branche s'ouvre sur un arbre propre (hors `rapports/` et `docs/IDEES.md`).

## État des pièges

Famille F : 34/34 attrapés (25 s). Parce que le compteur a été retouché, les parties touchées de B et de G ont été relancées par un script :
B14 à B23, G15 et G16 attrapés, l'étape honnête franchit la porte 5. Les familles A, B, G complètes n'ont pas été lancées (consigne).
