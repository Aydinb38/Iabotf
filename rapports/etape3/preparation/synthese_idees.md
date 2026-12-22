# La synthèse des idées de l'étape 3 : 256 fiches rangées en 308 hypothèses

Mission : `mission_synthese_idees.md`. Catalogue : `docs/recherche/catalogue_etape3.json`. Réserve d'idées : `docs/IDEES.md`. Synthèse lisible : `docs/recherche/SYNTHESE.md`.
Commande qui contrôle le catalogue : `python3 -m labo.experiences.catalogue.verifier` (rend 0 : « catalogue entier et cohérent »).
Aucune recherche web, aucune donnée de marché, aucun calcul de gain. Les chiffres sont ceux que les sources annoncent. **Aucun essai n'a été dépensé.**

## Conclusion

- Les 256 fiches sont toutes rangées : 235 testables, 21 non testables.
- Elles donnent 308 hypothèses. 10 ont un gain attendu « élevé », 55 « moyen », 243 « faible ».
- **Aucune n'est prouvée pour nous.** « Élevé » veut dire : plusieurs occasions par jour et un gain net annoncé par une source. Les dix ont toutes une forte réserve, et quatre sont des idées de modèle ou de sortie (étapes 4 et 5), pas des occasions de l'étape 3.
- Le midi européen, l'heure après la clôture hors États-Unis et la soirée du GER40 restent presque vides.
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
| Gain attendu | élevé 10, moyen 55, faible 243 |
| Coût | faible 52, moyen 203, élevé 53 |
| Variables nommées | 660 : 67 dans la table du socle, 62 avec une primitive existante seulement, 531 à écrire ou sans donnée |

| Gain attendu | Coût faible | Coût moyen | Coût élevé |
|---|---|---|---|
| Élevé | 2 | 8 | 0 |
| Moyen | 6 | 47 | 2 |
| Faible | 44 | 148 | 51 |

Fréquence des hypothèses : 69 à plusieurs occasions par jour, 98 à une par jour, 141 rares.
Preuve annoncée par les fiches : brute 123, sans chiffre 57, nette 38, nette hors échantillon 26, échec annoncé 12.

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
| Asie | 69 | 7 |
| Ouverture et matin de l'Europe | 65 | 7 |
| Midi européen | 50 | 12 |
| Ouverture et matin des États-Unis | 130 | 17 |
| Après-midi des États-Unis | 86 | 15 |
| Clôture | 30 | 3 |
| Après clôture | 15 | 2 |
| Toutes les heures | 70 | 43 |

Les 12 hypothèses fréquentes du midi européen trompent un peu. Presque toutes débordent sur d'autres tranches, et deux sont des témoins qu'on attend perdants (NEG-10, NEG-13). Le complément n'y compte que deux idées fréquentes (N043, N232). La seule règle à gain moyen propre à cette heure est LIQ-3 (N116, GER40), sans gain net établi.

**Familles**

- Aucune hypothèse à plusieurs occasions par jour : zone de bruit (1 hypothèse), gaps (9), calendrier et annonces (36), nouvelles et chocs (8).
- Une seule : ouvertures (27), régimes (13), flux et options (4), garde-fous (8).
- Aucune au-dessus de « faible » : gaps, ticks (5), calendrier, flux, nouvelles, et par construction garde-fous et témoins négatifs.
- **Indices** : NETH25 et E35 ne sont nommés que par 3 hypothèses, CHINAH par 6, EUSTX50 par 8, hors hypothèses « tous indices ».

## 5. Les dix hypothèses au meilleur gain attendu pour leur coût

Ordre : gain attendu, puis coût, puis étape. Le détail des réglages est dans le catalogue.

| N° | ID | Coût | Étape | Règle en une phrase | Fiches | Réserve |
|---|---|---|---|---|---|---|
| 1 | CAS-1 | faible | 3 | US500 : suivre une clôture d'une minute hors du canal des 5 minutes précédentes, avec stop court et suiveur | N176 | Au moins 9 504 réglages essayés, sans hors échantillon |
| 2 | SOR-1 | faible | 5 | Garder la position quand la prévision passe sous le demi-spread | N122 | Demande un modèle qui prévoit déjà |
| 3 | OUV-1 | moyen | 3 | Vendre sous le range des 30 premières minutes, après une zone formée dehors puis cassée | N081 | Facteurs de profit contradictoires ; environ 1,5 occasion par jour |
| 4 | REP-1 | moyen | 3 | NAS100 : acheter quand la moyenne 4 minutes remonte dans une tendance 15 minutes haussière | N032 | En échantillon, sans glissement |
| 5 | EXT-3 | moyen | 3 | Contrer un RSI « par visibilité » extrême à la fois sur 1, 5 et 30 minutes | N218 | Baisse hebdomadaire moyenne de 18 %, pas de témoin au hasard |
| 6 | EXT-4 | moyen | 3 | Contrer un dépassement profond compté en événements, sortir à la confirmation suivante | N250 | Devises en 2015 ; plusieurs paires perdent |
| 7 | AVR-1 | moyen | 3 | Acheter la traversée d'un niveau haut touché ensemble par US500 et NAS100 | N055 | 302 trades en 5 mois ; presque rien sur ES |
| 8 | EXT-41 | moyen | 4 | Un modèle choisit entre contrer au petit seuil et attendre le grand | N251 | Devises en 2015, sans commission |
| 9 | AVR-19 | moyen | 4 | Prévoir les 5 à 15 minutes suivantes par les retards des autres indices | N122 | La source utilise 272 portefeuilles d'actions |
| 10 | IA-6 | moyen | 4 | Un modèle à part pour la vente, avec un seuil plus dur que pour l'achat | N128, N130 | Choix sur la validation, pas de glissement |

Juste derrière, à gain moyen et coût faible, donc rapides à mesurer : REP-2 (N189), LIQ-3 (N116), SAI-1 et SAI-2 (N071), SAI-3 (N102), SOR-2 (N119).

## 6. À décider ou à surveiller

- **Fréquence de OUV-1.** Classée « plusieurs par jour » pour environ 1,5 occasion par jour (N081). Avec un classement « une par jour », elle passerait à « moyen ».
- **Noms du socle.** 13 noms cités dans `variables_socle` (`n_haut_sp`, `n_bas_sp`, `n_clot_sp`, `n_haut_jour`, `n_bas_jour`, `n_haut_nuit`, `n_bas_nuit`, `n_haut_seance`, `n_bas_seance`, `n_ouv_seance`, `u15`, `u45`, `u360`) sont des lignes internes de la table : des prix ou des unités, pas des variables données au modèle. Ils servent à écrire une règle, pas à nourrir un modèle.
- **SAI-9** (N169) peut être impossible l'hiver : pause de 12:00 à 14:00 à Hong Kong (échec 1347). À vérifier dans MT5.
- **17 fiches** viennent d'un site qui refuse les robots de lecture, et N108 dépend de sources trouvées après un message de limite. Le propriétaire doit dire s'il les garde.
- **Compte des essais.** 308 hypothèses mesurées ensemble donneront des gagnants par hasard. Tous les réglages essayés se comptent.
- **Reprise en cours.** À son retour, les sections 7 et 8 de la synthèse, le catalogue et ce rapport sont à compléter.

## Après la vérification

(à remplir)
