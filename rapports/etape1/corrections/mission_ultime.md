# Mission « ultime » — deux règles de juges tranchées après le banc de l'étape 2, et les restes de la dernière passe

**Brouillon du chef de projet (2026-12-22). Le point 0 se complète à la réunion de la dernière passe ; la mission part ensuite.**

Équipe : un correcteur, un contre-vérificateur au contexte neuf (lecture seule), un réparateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/ultime`, branche `corr/ultime`. Verrou des calculs lourds : `lourd2.lock`.
Base : la branche principale après la réunion de la dernière passe (elle contient aussi « quater »).

## Pourquoi

Le banc de l'étape 2 (partie B2a) a fait tourner les juges sur de vrais cours pour la première fois. Sa relecture indépendante a
trouvé deux défauts qui ne sont pas dans le banc mais dans des juges, et le chef de projet les a tranchés (décisions D118 et D119).
**Les juges sont gelés juste après cette mission** : ce qui n'est pas corrigé maintenant ne pourra plus l'être sans tout recalculer.
C'est une petite mission : deux règles, leurs pièges, rien d'autre. Ne refais pas ce que les autres équipes ont fini.

## Fichiers

- À toi : `outils/stabilite.py`, `outils/porte.py`, `outils/boucle.py`, `outils/tests_pieges.py` (pièges nouveaux ; retouche d'un
  piège existant seulement si tu prouves qu'il attrape toujours le défaut qu'il visait), et les juges que le point 0 nomme.
- Rapport : `rapports/etape1/corrections/ultime.md`.
- Interdits : les fichiers du groupe « moteur » d'`outils/empreintes.py`, `outils/stats.py`, `labo/mesures/niveau_prudent.py` (le
  calibrage du moteur est lié à leur empreinte et tourne peut-être pendant ta mission) ; `labo/banc/` (une autre équipe y travaille).

## Point 0 — restes de la dernière passe

(À compléter par le chef de projet à la réunion de la dernière passe : ses « à faire ailleurs » qui touchent un juge, et ce que
son contre-vérificateur a laissé.)

## Point 1 — stabilité : un réglage sans effet d'un seul côté (décision D118)

**Le défaut.** `outils/stabilite.py` (`reglages_voisins`) exige les deux côtés de chaque réglage, et refuse tout voisin qui a
exactement les gains du champion (« liste recopiée, ou réglage sans effet »). Sur de vrais cours, un réglage peut n'avoir d'effet
que d'un côté : `num_leaves` à 34, 35, 37 ou 38 donne exactement la liste du champion (31) alors que 28 la change ; `min_trades` à
4 donne les gains du champion à 5. Un champion parfaitement stable ne passe alors jamais (étape stabilité en code 1), et aucune
valeur plus éloignée n'y change rien. `outils/porte.py` refuse de son côté un voisin dont la liste a l'empreinte de celle du
champion (« voisins : une liste de voisin est celle du champion »).

**La règle décidée.**
- Un voisin exactement égal au champion est accepté **d'un seul côté** d'un réglage si, à la fois : sa valeur est un voisin
  valable (`_voisin_valide`) ; elle est à 15 % au moins de la valeur du champion (nouvelle constante nommée, par exemple
  `ECART_SANS_EFFET = 0.15`), ou c'est la valeur entière d'à côté ; l'autre côté du même réglage a un voisin valable dont les gains
  **diffèrent** de ceux du champion. Il couvre alors son côté et compte comme « garde ». Le rapport le dit : champ `sans_effet`
  sur la ligne du voisin, et `reglages_sans_effet_d_un_cote` (`{nom: "bas" | "haut"}`) à côté de `reglages_a_une_limite`.
- Restent refusés, comme aujourd'hui : égal au champion des deux côtés (réglage mort : le retirer de la configuration) ; égal au
  champion d'un côté quand l'autre côté manque ou est déclaré impossible par `bornes` ; égal au champion à moins de 15 % ; égal à
  un autre voisin qui n'est pas le champion.
- La réponse ne dépend pas de l'ordre des voisins dans la liste.
- Le côté qui change la liste se juge comme avant : s'il ne garde pas la moitié de la croissance, le réglage ne tient pas ; s'il
  perd, le voisin est perdant. Aucun seuil existant ne bouge (`PART_GAIN`, `PART_REGLAGES`, `ECART_MIN`, `ECART_MAX`).
- `outils/porte.py` suit la même règle : la liste d'un voisin peut avoir l'empreinte de celle du champion seulement dans le cas
  que le juge de stabilité accepte, et le rapport de stabilité relu par la porte doit le nommer. La porte continue de refaire
  chaque voisin avec le générateur et sa configuration à un réglage près : c'est ce contrôle qui interdit une copie posée à la
  main pour un réglage qui a un effet. Vérifie que ce contrôle marche encore quand la liste refaite est celle du champion.

**Pièges** (chacun rate sur le code d'avant quand le défaut y était ; les refus qui existaient déjà doivent rester des refus) :
copie d'un seul côté à 20 %, l'autre côté change et garde : accepté, le réglage tient ; copie des deux côtés : refusé ; copie à
5 % : refusée ; copie d'un côté, autre côté absent : refusé ; copie d'un côté, autre côté en `bornes` : refusé ; copie d'un autre
voisin : refusée ; copie d'un côté, l'autre côté s'effondre : le réglage ne tient pas ; mêmes voisins dans l'ordre inverse : même
réponse ; à la porte : une fiche dont un voisin est une vraie copie d'un seul côté passe la ligne de stabilité, une copie posée à
la main pour un réglage qui a un effet est refusée (le générateur rend une autre liste).

## Point 2 — machine à boucles : pas d'annonce d'un recul après un refus de la même approche (décision D119)

**Le défaut.** Un recul n'est permis que s'il est annoncé à l'ouverture du tour. `outils/boucle.py` reconnaît une liste déjà
jugée et refuse qu'elle revienne avec une annonce. Mais la même stratégie avec une taille à peine changée (risque 0,005 → 0,00499)
n'est plus reconnue : refusée une première fois pour un recul non annoncé du win rate, elle revient avec l'annonce écrite après
avoir vu le résultat, et obtient « AMÉLIORÉ ».

**La règle décidée.** À l'ouverture d'un tour (`ouvrir`), l'annonce d'un recul sur une mesure M est refusée (code 4, message
clair qui cite le tour en cause) si un tour **fermé de la même étape et de la même approche** (`meme_nom` sur l'approche) a pour
verdict le recul non annoncé (`RECUL`) avec M parmi ses mesures surprises. Le tour peut s'ouvrir sans cette annonce.
- Les mesures surprises d'un tour fermé pour recul non annoncé doivent être lisibles au journal comme une liste (pas seulement
  dans une phrase), et protégées comme le reste de ce que la fermeture écrit ; si le champ manque ou a été retouché, la règle
  s'applique à toutes les mesures qui ont reculé dans ce tour.
- Ne sont pas touchés : une annonce faite dès le premier tour de l'approche ; l'annonce d'une autre mesure ; une approche d'un nom
  vraiment différent ; une autre étape ; un tour fermé en panne (son annonce se garde au tour suivant, comme le banc le fait déjà).
- Limite connue, à écrire dans le rapport sans chercher à la fermer : sous un autre nom d'approche et avec un réglage à peine
  changé, la règle ne joue pas. Restent le compte de chaque essai, le refus du banc quand les mêmes réglages sont déjà au compteur,
  et le sous-agent du défi de chaque porte.

**Pièges** (famille F ; ils ratent sur le code d'avant) : approche refusée pour un recul non annoncé du win rate, puis rouverte
sous le même nom avec l'annonce du win rate : ouverture refusée ; sous un nom à une lettre près : refusée ; avec l'annonce d'une
autre mesure : ouverte ; autre approche, autre étape : ouvertes ; premier tour qui annonce d'emblée : ouvert ; journal dont on a
retiré la liste des surprises : la règle joue quand même, ou le tour se ferme en panne.

## Point 3 — relance, par familles

À la fin, relance chaque famille en entier sur ta branche : A, F, J, K, H et E hors verrou ; B, C, G, D, I derrière le verrou, en
arrière-plan. Donne le compte et la durée de chaque famille. La batterie officielle (`python3 outils/tests_pieges.py` sans lettre)
n'est pas à lancer : le chef de projet la lance après la réunion.

## Règles de travail

- Lis d'abord `rapports/etape1/corrections/CONSIGNES.md` : elles valent en entier, sauf la liste des fichiers (celle de cette mission).
- Français simple. Aucun nom de modèle d'IA ni de son éditeur dans les fichiers ou les messages de commit.
- Un juge ne se modifie jamais pour faire passer un résultat : aucun seuil existant ne bouge. Un piège par correction, qui rate
  sur le code d'avant (vérifie-le sur une copie).
- Ne lance jamais `python3 outils/porte.py <N>` sans `--sans-enregistrer` dans le vrai dépôt, ni aucun gel.
- Commits sur la branche `corr/ultime`, sans pousser. Messages en français.
- Si tu reprends un travail coupé : regarde `git log` et `git status` de l'espace, relis le rapport en cours, et continue.

## Rapport attendu (`rapports/etape1/corrections/ultime.md`)

Pour chaque point : ce qui a changé, l'essai qui montre le défaut avant et sa disparition après, les pièges ajoutés. Puis : le
compte et la durée de chaque famille, les changements d'interface (noms exacts des champs nouveaux), « À faire ailleurs » (banc
de l'étape 2 : la trousse présente la valeur la plus éloignée d'un réglage sans effet d'un côté), les limites, ce qui n'est pas prouvé.
