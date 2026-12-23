"""Verifier's INDEPENDENT re-implementation of the "OPR dynamique" (noise-area breakout) from the written specification.

It does not import oprlib, oprdyn or any dynstat_* file: prices are read straight from data/idx_dv/<SYM>.parquet with
pandas, the calendar, the bands, the anchored average, the fills, the sizing and every statistic are coded again here.
Only data/idx_dv is ever opened and the loader refuses a file that contains a bar dated 2024 or later.

Design (different from the engine on purpose): nothing walks the minute bars.  Every decision of a day only needs a
handful of bars (the bar of the mark and the last bar before it), so the simulation works on index maps built once and
on gathers from the flat arrays; a small state machine then walks the 12 marks of each day.
"""
import datetime as dt
import math
import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from dateutil.easter import easter  # noqa: E402
from numba import njit  # noqa: E402
from scipy import stats as sps  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DV_DIR = os.path.join(ROOT, "data", "idx_dv")
HOLDOUT_TS = 1704067200                       # 2024-01-01 00:00:00 UTC
OPEN, CLOSE = 570, 960                        # 09:30 .. 16:00 New York
PERIODS = {"DESIGN": ("2013-01-01", "2020-01-01"), "VALID": ("2020-01-01", "2024-01-01"), "ALL": ("2013-01-01", "2024-01-01")}
PPY = 252.0


# ---------------------------------------------------------------------------------------------------------------------
# NYSE calendar (own rules)
# ---------------------------------------------------------------------------------------------------------------------
def _nth(y, m, wd, n):
    f = dt.date(y, m, 1)
    return f + dt.timedelta(days=(wd - f.weekday()) % 7 + 7 * (n - 1))


def _last(y, m, wd):
    nxt = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
    return nxt - dt.timedelta(days=(nxt.weekday() - wd) % 7)


def _obs(d):
    return d - dt.timedelta(days=1) if d.weekday() == 5 else d + dt.timedelta(days=1) if d.weekday() == 6 else d


def nyse_closed(y):
    out = set()
    ny = dt.date(y, 1, 1)
    if ny.weekday() == 6:
        out.add(dt.date(y, 1, 2))
    elif ny.weekday() != 5:               # a Saturday New Year's Day is not observed on the Friday
        out.add(ny)
    out |= {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), easter(y) - dt.timedelta(days=2), _last(y, 5, 0), _obs(dt.date(y, 7, 4)),
            _nth(y, 9, 0, 1), _nth(y, 11, 3, 4), _obs(dt.date(y, 12, 25))}
    if y >= 2022:
        out.add(_obs(dt.date(y, 6, 19)))
    out |= {d for d in (dt.date(2012, 10, 29), dt.date(2012, 10, 30), dt.date(2018, 12, 5)) if d.year == y}
    return out


def nyse_early(y):
    out = {_nth(y, 11, 3, 4) + dt.timedelta(days=1)}
    if dt.date(y, 12, 24).weekday() <= 3:
        out.add(dt.date(y, 12, 24))
    if dt.date(y, 7, 4).weekday() in (1, 2, 3, 4):
        out.add(dt.date(y, 7, 3))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------------------------------------------------
