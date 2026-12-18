"""Contrôle qualité de l'historique de ticks (étape 1) : trous, doublons, erreurs d'heure, densité.

Pour chaque indice :
  * mois présents, mois manquants ;
  * ticks lus, ticks hors ordre, doublons exacts retirés, spreads invalides, ticks aberrants retirés ;
  * densité (ticks par seconde cotée) année par année ;
  * erreurs d'heure : l'horaire quotidien observé (première et dernière minute cotée, comptées depuis 17:00 à
    New York) doit rester le même d'un mois à l'autre ; un mois décalé trahit des horodatages faux ;
  * trous : arrêts de cotation de plus de 30 minutes en dehors de la pause quotidienne et du week-end.

    python3 outils/qualite_donnees.py        ->  rapports/etape1/qualite_donnees.json et .md

Les mois scellés ne sont lus que par leurs fiches de qualité (compteurs), jamais par leurs prix.
"""
from __future__ import annotations

import datetime as _dt
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo import calendrier, couts  # noqa: E402
from outils import scelle  # noqa: E402
from outils.temps import JOUR, decalage_ny, jour_de_seance  # noqa: E402

DONNEES = RACINE / "donnees"
SORTIE = RACINE / "rapports" / "etape1"
ABSENTS = {
    "NETH25": "absent de l'archive publique de ticks utilisée (Exness) ; voir docs/recherche/sources_donnees.md",
    "CA60": "absent de l'archive publique de ticks utilisée (Exness) ; voir docs/recherche/sources_donnees.md",
    "E35": "absent de l'archive publique de ticks utilisée (Exness) ; voir docs/recherche/sources_donnees.md",
    "CHINAH": "absent de l'archive publique de ticks utilisée (Exness) ; voir docs/recherche/sources_donnees.md",
}


def _mois(dossier: Path) -> dict[tuple[int, int], Path]:
    return {(int(f.name[:4]), int(f.name[5:7])): f for f in sorted(dossier.glob("*.json"))} if dossier.exists() else {}


def controler(sym: str) -> dict:
    libres = _mois(DONNEES / "s1" / sym)
    scelles = _mois(DONNEES / "scelle" / "s1" / sym)
    tous = sorted(set(libres) | set(scelles))
    if not tous:
        return {"symbole": sym, "erreur": "aucune donnée"}
    (y0, m0), (y1, m1) = tous[0], tous[-1]
    attendus = [(y, m) for y in range(y0, y1 + 1) for m in range(1, 13) if (y0, m0) <= (y, m) <= (y1, m1)]
    manquants = [f"{y}-{m:02d}" for (y, m) in attendus if (y, m) not in libres and (y, m) not in scelles]
    cumul = Counter()
    par_an: dict[int, list[float]] = {}
    spread_an: dict[int, list[float]] = {}
    vides = []
    for cle in tous:
        meta = json.loads((libres.get(cle) or scelles[cle]).read_text())
        for k in ("ticks_bruts", "ticks_gardes", "hors_ordre", "doublons_exacts", "spread_invalide", "pics_retires", "lignes_rejetees", "nb_trous_2min"):
            cumul[k] += int(meta.get(k, 0))
        if meta.get("ticks_gardes", 0) == 0 or meta.get("secondes", 0) == 0:
            vides.append(f"{cle[0]}-{cle[1]:02d}")
            continue
        par_an.setdefault(cle[0], []).append(meta["ticks_gardes"] / meta["secondes"])
        spread_an.setdefault(cle[0], []).append(meta.get("spread_median", float("nan")))
    # horaires et trous : mois non scellés seulement (lecture des secondes cotées)
    horaires = []
    trous_longs = []
    journees = 0
    for cle in sorted(libres):
        z = np.load(libres[cle].with_suffix(".npz"))
        sec = z["sec"].astype(np.int64)
        if sec.shape[0] < 3600:
            continue
        h = calendrier.horaire_modal(sec)
        horaires.append((f"{cle[0]}-{cle[1]:02d}", h["debut_min"], h["fin_min"]))
        journees += int(calendrier.journees(sec).shape[0])
        # trous > 30 min hors pause quotidienne (jusqu'à 90 min après 17:00 NY) et hors week-end
        d = np.diff(sec)
        idx = np.where(d > 1800)[0]
        for i in idx:
            a, b = int(sec[i]), int(sec[i + 1])
            depuis17 = int((a + decalage_ny(np.array([a]))[0] + 7 * 3600) % JOUR)
            meme_jour = jour_de_seance(np.array([a]))[0] == jour_de_seance(np.array([b - 1]))[0]
            fin_de_jour = (JOUR - depuis17) <= 2 * 3600 or depuis17 <= 90 * 60
            if meme_jour and not fin_de_jour:
                trous_longs.append([a, b, b - a])
    debuts = Counter(x[1] for x in horaires)
    fins = Counter(x[2] for x in horaires)
    debut_mode = debuts.most_common(1)[0][0] if debuts else None
    fin_mode = fins.most_common(1)[0][0] if fins else None
    decales = [x[0] for x in horaires if abs(x[1] - debut_mode) > 15 or abs(x[2] - fin_mode) > 15]
    trous_longs.sort(key=lambda x: -x[2])

    def iso(t):
        return _dt.datetime.fromtimestamp(t, _dt.timezone.utc).strftime("%Y-%m-%d %H:%M")

    return {
        "symbole": sym, "fusion": couts.config()["symboles"].get(sym, {}).get("fusion"),
        "premier_mois": f"{y0}-{m0:02d}", "dernier_mois": f"{y1}-{m1:02d}", "n_mois": len(tous), "mois_manquants": manquants,
        "mois_vides": vides, "journees_de_seance_hors_scelle": journees, **{k: int(v) for k, v in cumul.items()},
        "ticks_par_seconde_cotee_par_an": {str(a): round(float(np.mean(v)), 2) for a, v in sorted(par_an.items())},
        "spread_source_median_par_an": {str(a): round(float(np.nanmedian(v)), 2) for a, v in sorted(spread_an.items())},
        "horaire_habituel_minutes_depuis_17h_NY": [debut_mode, fin_mode],
        "horaires_observes": {str(k): v for k, v in sorted(Counter((x[1], x[2]) for x in horaires).items(), key=lambda kv: -kv[1])[:6]},
        "mois_a_horaire_decale": decales,
        "trous_de_plus_de_30_min_en_seance": len(trous_longs),
        "plus_longs_trous": [{"debut_utc": iso(a), "fin_utc": iso(b), "minutes": round(d / 60)} for a, b, d in trous_longs[:8]],
    }


