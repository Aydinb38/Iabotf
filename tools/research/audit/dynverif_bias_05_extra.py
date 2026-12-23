"""Independent checks for findings c (clock) and d (calendar), and measurements the audit did not make
(combined stresses, Sharpe of the late-execution variants, a few counts). Own code only (dynverif_bias_mine):
neither oprlib / oprdyn nor any dynbias_ module is imported.

usage: dynverif_bias_05_extra.py <orig|cur> [clock,calendar,stress,counts]
"""
import datetime as dt
import os
import sys
import time
import zoneinfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V
import dynverif_bias_mine as MM

DES, VAL, ALL = V.DESIGN, V.VALID, V.ALL


def stat(m, tr, per, mask=None):
    lo, hi = np.datetime64(per[0]), np.datetime64(per[1])
    sel = m.ok & (m.date >= lo) & (m.date < hi)
    if mask is not None:
        sel = sel & mask
    t = tr[sel[tr["day"].values]]
    r = np.zeros(len(m.days))
    np.add.at(r, t["day"].values, t["ret"].values * m.expo[t["day"].values])
    x = r[sel]
    bp = t["ret"].values * 1e4
    return dict(days=int(sel.sum()), n=len(t), bp=float(bp.mean()), sharpe=float(x.mean() / x.std(ddof=1) * np.sqrt(252)))


def two(m, tr, mask=None):
    a, b = stat(m, tr, DES, mask), stat(m, tr, VAL, mask)
    return f"{a['n']:5d} trades {a['bp']:+6.2f} bp Sharpe {a['sharpe']:5.2f}  |  {b['n']:5d} trades {b['bp']:+6.2f} bp Sharpe {b['sharpe']:5.2f}"


