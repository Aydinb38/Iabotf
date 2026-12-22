# La synthèse des idées de l'étape 3 : 239 fiches rangées en 288 hypothèses

Missions : `mission_synthese_idees.md`, puis `mission_synthese_complement.md` (sections « Passe de complément » et ce qui suit sa vérification), puis `mission_synthese_complement2.md` (dernière section). Catalogue : `docs/recherche/catalogue_etape3.json`. Réserve d'idées : `docs/IDEES.md`. Synthèse lisible : `docs/recherche/SYNTHESE.md`.
Commande qui contrôle le catalogue : `python3 -m labo.experiences.catalogue.verifier` (rend 0 : « catalogue entier et cohérent »).
Aucune recherche web, aucune donnée de marché, aucun calcul de gain. Les chiffres sont ceux que les sources annoncent. **Aucun essai n'a été dépensé.**

## Conclusion

- La recherche a gardé 258 fiches ; 19 sont retirées, leur source n'étant pas permise (D134, et N233 par la même règle). Les 239 en place sont toutes rangées : 219 testables, 20 non testables.
- Elles donnent 288 hypothèses. 8 ont un gain attendu « élevé », 51 « moyen », 229 « faible ».
- **Aucune n'est prouvée pour nous.** « Élevé » veut dire : plusieurs occasions par jour et un gain net annoncé par une source. Les huit ont toutes une forte réserve, et trois sont des idées de modèle (étape 4), pas des occasions de l'étape 3. Aucune n'est à la fois « élevé » et à coût faible.
- Le midi européen, l'heure après la clôture hors États-Unis et la soirée du GER40 restent presque vides.
- Une vérification indépendante a relevé 118 défauts : 117 repris, 1 écarté. Une seconde, sur la passe de complément, en a relevé 4, tous repris (avant-dernière section). Les comptes des sections 2 à 5 sont ceux d'après la passe de complément.
- La dernière passe de retrait (D136) n'a touché **aucune fiche et aucune hypothèse** : 14 sources, 6 échecs et 3 notes sont retirés. Un point de lecture de la règle est à trancher par le chef de projet (dernière section).
- La recherche s'est arrêtée au tour 23 sur sa règle d'épuisement. Ce n'est pas une preuve qu'il ne reste rien : les deux derniers tours étaient petits et quatorze angles n'ont pas été repris (section 7 de la synthèse).

## 1. Ce qui a été fait

1. **Catalogue** : une entrée par fiche (sens, tranches, indices, fréquence, preuve, données, testable ou non) et une par hypothèse (règle, variables du socle, primitives à écrire, gain attendu, coût, raisons).
2. **Scripts** dans `labo/experiences/catalogue/` : `verifier.py` contrôle le catalogue et `docs/IDEES.md`, et affiche les comptes ; `ecrire_idees.py` écrit les lignes de `docs/IDEES.md`.
3. **`docs/IDEES.md`** : une ligne par hypothèse, rangée par étape, puis gain, puis coût.
4. **`docs/recherche/SYNTHESE.md`** : la première bibliographie est gardée ; chaque section a une partie « Complément ». Les dix lignes de tête sont refaites. Deux sections sont nouvelles : « Comment la recherche s'est arrêtée » et « Ce qui reste vide ».
5. **Relecture de la synthèse** par un petit script : chaque fiche, échec et identifiant cité existe, et les nombres des lignes qui citent une fiche ou un échec se retrouvent dans leur texte. Ce contrôle ne juge pas le sens des phrases.

Non lu en détail : la liste « Sources non lues ou lues trop peu » de la section 6 du complément (environ 1 200 notes). Elle dit elle-même que ses chiffres ne doivent pas servir.

## 2. Les comptes (sortie de `verifier.py`, après la passe de complément)

| Mesure | Nombre |
|---|---|
| Fiches | 239 en place, dont 219 testables ; 19 retirées |
| Hypothèses | 288, dont 2 sur des lignes existantes (EXT-1, FIN-1) |
| Par étape | 3 : 233 ; 4 : 35 ; 5 : 12 ; 6 : 2 ; 7 : 6 |
| Gain attendu | élevé 8, moyen 51, faible 229 |
| Coût | faible 45, moyen 197, élevé 46 |
| Variables nommées | 638 : 66 dans la table du socle, 62 avec une primitive existante seulement, 510 à écrire ou sans donnée |

| Gain attendu | Coût faible | Coût moyen | Coût élevé |
|---|---|---|---|
| Élevé | 0 | 8 | 0 |
| Moyen | 6 | 43 | 2 |
| Faible | 39 | 146 | 44 |

Fréquence des hypothèses : 62 à plusieurs occasions par jour, 101 à une par jour, 125 rares.
Preuve annoncée par les fiches : brute 106, sans chiffre 57, nette 35, nette hors échantillon 25, échec annoncé 16.
Règles de fréquence, de gain et de coût, et exceptions voulues : section 2 de la synthèse, « Complément : le catalogue de l'étape 3 ».

## 3. Les 20 fiches non testables (hors fiches retirées)

| Raison | Fiches |
|---|---|
| Pas de devises (surtout le dollar-yen) | N150, N166, N172, N203, N204 |
| Pas d'indice de volatilité | N153, N161, N162, N163 |
| Pas d'obligations | N155, N156, N157 |
| Pas de cryptomonnaies, d'or ni de pétrole | N151, N198 |
| Pas de données d'options | N144, N145 |
| Pas de carte des barrières CBBC (Hong Kong) | N113 |
| Pas de ticks de CA60 | N171 |
| Pas de journal daté des nouvelles | N200 |
| Variable constante sur nos données : elle ne change que le 6 décembre 2026 | N194 |

## 4. Ce qui reste maigre

**Tranches d'heures**

| Tranche | Hypothèses | Dont plusieurs par jour |
|---|---|---|
| Nuit américaine | 15 | 3 |
| Asie | 61 | 5 |
| Ouverture et matin de l'Europe | 63 | 4 |
| Midi européen | 46 | 9 |
| Ouverture et matin des États-Unis | 130 | 12 |
| Après-midi des États-Unis | 86 | 11 |
| Clôture | 41 | 5 |
| Après clôture | 13 | 2 |
| Toutes les heures | 71 | 43 |

Les 9 hypothèses fréquentes du midi européen trompent un peu. Sept débordent sur d'autres tranches. Les deux propres à cette heure sont LIQ-3 (N116, GER40), sans aucun chiffre pour la règle, et NEG-10, un témoin qu'on attend perdant. Aucune règle à gain moyen n'est propre à cette heure. De même, les 5 hypothèses fréquentes de la clôture couvrent toute la séance.

