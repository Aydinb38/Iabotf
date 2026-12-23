"""Shared helpers of the look-ahead / leakage / timing audit of tools/research/oprdyn.py (file prefix dynbias_).

Only data/idx_dv is ever read (design + validation sample, ends 2023-12-29). The final holdout (data/idx, data/m1,
data/raw) is never opened by any dynbias_ script.

Two kinds of code live here on purpose:
  * thin wrappers that run THE ENGINE UNDER AUDIT exactly as its author does (engine(), pipeline());
  * independent re-implementations that do NOT use oprlib / oprdyn at all (ny_local(), IndepDays, nyse_calendar()),
    so that a comparison between both is a real check and not the engine compared with itself.
"""
import datetime as _dt
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "research"))
import oprlib as L   # noqa: E402
import oprdyn as Dn  # noqa: E402

IDX_DV = os.path.join(ROOT, "data", "idx_dv")
assert IDX_DV.replace("\\", "/").endswith("data/idx_dv"), IDX_DV      # hard rule: never the holdout directories
PAPER = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
MARKS = list(range(600, 931, 30))          # 10:00, 10:30, ..., 15:30 New York
PRICE = ("o", "h", "l", "c")
SPREAD = ("so", "sh", "sl", "sc")
COLS = ("ts",) + PRICE + SPREAD + ("vol",)
START, END = "2013-01-01", "2024-01-01"


def raw(symbol="US100"):
    """The research file exactly as stored (UTC epoch seconds, bid OHLC, spreads, volume)."""
    df = pd.read_parquet(os.path.join(IDX_DV, f"{symbol}.parquet"))
    assert pd.to_datetime(int(df.ts.iloc[-1]), unit="s") < pd.Timestamp("2024-01-01"), "holdout rows in idx_dv ?"
    return df


def raw_cols(symbol="US100"):
    df = raw(symbol)
    out = {"ts": df["ts"].values.astype(np.int64)}
    for k in PRICE + SPREAD + ("vol",):
        out[k] = np.ascontiguousarray(df[k].values, dtype=np.float64)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the engine under audit, called like its author calls it
# ---------------------------------------------------------------------------------------------------------------------
def engine(model="now", target_bps=0.50, symbol="US100", lookback=14, vm=1.0, **kw):
    d = L.load(symbol, idx_dir=IDX_DV)
    dn = d if model == "hist" else L.with_costs(d, model, target_bps=target_bps)
    S = Dn.Session(dn)
    ub, lb = S.noise_bands(lookback, vm)
    dm = dn.subset(START, END)
    p = dict(PAPER); p.update(kw)
    tr = Dn.run_dyn(S, ub, lb, days_mask=dm, **p)
    return dict(d=d, dn=dn, S=S, ub=ub, lb=lb, dm=dm, tr=tr)


def pipeline(cols, model="hist", target_bps=0.50, symbol="US100", lookback=14, vm=1.0, **kw):
    """Same code path as oprlib.load() + the author's calls, but on in-memory columns (used by the truncation tests).
    oprlib.load() is: Data(symbol, read_parquet(...), tz, open, close) followed by apply_calendar(data)."""
    df = {k: pd.Series(v, copy=False) for k, v in cols.items()}     # Data only reads df[k].values and '"vol" in df'
    tz, op, cl = L.SPEC[symbol]
    d = L.Data(symbol, df, tz, op, cl)
    L.apply_calendar(d)
    dn = d if model == "hist" else L.with_costs(d, model, target_bps=target_bps)
    S = Dn.Session(dn)
    ub, lb = S.noise_bands(lookback, vm)
    dm = dn.subset(START, END)
    p = dict(PAPER); p.update(kw)
    tr = Dn.run_dyn(S, ub, lb, days_mask=dm, **p)
    return dict(d=d, dn=dn, S=S, ub=ub, lb=lb, dm=dm, tr=tr)


def exposure(S, target=0.02, max_lev=4.0, n=14):
    """Exposure of each day exactly as oprdyn.daily_returns computes it."""
    return np.nan_to_num(np.minimum(max_lev, target / S.daily_vol(n)), nan=0.0)


