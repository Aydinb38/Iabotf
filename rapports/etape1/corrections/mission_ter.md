# Mission « ter » — machine à boucles, compteur des essais, comparaison, score : restes de la vague 1 et remarques sans propriétaire

Espace de travail : `/tmp/claude-0/s/414212951476/scratchpad/wt/ter` (branche `corr/ter`), créé après la réunion des sept branches
de la vague 1. Essais jetables : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/ter/`.
Lis d'abord `rapports/etape1/corrections/CONSIGNES.md`, puis ce fichier, puis les rapports
`rapports/etape1/corrections/{compteur,boucles,scelle}.md` (leurs sections « après la contre-vérification » et « à faire
ailleurs »), `docs/REGLES.md` (§3, §5, §6) et les notices (en-têtes) de `outils/boucle.py`, `outils/essais.py`,
`outils/comparer.py`, `outils/stats.py`, `outils/score.py`.

Trois autres équipes travaillent en même temps, chacune dans ses fichiers : « portes » (`outils/porte.py`,
`outils/verdict_final.py`, `outils/verifier_livraison.py`, pièges G), « bis » (`outils/causalite.py`, `outils/temoin.py`,
`outils/stabilite.py`, `outils/reproduire.py`, `outils/scelle.py`, pièges D et I) et l'équipe du banc de l'étape 2 (`labo/banc/`,
`labo/mesures/`). Ne touche pas à leurs fichiers ni à leurs familles de pièges.

## Tes fichiers
`outils/boucle.py`, `outils/essais.py`, `outils/comparer.py`, `outils/stats.py` (point 8 seulement), `outils/interdits.py` (point 11
seulement, et son piège en famille J), `outils/score.py` (commande,
notice, et les deux fonctions du levier par indice), `outils/qualite_donnees.py`, `labo/mesures/niveau_prudent.py` (seulement si
le point 8 l'exige), `outils/tests_pieges.py` (pièges des familles A, B et F), et ton rapport
`rapports/etape1/corrections/ter.md`. Aucun de tes essais ne lit de vraies données de marché : tout se fait sur des listes
d'ordres fabriquées (la famille B dure 10 à 20 minutes, lance-la en arrière-plan).

## Points à traiter

1. **Gardien.** (`labo/banc/jeu.py` passe déjà `indice=sym` à `scelle.verifier` : fait par l'équipe du banc, n'y touche pas.) `outils/qualite_donnees.py` lit les cartes des mois
   par `acces.meta_mois` (carte réduite pour les mois scellés ou de contrôle).

2. **Machine à boucles (`outils/boucle.py`).** Verrouiller les écritures du journal et de l'état (deux processus en même temps ne
   doivent ni coller deux lignes ni s'effacer) ; le retour en arrière de `cmd_fermer` ne doit pas effacer une ligne du compteur
   des essais écrite au même moment par un autre processus. Un piège à plusieurs processus, comme B21.

3. **Score (`outils/score.py`, commande).** La commande appelle `essais.etape_du_tour` avant de calculer (l'étape d'un essai est
   celle du tour ouvert) ; la notice dit quelles colonnes sont obligatoires (si l'équipe « silence » ne l'a pas déjà écrit dans
   ta base : ne duplique pas).

4. **Levier par indice (décision D065, écrit par le chef de projet : à relire et à piéger).** `score.levier_du_compte(indice)`
   et `score.levier_de_taille(indice)` lisent `levier_retenu` dans `labo/config/indices_fusion.json` (20 pour les neuf
   grands indices, 10 pour HK50, NETH25, CA60, E35, CHINAH). Relis ces deux fonctions, ajoute à la commande
   `outils/score.py` une option `--indice` (le levier du juge devient celui de l'indice) et écris le piège en famille A :
   les 14 indices et les symboles du laboratoire rendent la bonne valeur ; un indice inconnu, un levier absent, en texte,
   en booléen, nul ou au-dessus de 20 est une erreur ; une liste d'un petit indice exposée à 15 fois le capital est refusée
   avec `levier_max=score.levier_du_compte("HK50")` et acceptée sur NAS100.

5. **Machine à boucles, note du réparateur « pièces ».** `boucle.compte_essais` compte encore la relance, un autre jour, d'un
    regard déjà inscrit sur la zone de contrôle : un même jugement refait ne doit pas compter un regard de plus.

6. **« AMÉLIORÉ » sur parole aux étapes sans score (remarque A20, reste sans propriétaire).** Aux étapes 1, 9, 10 et 11, la
   machine à boucles accepte « AMÉLIORÉ » avec un fichier JSON de deux champs écrit à la main (`boucle._preuve_sans_score`, cas
   « bon » du piège F12). À ces étapes, la boucle doit lancer elle-même le juge nommé (un script de la liste `JUGES` de
   `outils/empreintes.py`, avec ses arguments) et croire son code de retour et le rapport qu'il vient d'écrire, jamais un
   fichier présenté. Réécris F12 : le fichier écrit à la main est refusé, un vrai juge qui répond « bon » passe.
7. **Le compte des variantes ne repart pas à zéro (remarque T201, sans propriétaire).** Après un couronnement par une vraie
   hausse, le nombre de variantes repart à 1 : la deuxième meilleure du MÊME banc, déjà mesurée, se présente alors comme une
   idée neuve (couronnée à tort 8 fois sur 30 dans l'essai du contrôleur). Décision du chef de projet : dans une étape, le
   compte ne repart jamais à zéro (`essais.nombre_variantes` rend toutes les variantes inscrites à l'étape, couronnement ou
   non). Mesure le prix en puissance sur le banc de bruit de la famille B et écris-le ; piège B.
8. **Pertes rares (doute sérieux T202).** Pour un scalpeur à 99,5 % de trades gagnants (10 trades par jour) sur 100 journées,
   64,5 % des étapes de bruit voient un faux progrès (6,5 % à 150 journées, 0 % à 300) : avec quelques journées perdantes
   seulement, la comparaison ne sait rien du risque. C'est exactement le genre de stratégie que ce projet cherche. Ajoute à la
   comparaison une garde mesurée : quand le candidat ou le champion a trop peu de journées perdantes sur la période comparée
   pour que le risque annoncé (10 % par étape) tienne, la décision est « indéterminée » (pas de couronnement), avec la raison
   écrite. Choisis le seuil par la mesure (lois à 98 %, 99 % et 99,5 % de gagnants, 100 à 500 journées, journées liées ou non),
   montre que le taux de faux progrès repasse sous 10 % partout, et donne la puissance qui reste. Piège B. Refais ensuite
   `labo/mesures/niveau_prudent.py` si l'empreinte de `outils/stats.py` change.
9. **Reculs acceptés seulement d'avance (décision du chef de projet, §5 des règles : « garde si le score monte au-delà du bruit et
   que rien d'autre ne recule ; sinon, annule entièrement »).** Aujourd'hui, quand le score monte mais qu'une autre mesure
   recule, une phrase écrite à la fermeture du tour suffit pour déclarer « AMÉLIORÉ » (piège F10). Désormais un recul n'est
   acceptable que s'il a été écrit à l'OUVERTURE du tour, avec le pari (quelle mesure peut reculer, et pourquoi c'est le prix
   voulu de l'idée) ; un recul non annoncé ferme le tour en « RIEN DE MIEUX ». Adapte F10 et dis dans ton rapport ce que le
   banc de l'étape 2 (`labo/banc/tour_etape2.py`, qui passe déjà `reculs_acceptes` à l'ouverture) doit changer, sans y toucher.
10. **La comparaison seule ne connaît pas la période du champion (doutes S06 et T108).** `comparer.comparer` lancé à la main
    déclare gagnante la même stratégie testée sur une période deux fois plus longue ; seul `boucle.py` l'empêche (piège F22).
    Écris-le en tête de `outils/comparer.py` (une comparaison ne vaut que par la machine à boucles) et fais inscrire par la
    boucle, dans la ligne du journal, la période sur laquelle le champion a été jugé, pour que la porte puisse la contrôler.
11. **Juge des interdits : pertes encore ouvertes à la fin (note du réparateur « silence », sans propriétaire).** Dans
    `outils/interdits.py`, la règle « positions encore ouvertes en perte à la fin du test » compte toujours en nombre d'ordres
    (`> max(2, 0.002 * n)`) : des ordres poussières la diluent, alors que les plafonds voisins comptent maintenant en nombre
    d'ordres ET en part de l'exposition (fonction `_trop_nombreux`). Mets cette règle au même régime, sans toucher à rien d'autre
    dans ce juge ; mesure sur des listes honnêtes tirées au sort que les accusations à tort n'augmentent pas (donne le chiffre) ;
    piège J26 (il rate sur l'ancien code) ; famille J entièrement attrapée (une minute, sans verrou).

## Limites
- Chaque point a son piège, qui RATE sur le code d'avant. Familles à garder entièrement attrapées : A, B, F et J.
- Aucun seuil d'un juge ne bouge pour faire passer un piège. Rien d'autre ne change dans les juges. Ce qui concerne les portes,
  le verdict ou la livraison : « à faire ailleurs », dans ton rapport.
