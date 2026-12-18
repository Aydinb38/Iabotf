"""Échelle de premiers passages : pour chaque instant de décision, à quel moment le prix franchit pour la
première fois chaque niveau d'objectif et chaque niveau de stop, à l'achat et à la vente.

Une seule passe sur les données donne l'issue de TOUTES les combinaisons objectif × stop × durée :
    objectif k, stop m, durée h  ->  objectif si t_tp[k] < t_sl[m] et t_tp[k] <= h ; stop si t_sl[m] <= h ;
                                     sinon sortie au marché à l'échéance h (prix réel, spread compris).
Mêmes règles d'exécution que labo/moteur.py (délai, ask/bid, objectif dépassé strictement, stop prioritaire dans
la même seconde, stop exécuté à l'ouverture de la seconde en cas de gap). Seule simplification : si la cotation
s'interrompt plus de `trou_s` secondes pendant la vie du trade (arrêt imprévu), le trade est clos à la première
cotation qui suit, alors que le moteur complet le laisse vivre avec son stop. Les scores officiels viennent du moteur.
"""
from __future__ import annotations

import numpy as np
from numba import njit, prange

JAMAIS = 65535


@njit(parallel=True, cache=True)
def _echelle(sec, mo, mh, ml, mc, demi, gliss, t_dec, unite, mult_tp, mult_sl, horizons, attente_max, trou_s):
    n = t_dec.shape[0]
    m = sec.shape[0]
    K = mult_tp.shape[0]
    M = mult_sl.shape[0]
    H = horizons.shape[0]
    valide = np.zeros(n, np.bool_)
    ecart_a = np.zeros(n, np.float32)      # glissement d'entrée à l'achat (ask exécuté − ask de référence)
    ecart_v = np.zeros(n, np.float32)      # glissement d'entrée à la vente (bid de référence − bid exécuté)
    demi_dec = np.zeros(n, np.float32)
    tp_a = np.full((n, K), JAMAIS, np.uint16)
    sl_a = np.full((n, M), JAMAIS, np.uint16)
    tp_v = np.full((n, K), JAMAIS, np.uint16)
    sl_v = np.full((n, M), JAMAIS, np.uint16)
    ret_a = np.full((n, H), np.nan, np.float32)   # résultat en points d'une sortie au marché à l'échéance (achat)
    ret_v = np.full((n, H), np.nan, np.float32)
    t_ech = np.full((n, H), JAMAIS - 1, np.uint16)  # durée réelle jusqu'à la décision de sortie au temps
    dep_a = np.zeros((n, M), np.float32)            # dépassement du stop à l'exécution (points, >= 0), achat
    dep_v = np.zeros((n, M), np.float32)
    for k in prange(n):
        td = t_dec[k]
        lo = 0
        hi = m
        while lo < hi:
            mid = (lo + hi) // 2
            if sec[mid] < td:
                lo = mid + 1
            else:
                hi = mid
        i0 = lo
        if i0 >= m or sec[i0] >= td + 60:
            continue
        u = unite[k]
        if not (u > 0):
            continue
        ref_a = mo[i0] + demi[i0]
        ref_v = mo[i0] - demi[i0]
        i1 = i0 + 1
        if i1 < m and sec[i1] - sec[i0] <= attente_max:
            px_a = mo[i1] + demi[i1]
            px_v = mo[i1] - demi[i1]
            j = i1
        else:
            px_a = mc[i0] + demi[i0]
            px_v = mc[i0] - demi[i0]
            j = i0 + 1
        j_debut = j
        valide[k] = True
        ecart_a[k] = px_a - ref_a
        ecart_v[k] = ref_v - px_v
        demi_dec[k] = 0.5 * (px_a - px_v)
        ka = 0      # prochain niveau d'objectif non atteint (achat)
        ma = 0
        kv = 0
        mv = 0
        hh = 0
        i_dec = -1
        while j < m:
            dt = sec[j] - td
            if i_dec >= 0:
                # la seconde précédente était celle de la décision de sortie : exécution à la cotation suivante
                if sec[j] - sec[i_dec] <= attente_max:
                    b = mo[j] - demi[j]
                    a = mo[j] + demi[j]
                else:
                    b = mc[i_dec] - demi[i_dec]
                    a = mc[i_dec] + demi[i_dec]
                dtd = sec[i_dec] - td
                while hh < H and dtd >= horizons[hh]:
                    ret_a[k, hh] = b - px_a
                    ret_v[k, hh] = px_v - a
                    t_ech[k, hh] = np.uint16(dtd if dtd < JAMAIS - 1 else JAMAIS - 1)
                    hh += 1
                i_dec = -1
            if hh >= H:
                break
            if j > j_debut and sec[j] - sec[j - 1] > trou_s:
                # trou de cotation (arrêt imprévu) pendant la vie du trade : on le clôt à la première cotation
                # qui suit le trou (les niveaux non atteints avant le trou restent « jamais »)
                b = mo[j] - demi[j]
                a = mo[j] + demi[j]
                while hh < H:
                    ret_a[k, hh] = b - px_a
                    ret_v[k, hh] = px_v - a
                    hh += 1
                break
            if dt >= horizons[hh]:
                i_dec = j
            b_h = mh[j] - demi[j]
            b_l = ml[j] - demi[j]
            a_h = mh[j] + demi[j]
            a_l = ml[j] + demi[j]
            d16 = np.uint16(dt if dt < JAMAIS - 1 else JAMAIS - 1)
            if dt < 0:
                d16 = np.uint16(0)
            while ka < K and b_h > ref_a + mult_tp[ka] * u:
                tp_a[k, ka] = d16
                ka += 1
            b_o = mo[j] - demi[j]
            a_o = mo[j] + demi[j]
            while ma < M and b_l <= ref_a - mult_sl[ma] * u:
                sl_a[k, ma] = d16
                niv = ref_a - mult_sl[ma] * u
                if j > j_debut and b_o <= niv:
                    dep_a[k, ma] = niv - b_o                 # gap : exécuté à l'ouverture de la seconde
                else:
                    dd = niv - b_l
                    dep_a[k, ma] = gliss[j] if gliss[j] < dd else dd
                ma += 1
            while kv < K and a_l < ref_v - mult_tp[kv] * u:
                tp_v[k, kv] = d16
                kv += 1
            while mv < M and a_h >= ref_v + mult_sl[mv] * u:
                sl_v[k, mv] = d16
                niv = ref_v + mult_sl[mv] * u
                if j > j_debut and a_o >= niv:
                    dep_v[k, mv] = a_o - niv
                else:
                    dd = a_h - niv
                    dep_v[k, mv] = gliss[j] if gliss[j] < dd else dd
                mv += 1
            j += 1
        # fin des données : les échéances restantes sont valorisées à la dernière cotation
        if hh < H:
            b = mc[m - 1] - demi[m - 1]
            a = mc[m - 1] + demi[m - 1]
            dtd = sec[m - 1] - td
            while hh < H:
                ret_a[k, hh] = b - px_a
                ret_v[k, hh] = px_v - a
                t_ech[k, hh] = np.uint16(dtd if (dtd < JAMAIS - 1 and dtd > 0) else JAMAIS - 1)
                hh += 1
    return valide, ecart_a, ecart_v, demi_dec, tp_a, sl_a, tp_v, sl_v, ret_a, ret_v, t_ech, dep_a, dep_v


