# Mission « dispersion » — la correction du nombre d'essais ne doit plus prendre les frais pour du hasard (D147)

Écrite le 29 décembre 2026. Branche `corr/dispersion`, espace `/tmp/claude-0/s/414212951476/scratchpad/wt/dispersion`. Rapport attendu :
`rapports/etape1/corrections/dispersion.md`.

## Pourquoi

Le §6 de la demande : « Tous les essais sont comptés automatiquement, ratés compris. Plus tu optimises, plus le hasard fabrique de
faux champions : corrige les résultats de cet effet. » Le projet le fait par le Sharpe dégonflé (Bailey et López de Prado) :
`outils/stats.py`, fonctions `sharpe_deflate` et `sharpe_attendu_du_hasard`. Ce juge sert à la ligne « 7. Correction du nombre
d'essais » des portes 2 à 8 (`outils/porte.py`), à `outils/stabilite.py` (`resiste`) et au verdict final
(`outils/verdict_final.py` : sans lui, jamais de « VALIDÉ »).

La formule demande l'écart-type du Sharpe d'un essai SANS avantage : le bruit. Le juge prend à la place
`max(variance de tous les Sharpe inscrits au compteur, 1 / journées)`. Or les Sharpe inscrits ne diffèrent pas surtout par le
hasard : ils diffèrent par les frais. Une règle sans avantage qui prend cinquante trades par jour a un Sharpe VRAI très négatif ;
une règle qui en prend deux est près de zéro. Cette dispersion-là n'est pas du bruit.

Mesures de l'équipe du banc de l'étape 2 (rapport `/tmp/claude-0/s/414212951476/scratchpad/wt/etape2d/rapports/etape2/porte_partie_B2b.md`, « À voir par le chef de
projet », point 1, et « Juges en défaut » ; à lire, sans rien modifier dans cet espace) :

- marché fabriqué sans aucun avantage : 540 Sharpe inscrits, variance 0,35 par jour. Le juge exige alors un Sharpe JOURNALIER de
  1,83 pour 600 essais et de 2,47 pour 42 000 (39 par an) ;
- vrai USTEC, protocole « essai » : 50 Sharpe, variance 0,07 : 1,13 par jour exigé pour 47 000 essais (18 par an) ;
- un champion fabriqué au Sharpe journalier de 5,4 a été refusé trois fois ; pour ouvrir la ligne dans la répétition, il a fallu
  réduire la dispersion des autres essais.

Avec le plancher seul (1 / 1 280 journées), la même formule demanderait environ 0,12 par jour pour 47 000 essais.

Lecture du chef de projet, **à vérifier et non à croire** : la variance entre essais vaut (bruit : au plus 1 / journées, moins si
les essais se ressemblent) + (dispersion des Sharpe VRAIS). Le second terme n'est pas du hasard ; avec lui, le « meilleur essai sans
avantage attendu » du juge dépasse de vingt fois le meilleur Sharpe réellement inscrit. Un juge qui ne peut jamais dire oui est
faux, comme un juge qui dit toujours oui.

## Ce qui ne change pas

