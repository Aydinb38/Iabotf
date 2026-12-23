"""a. Causality by truncation of the engine tools/research/oprdyn.py (paper parameters, US100).

For a pivot (New York day D, decision mark M) the future is destroyed and the WHOLE pipeline is run again
(oprlib.Data -> apply_calendar -> Session -> noise_bands -> run_dyn -> daily_vol):

  what is known when the order of mark M is sent     kept
  ------------------------------------------------   -------------------------------------------------------------
  every bar before bar M (same day and before)       untouched
  bar M (the execution bar)                          only its bid open `o` and the spread at its open `so`
  everything else: h/l/c/sh/sl/sc/vol of bar M,      kind "x3"    : prices x 3, spreads x 5 + 1, volume x 7
  every later bar of day D, every later day          kind "rand"  : every price of every bar x U(0.3, 3) drawn
                                                                    independently (shape of the days destroyed)
                                                     kind "remove": the rows do not exist (true truncation)

Then, against the untouched run, the following must be IDENTICAL (bit for bit):
  * every trade entered at or before the pivot: entry time, direction, entry fill;
  * every exit that happened at or before the pivot: exit time, exit price, exit reason;
  * no exit may appear at or before the pivot in the truncated run only;
  * the bands UB / LB of every session bar up to and including bar M;
  * per day, for every day <= D: session open O, previous close PC, the whole sigma(t) profile of the day, the daily
    volatility and the exposure used for sizing, the calendar flags; the cash close of every day < D.

Modes
  frozen_now : spreads of the author's "now" cost model computed once on the untouched file and frozen (so that the
               test isolates the engine from the cost model). This is the configuration of the reported numbers.
  hist       : recorded spreads.
  now_recomp : with_costs(..., "now") is re-applied on the truncated data (measures how much the cost model itself
               depends on the future: it rescales with the median spread of the whole calendar year).
  controls   : the same test applied to deliberately leaky variants (positive controls: the test must catch them).

usage: dynbias_a_truncation.py <mode> [n_random=160] [n_targeted=60] [seed=20261223] [max_seconds=165]
"""
import copy
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L, Dn = B.L, B.Dn
KINDS = ("x3", "rand", "remove")


def snap(cols, variant="engine", model="hist"):
    """Runs the pipeline on in-memory columns and returns everything that is compared."""
    df = {k: pd.Series(v, copy=False) for k, v in cols.items()}
    tz, op, cl = L.SPEC["US100"]
    d = L.Data("US100", df, tz, op, cl)
    L.apply_calendar(d)
    dn = d if model == "hist" else L.with_costs(d, model, target_bps=0.50)
    S = Dn.Session(dn)
    sig = S.sigma(14); pc = S.prev_close; dvol = S.daily_vol(14)
    ub, lb = S.noise_bands(14, 1.0)                          # the engine's own bands
    Suse = S
    if variant != "engine":
        # ---- positive controls: deliberately leaky variants (never used for any reported performance number)
        if variant == "leak_sigma_next_day":                 # sigma window ends on the NEXT session instead of yesterday
            idx = np.flatnonzero(S.ok)
            mv = pd.DataFrame(np.abs(S.C[idx] / S.O[idx, None] - 1.0))
            s = mv.rolling(14, min_periods=10).mean().shift(-1).values
            sig = np.full(S.C.shape, np.nan); sig[idx] = s
        elif variant == "leak_pc_today":                     # today's own cash close used as "previous close"
            pc = pd.Series(S.close).ffill().values
        elif variant == "leak_dvol_today":                   # sizing volatility without the one-day lag
            dvol = S._ret.rolling(14, min_periods=14).std().reindex(range(len(S.O))).ffill().values
        elif variant == "leak_close_of_exec_bar":            # the decision reads the close of the execution bar
            Suse = copy.copy(S)
            v2 = dict(S.v); v2["c"] = np.r_[S.v["c"][1:], S.v["c"][-1:]]
            Suse.v = v2
        elif variant == "leak_avg_exec_bar":                 # the anchored average already contains high/low of the execution bar
            Suse = copy.copy(S)
            v2 = dict(S.v)
            v2["h"] = np.r_[S.v["h"][1:], S.v["h"][-1:]]; v2["l"] = np.r_[S.v["l"][1:], S.v["l"][-1:]]
            Suse.v = v2
        else:
            raise ValueError(variant)
        hi = np.fmax(S.O, pc); lo = np.fmin(S.O, pc)
        UB = hi[:, None] * (1.0 + sig); LB = lo[:, None] * (1.0 - sig)
        ub, lb = UB[S.day_of, S.k], LB[S.day_of, S.k]
    dm = dn.subset(B.START, B.END)
    tr = Dn.run_dyn(Suse, ub, lb, days_mask=dm, **B.PAPER)
    expo = np.nan_to_num(np.minimum(4.0, 0.02 / dvol), nan=0.0)
    return dict(tr=tr, ub=ub, lb=lb, vts=S.v["ts"], days=d.days, O=S.O, pc=pc, sig=sig, dvol=dvol, expo=expo,
                close=S.close, ok=S.ok, flatcap=d.flatcap)


