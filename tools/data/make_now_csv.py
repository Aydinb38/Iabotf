#!/usr/bin/env python3
"""Fichier M1 d'indice "aux coûts d'aujourd'hui" pour l'émulateur MQL5.

Les spreads enregistrés d'un CFD d'indice ont été divisés par 5 à 10, en proportion du prix, entre 2013 et aujourd'hui :
tester 2013 avec le spread de 2013 ne dit pas ce que la stratégie paierait maintenant. Ce script garde les prix et la
forme des spreads (plus larges dans les moments agités) mais les remet à l'échelle, année par année, pour que le spread
médian de la séance de Wall Street vaille `--bps` points de base du prix (1 pb = 0,01 %). Les minutes sans spread
enregistré reçoivent ce spread fixe. C'est la même règle que oprlib.with_costs(model="now") : le moteur de recherche
et l'Expert Advisor sont ainsi testés avec exactement les mêmes coûts.

usage : make_now_csv.py data/m1/US100_DUKA.csv data/m1/US100_NOW.csv [--bps 0.5]
"""
import argparse

import numpy as np
import pandas as pd

POINT = 0.01            # un point de l'émulateur = 0,01 point d'indice


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--bps", type=float, default=0.5, help="spread médian visé pendant la séance, en points de base du prix")
    a = ap.parse_args()

    df = pd.read_csv(a.src)
    ny = pd.to_datetime(df["time"].values - 7 * 3600, unit="s")       # heure serveur = New York + 7 h toute l'année
    minute = ny.hour * 60 + ny.minute
    year = ny.year.values
    sp = df["spread"].to_numpy(dtype=np.float64) * POINT
    recorded = sp > POINT                                              # 0 ou 1 point : pas de spread enregistré
    session = (minute >= 570) & (minute < 960) & (ny.dayofweek < 5) & recorded
    bps = pd.Series(sp[session] / df["open"].values[session] * 1e4)
    med = bps.groupby(year[session]).median()
    ymed = pd.Series(year).map(med).to_numpy(dtype=np.float64)
    ok = recorded & (ymed > 0.05)
    flat = a.bps * 1e-4 * df["close"].to_numpy(dtype=np.float64)
    new = np.where(ok, sp * a.bps / np.where(ok, ymed, 1.0), flat)
    df["spread"] = np.maximum(1, np.rint(new / POINT)).astype(np.int64)
    df.to_csv(a.dst, index=False, float_format="%.2f")

    chk = pd.Series(df["spread"].values[session] * POINT / df["open"].values[session] * 1e4).groupby(year[session]).median()
    print(f"{a.dst} : {len(df)} minutes, spread médian de séance visé {a.bps} pb")
    print("année : spread médian enregistré (pb) -> après remise à l'échelle (pb)")
    for y in med.index:
        print(f"  {y} : {med[y]:6.3f} -> {chk.get(y, float('nan')):6.3f}")


if __name__ == "__main__":
    main()
