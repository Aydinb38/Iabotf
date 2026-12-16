#!/usr/bin/env python3
"""Scénarios de pannes et de cas limites pour IABot_NAS100 dans l'émulateur MQL5.

Chaque scénario lance le robot compilé (tools/mql5emu/build.sh) sur une période passée, en injectant une panne ou une
situation réelle (requotes, stop refusé, redémarrage en cours de position, retrait de fonds, etc.), puis vérifie un
résultat attendu. Aucune donnée de la période de réserve n'est lue (--to <= 2025-07-01, contrôlé).

Usage :
    python3 tools/nas100/emu_scenarios.py --emu-dir <dossier du build> [--only 11,12] [--keep]
Sortie : tableau à l'écran + reports/nas100/scenarios_emulateur.json
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA = os.path.join(ROOT, "data", "m1", "USTEC_MT5.csv")
HOLDOUT = datetime(2025, 7, 1)
NY_OFFSET_H = 7  # heure serveur des données = New York + 7 h


class Run:
    def __init__(self, out, log, trades, rc, journal=()):
        self.out, self.log, self.trades, self.rc = out, log, trades, rc
        self.journal = list(journal)          # lignes du journal d'exécution écrit par le robot (CSV)
        self.final = self._num(r"final balance\s*:\s*([-\d.]+)")
        self.ntrades = int(self._num(r"trades\s*:\s*(\d+)", 0))
        m = re.search(r"requests / modifies / rejected\s*:\s*(\d+) / (\d+) / (\d+)", out)
        self.requests, self.modifies, self.rejected = (int(x) for x in m.groups()) if m else (0, 0, 0)
        m = re.search(r"exit reasons\s*:\s*(.*)", out)
        self.exits = {}                       # « SL(moved) » (stop recalé après l'exécution) compte comme SL
        for k, v in (re.findall(r"(\w+)(?:\(\w+\))?=(\d+)", m.group(1)) if m else []):
            self.exits[k] = self.exits.get(k, 0) + int(v)

    def _num(self, pat, default=float("nan")):
        m = re.search(pat, self.out)
        return float(m.group(1)) if m else default

    def count(self, text):
        # les alertes (Alert) doublent la ligne du journal : on ne les compte pas deux fois
        return sum(1 for line in self.log if text in line and "ALERT:" not in line)

    def first(self, text):
        for line in self.log:
            if text in line:
                return line.strip()
        return ""

    def slips(self, event):
        """Glissements (points d'indice) relevés par le robot pour un type d'événement du journal d'exécution."""
        return [float(r["glissement"]) for r in self.journal if r["evenement"] == event and r["glissement"] != ""]


class Bench:
    def __init__(self, emu_dir, keep):
        self.emu = os.path.join(emu_dir, "emu")
        self.san = os.path.join(emu_dir, "emu_san")
        self.tmp = tempfile.mkdtemp(prefix="iabn_sc_")
        self.keep = keep
        self.n = 0

    def run(self, frm, to, extra=(), sets=(), deposit=10000, san=False, vmin="0.1", vstep="0.1"):
        end = datetime.strptime(to[:10], "%Y-%m-%d")
        if end > HOLDOUT:
            raise SystemExit("refus : la période de réserve (>= 2025-07-01) ne se lit pas dans ces scénarios")
        self.n += 1
        base = os.path.join(self.tmp, f"r{self.n}")
        files = base + "_files"                 # équivalent du dossier MQL5/Files : rien n'est écrit dans le dépôt
        os.makedirs(files, exist_ok=True)
        cmd = [self.san if san else self.emu, "--data", DATA, "--symbol", "USTEC", "--leverage", "100",
               "--vmin", vmin, "--vstep", vstep, "--deposit", str(deposit), "--from", frm, "--to", to,
               "--trades", base + ".csv", "--log", base + ".log", "--files-dir", files]
        cmd += list(extra)
        for kv in sets:
            cmd += ["--set", kv]
        p = subprocess.run(cmd, capture_output=True, text=True)
        log = open(base + ".log", encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(base + ".log") else []
        trades = []
        if os.path.exists(base + ".csv"):
            with open(base + ".csv", newline="") as f:
                trades = list(csv.DictReader(f))
        journal = []
        for name in sorted(os.listdir(files)):
            if name.startswith("IABot_NAS100_execution_") and name.endswith(".csv"):
                with open(os.path.join(files, name), newline="", encoding="utf-8", errors="replace") as f:
                    journal += list(csv.DictReader(f))
        return Run(p.stdout + p.stderr, log, trades, p.returncode, journal)

    def state(self, name):
        return os.path.join(self.tmp, name)


def ny(ts):
    """'2024.01.02 17:00:00' (heure serveur) -> datetime New York."""
    return datetime.strptime(ts, "%Y.%m.%d %H:%M:%S") - timedelta(hours=NY_OFFSET_H)


def key(tr):
    return (tr["type"], tr["open_time"], tr["close_time"], tr["open"], tr["close"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emu-dir", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    B = Bench(a.emu_dir, a.keep)
    only = set(x.strip() for x in a.only.split(",") if x.strip())
    results = []

    def check(num, title, ok, detail):
        results.append({"n": num, "scenario": title, "ok": bool(ok), "detail": detail})
        print(f"[{'OK ' if ok else 'ÉCHEC'}] {num:>3}  {title}\n          {detail}", flush=True)

    def want(num):
        return not only or num in only

    Y0, Y1 = "2024-01-01", "2025-01-01"
    ref = B.run(Y0, Y1)
    check("1", "Référence 2024 (dépôt 10 000, risque 0,5 %, réglages par défaut)",
          ref.rc == 0 and ref.ntrades > 50,
          f"{ref.ntrades} trades, solde final {ref.final:.2f}, sorties {ref.exits}")
    refkeys = [key(t) for t in ref.trades]

    if want("2"):
        r = B.run(Y0, "2024-07-01", san=True)
        bad = [x for x in r.out.splitlines() if "runtime error" in x or "AddressSanitizer" in x or "warning: invalid floating" in x]
        check("2", "Version instrumentée (dépassements mémoire, comportements indéfinis, NaN)",
              r.rc == 0 and not bad, f"{r.ntrades} trades, {len(bad)} alerte(s)")

    if want("3"):
        r = B.run(Y0, Y1, ["--requote-prob", "0.3"])
        check("3", "Requotes sur 30 % des ordres", r.final == ref.final and r.ntrades == ref.ntrades,
              f"{r.rejected} refus rejoués, {r.ntrades} trades, solde {r.final:.2f} (référence {ref.final:.2f})")

    if want("4"):
        r = B.run(Y0, Y1, ["--ignore-sltp-on-open"])
        check("4", "Le courtier ignore SL/TP à l'ouverture (exécution au marché)",
              r.final == ref.final and r.modifies == r.ntrades,
              f"{r.modifies} poses de stop après coup pour {r.ntrades} trades, solde {r.final:.2f}")

    if want("5"):
        r = B.run(Y0, "2024-04-01", ["--ignore-sltp-on-open", "--reject-sltp"])
        naked = [t for t in r.trades if t["open_time"] != t["close_time"]]
        check("5", "SL/TP ignorés ET modification refusée : aucune position sans stop ne doit survivre",
              r.ntrades > 0 and not naked and r.count("stop impossible à poser") == r.ntrades,
              f"{r.ntrades} positions refermées dans la même seconde, {len(naked)} restée(s) ouverte(s) sans stop")

    if want("6"):
        r = B.run(Y0, "2024-04-01", ["--stops-level", "20000"])
        check("6", "Niveau de stops du courtier supérieur à la distance du stop", r.ntrades == 0 and r.count("trop proches") > 0,
              f"{r.ntrades} trade, {r.count('trop proches')} signaux refusés proprement")

    for num, mode in (("7", "IOC"), ("8", "RETURN")):
        if want(num):
            r = B.run(Y0, Y1, ["--filling", mode])
            check(num, f"Mode de remplissage {mode} seulement", r.final == ref.final and r.ntrades == ref.ntrades,
                  f"{r.ntrades} trades, solde {r.final:.2f}")

    if want("9"):
        r = B.run(Y0, Y1, ["--netting"])
        check("9", "Compte sans couverture (netting)", r.final == ref.final and r.ntrades == ref.ntrades,
              f"{r.ntrades} trades, solde {r.final:.2f}")

    if want("10"):
        r = B.run(Y0, "2024-04-01", ["--algo-off"])
        check("10", "Bouton Algo Trading désactivé", r.ntrades == 0 and r.count("Signal ignoré") > 0,
              f"{r.ntrades} trade, {r.count('Signal ignoré')} signaux ignorés avec message")

    # ---------------------------------------------------------------- redémarrages
    # une position ouverte assez longtemps pour couper le terminal au milieu
    long_tr = next((t for t in ref.trades if (ny(t["close_time"]) - ny(t["open_time"])).total_seconds() >= 3 * 3600), None)
    if want("11") and long_tr:
        cut = datetime.strptime(long_tr["open_time"], "%Y.%m.%d %H:%M:%S") + timedelta(minutes=70)
        cut_s = cut.strftime("%Y-%m-%d %H:%M")
        st = B.state("s11.state")
        r1 = B.run(Y0, Y1, ["--stop-at", cut_s, "--save-state", st])
        r2 = B.run(cut_s, Y1, ["--load-state", st])
        same = [key(t) for t in r2.trades] == refkeys
        check("11", f"Terminal coupé puis relancé en cours de position ({cut_s})",
              "1 open position" in r1.out and same and abs(r2.final - ref.final) < 0.005,
              f"état sauvegardé : {'1 position ouverte' if '1 open position' in r1.out else r1.out.strip()[-60:]} ; "
              f"après reprise {r2.ntrades} trades, solde {r2.final:.2f} (référence {ref.final:.2f}), trades identiques : {same}")

    if want("12"):
        # un jour à 2 trades : avec 1 trade/jour au plus, un redémarrage entre les deux ne doit pas en autoriser un second
        ref1 = B.run(Y0, "2024-07-01", sets=["InpMaxTradesPerDay=1"])
        day2 = None
        seen = {}
        for t in ref.trades:
            d = ny(t["open_time"]).date()
            if d in seen and day2 is None:
                day2 = (seen[d], t)
            seen[d] = t
        if day2:
            first, second = day2
            cut = datetime.strptime(first["close_time"], "%Y.%m.%d %H:%M:%S") + timedelta(minutes=3)
            if cut < datetime.strptime(second["open_time"], "%Y.%m.%d %H:%M:%S"):
                cut_s = cut.strftime("%Y-%m-%d %H:%M")
                st = B.state("s12.state")
                B.run(Y0, "2024-07-01", ["--stop-at", cut_s, "--save-state", st], sets=["InpMaxTradesPerDay=1"])
                r2 = B.run(cut_s, "2024-07-01", ["--load-state", st], sets=["InpMaxTradesPerDay=1"])
                same = [key(t) for t in r2.trades] == [key(t) for t in ref1.trades]
                check("12", f"Redémarrage sans position après le trade du jour ({cut_s}), 1 trade/jour au plus",
                      same, f"{r2.ntrades} trades après reprise contre {ref1.ntrades} sans coupure, identiques : {same}")
            else:
                check("12", "Redémarrage sans position après le trade du jour", False, "pas de fenêtre de coupure trouvée")

    if want("13"):
        # terminal éteint avant la sortie horaire et rallumé le lendemain matin : la position de la veille, si le
        # courtier ne l'a pas déjà soldée par son stop ou son objectif, est fermée au premier tick
        cands = [t for t in ref.trades if t["exit"] == "EA" and (ny(t["close_time"]).hour, ny(t["close_time"]).minute) >= (15, 54)
                 and (ny(t["close_time"]) - ny(t["open_time"])).total_seconds() >= 2 * 3600]
        done = False
        for c in cands[:8]:
            cut = datetime.strptime(c["open_time"], "%Y.%m.%d %H:%M:%S") + timedelta(minutes=70)
            nxt = (cut + timedelta(days=1)).replace(hour=10, minute=0)
            st = B.state("s13.state")
            B.run(Y0, Y1, ["--stop-at", cut.strftime("%Y-%m-%d %H:%M"), "--save-state", st])
            r2 = B.run(nxt.strftime("%Y-%m-%d %H:%M"), (nxt + timedelta(days=2)).strftime("%Y-%m-%d"), ["--load-state", st])
            tr = next((t for t in r2.trades if t["open_time"] == c["open_time"]), None)
            if tr is None or tr["exit"] != "EA":
                continue                                    # soldée par le stop du courtier pendant la nuit : cas suivant
            ok = datetime.strptime(tr["close_time"], "%Y.%m.%d %H:%M:%S") <= nxt + timedelta(minutes=1)
            check("13", "Terminal éteint jusqu'au lendemain avec une position ouverte",
                  ok and r2.count("position hors séance") == 1,
                  f"position du {c['open_time']} fermée par le robot à {tr['close_time']} (reprise à {nxt}), "
                  f"message : {r2.first('position hors séance')[-60:]}")
            done = True
            break
        if not done:
            check("13", "Terminal éteint jusqu'au lendemain avec une position ouverte", False, "aucun cas exploitable trouvé")

    # ---------------------------------------------------------------- capital et protections
    if want("14"):
        r = B.run(Y0, "2024-04-01", deposit=2000, vmin="1", vstep="1")
        check("14", "Capital trop faible pour le lot minimal (lot mini 1, dépôt 2 000)",
              r.ntrades == 0 and r.count("capital trop faible") > 0,
              f"{r.ntrades} trade ; message : {r.first('capital trop faible')[-110:]}")

    if want("15"):
        r = B.run(Y0, Y1, sets=["InpMaxDrawdownPct=2", "InpRiskPercent=1"])
        halt_line = r.first("DRAWDOWN MAXIMAL ATTEINT")
        after = []
        if halt_line:
            t_h = datetime.strptime(halt_line[:19], "%Y.%m.%d %H:%M:%S")
            after = [t for t in r.trades if datetime.strptime(t["open_time"], "%Y.%m.%d %H:%M:%S") > t_h]
        ok1 = bool(halt_line) and not after
        # redémarrage : l'arrêt est mémorisé ; puis réarmement explicite
        st = B.state("s15.state")
        ok2 = ok3 = False
        d2 = d3 = ""
        if halt_line:
            cut = (t_h + timedelta(days=1)).strftime("%Y-%m-%d")
            B.run(Y0, Y1, ["--stop-at", cut, "--save-state", st], sets=["InpMaxDrawdownPct=2", "InpRiskPercent=1"])
            n_before = len([t for t in r.trades if datetime.strptime(t["open_time"], "%Y.%m.%d %H:%M:%S") <= t_h])
            r2 = B.run(cut, Y1, ["--load-state", st], sets=["InpMaxDrawdownPct=2", "InpRiskPercent=1"])
            ok2 = r2.ntrades == n_before and r2.count("robot à l'arrêt") >= 1
            d2 = f"après redémarrage : {r2.ntrades - n_before} nouveau trade"
            r3 = B.run(cut, Y1, ["--load-state", st], sets=["InpMaxDrawdownPct=2", "InpRiskPercent=1", "InpResetProtection=true"])
            ok3 = r3.ntrades > n_before and r3.count("réarmée") >= 1
            d3 = f"après réarmement : {r3.ntrades - n_before} nouveaux trades"
        check("15", "Coupe-circuit drawdown (limite 2 %, risque 1 %) : arrêt, mémoire après redémarrage, réarmement",
              ok1 and ok2 and ok3, f"{halt_line[:19]} arrêt ; {len(after)} trade après l'arrêt ; {d2} ; {d3}")

    if want("16"):
        r = B.run(Y0, Y1, sets=["InpMaxDailyLossPct=0.4"])
        # après un premier trade perdant >= 0,4 % du capital, pas de second trade le même jour
        bad, seen, hits = 0, {}, r.count("perte journalière maximale atteinte")
        for t in r.trades:
            d = ny(t["open_time"]).date()
            if d in seen and seen[d] <= -0.8:
                bad += 1
            seen.setdefault(d, float(t["R"]))
        check("16", "Perte journalière maximale (0,4 % pour un risque de 0,5 % par trade)",
              hits > 0 and bad == 0, f"{hits} journées stoppées, {bad} trade pris après la limite, {r.ntrades} trades")

    if want("17"):
        r = B.run(Y0, "2024-04-01", ["--spread-add", "2000"])
        check("17", "Écart achat/vente anormal (+20 points d'indice) : filtre d'écart",
              r.ntrades == 0 and r.count("Écart trop large") > 0,
              f"{r.ntrades} trade, {r.count('Écart trop large')} signaux refusés")

    if want("18"):
        # les données sont à l'heure New York + 7 h ; l'émulateur « réel » décale le GMT de 2 h (3 h d'avril à octobre)
        ok_all, det = True, []
        for f0, f1 in (("2024-01-02", "2024-03-08"), ("2024-04-01", "2024-10-25")):
            a0 = B.run(f0, f1)
            a1 = B.run(f0, f1, ["--live"])
            same = [key(t) for t in a0.trades] == [key(t) for t in a1.trades]
            ok_all &= same and a1.count("serveur = New York + 7.0 h") >= 1
            det.append(f"{f0}->{f1} : {a1.ntrades} trades, identiques au mode test : {same}")
        check("18", "Mode réel : horloge automatique (mesure du décalage serveur - GMT), minuterie 1 s", ok_all, " ; ".join(det))

    if want("19"):
        # retrait de 40 % puis dépôt : ne doit déclencher ni le coupe-circuit (limite 20 %) ni la perte journalière
        ops = ["--balance-op", "2024-02-06 18:10=-4000", "--balance-op", "2024-03-05 19:40=3000"]
        a0 = B.run("2024-01-02", "2024-03-08", ["--live"])
        a1 = B.run("2024-01-02", "2024-03-08", ["--live"] + ops)
        ent0 = [(t["type"], t["open_time"]) for t in a0.trades]
        ent1 = [(t["type"], t["open_time"]) for t in a1.trades]
        check("19", "Retrait de 40 % puis dépôt en cours de route (mode réel)",
              ent0 == ent1 and a1.count("mouvement de fonds détecté") == 2 and a1.count("DRAWDOWN") == 0
              and a1.count("perte journalière") == 0,
              f"{a1.count('mouvement de fonds détecté')} mouvements pris en compte, mêmes entrées : {ent0 == ent1}, "
              f"arrêts intempestifs : {a1.count('DRAWDOWN') + a1.count('perte journalière')}")

    if want("20"):
        # retrait pendant que le robot est arrêté : rattrapé au redémarrage, pas de faux drawdown
        st = B.state("s20.state")
        B.run("2024-01-02", "2024-03-08", ["--live", "--stop-at", "2024-02-06 02:00", "--save-state", st])
        r2 = B.run("2024-02-07 02:00", "2024-03-08", ["--live", "--load-state", st, "--balance-op", "2024-02-06 12:00=-4000"])
        check("20", "Retrait de 40 % pendant que le robot est arrêté",
              r2.count("mouvement de fonds détecté") == 1 and r2.count("DRAWDOWN") == 0 and r2.ntrades > 0,
              f"{r2.first('mouvement de fonds détecté')[-120:]} ; {r2.ntrades} trades au total, arrêt drawdown : {r2.count('DRAWDOWN')}")

    if want("21"):
        # une vraie perte au-delà de la limite pendant que le robot est arrêté doit, elle, arrêter le robot
        st = B.state("s21.state")
        B.run("2024-01-02", "2024-03-08", ["--live", "--stop-at", "2024-02-06 02:00", "--save-state", st])
        txt = open(st).read().splitlines()
        bal = float(next(x for x in txt if x.startswith("balance ")).split()[1])
        with open(st, "w") as f:
            f.write("\n".join(("balance %.2f" % (bal * 0.75)) if x.startswith("balance ") else x for x in txt) + "\n")
        r2 = B.run("2024-02-07 02:00", "2024-03-08", ["--live", "--load-state", st])
        n_after = len([t for t in r2.trades if t["open_time"] >= "2024.02.07"])
        check("21", "Perte réelle de 25 % survenue robot arrêté (limite 20 %)",
              r2.count("DRAWDOWN MAXIMAL ATTEINT") == 1 and n_after == 0,
              f"{r2.first('DRAWDOWN MAXIMAL ATTEINT')[:19]} {r2.first('DRAWDOWN MAXIMAL ATTEINT')[36:]} ; {n_after} trade après la reprise")

    if want("22"):
        victim = ref.trades[len(ref.trades) // 2]
        d = ny(victim["open_time"]).strftime("%Y.%m.%d")
        r = B.run(Y0, Y1, sets=[f"InpSkipDates={d}"])
        day_tr = [t for t in r.trades if ny(t["open_time"]).strftime("%Y.%m.%d") == d]
        others = [key(t) for t in r.trades] == [k for k, t in zip(refkeys, ref.trades) if ny(t["open_time"]).strftime("%Y.%m.%d") != d]
        check("22", f"Jour exclu par l'utilisateur (InpSkipDates={d})", not day_tr and others,
              f"{len(day_tr)} trade ce jour-là, autres trades inchangés : {others}")

    if want("23"):
        rl = B.run(Y0, Y1, sets=["InpSideMode=1"])
        rs = B.run(Y0, Y1, sets=["InpSideMode=2"])
        okl = all(t["type"] == "BUY" for t in rl.trades)
        oks = all(t["type"] == "SELL" for t in rs.trades)
        union = sorted(key(t) for t in rl.trades + rs.trades) == sorted(refkeys)
        check("23", "Achats seulement / ventes seulement", okl and oks and union,
              f"{rl.ntrades} achats + {rs.ntrades} ventes = {rl.ntrades + rs.ntrades} (référence {ref.ntrades}), réunion identique : {union}")

    if want("24"):
        # requotes massifs : une clôture qui échoue doit être retentée jusqu'à aboutir, rien ne reste ouvert après 15:55
        r = B.run(Y0, "2024-07-01", ["--requote-prob", "0.9"])
        late = [t for t in r.trades if (ny(t["close_time"]).hour, ny(t["close_time"]).minute) > (15, 57)
                or ny(t["close_time"]).date() != ny(t["open_time"]).date()]
        check("24", "Requotes sur 90 % des ordres : clôtures retentées jusqu'à aboutir",
              r.ntrades > 0 and not late,
              f"{r.ntrades} trades, {r.rejected} refus, {len(late)} position restée ouverte après 15:57 (New York)")

    if want("25"):
        ok_all, det = True, []
        for mode, name in ((2, "GMT fixe"), (3, "GMT + heure d'été européenne")):
            r = B.run(Y0, Y1, sets=[f"InpServerClock={mode}", "InpGMTOffsetWinter=2"])
            ok_all &= r.rc == 0 and r.ntrades > 0
            det.append(f"{name} : {r.ntrades} trades")
        check("25", "Autres horloges de serveur (réglages volontairement différents des données) : pas d'erreur", ok_all, " ; ".join(det))

    if want("26"):
        r = B.run(Y0, "2024-04-01", sets=["InpNoiseDays=120"], extra=[])
        rr = B.run("2019-01-02", "2019-04-01", sets=["InpNoiseDays=60"])
        check("26", "Paramètres aux bornes (mémoire 120 séances) et autre période (2019)", r.rc == 0 and rr.rc == 0,
              f"mémoire 120 : {r.ntrades} trades ; 2019 T1 : {rr.ntrades} trades")

    if want("27"):
        bad = B.run(Y0, "2024-02-01", sets=["InpStopMult=0"])
        check("27", "Réglage dangereux refusé au démarrage (stop à 0)", bad.rc != 0 and "OnInit failed" in bad.out,
              bad.first("InpStopMult")[-90:] or bad.out.strip()[-80:])

    # ---------------------------------------------------------------- journal d'exécution
    def mean(v):
        return sum(v) / len(v) if v else float("nan")

    if want("28"):
        j = ref.journal
        n = dict((e, sum(1 for x in j if x["evenement"] == e)) for e in ("ENTREE", "SORTIE", "STOP", "OBJECTIF", "AUTRE", "CONTROLE"))
        allslip = ref.slips("ENTREE") + ref.slips("SORTIE") + ref.slips("STOP") + ref.slips("OBJECTIF")
        ok = (n["ENTREE"] == ref.ntrades and n["SORTIE"] == ref.exits.get("EA", 0) and n["STOP"] == ref.exits.get("SL", 0)
              and n["OBJECTIF"] == ref.exits.get("TP", 0) and n["AUTRE"] == 0 and len(allslip) == 2 * ref.ntrades
              and all(abs(x) < 1e-9 for x in allslip))
        check("28", "Journal d'exécution, exécution parfaite : une ligne par ordre, glissement nul",
              ok, f"{n['ENTREE']} entrées, {n['SORTIE']} sorties du robot, {n['STOP']} stops, {n['OBJECTIF']} objectifs "
                  f"(émulateur : {ref.ntrades} trades, sorties {ref.exits}) ; glissement maximal relevé "
                  f"{max((abs(x) for x in allslip), default=float('nan')):.2f}")

    if want("29"):
        # l'émulateur dégrade chaque ordre au marché de 0,25 point et chaque stop de 0,50 point : le journal doit le retrouver
        r = B.run(Y0, Y1, ["--slip-market", "25", "--slip-stop", "50"])
        e, x, st, tp = r.slips("ENTREE"), r.slips("SORTIE"), r.slips("STOP"), r.slips("OBJECTIF")
        ok = (len(e) == r.ntrades and all(abs(v - 0.25) < 1e-9 for v in e + x) and len(st) == r.exits.get("SL", 0)
              and all(v >= 0.5 - 1e-9 for v in st) and all(v <= 1e-9 for v in tp) and r.final < ref.final
              and r.modifies >= r.ntrades and "glissement moyen au marché 0.25" in r.out + "\n".join(r.log))
        check("29", "Journal d'exécution, glissement injecté (0,25 point au marché, 0,50 point sur stop)",
              ok, f"relevé par le robot : entrées {mean(e):.3f} (n={len(e)}), sorties {mean(x):.3f} (n={len(x)}), "
                  f"stops {mean(st):.3f} en moyenne, pire {max(st, default=float('nan')):.2f} (n={len(st)}), "
                  f"objectifs {mean(tp):.3f} ; solde {r.final:.2f} contre {ref.final:.2f} sans glissement ; "
                  f"{r.modifies} recalages du stop sur le prix obtenu")

    if want("30"):
        # année entière en mode réel avec une horloge GMT exacte (heure d'été américaine) : mêmes trades qu'au testeur,
        # y compris pendant les semaines de mars et de novembre où l'Europe et les États-Unis sont décalés
        r = B.run(Y0, Y1, ["--live-us-dst"])
        same = [key(t) for t in r.trades] == refkeys
        ctrl = sum(1 for x in r.journal if x["evenement"] == "CONTROLE")
        check("30", "Mode réel sur l'année entière, changements d'heure américains compris",
              same and abs(r.final - ref.final) < 0.005 and ctrl > 2000 and r.count("serveur = New York + 7.0 h") >= 1,
              f"{r.ntrades} trades, identiques au mode test : {same}, solde {r.final:.2f} ; {ctrl} relevés d'écart aux contrôles")

    if want("31"):
        r = B.run(Y0, "2024-07-01", sets=["InpExecJournal=false"])
        r0 = B.run(Y0, "2024-07-01")
        bad = B.run(Y0, "2024-07-01", ["--files-dir", os.path.join(B.tmp, "dossier_absent")])
        same = [key(t) for t in r.trades] == [key(t) for t in r0.trades] == [key(t) for t in bad.trades]
        warn = bad.count("journal d'exécution indisponible")
        check("31", "Journal d'exécution désactivé, ou fichier impossible à écrire : les ordres ne changent pas",
              same and not r.journal and len(r0.journal) > 0 and warn >= 1,
              f"{r.ntrades} trades dans les trois cas : {same} ; journal désactivé : {len(r.journal)} ligne ; "
              f"fichier inaccessible : {warn} avertissement(s) (au plus un par jour), {bad.ntrades} trades")

    # ---------------------------------------------------------------- corrections issues de la revue du robot (16/12/2026)
    def derived(name, lo, hi, shift=None, drop=None):
        """Extrait du fichier M1 (heure serveur entre lo et hi), éventuellement décalé (shift) ou troué (drop)."""
        path = os.path.join(B.tmp, name)
        if not os.path.exists(path):
            with open(DATA) as f, open(path, "w") as g:
                g.write(f.readline())
                for line in f:
                    i = line.index(",")
                    t = int(line[:i])
                    if t < lo or t >= hi or (drop and drop[0] <= t < drop[1]):
                        continue
                    g.write(str(t + (shift(t) if shift else 0)) + line[i:])
        return path

    def ts(s):
        return int((datetime.strptime(s, "%Y-%m-%d %H:%M") - datetime(1970, 1, 1)).total_seconds())

    def nth_sunday(y, m, n):
        d = datetime(y, m, 1)
        d += timedelta(days=(6 - d.weekday()) % 7)
        return d + timedelta(days=7 * (n - 1))

    def last_sunday(y, m):
        d = datetime(y, m, 31)
        return d - timedelta(days=(d.weekday() + 1) % 7)

    eu_cache = {}

    def eu_shift(t):
        # serveur à l'heure d'Europe de l'Est (GMT+2, GMT+3 l'été européen) au lieu de New York + 7 h
        day = (t - NY_OFFSET_H * 3600) // 86400
        if day not in eu_cache:
            d = datetime(1970, 1, 1) + timedelta(days=day)
            us = nth_sunday(d.year, 3, 2) <= d < nth_sunday(d.year, 11, 1)
            eu = last_sunday(d.year, 3) <= d < last_sunday(d.year, 10)
            eu_cache[day] = (-3600 if us else 0) + (3600 if eu else 0)
        return eu_cache[day]

    def alerts(r, text):
        return sum(1 for line in r.log if "ALERT:" in line and text in line)

    def restart_state(name, extra_sets=()):
        """Arrêt du robot le 08/01/2024 à 17:10 (heure serveur) avec une position ouverte, stop et objectif retirés."""
        st = B.state(name)
        B.run("2024-01-02", "2024-03-08", ["--live-us-dst", "--stop-at", "2024-01-08 17:10", "--save-state", st], sets=extra_sets)
        lines = open(st).read().splitlines()
        pos = [x for x in lines if x.startswith("pos ")]
        out = []
        for x in lines:
            if x.startswith("pos "):
                f = x.split(" ")
                f[6], f[7] = "0", "0"
                x = " ".join(f)
            out.append(x)
        with open(st, "w") as g:
            g.write("\n".join(out) + "\n")
        return st, len(pos)

    if want("32"):
        st, npos = restart_state("s32.state")
        r1 = B.run("2024-01-08 17:10", "2024-01-10", ["--live-us-dst", "--load-state", st])
        r2 = B.run("2024-01-08 17:10", "2024-01-10", ["--live-us-dst", "--load-state", st, "--reject-sltp"])
        check("32", "Redémarrage avec une position sans stop : stop reposé ; pose refusée : position fermée par sécurité",
              npos == 1 and r1.count("stop manquant reposé") == 1 and r2.count("position sans stop, pose refusée") >= 1
              and r2.count("raison : stop non posé") == 1,
              f"{npos} position à l'arrêt ; {r1.first('stop manquant reposé')[:19]} {r1.first('stop manquant reposé')[36:]} ; "
              f"pose refusée : {r2.first('raison : stop non posé')[36:]}")

    if want("33"):
        st, npos = restart_state("s33.state")
        r = B.run("2024-01-08 17:10", "2024-01-10", ["--live-us-dst", "--load-state", st, "--algo-off"])
        fails = r.count("échec clôture")
        al = alerts(r, "clôture impossible")
        check("33", "Clôture refusée pendant 30 heures (trading algorithmique coupé) : journal limité, alertes",
              npos == 1 and al >= 1 and fails <= 200 and len(r.log) < 400,
              f"{len(r.log)} lignes de journal dont {fails} échecs de clôture (une ligne toutes les 10 minutes au plus) ; "
              f"{al} alertes (après une minute, puis toutes les heures)")

    if want("34"):
        S34 = ["InpMaxDailyLossPct=0.3", "InpRiskPercent=1", "InpMaxTradesPerDay=5"]
        st = B.state("s34.state")
        a = B.run("2024-01-02", "2024-03-08", ["--live-us-dst", "--stop-at", "2024-01-17 17:20", "--save-state", st], sets=S34)
        b = B.run("2024-01-17 17:30", "2024-01-18", ["--live-us-dst", "--load-state", st], sets=S34)
        after = [t for t in b.trades if t["open_time"] >= "2024.01.17 17:30"]
        halts = [x.strip() for x in a.log if "perte journalière maximale atteinte" in x and "ALERT:" not in x]
        h17 = [x for x in halts if x.startswith("2024.01.17")]
        check("34", "Arrêt « perte journalière » conservé après un redémarrage dans la même journée",
              len(h17) == 1 and not after and b.count("Signal ignoré - Perte journalière") >= 1,
              f"arrêt du jour le {h17[0][:19] if h17 else '(aucun le 17/01)'} ({len(halts)} arrêts journaliers avant la coupure) ; "
              f"après le redémarrage de 17:30 : {len(after)} trade, "
              f"{b.count('Signal ignoré - Perte journalière')} signal(aux) ignoré(s)")

    if want("35"):
        # serveur GMT+2 / GMT+3 aux dates européennes : le robot doit apprendre le régime et lire chaque séance
        # passée avec son propre décalage
        eu = derived("eu.csv", ts("2023-06-01 00:00"), ts("2024-07-01 00:00"), shift=eu_shift)
        r0 = B.run("2023-10-02", "2024-07-01")
        r1 = B.run("2023-10-02", "2024-07-01", ["--live-eu-dst", "--data", eu])
        r2 = B.run("2024-03-18", "2024-04-12", ["--live-eu-dst", "--data", eu])
        k4 = lambda t: (t["type"], t["open"], t["close"], t["exit"])
        same = [k4(t) for t in r0.trades] == [k4(t) for t in r1.trades]
        check("35", "Serveur à l'heure d'été européenne : régime appris au changement d'heure, mêmes trades que la référence",
              same and r0.ntrades > 50 and alerts(r1, "ne suit pas l'heure de New York") == 1
              and r1.count("le serveur suit l'heure d'été européenne") >= 1 and r2.count("ATTENTION - horloge automatique") >= 1,
              f"{r1.ntrades} trades contre {r0.ntrades}, identiques : {same} ; {r1.first('changement d')[:19]} "
              f"{r1.first('changement d')[35:]} ; installation entre les deux changements de mars : "
              f"{r2.count('ATTENTION - horloge automatique')} avertissement(s)")

    if want("36"):
        # historique troué au démarrage : plus aucune bougie entre le 15/03/2024 et le 18/03/2024 à 17:54 (serveur)
        trou = derived("trou.csv", ts("2023-09-01 00:00"), ts("2024-04-01 00:00"),
                       drop=(ts("2024-03-15 00:00"), ts("2024-03-18 17:55")))
        r = B.run("2024-03-18 17:55", "2024-03-20", ["--live-us-dst", "--data", trou])
        day = [t for t in r.trades if t["open_time"].startswith("2024.03.18")]
        check("36", "Démarrage sur un historique troué, sans bougie 09:30 : pas de décision sur un cours périmé",
              r.count("Pas de cotation récente") == 1 and not day,
              f"{r.first('Pas de cotation récente')[:19]} {r.first('Pas de cotation récente')[35:]} ; {len(day)} trade ce jour-là")

    if want("37"):
        # séance du 15/03/2024 absente, journée du 18/03 complète : signalé, mêmes décisions que le moteur
        sans = derived("sans_veille.csv", ts("2023-09-01 00:00"), ts("2024-04-01 00:00"),
                       drop=(ts("2024-03-15 00:00"), ts("2024-03-16 00:00")))
        r0 = B.run("2024-03-18", "2024-03-20", ["--data", sans])
        r1 = B.run("2024-03-18 16:00", "2024-03-20", ["--live-us-dst", "--data", sans])
        same = [key(t) for t in r0.trades] == [key(t) for t in r1.trades]
        check("37", "Séance de la veille absente de l'historique : avertissement, mêmes trades qu'au testeur",
              r1.count("données inhabituelles") == 1 and same and r0.ntrades >= 1,
              f"{r1.ntrades} trades, identiques au testeur : {same} ; {r1.first('données inhabituelles')[35:150]}")

    ok = sum(1 for r in results if r["ok"])
    print(f"\n{ok}/{len(results)} scénarios conformes")
    out = os.path.join(ROOT, "reports", "nas100", "scenarios_emulateur.json")
    if not only:
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"periode": f"{Y0} -> {Y1} (avant la période de réserve)", "resultats": results}, f, ensure_ascii=False, indent=1)
        print("écrit :", os.path.relpath(out, ROOT))
    if not B.keep:
        import shutil
        shutil.rmtree(B.tmp, ignore_errors=True)
    else:
        print("fichiers conservés dans", B.tmp)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
