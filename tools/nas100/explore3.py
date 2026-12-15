#!/usr/bin/env python3
"""Exploration 3 — (a) dérive moyenne par tranche horaire sur 24 h, (b) écart d'ouverture, (c) apprentissage automatique :
un modèle d'arbres boostés trouve-t-il de la prévisibilité à 15/30/60 min ou jusqu'à la clôture au-delà du coût ?

Période d'EXPLORATION seule. (c) : apprentissage 2011-2015, test 2016-2018 (jamais vus par le modèle).

usage: explore3.py [--no-ml]
"""
import argparse
import numpy as np
import pandas as pd
from nasdata import load_days, M_OPEN, M_CLOSE, EXPLO_END, N_MIN
from explore2 import prep, cell

BP = 1e4


def build_panel(D, P, step=5, t0=10, t1=376):
    """Une ligne par (jour, minute de décision t) ; variables connues à la clôture de la bougie t-1 ; entrée à l'ouverture de t."""
    c, o, h, l, O, PC, sig, ok, avg = P["c"], P["o"], P["h"], P["l"], P["O"], P["PC"], P["sig"], P["ok"], P["avg"]
    n = len(O)
    dv = sig[:, 388]                                              # mouvement typique ouverture->clôture (14 séances)
    dvs = pd.Series(dv)
    volreg = (dvs / dvs.rolling(250, min_periods=120).median()).values
    r1 = np.abs(c[:, 1:] / c[:, :-1] - 1)
    cs_r1 = np.cumsum(np.nan_to_num(r1), axis=1)
    hi = np.maximum.accumulate(h, axis=1)
    lo = np.minimum.accumulate(l, axis=1)
    x_all = (c / O[:, None] - 1) / sig
    prev1 = np.r_[np.nan, (PC[1:] / np.r_[np.nan, PC[1:-1]] - 1)]   # rendement de la veille (clôture/clôture)
    prev1 = np.r_[np.nan, PC[1:] / PC[:-1] - 1]
    pcs = pd.Series(PC)
    prev5 = (pcs / pcs.shift(5) - 1).values
    rows = []
    for t in range(t0, t1, step):
        k = t - 1
        s1 = cs_r1[:, k - 1] / k * 1.25                              # écart-type M1 du jour (approx. depuis la moyenne des |r|)
        s1 = np.where(s1 > 0, s1, np.nan)
        f = {
            "day": np.arange(n), "t": np.full(n, t),
            "x": x_all[:, k],
            "xpc": (c[:, k] / PC - 1) / dv,
            "gap": (O / PC - 1) / dv,
            "r5": (c[:, k] / c[:, k - 5] - 1) / (s1 * np.sqrt(5)),
            "r15": (c[:, k] / c[:, max(k - 15, 0)] - 1) / (s1 * np.sqrt(15)),
            "r30": (c[:, k] / c[:, max(k - 30, 0)] - 1) / (s1 * np.sqrt(30)),
            "r60": (c[:, k] / c[:, max(k - 60, 0)] - 1) / (s1 * np.sqrt(60)),
            "dev": (c[:, k] / avg[:, k] - 1) / sig[:, k],
            "pos": (c[:, k] - lo[:, k]) / np.maximum(hi[:, k] - lo[:, k], 1e-9),
            "rvr": (hi[:, k] - lo[:, k]) / O / sig[:, k],
            "volreg": volreg,
            "prev1": prev1 / dv,
            "prev5": prev5 / (dv * np.sqrt(5)),
            "xmax": np.nanmax(x_all[:, :k + 1], axis=1), "xmin": np.nanmin(x_all[:, :k + 1], axis=1),
            "dow": D.dow.astype(float),
            "y15": c[:, min(t + 14, 388)] / o[:, t] - 1,
            "y30": c[:, min(t + 29, 388)] / o[:, t] - 1,
            "y60": c[:, min(t + 59, 388)] / o[:, t] - 1,
            "ycl": c[:, 388] / o[:, t] - 1,
            "dv": dv,
        }
        df = pd.DataFrame(f)
        df = df[ok]
        rows.append(df)
    pan = pd.concat(rows, ignore_index=True)
    pan["year"] = D.year[pan.day.values]
    return pan


