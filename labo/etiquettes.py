"""JUGE — échelle de premiers passages : pour chaque instant de décision, à quel moment le prix franchit pour la
première fois chaque niveau d'objectif et chaque niveau de stop, à l'achat et à la vente.

Une seule passe sur les données donne l'issue de TOUTES les combinaisons objectif × stop × durée, avec exactement
les règles de labo/moteur.py (entrée à la dernière cotation de la seconde de décision, ask/bid, objectif dépassé
strictement, stop prioritaire dans la même seconde sauf si l'ouverture tranche, stop exécuté à l'ouverture de la
seconde en cas de saut, dépassement du stop dans la seconde, sortie au temps à la dernière cotation de la seconde
d'échéance, jamais mieux que l'objectif, ordre fermé aussitôt si les niveaux sont déjà dépassés à l'exécution).
outils/verif_moteur.py vérifie que l'échelle redonne les trades du moteur.

Les instants sont rangés en demi-secondes depuis la décision (entier non signé sur 16 bits) : 2 × secondes pour un
événement à l'intérieur d'une seconde, 2 × secondes − 1 pour un événement à l'ouverture de la seconde (saut), ce qui
garde l'ordre des événements d'une même seconde. `t_trou` : secondes entre la décision et la dernière cotation
avant le premier silence de plus de `trou_s` secondes (ou la fin des données) rencontré pendant la vie la plus longue
du trade + `marge_s` (JAMAIS s'il n'y en a pas) : un trade dont la durée maximale dépasse ce moment ne peut pas être
évalué honnêtement. C'est la même « fin de cotation » que labo.marche.fin_cotation.
"""
from __future__ import annotations

import numpy as np
from numba import njit, prange

from labo.moteur import EPS, depassement_stop

JAMAIS = 65535
PLAFOND_T = 32766          # plus grand nombre de secondes représentable (demi-secondes sur 16 bits)


