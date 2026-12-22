# ÉTAT DU PROJET ScalpIA — à relire après chaque coupure ou compaction

**Dernière mise à jour : 2026-12-22, vers 12:48 UTC (session 1 ; vague 2 : équipe « ter » réunie, quatre flux encore en route, recherche de l'étape 3 et équipe « ter2 » lancées)**

## Étape en cours : 1 (fin : corrections demandées par la relecture finale, puis gel des juges et porte 1) — étape 2 préparée en avance

### Rituel de reprise
1. Relire `docs/REGLES.md`, puis les fiches `docs/fiches/etape_01.md` et `etape_02.md`.
2. Relire ce fichier, `docs/DECISIONS.md` (dernières lignes) et `docs/IDEES.md`.
3. Vérifier les calculs en route (section ci-dessous) avant d'en relancer.

### Fait (étape 1)
- Données : 13 indices sur 14 en ticks (10 Exness depuis 2019-08, 3 Alpari depuis 2024-03 : NETH25, E35, CHINAH). CA60 : aucune source publique de ticks. Qualité : `rapports/etape1/qualite_donnees.md` (VERDICT OK). Deux sources concordantes : `rapports/etape1/concordance.md` (20/20).
- Découpage figé : recherche jusqu'au 2025-11-30 · contrôle 2025-12-01 → 2026-05-31 (lecture refusée sans regard déclaré, chaque regard compté) · **scellé à partir du 2026-06-01** (VERROUILLE, 0 ouverture). Les frontières sont des débuts de journée de séance (17:00 à New York la veille).
- Première relecture des juges par des sous-agents au contexte vierge : `rapports/etape1/relecture/statistiques.md` (23 remarques S01–S23) et `moteur.md` (22 remarques M01–M22). Toutes traitées : décisions D030 à D051.
- Moteur rapide version 2, calibré à un seul côté contre le moteur exact au tick : 13 indices, 39 mois, écart général −0,003 spread par ordre (`rapports/etape1/calibrage_moteur.json` et `calibrage_moteur_trous.json`).
- MT5 build 6415 sous Wine (`/opt/mt5_scalpia`) : compilation réelle par MetaEditor ; testeur en mode « calculs mathématiques ». Miroir MQL5 du moteur au tick (version 1.10) : **300 000 ordres identiques au bit près** sur 25 essais, 26 règles changées exprès toutes vues (`rapports/etape1/verif_mt5_rejeu.json`). Testeur d'ordres officiel : 4 modes refusés sans compte (`rapports/etape1/mt5_tentatives/`) → pièce `rapports/etape1/verif_mt5.json` = `NON_VERIFIE_DANS_MT5`.
- 33 juges (liste dans `outils/empreintes.py`), dont le nouveau `outils/rejouer_ticks.py` (rejeu au tick des champions, exigé par les portes 4 à 8).
- Pièges : 121 erreurs volontaires, toutes attrapées (`rapports/etape1/pieges.json`, à refaire après chaque retouche d'un juge).
- Relecture finale faite (six rapports dans `rapports/etape1/relecture/`) : **avis unanime « ne pas geler en l'état »**. Défauts à corriger : A01–A23 et N01–N04 (machine), N101–N109 et N201–N208 (moteur), T101–T114 et T201–T207 (statistiques), plus les remarques S/M/P restées « partielles ».
- Déjà corrigé et enregistré : marché ancré au mois (D055, pièges D26-D27), rejeu au tick mois par mois, fin utilisable d'une décision par l'horaire habituel de la source (D056, N104/N206 ; pièges D5, D28), jeu de données v3 (D057, à reconstruire).

### En route — vague 2 des corrections (quatre équipes de sous-agents, chacune dans son espace git)
- **Vague 1 finie et réunie** dans la branche principale (sept branches : `corr/mt5outils`, `corr/scelle`, `corr/compteur`, `corr/interdits`, `corr/moteur`, `corr/pieces`, `corr/silence`, plus `etape2/banc`). Décisions D058 à D076. Pièges sur le code réuni (tête `56e1454`) : A et F 77/77, J 25/25, B, C, E, K bons avant la dernière réunion ; **D, G et I à remettre d'aplomb** (désaccords entre branches) : c'est le premier point des équipes « bis » (D, I) et « portes » (G).
- Contrôle des 119 remarques de relecture fait (D069) : état de chacune dans le dossier temporaire `/tmp/claude-0/s/414212951476/scratchpad/edition/relecture_etat_0228a7e.json` (71 corrigées, 41 en cours, 7 sans propriétaire, toutes réparties depuis).
- **Quatre flux lancés le 2026-12-22 vers 09:57 UTC, base `56e1454` (ne pas les relancer tant qu'ils tournent ; résultats de chaque agent dans `/root/.claude/projects/-home-user-Iabotf/3c8b6b04-e779-57c8-8b2f-f501e5caff5d/subagents/workflows/<identifiant>/journal.jsonl`)** :
  - « portes » : mission `rapports/etape1/corrections/mission_portes.md`, espace `/tmp/claude-0/s/414212951476/scratchpad/wt/portes`, branche `corr/portes`, flux `wf_2bfc448e-174`, verrou `lourd.lock` ;
  - « bis » : `mission_bis.md` (causalité, témoin, stabilité, reproductibilité, pièges D et I), espace `wt/bis`, branche `corr/bis`, flux `wf_63e1e815-4e7`, verrou `lourd2.lock` ;
  - « ter » : **FINIE ET RÉUNIE** (tête `a00dda7`, rapport `rapports/etape1/corrections/ter.md`, décisions D078 à D083). Pièges sur le code réuni : A 46/46, F 42/42, J 27/27 ; B relancée (voir ci-dessous). Onze points corrigés, onze défauts du contre-vérificateur repris (dix corrigés, V8 tranché par D078). Ses restes sont dans la liste « vague 3 » ci-dessous ;
  - banc de l'étape 2, partie B1 : `rapports/etape2/mission_banc_B1.md` (recette et générateur du champion, trousse des pièces, levier par indice, spread trop large, colonne `silence`, deux autres familles de variantes), espace `wt/etape2b`, branche `etape2/pieces`, flux `wf_b7b8494a-8e2`, verrou `lourd.lock`.
  - préparation de l'étape 9 (lancée vers 10:06 UTC, base `fbeb5a8`) : mission `rapports/etape9/preparation/mission_export_modele.md` (porter un modèle à l'identique dans un seul fichier MQL5 : exportateur, égalité au bit près dans le vrai MT5, fonctions mathématiques sûres, limites du compilateur), espace `wt/export`, branche `prep/export`, flux `wf_e8111b5b-e86` (script dans le dossier des scripts de flux de la session) ; aucun juge touché, aucune donnée de marché.
  - Scripts des flux : `/tmp/claude-0/s/414212951476/scratchpad/edition/wf_{portes,bis,ter,etape2b}.js` (relance après une coupure : `Workflow({scriptPath, args: {"base": "56e1454"}, resumeFromRunId})` ; chaque consigne dit quoi faire d'un travail coupé).
  - **recherche de l'étape 3, passe d'exhaustivité** (lancée vers 12:40 UTC, base `a00dda7`) : douze angles (les familles de la fiche, plus options et flux programmés, autres marchés, particularités de chaque indice, réfutations), tours jusqu'à ce que deux tours de suite n'apportent plus d'idée nouvelle confirmée, chaque citation rouverte par un vérificateur ; espace `wt/recherche3`, branche `prep/recherche3`, flux `wf_0e82dd91-e4a` (script dans le dossier des scripts de flux de la session), notes des chercheurs dans le dossier temporaire `/tmp/claude-0/s/414212951476/scratchpad/recherche3/notes/`. Écrira `docs/recherche/sources/complement_etape3.md` et `docs/recherche/idees_etape3_complement.md`.
  - « ter2 » (lancée vers 12:48 UTC) : mission `rapports/etape1/corrections/mission_ter2.md` (garde D078 : une liste déjà inscrite au compteur à une étape antérieure garde le compte de son étape d'origine ; `outils/essais.py`, un piège de la famille B), espace `wt/ter2`, branche `corr/ter2`, script `/tmp/claude-0/s/414212951476/scratchpad/edition/wf_ter2.js` (relance : `args: {"base": "<tête de la branche principale au lancement>"}`), sans verrou.
- **Restes pour la vague 3** (petite équipe à lancer quand « portes » et « bis » auront fini) : (a) garde D078 : confiée à l'équipe « ter2 » ; (b) `outils/porte.py` : relire `juge_lance` (projet, copie du rapport) des tours sans liste, vérifier la ligne « ouverture » de chaque tour au compteur, contrôler `champion_battu.periode`, ne croire une comparaison que si elle est au journal des boucles ; (c) portes, verdict final et banc : `score.calculer(..., levier_max=score.levier_du_compte(indice))` ; (d) `labo/banc/tour_etape2.py` et `labo/banc/essais_banc.py` : passer `mesures_en_recul` (noms exacts) avec `reculs_acceptes` à `boucle.cmd_ouvrir`, retirer l'acceptation après coup, lire le verdict au journal ; (e) relancer la famille G ; (f) relancer `outils/qualite_donnees.py` sur les vraies données (D083).
- Règle de mémoire : deux calculs lourds au plus à la fois (verrous `/tmp/claude-0/s/414212951476/scratchpad/lourd.lock` et `/tmp/claude-0/s/414212951476/scratchpad/lourd2.lock`), toujours en arrière-plan, `NUMBA_NUM_THREADS=1`. Une tâche de fond est tuée au bout de deux heures : découper.
- Jeu de données v3 : **construit** pour les 13 indices (823 mois, `donnees/jeux/v3/`).
- Répétitions faites sur le code réuni (chiffres provisoires, juges non gelés) : calibrage du moteur bon sur les 13 indices (SPN35 et CHINAH compris : 6 mois vérifiés, écart général −0,0001 spread par ordre ; le calibrage complet ne prend que quelques minutes) ; mesures de l'étape 2 sur 13 indices (coût médian rapporté au mouvement : NAS100 0,28 ; GER40 0,39 ; US30 0,45 ; US500 0,53 ; FRA40 0,62 ; JP225 0,74 ; AUS200 0,90 ; HK50 0,93 ; NETH25 0,93 ; UK100 1,04 ; CHINAH 1,11 ; EUSTX50 1,39 ; E35 2,33).

### Prochaines actions
1. À la fin de chaque flux : lire le résultat du réparateur dans le journal, chercher les noms interdits dans le diff, réunir la branche (`git merge --no-ff`), relancer les familles de pièges touchées, noter les décisions (prochaine : D085).
2. Quand « portes », « bis » et « ter » sont réunies : batterie complète des pièges (`python3 outils/tests_pieges.py`, dans un espace à part car le juge de reproductibilité déplace `.git` pendant une relance), calibrage complet du moteur (13 indices, à découper), `python3 outils/verif_mt5.py` (puis `git checkout outils/mt5/essai/EssaiMinimal.ex5`), `labo/mesures/stop_cache.py`, `labo/mesures/niveau_prudent.py`, `labo/mesures/horaire_habituel.py`, supprimer les anciens `*_trous.json`.
3. Écrire `rapports/etape1/relecture_juges.json` (8 rapports de relecture, 119 remarques : `corrigee` ou `ecartee`, chacune avec sa preuve vérifiée par un sous-agent) ; `python3 outils/empreintes.py vider-caches` ; gel des données et des juges (`python3 outils/empreintes.py geler --motif "fin de l'étape 1"`) ; `python3 outils/porte.py 1` doit rendre 0 ; écrire `docs/ETAPES.md`, `docs/TABLEAU_DE_BORD.md`.
4. Étape 2 : réunir `etape2/pieces` ; inscrire au compteur les essais des bancs provisoires (D073) ; partie B2 (fiche du champion au format de la porte, liste de contrôle, défi) ; mesures officielles sur 13 indices ; tours par `labo/banc/tour_etape2.py` ; bancs officiels, classement, challenger, porte 2.
5. Étapes 3 à 11 ensuite, dans l'ordre des fiches.

### Économie d'usage
- La limite hebdomadaire du modèle principal a été atteinte le 2026-12-19 (reprise le 2026-12-22). Règle depuis : le travail bien spécifié et toutes les relectures vont à des sous-agents (autre réserve d'usage) ; le fil principal décide, réunit et vérifie.

### Promis au propriétaire, à construire aux étapes 9 à 11
- `MesureCompte.mq5` (caractéristiques réelles, spread par heure, ping), `ExporterTicks.mq5` (ticks du courtier, utile pour le CA60), outil de comparaison « testeur officiel MT5 contre moteur » : voir `docs/A_FAIRE_PAR_MOI.md`.
- L'EA devra reconstruire ses bougies M1 sur le prix milieu à partir des ticks (le laboratoire travaille sur le prix milieu, MT5 dessine ses bougies sur le bid).

### Premiers chiffres de l'étape 2 (provisoires : obtenus avant les corrections du moteur, à refaire)
- Coût / agitation d'une minute (plus bas = mieux), médiane depuis 2024-03 : NAS100 0,28 ; GER40 0,39 ; US30 0,44 ; US500 0,53 ; FRA40 0,61 ; JP225 0,74 ; AUS200 0,88 ; HK50 0,89 ; NETH25 0,92 ; UK100 1,03 ; CHINAH 1,07 ; EUSTX50 1,38 ; E35 2,29 (`rapports/etape2/mesures/`).

### Données scellées
- État : **VERROUILLE**. Jamais ouvertes.
