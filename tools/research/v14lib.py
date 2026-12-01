"""v14 : simulateur rapide fidele a la gestion v10 (SL k ATR, TP 2 R, break-even 0,7 R -> +0,1 R, 70 % encaisses a +1 R,
sortie a 15h si gain >= 0,05 R sinon maintien jusqu'a 17h), mise ponderee selon l'heure, couts parametrables.
Sert au walk-forward, aux tests de couts et aux variantes « haute precision ». Ventes uniquement (comme le robot)."""
import numpy as np, pandas as pd
from numba import njit
import v6lib as v

HWB = {8: 1.5, 9: 1.0, 10: 0.9, 11: 1.0, 12: 0.6, 13: 0.4, 14: 0.2}


@njit(cache=True)
def trade_pc(o, h, l, sp, tm, e, R, tpR, be_t, be_l, t1, t2, minp, pt, pc_r, pc_f, comm_pts):
    """vente a o[e] (bid). Renvoie (resultat en R net de commission, indice de sortie, nb de sorties gagnantes, nb de sorties)."""
    n = len(o); entry = o[e]; sl = entry + R; tp = entry - tpR * R; best = 0.0; j = e; late = False
    done = 0.0; rem = 1.0; booked = 0.0; wins = 0; deals = 0
    c = comm_pts * pt / R                         # commission aller-retour exprimee en R (par unite de volume)
    while j < n - 1:
        s = sp[j] * pt
        if j > e:
            if tm[j] - tm[j - 1] > 4 * 3600:
                r = (entry - (o[j] + s)) / R
                return booked + rem * r - c, j, wins + (1 if r > 0 else 0), deals + 1
            tod = (tm[j] % 86400) // 60
            if tod >= t1: late = True
            if late:
                cur = (entry - (o[j] + s)) / R
                if cur >= minp or tod >= t2 or tm[j] - tm[e] >= 20 * 3600:
                    return booked + rem * cur - c, j, wins + (1 if cur > 0 else 0), deals + 1
        if h[j] + s >= sl:
            px = max(sl, o[j] + s) if j > e else sl
            r = (entry - px) / R
            return booked + rem * r - c, j, wins + (1 if r > 0 else 0), deals + 1
        if l[j] + s <= tp:
            return booked + rem * tpR - c, j, wins + 1, deals + 1
        fav = (entry - (l[j] + s)) / R
        if pc_f > 0 and done == 0.0 and fav >= pc_r:
            booked += pc_f * pc_r; rem = 1.0 - pc_f; done = 1.0; wins += 1; deals += 1
        if late and fav >= minp:
            return booked + rem * minp - c, j, wins + 1, deals + 1
        if fav > best: best = fav
        if best >= be_t:
            nsl = entry - be_l * R
            if nsl < sl: sl = nsl
        j += 1
    return booked, j, wins, deals


@njit(cache=True)
def trades_pc(o, h, l, sp, tm, ents, Rs, tpR, be_t, be_l, t1, t2, minp, pt, pc_r, pc_f, comm_pts):
    n = len(ents); r = np.empty(n); x = np.empty(n, np.int64); w = np.empty(n, np.int64); d = np.empty(n, np.int64)
    for k in range(n):
        r[k], x[k], w[k], d[k] = trade_pc(o, h, l, sp, tm, ents[k], Rs[k], tpR, be_t, be_l, t1, t2, minp, pt, pc_r, pc_f, comm_pts)
    return r, x, w, d


def signals(X, rsi=65, bb=1.5, prev=6.0, volr=1.0, h0=8, h1=15, skip_mon=True, skip_fomc=True, skip_me=True, maxsp=20):
    """masque des signaux de vente (barres M5 cloturees) - memes filtres que l'EA v10"""
    tod = ((X.time.values + 300) % 86400) // 60
    dow = X.dow.values
    wk = (dow >= (2 if skip_mon else 1)) & (dow <= 5)
    m = wk & (tod >= h0 * 60) & (tod < h1 * 60) & (X.rsi3.values > rsi) & (X.spread.values <= maxsp) \
        & (X.spread.values * 1e-5 <= 0.1 * 3.0 * X.atr.values) & np.isfinite(X.atr.values)
    if bb > 0: m &= X.bb.values > bb
    if prev > 0: m &= X.prev_rng.values >= prev
    if volr > 0: m &= X.volr.values <= volr
    if skip_fomc: m &= X.day_fomc.values == 0
    if skip_me: m &= X.month_end.values == 0
    return m & (X.next_gap.values <= 600)


def simulate(X, m1, mask, slk=3.0, tpR=2.0, be_t=0.7, be_l=0.1, t1=15 * 60, t2=17 * 60, minp=0.05, pc_r=1.0, pc_f=0.7,
             comm_pts=0.0, spread_add=0.0, spread_floor=0.0, spread_mult=1.0):
    idx = np.flatnonzero(mask)
    ents = X.m1_next.values[idx]; Rs = slk * X.atr.values[idx]
    sp = np.maximum(m1["spread"] * spread_mult + spread_add, spread_floor)
    r, x, w, d = trades_pc(m1["open"], m1["high"], m1["low"], sp, m1["time"], ents, Rs, tpR, be_t, be_l, t1, t2, minp, 1e-5,
                           pc_r, pc_f, comm_pts)
    T = pd.DataFrame({"i": idx, "time": X.time.values[idx], "entry_t": m1["time"][ents], "exit_t": m1["time"][x], "R": r,
                      "wins": w, "deals": d})
    T["day"] = T.time // 86400; T["year"] = pd.to_datetime(T.time, unit="s").dt.year
    T["h"] = (((T.time + 300) % 86400) // 3600).astype(int)
    return T


def book(T, maxpos=10, maxday=10, gap=900, weights=True):
    P = v.portfolio(T, maxpos, maxday, gap)
    P["w"] = P.h.map(HWB).fillna(1.0).values if weights else 1.0
    return P


def equity(P, risk):
    Q = P.sort_values("exit_t"); r = Q.R.values * Q.w.values
    eq = np.cumprod(1 + r * risk / 100.0); peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    return eq, (1 - eq / peak).max() * 100


def summary(P, risk=0.39, label=""):
    if len(P) == 0:
        return dict(label=label, n=0)
    rw = P.R * P.w
    eq, dd = equity(P, risk)
    yrs = max((P.time.max() - P.time.min()) / 86400 / 365.25, 1 / 365.25)
    daily = rw.groupby(P.day).sum()
    mo = (rw * risk).groupby(pd.to_datetime(P.time, unit="s").dt.to_period("M")).sum()
    return dict(label=label, n=len(P), per_yr=round(len(P) / yrs), win_pos=round((P.R > 0).mean() * 100, 1),
                win_deals=round(P.wins.sum() / P.deals.sum() * 100, 1), expR=round(rw.mean(), 4),
                PF=round(rw[rw > 0].sum() / -rw[rw < 0].sum(), 3), sumRw=round(rw.sum(), 1),
                t_day=round(daily.mean() / daily.std() * np.sqrt(len(daily)), 2),
                cagr=round((eq[-1] ** (1 / yrs) - 1) * 100, 1), dd=round(dd, 1),
                mois_pos=round((mo > 0).mean() * 100, 1), mois_med=round(mo.median(), 2), mois_p10=round(mo.quantile(0.1), 2))