FEATS = ["t", "x", "xpc", "gap", "r5", "r15", "r30", "r60", "dev", "pos", "rvr", "volreg", "prev1", "prev5", "xmax", "xmin", "dow"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-ml", action="store_true")
    a = ap.parse_args()
    D = load_days("cfd", "2011-01-01", str(EXPLO_END.date()))
    P = prep(D)
    ok = P["ok"]

    # ---------------------------------------------------------------- (a) dérive par demi-heure, 24 h
    print("== (a) Rendement moyen par tranche de 30 min sur 24 h (pb ; t) — long seul, brut ==")
    c_, o_, sp_ = D.c, D.o, D.sp
    okd = D.full & np.r_[False, D.full[:-1]]
    out = []
    for m0 in range(0, N_MIN - 30, 30):
        r = c_[okd, m0 + 29] / o_[okd, m0] - 1
        cost = np.nanmedian(sp_[okd, m0] / o_[okd, m0])
        hh = (18 + m0 // 60) % 24
        t = r.mean() / r.std(ddof=1) * np.sqrt(len(r))
        out.append((f"{hh:02d}:{m0 % 60:02d}", r.mean() * BP, t, cost * BP))
    best = sorted(out, key=lambda z: -abs(z[2]))[:8]
    print("  tranches les plus significatives :", "  ".join(f"{k} {m:+.2f}pb(t={t:+.1f}, coût {cc:.1f})" for k, m, t, cc in best))
    r = c_[okd, 9 * 60 - 1] / o_[okd, 8 * 60] - 1          # 02:00-03:00 NY (C6)
    print(f"  C6 dérive 02:00-03:00 : {cell(r)}  coût médian {np.nanmedian(sp_[okd, 8 * 60] / o_[okd, 8 * 60]) * BP:.1f} pb")
    r = D.o[okd, M_OPEN] / np.r_[np.nan, D.c[:-1, M_CLOSE - 1]][okd] - 1
    print(f"  nuit complète (clôture veille -> ouverture 09:30) : {cell(r)} ; séance (09:30 -> 16:00) : {cell(c_[okd, M_CLOSE - 1] / o_[okd, M_OPEN] - 1)}")

    # ---------------------------------------------------------------- (b) écart d'ouverture
    print("\n== (b) Écart d'ouverture : signe(écart) x rendement 09:30->10:00 / 09:30->clôture, par taille (en unités de mouvement typique) ==")
    c, o, O, PC, sig = P["c"], P["o"], P["O"], P["PC"], P["sig"]
    g = (O / PC - 1) / sig[:, 388]
    for b0, b1 in ((0, 0.25), (0.25, 0.5), (0.5, 1.0), (1.0, 9)):
        m = ok & (np.abs(g) >= b0) & (np.abs(g) < b1)
        print(f"  |écart| {b0}-{b1}: 30 min {cell((np.sign(g) * (c[:, 29] / o[:, 0] - 1))[m])}   clôture {cell((np.sign(g) * (c[:, 388] / o[:, 0] - 1))[m])}  n={m.sum()}")

    if a.no_ml:
        return
    # ---------------------------------------------------------------- (c) apprentissage automatique
    import lightgbm as lgb
    pan = build_panel(D, P)
    tr = pan[pan.year <= 2015]
    te = pan[pan.year >= 2016]
    print(f"\n== (c) Arbres boostés : apprentissage 2011-2015 ({len(tr)} lignes), test 2016-2018 ({len(te)} lignes) ==")
    for tgt in ("y15", "y30", "y60", "ycl"):
        ytr = tr[tgt] / tr["dv"]                                    # cible normalisée par la volatilité
        mdl = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.02, num_leaves=8, min_child_samples=800,
                                subsample=0.7, subsample_freq=1, colsample_bytree=0.7, reg_lambda=10.0, verbose=-1, random_state=1)
        mdl.fit(tr[FEATS], ytr)
        p_tr = mdl.predict(tr[FEATS])
        p = mdl.predict(te[FEATS])
        ic_tr = np.corrcoef(p_tr, ytr)[0, 1]
        ic = np.corrcoef(p, te[tgt] / te["dv"])[0, 1]
        q = np.quantile(np.abs(p), [0.8, 0.9, 0.95])
        s = f"  cible {tgt}: corrélation apprentissage {ic_tr:+.3f}  TEST {ic:+.3f} |"
        for name, thr in zip(("top20%", "top10%", "top5%"), q):
            sel = np.abs(p) >= thr
            pnl = np.sign(p[sel]) * te[tgt].values[sel]
            dd = pd.Series(pnl).groupby(te["day"].values[sel]).mean()            # moyenne par jour (obs. dépendantes dans un jour)
            s += f"  {name}: {pnl.mean() * BP:+.2f} pb/trade (t par jour {dd.mean() / dd.std(ddof=1) * np.sqrt(len(dd)):+.1f}, {len(dd)} j)"
        print(s)
        if tgt in ("y30", "ycl"):
            imp = pd.Series(mdl.booster_.feature_importance("gain"), index=FEATS).sort_values(ascending=False)
            print("     importance (gain) :", "  ".join(f"{k}={v / imp.sum() * 100:.0f}%" for k, v in imp.head(8).items()))
    # référence linéaire : le seul signal x (momentum) sur le même test
    for tgt in ("y30", "ycl"):
        sel = np.abs(te["x"].values) >= 1.5
        pnl = np.sign(te["x"].values[sel]) * te[tgt].values[sel]
        dd = pd.Series(pnl).groupby(te["day"].values[sel]).mean()
        print(f"  référence règle simple |x|>=1.5, cible {tgt}: {pnl.mean() * BP:+.2f} pb (t par jour {dd.mean() / dd.std(ddof=1) * np.sqrt(len(dd)):+.1f}, {len(dd)} j)")


if __name__ == "__main__":
    main()
