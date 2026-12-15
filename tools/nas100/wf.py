#!/usr/bin/env python3
"""Marche avant (walk-forward) de la règle C1G — protocole de docs/nas100/JOURNAL_ESSAIS.md §2.

Fenêtres : apprentissage 24 mois, test 6 mois, pas 6 mois. Grille de 5 paramètres (108 combinaisons).
Critère de sélection : Sharpe des résultats journaliers en R sur la fenêtre d'apprentissage (>= 60 trades).
Chaque journée étant indépendante (aucun état d'un jour sur l'autre hors moyennes pré-calculées), chaque combinaison
est simulée une fois sur tout l'historique puis découpée par fenêtre.

usage: wf.py [--cost hist|rel] [--end 2025-07-01] [--csv sortie.csv] [--json sortie.json] [--risk 0.5] [--depot 10000]
"""
import argparse
import itertools
import json
import numpy as np
import pandas as pd
from engine import load_prep, run, stats, fmt, n_trials, BP

GRID = dict(k=[1.0, 1.2, 1.5], sl=[0.35, 0.5, 0.75], nlook=[14, 30, 60], tp=[0.0, 1.0], max_tr=[1, 2])
FIXED = dict(anchor="open", gap_min=0.1, trail=2, t_last=330, t_exit=385)
REL = dict(slip_pts=0.0, slip_rel=0.1e-4, sslip_pts=0.0, sslip_rel=0.2e-4)
V1 = dict(k=1.0, sl=0.5, nlook=14, tp=0.0, max_tr=2)


def kw_of(c, cost, stress=1.0):
    kw = dict(FIXED, k_in=c["k"], k_out=c["k"], sl_mult=c["sl"], tp_mult=c["tp"], max_tr=c["max_tr"], sp_mult=stress)
    if cost == "rel":
        kw.update({k: v * stress for k, v in REL.items()})
    else:
        kw.update(slip_pts=0.25 * stress, sslip_pts=0.5 * stress)
    return kw


def daily_R(t, dates):
    s = pd.Series(0.0, index=dates)
    if len(t):
        g = t.groupby("date")["R"].sum()
        s.loc[g.index] = g.values
    return s


def sharpe(x):
    x = np.asarray(x)
    return x.mean() / x.std(ddof=1) * np.sqrt(252) if len(x) > 2 and x.std() > 0 else np.nan


def simulate_all(cost, end, journal=True, stress=1.0, start="2011-01-01", unlock=False):
    combos = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]
    P = load_prep(start, end, cost=cost, spread_bp=0.65, unlock_holdout=unlock)
    dates = P.dates[P.kind == 0]                      # séances normales d'après le calendrier
    res = {}
    for nl in GRID["nlook"]:
        P.set_nlook(nl)
        for c in combos:
            if c["nlook"] != nl:
                continue
            t, s = run(P, journal=journal, cand="C1G", note=f"WF grille x{stress} cal", **kw_of(c, cost, stress))
            res[tuple(c.values())] = (t, daily_R(t, dates))
    return combos, res, dates


def walk(combos, res, dates, first_oos="2013-01-01", last="2025-07-01", is_months=24, oos_months=6, min_tr=60):
    rows, parts = [], []
    oos0 = pd.Timestamp(first_oos)
    while oos0 < pd.Timestamp(last):
        is0 = oos0 - pd.DateOffset(months=is_months)
        oos1 = min(oos0 + pd.DateOffset(months=oos_months), pd.Timestamp(last))
        best, bs = None, -1e9
        for c in combos:
            t, dr = res[tuple(c.values())]
            x = dr[(dr.index >= is0) & (dr.index < oos0)]
            ntr = int(((t.date >= is0) & (t.date < oos0)).sum())
            sh = sharpe(x.values)
            if ntr >= min_tr and not np.isnan(sh) and sh > bs:
                best, bs = c, sh
        if best is None:
            best, bs = dict(V1), np.nan
        t, dr = res[tuple(best.values())]
        xo = dr[(dr.index >= oos0) & (dr.index < oos1)]
        xi = dr[(dr.index >= is0) & (dr.index < oos0)]
        to = t[(t.date >= oos0) & (t.date < oos1)].copy()
        to["win"] = oos0
        parts.append(to)
        r = to.ret.values
        rows.append(dict(oos=str(oos0.date()), **best, is_sharpe=bs, is_meanR=xi.mean(), n=len(to), sumR=to.R.sum(), meanR_day=xo.mean(),
                         pf=(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-12)) if len(r) else np.nan, sharpe=sharpe(xo.values),
                         ret_pct=r.sum() * 100))
        oos0 = oos0 + pd.DateOffset(months=oos_months)
    return pd.DataFrame(rows), pd.concat(parts, ignore_index=True)


