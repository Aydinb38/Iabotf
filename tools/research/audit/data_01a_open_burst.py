"""Check 1a - is ts the START of the minute in UTC?  Where does the cash-open burst sit?

For every symbol, year and daylight-saving regime (winter, summer, the US/Europe mismatch weeks of March = gap_mar and
of late October / early November = gap_oct) the script builds the median one-minute range (basis points of the price,
0 when the minute has no bar) of every local minute around the cash open.

  step(m) = median range of minute m / mean of the median ranges of the 3 minutes before it

If ts is the start of the minute in UTC and the zone conversion is right, the step is large at the cash open
(09:30 New York, 09:00 Frankfurt / Paris / Tokyo, 08:00 London) and larger than at open - 1 and open + 1 in every cell.
End-of-minute stamps would put it at open + 1, a daylight-saving error at open +/- 60.
A cell is OK when step(open) >= 1.8 (or the data of the day starts at the open) and the median range of the open minute
is larger than the one of the minute before (stamps one minute early would move the peak to open - 1).
The median spread of the minutes around the open is printed too: Dukascopy tightens the spread when the cash market
opens, which is a second, independent marker of the open minute.

Extra anchors
  * pooled over the years (large samples even for the mismatch weeks): the minute of the largest step in open +/- 45;
  * European symbols: the US cash open is seen at 15:30 local time, and at 14:30 during the mismatch weeks - this
    proves that both zones are converted from true UTC;
  * US symbols: the employment report (08:30:00 New York, first Friday of the month): the widest bar of 08:25-08:35
    must be the one stamped 08:30.

run: python3 -I tools/research/audit/data_01a_open_burst.py [SYMBOL ...]      exit code 1 if a cell is not OK
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_common as C  # noqa: E402

W = 60           # minutes kept on each side of the open


def matrix(sub, lo, hi, col_name="rbps", fill=0.0):
    """days x minutes matrix of the range in bps (0 when the minute has no bar) and of the bar presence."""
    days, di = np.unique(sub["dnum"].values, return_inverse=True)
    mat = np.full((len(days), hi - lo), fill)
    has = np.zeros((len(days), hi - lo), bool)
    col = sub["mod"].values - lo
    mat[di, col] = sub[col_name].values
    has[di, col] = True
    return days, mat, has


def step(med, i):
    prev = med[i - 3:i].mean()
    return np.inf if prev <= 0 and med[i] > 0 else (0.0 if prev <= 0 else med[i] / prev)


def cell(mat, has, lo, op, spm=None):
    med = np.median(mat, axis=0)
    i = op - lo
    spd = {}
    if spm is not None:          # median spread (close of the minute, bps of the price) around the open
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            smed = np.nanmedian(spm, axis=0)
        spd = dict(sp_m2=round(smed[i - 2], 2), sp_m1=round(smed[i - 1], 2), sp_open=round(smed[i], 2), sp_p1=round(smed[i + 1], 2))
    s0, sm, sp = step(med, i), step(med, i - 1), step(med, i + 1)
    # largest step of open +/- 45 among the minutes that have data before them (a session start is not a burst)
    best, bm = -1.0, None
    for m in range(op - 45, op + 46):
        s = step(med, m - lo)
        if np.isfinite(s) and s > best:
            best, bm = s, m
    starts_at_open = not np.isfinite(s0)
    ok = (starts_at_open or s0 >= 1.8) and med[i] > med[i - 1]
    return dict(step_open=round(s0, 2), step_m1=round(sm, 2), step_p1=round(sp, 2), step_m60=round(step(med, i - 60), 2),
                step_p60=round(step(med, i + 60), 2), top_step_at=C.hhmm(bm) if bm is not None else "-",
                rng_m2=round(med[i - 2], 2), rng_m1=round(med[i - 1], 2), rng_open=round(med[i], 2), rng_p1=round(med[i + 1], 2),
                rng_p2=round(med[i + 2], 2), bar_at_open_pct=round(100.0 * has[:, i].mean(), 1), **spd, ok=bool(ok))


def load(sym, lo, hi):
    df = C.load_idx(sym)
    df = df[(df.wd < 5) & (df["mod"] >= lo) & (df["mod"] < hi)].copy()
    df["rbps"] = (df.h - df.l) / df.c * 1e4
    df["spbps"] = df.sc / df.c * 1e4
    df["reg"] = C.regime(df.ts.values)
    return df


def run(sym):
    tz, op, cl = C.CASH[sym]
    lo, hi = op - W - 5, op + W + 5
    df = load(sym, lo, hi)
    rows = []
    for (y, reg), sub in df.groupby(["year", "reg"]):
        days, mat, has = matrix(sub, lo, hi)
        spm = matrix(sub, lo, hi, "spbps", np.nan)[1]
        ok = has[:, op - lo:op - lo + 30].sum(axis=1) >= 20        # a session day: 20 bars in the 30 minutes after the open
        if ok.sum() < 3:
            continue
        rows.append(dict(symbol=sym, year=int(y), regime=reg, days=int(ok.sum()), **cell(mat[ok], has[ok], lo, op, spm[ok])))
    pooled = []
    for reg, sub in df.groupby("reg"):
        days, mat, has = matrix(sub, lo, hi)
        spm = matrix(sub, lo, hi, "spbps", np.nan)[1]
        ok = has[:, op - lo:op - lo + 30].sum(axis=1) >= 20
        pooled.append(dict(symbol=sym, regime=reg, days=int(ok.sum()), **cell(mat[ok], has[ok], lo, op, spm[ok])))
    return pd.DataFrame(rows), pd.DataFrame(pooled)


def us_open_seen_from_europe(sym):
    """Median range of 14:28-14:32 and 15:28-15:32 local time by regime: the US open is 15:30 CET/CEST (14:30 London),
    one hour earlier during the mismatch weeks."""
    tz, op, cl = C.CASH[sym]
    us_local = 930 if tz != "Europe/London" else 870            # 15:30 Berlin / Paris, 14:30 London
    lo, hi = us_local - 70, us_local + 10
    df = load(sym, lo, hi)
    rows = []
    for reg, sub in df.groupby("reg"):
        days, mat, has = matrix(sub, lo, hi)
        ok = has.sum(axis=1) >= 40
        med = np.median(mat[ok], axis=0)
        rows.append(dict(symbol=sym, regime=reg, days=int(ok.sum()),
                         step_usual=round(step(med, us_local - lo), 2), step_1h_earlier=round(step(med, us_local - 60 - lo), 2),
                         us_open_utc_should_be="13:30" if reg != "winter" else "14:30",
                         expected_local=C.hhmm(us_local - 60) if reg.startswith("gap") else C.hhmm(us_local)))
    return pd.DataFrame(rows)


def nfp(sym):
    """First Friday of the month, 08:20-08:40 New York: median range per minute (bps) by year, and the minute of the
    widest bar of each day."""
    df = C.load_idx(sym)
    d = df["day"].values.astype("datetime64[D]")
    dom = (d - d.astype("datetime64[M]")).astype(int) + 1
    df = df[(df.wd == 4) & (dom <= 7) & (df["mod"] >= 500) & (df["mod"] < 520)].copy()
    df["rbps"] = (df.h - df.l) / df.c * 1e4
    rows = []
    for y, sub in df.groupby("year"):
        days, mat, has = matrix(sub, 500, 520)
        ok = has.sum(axis=1) >= 10
        if ok.sum() < 3:
            continue
        mat = mat[ok]
        med = np.median(mat, axis=0)
        top = np.argmax(mat, axis=1) + 500
        rows.append(dict(symbol=sym, year=int(y), fridays=int(ok.sum()), **{C.hhmm(m): round(med[m - 500], 2) for m in range(507, 514)},
                         widest_0829=int((top == 509).sum()), widest_0830=int((top == 510).sum()),
                         widest_0831=int((top == 511).sum()), widest_other=int(((top < 509) | (top > 511)).sum())))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    syms = sys.argv[1:] or C.SYMBOLS
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 1000); pd.set_option("display.max_columns", 50)
    tabs, pools, fails = [], [], 0
    for s in syms:
        out, pooled = run(s)
        tabs.append(out); pools.append(pooled)
        nbad = int((~out.ok).sum())
        fails += nbad
        print(f"\n=== {s}: cash open {C.hhmm(C.CASH[s][1])} {C.CASH[s][0]} - {len(out)} cells (year x regime), not OK: {nbad}")
        print(out.to_string(index=False))
    full = pd.concat(tabs, ignore_index=True)
    C.write("01a_open_burst.csv", full.to_csv(index=False))
    print("\n=== pooled over all years, by regime (top_step_at = minute of the largest step in open +/- 45 min)")
    print(pd.concat(pools, ignore_index=True).to_string(index=False))
    print("\n=== summary by symbol")
    g = full.groupby("symbol").agg(cells=("ok", "size"), ok=("ok", "sum"), min_step_open=("step_open", "min"),
                                   median_step_open=("step_open", "median"), max_step_p1=("step_p1", "max"))
    print(g.to_string())
    bad = full[~full.ok]
    if len(bad):
        print("\ncells that are NOT OK:")
        print(bad.to_string(index=False))
    eu = [s for s in syms if C.CASH[s][0].startswith("Europe")]
    if eu:
        print("\n=== the US cash open seen from the European indices (pooled over the years)")
        print(pd.concat([us_open_seen_from_europe(s) for s in eu], ignore_index=True).to_string(index=False))
    for s in [s for s in syms if C.CASH[s][0] == "America/New_York"]:
        t = nfp(s)
        C.write(f"01a_nfp_{s}.csv", t.to_csv(index=False))
        print(f"\n=== {s}: first Friday of the month - median range (bps) per minute around 08:30 New York and stamp of the widest bar")
        print(t.to_string(index=False))
        if len(t):
            print(f"    total: widest bar stamped 08:29 on {t.widest_0829.sum()} Fridays, 08:30 on {t.widest_0830.sum()}, "
                  f"08:31 on {t.widest_0831.sum()}, other on {t.widest_other.sum()}")
    print("\nRESULT:", "every cell OK" if fails == 0 else f"{fails} cell(s) not OK - see above")
    sys.exit(1 if fails else 0)
