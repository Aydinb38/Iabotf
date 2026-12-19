"""Mesure (zone de recherche) : spread de la source rapporté à sa médiane de l'heure, selon l'agitation du modèle.

Sert à régler la pente « spread selon l'agitation » du modèle de coûts (labo/config/couts.json, D030).

    python3 -m labo.mesures.spread_agitation rapports/etape1/spread_agitation.json USTEC:2022-03-01:2022-04-01 ...
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from labo import couts  # noqa: E402
from labo.donnees import acces  # noqa: E402

def mesurer(sym, debut, fin):
    m = acces.charger_milieu(sym, debut, fin, "mesure agitation", elan_jours=4, mois_absents="tolerer")
    r = couts.agitation(m)
    a = int(np.searchsorted(m["sec"], acces._s(debut)))
    sec, r, sp = m["sec"][a:], r[a:], m["spread_source"][a:]
    heure = (sec // 3600) % 24
    rel = np.full(sp.shape[0], np.nan)
    for h in range(24):
        k = heure == h
        if k.sum() > 100:
            med = np.median(sp[k])
            if med > 0:
                rel[k] = sp[k] / med
    ok = np.isfinite(rel)
    bornes = [0, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0, 6.0, 1e9]
    lignes = []
    for x, y in zip(bornes[:-1], bornes[1:]):
        k = ok & (r >= x) & (r < y)
        if k.sum() > 200:
            lignes.append({"de": x, "a": (y if y < 1e8 else None), "part": float(k.sum() / ok.sum()), "agitation_moyenne": float(r[k].mean()),
                           "spread_relatif_moyen": float(rel[k].mean())})
    haut = ok & (r >= 1.25)
    pente = float(np.sum((rel[haut] - 1) * (r[haut] - 1)) / np.sum((r[haut] - 1) ** 2)) if haut.sum() > 500 else None
    return {"symbole": sym, "debut": debut, "fin": fin, "secondes": int(ok.sum()), "spread_source_median": float(np.median(sp)),
            "variation_spread_source": float(np.std(sp) / np.mean(sp)), "agitation_mediane": float(np.median(r)),
            "agitation_p99": float(np.quantile(r, 0.99)), "facteur_moyen_base": float(couts.facteur_agitation(r, "base").mean()),
            "pente_mesuree": pente, "tranches": lignes}

if __name__ == "__main__":
    res = []
    for arg in sys.argv[2:]:
        sym, debut, fin = arg.split(":")
        x = mesurer(sym, debut, fin)
        res.append(x)
        print(f"{sym} {debut[:7]} spread source {x['spread_source_median']:.2f} (variation {x['variation_spread_source']:.2f}) | agitation médiane {x['agitation_mediane']:.2f} p99 {x['agitation_p99']:.2f} | facteur moyen {x['facteur_moyen_base']:.4f} | pente {x['pente_mesuree']}", flush=True)
    json.dump({"note": "Spread réel de la source (rapporté à sa médiane de la même heure) selon l'agitation du modèle de coûts ; pente = régression par l'origine de (spread relatif − 1) sur (agitation − 1) pour agitation >= 1,25.", "mesures": res}, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
