"""Trade-for-trade comparison of the engine with my independent implementation (dynverif_bias_mine.Mine) on the
parameter variants behind findings f4 (30 decision grids) and f8 (11 lookbacks, 4 widths), and an independent check
that the engine carries nothing from one day to the next (f9): the days are split in two interleaved halves, each
half is simulated alone and the union must be the full run.

usage: dynverif_bias_04_variants.py <orig|cur>
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V
import dynverif_bias_mine as MM


def same(te, tm):
    """(identical trade list?, largest |fill difference|, largest |exit difference|)"""
    if len(te) != len(tm):
        return False, float("nan"), float("nan")
    ok = (np.array_equal(te["entry_ts"].values, tm["entry_ts"].values) and np.array_equal(te["exit_ts"].values, tm["exit_ts"].values)
          and np.array_equal(te["dir"].values.astype(int), tm["dir"].values.astype(int)) and np.array_equal(te["reason"].values.astype(int), tm["reason"].values.astype(int)))
    df_ = float(np.max(np.abs(te["fill"].values - tm["fill"].values))) if len(te) else 0.0
    dx = float(np.max(np.abs(te["exit"].values - tm["exit"].values))) if len(te) else 0.0
    return ok and df_ == 0.0 and dx == 0.0, df_, dx


def main(state):
    t0 = time.time()
    L, Dn = V.engines(state)
    print(V.stamp(state))
    d = L.load("US100", idx_dir=V.IDX_DV)
    dn = L.with_costs(d, "now", target_bps=0.50)
    S = Dn.Session(dn)
    dm = dn.subset(*V.ALL)
    df = V.raw_df()
    m = MM.Mine(df, state=state, target_bps=0.5, cost="now")
    ub, lb = S.noise_bands(14, 1.0)
    # ---- 30 grids
    bad = []; tot = 0
    for k in range(30):
        te = Dn.run_dyn(S, ub, lb, days_mask=dm, **dict(V.PAPER, first=600 + k, xfirst=600 + k))
        tm = m.simulate(first=600 + k)
        ok, a, b = same(te, tm); tot += len(te)
        if not ok:
            bad.append((k, len(te), len(tm), a, b))
    print(f"[{state}] 30 decision grids (first = xfirst = 10:00 + k): engine and own implementation give the same trade list on {30 - len(bad)} of 30 grids ({tot} trades compared)" + (f"; different: {bad}" if bad else ""))
    # ---- lookbacks and widths
    base = dict(m.rules); bad = []; tot = 0; n = 0
    for lbk, vm in [(x, 1.0) for x in (5, 7, 10, 12, 14, 16, 20, 30, 45, 60, 90)] + [(14, x) for x in (0.6, 0.8, 1.2, 1.5)]:
        r = dict(base)
        if state == "orig":
            r["sig_min"] = max(3, (lbk * 3) // 4)
        else:
            r["sig_min"] = lbk; r["age"] = (2 * lbk + 40, base["age"][1])
        m.rules = r; m._levels(lookback=lbk, vm=vm)
        u2, l2 = S.noise_bands(lbk, vm)
        te = Dn.run_dyn(S, u2, l2, days_mask=dm, **V.PAPER)
        tm = m.simulate()
        ok, a, b = same(te, tm); tot += len(te); n += 1
        if not ok:
            ke = set(zip(te["entry_ts"].values.tolist(), te["dir"].values.astype(int).tolist())); km = set(zip(tm["entry_ts"].values.tolist(), tm["dir"].values.astype(int).tolist()))
            bad.append((lbk, vm, len(te), len(tm), len(ke - km), len(km - ke), a, b))
    print(f"[{state}] lookback / width variants: same trade list on {n - len(bad)} of {n} ({tot} trades compared)" + (f"; different (lookback, width, engine trades, own trades, engine only, own only, fill diff, exit diff): {bad}" if bad else ""))
    m.rules = dict(base); m._levels()
    # ---- nothing carried from one day to the next
    full = Dn.run_dyn(S, ub, lb, days_mask=dm, **V.PAPER)
    okd = np.flatnonzero(S.ok & dm)
    parts = []
    for h in range(2):
        mk = np.zeros(len(d.days), bool); mk[okd[h::2]] = True
        parts.append(Dn.run_dyn(S, ub, lb, days_mask=mk, **V.PAPER))
    cat = pd.concat(parts, ignore_index=True).sort_values(["entry_ts"], kind="stable").reset_index(drop=True)
    cols = ["dir", "entry_min", "exit_min", "fill", "exit", "reason", "day_idx", "entry_ts", "exit_ts", "ret"]
    print(f"[{state}] days split in two interleaved halves, each simulated alone: union identical to the full run: {cat[cols].equals(full[cols])} ({len(full)} trades; halves {len(parts[0])} + {len(parts[1])})")
    # reversed chronology is impossible for a causal rule; a harder variant: every day alone
    rng = np.random.default_rng(12345)
    pick = rng.choice(okd, 400, replace=False); nsame = 0
    for k in pick:
        mk = np.zeros(len(d.days), bool); mk[k] = True
        t1 = Dn.run_dyn(S, ub, lb, days_mask=mk, **V.PAPER); t0_ = full[full["day_idx"].values == k]
        nsame += len(t1) == len(t0_) and np.array_equal(t1["fill"].values, t0_["fill"].values) and np.array_equal(t1["exit"].values, t0_["exit"].values) and np.array_equal(t1["exit_ts"].values, t0_["exit_ts"].values)
    print(f"[{state}] 400 random days simulated alone (own seed): identical trades on {nsame} of 400")
    print(f"elapsed {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "orig")
