"""JUGE — calibrage du moteur rapide : indice par indice, le moteur rapide (S1) ne doit jamais être plus favorable
que le moteur exact au tick, sur plusieurs mois (dense, clairsemé, agité) et sur des profils d'ordres fixes.

Le glissement de stop du projet n'est pas ajusté :  K × écart-type du pas entre deux ticks, K = 0,5826 (valeur
théorique du dépassement moyen d'une barrière par une marche au hasard).

Critère À UN SEUL CÔTÉ, au délai de référence (250 ms), en spreads par ordre envoyé (moteur rapide − moteur au tick) :
  1. chaque mois : écart moyen <= +tolérance (un moteur prudent ne gêne pas ; trop prudent = simple alerte) ;
  2. chaque mois, chaque profil jugé (stop serré, stop large, objectif serré, objectif large, objectif serré avec stop
     large, minutes calmes, minutes agitées, trades courts, trades longs, stop serré en minutes agitées) :
     écart − 2 erreurs types <= +tolérance ;
  3. chaque mois : dépassement moyen du stop du moteur rapide >= celui du moteur au tick − tolérance ;
  4. chaque mois : l'échelle de passages redonne les trades du moteur rapide rejoué sans heure limite (aucun code
     différent, mêmes silences vus), et l'heure limite ne change aucun ordre admis ;
  5. chaque indice : moyenne de ses mois <= +TOLERANCE_INDICE (un biais limité à un indice serait dilué dans l'ensemble),
     et au plus +TOLERANCE_DERIVE au-dessus de l'écart déjà mesuré sur cet indice avec le moteur sain (ECART_DE_REFERENCE) ;
     un indice sans aucun mois de référence est refusé ;
  6. ensemble des mois de tous les indices : écart moyen de chaque profil jugé <= +tolérance, et écart moyen général
     <= +tolérance / 5.
Le profil « fermé aussitôt » est écrit mais non jugé : il est défini par l'issue du moteur rapide lui-même (la
contrepartie de ces ordres est dans les autres ordres du même profil d'entrée, qui eux sont jugés). Le profil « silence
traversé » (ordres admis qui rencontrent un silence imprévu de la source) est écrit et non jugé à part : trop peu
d'ordres ; il compte dans toutes les moyennes jugées.

    python3 outils/calibrer_moteur.py [SYMBOLES...] [--mois 2025-10 2022-03 2024-08]

Écrit rapports/etape1/calibrage_moteur.json (+ un rapport verif_moteur par indice et par mois).
Les champions de chaque étape sont en plus rejoués ordre par ordre au tick par outils/rejouer_ticks.py.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo import couts, marche  # noqa: E402
from outils import empreintes, verif_moteur  # noqa: E402

RAPPORTS = RACINE / "rapports" / "etape1"
PROFILS_JUGES = ("stop_serre", "stop_large", "objectif_serre", "objectif_large", "minutes_calmes", "minutes_agitees",
                 "court_120s", "long_3600s", "serre_et_agite", "objectif_serre_stop_large")
PROFILS_ECRITS = ("ferme_aussitot_s1", "silence_traverse")      # écrits dans le rapport, non jugés
TOLERANCE_INDICE = 0.02     # spread par ordre ; mesure : rapports/etape1/corrections/moteur.md (N108)
TOLERANCE_DERIVE = 0.01     # spread par ordre au-dessus de l'écart de référence du même indice ; même rapport, « Après la contre-vérification »
# Écart du moteur sain (moteur rapide − tick, spreads par ordre envoyé, 250 ms), par indice et par mois du calibrage : premier
# calibrage complet, accepté, de l'étape 1. Un moteur prudent au départ sur un indice (USTEC : −0,04) pourrait devenir plus
# favorable de 0,05 sans dépasser les autres critères : on compare donc aussi chaque indice à lui-même. Un changement voulu
# du moteur qui déplace ces écarts oblige à remesurer la table en le disant.
ECART_DE_REFERENCE = {
    "AUS200": {"2022-03": -0.0001, "2024-08": +0.0001, "2025-10": +0.0036},
    "CHINAH": {"2024-04": +0.0003, "2024-08": -0.0043, "2025-10": +0.0020},
    "DE30": {"2022-03": -0.0100, "2024-08": -0.0151, "2025-10": -0.0091},
    "FR40": {"2022-03": -0.0082, "2024-08": -0.0033, "2025-10": +0.0069},
    "HK50": {"2022-03": +0.0009, "2024-08": +0.0002, "2025-10": -0.0012},
    "JP225": {"2022-03": +0.0008, "2024-08": +0.0092, "2025-10": +0.0001},
    "NETH25": {"2024-04": -0.0029, "2024-08": -0.0025, "2025-10": -0.0014},
    "SPN35": {"2024-04": +0.0006, "2024-08": +0.0022, "2025-10": -0.0016},
    "STOXX50": {"2022-03": -0.0007, "2024-08": -0.0011, "2025-10": +0.0021},
    "UK100": {"2022-03": -0.0009, "2024-08": +0.0020, "2025-10": -0.0004},
    "US30": {"2022-03": -0.0066, "2024-08": -0.0088, "2025-10": -0.0045},
    "US500": {"2022-03": -0.0027, "2024-08": -0.0086, "2025-10": +0.0105},
    "USTEC": {"2022-03": -0.0115, "2024-08": -0.0375, "2025-10": -0.0151},
}
LATENCE = "latence_250ms"
VERSION = 5          # format du rapport (5 : critère par indice comparé aussi à l'écart de référence de l'indice)


def juger_mois(v: dict, tol: float) -> dict:
    l = v[LATENCE]
    e = v["echelle_vs_moteur_s1"]
    motifs = []
    if l["ecart_par_ordre_envoye_en_spreads"] > tol:
        motifs.append(f"écart moyen {l['ecart_par_ordre_envoye_en_spreads']:+.4f} > +{tol}")
    for nom in PROFILS_JUGES:
        p = l["profils"][nom]
        if p["n"] >= 200 and p["ecart"] - 2.0 * p["erreur_type"] > tol:
            motifs.append(f"profil {nom} : {p['ecart']:+.4f} ± {p['erreur_type']:.4f} au-dessus de +{tol}")
    d1, d0 = l["depassement_moyen_stop_s1_en_spreads"], l["depassement_moyen_stop_ticks_en_spreads"]
    if d1 is not None and d0 is not None and d1 < d0 - tol:
        motifs.append(f"dépassement du stop : rapide {d1:.4f} < tick {d0:.4f} − {tol}")
    if e["codes_differents"] or e["executes_moteur_seul"] or e["executes_echelle_seule"] or e["silences_differents"] \
            or (e["ecart_abs_max_points"] or 0.0) > 1e-4:
        motifs.append(f"échelle différente du moteur : {e}")
    if e.get("ordres_admis_changes_par_l_heure_limite"):
        motifs.append(f"l'heure limite change {e['ordres_admis_changes_par_l_heure_limite']} ordre(s) admis")
    alertes = []
    if l["ecart_par_ordre_envoye_en_spreads"] < -3.0 * tol:
        alertes.append(f"moteur rapide très prudent ce mois-ci : {l['ecart_par_ordre_envoye_en_spreads']:+.4f}")
    return {"ok": not motifs, "motifs": motifs, "alertes": alertes}


def _derive(lignes: list[dict], reference: dict) -> tuple[float | None, list[str]]:
    """Écart moyen au-dessus de la référence de l'indice, sur les mois qui en ont une (pondéré par les ordres)."""
    connus = [x for x in lignes if x["mois"] in reference]
    if not connus:
        return None, ["aucun mois n'a d'écart de référence pour cet indice (ECART_DE_REFERENCE) : dérive non jugée, donc refusée"]
    d = float(np.average([x["ecart_par_ordre_envoye_en_spreads"] - reference[x["mois"]] for x in connus], weights=[x["n_ordres"] for x in connus]))
    return d, [] if d <= TOLERANCE_DERIVE else [f"dérive de l'indice {d:+.4f} > +{TOLERANCE_DERIVE} au-dessus du moteur sain de référence"]


