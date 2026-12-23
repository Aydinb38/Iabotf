#!/usr/bin/env python3
"""
dynref_fuzz.py -- synthetic differential test of tools/research/oprdyn.py against
the reference dynref_ref.py (ENGINE_LIKE configuration) plus hand-built
scenarios for the rules that the real data never exercise (ties).

No market file is read: every data set is generated here and handed to both
implementations (the engine through oprlib.Data, the reference through
days_from_frame).  The generator stresses the cases that are rare in the real
file: missing 09:30 bar, late starts, truncated days, missing mark bars, missing
M-1 bars, missing flat bars, early closes with and without bars after 13:00,
holidays, weekend bars.

Run from the repository root:  python3 tools/research/audit/dynref_fuzz.py [n_seeds]
"""
from __future__ import annotations

import datetime as dt
import math
import sys
import time

import numpy as np
import pandas as pd

import dynref_common as C
import dynref_ref as R

import oprlib as L
import oprdyn as Dn


def epoch(d: dt.date, minute: int) -> int:
    return int(dt.datetime(d.year, d.month, d.day, minute // 60, minute % 60, tzinfo=R.NY).timestamp())


def synth(seed: int, first=dt.date(2019, 5, 6), n_cal_days=330, p_flat=0.15) -> pd.DataFrame:
    """random-walk minute bars 09:00..16:29 New York with many kinds of holes"""
    rng = np.random.default_rng(seed)
    rows = []
    price = 7500.0
    d = first
    for _ in range(n_cal_days):
        wd = d.weekday()
        if wd >= 5:
            if rng.random() < 0.1:          # a stray weekend bar inside the session window
                rows.append((epoch(d, 600), price, price, price, price, 1.0, 1.0, 1.0, 1.0, 1.0))
            d += dt.timedelta(days=1)
            continue
        price *= math.exp(rng.normal(0.0, 0.006))                 # overnight gap
        u = rng.random()
        first_ok = 0
        if u < 0.06:
            first_ok = 571                                       # only the 09:30 bar is missing
        elif u < 0.10:
            first_ok = 572 + int(rng.integers(0, 90))            # late start
        trunc = 10 ** 9
        if rng.random() < 0.05:
            trunc = int(rng.integers(605, 958))                  # the feed stops early
        stop_1300 = rng.random() < 0.5                           # half of the days: nothing after 13:14 / 13:00
        vol = 0.0004 * math.exp(rng.normal(0.0, 0.5))
        drift = rng.normal(0.0, 0.00004)
        hole_a = int(rng.integers(570, 960)) if rng.random() < 0.15 else -1   # a 5..40 minute hole
        hole_b = hole_a + int(rng.integers(5, 40))
        no_1255 = (d in EARLY) and rng.random() < 0.35           # early close without any bar from 12:55 to 12:59
        for m in range(540, 990):
            o = price
            c = o * math.exp(drift + rng.normal(0.0, vol))
            h = max(o, c) * (1.0 + abs(rng.normal(0.0, vol / 2)))
            l = min(o, c) * (1.0 - abs(rng.normal(0.0, vol / 2)))
            price = c
            drop = False
            if 570 <= m < first_ok or m > trunc:
                drop = True
            if hole_a <= m <= hole_b:
                drop = True
            if rng.random() < 0.01:
                drop = True
            if m >= 600 and (m - 600) % 30 == 0 and rng.random() < 0.08:     # mark bar
                drop = True
            if m >= 599 and (m - 599) % 30 == 0 and rng.random() < 0.08:     # bar M-1
                drop = True
            if m in (775, 959) and rng.random() < p_flat:                    # flat bars
                drop = True
            if 776 <= m <= 779 and rng.random() < 0.30:
                drop = True
            if no_1255 and 775 <= m <= 779:
                drop = True
            if m >= 780 and stop_1300 and (d in EARLY) and m > 780 + int(rng.integers(0, 15)):
                drop = True
            if drop:
                continue
            sp = [round(float(x), 3) for x in rng.uniform(0.5, 3.0, 4)]
            rows.append((epoch(d, m), round(o, 2), round(h, 2), round(l, 2), round(c, 2), sp[0], sp[1], sp[2], sp[3],
                         float(rng.uniform(0.01, 1.0))))
        d += dt.timedelta(days=1)
    df = pd.DataFrame(rows, columns=["ts", "o", "h", "l", "c", "so", "sh", "sl", "sc", "vol"])
    return df.sort_values("ts").reset_index(drop=True)


EARLY = {}
for _y in range(2012, 2031):
    EARLY.update(R.us_early_closes(_y))


def run_both(df: pd.DataFrame, cfg=R.ENGINE_LIKE):
    data = L.Data("US100", df, "America/New_York", 570, 960)
    L.apply_calendar(data)
    S = Dn.Session(data)
    ub, lb = S.noise_bands(14, 1.0)
    tr = Dn.run_dyn(S, ub, lb, days_mask=None, **C.ENGINE_KW)
    E = C.engine_trades_frame(tr)
    days = R.days_from_frame(df)
    ref = R.Reference(days, cfg)
    T = ref.run(dt.date(1990, 1, 1), dt.date(2100, 1, 1))
    dr = Dn.daily_returns(tr, S, "vol", target=0.02, max_lev=4.0)
    drr = ref.daily_returns(T, dt.date(1990, 1, 1), dt.date(2100, 1, 1))
    return data, S, E, ref, T, dr, drr


def fuzz(n_seeds: int, early_season: bool = False):
    """early_season: data sets limited to 10 October .. 31 December of a year between 2012 and 2029 (day after
    Thanksgiving and Christmas Eve), the 12:55 bar being dropped half of the time"""
    tot = dict(ref=0, eng=0, exact=0, days_diff=0, sessions=0)
    kinds = dict(first571=0, late=0, early=0, early_trades=0, reason5=0, flat_next=0, stale=0, lost=0, daily_max=0.0)
    for seed in range(n_seeds):
        if early_season:
            df = synth(10_000 + seed, first=dt.date(2012 + seed % 18, 10, 10), n_cal_days=83, p_flat=0.5)
        else:
            df = synth(seed)
        data, S, E, ref, T, dr, drr = run_both(df)
        dE, dT = C.by_day(E), C.by_day(T)
        mc = C.match_counts(dT, dE)
        dd = C.diff_days(dT, dE)
        tot["ref"] += mc["n_a"]
        tot["eng"] += mc["n_b"]
        tot["exact"] += mc["exact"]
        tot["days_diff"] += len(dd)
        tot["sessions"] += len(ref.valid)
        kinds["first571"] += sum(1 for d in ref.valid if ref.days[d].next_bar(R.S0, R.S1) == 571)
        kinds["late"] += len(ref.sessions) - len(ref.valid)
        kinds["early"] += sum(1 for d in ref.valid if d in ref.early)
        kinds["early_trades"] += sum(len(v) for d, v in dT.items() if d in ref.early)
        kinds["reason5"] += int((E["reason"] == 5).sum())
        kinds["flat_next"] += int((T["why"] == "flat_next").sum())
        trace = []
        ref.run(dt.date(1990, 1, 1), dt.date(2100, 1, 1), trace)
        kinds["stale"] += sum(1 for t in trace if "skipped" not in t and t["dec_bar"] != t["mark"] - 1)
        kinds["lost"] += sum(1 for t in trace if "skipped" in t)
        same_idx = [x.date() for x in dr.index] == list(drr["date"])
        if not same_idx:
            print(f"seed {seed}: daily-return calendars differ")
            tot["days_diff"] += 1
        else:
            kinds["daily_max"] = max(kinds["daily_max"], float(np.max(np.abs(dr.values - drr["ret"].values))))
        if dd:
            print(f"seed {seed}: {len(dd)} days differ, first: {dd[0]}")
            print("   REF:", C.fmt_trades(dT.get(dd[0], [])))
            print("   ENG:", C.fmt_trades(dE.get(dd[0], [])))
    return tot, kinds


# --------------------------------------------------------------------------
# hand-built scenarios (ties, order of exit and entry)
# --------------------------------------------------------------------------
def flat_day(d, price, minutes=range(570, 960)):
    return [(epoch(d, m), price, price, price, price, 0.5, 0.5, 0.5, 0.5, 1.0) for m in minutes]


def scenario_frame(today_bars, base=100.0):
    """16 flat sessions at `base` (sigma = 0 at every minute, PC = base) followed by one hand-built day.
    today_bars: {minute: (o, h, l, c)}; minutes not listed are flat at the last close."""
    rows = []
    d = dt.date(2021, 3, 1)
    n = 0
    while n < 16:
        if d.weekday() < 5:
            rows += flat_day(d, base)
            n += 1
        d += dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    last = None
    for m in range(570, 960):
        if m in today_bars:
            o, h, l, c = today_bars[m]
        else:
            o = h = l = c = last
        rows.append((epoch(d, m), o, h, l, c, 0.5, 0.5, 0.5, 0.5, 1.0))
        last = c
    return pd.DataFrame(rows, columns=["ts", "o", "h", "l", "c", "so", "sh", "sl", "sc", "vol"]), d


def scenarios():
    """(title, {minute: (o, h, l, c)}, expected [(direction, entry minute, exit minute)])
    In every scenario the 16 previous sessions are flat at 100, hence sigma(t) = 0 and UB = LB = 100 exactly."""
    out = []
    flat100 = {m: (100, 100, 100, 100) for m in range(570, 599)}

    # T1: entry tie on the band: c == UB and c > A -> no entry (A < 100 thanks to a dip, close back at 100)
    bars = {570: (100, 100, 100, 100)}
    for m in range(571, 599):
        bars[m] = (98, 98, 98, 98)
    bars[599] = (98, 100, 98, 100)
    out.append(("T1  flat, c == UB, c > A at 10:00 -> no entry (strict >)", bars, []))

    # T1b: control, one tick above the band -> long, kept until 15:59
    bars = dict(bars)
    bars[599] = (98, 100.01, 98, 100.01)
    out.append(("T1b control: c = UB + 0.01 -> long at 10:00", bars, [(1, 600, 959)]))

    # T3: entry tie on the average: c > UB and c == A -> no entry (sum of the 30 typical prices = 30 x 101)
    bars = {570: (100, 100, 100, 100), 571: (102, 102, 102, 102)}
    for m in range(572, 600):
        bars[m] = (101, 101, 101, 101)
    out.append(("T3  flat, c > UB, c == A at 10:00 -> no entry (strict >)", bars, []))

    # T2: exit tie on the band: long since 10:00, at 10:30 c == UB and c > A -> hold; exit at 11:00 when c < UB
    bars = dict(flat100)
    bars[599] = (100, 101, 100, 101)
    for m in range(600, 629):
        bars[m] = (90, 90, 90, 90)                   # drags the average far below 100
    bars[629] = (90, 100, 90, 100)                   # c == UB, c > A
    for m in range(630, 659):
        bars[m] = (100, 100, 100, 100)
    bars[659] = (100, 100, 99.99, 99.99)             # c < UB
    out.append(("T2  long, c == UB, c > A at 10:30 -> hold (strict <), exit at 11:00", bars, [(1, 600, 660)]))

    # T4: exit tie on the average: long since 10:00, at 10:30 c > UB and c == A -> hold; exit at 11:00
    # typical prices: 29 x 100, 102 (bar 599), 28 x 102, 101, 101 -> sum 6060 = 60 x 101, c(629) = 101
    bars = dict(flat100)
    bars[599] = (100, 103, 100, 103)
    for m in range(600, 628):
        bars[m] = (102, 102, 102, 102)
    for m in range(628, 659):
        bars[m] = (101, 101, 101, 101)
    bars[659] = (101, 101, 99, 99)                   # c < UB
    out.append(("T4  long, c > UB, c == A at 10:30 -> hold (strict <); at 11:00 c < LB: exit and short", bars,
                [(1, 600, 660), (-1, 660, 959)]))

    # T5: exit and opposite entry at the same mark
    bars = dict(flat100)
    bars[599] = (100, 101, 100, 101)                 # long at 10:00
    for m in range(600, 630):
        bars[m] = (95, 95, 95, 95)                   # c < LB and c < A at 10:30
    out.append(("T5  long, then c < LB and c < A at 10:30 -> long closed and short opened at 10:30", bars,
                [(1, 600, 630), (-1, 630, 959)]))
    return out


def run_scenarios():
    ok_all = True
    for title, bars, expected in scenarios():
        df, day = scenario_frame(bars)
        data, S, E, ref, T, dr, drr = run_both(df)
        dE, dT = C.by_day(E), C.by_day(T)
        trace = []
        ref.simulate_day(day, trace)
        marks = [t for t in trace if "skipped" not in t and t["mark"] in (600, 630, 660)]
        lv = "; ".join(f"{C.hhmm(t['mark'])}: c={t['c']!r} UB={t['ub']!r} A={t['A']!r}" for t in marks)
        same = C.same_day(dT.get(day, []), dE.get(day, []))
        got_e = [(t[0], t[1], t[2]) for t in dE.get(day, [])]
        got_r = [(t[0], t[1], t[2]) for t in dT.get(day, [])]
        ok = same and got_e == expected and got_r == expected
        ok_all &= ok
        print(f"{title}\n    levels  {lv}\n    engine  {C.fmt_trades(dE.get(day, []))}\n    refer.  {C.fmt_trades(dT.get(day, []))}"
              f"\n    engine == reference: {same}; both as expected: {ok}")
    return ok_all


if __name__ == "__main__":
    t0 = time.time()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    print("=== hand-built scenarios (tie rules, exit before entry) ===")
    ok = run_scenarios()
    print(f"all scenarios: engine == reference: {ok}   [{time.time() - t0:.1f}s]")
    for title, kw, k in (("random data sets with holes", dict(), n),
                         ("random data sets around the early closes (10 Oct .. 31 Dec)", dict(early_season=True), 6 * n)):
        t1 = time.time()
        print(f"\n=== {title}: {k} data sets ===")
        tot, kinds = fuzz(k, **kw)
        print(f"valid sessions {tot['sessions']}, reference trades {tot['ref']}, engine trades {tot['eng']}, "
              f"exact matches {tot['exact']}, days that differ {tot['days_diff']}")
        print(f"cases exercised: sessions opening at 09:31 {kinds['first571']}, sessions rejected (late start) {kinds['late']}, "
              f"early-close sessions {kinds['early']} (trades on them {kinds['early_trades']}), "
              f"exits on the last bar of a truncated day {kinds['reason5']}, flat-time exits on a later bar {kinds['flat_next']}, "
              f"decisions on a close older than M-1 {kinds['stale']}, decisions lost (bar M missing) {kinds['lost']}, "
              f"max |daily return difference| {kinds['daily_max']:.3g}   [{time.time() - t1:.1f}s]")
    if len(sys.argv) > 2 and sys.argv[2] == "power":
        # power of the test: put ONE switch back to the literal reading and count the days that then differ from
        # the engine (a switch with 0 everywhere would mean the generator never exercises it)
        print("\n=== power check: days that differ from the engine when one switch is put back to the literal reading ===")
        sets = [("general", synth(s_)) for s_ in range(4)]
        sets += [("early season", synth(10_000 + s_, first=dt.date(2012 + s_ % 18, 10, 10), n_cal_days=83, p_flat=0.5))
                 for s_ in range(24)]
        for sw in ("first_bar_max", "sigma_early_cutoff", "pc_from_valid_only", "missing_band", "flat_missing",
                   "sigma_min_sessions"):
            nd = {"general": 0, "early season": 0}
            for kind, df in sets:
                data, S, E, ref, T, dr, drr = run_both(df, R.flip(R.ENGINE_LIKE, sw, R.SPEC))
                nd[kind] += len(C.diff_days(C.by_day(T), C.by_day(E)))
            print(f"   {sw:<20s} {nd}")
    print(f"total {time.time() - t0:.1f}s")
