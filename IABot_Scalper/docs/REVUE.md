# Revue indépendante — IABot_Scalper (phase 7)

Ce document dit qui a relu quoi, ce qui a été trouvé, ce qui a été corrigé, et comment les corrections ont été
vérifiées. Trois revues indépendantes se sont succédé : la première sur la v2.01 de l'EA, ses outils et ses
documents (corrections : v2.02, §2 à §4) ; la seconde sur la v2.02 (corrections : v2.03, §5) ; la troisième sur
les changements de la v2.03 (corrections dans la v2.03 finale, §6). Les corrections de la troisième revue ont été
relues par une vérification ciblée (§7), et les corrections de celle-ci par une contre-vérification adversariale
(§8). Le §9 donne les vérifications finales, le §10 ce que ces revues n'ont pas pu vérifier.

## 0. En bref

**Les trois revues et les deux vérifications.**

| Revue | Version relue | Relecteurs | Constats distincts | Bloquants | Importants | Mineurs | Corrigés |
|---|---|---|---|---|---|---|---|
| Première (§2-§4) | v2.01 | 5 + vérificateurs | 34 | 2 | 8 | 24 | tous (v2.02) |
| Seconde (§5) | v2.02 | 4 + 4 vérificateurs | 25 | 1 | 10 | 14 | tous (v2.03) |
| Troisième (§6) | v2.03 (diff) | 4 + 4 vérificateurs | 14 | 1 | 4 | 9 | tous (v2.03 finale) |
| Vérification ciblée (§7) | corrections de la troisième revue | 3 + 3 vérificateurs | 10 | 0 | 3 | 7 | tous (v2.03 finale) |
| Contre-vérification (§8) | corrections du §7 | 3 + 3 vérificateurs | 11 | 0 | 1 | 10 | 10 sur 11 (RS-5 non retenu, §8.2) |

- La troisième revue compte 15 constats, dont un doublon (CV-3 et TH-3) : 14 distincts. Le bloquant (TH-1) était un
  défaut ancien : pendant l'arrêt de sécurité, une position sans stop n'avait plus de sortie d'urgence.
- Après la vérification ciblée, une référence du solde enregistrée remplace l'heuristique de la troisième revue, et
  la sortie d'urgence est contrôlée à chaque cotation. La contre-vérification a trouvé un important (RS-1 : dépôts
  et retraits faits pendant une attente de 24 heures jamais reportés sur le pic), corrigé.
- **Aucune correction ne change un trade** : les trades de C6, C8 et C10 de 2008 à 2025 sont identiques octet pour
  octet de la v2.00 à la v2.03 finale (§9).

**Première revue (v2.01).**

- **5 relecteurs sans contexte**, un par axe : exécution des ordres, horloge et calendrier, compilation MetaEditor,
  méthode de recherche, outils et documents.
- **45 constats bruts, 34 après fusion des doublons.** Tous ont ensuite été soumis à une vérification contradictoire.
  Aucun n'a été réfuté : 32 sont confirmés, 2 restent incertains.
- **Gravité : 2 bloquants, 8 importants, 24 mineurs.**
- **Les 2 bloquants et les 8 importants sont corrigés** dans l'EA v2.02, dans les outils ou dans les documents.
  Les 24 mineurs le sont aussi. Pour les 2 incertains, qu'aucune modification du code ne peut régler, les documents
  donnent désormais les chiffres.
- **Le verdict de la stratégie ne change pas : NON VALIDÉ.** Il s'aggrave même légèrement. Une fois corrigé de la
  dépendance entre trades, le t de l'espérance tombe de 2,53 à 1,79 : 5 portes sur 11 échouent au lieu de 4
  (`docs/VALIDATION.md` §3).
- **Limite principale, pour les trois revues :** ni les revues ni les corrections n'ont pu être faites dans
  MetaEditor ou MetaTrader 5, absents de cet environnement. Tout a été vérifié dans l'émulateur MQL5 du projet (`tools/mql5emu`). La compilation réelle
  et le test de fumée dans MT5 restent à faire par l'utilisateur (`docs/GUIDE_INSTALLATION.md` §3-4).

## 1. Méthode

**Relecteurs.** Chaque relecteur a reçu le code, la checklist « zéro erreur » de la méthode (`docs/REGLES.md`) et la
liste noire des pièges. Il n'a reçu ni mon raisonnement ni mes conclusions. Chacun travaillait en lecture seule, sur
des copies, sans aucune donnée de prix postérieure au 30/11/2025 (règle du holdout).

| Axe | Ce qui était relu |
|---|---|
| Exécution | Ordres, codes retour, volumes, marge, stops, positions, redémarrage, garde-fous, export |
| Horloge | Fuseaux, heures d'été, semaines de décalage, jours BCE et TARGET, calendrier MT5, rollover |
| MetaEditor | Compilation : types, signatures, constantes, conversions, encodage, `.set` |
| Recherche | Anticipation, holdout, coûts, statistiques (t, DSR, Monte Carlo), cohérence avec le préenregistrement |
| Outils et documents | `surveillance.py`, `validation.py`, `genere_sets.py`, chiffres cités dans les documents |

**Exigence de preuve.** Chaque constat devait citer le fichier et la ligne, décrire un scénario d'échec et apporter
une preuve : lecture du code, et le plus souvent une reproduction dans l'émulateur ou en Python.

