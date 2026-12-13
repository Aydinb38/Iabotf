# Test de fumée de l'EA IABot_Scalper v2.01

Date : 2026-12-13. **Non exécuté par Claude dans MetaTrader 5** : Wine et MT5 ne sont pas disponibles dans le
conteneur (voir `docs/ENVIRONNEMENT.md`). Le test complet en ticks réels dans le testeur MT5 reste à faire par
l'utilisateur ; les étapes sont dans `docs/GUIDE_INSTALLATION.md`.

L'EA a été compilé puis exécuté dans l'émulateur MQL5 du projet (`tools/mql5emu`). La compilation comporte quatre
étapes :
1. lint MQL5 ;
2. compilation C++ stricte, sans aucun avertissement accepté (conversions, masquage, signe, formats) ;
3. compilation optimisée ;
4. version instrumentée AddressSanitizer + UBSan, avec détection des divisions flottantes par zéro.

Commande de compilation (17 s) : `bash tools/mql5emu/build.sh IABot_Scalper/mql5/IABot_Scalper/IABot_Scalper.mq5 <dossier>`.
Les deux runs ci-dessous utilisent la version instrumentée.

## 1. Testeur, un mois (octobre 2025), réglages par défaut

Fichier : `testeur_1mois.txt`.

Commande : `emu_san --data par_eurusd.csv --symbol EURUSD --from 2025-10-01 --to 2025-11-01 --deposit 5000 --leverage 30`.

Résultats :
- 22 trades ; 44 requêtes ; **0 rejet** ; 22 sorties à l'heure (`exit reasons : EA=22`) ;
- aucune erreur de l'assainisseur ni aucun calcul invalide ; code retour 0 ;
- le journal CSV et l'export des trades (`IABot_Scalper_EURUSD_26120101_trades.csv`) sont créés. Le journal a
  5 colonnes sur chaque ligne et l'export en a 13.

## 2. Mode réel simulé, avec redémarrage pendant une position ouverte

Fichiers : `reel_redemarrage.txt`, `journal_apres_redemarrage.csv`, `export_trades_reel.csv`.

Déroulé :
1. Du 2025-10-01 au 2025-10-08 à 14:50 (heure serveur). L'arrêt du terminal est simulé alors qu'une vente ouverte
   à 14:45 est en cours. L'état (positions, historique, variables globales) est sauvegardé.
2. Reprise depuis cet état jusqu'au 2025-10-15, avec le même dossier de fichiers.

Ce qui est vérifié :
- **Reprise de la position.** L'EA retrouve la position ouverte et la clôture à 15:00, à l'heure prévue. On le voit
  dans la ligne `SORTIE` du 2025-10-08 et dans le 6e trade de l'export.
- **Journal.** Il est complété en fin de fichier, avec un seul en-tête. La v2.00 réécrivait le début du fichier à
  chaque redémarrage (voir plus bas).
- **Cotes au journal.** Chaque `ENTREE` et chaque `SORTIE` enregistre le bid, l'ask et le prix exécuté.
  `outils/surveillance.py` en déduit le coût réel par aller-retour.
- **Export des trades.** Il est réécrit après chaque clôture et chaque jour à 00:05 (heure serveur). Il contient les
  10 trades, ceux d'avant le redémarrage compris.
- Bilan quotidien envoyé par notification. 0 rejet, code retour 0.

## 3. Non-régression de la logique de trading

Les trois variantes ont été relancées avec la v2.01 sur 2008-01-01 → 2025-12-01 (`../parite/emulateur_runs_v201.txt`) :
C6 (défaut), C8 et C10. Leurs fichiers de trades sont **identiques octet pour octet** à ceux de la v2.00. La parité
avec le simulateur Python (`../parite/LISEZMOI.md`) reste donc valable.

## Défauts trouvés et corrigés en v2.01

| Défaut (v2.00) | Effet | Correction |
|---|---|---|
| Journal ouvert en `FILE_READ \| FILE_WRITE` sans `FileSeek` | Dans MT5, le fichier s'ouvre au début sans être tronqué. À chaque redémarrage, le journal écrasait donc ses premières lignes et laissait des restes de l'ancien contenu | Testeur : journal neuf à chaque passe. Réel : positionnement en fin de fichier, en-tête seulement si le fichier est vide |
| Détail des décisions contenant des virgules | Une ligne du CSV comptait plus de 5 colonnes | Les virgules du détail sont remplacées par des points-virgules ; format `cle=valeur` |
| Export des trades seulement dans `OnTester` | Aucun fichier pour suivre la démo | Export en réel après chaque clôture, chaque jour et à l'arrêt de l'EA. Nom : `IABot_Scalper_<symbole>_<magic>_trades.csv` |
| Émulateur : `FILE_READ \| FILE_WRITE` ouvert en mode ajout | Masquait le premier défaut | Émulateur aligné sur MT5, avec ajout de `FileSeek`, `FileSize`, `FileTell` et `HistoryDealSelect` |
