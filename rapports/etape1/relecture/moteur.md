# Relecture critique « moteur » : moteur de simulation, coûts, temps et données

Relecteur : sous-agent au contexte vierge (nom « moteur »), le 2026-12-18.
Je n'ai rien modifié dans le dépôt ; ce fichier est le seul que j'ai écrit.

Mes essais sont dans `/tmp/claude-0/s/414212951476/scratchpad/relecture_moteur/` (noté `$S` plus bas).
Ils se lancent avec `$S/run.sh $S/<script>.py [arguments]` : un seul cœur, caches numba et Python rangés hors du dépôt.
Les scripts `t3_*`, `t10_*` et `t13_*` importent un module commun et se lancent ainsi :
`cd $S && ./run.sh -c "import sys; sys.path.insert(0,'$S'); sys.argv=['x','USTEC','2022-03']; exec(open('$S/<script>.py').read())"`.
Données réelles : zone de recherche seulement (avant le 2025-12-01). Je n'ai lu ni la zone de contrôle ni les données scellées.

## 1. Résumé

| Gravité | Nombre | En une phrase |
|---|---|---|
| BLOQUANT | 2 | M01 : le juge rejette aujourd'hui toute liste honnête à stop serré, et la suite de pièges ne tourne plus sur le code actuel. M02 : le test de causalité déclare « causal » un tricheur complet dès que sa sortie est un tableau pandas ou une liste. |
| IMPORTANT | 7 | Détection du futur trop faible (M03, M04). Deux règles d'exécution trop favorables sur les données clairsemées (M05, M06) et un critère de calibrage qui les laisse passer (M07). Fin de séance officielle placée après l'arrêt réel de la source (M08). Zone de contrôle lisible sans trace (M09). |
| MINEUR | 10 | M10 à M19. |

Le cœur du moteur est sain : ordre des événements, prix d'achat et de vente, spread payé en entier, stop avant objectif, sauts de prix, fonctions de temps. Les défauts sont aux bords (cas rares) et dans les juges qui entourent le moteur.

## 2. Périmètre lu (en entier)

| Fichier | Lignes | Fichier | Lignes |
|---|---|---|---|
| docs/REGLES.md | 149 | labo/donnees/acces.py | 120 |
| docs/fiches/etape_01.md | 15 | labo/donnees/convertir.py | 195 |
| docs/DECISIONS.md (D001 à D029) | 33 | labo/donnees/exness.py | 189 |
| labo/moteur.py | 424 | labo/config/couts.json | 138 |
| labo/moteur_ticks.py | 163 | labo/config/moteur.json | 8 |
| labo/etiquettes.py | 214 | outils/verif_moteur.py | 137 |
| labo/marche.py | 53 | outils/calibrer_moteur.py | 75 |
| labo/couts.py | 60 | outils/causalite.py | 121 |
| labo/calendrier.py | 136 | rapports/etape1/calibrage_moteur.json | 664 |
| labo/barres.py | 77 | outils/tests_pieges.py | 640 |
| outils/temps.py | 118 | les 39 rapports verif_moteur_*.json | - |

Lus aussi pour comprendre : outils/interdits.py, outils/score.py, outils/scelle.py, outils/temoin.py, labo/config/decoupage.json, labo/horaires.py.

Fichiers du périmètre modifiés pendant ma relecture (à 20:52 UTC) : labo/donnees/acces.py, outils/verif_moteur.py, outils/calibrer_moteur.py, rapports/etape1/calibrage_moteur.json. Je les ai relus dans leur état final ; les numéros de ligne ci-dessous sont ceux de 21:25 UTC (début des empreintes SHA-256 : moteur.py 885de0a2, causalite.py 0728d9a4, verif_moteur.py 1db90a1a, calibrer_moteur.py 3d9812de, acces.py 6bb44105, etiquettes.py f1965ab9, calendrier.py 1390d316).

## 3. Ce que j'ai vérifié et trouvé correct

