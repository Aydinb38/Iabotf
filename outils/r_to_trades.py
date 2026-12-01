#!/usr/bin/env python3
"""Transforme des trades exprimes en R (colonnes exit_t, R, w) en trades en argent pour validation.py,
avec un risque fixe en % du capital (capitalisation, mise = risque x poids horaire).
usage : r_to_trades.py trades_R.csv sortie.csv --depot 2000 --risque 0.39 [--depuis AAAA-MM-JJ] [--jusqua AAAA-MM-JJ]"""
import argparse, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--depot", type=float, required=True); ap.add_argument("--risque", type=float, required=True)
ap.add_argument("--depuis", default=None); ap.add_argument("--jusqua", default=None)
a = ap.parse_args()
T = pd.read_csv(a.src).sort_values("exit_t")
if "w" not in T: T["w"] = 1.0
t = pd.to_datetime(T.exit_t, unit="s")
if a.depuis: T = T[t >= a.depuis]; t = t[t >= a.depuis]
if a.jusqua: T = T[t < a.jusqua]; t = t[t < a.jusqua]
eq = a.depot; rows = []
for tt, r, w in zip(t, T.R.values, T.w.values):
    pnl = eq * a.risque / 100.0 * r * w; eq += pnl
    rows.append((tt.strftime("%Y.%m.%d %H:%M:%S"), -1, 0.0, round(pnl, 2), 0.0, 0.0, round(pnl, 2)))
pd.DataFrame(rows, columns=["close_time", "direction", "volume", "gross_pnl", "commission", "swap", "net_pnl"]).to_csv(a.out, index=False)
print(len(rows), "trades ->", a.out, "capital final", round(eq, 2))