# ---------------------------------------------------------------------------------------------------------------------
# independent time conversion (US daylight-saving rule coded by hand, no tz database)
# ---------------------------------------------------------------------------------------------------------------------
def _nth_sunday(year, month, n):
    first = _dt.date(year, month, 1)
    day = 1 + (6 - first.weekday()) % 7 + 7 * (n - 1)
    return _dt.datetime(year, month, day, tzinfo=_dt.timezone.utc)


def us_dst_bounds(year):
    """UTC instants where New York switches: second Sunday of March 02:00 EST (07:00 UTC) and first Sunday of
    November 02:00 EDT (06:00 UTC) - the rule in force since 2007."""
    a = _nth_sunday(year, 3, 2) + _dt.timedelta(hours=7)
    b = _nth_sunday(year, 11, 1) + _dt.timedelta(hours=6)
    return int(a.timestamp()), int(b.timestamp())


def ny_local(ts):
    """UTC epoch seconds -> (days since 1970-01-01 of the New York local date, minute of the local day)."""
    ts = np.asarray(ts, dtype=np.int64)
    off = np.full(ts.shape, -5 * 3600, dtype=np.int64)
    for y in range(2010, 2026):
        a, b = us_dst_bounds(y)
        off[(ts >= a) & (ts < b)] = -4 * 3600
    loc = ts + off
    return loc // 86400, (loc % 86400) // 60


def ny_to_utc(day_number, minute):
    """Inverse of ny_local for one (local day number, minute of day) - used to place a pivot in UTC."""
    guess = int(day_number) * 86400 + int(minute) * 60
    for off in (5 * 3600, 4 * 3600):
        ts = guess + off
        d, m = ny_local(np.array([ts]))
        if d[0] == day_number and m[0] == minute:
            return ts
    raise ValueError((day_number, minute))


def nyse_calendar(start="2012-01-01", end="2023-12-31"):
    """Independent NYSE calendar from the exchange_calendars package (XNYS): set of session dates and
    {date: close minute of the New York day} for the sessions that close before 16:00."""
    import exchange_calendars as xc
    cal = xc.get_calendar("XNYS", start=start, end=end)
    sch = cal.schedule.loc[start:end]
    sessions = set(np.array(sch.index.values, dtype="datetime64[D]"))
    close_ny = pd.DatetimeIndex(sch["close"]).tz_convert("America/New_York")
    open_ny = pd.DatetimeIndex(sch["open"]).tz_convert("America/New_York")
    cmin = close_ny.hour * 60 + close_ny.minute
    omin = open_ny.hour * 60 + open_ny.minute
    days = np.array(sch.index.values, dtype="datetime64[D]")
    early = {days[i]: int(cmin[i]) for i in range(len(days)) if cmin[i] != 960}
    late_open = {days[i]: int(omin[i]) for i in range(len(days)) if omin[i] != 570}
    return sessions, early, late_open


class IndepDays:
    """Independent per-day access to the raw file: no oprlib, hand-coded time conversion.
    self.day[k] = numpy datetime64[D] of local day k; rows(k) = slice of the raw arrays of that local day."""

    def __init__(self, cols):
        self.c = cols
        dn, mod = ny_local(cols["ts"])
        self.mod = mod
        self.daynum = dn
        ch = np.flatnonzero(dn[1:] != dn[:-1]) + 1
        self.i0 = np.r_[0, ch]; self.i1 = np.r_[ch, len(dn)]
        self.day = (dn[self.i0]).astype("datetime64[D]")
        self.pos = {d: k for k, d in enumerate(self.day)}

    def session(self, k, lo=570, hi=960):
        """(minutes, row indices) of the bars of local day k with lo <= minute < hi."""
        a, b = self.i0[k], self.i1[k]
        m = self.mod[a:b]
        sel = np.flatnonzero((m >= lo) & (m < hi)) + a
        return self.mod[sel], sel


def fmt_ts(ts):
    return pd.to_datetime(int(ts), unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M")
