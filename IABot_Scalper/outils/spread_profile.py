#!/usr/bin/env python3
"""spread_profile.py - profil du spread par minute de la journee (heure de New York) a partir de ticks bid/ask.

Source : jeux de ticks publics CarlosSilva1/*-ticks (Dukascopy via Tickstory, licence CC-BY-4.0), echantillon de
mois de la periode de developpement.  Le niveau absolu du spread depend du courtier ; on n'en garde que la FORME :
spread median de chaque minute / spread median des heures actives.  Le cout du modele = spread moyen publie par
Fusion Markets x ce multiplicateur (prudent : on prend le quantile 75 % de chaque minute).

Usage : python3 spread_profile.py RACINE_TICKS NOM_SORTIE   (ecrit outils/profils/<NOM>.json)
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import data  # noqa: E402


def profile(files):
    acc = []
    for f in files:
        df = pd.read_parquet(f, columns=["timestamp", "bid_price", "ask_price"])
        t = pd.to_datetime(df["timestamp"], utc=True).astype("int64").values // 10**9
        sp = (df["ask_price"] - df["bid_price"]).values
        ok = np.isfinite(sp) & (sp >= 0)
        t, sp = t[ok], sp[ok]
        mins, day = _ny(t)
        wd = pd.to_datetime(t, unit="s").weekday.values
        d = pd.DataFrame({"m": mins, "sp": sp, "wd": wd, "day": day})
        d = d[d.wd < 5]
        # une valeur par (jour, minute) : spread median de la minute (evite de surponderer les minutes agitees)
        g = d.groupby(["day", "m"])["sp"].median().reset_index()
        acc.append(g)
        print(f"  {os.path.basename(f)} : {len(df):,} ticks", flush=True)
    g = pd.concat(acc)
    q50 = g.groupby("m")["sp"].median().reindex(range(1440))
    q75 = g.groupby("m")["sp"].quantile(0.75).reindex(range(1440))
    return q50, q75


def _ny(t):
    return data.local_minutes(t, "ny") if hasattr(data, "local_minutes") else _local(t)


def _local(t):
    off = data.ny_offset(t)
    lt = t + off
    return ((lt % 86400) // 60).astype(np.int64), (lt // 86400).astype(np.int64)


def main():
    root, name = sys.argv[1], sys.argv[2]
    files = sorted(glob.glob(os.path.join(root, "**", "*.parquet"), recursive=True))
    if not files:
        raise SystemExit("aucun fichier de ticks")
    q50, q75 = profile(files)
    # reference : mediane des minutes 10:00-15:30 NY (heures actives des indices US)
    ref = float(np.nanmedian(q50.values[600:930]))
    out = {"source": "CarlosSilva1 ticks (Dukascopy/Tickstory, CC-BY-4.0)", "fichiers": [os.path.relpath(f, root) for f in files],
           "reference_spread_10h_15h30_NY": ref,
           "mult_q50": [None if not np.isfinite(x) else round(float(x) / ref, 4) for x in q50.values],
           "mult_q75": [None if not np.isfinite(x) else round(float(x) / ref, 4) for x in q75.values]}
    os.makedirs(os.path.join(os.path.dirname(__file__), "profils"), exist_ok=True)
    p = os.path.join(os.path.dirname(__file__), "profils", f"{name}.json")
    json.dump(out, open(p, "w"))
    print("ecrit", p, "| spread de reference", ref)
    for hh in (2, 3, 8, 9, 10, 12, 15, 16, 17, 18, 20):
        sl = slice(hh * 60, hh * 60 + 60)
        print(f"  {hh:02d}h NY : x{np.nanmedian(np.array(out['mult_q50'][sl], dtype=float)):.2f} (q75 x{np.nanmedian(np.array(out['mult_q75'][sl], dtype=float)):.2f})")


if __name__ == "__main__":
    main()
