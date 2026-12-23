#!/usr/bin/env python3
"""
dynref_costs.py -- audit of the cost-model helper oprlib.with_costs(d, "now",
target_bps=0.50) and independent reproduction of the author's numbers.

  1. prices untouched (and the source object not mutated)
  2. median session spread per year before / after, computed independently from the raw parquet
  3. what is NOT rescaled: zero-spread bars, the spread actually paid at the fills
  4. the author's numbers with the "now" model, engine versus reference (independent rescaling)
  5. effect of every engine deviation under the "now" model

Run from the repository root:  python3 tools/research/audit/dynref_costs.py
Reads data/idx_dv only.
"""
from __future__ import annotations

import datetime as dt
import math
import time

import numpy as np
import pandas as pd

import dynref_common as C
import dynref_ref as R

T0 = time.time()
TARGET = 0.50


def section(title):
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)


def raw_session_frame():
    """raw parquet + New York day / minute computed with zoneinfo (independent of oprlib)"""
    df = pd.read_parquet(C.parquet_path("US100"))
    ts = df["ts"].to_numpy()
    hours = np.unique(ts // 3600)
    off_h = {int(h): int(dt.datetime.fromtimestamp(int(h) * 3600, R.NY).utcoffset().total_seconds()) for h in hours}
    off = np.array([off_h[int(h)] for h in (ts // 3600)], dtype=np.int64)
    loc = ts + off
    df["day"] = loc // 86400
    df["min"] = (loc % 86400) // 60
    df["year"] = (pd.to_datetime(df["day"].to_numpy() * 86400, unit="s")).year
    return df


def period_stats(trades: pd.DataFrame, daily: pd.DataFrame, a: int, b: int) -> str:
    t = trades[trades["date"].map(lambda d: a <= d.year <= b)]
    dd = daily[daily["date"].map(lambda d: a <= d.year <= b)]
    return f"n={len(t):4d} mean={1e4 * t['ret'].mean():+.3f}bp Sharpe={R.sharpe(dd):.3f}"


def main():
    import oprlib as L
    import oprdyn as Dn

    raw = raw_session_frame()
    sess = raw[(raw["min"] >= 570) & (raw["min"] <= 959)]

    d = C.engine_load("US100")
    before = {k: getattr(d, k).copy() for k in ("ts", "o", "h", "l", "c", "so", "sh", "sl", "sc", "vol")}
    dn = L.with_costs(d, "now", target_bps=TARGET)

    # ------------------------------------------------------------------ 1
    section("1. prices untouched, source not mutated")
    for k in ("ts", "o", "h", "l", "c", "vol"):
        same_now = np.array_equal(getattr(dn, k), before[k])
        same_src = np.array_equal(getattr(d, k), before[k])
        same_raw = np.array_equal(before[k], raw[k].to_numpy().astype(before[k].dtype))
        print(f"  {k:<3s} 'now' copy == loaded: {same_now} (same memory: {np.shares_memory(getattr(dn, k), getattr(d, k))}); "
              f"loaded object unchanged: {same_src}; loaded == raw parquet column: {same_raw}")
    for k in ("so", "sh", "sl", "sc"):
        print(f"  {k:<3s} loaded object unchanged after with_costs: {np.array_equal(getattr(d, k), before[k])}; "
              f"'now' copy differs from recorded on {int((getattr(dn, k) != before[k]).sum())} of {len(before[k])} bars; "
              f"loaded == raw parquet column: {np.array_equal(before[k], raw[k].to_numpy())}")
    for k in ("mod", "bar_day", "i0", "i1", "days", "flatcap", "atr"):
        print(f"  {k:<8s} identical in the 'now' copy: {np.array_equal(getattr(dn, k), getattr(d, k))}")
    Sh = Dn.Session(d)
    Sn = Dn.Session(dn)
    ubh, lbh = Sh.noise_bands(14, 1.0)
    ubn, lbn = Sn.noise_bands(14, 1.0)
    print(f"  bands identical with both cost models: {np.array_equal(ubh, ubn, equal_nan=True) and np.array_equal(lbh, lbn, equal_nan=True)}; "
          f"the session view of the 'now' copy carries the rescaled spreads: {np.array_equal(Sn.v['so'], dn.so[(dn.mod >= 570) & (dn.mod < 960)])}"
          f" and not the recorded ones: {not np.array_equal(Sn.v['so'], Sh.v['so'])}")

    # ------------------------------------------------------------------ 2
    section("2. median session spread per year, basis points of the price (independent computation on the raw parquet)")
    m_eng = (d.mod >= 570) & (d.mod < 960)
    print(f"session bars: engine mask {int(m_eng.sum())}, independent New York conversion {len(sess)}, "
          f"same bars: {np.array_equal(np.flatnonzero(m_eng), sess.index.to_numpy())}")
    idx = sess.index.to_numpy()
    yr = sess["year"].to_numpy()
    cal = {}
    for y in range(2012, 2024):
        cal.update(R.us_market_holidays(y))
    day_date = [dt.date(1970, 1, 1) + dt.timedelta(days=int(x)) for x in np.unique(sess["day"].to_numpy())]
    cash_days = {x for x in day_date if x.weekday() < 5 and x not in cal}
    is_cash = np.array([(dt.date(1970, 1, 1) + dt.timedelta(days=int(x))) in cash_days for x in sess["day"].to_numpy()])
    eng_med_before = L.session_spread_bps(d)
    eng_med_after = L.session_spread_bps(dn)
    scale = {}
    print(f"{'year':>5s} {'bars':>7s} {'rec. sc/c':>10s} {'factor':>9s} | after: {'sc/c':>7s} {'so/o':>7s} {'sh/h':>7s} {'sl/l':>7s} "
          f"{'sc/c cash days':>14s} {'mean so/o':>10s} | {'engine fn':>9s} | {'zero so rec.':>12s} {'zero so now':>11s}")
    for y in range(2012, 2024):
        k = idx[yr == y]
        kc = idx[(yr == y) & is_cash]
        med_b = float(np.median(before["sc"][k] / before["c"][k] * 1e4))
        f = TARGET / med_b if med_b > 0.05 else 0.0
        scale[y] = f
        a_sc = float(np.median(dn.sc[k] / dn.c[k] * 1e4))
        a_so = float(np.median(dn.so[k] / dn.o[k] * 1e4))
        a_sh = float(np.median(dn.sh[k] / dn.h[k] * 1e4))
        a_sl = float(np.median(dn.sl[k] / dn.l[k] * 1e4))
        a_cash = float(np.median(dn.sc[kc] / dn.c[kc] * 1e4))
        mean_so = float(np.mean(dn.so[k] / dn.o[k] * 1e4))
        z_b = float((before["so"][k] == 0).mean())
        z_a = float((dn.so[k] == 0).mean())
        print(f"{y:>5d} {len(k):>7d} {med_b:>10.4f} {f:>9.5f} | {'':6s} {a_sc:>7.4f} {a_so:>7.4f} {a_sh:>7.4f} {a_sl:>7.4f} "
              f"{a_cash:>14.4f} {mean_so:>10.4f} | {eng_med_after.loc[y]:>9.4f} | {100 * z_b:>11.2f}% {100 * z_a:>10.2f}%")
        assert abs(eng_med_before.loc[y] - med_b) < 1e-12
    # the rescaling is exactly multiplicative per year
    worst = 0.0
    for y in range(2013, 2024):
        k = np.flatnonzero(d.bar_day.astype("datetime64[Y]").astype(int) + 1970 == y)
        for fld in ("so", "sh", "sl", "sc"):
            worst = max(worst, float(np.max(np.abs(getattr(dn, fld)[k] - before[fld][k] * scale[y]))))
    k12 = np.flatnonzero(d.bar_day.astype("datetime64[Y]").astype(int) + 1970 == 2012)
    flat12 = float(np.max(np.abs(dn.so[k12] - TARGET * 1e-4 * d.c[k12])))
    print(f"2013-2023: max |now - recorded x factor(year)| over all bars and the four spread fields: {worst:.3g}; "
          f"2012 (no recorded spread): max |now - 0.5bp x close|: {flat12:.3g}")

    # ------------------------------------------------------------------ 3
    section("3. what the rescaling leaves as it is")
    z = sess[(sess["so"] == 0) & (sess["year"] >= 2013)]
    zd = sorted({dt.date(1970, 1, 1) + dt.timedelta(days=int(x)) for x in z["day"].unique()})
    print(f"session bars with a recorded spread of exactly 0 from 2013 on: {len(z)} bars on {len(zd)} days, "
          f"from {zd[0]} to {zd[-1]}" if len(z) else "no zero-spread session bar from 2013 on")
    y13 = sess[sess["year"] == 2013]
    nz = y13[y13["sc"] > 0]
    print(f"2013: median recorded sc/c over all session bars {np.median(y13['sc'] / y13['c'] * 1e4):.4f} bp, "
          f"over the bars with a spread {np.median(nz['sc'] / nz['c'] * 1e4):.4f} bp "
          f"-> after rescaling the bars with a spread have a median of "
          f"{np.median(nz['sc'] / nz['c'] * 1e4) * scale[2013]:.4f} bp and the others cost 0")

    # trades of the engine under the three cost models (same decisions, other fills)
    dz = L.with_costs(d, "zero")
    runs = {}
    for name, data in (("hist", d), ("now", dn), ("zero", dz)):
        S, ub, lb, dm, tr = C.engine_run(data)
        runs[name] = (S, dm, tr, C.engine_trades_frame(tr))
    keys = {n: list(zip(r[3]["date"], r[3]["dir"], r[3]["entry_min"], r[3]["exit_min"])) for n, r in runs.items()}
    print(f"same trades (date, direction, entry minute, exit minute) under hist / now / zero: "
          f"{keys['hist'] == keys['now'] == keys['zero']} ({len(keys['hist'])} trades)")
    En, Eh, Ez = runs["now"][3], runs["hist"][3], runs["zero"][3]
    cost_now = (Ez["ret"].values - En["ret"].values) * 1e4
    cost_hist = (Ez["ret"].values - Eh["ret"].values) * 1e4
    years = np.array([x.year for x in En["date"]])
    print(f"{'year':>5s} {'trades':>6s} | cost per round trip, bp: {'now mean':>9s} {'now median':>10s} {'now max':>8s} "
          f"{'zero-cost trades':>16s} | {'recorded mean':>13s} {'recorded median':>15s} | gross mean bp {'':3s} net now {'':2s} net recorded")
    for y in range(2013, 2024):
        k = years == y
        print(f"{y:>5d} {int(k.sum()):>6d} | {'':24s} {cost_now[k].mean():>9.4f} {np.median(cost_now[k]):>10.4f} {cost_now[k].max():>8.3f} "
              f"{int((cost_now[k] == 0).sum()):>16d} | {cost_hist[k].mean():>13.4f} {np.median(cost_hist[k]):>15.4f} | "
              f"{1e4 * Ez['ret'].values[k].mean():>+12.4f} {1e4 * En['ret'].values[k].mean():>+10.4f} {1e4 * Eh['ret'].values[k].mean():>+12.4f}")
    for lab, a, b in (("DESIGN 2013-2019", 2013, 2019), ("VALID 2020-2023", 2020, 2023), ("2013-2023", 2013, 2023)):
        k = (years >= a) & (years <= b)
        print(f"  {lab:<17s} trades {int(k.sum())}: cost now mean {cost_now[k].mean():.4f} bp (median {np.median(cost_now[k]):.4f}), "
              f"recorded mean {cost_hist[k].mean():.4f} bp; gross {1e4 * Ez['ret'].values[k].mean():+.4f} bp, "
              f"net now {1e4 * En['ret'].values[k].mean():+.4f} bp, net recorded {1e4 * Eh['ret'].values[k].mean():+.4f} bp")
    zc = En[(cost_now == 0)]
    if len(zc):
        print(f"trades that pay no spread at all under the 'now' model: {len(zc)}, from {zc['date'].min()} to {zc['date'].max()}; "
              f"charging them {TARGET} bp each would lower the DESIGN mean by {TARGET * len(zc) / int(((years >= 2013) & (years <= 2019)).sum()):.4f} bp per trade")
    # spread at the decision marks versus the whole session, after rescaling
    marks = sess[sess["min"].isin(list(range(600, 931, 30)) + [959]) & (sess["year"] >= 2014)]
    allb = sess[sess["year"] >= 2014]
    f_arr = allb["year"].map(scale).to_numpy()
    f_m = marks["year"].map(scale).to_numpy()
    print(f"2014-2023, after rescaling: median so/o over all session bars {np.median(allb['so'] * f_arr / allb['o'] * 1e4):.4f} bp, "
          f"at the bars where fills happen (10:00, 10:30, ..., 15:30, 15:59) {np.median(marks['so'] * f_m / marks['o'] * 1e4):.4f} bp "
          f"(mean {np.mean(marks['so'] * f_m / marks['o'] * 1e4):.4f} bp)")

    # ------------------------------------------------------------------ 4
    section("4. the author's numbers with the 'now' model (claimed: DESIGN 1427 trades +3.68 bp Sharpe 1.11; VALID 899 trades +4.57 bp Sharpe 1.53)")
    S, dm, tr, E = runs["now"]
    for lab, a, b in (("DESIGN", "2013-01-01", "2020-01-01"), ("VALID", "2020-01-01", "2024-01-01")):
        mask = dn.subset(a, b)
        S2, ub2, lb2, dm2, tr2 = C.engine_run(dn, a, b)
        dr = Dn.daily_returns(tr2, S2, "vol", days_mask=dm2, target=0.02, max_lev=4.0)
        print(f"  engine {lab:<6s}: {Dn.trade_stats(tr2)}  {Dn.perf(dr)}")
    days_now = R.load_days(C.parquet_path("US100"), spread_scale=scale)
    dE = C.by_day(E)
    res = {}
    for name, cfg in (("ENGINE_LIKE", R.ENGINE_LIKE), ("SPEC", R.SPEC)):
        ref = R.Reference(days_now, cfg)
        t = ref.run(C.START, C.END)
        daily = ref.daily_returns(t, C.START, C.END)
        res[name] = (t, daily)
        mc = C.match_counts(C.by_day(t), dE)
        print(f"  reference {name:<11s} (independent rescaling) vs engine 'now': reference {mc['n_a']} engine {mc['n_b']} exact {mc['exact']} "
              f"| DESIGN {period_stats(t, daily, 2013, 2019)} | VALID {period_stats(t, daily, 2020, 2023)} "
              f"| all {period_stats(t, daily, 2013, 2023)}")

    # ------------------------------------------------------------------ 5
    section("5. effect of each engine deviation under the 'now' model (one switch put back to the literal reading)")
    t, daily = res["ENGINE_LIKE"]
    print(f"  {'engine as it is':<52s} DESIGN {period_stats(t, daily, 2013, 2019)} | VALID {period_stats(t, daily, 2020, 2023)}")
    for sw, lab in (("pc_from_valid_only", "S3 PC = close of the previous cash session"),
                    ("sigma_early_cutoff", "S2 early-close days not frozen in sigma"),
                    ("first_bar_max", "S1 09:30 bar required"),
                    ("size_from_valid_only", "S7 sizing closes from every cash session"),
                    ("missing_band", "S4 band of minute M-1"),
                    ("flat_missing", "S5 flat bar missing"),
                    (("pc_from_valid_only", "size_from_valid_only"), "S3 + S7 (one fix: close of every cash session)")):
        ref = R.Reference(days_now, R.flip(R.ENGINE_LIKE, sw, R.SPEC))
        t2 = ref.run(C.START, C.END)
        d2 = ref.daily_returns(t2, C.START, C.END)
        print(f"  {lab:<52s} DESIGN {period_stats(t2, d2, 2013, 2019)} | VALID {period_stats(t2, d2, 2020, 2023)}")
    t, daily = res["SPEC"]
    print(f"  {'all of them (reference SPEC)':<52s} DESIGN {period_stats(t, daily, 2013, 2019)} | VALID {period_stats(t, daily, 2020, 2023)}")
    print(f"\ntotal run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
