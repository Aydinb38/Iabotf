# La synthèse des idées de l'étape 3 : 256 fiches rangées en 308 hypothèses

Mission : `mission_synthese_idees.md`. Catalogue : `docs/recherche/catalogue_etape3.json`. Réserve d'idées : `docs/IDEES.md`. Synthèse lisible : `docs/recherche/SYNTHESE.md`.
Commande qui contrôle le catalogue : `python3 -m labo.experiences.catalogue.verifier` (rend 0 : « catalogue entier et cohérent »).
Aucune recherche web, aucune donnée de marché, aucun calcul de gain. Les chiffres sont ceux que les sources annoncent. **Aucun essai n'a été dépensé.**

## Conclusion

- Les 256 fiches sont toutes rangées : 235 testables, 21 non testables.
- Elles donnent 308 hypothèses. 8 ont un gain attendu « élevé », 51 « moyen », 249 « faible ».
- **Aucune n'est prouvée pour nous.** « Élevé » veut dire : plusieurs occasions par jour et un gain net annoncé par une source. Les huit ont toutes une forte réserve, et trois sont des idées de modèle (étape 4), pas des occasions de l'étape 3. Aucune n'est à la fois « élevé » et à coût faible.
- Le midi européen, l'heure après la clôture hors États-Unis et la soirée du GER40 restent presque vides.
- Une vérification indépendante a relevé 118 défauts : 117 repris, 1 écarté (dernière section). Les comptes ci-dessous sont ceux d'après.
- La recherche s'est arrêtée sur son plafond de tours, pas par épuisement. Une reprise est en cours (fiches N257 et suivantes) : ses fiches ne sont pas ici.

## 1. Ce qui a été fait

1. **Catalogue** : une entrée par fiche (sens, tranches, indices, fréquence, preuve, données, testable ou non) et une par hypothèse (règle, variables du socle, primitives à écrire, gain attendu, coût, raisons).
2. **Scripts** dans `labo/experiences/catalogue/` : `verifier.py` contrôle le catalogue et `docs/IDEES.md`, et affiche les comptes ; `ecrire_idees.py` écrit les lignes de `docs/IDEES.md`.
3. **`docs/IDEES.md`** : une ligne par hypothèse, rangée par étape, puis gain, puis coût.
4. **`docs/recherche/SYNTHESE.md`** : la première bibliographie est gardée ; chaque section a une partie « Complément ». Les dix lignes de tête sont refaites. Deux sections sont nouvelles : « Comment la recherche s'est arrêtée » et « Ce qui reste vide ».
5. **Relecture de la synthèse** par un petit script : chaque fiche, échec et identifiant cité existe, et les nombres des lignes qui citent une fiche ou un échec se retrouvent dans leur texte. Ce contrôle ne juge pas le sens des phrases.

Non lu en détail : la liste « Sources non lues ou lues trop peu » de la section 6 du complément (environ 1 200 notes). Elle dit elle-même que ses chiffres ne doivent pas servir.

## 2. Les comptes (sortie de `verifier.py`)

| Mesure | Nombre |
|---|---|
| Fiches | 256, dont 235 testables |
| Hypothèses | 308, dont 2 sur des lignes existantes (EXT-1, FIN-1) |
| Par étape | 3 : 253 ; 4 : 36 ; 5 : 11 ; 6 : 2 ; 7 : 6 |
| Gain attendu | élevé 8, moyen 51, faible 249 |
| Coût | faible 47, moyen 208, élevé 53 |
| Variables nommées | 664 : 66 dans la table du socle, 64 avec une primitive existante seulement, 534 à écrire ou sans donnée |

| Gain attendu | Coût faible | Coût moyen | Coût élevé |
|---|---|---|---|
| Élevé | 0 | 8 | 0 |
| Moyen | 6 | 43 | 2 |
| Faible | 41 | 157 | 51 |

