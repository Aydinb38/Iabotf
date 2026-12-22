# Corrections « ter2 » : une liste déjà inscrite à une étape antérieure garde le compte de son étape (D078)

**Statut du point unique : CORRIGÉ.** Aucun seuil existant n'a bougé, `stats.py` non plus.

## Ce qui a changé

- **`outils/essais.py`**
  - `la_meme_liste` : même empreinte, ou même Sharpe journalier (à un millionième près) sur autant de journées. C'est la règle qui existait
    dans la machine à boucles, déplacée ici avec sa constante `SHARPE_EGAL`.
  - `_dans_le_banc` : un des Sharpe d'une ligne est celui du candidat, à 1e-10 près (`SHARPE_DE_BANC`), sur autant de journées.
  - `_etapes_d_origine` : les étapes antérieures où la liste est reconnue. Les essais inscrits avant tout tour y comptent sous leur vraie étape.
  - `_inscrire_comparaison` : si la liste est reconnue, ses variantes et son rang ajoutent ceux de chaque étape d'origine, en entier.
  - `_nombre_comparaisons` : le rang des listes suivantes ne compte pas ce que la liste reconnue a apporté. Une idée neuve
    présentée après elle garde le rang qu'elle aurait eu.
- **`outils/boucle.py`** : `_reculs_annonces` appelle `essais.la_meme_liste`. Son comportement est le même.
- **`outils/comparer.py`** : deux lignes de l'en-tête. Le Sharpe et le nombre de journées étaient déjà transmis.
- **`outils/tests_pieges.py`** : piège B27.

## Fausses rencontres : quelle tolérance pour un banc ?

Part des candidats **neufs** (bruit) dont le Sharpe tombe par hasard sur un de ceux du banc. 100 000 candidats contre 200, 100 et 60 bancs.

| Journées | Variantes du banc | 1e-6 | 1e-8 | 1e-9 | **1e-10 (retenu)** | 1e-9 relatif |
|---|---|---|---|---|---|---|
| 100 | 1 000 | 0,56 % | 0,005 % | 0,0005 % | **0,0001 %** | < 0,0001 % |
| 100 | 10 000 | 5,4 % | 0,055 % | 0,006 % | **0,0005 %** | 0,0003 % |
| 100 | 50 000 | 23,9 % | 0,28 % | 0,027 % | **0,003 %** | 0,002 % |
| 300 | 1 000 | 0,97 % | 0,010 % | 0,0009 % | **0,0001 %** | < 0,0001 % |
| 300 | 10 000 | 9,2 % | 0,097 % | 0,010 % | **0,0009 %** | 0,0003 % |
| 300 | 50 000 | 37,4 % | 0,49 % | 0,049 % | **0,005 %** | 0,002 % |
| 1 260 | 1 000 | 2,0 % | 0,021 % | 0,002 % | **0,0002 %** | 0,0001 % |
| 1 260 | 10 000 | 17,9 % | 0,20 % | 0,020 % | **0,002 %** | 0,0004 % |
| 1 260 | 50 000 | 59,9 % | 1,0 % | 0,10 % | **0,010 %** | 0,002 % |

Une erreur de ce genre rend le juge plus sévère pour ce candidat ; elle ne couronne jamais de bruit.

Écart entre le Sharpe calculé par le banc sur ses gains et celui du vrai juge sur la liste d'ordres, au pire (20 à 40 listes par cas ;
100, 300 et 1 260 journées ; gains du jour de 0,004 % à 1 % d'écart-type) :

| Calcul du banc | Écart le plus grand |
|---|---|
| tel quel, ou en matrice | 5,5e-13 |
| ordres mélangés, écrits puis relus en parquet | 5,5e-13 |
| nombres à 32 bits | 8,1e-08 : **pas reconnu** |

1e-10 laisse donc une marge de presque 200 sur l'écart de calcul, et moins d'une fausse rencontre sur 10 000 dans le pire cas (0,0098 %).
Une tolérance absolue a été préférée à une relative : elle reste sûre pour un Sharpe proche de zéro.

## Piège B27, avant et après

« Avant » : le nouveau `tests_pieges.py` lancé sur une copie des juges de a00dda7.

| | avant | après |
|---|---|---|
| étapes où une des trois suivantes d'un banc de 1 000 est couronnée à l'étape 4 | 24 / 40 | 0 / 40 (permis : 3) |
| variantes comptées pour ces suivantes | 1 | 1 000 |
| vrai progrès neuf, présenté juste après elles, couronné | 40 / 40 | 40 / 40 |
| rang et variantes de ce vrai progrès | 4 et 1 | 4 et 1 |
| **résultat** | **RATÉ** | **ATTRAPÉ** |

