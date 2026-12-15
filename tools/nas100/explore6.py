#!/usr/bin/env python3
"""Exploration 6 — règle « momentum confirmé par l'écart d'ouverture » (C1G) : sensibilité un paramètre à la fois.

Règle de base : sens autorisé = sens de l'écart d'ouverture (>= g_min mouvements typiques) ; entrée aux contrôles de
30 min si le cours a quitté la bande de bruit autour de l'ouverture dans ce sens ; sortie suiveuse max(bande, moyenne
de séance) ; stop 0,5 mouvement typique ; tout soldé à 15:59. Période d'EXPLORATION, coût actuel. Essais journalisés.
"""
from engine import load_prep, run, fmt, by_year, n_trials

REL = dict(slip_pts=0.0, slip_rel=0.1e-4, sslip_pts=0.0, sslip_rel=0.2e-4)
BASE = dict(REL, anchor="open", gap_min=0.1, k_in=1.0, k_out=1.0, sl_mult=0.5, trail=2, max_tr=3)


def show(P, title, variants, base=BASE):
    print(f"\n-- {title}")
    for name, kw in variants:
        p = dict(base)
        p.update(kw)
        t, s = run(P, cand="C1G", note="explore6", **p)
        print(f"  {name:<34s} {fmt(s)}")


if __name__ == "__main__":
    P = load_prep("2011-01-01", "2019-01-01", cost="rel", spread_bp=0.65)
    show(P, "seuil k (entrée = sortie)", [(f"k={k}", dict(k_in=k, k_out=k)) for k in (0.4, 0.6, 0.8, 1.0, 1.2, 1.5, 1.8, 2.2)])
    show(P, "écart minimal g_min", [(f"g_min={g}", dict(gap_min=g)) for g in (0.0, 0.05, 0.1, 0.2, 0.3, 0.5)])
    show(P, "écart maximal g_max", [(f"g_max={g}", dict(gap_max=g)) for g in (0.6, 1.0, 1.5, 2.5, 99)])
    show(P, "stop", [(f"sl={s}", dict(sl_mult=s)) for s in (0.25, 0.35, 0.5, 0.75, 1.0, 1.5)])
    show(P, "sortie", [("aucun suiveur", dict(trail=0)), ("bande", dict(trail=1)), ("bande k_out=0.5", dict(trail=1, k_out=0.5)),
                       ("bande k_out=0", dict(trail=1, k_out=0.0)), ("moyenne de séance", dict(trail=3)), ("max(bande, moyenne)", dict(trail=2)),
                       ("max(bande, moyenne) pas 5 min", dict(P_out=5)), ("max(bande, moyenne) pas 1 min", dict(P_out=1))])
    show(P, "pas et début des entrées", [("pas 30, dès 10:00", {}), ("pas 15, dès 09:45", dict(P_in=15, t_first=15)), ("pas 15, dès 10:00", dict(P_in=15)),
                                        ("pas 5, dès 09:35", dict(P_in=5, t_first=5)), ("pas 5, dès 10:00", dict(P_in=5)),
                                        ("pas 1, dès 10:00", dict(P_in=1)), ("pas 60, dès 10:30", dict(P_in=60, t_first=60))])
    show(P, "dernière entrée", [("12:00", dict(t_last=150)), ("13:00", dict(t_last=210)), ("14:00", dict(t_last=270)), ("15:00", dict(t_last=330)), ("15:30", {})])
    show(P, "trades par jour", [("max 1", dict(max_tr=1)), ("max 2", dict(max_tr=2)), ("max 3", {}), ("longs seuls", dict(side=1)), ("shorts seuls", dict(side=-1))])
    show(P, "objectif de gain (en mouvements typiques)", [(f"tp={x}", dict(tp_mult=x)) for x in (0.5, 1.0, 1.5, 2.5)])
    print("\n-- mémoire de la bande")
    for nl in (7, 14, 30, 60):
        P.set_nlook(nl)
        t, s = run(P, cand="C1G", note="explore6 nlook", **BASE)
        print(f"  nlook={nl:<28d} {fmt(s)}")
    P.set_nlook(14)
    t, s = run(P, journal=False, **BASE)
    print("\n  base par année :", by_year(t))
    print(f"\nessais journalisés : {n_trials()}")
