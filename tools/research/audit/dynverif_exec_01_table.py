"""dynverif_exec 01 - the verifier's own engine against oprdyn (trade for trade) and against the auditor's main table.

    python3 tools/research/audit/dynverif_exec_01_table.py
"""
import sys
import time

import numpy as np
import pandas as pd

import dynverif_exec_engine as VE

sys.path.insert(0, VE.os.path.join(VE.ROOT, "tools", "research"))
import oprlib as L   # noqa: E402  (read-only; only used to call the engine under audit for the comparison)
import oprdyn as Dn  # noqa: E402

t0 = time.time()
V = VE.Verif()
print(f"file {VE.PARQ}: {len(V.ts)} rows, {pd.Timestamp(int(V.ts[0]), unit='s')} .. {pd.Timestamp(int(V.ts[-1]), unit='s')} UTC")

# ---- calendar: verifier's rules against oprlib's
mine_h, mine_e = set(), set()
lib_h, lib_e = set(), set()
for y in range(2012, 2024):
    h, e = VE.nyse(y)
    mine_h |= set(h); mine_e |= set(e)
    lib_h |= set(pd.Timestamp(x).date() for x in L.us_holidays(y)); lib_e |= set(pd.Timestamp(x).date() for x in L.us_early_closes(y))
print(f"calendar 2012-2023: holidays mine {len(mine_h)} / oprlib {len(lib_h)}, symmetric difference {sorted(mine_h ^ lib_h)}; "
      f"early closes mine {len(mine_e)} / oprlib {len(lib_e)}, symmetric difference {sorted(mine_e ^ lib_e)}")