def clock(df, m):
    print("\n=== clock (finding c), own conversion with the IANA rules of the standard library =================")
    P = m.P
    rng = (P["h"] - P["l"]) / P["c"] * 1e4
    dpos = np.searchsorted(m.days, m.dayn_bar)
    per = (m.date >= np.datetime64(ALL[0])) & (m.date < np.datetime64(ALL[1]))
    okbar = (m.ok & per)[dpos]
    month = (m.date.astype("datetime64[M]").astype(int) % 12 + 1)[dpos]
    lab = lambda x_: f"{x_ // 60:02d}:{x_ % 60:02d}"
    print(f"   median 1-minute range (bp) on the {int((m.ok & per).sum())} traded days: " + "  ".join(f"{lab(L)}: {np.median(rng[okbar & (m.min_bar == L)]):.2f}" for L in (568, 569, 570, 571, 572))
          + "     aud: 4.33 / 4.15 / 12.16 / 11.19 / 10.38")
    out = []
    for mo in range(1, 13):
        a = np.median(rng[okbar & (m.min_bar == 569) & (month == mo)]); b = np.median(rng[okbar & (m.min_bar == 570) & (month == mo)])
        out.append(f"{mo}: {a:.2f}->{b:.2f}")
    print("   09:29 -> 09:30 by calendar month: " + "  ".join(out) + "     aud: January 4.97 -> 12.54, July 3.59 -> 11.58")
    # where does the largest range of 09:00-10:00 sit
    nd = len(m.days)
    D = np.full((nd, 1440), np.nan); D[dpos, m.min_bar] = rng
    win = D[:, 540:600]
    okd = np.flatnonzero(m.ok & per)
    arg = np.nanargmax(np.where(np.isnan(win[okd]), -1.0, win[okd]), axis=1) + 540
    print(f"   minute carrying the largest range of 09:00-10:00: 09:29 on {np.mean(arg == 569) * 100:.1f}% of the days, 09:30 on {np.mean(arg == 570) * 100:.1f}%, 09:31 on {np.mean(arg == 571) * 100:.1f}%; before 09:30 on {np.mean(arg < 570) * 100:.1f}%     aud: 09:29 0.1%, 09:30 17.5%")
    # weeks where the United States and Europe are on different daylight-saving regimes
    ny = zoneinfo.ZoneInfo("America/New_York"); ldn = zoneinfo.ZoneInfo("Europe/London")
    def gap_h(dn):
        t_ = dt.datetime(1970, 1, 1, 15, tzinfo=dt.timezone.utc) + dt.timedelta(days=int(dn))
        return (t_.astimezone(ldn).utcoffset() - t_.astimezone(ny).utcoffset()).total_seconds() / 3600
    gap = np.array([gap_h(x_) for x_ in m.days[okd]])
    mis = gap != 5.0
    def step(t0_, rows, w=15):
        """median range of the w minutes starting at the label / median range of the w minutes before it (NaN when a side has fewer than 3 bars)"""
        a_ = D[rows][:, t0_:t0_ + w]; b_ = D[rows][:, t0_ - w:t0_]
        out = np.full(len(rows), np.nan)
        good = ((~np.isnan(a_)).sum(axis=1) >= 3) & ((~np.isnan(b_)).sum(axis=1) >= 3)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[good] = np.nanmedian(a_[good], axis=1) / np.nanmedian(b_[good], axis=1)
        out[~np.isfinite(out)] = np.nan
        return out
    for name, rows in (("mismatch weeks", okd[mis]), ("all other days", okd[~mis])):
        s8, s9, s10 = step(510, rows), step(570, rows), step(630, rows)
        fin = ~np.isnan(s8) & ~np.isnan(s9) & ~np.isnan(s10)
        best = np.argmax(np.vstack([s8[fin], s9[fin], s10[fin]]), axis=0)
        print(f"   {name}: {len(rows)} traded days ({int(fin.sum())} measurable); step (median range of the 15 minutes from the label / of the 15 minutes before) median at 08:30 {np.nanmedian(s8):.2f}, at 09:30 {np.nanmedian(s9):.2f}, at 10:30 {np.nanmedian(s10):.2f}; "
              f"09:30 is the largest of the three on {np.mean(best == 1) * 100:.0f}% of the days; step at 09:30 > 1.5 on {np.mean(s9[~np.isnan(s9)] > 1.5) * 100:.0f}%, at 08:30 on {np.mean(s8[~np.isnan(s8)] > 1.5) * 100:.0f}%, at 10:30 on {np.mean(s10[~np.isnan(s10)] > 1.5) * 100:.0f}%"
              + ("     aud: 168 days; 1.17 / 3.28 / 0.98; 95%; 98% / 26% / 2%" if name.startswith("mis") else "     aud: winter 1.18 / 3.51 / 0.96, 93%; summer 1.20 / 3.46 / 0.94, 93%"))
    yrs = pd.Series((m.date[okd[mis]].astype("datetime64[Y]").astype(int) + 1970)).value_counts().sort_index().to_dict()
    print(f"      mismatch days by year: {yrs}     aud: 2013: 5, 2014: 20, 2015: 20, 2016: 14, 2017: 15, 2018: 15, 2019: 20, 2020: 14, 2021: 15, 2022: 15, 2023: 15")
    md = m.date[okd[mis]]
    print("      first and last mismatch day of each year: " + "  ".join(f"{y}: {str(md[(md.astype('datetime64[Y]').astype(int) + 1970) == y].min())[5:]}..{str(md[(md.astype('datetime64[Y]').astype(int) + 1970) == y].max())[5:]}" for y in sorted(yrs)))
    # is ts the OPEN time of the bar ? scheduled releases at 08:30:00 (first Friday of the month: employment report)
    wd = np.array([(dt.date(1970, 1, 1) + dt.timedelta(days=int(x_))).weekday() for x_ in m.days])
    dom = (m.date - m.date.astype("datetime64[M]")).astype(int) + 1
    ff = np.flatnonzero((wd == 4) & (dom <= 7) & per)
    print(f"   first Fridays of the month ({len(ff)} days with bars): median range (bp) " + "  ".join(f"{lab(L)}: {np.nanmedian(D[ff, L]):.1f}" for L in (507, 508, 509, 510, 511, 512))
          + "     aud: 116 days, 4.6 at 08:29, 22.3 at 08:30")
    big = np.nanargmax(np.where(np.isnan(D[ff][:, 500:520]), -1.0, D[ff][:, 500:520]), axis=1) + 500
    print(f"      largest range of 08:20-08:39 on those days: in the bar labelled 08:29 on {np.mean(big == 509) * 100:.0f}%, 08:30 on {np.mean(big == 510) * 100:.0f}%, 08:31 on {np.mean(big == 511) * 100:.0f}%")
    # the 150 largest 08:30 bursts of the whole file
    alld = np.flatnonzero(per)
    mx = np.nanmax(np.where(np.isnan(D[alld][:, 509:512]), -1.0, D[alld][:, 509:512]), axis=1)
    top = alld[np.argsort(-mx)[:150]]
    wh = np.nanargmax(np.where(np.isnan(D[top][:, 509:512]), -1.0, D[top][:, 509:512]), axis=1)
    print(f"   150 days with the largest range around 08:30: the largest bar is labelled 08:29 on {int((wh == 0).sum())}, 08:30 on {int((wh == 1).sum())}, 08:31 on {int((wh == 2).sum())}     aud: 127 in 08:30, 6 in 08:31")
    # first bar after a pause of the CFD
    ts = m.ts
    g = np.flatnonzero(np.diff(ts) >= 45 * 60) + 1
    mi = m.min_bar[g] % 30
    print(f"   pauses of 45 minutes or more: {len(g)}; first bar after the pause labelled :00 or :30 on {np.mean(mi == 0) * 100:.1f}%, :01 or :31 on {np.mean(mi == 1) * 100:.1f}%; whole minutes only: {bool(np.all(ts % 60 == 0))}; strictly increasing: {bool(np.all(np.diff(ts) > 0))}"
          "     aud: 3058 pauses, 84.9%, 0.9%")
    # tick-volume burst at the open as a second witness (not used by the auditor)
    vol = df["vol"].values.astype(float)
    print("   median tick volume on traded days: " + "  ".join(f"{lab(L)}: {np.median(vol[okbar & (m.min_bar == L)]):.1f}" for L in (568, 569, 570, 571, 572)))


