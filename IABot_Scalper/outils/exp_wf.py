#!/usr/bin/env python3
"""exp_wf.py - walk-forward des candidats pre-enregistres (docs/PREREG.md) sur la periode de developpement.

Usage : python3 exp_wf.py --sym NAS100_OANDA --cand C1 [--start 2006-07-01] [--end 2025-12-01]
                          [--cost-mult 1.0] [--min-trades-is 60] [--tag nom]
Sorties : reports/wf/<tag>_detail.csv (fenetres), <tag>_oos_trades.csv, <tag>_grid_full.csv (chaque point de grille
sur toute la periode, pour le voisinage) et une ligne de resume imprimee.
Le holdout (>= 2025-12-01) n'est jamais utilise par ce script (refus au-dela de --end) : les fichiers OANDA du
holdout ne sont pas lus ; les barres bnq-ii sont chargees en memoire puis coupees a --end avant tout calcul.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import bt  # noqa: E402
import data  # noqa: E402
import feat  # noqa: E402
import strat_session as ss  # noqa: E402
import wf  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
HOLDOUT_START = "2025-12-01"
COSTS = json.load(open(os.path.join(HERE, "couts_fusion.json")))

# symbole d'analyse -> (chargeur, cle de couts, profil de spread, seance (zone, ouverture, fermeture en minutes))
SYMS = {
    "NAS100_OANDA": ("oanda:NAS100USD_US-Nas-100", "NAS100", "ustech", ("ny", 570, 960)),
    "NAS100_FN": ("bnq:FundedNext-Server-3:NDX100", "NAS100", "ustech", ("ny", 570, 960)),
    "US500_FN": ("bnq:FundedNext-Server-3:SPX500", "US500", "ustech", ("ny", 570, 960)),
    "US30_FN": ("bnq:FundedNext-Server-3:US30", "US30", "ustech", ("ny", 570, 960)),
    "GER40_FN": ("bnq:FundedNext-Server-3:GER30", "GER40", None, ("frankfurt", 540, 1050)),
    "XAUUSD_OANDA": ("oanda:XAUUSD_Gold", "XAUUSD", "xauusd", ("ny", 500, 990)),
    "XAUUSD_FN": ("bnq:FundedNext-Server-3:XAUUSD", "XAUUSD", "xauusd", ("ny", 500, 990)),
}


def spread_array(t, key, profile, mult=1.0):
    base = COSTS[key]["spread"] * mult
    sp = np.full(len(t), base)
    if profile:
        p = os.path.join(HERE, "profils", f"{profile}.json")
        if os.path.exists(p):
            prof = json.load(open(p))
            m = np.array([np.nan if x is None else x for x in prof["mult_q75"]], float)
            # minutes sans ticks : multiplicateur prudent = maximum observe dans l'heure, sinon 3
            for i in range(1440):
                if not np.isfinite(m[i]):
                    blk = m[(i // 60) * 60:(i // 60) * 60 + 60]
                    m[i] = np.nanmax(blk) if np.any(np.isfinite(blk)) else 3.0
            mins, _ = feat.local_minutes(t, "ny")
            sp = base * np.maximum(m[mins], 0.5)
        else:
            print(f"  ATTENTION : profil de spread {profile} absent -> spread constant", flush=True)
    return sp


def load(sym, end, cost_mult=1.0):
    src, key, profile, sess = SYMS[sym]
    kind, _, rest = src.partition(":")
    t_end = data.ts(end)
    if t_end > data.ts(HOLDOUT_START):
        raise SystemExit("refus : la periode demandee touche le holdout")
    if kind == "oanda":
        d = data.load_oanda(rest, end=end)    # fichiers du holdout jamais lus
        mid = True
    else:
        server, symbol = rest.split(":")
        d = data.load_bnq(server, symbol)     # charge en memoire puis coupe a 'end' avant tout calcul
        mid = False
    keep = d["t"] < t_end
    d = {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == len(keep) else v) for k, v in d.items()}
    sp = spread_array(d["t"], key, profile, cost_mult)
    if mid:
        for k in ("o", "h", "l", "c"):
            d[k] = d[k] - sp / 2.0
    d["sp"] = sp
    c = COSTS[key]
    cost = {"comm": c["commission_rt_prix"] * cost_mult, "slip": c["slippage_par_cote"] * cost_mult,
            "slip_stop": c["slippage_par_cote"] * cost_mult}
    return d, cost, sess


# ------------------------------------------------------------------------------------------------------------
# candidats
# ------------------------------------------------------------------------------------------------------------
GRIDS = {
    "C1": {"vm": [0.7, 1.0, 1.3, 1.6, 2.0], "lookback": [7, 14, 21, 30], "step": [15, 30, 60]},
    "C2": {"decide": [330, 360, 375], "k": [0.0, 0.25, 0.5, 1.0]},
    "C3": {"z": [0.75, 1.0, 1.5, 2.0], "m": [0.5, 1.0, 1.5], "step": [15, 30]},
    "C4": {"orm": [5, 15, 30], "tp": [2.0, 5.0, 0.0], "limit": [90, 210]},   # limite 11:00 / 13:00 New York
}
GRIDS["C5"] = GRIDS["C1"]


def session_len(sess):
    return sess[2] - sess[1]


def gen_c1(d, S, cost, sess, grid_points):
    L = session_len(sess)
    open_off = sess[1] % 60
    sig_cache = {}
    out = []
    for p in grid_points:
        lb_ = p["lookback"]
        if lb_ not in sig_cache:
            sig_cache[lb_] = feat.noise_sigma(S, d["c"], lookback=lb_, length=L)
        sig = sig_cache[lb_]
        prev = feat.prev_session_close(S, d["c"]) if "prev" not in sig_cache else sig_cache["prev"]
        sig_cache["prev"] = prev
        op = S["sopen"]
        top = np.where(np.isnan(prev), op, np.maximum(op, prev))
        bot = np.where(np.isnan(prev), op, np.minimum(op, prev))
        ub = top * (1.0 + p["vm"] * sig)
        lb = bot * (1.0 - p["vm"] * sig)
        tr = ss.run_noise(d, S, cost, step=p["step"], first_min=30, exit_before_close=1, length=L,
                          open_off_min=open_off, exit_mode=0, bounds=(ub, lb), vwap_confirm=True)
        out.append(tr)
    return out


def _session_last_index(S):
    sess = S["sess"]
    idx = np.flatnonzero(sess >= 0)
    ends = idx[np.r_[np.diff(sess[idx]) != 0, True]]
    starts = idx[np.r_[True, np.diff(sess[idx]) != 0]]
    return starts, ends


def gen_c2(d, S, cost, sess, grid_points):
    L = session_len(sess)
    prev = feat.prev_session_close(S, d["c"])
    exit_idx = ss.session_exit_index(S, L - 1)          # ouverture de la barre de fermeture (16:00)
    out = []
    for p in grid_points:
        D = p["decide"] - 1                              # barre dont la cloture tombe a l'heure D
        idx = np.flatnonzero((S["sess"] >= 0) & (S["k"] == D))
        r = d["c"][idx] / prev[idx] - 1.0
        ex = exit_idx[idx]
        # mouvement D -> fermeture des seances precedentes (stop dur) et seuil
        move = np.abs(d["o"][ex] / d["c"][idx] - 1.0)
        sig_i, sig_d, sig_x, sl = [], [], [], []
        for j in range(len(idx)):
            if j < 60 or not np.isfinite(r[j]) or r[j] == 0:
                continue
            past = r[j - 60:j]
            past = past[np.isfinite(past)]
            if p["k"] > 0 and abs(r[j]) < p["k"] * np.std(past):
                continue
            mv = move[j - 20:j]
            mv = mv[np.isfinite(mv)]
            if len(mv) < 10:
                continue
            dist = 2.0 * float(np.mean(mv)) * d["c"][idx[j]]
            dirn = 1 if r[j] > 0 else -1
            sig_i.append(idx[j])
            sig_d.append(dirn)
            sig_x.append(ex[j])
            sl.append(d["c"][idx[j]] - dirn * dist)
        tr = ss.run_levels(d, np.array(sig_i, np.int64), np.array(sig_d, np.int64), np.array(sig_x, np.int64),
                           np.array(sl), cost=cost, min_dist=0.0002 * float(np.nanmedian(d["c"])), tp_min_bars=5)
        out.append(tr)
    return out


def gen_c3(d, S, cost, sess, grid_points):
    L = session_len(sess)
    open_off = sess[1] % 60
    sig = feat.noise_sigma(S, d["c"], lookback=14, length=L)
    exit_idx = ss.session_exit_index(S, L - 2)          # ouverture de la derniere barre (15:59)
    out = []
    for p in grid_points:
        k = S["k"]
        dec = (S["sess"] >= 0) & (k + 1 >= 60) & (k + 1 <= L - 60) & (((k + 1 + open_off) % p["step"]) == 0)
        idx = np.flatnonzero(dec & np.isfinite(sig))
        dev = d["c"][idx] - S["vwap"][idx]
        thr = p["z"] * sig[idx] * S["sopen"][idx]
        go = np.abs(dev) > thr
        idx, dev = idx[go], dev[go]
        sig_d = np.where(dev > 0, -1, 1)
        sl = d["c"][idx] - sig_d * p["m"] * np.abs(dev)
        tp = S["vwap"][idx]
        tr = ss.run_levels(d, idx, sig_d, exit_idx[idx], sl, tp_level=tp, cost=cost,
                           min_dist=0.0005 * float(np.nanmedian(d["c"])), tp_min_bars=5)
        out.append(tr)
    return out


def gen_c4(d, S, cost, sess, grid_points):
    L = session_len(sess)
    exit_idx = ss.session_exit_index(S, L - 2)
    starts, ends = _session_last_index(S)
    out = []
    for p in grid_points:
        orh, orl = feat.opening_range(S, p["orm"])
        sig_i, sig_d, sl, tpr = [], [], [], []
        for a, b in zip(starts, ends):
            ii = np.arange(a, b + 1)
            kk = S["k"][ii]
            win = ii[(kk >= p["orm"]) & (kk < p["limit"])]      # heure limite absolue (minutes depuis l'ouverture)
            if len(win) == 0:
                continue
            hi, lo = orh[win[0]], orl[win[0]]
            if not (np.isfinite(hi) and np.isfinite(lo)) or hi <= lo:
                continue
            up = win[d["c"][win] > hi]
            dn = win[d["c"][win] < lo]
            first_up = up[0] if len(up) else None
            first_dn = dn[0] if len(dn) else None
            if first_up is None and first_dn is None:
                continue
            if first_dn is None or (first_up is not None and first_up < first_dn):
                sig_i.append(first_up); sig_d.append(1); sl.append(lo)
            else:
                sig_i.append(first_dn); sig_d.append(-1); sl.append(hi)
            tpr.append(p["tp"])
        sig_i = np.array(sig_i, np.int64)
        tr = ss.run_levels(d, sig_i, np.array(sig_d, np.int64), exit_idx[sig_i], np.array(sl),
                           tp_r=np.array(tpr), cost=cost, min_dist=0.0003 * float(np.nanmedian(d["c"])),
                           tp_min_bars=5)
        out.append(tr)
    return out


GEN = {"C1": gen_c1, "C2": gen_c2, "C3": gen_c3, "C4": gen_c4, "C5": gen_c1}


def summarize(r, t):
    s = bt.stats(r, t)
    return s


FAMILY = {"C1": "zone de bruit + VWAP (momentum intraday)", "C2": "momentum de fin de seance",
          "C3": "retour au VWAP", "C4": "cassure du range d'ouverture", "C5": "zone de bruit + VWAP (or)"}


def journal(a, tag, combos, s, wfe, share, rows, nwin):
    """Ajoute une ligne au journal des essais (chaque point de grille est detaille dans <tag>_grid_full.csv)."""
    path = os.path.join(ROOT, "docs", "JOURNAL_ESSAIS.md")
    grid = GRIDS[a.cand]
    gtxt = "; ".join(f"{k}={'/'.join(str(x) for x in v)}" for k, v in grid.items())
    npos = sum(1 for r in rows if r.get("n", 0) > 0 and r.get("expR", -1) > 0)
    line = (f"| {time.strftime('%Y-%m-%d')} | {tag} | {FAMILY.get(a.cand, a.cand)} | {a.sym} | grille {len(combos)} pts : "
            f"{gtxt} ; couts x{a.cost_mult:g} | WF {a.start} -> {a.end} ({nwin} fen. OOS) | {s.get('n', 0)} | "
            f"{s.get('pf', '-')} | {s.get('sr', '-')} | {len(combos)} pts (zones : a estimer) | "
            f"OOS concatene : esp {s.get('expR', '-')}R t={s.get('t', '-')} ; WFE {wfe:.2f} ; fenetres+ {share:.0%} ; "
            f"points a esperance>0 sur la periode : {npos}/{len(combos)} |\n")
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sym", required=True)
    ap.add_argument("--cand", required=True)
    ap.add_argument("--start", default="2006-07-01")
    ap.add_argument("--end", default=HOLDOUT_START)
    ap.add_argument("--cost-mult", type=float, default=1.0)
    ap.add_argument("--min-trades-is", type=int, default=60)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    t0 = time.time()
    d, cost, sess = load(a.sym, a.end, a.cost_mult)
    S = feat.session(d, *sess)
    S, n_drop = feat.drop_short_sessions(S, session_len(sess))
    print(f"  {n_drop} seances courtes (feries, demi-seances, trous) exclues", flush=True)
    names, combos, shape = wf.make_grid(GRIDS[a.cand])
    trades = GEN[a.cand](d, S, cost, sess, combos)
    t_start = data.ts(a.start)
    trades = [{k: (v[tr["t_in"] >= t_start] if isinstance(v, np.ndarray) else v) for k, v in tr.items()} for tr in trades]
    wins = wf.windows(t_start, data.ts(a.end), 24, 6, 6)
    det, r_oos, t_oos, wfe, share = wf.walk_forward(trades, shape, wins, a.min_trades_is)
    tag = a.tag or f"{a.cand}_{a.sym}" + (f"_cx{a.cost_mult:g}" if a.cost_mult != 1.0 else "")
    out = os.path.join(ROOT, "reports", "wf")
    os.makedirs(out, exist_ok=True)
    det["params"] = [json.dumps(combos[i]) for i in det["choix"]]
    det.to_csv(os.path.join(out, f"{tag}_detail.csv"), index=False)
    rows = []
    for i, tr in enumerate(trades):
        s = bt.stats(tr["r"], tr["t_out"])
        s.update(combos[i])
        s["lt5min"] = round(float(np.mean((tr["t_out"] - tr["t_in"]) < 300)) * 100, 1) if len(tr["r"]) else 0.0
        rows.append(s)
    pd.DataFrame(rows).to_csv(os.path.join(out, f"{tag}_grid_full.csv"), index=False)
    pd.DataFrame({"t_out": t_oos, "r": r_oos}).to_csv(os.path.join(out, f"{tag}_oos_trades.csv"), index=False)
    s = bt.stats(r_oos, t_oos) if len(r_oos) else {"n": 0}
    journal(a, tag, combos, s, wfe, share, rows, len(wins))
    print(f"[{tag}] {len(wins)} fenetres | OOS n={s.get('n')} win={s.get('win')} pf={s.get('pf')} expR={s.get('expR')} "
          f"t={s.get('t')} ddR={s.get('ddR')} /an={s.get('per_year')} | WFE={wfe:.2f} fenetres+={share:.0%} "
          f"| {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
