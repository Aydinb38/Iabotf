# Mission M2b — le catalogue traduit en signaux

À relire par le chef de projet au moment du lancement (rapports de M0 et de M2, catalogue au format 2).
Elle part quand M2 (le langage) et la passe de complément du catalogue sont réunies. Plusieurs personnes y travaillent :
un trieur, des traducteurs par lots, **un relecteur par lot qui n'a rien traduit**, un assembleur.
Espace : `/tmp/claude-0/s/414212951476/scratchpad/wt/occ_m2b`, branche `etape3/m2b`. Aucun calcul lourd, aucune donnée de marché.

## À lire d'abord

`rapports/etape3/preparation/missions/CONSIGNES.md` ; `rapports/etape3/preparation/conception_labo.md` (sections 1, 2, 5.4,
6.2 « Ordre des hypothèses », 6.4 les états, et les interdits de la section 7) ; le rapport de M2 et
`labo/experiences/occasions/occ_regles.py` (le langage, son vérificateur) ; `occ_formats.py` (tranches, variables jouables et
hors de portée) ; `labo/portable/variables.py` (la `TABLE`) ; `docs/recherche/catalogue_etape3.json` ;
`rapports/etape3/preparation/mission_synthese_idees.md` (les règles de vérité : elles valent ici) ; pour chaque hypothèse, ses
fiches dans la section 3 de `docs/recherche/sources/complement_etape3.md` ; `labo/banc/signaux.py` (règles de l'étape 2) ;
les décisions D127, D129, D134, D135.

## Le but

Chaque hypothèse d'étape 3 du catalogue (hors `retirees`) finit dans **un** état, écrit dans
`rapports/etape3/preparation/construction/m2b_traduction.json` :

| État | Quand |
|---|---|
| `traduite` | toutes ses variables sont des lignes jouables de la `TABLE` : elle a ses signaux dans la table (un alias par sens) |
| `attend une primitive` | il lui manque une ou plusieurs primitives : elles sont décrites (une phrase précise chacune, sans calcul caché), regroupées, et l'hypothèse porte le numéro de son lot |
| `information seulement` | elle a besoin d'une des 12 variables hors de portée (D127) ou n'a aucune condition de prix : écrite avec `generable=False` |
| `non testable` | donnée absente chez nous, ou règle trop vague pour être écrite sans inventer : avec la raison |

## Règles de traduction (elles priment)

1. **Rien que la fiche.** Une condition, un sens, une heure viennent de la fiche. Ce que la fiche ne dit pas n'est pas ajouté.
2. **Aucun seuil inventé, aucun souvenir de marché.** Un seuil donné par la source dans une unité que le socle sait lire devient
   `F(valeur, "Nxxx")`. Tout autre seuil est réglable : `R(nom)`, et sa valeur viendra des raretés mesurées. Un seuil en points
   d'une source n'est pas converti de tête : il devient réglable, et la fiche est citée.
3. **Un sens par ligne.** « Les deux » fait deux alias. Un sens que la fiche n'étaye pas est une autre hypothèse, déjà marquée
   « non étayée » dans le catalogue : on ne le fabrique pas ici.
4. **Quatre conditions au plus, reliées par ET.** Une idée à deux branches fait deux signaux. Une idée qui ne tient pas dans le
   langage (ordre en attente, stop suiveur, sortie spéciale, mémoire d'un trade passé) est écrite pour sa **situation d'entrée**
   seulement ; le reste est noté pour les étapes 5 à 7, sans être traduit.
5. **Les sorties ne se traduisent pas** : à l'étape 3 il y a trois sorties fixes pour tous.
6. `raison` : une phrase tirée de la fiche, qui dit pourquoi un avantage pourrait exister. `fiches` : celles de l'hypothèse.
7. **Règles proches de l'étape 2** : déclarées par la fonction que M2 a livrée.
8. Personne ne regarde un gain, ni même une donnée de marché : cette mission est un travail de texte.

## Déroulement

1. **Trier** (une personne) : la liste de travail, dans l'ordre du plan (gain attendu ÷ coût, puis fréquence, puis
   identifiant), coupée en lots d'une quinzaine d'hypothèses de la même famille ; l'état prévu de chacune ; la liste des
   primitives demandées, dédoublonnée et regroupée en lots de primitives (les plus demandées par les hypothèses à gain
   « élevé » ou « moyen » d'abord).
2. **Traduire** (une personne par lot, en même temps) : chacune écrit dans **son** fichier `occ_table_<famille>.py` ou dans un
   fichier de lot que l'assembleur réunira ; jamais deux personnes dans le même fichier.
3. **Relire** (une autre personne par lot, contexte neuf) : chaque ligne est comparée à sa fiche, mot à mot, et reçoit un
   verdict signé dans `m2b_relecture.json` : `fidèle`, `corrigée` (avec la correction) ou `refusée` (avec la raison).
   **100 % des lignes**, les états « non testable » et « information seulement » compris.
4. **Assembler** (une personne) : la table réunie, `occ_regles.verifier()` sans défaut, la batterie de M2 relancée, les
   comptes par famille et par tranche, le tableau famille × tranche (matin et après-midi des États-Unis et au moins une tranche
   européenne doivent être couverts, sinon c'est écrit), et le rapport `rapports/etape3/preparation/construction/m2b.md`.

Les lots de primitives ne s'écrivent pas ici : chacun fera une petite mission à part (Python, jumelle MQL5, essai d'égalité
dans le vrai MT5, batterie du socle), entre deux tours, dans l'ordre du plan.

## À prouver

1. Chaque hypothèse d'étape 3 du catalogue a un état et une raison ; aucune hypothèse retirée (D134) n'est traduite.
2. `occ_regles.verifier()` : aucun défaut ; chaque alias est unique ; chaque constante a son origine.
3. Relecture signée de 100 % des lignes ; pour dix lignes tirées avec une graine, le rapport montre la fiche et la règle côte à côte.
4. Aucun seuil chiffré sans fiche : la liste de `occ_regles.constantes()` est dans le rapport, chaque valeur avec sa fiche.
5. Le tableau famille × tranche, et la liste des tranches et des familles sans signal jouable, avec la raison.
6. La liste des lots de primitives, avec pour chacun les hypothèses qui l'attendent.

## Interdits (en plus des consignes)

Ouvrir une donnée de marché ; écrire un seuil de mémoire ; traduire une hypothèse retirée ; modifier le langage ou le socle ;
laisser une ligne sans relecture.
