"""Verifier step 3 - extra adversarial checks on the auditor's statistical report (US100, "now" costs, data/idx_dv only).

    python3 tools/research/audit/dynverif_stats_03_extra.py g|h|i|j|k

    g  operating characteristics of the holdout acceptance rule proposed in finding 1 (bootstrap), year-level check
    h  data holes of 2013 and missing bars at the decision marks: what they do to the sizing, the bands and the results
    i  a look-ahead planted in the SIZING: does the sign-randomised test of finding 2d see it?
    j  finding 4, top / bottom decile of the 60-cell grid on DESIGN -> VALID, with the verifier's own grid
    k  timing robustness not covered by the auditor: phase of the half-hour grid, execution delay, a full clock error
"""
import copy
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy import stats as sps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dynverif_stats_ind as V  # noqa: E402
import dynverif_stats_02_placebos as P  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
PER = ("DESIGN", "VALID", "ALL")


def fmt(st):
    return " | ".join(f"{per} {st[per][0]:.2f} {st[per][1]:+.2f} bp {st[per][2]}" for per in PER)


# ---------------------------------------------------------------------------------------------------------------------
def part_g():
    C = P.Ctx()
    i = C.idx["ALL"]
    x = C.s[i] * C.lev[i]
    n = len(x); T = 750
    print("(g) holdout acceptance rule of finding 1: 'a holdout Sharpe under about 0.45 would contradict the 2013-2023 estimate at the 5 % one-sided level' (750 sessions)")
    print(f"    2013-2023 sized daily returns: {n} days, Sharpe {V.sharpe(x):.3f}")
    # the estimate itself, resampled (10 000 histories of 2681 days)
    est = np.empty(10000)
    for a in range(0, 10000, 1000):
        ii = V.sb_indices(n, 10.0, 1000, n, 5150 + a)
        y = x[ii]; est[a:a + 1000] = y.mean(axis=1) / y.std(axis=1, ddof=1) * math.sqrt(252)

    def paths(series, seed):
        ii = V.sb_indices(n, 10.0, 10000, T, seed)
        y = series[ii]
        return y.mean(axis=1) / y.std(axis=1, ddof=1) * math.sqrt(252)

    same = paths(x, 91)
    print(f"    750-session paths drawn from the 2013-2023 days themselves: Sharpe mean {same.mean():.2f}, sd {same.std(ddof=1):.3f} (auditor's 0.49), 5th percentile {np.quantile(same, .05):.2f}; "
          f"P(Sharpe < 0.45) = {np.mean(same < 0.45) * 100:.1f} %")
    d = same - est
    print(f"    two-sample version (the 2013-2023 estimate is itself resampled, sd {est.std(ddof=1):.3f}): sd of (holdout - estimate) {d.std(ddof=1):.3f}; "
          f"P(holdout < estimate - 0.80) = {np.mean(d < -(1.2509 - 0.45)) * 100:.1f} %; 5th percentile of the difference {np.quantile(d, .05):+.2f} -> threshold {1.2509 + np.quantile(d, .05):.2f}")
    zero = paths(x - x.mean(), 92)
    print(f"    holdout with NO edge (same days, mean removed): Sharpe mean {zero.mean():+.2f}, sd {zero.std(ddof=1):.3f}; P(Sharpe >= 0.45) = {np.mean(zero >= 0.45) * 100:.1f} %, "
          f"P(Sharpe >= 0.34) = {np.mean(zero >= 0.34) * 100:.1f} %; 95th percentile {np.quantile(zero, .95):.2f}")
    xh = (C.s[i] - 2e-4 * C.n[i]) * C.lev[i]
    half = paths(xh, 93)
    print(f"    holdout with the edge halved (2 bp more cost per trade, Sharpe {V.sharpe(xh):.2f}): P(Sharpe >= 0.45) = {np.mean(half >= 0.45) * 100:.1f} %")
    for thr in (0.45, 0.80, 0.96):
        print(f"    threshold {thr:.2f}: passes with the full edge {np.mean(same >= thr) * 100:.0f} %, with half the edge {np.mean(half >= thr) * 100:.0f} %, with no edge {np.mean(zero >= thr) * 100:.1f} %")
    # year level
    dr = pd.Series(x, index=C.raw.dates[i])
    yr = dr.groupby(dr.index.year).apply(lambda r: np.prod(1 + r.values) - 1)
    print("    calendar years of the history, spec sizing, %: " + " | ".join(f"{int(y)} {v * 100:+.1f}" for y, v in yr.items()))
    for p_ in (0.089, 0.093):
        print(f"    if a year loses with probability {p_:.3f} (bootstrap), P(at least 2 losing years out of 11) = {sps.binom.sf(1, 11, p_):.2f}")
    print(f"    years at or below +3 %: {int((yr <= 0.03).sum())} of {len(yr)}")


