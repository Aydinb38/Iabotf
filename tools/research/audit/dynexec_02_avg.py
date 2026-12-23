"""dynexec 02 - anchored average of the session built the way the Expert Advisor will build it.

oprdyn: running mean of (H+L+C)/3 of every M1 bar since 09:30.  Variants: (H+L+C)/3 of the completed M5 bars, M5
closes only, M1 closes only.  For each one: performance, and how many trades / days are not the same as the M1 version.

    python3 tools/research/audit/dynexec_02_avg.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E

ctx = E.Ctx()
base = ctx.run()
variants = [("M5 bars (H+L+C)/3", 1), ("M5 closes only", 2), ("M1 closes only", 3)]
runs = {name: ctx.run(avg_mode=m) for name, m in variants}
rows = [ctx.row("baseline: M1 bars (H+L+C)/3", base)] + [ctx.row(name, tr) for name, tr in runs.items()]
print(E.table(rows))


def keyset(tr, cols):
    return set(map(tuple, tr[cols].values.tolist()))


print("\nTrades that are not the same as with the M1 average (a trade = day, direction, entry minute, exit minute)")
full = ["day_idx", "dir", "entry_min", "exit_min"]
ent = ["day_idx", "dir", "entry_min"]
for name, tr in runs.items():
    for pname, (a, b) in E.PERIODS.items():
        b0 = base[(base["date"] >= a) & (base["date"] < b)]
        t1 = tr[(tr["date"] >= a) & (tr["date"] < b)]
        k0, k1 = keyset(b0, full), keyset(t1, full)
        e0, e1 = keyset(b0, ent), keyset(t1, ent)
        same = k0 & k1
        same_entry_other_exit = len((e0 & e1)) - len(same)
        only0 = len(e0 - e1); only1 = len(e1 - e0)
        d0 = b0.groupby("day_idx")["ret"].sum(); d1 = t1.groupby("day_idx")["ret"].sum()
        days = sorted(set(d0.index) | set(d1.index))
        diff_days = [d for d in days if abs(d0.get(d, 0.0) - d1.get(d, 0.0)) > 1e-12]
        s0 = sum(d0.get(d, 0.0) for d in diff_days) * 1e4; s1 = sum(d1.get(d, 0.0) for d in diff_days) * 1e4
        print(f"  {name:20} {pname:6}: base {len(b0)} trades, variant {len(t1)}; identical {len(same)} ({100 * len(same) / len(b0):.1f} %), "
              f"same entry / other exit {same_entry_other_exit}, entries only in base {only0}, only in variant {only1}; "
              f"days that differ {len(diff_days)} of {len(days)}; on those days sum of trade returns base {s0:+.0f} bp, variant {s1:+.0f} bp")

# ---- how far apart are the averages at the decision marks?
v = ctx.view()
D = E.Dense(ctx, "open", end=E.SESS_END)
ok = ctx.S.ok & ctx.mask_all
rows = []
for d in np.flatnonzero(ok):
    cols = np.flatnonzero(D.has[d])
    if len(cols) == 0 or cols[0] > 1:
        continue
    flat = min(E.FLAT, int(ctx.dn.flatcap[d]))
    tp = (D.h[d] + D.l[d] + D.c[d]) / 3.0
    for M in range(E.FIRST, E.SESS_END, E.STEP):
        if M >= flat:
            break
        k = M - E.OPEN_MIN
        if not D.has[d, k]:
            continue
        prev = cols[cols < k]
        a1 = np.mean(tp[prev]); a1c = np.mean(D.c[d, prev])
        t5 = []; c5s = []
        for b5 in range(k // 5):
            w = prev[(prev >= 5 * b5) & (prev < 5 * b5 + 5)]
            if len(w):
                c5 = D.c[d, w[-1]]
                t5.append((D.h[d, w].max() + D.l[d, w].min() + c5) / 3.0); c5s.append(c5)
        pc = D.c[d, prev[-1]]
        rows.append((d, M, pc, a1, np.mean(t5), np.mean(c5s), a1c))
A = pd.DataFrame(rows, columns=["d", "M", "pc", "a_m1", "a_m5", "a_m5c", "a_m1c"])
print(f"\nDistance between the averages at the {len(A)} decision marks of 2013-2023 (bp of the price)")
for col, name in (("a_m5", "M5 (H+L+C)/3"), ("a_m5c", "M5 closes"), ("a_m1c", "M1 closes")):
    dbp = (A[col] - A["a_m1"]) / A["pc"] * 1e4
    flip = ((A["pc"] > A["a_m1"]) != (A["pc"] > A[col])).sum()
    print(f"  {name:13} - M1 (H+L+C)/3: mean {dbp.mean():+.3f}, mean |d| {dbp.abs().mean():.3f}, p95 |d| {dbp.abs().quantile(0.95):.3f}, "
          f"max |d| {dbp.abs().max():.2f}; marks where 'close above the average' changes side: {flip} ({100 * flip / len(A):.2f} %)")
dist = ((A["pc"] - A["a_m1"]).abs() / A["pc"] * 1e4)
print(f"  for scale: |close - M1 average| at the marks: median {dist.median():.1f} bp, 5th percentile {dist.quantile(0.05):.2f} bp")
