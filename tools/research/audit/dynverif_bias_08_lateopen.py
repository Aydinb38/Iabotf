"""The sessions the engine does not trade because their first bar comes after 09:31: are they ordinary days?

The engine skips an exchange session when the first bar of the day is later than 09:31 (19 sessions of 2013-2023).
A live robot has no such filter unless it is written in. This script, with my own implementation only (neither oprlib
nor oprdyn is imported), (1) lists those sessions with the size of their day, (2) simulates them with the same rule,
taking as "open" the open of the first bar of the session and as levels exactly what the engine would have had that
morning (previous close by the rule of the state, sigma(t) from the 14 previous valid sessions, same sizing), and
(3) gives DESIGN / VALID with those days added. Nothing else changes: the other days keep their trades.

usage: dynverif_bias_08_lateopen.py <orig|cur>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynverif_bias_common as V
import dynverif_bias_mine as MM

OPEN, N = 570, 390


def main(state):
    print(V.stamp(state) + "  (this script imports neither oprlib nor oprdyn)")
    df = V.raw_df()
    m = MM.Mine(df, state=state, target_bps=0.5, cost="now")
    base = m.simulate()
    yy = m.date.astype("datetime64[Y]").astype(int) + 1970
    in_per = (m.date >= np.datetime64("2013-01-01")) & (m.date < np.datetime64("2024-01-01"))
    late = np.flatnonzero(m.cash & ~m.ok & in_per)
    print(f"[{state}] exchange sessions of 2013-2023 with bars but not traded (first bar after 09:31): {len(late)}")
    ok_idx = np.flatnonzero(m.ok)
    mv = np.abs(m.Cf[ok_idx] / m.O[ok_idx, None] - 1.0)
    R = m.rules
    # size of an ordinary day, for comparison: |last close / first open - 1| of the valid sessions
    day_move = np.abs(m.Cf[:, -1] / np.where(m.ok, m.O, np.nan) - 1.0) * 1e4
    med_all = float(np.nanmedian(day_move[in_per]))
    rng_all = (np.nanmax(m.M["h"], axis=1) - np.nanmin(m.M["l"], axis=1)) / np.where(m.ok, m.O, np.nan) * 1e4
    med_rng = float(np.nanmedian(rng_all[in_per & m.ok]))
    print(f"   an ordinary traded day: median |close / open - 1| {med_all:.0f} bp, median high-low range {med_rng:.0f} bp")
    rows = []
    for d in late:
        fm = int(m.first_min[d])
        O = m.M["o"][d, fm]
        q = int(np.searchsorted(ok_idx, d))                      # number of valid sessions before d
        if q < 14:
            continue
        w = mv[q - 14:q]
        cnt = (~np.isnan(w)).sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            s = np.where(cnt >= R["sig_min"], np.nansum(w, axis=0) / np.maximum(cnt, 1), np.nan)
        if R["age"] is not None and m.days[d] - m.days[ok_idx[q - 14]] > R["age"][0]:
            s = np.full(N, np.nan)
        pc = m.pc[d]
        hi = O if np.isnan(pc) else max(O, pc); lo = O if np.isnan(pc) else min(O, pc)
        m.sig[d] = s; m.ub[d] = hi * (1.0 + s); m.lb[d] = lo * (1.0 - s); m.O[d] = O
        nb = int(m.ex[d].sum())
        hl = (np.nanmax(m.M["h"][d]) - np.nanmin(m.M["l"][d])) / O * 1e4
        cl = m.Cf[d, int(m.last_min[d])]
        rows.append(dict(d=int(d), date=str(m.date[d]), first=f"{(fm + OPEN) // 60:02d}:{(fm + OPEN) % 60:02d}", bars=nb, gap=(O / pc - 1) * 1e4 if pc == pc else np.nan,
                         move=(cl / O - 1) * 1e4, hl=hl, expo=float(m.expo[d])))
    extra = m.simulate(days=[r["d"] for r in rows])
    print("   date        first bar  bars  open vs previous close (bp)  first open -> close (bp)  high-low (bp)  exposure  trades of the rule that day (bp)   x exposure (bp of equity)")
    tot = {"DESIGN": [0.0, 0.0, 0], "VALID": [0.0, 0.0, 0]}
    add_daily = {}
    for r in rows:
        t = extra[extra["day"].values == r["d"]] if len(extra) else extra
        s = float(t["ret"].sum() * 1e4) if len(t) else 0.0
        per = "DESIGN" if r["date"] < "2020-01-01" else "VALID"
        tot[per][0] += s; tot[per][1] += s * r["expo"]; tot[per][2] += len(t)
        add_daily[r["d"]] = s * r["expo"] / 1e4
        lst = ", ".join(f"{'long' if x.dir > 0 else 'short'} {x.entry_min // 60}:{x.entry_min % 60:02d}->{x.exit_min // 60}:{x.exit_min % 60:02d} {x.ret * 1e4:+.0f}" for x in t.itertuples()) if len(t) else "none"
        print(f"   {r['date']}  {r['first']}     {r['bars']:4d}  {r['gap']:+27.0f}  {r['move']:+24.0f}  {r['hl']:13.0f}  {r['expo']:8.2f}  {lst:32s}  {s * r['expo']:+8.0f}")
    big = sum(1 for r in rows if r["hl"] > 2 * med_rng)
    print(f"   of these {len(rows)} sessions, {big} have a high-low range above twice the ordinary median; median range {np.median([r['hl'] for r in rows]):.0f} bp against {med_rng:.0f} bp")
    for per, (lo, hi) in (("DESIGN", V.DESIGN), ("VALID", V.VALID)):
        b = m.measure(base, lo, hi)
        x = m.daily(base, lo, hi)
        ad = np.array([v for k, v in add_daily.items() if np.datetime64(lo) <= m.date[k] < np.datetime64(hi)])
        x2 = np.concatenate([x, ad])
        t_add = extra[(extra["date"].values >= np.datetime64(lo)) & (extra["date"].values < np.datetime64(hi))] if len(extra) else extra
        allr = np.concatenate([base[(base["date"].values >= np.datetime64(lo)) & (base["date"].values < np.datetime64(hi))]["ret"].values, t_add["ret"].values if len(t_add) else np.array([])])
        sh2 = x2.mean() / x2.std(ddof=1) * np.sqrt(252)
        print(f"   {per}: as simulated {b['n']} trades {b['bp']:+.2f} bp Sharpe {b['sharpe']:.2f} ({len(x)} days, sum of daily returns {x.sum() * 100:+.1f}%) | with the {len(ad)} late-open sessions traded: "
              f"{len(allr)} trades {allr.mean() * 1e4:+.2f} bp Sharpe {sh2:.2f} ({len(x2)} days, sum {x2.sum() * 100:+.1f}%); the added days bring {tot[per][2]} trades, {tot[per][0]:+.0f} bp of trade return, {tot[per][1] / 100:+.2f}% of equity")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cur")