**Provenance des chiffres.** Les chiffres tirés des essais des relecteurs et des vérificateurs (reproduction d'un
défaut, contrôle refait sur une copie de l'EA) ne sont pas archivés dans le dépôt, sauf mention contraire. Les
chiffres des scénarios viennent des sorties archivées (`reports/fumee/`, `reports/parite/`), parfois par un calcul
qui est alors indiqué. Les sorties des versions précédentes restent dans l'historique git de ces fichiers, comme le
T37 de la troisième revue (commit 04e7041).

**Vérification contradictoire.** Trois vérificateurs ont ensuite tenté de réfuter chaque constat en relançant les
reproductions. Chacun a rendu un verdict (confirmé, réfuté ou incertain) et réévalué la gravité. Aucune gravité n'a
été modifiée.

**Doublons fusionnés (11).** metaeditor-2 → execution-1 ; execution-11 → execution-2 ; execution-8 et metaeditor-1 →
execution-3 ; metaeditor-3 → execution-5 ; metaeditor-4 et outils_docs-2 → execution-6 ; outils_docs-9 →
execution-12 ; outils_docs-8 → horloge-6 ; outils_docs-6 → outils_docs-5 ; outils_docs-13 → outils_docs-7.
Deux paires décrivent la même cause vue depuis deux axes, mais avaient été gardées séparément :
- execution-1 et outils_docs-1 (journaux mélangés) ;
- execution-6 et horloge-1 (retrait de l'EA).

**Gravité.**
- **Bloquant :** fausse une décision de l'utilisateur ou expose le compte sans qu'il le sache.
- **Important :** défaut réel aux conséquences limitées, ou qui n'apparaît que dans une situation plausible mais
  rare.
- **Mineur :** imprécision, cas marginal ou défaut de documentation.

## 2. Première revue (v2.01) : constats et corrections

Les scénarios T1 à T22 cités sont ceux de `reports/fumee/scenarios_v202.sh`. Leurs résultats sont dans
`reports/fumee/scenarios_v202.txt`. Ils sont rejoués sur la v2.03 finale (`reports/fumee/scenarios_v203.sh`) et
résumés dans `reports/fumee/LISEZMOI.md` §3.

### 2.1 Bloquants

| Id | Constat | Correction (v2.02) |
|---|---|---|
| execution-1 | Le backtest MT5 et la démo écrivaient leur journal et leur export sous le même nom, dans le même dossier commun. Le journal de la démo commençait donc par les lignes du backtest, et `surveillance.py` mesurait un coût d'exécution dilué. Reproduit dans l'émulateur : avec le journal mélangé, le coût mesuré valait 0,80 pb et le verdict « rien à signaler » ; avec le seul journal de la démo, 1,20 pb et « ARRETER ». Le critère d'arrêt n° 1 était masqué. | **EA :** fichiers séparés, `IABot_Scalper_<symbole>_<magic>_tester_*.csv` dans le testeur, `..._<login>_*.csv` en réel (un jeu de fichiers par compte). **`surveillance.py` :** ne garde que les lignes du journal comprises dans la période de l'export ; des lignes plus anciennes donnent une anomalie (code 2). Scénario T1. |
| outils_docs-1 | Même cause, vue depuis l'outil de suivi : le journal du backtest se mélange à celui de la démo et cache un coût réel trop élevé. | Même correction. |

### 2.2 Importants

| Id | Constat | Correction (v2.02) |
|---|---|---|
| execution-2 | Après un arrêt de sécurité, une fermeture d'urgence qui échouait n'était jamais retentée. La position n'était même plus fermée à 14:00. | La fermeture est retentée chaque minute jusqu'à la disparition de la position, avec une notification par heure. La position reste suivie, stop compris. Scénario T4 : 4 échecs (requotes), puis fermeture. |
| execution-3 | Une position était rattachée à l'EA par son seul commentaire. Une position non reconnue (commentaire tronqué ou modifié par le courtier) n'était jamais fermée à l'heure, et l'EA en rouvrait une chaque jour. | À chaque barre, toute position de l'EA (magic et symbole) non suivie est rattachée à son module : par son commentaire, sinon par son heure d'ouverture (30 min au plus). À défaut, elle est fermée dès qu'elle atteint la durée minimale. Lignes REPRISE au journal. Scénarios T17 et T18. |
| execution-4 | Un retrait d'argent comptait comme une perte. En profil Prudent, retirer 10 % du compte déclenchait l'arrêt définitif. Une entrée trop près de la limite pouvait aussi déclencher l'arrêt et une fermeture d'urgence avant 5 minutes, contraire au contrat de Fusion. | Les dépôts et retraits décalent le pic (ligne SOLDE). En réel, un dépassement doit se confirmer pendant 30 s (ligne ATTENTION). Si la marge restante avant l'arrêt ne couvre plus le risque d'un trade, l'EA s'arrête par précaution au lieu d'entrer. L'arrêt ne ferme jamais une position de moins de 330 s, sauf la sortie d'urgence d'une position sans stop (v2.03, §6, TH-1) ; le stop la protège entre-temps. Scénarios T3, T4, T15 et T19. |
| execution-5 | L'arrêt définitif et le pic n'étaient pas durables : les variables globales n'étaient jamais forcées sur disque, MT5 les efface après 4 semaines sans accès, et leur clé était commune à tous les comptes du terminal. | Écriture forcée sur disque après chaque mise à jour. Copie dans un fichier d'état (`..._etat.csv`), relu si les variables globales manquent. Clé propre au compte, au symbole et au magic. Scénarios T21 (arrêt retrouvé depuis le fichier) et T22 (réarmement). |
| execution-6 | Le guide et la surveillance affirmaient que retirer l'EA, ou couper Algo Trading, fermait la position à 14:00. C'est faux : la position reste ouverte avec son stop. | Documents corrigés (`GUIDE_INSTALLATION.md` §7, `SURVEILLANCE.md` §5) : attendre la ligne SORTIE, ou fermer à la main après 5 min 30. L'EA envoie une notification s'il est retiré alors qu'une position est ouverte. Scénarios T2 et T9. |
| horloge-1 | Même constat, trouvé par l'axe horloge. | Même correction. |
| recherche-1 | Les rééchantillonnages tiraient les trades un par un (t, DSR, Monte Carlo, bandes des profils et de la surveillance). Or les R de C6 sont dépendants dans le temps : les bonnes et les mauvaises périodes durent. | Bootstrap circulaire par blocs de 60 trades dans `validation.py` et `surveillance.py`, et t de Newey-West à 60 retards. Tous les chiffres ont été recalculés : t de 2,53 à 1,79 (porte échouée), drawdown p95 de 6,5 % à 10,4 % (10,6 % sans trade sauté, §5), bandes de surveillance élargies. |
| outils_docs-3 | Avec des tirages indépendants, les bandes de drawdown étaient trop étroites et les fausses alertes sous-estimées ; la référence déclenchait elle-même 3 règles d'arrêt. | Calibration refaite par blocs. Taux de fausse alerte et de détection publiés par horizon (`SURVEILLANCE.md` §3). Reste un fait gênant, désormais écrit : la référence émulée déclenche encore la règle du PF sur 40 trades, au 120e trade. |

### 2.3 Mineurs

| Id | Constat | Correction (v2.02) |
|---|---|---|
| execution-7 | Une clôture était tenue pour faite sans vérifier que la position avait disparu (exécution partielle, ordre seulement placé). | Clôture tenue pour faite seulement si la position a disparu ou si tout le volume est exécuté. Sinon, ligne SORTIE_EN_ATTENTE ou SORTIE_PARTIELLE, et nouvel essai à la barre suivante. |
| execution-9 | Sur un compte netting, l'EA ignorait les positions manuelles ou celles d'autres EA, et se compensait avec elles. | En netting, aucune entrée si une position, quelle qu'elle soit, est déjà ouverte sur le symbole (REFUS). Scénario T6. |
| execution-10 | Deux instances avec le même magic n'étaient pas détectées, alors que les trois profils `.set` partagent le même magic. | Verrou par compte, symbole et magic, considéré comme abandonné au bout de 180 s sans signe de vie. Une seconde instance reste passive, sans ordre, et prévient (ligne VERROU). Scénario T8. |
| execution-12 | Le garde-fou de perte du jour ne pouvait jamais jouer avec les réglages livrés, et le profil Dynamique était à 3 % au lieu des 2 % de la SPEC. | 2 % pour les trois profils (`.set` régénérés). Les documents précisent que ce garde-fou ne joue jamais pour C6 (un trade par jour, risque de 1 % au plus). |
| horloge-2 | L'horloge du serveur n'était contrôlée qu'une fois, au démarrage, et l'écart n'était qu'affiché. | Contrôle avant chaque entrée. En cas d'écart : refus d'entrer, ligne REFUS et notification. Scénario T12. |
| horloge-3 | La fin de la liste des dates BCE n'était signalée qu'au démarrage en réel, jamais dans le testeur. | Contrôle quotidien en réel, avec une notification par lancement de l'EA. Message dans le testeur au premier jour après la liste. |
| horloge-4 | Une date mal écrite dans InpEcbExtraDates était perdue ou décalée sans avertissement. | Lecture stricte (AAAA.MM.JJ, date réelle). Sinon, l'EA refuse de démarrer, et chaque date ajoutée est affichée. Scénario T11. |
| horloge-5 | Sans barre à 13:45, l'entrée était sautée sans laisser de trace. | Ligne REFUS « entrée manquée » si l'entrée n'a pas eu lieu dans les 15 minutes. Scénario T13 (04/12/2019). |
| horloge-6 | Les semaines de décalage horaire étaient décrites comme « mi-mars et fin octobre ». Or des entrées à 15:45 serveur tombent aussi début novembre. | Documents corrigés : du 2e au dernier dimanche de mars, et du dernier dimanche d'octobre au 1er dimanche de novembre. Scénario T14. |
| horloge-7 | La SPEC indiquait les mauvaises semaines pour la règle « pas d'ordre à 08:30 New York » de C8. | SPEC corrigée. |
| horloge-8 | La SPEC citait un fuseau « UTC » qui n'existe pas dans l'EA. | SPEC corrigée : « heure du serveur ». |
| horloge-9 *(incertain)* | La garde des 330 s ne couvre pas les sorties au stop : 9 positions de moins de 5 minutes sur 2008-2025. | Pas de correction possible dans le code : supprimer le stop est interdit. Les chiffres sont écrits dans le GUIDE (encadré) et la SPEC : 10 trades sur 5 037 en 2005-2025, 2 sur 1 444 en 2020-2025. Le point est à poser à Fusion dans la demande d'accord écrit. Incertain, car le contrat ne dit pas clairement si une sortie au stop compte. |
| recherche-2 *(incertain)* | Le DSR est optimiste : la variance des Sharpe des essais est fixée à 1/(T−1), et le nombre d'essais ne compte pas les points de voisinage. | Sensibilité publiée (`VALIDATION.md` §3) : DSR de 0,38 avec 245 essais ; résultat très dépendant de la variance retenue. La porte échoue dans tous les cas, donc le verdict ne change pas. |
| recherche-3 | L'expérience naturelle D5 était jugée sur un t net de coûts, ce qui surévalue la force de la preuve causale. | Documents corrigés avec le t brut : −5,1 (Newey-West −4,4) sur 2008-2025, −2,5 (−2,2) sur 2020-2025. La conclusion tient, avec une force moindre. |
| recherche-4 | Les documents affirmaient que les prix du holdout n'avaient « jamais été chargés ». En réalité, le chargeur les lisait en mémoire puis les écartait avant tout calcul. | `data.load_oanda` ne lit plus aucun fichier du holdout sans autorisation explicite (test ajouté). C6 recalculé avec ce chargeur : 5 037 trades identiques octet pour octet. Documents corrigés ; le préenregistrement est annoté, sans modifier les engagements. |
| recherche-5 | Un test échouait en permanence depuis la mesure du holdout : il exigeait qu'aucun holdout n'existe. | Le test vérifie désormais que la garde voit le holdout déjà mesuré. |
| recherche-6 | La porte du holdout est peu puissante, et des conclusions étaient tirées d'estimations ponctuelles. | `VALIDATION.md` §7 : intervalle de l'effet brut (−0,45 à +1,07 pb). Sans aucun avantage, la porte passerait environ 28 % du temps. Recommandations ajoutées pour un futur holdout. |
| outils_docs-4 | La plupart des erreurs de lecture de `surveillance.py` sortaient en code 1 (« critère atteint ») ou 0 (« rien à signaler »), pas en 2. | Erreurs de lecture, fichiers inattendus (colonnes absentes, fichiers inversés) et anomalies sortent en code 2. Le code 1 reste prioritaire. |
| outils_docs-5 | La commission en pb était fausse si le compte n'était pas en USD. | Option `--devise-compte` (USD ou EUR). |
| outils_docs-7 | Avec des trades sans risque initial connu (risk_money), le drawdown de tout l'historique était comparé au p99 d'un petit nombre de trades. | Drawdown comparé après chaque trade au p99 du même nombre de trades, tous comptés. Au-delà de 10 % de trades sans risque initial : anomalie (code 2). |
| outils_docs-10 | La SPEC renvoyait à une revalidation trimestrielle que SURVEILLANCE ne décrivait pas. | `SURVEILLANCE.md` §2.4 : procédure trimestrielle, sur l'export cumulé. |
| outils_docs-11 | L'avertissement « fin de la liste BCE dans 60 jours » n'était émis qu'au démarrage de l'EA. | Contrôle quotidien (voir horloge-3). |
| outils_docs-12 | Le guide ne disait pas que le stop peut fermer une position en moins de 5 minutes. | Encadré chiffré dans le GUIDE (voir horloge-9). |
| outils_docs-14 | Les documents renvoyaient à `docs/RAPPORT_FINAL.md`, qui n'existait pas encore. | Rapport écrit. |

## 3. Première revue : ce que les relecteurs ont vérifié et trouvé juste

Une revue utile dit aussi ce qui tient. Principaux contrôles sans constat :

**Exécution.**
- Compilation dans l'émulateur : lint, C++ strict, version optimisée, sanitizers ASan et UBSan.
- Codes retour traités. Nouvel essai seulement après requote ou changement de prix, avec un prix rafraîchi.
- Jamais de renvoi aveugle après un timeout : l'EA cherche d'abord la position.
- Remplissage FOK, puis IOC, puis RETURN. Volume arrondi au pas inférieur et borné ; lot minimum jamais forcé
  au-delà du risque prévu.
- Risque calculé sur le plus petit de l'equity et du solde, commission comprise. Marge vérifiée avant l'envoi.
- Stop envoyé avec chaque ouverture, arrondi au tick, distance minimale du courtier respectée.
- Aucune clôture volontaire avant 330 s. Reprise correcte après un redémarrage en cours de position.

**Horloge.**
- Calculs d'heure d'été identiques, heure par heure de 2000 à 2030, à la bibliothèque de référence `zoneinfo` :
  0 écart.
- Instants d'entrée identiques, pour chaque jour de 2005 à 2027, à un calcul indépendant.
- Jours fériés TARGET de 2000 à 2035 identiques à un calcul indépendant de Pâques.
- Dans le testeur, ni le calendrier ni `TimeGMT` ne sont appelés : pas d'erreur 4014.
- σ calculé sur les seuls jours précédents. Sur 2008-2025, aucune entrée hors de l'heure prévue et aucun trade un
  jour exclu.

**MetaEditor.**
- Source en ASCII pur ; 48 paramètres en 8 groupes, identiques dans les trois `.set`.
- Formats d'affichage, noms de constantes et signatures de fonctions conformes à MQL5.
- Conversions toutes explicites ; aucune division par zéro possible.

**Recherche.**
- Pas d'anticipation : σ, prix de référence du stop, fenêtres décalées du cycle 3.
- Reproduction indépendante de C6 : 5 037 trades identiques.
- Côtés bid et ask corrects. Commission retenue : le barème le plus coûteux.
- Formule du DSR vérifiée par une implémentation indépendante (0,416 avec 185 essais, 0,415 avec 187).
- WFE de 0,93 ; 7 fenêtres positives sur 12 (porte échouée). Les 11 portes ont été appliquées comme préenregistré,
  et le compte des essais (187) est cohérent.
- Avant coûts, l'effet de C6 sur 2020-2025 reste nettement significatif même avec un t robuste à la dépendance
  (3,4 en Newey-West à 60 jours). Ce qui échoue, c'est le résultat net de coûts.

**Outils et documents.**
- Tests unitaires verts ; calibration reproductible à l'identique.
- `.set` régénérés identiques octet pour octet.
- Formats d'export et de journal conformes à ce que lit `surveillance.py`. Signes du coût et de l'effet vérifiés sur
  des cas synthétiques.
- Chiffres des documents conformes aux rapports.

## 4. Vérifications après correction (v2.02)

Tout a été relancé après les corrections :

| Contrôle | Résultat | Où |
|---|---|---|
| Compilation dans l'émulateur (lint, C++ strict, ASan, UBSan) | OK ; source en ASCII pur | `tools/mql5emu/build.sh` |
| Parité : trades de C6, C8 et C10, 2008-2025 | Identiques octet pour octet à ceux de la v2.00 et de la v2.01 : les corrections ne changent aucun trade en fonctionnement normal | `reports/parite/emulateur_runs_v202.txt` |
| Scénarios T1 à T22 (pannes, redémarrages, retraits, verrou, horloge, calendrier) | Tous conformes ; code retour 0 ; 0 erreur des sanitizers | `reports/fumee/scenarios_v202.txt` |
| Test de fumée d'un mois (testeur émulé, octobre 2025) | 22 trades, 0 erreur d'ordre, fichiers `_tester` | `reports/fumee/testeur_1mois.txt` |
| Redémarrage en réel avec une position ouverte | Position reprise et fermée à l'heure ; état relu | `reports/fumee/reel_redemarrage.txt` |
| Profils `.set` chargés dans l'émulateur | 48 paramètres chacun, 22 trades chacun en octobre 2025, mêmes heures et mêmes sens ; seuls les volumes changent | `sets/` |
| `validation.py` (blocs de 60 trades, t de Newey-West) | NON VALIDE : PF 1,19 ; t 1,79 ; DSR 0,41 ; drawdown p95 10,4 % avec 10 % de trades sautés (10,6 % sans, fichier régénéré à la seconde revue, §5) | `reports/revue/validation_C6_P_oos_bloc60.txt` |
| Calibration de la surveillance par blocs | Recalculée ; tirage trade par trade conservé pour comparaison | `reports/surveillance/calibration_C6*.json` |
| Suivi de bout en bout sur la référence émulée 2020-2025 | Code 1 : la règle du PF sur 40 trades se déclenche au 120e trade (taux de fausse alerte publié) | `reports/surveillance/suivi_emulateur_2020_2025.txt` |
| C6 recalculé avec le chargeur protégé | 5 037 trades identiques octet pour octet | `reports/c2/C6_trades.csv` |
| Tests unitaires des outils | Tous verts | `outils/test_*.py` |

`validation_C6_P_oos_bloc60.txt` affiche l'alerte « commission nulle dans l'export ». Elle ne s'applique pas ici :
ce fichier vient du simulateur, dont les résultats nets incluent déjà la commission.

## 5. Seconde revue (v2.02) : constats et corrections

**Ce qui était relu.** La v2.02 entière, en partant du diff v2.01 → v2.02 de l'EA, ainsi que les outils et les
documents. La méthode est celle du §1 : 4 relecteurs sans contexte, un par axe, puis un vérificateur contradictoire
par axe.

| Axe | Ce qui était relu |
|---|---|
| Garde-fous | Pic, dépôts et retraits, arrêt de sécurité, confirmation de 30 s, réarmement, état durable |
| Positions et instances | Reprise des positions, clôtures, verrou d'instance, journal, export, notifications, deux terminaux |
| Horloge et compilation | Heures, entrée manquée, dates BCE, battement du verrou, raisons d'arrêt de MT5, avertissements de MetaEditor |
| Outils et documents | `surveillance.py`, `validation.py`, garde du holdout, chiffres et commandes des documents |

Les relecteurs ont étendu l'émulateur pour reproduire ce qu'il ne montrait pas : un week-end sans cotation avec
la minuterie seule, un historique en retard sur le solde, deux instances, puis deux terminaux, sur le même compte.
Ces extensions sont passées dans l'émulateur du projet (options `--idle-timer`, `--balance-lag`, `--gv-at`,
`--deinit-login`).

**Bilan.**
- 31 constats bruts, 25 après fusion des doublons. Vérification : 27 confirmés, 4 incertains, aucun réfuté.
- Gravité retenue : **1 bloquant, 10 importants, 14 mineurs**. Deux gravités ont été abaissées par les
  vérificateurs : GF-1 (de bloquant à important) et GF-6 (d'important à mineur).
- **Tous sont corrigés dans la v2.03**, dans le code, les outils ou les documents.
- Doublons fusionnés (6) : GF-3 et HC-1 → positions-1 ; positions-6 → GF-2 ; positions-10 → GF-7 ; HC-4 →
  positions-9 ; HC-2 → positions-4.

Les scénarios cités (T1 à T36) sont ceux de `reports/fumee/scenarios_v203.sh`. Leurs résultats sont dans
`reports/fumee/scenarios_v203.txt` et résumés dans `reports/fumee/LISEZMOI.md` §3.

### 5.1 Bloquant

| Id | Constat | Correction (v2.03) |
|---|---|---|
| positions-1 (+ GF-3, HC-1) | Quand l'instance passive prenait le relais, elle gardait l'état lu à son propre démarrage. Un arrêt de sécurité posé entre-temps par l'instance active était levé, le pic baissait, et le profil de risque pouvait changer, sans notification. | Au relais, l'instance relit l'état (variables globales, sinon fichier d'état) : arrêt maintenu, pic repris. Elle ouvre le journal et envoie une notification avec son risque et le drawdown. Scénarios T8b et T27. |

### 5.2 Importants

| Id | Constat | Correction (v2.03) |
|---|---|---|
| GF-1 | Dépôt ou retrait fait le dimanche. L'historique était lu jusqu'à `TimeCurrent()`, bloqué au vendredi soir quand rien ne cote. Un dépôt était compté deux fois : faux drawdown de 14 % en Prudent, jusqu'à l'arrêt. Un retrait était pris pour une perte. Gravité abaissée : si un symbole qui cote le week-end (crypto) est affiché dans l'Observation du marché, le cas disparaît. | Historique lu jusqu'à sa fin. Tant que le solde n'est pas expliqué par l'historique, l'EA ne relève pas le pic, ne décide aucun arrêt et n'entre pas. Hors cotation, le journal est daté à l'heure du serveur. Scénarios T23 (dépôt du dimanche) et T24 (historique en retard de 90 s). |
| GF-2 (+ positions-6) | Nouvelle sortie d'urgence de la v2.02. Quand le stop manque chez le courtier et que le prix franchit le stop voulu, l'EA ferme la position, parfois avant 330 s. Le guide et la SPEC excluaient pourtant toute clôture volontaire avant 330 s. | Sortie gardée : laisser ouverte une position sans stop au-delà de son stop serait pire. Elle est notifiée, avec la mention « AVANT la duree minimale » sous 330 s. Elle est décrite dans le GUIDE (encadré), la SPEC (§1 et §3.2) et le rapport final. Scénario T30 : fermeture 60 s après l'entrée, le 30/11/2011. *Depuis le §7 (sortie d'urgence à chaque cotation) : fermeture 22 s après l'entrée, avec une cotation par seconde.* |
| GF-4 | `InpResetHalt` laissé à `true` : chaque redémarrage effaçait l'arrêt et le pic, sans alerte. | Réarmement à usage unique : une marque `rst`, dans les variables globales et le fichier d'état, le retient tant que le paramètre reste à `true`. Une notification demande de le remettre à `false`. Scénarios T22 et T26. |
| GF-5 | Retrait pendant un drawdown. Le pic était abaissé du montant brut, ce qui faisait monter le drawdown en % et pouvait arrêter l'EA. | Pic décalé dans la même proportion que l'equity. Scénarios T3, T19b et T25 : retrait de 2 500 en drawdown de 9,1 %, drawdown inchangé, aucun arrêt. |
| GF-7 (+ positions-10) *(incertain)* | Changement de compte dans le même terminal : l'état de l'ancien compte pouvait être écrit sous le numéro du nouveau. Incertain, car la valeur du compte rendue par MT5 pendant cet arrêt n'est pas documentée. | À l'arrêt, l'EA compare le compte et le symbole à ceux qu'il a chargés. L'état est écrit sous le compte chargé ; l'export n'est pas réécrit avec l'historique de l'autre compte ; la notification cite le compte. Scénario T33. |
| positions-2 | Deux terminaux sur le même compte (PC et VPS, ou hébergement MetaQuotes) : l'EA ouvrait deux ventes par jour, et une position était fermée à 13:51. | Le verrou est propre à un terminal et ne peut pas voir l'autre. Les documents exigent un seul terminal par compte (GUIDE §5, SURVEILLANCE §6). La notification « sans module libre » cite cette cause probable. Scénario T18. |
| positions-3 | Le journal des décisions était perdu, ou écrasé, quand l'instance passive devenait active. | Une instance passive n'ouvre plus le journal. Elle l'ouvre en fin de fichier quand elle prend le relais. Scénarios T8b et T27. |
| positions-4 (+ HC-2) | La notification « EA arrêté avec une position ouverte » ne partait jamais après un échec du démarrage : la branche `REASON_INITFAILED` ne s'exécutait jamais. Elle ne partait pas non plus pour un modèle appliqué au graphique. | Branche séparée pour un démarrage refusé (paramètre mal saisi, symbole refusé), avec le nombre de positions ouvertes. `REASON_TEMPLATE` ajouté. L'émulateur appelle désormais `OnDeinit` après un échec d'`OnInit`, comme MT5. Scénario T28. |
| positions-5 | Après un changement de symbole du graphique, la position EURUSD était abandonnée sans alerte et notée FERMEE à tort. L'EA tradait ensuite le nouveau symbole. | En démo et en réel, l'EA refuse de démarrer sur un symbole dont le nom ne contient pas `EURUSD`. Un suffixe est accepté. Le refus est notifié avec les positions ouvertes. Scénario T28, dont `EURUSD.a` accepté. |
| outils_docs-1 | `surveillance.py` : la règle du drawdown suivait l'equity en argent depuis `--depot`. Un dépôt ou un retrait pendant la démo la faussait. | Règle calculée en R, au risque du profil, exactement comme la simulation. Le drawdown en argent n'est plus qu'affiché. Tests ajoutés. |