Fréquence des hypothèses : 62 à plusieurs occasions par jour, 102 à une par jour, 144 rares.
Preuve annoncée par les fiches : brute 123, sans chiffre 57, nette 35, nette hors échantillon 25, échec annoncé 16.
Règles de fréquence, de gain et de coût, et exceptions voulues : section 2 de la synthèse, « Complément : le catalogue de l'étape 3 ».

## 3. Les 21 fiches non testables

| Raison | Fiches |
|---|---|
| Pas de devises (surtout le dollar-yen) | N150, N166, N172, N203, N204 |
| Pas d'indice de volatilité | N153, N161, N162, N163 |
| Pas d'obligations | N155, N156, N157 |
| Pas de cryptomonnaies, d'or ni de pétrole | N026, N151, N198 |
| Pas de données d'options | N144, N145 |
| Pas de carte des barrières CBBC (Hong Kong) | N113 |
| Pas de ticks de CA60 | N171 |
| Pas de journal daté des nouvelles | N200 |
| Variable constante sur nos données : elle ne change que le 6 décembre 2026 | N194 |

## 4. Ce qui reste maigre

**Tranches d'heures**

| Tranche | Hypothèses | Dont plusieurs par jour |
|---|---|---|
| Nuit américaine | 23 | 3 |
| Asie | 67 | 5 |
| Ouverture et matin de l'Europe | 70 | 4 |
| Midi européen | 53 | 9 |
| Ouverture et matin des États-Unis | 133 | 12 |
| Après-midi des États-Unis | 88 | 11 |
| Clôture | 41 | 5 |
| Après clôture | 15 | 2 |
| Toutes les heures | 70 | 43 |

Les 9 hypothèses fréquentes du midi européen trompent un peu. Sept débordent sur d'autres tranches. Les deux propres à cette heure sont LIQ-3 (N116, GER40), sans aucun chiffre pour la règle, et NEG-10, un témoin qu'on attend perdant. Aucune règle à gain moyen n'est propre à cette heure. De même, les 5 hypothèses fréquentes de la clôture couvrent toute la séance.

**Familles**

- Aucune hypothèse à plusieurs occasions par jour : ouvertures (27 hypothèses), zone de bruit (1), gaps (9), calendrier et annonces (36), flux et options (4), nouvelles et chocs (8).
- Une seule : régimes (13), garde-fous (8). Deux : faux départ et prise de liquidité (8), saisonnalité (25).
- Aucune au-dessus de « faible » : gaps, ticks (5), calendrier, flux, nouvelles, et par construction garde-fous et témoins négatifs.
- **Indices** : NETH25 et E35 ne sont nommés que par 3 hypothèses, CHINAH par 6, EUSTX50 par 9, hors hypothèses « tous indices ».

## 5. Les dix hypothèses au meilleur gain attendu pour leur coût

Ordre : gain attendu, puis coût, puis étape. Le détail des réglages est dans le catalogue.

| N° | ID | Coût | Étape | Règle en une phrase | Fiches | Réserve |
|---|---|---|---|---|---|---|
| 1 | CAS-1 | moyen | 3 | US500 : suivre une clôture d'une minute hors du canal des 5 minutes précédentes, avec stop court et suiveur | N176 | Au moins 9 504 réglages essayés, sans hors échantillon |
| 2 | REP-1 | moyen | 3 | NAS100 : acheter quand la moyenne 4 minutes remonte dans une tendance 15 minutes haussière | N032 | En échantillon, sans glissement ; gain surtout après la mi-2018 |
| 3 | EXT-3 | moyen | 3 | Contrer un RSI « par visibilité » extrême à la fois sur 1, 5 et 30 minutes | N218 | Baisse hebdomadaire moyenne de 18 %, pas de témoin au hasard |
| 4 | EXT-4 | moyen | 3 | Contrer un dépassement profond compté en événements, sortir à la confirmation suivante | N250 | Devises en 2015 ; plusieurs paires perdent |
| 5 | AVR-1 | moyen | 3 | Acheter la traversée d'un niveau haut touché ensemble par US500 et NAS100 | N055 | 302 trades en 5 mois ; presque rien sur ES ; des niveaux au hasard font presque pareil |
| 6 | EXT-41 | moyen | 4 | Un modèle choisit entre contrer au petit seuil et attendre le grand | N251 | Devises en 2015, sans commission |
| 7 | AVR-19 | moyen | 4 | Prévoir les 5 à 15 minutes suivantes par les retards des autres indices, position gardée entre les deux seuils | N122 | La source utilise 272 portefeuilles d'actions |
| 8 | IA-6 | moyen | 4 | Un modèle à part pour la vente, avec un seuil plus dur que pour l'achat | N128, N130 | Choix sur la validation, pas de glissement, indice en baisse pendant le test |
| 9 | REP-2 | faible | 3 | US500 et NAS100 : au début des blocs de 4 heures (02:00, 06:00, 10:00 New York), aller vers le bord du côté de l'ouverture | N189 | Gain « moyen » : brut, sans témoin ; entrée et stop à inventer puis mesurer |
| 10 | SAI-1 | faible | 3 | NAS100 : suivre l'heure finie de 11:00 à 14:30 New York | N071 | Gain « moyen » : brut, irrégulier ; la vente de 11:00 perd |

