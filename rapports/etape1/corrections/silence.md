# Corrections « silence » : ordres piégés par un arrêt imprévu de la source

Fichiers changés : `labo/moteur.py` (`vers_table`), `outils/interdits.py`, `outils/rejouer_ticks.py`, `outils/score.py` (notice),
`labo/mesures/horaire_habituel.py`, `rapports/etape1/horaire_habituel.json`, `outils/tests_pieges.py` (familles J et D).
Scripts des essais : `/tmp/claude-0/s/414212951476/scratchpad/corrections/essais/silence/`. Données lues : zone de recherche seulement.

Un silence imprévu = plus de 600 s sans cotation pendant l'ordre (`marche.traverse_silence`, seule définition).

## 1. Remarques

| Point | Statut | Ce qui a changé | Pièges |
|---|---|---|---|
| 1. colonne `silence` | corrigée | `vers_table(..., sec=marche["sec"])` et `table_au_tick(..., silence=...)` l'écrivent ; sans ces valeurs, pas de colonne ; ni la simulation ni les prix ne changent | J21, D43 |
| 2. juge des interdits | corrigée | tolérance réservée aux ordres marqués, bornée par deux plafonds mesurés | J21, J22, J23 |
| 3. rejeu au tick | corrigée | les marques du champion sont comparées à celles du juge ; fausses dans un sens ou l'autre : refus qui le dit | D43 |
| 4. mesure | corrigée | parts au réglage en vigueur, par indice et par durée ; 13 indices relancés | contrôle ci-dessous |
| 5. notice du score | corrigée | colonnes obligatoires, conseillées, facultatives ; texte seulement | aucun (texte) |
| 6. pièges | corrigée | J21 à J23, D43 ; ils ratent tous les quatre sur l'ancien code | |

## 2. Le juge des interdits

- **Position gardée d'une séance à l'autre, non marquée** : refus, comme avant, même une seule. Seul un vrai écrit (`True` ou 1)
  compte ; colonne absente, vide, fausse ou en texte = non marqué.
- **Position gardée et marquée** : tolérée si leur nombre reste sous `PART_SILENCE_SEANCE` = 0,5 % des ordres (plus 2,33
  écarts-types, au moins 3, comme les autres tolérances du juge). Au-delà : refus avec sa raison.
- **Stop dépassé après un silence** : c'était la seule autre règle qui accusait à tort à cause d'un silence. Les ordres marqués n'y
  comptent plus, tant que leur nombre reste sous `PART_SILENCE` = 3,5 % des ordres. Au-delà, l'excuse tombe pour tous, sans refus
  automatique.
- La perte reste comptée entière par le score.

### Calcul des plafonds
Ordres de 7 200 s, la plus longue durée mesurée, réglage en vigueur, 13 indices :

| | moyenne | pire indice | pires 12 mois | pires 3 mois | plafond |
|---|---|---|---|---|---|
| ordres qui traversent un silence | 0,672 % | 3,134 % (STOXX50) | 4,87 % (STOXX50) | 7,85 % (STOXX50) | **3,5 %** (1,1 fois le pire indice) |
| ordres sortis à une autre séance | 0,092 % | 0,292 % (JP225) | 0,355 % (JP225) | 0,665 % (SPN35) | **0,5 %** (1,7 fois le pire indice) |

Un seul plafond de 3,5 % pour les deux parts aurait laissé passer douze fois plus de positions gardées que le pire indice honnête.
Deux plafonds sont donc nécessaires. Celui de l'autre séance est un peu plus large que « juste au-dessus du pire » : il couvre aussi les
pires douze mois. Avec la marge, la liste peut contenir 4 positions gardées sur 300 ordres, 10 sur 1 000, 36 sur 5 000.

Si une stratégie place la part q de ses ordres dans des arrêts qui passent la séance, elle est refusée (tirages binomiaux) :

| q | 300 ordres | 1 000 | 5 000 |
|---|---|---|---|
| 0,29 % (pire indice honnête) | 0,2 % | 0,02 % | 0 % |
| 1 % | 18 % | 42 % | 98 % |
| 2 % | 72 % | 99 % | 100 % |