### 5.3 Mineurs

| Id | Constat | Correction (v2.03) |
|---|---|---|
| GF-6 *(incertain)* | Décalage entre l'equity et l'historique : dépôt compté deux fois, arrêt anticipé sans confirmation, drawdown figé après l'arrêt. | Même correction que GF-1. Un écart figé pendant 10 minutes (historique archivé ou incomplet) devient la référence, avec une ligne `ATTENTION`. Précisé à la troisième revue (§6, SD-1) : seulement pour un écart positif présent dès le démarrage. Scénarios T24 et T34. *Remplacé au §7 (RC-1, ES-1) par une référence du solde enregistrée ; T34 : référence prise au démarrage, sans attente.* |
| GF-8 | Un fichier d'état illisible ou incomplet était ignoré sans message, et un arrêt de sécurité pouvait être perdu. | Écriture dans un fichier temporaire, puis remplacement du fichier (`FileMove`) : une coupure pendant l'écriture laisse l'ancien intact. Fichier illisible : copie `_etat.bak`, ligne `ANOMALIE`, notification et arrêt par prudence. Scénario T29. |
| positions-7 | Une notification d'arrêt pouvait dépasser 255 caractères, ce que MT5 refuse. Deux positions en échec déclenchaient des notifications sans fin. | Notifications tronquées à 255 caractères, le texte complet restant dans l'onglet Experts. Une seule notification par position et par motif : dans T7, le stop refusé est retenté chaque minute mais notifié une fois. Aucun message des scénarios n'atteint 255 caractères : la troncature n'a été vérifiée qu'à la lecture du code. |
| positions-8 | L'export recalculait le risque initial (`risk_money`) au cours du jour, et il était perdu quand le fichier était ouvert ailleurs. | Risque calculé au cours d'entrée. Export retenté chaque minute. |
| positions-9 (+ HC-4) | La ligne « entrée manquée » était aussi écrite les jours exclus : 4 lignes sur 5 entre 2007 et 2025. | La ligne `REFUS` donne le vrai motif : jour exclu, démarrage ou relais après l'heure d'entrée, ou entrée manquée. Scénarios T13, T32 et T35. |
| HC-3 | Le battement du verrou était en heure locale du PC. Au passage à l'heure d'été, l'instance passive prenait le relais d'une instance qui tournait encore. | Battement en heure GMT. Un battement figé n'est tenu pour abandonné qu'au second constat, une minute plus tard. Scénario T8b. |
| HC-5 | Une date BCE ajoutée avec une faute sur l'année (2082 pour 2028) était acceptée. Elle coupait pour des décennies les alertes de fin de liste. | Refus d'une date à plus de 366 jours de la précédente. Scénario T31. Complété à la troisième revue (§6, TH-4) : dates dans l'ordre. |
| HC-6 *(incertain)* | `MathAbs` sur un entier long : la documentation ne donne qu'une version en `double`, d'où un avertissement probable dans MetaEditor, masqué par l'émulateur. | Écart calculé sans `MathAbs`. Ce code ne peut donner aucun avertissement, quelle que soit la signature réelle. |
| outils_docs-2 | `validation.py` : les 10 % de trades sautés n'étaient plus un stress. Avec des tirages de longueur fixe, ils abaissaient un peu le drawdown simulé. | Plus de trade sauté par défaut (`--skip 0`). Chiffres publiés sans saut (`VALIDATION.md` §6.1) : drawdown p95 10,56 % au lieu de 10,35 %. |
| outils_docs-3 | Garde du holdout : seul `load_oanda` refusait les dates du holdout. | Même garde dans tous les chargeurs de prix, `spread_profile.py` et `scan.py`, avec un test chacun. `VALIDATION.md` §1 dit ce que le scan de la phase 1 a couvert. |
| outils_docs-4 | L'alerte de commission de `validation.py` proposait 7 USD par lot, le GUIDE 4,9. | Alerte alignée sur Fusion : 4,5 × le cours d'EURUSD par lot. GUIDE précisé. |
| outils_docs-5 | `SURVEILLANCE.md` : nombre de tirages et commande de calibration inexacts. | 2 000 tirages pour les critères 2 et 3, taux arrondis au point, commande avec `--json`. |
| outils_docs-6 | Les lignes `ERREUR_ORDRE` et `ANOMALIE` n'apparaissaient pas dans l'onglet Experts, contrairement à ce que disait la surveillance. | L'EA les y affiche aussi, avec les lignes `ATTENTION`. Scénario T4. |
| outils_docs-7 | SPEC : drawdown Monte Carlo à 6,5 % (valeur de la v2.01) et équilibre à 47,6 %. | 6,6 % et 47,5 %. |

