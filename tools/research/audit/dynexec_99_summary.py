"""dynexec 99 - the main table of the execution audit in one run (US100, 'now' costs 0.5 bp unless said otherwise).

Every row is recomputed here; the detailed evidence of each item is printed by dynexec_01 ... dynexec_08.

    python3 tools/research/audit/dynexec_99_summary.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E
import oprdyn as Dn

raw = E.load_raw()
ctx = E.Ctx(raw=raw)
hist = E.Ctx(model="hist", raw=raw)
c10 = E.Ctx(target_bps=1.0, raw=raw)
S = ctx.S
base = ctx.oprdyn()
assert E.same_trades(base, ctx.run())[0]
EA = dict(mark_mode=1, band_mode=1, avg_mode=1)

rows = []


def add(item, label, tr, c=ctx):
    r = c.row(label, tr)
    dr = Dn.daily_returns(tr, c.S, "vol", days_mask=c.mask_all, target=0.02, max_lev=4.0) * 100
    rows.append(dict(item=item, variant=label, D_n=r["D_n"], D_bp=r["D_bp"], D_sharpe=r["D_sharpe"], V_n=r["V_n"], V_bp=r["V_bp"],
                     V_sharpe=r["V_sharpe"], worst_day_pct=round(float(dr.min()), 2)))


add("0", "oprdyn paper run (fill at the open of bar M)", base)
add("1", "fills at M+1, session close on time", ctx.run(delay=1))
add("1", "fills at M+1, session close late too", ctx.run(delay=1, delay_flat=1))
add("1", "fills at M+2, session close on time", ctx.run(delay=2))
add("1", "fills at M+2, session close late too", ctx.run(delay=2, delay_flat=1))
add("2", "anchored average from M5 bars (H+L+C)/3", ctx.run(avg_mode=1))
add("2", "anchored average from M5 closes only", ctx.run(avg_mode=2))
add("2", "anchored average from M1 closes only", ctx.run(avg_mode=3))
add("3", "spread = max of the 5 open spreads m-2..m+2", ctx.run(spread="max5o"))
add("3", "spread = max of all recorded spreads of the 5 minutes", ctx.run(spread="max5"))
add("3", "recorded spreads (no rescaling)", hist.run(), hist)
add("3", "recorded spreads, max of all spreads of 5 minutes", hist.run(spread="max5"), hist)
add("3", "'now' model at 1.0 bp instead of 0.5 bp", c10.run(), c10)
for sb in (0.25, 0.5, 1.0):
    add("4", f"slippage {sb} bp on every fill", ctx.oprdyn(slip_bps=sb))
add("4", "pessimistic fill: quarter of the adverse range of the bar", ctx.run(fill_mode=1))
for K in (0.5, 1.0, 2.0):
    add("5", f"protective stop at {K} x sigma_d (fills at the level)", ctx.oprdyn(stop_dist=K * ctx.dvol * S.O))
add("6", "decision on the first bar of the new M5 bar (EA marks)", ctx.run(mark_mode=1, band_mode=1))
add("8", "EA configuration (EA marks + M5 average)", ctx.run(**EA))
add("8", "EA configuration + 0.25 bp slippage per fill", ctx.run(slip_bps=0.25, **EA))
add("8", "EA configuration + 0.5 bp slippage per fill", ctx.run(slip_bps=0.5, **EA))
add("8", "EA configuration + spread 1.0 bp + 0.25 bp slippage", c10.run(slip_bps=0.25, **EA), c10)
add("8", "EA configuration + spread 1.0 bp + 0.5 bp slippage", c10.run(slip_bps=0.5, **EA), c10)
T = pd.DataFrame(rows)
with pd.option_context("display.width", 250, "display.max_colwidth", 70):
    print(T.to_string(index=False))
print("\nD_ = DESIGN 2013-2019, V_ = VALID 2020-2023; n trades, bp = mean net return per trade in basis points, sharpe = annualised")
print("Sharpe of the daily returns at the exposure min(4, 2 % / sigma_d); worst_day_pct = worst daily return 2013-2023 at that exposure.")
