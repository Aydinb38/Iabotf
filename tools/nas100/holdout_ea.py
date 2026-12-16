#!/usr/bin/env python3
"""Analyse secondaire n° 8 du test final : le robot lui-même, dans l'émulateur, sur les fenêtres du test.

Lit les fenêtres et les paramètres choisis dans le rapport de holdout.py, puis, fenêtre par fenêtre :
  1. équivalence : robot en lot fixe, sans glissement ni protections, comparé trade par trade au moteur de recherche ;
  2. compte : robot avec ses réglages de risque par défaut (0,5 % par trade, protections actives, décision anticipée),
     glissement du modèle de coût (0,25 point au marché, 0,50 point sur stop), capital enchaîné d'une fenêtre à l'autre.

usage: holdout_ea.py --emu-dir BUILD [--json reports/nas100/holdout.json] [--out reports/nas100/holdout_robot.json]
       (avec --json d'une répétition, rien de la période de réserve n'est lu)
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import pandas as pd
from nasdata import ROOT, HOLDOUT_START, holdout_opened

DATA = os.path.join(ROOT, "data", "m1", "USTEC_MT5.csv")                 # s'arrête avant la période de réserve
DATA_FULL = os.path.join(ROOT, "data", "m1", "USTEC_MT5_complet.csv")    # réserve comprise : test final seulement
HERE = os.path.dirname(os.path.abspath(__file__))


def emu(binary, frm, to, deposit, workdir, tag, extra=(), sets=(), data=DATA):
    base = os.path.join(workdir, tag)
    files = base + "_files"
    os.makedirs(files, exist_ok=True)
    cmd = [binary, "--data", data, "--symbol", "USTEC", "--leverage", "100", "--vmin", "0.1", "--vstep", "0.1",
           "--deposit", f"{deposit:.2f}", "--from", frm, "--to", to, "--trades", base + ".csv", "--log", base + ".log",
           "--files-dir", files] + list(extra)
    for kv in sets:
        cmd += ["--set", kv]
    p = subprocess.run(cmd, capture_output=True, text=True)
    out = p.stdout + p.stderr

    def num(pat, default=float("nan")):
        m = re.search(pat, out)
        return float(m.group(1)) if m else default
    m = re.search(r"exit reasons\s*:\s*(.*)", out)
    exits = {}
    for k, v in (re.findall(r"(\w+)(?:\(\w+\))?=(\d+)", m.group(1)) if m else []):
        exits[k] = exits.get(k, 0) + int(v)
    log = open(base + ".log", encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(base + ".log") else []
    return dict(rc=p.returncode, final=num(r"final balance\s*:\s*([-\d.]+)"), trades=int(num(r"trades\s*:\s*(\d+)", 0)),
                pf=num(r"profit factor\s*:\s*([-\d.]+)"), dd_pct=num(r"max equity drawdown\s*:\s*[-\d.]+ \(([\d.]+)%\)"),
                exits=exits, csv=base + ".csv", log=log, out=out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emu-dir", required=True)
    ap.add_argument("--json", default=os.path.join(ROOT, "reports", "nas100", "holdout.json"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--depot", type=float, default=10000.0)
    a = ap.parse_args()
    rep = json.load(open(a.json, encoding="utf-8"))
    wins = rep["principal"]["fenetres"]
    real = rep["mode"] == "test final"
    last = pd.Timestamp(rep["periode"][1]) + pd.Timedelta(days=1)
    if not real and last > HOLDOUT_START:
        raise SystemExit("refus : ce rapport n'est pas celui du test final et dépasse la période autorisée")
    if real and not holdout_opened():
        raise SystemExit("refus : la période de réserve n'a pas été ouverte par tools/nas100/holdout.py")
    data = DATA_FULL if real else DATA
    binary = os.path.join(a.emu_dir, "emu")
    work = tempfile.mkdtemp(prefix="iabn_hold_")
    res, capital = [], a.depot
    for i, w in enumerate(wins):
        f0 = pd.Timestamp(w["oos"])
        f1 = pd.Timestamp(wins[i + 1]["oos"]) if i + 1 < len(wins) else last
        frm, to = str(f0.date()), str(f1.date())
        par = [f"InpBandK={w['k']}", f"InpNoiseDays={int(w['nlook'])}", f"InpStopMult={w['sl']}", f"InpTargetMult={w['tp']}",
               f"InpMaxTradesPerDay={int(w['max_tr'])}"]
        print(f"== Fenêtre {frm} -> {to} : k={w['k']} stop={w['sl']} mémoire={int(w['nlook'])} objectif={w['tp']} trades/jour={int(w['max_tr'])} ==")
        # 1. équivalence avec le moteur (mêmes conventions que compare_emu.py)
        e = emu(binary, frm, to, 1000000, work, f"eq{i}", ["--quiet"],
                par + ["InpRiskMode=2", "InpFixedLot=1", "InpMaxDailyLossPct=0", "InpMaxDrawdownPct=0", "InpMaxSpreadPctStop=0",
                       "InpAnticipationSec=0", "InpExecJournal=false"], data=data)
        cmd = [sys.executable, os.path.join(HERE, "compare_emu.py"), e["csv"], "--k", str(w["k"]), "--sl", str(w["sl"]),
               "--nlook", str(int(w["nlook"])), "--tp", str(w["tp"]), "--max-tr", str(int(w["max_tr"])), "--start", frm, "--end", to]
        if real:
            cmd.append("--unlock-holdout")
        c = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
        txt = c.stdout + c.stderr
        m = re.search(r"appariés[^:]*: (\d+) \| émulateur seul : (\d+) \| moteur seul : (\d+)", txt)
        m2 = re.search(r"prix d'entrée : écart max ([\d.]+) pt, > 0,02 pt : (\d+) \| prix de sortie : écart max ([\d.]+) pt, > 0,02 pt : (\d+) \| minute de sortie différente : (\d+)", txt)
        eq = dict(robot=e["trades"], apparies=int(m.group(1)) if m else None, robot_seul=int(m.group(2)) if m else None,
                  moteur_seul=int(m.group(3)) if m else None,
                  prix_entree_differents=int(m2.group(2)) if m2 else None, prix_sortie_differents=int(m2.group(4)) if m2 else None,
                  minute_sortie_differente=int(m2.group(5)) if m2 else None)
        print("  équivalence robot / moteur :", eq)
        if not m:
            print(txt[-1500:])
        # 2. compte avec les réglages par défaut et le glissement du modèle de coût
        r = emu(binary, frm, to, capital, work, f"cpt{i}", ["--slip-market", "25", "--slip-stop", "50"], par, data=data)
        ex = next((x.split("exécution mesurée - ", 1)[1] for x in reversed(r["log"]) if "exécution mesurée - " in x), "")
        halts = sum(1 for x in r["log"] if ("DRAWDOWN MAXIMAL ATTEINT" in x or "perte journalière maximale atteinte" in x) and "ALERT:" not in x)
        cp = dict(capital_debut=capital, capital_fin=r["final"], rendement_pct=100 * (r["final"] / capital - 1), trades=r["trades"],
                  facteur_profit=r["pf"], repli_max_pct=r["dd_pct"], sorties=r["exits"], arrets_protection=halts, execution=ex)
        print(f"  compte : {capital:.2f} -> {r['final']:.2f} ({cp['rendement_pct']:+.2f} %), {r['trades']} trades, FP {r['pf']:.2f}, "
              f"repli max {r['dd_pct']:.2f} %, sorties {r['exits']}, arrêts de protection : {halts}")
        print(f"  {ex}")
        capital = r["final"]
        res.append(dict(fenetre=[frm, to], parametres=dict(k=w["k"], stop=w["sl"], memoire=int(w["nlook"]), objectif=w["tp"],
                                                           trades_par_jour=int(w["max_tr"])), equivalence=eq, compte=cp))
    tot = dict(capital_debut=a.depot, capital_fin=capital, rendement_pct=100 * (capital / a.depot - 1),
               trades=sum(x["compte"]["trades"] for x in res),
               trades_identiques_au_moteur=all(x["equivalence"]["apparies"] == x["equivalence"]["robot"] and not x["equivalence"]["robot_seul"]
                                               and not x["equivalence"]["moteur_seul"] for x in res))
    print(f"\nTOTAL : {a.depot:.2f} -> {capital:.2f} ({tot['rendement_pct']:+.2f} %), {tot['trades']} trades ; "
          f"robot identique au moteur sur toutes les fenêtres : {tot['trades_identiques_au_moteur']}")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(dict(mode=rep["mode"], fenetres=res, total=tot), f, ensure_ascii=False, indent=1)
        print("écrit :", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
