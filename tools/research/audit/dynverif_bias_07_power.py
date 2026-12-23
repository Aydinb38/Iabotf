"""How sharp is the comparison "engine == independent implementation, trade for trade" as a look-ahead detector?

The truncation tests (the auditor's and mine) see a leak of the anchored average only at the few pivots where that
average decides something. This script measures the other proof: my implementation computes every decision input
strictly from bar M-1; here the same implementation is given a deliberate look-ahead and the number of trades that
change is counted. If a leak moves many trades, the exact equality found in dynverif_bias_01_replay.py /
dynverif_bias_04_variants.py excludes it.

Leaks planted in MY implementation (the engine is not touched; it is only run to be compared):
  avg_incl_M   : the anchored average includes the high / low / close of the execution bar M;
  avg_hl_M     : the anchored average includes the high and low of bar M (close of M-1), the auditor's control;
  close_M      : the decision reads the close of bar M instead of bar M-1;
  bands_M      : the bands of bar M instead of bar M-1 (known in advance: a deviation from the spec, not a look-ahead).

usage: dynverif_bias_07_power.py <orig|cur>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V
import dynverif_bias_mine as MM

OPEN, N = 570, 390


def simulate(m, leak=None, start="2013-01-01", end="2024-01-01"):
    lo, hi = np.datetime64(start), np.datetime64(end)
    marks = list(range(600 - OPEN, N, 30))
    o, h, l, c = m.M["o"], m.M["h"], m.M["l"], m.M["c"]
    out = []
    for d in np.flatnonzero(m.ok & (m.date >= lo) & (m.date < hi)):
        ex = m.ex[d]; flat = int(m.flat[d]); pb = m.prev_bar[d]
        # running sums of the typical price over the existing bars
        tp = np.where(ex, (h[d] + l[d] + c[d]) / 3.0, 0.0); cs = np.cumsum(tp); cn = np.cumsum(ex)
        pos = 0; cur = None
        for mk in marks:
            if mk >= flat:
                break
            if not ex[mk]:
                continue
            q = pb[mk]
            if q < 0:
                continue
            cc = c[d, q]; u = m.ub[d, q]; lw = m.lb[d, q]; a = cs[q] / cn[q]
            if leak == "avg_incl_M":
                a = cs[mk] / cn[mk]
            elif leak == "avg_hl_M":
                a = (cs[q] - tp[q] + (h[d, mk] + l[d, mk] + c[d, q]) / 3.0) / cn[q]
            elif leak == "close_M":
                cc = c[d, mk]
            elif leak == "bands_M":
                u = m.ub[d, mk]; lw = m.lb[d, mk]
            bid = o[d, mk]; ask = bid + m.SO[d, mk]
            if pos == 1 and (cc < u or cc < a):
                cur.update(exit_min=mk + OPEN, exit=bid, reason=4); out.append(cur); pos = 0
            elif pos == -1 and (cc > lw or cc > a):
                cur.update(exit_min=mk + OPEN, exit=ask, reason=4); out.append(cur); pos = 0
            if pos == 0 and u == u and lw == lw:
                e = 1 if (cc > u and cc > a) else -1 if (cc < lw and cc < a) else 0
                if e:
                    pos = e
                    cur = dict(day=int(d), date=m.date[d], dir=e, entry_min=mk + OPEN, fill=ask if e == 1 else bid, entry_ts=int(m.TS[d, mk]))
        if pos != 0:
            later = np.flatnonzero(ex[flat:])
            if len(later):
                x = flat + int(later[0]); px = o[d, x] if pos == 1 else o[d, x] + m.SO[d, x]; rs = 3
            else:
                x = int(np.flatnonzero(ex)[-1]); px = c[d, x] if pos == 1 else c[d, x] + m.SC[d, x]; rs = 5
            cur.update(exit_min=x + OPEN, exit=px, reason=rs); out.append(cur)
    t = pd.DataFrame(out)
    t["ret"] = t["dir"] * (t["exit"] - t["fill"]) / t["fill"]
    return t


def stat(m, t, per):
    lo, hi = np.datetime64(per[0]), np.datetime64(per[1])
    sel = m.ok & (m.date >= lo) & (m.date < hi)
    tt = t[sel[t["day"].values]]
    r = np.zeros(len(m.days)); np.add.at(r, tt["day"].values, tt["ret"].values * m.expo[tt["day"].values])
    x = r[sel]
    return len(tt), float(tt["ret"].mean() * 1e4), float(x.mean() / x.std(ddof=1) * np.sqrt(252))


def main(state):
    L, Dn = V.engines(state)
    print(V.stamp(state))
    E = V.author_run(L, Dn, "now", 0.50)
    te = E["tr"]
    df = V.raw_df()
    m = MM.Mine(df, state=state, target_bps=0.5, cost="now")
    key = lambda t_: set(zip(t_["entry_ts"].values.tolist() if "entry_ts" in t_ else [], t_["dir"].values.astype(int).tolist(), t_["exit_min"].values.astype(int).tolist(), np.round(t_["exit"].values, 9).tolist()))
    ke = key(te)
    print(f"[{state}] engine: {len(te)} trades")
    print("   my implementation with ...            trades   identical to an engine trade   engine trades not reproduced   DESIGN bp / Sharpe   VALID bp / Sharpe")
    for leak in (None, "avg_incl_M", "avg_hl_M", "close_M", "bands_M"):
        t = simulate(m, leak)
        k = key(t)
        a, b = stat(m, t, V.DESIGN), stat(m, t, V.VALID)
        print(f"   {str(leak or 'no leak (the specification)'):36s} {len(t):6d}   {len(k & ke):26d}   {len(ke - k):27d}   {a[1]:+7.2f} / {a[2]:5.2f}      {b[1]:+7.2f} / {b[2]:5.2f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "orig")
