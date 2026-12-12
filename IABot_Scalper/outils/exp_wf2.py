#!/usr/bin/env python3
"""exp_wf2.py - walk-forward du cycle 2 (modules FX a heure fixe) a partir de la specification pre-enregistree
docs/prereg_cycle2.json (ecrite AVANT tout lancement, voir docs/PREREG.md, addendum 2).

Usage : python3 exp_wf2.py --cand W1 [--sym EURUSD] [--cost-mult 1.0] [--tag nom] [--no-journal]
  --sym remplace le symbole de la specification (tests de robustesse sur d'autres paires, sans reoptimisation :
  le sens est exprime en dollar US dans la specification et converti pour chaque paire).
Sorties : reports/wf/<tag>_detail.csv, <tag>_grid_full.csv, <tag>_oos_trades.csv + une ligne de journal.
Le holdout (>= 2025-12-01) n'est jamais charge.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt  # noqa: E402
import data  # noqa: E402
import strat_window as sw  # noqa: E402
import wf  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
HOLDOUT_START = "2025-12-01"
COSTS = json.load(open(os.path.join(HERE, "couts_fusion.json")))
SPEC_PATH = os.path.join(ROOT, "docs", "prereg_cycle2.json")

# paire -> (nom OANDA, dollar US en devise de base ?)
FX = {
    "EURUSD": ("EURUSD_EURUSD", False), "GBPUSD": ("GBPUSD_GBPUSD", False), "AUDUSD": ("AUDUSD_AUDUSD", False),
    "NZDUSD": ("NZDUSD_NZDUSD", False), "USDJPY": ("USDJPY_USDJPY", True), "USDCAD": ("USDCAD_USDCAD", True),
    "USDCHF": ("USDCHF_USDCHF", True),
}


def fx_spread(t_utc, base, rule):
    """Spread modele = spread moyen publie x multiplicateur horaire pre-enregistre (addendum 2, point 'couts')."""
    lon = sw.zone_offset("london", t_utc)
    lmin = ((np.asarray(t_utc, np.int64) + lon) % 86400) // 60
    srv = sw.zone_offset("server", t_utc)
    smin = ((np.asarray(t_utc, np.int64) + srv) % 86400) // 60
    m = np.where((lmin >= rule["liquide_debut"]) & (lmin < rule["liquide_fin"]), rule["mult_liquide"],
                 rule["mult_calme"])
    roll = (smin >= 1440 - rule["rollover_min"]) | (smin < rule["rollover_min"])
    m = np.where(roll, rule["mult_rollover"], m)
    return base * m


def load_fx(sym, end, cost_mult, rule):
    name, _ = FX[sym]
    if data.ts(end) > data.ts(HOLDOUT_START):
        raise SystemExit("refus : la periode demandee touche le holdout")
    d = data.load_oanda(name)
    keep = d["t"] < data.ts(end)
    d = {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(keep) else v) for k, v in d.items()}
    c = COSTS[sym]
    sp = fx_spread(d["t"], c["spread"] * cost_mult, rule)
    for k in ("o", "h", "l", "c"):
        d[k] = d[k] - sp / 2.0                 # OANDA = prix moyen -> BID
    d["sp"] = sp
    cost = {"comm": c["commission_rt_prix"] * cost_mult, "slip": c["slippage_par_cote"] * cost_mult,
            "slip_stop": c["slippage_par_cote"] * cost_mult}
    return d, cost


def pair_direction(sym, usd_dir):
    """Sens sur la paire pour un sens donne sur le dollar (+1 = achat de dollars)."""
    return int(usd_dir) if FX[sym][1] else -int(usd_dir)


def run_grid(d, cost, cand, sym):
    grid = {"min_in": cand["min_in"], "min_out": cand["min_out"], "k": cand["k"]}
    names, combos, shape = wf.make_grid(grid)
    direction = pair_direction(sym, cand["usd_dir"])
    trades = []
    for p in combos:
        tr = sw.run_module(d, cost, zone_in=cand["zone_in"], min_in=int(p["min_in"]), zone_out=cand["zone_out"],
                           min_out=int(p["min_out"]), direction=direction, k=float(p["k"]),
                           n_sigma=int(cand.get("n_sigma", 20)), days_allowed=cand.get("days", "12345"))
        trades.append(tr)
    return names, combos, shape, trades


def journal(tag, cand_id, cand, sym, combos, s, wfe, share, rows, nwin, a, start, end):
    path = os.path.join(ROOT, "docs", "JOURNAL_ESSAIS.md")
    npos = sum(1 for r in rows if r.get("n", 0) > 0 and r.get("expR", -1) > 0)
    g = f"min_in={'/'.join(map(str, cand['min_in']))}; min_out={'/'.join(map(str, cand['min_out']))}; " \
        f"k={'/'.join(map(str, cand['k']))}"
    line = (f"| {time.strftime('%Y-%m-%d')} | {tag} | {cand.get('famille', cand_id)} | {sym}_OANDA | grille {len(combos)} pts "
            f"({cand['zone_in']} -> {cand['zone_out']}, dollar {'+' if cand['usd_dir'] > 0 else '-'}) : {g} ; "
            f"couts x{a.cost_mult:g} | WF {start} -> {end} ({nwin} fen. OOS) | {s.get('n', 0)} | {s.get('pf', '-')} | "
            f"{s.get('sr', '-')} | {cand.get('independance', 'a estimer')} | OOS concatene : esp {s.get('expR', '-')}R "
            f"t={s.get('t', '-')} ; WFE {wfe:.2f} ; fenetres+ {share:.0%} ; points a esperance>0 sur la periode : "
            f"{npos}/{len(combos)} |\n")
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cand", required=True)
    ap.add_argument("--sym", default=None)
    ap.add_argument("--cost-mult", type=float, default=1.0)
    ap.add_argument("--min-trades-is", type=int, default=None)
    ap.add_argument("--tag", default="")
    ap.add_argument("--no-journal", action="store_true")
    ap.add_argument("--spec", default=SPEC_PATH)
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    cand = spec["candidates"][a.cand]
    sym = a.sym or cand["sym"]
    start, end = spec["start"], spec["end"]
    min_is = a.min_trades_is or int(spec.get("min_trades_is", 60))
    t0 = time.time()
    d, cost = load_fx(sym, end, a.cost_mult, spec["spread_rule"])
    names, combos, shape, trades = run_grid(d, cost, cand, sym)
    t_start = data.ts(start)
    trades = [{k: (v[tr["t_in"] >= t_start] if isinstance(v, np.ndarray) else v) for k, v in tr.items()}
              for tr in trades]
    wins = wf.windows(t_start, data.ts(end), 24, 6, 6)
    det, r_oos, t_oos, wfe, share = wf.walk_forward(trades, shape, wins, min_is)
    tag = a.tag or f"{a.cand}_{sym}" + (f"_cx{a.cost_mult:g}" if a.cost_mult != 1.0 else "")
    out = os.path.join(ROOT, "reports", "wf2")
    os.makedirs(out, exist_ok=True)
    det["params"] = [json.dumps(combos[i]) for i in det["choix"]]
    det.to_csv(os.path.join(out, f"{tag}_detail.csv"), index=False)
    rows = []
    for i, tr in enumerate(trades):
        s = bt.stats(tr["r"], tr["t_out"])
        s.update(combos[i])
        s["stops_pct"] = round(float(np.mean(tr["code"] == 0)) * 100, 2) if len(tr["r"]) else 0.0
        rows.append(s)
    pd.DataFrame(rows).to_csv(os.path.join(out, f"{tag}_grid_full.csv"), index=False)
    pd.DataFrame({"t_out": t_oos, "r": r_oos}).to_csv(os.path.join(out, f"{tag}_oos_trades.csv"), index=False)
    s = bt.stats(r_oos, t_oos) if len(r_oos) else {"n": 0}
    if not a.no_journal:
        journal(tag, a.cand, cand, sym, combos, s, wfe, share, rows, len(wins), a, start, end)
    print(f"[{tag}] {len(wins)} fenetres | OOS n={s.get('n')} win={s.get('win')} pf={s.get('pf')} "
          f"expR={s.get('expR')} t={s.get('t')} ddR={s.get('ddR')} /an={s.get('per_year')} | WFE={wfe:.2f} "
          f"fenetres+={share:.0%} | {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