# ---------------------------------------------------------------------------------------------------------------------
def part_h():
    C = P.Ctx()
    raw, p = C.raw, C.p
    vi = p.vi
    dts = raw.dates[vi]
    in_per = (dts >= "2013-01-01")
    gap = np.r_[0, (dts[1:] - dts[:-1]).days]
    big = np.flatnonzero((gap > 5) & in_per)
    print("(h) data holes and missing decision bars")
    print("    gaps of more than 5 calendar days between two consecutive valid sessions, 2013-2023: "
          + "; ".join(f"{dts[j - 1].date()} -> {dts[j].date()} ({gap[j]} days)" for j in big))
    pc = p.prev_close()
    lev = C.lev
    for j in big:
        d = vi[j]
        tr_day = C.tr[C.tr["day"] == d]
        print(f"    first session after the hole, {dts[j].date()}: open {p.O[d]:.1f}, 'previous close' {pc[d]:.1f} ({(p.O[d] / pc[d] - 1) * 100:+.2f} %), "
              f"bands at 10:00: {C.lb[d, 0]:.1f} .. {C.ub[d, 0]:.1f} (width {(C.ub[d, 0] / C.lb[d, 0] - 1) * 100:.2f} % against {(C.ub[vi[j - 1], 0] / C.lb[vi[j - 1], 0] - 1) * 100:.2f} % the session before), trades that day {len(tr_day)}")
        print("      exposure before / after: " + " ".join(f"{dts[k].strftime('%m-%d')}:{lev[vi[k]]:.2f}" for k in range(max(j - 3, 0), min(j + 18, len(vi)))))
    # sessions whose sizing window contains a multi-day 'daily' return
    affected = np.zeros(len(vi), bool)
    for j in big:
        affected[j:j + 16] = True
    aff_days = np.zeros(C.nd, bool); aff_days[vi[affected]] = True
    print(f"    sessions within 15 sessions after such a hole: {int((affected & in_per).sum())}; mean exposure there {lev[vi[affected & in_per]].mean():.2f} against {lev[vi[~affected & in_per & (dts.year == 2013)]].mean():.2f} in the rest of 2013")
    for per in PER:
        i = C.idx[per]; m = ~aff_days[i]
        print(f"    {per}: Sharpe {V.sharpe(C.s[i] * lev[i]):.3f}; without those sessions {V.sharpe((C.s[i] * lev[i])[m]):.3f} ({int((~m).sum())} sessions removed)")
    # missing minute bars and skipped decision marks
    flat = raw.flat
    should = p.tradable[:, None] & (p.marks[None, :] < flat[:, None]) & C.mask[:, None]
    no_mark = should & (p.i_mark < 0)
    skipped = should & ~p.nmark_ok
    v = C.view
    nb = np.bincount(v.dayid, minlength=C.nd)
    exp_bars = np.where(flat > 0, flat - 570 + 1, 0)
    rows = []
    for y in range(2013, 2024):
        m = (raw.year == y) & p.valid & ~raw.early
        sh = should[m]
        rows.append(f"{y}: sessions {int(m.sum())}, minute bars present {nb[m].sum() / exp_bars[m].sum() * 100:.1f} %, decision marks {int(sh.sum())}, "
                    f"skipped because the bar of the mark does not exist {int(no_mark[m].sum())} ({no_mark[m].sum() / max(sh.sum(), 1) * 100:.2f} %), skipped in total {int(skipped[m].sum())}")
    print("    per year:\n      " + "\n      ".join(rows))
    # were positions open when a mark was skipped?
    tr = C.tr
    kin = tr["kin"].values; kout = np.where(tr["kout"].values >= 0, tr["kout"].values, len(p.marks))
    open_skip = 0
    for d_, a, b in zip(tr["day"].values, kin, kout):
        open_skip += int(skipped[d_, a + 1:b].sum())
    print(f"    decision marks skipped while a position was open (an exit test that the backtest could not make): {open_skip} over {len(tr)} trades")
    # results without the two years with the thinnest data
    dts_all = raw.dates
    for name, a, b in (("2013 only", "2013-01-01", "2014-01-01"), ("2013-2014", "2013-01-01", "2015-01-01"), ("2015-2019", "2015-01-01", "2020-01-01"), ("2015-2023", "2015-01-01", "2024-01-01")):
        i = np.flatnonzero(p.valid & (dts_all >= a) & (dts_all < b))
        nt = C.n[i].sum()
        print(f"    {name}: {len(i)} sessions, {int(nt)} trades, {C.s[i].sum() / nt * 1e4:+.2f} bp per trade, Sharpe {V.sharpe(C.s[i] * lev[i]):.2f}")


