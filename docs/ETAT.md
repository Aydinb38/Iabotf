# ÉTAT DU PROJET ScalpIA — à relire après chaque coupure ou compaction

**Dernière mise à jour : 2026-12-18, 22:10 UTC (session 1)**

## Étape en cours : 1 (fin) — et étape 2 préparée en avance

### Rituel de reprise
1. Relire `docs/REGLES.md`, puis les fiches `docs/fiches/etape_01.md` et `etape_02.md`.
2. Relire ce fichier, `docs/DECISIONS.md` (dernières lignes) et `docs/IDEES.md`.
3. Vérifier les calculs en route (section ci-dessous) avant d'en relancer.

### Fait (étape 1)
- Données : 13 indices sur 14 en ticks (10 Exness depuis 2019-08, 3 Alpari depuis 2024-03 : NETH25, E35, CHINAH). CA60 : aucune source publique de ticks. Qualité : `rapports/etape1/qualite_donnees.md` (VERDICT OK). Deux sources concordantes : `rapports/etape1/concordance.md` (20/20).
- Découpage figé : recherche jusqu'au 2025-11-30 · contrôle 2025-12-01 → 2026-05-31 (chaque regard compté) · **scellé à partir du 2026-06-01** (VERROUILLE, 0 ouverture).
- Moteur rapide (1 seconde) calibré contre le moteur exact au tick : `rapports/etape1/calibrage_moteur.json` (13 indices dans la tolérance).
- MT5 build 6415 installé sous Wine (`/opt/mt5_scalpia`) : compilation réelle par MetaEditor, testeur en mode « calculs mathématiques ». Le testeur avec ordres refuse de démarrer sans compte (6 essais) → `NON_VERIFIE_DANS_MT5` pour cette partie.
- Rejeu MQL5 des règles du moteur dans le testeur MT5 : 264 000 ordres identiques au bit près avec le moteur Python (`rapports/etape1/verif_mt5_rejeu.json`, 22 essais, 23 contre-épreuves).
- Juges écrits et testés par 60 pièges (à relancer après corrections).

### En route (22:10 UTC)
- Workflow de relecture des juges (`rapports/etape1/relecture/`) : rapport « moteur » reçu (2 remarques bloquantes, 7 importantes, 10 mineures) ; rapports « statistiques » et « machine » + contre-vérifications attendus. **Ne pas modifier les juges avant la fin du workflow.**
- Workflow bibliographie → `docs/recherche/sources/*.md` puis `docs/recherche/SYNTHESE.md`.
- Workflow rejeu MT5 → `outils/verif_mt5.py`, `outils/mt5/VerifMoteur.mq5` (fini pour l'essentiel).
- Bancs de l'étape 2 (provisoires, avant corrections du moteur) : `rapports/journaux/etape2_signaux_ia.log`.

### Prochaines actions
1. Appliquer les corrections confirmées de la relecture (moteur : M01 table des ordres fermés aussitôt, M05 stop dans une seconde à 2 ticks, M06 entrée quand la seconde de décision n'a qu'un tick, M10, M11, M13, M14 ; causalité : M02 à M04 ; M07 critère de calibrage à un seul côté + rejeu au tick des champions ; M08 fin réelle des cotations ; M09 zone de contrôle gardée). Écrire `rapports/etape1/relecture_juges.json`.
2. Relancer calibrage (13 indices), pièges, puis geler les empreintes (`python outils/empreintes.py geler`), passer `python outils/porte.py 1`, écrire `docs/ETAPES.md`.
3. Reconstruire le jeu de données (`python3 -m labo.banc.jeu construire …`, version 2 : fin réelle des cotations) et relancer les bancs de l'étape 2 (`python3 -m labo.banc.etape2 mesures|signaux|ia`).
4. Étape 2 : tours dans `outils/boucle.py`, `rapports/etape2/classement.json`, stabilité, défi, reproductibilité, porte 2.

### Premiers chiffres de l'étape 2 (provisoires, à confirmer après corrections)
- Coût / agitation d'une minute (plus bas = mieux), médiane depuis 2024-03 : NAS100 0,28 (0,09 à 0,13 pendant la séance américaine) ; GER40 0,39 ; US30 0,44 ; US500 0,53 ; FRA40 0,61 ; JP225 0,74 ; AUS200 0,88 ; HK50 0,89 ; NETH25 0,92 ; UK100 1,03 ; CHINAH 1,07 ; EUSTX50 1,38 ; E35 2,29 (`rapports/etape2/mesures/`).
- NAS100, banc de signaux simples hors échantillon : la sortie de zone de bruit gagne chaque année de 2022 à 2025 ; IA simple : gain positif sur les trades longs seulement.

### Données scellées
- État : **VERROUILLE**. Jamais ouvertes.
