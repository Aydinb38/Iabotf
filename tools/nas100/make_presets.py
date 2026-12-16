#!/usr/bin/env python3
"""Écrit les trois fichiers de réglages MetaTrader 5 du robot (MQL5/Presets/IABot_NAS100_*.set).

Sans objet depuis l'échec du test final (docs/nas100/RAPPORT_FINAL.md) : conservé pour la traçabilité ; les réglages
produits ne doivent pas être utilisés, ni en réel ni en démonstration.

Les paramètres de stratégie sont ceux choisis par la marche avant pour la fenêtre en cours ; seuls le risque et les
protections changent d'un profil à l'autre. Format attendu par MetaTrader 5 : UTF-16 LE avec BOM, fins de ligne CRLF.

usage: make_presets.py --k 1.2 --nlook 60 --sl 0.5 --tp 1.0 --max-tr 2 [--note "texte"]
"""
import argparse
import os
from nasdata import ROOT

OUT = os.path.join(ROOT, "MQL5", "Presets")
#            nom          risque %  perte/jour %  drawdown %  risque max au lot mini %
PROFILS = [("Prudent", 0.25, 1.5, 10.0, 0.5),
           ("Standard", 0.50, 3.0, 20.0, 1.0),
           ("Dynamique", 1.00, 4.0, 30.0, 2.0)]


def num(x):
    return f"{x:g}"


def write_presets(k, nlook, sl, tp, max_tr, note=""):
    """Écrit les trois profils avec les cinq réglages de stratégie donnés. Renvoie la liste des fichiers écrits."""
    os.makedirs(OUT, exist_ok=True)
    written = []
    for name, risk, day, dd, minlot in PROFILS:
        lines = [f"; IABot NAS100 - profil {name} : risque {num(risk)} % par trade" + (f" - {note}" if note else ""),
                 "; ECHEC du test final : ne pas utiliser, ni en reel ni en demonstration (docs/nas100/RAPPORT_FINAL.md)",
                 f"InpBandK={num(k)}",
                 f"InpNoiseDays={int(nlook)}",
                 "InpGapMin=0.1",
                 f"InpStopMult={num(sl)}",
                 f"InpTargetMult={num(tp)}",
                 f"InpMaxTradesPerDay={int(max_tr)}",
                 "InpSideMode=0",
                 "InpCheckMinutes=30",
                 "InpFirstEntryMin=30",
                 "InpLastEntryMin=330",
                 "InpExitMin=385",
                 "InpAnticipationSec=5",
                 "InpRiskMode=0",
                 f"InpRiskPercent={num(risk)}",
                 f"InpMinLotMaxRiskPct={num(minlot)}",
                 f"InpMaxDailyLossPct={num(day)}",
                 f"InpMaxDrawdownPct={num(dd)}",
                 "InpCloseOnMaxDD=true",
                 "InpResetProtection=false",
                 "InpMaxSpreadPctStop=8",
                 "InpMaxSlipPctStop=4",
                 "InpServerClock=0",
                 "InpShowPanel=true",
                 "InpExecJournal=true"]
        path = os.path.join(OUT, f"IABot_NAS100_{name}.set")
        with open(path, "wb") as f:
            f.write(b"\xff\xfe" + ("\r\n".join(lines) + "\r\n").encode("utf-16-le"))
        print("écrit :", os.path.relpath(path, ROOT))
        written.append(path)
    return written


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=float, required=True)
    ap.add_argument("--nlook", type=int, required=True)
    ap.add_argument("--sl", type=float, required=True)
    ap.add_argument("--tp", type=float, required=True)
    ap.add_argument("--max-tr", type=int, required=True)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    write_presets(a.k, a.nlook, a.sl, a.tp, a.max_tr, a.note)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
