#!/usr/bin/env python3
"""Exploration 5 — référence du signal : ouverture, clôture de veille, alignement avec l'écart d'ouverture.

Hypothèse (écrite avant le test, voir JOURNAL_ESSAIS.md) : les flux de couverture de fin de journée dépendent du
rendement depuis la CLÔTURE DE VEILLE (Gao et al. 2018 ; Baltussen et al. 2021 ; rééquilibrage des ETF à levier), donc
le signal doit porter sur le mouvement total depuis la veille, écart d'ouverture compris.
Période d'EXPLORATION, structure de coût actuelle. Essais journalisés.
"""
from engine import load_prep, run, fmt, by_year, n_trials

REL = dict(slip_pts=0.0, slip_rel=0.1e-4, sslip_pts=0.0, sslip_rel=0.2e-4)


def show(P, title, variants, base):
    print(f"\n-- {title}")
    out = {}
    for name, kw in variants:
        p = dict(base)
        p.update(kw)
        t, s = run(P, cand="C1", note="explore5", **p)
        print(f"  {name:<40s} {fmt(s)}")
        out[name] = t
    return out


if __name__ == "__main__":
    P = load_prep("2011-01-01", "2019-01-01", cost="rel", spread_bp=0.65)
    b = dict(REL, sl_mult=0.5)
    show(P, "référence du signal (k=1.0, suiveur max(bande, moyenne), stop 0.5)",
         [("publiée : max/min(ouverture, veille)", {}), ("clôture de veille (bruit depuis la veille)", dict(anchor="pc")),
          ("ouverture seule", dict(anchor="open")),
          ("publiée + sens de l'écart (tout écart)", dict(gap_min=0.0)),
          ("publiée + sens de l'écart >= 0.1", dict(gap_min=0.1)),
          ("publiée + sens de l'écart >= 0.25", dict(gap_min=0.25)),
          ("publiée + sens de l'écart >= 0.5", dict(gap_min=0.5)),
          ("ouverture + sens de l'écart >= 0.1", dict(anchor="open", gap_min=0.1))], b)
    for anchor in ("pc",):
        show(P, f"ancrage clôture de veille : seuil k",
             [(f"k={k}", dict(anchor=anchor, k_in=k, k_out=k)) for k in (0.6, 0.8, 1.0, 1.2, 1.5, 1.8, 2.2)], b)
        show(P, "ancrage clôture de veille, k=1.0 : sortie",
             [("aucun suiveur (tenu jusqu'à 15:59)", dict(anchor=anchor, trail=0)), ("bande", dict(anchor=anchor, trail=1)),
              ("bande k_out=0.5", dict(anchor=anchor, trail=1, k_out=0.5)), ("bande k_out=0", dict(anchor=anchor, trail=1, k_out=0.0)),
              ("moyenne de séance", dict(anchor=anchor, trail=3)), ("max(bande, moyenne)", dict(anchor=anchor, trail=2))], b)
        show(P, "ancrage clôture de veille, k=1.0 : stop",
             [(f"sl={s}", dict(anchor=anchor, sl_mult=s)) for s in (0.25, 0.35, 0.5, 0.75, 1.0, 1.5)], b)
        show(P, "ancrage clôture de veille, k=1.0 : trades par jour / fenêtre / pas",
             [("max 1", dict(anchor=anchor, max_tr=1)), ("max 2", dict(anchor=anchor, max_tr=2)),
              ("entrées 10:00-12:00", dict(anchor=anchor, t_last=150)), ("entrées 10:00-14:00", dict(anchor=anchor, t_last=270)),
              ("entrées dès 09:45 (pas 15)", dict(anchor=anchor, P_in=15, t_first=15)),
              ("entrées dès 09:35 (pas 5)", dict(anchor=anchor, P_in=5, t_first=5)),
              ("pas d'entrée 15 min", dict(anchor=anchor, P_in=15)), ("pas d'entrée 5 min", dict(anchor=anchor, P_in=5)),
              ("pas de sortie 5 min", dict(anchor=anchor, P_out=5)), ("pas de sortie 1 min", dict(anchor=anchor, P_out=1))], b)
    res = show(P, "par année (rendement cumulé non composé, 1x) :", [("publiée", {}), ("clôture de veille", dict(anchor="pc")),
                                                                  ("publiée + sens de l'écart >= 0.1", dict(gap_min=0.1))], b)
    for k, t in res.items():
        print(f"  {k:<36s} {by_year(t)}")
    print(f"\nessais journalisés : {n_trials()}")
