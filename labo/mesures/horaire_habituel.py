"""Mesure — choix des réglages de l'horaire habituel de la source (labo/marche.py, `_habitudes`).

    python3 labo/mesures/horaire_habituel.py [--fils 2]      -> rapports/etape1/horaire_habituel.json

Question : la fin utilisable d'une décision ne doit rien lire du futur. Elle s'appuie donc sur l'horaire HABITUEL de la
source, tiré des journées précédentes. Quel réglage décrit le mieux l'horaire réel ? Pour chaque indice, on prend une
décision par minute cotée pendant les fenêtres officielles du courtier (zone de recherche, 2022 → 2025) et on compte :
  part_admise  : décisions admises par la règle / décisions qui tiennent dans la fenêtre officielle ;
  part_piegee  : parmi les admises, celles dont le trade rencontre un silence de plus de `trou_s` avant son échéance
                 (silence que l'horaire habituel n'annonçait pas) ;
  et les mêmes comptes pour deux repères : la fenêtre officielle seule (aucune connaissance de la source) et
  l'ancienne règle, qui lisait le prochain silence (connaissance du futur : aucun trade piégé, par construction).

CRITÈRE ÉCRIT AVANT LA MESURE : on retient le réglage dont la part de trades piégés (durée 1 800 s, moyenne simple
des indices) est la plus basse parmi ceux qui admettent au moins 97 % de ce qu'admet le plus accueillant ;
à égalité (écart de moins d'un dixième en valeur relative), le plus simple (moins de fuseaux, pas de jour de semaine).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from labo import couts, horaires, marche  # noqa: E402
from labo.donnees import acces  # noqa: E402
from outils.temps import jour_de_seance  # noqa: E402

SORTIE = RACINE / "rapports" / "etape1" / "horaire_habituel.json"
DUREES = (600, 1800, 7200)
TOUS = ["NY", "UTC", "UE", "SYD"]
REGLAGES = {}
for jours, part in ((5, 0.8), (10, 0.7), (10, 0.9), (20, 0.7)):
    for meme in (0, 3):
        for fus in (["NY"], TOUS):
            REGLAGES[f"{jours}j_{int(part * 100)}%_{'semaine' if meme else 'sans-semaine'}_{len(fus)}fuseaux"] = {
                "jours": jours, "part": part, "jours_min": max(3, jours // 2), "meme_jour": meme, "meme_jour_min": 2 if meme else 0,
                "secondes_min": 3600, "fuseaux": fus}
SIMPLICITE = {n: (len(r["fuseaux"]) > 1) + (r["meme_jour"] > 0) for n, r in REGLAGES.items()}


def _s(iso: str) -> int:
    return (dt.date.fromisoformat(iso) - dt.date(1970, 1, 1)).days * 86400


def mesurer(sym: str) -> dict:
    c = couts.config()["symboles"][sym]
    debut = "2022-01-01" if c.get("source", "exness") == "exness" else "2024-04-01"
    cm = marche.config()
    trou, marge = int(cm["trou_s"]), int(cm["marge_admission_s"])
    comptes = {n: {str(d): np.zeros(3) for d in DUREES} for n in REGLAGES}      # admises, piégées, admises ∩ ancienne règle
    reperes = {str(d): np.zeros(4) for d in DUREES}                             # officielles, piégées (officielle seule), ancienne règle, minutes
    for an in range(int(debut[:4]), 2026):
        a = max(debut, f"{an}-01-01")
        b = f"{an + 1}-01-01" if an < 2025 else "2025-12-01"
        avant = (dt.date.fromisoformat(a).replace(day=1) - dt.timedelta(days=1)).replace(day=1).isoformat()
        sec = acces.charger_s1(sym, avant, b, motif="mesure de l'horaire habituel", mois_absents="tolerer")["sec"]
        mn, prem = np.unique(sec // 60, return_index=True)
        t = sec[prem]
        t = t[t >= _s(a)]
        ouvert, _d, fin_f = horaires.bornes(sym, t)
        t, fin_f = t[ouvert], fin_f[ouvert]
        fin_c = marche.fin_cotation(sec, t, trou)
        j_a, j_b = int(jour_de_seance(_s(a))), int(jour_de_seance(_s(b) - 1))
        for d in DUREES:
            off = t + d + marge <= fin_f
            vieux = off & (t + d + marge <= fin_c)
            reperes[str(d)] += [off.sum(), (off & (fin_c < t + d)).sum(), vieux.sum(), t.shape[0]]
        for n, r in REGLAGES.items():
            hj, hf = marche._habitudes(sec, j_a, j_b, r, trou)
            fin_h = marche.fin_habituelle({"hab_jour": hj, "hab_fin": hf}, t)
            fin = np.where(fin_h >= 0, np.minimum(fin_f, fin_h), -1)
            for d in DUREES:
                adm = (fin >= 0) & (t + d + marge <= fin)
                comptes[n][str(d)] += [adm.sum(), (adm & (fin_c < t + d)).sum(), (adm & (t + d + marge <= fin_c)).sum()]
    res = {"reperes": {}, "reglages": {}}
    for d in DUREES:
        o, p, v, _n = reperes[str(d)]
        res["reperes"][str(d)] = {"decisions_fenetre_officielle": int(o), "part_piegee_fenetre_seule": float(p / max(o, 1)),
                                  "part_admise_ancienne_regle": float(v / max(o, 1))}
    for n in REGLAGES:
        res["reglages"][n] = {}
        for d in DUREES:
            adm, pie, commun = comptes[n][str(d)]
            o, _p, v, _n = reperes[str(d)]
            res["reglages"][n][str(d)] = {"part_admise": float(adm / max(o, 1)), "part_piegee": float(pie / max(adm, 1)),
                                          "part_de_l_ancienne_regle_gardee": float(commun / max(v, 1))}
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fils", type=int, default=2)
    a = ap.parse_args()
    t0 = time.time()
    syms = list(couts.config()["symboles"])
    with ProcessPoolExecutor(max_workers=a.fils) as ex:
        par = dict(zip(syms, ex.map(mesurer, syms)))
    moy = {}
    for n in REGLAGES:
        moy[n] = {str(d): {k: float(np.mean([par[s]["reglages"][n][str(d)][k] for s in syms])) for k in ("part_admise", "part_piegee", "part_de_l_ancienne_regle_gardee")}
                  for d in DUREES}
    rep = {str(d): {k: float(np.mean([par[s]["reperes"][str(d)][k] for s in syms])) for k in ("part_piegee_fenetre_seule", "part_admise_ancienne_regle")} for d in DUREES}
    meilleur_accueil = max(v["1800"]["part_admise"] for v in moy.values())
    candidats = {n: v for n, v in moy.items() if v["1800"]["part_admise"] >= 0.97 * meilleur_accueil}
    plus_bas = min(v["1800"]["part_piegee"] for v in candidats.values())
    proches = [n for n, v in candidats.items() if v["1800"]["part_piegee"] <= plus_bas * 1.1 + 1e-12]
    choix = min(proches, key=lambda n: (SIMPLICITE[n], moy[n]["1800"]["part_piegee"]))
    rapport = {"quand": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "critere": __doc__.split("CRITÈRE ÉCRIT AVANT LA MESURE :")[1].strip(),
               "durees_s": list(DUREES), "indices": syms, "reperes_moyens": rep, "moyennes": moy, "choix": choix, "reglage_choisi": REGLAGES[choix],
               "reglage_en_vigueur": marche.config()["habitudes"], "par_indice": par, "duree_s": round(time.time() - t0, 1)}
    SORTIE.write_text(json.dumps(rapport, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"repères (1 800 s) : fenêtre officielle seule, {100 * rep['1800']['part_piegee_fenetre_seule']:.3f} % de trades piégés ; ancienne règle : {100 * rep['1800']['part_admise_ancienne_regle']:.2f} % admis")
    for n, v in sorted(moy.items(), key=lambda kv: kv[1]["1800"]["part_piegee"]):
        print(f"{n:36s} admis {100 * v['1800']['part_admise']:6.2f} %  piégés {100 * v['1800']['part_piegee']:.4f} %  (600 s : {100 * v['600']['part_piegee']:.4f} % ; 7 200 s : {100 * v['7200']['part_piegee']:.4f} %)")
    print("choix :", choix, "| rapport :", SORTIE.relative_to(RACINE))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
