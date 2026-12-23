# Corrections « derniere » : dernière passe sur les juges avant le gel

> **PIÈCES À REFAIRE.** `labo/moteur.py` et `labo/moteur_ticks.py` ont changé (point 6.8, puis D12) : `calibrage_moteur.json`, les
> `verif_moteur_*.json`, `verif_mt5.json` et son rejeu sont à refaire, par le chef de projet, après la réunion. `qualite_donnees.json`
> aussi (point 4 : il doit porter `empreinte_juges`, et `mois_a_mesurer` pour chaque indice). Aucun chiffre du moteur ne bouge (mêmes résultats à 1e-6 près sur le banc).

> **LIRE AUSSI « Après la contre-vérification »**, plus bas : elle complète ou remplace ce que disent les points 1, 2, 4 et 6.

Aucun seuil existant n'a bougé. `outils/stats.py` et `labo/mesures/niveau_prudent.py` n'ont pas été touchés.

**Comment les pièges ont été vérifiés.** Chaque piège nouveau a été lancé deux fois : sur le code corrigé, puis sur une copie jetable où
les juges visés reprennent leur version de 3a9f494 (ou la demi-correction décrite). « avant : RATÉ » veut dire que c'est mesuré.
Scripts et sorties : `corrections/essais/derniere/` du dossier de travail.

## 0. État de chaque point sur le code réuni

| Point | État trouvé | Fait ici |
|---|---|---|
| 1 témoin négociable | à faire | oui |
| 2 accords de la porte | en partie : la porte ne lit pas `trades_moyens`, ne refuse pas `compare_a`, n'attend ni `MOTIF_REGARD` ni un nombre de copies : **déjà fait** (lecture du code) | le reste |
| 3 levier et frais gonflés | leviers : **déjà faits** par « quater » (liste des appels plus bas) ; `frais_durs` sans son facteur : à faire | oui, et deux pièges |
| 4 scellé, relances, qualité | à faire ; les fiches passent déjà par `acces.meta_mois` | oui |
| 5 pièges manquants | D098 corrigé mais sans piège ; F12 raté | oui |
| 6.1 à 6.8 | à faire | oui |
| 6.9 | fait par le chef de projet | vérifié |
| 6 bis.1 | **déjà fait** : `porte._noter` prend le levier de l'indice | — |
| 6 bis.2, 6 bis.3 | à faire | oui |
| 6 bis.4 | `corr/quater` a avancé pendant cette mission | réunie ensuite (5b303b8), voir « Après la contre-vérification » |