**Familles**

- Aucune hypothèse à plusieurs occasions par jour : ouvertures (25 hypothèses), zone de bruit (1), gaps (8), calendrier et annonces (28), flux et options (4), nouvelles et chocs (8).
- Une seule : régimes (12), garde-fous (8). Deux : faux départ et prise de liquidité (8), saisonnalité (25).
- Aucune au-dessus de « faible » : gaps, ticks (5), calendrier, flux, nouvelles, et par construction garde-fous et témoins négatifs.
- **Indices** : NETH25 et E35 ne sont nommés que par 3 hypothèses, AUS200 par 4, CHINAH par 6, EUSTX50 par 8, hors hypothèses « tous indices ».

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
- **19 fiches retirées** : 17 d'un site qui refuse les robots de lecture (D134), N108 (D134) et N233 (même règle). Voir « Passe de complément ».
- **Compte des essais.** 288 hypothèses mesurées ensemble donneront des gagnants par hasard. Tous les réglages essayés se comptent.
- **Signature des messages de commit.** Ils portent les deux lignes d'attribution que l'outil de travail demande, comme ceux d'avant cette mission. Si le propriétaire n'en veut pas, c'est à lui de le décider pour toute la branche.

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
| V1-1 | repris | retiré (D134) |
| V1-2 | repris | retiré (D134) |
| V1-3 | repris | EXT-21, OUV-15 : type de moyenne non dit, à mesurer |
| V1-4 | repris | retiré (D134) |
| V1-5 | repris | retiré (D134) |
| V1-6 | repris | Deux variables de gap marquées « primitive existante » |
| V1-7 | repris | retiré (D134) |
| V1-8 | repris | retiré (D134) |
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

**Comptes à la fin de cette vérification**, avant la passe de complément : 256 fiches, 235 testables ; 308 hypothèses ; gain 8 / 51 / 249 ; coût 47 / 208 / 53 ; 664 variables. « Retiré (D134) » dans le tableau : le défaut portait sur une fiche retirée depuis.

## Passe de complément

Mission : `mission_synthese_complement.md`. Aucune page web ouverte, aucune donnée de marché, aucun essai dépensé. Les notes des chercheurs n'ont pas été relues pour retrouver un contenu retiré.

### Les sources interdites

Dans `docs/recherche/sources/complement_etape3.md`, 47 lignes de la table des sources, soit 64 identifiants (42 et 59 avant la vérification) :

- **Site `sywbdt.substack.com`**, dont le fichier robots.txt refuse les robots (37 lignes, 54 identifiants) : FABRICATION_PRIX-T16-13 ; OUVERTURES-T17-10 ; OUVERTURES-T3-1 à T3-12 et T3-31 ; OUVERTURES-T5-3 à T5-15 ; OUVERTURES-T6-38 ; PRATIQUE-T3-3 ; PRATIQUE-T5-1 à T5-14, T5-18 et T5-22 ; VWAP_EXCES-T3-1, T3-3 à T3-8 et T3-15.
- **Recherche poursuivie malgré un message de limite, au tour 6** (5 lignes, 5 identifiants) : SAISONNALITE_REGIMES-T6-1 à T6-5.
- **Pages trouvées par ces mêmes recherches, puis lues aux tours 8 et 10** (5 lignes, 5 identifiants ; ajoutées après la vérification) : SAISONNALITE_REGIMES-T8-1 et T10-1 à T10-4.

Cherchées aussi ailleurs : aucune de ces adresses n'est dans les 8 fichiers de la première bibliographie. Dans le reste de `docs/`, seuls `A_FAIRE_PAR_MOI.md` (point 8), `DECISIONS.md` (D134) et `ETAT.md` parlent de ce retrait, sans contenu de source.

### Ce qui a été retiré

La liste ci-dessous est celle de D134. La vérification y a ajouté N233, REG-14, la variable `rang_matin`, l'échec 1167 et deux notes (dernière section).

- **18 fiches** : N011, N012, N013, N014, N016, N017, N018, N021, N022, N023, N024, N025, N026, N027, N029, N050, N108, N121. Toutes n'avaient que des sources interdites.
- **21 hypothèses**, toutes à l'étape 3 et à gain « faible » : OUV-8, GAP-4, OUV-16, EXT-20, EXT-22, AVR-5, AVR-7, AVR-8, AVR-9, AVR-10, AVR-11, AVR-12, NEG-12, ANN-5, ANN-6, ANN-7, ANN-8, ANN-9, ANN-10, ANN-25, ANN-26. Aucune hypothèse mêlée : chacune ne citait que des fiches retirées.
- **28 variables**, qui n'avaient plus aucune fiche : accord_ny_asie, asie_veille, aus_1600_1630, aus_seance, bitcoin_veille, cloture_moins_creux, d_prix_avant_annonce, desaccord_asie_londres, desaccord_londres_ny, ecart_avant_1000, ecart_futures_nuit, ecart_restant, jour_cpi, jour_cpi_australie, jour_emploi, lendemain_fed, lendemain_ferie, mvt_mois, mvt_mondial_ferie, premiere_heure_us500, premiere_heure_veille, rend_asie, rend_bitcoin_veille, rend_or_veille, reouverture_us500, uk_avant_0800, uk_veille, us500_asie. 17 autres ont seulement perdu la fiche retirée.
- **12 échecs** : 34, 35, 41, 392 à 397, 455 à 457. **11 notes** et l'idée non gardée de la section 6 du complément.
- Les numéros restent partout avec la mention « retirée (D134) » et ne servent plus jamais (`retirees` dans le catalogue ; « Lignes retirées (D134) » sous le tableau de `docs/IDEES.md`).

**Les éléments mêlés, lus un par un**

| Élément | Suite |
|---|---|
| Table des sources, ligne de SAISONNALITE_REGIMES-T6-1 | La lecture du tour 6 est retirée. OPTIONS_FLUX-T1-S13 et PAR_INDICE-T1-S11, lectures du tour 1 de la même page, restent, avec les échecs 532, 538 et 668 |
| Complément, section 2 : phrase sur la clôture du comptant, et vente après excès de hausse | La part venue d'une source interdite est ôtée ; ce que disent N001 et les sources sur l'Europe reste |
| Complément, échec 1352 | Le renvoi aux fiches retirées est ôté ; N152 reste |
| Complément, section 5, point 5 | La fiche retirée est remplacée par l'échec 1477, qui est permis |
| Complément, section 6 : listes de citations corrigées | 45 → 40 et 12 → 11 fiches ; une note réduite à sa part permise |
| Échec 457 | Retiré en entier : sa seule source était interdite |
| Variables `mvt_enchere` et `fin_de_mois` | Définitions réduites à ce que disent les fiches qui restent |
| Rapport, tableau des défauts | Six lignes citaient le contenu de fiches retirées : effacées |