class Raw:
    """All M1 bars of one symbol of data/idx_dv with the New York clock and the spread model."""

    def __init__(self, sym="US100", cost="now", target_bps=0.50):
        path = os.path.join(DV_DIR, f"{sym}.parquet")
        assert os.path.basename(os.path.dirname(path)) == "idx_dv"
        df = pd.read_parquet(path)
        ts = df["ts"].values.astype(np.int64)
        if ts.max() >= HOLDOUT_TS:
            raise RuntimeError("holdout bars in the file")
        assert (np.diff(ts) > 0).all()
        loc = pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York")
        self.ts = ts
        self.mod = (loc.hour.values * 60 + loc.minute.values).astype(np.int64)
        dayi = (loc.tz_localize(None).normalize().values.astype("datetime64[D]")).astype(np.int64)     # days since 1970
        self.days_i, self.dayid = np.unique(dayi, return_inverse=True)
        self.days = self.days_i.astype("datetime64[D]")
        self.o, self.h, self.l, self.c = (df[k].values.astype(np.float64) for k in "ohlc")
        so, sc = df["so"].values.astype(np.float64), df["sc"].values.astype(np.float64)
        year = self.days.astype("datetime64[Y]").astype(int)[self.dayid] + 1970
        self.year_bar = year
        ins = (self.mod >= OPEN) & (self.mod < CLOSE)
        med = pd.Series(sc[ins] / self.c[ins] * 1e4).groupby(year[ins]).median()     # median session spread per year, bp
        self.recorded_median_bp = med
        self.recorded_median_pts = pd.Series(sc[ins]).groupby(year[ins]).median()
        self.recorded_median_px = pd.Series(self.c[ins]).groupby(year[ins]).median()
        self.so_rec, self.sc_rec = so, sc
        if cost == "hist":
            self.so, self.sc = so, sc
        elif cost == "zero":
            self.so, self.sc = np.zeros(len(so)), np.zeros(len(sc))
        elif cost == "now":                # rescaled year by year so that the median session spread is target_bps
            ymed = pd.Series(year).map(med).values
            ok = ymed > 0.05
            f = np.where(ok, target_bps / np.where(ok, ymed, 1.0), 0.0)
            const = np.where(ok, 0.0, target_bps * 1e-4 * self.c)
            self.so, self.sc = so * f + const, sc * f + const
        else:
            raise ValueError(cost)
        # calendar: flat minute of each day (959, 775 on a 13:00 close, -1 = no cash session)
        nd = len(self.days)
        self.flat = np.full(nd, 959, dtype=np.int64)
        self.early = np.zeros(nd, bool)
        closed, early = set(), set()
        for y in range(int(str(self.days[0])[:4]), int(str(self.days[-1])[:4]) + 1):
            closed |= nyse_closed(y); early |= nyse_early(y)
        for i, d in enumerate(self.days):
            d = d.astype(object)
            if d.weekday() >= 5 or d in closed:
                self.flat[i] = -1
            elif d in early:
                self.flat[i] = 775; self.early[i] = True
        self.dates = pd.DatetimeIndex(self.days.astype("datetime64[ns]"))
        self.year = self.dates.year.values

    def period(self, name):
        a, b = PERIODS[name]
        return (self.days >= np.datetime64(a)) & (self.days < np.datetime64(b))


class View:
    """Bars of the minutes [lo, 960) of every day, flat, with a (day, minute) -> flat index table."""

    def __init__(self, raw, lo=OPEN, arrays=None):
        self.raw, self.lo = raw, lo
        m = (raw.mod >= lo) & (raw.mod < CLOSE)
        self.sel = m
        self.mod = raw.mod[m]; self.dayid = raw.dayid[m]
        src = arrays or {k: getattr(raw, k) for k in ("o", "h", "l", "c", "so", "sc")}
        for k in ("o", "h", "l", "c", "so", "sc"):
            setattr(self, k, src[k][m] if arrays is None else src[k])
        nd = len(raw.days); n = CLOSE - lo
        pos = np.full((nd, n), -1, dtype=np.int64)
        pos[self.dayid, self.mod - lo] = np.arange(len(self.mod))
        self.pos = pos
        self.lastpos = np.maximum.accumulate(pos, axis=1)                    # last existing bar at or before a column
        big = np.where(pos >= 0, pos, np.iinfo(np.int64).max)
        nxt = np.minimum.accumulate(big[:, ::-1], axis=1)[:, ::-1]
        self.nextpos = np.where(nxt == np.iinfo(np.int64).max, -1, nxt)      # first existing bar at or after a column
        self.n = n

    def with_arrays(self, **arr):
        """Same bar structure, other prices (synthetic histories)."""
        v = object.__new__(View)
        v.__dict__.update(self.__dict__)
        for k, a in arr.items():
            setattr(v, k, a)
        return v


def g(a, idx):
    """Gather with -1 -> NaN."""
    out = a[np.maximum(idx, 0)].astype(np.float64)
    return np.where(idx >= 0, out, np.nan)