# ---- oprdyn, exactly as in the task statement
d = L.load("US100", idx_dir=VE.os.path.dirname(VE.PARQ))          # .../data/idx_dv
dn = L.with_costs(d, "now", target_bps=0.50)
S = Dn.Session(dn)
ub, lb = S.noise_bands(14, 1.0)
dm = dn.subset("2013-01-01", "2024-01-01")
tr0 = Dn.run_dyn(S, ub, lb, days_mask=dm, first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
for name, (a, b) in VE.PERIODS.items():
    m = dn.subset(a, b)
    dr = Dn.daily_returns(tr0, S, "vol", days_mask=m, target=0.02, max_lev=4.0)
    t = tr0[(tr0["date"] >= a) & (tr0["date"] < b)]
    print(f"oprdyn {name}: {len(t)} trades, {t['ret'].mean() * 1e4:+.2f} bp, Sharpe {dr.mean() / dr.std() * np.sqrt(252):.2f}")

# ---- intermediate quantities
okd = np.flatnonzero(S.ok & dm)
print(f"valid sessions 2013-2023: oprdyn {len(okd)}, mine {int((V.ok & V.in_all).sum())}, same days: {bool((V.days[V.ok & V.in_all] == dn.days[okd]).all())}")
i_map = {x: i for i, x in enumerate(V.days)}
vi = np.array([i_map[x] for x in dn.days[okd]])
sg_lib = S.sigma(14)[okd]
sg_me = V.sigma[vi]
both = ~np.isnan(sg_lib) & ~np.isnan(sg_me)
print(f"sigma(t): max |difference| {np.max(np.abs(sg_lib[both] - sg_me[both])):.3g} over {int(both.sum())} cells; NaN pattern equal {bool((np.isnan(sg_lib) == np.isnan(sg_me)).all())}")
print(f"session open O: max |diff| {np.nanmax(np.abs(S.O[okd] - V.O[vi])):.3g}; previous close: {np.nanmax(np.abs(S.prev_close[okd] - V.PC[vi])):.3g}; "
      f"sigma_d: {np.nanmax(np.abs(S.daily_vol(14)[okd] - V.dvol[vi])):.3g}")
vv = dn.view(570, 960)
so_lib = vv["so"]
m_s = V.sess_bar
print(f"'now' spread at the open, session bars: max |diff| {np.max(np.abs(so_lib - V.sp['so'][m_s])):.3g}; mean now-spread at open {np.mean(V.sp['so'][m_s] / V.raw['o'][m_s]) * 1e4:.4f} bp")

# ---- baseline, trade for trade
me = V.run()
print(f"\nbaseline: oprdyn {len(tr0)} trades, mine {len(me)} trades")
k0 = pd.DataFrame({"date": tr0["date"].values, "dir": tr0["dir"].values.astype(int), "entry_min": tr0["entry_min"].values, "exit_min": tr0["exit_min"].values,
                   "reason": tr0["reason"].values.astype(int), "fill": tr0["fill"].values, "exit": tr0["exit"].values})
k1 = me[["date", "dir", "entry_min", "exit_min", "reason", "fill", "exit"]].copy()
if len(k0) == len(k1):
    same = ((k0["date"].values == k1["date"].values) & (k0["dir"].values == k1["dir"].values) & (k0["entry_min"].values == k1["entry_min"].values)
            & (k0["exit_min"].values == k1["exit_min"].values) & (k0["reason"].values == k1["reason"].values))
    print(f"   identical (date, direction, entry minute, exit minute, reason): {int(same.sum())} of {len(k0)}; "
          f"max |fill diff| {np.max(np.abs(k0['fill'].values - k1['fill'].values)):.3g}, max |exit diff| {np.max(np.abs(k0['exit'].values - k1['exit'].values)):.3g}")
else:
    a = set(map(tuple, k0[["date", "dir", "entry_min", "exit_min"]].values.tolist())); b = set(map(tuple, k1[["date", "dir", "entry_min", "exit_min"]].values.tolist()))
    print("   only oprdyn:", sorted(a - b)[:10], " only mine:", sorted(b - a)[:10])
print("   exit reasons (mine):", me["reason"].value_counts().sort_index().to_dict())

# ---- the auditor's main table with the verifier's engine
print("\nvariant                                                    DESIGN  n     bp Sharpe | VALID  n     bp Sharpe")
rows = [
    ("paper run", {}),
    ("fills at M+1, close on time", dict(delay=1)),
    ("fills at M+1, close late too", dict(delay=1, close_late=True)),
    ("fills at M+2, close on time", dict(delay=2)),
    ("fills at M+2, close late too", dict(delay=2, close_late=True)),
    ("average from M5 bars (H+L+C)/3", dict(avg="m5")),
    ("average from M5 closes", dict(avg="m5c")),
    ("average from M1 closes", dict(avg="m1c")),
    ("spread = max of 5 open spreads", dict(spread="max5o")),
    ("spread = max of all spreads of 5 minutes", dict(spread="max5")),
    ("slippage 0.25 bp per fill", dict(slip_bps=0.25)),
    ("slippage 0.5 bp per fill", dict(slip_bps=0.5)),
    ("slippage 1.0 bp per fill", dict(slip_bps=1.0)),
    ("slippage 2.0 bp per fill", dict(slip_bps=2.0)),
    ("pessimistic quarter-of-range fill", dict(pess=True)),
    ("pessimistic + 0.25 bp", dict(pess=True, slip_bps=0.25)),
    ("stop 0.5 x sigma_d (level)", dict(stopK=0.5)),
    ("stop 1.0 x sigma_d (level)", dict(stopK=1.0)),
    ("stop 2.0 x sigma_d (level)", dict(stopK=2.0)),
    ("stop 0.5 x sigma_d (bar extreme)", dict(stopK=0.5, stop_fill="extreme")),
    ("stop 1.0 x sigma_d (bar extreme)", dict(stopK=1.0, stop_fill="extreme")),
    ("stop 2.0 x sigma_d (bar extreme)", dict(stopK=2.0, stop_fill="extreme")),
    ("first bar of [M, M+5) as the mark", dict(mark_rule="m5")),
    ("first bar of [M, M+5) + M5 average", dict(mark_rule="m5", avg="m5")),
    ("flat time 15:55", dict(flat_time=955)),
    ("flat time 15:45", dict(flat_time=945)),
    ("max 2 entries per day", dict(max_trades=2)),
    ("max 1 entry per day", dict(max_trades=1)),
]
keep = {}
for label, kw in rows:
    t = V.run(**kw)
    keep[label] = t
    extra = ""
    if "stopK" in kw:
        st = t[t["reason"] == 1]
        extra = "  stops D/V: " + "/".join(str(int(((st["date"] >= a) & (st["date"] < b)).sum())) for a, b in VE.PERIODS.values())
    print(V.line(label, t) + extra)

for label, kw in (("recorded spreads", dict(model="hist")), ("recorded spreads, max of all spreads of 5 minutes", dict(model="hist", sp="max5")),
                  ("'now' at 1.0 bp", dict(target_bps=1.0)), ("'now' at 1.5 bp", dict(target_bps=1.5)), ("constant 0.5 bp on every bar", dict(const_bps=0.5)),
                  ("no spread", dict(model="zero"))):
    sp = kw.pop("sp", "so")
    V2 = VE.Verif(**kw)
    t = V2.run(spread=sp)
    keep[label] = t
    print(V2.line(label, t))
print(f"\n{time.time() - t0:.0f} s")
