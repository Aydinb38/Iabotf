# IABot_Scalper — Expert Advisor MetaTrader 5 (EURUSD)

> **Statut : NON VALIDÉ.** La stratégie livrée échoue à 5 des 11 portes de validation fixées d'avance, et elle a
> perdu sur la dernière année (profit factor 0,84). **L'argent réel est déconseillé.** Ce projet n'est pas un
> conseil financier.

**Ce que fait l'EA.** Il vend l'EURUSD de 13:45 à 14:00, heure de Francfort, juste avant le benchmark de change
européen. Le stop est fixé à 3 fois la volatilité de la fenêtre. Les jours de décision BCE, les jours fériés
TARGET et la période du 24/12 au 02/01 sont exclus. Le risque par trade est de 0,25 %, 0,5 % ou 1 % selon le
profil, avec des garde-fous durs. Aucun paramètre n'a été optimisé.

## Par où commencer

1. `docs/RAPPORT_FINAL.md` : le verdict, les résultats, les risques et les prochaines étapes, en français simple.
2. `docs/GUIDE_INSTALLATION.md` : compilation, backtest dans MT5, démo, arrêt.
3. `docs/SURVEILLANCE.md` : suivi hebdomadaire de la démo et critères d'arrêt.

## Contenu

| Dossier ou fichier | Contenu |
|---|---|
| `mql5/IABot_Scalper/IABot_Scalper.mq5` | L'EA, en un seul fichier |
| `sets/` | Profils Prudent, Standard et Dynamique |
| `docs/` | Règles, préenregistrements, cycles, spécification, validation, revue, guides |
| `outils/` | Outils Python : validation, surveillance, simulateurs, tests |
| `reports/` | Résultats bruts : cycles, parité EA ↔ simulateur, tests de fumée, revue, surveillance |
| `research/` | Rapport de recherche et sources |
| `CHANGELOG.md` | Versions et suivi de la démo |

L'émulateur MQL5 qui a servi à compiler et à tester l'EA hors de MetaTrader se trouve dans `../tools/mql5emu`.
