"""Where do the audited state ("orig") and the rewritten, committed state ("cur") of the engine differ, day by day?
Own implementation only (dynverif_bias_mine); neither oprlib nor oprdyn is imported.

usage: dynverif_bias_06_statediff.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V
import dynverif_bias_mine as MM


def main():
    print(V.stamp() + "  (this script imports neither oprlib nor oprdyn)")
    df = V.raw_df()
    A = MM.Mine(df, state="orig", target_bps=0.5, cost="now"); ta = A.simulate()
    B = MM.Mine(df, state="cur", target_bps=0.5, cost="now"); tb = B.simulate()
    # levels of the rewritten state with the audited cost model, to separate the two changes
    rules = dict(MM.RULES["cur"]); rules["cost"] = "orig"
    C = MM.Mine(df, state="cur", target_bps=0.5, cost="now", rules=rules); tc = C.simulate()
    nd = len(A.days)
    yy = A.date.astype("datetime64[Y]").astype(int) + 1970

    def daily(m, t, weighted):
        r = np.zeros(nd)
        np.add.at(r, t["day"].values, t["ret"].values * (m.expo[t["day"].values] if weighted else 1.0))
        return r

    ra, rb, rc = daily(A, ta, False), daily(B, tb, False), daily(C, tc, False)
    for name, lo, hi in (("DESIGN", 2013, 2019), ("VALID", 2020, 2023)):
        s = A.ok & (yy >= lo) & (yy <= hi)
        na = int(((ta["date"].values >= np.datetime64(f"{lo}-01-01")) & (ta["date"].values < np.datetime64(f"{hi + 1}-01-01"))).sum())
        nb = int(((tb["date"].values >= np.datetime64(f"{lo}-01-01")) & (tb["date"].values < np.datetime64(f"{hi + 1}-01-01"))).sum())
        dlev = (rc - ra)[s]; dcost = (rb - rc)[s]
        big = np.flatnonzero(s & (np.abs(rc - ra) > 1e-4))             # more than 1 bp of trade return on the day
        print(f"{name}: sum of trade returns audited {ra[s].sum() * 1e4:+.0f} bp ({na} trades) -> committed {rb[s].sum() * 1e4:+.0f} bp ({nb} trades); "
              f"from the new level rules {dlev.sum() * 1e4:+.0f} bp, from the new cost model {dcost.sum() * 1e4:+.0f} bp")
        print(f"   days where the new level rules change the day's trade returns by more than 1 bp: {len(big)}: " + "  ".join(f"{A.date[k]}: {ra[k] * 1e4:+.0f} -> {rc[k] * 1e4:+.0f}" for k in big))
        wa, wb = daily(A, ta, True)[s], daily(B, tb, True)[s]
        print(f"   Sharpe audited {wa.mean() / wa.std(ddof=1) * np.sqrt(252):.3f} -> committed {wb.mean() / wb.std(ddof=1) * np.sqrt(252):.3f}; exposure-weighted sum {wa.sum() * 100:+.1f}% -> {wb.sum() * 100:+.1f}%")
    for day in ("2020-03-10", "2020-03-17"):
        k = int(np.flatnonzero(A.date == np.datetime64(day))[0])
        print(f"\n{day}: open {A.O[k]:.2f}; previous close audited {A.pc[k]:.2f} (from the last session with a clean open), committed {B.pc[k]:.2f} (previous exchange session); "
              f"upper / lower band at 10:00 audited {A.ub[k, 29]:.1f} / {A.lb[k, 29]:.1f}, committed {B.ub[k, 29]:.1f} / {B.lb[k, 29]:.1f}; exposure {A.expo[k]:.2f} -> {B.expo[k]:.2f}")
        for nm, t in (("audited  ", ta), ("committed", tb)):
            for r in t[t["day"].values == k].itertuples():
                print(f"   {nm}: dir {int(r.dir):+d} entry {r.entry_min // 60}:{r.entry_min % 60:02d} fill {r.fill:.2f} exit {r.exit_min // 60}:{r.exit_min % 60:02d} {r.exit:.2f} reason {int(r.reason)} ret {r.ret * 1e4:+.1f} bp")
        prev = int(np.flatnonzero(A.cash[:k])[-1]); prevok = int(np.flatnonzero(A.ok[:k])[-1])
        print(f"   previous exchange session with bars: {A.date[prev]} (first bar at minute {A.first_min[prev]} after 09:30, valid open: {bool(A.ok[prev])}); previous session with a valid open: {A.date[prevok]}")


if __name__ == "__main__":
    main()