Le seuil (`SEUIL_DSR` = 0,95, dans `porte.py` et `verdict_final.py`) ; le compte des essais (D078, D110, D121 : `outils/essais.py`,
qui n'est pas à toi) ; la formule de Bailey et López de Prado ; la façon d'appeler `sharpe_deflate` (ses lecteurs ne changent pas :
ils passent toujours la variance et les journées du compteur) et les clés qu'elle rend (tu peux en ajouter).

## Point 0 — refaire le défaut

Avec le vrai juge et des séries journalières fabriquées (aucune donnée de marché) : (a) 500 essais sans avantage aux frais très
différents : montre le Sharpe exigé par le juge et le meilleur Sharpe réellement obtenu parmi ces essais ; (b) un essai de plus, au
vrai Sharpe journalier de 0,3 (énorme) : refusé. Garde le script : c'est ton « avant ».

## Point 1 — choisir la règle par la mesure

Rien n'est décrété : la règle se choisit comme le niveau de prudence l'a été (`labo/mesures/niveau_prudent.py`, à lire comme modèle
de forme : scénarios, graines fixées, pièce JSON qui porte les empreintes des fichiers). Écris `labo/mesures/correction_essais.py`,
qui écrit `rapports/etape1/correction_essais.json`.

**Règles candidates** (la « variance du hasard » donnée à la formule) ; au moins :

- R0, l'actuelle : max(variance des Sharpe inscrits, 1 / journées des essais) ;
- R1a : 1 / journées des essais (le plancher actuel, seul) ;
- R1b : 1 / journées de la série du champion ;
- R1c : 1 / min(journées du champion, journées des essais) ;
- R2 : R1c multipliée par un facteur de dépendance des journées mesuré sur la série du champion (au moins 1), si tu sais le définir
  proprement ;
- R3 : une ou deux estimations robustes tirées des Sharpe inscrits, de ton cru, définies exactement, si elles ont une chance d'être
  meilleures.

**Familles d'essais fabriquées, toutes SANS avantage** (séries journalières ; N essais dont on garde celui au meilleur Sharpe : le
cas le plus dur) : frais égaux ; frais très différents (Sharpe vrais de très négatif à nul) ; variantes très liées (même signal,
réglages voisins : corrélation 0,5 et 0,9) ; règles qui jouent rarement (la plupart des journées à zéro) ; queues épaisses ;
**petits gains fréquents et grosses pertes rares** (le profil d'un win rate élevé avec un stop lointain) ; journées liées entre
elles (blocs) ; fenêtre longue (1 280 journées) et courte (230) ; champion jugé sur la fenêtre courte alors que les essais l'ont
été sur la longue, et l'inverse ; N de 100 à 50 000 (pour les grands N, moins de tirages : dis l'incertitude).

**Pour chaque règle et chaque famille, mesure** : (1) le taux de faux champions : la part des tirages où le meilleur des N essais
sans avantage obtient un Sharpe dégonflé ≥ 0,95, avec son intervalle ; (2) la puissance : parmi les mêmes essais, un essai de plus
au Sharpe vrai s (0,05 ; 0,1 ; 0,15 ; 0,2 ; 0,3 ; 0,5 par jour) passe-t-il ? Donne le plus petit s reconnu neuf fois sur dix.

**Règle de choix, écrite dans le programme et dans la pièce AVANT de regarder les résultats** : on garde la règle dont le taux de
faux champions reste ≤ 5 % (borne haute de l'intervalle) dans TOUTES les familles sans avantage ; parmi elles, celle qui reconnaît
le plus petit avantage ; à égalité, la plus simple. Une famille qu'AUCUNE règle ne tient (le profil « petits gains, grosses
pertes » est le candidat : une fenêtre sans grosse perte y donne un Sharpe immense par chance) ne départage pas : écris-la dans
« Limites », avec le taux mesuré, et dis quel autre juge couvre ce cas (le témoin au hasard a les mêmes sorties, donc le même
profil : `outils/temoin.py`) ; ne durcis rien pour elle sans mesure. Si R0 gagne, dis-le : la mesure décide.

Calcul : graines fixées, résultat identique à la relance ; mémoire sous 2 Go ; chaque lancement sous dix minutes, découpé par
famille et repris sans recalcul ; un seul cœur (`NUMBA_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`).

## Point 2 — écrire la règle retenue dans le juge

Dans `outils/stats.py` : `sharpe_deflate` applique la règle retenue ; son texte d'en-tête dit la règle et renvoie à la pièce ; une
constante nomme la règle (pour que la porte 1 la compare à la pièce). Les clés rendues restent ; `variance_sharpes` reste la
variance UTILISÉE ; ajoute la variance des Sharpe inscrits telle que reçue, pour information. Une variance reçue absente, nulle,
négative, NaN ou infinie ne fait jamais planter et ne rend jamais la barre plus basse que la règle.

