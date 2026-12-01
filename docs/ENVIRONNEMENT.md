# Environnement

## Compte de l'utilisateur (cadrage du 26/11/2026)

| Élément | Valeur | Source |
|---|---|---|
| Courtier | IC Markets, compte **Raw Spread**, MetaTrader 5 | Réponse de l'utilisateur |
| Entité | IC Markets (EU) Ltd (CySEC) : client en France | Supposé d'après la langue et la devise. À confirmer dans l'espace client. |
| Capital / devise | 2 000 € (compte en EUR) | Réponse de l'utilisateur |
| Levier | 1:30 sur les paires majeures (client particulier UE) ; 1:2 sur les cryptos | ESMA / IC Markets EU (research/notes_DEF) |
| Marge | 1 lot EURUSD ≈ 3 333 € de marge : environ 0,6 lot ouvert au maximum avec 2 000 € | Calcul |
| Commission | **3,25 € par lot et par côté, soit 6,50 € aller-retour** (compte EUR) ; 3,50 USD par côté pour un compte USD | IC Markets, tableau MT4 et fiche produit. À vérifier sur le premier trade démo. |
| Spread EURUSD | environ 0,1 pip en moyenne aux heures liquides | IC Markets (EU) |
| EURUSD | contrat 100 000 ; lot min 0,01 ; pas 0,01 ; stops level 0 ; freeze level 0 ; hedging autorisé ; EA autorisés ; 200 ordres max | IC Markets |
| Heure serveur | GMT+2 l'hiver, GMT+3 pendant l'heure d'été **américaine** | IC Markets ; règle codée dans l'EA |
| Horaires Forex | lundi 00:01 → vendredi 23:57 (heure serveur), pause 23:59-00:01 | IC Markets |
| Serveurs | Equinix NY4 (New York) : choisir un VPS à New York | IC Markets |
| Avertissement officiel | 73,46 % des comptes CFD de particuliers perdent de l'argent chez ce fournisseur | IC Markets (EU) |
| Drawdown toléré | « le meilleur rendement possible sans rien perdre » : réponse contradictoire, donc défaut **20 %** (profil Équilibré) | Décision documentée dans `docs/RAPPORT_FINAL.md` |
| Marchés | « étudie absolument tout et prends le meilleur » : EURUSD (en place), crypto BTC 7j/7 étudiée | Réponse de l'utilisateur |

## Machine de travail de Claude

- Conteneur Linux dans le cloud : **MetaTrader 5 n'y tourne pas** (Windows uniquement).
- **Émulateur MQL5** du dépôt (`tools/mql5emu/`). Il traduit le vrai fichier `.mq5` en C++, le compile en mode strict (`-Wall -Wextra -Werror`) puis l'exécute sur des bougies M1 (4 ticks par minute : ouverture, haut/bas, bas/haut, clôture) avec le spread réel de chaque minute.
- **Simulateur rapide** (`tools/research/v14lib.py`, numba) pour le walk-forward et les variantes. Il est plus prudent que l'émulateur sur les sorties « dès que le seuil est atteint ».
- Les résultats « émulateur » et « simulateur » **ne sont pas exécutés dans MT5**. Le testeur MT5 de l'utilisateur, en ticks réels, reste la référence finale.

## Données

| Fichier | Contenu | Usage |
|---|---|---|
| `data/m1/EURUSD_MT5c.csv` | EURUSD M1 2007-2025, export MT5 réel (heure serveur GMT+2/+3, spread réel par minute), nettoyé des pics de flux | Développement et validation |
| `data/m1/EURUSD_MT5c_IC.csv` | Idem, spread − 8 points (plancher 1 point) : modèle IC Markets Raw ; commission ajoutée à part | Tests aux coûts IC Markets |
| `data/m1/EURUSD_OOS2026.csv` | EURUSD M1 mars → 25 sept. 2026 (getdata.finance, UTC converti, sans spread) | Contrôle 2026 (déjà vu par les versions précédentes) |
| `data/fresh/EURUSD_HD_2026SN.csv` | EURUSD M1 1er sept. → 13 nov. 2026 (HistData) | **Holdout** : seule la période après le 25/09/2026 n'a jamais été vue |
| `data/fresh/EURUSD_DUKA_2026Q4.csv` | EURUSD M1 BID/ASK Dukascopy (flux ECN), 20 sept. → 30 nov. 2026 | Holdout bis. Le téléchargement est limité en débit et était encore en cours au moment de la rédaction. |
| `data/raw/binance_btc_1h/` | BTCUSDT H1 Binance, janv. 2018 → oct. 2026 | Étude du module crypto 7j/7 |
| `data/calendar.csv` | Calendrier économique ForexFactory 2007 → avril 2025 | Filtres de recherche |

Pour régénérer les données : `tools/data/fetch_data.sh`, puis `tools/data/dukascopy_m1.py EURUSD 2026-09-20 2026-11-30 data/fresh/EURUSD_DUKA_2026Q4.csv`.
