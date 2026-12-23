#!/usr/bin/env python3
"""
dynverif_ref_live.py -- snapshot: where does the engine that is on disk NOW stand with respect to the engine the
auditor audited and to the fix the auditor proposed?

tools/research/oprdyn.py and tools/research/oprlib.py were both rewritten by another session while the verification
was running.  This script only reads them (import) and runs them next to the frozen copies of the audited versions:

  A  audited engine + audited cost helper          (dynverif_ref_engine_orig.py, dynverif_ref_oprlib_orig.py)
  B  audited engine + the fix proposed in F1/F2/F7 (in memory) + audited cost helper
  C  live engine + audited cost helper
  D  live engine + live cost helper                (what the project computes now)

Run from the repository root:  python3 tools/research/audit/dynverif_ref_live.py
Reads data/idx_dv only (idx_dir is always passed explicitly).
"""
from __future__ import annotations

import hashlib
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
IDX_DV = os.path.join(ROOT, "data", "idx_dv")
assert IDX_DV.endswith(os.path.join("data", "idx_dv"))
T0 = time.time()
KW = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


# the live pair first, under their own names ...
sys.path.insert(0, os.path.join(ROOT, "tools", "research"))
LIVE = {n: md5(os.path.join(ROOT, "tools", "research", n)) for n in ("oprdyn.py", "oprlib.py")}
import oprlib as LL            # noqa: E402
import oprdyn as DL            # noqa: E402
assert DL.L is LL
del sys.modules["oprlib"]
# ... then the frozen pair (dynverif_ref_frozen installs the frozen library as "oprlib" for the frozen engine)
sys.path.insert(0, HERE)
from dynverif_ref_frozen import L, Dn                  # noqa: E402
from dynverif_ref_extra import ProposedFix             # noqa: E402

assert Dn.L is L and DL.L is LL and L is not LL


def keys(tr):
    return {(pd.Timestamp(a).date(), int(b), int(c), int(e), round(float(f), 6), round(float(g), 6))
            for a, b, c, e, f, g in zip(tr["date"].values, tr["dir"].values, tr["entry_min"].values, tr["exit_min"].values, tr["fill"].values, tr["exit"].values)}


def run(E, Sess, data):
    S = Sess(data)
    ub, lb = S.noise_bands(14, 1.0)
    dm = data.subset("2013-01-01", "2024-01-01")
    tr = E.run_dyn(S, ub, lb, days_mask=dm, **KW)
    out = {}
    for lab, a, b in (("DESIGN", "2013-01-01", "2020-01-01"), ("VALID", "2020-01-01", "2024-01-01")):
        m = data.subset(a, b)
        t = tr[m[tr["day_idx"].values]]
        p = E.perf(E.daily_returns(t, S, "vol", days_mask=m, target=0.02, max_lev=4.0))
        out[lab] = f"n={len(t)} mean={1e4 * t['ret'].mean():+.4f}bp Sharpe={p['sharpe']} CAGR={float(p['cagr'])}% DD={p['dd']}% days={p['days']}"
    return tr, S, out