## Point 3 — pièges (famille A, numérotés à partir de A60)

Chacun raté sur le code d'avant quand il vise le défaut : (1) 1 000 essais sans avantage aux frais très différents : le meilleur
ne passe PAS ; (2) parmi eux, un avantage vrai nettement reconnaissable (taille tirée de ta mesure, pas choisie à l'œil) passe : le
code d'avant le refuse ; (3) le compte des essais compte toujours : le même champion passe avec 10 essais et rate avec un
million ; (4) fenêtre courte : la barre monte ; (5) variance reçue absurde : pas de plantage, pas de barre abaissée ; (6) la règle
d'avant remise dans une copie : le piège (2) rate.

## Point 4 — la porte 1 lit la pièce

Dans `outils/porte.py`, **une seule ligne de plus à la porte 1**, placée juste après « Niveau de prudence de la borne basse choisi
par la mesure » et sur le même modèle : « Règle de la correction du nombre d'essais choisie par la mesure ». Elle est vraie quand
la pièce existe, a été faite avec le `outils/stats.py` et le `labo/mesures/correction_essais.py` en place (empreintes), retient la
règle que le juge applique, porte sa règle de choix, et montre un pire taux de faux champions ≤ 5 % hors des familles écrites en
limite. Ne touche à **rien d'autre** dans `outils/porte.py` : deux autres équipes le modifient (portes 2 à 11). L'aide de
`outils/tests_pieges.py` qui fabrique les pièces honnêtes de l'étape 1 doit fabriquer la pièce nouvelle, sinon tous les pièges de
la porte 1 ratent. Un piège (famille A aussi, pour ne pas croiser les numéros des autres équipes) : pièce écrite à la main avec
une autre règle, avec d'autres empreintes, ou avec un taux retouché : ligne fausse.

## Point 5 — relance

Familles A (deux fois), E, F, H, J, K hors verrou ; G et I derrière le verrou, en arrière-plan (elles lisent la ligne 7 et la
stabilité). Donne le compte et la durée de chacune (E2 rate exprès : `donnees/scelle` est absent de ton espace). La batterie sans
lettre n'est pas à lancer.

## Fichiers

À toi : `outils/stats.py` ; `labo/mesures/correction_essais.py` (nouveau) ; `rapports/etape1/correction_essais.json` (nouveau) ; dans
`outils/porte.py`, la ligne nouvelle de la porte 1 et sa fonction, rien d'autre ; dans `outils/tests_pieges.py`, les pièges A60 et
suivants, leurs aides, et la pièce nouvelle dans l'aide des pièces de l'étape 1 ; ton rapport. Si le programme de mesure doit être
inscrit parmi les juges ou les pièces suivies (`outils/empreintes.py`), fais comme pour `labo/mesures/niveau_prudent.py` et dis-le.

Pas à toi : `outils/essais.py`, `outils/boucle.py`, `outils/comparer.py`, `outils/stabilite.py`, `outils/verdict_final.py`,
`outils/rejouer_ticks.py`, le reste de `outils/porte.py`, tout `labo/banc/` et `labo/experiences/`. Ce qui les touche va dans
« À faire ailleurs ».

## Rapport attendu

Une section par point : le défaut refait, le tableau de la mesure (règle × famille : faux champions, plus petit avantage reconnu),
la règle retenue et pourquoi, les pièges avec « avant » et « après », puis « Changements d'interface », « Pièces à refaire »
(`rapports/etape1/niveau_prudent.json` porte l'empreinte de `outils/stats.py` : à refaire par le chef de projet), « À faire
ailleurs », « Décisions à noter », « Limites, et ce qui n'est pas prouvé ». Le réparateur ajoute « Après la contre-vérification ».
