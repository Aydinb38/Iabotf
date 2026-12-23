"""g. Supplementary measurements behind the findings of the bias audit (US100, paper parameters, 'now' 0.50 bp).

  1. performance on the clean days only (complete sessions, no hole of the data in the lookback);
  2. are the results of the 30 shifted decision grids related between DESIGN and VALID (is ":00 / :30" special)?
  3. first minute after an entry, year by year, and serial correlation of the 1-minute returns of the feed
     (a slow / smoothed quote would make a breakout look followed by a continuation that a faster broker does not pay);
  4. price grid of the file by year (explains the share of opens equal to the previous close);
  5. the 'now' cost model uses the median spread of the whole calendar year: how different is the year-to-date median;
  6. exposure used by the sizing rule.

usage: dynbias_g_extra.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L, Dn = B.L, B.Dn
PER = (("DESIGN 2013-2019", L.DESIGN), ("VALID 2020-2023", L.VALID))


def measure(S, ub, lb, data, extra_mask=None, **kw):
    out = []
    p = dict(B.PAPER); p.update(kw)
    for _, (a, b) in PER:
        m = data.subset(a, b)
        if extra_mask is not None:
            m = m & extra_mask
        t = Dn.run_dyn(S, ub, lb, days_mask=m, **p)
        dr = Dn.daily_returns(t, S, "vol", days_mask=m, target=0.02, max_lev=4.0)
        out.append((len(dr), len(t), t.ret.mean() * 1e4 if len(t) else 0.0, Dn.perf(dr)["sharpe"]))
    return out


def fmt(res):
    return "   ".join(f"{nd:5d} days {n:5d} trades {bp:+6.2f} bp  Sharpe {sh:5.2f}" for nd, n, bp, sh in res)


def main():
    E = B.engine("now")
    d, dn, S, tr, ub, lb = E["d"], E["dn"], E["S"], E["tr"], E["ub"], E["lb"]
    v = S.v; days = d.days; fc = d.flatcap
    sessions, early, _ = B.nyse_calendar()

    # ------------------------------------------------------------------------------------------------ 1. clean days
    print("1. Clean days only                                                  DESIGN 2013-2019                                  VALID 2020-2023")
    nb = v["i1"] - v["i0"]
    exp_n = np.where(fc < 10 ** 5, 210, 390)
    missing = exp_n - np.minimum(nb, exp_n)
    okall = np.flatnonzero(S.ok)
    rank = {x: n for n, x in enumerate(sorted(sessions))}
    after_hole = np.zeros(len(days), bool)
    for q in range(1, len(okall)):
        if rank[days[okall[q]]] - rank[days[okall[q - 1]]] > 1:
            after_hole[okall[q:q + 15]] = True                      # stale previous close, then 14 sessions of volatility window
    print(f"   all traded days                                   {fmt(measure(S, ub, lb, dn))}")
    print(f"   at most 5 missing minutes in the session          {fmt(measure(S, ub, lb, dn, missing <= 5))}")
    print(f"   no missing minute at all                          {fmt(measure(S, ub, lb, dn, missing == 0))}")
    print(f"   not within 15 sessions after a hole of the file   {fmt(measure(S, ub, lb, dn, ~after_hole))}")
    print(f"   both conditions (<= 5 missing, no recent hole)    {fmt(measure(S, ub, lb, dn, (missing <= 5) & ~after_hole))}")

    # ------------------------------------------------------------------------------------------------ 2. shifted grids
    rows = []
    for k in range(30):
        r = measure(S, ub, lb, dn, first=600 + k, xfirst=600 + k)
        rows.append((r[0][2], r[0][3], r[1][2], r[1][3]))
    R = np.array(rows)
    rk = lambda x: pd.Series(x).rank().values
    print("\n2. 30 decision grids (offset 0..29 minutes): relation between the DESIGN and the VALID result of the same offset")
    print(f"   correlation of bp per trade: Pearson {np.corrcoef(R[:, 0], R[:, 2])[0, 1]:+.2f}, Spearman {np.corrcoef(rk(R[:, 0]), rk(R[:, 2]))[0, 1]:+.2f}; "
          f"of Sharpe: Pearson {np.corrcoef(R[:, 1], R[:, 3])[0, 1]:+.2f}, Spearman {np.corrcoef(rk(R[:, 1]), rk(R[:, 3]))[0, 1]:+.2f}")
    print(f"   mean over the 30 grids: DESIGN {R[:, 0].mean():+.2f} bp, Sharpe {R[:, 1].mean():.2f} (sd across grids {R[:, 1].std(ddof=1):.2f}); VALID {R[:, 2].mean():+.2f} bp, Sharpe {R[:, 3].mean():.2f} (sd {R[:, 3].std(ddof=1):.2f}); "
          f"offset 0: {R[0, 1]:.2f} / {R[0, 3]:.2f}")
    print(f"   grids with a positive result: DESIGN {int((R[:, 0] > 0).sum())}/30, VALID {int((R[:, 2] > 0).sum())}/30")

    # ------------------------------------------------------------------------------------------------ 3. first minute
    print("\n3. First minute after the entry (bid to bid, in the direction of the trade) and serial correlation of the feed")
    in_i = tr.in_idx.values; dirv = tr["dir"].values
    b_of = np.repeat(v["i1"], v["i1"] - v["i0"])
    nxt = np.minimum(in_i + 1, b_of[in_i] - 1)
    first_min = dirv * (v["o"][nxt] - v["o"][in_i]) / v["o"][in_i] * 1e4            # open of M -> open of M+1
    pre = dirv * (v["o"][in_i] - v["c"][in_i - 1]) / v["c"][in_i - 1] * 1e4         # decision close -> open of M
    last_min = dirv * (v["c"][in_i - 1] - v["o"][in_i - 1]) / v["o"][in_i - 1] * 1e4  # the decision bar itself
    yr = pd.DatetimeIndex(tr.date).year.values
    # serial correlation of consecutive 1-minute returns (close to close) inside the session
    c = v["c"]; ts = v["ts"]
    r1 = np.full(len(c), np.nan); ok1 = np.flatnonzero(np.diff(ts) == 60) + 1
    r1[ok1] = c[ok1] / c[ok1 - 1] - 1.0
    pair = ok1[np.isin(ok1 - 1, ok1)]
    byr = (ts // (365.2425 * 86400) + 1970).astype(int)
    print("   year  trades  move in the decision minute  decision close -> open of M  first minute after the fill (se)   net bp per trade   lag-1 autocorrelation of 1-min returns")
    for y in range(2013, 2024):
        m = yr == y
        pp = pair[byr[pair] == y]
        ac = np.corrcoef(r1[pp], r1[pp - 1])[0, 1]
        print(f"   {y}  {int(m.sum()):6d}  {last_min[m].mean():+26.2f}  {pre[m].mean():+27.3f}  {first_min[m].mean():+20.3f} ({first_min[m].std(ddof=1) / np.sqrt(m.sum()):.3f})   {tr.ret.values[m].mean() * 1e4:+16.2f}   {ac:+.4f}")
    for name, m in (("DESIGN", yr < 2020), ("VALID", yr >= 2020), ("2013-2023", yr > 0)):
        print(f"   {name:9s} {int(m.sum()):5d}  {last_min[m].mean():+26.2f}  {pre[m].mean():+27.3f}  {first_min[m].mean():+20.3f} ({first_min[m].std(ddof=1) / np.sqrt(m.sum()):.3f})   {tr.ret.values[m].mean() * 1e4:+16.2f}")
    # the same continuation measured on every mark where the close is outside the band (traded or not): is it a property of the feed?
    print("   all minutes of the session (not only the marks) where the close is beyond a band: next-minute move in the breakout direction, open to open")
    a_of = np.repeat(v["i0"], v["i1"] - v["i0"])
    idx = np.arange(1, len(c) - 1)
    idx = idx[(idx > a_of[idx]) & (idx + 1 < b_of[idx]) & (ts[idx + 1] - ts[idx] == 60) & (ts[idx] - ts[idx - 1] == 60) & (ts[idx] >= pd.Timestamp(B.START).timestamp())]
    up = c[idx - 1] > ub[idx - 1]; dnn = c[idx - 1] < lb[idx - 1]
    sgn = np.where(up, 1.0, np.where(dnn, -1.0, 0.0))
    mv = sgn * (v["o"][idx + 1] - v["o"][idx]) / v["o"][idx] * 1e4
    mark = np.isin(v["mod"][idx] % 30, (0,))
    yy = byr[idx]
    for name, m in (("2013-2019", (yy < 2020)), ("2020-2023", (yy >= 2020))):
        a_ = m & (sgn != 0) & mark; b_ = m & (sgn != 0) & ~mark
        print(f"      {name}: at the :00/:30 marks {mv[a_].mean():+.3f} bp (n={int(a_.sum())}, se {mv[a_].std(ddof=1) / np.sqrt(a_.sum()):.3f}); at the other minutes {mv[b_].mean():+.3f} bp (n={int(b_.sum())}, se {mv[b_].std(ddof=1) / np.sqrt(b_.sum()):.3f})")

    # ------------------------------------------------------------------------------------------------ 4. price grid
    print("\n4. Price grid of the session bars by year: share of closes with a non-zero third decimal, smallest non-zero |close change| (median of the 1000 smallest)")
    for y in range(2013, 2024):
        m = byr == y
        cc = c[m]
        third = np.mean(np.abs(cc * 100 - np.round(cc * 100)) > 1e-6)
        dch = np.abs(np.diff(cc)); dch = np.sort(dch[dch > 1e-9])[:1000]
        print(f"   {y}: third decimal used on {third * 100:5.1f}% of the closes; smallest moves ~ {np.median(dch):.3f} points; bars with open == close {np.mean(v['o'][m] == cc) * 100:.1f}%")

    # ------------------------------------------------------------------------------------------------ 5. year-to-date median
    print("\n5. 'now' cost model: median session spread (bp) of the year known at the end of each quarter vs the whole-year value used by with_costs")
    sess = (d.mod >= 570) & (d.mod < 960)
    bps = d.sc[sess] / d.c[sess] * 1e4
    dd = pd.DatetimeIndex(d.bar_day[sess].astype("datetime64[ns]"))
    print("   year   Q1      H1      Q1-Q3   full year   ratio full / Q1")
    for y in range(2013, 2024):
        m = dd.year == y
        q = [np.median(bps[m & (dd.month <= mm)]) if (m & (dd.month <= mm)).any() else np.nan for mm in (3, 6, 9, 12)]
        print(f"   {y}  {q[0]:6.3f}  {q[1]:6.3f}  {q[2]:6.3f}  {q[3]:9.3f}   {q[3] / q[0] if q[0] > 0 else np.nan:10.2f}")

    # ------------------------------------------------------------------------------------------------ 6. exposure
    lev = B.exposure(S)
    per = S.ok & (days >= np.datetime64(B.START)) & (days < np.datetime64(B.END))
    x = lev[per]
    print(f"\n6. Exposure min(4, 2% / daily vol): mean {x.mean():.2f}, median {np.median(x):.2f}, at the cap of 4 on {np.mean(x >= 4.0 - 1e-12) * 100:.1f}% of the days, below 1 on {np.mean(x < 1) * 100:.1f}%, zero (volatility unknown) on {int((x == 0).sum())} days")


if __name__ == "__main__":
    main()
