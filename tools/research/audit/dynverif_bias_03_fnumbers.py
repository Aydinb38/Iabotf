"""Independent re-derivation of the numbers behind findings f1 .. f10 and of the data facts quoted by the audit.

Everything is computed with dynverif_bias_mine.Mine (own clock, own calendar, own levels, own simulation, own cost
model). Neither oprlib / oprdyn nor any dynbias_ module is imported. Each line prints MY number; the auditor's number is
quoted after "aud:" where the audit gives one (it applies to the audited state "orig" only).

usage: dynverif_bias_03_fnumbers.py <orig|cur> [sections, e.g. 1,2,3]     (default: all sections 1..10)
"""
import os
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V
import dynverif_bias_mine as MM

DES, VAL, ALL = V.DESIGN, V.VALID, V.ALL
PERS = (("DESIGN", DES), ("VALID", VAL))
MARKS = [m - 570 for m in V.MARKS]                      # minute index inside the session


def hh(k):
    k = int(k) + 570
    return f"{k // 60:02d}:{k % 60:02d}"


def stat(m, tr, per, mask=None):
    lo, hi = np.datetime64(per[0]), np.datetime64(per[1])
    sel = m.ok & (m.date >= lo) & (m.date < hi)
    if mask is not None:
        sel = sel & mask
    t = tr[sel[tr["day"].values]] if len(tr) else tr
    r = np.zeros(len(m.days))
    if len(t):
        np.add.at(r, t["day"].values, t["ret"].values * m.expo[t["day"].values])
    x = r[sel]
    bp = t["ret"].values * 1e4 if len(t) else np.array([np.nan])
    sd = x.std(ddof=1) if len(x) > 1 else 0.0
    return dict(days=int(sel.sum()), n=len(t), bp=float(bp.mean()), se=float(bp.std(ddof=1) / np.sqrt(len(bp))) if len(bp) > 1 else float("nan"),
                med=float(np.median(bp)), win=float(np.mean(bp > 0) * 100), sharpe=float(x.mean() / sd * np.sqrt(252)) if sd > 0 else float("nan"),
                wsum=float(np.sum(t["ret"].values * m.expo[t["day"].values]) * 100) if len(t) else 0.0)


def two(m, tr, mask=None):
    a, b = stat(m, tr, DES, mask), stat(m, tr, VAL, mask)
    return f"{a['days']:5d} days {a['n']:5d} trades {a['bp']:+6.2f} bp Sharpe {a['sharpe']:5.2f}  |  {b['days']:5d} days {b['n']:5d} trades {b['bp']:+6.2f} bp Sharpe {b['sharpe']:5.2f}"


def year_of(dates):
    return pd.DatetimeIndex(np.asarray(dates).astype("datetime64[ns]")).year.values


def trade_cost_bp(m, tr):
    """What each round trip pays: spread of the entry bar for a long, spread of the exit bar for a short (bp of the fill)."""
    d = tr["day"].values; xo = tr["exit_min"].values - 570
    spr_out = np.where(tr["reason"].values == 5, m.SC[d, xo], m.SO[d, xo])
    cost = np.where(tr["dir"].values == 1, tr["spr_in"].values, spr_out)
    return cost / tr["fill"].values * 1e4


def nxt_bar(m, d, x):
    """Next existing bar of the session after minute index x (the last bar of the day when there is none)."""
    ex = m.ex[d]
    later = np.flatnonzero(ex[x + 1:])
    return x + 1 + int(later[0]) if len(later) else int(np.flatnonzero(ex)[-1])


# ---------------------------------------------------------------------------------------------------------------------
def sec1(df, state, m05, tr05):
    print("\n=== 1. f1: cost level ==========================================================================")
    print("   variant                 DESIGN 2013-2019                                 |  VALID 2020-2023")
    aud = {"zero": "+4.16/1.28 | +5.02/1.66", "now 0.50": "+3.68/1.11 | +4.57/1.53", "now 1.00": "+3.20/0.93 | +4.12/1.41", "now 1.50": "+2.73/0.76 | +3.67/1.28", "hist": "+1.54/0.31 | +4.01/1.39"}
    for label, cost, tgt in (("zero", "zero", 0.0), ("now 0.50", "now", 0.5), ("now 1.00", "now", 1.0), ("now 1.50", "now", 1.5), ("hist", "hist", 0.0)):
        if label == "now 0.50":
            m, tr = m05, tr05
        else:
            m = MM.Mine(df, state=state, target_bps=tgt, cost=cost); tr = m.simulate()
        print(f"   {label:9s} {two(m, tr)}    aud(orig): {aud[label]}")
    ym = m05.year_median
    print("   median used by the cost model, by year (bp): " + "  ".join(f"{y}: {ym[y]:.3f}" for y in range(2013, 2024)))
    print(f"   default target of the cost model = mean of the last two yearly medians = {(ym[2022] + ym[2023]) / 2:.4f} bp     aud(orig): 1.050 (2022: 1.114, 2023: 0.985)")
    # recorded spread of the exchange sessions, own selection
    yb = m05.dayn_bar.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    kind_bar = m05.kind[np.searchsorted(m05.days, m05.dayn_bar)]
    sess = (m05.min_bar >= 570) & (m05.min_bar < 960) & (kind_bar > 0)
    c = m05.P["c"]; o = m05.P["o"]
    q = pd.DataFrame({"y": yb[sess], "pts": m05.raw_sc[sess], "bps": m05.raw_sc[sess] / c[sess] * 1e4, "px": c[sess]})
    g = q.groupby("y").median()
    print("   recorded spread at the close of the session bars (exchange sessions), median: " + "  ".join(f"{y}: {g.pts[y]:.3f} pts = {g.bps[y]:.3f} bp" for y in (2020, 2021, 2022, 2023)))
    print("       aud: 2020 1.440 points = 1.345 bp, 2021 1.452 = 0.974 bp, 2022 1.442 = 1.114 bp, 2023 1.452 = 0.985 bp")
    l2 = q[q.y >= 2022]
    print(f"   2022-2023: median {l2.pts.median():.3f} points = {l2.bps.median():.3f} bp; 0.50 bp at the median price {l2.px.median():.1f} = {0.5e-4 * l2.px.median():.2f} points     aud: 1.452 points = 1.040 bp; 0.66 points")
    mk = sess & np.isin(m05.min_bar, V.MARKS)
    for y in (2021, 2022, 2023):
        s = (m05.raw_so[mk] / o[mk] * 1e4)[yb[mk] == y]
        print(f"   {y}: recorded spread at the OPEN of the 12 mark bars: median {np.median(s):.3f} bp, mean {s.mean():.3f} bp, share of zero {np.mean(s == 0) * 100:.2f}%"
              + ("     aud: median 0.925, mean 0.891" if y == 2023 else "     aud: 0.890 / 0.852" if y == 2021 else "     aud: 1.015 / 0.968"))
    cb = trade_cost_bp(m05, tr05); yr = year_of(tr05["date"].values)
    for name, sel in (("DESIGN", yr < 2020), ("VALID", yr >= 2020)):
        net = tr05["ret"].values[sel] * 1e4
        print(f"   {name}: gross {np.mean(net + cb[sel]):+.3f} bp, cost paid {cb[sel].mean():.3f} bp (median {np.median(cb[sel]):.3f}), net {net.mean():+.3f} bp"
              + ("     aud(orig): gross +4.163, cost 0.479 (median 0.499), net +3.683" if name == "DESIGN" else "     aud(orig): gross +5.016, cost 0.450 (median 0.460), net +4.566"))