La limite de 3 sur 40 est plus stricte que « 5 % avec la marge de mesure » (4 sur 40). Le piège vérifie aussi chaque façon de reconnaître (Sharpe d'un banc, empreinte d'un banc,
liste notée à deux étapes, déjà comparée, à peine réécrite), trois listes qui doivent rester neuves (Sharpe voisin à 1e-8, autre nombre
de journées, idée neuve à la fin), la trace écrite, et le refus d'une trace abîmée.

Mesure du contre-vérificateur refaite avec les Sharpe des bancs inscrits, 60 étapes par banc :

| Variantes du banc | avant | après |
|---|---|---|
| 50 | 7 | 0 |
| 200 | 18 | 0 |
| 1 000 | 23 | 0 |

(Il avait trouvé 7, 17 et 25, sur d'autres tirages.)

Une erreur de cette correction même a été trouvée en route : le champ `origine` de la ligne était écrasé par la liste des étapes. Corrigé ;
B27 le contrôle et ratait sur cette version.

## Familles relancées en entier sur le code final

A 46/46, F 42/42, J 27/27, B 27/27 (18 minutes). C, D, E, G, H, I et K n'ont pas été lancées. J lit un mois réel de la zone de recherche : elle est passée
derrière le verrou. Les liens de `donnees/` manquaient dans l'espace de travail ; ils ont été refaits comme dans les autres (rien dans git).

**Incident** : l'essai de mesure a d'abord fabriqué des listes de 1 260 journées qui débordaient sur la zone de contrôle, hors du bac à sable.
Le gardien les a refusées (aucune donnée lue), mais il a compté 160 refus dans le registre de cet espace. Ces refus ne sont pas enregistrés dans git :
le fichier a été remis à sa version de base, car il n'est pas dans la mission. Le registre du projet n'a pas été touché.

## Changements d'interface

- Ligne `comparaison` du compteur, seulement si la liste est reconnue : `etapes_d_origine` (liste), `variantes_d_origine`, et en plus de la mission
  `comparaisons_d_origine` (sans lui, le rang des idées neuves suivantes aurait gonflé). `rang` et `variantes` comprennent déjà ces nombres.
  Une ligne où ces champs se contredisent est un journal abîmé. Les lignes déjà écrites restent lisibles.
- `essais.la_meme_liste`, `essais.SHARPE_EGAL`, `essais.SHARPE_DE_BANC` : nouveaux. `boucle.SHARPE_EGAL` n'existe plus (personne d'autre ne s'en servait).

## Limites

- Une liste dont on change assez d'ordres pour bouger son Sharpe n'est pas reconnue.
- Un banc inscrit sans Sharpe ni empreinte ne permet aucune reconnaissance ; un banc sans son nombre de journées non plus (par le Sharpe).
- Une liste de banc rejugée sur une autre période (autre nombre de journées ou autres dates) n'est pas reconnue par son Sharpe.
- Un banc qui calcule en 32 bits, qui arrondit ses Sharpe, ou qui les mesure par une simulation plus simple que le moteur, n'est pas reconnu.
- Seules les étapes de numéro plus petit comptent : une liste vue à l'étape 5 puis représentée à l'étape 3 passe pour neuve.

## À faire ailleurs

- **Bancs des étapes** (`labo/banc/etape2.py`, puis ceux des étapes 3 à 8) : inscrire avec `jours` les Sharpe tels que le juge du score les calcule
  (`sharpe_jour`, 64 bits, sans arrondi). Aujourd'hui, l'étape 2 inscrit les Sharpe de sa propre mesure des réglages, et l'empreinte du banc, pas
  celle d'une liste d'ordres : une liste refaite par le moteur ne serait en général reconnue que si elle a aussi été notée par le juge.
- **Témoin** (`outils/temoin.py`) : la commande lit `essais.compte(etape)["n_essais"]`, qui ne contient que l'étape en cours. Pour une stratégie venue
  d'une étape antérieure, il faudrait ajouter `variantes_d_origine`. En attendant, l'option `--variantes` permet de donner le nombre complet.
- **Porte** (`outils/porte.py`) : quand elle relance le témoin d'un champion, passer ce nombre. Elle peut le lire dans la ligne `comparaison`
  du champion au compteur. Avis : oui pour les deux, c'est la même sélection.
- **Boucle** : `_reculs_annonces` ne reconnaît toujours pas une liste vue seulement parmi les Sharpe d'un banc (même règle qu'avant, hors mission).

Les trois autres équipes n'ont rien à changer pour que cette correction marche.

## Décisions à noter dans docs/DECISIONS.md

- Une liste est reconnue dans un banc si un des Sharpe du banc est le sien à 1e-10 près, sur autant de journées.
- Une liste reconnue porte le rang et les variantes de toutes ses étapes d'origine ; les idées neuves présentées après elle n'en paient rien.
- Tout banc doit inscrire les Sharpe du juge et leur nombre de journées, sinon ses listes ne sont pas suivies d'une étape à l'autre.
