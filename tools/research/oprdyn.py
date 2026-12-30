"""Dynamic opening range ("noise area") for index CFDs.

Toby Crabel's original opening-range breakout is not a time window: it is a trade taken a "stretch" above or below the
open. Zarattini, Aziz & Barbon (2024, "Beat the Market") give that stretch a time profile: at each minute of the session
the band is the average distance the price had travelled from the open, at the same time of day, over the previous
sessions. Inside the bands the market is "noise"; a close outside is a breakout of the day's dynamic opening range.

    upper(t) = max(open, previous close) x (1 + vm x sigma(t))
    lower(t) = min(open, previous close) x (1 - vm x sigma(t))
    sigma(t) = mean over the last `lookback` sessions of |price(t) / open - 1|

Decisions are taken on closed minutes only (no intrabar assumption): the close of minute t-1 is compared with the
levels of minute t-1 and the order is filled at the open of minute t, buys at the ask (bid + recorded spread), sells at
the bid. The same engine can also run a classic fixed opening range (levels = high/low of the first N minutes) so that
both are measured with identical fills and exits.
"""
import numpy as np
import pandas as pd
from numba import njit

import oprlib as L

DPARAMS = [
    ("first", 600),        # first decision minute (local minutes of the day)
    ("step", 30),          # minutes between two entry decisions
    ("last_entry", 930),   # no new entry from this minute
    ("flat_time", 955),    # every position is closed at this minute
    ("trail", 3),          # exit rule on a closed bar: 0 none (hold to the flat time), 1 back inside the broken band,
                           # 2 back through the anchored average price, 3 the tighter of both (paper), 4 opposite band
    ("xstep", 30),         # minutes between two exit checks
    ("max_trades", 99),    # entries per day
    ("direction", 0),      # 0 both, 1 long only, -1 short only
    ("open_min", 570),     # session open (the anchored average starts there)
    ("slip_bps", 0.0),     # adverse slippage of each fill, in 1/10000 of the price
    ("sp_mult", 1.0),      # spread multiplier (stress test)
    ("sp_add", 0.0),       # spread added to every minute, price units
    ("use_vol", 0),        # 1 = volume-weighted anchored average (VWAP with the feed's volume), 0 = time-weighted
    ("entry_avg", 1),      # 1 = an entry also needs the close to be on the right side of the anchored average
    ("xfirst", 0),         # first exit-check minute (0 = same as `first`)
    ("min_hold", 0),       # minutes a position is kept before the trailing exit may act
    ("trail_short", 0),    # exit rule of the short positions (same codes as `trail`); 0 = same rule as the longs
]
DIDX = {k: i for i, (k, _) in enumerate(DPARAMS)}


def make_dparams(**kw):
    p = np.array([v for _, v in DPARAMS], dtype=np.float64)
    for k, v in kw.items():
        p[DIDX[k]] = v
    return p