def sec2(df, state, m05, tr05):
    print("\n=== 2. f2: bars whose recorded spread is zero ==================================================")
    yb = m05.dayn_bar.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    dpos = np.searchsorted(m05.days, m05.dayn_bar)
    sess_ok = (m05.min_bar >= 570) & (m05.min_bar < 960) & m05.ok[dpos]
    rec = m05.raw_so / m05.P["o"] * 1e4
    cb = trade_cost_bp(m05, tr05); yr = year_of(tr05["date"].values)
    print("   year  trades  cost paid mean / median (bp)  trades paying < 0.05 bp   session bars (traded days) with recorded open spread = 0")
    for y in range(2013, 2024):
        s = yr == y; b = sess_ok & (yb == y)
        print(f"   {y}  {int(s.sum()):6d}  {cb[s].mean():10.3f} / {np.median(cb[s]):.3f}  {np.mean(cb[s] < 0.05) * 100:20.1f}%  {np.mean(rec[b] == 0) * 100:30.1f}%"
              + ("     aud(orig): 145 trades, 0.371 / 0.527, 31.7%, 21.4%" if y == 2013 else "     aud(orig): 214 trades, 0.426 / 0.505, 7.0%, 0.0%" if y == 2014 else ""))
    for name, sel in (("DESIGN", yr < 2020), ("VALID", yr >= 2020)):
        print(f"   {name}: trades paying < 0.05 bp: {np.mean(cb[sel] < 0.05) * 100:.1f}%" + ("     aud(orig): 4.3%" if name == "DESIGN" else "     aud(orig): 0.0%"))
    mon = m05.dayn_bar[sess_ok].astype("datetime64[D]").astype("datetime64[M]")
    tiny = pd.Series(rec[sess_ok] < 0.3).groupby(mon).mean()
    bad = tiny[tiny > 0.02]
    print("   months with a recorded open spread below 0.3 bp on more than 2% of the session bars:", {str(k)[:7]: round(float(v), 2) for k, v in bad.items()})
    print("       aud: 2012-01 .. 2013-02: 1.0, 2013-10: 0.47, 2013-11: 0.17, 2013-12: 0.19, 2014-01: 0.31, 2014-02: 0.2, 2014-03: 0.07, ...")
    for floor_bp, a in ((0.5, "+3.60/1.07 | +4.49/1.51"), (1.0, "+3.04/0.87 | +3.96/1.36")):
        df2 = df.copy()
        fl = floor_bp * 1e-4 * df["c"].values
        for k, src in (("so", m05.so_bar), ("sc", m05.sc_bar)):
            df2[k] = np.maximum(src * (floor_bp / 0.5), fl)
        mf = MM.Mine(df2, state=state, cost="hist"); trf = mf.simulate()
        print(f"   'now' {floor_bp:.2f} bp and no bar cheaper than {floor_bp:.2f} bp: {two(mf, trf)}    aud(orig): {a}")


