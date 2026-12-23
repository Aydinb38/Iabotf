#!/usr/bin/env python3
"""
dynref_ref.py -- INDEPENDENT reference implementation of the "OPR dynamique"
(noise-area breakout, Zarattini, Aziz & Barbon 2024) strategy.

Written from the textual specification only.  It does NOT import oprlib or
oprdyn and shares no code with them.  Plain Python with explicit loops
(clarity over speed); pandas is used only to read the parquet file and to hold
the resulting trade list.

History: dynref_v0_blind.py is the first version, written and run before the
engine was opened.  This file is the same simulation plus SWITCHES for the
points on which the specification is silent; the SPEC configuration (default)
reproduces the blind version bit for bit, the ENGINE_LIKE configuration was
written after reading the engine in order to attribute every mismatch.

Specification implemented (paper parameters)
--------------------------------------------
* Session 09:30-16:00 New York = minutes 570..959 of the local day.  US market
  holidays are removed; on early-close days (13:00) everything is flat at 12:55.
* O  = bid open of the 09:30 minute bar.  PC = last bid close of the previous
  cash session.
* sigma(t) = mean over the previous 14 valid sessions (today excluded) of
  |C_d(t)/O_d - 1|; a missing minute keeps the last available close of the day.
* UB(t) = max(O,PC)*(1+sigma(t));  LB(t) = min(O,PC)*(1-sigma(t)).
* A(t)  = running mean of (H+L+C)/3 over the minute bars of today's session up
  to and including bar t.
* Decision marks 10:00, 10:30, ..., 15:30.  A decision at mark M uses bar M-1
  and is executed at the OPEN of bar M (buy at bid open + spread at the open,
  sell at the bid open).
      flat  and c > UB and c > A -> long ;  flat and c < LB and c < A -> short
      long  and (c < UB or c < A) -> close at bid
      short and (c > LB or c > A) -> close at ask
  the exit is evaluated before the entry at the same mark.
* Every position is closed at the open of the 15:59 bar (12:55 on early closes).
* Trade return = direction * (exit - entry) / entry.
* Sizing: exposure_d = min(4, 0.02 / sigma_d), sigma_d = standard deviation of
  the last 14 daily close-to-close returns of the cash close, known before the
  session.  Daily return = exposure * sum of the trade returns of the day.

Points on which the specification is SILENT.  Each one is a switch of
RefConfig; the default is the most literal reading of the text.
  S1 first_bar_max      a session is valid when its first bar is at or before
                        this minute; O = open of that first bar.
                        570 = "the 09:30 bar must exist" (literal).
  S2 sigma_early_cutoff False = C_d(t) is the bar close whenever a bar exists
                        (literal); True = on early-close days of the window the
                        close is frozen after 12:59.
  S3 pc_from_valid_only False = PC is the close of the previous cash session
                        (weekday, not a holiday, at least one bar) (literal);
                        True = of the previous VALID session.
  S4 missing_band       bar M-1 missing: c and A are the last available ones in
                        both cases; "minute" = UB/LB of minute M-1 (literal:
                        sigma(t) is defined for every minute), "last_bar" =
                        UB/LB of the minute of the last existing bar.
  S5 flat_missing       flat bar missing: "next_in_cash_else_last" = open of the
                        next bar still inside the cash session, else the last
                        available close; "next_any_else_last" = open of the next
                        bar of the 09:30-16:00 window even after an early close.
  S6 sigma_min_sessions number of previous valid sessions needed (14 = literal).
  S7 size_from_valid_only  closes used by the sizing: cash sessions (literal)
                        or valid sessions only.
Two more readings are available to measure how much the handling of missing
bars matters (they are NOT part of ENGINE_LIKE: the engine agrees with the
default on both):
  A1 missing_exec       bar M missing: "skip" = no bar, no fill, the decision of
                        that mark is lost (default); "next" = the decision is
                        executed at the open of the next existing bar.
  A2 missing_decision   bar M-1 missing: "ffill" = decide on the last available
                        close (default); "skip" = no decision at that mark.
  A3 sigma_full_only    False = the sigma window is the previous 14 valid
                        sessions whatever their length (default, as specified);
                        True = early-close sessions and sessions whose feed stops
                        before 15:50 are left out of the windows of later days.
Fixed choices (same reading in every configuration):
  * PC and the sizing close of an early-close day = last bar before 13:00;
  * sample standard deviation (ddof = 1) in the sizing.
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field, replace
from zoneinfo import ZoneInfo

import pandas as pd

NY = ZoneInfo("America/New_York")
S0 = 570          # 09:30, first minute bar of the session
S1 = 959          # 15:59, last minute bar of the session
NMIN = S1 - S0 + 1
EARLY_LAST = 779  # 12:59, last minute bar of an early-close cash session


# --------------------------------------------------------------------------
# US market calendar, derived independently (NYSE rules)
# --------------------------------------------------------------------------
def easter_sunday(year: int) -> dt.date:
    """Anonymous Gregorian algorithm (Meeus/Jones/Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


def nth_weekday(year: int, month: int, weekday: int, n: int) -> dt.date:
    d = dt.date(year, month, 1)
    shift = (weekday - d.weekday()) % 7
    return d + dt.timedelta(days=shift + 7 * (n - 1))


def last_weekday(year: int, month: int, weekday: int) -> dt.date:
    d = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - weekday) % 7)