class Prep:
    """Everything a run needs, for one anchor (session open), one mark grid and one view."""

    def __init__(self, view, anchor=OPEN, first=None, step=30, last_entry=CLOSE, real_valid=None):
        raw = view.raw; lo = view.lo
        assert anchor >= lo
        self.view, self.anchor = view, anchor
        first = anchor + 30 if first is None else first
        self.marks = np.arange(first, last_entry, step)
        nd = len(raw.days)
        a0 = anchor - lo
        i_first = view.nextpos[:, a0]                                        # first bar at or after the anchor
        first_min = np.where(i_first >= 0, view.mod[np.maximum(i_first, 0)], 10 ** 6)
        self.valid = (raw.flat > 0) & (first_min <= anchor + 1)              # a clean open on a trading day
        self.i_first = i_first
        cut = np.where(raw.early, 780, CLOSE) - lo                           # first column that no longer counts (13:00 on an early close)
        self.vi = np.flatnonzero(self.valid)
        # decision bars
        mk = self.marks - lo
        self.i_mark = view.pos[:, mk]                                        # the bar of the mark (fill at its open)
        ip = view.lastpos[:, mk - 1]                                         # the last bar before the mark
        self.i_prev = np.where(ip >= i_first[:, None], ip, -1)
        # sigma columns: close at minute mark-1, a missing minute keeps the last close, nothing after an early close
        col = np.minimum(mk[None, :] - 1, cut[:, None] - 1)
        isg = view.lastpos[np.arange(nd)[:, None], col]
        self.i_sig = np.where(isg >= i_first[:, None], isg, -1)
        # flat bar
        fl = np.where(raw.flat > 0, raw.flat, 959) - lo
        self.i_flat = view.nextpos[np.arange(nd), fl]
        self.i_last = view.lastpos[:, -1]
        self.nmark_ok = (self.marks[None, :] < raw.flat[:, None]) & (self.i_mark >= 0) & (self.i_prev >= 0)
        self.tradable = self.valid & (raw.flat > first) if real_valid is None else (self.valid & real_valid & (raw.flat > first))
        self.refresh()

    def rebind(self, view):
        """The same index maps on another price history with the same bar structure (synthetic data)."""
        p = object.__new__(Prep)
        p.__dict__.update(self.__dict__)
        p.view = view
        p.refresh()
        return p

    def refresh(self):
        """(Re)computes the price-dependent arrays from the view's current prices."""
        v = self.view
        self.O = g(v.o, self.i_first)
        nd = len(self.O)
        self.c_prev = g(v.c, self.i_prev)
        base = v.o[np.maximum(self.i_first, 0)]                              # per-day reference: keeps the running sums small (precision)
        dev = (v.h + v.l + v.c) / 3.0 - base[v.dayid]
        cs = np.r_[0.0, np.cumsum(dev)]
        num = cs[np.maximum(self.i_prev, 0) + 1] - cs[np.maximum(self.i_first, 0)][:, None]
        den = (self.i_prev - self.i_first[:, None] + 1).astype(np.float64)
        # anchored average (time-weighted mean of (H+L+C)/3 from the anchor bar) as of the bar before the mark
        self.avg_prev = np.where(self.i_prev >= 0, base[:, None] + num / np.where(den > 0, den, 1.0), np.nan)
        self.bid_mark = g(v.o, self.i_mark); self.spr_mark = g(v.so, self.i_mark)
        has_flat = self.i_flat >= 0
        self.bid_flat = np.where(has_flat, g(v.o, self.i_flat), g(v.c, self.i_last))
        self.spr_flat = np.where(has_flat, g(v.so, self.i_flat), g(v.sc, self.i_last))
        self.flat_is_data_end = ~has_flat
        self.mv = np.abs(g(v.c, self.i_sig) / self.O[:, None] - 1.0)          # |C_d(t) / O_d - 1| at the decision columns

    def cash_close(self):
        """Last bid close of the cash session (before 13:00 on an early-close day); NaN when the day is not a valid session."""
        v = self.view; raw = v.raw
        nd = len(raw.days)
        cut = np.where(raw.early, 780, CLOSE) - v.lo
        i_close = v.lastpos[np.arange(nd), cut - 1]
        i_close = np.where(i_close >= self.i_first, i_close, -1)
        return np.where(self.valid, g(v.c, i_close), np.nan)

    def prev_close(self):
        """Cash close of the previous valid session, for every day."""
        cl = self.cash_close()
        out = np.full(len(cl), np.nan)
        last = np.nan
        for d in range(len(cl)):
            out[d] = last
            if cl[d] == cl[d]:
                last = cl[d]
        return out

    def sigma(self, lookback=14):
        """Mean of the previous `lookback` valid sessions (today excluded), explicit sums (no pandas rolling)."""
        vi = self.vi
        x = self.mv[vi]
        ok = np.isfinite(x)
        cs = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(np.where(ok, x, 0.0), axis=0)])
        cn = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(ok, axis=0)])
        j = np.arange(len(vi))
        a = np.maximum(j - lookback, 0)
        s = cs[j] - cs[a]; n = cn[j] - cn[a]
        need = max(3, (lookback * 3) // 4)                                   # the engine accepts a partly filled window at the start of the file
        out = np.full(self.mv.shape, np.nan)
        out[vi] = np.where(n >= need, s / np.maximum(n, 1), np.nan)
        return out

    def bands(self, sig, vm=1.0, gap=True):
        pc = self.prev_close()
        hi = np.fmax(self.O, pc) if gap else self.O
        lo = np.fmin(self.O, pc) if gap else self.O
        return hi[:, None] * (1.0 + vm * sig), lo[:, None] * (1.0 - vm * sig)

    def exposure(self, target=0.02, cap=4.0, n=14):
        """min(cap, target / std of the last n close-to-close returns of the cash close), known before the session."""
        cl = self.cash_close()
        vi = self.vi
        c = cl[vi]
        r = c[1:] / c[:-1] - 1.0                                             # r[j] ends at valid session j+1
        lev = np.zeros(len(cl))
        sd = np.full(len(vi), np.nan)
        for j in range(n + 1, len(vi)):
            sd[j] = np.std(r[j - 1 - n:j - 1], ddof=1)                       # the n returns that end at session j-1
        lv = np.minimum(cap, target / sd)
        full = pd.Series(np.nan, index=np.arange(len(cl))); full.iloc[vi] = lv
        return np.nan_to_num(full.ffill().values, nan=0.0)


@njit(cache=True)
def _walk(tradable, flat, marks, ok_mark, c_prev, ub, lb, avg, bid, spr, bid_flat, spr_flat, peek_c, use_peek, direction, exit_rule):
    """State machine over the marks of every day.  Returns one row per trade:
    day, side, mark index of the entry, mark index of the exit (-1 = flat time), bid and spread at entry and exit."""
    nd, nk = ok_mark.shape
    cap = nd * (nk + 1)
    t_day = np.empty(cap, np.int64); t_dir = np.empty(cap, np.int64); t_kin = np.empty(cap, np.int64); t_kout = np.empty(cap, np.int64)
    t_bin = np.empty(cap, np.float64); t_sin = np.empty(cap, np.float64); t_bout = np.empty(cap, np.float64); t_sout = np.empty(cap, np.float64)
    nt = 0
    for d in range(nd):
        if not tradable[d]:
            continue
        pos = 0; kin = -1; bi = 0.0; si = 0.0
        for k in range(nk):
            if marks[k] >= flat[d]:
                break
            if not ok_mark[d, k]:
                continue
            c = peek_c[d, k] if use_peek else c_prev[d, k]
            u = ub[d, k]; lo = lb[d, k]; a = avg[d, k]
            out_l = (exit_rule == 3 and (c < u or c < a)) or (exit_rule == 1 and c < u) or (exit_rule == 2 and c < a)
            out_s = (exit_rule == 3 and (c > lo or c > a)) or (exit_rule == 1 and c > lo) or (exit_rule == 2 and c > a)
            if pos == 1 and out_l:
                t_day[nt] = d; t_dir[nt] = 1; t_kin[nt] = kin; t_kout[nt] = k; t_bin[nt] = bi; t_sin[nt] = si
                t_bout[nt] = bid[d, k]; t_sout[nt] = spr[d, k]; nt += 1; pos = 0
            elif pos == -1 and out_s:
                t_day[nt] = d; t_dir[nt] = -1; t_kin[nt] = kin; t_kout[nt] = k; t_bin[nt] = bi; t_sin[nt] = si
                t_bout[nt] = bid[d, k]; t_sout[nt] = spr[d, k]; nt += 1; pos = 0
            if pos == 0 and u == u and lo == lo:
                if c > u and c > a and direction >= 0:
                    pos = 1; kin = k; bi = bid[d, k]; si = spr[d, k]
                elif c < lo and c < a and direction <= 0:
                    pos = -1; kin = k; bi = bid[d, k]; si = spr[d, k]
        if pos != 0:
            t_day[nt] = d; t_dir[nt] = pos; t_kin[nt] = kin; t_kout[nt] = -1; t_bin[nt] = bi; t_sin[nt] = si
            t_bout[nt] = bid_flat[d]; t_sout[nt] = spr_flat[d]; nt += 1
    return t_day[:nt], t_dir[:nt], t_kin[:nt], t_kout[:nt], t_bin[:nt], t_sin[:nt], t_bout[:nt], t_sout[:nt]


def run(prep, ub, lb, days_mask, spread_mult=1.0, peek=False, direction=0, exit_rule=3):
    """Trades of the band strategy.  ret = side x (exit - entry) / entry with buys at bid + spread and sells at the bid.
    peek=True is a DELIBERATE look-ahead (the decision reads the close of the mark's own bar, the order is still filled
    at that bar's open): it only exists to measure the power of the no-look-ahead tests.
    exit_rule: 3 = back inside the band OR through the anchored average (paper), 1 = band only, 2 = average only,
    0 = hold to the flat time."""
    p = prep
    if peek:
        peek_c = g(p.view.c, p.i_mark)
    else:
        peek_c = p.c_prev
    td, tdir, kin, kout, b_in, s_in, b_out, s_out = _walk(p.tradable & days_mask, p.view.raw.flat, p.marks, p.nmark_ok, p.c_prev, ub, lb, p.avg_prev,
                                                         p.bid_mark, p.spr_mark * spread_mult, p.bid_flat, p.spr_flat * spread_mult, peek_c, peek, direction, exit_rule)
    ask_in = b_in + s_in; ask_out = b_out + s_out
    ret_long = (b_out - ask_in) / ask_in
    ret_short = (b_in - ask_out) / b_in
    tr = pd.DataFrame({"day": td, "dir": tdir, "kin": kin, "kout": kout, "bid_in": b_in, "spr_in": s_in, "bid_out": b_out, "spr_out": s_out,
                       "ret_long": ret_long, "ret_short": ret_short})
    tr["ret"] = np.where(tdir == 1, ret_long, ret_short)
    tr["date"] = p.view.raw.dates[td]
    tr["entry_min"] = p.marks[kin]
    tr["exit_min"] = np.where(kout >= 0, p.marks[np.maximum(kout, 0)], p.view.raw.flat[td])
    return tr


def day_sums(tr, nd, col="ret"):
    s = np.bincount(tr["day"].values, weights=tr[col].values, minlength=nd)
    n = np.bincount(tr["day"].values, minlength=nd).astype(float)
    return s, n


# ---------------------------------------------------------------------------------------------------------------------
# statistics (own code)
# ---------------------------------------------------------------------------------------------------------------------
def sharpe(x):
    x = np.asarray(x, float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd * math.sqrt(PPY)) if sd > 0 else 0.0


def cagr(x, years):
    return float(np.prod(1.0 + np.asarray(x, float)) ** (1.0 / years) - 1.0)


def maxdd(x):
    eq = np.r_[1.0, np.cumprod(1.0 + np.asarray(x, float))]
    return float(np.max(1.0 - eq / np.maximum.accumulate(eq)))


@njit(cache=True)
def sb_indices(n, mean_block, n_boot, size, seed):
    """Stationary bootstrap (Politis & Romano): written as the textbook loop, one index at a time."""
    np.random.seed(seed)
    p = 1.0 / mean_block
    out = np.empty((n_boot, size), np.int64)
    for b in range(n_boot):
        i = np.random.randint(0, n)
        for t in range(size):
            if t > 0:
                if np.random.random() < p:
                    i = np.random.randint(0, n)
                else:
                    i += 1
                    if i == n:
                        i = 0
            out[b, t] = i
    return out


def psr(sr, n, skew, kurt, sr_star=0.0):
    """Probabilistic Sharpe ratio (Bailey & Lopez de Prado 2012); sr per observation, kurt = non-excess kurtosis."""
    return float(sps.norm.cdf((sr - sr_star) * math.sqrt(n - 1.0) / math.sqrt(1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr)))


def expected_max_sr(n_trials, var_sr):
    """Expected maximum of n_trials Sharpe ratios of variance var_sr (Bailey & Lopez de Prado 2014, eq. for SR0)."""
    if n_trials <= 1:
        return 0.0
    em = 0.5772156649015329
    return math.sqrt(var_sr) * ((1 - em) * sps.norm.ppf(1 - 1.0 / n_trials) + em * sps.norm.ppf(1 - 1.0 / (n_trials * math.e)))


def pct_of(value, null):
    null = np.asarray(null, float)
    return float(((null < value).sum() + 0.5 * (null == value).sum()) / len(null) * 100)
