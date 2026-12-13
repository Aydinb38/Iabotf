#!/usr/bin/env python3
"""surveillance.py - suivi de la demo (ou du reel) d'IABot_Scalper contre des references fixees d'avance.

Commandes
  calibrer : bandes de reference par bootstrap des trades 2020-2025 du candidat C6 (R nets de couts) :
             esperance cumulee, drawdown par profil de risque, et taux de fausse alerte des regles d'arret.
  suivi    : lit l'export des trades de l'EA (et son journal de decisions) et applique les criteres d'arret
             de docs/SPEC.md (section 3.5).

Usage
  python3 -I outils/surveillance.py calibrer [--json reports/surveillance/calibration_C6.json]
  python3 -I outils/surveillance.py suivi --trades IABot_Scalper_EURUSD_26120101_trades.csv \
          [--journal IABot_Scalper_EURUSD_26120101_log.csv] --risque 0.5 --depot 5000 [--json etat.json]

Code retour de "suivi" : 0 = rien a signaler ; 1 = au moins un critere d'arret atteint ; 2 = erreur de lecture.

Regles (fixees dans docs/SPEC.md avant toute demo, definitions precises ici)
  1. Cout reel : moyenne mesuree par aller-retour (demi-spread + glissement a l'entree et a la sortie, d'apres les
     cotes du journal, plus la commission de l'export) > 0,85 pb.
  2. Drawdown : drawdown realise (trades clos, en % du capital) > p99 du drawdown maximal simule sur le meme nombre
     de trades, au risque du profil.
  3. Esperance : somme des R realises sous le quantile 2,5 % de la somme de n R tires dans la reference (bande a
     95 %), verifiee apres chaque trade a partir du 20e.
  4. PF glissant : PF (en R) des 40 derniers trades evalue tous les 20 trades (40, 60, 80...) ; arret si deux
     evaluations consecutives sont < 0,8.
Ces regles sont des alertes : l'EA ne s'arrete pas tout seul sur elles (seuls ses garde-fous durs le font).

Bibliotheque standard uniquement (Python 3.8 ou plus recent), pour tourner aussi sur le PC ou le VPS de MT5.
"""
import argparse
import csv
import json
import math
import os
import random
import re
import statistics as st
import sys
from datetime import datetime, timezone

ICI = os.path.dirname(os.path.abspath(__file__))
REF_DEFAUT = os.path.join(ICI, "..", "reports", "c2", "C6_trades.csv")
DEBUT_DEFAUT = "2020-01-01"
FIN_DEFAUT = "2025-12-01"      # holdout (>= 2025-12-01) exclu : jamais utilise pour une decision
K_STOP = 3.0                   # stop = 3 sigma (R = net_bp / (3 sigma x 1e4) dans la reference)
SEUIL_COUT_BP = 0.85
SEUIL_PF40 = 0.8
FENETRE_PF = 40
PAS_PF = 20
MIN_ESP = 20
PROFILS = ((0.25, 10.0), (0.5, 15.0), (1.0, 20.0))   # (risque % par trade, arret de l'EA a ce drawdown %)