def calendar(df, m, tr):
    print("\n=== calendar (finding d) ===========================================================================")
    per = (m.date >= np.datetime64(ALL[0])) & (m.date < np.datetime64(ALL[1]))
    has = m.ex.any(axis=1)
    non = per & (m.kind == 0) & has
    wd = np.array([(dt.date(1970, 1, 1) + dt.timedelta(days=int(x_))).weekday() for x_ in m.days])
    print(f"   days of 2013-2023 that are not exchange sessions but have bars between 09:30 and 16:00: {int(non.sum())} (weekdays {int((non & (wd < 5)).sum())}, weekend {int((non & (wd >= 5)).sum())}); trades on them: {int(non[tr['day'].values].sum())}     aud: 67 (65 + 2); 0")
    early = per & (m.kind == 2)
    te = tr[early[tr["day"].values]]
    print(f"   13:00 closes inside 2013-2023 with bars: {int(early.sum())}, traded {int((early & m.ok).sum())}; trades on them {len(te)}, latest entry {te['entry_min'].max() // 60}:{te['entry_min'].max() % 60:02d}, latest exit {te['exit_min'].max() // 60}:{te['exit_min'].max() % 60:02d}     aud: 23; 11 trades; 12:30; 12:55")
    r = tr["reason"].values; xm = tr["exit_min"].values
    print(f"   exits: decision exits {int((r == 4).sum())}, time exits {int((r == 3).sum())} (at 15:59: {int(((r == 3) & (xm == 959)).sum())}, at 12:55: {int(((r == 3) & (xm == 775)).sum())}), data stop {int((r == 5).sum())}; latest exit minute {xm.max()}; "
          f"entries outside the 12 marks {int((~np.isin(tr['entry_min'].values, V.MARKS)).sum())}     aud: 1540 / 781 (776 + 5) / 5; 959; 0")
    t = tr.sort_values("entry_ts")
    nxt_in = t["entry_ts"].values[1:]; prev_out = t["exit_ts"].values[:-1]
    print(f"   two positions together: {int((nxt_in < prev_out).sum())}; reversals on the same bar: {int((nxt_in == prev_out).sum())}; exit on another day than the entry: {int((m.dayn_bar[np.searchsorted(m.ts, t['exit_ts'].values)] != m.dayn_bar[np.searchsorted(m.ts, t['entry_ts'].values)]).sum())}; "
          f"exit not after the entry: {int((t['exit_ts'].values <= t['entry_ts'].values).sum())}     aud: 0; 5; 0; 0")


