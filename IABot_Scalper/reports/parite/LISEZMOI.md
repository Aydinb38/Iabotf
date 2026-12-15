# Parité EA ↔ simulateur (IABot_Scalper v2.00, confirmée pour les v2.01, v2.02 et v2.03)

**v2.03 (2026-12-14, corrections des deuxième et troisième revues et des deux vérifications qui ont suivi,
`docs/REVUE.md` §5 à §8).** Les changements portent sur le fonctionnement en démo et en réel : solde contrôlé
contre l'historique avec une référence enregistrée, dépôts et retraits en transit, relais d'instance, réarmement,
arrêt de sécurité avec une position sans stop, sortie d'urgence à chaque cotation, notifications. Les trades de
C6, C8 et C10 de la v2.03 finale sont **identiques octet pour octet** à ceux de la v2.02, et ceux de C6 à la
référence de la v2.00 (`emu_C6_trades.csv`) : comparaison `cmp`, voir `emulateur_runs_v203.txt`.

**v2.02 (2026-12-13, corrections de la revue indépendante, `docs/REVUE.md`).** Les changements portent sur la
sécurité et le suivi :
- noms de fichiers séparés entre le testeur et le réel ;
- état durable et arrêt de sécurité retenté ;
- dépôts et retraits ;
- verrou d'instance ;
- contrôles de l'horloge et des dates BCE.

La logique de trading n'a pas changé. Les trades de C6, C8 et C10 sont **identiques octet pour octet** à ceux de
la v2.00 : comparaison `cmp`, voir `emulateur_runs_v202.txt`.

**v2.01.** Les changements portaient sur le suivi : journal, export des trades et cotes au journal. Les trades
étaient déjà identiques à ceux de la v2.00 (`emulateur_runs_v201.txt`).

La parité ci-dessous vaut donc pour les quatre versions (`../fumee/LISEZMOI.md`).

Date : 2026-12-13. **Non exécuté par Claude dans MetaTrader 5** (Wine/MT5 indisponibles dans le conteneur, voir
`docs/ENVIRONNEMENT.md`). L'EA a été compilé et exécuté dans l'émulateur MQL5 du projet (`tools/mql5emu` :
lint, compilation stricte sans avertissement, version AddressSanitizer/UBSan). Il a tourné sur le **même fichier de
barres** que le simulateur Python des cycles 2-3 (`outils/strat_fix.py`) : barres M1 OANDA EURUSD converties en heure
serveur Fusion (New York + 7 h), 2008-01-01 → 2025-12-01, spread 1 point minimum.

Commandes : voir l'en-tête de `emulateur_runs.txt` et `outils/check_emu_parity_fix.py`. Les trois runs ont été
relancés le 2026-12-13 avec un nouveau binaire compilé depuis la même source : trades identiques octet pour octet
au premier run.

| Variante | Réglage de l'EA | Trades EA = simulateur | Sorties à l'heure identiques | Écart relatif du stop (médian / max) | Verdict |
|---|---|---|---|---|---|
| C6 (défaut livré) | défauts | 4 329 = 4 329 | 100 % (4 260) | 0,10 % / 0,58 % | **parité exacte** |
| C8 | `InpM2Enabled=true` | 8 658 = 8 658 | 100 % (8 508) | 0,11 % / 0,58 % | **parité exacte** |
| C10 | `InpM2Enabled=true`, `InpM1EntryHHMM=1330` | 8 654 = 8 654 | 99,99 % (8 509 sur 8 510) | 0,09 % / 0,57 % | 1 écart expliqué |

Les écarts relatifs du stop viennent de la volatilité σ : l'EA la calcule sur ses propres barres en heure serveur,
le simulateur sur les mêmes barres converties en UTC. L'écart reste inférieur à 0,6 %.

**L'écart de C10** (entrée vente du 2020-02-27 à 12:30 UTC) : l'EA arrondit le stop au tick, à 1,09677, et le plus
haut de l'ask touche exactement 1,09677 à 12:58:30. Le simulateur garde le stop non arrondi, 1,0967741, qui n'est
pas touché. Il sort donc à l'heure, à 13:00. C'est un effet de frontière de l'arrondi au tick, pas une différence
de logique. Il se produit une fois sur 8 654 trades.

Les règles horaires sont vérifiées sur les minutes de Francfort observées :
- entrée à 13:45 (ancre 14:00, après le 2016-07-01) ou 14:00 (ancre 14:15, avant) ;
- pour C10, entrée à 13:31 au lieu de 13:30 pendant les semaines où les heures d'été américaine et européenne
  divergent (règle « pas d'ordre à 08:30 New York ») ;
- sortie de la jambe L de l'ancien régime à 14:29 au lieu de 14:30 quand 14:30 tombe à 08:30 New York.

Résultats de l'émulateur à titre indicatif : C6 PF 1,16, +50,8 %, drawdown max 7,4 %, réussite 54,5 %.
Conditions du run :
- dépôt 5 000 USD, risque 0,5 %, période 2008-2025, qui contient l'IS des walk-forward ;
- coûts du préréglage de l'émulateur, différents du modèle Fusion des cycles 2 et 3 :
  - spread constant d'un point (0,1 pip) ;
  - commission de 7 USD par lot aller-retour. Celle de Fusion Zero sur EURUSD (4,50 USD par 100 000 USD de
    notionnel) va de 4,29 à 7,22 USD par lot sur 2008-2025 selon le cours, environ 4,6 à 5,4 USD en 2023-2025 ;
    elle ne dépasse 7 USD qu'en 2008, sur 1,7 % des barres de la période (calcul sur les clôtures des barres M1
    OANDA de l'émulateur) ;
  - aucun glissement.

**Ce ne sont pas des résultats hors échantillon** : la validation qui fait foi est celle des cycles 2-3 (`docs/CYCLE2_RESULTATS.md`,
`docs/CYCLE3_RESULTATS.md`) et le holdout (`reports/c2/holdout_C6.json`, PF 0,84, échec).

Fichiers :
- `emulateur_runs.txt` : rapports de l'émulateur ;
- `parite_ea_simulateur.txt` : sorties brutes des trois contrôles ;
- `emu_C6_trades.csv` : trades de l'EA avec les réglages par défaut ;
- `emulateur_runs_v201.txt` : relance de la v2.01 (non-régression) ;
- `emulateur_runs_v202.txt` et `emulateur_runs_v203.txt` : relances des v2.02 et v2.03 (non-régression).
