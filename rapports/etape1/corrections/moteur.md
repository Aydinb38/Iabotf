# Corrections du groupe « moteur »

Fichiers changés : `outils/rejouer_ticks.py`, `outils/verif_moteur.py`, `outils/calibrer_moteur.py`, `outils/verif_mt5.py`,
`labo/moteur_ticks.py`, `labo/calendrier.py`, `labo/couts.py`, `outils/tests_pieges.py` (familles C et D).
`labo/marche.py`, `labo/moteur.py` et `labo/etiquettes.py` n'ont pas été touchés.

**État des pièges : famille C 23/23, famille D 42/42** (lancées en entier sur le code final, après la contre-vérification ; 21/21 et 38/38 avant).

**Preuve que les pièges ratent sur l'ancien code** : les nouveaux pièges ont été lancés dans une copie jetable du code de départ
(6c38257). D29 à D34, D36, D37, D38, C12 et C20 y ratent. D35 y est attrapé : il fige un comportement déjà juste (voulu), il ne
révèle pas un défaut. C1 à C11 et C13 à C19 y sont aussi attrapés : le code était juste, c'est le piège qui était aveugle. Leur
preuve est le tableau de fautes remises, plus bas. Pour lancer C14 sur l'ancien code, il a fallu retirer l'option `sans_limite`,
qui n'y existe pas.

## Remarque par remarque

### N201 — décisions que le laboratoire n'admet pas : corrigée
Le rejeu recalcule `marche.limites` pour chaque décision. Une décision non admise (courtier fermé, source muette d'habitude, durée qui
ne tient pas) ou une heure limite plus tardive que celle du laboratoire est un refus, avec le nombre. L'heure limite utilisée est
toujours celle recalculée. Piège D29 : 50 décisions prises courtier fermé, +5,6 points de gain moyen. L'ancien code ne donnait pas
cette raison ; il laissait passer sans un mot les heures limites repoussées d'une heure.

### N202 — nombre de positions : corrigée
Le rapport écrit le réglage et le nombre de positions observées ; plus de positions que le réglage est un refus. Les morceaux d'un
même ordre (même groupe, même instant, même sens) comptent pour une position et sont tous rejoués (avant, un sur deux était jeté).
Le rejeu au tick ne permet jamais plus de positions que le champion n'en a eu. Piège D30 (2 972 ordres, 5 944 morceaux).

### N204 — ticks manquants : corrigée
Les ticks relus sont comparés, seconde par seconde, à la colonne `n`. Mesure de l'égalité :

| indice, mois | ticks relus | somme de `n` | secondes et `n` égaux |
|---|---|---|---|
| USTEC 2024-02 | 1 173 957 | 1 173 957 | oui |
| USTEC 2022-03 | 1 537 756 | 1 537 756 | oui |
| DE30 2024-02 | 518 121 | 518 121 | oui |
| DE30 2022-03 | 876 371 | 876 371 | oui |
| NETH25 2024-04 | 593 995 | 593 995 | oui |
| CHINAH 2024-08 | 432 671 | 432 671 | oui |

L'égalité est exacte : la tolérance est donc zéro. Piège D31 : mois coupé au 24 (69 765 ticks en moins) et un seul tick retiré, refusés.

### N107 — colonnes non comparées : corrigée
`meme_liste` compare aussi `motif` et `cout_spread_frac`, et, si elles sont présentes, `sl_final`, `tp`, `frais_frac`, `ouvert_fin`.
Piège D32 : 6 falsifications sur 6 refusées (0 sur 6 avant).

### N206, N208 — contenu du rapport et silences : corrigées
Le rapport porte l'indice, la période, le scénario, le délai, le nombre de positions, les empreintes des deux fichiers, et le nombre
d'ordres qui ont traversé un silence imprévu avec leur résultat moyen en spreads, dans les deux moteurs. Piège D36. Une entrée mal
formée est un refus écrit, plus un plantage : piège D33.

### Blocs mensuels : corrigé
Un bloc où un ordre reste ouvert est relu avec une suite deux fois plus longue, jusqu'à la fin de la période. Piège D34 : 60 ordres,
dont 59 soldés après le changement de mois ; avec une suite de zéro jour, résultat identique à celui d'un seul tenant (l'ancien code
donnait un autre résultat).

### N108 — calibrage : corrigée en partie
Ajout d'un critère par indice : moyenne des mois, pondérée par les ordres, au plus +0,02 spread. S'y ajoutent le profil « objectif
serré, stop large » et la comparaison des ordres qui traversent un silence (option `--silences-seuls` pour les isoler).

