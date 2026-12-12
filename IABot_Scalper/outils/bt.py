"""bt.py - moteur de backtest du projet IABot_Scalper (barres M1, numba).

Conventions (identiques partout dans le projet) :
- Donnees M1 en prix BID : t (epoch UTC, ouverture de la barre), o, h, l, c ; sp = spread (prix) de la barre.
  ask = bid + sp.  Les donnees "mid" sont converties en bid = mid - sp/2 par les chargeurs.
- Les signaux sont calcules sur des barres CLOTUREES ; l'entree se fait a l'OUVERTURE de la barre suivante
  (indice e).  Achat au ask (o[e] + sp[e] + slip), vente au bid (o[e] - slip).
- Sorties : un achat sort sur le bid (SL si l <= SL, TP si h >= TP) ; une vente sort sur le ask
  (SL si h + sp >= SL, TP si l + sp <= TP).  Gap au-dela du stop : sortie au prix d'ouverture (pire).
- Regle pessimiste : si SL et TP sont touches dans la meme barre M1, le SL est suppose touche en premier.
- La commission (aller-retour, en prix par unite) et le slippage des sorties stop sont deduits du resultat.
- R = distance initiale entre le prix d'entree reel et le SL.  Resultat en R net de tous les couts.
"""
import math

import numpy as np
from numba import njit

# codes de sortie
EX_SL, EX_TP, EX_TIME, EX_EOD, EX_GAP, EX_BE, EX_TRAIL, EX_END = 0, 1, 2, 3, 4, 5, 6, 7
EXIT_NAMES = {0: "SL", 1: "TP", 2: "temps", 3: "fin de seance", 4: "trou de donnees", 5: "break-even",
              6: "trailing", 7: "fin des donnees"}


