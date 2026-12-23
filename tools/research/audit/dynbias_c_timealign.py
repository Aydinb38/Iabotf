"""c. Time alignment of the data used by the engine (US100, data/idx_dv only).

Two different errors would create a look-ahead or shift the whole strategy:
  * 'ts' is the CLOSE time of the bar instead of its open time (a "bar M - 1" would really be bar M: one minute of
    future in every decision);
  * the conversion to New York time is off by one hour in part of the year (minute 570 would not be the cash open).

Evidence used (all read from the data, nothing assumed):
  1. where is the 1-minute range / spread burst of the cash open, month by month, in engine minutes (mod);
  2. the same in the weeks where the United States and Europe are not on the same daylight-saving regime;
  3. scheduled releases that hit the tape at hh:mm:00 sharp: 08:30 (payrolls, CPI...), 10:00 (ISM...), 14:00 (FOMC):
     on the days with the largest burst around those times, which minute label carries the burst;
  4. the trading breaks of the CFD: label of the last bar before and of the first bar after every pause > 20 minutes
     (with open-time labels a market that reopens at 18:00:00 has its first bar labelled 18:00, not 18:01, and a
     market that stops at 17:00:00 has its last bar labelled 16:59, not 17:00).

usage: dynbias_c_timealign.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L = B.L


def minute_matrix(d, lo, hi, value):
    """days x minutes matrix of `value` for the engine minutes lo <= mod < hi (NaN where the minute has no bar)."""
    v = d.view(lo, hi)
    nd = len(d.days)
    out = np.full((nd, hi - lo), np.nan)
    day_of = np.repeat(np.arange(nd), v["i1"] - v["i0"])
    m = (d.mod >= lo) & (d.mod < hi)
    out[day_of, v["mod"] - lo] = value[m]
    return out


def main():
    d = L.load("US100", idx_dir=B.IDX_DV)                    # engine loader: d.mod / d.days are what the simulator uses
    dn_, mod_ = B.ny_local(d.ts)
    print("engine minute-of-day == independent hand-coded conversion for all bars:", bool(np.array_equal(mod_, d.mod)),
          "| engine local day == independent:", bool(np.array_equal(dn_.astype("datetime64[D]"), d.bar_day)), f"({len(d.ts)} bars)")
    sessions, early, _ = B.nyse_calendar()
    is_sess = np.array([x in sessions for x in d.days])
    in_per = (d.days >= np.datetime64(B.START)) & (d.days < np.datetime64(B.END))
    rng_bps = (d.h - d.l) / d.c * 1e4
    spr_bps = d.so / d.o * 1e4
    LO, HI = 480, 720                                         # 08:00 .. 12:00 New York
    R = minute_matrix(d, LO, HI, rng_bps)
    SP = minute_matrix(d, LO, HI, spr_bps)
    VOL = minute_matrix(d, LO, HI, d.vol)
    col = lambda m: m - LO
    months = pd.DatetimeIndex(d.days.astype("datetime64[ns]")).month.values
    years = pd.DatetimeIndex(d.days.astype("datetime64[ns]")).year.values
    use = is_sess & in_per & ~np.isnan(R[:, col(570)])

    def where_burst(rows):
        """share of the days whose largest 1-minute range between 09:00 and 10:00 is at each label"""
        sub = R[rows][:, col(540):col(600)]
        okr = ~np.all(np.isnan(sub), axis=1)
        am = np.nanargmax(sub[okr], axis=1) + 540
        return am

    print("\n1. Cash open, month by month (2013-2023, NYSE sessions): median 1-minute range in bp at the labels 09:28..09:32,")
    print("   share of days whose largest range of 09:00-10:00 sits at 09:29 / 09:30 / 09:31, median spread at the open of 09:29 / 09:30 (bp)")
    print("   month  days   r09:28  r09:29  r09:30  r09:31  r09:32   max@09:29  max@09:30  max@09:31   vol09:30/vol09:29   so09:29  so09:30")
    for mth in range(1, 13):
        rows = np.flatnonzero(use & (months == mth))
        am = where_burst(rows)
        med = np.nanmedian(R[rows][:, col(568):col(573)], axis=0)
        vr = np.nanmedian(VOL[rows, col(570)] / VOL[rows, col(569)])
        print(f"   {mth:5d}  {len(rows):4d}  " + "  ".join(f"{x:6.2f}" for x in med) + f"   {np.mean(am == 569) * 100:8.1f}%  {np.mean(am == 570) * 100:8.1f}%  {np.mean(am == 571) * 100:8.1f}%"
              f"   {vr:17.1f}   {np.nanmedian(SP[rows, col(569)]):7.3f}  {np.nanmedian(SP[rows, col(570)]):7.3f}")
    rows = np.flatnonzero(use)
    am = where_burst(rows)
    print(f"   all    {len(rows):4d}  " + "  ".join(f"{x:6.2f}" for x in np.nanmedian(R[rows][:, col(568):col(573)], axis=0)) +
          f"   {np.mean(am == 569) * 100:8.1f}%  {np.mean(am == 570) * 100:8.1f}%  {np.mean(am == 571) * 100:8.1f}%")
    top = pd.Series(am).value_counts().head(5)
    print("   most frequent label of the day's largest 09:00-10:00 range:", {f"{int(k) // 60:02d}:{int(k) % 60:02d}": int(v) for k, v in top.items()})

    # ---------------------------------------------------------------------------------------------------------------
    print("\n2. Weeks where US and European daylight saving differ (US already on summer time / Europe not yet, and the reverse in autumn)")
    print("   'step' of a label = median range of the 15 minutes starting there / median range of the 15 minutes before it.")
    print("   The cash open is the only time of the morning where activity steps up and stays up; an hour-shift error in the")
    print("   conversion would move that step to the label 08:30 or 10:30 during these weeks.")
    print("   year  period   days   median step at 08:30  09:30  10:30   days where the step at 09:30 is the largest of the three   median range 09:29 -> 09:30 (bp)")

    def last_sunday(y, mth):
        last = pd.Timestamp(y, mth, 1) + pd.offsets.MonthEnd(0)
        return last - pd.Timedelta(days=(last.dayofweek - 6) % 7)

    def steps(rows):
        """3 x days; only days with at least 10 of the 15 bars on both sides of the three labels are kept"""
        out = []; keep = np.ones(len(rows), bool)
        for m0 in (510, 570, 630):
            A1 = R[rows][:, col(m0):col(m0 + 15)]; B1 = R[rows][:, col(m0 - 15):col(m0)]
            good = (np.sum(~np.isnan(A1), axis=1) >= 10) & (np.sum(~np.isnan(B1), axis=1) >= 10)
            keep &= good
            aft = np.array([np.nanmedian(x) if g else np.nan for x, g in zip(A1, good)])
            bef = np.array([np.nanmedian(x) if g else np.nan for x, g in zip(B1, good)])
            keep &= np.nan_to_num(bef) > 0
            with np.errstate(divide="ignore", invalid="ignore"):
                out.append(aft / bef)
        return np.array(out)[:, keep]

    dts = pd.DatetimeIndex(d.days.astype("datetime64[ns]"))
    allrows = []
    for y in range(2013, 2024):
        a, b = B.us_dst_bounds(y)
        us_start = pd.Timestamp(a, unit="s").normalize(); us_end = pd.Timestamp(b, unit="s").normalize()
        eu_start = last_sunday(y, 3); eu_end = last_sunday(y, 10)
        for name, p0, p1 in (("spring", us_start, eu_start), ("autumn", eu_end, us_end)):
            rows = np.flatnonzero(use & (dts >= p0) & (dts < p1))
            if len(rows) == 0:
                print(f"   {y}  {name}   0 days in the file ({p0:%m-%d} .. {p1:%m-%d})")
                continue
            st = steps(rows); allrows.append(rows)
            print(f"   {y}  {name}  {st.shape[1]:4d}   {np.nanmedian(st[0]):20.2f}  {np.nanmedian(st[1]):5.2f}  {np.nanmedian(st[2]):5.2f}   {np.mean(np.nanargmax(st, axis=0) == 1) * 100:54.0f}%"
                  f"   {np.nanmedian(R[rows, col(569)]):14.2f} -> {np.nanmedian(R[rows, col(570)]):5.2f}   ({p0:%m-%d} .. {p1:%m-%d})")
    rows = np.concatenate(allrows); st = steps(rows)
    print(f"   all mismatch weeks: {st.shape[1]} days, median step 08:30 {np.nanmedian(st[0]):.2f} / 09:30 {np.nanmedian(st[1]):.2f} / 10:30 {np.nanmedian(st[2]):.2f}; "
          f"step at 09:30 the largest on {np.mean(np.nanargmax(st, axis=0) == 1) * 100:.0f}% of the days; step at 09:30 > 1.5 on {np.mean(st[1] > 1.5) * 100:.0f}%, step at 08:30 > 1.5 on {np.mean(st[0] > 1.5) * 100:.0f}%, at 10:30 on {np.mean(st[2] > 1.5) * 100:.0f}%")
    mism = np.zeros(len(d.days), bool); mism[rows] = True
    for name, sel in (("winter time (EST), other weeks", ~B_is_dst(d.ts[d.i0])), ("summer time (EDT), other weeks", B_is_dst(d.ts[d.i0]))):
        rows = np.flatnonzero(use & sel & ~mism); st = steps(rows)
        print(f"   {name}: {st.shape[1]} days, median step 08:30 {np.nanmedian(st[0]):.2f} / 09:30 {np.nanmedian(st[1]):.2f} / 10:30 {np.nanmedian(st[2]):.2f}; "
              f"step at 09:30 the largest on {np.mean(np.nanargmax(st, axis=0) == 1) * 100:.0f}% of the days; step at 09:30 > 1.5 on {np.mean(st[1] > 1.5) * 100:.0f}%, step at 08:30 > 1.5 on {np.mean(st[0] > 1.5) * 100:.0f}%, at 10:30 on {np.mean(st[2] > 1.5) * 100:.0f}%")

    # ---------------------------------------------------------------------------------------------------------------
    print("\n3. Releases published at hh:mm:00 sharp. For each time, the 150 days of 2013-2023 with the largest 1-minute range inside")
    print("   [hh:mm - 5, hh:mm + 5]: which label carries that largest range (open-time labels -> hh:mm, close-time labels -> hh:mm + 1)")
    W = minute_matrix(d, 480, 900, rng_bps)
    okd = is_sess & in_per
    for name, m0 in (("08:30 (payrolls, CPI, GDP, claims)", 510), ("10:00 (ISM, sentiment, home sales)", 600), ("14:00 (FOMC statements)", 840)):
        win = W[:, m0 - 480 - 5:m0 - 480 + 6]
        mx = np.where(okd & ~np.all(np.isnan(win), axis=1), np.nanmax(np.where(np.isnan(win), -1, win), axis=1), -1)
        topd = np.argsort(-mx)[:150]
        am = np.nanargmax(win[topd], axis=1) - 5
        cnt = pd.Series(am).value_counts().sort_index()
        print(f"   {name}: offset of the burst in minutes -> number of days {dict((int(k), int(v)) for k, v in cnt.items())}; "
              f"median range label-1 / label / label+1 = {np.nanmedian(win[topd, 4]):.1f} / {np.nanmedian(win[topd, 5]):.1f} / {np.nanmedian(win[topd, 6]):.1f} bp")
    # first Friday of the month at 08:30 (payrolls on most of them)
    ff = np.array([(t.dayofweek == 4 and t.day <= 7) for t in dts]) & okd
    win = W[ff][:, 510 - 480 - 3:510 - 480 + 4]
    win = win[~np.isnan(win[:, 3])]
    print(f"   first Fridays of the month ({len(win)} days with an 08:30 bar): median range at 08:27..08:33 = " + " ".join(f"{x:.1f}" for x in np.nanmedian(win, axis=0)) +
          f" bp; largest of the 7 at 08:30 on {np.mean(np.nanargmax(win, axis=1) == 3) * 100:.0f}% of the days, at 08:31 on {np.mean(np.nanargmax(win, axis=1) == 4) * 100:.0f}%")

    # ---------------------------------------------------------------------------------------------------------------
    print("\n4. Trading pauses of the CFD (gap > 20 minutes between two consecutive bars, 2013-2023)")
    ts = d.ts
    gap = np.flatnonzero(np.diff(ts) > 1200)
    gap = gap[(ts[gap] >= pd.Timestamp(B.START).timestamp()) & (ts[gap] < pd.Timestamp(B.END).timestamp())]
    last_lab = d.mod[gap]; first_lab = d.mod[gap + 1]
    lab = lambda m: f"{int(m) // 60:02d}:{int(m) % 60:02d}"
    print(f"   {len(gap)} pauses. New York label of the LAST bar before the pause (top 8):", {lab(k): int(v) for k, v in pd.Series(last_lab).value_counts().head(8).items()})
    print("   New York label of the FIRST bar after the pause (top 8):", {lab(k): int(v) for k, v in pd.Series(first_lab).value_counts().head(8).items()})
    print(f"   minute-of-hour of the first bar after a pause: :00 or :30 -> {np.mean(np.isin(first_lab % 60, (0, 30))) * 100:.1f}% ; :01 or :31 -> {np.mean(np.isin(first_lab % 60, (1, 31))) * 100:.1f}%")
    print(f"   minute-of-hour of the last bar before a pause: :59, :14 or :29 -> {np.mean(np.isin(last_lab % 60, (59, 14, 29))) * 100:.1f}% ; :00, :15 or :30 -> {np.mean(np.isin(last_lab % 60, (0, 15, 30))) * 100:.1f}%")
    print(f"   all timestamps are whole minutes: {bool(np.all(ts % 60 == 0))}; strictly increasing: {bool(np.all(np.diff(ts) > 0))}")

    # ---------------------------------------------------------------------------------------------------------------
    print("\n5. Day-by-day scan for isolated periods with shifted clocks (2013-2023 sessions with a 09:30 bar)")
    print("   a day is 'suspect' when activity does not step up at the label 09:30 (step < 1.3) while it does at 08:30 or 10:30 (step > 2)")
    rows = np.flatnonzero(use)
    st = np.full((3, len(rows)), np.nan)
    for q, m0 in enumerate((510, 570, 630)):
        A1 = R[rows][:, col(m0):col(m0 + 15)]; B1 = R[rows][:, col(m0 - 15):col(m0)]
        good = (np.sum(~np.isnan(A1), axis=1) >= 10) & (np.sum(~np.isnan(B1), axis=1) >= 10)
        for z in np.flatnonzero(good):
            bef = np.nanmedian(B1[z])
            if bef > 0:
                st[q, z] = np.nanmedian(A1[z]) / bef
    known = ~np.isnan(st).any(axis=0)
    weak = known & (st[1] < 1.3)
    susp = weak & ((st[0] > 2.0) | (st[2] > 2.0))
    print(f"   days measurable: {int(known.sum())} of {len(rows)}; step at 09:30 below 1.3: {int(weak.sum())}; suspect days: {int(susp.sum())} "
          f"{[(str(d.days[rows[z]]), round(float(st[0, z]), 2), round(float(st[1, z]), 2), round(float(st[2, z]), 2)) for z in np.flatnonzero(susp)]}")
    wk = np.flatnonzero(weak)
    runs = int(np.sum(np.diff(wk) == 1)) if len(wk) > 1 else 0
    print(f"   weak days that are consecutive sessions (a shifted week would give a run): {runs} adjacent pairs; weak days by year: "
          f"{pd.Series(years[rows[wk]]).value_counts().sort_index().to_dict()}")
    print(f"   distribution of the 09:30 step over all measurable days: 1% {np.nanpercentile(st[1], 1):.2f}, 5% {np.nanpercentile(st[1], 5):.2f}, median {np.nanmedian(st[1]):.2f}")
    print("   week of 2015-11-02 (the file stops at 15:00 New York on those days): range 09:29 -> 09:30 in bp:",
          {str(x): (round(float(R[pos, col(569)]), 1), round(float(R[pos, col(570)]), 1)) for pos, x in enumerate(d.days) if np.datetime64("2015-11-02") <= x <= np.datetime64("2015-11-06")})


def B_is_dst(ts):
    ts = np.asarray(ts, dtype=np.int64)
    out = np.zeros(ts.shape, bool)
    for y in range(2010, 2026):
        a, b = B.us_dst_bounds(y)
        out |= (ts >= a) & (ts < b)
    return out


if __name__ == "__main__":
    main()
