#!/usr/bin/env python3
"""
dynverif_ref_costs.py -- verifier's re-derivation of the cost-model findings (F1/F2 numbers under 'now', F14, F15,
F16) with the verifier's own implementation and its own rescaling, against oprlib.with_costs and the engine.

Run from the repository root:  python3 tools/research/audit/dynverif_ref_costs.py
Reads data/idx_dv only.
"""
from __future__ import annotations

import datetime as dt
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
sys.path.insert(0, os.path.join(ROOT, "tools", "research"))
sys.path.insert(0, HERE)

import dynverif_ref_mine as M          # noqa: E402

T0 = time.time()
START, END = dt.date(2013, 1, 1), dt.date(2023, 12, 31)
KW = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)


def sec(t):
    print("\n" + "=" * 110 + "\n" + t + "\n" + "=" * 110)


def cell(S, tr, a, b):
    """n, mean bp, Sharpe, CAGR %, max drawdown % of the period [a, b] (years) for one of my runs"""
    dl = S.daily(tr, START, END)
    dl = dl[dl["date"].map(lambda x: a <= x.year <= b)].reset_index(drop=True)
    s = M.summary(tr, a, b)
    cg, dd = M.cagr_dd(dl)
    return f"n={s['n']:4d} mean={s['mean_bp']:+.4f}bp Sharpe={M.sharpe(dl['ret']):.3f} CAGR={cg:.2f}% DD={dd:.1f}%"


def eng_cell(Dn, d, a, b):
    S = Dn.Session(d)
    ub, lb = S.noise_bands(14, 1.0)
    dm = d.subset(a, b)
    tr = Dn.run_dyn(S, ub, lb, days_mask=dm, **KW)
    p = Dn.perf(Dn.daily_returns(tr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0))
    return tr, f"n={len(tr):4d} mean={1e4 * tr['ret'].mean():+.4f}bp Sharpe={p['sharpe']} CAGR={float(p['cagr'])}% DD={p['dd']}%"


