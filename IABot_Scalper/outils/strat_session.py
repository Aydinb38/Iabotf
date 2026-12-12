"""strat_session.py - strategies intrajournalieres de seance (indices, or) : simulateurs dedies (numba).

Toutes les decisions sont prises a la CLOTURE d'une barre M1 et executees a l'OUVERTURE de la barre suivante.
Prix BID + spread (ask = bid + sp) ; commission aller-retour et slippage deduits. Resultats en R net, ou
R = distance du stop "catastrophe" (stop dur place avec l'ordre, comme dans l'EA).

Strategies :
- noise_area : cassure de la "zone de bruit" dependant de l'heure (Zarattini, Aziz & Barbon 2024), decisions a
  intervalles fixes (30 min par defaut), sortie par stop suiveur max(borne, VWAP) evalue aux decisions, stop dur
  a la borne opposee (verifie a chaque minute), cloture forcee avant la fin de seance ;
- late_momentum : momentum de fin de seance (Gao et al. 2018 ; Baltussen et al. 2021) : a T-30 min, sens du
  rendement depuis la cloture de la veille, sortie avant la cloture ;
- orb : cassure du range d'ouverture (Zarattini, Barbon & Aziz 2024), utilisable comme filtre.
"""
import numpy as np
from numba import njit

import feat


# ----------------------------------------------------------------------------------------------------------
# zone de bruit
# ----------------------------------------------------------------------------------------------------------
@njit(cache=True)
def _sim_noise(o, h, l, c, sp, sess, k, ub, lb, vwap, step, first_k, last_k, open_off_min,
               comm, slip, slip_stop, exit_mode, allow_long, allow_short, hard_mult, min_risk, vwap_confirm):
    """Codes de sortie : 0 stop dur, 1 stop suiveur (mode 1), 2 sortie a une decision, 4 fin de seance,
       7 fin des donnees.
       exit_mode 0 : sortie si la cloture d'une barre de decision franchit le stop suiveur (comme le papier) ;
       exit_mode 1 : le stop suiveur est un vrai stop (verifie a chaque minute, mis a jour aux decisions).
    hard_mult : stop dur = entree -/+ hard_mult * (ub - lb) / 2 (>= min_risk) ; 0 => borne opposee."""
    n = len(c)
    max_tr = n // 30 + 10
    t_e = np.empty(max_tr, np.int64)
    t_x = np.empty(max_tr, np.int64)
    t_d = np.empty(max_tr, np.int64)
    t_r = np.empty(max_tr)
    t_gross = np.empty(max_tr)
    t_risk = np.empty(max_tr)
    t_code = np.empty(max_tr, np.int64)
    nt = 0
    pos = 0
    entry = 0.0
    hard = 0.0
    trail = 0.0
    e_idx = -1
    pending = 0          # ordre a executer a l'ouverture de la barre suivante : +1/-1 entree, 9 sortie
    pending_flip = 0
    for i in range(n):
        # ---- execution de l'ordre decide a la cloture de la barre precedente (ouverture de i)
        if pending != 0:
            if pos != 0 and (pending == 9 or pending == 8):
                px = o[i] if pos > 0 else o[i] + sp[i]
                px = px - slip if pos > 0 else px + slip
                gross = pos * (px - entry)
                risk = abs(entry - hard)
                t_e[nt] = e_idx
                t_x[nt] = i
                t_d[nt] = pos
                t_gross[nt] = gross
                t_r[nt] = (gross - comm) / risk
                t_risk[nt] = risk
                t_code[nt] = 2 if pending == 9 else 4
                nt += 1
                pos = 0
            if pending == 9 or pending == 8:
                pending = pending_flip
                pending_flip = 0
            if pending == 1 or pending == -1:
                d = pending
                if sess[i] >= 0 and sess[i] == sess[i - 1] and k[i] <= last_k:
                    entry = (o[i] + sp[i] + slip) if d > 0 else (o[i] - slip)
                    half = (ub[i - 1] - lb[i - 1]) / 2.0
                    if hard_mult > 0:
                        dist = max(hard_mult * half, min_risk)
                        hard = entry - dist if d > 0 else entry + dist
                    else:
                        hard = lb[i - 1] if d > 0 else ub[i - 1]
                        if d > 0 and entry - hard < min_risk:
                            hard = entry - min_risk
                        if d < 0 and hard - entry < min_risk:
                            hard = entry + min_risk
                    trail = hard
                    pos = d
                    e_idx = i
            pending = 0
        if pos != 0:
            # ---- stop dur (et stop suiveur en mode 1), verifie sur la barre i, cote de sortie
            stop = hard
            if exit_mode == 1:
                if pos > 0 and trail > stop:
                    stop = trail
                if pos < 0 and trail < stop:
                    stop = trail
            if pos > 0:
                lo = l[i]
                hit = lo <= stop
                if hit:
                    px = stop - slip_stop
                    if o[i] < stop and i > e_idx:
                        px = o[i] - slip_stop
            else:
                hi = h[i] + sp[i]
                hit = hi >= stop
                if hit:
                    px = stop + slip_stop
                    if o[i] + sp[i] > stop and i > e_idx:
                        px = o[i] + sp[i] + slip_stop
            if hit:
                gross = pos * (px - entry)
                risk = abs(entry - hard)
                t_e[nt] = e_idx
                t_x[nt] = i
                t_d[nt] = pos
                t_gross[nt] = gross
                t_r[nt] = (gross - comm) / risk
                t_risk[nt] = risk
                t_code[nt] = 0 if stop == hard else 1
                nt += 1
                pos = 0
        # ---- fin de seance : sortie forcee a l'ouverture de la barre suivante
        if sess[i] < 0:
            continue
        if pos != 0 and (k[i] >= last_k or i + 1 >= n or sess[i + 1] != sess[i]):
            pending = 8
            pending_flip = 0
            continue
        # ---- decisions aux barres dont la cloture tombe sur la grille
        if k[i] + 1 < first_k or k[i] >= last_k:
            continue
        if (k[i] + 1 + open_off_min) % step != 0:
            continue
        if np.isnan(ub[i]) or np.isnan(lb[i]) or np.isnan(vwap[i]):
            continue
        sig = 0
        if c[i] > ub[i] and allow_long and ((not vwap_confirm) or c[i] > vwap[i]):
            sig = 1
        elif c[i] < lb[i] and allow_short and ((not vwap_confirm) or c[i] < vwap[i]):
            sig = -1
        if pos == 0:
            if sig != 0:
                pending = sig
        else:
            # stop suiveur : long -> max(borne haute, vwap) ; short -> min(borne basse, vwap)
            if pos > 0:
                new_trail = max(ub[i], vwap[i])
                if new_trail > trail:
                    trail = new_trail
                if exit_mode == 0 and c[i] < max(ub[i], vwap[i]):
                    pending = 9
                    pending_flip = -1 if sig == -1 else 0
            else:
                new_trail = min(lb[i], vwap[i])
                if new_trail < trail:
                    trail = new_trail
                if exit_mode == 0 and c[i] > min(lb[i], vwap[i]):
                    pending = 9
                    pending_flip = 1 if sig == 1 else 0
    if pos != 0:
        # fin des donnees : cloture au dernier prix connu (code 7)
        px = c[n - 1] if pos > 0 else c[n - 1] + sp[n - 1]
        gross = pos * (px - entry)
        risk = abs(entry - hard)
        t_e[nt] = e_idx
        t_x[nt] = n - 1
        t_d[nt] = pos
        t_gross[nt] = gross
        t_r[nt] = (gross - comm) / risk
        t_risk[nt] = risk
        t_code[nt] = 7
        nt += 1
    return t_e[:nt], t_x[:nt], t_d[:nt], t_r[:nt], t_gross[:nt], t_risk[:nt], t_code[:nt]


