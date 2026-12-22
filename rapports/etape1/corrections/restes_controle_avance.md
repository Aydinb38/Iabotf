# Contrôle avancé des 119 remarques de relecture (tête `8b69794`, 22 décembre 2026)

Cinq contrôleurs au contexte neuf, un par famille de remarques, ont revérifié chaque remarque sur le code réuni, avant la dernière
passe de correction (mission `mission_derniere.md`). Ce fichier garde ce qu'ils ont laissé ouvert, mot pour mot. Le contrôle final
se refera sur la tête finale, avant `rapports/etape1/relecture_juges.json`.

Compte : 119 remarques ; 115 corrigées, 1 écartée, 3 ouvertes ; 7 remarques corrigées gardent un cas voisin nouveau ; 22 gardent un reste déjà attendu de « quater » ou de la dernière passe ; 30 gardent une limite écrite ou un choix déjà noté.

Incident pendant le contrôle : deux essais d'un contrôleur, lancés hors du bac à sable, ont ajouté huit refus de lecture au registre
scellé **de la copie de contrôle** (pas du dépôt). Aucune donnée scellée n'a été lue ; la copie a été remise dans son état de git.

## 1. Remarques ouvertes

### A20 — ouverte (vérifié par execution)

- Preuve : Les pièges demandés existent (A33, B17, E8, F17, G4, G5, G18, G23, J2 à J20, K1, K5 à K7), et outils/boucle.py (_lancer_juge) ne croit plus un fichier présenté. Mais le piège F12 de outils/tests_pieges.py (_f_etapes_sans_liste) est RATÉ sur le code réuni 8b69794 : la famille F donne 41/42, et le vrai juge qui dit « bon » reçoit le code 4 au lieu de 0.
- Reste : NOUVEAU : réparer F12 dans outils/tests_pieges.py (_f_etapes_sans_liste). Depuis la réunion de « portes », outils/verdict_final.py exige la fiche rapports/etape8/champion.json et un verdict déjà inscrit avant « --sans-marche » ; le piège ne fabrique ni l'une ni l'autre. Essai : en ajoutant _bot_de_l_etape_8, puis _refuser_un_second_calcul(..., inscrire=True) et scelle.inscrire_verdict comme dans _g_code_retour, F12 est attrapé (12 tricheries refusées, vrai juge code 0, le même sans changement code 4, après un changement code 0). Le juge est donc bon et seul le piège est cassé, mais la porte 1 restera fermée tant qu'il rate. Le point 5 de « derniere » cite F12 sans connaître cette panne.

### T106 — ouverte (vérifié par execution)

- Preuve : Faits : outils/boucle.py `cmd_fermer` et outils/comparer.py `_inscrire_non_compare` (tout tour fermé, candidat refusé ou trop court compte) ; F17 et F18 relancés, attrapés ; outils/porte.py `_essais_inscrits`. Pas fait : essai refait, 40 appels à `score.calculer()` depuis un script laissent le compteur à 0, et la porte ne voit que ce qu'un rapport annonce. Aucune décision ni aucun rapport n'écarte cette partie.
- Reste : NOUVEAU : outils/score.py `calculer` n'inscrit rien et outils/porte.py `_essais_inscrits` n'exige pas de journal de banc par tour : un script qui note 40 listes sans l'annoncer n'est vu nulle part. Il faut inscrire l'essai dans `calculer` (hors témoin, stabilité, porte, verdict), ou refuser à la porte un rapport ou un tour de banc sans compte d'essais, ou écrire une décision qui l'écarte avec sa preuve. Piège : 40 appels depuis un script, rapport muet, donc 40 essais comptés ou porte refusée.

### T205 — ouverte (vérifié par execution)