### Ce qui a été ajouté

Les deux fiches de la reprise, **toutes deux très faiblement prouvées** :

- **N257 → EXT-44** (étape 3, gain faible, coût élevé) : vendre l'échec de la pointe contraire, un jour d'expiration ouvert très bas. Un seul jour chiffré, sur un indice hors de notre liste. Rangée « sans chiffre » : la source ne donne aucun résultat de stratégie. Deux échecs vont contre (1507, 1509).
- **N258 → REP-23** (étape 5, gain faible, coût moyen) : garder l'ordre de repli après un départ manqué. L'essai perd encore, sans être significatif, et ne compte qu'une commission. Rangée « rare » d'après le nombre de trades de la source ; la vraie fréquence dépend du signal.
- **3 variables nouvelles** : `heure_haut_matin`, `excursion_avant_entree`, `min_signal_retour`.
- Synthèse : 64 échecs des tours 19 à 23 comptés, 28 pièges au lieu de 25, sections 7 et 8 refaites avec les réserves de la source.

### Comptes avant et après

Les retraits décidés après la vérification sont compris.

| Mesure | Avant | Retrait | Ajout | Après |
|---|---|---|---|---|
| Fiches en place | 256 | −19 | +2 | 239 |
| Fiches testables | 235 | −18 | +2 | 219 |
| Hypothèses | 308 | −22 | +2 | 288 |
| Gain faible (élevé 8 et moyen 51 inchangés) | 249 | −22 | +2 | 229 |
| Coût faible / moyen / élevé | 47 / 208 / 53 | −2 / −12 / −8 | 0 / +1 / +1 | 45 / 197 / 46 |
| Variables | 664 | −29 | +3 | 638 |
| Échecs en place | 1 470 | −13 | +64 | 1 521 |
| Lignes de `docs/IDEES.md` | 370 | −22 | +2 | 350 |

### Les preuves

**1. Les anciens textes ne sont plus là.** Script `preuve.py` (dossier d'essais `synthese3b`, hors du dépôt) : il prend l'ancien texte (`git show 88d9c4f:…`) des 18 fiches, 12 échecs, 21 hypothèses, 28 variables et de l'idée non gardée. Il en tire les nombres propres et toutes les suites de 6 mots propres, c'est-à-dire absents des textes permis, puis les cherche dans tous les fichiers de `docs/` et de `rapports/etape3/preparation/`, sauf les fichiers de mission et les lignes de la table des sources (titres et adresses gardés).

Commande : `python3 preuve.py`. Extrait de la sortie (les autres lignes finissent toutes par « retrouves : 0 / 0 ») :

```
N018: 5 nombres propres, 283 suites propres ; retrouves : [1 nombre, docs/DECISIONS.md] / 0
idée non gardée: 0 nombres propres, 47 suites propres ; retrouves : 0 / [5 suites, docs/recherche/sources/complement_etape3.md]
TOTAL retrouve : 6 dans 42 fichiers
```

Ces 6 restes ne viennent pas d'une source interdite :

- le nombre trouvé dans `DECISIONS.md` y compte les journées d'un banc d'essai de l'étape 1, sans rapport ;
- les 5 suites sont une seule phrase du complément, gardée exprès : elle dit pourquoi la citation de l'idée non gardée n'avait pas pu être vérifiée.

Limite : un nombre ou une suite de mots qui est aussi dans un texte permis n'est pas compté comme propre. Le sens des phrases a été relu à la main, surtout ce qui parle d'AUS200, de Sydney et des jours fériés.

**Mentions restantes des 18 numéros**, listées par le même script :

- la marque de retrait dans le complément, la liste courte et le catalogue (une par fiche dans chacun), et la clé `retirees` ;
- les phrases qui racontent le retrait : complément (sections 6 et 7), synthèse, ce rapport, `A_FAIRE_PAR_MOI.md`, `DECISIONS.md` (D134), `ETAT.md` ;
- deux homonymes sans rapport : `DECISIONS.md` (D063) numérote des défauts de relecture, `conception_labo.md` donne un numéro de fiche en exemple de syntaxe.

L'historique git garde les anciennes versions : **il n'est pas réécrit**.

**2. Le contrôle attrape les fautes.** Script `abimer.py` : un catalogue, un `IDEES.md` ou un complément abîmé exprès en mémoire, une faute à la fois. Sain : 0 faute. Les 20 fautes sont toutes vues :

1. format 1
2. cle retirees otee
3. identifiant retire repris par une hypothese
4. ligne d'IDEES.md au numero retire
5. hypothese qui cite une fiche retiree
6. texte d'hypothese qui nomme une fiche retiree
7. variable qui cite une fiche retiree
8. variable sans fiche
9. fiche retiree avec une hypothese
10. fiche retiree avec du texte
11. fiche retiree dite testable
12. numero de fiche retiree reutilise
13. fiche marquee retiree, hors de la liste
14. marque otee du complement
15. ancien texte remis dans le complement
16. N257 absente du catalogue
17. N258 absente du catalogue
18. ligne des retraits changee
19. ligne des retraits absente
20. identifiant retire deux fois dans la liste

**3. `ecrire_idees.py`.** Depuis `docs/IDEES.md` d'avant la passe, il donne le fichier du dépôt ; relancé, il ne change rien. 22 lignes sorties, 2 ajoutées, aucune autre cellule changée. Avec un résultat ou une leçon rempli sur une ligne retirée, il refuse et n'écrit rien (les deux cas essayés).

**4. Fin.**

```
$ python3 labo/experiences/catalogue/verifier.py
fiches : 258, dont retirees 19 (D134), testables 219 ; hypotheses retirees : 22
hypotheses : 288, dont lignes existantes 2 ; variables : 638, dont dans la table 66, avec une primitive existante seulement 62
[…]
catalogue entier et coherent          (code de sortie 0)

$ python3 labo/experiences/catalogue/ecrire_idees.py
IDEES.md : 350 idees, dont 286 du catalogue ; rien a changer
```

### Les dix hypothèses au meilleur gain attendu pour leur coût

Elles ne changent pas : aucune hypothèse retirée ou ajoutée n'est au-dessus de « faible ». Dans l'ordre : CAS-1 (N176), REP-1 (N032), EXT-3 (N218), EXT-4 (N250), AVR-1 (N055), EXT-41 (N251), AVR-19 (N122), IA-6 (N128, N130), REP-2 (N189), SAI-1 (N071). Règle et réserve de chacune : section 5.

### Ce que le propriétaire peut faire, et ce qu'il faut savoir

- **Reprendre une idée retirée** : lire lui-même la page (adresses dans la table des sources du complément), puis le dire dans la conversation (`docs/A_FAIRE_PAR_MOI.md`, point 8). Elle aura alors un nouveau numéro de fiche.
- **Pages voisines, non retirées** : d'autres sites publient des pages du même auteur que le blog refusé, ou de sa maison : podimo.com (VWAP_EXCES-T3-2, source de la fiche N053 et d'ANN-11, ANN-12) et mosaic.trade (VWAP_EXCES-T3-30, T10-11 et T10-12 ; échec 177). D134 vise un site, pas un auteur : elles restent. Au chef de projet de dire si cela lui convient.
- **`docs/ETAT.md`** décrit encore 256 fiches et 308 hypothèses : ce fichier appartient au chef de projet et n'a pas été touché.

