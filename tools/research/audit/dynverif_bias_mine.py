"""Independent implementation of the "OPR dynamique" specification, written for the verification (prefix dynverif_bias_).

Nothing of oprlib / oprdyn and nothing of the auditor's dynbias_ code is imported here:
  * clock      : UTC -> New York with the IANA rules read through the standard library `zoneinfo` (one offset per UTC hour);
  * calendar   : NYSE holidays and 13:00 closes written from the exchange's published rules (Easter from dateutil),
                 cross-checked against the pandas_market_calendars package in dynverif_bias_01_replay.py;
  * levels     : O, PC, sigma(t), UB / LB, anchored average, sizing volatility from the written specification;
  * simulation : plain Python loop over the decision marks;
  * costs      : the 'now' rescaling from its written definition (both the audited and the rewritten definition).

The engine exists in two states (see dynverif_bias_common.py). They differ in the rules below, which are parameters here:

  rule                                  audited state ("orig")              rewritten state ("cur")
  previous close / sizing closes        last session with a clean open      last exchange session that has bars
  sessions needed by sigma(t)           10 of the 14 (per minute)           14 of 14
  stale windows                         accepted                            sigma undefined when the 14 sessions span more than
                                                                            68 calendar days, volatility when 15 closes span > 70
  'now' spread scale of a year          target / median(sc / c)             target / median(so / o | so > 0); a minute without a
                                                                            recorded spread gets a flat target spread
"""
import datetime as dt
import os
import zoneinfo

import numpy as np
import pandas as pd
from dateutil.easter import easter as _easter

N = 390
OPEN, CLOSE = 570, 960
RULES = {
    "orig": dict(pc_from="ok", sig_min=10, age=None, cost="orig"),
    "cur": dict(pc_from="cash", sig_min=14, age=(68, 70), cost="cur"),
}


# ---------------------------------------------------------------------------------------------------------------------
# clock
# ---------------------------------------------------------------------------------------------------------------------
def ny_clock(ts):
    """UTC epoch seconds -> (local day number since 1970-01-01, minute of the local day), IANA rules via zoneinfo."""
    ts = np.asarray(ts, dtype=np.int64)
    hours, inv = np.unique(ts // 3600, return_inverse=True)
    tz = zoneinfo.ZoneInfo("America/New_York")
    off = np.array([int(dt.datetime.fromtimestamp(int(h) * 3600, tz).utcoffset().total_seconds()) for h in hours], dtype=np.int64)
    loc = ts + off[inv]
    return loc // 86400, (loc % 86400) // 60


# ---------------------------------------------------------------------------------------------------------------------
# NYSE calendar from the published rules
# ---------------------------------------------------------------------------------------------------------------------
def _nth(year, month, weekday, n):
    d = dt.date(year, month, 1)
    d += dt.timedelta(days=(weekday - d.weekday()) % 7)
    return d + dt.timedelta(days=7 * (n - 1))


def _last(year, month, weekday):
    d = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - weekday) % 7)


def _obs(d):
    """Saturday holidays are observed on Friday, Sunday holidays on Monday."""
    return d - dt.timedelta(days=1) if d.weekday() == 5 else d + dt.timedelta(days=1) if d.weekday() == 6 else d


def nyse_closed(year):
    out = set()
    ny = dt.date(year, 1, 1)
    if ny.weekday() != 5:                              # NYSE rule 7.2: a Saturday 1 January is not moved to 31 December
        out.add(_obs(ny))
    out.add(_nth(year, 1, 0, 3))                       # Martin Luther King Jr.
    out.add(_nth(year, 2, 0, 3))                       # Washington's birthday
    out.add(_easter(year) - dt.timedelta(days=2))      # Good Friday
    out.add(_last(year, 5, 0))                         # Memorial Day
    if year >= 2022:
        out.add(_obs(dt.date(year, 6, 19)))            # Juneteenth
    out.add(_obs(dt.date(year, 7, 4)))
    out.add(_nth(year, 9, 0, 1))                       # Labor Day
    out.add(_nth(year, 11, 3, 4))                      # Thanksgiving
    out.add(_obs(dt.date(year, 12, 25)))
    for s in ("2012-10-29", "2012-10-30", "2018-12-05"):       # hurricane Sandy, funeral of G. H. W. Bush
        d = dt.date.fromisoformat(s)
        if d.year == year:
            out.add(d)
    return out


