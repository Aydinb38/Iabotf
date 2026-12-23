#!/usr/bin/env python3
"""
dynref_v0_blind.py -- FROZEN COPY of the first version of the reference, exactly
as it was written and run BEFORE tools/research/oprdyn.py and oprlib.py were
opened (only the specification and the raw parquet file had been read).  It is
kept as evidence of independence: dynref_ref.py in its SPEC configuration must
reproduce the trades of this file bit for bit (checked by dynref_compare.py).

INDEPENDENT reference implementation of the "OPR dynamique"
(noise-area breakout, Zarattini, Aziz & Barbon 2024) strategy.

Written from the textual specification only.  It does NOT import oprlib or
oprdyn and shares no code with them.  Plain Python with explicit loops
(clarity over speed); pandas is used only to read the parquet file and to hold
the resulting trade list.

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

Points on which the specification is SILENT (the reference takes the most
literal reading by default; every one of them is a switch of RefConfig so the
differential test can measure its effect):
  D1  valid session          = weekday, not a US market holiday, 09:30 bar present
  D2  bar M-1 missing        -> c and A are the last available ones of the day
                               (same rule as the one the spec gives for C_d(t))
  D3  bar M missing          -> no bar, no fill: the decision is skipped ("skip");
                               alternative "next" = open of the next existing bar
  D4  flat bar missing       -> open of the next bar still inside the cash session,
                               else last available close (bid; + spread for a short)
  D5  PC after an early close = close of the last bar before 13:00 (cash session)
  D6  std of the sizing      = sample standard deviation (ddof = 1)
"""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field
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

    def add(d, name):
        out[d] = name

    # fixed-date holidays: Saturday -> Friday before, Sunday -> Monday after,
    # EXCEPT New Year's Day on a Saturday (not observed, NYSE rule 7.2)
    jan1 = dt.date(year, 1, 1)
    if jan1.weekday() == 6:
        add(jan1 + dt.timedelta(days=1), "New Year (observed)")
    elif jan1.weekday() < 5:
        add(jan1, "New Year")
    add(nth_weekday(year, 1, 0, 3), "Martin Luther King")
    add(nth_weekday(year, 2, 0, 3), "Presidents Day")
    add(easter_sunday(year) - dt.timedelta(days=2), "Good Friday")
    add(last_weekday(year, 5, 0), "Memorial Day")
    if year >= 2022:
        j = dt.date(year, 6, 19)
        if j.weekday() == 5:
            j -= dt.timedelta(days=1)
        elif j.weekday() == 6:
            j += dt.timedelta(days=1)
        add(j, "Juneteenth")
    j4 = dt.date(year, 7, 4)
    if j4.weekday() == 5:
        j4 -= dt.timedelta(days=1)
    elif j4.weekday() == 6:
        j4 += dt.timedelta(days=1)
    add(j4, "Independence Day")
    add(nth_weekday(year, 9, 0, 1), "Labor Day")
    add(nth_weekday(year, 11, 3, 4), "Thanksgiving")
    x = dt.date(year, 12, 25)
    if x.weekday() == 5:
        x -= dt.timedelta(days=1)
    elif x.weekday() == 6:
        x += dt.timedelta(days=1)
    add(x, "Christmas")
    # unscheduled closures inside the data range
    special = {
        dt.date(2012, 10, 29): "Hurricane Sandy",
        dt.date(2012, 10, 30): "Hurricane Sandy",
        dt.date(2018, 12, 5): "Day of mourning G.H.W. Bush",
    }
    for d, name in special.items():
        if d.year == year:
            add(d, name)
    return out


