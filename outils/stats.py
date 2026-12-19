"""JUGE — méthodes statistiques du projet ScalpIA (fixées à l'étape 1, puis figées par empreinte SHA-256).

Toutes les fonctions sont déterministes (graine fixe) : relancer donne les mêmes chiffres.

1. Estimation prudente d'une moyenne journalière : bootstrap stationnaire (Politis & Romano, 1994) sur la série
   des journées ; borne basse = quantile `NIVEAU_PRUDENT` (2,5 % : le bas de l'intervalle de confiance à 95 %).
   Ce niveau a été choisi par mesure (rapports/etape1/niveau_prudent.json) : sur 140 journées sans aucun gain
   vrai (gains rares et pertes lourdes, journées liées entre elles, queues épaisses), un quantile à 5 % laisse
   passer plus de 5 % de faux gains ; à 2,5 % le taux mesuré reste sous 5 %.
2. Comparaison appariée candidat / champion sur les mêmes journées : valeur p sur les différences journalières,
   la PLUS GRANDE de deux tests (il faut passer les deux) :
     - le bootstrap stationnaire (part des moyennes rééchantillonnées ≤ 0) ;
     - un test de Student sur les moyennes de blocs de journées consécutives (`p_student_par_blocs`). Mesuré avec
       les pièges (outils/tests_pieges.py, B7) : aux seuils très petits qu'impose la correction ci-dessous, le
       bootstrap seul a des queues trop légères sur une série courte (150 journées : 17 % des étapes de bruit pur
       acceptaient un faux progrès, pour 10 % annoncés) ; le test de Student par blocs est exact pour des
       différences normales indépendantes et tient compte du petit nombre de blocs.
   Cette valeur p est corrigée DEUX fois de l'effet de sélection :
     - Šidák sur le nombre de variantes parmi lesquelles le candidat a été choisi (`variantes`) ;
     - dépense du risque d'erreur au fil des comparaisons d'une étape : la k-ième comparaison n'est acceptée que
       sous le seuil NIVEAU_BRUIT / (k × (k + 1)). La somme de ces seuils vaut NIVEAU_BRUIT : la probabilité
       d'accepter au moins un faux progrès pendant toute une étape reste sous 10 %, quel que soit le nombre de tours
       (sans cela, vingt tours de huit variantes fabriquent un « progrès » à partir de bruit pur).
3. Correction du nombre d'essais : Deflated Sharpe Ratio (Bailey & López de Prado, 2014). La variance des Sharpe
   des essais a un plancher : 1 / (nombre de journées des essais), la variance qu'auraient des essais sans avantage.
     Exemple chiffré, écrit avant de voir la moindre donnée scellée : 2 000 essais mesurés sur 1 300 journées
     → Sharpe attendu du meilleur essai sans avantage ≈ 0,096 par jour ; sur 140 journées scellées, le bot doit
     alors montrer un Sharpe journalier d'au moins ≈ 0,24 (≈ 3,8 par an) pour que la ligne 3 du verdict soit vraie.
4. Valeur p face au témoin au hasard (rang empirique, correction +1) ; un score absent ou non fini vaut p = 1.
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit
from scipy import special

GRAINE = 20261218
NIVEAU_PRUDENT = 0.025     # borne basse : bas de l'intervalle de confiance à 95 %
NIVEAU_BRUIT = 0.10        # risque total d'accepter un faux progrès pendant une étape
N_TIRAGES = 10_000
N_TIRAGES_MAX = 2_000_000  # plafond pour les valeurs p très petites des comparaisons
EULER = 0.5772156649015329


def longueur_bloc(n: int) -> int:
    """Longueur moyenne des blocs : n^(1/3), au moins 2 (règle simple, figée)."""
    return max(2, int(round(n ** (1.0 / 3.0))))


@njit(cache=True)
def _moyennes(x, n_tirages, p, graine):
    """Moyennes de `n_tirages` rééchantillonnages stationnaires de x (blocs de longueur géométrique, circulaires)."""
    np.random.seed(graine)
    n = x.shape[0]
    centre = 0.0
    for i in range(n):
        centre += x[i]
    centre /= n
    cumul = np.empty(2 * n + 1)
    cumul[0] = 0.0
    for i in range(2 * n):
        cumul[i + 1] = cumul[i] + (x[i % n] - centre)
    res = np.empty(n_tirages)
    lq = np.log(1.0 - p)
    for b in range(n_tirages):
        reste = n
        s = 0.0
        while reste > 0:
            i = np.random.randint(0, n)
            u = np.random.random()
            longueur = 1 + int(np.log(1.0 - u) / lq)
            if longueur > reste:
                longueur = reste
            s += cumul[i + longueur] - cumul[i]
            reste -= longueur
        res[b] = centre + s / n
    return res


def moyennes_bootstrap(x, n_tirages: int = N_TIRAGES, bloc: int | None = None, graine: int = GRAINE) -> np.ndarray:
    """Distribution bootstrap (stationnaire) de la moyenne de x."""
    x = np.ascontiguousarray(x, dtype=np.float64)
    n = x.shape[0]
    if n == 0:
        return np.zeros(n_tirages)
    if not np.isfinite(x).all():
        raise ValueError("bootstrap : la série contient des valeurs non finies")
    if n == 1:
        return np.full(n_tirages, x[0])
    b = bloc or longueur_bloc(n)
    return _moyennes(x, int(n_tirages), 1.0 / b, int(graine) % (2 ** 32))


def borne_basse(x, niveau: float = NIVEAU_PRUDENT, **kw) -> float:
    """Borne basse unilatérale de la moyenne (quantile `niveau` de la distribution bootstrap)."""
    x = np.asarray(x, dtype=np.float64)
    if x.shape[0] < 2:
        return float("nan")
    return float(np.quantile(moyennes_bootstrap(x, **kw), niveau))


def intervalle(x, bas: float = 0.05, haut: float = 0.95, **kw) -> tuple[float, float]:
    d = moyennes_bootstrap(x, **kw)
    return float(np.quantile(d, bas)), float(np.quantile(d, haut))


def croissance(gains) -> np.ndarray:
    """log(1 + gain du jour) : la croissance du capital réinvesti. Un gain ≤ −100 % (compte ruiné) est une erreur."""
    g = np.asarray(gains, dtype=np.float64)
    if not np.isfinite(g).all():
        raise ValueError("gains du jour non finis")
    if (g <= -1.0).any():
        raise ValueError("gain du jour ≤ −100 % : compte ruiné, la croissance n'est pas définie")
    return np.log1p(g)


def p_moyenne_positive(x, **kw) -> float:
    """Valeur p unilatérale (bootstrap) de l'hypothèse « moyenne ≤ 0 »."""
    d = moyennes_bootstrap(x, **kw)
    return float((1 + (d <= 0).sum()) / (1 + d.shape[0]))


