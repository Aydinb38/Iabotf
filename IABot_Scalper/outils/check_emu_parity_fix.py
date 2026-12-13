#!/usr/bin/env python3
"""check_emu_parity_fix.py - parite trade par trade entre l'EA (IABot_Scalper v2, execute dans l'emulateur MQL5) et
le simulateur des cycles 2-3 (strat_fix : ancre datee, jours BCE et TARGET exclus, regle 08:30 New York), sur le
MEME fichier de barres.

Usage : python3 -I check_emu_parity_fix.py BARRES.csv TRADES_EMU.csv --spec docs/prereg_cycle3.json \
            --jambes S,L [--L-S 15] [--L-L 15] --point 0.00001 --from 2008-01-01
BARRES.csv : produit par emu_csv.py (heure serveur Fusion, BID, spread en points).
TRADES_EMU.csv : sortie --trades de l'emulateur (type BUY ou SELL).
Jambe d'un trade de l'EA sur EURUSD : vente = S (achat de dollars), achat = L.
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendrier  # noqa: E402
import data  # noqa: E402
import strat_fix as sf  # noqa: E402
from check_emu_parity import server_to_utc_exact  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bars")
    ap.add_argument("trades")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--jambes", required=True, help="ex. S ou S,L")
    ap.add_argument("--L-S", dest="ls", type=int, default=None)
    ap.add_argument("--L-L", dest="ll", type=int, default=None)
    ap.add_argument("--point", type=float, required=True)
    ap.add_argument("--from", dest="t0", required=True)
    ap.add_argument("--to", dest="t1", default=None)
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    legs = a.jambes.split(",")
    L = {}
    if a.ls is not None:
        L["S"] = a.ls
    if a.ll is not None:
        L["L"] = a.ll
    b = pd.read_csv(a.bars)
    t = server_to_utc_exact(b["time"].values)
    d = {"t": t, "o": b["open"].values, "h": b["high"].values, "l": b["low"].values, "c": b["close"].values,
         "sp": np.maximum(b["spread"].values, 1) * a.point}
    zero = {"comm": 0.0, "comm_rel": 0.0, "slip": 0.0, "slip_stop": 0.0}
    tr = sf.variant_trades(d, zero, legs, spec, "EURUSD", L=L or None, excl=calendrier.excluded_days(2000, 2027))
    keep = tr["t_in"] >= data.ts(a.t0)
    if a.t1:
        keep &= tr["t_in"] < data.ts(a.t1)
    py = pd.DataFrame({"t_in": tr["t_in"][keep], "t_out": tr["t_out"][keep], "leg": tr["leg"][keep],
                       "dist": tr["dist"][keep], "code": tr["code"][keep]})

    em = pd.read_csv(a.trades)
    to_epoch = lambda s: data.epoch_s(pd.to_datetime(s, format="%Y.%m.%d %H:%M:%S"))  # noqa: E731
    em["t_in"] = server_to_utc_exact(to_epoch(em["open_time"]))
    em["t_out"] = server_to_utc_exact(to_epoch(em["close_time"]))
    em["dist"] = (em["init_sl"] - em["open"]).abs()
    em["leg"] = np.where(em["type"].astype(str).str.upper().isin(["1", "SELL"]), "S", "L")
    if a.t1:
        em = em[em["t_in"] < data.ts(a.t1)]

    print(f"trades Python : {len(py)} {dict(py['leg'].value_counts())}   trades EA : {len(em)} "
          f"{dict(em['leg'].value_counts())}")
    m = py.merge(em, on=["t_in", "leg"], how="outer", suffixes=("_py", "_ea"), indicator=True)
    only_py = m[m["_merge"] == "left_only"]
    only_ea = m[m["_merge"] == "right_only"]
    both = m[m["_merge"] == "both"]
    print(f"entrees communes : {len(both)}   seulement Python : {len(only_py)}   seulement EA : {len(only_ea)}")
    for name, sub in (("Python seul", only_py), ("EA seul", only_ea)):
        if len(sub):
            print(f"  {name} (UTC, jambe) :", [(str(pd.to_datetime(x, unit='s')), lg) for x, lg in
                                             zip(sub["t_in"].head(12), sub["leg"].head(12))])
    ok_exit = True
    if len(both):
        timed = both["code"] != 0
        dx = (both["t_out_py"] - both["t_out_ea"]).abs()
        rel = (both["dist_py"] - both["dist_ea"]).abs() / both["dist_ea"]
        same_exit = float((dx[timed] == 0).mean()) if timed.any() else float("nan")
        print(f"sorties a l'heure : {int(timed.sum())}, identiques : {same_exit:.2%} ; stops touches (Python) : "
              f"{int((~timed).sum())} ; ecart relatif du stop : median {rel.median():.4%}, max {rel.max():.4%}")
        bad = both[timed & (dx != 0)]
        ok_exit = len(bad) == 0
        for _, r in bad.head(10).iterrows():
            print("   sortie differente :", pd.to_datetime(r["t_in"], unit="s"), r["leg"], "py",
                  pd.to_datetime(r["t_out_py"], unit="s"), "ea", pd.to_datetime(r["t_out_ea"], unit="s"),
                  "sortie_ea", r["exit"])
        # minutes locales observees (controle des regles horaires)
        lm_in = ((both["t_in"] + _off("frankfurt", both["t_in"])) % 86400) // 60
        print("  minutes d'entree (Francfort) :", dict(pd.Series(lm_in).value_counts().sort_index()))
        lo = ((both["t_out_ea"] + _off("frankfurt", both["t_out_ea"])) % 86400) // 60
        print("  minutes de sortie EA (Francfort, sorties a l'heure) :",
              dict(pd.Series(lo[timed]).value_counts().sort_index()))
    ok = len(only_py) == 0 and len(only_ea) == 0 and len(both) > 0 and ok_exit
    print("PARITE :", "OK" if ok else "ECARTS A EXPLIQUER")
    return 0 if ok else 1


def _off(zone, t):
    import strat_window as sw
    return sw.zone_offset(zone, np.asarray(t, np.int64))


if __name__ == "__main__":
    sys.exit(main())
