#!/usr/bin/env python3
"""
dynverif_ref_extra.py -- verifier's remaining checks on the auditor's report:

  1. literal reading: sum of the trade returns to 10 digits (auditor: 0.6499867174 for the blind and SPEC versions)
  2. the auditor's sensitivity readings A1 / A2 / A3 with my implementation; number of short sessions
  3. the fix PROPOSED in F1 / F2 / F7, applied in memory to the frozen audited engine exactly as written in the report
  4. recorded spread in index points, 2021-2023 (the report quotes "1.26 to 1.41")
  5. the cash sessions that neither implementation trades (no 09:30 bar): what the bars look like at the open and
     what the strategy would have done on them (selection effect)
  6. annualisation: valid sessions per year behind the sqrt(252)
  7. early-close sessions without a 12:55 bar

Run from the repository root:  python3 tools/research/audit/dynverif_ref_extra.py
Reads data/idx_dv only.
"""
from __future__ import annotations

import datetime as dt
import math
import os
import time
from dataclasses import replace

import numpy as np
import pandas as pd

from dynverif_ref_frozen import L, Dn, IDX_DV
import dynverif_ref_mine as M

T0 = time.time()
START, END = dt.date(2013, 1, 1), dt.date(2023, 12, 31)
KW = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)


def hhmm(m):
    return f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def sec(t):
    print("\n" + "=" * 110 + "\n" + t + "\n" + "=" * 110)


def line(name, tr):
    a, d, v = M.summary(tr), M.summary(tr, 2013, 2019), M.summary(tr, 2020, 2023)
    return (f"{name:<52s} n={a['n']:4d} mean={a['mean_bp']:+.4f}bp sum={a['sum']:+.5f} | DESIGN n={d['n']} mean={d['mean_bp']:+.4f}bp "
            f"| VALID n={v['n']} mean={v['mean_bp']:+.4f}bp")


def cell(S, tr, a, b):
    dl = S.daily(tr, START, END)
    dl = dl[dl["date"].map(lambda x: a <= x.year <= b)].reset_index(drop=True)
    s = M.summary(tr, a, b)
    cg, dd = M.cagr_dd(dl)
    return f"n={s['n']:4d} mean={s['mean_bp']:+.4f}bp Sharpe={M.sharpe(dl['ret']):.3f} CAGR={cg:.2f}% DD={dd:.1f}%"


def eng_frame(tr):
    return pd.DataFrame({"date": [pd.Timestamp(x).date() for x in tr["date"].values], "dir": tr["dir"].astype(int).values,
                         "entry_min": tr["entry_min"].astype(int).values, "exit_min": tr["exit_min"].astype(int).values,
                         "entry": tr["fill"].values, "exit": tr["exit"].values, "ret": tr["ret"].values})


class ProposedFix(Dn.Session):
    """the audited Session plus the lines of the 'proposed_fix' of F1 and F2 (and of F7 in sigma), nothing else"""

    def __init__(self, data):
        super().__init__(data)
        om, cm = data.open_min, data.close_min
        v = self.v
        nd = len(data.days)
        n = cm - om
        has = (v["i1"] - v["i0"]) > 0
        cash = has & (data.flatcap > 0)
        Call = np.full((nd, n), np.nan)
        Call[self.day_of, self.k] = v["c"]
        for d in np.flatnonzero(cash & (data.flatcap < cm - 5)):
            Call[d, int(data.flatcap[d] + 5 - om):] = np.nan
        last = np.where(cash, pd.DataFrame(Call).ffill(axis=1).iloc[:, -1].values, np.nan)
        self.close = last
        self.prev_close = pd.Series(last).ffill().shift(1).values
        self._ret = pd.Series(last).dropna().pct_change()
        self.dvol = {}

    def sigma(self, lookback=14):
        idx = np.flatnonzero(self.ok)
        mv = pd.DataFrame(np.abs(self.C[idx] / self.O[idx, None] - 1.0))
        s = mv.rolling(lookback, min_periods=lookback).mean().shift(1).to_numpy(copy=True)
        out = np.full(self.C.shape, np.nan)
        out[idx] = s
        return out


