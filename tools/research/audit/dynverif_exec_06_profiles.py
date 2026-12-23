"""dynverif_exec 06 - what the audit did not size: the Expert Advisor's four risk profiles (volatility target 1 / 2 / 3 / 4 %
per day, exposure cap 2 x the target) applied to the audited trade list, and the sessions whose first bar is 09:32-09:34
(accepted by the EA's M5 rule for past sessions, refused by the engine).

    python3 tools/research/audit/dynverif_exec_06_profiles.py
"""
import numpy as np
import pandas as pd

import dynverif_exec_engine as VE

V = VE.Verif()
runs = {"paper run (flat 15:59, no stop)": V.run(), "EA defaults (flat 15:55, stop 1 x sigma_d)": V.run(flat_time=955, stopK=1.0)}
okm = V.ok & V.in_all
print("profile: volatility target per day / exposure cap | DESIGN Sharpe CAGR | VALID Sharpe CAGR | 2013-2023: worst day, days below -(3 x target), "
      "max drawdown, worst month, losing months, mean exposure, share of sessions at the cap")
for label, tr in runs.items():
    print(label)
    for name, tgt, cap in (("Prudent", 0.01, 2.0), ("Equilibre", 0.02, 4.0), ("Dynamique", 0.03, 6.0), ("Maximum", 0.04, 8.0)):
        lev = np.where(np.isnan(V.dvol), 0.0, np.minimum(cap, tgt / V.dvol))
        x = np.zeros(V.nd)
        np.add.at(x, tr["d"].values, tr["ret"].values * lev[tr["d"].values])
        s = pd.Series(x[okm], index=V.pdays[okm])
        out = []
        for a, b in VE.PERIODS.values():
            p = s[(s.index >= a) & (s.index < b)]
            yrs = (p.index[-1] - p.index[0]).days / 365.25
            out.append(f"{p.mean() / p.std(ddof=1) * np.sqrt(252):.2f} {((1 + p).prod() ** (1 / yrs) - 1) * 100:6.1f} %")
        eq = (1 + s).cumprod().values
        dd = float(np.max(1 - np.r_[1.0, eq] / np.maximum.accumulate(np.r_[1.0, eq])) * 100)
        mon = (1 + s).groupby([s.index.year, s.index.month]).prod() - 1
        print(f"  {name:10} {tgt * 100:.0f} % / x{cap:.0f} | {out[0]} | {out[1]} | {s.min() * 100:6.2f} %, {int((s < -3 * tgt).sum())}, {dd:5.1f} %, {mon.min() * 100:6.2f} %, "
              f"{int((mon < 0).sum())} of {len(mon)}, {lev[okm].mean():.2f}, {100 * (lev[okm] >= cap - 1e-12).mean():.1f} %")

print("\nexpected exchange sessions 2013-2023 whose first minute bar is 09:32, 09:33 or 09:34 (M5 bar of 09:30 exists, no M1 bar at 09:30 / 09:31):")
hol = V.holidays
for x in pd.bdate_range("2013-01-01", "2023-12-29"):
    if x.date() in hol:
        continue
    i = np.searchsorted(V.pdays.values, np.datetime64(x))
    if i < V.nd and V.pdays[i] == x:
        kk = np.flatnonzero(V.has[i, :390])
        if len(kk) and 2 <= kk[0] <= 4:
            print(f"  {x.date()} first bar 09:{30 + kk[0]:02d}")
late = [(str(V.pdays[i].date()), int(np.flatnonzero(V.has[i, :390])[0])) for i in range(V.nd)
        if V.in_all[i] and V.pdays[i].weekday() < 5 and V.pdays[i].date() not in hol and V.has[i, :390].any() and np.flatnonzero(V.has[i, :390])[0] > 4]
print(f"sessions whose first bar is 09:35 or later: {len(late)}: " + ", ".join(f"{d} {9 + (30 + k) // 60}:{(30 + k) % 60:02d}" for d, k in late))
