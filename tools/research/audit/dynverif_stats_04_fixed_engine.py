"""Verifier step 4 - the engine was MODIFIED after the statistical audit (tools/research/oprdyn.py at 01:58, oprlib.py at
02:00 and 02:06 on the day of the audit; the auditor's files date from 01:01-01:23).  The changes, read in the code:

  * the 'previous close' of the bands and the daily returns of the sizing come from the previous EXCHANGE session that
    has bars, with or without a clean opening bar (before: from the previous session with a clean 09:30 open);
  * a window that spans a hole of the history is not used: sigma needs its 14 sessions within 2 x 14 + 40 calendar
    days, the daily volatility its 15 closes within 2 x 15 + 40 days (before: stale sessions were used);
  * sigma needs all its 14 sessions (before: 10 were enough at the start of the file).

This script re-implements those rules independently (Prep2, on top of the verifier's own simulator), checks the parity
with the engine as it is NOW (data/idx_dv only), and re-derives the main statistics of the audit under the new rules.

    python3 tools/research/audit/dynverif_stats_04_fixed_engine.py parity
    python3 tools/research/audit/dynverif_stats_04_fixed_engine.py stats 1 3 4 5 6 7
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dynverif_stats_ind as V  # noqa: E402

OldPrep = V.Prep
OldRaw = V.Raw


class Raw2(OldRaw):
    """The 'now' cost model of oprlib as it is after its modification: the yearly median is the one of the spread quoted
    at the OPEN of the minute, minutes without a recorded spread left out, and a minute (or a year) without a recorded
    spread gets a flat target_bps instead of being free.  (Before: median of the close spread over all the minutes, and
    a minute recorded with a zero spread cost nothing.)"""

    def __init__(self, sym="US100", cost="now", target_bps=0.50):
        super().__init__(sym, "hist" if cost == "now" else cost, target_bps)
        if cost == "now":
            ins = (self.mod >= V.OPEN) & (self.mod < V.CLOSE) & (self.so_rec > 0)
            med = pd.Series(self.so_rec[ins] / self.o[ins] * 1e4).groupby(self.year_bar[ins]).median()
            self.now_median_bp = med
            ymed = pd.Series(self.year_bar).map(med).values
            ok = (ymed > 0.05) & (self.so_rec > 0)
            f = np.where(ok, target_bps / np.where(ok, ymed, 1.0), 0.0)
            const = np.where(ok, 0.0, target_bps * 1e-4 * self.c)
            self.so, self.sc = self.so_rec * f + const, self.sc_rec * f + const
            self.zero_spread_session_bars = int(((self.mod >= V.OPEN) & (self.mod < V.CLOSE) & (self.so_rec <= 0) & (self.year_bar >= 2013)).sum())


class Prep2(OldPrep):
    """The rules of the engine after its modification (see the module docstring)."""

    def cash_mask(self):
        v = self.view
        return (v.lastpos[:, -1] >= 0) & (v.raw.flat > 0)                    # an exchange session with at least one bar

    def cash_close(self):
        v = self.view; raw = v.raw
        nd = len(raw.days)
        cut = np.where(raw.early, 780, V.CLOSE) - v.lo
        i_close = v.lastpos[np.arange(nd), cut - 1]
        return np.where(self.cash_mask(), V.g(v.c, i_close), np.nan)

    def prev_close(self):
        return pd.Series(self.cash_close()).ffill().shift(1).values

    def sigma(self, lookback=14):
        vi = self.vi
        x = self.mv[vi]
        ok = np.isfinite(x)
        cs = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(np.where(ok, x, 0.0), axis=0)])
        cn = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(ok, axis=0)])
        j = np.arange(len(vi))
        a = np.maximum(j - lookback, 0)
        s = cs[j] - cs[a]; n = cn[j] - cn[a]
        res = np.where(n >= lookback, s / lookback, np.nan)                  # every session of the window is required
        dn = self.view.raw.days_i[vi]
        oldest = np.full(len(vi), -10 ** 9, dtype=np.int64)
        oldest[lookback:] = dn[:-lookback]
        res[(dn - oldest) > 2 * lookback + 40] = np.nan                      # no stale window across a hole
        out = np.full(self.mv.shape, np.nan)
        out[vi] = res
        return out

    def exposure(self, target=0.02, cap=4.0, n=14):
        cl = self.cash_close()
        idx = np.flatnonzero(self.cash_mask() & np.isfinite(cl))
        c = cl[idx]
        r = c[1:] / c[:-1] - 1.0                                             # r[k] ends at cash session k + 1
        dn = self.view.raw.days_i[idx]
        sd = np.full(len(idx), np.nan)
        for j in range(n + 1, len(idx)):
            if dn[j] - dn[j - n - 1] <= 2 * (n + 1) + 40:
                sd[j] = np.std(r[j - 1 - n:j - 1], ddof=1)                   # the n returns that end at session j - 1
        lev = np.zeros(len(cl))
        lev[idx] = np.nan_to_num(np.minimum(cap, target / sd), nan=0.0)
        return lev


def own_run():
    raw = Raw2("US100", "now", 0.50)
    view = V.View(raw, V.OPEN)
    p = Prep2(view, anchor=570, first=600, step=30)
    sig = p.sigma(14)
    ub, lb = p.bands(sig, 1.0)
    tr = V.run(p, ub, lb, raw.period("ALL"))
    return raw, view, p, tr, p.exposure(0.02, 4.0, 14)


def parity():
    raw, view, p, tr, lev = own_run()
    nd = len(raw.days)
    s, n = V.day_sums(tr, nd)
    sys.path.insert(0, os.path.join(V.ROOT, "tools", "research"))
    import oprlib as L
    import oprdyn as Dn
    idx_dv = os.path.join(L.ROOT, "data", "idx_dv")
    assert os.path.basename(idx_dv) == "idx_dv"
    d = L.load("US100", idx_dir=idx_dv)
    assert int(d.ts[-1]) < V.HOLDOUT_TS
    dn = L.with_costs(d, "now", target_bps=0.50)
    S = Dn.Session(dn)
    ub, lb = S.noise_bands(14, 1.0)
    print(f"  session minutes of 2013-2023 recorded with a zero open spread: {raw.zero_spread_session_bars}; yearly median of the open spread, bp: "
          + ", ".join(f"{int(k)}: {v:.2f}" for k, v in raw.now_median_bp.items()))
    eng_med = L.session_spread_bps(d)
    print("  engine's session_spread_bps: " + ", ".join(f"{int(k)}: {v:.2f}" for k, v in eng_med.items()))
    for f in ("oprdyn.py", "oprlib.py"):
        st = os.stat(os.path.join(V.ROOT, "tools", "research", f))
        print(f"  {f}: {st.st_size} bytes, modified {pd.Timestamp(st.st_mtime, unit='s')}")
    print(f"  previous close: max |diff| {np.nanmax(np.abs(S.prev_close - p.prev_close())):.2e}; NaN pattern identical {np.array_equal(np.isnan(S.prev_close), np.isnan(p.prev_close()))}")
    elev = np.nan_to_num(np.minimum(4.0, 0.02 / S.daily_vol(14)), nan=0.0)
    print(f"  exposure: max |diff| {np.max(np.abs(elev - lev)):.2e}; sessions with a clean open but no exposure (not traded by the Expert Advisor rule): "
          f"{int((S.ok & (elev == 0) & raw.period('ALL')).sum())} in 2013-2023")
    for per, (a, b) in V.PERIODS.items():
        dm = dn.subset(a, b)
        etr = Dn.run_dyn(S, ub, lb, days_mask=dm, first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
        edr = Dn.daily_returns(etr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0)
        pf = Dn.perf(edr)
        i = np.flatnonzero(p.valid & raw.period(per))
        own = tr[(tr.date >= a) & (tr.date < b)]
        x = s[i] * lev[i]
        print(f"\n=== {per}\n  engine now: {len(etr)} trades, {etr['ret'].mean() * 1e4:+.2f} bp per trade, Sharpe {pf['sharpe']:.2f}, CAGR {pf['cagr']:.2f} %, maxDD {pf['dd']:.1f} %, days {pf['days']}")
        print(f"  own (new rules): {len(own)} trades, {own['ret'].mean() * 1e4:+.2f} bp per trade, Sharpe {V.sharpe(x):.2f}, days {len(i)}")
        # exits are compared through the returns: a trade closed on the last bar of a day whose data stop early carries the
        # minute of that bar in the engine and the nominal flat minute in the verifier's table
        ke = list(zip(etr["date"].dt.strftime("%Y-%m-%d"), etr["dir"].astype(int), etr["entry_min"].astype(int)))
        ko = list(zip(own["date"].dt.strftime("%Y-%m-%d"), own["dir"].astype(int), own["entry_min"].astype(int)))
        if ke == ko:
            lab = int((etr["exit_min"].values != own["exit_min"].values).sum())
            print(f"  identical trade lists (day, side, entry minute); max |ret diff| {np.max(np.abs(etr['ret'].values - own['ret'].values)):.2e}; exit-minute labels that differ: {lab} (engine reason 5 'data ended': {int((etr['reason'] == 5).sum())})")
        else:
            se, so = set(ke), set(ko)
            print(f"  DIFFERENT trade lists: only engine {len(se - so)}, only own {len(so - se)}: {sorted(se - so)[:8]} / {sorted(so - se)[:8]}")
        same_days = len(edr) == len(i) and (edr.index == raw.dates[i]).all()
        print(f"  daily returns: same days {same_days}; max |diff| {np.max(np.abs(edr.values - x)) if same_days else float('nan'):.2e}")
        # trades taken on a session without a known daily volatility (they count in 'bp per trade' but weigh nothing in the daily returns)
        z = etr[elev[etr["day_idx"].values] == 0]
        print(f"  engine trades on sessions with exposure 0: {len(z)}" + (f" ({sorted(set(z['date'].dt.strftime('%Y-%m-%d')))[:6]} ...)" if len(z) else ""))


def stats(want):
    import dynverif_stats_01_stats as S1
    V.Prep = Prep2                                    # every Prep built by the sections below follows the new rules
    V.Raw = Raw2
    B = S1.Base()
    print("VERIFIER'S OWN SIMULATOR UNDER THE RULES OF THE MODIFIED ENGINE (the 'auditor:' lines printed below are the numbers of the report, i.e. of the engine BEFORE its modification)")
    print(f"own simulator, new rules: {len(B.tr)} trades 2013-2023, " + ", ".join(
        f"{p} {int(B.n[B.idx[p]].sum())} trades {B.s[B.idx[p]].sum() / B.n[B.idx[p]].sum() * 1e4:+.2f} bp Sharpe {V.sharpe(B.dr(p).values):.2f}" for p in S1.PER))
    for k, f in (("1", S1.sec1), ("3", S1.sec3), ("4", S1.sec4), ("5", S1.sec5), ("6", S1.sec6), ("7", S1.sec7)):
        if k in want:
            f(B)


def placebo(part):
    """The verifier's own placebos (dynverif_stats_02_placebos.py) and extra checks (dynverif_stats_03_extra.py) under the new rules."""
    V.Prep = Prep2
    V.Raw = Raw2
    print("VERIFIER'S OWN SIMULATOR UNDER THE RULES OF THE MODIFIED ENGINE (reference lines quoting the auditor are those of the engine BEFORE its modification)")
    if part in ("a", "b", "c", "d"):
        import dynverif_stats_02_placebos as P
        {"a": P.part_a, "b": P.part_b, "c": P.part_c, "d": P.part_d}[part]()
    else:
        import dynverif_stats_03_extra as X
        {"g": X.part_g, "k": X.part_k, "m": X.part_m, "n": X.part_n}[part]()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        stats(sys.argv[2:] or ["1", "3", "4", "5", "6", "7"])
    elif len(sys.argv) > 2 and sys.argv[1] == "placebo":
        placebo(sys.argv[2])
    else:
        parity()