def sec3(df, state, m05, tr05):
    print("\n=== 3. f3: execution timing ====================================================================")
    t = tr05; d = t["day"].values; e = t["entry_min"].values - 570; x = t["exit_min"].values - 570; dr = t["dir"].values
    o = m05.M["o"]; yr = year_of(t["date"].values)
    pre = dr * (t["bid_in"].values - t["dec_c"].values) / t["dec_c"].values * 1e4
    print(f"   decision close -> bid open of bar M, in the direction of the trade: mean {pre.mean():+.3f} bp, median {np.median(pre):+.3f}, |move| > 2 bp on {np.mean(np.abs(pre) > 2) * 100:.1f}%     aud(orig): +0.052, +0.000, 3.8%")
    fc = np.where(dr == 1, t["dec_c"].values + t["spr_in"].values, t["dec_c"].values)
    rc = dr * (t["exit"].values - fc) / fc
    print(f"   average trade {t['ret'].mean() * 1e4:+.3f} bp | filled at the decision close {rc.mean() * 1e4:+.3f} bp     aud(orig): +4.025 | +4.077")
    n1 = np.array([nxt_bar(m05, a, b) for a, b in zip(d, e)])
    n2 = np.array([nxt_bar(m05, a, b) for a, b in zip(d, n1)])
    late_fill = np.where(dr == 1, o[d, n1] + m05.SO[d, n1], o[d, n1])
    xo = np.array([nxt_bar(m05, a, b) for a, b in zip(d, x)])
    trail = t["reason"].values == 4
    late_exit = np.where(trail, np.where(dr == 1, o[d, xo], o[d, xo] + m05.SO[d, xo]), t["exit"].values)
    r_in = dr * (t["exit"].values - late_fill) / late_fill
    r_out = dr * (late_exit - t["fill"].values) / t["fill"].values
    r_both = dr * (late_exit - late_fill) / late_fill
    audl = {"2013-2023": "+4.025 | +3.561 | +4.070 | +3.607", "DESIGN": "+3.683 | +2.979 | +3.633 | +2.928", "VALID": "+4.566 | +4.485 | +4.764 | +4.684"}
    for name, s in (("2013-2023", yr > 0), ("DESIGN", yr < 2020), ("VALID", yr >= 2020)):
        print(f"   {name:9s}: engine rule {t['ret'].values[s].mean() * 1e4:+.3f} | entry at the next bar {r_in[s].mean() * 1e4:+.3f} | trailing exits at the next bar {r_out[s].mean() * 1e4:+.3f} | both {r_both[s].mean() * 1e4:+.3f}     aud(orig): {audl[name]}")
    print(f"   entries whose next bar is not minute M+1: {int((n1 != e + 1).sum())} of {len(t)}")
    fm = dr * (o[d, n1] - o[d, e]) / o[d, e] * 1e4
    fm2 = dr * (o[d, n2] - o[d, n1]) / o[d, n1] * 1e4
    audf = {"DESIGN": "+0.708 (0.175)", "VALID": "+0.069 (0.384)", "2013-2023": "+0.461 (0.183)"}
    for name, s in (("DESIGN", yr < 2020), ("VALID", yr >= 2020), ("2013-2023", yr > 0)):
        print(f"   first minute after the fill, {name:9s}: {fm[s].mean():+.3f} bp (se {fm[s].std(ddof=1) / np.sqrt(s.sum()):.3f})     aud(orig): {audf[name]}")
    print(f"   first minute: median {np.median(fm):+.3f}, positive on {np.mean(fm > 0) * 100:.1f}%, negative on {np.mean(fm < 0) * 100:.1f}%; second minute {fm2.mean():+.3f} (se {fm2.std(ddof=1) / np.sqrt(len(fm2)):.3f})     aud(orig): +0.365, 53.7%, 46.1%; +0.058 (0.134)")
    print("   first minute after the fill by year: " + "  ".join(f"{y}: {fm[yr == y].mean():+.2f}" for y in range(2013, 2024)))
    # my own variant: the whole simulation with every execution one bar later (entries AND exits; decisions unchanged)
    t1 = m05.simulate(exec_delay=1)
    a, b, c = stat(m05, t1, DES), stat(m05, t1, VAL), stat(m05, t1, ALL)
    print(f"   own variant, every order executed at the open of bar M+1: {c['n']} trades {c['bp']:+.3f} bp | DESIGN {a['n']} {a['bp']:+.3f} bp Sharpe {a['sharpe']:.2f} | VALID {b['n']} {b['bp']:+.3f} bp Sharpe {b['sharpe']:.2f}")
    # continuation after a breakout close, every minute of the session
    ex = m05.ex; cc = m05.M["c"]
    per = (m05.date >= np.datetime64(ALL[0])) & (m05.date < np.datetime64(ALL[1]))
    tri = ex[:, :-2] & ex[:, 1:-1] & ex[:, 2:]
    up = cc[:, :-2] > m05.ub[:, :-2]; dn = cc[:, :-2] < m05.lb[:, :-2]
    sg = np.where(up, 1.0, np.where(dn, -1.0, 0.0))
    with np.errstate(invalid="ignore"):
        mv = sg * (o[:, 2:] - o[:, 1:-1]) / o[:, 1:-1] * 1e4
    val = tri & (sg != 0) & per[:, None]
    tt = np.arange(1, MM.N - 1)                                     # minute index of bar M (the bar that would be the execution bar)
    off = tt % 30
    rows = []
    for k in range(30):
        s = val[:, off == k]; z = mv[:, off == k][s]
        rows.append((k, len(z), float(z.mean()), float(z.std(ddof=1) / np.sqrt(len(z)))))
    oth = [r[2] for r in rows[1:]]
    print(f"   minute after a breakout close, offset 0 of the half hour: {rows[0][2]:+.3f} bp (se {rows[0][3]:.3f}, n={rows[0][1]}); other 29 offsets from {min(oth):+.3f} to {max(oth):+.3f}, mean {np.mean(oth):+.3f}"
          "     aud(orig): +0.369 (0.069, n=9167); -0.175 .. +0.224, mean +0.017")
    print("      by offset: " + "  ".join(f"{k}:{a:+.2f}" for k, n, a, s in rows))
    yy = year_of(m05.date)
    for name, s in (("2013-2019", yy < 2020), ("2020-2023", yy >= 2020)):
        a_ = val[s][:, off == 0]; z = mv[s][:, off == 0][a_]
        b_ = val[s][:, off != 0]; w = mv[s][:, off != 0][b_]
        print(f"      {name}: marks {z.mean():+.3f} bp (n={len(z)}, se {z.std(ddof=1) / np.sqrt(len(z)):.3f}); other minutes {w.mean():+.3f} bp (n={len(w)}, se {w.std(ddof=1) / np.sqrt(len(w)):.3f})"
              + ("     aud(orig): +0.398 (n=5626, se 0.070); +0.016 (n=177401)" if name == "2013-2019" else "     aud(orig): +0.324 (n=3541, se 0.138); +0.018 (n=110974)"))
    # like for like: only minutes from 10:00 on (the first half hour has no mark) and only the cash session
    cash_min = np.where(m05.kind[:, None] == 2, tt[None, :] < 205, True)
    val2 = val & (tt[None, :] >= 30) & cash_min
    rows2 = []
    for k in range(30):
        z = mv[:, off == k][val2[:, off == k]]
        rows2.append((k, len(z), float(z.mean()), float(z.std(ddof=1) / np.sqrt(len(z)))))
    oth2 = [r[2] for r in rows2[1:]]
    print(f"   same, minutes from 10:00 only and inside the cash session: offset 0 {rows2[0][2]:+.3f} (se {rows2[0][3]:.3f}, n={rows2[0][1]}); other offsets {min(oth2):+.3f} .. {max(oth2):+.3f}, mean {np.mean(oth2):+.3f}, "
          f"sd across the 29 offsets {np.std(oth2, ddof=1):.3f}; offset 0 is {(rows2[0][2] - np.mean(oth2)) / np.std(oth2, ddof=1):.1f} sd above their mean")


