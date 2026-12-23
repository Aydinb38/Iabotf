"""Differential test: oprlib.run (numba) versus the pure-Python reference ref_sim.run_ref, trade by trade, on real data.

    python3 tools/research/audit/ref_compare.py                       # full matrix (US100 + GER40, all configurations)
    python3 tools/research/audit/ref_compare.py --symbols US100 --only 12,13 --verbose
    python3 tools/research/audit/ref_compare.py --start 2015-01-01 --end 2016-01-01

Exit code 1 when at least one configuration differs.
"""
import argparse
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import oprlib as L  # noqa: E402
import ref_sim as RS  # noqa: E402

TOL = 1e-9
_DATA = {}


def load(symbol):
    if symbol not in _DATA:
        _DATA[symbol] = L.load(symbol)
    return _DATA[symbol]


def check_param_tables():
    lib = {k: v for k, v in L.PARAMS}
    assert list(lib) == list(RS.DEFAULTS), "parameter names/order differ"
    for k, v in lib.items():
        assert RS.DEFAULTS[k] == v, (k, v, RS.DEFAULTS[k])


# ----------------------------------------------------------------------------------------------------------------------
# configurations: overrides on top of the base of the symbol
# ----------------------------------------------------------------------------------------------------------------------
BASE = {
    "US100": dict(or_start=570, flat_time=955, last_entry=720),
    "US500": dict(or_start=570, flat_time=955, last_entry=720),
    "US30": dict(or_start=570, flat_time=955, last_entry=720),
    "US2000": dict(or_start=570, flat_time=955, last_entry=720),
    "GER40": dict(or_start=540, flat_time=1045, last_entry=720),
    "FRA40": dict(or_start=540, flat_time=1045, last_entry=720),
    "UK100": dict(or_start=480, flat_time=985, last_entry=660),
    "JP225": dict(or_start=540, flat_time=895, last_entry=690),
}

