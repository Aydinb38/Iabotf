"""The audit measured the paper call (no protective stop, flat at 15:59). The configuration that is frozen in
tools/research/opr_dyn_report.py and in the Expert Advisor is different: protective stop at 1.0 x daily volatility,
flat at 15:55, days without a known daily volatility not traded. This script measures, on data/idx_dv only and with
the COMMITTED engine, what that changes and how sensitive it is to the two settings the audit never saw.

Nothing here is an independent implementation: it is the engine itself, called as opr_dyn_report.simulate() calls it
(the call is rewritten below so that the report script, which can read the holdout, is never imported).

usage: dynverif_bias_09_frozen_cfg.py [sections, default 1,2,3,4]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V

CFG = dict(lookback=14, vm=1.0, first=30, step=30, flat=5, trail=3, stop_k=1.0, vol_n=14)      # copied from opr_dyn_report.py
PERIODS = (("DESIGN", V.DESIGN), ("VALID", V.VALID))


def simulate(Dn, data, period, slip_bps=0.0, tradable=True, **over):
    c = dict(CFG, **over)
    s = Dn.Session(data)
    ub, lb = s.noise_bands(c["lookback"], c["vm"])
    mask = data.subset(*period)
    if tradable:
        mask = mask & s.tradable(c["vol_n"])
    sd = c["stop_k"] * s.daily_vol(c["vol_n"]) * s.O if c["stop_k"] > 0 else None
    tr = Dn.run_dyn(s, ub, lb, days_mask=mask, stop_dist=sd, first=data.open_min + c["first"], step=c["step"], xstep=c["step"],
                    last_entry=data.close_min, flat_time=data.close_min - c["flat"], trail=c["trail"], slip_bps=slip_bps)
    dr = Dn.daily_returns(tr, s, sizing="vol", target=0.02, max_lev=4.0, vol_n=c["vol_n"], days_mask=mask)
    x = np.asarray(dr, dtype=float)
    sh = float(x.mean() / x.std(ddof=1) * np.sqrt(252)) if len(x) > 1 and x.std(ddof=1) > 0 else float("nan")
    r = tr["ret"].values
    return dict(n=len(tr), bp=float(r.mean() * 1e4) if len(r) else float("nan"), sharpe=sh, days=len(x), stops=int((tr["reason"].values == 1).sum()),
                stop_bp=float(r[tr["reason"].values == 1].mean() * 1e4) if (tr["reason"].values == 1).any() else float("nan"),
                sum=float(x.sum() * 100), worst=float(x.min() * 100) if len(x) else float("nan"), tr=tr, dr=dr)


def line(a, b):
    return (f"{a['n']:5d} trades {a['bp']:+6.2f} bp Sharpe {a['sharpe']:5.2f} stops {a['stops']:4d} worst day {a['worst']:+6.2f}%  |  "
            f"{b['n']:5d} trades {b['bp']:+6.2f} bp Sharpe {b['sharpe']:5.2f} stops {b['stops']:4d} worst day {b['worst']:+6.2f}%")


def main(sections):
    t0 = time.time()
    L, Dn = V.engines("cur")
    print(V.stamp("cur"))
    base = L.load("US100", idx_dir=V.IDX_DV)
    now = L.with_costs(base, "now", target_bps=0.50)

    def both(data=now, **kw):
        return [simulate(Dn, data, per, **kw) for _, per in PERIODS]

    if 1 in sections:
        print("\n1. From the audited call to the frozen configuration (committed engine, 'now' 0.50 bp, sizing 2% / 4x)        DESIGN 2013-2019  |  VALID 2020-2023")
        a, b = both(stop_k=0.0, flat=1, tradable=False)
        print(f"   paper call audited (no stop, flat 15:59, all valid days)   {line(a, b)}")
        a, b = both(stop_k=0.0, flat=1)
        print(f"   + only days with a known daily volatility                  {line(a, b)}")
        a, b = both(stop_k=0.0, flat=5)
        print(f"   + flat at 15:55                                            {line(a, b)}")
        a, b = both()
        print(f"   + protective stop 1.0 x daily volatility = FROZEN          {line(a, b)}")
        fa, fb = a, b
        print(f"      frozen configuration: days {fa['days']} | {fb['days']}; average return of a stopped trade {fa['stop_bp']:+.1f} bp | {fb['stop_bp']:+.1f} bp; "
              f"sum of daily returns {fa['sum']:+.1f}% | {fb['sum']:+.1f}%")

    if 2 in sections:
        print("\n2. Sensitivity to the stop multiple (frozen configuration otherwise)                                       DESIGN 2013-2019  |  VALID 2020-2023")
        res = {}
        for k in (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0):
            a, b = both(stop_k=k)
            res[k] = (a, b)
            print(f"   stop {k:4.2f} x daily volatility{'  <- frozen' if k == 1.0 else '           '}                       {line(a, b)}")
        ks = sorted(res)
        for i, name in ((0, "DESIGN"), (1, "VALID")):
            sh = np.array([res[k][i]["sharpe"] for k in ks])
            order = np.argsort(-sh)
            print(f"   {name}: Sharpe by stop multiple {dict(zip(ks, np.round(sh, 2).tolist()))}; best {ks[order[0]]}; rank of 1.0: {int(np.where(np.array(ks)[order] == 1.0)[0][0]) + 1} of {len(ks)}")
        # where does the gain of the stop come from? day by day, frozen against no stop
        for i, (name, per) in enumerate(PERIODS):
            d1 = res[1.0][i]["dr"]; d0 = res[0.0][i]["dr"]
            diff = (d1 - d0) * 100
            top = diff.abs().sort_values(ascending=False).head(5)
            print(f"   {name}: daily return with the stop minus without: sum {diff.sum():+.1f}% of equity over {int((diff != 0).sum())} days that differ; "
                  f"the 5 largest: " + "  ".join(f"{str(ix)[:10]}: {diff[ix]:+.2f}%" for ix in top.index)
                  + f"; without those 5 days the sum is {diff.sum() - diff[top.index].sum():+.1f}%")
            yr = diff.groupby(diff.index.year).sum()
            print(f"      by year: " + "  ".join(f"{y}: {v:+.1f}" for y, v in yr.items()))

    if 3 in sections:
        print("\n3. Frozen configuration: cost level and slippage on every fill                                              DESIGN 2013-2019  |  VALID 2020-2023")
        for bps in (0.5, 1.0, 1.5):
            data = now if bps == 0.5 else L.with_costs(base, "now", target_bps=bps)
            a, b = both(data=data)
            print(f"   'now' {bps:.2f} bp                                              {line(a, b)}")
        hist = both(data=base)
        print(f"   spreads as recorded                                        {line(*hist)}")
        for sl in (0.25, 0.5, 1.0):
            a, b = both(slip_bps=sl)
            print(f"   0.50 bp + {sl:.2f} bp of slippage on every fill (stops included) {line(a, b)}")
        data = L.with_costs(base, "now", target_bps=1.0)
        a, b = both(data=data, slip_bps=0.5)
        print(f"   1.00 bp + 0.50 bp of slippage on every fill                {line(a, b)}")

    if 4 in sections:
        print("\n4. Frozen configuration on the 30 decision grids (first decision 10:00 + k minutes, same step)")
        rows = []
        for k in range(30):
            a, b = both(first=30 + k)
            rows.append((k, a["bp"], a["sharpe"], b["bp"], b["sharpe"]))
        R = np.array(rows)
        for j, name in ((2, "DESIGN Sharpe"), (4, "VALID Sharpe"), (1, "DESIGN bp per trade"), (3, "VALID bp per trade")):
            v = R[:, j]
            print(f"   {name}: k=0 {v[0]:+.2f}, rank {int((v > v[0]).sum()) + 1} of 30; min {v.min():+.2f}, median {np.median(v):+.2f}, mean {v.mean():+.2f}, max {v.max():+.2f}; positive on {int((v > 0).sum())} of 30")
        print("   k: DESIGN Sharpe | VALID Sharpe   " + "  ".join(f"{int(r[0])}: {r[2]:.2f}|{r[4]:.2f}" for r in rows))
    if 5 in sections:
        print("\n5. Sensitivity to the flat time (minutes before the 16:00 close; frozen configuration otherwise, early closes keep 12:55)")
        print("   flat time                                                  DESIGN 2013-2019  |  VALID 2020-2023")
        res = {}
        for fl in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 20, 25, 30):
            a, b = both(flat=fl)
            res[fl] = (a, b)
            hh = 960 - fl
            print(f"   {hh // 60}:{hh % 60:02d}{'  <- frozen' if fl == 5 else '  <- audited call' if fl == 1 else '':18s}                           {line(a, b)}")
        fls = sorted(res)
        for i, name in ((0, "DESIGN"), (1, "VALID")):
            sh = np.array([res[f][i]["sharpe"] for f in fls]); bp = np.array([res[f][i]["bp"] for f in fls])
            print(f"   {name}: Sharpe min {sh.min():.2f} (flat {fls[int(sh.argmin())]} min before the close), max {sh.max():.2f} (flat {fls[int(sh.argmax())]}); rank of 15:55: {int((sh > res[5][i]['sharpe']).sum()) + 1} of {len(fls)}; "
                  f"bp per trade min {bp.min():+.2f}, max {bp.max():+.2f}")

    if 6 in sections:
        print("\n6. The last four minutes: trades of the frozen configuration that are closed by the clock at 15:55, and what the bid did from the open of 15:55 to the open of 15:59")
        import dynverif_bias_mine as MM
        m = MM.Mine(V.raw_df(), state="cur", target_bps=0.5, cost="now")
        o = m.M["o"]
        for i, (name, per) in enumerate(PERIODS):
            r = simulate(Dn, now, per)
            tr = r["tr"]
            held = tr[(tr["reason"].values == 3) & (tr["exit_min"].values == 955)]
            di = np.searchsorted(m.date, held["date"].values.astype("datetime64[D]"))
            mv = held["dir"].values * (o[di, 959 - 570] - o[di, 955 - 570]) / held["fill"].values * 1e4
            okv = ~np.isnan(mv)
            mv = mv[okv]; hd = held[okv]
            expo = m.expo[di[okv]]
            se = mv.std(ddof=1) / np.sqrt(len(mv))
            order = np.argsort(-np.abs(mv))[:5]
            yrs = pd.Series(mv, index=pd.DatetimeIndex(hd["date"].values).year).groupby(level=0).agg(["sum", "count", "mean"])
            print(f"   {name}: {len(held)} trades closed by the clock at 15:55 ({len(mv)} with a 15:59 bar); move 15:55 -> 15:59 in the direction of the trade: mean {mv.mean():+.2f} bp (se {se:.2f}, t {mv.mean() / se:+.2f}), "
                  f"median {np.median(mv):+.2f}, positive on {np.mean(mv > 0) * 100:.0f}%; sum {mv.sum():+.0f} bp of trade return, {np.sum(mv * expo) / 100:+.1f}% of equity")
            print("      the 5 largest: " + "  ".join(f"{str(hd['date'].values[j])[:10]}: {mv[j]:+.0f}" for j in order) + f"; without them the sum is {mv.sum() - mv[order].sum():+.0f} bp")
            print("      by year (sum bp / trades / mean bp): " + "  ".join(f"{y}: {row['sum']:+.0f}/{int(row['count'])}/{row['mean']:+.2f}" for y, row in yrs.iterrows()))
            lg = hd["dir"].values > 0
            print(f"      longs {int(lg.sum())}: mean {mv[lg].mean():+.2f} bp; shorts {int((~lg).sum())}: mean {mv[~lg].mean():+.2f} bp")
        # the same four minutes for every session, whatever the position: is there a drift at the close?
        per_all = (m.date >= np.datetime64("2013-01-01")) & (m.date < np.datetime64("2024-01-01")) & m.ok & (m.kind == 1)
        for name, lo, hi in (("DESIGN", "2013-01-01", "2020-01-01"), ("VALID", "2020-01-01", "2024-01-01")):
            sel = per_all & (m.date >= np.datetime64(lo)) & (m.date < np.datetime64(hi))
            raw = (o[sel, 959 - 570] / o[sel, 955 - 570] - 1) * 1e4
            dayret = (o[sel, 955 - 570] / m.O[sel] - 1) * 1e4
            g = ~np.isnan(raw) & ~np.isnan(dayret)
            c = np.corrcoef(np.sign(dayret[g]), raw[g])[0, 1]
            print(f"   {name}, all {int(g.sum())} full sessions: bid move 15:55 -> 15:59 mean {raw[g].mean():+.2f} bp, mean absolute {np.abs(raw[g]).mean():.1f} bp; in the direction of the day so far (open -> 15:55): mean {np.mean(np.sign(dayret[g]) * raw[g]):+.2f} bp (correlation with the sign of the day {c:+.3f})")
    if 7 in sections:
        print("\n7. Is the open of the 15:55 bar a special quote? Minute-by-minute moves of the bid open around it, in bp")
        import dynverif_bias_mine as MM
        m = MM.Mine(V.raw_df(), state="cur", target_bps=0.5, cost="now")
        o = m.M["o"]
        mins = list(range(950, 960))

        def stats(x):
            x = x[~np.isnan(x)]
            se = x.std(ddof=1) / np.sqrt(len(x))
            return f"{x.mean():+.2f} (t {x.mean() / se:+.1f})"

        for i, (name, per) in enumerate(PERIODS):
            r = simulate(Dn, now, per)
            tr = r["tr"]
            held = tr[(tr["reason"].values == 3) & (tr["exit_min"].values == 955)]
            di = np.searchsorted(m.date, held["date"].values.astype("datetime64[D]"))
            dr_ = held["dir"].values; f = held["fill"].values
            print(f"   {name}, the {len(held)} positions closed by the clock: move of the bid open from one minute to the next, in the direction of the position")
            print("      " + "  ".join(f"{a // 60}:{a % 60:02d}->{(a + 1) % 60:02d} {stats(dr_ * (o[di, a + 1 - 570] - o[di, a - 570]) / f * 1e4)}" for a in mins[:-1]))
            yy = pd.DatetimeIndex(held["date"].values).year
            for a in (954, 955):
                x = dr_ * (o[di, a + 1 - 570] - o[di, a - 570]) / f * 1e4
                print(f"      {a // 60}:{a % 60:02d}->{(a + 1) % 60:02d} by year: " + "  ".join(f"{y}: {np.nanmean(x[yy == y]):+.2f} (n={int((yy == y).sum())})" for y in sorted(set(yy))))
            # the same positions seen on the close of the previous minute instead of the open of the minute
            c_ = m.M["c"]
            x1 = dr_ * (o[di, 955 - 570] - c_[di, 954 - 570]) / f * 1e4
            print(f"      close of 15:54 -> open of 15:55, in the direction of the position: {stats(x1)}; |gap| > 2 bp on {np.nanmean(np.abs(x1) > 2) * 100:.0f}% of them")
        okd = (m.date >= np.datetime64("2013-01-01")) & (m.date < np.datetime64("2024-01-01")) & m.ok & (m.kind == 1)
        for name, lo, hi in (("DESIGN", "2013-01-01", "2020-01-01"), ("VALID", "2020-01-01", "2024-01-01")):
            sel = np.flatnonzero(okd & (m.date >= np.datetime64(lo)) & (m.date < np.datetime64(hi)))
            sg = np.sign(o[sel, 954 - 570] - m.O[sel])
            print(f"   {name}, all {len(sel)} full sessions, moves signed by the direction of the day (open -> 15:54):")
            print("      " + "  ".join(f"{a // 60}:{a % 60:02d}->{(a + 1) % 60:02d} {stats(sg * (o[sel, a + 1 - 570] - o[sel, a - 570]) / o[sel, a - 570] * 1e4)}" for a in mins[:-1]))
            gap = (o[sel][:, 1:] - m.M["c"][sel][:, :-1]) / o[sel][:, 1:] * 1e4          # open of minute t+1 against close of minute t
            ab = np.abs(gap)
            print(f"      mean |open - previous close| (bp): " + "  ".join(f"{a // 60}:{a % 60:02d} {np.nanmean(ab[:, a - 570 - 1]):.2f}" for a in mins) + f"   (all minutes of the session: {np.nanmean(ab):.2f})")
            # recorded spread at the open of each of those minutes ('hist' file)
            rs = np.full(o.shape, np.nan); rs[m.r_day, m.r_min] = m.raw_so[m.rows]
            print(f"      recorded spread at the open of the minute, median (bp of the price): " + "  ".join(f"{a // 60}:{a % 60:02d} {np.nanmedian(rs[sel, a - 570] / o[sel, a - 570]) * 1e4:.2f}" for a in mins))
    print(f"\nelapsed {time.time() - t0:.0f} s")


if __name__ == "__main__":
    secs = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [1, 2, 3, 4]
    main(secs)
