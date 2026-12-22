# Étape 2, banc d'essai — partie B1 : le champion doit pouvoir être rejugé par les juges

Tu travailles dans ton espace git (branche `etape2/pieces`). Code de recherche seulement : `labo/banc/`, `labo/mesures/`,
`labo/experiences/`, `rapports/etape2/`. **Aucun juge n'est modifié** (les juges sont la liste `JUGES` de
`outils/empreintes.py`) ; si un juge te bloque, écris-le dans ton rapport avec l'essai qui le montre, et contourne dans ton code.

À lire d'abord, en entier : `docs/REGLES.md` (§3, §5, §6), `docs/fiches/etape_02.md`, `rapports/etape2/mission_banc.md`,
`rapports/etape2/banc_partie_A.md` (ce que la partie A a fait, y compris « Après la relecture »), l'en-tête de
`labo/banc/etape2.py`, de `labo/banc/tour_etape2.py`, puis les notices (en-têtes) des juges que le champion d'une étape doit
passer : `outils/causalite.py`, `outils/temoin.py`, `outils/rejouer_ticks.py`, `outils/stabilite.py`, `outils/reproduire.py`,
`outils/interdits.py`, `outils/score.py`. Décisions récentes : `docs/DECISIONS.md`, lignes D058 à D068.

## Pourquoi cette mission

À la fin de l'étape 2, le premier du classement est un « champion » : une liste d'ordres officielle sur un indice. La porte de
l'étape relancera elle-même les juges sur ce champion. Il faut donc que le banc sache fournir, pour n'importe quel indice et
n'importe quelle variante : ses décisions, sa liste, **un générateur que le juge de causalité peut relancer sur un marché
qu'il a modifié**, ses voisins, et une commande qui refait la liste à partir de rien. La même trousse servira aux étapes 3 à 8.

## Points à traiter

1. **Levier par indice (décision D065).** Les tailles et le score officiel d'un indice se calculent avec SON levier :
   `score.plafonner_tailles(table, levier=score.levier_de_taille(sym))`, `score.calculer(..., levier_max=score.levier_du_compte(sym))`,
   et le plafond des tailles internes du banc (`labo/banc/calculs.py`, `fraction`, `rendement`). `labo/mesures/capital.py` lit
   `levier_retenu` au lieu d'un levier unique de 20. Essai : HK50 et SPN35 plafonnés à 9,75 ; NAS100 à 19,5 ; la liste
   officielle d'un petit indice passe `score.calculer` avec `levier_max=10`.

2. **Spread trop large.** Le juge des interdits refuse une liste dont trop d'ordres déclarent un spread au-dessus de
   `interdits.SPREAD_MAX` (en part du prix) : sur SPN35, aux heures creuses, le spread réel dépasse ce plafond. Le banc ne
   propose donc aucune décision à un instant où le spread dépasse ce plafond (lis la constante du juge, ne la recopie pas) :
   même règle pour tous les indices, comptée dans le rapport du banc (nombre et part des décisions écartées par indice). Essai.

   Le même juge refuse aussi une liste dont la MÉDIANE des spreads déclarés dépasse `interdits.SPREAD_MEDIAN_MAX` (10 pb du prix) ;
   sur SPN35 la médiane mesurée est de 7,2 pb : dis dans ton rapport, pour chaque indice, la médiane des spreads déclarés des
   listes du protocole « essai » et la part des listes qu'un coût multiplié par 1,5 ferait refuser (aucun seuil du juge ne bouge).
3. **Colonne `silence`.** La liste officielle est faite avec `moteur.vers_table(..., sec=marche["sec"])` : un ordre piégé par un
   arrêt imprévu de la source porte la marque, le juge des interdits le tolère, le rejeu au tick la vérifie. Essai sur marché
   fabriqué (un arrêt imprévu au milieu d'un ordre) et, derrière le verrou, sur un mois réel qui contient un tel ordre (le
   rapport `rapports/etape1/corrections/silence.md` en cite).

   Même chose pour `labo/mesures/stop_cache.py` (il note des listes issues de `vers_table` : sans la marque, un seul ordre piégé
   fait refuser la liste). La marque n'est crue par le juge que pour un ordre de plus de 600 s et d'au plus 4,75 jours.