@njit(cache=True)
def _sim_dyn(i0, i1, mod, o, h, l, c, so, sh, sl, sc, w, ub, lb, flatcap, sd, P):
    first = int(P[0]); step = max(1, int(P[1])); last_entry = int(P[2]); flat_time = int(P[3]); trail = int(P[4])
    xstep = max(1, int(P[5])); max_tr = int(P[6]); dirf = int(P[7]); open_min = int(P[8]); slip_bps = P[9]
    sp_mult = P[10]; sp_add = P[11]; use_vol = P[12] > 0; entry_avg = P[13] > 0
    xfirst = int(P[14]) if P[14] > 0 else first
    min_hold = int(P[15])
    trail_s = int(P[16]) if P[16] > 0 else trail
    nd = len(i0)
    cap = 16
    for d in range(nd):
        cap += max(0, (i1[d] - i0[d]) // step + 2)
    t_day = np.empty(cap, np.int64); t_dir = np.empty(cap, np.int8); t_in = np.empty(cap, np.int64); t_out = np.empty(cap, np.int64)
    t_fin = np.empty(cap, np.float64); t_fout = np.empty(cap, np.float64); t_reason = np.empty(cap, np.int8)
    t_mfe = np.empty(cap, np.float64); t_mae = np.empty(cap, np.float64); t_spr = np.empty(cap, np.float64)
    nt = 0
    for d in range(nd):
        a = i0[d]; b = i1[d]
        if b <= a or flatcap[d] <= first:
            continue
        if mod[a] > open_min + 1:          # no clean session open: the anchored levels would be wrong
            continue
        flat = flat_time if flatcap[d] > flat_time else flatcap[d]
        pos = 0; ntr = 0; s_pw = 0.0; s_w = 0.0; avg = np.nan
        fin = 0.0; stop = 0.0; in_idx = 0; in_min = 0; mfe = 0.0; mae = 0.0; espr = 0.0
        last_i = a
        for i in range(a, b):
            m = mod[i]
            last_i = i
            ob = o[i]; osp = so[i] * sp_mult + sp_add
            slip = slip_bps * 1e-4 * ob
            if m >= flat:
                if pos != 0:
                    xp = ob - slip if pos == 1 else ob + osp + slip
                    t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fin[nt] = fin; t_fout[nt] = xp
                    t_reason[nt] = 3; t_mfe[nt] = mfe; t_mae[nt] = mae; t_spr[nt] = espr; nt += 1; pos = 0
                break
            if i > a and mod[i - 1] >= open_min:
                pc = c[i - 1]; pu = ub[i - 1]; pl = lb[i - 1]
                if pos != 0 and m >= xfirst and (m - xfirst) % xstep == 0 and m - in_min >= min_hold and trail > 0:
                    out = False
                    if pos == 1:
                        if trail == 1:
                            out = pc < pu
                        elif trail == 2:
                            out = pc < avg
                        elif trail == 3:
                            out = pc < pu or pc < avg
                        else:
                            out = pc < pl
                    else:
                        if trail_s == 1:
                            out = pc > pl
                        elif trail_s == 2:
                            out = pc > avg
                        elif trail_s == 3:
                            out = pc > pl or pc > avg
                        else:
                            out = pc > pu
                    if out:
                        xp = ob - slip if pos == 1 else ob + osp + slip
                        t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fin[nt] = fin; t_fout[nt] = xp
                        t_reason[nt] = 4; t_mfe[nt] = mfe; t_mae[nt] = mae; t_spr[nt] = espr; nt += 1; pos = 0
                if pos == 0 and m >= first and (m - first) % step == 0 and m < last_entry and ntr < max_tr and pu == pu and pl == pl:
                    e = 0
                    if pc > pu and dirf >= 0 and (not entry_avg or pc > avg):
                        e = 1
                    elif pc < pl and dirf <= 0 and (not entry_avg or pc < avg):
                        e = -1
                    if e != 0:
                        pos = e; ntr += 1; in_idx = i; in_min = m; espr = osp; mfe = 0.0; mae = 0.0
                        fin = ob + osp + slip if e == 1 else ob - slip
                        stop = fin - e * sd[d] if sd[d] > 0.0 else 0.0
            # protective stop inside the bar (bid for a long, ask for a short), filled at the stop or at the open beyond it
            if pos == 1:
                if stop > 0.0 and l[i] <= stop:
                    xp = (stop if ob > stop else ob) - slip
                    t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fin[nt] = fin; t_fout[nt] = xp
                    t_reason[nt] = 1; t_mfe[nt] = mfe; t_mae[nt] = mae; t_spr[nt] = espr; nt += 1; pos = 0
                else:
                    if h[i] - fin > mfe: mfe = h[i] - fin
                    if fin - l[i] > mae: mae = fin - l[i]
            elif pos == -1:
                hsp = sh[i] * sp_mult + sp_add
                if stop > 0.0 and h[i] + hsp >= stop:
                    xp = (stop if ob + osp < stop else ob + osp) + slip
                    t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fin[nt] = fin; t_fout[nt] = xp
                    t_reason[nt] = 1; t_mfe[nt] = mfe; t_mae[nt] = mae; t_spr[nt] = espr; nt += 1; pos = 0
                else:
                    if fin - l[i] > mfe: mfe = fin - l[i]
                    if h[i] + hsp - fin > mae: mae = h[i] + hsp - fin
            # anchored average of the session, updated with the bar that just traded
            ww = w[i] if use_vol else 1.0
            if ww > 0.0:
                s_pw += (h[i] + l[i] + c[i]) / 3.0 * ww; s_w += ww
                avg = s_pw / s_w
        if pos != 0:      # missing data before the flat time: close on the last bar
            xp = c[last_i] if pos == 1 else c[last_i] + sc[last_i] * sp_mult + sp_add
            t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = last_i; t_fin[nt] = fin; t_fout[nt] = xp
            t_reason[nt] = 5; t_mfe[nt] = mfe; t_mae[nt] = mae; t_spr[nt] = espr; nt += 1
    return (t_day[:nt], t_dir[:nt], t_in[:nt], t_out[:nt], t_fin[:nt], t_fout[:nt], t_reason[:nt], t_mfe[:nt], t_mae[:nt], t_spr[:nt])


# ---------------------------------------------------------------------------------------------------------------------
# levels
# ---------------------------------------------------------------------------------------------------------------------
class Session:
    """Dense view of the cash session: one row per day, one column per minute."""

    def __init__(self, data):
        self.data = data
        om, cm = data.open_min, data.close_min
        v = data.view(om, cm)
        nd = len(data.days); n = cm - om
        cnt = v["i1"] - v["i0"]
        self.day_of = np.repeat(np.arange(nd), cnt)
        self.k = (v["mod"] - om).astype(np.int64)
        has = cnt > 0
        first_min = np.where(has, v["mod"][np.minimum(v["i0"], max(len(v["mod"]) - 1, 0))], 10 ** 6)
        self.ok = has & (data.flatcap > 0) & (first_min <= om + 1)
        C = np.full((nd, n), np.nan)
        C[self.day_of, self.k] = v["c"]
        H = np.full((nd, n), np.nan); H[self.day_of, self.k] = v["h"]
        Lo = np.full((nd, n), np.nan); Lo[self.day_of, self.k] = v["l"]
        # early closes: nothing after the cash close counts
        for d in np.flatnonzero(self.ok & (data.flatcap < cm - 5)):
            cut = int(data.flatcap[d] + 5 - om)
            C[d, cut:] = np.nan; H[d, cut:] = np.nan; Lo[d, cut:] = np.nan
        C[~self.ok] = np.nan; H[~self.ok] = np.nan; Lo[~self.ok] = np.nan
        self.C = pd.DataFrame(C).ffill(axis=1).values      # a missing minute keeps the last price
        self.H, self.Lo = H, Lo
        self.O = np.full(nd, np.nan)
        self.O[self.ok] = v["o"][v["i0"][self.ok]]
        # Cash close of EVERY exchange session that has bars, with or without a clean opening bar: the previous close
        # of the bands and the daily volatility come from the previous exchange session, not from the previous
        # tradable one (a session that opened late, e.g. after a trading halt, still has a close).
        self.cash = has & (data.flatcap > 0)
        Call = np.full((nd, n), np.nan)
        Call[self.day_of, self.k] = v["c"]
        for d in np.flatnonzero(self.cash & (data.flatcap < cm - 5)):
            Call[d, int(data.flatcap[d] + 5 - om):] = np.nan
        last = np.where(self.cash, pd.DataFrame(Call).ffill(axis=1).iloc[:, -1].values, np.nan)
        self.close = last                                   # cash close of the day
        self.prev_close = pd.Series(last).ffill().shift(1).values
        self.v = v
        self.n = n
        self.dnum = data.days.astype("datetime64[D]").astype(np.int64)      # day number, to measure the age of a window
        # volatility of the daily close-to-close returns of the previous sessions (for volatility-target sizing)
        ret = pd.Series(last).dropna().pct_change()
        self.dvol = {}
        self._ret = ret

    @staticmethod
    def max_age(n):
        """Calendar days a window of n sessions may span. Beyond that there is a hole in the history: the levels are
        not computed rather than computed on stale sessions (the Expert Advisor applies the same rule)."""
        return 2 * n + 40

    def daily_vol(self, n=14):
        """Standard deviation of the last n daily returns (n + 1 cash closes), known before the session; one value per
        cash session, NaN when those closes are missing or too old."""
        if n not in self.dvol:
            idx = np.flatnonzero(self.cash)
            s = self._ret.rolling(n, min_periods=n).std().shift(1).reindex(idx).to_numpy(copy=True)
            dn = self.dnum[idx]
            oldest = np.full(len(idx), -10 ** 9, dtype=np.int64)
            oldest[n + 1:] = dn[:-(n + 1)]
            s[dn - oldest > self.max_age(n + 1)] = np.nan
            out = np.full(len(self.O), np.nan)
            out[idx] = s
            self.dvol[n] = out
        return self.dvol[n]

    def tradable(self, vol_n=14):
        """Sessions with a clean open and a known daily volatility (the Expert Advisor trades only those)."""
        return self.ok & ~np.isnan(self.daily_vol(vol_n))

    def sigma(self, lookback=14, anchor="open"):
        """Average absolute move at each minute over the previous `lookback` valid sessions (all of them are required,
        and they must be recent). anchor="open": move from the session open; anchor="prev": move from the previous
        cash close, overnight gap included."""
        idx = np.flatnonzero(self.ok)
        ref = self.O if anchor == "open" else self.prev_close
        mv = pd.DataFrame(np.abs(self.C[idx] / ref[idx, None] - 1.0))
        s = mv.rolling(lookback, min_periods=lookback).mean().shift(1).to_numpy(copy=True)
        dn = self.dnum[idx]
        oldest = np.full(len(idx), -10 ** 9, dtype=np.int64)
        oldest[lookback:] = dn[:-lookback]
        s[dn - oldest > self.max_age(lookback)] = np.nan
        out = np.full(self.C.shape, np.nan)
        out[idx] = s
        return out

    def noise_bands(self, lookback=14, vm=1.0, gap=True, anchor="open"):
        """anchor="open" (version 1): zone around the open, widened to the previous close when gap is True, noise
        measured from the open. anchor="prev": zone centred on the previous cash close, noise measured from it too
        (the overnight gap is part of the day's move)."""
        sg = self.sigma(lookback, anchor)
        if anchor == "prev":
            hi = lo = self.prev_close
        else:
            hi = np.fmax(self.O, self.prev_close) if gap else self.O
            lo = np.fmin(self.O, self.prev_close) if gap else self.O
        UB = hi[:, None] * (1.0 + vm * sg)
        LB = lo[:, None] * (1.0 - vm * sg)
        return UB[self.day_of, self.k], LB[self.day_of, self.k]

    def range_bands(self, or_len=15, buf_k=0.0):
        """Classic opening range: high / low of the first or_len minutes, available once the range is complete."""
        nd = len(self.O)
        orh = np.nanmax(self.H[:, :or_len], axis=1) if or_len > 0 else self.O
        orl = np.nanmin(self.Lo[:, :or_len], axis=1) if or_len > 0 else self.O
        valid = np.sum(~np.isnan(self.H[:, :or_len]), axis=1) >= 0.6 * or_len
        orh = np.where(valid, orh, np.nan); orl = np.where(valid, orl, np.nan)
        buf = buf_k * (orh - orl)
        UB = np.full((nd, self.n), np.nan); LB = np.full((nd, self.n), np.nan)
        UB[:, or_len - 1:] = (orh + buf)[:, None]
        LB[:, or_len - 1:] = (orl - buf)[:, None]
        return UB[self.day_of, self.k], LB[self.day_of, self.k]


def run_dyn(sess, ub, lb, days_mask=None, stop_dist=None, **kw):
    """Simulates the band strategy; returns one row per trade. `ret` is the net return on the entry price."""
    data = sess.data
    kw.setdefault("open_min", data.open_min)
    P = make_dparams(**kw)
    v = sess.v
    flatcap = data.flatcap if days_mask is None else np.where(days_mask, data.flatcap, -1)
    sd = np.zeros(len(data.days)) if stop_dist is None else np.nan_to_num(np.asarray(stop_dist, dtype=np.float64))
    volv = data.vol[(data.mod >= data.open_min) & (data.mod < data.close_min)]
    res = _sim_dyn(v["i0"], v["i1"], v["mod"], v["o"], v["h"], v["l"], v["c"], v["so"], v["sh"], v["sl"], v["sc"],
                   np.ascontiguousarray(volv), np.ascontiguousarray(ub), np.ascontiguousarray(lb), flatcap, sd, P)
    t_day, t_dir, t_in, t_out, t_fin, t_fout, t_reason, t_mfe, t_mae, t_spr = res
    tr = pd.DataFrame({
        "date": data.days[t_day].astype("datetime64[ns]"), "dir": t_dir, "entry_min": v["mod"][t_in], "exit_min": v["mod"][t_out],
        "fill": t_fin, "exit": t_fout, "reason": t_reason, "mfe": t_mfe / t_fin, "mae": t_mae / t_fin, "spr": t_spr,
        "day_idx": t_day, "in_idx": t_in, "entry_ts": v["ts"][t_in], "exit_ts": v["ts"][t_out],
    })
    tr["ret"] = tr["dir"] * (tr["exit"] - tr["fill"]) / tr["fill"]
    return tr


# ---------------------------------------------------------------------------------------------------------------------
# measuring
# ---------------------------------------------------------------------------------------------------------------------
def daily_returns(tr, sess, sizing="vol", target=0.02, max_lev=4.0, vol_n=14, days_mask=None, col="ret"):
    """Daily strategy returns (one value per session of the period, zeros included).
    sizing 'vol': exposure = min(max_lev, target / daily volatility of the last vol_n sessions) (the paper's rule);
           'fix': exposure = max_lev."""
    data = sess.data
    nd = len(data.days)
    if sizing == "vol":
        lev = np.minimum(max_lev, target / sess.daily_vol(vol_n))
    else:
        lev = np.full(nd, float(max_lev))
    lev = np.nan_to_num(lev, nan=0.0)
    day_ret = np.zeros(nd)
    if len(tr):
        np.add.at(day_ret, tr["day_idx"].values, tr[col].values * lev[tr["day_idx"].values])
    m = sess.ok if days_mask is None else (sess.ok & days_mask)
    return pd.Series(day_ret[m], index=pd.DatetimeIndex(data.days[m].astype("datetime64[ns]")))


def perf(dr):
    """Performance of a series of daily returns (compounded)."""
    if len(dr) == 0:
        return dict(n=0)
    eq = (1.0 + dr).cumprod()
    yrs = max((dr.index[-1] - dr.index[0]).days / 365.25, 1e-9)
    peak = np.maximum.accumulate(np.r_[1.0, eq.values])
    dd = float(np.max(1.0 - np.r_[1.0, eq.values] / peak) * 100)
    sd = dr.std()
    mon = (1.0 + dr).groupby([dr.index.year, dr.index.month]).prod() - 1.0
    yr = (1.0 + dr).groupby(dr.index.year).prod() - 1.0
    return dict(days=len(dr), cagr=round(((eq.iloc[-1]) ** (1.0 / yrs) - 1.0) * 100, 2), sharpe=round(float(dr.mean() / sd * np.sqrt(252)), 2) if sd > 0 else 0.0,
                dd=round(dd, 1), months_pos=round(float((mon > 0).mean() * 100), 1), worst_month=round(float(mon.min() * 100), 1),
                med_month=round(float(mon.median() * 100), 2), years_pos=f"{int((yr > 0).sum())}/{len(yr)}",
                t_day=round(float(dr.mean() / sd * np.sqrt(len(dr))), 2) if sd > 0 else 0.0)


def trade_stats(tr, col="ret"):
    if len(tr) == 0:
        return dict(n=0)
    x = tr[col].values * 1e4
    gp = x[x > 0].sum(); gl = -x[x < 0].sum()
    return dict(n=len(x), win=round(float((x > 0).mean() * 100), 1), avg_bps=round(float(x.mean()), 2),
                pf=round(float(gp / gl), 3) if gl > 0 else 0.0, t=round(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), 2) if len(x) > 1 else 0.0)