# "SHIFT" entries are added to the symbol's or_start (so that the same list works for every exchange)
CONFIGS = [
    # ---- mode 0 (stop order at the boundary)
    dict(mode=0),
    dict(mode=0, or_len=5),
    dict(mode=0, or_len=30),
    dict(mode=0, or_len=60, last_entry=780),
    dict(mode=0, SHIFT=-30, or_len=30),
    dict(mode=0, SHIFT=30, or_len=15),
    dict(mode=0, SHIFT=-60, or_len=60),
    dict(mode=0, buf_k=0.1),
    dict(mode=0, buf_k=0.25, max_trades=2),
    dict(mode=0, direction=1),
    dict(mode=0, direction=-1),
    dict(mode=0, max_trades=2),
    dict(mode=0, max_trades=3),
    dict(mode=0, max_trades=2, same_dir=1),
    dict(mode=0, max_trades=3, same_dir=1),
    dict(mode=0, max_trades=3, same_dir=1, direction=1),
    dict(mode=0, max_trades=3, same_dir=1, or_len=5, stop_mode=4, stop_k=0.5),
    dict(mode=0, stop_mode=1, stop_k=0.5),
    dict(mode=0, stop_mode=1, stop_k=1.5, tp_R=1.0),
    dict(mode=0, stop_mode=2, stop_k=0.1),
    dict(mode=0, stop_mode=2, stop_k=0.3, tp_R=2.0),
    dict(mode=0, stop_mode=3, stop_k=0.2),
    dict(mode=0, stop_mode=3, stop_k=0.5, tp_R=1.5),
    dict(mode=0, stop_mode=4, stop_k=0.5),
    dict(mode=0, stop_mode=4, stop_k=0.25, tp_R=3.0, max_trades=3, same_dir=1),
    dict(mode=0, stop_mode=4, stop_k=1.0),
    dict(mode=0, tp_R=1.0),
    dict(mode=0, tp_R=2.0),
    dict(mode=0, tp_R=0.5, max_trades=3, same_dir=1),
    dict(mode=0, tp_R=10.0),
    dict(mode=0, be_R=1.0),
    dict(mode=0, be_R=0.5, be_off=0.1),
    dict(mode=0, be_R=1.0, be_off=-0.5, tp_R=3.0),
    dict(mode=0, trail_mode=1),
    dict(mode=0, trail_mode=1, trail_k=0.5, trail_start=0.5),
    dict(mode=0, trail_mode=1, trail_k=2.0, trail_start=0.5),
    dict(mode=0, trail_mode=1, trail_k=1.0, trail_start=0.0),
    dict(mode=0, trail_mode=1, trail_k=0.75, trail_start=1.5, be_R=1.0, tp_R=4.0),
    dict(mode=0, part_R=1.0, part_frac=0.5),
    dict(mode=0, part_R=1.0, part_frac=0.5, tp_R=2.0),
    dict(mode=0, part_R=0.5, part_frac=0.3, tp_R=1.5, be_R=0.5),
    dict(mode=0, part_R=2.0, part_frac=0.5, tp_R=1.0),
    dict(mode=0, part_R=1.0, part_frac=1.0),
    dict(mode=0, part_R=0.75, part_frac=0.25, trail_mode=1, trail_k=1.0, trail_start=1.0, stop_mode=4, stop_k=0.5),
    dict(mode=0, tstop=30),
    dict(mode=0, tstop=60, max_trades=3, same_dir=1),
    dict(mode=0, tstop=5, max_trades=3, same_dir=1, stop_mode=1, stop_k=0.25),
    dict(mode=0, slip_bps=1.0),
    dict(mode=0, slip_bps=2.0, stop_mode=4, stop_k=0.5, tp_R=2.0, max_trades=2),
    dict(mode=0, sp_mult=2.0),
    dict(mode=0, sp_mult=0.0, sp_add=1.5),
    dict(mode=0, sp_mult=3.0, sp_add=0.5, stop_mode=1, stop_k=0.3, tp_R=1.0, max_trades=3, same_dir=1),
    dict(mode=0, comm_bps=0.5),
    dict(mode=0, comm_bps=1.0, slip_bps=0.5, tp_R=2.0),
    dict(mode=0, max_sp=0.05),
    dict(mode=0, max_sp=0.02, stop_mode=4, stop_k=0.25, max_trades=3, same_dir=1),
    dict(mode=0, max_sp=0.1, sp_mult=3.0, stop_mode=1, stop_k=0.2),
    dict(mode=0, min_rng=0.3),
    dict(mode=0, max_rng=0.5),
    dict(mode=0, min_rng=0.2, max_rng=0.8, or_len=30),
    dict(mode=0, pess=1),
    dict(mode=0, pess=1, tp_R=1.0),
    dict(mode=0, pess=1, max_trades=3, same_dir=1, stop_mode=4, stop_k=0.5, tp_R=1.0),
    dict(mode=0, pess=1, trail_mode=1, trail_k=0.5, trail_start=0.5, be_R=0.5, part_R=1.0),
    dict(mode=0, pess=1, direction=-1, stop_mode=1, stop_k=0.5, tp_R=2.0, max_trades=2, same_dir=1),
    dict(mode=0, last_entry=630),
    dict(mode=0, last_entry=900, max_trades=3, same_dir=1),
    dict(mode=0, FLAT=-235),
    dict(mode=0, FLAT=-120, last_entry=800, max_trades=3, same_dir=1, tp_R=1.0),
    dict(mode=0, min_or_bars=1.0),
    dict(mode=0, min_or_bars=0.5),
    dict(mode=0, min_or_bars=0.0, or_len=5),
    # ---- mode 1 (close of a ctf bar beyond the boundary, market at the next open)
    dict(mode=1, ctf=5),
    dict(mode=1, ctf=1),
    dict(mode=1, ctf=15),
    dict(mode=1, ctf=5, or_len=5),
    dict(mode=1, ctf=15, or_len=30),
    dict(mode=1, ctf=5, or_len=60, last_entry=780),
    dict(mode=1, ctf=5, buf_k=0.1, max_trades=2),
    dict(mode=1, ctf=5, direction=1),
    dict(mode=1, ctf=5, direction=-1, max_trades=2, same_dir=1),
    dict(mode=1, ctf=1, max_trades=3, same_dir=1),
    dict(mode=1, ctf=5, max_trades=3, same_dir=0),
    dict(mode=1, ctf=5, stop_mode=1, stop_k=0.5, tp_R=2.0),
    dict(mode=1, ctf=5, stop_mode=2, stop_k=0.2, tp_R=1.0, max_trades=3, same_dir=1),
    dict(mode=1, ctf=15, stop_mode=3, stop_k=0.3, be_R=1.0),
    dict(mode=1, ctf=5, stop_mode=4, stop_k=0.5, tp_R=2.0, part_R=1.0),
    dict(mode=1, ctf=1, stop_mode=4, stop_k=0.5, max_trades=3, same_dir=1, tp_R=1.0, slip_bps=1.0),
    dict(mode=1, ctf=5, trail_mode=1, trail_k=1.0, trail_start=1.0),
    dict(mode=1, ctf=5, tstop=45, max_trades=3, same_dir=1),
    dict(mode=1, ctf=5, pess=1, tp_R=1.0),
    dict(mode=1, ctf=5, pess=1, max_trades=3, same_dir=1, stop_mode=1, stop_k=0.3, tp_R=1.0),
    dict(mode=1, ctf=5, sp_mult=2.0, sp_add=0.3, comm_bps=0.5, max_sp=0.1),
    dict(mode=1, ctf=7, SHIFT=30),
    dict(mode=1, ctf=5, last_entry=900, FLAT=-60, max_trades=3, same_dir=1, tp_R=1.5),
    # ---- mode 2 (direction of the opening-range candle)
    dict(mode=2),
    dict(mode=2, or_len=5),
    dict(mode=2, or_len=5, stop_mode=2, stop_k=0.1, tp_R=10.0),
    dict(mode=2, or_len=30, fc_body=0.3),
    dict(mode=2, fc_body=0.5, direction=1),
    dict(mode=2, fc_body=0.2, direction=-1, tp_R=1.0),
    dict(mode=2, stop_mode=1, stop_k=0.5, tp_R=2.0, be_R=1.0),
    dict(mode=2, stop_mode=3, stop_k=0.25, trail_mode=1, trail_k=1.0, trail_start=1.0),
    dict(mode=2, stop_mode=4, stop_k=0.5),
    dict(mode=2, stop_mode=4, stop_k=0.25, tp_R=2.0),
    dict(mode=2, pess=1, tp_R=1.0, slip_bps=1.0),
    dict(mode=2, or_len=5, pess=1, stop_mode=1, stop_k=1.0, tp_R=1.0, part_R=0.5, max_sp=0.2),
    dict(mode=2, or_len=60, SHIFT=-60, tstop=90),
    # ---- mode 3 (close beyond the boundary, then limit on the retest)
    dict(mode=3, ctf=5),
    dict(mode=3, ctf=1),
    dict(mode=3, ctf=15, or_len=30),
    dict(mode=3, ctf=5, retest_off=0.1),
    dict(mode=3, ctf=5, retest_off=-0.1),
    dict(mode=3, ctf=5, retest_off=0.25, stop_mode=1, stop_k=0.5, tp_R=2.0),
    dict(mode=3, ctf=5, max_trades=2),
    dict(mode=3, ctf=5, max_trades=3, same_dir=1),
    dict(mode=3, ctf=1, max_trades=3, same_dir=1, stop_mode=4, stop_k=0.5, tp_R=1.0),
    dict(mode=3, ctf=5, direction=1, tp_R=1.5),
    dict(mode=3, ctf=5, direction=-1, be_R=1.0, be_off=0.1),
    dict(mode=3, ctf=5, buf_k=0.1, retest_off=0.1, max_trades=2, same_dir=1),
    dict(mode=3, ctf=5, stop_mode=2, stop_k=0.15, trail_mode=1, trail_k=1.0, trail_start=1.0),
    dict(mode=3, ctf=5, stop_mode=3, stop_k=0.2, part_R=1.0, part_frac=0.5, tp_R=3.0),
    dict(mode=3, ctf=5, stop_mode=4, stop_k=0.5, max_sp=0.05, max_trades=3, same_dir=1),
    dict(mode=3, ctf=5, retest_off=-0.3, stop_mode=4, stop_k=0.2),
    dict(mode=3, ctf=5, pess=1, tp_R=1.0, max_trades=2, same_dir=1),
    dict(mode=3, ctf=5, slip_bps=2.0, comm_bps=1.0, sp_mult=2.0, tp_R=1.0),
    dict(mode=3, ctf=5, tstop=30, max_trades=3, same_dir=1, last_entry=900),
    dict(mode=3, ctf=15, or_len=60, last_entry=840, retest_off=0.5, tp_R=1.0, max_trades=3, same_dir=1),
]


