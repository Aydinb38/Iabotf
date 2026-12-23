"""pess=1 ("worst-case intrabar path for the open position / the entry of the bar") is NOT worst-case on the bar of an
entry made on the OPEN TICK, and for a mode 0 gap entry it is even the BEST case.

oprlib chooses the path before the open tick (lines 188-198):
  * modes 1 / 2 (market order at the open) and mode 3 fills at the open: the position does not exist yet, so the entry
    bar keeps the default "nearest extreme first" path;
  * mode 0, open beyond the boundary (gap): the bar is "flat with H >= EL and the long side armed" -> HIGH first, i.e.
    the favourable extreme of the long that has just been opened is visited before its stop.
The code follows the SPEC sentence literally, so this is a weakness of the SPEC / of the stress test, not a divergence.

Part 1: two synthetic days.  Part 2: size of the effect on real data, against the reference run with the path chosen
after the open tick (a position opened on the open tick is treated like any open position).

    python3 tools/research/audit/ref_repro_pess_entry_bar.py      -> exit code 1 while pess=1 beats pess=0 on part 1
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import oprlib as L  # noqa: E402
import ref_sim as RS  # noqa: E402
import test_oprlib as T  # noqa: E402  (synthetic-day helpers)

# ---- part 1a: mode 0, the first bar after the range opens above the range high 105 (gap) -------------------------------
# long at the ask 107, stop 95, D 12, TP (1 R) 119. Bar O 106 H 120 L 94: the low is nearer -> default path: stop first.
d = T.mk([(585, 106, 120, 94, 100)] + T.flat(586, 960, 100))
r0 = L.run(d, mode=0, tp_R=1.0, pess=0).iloc[0]
r1 = L.run(d, mode=0, tp_R=1.0, pess=1).iloc[0]
w = RS.run_ref(d, mode=0, tp_R=1.0, pess=1, opts=dict(pess_before_open_tick=False))[0]
print("mode 0 gap entry, bar O 106 H 120 L 94 (stop 95, TP 119):")
print("   oprlib pess=0: R %+.2f (reason %d)   oprlib pess=1: R %+.2f (reason %d)   worst case: R %+.2f" %
      (r0.R, r0.reason, r1.R, r1.reason, w["R"]))
anti = r1.R > r0.R

# ---- part 1b: mode 1, market buy at the open of 09:50 (107.5), stop 95, D 12.5, TP (0.5 R) 113.75 ----------------------
# entry bar O 106.5 H 114 L 94: the high is nearer -> TP first with pess=0 AND with pess=1, although the low is beyond the stop
d = T.mk([(585, 104, 107, 103.5, 106)] + T.flat(586, 590, 106) + [(590, 106.5, 114, 94, 100)] + T.flat(591, 960, 100))
r0 = L.run(d, mode=1, ctf=5, tp_R=0.5, pess=0).iloc[0]
r1 = L.run(d, mode=1, ctf=5, tp_R=0.5, pess=1).iloc[0]
w = RS.run_ref(d, mode=1, ctf=5, tp_R=0.5, pess=1, opts=dict(pess_before_open_tick=False))[0]
print("mode 1 entry bar O 106.5 H 114 L 94 (stop 95, TP 113.75):")
print("   oprlib pess=0: R %+.2f (reason %d)   oprlib pess=1: R %+.2f (reason %d)   worst case: R %+.2f" %
      (r0.R, r0.reason, r1.R, r1.reason, w["R"]))
not_worst = r1.R > w["R"]

# ---- part 2: real data ---------------------------------------------------------------------------------------------
if "--quick" not in sys.argv:
    data = L.load("US100")
    mask = data.subset("2016-01-01", "2026-01-01")
    base = dict(or_start=570, flat_time=955, last_entry=720)
    cfgs = [
        dict(mode=1, ctf=5, stop_mode=1, stop_k=0.25, tp_R=1.0),
        dict(mode=1, ctf=1, stop_mode=1, stop_k=0.15, tp_R=1.0, max_trades=3, same_dir=1),
        dict(mode=2, or_len=5, stop_mode=1, stop_k=0.5, tp_R=1.0),
        dict(mode=2, or_len=5, stop_mode=2, stop_k=0.05, tp_R=2.0, be_R=1.0),
        dict(mode=3, ctf=5, stop_mode=1, stop_k=0.25, tp_R=1.0),
        dict(mode=0, stop_mode=1, stop_k=0.15, tp_R=1.0, max_trades=3, same_dir=1),
    ]
    print("\nUS100 2016-2025: sum of R (number of trades)")
    print("   %-78s %16s %16s %22s" % ("configuration", "oprlib pess=0", "oprlib pess=1", "path after open tick"))
    for c in cfgs:
        p = dict(base, **c)
        a = L.run(data, mask, pess=0, **p)
        b = L.run(data, mask, pess=1, **p)
        w = RS.run_ref(data, days_mask=mask, pess=1, opts=dict(pess_before_open_tick=False), **p)
        chg = sum(1 for x, y in zip(b.itertuples(), w) if abs(x.R - y["R"]) > 1e-9) if len(b) == len(w) else -1
        print("   %-78s %+9.2f (%4d) %+9.2f (%4d) %+9.2f (%4d) %s" %
              (c, a.R.sum(), len(a), b.R.sum(), len(b), sum(t["R"] for t in w), len(w),
               "%d trades differ" % chg if chg >= 0 else "trade lists differ"))

print("\npess=1 better than pess=0 on the gap bar: %s ; pess=1 above the worst case on the mode 1 entry bar: %s" % (anti, not_worst))
sys.exit(1 if (anti or not_worst) else 0)