Justification du seuil. Dans les anciens rapports, la moyenne par indice la plus haute est +0,0034 (JP225) et les erreurs types sont
au plus de 0,0051 : +0,02 est à plus de trois erreurs types, donc peu de fausses alarmes. Moteurs truqués :

| essai | moteur | mois | moyenne de l'indice | mois refusés | indice refusé |
|---|---|---|---|---|---|
| US500, 3 mois | vrai | +0,0103 ; −0,0027 ; −0,0075 | +0,0001 ± 0,0027 | 0 | non |
| US500, 3 mois | spread −4 % | +0,0742 ; +0,0307 ; +0,0385 | +0,0479 ± 0,0048 | 1 sur 3 | oui |
| US500, 3 mois | 1 % des stops effacés | +0,0303 ; +0,0294 ; +0,0132 | +0,0244 ± 0,0041 | 0 | oui |
| FR40 2024-02 | vrai | −0,0004 | −0,0004 | 0 | non |
| FR40 2024-02 | spread −4 % | +0,0386 | +0,0386 | 0 | oui |

« Refusés » s'entend sans compter l'accord avec l'échelle, qui se trompe forcément quand on ne truque que le moteur.
**Limite** : le cas « 1 % des stops effacés » n'est vu que de justesse (+0,0244 pour +0,02), et sur un seul indice. Le relecteur
mesurait +0,008 à +0,026 : sur un indice où le moteur est prudent au départ (USTEC, −0,02), cette faute peut passer. Le critère
réduit le trou, il ne le ferme pas.

Essai de bout en bout sur un indice et un mois (NETH25, 2024-04) : −0,0029 ± 0,0020, accepté. Le calibrage complet n'a pas été
relancé, et le rapport produit par cet essai n'a pas été gardé.

### N207 — recoupement avec les essais MT5 : corrigée
`verif_mt5` appelle la vraie fonction de tirage de `verif_moteur`, et dit pourquoi un recoupement est impossible (rapport absent, autre
tirage, rapport ancien). Piège D38 : 11 600 ordres exécutés des deux côtés. MT5 n'a pas été lancé.

### M13 (reste) — heure limite au tick : corrigée
`simuler_ticks` refuse des ordres sans `t_limite`, sauf `sans_limite=True`. Piège C12.

### N205, P10, P12, P14 — pièges aveugles à la vente : corrigées
Les pièges d'exécution (C1 à C11, C13 à C16) sont joués à l'achat et en miroir à la vente. C14 couvre aussi l'échelle. C15 couvre
l'arrêt dès la seconde suivante et une seconde de reprise à 50 ticks. Une faute remise à la fois, dans une copie jetable :

| faute remise | pièges qui la voient |
|---|---|
| aucune (témoin) | aucun |
| vente : objectif gagné dès la touche | C1, C14 |
| vente : stop seulement s'il est dépassé | C14 |
| vente : stop sans glissement | C9, C10 |
| vente : saut payé au niveau du stop | C3, C15 |
| vente : sortie au temps non plafonnée | C11 |
| marge d'arrondi retirée de l'échelle | C14 |
| marge d'arrondi retirée du moteur | C14 |
| échelle : saut non testé à la première seconde (défaut d'origine) | C15 |
| le même, vente seule | C15 |
| vente : gain d'un ajout jugé au prix d'exécution | C16 |
| moteur au tick sans contrôle de l'heure limite | C12 |
| position fermée dans la seconde comptée comme libre | C13 |
| Sydney sans heure d'été | C17 |
| spread fixe quand le marché s'agite | C17 |
| mois absent ignoré | C18 |
| bougies : entrée vide non traitée | C19 |
| bougies : durées interdites permises | C19 |

### M17, P9 — jours spéciaux : corrigée en partie
Piège D35 sur le vendredi saint 2021 : 32 ordres admis, 21 traversent l'arrêt, soldés 57,3 h plus tard, de −45,8 à +43,1 points ;
mêmes ordres et mêmes prix au tick.

Bord de spread : avant un arrêt imprévu, le spread n'était pas élargi, ce qui favorise le robot. Mesure sur 2021 (un ordre par minute
admise, durées de 5 et 30 minutes) :

| indice | ordres | ordres touchés | avantage des touchés | avantage sur l'année |
|---|---|---|---|---|
| USTEC, avant | 644 479 | 192 | 1,85 spread | 0,00055 spread par ordre |
| USTEC, après | 644 479 | 178 | 1,98 spread | 0,00055 spread par ordre |
| DE30 (inchangé) | 587 330 | 188 | 1,08 spread | 0,00034 spread par ordre |