def us_market_holidays(year: int) -> dict:
    """Full-day closures of the US stock market (NYSE/Nasdaq) for one year."""
    out = {}

    def weekend_rule(d):          # Saturday -> Friday before, Sunday -> Monday after
        if d.weekday() == 5:
            return d - dt.timedelta(days=1)
        if d.weekday() == 6:
            return d + dt.timedelta(days=1)
        return d

    jan1 = dt.date(year, 1, 1)
    if jan1.weekday() != 5:       # a Saturday New Year's Day is not observed (NYSE rule 7.2)
        out[weekend_rule(jan1)] = "New Year's Day"
    out[nth_weekday(year, 1, 0, 3)] = "Martin Luther King Jr. Day"
    out[nth_weekday(year, 2, 0, 3)] = "Presidents' Day"
    out[easter_sunday(year) - dt.timedelta(days=2)] = "Good Friday"
    out[last_weekday(year, 5, 0)] = "Memorial Day"
    if year >= 2022:
        out[weekend_rule(dt.date(year, 6, 19))] = "Juneteenth"
    out[weekend_rule(dt.date(year, 7, 4))] = "Independence Day"
    out[nth_weekday(year, 9, 0, 1)] = "Labor Day"
    out[nth_weekday(year, 11, 3, 4)] = "Thanksgiving"
    out[weekend_rule(dt.date(year, 12, 25))] = "Christmas"
    unscheduled = {
        dt.date(2012, 10, 29): "Hurricane Sandy",
        dt.date(2012, 10, 30): "Hurricane Sandy",
        dt.date(2018, 12, 5): "National day of mourning (G.H.W. Bush)",
        dt.date(2025, 1, 9): "National day of mourning (J. Carter)",
    }
    for d, name in unscheduled.items():
        if d.year == year:
            out[d] = name
    return out


def us_early_closes(year: int) -> dict:
    """13:00 New York closes of the US stock market for one year."""
    out = {}
    hol = us_market_holidays(year)
    out[nth_weekday(year, 11, 3, 4) + dt.timedelta(days=1)] = "Day after Thanksgiving"
    d = dt.date(year, 12, 24)
    if d.weekday() < 5 and d not in hol:
        out[d] = "Christmas Eve"
    d = dt.date(year, 7, 3)
    if d.weekday() < 5 and d not in hol:
        out[d] = "Eve of Independence Day"
    return out