def juger_indice(lignes: list[dict], reference: dict | None = None) -> dict:
    """Moyenne des mois d'un indice, pondérée par le nombre d'ordres : au plus +TOLERANCE_INDICE. Avec `reference`
    ({mois : écart du moteur sain}), la moyenne ne doit pas non plus dépasser cette référence de plus de TOLERANCE_DERIVE."""
    if not lignes:
        return {"ecart_moyen_en_spreads": None, "erreur_type_en_spreads": None, "derive_en_spreads": None, "motifs": ["aucune vérification"]}
    w = np.array([x["n_ordres"] for x in lignes], dtype=float)
    moy = float(np.sum(w * np.array([x["ecart_par_ordre_envoye_en_spreads"] for x in lignes])) / w.sum())
    et = float(np.sqrt(np.sum((w * np.array([x["erreur_type_en_spreads"] for x in lignes])) ** 2)) / w.sum())
    motifs = [] if moy <= TOLERANCE_INDICE else [f"moyenne de l'indice {moy:+.4f} > +{TOLERANCE_INDICE}"]
    derive, plus = (None, []) if reference is None else _derive(lignes, reference)
    return {"ecart_moyen_en_spreads": moy, "erreur_type_en_spreads": et, "derive_en_spreads": derive, "motifs": motifs + plus}


