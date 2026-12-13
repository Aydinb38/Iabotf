# Revue indépendante — IABot_Scalper (phase 7)

Ce document dit qui a relu quoi, ce qui a été trouvé, ce qui a été corrigé, et comment les corrections ont été
vérifiées. La revue portait sur la v2.01 de l'EA et sur les outils et documents de l'époque. Les corrections ont
donné la v2.02.

## 0. En bref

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
- **Limite principale :** ni la revue ni les corrections n'ont pu être faites dans MetaEditor ou MetaTrader 5, absents
  de cet environnement. Tout a été vérifié dans l'émulateur MQL5 du projet (`tools/mql5emu`). La compilation réelle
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

## 2. Constats et corrections

Les scénarios T1 à T22 cités sont ceux de `reports/fumee/scenarios_v202.sh`. Leurs résultats sont dans
`reports/fumee/scenarios_v202.txt` et résumés dans `reports/fumee/LISEZMOI.md` §3.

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
| execution-4 | Un retrait d'argent comptait comme une perte. En profil Prudent, retirer 10 % du compte déclenchait l'arrêt définitif. Une entrée trop près de la limite pouvait aussi déclencher l'arrêt et une fermeture d'urgence avant 5 minutes, contraire au contrat de Fusion. | Les dépôts et retraits décalent le pic (ligne SOLDE). En réel, un dépassement doit se confirmer pendant 30 s (ligne ATTENTION). Si la marge restante avant l'arrêt ne couvre plus le risque d'un trade, l'EA s'arrête par précaution au lieu d'entrer. L'arrêt ne ferme jamais une position de moins de 330 s ; le stop la protège entre-temps. Scénarios T3, T4, T15 et T19. |
| execution-5 | L'arrêt définitif et le pic n'étaient pas durables : les variables globales n'étaient jamais forcées sur disque, MT5 les efface après 4 semaines sans accès, et leur clé était commune à tous les comptes du terminal. | Écriture forcée sur disque après chaque mise à jour. Copie dans un fichier d'état (`..._etat.csv`), relu si les variables globales manquent. Clé propre au compte, au symbole et au magic. Scénarios T21 (arrêt retrouvé depuis le fichier) et T22 (réarmement). |
| execution-6 | Le guide et la surveillance affirmaient que retirer l'EA, ou couper Algo Trading, fermait la position à 14:00. C'est faux : la position reste ouverte avec son stop. | Documents corrigés (`GUIDE_INSTALLATION.md` §7, `SURVEILLANCE.md` §5) : attendre la ligne SORTIE, ou fermer à la main après 5 min 30. L'EA envoie une notification s'il est retiré alors qu'une position est ouverte. Scénarios T2 et T9. |
| horloge-1 | Même constat, trouvé par l'axe horloge. | Même correction. |
| recherche-1 | Les rééchantillonnages tiraient les trades un par un (t, DSR, Monte Carlo, bandes des profils et de la surveillance). Or les R de C6 sont dépendants dans le temps : les bonnes et les mauvaises périodes durent. | Bootstrap circulaire par blocs de 60 trades dans `validation.py` et `surveillance.py`, et t de Newey-West à 60 retards. Tous les chiffres ont été recalculés : t de 2,53 à 1,79 (porte échouée), drawdown p95 de 6,5 % à 10,4 %, bandes de surveillance élargies. |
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

## 3. Ce que les relecteurs ont vérifié et trouvé juste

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
| `validation.py` (blocs de 60 trades, t de Newey-West) | NON VALIDE : PF 1,19 ; t 1,79 ; DSR 0,41 ; drawdown p95 10,4 % | `reports/revue/validation_C6_P_oos_bloc60.txt` |
| Calibration de la surveillance par blocs | Recalculée ; tirage trade par trade conservé pour comparaison | `reports/surveillance/calibration_C6*.json` |
| Suivi de bout en bout sur la référence émulée 2020-2025 | Code 1 : la règle du PF sur 40 trades se déclenche au 120e trade (taux de fausse alerte publié) | `reports/surveillance/suivi_emulateur_2020_2025.txt` |
| C6 recalculé avec le chargeur protégé | 5 037 trades identiques octet pour octet | `reports/c2/C6_trades.csv` |
| Tests unitaires des outils | Tous verts | `outils/test_*.py` |

`validation_C6_P_oos_bloc60.txt` affiche l'alerte « commission nulle dans l'export ». Elle ne s'applique pas ici :
ce fichier vient du simulateur, dont les résultats nets incluent déjà la commission.

## 5. Ce que cette revue n'a pas pu vérifier

- **Compilation dans MetaEditor :** l'émulateur traduit le MQL5 en C++ et le compile avec des règles strictes, mais
  ce n'est pas le compilateur de MetaQuotes. Un avertissement propre à MetaEditor reste possible. Il faut compiler
  soi-même et viser 0 erreur, 0 avertissement (GUIDE §3).
- **Comportement réel de MT5 :** écriture des variables globales sur disque, fichiers du dossier commun, calendrier
  économique réel, notifications push, exécutions et latences réelles. L'émulateur reproduit la sémantique
  documentée de ces fonctions, pas leur comportement exact.
- **La revue portait sur la v2.01.** Les corrections de la v2.02 ont été vérifiées par les scénarios et contrôles
  du §4, pas par une nouvelle revue indépendante complète.
