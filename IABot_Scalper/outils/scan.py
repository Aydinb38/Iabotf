#!/usr/bin/env python3
"""scan.py - analyse de "scalpabilite" de tout l'univers de symboles (phase 1, partie quantitative).

Mesures sur barres M1 reelles (MT5 FundedNext-Server-3, 2024-01 -> 2026-12 ; Binance pour la crypto) :
- volatilite par heure UTC (true range moyen des barres M5), heures actives (>= 60 % du maximum) ;
- cout aller-retour (spread typique + commission + slippage) / volatilite M5, M15, H1 des heures actives ;
- structure de court terme : ratio de variance VR(q) (q = 5, 15, 60 min), autocorrelation des rendements M5/M15 ;
- sondes simples (non optimisees) : gain moyen par trade, en multiple du cout, d'une regle "suivre" ou
  "contrer" le dernier rendement M15 (dans les heures actives) ;
- faisabilite de la marge avec le levier UE.
Ces mesures sont DESCRIPTIVES : aucune n'est optimisee ; elles servent a choisir ou chercher un avantage.
Holdout : par defaut le scan s'arrete au debut du holdout (2025-12-01, garde de data.py) ; c'est le mode de toute
nouvelle decision.  Les mesures publiees (research/scan_symboles*.csv) ont ete faites en phase 1, avant la
definition du holdout, sur toutes les barres disponibles : --avec-holdout les reproduit (lecture du holdout
autorisee explicitement ; jamais pour une decision).

Usage : python3 scan.py [--recent-months 6] [--out ../research/scan_symboles.csv] [--avec-holdout]
"""
import argparse
import json
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import bt  # noqa: E402
import data  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
COSTS_FILE = os.path.join(HERE, "couts_fusion.json")

# univers : (nom affiche, source, symbole source, classe, levier UE)
UNIVERS = [
    ("XAUUSD", "FundedNext-Server-3", "XAUUSD", "metal", 20),
    ("XAGUSD", "FundedNext-Server-3", "XAGUSD", "metal", 10),
    ("XPTUSD", "FundedNext-Server-3", "XPTUSD", "metal", 10),
    ("NAS100", "FundedNext-Server-3", "NDX100", "indice", 20),
    ("US500", "FundedNext-Server-3", "SPX500", "indice", 20),
    ("US30", "FundedNext-Server-3", "US30", "indice", 20),
    ("US2000", "FundedNext-Server-3", "US2000", "indice", 20),
    ("GER40", "FundedNext-Server-3", "GER30", "indice", 20),
    ("UK100", "FundedNext-Server-3", "UK100", "indice", 20),
    ("FRA40", "FundedNext-Server-3", "FRA40", "indice", 20),
    ("EUSTX50", "FundedNext-Server-3", "EUSTX50", "indice", 20),
    ("JPN225", "FundedNext-Server-3", "JP225", "indice", 20),
    ("AUS200", "FundedNext-Server-3", "AUS200", "indice", 20),
    ("HK50", "FundedNext-Server-3", "HK50", "indice", 10),
    ("EURUSD", "FundedNext-Server-3", "EURUSD", "forex", 30),
    ("GBPUSD", "FundedNext-Server-3", "GBPUSD", "forex", 30),
    ("USDJPY", "FundedNext-Server-3", "USDJPY", "forex", 30),
    ("AUDUSD", "FundedNext-Server-3", "AUDUSD", "forex", 20),
    ("USDCAD", "FundedNext-Server-3", "USDCAD", "forex", 30),
    ("USDCHF", "FundedNext-Server-3", "USDCHF", "forex", 30),
    ("NZDUSD", "FundedNext-Server-3", "NZDUSD", "forex", 20),
    ("EURGBP", "FundedNext-Server-3", "EURGBP", "forex", 30),
    ("EURJPY", "FundedNext-Server-3", "EURJPY", "forex", 30),
    ("GBPJPY", "FundedNext-Server-3", "GBPJPY", "forex", 20),
    ("EURCHF", "FundedNext-Server-3", "EURCHF", "forex", 30),
    ("AUDJPY", "FundedNext-Server-3", "AUDJPY", "forex", 20),
    ("BTCUSD", "binance", "BTCUSDT", "crypto", 2),
    ("ETHUSD", "binance", "ETHUSDT", "crypto", 2),
    # petrole : aucune donnee M1 recente disponible ("WTI" de MetaQuotes-Demo = action W&T Offshore, NYSE)
]