def sec4(df, state, m05, tr05):
    print("\n=== 4. f4: decision grid shifted by k minutes ==================================================")
    R = []
    for k in range(30):
        t = m05.simulate(first=600 + k)
        a, b = stat(m05, t, DES), stat(m05, t, VAL)
        R.append((k, a["bp"], a["sharpe"], b["bp"], b["sharpe"], a["n"], b["n"]))
    for q in range(0, 30, 5):
        print("      " + "   ".join(f"{k:2d}: {a:+5.2f}/{b:4.2f} | {c:+5.2f}/{e:4.2f}" for k, a, b, c, e, _, _ in R[q:q + 5]))
    R = np.array(R)
    rk = lambda col: int((np.round(R[:, col], 2) > np.round(R[0, col], 2)).sum()) + 1
    print(f"   DESIGN bp min {R[:, 1].min():+.2f} median {np.median(R[:, 1]):+.2f} mean {R[:, 1].mean():+.2f} max {R[:, 1].max():+.2f}, k=0 {R[0, 1]:+.2f} rank {int((R[:, 1] > R[0, 1]).sum()) + 1}/30; "
          f"Sharpe min {R[:, 2].min():.2f} median {np.median(R[:, 2]):.2f} mean {R[:, 2].mean():.2f} max {R[:, 2].max():.2f}, k=0 {R[0, 2]:.2f} rank {int((R[:, 2] > R[0, 2]).sum()) + 1}/30 (rank on 2 decimals {rk(2)})")
    print("       aud(orig): bp min +2.36 median +3.24 mean +3.22 max +4.08, rank 4/30; Sharpe min 0.47 median 0.95 mean 0.93 max 1.29, rank 3/30")
    print(f"   VALID  bp min {R[:, 3].min():+.2f} median {np.median(R[:, 3]):+.2f} mean {R[:, 3].mean():+.2f} max {R[:, 3].max():+.2f}, k=0 {R[0, 3]:+.2f} rank {int((R[:, 3] > R[0, 3]).sum()) + 1}/30; "
          f"Sharpe min {R[:, 4].min():.2f} median {np.median(R[:, 4]):.2f} mean {R[:, 4].mean():.2f} max {R[:, 4].max():.2f}, k=0 {R[0, 4]:.2f} rank {int((R[:, 4] > R[0, 4]).sum()) + 1}/30 (rank on 2 decimals {rk(4)})")
    print("       aud(orig): bp min +2.44 median +3.87 mean +3.87 max +5.36, rank 7/30; Sharpe min 0.90 median 1.36 mean 1.33 max 1.68, rank 7/30")
    sp = lambda x_, y_: float(np.corrcoef(pd.Series(x_).rank().values, pd.Series(y_).rank().values)[0, 1])
    print(f"   DESIGN vs VALID across the 30 offsets: bp Pearson {np.corrcoef(R[:, 1], R[:, 3])[0, 1]:+.2f} Spearman {sp(R[:, 1], R[:, 3]):+.2f}; Sharpe Pearson {np.corrcoef(R[:, 2], R[:, 4])[0, 1]:+.2f} Spearman {sp(R[:, 2], R[:, 4]):+.2f}; "
          f"sd of Sharpe across grids {R[:, 2].std(ddof=1):.2f} / {R[:, 4].std(ddof=1):.2f}; positive grids {int((R[:, 1] > 0).sum())}/30, {int((R[:, 3] > 0).sum())}/30")
    print("       aud(orig): bp -0.02 / -0.03; Sharpe -0.34 / -0.32; sd 0.16 / 0.24; 30/30, 30/30")
    print(f"   z-score of k=0 inside the 30 grids: DESIGN Sharpe {(R[0, 2] - R[:, 2].mean()) / R[:, 2].std(ddof=1):+.2f}, VALID Sharpe {(R[0, 4] - R[:, 4].mean()) / R[:, 4].std(ddof=1):+.2f}")