def us_early_closes(year: int) -> dict:
    """13:00 New York closes of the US stock market for one year."""
    out = {}
    hol = us_market_holidays(year)
    # day after Thanksgiving
    out[nth_weekday(year, 11, 3, 4) + dt.timedelta(days=1)] = "Day after Thanksgiving"
    # Christmas Eve when it is a trading day
    d = dt.date(year, 12, 24)
    if d.weekday() < 5 and d not in hol:
        out[d] = "Christmas Eve"
    # 3 July when it is a trading day and 4 July is a weekday holiday
    d = dt.date(year, 7, 3)
    if d.weekday() < 5 and d not in hol and dt.date(year, 7, 4).weekday() < 5:
        out[d] = "Day before Independence Day"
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
    so: list = field(default_factory=lambda: [None] * NMIN)   # spread at the open
    sc: list = field(default_factory=lambda: [None] * NMIN)   # spread at the close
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
    The offset can only change on the hour, so it is computed once per hour."""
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


def load_days(path: str, spread_scale=None) -> dict:
    """Read the raw parquet file and return {date: DayBars} for the session
    minutes.  spread_scale (optional) = {year: factor} multiplies the spreads."""
    df = pd.read_parquet(path)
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


# --------------------------------------------------------------------------
# strategy
# --------------------------------------------------------------------------
@dataclass
class RefConfig:
    lookback: int = 14
    marks: tuple = tuple(range(600, 931, 30))     # 10:00 ... 15:30
    flat_normal: int = 959                        # 15:59
    flat_early: int = 775                         # 12:55
    # ---- switches for the points on which the specification is silent ----
    valid_rule: str = "open_bar"      # D1: "open_bar" | "any_bar" (see is_valid)
    valid_min_bars: int = 0           # D1: extra condition nbars >= valid_min_bars
    first_bar_fallback: bool = False  # D1: O = open of the first bar of the session when 09:30 is missing
    missing_decision: str = "ffill"   # D2: "ffill" | "skip"
    missing_exec: str = "skip"        # D3: "skip" | "next"
    flat_missing: str = "next_else_last"   # D4: "next_else_last" | "last_close" | "none"
    pc_early_cutoff: bool = True      # D5: PC after an early close = last bar <= 12:59
    pc_from_valid_only: bool = False  # PC taken from the previous VALID session only
    sigma_early_cutoff: bool = False  # freeze C_d(t) after 12:59 on early-close days of the window
    early_close_days: bool = True     # apply the early-close calendar at all
    trade_early_close_days: bool = True
    size_target: float = 0.02
    size_max: float = 4.0
    size_ddof: int = 1                # D6


class Reference:
    def __init__(self, days: dict, cfg: RefConfig | None = None, holidays=None, early=None):
        self.cfg = cfg or RefConfig()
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
        self.early = early if self.cfg.early_close_days else {}
        # cash sessions = weekday, not a holiday, at least one session bar
        self.sessions = [d for d in sorted(days)
                         if d.weekday() < 5 and d not in self.holidays and days[d].nbars > 0]
        self.valid = [d for d in self.sessions if self.is_valid(d)]
        self._prepare()

    # ---- D1 ----
    def is_valid(self, d: dt.date) -> bool:
        day = self.days[d]
        cfg = self.cfg
        if day.nbars < max(1, cfg.valid_min_bars):
            return False
        if cfg.valid_rule == "open_bar":
            return day.has(S0) or cfg.first_bar_fallback
        if cfg.valid_rule == "any_bar":
            return True
        raise ValueError(cfg.valid_rule)

    def session_open(self, d: dt.date) -> float:
        day = self.days[d]
        if day.has(S0):
            return day.o[0]
        return day.o[day.next_bar(S0, S1) - S0]      # only with first_bar_fallback / any_bar

    def cash_last_minute(self, d: dt.date) -> int:
        return EARLY_LAST if (d in self.early and self.cfg.pc_early_cutoff) else S1

    def cash_close(self, d: dt.date) -> float:
        day = self.days[d]
        m = day.last_bar(self.cash_last_minute(d))
        if m is None:
            m = day.next_bar(S0, S1)
        return day.c[m - S0]

    def move_profile(self, d: dt.date) -> list:
        """|C_d(t)/O_d - 1| for t = 570..959, missing minutes keep the last close."""
        day = self.days[d]
        O = self.session_open(d)
        freeze_after = EARLY_LAST if (self.cfg.sigma_early_cutoff and d in self.early) else S1
        out = []
        last = None
        for k in range(NMIN):
            if day.c[k] is not None and (S0 + k) <= freeze_after:
                last = day.c[k]
            if last is None:
                out.append(0.0 if not day.has(S0) else float("nan"))
            else:
                out.append(abs(last / O - 1.0))
        return out

    def _prepare(self):
        cfg = self.cfg
        self.moves = {d: self.move_profile(d) for d in self.valid}
        # sigma profile of day d = mean of the profiles of the previous `lookback` valid sessions
        self.sigma = {}
        for i, d in enumerate(self.valid):
            if i < cfg.lookback:
                continue
            window = self.valid[i - cfg.lookback:i]
            prof = []
            for k in range(NMIN):
                s = 0.0
                for w in window:
                    s += self.moves[w][k]
                prof.append(s / cfg.lookback)
            self.sigma[d] = prof
        # PC = last bid close of the previous cash session
        self.pc = {}
        self.pc_date = {}
        prev = None
        vset = set(self.valid)
        for d in self.sessions:
            if d in vset and prev is not None:
                self.pc[d] = self.cash_close(prev)
                self.pc_date[d] = prev
            if (d in vset) or not cfg.pc_from_valid_only:
                prev = d

    # ---- one day ----
    def simulate_day(self, d: dt.date, trace: list | None = None) -> list:
        cfg = self.cfg
        day = self.days[d]
        if d not in self.sigma or d not in self.pc:
            return []
        is_early = d in self.early
        if is_early and not cfg.trade_early_close_days:
            return []
        flat = cfg.flat_early if is_early else cfg.flat_normal
        cash_last = EARLY_LAST if is_early else S1
        sig = self.sigma[d]
        O = self.session_open(d)
        PC = self.pc[d]
        hi = max(O, PC)
        lo = min(O, PC)

        trades = []
        pos = 0            # +1 long, -1 short, 0 flat
        entry_px = None
        entry_min = None

        def close_position(minute, px):
            nonlocal pos, entry_px, entry_min
            trades.append({
                "date": d, "dir": pos, "entry_min": entry_min, "exit_min": minute,
                "entry": entry_px, "exit": px,
                "ret": pos * (px - entry_px) / entry_px,
            })
            pos = 0
            entry_px = None
            entry_min = None

        sum_tp = 0.0       # running sum of (H+L+C)/3 over the existing bars of today
        n_tp = 0
        A = None           # anchored average as of the last existing bar
        last_c = None      # close of the last existing bar
        last_bar_min = None

        for minute in range(S0, flat + 1):
            k = minute - S0
            exists = day.c[k] is not None

            # ---------- what happens at the OPEN of this minute ----------
            if minute == flat:
                if pos != 0:
                    if exists:
                        px = day.o[k] if pos > 0 else day.o[k] + day.so[k]
                        close_position(minute, px)
                    elif cfg.flat_missing != "none":
                        m2 = None
                        if cfg.flat_missing == "next_else_last":
                            m2 = day.next_bar(minute, cash_last)
                        if m2 is not None:
                            k2 = m2 - S0
                            px = day.o[k2] if pos > 0 else day.o[k2] + day.so[k2]
                            close_position(m2, px)
                        else:
                            m2 = day.last_bar(minute)
                            k2 = m2 - S0
                            px = day.c[k2] if pos > 0 else day.c[k2] + day.sc[k2]
                            close_position(m2, px)
                break

            if minute in cfg.marks:
                prev_exists = day.c[k - 1] is not None
                usable = last_c is not None and (prev_exists or cfg.missing_decision == "ffill")
                if usable:
                    c = last_c
                    ub = hi * (1.0 + sig[k - 1])
                    lb = lo * (1.0 - sig[k - 1])
                    # execution bar
                    if exists:
                        mx = minute
                    elif cfg.missing_exec == "next":
                        mx = day.next_bar(minute, flat - 1)
                    else:
                        mx = None
                    if trace is not None:
                        trace.append({"date": d, "mark": minute, "c": c, "ub": ub, "lb": lb, "A": A,
                                      "pos_before": pos, "exec_min": mx, "prev_exists": prev_exists,
                                      "last_bar_min": last_bar_min})
                    if mx is not None:
                        kx = mx - S0
                        bid = day.o[kx]
                        ask = day.o[kx] + day.so[kx]
                        # exit first
                        if pos > 0 and (c < ub or c < A):
                            close_position(mx, bid)
                        elif pos < 0 and (c > lb or c > A):
                            close_position(mx, ask)
                        # then entry
                        if pos == 0:
                            if c > ub and c > A:
                                pos, entry_px, entry_min = 1, ask, mx
                            elif c < lb and c < A:
                                pos, entry_px, entry_min = -1, bid, mx

            # ---------- then the bar itself is observed ----------
            if exists:
                sum_tp += (day.h[k] + day.l[k] + day.c[k]) / 3.0
                n_tp += 1
                A = sum_tp / n_tp
                last_c = day.c[k]
                last_bar_min = minute
        if pos != 0 and cfg.flat_missing != "none":
            raise RuntimeError(f"position left open on {d}")
        return trades

    def run(self, start: dt.date, end: dt.date, trace: list | None = None) -> pd.DataFrame:
        """All trades of the valid sessions with start <= date <= end."""
        rows = []
        for d in self.valid:
            if start <= d <= end:
                rows.extend(self.simulate_day(d, trace))
        cols = ["date", "dir", "entry_min", "exit_min", "entry", "exit", "ret"]
        return pd.DataFrame(rows, columns=cols)

    # ---- sizing ----
    def exposures(self) -> dict:
        """exposure_d = min(max, target / std(last 14 close-to-close returns of the
        cash close)), using closes strictly before day d.  Days = cash sessions."""
        cfg = self.cfg
        closes = [(d, self.cash_close(d)) for d in self.sessions]
        rets = []      # (date, return of that date vs the previous session)
        for i in range(1, len(closes)):
            rets.append((closes[i][0], closes[i][1] / closes[i - 1][1] - 1.0))
        out = {}
        for i in range(len(rets)):
            # day rets[i][0]: returns known before its session = rets[i-n .. i-1]
            if i < cfg.lookback:
                continue
            win = [r for _, r in rets[i - cfg.lookback:i]]
            mean = sum(win) / len(win)
            var = sum((r - mean) ** 2 for r in win) / (len(win) - cfg.size_ddof)
            sd = math.sqrt(var)
            out[rets[i][0]] = min(cfg.size_max, cfg.size_target / sd) if sd > 0 else cfg.size_max
        return out

    def daily_returns(self, trades: pd.DataFrame, start: dt.date, end: dt.date) -> pd.DataFrame:
        expo = self.exposures()
        per_day = {}
        for row in trades.itertuples(index=False):
            per_day[row.date] = per_day.get(row.date, 0.0) + row.ret
        rows = []
        for d in self.sessions:
            if start <= d <= end:
                raw = per_day.get(d, 0.0)
                e = expo.get(d)
                rows.append({"date": d, "raw": raw, "expo": e,
                             "ret": raw * e if e is not None else float("nan")})
        return pd.DataFrame(rows)


def summarize(trades: pd.DataFrame) -> dict:
    n = len(trades)
    if n == 0:
        return {"n": 0}
    out = {"n": n, "mean_bp": 1e4 * trades["ret"].mean(), "sum_ret": trades["ret"].sum(),
           "win": float((trades["ret"] > 0).mean())}
    yr = trades.groupby(trades["date"].map(lambda x: x.year))["ret"].agg(["size", "sum"])
    out["per_year"] = {int(y): (int(r["size"]), float(r["sum"])) for y, r in yr.iterrows()}
    return out


if __name__ == "__main__":
    import sys
    import time
    path = sys.argv[1] if len(sys.argv) > 1 else "data/idx_dv/US100.parquet"
    assert "idx_dv" in path, "the reference must only read the design/validation files"
    t0 = time.time()
    days = load_days(path)
    print(f"loaded {len(days)} days with session bars in {time.time() - t0:.1f}s")
    ref = Reference(days)
    print(f"cash sessions {len(ref.sessions)}, valid sessions {len(ref.valid)}")
    tr = ref.run(dt.date(2013, 1, 1), dt.date(2023, 12, 31))
    s = summarize(tr)
    print(f"trades {s['n']}  mean {s['mean_bp']:.3f} bp  sum {s['sum_ret']:.5f}  win {s['win']:.3f}")
    for y, (n, sm) in s["per_year"].items():
        print(f"  {y}: n={n:4d} sum={sm:+.5f}")
    print(f"total {time.time() - t0:.1f}s")
