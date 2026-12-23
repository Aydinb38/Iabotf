"""i. Last direct checks of the audit (US100, paper parameters, 'now' 0.50 bp).

  1. oprlib.Data.view(570, 960) against an independent selection of the raw rows (hand-coded New York clock):
     same rows, same values, same day boundaries; Session.day_of / Session.k / Session.O / Session.ok re-derived.
  2. How many traded days take their 14 "previous sessions" (sigma profile) across a hole of the file.
  3. Sub-periods and years: trades, average trade with its standard error and t, Sharpe - to put the size of every
     bias found by the audit next to the statistical noise of the result itself.
  4. Sessions per calendar year present in the file (the Sharpe is annualised with 252).

usage: dynbias_i_view_periods.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L, Dn = B.L, B.Dn


def main():
    cols = B.raw_cols()
    E = B.engine("now")
    d, dn, S, tr = E["d"], E["dn"], E["S"], E["tr"]
    v = S.v
    days = d.days

    # ------------------------------------------------------------------------------------------------ 1. view()
    print("1. oprlib.Data.view(570, 960) against an independent selection of the raw rows")
    daynum, mod = B.ny_local(cols["ts"])
    sel = np.flatnonzero((mod >= 570) & (mod < 960))
    print(f"   rows selected: independent {len(sel)}, view {len(v['ts'])}; same timestamps: {np.array_equal(cols['ts'][sel], v['ts'])}")
    hist = L.load("US100", idx_dir=B.IDX_DV)
    vh = hist.view(570, 960)
    for k in ("o", "h", "l", "c", "so", "sh", "sl", "sc"):
        print(f"   {k:2s}: recorded values identical to the raw column on the selected rows: {np.array_equal(cols[k][sel], vh[k])}", end="")
        print("" if k in ("sc",) else " |", end="\n" if k in ("c", "sc") else "")
    print(f"   minute of the day identical: {np.array_equal(mod[sel], v['mod'])}")
    # day boundaries: every [i0, i1) slice of the view holds exactly the session rows of one local day
    ch = np.flatnonzero(daynum[1:] != daynum[:-1]) + 1
    r0 = np.r_[0, ch]; r1 = np.r_[ch, len(daynum)]
    my_days = daynum[r0].astype("datetime64[D]")
    cs = np.r_[0, np.cumsum((mod >= 570) & (mod < 960))]
    print(f"   local days: independent {len(my_days)}, engine {len(days)}, identical list: {np.array_equal(my_days, days)}; "
          f"view day slices identical: {np.array_equal(cs[r0], v['i0']) and np.array_equal(cs[r1], v['i1'])}")
    seg_day = np.repeat(np.arange(len(days)), v["i1"] - v["i0"])
    print(f"   every row of a view slice belongs to the local day of the slice: {np.array_equal(daynum[sel].astype('datetime64[D]'), days[seg_day])}; "
          f"Session.day_of identical: {np.array_equal(S.day_of, seg_day)}; Session.k == minute - 570: {np.array_equal(S.k, mod[sel] - 570)}")
    # Session.ok and Session.O re-derived
    sessions, early, _ = B.nyse_calendar()
    is_sess = np.array([x in sessions for x in days])
    has = (v["i1"] - v["i0"]) > 0
    first_min = np.full(len(days), 10 ** 6); first_min[has] = mod[sel][v["i0"][has]]
    my_ok = is_sess & has & (first_min <= 571)
    my_O = np.full(len(days), np.nan); my_O[my_ok] = cols["o"][sel][v["i0"][my_ok]]
    print(f"   Session.ok re-derived (NYSE session of exchange_calendars, first session bar at 09:30 or 09:31): identical {np.array_equal(my_ok, S.ok)} "
          f"({int(my_ok.sum())} days in the file, {int((my_ok & (days >= np.datetime64(B.START))).sum())} in 2013-2023); "
          f"Session.O identical: {np.array_equal(my_O, S.O, equal_nan=True)}")
    print(f"   'atr' (oprlib.daily_atr, back-filled on the first 14 days of the file) is referenced by oprdyn.py: "
          f"{'atr' in open(os.path.join(B.ROOT, 'tools', 'research', 'oprdyn.py')).read()}")

    # ------------------------------------------------------------------------------------------------ 2. lookback across holes
    print("\n2. Lookback of the sigma profile (14 previous valid sessions) across holes of the file, traded days of 2013-2023")
    rank = {x: n for n, x in enumerate(sorted(sessions))}
    okall = np.flatnonzero(S.ok)
    span = np.full(len(days), -1)
    for p in range(14, len(okall)):
        span[okall[p]] = rank[days[okall[p]]] - rank[days[okall[p - 14]]]
    per = S.ok & (days >= np.datetime64(B.START)) & (days < np.datetime64(B.END))
    sp = span[per]
    print(f"   traded days {int(per.sum())}; the 14 sessions used are the 14 previous NYSE sessions on {int((sp == 14).sum())} days; "
          f"they reach further back on {int((sp > 14).sum())} days (by year {pd.Series(pd.DatetimeIndex(days[per][sp > 14].astype('datetime64[ns]')).year).value_counts().sort_index().to_dict()})")
    print(f"   how far back the window reaches on those days, in NYSE sessions: median {int(np.median(sp[sp > 14]))}, max {int(sp.max())}; "
          f"days reaching back more than 20 sessions: {int((sp > 20).sum())}, more than 60: {int((sp > 60).sum())}")
    lev = B.exposure(S)
    t = tr.copy(); t["span"] = span[t.day_idx.values]; t["w"] = t.ret.values * lev[t.day_idx.values]
    a = t[t.span == 14]; b = t[t.span > 14]
    print(f"   trades on days with a clean window: {len(a)}, average {a.ret.mean() * 1e4:+.2f} bp; on days whose window crosses a hole: {len(b)}, average {b.ret.mean() * 1e4:+.2f} bp "
          f"(se {b.ret.std(ddof=1) / np.sqrt(len(b)) * 1e4:.2f})")

    # ------------------------------------------------------------------------------------------------ 3. sub-periods
    print("\n3. Size of the result against its own noise (engine, 'now' 0.50 bp, paper sizing)")
    print("   period        days  trades  avg bp   se bp      t   win %   Sharpe   sum of exposure-weighted returns")
    PERIODS = [("2013-2014", "2013-01-01", "2015-01-01"), ("2015-2019", "2015-01-01", "2020-01-01"), ("DESIGN 13-19", *L.DESIGN),
               ("VALID 20-23", *L.VALID), ("2015-2023", "2015-01-01", "2024-01-01"), ("2013-2023", B.START, B.END)]
    PERIODS += [(str(y), f"{y}-01-01", f"{y + 1}-01-01") for y in range(2013, 2024)]
    for name, pa, pb in PERIODS:
        m = dn.subset(pa, pb)
        tt = Dn.run_dyn(S, E["ub"], E["lb"], days_mask=m, **B.PAPER)
        dr = Dn.daily_returns(tt, S, "vol", days_mask=m, target=0.02, max_lev=4.0)
        x = tt.ret.values * 1e4
        se = x.std(ddof=1) / np.sqrt(len(x))
        print(f"   {name:12s} {len(dr):5d}  {len(x):6d}  {x.mean():+6.2f}  {se:6.2f}  {x.mean() / se:+5.2f}  {np.mean(x > 0) * 100:6.1f}  {Dn.perf(dr)['sharpe']:7.2f}  {dr.sum() * 100:+10.1f}%")
    x = tr.ret.values * 1e4
    print(f"   distribution of a trade (bp): median {np.median(x):+.2f}, 5% {np.percentile(x, 5):+.1f}, 95% {np.percentile(x, 95):+.1f}; "
          f"the 5% best trades ({int(np.ceil(len(x) * 0.05))}) bring {np.sort(x)[-int(np.ceil(len(x) * 0.05)):].sum():+.0f} bp of the total {x.sum():+.0f} bp")
    # year bootstrap-free robustness: leave one year out
    yrs = pd.DatetimeIndex(tr.date).year.values
    loo = [(y, x[yrs != y].mean()) for y in range(2013, 2024)]
    worst = min(loo, key=lambda z: z[1]); best = max(loo, key=lambda z: z[1])
    print(f"   average trade when one year is left out: lowest {worst[1]:+.2f} bp (without {worst[0]}), highest {best[1]:+.2f} bp (without {best[0]})")

    # ------------------------------------------------------------------------------------------------ 4. sessions per year
    print("\n4. Sessions per calendar year: NYSE sessions / days traded by the engine")
    yy = pd.DatetimeIndex(days.astype("datetime64[ns]")).year.values
    sy = pd.Series(pd.DatetimeIndex(np.array(sorted(sessions)).astype("datetime64[ns]")).year).value_counts().sort_index()
    print("   " + "  ".join(f"{y}: {int(sy.get(y, 0))}/{int((per & (yy == y)).sum())}" for y in range(2013, 2024)))
    nd = int((per & (yy < 2020)).sum()); nv = int((per & (yy >= 2020)).sum())
    print(f"   traded days per year: DESIGN {nd / 7:.1f}, VALID {nv / 4:.1f}; Sharpe annualised with the days actually traded instead of 252: "
          f"x {np.sqrt(nd / 7 / 252):.3f} (DESIGN), x {np.sqrt(nv / 4 / 252):.3f} (VALID)")


if __name__ == "__main__":
    main()