def controler(sym: str, mois: list[str], n: int) -> dict:
    tol = float(marche.config()["tolerance_en_spreads"])
    lignes = []
    for mo in mois:
        v = verif_moteur.verifier(sym, mo, n)
        ch = verif_moteur.chemin_rapport(sym, mo)
        ch.write_text(json.dumps(v, indent=1, ensure_ascii=False))
        l = v[LATENCE]
        j = juger_mois(v, tol)
        lignes.append({"mois": mo, "n_ordres": v["n_ordres"], "ticks_par_seconde_active": v["ticks_par_seconde_active"],
                       "ecart_par_ordre_envoye_en_spreads": l["ecart_par_ordre_envoye_en_spreads"],
                       "erreur_type_en_spreads": l["erreur_type_par_ordre_envoye_en_spreads"],
                       "ecart_0ms_en_spreads": v["latence_0ms"]["ecart_par_ordre_envoye_en_spreads"],
                       "ecart_1000ms_en_spreads": v["latence_1000ms"]["ecart_par_ordre_envoye_en_spreads"],
                       "profils": {nom: l["profils"][nom] for nom in (*PROFILS_JUGES, *PROFILS_ECRITS)},
                       "depassement_stop_s1_en_spreads": l["depassement_moyen_stop_s1_en_spreads"],
                       "depassement_stop_ticks_en_spreads": l["depassement_moyen_stop_ticks_en_spreads"],
                       "meme_issue_part": l["meme_issue_part"], "resultat_identique_part": l["resultat_identique_part"],
                       "echelle_identique_part": v["echelle_vs_moteur_s1"]["identiques_part"],
                       "echelle_codes_differents": v["echelle_vs_moteur_s1"]["codes_differents"],
                       "ok": j["ok"], "motifs": j["motifs"], "alertes": j["alertes"],
                       "rapport": str(ch.relative_to(RACINE))})
    indice = juger_indice(lignes, ECART_DE_REFERENCE.get(sym, {}))
    return {"symbole": sym, "spread_annonce": couts.spread_annonce(sym), "k_gliss": marche.config()["k_gliss"],
            "tolerance_en_spreads": tol, "tolerance_indice_en_spreads": TOLERANCE_INDICE,
            "tolerance_derive_en_spreads": TOLERANCE_DERIVE, "indice": indice, "verifications": lignes,
            "ok": all(x["ok"] for x in lignes) and not indice["motifs"]}


