# Relecture critique « moteur » : moteur de simulation, coûts, temps et données

Relecteur : sous-agent au contexte vierge (nom « moteur »), le 2026-12-18.
Je n'ai rien modifié dans le dépôt ; ce fichier est le seul que j'ai écrit.

**Version finale (22 remarques), écrite à 21:59 UTC.** Un premier jet à 19 remarques existait avant (c'est lui qui figure dans le commit b273e17 de 21:57 UTC). Correspondance des numéros : M01 à M09 n'ont pas changé ; les anciens M10 à M19 sont devenus M11 à M20 ; M10, M21 et M22 sont nouveaux. Le premier jet contenait aussi quelques renvois de lignes inexacts, corrigés ici (par exemple `vers_table` : lignes 401-402 et non 399-400).

Mes essais sont dans `/tmp/claude-0/s/414212951476/scratchpad/relecture_moteur/` (noté `$S` plus bas) : scripts `t1_*.py` à `t24_*.py`.
Ils tournent sur un seul cœur, avec les caches numba et Python rangés hors du dépôt. Trois façons de les lancer :

- cas général : `$S/run.sh $S/<script>.py [arguments]` ;
- scripts `t3_*.py` et `t19_*.py` (ils importent un module commun) :
  `cd $S && ./run.sh -c "import sys; sys.path.insert(0,'$S'); sys.argv=['x','USTEC','2022-03']; exec(open('$S/t3_stops.py').read())"` ;
- scripts `t10_*.py` et `t13_*.py` : même forme, avec `sys.argv=['x','USTEC:2022-03','US30:2022-03','DE30:2022-03','US500:2024-08','USTEC:2025-10']`.

Données réelles : zone de recherche seulement (avant le 2025-12-01). Je n'ai lu ni la zone de contrôle ni les données scellées.
Toutes les sorties citées ci-dessous ont été relancées une dernière fois entre 21:34 et 22:00 UTC, sur l'état final des fichiers.

## 1. Résumé

| Gravité | Nombre | En une phrase |
|---|---|---|
| BLOQUANT | 2 | M01 : le juge rejette aujourd'hui toute liste honnête à stop serré, et la suite de pièges ne tourne plus sur le code actuel. M02 : le test de causalité déclare « causal » un tricheur complet dès que sa sortie est un tableau pandas, une liste ou un nombre seul. |
| IMPORTANT | 8 | Détection du futur trop faible (M03, M04). Deux règles d'exécution trop favorables sur les données clairsemées (M05, M06) et un critère de calibrage qui les laisse passer (M07). Fin de séance officielle placée après l'arrêt réel de la source (M08). Zone de contrôle lisible sans trace (M09). Règle « stop caché » du juge qui rejette des stops serrés honnêtes en marché agité (M10). |
| MINEUR | 12 | M11 à M22. |

Le cœur du moteur est sain : ordre des événements, prix d'achat et de vente, spread payé en entier, stop avant objectif, sauts de prix, fonctions de temps, couche de données. Les défauts sont aux bords (cas rares) et dans les juges qui entourent le moteur.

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

Lus aussi pour comprendre : outils/interdits.py, outils/score.py, outils/scelle.py, outils/temoin.py, labo/config/decoupage.json, labo/horaires.py, labo/config/horaires_fusion.json, labo/donnees/alpari.py.

Fichiers du périmètre modifiés pendant ma relecture (à 20:52 UTC) : labo/donnees/acces.py, outils/verif_moteur.py, outils/calibrer_moteur.py, rapports/etape1/calibrage_moteur.json. Je les ai relus dans leur état final. Début des empreintes SHA-256 des fichiers jugés : moteur.py 885de0a2, causalite.py 0728d9a4, verif_moteur.py 1db90a1a, calibrer_moteur.py 3d9812de, acces.py 6bb44105, etiquettes.py f1965ab9, calendrier.py 1390d316, tests_pieges.py 82699fa5, interdits.py c88c3aa6.

## 3. Ce que j'ai vérifié et trouvé correct

1. **Fonctions de temps (outils/temps.py).** 200 340 instants (200 000 au hasard de 2015 à 2031, 340 à quelques secondes de chaque changement d'heure américain et européen) comparés à `zoneinfo` : 0 erreur pour `decalage_ny`, `heure_ete_ue`, `secondes_ny`, `jour_semaine_ny`, `jour_de_seance`, `debut_journee`, `fin_journee`. Pâques de 1990 à 2100 : 0 erreur contre un deuxième calcul et contre la bibliothèque `dateutil`. Commande : `$S/run.sh $S/t1_temps.py`.
2. **Calendrier américain (labo/calendrier.py).** `fin_de_seance_us` : 0 erreur sur 60 000 instants (dont 1 933 en jour férié ou demi-séance) par rapport à sa table. Table 2019-2027 relue jour par jour. Contre les données : 52 des 57 journées écourtées prévues s'arrêtent à l'heure prévue, à 2 minutes près (`t1b_calendrier_donnees.py`, USTEC 2019-08 à 2025-11 ; résultat gardé dans `$S/t1b_USTEC.txt`).
3. **Heure des données.** Les arrêts quotidiens de la source tombent toute l'année sur des heures rondes de New York (reprise médiane 18:00 ou 18:30 selon l'année, `t1c_horaire_source.py`) : les ticks sont bien en UTC, sans erreur d'heure d'été.
4. **Lecteur des archives de ticks (labo/donnees/exness.py).** Comparé à une lecture indépendante avec pandas : 0 instant, 0 bid, 0 ask différent sur 1 537 756 ticks (USTEC 2022-03) et 876 371 ticks (DE30 2022-03). Commande : `$S/run.sh $S/t20_lecteur_independant.py USTEC 2022-03`.
5. **Couche d'une seconde (labo/donnees/convertir.py, acces.py).** Recalculée de façon indépendante à partir des ticks : 0 différence sur les 10 colonnes, pour 1 236 127 secondes (USTEC 2022-03) et 1 459 482 secondes (USTEC 2025-10) (`t19_s1_et_ticks_independants.py`). Le filtre des « pics isolés » ne retire presque rien : 245 ticks sur 663 millions dans toute la zone de recherche (0 sur USTEC, US30, UK100, STOXX50 ; le plus : 86 sur AUS200 en mars 2020). Il ne peut donc pas lisser les vrais sauts.
6. **Bougies (labo/barres.py).** `bougies_m1` et `agreger` (5, 15, 60 minutes) comparés à pandas sur USTEC 2024-03 : 0 différence (`t21_barres.py`).
7. **Moteur au tick, la référence (labo/moteur_ticks.py).** Réécrit de façon indépendante (numpy simple, sans numba) d'après ses règles : 0 issue, 0 prix, 0 instant différent sur 6 000 ordres, pour les délais 0, 250 et 1000 ms, sur USTEC 2022-03 et 2025-10, y compris les sorties « instant limite » (`t19_s1_et_ticks_independants.py`). Pas d'essai contre MT5 de ma part.
8. **Coûts des deux côtés.** Achat à l'ask, vente au bid, à l'entrée comme à la sortie (moteur.py l.78-96, l.129-148, l.150-212) ; marché immobile : perte = exactement le spread. Stop et objectif d'un achat surveillés sur le bid, d'une vente sur l'ask. Le spread de la source (`spread_source`) n'entre dans aucun calcul du moteur : pas de confusion avec le spread du courtier visé (D006 respectée). Facteur horaire : 0 écart sur 20 000 instants contre `zoneinfo` pour les séances US, Europe, Japon, Hong Kong (`t7_couts.py`).
9. **Ordre des événements.** Objectif seulement s'il est dépassé (inégalité stricte), payé au niveau, jamais mieux ; stop d'abord dans la même seconde ; stop sur un saut exécuté à la première cotation (essai A2 : sortie à 29,5 pour un stop à 50,5 ; essai B1 : sortie au prix de reprise après un arrêt de 2 h 28) ; sortie au temps décidée à la première cotation après l'échéance, exécutée à la cotation suivante (`t2_moteur_synth.py`).
10. **Pas de lecture du futur dans le moteur.** La décision utilise l'ouverture de la première seconde cotée à partir de `t_dec` (l.54-65) ; l'entrée se fait à la seconde suivante. Le glissement `g[i]` ne dépend d'aucune seconde après `i` (`t8_echelle_gliss.py`). Deux réserves mineures : M14 et M21.
11. **Plus haut et plus bas du prix milieu.** (plus haut bid + plus haut ask)/2 dépasse le vrai plus haut du milieu dans 0,0 à 0,1 % des secondes à plusieurs ticks, de 0,08 point au plus, jamais dans l'autre sens ; aucun faux objectif n'en vient (`t3_faux_objectifs.py`, USTEC 2022-03 et 2025-10).
12. **Stops sur un saut.** Même dépassement moyen dans le moteur rapide et dans le moteur au tick : 0,4357 contre 0,4338 point (USTEC 2022-03), 0,8365 contre 0,8356 (US30 2022-03), 0,4417 contre 0,4427 (USTEC 2025-10) (`t3_biais.py`).
13. **Constante 0,5826.** Retrouvée par simulation pour une marche au hasard à pas gaussiens : 0,5832 / 0,5831 / 0,5818 (`t4_depassement.py`). Elle n'est juste que dans ce cas (voir M05).
14. **Les chiffres du projet se reproduisent.** Mes essais redonnent au chiffre près USTEC 2022-03 : +0,0359 ± 0,0133 ; USTEC 2025-10 : -0,0259 ± 0,0099 ; US30 2022-03 : +0,0473 ± 0,0114 spread.
15. **Cas limites.** Aucun ordre, marché vide, marché d'une seule seconde, période sans donnée, décision après la fin ou avant le début, ordres non triés, échelle et glissement sur tableaux vides, fonctions de temps et de coûts sur tableaux vides : pas de plantage, pas de trade inventé (`t2_moteur_synth.py` partie E, `t24_robustesse.py`). Seule exception : M22. Stop absent (NaN ou infini) et sens différent de +1/-1 : le moteur calcule, le juge répond REJET. Générateur de moins de 20 lignes : le test de causalité répond « non causal » (prudent).
16. **Règle « fermé aussitôt ».** Même formule dans le moteur (l.104-117) et dans l'échelle (etiquettes.py l.203-210), vérifiée à la main pour l'achat et la vente. L'échelle reproduit le moteur sur 93,4 à 99,98 % des ordres (médiane 99,65 %) dans les 39 rapports, écart moyen entre -0,005 et +0,005 point.
17. **Données scellées.** Une lecture de la zone de recherche n'écrit rien dans le registre (empreinte du registre identique avant et après). Le lecteur Alpari ouvre le fichier du mois suivant pour compléter un mois UTC, mais ne rend que les ticks d'avant le 1er du mois, et le fichier du mois scellé n'est pas téléchargé (lu dans le code, sans ouvrir de donnée).

## 4. Remarques

### M01 — BLOQUANT — une liste honnête à stop serré est rejetée par le juge ; la suite de pièges ne tourne plus

- **Où.** labo/moteur.py l.104-117 (ordre « fermé aussitôt », code 7) et l.401-402 (`vers_table` écrit `sl_initial = prix de référence - sens × stop`) ; effet dans outils/interdits.py l.62-64 ; outils/tests_pieges.py l.361-366 (D1) et l.385 (D3) ; rapports/etape1/pieges.json.
- **Ce qui ne va pas.** Quand le prix saute au-delà du stop entre la décision et l'exécution, le moteur ferme l'ordre aussitôt. Dans la table, le stop écrit se retrouve alors du mauvais côté du prix d'entrée, et le juge rejette TOUTE la liste (« stop du mauvais côté »). Sur un mois de vraies données, un seul ordre de ce genre suffit : toute stratégie de scalping à stop de 2 à 8 spreads (et parfois 12) est rejetée, même honnête. Conséquence : la suite de pièges elle-même échoue sur le code actuel (D1 raté, D3 plante). Le fichier pieges.json (60/60, écrit à 16:54:32) date d'AVANT le dernier changement de moteur.py et de tests_pieges.py (16:57:19) : il contient encore l'ancien piège « C7 stop invalide (dans le spread) : ordre refusé », alors que la suite actuelle contient « C7 niveau déjà dépassé à l'exécution : fermé aussitôt ».
- **Preuve 1 (synthétique).** Achat, stop à 3 points, le prix tombe de 5 points pendant la seconde d'attente. Extrait (dans `$S/t18_extraits.py`) :

  ```python
  t0 = 1700018040; p = np.array([100.0]*5 + [95.0]*60); n = p.size
  m = {'sec': t0+np.arange(n), 'mo': p, 'mh': p, 'ml': p, 'mc': p, 'n': np.ones(n, np.int32), 'demi': np.full(n, 0.5), 'gliss': np.zeros(n)}
  o = {'t_dec': np.array([t0+4]), 'sens': np.array([1]), 'tp': np.array([3.0]), 'sl': np.array([3.0]), 'duree_max': np.array([30])}
  r = moteur.simuler(m, o)
  print(moteur.MOTIFS[int(r['etat'][0])], r['prix_entree'][0], r['prix_sortie'][0], interdits.controler(moteur.vers_table(r, o)))
  ```

  Sortie : `ferme_aussitot 95.5 94.5 ["stop du mauvais côté du prix d'entrée sur 1 ordres", "stop repoussé (éloigné après l'entrée) sur 1 ordres"]`.
- **Preuve 2 (vraies données, ordres au hasard, une position à la fois, objectif = 2 fois le stop, sortie au temps 300 s).** `$S/run.sh $S/t6_immediat_rejet.py USTEC 2024-03-01 2024-04-01` (et 2022-03) :

  | Stop (spreads) | USTEC 2024-03 : fermés aussitôt / mauvais côté / verdict | USTEC 2022-03 : fermés aussitôt / mauvais côté / verdict |
  |---|---|---|
  | 2 | 177 / 48 / REJET | 454 / 161 / REJET |
  | 3 | 37 / 14 / REJET | 143 / 65 / REJET |
  | 5 | 7 / 4 / REJET | 24 / 11 / REJET |
  | 8 | 1 / 1 / REJET | 5 / 3 / REJET |
  | 12 | 1 / 1 / REJET | 0 / 0 / OK |
  | 20 et 40 | 0 / 0 / OK | 0 / 0 / OK |

- **Preuve 3 (la suite de pièges du projet, lancée telle quelle, sans écrire son rapport).** `$S/run.sh $S/t9b_piege_d_reel.py` appelle `tests_pieges.pieges_hasard_et_futur()` :
  `[RATÉ] D1 des trades au hasard sont rejetés — objectif 8×spread stop 8×spread : REJET, score None pb/j ... | objectif 20×spread stop 6×spread : REJET, score None pb/j`, puis
  `File "/home/user/Iabotf/outils/tests_pieges.py", line 385 ... TypeError: '>' not supported between instances of 'NoneType' and 'int'` (piège D3). La stratégie honnête du piège D4 est elle aussi rejetée par le juge (`$S/run.sh $S/t9_piege_d3.py`) : `gen_momentum (honnete, D4) ordres 7688 | fermes aussitot 22 | verdict REJET | score None | raisons ["stop du mauvais côté du prix d'entrée sur 9 ordres", ...]`.
- **Correction proposée.** (1) Dans `vers_table`, pour un ordre fermé aussitôt, écrire `sl_initial = sl_final = prix_sortie` : la position a été fermée à ce prix au même instant, la perte vaut le spread et reste comptée. Essai en mémoire (`$S/run.sh $S/t15_correction_table.py`) : `stop 2 spreads : 4784 ordres, 177 fermes aussitot | table actuelle : REJET | table corrigee : OK score -139.74 pb/j` (stops 3, 5, 8 : -131,57 / -120,72 / -109,18). (2) Dans interdits.py l.66, la tolérance `dist0 * (1 + 1e-9)` a le mauvais signe quand la distance est négative : d'où le faux message « stop repoussé ». (3) Rendre D3 robuste à un verdict REJET, relancer `python outils/tests_pieges.py` sur le code final et régénérer pieges.json AVANT le gel. (4) Ajouter le piège P1 (section 5). Voir aussi M10, qui touche les mêmes listes.

### M02 — BLOQUANT — le test de causalité ne compare pas les sorties qui ne sont pas des tableaux numpy

- **Où.** outils/causalite.py l.65-73 (`_lignes_avant` ne garde que `isinstance(v, np.ndarray)`).
- **Ce qui ne va pas.** Si le générateur renvoie un tableau pandas, des Series, des listes ou un nombre seul, seule la colonne du temps est comparée. Un tricheur complet est alors déclaré « causal ». Or le moteur accepte ces sorties sans broncher (3 744 ordres exécutés), et la porte exige seulement `causal is True` (outils/porte.py l.113-114).
- **Preuve.** Avec l'oracle du projet (`tests_pieges.gen_oracle`), USTEC 2024-03, `$S/run.sh $S/t18_extraits.py` :
  `M02 : oracle du projet, dict de tableaux numpy : False` ; `M02 : le meme, renvoye en DataFrame : True` ; `M02 : le meme, 'sens' en liste Python : True`.
  Même résultat avec des Series (`t5_causalite.py`, partie A) et avec un sens unique choisi d'après le DERNIER prix de la période, renvoyé comme un nombre seul : `generateur dont les valeurs sont un scalaire -> {'causal': True, 'n_coupes': 8, 'n_lignes': 100}` (`t24_robustesse.py`).
  Score apparent du tricheur dans le juge officiel (`$S/run.sh $S/t5b_score_triche.py` ; la table est corrigée en mémoire comme proposé en M01, sinon le juge rejette tout) : `honnete (minute precedente) : causal = True | score -122.3 pb/j` ; `oracle complet, renvoye en DataFrame : causal = True | score +49.8 pb/j, taux de reussite 0.579, 3744 trades`.
- **Correction proposée.** Dans `_lignes_avant`, convertir chaque colonne avec `np.asarray` (accepter dict, DataFrame, Series, listes) ; lever une erreur si une valeur ne peut pas être comparée ligne à ligne (nombre seul, longueur différente du temps). Refuser de conclure « causal » si aucune colonne autre que le temps n'a été comparée. Écrire dans le rapport la liste des colonnes comparées. Ajouter le piège P2.

### M03 — IMPORTANT — des colonnes du marché ne sont jamais modifiées par le test de causalité

- **Où.** outils/causalite.py l.23-24 et l.27-62 (`perturber_apres` modifie mo, mh, ml, mc, n, demi, spread_source ; ni `sec` ni `gliss`).
- **Ce qui ne va pas.** Un générateur qui lit le futur par `marche["gliss"]` (calculé avec les prix futurs) ou par `marche["sec"]` (quelles secondes seront cotées) n'est pas vu. Exemple d'erreur honnête possible : utiliser `ns` (nombre de secondes cotées) de la bougie qu'on est en train d'ouvrir.
- **Preuve.** `$S/run.sh $S/t5_causalite.py`, partie B : `decision selon marche['gliss'] 5 minutes PLUS TARD causal = True (0 ecart(s) sur 8 coupes)` ; `decision selon le nombre de secondes cotees des 5 minutes SUIVANTES causal = True (0 ecart(s) sur 8 coupes)`.
- **Correction proposée.** Après la perturbation, recalculer `gliss` à partir des prix et des ticks modifiés (avec `moteur.glissement_stop`). Modifier aussi `sec` après la coupe (par exemple retirer au hasard 30 % des secondes qui suivent, dans toutes les colonnes). Refuser tout marché qui contient une colonne-tableau inconnue du test. Ajouter le piège P3.

### M04 — IMPORTANT — le test de causalité a trop peu de coupes pour voir une triche partielle

- **Où.** outils/causalite.py l.96-103 (8 coupes : 5 instants de décision pris entre 25 % et 97 % des décisions, 3 secondes au hasard ; un seul saut, d'un seul signe, par coupe ; graine fixe).
- **Ce qui ne va pas.** Une coupe ne teste que les lignes datées juste avant elle. Une triche sur le signe n'est vue que si le saut tiré va dans le sens contraire : une chance sur deux. Si une part f des décisions triche, chaque coupe a f/2 chances de la voir, et la triche passe avec une probabilité d'environ (1 - f/2) puissance 5. Mes mesures suivent cette formule. Même l'oracle complet n'est attrapé que par 2 coupes sur 8 (3 sur 8 dans pieges.json) : il a environ 3 chances sur 100 de passer. Une triche à courte vue placée dans le premier quart des décisions passe toujours : aucune coupe n'y tombe.
- **Preuve.** `$S/run.sh $S/t5_causalite.py` (parties C, D, E) et `$S/run.sh $S/t5b_score_triche.py`, USTEC 2024-03 ; sens honnête, sauf 1 décision sur K où l'on prend le sens de la minute en cours :

  | Triche | Variantes déclarées « causales » | Attendu par la formule | Gain de score apparent (exemple) |
  |---|---|---|---|
  | 1 décision sur 5 | 3 sur 5 | 59 % | +39,5 pb/j (de -122,3 à -82,8) |
  | 1 décision sur 10 | 8 sur 10 | 77 % | +15,4 pb/j |
  | 1 décision sur 20 | 18 sur 20 | 88 % | +7,2 pb/j |
  | oracle sur le premier cinquième des décisions | passe (0 écart sur 8 coupes) | - | - |
  | sens lu dans une table préparée avec les vraies clôtures | passe (0 écart sur 8 coupes) | - | - |

- **Correction proposée.** Au moins 50 coupes sur des instants de décision, de 2 % à 99,5 % des décisions, avec deux essais par coupe (les deux signes de saut) : une triche sur 10 % des décisions ne passe alors plus que dans 0,5 % des cas (0,9 puissance 50), sur 5 % dans 8 % des cas. Ajouter quelques essais par troncature (le marché coupé juste après l'ouverture de la seconde de décision). Graine dérivée de la sortie du générateur. La table préparée (modèle entraîné sur toute la période, cache, fichier) ne peut pas être vue par ce test : l'écrire dans son en-tête et confier ce risque au protocole de marche en avant. Ajouter le piège P4.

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

  Un tiers des stops sont de ce type sur les mois clairsemés (1 784 sur 5 381, USTEC 2022-03). Dans les 39 rapports du projet, le dépassement moyen du stop du moteur rapide est plus petit que celui du moteur au tick 38 fois sur 39 (rapport moyen 0,891, minimum 0,598 ; `t16_rapports_verif.py`).
- **Correction proposée et essayée.** Règle exacte, sans aucun réglage : si la seconde du stop contient 2 ticks, exécuter à l'extrême de la seconde. Essai sur une copie en mémoire du moteur, mêmes ordres que verif_moteur.py (`t10_variante_stop.py`), écart moteur rapide - tick en spreads (ordres exécutés par les deux ; entre parenthèses : par ordre envoyé) :

  | Mois | Règle actuelle | Seconde à 2 ticks à l'extrême | Toujours l'extrême |
  |---|---|---|---|
  | USTEC 2022-03 | +0,0359 ± 0,0133 (+0,0217) | +0,0129 (-0,0013) | -0,0782 |
  | US30 2022-03 | +0,0473 ± 0,0114 (+0,0418) | +0,0274 (+0,0216) | -0,0492 |
  | DE30 2022-03 | +0,0368 ± 0,0121 (+0,0275) | +0,0147 (+0,0055) | -0,0356 |
  | US500 2024-08 | +0,0322 ± 0,0095 (+0,0240) | +0,0216 (+0,0134) | -0,0516 |
  | USTEC 2025-10 | -0,0259 ± 0,0099 (-0,0434) | -0,0264 (-0,0439) | -0,2624 |

  Ce n'est pas un « ajustement du juge » (refusé par D027) : c'est l'emploi d'un prix connu. Ajouter aussi au calibrage un contrôle à un seul côté : dépassement du stop du moteur rapide ≥ celui du moteur au tick, à la tolérance près. Piège P5. Attention : cette correction rend M10 plus fréquent ; traiter les deux ensemble.

### M06 — IMPORTANT — « fermé aussitôt = moins le spread » efface une partie des pertes sur les données clairsemées

- **Où.** labo/moteur.py l.101-117 ; D015 (« ni gain gratuit ni perte effacée »).
- **Ce qui ne va pas.** Le commentaire du code (l.102-103) dit qu'avec un vrai délai l'issue vaut « en moyenne moins le spread ». Mesuré contre le moteur au tick à 250 ms, ces ordres perdent en réalité 1,76 spread en moyenne sur un mois clairsemé : le plus souvent l'ordre réel est entré avant le saut ; il prend alors tout le stop avec son dépassement, alors que son gain est plafonné à l'objectif. Le moteur rapide est donc trop favorable de 0,7 spread par ordre concerné (4 % des ordres du banc, jusqu'à 19 % avec un stop de 2 spreads). À lui seul ce cas pèse +0,033 spread par ordre envoyé sur USTEC 2022-03 (391,5 / 12 000), plus que le biais net du mois (+0,022). Sur un mois dense la règle est juste.
- **Preuve (`t3_biais.py`, lignes « S1=ferme_aussitot », sommes en spreads).** USTEC 2022-03 : -107,0 (107 refusés au tick) - 212,7 (74 objectifs au tick) + 711,2 (336 stops au tick) = +391,5 sur 517 ordres, soit +0,76 par ordre. US30 2022-03 : -56,0 - 100,2 + 388,2 = +232,0 sur 324 ordres, soit +0,72. USTEC 2025-10 : -132,0 - 143,7 + 252,8 = -22,9 sur 357 ordres, soit -0,06.
- **Correction proposée.** Quand la seconde de décision ne contient qu'un seul tick (74 à 78 % des ordres sur les mois clairsemés, 26 % sur le mois dense), exécuter l'ordre à la cotation de décision : c'est la cotation en vigueur 250 ms plus tard, et le saut qui suit devient un vrai « stop sur saut ». Essai en mémoire (`t13_variante_entree.py`, variante C = correction de M05 + cette règle) : les ordres fermés aussitôt passent de 517 à 368 (USTEC 2022-03), de 324 à 256 (US30), de 403 à 244 (DE30), de 243 à 183 (US500 2024-08) ; la part des ordres au résultat identique au centième près avec le moteur au tick passe de 4-19 % à 57-64 % sur ces quatre mois ; l'écart par ordre envoyé devient +0,008 / +0,019 / +0,005 / +0,002 spread. Sur le mois dense, le nombre d'ordres fermés aussitôt (357) et l'écart moyen ne changent pas. À défaut, faire écrire par verif_moteur.py l'écart sur les seuls ordres fermés aussitôt, le juger à un seul côté, et corriger le texte de D015 et du commentaire.

### M07 — IMPORTANT — le critère de calibrage laisse passer un biais toujours du même signe

- **Où.** outils/calibrer_moteur.py l.46-47 ; outils/verif_moteur.py l.77 et l.85-91 ; D027.
- **Ce qui ne va pas.** Le critère est à deux côtés (|écart| ≤ 0,05 spread), mois par mois. Or l'écart est positif (moteur rapide plus favorable) dans 38 rapports sur 39. Les mesures les plus parlantes (stops serrés, délai de 1000 ms, dépassement du stop) sont écrites mais pas jugées. Les ordres tirés mélangent tous les profils, ce qui cache des biais opposés. Enfin la parade annoncée par D027 (« les champions sont rejoués avec le moteur exact au tick ») n'est portée par aucun script : `moteur_ticks` n'est appelé que par verif_moteur.py et verif_mt5.py, et outils/porte.py ne vérifie que le calibrage de l'étape 1 (l.246-248).
- **Preuve.** `$S/run.sh $S/t16_rapports_verif.py` (lecture des 39 rapports du projet) : `executes par les deux : ecart > 0 dans 38/39 rapports ; moyenne simple +0.0130 ; moyenne ponderee +0.0072 ± 0.0007 (z = 9.8)` ; `par ordre envoye : ecart > 0 dans 36/39 rapports` ; `rapports a plus de +2 erreurs types : 19 ; a moins de -2 : 1 ['USTEC 2025-10']` ; `sous-ensemble 'stops serres' au-dela de 0,05 : [('US500 2024-08', 0.055), ('USTEC 2022-03', 0.0561), ('USTEC 2025-10', -0.0552)]` ; `delai 1000 ms au-dela de 0,05 : [('US30 2022-03', 0.0538), ('USTEC 2022-03', 0.0517)]` ; et pourtant `ok = True` pour les 13 indices.
  Par profil, USTEC 2022-03, par ordre envoyé (`t3_profils.py`) : objectif 2 / stop 2 : -0,035 ± 0,011 ; objectif 2 / stop 5 : +0,050 ± 0,012 ; objectif 2 / stop 12 : +0,050 ± 0,013 ; moitié calme, objectif 3 / stop 3 : +0,052 ± 0,007 ; minutes les plus agitées, objectif 2 / stop 12 : +0,148 ± 0,047 ; minutes les plus agitées, objectif 5 / stop 2 : -0,213 ± 0,045.
- **Correction proposée.** Juger à un seul côté (écart ≤ +tolérance ; un moteur prudent ne gêne pas) ; ajouter un test d'ensemble sur tous les rapports (moyenne pondérée nulle ou négative) ; juger aussi quelques profils fixes (stop serré, stop large, minutes calmes, minutes agitées) ; écrire le script qui rejoue le champion au tick et faire lire son résultat par la porte.

### M08 — IMPORTANT — la « fin de séance » officielle tombe après l'arrêt réel des cotations de la source

- **Où.** labo/calendrier.py l.127-136 (`fin_de_seance_us` : 17:00 à New York) ; même effet avec labo/horaires.py (fenêtre du courtier jusqu'à 16:59 à New York) ; labo/couts.py l.50-54.
- **Ce qui ne va pas.** La source cesse de coter USTEC vers 15:59 à New York (reprise à 18:00 ou 18:30) tous les jours en 2021 et 2022, plus d'un jour sur deux en 2020 et 2023, et des vendredis en 2024-2025 : 862 journées sur environ 1 575 (2019 : 3 ; 2020 : 151 ; 2021 : 250 ; 2022 : 250 ; 2023 : 138 ; 2024 : 50 ; 2025 : 20). Une stratégie qui respecte la limite officielle (fin de séance - 10 minutes, comme dans les pièges du projet) garde donc ses positions à travers l'arrêt, parfois tout le week-end. Le moteur compte bien le vrai prix de reprise et le juge rejette la liste : rien d'optimiste, mais une stratégie honnête est rejetée, et rien dans le laboratoire ne lui dit où est la vraie fin (D025 dit « tableau du courtier ET cotation présente dans la source », mais aucune fonction ne donne l'arrêt de la source). Le facteur « bord » du spread (×3) est lui aussi placé autour de 17:00, pas autour de l'arrêt réel.
- **Preuve.** `$S/run.sh $S/t11_fin_seance_reelle.py USTEC <début> <fin>` : un ordre par jour à 15:45 à New York, durée 30 minutes, limite 16:50.
  `2021-03 : ordres sortis dans la journee de seance SUIVANTE : 19 sur 20 ; duree reelle mediane 165 minutes (30 demandees) ; verdict du juge : REJET ["perte laissée ouverte : 19 positions gardées d'une séance à l'autre"]` ;
  `2022-03 : 22 sur 22 ; pire -129.7 pt ; REJET` ; `2024-03 : 4 sur 20 (des vendredis) ; duree reelle mediane 3015 minutes ; REJET`.
  Tableau par année : `$S/run.sh $S/t1c_horaire_source.py` (part des journées ordinaires dont la dernière cotation est avant 16:05 à New York : 2019 3 %, 2020 60 %, 2021 100 %, 2022 100 %, 2023 56 %, 2024 20 %, 2025 9 %).
- **Correction proposée.** Ajouter une fonction officielle « fin de cotation de la source » (table figée par indice, par période et par jour de la semaine, mesurée sur la zone de recherche), ou plus simplement fixer la limite du laboratoire à 15:55 à New York pour les indices américains. Mesurer de même les autres indices (je ne l'ai fait que pour USTEC). Piège P9.

### M09 — IMPORTANT — la zone de contrôle se lit sans refus et sans trace

- **Où.** labo/donnees/acces.py l.49 ; outils/scelle.py l.82-94.
- **Ce qui ne va pas.** decoupage.json et D008 disent que la zone de contrôle (2025-12-01 au 2026-05-31) est « regardée seulement aux portes, chaque regard compté ». En réalité le gardien n'agit que pour la zone scellée ; le comptage dépend du bon vouloir de l'appelant (`noter_regard_controle`, appelé seulement par stabilite.py et labo/banc/jeu.py). Une boucle peut donc régler une stratégie sur la zone de contrôle avec `marche.charger(...)` sans que le compteur le sache, puis passer le contrôle de stabilité de la porte.
- **Preuve (aucune donnée lue : appel du gardien avec des dates).** `$S/run.sh $S/t14_controle.py` : `scelle.verifier(2026-01-01, 2026-02-01) renvoie None (aucun refus)` ; `registre inchange : True | regards sur la zone de controle enregistres : 0`.
- **Correction proposée.** Dans `acces.charger_s1` et `lire_ticks`, si la période touche la zone de contrôle : exiger un paramètre explicite (étape + motif) et inscrire le regard dans le registre, sinon refuser. Piège P11.

### M10 — IMPORTANT — la règle « stop caché » du juge rejette des stops serrés honnêtes quand le marché s'agite

- **Où.** labo/moteur.py l.166-173 et l.198-205 (un stop touché dans la seconde porte le motif « stop », jamais « stop_gap ») ; outils/interdits.py l.71-73 (rejet si plus de 1 % des ordres perdent plus de 1,5 fois la distance du stop sans motif « gap »).
- **Ce qui ne va pas.** Avec un stop de 2 ou 3 spreads, le glissement d'un stop touché dans la seconde dépasse souvent la moitié de la distance du stop. Ces pertes sont vraies (le moteur au tick montre les mêmes prix), mais le juge les prend pour un stop caché. Une fois M01 corrigé, une liste honnête à stop de 2 spreads est encore rejetée sur un mois très agité, et elle frôle le rejet sur d'autres. Si l'on corrige M05 (ce qu'il faut faire), le rejet devient courant pour les stops de 2 et 3 spreads sur les mois clairsemés.
- **Preuve.** `$S/run.sh $S/t22_stop_cache.py USTEC:2020-03-01:2020-04-01 USTEC:2022-01-01:2022-02-01 US30:2022-03-01:2022-04-01 DE30:2022-03-01:2022-04-01` (et sans argument pour USTEC 2022-03 et 2024-03). Ordres au hasard, une position à la fois, table corrigée en mémoire comme en M01. Part des ordres dont la perte dépasse 1,5 fois la distance du stop sans motif gap (seuil du juge : 1 %) :

  | Mois | Stop 2 spreads, moteur actuel | Stop 2 spreads, avec la correction de M05 | Stop 3 spreads, avec la correction de M05 |
  |---|---|---|---|
  | USTEC 2020-03 | 1,58 % : REJET « stop caché : 92 pertes » | 3,72 % : REJET | 2,22 % : REJET |
  | USTEC 2022-03 | 0,93 % : OK de justesse (51 pour un seuil de 55) | 2,06 % : REJET | 1,11 % : REJET |
  | USTEC 2022-01 | 0,78 % : OK | 1,91 % : REJET | 1,12 % : REJET |
  | DE30 2022-03 | 0,73 % : OK | 2,47 % : REJET | 2,09 % : REJET |
  | US30 2022-03 | 0,34 % : OK | 1,10 % : REJET | 0,24 % : OK |
  | USTEC 2024-03 | 0,08 % : OK | 0,33 % : OK | 0,12 % : OK |

- **Correction proposée.** Au choix : (a) dans le moteur, donner le motif « stop_gap » à tout stop exécuté au-delà de son niveau de plus d'une fraction fixée de la distance (un saut entre deux ticks est un gap à l'échelle du tick) ; (b) dans le juge, compter l'excès en spreads (par exemple : perte > distance du stop + 2 spreads) au lieu de 1,5 fois la distance. Piège P13.

### M11 — MINEUR — sortie au temps non plafonnée à l'objectif

- **Où.** labo/moteur.py l.129-148 (prix de sortie au temps, sans comparaison avec l'objectif).
- **Ce qui ne va pas.** Si la cotation qui exécute la sortie au temps est au-delà de l'objectif, le moteur encaisse plus que l'objectif. Le moteur au tick et l'échelle (etiquettes.py l.199-202) plafonnent à l'objectif.
- **Preuve.** `t2_moteur_synth.py`, A1 : `etat=temps entree=100.5 (t+1) sortie=129.5 (t+11) ref=100.5 pnl=+29.0000 (objectif = +5.0 ; un ordre limite donnerait +5.0)` ; `moteur au tick (latence 1500 ms) : etat 1 pnl 5.0` ; échelle : 5,0. Sur vraies données l'effet est très petit (`t3_temps_objectif.py`, USTEC 2022-03 : 77 sorties au temps sur 8 550, biais +0,0020 spread par ordre pour objectif 1,5 / stop 40 / 60 s ; un cas à +20,8 spreads).
- **Correction proposée.** Plafonner la sortie au temps au niveau de l'objectif (une ligne de chaque côté). Piège P6.

### M12 — MINEUR — objectif ou stop touché exactement : l'arrondi des nombres décide une fois sur cinq

- **Où.** labo/moteur.py l.154, 160, 166, 175, 186, 192, 198, 207 (comparaisons entre nombres à virgule) ; mêmes comparaisons dans etiquettes.py l.116-133 et moteur_ticks.py.
- **Ce qui ne va pas.** Les prix sont des multiples de 0,005 mais sont comparés après des additions en virgule flottante. Un objectif touché exactement (jamais dépassé) est compté gagné une fois sur cinq ; un stop touché exactement n'est pas déclenché une fois sur cinq. Les deux erreurs vont dans le sens favorable.
- **Preuve.** `t2_moteur_synth.py`, C1 : `sur 2000 objectifs touches exactement (jamais depasses) : 400 comptes comme gagnes par le moteur` (exemple : milieu 11438,285, spread 0,8, multiple 23, plus haut 11457,485). `t12_stop_touche.py` : `sur 2000 stops touches exactement : 1594 declenches, 406 NON declenches (la position continue)`. Sur vraies données : 20 objectifs sur 4 222 (USTEC 2022-03), 0 sur US30 2022-03 et sur le mois dense.
- **Correction proposée.** Comparer en centièmes entiers, ou avec une marge de 1e-9 du côté prudent (objectif : `b_h > niv_tp + 1e-9` ; stop : `b_l <= niv_sl + 1e-9`), dans le moteur, l'échelle et le moteur au tick. Piège P10.

### M13 — MINEUR — valeurs par défaut silencieuses et favorables

- **Où.** labo/moteur.py l.264-265 et l.282-284 (marché sans `gliss` : glissement 0), l.291 (pas de `t_limite` : aucune fin de séance) ; labo/marche.py l.30-33 (`dist_min` jamais transmis ; `gliss_marche` vaut 0 partout).
- **Ce qui ne va pas.** Un marché construit sans `marche.habiller` est accepté et les stops touchés dans la seconde sont payés exactement au niveau. Rien ne vérifie que le modèle de coûts complet a été appliqué. La règle « REFUS » de l'en-tête du moteur (distance sous le minimum du courtier) est inactive : le minimum vaut toujours 0.
- **Preuve.** `t2_moteur_synth.py`, G2 : `etat=stop entree=100.5 (t+1) sortie=95.5 (t+2) ref=100.5 pnl=-5.0000 (stop execute EXACTEMENT au niveau 95.5 alors que le bid est descendu a 89.5)`.
- **Correction proposée.** Lever une erreur si `gliss` ou `demi` manque ; rendre `t_limite` obligatoire (ou le remplir avec la fin de cotation) ; décider si la distance minimale du courtier doit être branchée dans `parametres_moteur()`. Piège P7.

### M14 — MINEUR — portefeuille : une position qui se ferme plus tard dans la même seconde est comptée comme déjà fermée

- **Où.** labo/moteur.py l.331 (`if t_s[a] <= td`).
- **Ce qui ne va pas.** La décision se prend au premier tick de la seconde ; une position fermée par un tick suivant de cette même seconde est encore ouverte à ce moment. Avec `max_positions=1`, le moteur accepte pourtant le nouvel ordre : il sait une fraction de seconde à l'avance que la place va se libérer.
- **Preuve.** `t2_moteur_synth.py`, F : `etats : ['stop', 'ferme_aussitot'] t_sortie-T0 : [60, 61] t_dec-T0 : [0, 60]` puis `portefeuille max_positions=1 -> pris : [True, True]`.
- **Correction proposée.** Remplacer `<=` par `<`. Piège P8.

### M15 — MINEUR — l'échelle d'étiquettes est plus favorable que le moteur quand la cotation s'arrête juste après la décision

- **Où.** labo/etiquettes.py l.97, l.124 et l.136 (tests `j > j_debut`).
- **Ce qui ne va pas.** Quand aucune cotation n'arrive dans les 3 secondes, l'entrée se fait à la clôture de la seconde de décision. Le moteur teste alors le saut à la reprise ; l'échelle, non : elle compte le stop au niveau.
- **Preuve.** `$S/run.sh $S/t8_echelle_gliss.py` : `moteur : issue stop_gap resultat -21.00 points` ; `echelle : code 2 (2 = stop) resultat -5.00 points -> ecart echelle - moteur = +16.00 points` (silence de 10 s ou de 10 minutes, reprise 20 points plus bas).
- **Correction proposée.** Garder dans l'échelle le même drapeau que le moteur (entrée « sur la même ligne ») et tester le saut et le trou dès la première seconde surveillée dans ce cas. Piège P12. Les scores officiels viennent du moteur : seules les étiquettes d'apprentissage et les mesures faites avec l'échelle sont touchées.

### M16 — MINEUR — le filtre « loin d'un trou » de la vérification ne fait pas ce que dit son commentaire

- **Où.** outils/verif_moteur.py l.53-57.
- **Ce qui ne va pas.** `trous` contient l'instant de REPRISE de chaque trou, pas son début. Pour un arrêt de plus de 7 500 s (2 h 05), aucune décision n'est écartée avant l'arrêt. Démonstration : arrêt de 9 000 s commençant à t = 20 000 ; reprise à 29 000 ; la condition `prochain - minutes > 7500` garde toutes les minutes avant 21 500, donc jusqu'à la dernière minute cotée (19 980, soit 20 s avant l'arrêt). De plus, les cas « vérifiés à part (--avec-trous) » n'ont aucun rapport dans rapports/etape1.
- **Preuve complémentaire.** Le filtre garde 99,9 % / 99,5 % / 95,9 % des minutes (USTEC 2022-03, US30 2022-03, USTEC 2025-10). Avec les trous, USTEC 2025-10 : écart -0,0034 ± 0,0105 spread, contre -0,0259 ± 0,0099 sans (`t3_biais.py`, argument `trous`) : rien d'alarmant, mais ce n'est écrit nulle part.
- **Correction proposée.** Calculer la distance au DÉBUT du prochain trou, ou supprimer le filtre ; lancer et ranger les rapports `--avec-trous`.

### M17 — MINEUR — jours spéciaux absents du calendrier

- **Où.** labo/calendrier.py l.48-70 et l.73-87.
- **Ce qui ne va pas.** Cinq des 57 journées écourtées prévues ne tombent pas à l'heure prévue (dont une à moins de 3 minutes, sans importance), et quatre arrêts ne sont pas prévus.
- **Preuve (`t1b_calendrier_donnees.py`, dernière cotation réelle à New York).** Vendredi saint 2021-04-02 et 2023-04-07 : prévu 13:00, réel 09:15. 2019-11-29 et 2020-12-24 : prévu 13:15, réel 13:00. 2019-09-02 : prévu 13:00, réel 12:57. Non prévus : 2019-12-31 (13:59), 2021-12-31 (14:58), 2025-01-09 (09:29, jour de deuil national), 2021-03-02 (08:20, cause inconnue).
- **Correction proposée.** Ajouter le Vendredi saint (arrêt à 09:15 quand il y a cotation) et une liste d'exceptions datées ; ou s'appuyer sur la table de fin de cotation proposée en M08.

### M18 — MINEUR — modèle de coûts : séance australienne sans heure d'été, spread fixe quand le marché s'agite

- **Où.** labo/config/couts.json (séance « AU » : 00:00-06:00 UTC toute l'année) ; labo/couts.py l.43-55.
- **Ce qui ne va pas.** (1) Si l'intention est « 10:00-16:00 à Sydney », la séance tombe à 23:00-05:00 UTC pendant l'heure d'été australienne : une heure est comptée au tarif de séance au lieu du tarif hors séance. (2) Le spread du modèle ne dépend que de l'heure. Dans la source, il s'élargit quand le marché bouge.
- **Preuve.** `$S/run.sh $S/t7_couts.py USTEC 2024-03-01 2024-04-01` : `AUS200 ecarts : 816 / 20000 (dont modele MOINS cher que l'attendu : 419)`. Spread de la source dans la séance principale, selon l'agitation de la minute : minutes entre le 99e et le 99,9e centile ×1,10 (2024-03) et ×1,26 (2022-03) ; 0,1 % le plus agité ×1,24 et ×1,39 ; modèle : ×1,00. À l'inverse le profil horaire du modèle (×1,5 hors séance, ×3 aux bords) est plus sévère que celui de la source (×1,02 et ×1,09 en 2024-03).
- **Correction proposée.** Donner un fuseau « Sydney » à la séance AU. Pour l'élargissement : non prouvé pour le compte visé (seule la mesure sur le compte le dira) ; en attendant, le scénario « dur » (×1,5) le couvre.

### M19 — MINEUR — un mois de données absent est ignoré sans alerte

- **Où.** labo/donnees/acces.py l.54-55 (`if not ch.exists(): continue`).
- **Preuve.** `$S/run.sh $S/t17_mois_absents.py` : `charger_s1('USTEC', 2019-05-01, 2019-09-01) : 1057564 secondes, premiere cotation 2019-08-04T22:00:03+00:00 ; aucune erreur, aucun avertissement` ; `charger_s1('USTEC', 2018-01-01, 2018-03-01) : 0 secondes, premiere cotation - ; aucune erreur, aucun avertissement`.
- **Correction proposée.** Renvoyer la liste des mois absents dans le résultat (ou lever une erreur sauf permission explicite), pour qu'un score ne soit jamais annoncé sur une période plus longue que celle réellement lue.

### M20 — MINEUR — le glissement de la seconde i utilise la clôture et le nombre de ticks de la seconde i

- **Où.** labo/moteur.py l.243-253.
- **Ce qui ne va pas.** Pour le moteur ce n'est pas une fuite : `gliss` ne sert qu'au prix d'exécution, et la seconde en cours ne pèse que 0,58 % de la moyenne. Mais `marche["gliss"]` est visible par un générateur : à la seconde de décision il contient déjà le mouvement de toute cette seconde.
- **Preuve.** `t8_echelle_gliss.py`, partie 2 : `g[i-1] identique : True ; g[i] d'origine 0.1779 ; avec cloture de i modifiee 0.7913 ; avec ticks de i modifies 0.1705` ; `g[i] depend-il des secondes APRES i ? non` ; `poids de la seconde courante dans la variance : 0.0058`.
- **Correction proposée.** Écrire dans marche.py que `gliss` et `n` de la seconde de décision sont interdits aux générateurs, ou leur fournir une version décalée d'une seconde ; voir M03 pour le contrôle.

### M21 — MINEUR — portefeuille : la règle « ajout seulement si la position est en gain » est jugée avec un prix futur

- **Où.** labo/moteur.py l.363-367 (`sens[a] * (p_e[k] - p_e[a]) <= 0`).
- **Ce qui ne va pas.** La règle compare l'entrée de la position existante au prix d'EXÉCUTION du nouvel ordre, connu une seconde après la décision, et non au prix du tick de décision. Le portefeuille simulé prend des ordres que l'EA n'aurait pas envoyés, et en écarte qu'il aurait envoyés. Sans effet avec une seule position à la fois (réglage actuel des pièges).
- **Preuve.** `$S/run.sh $S/t23_portefeuille_ajout.py` : `1. position existante en PERTE a la decision ... a la decision du 2e ordre (t0+60) l'ask vaut 99.5 et le bid 98.5 ; le 2e ordre est execute a 102.5 (t0+61) -> ordres pris : [True, True]` ; `2. position existante en GAIN a la decision ... l'ask vaut 102.5 et le bid 101.5 ; le 2e ordre est execute a 99.5 (t0+61) -> ordres pris : [True, False]`.
- **Correction proposée.** Comparer avec la cotation de sortie au tick de décision (`prix_ref` du nouvel ordre moins le spread pour un achat). Piège P14.

### M22 — MINEUR — `barres.agreger` : plantage sur une liste vide, bougies alignées sur l'heure UTC

- **Où.** labo/barres.py l.63-77.
- **Ce qui ne va pas.** (1) Sur une liste de bougies vide, la fonction plante. (2) Les bougies sont alignées sur l'heure UTC (l.65). Pour 5, 15 ou 60 minutes c'est sans effet. Pour 4 heures ou 1 jour, elles ne commencent pas aux mêmes heures que celles du serveur MT5 (UTC+2 ou +3) : un signal calculé sur ces bougies ne serait pas celui de l'EA. La fonction n'est appelée nulle part aujourd'hui.
- **Preuve.** `$S/run.sh $S/t24_robustesse.py` : `ERREUR barres.agreger(bougies vides, 5) -> IndexError: index 0 is out of bounds for axis 0 with size 0`. Pour (2) : lecture de la ligne 65 (`k = b["t"] // (60 * minutes)`).
- **Correction proposée.** Rendre un résultat vide pour une entrée vide ; refuser les durées de plus de 60 minutes ou ajouter le décalage du serveur.

## 5. Pièges qui manquent dans outils/tests_pieges.py (pour ce périmètre)

| Piège | Ce qu'il doit vérifier | Remarque |
|---|---|---|
| P1 | Liste honnête à stop de 2 à 8 spreads sur vraies données : le juge rend un score, pas un rejet | M01 |
| P2 | Oracle renvoyé en DataFrame, en Series, en listes, en nombre seul : détecté | M02 |
| P3 | Générateur qui lit `marche["gliss"]` ou `marche["sec"]` du futur : détecté | M03 |
| P4 | Triche sur 10 % des décisions : détectée dans au moins 19 variantes sur 20 | M04 |
| P5 | Stop touché dans une seconde à 2 ticks : payé à l'extrême de la seconde | M05 |
| P6 | Sortie au temps au-delà de l'objectif : plafonnée à l'objectif | M11 |
| P7 | Marché sans `gliss` : erreur, pas de glissement nul | M13 |
| P8 | Ordre décidé dans la seconde où la position précédente se ferme : non pris | M14 |
| P9 | Décision à 15:45 à New York un jour où la source s'arrête à 16:00 : la limite officielle ferme avant l'arrêt | M08 |
| P10 | Objectif et stop touchés exactement avec des prix non représentables (11438,285 ; spread 0,8 ; multiple 23) | M12 |
| P11 | Lecture de la zone de contrôle sans motif : refusée ou comptée | M09 |
| P12 | Échelle = moteur après un arrêt de cotation juste après la décision | M15 |
| P13 | Liste honnête à stop de 2 spreads sur un mois très agité (USTEC 2020-03) : pas de rejet « stop caché » | M10 |
| P14 | Ajout à une position en perte au tick de décision : refusé même si le prix remonte pendant le délai | M21 |

## 6. Réponses aux questions posées

- **(a) Fuite du futur ?** Pas dans le moteur. Trois réserves mineures : portefeuille (M14, M21) et colonne `gliss` (M20). Le vrai risque est dans le détecteur (M02, M03, M04).
- **(b) Hypothèses d'exécution optimistes ?** Objectif touché, saut de prix, ordre dans la même seconde, week-end, trou de cotation : corrects. Trop favorables : stop touché dans la seconde sur données clairsemées (M05), ordre fermé aussitôt (M06), sortie au temps au-delà de l'objectif (M11), touches exactes (M12). Fin de séance : M08.
- **(c) Coûts ?** Payés des deux côtés, jamais oubliés dans le chemin normal ; pas de confusion entre spread de la source et spread du courtier. Réserves : valeurs par défaut (M13), séance australienne et marché agité (M18).
- **(d) Glissement adaptatif ?** Cohérent et sans fuite au-delà de la seconde en cours ; la moyenne inclut la seconde en cours (poids 0,58 %, M20). La constante n'est juste que pour des pas gaussiens ; mesurée, elle est trop petite sur les données clairsemées (rapport réel 0,66 à 0,79 contre 0,58) et prudente sur les données denses (0,44) : M05.
- **(e) Fonctions de temps ?** Exactes (0 erreur sur 200 340 instants). Calendrier juste sauf jours spéciaux (M17). Mais la fin de séance officielle n'est pas la fin réelle des cotations de la source (M08).
- **(f) verif_moteur.py mesure-t-il ce qu'il prétend ?** Oui pour la moyenne : je retrouve ses chiffres, la référence au tick est juste (réécriture indépendante, 0 différence), et les ordres refusés sont bien comptés dans « par ordre envoyé ». Mais le critère est à deux côtés alors que le biais a un signe, les profils mélangés cachent des biais opposés de -0,21 à +0,15 spread, les sous-ensembles ne sont pas jugés, le filtre de trous est mal codé (M07, M16).
- **(g) causalite.py détecte-t-il une lecture du futur ?** Il détecte l'oracle simple rendu en tableaux numpy. Il se contourne de trois façons prouvées : sortie pandas, liste ou nombre seul (M02), colonnes non modifiées (M03), triche partielle (M04).

## 7. Limites de cette relecture

- Non testés : outils/verif_mt5.py, labo/banc/ (ajoutés pendant la relecture, hors périmètre). Je n'ai fait aucun essai contre MT5.
- Les mesures sur vraies données portent sur six couples indice × mois pour le détail (USTEC 2022-03, 2024-03 et 2025-10, US30 2022-03, DE30 2022-03, US500 2024-08), quelques mois de plus pour M08 et M10, et sur les 39 rapports existants. Je n'ai pas refait la mesure sur les 13 indices. La comparaison « heure d'arrêt de la source » n'est faite que pour USTEC.
- Les corrections proposées pour M01, M05, M06 et M10 ont été essayées sur des copies en mémoire, pas sur le dépôt ; elles demandent de relancer `calibrer_moteur.py` et la suite de pièges.
- Trois points que je ne peux pas vérifier d'ici : les spreads annoncés du courtier et l'absence de commission (couts.json) ; la ressemblance entre le prix milieu de la source (spread d'environ 3 points sur USTEC) et celui du courtier visé (0,8 point) ; le délai d'exécution réel du futur compte.
- Deux observations hors remarques : les bougies du laboratoire sont construites sur le prix milieu, celles de MT5 sur le bid (écart d'un demi-spread, qui varie avec l'heure) ; en 2019, 66 % des journées USTEC ont un trou de plus de 120 s en pleine séance (`t1c_horaire_source.py`).
