"""Verification of finding a with a causality test written independently of the auditor's (own corruption kinds, own
comparison, own planted leaks), on both states of the engine.

Principle. A pivot is (New York day D, minute M) where bar M exists. Everything that is unknown when bar M opens is
corrupted: high / low / close / later spreads / volume of bar M, every later bar of day D and of the next W sessions.
Only the open and the spread at the open of bar M are kept. The whole pipeline is rebuilt from the columns
(oprlib.Data -> apply_calendar -> Session -> sigma / noise_bands / daily_vol -> run_dyn) and everything that was decided
at or before the pivot must be bit-identical to the untouched run.

Two layouts:
  local  : ~60 pivots per rebuild. Each pivot corrupts [bar M of D, end of the W-th session after D]; the next pivot sits
           at least W + 18 + 2 sessions later, and only the sessions that are more than W + 18 sessions after the previous
           corrupted window are compared (the bands look back 14 sessions, the volatility 15 closes). A difference found
           this way is re-tested with that single pivot corrupted alone, to separate a look-ahead from long memory.
  global : one pivot per rebuild, the WHOLE future is corrupted or removed (catches a dependence on the far future).

Corruption kinds: walk  = the future is replaced by an unrelated random walk at another level, random spreads;
flip = the future is mirrored around the pivot price (up becomes down); jump = the future is shifted by +7 %;
drop = the future bars do not exist (the pivot bar keeps h = l = c = open); spike = the pivot bar gets an absurd
high or low (4 x / 0.05 x its open) and the future is multiplied by 2.5 or 0.4 (added after the first run of the
positive controls showed that the milder kinds cannot see a leak that enters through the anchored average).

Compared: entries (bar, direction, fill) at or before the pivot; exits (bar, price, reason) at or before the pivot; no
exit may appear before the pivot in the corrupted run only; UB / LB of every session bar up to bar M; per day up to D:
session open, previous close, the whole sigma(t) row, sizing volatility, exposure, calendar flag.
Two parameter sets run on every rebuild: the paper grid (:00 / :30) and a decision at EVERY minute (step = xstep = 1 from
09:31), the most sensitive detector of a one-bar look-ahead.

Positive controls: the same test on deliberately leaky variants must report differences.

usage: dynverif_bias_02_causality.py <orig|cur> <main|controls> [seed=7] [n_local_runs=8] [n_global=45] [max_seconds=160]
"""
import copy
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V

COLS = ("ts", "o", "h", "l", "c", "so", "sh", "sl", "sc", "vol")
KINDS = ("walk", "flip", "jump", "drop", "spike")
W = 2
MEM = 18
SETS = {"paper": dict(V.PAPER), "minute": dict(V.PAPER, first=571, step=1, xstep=1)}
LEAKS = ("sigma_incl_today", "pc_is_todays_close", "vol_incl_today", "close_of_exec_bar", "avg_incl_exec_bar", "complete_days_only", "fill_inside_bar")