# --------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------
@dataclass
class DayBars:
    """Session bars (09:30..15:59 New York) of one local day; None = no bar."""
    date: dt.date
    o: list = field(default_factory=lambda: [None] * NMIN)
    h: list = field(default_factory=lambda: [None] * NMIN)
    l: list = field(default_factory=lambda: [None] * NMIN)
    c: list = field(default_factory=lambda: [None] * NMIN)
    so: list = field(default_factory=lambda: [None] * NMIN)   # ask-bid spread at the open
    sc: list = field(default_factory=lambda: [None] * NMIN)   # ask-bid spread at the close
    nbars: int = 0

    def has(self, minute: int) -> bool:
        return S0 <= minute <= S1 and self.c[minute - S0] is not None

    def next_bar(self, minute: int, limit: int):
        """first minute m with minute <= m <= limit that has a bar, else None"""
        m = max(minute, S0)
        while m <= min(limit, S1):
            if self.c[m - S0] is not None:
                return m
            m += 1
        return None

    def last_bar(self, limit: int):
        """last minute m <= limit that has a bar, else None"""
        m = min(limit, S1)
        while m >= S0:
            if self.c[m - S0] is not None:
                return m
            m -= 1
        return None


def ny_offsets(ts_list):
    """UTC offset (seconds) of New York for every timestamp, through zoneinfo.
    The offset only changes on a full UTC hour, so it is computed once per hour."""
    cache = {}
    out = []
    for t in ts_list:
        hour = t // 3600
        off = cache.get(hour)
        if off is None:
            off = int(dt.datetime.fromtimestamp(hour * 3600, NY).utcoffset().total_seconds())
            cache[hour] = off
        out.append(off)
    return out


def days_from_frame(df: pd.DataFrame, spread_scale=None) -> dict:
    """{date: DayBars} for the session minutes of a frame with the columns
    ts, o, h, l, c, so, sc.  spread_scale (optional) = {year: factor}."""
    ts = df["ts"].tolist()
    o = df["o"].tolist()
    h = df["h"].tolist()
    l = df["l"].tolist()
    c = df["c"].tolist()
    so = df["so"].tolist()
    sc = df["sc"].tolist()
    offs = ny_offsets(ts)
    epoch = dt.date(1970, 1, 1)
    days = {}
    cur_key = None
    cur = None
    for i in range(len(ts)):
        loc = ts[i] + offs[i]
        minute = (loc % 86400) // 60
        if minute < S0 or minute > S1:
            continue
        key = loc // 86400
        if key != cur_key:
            cur_key = key
            date = epoch + dt.timedelta(days=key)
            cur = days.get(date)
            if cur is None:
                cur = DayBars(date)
                days[date] = cur
        k = minute - S0
        if cur.c[k] is not None:
            raise ValueError(f"duplicate bar {cur.date} minute {minute}")
        f = 1.0 if spread_scale is None else spread_scale[cur.date.year]
        cur.o[k] = o[i]
        cur.h[k] = h[i]
        cur.l[k] = l[i]
        cur.c[k] = c[i]
        cur.so[k] = so[i] * f
        cur.sc[k] = sc[i] * f
        cur.nbars += 1
    return days


def load_days(path: str, spread_scale=None) -> dict:
    assert "idx_dv" in path, "the reference only reads the design/validation files"
    return days_from_frame(pd.read_parquet(path), spread_scale)


# --------------------------------------------------------------------------
# strategy
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class RefConfig:
    lookback: int = 14
    marks: tuple = tuple(range(600, 931, 30))     # 10:00 ... 15:30
    flat_normal: int = 959                        # 15:59
    flat_early: int = 775                         # 12:55
    size_target: float = 0.02
    size_max: float = 4.0
    # ---- switches for the points on which the specification is silent ----
    first_bar_max: int = 570                      # S1
    sigma_early_cutoff: bool = False              # S2
    pc_from_valid_only: bool = False              # S3
    missing_band: str = "minute"                  # S4: "minute" | "last_bar"
    flat_missing: str = "next_in_cash_else_last"  # S5: | "next_any_else_last"
    sigma_min_sessions: int = 14                  # S6
    size_from_valid_only: bool = False            # S7
    # ---- sensitivity only (the engine agrees with these defaults) ----
    missing_exec: str = "skip"                    # A1: "skip" | "next"
    missing_decision: str = "ffill"               # A2: "ffill" | "skip"
    sigma_full_only: bool = False                 # A3


SPEC = RefConfig()
# what tools/research/oprdyn.py does (established by reading it AFTER the blind version was run)
ENGINE_LIKE = RefConfig(first_bar_max=571, sigma_early_cutoff=True, pc_from_valid_only=True,
                        missing_band="last_bar", flat_missing="next_any_else_last",
                        sigma_min_sessions=10, size_from_valid_only=True)
