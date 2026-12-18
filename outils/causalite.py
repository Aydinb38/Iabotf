"""JUGE — détection d'une stratégie (ou d'un calcul de variables) qui lit le futur.

Principe : une décision prise à l'instant T ne doit dépendre que de ce qui était connu à T, c'est-à-dire
    - toutes les secondes strictement antérieures à T, en entier ;
    - de la seconde de décision elle-même, seulement sa première cotation (l'ouverture) : c'est le tick qui
      déclenche la décision dans MT5.
On prend le générateur (fonction qui transforme les données de marché en décisions ou en variables), on le fait
tourner sur les vraies données, puis sur des données où TOUT ce qui suit T a été modifié (prix décalés par une
marche au hasard, nombre de ticks et spread changés). Les lignes datées ≤ T doivent être identiques au bit près.
Si une seule change, le générateur a regardé après T : il lit le futur.

Les instants T sont pris parmi les instants de décision eux-mêmes (pour attraper l'erreur classique « j'utilise la
clôture de la bougie que je suis en train d'ouvrir ») et à des secondes quelconques.

    from outils import causalite
    rapport = causalite.verifier(generateur, marche)       # rapport["causal"] doit être True
"""
from __future__ import annotations

import numpy as np

GRAINE = 20261218
COLONNES_PRIX = ("mo", "mh", "ml", "mc")
COLONNES_AUTRES = ("n", "demi", "spread_source")


def perturber_apres(marche: dict, t_coupe: int, graine: int = GRAINE) -> dict:
    """Copie du marché où tout ce qui suit l'instant t_coupe est modifié.

    La seconde qui contient la première cotation à partir de t_coupe garde son ouverture (connue à la décision) ;
    son plus haut, son plus bas, sa clôture et toutes les secondes suivantes sont décalés."""
    sec = np.asarray(marche["sec"])
    m = sec.shape[0]
    k = int(np.searchsorted(sec, t_coupe, side="left"))
    out = {c: (np.array(v, copy=True) if isinstance(v, np.ndarray) else v) for c, v in marche.items()}
    if k >= m:
        return out
    rng = np.random.default_rng(graine + int(t_coupe % 1000003))
    niveau = float(np.asarray(marche["mc"], dtype=np.float64)[max(0, k - 1)])
    pas = max(1e-9, 2e-5 * abs(niveau))
    saut = rng.choice(np.array([-1.0, 1.0])) * 0.005 * abs(niveau)
    delta = np.clip(np.cumsum(rng.normal(0.0, pas, size=m - k)) + saut, -0.10 * abs(niveau), 0.10 * abs(niveau))
    for c in COLONNES_PRIX:
        if c in out:
            out[c] = out[c].astype(np.float64, copy=True)
            out[c][k:] = out[c][k:] + delta
    if "mo" in out:
        ouverture = float(np.asarray(marche["mo"], dtype=np.float64)[k])
        out["mo"][k] = ouverture                              # la cotation de décision reste connue
        if "mh" in out:
            out["mh"][k] = max(out["mh"][k], ouverture)
        if "ml" in out:
            out["ml"][k] = min(out["ml"][k], ouverture)
    for c in COLONNES_AUTRES:
        if c in out and isinstance(out[c], np.ndarray) and out[c].shape[:1] == (m,):
            v = out[c].astype(np.float64, copy=True)
            debut = k + 1 if c != "n" else k                  # le nombre de ticks de la seconde de décision est futur
            if debut < m:
                v[debut:] = v[debut:] * rng.uniform(1.5, 3.0, size=m - debut) + (1.0 if c == "n" else 0.0)
            out[c] = v.astype(out[c].dtype, copy=False) if np.issubdtype(out[c].dtype, np.floating) \
                else np.minimum(np.round(v), np.iinfo(out[c].dtype).max).astype(out[c].dtype)
    return out


def _lignes_avant(sortie: dict, cle_temps: str, t_coupe: int) -> tuple[np.ndarray, dict]:
    t = np.asarray(sortie[cle_temps])
    garde = t <= t_coupe
    n = t.shape[0]
    cols = {}
    for c, v in sortie.items():
        if isinstance(v, np.ndarray) and v.shape[:1] == (n,):
            cols[c] = v[garde]
    return t[garde], cols


def _egal(a: np.ndarray, b: np.ndarray, tolerance: float) -> bool:
    if a.shape != b.shape:
        return False
    if a.dtype.kind in "fc" or b.dtype.kind in "fc":
        a = a.astype(np.float64)
        b = b.astype(np.float64)
        nan = np.isnan(a) & np.isnan(b)
        if tolerance > 0:
            return bool(np.all(nan | (np.abs(a - b) <= tolerance * (1.0 + np.abs(a)))))
        return bool(np.all(nan | (a == b)))
    return bool(np.array_equal(a, b))


def verifier(generateur, marche: dict, cle_temps: str = "t_dec", n_coupes: int = 8, graine: int = GRAINE,
             tolerance: float = 0.0) -> dict:
    """Vérifie que `generateur(marche)` (dict de tableaux alignés, dont `cle_temps`) ne lit pas le futur."""
    complet = generateur(marche)
    t = np.asarray(complet[cle_temps])
    if t.shape[0] < 20:
        return {"causal": False, "raison": "trop peu de lignes pour juger (moins de 20)", "n_lignes": int(t.shape[0])}
    rng = np.random.default_rng(graine)
    sec = np.asarray(marche["sec"])
    tu = np.unique(t)
    lo, hi = int(0.25 * tu.shape[0]), max(int(0.25 * tu.shape[0]) + 1, int(0.97 * tu.shape[0]))
    n_dec = max(2, (2 * n_coupes) // 3)
    coupes = [int(x) for x in tu[rng.integers(lo, hi, size=n_dec)]]
    s_lo, s_hi = int(0.25 * sec.shape[0]), int(0.97 * sec.shape[0])
    coupes += [int(sec[i]) for i in rng.integers(s_lo, max(s_lo + 1, s_hi), size=max(1, n_coupes - n_dec))]
    ecarts = []
    for T in coupes:
        modifie = generateur(perturber_apres(marche, T, graine))
        ta, ca = _lignes_avant(complet, cle_temps, T)
        tb, cb = _lignes_avant(modifie, cle_temps, T)
        if ta.shape != tb.shape or not np.array_equal(ta, tb):
            ecarts.append({"coupe": T, "colonne": cle_temps, "detail": f"{ta.shape[0]} lignes contre {tb.shape[0]}"})
            continue
        for c in ca:
            if c not in cb or not _egal(ca[c], cb[c], tolerance):
                nb = -1
                if c in cb and ca[c].shape == cb[c].shape:
                    a, b = ca[c].astype(np.float64), cb[c].astype(np.float64)
                    dif = ~((a == b) | (np.isnan(a) & np.isnan(b)))
                    nb = int(dif.reshape(dif.shape[0], -1).any(axis=1).sum())
                ecarts.append({"coupe": T, "colonne": c, "lignes_differentes": nb})
    return {"causal": len(ecarts) == 0, "n_coupes": len(coupes), "n_lignes": int(t.shape[0]), "ecarts": ecarts[:50],
            "methode": "données modifiées après l'instant de coupe ; les lignes datées avant ou à la coupe doivent rester identiques"}