def money(trades, depot, risk_pct, sizing="compose"):
    """Compte simulé : chaque trade risque risk_pct % des capitaux (au stop). Renvoie le DataFrame au format validation.py."""
    eq = depot
    out = []
    for _, tr in trades.sort_values(["date", "t_in"]).iterrows():
        base = eq if sizing == "compose" else depot
        risk_money = base * risk_pct / 100.0
        vol = risk_money / tr.sld                      # lots si 1 lot = 1 $ par point
        pnl = tr.R * risk_money
        eq += pnl
        ct = tr.date + pd.Timedelta(hours=9 + 7, minutes=30 + int(tr.t_out))      # heure serveur = New York + 7 h
        out.append((ct.strftime("%Y.%m.%d %H:%M:%S"), "BUY" if tr.dir > 0 else "SELL", round(vol, 4), round(pnl, 2), 0.0, 0.0, round(pnl, 2)))
    return pd.DataFrame(out, columns=["close_time", "direction", "volume", "gross_pnl", "commission", "swap", "net_pnl"]), eq


def summarize(tr, dates, d0, d1, label):
    t = tr[(tr.date >= d0) & (tr.date < d1)]
    dd = dates[(dates >= d0) & (dates < d1)]
    s = stats(t, ndays=len(dd))
    dr = daily_R(t, dd)
    s["sharpe"] = sharpe(dr.values)
    print(f"  {label:<40s} {fmt(s)}")
    return s, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cost", default="hist")
    ap.add_argument("--end", default="2025-07-01")
    ap.add_argument("--gate-start", default="2019-01-01")
    ap.add_argument("--csv", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--risk", type=float, default=0.5)
    ap.add_argument("--depot", type=float, default=10000.0)
    ap.add_argument("--no-journal", action="store_true")
    a = ap.parse_args()
    combos, res, dates = simulate_all(a.cost, a.end, journal=not a.no_journal)
    tab, oos = walk(combos, res, dates, last=a.end)
    pd.set_option("display.width", 250)
    print(f"== Marche avant, coût {a.cost} — fenêtres de test ==")
    print(tab.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    g0, g1 = pd.Timestamp(a.gate_start), pd.Timestamp(a.end)
    print("\n== Agrégat hors échantillon ==")
    s_all, _ = summarize(oos, dates, pd.Timestamp("2013-01-01"), g1, "toutes fenêtres 2013 -> fin")
    s_gate, t_gate = summarize(oos, dates, g0, g1, f"fenêtres de décision {g0.date()} -> fin")
    tg = tab[tab.oos >= str(g0.date())]
    wfe = tg.meanR_day.mean() / tg.is_meanR.mean() if tg.is_meanR.mean() > 0 else np.nan
    prof = float((tg.sumR > 0).mean())
    print(f"  efficacité marche avant (R/jour test ÷ R/jour apprentissage) : {wfe:.2f}   fenêtres de test rentables : {100 * prof:.0f}% ({int((tg.sumR > 0).sum())}/{len(tg)})")
    # paramètres fixes v1 sur les mêmes fenêtres
    t1, _ = res[tuple(V1.values())]
    s_v1, _ = summarize(t1, dates, g0, g1, "paramètres fixes v1, mêmes dates")
    # voisinage : toutes les combinaisons de la grille sur la période de décision
    pfs = []
    for c in combos:
        t, dr = res[tuple(c.values())]
        x = t[(t.date >= g0) & (t.date < g1)].ret.values
        pfs.append(x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12))
    pfs = np.array(pfs)
    print(f"  grille complète sur la période de décision : {100 * (pfs > 1).mean():.0f}% des {len(pfs)} combinaisons rentables ; FP médian {np.median(pfs):.2f}, min {pfs.min():.2f}, max {pfs.max():.2f}")
    print("  par année (fenêtres de test) :", "  ".join(f"{y}:{v.R.sum():+.1f}R/{len(v)}" for y, v in oos.groupby("year")))
    out = dict(cost=a.cost, gate=dict(n=int(s_gate["n"]), pf=float(s_gate["pf"]), t=float(s_gate["t"]), sharpe=float(s_gate["sharpe"]),
                                       avg_bp=float(s_gate["avg_bp"]), avg_R=float(s_gate["avg_R"]), wfe=float(wfe), windows_profitable=prof,
                                       grid_profitable=float((pfs > 1).mean()), grid_pf_median=float(np.median(pfs))),
               all=dict(n=int(s_all["n"]), pf=float(s_all["pf"]), t=float(s_all["t"]), sharpe=float(s_all["sharpe"])),
               v1=dict(n=int(s_v1["n"]), pf=float(s_v1["pf"]), t=float(s_v1["t"]), sharpe=float(s_v1["sharpe"])),
               windows=tab.to_dict(orient="records"), essais=n_trials())
    if a.csv:
        m, eq = money(t_gate, a.depot, a.risk)
        m.to_csv(a.csv, index=False)
        print(f"  compte simulé {a.depot:.0f} à {a.risk}% de risque par trade : capital final {eq:.0f} ; CSV -> {a.csv}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1, default=float)
    print(f"essais journalisés : {n_trials()}")


if __name__ == "__main__":
    main()
