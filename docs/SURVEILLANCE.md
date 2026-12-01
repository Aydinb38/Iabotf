# Surveillance, incubation et règles d'arrêt

## 1. Incubation en démo (avant tout argent réel)

- **Durée minimale : 3 mois et 50 positions** sur un compte démo IC Markets Raw, avec le profil prévu pour le réel.
- Chaque mois, exportez l'historique (Boîte à outils → Historique → clic droit → Rapport) et comparez-le aux bandes ci-dessous (profil Équilibré, 2 000 €).

| Repère mensuel (Équilibré, 0,30 %) | Attendu (historique 2007-2025, coûts IC Raw) |
|---|---|
| Positions par mois | 34 à 71 dans 80 % des mois (51 en moyenne) |
| Positions gagnantes | environ 74 % par position (MT5 affiche 78-79 %, car il compte les clôtures partielles) |
| Mois positifs | environ 7 sur 10 |
| Mois médian | +1,6 % (attente prudente : environ la moitié) |
| Pire mois « normal » (10 % des mois sont pires) | −2,65 % ; pire mois en 19 ans : −5,4 % |

Les exécutions démo sont souvent plus favorables qu'en réel. Si la démo est déjà nettement sous ces repères, ne passez pas en réel.

## 2. Règles d'arrêt (décidées à l'avance, à ne pas renégocier)

| Situation | Action |
|---|---|
| Le robot affiche « ARRÊT : drawdown max atteint » | Il a fermé ses positions et s'est arrêté. **Ne le réarmez pas tout de suite.** Repassez en démo et envoyez-moi l'historique. |
| Drawdown au-delà du p99 Monte Carlo du profil (Prudent 16 %, Équilibré 23 %, Dynamique 29 %, Maximum 34 %) | Arrêt et enquête : c'est hors des 99 % de scénarios simulés. |
| 6 mois consécutifs négatifs, ou PF glissant sur 200 positions < 0,9 | Retour en démo et revalidation. |
| Moins de 30 ou plus de 120 positions par mois | Vérifier l'heure serveur, le spread et le symbole. |
| Spread moyen relevé > 0,3 pip aux heures de trading, ou commission > 7 € par lot | Le coût mange l'avantage : comparer avec un autre compte Raw. |

## 3. Contrôle trimestriel (15 minutes)

1. Exporter les positions réelles en CSV : rapport MT5, ou export automatique du testeur sur la période récente.
2. Lancer `python outils/validation.py trades.csv --depot <capital> --essais 500 --par-jour`.
3. Comparer avec `docs/VALIDATION.md`. **Ne pas retoucher les réglages** pour « coller » au dernier trimestre : c'est la première cause d'échec des robots (surapprentissage). Une modification ne s'envisage qu'après une revalidation complète (walk-forward + Monte Carlo).
4. Taguer la version (git) et noter le bilan dans `CHANGELOG.md`.

## 4. Ce qui ne doit jamais être fait

- Augmenter la mise après une série de pertes (martingale), ou la doubler après une bonne série.
- Désactiver le stop loss, le coupe-circuit ou la perte journalière maximale.
- Mettre le même robot avec le même numéro magique sur deux graphiques.
- Passer en réel avec un capital dont la perte vous mettrait en difficulté. 73 % des comptes CFD de particuliers perdent de l'argent chez ce courtier.
