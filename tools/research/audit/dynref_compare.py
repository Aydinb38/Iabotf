#!/usr/bin/env python3
"""
dynref_compare.py -- differential test of tools/research/oprdyn.py (engine under
audit) against the independent reference dynref_ref.py, US100, RECORDED spreads,
2013-01-01 .. 2023-12-31.

  1. blind version == SPEC configuration of the reference (bit for bit)
  2. calendar: independent holiday / early-close lists versus oprlib
  3. session lists and levels (O, PC, sigma, UB, LB) versus the engine
  4. trade by trade: SPEC reference versus engine, ENGINE_LIKE reference versus engine
  5. attribution of every mismatching day to the switch(es) that reconcile it
  6. effect of every switch on the summary statistics
  7. decision trace of every mismatching day (evidence)

Run from the repository root:  python3 tools/research/audit/dynref_compare.py
Reads data/idx_dv only.
"""
from __future__ import annotations

import datetime as dt
import itertools
import sys
import time

import numpy as np
import pandas as pd

import dynref_common as C
import dynref_ref as R

T0 = time.time()
TRADE_SWITCHES = ("first_bar_max", "sigma_early_cutoff", "pc_from_valid_only", "missing_band", "flat_missing")
LABEL = {
    "first_bar_max": "S1 first-bar rule (09:31 accepted as session open)",
    "sigma_early_cutoff": "S2 sigma window: early-close days frozen after 12:59",
    "pc_from_valid_only": "S3 PC taken from the previous VALID session",
    "missing_band": "S4 missing bar M-1: band of the last existing bar",
    "flat_missing": "S5 missing flat bar on an early close",
    "sigma_min_sessions": "S6 sigma with 10..13 sessions",
    "size_from_valid_only": "S7 sizing closes from valid sessions only",
}


def section(title):
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)


def stats_line(name, trades):
    s = R.summarize(trades)
    des = trades[trades["date"].map(lambda d: d.year <= 2019)]
    val = trades[trades["date"].map(lambda d: d.year >= 2020)]
    return (f"{name:<46s} n={s['n']:4d} mean={s['mean_bp']:+.4f}bp sum={s['sum_ret']:+.5f} | "
            f"DESIGN n={len(des)} mean={1e4 * des['ret'].mean():+.4f}bp sum={des['ret'].sum():+.5f} | "
            f"VALID n={len(val)} mean={1e4 * val['ret'].mean():+.4f}bp sum={val['ret'].sum():+.5f}")


