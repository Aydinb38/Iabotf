#!/usr/bin/env python3
"""Test final unique sur la période de réserve — protocole de docs/nas100/JOURNAL_ESSAIS.md §4.

Trois modes :
  holdout.py --puissance                  ce que le test peut détecter (calculé sur la période de décision seulement)
  holdout.py --repetition [--out DOSSIER] répétition générale du script sur 2024-01 -> 2025-06 (période déjà vue)
  holdout.py --unlock-holdout             LE test, une seule fois : 2025-07 -> fin des données

Garde-fous du mode --unlock-holdout :
  * le pré-enregistrement (§4 du journal) doit exister et les fichiers du projet doivent être enregistrés dans git
    (l'empreinte du commit est notée) ;
  * un fichier témoin reports/nas100/holdout_ouverture.json est écrit AVANT tout calcul ; s'il existe déjà, le
    script refuse de tourner une seconde fois ;
  * avant d'afficher quoi que ce soit sur la période de réserve, le script vérifie que les fenêtres de décision
    (2019-01 -> 2025-06) recalculées avec l'historique prolongé sont identiques à celles du rapport déjà publié
    (reports/nas100/wf_hist.json) : la procédure est donc bien la même, et le passé ne dépend pas du futur.

Résultat principal : poursuite de la marche avant de wf.py, sans aucune modification (apprentissage 24 mois, test
6 mois, même grille, même critère), coût « hist ». Les analyses secondaires sont descriptives.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import numpy as np
import pandas as pd
from nasdata import ROOT, HOLDOUT_START
from engine import load_prep
from wf import simulate_all, walk, V1, GRID, sharpe, daily_R
from robust import st, show, stitch, sim_set

G0 = pd.Timestamp("2019-01-01")            # début de la période de décision
RISK = 0.5                                 # % du capital risqué par trade dans le compte simulé
DEPOT = 10000.0
PF_MIN = 1.10                              # critère principal : facteur de profit minimal sur la période de réserve
PF_ECHEC = 1.00                            # en dessous : échec
BOOT = 10000
SEED = 20261215
REPORTS = os.path.join(ROOT, "reports", "nas100")
MARK = os.path.join(REPORTS, "holdout_ouverture.json")
JOURNAL = os.path.join(ROOT, "docs", "nas100", "JOURNAL_ESSAIS.md")
SUIVIS = ["tools/nas100", "docs/nas100", "MQL5/Experts/IABot/IABot_NAS100.mq5", "tools/mql5emu"]


def account(trades, risk_pct=RISK, depot=DEPOT):
    """Compte simulé : chaque trade risque risk_pct % des capitaux courants. Renvoie (capital final, repli maximal en %)."""
    t = trades.sort_values(["date", "t_in"])
    path = np.concatenate([[depot], depot * np.cumprod(1.0 + t.R.values * risk_pct / 100.0)])
    peak = np.maximum.accumulate(path)
    return float(path[-1]), float(100.0 * ((peak - path) / peak).max())


def dd_band(R_src, n, risk_pct=RISK, sims=BOOT, seed=SEED):
    """Repli maximal attendu sur n trades tirés avec remise dans R_src : médiane, 95e et 99e centiles (en %)."""
    rng = np.random.default_rng(seed)
    r = np.asarray(R_src)[rng.integers(0, len(R_src), size=(sims, n))] * risk_pct / 100.0
    path = np.concatenate([np.ones((sims, 1)), np.cumprod(1.0 + r, axis=1)], axis=1)
    peak = np.maximum.accumulate(path, axis=1)
    dd = 100.0 * ((peak - path) / peak).max(axis=1)
    return [float(x) for x in np.quantile(dd, [0.5, 0.95, 0.99])]


def pf_of(r):
    r = np.asarray(r)
    return float(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-12))


def power(ret_src, n, sims=BOOT, seed=SEED):
    """Probabilité d'atteindre les seuils du protocole sur n trades : avantage identique à la période de décision
    (tirage avec remise), ou aucun avantage (mêmes rendements recentrés sur zéro)."""
    rng = np.random.default_rng(seed)
    src = np.asarray(ret_src)
    out = {}
    for name, x in (("avantage_identique", src), ("demi_avantage", src - 0.5 * src.mean()), ("aucun_avantage", src - src.mean())):
        d = x[rng.integers(0, len(x), size=(sims, n))]
        gp = np.where(d > 0, d, 0.0).sum(axis=1)
        gl = -np.where(d < 0, d, 0.0).sum(axis=1)
        pf = gp / np.maximum(gl, 1e-12)
        out[name] = dict(p_pf_ge_1_10=float((pf >= PF_MIN).mean()), p_pf_lt_1_00=float((pf < PF_ECHEC).mean()),
                         pf_median=float(np.median(pf)), pf_q05=float(np.quantile(pf, 0.05)), pf_q95=float(np.quantile(pf, 0.95)))
    return out


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True).stdout.strip()


def sha(path):
    with open(os.path.join(ROOT, path), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def guards():
    if not os.path.exists(JOURNAL) or "\n## 4. Pré-enregistrement" not in open(JOURNAL, encoding="utf-8").read():
        raise SystemExit("refus : le pré-enregistrement (docs/nas100/JOURNAL_ESSAIS.md, section 4) n'existe pas")
    if os.path.exists(MARK):
        raise SystemExit(f"refus : la période de réserve a déjà été ouverte ({MARK}). Elle ne se regarde qu'une fois.")
    dirty = git("status", "--porcelain", "--", *SUIVIS)
    if dirty:
        raise SystemExit("refus : des fichiers du projet ne sont pas enregistrés dans git (le protocole doit être figé avant) :\n" + dirty)
    head = git("rev-parse", "HEAD")
    os.makedirs(REPORTS, exist_ok=True)
    mark = dict(ouverture=time.strftime("%Y-%m-%d %H:%M:%S %z"), commit=head, commande=" ".join(sys.argv),
                empreintes={p: sha(p) for p in ("tools/nas100/holdout.py", "tools/nas100/wf.py", "tools/nas100/engine.py",
                                                "tools/nas100/nasdata.py", "tools/nas100/robust.py",
                                                "MQL5/Experts/IABot/IABot_NAS100.mq5", "docs/nas100/JOURNAL_ESSAIS.md")})
    with open(MARK, "w", encoding="utf-8") as f:
        json.dump(mark, f, ensure_ascii=False, indent=1)
    print(f"témoin d'ouverture écrit : {os.path.relpath(MARK, ROOT)} (commit {head[:10]})")
    return mark


def check_past(tab, start_oos):
    """Les fenêtres antérieures à start_oos doivent être celles du rapport publié avant l'ouverture."""
    ref = json.load(open(os.path.join(REPORTS, "wf_hist.json")))["windows"]
    ref = [w for w in ref if w["oos"] < str(start_oos.date())]
    cur = tab[tab.oos < str(start_oos.date())].to_dict(orient="records")
    if len(ref) != len(cur):
        return False, f"{len(cur)} fenêtres recalculées contre {len(ref)} publiées"
    for a, b in zip(ref, cur):
        same = (a["oos"] == b["oos"] and all(abs(float(a[k]) - float(b[k])) < 1e-12 for k in ("k", "sl", "nlook", "tp", "max_tr"))
                and int(a["n"]) == int(b["n"]) and abs(a["sumR"] - b["sumR"]) < 1e-6)
        if not same:
            return False, f"fenêtre {a['oos']} différente : publiée {a}, recalculée {b}"
    return True, f"{len(ref)} fenêtres antérieures identiques au rapport publié"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unlock-holdout", action="store_true")
    ap.add_argument("--repetition", action="store_true")
    ap.add_argument("--puissance", action="store_true")
    ap.add_argument("--end", default="2026-12-01", help="fin des données (exclue) pour le test réel")
    ap.add_argument("--out", default=None, help="dossier de sortie (répétition) ; le test réel écrit dans reports/nas100")
    a = ap.parse_args()
    if sum([a.unlock_holdout, a.repetition, a.puissance]) != 1:
        raise SystemExit("choisir exactement un mode : --puissance, --repetition ou --unlock-holdout")
    pd.set_option("display.width", 250)

    if a.puissance:
        combos, res, dates = simulate_all("hist", str(HOLDOUT_START.date()), journal=False)
        tab, oos = walk(combos, res, dates, last=str(HOLDOUT_START.date()))
        base = oos[oos.date >= G0]
        print(f"source : {len(base)} trades de la période de décision (FP {pf_of(base.ret.values):.2f})")
        out = {}
        for n in (100, 120, 140, 160, 180, 200, 220):
            pw = power(base.ret.values, n)
            band = dd_band(base.R.values, n)
            out[str(n)] = dict(puissance=pw, repli_median=band[0], repli_p95=band[1], repli_p99=band[2])
            print(f"  {n:3d} trades : P(FP >= {PF_MIN:.2f}) = {100 * pw['avantage_identique']['p_pf_ge_1_10']:.0f} % si l'avantage est intact, "
                  f"{100 * pw['demi_avantage']['p_pf_ge_1_10']:.0f} % s'il est divisé par deux, "
                  f"{100 * pw['aucun_avantage']['p_pf_ge_1_10']:.0f} % s'il n'existe pas ; "
                  f"P(FP < 1) = {100 * pw['avantage_identique']['p_pf_lt_1_00']:.0f} % / {100 * pw['aucun_avantage']['p_pf_lt_1_00']:.0f} % ; "
                  f"repli à {RISK} % de risque : médiane {band[0]:.1f} %, p95 {band[1]:.1f} %, p99 {band[2]:.1f} %")
        if a.out:
            os.makedirs(a.out, exist_ok=True)
            with open(os.path.join(a.out, "holdout_puissance.json"), "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, indent=1)
        return 0

    real = a.unlock_holdout
    if real:
        mark = guards()
        start_oos, end, outdir = HOLDOUT_START, pd.Timestamp(a.end), REPORTS
    else:
        mark = None
        start_oos, end = pd.Timestamp("2024-01-01"), HOLDOUT_START
        outdir = a.out or os.path.join(os.environ.get("TMPDIR", "/tmp"), "holdout_repetition")
        print("RÉPÉTITION GÉNÉRALE sur une période déjà vue : aucune donnée de la période de réserve n'est lue.")
    os.makedirs(outdir, exist_ok=True)
    end_s = str(end.date())

    combos, res, dates = simulate_all("hist", end_s, journal=False, unlock=real)
    tab, oos = walk(combos, res, dates, last=end_s)
    ok, msg = check_past(tab, start_oos)
    print("contrôle de procédure :", msg)
    if not ok:
        raise SystemExit("ARRÊT avant tout affichage du résultat : la marche avant recalculée ne reproduit pas le rapport publié.")

    th = tab[tab.oos >= str(start_oos.date())]
    H = oos[oos.date >= start_oos].copy()                           # trades du test
    D = oos[(oos.date >= G0) & (oos.date < start_oos)]              # piste de décision (source du tirage)
    hd = dates[(dates >= start_oos) & (dates < end)]
    last_day = hd.max() if len(hd) else None
    out = dict(mode="test final" if real else "répétition", periode=[str(start_oos.date()), str(last_day.date()) if last_day is not None else None],
               seances=int(len(hd)), risque_pct=RISK, depot=DEPOT, controle_procedure=msg, ouverture=mark)

    # ------------------------------------------------------------------ résultat principal
    print(f"\n== RÉSULTAT PRINCIPAL : marche avant poursuivie, {start_oos.date()} -> {last_day.date()} ({len(hd)} séances) ==")
    print(th.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    s = st(H, "fenêtres du test")
    dr = daily_R(H, hd)
    final, dd = account(H)
    band = dd_band(D.R.values, max(len(H), 1))
    s.update(sharpe_R=float(sharpe(dr.values)), capital_final=final, rendement_pct=100 * (final / DEPOT - 1), repli_max_pct=dd,
             repli_bande=dict(median=band[0], p95=band[1], p99=band[2]), trades_par_seance=len(H) / max(len(hd), 1))
    print(show(s))
    print(f"  compte simulé {DEPOT:.0f} à {RISK} % de risque par trade : capital final {final:.0f} ({s['rendement_pct']:+.1f} %), "
          f"repli maximal {dd:.1f} % ; bande attendue pour {len(H)} trades : médiane {band[0]:.1f} %, p95 {band[1]:.1f} %, p99 {band[2]:.1f} %")
    pf = s.get("pf", float("nan"))
    c1, c2 = bool(pf >= PF_MIN), bool(dd <= band[1])
    if c1 and c2:
        verdict = "RÉUSSI"
    elif pf < PF_ECHEC:
        verdict = "ÉCHEC"
    else:
        verdict = "NON CONCLUANT"
    print(f"  critères : FP >= {PF_MIN:.2f} : {'oui' if c1 else 'non'} ({pf:.3f}) ; repli <= p95 : {'oui' if c2 else 'non'} "
          f"({dd:.1f} % contre {band[1]:.1f} %)  ->  TEST DE RÉSERVE : {verdict}")
    out["principal"] = dict(s, fenetres=th.to_dict(orient="records"), critere_pf=c1, critere_repli=c2, verdict=verdict)
    cols = ["win", "date", "t_in", "t_out", "dir", "entry", "exit", "sld", "reason", "ret", "R"]
    H[cols].to_csv(os.path.join(outdir, "holdout_trades.csv"), index=False)
    name = "holdout.json" if real else "holdout_repetition.json"

    def save():
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1, default=float)

    save()                                       # le résultat principal est écrit avant toute analyse secondaire

    # ------------------------------------------------------------------ analyses secondaires (descriptives)
    print("\n== ANALYSES SECONDAIRES (descriptives, sans effet sur le verdict) ==")
    sec = {}
    out["secondaires"] = sec

    def bloc(titre, fn):
        """Une analyse secondaire qui échoue est signalée et n'empêche ni les suivantes ni l'écriture du rapport."""
        try:
            fn()
        except Exception as e:
            sec.setdefault("erreurs", {})[titre] = repr(e)
            print(f"  [{titre}] non calculé : {e!r}")
        save()

    def decoupages():
        for d, lab in ((1, "achats"), (-1, "ventes")):
            sec[lab] = st(H[H.dir == d], lab)
            print(show(sec[lab]))
        for rz, lab in ((1, "sortie horaire 15:55"), (2, "sortie suiveuse"), (3, "stop de protection"), (4, "objectif")):
            x = H[H.reason == rz]
            sec[lab] = dict(n=int(len(x)), sumR=float(x.R.sum()), part_pct=float(100 * len(x) / max(len(H), 1)))
            print(f"  {lab:<46s} n={len(x):4d}  ({sec[lab]['part_pct']:.0f} % des trades)  somme={x.R.sum():+7.1f} R")
        if real:
            seg = H[H.date >= pd.Timestamp("2026-07-01")]
            sec["apres_date_de_connaissances"] = st(seg, "2026-07 -> fin (postérieur aux connaissances)")
            print(show(sec["apres_date_de_connaissances"]))
        b5 = H.sort_values("ret", ascending=False)
        sec["sans_top5pct"] = st(b5.iloc[int(np.ceil(len(b5) * 0.05)):], "sans les 5 % meilleurs trades")
        print(show(sec["sans_top5pct"]))
        m = H.assign(mois=pd.DatetimeIndex(H.date).strftime("%Y-%m")).groupby("mois").R.agg(["count", "sum"])
        sec["mois"] = {k: dict(n=int(v["count"]), sumR=float(v["sum"]), pct=float(v["sum"] * RISK)) for k, v in m.iterrows()}
        print(f"  par mois (R, soit x{RISK} % du capital) : " + "  ".join(f"{k}:{v['sum']:+.1f}R/{int(v['count'])}" for k, v in m.iterrows()))

    def grille():
        t1, _ = res[tuple(V1.values())]
        sec["v1_fixe"] = st(t1[(t1.date >= start_oos) & (t1.date < end)], "paramètres fixes v1")
        print(show(sec["v1_fixe"]))
        pfs = []
        for c in combos:
            t, _ = res[tuple(c.values())]
            x = t[(t.date >= start_oos) & (t.date < end)].ret.values
            pfs.append(pf_of(x) if len(x) else np.nan)
        pfs = np.array(pfs)
        sec["grille"] = dict(n=len(pfs), part_rentable=float(np.nanmean(pfs > 1)), pf_median=float(np.nanmedian(pfs)),
                             pf_min=float(np.nanmin(pfs)), pf_max=float(np.nanmax(pfs)))
        print(f"  grille complète sur la période du test : {100 * sec['grille']['part_rentable']:.0f} % des {len(pfs)} combinaisons rentables ; "
              f"FP médian {sec['grille']['pf_median']:.2f}, min {sec['grille']['pf_min']:.2f}, max {sec['grille']['pf_max']:.2f}")

    needed = sorted({(w.k, w.sl, int(w.nlook), w.tp, int(w.max_tr)) for _, w in th.iterrows()})

    def couts_et_retards():
        P = load_prep("2011-01-01", end_s, cost="hist", unlock_holdout=real)
        sec["couts"] = {}
        for x in (1.5, 2.0, 3.0):
            rs = sim_set(P, needed, sp_mult=x, slip_pts=0.25 * x, sslip_pts=0.5 * x)
            sec["couts"][str(x)] = st(stitch(th, rs, end_s), f"coûts x{x}")
            print(show(sec["couts"][str(x)]))
        sec["retard"] = {}
        for xl in (1, 2, 5):
            rs = sim_set(P, needed, xlag=xl)
            sec["retard"][str(xl)] = st(stitch(th, rs, end_s), f"exécution retardée de {xl} min")
            print(show(sec["retard"][str(xl)]))

    def contrats(fut):
        def f():
            Pf = load_prep("2012-06-01", end_s, cost="rel", name=fut, unlock_holdout=real)
            rs = sim_set(Pf, needed)
            x = stitch(th, rs, end_s)
            lastf = Pf.dates[-1].date()
            sec.setdefault("contrats_a_terme", {})[fut] = dict(st(x, f"{fut.upper()} — mêmes paramètres (données jusqu'au {lastf})"),
                                                               fin_donnees=str(lastf))
            print(show(sec["contrats_a_terme"][fut]))
        return f

    def piste():
        allt = oos[oos.date >= G0]
        sec["piste_complete"] = st(allt, f"hors échantillon complet {G0.date()} -> {last_day.date()}")
        print(show(sec["piste_complete"]))

    bloc("découpages", decoupages)
    bloc("grille", grille)
    bloc("coûts et retards", couts_et_retards)
    bloc("contrat NQ", contrats("nq"))
    bloc("contrat ES", contrats("es"))
    bloc("piste complète", piste)
    save()
    print(f"\nécrit : {os.path.join(outdir, name)} et holdout_trades.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
