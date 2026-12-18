"""JUGE — moteur de simulation d'exécution sur barres d'une seconde (couche S1).

Règles d'exécution (§6 « exécution réaliste ») — elles imitent ce que fait l'EA dans MT5 :

  DÉCISION   L'EA décide au premier tick d'une nouvelle bougie M1. Dans S1 : première seconde `i0` contenant un
             tick à partir de `t_dec` (si aucun tick dans la minute : pas de bougie, pas de décision).
             Prix de référence = cotation de ce tick (ask pour un achat, bid pour une vente).
             L'objectif (TP) et le stop (SL) sont des distances en points comptées depuis ce prix de référence
             et envoyées avec l'ordre.
  DÉLAI      L'ordre au marché est exécuté à la première cotation NOUVELLE qui suit la seconde de décision
             (ouverture de la première seconde strictement postérieure : délai effectif ≥ au ping + marge).
             Si aucune nouvelle cotation n'arrive dans `attente_max` secondes, l'ordre est exécuté à la dernière
             cotation connue (clôture de la seconde de décision) : un ordre au marché n'attend pas un tick.
  ACHAT      exécuté à l'ask, clôturé au bid ; VENTE : exécutée au bid, clôturée à l'ask (spread payé en entier).
  STOP       déclenché dès que le bid (achat) passe au niveau du stop ou au-delà ; exécuté au prix suivant
             disponible : ouverture de la seconde si elle est déjà au-delà (gap), sinon stop − glissement,
             jamais mieux que le stop, jamais pire que l'extrême de la seconde.
  OBJECTIF   ordre limite : exécuté seulement si le prix l'a DÉPASSÉ (strictement), au prix de l'objectif.
  MÊME SECONDE  si le stop et l'objectif sont touchés dans la même seconde, le stop est supposé touché d'abord
             (sauf si l'ouverture de la seconde tranche).
  TEMPS      à l'échéance (durée maximale ou fin de séance) : sortie au marché avec le même délai.
  REFUS      distances de stop/objectif demandées inférieures au minimum du broker : l'ordre n'est pas envoyé.
  SAUT       si, au moment de l'exécution, le prix a déjà dépassé l'objectif ou le stop (saut pendant le délai) :
             la position est fermée aussitôt au marché et perd le spread (jamais un gain gratuit, jamais un refus
             qui effacerait une perte).

Codes de sortie : 0 non exécuté · 1 objectif · 2 stop · 3 stop sur gap · 4 temps · 5 fin de séance ·
                  6 fin des données (ouvert) · 7 fermé aussitôt (niveaux dépassés à l'exécution).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from numba import njit

NON_EXECUTE, OBJECTIF, STOP, STOP_GAP, TEMPS, FIN_SEANCE, OUVERT, IMMEDIAT = 0, 1, 2, 3, 4, 5, 6, 7
MOTIFS = {0: "non_execute", 1: "objectif", 2: "stop", 3: "stop_gap", 4: "temps", 5: "fin_seance", 6: "ouvert",
          7: "ferme_aussitot"}


@njit(cache=True)
def _simuler(sec, mo, mh, ml, mc, demi, gliss, t_dec, sens, tp, sl, duree_max, t_limite,
             attente_max, gliss_marche, dist_min):
    n = t_dec.shape[0]
    m = sec.shape[0]
    etat = np.zeros(n, np.int8)
    t_e = np.zeros(n, np.int64)
    p_e = np.zeros(n, np.float64)
    t_s = np.zeros(n, np.int64)
    p_s = np.zeros(n, np.float64)
    p_ref = np.zeros(n, np.float64)
    demi_e = np.zeros(n, np.float64)
    for k in range(n):
        td = t_dec[k]
        # seconde de décision : première seconde avec un tick à partir de t_dec, dans la minute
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
        s = sens[k]
        if tp[k] < dist_min or sl[k] < dist_min:
            continue
        # prix de référence (cotation du tick de décision)
        if s > 0:
            ref = mo[i0] + demi[i0]
        else:
            ref = mo[i0] - demi[i0]
        niv_tp = ref + s * tp[k]
        niv_sl = ref - s * sl[k]
        # exécution de l'entrée
        i1 = i0 + 1
        if i1 < m and sec[i1] - sec[i0] <= attente_max:
            if s > 0:
                px = mo[i1] + demi[i1] + gliss_marche
            else:
                px = mo[i1] - demi[i1] - gliss_marche
            te = sec[i1]
            debut_surv = i1          # la surveillance commence dans la seconde d'exécution (après le tick d'ouverture)
            d_e = demi[i1]
            meme_ligne = False
        else:
            if s > 0:
                px = mc[i0] + demi[i0] + gliss_marche
            else:
                px = mc[i0] - demi[i0] - gliss_marche
            te = sec[i0]
            debut_surv = i0 + 1
            d_e = demi[i0]
            meme_ligne = True
        p_ref[k] = ref
        t_e[k] = te
        p_e[k] = px
        demi_e[k] = d_e
        # niveaux déjà dépassés (ou trop proches) au moment de l'exécution : la position est fermée aussitôt au
        # marché et paie le spread. (Avec un délai réel plus court que la seconde, l'ordre aurait été pris avant le
        # saut, avec une issue en moyenne égale à « moins le spread » ; le serveur réel, lui, refuserait l'ordre.)
        if s > 0:
            cote_sortie = px - 2.0 * d_e          # bid au moment de l'entrée
            if cote_sortie >= niv_tp - dist_min or cote_sortie <= niv_sl + dist_min:
                t_s[k] = te
                p_s[k] = cote_sortie
                etat[k] = IMMEDIAT
                continue
        else:
            cote_sortie = px + 2.0 * d_e          # ask au moment de l'entrée
            if cote_sortie <= niv_tp + dist_min or cote_sortie >= niv_sl - dist_min:
                t_s[k] = te
                p_s[k] = cote_sortie
                etat[k] = IMMEDIAT
                continue
        # échéance
        t_fin = t_limite[k]
        code_fin = FIN_SEANCE
        if duree_max[k] > 0 and td + duree_max[k] < t_fin:
            t_fin = td + duree_max[k]
            code_fin = TEMPS
        j = debut_surv
        fini = False
        i_dec_sortie = -1
        while j < m:
            # échéance atteinte : décision de sortie au premier tick à partir de t_fin, exécution à la cotation suivante
            if i_dec_sortie < 0 and sec[j] >= t_fin:
                i_dec_sortie = j
            if i_dec_sortie >= 0 and j > i_dec_sortie:
                # exécution de la sortie au marché à l'ouverture de cette seconde (si elle arrive vite)
                if sec[j] - sec[i_dec_sortie] <= attente_max:
                    if s > 0:
                        p_s[k] = mo[j] - demi[j] - gliss_marche
                    else:
                        p_s[k] = mo[j] + demi[j] + gliss_marche
                    t_s[k] = sec[j]
                else:
                    ii = i_dec_sortie
                    if s > 0:
                        p_s[k] = mc[ii] - demi[ii] - gliss_marche
                    else:
                        p_s[k] = mc[ii] + demi[ii] + gliss_marche
                    t_s[k] = sec[ii]
                etat[k] = code_fin
                fini = True
                break
            if s > 0:
                b_o = mo[j] - demi[j]
                b_h = mh[j] - demi[j]
                b_l = ml[j] - demi[j]
                premiere = (j == debut_surv) and (not meme_ligne)
                if (not premiere) and b_o <= niv_sl:
                    p_s[k] = b_o
                    t_s[k] = sec[j]
                    etat[k] = STOP_GAP
                    fini = True
                    break
                if (not premiere) and b_o > niv_tp:
                    p_s[k] = niv_tp
                    t_s[k] = sec[j]
                    etat[k] = OBJECTIF
                    fini = True
                    break
                if b_l <= niv_sl:
                    px_s = niv_sl - gliss[j]
                    if px_s < b_l:
                        px_s = b_l
                    p_s[k] = px_s
                    t_s[k] = sec[j]
                    etat[k] = STOP
                    fini = True
                    break
                if b_h > niv_tp:
                    p_s[k] = niv_tp
                    t_s[k] = sec[j]
                    etat[k] = OBJECTIF
                    fini = True
                    break
            else:
                a_o = mo[j] + demi[j]
                a_h = mh[j] + demi[j]
                a_l = ml[j] + demi[j]
                premiere = (j == debut_surv) and (not meme_ligne)
                if (not premiere) and a_o >= niv_sl:
                    p_s[k] = a_o
                    t_s[k] = sec[j]
                    etat[k] = STOP_GAP
                    fini = True
                    break
                if (not premiere) and a_o < niv_tp:
                    p_s[k] = niv_tp
                    t_s[k] = sec[j]
                    etat[k] = OBJECTIF
                    fini = True
                    break
                if a_h >= niv_sl:
                    px_s = niv_sl + gliss[j]
                    if px_s > a_h:
                        px_s = a_h
                    p_s[k] = px_s
                    t_s[k] = sec[j]
                    etat[k] = STOP
                    fini = True
                    break
                if a_l < niv_tp:
                    p_s[k] = niv_tp
                    t_s[k] = sec[j]
                    etat[k] = OBJECTIF
                    fini = True
                    break
            j += 1
        if not fini:
            # fin des données : position valorisée à la dernière cotation
            ii = m - 1
            if i_dec_sortie >= 0:
                ii = i_dec_sortie
                etat[k] = code_fin
            else:
                etat[k] = OUVERT
            if s > 0:
                p_s[k] = mc[ii] - demi[ii]
            else:
                p_s[k] = mc[ii] + demi[ii]
            t_s[k] = sec[ii]
    return etat, t_e, p_e, t_s, p_s, p_ref, demi_e


@njit(cache=True)
def _gliss_adaptatif(sec, mc, n, k, demi_vie):
    """Glissement de stop attendu à chaque seconde : k × (écart-type du pas entre deux ticks).

    Le pas entre deux ticks est estimé par l'écart-type récent des variations entre secondes actives, divisé par
    la racine du nombre moyen récent de ticks par seconde active (moyennes exponentielles, demi-vie en secondes actives).
    Pour une marche au hasard, le dépassement moyen d'une barrière vaut 0,5826 × l'écart-type du pas."""
    m = sec.shape[0]
    g = np.zeros(m, np.float64)
    a = 1.0 - 0.5 ** (1.0 / demi_vie)
    var = 0.0
    nm = 1.0
    init = False
    for i in range(m):
        if i > 0 and sec[i] - sec[i - 1] <= 5:
            d = mc[i] - mc[i - 1]
            if not init:
                var = d * d
                init = True
            else:
                var += a * (d * d - var)
        ni = n[i] if n[i] > 0 else 1.0
        nm += a * (ni - nm)
        g[i] = k * np.sqrt(var / nm)
    return g


def glissement_stop(marche: dict, k: float = 0.5826, demi_vie: float = 120.0) -> np.ndarray:
    """Glissement de stop à chaque seconde (points), à ranger dans marche["gliss"]."""
    return _gliss_adaptatif(np.ascontiguousarray(marche["sec"], dtype=np.int64),
                            np.ascontiguousarray(marche["mc"], dtype=np.float64),
                            np.ascontiguousarray(marche["n"]).astype(np.float64), float(k), float(demi_vie))


def simuler(marche: dict, ordres: dict, attente_max: int = 3, gliss_stop: float = 0.0, gliss_marche: float = 0.0,
            dist_min: float = 0.0) -> dict:
    """Simule des ordres indépendants.

    marche : sec, mo, mh, ml, mc (prix milieu en points), demi (demi-spread du broker visé, en points),
             gliss (facultatif : glissement de stop à chaque seconde, en points ; sinon `gliss_stop` partout)
    ordres : t_dec (secondes Unix), sens (+1/-1), tp, sl (points), duree_max (secondes, 0 = sans), t_limite (secondes Unix)
    """
    t_dec = np.ascontiguousarray(ordres["t_dec"], dtype=np.int64)
    n = t_dec.shape[0]

    def col(nom, typ, defaut=None):
        v = ordres.get(nom)
        if v is None:
            v = np.full(n, defaut)
        return np.ascontiguousarray(np.broadcast_to(np.asarray(v), (n,)), dtype=typ)

    sec = np.ascontiguousarray(marche["sec"], dtype=np.int64)
    gliss = marche.get("gliss")
    if gliss is None:
        gliss = np.full(sec.shape[0], float(gliss_stop))
    etat, t_e, p_e, t_s, p_s, p_ref, demi_e = _simuler(
        sec,
        np.ascontiguousarray(marche["mo"], dtype=np.float64), np.ascontiguousarray(marche["mh"], dtype=np.float64),
        np.ascontiguousarray(marche["ml"], dtype=np.float64), np.ascontiguousarray(marche["mc"], dtype=np.float64),
        np.ascontiguousarray(marche["demi"], dtype=np.float64), np.ascontiguousarray(gliss, dtype=np.float64),
        t_dec, col("sens", np.int64), col("tp", np.float64), col("sl", np.float64),
        col("duree_max", np.int64, 0), col("t_limite", np.int64, np.iinfo(np.int64).max // 2),
        int(attente_max), float(gliss_marche), float(dist_min))
    return {"etat": etat, "t_entree": t_e, "prix_entree": p_e, "t_sortie": t_s, "prix_sortie": p_s,
            "prix_ref": p_ref, "demi_entree": demi_e}


@njit(cache=True)
def _portefeuille(t_dec, sens, t_e, p_e, t_s, p_s, etat, fraction, jour, max_positions, sens_unique,
                  ajout_si_gain, pause_s, perte_jour_max, trades_jour_max, pertes_suite_max, pause_apres_pertes_s):
    """Applique les règles de portefeuille dans l'ordre du temps. Renvoie le masque des ordres pris.

    Les ordres doivent être triés par t_dec. Chaque ordre garde son issue simulée (les positions n'interagissent
    que par ces règles)."""
    n = t_dec.shape[0]
    pris = np.zeros(n, np.bool_)
    actifs = np.empty(max(1, max_positions), np.int64)
    na = 0
    dern_entree = -10 ** 15
    jour_cour = -1
    perte_jour = 0.0
    nb_jour = 0
    # file des sorties à comptabiliser (pour la perte du jour et les pertes de suite)
    attente = np.empty(n, np.int64)
    n_att = 0
    pertes_suite = 0
    bloque_jusqua = -10 ** 15
    for k in range(n):
        if etat[k] == 0:
            continue
        td = t_dec[k]
        if jour[k] != jour_cour:
            jour_cour = jour[k]
            perte_jour = 0.0
            nb_jour = 0
            pertes_suite = 0
            bloque_jusqua = -10 ** 15
        # positions clôturées avant cette décision : on les retire et on comptabilise leur résultat
        i = 0
        while i < na:
            a = actifs[i]
            if t_s[a] <= td:
                r = fraction[a] * sens[a] * (p_s[a] - p_e[a]) / p_e[a]
                if jour[a] == jour_cour:
                    perte_jour += r
                if r < 0:
                    pertes_suite += 1
                    if pertes_suite_max > 0 and pertes_suite >= pertes_suite_max:
                        if t_s[a] + pause_apres_pertes_s > bloque_jusqua:
                            bloque_jusqua = t_s[a] + pause_apres_pertes_s
                        pertes_suite = 0
                else:
                    pertes_suite = 0
                actifs[i] = actifs[na - 1]
                na -= 1
            else:
                i += 1
        if na >= max_positions:
            continue
        if td - dern_entree < pause_s:
            continue
        if td < bloque_jusqua:
            continue
        if perte_jour_max > 0 and perte_jour <= -perte_jour_max:
            continue
        if trades_jour_max > 0 and nb_jour >= trades_jour_max:
            continue
        ok = True
        for i in range(na):
            a = actifs[i]
            if sens_unique and sens[a] != sens[k]:
                ok = False
                break
            if ajout_si_gain and sens[a] == sens[k]:
                # la position existante doit être en gain au prix d'entrée du nouvel ordre
                if sens[a] * (p_e[k] - p_e[a]) <= 0:
                    ok = False
                    break
        if not ok:
            continue
        pris[k] = True
        actifs[na] = k
        na += 1
        dern_entree = td
        nb_jour += 1
    return pris


def vers_table(res: dict, ordres: dict, fraction=1.0, selection=None, groupe=None) -> pd.DataFrame:
    """Transforme la sortie de `simuler` en table d'ordres au format du juge (outils/score.py)."""
    etat = res["etat"]
    m = etat > 0
    if selection is not None:
        m = m & selection
    idx = np.where(m)[0]
    sens = np.broadcast_to(np.asarray(ordres["sens"]), etat.shape)[idx].astype(np.int64)
    ref = res["prix_ref"][idx]
    tp = np.broadcast_to(np.asarray(ordres["tp"], dtype=np.float64), etat.shape)[idx]
    sl = np.broadcast_to(np.asarray(ordres["sl"], dtype=np.float64), etat.shape)[idx]
    frac = np.broadcast_to(np.asarray(fraction, dtype=np.float64), etat.shape)[idx]
    pe = res["prix_entree"][idx]
    df = pd.DataFrame({
        "groupe": idx if groupe is None else np.asarray(groupe)[idx],
        "t_dec": np.asarray(ordres["t_dec"], dtype=np.int64)[idx],
        "t_entree": res["t_entree"][idx],
        "t_sortie": res["t_sortie"][idx],
        "sens": sens,
        "prix_entree": pe,
        "prix_sortie": res["prix_sortie"][idx],
        "fraction": frac,
        "frais_frac": 0.0,
        "sl_initial": ref - sens * sl,
        "sl_final": ref - sens * sl,
        "tp": ref + sens * tp,
        "ouvert_fin": etat[idx] == OUVERT,
        "motif": [MOTIFS[int(e)] for e in etat[idx]],
        "cout_spread_frac": 2.0 * res["demi_entree"][idx] / pe,
    })
    return df


