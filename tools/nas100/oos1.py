#!/usr/bin/env python3
"""Premier regard hors échantillon (2019-01 -> 2025-06) de la règle C1G v1, paramètres figés (JOURNAL_ESSAIS.md §2)."""
import numpy as np
from engine import load_prep, run, fmt, by_year, stats, n_trials

REL = dict(slip_pts=0.0, slip_rel=0.1e-4, sslip_pts=0.0, sslip_rel=0.2e-4)
V1 = dict(anchor="open", gap_min=0.1, k_in=1.0, k_out=1.0, sl_mult=0.5, trail=2, max_tr=2, t_last=330, t_exit=385)

if __name__ == "__main__":
    # historique chargé depuis 2017 pour amorcer les moyennes ; statistiques sur 2019+ seulement
    for cost in ("hist", "rel"):
        P = load_prep("2017-06-01", "2025-07-01", cost=cost, spread_bp=0.65)
        P.ok &= P.dates >= "2019-01-01"
        kw = dict(V1) if cost == "hist" else dict(V1, **REL)
        print(f"\n===== coût {'réel du flux (points)' if cost == 'hist' else 'actuel transposé (0,65 pb)'} — {int(P.ok.sum())} jours, 2019-01 -> 2025-06")
        t, s = run(P, cand="C1G", note="OOS v1", **kw)
        print("  C1G v1                         ", fmt(s))
        print("     par année :", by_year(t))
        t0, s0 = run(P, cand="C1", note="OOS publiée", **dict(kw, anchor="pub", gap_min=-1.0))
        print("  règle publiée (sans filtre)    ", fmt(s0))
        g = P.gap[t0.day.values] / P.dv[t0.day.values]
        al = (np.sign(g) == t0.dir.values) & (np.abs(g) >= 0.1)
        print("     dont sens de l'écart        ", fmt(stats(t0[al], ndays=int(P.ok.sum()))))
        print("     dont contre-sens / sans écart", fmt(stats(t0[~al], ndays=int(P.ok.sum()))))
        for off in (5, 10, 15, 20, 25, 29):
            t1, s1 = run(P, cand="C1G", note="OOS v1 décalage", off=off, t_first=30 + (off if off < 28 else off - 30), **kw)
            print(f"  C1G v1 décalage {off:2d} min         ", fmt(s1))
    print("essais :", n_trials())
