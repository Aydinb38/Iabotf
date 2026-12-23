"""Check 1d - month by month lag scan (-30 .. +30 minutes) of every Dukascopy index against a reference series.

corr(k) = correlation of r_duka[t] with r_ref[t + k minutes] over the cash-session minutes of the month.
A healthy month has its maximum at k = 0 with a high correlation.  A maximum at k = -20 means that the Dukascopy
prices of that month are stamped 20 minutes LATE (delayed feed); a split between k = 0 and k = -1 means a lag of a
fraction of a minute (slow index calculation), k = +/-60 a daylight-saving error.

References
  * HistData (independent source, New York clock - see data_01b), 2012 -> 2018-10:
        US100/NSXUSD, US500/SPXUSD, GER40/GRXEUR, FRA40/FRXEUR, UK100/UKXGBP, JP225/JPXJPY, and US30/SPXUSD (no Dow file)
  * another Dukascopy index of the same region (internal consistency, 2012 -> 2026):
        US500/US100, US30/US100, US2000/US100, FRA40/GER40, UK100/GER40

run: python3 -I tools/research/audit/data_01d_lagscan.py          exit code 1 when a month is flagged
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_common as C  # noqa: E402

LAGS = np.arange(-30, 31)
PAIRS = [("US100", "hist:nsxusd"), ("US500", "hist:spxusd"), ("US30", "hist:spxusd"), ("GER40", "hist:grxeur"),
         ("FRA40", "hist:frxeur"), ("EU50", "hist:etxeur"), ("UK100", "hist:ukxgbp"), ("JP225", "hist:jpxjpy"),
         ("US500", "US100"), ("US30", "US100"), ("US2000", "US100"), ("FRA40", "GER40"), ("EU50", "GER40"), ("UK100", "GER40")]
_cache = {}


def minute_returns(ts, c):
    ok = (ts[1:] - ts[:-1]) == 60
    return ts[1:][ok], np.log(c[1:] / c[:-1])[ok]


def series(name):
    if name not in _cache:
        if name.startswith("hist:"):
            h = C.load_histdata(name[5:])
            utc = C.hist_to_utc(h.clock.values, "NY")
            order = np.argsort(utc, kind="stable")
            utc, cc = utc[order], h.c.values[order]
            keep = np.r_[True, np.diff(utc) > 0]
            _cache[name] = minute_returns(utc[keep], cc[keep])
        else:
            d = C.load_idx(name, local=False)
            _cache[name] = minute_returns(d.ts.values, d.c.values)
    return _cache[name]


def scan(sym, ref):
    tz, op, cl = C.CASH[sym]
    d = C.load_idx(sym)
    d = d[(d["mod"] >= op) & (d["mod"] < cl) & (d.wd < 5)]
    td, rd = minute_returns(d.ts.values, d.c.values)
    th, rh = series(ref)
    month = td.astype("datetime64[s]").astype("datetime64[M]")
    rows = []
    for mth in np.unique(month):
        m = month == mth
        t0 = int(mth.astype("datetime64[s]").astype(np.int64)) - 86400
        n = 34 * 1440
        a = np.full(n, np.nan); b = np.full(n, np.nan)
        a[(td[m] - t0) // 60] = rd[m]
        lo, hi = np.searchsorted(th, t0), np.searchsorted(th, t0 + n * 60)
        if hi - lo < 1000:
            continue
        b[(th[lo:hi] - t0) // 60] = rh[lo:hi]
        best, bk, c0, n0 = -2.0, 0, np.nan, 0
        cs = {}
        for k in LAGS:
            x = a[40:n - 40]; y = b[40 + k:n - 40 + k]
            v = ~np.isnan(x) & ~np.isnan(y)
            if v.sum() < 1000:
                continue
            xv, yv = x[v], y[v]
            xv = np.clip(xv, -20 * xv.std(), 20 * xv.std()); yv = np.clip(yv, -20 * yv.std(), 20 * yv.std())
            c = float(np.corrcoef(xv, yv)[0, 1])
            cs[int(k)] = c
            if k == 0:
                c0, n0 = c, int(v.sum())
            if c > best:
                best, bk = c, int(k)
        if not cs:
            continue
        rows.append(dict(symbol=sym, ref=ref, month=str(mth), minutes=n0, best_lag=bk, corr_best=round(best, 3),
                         corr_0=round(c0, 3), corr_m1=round(cs.get(-1, np.nan), 3), corr_p1=round(cs.get(1, np.nan), 3)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 2000); pd.set_option("display.max_columns", 50)
    flagged = 0
    for sym, ref in PAIRS:
        if sys.argv[1:] and sym not in sys.argv[1:]:
            continue
        t = scan(sym, ref)
        C.write(f"01d_lagscan_{sym}_{ref.replace(':', '_')}.csv", t.to_csv(index=False))
        t["year"] = t.month.str[:4].astype(int)
        hist = ref.startswith("hist:")
        thr = 0.5 if hist and sym != "US30" else 0.3
        bad = t[(t.best_lag != 0) | (t.corr_0 < thr)]
        flagged += len(bad)
        g = t.groupby("year").agg(months=("month", "size"), lag0_months=("best_lag", lambda s: int((s == 0).sum())),
                                  corr0_min=("corr_0", "min"), corr0_med=("corr_0", "median"), corr_m1_max=("corr_m1", "max"),
                                  corr_p1_max=("corr_p1", "max"))
        print(f"\n=== {sym} vs {ref}: {len(t)} months, flagged (best lag != 0 or corr(0) < {thr}): {len(bad)}")
        print(g.to_string())
        if len(bad):
            print(bad.drop(columns="year").to_string(index=False))
    print("\nRESULT:", "no month flagged" if flagged == 0 else f"{flagged} month x pair cells flagged")
    sys.exit(1 if flagged else 0)
