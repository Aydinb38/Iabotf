#!/usr/bin/env python3
"""Convertit l'export de trades de l'emulateur (--trades) au format attendu par outils/validation.py.
usage : emu_to_trades.py trades_emu.csv sortie.csv [--from AAAA-MM-JJ] [--to AAAA-MM-JJ]
Le profit de l'emulateur est deja net (commission incluse) ; swap inclus dans profit."""
import argparse, csv
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--from", dest="f", default=None); ap.add_argument("--to", dest="t", default=None)
a = ap.parse_args()
n = 0
with open(a.src, newline="") as fi, open(a.out, "w", newline="") as fo:
    w = csv.writer(fo); w.writerow(["close_time", "direction", "volume", "gross_pnl", "commission", "swap", "net_pnl"])
    for r in csv.DictReader(fi):
        ct = r["close_time"]  # format emulateur AAAA.MM.JJ HH:MM:SS
        d = ct[:10].replace(".", "-")
        if (a.f and d < a.f) or (a.t and d >= a.t):
            continue
        p = float(r["profit"])
        w.writerow([ct, 1 if r["type"] == "BUY" else -1, r["volume"], f"{p:.2f}", "0.00", "0.00", f"{p:.2f}"])
        n += 1
print(n, "trades ->", a.out)