Familles sur le code de départ (3a9f494) : A 47/47, C 23/23, J 28/28 ; E 10/11 (E2, attendu : `donnees/scelle` n'est pas dans cet espace) ; G 34/34
(645 s) ; F 44/45 (F12) ; K 7/8 (K1 : `periodes_jugees.json` lu par personne et absent des juges). B, D, I et H n'ont pas été relancées sur le départ :
« quater » donne B 26/26, D 48/48, I 30/30 avant ses corrections.

## 1. Le témoin au hasard et la « limite atteinte » (D099) : FAIT

- Aux étapes 2 à 8, « Pièce : le champion bat les deux témoins au hasard » peut être excusée par `limite_atteinte.json`, mais **seulement
  si le témoin a pu juger** : il a fait ses tirages, sur ce champion, et aucun rapport posé ne le contredit. Un témoin en panne ou contredit
  reste non négociable.
- À partir de l'étape 3, il faut alors des tours jugés sur au moins deux indices (`LIMITE_INDICES`), dont celui du champion. L'indice est
  celui que la machine à boucles a écrit dans le tour ; un tour sans indice ne compte pour aucun.
- La porte affiche une ligne `[EXCUSÉE]` par ligne excusée ; `porte_N.json` garde une mention par ligne, et `limite_atteinte.indices`.
- Une limite dont la preuve disparaît plus tard referme la porte à la relecture (porte suivante et livraison). Avant, la relecture par
  les liens ne recalculait pas la limite d'une ligne lourde.
- `verifier_livraison.py` : `VERDICT.md` cite en tête, dans un même paragraphe, « étape N », « limite atteinte » et le nom exact de chaque
  ligne excusée.
- Étape 10 : rien ne change. Notice de `outils/porte.py` mise à jour.

| Piège | Ce qu'il montre | avant | après |
|---|---|---|---|
| G38 | étape 2 où le témoin dit « ne bat pas le hasard » : franchie par limite, ligne citée ; fermée avec 11 tours, 3 familles, ligne non déclarée, fausse preuve, futur, tick, reproductibilité, témoin en panne ou contredit, sans fichier de limite | RATÉ (jamais franchie) | attrapé |
| G39 | étape 3 : un indice → fermée, deux → franchie ; preuve effacée → refusée partout | RATÉ | attrapé |
| G40 | `VERDICT.md` sans l'étape, sans ses lignes, ou dans deux paragraphes → refusé | l'ancien contrôle acceptait l'étape citée sans sa ligne (appel direct, seul cas rejoué) | attrapé |

**Substitut, dit dans le piège** : le marché fabriqué n'a pas de champion bon partout sauf contre le hasard. G38 et G39 remplacent donc la
seule réponse du témoin ; tout le reste de la porte est vrai.

**Pièges réécrits** : G5 supposait « le témoin ne se négocie jamais ». Son cas devient « un rapport du témoin posé contredit celui que la
porte relance, déclaré → fermée ». Dans G27, l'en-tête honnête de `VERDICT.md` cite maintenant sa ligne excusée.

## 2. Accords de `outils/porte.py` avec les juges réunis : FAIT

Deux lignes communes ou d'optimisation nouvelles, jamais négociables :

- « Tours tels qu'à leur ouverture, juges lancés par la machine » : l'ouverture de chaque tour est au compteur des essais, avec la même
  empreinte ; un tour ouvert puis disparu se voit ; un progrès des étapes 1, 9, 10 et 11 porte `juge_lance` (juge figé, code 0, projet, trace
  et copie du rapport inchangées, rapport qui dit « bon »). Un fichier présenté n'est jamais cru.
- « Comparaison du tour couronné refaite » exige en plus : la période de la liste battue est écrite et couvre les mêmes journées ; la
  décision est parmi les jugements gardés au journal ; un gagnant est aussi au compteur des essais ; chaque liste est notée au levier de
  son indice.

Aussi : le regard sur la zone de contrôle doit porter l'empreinte du champion ; la porte passe `variantes_d_origine` au témoin, qui les ajoute ;
`_reculs_annonces` reconnaît une liste vue parmi les Sharpe d'un banc ; le challenger d'une comparaison citée doit être l'indice du tour.

Pièges : G45 (RATÉ, 1 sur 6 avant, attrapé après) ; F48 (recul annoncé après avoir vu la liste au banc : avant « AMÉLIORÉ », RATÉ ; après
« RIEN DE MIEUX »).

## 3. Levier de l'indice et frais gonflés : FAIT

Chaque appel de `score.calculer` dans un juge, hors pièges :

| Où | Levier |
|---|---|
| `boucle`, `causalite`, `comparer` (3), `porte._noter`, `rejouer_ticks` (2), `stabilite`, `temoin` (stratégie), `verdict_final` (3) | celui de l'indice |
| `temoin`, tirages | aucun plafond, voulu : mêmes tailles que la stratégie, sinon un témoin serait refusé là où elle passe ; c'est la stratégie qui est jugée au levier |

- **A49** : exposition 15 sur HK50 (permis 10), gains excellents : ne bat aucun témoin (p = 1). La même liste jugée au levier 20 les
  bat : c'est la variante fautive, jouée dans le piège. À taille 9, elle les bat aussi.
- **G37** : 8 pb de spread médian, gonflés à 12 : accepté ; 11 pb inventés : refusé. Avant : la liste honnête était refusée (RATÉ).
- La **stabilité** ne gonfle aucun frais : elle rejoue des voisins aux frais réels. Rien à y passer.

## 4. Scellé, reproductibilité, qualité : FAIT

- **Verdict et pièces d'un coup** : `scelle.inscrire_verdict` reçoit pièces et lignes fausses et les écrit avec le verdict ; un appel sans
  elles est refusé, rien n'est inscrit (E8 étendu). L'ancien E8 acceptait justement cet appel nu ; sur l'ancien juge, le nouveau E8 s'arrête en
  erreur (argument inconnu).
- **Relances enfermées** : `outils/reproduire.py` fait refuser par le système (Landlock) toute lecture hors du projet, pour **toutes** les
  pièces. Permis : le projet ; les vrais dossiers derrière les liens `brut`, `jeux`, `meta`, `s1`, `secondaire` de `donnees/` ; Python et ses paquets ;
  les dossiers du système ; un dossier de travail à elle (`TMPDIR` et `HOME`). Réseau fermé (TCP d'abord, tout le reste depuis D8). Si le système ne sait pas enfermer, la
  relance est refusée. Une copie du résultat rangée derrière un lien de `donnees/` est refusée aussi.
- **I32** : neuf voies. Avant : RATÉ, un résultat tout fait copié ou déplacé depuis un dossier voisin donnait « identique ». Après : 9/9 fermées,
  la relance honnête passe ; I16 à I30 et G12 restent attrapés.
- **Qualité** : le rapport porte `empreinte_juges`, la porte 1 refuse celui d'autres juges ; les prix des mois de contrôle ne sont plus ouverts,
  seulement leurs heures (A48 : RATÉ avec l'ancien fichier).

## 5. Pièges qui manquaient : FAIT

- **K9** : 30 commandes lancées comme de vrais programmes dans une copie jetable du projet, limite de 90 s, `essais.py` depuis deux
  dossiers. Code d'avant D098 : erreur d'import. Demi-correction : `noter` « attend sans fin ». Les deux : RATÉ. Tout juge qui
  a une ligne de commande doit être dans la liste, sinon le piège rate.
- **Trouvé par cet essai** : `verif_moteur.py` plantait sur un mois absent (il dit maintenant « REFUS », code 4) ; et une contre-épreuve de
  `verif_mt5.py` cherchait dans le moteur au tick une ligne que le point 6.8 a changée : la vérification MT5 complète aurait échoué au
  premier essai. Corrigé, avec le piège **K11** (avant : RATÉ).
- **K10** : chaque nom et chaque numéro de piège une seule fois ; `noms_declares` refuse un doublon.
- F12 : point 6.1. L'attente fixe de 1,1 s de G28 est remplacée par « attendre que la seconde ait changé ».

## 6. Restes du contrôle avancé

1. **F12** : fabrique refaite comme celle de G26 ; les douze tricheries restent. Avant : RATÉ.
2. **Périodes figées (D108)** : `periodes_jugees.json` est un juge gelé (K1 ratait sans cela). Nouvelle ligne « Périodes jugées », jamais
   négociable : tours, champion, classement, pièces. Un indice dont les données commencent après le début du protocole long n'a que le court.
   La machine à boucles refuse aussi : la première liste d'une étape sur une autre fenêtre n'est pas jugée. F46 (avant RATÉ), G41
   (RATÉ, 0 refus sur 5 avant, attrapé après).
3. **Journal des essais raccourci** : chaque tour garde `nb_essais_lus` ; plus petit ensuite → `JournalAbime`. La machine n'ouvre ni ne ferme, et
   `comparer.py` rend `panne: true`, « indeterminee », code 4. F47 (avant : « candidat », RATÉ).
4. **Familles du défi (D109)** : comptées par groupes, jamais plus que `meme_nom`. Une famille non rangée n'ajoute rien et est affichée.
   G42 (RATÉ, 0 sur 6 avant, attrapé après).
5. **Un tour dit ses essais (D110)** : le rapport de chaque tour jugé, et du tout premier départ, dit `essais` (ou `n_reglages_essayes`) ; sinon la
   somme de ceux de ses bancs. Le compteur doit en porter au moins autant sous ce tour. G43 (RATÉ, 3 sur 6 avant, attrapé après).
6. **Frais durs rejoués (D111)** : `verdict_final` rejoue les décisions au spread × 1,5 et refuse une liste présentée différente. G36 :
   sans ce rejeu (variante fautive), la liste décalée d'un quart de spread rend « VALIDÉ », code 0 (RATÉ).
7. **Verdict relu (T205)** : toutes les pièces, dont `temoins.json`, sont comparées au registre, et le verdict refait au verdict inscrit. G35
   (RATÉ avec l'ancienne comparaison).
8. **Moteurs (D112)** : heure limite absente, vide ou infinie, et prix ou demi-spread vides ou infinis : même refus dans les deux moteurs. C12
   : 6 refus sur 20 avant (RATÉ), 20 sur 20 après. Vitesse, même banc :

| | avant | après |
|---|---|---|
| 2,6 M secondes, 300 ordres | 6,2 ms | 12 ms |
| 2,6 M secondes, 20 000 ordres | 52 à 57 ms | 53 à 62 ms |
| 20 M secondes | 98 ms | 143 à 154 ms |
| moteur au tick, deux tailles | 6 ; 41 ms | 9 à 10 ; 38 à 45 ms |
| un tirage du témoin | 3,7 à 4,3 ms | 1,9 à 2,0 ms |

   **La vitesse a donc changé** pour un appel isolé avec peu d'ordres : relire les colonnes de prix coûte 6 ms par 2,6 millions de secondes. Qui simule
   en boucle le même marché appelle une fois `moteur.exiger_marche(m)`, puis `simuler(..., marche_verifie=True)` : le témoin le fait et va deux fois plus vite.

9. **Import (D113)** : un crochet d'audit a noté tout ce que l'import de chaque juge ouvre, liste ou lance : rien d'autre que les fichiers Python et
   leurs dossiers. Un seul import neuf en tête d'un juge : `site` dans `reproduire.py`. Famille I relancée en entier (point 7).
10. **Autres restes de l'annexe**, une ligne chacun :

| Remarque | État |
|---|---|
| A03 | fermé, point 4 (I32) |
| A04 | fermé, point 1 (G38) |
| A06 | fermé, point 4 (E8) |
| A09, N106, M09 | fermés par « quater » (regards groupés par champion) ; E4, E9 et E11 passent |
| A18, N109 | fermés, point 4 |
| N107, M10 | fermés par « quater » et point 3 (G37) ; reste la limite des agitations extrêmes fabriquées, écrite dans `restes_controle_avance.md` |
| T110 | compte fermé par « quater » ; 52 à 55 % de risque après dix candidats : limite écrite |
| M01 à M04, M08, M20, P1 à P4, P9 | famille D relancée en entier : point 7 |
| S02, S10, S14 | fermés par « quater » (levier et indice dans chaque juge ; A47) |
| S04 | (2) fermé, K9 ; (3) par « quater » ; (1) réduit par D110, reste une limite : voir T106 |
| S05 | fermé, points 3 et 4 |
| S06, T108 | fermés côté porte, point 2 (G45) ; `comparer` seul : limite écrite dans son en-tête |
| S07, T109 | limite écrite (`compteur.md`), portée par le rejeu au tick |
| S12 | limite écrite et mesurée (`compteur.md`) |
| S15 | `variantes_d_origine` : fermé, point 2 ; queues très épaisses : limite écrite (`pieces.md`) |
| S21 | limite écrite (en-tête de `comparer.py`), fermée par la porte (I5, I20) |
| S22 | fermé, point 2 (F48) |
| A01, T206, T106 | fermés pour ce qui passe par un tour ou un rapport (D110, G43) ; des listes notées hors de tout tour et tues restent invisibles : limite, notice de la porte |
| A07 | limite écrite (`pieces.md`) |
| A08 | limite écrite (`boucles.md`) |
| A11 | le gel vient après cette passe |
| A14 | limite écrite (`portes.md`) |
| A16 | choix écrit (`boucles.md`) |
| A17 | limite écrite (`boucles.md`) |
| N04 | choix D058 ; la relecture par les liens reprouve en plus la « limite atteinte » |
| T102 | limite écrite (`compteur.md`) |
| T104 | limite écrite (`interdits.md`) |
| T111, T204 | limite écrite, D103 : les nombres du code sont affichés pour être relus |
| T113 | limite D060 |
| T114 | prudence, pas un faux progrès : limite écrite (`compteur.md`) |
| M07 | limite D063 ; calibrage à refaire : en tête de ce rapport |
| M16 | `calibrage_moteur_trous.json` à retirer avec le nouveau calibrage (chef de projet) |

## 6 bis. Restes de « quater »

- **Indice et levier** : ligne nouvelle, jamais négociable. Champion d'`etat.json`, tour couronné, chaque tour jugé, rapports du témoin, de la causalité,
  du rejeu au tick et de la stabilité portent leur indice et le levier que le compte y donne. Un tour sur un autre indice garde le sien. G44
  (RATÉ, 0 sur 5 avant, attrapé après).
- `frais_durs` : `score.calculer(table_durs, periode, levier_max=levier, spread_x=FACTEUR_FRAIS_DURS)`. Le point 3 est donc fini.

## 7. Toutes les familles (avant la contre-vérification)

Lancées une par une sur un clone du commit 6e81f6f (aucun fichier de `outils/` ni de `labo/` n'a changé depuis). Machine partagée : les durées varient.

| Famille | A | B | C | D | E | F | G | H | I | J | K |
|---|---|---|---|---|---|---|---|---|---|---|---|
| attrapés | 49/49 | 27/27 | 23/23 | 48/48 | 10/11 | 48/48 | 45/45 | 1/1 | 32/32 | 28/28 | 11/11 |
| secondes | 14 | 758 | 9 | 810 | 19 | 105 | 527 | 2 | 460 | 19 | 123 |

322 pièges sur 323. Seul E2 rate, comme prévu : `donnees/scelle` n'est pas dans cet espace. A, E, F, H et J ont tourné en entier une fois de plus sur un
code voisin, G par morceaux, avec le même résultat ; la batterie d'un seul tenant n'a pas été lancée deux fois (consigne : chef de projet).

## Après la contre-vérification

Rapport lu : celui du contre-vérificateur de « derniere », et celui de « quater ». « avant » = le code réuni (5b303b8), sur une copie jetable.

**6 bis.4 : FAIT.** La tête finale de `corr/quater` (15642da) est réunie. Rien d'autre à en tirer pour les portes et le verdict final : ses pièges
passent avec les nôtres.

| Défaut | Correction | Piège | avant | après |
|---|---|---|---|---|
| D1 étape 2, témoin et classement excusés ensemble | la limite est refusée quand ces deux lignes sont fausses : le classement remplace la condition des deux indices | G38 | RATÉ (ce cas passait) | attrapé |
| D2 indice à historique long jugé sur le seul protocole court | la machine et la porte refusent la fenêtre courte à cet indice, sauf face à un champion à historique court ; score long obligatoire au classement | F46, G41 | F46 RATÉ ; G41 RATÉ, 5 refus sur 11 | attrapés, 11 sur 11 |
| D3 relances à plusieurs processus refusées | chaque relance a sa propre mémoire partagée, vide ; à défaut, seuls ses propres sémaphores sont lisibles | I33 | RATÉ | attrapé |
| D4 essais notés pendant le tour puis effacés | `rapports/essais/temoin.json` garde la taille et l'empreinte du journal ; un journal qui ne prolonge pas son témoin est « abîmé » | F49 | RATÉ | attrapé |
| D5 ancien rapport de qualité à l'empreinte recopiée | il doit dire `mois_a_mesurer`, égal aux mois de recherche, ce que l'ancien ne dit pas | G20 | RATÉ, 23 refus sur 25 | 25 sur 25 |
| D6 familles comptées selon l'ordre des tours | union des groupes et des mêmes noms, sans ordre | G42 | RATÉ, 6 sur 7 | 7 sur 7 |
| D7 appel isolé plus lent | gardé, par décision : voir dessous | — | — | — |
| D8 autres voies vers un résultat tout fait | filtre du noyau : plus aucun appel réseau, ni socket Unix, ni mémoire ou file partagée entre programmes ; liste blanche de variables d'environnement | I33 | RATÉ (1 voie fermée sur 7) | attrapé |
| D9 numéro de ligne inventé, pièces inventées | lignes de 1 à 10, une fois chacune ; les pièces sont relues dans le dossier de l'épreuve | E8 | RATÉ | attrapé |
| D10 phrase qui nie la limite | phrase exacte exigée, toute autre refusée en tête | G40 | RATÉ, 4 refus sur 8 | 8 sur 8 |
| D11 « essais : 0,5 » | entier exigé | G43 | RATÉ, 6 sur 8 | 8 sur 8 |
| D12 ordres ou ticks illisibles | heure, sens, objectif, stop, durée ou nombre de ticks vides, heure limite ou durée hors de portée : même refus dans les deux moteurs | C12 | RATÉ, 20 refus sur 31 | 31 sur 31 |

**Trouvé en plus** : un rapport de causalité honnête fermait la porte des essais (son champ `n_coupes` était lu comme un banc non inscrit). Corrigé, cas ajouté à G43.

**Piège réécrit** : F46 consacrait la faute D2 (il attendait qu'un indice à historique long passe sur la fenêtre courte). Il attend maintenant un refus.

**D7, décision.** Le contrôle lit six colonnes. Mesuré sans lui, sur le même banc : 0,5 ms par appel pour 2,6 millions de secondes, contre 7 à 8 ms avec, car il
faut lire toute la mémoire une fois. Aucune écriture essayée (somme, maximum, produit) n'est nettement plus rapide que la somme déjà utilisée. Le retirer
laisserait passer un prix vide ; il reste. Qui rejoue le même marché le contrôle une fois (`exiger_marche`), puis passe `marche_verifie=True` et ne paie plus rien.

**Pièges que le contre-vérificateur n'avait pas pu essayer sur le code d'avant** : G35 rate avec l'ancienne comparaison des pièces, G37 rate avec
`verdict_final.py` de 3a9f494, et G40 rate (4 refus sur 8).

**Limites nouvelles**
- Le journal des essais **et** son témoin remis ensemble à un ancien état ne se voient pas tout de suite, sauf si le total passe sous celui qu'un tour a gardé.
- Réunir deux branches qui ont chacune des essais : garder un journal et son témoin, puis ajouter les lignes nouvelles de l’autre à la fin : le journal prolonge alors son témoin.
- `multiprocessing.Manager` (socket Unix) est refusé dans une relance ; `Pool`, `Process` et les sémaphores passent.
- Hors x86_64 et aarch64, le filtre n'existe pas : la relance est refusée.
- Un indice à historique long qui bat un champion à historique court sur la fenêtre courte devra être rejugé sur la longue pour que la porte s'ouvre.
- Un tour annoncé sur un second indice : la porte ne prouve pas que sa liste vient des prix de cet indice (dit plus bas aussi).
- Un `sens` autre que +1 ou −1 n'est refusé que par le rejeu au tick, pas par les moteurs.

**Changements d'interface en plus** : `boucle.refus_de_fenetre(periode, indice, racine, compare_a)` ; un tour porte `temoin_des_essais` ; `essais.temoin()` et
`rapports/essais/temoin.json` (à enregistrer dans git avec le journal) ; `reproduire` : champ `memoire_partagee` au rapport ; `essais` d'un rapport de tour : entier ;
`qualite_donnees.json` : `mois_a_mesurer` obligatoire ; `scelle.inscrire_verdict(..., dossier)` ; `moteur_ticks.colonne_ordres`.

**Familles, sur un dépôt jetable** (049970d pour A, E, F, H, J, K ; c233d57 pour les autres, seul un piège, G41, y change) ; durées sans l'attente du verrou :

| Famille | A | B | C | D | E | F | G | H | I | J | K |
|---|---|---|---|---|---|---|---|---|---|---|---|
| attrapés | 49/49 | 27/27 | 23/23 | 48/48 | 10/11 | 49/49 | 45/45 | 1/1 | 33/33 | 28/28 | 11/11 |
| secondes | 10 | 1038 | 10 | 792 | 17 | 93 | 830 | 2 | 766 | 12 | 91 |

324 pièges sur 325. Seul E2 rate, comme prévu (`donnees/scelle` absent de cet espace). D avait été coupée par un redémarrage de la machine : le compte est celui de sa relance entière.

## Changements d'interface

- `limite_atteinte.json` : la ligne du témoin peut figurer dans `lignes`.
- `defi.json` : champ `familles` **obligatoire**, `[{"groupe", "noms", "raison"}]`.
- Rapport de tour jugé : `essais` (entier ≥ 1) au premier niveau.
- Pièces chiffrées (`reserve.json`, …) : champ `periode`, égal à celui du champion.
- `porte_N.json` : `limite_atteinte.indices`, une `mention` par ligne excusée ; lignes nouvelles « Tours tels qu'à leur ouverture, juges lancés par la
  machine », « Périodes jugées : les fenêtres fixées d'avance », « Indice et levier du champion, des tours jugés et de leurs rapports ».
- `porte._familles(tours, n, racine)`, `_alternatives(n, racine)`, `_ligne_plateau(n, racine)`, `_essais_inscrits(n, d, racine)`.
- `verifier_livraison.verifier` rend `lignes_excusees` ; `_verdict_ecrit(texte, calcule, {étape: lignes})`.
- `verdict_final` : `lignes_excusees(racine)` et le champ du même nom ; `liste_aux_frais_durs(marche, ordres, fraction, parametres_moteur)`.
- `scelle.inscrire_verdict(empreinte_table, verdict, pieces, lignes_fausses, dossier)` : `dossier` de l'épreuve exigé à la première inscription ; le registre porte `jugement`.
- `temoin.juger_fichiers(..., n_variantes, variantes_d_origine=0)` ; le rapport porte `variantes_d_origine`, et `n_variantes` est la somme.
- `essais` : `total_inscrit()`, `exiger_rien_perdu()`, `variantes_d_origine(etape, empreinte, sharpe, jours)`, `dans_le_banc` (avait un tiret bas).
- `comparer` : `panne: true` et code 4 quand rien n'a pu être comparé.
- `boucle` : `protocoles`, `protocole_de`, `historique_court`, `refus_de_fenetre` ; un tour porte `nb_essais_lus`.
- `reproduire` : `lectures_permises` par fichier ; une relance n'a plus ni réseau ni lecture hors du projet.
- `moteur.exiger_marche(marche)`, `moteur.simuler(..., marche_verifie=False)` ; `moteur_ticks.heures_limites`, `exiger_finis`.
- `verif_moteur.py` : code 4 et « REFUS » sur un mois absent.
- `empreintes.JUGES` : `labo/config/periodes_jugees.json` en plus.

## À faire ailleurs

**Banc de l'étape 2** (`labo/banc/`, sans quoi la porte 2 restera fermée) :
- ouvrir chaque tour avec `--indice` (D114) ; écrire `essais` au premier niveau du rapport de tour, égal à ce que le compteur porte sous ce tour ;
- écrire `familles` dans `defi.json` ; lire les dates dans `labo/config/periodes_jugees.json` ;
- pour chaque indice à historique long : `table_long`, `score_long` et `verdict_long` **obligatoires** dans `classement.json` (D2) ;
- `labo/banc/essais_banc.py`, branche `etape2/porte` : là où le banc retire des lignes du journal dans son bac à sable, refaire ou retirer aussi
  `rapports/essais/temoin.json`, sinon le journal est dit abîmé (D4) ;
- pour NETH25, SPN35 et CHINAH : protocole court seulement, donc ni `table_long`, ni `score_long`, ni `verdict_long` dans `classement.json` ;
- annoncer les reculs (`mesures_en_recul`, `reculs_acceptes`) **avant** de voir la liste au banc : après, l'annonce ne vaut plus ;
- inscrire les Sharpe des bancs avec `jours` et en précision entière ; des relances qui ne lisent que le projet et `donnees/`.

**Étapes 3 à 8** : `periode` dans chaque pièce chiffrée ; pour une « limite atteinte » sur le témoin, un tour jugé sur un second indice.

**Étapes 9 à 11** : `VERDICT.md`, avant le premier sous-titre, une phrase **exacte** par étape, seule dans son paragraphe ou son point de liste :
« Étape 5 passée par « limite atteinte », lignes excusées : 2. Plateau ; … » (`verdict_final.py` l'affiche toute prête). Toute autre phrase
de tête qui parle de « limite atteinte » fait refuser la livraison : les explications vont dans le détail.

**Chef de projet** : refaire les pièces dites en tête ; `docs/` : nombre de juges.

## Décisions à noter

1. Un témoin qui n'a pas pu juger, ou contredit par son rapport posé, ne s'excuse pas par « limite atteinte ».
2. Une relance de reproductibilité n'a ni réseau, ni lecture hors du projet ; un système sans Landlock donne un refus.
3. La toute première liste (point de départ de l'étape 2) dit aussi ses essais et se juge sur une fenêtre fixée d'avance.
4. La fenêtre longue est refusée à un indice dont le premier mois de données suit le début du protocole : lu sur les noms des fichiers.

## Limites, et ce qui n'est pas prouvé

- Une relance peut encore lire un résultat rangé exprès parmi les fichiers du système ou des paquets de Python, le porter dans son code, ou le trouver
  dans le projet sous une autre forme (notice de `reproduire.py`).
- La ligne du nombre d'essais (Deflated Sharpe) de la porte utilise le compte de l'étape, pas `variantes_d_origine` : non demandé, non changé.
- L'indice d'un tour est celui annoncé à son ouverture ; la porte contrôle le levier, pas que les prix de la liste viennent de cet indice (le champion, lui,
  est rejoué sur son marché).
- G38 et G39 reposent sur le substitut du témoin dit plus haut.
- Le classement fabriqué n'a qu'un vrai marché ; les autres indices y sont des noms et un mois vide.
- Les nouvelles pièces de l'étape 1 n'ont pas été refaites ici, et la vérification MT5 complète n'a pas été lancée avec le moteur corrigé.
- **Écart à signaler** : en essayant à la main la commande de `verif_mt5.py` dans une copie jetable, MetaEditor a compilé une fois un programme (41 s,
  arrêt sur la contre-épreuve cassée). La mission l'interdisait ; rien n'a été écrit dans le projet, et le piège K9 s'arrête avant tout appel à MT5.