- Preuve : Faits : verdict et pièces inscrits au registre avant affichage, `--sans-marche` refusé avant toute inscription (essai refait), porte 10 `verdict_inscrit` exige des tirages faits pendant l'ouverture (lu). Mais le défaut d'origine revient après l'inscription. Essai : registre NON VALIDÉ à cause des témoins, temoins.json réécrit à la main, `verdict_final.py <dossier> --sans-marche` affiche VERDICT : VALIDÉ et rend 0 ; la machine à boucles ferme alors un tour de l'étape 10 « AMÉLIORÉ » sur cette commande. portes.md §2 ; pièges G25, G31, G32 non relancés.
- Reste : NOUVEAU : outils/verdict_final.py `_exiger_les_pieces_inscrites` ne compare pas temoins.json (absent de `_empreintes_des_pieces`) à l'empreinte du registre, ni le verdict refait au verdict inscrit. La porte 10 refuse, mais pas la commande ni outils/boucle.py (étape 10). Comparer les deux et refuser ; piège : verdict NON VALIDÉ inscrit, temoins.json réécrit, code différent de 0 et rien de montré. NOUVEAU aussi : F12 rate sur le code réuni (41/42, trois lancements), car sa fabrique lance `--sans-marche` sans verdict inscrit ni bot de l'étape 8 : la refaire comme G26. ATTENDU aussi : derniere, point 4 (`scelle.inscrire_verdict` seul, sans pièces, est accepté : essai refait).

## 2. Remarques corrigées dont un cas voisin nouveau reste ouvert

### S13 — corrigee (vérifié par execution)

- Preuve : Relancé (famille F) : boucle.fermer relance lui-même les juges et lit les scores chez eux ; pièges F4, F5, F6, F7, F11, F14 et F24 attrapés : rapport ou score écrit à la main, liste échangée ou déjà jugée refusés ; champion posé à la main dans etat.json refusé (G18, relance du projet) ; D047, D062, D081.
- Reste : VOISIN, NOUVEAU : le piège F12 (étapes 1, 9, 10, 11) RATE sur le code réuni (F 41/42) : les 12 tricheries sont bien refusées, mais le cas honnête (« verdict_final.py --sans-marche ») rend 4, car depuis « portes » ce juge exige le bot de l'étape 8 et un verdict déjà inscrit ; il passe dès que le piège prépare ces deux pièces (essai f12d d'un autre contrôleur) : adapter _f_etapes_sans_liste dans outils/tests_pieges.py.

### A05 — corrigee (vérifié par execution)

- Preuve : outils/score.py (_lire_periode, journees) : toute période trouée est refusée, quelle que soit son écriture. Mon essai : 30 jours ouvrables ôtés entre deux périodes = REJET. Piège A33 attrapé ; à chaque étape le candidat est jugé sur les journées du champion (outils/boucle.py, _refus_de_periode, piège F22 attrapé) ; D061.
- Reste : VOISIN : NOUVEAU : la période de chaque étape n'est dans aucun fichier figé, comme le demandait la relecture. outils/boucle.py (_refus_de_periode) laisse libre la fenêtre continue de la première liste de l'étape 2 (100 journées au moins), et outils/porte.py (_classement, _refaire_l_indice) lit classement.json « periodes » sans la comparer aux protocoles de D052 (long 2021 à 2025, court 2025). Une fenêtre favorable peut donc être choisie. Établi par lecture. Aucun piège.

### A10 — corrigee (vérifié par execution)

- Preuve : outils/porte.py (_registres_prolonges, _ecarts_de_l_etat) et outils/empreintes.py (prolonge_git). Mon essai : chacun des 5 fichiers effacés (scellé, journal des essais, journal des boucles, EMPREINTES.json, EMPREINTES_DONNEES.json) rend la ligne fausse aux portes 1 et 2. Pièges K5, K6, K7 attrapés ; rapports/etape1/corrections/scelle.md § 3 ; D059.
- Reste : VOISIN : NOUVEAU : outils/essais.py (lire) et outils/comparer.py (comparer) ne donnent aucune alerte quand le journal des essais est effacé. Essai : 500 variantes inscrites, journal effacé, le compte revient à 0 et une comparaison rend « candidat » sans rien signaler. Seule la porte le voit ensuite.

### A15 — corrigee (vérifié par execution)

- Preuve : outils/boucle.py (meme_nom, cle_nom, controles_ouverture) : les déguisements prouvés par la relecture (chiffre ou petit mot en plus, casse, faute de frappe) ne lèvent plus l'interdiction, un changement s'écrit en 20 caractères au moins, trois pannes bloquent. Pièges F1, F2, F24, F25, F26, F29 attrapés ; mon essai : « cassure » et « cassure 2 » = même nom ; rapports/etape1/corrections/boucles.md § 6 ; D062.
- Reste : VOISIN : NOUVEAU : un mot utile ajouté passe encore : outils/boucle.py, meme_nom(« cassure », « cassure matinale ») est faux dans mon essai. La liste fermée des familles proposée par la relecture n'a pas été retenue.