def p_sidak(p: float, k: int) -> float:
    """Valeur p ajustée pour k comparaisons (Šidák)."""
    p = min(max(float(p), 0.0), 1.0)
    k = max(1, int(k))
    return float(-math.expm1(k * math.log1p(-p))) if p < 1.0 else 1.0


def seuil_comparaison(rang: int, niveau: float = NIVEAU_BRUIT) -> float:
    """Seuil de la `rang`-ième comparaison d'une étape : niveau / (rang × (rang + 1)) ; la somme sur tous les rangs
    vaut `niveau`."""
    k = max(1, int(rang))
    return float(niveau) / (k * (k + 1.0))


def p_student_par_blocs(d, bloc: int | None = None) -> float:
    """Valeur p unilatérale de « moyenne ≤ 0 » par un test de Student sur des moyennes de blocs de journées
    consécutives (méthode des « batch means »).

    La série est coupée en m = n // bloc morceaux consécutifs de taille presque égale ; chaque morceau donne
    z = √taille × moyenne (même variance pour tous les morceaux quand la moyenne vraie est nulle), et l'on fait un
    test de Student à m − 1 degrés de liberté sur ces z. Les liens entre journées voisines restent à l'intérieur des
    blocs ; pour des différences normales indépendantes de moyenne nulle, le test est exact. Moins de 3 blocs : 1."""
    d = np.asarray(d, dtype=np.float64)
    n = d.shape[0]
    if n == 0 or not np.isfinite(d).all():
        return 1.0
    m = n // max(1, int(bloc or longueur_bloc(n)))
    if m < 3:
        return 1.0
    z = np.array([math.sqrt(x.shape[0]) * x.mean() for x in np.array_split(d, m)])
    s = float(z.std(ddof=1))
    if not s > 0.0:
        return 0.0 if z.mean() > 0.0 else 1.0
    return float(special.stdtr(m - 1, -math.sqrt(m) * float(z.mean()) / s))


