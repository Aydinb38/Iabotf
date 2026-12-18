"""JUGE — méthodes statistiques du projet ScalpIA (fixées à l'étape 1, puis figées par empreinte SHA-256).

Toutes les fonctions sont déterministes (graine fixe) : relancer donne les mêmes chiffres.

1. Estimation prudente d'une moyenne journalière : bootstrap stationnaire (Politis & Romano, 1994)
   sur les rendements journaliers, borne basse unilatérale à 5 %.
2. Comparaison appariée candidat / champion sur les mêmes journées (même bootstrap, sur les différences).
3. Correction du nombre d'essais : Deflated Sharpe Ratio (Bailey & López de Prado, 2014).
4. Valeur p face au témoin au hasard (rang empirique, correction +1).
5. Valeur p ajustée par la méthode de Šidák quand plusieurs comparaisons finales sont faites.
"""
from __future__ import annotations

import math

import numpy as np

GRAINE = 20261218
NIVEAU_PRUDENT = 0.05      # borne basse unilatérale à 95 %
NIVEAU_BRUIT = 0.10        # un candidat ne remplace le champion que si la borne basse à 90 % de l'écart est > 0
N_TIRAGES = 4000
EULER = 0.5772156649015329


def longueur_bloc(n: int) -> int:
    """Longueur moyenne des blocs : n^(1/3), au moins 2 (règle simple, figée)."""
    return max(2, int(round(n ** (1.0 / 3.0))))


def moyennes_bootstrap(x, n_tirages: int = N_TIRAGES, bloc: int | None = None, graine: int = GRAINE) -> np.ndarray:
    """Distribution bootstrap (stationnaire) de la moyenne de x."""
    x = np.asarray(x, dtype=np.float64)
    n = x.shape[0]
    if n == 0:
        return np.zeros(n_tirages)
    if n == 1:
        return np.full(n_tirages, x[0])
    b = bloc or longueur_bloc(n)
    p = 1.0 / b
    rng = np.random.default_rng(graine)
    debuts = rng.integers(0, n, size=(n_tirages, n))
    saute = rng.random(size=(n_tirages, n)) < p
    saute[:, 0] = True
    idx = np.empty((n_tirages, n), dtype=np.int64)
    idx[:, 0] = debuts[:, 0]
    for j in range(1, n):
        idx[:, j] = np.where(saute[:, j], debuts[:, j], (idx[:, j - 1] + 1) % n)
    return x[idx].mean(axis=1)


def borne_basse(x, niveau: float = NIVEAU_PRUDENT, **kw) -> float:
    """Borne basse unilatérale de la moyenne (quantile `niveau` de la distribution bootstrap)."""
    x = np.asarray(x, dtype=np.float64)
    if x.shape[0] < 2:
        return float("nan")
    return float(np.quantile(moyennes_bootstrap(x, **kw), niveau))


def intervalle(x, bas: float = 0.05, haut: float = 0.95, **kw) -> tuple[float, float]:
    d = moyennes_bootstrap(x, **kw)
    return float(np.quantile(d, bas)), float(np.quantile(d, haut))


def comparaison_appariee(candidat, champion, niveau: float = NIVEAU_BRUIT, **kw) -> dict:
    """Compare deux séries de rendements journaliers alignées sur les mêmes journées.

    Renvoie l'écart moyen, sa borne basse au niveau `niveau`, la probabilité bootstrap que l'écart soit > 0
    et le verdict « au-delà du bruit » (borne basse > 0)."""
    c = np.asarray(candidat, dtype=np.float64)
    h = np.asarray(champion, dtype=np.float64)
    if c.shape != h.shape:
        raise ValueError("séries non alignées : mêmes journées exigées")
    d = c - h
    dist = moyennes_bootstrap(d, **kw)
    bb = float(np.quantile(dist, niveau))
    return {
        "ecart_moyen": float(d.mean()),
        "borne_basse": bb,
        "proba_meilleur": float((dist > 0).mean()),
        "au_dela_du_bruit": bool(bb > 0.0),
        "niveau": niveau,
    }


def sharpe(x) -> float:
    x = np.asarray(x, dtype=np.float64)
    if x.shape[0] < 2:
        return float("nan")
    s = x.std(ddof=1)
    return float(x.mean() / s) if s > 0 else float("nan")


def _phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _phi_inv(p: float) -> float:
    # Acklam (précision ~1e-9), suffisante ici
    if p <= 0.0:
        return -math.inf
    if p >= 1.0:
        return math.inf
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    pl = 0.02425
    if p < pl:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    if p > 1 - pl:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / \
               ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / \
           (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1)


def sharpe_attendu_du_hasard(n_essais: int, variance_sharpes: float) -> float:
    """Sharpe maximal attendu parmi n_essais stratégies sans avantage (Bailey & López de Prado)."""
    if n_essais <= 1 or not (variance_sharpes > 0):
        return 0.0
    n = float(n_essais)
    return math.sqrt(variance_sharpes) * ((1 - EULER) * _phi_inv(1 - 1 / n) + EULER * _phi_inv(1 - 1 / (n * math.e)))


def sharpe_deflate(x, n_essais: int, variance_sharpes: float | None = None) -> dict:
    """Deflated Sharpe Ratio : probabilité que le Sharpe vrai soit > 0 après correction du nombre d'essais.

    x : rendements journaliers du champion ; n_essais : nombre total d'essais comptés par la machine à boucles ;
    variance_sharpes : variance des Sharpe journaliers de tous les essais (si absente : 1/n, valeur prudente
    correspondant à des essais sans avantage)."""
    x = np.asarray(x, dtype=np.float64)
    n = x.shape[0]
    if n < 30:
        return {"dsr": float("nan"), "sharpe": sharpe(x), "sharpe_hasard": float("nan"), "n": n, "n_essais": n_essais}
    sr = sharpe(x)
    m = x.mean()
    s = x.std(ddof=0)
    asym = float(((x - m) ** 3).mean() / s ** 3) if s > 0 else 0.0
    aplat = float(((x - m) ** 4).mean() / s ** 4) if s > 0 else 3.0
    v = variance_sharpes if (variance_sharpes is not None and variance_sharpes > 0) else 1.0 / n
    sr0 = sharpe_attendu_du_hasard(max(1, n_essais), v)
    den = 1 - asym * sr + (aplat - 1) / 4.0 * sr * sr
    if den <= 0:
        den = 1e-12
    z = (sr - sr0) * math.sqrt(n - 1) / math.sqrt(den)
    return {"dsr": _phi(z), "sharpe": sr, "sharpe_hasard": sr0, "asymetrie": asym, "aplatissement": aplat,
            "n": n, "n_essais": int(n_essais), "variance_sharpes": v}


def p_valeur_temoin(score: float, scores_temoin) -> float:
    """Part des témoins au hasard qui font au moins aussi bien (avec correction +1)."""
    t = np.asarray(scores_temoin, dtype=np.float64)
    t = t[np.isfinite(t)]
    return float((1 + (t >= score).sum()) / (1 + t.shape[0]))


def p_sidak(p: float, k: int) -> float:
    """Valeur p ajustée pour k comparaisons (Šidák)."""
    return float(1.0 - (1.0 - min(max(p, 0.0), 1.0)) ** max(1, k))


def p_moyenne_positive(x, **kw) -> float:
    """Valeur p unilatérale (bootstrap) de l'hypothèse « moyenne ≤ 0 »."""
    d = moyennes_bootstrap(x, **kw)
    return float((1 + (d <= 0).sum()) / (1 + d.shape[0]))
