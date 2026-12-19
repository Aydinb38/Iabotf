# ÉTAT DU PROJET ScalpIA — à relire après chaque coupure ou compaction

**Dernière mise à jour : 2026-12-19, vers 05:40 UTC (session 1, suite)**

## Étape en cours : 1 (fin : dernière relecture, gel des juges, porte 1) — étape 2 préparée en avance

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
- Porte 1 aujourd'hui : 6 lignes vraies sur 9. Restent : pièges avec les juges définitifs, relecture finale, gel des empreintes.

### En route
- Relecture finale par sous-agents (lecture seule) : critique « machine » (boucles, portes, scellé, interdits, empreintes) + contre-vérification, et vérification que chaque remarque S01–S23 et M01–M22 est bien corrigée. Rapports attendus dans `rapports/etape1/relecture/`. **Ne pas modifier les juges avant la fin de cette relecture.**

### Prochaines actions
1. Appliquer ce que la relecture finale trouve ; écrire `rapports/etape1/relecture_juges.json` (liste des rapports, statut et preuve de chaque remarque).
2. Relancer les pièges ; `python outils/empreintes.py geler --motif "fin de l'étape 1"` ; `python outils/porte.py 1` doit rendre 0 ; écrire `docs/ETAPES.md`.
3. Étape 2 : brancher le compteur d'essais et le regard déclaré dans les bancs (`labo/banc/`), relancer `python3 -m labo.banc.etape2 mesures|signaux|ia` sur le jeu de données version 2 pour les 13 indices, écrire le classement (`rapports/etape2/classement.json`), tours dans `outils/boucle.py`, stabilité, défi, reproductibilité, porte 2.
4. Reprendre la bibliographie (2 familles + `docs/recherche/SYNTHESE.md`) pour l'étape 3 et remplir `docs/IDEES.md`.

### Promis au propriétaire, à construire aux étapes 9 à 11
- `MesureCompte.mq5` (caractéristiques réelles, spread par heure, ping), `ExporterTicks.mq5` (ticks du courtier, utile pour le CA60), outil de comparaison « testeur officiel MT5 contre moteur » : voir `docs/A_FAIRE_PAR_MOI.md`.
- L'EA devra reconstruire ses bougies M1 sur le prix milieu à partir des ticks (le laboratoire travaille sur le prix milieu, MT5 dessine ses bougies sur le bid).

### Premiers chiffres de l'étape 2 (provisoires : obtenus avant les corrections du moteur, à refaire)
- Coût / agitation d'une minute (plus bas = mieux), médiane depuis 2024-03 : NAS100 0,28 ; GER40 0,39 ; US30 0,44 ; US500 0,53 ; FRA40 0,61 ; JP225 0,74 ; AUS200 0,88 ; HK50 0,89 ; NETH25 0,92 ; UK100 1,03 ; CHINAH 1,07 ; EUSTX50 1,38 ; E35 2,29 (`rapports/etape2/mesures/`).

### Données scellées
- État : **VERROUILLE**. Jamais ouvertes.