def build(L, Dn, cols, variant="engine"):
    """Runs the pipeline on in-memory columns. `variant` != 'engine' plants a look-ahead (positive controls only)."""
    df = {k: pd.Series(v, copy=False) for k, v in cols.items()}
    tz, op, cl = L.SPEC["US100"]
    d = L.Data("US100", df, tz, op, cl)
    L.apply_calendar(d)
    S = Dn.Session(d)
    sig = S.sigma(14); pc = S.prev_close; dvol = S.daily_vol(14)
    ub, lb = S.noise_bands(14, 1.0)
    Su = S; flatcap = None
    if variant != "engine":
        idx = np.flatnonzero(S.ok)
        if variant == "sigma_incl_today":                  # the classic forgotten shift: the window ends TODAY
            mv = pd.DataFrame(np.abs(S.C[idx] / S.O[idx, None] - 1.0))
            sig = np.full(S.C.shape, np.nan); sig[idx] = mv.rolling(14, min_periods=14).mean().values
        elif variant == "pc_is_todays_close":
            pc = pd.Series(S.close).ffill().values
        elif variant == "vol_incl_today":
            dvol = S._ret.rolling(14, min_periods=14).std().reindex(range(len(S.O))).ffill().values
        elif variant == "close_of_exec_bar":               # the decision at bar M reads the close of bar M
            Su = copy.copy(S); v2 = dict(S.v); v2["c"] = np.r_[S.v["c"][1:], S.v["c"][-1:]]; Su.v = v2
        elif variant == "avg_incl_exec_bar":               # high / low of bar M already inside the anchored average
            Su = copy.copy(S); v2 = dict(S.v)
            v2["h"] = np.r_[S.v["h"][1:], S.v["h"][-1:]]; v2["l"] = np.r_[S.v["l"][1:], S.v["l"][-1:]]; Su.v = v2
        elif variant == "complete_days_only":              # a day is traded only if its 15:59 bar exists (known later)
            has_last = np.zeros(len(d.days), bool)
            a, b = S.v["i0"], S.v["i1"]
            nz = b > a
            has_last[nz] = S.v["mod"][b[nz] - 1] == 959
            flatcap = np.where(has_last | (d.flatcap < 10 ** 5), d.flatcap, -1)
        elif variant == "fill_inside_bar":                 # filled at the middle of the execution bar instead of its open
            Su = copy.copy(S); v2 = dict(S.v); v2["o"] = 0.5 * (S.v["o"] + S.v["c"]); Su.v = v2
        else:
            raise ValueError(variant)
        hi = np.fmax(S.O, pc); lo = np.fmin(S.O, pc)
        UB = hi[:, None] * (1.0 + sig); LB = lo[:, None] * (1.0 - sig)
        ub, lb = UB[S.day_of, S.k], LB[S.day_of, S.k]
    dm = d.subset(*V.ALL)
    if flatcap is not None:
        dm = dm & (flatcap > 0)
    trs = {name: Dn.run_dyn(Su, ub, lb, days_mask=dm, **p) for name, p in SETS.items()}
    expo = np.nan_to_num(np.minimum(4.0, 0.02 / dvol), nan=0.0)
    return dict(trs=trs, vts=S.v["ts"], ub=ub, lb=lb, days=d.days, O=S.O, pc=pc, sig=sig, dvol=dvol, expo=expo, ok=S.ok, flatcap=d.flatcap,
                i0=S.v["i0"], i1=S.v["i1"], vmod=S.v["mod"])


