"""Bougies d'une minute construites à partir de la couche S1 (prix milieu) et grille régulière.

Les bougies imitent celles de MT5 : une bougie n'existe que si au moins un tick est arrivé dans la minute ;
son heure est le début de la minute ; clôture = dernier prix de la minute.
"""
from __future__ import annotations

import numpy as np
from numba import njit


@njit(cache=True)
def _minutes(sec, mo, mh, ml, mc, n):
    m = sec.shape[0]
    # nombre de minutes distinctes
    nb = 0
    dern = -1
    for i in range(m):
        k = sec[i] // 60
        if k != dern:
            nb += 1
            dern = k
    t = np.empty(nb, np.int64)
    o = np.empty(nb, np.float64)
    h = np.empty(nb, np.float64)
    l = np.empty(nb, np.float64)
    c = np.empty(nb, np.float64)
    ns = np.zeros(nb, np.int32)
    nt = np.zeros(nb, np.int64)
    premier = np.empty(nb, np.int64)     # index S1 de la première seconde de la minute
    j = -1
    dern = -1
    for i in range(m):
        k = sec[i] // 60
        if k != dern:
            j += 1
            dern = k
            t[j] = k * 60
            o[j] = mo[i]
            h[j] = mh[i]
            l[j] = ml[i]
            premier[j] = i
        else:
            if mh[i] > h[j]:
                h[j] = mh[i]
            if ml[i] < l[j]:
                l[j] = ml[i]
        c[j] = mc[i]
        ns[j] += 1
        nt[j] += n[i]
    return t, o, h, l, c, ns, nt, premier


def bougies_m1(marche: dict) -> dict:
    """marche : sortie de acces.charger_milieu. Renvoie t (début de minute), o, h, l, c, ns (secondes actives), nt (ticks)."""
    t, o, h, l, c, ns, nt, premier = _minutes(
        np.ascontiguousarray(marche["sec"], dtype=np.int64), np.ascontiguousarray(marche["mo"]),
        np.ascontiguousarray(marche["mh"]), np.ascontiguousarray(marche["ml"]), np.ascontiguousarray(marche["mc"]),
        np.ascontiguousarray(marche["n"]).astype(np.int64))
    return {"t": t, "o": o, "h": h, "l": l, "c": c, "ns": ns, "nt": nt, "premier": premier}


def agreger(b: dict, minutes: int) -> dict:
    """Agrège des bougies M1 en bougies de `minutes` minutes (alignées sur l'heure UTC)."""
    k = b["t"] // (60 * minutes)
    chg = np.concatenate([[True], k[1:] != k[:-1]])
    deb = np.where(chg)[0]
    fin = np.concatenate([deb[1:], [k.shape[0]]])
    return {
        "t": k[deb] * 60 * minutes,
        "o": b["o"][deb],
        "h": np.maximum.reduceat(b["h"], deb),
        "l": np.minimum.reduceat(b["l"], deb),
        "c": b["c"][fin - 1],
        "ns": np.add.reduceat(b["ns"], deb),
        "nt": np.add.reduceat(b["nt"], deb),
    }
