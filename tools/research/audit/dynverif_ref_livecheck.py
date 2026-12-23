#!/usr/bin/env python3
"""
dynverif_ref_livecheck.py -- differential test of the engine and cost helper that are on disk NOW (both were
rewritten while the auditor's report was being verified, so that report does not cover them).

My own implementation (dynverif_ref_mine.py) is put in the reading the new code documents:
   first bar 09:30 or 09:31; PC and sizing closes from every cash session; sigma over exactly 14 valid sessions,
   early closes frozen at 12:59; no bands when the 14 sessions span more than max_age(14) calendar days; no exposure
   when the 15 closes of the volatility span more than max_age(15) days; band of the last existing bar; flat exit on
   the next bar; cost model 'now': median of so/o over the bars with a spread = target, flat target elsewhere.
and compared trade by trade and day by day with the live engine.  The live files are only imported, never written.

Run from the repository root:  python3 tools/research/audit/dynverif_ref_livecheck.py
Reads data/idx_dv only (idx_dir is always passed explicitly).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import os
import sys
import time
from dataclasses import replace

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
IDX_DV = os.path.join(ROOT, "data", "idx_dv")
assert IDX_DV.endswith(os.path.join("data", "idx_dv"))
T0 = time.time()
KW = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
START, END = dt.date(2013, 1, 1), dt.date(2023, 12, 31)


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


LIVE = {n: md5(os.path.join(ROOT, "tools", "research", n)) for n in ("oprdyn.py", "oprlib.py")}
sys.path.insert(0, os.path.join(ROOT, "tools", "research"))
import oprlib as LL            # noqa: E402
import oprdyn as DL            # noqa: E402
sys.path.insert(0, HERE)
import dynverif_ref_mine as M  # noqa: E402


def main():
    print(f"live files at {time.strftime('%H:%M:%S', time.gmtime())} UTC: oprdyn.py md5 {LIVE['oprdyn.py']}, oprlib.py md5 {LIVE['oprlib.py']}")
    a14, a15 = int(DL.Session.max_age(14)), int(DL.Session.max_age(15))
    print(f"max_age(14) = {a14} days, max_age(15) = {a15} days")
    d = LL.load("US100", idx_dir=IDX_DV)
    B = M.load(os.path.join(IDX_DV, "US100.parquet"))
    reading = replace(M.ENGINE, pc_valid_only=False, size_valid_only=False, sigma_min=14, max_age=a14, vol_max_age=a15)
    for model in ("hist", "now"):
        data = d if model == "hist" else LL.with_costs(d, "now", target_bps=0.50)
        Bm = B if model == "hist" else M.rescaled_open(B, 0.50)
        if model == "now":
            ses = (d.mod >= 570) & (d.mod < 960)
            so = np.full((B.nd, M.N), np.nan)
            sc = np.full((B.nd, M.N), np.nan)
            so[B.row, B.col] = data.so[ses]
            sc[B.row, B.col] = data.sc[ses]
            print(f"[now] spreads of the live helper versus my own rescaling over {int(B.has.sum())} session bars: max |so diff| "
                  f"{float(np.nanmax(np.abs(so - Bm.so))):.3g}, max |sc diff| {float(np.nanmax(np.abs(sc - Bm.sc))):.3g}; "
                  f"my yearly factors 2013 {Bm.factor[2013]:.5f} ... 2023 {Bm.factor[2023]:.5f}")
        S = DL.Session(data)
        ub, lb = S.noise_bands(14, 1.0)
        dm = data.subset("2013-01-01", "2024-01-01")
        tr = DL.run_dyn(S, ub, lb, days_mask=dm, **KW)
        eng = pd.DataFrame({"date": [pd.Timestamp(x).date() for x in tr["date"].values], "dir": tr["dir"].astype(int).values,
                            "entry_min": tr["entry_min"].astype(int).values, "exit_min": tr["exit_min"].astype(int).values,
                            "entry": tr["fill"].values, "exit": tr["exit"].values, "ret": tr["ret"].values})
        mine = M.Strategy(Bm, reading)
        tm = mine.run(START, END)
        ex, bad = M.compare(M.keyset(tm), M.keyset(eng))
        mx = 0.0
        km, ke = M.keyset(tm), M.keyset(eng)
        for day in km:
            if day in ke and len(km[day]) == len(ke[day]):
                for x, y in zip(km[day], ke[day]):
                    mx = max(mx, abs(x[3] - y[3]), abs(x[4] - y[4]))
        dr = DL.daily_returns(tr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0)
        dl = mine.daily(tm, START, END)
        same = [x.date() for x in dr.index] == list(dl["date"])
        dd = float(np.max(np.abs(dr.values - dl["ret"].to_numpy()))) if same else float("nan")
        print(f"[{model}] live engine {len(eng)} trades (mean {1e4 * eng['ret'].mean():+.4f} bp, sum {eng['ret'].sum():+.5f}) | mine {len(tm)} trades "
              f"(mean {1e4 * tm['ret'].mean():+.4f} bp, sum {tm['ret'].sum():+.5f}) | exact matches {ex}, days that differ {len(bad)} {[str(x) for x in bad][:12]}, "
              f"largest fill difference {mx:.3g} | daily returns: same {len(dl)} days {same}, max |diff| {dd:.3g}, sessions with exposure 0: engine "
              f"{int((np.nan_to_num(np.minimum(4.0, 0.02 / S.daily_vol(14)), nan=0.0)[S.ok & dm] == 0).sum())}, mine {int((dl['expo'] == 0).sum())}")
        for lab, a, b in (("DESIGN", 2013, 2019), ("VALID", 2020, 2023)):
            m2 = data.subset(f"{a}-01-01", f"{b + 1}-01-01")
            t = tr[m2[tr["day_idx"].values]]
            p = DL.perf(DL.daily_returns(t, S, "vol", days_mask=m2, target=0.02, max_lev=4.0))
            s = dl[dl["date"].map(lambda x: a <= x.year <= b)].reset_index(drop=True)
            cg, mdd = M.cagr_dd(s)
            sm = M.summary(tm, a, b)
            print(f"   {lab}: live engine n={len(t)} mean={1e4 * t['ret'].mean():+.4f}bp Sharpe={p['sharpe']} CAGR={float(p['cagr'])}% DD={p['dd']}% | "
                  f"mine n={sm['n']} mean={sm['mean_bp']:+.4f}bp Sharpe={M.sharpe(s['ret']):.3f} CAGR={cg:.2f}% DD={mdd:.1f}%")
    print(f"total run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