def resolve(symbol, cfg):
    p = dict(BASE[symbol])
    c = dict(cfg)
    shift = c.pop("SHIFT", 0)
    dflat = c.pop("FLAT", 0)
    p.update(c)
    p["or_start"] = BASE[symbol]["or_start"] + shift
    if "last_entry" not in cfg:
        p["last_entry"] = max(BASE[symbol]["last_entry"], p["or_start"] + p.get("or_len", 15) + 60)
    p["flat_time"] = p["flat_time"] + dflat
    return p


# ----------------------------------------------------------------------------------------------------------------------
# comparison
# ----------------------------------------------------------------------------------------------------------------------
def lib_trades(data, mask, params):
    tr = L.run(data, days_mask=mask, **params)
    out = []
    for r in tr.itertuples(index=False):
        out.append(dict(day_idx=int(r.day_idx), dir=int(r.dir), entry_min=int(r.entry_min), exit_min=int(r.exit_min),
                        entry_ts=int(r.entry_ts), exit_ts=int(r.exit_ts), fill=float(r.fill), D=float(r.D), R=float(r.R),
                        reason=int(r.reason), mfe=float(r.mfe), mae=float(r.mae), rng=float(r.rng), spr=float(r.spr)))
    return out


EXACT = ("day_idx", "dir", "entry_ts", "exit_ts", "entry_min", "exit_min", "reason")
CLOSE = ("fill", "D", "R")


