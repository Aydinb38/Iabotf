# Mission M2b — le catalogue traduit en signaux

À relire par le chef de projet au moment du lancement (rapports de M0 et de M2, catalogue au format 2).
Elle part quand M2 (le langage) et le catalogue sont réunis. Plusieurs personnes y travaillent : un trieur, des traducteurs
par lots, **un relecteur par lot qui n'a rien traduit**, un assembleur, un vérificateur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/occ_m2b`, branche `etape3/m2b`. Aucun calcul lourd, aucune donnée de marché.

**Elle se fait en plusieurs passes.** La première traite toutes les hypothèses d'étape 3. Les suivantes, après chaque lot de
primitives (mission M2c), ne traitent que les hypothèses que ce lot débloque (le texte de lancement donne leur liste) : les
fichiers des passes d'avant ne sont pas retouchés, sauf pour une ligne que le vérificateur refuse. Une passe suivante lit
aussi le rapport du lot de M2c : une primitive que M2c a refusé d'écrire rend l'hypothèse « non testable : primitive
impossible », sauf si la fiche permet une fenêtre qui tient dans ce que M2c dit possible.

## À lire d'abord

`rapports/etape3/preparation/missions/CONSIGNES.md` ; `rapports/etape3/preparation/conception_labo.md` (sections 1, 2, 5.4,
6.2 « Ordre des hypothèses », 6.4 les états, et les interdits de la section 7) ; le rapport de M2 et
`labo/experiences/occasions/occ_regles.py` (le langage, son vérificateur) ; `occ_formats.py` (tranches, variables jouables et
hors de portée) ; `labo/portable/variables.py` (la `TABLE`) ; `docs/recherche/catalogue_etape3.json` ;
`rapports/etape3/preparation/mission_synthese_idees.md` (les règles de vérité : elles valent ici) ; pour chaque hypothèse, ses
fiches dans la section 3 de `docs/recherche/sources/complement_etape3.md` ; `labo/banc/signaux.py` (règles de l'étape 2) ;
les décisions D127, D129, D134 à D139, D141 et D142.

## Le but

Chaque hypothèse d'étape 3 du catalogue (hors `retirees`) finit dans **un** état, écrit dans
`rapports/etape3/preparation/construction/m2b_traduction.json` (format « traduction » de `occ_formats.py` ; s'il n'y est pas
encore, pose-le dans une fonction nommée et dis-le) :

| État | Quand |
|---|---|
| `traduite` | toutes ses variables sont des lignes jouables de la `TABLE` : elle a ses signaux dans la table |
| `attend une primitive` | il lui manque une ou plusieurs primitives : elles sont décrites (une phrase précise chacune, sans calcul caché, avec les colonnes de bougies qu'elles lisent), regroupées, et l'hypothèse porte le nom de son lot |
| `information seulement` | la règle de la fiche **pose une condition** sur une des 12 variables hors de portée (D127), ou n'a aucune condition de prix : écrite avec `generable=False`, avec les variables de la `TABLE` (les 12 comprises) |
| `non testable` | donnée absente chez nous ; mesure impossible avec ce que le juge donne au bot (aucune variable de la `TABLE`, les 12 comprises, ne l'écrit) ; calendrier absent ; primitive impossible ; ou règle trop vague pour être écrite sans inventer : avec la raison |

`variables_socle`, dans le catalogue, est une **aide**, pas une liste de conditions. Une variable hors de portée ne compte que
si la règle de la fiche pose une condition dessus. `cout_sigma` et `spread_hab3`, cités presque partout comme contexte, se
laissent de côté : le coût est déjà compté dans les issues et par les juges.

Chaque entrée porte aussi, recopiés du catalogue : sa famille, son gain attendu, son coût, sa fréquence et ses `indices` ; puis
sa raison, son lot de primitives (ou rien), `famille_controlee` s'il y a lieu (règle 9), et ses alias, chacun avec son sens,
sa tranche, `generable` et ses seuils réglables.

## Règles de traduction (elles priment)

1. **Rien que la fiche.** Une condition, un sens, une heure viennent de la fiche. Ce que la fiche ne dit pas n'est pas ajouté. Si une
   seule des conditions de la règle est non testable, l'hypothèse l'est, sauf si la fiche donne aussi la règle sans elle.
2. **Aucun seuil inventé, aucun souvenir de marché.** Un seuil donné par la source dans une unité que le socle sait lire devient
   `F(valeur, "Nxxx")`. Tout autre seuil est réglable : `R(nom)`, et sa valeur viendra des raretés mesurées. Un seuil en points
   d'une source n'est pas converti de tête : il devient réglable, et la fiche est citée.
3. **Un alias par sens et par tranche.** « Les deux » sens fait deux alias. Une hypothèse qui nomme plusieurs tranches fait un
   alias par tranche nommée, avec les mêmes conditions, sauf si la fiche dit « toute la journée » (une seule ligne, tranche
   entière). Un sens ou une tranche que la fiche n'étaye pas n'est pas fabriqué ici.
4. **Quatre conditions au plus, reliées par ET, et deux seuils réglables au plus par signal.** Une condition de trop prend une
   constante donnée par la source ; sinon la règle est coupée en deux signaux (plan, section 2). Une idée à deux branches
   fait deux signaux. Une idée qui ne tient pas dans le
   langage (ordre en attente, stop suiveur, sortie spéciale, mémoire d'un trade passé) est écrite pour sa **situation d'entrée**
   seulement ; le reste est noté pour les étapes 5 à 7, sans être traduit.
5. **Les sorties ne se traduisent pas** : à l'étape 3 il y a trois sorties fixes pour tous.
6. `raison` : une phrase tirée de la fiche, qui dit pourquoi un avantage pourrait exister. `fiches` : celles de l'hypothèse.
7. **Règles proches de l'étape 2** : déclarées par le texte seulement, avec la première fonction de M2 (toutes les conditions
   d'une règle du banc se retrouvent dans le signal, même sens). Le compte des minutes communes se fera à la livraison du jeu, pas ici.
8. **Hypothèse faite pour un autre indice.** L'indice du robot n'est pas connu pendant la traduction, et il ne change rien à
   l'écriture : une hypothèse se traduit pour « l'indice du robot », quel que soit l'indice de sa source. L'entrée recopie
   `indices` du catalogue et n'écrit pas `transposee` : c'est le plan des tours qui le posera, quand l'indice du robot sera
   connu. Une tranche propre à une place (« ouverture de Francfort ») reste celle de
   la fiche : le plan des tours la gardera si l'indice du robot cote à cette heure.
9. **Familles hors des treize de la fiche** (calendrier et annonces, nouvelles et chocs, flux, modèle appris) : traduites
   comme les autres ; le plan les rangera dans les tours de complément. **Témoin négatif** : l'entrée dit quelle famille il
   contrôle (`famille_controlee`), d'après sa fiche ; il sera mesuré dans le tour de cette famille.
   **Calendrier.** Ce qui se calcule depuis la date et les jours fériés déjà embarqués dans le projet (fin de mois, rang du
   jour dans le mois ou la semaine, troisième vendredi) est une primitive permise. Ce qui demande une liste de dates
   publiées (banques centrales, statistiques, adjudications, résultats) est « non testable : calendrier absent ».
   **Personne n'écrit une date d'annonce de mémoire**, ni ne la cherche sur le web.
10. Personne ne regarde un gain, ni même une donnée de marché : cette mission est un travail de texte. La règle « condition de
    prix utile » (20 %) demande des données : elle sera vérifiée au tri rapide de chaque tour, pas ici.

## Déroulement

1. **Trier** (une personne) : la liste de travail, dans l'ordre du plan (gain attendu ÷ coût, puis fréquence, puis
   identifiant), coupée en lots d'une quinzaine d'hypothèses de la même famille ; l'état prévu de chacune ; la liste des
   primitives demandées, dédoublonnée et regroupée en **lots de primitives** de même nature (les plus demandées par les
   hypothèses à gain « élevé » ou « moyen » d'abord), chacun avec les hypothèses qui l'attendent ; le nombre d'alias prévu par
   famille et par gain attendu (un tour mesure 120 variantes au plus ; le plan des tours fera autant de tours qu'il en faut,
   « élevé » et « moyen » d'abord : le trieur donne seulement les comptes).
2. **Traduire** (une personne par lot, en même temps) : chacune écrit dans **son** fichier
   `labo/experiences/occasions/occ_table_<nom>.py` (nom en minuscules, sans accent ni chiffre : la famille, suivie d'une lettre
   s'il y a plusieurs lots) ; jamais deux personnes dans le même fichier. Elle peut vérifier son seul fichier avec
   `occ_regles.verifier(signaux, catalogue)`.
3. **Relire** (une autre personne par lot, contexte neuf) : chaque ligne est comparée à sa fiche, mot à mot, et reçoit un
   verdict signé dans `m2b_relecture.json` : `fidèle`, `corrigée` (avec la correction) ou `refusée` (avec la raison).
   **100 % des lignes**, les états « non testable », « information seulement » et « attend une primitive » compris.
4. **Assembler** (une personne) : la table réunie, `occ_regles.verifier()` sans défaut, la batterie de M2 relancée, les
   comptes par famille et par tranche, le tableau famille × tranche (matin et après-midi des États-Unis et au moins une tranche
   européenne doivent être couverts, sinon c'est écrit), et le rapport `rapports/etape3/preparation/construction/m2b.md`.
5. **Vérifier** (une personne au contexte neuf, qui n'a ni traduit, ni relu, ni assemblé), puis réparer.

Les primitives ne s'écrivent pas ici : chaque lot est une mission M2c (Python, jumelle MQL5, essai d'égalité dans le vrai
MT5, batterie du socle). Une primitive qui lirait une colonne que le juge ne donne pas au bot (sens des ticks, spread, second
indice) n'est pas demandée à M2c : l'hypothèse est « information seulement » si une forme de sa règle s'écrit avec les
variables de la `TABLE`, les 12 hors de portée comprises ; sinon « non testable : mesure impossible avec ce que le juge donne
au bot ».

## À prouver

1. Chaque hypothèse d'étape 3 du catalogue a un état et une raison ; aucune hypothèse retirée (D134, D136) n'est traduite.
2. `occ_regles.verifier()` : aucun défaut ; chaque alias est unique ; chaque constante a son origine.
3. Relecture signée de 100 % des lignes ; pour dix lignes tirées avec une graine, le rapport montre la fiche et la règle côte à côte.
4. Aucun seuil chiffré sans fiche : la liste de `occ_regles.constantes()` est dans le rapport, chaque valeur avec sa fiche.
5. Le tableau famille × tranche, et la liste des tranches et des familles sans signal jouable, avec la raison.
6. La liste des lots de primitives : pour chacun, ses primitives (phrase précise, colonnes lues, historique nécessaire), les
   hypothèses qui l'attendent, et combien sont à gain « élevé » ou « moyen ».
7. Le nombre d'alias par famille et par gain attendu, et le nombre de variantes que cela demande (6 par alias, 3 s'il n'a aucun seuil réglable).
8. `m2b_traduction.json` passe le vérificateur de format ; chaque alias de la table y est, et l'inverse.

## Interdits (en plus des consignes)

Ouvrir une donnée de marché ; écrire un seuil de mémoire ; traduire une hypothèse retirée ; modifier le langage ou le socle ;
laisser une ligne sans relecture.
