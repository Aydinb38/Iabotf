"""Stage A - which index responds to the OPR? Canonical, untuned variants only, DESIGN period only.

For every index and session anchor, a fixed grid of textbook variants (range length x entry mode x stop x exit x number
of trades) is simulated with three cost models (gross, today's costs, recorded costs). Nothing is optimised here: the
point is the *shape* of the map - an index is a good OPR candidate when most cells are positive, not when one cell shines.

usage: python3 tools/research/opr_a_map.py [out.csv]
"""
import itertools
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oprlib as L  # noqa: E402

NY = ("America/New_York", 570, 960)
DATASETS = [  # label, symbol, source dir, session override, period
    ("US100", "US100", "idx", None, L.DESIGN), ("US500", "US500", "idx", None, L.DESIGN), ("US30", "US30", "idx", None, L.DESIGN),
    ("GER40", "GER40", "idx", None, L.DESIGN), ("FRA40", "FRA40", "idx", None, L.DESIGN), ("UK100", "UK100", "idx", None, L.DESIGN),
    ("JP225", "JP225", "idx", None, L.DESIGN), ("US2000", "US2000", "idx", None, L.DESIGN),
    ("GER40@US", "GER40", "idx", NY, L.DESIGN), ("UK100@US", "UK100", "idx", NY, L.DESIGN), ("FRA40@US", "FRA40", "idx", NY, L.DESIGN),
    ("hd:US100", "US100", "idx_hd", None, ("2010-11-01", "2018-11-01")), ("hd:US500", "US500", "idx_hd", None, ("2010-11-01", "2018-11-01")),
    ("hd:GER40", "GER40", "idx_hd", None, ("2010-11-01", "2018-11-01")), ("hd:FRA40", "FRA40", "idx_hd", None, ("2010-11-01", "2018-11-01")),
    ("hd:UK100", "UK100", "idx_hd", None, ("2010-11-01", "2018-11-01")), ("hd:JP225", "JP225", "idx_hd", None, ("2010-11-01", "2018-11-01")),
]
# today's median session spread in basis points (last two years of the Dukascopy data), used for sources without spread
NOW_BPS = L.NOW_BPS


def grid():
    for or_len in (5, 15, 30, 60):
        for mode in (0, 1, 2):
            stops = [(0, 1.0)] if mode == 2 else [(0, 1.0), (4, 0.5)]
            trades = [1] if mode == 2 else [1, 2]
            for (sm, sk), tp, mt in itertools.product(stops, (0.0, 1.0, 2.0, 3.0), trades):
                yield dict(or_len=or_len, mode=mode, ctf=5, stop_mode=sm, stop_k=sk, tp_R=tp, max_trades=mt)


def work(ds):
    label, sym, src, session, period = ds
    base = L.load(sym, idx_dir=os.path.join(L.ROOT, "data", src), session=session)
    mask = base.subset(*period)
    costs = {"zero": L.with_costs(base, "zero"), "now": L.with_costs(base, "now", target_bps=NOW_BPS[sym])}
    if src == "idx":
        costs["hist"] = base
    rows = []
    for g in grid():
        kw = dict(g, or_start=base.open_min, last_entry=base.open_min + 180, flat_time=base.close_min - 5)
        for cm, d in costs.items():
            tr = L.run(d, days_mask=mask, **kw)
            s = L.stats(tr)
            yr = tr.groupby(tr.date.dt.year).R.sum() if len(tr) else pd.Series(dtype=float)
            rows.append(dict(ds=label, cost=cm, **g, n=s["n"], win=s["win"], avgR=s["avgR"], t=s["t"], pf=s["pf"], totR=s["totR"], ddR=s["ddR"],
                             yrs=len(yr), yrs_pos=int((yr > 0).sum()), D_bps=round(float((tr.D / tr.fill).mean() * 1e4), 1) if len(tr) else 0.0))
    # continuation diagnostics, gross: first breakout held to the close without any stop
    for or_len in (5, 15, 30, 60):
        tr = L.run(costs["zero"], days_mask=mask, or_start=base.open_min, or_len=or_len, mode=0, stop_mode=1, stop_k=1000.0,
                   last_entry=base.open_min + 180, flat_time=base.close_min - 5)
        if len(tr):
            move_rng = tr.R * 1000.0; bps = tr.R * tr.D / tr.fill * 1e4
            rows.append(dict(ds=label, cost="diag", or_len=or_len, mode=9, ctf=0, stop_mode=9, stop_k=0, tp_R=0, max_trades=1, n=len(tr),
                             win=round(float((tr.R > 0).mean() * 100), 1), avgR=round(float(move_rng.mean()), 4),
                             t=round(float(bps.mean() / bps.std() * np.sqrt(len(tr))), 2), pf=round(float(bps.mean()), 2),
                             totR=round(float((tr.mae * 1000 >= 1.0).mean() * 100), 1), ddR=0, yrs=0, yrs_pos=0,
                             D_bps=round(float((tr.rng / tr.fill).mean() * 1e4), 1)))
    return rows


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(L.ROOT, "results", "opr", "a_map.csv")
    with ProcessPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(work, DATASETS))
    df = pd.DataFrame([r for rows in res for r in rows])
    df.to_csv(out, index=False)
    print("written", out, len(df))
