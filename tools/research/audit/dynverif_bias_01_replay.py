"""Verification of findings b, d, e and of the headline numbers with an INDEPENDENT implementation (dynverif_bias_mine.py).

For each state of the engine (orig = what the auditor audited, cur = the files on disk now):
  1. my clock (zoneinfo) and my NYSE calendar (published rules) against the engine's and against pandas_market_calendars;
  2. my O, PC, sigma(t), UB / LB, sizing volatility against the engine's, on every traded day;
  3. my trade list (plain Python loop over the marks) against the engine's trade list, trade for trade;
  4. the headline numbers recomputed from my own daily returns;
  5. how far the engine is from the WRITTEN specification (09:30 bar required, bar M-1 and bar M both required).

usage: dynverif_bias_01_replay.py [orig|cur|both]
"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V
import dynverif_bias_mine as MM


def calendar_check(X):
    import pandas_market_calendars as pmc
    cal = pmc.get_calendar("NYSE")
    sch = cal.schedule(start_date="2012-01-01", end_date="2023-12-31")
    sess = set(pd.DatetimeIndex(sch.index).date)
    cl = pd.DatetimeIndex(sch["market_close"]).tz_convert("America/New_York")
    early = set(d for d, c in zip(pd.DatetimeIndex(sch.index).date, cl) if (c.hour, c.minute) != (16, 0))
    early_times = sorted(set((c.hour, c.minute) for c in cl))
    mine_s = set(); mine_e = set()
    d = dt.date(2012, 1, 1)
    while d <= dt.date(2023, 12, 31):
        k = MM.session_kind(np.array([(d - dt.date(1970, 1, 1)).days]))[0]
        if k:
            mine_s.add(d)
        if k == 2:
            mine_e.add(d)
        d += dt.timedelta(days=1)
    print(f"   my NYSE rules vs pandas_market_calendars 'NYSE', 2012-2023: sessions mine {len(mine_s)}, package {len(sess)}, mine only {sorted(map(str, mine_s - sess))}, "
          f"package only {sorted(map(str, sess - mine_s))}")
    print(f"   13:00 closes: mine {len(mine_e)}, package {len(early)}, mine only {sorted(map(str, mine_e - early))}, package only {sorted(map(str, early - mine_e))}; "
          f"close times in the package: {early_times}")


def one_state(which, df):
    L, Dn = V.engines(which)
    E = V.author_run(L, Dn, "now", 0.50)
    d, dn, S, tr = E["d"], E["dn"], E["S"], E["tr"]
    X = MM.Mine(df, state=which, target_bps=0.50, cost="now")
    print(f"\n================ state = {which} ================")
    # ---------------------------------------------------------------- 1. clock and calendar
    print("1. clock and calendar")
    print(f"   my minute of the day == engine's for all {len(d.ts)} bars: {np.array_equal(X.min_bar, d.mod)}; my local day == engine's: "
          f"{np.array_equal(X.dayn_bar.astype('datetime64[D]'), d.bar_day)}; same list of local days: {np.array_equal(X.date, d.days)}")
    eng_kind = np.where(d.flatcap < 0, 0, np.where(d.flatcap < 10 ** 5, 2, 1))
    print(f"   session kind (closed / full / 13:00) identical on the {len(X.days)} days of the file: {np.array_equal(eng_kind, X.kind)}; "
          f"engine flat minute on 13:00 closes: {sorted(set(int(x) for x in d.flatcap[(d.flatcap > 0) & (d.flatcap < 10 ** 5)]))}")
    if which == "orig":
        calendar_check(X)
    per = (X.date >= np.datetime64("2013-01-01")) & (X.date < np.datetime64("2024-01-01"))
    # ---------------------------------------------------------------- 2. levels
    print("2. levels on the traded days of 2013-2023")
    print(f"   valid sessions: mine {int((X.ok & per).sum())}, engine {int((S.ok & per).sum())}, identical flags: {np.array_equal(X.ok, S.ok)}")
    k = np.flatnonzero(X.ok & S.ok & per)

    def cmp(name, a, b):
        a = np.asarray(a, float); b = np.asarray(b, float)
        one = np.isnan(a) != np.isnan(b)
        both = ~np.isnan(a) & ~np.isnan(b)
        rel = np.abs(a[both] - b[both]) / np.abs(b[both]) if both.any() else np.zeros(1)
        print(f"   {name:22s}: values compared {int(both.sum()):8d}, defined on one side only {int(one.sum()):5d}, largest relative difference {rel.max():.2e}, "
              f"exactly equal {np.mean(a[both] == b[both]) * 100:.3f}%")
        return one

    cmp("O", X.O[k], S.O[k])
    cmp("previous close", X.pc[k], S.prev_close[k])
    cmp("sizing volatility", X.vol[k], S.daily_vol(14)[k])
    sg = S.sigma(14)
    one = cmp("sigma(t)", X.sig[k], sg[k])
    if one.any():
        dd = sorted(set(str(X.date[k[i]]) for i in np.flatnonzero(one.any(axis=1))))
        print(f"      days with a sigma cell defined on one side only: {dd[:30]}")
    UB = np.full((len(X.days), MM.N), np.nan); LB = np.full((len(X.days), MM.N), np.nan)
    UB[S.day_of, S.k] = E["ub"]; LB[S.day_of, S.k] = E["lb"]
    exm = X.ex[k]
    cmp("UB at existing bars", np.where(exm, X.ub[k], np.nan), np.where(exm, UB[k], np.nan))
    cmp("LB at existing bars", np.where(exm, X.lb[k], np.nan), np.where(exm, LB[k], np.nan))
    expo_e = np.nan_to_num(np.minimum(4.0, 0.02 / S.daily_vol(14)), nan=0.0)
    print(f"   exposure: largest |mine - engine| on those days {np.abs(X.expo[k] - expo_e[k]).max():.2e}; days with exposure 0: mine {int((X.expo[k] == 0).sum())}, engine {int((expo_e[k] == 0).sum())}")
    so_e = dn.so; sc_e = dn.sc
    m13 = X.dayn_bar >= (np.datetime64("2013-01-01") - np.datetime64("1970-01-01")).astype(int)
    print(f"   'now' spreads by hand vs engine, {int(m13.sum())} bars of 2013-2023: largest |so difference| {np.abs(X.so_bar[m13] - so_e[m13]).max():.2e}, "
          f"|sc difference| {np.abs(X.sc_bar[m13] - sc_e[m13]).max():.2e} price units")
    nan_close = int((X.cash & np.isnan(X.close)).sum())
    print(f"   exchange sessions with bars but no close before the cash close (edge case of the volatility window): {nan_close}")
    # ---------------------------------------------------------------- 3. trades
    print("3. trades, mine (engine-like handling of missing minutes) vs engine")
    mt = X.simulate(strict=False)
    a = mt.set_index(["entry_ts", "dir"]); b = tr.set_index(["entry_ts", "dir"])
    com = a.index.intersection(b.index)
    print(f"   mine {len(mt)}, engine {len(tr)}, same entry bar and direction {len(com)}, mine only {len(a.index.difference(b.index))}, engine only {len(b.index.difference(a.index))}")
    if len(com):
        A_, B_ = a.loc[com], b.loc[com]
        print(f"   of the common trades: different exit bar {int((A_.exit_ts.values != B_.exit_ts.values).sum())}, different exit reason {int((A_.reason.values != B_.reason.values).sum())}, "
              f"largest |entry fill difference| {np.abs(A_.fill.values - B_.fill.values).max():.2e}, largest |exit price difference| {np.abs(A_.exit.values - B_.exit.values).max():.2e}, "
              f"fills exactly equal {np.mean(A_.fill.values == B_.fill.values) * 100:.2f}%, exits exactly equal {np.mean(A_.exit.values == B_.exit.values) * 100:.2f}%")
    lo = mt[mt["dir"] == 1]; sh = mt[mt["dir"] == -1]
    raw_o = df["o"].values; pos_in = np.searchsorted(X.ts, mt.entry_ts.values); pos_out = np.searchsorted(X.ts, mt.exit_ts.values)
    isl = mt["dir"].values == 1; r5 = mt.reason.values == 5
    buy_ok = np.all(mt.fill.values[isl] == raw_o[pos_in[isl]] + X.so_bar[pos_in[isl]]); sell_ok = np.all(mt.fill.values[~isl] == raw_o[pos_in[~isl]])
    xs_ok = np.all(mt.exit.values[isl & ~r5] == raw_o[pos_out[isl & ~r5]]); xb_ok = np.all(mt.exit.values[~isl & ~r5] == raw_o[pos_out[~isl & ~r5]] + X.so_bar[pos_out[~isl & ~r5]])
    print(f"   side of the book (raw file): {int(isl.sum())} longs bought at bid open + spread at the open: {bool(buy_ok)}; {int((~isl).sum())} shorts sold at the bid open: {bool(sell_ok)}; "
          f"longs closed at the bid open: {bool(xs_ok)}; shorts closed at bid open + spread: {bool(xb_ok)}; forced closes on the last bar: {int(r5.sum())}")
    print(f"   entry minutes: {sorted(set(int(x) for x in mt.entry_min))}")
    print(f"   exit reasons: {mt.reason.value_counts().to_dict()}; latest exit minute {int(mt.exit_min.max())}; exits after 15:59: {int((mt.exit_min > 959).sum())}; "
          f"trades on 13:00 closes: {int(np.isin(mt.day.values, np.flatnonzero(X.kind == 2)).sum())}, their latest exit minute "
          f"{int(mt.exit_min[np.isin(mt.day.values, np.flatnonzero(X.kind == 2))].max()) if np.isin(mt.day.values, np.flatnonzero(X.kind == 2)).any() else -1}")
    print(f"   trades on a day my calendar calls closed: {int((X.kind[mt.day.values] == 0).sum())}; entry and exit on different local days: "
          f"{int((MM.ny_clock(mt.entry_ts.values)[0] != MM.ny_clock(mt.exit_ts.values)[0]).sum())}")
    # ---------------------------------------------------------------- 4. headline
    print("4. headline numbers from my own trades and my own daily returns | engine")
    for name, per_ in (("DESIGN 2013-2019", V.DESIGN), ("VALID 2020-2023", V.VALID), ("2013-2023", V.ALL)):
        print(f"   {name:17s} mine   {MM.fmt(X.measure(mt, *per_))}")
        s = V.summary(Dn, E, per_)
        print(f"   {'':17s} engine {s['n']:5d} trades  {s['bp']:+7.3f} bp (se {s['se']:.2f})  Sharpe {s['sharpe_raw']:.3f}  days {s['days']}  sum {s['sum_ret']:+.8f}")
    # ---------------------------------------------------------------- 5. distance to the written specification
    print("5. written specification (decision needs bar M-1 AND bar M; session needs the 09:30 bar)")
    st = X.simulate(strict=True)
    a2 = st.set_index(["entry_ts", "dir"])
    print(f"   bar M-1 required: {len(st)} trades (engine-like {len(mt)}); same entries {len(a2.index.intersection(a.index))}, strict only {len(a2.index.difference(a.index))}, engine-like only {len(a.index.difference(a2.index))}")
    for name, per_ in (("DESIGN 2013-2019", V.DESIGN), ("VALID 2020-2023", V.VALID)):
        print(f"   {name:17s} {MM.fmt(X.measure(st, *per_))}")
    X0 = MM.Mine(df, state=which, target_bps=0.50, cost="now", open_tol=0)
    s0 = X0.simulate(strict=True)
    print(f"   and the 09:30 bar required: valid sessions {int((X0.ok & per).sum())} (with the 09:31 tolerance {int((X.ok & per).sum())}), {len(s0)} trades")
    for name, per_ in (("DESIGN 2013-2019", V.DESIGN), ("VALID 2020-2023", V.VALID)):
        print(f"   {name:17s} {MM.fmt(X0.measure(s0, *per_))}")
    return X, mt, E


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    print(V.stamp())
    df = V.raw_df()
    for w in (("orig", "cur") if which == "both" else (which,)):
        one_state(w, df)


if __name__ == "__main__":
    main()