### Listes honnêtes tirées au sort
**Plafond de l'autre séance** : jusqu'à 200 listes par cas, STOXX50, JP225, AUS200, SPN35 et DE30, de 65 à environ 1 000 journées.
Pire taux d'accusation à tort :

| | 600 s | 1 800 s | 7 200 s |
|---|---|---|---|
| stratégie active toute la journée | 0 % | 0 % | 0 % |
| stratégie limitée à deux heures par jour | 0 % | 1 % | **18 %** (JP225) |

**Limite connue** : une stratégie honnête qui garde ses ordres deux heures et ne joue que deux heures par jour, à l'heure où la source
s'arrête, peut être refusée sur JP225. Il faudrait un plafond de plus de 1,5 % pour l'éviter, soit cinq fois le pire indice : le doute
va à la prudence. Un ordre plus court ou une autre heure règle le cas.

**Plafond des silences** (l'excuse est retirée ; ce n'est pas une accusation) : 60 listes par cas. Toute la journée, jamais à 600 et
1 800 s ; à 7 200 s, jusqu'à 43 % des listes sur STOXX50. Avec deux heures par jour, jusqu'à 12 %, 25 % et 49 % (STOXX50).

**Vrai moteur, juge complet** (`honnetes.py`) : 180 listes par mois, sur les pires mois de quatre indices.

