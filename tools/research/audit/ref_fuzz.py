"""Differential fuzzing of oprlib.run against ref_sim.run_ref on synthetic days built to hit the corner cases that real
data rarely shows: prices on a coarse grid (exact ties with the range boundaries, stops and targets, |H-O| == |O-L|),
gaps, zero-movement legs, spreads that change between the open / high / low / close of a bar, missing minutes, late or
truncated days, early closes, and random combinations of every parameter.

    python3 tools/research/audit/ref_fuzz.py --cases 3000 --seed 1
    python3 tools/research/audit/ref_fuzz.py --cases 3000 --seed 1 --mode3-direction     # includes the known bug

Exit code 1 when a difference is found.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import oprlib as L  # noqa: E402
import ref_compare as RC  # noqa: E402

NY = "America/New_York"
DAYS = [d for d in pd.bdate_range("2024-01-08", "2024-03-29")]


def make_data(rng):
    """A handful of synthetic days around 100 with an opening range starting at 09:30."""
    n_days = int(rng.integers(2, 7))
    start = int(rng.integers(0, len(DAYS) - n_days))
    grid = float(rng.choice([0.5, 0.5, 1.0, 0.25]))
    rows = []
    px = 100.0
    for day in DAYS[start:start + n_days]:
        vol = int(rng.choice([1, 2, 3, 6]))                       # size of the moves, in grid steps
        p_miss = float(rng.choice([0.0, 0.0, 0.03, 0.25]))
        m0 = int(rng.choice([560, 565, 570, 570, 571, 572, 575]))  # first minute with data
        m1 = int(rng.choice([760, 760, 760, 700, 640, 600]))       # data stops here
        sp_kind = int(rng.integers(0, 3))
        day_sp = float(rng.choice([0.0, 0.5, 1.0, 2.0]))
        px = 100.0 + grid * int(rng.integers(-10, 11))
        for m in range(m0, m1):
            gap = grid * int(rng.integers(-3 * vol, 3 * vol + 1)) if rng.random() < 0.05 else 0.0
            o = px + gap
            c = o + grid * int(rng.integers(-vol, vol + 1))
            h = max(o, c) + grid * int(rng.integers(0, vol + 1)) * int(rng.random() < 0.7)
            lo = min(o, c) - grid * int(rng.integers(0, vol + 1)) * int(rng.random() < 0.7)
            px = c
            if rng.random() < p_miss:
                continue
            if sp_kind == 0:
                s = [day_sp] * 4
            elif sp_kind == 1:
                s = [float(x) for x in rng.choice([0.0, 0.5, 1.0, 1.5, 3.0], size=4)]
            else:
                s = [day_sp + (2.5 if rng.random() < 0.1 else 0.0) for _ in range(4)]
            t = day.tz_localize(NY) + pd.Timedelta(minutes=m)
            rows.append((int(t.tz_convert("UTC").timestamp()), o, h, lo, c, s[0], s[1], s[2], s[3], 1.0))
    df = pd.DataFrame(rows, columns=["ts", "o", "h", "l", "c", "so", "sh", "sl", "sc", "vol"])
    d = L.Data("FUZZ", df, NY, 570, 960)
    L.apply_calendar(d)
    for k in range(len(d.days)):                                   # random early closes / closed days
        r = rng.random()
        if d.flatcap[k] > 0 and r < 0.08:
            d.flatcap[k] = int(rng.choice([600, 640, 575, 590]))
        elif d.flatcap[k] > 0 and r < 0.10:
            d.flatcap[k] = -1
    return d


def make_params(rng, mode3_direction):
    c = lambda *xs: xs[int(rng.integers(0, len(xs)))]             # noqa: E731
    p = dict(or_start=570, or_len=c(3, 5, 5, 10, 15), mode=c(0, 0, 1, 2, 3, 3), ctf=c(1, 2, 3, 5, 5, 7, 15),
             buf_k=c(0.0, 0.0, 0.0, 0.1, 0.25, -0.1), direction=c(0, 0, 0, 1, -1),
             stop_mode=c(0, 0, 1, 2, 3, 4), tp_R=c(0.0, 0.0, 0.5, 1.0, 2.0, 3.0), max_trades=c(1, 1, 2, 3, 5),
             same_dir=c(0, 1), be_R=c(0.0, 0.0, 0.5, 1.0), be_off=c(0.0, 0.1, -0.5, 0.5),
             trail_mode=c(0, 0, 1), trail_k=c(0.5, 1.0, 2.0), trail_start=c(0.0, 0.5, 1.0, 2.0),
             part_R=c(0.0, 0.0, 0.5, 1.0, 2.0), part_frac=c(0.25, 0.5, 1.0), slip_bps=c(0.0, 0.0, 10.0, 50.0),
             min_rng=c(0.0, 0.0, 0.0, 3.0), max_rng=c(1e9, 1e9, 1e9, 12.0), max_sp=c(1e9, 1e9, 0.05, 0.1, 0.3),
             fc_body=c(0.0, 0.2, 0.5), retest_off=c(0.0, 0.0, 0.1, -0.1, 0.3, -0.3), sp_mult=c(1.0, 1.0, 0.0, 2.0),
             comm_bps=c(0.0, 0.0, 5.0), pess=c(0, 1), tstop=c(0, 0, 1, 5, 20), min_or_bars=c(0.6, 0.6, 0.0, 0.5, 1.0),
             sp_add=c(0.0, 0.0, 0.25))
    sm = p["stop_mode"]
    p["stop_k"] = (c(0.25, 0.5, 1.0, 1.5) if sm == 1 else c(0.05, 0.2, 0.5, 1.0) if sm == 2 else c(0.5, 1.0, 2.0, 5.0) if sm == 3
                   else c(0.0, 0.25, 0.5, 1.0, -0.2) if sm == 4 else 1.0)
    or_end = p["or_start"] + p["or_len"]
    p["flat_time"] = int(or_end + rng.integers(1, 150))
    p["last_entry"] = int(rng.integers(or_end - 2, p["flat_time"] + 10))
    if p["mode"] == 3 and not mode3_direction:
        p["direction"] = 0                                         # mode 3 ignores `direction` in oprlib (reported bug)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", type=int, default=2000)
    ap.add_argument("--per-data", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--mode3-direction", action="store_true")
    ap.add_argument("--show", type=int, default=3, help="number of differences explained in detail")
    ap.add_argument("--opts", default="")
    ap.add_argument("--coverage", action="store_true", help="print how often each rule of the SPEC fired")
    args = ap.parse_args()
    RC.check_param_tables()
    opts = {kv.split("=")[0]: bool(int(kv.split("=")[1])) for kv in args.opts.split(",") if kv}
    nbad = ntrades = ncases = 0
    reasons = {}
    by_mode = {}
    for case in range(args.cases):
        rng = np.random.default_rng([args.seed, case])
        data = make_data(rng)
        for k in range(args.per_data):
            p = make_params(rng, args.mode3_direction)
            nl, nr, first, ndiff, a, b = RC.compare(data, None, p, opts)
            ncases += 1
            ntrades += nl
            for t in a:
                reasons[t["reason"]] = reasons.get(t["reason"], 0) + 1
            by_mode[p["mode"]] = by_mode.get(p["mode"], 0) + nl
            if first is not None:
                nbad += 1
                if nbad <= args.show:
                    print("DIFF seed %d case %d.%d  lib %d ref %d trades, params %s" % (args.seed, case, k, nl, nr, p))
                    RC.explain(data, None, p, first, opts, ctx=4)
    print("%d simulations, %d library trades (by reason %s, by mode %s), %d simulations with differences" %
          (ncases, ntrades, dict(sorted(reasons.items())), dict(sorted(by_mode.items())), nbad))
    if args.coverage:
        import ref_sim as RS
        print("rules exercised by the reference (count):")
        for k, v in sorted(RS.COV.items()):
            print("   %-62s %8d" % (k, v))
    return 1 if nbad else 0


if __name__ == "__main__":
    sys.exit(main())