def sec5(df, state, m05, tr05):
    print("\n=== 5. f5: incomplete days =====================================================================")
    m, t = m05, tr05
    per = (m.date >= np.datetime64(ALL[0])) & (m.date < np.datetime64(ALL[1]))
    alld = np.arange(np.datetime64(ALL[0]), np.datetime64(ALL[1])).astype("datetime64[D]").astype(np.int64)
    sess = alld[MM.session_kind(alld) > 0]
    inf = np.isin(sess, m.days)
    pos = np.searchsorted(m.days, sess[inf])
    has = m.ex.any(axis=1)
    traded = m.ok[pos]; nobar = ~has[pos]; late = has[pos] & ~m.ok[pos]
    print(f"   exchange sessions 2013-2023 (own calendar): {len(sess)} = traded {int(traded.sum())} + absent from the file {int((~inf).sum())} + no bar 09:30-16:00 {int(nobar.sum())} + first bar after 09:31 {int(late.sum())}"
          "     aud: 2768 = 2681 + 63 + 5 + 19")
    nt = np.r_[sess[~inf], sess[inf][~traded]]
    print("   sessions not traded by year:", pd.Series(nt.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970).value_counts().sort_index().to_dict(), "    aud: 2013: 77, 2014: 4, 2015: 1, 2017: 1, 2018: 1, 2020: 2, 2023: 1")
    nb = m.ex.sum(axis=1)
    exp_n = np.where(m.kind == 2, 210, 390)
    miss_a = exp_n - np.minimum(nb, exp_n)                            # the auditor's count (bars after 13:00 on a short day hide holes)
    miss_m = exp_n - np.where(m.kind == 2, m.ex[:, :210].sum(axis=1), nb)   # minutes of the cash session really missing
    okp = m.ok & per; yy = year_of(m.date)
    print(f"   traded days with more than 5 missing minutes: {int((okp & (miss_a > 5)).sum())} of {int(okp.sum())}, by year {pd.Series(yy[okp & (miss_a > 5)]).value_counts().sort_index().to_dict()}"
          "     aud: 186 of 2681; 2013: 66, 2014: 95, 2015: 7, 2016: 7, 2017: 2, 2018: 3, 2019: 1, 2020: 2, 2023: 3")
    print(f"   same with the short days counted on their own 210 minutes: {int((okp & (miss_m > 5)).sum())}; days where the two counts differ: {int((okp & (miss_a != miss_m)).sum())}; traded days with no missing minute: {int((okp & (miss_a == 0)).sum())} (aud 2404 with every minute up to the flat time)")
    runs = Counter(); mm_ = Counter(); mm_all = Counter()
    for k in np.flatnonzero(okp):
        last = 209 if m.kind[k] == 2 else 389
        missing = np.flatnonzero(~m.ex[k, :last + 1])
        for M in MARKS:
            if M < m.flat[k] and not m.ex[k, M]:
                mm_all[hh(M)] += 1
                if miss_a[k] > 5:
                    mm_[hh(M)] += 1
        if miss_a[k] <= 5 or not len(missing):
            continue
        s = p = missing[0]
        for q in missing[1:]:
            if q != p + 1:
                if p - s + 1 >= 5:
                    runs[(hh(s), hh(p))] += 1
                s = q
            p = q
        if p - s + 1 >= 5:
            runs[(hh(s), hh(p))] += 1
    print(f"   most frequent holes of 5 minutes or more on those days: {runs.most_common(4)}     aud: 14:15-14:29 x80, 15:00-15:04 x80, 15:15-15:29 x60, 15:01-15:59 x4")
    print(f"   marks without a bar, incomplete days: {dict(sorted(mm_.items()))}; all traded days: total {sum(mm_all.values())}, 15:00: {mm_all['15:00']}     aud: 15:00: 89, 15:30: 12; 165 marks in all")
    audp = {"all": "1678d 1427 +3.68 1.11 | 1003d 899 +4.57 1.53", "<=5": "1497d 1276 +3.02 0.91 | 998d 895 +5.25 1.60", "==0": "1442d 1234 +3.20 0.96 | 983d 882 +5.74 1.68"}
    print(f"   all traded days              {two(m, t)}     aud(orig): {audp['all']}")
    print(f"   at most 5 missing minutes    {two(m, t, miss_a <= 5)}     aud(orig): {audp['<=5']}")
    print(f"   no missing minute            {two(m, t, miss_a == 0)}     aud(orig): {audp['==0']}")
    print(f"   more than 5 missing minutes  {two(m, t, miss_a > 5)}")
    for name, pr, a in (("DESIGN", DES, "151 trades +9.28 (se 3.74, median -4.59), +30.0% = 27%; cleaner 1276 trades +3.02, +80.5%"), ("VALID", VAL, "4 trades -147.68, -2.8%; cleaner 895 +5.25, +83.4%")):
        i_ = stat(m, t, pr, miss_a > 5); c_ = stat(m, t, pr, miss_a <= 5)
        print(f"   {name}: incomplete days {i_['days']} days {i_['n']} trades {i_['bp']:+.2f} bp (se {i_['se']:.2f}, median {i_['med']:+.2f}), exposure-weighted sum {i_['wsum']:+.1f}% = {i_['wsum'] / (i_['wsum'] + c_['wsum']) * 100:.0f}% of the period; "
              f"cleaner days {c_['n']} trades {c_['bp']:+.2f} bp, sum {c_['wsum']:+.1f}%     aud(orig): {a}")
    for name, pr, a in (("2013-2014", ("2013-01-01", "2015-01-01"), "423 days 359 trades +2.77 se 2.05 t +1.35 Sharpe 0.82 sum +20.3%"), ("2015-2019", ("2015-01-01", "2020-01-01"), "1255 days 1068 trades +3.99 se 1.52 t +2.63 Sharpe 1.20 sum +90.3%")):
        s = stat(m, t, pr)
        print(f"   {name}: {s['days']} days {s['n']} trades {s['bp']:+.2f} bp se {s['se']:.2f} t {s['bp'] / s['se']:+.2f} Sharpe {s['sharpe']:.2f} sum {s['wsum']:+.1f}%     aud(orig): {a}")
    inc = t[(miss_a > 5)[t["day"].values]]
    held = [r.ret * 1e4 for r in inc.itertuples() if any((not m.ex[r.day, M]) for M in MARKS if r.entry_min - 570 < M < r.exit_min - 570)]
    print(f"   trades of incomplete days held across a mark without a bar: {len(held)}, average {np.mean(held):+.1f} bp     aud(orig): 34, +36.4")
    npy = {name: stat(m, t, pr)["days"] / ((np.datetime64(pr[1]) - np.datetime64(pr[0])).astype(int) / 365.25) for name, pr in PERS}
    print(f"   traded days per year: DESIGN {npy['DESIGN']:.1f}, VALID {npy['VALID']:.1f}; Sharpe factor if annualised with them: {np.sqrt(npy['DESIGN'] / 252):.3f} / {np.sqrt(npy['VALID'] / 252):.3f}     aud: 239.7, 250.8; 0.975 / 0.998")
    # counterfactual: the same holes cut into every day, pipeline rebuilt, compared on the days that are complete in the file
    clean = m.ok & (miss_a <= 5)
    for label, spans, a in (("15:00-15:04", [(900, 904)], "D +0.038+-0.401 t+0.09 | V -0.207+-0.436 t-0.47 | 15-23 -0.217+-0.317 t-0.68"),
                            ("all three holes", [(855, 869), (900, 904), (915, 929)], "D +0.135+-0.641 t+0.21 | V -1.456+-0.707 t-2.06 | 15-23 -0.619+-0.495 t-1.25")):
        keep = np.ones(len(df), bool)
        for lo, hi in spans:
            keep &= ~((m.min_bar >= lo) & (m.min_bar <= hi))
        df2 = df.loc[keep].copy()
        df2["so"] = m.so_bar[keep]; df2["sc"] = m.sc_bar[keep]          # the same 'now' spreads, bar for bar
        m1 = MM.Mine(df2, state=state, cost="hist"); t1 = m1.simulate()
        assert np.array_equal(m1.days, m.days) and np.array_equal(m1.ok, m.ok)
        out = []
        for name, pr in (("DESIGN", DES), ("VALID", VAL), ("2015-2023", ("2015-01-01", "2024-01-01"))):
            sel = clean & (m.date >= np.datetime64(pr[0])) & (m.date < np.datetime64(pr[1]))
            da = np.zeros(len(m.days)); db = np.zeros(len(m.days))
            ta = t[sel[t["day"].values]]; tb = t1[sel[t1["day"].values]]
            np.add.at(da, ta["day"].values, ta["ret"].values * m.expo[ta["day"].values])
            np.add.at(db, tb["day"].values, tb["ret"].values * m1.expo[tb["day"].values])
            diff = (db - da)[sel] * 1e4; se = diff.std(ddof=1) / np.sqrt(len(diff))
            out.append(f"{name} {int(sel.sum())} days, trades {len(ta)} -> {len(tb)}, {ta['ret'].mean() * 1e4:+.2f} -> {tb['ret'].mean() * 1e4:+.2f} bp, daily difference {diff.mean():+.3f} +- {se:.3f} (t {diff.mean() / se:+.2f})")
        print(f"   holes {label} cut into every day: " + " | ".join(out))
        print(f"       aud(orig): {a}")