def comparaison_appariee(candidat, champion, rang: int = 1, variantes: int = 1, niveau: float = NIVEAU_BRUIT,
                         graine: int = GRAINE, bloc: int | None = None, n_tirages_max: int = N_TIRAGES_MAX) -> dict:
    """Compare deux séries journalières alignées sur les mêmes journées (ex. croissances du candidat et du champion).

    rang      : numéro de cette comparaison dans l'étape (compté par outils/essais.py), 1 pour la première ;
    variantes : nombre de variantes parmi lesquelles le candidat a été choisi avant d'être présenté.
    Valeur p : la plus grande de celle du bootstrap et de celle du test de Student par blocs.
    « Au-delà du bruit » : écart moyen > 0 et valeur p corrigée (Šidák) sous le seuil du rang.
    Le grand tirage du bootstrap (jusqu'à `n_tirages_max`) n'est fait que si le test par blocs passe déjà : sinon
    la décision est acquise, et le tirage ordinaire suffit à chiffrer la valeur p."""
    c = np.asarray(candidat, dtype=np.float64)
    h = np.asarray(champion, dtype=np.float64)
    if c.shape != h.shape:
        raise ValueError("séries non alignées : mêmes journées exigées")
    d = c - h
    variantes = max(1, int(variantes))
    seuil = seuil_comparaison(rang, niveau)
    seuil_brut = float(-math.expm1(math.log1p(-seuil) / variantes))        # valeur p brute à atteindre
    n_tir = int(min(n_tirages_max, max(N_TIRAGES, math.ceil(200.0 / seuil_brut))))
    hors_de_portee = bool(1.0 / (n_tir + 1.0) >= seuil_brut)
    n_diff = int((d != 0).sum())
    if d.shape[0] < 2 or n_diff == 0:
        return {"ecart_moyen": float(d.mean()) if d.shape[0] else 0.0, "borne_basse": 0.0, "p_valeur": 1.0,
                "p_bootstrap": 1.0, "p_student_blocs": 1.0,
                "p_ajustee": 1.0, "seuil": seuil, "seuil_brut": seuil_brut, "rang": int(rang), "variantes": variantes,
                "au_dela_du_bruit": False, "niveau": niveau, "n_tirages": 0, "n_jours_differents": n_diff,
                "hors_de_portee": hors_de_portee}
    if not np.isfinite(d).all():
        raise ValueError("comparaison : les séries contiennent des valeurs non finies")
    p_blocs = p_student_par_blocs(d, bloc)
    if not p_blocs < seuil_brut:
        n_tir = min(n_tir, N_TIRAGES)                       # décision acquise : inutile de tirer des millions de fois
    dist = moyennes_bootstrap(d, n_tirages=n_tir, bloc=bloc, graine=graine)
    p_boot = float((1 + (dist <= 0).sum()) / (1 + dist.shape[0]))
    p = max(p_boot, p_blocs)
    p_aj = p_sidak(p, variantes)
    return {
        "ecart_moyen": float(d.mean()),
        "borne_basse": float(np.quantile(dist, min(0.5, seuil_brut))),
        "p_valeur": p,
        "p_bootstrap": p_boot,
        "p_student_blocs": p_blocs,
        "p_ajustee": p_aj,
        "seuil": seuil,
        "seuil_brut": seuil_brut,
        "rang": int(rang),
        "variantes": variantes,
        "au_dela_du_bruit": bool(d.mean() > 0.0 and p_aj < seuil),
        "niveau": niveau,
        "n_tirages": int(dist.shape[0]),
        "n_jours_differents": n_diff,
        "hors_de_portee": hors_de_portee,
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


def sharpe_deflate(x, n_essais: int, variance_sharpes: float | None = None, jours_des_essais: int | None = None) -> dict:
    """Deflated Sharpe Ratio : probabilité que le Sharpe vrai soit > 0 après correction du nombre d'essais.

    x                 : série journalière du champion (sur les données jugées) ;
    n_essais          : nombre total d'essais, compté automatiquement (outils/essais.py) ;
    variance_sharpes  : variance des Sharpe journaliers enregistrés pour ces essais (None si inconnue) ;
    jours_des_essais  : nombre de journées sur lesquelles les essais ont été mesurés (None : celui de x).
    Variance utilisée : max(variance_sharpes, 1 / jours_des_essais) — jamais moins que celle d'essais sans avantage."""
    x = np.asarray(x, dtype=np.float64)
    n = x.shape[0]
    n_essais = max(1, int(n_essais))
    if n < 30 or not np.isfinite(x).all():
        return {"dsr": float("nan"), "sharpe": sharpe(x) if np.isfinite(x).all() else float("nan"),
                "sharpe_hasard": float("nan"), "n": int(n), "n_essais": n_essais}
    sr = sharpe(x)
    if not math.isfinite(sr):
        return {"dsr": float("nan"), "sharpe": sr, "sharpe_hasard": float("nan"), "n": int(n), "n_essais": n_essais}
    m = x.mean()
    s = x.std(ddof=0)
    asym = float(((x - m) ** 3).mean() / s ** 3) if s > 0 else 0.0
    aplat = float(((x - m) ** 4).mean() / s ** 4) if s > 0 else 3.0
    t_essais = int(jours_des_essais) if (jours_des_essais is not None and jours_des_essais >= 2) else n
    plancher = 1.0 / t_essais
    v = max(float(variance_sharpes), plancher) if (variance_sharpes is not None and math.isfinite(variance_sharpes)
                                                    and variance_sharpes > 0) else plancher
    sr0 = sharpe_attendu_du_hasard(n_essais, v)
    den = 1 - asym * sr + (aplat - 1) / 4.0 * sr * sr
    if den <= 0:
        den = 1e-12
    z = (sr - sr0) * math.sqrt(n - 1) / math.sqrt(den)
    return {"dsr": _phi(z), "sharpe": sr, "sharpe_hasard": sr0, "asymetrie": asym, "aplatissement": aplat,
            "n": int(n), "n_essais": n_essais, "variance_sharpes": v, "plancher_variance": plancher,
            "jours_des_essais": t_essais}


def p_valeur_temoin(score, scores_temoin) -> float:
    """Part des témoins au hasard qui font au moins aussi bien (avec correction +1).
    Un score absent ou non fini ne bat personne : p = 1."""
    try:
        s = float(score)
    except (TypeError, ValueError):
        return 1.0
    if not math.isfinite(s):
        return 1.0
    t = np.asarray(scores_temoin, dtype=np.float64)
    t = t[np.isfinite(t)]
    if t.shape[0] == 0:
        return 1.0
    return float((1 + (t >= s).sum()) / (1 + t.shape[0]))