# ------------------------------------------------------------------ lecture
def epoch(date_iso):
    return int(datetime.strptime(date_iso, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def lire_reference(path, debut, fin):
    """R nets de la reference et leur part de cout (en R), trades clos dans [debut, fin)."""
    t0, t1 = epoch(debut), epoch(fin)
    R, cout = [], []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            t = int(float(r["t_out"]))
            if not (t0 <= t < t1):
                continue
            R.append(float(r["r"]))
            sig = float(r.get("sigma") or 0.0)
            if sig > 0 and r.get("rw_bp") not in (None, "") and r.get("net_bp") not in (None, ""):
                cout.append((float(r["rw_bp"]) - float(r["net_bp"])) / (K_STOP * sig * 1e4))
    if len(R) < 100:
        raise SystemExit(f"reference trop courte ({len(R)} trades) : verifier --reference et la periode")
    return R, cout


def lire_export(path):
    """Export de l'EA (IABot_Scalper_<symbole>_<magic>_trades.csv), trie par date de cloture."""
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            try:
                t = datetime.strptime(r["close_time"].strip(), "%Y.%m.%d %H:%M:%S")
                pnl = float(r["net_pnl"])
            except (KeyError, ValueError):
                continue
            risk = float(r.get("risk_money") or 0.0)
            rows.append({
                "t": t, "pnl": pnl, "vol": float(r.get("volume") or 0.0),
                "comm": float(r.get("commission") or 0.0),
                "open": float(r.get("open_price") or 0.0),
                "risk": risk, "R": pnl / risk if risk > 0 else None,
                "sortie": (r.get("exit_reason") or "").strip(),
            })
    rows.sort(key=lambda x: x["t"])
    return rows


KV = re.compile(r"(\w+)=([^\s;]+)")


def lire_journal(path):
    """Jambes executees (ENTREE, SORTIE) avec cotes, sorties au stop (FERMEE) et effet brut de chaque trade :
    mouvement du milieu de fourchette entre la decision d'entree et la sortie, en pb, dans le sens de la position
    (sortie au stop : prix execute a la place du milieu, l'ecart etant tres petit devant la distance du stop ; sans
    ces trades, l'effet serait surestime d'environ 0,3 pb)."""
    jambes, stops, effets = [], [], []
    ouvertes = {}
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            ev = (r.get("event") or "").strip()
            mod = (r.get("module") or "").strip()
            kv = dict(KV.findall(r.get("detail") or ""))
            try:
                if ev in ("ENTREE", "SORTIE") and {"sens", "bid", "ask", "prix_execute"} <= kv.keys():
                    bid, ask, px = float(kv["bid"]), float(kv["ask"]), float(kv["prix_execute"])
                    if bid > 0 and ask >= bid and px > 0:
                        jambes.append({"ev": ev, "sens": kv["sens"], "bid": bid, "ask": ask, "px": px})
                        mid = (bid + ask) / 2.0
                        if ev == "ENTREE":
                            ouvertes[mod] = (kv["sens"], mid)
                        elif mod in ouvertes:
                            sens, mid_in = ouvertes.pop(mod)
                            signe = 1.0 if sens == "ACHAT" else -1.0
                            effets.append(signe * (mid - mid_in) / mid_in * 1e4)
                elif ev == "FERMEE":
                    px, sl = float(kv.get("prix_execute", 0)), float(kv.get("stop", 0))
                    if mod in ouvertes:
                        sens, mid_in = ouvertes.pop(mod)
                        if px > 0:   # sortie au stop : prix execute pris pour le milieu (ecart << distance du stop)
                            signe = 1.0 if sens == "ACHAT" else -1.0
                            effets.append(signe * (px - mid_in) / mid_in * 1e4)
                    if kv.get("motif") == "SL" and px > 0 and sl > 0:
                        stops.append({"px": px, "sl": sl})
            except ValueError:
                continue
    return jambes, stops, effets


# ------------------------------------------------------------------ statistiques
def pf(xs):
    g = sum(x for x in xs if x > 0)
    p = -sum(x for x in xs if x < 0)
    return g / p if p > 0 else float("inf")


def max_dd_pct(pnls, depot):
    eq = peak = depot
    mdd = 0.0
    for p in pnls:
        eq += p
        peak = max(peak, eq)
        if peak > 0:
            mdd = max(mdd, (peak - eq) / peak)
    return 100.0 * mdd


def q(xs, p):
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, int(p * len(s))))]


def regle_pf40(R):
    """Indices (nombre de trades) des evaluations du PF glissant et premier declenchement (ou None)."""
    evals, avant, decl = [], None, None
    for n in range(FENETRE_PF, len(R) + 1, PAS_PF):
        v = pf(R[n - FENETRE_PF:n])
        evals.append((n, v))
        if decl is None and avant is not None and avant < SEUIL_PF40 and v < SEUIL_PF40:
            decl = n
        avant = v
    return evals, decl


def bandes_cumul(ref, horizon, sims, rnd):
    """Quantiles 2,5 / 50 / 97,5 % de la somme de n R tires avec remise, pour n = 1..horizon."""
    cum = [[0.0] * sims for _ in range(horizon)]
    for s in range(sims):
        c = 0.0
        for i, r in enumerate(rnd.choices(ref, k=horizon)):
            c += r
            cum[i][s] = c
    return [(q(col, 0.025), q(col, 0.5), q(col, 0.975)) for col in cum]