### 5.4 Défauts trouvés pendant les corrections

En écrivant et en testant les corrections, deux autres cas ont été trouvés et corrigés :
- **Retrait en transit au premier démarrage.** Sans état enregistré, l'EA suivait les opérations de solde depuis
  l'instant du démarrage. Un retrait déjà dans le solde, mais arrivé plus tard dans l'historique avec une date
  antérieure, n'aurait jamais décalé le pic : faux drawdown. Les opérations sont désormais suivies depuis une
  heure avant le démarrage.
- **Historique en retard juste après une clôture de l'EA.** Avec les deux modules (options C8 et C10), une jambe
  sort à la minute où l'autre entre. Si le deal de clôture arrive un peu tard dans l'historique du terminal, le
  contrôle du solde aurait refusé l'entrée. L'EA attend désormais jusqu'à 2 secondes avant de refuser. Scénario
  T36 : retard de 0,8 s, entrée normale ; retard de 5 s, refus journalisé.

### 5.5 Ce que les relecteurs ont vérifié et trouvé juste

- **Garde-fous.** L'arrêt ne ferme jamais une position avant 330 s, à la seule exception de GF-2. La confirmation de
  30 s fonctionne avec le minuteur de 60 s. Le réarmement efface bien l'arrêt, le pic et le fichier. Dans le
  testeur, l'état part propre à chaque passe et ne touche jamais l'état réel. Un dépôt en semaine ne décale le pic
  qu'une fois. Le crédit est compté comme dans l'equity.