L'effet est favorable au robot : la mission demandait alors de corriger. Seul ce qui est connu d'avance l'a été, pour les indices
américains : 9:15 le vendredi saint et 13:00 les demi-séances (piège C20). **Cette correction ne change presque rien** (14 ordres sur
192). Le reste vient de pannes de la source, impossibles à prévoir ; c'est une limite acceptée, cent fois sous la tolérance de 0,05.

### M18, M19, M22 — sans piège : corrigées
C17 (heure de Sydney contre `zoneinfo`, 2019 à 2026, 140 256 instants, 0 écart ; spread en marché agité), C18 (mois absent nommé), C19
(bougies : entrée vide, durées refusées).

## Changements d'interface
- `moteur_ticks.simuler_ticks` : `t_limite` obligatoire, sauf `sans_limite=True`.
- `rejouer_ticks.une_position_a_la_fois` et `table_au_tick` : options `groupe` (et `sens`) en plus. Dans la table au tick, `groupe` est le rang
  de la première décision du groupe (inchangé pour un ordre simple).
- Rapport du rejeu, champs en plus : `reglages_de_reference`, `positions_simultanees_observees`, `positions_permises_au_tick`,
  `decisions_non_admises`, `limites_trop_tardives`, `ordres_du_champion`, `silences_imprevus_traverses`, `mois_ticks_manquants`,
  `sha256_decisions`, `sha256_champion`.
- `verif_moteur` : `--avec-trous` devient `--silences-seuls` (suffixe `_silences`) ; `admission_differente` devient `silences_differents` ;
  champs `empreinte_ordres`, `silences_seuls`, `silences_traverses` en plus ; fonction `tirer_ordres`.
- `calibrer_moteur` : version 4 ; `--avec-trous` et `calibrage_moteur_trous.json` supprimés ; clés `indice` et `tolerance_indice_en_spreads`.
- `verif_mt5.recoupement_verif_moteur` rend toujours un dictionnaire, avec `impossible` si la comparaison ne se fait pas.
- `calendrier.dernieres_minutes_us` : nouvelle fonction. Le spread de `couts.facteur_horaire` change ces jours-là (indices américains).

## À faire ailleurs
- `outils/porte.py` lit encore `calibrage_moteur_trous.json`, qui n'existe plus : retirer cette pièce, sinon la porte refusera.
- `outils/porte.py` doit comparer au champion l'indice, la période, le scénario, le délai, le nombre de positions et les empreintes.
- `outils/interdits.py` refuse toute position gardée d'une séance à l'autre, même une seule : un ordre honnête piégé par un arrêt imprévu
  ferait rejeter tout le champion.
- Relancer le calibrage complet et la pièce MT5 (version et empreintes changées). Supprimer `verif_moteur_*_trous.json` et
  `calibrage_moteur_trous.json`, périmés.
- Les mesures faites sur les indices américains avant ce changement de spread diffèrent très légèrement (vendredi saint, demi-séances).

## Décisions à noter dans docs/DECISIONS.md
- Un rejeu dont il manque un seul tick est refusé : l'égalité avec la couche d'une seconde est exacte sur six mois mesurés.
- Les morceaux simultanés d'un même ordre comptent pour une seule position.
- Le calibrage juge aussi la moyenne de chaque indice, au plus +0,02 spread.
- Le spread est élargi avant 9:15 le vendredi saint et avant 13:00 les demi-séances américaines ; les pannes imprévues restent sans
  élargissement (0,0006 spread par ordre au plus, sur 2021).

Note : les lignes de fin des commits suivent la consigne d'attribution de la session, différente de celle de `CONSIGNES.md`.

## Après la contre-vérification

Points repris : N108, M17 et V3 à V7. V1, V2 et V8 touchent des fichiers qui ne sont pas à cette mission (voir plus bas).

| point | statut | piège neuf | sur l'ancien code |
|---|---|---|---|
| N108 | corrigée, avec une limite écrite | D42 | raté |
| M17 / P9 | reproche écarté, essais à l'appui | aucun | sans objet |
| V3 heure limite plus tôt | corrigé | D39 | raté |
| V4 deux paliers mélangés | corrigé | D40 | raté |
| V5 entrées mal formées | corrigé | D41 (19 cas) | raté (3 sur 19) |
| V6 position ouverte à la fin, glissement au marché | corrigé | C21, C22 | attrapés : le code était juste, preuve par fautes remises |
| V7 texte sur 13:00 | corrigé (textes de C20 et de `dernieres_minutes_us`) | aucun : aucun calcul ne change | sans objet |

