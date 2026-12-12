#!/usr/bin/env python3
"""r_vers_validation.py - convertit des trades en R nets (sorties du walk-forward Python) en CSV lisible par
validation.py, a risque fixe en % du capital (interets composes).

Usage : python3 r_vers_validation.py OOS_TRADES.csv SORTIE.csv --risque 0.5 --depot 5000
Les couts sont DEJA dans les R (spread, commission, glissement) : la colonne commission est mise a 0 et validation.py
signalera une commission nulle, ce qui est attendu ici (ne pas ajouter --cout-lot).
"""
import argparse

import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entree")
    ap.add_argument("sortie")
    ap.add_argument("--risque", type=float, required=True, help="risque par trade en %% du capital")
    ap.add_argument("--depot", type=float, required=True)
    a = ap.parse_args()
    d = pd.read_csv(a.entree).sort_values("t_out")
    eq = a.depot
    pnl = []
    for r in d["r"].to_numpy(float):
        p = r * a.risque / 100.0 * eq
        pnl.append(p)
        eq += p
    t = pd.to_datetime(d["t_out"].to_numpy(np.int64), unit="s").strftime("%Y.%m.%d %H:%M:%S")
    out = pd.DataFrame({"close_time": t, "direction": 0, "volume": 0.0, "gross_pnl": np.round(pnl, 2),
                        "commission": 0.0, "swap": 0.0, "net_pnl": np.round(pnl, 2)})
    out.to_csv(a.sortie, index=False)
    print(f"{len(out)} trades ecrits dans {a.sortie} ; capital final {eq:,.2f}")


if __name__ == "__main__":
    main()
