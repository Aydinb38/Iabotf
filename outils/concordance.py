"""Concordance entre deux sources de ticks indépendantes (étape 1) : Exness et Alpari.

Pour chaque indice présent dans les deux archives et chaque mois d'essai :
  * les variations de prix minute par minute doivent être presque identiques (corrélation proche de 1)
    quand les deux horloges sont alignées, et sans rapport quand on décale l'une d'une heure ou d'une minute ;
  * l'écart de niveau entre les deux prix milieu est mesuré (il peut exister : chaque courtier fabrique son
    prix à partir du contrat à terme, avec sa propre correction) ;
  * les spreads des deux sources sont relevés (information : le bot utilisera les coûts de Fusion Markets).

    python3 outils/concordance.py     ->  rapports/etape1/concordance.json et .md

Aucune date de la zone scellée n'est lue (les mois d'essai sont dans la zone de recherche).
"""
from __future__ import annotations

import datetime as _dt
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo.donnees import acces, alpari  # noqa: E402

SORTIE = RACINE / "rapports" / "etape1"
# nom Exness (nom local du projet) -> nom Alpari
PAIRES = {"USTEC": "NAS100", "US500": "US500", "US30": "US30", "DE30": "GER40", "UK100": "UK100", "FR40": "FRA40",
          "STOXX50": "EU50", "AUS200": "AU200", "JP225": "JP225", "HK50": "HK50"}
MOIS = [(2024, 6), (2025, 1)]
SEUIL_CORRELATION = 0.90


def _minutes(t_s: np.ndarray, p: np.ndarray):
    m = t_s // 60
    dernier = np.r_[np.flatnonzero(np.diff(m)), m.shape[0] - 1]
    return m[dernier], p[dernier]


def _correlation(ma, pa, mb, pb, decalage_min: int):
    commun, ia, ib = np.intersect1d(ma, mb + decalage_min, return_indices=True)
    suite = np.diff(commun) == 1
    if suite.sum() < 500:
        return float("nan"), int(suite.sum())
    ra, rb = np.diff(np.log(pa[ia]))[suite], np.diff(np.log(pb[ib]))[suite]
    return float(np.corrcoef(ra, rb)[0, 1]), int(suite.sum())


def comparer(sym: str, y: int, m: int) -> dict:
    nom_alpari = PAIRES[sym]
    debut = f"{y}-{m:02d}-01"
    fin = f"{y + (m == 12)}-{(m % 12) + 1:02d}-01"
    e = acces.charger_milieu(sym, debut, fin, motif="concordance des sources (étape 1)")
    t, bid, ask, _ = alpari.lire_mois_utc(nom_alpari, y, m)
    if e["sec"].shape[0] == 0 or t.shape[0] == 0:
        return {"symbole": sym, "alpari": nom_alpari, "mois": f"{y}-{m:02d}", "erreur": "données absentes d'un côté"}
    me, pe = _minutes(e["sec"], e["mc"])
    ma, pa = _minutes(t // 1000, 0.5 * (bid + ask))
    cors = {d: _correlation(me, pe, ma, pa, d)[0] for d in (-120, -60, -5, -1, 0, 1, 5, 60, 120)}
    c0, n = _correlation(me, pe, ma, pa, 0)
    commun, ie, ia = np.intersect1d(me, ma, return_indices=True)
    ecart = (pa[ia] - pe[ie]) / pe[ie] * 1e4
    autres = max(v for d, v in cors.items() if d != 0 and np.isfinite(v))
    return {
        "symbole": sym, "alpari": nom_alpari, "mois": f"{y}-{m:02d}", "minutes_communes": int(commun.shape[0]),
        "correlation_alignee": round(c0, 4), "correlation_max_decalee": round(float(autres), 4),
        "correlations_par_decalage_min": {str(d): (None if not np.isfinite(v) else round(v, 4)) for d, v in cors.items()},
        "ecart_de_niveau_pb_median": round(float(np.median(ecart)), 2), "ecart_de_niveau_pb_p05_p95": [round(float(np.percentile(ecart, 5)), 2), round(float(np.percentile(ecart, 95)), 2)],
        "spread_median_exness": round(float(np.median(e["spread_source"])), 3), "spread_median_alpari": round(float(np.median(ask - bid)), 3),
        "ticks_exness_par_minute": round(float(e["n"].sum() / max(1, me.shape[0])), 1), "ticks_alpari_par_minute": round(float(t.shape[0] / max(1, ma.shape[0])), 1),
        "ok": bool(np.isfinite(c0) and c0 >= SEUIL_CORRELATION and c0 > autres + 0.3),
    }


def main() -> int:
    res = {"quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "sources": ["Exness (ticks.ex2archive.com)", "Alpari (ticks.alpari.org/mt5)"],
           "regle": f"concordant si la corrélation des variations d'une minute dépasse {SEUIL_CORRELATION} une fois les horloges alignées "
                    "et retombe nettement dès qu'on décale d'une minute ou d'une heure",
           "conversion_heure_alpari": "heure serveur = UTC+2 en hiver, UTC+3 en été (dates européennes de changement d'heure)",
           "comparaisons": []}
    for sym in PAIRES:
        for (y, m) in MOIS:
            try:
                r = comparer(sym, y, m)
            except FileNotFoundError as ex:
                r = {"symbole": sym, "mois": f"{y}-{m:02d}", "erreur": repr(ex)}
            res["comparaisons"].append(r)
            print({k: v for k, v in r.items() if k != "correlations_par_decalage_min"}, flush=True)
    faits = [r for r in res["comparaisons"] if not r.get("erreur")]
    res["n_comparaisons"] = len(faits)
    res["n_concordantes"] = sum(1 for r in faits if r["ok"])
    res["symboles_concordants"] = sorted({r["symbole"] for r in faits if r["ok"]} - {r["symbole"] for r in faits if not r["ok"]})
    res["verdict"] = "OK" if faits and res["n_concordantes"] == len(faits) and len(res["symboles_concordants"]) >= 8 else "A_REVOIR"
    SORTIE.mkdir(parents=True, exist_ok=True)
    (SORTIE / "concordance.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    L = ["# Concordance de deux sources de ticks indépendantes (Exness et Alpari)", "", f"Verdict : **{res['verdict']}** "
         f"({res['n_concordantes']} comparaisons concordantes sur {res['n_comparaisons']}).", "", res["regle"] + ".", "",
         "| Indice | Mois | Minutes communes | Corrélation alignée | Meilleure corrélation décalée | Écart de niveau médian (pb) | Spread médian Exness / Alpari | Concordant |",
         "|---|---|---|---|---|---|---|---|"]
    for r in res["comparaisons"]:
        if r.get("erreur"):
            L.append(f"| {r['symbole']} | {r['mois']} | {r['erreur']} ||||||")
        else:
            L.append(f"| {r['symbole']} | {r['mois']} | {r['minutes_communes']} | {r['correlation_alignee']} | {r['correlation_max_decalee']} | "
                     f"{r['ecart_de_niveau_pb_median']} | {r['spread_median_exness']} / {r['spread_median_alpari']} | {'oui' if r['ok'] else 'NON'} |")
    (SORTIE / "concordance.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("VERDICT", res["verdict"])
    return 0 if res["verdict"] == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