def main():
    days = R.load_days(C.parquet_path("US100"))

    # ------------------------------------------------------------------ 1
    section("1. blind version (written before the engine was read) versus the SPEC configuration")
    import dynref_v0_blind as B
    bdays = B.load_days(C.parquet_path("US100"))
    btr = B.Reference(bdays).run(C.START, C.END)
    ref_spec = R.Reference(days, R.SPEC)
    t_spec = ref_spec.run(C.START, C.END)
    same = (len(btr) == len(t_spec)
            and all((btr[c].values == t_spec[c].values).all() for c in ("date", "dir", "entry_min", "exit_min", "entry", "exit")))
    print(f"blind: {len(btr)} trades, sum {btr['ret'].sum():.10f} | SPEC: {len(t_spec)} trades, sum {t_spec['ret'].sum():.10f} "
          f"| identical trade lists: {same}")

    # ------------------------------------------------------------------ engine
    data = C.engine_load("US100")
    S, ub, lb, dm, tr = C.engine_run(data)
    E = C.engine_trades_frame(tr)
    dE = C.by_day(E)

    # ------------------------------------------------------------------ 2
    section("2. calendar: independent derivation versus oprlib.us_holidays / us_early_closes")
    import oprlib as L
    for y0, y1 in ((2012, 2023), (2024, 2030)):
        mine_h, mine_e, eng_h, eng_e = set(), set(), set(), set()
        for y in range(y0, y1 + 1):
            mine_h |= set(R.us_market_holidays(y))
            mine_e |= set(R.us_early_closes(y))
            eng_h |= {pd.Timestamp(x).date() for x in L.us_holidays(y)}
            eng_e |= {pd.Timestamp(k).date() for k in L.us_early_closes(y)}
        print(f"{y0}-{y1}: holidays reference {len(mine_h)} engine {len(eng_h)} only-ref {sorted(mine_h - eng_h)} "
              f"only-engine {sorted(eng_h - mine_h)}")
        print(f"{y0}-{y1}: early closes reference {len(mine_e)} engine {len(eng_e)} only-ref {sorted(mine_e - eng_e)} "
              f"only-engine {sorted(eng_e - mine_e)}")
    # what the data say: weekday sessions that stop around 13:00 and are in neither list
    susp = []
    hol_all = {}
    early_all = {}
    for y in range(2012, 2024):
        hol_all.update(R.us_market_holidays(y))
        early_all.update(R.us_early_closes(y))
    for d in sorted(days):
        if d.weekday() >= 5 or d in hol_all or d in early_all or d < C.START:
            continue
        last = days[d].last_bar(R.S1)
        if last is not None and last < 900:
            susp.append((d, days[d].next_bar(R.S0, R.S1), last, days[d].nbars))
    print(f"weekday sessions 2013-2023, neither holiday nor early close, whose last bar is before 15:00: {len(susp)}")
    for d, a, b, n in susp:
        print(f"   {d} {d.strftime('%a')} first bar {C.hhmm(a)} last bar {C.hhmm(b)} bars {n}")
    hd = [d for d in sorted(days) if d in hol_all and d >= C.START]
    late = [(str(d), C.hhmm(days[d].last_bar(R.S1)), days[d].nbars) for d in hd if days[d].last_bar(R.S1) > 780]
    print(f"listed holidays 2013-2023 that have session bars in the file: {len(hd)}; of which the feed goes on after 13:00: {late}")
    ed = [d for d in sorted(early_all) if d in days and d >= C.START]
    print(f"listed early closes 2013-2023 present in the file: {len(ed)}; latest last bar {max(C.hhmm(days[d].last_bar(R.S1)) for d in ed)}"
          f" (a full session would end at 15:59)")
    engdays = {pd.Timestamp(x).date(): i for i, x in enumerate(data.days)}
    flat_ref = {d: (-1 if (d.weekday() >= 5 or d in hol_all) else (775 if d in early_all else 10 ** 6)) for d in engdays}
    bad = [d for d, i in engdays.items() if int(data.flatcap[i]) != flat_ref[d]]
    print(f"engine flatcap versus reference calendar on the {len(engdays)} days of the file: {len(bad)} differences {bad[:5]}")

    # ------------------------------------------------------------------ 3
    section("3. sessions and levels")
    ok_days = [pd.Timestamp(x).date() for x in data.days[S.ok]]
    ref_eng = R.Reference(days, R.ENGINE_LIKE)
    print(f"engine valid sessions (Session.ok): {len(ok_days)} | reference SPEC: {len(ref_spec.valid)} "
          f"| reference ENGINE_LIKE: {len(ref_eng.valid)} | cash sessions with bars: {len(ref_spec.sessions)}")
    print(f"  engine-only versus SPEC : {sorted(set(ok_days) - set(ref_spec.valid))}")
    print(f"  SPEC-only versus engine : {sorted(set(ref_spec.valid) - set(ok_days))}")
    print(f"  engine versus ENGINE_LIKE: identical = {ok_days == ref_eng.valid}")
    inval = [d for d in ref_spec.sessions if d not in ref_spec.valid_set]
    print(f"cash sessions without a 09:30 bar: {len(inval)}")
    for d in inval:
        fb = days[d].next_bar(R.S0, R.S1)
        print(f"   {d} {d.strftime('%a')} first bar {C.hhmm(fb)} last bar {C.hhmm(days[d].last_bar(R.S1))} bars {days[d].nbars}"
              f"  -> engine: {'valid (O = open of 09:31)' if d in set(ok_days) else 'not valid'}")

    print("valid engine sessions 2013-2023 whose previous close (S.prev_close) is NOT the close of the previous cash session:")
    npc = 0
    for d in ref_eng.valid:
        if not (C.START <= d <= C.END):
            continue
        i = engdays[d]
        prev = ref_spec.sessions[ref_spec.sessions.index(d) - 1]
        true_pc = ref_spec.cash_close(prev)
        if S.prev_close[i] != true_pc:
            npc += 1
            err = S.prev_close[i] / true_pc - 1.0
            print(f"   {d}: engine PC {S.prev_close[i]:.3f} = close of {ref_eng.pc_date[d]}; previous cash session {prev} "
                  f"[{C.hhmm(days[prev].next_bar(R.S0, R.S1))}-{C.hhmm(days[prev].last_bar(R.S1))}, {days[prev].nbars} bars] "
                  f"closed at {true_pc:.3f}; error {100 * err:+.2f}% = {abs(err) / ref_eng.sigma[d][29]:.1f} x sigma(09:59)")
    print(f"   -> {npc} sessions")
    # the 2013 hole of the file
    i_h = ref_spec.sessions.index(dt.date(2013, 5, 22))
    print(f"data hole: cash sessions around it {[str(x) for x in ref_spec.sessions[i_h - 2:i_h + 3]]}")
    ex_s, ex_e = ref_spec.exposures(), ref_eng.exposures()
    row = [(str(x), round(ex_s.get(x, float('nan')), 2), round(ex_e.get(x, float('nan')), 2))
           for x in ref_spec.sessions[i_h:i_h + 19] if x in ref_spec.valid_set]
    print(f"   exposure (literal / engine-like) of the sessions that follow: {row}")
    k_h = ref_spec.valid.index(dt.date(2013, 5, 23))
    print(f"   sigma window of 2013-05-23: {ref_spec.valid[k_h - 14]} .. {ref_spec.valid[k_h - 1]}; "
          f"of 2013-06-13: {ref_spec.valid[ref_spec.valid.index(dt.date(2013, 6, 13)) - 14]} .. "
          f"{ref_spec.valid[ref_spec.valid.index(dt.date(2013, 6, 13)) - 1]}")

    # levels of the engine per day and minute
    nd = len(data.days)
    UBm = np.full((nd, S.n), np.nan)
    LBm = np.full((nd, S.n), np.nan)
    UBm[S.day_of, S.k] = ub
    LBm[S.day_of, S.k] = lb
    sg = S.sigma(14)

    def level_diff(ref, name):
        mo = mp = ms = mb = 0.0
        nb = 0
        worst = None
        for d in ref.valid:
            if not (C.START <= d <= C.END) or d not in engdays:
                continue
            i = engdays[d]
            if not S.ok[i] or ref.bands(d) is None:
                continue
            mo = max(mo, abs(S.O[i] - ref.session_open(d)))
            dpc = abs(S.prev_close[i] - ref.pc[d])
            mp = max(mp, dpc)
            UBr, LBr = ref.bands(d)
            for k in range(R.NMIN):
                if days[d].c[k] is None:
                    continue
                s_ref = ref.sigma[d][k]
                if s_ref is None or np.isnan(sg[i, k]):
                    continue
                e1 = abs(sg[i, k] - s_ref)
                if e1 > ms:
                    ms = e1
                e2 = max(abs(UBm[i, k] - UBr[k]), abs(LBm[i, k] - LBr[k])) / UBr[k]
                nb += 1
                if e2 > mb:
                    mb = e2
                    worst = (d, R.S0 + k)
        print(f"{name}: max|O diff| {mo:.3g}  max|PC diff| {mp:.3g}  max|sigma diff| {ms:.3g}  "
              f"max relative band diff {mb:.3g} at {worst} over {nb} bars")

    level_diff(ref_eng, "engine versus reference ENGINE_LIKE")
    level_diff(ref_spec, "engine versus reference SPEC       ")

    # ------------------------------------------------------------------ 4
    section("4. trade by trade (date, direction, entry minute, exit minute, entry price, exit price; tolerance 1e-9)")
    t_eng = ref_eng.run(C.START, C.END)
    dS = C.by_day(t_spec)
    dL = C.by_day(t_eng)
    for name, dref in (("reference SPEC", dS), ("reference ENGINE_LIKE", dL)):
        mc = C.match_counts(dref, dE)
        dd = C.diff_days(dref, dE)
        print(f"{name:<22s} vs engine: reference trades {mc['n_a']}, engine trades {mc['n_b']}, exact matches {mc['exact']} "
              f"({100.0 * mc['exact'] / mc['n_a']:.2f}% of reference, {100.0 * mc['exact'] / mc['n_b']:.2f}% of engine), "
              f"same entry/other exit {mc['same_entry_other_exit']}, same times/other price {mc['same_key_other_price']}, "
              f"reference only {mc['only_a']}, engine only {mc['only_b']}, days that differ {len(dd)}")
    pd_max = 0.0
    for d in dE:
        for a, b in zip(dE[d], dL.get(d, [])):
            pd_max = max(pd_max, abs(a[3] - b[3]), abs(a[4] - b[4]))
    print(f"largest price difference between engine and ENGINE_LIKE fills: {pd_max:.3g}")
    print("engine exit reasons:", {{3: 'flat time', 4: 'rule', 5: 'last bar of the day'}[k]: int(v)
                                   for k, v in E['reason'].value_counts().items()})
    print("reference SPEC exits:", t_spec["why"].value_counts().to_dict())
    bad_days = C.diff_days(dS, dE)

    # ------------------------------------------------------------------ 5
    section("5. attribution of each mismatching day (reference SPEC versus engine)")
    cache = {}

    def trades_for(names):
        key = tuple(sorted(names))
        if key not in cache:
            cfg = R.flip(R.SPEC, key, R.ENGINE_LIKE) if key else R.SPEC
            cache[key] = R.Reference(days, cfg).run(C.START, C.END)
        return cache[key]

    subsets = [()]
    for r in range(1, len(TRADE_SWITCHES) + 1):
        subsets += list(itertools.combinations(TRADE_SWITCHES, r))
    per_subset_days = {}
    for sub in subsets:
        per_subset_days[sub] = C.by_day(trades_for(sub))
    full = tuple(sorted(TRADE_SWITCHES))
    print(f"all {len(TRADE_SWITCHES)} trade switches flipped: days that differ from the engine = "
          f"{len(C.diff_days(per_subset_days[tuple(TRADE_SWITCHES)], dE))}")
    attribution = {}
    for d in bad_days:
        minimal = []
        for sub in subsets:
            if C.same_day(per_subset_days[sub].get(d, []), dE.get(d, [])):
                if not any(set(m) <= set(sub) for m in minimal):
                    minimal.append(sub)
        attribution[d] = minimal
        e_sum = C.day_sum(dE.get(d, []))
        r_sum = C.day_sum(dS.get(d, []))
        print(f"{d} {d.strftime('%a')}: reconciled by {[' + '.join(m) for m in minimal]}  "
              f"engine {1e4 * e_sum:+.1f}bp, reference {1e4 * r_sum:+.1f}bp, engine - reference {1e4 * (e_sum - r_sum):+.1f}bp")
        print(f"      REF: {C.fmt_trades(dS.get(d, []))}")
        print(f"      ENG: {C.fmt_trades(dE.get(d, []))}")
    # other configurations in which a switch matters although the final trades agree
    print("\nper class (switch): days, trades and return attributed")
    cls = {}
    for d, minimal in attribution.items():
        key = " + ".join(minimal[0]) if len(minimal) == 1 else " | ".join(" + ".join(m) for m in minimal)
        cls.setdefault(key, []).append(d)
    for key, lst in cls.items():
        e_sum = sum(C.day_sum(dE.get(d, [])) for d in lst)
        r_sum = sum(C.day_sum(dS.get(d, [])) for d in lst)
        ne = sum(len(dE.get(d, [])) for d in lst)
        nr = sum(len(dS.get(d, [])) for d in lst)
        print(f"  {key:<45s} days {len(lst)} ({', '.join(str(x) for x in lst)}): engine {ne} trades {1e4 * e_sum:+.1f}bp, "
              f"reference {nr} trades {1e4 * r_sum:+.1f}bp, difference {1e4 * (e_sum - r_sum):+.1f}bp")

    # ------------------------------------------------------------------ 6
    section("6. summary statistics and the effect of each switch (recorded spreads)")
    print(stats_line("engine (oprdyn.run_dyn)", E))
    print(stats_line("reference ENGINE_LIKE", t_eng))
    print(stats_line("reference SPEC (literal)", t_spec))
    print("single switch flipped from SPEC towards the engine:")
    for s in TRADE_SWITCHES + ("sigma_min_sessions",):
        t = trades_for((s,)) if s in TRADE_SWITCHES else R.Reference(days, R.flip(R.SPEC, s, R.ENGINE_LIKE)).run(C.START, C.END)
        dd = C.diff_days(C.by_day(t), dS)
        print("  " + stats_line(LABEL[s][:44], t) + f" | days changed vs SPEC {len(dd)}")
    print("single switch put back to the literal reading, starting from the engine:")
    for s in TRADE_SWITCHES:
        t = R.Reference(days, R.flip(R.ENGINE_LIKE, s, R.SPEC)).run(C.START, C.END)
        dd = C.diff_days(C.by_day(t), dE)
        print("  " + stats_line(LABEL[s][:44], t) + f" | days changed vs engine {len(dd)}: {[str(x) for x in dd]}")
    print("\nper year: trades and sum of the trade returns")
    ye = E.groupby(E["date"].map(lambda d: d.year))["ret"].agg(["size", "sum"])
    yr = t_spec.groupby(t_spec["date"].map(lambda d: d.year))["ret"].agg(["size", "sum"])
    yl = t_eng.groupby(t_eng["date"].map(lambda d: d.year))["ret"].agg(["size", "sum"])
    print(f"{'year':>6s} {'eng n':>6s} {'eng sum':>10s} {'like n':>6s} {'like sum':>10s} {'spec n':>6s} {'spec sum':>10s} {'eng-spec':>10s}")
    for y in ye.index:
        print(f"{y:>6d} {int(ye.loc[y, 'size']):>6d} {ye.loc[y, 'sum']:>+10.5f} {int(yl.loc[y, 'size']):>6d} {yl.loc[y, 'sum']:>+10.5f} "
              f"{int(yr.loc[y, 'size']):>6d} {yr.loc[y, 'sum']:>+10.5f} {ye.loc[y, 'sum'] - yr.loc[y, 'sum']:>+10.5f}")
    print(f"{'all':>6s} {len(E):>6d} {E['ret'].sum():>+10.5f} {len(t_eng):>6d} {t_eng['ret'].sum():>+10.5f} "
          f"{len(t_spec):>6d} {t_spec['ret'].sum():>+10.5f} {E['ret'].sum() - t_spec['ret'].sum():>+10.5f}")

    # sizing and daily returns
    import oprdyn as Dn
    dr = Dn.daily_returns(tr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0)
    for name, ref, t in (("ENGINE_LIKE", ref_eng, t_eng), ("SPEC", ref_spec, t_spec)):
        drr = ref.daily_returns(t, C.START, C.END)
        if name == "ENGINE_LIKE":
            idx = [x.date() for x in dr.index]
            same_idx = idx == list(drr["date"])
            md = float(np.max(np.abs(dr.values - drr["ret"].values))) if same_idx else float("nan")
            lev = np.nan_to_num(np.minimum(4.0, 0.02 / S.daily_vol(14)), nan=0.0)
            ml = max(abs(lev[engdays[d]] - e) for d, e in zip(drr["date"], drr["expo"]))
            print(f"\ndaily returns engine vs reference ENGINE_LIKE: same {len(idx)} days = {same_idx}, "
                  f"max |daily return diff| {md:.3g}, max |exposure diff| {ml:.3g}")
        for lab, a, b in (("2013-2023", 2013, 2023), ("DESIGN 2013-2019", 2013, 2019), ("VALID 2020-2023", 2020, 2023)):
            sub = drr[drr["date"].map(lambda d: a <= d.year <= b)]
            eng_sub = dr[(dr.index.year >= a) & (dr.index.year <= b)]
            print(f"  {name:<12s} {lab:<17s} days {len(sub)} mean exposure {sub['expo'].mean():.3f} "
                  f"Sharpe reference {R.sharpe(sub):.3f} | engine perf(): {Dn.perf(eng_sub)['sharpe']} over {len(eng_sub)} days")

    # ------------------------------------------------------------------ 7
    section("7. decision trace of every mismatching day")
    okset = set(ok_days)
    for d in bad_days:
        day = days[d]
        fb = day.next_bar(R.S0, R.S1)
        gaps = []
        k = 0
        while k < R.NMIN:
            if day.c[k] is None:
                j = k
                while j < R.NMIN and day.c[j] is None:
                    j += 1
                gaps.append(f"{C.hhmm(R.S0 + k)}-{C.hhmm(R.S0 + j - 1)}")
                k = j
            else:
                k += 1
        print(f"\n--- {d} {d.strftime('%a')}  bars {day.nbars}  first bar {C.hhmm(fb)}  missing {gaps[:12]}{' ...' if len(gaps) > 12 else ''}")
        print(f"    reconciled by: {[' + '.join(m) for m in attribution[d]]}")
        for name, ref in (("SPEC", ref_spec), ("ENGINE_LIKE", ref_eng)):
            if d not in ref.valid_set:
                print(f"    {name:<11s}: session not valid (no 09:30 bar) -> no decision")
                continue
            pcd = ref.pc_date.get(d)
            win = ref.valid[ref.valid.index(d) - 14:ref.valid.index(d)]
            print(f"    {name:<11s}: O {ref.session_open(d):.3f}  PC {ref.pc.get(d):.3f} (close of {pcd})  "
                  f"sigma window {win[0]}..{win[-1]}  early closes in window {[str(w) for w in win if w in ref.early]}")
            trace = []
            ref.simulate_day(d, trace)
            for t in trace:
                if "skipped" in t:
                    print(f"        {C.hhmm(t['mark'])} no decision: the {C.hhmm(t['mark'])} bar is missing (pos {t['pos_before']:+d})")
                    continue
                c, u, l, A = t["c"], t["ub"], t["lb"], t["A"]
                flag = ""
                if c > u and c > A:
                    flag = "c>UB & c>A"
                elif c < l and c < A:
                    flag = "c<LB & c<A"
                print(f"        {C.hhmm(t['mark'])} dec.bar {C.hhmm(t['dec_bar'])} c {c:.3f} UB {u:.3f} LB {l:.3f} A {A:.3f} "
                      f"pos {t['pos_before']:+d} {flag}")
        print(f"    REF SPEC trades: {C.fmt_trades(dS.get(d, []))}")
        print(f"    ENGINE trades  : {C.fmt_trades(dE.get(d, []))}")
    # ------------------------------------------------------------------ 8
    section("8. missing bars, ties and same-mark reversals (points on which both implementations agree)")
    trace = []
    ref_spec.run(C.START, C.END, trace)
    n_dec = sum(1 for t in trace if "skipped" not in t)
    by_year = {}
    for t in trace:
        y = t["date"].year
        rec = by_year.setdefault(y, {"decisions": 0, "mark_missing": 0, "mark_missing_in_pos": 0, "prev_missing": 0,
                                     "prev_missing_stale_min": []})
        if "skipped" in t:
            rec["mark_missing"] += 1
            rec["mark_missing_in_pos"] += int(t["pos_before"] != 0)
        else:
            rec["decisions"] += 1
            if t["dec_bar"] != t["mark"] - 1:
                rec["prev_missing"] += 1
                rec["prev_missing_stale_min"].append(t["mark"] - 1 - t["dec_bar"])
    print("year  decisions  bar M missing (decision lost; of which in position)  bar M-1 missing (decided on an older close; median / max age in minutes)")
    for y in sorted(by_year):
        r = by_year[y]
        st = r["prev_missing_stale_min"]
        print(f"{y}  {r['decisions']:9d}  {r['mark_missing']:6d} ({r['mark_missing_in_pos']:3d})"
              f"{'':38s}{r['prev_missing']:6d}  ({(int(np.median(st)) if st else 0)} / {(max(st) if st else 0)})")
    tot_mm = sum(r["mark_missing"] for r in by_year.values())
    tot_pm = sum(r["prev_missing"] for r in by_year.values())
    print(f"total: {n_dec} decisions taken, {tot_mm} lost because bar M is missing, {tot_pm} taken on a close older than M-1")
    ties = {"c==UB": 0, "c==LB": 0, "c==A": 0}
    near = []
    for t in trace:
        if "skipped" in t:
            continue
        ties["c==UB"] += int(t["c"] == t["ub"])
        ties["c==LB"] += int(t["c"] == t["lb"])
        ties["c==A"] += int(t["c"] == t["A"])
        near.append(min(abs(t["c"] - t["ub"]), abs(t["c"] - t["lb"]), abs(t["c"] - t["A"])) / t["c"])
    print(f"exact ties in {n_dec} decisions: {ties}; smallest relative distance between c and a level: {min(near):.3g}; "
          f"decisions within 1e-9: {sum(1 for x in near if x < 1e-9)}, within 1e-6: {sum(1 for x in near if x < 1e-6)}")
    rev = 0
    for d, lst in dE.items():
        for a, b in zip(lst[:-1], lst[1:]):
            if a[2] == b[1] and a[0] == -b[0]:
                rev += 1
    rev_ref = 0
    for d, lst in dS.items():
        for a, b in zip(lst[:-1], lst[1:]):
            if a[2] == b[1] and a[0] == -b[0]:
                rev_ref += 1
    print(f"exit and opposite entry at the same mark: engine {rev}, reference SPEC {rev_ref}")
    print("positions closed on the last bar of a truncated day (no flat-time bar):")
    for r in E[E["reason"] == 5].itertuples(index=False):
        last = days[r.date].last_bar(R.S1)
        print(f"   {r.date} {'L' if r.dir > 0 else 'S'} entry {C.hhmm(r.entry_min)} exit {C.hhmm(r.exit_min)} "
              f"(last bar of the day {C.hhmm(last)}) {1e4 * r.ret:+.1f}bp")
    print("sensitivity to the two other readings of a missing bar (reference, recorded spreads):")
    print("  " + stats_line("SPEC (bar M missing: lost; M-1 missing: older close)", t_spec))
    for nm, kw in (("A1 bar M missing -> next existing bar", dict(missing_exec="next")),
                   ("A2 bar M-1 missing -> no decision", dict(missing_decision="skip")),
                   ("A1 + A2", dict(missing_exec="next", missing_decision="skip")),
                   ("A3 sigma window: full sessions only", dict(sigma_full_only=True))):
        from dataclasses import replace
        t = R.Reference(days, replace(R.SPEC, **kw)).run(C.START, C.END)
        dd = C.diff_days(C.by_day(t), dS)
        yrs = sorted({x.year for x in dd})
        print("  " + stats_line(nm, t) + f" | days changed vs SPEC {len(dd)} (years {yrs})")
    print(f"\ntotal run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
