#!/usr/bin/env python3
"""emu_csv.py - ecrit un CSV M1 pour l'emulateur MQL5 (tools/mql5emu) a partir des donnees du projet.

Format produit : time,open,high,low,close,spread,tick_volume
  time   : epoch en HEURE SERVEUR Fusion Markets (UTC+2 hiver, UTC+3 pendant l'heure d'ete US = New York + 7 h)
  prix   : BID (mid OANDA - spread/2)
  spread : en points du symbole (entier, >= 1)

Usage : python3 emu_csv.py --oanda EURUSD_EURUSD --digits 5 --spread-price 0.000027 \
            --from 2002-07-01 --to 2002-10-01 --out /chemin/eurusd.csv
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402


def to_server(t_utc):
    """UTC -> heure serveur Fusion (New York + 7 h)."""
    t_utc = np.asarray(t_utc, np.int64)
    return t_utc + data.ny_offset(t_utc) + 7 * 3600


def write_csv(d, path, digits, spread_price, mid=True):
    point = 10.0 ** (-digits)
    t_srv = to_server(d["t"])
    half = spread_price / 2.0 if mid else 0.0
    sp_pts = max(1, int(round(spread_price / point)))
    vol = d.get("v")
    with open(path, "w") as f:
        f.write("time,open,high,low,close,spread,tick_volume\n")
        for i in range(len(t_srv)):
            tv = int(vol[i]) if vol is not None and np.isfinite(vol[i]) else 0
            f.write("%d,%.*f,%.*f,%.*f,%.*f,%d,%d\n" % (
                t_srv[i], digits, d["o"][i] - half, digits, d["h"][i] - half, digits, d["l"][i] - half,
                digits, d["c"][i] - half, sp_pts, max(tv, 1)))
    return len(t_srv)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oanda", required=True, help="nom OANDA, ex. EURUSD_EURUSD")
    ap.add_argument("--digits", type=int, required=True)
    ap.add_argument("--spread-price", type=float, required=True, help="spread moyen en prix (ex. 0.000027)")
    ap.add_argument("--from", dest="t0", required=True)
    ap.add_argument("--to", dest="t1", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--autoriser-holdout", action="store_true",
                    help="autorise --to apres le debut du holdout (2025-12-01) : jamais pour une decision")
    a = ap.parse_args()
    d = data.load_oanda(a.oanda, end=a.t1, allow_holdout=a.autoriser_holdout)
    d = data.slice_time(d, data.ts(a.t0), data.ts(a.t1))
    n = write_csv(d, a.out, a.digits, a.spread_price)
    print(f"{n} barres ecrites dans {a.out}")


if __name__ == "__main__":
    main()
