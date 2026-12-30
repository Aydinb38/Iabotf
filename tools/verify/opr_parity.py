#!/usr/bin/env python3
"""Parity check between the research engine (tools/research/oprdyn.py) and the Expert Advisor IABot_OPR.mq5 running in
the MQL5 emulator: both read the SAME M1 file (bid OHLC + recorded spread, server time = New York + 7 h) and must take
the same trades, minute for minute and price for price.

usage: opr_parity.py --emu build/opr/emu --data data/m1/US100_DUKA.csv [--symbol US100] [--from 2013-01-01]
                     [--to 2023-12-31] [--mode dynamic|classic] [--anchor open|prev] [--stop-k 1.0] [--tol 0.02]
                     [--out trades.csv]
Exit code 0 when at least 99 % of the trades match on both sides, 1 otherwise.
"""
import argparse
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "research"))
import oprlib as L          # noqa: E402
import oprdyn as D          # noqa: E402


def load_emulator_csv(path, symbol, point=0.01):
    """Builds the research Data object from an emulator M1 file (same bars, same spreads as the EA sees)."""
    df = pd.read_csv(path)
    wall = pd.to_datetime(df["time"].values - 7 * 3600, unit="s")          # server time is New York + 7 h all year
    utc = pd.DatetimeIndex(wall).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
    keep = ~utc.isna()
    df = df[keep].reset_index(drop=True)
    ts = utc[keep].as_unit("s").asi8.astype(np.int64)
    sp = np.maximum(1.0, df["spread"].to_numpy(dtype=np.float64)) * point
    out = pd.DataFrame({"ts": ts, "o": df["open"].values, "h": df["high"].values, "l": df["low"].values, "c": df["close"].values,
                        "so": sp, "sh": sp, "sl": sp, "sc": sp, "vol": np.zeros(len(df))})
    data = L.Data(symbol, out, "America/New_York", 570, 960)
    L.apply_calendar(data)
    data.server_time = df["time"].to_numpy(dtype=np.int64)
    return data


def to_server(data, ts):
    """Server time of the bars whose UTC time is ts."""
    return data.server_time[np.searchsorted(data.ts, np.asarray(ts, dtype=np.int64))]


def python_trades(data, a, mode, stop_k, date_from, date_to):
    sess = D.Session(data)
    if mode == "dynamic":
        ub, lb = sess.noise_bands(a.lookback, a.vm, True, anchor=a.anchor or "open")
    else:
        ub, lb = sess.range_bands(a.range_minutes, 0.0)
    sd = stop_k * sess.daily_vol(14) * sess.O if stop_k > 0 else None
    mask = data.subset(date_from, date_to) & sess.tradable(14)     # the EA needs the daily volatility in both modes
    tr = D.run_dyn(sess, ub, lb, days_mask=mask, stop_dist=sd, first=570 + a.first, step=a.step, xstep=a.step,
                   last_entry=960, flat_time=960 - a.flat_before, trail=3)
    return pd.DataFrame({"py_open_t": to_server(data, tr["entry_ts"].values), "py_close_t": to_server(data, tr["exit_ts"].values),
                         "py_dir": tr["dir"].values.astype(int), "py_fill": tr["fill"].values, "py_exit": tr["exit"].values,
                         "py_reason": tr["reason"].map(L.REASONS).values})


