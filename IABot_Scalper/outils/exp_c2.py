#!/usr/bin/env python3
"""exp_c2.py - cycles 2 et 3 : le W du dollar autour du benchmark europeen, regles figees AVANT tout test dans
docs/prereg_cycle2.json (addendum 2) et docs/prereg_cycle3.json (addendum 3) ; docs/PREREG.md prime en cas d'ecart.

Usage :
  python3 exp_c2.py [--spec docs/prereg_cycleN.json] [--essais N] [--no-journal] [--sortie DOSSIER]
      periode de developpement seulement (< 2025-12-01) : variantes eligibles, diagnostics, portes, selection
      (cycle 3 : si rien ne passe, candidat a livrer NON VALIDE = DSR le plus eleve parmi C6-C10).
  python3 exp_c2.py --spec ... --holdout VARIANTE --confirmer-holdout
      UNE SEULE FOIS, a la fin, avec la variante retenue ou livree : refuse si un resultat de holdout existe deja
      dans n'importe quel dossier reports/*/.
Sorties : spec["sortie"] (defaut reports/c2) : trades par variante, resume.json, resume.md ; lignes dans
docs/JOURNAL_ESSAIS.md.
"""
import argparse
import itertools
import json
import math
import os
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt  # noqa: E402
import calendrier  # noqa: E402
import data  # noqa: E402
import fx  # noqa: E402
import strat_fix as sf  # noqa: E402
import strat_window as sw  # noqa: E402
import validation as V  # noqa: E402
import wf  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SPEC_PATH = os.path.join(ROOT, "docs", "prereg_cycle2.json")
OUT = os.path.join(ROOT, "reports", "c2")      # remplace dans main() par spec["sortie"] ou --sortie
YEAR = 365.25 * 86400
DEPOT = 5000.0
# references publiees (KMW 2024, Table VI), pb par fenetre, sens EURUSD, selon la longueur de la jambe S
# (S30 regime 14:15 = 13:45-14:00 + 14:00-14:15 ; S30 regime 14:00 : 13:30-13:45 non publie -> None)
KMW = {15: {"P_ancien": {"S": -0.89, "L": 0.96}, "P_nouveau": {"S": -1.33, "L": 1.04}},
       30: {"P_ancien": {"S": -1.50, "L": 0.96}, "P_nouveau": {"S": None, "L": 1.04}}}


def cycle_of(spec):
    return int(spec.get("cycle", 2))


def tag(spec, x):
    return f"c{cycle_of(spec)}_{x}"


def n_essais(spec):
    return int(spec.get("essais_avant", spec.get("essais_avant_cycle2", 0))) + \
        int(spec.get("essais_prevus", spec.get("essais_cycle2_prevus", 0)))


def params_text(spec, legs):
    if "L_par_jambe" not in spec:
        return (f"jambes {'+'.join(legs)} ; L {spec['L']} ; k {spec['k']} ; ancre 14:15 -> 14:00 au 2016-07-01 ; "
                f"couts x1")
    lt = "+".join(f"{leg}{sf.leg_length(leg, spec)}" if leg in ("S", "L") else leg for leg in legs)
    return f"jambes {lt} ; k {spec['k']} ; ancre 14:15 -> 14:00 au 2016-07-01 ; pas d'ordre a 08:30 NY ; couts x1"


def neighbour_grid(spec, vid):
    """Voisins du centre (hors centre) : cycle 2 = L commun aux jambes x k ; cycle 3 = grille par variante."""
    vz = spec["voisinage"]
    k0 = float(spec["k"])
    out = []
    if "par_variante" in vz:
        g = vz["par_variante"][vid]
        legs = [x for x in ("S", "L") if x in g]
        center = {leg: sf.leg_length(leg, spec) for leg in legs}
        for combo in itertools.product(*[g[leg] for leg in legs], g["k"]):
            Ls = {leg: int(x) for leg, x in zip(legs, combo[:-1])}
            k = float(combo[-1])
            if Ls == center and abs(k - k0) < 1e-9:
                continue
            out.append({"L": Ls, "k": k})
        return out
    for L in vz["L"]:
        for k in vz["k"]:
            if int(L) == int(spec["L"]) and abs(float(k) - k0) < 1e-9:
                continue
            out.append({"L": int(L), "k": float(k)})
    return out


