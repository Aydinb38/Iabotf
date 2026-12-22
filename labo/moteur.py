"""JUGE — moteur de simulation d'exécution sur barres d'une seconde (couche S1).

Règles d'exécution (§6 « exécution réaliste ») — elles imitent ce que fait l'EA dans MT5 :

  DÉCISION   L'EA décide au premier tick d'une nouvelle bougie M1. Dans S1 : première seconde `i0` contenant un
             tick à partir de `t_dec` (si aucun tick dans la minute : pas de bougie, pas de décision).
             Prix de référence = cotation de ce tick (ask pour un achat, bid pour une vente).
             L'objectif (TP) et le stop (SL) sont des distances en points comptées depuis ce prix de référence
             et envoyées avec l'ordre.
  DÉLAI      L'ordre au marché est exécuté à la DERNIÈRE cotation de la seconde de décision (délai effectif entre
             0 et 1 seconde, au moins égal au ping mesuré + marge dans la grande majorité des cas). Si la seconde
             ne contient qu'un tick, c'est la cotation de décision elle-même : c'est bien celle qui est encore en
             vigueur 250 ms plus tard.
  ACHAT      exécuté à l'ask, clôturé au bid ; VENTE : exécutée au bid, clôturée à l'ask (spread payé en entier).
  STOP       surveillé à partir de la seconde qui suit l'entrée. Déclenché dès que le bid (achat) touche le stop ou
             passe au-delà. Exécuté au prix suivant disponible : à l'ouverture de la seconde si elle est déjà
             au-delà (saut) ; sinon à « stop − dépassement », où le dépassement est le plus grand de
             (a) le glissement attendu k × écart-type du pas entre deux ticks et
             (b) 2/n de la distance entre le stop et l'extrême de la seconde (n = nombre de ticks de la seconde ;
                 avec 2 ticks c'est exactement le prix du tick qui a touché le stop).
             Jamais mieux que le stop, jamais pire que l'extrême de la seconde.
  OBJECTIF   ordre limite : exécuté seulement si le prix l'a DÉPASSÉ (strictement), au prix de l'objectif.
  MÊME SECONDE  si le stop et l'objectif sont touchés dans la même seconde, le stop est supposé touché d'abord
             (sauf si l'ouverture de la seconde tranche).
  TEMPS      à l'échéance (durée maximale ou fin de séance) : décision de sortie au premier tick à partir de
             l'échéance ; le stop et l'objectif restent actifs pendant cette seconde ; sortie au marché à la
             dernière cotation de cette seconde, jamais mieux que l'objectif.
  REFUS      distances de stop/objectif demandées inférieures au minimum du broker : l'ordre n'est pas envoyé.
  SAUT       si, au moment de l'exécution, le prix a déjà dépassé l'objectif ou le stop (saut pendant le délai) :
             la position est fermée aussitôt au marché et perd le spread (jamais un gain gratuit, jamais un refus
             qui effacerait une perte).
  TOUCHE EXACTE  les comparaisons ont une marge de 1e-9 point du côté prudent : un objectif touché exactement
             n'est pas exécuté, un stop touché exactement est déclenché.

Codes de sortie : 0 non exécuté · 1 objectif · 2 stop · 3 stop sur saut · 4 temps · 5 fin de séance ·
                  6 fin des données (ouvert) · 7 fermé aussitôt (niveaux dépassés à l'exécution).

Fidélité mesurée contre le moteur exact au tick (délai 250 ms) : outils/verif_moteur.py, outils/calibrer_moteur.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from numba import njit

from labo.moteur_ticks import exiger_finis, heures_limites

NON_EXECUTE, OBJECTIF, STOP, STOP_GAP, TEMPS, FIN_SEANCE, OUVERT, IMMEDIAT = 0, 1, 2, 3, 4, 5, 6, 7
MOTIFS = {0: "non_execute", 1: "objectif", 2: "stop", 3: "stop_gap", 4: "temps", 5: "fin_seance", 6: "ouvert",
          7: "ferme_aussitot"}
EPS = 1e-9          # marge des comparaisons de prix (points), toujours du côté prudent
SANS_LIMITE = np.iinfo(np.int64).max // 2


@njit(cache=True)
def depassement_stop(distance_extreme, glissement, n_ticks):
    """Dépassement du stop touché à l'intérieur d'une seconde (points, >= 0).

    distance_extreme : distance entre le stop et l'extrême de la seconde (>= 0) ; glissement : k × écart-type du pas ;
    n_ticks : nombre de ticks de la seconde. Avec 2 ticks le résultat est exact (le 2e tick est celui qui touche)."""
    nn = n_ticks if n_ticks > 2 else 2
    d = 2.0 * distance_extreme / nn
    if glissement > d:
        d = glissement
    if d > distance_extreme:
        d = distance_extreme
    if d < 0.0:
        d = 0.0
    return d


@njit(cache=True)
def _simuler(sec, mo, mh, ml, mc, nt, demi, gliss, t_dec, sens, tp, sl, duree_max, t_limite, gliss_marche, dist_min):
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
        # exécution de l'entrée : dernière cotation de la seconde de décision
        d_e = demi[i0]
        if s > 0:
            px = mc[i0] + d_e + gliss_marche
        else:
            px = mc[i0] - d_e - gliss_marche
        te = sec[i0]
        p_ref[k] = ref
        t_e[k] = te
        p_e[k] = px
        demi_e[k] = d_e
        # niveaux déjà dépassés (ou trop proches) au moment de l'exécution : la position est fermée aussitôt au
        # marché et paie le spread
        if s > 0:
            cote_sortie = px - 2.0 * d_e          # bid au moment de l'entrée
            if cote_sortie >= niv_tp - dist_min - EPS or cote_sortie <= niv_sl + dist_min + EPS:
                t_s[k] = te
                p_s[k] = cote_sortie
                etat[k] = IMMEDIAT
                continue
        else:
            cote_sortie = px + 2.0 * d_e          # ask au moment de l'entrée
            if cote_sortie <= niv_tp + dist_min + EPS or cote_sortie >= niv_sl - dist_min - EPS:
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
        j = i0 + 1
        fini = False
        while j < m:
            if s > 0:
                b_o = mo[j] - demi[j]
                b_h = mh[j] - demi[j]
                b_l = ml[j] - demi[j]
                if b_o <= niv_sl + EPS:
                    p_s[k] = b_o
                    etat[k] = STOP_GAP
                    fini = True
                elif b_o > niv_tp + EPS:
                    p_s[k] = niv_tp
                    etat[k] = OBJECTIF
                    fini = True
                elif b_l <= niv_sl + EPS:
                    p_s[k] = niv_sl - depassement_stop(niv_sl - b_l, gliss[j], nt[j])
                    etat[k] = STOP
                    fini = True
                elif b_h > niv_tp + EPS:
                    p_s[k] = niv_tp
                    etat[k] = OBJECTIF
                    fini = True
            else:
                a_o = mo[j] + demi[j]
                a_h = mh[j] + demi[j]
                a_l = ml[j] + demi[j]
                if a_o >= niv_sl - EPS:
                    p_s[k] = a_o
                    etat[k] = STOP_GAP
                    fini = True
                elif a_o < niv_tp - EPS:
                    p_s[k] = niv_tp
                    etat[k] = OBJECTIF
                    fini = True
                elif a_h >= niv_sl - EPS:
                    p_s[k] = niv_sl + depassement_stop(a_h - niv_sl, gliss[j], nt[j])
                    etat[k] = STOP
                    fini = True
                elif a_l < niv_tp - EPS:
                    p_s[k] = niv_tp
                    etat[k] = OBJECTIF
                    fini = True
            if fini:
                t_s[k] = sec[j]
                break
            if sec[j] >= t_fin:
                # échéance : sortie au marché à la dernière cotation de cette seconde, jamais mieux que l'objectif
                if s > 0:
                    ps = mc[j] - demi[j] - gliss_marche
                    if ps > niv_tp:
                        ps = niv_tp
                else:
                    ps = mc[j] + demi[j] + gliss_marche
                    if ps < niv_tp:
                        ps = niv_tp
                p_s[k] = ps
                t_s[k] = sec[j]
                etat[k] = code_fin
                fini = True
                break
            j += 1
        if not fini:
            # fin des données : position valorisée à la dernière cotation
            ii = m - 1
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


def exiger_marche(marche: dict) -> None:
    """Refuse un marché incomplet, ou dont un prix ou un coût est vide (NaN) ou infini."""
    for cle in ("sec", "mo", "mh", "ml", "mc", "n", "demi", "gliss"):
        if cle not in marche:
            raise KeyError(f"marché incomplet : colonne « {cle} » absente (utiliser labo.marche.charger ou habiller)")
    exiger_finis({cle: marche[cle] for cle in ("mo", "mh", "ml", "mc", "demi", "gliss", "agitation") if cle in marche}, "marché aux prix ou aux coûts")


def simuler(marche: dict, ordres: dict, gliss_marche: float = 0.0, dist_min: float = 0.0, sans_limite: bool = False,
            marche_verifie: bool = False) -> dict:
    """Simule des ordres indépendants.

    marche : sec, mo, mh, ml, mc (prix milieu en points), n (ticks par seconde), demi (demi-spread du broker visé,
             en points), gliss (glissement de stop attendu à chaque seconde, en points). Un marché sans `demi`, `gliss`
             ou `n` est refusé : voir labo/marche.py (`charger`, `habiller`). Un prix ou un coût absent (NaN) ou infini aussi.
    ordres : t_dec (secondes Unix), sens (+1/-1), tp, sl (points), duree_max (secondes, 0 = sans),
             t_limite (secondes Unix : fin de séance, obligatoire et finie pour chaque ordre, sauf `sans_limite=True`).
    marche_verifie : `exiger_marche` vient d'être passé sur ce marché (outils/temoin.py y joue des centaines de tirages).
    """
    if not marche_verifie:
        exiger_marche(marche)
    t_dec = np.ascontiguousarray(ordres["t_dec"], dtype=np.int64)
    n = t_dec.shape[0]
    t_limite = heures_limites(ordres, n, sans_limite, SANS_LIMITE)

    def col(nom, typ, defaut=None):
        v = ordres.get(nom)
        if v is None:
            if defaut is None:
                raise KeyError(f"ordres sans colonne « {nom} »")
            v = np.full(n, defaut)
        return np.ascontiguousarray(np.broadcast_to(np.asarray(v), (n,)), dtype=typ)

    sec = np.ascontiguousarray(marche["sec"], dtype=np.int64)
    etat, t_e, p_e, t_s, p_s, p_ref, demi_e = _simuler(
        sec,
        np.ascontiguousarray(marche["mo"], dtype=np.float64), np.ascontiguousarray(marche["mh"], dtype=np.float64),
        np.ascontiguousarray(marche["ml"], dtype=np.float64), np.ascontiguousarray(marche["mc"], dtype=np.float64),
        np.ascontiguousarray(marche["n"], dtype=np.int64),
        np.ascontiguousarray(marche["demi"], dtype=np.float64), np.ascontiguousarray(marche["gliss"], dtype=np.float64),
        t_dec, col("sens", np.int64), col("tp", np.float64), col("sl", np.float64),
        col("duree_max", np.int64, 0), t_limite,
        float(gliss_marche), float(dist_min))
    return {"etat": etat, "t_entree": t_e, "prix_entree": p_e, "t_sortie": t_s, "prix_sortie": p_s,
            "prix_ref": p_ref, "demi_entree": demi_e}


@njit(cache=True)
def _portefeuille(t_dec, sens, t_e, p_e, t_s, p_s, etat, fraction, jour, cote_dec, max_positions, sens_unique,
                  ajout_si_gain, pause_s, perte_jour_max, trades_jour_max, pertes_suite_max, pause_apres_pertes_s):
    """Applique les règles de portefeuille dans l'ordre du temps. Renvoie le masque des ordres pris.

    Les ordres doivent être triés par t_dec. Chaque ordre garde son issue simulée (les positions n'interagissent
    que par ces règles). Tout se décide avec ce qui est connu au tick de décision : une position qui se ferme plus
    tard dans la même seconde est encore ouverte, et « en gain » se juge à la cotation de ce tick (`cote_dec` :
    prix auquel une position de même sens serait clôturée à cet instant), pas au prix d'exécution du nouvel ordre."""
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
            if t_s[a] < td:        # fermée strictement avant la seconde de décision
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
                # la position existante doit être en gain à la cotation du tick de décision (côté clôture)
                if sens[a] * (cote_dec[k] - p_e[a]) <= 0:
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