def main():
    path = os.path.join(IDX_DV, "US100.parquet")
    raw = pd.read_parquet(path)
    B = M.Bars(raw)
    lit = M.Strategy(B, M.LITERAL)
    t_lit = lit.run(START, END)
    kL = M.keyset(t_lit)

    # ------------------------------------------------------------------------------------------ 1
    sec("1. literal reading, sum of the trade returns")
    print(f"mine LITERAL: {len(t_lit)} trades, sum {t_lit['ret'].sum():.10f}   (auditor, blind and SPEC: 2322 trades, sum 0.6499867174)")
    eng = M.Strategy(B, M.ENGINE)
    t_eng = eng.run(START, END)
    print(f"mine ENGINE : {len(t_eng)} trades, sum {t_eng['ret'].sum():.10f}")

    # ------------------------------------------------------------------------------------------ 2
    sec("2. the auditor's sensitivity readings with my implementation (recorded spreads)")
    print("  " + line("LITERAL", t_lit))
    for nm, kw in (("A1 bar M missing -> next existing bar", dict(exec_missing="next")),
                   ("A2 bar M-1 missing -> no decision", dict(dec_missing="skip")),
                   ("A1 + A2", dict(exec_missing="next", dec_missing="skip")),
                   ("A3 sigma window: full sessions only", dict(sigma_full_only=True))):
        t = M.Strategy(B, replace(M.LITERAL, **kw)).run(START, END)
        _, bd = M.compare(M.keyset(t), kL)
        print("  " + line(nm, t) + f" | days changed vs LITERAL {len(bd)} (years {sorted({x.year for x in bd})})")
    short = [i for i in lit.vidx if START <= B.dates[i] <= END and (B.early[i] or B.last[i] < 950 - M.S0)]
    print(f"  valid sessions 2013-2023 that are early closes or end before 15:50: {len(short)} "
          f"(early closes {sum(1 for i in short if B.early[i])}, others {[str(B.dates[i]) + ' ' + hhmm(M.S0 + B.last[i]) for i in short if not B.early[i]]})")

    # ------------------------------------------------------------------------------------------ 3
    sec("3. the proposed fix of F1 / F2 / F7 applied in memory to the frozen audited engine")
    d = L.load("US100", idx_dir=IDX_DV)
    for model in ("hist", "now"):
        data = d if model == "hist" else L.with_costs(d, "now", target_bps=0.50)
        Bm = B if model == "hist" else B.rescaled(0.50)
        dm = data.subset("2013-01-01", "2024-01-01")
        S0 = Dn.Session(data)
        u0, l0 = S0.noise_bands(14, 1.0)
        tr0 = Dn.run_dyn(S0, u0, l0, days_mask=dm, **KW)
        S1 = ProposedFix(data)
        u1, l1 = S1.noise_bands(14, 1.0)
        tr1 = Dn.run_dyn(S1, u1, l1, days_mask=dm, **KW)
        mine = M.Strategy(Bm, replace(M.ENGINE, pc_valid_only=False, size_valid_only=False, sigma_min=14))
        tm = mine.run(START, END)
        ex, bad = M.compare(M.keyset(tm), M.keyset(eng_frame(tr1)))
        dr1 = Dn.daily_returns(tr1, S1, "vol", days_mask=dm, target=0.02, max_lev=4.0)
        dmn = mine.daily(tm, START, END)
        same_idx = [x.date() for x in dr1.index] == list(dmn["date"])
        mxd = float(np.max(np.abs(dr1.values - dmn["ret"].values))) if same_idx else float("nan")
        print(f"[{model}] audited engine {len(tr0)} trades mean {1e4 * tr0['ret'].mean():+.4f}bp | with the proposed fix {len(tr1)} trades mean "
              f"{1e4 * tr1['ret'].mean():+.4f}bp | my reading (engine + literal PC + all-session sizing closes + 14 sessions) {len(tm)} trades, "
              f"exact matches {ex}, days that differ {len(bad)}; daily returns: same days {same_idx}, max |diff| {mxd:.3g}")
        for lab, a, b in (("DESIGN", "2013-01-01", "2020-01-01"), ("VALID", "2020-01-01", "2024-01-01")):
            m2 = data.subset(a, b)
            p0 = Dn.perf(Dn.daily_returns(tr0[m2[tr0["day_idx"].values]], S0, "vol", days_mask=m2, target=0.02, max_lev=4.0))
            p1 = Dn.perf(Dn.daily_returns(tr1[m2[tr1["day_idx"].values]], S1, "vol", days_mask=m2, target=0.02, max_lev=4.0))
            t0p, t1p = tr0[m2[tr0["day_idx"].values]], tr1[m2[tr1["day_idx"].values]]
            print(f"   {lab}: n {len(t0p)} -> {len(t1p)}, mean {1e4 * t0p['ret'].mean():+.4f} -> {1e4 * t1p['ret'].mean():+.4f} bp, Sharpe {p0['sharpe']} -> {p1['sharpe']}, "
                  f"CAGR {float(p0['cagr'])} -> {float(p1['cagr'])}, max drawdown {p0['dd']} -> {p1['dd']}")
        # the side effect of the fix on the list of days: the proposed Session keeps Session.ok
        print(f"   sessions with a previous close after the fix that differs from before: "
              f"{int((S1.ok & dm & ~np.isclose(S0.prev_close, S1.prev_close, equal_nan=True)).sum())}")

    # ------------------------------------------------------------------------------------------ 4
    sec("4. recorded spread in index points over the 09:30-15:59 bars (report: 'stable, 1.26 to 1.41 over 2021-2023')")
    dayno, minute = M.ny_local(raw["ts"].to_numpy())
    year = pd.to_datetime(dayno * 86400, unit="s").year.to_numpy()
    ses = (minute >= 570) & (minute <= 959)
    fillm = np.isin(minute, list(range(600, 931, 30)) + [959])
    for y in (2019, 2020, 2021, 2022, 2023):
        k = ses & (year == y)
        kf = k & fillm
        print(f"  {y}: sc median {np.median(raw['sc'].to_numpy()[k]):.3f} mean {raw['sc'].to_numpy()[k].mean():.3f} | so median "
              f"{np.median(raw['so'].to_numpy()[k]):.3f} mean {raw['so'].to_numpy()[k].mean():.3f} | so at the fill minutes median "
              f"{np.median(raw['so'].to_numpy()[kf]):.3f} mean {raw['so'].to_numpy()[kf].mean():.3f} | sh mean {raw['sh'].to_numpy()[k].mean():.3f} "
              f"sl mean {raw['sl'].to_numpy()[k].mean():.3f}")

    # ------------------------------------------------------------------------------------------ 5
    sec("5. the cash sessions without a 09:30 bar (traded by neither implementation)")
    no930 = [i for i in range(B.nd) if B.cash[i] and B.first[i] > 0 and START <= B.dates[i] <= END]
    for i in no930:
        cols = np.flatnonzero(B.has[i])[:4]
        k = int(B.first[i])
        prev = [j for j in range(i) if B.cash[j]][-1]
        print(f"  {B.dates[i]} first bar {hhmm(M.S0 + k)}: open {B.o[i, k]:.2f} (previous cash close {lit.close[prev]:.2f}, gap {100 * (B.o[i, k] / lit.close[prev] - 1):+.2f}%), "
              f"close {lit.close[i]:.2f} (open-to-close {100 * (lit.close[i] / B.o[i, k] - 1):+.2f}%), bars {int(B.nb[i])}")
    # bars around 09:30 on the circuit-breaker days, straight from the parquet (pre-session bars included)
    for day in ("2020-03-09", "2020-03-16", "2018-02-14", "2023-11-29"):
        dno = (dt.date.fromisoformat(day) - dt.date(1970, 1, 1)).days
        k = np.flatnonzero((dayno == dno) & (minute >= 555) & (minute <= 600))
        mins = [hhmm(m) for m in minute[k]]
        print(f"  {day}: bars between 09:15 and 10:00 in the file: {len(k)}; minutes present: {mins[:8]} ... {mins[-6:]}"
              if len(k) else f"  {day}: no bar between 09:15 and 10:00")
        if len(k):
            gaps = []
            mm = minute[k]
            for a, b in zip(mm[:-1], mm[1:]):
                if b - a > 1:
                    gaps.append(f"{hhmm(a + 1)}-{hhmm(b - 1)}")
            print(f"       holes inside 09:15-10:00: {gaps}; last pre-open close {raw['c'].to_numpy()[k[minute[k] < 570][-1]] if (minute[k] < 570).any() else float('nan'):.2f}")
    # what-if: trade them too, O = open of the first bar whatever its minute (sigma needs 10 of the 14 sessions at a minute)
    any_first = replace(M.LITERAL, fb_max=389, sigma_min=10)
    for model in ("hist", "now"):
        Bm = B if model == "hist" else B.rescaled(0.50)
        base = M.Strategy(Bm, replace(M.LITERAL, sigma_min=10))
        tb = base.run(START, END)
        what = M.Strategy(Bm, any_first)
        tw = what.run(START, END)
        days = {B.dates[i] for i in no930}
        on = tw[tw["date"].map(lambda x: x in days)]
        _, bd = M.compare(M.keyset(tw), M.keyset(tb))
        print(f"[{model}] literal reading: {cell(base, tb, 2013, 2019)} | VALID {cell(base, tb, 2020, 2023)}")
        print(f"[{model}] late-start sessions also traded: DESIGN {cell(what, tw, 2013, 2019)} | VALID {cell(what, tw, 2020, 2023)} | days changed {len(bd)}")
        print(f"[{model}]   trades ON the {len(no930)} late-start sessions: {len(on)}, sum {1e4 * on['ret'].sum():+.1f} bp, "
              f"exposure-weighted sum {100 * float((on['ret'] * what.expo[on['day'].to_numpy(dtype=np.int64)]).sum()):+.2f}% of equity")
        if model == "hist":
            for r in on.itertuples(index=False):
                print(f"        {r.date} {'L' if r.dir > 0 else 'S'} {hhmm(r.entry_min)}->{hhmm(r.exit_min)} {1e4 * r.ret:+.1f}bp (exposure {what.expo[r.day]:.2f})")

    # ------------------------------------------------------------------------------------------ 6
    sec("6. annualisation: valid sessions per year behind the sqrt(252) of the Sharpe ratio (engine reading)")
    dl = eng.daily(t_eng, START, END)
    for lab, a, b in (("DESIGN", 2013, 2019), ("VALID", 2020, 2023)):
        s = dl[dl["date"].map(lambda x: a <= x.year <= b)]
        per = len(s) / (b - a + 1)
        r = s["ret"].to_numpy()
        print(f"  {lab}: {len(s)} valid sessions in {b - a + 1} years = {per:.1f} per year; Sharpe with sqrt(252) {M.sharpe(r):.3f}, with sqrt({per:.1f}) "
              f"{r.mean() / r.std(ddof=1) * math.sqrt(per):.3f}; sessions without any trade {int((s['raw'] == 0).sum())}")

    # ------------------------------------------------------------------------------------------ 7
    sec("7. early-close sessions of 2013-2023 without a 12:55 bar")
    for i in eng.vidx:
        if B.early[i] and START <= B.dates[i] <= END and not B.has[i, M.EARLY_FLAT_COL]:
            after = np.flatnonzero(B.has[i, M.EARLY_FLAT_COL:])
            trd = t_eng[t_eng["date"] == B.dates[i]]
            print(f"  {B.dates[i]}: last bar {hhmm(M.S0 + B.last[i])}, bars at or after 12:55: {[hhmm(775 + int(x)) for x in after[:5]]}; "
                  f"engine-reading trades that day: {[(('L' if r.dir > 0 else 'S'), hhmm(r.entry_min), hhmm(r.exit_min), r.why) for r in trd.itertuples(index=False)]}")
    # ------------------------------------------------------------------------------------------ 8
    sec("8. decision values quoted in F1 and F4 (my implementation)")

    def trace(opt, day, mark):
        S = M.Strategy(B, opt)
        log = []
        S.sim_day(B.dates.index(dt.date.fromisoformat(day)), log)
        e = [x for x in log if x["mark"] == mark and not x["lost"]][0]
        return f"c {e['c']:.3f} UB {e['ub']:.3f} LB {e['lb']:.3f} A {e['A']:.3f}"

    print(f"  2020-03-17 10:00 engine reading   : {trace(M.ENGINE, '2020-03-17', 600)}")
    print(f"  2020-03-17 10:00 literal PC       : {trace(replace(M.ENGINE, pc_valid_only=False), '2020-03-17', 600)}")
    print(f"  2013-12-13 14:30 engine reading   : {trace(M.ENGINE, '2013-12-13', 870)}")
    print(f"  2013-12-13 14:30 sigma not frozen : {trace(replace(M.ENGINE, sigma_freeze_early=False), '2013-12-13', 870)}")
    print(f"  2020-12-16 15:30 engine reading   : {trace(M.ENGINE, '2020-12-16', 930)}")
    print(f"  2020-12-16 15:30 sigma not frozen : {trace(replace(M.ENGINE, sigma_freeze_early=False), '2020-12-16', 930)}")
    for day in ("2013-12-13", "2020-12-16"):
        i = B.dates.index(dt.date.fromisoformat(day))
        pos = list(eng.vidx).index(i)
        win = [int(x) for x in eng.vidx[pos - 14:pos]]
        ec = [str(B.dates[j]) for j in win if B.early[j]]
        print(f"  early closes in the sigma window of {day}: {ec}; bars at or after 13:00 on them: {[int(B.has[j, 780 - M.S0:].sum()) for j in win if B.early[j]]}")
    n_after = [int(B.has[i, 780 - M.S0:].sum()) for i in range(B.nd) if B.early[i] and B.cash[i] and START <= B.dates[i] <= END]
    print(f"  early-close sessions 2013-2023: {len(n_after)}; bars at or after 13:00 on them: min {min(n_after)}, max {max(n_after)}")

    # ------------------------------------------------------------------------------------------ 9
    sec("9. raw parquet rows behind the two fills quoted in F11")
    rw = {k: raw[k].to_numpy() for k in ("o", "c", "so", "sc")}
    for day, mins in (("2020-12-16", (929, 930, 959)), ("2020-03-17", (599, 600, 630))):
        dno = (dt.date.fromisoformat(day) - dt.date(1970, 1, 1)).days
        for m in mins:
            k = np.flatnonzero((dayno == dno) & (minute == m))
            assert len(k) == 1
            k = int(k[0])
            print(f"  {day} {hhmm(m)}: o {rw['o'][k]:.3f} so {rw['so'][k]:.3f} o+so {rw['o'][k] + rw['so'][k]:.3f} | c {rw['c'][k]:.3f}")

    # ------------------------------------------------------------------------------------------ 10
    sec("10. F2: sessions whose exposure differs between 'valid sessions only' and 'every cash session' closes")
    e_all = M.Strategy(B, replace(M.ENGINE, size_valid_only=False)).expo
    in_per = np.array([START <= x <= END for x in B.dates])
    diff = eng.valid & in_per & (np.abs(eng.expo - e_all) > 1e-12)
    skipped = B.cash & ~eng.valid & in_per
    print(f"  cash sessions of 2013-2023 not valid for the engine (no bar at 09:30 / 09:31): {int(skipped.sum())}")
    print(f"  valid sessions whose exposure differs: {int(diff.sum())} of {int((eng.valid & in_per).sum())}; "
          f"largest |difference| {float(np.max(np.abs(eng.expo - e_all)[eng.valid & in_per])):.3f}; mean exposure {float(eng.expo[eng.valid & in_per].mean()):.4f} "
          f"(valid only) versus {float(e_all[eng.valid & in_per].mean()):.4f} (every cash session)")
    runs = []
    cur = 0
    for i in np.flatnonzero(eng.valid & in_per):
        if diff[i]:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    if cur:
        runs.append(cur)
    print(f"  lengths of the runs of consecutive valid sessions with a different exposure: {runs}")
    for day in ("2020-03-10", "2020-03-17", "2020-03-18", "2020-03-31"):
        i = B.dates.index(dt.date.fromisoformat(day))
        print(f"  {day}: exposure {eng.expo[i]:.3f} (valid only) versus {e_all[i]:.3f} (every cash session)")

    # ------------------------------------------------------------------------------------------ 11
    sec("11. F14 / F15 details: bars of the engine's mask, 2013 bars that do have a spread")
    msk = (d.mod >= d.open_min) & (d.mod < d.close_min)
    print(f"  bars with 09:30 <= minute < 16:00 in the engine's arrays: {int(msk.sum())} (report: 1,145,740); in my matrices: {int(B.has.sum())}")
    dnow = L.with_costs(d, "now", target_bps=0.50)
    yr = d.bar_day.astype("datetime64[Y]").astype(int) + 1970
    k = msk & (yr == 2013)
    kz = k & (d.sc > 0)
    print(f"  2013 after rescaling: median sc/c over all session bars {np.median(dnow.sc[k] / d.c[k] * 1e4):.4f} bp; over the bars with a recorded spread > 0 "
          f"{np.median(dnow.sc[kz] / d.c[kz] * 1e4):.4f} bp (report: 0.5308); bars with sc == 0: {int((k & (d.sc == 0)).sum())}, with so == 0: {int((k & (d.so == 0)).sum())}")
    print(f"  default target of with_costs when target_bps is not given (mean of the medians of the last two years of the file): "
          f"{float(L.session_spread_bps(d).iloc[-2:].mean()):.4f} bp")

    # ------------------------------------------------------------------------------------------ 12
    sec("12. F8: holidays and early closes 2024-2030 typed in by hand versus the engine's rules (no data involved)")
    hol = """
    2024-01-01 2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25
    2025-01-01 2025-01-09 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25
    2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25
    2027-01-01 2027-01-18 2027-02-15 2027-03-26 2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-12-24
    2028-01-17 2028-02-21 2028-04-14 2028-05-29 2028-06-19 2028-07-04 2028-09-04 2028-11-23 2028-12-25
    2029-01-01 2029-01-15 2029-02-19 2029-03-30 2029-05-28 2029-06-19 2029-07-04 2029-09-03 2029-11-22 2029-12-25
    2030-01-01 2030-01-21 2030-02-18 2030-04-19 2030-05-27 2030-06-19 2030-07-04 2030-09-02 2030-11-28 2030-12-25
    """.split()
    ear = """
    2024-07-03 2024-11-29 2024-12-24  2025-07-03 2025-11-28 2025-12-24  2026-11-27 2026-12-24  2027-11-26
    2028-07-03 2028-11-24  2029-07-03 2029-11-23 2029-12-24  2030-07-03 2030-11-29 2030-12-24
    """.split()
    eh = sorted(str(x.date()) for y in range(2024, 2031) for x in L.us_holidays(y))
    ee = sorted(str(x.date()) for y in range(2024, 2031) for x in L.us_early_closes(y))
    print(f"  holidays 2024-2030: by hand {len(hol)}, engine {len(eh)}; only by hand {sorted(set(hol) - set(eh))}; only engine {sorted(set(eh) - set(hol))}")
    print(f"  early closes 2024-2030: by hand {len(ear)}, engine {len(ee)}; only by hand {sorted(set(ear) - set(ee))}; only engine {sorted(set(ee) - set(ear))}")

    # ------------------------------------------------------------------------------------------ 13
    sec("13. F11 (time stamp convention): median range of the bars labelled 09:27 ... 09:33 New York, 2015-2023")
    rng = (raw["h"].to_numpy() - raw["l"].to_numpy()) / raw["c"].to_numpy() * 1e4
    wk = (year >= 2015) & (year <= 2023)
    print("  " + " | ".join(f"{hhmm(m)} {np.median(rng[wk & (minute == m)]):.2f} bp ({int((wk & (minute == m)).sum())} bars)" for m in range(567, 574)))

    # ------------------------------------------------------------------------------------------ 14
    sec("14. concentration of the result by year, 'now' 0.5 bp, engine reading (my implementation)")
    Bn = B.rescaled(0.50)
    en = M.Strategy(Bn, M.ENGINE)
    tn = en.run(START, END)
    dln = en.daily(tn, START, END)
    ty = np.array([x.year for x in tn["date"]])
    dy = np.array([x.year for x in dln["date"]])
    tot_d = float(tn["ret"][(ty <= 2019)].sum())
    tot_v = float(tn["ret"][(ty >= 2020)].sum())
    eqd = float(np.log1p(dln["ret"][dy <= 2019]).sum())
    eqv = float(np.log1p(dln["ret"][dy >= 2020]).sum())
    for y in range(2013, 2024):
        s = float(tn["ret"][ty == y].sum())
        lg = float(np.log1p(dln["ret"][dy == y]).sum())
        print(f"   {y}: trades {int((ty == y).sum()):3d}, mean {1e4 * float(tn['ret'][ty == y].mean()):+7.3f} bp, sum of trade returns {s:+.5f} "
              f"({100 * s / (tot_d if y <= 2019 else tot_v):5.1f}% of its period), year return with sizing {100 * (math.exp(lg) - 1):+6.2f}% "
              f"({100 * lg / (eqd if y <= 2019 else eqv):5.1f}% of the period's log growth), Sharpe {M.sharpe(dln['ret'][dy == y]):+.2f}")
    for lab, keep in (("DESIGN without 2018", (dy <= 2019) & (dy != 2018)), ("DESIGN 2013-2017", dy <= 2017), ("DESIGN 2014-2019", (dy >= 2014) & (dy <= 2019))):
        kt = {"DESIGN without 2018": (ty <= 2019) & (ty != 2018), "DESIGN 2013-2017": ty <= 2017, "DESIGN 2014-2019": (ty >= 2014) & (ty <= 2019)}[lab]
        x = tn["ret"][kt].to_numpy()
        print(f"   {lab}: trades {len(x)}, mean {1e4 * x.mean():+.4f} bp, t {x.mean() / x.std(ddof=1) * math.sqrt(len(x)):.2f}, Sharpe {M.sharpe(dln['ret'][keep]):.3f}")
    print(f"\ntotal run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
