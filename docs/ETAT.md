# ÉTAT DU PROJET ScalpIA — à relire après chaque coupure ou compaction

**Dernière mise à jour : 2026-12-22, vers 09:20 UTC (session 1, après la limite d'usage et un redémarrage de la machine)**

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

### En route — campagne de corrections (sous-agents correcteurs, chacun dans son espace git)
- Consignes et missions : `rapports/etape1/corrections/CONSIGNES.md`, `mission_<nom>.md`. Rapports : `rapports/etape1/corrections/<nom>.md`. Chaque mission : correcteur → contre-vérificateur au contexte neuf → réparateur.
- Espaces de travail : dossier temporaire `/tmp/claude-0/s/414212951476/scratchpad/wt/<nom>`, branches locales `corr/<nom>`. Les calculs lourds passent par le verrou `flock /tmp/claude-0/s/414212951476/scratchpad/lourd.lock` (la machine a redémarré une fois par saturation de la mémoire) ; un seul calcul lourd à la fois.
- **Réunies dans la branche principale** : `corr/mt5outils`, `corr/scelle`, `corr/compteur` (avec « boucles »), `corr/interdits`, `corr/moteur`. Décisions D058 à D064. Pièges relancés sur le code réuni : A 43/43, B et F 57/57, E et K 18/18, J 20/20, C 23/23. La famille D rate par désaccord entre branches (durée minimale de 100 journées) : la branche « silence » l'a déjà réparée chez elle.
- **Flux encore au travail (ne pas les relancer ; lire leurs résultats dans `journal.jsonl` du dossier du flux)** :
  - `corr/pieces` (témoin, causalité, stabilité, reproductibilité) : correcteur et contre-vérificateur finis (quatre points encore partiels : N102, A03, T111, T110 ; défauts PV1 à PV9), réparateur en cours ;
  - `corr/silence` (base `183687e`) : un ordre honnête piégé par un arrêt imprévu de la source est marqué par le moteur (colonne `silence`), vérifié par le rejeu au tick et toléré par le juge des interdits sous deux plafonds mesurés (0,5 % et 3,5 % des ordres) ; correcteur fini (J 23/23, A 43/43, D 43/43), contre-vérificateur en cours ;
  - `etape2/banc` (base `b70c217`, mission `rapports/etape2/mission_banc.md`) : auteur et relecteur finis (défauts D1 à D8 du relecteur), réparateur en cours.
- **Prêt à lancer après la réunion de « pièces » et de « silence »** : équipe « portes » (`mission_portes.md`) et équipe « bis » (`mission_bis.md`), scripts de flux préparés dans le dossier temporaire (`edition/wf_portes.js`, `edition/wf_bis.js`, à lancer avec `args: {"base": "<tête réunie>"}` après avoir créé les espaces `wt/portes` et `wt/bis` et leurs liens `donnees/`).
- Jeu de données v3 : **construit** pour les 13 indices (823 mois, aucune panne, `donnees/jeux/v3/`), à vérifier contre le moteur.
- Calibrage du moteur en répétition sur le code réuni : 11 indices jugés bons (33 mois, écart général −0,003 spread par ordre) ; SPN35 et CHINAH non mesurés. Le calibrage officiel se refait après la réunion de « silence » (elle retouche `labo/moteur.py`).
- Si la machine redémarre : le travail non enregistré des correcteurs reste dans leurs espaces (`git status`) ; relancer le flux concerné avec la consigne « SI TU REPRENDS UN TRAVAIL COUPÉ » déjà écrite dans les scripts.

### Prochaines actions
1. Réunir `corr/pieces` puis `corr/silence` (conflits attendus dans `outils/tests_pieges.py`, famille D : garder la réparation de « silence »), relancer les familles D, G et I sur le code réuni, écrire les décisions D065 et suivantes.
2. Lancer « portes » et « bis » ; à leur fin, les réunir.
3. Tout relancer avec les juges définitifs : batterie complète des pièges (`python3 outils/tests_pieges.py`), calibrage complet du moteur (environ 40 minutes), `python3 outils/verif_mt5.py` (puis `git checkout outils/mt5/essai/EssaiMinimal.ex5`), `labo/mesures/stop_cache.py`, `labo/mesures/niveau_prudent.py`, vérification du jeu v3 ; supprimer les anciens rapports `*_trous.json`.
4. Écrire `rapports/etape1/relecture_juges.json` (chaque remarque : `corrigee` ou `ecartee`, avec sa preuve) ; `python3 outils/empreintes.py geler --motif "fin de l'étape 1"` ; `python3 outils/porte.py 1` doit rendre 0 ; écrire `docs/ETAPES.md`, `docs/TABLEAU_DE_BORD.md`.
5. Étape 2 : réunir `etape2/banc` ; partie B (fiche du champion `rapports/etape2/champion.json`, pièces de la porte 2) ; mesures et bancs complets sur les 13 indices par des tours (`labo/banc/tour_etape2.py`), classement, challenger, défi par un sous-agent, porte 2.

### Économie d'usage
- La limite hebdomadaire du modèle principal a été atteinte le 2026-12-19 (reprise le 2026-12-22). Règle depuis : le travail bien spécifié et toutes les relectures vont à des sous-agents (autre réserve d'usage) ; le fil principal décide, réunit et vérifie.

### Promis au propriétaire, à construire aux étapes 9 à 11
- `MesureCompte.mq5` (caractéristiques réelles, spread par heure, ping), `ExporterTicks.mq5` (ticks du courtier, utile pour le CA60), outil de comparaison « testeur officiel MT5 contre moteur » : voir `docs/A_FAIRE_PAR_MOI.md`.
- L'EA devra reconstruire ses bougies M1 sur le prix milieu à partir des ticks (le laboratoire travaille sur le prix milieu, MT5 dessine ses bougies sur le bid).

### Premiers chiffres de l'étape 2 (provisoires : obtenus avant les corrections du moteur, à refaire)
- Coût / agitation d'une minute (plus bas = mieux), médiane depuis 2024-03 : NAS100 0,28 ; GER40 0,39 ; US30 0,44 ; US500 0,53 ; FRA40 0,61 ; JP225 0,74 ; AUS200 0,88 ; HK50 0,89 ; NETH25 0,92 ; UK100 1,03 ; CHINAH 1,07 ; EUSTX50 1,38 ; E35 2,29 (`rapports/etape2/mesures/`).

### Données scellées
- État : **VERROUILLE**. Jamais ouvertes.
