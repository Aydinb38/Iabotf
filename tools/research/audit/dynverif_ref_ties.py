#!/usr/bin/env python3
"""
dynverif_ref_ties.py -- direct test of the tie rules of the audited engine (F9), independent of the auditor's
scenarios.  The real US100 file never produces an exact tie, so the rules can only be shown on built data.

One real, complete session (day D) is replaced by constant prices K (o = h = l = c = K, spread 1.0 point) and the
bands handed to run_dyn are set by hand for that day.  With all typical prices equal to K the anchored average is
exactly K (K is an integer, so every sum is exact).  The expected trades are written down from the specification
(strict inequalities, exit before entry), not from the engine:

  A0  c == A at every mark, c > UB                                -> no trade
  A1  09:59 bar closes at K+1 (typical price kept at K)           -> long 10:00 at K+1 (bid + spread); afterwards
      c == A and c > UB at every mark: a tie is not an exit       -> flat exit 15:59 at K (bid)
  A2  as A1, UB of the 10:29 bar == c exactly                     -> still no exit (c < UB is false)
  A3  as A1, UB of the 10:29 bar = c + 0.5                        -> exit 10:30 at K
  A4  as A1, 10:29 bar closes at K-0.25 (typical price K)         -> exit 10:30 at K (c < A)
  A5  as A1 but UB of the 09:59 bar == its close K+1              -> no entry (c > UB is false)
  B0..B5 the same for shorts (LB above the price)
  R   long from A1; the 10:29 bar closes at K-3 with UB = K-1 and LB = K-2: exit of the long and short entry on the
      same 10:30 bar (both at the bid K); the short is closed at 11:00 at the ask

Run from the repository root:  python3 tools/research/audit/dynverif_ref_ties.py
Reads data/idx_dv only.
"""
from __future__ import annotations

import copy
import time

import numpy as np

from dynverif_ref_frozen import L, Dn, IDX_DV

KW = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
DAY = "2019-06-12"
K = 7500.0
SPR = 1.0
T0 = time.time()


def main():
    d = L.load("US100", idx_dir=IDX_DV)
    day = int(np.flatnonzero(d.days == np.datetime64(DAY))[0])
    g = np.flatnonzero((d.bar_day == np.datetime64(DAY)) & (d.mod >= 570) & (d.mod < 960))
    assert len(g) == 390 and d.flatcap[day] > 959, "day D must be a complete, normal session"
    col = {int(m): int(i) for m, i in zip(d.mod[g], g)}             # minute of the day -> global bar index

    def build(edits):
        """edits: {minute: dict(c=, h=, l=)} applied on top of the constant day"""
        a = {k: getattr(d, k).copy() for k in ("o", "h", "l", "c", "so", "sh", "sl", "sc")}
        for k in ("o", "h", "l", "c"):
            a[k][g] = K
        for k in ("so", "sh", "sl", "sc"):
            a[k][g] = SPR
        for m, e in edits.items():
            for k, v in e.items():
                a[k][col[m]] = v
            i = col[m]
            assert (a["h"][i] + a["l"][i] + a["c"][i]) / 3.0 == K, "typical price must stay exactly K"
        out = copy.copy(d)
        out._views = {}
        for k, v in a.items():
            setattr(out, k, np.ascontiguousarray(v))
        return out

    def run(edits, ub_default, lb_default, ub_at=None, lb_at=None):
        dd = build(edits)
        S = Dn.Session(dd)
        ub, lb = S.noise_bands(14, 1.0)
        ub = ub.copy()
        lb = lb.copy()
        a, b = int(S.v["i0"][day]), int(S.v["i1"][day])
        assert b - a == 390
        ub[a:b] = ub_default
        lb[a:b] = lb_default
        for m, v in (ub_at or {}).items():
            ub[a + m - 570] = v
        for m, v in (lb_at or {}).items():
            lb[a + m - 570] = v
        tr = Dn.run_dyn(S, ub, lb, days_mask=dd.subset("2013-01-01", "2024-01-01"), **KW)
        t = tr[tr["day_idx"] == day]
        return [(int(r.dir), int(r.entry_min), int(r.exit_min), float(r.fill), float(r.exit), int(r.reason)) for r in t.itertuples(index=False)]

    up = {599: dict(c=K + 1, h=K + 1, l=K - 2)}            # close above, typical price unchanged
    dn = {599: dict(c=K - 1, l=K - 1, h=K + 2)}
    cases = [
        # name, edits, ub default, lb default, ub overrides, lb overrides, expected trades
        ("A0 long side, c == A everywhere", {}, K - 1, K - 100, None, None, []),
        ("A1 entry c > A, then ties c == A hold the position", up, K - 1, K - 100, None, None, [(1, 600, 959, K + SPR, K, 3)]),
        ("A2 as A1 with UB(10:29) == c", up, K - 1, K - 100, {629: K}, None, [(1, 600, 959, K + SPR, K, 3)]),
        ("A3 as A1 with UB(10:29) = c + 0.5", up, K - 1, K - 100, {629: K + 0.5}, None, [(1, 600, 630, K + SPR, K, 4)]),
        ("A4 as A1 with c(10:29) = A - 0.25", {**up, 629: dict(c=K - 0.25, h=K + 0.25, l=K)}, K - 1, K - 100, None, None, [(1, 600, 630, K + SPR, K, 4)]),
        ("A5 as A1 with UB(09:59) == c", up, K - 1, K - 100, {599: K + 1}, None, []),
        ("B0 short side, c == A everywhere", {}, K + 100, K + 1, None, None, []),
        ("B1 entry c < A, then ties c == A hold the position", dn, K + 100, K + 1, None, None, [(-1, 600, 959, K, K + SPR, 3)]),
        ("B2 as B1 with LB(10:29) == c", dn, K + 100, K + 1, None, {629: K}, [(-1, 600, 959, K, K + SPR, 3)]),
        ("B3 as B1 with LB(10:29) = c - 0.5", dn, K + 100, K + 1, None, {629: K - 0.5}, [(-1, 600, 630, K, K + SPR, 4)]),
        ("B4 as B1 with c(10:29) = A + 0.25", {**dn, 629: dict(c=K + 0.25, l=K - 0.25, h=K)}, K + 100, K + 1, None, None, [(-1, 600, 630, K, K + SPR, 4)]),
        ("B5 as B1 with LB(09:59) == c", dn, K + 100, K + 1, None, {599: K - 1}, []),
        ("R  exit of the long and short entry on the same 10:30 bar", {**up, 629: dict(c=K - 3, h=K + 3, l=K)}, K - 1, K - 100, None, {629: K - 2},
         [(1, 600, 630, K + SPR, K, 4), (-1, 630, 660, K, K + SPR, 4)]),
    ]
    ok_all = True
    for name, edits, ubd, lbd, uo, lo, exp in cases:
        got = run(edits, ubd, lbd, uo, lo)
        ok = got == exp
        ok_all &= ok
        print(f"{name:<58s} engine {got} | expected {exp} | {'OK' if ok else 'DIFFERENT'}")
    print(f"\nall {len(cases)} cases as expected from the specification: {ok_all}")
    print(f"total run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