### T107 — corrigee (vérifié par execution)

- Preuve : outils/verdict_final.py `frais_durs` et `_paiement_par_ordre`. Essai refait : mêmes prix et seule la colonne du spread x 1,5, refusé (part payée 0) ; un ordre sur dix payé, refusé ; surcharge payée, accepté. Voisin recopié refusé par outils/stabilite.py `reglages_voisins` (essai refait). Pièges G7, G29, I14, I21 non relancés. portes.md §3 et mesures ; pieces.md §7.
- Reste : VOISIN : NOUVEAU, une liste durcie dont entrées et sorties sont toutes décalées du même quart de spread ne paie rien au total (`baisse_sur_surcharge` = 0,00002, score 8,662 dans les deux cas) et `frais_durs` rend ok ; le verdict ne rejoue jamais les décisions avec le spread x 1,5. À faire : rejouer dans `_juger_sur_le_marche` ou refuser une baisse presque nulle, avec un piège. Autre cas, ATTENDU : quater, point 3 et derniere, point 3 (indice au spread large refusé à tort aux frais x 1,5).

### M13 — corrigee (vérifié par execution)

- Preuve : labo/moteur.py, simuler, et labo/moteur_ticks.py, simuler_ticks : colonnes et t_limite obligatoires (D063), coûts NaN ou infinis refusés ; pièges C12 et D46 ; rapports/etape1/corrections/moteur.md, « M13 (reste) », et bis.md, point 12. Mon essai : KeyError sans gliss, demi, n ou t_limite, moteur au tick compris pour t_limite, et ValueError pour gliss NaN. dist_min est branché, à 0 en attendant la lecture sur le compte (écrit dans labo/config/moteur.json).
- Reste : VOISIN : NOUVEAU : labo/moteur.py, simuler : un ordre avec t_limite=None passe l'examen de présence puis reçoit SANS_LIMITE sans erreur (mon essai plus.py : accepté, position encore ouverte à la fin des données), alors que simuler_ticks le refuse. Une heure limite NaN est aussi acceptée (simple avertissement), et des prix mo, mh, ml ou mc NaN aussi (entrée et sortie NaN si mc est vide) ; simuler_ticks accepte un demi NaN. Il faut le refus dans les deux moteurs et ces cas dans le piège C12 ou D46

### P7 — corrigee (vérifié par execution)

- Preuve : Piège C12 (famille C 23/23 dans le journal du 13d1429, juges identiques à la copie contrôlée), complété par D46 pour les coûts vides ; mon essai : erreur sans gliss, demi, n ou t_limite (voir M13).
- Reste : VOISIN : NOUVEAU : labo/moteur.py, simuler : un ordre avec t_limite=None passe l'examen de présence puis reçoit SANS_LIMITE sans erreur (mon essai plus.py : accepté, position encore ouverte à la fin des données), alors que simuler_ticks le refuse. Une heure limite NaN est aussi acceptée (simple avertissement), et des prix mo, mh, ml ou mc NaN aussi (entrée et sortie NaN si mc est vide) ; simuler_ticks accepte un demi NaN. Il faut le refus dans les deux moteurs et ces cas dans le piège C12 ou D46

## 3. Restes déjà attendus de « quater » ou de la dernière passe