« Ancien code » : `rejouer_ticks.py` et `calibrer_moteur.py` du commit 7ffe1a1, dans une copie jetable, avec les nouveaux pièges.

### N108 — comparer chaque indice à lui-même
`calibrer_moteur` garde l'écart du moteur sain pour les 39 couples indice et mois du calibrage (`ECART_DE_REFERENCE`, valeurs du premier
calibrage complet accepté). La moyenne d'un indice est refusée si elle dépasse sa référence de plus de +0,01 spread. Un indice sans aucun
mois de référence est refusé : on ne sait pas le juger.

Fausses alarmes. Le moteur sain d'aujourd'hui, comparé à la référence sur six couples indice et mois (USTEC 2024-08, DE30 2025-10, NETH25 2024-04,
US500 trois mois), s'en écarte d'au plus 0,0036. Le seuil est presque trois fois plus haut.

Fautes vues. Effet attendu de chaque faute sur le moteur rapide, sans tirage au sort, mêmes ordres que `verif_moteur` :

| indice | spread −4 %, 2024-08 | spread −4 %, 2025-10 | 1 % des stops effacés, 2024-08 | idem, 2025-10 |
|---|---|---|---|---|
| USTEC | +0,0439 | +0,0492 | +0,0322 | +0,0280 |
| US500 | +0,0459 | +0,0639 | +0,0211 | +0,0196 |
| US30 | +0,0495 | +0,0381 | +0,0226 | +0,0223 |
| DE30 | +0,0415 | +0,0376 | +0,0215 | +0,0226 |
| UK100 | +0,0370 | +0,0419 | +0,0104 | +0,0083 |
| FR40 | +0,0337 | +0,0426 | +0,0143 | +0,0145 |
| STOXX50 | +0,0413 | +0,0373 | +0,0067 | +0,0060 |
| AUS200 | +0,0604 | +0,0525 | +0,0121 | +0,0105 |
| JP225 | +0,0365 | +0,0370 | +0,0198 | +0,0168 |
| HK50 | +0,0391 | +0,0427 | +0,0085 | +0,0131 |
| NETH25 | +0,0335 | +0,0385 | +0,0114 | +0,0107 |
| SPN35 | +0,0425 | +0,0383 | +0,0032 | +0,0040 |
| CHINAH | +0,0619 | +0,0573 | +0,0070 | +0,0113 |

Un spread sous-payé de 4 % est vu sur les treize indices. Même 2 % dépasse le seuil partout (+0,0148 au moins).
**Limite** : 1 % des stops effacés n'est vu avec marge que sur USTEC, US500, US30, DE30 et JP225, de peu sur FR40, AUS200, NETH25 et HK50, et passe
sur UK100, STOXX50, SPN35 et CHINAH, où peu d'ordres finissent au stop. Le code du moteur est le même pour tous les indices : une telle faute ferait
donc refuser le calibrage par les premiers. Une faute propre à l'un des quatre derniers passerait, pour 0,01 spread par ordre au plus.

Piège D42 (USTEC 2024-08, tirage au sort des stops effacés) : moteur sain −0,0339, accepté ; spread −4 % +0,0100 et stops effacés −0,0041, tous
deux acceptés sans la référence et refusés avec elle (dérives +0,0475 et +0,0334).

Conséquence : un changement voulu du moteur ou du modèle de coûts qui déplace ces écarts fera refuser le calibrage, jusqu'à ce que la table soit
remesurée et changée en le disant. Essai de bout en bout sur NETH25, 2024-08 (copie jetable) : accepté, dérive jugée. Le calibrage complet n'a pas
été relancé.

### M17 / P9 — pas d'élargissement avant une panne : reproche écarté
Le premier rapport (et le contre-vérificateur) classaient ce point « partiel » : le spread n'est pas élargi avant un arrêt imprévu, ce qui
favoriserait le robot. Deux essais montrent qu'il ne faut pas l'élargir.
1. Le vrai spread de la source ne s'élargit pas avant ces arrêts. Rapport entre le spread médian des cinq dernières minutes et celui des
   vingt-cinq minutes précédentes, en 2021 : USTEC 1,003 sur 14 arrêts imprévus (0,997 à des instants quelconques) ; DE30 1,024 sur 13 arrêts
   (1,000). Aucun arrêt ne dépasse 1,5, alors que le bord de fenêtre porte le spread à 2 ou 3 fois sa valeur. L'« avantage » de 0,0006 spread par ordre
   n'est donc que l'écart avec un élargissement qui n'a pas lieu.
