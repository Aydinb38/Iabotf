"""Verification step 0: which code do the auditor's numbers belong to?

tools/research/oprdyn.py was rewritten at 01:58:00 UTC and tools/research/oprlib.py at 02:00:40 UTC, both AFTER the audit
under verification (last auditor script 01:54 UTC). This script runs the documented call on the audited state ("orig")
and on the files as they are now ("cur"), and lists what the rewrite changed in the results.

usage: dynverif_bias_00_baseline.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V


def main():
    print(V.stamp())
    out = {}
    d0 = None
    for which in ("orig", "cur"):
        L, Dn = V.engines(which)
        d = L.load("US100", idx_dir=V.IDX_DV)
        if d0 is None:
            d0 = d
            print(f"file: {len(d.ts)} bars, first {pd.to_datetime(int(d.ts[0]), unit='s')} UTC, last {pd.to_datetime(int(d.ts[-1]), unit='s')} UTC, local days {len(d.days)}")
        for model in ("now", "hist"):
            E = V.author_run(L, Dn, model, 0.50, data=d)
            out[(which, model)] = E
            print(f"\nstate={which} cost model={model}{' 0.50 bp' if model == 'now' else ''}")
            for name, per in (("DESIGN 2013-2019", V.DESIGN), ("VALID 2020-2023", V.VALID), ("2013-2023", V.ALL)):
                print(f"   {name:17s} {V.fmt(V.summary(Dn, E, per))}")
    # mixed state: original simulator / levels with the rewritten cost model, and the reverse (to attribute the change)
    Lo, Dno = V.engines("orig"); Lc, Dnc = V.engines("cur")
    for label, L, Dn in (("orig oprdyn + cur oprlib (cost model only changed)", Lc, Dno), ("cur oprdyn + orig oprlib (levels only changed)", Lo, Dnc)):
        E = V.author_run(L, Dn, "now", 0.50, data=d0)
        print(f"\nstate={label}, 'now' 0.50 bp")
        for name, per in (("DESIGN 2013-2019", V.DESIGN), ("VALID 2020-2023", V.VALID)):
            print(f"   {name:17s} {V.fmt(V.summary(Dn, E, per))}")
    # ------------------------------------------------------------------ what the rewrite changed
    A = out[("orig", "now")]; B = out[("cur", "now")]
    Sa, Sb = A["S"], B["S"]
    days = d0.days
    m = (days >= np.datetime64("2013-01-01")) & (days < np.datetime64("2024-01-01"))
    print("\n--- differences orig -> cur (2013-2023, 'now' 0.50 bp)")
    print(f"Session.ok identical: {np.array_equal(Sa.ok, Sb.ok)} ({int((Sa.ok & m).sum())} days); Session.O identical: {np.array_equal(Sa.O, Sb.O, equal_nan=True)}")
    pa, pb = Sa.prev_close, Sb.prev_close
    dpc = np.flatnonzero(m & Sa.ok & ~((pa == pb) | (np.isnan(pa) & np.isnan(pb))))
    print(f"previous close differs on {len(dpc)} traded days: {[str(x) for x in days[dpc]]}")
    sa, sb = Sa.sigma(14), Sb.sigma(14)
    same_row = np.array([np.array_equal(sa[i], sb[i], equal_nan=True) for i in range(len(days))])
    nan_b = np.isnan(sb).all(axis=1); nan_a = np.isnan(sa).all(axis=1)
    print(f"sigma profile differs on {int((m & Sa.ok & ~same_row).sum())} traded days; all-NaN sigma on ok days: orig {int((m & Sa.ok & nan_a).sum())}, cur {int((m & Sb.ok & nan_b).sum())}")
    print(f"   days with sigma undefined in cur only: {[str(x) for x in days[m & Sb.ok & nan_b & ~nan_a]]}")
    va, vb = Sa.daily_vol(14), Sb.daily_vol(14)
    dv = np.flatnonzero(m & Sa.ok & ~((va == vb) | (np.isnan(va) & np.isnan(vb))))
    print(f"sizing volatility differs on {len(dv)} traded days; NaN (exposure 0) on ok days: orig {int((m & Sa.ok & np.isnan(va)).sum())}, cur {int((m & Sb.ok & np.isnan(vb)).sum())}")
    print(f"   ok days of 2013-2023 with NaN volatility in cur: {[str(x) for x in days[m & Sb.ok & np.isnan(vb)]]}")
    both = dv[np.isfinite(va[dv]) & np.isfinite(vb[dv])]
    if len(both):
        rel = np.abs(va[both] / vb[both] - 1.0)
        print(f"   both defined but different: {len(both)} days {[str(x) for x in days[both]][:40]}; largest relative difference {rel.max():.3e}; differences above 1e-9: {int((rel > 1e-9).sum())}")
    ta, tb = A["tr"], B["tr"]
    key = lambda t: list(zip(t.entry_ts.values.tolist(), t["dir"].values.tolist()))
    ka, kb = set(key(ta)), set(key(tb))
    only_a = ta[[k not in kb for k in key(ta)]]; only_b = tb[[k not in ka for k in key(tb)]]
    print(f"trades: orig {len(ta)}, cur {len(tb)}, common (same entry bar and direction) {len(ka & kb)}, orig only {len(only_a)}, cur only {len(only_b)}")
    print(f"   orig-only trades by year: {only_a.groupby(pd.DatetimeIndex(only_a['date']).year).size().to_dict()} | mean {only_a['ret'].mean() * 1e4:+.2f} bp, sum {only_a['ret'].sum() * 1e4:+.1f} bp")
    print(f"   cur-only trades by year: {only_b.groupby(pd.DatetimeIndex(only_b['date']).year).size().to_dict()} | mean {(only_b['ret'].mean() * 1e4 if len(only_b) else float('nan')):+.2f} bp, sum {only_b['ret'].sum() * 1e4:+.1f} bp")
    print(f"   orig-only trade dates: {sorted(set(str(x)[:10] for x in only_a['date'].values))}")
    print(f"   cur-only trade dates: {sorted(set(str(x)[:10] for x in only_b['date'].values))}")
    # the common trades: did their costs change ?
    ia = ta.set_index(["entry_ts", "dir"]); ib = tb.set_index(["entry_ts", "dir"])
    com = ia.index.intersection(ib.index)
    dret = (ib.loc[com, "ret"].values - ia.loc[com, "ret"].values) * 1e4
    dex = ~(ia.loc[com, "exit_ts"].values == ib.loc[com, "exit_ts"].values)
    print(f"   common trades: same exit bar on {int((~dex).sum())} of {len(com)}; net return cur - orig: mean {dret.mean():+.4f} bp, min {dret.min():+.3f}, max {dret.max():+.3f}; "
          f"trades whose return changed by more than 0.01 bp: {int((np.abs(dret) > 0.01).sum())}")
    yr = pd.DatetimeIndex(ia.loc[com, "date"].values).year
    print("   mean change of the net return of the common trades, by year (bp):", {int(y): round(float(dret[yr == y].mean()), 3) for y in sorted(set(yr))})
    nv = np.isnan(vb)
    z = tb[nv[tb.day_idx.values]]
    print(f"cur: trades simulated on days whose sizing volatility is NaN (counted in the trade statistics, weight 0 in the daily returns): {len(z)} {sorted(set(str(x)[:10] for x in z['date'].values))}")
    if hasattr(Sb, "tradable"):
        trd = Sb.tradable(14)
        print(f"cur: Session.tradable() days in 2013-2023: {int((trd & m).sum())} of {int((Sb.ok & m).sum())} ok days")
    # cost level actually applied
    for which in ("orig", "cur"):
        L, Dn = V.engines(which)
        dn = out[(which, "now")]["dn"]
        sess = (dn.mod >= 570) & (dn.mod < 960)
        yrs = dn.bar_day[sess].astype("datetime64[Y]").astype(int) + 1970
        bo = pd.Series(dn.so[sess] / dn.o[sess] * 1e4).groupby(yrs).median()
        print(f"{which}: median 'now' spread at the open of the session minutes, by year (bp): " + ", ".join(f"{int(y)}: {v:.3f}" for y, v in bo.items() if y >= 2013))
        print(f"{which}: with_costs default target (target_bps=None) = {L.with_costs(d0, 'now').cost_model[1]:.4f} bp")


if __name__ == "__main__":
    main()