| Mois | accusées, avec marques | accusées, sans marques |
|---|---|---|
| STOXX50 2023-05, 2022-01 (7 200 s) | 0, 1 | 98, 1 |
| JP225 2024-11, 2023-07 (7 200 s) | 0, 2 | 97, 129 |
| AUS200 2024-12, 2022-04 (7 200 s) | 0, 0 | 77, 98 |
| STOXX50 2023-07, 2023-11 (1 800 s, 4,7 % et 3,2 % d'ordres marqués) | 0, 1 | 0, 1 |
| JP225 2023-02, 2023-04 (1 800 s) | 0, 0 | 95, 118 |
| SPN35 2024-12, 2024-04 (7 200 s) | 53, 99 | 146, 157 |

- Les 2 listes de JP225 2023-07 dépassent le plafond de l'autre séance, sur un mois choisi parmi les pires.
- **SPN35 est accusé pour une autre raison** : spread déclaré invraisemblable, stop symbolique, et quelques lots augmentés. Sur 2024-04,
  en retirant tous les ordres marqués, 98 listes sur 180 restent accusées. Les silences n'y sont donc pour rien : le spread y est large
  (médiane 7,2 pb, 1 % des ordres au-dessus de 11,3 pb, maximum 30,7 pb, pour un plafond du juge à 20 pb). Rien n'a été changé : voir « à faire ailleurs ».
- Non essayé avec le vrai moteur : STOXX50 à 7 200 s pendant ses pires mois de silences.

## 3. La mesure (`labo/mesures/horaire_habituel.py`)

Relancée indice par indice derrière le verrou (`--indices`, `--partiels DOSSIER`), puis réunie ; 676 s de calcul au total. Contrôles :
`reglage_en_vigueur` = `reglage_choisi` = `labo/config/moteur.json` ; choix inchangé ; aucune part de l'ancien rapport ne change
(0,2159 % en moyenne et 1,221 % au pire à 1 800 s). La mesure lit jusqu'à 7 jours après la fin de l'année pour voir la reprise, jamais après le 2025-12-01.

Chaque case : % des ordres admis qui traversent un silence / % qui sortent à une autre séance.

| Indice | 600 s | 1 800 s | 7 200 s | pires 3 mois, 7 200 s |
|---|---|---|---|---|
| USTEC | 0,021 / 0,0054 | 0,061 / 0,0165 | 0,206 / 0,0442 | 0,70 / 0,166 |
| US500 | 0,027 / 0,0063 | 0,080 / 0,0191 | 0,288 / 0,0602 | 0,79 / 0,310 |
| US30 | 0,019 / 0,0054 | 0,058 / 0,0166 | 0,205 / 0,0489 | 0,70 / 0,233 |
| DE30 | 0,043 / 0,0017 | 0,123 / 0,0052 | 0,505 / 0,0164 | 1,77 / 0,272 |
| UK100 | 0,038 / 0,0053 | 0,109 / 0,0161 | 0,468 / 0,0696 | 1,50 / 0,397 |
| FR40 | 0,050 / 0,0062 | 0,137 / 0,0190 | 0,528 / 0,0838 | 1,11 / 0,581 |
| STOXX50 | 0,528 / 0,0006 | 1,221 / 0,0007 | 3,134 / 0,0024 | 7,85 / 0,055 |
| AUS200 | 0,104 / 0,0123 | 0,271 / 0,0382 | 0,855 / 0,1403 | 1,88 / 0,386 |
| JP225 | 0,113 / 0,0240 | 0,326 / 0,0711 | 1,189 / 0,2921 | 6,48 / 0,612 |
| HK50 | 0,013 / 0,0012 | 0,041 / 0,0038 | 0,153 / 0,0150 | 0,61 / 0,240 |
| NETH25 | 0,046 / 0,0112 | 0,134 / 0,0347 | 0,490 / 0,1575 | 0,90 / 0,549 |
| SPN35 | 0,083 / 0,0214 | 0,227 / 0,0672 | 0,660 / 0,2004 | 1,38 / 0,665 |
| CHINAH | 0,005 / 0,0055 | 0,017 / 0,0173 | 0,060 / 0,0595 | 0,23 / 0,230 |

## 4. Pièges

Résultats finals : **J 23/23 et A 43/43** (66/66 ensemble), **D 43/43**.

| Piège | Contenu | Ancien code |
|---|---|---|
| J21 | vrai moteur, 12 arrêts fabriqués (4 jusqu'à la séance suivante, 8 d'une heure) : 488 ordres, 16 marqués, 5 gardés, 10 loin au-delà du stop ; aucune infraction, perte dans le score ; sans les marques, la même liste est refusée | raté |
| J22 | marque absente, fausse, vide, en texte, une seule effacée au milieu de marques honnêtes, position gardée un jour de plus : refus | raté |
| J23 | 21 % d'ordres marqués, 6,6 % gardés : refus avec la raison du plafond, et stops de nouveau comptés | raté |
| D43 | marques effacées, vides, retirées ou ajoutées : refus ; liste honnête reconnue | raté |

L'excuse sur les stops est nécessaire : si on la coupe dans le nouveau code, J21 et J22 ratent.

**Pièges existants modifiés.** La réunion des branches en avait cassé plusieurs, sans lien avec les silences :
- J2 et J11 : ratés aussi sur la base intacte (18/20) ; lignes copiées à l'identique de la branche principale (9d6c400).
- Famille D : le score exige maintenant 100 journées (branche « compteur »), or ces pièges en avaient 64. D1, D2, D3, D6, D7 rataient et la
  famille s'arrêtait sur une erreur à D8, puis à D17. La période **notée** va maintenant jusqu'au 2024-06-29 (`FIN_JUGEE`, 107 journées) ; les données lues restent les trois mêmes mois,
  et les 43 dernières journées sont sans trade. Les ordres dont l'échéance dépasse les données lues ne sont plus pris. D17 à D19 : marché inventé de 140 journées au lieu de 80.
- D8 : il comparait les **trades** des témoins aux **ordres** de la stratégie. Le score réunit maintenant en un trade les ordres simultanés de même sens,
  et les positions d'un témoin se chevauchent : environ 9 200 trades pour 11 250 ordres. Le piège compare maintenant ordres et ordres ; la tolérance de 10 % ne change pas.

Aucun seuil de piège n'a été relâché.

## 5. Changements d'interface

- `moteur.vers_table(..., sec=None)` et `rejouer_ticks.table_au_tick(..., silence=None)` : colonne `silence` si l'argument est donné.
- `rejouer_ticks.meme_liste` compare les marques ; une liste sans colonne est lue comme « aucun ordre marqué ».
- `interdits.ordres_marques(table)`, `interdits.PART_SILENCE`, `interdits.PART_SILENCE_SEANCE` ; nouvelles raisons « perte laissée ouverte ».
- `horaire_habituel.py` : options `--partiels`, `--indices` ; champ `en_vigueur` du rapport, au total et par indice.
- `tests_pieges.py` : `FIN_JUGEE`, `_ordres_des_temoins`.

## 6. À faire ailleurs

1. **Tout code qui note une liste issue de `vers_table`** doit passer `sec=marche["sec"]` (`labo/banc/`, bancs suivants) : sinon un seul ordre
   piégé fait refuser la liste, et le rejeu au tick refuse le champion.
2. **`outils/porte.py`** : comparer le nombre d'ordres marqués de la liste du champion à `silences_imprevus_traverses.moteur_rapide.ordres` du rapport de rejeu.
3. **`outils/verdict_final.py` et la liste du testeur MT5** : calculer `silence` à partir des cotations du testeur, sinon un arrêt fait refuser la liste finale.
4. **`outils/temoin.py`** : rendre aussi le nombre d'ordres exécutés ; `trades_moyens` ne se compare plus au nombre d'ordres de la stratégie.
5. **SPN35** : le juge accuse des listes honnêtes sur le spread déclaré (plafond 20 pb) et le stop symbolique. À décider avant de retenir cet indice :
   mesurer un plafond propre à l'indice, ou l'écarter.
6. **Équipe « bis »** (famille D aussi) : reprendre `FIN_JUGEE`, D8 et D17 de cette branche.

## 7. Décisions à noter dans docs/DECISIONS.md

- Un ordre piégé par un arrêt imprévu de la source n'est pas une « perte laissée ouverte » : il est marqué par le moteur, vérifié par le rejeu au tick, et sa perte est comptée entière.
- Deux plafonds : 0,5 % des ordres pour ceux qui passent d'une séance à l'autre (refus au-delà) ; 3,5 % pour l'excuse sur le stop (l'excuse tombe au-delà).
- D035 est complétée : la règle du stop caché ignore les ordres marqués, dans cette limite.
- Le réglage `habitudes` ne change pas : la mesure complète redonne le même choix.

