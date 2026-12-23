"""Helpers shared by the bias_* audit files (look-ahead / accounting audit of tools/research/oprlib.py).

Nothing here re-implements the simulator: the helpers only build tiny synthetic days with the mk() helper of
tools/research/test_oprlib.py and run oprlib on them.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
if RESEARCH not in sys.path:
    sys.path.insert(0, RESEARCH)

import oprlib as L  # noqa: E402
from test_oprlib import mk, flat, one  # noqa: E402,F401

COLS = ["dir", "entry_min", "exit_min", "fill", "D", "R", "reason"]
GRID = 64.0          # prices are multiples of 1/64: every sum / difference below is exact in binary floating point


def q(x):
    return round(float(x) * GRID) / GRID


def rand_bars(rng, m0=570, n_or=15, n_sess=120, vol=0.5, gap=0.08, missing=0.0, start=100.0, keep=()):
    """Random M1 bars (minute, o, h, l, c) on the 1/64 grid: n_or range bars from m0, then n_sess session bars.
    Bars never tie on |h-o| == |o-l| (the intrabar order would be decided by the tie rule, which is not mirror symmetric).
    keep: minutes that are never dropped by `missing`."""
    bars, p = [], q(start)
    for m in range(m0, m0 + n_or + n_sess):
        o = q(p + rng.normal(0.0, gap))
        while True:
            c = q(o + rng.normal(0.0, vol))
            h = max(o, c) + q(abs(rng.normal(0.0, vol * 0.6)))
            l = min(o, c) - q(abs(rng.normal(0.0, vol * 0.6)))
            if abs(h - o) != abs(o - l) and h > l:
                break
        p = c
        if m >= m0 + n_or and m not in keep and rng.random() < missing:
            continue
        bars.append((m, o, h, l, c))
    return bars


def build(bars, spread=1.0, spreads=None, date="2024-01-10", extra_days=()):
    """Data object from bars; spreads: optional dict minute -> (so, sh, sl, sc) overriding the constant spread
    (single-day data only)."""
    d = mk(bars, spread=spread, date=date, extra_days=extra_days)
    if spreads is not None:
        for k, col in enumerate(("so", "sh", "sl", "sc")):
            arr = np.array(getattr(d, col), dtype=np.float64)      # the arrays built from a DataFrame are read-only
            for i, m in enumerate(d.mod):
                if int(m) in spreads:
                    arr[i] = spreads[int(m)][k]
            setattr(d, col, arr)
        d._views = {}
    return d


def rand_spreads(rng, bars, lo=0.0, hi=0.5):
    return {b[0]: tuple(q(rng.uniform(lo, hi)) for _ in range(4)) for b in bars}


def trades(d, **kw):
    return L.run(d, **kw)[COLS].reset_index(drop=True)


def same(a, b, n=None, cols=COLS, tol=0.0):
    """True when the first n trades of a and b are identical."""
    if n is None:
        if len(a) != len(b):
            return False
        n = len(a)
    if len(a) < n or len(b) < n:
        return False
    x = a[cols].iloc[:n].to_numpy(dtype=float); y = b[cols].iloc[:n].to_numpy(dtype=float)
    return bool(np.all(np.abs(x - y) <= tol))


def rand_params(rng, modes=(0, 1, 2, 3), stop_modes=(0, 1, 4), pess=(0, 1), exact=False):
    """A random but sensible parameter set. exact=True keeps every derived level on the binary grid (dyadic factors,
    no % / bps parameter), which the mirror test needs."""
    p = dict(mode=int(rng.choice(modes)), ctf=int(rng.choice([1, 3, 5])), stop_mode=int(rng.choice(stop_modes)),
             stop_k=float(rng.choice([0.25, 0.5, 1.0, 2.0])), tp_R=float(rng.choice([0.0, 0.0, 0.5, 1.0, 2.0])),
             max_trades=int(rng.choice([1, 1, 2, 3])), same_dir=int(rng.choice([0, 1])), buf_k=float(rng.choice([0.0, 0.0, 0.125, 0.25])),
             last_entry=int(rng.choice([620, 660, 720])), flat_time=int(rng.choice([650, 690, 700])),
             tstop=int(rng.choice([0, 0, 7, 25])), pess=int(rng.choice(pess)), retest_off=float(rng.choice([0.0, 0.125, -0.125])),
             fc_body=float(rng.choice([0.0, 0.25])))
    if rng.random() < 0.4:
        p.update(be_R=float(rng.choice([0.5, 1.0])), be_off=float(rng.choice([0.0, 0.125])))
    if rng.random() < 0.4:
        p.update(trail_mode=1, trail_k=float(rng.choice([0.5, 1.0])), trail_start=float(rng.choice([0.5, 1.0])))
    if rng.random() < 0.4:
        p.update(part_R=float(rng.choice([0.5, 1.0])), part_frac=float(rng.choice([0.25, 0.5])))
    if not exact:
        if rng.random() < 0.5:
            p.update(slip_bps=float(rng.choice([1.0, 5.0])), comm_bps=float(rng.choice([0.0, 0.5])))
        if rng.random() < 0.3:
            p.update(sp_mult=float(rng.choice([0.5, 2.0])), sp_add=float(rng.choice([0.0, 0.125])))
        if rng.random() < 0.3:
            p.update(max_sp=float(rng.choice([0.05, 0.2])))
    return p