def noise_bounds(d, S, vm=1.0, lookback=14, length=390, gap_adjust=True):
    """Bornes de la zone de bruit pour chaque barre de seance (connues a la cloture de la barre)."""
    sig = feat.noise_sigma(S, d["c"], lookback=lookback, length=length)
    prev = feat.prev_session_close(S, d["c"])
    op = S["sopen"]
    if gap_adjust:
        top = np.where(np.isnan(prev), op, np.maximum(op, prev))
        bot = np.where(np.isnan(prev), op, np.minimum(op, prev))
    else:
        top = op
        bot = op
    ub = top * (1.0 + vm * sig)
    lb = bot * (1.0 - vm * sig)
    return ub, lb, sig


def run_noise(d, S, cost, vm=1.0, lookback=14, step=30, first_min=30, exit_before_close=1, length=390,
              open_off_min=30, exit_mode=0, allow_long=True, allow_short=True, hard_mult=0.0, min_risk_frac=0.001,
              bounds=None, vwap_confirm=True):
    """d : barres M1 (t,o,h,l,c,sp) ; S : feat.session(...) ; cost : dict(comm, slip, slip_stop) en prix."""
    if bounds is None:
        ub, lb, _ = noise_bounds(d, S, vm, lookback, length)
    else:
        ub, lb = bounds
    last_k = length - 1 - exit_before_close
    min_risk = float(np.nanmedian(d["c"])) * min_risk_frac
    r = _sim_noise(d["o"], d["h"], d["l"], d["c"], d["sp"], S["sess"], S["k"], ub, lb, S["vwap"],
                   int(step), int(first_min), int(last_k), int(open_off_min), float(cost.get("comm", 0.0)),
                   float(cost.get("slip", 0.0)), float(cost.get("slip_stop", 0.0)), int(exit_mode),
                   bool(allow_long), bool(allow_short), float(hard_mult), float(min_risk), bool(vwap_confirm))
    keys = ["e", "x", "d", "r", "gross", "risk", "code"]
    tr = dict(zip(keys, r))
    tr["t_in"] = d["t"][tr["e"]]
    tr["t_out"] = d["t"][tr["x"]]
    return tr