À égalité avec les deux dernières (gain moyen, coût faible, étape 3), départagées seulement par l'ordre du catalogue : SAI-2 (N071) et OUV-6 (N221, gain net mais une par jour). Puis, à l'étape 5 : SOR-1 (N122) et SOR-2 (N119). Ces six-là sont les plus rapides à mesurer.

## 6. À décider ou à surveiller

- **Fréquence de OUV-1** : tranché. Environ 1,5 occasion par jour (N081), donc « une par jour » et gain « moyen ».
- **Fréquences jugées.** Quand la fiche ne donne aucun chiffre, la fréquence est une estimation « à compter » : le premier comptage sur nos ticks peut déplacer des hypothèses d'un rang.
- **Noms du socle.** 12 noms cités dans `variables_socle` (`n_haut_sp`, `n_bas_sp`, `n_clot_sp`, `n_haut_jour`, `n_bas_jour`, `n_haut_nuit`, `n_bas_nuit`, `n_haut_seance`, `n_bas_seance`, `n_ouv_seance`, `u15`, `u45`) sont des lignes internes de la table : des prix ou des unités, pas des variables données au modèle. Ils servent à écrire une règle, pas à nourrir un modèle.
- **SAI-9** (N169) peut être impossible l'hiver : pause de 12:00 à 14:00 à Hong Kong (échec 1347). À vérifier dans MT5.
- **17 fiches** viennent d'un site qui refuse les robots de lecture, et N108 dépend de sources trouvées après un message de limite. Le propriétaire doit dire s'il les garde.
- **Compte des essais.** 308 hypothèses mesurées ensemble donneront des gagnants par hasard. Tous les réglages essayés se comptent.
- **Signature des messages de commit.** Ils portent les deux lignes d'attribution que l'outil de travail demande, comme ceux d'avant cette mission. Si le propriétaire n'en veut pas, c'est à lui de le décider pour toute la branche.
- **Reprise en cours.** À son retour, les sections 7 et 8 de la synthèse, le catalogue et ce rapport sont à compléter.

## Après la vérification

Onze vérifications par groupe de fiches (V1 à V11) et une globale (G) ont relevé **118 défauts**. Chaque fiche citée a été relue avant de corriger. **117 repris, 1 écarté.** Les corrections sont dans le catalogue, puis `ecrire_idees.py` a été relancé ; la synthèse est corrigée là où elle portait la même faute.

**L'écarté, G-4.** Le reproche : un nom d'outil dans les messages de commit. Le fait est exact, mais l'historique n'est pas réécrit : la mission demande de suivre les lignes d'attribution de l'outil de travail, et les commits d'avant la mission les portent déjà. Aucun nom de ce genre n'est dans les fichiers. La décision revient au propriétaire (section 6). Ce défaut ne porte sur aucune fiche.

**Ce qui change le plus**

