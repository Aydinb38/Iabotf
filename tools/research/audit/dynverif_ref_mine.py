#!/usr/bin/env python3
"""
dynverif_ref_mine.py -- the VERIFIER's own implementation of the "OPR dynamique" specification (a third
implementation, used to cross-check both tools/research/oprdyn.py and the auditor's dynref_ref.py).

It is deliberately built differently from both of them:
  * New York local time comes from the explicit US daylight-saving rule (no time-zone database, no pandas tz);
  * the holiday / early-close calendar is typed in by hand, date by date (no rule, no Easter algorithm);
  * dense day x minute matrices; the simulation only visits the 12 decision marks of a day (no minute loop,
    no numba).
It imports neither oprlib, oprdyn nor any dynref_* module.  Reads data/idx_dv only.

Readings (class Opt).  The defaults are the literal reading of the specification:
  fb_max              last column allowed for the first bar of a valid session (0 = the 09:30 bar must exist)
  pc_valid_only       PC = close of the previous VALID session instead of the previous cash session
  sigma_freeze_early  early-close days of the sigma window are frozen at their 12:59 close
  band_last_bar       bar M-1 missing: band of the minute of the last existing bar instead of minute M-1
  flat_next_any       flat bar missing: next bar of the 09:30-16:00 window even after an early close
  sigma_min           number of previous valid sessions needed for sigma (14)
  size_valid_only     sizing volatility from the closes of valid sessions only
  exec_missing        bar M missing: "skip" (decision lost) or "next" (open of the next existing bar)
ENGINE = the seven deviations the auditor attributes to oprdyn.py.
"""
from __future__ import annotations

import calendar
import datetime as dt
import math
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

S0 = 570
N = 390
EARLY_FLAT_COL = 775 - S0        # 12:55
EARLY_LAST_COL = 779 - S0        # 12:59
MARK_COLS = tuple(range(600 - S0, 930 - S0 + 1, 30))     # 10:00 ... 15:30

# NYSE / Nasdaq full-day closures, typed in by hand (2012-2023)
HOLIDAYS = """
2012-01-02 2012-01-16 2012-02-20 2012-04-06 2012-05-28 2012-07-04 2012-09-03 2012-10-29 2012-10-30 2012-11-22 2012-12-25
2013-01-01 2013-01-21 2013-02-18 2013-03-29 2013-05-27 2013-07-04 2013-09-02 2013-11-28 2013-12-25
2014-01-01 2014-01-20 2014-02-17 2014-04-18 2014-05-26 2014-07-04 2014-09-01 2014-11-27 2014-12-25
2015-01-01 2015-01-19 2015-02-16 2015-04-03 2015-05-25 2015-07-03 2015-09-07 2015-11-26 2015-12-25
2016-01-01 2016-01-18 2016-02-15 2016-03-25 2016-05-30 2016-07-04 2016-09-05 2016-11-24 2016-12-26
2017-01-02 2017-01-16 2017-02-20 2017-04-14 2017-05-29 2017-07-04 2017-09-04 2017-11-23 2017-12-25
2018-01-01 2018-01-15 2018-02-19 2018-03-30 2018-05-28 2018-07-04 2018-09-03 2018-11-22 2018-12-05 2018-12-25
2019-01-01 2019-01-21 2019-02-18 2019-04-19 2019-05-27 2019-07-04 2019-09-02 2019-11-28 2019-12-25
2020-01-01 2020-01-20 2020-02-17 2020-04-10 2020-05-25 2020-07-03 2020-09-07 2020-11-26 2020-12-25
2021-01-01 2021-01-18 2021-02-15 2021-04-02 2021-05-31 2021-07-05 2021-09-06 2021-11-25 2021-12-24
2022-01-17 2022-02-21 2022-04-15 2022-05-30 2022-06-20 2022-07-04 2022-09-05 2022-11-24 2022-12-26
2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-11-23 2023-12-25
""".split()
# 13:00 closes, typed in by hand (2012-2023)
EARLY_CLOSES = """
2012-07-03 2012-11-23 2012-12-24
2013-07-03 2013-11-29 2013-12-24
2014-07-03 2014-11-28 2014-12-24
2015-11-27 2015-12-24
2016-11-25
2017-07-03 2017-11-24
2018-07-03 2018-11-23 2018-12-24
2019-07-03 2019-11-29 2019-12-24
2020-11-27 2020-12-24
2021-11-26
2022-11-25
2023-07-03 2023-11-24
""".split()
HOL_SET = {dt.date.fromisoformat(x) for x in HOLIDAYS}
EARLY_SET = {dt.date.fromisoformat(x) for x in EARLY_CLOSES}


