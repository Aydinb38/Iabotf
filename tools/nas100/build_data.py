#!/usr/bin/env python3
"""Builds the Nasdaq 100 research datasets from the public sources fetched by tools/data/fetch_nas100.sh.

  data/nas100/cfd_m1.parquet   NAS100 CFD one-minute BID bars, New York wall time (naive), 2011 -> 2026-11
                               columns: open high low close spread(points of the index) spread_src src
  data/nas100/nq_m1.parquet    E-mini Nasdaq-100 futures (front month, unadjusted), New York time, 2010-06 -> 2026-11
  data/nas100/es_m1.parquet    E-mini S&P 500 futures, New York time, 2011-12 -> 2026-07 (cross-market robustness)
  data/m1/USTEC_MT5.csv        the CFD series for the MQL5 emulator: time = broker server time as Unix seconds
                               (New York + 7 h, i.e. GMT+2 in winter / GMT+3 during US daylight saving), spread in
                               MT5 points (1 point = 0.01). Stops before the reserve period (2025-07-01).
  data/m1/USTEC_MT5_complet.csv  the same series including the reserve period: read only by the final test

Sources (all public, credited in research/nas100/sources.csv):
  2011-2015  HistData NSXUSD M1 bid bars (mirror riknv/fx-m1-data), stamped in New York time (checked: the 09:30
             minute is the widest of the session in winter, summer and in the weeks where US and EU clocks differ)
  2016-2026  Darthh/Nasdaq-QQQ-Options-Data nas100-m1 (HistData bars, gap sessions filled from Dukascopy), New York time
  spread     2021-05-25 -> 2026-05-24: real median bid/ask spread of each minute (Dukascopy ticks,
             CarlosSilva1/ustech-ticks, CC BY 4.0). Elsewhere: median spread of the same minute of the day measured
             on the nearest 12 months of ticks (the feed keeps a near-constant spread in points: 1.4 in the cash
             session and 3.4 outside it from 2021 to 2024).

usage: build_data.py [--raw data/raw] [--out data]
"""
import argparse, glob, io, os, zipfile
import numpy as np
import pandas as pd


def load_histdata_zip(zp):
    with zipfile.ZipFile(zp) as z:
        name = [n for n in z.namelist() if n.endswith(".csv")][0]
        df = pd.read_csv(io.BytesIO(z.read(name)), sep=";", header=None,
                         names=["dt", "open", "high", "low", "close", "vol"])
    df.index = pd.to_datetime(df["dt"], format="%Y%m%d %H%M%S")
    df.index.name = "time"
    return df[["open", "high", "low", "close"]]


def clean_bars(d):
    d = d[~d.index.duplicated(keep="first")].sort_index()
    d = d[(d.open > 0) & (d.high > 0) & (d.low > 0) & (d.close > 0)].copy()
    d["high"] = d[["open", "high", "low", "close"]].max(axis=1)
    d["low"] = d[["open", "high", "low", "close"]].min(axis=1)
    return d


def despike(d, label):
    """Rebuilds isolated feed spikes: a bar whose range is > 12x the local median range AND that is not continuous
    with its neighbours (close jumps back to the previous level). Real news bars stay continuous and are kept."""
    rng = (d.high - d.low).values
    med = pd.Series(rng).rolling(31, center=True, min_periods=5).median().values
    med = np.maximum(med, d.close.values * 2e-5)
    prev_c = np.r_[d.close.values[0], d.close.values[:-1]]
    next_o = np.r_[d.open.values[1:], d.close.values[-1]]
    body_hi = np.maximum(d.open.values, d.close.values)
    body_lo = np.minimum(d.open.values, d.close.values)
    wick_up = d.high.values - body_hi
    wick_dn = body_lo - d.low.values
    lone_wick = ((wick_up > 10 * med) | (wick_dn > 10 * med)) & (np.abs(d.close.values - prev_c) < 4 * med) \
                & (np.abs(next_o - d.close.values) < 4 * med)
    n = int(lone_wick.sum())
    if n:
        d.loc[lone_wick & (wick_up > 10 * med), "high"] = (body_hi + med)[lone_wick & (wick_up > 10 * med)]
        d.loc[lone_wick & (wick_dn > 10 * med), "low"] = (body_lo - med)[lone_wick & (wick_dn > 10 * med)]
    print(f"  {label}: {n} isolated wick spike(s) rebuilt out of {len(d)} bars")
    return d