def portefeuille(res: dict, ordres: dict, jour, fraction=1.0, max_positions: int = 1, sens_unique: bool = True,
                 ajout_si_gain: bool = True, pause_s: int = 0, perte_jour_max: float = 0.0, trades_jour_max: int = 0,
                 pertes_suite_max: int = 0, pause_apres_pertes_s: int = 0) -> np.ndarray:
    """Masque des ordres réellement pris après application des règles de portefeuille (ordres triés par t_dec)."""
    t_dec = np.ascontiguousarray(ordres["t_dec"], dtype=np.int64)
    n = t_dec.shape[0]
    if n and (np.diff(t_dec) < 0).any():
        raise ValueError("les ordres doivent être triés par instant de décision")
    return _portefeuille(
        t_dec, np.ascontiguousarray(np.broadcast_to(np.asarray(ordres["sens"]), (n,)), dtype=np.int64),
        res["t_entree"], res["prix_entree"], res["t_sortie"], res["prix_sortie"], res["etat"].astype(np.int8),
        np.ascontiguousarray(np.broadcast_to(np.asarray(fraction, dtype=np.float64), (n,))),
        np.ascontiguousarray(jour, dtype=np.int64), int(max_positions), bool(sens_unique), bool(ajout_si_gain),
        int(pause_s), float(perte_jour_max), int(trades_jour_max), int(pertes_suite_max), int(pause_apres_pertes_s))