def ny_local(ts):
    """UTC epoch seconds -> (local day number since 1970-01-01, local minute of the day) in New York.
    US rule since 2007: daylight time from the second Sunday of March 02:00 EST to the first Sunday of
    November 02:00 EDT."""
    ts = np.asarray(ts, dtype=np.int64)
    off = np.full(len(ts), -5 * 3600, dtype=np.int64)
    for y in range(2007, 2038):
        d = dt.date(y, 3, 1)
        start = d + dt.timedelta(days=(6 - d.weekday()) % 7 + 7)          # second Sunday of March
        d = dt.date(y, 11, 1)
        end = d + dt.timedelta(days=(6 - d.weekday()) % 7)                # first Sunday of November
        t0 = calendar.timegm((start.year, start.month, start.day, 7, 0, 0))    # 02:00 EST = 07:00 UTC
        t1 = calendar.timegm((end.year, end.month, end.day, 6, 0, 0))          # 02:00 EDT = 06:00 UTC
        off[(ts >= t0) & (ts < t1)] = -4 * 3600
    loc = ts + off
    return loc // 86400, (loc % 86400) // 60


class Bars:
    """dense session matrices (one row per local day that has at least one 09:30-15:59 bar)"""

    def __init__(self, df: pd.DataFrame):
        dayno, minute = ny_local(df["ts"].to_numpy())
        m = (minute >= S0) & (minute < S0 + N)
        self.sel = m
        dn = dayno[m]
        col = (minute[m] - S0).astype(np.int64)
        udays, row = np.unique(dn, return_inverse=True)
        self.row, self.col = row, col
        self.nd = len(udays)
        for k in ("o", "h", "l", "c", "so", "sc"):
            a = np.full((self.nd, N), np.nan)
            a[row, col] = df[k].to_numpy()[m]
            setattr(self, k, a)
        assert int((~np.isnan(self.c)).sum()) == int(m.sum()), "duplicate minute"
        self.dates = [dt.date(1970, 1, 1) + dt.timedelta(days=int(x)) for x in udays]
        self.year = np.array([d.year for d in self.dates])
        self.has = ~np.isnan(self.c)
        self.nb = self.has.sum(axis=1)
        self.first = self.has.argmax(axis=1)
        self.last = N - 1 - self.has[:, ::-1].argmax(axis=1)
        self.weekday = np.array([d.weekday() < 5 for d in self.dates])
        self.holiday = np.array([d in HOL_SET for d in self.dates])
        self.early = np.array([d in EARLY_SET for d in self.dates])
        self.cash = self.weekday & ~self.holiday & (self.nb > 0)

    def year_spread_median_bps(self):
        """median of sc/c (basis points) over the 09:30-15:59 bars of each calendar year"""
        out = {}
        for y in np.unique(self.year):
            r = self.year == y
            x = (self.sc[r] / self.c[r] * 1e4)[self.has[r]]
            out[int(y)] = float(np.median(x))
        return out

    def rescaled(self, target_bps: float):
        """copy whose spreads are multiplied year by year so that the median of sc/c is target_bps
        (years whose recorded median is below 0.05 bp get a flat spread of target_bps of the close)"""
        import copy
        out = copy.copy(self)
        med = self.year_spread_median_bps()
        so = self.so.copy()
        sc = self.sc.copy()
        fac = {}
        for y, mbp in med.items():
            r = self.year == y
            if mbp > 0.05:
                fac[y] = target_bps / mbp
                so[r] *= fac[y]
                sc[r] *= fac[y]
            else:
                fac[y] = 0.0
                so[r] = np.where(self.has[r], target_bps * 1e-4 * self.c[r], np.nan)
                sc[r] = np.where(self.has[r], target_bps * 1e-4 * self.c[r], np.nan)
        out.so, out.sc, out.factor = so, sc, fac
        return out