## 8. Après la contre-vérification

Une contre-vérification indépendante a classé le point 2 « partielle » et trouvé deux défauts (N1, N2). Cette section complète et remplace
ce qui précède là où les deux diffèrent.

| Point | Statut | Ce qui a changé | Piège |
|---|---|---|---|
| N1. marque crue sans regarder la durée | corrigée | `interdits.marques_possibles` : une marque ne vaut que si l'ordre dure plus de 600 s et au plus 4,75 jours ; sinon l'ordre compte comme non marqué | J24 |
| N2. plafonds comptés en nombre d'ordres | corrigée | `interdits._trop_nombreux` : chaque plafond vaut en nombre d'ordres **et** en part de l'exposition | J25 |
| 2. juge des interdits | corrigée au niveau de ce juge ; limite restante ci-dessous | N1 et N2 | J24, J25 |
| 6. pièges | corrigée | J24 et J25, qui ratent tous les deux avec l'ancien `interdits.py` (copie de 0fa97d7) | |

**Stops dépassés.** Même quand l'excuse tombait, la règle du stop caché comptait elle aussi en nombre d'ordres : 60 stops cachés noyés dans
9 000 poussières passaient encore, marqués ou non. La tolérance de 1 % vaut maintenant aussi en part de l'exposition (cas « 30 stops non marqués » de J25).

### Bornes de durée
- **600 s** : c'est la définition d'un silence (`trou_s`) ; un ordre plus court ne peut pas en traverser un. J24 vérifie que les deux valeurs restent égales.
- **4,75 jours** : la mesure donne maintenant la plus longue traversée (`plus_longue_traversee_s`). Les 13 indices ont été relancés un par un
  (762 s) ; tous les autres chiffres du rapport de mesure sont identiques à avant. J24 vérifie que la borne reste entre le pire mesuré et 5 % de plus.

| Ordres de 7 200 s | jours | | jours | | jours |
|---|---|---|---|---|---|
| UK100 | **4,59** | AUS200 | 4,54 | HK50, CHINAH | 3,67 |
| US30 | 3,25 | FR40, NETH25, SPN35 | 2,83 | JP225 | 2,50 |
| USTEC, US500 | 2,47 | DE30 | 2,37 | STOXX50 | 0,31 |

### Attaques du contre-vérificateur, rejouées (`attaques_verif.py`)
| Liste de 1 000 ordres | avant | après |
|---|---|---|
| 48 stops cachés marqués, ordres de 600 s | acceptée | refus |
| 9 positions gardées 30 jours ou 700 jours | acceptée | refus |
| 10 pertes gardées 5 jours, sorties en gain | score 1,070 | refus |
| 40 positions gardées et 9 000 poussières | acceptée | refus |
| 9 positions gardées de taille × 20 | acceptée par ce juge | refus |