1. **Fonctions de temps (outils/temps.py).** 200 340 instants (200 000 au hasard de 2015 à 2031, 340 à deux secondes près de chaque changement d'heure américain et européen) comparés à `zoneinfo` : 0 erreur pour `decalage_ny`, `heure_ete_ue`, `secondes_ny`, `jour_semaine_ny`, `jour_de_seance`, `debut_journee`, `fin_journee`. Pâques de 1990 à 2100 : 0 erreur contre un calcul indépendant. Commande : `$S/run.sh $S/t1_temps.py`.
2. **Calendrier américain (labo/calendrier.py).** `fin_de_seance_us` : 0 erreur sur 60 000 instants (dont 1 933 en jour férié ou demi-séance) par rapport à sa table. Table 2019-2027 relue jour par jour (Juneteenth seulement à partir de 2022, pas de férié le 31/12/2021). Contre les données : 52 des 57 journées écourtées prévues s'arrêtent bien à l'heure prévue, à 2 minutes près (`t1b_calendrier_donnees.py`, USTEC 2019-08 à 2025-11).
3. **Heure des données.** Les arrêts quotidiens de la source tombent toute l'année sur des heures rondes de New York (reprise médiane 18:00 ou 18:30 NY selon l'année, `t1c_horaire_source.py`) : les ticks sont bien en UTC, sans erreur d'heure d'été.
4. **Coûts des deux côtés.** Achat à l'ask, vente au bid, à l'entrée comme à la sortie (moteur.py l.78-96, l.129-148, l.150-212) ; marché immobile : perte = exactement le spread (piège C5 du projet). Stop et objectif d'un achat surveillés sur le bid, d'une vente sur l'ask. Le spread de la source (`spread_source`) n'entre dans aucun calcul du moteur : pas de confusion avec le spread du courtier visé (D006 respectée). Facteur horaire : 0 écart sur 20 000 instants contre `zoneinfo` pour les séances US, Europe, Japon, Hong Kong (`t7_couts.py`).
5. **Ordre des événements.** Objectif seulement s'il est dépassé (inégalité stricte), payé au niveau, jamais mieux ; stop d'abord dans la même seconde ; stop sur un saut exécuté à la première cotation (mes essais A2 et B1 : sortie à 29,5 pour un stop à 50,5 ; sortie au prix de reprise après un arrêt de 2 h 28) ; sortie au temps décidée à la première cotation après l'échéance, exécutée à la cotation suivante.
6. **Pas de lecture du futur dans le moteur.** La décision utilise l'ouverture de la première seconde cotée à partir de `t_dec` (l.54-65) ; l'entrée se fait à la seconde suivante. Le glissement `g[i]` ne dépend d'aucune seconde après `i` (`t8_echelle_gliss.py`).
7. **Plus haut et plus bas du prix milieu.** (plus haut bid + plus haut ask)/2 dépasse le vrai plus haut du milieu dans 0,0 à 0,1 % des secondes à plusieurs ticks, de 0,08 point au plus, jamais dans l'autre sens (`t3_faux_objectifs.py`, USTEC 2022-03 et 2025-10) : négligeable.
8. **Stops sur un saut.** Même dépassement moyen dans le moteur rapide et dans le moteur au tick (0,4357 contre 0,4338 point, USTEC 2022-03).
9. **Constante 0,5826.** Retrouvée par simulation pour une marche au hasard à pas gaussiens : 0,5832 / 0,5831 / 0,5818 (`t4_depassement.py`). Elle n'est juste que dans ce cas (voir M05).
10. **Les chiffres du projet se reproduisent.** Mes essais redonnent au chiffre près USTEC 2022-03 : +0,0359 ± 0,0133 ; USTEC 2025-10 : -0,0259 ± 0,0099 ; US30 2022-03 : +0,0473 spread.
11. **Cas limites.** Aucun ordre, marché vide, marché d'une seule seconde, décision après la fin ou avant le début, ordres non triés, échelle et glissement sur tableaux vides : pas de plantage, pas de trade inventé (`t2_moteur_synth.py`, partie E). Stop absent (NaN ou infini) et sens différent de +1/-1 : le moteur calcule, le juge répond REJET.
12. **Règle « fermé aussitôt ».** Même formule dans le moteur (l.104-117) et dans l'échelle (etiquettes.py l.203-209), vérifiée à la main pour l'achat et la vente.
13. **Moteur au tick (référence).** Relu ligne à ligne : entrée à la cotation en vigueur après le délai, stop au prix du tick qui le touche, objectif au niveau, stop et objectif actifs pendant le délai de sortie. Pas d'essai contre MT5 de ma part.
14. **Données scellées.** Une lecture de la zone de recherche n'écrit rien dans le registre. Les refus pour les dates à partir du 2026-06-01 sont couverts par les pièges E1 et E2 du projet (je ne les ai pas relancés).

Relus sans essai dédié : labo/barres.py, labo/donnees/convertir.py, labo/donnees/exness.py (rien trouvé à la lecture).

## 4. Remarques

### M01 — BLOQUANT — une liste honnête à stop serré est rejetée par le juge ; la suite de pièges ne tourne plus