def diff_trade(a, b):
    """Names of the fields that differ between a library trade and a reference trade.
    mfe / mae: the library reports them in R (mae as a positive number); rng = range of the day, spr = spread paid at
    the entry."""
    bad = [k for k in EXACT if a[k] != b[k]]
    bad += [k for k in CLOSE if not abs(a[k] - b[k]) <= TOL]
    if not bad:
        soft = dict(mfe=b["mfe"] / b["D"], mae=-b["mae"] / b["D"], rng=b["rng"], spr=b["spr"])
        bad += [k + "(soft)" for k, v in soft.items() if not abs(a[k] - v) <= TOL]
    return bad


def compare(data, mask, params, opts=None):
    """Returns (n_lib, n_ref, first_diff) ; first_diff = None or dict(index, fields, lib, ref)."""
    a = lib_trades(data, mask, params)
    b = RS.run_ref(data, days_mask=mask, opts=opts, **params)
    first = None
    ndiff = 0
    for i in range(max(len(a), len(b))):
        if i >= len(a) or i >= len(b):
            ndiff += 1
            if first is None:
                first = dict(index=i, fields=["missing in " + ("lib" if i >= len(a) else "ref")],
                             lib=a[i] if i < len(a) else None, ref=b[i] if i < len(b) else None)
            continue
        bad = diff_trade(a[i], b[i])
        if bad:
            ndiff += 1
            if first is None:
                first = dict(index=i, fields=bad, lib=a[i], ref=b[i])
    return len(a), len(b), first, ndiff, a, b