def main() -> int:
    res = {"quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": "archive publique de ticks Exness (ticks.ex2archive.com)",
           "debut_scelle": str(_dt.date(1970, 1, 1) + _dt.timedelta(days=scelle.debut_scelle() // JOUR)), "symboles": {},
           "indices_sans_donnees": ABSENTS}
    for sym in couts.config()["symboles"]:
        res["symboles"][sym] = controler(sym)
        s = res["symboles"][sym]
        print(sym, {k: s.get(k) for k in ("n_mois", "mois_manquants", "hors_ordre", "doublons_exacts", "pics_retires",
                                          "horaire_habituel_minutes_depuis_17h_NY", "mois_a_horaire_decale", "trous_de_plus_de_30_min_en_seance")}, flush=True)
    problemes = []
    for sym, s in res["symboles"].items():
        if s.get("erreur") or s.get("mois_manquants") or s.get("mois_vides"):
            problemes.append(f"{sym} : mois manquants ou vides {s.get('mois_manquants')} {s.get('mois_vides')} {s.get('erreur', '')}")
        if s.get("n_mois", 0) and len(s.get("mois_a_horaire_decale", [])) > 0.05 * s["n_mois"]:
            problemes.append(f"{sym} : {len(s['mois_a_horaire_decale'])} mois à l'horaire décalé")
    res["problemes"] = problemes
    res["verdict"] = "OK" if not problemes else "A_REVOIR"
    SORTIE.mkdir(parents=True, exist_ok=True)
    (SORTIE / "qualite_donnees.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    L = ["# Qualité de l'historique de ticks", "", f"Source : {res['source']}. Verdict : **{res['verdict']}**.", "",
         "| Indice (Fusion) | Mois | Manquants | Ticks lus | Hors ordre | Doublons retirés | Aberrants retirés | Ticks/s 2019 → dernier | Horaire (min depuis 17:00 NY) | Mois décalés | Trous > 30 min en séance |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for sym, s in res["symboles"].items():
        if s.get("erreur"):
            L.append(f"| {sym} | {s['erreur']} |||||||||")
            continue
        d = s["ticks_par_seconde_cotee_par_an"]
        ans = sorted(d)
        L.append(f"| {sym} ({s['fusion']}) | {s['n_mois']} ({s['premier_mois']} → {s['dernier_mois']}) | {len(s['mois_manquants'])} | {s['ticks_bruts']:,} | "
                 f"{s['hors_ordre']:,} | {s['doublons_exacts']:,} | {s['pics_retires']} | {d[ans[0]]} → {d[ans[-1]]} | {s['horaire_habituel_minutes_depuis_17h_NY']} | "
                 f"{len(s['mois_a_horaire_decale'])} | {s['trous_de_plus_de_30_min_en_seance']} |".replace(",", " "))
    L += ["", "Indices de Fusion sans historique de ticks public trouvé : " + ", ".join(ABSENTS) + ".", "",
          "Détails complets : `rapports/etape1/qualite_donnees.json`."]
    if problemes:
        L += ["", "## Points à revoir", ""] + [f"- {p}" for p in problemes]
    (SORTIE / "qualite_donnees.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("VERDICT", res["verdict"], problemes)
    return 0 if res["verdict"] == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
