#!/usr/bin/env python3
"""Contrôles de robustesse de la piste « marche avant » de C1G (avant l'ouverture du holdout).

Tout est mesuré sur les fenêtres de décision 2019-01 -> 2025-06 avec la sélection de paramètres de la marche avant de base
(coût réel du flux). Aucun de ces contrôles n'est un nouvel essai de stratégie : rien n'est journalisé.

  1. coûts majorés x1,5 et x2 (écart, glissement, glissement de stop) ;
  2. exécution retardée d'une, deux puis cinq bougies M1 ;
  3. résultat sans les 10 meilleurs trades, part des 1 % meilleurs, achats / ventes, jour de semaine, année ;
  4. contrôle par permutation : le sens autorisé du jour est tiré au hasard (mêmes proportions) ;
  5. contre-épreuve sur les contrats à terme NQ et ES (autres sources de données) ;
  6. Sharpe dégonflé : lecture stricte (tous les essais), essais indépendants, piste hors échantillon seule.

usage: robust.py [--end 2025-07-01] [--json sortie.json] [--perm 500]
"""
import argparse
import json
import math
import numpy as np
import pandas as pd
from statistics import NormalDist
from engine import load_prep, run, n_trials, ESSAIS
from wf import simulate_all, walk, kw_of, GRID, FIXED, sharpe, daily_R

N01 = NormalDist()
EULER = 0.5772156649015329
G0 = pd.Timestamp("2019-01-01")


def st(t, label=""):
    r = t.ret.values
    R = t.R.values
    if len(r) < 3:
        return dict(label=label, n=len(r))
    return dict(label=label, n=len(r), pf=float(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-12)), bp=float(r.mean() * 1e4),
                t=float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), win=float(100 * (r > 0).mean()), sumR=float(R.sum()),
                meanR=float(R.mean()), pfR=float(R[R > 0].sum() / max(-R[R < 0].sum(), 1e-12)))


def show(s):
    if s["n"] < 3:
        return f"  {s['label']:<46s} n={s['n']}"
    return (f"  {s['label']:<46s} n={s['n']:4d}  PF={s['pf']:.2f}  moy={s['bp']:+6.2f} pb  t={s['t']:+5.2f}  gagnants={s['win']:4.1f}%  "
            f"somme={s['sumR']:+7.1f} R")


def stitch(tab, res, end):
    """Applique la sélection de la marche avant de base (tab) à un autre jeu de simulations (res)."""
    parts = []
    for _, w in tab.iterrows():
        o0 = pd.Timestamp(w.oos)
        o1 = min(o0 + pd.DateOffset(months=6), pd.Timestamp(end))
        t, _ = res[(w.k, w.sl, int(w.nlook), w.tp, int(w.max_tr))]
        parts.append(t[(t.date >= o0) & (t.date < o1)])
    return pd.concat(parts, ignore_index=True)


def sim_set(P, combos_needed, journal=False, side_override=None, **extra):
    out = {}
    for nl in sorted({c[2] for c in combos_needed}):
        P.set_nlook(nl)
        for c in combos_needed:
            if c[2] != nl:
                continue
            kw = kw_of(dict(zip(GRID, c)), P.cost)
            kw.update(extra)
            t, _ = run(P, journal=journal, side_override=side_override, **kw)
            out[c] = (t, None)
    return out