# ---------------------------------------------------------------------------------------------------------------------
def part_i(n_draw=150):
    C = P.Ctx()
    G = P.Synth(C)
    vi = C.p.vi

    def peeked(lev):
        out = lev.copy()
        out[vi[:-1]] = lev[vi[1:]]                 # the exposure of the NEXT session: its 14-day window ends with today's close
        return out

    print("(i) a look-ahead planted in the sizing only (today's exposure = min(4, 2 % / sd of the 14 daily returns that END WITH TODAY'S close))")
    real = C.stats(C.s, C.n); pk = C.stats(C.s, C.n, peeked(C.lev))
    print("    real data, causal sizing : " + fmt(real))
    print("    real data, peeking sizing: " + fmt(pk) + "   (bp per trade is unlevered, so it cannot change)")
    rng = np.random.default_rng(777)
    res = {k: {per: ([], [], []) for per in PER} for k in ("causal", "peek")}
    for _ in range(n_draw):
        p2 = C.p.rebind(G.draw(rng))
        sg = p2.sigma(14); ub, lb = p2.bands(sg, 1.0)
        s, n = V.day_sums(V.run(p2, ub, lb, C.mask), C.nd)
        lev = p2.exposure(0.02, 4.0, 14)
        for k, lv in (("causal", lev), ("peek", peeked(lev))):
            for per, i in C.idx.items():
                x = s[i] * lv[i]
                res[k][per][0].append(V.sharpe(x)); res[k][per][1].append(x.mean() * 1e4); res[k][per][2].append(s[i].sum() / n[i].sum() * 1e4)
    for k in ("causal", "peek"):
        print(f"    sign-randomised histories ({n_draw}), {k:<6s} sizing: " + " | ".join(
            f"{per} bp per trade {np.mean(res[k][per][2]):+.3f}, sized mean {np.mean(res[k][per][1]):+.3f} bp/day (se {np.std(res[k][per][1], ddof=1) / math.sqrt(n_draw):.3f}), Sharpe {np.mean(res[k][per][0]):+.2f}"
            for per in PER))