def build_cfd(raw, out):
    parts = []
    for y in range(2011, 2016):
        h = load_histdata_zip(os.path.join(raw, "fxm1", "nsxusd", f"DAT_ASCII_NSXUSD_M1_{y}.zip"))
        h["src"] = "histdata"
        parts.append(h)
    files = sorted(glob.glob(os.path.join(raw, "darthh", "nasdaq100", "nas100-m1", "*", "*.parquet")))
    for f in files:
        p = pd.read_parquet(f)
        p.index.name = "time"
        p["src"] = "darthh"
        parts.append(p[["open", "high", "low", "close", "src"]])
    d = clean_bars(pd.concat(parts))
    d = despike(d, "cfd")
    # ---- spread per minute
    ticks = pd.read_parquet(os.path.join(out, "nas100", "ticks_m1.parquet"))
    sp = ticks["sp_med"].reindex(d.index)
    d["spread"] = sp
    d["spread_src"] = np.where(sp.notna(), "tick", "model")
    mod = ticks.index.hour * 60 + ticks.index.minute
    first = ticks[ticks.index < ticks.index.min() + pd.Timedelta(days=365)]
    last = ticks[ticks.index >= ticks.index.max() - pd.Timedelta(days=365)]
    prof_first = first.groupby(first.index.hour * 60 + first.index.minute).sp_med.median()
    prof_last = last.groupby(last.index.hour * 60 + last.index.minute).sp_med.median()
    dm = pd.Series(d.index.hour * 60 + d.index.minute, index=d.index)
    before = d.index < ticks.index.min()
    after = d.index > ticks.index.max()
    inside = ~before & ~after
    fill_first = dm.map(prof_first).fillna(float(prof_first.max()))
    fill_last = dm.map(prof_last).fillna(float(prof_last.max()))
    # inside the tick period a minute without ticks takes the profile of the year around it
    prof_all = ticks.groupby([ticks.index.year, mod]).sp_med.median()
    key = pd.MultiIndex.from_arrays([d.index.year, dm.values])
    fill_in = pd.Series(prof_all.reindex(key).values, index=d.index)
    fill_in = fill_in.fillna(fill_first)
    d.loc[before & d.spread.isna(), "spread"] = fill_first[before & d.spread.isna()]
    d.loc[after & d.spread.isna(), "spread"] = fill_last[after & d.spread.isna()]
    d.loc[inside & d.spread.isna(), "spread"] = fill_in[inside & d.spread.isna()]
    d["spread"] = d["spread"].clip(lower=0.2).round(3)
    os.makedirs(os.path.join(out, "nas100"), exist_ok=True)
    d.to_parquet(os.path.join(out, "nas100", "cfd_m1.parquet"))
    print(f"cfd_m1: {len(d)} bars {d.index.min()} -> {d.index.max()}, spread from ticks on "
          f"{100 * (d.spread_src == 'tick').mean():.1f}% of the bars")
    # ---- emulator CSV (server time = New York + 7 h)
    epoch = ((d.index + pd.Timedelta(hours=7)) - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)
    e = pd.DataFrame({"time": epoch.values, "open": d.open.values, "high": d.high.values, "low": d.low.values,
                      "close": d.close.values, "spread": np.round(d.spread.values * 100).astype(int)})
    os.makedirs(os.path.join(out, "m1"), exist_ok=True)
    # two files: the complete series (reserve period included, read only by the final test) and the working file,
    # cut where the research lock of tools/nas100/nasdata.py cuts (New York 2025-06-30 18:00), so that no emulator
    # run can read the reserve period by accident
    e.to_csv(os.path.join(out, "m1", "USTEC_MT5_complet.csv"), index=False, float_format="%.2f")
    keep = d.index < pd.Timestamp("2025-07-01") - pd.Timedelta(hours=6)
    e[keep].to_csv(os.path.join(out, "m1", "USTEC_MT5.csv"), index=False, float_format="%.2f")
    print("USTEC_MT5_complet.csv written:", len(e), "rows; USTEC_MT5.csv (before the reserve period):", int(keep.sum()), "rows")
    return d


def build_futures(raw, out):
    base = os.path.join(raw, "tkg", "research", "data")
    for sym, tz in (("nq", "America/New_York"), ("es", "UTC")):
        fs = sorted(glob.glob(os.path.join(base, "raw_15y", f"{sym}_1min_*.parquet")))
        d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
        stamp = d["Date"] + " " + d["Time"]
        if sym == "nq":   # documented export error: prices x100 during one week of February 2012
            m = (stamp >= "2012-02-05 18:00:00") & (stamp <= "2012-02-10 16:14:00")
            d.loc[m, ["Open", "High", "Low", "Close"]] *= 0.01
        t = pd.to_datetime(stamp)
        if tz == "UTC":
            t = t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)
        x = pd.DataFrame({"open": d.Open.values, "high": d.High.values, "low": d.Low.values, "close": d.Close.values,
                          "volume": d.Volume.values}, index=pd.DatetimeIndex(t.values, name="time"))
        x["src"] = "15y"
        if sym == "nq":   # extend with the research dataset (raw front month) after the end of the 15-year export
            ext = pd.concat([pd.read_parquet(os.path.join(base, f"nq_1min_2020_2026_{s}.parquet")) for s in ("dev", "oot")])
            et = pd.DatetimeIndex(ext.ts.dt.tz_localize(None).values, name="time")
            e = pd.DataFrame({"open": ext.open.values, "high": ext.high.values, "low": ext.low.values,
                              "close": ext.close.values, "volume": ext.volume.values}, index=et)
            e["src"] = "nt"
            x = pd.concat([x, e[e.index > x.index.max()]])
        x = x[~x.index.duplicated(keep="first")].sort_index()
        x = x[(x.open > 0) & (x.low > 0)]
        x.to_parquet(os.path.join(out, "nas100", f"{sym}_m1.parquet"))
        print(f"{sym}_m1: {len(x)} bars {x.index.min()} -> {x.index.max()}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="data")
    a = ap.parse_args()
    build_cfd(a.raw, a.out)
    build_futures(a.raw, a.out)
