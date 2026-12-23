"""Check 5 - the clock of the HistData-derived files data/idx_hd/<SYMBOL>.parquet (tools/data/build_histdata_idx.py).

build_histdata_idx.py converts the HistData stamps with  utc = stamp + 5 h  ("EST without daylight saving").
The HistData INDEX files are in fact on New York local time (daylight saving included): the CME halts sit at 16:15 and
17:00 of the file clock all year, and the correlation with Dukascopy peaks at lag 0 only under that hypothesis
(data_01b).  This script shows the consequence on the files as they are on disk:

  (a) the cash-open burst of every idx_hd file, by daylight-saving regime, in exchange local time as oprlib sees it:
      at the cash open in winter, ONE HOUR LATER while US daylight saving is active (mid-March -> early November);
  (b) the lag (minutes) at which the one-minute returns of data/idx (Dukascopy, UTC) and data/idx_hd agree best;
Consequence for oprlib.load(symbol, idx_dir="data/idx_hd"): from mid-March to early November the bars it reads as
09:30-09:45 New York are really the 08:30-08:45 bars (08:00-08:15 instead of 09:00-09:15 for Frankfurt / Paris, ...).

run: python3 -I tools/research/audit/data_05_idx_hd_clock.py       exit code 1 when the files are shifted
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_common as C  # noqa: E402
import data_01a_open_burst as B  # noqa: E402

HD_DIR = os.path.join(C.ROOT, "data", "idx_hd")


def burst(sym):
    tz, op, cl = C.CASH[sym]
    lo, hi = op - 80, op + 80
    df = pd.read_parquet(os.path.join(HD_DIR, f"{sym}.parquet"))
    C.add_local(df, tz)
    df = df[(df.wd < 5) & (df["mod"] >= lo) & (df["mod"] < hi)].copy()
    df["rbps"] = (df.h - df.l) / df.c * 1e4
    df["reg"] = C.regime(df.ts.values)
    rows = []
    for reg, sub in df.groupby("reg"):
        days, mat, has = B.matrix(sub, lo, hi)
        ok = has.sum(axis=1) >= 80
        med = np.median(mat[ok], axis=0)
        r0, r60 = med[op - lo], med[op + 60 - lo]
        rows.append(dict(symbol=sym, regime=reg, days=int(ok.sum()), expected=C.hhmm(op),
                         rng_before_open=round(med[op - 3 - lo:op - lo].mean(), 2), rng_open=round(r0, 2),
                         rng_before_open_plus_60=round(med[op + 57 - lo:op + 60 - lo].mean(), 2), rng_open_plus_60=round(r60, 2),
                         burst_at=C.hhmm(op) if r0 > r60 else C.hhmm(op + 60)))
    return rows


def best_lag(sym):
    tz, op, cl = C.CASH[sym]
    d = C.load_idx(sym)
    h = pd.read_parquet(os.path.join(HD_DIR, f"{sym}.parquet"))
    d = d[(d.ts >= 1388534400) & (d.ts < h.ts.max()) & (d["mod"] >= op) & (d["mod"] < cl)]     # from 2014
    ok = np.diff(d.ts.values) == 60
    td, rd = d.ts.values[1:][ok], np.log(d.c.values[1:] / d.c.values[:-1])[ok]
    ok = np.diff(h.ts.values) == 60
    th, rh = h.ts.values[1:][ok], np.log(h.c.values[1:] / h.c.values[:-1])[ok]
    reg = C.regime(td)
    rows = []
    for r in ("winter", "gap_mar", "summer", "gap_oct"):
        m = reg == r
        cs = {}
        for k in (-60, -1, 0, 1, 60):
            _, i, j = np.intersect1d(td[m], th - 60 * k, assume_unique=True, return_indices=True)
            cs[k] = float(np.corrcoef(rd[m][i], rh[j])[0, 1]) if len(i) > 500 else np.nan
        rows.append(dict(symbol=sym, regime=r, minutes=int(m.sum()), best_lag_min=max(cs, key=lambda k: -9 if np.isnan(cs[k]) else cs[k]),
                         **{f"corr_lag{k:+d}": round(v, 3) for k, v in cs.items()}))
    return rows


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50)
    syms = [s for s in C.HISTDATA if os.path.exists(os.path.join(HD_DIR, f"{s}.parquet"))]
    if not syms:
        print("data/idx_hd is empty: nothing to check"); sys.exit(0)
    a = pd.DataFrame([r for s in syms for r in burst(s)])
    print("=== (a) data/idx_hd: median one-minute range (bps) at the cash open and one hour later, exchange local time, pooled 2010-2018")
    print(a.to_string(index=False))
    b = pd.DataFrame([r for s in syms for r in best_lag(s)])
    print("\n=== (b) data/idx (Dukascopy) vs data/idx_hd, cash-session minutes 2014-2018: correlation of one-minute returns by lag")
    print("        (lag +60 = the idx_hd bar that matches a Dukascopy bar is stamped 60 minutes later)")
    print(b.to_string(index=False))
    shifted = a[(a.burst_at != a.expected)]
    n_late = int((b.best_lag_min == 60).sum())
    print(f"\nRESULT: {len(shifted)} of {len(a)} symbol x regime cells have their open burst away from the cash open; "
          f"{n_late} of {len(b)} cells agree with Dukascopy only at lag +60 min -> idx_hd is one hour late while US daylight "
          f"saving is active" if len(shifted) or n_late else "RESULT: idx_hd is aligned")
    sys.exit(1 if len(shifted) or n_late else 0)
