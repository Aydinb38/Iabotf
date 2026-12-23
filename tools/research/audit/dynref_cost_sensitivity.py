#!/usr/bin/env python3
"""
dynref_cost_sensitivity.py -- how the author's numbers move with the spread target of
oprlib.with_costs(d, "now", target_bps=...) (engine under audit, as it is).

Run from the repository root:  python3 tools/research/audit/dynref_cost_sensitivity.py
Reads data/idx_dv only.
"""
import dynref_common as C


def main():
    import oprlib as L
    import oprdyn as Dn
    d = C.engine_load("US100")
    print(f"{'cost model':<22s} | {'DESIGN 2013-2019':<44s} | VALID 2020-2023")
    for name, data in ([("zero spread (gross)", L.with_costs(d, "zero"))]
                       + [(f"now, target {t:.2f} bp", L.with_costs(d, "now", target_bps=t)) for t in (0.50, 0.75, 0.90, 1.00, 1.50)]
                       + [("recorded spreads", d)]):
        cells = []
        for a, b in (("2013-01-01", "2020-01-01"), ("2020-01-01", "2024-01-01")):
            S, ub, lb, dm, tr = C.engine_run(data, a, b)
            p = Dn.perf(Dn.daily_returns(tr, S, "vol", days_mask=dm, target=0.02, max_lev=4.0))
            ts = Dn.trade_stats(tr)
            cells.append(f"n={ts['n']} mean={1e4 * tr['ret'].mean():+.3f}bp Sharpe={p['sharpe']:.2f} CAGR={float(p['cagr']):.1f}%")
        print(f"{name:<22s} | {cells[0]:<44s} | {cells[1]}")


if __name__ == "__main__":
    main()