- **Positions et instances.** Seules les positions du même magic et du même symbole sont reprises : une position
  manuelle reste intacte. La reprise après redémarrage, par commentaire puis par heure d'ouverture, est correcte.
  Une instance passive n'ouvre, ne ferme et n'exporte rien. Les sorties partielles sont réparties au prorata dans
  l'export.
- **Horloge et compilation.** Heures justes pendant les semaines de décalage. Dates BCE ajoutées lues strictement.
  Fin de la liste BCE signalée. Les trois `.set` ont les 48 paramètres de l'EA, dans le même ordre. Conversions de
  types explicites, formats d'affichage conformes, noms de variables globales sous la limite de 63 caractères.
- **Outils et documents.** 77 tests verts. Bootstrap par blocs et t de Newey-West conformes : t de 2,53 / 2,07 /
  1,79 / 1,59 pour des blocs de 1 / 20 / 60 / 120 trades. Bandes du holdout retrouvées. Chiffres des documents
  conformes aux rapports, hors constats ci-dessus.

## 6. Troisième revue (v2.03) : constats et corrections

**Ce qui était relu.** Le diff v2.02 → v2.03 de l'EA, c'est-à-dire les corrections de la seconde revue, et les
extensions de l'émulateur. La méthode est celle du §1 : 4 relecteurs sans contexte, un par axe, puis un
vérificateur contradictoire par axe.

| Axe | Ce qui était relu |
|---|---|
| Solde et drawdown | Contrôle du solde contre l'historique, dépôts et retraits, pic, réarmement, fichier d'état |
| Cycle de vie | Démarrage, relais d'instance, changement de compte ou de paramètre, démarrage refusé, notifications |
| Trading et heures | Entrées, sorties, sortie d'urgence, arrêt de sécurité, heures, jours exclus, dates BCE |
| Compilation et émulateur | Conformité MQL5 (signatures, avertissements probables), fidélité de l'émulateur, parité v2.02 / v2.03 |

Les relecteurs ont de nouveau étendu l'émulateur : opérations de compte typées (bonus, correction, crédit), avec ou
sans retard de l'historique, deal visible dans l'historique à une heure choisie, phase du minuteur, changement de
paramètre en cours de run. Ces extensions sont passées dans l'émulateur du projet (options `--acct-op`,
`--hist-deal`, `--timer-phase`, `--reinit-at`, crédit du compte).

**Bilan.**
- 15 constats, dont 14 distincts : CV-3 et TH-3 décrivent le même défaut. Vérification : 15 confirmés, aucun
  incertain, aucun réfuté.
- Gravité : **1 bloquant, 4 importants, 10 mineurs** (9 mineurs distincts).
- **Tous sont corrigés dans la v2.03 finale**, dans le code ou dans les documents. Le numéro de version ne change
  pas : la v2.03 était encore en revue (commit intermédiaire 61bbb3e, antérieur à ces corrections).
- Les trades restent identiques à ceux de la v2.02 (§9) : aucune correction ne touche la logique de trading.

Les scénarios T37 à T48 sont dans `reports/fumee/scenarios_v203.sh`, leurs résultats dans
`reports/fumee/scenarios_v203.txt`.

### 6.1 Bloquant

| Id | Constat | Correction |
|---|---|---|
| TH-1 | Défaut ancien, présent depuis la v2.02. Pendant l'arrêt de sécurité, `OnTick` s'arrêtait avant les sorties des modules. Une position restée sans stop chez le courtier n'avait plus ni repose du stop ni sortie d'urgence : l'arrêt ne la fermait qu'à 330 s. Reproduit le 30/11/2011, avec quatre cotations par minute : sortie à 15:05:30 pour -102,60 (reproduction de la revue, non archivée). | Les sorties des modules passent avant le test de l'arrêt : stop reposé s'il manque, sortie d'urgence maintenue. Le même jour, à la même densité de cotations, la position sortait alors à 15:01:00 pour -46,35, avec la notification « AVANT la duree minimale » (T37 au commit 04e7041). Depuis la sortie d'urgence à chaque cotation (§7), elle sort pendant l'arrêt à 15:00:22 pour -22,30 avec une cotation par seconde (T37, cas b). Avec quatre cotations par minute (cas c), elle sort à 15:00:30 pour -47,35, au plus haut de la minute, avant que cette perte ne déclenche l'arrêt (15:02:00) : ce cas ne vérifie pas la sortie pendant l'arrêt. |

### 6.2 Importants

| Id | Constat | Correction |
|---|---|---|
| SD-1 | Une opération de solde restée plus de 10 minutes hors de l'historique devenait la référence. À son arrivée, elle était comptée une seconde fois. Un dépôt de 1 000 arrivé avec 15 min de retard provoquait un faux arrêt de sécurité (drawdown affiché 16,6 %). Même effet avec un retrait en Prudent, après un redémarrage, ou avec un historique en avance sur le solde. | Seul un écart positif présent dès le démarrage (historique archivé) devient la référence après 10 minutes. Un écart apparu en cours de route, ou négatif, est une opération en transit : entrées suspendues, notification après 10 minutes, référence après 24 heures seulement. L'arrivée d'une opération déjà comprise dans la référence ne décale pas le pic. Scénario T39, en quatre cas : aucun faux arrêt. *Remplacé à la vérification ciblée (§7, RC-1 et ES-1) par une référence du solde enregistrée.* |
| SD-2 | Régression de la v2.03. Premier démarrage, ou état perdu, avec un retrait déjà dans le solde mais pas encore dans l'historique : le pic était placé au-dessus de l'equity, du montant du retrait. Il n'était jamais corrigé si le retrait datait de plus d'une heure : faux drawdown. | Pic = equity, moins un éventuel dépôt en transit. Un retrait en transit n'est plus ajouté. Scénario T40. *Simplifié au §7 : pic = equity et référence du solde prise au même instant (une opération en transit y est déjà).* |
| CV-1 | `InpResetHalt` laissé à `true`, puis changement de compte dans le même terminal : l'arrêt de sécurité de l'autre compte était effacé, et l'EA reprenait les entrées (3 trades au lieu de 0). | La marque du réarmement déjà fait ne dépend plus du compte. L'autre compte reste arrêté, et la notification cite le compte. Pour le réarmer : `false`, puis `true`. Scénario T42. |
| TH-2 | Quand la sortie d'urgence échouait (Algo Trading coupé, rejet), l'EA ne prévenait qu'après 330 s, en écrivant « seul son stop la protege » alors que la position n'avait pas de stop. | Notification immédiate : « AUCUN STOP chez le courtier : la fermer a la main ». Les messages d'arrêt de l'EA et de démarrage refusé comptent aussi les positions sans stop, comme le rappel « ARRETE », envoyé pendant l'arrêt de sécurité tant qu'une position de l'EA reste ouverte : au plus tôt une heure après la notification d'arrêt, puis toutes les heures, et dès la reprise après un redémarrage (T37, cas b) ; la notification qui déclenche l'arrêt ne donne que le nombre de positions ouvertes. Scénario T38. |

### 6.3 Mineurs

| Id | Constat | Correction |
|---|---|---|
| SD-3 | Un bonus comptait comme un gain de trading, son retrait comme une perte : faux drawdown. | Les bonus sont traités comme les dépôts et les retraits. Les corrections de solde restent dans le résultat : leur sens n'est pas défini, et effacer une vraie perte serait pire qu'un faux arrêt rare, que l'on peut réarmer. Scénario T41. |
| SD-4 | Avec un historique archivé, l'attente de 10 minutes revient à chaque démarrage. Un démarrage entre 13:35 et 13:45 Francfort fait alors sauter l'entrée du jour. Ce n'était pas documenté. | Documenté (GUIDE §5, SURVEILLANCE §6), avec le motif de la ligne `REFUS`. *Sans objet depuis le §7 : la référence enregistrée supprime cette attente au démarrage (T34) ; le passage a été retiré du GUIDE et de la SURVEILLANCE.* |
| SD-5 | Pendant un écart entre le solde et l'historique, le bilan quotidien affichait un drawdown calculé sur un pic provisoire. | « DD en attente » dans le bilan et dans le panneau tant que l'écart dure ; drawdown affiché jamais négatif. |
| CV-2 | Démarrage refusé sur un second graphique : la notification annonçait une position « protegee par son seul stop » alors qu'une instance active la gérait. | Les positions d'un symbole tenu par une autre instance active ne sont plus comptées. Scénario T43. |
| CV-3 (+ TH-3) | Après un redémarrage qui suivait l'entrée du jour (position déjà fermée au stop), le journal écrivait `REFUS ... entree du jour non tentee`. | Si un deal d'entrée du module existe depuis l'heure d'entrée, une ligne de l'onglet Experts dit que l'entrée a déjà été faite. Le refus, quand il a lieu, dit « pas d'entree apres ce demarrage ». Scénarios T44 et T35. |
| CV-4 | Les documents annonçaient un relais d'instance en 3 à 5 minutes. Après un retrait normal de l'instance active, il a lieu dans la minute. | Documents corrigés (GUIDE §5 et §7, SURVEILLANCE §5 et §6). Scénario T45. |
| CV-5 | Après un changement de `InpNewsCurrencies` sans redémarrage du terminal, les annonces restaient celles de l'ancien réglage. | Annonces rechargées à chaque initialisation. Scénario T46. |
| TH-4 | Une date BCE ajoutée avec une faute sur l'année (2027.03.09 pour 2028.03.09) était acceptée, car à moins d'un an de la précédente : la vraie date de décision était tradée. | Les dates ajoutées doivent suivre la liste intégrée, dans l'ordre ; sinon le démarrage est refusé. Scénario T47. |
| CE-1 | Le résultat de la copie `.bak` d'un fichier d'état illisible n'était pas lu : en cas d'échec, l'EA annonçait une copie qui n'existait pas. | Résultat lu. Un échec est dit dans la ligne `ANOMALIE` et dans la notification, avec le code d'erreur. Scénario T48. |

