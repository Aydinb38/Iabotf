"""dynverif_exec - verifier's own engine for the "OPR dynamique" (noise-area breakout), written from the specification.

Independent of tools/research/oprdyn.py and of the auditor's dynexec_engine.py: it reads data/idx_dv/US100.parquet
directly with pandas (never data/idx, data/m1 or data/raw), builds its own exchange calendar, its own 'now' cost model,
its own day x minute matrices, and simulates with a plain-Python loop over the half-hour marks (no numba).
Nothing here writes a file.

    V = Verif()                                   # 'now' costs, 0.5 bp
    tr = V.run()                                  # paper configuration
    V.stats(tr, "DESIGN"), V.stats(tr, "VALID")
"""
import datetime as dt
import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np
import pandas as pd
from dateutil.easter import easter

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PARQ = os.path.join(ROOT, "data", "idx_dv", "US100.parquet")          # design + validation only (ends 2023-12-29)
assert os.path.basename(os.path.dirname(PARQ)) == "idx_dv"
HOLDOUT_TS = 1704067200                                               # 2024-01-01 00:00 UTC
OPEN, CLOSE, EXT = 570, 960, 965
NCOL = EXT - OPEN
MARKS = list(range(600, 960, 30))
PERIODS = {"DESIGN": ("2013-01-01", "2020-01-01"), "VALID": ("2020-01-01", "2024-01-01")}


# ---------------------------------------------------------------------------------------------------------------------
# NYSE / Nasdaq calendar, written from the exchange rules
# ---------------------------------------------------------------------------------------------------------------------
def _nth(y, m, wd, n):
    d = dt.date(y, m, 1)
    return d + dt.timedelta(days=(wd - d.weekday()) % 7 + 7 * (n - 1))


def _last(y, m, wd):
    d = dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - wd) % 7)


def _obs(d):
    if d.weekday() == 5:
        return d - dt.timedelta(days=1)
    if d.weekday() == 6:
        return d + dt.timedelta(days=1)
    return d


def nyse(y):
    """(holidays, 13:00 early closes) of year y."""
    hol = []
    ny = dt.date(y, 1, 1)
    if ny.weekday() == 6:
        hol.append(dt.date(y, 1, 2))
    elif ny.weekday() != 5:
        hol.append(ny)
    hol += [_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), easter(y) - dt.timedelta(days=2), _last(y, 5, 0)]
    if y >= 2022:
        hol.append(_obs(dt.date(y, 6, 19)))
    hol += [_obs(dt.date(y, 7, 4)), _nth(y, 9, 0, 1), _nth(y, 11, 3, 4), _obs(dt.date(y, 12, 25))]
    hol += {2012: [dt.date(2012, 10, 29), dt.date(2012, 10, 30)], 2018: [dt.date(2018, 12, 5)]}.get(y, [])
    early = [_nth(y, 11, 3, 4) + dt.timedelta(days=1)]
    if dt.date(y, 12, 24).weekday() < 4:
        early.append(dt.date(y, 12, 24))
    if dt.date(y, 7, 4).weekday() in (1, 2, 3, 4):
        early.append(dt.date(y, 7, 3))
    return hol, early