# ----------------------------------------------------------------------------------------------------------
# momentum de fin de seance
# ----------------------------------------------------------------------------------------------------------
def late_momentum_signals(d, S, prev_close, decide_k, sigma_lb=60, k_thr=0.0, ref="prev_close"):
    """Signal a la cloture de la barre decide_k (minute depuis l'ouverture) : signe du rendement depuis la
    cloture de la veille (ref='prev_close') ou depuis l'ouverture (ref='open'), si |r| >= k_thr * sigma
    (sigma = ecart-type des `sigma_lb` derniers rendements de meme type). Retourne indices de decision et sens."""
    idx = np.flatnonzero((S["sess"] >= 0) & (S["k"] == decide_k))
    base = prev_close[idx] if ref == "prev_close" else S["sopen"][idx]
    ret = d["c"][idx] / base - 1.0
    ok = np.isfinite(ret)
    idx, ret = idx[ok], ret[ok]
    out_i, out_d = [], []
    for j in range(len(idx)):
        if k_thr > 0:
            if j < sigma_lb:
                continue
            sd = np.std(ret[j - sigma_lb:j])
            if abs(ret[j]) < k_thr * sd:
                continue
        if ret[j] == 0:
            continue
        out_i.append(idx[j])
        out_d.append(1 if ret[j] > 0 else -1)
    return np.array(out_i, np.int64), np.array(out_d, np.int64)


# ----------------------------------------------------------------------------------------------------------
# outils communs
# ----------------------------------------------------------------------------------------------------------
def session_exit_index(S, last_k):
    """Pour chaque barre de seance : indice de la barre (dans la meme seance) dont la minute vaut last_k+1
    (ouverture = instant de sortie), ou la derniere barre de la seance."""
    n = len(S["sess"])
    out = np.full(n, -1, np.int64)
    sess = S["sess"]
    idx = np.flatnonzero(sess >= 0)
    if len(idx) == 0:
        return out
    bounds = np.flatnonzero(np.r_[True, np.diff(sess[idx]) != 0, True])
    for a, b in zip(bounds[:-1], bounds[1:]):
        ii = idx[a:b]
        kk = S["k"][ii]
        tgt = ii[kk >= last_k + 1]
        ex = tgt[0] if len(tgt) else min(ii[-1] + 1, n - 1)
        out[ii] = ex
    return out


@njit(cache=True)
def sim_fixed_exit(o, h, l, c, sp, sig_i, sig_d, sig_exit, sig_sl, comm, slip, slip_stop):
    """Entree a l'ouverture de sig_i+1, sortie a l'ouverture de sig_exit (ou au stop dur sig_sl, distance)."""
    n = len(sig_i)
    out_r = np.empty(n)
    out_e = np.empty(n, np.int64)
    out_x = np.empty(n, np.int64)
    out_g = np.empty(n)
    out_code = np.empty(n, np.int64)
    busy = -1
    m = 0
    for s in range(n):
        e = sig_i[s] + 1
        x = sig_exit[s]
        if e <= busy or x <= e or e >= len(o):
            continue
        d = sig_d[s]
        entry = (o[e] + sp[e] + slip) if d > 0 else (o[e] - slip)
        dist = sig_sl[s]
        stop = entry - dist if d > 0 else entry + dist
        code = 2
        px = 0.0
        j = e
        done = False
        while j < x:
            if d > 0:
                if l[j] <= stop:
                    px = stop - slip_stop
                    if j > e and o[j] < stop:
                        px = o[j] - slip_stop
                    code = 0
                    done = True
                    break
            else:
                if h[j] + sp[j] >= stop:
                    px = stop + slip_stop
                    if j > e and o[j] + sp[j] > stop:
                        px = o[j] + sp[j] + slip_stop
                    code = 0
                    done = True
                    break
            j += 1
        if not done:
            j = x
            px = (o[x] - slip) if d > 0 else (o[x] + sp[x] + slip)
        g = d * (px - entry)
        out_r[m] = (g - comm) / dist
        out_e[m] = e
        out_x[m] = j
        out_g[m] = g
        out_code[m] = code
        m += 1
        busy = j
    return out_e[:m], out_x[:m], out_r[:m], out_g[:m], out_code[:m]