def destroy_future(base, t_star, kind, rng):
    """Copy of the columns where nothing that is unknown at the open of the bar starting at t_star survives."""
    ts = base["ts"]
    j = int(np.searchsorted(ts, t_star, side="left"))
    has_m = j < len(ts) and ts[j] == t_star
    k = j + 1 if has_m else j                      # first row strictly after the execution bar
    if kind == "remove":
        out = {c: base[c][:k].copy() for c in B.COLS}
    else:
        out = {c: base[c].copy() for c in B.COLS}
        n = len(ts) - k
        if n > 0 and kind == "x3":
            for c in B.PRICE:
                out[c][k:] *= 3.0
            for c in B.SPREAD:
                out[c][k:] = out[c][k:] * 5.0 + 1.0
            out["vol"][k:] *= 7.0
        elif n > 0:
            for c in B.PRICE:
                out[c][k:] *= rng.uniform(0.3, 3.0, n)
            for c in B.SPREAD:
                out[c][k:] = rng.uniform(0.0, 40.0, n)
            out["vol"][k:] = rng.uniform(1e-6, 100.0, n)
    if has_m:                                      # the execution bar keeps its open and the spread at its open only
        if kind == "remove":
            for c in ("h", "l", "c"):
                out[c][j] = out["o"][j]
            for c in ("sh", "sl", "sc"):
                out[c][j] = out["so"][j]
            out["vol"][j] = 1e-6
        elif kind == "x3":
            for c in ("h", "l", "c"):
                out[c][j] *= 3.0
            for c in ("sh", "sl", "sc"):
                out[c][j] = out[c][j] * 5.0 + 1.0
            out["vol"][j] *= 7.0
        else:
            for c in ("h", "l", "c"):
                out[c][j] *= rng.uniform(0.3, 3.0)
            for c in ("sh", "sl", "sc"):
                out[c][j] = rng.uniform(0.0, 40.0)
            out["vol"][j] = rng.uniform(1e-6, 100.0)
    return out, has_m, len(ts) - k


