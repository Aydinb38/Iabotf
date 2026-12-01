#!/usr/bin/env python3
"""Monte Carlo par journees (blocs) selon l'horizon : drawdown p50/p95/p99, rendement p5/p50 et probabilite de toucher
le coupe-circuit, pour plusieurs mises de base. Entree : trades en R (colonnes exit_t, R, w) ; une journee = un bloc.
usage : mc_horizon.py trades_R.csv --mises 0.2 0.3 0.39 --annees 1 2 5 --seuil 20"""
import argparse, numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--mises", type=float, nargs="+", default=[0.39])
ap.add_argument("--annees", type=float, nargs="+", default=[1, 2, 5]); ap.add_argument("--seuil", type=float, default=20.0)
ap.add_argument("--sims", type=int, default=4000); ap.add_argument("--jusqua", default=None)
ap.add_argument("--argent", type=float, default=None,
                help="entree = export de l'EA (close_time, net_pnl) avec ce depot : rendements journaliers reels, --mises = multiplicateur")
a = ap.parse_args()
T = pd.read_csv(a.src)
if a.argent:
    t = pd.to_datetime(T.close_time, format="%Y.%m.%d %H:%M:%S"); T = T.assign(exit_t=(t - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)).sort_values("exit_t")
    eq0 = a.argent + T.net_pnl.cumsum().shift(fill_value=0.0)
    T["R"] = T.net_pnl / eq0.groupby(T.exit_t // 86400).transform("first") * 100; T["w"] = 1.0
if "w" not in T: T["w"] = 1.0
if a.jusqua: T = T[pd.to_datetime(T.exit_t, unit="s") < a.jusqua]
day = T.exit_t // 86400; d = (T.R * T.w).groupby(day).sum()
span = (day.max() - day.min()) / 365.25; per_year = len(d) / span
print(f"{len(T)} trades, {len(d)} journees actives sur {span:.1f} ans ({per_year:.0f} journees actives par an)")
rng = np.random.default_rng(7); x = d.values; rows = []
for H in a.annees:
    n = int(round(H * per_year)); idx = rng.integers(0, len(x), (a.sims, n))
    for m in a.mises:
        r = x[idx] * m / 100; eq = np.cumprod(1 + r, axis=1)
        dd = (1 - eq / np.maximum.accumulate(np.maximum(eq, 1.0), axis=1)).max(axis=1) * 100
        fin = (eq[:, -1] - 1) * 100
        rows.append(dict(horizon_ans=H, mise=m, dd_p50=round(np.percentile(dd, 50), 1), dd_p95=round(np.percentile(dd, 95), 1),
                         dd_p99=round(np.percentile(dd, 99), 1), proba_coupe_circuit=round((dd >= a.seuil).mean() * 100, 1),
                         gain_p05=round(np.percentile(fin, 5), 1), gain_p50=round(np.percentile(fin, 50), 1),
                         proba_perte=round((fin < 0).mean() * 100, 1)))
pd.set_option("display.width", 200); print(pd.DataFrame(rows).to_string(index=False))
