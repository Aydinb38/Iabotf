#!/usr/bin/env python3
"""Évaluation de la configuration retenue de l'OPR dynamique (celle de l'Expert Advisor IABot_OPR.mq5).

Sans option, seules les périodes de mise au point (2013-2019) et de validation (2020-2023) sont lues. L'option
--holdout ajoute la période gardée de côté (2024 et après) : elle n'a été regardée qu'UNE fois, après le gel de la
configuration, et n'a servi à choisir aucun réglage.

usage : opr_dyn_report.py [--symbol US100] [--bps 0.5] [--holdout] [--out results/opr/rapport.md] [--csv dossier]
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import oprlib as L          # noqa: E402
import oprdyn as D          # noqa: E402

# ---- configuration gelée (identique aux réglages par défaut de l'Expert Advisor) ------------------------------------
# first : première décision, en minutes après l'ouverture ; flat : tout fermer, en minutes avant la clôture
CFG = dict(lookback=14, vm=1.0, first=30, step=30, flat=5, trail=3, stop_k=1.0, vol_n=14)
PROFILES = [("Prudent", 0.01, 2.0), ("Équilibré", 0.02, 4.0), ("Dynamique", 0.03, 6.0), ("Maximum", 0.04, 8.0)]
DEFAULT_PROFILE = 1
PERIODS = [("Mise au point 2013-2019", L.DESIGN), ("Validation 2020-2023", L.VALID)]
HOLDOUT = ("Hors échantillon 2024-2026", L.HOLDOUT)


def simulate(data, period, slip_bps=0.0, **over):
    """Trades and tradable-day mask of one period under the frozen configuration (keyword arguments override it)."""
    c = dict(CFG, **over)
    s = D.Session(data)
    ub, lb = s.noise_bands(c["lookback"], c["vm"])
    mask = data.subset(*period) & s.tradable(c["vol_n"])
    sd = c["stop_k"] * s.daily_vol(c["vol_n"]) * s.O if c["stop_k"] > 0 else None
    tr = D.run_dyn(s, ub, lb, days_mask=mask, stop_dist=sd, first=data.open_min + c["first"], step=c["step"], xstep=c["step"],
                   last_entry=data.close_min, flat_time=data.close_min - c["flat"], trail=c["trail"], slip_bps=slip_bps,
                   direction=c.get("direction", 0))
    return s, tr, mask


def load(symbol, holdout, session=None):
    """Sans --holdout, le fichier tronqué fin 2023 est lu quand il existe (sinon seules les périodes demandées sont simulées)."""
    dv_dir = os.path.join(L.ROOT, "data", "idx_dv")
    if not holdout and os.path.exists(os.path.join(dv_dir, f"{symbol}.parquet")):
        return L.load(symbol, idx_dir=dv_dir, session=session)
    return L.load(symbol, session=session)


def daily(s, tr, mask, target, max_lev, vol_n=14):
    return D.daily_returns(tr, s, sizing="vol", target=target, max_lev=max_lev, vol_n=vol_n, days_mask=mask)


def row(label, s, tr, mask, target, max_lev):
    dr = daily(s, tr, mask, target, max_lev)
    p, t = D.perf(dr), D.trade_stats(tr)
    if not p.get("days"):
        return None
    return {"": label, "trades": t.get("n", 0), "gagnants %": t.get("win", 0), "gain moyen (pb)": t.get("avg_bps", 0), "PF": t.get("pf", 0),
            "rendement annuel %": p["cagr"], "Sharpe": p["sharpe"], "drawdown max %": p["dd"], "mois positifs %": p["months_pos"],
            "mois médian %": p["med_month"], "pire mois %": p["worst_month"], "pire jour %": round(float(dr.min() * 100), 2),
            "années positives": p["years_pos"]}


def bootstrap_paths(r, n_paths, horizon, block, seed):
    """Parcours fictifs : journées tirées au sort par blocs de longueur moyenne `block` (bootstrap stationnaire)."""
    rng = np.random.default_rng(seed)
    n = len(r)
    start = rng.integers(0, n, size=(n_paths, horizon))
    new = rng.random((n_paths, horizon)) < 1.0 / block
    idx = np.empty((n_paths, horizon), dtype=np.int64)
    idx[:, 0] = start[:, 0]
    for t in range(1, horizon):
        idx[:, t] = np.where(new[:, t], start[:, t], (idx[:, t - 1] + 1) % n)
    return r[idx]


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r.values) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="US100")
    ap.add_argument("--bps", type=float, default=0.0, help="spread médian de séance supposé, en points de base du prix (0 = celui de l'indice)")
    ap.add_argument("--indices", action="store_true", help="ajoute la comparaison des indices")
    ap.add_argument("--holdout", action="store_true", help="ajoute la période gardée de côté (2024 et après)")
    ap.add_argument("--out", default="")
    ap.add_argument("--csv", default="", help="dossier où écrire les trades et les rendements journaliers")
    a = ap.parse_args()

    if a.bps <= 0:
        a.bps = L.NOW_BPS[a.symbol]
    base = load(a.symbol, a.holdout)
    periods = PERIODS + ([HOLDOUT] if a.holdout else [])
    now = L.with_costs(base, "now", target_bps=a.bps)
    name, target, max_lev = PROFILES[DEFAULT_PROFILE]
    out = []
    w = out.append

    w(f"# OPR dynamique sur {a.symbol} : résultats de la configuration retenue\n")
    w(f"Configuration : zone de bruit apprise sur {CFG['lookback']} séances (largeur x{CFG['vm']:g}), décisions toutes les {CFG['step']} minutes "
      f"à partir de {CFG['first']} minutes après l'ouverture, sortie suiveuse, tout est fermé {CFG['flat']} minutes avant la clôture "
      f"(pour Wall Street : de 10h00 à 15h30, fermeture à 15h55, heure de New York), stop de protection à {CFG['stop_k']:g} x la volatilité "
      f"journalière. Profil {name} : volatilité visée {target * 100:g} % par jour, exposition plafonnée à x{max_lev:g}.\n")
    w(f"Coûts : spread médian de séance de {a.bps:g} pb du prix (niveau d'aujourd'hui), payé à chaque aller-retour, sans glissement "
      f"sauf mention contraire. Rendements composés, sans frais de financement (aucune position n'est gardée la nuit).\n")

    # 1. par période
    w("## 1. Par période\n")
    rows, keep = [], {}
    for label, per in periods:
        s, tr, mask = simulate(now, per)
        keep[label] = (s, tr, mask)
        rows.append(row(label, s, tr, mask, target, max_lev))
    w(md(pd.DataFrame([r for r in rows if r])) + "\n")

    # 2. par année
    w("## 2. Par année\n")
    rows = []
    for label, per in periods:
        s, tr, mask = keep[label]
        dr = daily(s, tr, mask, target, max_lev)
        for y in sorted(set(dr.index.year)):
            x = dr[dr.index.year == y]
            t = tr[pd.DatetimeIndex(tr["date"]).year == y]
            eq = (1 + x).cumprod()
            dd = float(np.max(1 - np.r_[1.0, eq.values] / np.maximum.accumulate(np.r_[1.0, eq.values])) * 100)
            mon = (1 + x).groupby(x.index.month).prod() - 1
            rows.append({"année": y, "trades": len(t), "rendement %": round(float((eq.iloc[-1] - 1) * 100), 1),
                         "Sharpe": round(float(x.mean() / x.std() * np.sqrt(252)), 2) if x.std() > 0 else 0.0,
                         "drawdown max %": round(dd, 1), "mois positifs": f"{int((mon > 0).sum())}/{len(mon)}",
                         "pire mois %": round(float(mon.min() * 100), 1), "meilleur mois %": round(float(mon.max() * 100), 1)})
    w(md(pd.DataFrame(rows)) + "\n")

    # 3. mois par mois
    w("## 3. Mois par mois (rendement en %)\n")
    allr = pd.concat([daily(*keep[label], target, max_lev) for label, _ in periods]).sort_index()
    mon = ((1 + allr).groupby([allr.index.year, allr.index.month]).prod() - 1) * 100
    tab = mon.unstack().round(1)
    tab.columns = ["janv", "févr", "mars", "avr", "mai", "juin", "juil", "août", "sept", "oct", "nov", "déc"][:len(tab.columns)]
    tab.insert(0, "année", [str(int(y)) for y in tab.index])
    w(md(tab) + "\n")
    w(f"Sur {len(mon)} mois : {int((mon > 0).sum())} positifs ({(mon > 0).mean() * 100:.0f} %), médiane {mon.median():+.1f} %, "
      f"meilleur {mon.max():+.1f} %, pire {mon.min():+.1f} %.\n")

    # 4. résistance aux coûts
    w("## 4. Résistance aux coûts d'exécution\n")
    rows = []
    tests = [(f"spread {a.bps:g} pb (référence)", dict(bps=a.bps, slip=0.0)), ("spread 0,75 pb", dict(bps=0.75, slip=0.0)),
             ("spread 1 pb", dict(bps=1.0, slip=0.0)), ("spread 1,5 pb", dict(bps=1.5, slip=0.0)),
             (f"spread {a.bps:g} pb + glissement 0,25 pb par ordre", dict(bps=a.bps, slip=0.25)),
             (f"spread {a.bps:g} pb + glissement 0,5 pb par ordre", dict(bps=a.bps, slip=0.5)),
             (f"spread {a.bps:g} pb + glissement 1 pb par ordre", dict(bps=a.bps, slip=1.0)),
             ("spread 1 pb + glissement 0,5 pb par ordre", dict(bps=1.0, slip=0.5)),
             ("spreads enregistrés à l'époque", dict(bps=None, slip=0.0)), ("sans aucun coût (brut)", dict(bps=0.0, slip=0.0))]
    for label, t in tests:
        data = base if t["bps"] is None else (L.with_costs(base, "zero") if t["bps"] == 0 else L.with_costs(base, "now", target_bps=t["bps"]))
        r = {"hypothèse": label}
        for plabel, per in periods:
            s, tr, mask = simulate(data, per, slip_bps=t["slip"])
            p, st = D.perf(daily(s, tr, mask, target, max_lev)), D.trade_stats(tr)
            short = plabel.split(" ")[0] + " " + plabel.split(" ")[-1]
            r[f"{short} : gain moyen (pb)"] = st.get("avg_bps", 0)
            r[f"{short} : Sharpe"] = p.get("sharpe", 0)
            r[f"{short} : rendement annuel %"] = p.get("cagr", 0)
        rows.append(r)
    w(md(pd.DataFrame(rows)) + "\n")

    # 5. profils de risque
    w("## 5. Profils de risque\n")
    rows = []
    for pname, tg, ml in PROFILES:
        for plabel, per in periods:
            s, tr, mask = keep[plabel]
            r = row(f"{pname} ({tg * 100:g} %/jour, max x{ml:g}) - {plabel}", s, tr, mask, tg, ml)
            if r:
                rows.append({k: r[k] for k in ("", "rendement annuel %", "Sharpe", "drawdown max %", "mois positifs %", "mois médian %",
                                               "pire mois %", "pire jour %", "années positives")})
    w(md(pd.DataFrame(rows)) + "\n")

    # 6. stop de protection et heure de clôture (pour mémoire)
    w("## 6. Variantes (pour mémoire : aucune n'est retenue pour sa performance)\n")
    rows = []
    for label, over in (("configuration retenue", {}), ("sans stop de protection", dict(stop_k=0.0)), ("stop à 0,5 x volatilité", dict(stop_k=0.5)),
                        ("stop à 2 x volatilité", dict(stop_k=2.0)), ("tout fermer à 15h59", dict(flat=1)),
                        ("zone apprise sur 10 séances", dict(lookback=10)), ("zone apprise sur 20 séances", dict(lookback=20)),
                        ("zone x0,8", dict(vm=0.8)), ("zone x1,2", dict(vm=1.2)),
                        ("décisions toutes les 15 minutes", dict(step=15)), ("décisions toutes les 60 minutes", dict(step=60))):
        r = {"variante": label}
        for plabel, per in periods:
            s, tr, mask = simulate(now, per, **over)
            p, st = D.perf(daily(s, tr, mask, target, max_lev)), D.trade_stats(tr)
            short = plabel.split(" ")[0] + " " + plabel.split(" ")[-1]
            r[f"{short} : trades"] = st.get("n", 0)
            r[f"{short} : Sharpe"] = p.get("sharpe", 0)
            r[f"{short} : drawdown %"] = p.get("dd", 0)
        rows.append(r)
    w(md(pd.DataFrame(rows)) + "\n")

    # 7. grille de décision décalée
    w("## 7. Et si le robot décidait à d'autres minutes ?\n")
    w("Les décisions sont prises aux heures et demi-heures rondes (10h00, 10h30...). Pour mesurer ce que cela doit au hasard, "
      "la même stratégie est rejouée avec une grille décalée de 1 à 29 minutes (10h01, 10h31... puis 10h02, 10h32...). Le décalage "
      "d'une minute sert aussi de test de retard d'exécution.\n")
    rows, sh = [], {}
    for plabel, per in periods:
        vals = []
        for k in range(30):
            s, tr, mask = simulate(now, per, first=CFG["first"] + k)
            vals.append((D.perf(daily(s, tr, mask, target, max_lev)).get("sharpe", 0), D.trade_stats(tr).get("avg_bps", 0)))
        sh[plabel] = vals
    for label, f in (("grille retenue (minutes rondes)", lambda v: v[0]), ("décalée d'une minute", lambda v: v[1]),
                     ("moyenne des 30 grilles", lambda v: tuple(round(float(np.mean([x[i] for x in v])), 2) for i in (0, 1))),
                     ("la moins bonne des 30", lambda v: tuple(min(x[i] for x in v) for i in (0, 1))),
                     ("la meilleure des 30", lambda v: tuple(max(x[i] for x in v) for i in (0, 1)))):
        r = {"grille": label}
        for plabel, _ in periods:
            short = plabel.split(" ")[0] + " " + plabel.split(" ")[-1]
            r[f"{short} : Sharpe"], r[f"{short} : gain moyen (pb)"] = f(sh[plabel])
        rows.append(r)
    r = {"grille": "rang de la grille retenue (1 = meilleure)"}
    for plabel, _ in periods:
        short = plabel.split(" ")[0] + " " + plabel.split(" ")[-1]
        r[f"{short} : Sharpe"] = f"{1 + sum(v[0] > sh[plabel][0][0] for v in sh[plabel])}/30"
        r[f"{short} : gain moyen (pb)"] = f"{1 + sum(v[1] > sh[plabel][0][1] for v in sh[plabel])}/30"
    rows.append(r)
    w(md(pd.DataFrame(rows)) + "\n")

    # 8. achats et ventes
    w("## 8. Achats et ventes séparément\n")
    rows = []
    for label, d in (("achats et ventes (retenu)", 0), ("achats seulement", 1), ("ventes seulement", -1)):
        r = {"sens": label}
        for plabel, per in periods:
            s, tr, mask = simulate(now, per, direction=d)
            p, st = D.perf(daily(s, tr, mask, target, max_lev)), D.trade_stats(tr)
            short = plabel.split(" ")[0] + " " + plabel.split(" ")[-1]
            r[f"{short} : trades"] = st.get("n", 0)
            r[f"{short} : gain moyen (pb)"] = st.get("avg_bps", 0)
            r[f"{short} : Sharpe"] = p.get("sharpe", 0)
            r[f"{short} : rendement annuel %"] = p.get("cagr", 0)
        rows.append(r)
    w(md(pd.DataFrame(rows)) + "\n")

    # 9. comparaison des indices
    if a.indices:
        w("## 9. Les autres indices avec exactement les mêmes règles\n")
        w("Chaque indice est testé sur sa propre séance (ouverture de sa bourse), puis les indices européens sur la séance de "
          "Wall Street. Spread : niveau d'aujourd'hui de chaque indice.\n")
        NY = ("America/New_York", 570, 960)
        todo = [(sym, None) for sym in ("US100", "US500", "US30", "US2000", "GER40", "FRA40", "UK100", "JP225")] + \
               [(sym, NY) for sym in ("GER40", "FRA40", "UK100")]
        rows = []
        for sym, session in todo:
            try:
                b = load(sym, a.holdout, session)
            except FileNotFoundError:
                continue
            d = L.with_costs(b, "now", target_bps=L.NOW_BPS[sym])
            r = {"indice": sym + (" (séance de Wall Street)" if session else ""), "spread (pb)": L.NOW_BPS[sym]}
            for plabel, per in periods:
                s, tr, mask = simulate(d, per)
                p, st = D.perf(daily(s, tr, mask, target, max_lev)), D.trade_stats(tr)
                short = plabel.split(" ")[0] + " " + plabel.split(" ")[-1]
                r[f"{short} : trades"] = st.get("n", 0)
                r[f"{short} : gain moyen (pb)"] = st.get("avg_bps", 0)
                r[f"{short} : Sharpe"] = p.get("sharpe", 0)
                r[f"{short} : rendement annuel %"] = p.get("cagr", 0)
                r[f"{short} : drawdown %"] = p.get("dd", 0)
            rows.append(r)
        w(md(pd.DataFrame(rows)) + "\n")

    # 10. à quoi s'attendre : rééchantillonnage des journées
    w("## 10. À quoi s'attendre sur 3 ans : 5 000 tirages au sort\n")
    w("Les journées du backtest (toutes périodes réunies) sont tirées au sort par blocs d'une dizaine de jours pour fabriquer 5 000 "
      "parcours de 3 ans. « Avantage divisé par deux » : la même chose en retirant à chaque journée la moitié du gain moyen, "
      "pour le cas où le réel ferait deux fois moins bien que le backtest.\n")
    rows = []
    for half in (False, True):
        for pname, tg, ml in PROFILES:
            dr = pd.concat([daily(*keep[label], tg, ml) for label, _ in periods]).sort_index().to_numpy(copy=True)
            x = bootstrap_paths(dr - (0.5 * dr.mean() if half else 0.0), 5000, 756, 10, 12345)
            eq = np.cumprod(1.0 + x, axis=1)
            cagr = (eq[:, -1] ** (252.0 / x.shape[1]) - 1.0) * 100.0
            peak = np.maximum.accumulate(np.maximum(eq, 1.0), axis=1)
            dd = (1.0 - eq / peak).max(axis=1) * 100.0
            years = np.prod(1.0 + x.reshape(len(x), 3, 252), axis=2) - 1.0
            months = np.prod(1.0 + x.reshape(len(x), 36, 21), axis=2) - 1.0
            rows.append({"hypothèse": "avantage divisé par deux" if half else "comme le backtest", "profil": pname,
                         "rendement annuel médian %": round(float(np.median(cagr)), 1),
                         "1 cas sur 20 fait moins de (% par an)": round(float(np.percentile(cagr, 5)), 1),
                         "1 cas sur 20 fait plus de (% par an)": round(float(np.percentile(cagr, 95)), 1),
                         "3 ans perdants (% des cas)": round(float((cagr < 0).mean() * 100), 1),
                         "années perdantes %": round(float((years < 0).mean() * 100), 1),
                         "mois perdants %": round(float((months < 0).mean() * 100), 1),
                         "creux médian %": round(float(np.median(dd)), 1),
                         "creux dépassé 1 fois sur 20 %": round(float(np.percentile(dd, 95)), 1)})
    w(md(pd.DataFrame(rows)) + "\n")

    # 11. minute de fermeture
    w("## 11. Et si le robot fermait à une autre minute ?\n")
    w(f"Le robot ferme tout {CFG['flat']} minutes avant la clôture (15h55 à New York). Pour mesurer ce que ce choix doit au hasard, la "
      "même stratégie est rejouée avec une fermeture à chaque minute de 15h30 à 15h59.\n")
    rows, sh = [], {}
    for plabel, per in periods:
        vals = {}
        for k in range(1, 31):
            s, tr, mask = simulate(now, per, flat=k)
            vals[k] = (D.perf(daily(s, tr, mask, target, max_lev)).get("sharpe", 0), D.trade_stats(tr).get("avg_bps", 0))
        sh[plabel] = vals
    for label, f in ((f"fermeture retenue (15h{60 - CFG['flat']})", lambda v: v[CFG["flat"]]), ("fermeture à 15h59", lambda v: v[1]),
                     ("fermeture à 15h50", lambda v: v[10]), ("fermeture à 15h45", lambda v: v[15]),
                     ("moyenne des 30 minutes", lambda v: tuple(round(float(np.mean([x[i] for x in v.values()])), 2) for i in (0, 1))),
                     ("la moins bonne des 30", lambda v: tuple(min(x[i] for x in v.values()) for i in (0, 1))),
                     ("la meilleure des 30", lambda v: tuple(max(x[i] for x in v.values()) for i in (0, 1)))):
        r = {"fermeture": label}
        for plabel, _ in periods:
            short = plabel.split(" ")[0] + " " + plabel.split(" ")[-1]
            r[f"{short} : Sharpe"], r[f"{short} : gain moyen (pb)"] = f(sh[plabel])
        rows.append(r)
    r = {"fermeture": "rang de la fermeture retenue (1 = meilleure)"}
    for plabel, _ in periods:
        short = plabel.split(" ")[0] + " " + plabel.split(" ")[-1]
        ref = sh[plabel][CFG["flat"]]
        r[f"{short} : Sharpe"] = f"{1 + sum(v[0] > ref[0] for v in sh[plabel].values())}/30"
        r[f"{short} : gain moyen (pb)"] = f"{1 + sum(v[1] > ref[1] for v in sh[plabel].values())}/30"
    rows.append(r)
    w(md(pd.DataFrame(rows)) + "\n")

    text = "\n".join(out)
    print(text)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, "w", encoding="utf-8").write(text + "\n")
    if a.csv:
        os.makedirs(a.csv, exist_ok=True)
        trs = pd.concat([keep[label][1].assign(periode=label) for label, _ in periods])
        trs[["date", "periode", "dir", "entry_min", "exit_min", "fill", "exit", "reason", "ret"]].to_csv(
            os.path.join(a.csv, f"{a.symbol}_trades.csv"), index=False, float_format="%.6f")
        allr.rename("rendement").to_csv(os.path.join(a.csv, f"{a.symbol}_jours.csv"), float_format="%.6f", index_label="date")


if __name__ == "__main__":
    main()
