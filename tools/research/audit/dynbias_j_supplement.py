"""j. Supplement: the remaining numbers quoted by the audit, reproducible from this folder (US100, 'now' 0.50 bp).

  1. incomplete sessions (more than 5 missing minutes): by year, against the cleaner days; the largest trades on them;
  2. structure of the holes: which minutes are missing, which decision marks have no bar;
  3. recorded spread by quarter in index points and in basis points (what the 0.50 bp target is compared with);
  4. continuation in the minute that follows a breakout close, by offset inside the half hour and by mark;
     the same for the engine's own entries.

usage: dynbias_j_supplement.py
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L, Dn = B.L, B.Dn


def hh(m):
    return f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def main():
    E = B.engine("now")
    d, dn, S, tr, ub, lb = E["d"], E["dn"], E["S"], E["tr"], E["ub"], E["lb"]
    v = S.v; days = d.days; fc = d.flatcap
    nb = v["i1"] - v["i0"]
    exp_n = np.where(fc < 10 ** 5, 210, 390)
    missing = exp_n - np.minimum(nb, exp_n)
    per = S.ok & (days >= np.datetime64(B.START)) & (days < np.datetime64(B.END))
    yr_d = pd.DatetimeIndex(days.astype("datetime64[ns]")).year.values
    lev = B.exposure(S)

    # ------------------------------------------------------------------------------------------------ 1. incomplete days
    t = tr.copy()
    t["miss"] = missing[t.day_idx.values]; t["yr"] = pd.DatetimeIndex(t.date).year
    t["bp"] = t.ret * 1e4; t["w"] = t.ret * lev[t.day_idx.values] * 100
    print("1. Sessions with more than 5 missing minutes ('incomplete') against the others, 2013-2023")
    print(f"   incomplete traded days by year: {pd.Series(yr_d[per & (missing > 5)]).value_counts().sort_index().to_dict()} "
          f"(total {int((per & (missing > 5)).sum())} of {int(per.sum())})")
    print("   year   cleaner days: trades  avg bp  sum of exposure-weighted returns %   |   incomplete days: trades  avg bp  sum %")
    for y in range(2013, 2024):
        a = t[(t.yr == y) & (t.miss <= 5)]; b = t[(t.yr == y) & (t.miss > 5)]
        print(f"   {y}   {len(a):20d}  {a.bp.mean():+6.2f}  {a.w.sum():+34.2f}   |   {len(b):23d}  {(b.bp.mean() if len(b) else float('nan')):+6.2f}  {b.w.sum():+5.2f}")
    for name, m in (("DESIGN", t.yr < 2020), ("VALID", t.yr >= 2020), ("2013-2023", t.yr > 0)):
        a = t[m & (t.miss <= 5)]; b = t[m & (t.miss > 5)]
        print(f"   {name:9s} cleaner days: {len(a)} trades, {a.bp.mean():+.2f} bp, sum {a.w.sum():+.1f}% | incomplete days: {len(b)} trades, {b.bp.mean():+.2f} bp "
              f"(se {b.bp.std(ddof=1) / np.sqrt(len(b)):.2f}, median {b.bp.median():+.2f}), sum {b.w.sum():+.1f}% = {b.w.sum() / (a.w.sum() + b.w.sum()) * 100:.0f}% of the period")
    inc = t[t.miss > 5]
    print("   the 8 largest contributions of incomplete days (exposure-weighted, % of equity):")
    for r in inc.sort_values("w", ascending=False).head(8).itertuples():
        print(f"      {str(r.date)[:10]} dir {int(r.dir):+d} {hh(r.entry_min)} -> {hh(r.exit_min)} {L.REASONS[int(r.reason)]:8s} {r.bp:+8.1f} bp  {r.w:+5.2f}%  ({int(r.miss)} minutes missing)")
    cnt = 0; tot = 0.0
    for r in inc.itertuples():
        a, b = v["i0"][r.day_idx], v["i1"][r.day_idx]
        mins = set(v["mod"][a:b].tolist())
        if any(M not in mins for M in B.MARKS if r.entry_min < M < r.exit_min):
            cnt += 1; tot += r.bp
    print(f"   trades of incomplete days held across a mark that has no bar (no exit decision possible there): {cnt}, average {tot / max(cnt, 1):+.1f} bp")

    # ------------------------------------------------------------------------------------------------ 2. holes
    print("\n2. Structure of the holes on the incomplete traded days")
    runs_all = Counter(); marks_missing = Counter()
    for k in np.flatnonzero(per & (missing > 5)):
        a, b = v["i0"][k], v["i1"][k]
        last = 959 if fc[k] > 10 ** 5 else 779
        miss = np.setdiff1d(np.arange(570, last + 1), v["mod"][a:b])
        if len(miss):
            s = p = miss[0]
            for m in miss[1:]:
                if m != p + 1:
                    if p - s + 1 >= 5:
                        runs_all[(hh(s), hh(p))] += 1
                    s = m
                p = m
            if p - s + 1 >= 5:
                runs_all[(hh(s), hh(p))] += 1
        for M in B.MARKS:
            if M in miss and M < min(959, fc[k]):
                marks_missing[hh(M)] += 1
    print(f"   most frequent holes of 5 minutes or more (from, to) -> days: {runs_all.most_common(6)}")
    print(f"   decision marks without a bar on those days: {dict(sorted(marks_missing.items()))}")

    # ------------------------------------------------------------------------------------------------ 3. spread
    print("\n3. Recorded spread of the cash session (NYSE sessions), median by period: index points, basis points, price")
    sess = (d.mod >= 570) & (d.mod < 960) & np.repeat(d.flatcap > 0, d.i1 - d.i0)
    dd = pd.DatetimeIndex(d.bar_day[sess].astype("datetime64[ns]"))
    q = pd.DataFrame({"y": dd.year, "pts": d.sc[sess], "bps": d.sc[sess] / d.c[sess] * 1e4, "px": d.c[sess]})
    g = q.groupby("y").median()
    for y in range(2013, 2024):
        print(f"   {y}: {g.pts[y]:6.3f} points  {g.bps[y]:6.3f} bp  price {g.px[y]:9.1f}")
    mk = sess & np.isin(d.mod, B.MARKS)
    dm = pd.DatetimeIndex(d.bar_day[mk].astype("datetime64[ns]"))
    for y in (2021, 2022, 2023):
        s = (d.so[mk] / d.o[mk] * 1e4)[dm.year == y]
        print(f"   {y}: recorded spread at the OPEN of the 12 mark bars (what a market order of the strategy meets): median {np.median(s):.3f} bp, mean {s.mean():.3f} bp")
    last2 = q[q.y >= 2022]
    print(f"   2022-2023: median {last2.pts.median():.3f} points = {last2.bps.median():.3f} bp; a 0.50 bp spread at the same price would be {0.5e-4 * last2.px.median():.2f} points")

    # ------------------------------------------------------------------------------------------------ 4. continuation
    print("\n4. Minute that follows a breakout close (close of minute M-1 beyond a band): move open(M) -> open(M+1) in the breakout direction, bp")
    c = v["c"]; o = v["o"]; ts = v["ts"]; mod = v["mod"]
    a_of = np.repeat(v["i0"], v["i1"] - v["i0"]); b_of = np.repeat(v["i1"], v["i1"] - v["i0"])
    idx = np.arange(1, len(c) - 1)
    idx = idx[(idx > a_of[idx]) & (idx + 1 < b_of[idx]) & (ts[idx + 1] - ts[idx] == 60) & (ts[idx] - ts[idx - 1] == 60) & (ts[idx] >= pd.Timestamp(B.START).timestamp())]
    sgn = np.where(c[idx - 1] > ub[idx - 1], 1.0, np.where(c[idx - 1] < lb[idx - 1], -1.0, 0.0))
    mv = sgn * (o[idx + 1] - o[idx]) / o[idx] * 1e4
    off = mod[idx] % 30
    rows = []
    for k in range(30):
        m = (sgn != 0) & (off == k)
        rows.append((k, int(m.sum()), float(mv[m].mean()), float(mv[m].std(ddof=1) / np.sqrt(m.sum()))))
    print("   offset inside the half hour: mean (standard error)")
    for s in range(0, 30, 6):
        print("      " + "   ".join(f"{k:2d}: {a:+.3f} ({e:.3f})" for k, n, a, e in rows[s:s + 6]))
    others = [a for k, n, a, e in rows if k != 0]
    print(f"   offset 0 (the strategy's marks): {rows[0][2]:+.3f} (se {rows[0][3]:.3f}, n={rows[0][1]}); the other 29 offsets: from {min(others):+.3f} to {max(others):+.3f}, mean {np.mean(others):+.3f}")
    print("   by mark (all breakout closes, traded or not) | the engine's own entries at that mark: first minute after the fill, net trade")
    in_i = tr.in_idx.values; dirv = tr["dir"].values
    nxt = np.minimum(in_i + 1, b_of[in_i] - 1)
    fm = dirv * (o[nxt] - o[in_i]) / o[in_i] * 1e4
    for M in B.MARKS:
        m = (sgn != 0) & (mod[idx] == M)
        e = tr.entry_min.values == M
        print(f"      {hh(M)}  n={int(m.sum()):4d}  {mv[m].mean():+.3f} (se {mv[m].std(ddof=1) / np.sqrt(m.sum()):.3f})   |   n={int(e.sum()):4d}  {fm[e].mean():+.3f} (se {fm[e].std(ddof=1) / np.sqrt(e.sum()):.3f})   net {tr.ret.values[e].mean() * 1e4:+6.2f} bp")
    nx2 = np.minimum(in_i + 2, b_of[in_i] - 1)
    fm2 = dirv * (o[nx2] - o[nxt]) / o[nxt] * 1e4
    print(f"   engine entries: first minute mean {fm.mean():+.3f} (se {fm.std(ddof=1) / np.sqrt(len(fm)):.3f}), median {np.median(fm):+.3f}, positive on {np.mean(fm > 0) * 100:.1f}%, negative on {np.mean(fm < 0) * 100:.1f}%; "
          f"second minute {fm2.mean():+.3f} (se {fm2.std(ddof=1) / np.sqrt(len(fm2)):.3f})")


if __name__ == "__main__":
    main()
