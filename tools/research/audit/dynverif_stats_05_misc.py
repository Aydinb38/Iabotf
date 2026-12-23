"""Verifier step 5 - independent check of the excursion numbers quoted in finding 5 of the statistical audit
('4% / max 10: worst floating loss of a trade 7.43 % (2016-08-26), 99th percentile 4.16 %, worst closed trade -6.65 %').

The adverse excursion of every trade is recomputed from the minute bars with the verifier's own simulator (no oprlib, no
oprdyn): for a long, entry fill (bid + spread) minus the lowest bid low while the position is open; for a short, the
highest ask (bid high + the bar's spread) minus the entry bid.  The bars run from the entry bar to the bar before the
exit bar.  Done twice: with the rules of the engine as it was audited, and with the rules of the engine as it is now.

    python3 tools/research/audit/dynverif_stats_05_misc.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dynverif_stats_ind as V  # noqa: E402
import dynverif_stats_04_fixed_engine as F  # noqa: E402

PROFILES = (("spec 2% / max 4", 0.02, 4.0), ("1% / max 4", 0.01, 4.0), ("2% / max 6", 0.02, 6.0), ("3% / max 8", 0.03, 8.0), ("4% / max 10", 0.04, 10.0))


def excursions(RawCls, PrepCls, label):
    raw = RawCls("US100", "now", 0.50)
    view = V.View(raw, V.OPEN)
    p = PrepCls(view, anchor=570, first=600, step=30)
    ub, lb = p.bands(p.sigma(14), 1.0)
    tr = V.run(p, ub, lb, raw.period("ALL"))
    day = tr["day"].values; kin = tr["kin"].values; kout = tr["kout"].values; side = tr["dir"].values
    i_in = p.i_mark[day, kin]
    i_out = np.where(kout >= 0, p.i_mark[day, np.maximum(kout, 0)], np.where(p.i_flat[day] >= 0, p.i_flat[day], p.i_last[day] + 1))
    assert (i_in >= 0).all() and (i_out > i_in).all()
    fin = np.where(side == 1, tr["bid_in"].values + tr["spr_in"].values, tr["bid_in"].values)
    mae = np.empty(len(tr))
    for k in range(len(tr)):
        a, b = i_in[k], i_out[k]
        if side[k] == 1:
            mae[k] = (fin[k] - view.l[a:b].min()) / fin[k]
        else:
            mae[k] = ((view.h[a:b] + view.so[a:b]).max() - fin[k]) / fin[k]
    mae = np.maximum(mae, 0.0)
    ret = tr["ret"].values
    print(f"\n=== {label}: {len(tr)} trades 2013-2023")
    k = int(np.argmax(mae))
    print(f"  unlevered: worst adverse excursion of a trade {mae.max() * 100:.2f} % of the price ({str(tr['date'].iloc[k])[:10]}), 99th percentile {np.quantile(mae, 0.99) * 100:.2f} %, "
          f"worst closed trade {ret.min() * 100:.2f} %")
    print("  exposure of that trade's day in the five profiles: " + " / ".join(f"{p.exposure(tgt, cap, 14)[day[k]]:.2f}" for _, tgt, cap in PROFILES)
          + f"; its entry minute {int(tr['entry_min'].iloc[k]) // 60:02d}:{int(tr['entry_min'].iloc[k]) % 60:02d}, side {int(side[k]):+d}, closed return {ret[k] * 100:+.2f} %")
    for name, tgt, cap in PROFILES:
        lev = p.exposure(tgt, cap, 14)[day]
        x = mae * lev
        k = int(np.argmax(x))
        big = int((x > 0.03).sum())
        print(f"  {name:<16s} worst floating loss of a trade {x.max() * 100:5.2f} % of the equity ({str(tr['date'].iloc[k])[:10]}, exposure {lev[k]:.2f}), 99th percentile {np.quantile(x, 0.99) * 100:5.2f} %, "
              f"worst closed trade {(ret * lev).min() * 100:6.2f} %, trades with a floating loss above 3 %: {big}")
    # the largest adverse move seen between two consecutive half-hour marks while a position was open (what a stop between marks would have to catch)
    worst = 0.0; when = ""
    for k in range(len(tr)):
        d = day[k]
        ks = np.arange(kin[k], (kout[k] if kout[k] >= 0 else len(p.marks)))
        for m in ks:
            a = p.i_mark[d, m]
            if a < 0:
                continue
            nxt = p.i_mark[d, m + 1] if m + 1 < len(p.marks) and p.i_mark[d, m + 1] >= 0 else (p.i_flat[d] if p.i_flat[d] >= 0 else p.i_last[d] + 1)
            b = min(nxt, i_out[k])
            if b <= a:
                continue
            ref = view.o[a]
            mv = (ref - view.l[a:b].min()) / ref if side[k] == 1 else (view.h[a:b].max() - ref) / ref
            if mv > worst:
                worst = mv; when = f"{str(tr['date'].iloc[k])[:10]} from {p.marks[m] // 60:02d}:{p.marks[m] % 60:02d}, side {side[k]:+d}"
    print(f"  largest adverse move inside one half-hour interval while a position was open: {worst * 100:.2f} % of the price ({when}); at exposure 4 / 6 / 8 / 10 = "
          f"{worst * 400:.1f} / {worst * 600:.1f} / {worst * 800:.1f} / {worst * 1000:.1f} % of the equity")


if __name__ == "__main__":
    print("auditor (engine before its modification): spec 2.97 % (2016-08-26) | 1%/4 2.31 % (2014-09-09) | 2%/6 4.42 % | 3%/8 5.94 % | 4%/10 7.43 % (2016-08-26), 99th percentile 4.16 %, worst closed trade -6.65 %")
    excursions(F.OldRaw, F.OldPrep, "rules of the engine as audited")
    excursions(F.Raw2, F.Prep2, "rules of the engine as it is now")
