"""dynexec 00 - the audit's own engines against oprdyn, before any variant is trusted.

  A. oprdyn.run_dyn (paper configuration, 'now' costs) reproduces the author's numbers;
  B. sim() (numba bar loop) == oprdyn trade by trade, fills compared with exact equality, also with slippage;
  C. ref_run() (plain Python, one decision per mark on dense matrices) == sim() for every switch used by the audit;
  D. the late fills are also rebuilt by post-processing oprdyn's own trade list with the raw minute bars.

    python3 tools/research/audit/dynexec_00_parity.py
"""
import time

import numpy as np

import dynexec_engine as E

t0 = time.time()
ctx = E.Ctx()
print(f"US100 {ctx.days[0].date()} .. {ctx.days[-1].date()}  cost model {ctx.dn.cost_model}")

# ---- A
base = ctx.oprdyn()
print("\nA. oprdyn, paper configuration")
print(E.table([ctx.row("oprdyn baseline", base)]))
print("   exit reasons:", base["reason"].value_counts().sort_index().to_dict())

# ---- B
print("\nB. sim() against oprdyn (exact equality of every field and of both fill prices)")
mine = ctx.run()
print("   default            :", E.same_trades(base, mine))
for sb in (0.25, 0.5, 1.0):
    print(f"   slip_bps={sb:<4}      :", E.same_trades(ctx.oprdyn(slip_bps=sb), ctx.run(slip_bps=sb)))
for name, m in ctx.masks.items():
    print(f"   {name:6} mask alone  :", E.same_trades(ctx.oprdyn(mask=m), ctx.run(mask=m)))

# ---- C
print("\nC. ref_run() against sim()  (tolerance 1e-9 on the prices: the averages are summed in another order)")
dense = {"open": E.Dense(ctx, "open"), "max5": E.Dense(ctx, "max5"), "max5o": E.Dense(ctx, "max5o")}
cases = [
    ("default", {}),
    ("delay 1, close on time", dict(delay=1)),
    ("delay 2, close on time", dict(delay=2)),
    ("delay 1, close late too", dict(delay=1, delay_flat=1)),
    ("delay 2, close late too", dict(delay=2, delay_flat=1)),
    ("average M5 (H+L+C)/3", dict(avg_mode=1)),
    ("average M5 closes", dict(avg_mode=2)),
    ("average M1 closes", dict(avg_mode=3)),
    ("worst of first 15 s", dict(fill_mode=1)),
    ("slippage 0.5 bp", dict(slip_bps=0.5)),
    ("EA marks (first bar of M5)", dict(mark_mode=1)),
    ("EA marks + band of M-1", dict(mark_mode=1, band_mode=1)),
    ("EA marks + M5 avg + delay 1", dict(mark_mode=1, band_mode=1, avg_mode=1, delay=1, delay_flat=1)),
]
allok = True
for label, kw in cases:
    a = ctx.run(**kw)
    b = E.ref_run(ctx, dense["open"], **kw)
    ok, txt = E.same_trades(a, b, tol=1e-9)
    allok &= ok
    print(f"   {label:30}: {'OK ' if ok else 'DIFF'} {txt}")
for sp in ("max5o", "max5"):
    a = ctx.run(spread=sp)
    b = E.ref_run(ctx, dense[sp])
    ok, txt = E.same_trades(a, b, tol=1e-9)
    allok &= ok
    print(f"   {'spread ' + sp:30}: {'OK ' if ok else 'DIFF'} {txt}")
print("   all identical:", allok)

# ---- D
print("\nD. late fills rebuilt from oprdyn's trade list (first bar of the day at or after the minute + k)")
v5 = ctx.view(E.VIEW_END)
v0 = ctx.view()
sp5 = ctx.spread("open", E.VIEW_END)