# ---------------------------------------------------------------------------------------------------------------------
class Verif:
    def __init__(self, target_bps=0.5, model="now", const_bps=None, drop=None, calendar=True):
        """drop: [(first minute, last minute), ...] removed from EVERY day before anything is computed (hole test);
        calendar=False: weekends only (no exchange holiday, no early close)."""
        df = pd.read_parquet(PARQ)
        assert int(df["ts"].max()) < HOLDOUT_TS, "holdout rows in the file"
        if drop:
            loc0 = pd.DatetimeIndex(pd.to_datetime(df["ts"].values, unit="s", utc=True)).tz_convert("America/New_York")
            mod0 = (loc0.hour * 60 + loc0.minute).values
            keep = np.ones(len(df), bool)
            for a_, b_ in drop:
                keep &= ~((mod0 >= a_) & (mod0 <= b_))
            df = df[keep].reset_index(drop=True)
        ts = df["ts"].values.astype(np.int64)
        loc = pd.DatetimeIndex(pd.to_datetime(ts, unit="s", utc=True)).tz_convert("America/New_York")
        mod = (loc.hour * 60 + loc.minute).values.astype(np.int64)
        dayv = loc.tz_localize(None).normalize().values.astype("datetime64[D]")
        self.raw = {k: df[k].values.astype(np.float64) for k in ("o", "h", "l", "c", "so", "sh", "sl", "sc")}
        self.ts, self.mod, self.bar_day = ts, mod, dayv
        self.days, self.di = np.unique(dayv, return_inverse=True)
        self.nd = len(self.days)
        self.pdays = pd.DatetimeIndex(self.days.astype("datetime64[ns]"))
        yr_bar = dayv.astype("datetime64[Y]").astype(int) + 1970

        # ---- cost model: recorded spreads, or rescaled year by year so that the session median of spread/close = target
        sess = (mod >= OPEN) & (mod < CLOSE)
        self.sess_bar = sess
        med = pd.Series(self.raw["sc"][sess] / self.raw["c"][sess] * 1e4).groupby(yr_bar[sess]).median()
        self.year_med_close_bp = med
        flat_bp = np.zeros(len(ts))
        if model == "now":
            ymed = pd.Series(yr_bar).map(med).values
            usable = ymed > 0.05                       # 2012 has no recorded spread: a flat target spread there (not used: trades start in 2013)
            f = np.where(usable, target_bps / np.where(usable, ymed, 1.0), 0.0)
            flat_bp = np.where(usable, 0.0, target_bps)
        elif model == "hist":
            f = np.ones(len(ts))
        elif model == "zero":
            f = np.zeros(len(ts))
        else:
            raise ValueError(model)
        self.sp = {k: self.raw[k] * f + flat_bp * 1e-4 * self.raw["c"] for k in ("so", "sh", "sl", "sc")}
        if const_bps is not None:                      # the same spread, in bp of the price, on every bar
            for k, p in (("so", "o"), ("sh", "h"), ("sl", "l"), ("sc", "c")):
                self.sp[k] = const_bps * 1e-4 * self.raw[p]
        # maximum spread of the bars stamped within +/- 120 s (m-2 .. m+2), whole file
        self.sp["max5o"] = self._win_max(self.sp["so"])
        self.sp["max5"] = self._win_max(np.maximum(np.maximum(self.sp["so"], self.sp["sh"]), np.maximum(self.sp["sl"], self.sp["sc"])))

        # ---- day x minute matrices 09:30 .. 16:04
        m = (mod >= OPEN) & (mod < EXT)
        r, c = self.di[m], (mod[m] - OPEN)
        self.M = {}
        for k, arr in list(self.raw.items())[:4] + list(self.sp.items()):
            A = np.full((self.nd, NCOL), np.nan)
            A[r, c] = arr[m]
            self.M[k] = A
        self.has = ~np.isnan(self.M["o"])
        T = np.full((self.nd, NCOL), -1, np.int64)
        T[r, c] = ts[m]
        self.T = T

        # ---- calendar and valid sessions
        years = range(int(str(self.days[0])[:4]), int(str(self.days[-1])[:4]) + 1)
        hol, early = set(), set()
        for y in years:
            h, e = nyse(y)
            if calendar:
                hol |= set(h); early |= set(e)
        self.holidays, self.early_days = hol, early
        pyd = [pd.Timestamp(x).date() for x in self.pdays]
        wd = np.array([x.weekday() for x in pyd])
        is_hol = np.array([x in hol for x in pyd])
        self.is_early = np.array([x in early for x in pyd])
        ns = self.has[:, :CLOSE - OPEN]
        first = np.where(ns.any(axis=1), ns.argmax(axis=1), 10 ** 6)
        self.first_col = first
        self.ok = (wd < 5) & ~is_hol & (first <= 1)
        self.flat_cap = np.where(self.is_early, 775, 10 ** 6)

        # ---- session quantities
        C = self.M["c"][:, :CLOSE - OPEN].copy()
        C[self.is_early, 210:] = np.nan                       # early close: nothing after 13:00 counts
        C[~self.ok] = np.nan
        Cf = pd.DataFrame(C).ffill(axis=1).values
        self.Cf = Cf
        O = np.full(self.nd, np.nan)
        idx = np.flatnonzero(self.ok)
        O[idx] = self.M["o"][idx, first[idx]]
        self.O = O
        close = np.full(self.nd, np.nan)
        close[idx] = Cf[idx, -1]
        self.close = close
        pc = np.full(self.nd, np.nan)
        pc[idx[1:]] = close[idx[:-1]]
        self.PC = pc
        mv = np.abs(Cf[idx] / O[idx, None] - 1.0)
        sg = np.full(Cf.shape, np.nan)
        # mean over the 14 previous valid sessions (today excluded), written as an explicit loop
        for j in range(14, len(idx)):
            sg[idx[j]] = np.nanmean(mv[j - 14:j], axis=0)
        self.sigma = sg
        self.UB = np.fmax(O, pc)[:, None] * (1.0 + sg)
        self.LB = np.fmin(O, pc)[:, None] * (1.0 - sg)
        # daily volatility: standard deviation of the 14 previous close-to-close returns of the valid sessions
        ret = close[idx][1:] / close[idx][:-1] - 1.0
        dv = np.full(self.nd, np.nan)
        for j in range(15, len(idx)):
            dv[idx[j]] = np.std(ret[j - 15:j - 1], ddof=1)    # returns of sessions j-14 .. j-1
        self.dvol = dv
        self.lev = np.where(np.isnan(dv), 0.0, np.minimum(4.0, 0.02 / dv))
        self.in_period = {k: (self.days >= np.datetime64(a)) & (self.days < np.datetime64(b)) for k, (a, b) in PERIODS.items()}
        self.in_all = self.in_period["DESIGN"] | self.in_period["VALID"]

    def _win_max(self, x):
        ts = self.ts
        out = x.copy()
        n = len(ts)
        for s in (1, 2):
            a = np.full(n, -np.inf); b = np.full(n, -np.inf)
            okf = np.zeros(n, bool); okf[:-s] = ts[s:] - ts[:-s] <= 120
            a[:-s] = np.where(okf[:-s], x[s:], -np.inf)
            okb = np.zeros(n, bool); okb[s:] = ts[s:] - ts[:-s] <= 120
            b[s:] = np.where(okb[s:], x[:-s], -np.inf)
            out = np.maximum(out, np.maximum(a, b))
        return out

    # -----------------------------------------------------------------------------------------------------------------
    def run(self, delay=0, close_late=False, avg="m1", slip_bps=0.0, pess=False, spread="so", stopK=None, stop_fill="level",
            flat_time=959, max_trades=99, mark_rule="exact", days=None, noise_bp=0.0, anchor_noise_bp=0.0, seed=0):
        """Paper strategy with execution switches. Returns one row per trade.
        delay       fills of the mark decisions at the open of the first bar >= M + delay
        close_late  the end-of-session close is late by `delay` minutes too
        avg         'm1' (H+L+C)/3 of M1 bars | 'm5' (H+L+C)/3 of completed M5 bars | 'm5c' M5 closes | 'm1c' M1 closes
        pess        buy at open + 0.25 x (high - open) + spread, sell at open - 0.25 x (open - low)
        spread      'so' | 'max5o' | 'max5'
        stopK       protective stop at stopK x sigma_d x session open from the entry fill, checked inside every bar
        stop_fill   'level' (at the stop, or at the open when the bar opens beyond it) | 'extreme' (bar extreme)
        mark_rule   'exact' the bar stamped M must exist | 'm5' first bar of [M, M+5)
        noise_bp    another feed: the close read at each mark is multiplied by 1 + N(0, noise_bp) (fills unchanged)
        anchor_noise_bp  another feed: both bands of the day are shifted by 1 + N(0, anchor_noise_bp) (another open / close print)"""
        rng = np.random.default_rng(seed)
        nz = rng.standard_normal((self.nd, len(MARKS))) * noise_bp * 1e-4 if noise_bp > 0 else None
        az = rng.standard_normal(self.nd) * anchor_noise_bp * 1e-4 if anchor_noise_bp > 0 else None
        o, h, l, c = self.M["o"], self.M["h"], self.M["l"], self.M["c"]
        spb, sph, spc = self.M[spread], self.M["sh"], self.M["sc"]
        has = self.has
        rows = []
        lim = EXT - OPEN if (close_late and delay > 0) else CLOSE - OPEN
        sel = np.flatnonzero(self.ok & (self.in_all if days is None else days))

        def buy(d, k):
            p = o[d, k] + (0.25 * (h[d, k] - o[d, k]) if pess else 0.0)
            return p + spb[d, k] + slip_bps * 1e-4 * o[d, k]

        def sell(d, k):
            p = o[d, k] - (0.25 * (o[d, k] - l[d, k]) if pess else 0.0)
            return p - slip_bps * 1e-4 * o[d, k]

        for d in sel:
            cols = np.flatnonzero(has[d, :lim])
            scols = cols[cols < CLOSE - OPEN]
            flat = min(flat_time, int(self.flat_cap[d]))
            if flat <= MARKS[0]:
                continue
            kflat_nom = flat - OPEN + (delay if close_late else 0)
            w = cols[cols >= kflat_nom]
            kflat = int(w[0]) if len(w) else -1                      # bar that closes the session (-1: none)
            tp = (h[d] + l[d] + c[d]) / 3.0
            pos = 0; fin = 0.0; kin = -1; stop = np.nan; ntr = 0
            sd = stopK * self.dvol[d] * self.O[d] if stopK is not None else 0.0

            def check_stop(k_from, k_to):
                """first bar of [k_from, k_to) that touches the stop; returns (col, fill) or None"""
                if not (sd > 0.0) or pos == 0:
                    return None
                kk = scols[(scols >= k_from) & (scols < k_to)]
                if len(kk) == 0:
                    return None
                if pos == 1:
                    hit = l[d, kk] <= stop
                else:
                    hit = h[d, kk] + sph[d, kk] >= stop
                if not hit.any():
                    return None
                k = int(kk[np.argmax(hit)])
                if stop_fill == "extreme":
                    return k, (l[d, k] if pos == 1 else h[d, k] + sph[d, k])
                if pos == 1:
                    return k, (stop if o[d, k] > stop else o[d, k]) - slip_bps * 1e-4 * o[d, k]
                a = o[d, k] + self.M["so"][d, k]
                return k, (stop if a < stop else a) + slip_bps * 1e-4 * o[d, k]

            k_scan = 0                                               # stop already checked for the bars before this column
            done = False
            for mi, M in enumerate(MARKS):
                if M >= flat:
                    break
                kM = M - OPEN
                if mark_rule == "exact":
                    kdec = kM if has[d, kM] else -1
                else:
                    w = scols[(scols >= kM) & (scols < kM + 5)]
                    kdec = int(w[0]) if len(w) else -1
                if kdec < 0:
                    continue
                if kflat >= 0 and kdec >= kflat:
                    break
                # stop between the last event and this decision bar (bars before kdec)
                if pos != 0:
                    st = check_stop(max(k_scan, kin), kdec)
                    if st is not None:
                        rows.append((d, pos, kin, st[0], fin, st[1], 1)); pos = 0
                k_scan = kdec
                prev = scols[scols < kdec]
                kp = int(prev[-1])
                pc = c[d, kp]
                pu, pl = self.UB[d, kp], self.LB[d, kp]
                if nz is not None:
                    pc = pc * (1.0 + nz[d, mi])
                if az is not None:
                    pu = pu * (1.0 + az[d]); pl = pl * (1.0 + az[d])
                if avg == "m1":
                    av = float(np.mean(tp[prev]))
                elif avg == "m1c":
                    av = float(np.mean(c[d, prev]))
                else:
                    vals = []
                    for b5 in range(kdec // 5):
                        ww = prev[(prev >= 5 * b5) & (prev < 5 * b5 + 5)]
                        if len(ww):
                            c5 = c[d, ww[-1]]
                            vals.append((h[d, ww].max() + l[d, ww].min() + c5) / 3.0 if avg == "m5" else c5)
                    av = float(np.mean(vals)) if vals else np.nan
                want_exit = (pos == 1 and (pc < pu or pc < av)) or (pos == -1 and (pc > pl or pc > av))
                entry = 0
                if (pos == 0 or want_exit) and ntr < max_trades and not (np.isnan(pu) or np.isnan(pl)):
                    if pc > pu and pc > av:
                        entry = 1
                    elif pc < pl and pc < av:
                        entry = -1
                if not want_exit and entry == 0:
                    continue
                w = cols[cols >= kdec + delay]
                kx = int(w[0]) if len(w) else -1
                if kx < 0 or (kflat >= 0 and kx >= kflat) or kx >= lim:
                    continue                                          # no bar for the late fill before the session close
                if delay > 0 and pos != 0 and want_exit:              # stop inside the waiting bars
                    st = check_stop(max(k_scan, kin), kx)
                    if st is not None:
                        rows.append((d, pos, kin, st[0], fin, st[1], 1)); pos = 0; want_exit = False
                if want_exit:
                    rows.append((d, pos, kin, kx, fin, sell(d, kx) if pos == 1 else buy(d, kx), 4)); pos = 0
                if entry != 0:
                    pos = entry; kin = kx; ntr += 1
                    fin = buy(d, kx) if pos == 1 else sell(d, kx)
                    stop = fin - pos * sd
                k_scan = kx
            if pos != 0:
                k_end = kflat if kflat >= 0 else NCOL
                st = check_stop(max(k_scan, kin), k_end)
                if st is not None:
                    rows.append((d, pos, kin, st[0], fin, st[1], 1)); pos = 0
            if pos != 0:
                if kflat >= 0:
                    rows.append((d, pos, kin, kflat, fin, sell(d, kflat) if pos == 1 else buy(d, kflat), 3))
                else:
                    kl = int(cols[-1])
                    rows.append((d, pos, kin, kl, fin, c[d, kl] if pos == 1 else c[d, kl] + spc[d, kl], 5))
        tr = pd.DataFrame(rows, columns=["d", "dir", "kin", "kout", "fill", "exit", "reason"])
        tr["date"] = self.pdays[tr["d"].values]
        tr["entry_min"] = tr["kin"] + OPEN
        tr["exit_min"] = tr["kout"] + OPEN
        tr["ret"] = tr["dir"] * (tr["exit"] - tr["fill"]) / tr["fill"]
        return tr

    # -----------------------------------------------------------------------------------------------------------------
    def daily(self, tr, period=None, col="ret"):
        x = np.zeros(self.nd)
        np.add.at(x, tr["d"].values, tr[col].values * self.lev[tr["d"].values])
        m = self.ok & (self.in_all if period is None else self.in_period[period])
        return pd.Series(x[m], index=self.pdays[m])

    def stats(self, tr, period, col="ret"):
        a, b = PERIODS[period]
        t = tr[(tr["date"] >= a) & (tr["date"] < b)]
        dr = self.daily(tr, period, col)
        eq = (1 + dr).cumprod()
        dd = float((1 - eq / np.maximum.accumulate(np.r_[1.0, eq.values])[1:]).max() * 100)
        return dict(n=len(t), bp=round(float(t[col].mean() * 1e4), 2), sharpe=round(float(dr.mean() / dr.std(ddof=1) * np.sqrt(252)), 2),
                    dd=round(max(dd, 0.0), 1), worst_day=round(float(dr.min() * 100), 2))

    def line(self, label, tr, col="ret"):
        a, b = self.stats(tr, "DESIGN", col), self.stats(tr, "VALID", col)
        wd = float(self.daily(tr, None, col).min() * 100)
        return f"{label:58} D {a['n']:5d} {a['bp']:6.2f} {a['sharpe']:5.2f} | V {b['n']:5d} {b['bp']:6.2f} {b['sharpe']:5.2f} | worst day {wd:6.2f}"