## Après la vérification (passe de complément)

Une vérification indépendante a relevé 4 défauts, aucun bloquant. **Les 4 sont repris.**

| Défaut | Suite donnée |
|---|---|
| V1 : pages repérées au tour 6, puis lues plus tard | **Fondé, prouvé par le journal du chercheur.** N233, REG-14, `rang_matin`, l'échec 1167, 5 sources et 2 notes sont retirés |
| V2 : une hypothèse retirée peut être effacée de la liste | `verifier.py` porte la liste fixe des 19 fiches et des 22 hypothèses retirées ; tout écart est une faute |
| V3 : un ancien texte peut revenir dans un échec ou dans la table des sources | `verifier.py` exige la marque sur les 13 échecs et les 64 identifiants de source. Il refuse aussi un échec ou une fiche en place qui cite une source retirée, et toute autre page du site refusé |
| V4 : une variable peut disparaître | `verifier.py` attend 638 variables (`NOMBRE_VARIABLES`) |

### V1 : ce que dit le journal

Journal du chercheur « heures, calendrier », tour 6, le 2026-12-22 (heures UTC). Seuls l'ordre des appels et les adresses ont été regardés, pas le contenu des pages. Script `ordre_tour6.py`.

| Heure | Fait |
|---|---|
| 14:22:35 | La recherche web refuse : limite de 200 atteinte, « do not work around the limit » |
| 14:23:22 à 14:23:24 | Le chercheur lance encore trois recherches par un autre moteur |
| 14:23:25 | La réponse donne les adresses des quatre pages kenmacro.com de T10-1 à T10-4 |
| 14:23:28 | La réponse donne l'adresse de github.com/thomas-quant/po3-research, source T8-1 de N233 |

Avant 14:22:35, aucune réponse de ce journal ne contient ces adresses. Aucune autre note de la recherche ne les donne avant le tour 8. C'est la même origine que N108 : elles suivent donc la même règle. Ne pas les retirer aurait gardé le gain d'une limite contournée. Le coût est faible : REG-14 était un filtre à gain « faible ».

**D134 ne nomme pas ces cinq sources.** La marque « (D134) » est reprise pour garder un seul format, mais c'est une extension de la décision : au chef de projet de l'inscrire dans `DECISIONS.md`. S'il préfère les garder, le commit « vérification V1 » est à part ; il faut aussi ôter N233, REG-14, 1167 et ces sources des listes de `verifier.py`, et y remettre 639 variables.

**Preuve du retrait** (`preuve_v1.py`, même méthode que plus haut avec des suites de 5 mots) : 10 nombres propres et plus de 800 suites cherchés dans 42 fichiers. Aucun nombre retrouvé ; 3 suites, qui sont des intitulés de rubrique communs à presque toutes les fiches.

### Contrôles vus en échec

`abimer.py`, complété : les 20 fautes d'avant, puis une hypothèse effacée des deux listes, une fiche retirée inconnue, l'ancien texte remis dans chacun des 13 échecs, un échec vidé, chacune des 47 lignes de sources remise à son ancien texte puis ôtée, une page nouvelle du site refusé, un échec permis et une fiche en place qui citent une source retirée, une variable ôtée. Toutes sont vues ; le dépôt sain donne 0 faute.

### Trouvé en cherchant ailleurs, non retiré

**Suite : ces pages ont été retirées depuis (D136), et les nombres de pages ci-dessous sont corrigés dans la dernière section.**

Le même contrôle a été passé sur les 340 journaux de chercheurs et de seconds lecteurs (`apres_limite.py`). Une limite n'y est pas toujours dépassée : beaucoup de recherches étaient parties en même temps que celle qui a été refusée, et la base d'articles n'est pas un moteur web. Restent deux cas où un chercheur n'a plus cherché, mais a **ouvert des pages avec un lecteur tiers** après le message, qui le déconseille aussi :

- heures creuses, tour 5 : 24 pages rendues (corrigé dans « Dernière passe de retrait » : 20 pages rendues, et la source T5-5 en plus). Sources HEURES_CREUSES-T5-1 à T5-4 et T5-7 à T5-13 ; échecs 823 à 826 et 829 ;
- réfutations, tour 6 : 2 pages rendues. Sources REFUTATIONS-T6-A et T6-32 ; échec 795.

Aucune fiche ni hypothèse n'en dépend. Ces pages ne viennent pas d'une recherche faite après le refus par un autre moteur : le cas n'est pas celui de N108. Elles restent, et le chef de projet peut en décider autrement.

### À mettre à jour par le chef de projet

- `docs/DECISIONS.md` : l'extension de D134 à N233, REG-14, l'échec 1167 et cinq sources.
- `docs/A_FAIRE_PAR_MOI.md`, point 8 : il parle de 18 idées et de « 21 hypothèses sur 308 » ; c'est maintenant 19 idées et 22 hypothèses.

## Dernière passe de retrait (D136)

**Fiches et hypothèses touchées : aucune.** Mission : `mission_synthese_complement2.md`. Aucune page web ouverte, aucune donnée de marché, aucun essai dépensé.

En bref : 503 journaux relus par script. Après le message de limite, trois chercheurs ont obtenu des pages par un moyen que ce message interdit. Le premier (« heures, calendrier », tour 6) était déjà traité par D134 et D136. Le contenu des deux autres est retiré : 14 sources, 6 échecs, 3 notes.

### La règle appliquée, et la question qui reste

Le message de limite dit : ne pas chercher de nouveau, et ne pas contourner la limite en interrogeant un moteur par une commande, un navigateur ou un autre outil, ni en cherchant ou en ouvrant des pages par un lecteur tiers, un relais ou un service d'archives. **Il n'interdit pas d'ouvrir une page directement sur son site.**