@njit(cache=True)
def simulate(o, h, l, c, sp, t, sig_i, sig_dir, sig_sl, sig_tp, comm, slip, slip_stop,
             be_r, be_lock_r, trail_start_r, trail_dist_r, partial_r, partial_frac,
             max_bars, exit_tod, tod_off, max_gap_sec, one_at_a_time):
    """Simulation sequentielle.

    sig_i[k]   : indice de la barre d'ENTREE (ouverture) du signal k (trie croissant)
    sig_dir[k] : +1 achat, -1 vente
    sig_sl[k]  : distance du stop (prix, > 0) mesuree depuis le prix d'entree reel
    sig_tp[k]  : distance du take profit (prix) ; <= 0 : pas de TP
    comm       : commission aller-retour en prix par unite de volume
    slip       : slippage d'entree (prix) ; slip_stop : slippage supplementaire sur les sorties stop
    be_r       : break-even a +be_r R (<=0 : desactive) ; le stop passe a entree + be_lock_r R
    trail_*    : trailing en R (trail_dist_r <= 0 : desactive)
    partial_*  : cloture partielle de partial_frac a +partial_r R (frac <= 0 : desactive)
    max_bars   : duree max en barres M1 (<=0 : illimite)
    exit_tod   : heure de sortie forcee en secondes depuis minuit dans le fuseau (t + tod_off) ; < 0 : aucune
    max_gap_sec: trou de donnees au-dela duquel la position est fermee
    """
    n = len(sig_i)
    out_e = np.empty(n, np.int64)
    out_x = np.empty(n, np.int64)
    out_d = np.empty(n, np.int64)
    out_r = np.empty(n)
    out_cost = np.empty(n)
    out_mfe = np.empty(n)
    out_mae = np.empty(n)
    out_code = np.empty(n, np.int64)
    out_risk = np.empty(n)
    out_entry = np.empty(n)
    k = 0
    busy = -1
    m = len(o)
    for s in range(n):
        e = sig_i[s]
        if e >= m - 1:
            continue
        if one_at_a_time and e <= busy:
            continue
        d = sig_dir[s]
        dist = sig_sl[s]
        if dist <= 0.0:
            continue
        if d > 0:
            entry = o[e] + sp[e] + slip
            sl = entry - dist
            tp = entry + sig_tp[s] if sig_tp[s] > 0 else 1e300
        else:
            entry = o[e] - slip
            sl = entry + dist
            tp = entry - sig_tp[s] if sig_tp[s] > 0 else -1e300
        R = dist
        best = 0.0
        worst = 0.0
        realized = 0.0
        rem = 1.0
        be_done = False
        part_done = False
        moved = 0          # 0 = stop initial, 1 = break-even, 2 = trailing
        j = e
        code = EX_END
        exit_px = entry
        while True:
            # --- extremes de la barre j (cote de sortie)
            if d > 0:
                lo = l[j]
                hi = h[j]
                op = o[j]
            else:
                lo = l[j] + sp[j]
                hi = h[j] + sp[j]
                op = o[j] + sp[j]
            # --- stop d'abord (pessimiste)
            if d > 0:
                if lo <= sl:
                    px = sl - slip_stop
                    if j > e and op < sl:
                        px = op - slip_stop
                        code = EX_GAP if moved == 0 else (EX_BE if moved == 1 else EX_TRAIL)
                    else:
                        code = EX_SL if moved == 0 else (EX_BE if moved == 1 else EX_TRAIL)
                    exit_px = px
                    worst = min(worst, (px - entry) / R)
                    break
                if hi >= tp:
                    exit_px = tp
                    code = EX_TP
                    best = max(best, (tp - entry) / R)
                    break
                fav = (hi - entry) / R
                adv = (lo - entry) / R
            else:
                if hi >= sl:
                    px = sl + slip_stop
                    if j > e and op > sl:
                        px = op + slip_stop
                        code = EX_GAP if moved == 0 else (EX_BE if moved == 1 else EX_TRAIL)
                    else:
                        code = EX_SL if moved == 0 else (EX_BE if moved == 1 else EX_TRAIL)
                    exit_px = px
                    worst = min(worst, (entry - px) / R)
                    break
                if lo <= tp:
                    exit_px = tp
                    code = EX_TP
                    best = max(best, (entry - tp) / R)
                    break
                fav = (entry - lo) / R
                adv = (entry - hi) / R
            if fav > best:
                best = fav
            if adv < worst:
                worst = adv
            # --- gestion (appliquee a partir de la barre suivante)
            if partial_frac > 0.0 and (not part_done) and best >= partial_r:
                realized += partial_frac * partial_r
                rem -= partial_frac
                part_done = True
            if be_r > 0.0 and (not be_done) and best >= be_r:
                be_done = True
                nsl = entry + d * be_lock_r * R
                if (d > 0 and nsl > sl) or (d < 0 and nsl < sl):
                    sl = nsl
                    moved = 1
            if trail_dist_r > 0.0 and best >= trail_start_r:
                nsl = entry + d * (best - trail_dist_r) * R
                if (d > 0 and nsl > sl) or (d < 0 and nsl < sl):
                    sl = nsl
                    moved = 2
            j += 1
            if j >= m:
                j = m - 1
                exit_px = c[j] if d > 0 else c[j] + sp[j]
                code = EX_END
                break
            gap = t[j] - t[j - 1] > max_gap_sec
            timeout = max_bars > 0 and (j - e) >= max_bars
            eod = False
            if exit_tod >= 0:
                tod_prev = (t[j - 1] + tod_off) % 86400
                tod_now = (t[j] + tod_off) % 86400
                # franchissement de l'heure de sortie (y compris passage de minuit)
                if tod_now >= exit_tod and (tod_prev < exit_tod or tod_now < tod_prev):
                    eod = True
                if tod_now < tod_prev and tod_prev < exit_tod:
                    eod = True
            if gap or timeout or eod:
                if gap:
                    # sortie au dernier prix connu avant le trou (prudent : cloture de la barre precedente)
                    exit_px = c[j - 1] if d > 0 else c[j - 1] + sp[j - 1]
                    code = EX_GAP
                    j = j - 1
                else:
                    exit_px = o[j] if d > 0 else o[j] + sp[j]
                    code = EX_TIME if timeout else EX_EOD
                break
        res = realized + rem * d * (exit_px - entry) / R
        cost_r = comm / R
        out_e[k] = e
        out_x[k] = j
        out_d[k] = d
        out_r[k] = res - cost_r
        out_cost[k] = cost_r + (sp[e] + 2.0 * slip) / R
        out_mfe[k] = best
        out_mae[k] = worst
        out_code[k] = code
        out_risk[k] = R
        out_entry[k] = entry
        k += 1
        busy = j
    return (out_e[:k], out_x[:k], out_d[:k], out_r[:k], out_cost[:k], out_mfe[:k], out_mae[:k],
            out_code[:k], out_risk[:k], out_entry[:k])


