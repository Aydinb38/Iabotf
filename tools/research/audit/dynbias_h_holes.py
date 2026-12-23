"""h. Do the holes of the 2013-2014 data flatter the result?

Fact (dynbias_d_calendar.py, dynbias_g_extra.py): on about 80 sessions of autumn 2013 - spring 2014 the file has no bar
from 14:15 to 14:29 and from 15:00 to 15:04 (on about 60 sessions from 15:15 to 15:29). The 15:00 mark has no bar on
89 traded days, so the engine takes no decision there (no exit check, no entry); when 15:15-15:29 is missing the
15:30 decision uses the 15:14 bar. In live trading these minutes exist, so the simulated days are not the strategy.

Counterfactual on the days that are complete in the file: the same holes are cut into them, the whole pipeline is
rebuilt (the lookback days are holed too, as in the real file) and the result is compared day for day with the
untouched run. If cutting the holes raises the result, the holed days of 2013-2014 are flattered by that amount.

usage: dynbias_h_holes.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L, Dn = B.L, B.Dn
HOLES = {
    "15:00-15:04": [(900, 904)],
    "14:15-14:29 + 15:00-15:04": [(855, 869), (900, 904)],
    "15:15-15:29": [(915, 929)],
    "all three": [(855, 869), (900, 904), (915, 929)],
}


def main():
    cols = B.raw_cols()
    base = B.pipeline(cols, "now")
    S0, d0, tr0 = base["S"], base["d"], base["tr"]
    days = d0.days
    v = S0.v
    nb = v["i1"] - v["i0"]
    exp_n = np.where(d0.flatcap < 10 ** 5, 210, 390)
    clean = S0.ok & (exp_n - np.minimum(nb, exp_n) <= 5)
    lev0 = B.exposure(S0)
    _, mod = B.ny_local(cols["ts"])
    yr = pd.DatetimeIndex(days.astype("datetime64[ns]")).year.values
    # the real holed days
    holed = np.zeros(len(days), bool)
    for k in np.flatnonzero(S0.ok & (days >= np.datetime64(B.START))):
        a, b = v["i0"][k], v["i1"][k]
        mins = set(v["mod"][a:b].tolist())
        if 900 not in mins and d0.flatcap[k] > 10 ** 5 and 899 in mins:
            holed[k] = True
    t = tr0[holed[tr0.day_idx.values]]
    print(f"real days of the file without a 15:00 bar (but with a 14:59 bar): {int(holed.sum())} "
          f"(by year {pd.Series(yr[holed]).value_counts().sort_index().to_dict()}); trades on them: {len(t)}, average {t.ret.mean() * 1e4:+.2f} bp, "
          f"sum of exposure-weighted returns {np.sum(t.ret.values * lev0[t.day_idx.values]) * 100:+.1f}%")
    open_at_1500 = t[(t.entry_min < 900) & (t.exit_min > 900)]
    print(f"   of which positions open across the missing 15:00 mark: {len(open_at_1500)}, average {open_at_1500.ret.mean() * 1e4:+.2f} bp")

    print("\ncounterfactual: the same holes cut into the complete days (paired, same days, 'now' 0.50 bp)")
    print("period            holes cut                      days   trades base/holed   avg bp base -> holed   sum of exposure-weighted returns base -> holed   mean daily difference (bp of equity) +- se   t")
    for name, spans in HOLES.items():
        keep = np.ones(len(mod), bool)
        for a, b in spans:
            keep &= ~((mod >= a) & (mod <= b))
        hc = {k: np.ascontiguousarray(cols[k][keep]) for k in B.COLS}
        R = B.pipeline(hc, "hist")                       # recorded spreads here; the 'now' spreads are re-attached below
        # same 'now' spreads as the base run, bar for bar (the cost scale must not change with the holes)
        dn2 = L.with_costs(R["d"], "hist")
        for k in B.SPREAD:
            setattr(dn2, k, np.ascontiguousarray(getattr(base["dn"], k)[keep]))
        S1 = Dn.Session(dn2); ub, lb = S1.noise_bands(14, 1.0)
        assert np.array_equal(R["d"].days, days)
        lev1 = B.exposure(S1)
        for pname, (pa, pb) in (("DESIGN 2013-2019", L.DESIGN), ("VALID 2020-2023", L.VALID), ("2015-2023 only", ("2015-01-01", "2024-01-01"))):
            m = dn2.subset(pa, pb) & clean
            ta = Dn.run_dyn(S0, base["ub"], base["lb"], days_mask=m, **B.PAPER)
            tb = Dn.run_dyn(S1, ub, lb, days_mask=m, **B.PAPER)
            da = np.zeros(len(days)); db = np.zeros(len(days))
            np.add.at(da, ta.day_idx.values, ta.ret.values * lev0[ta.day_idx.values])
            np.add.at(db, tb.day_idx.values, tb.ret.values * lev1[tb.day_idx.values])
            diff = (db - da)[m] * 1e4
            se = diff.std(ddof=1) / np.sqrt(len(diff))
            print(f"{pname:17s} {name:28s} {int(m.sum()):6d}   {len(ta):6d}/{len(tb):6d}   {ta.ret.mean() * 1e4:+9.2f} -> {tb.ret.mean() * 1e4:+6.2f}   "
                  f"{da[m].sum() * 100:+26.1f}% -> {db[m].sum() * 100:+7.1f}%   {diff.mean():+28.3f} +- {se:.3f}   {diff.mean() / se:+.2f}")


if __name__ == "__main__":
    main()