4. **Recette du champion.** Le banc enregistre tout ce qu'il faut pour refaire les décisions d'un indice SANS réapprendre :
   pour chaque pli de la marche en avant, le modèle (LightGBM au format texte) ou la règle retenue, le réglage choisi, les
   dates du pli ; le tout dans `rapports/etape2/bancs/<variante>/recettes/<SYM>_<protocole>/` (jamais sous `donnees/`), avec un
   fichier `recette.json` qui liste ces fichiers et leurs empreintes SHA-256. Les modèles sont déterministes (graine fixée, un
   seul fil pour l'apprentissage si c'est nécessaire à l'égalité au bit près : mesure-le).

5. **Générateur pour le juge de causalité.** Écris `labo/banc/generateur.py` : à partir d'une recette, une fonction
   `f(marche) -> colonnes` (t_dec, sens, tp, sl, duree_max, fraction si elle varie) qui respecte le contrat écrit en tête de
   `outils/causalite.py` : elle ne lit QUE le marché qu'on lui donne (bougies M1 et indicateurs recalculés à partir de ce
   marché avec le même code que `labo/banc/jeu.py` et `labo/banc/indicateurs.py`, jamais le jeu de données v3 ni rien sous
   `donnees/`), les fichiers de la recette déclarés dans `f.fichiers` et lus par `open`, avec `f.elan_jours` et
   `f.portefeuille`. Le pli (donc le modèle) se choisit par la date des secondes du marché. Le juge appelle un générateur
   nommé « module:fonction » : prévois un petit module par champion (par exemple `labo/banc/champions/etape2_<SYM>.py`, écrit
   par une commande du banc) qui construit cette fonction à partir de la recette.
   Exigence : sur le vrai marché, le générateur redonne EXACTEMENT les décisions du banc (instant, sens, objectif, stop,
   durée, taille), sinon le juge refuse le champion. Essaie-le sur marché fabriqué puis sur un indice réel.

6. **Trousse des pièces, en répétition.** Avec le protocole « essai » (ses chiffres ne servent à aucune décision) et dans un
   bac à sable pour les journaux (comme `labo/banc/essais_banc.py --reel`), fais passer à un champion d'essai, sur un indice,
   les juges dans l'ordre : `temoin.juger_fichiers`, `causalite.juger_fichiers`, `rejouer_ticks.juger_fichiers`, puis la
   commande de reproductibilité (ajoute à `officiel` l'option `--sortie` qu'attend `outils/reproduire.py`, lis sa notice).
   Pour la stabilité, prépare l'entrée (`stabilite.juger` : voisins = réglages voisins du champion, chacun avec sa liste)
   SANS lire la zone de contrôle : la liste de contrôle se fera une seule fois, à la porte. Écris une commande
   `python3 -m labo.banc.pieces ...` qui produit toutes ces pièces pour un champion donné, et dis pour chaque juge ce qu'il a
   répondu et pourquoi. Un champion d'essai perdant sera dit « ne bat pas le hasard » : c'est normal ; ce qui compte ici est
   que chaque juge reconnaisse la liste, les décisions et le générateur, et qu'aucun ne plante.

7. **Autres familles pour les tours.** La porte demande au moins trois familles d'idées essayées. Écris deux variantes de
   plus, de familles différentes des deux existantes (`signaux_simples`, `ia_direction`), en fichiers
   `labo/banc/variantes/<nom>.json` que le banc sait déjà lire ou avec le code qu'il faut : par exemple l'IA qui filtre les
   signaux des règles, ou une IA qui choisit parmi plusieurs objectifs et stops. Ne les lance pas sur les vraies journées de
   test : essais sur marché fabriqué et protocole « essai » seulement. Pour chacune, écris le pari (ce qu'on en attend et
   pourquoi) en deux phrases dans ton rapport.

8. **Durée et mémoire.** Les bancs complets n'ont jamais été chronométrés. Ajoute au banc une option qui s'arrête avant tout
   calcul sur les journées de test (apprentissage et validation seulement, rien de calculé ni d'affiché sur le test), et
   mesure avec elle la durée et la mémoire du banc IA « long » sur USTEC (derrière le verrou, en arrière-plan). Donne
   l'estimation pour 13 indices et dis combien de fils sont raisonnables.

9. **Essais et rapport.** Ajoute un essai à `labo/banc/essais_banc.py` pour chaque point ; `python3 -m labo.banc.essais_banc`
   reste vert. Rapport : `rapports/etape2/banc_partie_B1.md` (ce qui a changé, essais, limites, ce qui reste pour la partie
   B2 : fiche du champion au format de la porte, liste de contrôle, défi).

## Limites

- Pas de banc complet sur les protocoles « long » ou « court » (hors le point 8, sans test) ; jamais le vrai compteur des
  essais ni les vrais journaux (bac à sable) ; aucune lecture de la zone de contrôle ni de la zone scellée.
- Rien dans `MQL5/`, `tools/`, `results/`, `README.md`, le `.gitignore` de la racine. Pas de réseau, pas d'installation.
- Écris en français simple. Aucun nom de modèle d'IA du commerce dans les fichiers du projet.