def main():
    from dynverif_ref_frozen import L, Dn          # the engine as it was audited (see dynverif_ref_frozen.py)

    path = os.path.join(IDX_DV, "US100.parquet")
    raw = pd.read_parquet(path)
    B = M.Bars(raw)
    d = L.load("US100", idx_dir=IDX_DV)
    keep = {k: getattr(d, k).copy() for k in ("ts", "o", "h", "l", "c", "so", "sh", "sl", "sc", "vol")}
    dn = L.with_costs(d, "now", target_bps=0.50)

    # ------------------------------------------------------------------------------------------ 1
    sec("1. with_costs(d, 'now', 0.50): prices untouched, source not mutated (F14)")
    for k in ("ts", "o", "h", "l", "c", "vol"):
        print(f"  {k:<3s} now == raw parquet: {np.array_equal(getattr(dn, k), raw[k].to_numpy().astype(getattr(dn, k).dtype))}; "
              f"source unchanged: {np.array_equal(getattr(d, k), keep[k])}")
    print(f"  recorded spreads of the source unchanged: {all(np.array_equal(getattr(d, k), keep[k]) for k in ('so', 'sh', 'sl', 'sc'))}; "
          f"source spreads == raw parquet: {all(np.array_equal(keep[k], raw[k].to_numpy()) for k in ('so', 'sh', 'sl', 'sc'))}")

    # ------------------------------------------------------------------------------------------ 2
    sec("2. median session spread per year (my own New York conversion and medians)")
    dayno, minute = M.ny_local(raw["ts"].to_numpy())
    year = (pd.to_datetime(dayno * 86400, unit="s")).year.to_numpy()
    ses = (minute >= 570) & (minute <= 959)
    med = B.year_spread_median_bps()
    eng_med = L.session_spread_bps(d)
    worst = 0.0
    print(f"{'year':>5s} {'bars':>7s} {'recorded sc/c':>13s} {'engine fn':>10s} {'factor':>9s} | after: {'sc/c':>7s} {'so/o':>7s} {'mean so/o':>9s} "
          f"{'so/o at fill bars':>17s} | {'zero so':>8s} {'so/o<0.1bp after':>16s}")
    fill_min = np.isin(minute, list(range(600, 931, 30)) + [959])
    for y in range(2012, 2024):
        k = ses & (year == y)
        m_rec = float(np.median(raw["sc"].to_numpy()[k] / raw["c"].to_numpy()[k] * 1e4))
        f = 0.5 / m_rec if m_rec > 0.05 else 0.0
        a_sc = float(np.median(dn.sc[k] / dn.c[k] * 1e4))
        so_bp = dn.so[k] / dn.o[k] * 1e4
        kf = k & fill_min
        ky = year == y
        if f > 0:
            for fld in ("so", "sh", "sl", "sc"):
                worst = max(worst, float(np.max(np.abs(getattr(dn, fld)[ky] - raw[fld].to_numpy()[ky] * f))))
        print(f"{y:>5d} {int(k.sum()):>7d} {m_rec:>13.4f} {eng_med.loc[y]:>10.4f} {f:>9.5f} | {'':6s} {a_sc:>7.4f} {np.median(so_bp):>7.4f} "
              f"{so_bp.mean():>9.4f} {np.median(dn.so[kf] / dn.o[kf] * 1e4):>17.4f} | {100 * float((raw['so'].to_numpy()[k] == 0).mean()):>7.2f}% "
              f"{100 * float((so_bp < 0.1).mean()):>15.2f}%")
        assert abs(med[y] - m_rec) < 1e-12
    k12 = year == 2012
    print(f"2013-2023: max |now - recorded x factor(year)| over ALL bars and the 4 spread fields: {worst:.3g}; 2012: max |now - 0.5bp x close| "
          f"{float(np.max(np.abs(dn.so[k12] - 0.5e-4 * dn.c[k12]))):.3g}")

    # ------------------------------------------------------------------------------------------ 3
    sec("3. the author's numbers and the fixes under 'now' 0.5 bp (engine versus my implementation with my own rescaling)")
    Bn = B.rescaled(0.50)
    res_e = {}
    for lab, a, b in (("DESIGN", "2013-01-01", "2020-01-01"), ("VALID", "2020-01-01", "2024-01-01")):
        tr, txt = eng_cell(Dn, dn, a, b)
        res_e[lab] = tr
        print(f"  engine {lab:<6s} {txt}  trade_stats {Dn.trade_stats(tr)}")
    Sall = Dn.Session(dn)
    ub, lb = Sall.noise_bands(14, 1.0)
    tr_all = Dn.run_dyn(Sall, ub, lb, days_mask=dn.subset("2013-01-01", "2024-01-01"), **KW)
    kE = M.keyset(pd.DataFrame({"date": [pd.Timestamp(x).date() for x in tr_all["date"].values], "dir": tr_all["dir"].astype(int).values,
                                "entry_min": tr_all["entry_min"].astype(int).values, "exit_min": tr_all["exit_min"].astype(int).values,
                                "entry": tr_all["fill"].values, "exit": tr_all["exit"].values}))
    runs = {}
    for name, opt in (("mine ENGINE reading", M.ENGINE),
                      ("  + literal previous close (F1)", replace(M.ENGINE, pc_valid_only=False)),
                      ("  + sizing closes of every cash session (F2)", replace(M.ENGINE, size_valid_only=False)),
                      ("  + both (F1 + F2)", replace(M.ENGINE, pc_valid_only=False, size_valid_only=False)),
                      ("  + early closes not frozen in sigma (F4)", replace(M.ENGINE, sigma_freeze_early=False)),
                      ("  + 09:30 bar required (F3)", replace(M.ENGINE, fb_max=0)),
                      ("mine LITERAL reading", M.LITERAL)):
        S = M.Strategy(Bn, opt)
        t = S.run(START, END)
        runs[name] = (S, t)
        ex, bad = M.compare(M.keyset(t), kE)
        print(f"  {name:<46s} DESIGN {cell(S, t, 2013, 2019)} | VALID {cell(S, t, 2020, 2023)} | exact vs engine {ex}/{len(tr_all)}")

    # ------------------------------------------------------------------------------------------ 4
    sec("4. cost really charged per round trip (F15): gross minus net, my implementation in the engine reading")
    Bz = B.rescaled(0.50)
    Bz.so = np.where(B.has, 0.0, np.nan)
    Bz.sc = np.where(B.has, 0.0, np.nan)
    Sz = M.Strategy(Bz, M.ENGINE)
    tz = Sz.run(START, END)
    Sh = M.Strategy(B, M.ENGINE)
    th = Sh.run(START, END)
    Sn, tn = runs["mine ENGINE reading"]
    same = (list(zip(tz["date"], tz["dir"], tz["entry_min"], tz["exit_min"])) == list(zip(tn["date"], tn["dir"], tn["entry_min"], tn["exit_min"]))
            == list(zip(th["date"], th["dir"], th["entry_min"], th["exit_min"])))
    print(f"same trades under zero / now / recorded spreads: {same} ({len(tz)} trades)")
    c_now = (tz["ret"].to_numpy() - tn["ret"].to_numpy()) * 1e4
    c_rec = (tz["ret"].to_numpy() - th["ret"].to_numpy()) * 1e4
    yy = np.array([x.year for x in tn["date"]])
    ym = np.array([x.strftime("%Y-%m") for x in tn["date"]])
    for lab, a, b in (("DESIGN", 2013, 2019), ("VALID", 2020, 2023), ("2013-2023", 2013, 2023)):
        k = (yy >= a) & (yy <= b)
        print(f"  {lab:<10s} trades {int(k.sum())}: cost now mean {c_now[k].mean():.4f} bp (median {np.median(c_now[k]):.4f}); recorded mean "
              f"{c_rec[k].mean():.4f} bp (median {np.median(c_rec[k]):.4f}); gross {1e4 * tz['ret'].to_numpy()[k].mean():+.4f} bp, net now "
              f"{1e4 * tn['ret'].to_numpy()[k].mean():+.4f} bp, net recorded {1e4 * th['ret'].to_numpy()[k].mean():+.4f} bp")
    print("  per year: trades | now mean, median, zero-cost trades, trades below 0.1 bp | recorded mean, median | gross mean bp")
    for y in range(2013, 2024):
        k = yy == y
        print(f"   {y} {int(k.sum()):4d} | {c_now[k].mean():.4f} {np.median(c_now[k]):.4f} {int((c_now[k] == 0).sum()):3d} {int((c_now[k] < 0.1).sum()):3d} | "
              f"{c_rec[k].mean():.4f} {np.median(c_rec[k]):.4f} | {1e4 * tz['ret'].to_numpy()[k].mean():+.4f}")
    print("  2013-2014 by month: trades | now mean cost bp | recorded mean cost bp | trades below 0.1 bp under now")
    for m in sorted(set(ym[yy <= 2014])):
        k = ym == m
        print(f"   {m} {int(k.sum()):3d} | {c_now[k].mean():.4f} | {c_rec[k].mean():.4f} | {int((c_now[k] < 0.1).sum())}")
    z = tn[c_now == 0]
    lo = tn[(c_now < 0.1)]
    kD = (yy <= 2019)
    print(f"  zero-cost trades under now: {len(z)} ({z['date'].min()} .. {z['date'].max()}); trades paying less than 0.1 bp under now: {len(lo)} "
          f"({lo['date'].min()} .. {lo['date'].max()}), of which DESIGN {int(((c_now < 0.1) & kD).sum())}")
    print(f"  DESIGN mean if every trade paying less than 0.5 bp under now were charged exactly 0.5 bp: "
          f"{1e4 * tz['ret'].to_numpy()[kD].mean() - np.maximum(c_now[kD], 0.5).mean():+.4f} bp (now: {1e4 * tn['ret'].to_numpy()[kD].mean():+.4f})")
    # a flat spread of exactly 0.5 bp of the price on every bar
    Bf = B.rescaled(0.50)
    Bf.so = np.where(B.has, 0.5e-4 * B.o, np.nan)
    Bf.sc = np.where(B.has, 0.5e-4 * B.c, np.nan)
    Sf = M.Strategy(Bf, M.ENGINE)
    tf = Sf.run(START, END)
    print(f"  flat spread of exactly 0.5 bp of the price on every bar: DESIGN {cell(Sf, tf, 2013, 2019)} | VALID {cell(Sf, tf, 2020, 2023)}")

    # ------------------------------------------------------------------------------------------ 5
    sec("5. recorded-spread baseline when the unusable spreads of 2013-2014 are repaired (F15 estimate replaced by a run)")
    so_bp = B.so / B.o * 1e4
    Br = B.rescaled(0.50)
    so2, sc2 = B.so.copy(), B.sc.copy()
    note = []
    for y in (2013, 2014):
        r = B.year == y
        normal = so_bp[r][B.has[r] & (so_bp[r] > 3.0)]
        m_y = float(np.median(normal))
        low = r[:, None] & B.has & (so_bp < 3.0)
        note.append(f"{y}: median of the bars above 3 bp = {m_y:.3f} bp; session bars below 3 bp repaired: {int(low.sum())} "
                    f"({100 * low.sum() / (r[:, None] & B.has).sum():.1f}% of the year, of which exactly zero {int((low & (B.so == 0)).sum())})")
        so2[low] = m_y * 1e-4 * B.o[low]
        sc2[low] = m_y * 1e-4 * B.c[low]
    Br.so, Br.sc = so2, sc2
    print("  " + "\n  ".join(note))
    S0_, S1_ = M.Strategy(B, M.ENGINE), M.Strategy(Br, M.ENGINE)
    t0, t1 = S0_.run(START, END), S1_.run(START, END)
    print(f"  recorded spreads as they are           DESIGN {cell(S0_, t0, 2013, 2019)} | 2013 {cell(S0_, t0, 2013, 2013)} | 2014 {cell(S0_, t0, 2014, 2014)}")
    print(f"  zero / sub-3bp bars charged the median  DESIGN {cell(S1_, t1, 2013, 2019)} | 2013 {cell(S1_, t1, 2013, 2013)} | 2014 {cell(S1_, t1, 2014, 2014)}")
    # only the exactly-zero bars of Jan-Feb 2013 (the auditor's estimate: 30 x 6.93 / 1427 = 0.15 bp)
    Br2 = B.rescaled(0.50)
    so3, sc3 = B.so.copy(), B.sc.copy()
    r = B.year == 2013
    m13 = float(np.median(so_bp[r][B.has[r] & (B.so[r] > 0)]))
    zz = r[:, None] & B.has & (B.so == 0)
    so3[zz] = m13 * 1e-4 * B.o[zz]
    sc3[zz] = m13 * 1e-4 * B.c[zz]
    Br2.so, Br2.sc = so3, sc3
    S2_ = M.Strategy(Br2, M.ENGINE)
    t2 = S2_.run(START, END)
    print(f"  only the exactly-zero bars of 2013 charged {m13:.3f} bp: DESIGN {cell(S2_, t2, 2013, 2019)} "
          f"(change of the DESIGN mean {M.summary(t2, 2013, 2019)['mean_bp'] - M.summary(t0, 2013, 2019)['mean_bp']:+.4f} bp)")

    # ------------------------------------------------------------------------------------------ 6
    sec("6. how realistic is 0.5 bp (F16): recorded spreads of the last years, straight from the parquet")
    df = raw.loc[ses, ["o", "c", "so", "sc"]].copy()
    df["year"] = year[ses]
    loc_day = pd.to_datetime(dayno[ses] * 86400, unit="s")
    df["q"] = [f"{y}Q{(m - 1) // 3 + 1}" for y, m in zip(loc_day.year, loc_day.month)]
    df["ym"] = loc_day.strftime("%Y-%m")
    df["bp"] = df["sc"] / df["c"] * 1e4
    for y in (2019, 2020, 2021, 2022, 2023):
        s = df[df["year"] == y]
        print(f"  {y}: median sc/c {s['bp'].median():.4f} bp | median sc {s['sc'].median():.3f} points | median so {s['so'].median():.3f} points | median close {s['c'].median():.1f}")
    for q in ("2023Q1", "2023Q2", "2023Q3", "2023Q4"):
        s = df[df["q"] == q]
        print(f"  {q}: median sc/c {s['bp'].median():.4f} bp | median sc {s['sc'].median():.3f} points")
    s = df[df["ym"] == "2023-12"]
    print(f"  December 2023: median sc/c {s['bp'].median():.4f} bp, median sc {s['sc'].median():.3f} points, median close {s['c'].median():.1f}, bars {len(s)}")
    kf = df[np.isin(minute[ses], list(range(600, 931, 30)) + [959])]
    for y in (2021, 2022, 2023):
        s = kf[kf["year"] == y]
        print(f"  {y} at the fill minutes (10:00 ... 15:30, 15:59): median so/o {np.median(s['so'] / s['o'] * 1e4):.4f} bp, mean {np.mean(s['so'] / s['o'] * 1e4):.4f} bp")

    # ------------------------------------------------------------------------------------------ 7
    sec("7. sensitivity to the spread target (engine as it is, and my implementation with my own rescaling)")
    for name, tgt in (("zero", None), ("0.50", 0.5), ("0.75", 0.75), ("0.90", 0.9), ("1.00", 1.0), ("1.50", 1.5), ("recorded", "hist")):
        if tgt is None:
            de, bm = L.with_costs(d, "zero"), Bz
        elif tgt == "hist":
            de, bm = d, B
        else:
            de, bm = L.with_costs(d, "now", target_bps=tgt), B.rescaled(tgt)
        _, e1 = eng_cell(Dn, de, "2013-01-01", "2020-01-01")
        _, e2 = eng_cell(Dn, de, "2020-01-01", "2024-01-01")
        Sm = M.Strategy(bm, M.ENGINE)
        tm = Sm.run(START, END)
        print(f"  {name:<9s} engine DESIGN {e1} | VALID {e2}")
        print(f"  {'':<9s} mine   DESIGN {cell(Sm, tm, 2013, 2019)} | VALID {cell(Sm, tm, 2020, 2023)}")
    print(f"\ntotal run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
