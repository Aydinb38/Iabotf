"""a (extension). The truncation test of dynbias_a_truncation.py on OTHER parameter sets of the same engine, so that
every branch of oprdyn._sim_dyn and both level builders are exercised (the Expert Advisor may not keep the paper values):

  paper          the audited configuration (30-minute marks, exit = tighter of band / anchored average)
  every_minute   a decision at every minute from 09:31 (step = xstep = 1): 30 times more decisions next to each pivot,
                 the most sensitive detector of a one-bar look-ahead
  trail1/2/4     the other trailing exits (band only / average only / opposite band);  trail0_long: no trailing exit
  vwap           volume-weighted anchored average (use_vol = 1)
  stop           protective stop inside the bar (stop distance = 0.5 x daily volatility x open, known at 09:30)
  misc           entry without the average filter, min_hold, xfirst, max_trades, slippage, spread multiplier / add-on
  range15        classic fixed opening range (range_bands(15)) through the same simulator

Same rule as the main test: nothing that was unknown at the open of the pivot bar survives (x3 / random / removed),
the whole pipeline is rebuilt, and everything decided at or before the pivot must be identical. A stop that triggers
INSIDE the pivot bar happens after its open and is therefore treated as "after the pivot".

usage: dynbias_a2_truncation_variants.py [n_random=70] [n_targeted=30] [seed=31337] [max_seconds=165]
"""
import os
import sys
import time
import warnings

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B
from dynbias_a_truncation import KINDS, destroy_future

L, Dn = B.L, B.Dn
P = B.PAPER
SETS = {
    "paper": ("noise", dict(P), False),
    "every_minute": ("noise", dict(P, first=571, step=1, xstep=1), False),
    "trail1": ("noise", dict(P, trail=1), False),
    "trail2": ("noise", dict(P, trail=2), False),
    "trail4": ("noise", dict(P, trail=4), False),
    "trail0_long": ("noise", dict(P, trail=0, direction=1), False),
    "vwap": ("noise", dict(P, use_vol=1), False),
    "stop": ("noise", dict(P), True),
    "misc": ("noise", dict(P, entry_avg=0, min_hold=45, xfirst=615, max_trades=2, slip_bps=1.0, sp_mult=2.0, sp_add=0.1, direction=-1), False),
    "range15": ("range", dict(first=585, step=5, xstep=5, trail=4, last_entry=930, flat_time=955), False),
}


def snap(cols):
    df = {k: pd.Series(v, copy=False) for k, v in cols.items()}
    tz, op, cl = L.SPEC["US100"]
    d = L.Data("US100", df, tz, op, cl)
    L.apply_calendar(d)
    S = Dn.Session(d)
    dm = d.subset(B.START, B.END)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)          # numpy "All-NaN slice" on days without a session
        bands = {"noise": S.noise_bands(14, 1.0), "range": S.range_bands(15, 0.0)}
    stop = 0.5 * S.daily_vol(14) * S.O
    out = dict(vts=S.v["ts"], days=d.days, bands=bands, stop=stop, trs={})
    for name, (bk, kw, use_stop) in SETS.items():
        ub, lb = bands[bk]
        out["trs"][name] = Dn.run_dyn(S, ub, lb, days_mask=dm, stop_dist=stop if use_stop else None, **kw)
    return out


def compare_trades(b, t, t_star, kind):
    """What differs among the trades although it was decided at or before the pivot."""
    bad = []
    b = b[b.entry_ts.values <= t_star]; t = t[t.entry_ts.values <= t_star]
    if len(b) != len(t) or not np.array_equal(b.entry_ts.values, t.entry_ts.values) or not np.array_equal(b["dir"].values, t["dir"].values):
        return ["entries: time/direction"], len(b), 0
    if not np.array_equal(b.fill.values, t.fill.values):
        bad.append("entry fill price")
    # an exit is "known" at the pivot when its bar opens at or before the pivot, except a stop hit inside the pivot bar
    kb = (b.exit_ts.values < t_star) | ((b.exit_ts.values == t_star) & (b.reason.values != 1))
    kt = (t.exit_ts.values < t_star) | ((t.exit_ts.values == t_star) & (t.reason.values != 1))
    if kind == "remove":
        kt &= t.reason.values != 5
    if not np.array_equal(b.exit_ts.values[kb], t.exit_ts.values[kb]) or not np.array_equal(b.reason.values[kb], t.reason.values[kb]):
        bad.append("exit time / reason")
    elif not np.array_equal(b.exit.values[kb], t.exit.values[kb]):
        bad.append("exit price")
    if np.any(kt & ~kb):
        bad.append("exit at/before the pivot in the truncated run only")
    return bad, len(b), int(kb.sum())


