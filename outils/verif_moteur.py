"""JUGE — vérification du moteur rapide (S1) contre le moteur exact au tick, ordre par ordre, sur des ordres au hasard.

Le marché est celui du laboratoire (labo.marche.charger : spread du compte visé selon l'heure et l'agitation).
Les objectifs et les stops sont des multiples du spread du moment (2 à 40 fois), les durées vont de 2 minutes à
1 heure. Les ordres respectent la règle d'admission du laboratoire (labo.marche.limites : le trade tient avant la
fermeture du courtier et avant la fin HABITUELLE de cotation de la source, connue la veille). Un silence imprévu de la
source ne les écarte donc pas : les deux moteurs le traversent et soldent au prix de la reprise, et ces ordres sont
comparés avec les autres (profil « silence_traverse » ; `--silences-seuls` ne garde qu'eux, pour les examiner à part).
Le moteur exact rejoue chaque tick avec un délai de 0, 250 et 1000 millisecondes. On mesure, en spreads de l'ordre :

  * l'écart moyen par ordre ENVOYÉ (moteur rapide − moteur au tick ; un ordre refusé compte 0) : positif = le
    moteur rapide est trop favorable ;
  * le même écart sur des profils fixes (stop serré, stop large, objectif serré, objectif serré avec stop large,
    minutes calmes, minutes agitées, trades courts, trades longs, stop serré en minutes agitées, ordres fermés
    aussitôt, silences traversés) ;
  * le dépassement moyen du stop dans chaque moteur ;
  * la part des ordres au résultat identique à un centième de spread près.

On vérifie aussi que l'échelle de passages (labo/etiquettes.py) redonne exactement les trades du moteur rapide
rejoué sans heure limite (l'échelle ne connaît pas la fin de séance), qu'elle voit les mêmes silences que le marché
(labo.marche.fin_cotation), et que l'heure limite ne change aucun ordre admis.
Le jugement (critère à un seul côté) est rendu par outils/calibrer_moteur.py.

Usage : python outils/verif_moteur.py USTEC 2025-10 [--n 12000] [--silences-seuls]
Écrit rapports/etape1/verif_moteur_<SYM>_<AAAA-MM>[_silences].json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo import etiquettes, horaires, marche, moteur, moteur_ticks  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.donnees.convertir import _filtrer  # noqa: E402

MULTIPLES = np.array([2.0, 3.0, 5.0, 8.0, 12.0, 20.0, 40.0])
DUREES = np.array([120, 600, 1800, 3600])
LATENCES = (0, 250, 1000)
GRAINE = 20261218


def _stat(x: np.ndarray) -> dict:
    n = int(x.shape[0])
    if n == 0:
        return {"n": 0, "ecart": None, "erreur_type": None}
    return {"n": n, "ecart": float(x.mean()), "erreur_type": float(x.std() / np.sqrt(n))}


def tirer_ordres(M: dict, sym: str, n: int, graine: int = GRAINE) -> dict:
    """Tire `n` décisions au hasard (minutes où le courtier est ouvert) et garde celles que le laboratoire admet.

    M : marché du mois (labo.marche.charger). Rend {"ordres" : colonnes des deux moteurs, "ktp", "ksl" : rangs dans
    MULTIPLES, "spread" : spread à la décision, "i0" : seconde de la décision, "n_tires"}. C'est LE tirage du projet :
    outils/verif_mt5.py appelle cette même fonction (même graine, mêmes ordres)."""
    rng = np.random.default_rng(graine)
    minutes = np.unique(M["sec"] // 60) * 60
    minutes = minutes[(minutes > M["sec"][0] + 3600) & (minutes < M["sec"][-1] - 4 * 3600)]
    minutes = minutes[horaires.ouvert(sym, minutes)]
    t_dec = np.sort(rng.choice(minutes, size=min(n, minutes.shape[0]), replace=False))
    n0 = t_dec.shape[0]
    ktp = rng.integers(0, MULTIPLES.shape[0], n0)
    ksl = rng.integers(0, MULTIPLES.shape[0], n0)
    kh = rng.integers(0, DUREES.shape[0], n0)
    sens = rng.choice([-1, 1], size=n0)
    L = marche.limites(M, t_dec, sym)
    garde = L["admis"](DUREES[kh])
    i0 = np.searchsorted(M["sec"], t_dec)
    spread = 2.0 * M["demi"][i0]
    ordres = {"t_dec": t_dec, "sens": sens, "tp": MULTIPLES[ktp] * spread, "sl": MULTIPLES[ksl] * spread, "duree_max": DUREES[kh],
              "t_limite": L["t_limite"]}
    return garder({"ordres": ordres, "ktp": ktp, "ksl": ksl, "spread": spread, "i0": i0, "n_tires": n0}, garde)


def garder(T: dict, masque: np.ndarray) -> dict:
    """Le même tirage, réduit aux ordres du masque."""
    return {k: ({c: x[masque] for c, x in v.items()} if k == "ordres" else v if k == "n_tires" else v[masque]) for k, v in T.items()}


def empreinte_ordres(ordres: dict) -> str:
    """SHA-256 des colonnes d'une liste d'ordres : deux rapports de même empreinte portent sur les mêmes ordres."""
    h = hashlib.sha256()
    for c in ("t_dec", "sens", "tp", "sl", "duree_max", "t_limite"):
        h.update(np.ascontiguousarray(ordres[c], dtype=np.float64 if c in ("tp", "sl") else np.int64).tobytes())
    return h.hexdigest()


def silence_traverse(sec: np.ndarray, r1: dict, r0: dict) -> np.ndarray:
    """Ordres qui ont traversé un silence imprévu dans l'un OU l'autre moteur (choisir d'après un seul moteur
    fausserait la comparaison). L'entrée au tick est ramenée à la seconde cotée qui la précède."""
    te = sec[np.maximum(np.searchsorted(sec, r0["t_entree_ms"] // 1000, side="right") - 1, 0)]
    return ((r1["etat"] > 0) & marche.traverse_silence(sec, r1["t_entree"], r1["t_sortie"])) \
        | ((r0["etat"] > 0) & marche.traverse_silence(sec, te, r0["t_sortie_ms"] // 1000))


def verifier(sym: str, mois: str, n: int = 12000, silences_seuls: bool = False) -> dict:
    y, m = (int(x) for x in mois.split("-"))
    debut = f"{y:04d}-{m:02d}-01"
    fin = f"{y + (m == 12):04d}-{m % 12 + 1:02d}-01"
    M = marche.charger(sym, debut, fin, scenario="base", motif="verif_moteur")
    t, bid, ask, _ = acces.lire_ticks(sym, y, m, "verif_moteur")
    g, *_ = _filtrer(t, bid, ask, 0.003)
    t, bid, ask = t[g], bid[g], ask[g]
    mid = 0.5 * (bid + ask)
    # demi-spread du compte visé à chaque tick : celui de sa seconde dans le marché du laboratoire
    sec_t = t // 1000
    idx = np.minimum(np.searchsorted(M["sec"], sec_t), M["sec"].shape[0] - 1)
    exact = M["sec"][idx] == sec_t
    idx[~exact] = np.maximum(idx[~exact] - 1, 0)
    demi_t = M["demi"][idx]

    T = tirer_ordres(M, sym, 10 ** 9 if silences_seuls else n)      # silences seuls : on cherche dans toutes les minutes
    pm = marche.parametres_moteur()
    lat_ref = int(marche.config()["latence_reference_ms"])

    def silences(ordres: dict, r1: dict) -> np.ndarray:
        r0 = moteur_ticks.simuler_ticks(t, mid, demi_t, ordres, latence_ms=lat_ref, dist_min=pm["dist_min"])
        return silence_traverse(M["sec"], r1, r0)

    if silences_seuls:
        T = garder(T, silences(T["ordres"], moteur.simuler(M, T["ordres"], **pm)))
    ordres, ktp, ksl, spread = T["ordres"], T["ktp"], T["ksl"], T["spread"]
    t_dec, s, sl, duree = ordres["t_dec"], ordres["sens"], ordres["sl"], ordres["duree_max"]
    agit = M["agitation"][T["i0"]]
    n = t_dec.shape[0]
    if n == 0:
        return {"symbole": sym, "mois": mois, "n_ordres": 0, "n_tires": int(T["n_tires"]), "silences_seuls": bool(silences_seuls)}
    r1 = moteur.simuler(M, ordres, **pm)
    traverse = silences(ordres, r1)
    pnl1 = np.where(r1["etat"] > 0, s * (r1["prix_sortie"] - r1["prix_entree"]), 0.0)
    res = {"symbole": sym, "mois": mois, "n_ordres": int(n), "n_tires": int(T["n_tires"]), "empreinte_ordres": empreinte_ordres(ordres), "spread_annonce": float(marche.couts.spread_annonce(sym)),
           "spread_median_des_ordres": float(np.median(spread)), "ticks": int(t.shape[0]),
           "ticks_par_seconde_active": float(t.shape[0] / M["sec"].shape[0]),
           "ticks_sans_seconde_dans_s1": int((~exact).sum()), "k_gliss": marche.config()["k_gliss"],
           "glissement_stop_median_points": float(np.median(M["gliss"])), "silences_seuls": bool(silences_seuls), "silences_traverses": int(traverse.sum()),
           "codes_s1": {moteur.MOTIFS[int(c)]: int((r1["etat"] == c).sum()) for c in np.unique(r1["etat"])}}
    q_calme, q_agite = np.quantile(agit, [0.5, 0.9])
    profils = {
        "tous": np.ones(n, bool), "stop_serre": MULTIPLES[ksl] <= 3.0, "stop_large": MULTIPLES[ksl] >= 12.0,
        "objectif_serre": MULTIPLES[ktp] <= 3.0, "objectif_large": MULTIPLES[ktp] >= 12.0,
        "objectif_serre_stop_large": (MULTIPLES[ktp] <= 3.0) & (MULTIPLES[ksl] >= 12.0),      # scalpeur à fort taux de réussite
        "minutes_calmes": agit <= q_calme, "minutes_agitees": agit >= q_agite,
        "court_120s": duree == 120, "long_3600s": duree == 3600,
        "serre_et_agite": (MULTIPLES[ksl] <= 3.0) & (agit >= q_agite),
        "ferme_aussitot_s1": r1["etat"] == moteur.IMMEDIAT, "silence_traverse": traverse,
    }
    for lat in LATENCES:
        r0 = moteur_ticks.simuler_ticks(t, mid, demi_t, ordres, latence_ms=lat, dist_min=pm["dist_min"])
        pnl0 = np.where(r0["etat"] > 0, s * (r0["prix_sortie"] - r0["prix_entree"]), 0.0)
        ex1, ex0 = r1["etat"] > 0, r0["etat"] > 0
        deux = ex1 & ex0
        dt = (pnl1 - pnl0) / spread                 # par ordre envoyé, en spreads de l'ordre
        e1 = np.where(r1["etat"] == 3, 2, np.where(r1["etat"] == 5, 4, r1["etat"]))
        e0 = np.where(r0["etat"] == 5, 4, r0["etat"])
        st1 = (r1["etat"] == 2) | (r1["etat"] == 3)
        st0 = r0["etat"] == 2
        dep1 = (np.abs(r1["prix_sortie"] - (r1["prix_ref"] - s * sl)) / spread)[st1]
        dep0 = (np.abs(r0["prix_sortie"] - (r0["prix_ref"] - s * sl)) / spread)[st0]
        res[f"latence_{lat}ms"] = {
            "executes_s1": int(ex1.sum()), "executes_ticks": int(ex0.sum()), "executes_les_deux": int(deux.sum()),
            "meme_issue_part": float((e1[deux] == e0[deux]).mean()) if deux.any() else None,
            "resultat_identique_part": float((np.abs(dt[deux]) < 0.01).mean()) if deux.any() else None,
            "ecart_par_ordre_envoye_en_spreads": float(dt.mean()),
            "erreur_type_par_ordre_envoye_en_spreads": float(dt.std() / np.sqrt(max(1, n))),
            "ecart_executes_les_deux_en_spreads": float(dt[deux].mean()) if deux.any() else None,
            "ecart_quantiles_1_25_50_75_99_en_spreads": [float(x) for x in np.quantile(dt, [0.01, 0.25, 0.5, 0.75, 0.99])],
            "win_rate_s1": float((pnl1[ex1] > 0).mean()), "win_rate_ticks": float((pnl0[ex0] > 0).mean()),
            "depassement_moyen_stop_s1_en_spreads": float(dep1.mean()) if dep1.shape[0] else None,
            "depassement_moyen_stop_ticks_en_spreads": float(dep0.mean()) if dep0.shape[0] else None,
            "stops_s1": int(st1.sum()), "stops_ticks": int(st0.sum()),
            "profils": {nom: _stat(dt[msk]) for nom, msk in profils.items()},
        }
    # cohérence échelle de passages <-> moteur rapide (mêmes règles)
    cm = marche.config()
    ech = etiquettes.echelle(M, t_dec, spread, MULTIPLES, MULTIPLES, DUREES, trou_s=int(cm["trou_s"]),
                             marge_s=int(cm["marge_admission_s"]) + 60)
    pnl_e = np.full(n, np.nan)
    code_e = np.zeros(n, np.int8)
    for sens_ in (-1, 1):
        for i in range(MULTIPLES.shape[0]):
            for j in range(MULTIPLES.shape[0]):
                for h in range(DUREES.shape[0]):
                    msk = (s == sens_) & (ktp == i) & (ksl == j) & (duree == DUREES[h])
                    if msk.any():
                        pp, cc, _ = etiquettes.issue(ech, i, j, h, sens_)
                        pnl_e[msk] = pp[msk]
                        code_e[msk] = cc[msk]
    # l'échelle ne connaît pas l'heure limite de séance : on la compare au moteur rapide rejoué SANS heure limite,
    # sur toutes les décisions tirées (les deux doivent donner exactement les mêmes trades)
    r2 = moteur.simuler(M, {k: v for k, v in ordres.items() if k != "t_limite"}, sans_limite=True, **pm)
    ok = (r2["etat"] > 0) & np.isfinite(pnl_e)
    p1 = s * (r2["prix_sortie"] - r2["prix_entree"])
    de = (pnl_e - p1)[ok]
    e1 = np.where(r2["etat"] == 3, 2, np.where((r2["etat"] == 5) | (r2["etat"] == 6), 4, r2["etat"]))
    # sur les décisions admises, l'heure limite ne joue jamais : le moteur avec et sans heure limite est le même
    limite_joue = int(((r1["etat"] != r2["etat"]) | (np.abs(r1["prix_sortie"] - r2["prix_sortie"]) > 1e-9)).sum())
    # silences : l'échelle et le marché doivent dire de la même façon si la source se tait avant la fin du trade
    horizon = duree + int(cm["marge_admission_s"])
    muet_e = ech["t_trou"].astype(np.int64) <= horizon
    muet_m = marche.fin_cotation(M["sec"], t_dec) - t_dec <= horizon
    res["echelle_vs_moteur_s1"] = {
        "n": int(ok.sum()), "identiques_part": float((np.abs(de) < 1e-4).mean()) if ok.any() else None,
        "codes_differents": int((e1[ok] != code_e[ok]).sum()),
        "ecart_moyen_points": float(de.mean()) if ok.any() else None, "ecart_abs_max_points": float(np.abs(de).max()) if ok.any() else None,
        "executes_moteur_seul": int(((r2["etat"] > 0) & ~np.isfinite(pnl_e)).sum()),
        "executes_echelle_seule": int(((r2["etat"] == 0) & np.isfinite(pnl_e)).sum()),
        "ordres_admis_changes_par_l_heure_limite": limite_joue,
        "silences_differents": int((ech["valide"] & (muet_e != muet_m)).sum()),
    }
    return res


def chemin_rapport(sym: str, mois: str, silences_seuls: bool = False) -> Path:
    return RACINE / "rapports" / "etape1" / f"verif_moteur_{sym}_{mois}{'_silences' if silences_seuls else ''}.json"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("sym")
    p.add_argument("mois")
    p.add_argument("--n", type=int, default=12000)
    p.add_argument("--silences-seuls", action="store_true", help="ne garder que les ordres qui traversent un silence imprévu (rapport à part)")
    a = p.parse_args()
    try:
        res = verifier(a.sym, a.mois, a.n, a.silences_seuls)
    except (OSError, ValueError, KeyError) as e:              # mois absent, symbole inconnu, zone interdite : rien n'est écrit
        print("REFUS :", str(e.args[0]) if e.args else e)
        return 4
    out = chemin_rapport(a.sym, a.mois, a.silences_seuls)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    if not res["n_ordres"]:
        print(f"{a.sym} {a.mois} : aucun ordre à comparer")
        return 0
    l = res["latence_250ms"]
    print(f"{a.sym} {a.mois} : écart par ordre envoyé {l['ecart_par_ordre_envoye_en_spreads']:+.4f} ± "
          f"{l['erreur_type_par_ordre_envoye_en_spreads']:.4f} spread, même issue {l['meme_issue_part']:.4f}, "
          f"résultat identique {l['resultat_identique_part']:.4f}, échelle identique {res['echelle_vs_moteur_s1']['identiques_part']:.4f} "
          f"({res['echelle_vs_moteur_s1']['codes_differents']} codes différents)")
    for nom, v in l["profils"].items():
        if v["n"]:
            print(f"    {nom:20s} n={v['n']:6d}  {v['ecart']:+.4f} ± {v['erreur_type']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
