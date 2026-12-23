"""dynexec 08 - what the Expert Advisor will compute, against what oprdyn computes.

A. sigma(t) read on M5 closes (close of the last completed M5 bar before the mark, sessions of the past) against the
   engine's sigma (M1 closes, forward filled) at the decision columns;
B. early-close sessions: the engine cuts them at 13:00 (the CFD goes on until 13:15); effect of an EA that does not cut
   (sigma of the 14 following sessions after 13:00, previous close of the next session);
C. the whole "EA configuration" (decision on the first bar of the new M5 bar, band of minute M-1, anchored average of
   the completed M5 bars) against oprdyn, then with execution costs added;
D. the same rows on 2015-2019 only (2013-2014 are full of holes, see dynexec_06).

    python3 tools/research/audit/dynexec_08_ea_parity.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E
import oprdyn as Dn

ctx = E.Ctx()
S = ctx.S
d = ctx.dn
base = ctx.oprdyn()
D = E.Dense(ctx, "open", end=E.SESS_END)
marks = np.arange(E.FIRST, E.SESS_END, E.STEP)
okidx = np.flatnonzero(S.ok)

# ---- A / B: closes read like an EA
def last_close_before(di, M, cut):
    lim = M - 570
    if cut and d.flatcap[di] < 900:
        lim = min(lim, int(d.flatcap[di]) + 5 - 570)             # nothing after the early cash close
    k = np.flatnonzero(D.has[di, :lim])
    return D.c[di, k[-1]] if len(k) else np.nan


def sigma_marks(cut):
    A = np.full((len(okidx), len(marks)), np.nan)
    for j, di in enumerate(okidx):
        for q, M in enumerate(marks):
            A[j, q] = abs(last_close_before(di, M, cut) / S.O[di] - 1.0)
    sg = pd.DataFrame(A).rolling(14, min_periods=10).mean().shift(1).values
    return sg


eng = ctx.sg[okidx][:, marks - 1 - 570]
sg_cut = sigma_marks(True)
both = ~np.isnan(eng) & ~np.isnan(sg_cut)
print("A. sigma at the 12 marks, 'close of the last completed M5 bar' against the engine (M1 closes, forward filled)")
print(f"   sessions x marks compared: {int(both.sum())}; max |difference|: {np.nanmax(np.abs(eng - sg_cut)):.3g}; NaN pattern identical: {bool((np.isnan(eng) == np.isnan(sg_cut)).all())}")

sg_nocut = sigma_marks(False)
diff = np.abs(sg_nocut - eng) / eng
m2013 = ctx.mask_all[okidx]
print("\nB. early closes not cut at 13:00 (the EA reads the CFD bars of 13:00-13:15)")
print(f"   sessions x marks whose sigma changes: {int((diff[m2013] > 1e-12).sum())} of {int((~np.isnan(diff[m2013])).sum())}; "
      f"largest relative change {np.nanmax(diff[m2013]) * 100:.2f} %, mean of the changed ones {np.nanmean(diff[m2013][diff[m2013] > 1e-12]) * 100:.3f} %")
# bands with the uncut closes: sigma + previous close
last_cut = S.close.copy()
last_nocut = last_cut.copy()
for di in okidx:
    if d.flatcap[di] < 900:
        last_nocut[di] = last_close_before(di, 960, False)
pc_nocut = pd.Series(last_nocut).ffill().shift(1).values
chg_pc = np.flatnonzero(S.ok & ctx.mask_all & (np.abs(pc_nocut - S.prev_close) > 0))
print(f"   sessions whose previous close changes: {len(chg_pc)}; largest change {np.max(np.abs(pc_nocut[chg_pc] / S.prev_close[chg_pc] - 1)) * 1e4:.1f} bp")
UB2 = np.full(ctx.UB.shape, np.nan); LB2 = np.full(ctx.LB.shape, np.nan)
hi = np.fmax(S.O, pc_nocut); lo = np.fmin(S.O, pc_nocut)
for q, M in enumerate(marks):
    col = np.full(ctx.nd, np.nan); col[okidx] = sg_nocut[:, q]
    UB2[:, M - 1 - 570] = hi * (1.0 + col); LB2[:, M - 1 - 570] = lo * (1.0 - col)
b1 = ctx.run(band_mode=1)
nocut = ctx.run(band_mode=1, UB=UB2, LB=LB2)
k0 = set(map(tuple, b1[["day_idx", "dir", "entry_min", "exit_min"]].values.tolist()))
k1 = set(map(tuple, nocut[["day_idx", "dir", "entry_min", "exit_min"]].values.tolist()))
print(f"   trades: {len(b1)} with the cut, {len(nocut)} without; only with the cut {len(k0 - k1)}, only without {len(k1 - k0)}")
print(E.table([ctx.row("engine (early closes cut at 13:00)", b1), ctx.row("early closes not cut", nocut)]))

# ---- C
print("\nC. EA configuration: first bar of the new M5 bar, band of minute M-1, anchored average of the completed M5 bars")
EA = dict(mark_mode=1, band_mode=1, avg_mode=1)
ea = ctx.run(**EA)
kb = set(map(tuple, base[["day_idx", "dir", "entry_min", "exit_min"]].values.tolist()))
ke = set(map(tuple, ea[["day_idx", "dir", "entry_min", "exit_min"]].values.tolist()))
print(f"   trades: oprdyn {len(base)}, EA configuration {len(ea)}; identical {len(kb & ke)} ({100 * len(kb & ke) / len(base):.1f} % of oprdyn's), "
      f"only oprdyn {len(kb - ke)}, only EA {len(ke - kb)}")
c10 = E.Ctx(target_bps=1.0, raw=ctx.raw)
scen = [
    ("oprdyn paper run", base, ctx),
    ("EA configuration, no extra cost", ea, ctx),
    ("EA + 0.25 bp slippage per fill", ctx.run(slip_bps=0.25, **EA), ctx),
    ("EA + 0.5 bp slippage per fill", ctx.run(slip_bps=0.5, **EA), ctx),
    ("EA + 0.25 bp + worst spread of 5 minutes", ctx.run(slip_bps=0.25, spread="max5", **EA), ctx),
    ("EA + spread 1.0 bp + 0.25 bp slippage", c10.run(slip_bps=0.25, **EA), c10),
    ("EA + spread 1.0 bp + 0.5 bp slippage", c10.run(slip_bps=0.5, **EA), c10),
    ("EA + fills one minute late (close too)", ctx.run(delay=1, delay_flat=1, **EA), ctx),
    ("EA + quarter of the adverse range (15 s)", ctx.run(fill_mode=1, **EA), ctx),
]
print(E.table([c.row(label, t) for label, t, c in scen]))

# ---- D
print("\nD. the same on 2015-2019 only and 2013-2014 only (design years with / without the holes)")


def sub(c, t, a, b):
    m = c.dn.subset(a, b)
    s = t[(t["date"] >= a) & (t["date"] < b)]
    dr = Dn.daily_returns(t, c.S, "vol", days_mask=m, target=0.02, max_lev=4.0)
    return len(s), s["ret"].mean() * 1e4, dr.mean() / dr.std() * np.sqrt(252)


print(f"   {'variant':42} {'2013-14 n':>9} {'bp':>6} {'Sharpe':>6}   {'2015-19 n':>9} {'bp':>6} {'Sharpe':>6}   {'2020-23 n':>9} {'bp':>6} {'Sharpe':>6}")
for label, t, c in scen:
    a = sub(c, t, "2013-01-01", "2015-01-01"); b = sub(c, t, "2015-01-01", "2020-01-01"); v = sub(c, t, "2020-01-01", "2024-01-01")
    print(f"   {label:42} {a[0]:9d} {a[1]:6.2f} {a[2]:6.2f}   {b[0]:9d} {b[1]:6.2f} {b[2]:6.2f}   {v[0]:9d} {v[1]:6.2f} {v[2]:6.2f}")

# ---- E. what the exchange calendar is worth: the same engine without holidays and early closes (weekends only)
print("\nE. an EA without the exchange calendar (holidays traded like any day, early closes held until 15:59)")
import oprlib as L
d_nc = L.load("US100", idx_dir=E.IDX_DV, calendar=False)
assert pd.Timestamp(int(d_nc.ts[-1]), unit="s") < E.HOLDOUT_START
d_nc.set_calendar([])                                   # weekends removed, nothing else
cx = E.Ctx(raw=d_nc)
t_nc = cx.oprdyn()
hol = set()
early = set()
for y in range(2013, 2024):
    hol |= set(pd.Timestamp(x).normalize() for x in L.us_holidays(y))
    early |= set(pd.Timestamp(k).normalize() for k in L.us_early_closes(y))
on_hol = t_nc[t_nc["date"].isin(hol)]
on_early = t_nc[t_nc["date"].isin(early)]
base_early = base[base["date"].isin(early)]
n_hol_sessions = int((cx.S.ok & cx.mask_all & cx.days.isin(list(hol))).sum())
print(f"   holidays that become 'valid sessions' (the CFD quotes from 09:30): {n_hol_sessions} of {len([h for h in hol if h.dayofweek < 5])} weekday holidays 2013-2023")
print(f"   trades on holidays: {len(on_hol)}, mean {on_hol['ret'].mean() * 1e4:+.2f} bp, sum {on_hol['ret'].sum() * 1e4:+.0f} bp; exit reasons {on_hol['reason'].value_counts().sort_index().to_dict()}")
print(f"   trades on early-close days: {len(on_early)} (with the calendar {len(base_early)}), sum {on_early['ret'].sum() * 1e4:+.0f} bp (with the calendar {base_early['ret'].sum() * 1e4:+.0f} bp); "
      f"exit reasons {on_early['reason'].value_counts().sort_index().to_dict()}")
kb = set(map(tuple, base[["date", "dir", "entry_min", "exit_min"]].astype({"date": "int64"}).values.tolist()))
kn = set(map(tuple, t_nc[["date", "dir", "entry_min", "exit_min"]].astype({"date": "int64"}).values.tolist()))
hd = sorted(cx.days[cx.S.ok & cx.mask_all & cx.days.isin(list(hol))])
print("   by holiday (month-day -> sessions):", pd.Series([f"{x.month:02d}" for x in hd]).value_counts().sort_index().to_dict())
nb = (cx.view()["i1"] - cx.view()["i0"])[cx.S.ok & cx.mask_all & cx.days.isin(list(hol))]
print(f"   minute bars 09:30-15:59 on those holiday sessions: median {int(np.median(nb))}, min {int(nb.min())}, max {int(nb.max())}")
print(f"   trades: with the calendar {len(base)}, without {len(t_nc)}; common {len(kb & kn)}, only with the calendar {len(kb - kn)}, only without {len(kn - kb)}")
print(E.table([ctx.row("with the exchange calendar (oprdyn)", base), cx.row("without (weekends only)", t_nc)]))
