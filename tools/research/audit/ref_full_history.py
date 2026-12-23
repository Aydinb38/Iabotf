"""Reference versus library on the WHOLE history (2012 -> today) of every index, for a handful of configurations that
look like the candidates of the research (plain breakout, close confirmation, first-candle direction, retest), each with
realistic exits. Complements ref_compare.py (many configurations on two-year slices).

    python3 tools/research/audit/ref_full_history.py [SYMBOL ...]
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import oprlib as L  # noqa: E402
import ref_compare as RC  # noqa: E402

CONFIGS = [
    dict(mode=0, max_trades=2, tp_R=2.0, be_R=1.0, slip_bps=0.5),
    dict(mode=0, or_len=30, stop_mode=4, stop_k=0.5, max_trades=3, same_dir=1, trail_mode=1, trail_k=1.0, trail_start=1.0, pess=1),
    dict(mode=1, ctf=5, stop_mode=1, stop_k=0.5, tp_R=3.0, part_R=1.0, part_frac=0.5, max_trades=2, same_dir=1, comm_bps=0.3),
    dict(mode=2, or_len=5, stop_mode=2, stop_k=0.1, tp_R=10.0, max_sp=0.2, sp_mult=1.5),
    dict(mode=3, ctf=5, retest_off=0.1, tp_R=2.0, tstop=120, max_trades=2, same_dir=1, pess=1),
    dict(mode=0, or_len=60, last_entry=780, stop_mode=3, stop_k=0.3, tp_R=1.5, sp_add=0.5, min_rng=0.2, max_rng=2.0),
]


def main():
    symbols = sys.argv[1:] or list(RC.BASE)
    RC.check_param_tables()
    nbad = ntr = 0
    for sym in symbols:
        data = L.load(sym)
        for n, cfg in enumerate(CONFIGS):
            params = RC.resolve(sym, cfg)
            t0 = time.time()
            nl, nr, first, ndiff, _, _ = RC.compare(data, None, params)
            ntr += nl
            print("%s %-6s #%d lib %5d ref %5d diff %4d  %5.1fs  %s" % ("OK  " if first is None else "DIFF", sym, n, nl, nr, ndiff,
                                                                    time.time() - t0, cfg), flush=True)
            if first is not None:
                nbad += 1
                RC.explain(data, None, params, first)
        del data
    print("\n%d library trades compared over the whole history, %d configurations with differences" % (ntr, nbad))
    return 1 if nbad else 0


if __name__ == "__main__":
    sys.exit(main())
