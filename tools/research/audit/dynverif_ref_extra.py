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
    print(f"\ntotal run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
