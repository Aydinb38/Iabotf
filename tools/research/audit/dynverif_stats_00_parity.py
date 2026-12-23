"""Verifier step 0 - is the independent re-implementation (dynverif_stats_ind.py) the same strategy as the engine?

The engine (oprdyn.run_dyn / daily_returns through the documented call) and the verifier's own simulator are run on
US100, "now" costs 0.5 bp, paper configuration, and compared trade by trade and day by day.  The author's numbers
(DESIGN 1427 trades / +3.68 bp / Sharpe 1.11, VALID 899 / +4.57 / 1.53) are checked on both.

    python3 tools/research/audit/dynverif_stats_00_parity.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import dynverif_stats_ind as V  # noqa: E402
import oprlib as L  # noqa: E402
import oprdyn as Dn  # noqa: E402


def engine():
    d = L.load("US100", idx_dir=V.DV_DIR)
    assert pd.Timestamp(int(d.ts[-1]), unit="s") < pd.Timestamp("2024-01-01")
    dn = L.with_costs(d, "now", target_bps=0.50)
    S = Dn.Session(dn)
    ub, lb = S.noise_bands(14, 1.0)
    out = {}
    for per, (a, b) in V.PERIODS.items():
        dm = dn.subset(a, b)
        tr = Dn.run_dyn(S, ub, lb, days_mask=dm, first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
        dr = Dn.daily_returns(tr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0)
        out[per] = (tr, dr, Dn.perf(dr), Dn.trade_stats(tr))
    return dn, S, out


def mine():
    raw = V.Raw("US100", "now", 0.50)
    view = V.View(raw, V.OPEN)
    p = V.Prep(view, anchor=570, first=600, step=30)
    sig = p.sigma(14)
    ub, lb = p.bands(sig, 1.0)
    lev = p.exposure(0.02, 4.0, 14)
    out = {}
    for per in V.PERIODS:
        m = raw.period(per)
        tr = V.run(p, ub, lb, m)
        s, n = V.day_sums(tr, len(raw.days))
        idx = np.flatnonzero(p.valid & m)
        dr = pd.Series(s[idx] * lev[idx], index=raw.dates[idx])
        out[per] = (tr, dr)
    return raw, p, sig, ub, lb, lev, out


def main():
    dn, S, eng = engine()
    raw, p, sig, ub, lb, lev, own = mine()
    print("calendar: days of the file", len(raw.days), "| engine", len(dn.days), "| same day list:", bool((raw.days == dn.days).all()))
    print("  flat minute identical on every day (holidays, early closes):", bool((np.where(dn.flatcap > 10 ** 5, 959, dn.flatcap) == raw.flat).all()),
          "| valid sessions: engine", int(S.ok.sum()), "own", int(p.valid.sum()), "| identical:", bool((S.ok == p.valid).all()))
    # levels at the decision columns
    k = p.marks - 570 - 1
    sg_e = S.sigma(14)[:, k]
    both = np.isfinite(sg_e) & np.isfinite(sig)
    print(f"  sigma at the 12 decision bars: max |diff| {np.nanmax(np.abs(sg_e - sig)[both]):.2e} on {int(both.sum())} values; NaN pattern identical: "
          f"{bool((np.isfinite(sg_e) == np.isfinite(sig))[S.ok].all())}")
    lev_e = np.nan_to_num(np.minimum(4.0, 0.02 / S.daily_vol(14)), nan=0.0)
    print(f"  exposure: max |diff| on valid sessions {np.max(np.abs(lev_e - lev)[S.ok]):.2e}")
    print(f"  previous close: max |diff| {np.nanmax(np.abs(S.prev_close - p.prev_close())[S.ok]):.2e}; open: {np.nanmax(np.abs(S.O - p.O)[S.ok]):.2e}")
    first_min = dn.view(570, 960)["mod"][np.minimum(dn.view(570, 960)["i0"], len(dn.view(570, 960)["mod"]) - 1)]
    n571 = int(((first_min == 571) & S.ok & dn.subset("2013-01-01", "2024-01-01")).sum())
    print(f"  valid sessions 2013-2023 whose first bar is 09:31 (no 09:30 bar): {n571}")
    for per in ("DESIGN", "VALID", "ALL"):
        te, dre, pf, ts = eng[per]
        to, dro = own[per]
        print(f"\n=== {per}")
        print(f"  engine : {ts['n']} trades, {ts['avg_bps']:+.2f} bp per trade, Sharpe {pf['sharpe']:.2f}, CAGR {pf['cagr']:.2f} %, maxDD {pf['dd']:.1f} %, days {pf['days']}")
        print(f"  own    : {len(to)} trades, {to['ret'].mean() * 1e4:+.2f} bp per trade, Sharpe {V.sharpe(dro.values):.2f}, days {len(dro)}")
        same_n = len(te) == len(to)
        if same_n:
            same_key = bool((te["date"].values == to["date"].values).all() and (te["dir"].values == to["dir"].values).all()
                            and (te["entry_min"].values == to["entry_min"].values).all())
            dret = float(np.max(np.abs(te["ret"].values - to["ret"].values)))
            print(f"  same trades (date, side, entry minute): {same_key}; max |ret diff| {dret:.2e}; exit minute identical on "
                  f"{int((te['exit_min'].values == to['exit_min'].values).sum())}/{len(te)} (flat-time exits are labelled 959/775 here)")
        else:
            a = set(zip(te["date"].astype(str), te["dir"], te["entry_min"])); b = set(zip(to["date"].astype(str), to["dir"], to["entry_min"]))
            print(f"  DIFFERENT trade lists: only engine {len(a - b)}, only own {len(b - a)}")
            print("   only engine:", sorted(a - b)[:10]); print("   only own:", sorted(b - a)[:10])
        ddr = float(np.max(np.abs(dre.values - dro.values))) if len(dre) == len(dro) else float("nan")
        print(f"  daily returns: same days {bool(len(dre) == len(dro) and (dre.index == dro.index).all())}; max |diff| {ddr:.2e}")


if __name__ == "__main__":
    main()