def sec6(df, state, m05, tr05):
    print("\n=== 6. f6: gaps ================================================================================")
    m, t = m05, tr05
    per = (m.date >= np.datetime64(ALL[0])) & (m.date < np.datetime64(ALL[1]))
    okp = np.flatnonzero(m.ok & per)
    alld = np.arange(np.datetime64("2012-01-01"), np.datetime64(ALL[1])).astype("datetime64[D]").astype(np.int64)
    sess = alld[MM.session_kind(alld) > 0]
    rank = lambda x_: np.searchsorted(sess, x_)
    src = m.ok if m.rules["pc_from"] == "ok" else m.cash
    src_idx = np.flatnonzero(src & ~np.isnan(m.close))
    j = np.searchsorted(src_idx, okp, side="left") - 1
    skipped = rank(m.days[okp]) - rank(m.days[src_idx[j]]) - 1
    stale = okp[skipped > 0]
    ts_ = t[np.isin(t["day"].values, stale)]
    print(f"   traded days whose previous close is not the close of the previous exchange session: {len(stale)} (sessions skipped: {pd.Series(skipped[skipped > 0]).value_counts().sort_index().to_dict()}); "
          f"trades on them {len(ts_)}, average {ts_['ret'].mean() * 1e4 if len(ts_) else float('nan'):+.2f} bp     aud(orig): 18 (1: 15, 2: 1, 8: 1, 62: 1); 19 trades, -16.10 bp")
    for k, s in zip(okp[skipped >= 3], skipped[skipped >= 3]):
        p = src_idx[np.searchsorted(src_idx, k) - 1]
        print(f"      {m.date[k]}: previous close from {m.date[p]} ({s} sessions in between), PC {m.pc[k]:.2f} vs open {m.O[k]:.2f} ({(m.O[k] / m.pc[k] - 1) * 100:+.2f}%)     aud(orig): 2013-05-23 from 2013-02-22, 2737.04 vs 2972.94 (+8.62%)")
    ok_idx = np.flatnonzero(m.ok)
    qpos = np.searchsorted(ok_idx, okp)
    span = rank(m.days[okp]) - rank(m.days[ok_idx[qpos - 14]])
    far = okp[span > 14]
    tf = t[np.isin(t["day"].values, far)]; tc = t[~np.isin(t["day"].values, far)]
    defined = ~np.isnan(m.sig[okp, 100])
    print(f"   sigma window = the 14 previous exchange sessions on {int((span == 14).sum())} traded days; reaches further back on {len(far)} (more than 20 sessions: {int((span > 20).sum())}, more than 60: {int((span > 60).sum())}, max {int(span.max())}); "
          f"sigma undefined on {int((~defined).sum())} traded days (of which window further back: {int((~defined & (span > 14)).sum())})")
    print(f"       trades on clean-window days {len(tc)} avg {tc['ret'].mean() * 1e4:+.2f} bp; on days whose window crosses a hole {len(tf)} avg {tf['ret'].mean() * 1e4:+.2f} bp (se {tf['ret'].std(ddof=1) * 1e4 / np.sqrt(max(len(tf), 1)):.2f})"
          "     aud(orig): 2515 / 166 (28, 14, max 78); 2167 trades +4.76; 159 trades -6.02 (se 5.25)")
    # volatility window: a return measured across a hole among the 14 returns used
    src_gap = np.zeros(len(m.days), bool)
    sgap = rank(m.days[src_idx[1:]]) - rank(m.days[src_idx[:-1]]) - 1
    src_gap[src_idx[1:][sgap > 0]] = True                              # the return ending on that day spans a hole
    sp = np.searchsorted(src_idx, okp, side="left")                    # closes before day k: src_idx[:sp]
    aff = np.array([src_gap[src_idx[max(0, s - 14):s]].any() for s in sp])
    print(f"   traded days whose 14-return volatility window contains a return across a hole: {int(aff.sum())} of {len(okp)}; mean exposure on them {m.expo[okp][aff].mean():.2f} vs {m.expo[okp].mean():.2f} on all; "
          f"exposure zero (volatility undefined) on {int((m.expo[okp] == 0).sum())} traded days     aud(orig): 166 of 2681; 1.87 vs 2.18; 0 days")
    x = m.expo[okp]
    print(f"   exposure: mean {x.mean():.2f}, median {np.median(x):.2f}, at the cap of 4 on {np.mean(x >= 4 - 1e-12) * 100:.1f}%, below 1 on {np.mean(x < 1) * 100:.1f}%     aud(orig): 2.18, 2.05, 7.9%, 10.3%")
    r5 = t[t["reason"].values == 5]
    alt = t["ret"].values.copy()
    for i, r in zip(np.flatnonzero(t["reason"].values == 5), r5.itertuples()):
        nx = int(np.searchsorted(m.ts, r.exit_ts)) + 1
        px = m.P["o"][nx] if r.dir == 1 else m.P["o"][nx] + m.so_bar[nx]
        alt[i] = r.dir * (px - r.fill) / r.fill
    print(f"   positions closed on the last existing bar because the data stop: {len(r5)} on {[str(x_)[:10] for x_ in r5['date'].values]}; average trade {t['ret'].mean() * 1e4:.3f} bp, {alt.mean() * 1e4:.3f} bp if closed at the next bar of the file"
          "     aud(orig): 5 (2015-11-02, 2015-11-03, 2015-11-05, 2017-07-03, 2018-02-02); 4.025 -> 4.060")
    tot = miss = clean = old = 0; ages = []; oldset = set()
    for k in okp:
        for M in MARKS:
            if M >= m.flat[k]:
                continue
            tot += 1
            if not m.ex[k, M]:
                miss += 1
            elif m.prev_bar[k, M] == M - 1:
                clean += 1
            else:
                old += 1; ages.append(M - m.prev_bar[k, M]); oldset.add((int(k), M + 570))
    ent = sum((int(a), int(b)) in oldset for a, b in zip(t["day"].values, t["entry_min"].values))
    ext = sum((int(a), int(b)) in oldset for a, b in zip(t["day"].values, t["exit_min"].values))
    print(f"   (day, mark) pairs {tot}: bar M and M-1 present {clean}, bar M missing {miss}, bar M present but M-1 missing {old} (age of the bar used: median {np.median(ages):.0f} min, max {int(np.max(ages))}); entries on such a mark {ent}, exits {ext}"
          "     aud(orig): 32034: 31703 / 165 / 166 (16, 30); 8 entries, 7 exits")
    ts2 = m.simulate(strict=True)
    ka = set(zip(t["day"].values.tolist(), t["entry_min"].values.tolist())); kb = set(zip(ts2["day"].values.tolist(), ts2["entry_min"].values.tolist()))
    print(f"   literal rule (bar M-1 and bar M required): {len(ts2)} trades against {len(t)}; same (day, entry mark) {len(ka & kb)}, literal only {len(kb - ka)}, engine rule only {len(ka - kb)}; days concerned {len(set(a for a, _ in ka ^ kb))}"
          "     aud(orig): 2320 vs 2326; 2317, 3, 9; 13 days")


