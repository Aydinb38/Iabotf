"""Mesure (zone de recherche) : de combien un stop honnête est-il dépassé, en spreads ? (remarque M10 de la relecture)

Ordres au hasard, une position à la fois, objectif = 2 fois le stop, sortie au temps 300 s, moteur du laboratoire.
Pour chaque mois et chaque distance de stop (2, 3 et 5 spreads), on compte la part des ordres dont la sortie se fait
au-delà du stop de plus de max(moitié de la distance, K spreads), sans motif « gap ». Le juge (outils/interdits.py)
rejette une liste quand cette part dépasse 1 % : K est choisi pour que les listes honnêtes passent avec de la marge,
même pendant le mois le plus agité des données et même pour une stratégie qui ne trade que dans les minutes les
plus agitées (sélection « agite »).

    python3 -m labo.mesures.stop_cache rapports/etape1/stop_cache.json USTEC:2020-03-01:2020-04-01 ...
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from labo import horaires, marche, moteur  # noqa: E402
from outils import interdits  # noqa: E402
from outils.temps import jour_de_seance  # noqa: E402

K_ESSAYES = (1, 2, 3, 4, 6, 8)


def essai(sym, debut, fin, mult_sl, duree=300, graine=1, selection="tous"):
    """selection : « tous » (toutes les minutes admises) ou « agite » (le dixième des minutes les plus agitées :
    profil d'une stratégie qui ne trade que quand le marché bouge)."""
    m = marche.charger(sym, debut, fin, "base", motif="mesure stop caché")
    sec = m["sec"]
    rng = np.random.default_rng(graine)
    minutes = np.unique(sec // 60 * 60)
    minutes = minutes[horaires.bornes(sym, minutes)[0]]
    lim = marche.limites(m, minutes, sym)
    ok = lim["admis"](duree)
    if selection == "agite":
        ag = m["agitation"][np.minimum(np.searchsorted(sec, minutes), sec.shape[0] - 1)]
        ok &= ag >= np.quantile(ag[ok], 0.9)
    t, tl = minutes[ok], lim["t_limite"][ok]
    sp = 2 * m["demi"][np.searchsorted(sec, t)]
    sens = rng.choice(np.array([-1, 1]), size=t.shape[0])
    o = {"t_dec": t, "sens": sens, "sl": mult_sl * sp, "tp": 2 * mult_sl * sp, "duree_max": np.full(t.shape[0], duree), "t_limite": tl}
    r = moteur.simuler(m, o, **marche.parametres_moteur())
    pris = moteur.portefeuille(r, o, jour_de_seance(t), max_positions=1)
    tb = moteur.vers_table(r, o, selection=pris, sec=sec)
    pe, ps, s, sl0 = (tb[c].to_numpy() for c in ("prix_entree", "prix_sortie", "sens", "sl_initial"))
    dist0 = s * (pe - sl0)
    dep = s * (sl0 - ps)
    spread = tb.cout_spread_frac.to_numpy() * pe
    gap = tb.motif.str.contains("gap").to_numpy()
    stop = (tb.motif == "stop").to_numpy()
    q = dep[stop] / spread[stop]
    out = {"symbole": sym, "debut": debut, "fin": fin, "selection": selection, "stop_en_spreads": mult_sl, "ordres": int(len(tb)),
           "stops": int(stop.sum()),
           "stops_sur_saut": int(gap.sum()), "fermes_aussitot": int((tb.motif == "ferme_aussitot").sum()),
           "part_ancienne_regle_1_5_fois_la_distance": float(((dep > 0.5 * dist0 + 1e-9) & ~gap).mean()),
           "part_au_dela_selon_K": {str(K): float(((dep > np.maximum(0.5 * dist0, K * spread) + 1e-9) & ~gap).mean()) for K in K_ESSAYES},
           "depassement_des_stops_en_spreads": {"moyenne": float(q.mean()), "p90": float(np.quantile(q, 0.9)),
                                                "p99": float(np.quantile(q, 0.99)), "max": float(q.max())} if q.size else None,
           "infractions_du_juge": interdits.controler(tb)}
    return out


if __name__ == "__main__":
    res = []
    for arg in sys.argv[2:]:
        sym, debut, fin = arg.split(":")
        for selection in ("tous", "agite"):
            for ms in (2, 3, 5):
                x = essai(sym, debut, fin, ms, selection=selection)
                res.append(x)
                print(sym, debut[:7], selection, "stop", ms, "n", x["ordres"], "| ancienne règle",
                      round(100 * x["part_ancienne_regle_1_5_fois_la_distance"], 2), "% | selon K",
                      {k: round(100 * v, 2) for k, v in x["part_au_dela_selon_K"].items()}, "| juge :", x["infractions_du_juge"] or "OK", flush=True)
    pire = {str(K): max(x["part_au_dela_selon_K"][str(K)] for x in res) for K in K_ESSAYES}
    json.dump({"note": "Part des ordres honnêtes dont la sortie dépasse le stop de plus de max(moitié de la distance, K spreads), "
                       "sans motif gap. Seuil du juge : 1 % des ordres. K retenu : " + f"{interdits.SPREADS_AU_DELA:g}.",
               "K_retenu": interdits.SPREADS_AU_DELA, "seuil_part_ordres": interdits.PART_ORDRES_AU_DELA,
               "pire_part_selon_K": pire, "mesures": res}, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
    print("pire part selon K :", {k: round(100 * v, 3) for k, v in pire.items()})