def stress(df, state, m, tr):
    print("\n=== combined stresses (not in the audit): same rule, less favourable execution =====================")
    print("   variant                                                         DESIGN 2013-2019                    |  VALID 2020-2023")
    print(f"   reported setting (0.50 bp, fill at the open of bar M)          {two(m, tr)}")
    # entry one bar late only (same signals, same exits)
    d = tr["day"].values; e = tr["entry_min"].values - 570
    n1 = np.array([(lambda ex, x_: x_ + 1 + int(np.flatnonzero(ex[x_ + 1:])[0]) if ex[x_ + 1:].any() else x_)(m.ex[a], b) for a, b in zip(d, e)])
    t2 = tr.copy()
    t2["fill"] = np.where(tr["dir"].values == 1, m.M["o"][d, n1] + m.SO[d, n1], m.M["o"][d, n1])
    t2["ret"] = t2["dir"] * (t2["exit"] - t2["fill"]) / t2["fill"]
    print(f"   0.50 bp, entry filled at the open of the next bar               {two(m, t2)}")
    t3 = m.simulate(exec_delay=1)
    print(f"   0.50 bp, every order filled one bar late                        {two(m, t3)}")
    m10 = MM.Mine(df, state=state, target_bps=1.0, cost="now")
    a10 = m10.simulate(); b10 = m10.simulate(exec_delay=1)
    print(f"   1.00 bp, fill at the open of bar M                              {two(m10, a10)}")
    print(f"   1.00 bp, every order filled one bar late                        {two(m10, b10)}")
    nb = m.ex.sum(axis=1); exp_n = np.where(m.kind == 2, 210, 390); clean = (exp_n - np.minimum(nb, exp_n)) <= 5
    print(f"   1.00 bp, one bar late, days with at most 5 missing minutes      {two(m10, b10, clean)}")
    m15 = MM.Mine(df, state=state, target_bps=1.5, cost="now")
    print(f"   1.50 bp, every order filled one bar late                        {two(m15, m15.simulate(exec_delay=1))}")
    R0, R1 = [], []
    for k in range(30):
        ta = m10.simulate(first=600 + k); tb = m10.simulate(first=600 + k, exec_delay=1)
        R0.append((stat(m10, ta, DES)["bp"], stat(m10, ta, DES)["sharpe"], stat(m10, ta, VAL)["bp"], stat(m10, ta, VAL)["sharpe"]))
        R1.append((stat(m10, tb, DES)["bp"], stat(m10, tb, DES)["sharpe"], stat(m10, tb, VAL)["bp"], stat(m10, tb, VAL)["sharpe"]))
    R0, R1 = np.array(R0), np.array(R1)
    print(f"   1.00 bp, mean of the 30 decision grids, fill at the open        DESIGN {R0[:, 0].mean():+.2f} bp Sharpe {R0[:, 1].mean():.2f} (min {R0[:, 1].min():.2f}, max {R0[:, 1].max():.2f})  |  VALID {R0[:, 2].mean():+.2f} bp Sharpe {R0[:, 3].mean():.2f} (min {R0[:, 3].min():.2f}, max {R0[:, 3].max():.2f})")
    print(f"   1.00 bp, mean of the 30 decision grids, one bar late            DESIGN {R1[:, 0].mean():+.2f} bp Sharpe {R1[:, 1].mean():.2f} (min {R1[:, 1].min():.2f}, max {R1[:, 1].max():.2f})  |  VALID {R1[:, 2].mean():+.2f} bp Sharpe {R1[:, 3].mean():.2f} (min {R1[:, 3].min():.2f}, max {R1[:, 3].max():.2f})")
    print(f"   one bar late against fill at the open, per grid offset (1.00 bp): DESIGN mean change {np.mean(R1[:, 0] - R0[:, 0]):+.2f} bp per trade (k=0: {R1[0, 0] - R0[0, 0]:+.2f}); VALID {np.mean(R1[:, 2] - R0[:, 2]):+.2f} (k=0: {R1[0, 2] - R0[0, 2]:+.2f})")


