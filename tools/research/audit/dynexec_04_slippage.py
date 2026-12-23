"""dynexec 04 - adverse slippage of the market orders.

A. 0.25 / 0.5 / 1.0 bp of the price on EVERY fill (two fills per trade), with oprdyn's own slip_bps parameter;
B. pessimistic fill "worst price of the first 15 seconds of the minute", approximated with the M1 bar:
       buy  at max(open, open + 0.25 x (high - open)) + spread      sell at min(open, open - 0.25 x (open - low))
C. slippage that brings the mean trade to zero.

    python3 tools/research/audit/dynexec_04_slippage.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E

ctx = E.Ctx()
base = ctx.oprdyn()
rows = [ctx.row("baseline (no slippage)", base)]
for sb in (0.25, 0.5, 1.0, 2.0):
    tr = ctx.oprdyn(slip_bps=sb)
    mine = ctx.run(slip_bps=sb)
    assert E.same_trades(tr, mine)[0]
    rows.append(ctx.row(f"slippage {sb} bp on every fill (oprdyn slip_bps)", tr))
pess = ctx.run(fill_mode=1)
rows.append(ctx.row("pessimistic: quarter of the adverse range of the fill bar", pess))
pess_slip = ctx.run(fill_mode=1, slip_bps=0.25)
rows.append(ctx.row("pessimistic + 0.25 bp on every fill", pess_slip))
print(E.table(rows))

print("\nPessimistic fill: what it costs per fill (bp of the price) - a buy pays 0.25 x (high - open), a sell 0.25 x (open - low)")
v = ctx.view()
o, h, l = v["o"], v["h"], v["l"]
assert (pess["in_idx"].values == base["in_idx"].values).all()
ii = base["in_idx"].values; oi = pess["out_idx"].values
is_long = base["dir"].values == 1
e_cost = np.where(is_long, 0.25 * (h[ii] - o[ii]), 0.25 * (o[ii] - l[ii])) / o[ii] * 1e4
x_cost = np.where(is_long, 0.25 * (o[oi] - l[oi]), 0.25 * (h[oi] - o[oi])) / o[oi] * 1e4
x_cost = np.where(pess["reason"].values == 5, 0.0, x_cost)             # closed on the last bar's close: no quarter-range
for name, (a, b) in E.PERIODS.items():
    m = ((base["date"] >= a) & (base["date"] < b)).values
    tot = (base["ret"].values[m] - pess["ret"].values[m]) * 1e4
    print(f"  {name:6}: entry fills mean {e_cost[m].mean():.3f} (median {np.median(e_cost[m]):.3f}, p90 {np.quantile(e_cost[m], 0.9):.3f}, p99 {np.quantile(e_cost[m], 0.99):.3f}), "
          f"exit fills mean {x_cost[m].mean():.3f} (median {np.median(x_cost[m]):.3f}, p90 {np.quantile(x_cost[m], 0.9):.3f}, p99 {np.quantile(x_cost[m], 0.99):.3f}); "
          f"per trade {tot.mean():.3f} bp")
# how the quarter-range compares with the fills of ordinary minutes
day_bar = np.repeat(np.arange(ctx.nd), v["i1"] - v["i0"])
ins = (ctx.S.ok & ctx.mask_all)[day_bar] & (v["mod"] >= 600)
q_all = 0.25 * 0.5 * ((h - o) + (o - l))[ins] / o[ins] * 1e4
print(f"  for scale, the same quarter of the adverse range averaged over every minute 10:00-15:59 (half buys, half sells): {q_all.mean():.3f} bp")

print("\nSlippage per fill that cancels the mean trade (mean bp per trade / 2 fills)")
for name in E.PERIODS:
    m0 = ctx.measure(base, name)
    print(f"  {name:6}: {m0['bp'] / 2:.2f} bp per fill  (mean trade {m0['bp']:.2f} bp)")

print("\nSharpe by slippage level (linear in the slippage: two fills per trade)")
for sb in (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
    tr = ctx.oprdyn(slip_bps=sb)
    print(f"  {sb:4.2f} bp: DESIGN {ctx.measure(tr, 'DESIGN')['sharpe']:.2f}  VALID {ctx.measure(tr, 'VALID')['sharpe']:.2f}")

# the fill minute by time of day: range of the minute bar in which the order is filled (how violent the first minute is)
print("\nRange of the fill minute (high - low, bp of the price) and pessimistic cost per fill, by minute of the fill, 2013-2023")
fi = np.r_[ii, oi]
side_buy = np.r_[is_long, ~is_long]                     # entry of a long = buy, exit of a short = buy
cost = np.where(side_buy, 0.25 * (h[fi] - o[fi]), 0.25 * (o[fi] - l[fi])) / o[fi] * 1e4
rng = (h[fi] - l[fi]) / o[fi] * 1e4
fm = v["mod"][fi]
all_rng = (h - l) / o * 1e4
rowsF = []
for mm in list(range(600, 960, 30)) + [959]:
    m = fm == mm
    allm = ins & (v["mod"] == mm)
    rowsF.append(dict(minute=f"{mm // 60:02d}:{mm % 60:02d}", fills=int(m.sum()), fill_bar_range_mean=rng[m].mean(), fill_bar_range_p99=np.quantile(rng[m], 0.99),
                      pess_cost_mean=cost[m].mean(), pess_cost_p99=np.quantile(cost[m], 0.99),
                      every_session_range_mean=all_rng[allm].mean() if allm.any() else all_rng[(ctx.S.ok & ctx.mask_all)[day_bar] & (v["mod"] == mm)].mean()))
print(pd.DataFrame(rowsF).set_index("minute").round(3).to_string())
print(f"   every minute 10:00-15:59 of every session: mean range {all_rng[ins].mean():.3f} bp")

# adverse selection: the entries after which the price keeps running during the entry minute are the ones that pay.
# (an order rejected or requoted because the price moved - instant execution with a small deviation - misses those)
print("\nEntries by adverse move inside the entry minute (buy: high - open, sell: open - low), paper trades, 'now' costs")
adv = np.where(is_long, h[ii] - o[ii], o[ii] - l[ii]) / o[ii] * 1e4
r = base["ret"].values * 1e4
for label, x in (("quarter of the adverse range > 3 bp", 0.25 * adv > 3.0), ("adverse range of the entry minute > 3 bp", adv > 3.0),
                 ("adverse range of the entry minute > 6 bp", adv > 6.0)):
    for name, (a, b) in E.PERIODS.items():
        m = ((base["date"] >= a) & (base["date"] < b)).values
        print(f"  {label:42} {name:6}: {int((x & m).sum()):4d} of {int(m.sum())} entries ({100 * (x & m).sum() / m.sum():4.1f} %), "
              f"mean trade {r[x & m].mean():+6.2f} bp; the other entries {r[~x & m].mean():+6.2f} bp")

# is the minute that starts at a half-hour mark more violent than its neighbours? (every valid session 2013-2023)
print("\nMean range (high - low, bp) of the mark minute against the 5 minutes before and after it, every session")
Dm = E.Dense(ctx, "open", end=E.SESS_END)
okd = np.flatnonzero(ctx.S.ok & ctx.mask_all)
rg = (Dm.h[okd] - Dm.l[okd]) / Dm.o[okd] * 1e4
for M in range(600, 960, 30):
    k = M - 570
    a_ = np.nanmean(rg[:, k]); b_ = np.nanmean(rg[:, k - 5:k]); c_ = np.nanmean(rg[:, k + 1:k + 6])
    print(f"  {M // 60:02d}:{M % 60:02d}  mark minute {a_:6.2f} | 5 minutes before {b_:6.2f} | 5 minutes after {c_:6.2f} | ratio to the neighbours {a_ / ((b_ + c_) / 2):.2f}")