def holdout_already_touched():
    """Dossier reports/* qui contient deja un resultat de holdout (None sinon)."""
    base = os.path.join(ROOT, "reports")
    for dn in sorted(os.listdir(base)):
        p = os.path.join(base, dn)
        if os.path.isdir(p) and any(fn.startswith("holdout_") for fn in os.listdir(p)):
            return p
    return None


# ----------------------------------------------------------------------------------------------- outils
def subset(tr, t0, t1):
    m = (tr["t_in"] >= t0) & (tr["t_in"] < t1)
    return {k: v[m] for k, v in tr.items()}


def per(spec, name):
    a, b = spec["periodes"][name]
    return data.ts(a), data.ts(b)


def rnd(x, n=4):
    if x is None:
        return None
    x = float(x)
    return None if not math.isfinite(x) else round(x, n)


def stats_block(tr):
    """Statistiques en R (bt.stats) + moyennes en points de base par jambe."""
    s = bt.stats(tr["r"], tr["t_out"]) if len(tr["r"]) else {"n": 0}
    for leg in sorted(set(tr["leg"].tolist())):
        m = tr["leg"] == leg
        if m.sum():
            s[f"{leg}_n"] = int(m.sum())
            s[f"{leg}_rw_bp"] = rnd(np.nanmean(tr["rw_bp"][m]), 3)
            s[f"{leg}_gross_bp"] = rnd(np.mean(tr["gross_bp"][m]), 3)
            s[f"{leg}_net_bp"] = rnd(np.mean(tr["net_bp"][m]), 3)
            s[f"{leg}_expR"] = rnd(np.mean(tr["r"][m]), 4)
    if len(tr["r"]):
        s["stops_pct"] = round(float(np.mean(tr["code"] == 0)) * 100, 2)
    return s


def daily_t(tr):
    """t-stat des sommes journalieres de R (jour local d'entree)."""
    if len(tr["r"]) < 3:
        return float("nan")
    g = pd.Series(tr["r"]).groupby(tr["day"]).sum().to_numpy()
    sd = g.std(ddof=1)
    return float(g.mean() / sd * math.sqrt(len(g))) if sd > 0 else float("nan")


def sharpe_annual(tr, risk_pct):
    if len(tr["r"]) < 3:
        return float("nan")
    g = pd.Series(tr["r"] * risk_pct / 100.0).groupby(tr["day"]).sum().to_numpy()
    sd = g.std(ddof=1)
    return float(g.mean() / sd * math.sqrt(252)) if sd > 0 else float("nan")


def wf_fixed(tr, start_is, end, flat_after_negative_is=False):
    """Walk-forward d'une regle sans parametre : IS 24 mois / OOS 6 mois / pas 6 mois, regle figee partout.
    Rend (detail, wfe, part de fenetres OOS positives, trades OOS retenus)."""
    wins = wf.windows(data.ts(start_is), data.ts(end), 24, 6, 6)
    rows, keep = [], np.zeros(len(tr["r"]), bool)
    for is0, is1, o0, o1 in wins:
        m_is = (tr["t_in"] >= is0) & (tr["t_in"] < is1)
        m_o = (tr["t_in"] >= o0) & (tr["t_in"] < o1)
        r_an_is = float(tr["r"][m_is].sum()) / ((is1 - is0) / YEAR)
        flat = flat_after_negative_is and r_an_is <= 0.0
        if not flat:
            keep |= m_o
        r_an_oos = 0.0 if flat else float(tr["r"][m_o].sum()) / max((o1 - o0) / YEAR, 1e-9)
        rows.append(dict(is0=str(pd.Timestamp(is0, unit="s").date()), oos0=str(pd.Timestamp(o0, unit="s").date()),
                         oos1=str(pd.Timestamp(o1, unit="s").date()), n_is=int(m_is.sum()),
                         R_an_is=round(r_an_is, 2), a_plat=flat, n_oos=0 if flat else int(m_o.sum()),
                         R_an_oos=round(r_an_oos, 2)))
    det = pd.DataFrame(rows)
    s_is = det["R_an_is"].sum() if len(det) else 0.0
    wfe = float(det["R_an_oos"].sum() / s_is) if s_is > 0 else float("nan")
    share = float((det["R_an_oos"] > 0).mean()) if len(det) else float("nan")
    return det, wfe, share, {k: v[keep] for k, v in tr.items()}