def late(tr, k, close_too):
    """entry / trailing-exit fills moved to the first bar >= minute + k; the session close too when close_too."""
    out = tr.copy()
    fin = np.empty(len(tr)); fout = np.empty(len(tr)); n_drop = 0
    keep = np.ones(len(tr), bool)
    for j, r in enumerate(tr.itertuples()):
        d = r.day_idx
        a, b = v5["i0"][d], v5["i1"][d]
        mod = v5["mod"][a:b]
        lim = b if close_too else a + int(np.searchsorted(mod, E.SESS_END))
        flat = min(E.FLAT, int(ctx.dn.flatcap[d])) + (k if close_too else 0)
        ie = a + int(np.searchsorted(mod, r.entry_min + k))
        if r.reason == 4:
            ix = a + int(np.searchsorted(mod, r.exit_min + k))
            if ix >= lim or v5["mod"][ix] >= flat:               # the late exit runs into the session close
                ix = a + int(np.searchsorted(mod, flat))
        else:
            ix = a + int(np.searchsorted(mod, flat))
        if ie >= lim or v5["mod"][ie] >= flat:
            keep[j] = False; n_drop += 1
            continue
        fin[j] = v5["o"][ie] + sp5[ie] if r.dir == 1 else v5["o"][ie]
        if ix >= lim:                                           # no bar at the close: last bar of the view
            il = lim - 1
            fout[j] = v5["c"][il] if r.dir == 1 else v5["c"][il] + v5["sc"][il]
        else:
            fout[j] = v5["o"][ix] if r.dir == 1 else v5["o"][ix] + sp5[ix]
    out["fill"] = fin; out["exit"] = fout
    out = out[keep]
    out["ret"] = out["dir"] * (out["exit"] - out["fill"]) / out["fill"]
    return out, n_drop


for k in (1, 2):
    for close_too in (0, 1):
        pp, nd = late(base, k, close_too)
        en = ctx.run(delay=k, delay_flat=close_too)
        diff = float(np.max(np.abs(pp["ret"].values - en["ret"].values))) if len(pp) == len(en) else float("nan")
        print(f"   delay {k}, close {'late' if close_too else 'on time'}: post-processing {len(pp)} trades (dropped {nd}), engine {len(en)}"
              f" trades, max |ret difference| {diff:.3g}")
print(f"\n{time.time() - t0:.1f} s")

# ---- E. the 5-minute spread maximum against a brute-force computation on random bars
print("\nE. window_max (spread of the 5 minutes around a bar) against brute force")
rng = np.random.default_rng(7)
d = ctx.dn
pick = rng.integers(0, len(d.ts), 4000)
full_o = E.window_max(d.ts, d.so, 120)
allsp = np.maximum(np.maximum(d.so, d.sh), np.maximum(d.sl, d.sc))
full_a = E.window_max(d.ts, allsp, 120)
bad = 0
for i in pick:
    w = np.arange(max(0, i - 6), min(len(d.ts), i + 7))          # bars are at least 60 s apart: 6 neighbours are enough
    w = w[(d.ts[w] >= d.ts[i] - 120) & (d.ts[w] <= d.ts[i] + 120)]
    bad += int(full_o[i] != d.so[w].max()) + int(full_a[i] != allsp[w].max())
print(f"   {len(pick)} random bars, mismatches: {bad}; bars in the window: 5 on {100 * np.mean([((d.ts >= d.ts[i] - 120) & (d.ts <= d.ts[i] + 120))[max(0, i - 6):i + 7].sum() == 5 for i in pick[:500]]):.1f} % of a sample")

# ---- F. oprdyn's protective stop re-derived bar by bar from the trade list
print("\nF. oprdyn stop_dist: every stopped trade and every non-stopped trade re-checked against the minute bars")
S = ctx.S
v = ctx.view()
for K in (0.5, 1.0, 2.0):
    tr = ctx.oprdyn(stop_dist=K * ctx.dvol * S.O)
    out_idx = np.searchsorted(v["ts"], tr["exit_ts"].values)
    stop = tr["fill"].values - tr["dir"].values * K * ctx.dvol[tr["day_idx"].values] * S.O[tr["day_idx"].values]
    wrong = 0; early = 0; fillbad = 0
    for j, r in enumerate(tr.itertuples()):
        a, b = r.in_idx, out_idx[j]
        if r.dir == 1:
            hit = v["l"][a:b + 1] <= stop[j]
        else:
            hit = v["h"][a:b + 1] + v["sh"][a:b + 1] >= stop[j]
        if r.reason == 1:
            first = int(np.argmax(hit)) if hit.any() else -1
            wrong += int(first != b - a)                         # the stop must trigger on the exit bar and not before
            ob = v["o"][b]
            exp = (stop[j] if ob > stop[j] else ob) if r.dir == 1 else (stop[j] if ob + v["so"][b] < stop[j] else ob + v["so"][b])
            fillbad += int(abs(exp - r.exit) > 1e-9)
        else:
            # a trade closed by the rules: no bar before the exit bar may have touched the stop
            early += int(hit[:-1].any())
    print(f"   K={K}: {len(tr)} trades, {int((tr['reason'] == 1).sum())} stops; stops not on the first touching bar: {wrong}; "
          f"stop fills different from 'level, or open beyond it': {fillbad}; rule exits that had touched the stop earlier: {early}")