def nyse_early(year):
    """Sessions that close at 13:00 New York."""
    out = set()
    out.add(_nth(year, 11, 3, 4) + dt.timedelta(days=1))       # day after Thanksgiving
    x = dt.date(year, 12, 24)
    if x.weekday() <= 3:                                        # Monday..Thursday (a Friday 24 December is the holiday)
        out.add(x)
    j = dt.date(year, 7, 3)
    if j.weekday() <= 3:                                        # 3 July Monday..Thursday (4 July Tuesday..Friday)
        out.add(j)
    return out


def session_kind(day_numbers):
    """0 = no session, 1 = full session, 2 = 13:00 close, for numpy int day numbers."""
    out = np.zeros(len(day_numbers), dtype=np.int8)
    cache = {}
    for i, n in enumerate(day_numbers):
        d = dt.date(1970, 1, 1) + dt.timedelta(days=int(n))
        if d.year not in cache:
            cache[d.year] = (nyse_closed(d.year), nyse_early(d.year))
        closed, early = cache[d.year]
        if d.weekday() >= 5 or d in closed:
            continue
        out[i] = 2 if d in early else 1
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the model
# ---------------------------------------------------------------------------------------------------------------------
class Mine:
    def __init__(self, df, state="orig", target_bps=0.50, cost="now", open_tol=1, rules=None):
        """df: the raw research file (columns ts, o, h, l, c, so, sh, sl, sc, vol). cost: 'now', 'hist' or 'zero'.
        open_tol: a session is valid when its first bar is at 09:30 + open_tol minutes at the latest (0 = written spec)."""
        self.rules = dict(RULES[state]) if rules is None else dict(rules)
        self.state = state
        ts = df["ts"].values.astype(np.int64)
        self.ts = ts
        P = {k: df[k].values.astype(np.float64) for k in ("o", "h", "l", "c", "so", "sh", "sl", "sc")}
        dayn, minute = ny_clock(ts)
        self.dayn_bar, self.min_bar = dayn, minute
        # ---- cost model
        self.raw_so, self.raw_sc = P["so"].copy(), P["sc"].copy()
        so, sc = self.spreads(P, dayn, minute, cost, target_bps)
        self.so_bar, self.sc_bar = so, sc
        self.P = P
        # ---- one row per local day that has at least one bar
        udays, first = np.unique(dayn, return_index=True)
        self.days = udays                                          # day numbers
        self.date = udays.astype("datetime64[D]")
        nd = len(udays)
        self.kind = session_kind(udays)
        dpos = np.searchsorted(udays, dayn)
        ins = (minute >= OPEN) & (minute < CLOSE)
        rows = np.flatnonzero(ins)
        self.rows = rows; self.r_day = dpos[rows]; self.r_min = (minute[rows] - OPEN).astype(np.int64)
        M = {}
        for k in ("o", "h", "l", "c"):
            a = np.full((nd, N), np.nan); a[self.r_day, self.r_min] = P[k][rows]; M[k] = a
        SO = np.full((nd, N), np.nan); SO[self.r_day, self.r_min] = so[rows]
        SC = np.full((nd, N), np.nan); SC[self.r_day, self.r_min] = sc[rows]
        TS = np.full((nd, N), -1, dtype=np.int64); TS[self.r_day, self.r_min] = ts[rows]
        self.M, self.SO, self.SC, self.TS = M, SO, SC, TS
        ex = ~np.isnan(M["c"])
        self.ex = ex
        has = ex.any(axis=1)
        first_min = np.where(has, ex.argmax(axis=1), 10 ** 6)
        self.first_min = first_min
        self.cash = has & (self.kind > 0)                          # exchange session with at least one bar
        self.ok = self.cash & (first_min <= open_tol)              # ... and a clean open
        self.last_min = np.where(self.kind == 2, 209, N - 1)       # last minute of the cash session (12:59 on a 13:00 close)
        self.flat = np.where(self.kind == 2, 775 - OPEN, 959 - OPEN)
        # ---- close profile (a missing minute keeps the last close of the day; nothing after the cash close counts)
        C = M["c"].copy()
        for d in np.flatnonzero(self.kind == 2):
            C[d, 210:] = np.nan
        Cf = pd.DataFrame(C).ffill(axis=1).values
        self.Cf = Cf
        self.O = np.full(nd, np.nan)
        self.O[self.ok] = M["o"][self.ok, first_min[self.ok]]
        self.close = np.where(self.cash, Cf[:, -1], np.nan)        # cash close of every exchange session with bars
        self._levels()

    # -- costs ---------------------------------------------------------------------------------------------------------
    def spreads(self, P, dayn, minute, cost, target_bps):
        if cost == "hist":
            return P["so"].copy(), P["sc"].copy()
        if cost == "zero":
            return np.zeros(len(dayn)), np.zeros(len(dayn))
        year = dayn.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
        sess = (minute >= OPEN) & (minute < CLOSE)
        so = np.zeros(len(dayn)); sc = np.zeros(len(dayn))
        self.year_median = {}
        for y in np.unique(year):
            my = year == y
            if self.rules["cost"] == "orig":
                m = my & sess
                med = float(np.median(P["sc"][m] / P["c"][m] * 1e4)) if m.any() else 0.0
                self.year_median[int(y)] = med
                if med > 0.05:
                    so[my] = P["so"][my] * (target_bps / med); sc[my] = P["sc"][my] * (target_bps / med)
                else:
                    so[my] = target_bps * 1e-4 * P["c"][my]; sc[my] = target_bps * 1e-4 * P["c"][my]
            else:
                m = my & sess & (P["so"] > 0)
                med = float(np.median(P["so"][m] / P["o"][m] * 1e4)) if m.any() else 0.0
                self.year_median[int(y)] = med
                good = my & (P["so"] > 0) & (med > 0.05)
                bad = my & ~good
                if med > 0.05:
                    so[good] = P["so"][good] * (target_bps / med); sc[good] = P["sc"][good] * (target_bps / med)
                so[bad] = target_bps * 1e-4 * P["c"][bad]; sc[bad] = target_bps * 1e-4 * P["c"][bad]
        return so, sc

    # -- levels --------------------------------------------------------------------------------------------------------
    def _levels(self, lookback=14, vol_n=14, vm=1.0):
        R = self.rules
        nd = len(self.days)
        ok_idx = np.flatnonzero(self.ok)
        src = self.ok if R["pc_from"] == "ok" else self.cash
        src_idx = np.flatnonzero(src & ~np.isnan(self.close))
        # previous close: last close of the previous session of the chosen kind, strictly before today
        pc = np.full(nd, np.nan)
        j = np.searchsorted(src_idx, np.arange(nd), side="left") - 1        # last source session before day d
        pc[j >= 0] = self.close[src_idx[j[j >= 0]]]
        self.pc = pc
        # sigma(t): mean of |C(t)/O - 1| over the previous `lookback` valid sessions
        mv = np.abs(self.Cf[ok_idx] / self.O[ok_idx, None] - 1.0)
        sig = np.full((nd, N), np.nan)
        for q in range(lookback, len(ok_idx)):
            w = mv[q - lookback:q]
            cnt = (~np.isnan(w)).sum(axis=0)
            with np.errstate(invalid="ignore", divide="ignore"):
                s = np.where(cnt >= R["sig_min"], np.nansum(w, axis=0) / np.maximum(cnt, 1), np.nan)
            if R["age"] is not None and self.days[ok_idx[q]] - self.days[ok_idx[q - lookback]] > R["age"][0]:
                s = np.full(N, np.nan)
            sig[ok_idx[q]] = s
        if R["sig_min"] < lookback:                                   # the audited engine also fills the first sessions
            for q in range(R["sig_min"], min(lookback, len(ok_idx))):
                w = mv[:q]; cnt = (~np.isnan(w)).sum(axis=0)
                sig[ok_idx[q]] = np.where(cnt >= R["sig_min"], np.nansum(w, axis=0) / np.maximum(cnt, 1), np.nan)
        self.sig = sig
        hi = np.where(np.isnan(pc), self.O, np.maximum(self.O, pc)); lo = np.where(np.isnan(pc), self.O, np.minimum(self.O, pc))
        self.ub = hi[:, None] * (1.0 + vm * sig)
        self.lb = lo[:, None] * (1.0 - vm * sig)
        # sizing volatility: sample standard deviation of the vol_n close-to-close returns before today
        cl = self.close[src_idx]
        vol = np.full(nd, np.nan)
        vv = np.full(len(src_idx), np.nan)
        for q in range(vol_n + 1, len(src_idx)):
            c15 = cl[q - vol_n - 1:q]
            r = c15[1:] / c15[:-1] - 1.0
            v = float(np.sqrt(np.sum((r - r.mean()) ** 2) / (vol_n - 1)))
            if R["age"] is not None and self.days[src_idx[q]] - self.days[src_idx[q - vol_n - 1]] > R["age"][1]:
                v = np.nan
            vv[q] = v
        vol[src_idx] = vv
        if R["pc_from"] == "ok":                                      # audited engine: the last known value is carried forward
            vol = pd.Series(vol).ffill().values
        self.vol = vol
        self.expo = np.nan_to_num(np.minimum(4.0, 0.02 / vol), nan=0.0)
        # anchored average: running mean of (H + L + C) / 3 over the bars that exist
        tp = (self.M["h"] + self.M["l"] + self.M["c"]) / 3.0
        cs = np.nancumsum(np.where(self.ex, tp, 0.0), axis=1); cn = np.cumsum(self.ex, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            self.A = np.where(cn > 0, cs / cn, np.nan)
        # last existing bar strictly before each minute (-1 when none)
        idx = np.where(self.ex, np.arange(N)[None, :], -1)
        last_incl = np.maximum.accumulate(idx, axis=1)
        self.prev_bar = np.concatenate([np.full((nd, 1), -1), last_incl[:, :-1]], axis=1)

    # -- simulation ----------------------------------------------------------------------------------------------------
    def simulate(self, start="2013-01-01", end="2024-01-01", first=600, step=30, strict=False, exec_delay=0, lookback_levels=None,
                 days=None, stale_ok=True):
        """Trades of the specification.
        strict=False : when minute M-1 has no bar the last existing bar of the session is used (what the engine does);
        strict=True  : a decision needs both bar M-1 and bar M (written specification).
        exec_delay   : minutes between the decision mark and the execution bar (0 = open of bar M; 1 = open of bar M+1,
                       the bar must exist, otherwise the next existing bar)."""
        lo, hi = np.datetime64(start), np.datetime64(end)
        marks = list(range(first - OPEN, N, step))
        sel = np.flatnonzero(self.ok & (self.date >= lo) & (self.date < hi)) if days is None else np.asarray(days)
        o, c = self.M["o"], self.M["c"]
        out = []
        for d in sel:
            ex = self.ex[d]; flat = int(self.flat[d])
            ub, lb, A, pb = self.ub[d], self.lb[d], self.A[d], self.prev_bar[d]
            pos = 0; cur = None
            for m in marks:
                if m >= flat:
                    break
                if not ex[m]:
                    continue                                   # no bar at the mark: nothing can be executed at its open
                q = pb[m]
                if q < 0 or (strict and q != m - 1):
                    continue
                x = m
                if exec_delay:
                    x = m + exec_delay
                    while x < flat and not ex[x]:
                        x += 1
                    if x >= flat:
                        continue                               # the flat time arrives first
                cc = c[d, q]; u = ub[q]; l_ = lb[q]; a = A[q]
                bid = o[d, x]; ask = bid + self.SO[d, x]
                if pos == 1 and (cc < u or cc < a):
                    cur.update(exit_min=x + OPEN, exit=bid, reason=4, exit_ts=int(self.TS[d, x])); out.append(cur); pos = 0
                elif pos == -1 and (cc > l_ or cc > a):
                    cur.update(exit_min=x + OPEN, exit=ask, reason=4, exit_ts=int(self.TS[d, x])); out.append(cur); pos = 0
                if pos == 0 and u == u and l_ == l_:
                    e = 1 if (cc > u and cc > a) else -1 if (cc < l_ and cc < a) else 0
                    if e:
                        pos = e
                        cur = dict(day=int(d), date=self.date[d], dir=e, entry_min=x + OPEN, fill=ask if e == 1 else bid, entry_ts=int(self.TS[d, x]),
                                   dec_min=int(q) + OPEN, dec_c=cc, dec_ub=u, dec_lb=l_, dec_a=a, bid_in=bid, spr_in=self.SO[d, x])
            if pos != 0:
                later = np.flatnonzero(ex[flat:])
                if len(later):
                    x = flat + int(later[0])
                    px = o[d, x] if pos == 1 else o[d, x] + self.SO[d, x]
                    cur.update(exit_min=x + OPEN, exit=px, reason=3, exit_ts=int(self.TS[d, x]))
                else:                                           # the data of the day stop before the flat time
                    x = int(np.flatnonzero(ex)[-1])
                    px = c[d, x] if pos == 1 else c[d, x] + self.SC[d, x]
                    cur.update(exit_min=x + OPEN, exit=px, reason=5, exit_ts=int(self.TS[d, x]))
                out.append(cur)
        tr = pd.DataFrame(out)
        if len(tr):
            tr["ret"] = tr["dir"] * (tr["exit"] - tr["fill"]) / tr["fill"]
        return tr

    # -- measuring -----------------------------------------------------------------------------------------------------
    def daily(self, tr, start, end):
        """Daily returns (exposure x sum of the trade returns) of every valid session of the period, zeros included."""
        lo, hi = np.datetime64(start), np.datetime64(end)
        sel = self.ok & (self.date >= lo) & (self.date < hi)
        r = np.zeros(len(self.days))
        if len(tr):
            t = tr[(tr["date"].values >= lo) & (tr["date"].values < hi)]
            np.add.at(r, t["day"].values, t["ret"].values * self.expo[t["day"].values])
        return r[sel]

    def measure(self, tr, start, end):
        lo, hi = np.datetime64(start), np.datetime64(end)
        t = tr[(tr["date"].values >= lo) & (tr["date"].values < hi)] if len(tr) else tr
        x = self.daily(tr, start, end)
        sharpe = float(x.mean() / x.std(ddof=1) * np.sqrt(252)) if x.std(ddof=1) > 0 else float("nan")
        bp = t["ret"].values * 1e4 if len(t) else np.array([])
        return dict(n=len(t), bp=float(bp.mean()) if len(bp) else float("nan"), se=float(bp.std(ddof=1) / np.sqrt(len(bp))) if len(bp) > 1 else float("nan"),
                    sharpe=sharpe, days=len(x), sum_ret=float(t["ret"].sum()) if len(t) else 0.0)


def fmt(s):
    return f"{s['n']:5d} trades  {s['bp']:+7.3f} bp (se {s['se']:.2f})  Sharpe {s['sharpe']:.3f}  days {s['days']}  sum {s['sum_ret']:+.8f}"