### 6.4 Choix faits en appliquant les corrections

- **SD-1 :** la correction proposée par le relecteur créait trois régressions, trouvées par le vérificateur :
  historique archivé avec un deal en avance d'une minute, nouvel état avec un dépôt daté de plus d'une heure, et
  écart négatif permanent (deal d'annulation, par exemple) qui aurait bloqué les entrées pour toujours. La variante
  du vérificateur est retenue. Un écart négatif permanent devient la référence après 24 heures (« ecart durable »).
- **SD-3 :** seuls les bonus ont été ajoutés aux opérations de solde, comme le recommandait le vérificateur.
- **CV-3 et TH-3 :** une seule correction pour les deux constats.
- **TH-4 :** le refus d'une date à plus d'un an de la précédente est gardé.

**Limites connues à la fin de la troisième revue** (les deux premières ont été levées au §7 ; limites actuelles :
§7.4 et §8) :
- Historique archivé et retrait encore en transit au démarrage : un faux arrêt reste possible, comme avant cette
  revue.
- Dépôt fait pendant l'arrêt de l'EA et arrivé dans l'historique plus de 10 minutes après le redémarrage : le
  drawdown en cours est oublié (le pic remonte à l'equity).
- Écart durable apparu en cours de session : entrées suspendues jusqu'à 24 heures, avec une notification.

### 6.5 Ce que les relecteurs ont vérifié et trouvé juste

- **Solde et drawdown.** Dépôts et retraits en semaine, le dimanche, pendant l'arrêt de l'EA, avec un historique en
  retard de 90 s ou de 5 min : une seule ligne `SOLDE`, pic décalé une fois, aucun faux arrêt. Crédit dans les deux
  sens. Pic proportionnel juste, même avec une perte latente. Réarmement à usage unique, par les variables
  globales comme par le fichier seul. Fichier illisible, variables globales effacées, historique archivé (T29, T21,
  T34). Dans le testeur, ces contrôles sont neutres : 711 trades identiques.
- **Cycle de vie.** Le relais relit l'arrêt et le pic, ouvre le journal en fin de fichier, reprend les positions et
  le notifie. Verrou en GMT avec double constat. Refus hors EURUSD, `EURUSD.a` accepté. Branche du démarrage refusé
  atteinte. Changement de compte (T33). Changement de paramètre avec une position ouverte : reprise, sortie à
  l'heure, pas de seconde entrée. Notifications sous 255 caractères (la plus longue en fait 215), au plus 2 par
  seconde.
- **Trading et heures.** Conversions d'heure, semaines de décalage de mars et d'octobre-novembre, ancrage du
  01/07/2016, jours exclus (BCE, TARGET avec Pâques, fin d'année). Modules 1 et 2 : la jambe 2 entre au tick où la
  jambe 1 sort. En réel, avant une entrée, nouvel essai pendant 2 s au plus si le solde n'est pas encore expliqué par
  l'historique. Durée minimale de 330 s pour toute clôture non urgente. Reprise après redémarrage, risque initial de
  l'export, `HISTORY_END` valide.
- **Compilation et émulateur.** Aucune erreur ni aucun avertissement probable trouvés à la lecture : signatures des
  fonctions de fichiers, `FILE_COMMON`, formats `%I64d` et `%I64u`, conversions, ternaires, liste officielle des
  avertissements. Compilation stricte de l'émulateur réussie. Parité v2.02 / v2.03 : 4 329 et 8 658 trades
  identiques au testeur ; identiques aussi en réel simulé, sauf le dépôt du dimanche, où la v2.02 s'arrêtait à
  tort. MetaEditor n'a pas pu être lancé : l'installeur refuse de tourner en présence d'un débogueur.

## 7. Vérification ciblée des corrections de la troisième revue

**Ce qui était relu.** La v2.03 au commit 04e7041, c'est-à-dire les corrections de la troisième revue. La méthode
est celle du §1 : 3 relecteurs sans contexte, puis un vérificateur contradictoire par axe.

| Axe | Ce qui était relu |
|---|---|
| Code et documents | Diff des corrections de la troisième revue ; textes du GUIDE, de la SURVEILLANCE, de la REVUE et du CHANGELOG |
| Essais du solde | Dépôts, retraits, bonus et frais, avec ou sans retard de l'historique, avant et après un redémarrage, un changement de paramètre ou un relais |
| Essais du cycle de vie et du trading | Changement de compte, relais, arrêt de l'EA, sortie d'urgence, arrêt de sécurité |

**Bilan.**
- 13 constats, tous confirmés par les vérificateurs : aucun réfuté, aucun incertain.
- 10 constats distincts : RC-4 et EC-1 décrivent le même défaut, comme RC-5 et ES-4 ; ES-3 est l'un des cas de
  RC-1.
- Gravité après vérification : **aucun bloquant, 3 importants** (RC-1, RC-2, ES-1) **et 10 mineurs**. ES-2,
  proposé important, a été jugé mineur par son vérificateur : il faut qu'un autre deal arrive avec l'opération.
- **Tous sont corrigés dans la v2.03 finale.** Aucune correction ne change un trade (§9).

**Cause commune des trois constats importants.** La correction SD-1 de la troisième revue reposait sur une
heuristique. Au démarrage, un écart positif figé pendant 10 minutes était pris pour un historique archivé et devenait
la référence. Cette référence n'était gardée qu'en mémoire. Elle se trompait dans plusieurs cas :
- une opération visible dans l'historique avant le solde, ou deux opérations proches (RC-1, ES-3) ;
- toute opération encore en transit lors d'un redémarrage, d'un changement de paramètre ou d'un relais (ES-1).

Dans ces cas, l'EA pouvait s'arrêter à tort, ou oublier un drawdown. Les documents, eux, annonçaient le défaut
corrigé dans tous les cas (RC-2).

### 7.1 Les deux changements de fond

**Une référence du solde enregistrée.** Elle remplace l'heuristique :
- **Référence :** le solde (crédit compris) à un instant donné, et la seconde qui suit cet instant. Elle est prise au
  premier démarrage, au réarmement et après un écart durable.
- **Enregistrement :** la référence est gardée avec le pic, dans les variables globales et dans le fichier d'état
  (`ancb` et `since`). Un redémarrage, un changement de paramètre ou un relais la retrouvent.
- **Solde expliqué :** solde + crédit = référence + somme des deals datés après elle (profit, commission, swap,
  frais), à 0,05 près. Les deals plus anciens ne comptent pas : ils sont déjà dans la référence, même s'ils
  arrivent dans l'historique après coup. Il n'y a plus d'historique archivé à deviner.
- **Écart :** l'EA attend. Il ne relève pas le pic, ne décide aucun arrêt et n'entre pas. Il prévient après
  10 minutes.
- **Écart durable :** un écart stable pendant 24 heures est traité comme un dépôt ou un retrait (pic décalé en
  proportion). Une nouvelle référence est alors prise et enregistrée.
- **État d'une version précédente** (sans référence) : les dépôts et retraits déjà visibles sont reportés sur le
  pic, puis la référence est prise.

**Une sortie d'urgence à chaque cotation.**
- Une position restée sans stop chez le courtier est contrôlée à chaque cotation. Avant, elle ne l'était qu'à la
  première cotation de chaque minute.
- Entre deux minutes, il y a au plus un essai par minute et par module, plus celui de chaque nouvelle minute. Un
  échec ne provoque donc pas une rafale d'ordres.
- Dans le testeur, ce chemin n'est jamais pris : le compteur des positions sans stop n'y est pas tenu. Les trades ne
  changent pas (§9).
- Scénario T37, cas b (30/11/2011, prix fin : 15 cotations par tranche de 15 s) : la position sort à 15:00:22 à
  1,33429, pour un stop voulu à 1,33421. Perte nette : 22,30, pour un risque prévu de 21,85. Calcul, d'après la ligne
  `ENTREE` du cas a (0,05 lot vendu à 1,32990) : 21,55 de perte au stop, plus 0,30 de commission aller-retour
  estimée par l'EA (`InpCommissionPer100k` = 4,5 pour 100 000 de notionnel : 4,5 × 1,32990 × 0,05). L'émulateur
  prélève, lui, 0,35 de commission : perte brute de 21,95 à 1,33429, nette de 22,30. L'export des trades du cas b,
  non archivé, indique un risque nul : l'EA ne calcule ce risque que si le deal d'entrée porte un stop.
- La sortie se fait au prix du marché. Si le prix saute (annonce, gap), la perte peut dépasser le risque prévu.
  Avec 4 cotations par minute (cas c), la première cotation au-delà du stop est celle de 15:00:30, au plus haut de
  la minute : la même position sort alors pour 47,35. À cette densité, l'ancien contrôle d'une fois par minute la
  faisait sortir à 15:01:00 pour 46,35 (T37 au commit 04e7041). Le gain de la correction dépend donc de la
  fréquence des cotations : net quand elles sont fréquentes. Dans cet exemple à 4 cotations par minute, il n'y en a
  aucun : la perte est même plus forte de 1,00 (sortie au plus haut de la minute, au lieu de l'ouverture de la
  minute suivante).

### 7.2 Constats et corrections

| Id | Gravité | Constat | Correction |
|---|---|---|---|
| RC-1 (+ ES-3) | Important | Historique archivé, référence prise au démarrage : une opération visible dans l'historique avant le solde, ou deux opérations proches, étaient prises pour « déjà dans la référence ». Faux arrêt (retrait de 600 en Prudent) ou drawdown effacé. | Référence enregistrée (§7.1) : seule compte la date du deal par rapport à la référence. Scénarios T51 (deux opérations proches, dans les deux ordres) et T53 (retrait visible dans l'historique 15 min avant le solde, Prudent) : aucun faux arrêt. |
| ES-1 | Important | La référence n'était pas enregistrée. Après un redémarrage, un changement de paramètre ou un relais, une opération en transit était prise pour un historique archivé : drawdown oublié ou faux arrêt. | Référence enregistrée avec le pic. T49 (redémarrage), T50 (changement de paramètre), T55 et T59 (relais) : l'opération est attendue, puis reportée une seule fois sur le pic. |
| RC-2 | Important | Les documents annonçaient SD-1 corrigé dans tous les cas. Les limites dites « documentées » n'étaient ni dans le GUIDE ni dans la SURVEILLANCE. | GUIDE §5 et SURVEILLANCE §6 réécrits : attente, notification à 10 min, écart durable de 24 h, cas rares. Conseil : pas de dépôt ni de retrait juste avant un premier démarrage, un réarmement ou une mise à jour de l'EA. |
| ES-2 | Mineur (proposé important) | Une opération arrivée avec un autre deal (des frais, par exemple) n'était pas reconnue : 24 h sans entrée, puis dépôt compté deux fois et faux arrêt. | Tous les deals datés après la référence expliquent le solde, quel que soit leur type. T52 : dépôt de 1 000 et frais de 10 arrivés ensemble ; une seule ligne `SOLDE`, frais gardés dans le résultat. |
| RC-3 | Mineur | Écart négatif permanent (deal d'annulation, par exemple) : 24 h sans entrée à chaque redémarrage. | Après 24 h, la nouvelle référence est enregistrée : le redémarrage suivant n'attend plus. T57. |
| RC-4 (+ EC-1) | Mineur | Changement de compte avec une position sans stop : la notification disait « seul le stop les protege ». | Le nombre de positions sans stop est celui compté avant le changement de compte. Message : « 1 SANS STOP chez le courtier : poser un stop a la main ou relancer l'EA (fermeture apres 5 min 30) ». T58. |
| RC-5 (+ ES-4) | Mineur | Au relais, la notification donnait un drawdown calculé sur un pic provisoire (20 % ou -20 %), alors que le bilan disait « DD en attente ». | « drawdown en attente » tant que le solde n'est pas expliqué ; sinon, drawdown jamais négatif. T55. |
| RC-6 | Mineur | La sortie d'urgence n'avait lieu qu'une fois par minute, et non dès que le prix franchit le stop voulu. T37, quatre cotations par minute : sortie à 15:01:00 pour 46,35 (commit 04e7041), pour un risque prévu de 21,85 (§7.1). | Contrôle à chaque cotation (§7.1). T37 : sortie à 15:00:22 pour 22,30 avec une cotation par seconde (cas b) ; à 15:00:30 pour 47,35 avec quatre cotations par minute (cas c : première cotation au-delà du stop, au plus haut de la minute). |
| RC-7 | Mineur | Arrêt de l'EA avec une position sans stop : le message invitait à la fermer à la main tout de suite, donc avant 5 minutes, hors de l'exception prévue. | « poser un stop a la main ou relancer l'EA (fermeture apres 5 min 30) », même conseil au GUIDE §7 et à la SURVEILLANCE §5 (T38). Conseil voisin dans le rappel « ARRETE », envoyé pendant l'arrêt de sécurité tant qu'une position reste ouverte : « poser un stop a la main ou la fermer (apres 5 min 30 de detention) » (T37, cas b). |
| ES-5 | Mineur | En arrêt de sécurité, la notification d'écart annonçait une reprise des entrées à l'arrivée de l'opération. | Texte propre à l'arrêt : « aucune entree avant le rearmement ». T56. |

### 7.3 Défauts trouvés pendant les corrections

- **Positions sans stop comptées trop tôt.** Le compteur était mis à jour avant les entrées de la minute. Une
  position ouverte sans stop dans cette minute n'était pas comptée, et le message d'arrêt disait encore « seul le
  stop les protege ». Le compte est désormais fait après les entrées. Trouvé en préparant T58.
- **Conseil contradictoire.** Pendant l'arrêt de sécurité, la notification conseillait de fermer à la main une
  position sans stop, même avant 5 minutes. Elle conseille désormais de poser un stop, ou de fermer après 5 min 30.
- **Émulateur trop grossier pour la sortie à chaque cotation.** Avec 4 cotations par minute, la première cotation
  au-delà du stop est souvent l'extrême de la minute. Deux options ont été ajoutées : `--fine-ticks N` (N cotations
  par tranche de 15 s, prix interpolés) et `--from` / `--stop-at` à la seconde. Sans ces options, l'émulateur se
  comporte exactement comme avant.

### 7.4 Limites connues, documentées (GUIDE §5 et §7)

- Une opération visible dans l'historique, mais pas encore dans le solde, au moment où une référence est prise
  (premier démarrage, réarmement, écart durable) : 24 heures d'attente, puis elle est traitée comme un dépôt ou un
  retrait. Le pic est juste ; les entrées sont suspendues pendant ces 24 heures.
- Premier démarrage de la v2.03 à la place d'une version précédente, avec une opération en transit : elle est
  oubliée ou comptée deux fois sur le pic. Effet précisé par la contre-vérification (§8, RS-2) : faux arrêt dans la
  minute, ou drawdown effacé. Le GUIDE dit quoi vérifier avant et après la mise à jour.
- Entre deux minutes, après un échec de la sortie d'urgence, l'essai suivant attend la minute suivante.

## 8. Contre-vérification adversariale des corrections du §7

**Ce qui était relu.** La v2.03 au commit 84c2e2b : la référence du solde enregistrée, la sortie d'urgence à chaque
cotation, les options de l'émulateur et les documents. 3 relecteurs sans contexte, chacun chargé de mettre un axe en
défaut, puis un vérificateur contradictoire par axe, qui a refait chaque essai avec ses propres commandes et testé
chaque correction sur une copie de l'EA.

| Axe | Ce qui était relu |
|---|---|
| Rapprochement du solde | Référence, écart et attente de 24 heures, dépôts et retraits, mise à jour depuis une version précédente |
| Sortie d'urgence | Contrôle à chaque cotation, compteur des positions sans stop, réinitialisation, relais, redémarrage |
| Émulateur et documents | Options `--fine-ticks`, `--from`, `--stop-at` et `--to` ; scénarios T49 à T59 ; GUIDE, SURVEILLANCE, LISEZMOI |

**Bilan.**
- 13 constats, tous confirmés : aucun réfuté, aucun incertain. 11 distincts : RS-3 et ED-2 décrivent le même
  défaut, comme RS-2 et ED-3.
- Gravité : **aucun bloquant, 1 important** (RS-1) **et 12 mineurs** (10 distincts).
- Corrigés dans le code : RS-1, RS-3, RS-4, RS-6, SU-1 et SU-2 dans l'EA ; ED-1 et ED-4 dans l'émulateur. Corrigés
  dans les documents : RS-2 et ED-5. Non retenu, avec sa raison : RS-5 (§8.2).
- Aucune correction ne change un trade (§9). Les scénarios T60 à T64 reproduisent les constats corrigés.

### 8.1 Constats et corrections

| Id | Gravité | Constat | Correction |
|---|---|---|---|
| RS-1 | Important | À la fin d'une attente de 24 heures, seul l'écart était reporté sur le pic. Les dépôts et retraits faits pendant l'attente ne l'étaient jamais : la nouvelle référence les absorbait. Retrait de 1 000 pendant l'attente : faux arrêt de sécurité (drawdown affiché 20 %). Dépôt de 1 000 : drawdown de 9,1 % effacé. | L'écart et les opérations de l'attente sont reportés ensemble (« depots/retraits de l'attente » dans la ligne `ATTENTION` et la notification). Scénario T60 : pic 5 000 → 3 900 et drawdown 0 % après le retrait ; pic 5 500 → 6 490 et drawdown 9,09 % après le dépôt. |
| RS-3 (+ ED-2) | Mineur | Le début d'un écart n'était gardé qu'en mémoire. Chaque redémarrage, changement de paramètre ou relais relançait l'alerte des 10 minutes et le compte des 24 heures. Avec un redémarrage quotidien, l'attente ne finissait jamais ; l'alerte promettait pourtant « 24 h au plus ». | Début, valeur de l'écart et alerte envoyée sont enregistrés dans les variables globales (`gapt`, `gapv`, `gapn`). Ils sont relus au démarrage et au relais, et effacés quand le solde est expliqué ou qu'une référence est prise. L'alerte donne la durée réelle de l'écart. Scénario T61 : une seule alerte et décision à 24 heures, après un changement de paramètre comme après un arrêt et une relance ; T50 : une seule alerte. |
| RS-4 | Mineur | Une référence prise dans la seconde même de l'entrée (fin d'une attente de 24 heures à l'heure d'entrée, premier démarrage à cette heure) laissait le deal d'entrée daté d'avant elle. Sa commission devenait un écart : alerte, puis un jour sans entrée. | Entrée du jour refusée quand la référence est datée de la seconde de la cotation ou d'après (`REFUS reference du solde datee de cette seconde ou d'apres`). Le test lit l'heure de la cotation, pas l'horloge du PC. Scénario T62, dans les deux cas : aucun écart parasite. |
| RS-6 | Mineur | La ligne de démarrage « pic d'equity … (suivi depuis le …) » donnait en fait la date de la référence du solde. | Texte « pic d'equity … (reference du solde : …) », aussi dans le GUIDE §5. |
| SU-1 | Mineur | Après une réinitialisation (changement de paramètre ou d'unité de temps), le compteur des positions sans stop restait à 0 jusqu'à la minute suivante : pas de sortie d'urgence entre deux minutes, et message de changement de compte faux. | Compteur refait dès l'activation de l'instance (démarrage, réinitialisation, relais). Scénario T63 : sortie à 15:00:22 pour 22,30 ; avant la correction, sortie à 15:01:00 pour 46,35 (reproduction de la contre-vérification, non archivée) ; le message de changement de compte compte la position sans stop. |
| SU-2 | Mineur | Défaut ancien, élargi par la sortie à chaque cotation : après un redémarrage ou un relais pendant la minute d'entrée, une entrée déjà faite puis fermée n'était pas vue, et l'EA entrait une seconde fois le même jour. | Si la première barre traitée depuis le démarrage est la barre d'entrée et qu'un deal d'entrée du module existe déjà, pas d'entrée (ligne dans l'onglet Experts). Scénario T64 : une seule entrée. |
| RS-2 (+ ED-3) | Mineur | Mise à jour depuis une version précédente avec une opération en transit : les documents disaient « mal reportée, vérifiez le pic » sans dire l'effet réel (faux arrêt dans la minute, ou drawdown effacé) ni la conduite à tenir. | Documents (GUIDE §5, SURVEILLANCE §6) : effet, vérification avant la mise à jour, pic attendu au démarrage, et le réarmement qui oublie aussi le drawdown d'avant. Pas de correction de code simple : sans référence enregistrée, rien ne dit si l'opération est déjà dans le solde. |
| RS-5 | Mineur | La référence ne change qu'au premier démarrage, au réarmement et après un écart de 24 heures. Un deal déjà compté qui sortirait ensuite de l'historique (archivage) deviendrait un écart, puis un faux dépôt ou retrait au bout de 24 heures. | Non retenu (§8.2). Limite documentée (GUIDE §5). |
| ED-1 | Mineur | `--fine-ticks` : les prix intermédiaires étaient arrondis par `round(x/point)*point`, d'où des cotations en double et des bids non normalisés. | `NormalizeDouble` aux chiffres du symbole, comme une vraie cotation. Le run complet des scénarios (§9) est fait avec cette correction. |
| ED-4 | Mineur | `--to` restait à la minute alors que `--from` et `--stop-at` sont à la seconde. | `--to` à la seconde. Avec une heure sans secondes, rien ne change. |
| ED-5 | Mineur | En-tête du script des scénarios et titre de T51 inexacts ; LISEZMOI des scénarios périmé (T30, T34, T37, T40) et sans T49 à T59 ; GUIDE « T1 à T48 ». | Corrigés ; LISEZMOI refait après le run complet. |

### 8.2 Choix faits en appliquant les corrections

- **RS-5 non retenu.** La correction proposée rafraîchissait la référence chaque jour à 00:05. Sa prémisse, des
  deals qui sortent de l'historique d'un compte actif, n'est pas établie sur MT5. Elle aurait en revanche dégradé un
  cas réel : un deal d'un jour précédent annulé par le courtier, avec correction du solde, est aujourd'hui expliqué
  tout de suite ; il serait devenu un écart, 24 heures sans entrée, puis un faux retrait ou dépôt. Elle faisait aussi
  dépendre chaque référence quotidienne de l'horloge du PC. Relire l'historique depuis la référence coûte peu dans
  MT5 (un trade par jour).
- **RS-3 :** variante du vérificateur (alerte envoyée enregistrée) plutôt que celle du relecteur (alerte déduite de
  l'âge de l'écart) : une alerte pas encore envoyée avant un arrêt n'est pas perdue (T61, cas b).
- **RS-4 :** la variante du relecteur (attendre que l'heure du terminal dépasse la seconde de la référence) est
  écartée, comme le recommandait le vérificateur : avec une horloge de PC en avance, l'écart parasite revenait.
- **Alerte des 10 minutes :** elle donne la durée réelle de l'écart, plus longue après une relance (suggestion du
  vérificateur d'ED-2).

### 8.3 Ce que les vérificateurs ont refait

- Chaque constat a été reproduit avec les commandes du vérificateur, puis sa correction testée sur une copie de
  l'EA : RS-1 en cinq cas (retrait, dépôt, retrait en transit pendant l'attente, dépôt sorti de l'historique, gain
  annulé), RS-3 (changement de paramètre, arrêt puis relance pendant l'attente), RS-4 (fin d'attente et premier
  démarrage dans la seconde d'entrée, horloge en retard), SU-1 et SU-2 (changement de paramètre, d'unité de temps,
  redémarrage, relais).
- Non-régression des corrections : 30 scénarios du script avec la version instrumentée, deux runs continus en réel
  simulé (requotes, stops refusés, dépôt et retrait en transit) identiques octet pour octet, testeur 2007-2025
  (4 448 trades identiques), et aucune erreur ASan ni UBSan. Ces sorties des vérificateurs ne sont pas archivées
  dans le dépôt ; les vérifications archivées sont celles du §9.

## 9. Vérifications finales (v2.03 finale)

Source vérifiée : `IABot_Scalper.mq5` v2.03 finale, sha256 `924a20e8…c24d5`, en ASCII pur. Toutes les
vérifications ci-dessous portent sur ce fichier.

| Vérification | Résultat | Fichier |
|---|---|---|
| Compilation dans l'émulateur (lint, C++ strict, compilation optimisée, ASan + UBSan) | OK, aucun avertissement accepté ; source en ASCII pur | `tools/mql5emu/build.sh` |
| Parité : trades de C6, C8 et C10, 2008-01-01 → 2025-11-29 | 4 329, 8 658 et 8 654 trades, identiques octet pour octet à ceux de la v2.02 ; ceux de C6 aussi à la référence de la v2.00. Rapports identiques | `reports/parite/emulateur_runs_v203.txt` |
| Scénarios T1 à T64 (96 runs de la version instrumentée) | Tous conformes ; 0 erreur ASan ou UBSan ; code retour non nul seulement pour les démarrages refusés voulus (bilan de chaque run à la fin de la sortie) | `reports/fumee/scenarios_v203.txt` |
| Test de fumée d'un mois (testeur émulé, octobre 2025) | 22 trades, PF 1,86, 0 rejet ; identique à la v2.02 | `reports/fumee/testeur_1mois.txt` |
| Redémarrage en réel simulé avec une position ouverte | Position reprise et fermée à l'heure ; 10 trades ; export identique octet pour octet à celui des v2.01 et v2.02 (comparaison dans la sortie de T2) | `reports/fumee/reel_redemarrage.txt`, `reports/fumee/scenarios_v203.txt` |
| Profils `.set` chargés dans l'émulateur | 48 paramètres reconnus dans chacun ; Standard identique octet pour octet à un run sans paramètre (défauts de l'EA) ; 22 trades chacun en octobre 2025, avec les mêmes heures, sens, prix, stop, tp, R et motif de sortie ; seuls les volumes, donc les montants, changent | `reports/fumee/profils_set_v203.txt` |
| Tests des outils Python | 87 tests verts | `outils/test_*.py` |
| `validation.py` | Pas relancé : il analyse les trades du simulateur, et ceux de l'EA ne changent pas. Verdict inchangé : NON VALIDÉ | `reports/revue/validation_C6_P_oos_bloc60.txt` |
| Documents, scripts et rapports relus contre le code et les sorties archivées (contrôles successifs : cohérence, chiffres, puis contrôles finaux) | Écarts corrigés ; provenance des chiffres précisée au §1 | `docs/`, `reports/fumee/LISEZMOI.md`, `CHANGELOG.md` |

## 10. Ce que ces revues n'ont pas pu vérifier

- **Compilation dans MetaEditor :** l'émulateur traduit le MQL5 en C++ et le compile avec des règles strictes, mais
  ce n'est pas le compilateur de MetaQuotes. Un avertissement propre à MetaEditor reste possible. Il faut compiler
  soi-même et viser 0 erreur, 0 avertissement (GUIDE §3).
- **Comportement réel de MT5 :** écriture des variables globales sur disque, fichiers du dossier commun, calendrier
  économique réel, notifications push, exécutions et latences réelles. L'émulateur reproduit la sémantique
  documentée de ces fonctions, pas leur comportement exact.
- **Portée des revues.** La première revue portait sur toute la v2.01 ; la seconde sur toute la v2.02, en partant
  du diff ; la troisième sur les seuls changements de la v2.03. Les corrections de la troisième revue ont été
  relues par la vérification ciblée (§7), puis celles-ci par la contre-vérification (§8). Les corrections de la
  contre-vérification ont été vérifiées par les scénarios T60 à T64, le run complet des scénarios et la parité
  (§9), pas par une nouvelle revue complète.
