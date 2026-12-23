#!/usr/bin/env python3
"""L'OPR classique (range figé des premières minutes) mesuré avec les mêmes données et les mêmes coûts que l'OPR dynamique.

Règles : range des N premières minutes de la séance, une seule entrée par jour dans les 3 premières heures, risque R =
distance entre l'entrée et le stop, tout est fermé 5 minutes avant la clôture. Spread d'aujourd'hui de chaque indice.
Le Sharpe est celui de la suite des résultats journaliers en R (risque constant par trade).

usage : opr_classic_report.py [--out results/opr/opr_classique.md]
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oprlib as L          # noqa: E402
import oprdyn as D          # noqa: E402
import opr_dyn_report as R  # noqa: E402
from opr_dyn_report import md  # noqa: E402

PERIODS = [("2013-2019", L.DESIGN), ("2020-2023", L.VALID), ("2024-2026", L.HOLDOUT)]
VARIANTS = [
    ("range 15 min, ordre stop sur la borne, stop borne opposée, objectif 2R (la version la plus enseignée)", dict(or_len=15, mode=0, stop_mode=0, stop_k=1.0, tp_R=2.0)),
    ("range 15 min, clôture M5 hors du range, stop borne opposée, objectif 2R", dict(or_len=15, mode=1, stop_mode=0, stop_k=1.0, tp_R=2.0)),
    ("range 15 min, clôture M5 hors du range, stop borne opposée, sortie en fin de séance", dict(or_len=15, mode=1, stop_mode=0, stop_k=1.0, tp_R=0.0)),
    ("range 30 min, ordre stop sur la borne, stop borne opposée, objectif 2R", dict(or_len=30, mode=0, stop_mode=0, stop_k=1.0, tp_R=2.0)),
    ("range 60 min, ordre stop sur la borne, stop borne opposée, objectif 2R", dict(or_len=60, mode=0, stop_mode=0, stop_k=1.0, tp_R=2.0)),
    ("range 5 min, sens de la première bougie, stop borne opposée, sortie en fin de séance", dict(or_len=5, mode=2, stop_mode=0, stop_k=1.0, tp_R=0.0)),
    ("range 5 min, ordre stop sur la borne, stop au milieu du range, sortie en fin de séance", dict(or_len=5, mode=0, stop_mode=4, stop_k=0.5, tp_R=0.0)),
]


def measure(base, data, period, kw, slip=0.0):
    mask = base.subset(*period)
    tr = L.run(data, days_mask=mask, or_start=base.open_min, ctf=5, max_trades=1, last_entry=base.open_min + 180,
               flat_time=base.close_min - 5, slip_bps=slip, **kw)
    s = L.stats(tr)
    days = pd.DatetimeIndex(base.days[mask].astype("datetime64[ns]"))
    day_r = tr.groupby(tr.date).R.sum().reindex(days, fill_value=0.0)
    eq = day_r.cumsum()
    yrs = max((days[-1] - days[0]).days / 365.25, 1e-9)
    risk_bp = float(np.median(tr["D"].values / tr["fill"].values) * 1e4) if len(tr) else 0.0
    return {"trades": s["n"], "gagnants %": s["win"], "R par trade": s["avgR"], "t": s["t"], "R par an": round(float(day_r.sum() / yrs), 1),
            "risque médian (pb)": round(risk_bp, 1),
            "pire creux (R)": round(float((eq.cummax() - eq).max()), 1),
            "Sharpe": round(float(day_r.mean() / day_r.std() * np.sqrt(252)), 2) if day_r.std() > 0 else 0.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    out = ["# OPR classique : range figé des premières minutes\n",
           "Mêmes données M1 et même spread que pour l'OPR dynamique. R = risque du trade (distance entre l'entrée et le stop). "
           "Une entrée par jour au plus, dans les trois premières heures ; tout est fermé 5 minutes avant la clôture.\n",
           "## 1. US100 : les variantes classiques, période par période\n"]
    base = L.load("US100")
    for title, bps, slip in (("Coûts de référence : spread de 0,5 pb, sans glissement", L.NOW_BPS["US100"], 0.0),
                             ("Coûts durcis : spread de 1 pb et glissement de 0,5 pb sur chaque ordre", 1.0, 0.5)):
        out.append(f"### {title}\n")
        data = L.with_costs(base, "now", target_bps=bps)
        r = {"variante": "pour comparaison : OPR dynamique (configuration retenue)", "risque médian (pb du prix)": "-"}
        for pl, per in PERIODS:
            s, tr, mask = R.simulate(data, per, slip_bps=slip)
            r[f"{pl} : R par trade"] = "-"
            r[f"{pl} : t"] = D.trade_stats(tr).get("t", 0)
            r[f"{pl} : Sharpe"] = D.perf(R.daily(s, tr, mask, 0.02, 4.0)).get("sharpe", 0)
        rows = [r]
        for name, kw in VARIANTS:
            r = {"variante": name}
            for pl, per in PERIODS:
                m = measure(base, data, per, kw, slip)
                r.setdefault("risque médian (pb du prix)", m["risque médian (pb)"])
                r[f"{pl} : R par trade"] = m["R par trade"]
                r[f"{pl} : t"] = m["t"]
                r[f"{pl} : Sharpe"] = m["Sharpe"]
            rows.append(r)
        out.append(md(pd.DataFrame(rows)) + "\n")
    out.append("Les deux dernières lignes ont un stop très serré : leur résultat dépend beaucoup du coût réel d'exécution "
               "(le coût se compte en fraction du risque, donc un stop deux fois plus serré double le poids des frais).\n")
    out.append("## 2. La version la plus enseignée (range 15 minutes, objectif 2R) sur chaque indice\n")
    rows = []
    for sym in ("US100", "US500", "US30", "US2000", "GER40", "FRA40", "UK100", "JP225"):
        b = L.load(sym)
        d = L.with_costs(b, "now", target_bps=L.NOW_BPS[sym])
        r = {"indice": sym}
        for pl, per in PERIODS:
            m = measure(b, d, per, VARIANTS[0][1])
            r[f"{pl} : trades"] = m["trades"]
            r[f"{pl} : gagnants %"] = m["gagnants %"]
            r[f"{pl} : R par trade"] = m["R par trade"]
            r[f"{pl} : t"] = m["t"]
            r[f"{pl} : Sharpe"] = m["Sharpe"]
        rows.append(r)
    out.append(md(pd.DataFrame(rows)) + "\n")
    text = "\n".join(out)
    print(text)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        open(a.out, "w", encoding="utf-8").write(text + "\n")


if __name__ == "__main__":
    main()
