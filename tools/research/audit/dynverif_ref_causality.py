#!/usr/bin/env python3
"""
dynverif_ref_causality.py -- direct look-ahead test of the audited engine (frozen copy of oprdyn.py).

The auditor's "no look-ahead" verdict (F11) rests on an argument (the reference is causal by construction and
reproduces the engine).  This script tests it directly: everything AFTER a cut is replaced by different prices and
spreads, the engine is re-run from scratch (Session, bands, simulation, sizing) and every decision taken up to the
cut must be unchanged.

  cut = the open of one minute bar g (day D, minute M).  Kept: all bars before g, and the open and the spread at the
  open of bar g (the only things a causal engine may use for a fill at M).  Changed: high / low / close and the other
  spreads of bar g, and every later bar of the file (prices x 0.97 or x 1.03 then a random walk, spreads x 3).

  checked on each cut:   entries with entry time <= cut   (date, direction, minute, price)
                         complete trades with exit time <= cut
                         bands UB / LB of every bar up to and including g
                         exposure of every session up to and including day D; daily returns of the days before D

  positive controls (the harness must FAIL on them): the same comparison with a deliberately leaky input
     leak_pc     previous close replaced by TODAY's close when the bands are built
     leak_close  the engine is given c[i + 1] in place of c[i] (a decision at M then reads the close of bar M)
     leak_sigma  sigma computed WITHOUT the one-session shift and with a window centred on today (uses later sessions)

Run from the repository root:  python3 tools/research/audit/dynverif_ref_causality.py [n_cuts]
(DYNVERIF_ENGINE=live in the environment runs the same test on the oprdyn.py / oprlib.py that are on disk.)
Reads data/idx_dv only.
"""
from __future__ import annotations

import copy
import hashlib
import os
import sys
import time

import numpy as np
import pandas as pd

if os.environ.get("DYNVERIF_ENGINE") == "live":          # the files on disk now (read only), instead of the audited copies
    _R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    sys.path.insert(0, os.path.join(_R, "tools", "research"))
    import oprlib as L
    import oprdyn as Dn
    IDX_DV = os.path.join(_R, "data", "idx_dv")
    WHICH = "LIVE files: " + ", ".join(n + " md5 " + hashlib.md5(open(os.path.join(_R, "tools", "research", n), "rb").read()).hexdigest() for n in ("oprdyn.py", "oprlib.py"))
else:
    from dynverif_ref_frozen import L, Dn, IDX_DV
    WHICH = "frozen audited copy"
assert IDX_DV.endswith(os.path.join("data", "idx_dv"))

KW = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
FIELDS = ("o", "h", "l", "c", "so", "sh", "sl", "sc")
T0 = time.time()


def variant(d, arrays):
    out = copy.copy(d)
    out._views = {}
    for k in FIELDS:
        setattr(out, k, np.ascontiguousarray(arrays[k]))
    return out


def run(d, leak=None):
    """(trades, ub, lb, exposure per day, daily returns) of the engine on data d; leak = positive control"""
    dd = d
    if leak == "leak_close":
        c2 = np.r_[d.c[1:], d.c[-1]]
        dd = variant(d, dict(o=d.o, h=d.h, l=d.l, c=c2, so=d.so, sh=d.sh, sl=d.sl, sc=d.sc))
    S = Dn.Session(dd)
    if leak == "leak_pc":
        S.prev_close = S.close.copy()
    if leak == "leak_sigma":
        idx = np.flatnonzero(S.ok)
        mv = pd.DataFrame(np.abs(S.C[idx] / S.O[idx, None] - 1.0))
        s = mv.rolling(14, min_periods=10, center=True).mean().to_numpy(copy=True)
        sg = np.full(S.C.shape, np.nan)
        sg[idx] = s
        hi = np.fmax(S.O, S.prev_close)
        lo = np.fmin(S.O, S.prev_close)
        UB = hi[:, None] * (1.0 + sg)
        LB = lo[:, None] * (1.0 - sg)
        ub, lb = UB[S.day_of, S.k], LB[S.day_of, S.k]
    else:
        ub, lb = S.noise_bands(14, 1.0)
    dm = dd.subset("2013-01-01", "2024-01-01")
    tr = Dn.run_dyn(S, ub, lb, days_mask=dm, **KW)
    lev = np.nan_to_num(np.minimum(4.0, 0.02 / S.daily_vol(14)), nan=0.0)
    dr = Dn.daily_returns(tr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0)
    return dict(tr=tr, ub=ub, lb=lb, lev=lev, dr=dr, S=S)


def perturb(d, g, sign, seed):
    """arrays in which everything after the open of bar g is different"""
    rng = np.random.default_rng(seed)
    n = len(d.ts)
    f = np.ones(n)
    tail = n - g - 1
    jump = 1.0 + 0.03 * sign
    if tail > 0:
        f[g + 1:] = jump * np.exp(np.cumsum(rng.normal(0.0, 0.0006, tail)))
    a = {k: getattr(d, k).copy() for k in FIELDS}
    for k in ("o", "h", "l", "c"):
        a[k][g + 1:] = a[k][g + 1:] * f[g + 1:]
    for k in ("so", "sh", "sl", "sc"):
        a[k][g + 1:] = a[k][g + 1:] * 3.0
    # bar g: open and spread at the open kept, the rest moved
    c_new = d.o[g] * jump
    a["c"][g] = c_new
    a["h"][g] = max(d.o[g], c_new)
    a["l"][g] = min(d.o[g], c_new)
    for k in ("sh", "sl", "sc"):
        a[k][g] = a[k][g] * 3.0
    return a


