"""f. Other possible biases of the dynamic opening range engine (US100, paper parameters, 2013-2023).

  1. cost model "now": what a trade really pays, year by year; bars whose recorded spread is (almost) zero;
  2. sensitivity of the reported numbers to the spread level (zero / 0.5 / 1.0 / 1.5 bp / recorded / floored);
  3. execution timing: fill at the decision close (the classic mistake) vs the engine vs one minute late; decision grid
     shifted by 1..29 minutes (does the result hinge on the exact :00 / :30 marks?);
  4. band lookback (data snooping: is 14 an isolated peak?);
  5. ties, NaN, minimum number of sessions in sigma at the decision bars;
  6. no state carried from one day (or one sub-period) to the next;
  7. is the "open" of a bar a new tick or a copy of the previous close.

usage: dynbias_f_other.py
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L, Dn = B.L, B.Dn
PER = (("DESIGN 2013-2019", L.DESIGN), ("VALID 2020-2023", L.VALID))


def measure(S, ub, lb, data, **kw):
    """(trades, avg bp, Sharpe) for DESIGN and VALID with the paper sizing."""
    out = []
    p = dict(B.PAPER); p.update(kw)
    for _, (a, b) in PER:
        m = data.subset(a, b)
        t = Dn.run_dyn(S, ub, lb, days_mask=m, **p)
        dr = Dn.daily_returns(t, S, "vol", days_mask=m, target=0.02, max_lev=4.0)
        out.append((len(t), t.ret.mean() * 1e4 if len(t) else 0.0, Dn.perf(dr)["sharpe"]))
    return out


def fmt(res):
    return "   ".join(f"{n:5d} trades {bp:+6.2f} bp  Sharpe {sh:5.2f}" for n, bp, sh in res)


def main():
    E = B.engine("now")
    d, dn, S, tr, ub, lb = E["d"], E["dn"], E["S"], E["tr"], E["ub"], E["lb"]
    v = S.v
    days = d.days
    yr = pd.DatetimeIndex(tr.date).year.values
    design = yr < 2020

    # ------------------------------------------------------------------------------------------------ 1. cost paid
    print("1. What a round trip pays under the 'now' model (target 0.50 bp): long = spread of the entry bar, short = spread of the exit bar")
    in_i = tr.in_idx.values
    out_i = np.searchsorted(v["ts"], tr.exit_ts.values)
    assert np.array_equal(v["ts"][out_i], tr.exit_ts.values)
    isl = tr["dir"].values == 1
    exit_ref = np.where(tr.reason.values == 5, v["c"][out_i], v["o"][out_i])       # bid reference of the exit
    cost = np.where(isl, tr.fill.values - v["o"][in_i], tr.exit.values - exit_ref)
    cost_bp = cost / tr.fill.values * 1e4
    gross = tr.ret.values * 1e4 + cost_bp
    sess = (d.mod >= 570) & (d.mod < 960) & np.repeat(S.ok, d.i1 - d.i0)
    byear = d.bar_day.astype("datetime64[Y]").astype(int) + 1970
    med = L.session_spread_bps(d)
    print("   year  trades  recorded median (bp)  factor   cost paid per trade: mean  median (bp)   trades paying < 0.05 bp   session bars with recorded spread = 0   < 10% of the year median")
    for y in range(2013, 2024):
        m = yr == y
        sb = sess & (byear == y)
        rec = d.so[sb] / d.o[sb] * 1e4
        print(f"   {y}  {int(m.sum()):6d}  {med[y]:20.3f}  {0.5 / med[y]:6.4f}   {cost_bp[m].mean():25.3f}  {np.median(cost_bp[m]):6.3f}   {np.mean(cost_bp[m] < 0.05) * 100:22.1f}%   "
              f"{np.mean(rec == 0) * 100:36.1f}%   {np.mean(rec < 0.1 * med[y]) * 100:23.1f}%")
    for name, m in (("DESIGN 2013-2019", design), ("VALID 2020-2023", ~design)):
        print(f"   {name}: gross {gross[m].mean():+.3f} bp per trade, cost paid {cost_bp[m].mean():.3f} bp (median {np.median(cost_bp[m]):.3f}), net {tr.ret.values[m].mean() * 1e4:+.3f} bp; "
              f"trades paying < 0.05 bp: {np.mean(cost_bp[m] < 0.05) * 100:.1f}%")
    # when did the recorded spread become continuous
    mm = pd.DatetimeIndex(d.bar_day[sess].astype("datetime64[ns]")).to_period("M")
    rec_all = pd.Series((d.so[sess] / d.o[sess] * 1e4))
    tiny = rec_all.groupby(mm).apply(lambda s: float(np.mean(s < 0.3)))
    bad = tiny[tiny > 0.02]
    print("   months where more than 2% of the session bars have a recorded spread below 0.3 bp (share of bars):", {str(k): round(v, 2) for k, v in bad.items()})

    # ------------------------------------------------------------------------------------------------ 2. spread level
    print("\n2. Sensitivity to the spread level (same signals, paper sizing)                 DESIGN 2013-2019                        VALID 2020-2023")
    base_res = None
    for label, model, tgt in (("zero spread (gross)", "zero", None), ("'now' 0.50 bp (reported)", "now", 0.5), ("'now' 1.00 bp", "now", 1.0), ("'now' 1.50 bp", "now", 1.5), ("recorded spreads ('hist')", "hist", None)):
        dd = d if model == "hist" else L.with_costs(d, model, target_bps=tgt)
        Sx = Dn.Session(dd); u, l_ = Sx.noise_bands(14, 1.0)
        res = measure(Sx, u, l_, dd)
        print(f"   {label:38s} {fmt(res)}")
    for floor_bp in (0.5, 1.0):
        dd = copy.copy(dn); dd._views = {}
        scale = floor_bp / 0.5
        for k in B.SPREAD:
            setattr(dd, k, np.ascontiguousarray(np.maximum(getattr(dn, k) * scale, floor_bp * 1e-4 * d.c)))
        Sx = Dn.Session(dd); u, l_ = Sx.noise_bands(14, 1.0)
        print(f"   {'now %.2f bp, no bar cheaper than %.2f bp' % (floor_bp, floor_bp):38s} {fmt(measure(Sx, u, l_, dd))}")
    print(f"   default of with_costs(target_bps=None) on this file = mean of the last two yearly medians = {float(med.iloc[-2:].mean()):.3f} bp (2022: {med[2022]:.3f}, 2023: {med[2023]:.3f})")

    # ------------------------------------------------------------------------------------------------ 3. timing
    print("\n3. Execution timing (2013-2023, 'now' 0.50 bp)")
    a_of = np.repeat(v["i0"], v["i1"] - v["i0"]); b_of = np.repeat(v["i1"], v["i1"] - v["i0"])
    dirv = tr["dir"].values
    # (a) the classic mistake: filled at the close of the decision bar (price that triggered the signal)
    dec_c = v["c"][in_i - 1]
    fill_cheat = np.where(isl, dec_c + (tr.fill.values - v["o"][in_i]), dec_c)
    ret_cheat = dirv * (tr.exit.values - fill_cheat) / fill_cheat
    slip_bp = dirv * (v["o"][in_i] - dec_c) / dec_c * 1e4
    print(f"   move between the decision close c(M-1) and the bid open of bar M, in the direction of the trade: mean {slip_bp.mean():+.3f} bp, median {np.median(slip_bp):+.3f} bp, "
          f"|move| > 2 bp on {np.mean(np.abs(slip_bp) > 2) * 100:.1f}% of the entries")
    print(f"   average trade: engine (open of bar M) {tr.ret.mean() * 1e4:+.3f} bp | if filled at the decision close c(M-1) (not achievable) {ret_cheat.mean() * 1e4:+.3f} bp")
    # (b) one minute late: entry at the open of bar M+1, trailing exits at the open of the bar after the exit mark
    nxt_in = np.minimum(in_i + 1, b_of[in_i] - 1)
    fill_late = np.where(isl, v["o"][nxt_in] + v["so"][nxt_in], v["o"][nxt_in])
    nxt_out = np.minimum(out_i + 1, b_of[out_i] - 1)
    trail = tr.reason.values == 4
    exit_late = np.where(trail, np.where(isl, v["o"][nxt_out], v["o"][nxt_out] + v["so"][nxt_out]), tr.exit.values)
    r_in = dirv * (tr.exit.values - fill_late) / fill_late
    r_out = dirv * (exit_late - tr.fill.values) / tr.fill.values
    r_both = dirv * (exit_late - fill_late) / fill_late
    for name, m in (("2013-2023", np.ones(len(tr), bool)), ("DESIGN", design), ("VALID", ~design)):
        print(f"   {name:9s}: engine {tr.ret.values[m].mean() * 1e4:+.3f} bp | entry one minute late {r_in[m].mean() * 1e4:+.3f} | trailing exits one minute late {r_out[m].mean() * 1e4:+.3f} | both {r_both[m].mean() * 1e4:+.3f}")
    # (c) the whole decision grid shifted by k minutes
    print("   decision grid shifted by k minutes (first = xfirst = 10:00 + k):   k: DESIGN bp / Sharpe | VALID bp / Sharpe")
    rows = []
    for k in range(0, 30):
        res = measure(S, ub, lb, dn, first=600 + k, xfirst=600 + k)
        rows.append((k, res[0][1], res[0][2], res[1][1], res[1][2], res[0][0], res[1][0]))
    for q in range(0, 30, 5):
        print("      " + "   ".join(f"{k:2d}: {a:+5.2f}/{b:4.2f} | {c:+5.2f}/{e:4.2f}" for k, a, b, c, e, _, _ in rows[q:q + 5]))
    R = np.array(rows)
    print(f"   over the 30 offsets: DESIGN bp per trade min {R[:, 1].min():+.2f} median {np.median(R[:, 1]):+.2f} max {R[:, 1].max():+.2f} (k=0: {R[0, 1]:+.2f}, rank {int((R[:, 1] > R[0, 1]).sum()) + 1}/30); "
          f"Sharpe min {R[:, 2].min():.2f} median {np.median(R[:, 2]):.2f} max {R[:, 2].max():.2f} (k=0: {R[0, 2]:.2f}, rank {int((R[:, 2] > R[0, 2]).sum()) + 1}/30)")
    print(f"                        VALID  bp per trade min {R[:, 3].min():+.2f} median {np.median(R[:, 3]):+.2f} max {R[:, 3].max():+.2f} (k=0: {R[0, 3]:+.2f}, rank {int((R[:, 3] > R[0, 3]).sum()) + 1}/30); "
          f"Sharpe min {R[:, 4].min():.2f} median {np.median(R[:, 4]):.2f} max {R[:, 4].max():.2f} (k=0: {R[0, 4]:.2f}, rank {int((R[:, 4] > R[0, 4]).sum()) + 1}/30)")

    # ------------------------------------------------------------------------------------------------ 4. lookback
    print("\n4. Band lookback and width (data snooping check)                                 DESIGN 2013-2019                        VALID 2020-2023")
    for lookback in (5, 7, 10, 12, 14, 16, 20, 30, 45, 60, 90):
        u, l_ = S.noise_bands(lookback, 1.0)
        print(f"   lookback {lookback:3d} sessions, width 1.0          {fmt(measure(S, u, l_, dn))}" + ("   <- paper" if lookback == 14 else ""))
    for vm in (0.6, 0.8, 1.2, 1.5):
        u, l_ = S.noise_bands(14, vm)
        print(f"   lookback  14 sessions, width {vm:3.1f}          {fmt(measure(S, u, l_, dn))}")

    # ------------------------------------------------------------------------------------------------ 5. ties / NaN
    print("\n5. Ties, NaN and number of sessions behind sigma at the decision bars (traded days of 2013-2023)")
    per = (days >= np.datetime64(B.START)) & (days < np.datetime64(B.END))
    idx = np.flatnonzero(S.ok)
    mv = pd.DataFrame(np.abs(S.C[idx] / S.O[idx, None] - 1.0))
    cnt = mv.notna().rolling(14, min_periods=1).sum().shift(1).values             # sessions really averaged
    CNT = np.full(S.C.shape, np.nan); CNT[idx] = cnt
    n_marks = ties_u = ties_l = nan_band = short_win = 0
    dec_c = []; dec_u = []; dec_l = []
    for k in np.flatnonzero(S.ok & per):
        a, b = v["i0"][k], v["i1"][k]
        mins = v["mod"][a:b]
        flat = min(959, d.flatcap[k])
        for M in B.MARKS:
            if M >= flat:
                continue
            q = int(np.searchsorted(mins, M))
            if q >= len(mins) or mins[q] != M or q == 0:
                continue
            i = a + q
            n_marks += 1
            c_, u_, l__ = v["c"][i - 1], ub[i - 1], lb[i - 1]
            ties_u += c_ == u_; ties_l += c_ == l__
            nan_band += (u_ != u_) or (l__ != l__)
            short_win += CNT[k, mins[q - 1] - 570] < 14
    print(f"   decisions examined: {n_marks}; close exactly on the upper band: {ties_u}; exactly on the lower band: {ties_l}; band undefined (NaN): {nan_band}; "
          f"sigma averaged over fewer than 14 sessions: {short_win}")
    sg = S.sigma(14)
    first_def = days[np.flatnonzero(~np.isnan(sg[:, 100]))[0]]
    print(f"   first day with a defined sigma: {first_def}; valid sessions before 2013-01-01 available as history: {int((S.ok & (days < np.datetime64(B.START))).sum())}")

    # ------------------------------------------------------------------------------------------------ 6. no carried state
    print("\n6. No state carried across days / sub-periods")
    full = tr
    parts = []
    for _, (a, b) in PER:
        parts.append(Dn.run_dyn(S, ub, lb, days_mask=dn.subset(a, b), **B.PAPER))
    cat = pd.concat(parts, ignore_index=True)
    print(f"   DESIGN run + VALID run == single 2013-2023 run, trade for trade: {cat.drop(columns=[]).equals(full)}")
    # every single day simulated alone gives the same trades as inside the full run (sample of 300 days)
    rng = np.random.default_rng(5)
    okd = np.flatnonzero(S.ok & per)
    same = 0; pick = rng.choice(okd, 300, replace=False)
    for k in pick:
        m = np.zeros(len(days), bool); m[k] = True
        t1 = Dn.run_dyn(S, ub, lb, days_mask=m, **B.PAPER)
        t0 = full[full.day_idx.values == k]
        same += (len(t1) == len(t0)) and np.array_equal(t1.fill.values, t0.fill.values) and np.array_equal(t1.exit.values, t0.exit.values) and np.array_equal(t1.entry_ts.values, t0.entry_ts.values)
    print(f"   300 random days simulated alone: identical trades on {same} of 300")

    # ------------------------------------------------------------------------------------------------ 7. open vs previous close
    print("\n7. Is the open of a bar a new price or a copy of the previous close (session bars of 2013-2023, consecutive minutes)")
    sel = np.flatnonzero((np.diff(v["ts"]) == 60) & (v["ts"][1:] >= pd.Timestamp(B.START).timestamp())) + 1
    eq = v["o"][sel] == v["c"][sel - 1]
    gapbp = np.abs(v["o"][sel] / v["c"][sel - 1] - 1) * 1e4
    print(f"   pairs {len(sel)}: open == previous close on {eq.mean() * 100:.1f}%; |open - previous close| median {np.median(gapbp):.3f} bp, 95th percentile {np.percentile(gapbp, 95):.3f} bp, 99.9th {np.percentile(gapbp, 99.9):.2f} bp")
    yy = (v["ts"][sel] // (365.2425 * 86400) + 1970).astype(int)
    print("   share of opens identical to the previous close, by year:", {int(y): round(float(eq[yy == y].mean() * 100), 1) for y in np.unique(yy)})


if __name__ == "__main__":
    main()