@njit(parallel=True, cache=True)
def _echelle(sec, mo, mh, ml, mc, nt, demi, gliss, t_dec, unite, mult_tp, mult_sl, horizons, trou_s, marge_s):
    n = t_dec.shape[0]
    m = sec.shape[0]
    K = mult_tp.shape[0]
    M = mult_sl.shape[0]
    H = horizons.shape[0]
    valide = np.zeros(n, np.bool_)
    ecart_a = np.zeros(n, np.float64)      # glissement d'entrée à l'achat (ask exécuté − ask de référence)
    ecart_v = np.zeros(n, np.float64)      # glissement d'entrée à la vente (bid de référence − bid exécuté)
    demi_dec = np.zeros(n, np.float64)
    tp_a = np.full((n, K), JAMAIS, np.uint16)
    sl_a = np.full((n, M), JAMAIS, np.uint16)
    tp_v = np.full((n, K), JAMAIS, np.uint16)
    sl_v = np.full((n, M), JAMAIS, np.uint16)
    ret_a = np.full((n, H), np.nan, np.float32)   # résultat en points d'une sortie au marché à l'échéance (achat)
    ret_v = np.full((n, H), np.nan, np.float32)
    t_ech = np.full((n, H), JAMAIS - 1, np.uint16)  # instant (demi-secondes) de la sortie au temps
    dep_a = np.zeros((n, M), np.float32)            # dépassement du stop à l'exécution (points, >= 0), achat
    dep_v = np.zeros((n, M), np.float32)
    t_trou = np.full(n, JAMAIS, np.uint16)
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
        px_a = mc[i0] + demi[i0]
        px_v = mc[i0] - demi[i0]
        valide[k] = True
        ecart_a[k] = px_a - ref_a
        ecart_v[k] = ref_v - px_v
        demi_dec[k] = demi[i0]
        ka = 0      # prochain niveau d'objectif non atteint (achat)
        ma = 0
        kv = 0
        mv = 0
        hh = 0
        j = i0 + 1
        while j < m:
            if t_trou[k] == JAMAIS and sec[j] - sec[j - 1] > trou_s:
                dtt = sec[j - 1] - td
                if dtt < 0:
                    dtt = 0
                t_trou[k] = np.uint16(dtt if dtt < JAMAIS - 1 else JAMAIS - 1)
            dt = sec[j] - td
            if dt > PLAFOND_T:
                dt = PLAFOND_T
            dans = np.uint16(2 * dt)          # événement à l'intérieur de la seconde
            ouv = np.uint16(2 * dt - 1)       # événement à l'ouverture de la seconde (saut)
            b_o = mo[j] - demi[j]
            b_h = mh[j] - demi[j]
            b_l = ml[j] - demi[j]
            a_o = mo[j] + demi[j]
            a_h = mh[j] + demi[j]
            a_l = ml[j] + demi[j]
            # achat : objectifs (au bid, strictement dépassés)
            while ka < K and b_h > ref_a + mult_tp[ka] * u + EPS:
                tp_a[k, ka] = ouv if b_o > ref_a + mult_tp[ka] * u + EPS else dans
                ka += 1
            # achat : stops
            while ma < M and b_l <= ref_a - mult_sl[ma] * u + EPS:
                niv = ref_a - mult_sl[ma] * u
                if b_o <= niv + EPS:
                    sl_a[k, ma] = ouv
                    dep_a[k, ma] = niv - b_o
                else:
                    sl_a[k, ma] = dans
                    dep_a[k, ma] = depassement_stop(niv - b_l, gliss[j], nt[j])
                ma += 1
            # vente : objectifs (à l'ask)
            while kv < K and a_l < ref_v - mult_tp[kv] * u - EPS:
                tp_v[k, kv] = ouv if a_o < ref_v - mult_tp[kv] * u - EPS else dans
                kv += 1
            while mv < M and a_h >= ref_v + mult_sl[mv] * u - EPS:
                niv = ref_v + mult_sl[mv] * u
                if a_o >= niv - EPS:
                    sl_v[k, mv] = ouv
                    dep_v[k, mv] = a_o - niv
                else:
                    sl_v[k, mv] = dans
                    dep_v[k, mv] = depassement_stop(a_h - niv, gliss[j], nt[j])
                mv += 1
            # échéances atteintes : sortie au marché à la dernière cotation de cette seconde
            while hh < H and sec[j] - td >= horizons[hh]:
                ret_a[k, hh] = (mc[j] - demi[j]) - px_a
                ret_v[k, hh] = px_v - (mc[j] + demi[j])
                t_ech[k, hh] = dans
                hh += 1
            if hh >= H:
                break
            j += 1
        # fin des données : les échéances restantes sont valorisées à la dernière cotation
        if hh < H:
            b = mc[m - 1] - demi[m - 1]
            a = mc[m - 1] + demi[m - 1]
            while hh < H:
                ret_a[k, hh] = b - px_a
                ret_v[k, hh] = px_v - a
                hh += 1
        # silence ou fin des données juste après la dernière échéance (jusqu'à `marge_s` secondes plus tard)
        if t_trou[k] == JAMAIS:
            jj = j + 1
            limite = td + horizons[H - 1] + marge_s
            while True:
                if jj >= m:                          # fin des données : compte comme un silence
                    if sec[m - 1] <= limite:
                        dtt = sec[m - 1] - td
                        if dtt < 0:
                            dtt = 0
                        t_trou[k] = np.uint16(dtt if dtt < JAMAIS - 1 else JAMAIS - 1)
                    break
                if sec[jj - 1] > limite:
                    break
                if sec[jj] - sec[jj - 1] > trou_s:
                    dtt = sec[jj - 1] - td
                    if dtt < 0:
                        dtt = 0
                    t_trou[k] = np.uint16(dtt if dtt < JAMAIS - 1 else JAMAIS - 1)
                    break
                jj += 1
    return valide, ecart_a, ecart_v, demi_dec, tp_a, sl_a, tp_v, sl_v, ret_a, ret_v, t_ech, dep_a, dep_v, t_trou


