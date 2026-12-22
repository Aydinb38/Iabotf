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