def load(src, sym, avec_holdout=False):
    # par defaut : barres anterieures au holdout seulement (garde de data.py).  avec_holdout : toutes les barres, pour
    # reproduire le scan descriptif publie de la phase 1 (fait avant la definition du holdout, sans le signal d'aucune
    # strategie) ; autorisation explicite (end=None, allow_holdout=True), jamais pour une decision
    end, allow = (None, True) if avec_holdout else (data.HOLDOUT_START, False)
    if src == "binance":
        return data.load_binance(sym, end=end, allow_holdout=allow)
    return data.load_bnq(src, sym, end=end, allow_holdout=allow)


def weekday_mask(t, crypto):
    if crypto:
        return np.ones(len(t), bool)
    wd = pd.to_datetime(t, unit="s").weekday.values
    return wd < 5


def variance_ratio(r, q, block):
    """VR(q) de Lo-MacKinlay sur des rendements M1 r, calcule a l'interieur de blocs (jours) pour eviter
    les sauts de nuit.  block : identifiant de bloc de chaque rendement."""
    r = np.asarray(r, float)
    ok = np.isfinite(r)
    r = r[ok]
    block = block[ok]
    if len(r) < 10 * q:
        return np.nan
    var1 = np.var(r)
    # sommes glissantes de q rendements dans le meme bloc
    cs = np.cumsum(np.r_[0.0, r])
    s = cs[q:] - cs[:-q]
    same = block[q - 1:] == block[: len(block) - q + 1]
    s = s[same]
    if len(s) < 50 or var1 <= 0:
        return np.nan
    return float(np.var(s) / (q * var1))


