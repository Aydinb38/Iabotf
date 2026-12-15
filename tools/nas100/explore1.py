#!/usr/bin/env python3
"""Exploration 1 — carte de la prévisibilité intrajournalière du Nasdaq 100 (CFD, M1), période d'EXPLORATION seule.

Aucune stratégie n'est optimisée ici : on mesure des espérances conditionnelles BRUTES (en points de base du prix)
et on les compare au coût d'un aller-retour. Hypothèses écrites avant ce test : docs/nas100/SPEC.md §2.

usage: explore1.py [--start 2011-01-01] [--end 2019-01-01]
"""
import argparse
import numpy as np
import pandas as pd
from nasdata import load_days, minute_index, M_OPEN, M_CLOSE, EXPLO_END

BP = 1e4


def tstat(x):
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    return 0.0 if len(x) < 3 or x.std() == 0 else x.mean() / x.std(ddof=1) * np.sqrt(len(x))


def line(label, x, cost=None):
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    s = f"{label:<46s} n={len(x):5d}  moy={x.mean() * BP:+7.2f} pb  t={tstat(x):+5.2f}  gagnants={100 * (x > 0).mean():5.1f}%"
    if cost is not None:
        c = np.asarray(cost, dtype=float)
        c = c[~np.isnan(c)]
        s += f"  coût={c.mean() * BP:5.2f} pb  net={(x.mean() - c.mean()) * BP:+7.2f} pb"
    print(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2011-01-01")
    ap.add_argument("--end", default=str(EXPLO_END.date()))
    a = ap.parse_args()
    D = load_days("cfd", a.start, a.end)
    full = D.full
    o, h, l, c, sp = D.o, D.h, D.l, D.c, D.sp
    n = len(D.dates)
    O = o[:, M_OPEN]                      # ouverture 09:30
    Cl = c[:, M_CLOSE - 1]                # clôture 16:00 (bougie 15:59)
    PC = np.r_[np.nan, Cl[:-1]]           # clôture de la veille
    prev_full = np.r_[False, full[:-1]]
    ok = full & prev_full
    print(f"période {D.dates[0].date()} -> {D.dates[-1].date()} : {n} jours, {int(ok.sum())} utilisables (séance complète, veille complète)")
    yrs = D.year

    # ------------------------------------------------------------------ 0. repères
    rng = (h[:, M_OPEN:M_CLOSE].max(axis=1) - l[:, M_OPEN:M_CLOSE].min(axis=1)) / O
    r1 = np.abs(c[:, M_OPEN:M_CLOSE] / o[:, M_OPEN:M_CLOSE] - 1)
    spr = sp[:, M_OPEN:M_CLOSE] / c[:, M_OPEN:M_CLOSE]
    print("\n== 0. Repères par année (séance 09:30-16:00) ==")
    print("année  prix_moy  amplitude_jour(pb)  |rend M1| médian(pb)  écart(pb)  écart(points)")
    for y in np.unique(yrs):
        m = ok & (yrs == y)
        print(f"{y}  {np.nanmean(O[m]):9.0f}  {np.nanmedian(rng[m]) * BP:14.0f}  {np.nanmedian(r1[m]) * BP:18.2f}  "
              f"{np.nanmedian(spr[m]) * BP:9.2f}  {np.nanmedian(sp[m][:, M_OPEN:M_CLOSE]):8.2f}")

    # ------------------------------------------------------------------ 1. dernière demi-heure (C3)
    print("\n== 1. Momentum de fin de séance (C3) : signe du rendement depuis la clôture de veille -> rendement de fin de séance ==")
    for start in ("15:00", "15:30", "15:45"):
        ms = minute_index(start)
        sig = c[:, ms - 1] / PC - 1                      # connu à la clôture de la bougie précédente
        ret = c[:, M_CLOSE - 2] / o[:, ms] - 1           # entrée ouverture `start`, sortie clôture bougie 15:58 (15:59)
        cost = (sp[:, ms] + 0.0) / o[:, ms]
        m = ok & ~np.isnan(sig)
        line(f"{start}->15:59 signe(veille->maintenant)", np.sign(sig[m]) * ret[m], cost[m])
        sig2 = c[:, ms - 1] / O - 1
        line(f"{start}->15:59 signe(ouverture->maintenant)", np.sign(sig2[m]) * ret[m], cost[m])
        big = m & (np.abs(sig) > np.nanmedian(np.abs(sig[m])))
        line(f"{start}->15:59 idem, |mouvement| > médiane", np.sign(sig[big]) * ret[big], cost[big])
        f30 = c[:, M_OPEN + 29] / PC - 1
        line(f"{start}->15:59 signe(1re demi-heure, Gao)", np.sign(f30[m]) * ret[m], cost[m])
    ms = minute_index("15:30")
    sig = c[:, ms - 1] / PC - 1
    ret = c[:, M_CLOSE - 2] / o[:, ms] - 1
    print("  par année (15:30, signe veille->maintenant) :", "  ".join(
        f"{y}:{np.nanmean((np.sign(sig) * ret)[ok & (yrs == y)]) * BP:+.1f}" for y in np.unique(yrs)))

    # ------------------------------------------------------------------ 2. carte momentum / retour par heure
    print("\n== 2. Carte : corrélation (rendement passé L min, rendement futur H min) par demi-heure de la séance ==")
    print("   (échantillonnage toutes les 5 min ; + = momentum, - = retour à la moyenne)")
    cm = c[ok]
    om = o[ok]
    buckets = [(M_OPEN + 30 * k, M_OPEN + 30 * (k + 1)) for k in range(13)]
    hdr = "L/H      " + " ".join(f"{(b0 - M_OPEN) // 60 + 9 + ((b0 - M_OPEN) % 60 + 30) // 60:02d}:{((b0 - M_OPEN) % 60 + 30) % 60:02d}" for b0, _ in buckets)
    for L, H in ((5, 5), (15, 15), (30, 30), (60, 30), (60, 60), (0, 30), (0, 60)):
        row = []
        for b0, b1 in buckets:
            xs, ys = [], []
            for t in range(b0, b1, 5):
                if t + H > M_CLOSE or (L and t - L < M_OPEN) or (L == 0 and t - 5 < M_OPEN):
                    continue
                past = cm[:, t - 1] / (om[:, t - L] if L else om[:, M_OPEN]) - 1
                fut = cm[:, t + H - 1] / om[:, t] - 1
                xs.append(past)
                ys.append(fut)
            if not xs:
                row.append("  .  ")
                continue
            x = np.concatenate(xs)
            y = np.concatenate(ys)
            row.append(f"{np.corrcoef(x, y)[0, 1]:+.2f}")
        print(f"{('ouv' if L == 0 else str(L)):>3s}/{H:<3d}  " + " ".join(f"{r:>5s}" for r in row))
    print("         " + hdr[9:])

    # ------------------------------------------------------------------ 3. bande de bruit (C1)
    print("\n== 3. Momentum hors bande de bruit (C1, règles publiées : 14 jours, contrôle toutes les 30 min) ==")
    move = np.abs(c[:, M_OPEN:M_CLOSE] / O[:, None] - 1)             # [jour, minute de séance]
    move[~full] = np.nan
    sig_m = np.full_like(move, np.nan)
    idx_full = np.where(full)[0]
    for k in range(14, len(idx_full)):
        d = idx_full[k]
        sig_m[d] = np.nanmean(move[idx_full[k - 14:k]], axis=0)       # 14 séances complètes précédentes
    for kmult in (1.0,):
        for P in (30, 15, 5, 1):
            for trail in ("bande", "moyenne"):
                pnl = np.full(n, np.nan)
                cost = np.full(n, np.nan)
                ntr = 0
                for d in idx_full[14:]:
                    if not ok[d]:
                        continue
                    ub = max(O[d], PC[d]) * (1 + kmult * sig_m[d])
                    lb = min(O[d], PC[d]) * (1 - kmult * sig_m[d])
                    cs = c[d, M_OPEN:M_CLOSE]
                    os_ = o[d, M_OPEN:M_CLOSE]
                    sps = sp[d, M_OPEN:M_CLOSE]
                    avg = np.cumsum((h[d, M_OPEN:M_CLOSE] + l[d, M_OPEN:M_CLOSE] + cs) / 3) / np.arange(1, 391)
                    pos = 0
                    ent = 0.0
                    tot = 0.0
                    cst = 0.0
                    for t in range(P - 1, 389, P):                  # décision à la clôture de la bougie t, exécution ouverture t+1
                        want = pos
                        if pos == 0:
                            if cs[t] > ub[t]:
                                want = 1
                            elif cs[t] < lb[t]:
                                want = -1
                        elif pos == 1:
                            lvl = ub[t] if trail == "bande" else max(ub[t], avg[t])
                            if cs[t] < lvl:
                                want = -1 if cs[t] < lb[t] else 0
                        else:
                            lvl = lb[t] if trail == "bande" else min(lb[t], avg[t])
                            if cs[t] > lvl:
                                want = 1 if cs[t] > ub[t] else 0
                        if want != pos:
                            px = os_[t + 1]
                            if pos != 0:
                                tot += pos * (px / ent - 1)
                                cst += sps[t + 1] / px
                                ntr += 1
                            pos = want
                            ent = px
                    if pos != 0:
                        px = cs[388]                               # sortie à la clôture de la bougie 15:58
                        tot += pos * (px / ent - 1)
                        cst += sps[388] / px
                        ntr += 1
                    pnl[d] = tot
                    cost[d] = cst
                m = ~np.isnan(pnl)
                net = pnl[m] - cost[m]
                act = pnl[m] != 0
                print(f"k={kmult} P={P:2d} suiveur={trail:<8s} jours={m.sum()} trades={ntr} ({ntr / m.sum():.2f}/j)  brut/j={pnl[m].mean() * BP:+6.2f} pb  "
                      f"coût/j={cost[m].mean() * BP:5.2f}  net/j={net.mean() * BP:+6.2f} pb  t_net={tstat(net):+5.2f}  Sharpe_net={net.mean() / net.std() * np.sqrt(252):+5.2f}  jours actifs={100 * act.mean():.0f}%")
                if P == 30 and trail == "moyenne":
                    print("     net par année (pb/jour) :", "  ".join(f"{y}:{np.nanmean((pnl - cost)[yrs == y]) * BP:+.1f}" for y in np.unique(yrs)))

    # ------------------------------------------------------------------ 4. cassure du range d'ouverture (C2)
    print("\n== 4. Cassure du range d'ouverture (C2) : entrée à la clôture M1 hors du range, stop côté opposé, sortie 15:59 ==")
    for N in (5, 15, 30, 60):
        for mode in ("cassure", "bougie"):
            pn, cs_, rr = [], [], []
            for d in np.where(ok)[0]:
                hh = h[d, M_OPEN:M_OPEN + N].max()
                ll = l[d, M_OPEN:M_OPEN + N].min()
                if mode == "bougie":       # Zarattini-Aziz : sens de la première bougie de N minutes, entrée immédiate
                    dirn = np.sign(c[d, M_OPEN + N - 1] - o[d, M_OPEN])
                    te = M_OPEN + N
                    if dirn == 0:
                        continue
                else:
                    dirn = 0
                    te = -1
                    for t in range(M_OPEN + N, M_CLOSE - 30):
                        if c[d, t] > hh:
                            dirn, te = 1, t + 1
                            break
                        if c[d, t] < ll:
                            dirn, te = -1, t + 1
                            break
                    if dirn == 0:
                        continue
                ent = o[d, te] + (sp[d, te] if dirn > 0 else 0.0)
                stop = ll if dirn > 0 else hh
                risk = abs(ent - stop)
                if risk <= 0:
                    continue
                ex = np.nan
                for t in range(te, M_CLOSE - 1):
                    if dirn > 0 and l[d, t] <= stop:
                        ex = min(stop, o[d, t])
                        break
                    if dirn < 0 and h[d, t] + sp[d, t] >= stop:
                        ex = max(stop, o[d, t] + sp[d, t])
                        break
                if np.isnan(ex):
                    ex = c[d, M_CLOSE - 2] + (sp[d, M_CLOSE - 2] if dirn < 0 else 0.0)
                pn.append(dirn * (ex - ent) / ent)
                rr.append(dirn * (ex - ent) / risk)
            pn = np.array(pn)
            rr = np.array(rr)
            print(f"N={N:2d} {mode:<8s} trades={len(pn)}  net moy={pn.mean() * BP:+6.2f} pb  t={tstat(pn):+5.2f}  gagnants={100 * (pn > 0).mean():4.1f}%  "
                  f"R moyen={rr.mean():+.3f}  PF={pn[pn > 0].sum() / -pn[pn < 0].sum():.2f}")


if __name__ == "__main__":
    main()