def sec7(df, state, m05, tr05):
    print("\n=== 7. f7: the yearly median of the cost model against what is known during the year ============")
    m = m05
    sess = (m.min_bar >= 570) & (m.min_bar < 960)
    dd = pd.DatetimeIndex(m.dayn_bar[sess].astype("datetime64[D]").astype("datetime64[ns]"))
    a_bps = m.raw_sc[sess] / m.P["c"][sess] * 1e4                      # definition of the audited cost model
    so = m.raw_so[sess]; b_bps = so / m.P["o"][sess] * 1e4             # definition of the rewritten one (bars with so > 0 only)
    print("   year   audited definition (sc / c, every session bar): Q1  H1  Q1-Q3  full  ratio full/Q1   |   rewritten definition (so / o, so > 0): Q1  full  ratio")
    for y in range(2013, 2024):
        ym_ = dd.year == y
        qa = [np.median(a_bps[ym_ & (dd.month <= mm)]) if (ym_ & (dd.month <= mm)).any() else np.nan for mm in (3, 6, 9, 12)]
        pos = so > 0
        qb = [np.median(b_bps[ym_ & pos & (dd.month <= mm)]) if (ym_ & pos & (dd.month <= mm)).any() else np.nan for mm in (3, 12)]
        print(f"   {y}  {qa[0]:6.3f} {qa[1]:6.3f} {qa[2]:6.3f} {qa[3]:6.3f}  {qa[3] / qa[0] if qa[0] > 0 else np.nan:5.2f}   |   {qb[0]:6.3f} {qb[1]:6.3f}  {qb[1] / qb[0] if qb[0] > 0 else np.nan:5.2f}")
    print("       aud(orig): 2014 0.95, 2015 0.77 (3.110 / 2.506 / 2.421 / 2.387), 2018 0.98, 2022 1.14 (0.980 .. 1.114), 2023 0.83 (1.182 .. 0.985); 2013: 0.000 / 0.000 / 7.089 / 6.561")