def dd_simules(ref, horizon, risque, sims, rnd):
    """Drawdown maximal (%) de sims chemins de 'horizon' trades au risque donne (interets composes)."""
    out = []
    f = risque / 100.0
    for _ in range(sims):
        eq = peak = 1.0
        mdd = 0.0
        for r in rnd.choices(ref, k=horizon):
            eq *= 1.0 + f * r
            if eq > peak:
                peak = eq
            elif 1.0 - eq / peak > mdd:
                mdd = 1.0 - eq / peak
        out.append(100.0 * mdd)
    return out


# ------------------------------------------------------------------ calibrer
def calibrer(a):
    ref, cout = lire_reference(a.reference, a.debut, a.fin)
    rnd = random.Random(a.graine)
    n_ref = len(ref)
    m_cout = st.mean(cout) if cout else float("nan")
    # scenario "avantage disparu" : meme dispersion, esperance = -cout moyen
    decal = st.mean(ref) + (m_cout if cout else 0.0)
    ref0 = [r - decal for r in ref]
    res = {"reference": {"fichier": os.path.relpath(a.reference), "debut": a.debut, "fin": a.fin, "trades": n_ref,
                         "esperance_R": st.mean(ref), "pf_R": pf(ref), "ecart_type_R": st.pstdev(ref),
                         "cout_moyen_R": m_cout},
           "sims": a.sims, "graine": a.graine}
    horizons = (60, 120, 250, n_ref)
    hmax = max(horizons)
    # chemins de la reference : drawdown par profil, esperance cumulee, regle PF40, franchissement de la bande
    dd = {p[0]: {h: [] for h in horizons} for p in PROFILS}
    fin_r = {p[0]: {h: [] for h in horizons} for p in PROFILS}
    cum_h = {h: [] for h in horizons}
    pf40_ref = {60: 0, 120: 0, 250: 0}
    pf40_0 = {60: 0, 120: 0, 250: 0}
    for s in range(a.sims):
        path = rnd.choices(ref, k=hmax)
        for risque, _ in PROFILS:
            f = risque / 100.0
            eq = peak = 1.0
            mdd = 0.0
            hi = 0
            for i, r in enumerate(path, 1):
                eq *= 1.0 + f * r
                if eq > peak:
                    peak = eq
                elif 1.0 - eq / peak > mdd:
                    mdd = 1.0 - eq / peak
                if i == horizons[hi]:
                    dd[risque][horizons[hi]].append(100.0 * mdd)
                    fin_r[risque][horizons[hi]].append(100.0 * (eq - 1.0))
                    hi += 1
                    if hi == len(horizons):
                        break
        c = 0.0
        hi = 0
        for i, r in enumerate(path, 1):
            c += r
            if i == horizons[hi]:
                cum_h[horizons[hi]].append(c)
                hi += 1
                if hi == len(horizons):
                    break
        _, d = regle_pf40(path[:250])
        for h in pf40_ref:
            pf40_ref[h] += (d is not None and d <= h)
        _, d0 = regle_pf40(rnd.choices(ref0, k=250))
        for h in pf40_0:
            pf40_0[h] += (d0 is not None and d0 <= h)
    res["profils"] = {}
    for risque, arret in PROFILS:
        lig = {"risque_%": risque, "arret_dd_%": arret}
        for h in horizons:
            lig[f"h{h}"] = {"dd_p50_%": q(dd[risque][h], 0.5), "dd_p95_%": q(dd[risque][h], 0.95),
                            "dd_p99_%": q(dd[risque][h], 0.99),
                            "proba_dd_ge_arret_%": 100.0 * sum(x >= arret for x in dd[risque][h]) / a.sims,
                            "rendement_p05_%": q(fin_r[risque][h], 0.05), "rendement_p50_%": q(fin_r[risque][h], 0.5),
                            "rendement_p95_%": q(fin_r[risque][h], 0.95),
                            "proba_perte_%": 100.0 * sum(x < 0 for x in fin_r[risque][h]) / a.sims}
        res["profils"][str(risque)] = lig
    res["esperance_cumulee_R"] = {str(h): {"p2_5": q(cum_h[h], 0.025), "p50": q(cum_h[h], 0.5),
                                           "p97_5": q(cum_h[h], 0.975)} for h in horizons}
    res["regle_pf40"] = {"fausse_alerte_%": {str(h): 100.0 * v / a.sims for h, v in pf40_ref.items()},
                         "detection_si_avantage_disparu_%": {str(h): 100.0 * v / a.sims for h, v in pf40_0.items()}}
    # franchissement de la bande ponctuelle a 95 % (verifiee apres chaque trade a partir du 20e)
    hb = 250
    sims_b = max(1000, a.sims // 5)
    bandes = bandes_cumul(ref, hb, sims_b, rnd)
    def franchit(path):
        c = 0.0
        for i, r in enumerate(path, 1):
            c += r
            if i >= MIN_ESP and c < bandes[i - 1][0]:
                return i
        return None
    fa = {60: 0, 120: 0, 250: 0}
    de = {60: 0, 120: 0, 250: 0}
    for _ in range(sims_b):
        i = franchit(rnd.choices(ref, k=hb))
        i0 = franchit(rnd.choices(ref0, k=hb))
        for h in fa:
            fa[h] += (i is not None and i <= h)
            de[h] += (i0 is not None and i0 <= h)
    res["regle_esperance"] = {"sims": sims_b,
                              "fausse_alerte_%": {str(h): 100.0 * v / sims_b for h, v in fa.items()},
                              "detection_si_avantage_disparu_%": {str(h): 100.0 * v / sims_b for h, v in de.items()}}
    # drawdown au-dela du p99 de son propre horizon, verifie apres chaque trade (frequence de fausse alerte)
    res["regle_drawdown"] = regle_dd_calibration(ref, ref0, rnd, sims_b)
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    imprimer_calibration(res)
    return 0


def regle_dd_calibration(ref, ref0, rnd, sims):
    """Fausse alerte de la regle 'drawdown > p99 a horizon egal', au risque 0,5 % (la regle est quasi invariante
    au risque : le drawdown est presque proportionnel au risque)."""
    risque = 0.5
    hb = 250
    tables = {}
    for h in range(MIN_ESP, hb + 1, 10):
        tables[h] = q(dd_simules(ref, h, risque, max(500, sims // 2), rnd), 0.99)
    def declenche(path):
        f = risque / 100.0
        eq = peak = 1.0
        mdd = 0.0
        for i, r in enumerate(path, 1):
            eq *= 1.0 + f * r
            peak = max(peak, eq)
            mdd = max(mdd, 1.0 - eq / peak)
            if i >= MIN_ESP and i % 10 == 0 and 100.0 * mdd > tables[i]:
                return i
        return None
    fa = {60: 0, 120: 0, 250: 0}
    de = {60: 0, 120: 0, 250: 0}
    for _ in range(sims):
        i = declenche(rnd.choices(ref, k=hb))
        i0 = declenche(rnd.choices(ref0, k=hb))
        for h in fa:
            fa[h] += (i is not None and i <= h)
            de[h] += (i0 is not None and i0 <= h)
    return {"risque_%": risque, "verifie_tous_les": 10, "sims": sims,
            "p99_par_horizon_%": {str(h): v for h, v in tables.items() if h in (20, 60, 120, 250)},
            "fausse_alerte_%": {str(h): 100.0 * v / sims for h, v in fa.items()},
            "detection_si_avantage_disparu_%": {str(h): 100.0 * v / sims for h, v in de.items()}}


def imprimer_calibration(res):
    r = res["reference"]
    print(f"Reference : {r['fichier']} [{r['debut']} ; {r['fin']}[  {r['trades']} trades, esperance "
          f"{r['esperance_R']:+.4f} R, PF {r['pf_R']:.3f}, cout moyen {r['cout_moyen_R']:.4f} R")
    print(f"Simulations : {res['sims']} (graine {res['graine']})")
    print("\nProfils (bootstrap des R de la reference, interets composes)")
    for k, lig in res["profils"].items():
        print(f"  risque {lig['risque_%']} % / arret a {lig['arret_dd_%']} % de drawdown")
        for h, v in lig.items():
            if not h.startswith("h"):
                continue
            print(f"    {h[1:]:>5} trades : DD p50 {v['dd_p50_%']:.2f} %  p95 {v['dd_p95_%']:.2f} %  p99 {v['dd_p99_%']:.2f} %"
                  f"  P(DD >= arret) {v['proba_dd_ge_arret_%']:.2f} %  rendement p05 {v['rendement_p05_%']:+.2f} %"
                  f"  p50 {v['rendement_p50_%']:+.2f} %  p95 {v['rendement_p95_%']:+.2f} %  P(perte) {v['proba_perte_%']:.1f} %")
    print("\nEsperance cumulee (somme des R) : bande a 95 %")
    for h, v in res["esperance_cumulee_R"].items():
        print(f"  {h:>5} trades : p2,5 {v['p2_5']:+.2f}  p50 {v['p50']:+.2f}  p97,5 {v['p97_5']:+.2f}")
    for nom in ("regle_pf40", "regle_esperance", "regle_drawdown"):
        v = res[nom]
        fa = "  ".join(f"{h} trades {x:.1f} %" for h, x in v["fausse_alerte_%"].items())
        de = "  ".join(f"{h} trades {x:.1f} %" for h, x in v["detection_si_avantage_disparu_%"].items())
        print(f"\n{nom} : fausse alerte (reference) {fa}\n{' ' * len(nom)}   detection (avantage disparu) {de}")


# ------------------------------------------------------------------ suivi
def suivi(a):
    try:
        trades = lire_export(a.trades)
    except OSError as e:
        print(f"lecture impossible : {e}", file=sys.stderr)
        return 2
    ref, _ = lire_reference(a.reference, a.debut, a.fin)
    rnd = random.Random(a.graine)
    alertes, notes = [], []
    n = len(trades)
    print(f"Export : {a.trades}  ({n} trades)")
    if n == 0:
        print("Aucun trade clos : rien a evaluer.")
        return 0
    R = [t["R"] for t in trades if t["R"] is not None]
    if len(R) < n:
        notes.append(f"{n - len(R)} trade(s) sans risque initial connu : exclus des calculs en R")
    pnls = [t["pnl"] for t in trades]
    jours = max((trades[-1]["t"] - trades[0]["t"]).days, 1)
    gains = [x for x in R if x > 0]
    pertes = [x for x in R if x < 0]
    print(f"Periode : {trades[0]['t']:%Y-%m-%d} -> {trades[-1]['t']:%Y-%m-%d} ({jours} jours)")
    print(f"Taux de reussite {100.0 * len(gains) / max(len(R), 1):.1f} %  gain moyen {st.mean(gains) if gains else 0:+.3f} R  "
          f"perte moyenne {st.mean(pertes) if pertes else 0:+.3f} R  PF {pf(pnls):.3f}  esperance "
          f"{st.mean(R) if R else 0:+.4f} R  somme {sum(R):+.2f} R  resultat {sum(pnls):+.2f}")
    sorties = {}
    for t in trades:
        sorties[t["sortie"] or "?"] = sorties.get(t["sortie"] or "?", 0) + 1
    print("Sorties : " + ", ".join(f"{k} {v}" for k, v in sorted(sorties.items())))
    incub = n >= 50 and jours >= 90
    print(f"Incubation minimale (>= 50 trades et >= 3 mois) : {'atteinte' if incub else 'pas encore'}")

    # 1. couts reels
    if a.journal:
        try:
            jambes, stops, effets = lire_journal(a.journal)
        except OSError as e:
            print(f"journal illisible : {e}", file=sys.stderr)
            return 2
        cj = {"ENTREE": [], "SORTIE": []}
        spreads = []
        for j in jambes:
            mid = (j["bid"] + j["ask"]) / 2.0
            side = 1.0 if j["sens"] == "ACHAT" else -1.0
            cj[j["ev"]].append(side * (j["px"] - mid) / mid * 1e4)
            spreads.append((j["ask"] - j["bid"]) / mid * 1e4)
        comm_bp = [abs(t["comm"]) / (t["vol"] * a.contrat * t["open"]) * 1e4
                   for t in trades if t["vol"] > 0 and t["open"] > 0]
        if cj["ENTREE"] and cj["SORTIE"] and comm_bp:
            cout = st.mean(cj["ENTREE"]) + st.mean(cj["SORTIE"]) + st.mean(comm_bp)
            print(f"Cout mesure par aller-retour : {cout:.3f} pb (entree {st.mean(cj['ENTREE']):.3f}, sortie "
                  f"{st.mean(cj['SORTIE']):.3f}, commission {st.mean(comm_bp):.3f}) ; spread moyen a la decision "
                  f"{st.mean(spreads):.3f} pb ; modele de la validation : 0,57 pb ; seuil d'arret : {SEUIL_COUT_BP} pb")
            if cout > SEUIL_COUT_BP:
                alertes.append(f"cout reel {cout:.3f} pb > {SEUIL_COUT_BP} pb")
        else:
            notes.append("cout reel non mesurable : journal sans cotes (EA anterieur a la v2.01) ou sans sortie a l'heure")
        if len(effets) >= 2:
            m = st.mean(effets)
            se = st.stdev(effets) / math.sqrt(len(effets))
            print(f"Effet brut (milieu de fourchette, sens de la position, stops compris) : {m:+.3f} pb "
                  f"+/- {se:.3f} (erreur type, {len(effets)} trades) ; 2020-2025 : +0,88 pb ; holdout : +0,31 pb")
        if stops:
            gl = [(s["px"] - s["sl"]) for s in stops]   # vente : stop achat, positif = defavorable (cas de C6)
            notes.append(f"{len(stops)} sortie(s) au stop, glissement moyen {st.mean(gl) / stops[0]['sl'] * 1e4:+.3f} pb "
                         "(positif = defavorable pour une vente)")
    else:
        notes.append("pas de journal (--journal) : cout reel non mesure")

    # 2. drawdown contre le p99 simule a horizon egal
    dd = max_dd_pct(pnls, a.depot)
    h = max(len(R), MIN_ESP)
    p99 = q(dd_simules(ref, h, a.risque, a.sims, rnd), 0.99)
    print(f"Drawdown realise (trades clos) : {dd:.2f} %  ; p99 simule sur {h} trades au risque {a.risque} % : {p99:.2f} %")
    if dd > p99:
        alertes.append(f"drawdown {dd:.2f} % > p99 {p99:.2f} %")

    # 3. esperance cumulee contre la bande a 95 %
    if len(R) >= MIN_ESP:
        bandes = bandes_cumul(ref, len(R), max(1000, a.sims // 2), rnd)
        c, sortie = 0.0, None
        for i, r in enumerate(R, 1):
            c += r
            if i >= MIN_ESP and c < bandes[i - 1][0] and sortie is None:
                sortie = i
        b = bandes[len(R) - 1]
        print(f"Somme des R : {c:+.2f} ; bande a 95 % apres {len(R)} trades : [{b[0]:+.2f} ; {b[2]:+.2f}] "
              f"(mediane {b[1]:+.2f})")
        if sortie is not None:
            alertes.append(f"esperance cumulee sous la bande a 95 % (premier franchissement au trade {sortie})")
    else:
        notes.append(f"bande d'esperance verifiee a partir de {MIN_ESP} trades")

    # 4. PF glissant sur 40 trades
    evals, decl = regle_pf40(R)
    if evals:
        print("PF glissant (40 trades) : " + "  ".join(f"{k}:{v:.2f}" for k, v in evals[-6:]))
        if decl is not None:
            alertes.append(f"PF sur 40 trades < {SEUIL_PF40} deux fois de suite (au trade {decl})")
    else:
        notes.append(f"PF glissant evalue a partir de {FENETRE_PF} trades")

    for m in notes:
        print("  note :", m)
    print("VERDICT :", "ARRETER ET ENQUETER -> " + " ; ".join(alertes) if alertes else "rien a signaler")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"trades": n, "drawdown_%": dd, "p99_%": p99, "somme_R": sum(R), "alertes": alertes,
                       "notes": notes, "incubation_atteinte": incub}, f, ensure_ascii=False, indent=2)
    return 1 if alertes else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nom in ("calibrer", "suivi"):
        p = sub.add_parser(nom)
        p.add_argument("--reference", default=REF_DEFAUT, help="trades de reference (t_out, r, rw_bp, net_bp, sigma)")
        p.add_argument("--debut", default=DEBUT_DEFAUT)
        p.add_argument("--fin", default=FIN_DEFAUT)
        p.add_argument("--graine", type=int, default=42)
        p.add_argument("--json", default=None)
    c = sub.choices["calibrer"]
    c.add_argument("--sims", type=int, default=10000)
    s = sub.choices["suivi"]
    s.add_argument("--trades", required=True, help="export de l'EA (dossier commun de MT5)")
    s.add_argument("--journal", default=None, help="journal de decisions de l'EA (meme dossier)")
    s.add_argument("--risque", type=float, required=True, help="risque par trade du profil, en %%")
    s.add_argument("--depot", type=float, required=True, help="capital au debut du suivi")
    s.add_argument("--contrat", type=float, default=100000.0, help="taille du contrat (EURUSD : 100 000)")
    s.add_argument("--sims", type=int, default=4000)
    a = ap.parse_args()
    return calibrer(a) if a.cmd == "calibrer" else suivi(a)


if __name__ == "__main__":
    sys.exit(main())