### Accusations à tort
- **Tirages sur les ordres admis réels** (`exposition.py`) : 20 000 listes, 5 indices, 1 800 et 7 200 s, cinq façons de varier la taille. À 1 800 s, aucun refus.
  À 7 200 s, compter aussi l'exposition ajoute au plus 0,5 point de refus dans un cas (2 listes sur 400). L'excuse sur les stops tombe un peu plus souvent
  sur STOXX50 (au pire de 33,5 à 37,2 % des listes) ; ce n'est pas une accusation.
- **Vrai moteur, listes de six mois** autour des pires mois (`six_mois.py`) : 900 listes, taille fixe ou selon l'agitation (de × 0,5 à 2, et de × 0,2 à 5).
  Aucune refusée pour les silences, ni pour un stop caché.
- **Vrai moteur, un seul mois choisi parmi les pires** (`honnetes_expo.py`), 7 200, 1 800 et 600 s, tailles selon l'agitation. Listes refusées par le plafond de l'autre séance :

| Mois | listes | refus en nombre | refus dus à l'exposition seule |
|---|---|---|---|
| STOXX50 2023-05 et 2022-01 | 360 | 0 | 0 |
| JP225 2024-11 et 2023-07 | 360 | 2 | 0 |
| AUS200 2024-12 et 2022-04 | 360 | 1 | 1 |
| SPN35 2024-12 et 2024-04 | 360 | 0 | 11 |

  SPN35 a jusqu'à 5 % de refus sur son pire mois, quand la taille varie de 1 à 25. Ce cas disparaît sur six mois, et le score exige de toute façon 100 journées.
- **STOXX50, quatre pires mois de silences**, tailles selon l'agitation (`stoxx_tailles.py`) : 960 listes, aucune refusée pour les silences ni pour un stop caché.
  Neuf le sont pour une autre règle : huit pour un stop symbolique (plus de 10 % du capital en jeu, tailles jusqu'à × 5), une pour martingale (elle ne l'est plus sans ses ordres marqués)

### Limite restante
Sans le marché, ce juge ne peut pas savoir si un silence a vraiment eu lieu. Une fausse marque de durée **possible** (un ordre de 20 minutes, une
position gardée deux jours) reste crue tant que ces ordres sont rares : au plus 10 positions gardées et 48 stops excusés sur 1 000 ordres.
Seul le rejeu au tick l'arrête (D43), et la porte ne l'exige qu'à partir de l'étape 4.

### Changements d'interface
- `interdits.marques_possibles(table, durée)`, `interdits.SILENCE_MIN_S`, `interdits.SILENCE_MAX_S`. `interdits.ordres_marques` ne change pas (le rejeu au tick s'en sert).
- Messages complétés : durée admise d'une marque ; part de l'exposition gardée ou sortie au-delà du stop.
- `horaire_habituel.json` : champ `plus_longue_traversee_s` par indice et par durée, et pire indice.

### À faire ailleurs, en plus de la partie 6
1. **`outils/porte.py`** : avant l'étape 4, refuser une liste qui porte des ordres marqués sans rapport de rejeu au tick, ou exiger ce rejeu dès qu'il y a une marque.
2. **`labo/banc/etape2.py` et `labo/mesures/stop_cache.py`** appellent encore `vers_table` sans `sec`.
3. **`outils/interdits.py`, hors de cette mission** : la première règle du stop caché (« sans gap ») et celle des positions encore ouvertes en perte comptent toujours en nombre d'ordres.
   La première est couverte par la seconde règle, corrigée ici ; l'autre reste à revoir.

### Décisions à noter dans docs/DECISIONS.md
- Une marque « silence » ne vaut que pour un ordre de plus de 600 s et d'au plus 4,75 jours.
- Les plafonds des silences et la tolérance des stops dépassés valent en nombre d'ordres et en part de l'exposition.
- Limite connue : une stratégie honnête aux ordres de deux heures, jouée seulement deux heures par jour, peut être refusée sur JP225 (jusqu'à 18 % des listes).

### Pièges
J et A : 68/68 (J 25/25, A 43/43). D : 43/43.