SWITCHES = ("first_bar_max", "sigma_early_cutoff", "pc_from_valid_only", "missing_band",
            "flat_missing", "sigma_min_sessions", "size_from_valid_only")


def flip(cfg: RefConfig, names, to: RefConfig) -> RefConfig:
    """cfg with the switches `names` taken from `to`"""
    if isinstance(names, str):
        names = (names,)
    return replace(cfg, **{n: getattr(to, n) for n in names})


class Reference:
    def __init__(self, days: dict, cfg: RefConfig = SPEC, holidays=None, early=None):
        self.cfg = cfg
        self.days = days
        years = sorted({d.year for d in days})
        if holidays is None:
            holidays = {}
            for y in years:
                holidays.update(us_market_holidays(y))
        if early is None:
            early = {}
            for y in years:
                early.update(us_early_closes(y))
        self.holidays = holidays
        self.early = early
        # cash sessions: weekday, not a holiday, at least one bar between 09:30 and 15:59
        self.sessions = [d for d in sorted(days)
                         if d.weekday() < 5 and d not in holidays and days[d].nbars > 0]
        # valid sessions: the first bar is not later than first_bar_max
        self.valid = [d for d in self.sessions
                      if days[d].next_bar(S0, S1) <= cfg.first_bar_max]
        self.valid_set = set(self.valid)
        self._prepare()

    # ---- daily quantities ----
    def session_open(self, d: dt.date) -> float:
        day = self.days[d]
        return day.o[day.next_bar(S0, S1) - S0]

    def cash_close(self, d: dt.date) -> float:
        """last bid close of the cash session (before 13:00 on an early-close day)"""
        day = self.days[d]
        m = day.last_bar(EARLY_LAST if d in self.early else S1)
        if m is None:                       # early-close day whose first bar is after 13:00
            m = day.next_bar(S0, S1)
        return day.c[m - S0]

    def move_profile(self, d: dt.date) -> list:
        """|C_d(t)/O_d - 1| for t = 570..959; a missing minute keeps the last
        available close of the day; None before the first bar of the day."""
        day = self.days[d]
        O = self.session_open(d)
        freeze_after = EARLY_LAST if (self.cfg.sigma_early_cutoff and d in self.early) else S1
        out = []
        last = None
        for k in range(NMIN):
            if day.c[k] is not None and (S0 + k) <= freeze_after:
                last = day.c[k]
            out.append(None if last is None else abs(last / O - 1.0))
        return out

    def _prepare(self):
        cfg = self.cfg
        self.moves = {d: self.move_profile(d) for d in self.valid}
        # sigma(t) of day d = mean of the move profiles of the previous `lookback` valid sessions
        self.sigma = {}
        usable = []        # sessions that may enter the window of a later day
        for i, d in enumerate(self.valid):
            window = usable[-cfg.lookback:]
            if (not cfg.sigma_full_only) or (d not in self.early and self.days[d].last_bar(S1) >= 950):
                usable.append(d)
            if len(window) < cfg.sigma_min_sessions:
                continue
            prof = []
            for k in range(NMIN):
                s = 0.0
                n = 0
                for w in window:
                    x = self.moves[w][k]
                    if x is not None:
                        s += x
                        n += 1
                prof.append(s / n if n >= cfg.sigma_min_sessions else None)
            self.sigma[d] = prof
        # PC = last bid close of the previous cash session
        self.pc = {}
        self.pc_date = {}
        prev = None
        for d in self.sessions:
            if d in self.valid_set and prev is not None:
                self.pc[d] = self.cash_close(prev)
                self.pc_date[d] = prev
            if (d in self.valid_set) or not cfg.pc_from_valid_only:
                prev = d

    def bands(self, d: dt.date):
        """(UB, LB) lists over the 390 minutes of day d, or None when the day cannot be traded"""
        if d not in self.sigma or d not in self.pc:
            return None
        O = self.session_open(d)
        PC = self.pc[d]
        hi = max(O, PC)
        lo = min(O, PC)
        ub = [None if s is None else hi * (1.0 + s) for s in self.sigma[d]]
        lb = [None if s is None else lo * (1.0 - s) for s in self.sigma[d]]
        return ub, lb

    # ---- one day ----
    def simulate_day(self, d: dt.date, trace: list | None = None) -> list:
        cfg = self.cfg
        day = self.days[d]
        bands = self.bands(d)
        if bands is None:
            return []
        UB, LB = bands
        is_early = d in self.early
        flat = cfg.flat_early if is_early else cfg.flat_normal
        cash_last = EARLY_LAST if is_early else S1

        trades = []
        pos = 0            # +1 long, -1 short, 0 flat
        entry_px = None
        entry_min = None

        def close_position(minute, px, why):
            nonlocal pos, entry_px, entry_min
            trades.append({
                "date": d, "dir": pos, "entry_min": entry_min, "exit_min": minute,
                "entry": entry_px, "exit": px,
                "ret": pos * (px - entry_px) / entry_px, "why": why,
            })
            pos = 0
            entry_px = None
            entry_min = None

        sum_tp = 0.0       # running sum of (H+L+C)/3 over the existing bars of today
        n_tp = 0
        A = None           # anchored average as of the last existing bar
        last_c = None      # close of the last existing bar
        last_min = None    # minute of the last existing bar
        pending = None     # mark whose decision has not been executed yet

        for minute in range(S0, flat + 1):
            k = minute - S0
            exists = day.c[k] is not None

            # ---------- what happens at the OPEN of this minute ----------
            if minute == flat:
                if pos != 0:
                    limit = cash_last if cfg.flat_missing == "next_in_cash_else_last" else S1
                    m2 = day.next_bar(minute, limit)
                    if m2 is not None:          # open of the flat bar (or of the next existing one)
                        k2 = m2 - S0
                        px = day.o[k2] if pos > 0 else day.o[k2] + day.so[k2]
                        close_position(m2, px, "flat" if m2 == minute else "flat_next")
                    else:                       # no bar left: last available close
                        k2 = last_min - S0
                        px = day.c[k2] if pos > 0 else day.c[k2] + day.sc[k2]
                        close_position(last_min, px, "last_close")
                break

            if minute in cfg.marks:
                pending = minute            # a decision is due at this mark
            if pending is not None and not exists and cfg.missing_exec == "skip":
                if trace is not None and last_c is not None:
                    trace.append({"date": d, "mark": pending, "dec_bar": last_min, "skipped": "bar M missing",
                                  "pos_before": pos})
                pending = None              # bar M missing: no fill, the decision is lost
            if pending is not None and exists and last_c is not None and last_min != pending - 1 \
                    and cfg.missing_decision == "skip":
                pending = None              # bar M-1 missing and reading A2 = "skip"
            if pending is not None and exists and last_c is None:
                pending = None              # no bar yet today (cannot happen on a valid session)
            if pending is not None and exists:
                # decision bar = bar M-1; when it is missing, the last available bar
                kb = (last_min - S0) if cfg.missing_band == "last_bar" else (pending - 1 - S0)
                c = last_c
                ub = UB[kb]
                lb = LB[kb]
                bid = day.o[k]
                ask = day.o[k] + day.so[k]
                if trace is not None:
                    trace.append({"date": d, "mark": pending, "exec": minute, "dec_bar": last_min, "c": c, "ub": ub,
                                  "lb": lb, "A": A, "pos_before": pos, "bid": bid, "ask": ask})
                pending = None
                # exit first
                if pos > 0 and ((ub is not None and c < ub) or c < A):
                    close_position(minute, bid, "rule")
                elif pos < 0 and ((lb is not None and c > lb) or c > A):
                    close_position(minute, ask, "rule")
                # then entry
                if pos == 0 and ub is not None and lb is not None:
                    if c > ub and c > A:
                        pos, entry_px, entry_min = 1, ask, minute
                    elif c < lb and c < A:
                        pos, entry_px, entry_min = -1, bid, minute

            # ---------- then the bar itself is observed ----------
            if exists:
                sum_tp += (day.h[k] + day.l[k] + day.c[k]) / 3.0
                n_tp += 1
                A = sum_tp / n_tp
                last_c = day.c[k]
                last_min = minute
        assert pos == 0, f"position left open on {d}"
        return trades

    def run(self, start: dt.date, end: dt.date, trace: list | None = None) -> pd.DataFrame:
        """All trades of the valid sessions with start <= date <= end."""
        rows = []
        for d in self.valid:
            if start <= d <= end:
                rows.extend(self.simulate_day(d, trace))
        cols = ["date", "dir", "entry_min", "exit_min", "entry", "exit", "ret", "why"]
        return pd.DataFrame(rows, columns=cols)

    # ---- sizing ----
    def exposures(self) -> dict:
        """exposure_d = min(max, target / sample std of the last `lookback` daily
        close-to-close returns of the cash close), closes strictly before day d."""
        cfg = self.cfg
        src = self.valid if cfg.size_from_valid_only else self.sessions
        closes = [(d, self.cash_close(d)) for d in src]
        rets = []      # (date, return of that date versus the previous session)
        for i in range(1, len(closes)):
            rets.append((closes[i][0], closes[i][1] / closes[i - 1][1] - 1.0))
        out = {}
        for i in range(cfg.lookback, len(rets)):
            win = [r for _, r in rets[i - cfg.lookback:i]]      # returns of the 14 sessions before rets[i]
            mean = sum(win) / len(win)
            sd = math.sqrt(sum((r - mean) ** 2 for r in win) / (len(win) - 1))
            out[rets[i][0]] = min(cfg.size_max, cfg.size_target / sd) if sd > 0 else cfg.size_max
        return out

    def daily_returns(self, trades: pd.DataFrame, start: dt.date, end: dt.date) -> pd.DataFrame:
        """one row per valid session of the period (zeros included)"""
        expo = self.exposures()
        per_day = {}
        for row in trades.itertuples(index=False):
            per_day[row.date] = per_day.get(row.date, 0.0) + row.ret
        rows = []
        for d in self.valid:
            if start <= d <= end:
                raw = per_day.get(d, 0.0)
                e = expo.get(d, 0.0)
                rows.append({"date": d, "raw": raw, "expo": e, "ret": raw * e})
        return pd.DataFrame(rows)