def rescaled_open(B: Bars, target_bps: float) -> Bars:
    """second cost model (the one the library on disk used on 2026-12-23 02:06 UTC): year by year the spreads are
    multiplied so that the median of so/o over the session bars that have a spread at the open is target_bps; bars
    without a spread at the open (and years without any) get a flat target_bps of the close"""
    import copy
    out = copy.copy(B)
    so = B.so.copy()
    sc = B.sc.copy()
    fac = {}
    for y in np.unique(B.year):
        r = B.year == y
        pos = B.has[r] & (B.so[r] > 0)
        med = float(np.median((B.so[r] / B.o[r] * 1e4)[pos])) if pos.any() else 0.0
        flat = np.where(B.has[r], target_bps * 1e-4 * B.c[r], np.nan)
        if med > 0.05:
            fac[int(y)] = target_bps / med
            so[r] = np.where(pos, B.so[r] * fac[int(y)], flat)
            sc[r] = np.where(pos, B.sc[r] * fac[int(y)], flat)
        else:
            fac[int(y)] = 0.0
            so[r] = flat
            sc[r] = flat
    out.so, out.sc, out.factor = so, sc, fac
    return out


def load(path: str = "data/idx_dv/US100.parquet") -> Bars:
    assert "idx_dv" in path and "/idx/" not in path, "design/validation files only"
    return Bars(pd.read_parquet(path))


@dataclass(frozen=True)
class Opt:
    fb_max: int = 0
    pc_valid_only: bool = False
    sigma_freeze_early: bool = False
    band_last_bar: bool = False
    flat_next_any: bool = False
    sigma_min: int = 14
    size_valid_only: bool = False
    exec_missing: str = "skip"
    dec_missing: str = "ffill"          # bar M-1 missing: "ffill" (decide on the last available close) or "skip"
    sigma_full_only: bool = False       # sensitivity: early closes and sessions ending before 15:50 never enter a window
    max_age: int = 0                    # > 0: a sigma window that spans more than this many calendar days is not used
    vol_max_age: int = 0                # > 0: same for the 15 closes of the sizing volatility (exposure 0 that day)
    lookback: int = 14
    target: float = 0.02
    max_lev: float = 4.0


LITERAL = Opt()
ENGINE = Opt(fb_max=1, pc_valid_only=True, sigma_freeze_early=True, band_last_bar=True, flat_next_any=True,
             sigma_min=10, size_valid_only=True)


