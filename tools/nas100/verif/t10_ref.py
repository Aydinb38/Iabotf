from common import *
import time
from refsim import prepare, simulate
import nasdata, engine, wf
from nasdata import load_bars
from engine import load_prep, run

t0 = time.time()
df = load_bars("cfd", "2011-01-01", "2025-07-01")[["open", "high", "low", "close", "spread"]]
assert df.index.max() < LIMIT
days = prepare(df)
print("préparation référence : %d dates civiles (%.0fs)" % (len(days), time.time() - t0))
P = load_prep("2011-01-01", "2025-07-01", cost="hist")
cols = ["date", "t_in", "t_out", "dir", "entry", "exit", "sld", "reason"]
tot = 0
for c in [(1.2, 0.5, 60, 1.0, 2), (1.0, 0.5, 14, 0.0, 2), (1.0, 0.35, 14, 0.0, 1), (1.0, 0.75, 30, 1.0, 1), (1.5, 0.35, 30, 0.0, 2), (1.0, 0.35, 60, 1.0, 2)]:
    t0 = time.time()
    R = simulate(days, c[0], c[1], c[2], c[3], c[4])
    P.set_nlook(c[2])
    E, _ = run(P, journal=False, **wf.kw_of(dict(zip(wf.GRID, c)), "hist"))
    E = E[cols].copy()
    for col in ("t_in", "t_out", "dir", "reason"):
        E[col] = E[col].astype(int); R[col] = R[col].astype(int)
    m = R.merge(E, on=["date", "t_in"], how="outer", suffixes=("_r", "_e"), indicator=True)
    both = m[m._merge == "both"]
    dpx = np.maximum((both.entry_r - both.entry_e).abs(), (both.exit_r - both.exit_e).abs())
    dother = ((both.t_out_r != both.t_out_e) | (both.dir_r != both.dir_e) | (both.reason_r != both.reason_e) | ((both.sld_r - both.sld_e).abs() > 1e-9)).sum()
    g = lambda T: T[T.date >= "2019-01-01"]
    r = g(R).ret.values
    print(f"{c} : référence {len(R)} trades, moteur {len(E)} | appariés {len(both)}, référence seule {(m._merge == 'left_only').sum()}, moteur seul {(m._merge == 'right_only').sum()} | "
          f"écart de prix max {dpx.max():.2e} | autres différences (sortie, sens, motif, stop) {int(dother)} | 2019-2025H1 : n={len(r)} PF={r[r > 0].sum() / -r[r < 0].sum():.3f} ({time.time() - t0:.0f}s)")
    tot += len(both)
    if (m._merge != "both").any():
        print(m[m._merge != "both"].head(10).to_string())
print("trades appariés au total :", tot)
