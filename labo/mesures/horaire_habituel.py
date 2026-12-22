"""Mesure — choix des réglages de l'horaire habituel de la source (labo/marche.py, `_habitudes`).

    python3 labo/mesures/horaire_habituel.py [--fils 2]      -> rapports/etape1/horaire_habituel.json
    python3 labo/mesures/horaire_habituel.py --partiels DOSSIER --indices USTEC   (un indice à la fois ; le résultat est gardé)
    python3 labo/mesures/horaire_habituel.py --partiels DOSSIER                   (mesure ce qui manque, puis écrit le rapport)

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

RÉGLAGE EN VIGUEUR (labo/config/moteur.json) : pour les mêmes décisions admises, sans stop ni objectif (le pire cas : un
trade qui sort plus tôt a moins de chances de rencontrer un arrêt), on compte aussi
  part_traverse     : ordres qui traversent un silence imprévu (marche.traverse_silence, la définition de tout le projet) ;
  part_autre_seance : ordres qui sortent à une autre séance que celle de leur entrée ;
sur toute la mesure, et sur la pire suite de mois (3, 6 et 12 mois civils) ; et
  plus_longue_traversee_s : durée du plus long de ces ordres, de l'entrée à la sortie (longs jours fériés).
Les plafonds de outils/interdits.py en viennent.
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
FIN_RECHERCHE = "2025-12-01"
SUITES_DE_MOIS = (3, 6, 12)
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


def _compter_en_vigueur(comptes: dict, sec, t, fin_f, j_a: int, j_b: int, reglage: dict, trou: int, marge: int) -> None:
    """Ajoute à `comptes`, mois par mois, les ordres admis au réglage en vigueur, ceux qui traversent un silence et ceux
    qui sortent à une autre séance, avec la durée du plus long de ceux-là. Sortie : première cotation à l'échéance ou après, comme dans le moteur."""
    hj, hf = marche._habitudes(sec, j_a, j_b, reglage, trou)
    fin_h = marche.fin_habituelle({"hab_jour": hj, "hab_fin": hf}, t)
    fin = np.where(fin_h >= 0, np.minimum(fin_f, fin_h), -1)
    mois = t.astype("datetime64[s]").astype("datetime64[M]").astype(str)
    for d in DUREES:
        adm = (fin >= 0) & (t + d + marge <= fin)
        te, m = t[adm], mois[adm]
        ts = sec[np.minimum(np.searchsorted(sec, te + d), sec.shape[0] - 1)]
        passe, autre = marche.traverse_silence(sec, te, ts, trou), jour_de_seance(te) != jour_de_seance(ts)
        for k in np.unique(m).tolist():
            g = m == k
            comptes.setdefault(k, {})[str(d)] = [int(g.sum()), int(passe[g].sum()), int(autre[g].sum()),
                                               int((ts - te)[g & (passe | autre)].max(initial=0))]


def _resumer_en_vigueur(comptes: dict) -> dict:
    """Parts de la mesure entière et de la pire suite de 3, 6 et 12 mois civils, par durée d'ordre."""
    res = {}
    for d in map(str, DUREES):
        x = np.array([comptes[k].get(d, [0, 0, 0, 0]) for k in sorted(comptes)], dtype=np.float64).reshape(-1, 4)
        longue, x = int(x[:, 3].max(initial=0)), x[:, :3]
        adm, passe, autre = x.sum(axis=0)
        res[d] = {"ordres_admis": int(adm), "part_traverse": float(passe / max(adm, 1)), "part_autre_seance": float(autre / max(adm, 1)),
                  "plus_longue_traversee_s": longue}
        for n in SUITES_DE_MOIS:
            c = np.vstack([np.zeros(3), np.cumsum(x, axis=0)])
            s = c[n:] - c[:-n] if x.shape[0] > n else c[-1:]
            res[d][f"pire_suite_de_{n}_mois"] = {nom: float((s[:, i] / np.maximum(s[:, 0], 1)).max())
                                                for i, nom in ((1, "part_traverse"), (2, "part_autre_seance"))}
    return res