def summarize(trades: pd.DataFrame) -> dict:
    n = len(trades)
    if n == 0:
        return {"n": 0, "mean_bp": float("nan"), "sum_ret": 0.0, "win": float("nan"), "per_year": {}}
    out = {"n": n, "mean_bp": 1e4 * trades["ret"].mean(), "sum_ret": trades["ret"].sum(),
           "win": float((trades["ret"] > 0).mean())}
    yr = trades.groupby(trades["date"].map(lambda x: x.year))["ret"].agg(["size", "sum"])
    out["per_year"] = {int(y): (int(r["size"]), float(r["sum"])) for y, r in yr.iterrows()}
    return out


def sharpe(daily: pd.DataFrame) -> float:
    r = daily["ret"]
    sd = r.std(ddof=1) if len(r) > 1 else 0.0
    return float(r.mean() / sd * math.sqrt(252)) if sd > 0 else float("nan")


if __name__ == "__main__":
    import sys
    import time
    path = sys.argv[1] if len(sys.argv) > 1 else "data/idx_dv/US100.parquet"
    t0 = time.time()
    days = load_days(path)
    print(f"loaded {len(days)} days with session bars in {time.time() - t0:.1f}s")
    for name, cfg in (("SPEC (literal reading)", SPEC), ("ENGINE_LIKE", ENGINE_LIKE)):
        ref = Reference(days, cfg)
        tr = ref.run(dt.date(2013, 1, 1), dt.date(2023, 12, 31))
        s = summarize(tr)
        print(f"{name}: cash sessions {len(ref.sessions)}, valid {len(ref.valid)}; trades {s['n']}  "
              f"mean {s['mean_bp']:.3f} bp  sum {s['sum_ret']:.5f}  win {s['win']:.3f}")
        for y, (n, sm) in s["per_year"].items():
            print(f"  {y}: n={n:4d} sum={sm:+.5f}")
    print(f"total {time.time() - t0:.1f}s")