# ---------------------------------------------------------------------------------------------------------------------
def part_j():
    C = P.Ctx()
    view = C.view
    rows = []
    for step, p in ((30, C.p), (15, V.Prep(view, 570, 600, 15)), (60, V.Prep(view, 570, 600, 60))):
        for lb_ in (7, 14, 30, 60):
            sg = p.sigma(lb_)
            for vm in (0.5, 0.75, 1.0, 1.25, 1.5):
                ub, lb = p.bands(sg, vm)
                st = C.stats(*V.day_sums(V.run(p, ub, lb, C.mask), C.nd))
                rows.append(dict(lookback=lb_, vm=vm, step=step, DESIGN=st["DESIGN"][0], VALID=st["VALID"][0], ALL=st["ALL"][0]))
    g = pd.DataFrame(rows).sort_values("DESIGN", ascending=False).reset_index(drop=True)
    print("(j) own 60-cell grid (lookback 7/14/30/60 x multiplier 0.5..1.5 x step 15/30/60), paper exits")
    print(f"    top 6 cells on DESIGN: DESIGN {g.DESIGN[:6].mean():.2f} -> VALID {g.VALID[:6].mean():.2f}; bottom 6: DESIGN {g.DESIGN[-6:].mean():.2f} -> VALID {g.VALID[-6:].mean():.2f}"
          "   (auditor: top 10 % average 1.32 on VALID, bottom 10 % 1.50)")
    print(f"    Spearman DESIGN / VALID {sps.spearmanr(g.DESIGN, g.VALID)[0]:+.2f}; VALID Sharpe over the 60 cells: {g.VALID.min():.2f} .. {g.VALID.max():.2f}, mean {g.VALID.mean():.2f}, sd {g.VALID.std(ddof=1):.3f}; "
          f"paper cell on VALID {float(g[(g.lookback == 14) & (g.vm == 1.0) & (g.step == 30)].VALID.iloc[0]):.2f} = rank {int((g.VALID > float(g[(g.lookback == 14) & (g.vm == 1.0) & (g.step == 30)].VALID.iloc[0])).sum()) + 1}/60")
    by = g.groupby("step")[["DESIGN", "VALID", "ALL"]].mean()
    print("    mean Sharpe by step: " + " | ".join(f"step {int(k)}: D {r.DESIGN:.2f} V {r.VALID:.2f} A {r.ALL:.2f}" for k, r in by.iterrows()))
    by = g.groupby("vm")[["DESIGN", "VALID", "ALL"]].mean()
    print("    mean Sharpe by multiplier: " + " | ".join(f"{k}: D {r.DESIGN:.2f} V {r.VALID:.2f} A {r.ALL:.2f}" for k, r in by.iterrows()))
    by = g.groupby("lookback")[["DESIGN", "VALID", "ALL"]].mean()
    print("    mean Sharpe by lookback: " + " | ".join(f"{int(k)}: D {r.DESIGN:.2f} V {r.VALID:.2f} A {r.ALL:.2f}" for k, r in by.iterrows()))


# ---------------------------------------------------------------------------------------------------------------------
class ShiftPrep(V.Prep):
    """Prep for a robot whose clock is early by `shift` minutes: its 'cash close' is its own 15:59."""
    shift = 60

    def cash_close(self):
        v = self.view; raw = v.raw; nd = len(raw.days)
        col = np.where(raw.early, 780, 960) - self.shift - v.lo - 1
        i_close = v.lastpos[np.arange(nd), col]
        i_close = np.where(i_close >= self.i_first, i_close, -1)
        return np.where(self.valid, V.g(v.c, i_close), np.nan)


def part_k():
    C = P.Ctx(lo=510)
    raw, view = C.raw, C.view
    real = C.stats(C.s, C.n)
    print("(k) timing robustness (own simulator).  Sharpe, bp per trade, trades")
    print("    paper: " + fmt(real))
    print("  phase of the decision grid (real 09:30 anchor, every 30 minutes, first decision at ...):")
    for first in (585, 590, 595, 600, 605, 610, 615, 620, 625):
        pp = V.Prep(view, anchor=570, first=first, step=30)
        ub, lb = pp.bands(pp.sigma(14), 1.0)
        st = C.stats(*V.day_sums(V.run(pp, ub, lb, C.mask), C.nd))
        print(f"    first {first // 60:02d}:{first % 60:02d}: " + fmt(st))
    print("  execution delay (decision unchanged, every fill taken at the open of the bar `delay` minutes after the mark; the 15:59 close is unchanged):")
    mk = C.p.marks - view.lo
    for delay in (0, 1, 2, 3, 5, 10):
        p2 = C.p.rebind(view)
        im = view.nextpos[:, np.minimum(mk + delay, view.n - 1)]
        p2.nmark_ok = C.p.nmark_ok & (im >= 0)
        p2.i_mark = im
        p2.refresh()
        st = C.stats(*V.day_sums(V.run(p2, C.ub, C.lb, C.mask), C.nd))
        print(f"    delay {delay:2d} min: " + fmt(st))
    print("  a full clock error (anchor, decision marks, end-of-day close, previous close and sizing all early by the same amount):")
    for shift in (30, 60):
        raw2 = copy.copy(raw)
        raw2.flat = np.where(raw.flat > 0, raw.flat - shift, -1)
        view2 = V.View(raw2, 510)
        ShiftPrep.shift = shift
        pa = ShiftPrep(view2, anchor=570 - shift, first=600 - shift, step=30, last_entry=960 - shift, real_valid=C.p.valid)
        ub, lb = pa.bands(pa.sigma(14), 1.0)
        tr = V.run(pa, ub, lb, C.mask)
        s, n = V.day_sums(tr, C.nd)
        st = C.stats(s, n, pa.exposure(0.02, 4.0, 14))
        print(f"    clock early by {shift} min (anchor {(570 - shift) // 60:02d}:{(570 - shift) % 60:02d} New York, flat at {(959 - shift) // 60:02d}:{(959 - shift) % 60:02d}): " + fmt(st)
              + f"   last exit minute seen {int(tr['exit_min'].max())}")
    print("    auditor's fake-anchor model (flat time left at 15:59): 08:30 ALL 0.74, 09:00 ALL 0.71")