def run(data, sig_i, sig_dir, sig_sl, sig_tp, cost, be_r=0.0, be_lock_r=0.0, trail_start_r=0.0,
        trail_dist_r=0.0, partial_r=0.0, partial_frac=0.0, max_bars=0, exit_tod=-1, tod_off=0,
        max_gap_sec=4 * 3600, one_at_a_time=True):
    """Enveloppe : data = dict (t,o,h,l,c,sp) ; cost = dict(comm, slip, slip_stop) en prix."""
    order = np.argsort(sig_i, kind="stable")
    r = simulate(data["o"], data["h"], data["l"], data["c"], data["sp"], data["t"],
                 np.asarray(sig_i, np.int64)[order], np.asarray(sig_dir, np.int64)[order],
                 np.asarray(sig_sl, np.float64)[order], np.asarray(sig_tp, np.float64)[order],
                 float(cost.get("comm", 0.0)), float(cost.get("slip", 0.0)), float(cost.get("slip_stop", 0.0)),
                 float(be_r), float(be_lock_r), float(trail_start_r), float(trail_dist_r),
                 float(partial_r), float(partial_frac), int(max_bars), int(exit_tod), int(tod_off),
                 int(max_gap_sec), bool(one_at_a_time))
    keys = ["e", "x", "d", "r", "cost_r", "mfe", "mae", "code", "risk", "entry"]
    tr = dict(zip(keys, r))
    tr["t_in"] = data["t"][tr["e"]]
    tr["t_out"] = data["t"][tr["x"]]
    return tr


# ----------------------------------------------------------------------------------------------
# statistiques
# ----------------------------------------------------------------------------------------------
def stats(r, t_out=None):
    r = np.asarray(r, float)
    n = len(r)
    if n == 0:
        return dict(n=0)
    g = r[r > 0]
    lo = r[r < 0]
    eq = np.cumsum(r)
    dd = float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())
    sd = r.std(ddof=1) if n > 1 else 0.0
    out = dict(n=n, win=round(100.0 * len(g) / n, 1),
               pf=round(g.sum() / -lo.sum(), 3) if len(lo) and lo.sum() < 0 else float("inf"),
               expR=round(float(r.mean()), 4), totR=round(float(r.sum()), 1), ddR=round(dd, 1),
               avg_win=round(float(g.mean()), 3) if len(g) else 0.0,
               avg_loss=round(float(lo.mean()), 3) if len(lo) else 0.0,
               t=round(float(r.mean() / sd * math.sqrt(n)), 2) if sd > 0 else 0.0,
               sr=round(float(r.mean() / sd), 4) if sd > 0 else 0.0)
    if t_out is not None and n > 1:
        yrs = max((t_out[-1] - t_out[0]) / (365.25 * 86400), 1e-9)
        out["per_year"] = round(n / yrs, 1)
    return out


def equity(r, risk_pct, start=10000.0):
    """Equity composee avec un risque fixe en % par trade (resultats en R nets)."""
    eq = np.empty(len(r) + 1)
    eq[0] = start
    f = risk_pct / 100.0
    for i, x in enumerate(r):
        eq[i + 1] = eq[i] * (1.0 + f * x)
    peak = np.maximum.accumulate(eq)
    return eq, float(((peak - eq) / peak).max() * 100.0)