def counts(df, state, m, tr):
    print("\n=== counts ============================================================================================")
    per = (m.date >= np.datetime64(ALL[0])) & (m.date < np.datetime64(ALL[1]))
    okp = m.ok & per
    nb = m.ex.sum(axis=1)
    full_aud = okp & (m.kind == 1) & (nb == 390)                       # what the formula of dynbias_d_calendar.py can count
    full_short = okp & (m.kind == 2) & (m.ex[:, :210].sum(axis=1) == 210)
    print(f"   traded days with every minute present: full days {int(full_aud.sum())} + 13:00-close days complete until 12:59 {int(full_short.sum())} = {int(full_aud.sum() + full_short.sum())}; 13:00-close days traded: {int((okp & (m.kind == 2)).sum())}"
          "     aud (d, section 5): 2404; aud (g, section 1): 1442 + 983 = 2425")
    ts2 = m.simulate(strict=True)
    key = lambda t_: set(zip(t_["day"].values.tolist(), t_["entry_min"].values.tolist(), t_["exit_min"].values.tolist(), np.round(t_["exit"].values, 6).tolist()))
    a, b = key(tr), key(ts2)
    print(f"   literal rule (bar M-1 and bar M required) against the engine rule: trades {len(ts2)} vs {len(tr)}; days with any different trade (entry or exit) {len(set(x_[0] for x_ in a ^ b))}: "
          f"{sorted(str(m.date[x_])[:10] for x_ in set(y[0] for y in a ^ b))}     aud: 13 days, 2013-10-11 .. 2016-05-17")
    for name, pr in (("DESIGN", DES), ("VALID", VAL)):
        s0, s1 = stat(m, tr, pr), stat(m, ts2, pr)
        print(f"      {name}: engine rule {s0['n']} trades {s0['bp']:+.3f} bp Sharpe {s0['sharpe']:.3f} | literal rule {s1['n']} trades {s1['bp']:+.3f} bp Sharpe {s1['sharpe']:.3f}")
    # how much of the difference between the two states of the engine sits on a few days
    r = np.zeros(len(m.days)); np.add.at(r, tr["day"].values, tr["ret"].values * 1e4)
    yy = m.date.astype("datetime64[Y]").astype(int) + 1970
    v = np.flatnonzero(okp & (yy >= 2020))
    order = v[np.argsort(-np.abs(r[v]))[:5]]
    print("   VALID, the 5 days with the largest |sum of trade returns| (bp): " + "  ".join(f"{m.date[k]}: {r[k]:+.0f}" for k in order) + f"   (VALID total {r[v].sum():+.0f} bp)")


if __name__ == "__main__":
    state = sys.argv[1] if len(sys.argv) > 1 else "orig"
    which = sys.argv[2].split(",") if len(sys.argv) > 2 else ["clock", "calendar", "stress", "counts"]
    t0 = time.time()
    print(V.stamp(state) + "  (this script imports neither oprlib nor oprdyn)")
    assert "oprlib" not in sys.modules and "oprdyn" not in sys.modules
    df = V.raw_df()
    m = MM.Mine(df, state=state, target_bps=0.5, cost="now")
    tr = m.simulate()
    if "clock" in which:
        clock(df, m)
    if "calendar" in which:
        calendar(df, m, tr)
    if "stress" in which:
        stress(df, state, m, tr)
    if "counts" in which:
        counts(df, state, m, tr)
    print(f"\nelapsed {time.time() - t0:.0f} s")
