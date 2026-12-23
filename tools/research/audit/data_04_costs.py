"""Check 4 - spread tables: what a trade pays on the Dukascopy data.

By symbol and year, for the cash session of the exchange (weekdays, exchange holidays excluded where a calendar is
coded): median and 90th percentile of the spread, in index points and in basis points of the price, for
  open1   the first minute of the cash session
  first15 the first 15 minutes
  m15_60  minutes 15-60 (where most opening-range entries happen)
  rest    the rest of the session
The spread of a minute is the mean of the four snapshots so, sh, sl, sc (what the emulator CSV uses); the worst of the
four snapshots is reported for the first 15 minutes as well (p90_worst).

The last table compares the 2024-2026 medians with the cash-hours spreads usually quoted by MT5 CFD brokers (typical
"standard / raw" values known to the auditor, not measured here - see TYPICAL below).

run: python3 -I tools/research/audit/data_04_costs.py [SYMBOL ...]
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_common as C  # noqa: E402

# typical spread in index points during cash hours on MT5 CFD brokers (low = raw/ECN accounts, high = standard or prop accounts)
TYPICAL = {"US100": (1.0, 2.0), "US500": (0.4, 0.6), "US30": (1.5, 3.0), "US2000": (0.3, 0.5), "GER40": (0.9, 1.5),
           "FRA40": (1.0, 1.5), "EU50": (1.5, 2.5), "UK100": (1.0, 1.5), "JP225": (6.0, 10.0)}
BUCKETS = ["open1", "first15", "m15_60", "rest"]


def table(sym):
    tz, op, cl = C.CASH[sym]
    df = C.load_idx(sym)
    df = df[(df.wd < 5) & (df["mod"] >= op) & (df["mod"] < cl)].copy()
    hol = set()
    for y in range(int(df.year.min()), int(df.year.max()) + 1):
        hol |= {np.datetime64(pd.Timestamp(x).date(), "D") for x in C.holidays(sym, y)}
    if hol:
        df = df[~np.isin(df["day"].values.astype("datetime64[D]"), np.array(sorted(hol)))]
    sp = df[["so", "sh", "sl", "sc"]].values
    df["sp"] = sp.mean(axis=1)
    df["spw"] = sp.max(axis=1)
    k = df["mod"].values - op
    df["bucket"] = np.where(k < 15, "first15", np.where(k < 60, "m15_60", "rest"))
    rows = []
    for y, g in df.groupby("year"):
        row = dict(symbol=sym, year=int(y), price=round(float(g.c.median()), 1), zero_pct=round(100.0 * float((g.sp <= 0).mean()), 1))
        parts = {"open1": g[g["mod"] == op], "first15": g[g.bucket == "first15"], "m15_60": g[g.bucket == "m15_60"], "rest": g[g.bucket == "rest"]}
        for b in BUCKETS:
            x = parts[b]
            if len(x) == 0:
                continue
            bps = x.sp.values / x.c.values * 1e4
            row.update({f"{b}_med_pts": round(float(np.median(x.sp)), 3), f"{b}_p90_pts": round(float(np.quantile(x.sp, 0.9)), 3),
                        f"{b}_med_bps": round(float(np.median(bps)), 2), f"{b}_p90_bps": round(float(np.quantile(bps, 0.9)), 2)})
        x = parts["first15"]
        if len(x):
            row.update(first15_p90_worst_pts=round(float(np.quantile(x.spw, 0.9)), 3), first15_p99_worst_pts=round(float(np.quantile(x.spw, 0.99)), 3),
                       first15_max_pts=round(float(x.spw.max()), 2))
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    syms = sys.argv[1:] or C.SYMBOLS
    pd.set_option("display.width", 320); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 60)
    allt = []
    for s in syms:
        t = table(s)
        allt.append(t)
        print(f"\n=== {s}: spread in the cash session ({C.hhmm(C.CASH[s][1])}-{C.hhmm(C.CASH[s][2])} {C.CASH[s][0]}), index points (pts) and basis points (bps)")
        print(t.drop(columns="symbol").to_string(index=False))
    full = pd.concat(allt, ignore_index=True)
    C.write("04_costs.csv", full.to_csv(index=False))
    print("\n=== 2024-2026 against the usual MT5 broker spreads (cash hours)")
    rows = []
    for s in syms:
        r = full[(full.symbol == s) & (full.year >= 2024)]
        if len(r) == 0:
            continue
        lo, hi = TYPICAL[s]
        med15, medrest = float(r.first15_med_pts.median()), float(r.rest_med_pts.median())
        verdict = "optimistic (below the usual range)" if max(med15, medrest) < 0.9 * lo else \
            "conservative (above the usual range)" if min(med15, medrest) > 1.1 * hi else "inside the usual range"
        rows.append(dict(symbol=s, duka_first15_med_pts=round(med15, 3), duka_rest_med_pts=round(medrest, 3),
                         duka_first15_p90_pts=round(float(r.first15_p90_pts.median()), 3), duka_open1_med_pts=round(float(r.open1_med_pts.median()), 3),
                         duka_first15_med_bps=round(float(r.first15_med_bps.median()), 2), mt5_typical_pts=f"{lo}-{hi}", verdict=verdict))
    print(pd.DataFrame(rows).to_string(index=False))