def yearly(r, t_out):
    import pandas as pd
    s = pd.Series(np.asarray(r, float), index=pd.to_datetime(np.asarray(t_out), unit="s"))
    g = s.groupby(s.index.year)
    return pd.DataFrame({"n": g.size(), "totR": g.sum().round(1), "expR": g.mean().round(3),
                         "win": (g.apply(lambda x: (x > 0).mean() * 100)).round(1)})


# ----------------------------------------------------------------------------------------------
# indicateurs (identiques aux definitions MT5 quand elles existent)
# ----------------------------------------------------------------------------------------------
@njit(cache=True)
def ema(x, n):
    out = np.empty_like(x)
    a = 2.0 / (n + 1.0)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = x[i] * a + out[i - 1] * (1 - a)
    return out


@njit(cache=True)
def sma(x, n):
    out = np.full_like(x, np.nan)
    s = 0.0
    for i in range(len(x)):
        s += x[i]
        if i >= n:
            s -= x[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


@njit(cache=True)
def true_range(h, l, c):
    tr = np.empty_like(c)
    tr[0] = h[0] - l[0]
    for i in range(1, len(c)):
        tr[i] = max(h[i], c[i - 1]) - min(l[i], c[i - 1])
    return tr


def atr(h, l, c, n):  # iATR de MT5 = moyenne simple du true range
    return sma(true_range(h, l, c), n)


@njit(cache=True)
def rsi(c, n):  # iRSI de MT5 (lissage de Wilder)
    out = np.full_like(c, np.nan)
    up = 0.0
    dn = 0.0
    for i in range(1, len(c)):
        dlt = c[i] - c[i - 1]
        u = dlt if dlt > 0 else 0.0
        v = -dlt if dlt < 0 else 0.0
        if i <= n:
            up += u / n
            dn += v / n
        else:
            up = (up * (n - 1) + u) / n
            dn = (dn * (n - 1) + v) / n
        if i >= n:
            out[i] = (50.0 if up == 0 else 100.0) if dn == 0 else 100.0 - 100.0 / (1 + up / dn)
    return out


@njit(cache=True)
def rolling_std(x, n):
    out = np.full_like(x, np.nan)
    s = 0.0
    s2 = 0.0
    for i in range(len(x)):
        s += x[i]
        s2 += x[i] * x[i]
        if i >= n:
            s -= x[i - n]
            s2 -= x[i - n] * x[i - n]
        if i >= n - 1:
            v = s2 / n - (s / n) ** 2
            out[i] = math.sqrt(v) if v > 0 else 0.0
    return out


@njit(cache=True)
def efficiency_ratio(c, n):  # Kaufman : |c - c[-n]| / somme |dc|
    out = np.full_like(c, np.nan)
    for i in range(n, len(c)):
        num = abs(c[i] - c[i - n])
        den = 0.0
        for k in range(i - n + 1, i + 1):
            den += abs(c[k] - c[k - 1])
        out[i] = num / den if den > 0 else 0.0
    return out


def resample(d, sec, offset=0):
    """Agrege des barres M1 (bid) en barres de `sec` secondes. offset decale les frontieres (secondes)."""
    key = (d["t"] + offset) // sec
    brk = np.flatnonzero(np.diff(key)) + 1
    st = np.r_[0, brk]
    en = np.r_[brk, len(key)]
    return {"t": key[st] * sec - offset, "o": d["o"][st], "h": np.maximum.reduceat(d["h"], st),
            "l": np.minimum.reduceat(d["l"], st), "c": d["c"][en - 1],
            "sp": np.maximum.reduceat(d["sp"], st) if "sp" in d else None,
            "i0": st, "i1": en}


def htf_last_closed(ltf_t, ltf_sec, htf_t, htf_sec):
    """Pour chaque barre LTF, indice de la derniere barre HTF CLOTUREE a la cloture de la barre LTF (-1 sinon)."""
    return np.searchsorted(htf_t + htf_sec, ltf_t + ltf_sec, side="right") - 1
