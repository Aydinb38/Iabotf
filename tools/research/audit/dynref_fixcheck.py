#!/usr/bin/env python3
"""
dynref_fixcheck.py -- validates the fix proposed for the main finding of the
differential test (previous close taken from the previous VALID session instead
of the previous CASH session) WITHOUT touching oprdyn.py: the Session object is
patched in memory, the engine is re-run and compared with the reference in
which only that switch is put back to the literal reading.

Run from the repository root:  python3 tools/research/audit/dynref_fixcheck.py
Reads data/idx_dv only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import dynref_common as C
import dynref_ref as R


def cash_prev_close(data, S):
    """last bid close of the previous cash session (weekday, not a holiday, at least one bar between 09:30 and
    15:59; before 13:00 on an early close), whether or not that session had a 09:30 bar"""
    v = S.v
    om, cm = data.open_min, data.close_min
    nd = len(data.days)
    cash = ((v["i1"] - v["i0"]) > 0) & (data.flatcap > 0)
    Craw = np.full((nd, cm - om), np.nan)
    Craw[S.day_of, S.k] = v["c"]
    for dd in np.flatnonzero(cash & (data.flatcap < cm - 5)):
        Craw[dd, int(data.flatcap[dd] + 5 - om):] = np.nan
    lastc = pd.DataFrame(Craw).ffill(axis=1).iloc[:, -1].values
    last = np.where(cash, lastc, np.nan)
    return pd.Series(last).ffill().shift(1).values


def stats(E, lab):
    y = np.array([d.year for d in E["date"]])
    des, val = y <= 2019, y >= 2020
    return (f"{lab:<34s} n={len(E)} mean={1e4 * E['ret'].mean():+.4f}bp | DESIGN n={int(des.sum())} "
            f"mean={1e4 * E['ret'].values[des].mean():+.4f}bp | VALID n={int(val.sum())} mean={1e4 * E['ret'].values[val].mean():+.4f}bp")


def main():
    import oprlib as L
    import oprdyn as Dn
    d = C.engine_load("US100")
    scale = C.now_scale(0.5)
    for model in ("hist", "now"):
        data = d if model == "hist" else L.with_costs(d, "now", target_bps=0.50)
        days = R.load_days(C.parquet_path("US100"), spread_scale=None if model == "hist" else scale)
        print(f"\n===== cost model: {model} =====")
        S = Dn.Session(data)
        dm = data.subset("2013-01-01", "2024-01-01")
        ub, lb = S.noise_bands(14, 1.0)
        tr0 = Dn.run_dyn(S, ub, lb, days_mask=dm, **C.ENGINE_KW)
        E0 = C.engine_trades_frame(tr0)
        old_pc = S.prev_close.copy()
        S.prev_close = cash_prev_close(data, S)            # in-memory patch, nothing is written
        changed = np.flatnonzero(S.ok & dm & ~np.isclose(old_pc, S.prev_close, equal_nan=True))
        ub1, lb1 = S.noise_bands(14, 1.0)
        tr1 = Dn.run_dyn(S, ub1, lb1, days_mask=dm, **C.ENGINE_KW)
        E1 = C.engine_trades_frame(tr1)
        ref = R.Reference(days, R.flip(R.ENGINE_LIKE, "pc_from_valid_only", R.SPEC))
        T = ref.run(C.START, C.END)
        mc = C.match_counts(C.by_day(T), C.by_day(E1))
        print(stats(E0, "engine as it is"))
        print(stats(E1, "engine, previous close patched"))
        print(f"valid sessions whose previous close changes: {len(changed)}; days whose trades change: "
              f"{len(C.diff_days(C.by_day(E0), C.by_day(E1)))}")
        print(f"patched engine versus reference (ENGINE_LIKE with the literal previous close): reference {mc['n_a']} "
              f"engine {mc['n_b']} exact matches {mc['exact']}")
        for lab, a, b in (("DESIGN", "2013-01-01", "2020-01-01"), ("VALID", "2020-01-01", "2024-01-01")):
            m2 = data.subset(a, b)
            p0 = Dn.perf(Dn.daily_returns(tr0[m2[tr0["day_idx"].values]], S, "vol", days_mask=m2, target=0.02, max_lev=4.0))
            p1 = Dn.perf(Dn.daily_returns(tr1[m2[tr1["day_idx"].values]], S, "vol", days_mask=m2, target=0.02, max_lev=4.0))
            print(f"  {lab}: Sharpe {p0['sharpe']} -> {p1['sharpe']}, CAGR {float(p0['cagr'])} -> {float(p1['cagr'])}, "
                  f"max drawdown {p0['dd']} -> {p1['dd']}")


if __name__ == "__main__":
    main()