- **Où.** labo/moteur.py l.104-117 (ordre « fermé aussitôt », code 7) et l.399-400 (`vers_table` écrit `sl_initial = prix de référence - sens × stop`) ; effet dans outils/interdits.py l.62-64 ; outils/tests_pieges.py l.362 et l.385 ; rapports/etape1/pieges.json.
- **Ce qui ne va pas.** Quand le prix saute au-delà du stop entre la décision et l'exécution, le moteur ferme l'ordre aussitôt. Dans la table, le stop écrit se retrouve alors du mauvais côté du prix d'entrée, et le juge rejette TOUTE la liste (« stop du mauvais côté »). Sur un mois de vraies données, il suffit d'un seul ordre de ce genre : toute stratégie de scalping à stop de 2 à 8 spreads (et parfois 12) est rejetée, même honnête. Conséquence : la suite de pièges elle-même échoue sur le code actuel (D1 raté, D3 plante), et le fichier pieges.json (60/60, écrit à 16:54:32) date d'AVANT le dernier changement de moteur.py et tests_pieges.py (16:57:19) : il décrit encore l'ancien piège C7 « ordre refusé ».
- **Preuve 1 (synthétique, 10 lignes).** Achat, stop à 3 points, le prix tombe de 5 points pendant la seconde d'attente : `ferme_aussitot 95.5 94.5 ["stop du mauvais côté du prix d'entrée sur 1 ordres", "stop repoussé (éloigné après l'entrée) sur 1 ordres"]` (`$S/run.sh $S/t6_immediat_rejet.py USTEC 2024-03-01 2024-04-01`, première partie).
- **Preuve 2 (vraies données, ordres au hasard, une position à la fois, sortie au temps 300 s).** Même commande :

  | Stop (spreads) | USTEC 2024-03 : fermés aussitôt / mauvais côté / verdict | USTEC 2022-03 : fermés aussitôt / mauvais côté / verdict |
  |---|---|---|
  | 2 | 177 / 48 / REJET | 454 / 161 / REJET |
  | 3 | 37 / 14 / REJET | 143 / 65 / REJET |
  | 5 | 7 / 4 / REJET | 24 / 11 / REJET |
  | 8 | 1 / 1 / REJET | 5 / 3 / REJET |
  | 12 | 1 / 1 / REJET | 0 / 0 / OK |
  | 20 et 40 | 0 / 0 / OK | 0 / 0 / OK |

- **Preuve 3 (la suite de pièges du projet, lancée telle quelle sans écrire son rapport).** `$S/run.sh $S/t9b_piege_d_reel.py` appelle `tests_pieges.pieges_hasard_et_futur()` :
  `[RATÉ] D1 des trades au hasard sont rejetés — objectif 8×spread stop 8×spread : REJET, score None ... | objectif 20×spread stop 6×spread : REJET, score None` puis
  `TypeError: '>' not supported between instances of 'NoneType' and 'int'` à la ligne 385 (piège D3). La stratégie honnête du piège D4 est elle aussi rejetée : `gen_momentum (honnete, D4) ordres 7688 | fermes aussitot 22 | verdict REJET ... sur 9 ordres` (`t9_piege_d3.py`).
- **Correction proposée.** (1) Dans `vers_table`, pour un ordre fermé aussitôt, écrire `sl_initial = sl_final = prix_sortie` : la position a été fermée à ce prix au même instant, la perte vaut le spread. Essai en mémoire (`t15_correction_table.py`) : le juge rend alors un score au lieu d'un rejet (stops 2, 3, 5, 8 spreads : -139,7 / -131,6 / -120,7 / -109,2 pb/j), les pertes de ces ordres restant comptées. Autre choix possible : dans interdits.py, ne pas tester le côté du stop pour les lignes « ferme_aussitot » dont l'entrée et la sortie ont le même instant. (2) Dans interdits.py l.66, la tolérance `dist0 * (1 + 1e-9)` a le mauvais signe quand la distance est négative : d'où le faux message « stop repoussé ». (3) Relancer `python outils/tests_pieges.py` sur le code final et régénérer pieges.json AVANT le gel ; rendre D3 robuste à un verdict REJET. (4) Ajouter le piège P1 (section 5).

### M02 — BLOQUANT — le test de causalité ne compare pas les sorties qui ne sont pas des tableaux numpy

- **Où.** outils/causalite.py l.65-73 (`_lignes_avant` ne garde que `isinstance(v, np.ndarray)`).
- **Ce qui ne va pas.** Si le générateur renvoie un tableau pandas, des Series ou des listes, seule la colonne du temps est comparée. Un tricheur complet est alors déclaré « causal ». Or le moteur accepte ces sorties sans broncher (3 744 ordres exécutés), et la porte de l'étape 4 exige seulement `causal is True` (outils/porte.py l.113-114).
- **Preuve.** Avec l'oracle du projet (`tests_pieges.gen_oracle`), USTEC 2024-03 :
  `oracle en tableaux numpy : causal = False` ; `meme oracle en DataFrame : causal = True` ; `meme oracle, sens en liste : causal = True`.
  Score apparent du même tricheur dans le juge officiel (`$S/run.sh $S/t5b_score_triche.py`) : `honnete : causal = True | score -122.3 pb/j` ; `oracle complet, renvoye en DataFrame : causal = True | score +49.8 pb/j, taux de reussite 0.579, 3744 trades`.
- **Correction proposée.** Dans `_lignes_avant`, convertir chaque colonne avec `np.asarray` (accepter dict, DataFrame, listes) et lever une erreur si une colonne ne peut pas être comparée ou n'a pas la longueur du temps. Refuser de conclure « causal » si aucune colonne autre que le temps n'a été comparée. Écrire dans le rapport la liste des colonnes comparées. Ajouter le piège P2.

### M03 — IMPORTANT — des colonnes du marché ne sont jamais modifiées par le test de causalité

- **Où.** outils/causalite.py l.23-24 et l.27-62 (`perturber_apres` modifie mo, mh, ml, mc, n, demi, spread_source ; ni `sec` ni `gliss`).
- **Ce qui ne va pas.** Un générateur qui lit le futur par `marche["gliss"]` (calculé avec les prix futurs) ou par `marche["sec"]` (quelles secondes seront cotées) n'est pas vu. Exemple d'erreur honnête possible : utiliser `ns` (nombre de secondes actives) de la bougie qu'on est en train d'ouvrir.
- **Preuve.** `$S/run.sh $S/t5_causalite.py`, partie B : `decision selon marche['gliss'] 5 minutes PLUS TARD : causal = True (0 ecart sur 8 coupes)` ; `decision selon le nombre de secondes cotees des 5 minutes SUIVANTES : causal = True (0 ecart sur 8 coupes)`.
- **Correction proposée.** Après la perturbation, recalculer `gliss` à partir des prix et des ticks modifiés (avec `moteur.glissement_stop`). Modifier aussi `sec` après la coupe (par exemple retirer au hasard 30 % des secondes qui suivent, dans toutes les colonnes). Refuser tout marché qui contient une colonne-tableau inconnue du test. Ajouter le piège P3.

### M04 — IMPORTANT — le test de causalité a trop peu de coupes pour voir une triche partielle

- **Où.** outils/causalite.py l.96-103 (8 coupes : 5 instants de décision pris entre 25 % et 97 % des décisions, 3 secondes au hasard ; un seul saut, d'un seul signe, par coupe ; graine fixe).
- **Ce qui ne va pas.** Une coupe ne teste que les lignes datées juste avant elle. Une triche sur le signe n'est vue que si le saut tiré va dans le sens contraire (une chance sur deux). Même l'oracle complet n'est attrapé que par 2 coupes sur 8 (3 sur 8 dans pieges.json) : par le calcul, il a environ 1 chance sur 32 de passer. Une triche sur une partie des décisions passe le plus souvent ; une triche limitée au premier quart du temps passe toujours.
- **Preuve.** `$S/run.sh $S/t5_causalite.py` (parties C, D, E) et `t5b_score_triche.py`, USTEC 2024-03, sens honnête sauf 1 décision sur K où l'on prend le sens de la minute en cours :

  | Triche | Variantes déclarées « causales » | Gain de score apparent |
  |---|---|---|
  | 1 décision sur 5 | 3 sur 5 | +39,5 pb/j (de -122,3 à -82,8) |
  | 1 décision sur 10 | 8 sur 10 | +15,4 pb/j |
  | 1 décision sur 20 | 18 sur 20 | +7,2 pb/j |
  | oracle sur le premier cinquième des décisions | passe (0 écart) | - |
  | sens lu dans une table préparée avec les vraies clôtures | passe (0 écart) | - |

- **Correction proposée.** Au moins 50 coupes sur des instants de décision, de 2 % à 99,5 % des décisions ; deux essais par coupe avec les deux signes de saut ; en plus, quelques essais par troncature (le marché coupé juste après l'ouverture de la seconde de décision). Graine dérivée de la sortie du générateur. La table préparée (modèle entraîné sur toute la période, cache, fichier) ne peut pas être vue par ce test : l'écrire dans son en-tête et confier ce risque au protocole de marche en avant. Ajouter le piège P4.

### M05 — IMPORTANT — stop touché à l'intérieur d'une seconde : prix trop favorable sur les données clairsemées

- **Où.** labo/moteur.py l.166-170 (achat) et l.198-202 (vente) ; labo/config/moteur.json (`k_gliss` = 0,5826) ; D014.
- **Ce qui ne va pas.** Le moteur exécute le stop à « niveau - glissement estimé », borné par l'extrême de la seconde. Sur les mois à environ 1,3 tick par seconde (2019 à 2024), ce glissement est trop petit. Dans une seconde à 2 ticks, le vrai prix est connu : c'est l'extrême de la seconde (le 2e tick est celui qui touche le stop). Le moteur a donc l'information exacte et ne s'en sert pas ; il ne peut qu'être égal ou plus favorable. La constante 0,5826 n'est juste que pour des pas gaussiens : par simulation elle vaut 1,20 pour des pas à queues épaisses (Student 3) et 1,30 quand 80 % des ticks ne bougent pas (`t4_depassement.py`).
- **Preuve (stops touchés dans la seconde, en points ; `t3_stops.py`).**

  | Mois | Modèle du moteur | Vrai prix au tick | Pire de la seconde | Écart par stop | Secondes à 2 ticks : modèle / vrai / pire |
  |---|---|---|---|---|---|
  | USTEC 2022-03 (1,24 tick/s) | 0,4096 | 0,6627 | 1,0248 | +0,316 spread | 0,3426 / 0,5627 / 0,5627 |
  | US30 2022-03 | 0,7696 | 1,3462 | 1,9264 | +0,331 spread | 0,6587 / 1,1067 / 1,1067 |
  | DE30 2022-03 | 0,6777 | 0,9923 | 1,3578 | +0,244 spread | 0,6089 / 0,9305 / 0,9305 |
  | US500 2024-08 | 0,1296 | 0,1945 | 0,3419 | +0,203 spread | 0,1115 / 0,1655 / 0,1659 |
  | USTEC 2025-10 (8 ticks/s) | 0,1606 | 0,1423 | 0,6903 | -0,023 spread (prudent) | 0,0914 / 0,1056 / 0,1056 |

  Un tiers des stops sont de ce type (1 784 sur 5 381, USTEC 2022-03). Dans les 39 rapports du projet, le dépassement moyen du stop du moteur rapide est plus petit que celui du moteur au tick 38 fois sur 39 (rapport moyen 0,891, minimum 0,598 ; `t16_rapports_verif.py`).
- **Correction proposée et essayée.** Règle exacte, sans aucun réglage : si la seconde du stop contient 2 ticks, exécuter à l'extrême de la seconde. Essai sur une copie en mémoire du moteur, mêmes ordres que verif_moteur.py (`t10_variante_stop.py`), écart moteur rapide - tick en spreads :

  | Mois | Règle actuelle | Seconde à 2 ticks à l'extrême | Toujours l'extrême |
  |---|---|---|---|
  | USTEC 2022-03 | +0,0359 ± 0,0133 | +0,0129 | -0,0782 |
  | US30 2022-03 | +0,0473 ± 0,0114 | +0,0274 | -0,0492 |
  | DE30 2022-03 | +0,0368 ± 0,0121 | +0,0147 | -0,0356 |
  | US500 2024-08 | +0,0322 ± 0,0095 | +0,0216 | -0,0516 |
  | USTEC 2025-10 | -0,0259 ± 0,0099 | -0,0264 | -0,2624 |

  Ce n'est pas un « ajustement du juge » (refusé par D027) : c'est l'emploi d'un prix connu. Ajouter aussi au calibrage un contrôle à un seul côté : dépassement du stop du moteur rapide ≥ celui du moteur au tick, à la tolérance près. Piège P5.

### M06 — IMPORTANT — « fermé aussitôt = moins le spread » efface une partie des pertes sur les données clairsemées

- **Où.** labo/moteur.py l.101-117 ; D015 (« ni gain gratuit ni perte effacée »).
- **Ce qui ne va pas.** Le commentaire du code dit qu'avec un vrai délai l'issue vaut « en moyenne moins le spread ». Mesuré contre le moteur au tick à 250 ms, ces ordres perdent en réalité 1,76 spread en moyenne sur un mois clairsemé : le plus souvent l'ordre réel est entré avant le saut et a pris tout le stop. Le moteur rapide est donc trop favorable de 0,7 spread par ordre concerné (4 % des ordres du banc, jusqu'à 19 % avec un stop de 2 spreads). Sur un mois dense la règle est juste.
- **Preuve (`t3_biais.py`, lignes « S1=ferme_aussitot », sommes en spreads).** USTEC 2022-03 : -107,0 (107 refusés au tick) - 212,7 (74 objectifs au tick) + 711,2 (336 stops au tick) = +391,5 sur 517 ordres, soit +0,76 par ordre. US30 2022-03 : +232,0 sur 324 ordres, soit +0,72. USTEC 2025-10 : -22,9 sur 357 ordres, soit -0,06.
- **Correction proposée.** Quand la seconde de décision ne contient qu'un seul tick, exécuter l'ordre à la cotation de décision : c'est la cotation en vigueur 250 ms plus tard, et le saut qui suit devient un vrai « stop sur saut ». Essai en mémoire (`t13_variante_entree.py`, variante C) : les ordres fermés aussitôt passent de 517 à 368 (USTEC 2022-03), de 403 à 244 (DE30 2022-03) ; la part des ordres au résultat identique au centième près avec le moteur au tick passe de 4-19 % à 57-64 % sur les quatre mois clairsemés ; rien ne change sur le mois dense. L'écart moyen reste du même ordre (+0,010 à +0,025) : cette variante améliore la fidélité ordre par ordre, pas la moyenne. À défaut, faire écrire par verif_moteur.py l'écart sur les seuls ordres fermés aussitôt, le juger à un seul côté, et corriger le texte de D015.

### M07 — IMPORTANT — le critère de calibrage laisse passer un biais toujours du même signe

- **Où.** outils/calibrer_moteur.py l.46-47 ; outils/verif_moteur.py l.77 et l.85-91 ; D027.
- **Ce qui ne va pas.** Le critère est à deux côtés (|écart| ≤ 0,05 spread), mois par mois. Or l'écart est positif (moteur rapide plus favorable) dans 38 rapports sur 39. Les mesures les plus parlantes (stops serrés, délai de 1000 ms, dépassement du stop) sont écrites mais pas jugées. Les ordres tirés mélangent tous les profils, ce qui cache des biais opposés. Enfin la parade annoncée par D027 (« les champions sont rejoués avec le moteur exact au tick ») n'est portée par aucun script : `moteur_ticks` n'est appelé que par verif_moteur.py et verif_mt5.py, et outils/porte.py ne vérifie que le calibrage de l'étape 1 (l.246-248).
- **Preuve.** `$S/run.sh $S/t16_rapports_verif.py` (lecture des 39 rapports du projet) : `executes par les deux : ecart > 0 dans 38/39 rapports ; moyenne simple +0.0130 ; moyenne ponderee +0.0072 ± 0.0007 (z = 9.8)` ; `par ordre envoye : ecart > 0 dans 36/39` ; `rapports a plus de +2 erreurs types : 19 ; a moins de -2 : 1` ; `stops serres au-dela de 0,05 : US500 2024-08 +0.055, USTEC 2022-03 +0.0561, USTEC 2025-10 -0.0552` ; `delai 1000 ms au-dela de 0,05 : US30 2022-03 +0.0538, USTEC 2022-03 +0.0517` ; et pourtant `ok = True` pour les 13 indices.
  Par profil, USTEC 2022-03, par ordre envoyé (`t3_profils.py`) : objectif 2 / stop 2 : -0,035 ± 0,011 ; objectif 2 / stop 5 : +0,050 ± 0,012 ; objectif 2 / stop 12 : +0,050 ± 0,013 ; moitié calme, objectif 3 / stop 3 : +0,052 ± 0,007 ; minutes les plus agitées, objectif 2 / stop 12 : +0,148 ± 0,047 ; minutes les plus agitées, objectif 2 / stop 2 : -0,156 ± 0,036.
- **Correction proposée.** Juger à un seul côté (écart ≤ +tolérance, sans limite basse sévère : un moteur prudent ne gêne pas) ; ajouter un test d'ensemble sur tous les rapports (moyenne pondérée proche de zéro ou négative) ; juger aussi quelques profils fixes (stop serré, stop large, minutes calmes, minutes agitées) ; écrire le script qui rejoue le champion au tick et faire lire son résultat par la porte.

### M08 — IMPORTANT — la « fin de séance » officielle tombe après l'arrêt réel des cotations de la source

- **Où.** labo/calendrier.py l.127-136 (`fin_de_seance_us` : 17:00 à New York) ; même effet avec labo/horaires.py (fenêtre Fusion jusqu'à 16:59 NY).
- **Ce qui ne va pas.** La source cesse de coter USTEC vers 15:59 à New York (reprise à 18:00 ou 18:30) tous les jours en 2021 et 2022, plus d'un jour sur deux en 2020 et 2023, et les vendredis en 2024-2025 : 862 journées ordinaires sur environ 1 575 (2019 : 3 ; 2020 : 151 ; 2021 : 250 ; 2022 : 250 ; 2023 : 138 ; 2024 : 50 ; 2025 : 20). Une stratégie qui respecte la limite officielle (fin de séance - 10 minutes) garde donc ses positions à travers l'arrêt, parfois tout le week-end. Le moteur compte bien le vrai prix de reprise et le juge rejette la liste : rien d'optimiste, mais une stratégie honnête est rejetée, et rien dans le laboratoire ne lui dit où est la vraie fin. Le facteur « bord » du spread (×3) est lui aussi placé autour de 17:00, pas autour de l'arrêt réel.
- **Preuve.** `$S/run.sh $S/t11_fin_seance_reelle.py USTEC <début> <fin>` : un ordre par jour à 15:45 NY, durée 30 minutes, limite 16:50.
  `2021-03 : ordres sortis dans la journee de seance SUIVANTE : 19 sur 20 ; duree reelle mediane 165 minutes (30 demandees) ; verdict REJET ["perte laissée ouverte : 19 positions gardées d'une séance à l'autre"]` ;
  `2022-03 : 22 sur 22 ; pire -129.7 pt ; REJET` ; `2024-03 : 4 sur 20 (les vendredis) ; duree reelle mediane 3015 minutes ; REJET`.
  Tableau par année : `$S/run.sh $S/t1c_horaire_source.py` (part des journées dont la dernière cotation est avant 16:05 NY : 2019 3 %, 2020 60 %, 2021 100 %, 2022 100 %, 2023 56 %, 2024 20 %, 2025 9 %).
- **Correction proposée.** Ajouter une fonction officielle « fin de cotation de la source » (table figée par indice, par période et par jour de la semaine, mesurée sur la zone de recherche), ou plus simplement fixer la limite du laboratoire à 15:55 NY pour les indices américains. Faire de même pour les autres indices. Piège P9.

### M09 — IMPORTANT — la zone de contrôle se lit sans refus et sans trace

- **Où.** labo/donnees/acces.py l.49 ; outils/scelle.py l.82-94.
- **Ce qui ne va pas.** decoupage.json et D008 disent que chaque regard sur la zone de contrôle (2025-12-01 au 2026-05-31) est compté. En réalité le gardien n'agit que pour la zone scellée ; le comptage dépend du bon vouloir de l'appelant (`noter_regard_controle`, appelé seulement par stabilite.py et labo/banc/jeu.py). Une boucle peut donc régler une stratégie sur la zone de contrôle avec `marche.charger(...)` sans que le compteur d'essais le sache, puis passer le contrôle de stabilité de la porte.
- **Preuve (aucune donnée lue : appel du gardien avec des dates).** `$S/run.sh $S/t14_controle.py` : `scelle.verifier(2026-01-01, 2026-02-01) renvoie None (aucun refus)` ; `registre inchange : True | regards sur la zone de controle enregistres : 0`.
- **Correction proposée.** Dans `acces.charger_s1` (et `lire_ticks`), si la période touche la zone de contrôle : exiger un paramètre explicite (étape + motif) et inscrire le regard dans le registre, sinon refuser. Piège P11.

### M10 — MINEUR — sortie au temps non plafonnée à l'objectif

- **Où.** labo/moteur.py l.129-148 (prix de sortie au temps, sans comparaison avec l'objectif).
- **Ce qui ne va pas.** Si la cotation qui exécute la sortie au temps est au-delà de l'objectif, le moteur encaisse plus que l'objectif. Le moteur au tick et l'échelle (etiquettes.py l.199-202) plafonnent à l'objectif.
- **Preuve.** `t2_moteur_synth.py`, A1 : `etat=temps ... sortie=129.5 pnl=+29.0000 (objectif = +5.0)` ; moteur au tick : `etat 1 pnl 5.0` ; échelle : 5,0. Sur vraies données l'effet est très petit (`t3_temps_objectif.py`, USTEC 2022-03 : 77 sorties sur 8 550, biais +0,0020 spread par ordre pour objectif 1,5 / stop 40 / 60 s).
- **Correction proposée.** Plafonner la sortie au temps au niveau de l'objectif (une ligne de chaque côté). Piège P6.

### M11 — MINEUR — objectif ou stop touché exactement : l'arrondi des nombres décide une fois sur cinq

- **Où.** labo/moteur.py l.154, 160, 166, 175, 186, 192, 198, 207 (comparaisons entre nombres à virgule) ; mêmes comparaisons dans etiquettes.py l.116-133.
- **Ce qui ne va pas.** Les prix sont des multiples de 0,005 mais sont comparés après additions en virgule flottante. Un objectif touché exactement (jamais dépassé) est compté gagné une fois sur cinq ; un stop touché exactement n'est pas déclenché une fois sur cinq. Les deux erreurs vont dans le sens favorable.
- **Preuve.** `t2_moteur_synth.py`, C1 : `sur 2000 objectifs touches exactement : 400 comptes comme gagnes` (exemple : milieu 11438,285, spread 0,8, multiple 23, plus haut 11457,485). `t12_stop_touche.py` : `sur 2000 stops touches exactement : 1594 declenches, 406 NON declenches`. Sur vraies données : 20 objectifs sur 4 222 (USTEC 2022-03), 0 sur le mois dense.
- **Correction proposée.** Comparer en centièmes entiers, ou avec une marge de 1e-9 du côté prudent (objectif : `b_h > niv_tp + 1e-9` ; stop : `b_l <= niv_sl + 1e-9`), dans le moteur, l'échelle et le moteur au tick. Piège P10.

### M12 — MINEUR — valeurs par défaut silencieuses et favorables

- **Où.** labo/moteur.py l.264-265 et l.282-284 (marché sans `gliss` : glissement 0), l.291 (pas de `t_limite` : aucune fin de séance) ; labo/marche.py l.30-33 (`dist_min` jamais transmis ; `gliss_marche` vaut 0 partout).
- **Ce qui ne va pas.** Un marché construit sans `marche.habiller` est accepté et les stops touchés dans la seconde sont payés exactement au niveau. Rien ne vérifie que le modèle de coûts complet a été appliqué.
- **Preuve.** `t2_moteur_synth.py`, G2 : `etat=stop ... sortie=95.5 (stop execute EXACTEMENT au niveau 95.5 alors que le bid est descendu a 89.5)`.
- **Correction proposée.** Lever une erreur si `gliss` ou `demi` manque ; rendre `t_limite` obligatoire (ou le remplir avec la fin de cotation) ; décider si la distance minimale du courtier doit être branchée dans `parametres_moteur()`. Piège P7.

### M13 — MINEUR — portefeuille : une position qui se ferme plus tard dans la même seconde est comptée comme déjà fermée

- **Où.** labo/moteur.py l.331 (`if t_s[a] <= td`).
- **Ce qui ne va pas.** La décision se prend au premier tick de la seconde ; une position fermée par un tick suivant de cette même seconde est encore ouverte à ce moment. Avec `max_positions=1`, le moteur accepte pourtant le nouvel ordre : il sait une fraction de seconde à l'avance que la place va se libérer.
- **Preuve.** `t2_moteur_synth.py`, F : `etats : ['stop', 'ferme_aussitot'] t_sortie-T0 : [60, 61] t_dec-T0 : [0, 60]` puis `portefeuille max_positions=1 -> pris : [True, True]`.
- **Correction proposée.** Remplacer `<=` par `<`. Piège P8.

### M14 — MINEUR — l'échelle d'étiquettes est plus favorable que le moteur quand la cotation s'arrête juste après la décision

- **Où.** labo/etiquettes.py l.97, l.124 et l.136 (tests `j > j_debut`).
- **Ce qui ne va pas.** Quand aucune cotation n'arrive dans les 3 secondes, l'entrée se fait à la clôture de la seconde de décision. Le moteur teste alors le saut à la reprise ; l'échelle, non : elle compte le stop au niveau.
- **Preuve.** `$S/run.sh $S/t8_echelle_gliss.py` : `moteur : issue stop_gap resultat -21.00 points` ; `echelle : code 2 resultat -5.00 points -> ecart echelle - moteur = +16.00 points` (silence de 10 s ou de 10 minutes, reprise 20 points plus bas).
- **Correction proposée.** Garder dans l'échelle le même drapeau que le moteur (entrée « sur la même ligne ») et tester le saut et le trou dès la première seconde surveillée dans ce cas. Piège P12. Les scores officiels viennent du moteur : seules les étiquettes d'apprentissage sont touchées.

### M15 — MINEUR — le filtre « loin d'un trou » de la vérification ne fait pas ce que dit son commentaire

- **Où.** outils/verif_moteur.py l.53-57.
- **Ce qui ne va pas.** `trous` contient l'instant de REPRISE de chaque trou, pas son début. Pour un arrêt de plus de 7 500 s (2 h 05), aucune décision n'est écartée avant l'arrêt. Démonstration : arrêt de 9 000 s commençant à t = 20 000 ; reprise à 29 000 ; la condition `prochain - minute > 7500` garde toutes les minutes avant 21 500, donc jusqu'à la dernière minute cotée (19 980, soit 20 s avant l'arrêt). De plus, les cas « vérifiés à part (--avec-trous) » n'ont aucun rapport dans rapports/etape1.
- **Preuve complémentaire.** Avec les trous, USTEC 2025-10 : écart -0,0034 ± 0,0105 spread (`t3_biais.py ... trous`) : pas de biais caché ici, mais ce n'est écrit nulle part.
- **Correction proposée.** Calculer la distance au DÉBUT du prochain trou, ou supprimer le filtre ; lancer et ranger les rapports `--avec-trous`.

### M16 — MINEUR — jours spéciaux absents du calendrier

- **Où.** labo/calendrier.py l.50-70 et l.73-87.
- **Ce qui ne va pas.** Cinq des 57 journées écourtées prévues ne tombent pas à l'heure prévue, et quatre arrêts ne sont pas prévus.
- **Preuve (`t1b_calendrier_donnees.py`, dernière cotation réelle à New York).** Vendredi saint 2021-04-02 et 2023-04-07 : prévu 13:00, réel 09:15. 2019-11-29 et 2020-12-24 : prévu 13:15, réel 13:00. 2019-09-02 : prévu 13:00, réel 12:57. Non prévus : 2019-12-31 (13:59), 2021-12-31 (14:58), 2025-01-09 (09:29, deuil national), 2021-03-02 (08:20, panne de la source).
- **Correction proposée.** Ajouter le Vendredi saint (arrêt 09:15 quand il y a cotation) et une liste d'exceptions datées ; ou s'appuyer sur la table de fin de cotation proposée en M08.

### M17 — MINEUR — modèle de coûts : séance australienne sans heure d'été, spread fixe quand le marché s'agite

- **Où.** labo/config/couts.json (séance « AU » : 00:00-06:00 UTC toute l'année) ; labo/couts.py l.43-55.
- **Ce qui ne va pas.** (1) Pour AUS200, pendant l'heure d'été australienne la séance au comptant de Sydney est 23:00-05:00 UTC : une heure est comptée au tarif de séance au lieu du tarif hors séance. (2) Le spread du modèle ne dépend que de l'heure. Dans la source, il s'élargit quand le marché bouge.
- **Preuve.** `$S/run.sh $S/t7_couts.py USTEC 2024-03-01 2024-04-01` : `AUS200 ecarts : 816 / 20000 (dont modele MOINS cher que l'attendu : 419)`. Spread de la source dans la séance principale, par agitation de la minute : 1 % le plus agité ×1,10 (2024-03) et ×1,26 (2022-03) ; 0,1 % le plus agité ×1,24 et ×1,39 ; modèle : ×1,00. À l'inverse le profil horaire du modèle (×1,5 hors séance, ×3 aux bords) est plus sévère que celui de la source (×1,02 et ×1,09).
- **Correction proposée.** Donner un fuseau « Sydney » à la séance AU. Pour l'élargissement : non prouvé pour le compte visé (seule la mesure sur le compte le dira) ; en attendant, le scénario « dur » (×1,5) le couvre.

### M18 — MINEUR — un mois de données absent est ignoré sans alerte

- **Où.** labo/donnees/acces.py l.54-55 (`if not ch.exists(): continue`).
- **Preuve.** `$S/run.sh $S/t17_mois_absents.py` : `charger_s1('USTEC', 2019-05-01, 2019-09-01) : 1057564 secondes, premiere cotation 2019-08-04 ; aucune erreur, aucun avertissement` ; `charger_s1('USTEC', 2018-01-01, 2018-03-01) : 0 secondes ; aucune erreur`.
- **Correction proposée.** Renvoyer la liste des mois absents dans le résultat (ou lever une erreur sauf permission explicite), pour qu'un score ne soit jamais annoncé sur une période plus longue que celle réellement lue.

### M19 — MINEUR — le glissement de la seconde i utilise la clôture et le nombre de ticks de la seconde i

- **Où.** labo/moteur.py l.243-253.
- **Ce qui ne va pas.** Pour le moteur ce n'est pas une fuite : `gliss` ne sert qu'au prix d'exécution, et la seconde en cours ne pèse que 0,58 % de la moyenne. Mais `marche["gliss"]` est visible par un générateur : à la seconde de décision il contient déjà le mouvement de toute cette seconde.
- **Preuve.** `t8_echelle_gliss.py`, partie 2 : `g[i] d'origine 0.1779 ; avec cloture de i modifiee 0.7913 ; avec ticks de i modifies 0.1705` ; `g[i] depend-il des secondes APRES i ? non`.
- **Correction proposée.** Écrire dans marche.py que `gliss` et `n` de la seconde de décision sont interdits aux générateurs, ou leur fournir une version décalée d'une seconde ; voir M03 pour le contrôle.

## 5. Pièges qui manquent dans outils/tests_pieges.py (pour ce périmètre)

| Piège | Ce qu'il doit vérifier | Remarque |
|---|---|---|
| P1 | Liste honnête à stop de 2 à 8 spreads sur vraies données : le juge rend un score, pas un rejet | M01 |
| P2 | Oracle renvoyé en DataFrame, en Series, en listes : détecté | M02 |
| P3 | Générateur qui lit `marche["gliss"]` ou `marche["sec"]` du futur : détecté | M03 |
| P4 | Triche sur 10 % des décisions : détectée dans au moins 19 variantes sur 20 | M04 |
| P5 | Stop touché dans une seconde à 2 ticks : payé à l'extrême de la seconde | M05 |
| P6 | Sortie au temps au-delà de l'objectif : plafonnée à l'objectif | M10 |
| P7 | Marché sans `gliss` : erreur, pas de glissement nul | M12 |
| P8 | Ordre décidé dans la seconde où la position précédente se ferme : non pris | M13 |
| P9 | Décision à 15:45 NY un jour où la source s'arrête à 16:00 : la limite officielle ferme avant l'arrêt | M08 |
| P10 | Objectif et stop touchés exactement avec des prix non représentables (11438,285 ; spread 0,8 ; multiple 23) | M11 |
| P11 | Lecture de la zone de contrôle sans motif : refusée ou comptée | M09 |
| P12 | Échelle = moteur après un arrêt de cotation juste après la décision | M14 |

## 6. Réponses aux questions posées

- **(a) Fuite du futur ?** Pas dans le moteur. Deux réserves mineures : portefeuille (M13) et colonne `gliss` (M19). Le vrai risque est dans le détecteur (M02, M03, M04).
- **(b) Hypothèses d'exécution optimistes ?** Objectif touché, saut de prix, même seconde, week-end, trou de cotation : corrects. Trop favorables : stop touché dans la seconde sur données clairsemées (M05), ordre fermé aussitôt (M06), sortie au temps au-delà de l'objectif (M10), touches exactes (M11). Fin de séance : M08.
- **(c) Coûts ?** Payés des deux côtés, jamais oubliés dans le chemin normal ; pas de confusion entre spread de la source et spread du courtier. Réserves : valeurs par défaut (M12), séance australienne et marché agité (M17).
- **(d) Glissement adaptatif ?** Cohérent et sans fuite au-delà de la seconde en cours ; la moyenne inclut la seconde en cours (poids 0,58 %, M19). La constante n'est juste que pour des pas gaussiens ; mesurée, elle est trop petite sur les données clairsemées (rapport réel 0,66 à 0,79 contre 0,58) et prudente sur les données denses (0,44) : M05.
- **(e) Fonctions de temps ?** Exactes (0 erreur sur 200 340 instants). Calendrier juste sauf jours spéciaux (M16). Mais la fin de séance officielle n'est pas la fin réelle des cotations (M08).
- **(f) verif_moteur.py mesure-t-il ce qu'il prétend ?** Oui pour la moyenne : je retrouve ses chiffres, et les ordres refusés sont bien comptés dans « par ordre envoyé ». Mais le critère est à deux côtés alors que le biais a un signe, les profils mélangés cachent des biais opposés de -0,16 à +0,15 spread, les sous-ensembles ne sont pas jugés, le filtre de trous est mal codé (M07, M15).
- **(g) causalite.py détecte-t-il une lecture du futur ?** Il détecte l'oracle simple rendu en tableaux numpy. Il se contourne de trois façons prouvées : sortie pandas ou liste (M02), colonnes non modifiées (M03), triche partielle (M04).

## 7. Limites de cette relecture

- Non testés : labo/donnees/alpari.py, outils/verif_mt5.py, labo/banc/ (ajoutés pendant la relecture, hors périmètre). Observation non prouvée sur alpari.py : `lire_mois_utc` ouvre aussi le fichier du mois suivant pour compléter le mois UTC, sans repasser par le gardien ; à faire regarder par le relecteur du scellé.
- Les mesures sur vraies données portent sur cinq couples indice × mois (USTEC 2022-03, 2024-03 et 2025-10, US30 2022-03, DE30 2022-03, US500 2024-08) et sur les 39 rapports existants. Je n'ai pas refait la mesure sur les 13 indices.
- Les corrections proposées pour M05 et M06 ont été essayées sur une copie en mémoire du moteur, pas sur le dépôt ; elles demandent de relancer `calibrer_moteur.py` et la suite de pièges.
- Deux observations hors remarques : `barres.agreger` aligne les bougies sur l'heure UTC (pour H4 et D1, MT5 les aligne sur l'heure du serveur) ; en 2019, 66 % des journées USTEC ont un trou de plus de 120 s en pleine séance (`t1c_horaire_source.py`).
