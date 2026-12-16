#!/usr/bin/env python3
"""Équivalence du robot et du moteur sur la période de décision (2019-01 -> 2025-06), avec ses résultats en fichier.

Deux passages de l'Expert Advisor dans l'émulateur du dépôt, avec les réglages de signal par défaut (1,2 ; 0,5 ; 60 ;
1,0 ; 2), sur les données qui s'arrêtent avant la période de réserve :
  1. équivalence : mêmes conventions que tools/nas100/holdout_ea.py (lot fixe, sans glissement, sans décision
     anticipée, sans filtre d'écart ni coupe-circuits), comparé trade par trade au moteur par compare_emu.py ;
  2. réglages par défaut : tous les réglages par défaut du robot, sans glissement ajouté. L'émulateur n'exerce pas la
     décision anticipée de 5 s (il rejoue au plus quatre ticks par bougie M1, à 0, 15, 30 et 45 s : aucun ne tombe dans
     les 5 secondes qui précèdent un contrôle ou la sortie horaire de 15:55) : ce passage ne mesure donc pas son effet.
Les trades du passage 1 absents du passage 2 (et l'inverse) sont listés, avec les refus « Écart trop large » du
journal ; somme_R : somme des résultats en multiples du risque (colonne R de l'émulateur).

usage: equivalence_emu.py --emu-dir BUILD [--out reports/nas100/equivalence_emu_2019_2025.json] [--keep-work]
(le dossier de travail temporaire est effacé à la fin, sauf avec --keep-work)
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import pandas as pd
from holdout_ea import emu, DATA, HERE

SIGNAL = dict(k=1.2, sl=0.5, nlook=60, tp=1.0, max_tr=2)
CONVENTIONS = ["InpRiskMode=2", "InpFixedLot=1", "InpMaxDailyLossPct=0", "InpMaxDrawdownPct=0", "InpMaxSpreadPctStop=0",
               "InpAnticipationSec=0", "InpExecJournal=false"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emu-dir", required=True)
    ap.add_argument("--from", dest="frm", default="2019-01-01")
    ap.add_argument("--to", default="2025-07-01")
    ap.add_argument("--out", default=None)
    ap.add_argument("--keep-work", action="store_true")
    a = ap.parse_args()
    work = tempfile.mkdtemp(prefix="iabn_eq_")
    try:
        return run(a, work)
    finally:
        if a.keep_work:
            print("dossier de travail conservé :", work)
        else:
            shutil.rmtree(work, ignore_errors=True)


def run(a, work):
    binary = os.path.join(a.emu_dir, "emu")
    par = [f"InpBandK={SIGNAL['k']}", f"InpNoiseDays={SIGNAL['nlook']}", f"InpStopMult={SIGNAL['sl']}",
           f"InpTargetMult={SIGNAL['tp']}", f"InpMaxTradesPerDay={SIGNAL['max_tr']}"]

    e = emu(binary, a.frm, a.to, 1000000, work, "equivalence", ["--quiet"], par + CONVENTIONS)
    cmd = [sys.executable, os.path.join(HERE, "compare_emu.py"), e["csv"], "--k", str(SIGNAL["k"]), "--sl", str(SIGNAL["sl"]),
           "--nlook", str(SIGNAL["nlook"]), "--tp", str(SIGNAL["tp"]), "--max-tr", str(SIGNAL["max_tr"]),
           "--start", a.frm, "--end", a.to]
    c = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
    txt = c.stdout + c.stderr
    m = re.search(r"appariés[^:]*: (\d+) \| émulateur seul : (\d+) \| moteur seul : (\d+)", txt)
    m2 = re.search(r"prix d'entrée : écart max ([\d.]+) pt, > 0,02 pt : (\d+) \| prix de sortie : écart max ([\d.]+) pt, "
                   r"> 0,02 pt : (\d+) \| minute de sortie différente : (\d+)", txt)
    eq = dict(robot=e["trades"], apparies=int(m.group(1)) if m else None, robot_seul=int(m.group(2)) if m else None,
              moteur_seul=int(m.group(3)) if m else None,
              ecart_max_prix_entree_pt=float(m2.group(1)) if m2 else None,
              prix_entree_differents=int(m2.group(2)) if m2 else None,
              ecart_max_prix_sortie_pt=float(m2.group(3)) if m2 else None,
              prix_sortie_differents=int(m2.group(4)) if m2 else None,
              minute_sortie_differente=int(m2.group(5)) if m2 else None)
    print("1. équivalence robot / moteur :", eq)
    if not m:
        print(txt[-2000:])

    d = emu(binary, a.frm, a.to, 10000, work, "defauts", [], par)
    refus = [x for x in d["log"] if "Écart trop large" in x]
    t1 = pd.read_csv(e["csv"])
    t2 = pd.read_csv(d["csv"])
    col = next(c for c in t1.columns if "open" in c.lower() and "time" in c.lower())
    absents = sorted(set(t1[col]) - set(t2[col]))
    en_plus = sorted(set(t2[col]) - set(t1[col]))
    minutes_refus = set(x[:19] for x in refus)
    df = dict(trades=d["trades"], absents_par_rapport_au_passage_1=len(absents),
              absents_refuses_pour_ecart_a_la_meme_minute=sum(t in minutes_refus for t in absents),
              en_plus=len(en_plus), entrees_absentes=absents, entrees_en_plus=en_plus,
              lignes_ecart_trop_large_au_journal=len(refus), jours_avec_refus=len(set(x[:10] for x in refus)),
              exemple_refus=refus[:3])
    eq["somme_R"] = round(float(t1["R"].sum()), 2)
    df["somme_R"] = round(float(t2["R"].sum()), 2)
    print("2. réglages par défaut :", {k: v for k, v in df.items() if k not in ("entrees_absentes", "exemple_refus")})

    res = dict(periode=[a.frm, a.to], donnees=os.path.relpath(DATA, os.path.join(HERE, "..", "..")),
               reglages_signal=SIGNAL, conventions_equivalence=CONVENTIONS, equivalence=eq, reglages_par_defaut=df,
               remarque="L'émulateur rejoue au plus quatre ticks par bougie M1 (à 0, 15, 30 et 45 s) : aucun ne tombe dans "
                        "les 5 s qui précèdent un contrôle ou la sortie horaire de 15:55, la décision anticipée "
                        "(InpAnticipationSec = 5, passage 2) n'y joue donc pas.")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
        print("écrit :", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