- **A03** : VOISIN : ATTENDU : derniere, point 4 : outils/reproduire.py accepte encore une commande qui recopie un fichier placé hors du projet. Essai fait sur la liste de contrôle : « identique » vrai. Le champion et ses voisins sont protégés, car la porte relance le générateur.
- **A04** : VOISIN : ATTENDU : derniere, point 1 : la ligne du témoin doit devenir négociable (D099) ; le code la refuse encore, ce qui est plus sévère.
- **A06** : VOISIN : ATTENDU : derniere, point 4 : un appel direct à inscrire_verdict n'écrit ni les pièces ni les lignes fausses au registre (vu dans mon essai) ; la porte 10 doit le refuser (lu, non exécuté).
- **A09** : VOISIN : ATTENDU : quater, point 2 : le compte fait maintenant l'erreur inverse. outils/boucle.py (_regards_distincts) compte chaque relecture du même champion.
- **A18** : VOISIN : ATTENDU : derniere, point 4 : outils/qualite_donnees.py ne garde pas l'empreinte des juges, et la porte 1 ne la compare donc pas.
- **N106** : VOISIN : ATTENDU : quater, point 2 (regards regroupés par champion et par journée dans boucle.compte_essais, indice donné par score.py). Après la réunion, vérifier que E4, E9 et E11 passent encore : des lectures sans empreinte d'un champion jugé par la machine doivent toujours compter une par une.
- **N107** : VOISIN : ATTENDU : quater, point 3, puis derniere, point 3 (D093 : le plafond de spread refuse à tort une liste d'un indice au spread large quand le juge gonfle lui-même les frais).
- **N109** : VOISIN : ATTENDU : derniere, point 4 (qualite_donnees.py : empreinte des juges dans le rapport, et vérification que toutes les lectures de fiches passent par acces.meta_mois).
- **T110** : VOISIN : le risque d'au moins un faux accepté après dix candidats reste élevé (52 à 55 % selon l'équipe, limite écrite). ATTENDU : quater, point 2 pour le compte des regards regroupés par champion.
- **M01** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **M02** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **M03** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **M04** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **M08** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **M09** : VOISIN : ATTENDU : quater, point 2 ; quatre juges sur le même champion comptent encore quatre essais au lieu d'un
- **M10** : VOISIN : ATTENDU : quater, point 3 (et derniere, point 3) ; le plafond du spread déclaré refuse encore des listes honnêtes de SPN35 et STOXX50 aux frais x 1,5 (D093). Limite à connaître : mes 6 listes fabriquées à agitation extrême, bien au-delà des marchés mesurés, sont encore accusées de stop caché (2,2 à 4,3 % de l'exposition)
- **M20** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **P1** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **P2** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **P3** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **P4** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer
- **P9** : VOISIN : ATTENDU : quater, point 0 ; la famille D (48/48 dans l'espace de « bis ») n'a pas encore fini de tourner sur le code réuni 13d1429 : à confirmer

## 4. Limites écrites et choix déjà notés

- **S02** : VOISIN : temoin, causalite, rejouer_ticks, stabilite, comparer et boucle notent encore avec le levier 20 un indice où le compte ne donne que 10 (attendu : quater, point 1, et derniere, point 3).
- **S04** : VOISIN : (1) un script qui appelle score.calculer sans essais.noter et sans annoncer ses essais dans un rapport n'est pas compté (limite écrite ; la porte ne compare que les essais annoncés) ; (2) piège D098 de la ligne de commande d'outils/essais.py absent (attendu : derniere, point 5) ; (3) regards non regroupés par champion, compte trop grand donc prudent (attendu : quater, point 2).
- **S05** : VOISIN : un indice au spread large est refusé par frais_durs pour le seul plafond de spread (attendu : quater, point 3, et derniere, point 3) ; scelle.inscrire_verdict appelé directement n'écrit pas les pièces au registre (attendu : derniere, point 4).
- **S06** : VOISIN : comparer.comparer lancé seul ne voit pas que le champion a été testé moins longtemps (limite écrite en tête du fichier) ; côté porte, le contrôle de champion_battu.periode et la règle « une comparaison ne compte que si elle est au journal des boucles » restent à finir (attendu : derniere, point 2).
- **S07** : VOISIN : une coupe à 5 s ou plus double encore les trades (4 vers 8) et les gagnants par jour affichés (2,37 vers 4,75), sans changer le score ; limite écrite dans compteur.md V1 et renvoyée au rejeu au tick, que je n'ai pas relancé.
- **S10** : VOISIN : stabilite._gains note la liste sans le levier de l'indice (attendu : quater, point 1).
- **S12** : VOISIN : cas extrême (98 % de gagnants, journées liées à 0,5, 100 journées) : 5,1 à 5,6 % de faux gains, limite écrite et mesurée (compteur.md, contre-vérification, point 7).
- **S14** : VOISIN : la commande score.py ne dit pas au gardien quel indice elle lit, le registre écrit « ? » (attendu : quater, point 2).
- **S15** : VOISIN : pour un champion venu d'une étape antérieure, variantes_d_origine n'est pas encore ajouté au témoin (attendu : derniere, point 2) ; queues très épaisses sur 60 journées : environ 5 % des meilleures de 100 passent, limite écrite (pieces.md, contre-vérification).
- **S21** : VOISIN : effacer après coup les pertes des 30 pires journées donne encore « candidat » (p = 0,0003 au premier rang) si comparer reçoit cette liste seule ; limite écrite dans son en-tête, que la porte ferme en rejouant le générateur (pièges I5 et I20, non relancés).
- **S22** : VOISIN : _reculs_annonces ne reconnaît pas encore une liste vue seulement parmi les Sharpe d'un banc (attendu : derniere, point 2).
- **A01** : Limite : un banc qui n'inscrit pas ses essais n'est vu que par la porte, s'il annonce leur nombre dans un rapport (outils/porte.py, _essais_inscrits).
- **A07** : Limite : avec des pertes encore plus rares, le premier contrôle avait vu 54 listes sur 60.
- **A08** : Limite écrite : un échec sans liste d'ordres reste permis avec une raison d'au moins 20 caractères et compte un seul essai.
- **A11** : Le gel n'est pas encore fait : verifier() répond « empreintes jamais enregistrées ». C'est attendu avant la fin de la vague 3.
- **A14** : Limite écrite : 5 épreuves sur 9 peuvent être laissées au propriétaire (liste fermée : elles demandent son compte).
- **A16** : Choix écrit : à l'étape 2, un départ au score négatif reste permis.
- **A17** : Limite écrite dans boucles.md : un fichier ignoré par git et effacé pendant le tour ne se voit pas.
- **N04** : Choix écrit (D058) : les portes 2 à 7 sont relues par leurs liens, sans relancer les juges lourds.
- **T102** : VOISIN : les départages en chaîne ne sont ni limités ni confirmés sur des journées neuves : le champion peut changer plusieurs fois sur du bruit (17 fois sur 40 tours selon compteur.md §2) ; seul le score annoncé est protégé.
- **T104** : VOISIN : sans la colonne facultative `tp`, une stratégie à plusieurs genres de trades groupés par régimes peut être accusée à tort (limite écrite ; pas revue sur 10 listes à tirages indépendants).
- **T108** : VOISIN : `comparer.comparer` appelé seul ne contrôle pas la période du champion ; son en-tête dit que cette commande seule ne compte pas.
- **T109** : VOISIN : à 3 ou 30 secondes d'écart les gagnants par jour doublent encore (2,38 puis 4,76, essai refait) ; limite écrite, le reste repose sur le rejeu au tick.
- **T111** : VOISIN : un nombre écrit en lettres (`tp: dix`) échappe encore aux voisins (essai refait : aucun réglage trouvé) ; il est seulement listé.
- **T113** : VOISIN : x 1,5 décalé de 12 trades n'est pas vu (0 sur 10, essai refait) ; limite déclarée dans l'en-tête et dans D060.
- **T114** : VOISIN : à 100 journées, rang 2 et 40 384 variantes, le même avantage est encore refusé (essai refait) ; prudence, pas un faux progrès.
- **T204** : VOISIN : nombre écrit en lettres, voir T111.
- **T206** : VOISIN : un script hors du banc qui n'annonce rien reste invisible, voir T106.
- **M07** : VOISIN : limite écrite dans D063 : 1 % de stops effacés passe encore le critère sur UK100, STOXX50, SPN35 et CHINAH. De plus rapports/etape1/calibrage_moteur.json est encore en version 3 : la porte le refuse, le calibrage complet est à refaire (docs/ETAT.md, prochaine action 2)
- **M16** : VOISIN : l'ancien fichier rapports/etape1/calibrage_moteur_trous.json (version 3) reste sur le disque et docs/ETAT.md le cite encore : à retirer quand le calibrage sera refait (docs/ETAT.md, prochaine action 2)