- « Élevé » passe de 10 à 8 : OUV-1 et SOR-1 descendent à « moyen ». CAS-1 garde son gain, mais coûte une primitive.
- Descendent à « faible » : OUV-3, LIQ-3, REP-4, REP-5, REP-6, EXT-5.
- Les règles de fréquence, de gain et de coût sont écrites une seule fois, dans la section 2 de la synthèse, avec les exceptions voulues.

**Trouvé en appliquant les mêmes règles ailleurs**

- Fréquence « une par jour » au lieu de « plusieurs » : AVR-3 (N088), FLUX-1 (N112), REP-19 (N232), NEG-13 (N045), et la fiche N113.
- Coût moyen au lieu de faible, pour une heure locale hors séance : EXT-17 (N193) et REP-11 (N177).

**Contrôles ajoutés à `verifier.py`** : IDEES.md doit être ce qu'écrirait `ecrire_idees.py` ; titre, étape, gain et coût des lignes existantes égaux au catalogue ; « élevé » seulement à plusieurs par jour ; rare ou sans aucun chiffre = faible ; coût faible = aucune primitive à écrire ; lignes du catalogue dans le bon ordre. Dix fautes posées pour ces contrôles et les seize d'avant sont toutes refusées ; un catalogue sain, une idée ajoutée à la main et un résultat rempli passent.

Le script ne juge pas le sens des phrases. Une règle mal résumée ne se voit qu'en relisant la fiche.