def main(n_random=70, n_target=30, seed=31337, max_seconds=165.0):
    t00 = time.time()
    rng = np.random.default_rng(seed)
    cols = B.raw_cols()
    base = snap(cols)
    days = base["days"]
    E = B.engine("hist")
    okd = np.flatnonzero(E["S"].ok & (days >= np.datetime64(B.START)) & (days < np.datetime64(B.END)))
    piv = []
    for _ in range(n_random):
        D = int(rng.choice(okd)); M = int(rng.integers(585, 959))            # any minute of the session, not only the marks
        piv.append((B.ny_to_utc(int(days[D].astype("datetime64[D]").astype(np.int64)), M), D, M))
    names = list(SETS)
    for q in range(n_target):                                                # entry / exit bars of trades of every set
        tr = base["trs"][names[q % len(names)]]
        r = tr.iloc[int(rng.integers(len(tr)))]
        piv.append((int(r.entry_ts), int(r.day_idx), int(r.entry_min)) if q % 2 == 0 else (int(r.exit_ts), int(r.day_idx), int(r.exit_min)))
    print("trades of the untouched run per parameter set:", {k: len(v) for k, v in base["trs"].items()},
          "| stop exits in 'stop':", int((base["trs"]["stop"].reason == 1).sum()))
    fails = {k: 0 for k in SETS}; n_ent = {k: 0 for k in SETS}; n_ex = {k: 0 for k in SETS}; why = {}
    band_fail = 0; done = 0; per_kind = {k: 0 for k in KINDS}
    for q, (t_star, D, M) in enumerate(piv):
        if time.time() - t00 > max_seconds:
            print(f"time guard: stopped after {q} of {len(piv)} pivots")
            break
        kind = KINDS[q % 3]
        tcols, _, _ = destroy_future(cols, t_star, kind, rng)
        T = snap(tcols)
        done += 1; per_kind[kind] += 1
        nb = int(np.searchsorted(base["vts"], t_star, side="right"))
        okb = np.array_equal(base["vts"][:nb], T["vts"][:nb])
        for bk in ("noise", "range"):
            for z in (0, 1):
                okb &= np.array_equal(base["bands"][bk][z][:nb], T["bands"][bk][z][:nb], equal_nan=True)
        okb &= np.array_equal(base["stop"][:D + 1], T["stop"][:D + 1], equal_nan=True)
        band_fail += not okb
        for name in SETS:
            bad, ne, nx = compare_trades(base["trs"][name], T["trs"][name], t_star, kind)
            n_ent[name] += ne; n_ex[name] += nx
            if bad:
                fails[name] += 1
                for x in bad:
                    why[(name, x)] = why.get((name, x), 0) + 1
                if sum(fails.values()) <= 5:
                    print(f"   DIFFERENCE {name} pivot {days[D]} {M // 60:02d}:{M % 60:02d} kind={kind}: {bad}")
    print(f"pivots: {done} (by kind {per_kind}); pivots where a band / stop distance known before the pivot differs: {band_fail}")
    print("parameter set    pivots with a difference   entries compared   exits compared")
    for name in SETS:
        print(f"   {name:14s} {fails[name]:10d} {n_ent[name]:25d} {n_ex[name]:16d}")
    if why:
        print("what differed:", why)
    print(f"elapsed {time.time() - t00:.0f} s")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(int(a[0]) if len(a) > 0 else 70, int(a[1]) if len(a) > 1 else 30, int(a[2]) if len(a) > 2 else 31337, float(a[3]) if len(a) > 3 else 165.0)