def money(tr, risk_pct):
    """Trades en R -> liste au format de validation.py (risque fixe en %, interets composes) + rendements."""
    order = np.argsort(tr["t_out"], kind="stable")
    eq, trades = DEPOT, []
    for i in order:
        p = float(tr["r"][i]) * risk_pct / 100.0 * eq
        trades.append({"t": datetime.fromtimestamp(int(tr["t_out"][i]), tz=timezone.utc).replace(tzinfo=None),
                       "pnl": p, "vol": 0.0, "comm": 0.0})
        eq += p
    return trades


def validation_block(tr, risk_pct, essais, sims, skip, seuil, csv_path=None):
    trades = money(tr, risk_pct)
    if csv_path:
        pd.DataFrame({"close_time": [x["t"].strftime("%Y.%m.%d %H:%M:%S") for x in trades], "direction": 0,
                      "volume": 0.0, "gross_pnl": [round(x["pnl"], 2) for x in trades], "commission": 0.0,
                      "swap": 0.0, "net_pnl": [round(x["pnl"], 2) for x in trades]}).to_csv(csv_path, index=False)
    rets = V.rendements(trades, DEPOT)
    s = V.statistiques(trades, rets)
    sk, ku = V.moments(rets)
    s["skew"], s["kurtosis"] = sk, ku
    s["dsr"] = V.dsr(s["sharpe_par_trade"], len(rets), essais, None, sk, ku)
    mc = V.monte_carlo(rets, sims, skip, seuil)
    return {k: rnd(v, 4) if isinstance(v, float) else v for k, v in s.items()}, \
           {k: rnd(v, 3) for k, v in mc.items()}, rets


