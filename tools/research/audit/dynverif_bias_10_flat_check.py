"""Independent confirmation of the flat-time sensitivity found with the engine in dynverif_bias_09_frozen_cfg.py.

Own implementation only (dynverif_bias_mine, rules of the committed engine); neither oprlib nor oprdyn is imported.
The frozen configuration is simulated WITHOUT its protective stop (my implementation has none; with the engine the
stop moves the Sharpe by 0.01 to 0.02): paper rule, 'now' 0.50 bp, every position closed at the open of the bar
`flat` minutes before 16:00 (12:55 kept on the 13:00 closes), days without a known daily volatility not counted.

usage: dynverif_bias_10_flat_check.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import dynverif_bias_common as V
import dynverif_bias_mine as MM

OPEN = 570


def main():
    print(V.stamp("cur") + "  (this script imports neither oprlib nor oprdyn)")
    m = MM.Mine(V.raw_df(), state="cur", target_bps=0.5, cost="now")
    base_flat = m.flat.copy()
    known = ~np.isnan(m.vol)
    print("   flat time   DESIGN 2013-2019: trades, bp per trade, Sharpe (days with a known volatility)  |  VALID 2020-2023")
    out = {}
    for fl in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 30):
        m.flat = np.where(m.kind == 2, base_flat, 960 - fl - OPEN)
        tr = m.simulate()
        row = []
        for lo, hi in (V.DESIGN, V.VALID):
            sel = m.ok & known & (m.date >= np.datetime64(lo)) & (m.date < np.datetime64(hi))
            t = tr[(tr["date"].values >= np.datetime64(lo)) & (tr["date"].values < np.datetime64(hi))]
            r = np.zeros(len(m.days)); np.add.at(r, t["day"].values, t["ret"].values * m.expo[t["day"].values])
            x = r[sel]
            row.append((len(t), float(t["ret"].mean() * 1e4), float(x.mean() / x.std(ddof=1) * np.sqrt(252)), int(sel.sum())))
        out[fl] = row
        hh = 960 - fl
        print(f"   {hh // 60}:{hh % 60:02d}{'  <- frozen' if fl == 5 else '  <- audited' if fl == 1 else '':12s}  {row[0][0]:5d} trades {row[0][1]:+6.2f} bp Sharpe {row[0][2]:5.2f} ({row[0][3]} days)  |  {row[1][0]:5d} trades {row[1][1]:+6.2f} bp Sharpe {row[1][2]:5.2f} ({row[1][3]} days)")
    m.flat = base_flat
    for i, name in ((0, "DESIGN"), (1, "VALID")):
        sh = {fl: out[fl][i][2] for fl in out}
        others = [v for fl, v in sh.items() if fl != 5]
        print(f"   {name}: Sharpe at 15:55 {sh[5]:.2f}; the other {len(others)} flat times: min {min(others):.2f}, median {float(np.median(others)):.2f}, max {max(others):.2f}; rank of 15:55: {sum(v > sh[5] for v in others) + 1} of {len(sh)}")


if __name__ == "__main__":
    main()