@njit(cache=True)
def sim_levels(o, h, l, c, sp, sig_i, sig_d, sig_exit, sl_level, tp_level, tp_r, comm, slip, slip_stop,
               min_dist, tp_min_bars):
    """Simulateur generique a niveaux : decision a la cloture de sig_i, entree a l'ouverture de sig_i+1,
    stop dur au niveau sl_level (verifie a chaque minute, pessimiste), objectif au niveau tp_level (NaN = aucun)
    ou a tp_r x R (si tp_r > 0), actif seulement apres tp_min_bars minutes (regle des 5 minutes du contrat UE),
    sortie a l'ouverture de sig_exit sinon.  Une position a la fois.  Trade ignore si le stop est du mauvais
    cote de l'entree ou a moins de min_dist.
    Codes : 0 stop, 1 objectif, 2 temps (fin de seance)."""
    n = len(sig_i)
    out_e = np.empty(n, np.int64)
    out_x = np.empty(n, np.int64)
    out_d = np.empty(n, np.int64)
    out_r = np.empty(n)
    out_g = np.empty(n)
    out_risk = np.empty(n)
    out_code = np.empty(n, np.int64)
    busy = -1
    m = 0
    nb = len(o)
    for s in range(n):
        e = sig_i[s] + 1
        x = sig_exit[s]
        if e <= busy or e >= nb or x <= e:
            continue
        d = sig_d[s]
        entry = (o[e] + sp[e] + slip) if d > 0 else (o[e] - slip)
        stop = sl_level[s]
        dist = (entry - stop) if d > 0 else (stop - entry)
        if not (dist >= min_dist):
            continue
        if tp_r[s] > 0:
            tp = entry + d * tp_r[s] * dist
        else:
            tp = tp_level[s]
        has_tp = not np.isnan(tp)
        if has_tp and ((d > 0 and tp <= entry) or (d < 0 and tp >= entry)):
            continue          # objectif deja depasse a l'entree : pas de trade
        code = 2
        px = 0.0
        j = e
        done = False
        while j < x:
            if d > 0:
                if l[j] <= stop:
                    px = stop - slip_stop
                    if j > e and o[j] < stop:
                        px = o[j] - slip_stop
                    code = 0
                    done = True
                    break
                if has_tp and (j - e) >= tp_min_bars and h[j] >= tp:
                    px = tp
                    if j > e and o[j] > tp:
                        px = o[j]
                    code = 1
                    done = True
                    break
            else:
                if h[j] + sp[j] >= stop:
                    px = stop + slip_stop
                    if j > e and o[j] + sp[j] > stop:
                        px = o[j] + sp[j] + slip_stop
                    code = 0
                    done = True
                    break
                if has_tp and (j - e) >= tp_min_bars and l[j] + sp[j] <= tp:
                    px = tp
                    if j > e and o[j] + sp[j] < tp:
                        px = o[j] + sp[j]
                    code = 1
                    done = True
                    break
            j += 1
        if not done:
            j = x
            px = (o[x] - slip) if d > 0 else (o[x] + sp[x] + slip)
        g = d * (px - entry)
        out_e[m] = e
        out_x[m] = j
        out_d[m] = d
        out_g[m] = g
        out_risk[m] = dist
        out_r[m] = (g - comm) / dist
        out_code[m] = code
        m += 1
        busy = j
    return out_e[:m], out_x[:m], out_d[:m], out_r[:m], out_g[:m], out_risk[:m], out_code[:m]


def run_levels(d, sig_i, sig_d, sig_exit, sl_level, tp_level=None, tp_r=None, cost=None, min_dist=0.0,
               tp_min_bars=5):
    n = len(sig_i)
    cost = cost or {}
    tp_level = np.full(n, np.nan) if tp_level is None else np.asarray(tp_level, float)
    tp_r = np.zeros(n) if tp_r is None else np.asarray(tp_r, float)
    order = np.argsort(sig_i, kind="stable")
    r = sim_levels(d["o"], d["h"], d["l"], d["c"], d["sp"], np.asarray(sig_i, np.int64)[order],
                   np.asarray(sig_d, np.int64)[order], np.asarray(sig_exit, np.int64)[order],
                   np.asarray(sl_level, float)[order], tp_level[order], tp_r[order],
                   float(cost.get("comm", 0.0)), float(cost.get("slip", 0.0)), float(cost.get("slip_stop", 0.0)),
                   float(min_dist), int(tp_min_bars))
    keys = ["e", "x", "d", "r", "gross", "risk", "code"]
    tr = dict(zip(keys, r))
    tr["t_in"] = d["t"][tr["e"]]
    tr["t_out"] = d["t"][tr["x"]]
    return tr
