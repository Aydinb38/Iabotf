# ÉTAT DU PROJET ScalpIA — à relire après chaque coupure ou compaction

**Dernière mise à jour : 2026-12-18 (session 1, début)**

## Étape en cours : 1 — Préparer un laboratoire fiable

### Rituel de reprise
1. Relire `docs/REGLES.md`, puis la fiche `docs/fiches/etape_01.md`.
2. Relire ce fichier, `docs/DECISIONS.md` (dernières lignes) et `docs/IDEES.md`.
3. Vérifier les calculs en route (section ci-dessous) avant d'en relancer.

### Fait
- Dépôt inspecté : il ne contenait que l'ancien bot `IABot_EURUSD` (dossiers `MQL5/`, `tools/`, `results/`, `README.md`) → on n'y touche pas. Aucun `docs/ETAT.md` → démarrage à l'étape 1.
- Session = conteneur Linux cloud (4 cœurs, 15 Go). Machine du propriétaire non rattachée.
- Règles et fiches écrites : `docs/REGLES.md`, `docs/fiches/` (00 + 11 étapes).
- Source de ticks : archive publique Exness (10 indices, 2019-08 → 2026-12). Dukascopy exclu (payant).
- Outils écrits : `labo/donnees/{exness,convertir,telecharger_exness,acces,ranger_scelle}.py`, `labo/{moteur,moteur_ticks,etiquettes,barres,calendrier,couts}.py`, `outils/{stats,score,interdits,scelle,temps}.py`.
- Découpage figé (`labo/config/decoupage.json`) : recherche 2019-08-01 → 2025-11-30 · contrôle 2025-12-01 → 2026-05-31 · **scellé à partir du 2026-06-01** (état VERROUILLE).

### Calculs / agents en route
- Téléchargement + conversion Exness : `rapports/journaux/telechargement_exness.log` (relancer `python3 -m labo.donnees.telecharger_exness --garder-zip` reprend où il s'est arrêté). **Après la fin : lancer `python3 -m labo.donnees.ranger_scelle`** pour déplacer les mois scellés.
- Workflow « scalpia-infra-broker-donnees » (MT5 sous Wine, fiche broker, sources de données) → livrables attendus : `outils/mt5/`, `docs/recherche/mt5_linux.md`, `docs/recherche/fusion_indices.md`, `labo/config/indices_fusion.json`, `docs/recherche/sources_donnees.md`.
- Workflow « scalpia-recherche-bibliographique » → `docs/recherche/sources/*.md`, `docs/recherche/SYNTHESE.md`.

### Prochaine action
1. Finir les juges : témoin au hasard (`outils/temoin.py`), machine à boucles (`outils/boucle.py`), portes (`outils/porte.py`), empreintes (`outils/empreintes.py`), pièges (`outils/tests_pieges.py`).
2. Vérifier le moteur S1 contre le moteur exact au tick sur un mois dense et un mois clairsemé.
3. Contrôle qualité des données (trous, doublons, heures) → `rapports/etape1/qualite_donnees.md`.
4. Relecture des méthodes statistiques et des juges par un sous-agent, puis gel des empreintes, porte 1.

### Données scellées
- État : **VERROUILLE**. Jamais ouvertes. Seule lecture antérieure au découpage : mesure de densité de ticks / spread / trous sur USTEC 2026-11 (aucun test de stratégie), notée dans la justification du découpage.