def analyse(name, src, sym, klass, lev, costs, recent_months, avec_holdout=False):
    d = load(src, sym, avec_holdout)
    crypto = klass == "crypto"
    t = d["t"]
    t_end = int(t[-1])
    recent0 = t_end - int(recent_months * 30.44 * 86400)
    mask_wd = weekday_mask(t, crypto)
    # M5 et M15, M60 (frontieres UTC)
    out = {"symbole": name, "source": f"{src}:{sym}", "classe": klass, "levier_UE": lev,
           "debut": str(pd.to_datetime(t[0], unit="s").date()), "fin": str(pd.to_datetime(t_end, unit="s").date()),
           "barres_m1": int(len(t))}
    res = {}
    for tf, sec in (("m5", 300), ("m15", 900), ("h1", 3600)):
        b = bt.resample(d, sec)
        tr = b["h"] - b["l"]
        hr = (b["t"] % 86400) // 3600
        wd_ok = weekday_mask(b["t"], crypto)
        res[tf] = (b, tr, hr, wd_ok)
    b5, tr5, hr5, wd5 = res["m5"]
    rec5 = b5["t"] >= recent0
    by_hour = np.array([np.nanmean(tr5[(hr5 == h) & wd5 & rec5]) if np.any((hr5 == h) & wd5 & rec5) else np.nan
                        for h in range(24)])
    mx = np.nanmax(by_hour)
    active = np.where(by_hour >= 0.6 * mx)[0]
    out["heures_actives_utc"] = f"{int(active.min())}-{int(active.max()) + 1}h ({len(active)} h)" if len(active) else "-"
    price = float(np.median(d["c"][t >= recent0]))
    out["prix_median_recent"] = round(price, 5)
    for tf in ("m5", "m15", "h1"):
        b, tr, hr, wd_ok = res[tf]
        rec = b["t"] >= recent0
        sel = wd_ok & rec & np.isin(hr, active)
        out[f"tr_{tf}_actif"] = float(np.nanmean(tr[sel])) if np.any(sel) else np.nan
    out["tr_m5_actif_pct"] = round(100 * out["tr_m5_actif"] / price, 4)
    c = costs.get(name)
    if c:
        cost = c["spread"] + c["commission_rt_prix"] + c.get("slippage", 0.0)
        out["cout_rt_prix"] = round(cost, 6)
        out["cout_source"] = c.get("source", "")
        for tf in ("m5", "m15", "h1"):
            out[f"cout/tr_{tf}"] = round(cost / out[f"tr_{tf}_actif"], 4)
    else:
        cost = np.nan
        out["cout_rt_prix"] = np.nan
    # structure de court terme (heures actives, jours ouvres, periode complete)
    lr = np.diff(np.log(d["c"]))
    tt = t[1:]
    hr1 = (tt % 86400) // 3600
    dt_ok = (t[1:] - t[:-1]) == 60
    sel1 = dt_ok & weekday_mask(tt, crypto) & np.isin(hr1, active)
    day = tt // 86400
    for q in (5, 15, 60):
        out[f"VR{q}"] = round(variance_ratio(np.where(sel1, lr, np.nan), q, day), 4)
    for tf in ("m5", "m15"):
        b, tr, hr, wd_ok = res[tf]
        r = np.diff(np.log(b["c"]))
        sel = (wd_ok[1:] & np.isin(hr[1:], active))
        consec = (b["t"][1:] - b["t"][:-1]) == (300 if tf == "m5" else 900)
        x = r[:-1]
        y = r[1:]
        ok = sel[:-1] & sel[1:] & consec[:-1] & consec[1:]
        if ok.sum() > 100:
            out[f"acf1_{tf}"] = round(float(np.corrcoef(x[ok], y[ok])[0, 1]), 4)
        if tf == "m15" and ok.sum() > 100 and np.isfinite(cost):
            # gain moyen d'un trade "suivre le dernier M15" (en prix, sans cout), rapporte au cout
            pc = b["c"]
            move = (pc[2:] - pc[1:-1])[ok]
            follow = np.sign(x[ok]) * move
            out["sonde_suivre_M15/cout"] = round(float(np.mean(follow)) / cost, 4)
            out["sonde_contrer_M15/cout"] = round(float(-np.mean(follow)) / cost, 4)
            out["mouvement_abs_M15/cout"] = round(float(np.mean(np.abs(move))) / cost, 3)
    # faisabilite de marge : SL minimal (en multiples de TR M15 actif) pour r=0.5 %, marge <= 50 %
    sl_min = price * 0.005 / (0.5 * lev)
    out["SL_min_marge_UE"] = round(sl_min, 5)
    out["SL_min/tr_m15"] = round(sl_min / out["tr_m15_actif"], 3)
    out["profil_horaire_tr_m5"] = json.dumps([None if not np.isfinite(v) else round(float(v), 6) for v in by_hour])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recent-months", type=float, default=6)
    ap.add_argument("--out", default=os.path.join(HERE, "..", "research", "scan_symboles.csv"))
    ap.add_argument("--only", default="")
    ap.add_argument("--avec-holdout", action="store_true",
                    help="lit aussi le holdout (>= 2025-12-01) pour reproduire le scan publie de la phase 1 ; "
                         "jamais pour une decision")
    a = ap.parse_args()
    costs = json.load(open(COSTS_FILE)) if os.path.exists(COSTS_FILE) else {}
    rows = []
    for name, src, sym, klass, lev in UNIVERS:
        if a.only and name not in a.only.split(","):
            continue
        try:
            rows.append(analyse(name, src, sym, klass, lev, costs, a.recent_months, a.avec_holdout))
            r = rows[-1]
            print(f"{name:8s} {r['debut']}->{r['fin']}  TR M5 actif {r['tr_m5_actif']:.5g} ({r['tr_m5_actif_pct']}%)"
                  f"  cout/TR M5 {r.get('cout/tr_m5', float('nan'))}  VR15 {r.get('VR15')}  acf1 M5 {r.get('acf1_m5')}",
                  flush=True)
        except Exception as e:
            print(f"{name}: ERREUR {type(e).__name__}: {e}", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(a.out, index=False)
    print("ecrit :", os.path.abspath(a.out))


if __name__ == "__main__":
    main()