def ensemble(res: dict, tol: float) -> dict:
    """Test d'ensemble sur tous les mois de tous les indices (moyennes pondérées par le nombre d'ordres)."""
    lignes = [x for s, v in res.items() if not s.startswith("_") for x in v.get("verifications", [])]
    if not lignes:
        return {"ok": False, "motifs": ["aucune vérification"]}
    w = np.array([x["n_ordres"] for x in lignes], dtype=float)
    e = np.array([x["ecart_par_ordre_envoye_en_spreads"] for x in lignes])
    se = np.array([x["erreur_type_en_spreads"] for x in lignes])
    general = float(np.sum(w * e) / w.sum())
    general_se = float(np.sqrt(np.sum((w * se) ** 2)) / w.sum())
    motifs = []
    if general > tol / 5.0:
        motifs.append(f"écart moyen général {general:+.4f} > +{tol / 5.0}")
    profils = {}
    for nom in (*PROFILS_JUGES, *PROFILS_ECRITS):
        ps = [x["profils"][nom] for x in lignes if x["profils"].get(nom, {}).get("n")]
        if not ps:
            continue
        wn = np.array([p["n"] for p in ps], dtype=float)
        moy = float(np.sum(wn * np.array([p["ecart"] for p in ps])) / wn.sum())
        et = float(np.sqrt(np.sum((wn * np.array([p["erreur_type"] for p in ps])) ** 2)) / wn.sum())
        profils[nom] = {"n": int(wn.sum()), "ecart": moy, "erreur_type": et, "juge": nom in PROFILS_JUGES}
        if nom in PROFILS_JUGES and moy > tol:
            motifs.append(f"profil {nom} : écart moyen {moy:+.4f} > +{tol}")
    return {"ok": not motifs, "motifs": motifs, "mois_verifies": len(lignes), "mois_ecart_positif": int((e > 0).sum()),
            "ecart_general_en_spreads": general, "erreur_type_generale": general_se, "profils": profils,
            "resultat_identique_part_moyenne": float(np.mean([x["resultat_identique_part"] for x in lignes]))}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("symboles", nargs="*")
    p.add_argument("--mois", nargs="+", default=None, help="par défaut : 2025-10 2022-03 2024-08 (archives depuis 2019), "
                                                             "ou 2025-10 2024-04 2024-08 pour les indices dont l'archive commence en 2024")
    p.add_argument("--n", type=int, default=12000)
    a = p.parse_args()
    syms = a.symboles or list(couts.config()["symboles"])
    RAPPORTS.mkdir(parents=True, exist_ok=True)
    fichier = RAPPORTS / "calibrage_moteur.json"
    res = json.loads(fichier.read_text()) if fichier.exists() else {}
    if res.get("_version") != VERSION or res.get("_empreinte_moteur") != empreintes.empreinte_groupe("moteur", RACINE):
        res = {"_version": VERSION}                           # moteur ou format changé : tout est à refaire
    tol = float(marche.config()["tolerance_en_spreads"])
    for s in syms:
        try:
            recent = couts.config()["symboles"][s].get("source", "exness") != "exness"
            res[s] = controler(s, a.mois or (["2025-10", "2024-04", "2024-08"] if recent else ["2025-10", "2022-03", "2024-08"]),
                               a.n)
        except Exception as e:  # noqa: BLE001
            res[s] = {"symbole": s, "ok": False, "erreur": repr(e)}
        res["_ensemble"] = ensemble(res, tol)
        res["_empreinte_juges"] = empreintes.empreinte_globale(RACINE)
        res["_empreinte_moteur"] = empreintes.empreinte_groupe("moteur", RACINE)
        fichier.write_text(json.dumps(res, indent=1, ensure_ascii=False))
        v = res[s]
        print(s, "OK" if v.get("ok") else "HORS TOLÉRANCE",
              *v.get("indice", {}).get("motifs", []),
              " | ".join(f"{x['mois']} {x['ecart_par_ordre_envoye_en_spreads']:+.4f}±{x['erreur_type_en_spreads']:.4f} "
                         f"id {x['resultat_identique_part']:.2f}{' ' + '; '.join(x['motifs']) if x['motifs'] else ''}"
                         for x in v.get("verifications", [])) or v.get("erreur"), flush=True)
    ens = res["_ensemble"]
    print("ENSEMBLE", "OK" if ens["ok"] else "HORS TOLÉRANCE", json.dumps({k: v for k, v in ens.items() if k != "profils"}, ensure_ascii=False))
    for nom, v in ens.get("profils", {}).items():
        print(f"    {nom:20s} n={v['n']:7d}  {v['ecart']:+.4f} ± {v['erreur_type']:.4f}{'' if v['juge'] else '   (non jugé)'}")
    return 0 if all(v.get("ok") for s, v in res.items() if not s.startswith("_")) and ens["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
