#!/usr/bin/env python3
"""Merges the Dukascopy BID / ASK M1 candles of each index CFD (see fetch_duka.py) into

  <idx_dir>/<SYMBOL>.parquet   research file: ts (UTC seconds), bid o/h/l/c, spread at the open / high / low / close
                               of the minute (ask - bid, price units), volume
  <m1_dir>/<SYMBOL>_DUKA.csv   emulator file: time (broker server time, Unix seconds), open, high, low, close (bid),
                               spread (points, average of the minute)

Server time = New York time + 7 h (UTC+2 in winter, UTC+3 while US daylight saving time is active), like most MT5 brokers.
usage: build_indices.py <duka_raw_dir> <idx_dir> <m1_dir> [SYMBOL ...]
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prepare_data import to_server_epoch  # noqa: E402

DIGITS = 2   # price digits written for the emulator (point = 0.01, as on most MT5 index CFDs)


def load_side(raw_dir, symbol, side):
    files = sorted(glob.glob(os.path.join(raw_dir, symbol, f"{side}_*.csv.gz")))
    if not files:
        raise SystemExit(f"no files for {symbol} {side} in {raw_dir}")
    d = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    return d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)


def build(raw_dir, idx_dir, m1_dir, symbol):
    b, a = load_side(raw_dir, symbol, "B"), load_side(raw_dir, symbol, "A")
    d = b.merge(a, on="ts", suffixes=("_b", "_a"))
    # closed market: Dukascopy repeats flat candles without volume
    flat = (d.volume_b <= 0) & (d.volume_a <= 0)
    d = d[~flat]
    bad = (d.high_b < d.low_b) | ((d.open_a < d.open_b - 1e-9) & (d.close_a < d.close_b - 1e-9))
    d = d[~bad].reset_index(drop=True)
    out = pd.DataFrame({
        "ts": (d.ts // 1000).astype("int64"),
        "o": d.open_b, "h": d.high_b, "l": d.low_b, "c": d.close_b,
        "so": (d.open_a - d.open_b).clip(lower=0), "sh": (d.high_a - d.high_b).clip(lower=0),
        "sl": (d.low_a - d.low_b).clip(lower=0), "sc": (d.close_a - d.close_b).clip(lower=0),
        "vol": d.volume_b + d.volume_a,
    })
    os.makedirs(idx_dir, exist_ok=True)
    os.makedirs(m1_dir, exist_ok=True)
    out.to_parquet(os.path.join(idx_dir, f"{symbol}.parquet"), index=False)

    utc = pd.to_datetime(out.ts, unit="s", utc=True)
    point = 10.0 ** -DIGITS
    spread_pts = np.maximum(1, np.round(out[["so", "sh", "sl", "sc"]].mean(axis=1) / point)).astype(int)
    m1 = pd.DataFrame({"time": to_server_epoch(utc), "open": out.o.round(DIGITS), "high": out.h.round(DIGITS),
                       "low": out.l.round(DIGITS), "close": out.c.round(DIGITS), "spread": spread_pts})
    m1["high"] = m1[["open", "high", "low", "close"]].max(axis=1)
    m1["low"] = m1[["open", "high", "low", "close"]].min(axis=1)
    m1 = m1[pd.to_datetime(m1.time, unit="s").dt.dayofweek < 5]
    m1.to_csv(os.path.join(m1_dir, f"{symbol}_DUKA.csv"), index=False, float_format=f"%.{DIGITS}f")
    years = utc.dt.year
    print(f"{symbol}: {len(out)} minutes {utc.iloc[0]:%Y-%m-%d} -> {utc.iloc[-1]:%Y-%m-%d}, dropped {int(flat.sum())} flat / "
          f"{int(bad.sum())} bad, median spread {out.sc.median():.2f}, rows/year {years.value_counts().sort_index().to_dict()}")


if __name__ == "__main__":
    raw_dir, idx_dir, m1_dir = sys.argv[1:4]
    symbols = sys.argv[4:] or sorted(os.path.basename(p) for p in glob.glob(os.path.join(raw_dir, "*")) if os.path.isdir(p))
    for s in symbols:
        build(raw_dir, idx_dir, m1_dir, s)