def echelle(marche: dict, t_dec, unite, mult_tp, mult_sl, horizons, attente_max: int = 3, trou_s: int = 120,
            gliss_stop: float = 0.0) -> dict:
    """Calcule l'échelle. `unite` : taille d'une unité de distance (points) à chaque décision.
    `mult_tp`, `mult_sl` : multiples croissants ; `horizons` : durées maximales croissantes (secondes)."""
    mult_tp = np.ascontiguousarray(mult_tp, dtype=np.float64)
    mult_sl = np.ascontiguousarray(mult_sl, dtype=np.float64)
    horizons = np.ascontiguousarray(horizons, dtype=np.int64)
    assert (np.diff(mult_tp) > 0).all() and (np.diff(mult_sl) > 0).all() and (np.diff(horizons) > 0).all()
    t_dec = np.ascontiguousarray(t_dec, dtype=np.int64)
    unite = np.ascontiguousarray(np.broadcast_to(np.asarray(unite, dtype=np.float64), t_dec.shape))
    sec = np.ascontiguousarray(marche["sec"], dtype=np.int64)
    gliss = marche.get("gliss")
    if gliss is None:
        gliss = np.full(sec.shape[0], float(gliss_stop))
    v, ea, ev, dd, tpa, sla, tpv, slv, ra, rv, tech, depa, depv = _echelle(
        sec, np.ascontiguousarray(marche["mo"]),
        np.ascontiguousarray(marche["mh"]), np.ascontiguousarray(marche["ml"]), np.ascontiguousarray(marche["mc"]),
        np.ascontiguousarray(marche["demi"], dtype=np.float64), np.ascontiguousarray(gliss, dtype=np.float64),
        t_dec, unite, mult_tp, mult_sl, horizons, int(attente_max), int(trou_s))
    return {"valide": v, "ecart_achat": ea, "ecart_vente": ev, "demi": dd, "tp_achat": tpa, "sl_achat": sla,
            "tp_vente": tpv, "sl_vente": slv, "ret_achat": ra, "ret_vente": rv, "t_ech": tech, "dep_achat": depa, "dep_vente": depv, "unite": unite,
            "mult_tp": mult_tp, "mult_sl": mult_sl, "horizons": horizons, "t_dec": t_dec}