class Strategy:
    def __init__(self, B: Bars, opt: Opt = LITERAL):
        self.B, self.opt = B, opt
        nd = B.nd
        self.valid = B.cash & (B.first <= opt.fb_max)
        rows = np.arange(nd)
        self.O = np.where(self.valid, B.o[rows, B.first], np.nan)
        # cash close of every cash session (last bar before 13:00 on an early close)
        close = np.full(nd, np.nan)
        for i in np.flatnonzero(B.cash):
            lim = EARLY_LAST_COL if B.early[i] else N - 1
            cols = np.flatnonzero(B.has[i, :lim + 1])
            close[i] = B.c[i, cols[-1]] if len(cols) else B.c[i, B.first[i]]
        self.close = close
        # previous close
        src = self.valid if opt.pc_valid_only else B.cash
        PC = np.full(nd, np.nan)
        pc_from = np.full(nd, -1)
        prev = -1
        for i in range(nd):
            if self.valid[i] and prev >= 0:
                PC[i] = close[prev]
                pc_from[i] = prev
            if src[i]:
                prev = i
        self.PC, self.pc_from = PC, pc_from
        # move profiles |C(t)/O - 1| with the last available close carried forward
        Cs = B.c.copy()
        if opt.sigma_freeze_early:
            Cs[B.early, EARLY_LAST_COL + 1:] = np.nan
        Cf = pd.DataFrame(Cs).ffill(axis=1).to_numpy()
        self.move = np.abs(Cf / self.O[:, None] - 1.0)
        vidx = np.flatnonzero(self.valid)
        self.vidx = vidx
        sig = np.full((nd, N), np.nan)
        mv = self.move[vidx]
        usable = []                                      # sessions (positions in vidx) allowed in later windows
        dnum = np.array([d.toordinal() for d in B.dates])
        for j in range(len(vidx)):
            win = usable[-opt.lookback:]
            if (not opt.sigma_full_only) or (not B.early[vidx[j]] and B.last[vidx[j]] >= 950 - S0):
                usable.append(j)
            if len(win) < opt.sigma_min:
                continue
            if opt.max_age > 0 and (len(win) < opt.lookback or dnum[vidx[j]] - dnum[vidx[win[0]]] > opt.max_age):
                continue
            w = mv[win]
            ok = ~np.isnan(w)
            cnt = ok.sum(axis=0)
            s = np.zeros(N)
            for r in range(len(w)):                      # plain sequential sum, oldest session first
                s = s + np.where(ok[r], w[r], 0.0)
            s = s / np.where(cnt > 0, cnt, 1)
            s[cnt < opt.sigma_min] = np.nan
            sig[vidx[j]] = s
        self.sigma = sig
        hi = np.fmax(self.O, PC)
        lo = np.fmin(self.O, PC)
        self.UB = hi[:, None] * (1.0 + sig)
        self.LB = lo[:, None] * (1.0 - sig)
        # anchored average and index of the last existing bar
        tp = np.where(B.has, (B.h + B.l + B.c) / 3.0, 0.0)
        cnt = np.cumsum(B.has, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            self.A = np.cumsum(tp, axis=1) / cnt
        self.lastbar = np.maximum.accumulate(np.where(B.has, np.arange(N)[None, :], -1), axis=1)
        # exposure of the volatility-target sizing
        src = self.valid if opt.size_valid_only else B.cash
        idx = np.flatnonzero(src)
        cl = close[idx]
        r = cl[1:] / cl[:-1] - 1.0                      # r[t] is the return of session idx[t + 1]
        expo = np.zeros(nd)
        for t in range(opt.lookback, len(r)):
            if opt.vol_max_age > 0 and dnum[idx[t + 1]] - dnum[idx[t - opt.lookback]] > opt.vol_max_age:
                continue                                 # the 15 closes idx[t-14] .. idx[t] are too old: no exposure
            sd = float(np.std(r[t - opt.lookback:t], ddof=1))
            expo[idx[t + 1]] = min(opt.max_lev, opt.target / sd) if sd > 0 else opt.max_lev
        self.expo = expo

    def tradable(self, i: int) -> bool:
        return bool(self.valid[i]) and not np.all(np.isnan(self.sigma[i])) and not math.isnan(self.PC[i])

    def sim_day(self, i: int, log: list | None = None) -> list:
        B, opt = self.B, self.opt
        if not self.valid[i]:
            return []
        if np.all(np.isnan(self.sigma[i])):
            return []
        early = bool(B.early[i])
        flatcol = EARLY_FLAT_COL if early else N - 1
        cashlast = EARLY_LAST_COL if early else N - 1
        ex = B.has[i]
        out = []
        pos = 0
        e_px = e_col = None

        def close_pos(col, px, why):
            nonlocal pos, e_px, e_col
            out.append(dict(date=B.dates[i], dir=pos, entry_min=S0 + e_col, exit_min=S0 + col, entry=e_px, exit=px,
                            ret=pos * (px - e_px) / e_px, why=why, day=i))
            pos = 0

        for mc in MARK_COLS:
            if mc >= flatcol:
                break
            xc = mc
            if not ex[mc]:
                if opt.exec_missing == "skip":
                    if log is not None:
                        log.append(dict(day=i, mark=S0 + mc, lost=True, pos=pos))
                    continue
                nxt = np.flatnonzero(ex[mc:flatcol])
                if len(nxt) == 0:
                    continue
                xc = mc + int(nxt[0])
            j = int(self.lastbar[i, xc - 1])
            if j < 0:
                continue
            if opt.dec_missing == "skip" and j != xc - 1:
                continue
            c = B.c[i, j]
            a = self.A[i, j]
            bc = j if opt.band_last_bar else mc - 1
            ub = self.UB[i, bc]
            lb = self.LB[i, bc]
            bid = B.o[i, xc]
            ask = bid + B.so[i, xc]
            if log is not None:
                log.append(dict(day=i, mark=S0 + mc, lost=False, pos=pos, dec_col=j, c=c, ub=ub, lb=lb, A=a))
            if pos == 1 and (c < ub or c < a):
                close_pos(xc, bid, "rule")
            elif pos == -1 and (c > lb or c > a):
                close_pos(xc, ask, "rule")
            if pos == 0 and not (math.isnan(ub) or math.isnan(lb)):
                if c > ub and c > a:
                    pos, e_px, e_col = 1, ask, xc
                elif c < lb and c < a:
                    pos, e_px, e_col = -1, bid, xc
        if pos != 0:
            lim = N - 1 if opt.flat_next_any else cashlast
            nxt = np.flatnonzero(ex[flatcol:lim + 1])
            if len(nxt):
                k = flatcol + int(nxt[0])
                close_pos(k, B.o[i, k] if pos == 1 else B.o[i, k] + B.so[i, k], "flat" if k == flatcol else "flat_next")
            else:
                k = int(self.lastbar[i, flatcol])
                close_pos(k, B.c[i, k] if pos == 1 else B.c[i, k] + B.sc[i, k], "last_close")
        return out

    def run(self, start=dt.date(2013, 1, 1), end=dt.date(2023, 12, 31), log: list | None = None) -> pd.DataFrame:
        rows = []
        for i in self.vidx:
            if start <= self.B.dates[i] <= end:
                rows.extend(self.sim_day(int(i), log))
        cols = ["date", "dir", "entry_min", "exit_min", "entry", "exit", "ret", "why", "day"]
        return pd.DataFrame(rows, columns=cols)

    def daily(self, trades: pd.DataFrame, start=dt.date(2013, 1, 1), end=dt.date(2023, 12, 31)) -> pd.DataFrame:
        raw = np.zeros(self.B.nd)
        if len(trades):
            np.add.at(raw, trades["day"].to_numpy(dtype=np.int64), trades["ret"].to_numpy())
        keep = [int(i) for i in self.vidx if start <= self.B.dates[i] <= end]
        return pd.DataFrame({"date": [self.B.dates[i] for i in keep], "raw": raw[keep], "expo": self.expo[keep],
                             "ret": raw[keep] * self.expo[keep]})


def sharpe(r) -> float:
    r = np.asarray(r, dtype=float)
    sd = r.std(ddof=1)
    return float(r.mean() / sd * math.sqrt(252)) if sd > 0 else float("nan")


def cagr_dd(daily: pd.DataFrame):
    """compounded annual growth (calendar time between the first and last day) and maximum drawdown, in %"""
    eq = np.cumprod(1.0 + daily["ret"].to_numpy())
    yrs = (daily["date"].iloc[-1] - daily["date"].iloc[0]).days / 365.25
    curve = np.r_[1.0, eq]
    dd = float(np.max(1.0 - curve / np.maximum.accumulate(curve)) * 100)
    return float((eq[-1] ** (1.0 / yrs) - 1.0) * 100), dd


def summary(trades: pd.DataFrame, a: int = 2013, b: int = 2023) -> dict:
    y = np.array([d.year for d in trades["date"]]) if len(trades) else np.array([])
    t = trades[(y >= a) & (y <= b)] if len(trades) else trades
    if len(t) == 0:
        return dict(n=0, mean_bp=float("nan"), sum=0.0)
    return dict(n=len(t), mean_bp=float(1e4 * t["ret"].mean()), sum=float(t["ret"].sum()))


def keyset(trades: pd.DataFrame) -> dict:
    """{date: [(dir, entry_min, exit_min, entry, exit), ...]}"""
    out = {}
    for r in trades.itertuples(index=False):
        out.setdefault(r.date, []).append((int(r.dir), int(r.entry_min), int(r.exit_min), float(r.entry), float(r.exit)))
    return out


def compare(a: dict, b: dict, tol: float = 1e-9):
    """(exact matches, days that differ) between two {date: trades} maps"""
    exact = 0
    bad = []
    for d in sorted(set(a) | set(b)):
        la, lb = a.get(d, []), b.get(d, [])
        same = len(la) == len(lb) and all(x[0] == y[0] and x[1] == y[1] and x[2] == y[2] and abs(x[3] - y[3]) <= tol
                                          and abs(x[4] - y[4]) <= tol for x, y in zip(la, lb))
        if same:
            exact += len(la)
        else:
            bad.append(d)
            used = [False] * len(lb)
            for x in la:
                for j, y in enumerate(lb):
                    if not used[j] and x[0] == y[0] and x[1] == y[1] and x[2] == y[2] and abs(x[3] - y[3]) <= tol \
                            and abs(x[4] - y[4]) <= tol:
                        used[j] = True
                        exact += 1
                        break
    return exact, bad


if __name__ == "__main__":
    import time
    t0 = time.time()
    B = load()
    print(f"days with session bars {B.nd}, cash sessions {int(B.cash.sum())}  [{time.time() - t0:.1f}s]")
    for name, opt in (("LITERAL", LITERAL), ("ENGINE", ENGINE)):
        S = Strategy(B, opt)
        tr = S.run()
        s = summary(tr)
        print(f"{name}: valid sessions {int(S.valid.sum())}, trades {s['n']}, mean {s['mean_bp']:+.4f} bp, sum {s['sum']:+.5f}")
    print(f"total {time.time() - t0:.1f}s")
