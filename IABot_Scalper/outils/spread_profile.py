#!/usr/bin/env python3
"""spread_profile.py - profil du spread par minute de la journee (heure de New York) a partir de ticks bid/ask.

Source : jeux de ticks publics CarlosSilva1/*-ticks (Dukascopy via Tickstory, licence CC-BY-4.0), echantillon de
mois de la periode de developpement.  Le niveau absolu du spread depend du courtier ; on n'en garde que la FORME :
spread median de chaque minute / spread median des heures actives.  Le cout du modele = spread moyen publie par
Fusion Markets x ce multiplicateur (prudent : on prend le quantile 75 % de chaque minute).

Holdout : meme garde que data.load_oanda.  Seuls les fichiers dont le mois (lu dans le nom, SYMBOLE-AAAA-MM-partNNNN
.parquet, UTC) commence avant la fin sont lus, et les ticks >= fin sont ecartes ; la fin par defaut est le debut du
holdout (2025-12-01) et ne peut pas le depasser sans --autoriser-holdout (qui, sans --fin, lit tous les fichiers).

Usage : python3 spread_profile.py RACINE_TICKS NOM_SORTIE [--fin AAAA-MM-JJ] [--autoriser-holdout]
        (ecrit outils/profils/<NOM>.json)
"""
import argparse
import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import data  # noqa: E402

PROFILS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profils")
MOIS_TICKS = re.compile(r"-(\d{4}-(?:0[1-9]|1[0-2]))-part\d+\.parquet$")   # SYMBOLE-AAAA-MM-partNNNN.parquet (UTC)


def fichiers_ticks(racine, end=data.HOLDOUT_START, allow_holdout=False):
    """Fichiers de ticks sous 'racine' dont le mois commence avant 'end' (end=None : tous).  Meme garde que
    data.load_oanda : sans allow_holdout=True, 'end' ne peut pas depasser le debut du holdout ; un nom de fichier
    illisible est refuse."""
    data.garde_holdout(end, allow_holdout)
    files = sorted(glob.glob(os.path.join(racine, "**", "*.parquet"), recursive=True))
    if not files:
        raise SystemExit("aucun fichier de ticks")
    files = data.fichiers_avant(files, MOIS_TICKS, end, allow_holdout)
    if not files:
        raise SystemExit(f"aucun fichier de ticks avant {end}")
    return files


def profile(files, end=data.HOLDOUT_START):
    """Spread median et quantile 75 % de chaque minute de la journee de New York ; ticks >= end ecartes (end=None :
    aucun filtre)."""
    acc = []
    t_end = None if end is None else data.ts(end)
    for f in files:
        df = pd.read_parquet(f, columns=["timestamp", "bid_price", "ask_price"])
        t = data.epoch_s(df["timestamp"])
        sp = (df["ask_price"] - df["bid_price"]).values
        ok = np.isfinite(sp) & (sp >= 0)
        if t_end is not None:
            ok &= t < t_end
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


def main(argv=None):
    ap = argparse.ArgumentParser(description="profil horaire du spread (heure de New York) a partir de ticks bid/ask")
    ap.add_argument("racine", help="racine des ticks parquet, ex. data/hf/ticks/CarlosSilva1__xauusd-ticks")
    ap.add_argument("nom", help="nom du profil : ecrit outils/profils/<nom>.json")
    ap.add_argument("--fin", default=None,
                    help=f"premiere date exclue (AAAA-MM-JJ) ; defaut : debut du holdout ({data.HOLDOUT_START})")
    ap.add_argument("--autoriser-holdout", action="store_true",
                    help="leve la garde du holdout ; sans --fin, lit tous les fichiers (jamais pour une decision)")
    a = ap.parse_args(argv)
    root, name = a.racine, a.nom
    end = a.fin if a.fin is not None else (None if a.autoriser_holdout else data.HOLDOUT_START)
    files = fichiers_ticks(root, end, a.autoriser_holdout)
    q50, q75 = profile(files, end)
    # reference : mediane des minutes 10:00-15:30 NY (heures actives des indices US)
    ref = float(np.nanmedian(q50.values[600:930]))
    out = {"source": "CarlosSilva1 ticks (Dukascopy/Tickstory, CC-BY-4.0)", "fichiers": [os.path.relpath(f, root) for f in files],
           "reference_spread_10h_15h30_NY": ref,
           "mult_q50": [None if not np.isfinite(x) else round(float(x) / ref, 4) for x in q50.values],
           "mult_q75": [None if not np.isfinite(x) else round(float(x) / ref, 4) for x in q75.values]}
    os.makedirs(PROFILS, exist_ok=True)
    p = os.path.join(PROFILS, f"{name}.json")
    with open(p, "w") as fh:
        json.dump(out, fh)
    print("ecrit", p, "| spread de reference", ref)
    for hh in (2, 3, 8, 9, 10, 12, 15, 16, 17, 18, 20):
        sl = slice(hh * 60, hh * 60 + 60)
        print(f"  {hh:02d}h NY : x{np.nanmedian(np.array(out['mult_q50'][sl], dtype=float)):.2f} (q75 x{np.nanmedian(np.array(out['mult_q75'][sl], dtype=float)):.2f})")


if __name__ == "__main__":
    main()
