"""BUG (oprlib._simulate, lines 175-184): in mode 3 (limit on the retest) the parameter `direction` is ignored.

The signal is turned into a pending limit and reset to 0 (`lim_dir = sig ... sig = 0`, lines 175-178) BEFORE the
direction filter runs (`if dirf != 0 and sig != dirf: sig = 0`, lines 183-184), so the filter never sees it.
SPEC: "Direction filter: a signal is dropped if direction != 0 and signal != direction" (the mode 3 limit is armed BY
the signal). Effect: a long-only / short-only mode 3 run is silently the two-sided run.

    python3 tools/research/audit/ref_repro_mode3_direction.py      -> exit code 1 while the bug is present
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import oprlib as L  # noqa: E402
import ref_sim as RS  # noqa: E402
import test_oprlib as T  # noqa: E402  (only its synthetic-day helpers mk / flat)

bug = False

# 1. the retest scenario of test_oprlib.test_retest_limit_entry: M5 close above the range, pull-back to the range high
#    -> a LONG. With direction=-1 (short only) nothing may be opened.
d = T.mk([(585, 104, 107, 103.5, 106.5)] + T.flat(586, 590, 106.5) + [(590, 106.5, 106.5, 104.5, 105.5)]
         + T.flat(591, 955, 105.5) + [(955, 111, 111, 111, 111)])
lib = L.run(d, mode=3, ctf=5, direction=-1)
ref = RS.run_ref(d, mode=3, ctf=5, direction=-1)
print("synthetic day, mode=3, direction=-1 (short only):")
print("   oprlib   : %d trade(s) %s" % (len(lib), lib[["dir", "entry_min", "fill", "R"]].to_dict("records")))
print("   reference: %d trade(s)" % len(ref))
bug |= len(lib) != len(ref)

# 2. real data
data = L.load("US100")
mask = data.subset("2019-01-01", "2021-01-01")
base = dict(mode=3, ctf=5, or_start=570, flat_time=955, last_entry=720)
print("\nUS100 2019-2020, mode=3 ctf=5:")
print("   %-12s %-28s %-28s" % ("direction", "oprlib  n (long/short) sumR", "reference  n (long/short) sumR"))
for direction in (0, 1, -1):
    a = L.run(data, mask, direction=direction, **base)
    b = RS.run_ref(data, days_mask=mask, direction=direction, **base)
    bl = sum(1 for t in b if t["dir"] == 1)
    print("   %-12d %4d (%3d/%3d) %+8.2f        %4d (%3d/%3d) %+8.2f" %
          (direction, len(a), (a.dir == 1).sum(), (a.dir == -1).sum(), a.R.sum(), len(b), bl, len(b) - bl, sum(t["R"] for t in b)))
    if direction != 0:
        wrong = int((a.dir != direction).sum())
        bug |= wrong > 0
        print("   %12s -> oprlib opened %d trades AGAINST the requested direction" % ("", wrong))

print("\nBUG PRESENT" if bug else "\nnot reproduced (fixed)")
sys.exit(1 if bug else 0)
