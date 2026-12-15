#!/usr/bin/env python3
"""Compare, trade par trade, l'Expert Advisor exécuté dans l'émulateur MT5 et le moteur de recherche Python.

Les deux doivent prendre les mêmes décisions aux mêmes prix quand le modèle de coût est le même
(écart du fichier de données, aucun glissement ajouté, lot fixe de 1).

usage: compare_emu.py trades_emulateur.csv --k 1.2 --sl 0.5 --nlook 60 --tp 1.0 --max-tr 2 [--start 2019-01-01] [--end 2025-07-01]
"""
import argparse
import numpy as np
import pandas as pd
from engine import load_prep, run
from wf import FIXED


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--k", type=float, default=1.2)
    ap.add_argument("--sl", type=float, default=0.5)
    ap.add_argument("--nlook", type=int, default=60)
    ap.add_argument("--tp", type=float, default=1.0)
    ap.add_argument("--max-tr", type=int, default=2)
    ap.add_argument("--start", default="2019-01-01")
    ap.add_argument("--end", default="2025-07-01")
    ap.add_argument("--unlock-holdout", action="store_true")
    ap.add_argument("--show", type=int, default=15)
    a = ap.parse_args()

    E = pd.read_csv(a.csv)
    E["ot"] = pd.to_datetime(E.open_time, format="%Y.%m.%d %H:%M:%S") - pd.Timedelta(hours=7)      # heure de New York
    E["ct"] = pd.to_datetime(E.close_time, format="%Y.%m.%d %H:%M:%S") - pd.Timedelta(hours=7)
    E["date"] = E.ot.dt.normalize()
    E["t_in"] = ((E.ot - E.date).dt.total_seconds() // 60 - 570).astype(int)
    E["t_out"] = ((E.ct - E.date).dt.total_seconds() // 60 - 570).astype(int)
    E["dir"] = np.where(E.type == "BUY", 1, -1)
    E["pts"] = E.dir * (E.close - E.open)
    E = E.rename(columns={"exit": "motif"})

    P = load_prep("2011-01-01", a.end, nlook=a.nlook, cost="hist", unlock_holdout=a.unlock_holdout)
    t, _ = run(P, journal=False, **dict(FIXED, k_in=a.k, k_out=a.k, sl_mult=a.sl, tp_mult=a.tp, max_tr=a.max_tr, slip_pts=0.0, sslip_pts=0.0))
    t = t[(t.date >= a.start) & (t.date < a.end)].copy()
    t["pts"] = t.dir * (t.exit - t.entry)
    t["t_in"] = t.t_in.astype(int)
    t["t_out"] = t.t_out.astype(int)

    m = E.merge(t, on=["date", "t_in"], how="outer", suffixes=("_e", "_p"), indicator=True)
    both = m[m._merge == "both"]
    print(f"émulateur : {len(E)} trades, {E.pts.sum():+.1f} points | moteur : {len(t)} trades, {t.pts.sum():+.1f} points")
    print(f"appariés (même jour, même minute d'entrée) : {len(both)} | émulateur seul : {(m._merge == 'left_only').sum()} | moteur seul : {(m._merge == 'right_only').sum()}")
    if len(both):
        de = (both.open - both.entry).abs()
        dx = (both.close - both.exit).abs()
        dt = (both.t_out_e - both.t_out_p).abs()
        dd = (both.dir_e != both.dir_p).sum()
        print(f"sens différent : {dd} | prix d'entrée : écart max {de.max():.2f} pt, > 0,02 pt : {(de > 0.02).sum()} | "
              f"prix de sortie : écart max {dx.max():.2f} pt, > 0,02 pt : {(dx > 0.02).sum()} | minute de sortie différente : {(dt > 0).sum()}")
        print(f"points sur les trades appariés : émulateur {both.pts_e.sum():+.1f} | moteur {both.pts_p.sum():+.1f}")
        bad = both[(de > 0.02) | (dx > 0.02) | (dt > 0)]
        if len(bad):
            print("écarts :")
            print(bad[["date", "t_in", "dir_e", "open", "entry", "close", "exit", "t_out_e", "t_out_p", "motif", "reason"]]
                  .head(a.show).to_string(index=False))
    for side, lab, cols in (("left_only", "émulateur seul", ["date", "t_in", "dir_e", "open", "close", "t_out_e", "pts_e"]),
                            ("right_only", "moteur seul", ["date", "t_in", "dir_p", "entry", "exit", "t_out_p", "pts_p", "reason"])):
        x = m[m._merge == side]
        if len(x):
            print(f"{lab} :")
            print(x[cols].head(a.show).to_string(index=False))


if __name__ == "__main__":
    main()