def mesurer(sym: str) -> dict:
    c = couts.config()["symboles"][sym]
    debut = "2022-01-01" if c.get("source", "exness") == "exness" else "2024-04-01"
    cm = marche.config()
    trou, marge = int(cm["trou_s"]), int(cm["marge_admission_s"])
    en_vigueur: dict = {}                                                       # {mois: {durée: [admises, traversent, autre séance, plus longue]}}
    comptes = {n: {str(d): np.zeros(3) for d in DUREES} for n in REGLAGES}      # admises, piégées, admises ∩ ancienne règle
    reperes = {str(d): np.zeros(4) for d in DUREES}                             # officielles, piégées (officielle seule), ancienne règle, minutes
    for an in range(int(debut[:4]), 2026):
        a = max(debut, f"{an}-01-01")
        b = min(f"{an + 1}-01-01", FIN_RECHERCHE)
        avant = (dt.date.fromisoformat(a).replace(day=1) - dt.timedelta(days=1)).replace(day=1).isoformat()
        # quelques jours de plus que l'année : un trade piégé le dernier jour sort à la reprise (jamais au-delà de la zone de recherche)
        suite = min(f"{an + 1}-01-08", FIN_RECHERCHE)
        sec = acces.charger_s1(sym, avant, suite, motif="mesure de l'horaire habituel", mois_absents="tolerer")["sec"]
        mn, prem = np.unique(sec // 60, return_index=True)
        t = sec[prem]
        t = t[(t >= _s(a)) & (t < _s(b))]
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
        _compter_en_vigueur(en_vigueur, sec, t, fin_f, j_a, j_b, cm["habitudes"], trou, marge)
    res = {"reperes": {}, "reglages": {}, "en_vigueur": _resumer_en_vigueur(en_vigueur)}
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


def _cle() -> dict:
    """Ce dont dépend un résultat gardé : s'il ne vient pas des mêmes réglages, il est mesuré de nouveau."""
    cm = marche.config()
    return json.loads(json.dumps({"reglages": REGLAGES, "durees": DUREES, "habitudes": cm["habitudes"], "trou_s": cm["trou_s"],
                                  "marge_admission_s": cm["marge_admission_s"], "suites": SUITES_DE_MOIS, "fin": FIN_RECHERCHE,
                                  "comptes": "admises, traversent, autre séance, plus longue traversée"}))


def mesurer_et_garder(sym: str, dossier: str | None) -> dict:
    """Mesure d'un indice, reprise du dossier des résultats partiels si elle y est déjà (mêmes réglages)."""
    chemin = Path(dossier) / f"{sym}.json" if dossier else None
    if chemin and chemin.exists():
        garde = json.loads(chemin.read_text(encoding="utf-8"))
        if garde["cle"] == _cle():
            return garde
    t0 = time.time()
    res = {"cle": _cle(), "mesure": mesurer(sym), "duree_s": round(time.time() - t0, 1)}
    if chemin:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(json.dumps(res), encoding="utf-8")
    return res


def _pires(par: dict) -> dict:
    """Moyenne des indices et pire indice, par durée d'ordre, au réglage en vigueur."""
    res = {}
    for d in map(str, DUREES):
        res[d] = {}
        for nom in ("part_traverse", "part_autre_seance"):
            v = {s: par[s]["en_vigueur"][d][nom] for s in par}
            res[d][nom] = {"moyenne": float(np.mean(list(v.values()))), "pire": max(v.values()), "pire_indice": max(v, key=v.get)}
            for n in SUITES_DE_MOIS:
                w = {s: par[s]["en_vigueur"][d][f"pire_suite_de_{n}_mois"][nom] for s in par}
                res[d][nom][f"pire_suite_de_{n}_mois"] = {"part": max(w.values()), "indice": max(w, key=w.get)}
        v = {s: par[s]["en_vigueur"][d]["plus_longue_traversee_s"] for s in par}
        res[d]["plus_longue_traversee_s"] = {"pire": max(v.values()), "pire_indice": max(v, key=v.get)}
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fils", type=int, default=2)
    ap.add_argument("--partiels", default=None, help="dossier où garder le résultat de chaque indice")
    ap.add_argument("--indices", nargs="+", default=None, help="ne mesurer que ces indices (avec --partiels) ; le rapport n'est pas écrit")
    a = ap.parse_args()
    syms = list(couts.config()["symboles"])
    if a.indices and (not a.partiels or set(a.indices) - set(syms)):
        ap.error(f"--indices demande --partiels et des indices connus : {' '.join(syms)}")
    voulus = a.indices or syms
    if a.fils > 1:
        with ProcessPoolExecutor(max_workers=a.fils) as ex:
            lus = dict(zip(voulus, ex.map(mesurer_et_garder, voulus, [a.partiels] * len(voulus))))
    else:
        lus = {s: mesurer_et_garder(s, a.partiels) for s in voulus}
    if a.indices:
        print(" ; ".join(f"{s} : {x['duree_s']} s, {json.dumps(x['mesure']['en_vigueur'])}" for s, x in lus.items()))
        return 0
    par = {s: x["mesure"] for s, x in lus.items()}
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
               "reglage_en_vigueur": marche.config()["habitudes"], "en_vigueur": _pires(par), "par_indice": par,
               "duree_s": round(sum(x["duree_s"] for x in lus.values()), 1)}
    SORTIE.write_text(json.dumps(rapport, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"repères (1 800 s) : fenêtre officielle seule, {100 * rep['1800']['part_piegee_fenetre_seule']:.3f} % de trades piégés ; ancienne règle : {100 * rep['1800']['part_admise_ancienne_regle']:.2f} % admis")
    for n, v in sorted(moy.items(), key=lambda kv: kv[1]["1800"]["part_piegee"]):
        print(f"{n:36s} admis {100 * v['1800']['part_admise']:6.2f} %  piégés {100 * v['1800']['part_piegee']:.4f} %  (600 s : {100 * v['600']['part_piegee']:.4f} % ; 7 200 s : {100 * v['7200']['part_piegee']:.4f} %)")
    for d, v in rapport["en_vigueur"].items():
        print(f"réglage en vigueur, {d} s, plus longue traversée : {v['plus_longue_traversee_s']['pire'] / 86400:.2f} jours ({v['plus_longue_traversee_s']['pire_indice']})")
        for nom in ("part_traverse", "part_autre_seance"):
            x = v[nom]
            print(f"réglage en vigueur, {d} s, {nom} : {100 * x['moyenne']:.4f} % en moyenne, {100 * x['pire']:.4f} % au pire ({x['pire_indice']})")
    print("choix :", choix, "| rapport :", SORTIE.relative_to(RACINE))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