def sec8(df, state, m05, tr05):
    print("\n=== 8. f8: band lookback and width =============================================================")
    aud = {5: "1528 +3.50 1.07 | 924 +5.00 1.58", 7: "1485 +3.33 1.01 | 916 +5.80 1.78", 10: "1467 +3.16 0.97 | 898 +5.13 1.64", 12: "1437 +3.30 0.98 | 914 +4.22 1.37",
           14: "1427 +3.68 1.11 | 899 +4.57 1.53", 16: "1417 +3.87 1.18 | 893 +3.44 1.24", 20: "1401 +3.93 1.26 | 854 +4.97 1.45", 30: "1402 +4.08 1.31 | 861 +4.72 1.41",
           45: "1358 +4.48 1.33 | 856 +4.56 1.43", 60: "1326 +4.73 1.45 | 864 +5.23 1.52", 90: "1343 +4.50 1.39 | 848 +6.56 1.74"}
    audw = {0.6: "2051 +2.55 0.98 | 1260 +4.84 1.86", 0.8: "1711 +3.00 1.02 | 1048 +5.39 1.75", 1.2: "1196 +3.90 1.16 | 762 +3.37 1.21", 1.5: "910 +4.05 1.06 | 572 +3.62 1.04"}
    m = MM.Mine(df, state=state, target_bps=0.5, cost="now")
    base = dict(m.rules)
    res = {}
    for lb in (5, 7, 10, 12, 14, 16, 20, 30, 45, 60, 90):
        r = dict(base)
        if state == "orig":
            r["sig_min"] = max(3, (lb * 3) // 4)                      # the audited engine: min_periods = max(3, 3/4 of the lookback)
        else:
            r["sig_min"] = lb; r["age"] = (2 * lb + 40, base["age"][1])   # the rewritten engine: all sessions, window at most 2n + 40 days old
        m.rules = r; m._levels(lookback=lb)
        t = m.simulate(); res[lb] = (stat(m, t, DES)["sharpe"], stat(m, t, VAL)["sharpe"])
        print(f"   lookback {lb:3d}, width 1.0   {two(m, t)}     aud(orig): {aud[lb]}")
    for vm in (0.6, 0.8, 1.2, 1.5):
        m.rules = dict(base); m._levels(lookback=14, vm=vm)
        t = m.simulate()
        print(f"   lookback  14, width {vm:3.1f}   {two(m, t)}     aud(orig): {audw[vm]}")
    D = sorted(res, key=lambda k: -res[k][0]); Vv = sorted(res, key=lambda k: -res[k][1])
    print(f"   rank of the lookback 14 among the 11: DESIGN {D.index(14) + 1}, VALID {Vv.index(14) + 1}     aud(orig): 7th of 11, 5th of 11")


def sec9(df, state, m05, tr05):
    print("\n=== 9. f9: ties, undefined bands, warm-up ======================================================")
    m = m05
    per = (m.date >= np.datetime64(ALL[0])) & (m.date < np.datetime64(ALL[1]))
    okp = np.flatnonzero(m.ok & per)
    ok_idx = np.flatnonzero(m.ok)
    mv = np.abs(m.Cf[ok_idx] / m.O[ok_idx, None] - 1.0)
    n = tu = tl = nanb = short = 0; nan_days = set()
    for k in okp:
        q = int(np.searchsorted(ok_idx, k))
        cnt = (~np.isnan(mv[max(0, q - 14):q])).sum(axis=0)
        for M in MARKS:
            if M >= m.flat[k] or not m.ex[k, M] or m.prev_bar[k, M] < 0:
                continue
            p = m.prev_bar[k, M]
            c_, u_, l_ = m.M["c"][k, p], m.ub[k, p], m.lb[k, p]
            n += 1; tu += c_ == u_; tl += c_ == l_
            if u_ != u_ or l_ != l_:
                nanb += 1; nan_days.add(str(m.date[k]))
            short += cnt[p] < 14
    print(f"   decisions examined {n}: close exactly on the upper band {tu}, on the lower band {tl}, band undefined {nanb} (on {len(nan_days)} days{': ' + min(nan_days) + ' .. ' + max(nan_days) if nan_days else ''}), "
          f"fewer than 14 sessions behind sigma {short}     aud(orig): 31869; 0; 0; 0; 0")
    first_def = m.date[np.flatnonzero(~np.isnan(m.sig[:, 100]))[0]]
    print(f"   first day with a defined sigma {first_def}; valid sessions before 2013-01-01: {int((m.ok & (m.date < np.datetime64(ALL[0]))).sum())}     aud(orig): 2012-02-03; 233")
    # open against the previous close, consecutive session minutes of 2013-2023
    o, c = m.M["o"], m.M["c"]
    pair = m.ex[:, 1:] & m.ex[:, :-1] & per[:, None]
    eq = (o[:, 1:] == c[:, :-1])[pair]
    with np.errstate(invalid="ignore"):
        gap = (np.abs(o[:, 1:] / c[:, :-1] - 1) * 1e4)[pair]
    yy = np.repeat(year_of(m.date)[:, None], MM.N - 1, axis=1)[pair]
    print(f"   consecutive session minutes {len(eq)}: open == previous close on {eq.mean() * 100:.1f}%; |gap| median {np.median(gap):.3f} bp, 95th percentile {np.percentile(gap, 95):.3f} bp     aud: 1050187; 11.5%; 0.147; 0.994")
    print("   by year (%):", {int(y): round(float(eq[yy == y].mean() * 100), 1) for y in range(2013, 2024)}, "    aud: 2013 0.3, 2016 14.3, 2019 34.5, 2021 1.4, 2023 1.1")


def sec10(df, state, m05, tr05):
    print("\n=== 10. f10: size of the edge against its noise ================================================")
    m, t = m05, tr05
    aud = {"2013-2014": "423 359 +2.77 2.05 +1.35 37.6 0.82 +20.3", "2015-2019": "1255 1068 +3.99 1.52 +2.63 37.5 1.20 +90.3", "DESIGN": "1678 1427 +3.68 1.25 +2.95 37.5 1.11 +110.6",
           "VALID": "1003 899 +4.57 2.07 +2.21 42.9 1.53 +80.7", "2015-2023": "2258 1967 +4.25 1.26 +3.39 40.0 1.33 +170.9", "2013-2023": "2681 2326 +4.02 1.11 +3.63 39.6 1.25 +191.3"}
    print("   period      days trades  avg bp  se bp      t  win %  Sharpe  exposure-weighted sum %")
    rows = [("2013-2014", ("2013-01-01", "2015-01-01")), ("2015-2019", ("2015-01-01", "2020-01-01")), ("DESIGN", DES), ("VALID", VAL), ("2015-2023", ("2015-01-01", "2024-01-01")), ("2013-2023", ALL)]
    rows += [(str(y), (f"{y}-01-01", f"{y + 1}-01-01")) for y in range(2013, 2024)]
    audy = {2013: "-0.54 / -0.27", 2014: "+5.01 / 1.53", 2015: "+1.69 / 1.31", 2016: "+0.14 / 0.05", 2017: "+2.82 / 1.21", 2018: "+13.57 / 2.85", 2019: "+1.19 / 0.31", 2020: "-0.94 / 0.98",
            2021: "+5.37 / 1.34", 2022: "+6.54 / 1.51", 2023: "+7.19 / 2.50"}
    for name, pr in rows:
        s = stat(m, t, pr)
        a = aud.get(name) or ("bp / Sharpe " + audy[int(name)])
        print(f"   {name:10s} {s['days']:5d} {s['n']:6d} {s['bp']:+7.2f} {s['se']:6.2f} {s['bp'] / s['se']:+6.2f} {s['win']:6.1f} {s['sharpe']:7.2f} {s['wsum']:+8.1f}     aud(orig): {a}")
    bp = t["ret"].values * 1e4
    ntop = int(round(len(bp) * 0.05)); top = np.sort(bp)[::-1][:ntop]
    yr = year_of(t["date"].values)
    loo = {y: bp[yr != y].mean() for y in range(2013, 2024)}
    lo_y = min(loo, key=loo.get); hi_y = max(loo, key=loo.get)
    print(f"   one trade (bp): median {np.median(bp):+.2f}, 5% {np.percentile(bp, 5):+.1f}, 95% {np.percentile(bp, 95):+.1f}; the {ntop} best trades (5%) bring {top.sum():+.0f} bp of the total {bp.sum():+.0f} bp"
          "     aud(orig): -6.30, -57.6, +101.1; 117 trades +18730 of +9361")
    print(f"   average trade when one year is left out: lowest {loo[lo_y]:+.2f} bp (without {lo_y}), highest {loo[hi_y]:+.2f} bp (without {hi_y})     aud(orig): +3.00 (without 2018), +4.55 (without 2020)")
    # concentration by day: how much of the exposure-weighted result comes from the best days
    r = np.zeros(len(m.days)); np.add.at(r, t["day"].values, t["ret"].values * m.expo[t["day"].values])
    sel = m.ok & (m.date >= np.datetime64(ALL[0])) & (m.date < np.datetime64(ALL[1]))
    x = np.sort(r[sel])[::-1]
    print(f"   exposure-weighted daily results 2013-2023: total {x.sum() * 100:+.1f}%; the 10 best days bring {x[:10].sum() * 100:+.1f}%, the 27 best (1%) {x[:27].sum() * 100:+.1f}%; days with a trade {int((r[sel] != 0).sum())} of {int(sel.sum())}")


SECS = {1: sec1, 2: sec2, 3: sec3, 4: sec4, 5: sec5, 6: sec6, 7: sec7, 8: sec8, 9: sec9, 10: sec10}

if __name__ == "__main__":
    state = sys.argv[1] if len(sys.argv) > 1 else "orig"
    which = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else list(range(1, 11))
    t00 = time.time()
    print(V.stamp(state) + "  (this script imports neither oprlib nor oprdyn)")
    assert "oprlib" not in sys.modules and "oprdyn" not in sys.modules
    df = V.raw_df()
    m05 = MM.Mine(df, state=state, target_bps=0.5, cost="now")
    tr05 = m05.simulate()
    print(f"state {state}: own implementation, 'now' 0.50 bp: " + two(m05, tr05))
    for s in which:
        SECS[s](df, state, m05, tr05)
    print(f"\nelapsed {time.time() - t00:.0f} s")