def echelle(marche: dict, t_dec, unite, mult_tp, mult_sl, horizons, trou_s: int = 600, marge_s: int = 180) -> dict:
    """Calcule l'échelle. `unite` : taille d'une unité de distance (points) à chaque décision.
    `mult_tp`, `mult_sl` : multiples croissants ; `horizons` : durées maximales croissantes (secondes, <= 8 heures).
    `trou_s` : silence de la source qui arrête l'évaluation ; `marge_s` : le silence (ou la fin des données) est
    cherché jusqu'à la plus longue durée + cette marge (elle doit couvrir la marge d'admission des ordres)."""
    for cle in ("sec", "mo", "mh", "ml", "mc", "n", "demi", "gliss"):
        if cle not in marche:
            raise KeyError(f"marché incomplet : colonne « {cle} » absente (utiliser labo.marche.charger ou habiller)")
    mult_tp = np.ascontiguousarray(mult_tp, dtype=np.float64)
    mult_sl = np.ascontiguousarray(mult_sl, dtype=np.float64)
    horizons = np.ascontiguousarray(horizons, dtype=np.int64)
    assert (np.diff(mult_tp) > 0).all() and (np.diff(mult_sl) > 0).all() and (np.diff(horizons) > 0).all()
    assert horizons[-1] <= PLAFOND_T - 3600, "durée maximale trop longue pour l'échelle"
    t_dec = np.ascontiguousarray(t_dec, dtype=np.int64)
    unite = np.ascontiguousarray(np.broadcast_to(np.asarray(unite, dtype=np.float64), t_dec.shape))
    sec = np.ascontiguousarray(marche["sec"], dtype=np.int64)
    v, ea, ev, dd, tpa, sla, tpv, slv, ra, rv, tech, depa, depv, ttrou = _echelle(
        sec, np.ascontiguousarray(marche["mo"], dtype=np.float64),
        np.ascontiguousarray(marche["mh"], dtype=np.float64), np.ascontiguousarray(marche["ml"], dtype=np.float64),
        np.ascontiguousarray(marche["mc"], dtype=np.float64), np.ascontiguousarray(marche["n"], dtype=np.int64),
        np.ascontiguousarray(marche["demi"], dtype=np.float64), np.ascontiguousarray(marche["gliss"], dtype=np.float64),
        t_dec, unite, mult_tp, mult_sl, horizons, int(trou_s), int(marge_s))
    return {"valide": v, "ecart_achat": ea, "ecart_vente": ev, "demi": dd, "tp_achat": tpa, "sl_achat": sla,
            "tp_vente": tpv, "sl_vente": slv, "ret_achat": ra, "ret_vente": rv, "t_ech": tech, "dep_achat": depa, "dep_vente": depv,
            "t_trou": ttrou, "unite": unite, "mult_tp": mult_tp, "mult_sl": mult_sl, "horizons": horizons, "t_dec": t_dec}


def issue(ech: dict, k: int, m: int, h: int, sens: int):
    """Résultat en points (net du spread et du glissement d'entrée) de la combinaison (objectif k, stop m, durée h).

    Renvoie (pnl_points, code, durée en secondes) avec code 1 objectif, 2 stop, 4 temps, 7 fermé aussitôt, 0 invalide."""
    cote = "achat" if sens > 0 else "vente"
    ttp = ech["tp_" + cote][:, k].astype(np.int64)
    tsl = ech["sl_" + cote][:, m].astype(np.int64)
    hor = ech["t_ech"][:, h].astype(np.int64)     # instant de la sortie au temps (demi-secondes)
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
    duree = (np.where(obj, ttp, np.where(stop, tsl, hor)) + 1) // 2
    # sortie au temps : jamais mieux que l'objectif
    temps = code == 4
    plafond = ech["mult_tp"][k] * u - ecart
    pnl[temps] = np.minimum(pnl[temps], plafond[temps])
    # au moment de l'exécution le prix de sortie est déjà au-delà de l'objectif ou du stop : la position est
    # fermée aussitôt au marché et perd le spread (même règle que labo/moteur.py, code 7)
    spread = 2.0 * ech["demi"].astype(np.float64)
    marge = ecart - spread
    saut = (marge >= ech["mult_tp"][k] * u - EPS) | (marge <= -ech["mult_sl"][m] * u + EPS)
    pnl[saut] = -spread[saut]
    code[saut] = 7
    duree = np.where(saut, 0, duree)
    inval = ~ech["valide"] | ~np.isfinite(pnl)
    pnl[inval] = np.nan
    code[inval] = 0
    return pnl, code, duree
