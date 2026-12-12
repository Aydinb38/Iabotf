# Cycle 1 — résultats du walk-forward pré-enregistré (2026-12-12)

Protocole : `docs/PREREG.md` (§1-3 et addendum 1, tous écrits avant le premier lancement). Données : OANDA M1
(prix moyens, bid = mid − spread/2), coûts Fusion Markets Zero (spread moyen publié × profil horaire q75,
glissement estimé, commission), séances incomplètes exclues. Walk-forward glissant IS 24 mois / OOS 6 mois /
pas 6 mois, 35 fenêtres OOS de 2008-07 à 2025-11, choix au centre du plateau par t-stat, fenêtre à plat si aucun
réglage positif en IS. Holdout (≥ 2025-12-01) non chargé. Résultats en R nets (R = distance du stop dur).

| Candidat | Symbole | Grille | Trades OOS | Réussite | PF OOS | Espérance OOS | t | WFE | Fenêtres + | Points > 0 (période entière) | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| C1 zone de bruit + VWAP | NAS100 | 60 | 2 138 | 39,3 % | 1,076 | +0,0092 R | 1,11 | 5,22* | 57 % | 19/60 | échec (t < 2, PF < 1,15, fenêtres < 60 %) |
| C2 momentum de fin de séance | NAS100 | 12 | 1 309 | 47,8 % | 1,045 | +0,0118 R | 0,56 | n.d. | 20 % | 0/12 | échec |
| C3 retour au VWAP | NAS100 | 24 | 620 | 36,8 % | 0,778 | −0,126 R | −2,78 | n.d. | 6 % | 0/24 | échec net |
| C4 cassure du range d'ouverture | NAS100 | 18 | 1 641 | 37,8 % | 0,972 | −0,016 R | −0,47 | n.d. | 26 % | 0/18 | échec |
| C5 zone de bruit (or, exploratoire) | XAUUSD | 60 | 1 865 | 37,1 % | 1,130 | +0,0103 R | 1,52 | 0,66 | 57 % | 25/60 | échec (t < 2, PF < 1,15, fenêtres < 60 %) |

\* WFE peu significatif : les rendements IS choisis sont proches de zéro. « n.d. » : somme des rendements IS ≤ 0.
Fichiers : `reports/wf/<candidat>_<symbole>_detail.csv` (fenêtres), `_grid_full.csv` (chaque point de grille sur
toute la période), `_oos_trades.csv` (trades OOS concaténés), journal : `docs/JOURNAL_ESSAIS.md`.

## Lecture

- **Aucun candidat ne passe les critères fixés d'avance** (t ≥ 2, PF ≥ 1,15, WFE ≥ 0,5, ≥ 60 % de fenêtres +).
- C1 (la piste la mieux documentée) : avec les règles exactes de l'article (VM 1, 14 jours, décisions toutes les
  30 min), le Nasdaq CFD donne 0,92 aller-retour par jour (cohérent avec ~1,8 ordre/jour publié) et une espérance
  nette de −0,013 à −0,015 R par trade sur 2003-2025, soit un avantage brut proche de zéro une fois retiré le coût
  (~0,014 R). Les fenêtres 2008-2012 sont négatives, les gains viennent de 2013-2025 et restent non significatifs.
  Cohérent avec les répliques indépendantes récentes (Sharpe ~0,35-0,39 hors échantillon) et avec l'échec des
  432 règles intraday testées sur CFD par un praticien (notes PR-28).
- C3 (retour au VWAP) et C4 (ORB) perdent sur toutes les combinaisons : ils sont rejetés sans ambiguïté.
- C5 (or) est le moins mauvais en t mais reste non significatif.

## Décision (règle du §3 de PREREG.md)

Retour en conception, **cycle 2 sur 3**. Les couches transverses (régime, méta-labeling) ne s'appliquent qu'à un
candidat survivant : elles ne sont pas testées sur C1-C5 (les résultats par fenêtre ayant été vus, un filtre ajouté
maintenant serait du sur-ajustement). Le cycle 2 part d'hypothèses nouvelles tirées de la recherche (flux des
fixings de change, saisonnalité de session), pré-enregistrées avant tout test.
