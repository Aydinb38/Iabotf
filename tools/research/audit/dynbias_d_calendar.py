"""d. Calendar and session boundaries of the engine (US100, paper parameters, "now" costs, 2013-2023).

Questions answered with the data:
  1. is the engine's own US calendar (holidays, 13:00 closes) the real NYSE calendar (exchange_calendars XNYS)?
  2. is anything traded on a closed day or a week-end, is a position ever carried overnight, is any exit later than
     15:59 (12:55 on a 13:00 close), are two positions ever open together?
  3. what happens when the data stops before the flat time (exit reason 5)?
  4. days with a missing 09:30 bar, days absent from the file: what is skipped, what is traded?
  5. decisions taken while the previous minute (bar M - 1) or the mark itself (bar M) has no bar;
  6. early closes; 7. previous close / daily volatility taken across a hole of the data.

usage: dynbias_d_calendar.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L, Dn = B.L, B.Dn


def hhmm(m):
    return f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def main():
    E = B.engine("now")
    d, dn, S, tr = E["d"], E["dn"], E["S"], E["tr"]
    cols = B.raw_cols()
    sessions, early, late = B.nyse_calendar("2012-01-01", "2023-12-31")
    days = d.days
    per = (days >= np.datetime64(B.START)) & (days < np.datetime64(B.END))

    # ------------------------------------------------------------------------------------------------ 1. calendar
    print("1. Engine calendar against the NYSE calendar of the exchange_calendars package (XNYS)")
    eng_closed = set()
    eng_early = {}
    for y in range(2012, 2024):
        eng_closed |= set(np.datetime64(x.date(), "D") for x in L.us_holidays(y))
        eng_early.update({np.datetime64(k.date(), "D"): v for k, v in L.us_early_closes(y).items()})
    wk = pd.bdate_range("2012-01-01", "2023-12-31")
    wkd = np.array(wk.values, dtype="datetime64[D]")
    eng_sessions = set(x for x in wkd if x not in eng_closed)
    print(f"   weekdays 2012-2023: {len(wkd)}; sessions engine {len(eng_sessions)}, XNYS {len(sessions)}; "
          f"open for the engine only {sorted(str(x) for x in eng_sessions - sessions)}; open for XNYS only {sorted(str(x) for x in sessions - eng_sessions)}")
    ee = {k: v for k, v in eng_early.items() if k in eng_sessions}
    print(f"   13:00 closes: engine {len(ee)}, XNYS {len(early)}; engine only {sorted(str(x) for x in set(ee) - set(early))}; XNYS only {sorted(str(x) for x in set(early) - set(ee))}; "
          f"close minutes engine {sorted(set(ee.values()))} XNYS {sorted(set(early.values()))}; XNYS late opens {late}")
    fc = d.flatcap
    in_file_open = np.array([x in sessions for x in days])
    print(f"   days of the file: {len(days)}; flatcap > 0 (engine trades) {int((fc > 0).sum())}; XNYS sessions {int(in_file_open.sum())}; disagreements {int(((fc > 0) != in_file_open).sum())}; "
          f"flatcap of the 13:00 closes: {sorted(set(int(x) for x in fc[(fc > 0) & (fc < 10 ** 5)]))} (= 12:55) on {int(((fc > 0) & (fc < 10 ** 5)).sum())} days")

    # ------------------------------------------------------------------------------------------------ 2. trades
    print("\n2. Trades of the engine (paper parameters, 2013-2023):", len(tr))
    ed, em = B.ny_local(tr.entry_ts.values); xd, xm = B.ny_local(tr.exit_ts.values)       # independent time conversion
    tday = ed.astype("datetime64[D]")
    is_sess = np.array([x in sessions for x in tday])
    wd = pd.DatetimeIndex(tday.astype("datetime64[ns]")).dayofweek.values
    is_early = np.array([x in early for x in tday])
    print(f"   entries on a day that is not an NYSE session: {int((~is_sess).sum())}; on a Saturday/Sunday: {int((wd >= 5).sum())}")
    print(f"   exit on another New York date than the entry (overnight): {int((ed != xd).sum())}; exit before the entry: {int((tr.exit_ts.values < tr.entry_ts.values).sum())}; "
          f"zero-length trades: {int((tr.exit_ts.values == tr.entry_ts.values).sum())}")
    print(f"   entry minutes used: {sorted(set(hhmm(x) for x in em))}")
    print(f"   entries outside the 12 marks 10:00..15:30: {int((~np.isin(em, B.MARKS)).sum())}; engine minute == independent minute: {bool(np.array_equal(em, tr.entry_min.values) and np.array_equal(xm, tr.exit_min.values))}")
    print(f"   latest exit minute on a normal day: {hhmm(xm[~is_early].max())}; exits after 15:59: {int((xm[~is_early] > 959).sum())}")
    if is_early.any():
        print(f"   trades on 13:00-close days: {int(is_early.sum())}; latest entry {hhmm(em[is_early].max())}, latest exit {hhmm(xm[is_early].max())}; exits after 12:55: {int((xm[is_early] > 775).sum())}")
    print("   exit reason -> trades:", {L.REASONS.get(int(k), k): int(v) for k, v in tr.reason.value_counts().items()},
          "| exit minute of the TIME exits:", pd.Series(xm[tr.reason.values == 3]).map(hhmm).value_counts().to_dict())
    r4 = tr.reason.values == 4
    print(f"   exits by the trailing rule outside the marks: {int((~np.isin(xm[r4], B.MARKS)).sum())}")
    o = np.argsort(tr.entry_ts.values, kind="stable")
    ent = tr.entry_ts.values[o]; ext = tr.exit_ts.values[o]
    print(f"   two positions open together (next entry before the previous exit): {int((ent[1:] < ext[:-1]).sum())}; "
          f"reversals at the same bar (entry time == previous exit time): {int((ent[1:] == ext[:-1]).sum())}")
    hold = (tr.exit_ts.values - tr.entry_ts.values) / 60.0
    print(f"   holding time in minutes: min {hold.min():.0f}, median {np.median(hold):.0f}, max {hold.max():.0f}; trades per traded day max {int(tr.groupby('day_idx').size().max())}")

    # ------------------------------------------------------------------------------------------------ 3. reason 5
    print("\n3. Positions still open when the data of the session stop (exit reason 5 = closed at the CLOSE of the last bar)")
    ts = cols["ts"]
    r5 = tr[tr.reason == 5]
    alt = []
    for _, r in r5.iterrows():
        j = int(np.searchsorted(ts, r.exit_ts))            # the last bar of the session in the raw file
        nxt = j + 1
        flat_min = 775 if np.datetime64(pd.Timestamp(r.date).date(), "D") in early else 959
        nd_, nm_ = B.ny_local(ts[nxt:nxt + 1])
        # scaled spread of the engine at the next bar (the engine's own "now" spreads, read by timestamp)
        so_next = dn.so[nxt]
        nxt_px = cols["o"][nxt] if r["dir"] == 1 else cols["o"][nxt] + so_next
        alt_ret = r["dir"] * (nxt_px - r.fill) / r.fill
        alt.append(alt_ret)
        print(f"   {pd.Timestamp(r.date).date()} dir {int(r['dir']):+d} entry {hhmm(r.entry_min)} fill {r.fill:.2f}; last bar {hhmm(r.exit_min)} (flat time {hhmm(flat_min)}), exit at its close {r.exit:.2f}, "
              f"ret {r.ret * 1e4:+.1f} bp; next bar in the file {B.fmt_ts(ts[nxt])} open {cols['o'][nxt]:.2f} -> ret {alt_ret * 1e4:+.1f} bp if closed there")
    if len(r5):
        base = tr.ret.values.copy(); altr = base.copy(); altr[(tr.reason == 5).values] = alt
        print(f"   average trade {base.mean() * 1e4:.3f} bp as simulated; {altr.mean() * 1e4:.3f} bp if those {len(r5)} trades are closed at the next bar of the file instead "
              f"(difference {(altr.mean() - base.mean()) * 1e4:+.3f} bp per trade)")

    # ------------------------------------------------------------------------------------------------ 4. skipped days
    print("\n4. NYSE sessions of 2013-2023 and what the engine does with them")
    alls = sorted(x for x in sessions if np.datetime64(B.START) <= x < np.datetime64(B.END))
    pos = {x: k for k, x in enumerate(days)}
    absent = [x for x in alls if x not in pos]
    v = S.v
    cnt = v["i1"] - v["i0"]
    firstm = np.where(cnt > 0, v["mod"][np.minimum(v["i0"], len(v["mod"]) - 1)], -1)
    lastm = np.where(cnt > 0, v["mod"][np.maximum(v["i1"] - 1, 0)], -1)
    nobar = [x for x in alls if x in pos and cnt[pos[x]] == 0]
    late_first = [(x, int(firstm[pos[x]])) for x in alls if x in pos and cnt[pos[x]] > 0 and firstm[pos[x]] > 571]
    f571 = [x for x in alls if x in pos and firstm[pos[x]] == 571]
    traded = [x for x in alls if x in pos and S.ok[pos[x]]]
    print(f"   sessions {len(alls)} = traded by the engine (Session.ok) {len(traded)} + absent from the file {len(absent)} + no bar between 09:30 and 16:00 {len(nobar)} + first bar after 09:31 {len(late_first)}")
    by_year = pd.Series([str(x)[:4] for x in absent + nobar + [a for a, _ in late_first]]).value_counts().sort_index()
    print("   sessions not traded, by year:", by_year.to_dict())
    print("   first bar after 09:31 (day skipped, known at 09:31):", [(str(a), hhmm(b)) for a, b in late_first])
    print("   first bar at 09:31 (traded, O = open of the 09:31 bar):", [str(x) for x in f571])

    # ------------------------------------------------------------------------------------------------ 5. gaps at the marks
    print("\n5. Decision marks and missing bars (traded days of 2013-2023, 12 marks a day up to the flat time)")
    okd = np.flatnonzero(S.ok & per)
    n_clean = n_prev_old = n_mark_missing = n_total = 0
    stale = []
    trade_entry = set(zip(tr.day_idx.values.tolist(), tr.entry_min.values.tolist()))
    trade_exit = set(zip(tr.day_idx.values.tolist(), tr.exit_min.values.tolist()))
    ent_old = ext_old = 0
    miss_flat = []
    full_days = 0
    for k in okd:
        a, b = v["i0"][k], v["i1"][k]
        mins = v["mod"][a:b]
        flat = min(959, fc[k])
        has = set(mins.tolist())
        if len(mins) == (flat + 1 - 570 if fc[k] < 10 ** 5 else 390):
            full_days += 1
        if not any(m >= flat for m in mins):
            miss_flat.append(str(days[k]))
        for M in B.MARKS:
            if M >= flat:
                continue
            n_total += 1
            if M not in has:
                n_mark_missing += 1
                continue
            q = int(np.searchsorted(mins, M))
            prev = int(mins[q - 1]) if q > 0 else -1
            if prev == M - 1:
                n_clean += 1
            else:
                n_prev_old += 1
                stale.append(M - prev)
                ent_old += (int(k), M) in trade_entry
                ext_old += (int(k), M) in trade_exit
    print(f"   (day, mark) pairs: {n_total}; bar M and bar M-1 both present: {n_clean} ({n_clean / n_total * 100:.2f}%); "
          f"bar M missing (the engine takes no decision at that mark): {n_mark_missing} ({n_mark_missing / n_total * 100:.2f}%); "
          f"bar M present but bar M-1 missing (the engine uses the last existing bar): {n_prev_old} ({n_prev_old / n_total * 100:.2f}%)")
    if stale:
        print(f"   age of the bar used when M-1 is missing: median {np.median(stale):.0f} min, max {np.max(stale)} min; entries taken on such a mark: {ent_old}, exits: {ext_old}")
    print(f"   traded days: {len(okd)}; with every minute of the session present: {full_days}; days without any bar at/after the flat time: {len(miss_flat)} {miss_flat}")
    # performance with / without the incomplete days
    nb = (v["i1"] - v["i0"])
    exp_n = np.where(fc < 10 ** 5, 210, 390)
    missing = exp_n - np.minimum(nb, exp_n)
    lev = B.exposure(S)
    for name, sel in (("all traded days", np.ones(len(days), bool)), ("days with at most 5 missing minutes", missing <= 5), ("days with more than 5 missing minutes", missing > 5)):
        t = tr[sel[tr.day_idx.values]]
        nd_ = int((S.ok & per & sel).sum())
        if len(t):
            print(f"   {name}: {nd_} days, {len(t)} trades, average {t.ret.mean() * 1e4:+.2f} bp per trade, sum of exposure-weighted returns {np.sum(t.ret.values * lev[t.day_idx.values]) * 100:+.1f}%")

    # ------------------------------------------------------------------------------------------------ 6. early closes
    print("\n6. 13:00 closes inside 2013-2023")
    ec = [k for k in np.flatnonzero(S.ok & per) if fc[k] < 10 ** 5]
    const_after = all(np.all(S.C[k, 210:] == S.C[k, 209]) or np.all(np.isnan(S.C[k, 210:])) for k in ec)
    t = tr[np.isin(tr.day_idx.values, ec)]
    print(f"   days {len(ec)}; trades {len(t)}; C profile frozen after 12:59 on all of them: {const_after}; cash close used = close of the last bar before 13:00: "
          f"{all(S.close[k] == S.C[k, 209] for k in ec)}; exits: {t.exit_min.map(hhmm).value_counts().to_dict()}")

    # ------------------------------------------------------------------------------------------------ 7. holes
    print("\n7. Previous close and daily volatility taken across a hole of the data")
    okall = np.flatnonzero(S.ok)
    sess_sorted = np.array(sorted(sessions))
    rank = {x: n for n, x in enumerate(sess_sorted)}
    gaps = []
    for q in range(1, len(okall)):
        k, kp = okall[q], okall[q - 1]
        if not per[k]:
            continue
        miss = rank[days[k]] - rank[days[kp]] - 1          # NYSE sessions between the "previous close" used and today
        if miss > 0:
            gaps.append((k, kp, miss))
    gk = np.array([g[0] for g in gaps])
    t = tr[np.isin(tr.day_idx.values, gk)]
    print(f"   traded days whose 'previous close' is NOT the close of the previous NYSE session: {len(gaps)} (sessions skipped in between: "
          f"{pd.Series([g[2] for g in gaps]).value_counts().sort_index().to_dict()}); trades on those days: {len(t)}, average {t.ret.mean() * 1e4 if len(t) else 0:+.2f} bp")
    big = [g for g in gaps if g[2] >= 3]
    for k, kp, miss in big:
        print(f"      {days[k]}: previous close taken from {days[kp]} ({miss} sessions missing in between), PC {S.prev_close[k]:.2f} vs open {S.O[k]:.2f} ({(S.O[k] / S.prev_close[k] - 1) * 100:+.2f}%), trades that day: {int((tr.day_idx.values == k).sum())}")
    # days whose 14-return volatility window contains a return across a hole
    okpos = {k: n for n, k in enumerate(okall)}
    holeq = set(okpos[g[0]] for g in gaps)
    aff = [k for k in okall if per[k] and any((okpos[k] - j) in holeq for j in range(1, 15))]
    t = tr[np.isin(tr.day_idx.values, aff)]
    print(f"   traded days whose 14-day volatility window contains a return measured across a hole: {len(aff)} of {int((S.ok & per).sum())}; trades on them: {len(t)}; "
          f"mean exposure on those days {lev[aff].mean():.2f} vs {lev[np.flatnonzero(S.ok & per)].mean():.2f} on all days")


if __name__ == "__main__":
    main()
