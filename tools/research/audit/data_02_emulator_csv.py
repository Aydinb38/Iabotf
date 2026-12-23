"""Check 2 - the emulator export data/m1/<SYMBOL>_DUKA.csv against the research parquet data/idx/<SYMBOL>.parquet.

For every symbol:
  * server time = New York wall clock + 7 h, recomputed here from the legal daylight-saving rules (not with
    prepare_data.to_server_epoch) for every row;
  * the cash open of the US indices (09:30 New York) must be 16:30 server time on every trading day of every year
    (for the other symbols the server time of the local cash open is listed by daylight-saving regime);
  * the rows removed by the "server weekday < 5" filter of build_indices.py: how many, and are some of them inside a
    cash session;
  * duplicated / non-increasing times, high >= max(open, close), low <= min(open, close), high >= low;
  * prices = parquet bid prices rounded to 2 digits;
  * spread (points of 0.01) = max(1, round(mean(so, sh, sl, sc) / 0.01)); number of rows whose spread is the 1-point
    floor because the parquet spread is zero (the emulator then trades these minutes almost for free).

run: python3 -I tools/research/audit/data_02_emulator_csv.py [SYMBOL ...]      exit code 1 on any mismatch
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_common as C  # noqa: E402

POINT = 0.01


def check(sym):
    tz, op, cl = C.CASH[sym]
    p = C.load_idx(sym)
    m = pd.read_csv(os.path.join(C.M1_DIR, f"{sym}_DUKA.csv"))
    res = dict(symbol=sym, parquet_rows=len(p), csv_rows=len(m))
    ts = p.ts.values
    server = ts + C.utc_offset(ts, "America/New_York") + 7 * 3600
    wd = C._dow(server // C.DAY)
    keep = wd < 5
    res["rows_dropped_weekend"] = int((~keep).sum())
    # are dropped rows inside the cash session of the symbol?
    in_cash = (p["mod"].values >= op) & (p["mod"].values < cl) & (p.wd.values < 5)
    res["dropped_in_cash_session"] = int((~keep & in_cash).sum())
    exp_t = server[keep]
    t = m.time.values.astype(np.int64)
    res["same_row_count"] = bool(len(t) == len(exp_t))
    if len(t) == len(exp_t):
        res["time_mismatch_rows"] = int((t != exp_t).sum())
        q = p[keep]
        for k_csv, k_pq in (("open", "o"), ("high", "h"), ("low", "l"), ("close", "c")):
            res[f"max_abs_diff_{k_csv}"] = float(np.abs(m[k_csv].values - q[k_pq].values).max())
        mean_sp = q[["so", "sh", "sl", "sc"]].values.mean(axis=1)
        exp_sp = np.maximum(1, np.round(mean_sp / POINT)).astype(np.int64)
        res["spread_mismatch_rows"] = int((m.spread.values != exp_sp).sum())
        res["spread_floor_rows"] = int((mean_sp < 0.5 * POINT).sum())
        res["spread_floor_last_date"] = str(q["day"].values[mean_sp < 0.5 * POINT].max())[:10] if res["spread_floor_rows"] else "-"
        ratio = (m.spread.values * POINT)[mean_sp > 0] / mean_sp[mean_sp > 0]
        res["spread_ratio_median"] = round(float(np.median(ratio)), 4)
        res["spread_ratio_min"] = round(float(ratio.min()), 3); res["spread_ratio_max"] = round(float(ratio.max()), 3)
    else:
        res["time_mismatch_rows"] = -1
    res["duplicated_times"] = int(len(t) - len(np.unique(t)))
    res["non_increasing_times"] = int((np.diff(t) <= 0).sum())
    res["weekend_rows_in_csv"] = int((C._dow(t // C.DAY) >= 5).sum())
    o, h, l, c = m.open.values, m.high.values, m.low.values, m.close.values
    res["high_lt_max_oc"] = int((h < np.maximum(o, c) - 1e-9).sum())
    res["low_gt_min_oc"] = int((l > np.minimum(o, c) + 1e-9).sum())
    res["high_lt_low"] = int((h < l - 1e-9).sum())
    res["non_positive_prices"] = int((l <= 0).sum())
    res["spread_min"] = int(m.spread.min()); res["spread_max"] = int(m.spread.max())

    # server time of the local cash open, day by day (from the CSV itself: rows whose parquet minute is the open)
    if len(t) == len(exp_t):
        q = p[keep]
        is_open = (q["mod"].values == op) & (q.wd.values < 5)
        tod = (t[is_open] % C.DAY) // 60
        sd = C._dow(t[is_open] // C.DAY)
        reg = C.regime(q.ts.values[is_open])
        yr = q.year.values[is_open]
        tab = pd.DataFrame({"year": yr, "regime": reg, "server_time_of_cash_open": [C.hhmm(x) for x in tod],
                            "server_weekday_same_as_local": sd == q.wd.values[is_open]})
        by = tab.groupby(["regime", "server_time_of_cash_open"]).agg(days=("year", "size"), years=("year", lambda s: f"{s.min()}-{s.max()}"),
                                                                    same_weekday=("server_weekday_same_as_local", "all"))
        res["_open_table"] = by
        if tz == "America/New_York":
            res["us_open_not_1630_days"] = int((tod != 16 * 60 + 30).sum())
            res["us_open_days"] = int(len(tod))
            res["_by_year"] = tab.assign(ok=tod == 990).groupby("year").agg(days=("ok", "size"), at_1630=("ok", "sum"))
    return res


if __name__ == "__main__":
    syms = sys.argv[1:] or C.SYMBOLS
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500); pd.set_option("display.max_columns", 60)
    rows, bad = [], 0
    for s in syms:
        r = check(s)
        ot = r.pop("_open_table", None); by = r.pop("_by_year", None)
        rows.append(r)
        print(f"\n=== {s}")
        for k, v in r.items():
            print(f"  {k:28s} {v}")
        if ot is not None:
            print("  server time of the local cash open, by daylight-saving regime:")
            print("  " + ot.to_string().replace("\n", "\n  "))
        if by is not None:
            print("  09:30 New York = 16:30 server, days per year (days with a 09:30 bar / of which at 16:30): "
                  + ", ".join(f"{y}: {int(a.days)}/{int(a.at_1630)}" for y, a in by.iterrows()))
        bad += (not r["same_row_count"]) + (r["time_mismatch_rows"] != 0) + r["duplicated_times"] + r["non_increasing_times"] \
            + r["high_lt_max_oc"] + r["low_gt_min_oc"] + r["high_lt_low"] + r.get("spread_mismatch_rows", 1) \
            + r.get("us_open_not_1630_days", 0) + r["dropped_in_cash_session"] + (r.get("max_abs_diff_close", 1) > 0.00501)
    t = pd.DataFrame(rows)
    C.write("02_emulator_csv.csv", t.to_csv(index=False))
    print("\n=== summary")
    print(t.T.to_string())
    print("\nRESULT:", "the CSV exports match the parquet files and the New York + 7 h clock" if bad == 0 else f"{bad} problem(s)")
    sys.exit(1 if bad else 0)
