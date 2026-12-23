"""dynexec 01 - late execution: fills at the open of bar M+1 / M+2 instead of bar M.

The decisions are unchanged (they only use bars before the mark and the position, and the delay is shorter than the
30 minutes between two marks), so the trade list is the same and only the fill prices move.
Two readings of "late": the session close (15:59, 12:55 on early closes) stays on time, or is late as well (the bars of
16:00 / 16:01 are then read from the full minute data).

    python3 tools/research/audit/dynexec_01_delay.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E

ctx = E.Ctx()
base = ctx.run()
rows = [ctx.row("baseline (fill at the open of bar M)", base)]
runs = {}
for k in (1, 2):
    for close_too in (0, 1):
        tr = ctx.run(delay=k, delay_flat=close_too)
        runs[(k, close_too)] = tr
        rows.append(ctx.row(f"fill at M+{k}, session close {'late too' if close_too else 'on time'}", tr))
print(E.table(rows))

print("\nWhere the difference comes from (bp of the entry price, mean over the trades; + = the late fill is worse)")
print("  period  variant                    entries   trail exits   session close   total    paired t of the total")
for (k, close_too), tr in runs.items():
    assert len(tr) == len(base) and (tr["day_idx"].values == base["day_idx"].values).all()
    f0 = base["fill"].values
    dirn = base["dir"].values
    e_cost = dirn * (tr["fill"].values - f0) / f0 * 1e4                      # later entry: worse when positive
    x_cost = -dirn * (tr["exit"].values - base["exit"].values) / f0 * 1e4     # later exit: worse when positive
    is_trail = base["reason"].values == 4
    tot = (base["ret"].values - tr["ret"].values) * 1e4
    for name, (a, b) in E.PERIODS.items():
        m = ((base["date"] >= a) & (base["date"] < b)).values
        n = m.sum()
        t = tot[m].mean() / tot[m].std(ddof=1) * np.sqrt(n)
        print(f"  {name:6}  M+{k} close {'late   ' if close_too else 'on time'}       {e_cost[m].mean():7.3f}   "
              f"{(x_cost[m] * is_trail[m]).sum() / n:9.3f}   {(x_cost[m] * ~is_trail[m]).sum() / n:11.3f}   {tot[m].mean():7.3f}   {t:6.2f}")

print("\nPer fill (not per trade): mean adverse move between the open of bar M and the open of bar M+k, bp")
for k in (1, 2):
    tr = runs[(k, 1)]
    f0 = base["fill"].values; dirn = base["dir"].values
    e = dirn * (tr["fill"].values - f0) / f0 * 1e4
    x = -dirn * (tr["exit"].values - base["exit"].values) / f0 * 1e4
    is_trail = base["reason"].values == 4
    print(f"  M+{k}: entries {e.mean():6.3f} (sd {e.std():5.2f}, n {len(e)}) | trailing exits {x[is_trail].mean():6.3f} (sd {x[is_trail].std():5.2f}, "
          f"n {is_trail.sum()}) | session closes {x[~is_trail].mean():6.3f} (sd {x[~is_trail].std():5.2f}, n {(~is_trail).sum()})")

# how often the bar M+k does not exist (the fill then slips to the next existing bar)
print("\nFills whose bar is later than asked (missing minute bars)")
for (k, close_too), tr in runs.items():
    late_e = int((tr["entry_min"].values != base["entry_min"].values + k).sum())
    xm = np.where(base["reason"].values == 4, base["exit_min"].values + k, base["exit_min"].values + (k if close_too else 0))
    late_x = int((tr["exit_min"].values != xm).sum())
    print(f"  M+{k} close {'late' if close_too else 'on time'}: entries {late_e}, exits {late_x}  (of {len(tr)} trades); exit reasons {tr['reason'].value_counts().sort_index().to_dict()}")

# by year, total effect of M+1 (close late too)
tr = runs[(1, 1)]
y = pd.DatetimeIndex(base["date"]).year
g = pd.DataFrame({"year": y, "base_bp": base["ret"].values * 1e4, "late1_bp": tr["ret"].values * 1e4,
                  "late2_bp": runs[(2, 1)]["ret"].values * 1e4}).groupby("year").agg(["mean"]).round(2)
g.columns = ["base_bp", "M+1_bp", "M+2_bp"]
g["n"] = pd.Series(y).value_counts().sort_index().values
print("\nMean bp per trade by year (session close late too)")
print(g.to_string())

# a latency of a fraction of a minute, read as a linear path between the open of bar M and the open of bar M+1
# (expected price, not worst price; the worst-price version is the pessimistic fill of dynexec_04)
print("\nFraction of a minute late, linear interpolation between the fills at M and at M+1 (session close on time / late too)")
rows = [ctx.row("baseline", base)]
for w, label in ((0.25, "15 s"), (0.5, "30 s")):
    for close_too in (0, 1):
        t1 = runs[(1, close_too)]
        t = base.copy()
        t["fill"] = (1 - w) * base["fill"].values + w * t1["fill"].values
        t["exit"] = (1 - w) * base["exit"].values + w * t1["exit"].values
        t["ret"] = t["dir"] * (t["exit"] - t["fill"]) / t["fill"]
        rows.append(ctx.row(f"{label} late (interpolated), close {'late too' if close_too else 'on time'}", t))
print(E.table(rows))

# the session close: how much depends on the exact minute (an EA that only acts on new M5 bars would close at 15:55 or 16:00)
print("\nSession close at another minute (oprdyn flat_time; 16:00 and 16:01 = the late-close rows above)")
rows = []
for ft in (945, 950, 955, 957, 958, 959):
    rows.append(ctx.row(f"flat time {ft // 60:02d}:{ft % 60:02d}", ctx.oprdyn(flat_time=ft)))
print(E.table(rows))
print("\nPrice path around the cash close for the positions held until 15:59 (move in the direction of the position, bp, open to open)")
D = E.Dense(ctx, "open", end=E.VIEW_END)
held = base[(base["reason"] == 3) & (base["exit_min"] == 959)]
for name, (a, b) in E.PERIODS.items():
    hh = held[(held["date"] >= a) & (held["date"] < b)]
    di = hh["day_idx"].values; dr = hh["dir"].values
    out = []
    for m0, m1 in ((955, 959), (959, 960), (960, 961), (959, 961)):
        o0 = D.o[di, m0 - 570]; o1 = D.o[di, m1 - 570]
        ok = ~np.isnan(o0) & ~np.isnan(o1)
        mv = dr[ok] * (o1[ok] / o0[ok] - 1) * 1e4
        out.append(f"{m0 // 60:02d}:{m0 % 60:02d}->{m1 // 60:02d}:{m1 % 60:02d} {mv.mean():+.2f} (n {ok.sum()}, t {mv.mean() / mv.std(ddof=1) * np.sqrt(ok.sum()):+.1f})")
    print(f"  {name:6}: " + " | ".join(out))

# pooled 2013-2023 cost of one minute
for (k, close_too), tr in runs.items():
    tot = (base["ret"].values - tr["ret"].values) * 1e4
    print(f"  pooled 2013-2023, M+{k} close {'late' if close_too else 'on time'}: {tot.mean():+.3f} bp per trade (paired t {tot.mean() / tot.std(ddof=1) * np.sqrt(len(tot)):.2f})")

# ---- how far is the fill price (open of bar M) from the decision price (close of bar M-1)? and is the feed the same every year?
print("\nOpen of a minute bar against the close of the previous one (valid sessions; 'equal' = open exactly equal to the previous close)")
Dg = E.Dense(ctx, "open", end=E.SESS_END)
okg = np.flatnonzero(ctx.S.ok & ctx.mask_all)
yrg = ctx.days.year.values
mk = np.arange(E.FIRST, E.SESS_END, E.STEP) - E.OPEN_MIN
print("  year   all minutes: equal %, mean |gap| bp   at the 12 marks: equal %, mean |gap| bp, p99 |gap| bp")
for y in range(2013, 2024):
    di = okg[yrg[okg] == y]
    o_ = Dg.o[di][:, 1:]; c_ = Dg.c[di][:, :-1]
    m_ = ~np.isnan(o_) & ~np.isnan(c_)
    g_ = (o_ - c_)[m_] / c_[m_] * 1e4
    om = Dg.o[di][:, mk]; cm = Dg.c[di][:, mk - 1]
    mm = ~np.isnan(om) & ~np.isnan(cm)
    gm = (om - cm)[mm] / cm[mm] * 1e4
    print(f"  {y}   {100 * (g_ == 0).mean():5.1f}   {np.abs(g_).mean():.3f}                      {100 * (gm == 0).mean():5.1f}   {np.abs(gm).mean():.3f}   {np.quantile(np.abs(gm), 0.99):.2f}")
