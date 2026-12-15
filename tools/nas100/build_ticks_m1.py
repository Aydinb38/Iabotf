#!/usr/bin/env python3
"""Aggregates the Dukascopy USTECH bid/ask ticks (CarlosSilva1/ustech-ticks, CC BY 4.0, UTC) into one-minute
bid and ask bars in New York time, with the real spread of each minute.

usage: build_ticks_m1.py <ticks_dir> <out.parquet>
Output index: minute start, New York wall time (naive). Columns: bo bh bl bc (bid OHLC), ao ah al ac (ask OHLC),
sp_med sp_open sp_max (spread in index points: median over the minute, at the first tick, maximum), n (ticks).
"""
import glob, os, sys
import numpy as np, pandas as pd

src, out = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(src, "year=*", "month=*", "*.parquet")))
parts = []
for i, f in enumerate(files):
    t = pd.read_parquet(f, columns=["timestamp", "bid_price", "ask_price"])
    t = t[(t.bid_price > 0) & (t.ask_price >= t.bid_price)]
    t = t.sort_values("timestamp", kind="stable")
    ny = t.timestamp.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
    m = ny.dt.floor("min").values
    sp = (t.ask_price - t.bid_price).values
    g = pd.DataFrame({"m": m, "b": t.bid_price.values, "a": t.ask_price.values, "sp": sp}).groupby("m", sort=True)
    agg = g.agg(bo=("b", "first"), bh=("b", "max"), bl=("b", "min"), bc=("b", "last"),
                ao=("a", "first"), ah=("a", "max"), al=("a", "min"), ac=("a", "last"),
                sp_med=("sp", "median"), sp_open=("sp", "first"), sp_max=("sp", "max"), n=("b", "size"))
    parts.append(agg)
    if i % 20 == 0:
        print(i, len(files), os.path.basename(f), len(t), flush=True)
d = pd.concat(parts)
# a minute can be split across two part files: merge the pieces
if d.index.duplicated().any():
    d = d.groupby(level=0, sort=True).agg(bo=("bo", "first"), bh=("bh", "max"), bl=("bl", "min"), bc=("bc", "last"),
                                          ao=("ao", "first"), ah=("ah", "max"), al=("al", "min"), ac=("ac", "last"),
                                          sp_med=("sp_med", "median"), sp_open=("sp_open", "first"),
                                          sp_max=("sp_max", "max"), n=("n", "sum"))
d = d.sort_index()
d.index.name = "time"
d.to_parquet(out)
print("written", out, len(d), d.index.min(), d.index.max(), "ticks", int(d.n.sum()))