La mission demande de retirer « chaque page ouverte après ce message, quel que soit l'outil », et D136 dit que « ce qui a été lu après un message de limite ne nourrit pas le projet ». Mais toutes deux ne comptent que 26 pages et s'attendent à ne toucher aucune fiche. Les deux ne vont pas ensemble : 110 chercheurs sur 207 ont reçu ce message, et presque tous ont continué en ouvrant des pages directement ou dans la base d'articles. **Est retiré ce qui a été lu par un autre moteur web ou par un lecteur tiers, plus HEURES_CREUSES-T5-13, que D136 compte ; les bases d'articles ne le sont pas.** Le reste est compté ici pour que le chef de projet tranche.

Ce que retirerait la règle prise au mot (`portee.py`, estimation) :

| Ce qui serait retiré | Sources | Fiches | Hypothèses | Échecs |
|---|---|---|---|---|
| Tout ce qui n'a été ouvert qu'après un message | environ 1 315 | 42 | 47 (1 élevé, 7 moyen, 39 faible) | 571 |
| Dont lu seulement dans une base d'articles | environ 194 | 3 (N213, N217, N218) | 3 (EXT-3 élevé ; IA-5 et IA-13 moyen) | 78 |
| Dont trouvé par une recherche lancée après le message, même si la page a ensuite été lue en direct | environ 149 | 2 (N217, N218) | 2 (EXT-3 élevé ; IA-13 moyen) | 55 |
| Réunion des deux lignes précédentes | environ 206 | 3 (N213, N217, N218) | 3 | 84 |

C'est un minimum : pour 62 autres sources, le moment de lecture n'est pas retrouvé. Fiches du premier cas : N028, N030, N037, N038, N039, N054, N106, N107, N147, N148, N163, N164, N172, N174, N183, N184, N194, N210, N211, N212, N213, N217, N218, N219, N221, N222, N223, N224, N227, N228, N229, N235, N236, N237, N238, N239, N242, N243, N244, N245, N248, N249.

**Les bases d'articles sont le cas le plus fragile, même dans la lecture étroite.** Le message dit mot pour mot : « Continue with the information already gathered instead of searching again », donc continuer avec ce qui est déjà réuni plutôt que de chercher de nouveau. Les 519 recherches lancées ensuite dans ces bases sont bien de nouvelles recherches. Et lire un article dans la base (alphaXiv) plutôt que sur son site ressemble à un lecteur tiers. La passe précédente les avait laissées de côté ; elles restent en place ici, **en attente d'une décision du chef de projet**.