| Défaut | Suite | Ce qui a été fait |
|---|---|---|
| V1-1 | repris | EXT-22 : cible 45 de la version (a) ; (b) = ANN-8, (c) sans hypothèse, faute de bitcoin |
| V1-2 | repris | ANN-7 : médianes comptées de clôture à clôture ; moyenne rouge positive ajoutée |
| V1-3 | repris | EXT-21, OUV-15 : type de moyenne non dit, à mesurer |
| V1-4 | repris | AVR-7 : bornes de l'Asie non données, à fixer |
| V1-5 | repris | ANN-5 : 10:00 est la seule entrée chiffrée |
| V1-6 | repris | Deux variables de gap marquées « primitive existante » |
| V1-7 | repris | GAP-4, OUV-16 : la vente est une déduction |
| V1-8 | repris | AVR-8 et N025 : matin de l'Europe ajouté |
| V1-9 | repris | GF-12 : titre « baisse de 1 à 2 % » |
| V2-1 | repris | NIV-25 et N047 : volume absent noté, US30 sans preuve |
| V2-2 | repris | OUV-17 : le lien n'est plus positif en 2022-2024 |
| V2-3 | repris | REG-10 : fenêtre 10:30-15:00 dite, aucun lien sur la journée entière |
| V2-4 | repris | VWAP-7 : deux mois en avant ajoutés ; VWAP-8 : barre de réaction et cible |
| V2-5 | repris | VWAP-6 : la mesure du SPY regarde le futur |
| V2-6 | repris | VWAP-5 : moyenne de 144 réglages ; variable ajoutée |
| V2-7 | repris | N032, REP-1, REP-3 : volume absent, réglages non dits, gain après mi-2018 |
| V2-8 | repris | IA-7 : 5 000 jours d'apprentissage contre notre historique |
| V2-9 | repris | REP-13 : séance de la source ; stop et objectif ajoutés avec le filtre |
| V2-10 | repris | EXT-39 : heures de la source, retard de 5 minutes |
| V3-1 | repris | OUV-3 : 0,22 par jour, donc rare et faible ; OUV-19 aussi |
| V3-2 | repris | N071, SAI-2 : Asie ajoutée |
| V3-3 | repris | N056 : échec annoncé |
| V3-4 | repris | N065 : échec annoncé ; REP-16 : contre-poids chinois |
| V3-5 | repris | SAI-1 : la vente de 11:00 perd |
| V3-6 | repris | REP-22 : « ne plus suivre » est une lecture du chercheur |
| V3-7 | repris | LIQ-4, CAS-8 : part de chaque catégorie à compter |
| V3-8 | repris | AVR-1, AVR-2 : niveaux au hasard presque pareils ; profil ajouté aux primitives |
| V3-9 | repris | VWAP-9 et synthèse : règle de base non confirmée hors échantillon |
| V3-10 | repris | EXT-23, N072 : rare |
| V3-11 | repris | REP-15 : « petite » défini, jargon retiré |
| V3-12 | repris | N058 retiré de la variable « mouvement attendu ÷ spread » |
| V4-1 | repris | REP-4 : une par jour, faible ; même règle appliquée partout (voir plus bas) |
| V4-2 | repris | CHOC-1, CHOC-2 : matin américain ajouté |
| V4-3 | repris | EXT-25, N090 : tranches de la nuit de Tokyo refaites |
| V4-4 | repris | ANN-14 : -0,07 puis -0,48 ; contre-preuve 50,8 et 54,0 % |
| V4-5 | repris | ANN-15 : moins de 54 trades par test, pertes de 2024-2025 |
| V4-6 | repris | N095 : échec annoncé ; ANN-13 : 17 % de l'avantage reste |
| V4-7 | repris | AVR-13 : échec voisin sur HK50, condition d'ambiance |
| V4-8 | repris | N098 : variable d'ouverture à clôture séparée de « rend_veille » |
| V4-9 | repris | SOR-4 : NAS100 et US30 transposés |
| V4-10 | repris | LIQ-7, REG-6, REG-7, REG-11 : source Taïwan seulement |
| V4-11 | repris | ANN-19 : fenêtre des chiffres dite |
| V4-12 | repris | Clôture ajoutée à N081, N082 et leurs hypothèses |
| V5-1 | repris | SOR-1 : moyen, garder contre sortir n'est pas chiffré |
| V5-2 | repris | AVR-19 : position gardée entre les deux seuils |
| V5-3 | repris | LIQ-3 : réserves complètes ; gain faible |
| V5-4 | repris | NEG-10 : coût moyen, bord à garder 90 minutes |
| V5-5 | repris | REP-10 : coût moyen, mémoire du repli |
| V5-6 | repris | Clôture ajoutée à N106, N107, N110, N122, N124 et leurs hypothèses |
| V5-7 | repris | « 0 à 2 » rangé partout « une par jour » |
| V5-8 | repris | N101 : brut |
| V5-9 | repris | EXT-27 : facteur 0,78 sur 15 trades |
| V5-10 | repris | IA-8 : les deux versions séparées |
| V5-11 | repris | ANN-22 : filtre VIX non repris |
| V5-12 | repris | SAI-3 : autre60 retiré |
| V5-13 | repris | Volatilité de la séance précédente : variable à écrire, u360 retiré |
| V5-14 | repris | EXT-5 : nombre connu le soir seulement ; gain faible |
| V5-15 | repris | SOR-2 : continuation, 48 h, 10 à 13 trades sur 20 |
| V6-1 | repris | FLUX-2 : d_clot_veille au lieu de d_clot_sp |
| V6-2 | repris | FIN-1 : le catalogue suit la ligne existante ; N138 en témoin |
| V6-3 | repris | IA-6, NEG-21 : heures, ventes du modèle commun, indice en baisse |
| V6-4 | repris | Variable de l'enchère : définition générale |
| V6-5 | repris | N138, EXT-6 : gamma absent, réserves de l'auteur |
| V6-6 | repris | REG-2, REG-3 : tableau fait après coup ; GER40 à heure équivalente |
| V6-7 | repris | IA-10 : la source ne mesure que 09:31-10:00 |
| V6-8 | repris | NIV-5 : P et Q figés, variante NAS100 trouvée après coup |
| V6-9 | repris | NIV-18 : seuils écrits pour les zones |
| V6-10 | repris | N146 : indices américains seulement |
| V7-1 | repris | N173, ANN-34 : midi européen ajouté |
| V7-2 | repris | NIV-19 : zéro face à un faux niveau |
| V7-3 | repris | AVR-16 : flux d'ordres absent, filtre et non entrée |
| V7-4 | repris | ANN-31 : US30 non testé, source contraire |
| V7-5 | repris | ANN-32 : variable d'une minute sur 20 jours ajoutée |
| V7-6 | repris | SAI-20 : jours d'adjudication à part |
| V7-7 | repris | NIV-19, NIV-20, NIV-26 : GER40 avec sa propre séance |
| V8-1 | repris | CAS-1 : primitive à écrire, coût moyen |
| V8-2 | repris | REP-5, REP-6 : échec annoncé, donc faible |
| V8-3 | repris | EXT-32 : coût faible |
| V8-4 | repris | EXT-8 : volatilité sur 20 jours ajoutée |
| V8-5 | repris | EXT-7 : 0,3 ATR est une lecture de la recherche |
| V8-6 | repris | NEG-11 : ce que la source mesure par indice |
| V8-7 | repris | REP-6 : extrême des 4 dernières heures |
| V9-1 | repris | EXT-1 : le catalogue suit la ligne existante ; N209 en variante |
| V9-2 | repris | AVR-17 : pas d'entrée avant 10:30 avec le filtre |
| V9-3 | repris | GAP-10 : NQ ne tient pas, US30 non mesuré, échec 1001 |
| V9-4 | repris | Part de gap comblée : bonnes variables par fiche |
| V9-5 | repris | IA-13 : fréquence supposée, politique simple perdante |
| V9-6 | repris | IA-11 : suivi simulé de Y001 séparé de Y002 à Y005 |
| V9-7 | repris | OUV-6 : coût faible |
| V9-8 | repris | NIV-6, NIV-26 : nuit de la source et nuit du socle |
| V9-9 | repris | REG-12, VWAP-13 : fréquence par défaut, dite |
| V9-10 | repris | EXT-40 : contre-exemples ajoutés |
| V10-1 | repris | EXT-4 : signe de la limite rétabli |
| V10-2 | repris | N247, CAS-6 : occasions non chiffrées, 29 % de faux demi-retours |
| V10-3 | repris | GF-13 : le rendement attendu monte aussi |
| V10-4 | repris | SAI-12, SAI-3 : heure locale hors séance, coût moyen |
| V10-5 | repris | SAI-23 : enchère de la source à 13:15, créneau 16:15 |
| V10-6 | repris | N248 : sans chiffre ; REG-8 : stop, pause, départ |
| V10-7 | repris | N246 : achat ; variable de distance au stop |
| V10-8 | repris | Distance au stop : définition élargie |
| V10-9 | repris | IA-16, N239 : tranches de la mi-séance |
| V10-10 | repris | EXT-36, IA-17 : tranche américaine seulement |
| V11-1 | repris | EXT-41 : sortie et sens écrits |
| V11-2 | repris | N254 : brut |
| V11-3 | repris | EXT-19 : chiffre de toute la séance ; une par jour, à compter |
| V11-4 | repris | TICK-5 : variante laissée de côté, dite |
| G-1 | repris | Synthèse, 0,863 : score d'un petit modèle |
| G-2 | repris | Synthèse, soirée du GER40 refaite (N010, N015, N220, N237) |
| G-3 | repris | Règles de rangement uniques, écrites et appliquées |
| G-4 | **écarté** | Noms dans les messages de commit : voir ci-dessous |
| G-5 | repris | CPI : suivre la surprise ; première minute = notre adaptation |
| G-6 | repris | L'heure change le sens : vrai en moyenne, irrégulier |
| G-7 | repris | Réserves de N076, N042, N202, N051, N128, N175 ajoutées |
| G-8 | repris | Définition du coût faible, la même partout |
| G-9 | repris | OUV-1 : note sous le tableau des tranches |
| G-10 | repris | verifier.py compare IDEES.md au catalogue |
| G-11 | repris | Renvois : N138 (limites) ; échecs 73, 827, 998 |
| G-12 | repris | Cette section |

**Comptes finaux** : 256 fiches, 235 testables ; 308 hypothèses ; gain 8 / 51 / 249 ; coût 47 / 208 / 53 ; 664 variables. `verifier.py` rend 0. **Aucun essai dépensé.**