def corrupt(cols, spans, rng):
    """spans: list of (j, end, kind): row j is the pivot bar (kept: o and so), rows j+1 .. end-1 are the corrupted future."""
    out = {k: cols[k].copy() for k in COLS}
    keep = np.ones(len(out["ts"]), bool)
    for j, end, kind in spans:
        n = end - (j + 1)
        o0 = cols["o"][j]; s0 = cols["so"][j]
        sl = slice(j + 1, end)
        if kind == "walk":
            lvl = o0 * rng.uniform(0.7, 1.4)
            path = lvl * np.exp(np.cumsum(rng.normal(0.0, 0.002, n + 1)))
            op_ = path[:-1]; cl_ = path[1:]
            wig = np.abs(rng.normal(0.0, 0.001, n))
            out["o"][sl] = op_; out["c"][sl] = cl_
            out["h"][sl] = np.maximum(op_, cl_) * (1.0 + wig); out["l"][sl] = np.minimum(op_, cl_) * (1.0 - wig)
            for k in ("so", "sh", "sl", "sc"):
                out[k][sl] = rng.uniform(0.0, 30.0, n)
            out["vol"][sl] = rng.uniform(0.0, 50.0, n)
            c1 = o0 * np.exp(rng.normal(0.0, 0.01)); w1 = abs(rng.normal(0.0, 0.002))
            out["c"][j] = c1; out["h"][j] = max(o0, c1) * (1.0 + w1); out["l"][j] = min(o0, c1) * (1.0 - w1)
            out["sh"][j], out["sl"][j], out["sc"][j] = rng.uniform(0.0, 30.0, 3); out["vol"][j] = rng.uniform(0.0, 50.0)
        elif kind == "flip":
            for a, b in (("o", "o"), ("c", "c"), ("h", "l"), ("l", "h")):
                out[a][sl] = 2.0 * o0 - cols[b][sl]
            for k in ("so", "sh", "sl", "sc"):
                out[k][sl] = cols[k][sl][::-1]
            out["vol"][sl] = cols["vol"][sl][::-1]
            out["c"][j] = 2.0 * o0 - cols["c"][j]; out["h"][j] = 2.0 * o0 - cols["l"][j]; out["l"][j] = 2.0 * o0 - cols["h"][j]
            out["sh"][j] = cols["sl"][j] * 2.0 + 0.3; out["sl"][j] = cols["sh"][j] * 2.0 + 0.3; out["sc"][j] = cols["sc"][j] * 2.0 + 0.3
            out["vol"][j] = cols["vol"][j] + 1.0
        elif kind == "jump":
            for k in ("o", "h", "l", "c"):
                out[k][sl] = cols[k][sl] * 1.07
            for k in ("so", "sh", "sl", "sc"):
                out[k][sl] = cols[k][sl] * 3.0 + 0.5
            out["vol"][sl] = cols["vol"][sl] * 2.0 + 1.0
            out["c"][j] = cols["c"][j] * 1.07; out["h"][j] = max(o0, cols["h"][j] * 1.07); out["l"][j] = min(o0, cols["l"][j] * 0.93)
            out["sh"][j] = cols["sh"][j] * 3.0 + 0.5; out["sl"][j] = cols["sl"][j] * 3.0 + 0.5; out["sc"][j] = cols["sc"][j] * 3.0 + 0.5
            out["vol"][j] = cols["vol"][j] * 2.0 + 1.0
        elif kind == "spike":                              # violent: needed to see a leak that enters through an average
            up = rng.random() < 0.5
            f = 2.5 if up else 0.4
            for k in ("o", "h", "l", "c"):
                out[k][sl] = cols[k][sl] * f
            for k in ("so", "sh", "sl", "sc"):
                out[k][sl] = cols[k][sl] * 4.0 + 2.0
            out["vol"][sl] = cols["vol"][sl] * 5.0 + 3.0
            if up:
                out["h"][j] = o0 * 4.0; out["l"][j] = o0 * 0.9; out["c"][j] = o0 * 2.5
            else:
                out["h"][j] = o0 * 1.1; out["l"][j] = o0 * 0.05; out["c"][j] = o0 * 0.4
            out["sh"][j] = cols["sh"][j] * 4.0 + 2.0; out["sl"][j] = cols["sl"][j] * 4.0 + 2.0; out["sc"][j] = cols["sc"][j] * 4.0 + 2.0
            out["vol"][j] = cols["vol"][j] * 5.0 + 3.0
        elif kind == "drop":
            keep[sl] = False
            out["h"][j] = o0; out["l"][j] = o0; out["c"][j] = o0
            out["sh"][j] = s0; out["sl"][j] = s0; out["sc"][j] = s0; out["vol"][j] = 0.0
        else:
            raise ValueError(kind)
    if not keep.all():
        out = {k: np.ascontiguousarray(v[keep]) for k, v in out.items()}
    return out


def _same(x, y, exact, stats, key):
    """Bit-identical, or (local layout only) identical up to the rounding residue that pandas' online rolling mean keeps
    after an earlier change of the series (measured and reported, tolerance 1e-9 relative)."""
    if np.array_equal(x, y, equal_nan=True):
        return True
    if exact or x.shape != y.shape or not np.array_equal(np.isnan(x), np.isnan(y)):
        return False
    both = ~np.isnan(x) & (y != 0)
    rel = float(np.max(np.abs(x[both] / y[both] - 1.0))) if both.any() else 0.0
    stats[key] = max(stats.get(key, 0.0), rel)
    return rel <= 1e-9