def part_m():
    """Details behind part k: identity of the clock-shift path, days covered, where the cost of a one-minute delay sits."""
    C = P.Ctx(lo=510)
    raw, view = C.raw, C.view
    print("(m) details of the timing checks")
    for shift in (0, 30, 60):
        raw2 = copy.copy(raw)
        raw2.flat = np.where(raw.flat > 0, raw.flat - shift, -1)
        view2 = V.View(raw2, 510)
        ShiftPrep.shift = shift
        pa = ShiftPrep(view2, anchor=570 - shift, first=600 - shift, step=30, last_entry=960 - shift, real_valid=C.p.valid)
        ub, lb = pa.bands(pa.sigma(14), 1.0)
        s, n = V.day_sums(V.run(pa, ub, lb, C.mask), C.nd)
        st = C.stats(s, n, pa.exposure(0.02, 4.0, 14))
        print(f"    clock early by {shift:2d} min: " + fmt(st) + " | tradable days " + " / ".join(str(int((pa.tradable & raw.period(per)).sum())) for per in PER)
              + " (paper " + " / ".join(str(int((C.p.tradable & raw.period(per)).sum())) for per in PER) + ")")
    # phases: summary
    ph = {}
    for first in (585, 590, 595, 600, 605, 610, 615, 620, 625):
        pp = V.Prep(view, anchor=570, first=first, step=30)
        ub, lb = pp.bands(pp.sigma(14), 1.0)
        ph[first] = C.stats(*V.day_sums(V.run(pp, ub, lb, C.mask), C.nd))
    for per in PER:
        oth = np.array([ph[f][per][0] for f in ph if f != 600]); obp = np.array([ph[f][per][1] for f in ph if f != 600])
        print(f"    grid phase, {per}: paper 10:00 Sharpe {ph[600][per][0]:.2f}, {ph[600][per][1]:+.2f} bp; the 8 other phases: Sharpe {oth.min():.2f} .. {oth.max():.2f}, mean {oth.mean():.2f}; "
              f"bp {obp.min():+.2f} .. {obp.max():+.2f}, mean {obp.mean():+.2f}; rank of the paper phase {int((oth > ph[600][per][0]).sum()) + 1}/9")
    # one-minute delay, trade by trade
    mk = C.p.marks - view.lo
    p1 = C.p.rebind(view)
    im = view.nextpos[:, np.minimum(mk + 1, view.n - 1)]
    p1.nmark_ok = C.p.nmark_ok & (im >= 0); p1.i_mark = im; p1.refresh()
    t0 = C.tr; t1 = V.run(p1, C.ub, C.lb, C.mask)
    assert len(t0) == len(t1) and (t0["day"].values == t1["day"].values).all() and (t0["dir"].values == t1["dir"].values).all() and (t0["kin"].values == t1["kin"].values).all()
    d = t0["dir"].values
    leg_in = d * (t1["bid_in"].values / t0["bid_in"].values - 1) * 1e4          # move of the entry minute in the trade's direction (lost by a late entry)
    leg_out = d * (t1["bid_out"].values / t0["bid_out"].values - 1) * 1e4       # move of the exit minute in the trade's direction (gained by a late exit)
    diff = (t1["ret"].values - t0["ret"].values) * 1e4
    trail = t0["kout"].values >= 0

    def ts(x):
        return f"{x.mean():+.2f} bp (t {x.mean() / x.std(ddof=1) * math.sqrt(len(x)):+.2f}, n {len(x)})"

    print(f"    one-minute delay, all trades: change of the net return {ts(diff)}; entry minute in the trade's direction {ts(leg_in)}; exit minute, trailing exits only {ts(leg_out[trail])}")
    yr = t0["date"].dt.year.values
    print("    change per year (bp per trade): " + " | ".join(f"{y} {diff[yr == y].mean():+.2f}" for y in range(2013, 2024)))
    for per in PER:
        a, b = V.PERIODS[per]
        m = (t0["date"].values >= np.datetime64(a)) & (t0["date"].values < np.datetime64(b))
        print(f"    {per}: change {ts(diff[m])}; entry leg {ts(leg_in[m])}; exit leg (trailing) {ts(leg_out[m & trail])}")
    e10 = t0["entry_min"].values == 600
    print(f"    entries at 10:00: entry minute {ts(leg_in[e10])}; later entries {ts(leg_in[~e10])}")
    print(f"    longs: entry minute {ts(leg_in[d == 1])}; shorts {ts(leg_in[d == -1])}")
    # the same minute for marks WITHOUT a signal (is it the signal or the clock?): move of the minute of the mark in the direction of the last 30 minutes
    v = view
    cm = V.g(v.c, C.p.i_prev); om = V.g(v.o, C.p.i_mark); o1 = V.g(v.o, im)
    k0 = (C.p.marks[0] - 30 - view.lo)
    prev30 = V.g(v.c, view.lastpos[:, np.maximum(mk - 31, 0)])
    sgn = np.sign(cm - prev30)
    mv = sgn * (o1 / om - 1) * 1e4
    ok = C.p.nmark_ok & C.p.tradable[:, None] & C.mask[:, None] & np.isfinite(mv) & (sgn != 0)
    x = mv[ok]
    print(f"    every decision mark, signal or not: move of the minute after the mark in the direction of the previous 30 minutes {ts(x)}")