def vers_table(res: dict, ordres: dict, fraction=1.0, selection=None, groupe=None, sec=None) -> pd.DataFrame:
    """Transforme la sortie de `simuler` en table d'ordres au format du juge (outils/score.py).

    sec : secondes cotées du marché simulé (marche["sec"]). Avec elles, la table porte la colonne `silence` : vrai si l'ordre a
    traversé un silence imprévu de la source (labo.marche.traverse_silence). Sans elles, pas de colonne, et le juge des
    interdits refuse toute position gardée d'une séance à l'autre."""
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
    ps = res["prix_sortie"][idx]
    aussitot = etat[idx] == IMMEDIAT
    # ordre fermé aussitôt : la position a été ouverte et fermée au même instant, au prix de clôture ; ce prix tient
    # lieu de stop (le stop demandé était déjà dépassé) et il n'y a plus d'objectif
    stop = np.where(aussitot, ps, ref - sens * sl)
    objectif = np.where(aussitot, np.nan, ref + sens * tp)
    df = pd.DataFrame({
        "groupe": idx if groupe is None else np.asarray(groupe)[idx],
        "t_dec": np.asarray(ordres["t_dec"], dtype=np.int64)[idx],
        "t_entree": res["t_entree"][idx],
        "t_sortie": res["t_sortie"][idx],
        "sens": sens,
        "prix_entree": pe,
        "prix_sortie": ps,
        "fraction": frac,
        "frais_frac": 0.0,
        "sl_initial": stop,
        "sl_final": stop,
        "tp": objectif,
        "ouvert_fin": etat[idx] == OUVERT,
        "motif": [MOTIFS[int(e)] for e in etat[idx]],
        "cout_spread_frac": 2.0 * res["demi_entree"][idx] / pe,
    })
    if sec is not None:
        from labo import marche                        # ici et non en tête : marche importe ce module
        df["silence"] = marche.traverse_silence(sec, df["t_entree"].to_numpy(), df["t_sortie"].to_numpy())
    return df