def compare(B, T, t0, t_star, kind, exact_vol=True):
    """Problems among what was decided inside [t0, t_star] (t0 = first instant that the previous corruption cannot reach)."""
    bad = []
    stats = dict(entries=0, exits=0, at_pivot_in=0, at_pivot_out=0, open_across=0)
    # ---- bars and bands
    ba, bb = np.searchsorted(B["vts"], t0, "left"), np.searchsorted(B["vts"], t_star, "right")
    ta, tb = np.searchsorted(T["vts"], t0, "left"), np.searchsorted(T["vts"], t_star, "right")
    if (bb - ba) != (tb - ta) or not np.array_equal(B["vts"][ba:bb], T["vts"][ta:tb]):
        bad.append("session bars before the pivot")
    else:
        for name in ("ub", "lb"):
            if not _same(B[name][ba:bb], T[name][ta:tb], exact_vol, stats, "max_band_rel"):
                bad.append(name + " up to bar M")
    # ---- per-day values, matched by date
    d0 = (t0 // 86400) if t0 > 0 else -10 ** 9
    bd = B["days"].astype("datetime64[D]").astype(np.int64); td = T["days"].astype("datetime64[D]").astype(np.int64)
    Dn_ = int(B["day_of_pivot"])
    selb = np.flatnonzero((bd > d0) & (bd <= Dn_))
    pos = np.searchsorted(td, bd[selb])
    okm = (pos < len(td)) & (td[np.minimum(pos, len(td) - 1)] == bd[selb])
    if not okm.all():
        bad.append("days before the pivot disappeared")
    else:
        for name in ("O", "pc", "ok", "flatcap"):
            if not np.array_equal(B[name][selb], T[name][pos], equal_nan=True):
                bad.append(name + " (days <= D)")
        for name in ("dvol", "expo"):
            x, y = B[name][selb].astype(float), T[name][pos].astype(float)
            if np.array_equal(x, y, equal_nan=True):
                continue
            # pandas' rolling standard deviation is an online algorithm: after ANY earlier change of the series its
            # rounding residue differs for ever (relative 1e-14). In the local layout the previous corrupted window is
            # such an earlier change, so a tolerance is needed there; the global layout stays bit-exact.
            both = ~np.isnan(x) & ~np.isnan(y) & (y != 0)
            rel = float(np.max(np.abs(x[both] / y[both] - 1.0))) if both.any() else 0.0
            stats["max_vol_rel"] = max(stats.get("max_vol_rel", 0.0), rel)
            if exact_vol or not np.array_equal(np.isnan(x), np.isnan(y)) or rel > 1e-9:
                bad.append(name + " (days <= D)")
        if not _same(B["sig"][selb], T["sig"][pos], exact_vol, stats, "max_sig_rel"):
            bad.append("sigma(t) rows (days <= D)")
    # ---- trades
    for name in SETS:
        b = B["trs"][name]; t = T["trs"][name]
        b = b[(b.entry_ts.values >= t0) & (b.entry_ts.values <= t_star)]
        t = t[(t.entry_ts.values >= t0) & (t.entry_ts.values <= t_star)]
        stats["entries"] += len(b)
        if name == "paper":
            stats["at_pivot_in"] += int((b.entry_ts.values == t_star).sum()); stats["at_pivot_out"] += int((b.exit_ts.values == t_star).sum())
            stats["open_across"] += int(((b.entry_ts.values < t_star) & (b.exit_ts.values > t_star)).sum())
        if len(b) != len(t) or not np.array_equal(b.entry_ts.values, t.entry_ts.values) or not np.array_equal(b["dir"].values, t["dir"].values):
            bad.append(f"{name}: entries (bar / direction)")
            continue
        if not np.array_equal(b.fill.values, t.fill.values):
            bad.append(f"{name}: entry fill")
        kb = b.exit_ts.values <= t_star
        stats["exits"] += int(kb.sum())
        if not (np.array_equal(b.exit_ts.values[kb], t.exit_ts.values[kb]) and np.array_equal(b.reason.values[kb], t.reason.values[kb])):
            bad.append(f"{name}: exit bar / reason")
        elif not np.array_equal(b.exit.values[kb], t.exit.values[kb]):
            bad.append(f"{name}: exit price")
        kt = t.exit_ts.values <= t_star
        if kind == "drop":
            kt &= t.reason.values != 5              # forced close on the last existing bar: an artefact of the removal
        if np.any(kt & ~kb):
            bad.append(f"{name}: exit before the pivot in the corrupted run only")
    return bad, stats


def choose_local(base, rng, targeted_share=0.4):
    """Pivots of one local run: (row of the pivot bar, end row, kind, t0, t_star, day number)."""
    days = base["days"]
    okd = np.flatnonzero(base["ok"] & (days >= np.datetime64(V.ALL[0])) & (days < np.datetime64(V.ALL[1])))
    cash = np.flatnonzero(base["flatcap"] > 0)
    tr = base["trs"]["paper"]
    by_day = {}
    for r in tr.itertuples():
        by_day.setdefault(int(r.day_idx), []).append(r)
    out = []
    p = int(rng.integers(0, 12))
    prev_end_pos = None
    ts = base["cols_ts"]
    while p < len(okd):
        D = int(okd[p])
        a, b = base["i0"][D], base["i1"][D]
        mins = base["vmod"][a:b]
        flat = min(959, base["flatcap"][D])
        cand = mins[(mins > 571) & (mins < flat)]
        M = None
        if D in by_day and rng.random() < targeted_share:
            r = by_day[D][int(rng.integers(len(by_day[D])))]
            M = int(r.entry_min) if rng.random() < 0.5 else int(r.exit_min)
        elif rng.random() < 0.6:
            marks = [m for m in V.MARKS if m in set(cand.tolist())]
            M = int(rng.choice(marks)) if marks else None
        if M is None:
            M = int(rng.choice(cand))
        i = a + int(np.searchsorted(mins, M))
        t_star = int(base["vts"][i])
        j = int(np.searchsorted(ts, t_star))
        # end of the corrupted window: first row of the first exchange session after the W-th one following D
        cpos = int(np.searchsorted(cash, D))
        last_day = cash[min(cpos + W, len(cash) - 1)]
        end = int(base["raw_i1"][last_day])
        t0 = 0 if prev_end_pos is None else int(base["vts"][base["i0"][okd[min(prev_end_pos + MEM, len(okd) - 1)]]])
        if t0 <= t_star:
            out.append((j, end, KINDS[int(rng.integers(len(KINDS)))], t0, t_star, int(days[D].astype("datetime64[D]").astype(np.int64))))
            prev_end_pos = p + W
        p += W + MEM + 2 + int(rng.integers(0, 24))
    return out


def run(which, mode, seed, n_local, n_global, max_seconds):
    t00 = time.time()
    L, Dn = V.engines(which)
    print(V.stamp(which))
    rng = np.random.default_rng(seed)
    df = V.raw_df()
    cols = {k: np.ascontiguousarray(df[k].values, dtype=np.int64 if k == "ts" else np.float64) for k in COLS}
    # frozen 'now' spreads (the cost model is tested apart: it rescales with the median of the whole calendar year)
    d0 = L.load("US100", idx_dir=V.IDX_DV)
    dn0 = L.with_costs(d0, "now", target_bps=0.50)
    for k in ("so", "sh", "sl", "sc"):
        cols[k] = np.ascontiguousarray(getattr(dn0, k)).copy()
    E = V.author_run(L, Dn, "now", 0.50, data=d0)
    variants = ("engine",) if mode == "main" else ("engine",) + LEAKS
    budget = max_seconds / len(variants)
    for variant in variants:
        tv = time.time()
        base = build(L, Dn, cols, variant)
        base["cols_ts"] = cols["ts"]; base["raw_i1"] = d0.i1
        if variant == "engine":
            same = base["trs"]["paper"].equals(E["tr"])
            print(f"untouched rebuild from the columns == documented call: {same} ({len(E['tr'])} paper trades, {len(base['trs']['minute'])} every-minute trades)")
            assert same
        tot = dict(piv=0, bad=0, entries=0, exits=0, at_pivot_in=0, at_pivot_out=0, open_across=0)
        per_kind = {k: [0, 0] for k in KINDS}
        why = {}
        confirmed = 0; memory_only = 0
        runs_done = 0
        for _ in range(n_local if mode == "main" else 2):
            if time.time() - tv > budget * (0.55 if mode == "main" else 0.9):
                break
            piv = choose_local(base, rng)
            T = build(L, Dn, corrupt(cols, [(j, e, k) for j, e, k, _, _, _ in piv], rng), variant)
            runs_done += 1
            for j, e, kind, t0, t_star, dnum in piv:
                base["day_of_pivot"] = dnum
                bad, st = compare(base, T, t0, t_star, kind, exact_vol=False)
                tot["piv"] += 1; per_kind[kind][0] += 1
                for k in st:
                    tot[k] = max(tot.get(k, 0.0), st[k]) if k.startswith("max_") else tot[k] + st[k]
                if bad:
                    tot["bad"] += 1; per_kind[kind][1] += 1
                    for x in bad:
                        why[x] = why.get(x, 0) + 1
                    if variant == "engine":                 # look-ahead or long memory of the previous window ?
                        T1 = build(L, Dn, corrupt(cols, [(j, e, kind)], rng), variant)
                        bad1, _ = compare(base, T1, 0, t_star, kind)
                        if bad1:
                            confirmed += 1
                            print(f"   LOOK-AHEAD pivot {pd.Timestamp(t_star, unit='s', tz='UTC').tz_convert('America/New_York')} kind={kind}: {bad1}")
                        else:
                            memory_only += 1
                            print(f"   long memory only (not a look-ahead) at pivot {pd.Timestamp(t_star, unit='s', tz='UTC').tz_convert('America/New_York')} kind={kind}: {bad}")
        print(f"[{which}] variant={variant:22s} LOCAL : {runs_done} rebuilds, {tot['piv']} pivots, {tot['bad']} with a difference; by kind (pivots, with difference) {per_kind}")
        print(f"      compared: {tot['entries']} entries, {tot['exits']} exits; paper-grid pivots with an entry on the pivot bar {tot['at_pivot_in']}, an exit on it {tot['at_pivot_out']}, a position open across it {tot['open_across']}"
              + (f"; single-pivot re-tests: look-ahead {confirmed}, long memory only {memory_only}" if variant == "engine" else "")
              + f"; rounding residue left in the compared zones by the EARLIER corrupted window (pandas online rolling mean / std, tolerance 1e-9 relative): "
                f"sizing volatility {tot.get('max_vol_rel', 0.0):.1e}, sigma {tot.get('max_sig_rel', 0.0):.1e}, bands {tot.get('max_band_rel', 0.0):.1e}")
        if why:
            print(f"      what differed (pivots): {dict(sorted(why.items(), key=lambda z: -z[1]))}")
        # ---------------------------------------------------------------- global layout
        if mode == "main":
            days = base["days"]
            okd = np.flatnonzero(base["ok"] & (days >= np.datetime64(V.ALL[0])) & (days < np.datetime64(V.ALL[1])))
            tr = base["trs"]["paper"]
            g = dict(piv=0, bad=0, entries=0, exits=0, at_pivot_in=0, at_pivot_out=0, open_across=0); gk = {k: [0, 0] for k in KINDS}; gwhy = {}
            for q in range(n_global):
                if time.time() - t00 > max_seconds:
                    print(f"   time guard: global layout stopped after {q} of {n_global} pivots")
                    break
                if q % 3 == 0:
                    D = int(rng.choice(okd)); a, b = base["i0"][D], base["i1"][D]
                    mins = base["vmod"][a:b]; flat = min(959, base["flatcap"][D])
                    marks = [m for m in V.MARKS if m in set(mins.tolist()) and m < flat]
                    M = int(rng.choice(marks)) if marks else int(mins[len(mins) // 2])
                    t_star = int(base["vts"][a + int(np.searchsorted(mins, M))])
                else:
                    r = tr.iloc[int(rng.integers(len(tr)))]
                    t_star = int(r.entry_ts) if q % 3 == 1 else int(r.exit_ts); D = int(r.day_idx)
                j = int(np.searchsorted(cols["ts"], t_star))
                kind = KINDS[q % len(KINDS)]
                T = build(L, Dn, corrupt(cols, [(j, len(cols["ts"]), kind)], rng), variant)
                base["day_of_pivot"] = int(days[D].astype("datetime64[D]").astype(np.int64))
                bad, st = compare(base, T, 0, t_star, kind)
                g["piv"] += 1; gk[kind][0] += 1
                for k in st:
                    g[k] = max(g.get(k, 0.0), st[k]) if k.startswith("max_") else g[k] + st[k]
                if bad:
                    g["bad"] += 1; gk[kind][1] += 1
                    for x in bad:
                        gwhy[x] = gwhy.get(x, 0) + 1
                    print(f"   DIFFERENCE (global) pivot {pd.Timestamp(t_star, unit='s', tz='UTC').tz_convert('America/New_York')} kind={kind}: {bad}")
            print(f"[{which}] variant={variant:22s} GLOBAL: {g['piv']} pivots (whole future corrupted), {g['bad']} with a difference; by kind {gk}")
            print(f"      compared: {g['entries']} entries, {g['exits']} exits; pivots with an entry on the pivot bar {g['at_pivot_in']}, an exit on it {g['at_pivot_out']}, a position open across it {g['open_across']}")
            if gwhy:
                print(f"      what differed: {gwhy}")
    print(f"elapsed {time.time() - t00:.0f} s")


if __name__ == "__main__":
    a = sys.argv[1:]
    run(a[0] if len(a) > 0 else "cur", a[1] if len(a) > 1 else "main", int(a[2]) if len(a) > 2 else 7, int(a[3]) if len(a) > 3 else 8,
        int(a[4]) if len(a) > 4 else 45, float(a[5]) if len(a) > 5 else 160.0)
