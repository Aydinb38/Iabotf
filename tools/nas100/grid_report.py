#!/usr/bin/env python3
"""Lecture de la grille de marche avant : marges par paramètre et rang de chaque combinaison (aucun essai journalisé).

usage: grid_report.py [--cost hist|rel]
"""
import argparse
import numpy as np
import pandas as pd
from wf import simulate_all, sharpe, GRID


def table(combos, res, dates, d0, d1):
    rows = []
    dd = dates[(dates >= d0) & (dates < d1)]
    for c in combos:
        t, dr = res[tuple(c.values())]
        x = t[(t.date >= d0) & (t.date < d1)]
        r = x.ret.values
        rows.append(dict(c, n=len(x), pf=r[r > 0].sum() / max(-r[r < 0].sum(), 1e-12), bp=r.mean() * 1e4,
                         t=r.mean() / r.std(ddof=1) * np.sqrt(len(r)), sumR=x.R.sum(),
                         sh=sharpe(dr[(dr.index >= d0) & (dr.index < d1)].values)))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cost", default="hist")
    a = ap.parse_args()
    combos, res, dates = simulate_all(a.cost, "2025-07-01", journal=False)
    pd.set_option("display.width", 220)
    for lab, d0, d1 in (("exploration 2011-2018", "2011-01-01", "2019-01-01"), ("décision 2019-2025H1", "2019-01-01", "2025-07-01")):
        T = table(combos, res, dates, pd.Timestamp(d0), pd.Timestamp(d1))
        print(f"\n=== {lab} — coût {a.cost} ===")
        for p in GRID:
            g = T.groupby(p).agg(pf_med=("pf", "median"), sh_med=("sh", "median"), t_med=("t", "median"), n_med=("n", "median"))
            print(g.round(3).to_string())
        T["rang_sh"] = T.sh.rank(ascending=False).astype(int)
        for name, c in (("v1", (1.0, 0.5, 14, 0.0, 2)), ("centre tp0", (1.2, 0.5, 30, 0.0, 2)), ("centre tp1", (1.2, 0.5, 30, 1.0, 2)),
                        ("centre tp1 1 trade", (1.2, 0.5, 30, 1.0, 1))):
            m = (T.k == c[0]) & (T.sl == c[1]) & (T.nlook == c[2]) & (T.tp == c[3]) & (T.max_tr == c[4])
            r = T[m].iloc[0]
            print(f"  {name:<20s} n={int(r.n):4d} PF={r.pf:.3f} moy={r.bp:+.2f} pb t={r.t:+.2f} Sharpe={r.sh:+.2f} rang {int(r.rang_sh)}/108")
        print(f"  médiane de la grille : PF={T.pf.median():.3f} t={T.t.median():.2f} Sharpe={T.sh.median():.2f} | min PF {T.pf.min():.3f} max {T.pf.max():.3f}")


if __name__ == "__main__":
    main()