def check(base, pert, d, g):
    """list of the violations of causality found for the cut at bar g"""
    bad = []
    T = int(d.ts[g])
    tb, tp = base["tr"], pert["tr"]
    eb = tb[tb["entry_ts"] <= T][["entry_ts", "dir", "fill"]].reset_index(drop=True)
    ep = tp[tp["entry_ts"] <= T][["entry_ts", "dir", "fill"]].reset_index(drop=True)
    if not (len(eb) == len(ep) and (eb["entry_ts"].values == ep["entry_ts"].values).all()
            and (eb["dir"].values == ep["dir"].values).all() and (eb["fill"].values == ep["fill"].values).all()):
        bad.append("entries")
    xb = tb[tb["exit_ts"] <= T][["entry_ts", "exit_ts", "dir", "fill", "exit", "reason"]].reset_index(drop=True)
    xp = tp[tp["exit_ts"] <= T][["entry_ts", "exit_ts", "dir", "fill", "exit", "reason"]].reset_index(drop=True)
    if not (len(xb) == len(xp) and all((xb[c].values == xp[c].values).all() for c in xb.columns)):
        bad.append("exits")
    # bands of the session bars up to and including g
    S = base["S"]
    vts = S.v["ts"]
    nv = int(np.searchsorted(vts, T, side="right"))
    if not (np.array_equal(base["ub"][:nv], pert["ub"][:nv], equal_nan=True)
            and np.array_equal(base["lb"][:nv], pert["lb"][:nv], equal_nan=True)):
        bad.append("bands")
    day = int(np.searchsorted(d.i0, g, side="right") - 1)
    if not np.array_equal(base["lev"][:day + 1], pert["lev"][:day + 1]):
        bad.append("exposure")
    cutday = pd.Timestamp(d.days[day])
    a = base["dr"][base["dr"].index < cutday]
    b = pert["dr"][pert["dr"].index < cutday]
    if not (len(a) == len(b) and np.array_equal(a.values, b.values)):
        bad.append("daily returns")
    return bad


def main():
    n_cuts = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    d = L.load("US100", idx_dir=IDX_DV)
    base = run(d)
    tr = base["tr"]
    print(f"engine ({WHICH}), recorded spreads: {len(tr)} trades, sum {tr['ret'].sum():+.5f}")
    ts_index = {int(t): i for i, t in enumerate(d.ts)}
    rng = np.random.default_rng(20261223)
    cuts = []
    # cuts at the open of an entry bar (the fill may only use the open and its spread)
    for j in rng.choice(len(tr), size=n_cuts // 2, replace=False):
        r = tr.iloc[int(j)]
        cuts.append(("entry bar", ts_index[int(r["entry_ts"])], -int(r["dir"])))
    # cuts at the open of an exit bar decided by the rule
    rule = tr[tr["reason"] == 4]
    for j in rng.choice(len(rule), size=n_cuts // 4, replace=False):
        r = rule.iloc[int(j)]
        cuts.append(("rule-exit bar", ts_index[int(r["exit_ts"])], int(r["dir"])))
    # cuts at any session minute of 2013-2023
    ses = np.flatnonzero((d.mod >= 570) & (d.mod < 960) & (d.bar_day >= np.datetime64("2013-01-01")))
    for j in rng.choice(len(ses), size=n_cuts - len(cuts), replace=False):
        cuts.append(("random bar", int(ses[int(j)]), 1 if rng.random() < 0.5 else -1))

    controls = {"leak_pc": run(d, "leak_pc"), "leak_close": run(d, "leak_close"), "leak_sigma": run(d, "leak_sigma")}
    for k, v in controls.items():
        print(f"positive control {k}: {len(v['tr'])} trades, sum {v['tr']['ret'].sum():+.5f} (a leaky engine, for the harness only)")
    n_fail = 0
    ctl_fail = {k: 0 for k in controls}
    changed_after = 0
    for n, (kind, g, sign) in enumerate(cuts):
        arr = perturb(d, g, sign, 1000 + n)
        dp = variant(d, arr)
        pert = run(dp)
        bad = check(base, pert, d, g)
        n_fail += int(bool(bad))
        # the perturbation must really change the future (otherwise the test proves nothing)
        T = int(d.ts[g])
        later_b = base["tr"][base["tr"]["exit_ts"] > T]
        later_p = pert["tr"][pert["tr"]["exit_ts"] > T]
        differs = not (len(later_b) == len(later_p) and np.array_equal(later_b["exit"].values, later_p["exit"].values))
        changed_after += int(differs)
        line = (f"cut {n:2d} {kind:<13s} {pd.Timestamp(T, unit='s')} UTC (NY minute {int(d.mod[g])}): "
                f"violations {bad if bad else 'none'}; trades after the cut changed: {differs}")
        if n < 9:                           # the controls cost three more runs each: first 9 cuts only
            cl = []
            for k in controls:
                cp = run(dp, k)
                cb = check(controls[k], cp, d, g)
                ctl_fail[k] += int(bool(cb))
                cl.append(f"{k} -> {cb if cb else 'not detected'}")
            line += " | controls: " + "; ".join(cl)
        print(line, flush=True)
    print(f"\n{len(cuts)} cuts: engine violations on {n_fail} cuts; the perturbation changed later trades on {changed_after} cuts")
    print(f"positive controls detected (out of the first {min(9, len(cuts))} cuts): {ctl_fail}")
    print(f"total run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