def main():
    print(f"live files at {time.strftime('%H:%M:%S', time.gmtime())} UTC: oprdyn.py md5 {LIVE['oprdyn.py']} (audited: 1088f23744c8ff199f77a7e11414eb3d), "
          f"oprlib.py md5 {LIVE['oprlib.py']} (audited: a8855ee4d3126b15a88495f911fa4236)")
    d = L.load("US100", idx_dir=IDX_DV)
    dl = LL.load("US100", idx_dir=IDX_DV)
    assert np.array_equal(d.c, dl.c) and np.array_equal(d.flatcap, dl.flatcap)
    res = {}
    for model in ("hist", "now"):
        da = d if model == "hist" else L.with_costs(d, "now", target_bps=0.50)
        dlive = dl if model == "hist" else LL.with_costs(dl, "now", target_bps=0.50)
        print(f"\n[{model}]")
        for name, E, Sess, data in (("A audited engine, audited costs", Dn, Dn.Session, da), ("B audited engine + proposed fix, audited costs", Dn, ProposedFix, da),
                                    ("C live engine, audited costs", DL, DL.Session, da), ("D live engine, live costs", DL, DL.Session, dlive)):
            if model == "hist" and name.startswith("D"):
                same = all(np.array_equal(getattr(da, k), getattr(dlive, k)) for k in ("so", "sh", "sl", "sc"))
                print(f"  D = C on recorded spreads (spread arrays identical: {same})")
                continue
            tr, S, out = run(E, Sess, data)
            res[(model, name[0])] = (tr, S)
            print(f"  {name:<48s} trades {len(tr)} | DESIGN {out['DESIGN']} | VALID {out['VALID']}")
    # live engine versus the proposed fix, trade by trade (recorded spreads)
    kb, kc = keys(res[("hist", "B")][0]), keys(res[("hist", "C")][0])
    only_b = sorted(kb - kc)
    only_c = sorted(kc - kb)
    print(f"\nlive engine versus audited engine + proposed fix (recorded spreads): common trades {len(kb & kc)}, only with the proposed fix {len(only_b)}, only live {len(only_c)}")
    print(f"  dates of the trades only with the proposed fix: {sorted({str(k[0]) for k in only_b})}")
    print(f"  dates of the trades only live: {sorted({str(k[0]) for k in only_c})}")
    Sb, Sc = res[("hist", "B")][1], res[("hist", "C")][1]
    dm = d.subset("2013-01-01", "2024-01-01")
    ok = Sc.ok & dm
    sgb, sgc = Sb.sigma(14), Sc.sigma(14)
    nob = np.isnan(sgb).all(axis=1)
    noc = np.isnan(sgc).all(axis=1)
    print(f"  valid sessions 2013-2023 without bands: proposed fix {int((ok & nob).sum())}, live {int((ok & noc).sum())}: {[str(x) for x in d.days[ok & noc & ~nob]]}")
    both = ok & ~nob & ~noc
    print(f"  sessions with bands in both: sigma identical {bool(np.array_equal(sgb[both], sgc[both], equal_nan=True))}; previous close identical on valid sessions: "
          f"{bool(np.array_equal(Sb.prev_close[ok], Sc.prev_close[ok], equal_nan=True))}")
    vb, vc = Sb.daily_vol(14), Sc.daily_vol(14)
    dif = ok & ~((vb == vc) | (np.isnan(vb) & np.isnan(vc)))
    print(f"  valid sessions whose sizing volatility differs: {int(dif.sum())}: {[str(x) for x in d.days[dif]][:20]}; live volatility missing (exposure 0) on {int((ok & np.isnan(vc)).sum())} valid sessions")
    # the two cost helpers
    a, b = L.with_costs(d, "now", target_bps=0.50), LL.with_costs(dl, "now", target_bps=0.50)
    ses = (d.mod >= 570) & (d.mod < 960)
    yr = d.bar_day.astype("datetime64[Y]").astype(int) + 1970
    print("\ncost helper 'now' 0.5 bp, median so/o in bp over the session bars, audited -> live:")
    print("  " + ", ".join(f"{y}: {np.median(a.so[ses & (yr == y)] / d.o[ses & (yr == y)] * 1e4):.4f} -> {np.median(b.so[ses & (yr == y)] / d.o[ses & (yr == y)] * 1e4):.4f}" for y in range(2013, 2024)))
    print(f"  session bars of 2013-2023 with a zero spread at the open: audited {int((ses & (yr >= 2013) & (a.so == 0)).sum())}, live {int((ses & (yr >= 2013) & (b.so == 0)).sum())}")
    print(f"total run time {time.time() - T0:.1f}s")


if __name__ == "__main__":
    main()
