#!/usr/bin/env python3
"""
dynverif_ref_check.py -- verifier's re-derivation of the auditor's findings F1-F13 (RECORDED spreads, US100,
2013-01-01 .. 2023-12-31) with the verifier's own implementation (dynverif_ref_mine.py) against the engine
tools/research/oprdyn.py.  Nothing of the auditor's code is imported.

Run from the repository root:  python3 tools/research/audit/dynverif_ref_check.py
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


def hhmm(m):
    return f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def sec(t):
    print("\n" + "=" * 110 + "\n" + t + "\n" + "=" * 110)


def fmt(lst):
    if not lst:
        return "(no trade)"
    return "; ".join(f"{'L' if t[0] > 0 else 'S'} {hhmm(t[1])}->{hhmm(t[2])} {t[3]:.3f}->{t[4]:.3f} "
                     f"({1e4 * t[0] * (t[4] - t[3]) / t[3]:+.1f}bp)" for t in lst)


def dsum(lst):
    return sum(t[0] * (t[4] - t[3]) / t[3] for t in lst)


def line(name, tr):
    a, d, v = M.summary(tr), M.summary(tr, 2013, 2019), M.summary(tr, 2020, 2023)
    return (f"{name:<44s} n={a['n']:4d} mean={a['mean_bp']:+.4f}bp sum={a['sum']:+.5f} | DESIGN n={d['n']} mean={d['mean_bp']:+.4f}bp "
            f"sum={d['sum']:+.5f} | VALID n={v['n']} mean={v['mean_bp']:+.4f}bp sum={v['sum']:+.5f}")


def main():
    from dynverif_ref_frozen import L, Dn          # the engine as it was audited (see dynverif_ref_frozen.py)

    B = M.load(os.path.join(IDX_DV, "US100.parquet"))
    d = L.load("US100", idx_dir=IDX_DV)
    S = Dn.Session(d)
    ub, lb = S.noise_bands(14, 1.0)
    dm = d.subset("2013-01-01", "2024-01-01")
    tr = Dn.run_dyn(S, ub, lb, days_mask=dm, **KW)
    E = pd.DataFrame({"date": [pd.Timestamp(x).date() for x in tr["date"].values], "dir": tr["dir"].astype(int).values,
                      "entry_min": tr["entry_min"].astype(int).values, "exit_min": tr["exit_min"].astype(int).values,
                      "entry": tr["fill"].values, "exit": tr["exit"].values, "ret": tr["ret"].values,
                      "reason": tr["reason"].astype(int).values})
    kE = M.keyset(E)
    eng_day = {pd.Timestamp(x).date(): i for i, x in enumerate(d.days)}

    # ---------------------------------------------------------------------------------------------- A
    sec("A. calendar (F8): hand-typed lists versus oprlib.us_holidays / us_early_closes, 2012-2023; time conversion")
    eh, ee = set(), set()
    for y in range(2012, 2024):
        eh |= {pd.Timestamp(x).date() for x in L.us_holidays(y)}
        ee |= {pd.Timestamp(k).date() for k in L.us_early_closes(y)}
    print(f"holidays: mine {len(M.HOL_SET)} engine {len(eh)} only-mine {sorted(M.HOL_SET - eh)} only-engine {sorted(eh - M.HOL_SET)}")
    print(f"early closes: mine {len(M.EARLY_SET)} engine {len(ee)} only-mine {sorted(M.EARLY_SET - ee)} only-engine {sorted(ee - M.EARLY_SET)}")
    # local time: explicit DST rule (mine) versus pandas tz (engine)
    dayno, minute = M.ny_local(d.ts)
    eng_dayno = d.bar_day.astype("datetime64[D]").astype(np.int64)
    print(f"New York conversion, {len(d.ts)} bars: minute of day identical {bool((minute == d.mod).all())}, "
          f"local date identical {bool((dayno == eng_dayno).all())}")
    my_flat = {x: (-1 if (x.weekday() >= 5 or x in M.HOL_SET) else (775 if x in M.EARLY_SET else 10 ** 6)) for x in eng_day}
    print(f"engine flatcap versus my calendar on the {len(eng_day)} days of the file: "
          f"{sum(1 for x, i in eng_day.items() if int(d.flatcap[i]) != my_flat[x])} differences")
    hol_bars = [(str(B.dates[i]), hhmm(M.S0 + B.last[i]), int(B.nb[i])) for i in range(B.nd)
                if B.holiday[i] and B.dates[i] >= START]
    print(f"listed holidays 2013-2023 with session bars in the file: {len(hol_bars)}; feed after 13:00: "
          f"{[x for x in hol_bars if x[1] > '13:00']}")
    ec = [(str(B.dates[i]), hhmm(M.S0 + B.last[i])) for i in range(B.nd) if B.early[i] and B.dates[i] >= START]
    print(f"listed early closes 2013-2023 present in the file: {len(ec)}; latest last bar {max(x[1] for x in ec)}")
    short = [(str(B.dates[i]), hhmm(M.S0 + B.first[i]), hhmm(M.S0 + B.last[i]), int(B.nb[i])) for i in range(B.nd)
             if B.cash[i] and not B.early[i] and B.dates[i] >= START and M.S0 + B.last[i] < 900]
    print(f"cash sessions 2013-2023 (not early closes) whose last bar is before 15:00: {len(short)}: {short}")

    # ---------------------------------------------------------------------------------------------- B
    sec("B. sessions (F3)")
    lit = M.Strategy(B, M.LITERAL)
    eng = M.Strategy(B, M.ENGINE)
    ok_days = [pd.Timestamp(x).date() for x in d.days[S.ok]]
    print(f"engine Session.ok {len(ok_days)} | mine LITERAL {int(lit.valid.sum())} | mine ENGINE {int(eng.valid.sum())} "
          f"| cash sessions with bars {int(B.cash.sum())}")
    print(f"engine ok days == mine ENGINE valid days: {ok_days == [B.dates[i] for i in eng.vidx]}")
    no930 = [i for i in range(B.nd) if B.cash[i] and B.first[i] > 0]
    in_per = [i for i in no930 if START <= B.dates[i] <= END]
    print(f"cash sessions without a 09:30 bar: {len(no930)} in the file, {len(in_per)} in 2013-2023; "
          f"first bar at 09:31: {[str(B.dates[i]) for i in in_per if B.first[i] == 1]}")
    print("   " + ", ".join(f"{B.dates[i]} {hhmm(M.S0 + B.first[i])}" for i in in_per))
    okn = {x: n for x, n in zip(ok_days, [0] * len(ok_days))}
    print(f"   of these, valid for the engine: {[str(B.dates[i]) for i in in_per if B.dates[i] in okn]}")

    # ---------------------------------------------------------------------------------------------- C
    sec("C. previous close (F1): engine S.prev_close versus the close of the previous cash session (my matrices)")
    n_bad = 0
    bad_pc_days = []
    for i in eng.vidx:
        x = B.dates[i]
        if not (START <= x <= END):
            continue
        e_pc = S.prev_close[eng_day[x]]
        true_pc = lit.close[[k for k in range(i) if B.cash[k]][-1]]
        if e_pc != true_pc:
            n_bad += 1
            bad_pc_days.append(x)
            pj = [k for k in range(i) if B.cash[k]][-1]
            src = eng.pc_from[i]
            print(f"   {x}: engine PC {e_pc:.3f} (= close of {B.dates[src]}: {eng.close[src] == e_pc}); previous cash session "
                  f"{B.dates[pj]} [{hhmm(M.S0 + B.first[pj])}-{hhmm(M.S0 + B.last[pj])}, {int(B.nb[pj])} bars] close {true_pc:.3f}; "
                  f"error {100 * (e_pc / true_pc - 1):+.2f}% = {abs(e_pc / true_pc - 1) / eng.sigma[i, 29]:.1f} x sigma(09:59)")
    print(f"   -> {n_bad} valid engine sessions of 2013-2023 with a previous close that is not the previous cash session's")
    print(f"   my ENGINE reading: PC identical to S.prev_close on every valid session of 2013-2023: "
          f"{all(eng.PC[i] == S.prev_close[eng_day[B.dates[i]]] for i in eng.vidx if START <= B.dates[i] <= END)}")
    print(f"   O identical to S.O: {all(eng.O[i] == S.O[eng_day[B.dates[i]]] for i in eng.vidx if START <= B.dates[i] <= END)}")

    # ---------------------------------------------------------------------------------------------- D
    sec("D. trade by trade (F10): mine versus engine (date, direction, entry minute, exit minute, entry, exit; tol 1e-9)")
    t_lit = lit.run(START, END)
    t_eng = eng.run(START, END)
    kL, kG = M.keyset(t_lit), M.keyset(t_eng)
    for name, k in (("mine LITERAL", kL), ("mine ENGINE ", kG)):
        ex, bad = M.compare(k, kE)
        n = sum(len(v) for v in k.values())
        print(f"{name} vs engine: mine {n}, engine {len(E)}, exact {ex} ({100 * ex / n:.2f}% of mine, {100 * ex / len(E):.2f}% of engine), "
              f"days that differ {len(bad)}: {[str(x) for x in bad]}")
    mx = 0.0
    for x in kE:
        for a, b in zip(kE[x], kG.get(x, [])):
            mx = max(mx, abs(a[3] - b[3]), abs(a[4] - b[4]))
    print(f"largest fill difference engine vs mine ENGINE: {mx:.3g}")
    print(f"exit reasons: engine {{3 flat, 4 rule, 5 last bar}} = {E['reason'].value_counts().sort_index().to_dict()} | "
          f"mine ENGINE {t_eng['why'].value_counts().to_dict()} | mine LITERAL {t_lit['why'].value_counts().to_dict()}")

    # attribution with my own switches
    _, bad = M.compare(kL, kE)
    names = ("fb_max", "pc_valid_only", "sigma_freeze_early", "band_last_bar", "flat_next_any", "sigma_min", "size_valid_only")
    single = {}
    for nm in names:
        single[nm] = M.keyset(M.Strategy(B, replace(M.LITERAL, **{nm: getattr(M.ENGINE, nm)})).run(START, END))
    back = {}
    for nm in names:
        back[nm] = M.Strategy(B, replace(M.ENGINE, **{nm: getattr(M.LITERAL, nm)})).run(START, END)
    print("\nmismatching days (LITERAL vs engine) and the single switch that reconciles each of them:")
    for x in bad:
        rec = [nm for nm in names if single[nm].get(x, []) == kE.get(x, [])]
        print(f"  {x}: reconciled alone by {rec if rec else 'no single switch'} | engine {1e4 * dsum(kE.get(x, [])):+.1f}bp, "
              f"literal {1e4 * dsum(kL.get(x, [])):+.1f}bp")
        print(f"       LIT: {fmt(kL.get(x, []))}\n       ENG: {fmt(kE.get(x, []))}")
    print("\none switch put back to the literal reading, starting from the engine reading:")
    for nm in names:
        _, bd = M.compare(M.keyset(back[nm]), kE)
        print("  " + line(nm, back[nm]) + f" | days changed vs engine {len(bd)}: {[str(x) for x in bd]}")

    # ---------------------------------------------------------------------------------------------- E
    sec("E. summary statistics (F12), recorded spreads")
    print(line("engine (oprdyn.run_dyn)", E))
    print(line("mine ENGINE", t_eng))
    print(line("mine LITERAL", t_lit))
    print(line("mine ENGINE with the literal previous close", back["pc_valid_only"]))
    ye = E.groupby(E["date"].map(lambda x: x.year))["ret"].agg(["size", "sum"])
    yl = t_lit.groupby(t_lit["date"].map(lambda x: x.year))["ret"].agg(["size", "sum"])
    print(f"{'year':>5s} {'eng n':>6s} {'eng sum':>10s} {'lit n':>6s} {'lit sum':>10s} {'eng-lit':>10s}")
    for y in ye.index:
        print(f"{y:>5d} {int(ye.loc[y, 'size']):>6d} {ye.loc[y, 'sum']:>+10.5f} {int(yl.loc[y, 'size']):>6d} {yl.loc[y, 'sum']:>+10.5f} "
              f"{ye.loc[y, 'sum'] - yl.loc[y, 'sum']:>+10.5f}")

    # ---------------------------------------------------------------------------------------------- F
    sec("F. sizing and Sharpe (F2, F12), recorded spreads")
    dr = Dn.daily_returns(tr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0)
    dg = eng.daily(t_eng, START, END)
    same_idx = [x.date() for x in dr.index] == list(dg["date"])
    lev = np.nan_to_num(np.minimum(4.0, 0.02 / S.daily_vol(14)), nan=0.0)
    print(f"engine daily returns vs mine ENGINE: same {len(dr)} days {same_idx}; max |diff| "
          f"{float(np.max(np.abs(dr.values - dg['ret'].values))):.3g}; max |exposure diff| "
          f"{max(abs(lev[eng_day[x]] - e) for x, e in zip(dg['date'], dg['expo'])):.3g}")
    dl = lit.daily(t_lit, START, END)
    for lab, a, b in (("2013-2023", 2013, 2023), ("DESIGN", 2013, 2019), ("VALID", 2020, 2023)):
        sg = dg[dg["date"].map(lambda x: a <= x.year <= b)]
        sl = dl[dl["date"].map(lambda x: a <= x.year <= b)]
        se = dr[(dr.index.year >= a) & (dr.index.year <= b)]
        print(f"  {lab:<10s} engine perf() Sharpe {Dn.perf(se)['sharpe']} ({len(se)} days) | mine ENGINE {M.sharpe(sg['ret']):.3f} "
              f"(mean exposure {sg['expo'].mean():.3f}) | mine LITERAL {M.sharpe(sl['ret']):.3f} ({len(sl)} days, mean exposure {sl['expo'].mean():.3f})")
    # exposures around the 2013 data hole (F13)
    i0 = B.dates.index(dt.date(2013, 5, 22))
    cs = [k for k in range(B.nd) if B.cash[k]]
    p = cs.index(i0)
    print(f"cash sessions around the hole: {[str(B.dates[k]) for k in cs[p - 2:p + 3]]}")
    print("exposure literal / engine-like after the hole: " +
          ", ".join(f"{B.dates[k]} {lit.expo[k]:.2f}/{eng.expo[k]:.2f}" for k in cs[p:p + 19] if lit.valid[k]))
    j = list(lit.vidx).index(B.dates.index(dt.date(2013, 5, 23)))
    j2 = list(lit.vidx).index(B.dates.index(dt.date(2013, 6, 13)))
    print(f"sigma window of 2013-05-23: {B.dates[lit.vidx[j - 14]]} .. {B.dates[lit.vidx[j - 1]]}; of 2013-06-13: "
          f"{B.dates[lit.vidx[j2 - 14]]} .. {B.dates[lit.vidx[j2 - 1]]}")
    y13 = [k for k in lit.vidx if B.dates[k].year == 2013]
    print(f"valid sessions per year (literal): " + ", ".join(f"{y}:{sum(1 for k in lit.vidx if B.dates[k].year == y)}" for y in range(2013, 2024)))

    # ---------------------------------------------------------------------------------------------- G
    sec("G. levels (F10 'bit-identical'): engine sigma / bands versus mine ENGINE")
    sg_e = S.sigma(14)
    UBm = np.full((len(d.days), S.n), np.nan)
    LBm = np.full((len(d.days), S.n), np.nan)
    UBm[S.day_of, S.k] = ub
    LBm[S.day_of, S.k] = lb
    n_cmp = n_diff = n_nanmis = 0
    mx_s = mx_b = 0.0
    for i in eng.vidx:
        x = B.dates[i]
        if not (START <= x <= END):
            continue
        r = eng_day[x]
        a, b = sg_e[r], eng.sigma[i]
        both = ~np.isnan(a) & ~np.isnan(b)
        n_nanmis += int((np.isnan(a) != np.isnan(b)).sum())
        n_cmp += int(both.sum())
        n_diff += int((a[both] != b[both]).sum())
        if both.any():
            mx_s = max(mx_s, float(np.max(np.abs(a[both] - b[both]))))
        hb = B.has[i] & both
        if hb.any():
            mx_b = max(mx_b, float(np.max(np.abs(UBm[r, hb] - eng.UB[i, hb]) / eng.UB[i, hb])),
                       float(np.max(np.abs(LBm[r, hb] - eng.LB[i, hb]) / eng.LB[i, hb])))
    print(f"sigma cells compared {n_cmp}: not bit-identical {n_diff}, NaN pattern mismatches {n_nanmis}, max |diff| {mx_s:.3g}; "
          f"max relative band diff on existing bars {mx_b:.3g}")

    # ---------------------------------------------------------------------------------------------- H
    sec("H. decisions, missing bars, ties (F5, F6, F7, F9) -- literal reading")
    log = []
    lit.run(START, END, log)
    taken = [t for t in log if not t["lost"]]
    lost = [t for t in log if t["lost"]]
    stale = [t for t in taken if M.S0 + t["dec_col"] != t["mark"] - 1]
    print(f"decisions taken {len(taken)}, lost because bar M is missing {len(lost)} (of which in position "
          f"{sum(1 for t in lost if t['pos'] != 0)}), taken on a close older than M-1 {len(stale)}")
    by = {}
    for t in log:
        y = B.dates[t["day"]].year
        rec = by.setdefault(y, [0, 0, 0, []])
        if t["lost"]:
            rec[1] += 1
        else:
            rec[0] += 1
            if M.S0 + t["dec_col"] != t["mark"] - 1:
                rec[2] += 1
                rec[3].append(t["mark"] - 1 - (M.S0 + t["dec_col"]))
    for y in sorted(by):
        r = by[y]
        print(f"   {y}: taken {r[0]:5d}  lost {r[1]:3d}  stale {r[2]:3d}  (median / max age {int(np.median(r[3])) if r[3] else 0} / {max(r[3]) if r[3] else 0} min)")
    ties = dict(ub=sum(1 for t in taken if t["c"] == t["ub"]), lb=sum(1 for t in taken if t["c"] == t["lb"]),
                A=sum(1 for t in taken if t["c"] == t["A"]))
    near = np.array([min(abs(t["c"] - t["ub"]), abs(t["c"] - t["lb"]), abs(t["c"] - t["A"])) / t["c"] for t in taken])
    print(f"exact ties {ties}; smallest relative distance {near.min():.3g}; within 1e-9: {int((near < 1e-9).sum())}; within 1e-6: {int((near < 1e-6).sum())}")
    rev = sum(1 for lst in kE.values() for a, b in zip(lst[:-1], lst[1:]) if a[2] == b[1] and a[0] == -b[0])
    rev_l = sum(1 for lst in kL.values() for a, b in zip(lst[:-1], lst[1:]) if a[2] == b[1] and a[0] == -b[0])
    print(f"exit and opposite entry at the same mark: engine {rev}, mine LITERAL {rev_l}")
    print("engine trades closed on the last bar of a truncated day (reason 5):")
    for r in E[E["reason"] == 5].itertuples(index=False):
        i = B.dates.index(r.date)
        print(f"   {r.date} {'L' if r.dir > 0 else 'S'} {hhmm(r.entry_min)}->{hhmm(r.exit_min)} last bar of the day {hhmm(M.S0 + B.last[i])} {1e4 * r.ret:+.1f}bp")
    print(f"   sum {1e4 * E[E['reason'] == 5]['ret'].sum():+.1f}bp")
    # would S4 (band minute) and the other readings change anything
    for nm, kw in (("bar M missing -> next existing bar", dict(exec_missing="next")),):
        t2 = M.Strategy(B, replace(M.LITERAL, **kw)).run(START, END)
        _, bd = M.compare(M.keyset(t2), kL)
        print("  " + line(nm, t2) + f" | days changed vs LITERAL {len(bd)} (years {sorted({x.year for x in bd})})")
    # S6: does any valid session of 2013-2023 have fewer than 14 previous valid sessions
    first_valid_2013 = [k for k in eng.vidx if B.dates[k] >= START][0]
    print(f"valid sessions before the first session of 2013 (engine reading): {list(eng.vidx).index(first_valid_2013)}")
    # S5: early-close days whose 12:55 bar is missing
    ecm = [str(B.dates[i]) for i in eng.vidx if B.early[i] and START <= B.dates[i] <= END and not B.has[i, M.EARLY_FLAT_COL]]
    print(f"valid early-close sessions 2013-2023 without a 12:55 bar: {ecm}")

    # ---------------------------------------------------------------------------------------------- J
    sec("J. fills (F11): every engine trade re-priced from the raw parquet rows")
    raw = pd.read_parquet(os.path.join(IDX_DV, "US100.parquet")).set_index("ts")
    bad_in = bad_out = 0
    for r in tr.itertuples(index=False):
        a = raw.loc[int(r.entry_ts)]
        b = raw.loc[int(r.exit_ts)]
        exp_in = a["o"] + a["so"] if r.dir == 1 else a["o"]
        if r.reason == 5:
            exp_out = b["c"] if r.dir == 1 else b["c"] + b["sc"]
        else:
            exp_out = b["o"] if r.dir == 1 else b["o"] + b["so"]
        bad_in += int(abs(exp_in - r.fill) > 1e-9)
        bad_out += int(abs(exp_out - r.exit) > 1e-9)
    _, mn = M.ny_local(tr["entry_ts"].to_numpy())
    _, mx2 = M.ny_local(tr["exit_ts"].to_numpy())
    print(f"{len(tr)} engine trades: entry price != raw (bid open + spread for a buy, bid open for a sell): {bad_in}; "
          f"exit price != raw: {bad_out}")
    print(f"entry minutes (New York, my conversion): {sorted(set(int(x) for x in mn))}")
    print(f"exit minutes: {dict(sorted(pd.Series(mx2).value_counts().items()))}")
    print(f"\ntotal run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