def issue(ech: dict, k: int, m: int, h: int, sens: int):
    """Résultat en points (net du spread et du glissement d'entrée) de la combinaison (objectif k, stop m, durée h).

    Renvoie (pnl_points, code, durée en secondes) avec code 1 objectif, 2 stop, 4 temps, 7 fermé aussitôt, 0 invalide."""
    cote = "achat" if sens > 0 else "vente"
    ttp = ech["tp_" + cote][:, k].astype(np.int64)
    tsl = ech["sl_" + cote][:, m].astype(np.int64)
    hor = ech["t_ech"][:, h].astype(np.int64)     # instant réel de la décision de sortie au temps
    u = ech["unite"]
    ecart = ech["ecart_" + cote].astype(np.float64)
    stop = (tsl <= hor) & (tsl <= ttp)
    obj = (ttp <= hor) & (ttp < tsl)
    pnl = ech["ret_" + cote][:, h].astype(np.float64).copy()
    code = np.full(pnl.shape[0], 4, np.int8)
    pnl[obj] = ech["mult_tp"][k] * u[obj] - ecart[obj]
    code[obj] = 1
    pnl[stop] = -ech["mult_sl"][m] * u[stop] - ecart[stop] - ech["dep_" + cote][:, m].astype(np.float64)[stop]
    code[stop] = 2
    duree = np.where(obj, ttp, np.where(stop, tsl, hor))
    # sortie au temps (ou après un trou) : jamais mieux que l'objectif
    temps = code == 4
    plafond = ech["mult_tp"][k] * u - ecart
    pnl[temps] = np.minimum(pnl[temps], plafond[temps])
    # au moment de l'exécution le prix de sortie est déjà au-delà de l'objectif ou du stop : la position est
    # fermée aussitôt au marché et perd le spread (même règle que labo/moteur.py, code 7)
    spread = 2.0 * ech["demi"].astype(np.float64)
    marge = ecart - spread
    saut = (marge >= ech["mult_tp"][k] * u) | (marge <= -ech["mult_sl"][m] * u)
    pnl[saut] = -spread[saut]
    code[saut] = 7
    duree = np.where(saut, 0, duree)
    inval = ~ech["valide"] | ~np.isfinite(pnl)
    pnl[inval] = np.nan
    code[inval] = 0
    return pnl, code, duree
