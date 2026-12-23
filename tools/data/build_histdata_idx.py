#!/usr/bin/env python3
"""Second, independent source for the index study: HistData M1 bid candles 2010 -> 2018-10 (public mirror
riknv/fx-m1-data, timestamps in EST = UTC-5 without daylight saving). Written with the same columns as
build_indices.py, with a zero spread (the research applies a cost model): <out_dir>/<SYMBOL>.parquet

usage: build_histdata_idx.py <fxm1_dir> <out_dir>
"""
import glob
import io
import os
import sys
import zipfile

import pandas as pd

MAP = {"US100": "nsxusd", "US500": "spxusd", "GER40": "grxeur", "FRA40": "frxeur", "UK100": "ukxgbp", "JP225": "jpxjpy"}

if __name__ == "__main__":
    src, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    for sym, code in MAP.items():
        frames = []
        for zp in sorted(glob.glob(os.path.join(src, code, f"DAT_ASCII_{code.upper()}_M1_*.zip"))):
            with zipfile.ZipFile(zp) as z:
                name = [n for n in z.namelist() if n.endswith(".csv")][0]
                frames.append(pd.read_csv(io.BytesIO(z.read(name)), sep=";", header=None, names=["dt", "o", "h", "l", "c", "v"]))
        d = pd.concat(frames, ignore_index=True)
        utc = pd.to_datetime(d["dt"], format="%Y%m%d %H%M%S") + pd.Timedelta(hours=5)
        d["ts"] = (utc - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)
        d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
        d["h"] = d[["o", "h", "l", "c"]].max(axis=1)
        d["l"] = d[["o", "h", "l", "c"]].min(axis=1)
        for k in ("so", "sh", "sl", "sc"):
            d[k] = 0.0
        d["vol"] = 0.0
        d[["ts", "o", "h", "l", "c", "so", "sh", "sl", "sc", "vol"]].to_parquet(os.path.join(out_dir, f"{sym}.parquet"), index=False)
        print(sym, len(d), utc.iloc[0], "->", utc.iloc[-1])