def emulator_trades(a, mode, stop_k, date_from, date_to, out_csv):
    cmd = [a.emu, "--symbol", a.symbol, "--data", a.data, "--from", date_from, "--to", date_to, "--deposit", "100000000",
           "--leverage", "100", "--quiet", "--trades", out_csv,
           "--set", "InpRiskMode=2", "--set", "InpFixedLot=1", "--set", "InpMaxSpreadPct=0", "--set", "InpMaxDailyLossPct=0",
           "--set", "InpMaxDrawdownPct=0", "--set", f"InpStopVolMult={stop_k}", "--set", f"InpMode={0 if mode == 'dynamic' else 1}",
           "--set", f"InpLookbackDays={a.lookback}", "--set", f"InpBandMult={a.vm}", "--set", f"InpRangeMinutes={a.range_minutes}",
           "--set", f"InpFirstDecisionMin={a.first}", "--set", f"InpStepMin={a.step}", "--set", f"InpFlatBeforeCloseMin={a.flat_before}"]
    if a.anchor is not None:
        cmd += ["--set", f"InpAnchor={1 if a.anchor == 'prev' else 0}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"emulator failed ({r.returncode}): {r.stderr[-2000:]}")
    em = pd.read_csv(out_csv)

    def epoch(col):
        return pd.to_datetime(em[col], format="%Y.%m.%d %H:%M:%S").dt.as_unit("s").astype("int64").values

    return pd.DataFrame({"ea_open_t": epoch("open_time"), "ea_close_t": epoch("close_time"),
                         "ea_dir": np.where(em["type"].values == "BUY", 1, -1), "ea_fill": em["open"].values, "ea_exit": em["close"].values,
                         "ea_reason": em["exit"].values})


def compare(py, em, tol):
    """Matches the trades on (entry minute, direction); returns the merged frame, the matched and the differing rows."""
    py = py.assign(key=py["py_open_t"].astype(np.int64) // 60 * 10 + (py["py_dir"] > 0))
    em = em.assign(key=em["ea_open_t"].astype(np.int64) // 60 * 10 + (em["ea_dir"] > 0))
    m = py.merge(em, on="key", how="outer", indicator=True)
    both = m[m["_merge"] == "both"].copy()
    diff = ((both["py_fill"] - both["ea_fill"]).abs() > tol) | ((both["py_exit"] - both["ea_exit"]).abs() > tol) | \
           ((both["py_close_t"] - both["ea_close_t"]).abs() >= 60)
    return m, both, both[diff]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emu", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--symbol", default="US100")
    ap.add_argument("--from", dest="date_from", default="2013-01-01")
    ap.add_argument("--to", dest="date_to", default="2023-12-31")
    ap.add_argument("--mode", default="dynamic", choices=["dynamic", "classic"])
    ap.add_argument("--stop-k", type=float, default=1.0)
    ap.add_argument("--lookback", type=int, default=14)
    ap.add_argument("--vm", type=float, default=1.0)
    ap.add_argument("--anchor", default=None, choices=["open", "prev"],
                    help="zone anchor; without it the EA's own default is used and the research side assumes 'open'")
    ap.add_argument("--range-minutes", type=int, default=15)
    ap.add_argument("--first", type=int, default=30)
    ap.add_argument("--step", type=int, default=30)
    ap.add_argument("--flat-before", type=int, default=5)
    ap.add_argument("--tol", type=float, default=0.02)
    ap.add_argument("--out", default="")
    ap.add_argument("--show", type=int, default=15)
    a = ap.parse_args()

    data = load_emulator_csv(a.data, a.symbol)
    py = python_trades(data, a, a.mode, a.stop_k, a.date_from, a.date_to)
    with tempfile.TemporaryDirectory() as tmp:
        em = emulator_trades(a, a.mode, a.stop_k, a.date_from, a.date_to, a.out or os.path.join(tmp, "trades.csv"))
    m, both, bad = compare(py, em, a.tol)
    only_py = m[m["_merge"] == "left_only"]
    only_em = m[m["_merge"] == "right_only"]
    n_ok = len(both) - len(bad)
    print(f"mode {a.mode}, anchor {a.anchor or 'open'}, {a.lookback} sessions x {a.vm}, stop {a.stop_k} x vol, {a.date_from} -> {a.date_to}")
    print(f"research engine : {len(py)} trades | emulator (EA) : {len(em)} trades")
    print(f"identical       : {n_ok}  ({100.0 * n_ok / max(1, len(py)):.2f} % of the research trades, {100.0 * n_ok / max(1, len(em)):.2f} % of the EA trades)")
    print(f"same entry, different fill or exit : {len(bad)} | only in research : {len(only_py)} | only in EA : {len(only_em)}")
    if len(both):
        r_py = both["py_dir"] * (both["py_exit"] - both["py_fill"]) / both["py_fill"]
        r_em = both["ea_dir"] * (both["ea_exit"] - both["ea_fill"]) / both["ea_fill"]
        print(f"sum of returns on the matched trades: research {r_py.sum() * 100:+.3f} %  EA {r_em.sum() * 100:+.3f} %")
    pd.set_option("display.width", 250)

    def show(frame, cols, title):
        if len(frame) == 0:
            return
        f = frame.head(a.show)[cols].copy()
        for c in f.columns:
            if c.endswith("_t"):
                f[c] = pd.to_datetime(f[c], unit="s").dt.strftime("%Y-%m-%d %H:%M")
        print("\n" + title + f" ({len(frame)}, server time):")
        print(f.to_string(index=False))

    show(bad, ["py_open_t", "py_dir", "py_fill", "ea_fill", "py_exit", "ea_exit", "py_close_t", "ea_close_t", "py_reason", "ea_reason"],
         "same entry, different fill or exit")
    show(only_py, ["py_open_t", "py_dir", "py_fill", "py_exit", "py_close_t", "py_reason"], "only in the research engine")
    show(only_em, ["ea_open_t", "ea_dir", "ea_fill", "ea_exit", "ea_close_t", "ea_reason"], "only in the EA")
    ok = n_ok >= 0.99 * len(py) and n_ok >= 0.99 * len(em) and len(py) > 0
    print("\nPARITY " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