def compare(Bs, Ts, t_star, D, kind, fills=True):
    """List of what differs although it was fully determined before the pivot (empty = causal), plus counters."""
    bad = []
    nb = int(np.searchsorted(Bs["vts"], t_star, side="right")); nt = int(np.searchsorted(Ts["vts"], t_star, side="right"))
    if nb != nt or not np.array_equal(Bs["vts"][:nb], Ts["vts"][:nt]):
        bad.append("session bars before the pivot")
    else:
        for name in ("ub", "lb"):
            if not np.array_equal(Bs[name][:nb], Ts[name][:nb], equal_nan=True):
                bad.append(name + " (bands up to bar M)")
    for name in ("O", "pc", "dvol", "expo", "ok", "flatcap", "sig"):
        if not np.array_equal(Bs[name][:D + 1], Ts[name][:D + 1], equal_nan=True):
            bad.append(name + " (days <= D)")
    if not np.array_equal(Bs["close"][:D], Ts["close"][:D], equal_nan=True):
        bad.append("close (days < D)")
    b = Bs["tr"]; t = Ts["tr"]
    b = b[b.entry_ts.values <= t_star]; t = t[t.entry_ts.values <= t_star]
    st = dict(n_entries=len(b), n_exits=0, entry_at_pivot=int((b.entry_ts.values == t_star).sum()),
              exit_at_pivot=int((b.exit_ts.values == t_star).sum()),
              open_across=int(((b.entry_ts.values < t_star) & (b.exit_ts.values > t_star)).sum()), max_fill_rel=0.0)
    if len(b) != len(t) or not np.array_equal(b.entry_ts.values, t.entry_ts.values) or not np.array_equal(b["dir"].values, t["dir"].values):
        bad.append("entries: time/direction")
        st["detail"] = f"{len(b)} entries untouched vs {len(t)} truncated"
        return bad, st
    rel = np.abs(t.fill.values / b.fill.values - 1.0)
    mb = b.exit_ts.values <= t_star
    st["n_exits"] = int(mb.sum())
    if len(rel):
        st["max_fill_rel"] = float(rel.max())
    if fills and not np.array_equal(b.fill.values, t.fill.values):
        bad.append("entry fill price")
    if not np.array_equal(b.exit_ts.values[mb], t.exit_ts.values[mb]):
        bad.append("exit time")
    if not np.array_equal(b.reason.values[mb], t.reason.values[mb]):
        bad.append("exit reason")
    if mb.any():
        st["max_fill_rel"] = max(st["max_fill_rel"], float(np.abs(t.exit.values[mb] / b.exit.values[mb] - 1.0).max()))
    if fills and not np.array_equal(b.exit.values[mb], t.exit.values[mb]):
        bad.append("exit price")
    mt = t.exit_ts.values <= t_star
    if kind == "remove":
        mt &= t.reason.values != 5                 # forced close on the last existing bar: an artefact of the removal
    if np.any(mt & ~mb):
        bad.append("exit at/before the pivot in the truncated run only")
    return bad, st


def make_pivots(base, n_random, n_target, rng):
    """(t_star UTC, day index, mark, origin). Random (day, mark) pairs over 2013-2023 plus pivots placed exactly on the
    entry bar / the exit bar of randomly drawn trades of the untouched run (the hardest spots)."""
    days = base["days"]
    okd = np.flatnonzero(base["ok"] & (days >= np.datetime64(B.START)) & (days < np.datetime64(B.END)))
    piv = []
    for _ in range(n_random):
        D = int(rng.choice(okd)); M = int(rng.choice(B.MARKS))
        dn = int(days[D].astype("datetime64[D]").astype(np.int64))
        piv.append((B.ny_to_utc(dn, M), D, M, "random"))
    tr = base["tr"]
    for q in range(n_target):
        r = tr.iloc[int(rng.integers(len(tr)))]
        if q % 2 == 0:
            piv.append((int(r.entry_ts), int(r.day_idx), int(r.entry_min), "entry bar of a trade"))
        else:
            piv.append((int(r.exit_ts), int(r.day_idx), int(r.exit_min), "exit bar of a trade"))
    return piv