Ces recherches comptent aussi 16 appels rendus par un catalogue de modèles et de données qui range des articles (outil hf_fs) : gros ordres, tour 9 (9 appels, 15:53:30 à 15:54:58, dont la lecture d'un début d'article et de quelques fiches d'articles) ; fabrication du prix, tour 9 (4 appels, 15:59:48 et 15:59:49) et tour 13 (2 appels, 17:12:39 et 17:13:38) ; marché calme, tour 13 (1 appel, 16:59:32). **Le même catalogue est donc dans les deux tableaux** : interrogé en langage libre par son moteur (hfnlweb), il est rangé avec les autres moteurs du tableau 1 (deux réponses vides) ; interrogé sur ses seuls articles et jeux de données, il est rangé avec les bases d'articles. **Aucune source nouvelle n'en vient** : les articles de ces réponses qui sont cités dans les fichiers de recherche avaient tous été vus plus tôt, par un autre appel.

### La liste du balayage

Message reconnu à son texte (« web search budget is used up »), reçu 208 fois, par 110 chercheurs et 1 second lecteur. « Après » veut dire : appel écrit après la réponse de refus. Les appels partis dans le même envoi que la recherche refusée ne comptent pas : le chercheur ne pouvait pas encore l'avoir lue. Heures UTC du 2026-12-22.

**1. Moyens interdits par le message** (tous les cas)

| Chercheur | Tour | Message | Après, avec quel outil | Suite |
|---|---|---|---|---|
| heures creuses | 5 | 14:07:46 | 25 adresses demandées à un lecteur tiers (tavily_extract), 20 pages rendues | Retiré ici |
| heures, calendrier | 6 | 14:22:35 | 14 recherches par un autre moteur (tavily_search) et 6 pages rendues par le lecteur tiers | Déjà retiré (D134, D136 a) |
| autres marchés | 6 | 14:26:34 | 15 adresses demandées au lecteur tiers, aucune rendue (1 échec, 14 refus) | Rien à retirer |
| réfutations | 6 | 14:29:15 | 5 adresses demandées au lecteur tiers, 2 pages rendues | Retiré ici |
| gros ordres | 9 | 15:51:43 | 1 recherche par le moteur d'un catalogue de modèles et de données (hfnlweb), réponse vide ; ses autres recherches sur ce catalogue sont au tableau 2 | Rien à retirer |
| fabrication du prix | 13 | 16:58:03 | 1 recherche par le même moteur, réponse vide ; les autres sont au tableau 2 | Rien à retirer |
| côté vente | 18 | 19:56:48 | 2 recherches par d'autres moteurs, refusées | Rien à retirer |

Les pages rendues, adresse par adresse :

- **Heures creuses, tour 5** (14:08:59 à 14:12:23) :
  - hermantrading.pro/backtest-library/ : hourly-sweep-return-study-nq, nq-london-session-playbook ;
  - tick-stream.xyz/blog/ : ict-asian-session-sweep-3000-combinations, sunday-open-free-money-glitch-backtest-nq, sunday-open-glitch-es-sp500-no-free-money, key-opens-fibonacci-rejection-blocks-es-sp500, when-the-es-book-is-one-tick-wide ;
  - tradingstats.net/ : session-open-analysis-futures, intraday-bias-session-analysis, london-breakout-strategy, mean-reversion-trading-strategy, midnight-open-futures-analysis, standard-deviation-trading-futures ;
  - midnightfutures.com/ : anatomy-of-a-globex-night, tokyo-thunder, the-london-open, futures-volume-at-night, globex-vs-rth ;
  - tradeselecter.com/trading-guide-overnight-markets.html ; prop-ledger.org/learn/paper/overnight-versus-regular-session-returns-in-index-futures-empirical-patterns-and.
  - Demandées, non rendues : daytradingbias.com/?p=34784, 34912, 35341 et 62875 ; researchgate.net/publication/267858545.
- **Heures, calendrier, tour 6** (14:23:13 à 14:23:19) : ohlcv.io/posts/some-clock-ticks-are-more-important ; kenmacro.com/release-reactions et sa page ecb-17-dec-2026 ; nexusfi.com/a/strategies/intraday-seasonality-futures-trading ; tradeify.co/post/momentum-trading-strategies-for-futures-traders ; note.com/compass_5555/n/n1db1e3f263ab.
- **Réfutations, tour 6** (14:29:33) : ungeracademy.com/blog/sp500-short-strategies-hedge ; breakouttradingacademy.com/this-weird-e-mini-sp-500-strategy-is-simple-yet-very-profitable.
- **Autres marchés, tour 6** (14:30:26 à 14:33:37), aucune rendue : un PDF de la Banque du Canada et 14 pages de sywbdt.substack.com.

**Les 26 pages connues y sont, avec une correction.** Le compte de 24 pages pour « heures creuses » était faux : il comptait 5 adresses demandées mais non rendues et oubliait une page rendue, rangée dans un fichier à part. Le bon compte est 20.

**2. Autres appels après le message** (non interdits par son texte, non retirés). Pour chaque angle : heure du message, puis (lectures directes + recherches dans la base d'articles + lectures dans cette base). Ce sont des nombres d'appels ; un appel peut ouvrir plusieurs pages.

| Tour | Chercheurs | Détail |
|---|---|---|
| 4 | 4 | options_flux 13:49 (29+1+1) ; foule_particuliers 13:49 (27+0+1) ; nouvelles_imprevues 13:49 (9+0+0) ; motifs_appris 13:50 (0+15+21) |
| 5 | 15 | zone_de_bruit 13:59 (19+7+3) ; pratique 13:59 (100+1+0) ; ouvertures 13:59 (91+0+1) ; lead_lag_ticks 13:59 (11+5+7) ; ia_selection 13:59 (3+1+12) ; vwap_exces 13:59 (5+0+0) ; saisonnalite_regimes 14:00 (7+4+2) ; options_flux 14:04 (32+7+3) ; inter_marches 14:06 (35+12+8) ; par_indice 14:07 (25+0+0) ; refutations 14:07 (14+7+0) ; heures_creuses 14:07 (54+0+1) ; nouvelles_imprevues 14:08 (22+14+11) ; foule_particuliers 14:08 (65+0+0) ; motifs_appris 14:09 (12+13+14) |
| 6 | 15 | lead_lag_ticks 14:22 (11+12+7) ; pratique 14:22 (119+2+0) ; ia_selection 14:22 (1+17+13) ; zone_de_bruit 14:22 (17+0+0) ; saisonnalite_regimes 14:22 (0+0+0) ; ouvertures 14:22 (21+2+0) ; vwap_exces 14:22 (50+0+0) ; options_flux 14:26 (60+11+0) ; inter_marches 14:26 (108+12+2) ; par_indice 14:27 (31+10+11) ; refutations 14:29 (6+4+4) ; heures_creuses 14:29 (36+1+1) ; nouvelles_imprevues 14:30 (6+22+13) ; foule_particuliers 14:32 (28+18+10) ; motifs_appris 14:34 (5+15+12) |
| 7 | 18 | options_flux 15:14 (6+2+0) ; ouvertures 15:15 (9+0+0) ; zone_de_bruit 15:15 (9+0+0) ; saisonnalite_regimes 15:15 (4+0+0) ; pratique 15:15 (1+0+0) ; lead_lag_ticks 15:16 (7+5+2) ; tendance_liquidite 15:16 (2+0+0) ; vwap_exces 15:16 (8+0+0) ; inter_marches 15:17 (54+9+6) ; par_indice 15:17 (24+12+6) ; refutations 15:17 (23+0+0) ; heures_creuses 15:17 (40+0+0) ; nouvelles_imprevues 15:18 (22+12+10) ; foule_particuliers 15:19 (24+15+3) ; motifs_appris 15:20 (3+13+10) ; gros_ordres 15:20 (3+0+0) ; grandes_valeurs 15:22 (4+0+0) ; fabrication_prix 15:22 (60+0+0) |
| 8 | 15 | lead_lag_ticks 15:37 (0+20+17) ; saisonnalite_regimes 15:37 (25+0+3) ; pratique 15:37 (61+1+3) ; zone_de_bruit 15:37 (15+6+1) ; vwap_exces 15:37 (20+0+0) ; ouvertures 15:37 (12+10+1) ; options_flux 15:38 (6+12+3) ; tendance_liquidite 15:39 (4+4+3) ; refutations 15:40 (35+0+4) ; heures_creuses 15:42 (14+0+0) ; nouvelles_imprevues 15:43 (1+22+13) ; foule_particuliers 15:44 (43+11+4) ; gros_ordres 15:44 (0+12+15) ; grandes_valeurs 15:44 (1+18+14) ; fabrication_prix 15:45 (19+8+4) |
| 9 | 9 | tendance_liquidite 15:51 (85+3+0) ; heures_creuses 15:51 (16+0+1) ; zone_de_bruit 15:51 (41+1+2) ; pratique 15:51 (33+3+1) ; ouvertures 15:51 (31+2+0) ; vwap_exces 15:51 (52+1+0) ; gros_ordres 15:51 (28+14+2) ; saisonnalite_regimes 15:51 (45+0+0) ; fabrication_prix 15:56 (46+5+2) |
| 10 | 5 | ouvertures 16:06 (85+0+0) ; zone_de_bruit 16:06 (25+2+0) ; vwap_exces 16:06 (12+0+0) ; pratique 16:06 (13+0+0) ; saisonnalite_regimes 16:06 (26+0+0) |
| 11 | 2 | pratique 16:20 (55+2+0) ; ouvertures 16:20 (69+1+0) |
| 12 | 2 | pratique 16:28 (39+0+0) ; ouvertures 16:28 (45+0+0) |
| 13 | 13 | pratique 16:54 (22+1+0) ; heures_creuses 16:54 (15+0+0) ; zone_de_bruit 16:54 (18+2+0) ; vwap_exces 16:54 (19+0+0) ; ouvertures 16:54 (64+0+0) ; par_indice 16:54 (34+3+0) ; lead_lag_ticks 16:54 (4+4+0) ; tendance_liquidite 16:54 (25+0+0) ; motifs_appris 16:57 (103+5+0) ; fabrication_prix 16:58 (40+5+0) ; marche_calme 16:58 (83+3+0) ; temps_evenement 16:58 (51+4+1) ; cote_vente 17:01 (21+0+1) |
| 17 | 6 | vwap_exces 19:51 (9+0+0) ; filtres_signal 19:51 (1+0+0) ; marche_calme 19:52 (0+0+0) ; tendance_liquidite 19:52 (18+0+0) ; ouvertures 19:52 (3+0+0) ; cote_vente 19:52 (4+4+2) |
| 18 | 6 | cote_vente 19:56 (15+13+4) ; marche_calme 19:56 (10+13+5) ; ouvertures 19:56 (5+0+0) ; vwap_exces 19:56 (4+0+2) ; filtres_signal 19:56 (8+13+4) ; tendance_liquidite 19:56 (29+10+1) |

Total : 2 969 lectures directes, 519 recherches et 308 lectures dans les bases d'articles. Les 519 comprennent les 16 appels rendus par le catalogue de modèles et de données (voir plus haut) et 4 appels sans effet sur le contenu (2 refusés par ce catalogue, 2 à des outils de documentation). S'y ajoute un second lecteur (options, tour 4, 13:59:09) : 1 lecture directe. Les tours 1 à 3, 14 à 16 et 19 à 23 n'ont reçu aucun message. Le détail, appel par appel, avec chaque adresse, est dans `liste_complete.tsv` (3 837 appels, dossier d'essais `synthese3c`, hors du dépôt).

Parmi les lectures directes, quelques-unes interrogent la recherche interne d'un site ou d'un catalogue (OpenAlex, Zenodo, GitHub, PubMed Central, mql5.com), surtout aux tours 8 à 10. Aucun moteur web général n'a été ouvert par une commande ou comme une page, et aucun service d'archives.

### Ce qui est retiré

- **14 sources**, marquées « retirée (D136) » ; identifiant, titre, auteur, année, adresse et type restent : HEURES_CREUSES-T5-1 à T5-5 et T5-7 à T5-13 ; REFUTATIONS-T6-A et T6-32.
- **6 échecs** : 795, 823, 824, 825, 826, 829.
- **3 notes** de la liste « Sources non lues » (heures creuses, tour 5).
- Aucune phrase de « L'essentiel », des sections 2 et 5, ni du catalogue ne venait de ces pages. `idees_etape3_complement.md`, `catalogue_etape3.json` et `docs/IDEES.md` ne changent pas.

Trois cas à connaître :

- **HEURES_CREUSES-T5-5 est un ajout** : la passe précédente ne l'avait pas vue, parce que la table donne l'adresse du sommaire. Cinq de ses leçons viennent du lecteur tiers, les autres d'une lecture directe. Impossible de séparer : tout est retiré.
- **HEURES_CREUSES-T5-1** a aussi été ouverte en direct par le même chercheur, après le message (14:11:15). Les deux lectures ne se séparent pas : retirée.
- **HEURES_CREUSES-T5-13** : le lecteur tiers n'a rien rendu. Ses quatre pages ont été lues ensuite en direct. Elle est retirée parce que D136 compte ces pages ; aucun échec n'en dépendait.

### Ce qui reste, et pourquoi

| Page retirée pour un chercheur | Autre lecture notée comme source, gardée | Quand |
|---|---|---|
| T5-2 (balayage de la séance asiatique) | REFUTATIONS-T5-14, avec l'échec 783 | Après son message (14:07:31) |
| T5-3 et T5-4 (dimanche soir, ES et NQ) | REFUTATIONS-T5-7 et T5-8, avec l'échec 778, la fiche N183 et ses hypothèses SAI-10 et NEG-11 | Après son message (14:07:31) |
| T5-5 (Midnight Futures) | PRATIQUE-T6-18 | Après son message (14:22:30) |
| intraday-bias-session-analysis (tradingstats.net, seconde page de T5-11) | COTE_VENTE-T17-3 | **Avant** : page lue à 19:51:40, message à 19:52:24 |
| session-open-analysis-futures (tradingstats.net) | COTE_VENTE-T17-5 | **Avant** : page lue à 19:52:06, message à 19:52:24 |
| mean-reversion-trading-strategy (tradingstats.net) | PRATIQUE-T8-3 et COTE_VENTE-T17-6 | Après : 15:42:51 (message à 15:37:49) et 19:53:06 (message à 19:52:24) |

Ces lectures sont directes, sur le site, par un autre chercheur. **Seules COTE_VENTE-T17-3 et T17-5 datent d'avant le message de leur chercheur** : elles restent dans tous les cas. Les autres sont d'après : « réfutations » avait reçu le sien à 14:07:31 et a ouvert ses pages à partir de 14:09 ; « pratique » à 14:22:30, puis à partir de 14:25. Elles restent par la règle appliquée plus haut. Prise au mot, la mission les retirerait, et N183 avec elles.

Les autres pages rendues par le lecteur tiers n'ont été notées comme source par personne d'autre (les 22 adresses cherchées une à une dans la table des sources). Quelques-unes ont été ouvertes ailleurs, sans être notées. Les échecs 827, 828, 830 et 831, du même chercheur, viennent de lectures directes : ils restent.

### Comptes avant et après

| Mesure | Avant | Retrait | Après |
|---|---|---|---|
| Fiches en place / testables | 239 / 219 | 0 | 239 / 219 |
| Hypothèses | 288 | 0 | 288 |
| Variables | 638 | 0 | 638 |
| Échecs en place | 1 521 | −6 | 1 515 |
| Dont tours 1 à 6 | 928 | −6 | 922 |
| Dont réfutations / heures creuses | 97 / 41 | −1 / −5 | 96 / 36 |
| Échecs retirés (D134 et D136) | 13 | +6 | 19 |
| Identifiants de source retirés | 64 | +14 | 78 |
| Lignes de la table des sources touchées | 47 | +14 | 61 |
| Notes des chercheurs | 1 306 | −3 | 1 303 |
| Lignes de `docs/IDEES.md` | 350 | 0 | 350 |
| Lignes de `SYNTHESE.md` | 647 | 0 | 647 |

### Les preuves

- **Anciens textes** (`preuve.py`, textes tirés de `git show 9393b4d:…`) : nombres propres et suites de 5 mots propres des 6 échecs, des 14 cellules « Lu » et des 3 notes, plus les 8 idées que les deux chercheurs avaient tirées de ces pages. **0 retrouvé dans 42 fichiers**, avant d'écrire cette section ; depuis, 3 nombres, qui sont les trois adresses daytradingbias.com citées plus haut. Témoin : la même recherche sur les textes d'avant le retrait en trouve 378. Limite : un nombre ou une suite qui est aussi dans un texte permis n'est pas compté comme propre.
- **`verifier.py`** : listes fixes complétées, avec la décision attendue pour chaque marque. Il lit maintenant les identifiants qui finissent par une lettre (REFUTATIONS-T6-A lui échappait) et compte les lectures d'une ligne mêlée. Nombre de variables refait : 638, inchangé.
- **Contrôles vus en échec** (`abimer.py`, copies abîmées en mémoire) : 55 essais pour D136, tous vus ; 107 essais de D134 rejoués, tous vus ; dépôt sain : 0 faute.
- `python3 labo/experiences/catalogue/verifier.py` rend 0. `ecrire_idees.py` relancé : « rien a changer ».
- L'historique git garde les anciennes versions : il n'est pas réécrit.

### Ce qui n'a pas pu être vérifié

- Aucun journal ne manque : 207 chercheurs, 207 notes, 207 journaux. Le message n'apparaît dans aucun autre flux de la session.
- Une adresse fabriquée par une boucle de commande peut ne pas être lisible dans l'appel. Les nombres de lectures directes sont donc des nombres d'appels, et le tableau « prise au mot » est une estimation (moment de lecture non retrouvé pour 62 sources).
- Un second lecteur a pu rouvrir une page par un lecteur tiers sans avoir reçu le message lui-même. C'est le cas pour N183 (14:21:36). La règle vise le chercheur qui l'a reçu : non compté.
- Les refus d'autres services (crédits ou forfait épuisés) ne sont pas ce message : ils n'ont pas été traités comme une limite à ne pas dépasser.

### À voir par le chef de projet

1. **La portée de la règle, à trancher en deux questions**, par une phrase dans `docs/DECISIONS.md` :
   - ouvrir en direct une adresse connue, après le message : permis (appliqué ici) ou non ? Si c'est non, au moins 42 fiches et 47 hypothèses de moins ;
   - chercher ou lire dans une base d'articles, après le message : permis (laissé ainsi ici) ou non ? Si c'est non, une passe retire environ 206 sources, 84 échecs, N213, N217 et N218, donc IA-5, IA-13 et EXT-3 (troisième des dix meilleures).
   - Avis du réparateur : le texte du message n'interdit pas la première, mais il va plutôt contre la seconde.
2. **N233 et REG-14, retirées par D136 (a)** : la raison donnée est que leur page n'a été trouvée que par une recherche faite après le message. Le balayage montre qu'elle était **déjà sortie au tour 3**, dans trois recherches permises (13:18:30 et 13:18:32, même angle ; 13:19:32, zone de bruit), avant tout message. La section V1 plus haut disait seulement qu'aucune note ne la donnait. Rien n'est remis ici : la décision est à garder ou à revoir. Les quatre pages kenmacro.com, elles, ne sont vues nulle part avant.
3. **Site qui refuse les robots** : le chercheur « autres marchés », tour 6, a aussi fait 20 lectures directes de sywbdt.substack.com, sans les noter ni en citer rien. Le compte de « 54 lectures » du complément est celui des lectures notées, pas des pages ouvertes. Aucun contenu à retirer n'a été trouvé.
4. **D136 (b) et sa mission** parlent de 24 pages au tour 5 : 20 ont été rendues.

### Après la vérification

Une vérification indépendante a relevé 6 défauts : 2 importants, 4 mineurs. Cinq sont corrigés ou justifiés ici ; le premier attend le chef de projet. **Toujours aucune fiche et aucune hypothèse touchée**, et les comptes du retrait ne changent pas.

| Défaut | Suite donnée | Où |
|---|---|---|
| V1, important : la règle est appliquée dans un sens étroit, et les recherches dans les bases d'articles sont discutables même ainsi | **Pas tranché ici** : c'est au chef de projet, et rien de plus n'est retiré avant sa décision. Le texte exact du message est cité. L'effet est mieux mesuré : le chiffre de 194 sources oubliait les pages trouvées par une recherche dans une base, puis lues en direct. Avec elles : environ 206 sources et 84 échecs ; mêmes 3 fiches et 3 hypothèses | « La règle appliquée, et la question qui reste » ; « À voir par le chef de projet », point 1 |
| V2, important : phrase fausse sur les autres lectures des pages retirées | Corrigé, après avoir cherché les 22 pages une à une : trois lignes ajoutées, moment de lecture donné pour chacune. La même phrase incomplète est corrigée dans le complément | « Ce qui reste, et pourquoi » ; complément, section 7, première passe |
| V3, mineur : recherches sur le catalogue de modèles et de données non nommées | Corrigé : chercheurs, tours, heures, et raison du classement. Constat refait : aucune source nouvelle n'en vient | Même section que V1 ; tableaux 1 et 2 ; complément, section 7, seconde passe |
| V4, mineur : HEURES_CREUSES-T5-13 et sa note retirées, alors que le lecteur tiers n'a rien rendu | **Laissé ainsi, exprès.** D136 (b) compte ces pages parmi celles à retirer, et seul le chef de projet peut revenir sur sa décision. Rien ne dépend de cette source. Si la lecture directe est confirmée, elle peut être rendue depuis git (13 sources et 2 notes au lieu de 14 et 3) | « Ce qui est retiré » |
| V5, mineur : `verifier.py` ne voit ni une note remise, ni un compte faux | Corrigé : nombre fixe de notes retirées (13 par D134, 3 par D136), et six comptes écrits dans le complément comparés à ceux du fichier. **Limite qui reste** : l'ancien texte d'un échec retiré, collé dans un échec gardé, n'est pas vu ; les comptes de `SYNTHESE.md` non plus | `verifier.py`, `comptes_du_complement` |
| V6, mineur : l'ancienne ligne « 24 pages » sans renvoi | Corrigé sur la ligne même. Le chiffre de D136 (b) reste à corriger par le chef de projet | « Trouvé en cherchant ailleurs, non retiré » |

**Trouvé en plus par le nouveau contrôle** : l'introduction de la table des sources du complément disait encore « 64 lectures (47 lignes) » retirées. C'est corrigé : 78 lectures, 61 lignes.

Contrôles refaits :

- `python3 labo/experiences/catalogue/verifier.py` rend 0 ; `ecrire_idees.py` relancé : « rien a changer » ; `SYNTHESE.md` : 647 lignes.
- Contrôles nouveaux vus en échec sur des copies en mémoire : 11 sur 11 (3 notes remises, 1 note effacée, 6 comptes faux, 1 échec effacé). Les essais précédents sont rejoués, tous vus : 55 pour D136, 107 pour D134.
- Anciens textes : `preuve.py` rejoué, 0 reste dans 42 fichiers, sauf les 3 nombres déjà expliqués (adresses daytradingbias.com citées dans ce rapport) ; témoin : 378 trouvés dans les textes d'avant. Le contrôle des articles de V3 se fait par leur numéro : un article cité sans numéro n'aurait pas été reconnu.
- Limite du nouveau chiffre de V1 : c'est une estimation. Elle regarde le journal du chercheur seulement ; un autre a pu voir la même adresse plus tôt.
