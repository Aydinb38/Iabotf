"""dynverif_exec 07 - a test the audit does not have: the broker's feed is not the backtest's feed. The decisions are
taken on prices that differ slightly (noise on the close read at each mark; shift of the day's bands as if the 09:30
open / previous close prints were different), the fills stay those of the backtest feed.

    python3 tools/research/audit/dynverif_exec_07_feed.py
"""
import time

import numpy as np

import dynverif_exec_engine as VE

t0 = time.time()
V = VE.Verif()
base = V.run()
chk = V.run(noise_bp=0.0, anchor_noise_bp=0.0, seed=3)
assert len(chk) == len(base) and np.array_equal(chk["ret"].values, base["ret"].values)


def key(t):
    return set(zip(t["d"].values.tolist(), t["dir"].values.tolist(), t["kin"].values.tolist(), t["kout"].values.tolist()))


kb = key(base)
print("  " + V.line("paper run", base))
print("variant (5 seeds): share of the paper trades found identical | DESIGN bp, Sharpe: mean [min .. max] | VALID bp, Sharpe: mean [min .. max]")
for label, kw in (("close read at the mark +- 0.5 bp", dict(noise_bp=0.5)), ("close read at the mark +- 1 bp", dict(noise_bp=1.0)),
                  ("close read at the mark +- 2 bp", dict(noise_bp=2.0)), ("close read at the mark +- 5 bp", dict(noise_bp=5.0)),
                  ("bands of the day shifted +- 1 bp", dict(anchor_noise_bp=1.0)), ("bands of the day shifted +- 2 bp", dict(anchor_noise_bp=2.0)),
                  ("bands of the day shifted +- 5 bp", dict(anchor_noise_bp=5.0)), ("both, 2 bp each", dict(noise_bp=2.0, anchor_noise_bp=2.0))):
    same, st = [], {"DESIGN": [], "VALID": []}
    for seed in range(5):
        t = V.run(seed=seed, **kw)
        same.append(100 * len(kb & key(t)) / len(kb))
        for n in st:
            s = V.stats(t, n)
            st[n].append((s["n"], s["bp"], s["sharpe"]))
    out = []
    for n in ("DESIGN", "VALID"):
        a = np.array(st[n], float)
        out.append(f"{n} n {a[:, 0].mean():.0f}  bp {a[:, 1].mean():.2f} [{a[:, 1].min():.2f} .. {a[:, 1].max():.2f}]  Sharpe {a[:, 2].mean():.2f} [{a[:, 2].min():.2f} .. {a[:, 2].max():.2f}]")
    print(f"  {label:34} identical {np.mean(same):5.1f} % [{min(same):.1f} .. {max(same):.1f}] | " + " | ".join(out))
print(f"{time.time() - t0:.0f} s")