def part_n():
    """One-minute continuation after the mark, year by year, and the paper result on sub-periods with and without a one-minute delay."""
    C = P.Ctx()
    raw, view = C.raw, C.view
    mk = C.p.marks - view.lo
    p1 = C.p.rebind(view)
    im = view.nextpos[:, np.minimum(mk + 1, view.n - 1)]
    p1.nmark_ok = C.p.nmark_ok & (im >= 0); p1.i_mark = im; p1.refresh()
    t0 = C.tr; t1 = V.run(p1, C.ub, C.lb, C.mask)
    s1, n1 = V.day_sums(t1, C.nd)
    v = view
    cm = V.g(v.c, C.p.i_prev); om = V.g(v.o, C.p.i_mark); o1 = V.g(v.o, im)
    prev30 = V.g(v.c, view.lastpos[:, np.maximum(mk - 31, 0)])
    sgn = np.sign(cm - prev30)
    mv = sgn * (o1 / om - 1) * 1e4
    ok = C.p.nmark_ok & C.p.tradable[:, None] & C.mask[:, None] & np.isfinite(mv) & (sgn != 0)
    print("(n) the minute after a decision mark, year by year")
    d = t0["dir"].values
    leg_in = d * (t1["bid_in"].values / t0["bid_in"].values - 1) * 1e4
    yr_t = t0["date"].dt.year.values
    rec = raw.recorded_median_bp
    for y in range(2013, 2024):
        m = ok & (raw.year == y)[:, None]
        x = mv[m]; li = leg_in[yr_t == y]
        i = np.flatnonzero(C.p.valid & (raw.year == y))
        print(f"    {y}: recorded median spread {rec.get(y, float('nan')):.2f} bp | all marks, minute after the mark in the direction of the last 30 minutes {x.mean():+.2f} bp (t {x.mean() / x.std(ddof=1) * math.sqrt(len(x)):+.2f}) | "
              f"entries: {li.mean():+.2f} bp (t {li.mean() / li.std(ddof=1) * math.sqrt(len(li)):+.2f}, n {len(li)}) | Sharpe of the year {V.sharpe(C.s[i] * C.lev[i]):.2f}, with a one-minute delay {V.sharpe(s1[i] * C.lev[i]):.2f}")
    dts = raw.dates
    for name, a, b in (("2013-2015", "2013-01-01", "2016-01-01"), ("2016-2019", "2016-01-01", "2020-01-01"), ("2016-2023", "2016-01-01", "2024-01-01"), ("2013-2019", "2013-01-01", "2020-01-01"),
                       ("2020-2023", "2020-01-01", "2024-01-01"), ("2013-2023", "2013-01-01", "2024-01-01")):
        i = np.flatnonzero(C.p.valid & (dts >= a) & (dts < b))
        mt = (t0["date"].values >= np.datetime64(a)) & (t0["date"].values < np.datetime64(b))
        df = (t1["ret"].values - t0["ret"].values)[mt] * 1e4
        print(f"    {name}: {int(C.n[i].sum())} trades | no delay {C.s[i].sum() / C.n[i].sum() * 1e4:+.2f} bp, Sharpe {V.sharpe(C.s[i] * C.lev[i]):.2f} | one-minute delay {s1[i].sum() / n1[i].sum() * 1e4:+.2f} bp, Sharpe {V.sharpe(s1[i] * C.lev[i]):.2f} | "
              f"paired change {df.mean():+.2f} bp (t {df.mean() / df.std(ddof=1) * math.sqrt(len(df)):+.2f})")
    print("    derived ratios: clock early by 60 min keeps {:.0f} % of the 2013-2023 Sharpe (0.33 / 1.25), by 30 min {:.0f} % (0.62 / 1.25); auditor's 08:30 fake anchor {:.0f} % (0.74 / 1.25)".format(
        0.33 / 1.25 * 100, 0.62 / 1.25 * 100, 0.74 / 1.25 * 100))