def mc_dd_quantile(rets, n, q=0.95, sims=10000, seed=7, bloc=1):
    """Quantile du drawdown max d'un echantillon bootstrap de n trades tires dans rets (bande du holdout).
    bloc > 1 : bootstrap circulaire par blocs de 'bloc' trades consecutifs (rets dans l'ordre des dates). Le verdict
    du holdout (reports/c2/holdout_C6.json) a ete rendu avec bloc = 1 ; la bande par blocs de 60 trades est donnee
    dans docs/VALIDATION.md (section 7) et reports/revue/."""
    rng = np.random.default_rng(seed)
    rets = np.asarray(rets, float)
    out = np.empty(sims)
    for i in range(sims):
        if bloc <= 1:
            x = rets[rng.integers(0, len(rets), n)]
        else:
            k = -(-n // bloc)
            idx = (rng.integers(0, len(rets), k)[:, None] + np.arange(bloc)[None, :]) % len(rets)
            x = rets[idx.ravel()[:n]]
        eq = np.cumprod(1.0 + x)
        peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
        out[i] = float(np.max(1.0 - eq / peak)) if n else 0.0
    return float(np.quantile(out, q)) * 100.0


def max_dd_pct(rets):
    return V.max_dd(list(rets)) * 100.0


def mismatch_mask(tr):
    """Jours de decalage des heures d'ete US/UE (ecart Francfort - New York different de 6 h a l'entree)."""
    gap = sw.zone_offset("frankfurt", tr["t_in"]) - sw.zone_offset("ny", tr["t_in"])
    return gap != 6 * 3600


def month_end_mask(days):
    """Dernier jour ouvre (lundi-vendredi) du mois, jour local."""
    days = np.asarray(days, np.int64)
    dt = days.astype("datetime64[D]")
    nxt = days + 1
    wd = (nxt + 3) % 7
    nxt = np.where(wd == 5, nxt + 2, np.where(wd == 6, nxt + 1, nxt))
    return dt.astype("datetime64[M]") != nxt.astype("datetime64[D]").astype("datetime64[M]")


def breakdown(tr):
    """Rapports sans porte : annee, jour de semaine, tercile de sigma, semaines de decalage, fins de mois."""
    out = {}
    if not len(tr["r"]):
        return out
    yr = pd.to_datetime(tr["t_in"], unit="s").year
    out["par_annee"] = {int(y): stats_block(subset_mask(tr, yr == y)) for y in sorted(set(yr))}
    wd = (tr["day"] + 3) % 7
    out["par_jour"] = {["lun", "mar", "mer", "jeu", "ven"][w]: stats_block(subset_mask(tr, wd == w)) for w in range(5)}
    q = np.quantile(tr["sigma"], [1 / 3, 2 / 3])
    terc = np.digitize(tr["sigma"], q)
    out["par_tercile_sigma"] = {["bas", "moyen", "haut"][i]: stats_block(subset_mask(tr, terc == i)) for i in range(3)}
    mm = mismatch_mask(tr)
    out["hors_decalage_ete"] = stats_block(subset_mask(tr, ~mm))
    out["semaines_decalage_ete"] = stats_block(subset_mask(tr, mm))
    me = month_end_mask(tr["day"])
    out["fins_de_mois"] = stats_block(subset_mask(tr, me))
    out["hors_fins_de_mois"] = stats_block(subset_mask(tr, ~me))
    return out


def subset_mask(tr, m):
    return {k: v[m] for k, v in tr.items()}


def save_trades(tr, path):
    pd.DataFrame({"t_in": tr["t_in"], "t_out": tr["t_out"], "leg": tr["leg"], "r": np.round(tr["r"], 6),
                  "gross_bp": np.round(tr["gross_bp"], 4), "net_bp": np.round(tr["net_bp"], 4),
                  "rw_bp": np.round(tr["rw_bp"], 4), "code": tr["code"], "sigma": tr["sigma"],
                  "dist": tr["dist"]}).to_csv(path, index=False)


def journal_line(tag, famille, sym, params, period, s, indep, remark):
    return (f"| {time.strftime('%Y-%m-%d')} | {tag} | {famille} | {sym}_OANDA | {params} | {period} | {s.get('n', 0)} | "
            f"{s.get('pf', '-')} | {s.get('sr', '-')} | {indep} | {remark} |\n")


# ----------------------------------------------------------------------------------------------- developpement
def run_dev(a, spec):
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    rule, crel = spec["couts"]["spread_rule"], float(spec["couts"]["commission_rel"])
    end = spec["donnees"]["fin_dev"]
    excl = calendrier.excluded_days(2000, 2027)
    P = {name: per(spec, name) for name in spec["periodes"]}
    po0, po1 = P["P_oos"]
    g = spec["portes"]
    essais = a.essais or n_essais(spec)
    risk = float(g["risque_mc_pct"])

    cache = {}

    def dataset(sym, mult=1.0, fixed_bp=None):
        key = (sym, mult, fixed_bp)
        if key not in cache:
            cache[key] = fx.load_fx(sym, end, rule, crel, cost_mult=mult, fixed_bp=fixed_bp)
        return cache[key]

    def run(vid, sym=None, mult=1.0, fixed_bp=None, **kw):
        v = spec["variantes"][vid]
        sym = sym or v["sym"]
        d, cost = dataset(sym, mult, fixed_bp)
        return sf.variant_trades(d, cost, v["jambes"], spec, sym, excl=excl,
                                 inverted=bool(v.get("ancres_inversees", False)), **kw)

    res = {"spec": os.path.relpath(SPEC_PATH, ROOT), "essais_N": essais, "variantes": {}, "diagnostics": {}}
    journal = []
    eligible = [k for k, v in spec["variantes"].items() if v.get("eligible")]

    # ---- variantes eligibles : statistiques, portes
    for vid in eligible:
        v = spec["variantes"][vid]
        tr = run(vid)
        save_trades(tr, os.path.join(OUT, f"{vid}_trades.csv"))
        blk = {"periodes": {name: stats_block(subset(tr, *P[name])) for name in P}}
        oos = subset(tr, po0, po1)
        s = blk["periodes"]["P_oos"]
        det, wfe, share, _ = wf_fixed(tr, spec["wf"]["debut_is_decisif"], end)
        det.to_csv(os.path.join(OUT, f"{vid}_wf_decisif.csv"), index=False)
        det_c, wfe_c, share_c, _ = wf_fixed(tr, spec["wf"]["debut_is_complet"], end)
        det_c.to_csv(os.path.join(OUT, f"{vid}_wf_complet.csv"), index=False)
        vs, mc, rets = validation_block(oos, risk, essais, int(g["sims"]), float(g["skip"]), float(g["dd_mc_p95_max"]),
                                        csv_path=os.path.join(OUT, f"{vid}_P_oos_validation.csv"))
        # stress des couts
        s_stress = stats_block(subset(run(vid, mult=float(spec["couts"]["stress"])), po0, po1))
        # voisinage
        nb = []
        for x in neighbour_grid(spec, vid):
            sn = stats_block(subset(run(vid, L=x["L"], k=x["k"]), po0, po1))
            nb.append({"L": x["L"], "k": x["k"], "n": sn.get("n"), "expR": sn.get("expR"), "pf": sn.get("pf"),
                       "t": sn.get("t")})
        nb_pos = float(np.mean([x["expR"] is not None and x["expR"] > 0 for x in nb])) if nb else float("nan")
        t_day = daily_t(oos)
        sh_an = sharpe_annual(oos, risk)
        portes = {
            "1_trades": s.get("n", 0) >= g["trades_min"],
            "2_pf": s.get("pf", 0) >= g["pf_min"],
            "3_t": s.get("expR", -1) > 0 and s.get("t", 0) >= g["t_min"]
                   and (len(v["jambes"]) < 2 or (t_day == t_day and t_day >= g["t_journalier_min_C8"])),
            "4_dsr": vs.get("dsr") is not None and vs["dsr"] >= g["dsr_min"],
            "5_wfe": wfe == wfe and wfe >= g["wfe_min"],
            "6_fenetres": share == share and share >= g["fenetres_pos_min"],
            "7_dd_mc": mc["dd_p95_%"] <= g["dd_mc_p95_max"],
            "8_couts_x1.5": s_stress.get("pf", 0) >= g["pf_stress_min"],
            "9_voisinage": nb_pos == nb_pos and nb_pos >= spec["voisinage"]["part_min"],
            "10_pas_d_alarme": not (s.get("pf", 0) > g["alarme_pf"] or (sh_an == sh_an and sh_an > g["alarme_sharpe_an"])),
            "11_complet_positif": blk["periodes"]["P_complet"].get("expR", -1) > g["complet_esperance_min"],
        }
        portes = {key: bool(ok) for key, ok in portes.items()}        # numpy.bool_ -> bool (JSON)
        blk.update({"wf_decisif": {"wfe": rnd(wfe, 3), "fenetres_pos": rnd(share, 3), "n_fenetres": len(det)},
                    "wf_complet_info": {"wfe": rnd(wfe_c, 3), "fenetres_pos": rnd(share_c, 3), "n_fenetres": len(det_c)},
                    "validation_P_oos": vs, "monte_carlo_P_oos": mc, "couts_x1.5_P_oos": s_stress,
                    "voisins": nb, "voisins_part_pos": rnd(nb_pos, 3), "t_journalier_P_oos": rnd(t_day, 2),
                    "sharpe_annualise_P_oos": rnd(sh_an, 2), "portes": portes, "passe": all(portes.values()),
                    "rapports_P_oos": breakdown(oos), "rapports_P_complet": breakdown(subset(tr, *P["P_complet"]))})
        # rapports sans porte : cout fixe de 1 pb, execution retardee d'une minute
        blk["cout_fixe_1pb_P_oos"] = stats_block(subset(run(vid, fixed_bp=float(spec["couts"]["fixe_bp"])), po0, po1))
        blk["retard_1min_P_oos"] = stats_block(subset(run(vid, shift=1), po0, po1))
        res["variantes"][vid] = blk
        pc = blk["periodes"]["P_complet"]
        journal.append(journal_line(
            tag(spec, vid), v["famille"], v["sym"], params_text(spec, v["jambes"]), "P_oos 2020-01 -> 2025-11", s,
            "oui (compte 1)",
            f"t {s.get('t')} ; esp {s.get('expR')}R ; DSR {vs.get('dsr')} (N={essais}) ; WFE {rnd(wfe, 2)} ; "
            f"fenetres+ {rnd(share, 2)} ; MC DD p95 {mc['dd_p95_%']}% ; PF couts x1.5 {s_stress.get('pf')} ; "
            f"voisins+ {rnd(nb_pos, 2)} ; P_complet n {pc.get('n')} PF {pc.get('pf')} t {pc.get('t')} ; "
            f"portes {'OK' if blk['passe'] else 'ECHEC ' + ','.join(k for k, ok in portes.items() if not ok)}"))
        journal.append(journal_line(tag(spec, f"{vid}_stress"), v["famille"] + " (couts x1.5, 1 pb fixe, retard 1 "
                                    f"min, {len(nb)} voisins)", v["sym"], "memes regles", "P_oos", s_stress,
                                    "non (meme strategie : couts, execution ou voisinage)",
                                    f"PF x1.5 {s_stress.get('pf')} ; 1 pb {blk['cout_fixe_1pb_P_oos'].get('pf')} ; "
                                    f"retard {blk['retard_1min_P_oos'].get('pf')} ; voisins+ {rnd(nb_pos, 2)}"))
        print(f"[{vid}] P_oos n={s.get('n')} pf={s.get('pf')} exp={s.get('expR')} t={s.get('t')} | "
              f"P_complet pf={pc.get('pf')} t={pc.get('t')} | passe={blk['passe']}", flush=True)

    # ---- selection
    passing = [vid for vid in eligible if res["variantes"][vid]["passe"]]
    sel = None
    if passing:
        best = max(res["variantes"][vid]["periodes"]["P_oos"]["t"] for vid in passing)
        tied = [vid for vid in passing if res["variantes"][vid]["periodes"]["P_oos"]["t"] >= best - 0.01]
        # egalite -> la variante a deux jambes (C8 au cycle 2, C10 au cycle 3), sinon la premiere eligible
        sel = max(tied, key=lambda x: (len(spec["variantes"][x]["jambes"]), -eligible.index(x)))
    res["selection"] = sel
    res["passent"] = passing

    # ---- diagnostics
    for vid, v in spec["variantes"].items():
        if v.get("eligible") or vid == "D6":
            continue
        tr = run(vid)
        save_trades(tr, os.path.join(OUT, f"{vid}_trades.csv"))
        blk = {"periodes": {name: stats_block(subset(tr, *P[name])) for name in P}}
        res["diagnostics"][vid] = blk
        s = blk["periodes"]["P_oos"]
        pc = blk["periodes"]["P_complet"]
        journal.append(journal_line(tag(spec, vid), v["famille"], v["sym"], f"jambes {'+'.join(v['jambes'])} ; L "
                                    f"{spec['L']} ; k {spec['k']}" + (" ; ancres inversees" if v.get("ancres_inversees")
                                                                     else ""),
                                    "P_oos 2020-01 -> 2025-11", s,
                                    "oui (compte 2 : deux demi-experiences)" if vid == "D5" else "oui (compte 1)",
                                    f"diagnostic non eligible ; t {s.get('t')} ; P_complet n {pc.get('n')} PF "
                                    f"{pc.get('pf')} t {pc.get('t')}"))
        print(f"[{vid}] P_oos n={s.get('n')} pf={s.get('pf')} t={s.get('t')} | P_complet pf={pc.get('pf')} "
              f"t={pc.get('t')}", flush=True)
    two = [vid for vid in eligible if {"S", "L"} <= set(spec["variantes"][vid]["jambes"])]
    if "D6" in spec["variantes"]:
        base6 = sel or (two[0] if two else eligible[0])
        tr6 = run(base6)
        det6, wfe6, share6, kept6 = wf_fixed(tr6, spec["wf"]["debut_is_decisif"], end, flat_after_negative_is=True)
        det6c, _, share6c, kept6c = wf_fixed(tr6, spec["wf"]["debut_is_complet"], end, flat_after_negative_is=True)
        s6 = stats_block(subset(kept6, po0, po1))
        res["diagnostics"]["D6"] = {"base": base6, "P_oos": s6, "fenetres_pos": rnd(share6, 3),
                                    "P_complet": stats_block(subset(kept6c, *P["P_complet"])),
                                    "fenetres_pos_complet": rnd(share6c, 3)}
        journal.append(journal_line(tag(spec, "D6"), spec["variantes"]["D6"]["famille"], "EURUSD", f"base {base6}",
                                    "P_oos 2020-01 -> 2025-11", s6, "oui (compte 1)",
                                    f"diagnostic non eligible ; t {s6.get('t')}"))

    # ---- controle de reproduction (rendement de fenetre brut, sens de la jambe -> sens EURUSD)
    rep = {}
    if two:
        ref = KMW.get(sf.leg_length("S", spec), {})
        tr_rep = run(two[0])
        for name in ("P_ancien", "P_nouveau", "P_oos"):
            trc = subset(tr_rep, *P[name])
            row = {}
            for leg in ("S", "L"):
                m = trc["leg"] == leg
                # rw_bp est dans le sens de la jambe ; sens EURUSD = - sens dollar (S vend l'EURUSD)
                sign = -1.0 if leg == "S" else 1.0
                row[leg] = {"n": int(m.sum()), "fenetre_eurusd_bp": rnd(sign * np.nanmean(trc["rw_bp"][m]), 3),
                            "kmw_bp": ref.get(name, {}).get(leg)}
            rep[name] = row
        res["reproduction_base"] = two[0]
    res["reproduction"] = rep

    # ---- cycle 3 : si rien ne passe, candidat livre NON VALIDE = DSR le plus eleve (meme N) parmi C6-C10
    liv = spec.get("livraison_si_echec")
    if liv and not passing:
        res["livraison"] = delivery_if_failure(spec, res, essais, liv)
    res["duree_s"] = round(time.time() - t0)

    with open(os.path.join(OUT, "resume.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    write_markdown(res, spec)
    if not a.no_journal:
        with open(os.path.join(ROOT, "docs", "JOURNAL_ESSAIS.md"), "a", encoding="utf-8") as f:
            f.writelines(journal)
    print(f"selection : {sel} ; variantes qui passent : {passing} ; {res['duree_s']} s", flush=True)


def delivery_if_failure(spec, res, essais, liv):
    """DSR sur P_oos de chaque candidat (trades sauvegardes de son cycle), recalcule avec le meme N."""
    g = spec["portes"]
    risk = float(g["risque_mc_pct"])
    po0, po1 = per(spec, "P_oos")
    prev_dir = os.path.join(ROOT, os.path.dirname(liv["resume_cycle2"]))
    rows = {}
    for vid in liv["candidats"]:
        src = os.path.join(OUT if vid in res["variantes"] else prev_dir, f"{vid}_trades.csv")
        df = pd.read_csv(src)
        df = df[(df["t_in"] >= po0) & (df["t_in"] < po1)]
        tr = {"r": df["r"].to_numpy(float), "t_out": df["t_out"].to_numpy(np.int64)}
        vs, mc, _ = validation_block(tr, risk, essais, int(g["sims"]), float(g["skip"]), float(g["dd_mc_p95_max"]))
        rows[vid] = {"source": os.path.relpath(src, ROOT), "n": vs.get("trades"), "pf": vs.get("profit_factor"),
                     "t": vs.get("t_stat"), "sharpe_par_trade": vs.get("sharpe_par_trade"), "dsr": vs.get("dsr"),
                     "dd_mc_p95_%": mc.get("dd_p95_%")}
    best = max(rows, key=lambda x: -1.0 if rows[x]["dsr"] is None else rows[x]["dsr"])
    spec_best = res["spec"] if best in res["variantes"] else "docs/prereg_cycle2.json"
    return {"essais_N": essais, "candidats": rows, "candidat_livre": best, "spec_du_candidat": spec_best,
            "verdict": liv.get("verdict", "NON VALIDE"), "holdout": liv.get("holdout")}


def write_markdown(res, spec):
    lines = [f"# Cycle {cycle_of(spec)} - resume genere par outils/exp_c2.py", "",
             f"N (essais pour le DSR) = {res['essais_N']} ; selection : {res['selection']}", "",
             "| Variante | Periode | Trades | Reussite % | PF | Esp. R | t | Gain moyen R | Perte moyenne R | DD (R) |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for vid, blk in list(res["variantes"].items()) + list(res["diagnostics"].items()):
        for name, s in blk.get("periodes", {}).items():
            lines.append(f"| {vid} | {name} | {s.get('n', 0)} | {s.get('win', '-')} | {s.get('pf', '-')} | "
                         f"{s.get('expR', '-')} | {s.get('t', '-')} | {s.get('avg_win', '-')} | "
                         f"{s.get('avg_loss', '-')} | {s.get('ddR', '-')} |")
    lines += ["", "## Portes (P_oos)", ""]
    for vid, blk in res["variantes"].items():
        lines.append(f"- {vid} : " + ", ".join(f"{k} {'OK' if ok else 'ECHEC'}" for k, ok in blk["portes"].items()))
    lines += ["", "## Reproduction (rendement brut de la fenetre, pb, sens EURUSD)", ""]
    for name, row in res["reproduction"].items():
        lines.append(f"- {name} : " + " ; ".join(f"{leg} {v['fenetre_eurusd_bp']} (KMW {v['kmw_bp']}, n {v['n']})"
                                                 for leg, v in row.items()))
    if res.get("livraison"):
        lv = res["livraison"]
        lines += ["", f"## Livraison si echec (N = {lv['essais_N']})", ""]
        for vid, r in lv["candidats"].items():
            lines.append(f"- {vid} : n {r['n']} ; PF {r['pf']} ; t {r['t']} ; DSR {r['dsr']} ; MC DD p95 "
                         f"{r['dd_mc_p95_%']}%")
        lines.append(f"- candidat livre : {lv['candidat_livre']} ({lv['spec_du_candidat']}) - {lv['verdict']}")
    with open(os.path.join(OUT, "resume.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ----------------------------------------------------------------------------------------------- holdout
def run_holdout(a, spec):
    vid = a.holdout
    path = os.path.join(OUT, f"holdout_{vid}.json")
    touched = holdout_already_touched()
    if touched:
        raise SystemExit(f"refus : un resultat de holdout existe deja dans {touched} (le holdout ne se touche "
                         "qu'une fois)")
    if not a.confirmer_holdout:
        raise SystemExit("refus : ajouter --confirmer-holdout (une seule fois, variante finale)")
    v = spec["variantes"][vid]
    rule, crel = spec["couts"]["spread_rule"], float(spec["couts"]["commission_rel"])
    h0, h1 = spec["donnees"]["holdout"]
    excl = calendrier.excluded_days(2000, 2027)
    d, cost = fx.load_fx(v["sym"], h1, rule, crel, start="2025-09-01", allow_holdout=True)
    tr = sf.variant_trades(d, cost, v["jambes"], spec, v["sym"], excl=excl)
    ho = subset(tr, data.ts(h0), data.ts(h1))
    after = subset(ho, data.ts(spec["donnees"]["sous_bilan_holdout_apres"]), data.ts(h1))
    risk = float(spec["portes"]["risque_mc_pct"])
    oos = pd.read_csv(os.path.join(OUT, f"{vid}_trades.csv"))
    p0, p1 = per(spec, "P_oos")
    r_oos = oos["r"][(oos["t_in"] >= p0) & (oos["t_in"] < p1)].to_numpy(float) * risk / 100.0
    rets = ho["r"] * risk / 100.0
    band = mc_dd_quantile(r_oos, len(rets), 0.95)
    s = stats_block(ho)
    dd = max_dd_pct(rets[np.argsort(ho["t_out"])]) if len(rets) else 0.0
    out = {"variante": vid, "holdout": [h0, h1], "stats": s, "dd_pct_risque_0.5": rnd(dd, 2),
           "bande_dd_p95_pct": rnd(band, 2), "apres_2026_07_01": stats_block(after),
           "portes": {"pf": bool(s.get("pf", 0) >= spec["holdout_portes"]["pf_min"]), "dd_dans_bande": bool(dd <= band)}}
    out["passe"] = all(out["portes"].values())
    save_trades(ho, os.path.join(OUT, f"holdout_{vid}_trades.csv"))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    with open(os.path.join(ROOT, "docs", "JOURNAL_ESSAIS.md"), "a", encoding="utf-8") as f:
        f.write(journal_line(tag(spec, f"holdout_{vid}"), v["famille"], v["sym"], "regles figees",
                             f"holdout {h0} -> {h1}", s,
                             "non (holdout de la variante retenue)",
                             f"PF {s.get('pf')} ; DD {rnd(dd, 2)}% (bande p95 {rnd(band, 2)}%) ; apres 2026-07-01 : "
                             f"n {out['apres_2026_07_01'].get('n')} PF {out['apres_2026_07_01'].get('pf')} ; "
                             f"{'OK' if out['passe'] else 'ECHEC'}"))
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


def main():
    global OUT, SPEC_PATH
    ap = argparse.ArgumentParser()
    ap.add_argument("--essais", type=int, default=None)
    ap.add_argument("--no-journal", action="store_true")
    ap.add_argument("--holdout", default=None)
    ap.add_argument("--confirmer-holdout", action="store_true")
    ap.add_argument("--spec", default=SPEC_PATH)
    ap.add_argument("--sortie", default=None, help="dossier de sortie (defaut : spec['sortie'] ou reports/c2)")
    a = ap.parse_args()
    SPEC_PATH = os.path.abspath(a.spec)
    spec = json.load(open(SPEC_PATH, encoding="utf-8"))
    OUT = os.path.abspath(a.sortie) if a.sortie else os.path.join(ROOT, spec.get("sortie", "reports/c2"))
    os.makedirs(OUT, exist_ok=True)
    if a.holdout:
        run_holdout(a, spec)
    else:
        run_dev(a, spec)


if __name__ == "__main__":
    main()
