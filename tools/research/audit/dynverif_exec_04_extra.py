"""dynverif_exec 04 - (a) how much of the 'adverse selection' split of the auditor's finding 4 is the first minute itself,
(b) the pessimistic fill against the measured cost of a whole minute of delay, (c) the Expert Advisor's shipped defaults
(flat 15:55 + protective stop 1 x sigma_d) as one configuration, with costs added.

    python3 tools/research/audit/dynverif_exec_04_extra.py
"""
import numpy as np
import pandas as pd

import dynverif_exec_engine as VE

V = VE.Verif()
base = V.run()
late1 = V.run(delay=1)
pess = V.run(pess=True)
o, h, l = V.M["o"], V.M["h"], V.M["l"]
per = {k: ((base["date"] >= a) & (base["date"] < b)).values for k, (a, b) in VE.PERIODS.items()}
d_, kin, dr = base["d"].values, base["kin"].values, base["dir"].values
oin = o[d_, kin]
adv = np.where(dr == 1, h[d_, kin] - oin, oin - l[d_, kin]) / oin * 1e4
ret = base["ret"].values * 1e4
f1 = late1["fill"].values
after = dr * (base["exit"].values - f1) / f1 * 1e4          # the same trade entered at the open of M+1
first = ret - after


def welch(a, b):
    return (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


print("(a) entries split by 'the entry minute runs away from the fill by more than X bp' (the auditor's split)")
for name, m in per.items():
    for thr in (3.0, 6.0):
        g1, g0 = m & (adv > thr), m & (adv <= thr)
        gap = ret[g1].mean() - ret[g0].mean()
        gap_first = first[g1].mean() - first[g0].mean()
        gap_after = after[g1].mean() - after[g0].mean()
        print(f"  {name:6} > {thr:.0f} bp: gap between the two groups {gap:+.2f} bp per trade = first minute {gap_first:+.2f} ({100 * gap_first / gap:.0f} %) "
              f"+ rest of the trade {gap_after:+.2f} (Welch t {welch(after[g1], after[g0]):+.2f}); group > {thr:.0f} bp entered one minute late still earns {after[g1].mean():+.2f} bp (n {g1.sum()})")
# the same split on a quantity that is known BEFORE the order is sent would be a usable filter; this one is not
print("\n(b) cost of the pessimistic fill against the measured cost of a whole minute of delay, bp per trade")
pe = dr * (pess["fill"].values - base["fill"].values) / base["fill"].values * 1e4
px = -dr * (pess["exit"].values - base["exit"].values) / base["fill"].values * 1e4
le = dr * (late1["fill"].values - base["fill"].values) / base["fill"].values * 1e4
lx = -dr * (late1["exit"].values - base["exit"].values) / base["fill"].values * 1e4
for name, m in per.items():
    print(f"  {name:6}: quarter-of-range entry {pe[m].mean():.3f} + exit {px[m].mean():.3f} = {pe[m].mean() + px[m].mean():.3f} | one full minute late: entry {le[m].mean():+.3f} + exit {lx[m].mean():+.3f} = {le[m].mean() + lx[m].mean():+.3f}"
          f" | ratio of the entry costs {pe[m].mean() / le[m].mean():.1f}")

print("\n(c) Expert Advisor defaults as one configuration (flat 15:55, stop 1 x sigma_d), verifier's engine")
print("  " + V.line("paper run (flat 15:59, no stop)", base))
for label, kw in (("EA defaults: flat 15:55 + stop 1.0 x sigma_d", dict(flat_time=955, stopK=1.0)),
                  ("  same, stops filled at the bar extreme", dict(flat_time=955, stopK=1.0, stop_fill="extreme")),
                  ("  same + 0.25 bp slippage per fill", dict(flat_time=955, stopK=1.0, slip_bps=0.25)),
                  ("  same + 0.5 bp slippage per fill", dict(flat_time=955, stopK=1.0, slip_bps=0.5)),
                  ("  same + fills one minute late", dict(flat_time=955, stopK=1.0, delay=1))):
    print("  " + V.line(label, V.run(**kw)))
V10 = VE.Verif(target_bps=1.0)
for label, kw in (("EA defaults, spread 1.0 bp", dict(flat_time=955, stopK=1.0)),
                  ("EA defaults, spread 1.0 bp + 0.25 bp slippage", dict(flat_time=955, stopK=1.0, slip_bps=0.25)),
                  ("EA defaults, spread 1.0 bp + 0.5 bp slippage", dict(flat_time=955, stopK=1.0, slip_bps=0.5))):
    print("  " + V10.line(label, V10.run(**kw)))
for ft in (950, 955, 957, 959):
    t = V.run(flat_time=ft)
    out = []
    for lo, hi in ((2013, 2014), (2015, 2019), (2020, 2021), (2022, 2023)):
        y = pd.DatetimeIndex(t["date"]).year.values
        q = (y >= lo) & (y <= hi)
        out.append(f"{lo}-{str(hi)[2:]} {t['ret'].values[q].mean() * 1e4:+.2f}")
    print(f"  flat time {ft // 60}:{ft % 60:02d}, mean bp per trade by sub-period: " + "  ".join(out))