2. L'élargir ferait entrer le futur dans le laboratoire : `demi` est lisible à la décision. Sur un marché inventé à douze pannes, un générateur
   qui lit un spread ainsi élargi donne 6 signaux, tous suivis d'une panne (0 signal avec le code actuel), et `causalite` ne le voit pas
   (causal, 0 écart).

Le code reste donc tel quel : élargissement avant les seuls arrêts connus d'avance.

### V3 — heure limite plus tôt
La règle de la mission reste : le juge rejoue avec sa propre heure limite. Si une limite plus tôt change la liste d'ordres, le refus le dit en premier,
avec le nombre et le remède (raccourcir `duree_max`). Si elle ne change aucun ordre, rien n'est reproché.

### V4 — ordres à deux paliers
Les deux listes sont mises face à face avec l'objectif, le stop final, les frais et le spread en plus des clés d'avant, et des clés arrondies à 1e-9
(une liste relue d'un fichier texte peut différer au dernier chiffre). D40 : 2 972 ordres à deux paliers, dont 2 899 sortis ensemble, reconnus
dans quatre rangements ; un seul objectif changé est encore refusé, et compté juste (1 ordre).

### V5 — entrées mal formées
Période, scénario, délai, nombre de positions, longueur, type et présence des colonnes sont contrôlés avant tout calcul. Une durée de plus d'un an
est refusée : à la valeur la plus grande, l'addition débordait. Une période à l'envers est maintenant un refus qui la nomme. La ligne de commande
refuse aussi par écrit un fichier de périodes illisible.

### V6 — fautes remises une à une (copie jetable)
| faute remise | piège |
|---|---|
| aucune (témoin) | aucun |
| vente encore ouverte valorisée au bid | C21 |
| achat encore ouvert valorisé à l'ask | C21 |
| moteur au tick : position ouverte valorisée au milieu | C21 |
| vente : glissement oublié à l'entrée | C22 |
| vente : glissement oublié à la sortie | C22 |
| achat : glissement oublié à l'entrée | C22 |

### Changements d'interface en plus
- Rapport du rejeu : champ `limites_plus_tot` en plus ; `max_positions` et `latence_ms` valent `null` quand le réglage donné est invalide.
- `rejouer_ticks.CLES_DE_TRI` devient un tuple ; `juger` ignore les colonnes de décisions qu'il ne connaît pas.
- `calibrer_moteur` : version 5 ; `juger_indice(lignes, reference=None)` ; champs `derive_en_spreads` et `tolerance_derive_en_spreads` ; un indice
  dont aucun mois n'a de référence est refusé (l'option `--mois` avec d'autres mois ne donne donc plus « OK »).

### À faire ailleurs en plus
- **N104 / V1** (`labo/marche.py`, `outils/causalite.py`) : `hab_fin` contient l'horaire habituel des journées suivantes, calculé avec les silences à
  venir ; un générateur qui les lit est déclaré causal. Changer ou retirer ces lignes dans les copies de `causalite` pour les journées postérieures
  à la coupe, écrire dans `marche.py` que seule la ligne de la journée en cours est lisible, ajouter un piège.
- **V2** (`outils/causalite.py`, branche corr/pieces) : la liste blanche refuse `hab_jour` et `hab_fin`, donc tout marché du laboratoire. À la réunion
  des branches, les ajouter en même temps que la correction V1, pas seulement les autoriser.
- **V8** (`rapports/etape1/horaire_habituel.json`) : `reglage_en_vigueur` est périmé ; `reglage_choisi` est bien celui de la configuration.
  Relancer `labo/mesures/horaire_habituel.py` avant le gel (28 minutes la dernière fois, trop long pour le verrou partagé).
- N104, à noter, prudent : après des pannes, des ordres tenables sont refusés plus d'une semaine (US500, 19 mars 2020 : 520 admis pour 1 298
  tenables) ; après le changement d'heure de Sydney, 27 à 30 décisions par jour sont piégées pendant deux jours (AUS200, octobre 2024).

### Décisions à noter en plus
- Le calibrage compare aussi chaque indice à l'écart déjà mesuré du moteur sain, au plus +0,01 spread au-dessus.
- Le spread n'est pas élargi avant un arrêt imprévu : la source ne l'élargit pas, et le faire annoncerait l'arrêt au robot. Cette phrase remplace la
  dernière des décisions listées plus haut, pour ce qui concerne les pannes.
