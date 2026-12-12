#!/usr/bin/env python3
"""check_emu_parity.py - verifie que le simulateur Python (strat_window) reproduit trade par trade l'EA execute dans
l'emulateur MQL5, sur le MEME fichier de barres.

Usage : python3 check_emu_parity.py BARRES.csv TRADES_EMU.csv --zone-in frankfurt --min-in 480 \
            --zone-out frankfurt --min-out 855 --dir -1 --k 3 --n 20 --comm 0.000045 --point 0.00001 --from 2005-03-01
BARRES.csv : fichier produit par emu_csv.py (heure serveur, BID, spread en points).
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import strat_window as sw  # noqa: E402


def server_to_utc_exact(t_srv):
    """Inverse exact de emu_csv.to_server (serveur = New York + 7 h)."""
    t_srv = np.asarray(t_srv, np.int64)
    out = np.empty_like(t_srv)
    for off in (2, 3):
        cand = t_srv - off * 3600
        back = cand + data.ny_offset(cand) + 7 * 3600
        hit = back == t_srv
        out[hit] = cand[hit]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bars")
    ap.add_argument("trades")
    ap.add_argument("--zone-in", required=True)
    ap.add_argument("--min-in", type=int, required=True)
    ap.add_argument("--zone-out", required=True)
    ap.add_argument("--min-out", type=int, required=True)
    ap.add_argument("--dir", type=int, required=True)
    ap.add_argument("--k", type=float, required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--comm", type=float, required=True, help="commission aller-retour en prix par unite")
    ap.add_argument("--point", type=float, required=True)
    ap.add_argument("--from", dest="t0", required=True)
    a = ap.parse_args()

    b = pd.read_csv(a.bars)
    t = server_to_utc_exact(b["time"].values)
    d = {"t": t, "o": b["open"].values, "h": b["high"].values, "l": b["low"].values, "c": b["close"].values,
         "sp": np.maximum(b["spread"].values, 1) * a.point}
    tr = sw.run_module(d, {"comm": a.comm, "slip": 0.0, "slip_stop": 0.0}, zone_in=a.zone_in, min_in=a.min_in,
                       zone_out=a.zone_out, min_out=a.min_out, direction=a.dir, k=a.k, n_sigma=a.n)
    keep = tr["t_in"] >= data.ts(a.t0)
    py = pd.DataFrame({"t_in": tr["t_in"][keep], "t_out": tr["t_out"][keep], "e": tr["e"][keep], "x": tr["x"][keep],
                       "dist": tr["dist"][keep], "code": tr["code"][keep]})

    em = pd.read_csv(a.trades)
    to_epoch = lambda s: data.epoch_s(pd.to_datetime(s, format="%Y.%m.%d %H:%M:%S"))  # noqa: E731
    em["t_in"] = server_to_utc_exact(to_epoch(em["open_time"]))
    em["t_out"] = server_to_utc_exact(to_epoch(em["close_time"]))
    em["dist"] = (em["init_sl"] - em["open"]).abs()

    print(f"trades Python : {len(py)}   trades EA (emulateur) : {len(em)}")
    m = py.merge(em, on="t_in", how="outer", suffixes=("_py", "_ea"), indicator=True)
    only_py = m[m["_merge"] == "left_only"]
    only_ea = m[m["_merge"] == "right_only"]
    both = m[m["_merge"] == "both"]
    print(f"entrees communes : {len(both)}   seulement Python : {len(only_py)}   seulement EA : {len(only_ea)}")
    if len(only_py):
        print("  exemples Python seul :", pd.to_datetime(only_py["t_in"].head(5), unit="s").tolist())
    if len(only_ea):
        print("  exemples EA seul :", pd.to_datetime(only_ea["t_in"].head(5), unit="s").tolist())
    if len(both):
        dx = (both["t_out_py"] - both["t_out_ea"]).abs()
        rel = (both["dist_py"] - both["dist_ea"]).abs() / both["dist_ea"]
        print(f"sorties identiques : {(dx == 0).mean():.1%}   ecart relatif du stop : median {rel.median():.4%}, "
              f"max {rel.max():.4%}")
        bad = both[dx != 0]
        if len(bad):
            print("  sorties differentes (UTC) :")
            for _, r in bad.head(8).iterrows():
                print("   ", pd.to_datetime(r["t_in"], unit="s"), "py", pd.to_datetime(r["t_out_py"], unit="s"),
                      "ea", pd.to_datetime(r["t_out_ea"], unit="s"), "code_py", r["code"], "sortie_ea", r["exit"])
    ok = len(only_py) == 0 and len(only_ea) == 0 and len(both) > 0
    print("PARITE :", "OK" if ok else "ECARTS A EXPLIQUER")


if __name__ == "__main__":
    main()
