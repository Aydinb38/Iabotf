#!/usr/bin/env python3
"""Exploration 2 — où vit le momentum intrajournalier ? (période d'EXPLORATION seule, résultats BRUTS en pb)

x = (cours / ouverture - 1) / sigma(m)  : écart à l'ouverture en unités de « bruit » (moyenne 14 séances de |mouvement| à
la même minute). Une observation par jour et par heure de contrôle -> observations indépendantes d'un jour à l'autre.

usage: explore2.py [--start 2011-01-01] [--end 2019-01-01]
"""
import argparse
import numpy as np
from nasdata import load_days, M_OPEN, M_CLOSE, EXPLO_END

BP = 1e4


def cell(x):
    x = x[~np.isnan(x)]
    if len(x) < 30:
        return "      .      "
    t = x.mean() / x.std(ddof=1) * np.sqrt(len(x))
    return f"{x.mean() * BP:+6.1f}({t:+4.1f})"


def prep(D, nlook=14):
    full = D.full
    c = D.c[:, M_OPEN:M_CLOSE]
    o = D.o[:, M_OPEN:M_CLOSE]
    h = D.h[:, M_OPEN:M_CLOSE]
    l = D.l[:, M_OPEN:M_CLOSE]
    O = o[:, 0]
    Cl = c[:, -1]
    PC = np.r_[np.nan, Cl[:-1]]
    move = np.abs(c / O[:, None] - 1)
    move[~full] = np.nan
    sig = np.full_like(move, np.nan)
    idx = np.where(full)[0]
    for k in range(nlook, len(idx)):
        sig[idx[k]] = np.nanmean(move[idx[k - nlook:k]], axis=0)
    ok = full & np.r_[False, full[:-1]] & ~np.isnan(sig[:, 0])
    avg = np.cumsum((h + l + c) / 3, axis=1) / np.arange(1, c.shape[1] + 1)[None, :]
    return dict(c=c, o=o, h=h, l=l, O=O, PC=PC, sig=sig, ok=ok, avg=avg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2011-01-01")
    ap.add_argument("--end", default=str(EXPLO_END.date()))
    a = ap.parse_args()
    D = load_days("cfd", a.start, a.end)
    P = prep(D)
    c, o, O, PC, sig, ok, avg = P["c"], P["o"], P["O"], P["PC"], P["sig"], P["ok"], P["avg"]
    print(f"période {D.dates[0].date()} -> {D.dates[-1].date()} ; jours utilisables {int(ok.sum())}")
    times = [30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330, 360]       # minutes après 09:30
    lab = [f"{9 + (30 + t) // 60:02d}:{(30 + t) % 60:02d}" for t in times]
    edges = [0, 0.5, 1.0, 1.5, 2.0, 99]

    def table(title, fut):
        print(f"\n== {title} ==   cellule = moyenne pb (t de Student)")
        print("|x| \\ heure  " + " ".join(f"{s:>13s}" for s in lab))
        for b in range(len(edges) - 1):
            row = []
            for t in times:
                x = (c[:, t - 1] / O - 1) / sig[:, t - 1]
                f = fut(t)
                m = ok & (np.abs(x) >= edges[b]) & (np.abs(x) < edges[b + 1]) & ~np.isnan(f)
                row.append(cell((np.sign(x) * f)[m]))
            print(f"{edges[b]:.1f}-{edges[b + 1]:<4.1f}    " + " ".join(row))
        row = []
        for t in times:
            x = (c[:, t - 1] / O - 1) / sig[:, t - 1]
            f = fut(t)
            m = ok & (np.abs(x) >= 1.0) & ~np.isnan(f)
            row.append(f"{100 * m.sum() / ok.sum():11.0f}% ")
        print("part |x|>=1 " + " ".join(row))

    table("Q1. signe(x) x rendement jusqu'à la clôture (entrée ouverture de la minute suivante)",
          lambda t: c[:, 388] / o[:, t] - 1)
    table("Q2. signe(x) x rendement des 30 minutes suivantes",
          lambda t: (c[:, min(t + 29, 388)] / o[:, t] - 1) if t + 29 <= 389 else np.full(len(O), np.nan))
    table("Q2b. signe(x) x rendement des 60 minutes suivantes",
          lambda t: (c[:, t + 59] / o[:, t] - 1) if t + 59 <= 389 else np.full(len(O), np.nan))

    # ---- Q3 : régime de volatilité (niveau de sigma à la clôture, tercile glissant sur l'échantillon)
    lev = sig[:, 388]
    q1, q2 = np.nanquantile(lev[ok], [1 / 3, 2 / 3])
    print("\n== Q3. |x|>=1 : signe(x) x rendement jusqu'à la clôture, par régime de volatilité (terciles de sigma) ==")
    print("régime \\ heure " + " ".join(f"{s:>13s}" for s in lab))
    for name, mk in (("vol basse  ", lev < q1), ("vol moyenne", (lev >= q1) & (lev < q2)), ("vol haute  ", lev >= q2)):
        row = []
        for t in times:
            x = (c[:, t - 1] / O - 1) / sig[:, t - 1]
            f = c[:, 388] / o[:, t] - 1
            m = ok & mk & (np.abs(x) >= 1.0)
            row.append(cell((np.sign(x) * f)[m]))
        print(f"{name}    " + " ".join(row))

    # ---- Q4 : dans la tendance (|x|>=1), repli ou extension des 5 dernières minutes -> 15 minutes suivantes
    print("\n== Q4. État directionnel (|x|>=1), échantillon toutes les 5 min de 10:00 à 15:30 : rendement des 15 min suivantes dans le sens de x ==")
    for lookb in (3, 5, 10):
        res = {"repli fort": [], "repli": [], "extension": [], "extension forte": []}
        for t in range(30, 360, 5):
            x = (c[:, t - 1] / O - 1) / sig[:, t - 1]
            r = (c[:, t - 1] / c[:, t - 1 - lookb] - 1) * np.sign(x)
            s1 = np.nanmedian(np.abs(c[:, 1:] / c[:, :-1] - 1), axis=1) * np.sqrt(lookb) * 1.48      # écart-type robuste du jour
            z = r / s1
            f = (c[:, t + 14] / o[:, t] - 1) * np.sign(x)
            m = ok & (np.abs(x) >= 1.0)
            res["repli fort"].append(f[m & (z < -1.5)])
            res["repli"].append(f[m & (z >= -1.5) & (z < 0)])
            res["extension"].append(f[m & (z >= 0) & (z < 1.5)])
            res["extension forte"].append(f[m & (z >= 1.5)])
        print(f"  fenêtre {lookb:2d} min : " + "   ".join(f"{k}: {cell(np.concatenate(v))} n={sum(len(u) for u in v)}" for k, v in res.items()))

    # ---- Q5 : hors tendance (|x|<0.5), écart à la moyenne de séance -> retour ?
    print("\n== Q5. Hors tendance (|x|<0.5), 11:00-14:30 toutes les 15 min : -signe(écart à la moyenne de séance) x rendement des 30 min suivantes ==")
    out = {}
    for t in range(90, 300, 15):
        x = (c[:, t - 1] / O - 1) / sig[:, t - 1]
        dev = (c[:, t - 1] / avg[:, t - 1] - 1) / sig[:, t - 1]
        f = -(c[:, t + 29] / o[:, t] - 1) * np.sign(dev)
        for b0, b1 in ((0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 9)):
            m = ok & (np.abs(x) < 0.5) & (np.abs(dev) >= b0) & (np.abs(dev) < b1)
            out.setdefault((b0, b1), []).append(f[m])
    print("  " + "   ".join(f"|écart| {k[0]}-{k[1]}: {cell(np.concatenate(v))} n={sum(len(u) for u in v)}" for k, v in out.items()))

    # ---- Q6 : première entrée de la journée seulement (premier franchissement de |x|>=k à un contrôle 30 min), tenue jusqu'à la clôture
    print("\n== Q6. Premier franchissement |x|>=k (contrôles toutes les 30 min dès 10:00), tenu jusqu'à 15:59, sans sortie ==")
    for k in (0.8, 1.0, 1.2, 1.5, 2.0):
        pn = []
        for d in np.where(ok)[0]:
            for t in times:
                x = (c[d, t - 1] / O[d] - 1) / sig[d, t - 1]
                if abs(x) >= k:
                    pn.append(np.sign(x) * (c[d, 388] / o[d, t] - 1))
                    break
        pn = np.array(pn)
        print(f"  k={k}: {cell(pn)} n={len(pn)} ({100 * len(pn) / ok.sum():.0f}% des jours)  gagnants={100 * (pn > 0).mean():.0f}%")


if __name__ == "__main__":
    main()