def fmt_trade(t):
    if t is None:
        return "None"
    return ("dir %+d in %d out %d fill %.6f D %.6f R %+.9f reason %d" %
            (t["dir"], t["entry_min"], t["exit_min"], t["fill"], t["D"], t["R"], t["reason"]))


def dump_bars(data, d, lo, hi, params=None):
    a, b = int(data.i0[d]), int(data.i1[d])
    print("      min        o          h          l          c        so     sh     sl     sc")
    for i in range(a, b):
        m = int(data.mod[i])
        if lo <= m < hi:
            print("     %4d %10.3f %10.3f %10.3f %10.3f  %6.3f %6.3f %6.3f %6.3f" %
                  (m, data.o[i], data.h[i], data.l[i], data.c[i], data.so[i], data.sh[i], data.sl[i], data.sc[i]))


def explain(data, mask, params, first, opts=None, ctx=3):
    """Prints the day of the first differing trade: opening range, the reference's event log, the bars around."""
    t = first["lib"] or first["ref"]
    r = first["ref"] or first["lib"]
    d = min(t["day_idx"], r["day_idx"])
    print("   first difference at trade #%d on %s (day_idx %d), fields %s" % (first["index"], data.days[d], d, first["fields"]))
    print("     lib: " + fmt_trade(first["lib"]) + ("  day %s" % data.days[first["lib"]["day_idx"]] if first["lib"] else ""))
    print("     ref: " + fmt_trade(first["ref"]) + ("  day %s" % data.days[first["ref"]["day_idx"]] if first["ref"] else ""))
    p = RS.norm_params(params)
    o = dict(RS.OPTS)
    o.update(opts or {})
    bars = RS.day_bars(data, d, p["or_start"], p["flat_time"] + 30)
    sim = RS.DaySim(p, o, d, bars, float(data.atr[d]), int(data.flatcap[d]))
    sim.run()
    if hasattr(sim, "EL"):
        print("     OR: orh %.3f orl %.3f oro %.3f orc %.3f rng %.3f EL %.6f ES %.6f atr %.3f flatcap %d" %
              (sim.orh, sim.orl, sim.oro, sim.orc, sim.rng, sim.EL, sim.ES, data.atr[d], data.flatcap[d]))
    print("     ref events:", sim.log)
    mins = set()
    for x in (first["lib"], first["ref"]):
        if x is not None and x["day_idx"] == d:
            mins.update([x["entry_min"], x["exit_min"]])
    for m in sorted(mins):
        print("     bars around minute %d:" % m)
        dump_bars(data, d, m - ctx, m + ctx + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", default="US100,GER40")
    ap.add_argument("--start", default="2019-01-01")
    ap.add_argument("--end", default="2021-01-01")
    ap.add_argument("--only", default="")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--opts", default="", help="k=v,k=v interpretation switches of ref_sim.OPTS (v: 0/1)")
    args = ap.parse_args()
    check_param_tables()
    opts = {kv.split("=")[0]: bool(int(kv.split("=")[1])) for kv in args.opts.split(",") if kv}
    only = [int(x) for x in args.only.split(",") if x]
    nbad = ntot = 0
    for sym in args.symbols.split(","):
        data = load(sym)
        mask = data.subset(args.start, args.end)
        for n, cfg in enumerate(CONFIGS):
            if only and n not in only:
                continue
            params = resolve(sym, cfg)
            t0 = time.time()
            nl, nr, first, ndiff, _, _ = compare(data, mask, params, opts)
            ntot += 1
            status = "OK  " if first is None else "DIFF"
            print("%s %-6s #%03d lib %4d ref %4d diff %4d  %5.1fs  %s" % (status, sym, n, nl, nr, ndiff, time.time() - t0, cfg), flush=True)
            if first is not None:
                nbad += 1
                if args.verbose:
                    explain(data, mask, params, first, opts)
    print("\n%d configurations compared, %d with differences" % (ntot, nbad))
    return 1 if nbad else 0


if __name__ == "__main__":
    sys.exit(main())