def part_o():
    """The one-minute delay again, this time through the ENGINE (oprdyn.run_dyn, called as in the task statement, data/idx_dv only):
    the open and the open spread of every decision bar are replaced IN MEMORY by those of the next bar of the same session."""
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
    v = S.v
    o0, so0, mod = v["o"], v["so"], v["mod"]
    is_mark = (mod >= 600) & (mod < 960) & ((mod - 600) % 30 == 0)
    nxt_same_day = np.r_[mod[1:] > mod[:-1], False]                      # the next bar belongs to the same session
    sel = np.flatnonzero(is_mark & nxt_same_day)
    o1 = o0.copy(); so1 = so0.copy()
    o1[sel] = o0[sel + 1]; so1[sel] = so0[sel + 1]
    print("(o) one-minute delay through the engine's own run_dyn (fills of the decision bars taken at the open of the next bar)")
    print(f"    decision bars changed: {len(sel)}; next bar is the following minute for {np.mean(mod[sel + 1] == mod[sel] + 1) * 100:.1f} % of them")
    for name, a, b in (("DESIGN 2013-2019", "2013-01-01", "2020-01-01"), ("VALID 2020-2023", "2020-01-01", "2024-01-01"), ("2013-2023", "2013-01-01", "2024-01-01"),
                       ("2013-2015", "2013-01-01", "2016-01-01"), ("2016-2023", "2016-01-01", "2024-01-01")):
        dm = dn.subset(a, b)
        out = []
        for tag, oo, ss in (("no delay", o0, so0), ("one minute", o1, so1)):
            v["o"] = oo; v["so"] = ss
            try:
                tr = Dn.run_dyn(S, ub, lb, days_mask=dm, first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
            finally:
                v["o"] = o0; v["so"] = so0
            dr = Dn.daily_returns(tr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0)
            out.append(f"{tag}: {len(tr)} trades {tr['ret'].mean() * 1e4:+.2f} bp Sharpe {Dn.perf(dr)['sharpe']:.2f}")
        print(f"    {name}: " + " | ".join(out))


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "g"
    {"g": part_g, "h": part_h, "i": part_i, "j": part_j, "k": part_k, "m": part_m, "n": part_n, "o": part_o}[part]()
