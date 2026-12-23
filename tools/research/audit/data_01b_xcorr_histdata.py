"""Check 1b - cross-correlation of the one-minute returns of the Dukascopy series with the independent HistData series.

corr(k) = correlation of  r_duka[t]  with  r_hist[t + k minutes]   (close-to-close log returns of consecutive minutes,
both series on a UTC grid).  With identical clocks and identical stamp conventions the peak is at k = 0.

The HistData clock is tested under two hypotheses:
  EST : fixed UTC-5, no daylight saving (what HistData documents for its forex files and what prepare_data.py assumes)
  NY  : New York local time, daylight saving included
In winter both are the same; from March to November they differ by one hour, so the wrong hypothesis shows its peak
at k = +60 (EST hypothesis while the file is on New York time) or k = -60.

run: python3 -I tools/research/audit/data_01b_xcorr_histdata.py [SYMBOL ...]     (default US100; 'all' = the six pairs)
exit code 1 when the peak under the NY hypothesis is not at k = 0 for a year/regime cell with enough data.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_common as C  # noqa: E402

LAGS = [-61, -60, -59, -2, -1, 0, 1, 2, 59, 60, 61]


def minute_returns(ts, c):
    ok = (ts[1:] - ts[:-1]) == 60
    return ts[1:][ok], np.log(c[1:] / c[:-1])[ok]


def lagcorr(td, rd, th, rh, lags=LAGS):
    out = {}
    for k in lags:
        _, i, j = np.intersect1d(td, th - 60 * k, assume_unique=True, return_indices=True)
        if len(i) < 500:
            out[k] = (np.nan, len(i))
            continue
        a, b = rd[i], rh[j]
        # robust to the few wild prints of either feed: clip at 20 standard deviations
        a = np.clip(a, -20 * a.std(), 20 * a.std()); b = np.clip(b, -20 * b.std(), 20 * b.std())
        out[k] = (float(np.corrcoef(a, b)[0, 1]), len(i))
    return out


def run(sym, session_only=True):
    tz, op, cl = C.CASH[sym]
    d = C.load_idx(sym)
    h = C.load_histdata(C.HISTDATA[sym])
    y0 = max(int(d.year.min()), 2010)
    d = d[d.ts < h.clock.max() + 6 * 3600]
    if session_only:
        d = d[(d["mod"] >= op) & (d["mod"] < cl)]
    td, rd = minute_returns(d.ts.values, d.c.values)
    reg_d = C.regime(td)
    yr_d = td.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    rows = []
    for hyp in ("EST", "NY"):
        utc = C.hist_to_utc(h.clock.values, hyp)
        order = np.argsort(utc, kind="stable")
        uts, cc = utc[order], h.c.values[order]
        keep = np.r_[True, np.diff(uts) > 0]          # the repeated hour of the autumn change, if any
        th, rh = minute_returns(uts[keep], cc[keep])
        for y in sorted(set(yr_d)):
            for reg in ("winter", "gap_mar", "summer", "gap_oct"):
                m = (yr_d == y) & (reg_d == reg)
                if m.sum() < 2000:
                    continue
                res = lagcorr(td[m], rd[m], th, rh)
                best = max(res, key=lambda k: -1 if np.isnan(res[k][0]) else res[k][0])
                rows.append(dict(symbol=sym, hist_clock=hyp, year=int(y), regime=reg, minutes=res[0][1], best_lag=best,
                                 **{f"k{k:+d}": round(res[k][0], 3) for k in LAGS}))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    args = sys.argv[1:] or ["US100"]
    syms = list(C.HISTDATA) if args == ["all"] else args
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 1000); pd.set_option("display.max_columns", 50)
    fails = 0
    for s in syms:
        t = run(s)
        C.write(f"01b_xcorr_{s}.csv", t.to_csv(index=False))
        print(f"\n=== {s} vs HistData {C.HISTDATA[s].upper()} - cash-session minutes, correlation of one-minute returns by lag (minutes)")
        print(t.to_string(index=False))
        ny = t[t.hist_clock == "NY"]; est = t[t.hist_clock == "EST"]
        bad_ny = ny[ny.best_lag != 0]
        fails += len(bad_ny)
        print(f"--- {s}: NY-clock hypothesis: peak at lag 0 in {int((ny.best_lag == 0).sum())}/{len(ny)} cells, "
              f"lag-0 correlation min {ny['k+0'].min():.3f} median {ny['k+0'].median():.3f};  "
              f"EST-fixed hypothesis: peak at lag 0 in {int((est.best_lag == 0).sum())}/{len(est)} cells "
              f"(peak at +60 in {int((est.best_lag == 60).sum())} cells: {sorted(set(est[est.best_lag == 60].regime))})")
    print("\nRESULT:", "peak at lag 0 everywhere under the New York clock" if fails == 0 else f"{fails} cell(s) with a peak away from lag 0 under the New York clock")
    sys.exit(1 if fails else 0)
