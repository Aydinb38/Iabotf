"""Vérification du moteur rapide (S1) contre le moteur exact au tick, ordre par ordre, sur des ordres tirés au hasard.

Les objectifs et les stops sont des multiples du spread de l'indice (2 à 40 fois), les durées vont de 2 minutes à
1 heure. Le moteur exact rejoue chaque tick avec un délai de 0, 250 et 1000 millisecondes. On compare :
  * ordre par ordre, sur les ordres exécutés par les deux moteurs (même issue ? même gain ?) ;
  * le gain moyen par ordre ENVOYÉ (un ordre refusé compte 0) : c'est le biais total du moteur rapide.
On vérifie aussi que l'échelle de passages (labo/etiquettes.py) donne exactement les trades du moteur rapide.

Usage : python outils/verif_moteur.py USTEC 2025-04 [--n 12000] [--avec-trous]
Écrit rapports/etape1/verif_moteur_<SYM>_<AAAA-MM>[_trous].json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo import couts, etiquettes, marche, moteur, moteur_ticks  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.donnees.convertir import _filtrer  # noqa: E402
from labo.donnees.exness import lire_zip  # noqa: E402
from outils import scelle  # noqa: E402

MULTIPLES = np.array([2.0, 3.0, 5.0, 8.0, 12.0, 20.0, 40.0])
DUREES = np.array([120, 600, 1800, 3600])


def verifier(sym: str, mois: str, n: int = 12000, avec_trous: bool = False, k_gliss: float | None = None) -> dict:
    y, m = (int(x) for x in mois.split("-"))
    debut = f"{y:04d}-{m:02d}-01"
    fin = f"{y + (m == 12):04d}-{m % 12 + 1:02d}-01"
    scelle.verifier(acces._s(debut), acces._s(fin), "verif_moteur")
    spread = couts.spread_annonce(sym)
    demi_v = 0.5 * spread
    z = RACINE / "donnees" / "brut" / sym / f"Exness_{sym}_{y}_{m:02d}.zip"
    t, bid, ask, _ = lire_zip(z)
    g, *_ = _filtrer(t, bid, ask, 0.003)
    t, bid, ask = t[g], bid[g], ask[g]
    mid = 0.5 * (bid + ask)
    demi_t = np.full(t.shape[0], demi_v)
    M = acces.charger_milieu(sym, debut, fin, "verif_moteur")
    M["demi"] = np.full(M["sec"].shape[0], demi_v)
    conf = marche.config()
    k = conf["k_gliss"] if k_gliss is None else k_gliss
    M["gliss"] = moteur.glissement_stop(M, k, conf["demi_vie_gliss"])
    rng = np.random.default_rng(20261218)
    minutes = np.unique(M["sec"] // 60) * 60
    minutes = minutes[(minutes > M["sec"][0] + 3600) & (minutes < M["sec"][-1] - 4 * 3600)]
    if not avec_trous:
        # on écarte les décisions à moins de 2 heures d'un trou de cotation (> 120 s) : cas vérifiés à part (--avec-trous)
        trous = M["sec"][1:][np.diff(M["sec"]) > 120]
        prochain = trous[np.minimum(np.searchsorted(trous, minutes), trous.shape[0] - 1)]
        minutes = minutes[(prochain - minutes > 7500) | (prochain < minutes)]
    t_dec = np.sort(rng.choice(minutes, size=min(n, minutes.shape[0]), replace=False))
    n = t_dec.shape[0]
    tp = rng.choice(MULTIPLES, size=n) * spread
    sl = rng.choice(MULTIPLES, size=n) * spread
    ordres = {"t_dec": t_dec, "sens": rng.choice([-1, 1], size=n), "tp": tp, "sl": sl, "duree_max": rng.choice(DUREES, size=n)}
    r1 = moteur.simuler(M, ordres, attente_max=conf["attente_max"])
    s = ordres["sens"]
    pnl1 = np.where(r1["etat"] > 0, s * (r1["prix_sortie"] - r1["prix_entree"]), 0.0)
    res = {"symbole": sym, "mois": mois, "n_ordres": int(n), "spread": spread, "ticks": int(t.shape[0]),
           "ticks_par_seconde_active": float(t.shape[0] / M["sec"].shape[0]), "k_gliss": k,
           "glissement_stop_median_points": float(np.median(M["gliss"])), "avec_trous": bool(avec_trous)}
    for lat in (0, 250, 1000):
        r0 = moteur_ticks.simuler_ticks(t, mid, demi_t, ordres, latence_ms=lat)
        pnl0 = np.where(r0["etat"] > 0, s * (r0["prix_sortie"] - r0["prix_entree"]), 0.0)
        ex1, ex0 = r1["etat"] > 0, r0["etat"] > 0
        deux = ex1 & ex0
        d = (pnl1 - pnl0)[deux]
        dt = pnl1 - pnl0
        e1 = np.where(r1["etat"] == 3, 2, r1["etat"])
        serres = deux & (sl <= 3.0 * spread + 1e-9)
        res[f"latence_{lat}ms"] = {
            "executes_s1": int(ex1.sum()), "executes_ticks": int(ex0.sum()), "executes_les_deux": int(deux.sum()),
            "meme_issue_part": float((e1[deux] == r0["etat"][deux]).mean()),
            "pnl_moyen_s1_points": float(pnl1[deux].mean()), "pnl_moyen_ticks_points": float(pnl0[deux].mean()),
            "ecart_moyen_points": float(d.mean()), "ecart_erreur_type_points": float(d.std() / np.sqrt(max(1, d.shape[0]))),
            "ecart_moyen_en_spreads": float(d.mean() / spread),
            "ecart_erreur_type_en_spreads": float(d.std() / np.sqrt(max(1, d.shape[0])) / spread),
            "ecart_stops_serres_en_spreads": float((pnl1 - pnl0)[serres].mean() / spread) if serres.any() else None,
            "ecart_par_ordre_envoye_en_spreads": float(dt.mean() / spread),
            "erreur_type_par_ordre_envoye_en_spreads": float(dt.std() / np.sqrt(n) / spread),
            "ecart_quantiles_1_25_50_75_99_points": [float(x) for x in np.quantile(d, [0.01, 0.25, 0.5, 0.75, 0.99])],
            "win_rate_s1": float((pnl1[deux] > 0).mean()), "win_rate_ticks": float((pnl0[deux] > 0).mean()),
            "depassement_moyen_stop_ticks_points": float(np.abs(r0["prix_sortie"] - (r0["prix_ref"] - s * sl))[r0["etat"] == 2].mean()),
            "depassement_moyen_stop_s1_points": float(np.abs(r1["prix_sortie"] - (r1["prix_ref"] - s * sl))[(r1["etat"] == 2) | (r1["etat"] == 3)].mean()),
        }
    # cohérence échelle de passages <-> moteur rapide (mêmes règles)
    ech = etiquettes.echelle(M, t_dec, spread, MULTIPLES, MULTIPLES, DUREES, attente_max=conf["attente_max"])
    ktp = np.searchsorted(MULTIPLES * spread, tp - 1e-9)
    ksl = np.searchsorted(MULTIPLES * spread, sl - 1e-9)
    kh = np.searchsorted(DUREES, ordres["duree_max"])
    pnl_e = np.full(n, np.nan)
    for sens in (-1, 1):
        for i in range(MULTIPLES.shape[0]):
            for j in range(MULTIPLES.shape[0]):
                for h in range(DUREES.shape[0]):
                    msk = (s == sens) & (ktp == i) & (ksl == j) & (kh == h)
                    if msk.any():
                        pp, _, _ = etiquettes.issue(ech, i, j, h, sens)
                        pnl_e[msk] = pp[msk]
    ok = (r1["etat"] > 0) & np.isfinite(pnl_e)
    p1 = s * (r1["prix_sortie"] - r1["prix_entree"])
    de = (pnl_e - p1)[ok]
    res["echelle_vs_moteur_s1"] = {"n": int(ok.sum()), "identiques_part": float((np.abs(de) < 1e-6).mean()),
                                    "ecart_moyen_points": float(de.mean()), "ecart_abs_max_points": float(np.abs(de).max()),
                                    "executes_moteur_seul": int(((r1["etat"] > 0) & ~np.isfinite(pnl_e)).sum()),
                                    "executes_echelle_seule": int(((r1["etat"] == 0) & np.isfinite(pnl_e)).sum())}
    return res


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("sym")
    p.add_argument("mois")
    p.add_argument("--n", type=int, default=12000)
    p.add_argument("--avec-trous", action="store_true")
    p.add_argument("--k-gliss", type=float, default=None)
    a = p.parse_args()
    res = verifier(a.sym, a.mois, a.n, a.avec_trous, a.k_gliss)
    out = RACINE / "rapports" / "etape1" / f"verif_moteur_{a.sym}_{a.mois}{'_trous' if a.avec_trous else ''}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    l = res["latence_250ms"]
    print(f"{a.sym} {a.mois} : écart {l['ecart_moyen_en_spreads']:+.4f} ± {l['ecart_erreur_type_en_spreads']:.4f} spread "
          f"(par ordre envoyé {l['ecart_par_ordre_envoye_en_spreads']:+.4f}), même issue {l['meme_issue_part']:.4f}, "
          f"échelle identique {res['echelle_vs_moteur_s1']['identiques_part']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
