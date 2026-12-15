#!/usr/bin/env python3
"""Exploration 4 — sensibilité « un paramètre à la fois » autour des règles publiées du momentum hors bande (C1).

Période d'EXPLORATION (2011-2018), structure de coût ACTUELLE transposée (écart 0,65 pb du prix + glissement 0,1 pb
par ordre, 0,2 pb sur stop) : le coût historique en points (1,4 pt sur un indice à 2 300-7 000) n'est plus représentatif.
Chaque ligne est un essai compté dans research/nas100/essais.csv.
"""
import sys
import numpy as np
from engine import load_prep, run, fmt, by_year, n_trials

REL = dict(slip_pts=0.0, slip_rel=0.1e-4, sslip_pts=0.0, sslip_rel=0.2e-4)


def show(P, title, variants, base):
    print(f"\n-- {title}")
    for name, kw in variants:
        p = dict(base)
        p.update(kw)
        t, s = run(P, cand="C1", note="explore4", **p)
        print(f"  {name:<34s} {fmt(s)}")


def main():
    P = load_prep("2011-01-01", "2019-01-01", cost="rel", spread_bp=0.65)
    base = dict(REL)
    show(P, "seuil d'entrée k_in (sortie : max(bande k_out=k_in, moyenne))",
         [(f"k_in={k}", dict(k_in=k, k_out=k)) for k in (0.6, 0.8, 1.0, 1.2, 1.5, 1.8, 2.2)], base)
    show(P, "pas de décision à l'entrée P_in (sortie toutes les 30 min)",
         [(f"P_in={p}", dict(P_in=p)) for p in (30, 15, 10, 5, 1)], base)
    show(P, "pas de contrôle de sortie P_out (entrée toutes les 30 min)",
         [(f"P_out={p}", dict(P_out=p)) for p in (30, 15, 5, 1)], base)
    show(P, "niveau suiveur",
         [("aucun (tenu jusqu'à 15:59)", dict(trail=0)), ("bande", dict(trail=1)), ("max(bande, moyenne)", dict(trail=2)),
          ("moyenne de séance", dict(trail=3)), ("bande k_out=0 (ouverture/veille)", dict(trail=1, k_out=0.0)),
          ("bande k_out=0.5", dict(trail=1, k_out=0.5))], base)
    show(P, "stop de protection (en mouvements typiques ouverture->clôture)",
         [(f"sl={s}", dict(sl_mult=s)) for s in (0.25, 0.4, 0.6, 1.0, 1.5, 3.0)], base)
    show(P, "stop de protection sans niveau suiveur",
         [(f"sl={s}, tenu jusqu'à 15:59", dict(sl_mult=s, trail=0)) for s in (0.25, 0.4, 0.6, 1.0, 1.5)], base)
    show(P, "régime de volatilité (volreg = mouvement typique 14 j / médiane 250 j)",
         [("tous", {}), ("volreg>=0.8", dict(vol_min=0.8)), ("volreg>=1.0", dict(vol_min=1.0)), ("volreg>=1.2", dict(vol_min=1.2)),
          ("volreg<1.0", dict(vol_max=1.0)), ("volreg<0.8", dict(vol_max=0.8))], base)
    show(P, "fenêtre d'entrée",
         [("10:00-15:30", {}), ("10:00-14:00", dict(t_last=270)), ("10:00-12:00", dict(t_last=150)), ("11:00-15:30", dict(t_first=90)),
          ("12:00-15:30", dict(t_first=150)), ("14:00-15:30", dict(t_first=270)), ("09:45-15:30 (P_in=15)", dict(t_first=15, P_in=15))], base)
    show(P, "nombre de trades par jour / retournement",
         [("max 1", dict(max_tr=1)), ("max 2", dict(max_tr=2)), ("max 3", dict(max_tr=3)), ("max 3 sans retournement", dict(allow_rev=0)),
          ("longs seuls", dict(side=1)), ("shorts seuls", dict(side=-1))], base)
    show(P, "mémoire de la bande (séances)", [], base)
    for nl in (7, 14, 30, 60):
        P.set_nlook(nl)
        t, s = run(P, cand="C1", note="explore4 nlook", **base)
        print(f"  nlook={nl:<28d} {fmt(s)}")
    print(f"\nessais journalisés à ce stade : {n_trials()}")


if __name__ == "__main__":
    main()