def portefeuille(res: dict, ordres: dict, jour, fraction=1.0, max_positions: int = 1, sens_unique: bool = True,
                 ajout_si_gain: bool = True, pause_s: int = 0, perte_jour_max: float = 0.0, trades_jour_max: int = 0,
                 pertes_suite_max: int = 0, pause_apres_pertes_s: int = 0) -> np.ndarray:
    """Masque des ordres réellement pris après application des règles de portefeuille (ordres triés par t_dec)."""
    t_dec = np.ascontiguousarray(ordres["t_dec"], dtype=np.int64)
    n = t_dec.shape[0]
    if n and (np.diff(t_dec) < 0).any():
        raise ValueError("les ordres doivent être triés par instant de décision")
    sens = np.ascontiguousarray(np.broadcast_to(np.asarray(ordres["sens"]), (n,)), dtype=np.int64)
    # cotation de clôture au tick de décision : bid pour un achat (ask de référence − spread), ask pour une vente
    cote_dec = np.ascontiguousarray(res["prix_ref"] - sens * 2.0 * res["demi_entree"], dtype=np.float64)
    return _portefeuille(
        t_dec, sens,
        res["t_entree"], res["prix_entree"], res["t_sortie"], res["prix_sortie"], res["etat"].astype(np.int8),
        np.ascontiguousarray(np.broadcast_to(np.asarray(fraction, dtype=np.float64), (n,))),
        np.ascontiguousarray(jour, dtype=np.int64), cote_dec, int(max_positions), bool(sens_unique), bool(ajout_si_gain),
        int(pause_s), float(perte_jour_max), int(trades_jour_max), int(pertes_suite_max), int(pause_apres_pertes_s))