def run_mode(mode, n_random, n_target, seed, max_seconds, variant="engine", verbose=True):
    t00 = time.time()
    rng = np.random.default_rng(seed)
    cols = B.raw_cols()
    model = "hist"
    if mode == "frozen_now":
        E = B.engine("now")
        for k in B.SPREAD:
            cols[k] = np.ascontiguousarray(getattr(E["dn"], k)).copy()
        base = snap(cols, variant, "hist")
        same = base["tr"].equals(E["tr"])
        print(f"untouched run with frozen 'now' spreads reproduces the author's trade list exactly: {same} ({len(base['tr'])} trades)")
        assert same or variant != "engine"
    elif mode == "hist":
        base = snap(cols, variant, "hist")
    elif mode == "now_recomp":
        model = "now"
        base = snap(cols, variant, "now")
    else:
        raise ValueError(mode)
    piv = make_pivots(base, n_random, n_target, rng)
    tot = dict(pairs=0, fail=0, n_entries=0, n_exits=0, entry_at_pivot=0, exit_at_pivot=0, open_across=0)
    per_kind = {k: [0, 0] for k in KINDS}
    per_origin = {}
    reasons = {}
    worst_rel = 0.0
    worst_kind = {k: 0.0 for k in KINDS}
    dates = []
    for q, (t_star, D, M, origin) in enumerate(piv):
        if time.time() - t00 > max_seconds:
            print(f"time guard: stopped after {q} of {len(piv)} pivots")
            break
        kind = KINDS[q % 3]
        tcols, has_m, n_after = destroy_future(cols, t_star, kind, rng)
        Ts = snap(tcols, variant, model)
        bad, st = compare(base, Ts, t_star, D, kind, fills=(mode != "now_recomp"))
        tot["pairs"] += 1
        for k in ("n_entries", "n_exits", "entry_at_pivot", "exit_at_pivot", "open_across"):
            tot[k] += st[k]
        worst_rel = max(worst_rel, st["max_fill_rel"])
        worst_kind[kind] = max(worst_kind[kind], st["max_fill_rel"])
        per_kind[kind][0] += 1
        po = per_origin.setdefault(origin, [0, 0]); po[0] += 1
        dates.append(str(base["days"][D]))
        if bad:
            tot["fail"] += 1; per_kind[kind][1] += 1; po[1] += 1
            for x in bad:
                reasons[x] = reasons.get(x, 0) + 1
            if verbose and tot["fail"] <= 6:
                print(f"   DIFFERENCE pivot {base['days'][D]} mark {M // 60:02d}:{M % 60:02d} kind={kind} ({origin}): {bad} {st.get('detail', '')}")
    print(f"mode={mode} variant={variant} seed={seed}: {tot['pairs']} pivots, {tot['fail']} with a difference "
          f"| by kind (pivots, with difference): {per_kind} | by origin: {per_origin}")
    print(f"   compared: {tot['n_entries']} trade entries and {tot['n_exits']} exits (summed over pivots); pivots with an entry exactly on the "
          f"pivot bar: {tot['entry_at_pivot']}, with an exit exactly on it: {tot['exit_at_pivot']}, with a position open across it: {tot['open_across']}")
    if dates:
        print(f"   pivot days span {min(dates)} .. {max(dates)}; distinct days {len(set(dates))}; max relative difference of a compared fill: {worst_rel:.3e} "
              f"(by kind: {dict((k, float(f'{v:.3e}')) for k, v in worst_kind.items())})")
    if reasons:
        print(f"   what differed (number of pivots): {reasons}")
    print(f"   elapsed {time.time() - t00:.0f} s")
    return tot, reasons


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "frozen_now"
    n_random = int(sys.argv[2]) if len(sys.argv) > 2 else 160
    n_target = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 20261223
    max_seconds = float(sys.argv[5]) if len(sys.argv) > 5 else 165.0
    if mode == "controls":
        # positive controls: every leaky variant must be caught; the engine itself runs on the very same pivots
        per = max(1.0, max_seconds / 5.0)
        per = max(1.0, max_seconds / 6.0)
        for variant in ("engine", "leak_close_of_exec_bar", "leak_avg_exec_bar", "leak_sigma_next_day", "leak_pc_today", "leak_dvol_today"):
            run_mode("hist", n_random, n_target, seed, per, variant=variant, verbose=False)
    else:
        run_mode(mode, n_random, n_target, seed, max_seconds)
