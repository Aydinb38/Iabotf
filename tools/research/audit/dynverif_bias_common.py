"""Shared helpers of the adversarial verification of the look-ahead audit (file prefix dynverif_bias_).

Hard rules respected here:
  * only data/idx_dv is ever opened (asserted below); data/idx, data/m1 and data/raw are never read;
  * no existing file is modified: the engine modules are only imported.

BOTH engine files were rewritten by their author after the audit under verification was finished
(auditor's last script 01:54 UTC; oprdyn.py rewritten 01:58:00 UTC; oprlib.py rewritten 02:00:40 UTC). Two states
therefore exist and every script of this verification says which one it measures:

  "orig" = the state the auditor audited
           oprdyn  = tools/research/audit/dynverif_bias_engine_orig.py   sha256 a6078c1e...  (sigma with min_periods=10,
                     no max_age rule, previous close / sizing volatility from the "ok" sessions only)
           oprlib  = tools/research/audit/dynverif_bias_oprlib_orig.py   sha256 ae643ce1...  (the sha256 I measured myself
                     on tools/research/oprlib.py at 01:59 UTC, before it was rewritten)
  "cur"  = tools/research/oprdyn.py + tools/research/oprlib.py as they are on disk when the script runs (their sha256 is
           printed by every script through stamp()).
"""
import hashlib
import importlib
import importlib.util
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
RES = os.path.join(ROOT, "tools", "research")
AUD = os.path.join(RES, "audit")
IDX_DV = os.path.join(ROOT, "data", "idx_dv")
assert IDX_DV.replace("\\", "/").endswith("data/idx_dv"), IDX_DV          # never the holdout directories
if RES not in sys.path:
    sys.path.insert(0, RES)

FILES = {
    "cur": (os.path.join(RES, "oprlib.py"), os.path.join(RES, "oprdyn.py")),
    "orig": (os.path.join(AUD, "dynverif_bias_oprlib_orig.py"), os.path.join(AUD, "dynverif_bias_engine_orig.py")),
}
ORIG_SHA = ("ae643ce1162870b168a5f192e6426b96b564f13d8743102d12534a6d5c9b2e7f", "a6078c1eedf4c81bab2b588ec2d012a1a4749cead5becdb7ef08df9f757720a1")
PAPER = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
MARKS = list(range(600, 931, 30))
DESIGN = ("2013-01-01", "2020-01-01")
VALID = ("2020-01-01", "2024-01-01")
ALL = ("2013-01-01", "2024-01-01")
_CACHE = {}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _load_as(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def engines(which="cur"):
    """(L, Dn) = (oprlib, oprdyn) of the requested state. The 'orig' pair is loaded under private module names and its
    oprdyn is bound to its own oprlib; the live modules 'oprlib' / 'oprdyn' are left untouched."""
    if which in _CACHE:
        return _CACHE[which]
    if which == "cur":
        import oprlib
        import oprdyn
        _CACHE[which] = (oprlib, oprdyn)
        return _CACHE[which]
    assert (sha(FILES["orig"][0]), sha(FILES["orig"][1])) == ORIG_SHA, "the saved original engine copies were altered"
    live = {k: sys.modules.get(k) for k in ("oprlib", "oprdyn")}
    lib = _load_as("dynverif_bias_oprlib_orig", FILES["orig"][0])
    sys.modules["oprlib"] = lib                     # the original oprdyn does `import oprlib as L`
    try:
        dyn = _load_as("dynverif_bias_engine_orig", FILES["orig"][1])
    finally:
        for k, v in live.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    assert dyn.L is lib
    _CACHE[which] = (lib, dyn)
    return _CACHE[which]


def install_as_live(which):
    """Makes `import oprlib` / `import oprdyn` return the requested state (used to re-run the auditor's own scripts,
    unmodified, against the state they were written for)."""
    lib, dyn = engines(which)
    sys.modules["oprlib"] = lib
    sys.modules["oprdyn"] = dyn
    return lib, dyn


def stamp(which=None):
    """One line that identifies the code that ran."""
    s = f"live files: oprlib.py sha256 {sha(FILES['cur'][0])[:12]}, oprdyn.py sha256 {sha(FILES['cur'][1])[:12]}"
    s += f" | orig copies: oprlib {sha(FILES['orig'][0])[:12]}, oprdyn {sha(FILES['orig'][1])[:12]}"
    if which:
        s += f" | state measured: {which}"
    return s


def raw_df(symbol="US100"):
    """The research file exactly as stored. Refuses anything that is not data/idx_dv and anything from 2024 on."""
    path = os.path.join(IDX_DV, f"{symbol}.parquet")
    df = pd.read_parquet(path)
    assert int(df["ts"].iloc[-1]) < 1704067200, "rows from 2024 in idx_dv ?"      # 2024-01-01 00:00 UTC
    return df


def author_run(L, Dn, model="now", target_bps=0.50, symbol="US100", lookback=14, vm=1.0, period=ALL, data=None, **kw):
    """The documented call of the engine (paper parameters unless overridden)."""
    d = L.load(symbol, idx_dir=IDX_DV) if data is None else data
    dn = d if model == "hist" else L.with_costs(d, model, target_bps=target_bps)
    S = Dn.Session(dn)
    ub, lb = S.noise_bands(lookback, vm)
    dm = dn.subset(*period)
    p = dict(PAPER); p.update(kw)
    tr = Dn.run_dyn(S, ub, lb, days_mask=dm, **p)
    return dict(d=d, dn=dn, S=S, ub=ub, lb=lb, dm=dm, tr=tr)


def summary(Dn, E, period, tr=None):
    """Trades, average trade in bp, Sharpe and days of a period, measured exactly like the author does."""
    dn, S = E["dn"], E["S"]
    tr = E["tr"] if tr is None else tr
    dm = dn.subset(*period)
    lo, hi = np.datetime64(period[0]), np.datetime64(period[1])
    t = tr[(tr["date"].values >= lo) & (tr["date"].values < hi)]
    dr = Dn.daily_returns(t, S, "vol", days_mask=dm, target=0.02, max_lev=4.0)
    pf = Dn.perf(dr); ts = Dn.trade_stats(t)
    x = t["ret"].values * 1e4
    return dict(n=int(ts.get("n", 0)), bp=float(x.mean()) if len(x) else float("nan"),
                se=float(x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else float("nan"),
                sharpe=pf.get("sharpe", float("nan")),
                sharpe_raw=float(dr.mean() / dr.std() * np.sqrt(252)) if len(dr) and dr.std() > 0 else float("nan"),
                days=int(pf.get("days", 0)), sum_ret=float(t["ret"].sum()), cagr=pf.get("cagr"), dd=pf.get("dd"))


def fmt(s):
    return f"{s['n']:5d} trades  {s['bp']:+7.3f} bp  Sharpe {s['sharpe_raw']:.3f} ({s['sharpe']})  days {s['days']}  sum {s['sum_ret']:+.8f}"
