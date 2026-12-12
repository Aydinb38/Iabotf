"""feat.py - briques de seance pour les strategies intrajournalieres (heure locale de la bourse).

Toutes les fonctions travaillent sur des barres M1 (t en UTC) et n'utilisent que l'information disponible a la
CLOTURE de chaque barre (pas de look-ahead).  Les seances sont definies en heure locale (New York, Londres,
Francfort...) via les regles d'heure d'ete de data.py.
"""
import numpy as np
from numba import njit

import data


def local_minutes(t_utc, zone):
    """Minute du jour en heure locale (0..1439) et identifiant de jour local."""
    if zone == "ny":
        off = data.ny_offset(t_utc)
    elif zone == "london":
        off = data.london_offset(t_utc)
    elif zone == "frankfurt":
        off = data.london_offset(t_utc) + 3600       # CET/CEST = Londres + 1 h (memes dates de changement)
    elif zone == "tokyo":
        off = np.full(len(t_utc), 9 * 3600, np.int64)   # JST, pas d'heure d'ete
    elif zone == "utc":
        off = np.zeros(len(t_utc), np.int64)
    else:
        raise ValueError(zone)
    lt = np.asarray(t_utc, np.int64) + off
    return ((lt % 86400) // 60).astype(np.int64), (lt // 86400).astype(np.int64)


@njit(cache=True)
def _session_arrays(mins, day, o, h, l, c, v, open_min, close_min):
    """Pour chaque barre : indice de seance (-1 hors seance), minute depuis l'ouverture, prix d'ouverture de la
    seance, VWAP depuis l'ouverture (a la cloture de la barre), plus haut/bas depuis l'ouverture."""
    n = len(mins)
    sess = np.full(n, -1, np.int64)
    k_min = np.full(n, -1, np.int64)
    sopen = np.full(n, np.nan)
    vwap = np.full(n, np.nan)
    shi = np.full(n, np.nan)
    slo = np.full(n, np.nan)
    cur_day = -1
    sid = -1
    pv = 0.0
    vv = 0.0
    hi = -1e300
    lo = 1e300
    op = np.nan
    for i in range(n):
        m = mins[i]
        if m < open_min or m >= close_min:
            continue
        if day[i] != cur_day:
            cur_day = day[i]
            sid += 1
            pv = 0.0
            vv = 0.0
            hi = -1e300
            lo = 1e300
            op = o[i]
        typ = (h[i] + l[i] + c[i]) / 3.0
        w = v[i] if v[i] > 0 else 1.0
        pv += typ * w
        vv += w
        if h[i] > hi:
            hi = h[i]
        if l[i] < lo:
            lo = l[i]
        sess[i] = sid
        k_min[i] = m - open_min
        sopen[i] = op
        vwap[i] = pv / vv
        shi[i] = hi
        slo[i] = lo
    return sess, k_min, sopen, vwap, shi, slo


def session(d, zone, open_min, close_min):
    mins, day = local_minutes(d["t"], zone)
    v = d.get("v")
    if v is None:
        v = np.ones(len(d["t"]))
    sess, k, sopen, vwap, shi, slo = _session_arrays(mins, day, d["o"], d["h"], d["l"], d["c"],
                                                     np.asarray(v, float), open_min, close_min)
    return {"mins": mins, "day": day, "sess": sess, "k": k, "sopen": sopen, "vwap": vwap, "shi": shi, "slo": slo}


@njit(cache=True)
def _noise_sigma(sess, k, c, sopen, nsess, lookback, length):
    """sigma[i] = moyenne, sur les `lookback` seances PRECEDENTES, de |c/open - 1| a la meme minute de seance."""
    mat = np.full((nsess, length), np.nan)
    for i in range(len(c)):
        if sess[i] >= 0 and 0 <= k[i] < length:
            mat[sess[i], k[i]] = abs(c[i] / sopen[i] - 1.0)
    out = np.full(len(c), np.nan)
    for i in range(len(c)):
        s = sess[i]
        if s < lookback or k[i] < 0 or k[i] >= length:
            continue
        acc = 0.0
        cnt = 0
        for j in range(s - lookback, s):
            x = mat[j, k[i]]
            if not np.isnan(x):
                acc += x
                cnt += 1
        if cnt >= lookback // 2:
            out[i] = acc / cnt
    return out


def drop_short_sessions(S, length, min_frac=0.8, max_early=10):
    """Exclut les seances incompletes (feries, demi-seances, trous de donnees) : derniere barre plus de `max_early`
    minutes avant la fermeture, ou moins de `min_frac` des minutes attendues.  Renumerote les seances restantes."""
    sess = S["sess"].copy()
    idx = np.flatnonzero(sess >= 0)
    if len(idx) == 0:
        return S, 0
    ids = sess[idx]
    nsess = int(ids.max()) + 1
    cnt = np.bincount(ids, minlength=nsess)
    lastk = np.full(nsess, -1, np.int64)
    np.maximum.at(lastk, ids, S["k"][idx])
    bad = (cnt < min_frac * length) | (lastk < length - 1 - max_early)
    newid = np.cumsum(~bad) - 1
    out = dict(S)
    keep = ~bad[ids]
    sess_new = np.full(len(sess), -1, np.int64)
    sess_new[idx[keep]] = newid[ids[keep]]
    out["sess"] = sess_new
    drop_bars = idx[~keep]
    k = S["k"].copy()
    k[drop_bars] = -1
    out["k"] = k
    for key in ("sopen", "vwap", "shi", "slo"):
        a = S[key].copy()
        a[drop_bars] = np.nan
        out[key] = a
    return out, int(bad.sum())


def noise_sigma(S, c, lookback=14, length=390):
    nsess = int(S["sess"].max()) + 1 if np.any(S["sess"] >= 0) else 0
    return _noise_sigma(S["sess"], S["k"], c, S["sopen"], nsess, lookback, length)


def prev_session_close(S, c):
    """Cloture de la seance precedente, connue pour chaque barre de la seance courante."""
    out = np.full(len(c), np.nan)
    sess = S["sess"]
    last_close = {}
    idx = np.flatnonzero(sess >= 0)
    if len(idx) == 0:
        return out
    # derniere barre de chaque seance
    ends = idx[np.r_[np.diff(sess[idx]) != 0, True]]
    for e in ends:
        last_close[int(sess[e])] = c[e]
    for i in idx:
        p = last_close.get(int(sess[i]) - 1)
        if p is not None:
            out[i] = p
    return out


def opening_range(S, minutes):
    """Plus haut / plus bas des `minutes` premieres minutes de seance, disponibles a partir de la minute `minutes`."""
    n = len(S["sess"])
    orh = np.full(n, np.nan)
    orl = np.full(n, np.nan)
    sess = S["sess"]
    k = S["k"]
    idx = np.flatnonzero((sess >= 0) & (k == minutes - 1))
    for i in idx:
        s = sess[i]
        orh_v = S["shi"][i]
        orl_v = S["slo"][i]
        j = i + 1
        while j < n and sess[j] == s:
            orh[j] = orh_v
            orl[j] = orl_v
            j += 1
    return orh, orl