def dsr(sr, T, N, V, skew, kurt):
    sr0 = 0.0 if N <= 1 else math.sqrt(V) * ((1 - EULER) * N01.inv_cdf(1 - 1 / N) + EULER * N01.inv_cdf(1 - 1 / (N * math.e)))
    den = 1 - skew * sr + (kurt - 1) / 4 * sr ** 2
    return N01.cdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(den)), sr0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", default="2025-07-01")
    ap.add_argument("--json", default=None)
    ap.add_argument("--perm", type=int, default=500)
    a = ap.parse_args()
    out = {}

    combos, res, dates = simulate_all("hist", a.end, journal=False)
    tab, oos = walk(combos, res, dates, last=a.end)
    tg = tab[tab.oos >= str(G0.date())]
    base = oos[oos.date >= G0]
    needed = sorted({(w.k, w.sl, int(w.nlook), w.tp, int(w.max_tr)) for _, w in tg.iterrows()})
    print(f"== Piste de base (coût réel du flux) : {len(needed)} combinaisons distinctes utilisées sur {len(tg)} fenêtres ==")
    s0 = st(base, "base")
    print(show(s0))
    out["base"] = s0

    # ------------------------------------------------------------------ 1. coûts majorés
    print("\n== 1. Coûts majorés (même sélection de paramètres) ==")
    out["stress"] = {}
    for x in (1.5, 2.0, 3.0):
        _, rs, _ = simulate_all("hist", a.end, journal=False, stress=x)
        s = st(stitch(tg, rs, a.end), f"coûts x{x}")
        print(show(s))
        out["stress"][str(x)] = s
    # resélection complète sous coûts majorés (la marche avant refaite avec les coûts x1,5)
    _, rs, _ = simulate_all("hist", a.end, journal=False, stress=1.5)
    tab15, oos15 = walk(combos, rs, dates, last=a.end)
    s = st(oos15[oos15.date >= G0], "coûts x1,5 avec resélection")
    print(show(s))
    out["stress"]["1.5_reselect"] = s

    # ------------------------------------------------------------------ 2. exécution retardée
    print("\n== 2. Exécution retardée (décision à la clôture M1, ordre exécuté N bougies plus tard) ==")
    P = load_prep("2011-01-01", a.end, cost="hist")
    out["lag"] = {}
    for xl in (1, 2, 5):
        rs = sim_set(P, needed, xlag=xl)
        s = st(stitch(tg, rs, a.end), f"retard +{xl} min")
        print(show(s))
        out["lag"][str(xl)] = s

    # ------------------------------------------------------------------ 3. concentration et découpages
    print("\n== 3. Concentration des gains et découpages ==")
    b = base.sort_values("ret", ascending=False)
    s = st(b.iloc[10:], "sans les 10 meilleurs trades")
    print(show(s))
    out["sans_top10"] = s
    s = st(b.iloc[int(len(b) * 0.05):], "sans les 5 % meilleurs trades")
    print(show(s))
    out["sans_top5pct"] = s
    top1 = b.iloc[:max(1, len(b) // 100)].ret.sum() / b.ret.sum()
    print(f"  part du gain total due au 1 % de meilleurs trades : {100 * top1:.0f} %")
    out["part_top1pct"] = float(top1)
    out["cote"] = {}
    for d, lab in ((1, "achats"), (-1, "ventes")):
        s = st(base[base.dir == d], lab)
        print(show(s))
        out["cote"][lab] = s
    out["raison"] = {}
    for rz, lab in ((1, "sortie horaire 15:55"), (2, "sortie suiveuse"), (3, "stop de protection"), (4, "objectif")):
        s = st(base[base.reason == rz], lab)
        print(show(s))
        out["raison"][lab] = s
    out["jour"] = {}
    for d, lab in enumerate(["lundi", "mardi", "mercredi", "jeudi", "vendredi"]):
        s = st(base[pd.DatetimeIndex(base.date).dayofweek == d], lab)
        print(show(s))
        out["jour"][lab] = s
    out["annee"] = {}
    for y, v in base.groupby("year"):
        s = st(v, str(y))
        print(show(s))
        out["annee"][str(y)] = s
    dr = daily_R(base, dates[(dates >= G0) & (dates < pd.Timestamp(a.end))])
    eq = dr.cumsum()
    dd = (eq.cummax() - eq)
    print(f"  Sharpe des résultats journaliers (R) : {sharpe(dr.values):.2f} ; pire repli cumulé : {dd.max():.1f} R ; "
          f"plus longue période sans nouveau sommet : {int((dd > 0).astype(int).groupby((dd == 0).cumsum()).sum().max())} séances")
    out["sharpe_R"] = float(sharpe(dr.values))
    out["pire_repli_R"] = float(dd.max())

    # ------------------------------------------------------------------ 4. permutation du sens autorisé
    print(f"\n== 4. Contrôle par permutation du sens du jour ({a.perm} tirages) ==")
    rng = np.random.default_rng(20261215)
    P.set_nlook(14)
    g = P.gap / P.dv
    side_true = np.where(g >= FIXED["gap_min"], 1.0, np.where(g <= -FIXED["gap_min"], -1.0, 2.0))
    side_true = np.where(np.isnan(g), 2.0, side_true)
    sums, pfs = [], []
    for i in range(a.perm):
        sd = side_true.copy()
        idx = np.where(P.ok)[0]
        sd[idx] = rng.permutation(sd[idx])
        rs = sim_set(P, needed, side_override=sd)
        t = stitch(tg, rs, a.end)
        r = t.ret.values
        sums.append(r.sum())
        pfs.append(r[r > 0].sum() / max(-r[r < 0].sum(), 1e-12))
    sums, pfs = np.array(sums), np.array(pfs)
    real = base.ret.sum()
    p = float((np.sum(sums >= real) + 1) / (a.perm + 1))
    print(f"  somme des rendements réelle : {100 * real:+.1f} % ; tirages : médiane {100 * np.median(sums):+.1f} %, 95e centile {100 * np.quantile(sums, 0.95):+.1f} %, "
          f"max {100 * sums.max():+.1f} % ; FP médian {np.median(pfs):.2f}")
    print(f"  probabilité d'obtenir au moins le résultat réel avec un sens tiré au hasard : p = {p:.4f}")
    out["permutation"] = dict(reel_pct=float(100 * real), med_pct=float(100 * np.median(sums)), q95_pct=float(100 * np.quantile(sums, 0.95)),
                              max_pct=float(100 * sums.max()), pf_med=float(np.median(pfs)), p=p, n=a.perm)

    # ------------------------------------------------------------------ 5. contrats à terme
    print("\n== 5. Contre-épreuve sur contrats à terme (coût : 0,65 pb d'écart + glissement 0,1 pb) ==")
    out["futures"] = {}
    for name, end in (("nq", a.end), ("es", a.end)):
        Pf = load_prep("2012-06-01", end, cost="rel", name=name)
        rs = sim_set(Pf, needed)
        s = st(stitch(tg, rs, end), f"{name.upper()} — mêmes paramètres, mêmes fenêtres")
        print(show(s))
        out["futures"][name] = s
    Pr = load_prep("2011-01-01", a.end, cost="rel")
    rs = sim_set(Pr, needed)
    s = st(stitch(tg, rs, a.end), "CFD — même convention de coût")
    print(show(s))
    out["futures"]["cfd_rel"] = s

    # ------------------------------------------------------------------ 6. Sharpe dégonflé
    print("\n== 6. Sharpe dégonflé (probabilité que le Sharpe vrai soit > 0 après correction du nombre d'essais) ==")
    r = base.ret.values
    T = len(r)
    sr = r.mean() / r.std(ddof=1)
    z = (r - r.mean()) / r.std()
    skew, kurt = float((z ** 3).mean()), float((z ** 4).mean())
    E = pd.read_csv(ESSAIS, sep=";")
    E = E[E.n > 30]
    srt = (E.t / np.sqrt(E.n)).values
    V_all = float(np.var(srt, ddof=1))
    N_all = n_trials()
    d_strict, sr0 = dsr(sr, T, N_all, V_all, skew, kurt)
    print(f"  Sharpe par trade {sr:.4f} sur {T} trades (asymétrie {skew:+.2f}, kurtosis {kurt:.1f})")
    print(f"  lecture stricte : {N_all} essais journalisés, variance des Sharpe {V_all:.6f} -> seuil {sr0:.4f}, DSR = {d_strict:.3f}")
    # essais indépendants : les 108 combinaisons de la grille sont une seule famille ; on compte les familles d'idées
    fam = E.candidat.astype(str) + "|" + E.params.str.replace(r'"(k_in|k_out|sl_mult|tp_mult|max_tr)": [0-9.]+,? ?', "", regex=True) + "|" + E.cout.astype(str)
    N_fam = int(fam.nunique())
    d_fam, sr0f = dsr(sr, T, N_fam, V_all, skew, kurt)
    print(f"  familles d'essais distinctes (hors valeurs de la grille) : {N_fam} -> seuil {sr0f:.4f}, DSR = {d_fam:.3f}")
    # piste hors échantillon : aucune sélection n'a utilisé ces trades ; trois regards (v1, règle publiée, marche avant)
    d_oos3, sr03 = dsr(sr, T, 3, 1.0 / (T - 1), skew, kurt)
    d_psr, _ = dsr(sr, T, 1, 0.0, skew, kurt)
    print(f"  piste hors échantillon seule : 1 regard -> {d_psr:.4f} ; 3 regards -> {d_oos3:.4f}")
    out["dsr"] = dict(sr=float(sr), T=T, skew=skew, kurt=kurt, N_all=N_all, V_all=V_all, strict=float(d_strict), N_fam=N_fam, familles=float(d_fam),
                      oos_1=float(d_psr), oos_3=float(d_oos3))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(out, f, indent=1, default=float)


if __name__ == "__main__":
    main()
