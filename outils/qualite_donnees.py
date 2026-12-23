"""Contrôle qualité de l'historique de ticks (étape 1) : trous, doublons, erreurs d'heure, densité.

Pour chaque indice :
  * mois présents, mois manquants ;
  * ticks lus, ticks hors ordre, doublons exacts retirés, spreads invalides, ticks aberrants retirés ;
  * densité (ticks par seconde cotée) année par année ;
  * ERREURS D'HEURE : pour chaque mois, le profil d'agitation des prix sur 24 heures (variation absolue
    moyenne par tranche de 5 minutes, en heure locale de la bourse d'origine) est comparé au profil
    habituel de l'indice. Si un mois s'aligne mieux une fois décalé (d'une heure par exemple), ses
    horodatages sont suspects. Ce test ne dépend pas des horaires du courtier qui fournit les ticks ;
  * horaires du courtier source : blocs de mois ayant le même horaire quotidien (information, pas une
    anomalie : un courtier change ses horaires de cotation de temps en temps) ;
  * TROUS inattendus : tranches de 5 minutes sans cotation alors que la cotation y est présente la
    plupart des autres jours du même mois (au moins 30 minutes d'affilée, hors journées écourtées).

    python3 outils/qualite_donnees.py        ->  rapports/etape1/qualite_donnees.json et .md

Les fiches des mois se lisent par `acces.meta_mois` : pour un mois scellé ou de contrôle, des comptes seulement, ni prix ni
spread. Le spread médian d'une année ne porte donc que sur ses mois de la zone de recherche. De même, un mois de contrôle ne donne ici
que l'heure de ses cotations (horaires du courtier, trous) : ses prix ne sont pas lus. Une erreur d'heure s'y voit par l'horaire du
courtier source, qui se décale ; la comparaison des profils d'agitation, elle, ne porte que sur les mois de recherche.

Le rapport garde l'empreinte des juges (`empreinte_juges`) : la porte de l'étape 1 refuse un rapport fait avec d'autres juges.
"""
from __future__ import annotations

import datetime as _dt
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo import couts  # noqa: E402
from labo.donnees import acces  # noqa: E402
from outils import scelle  # noqa: E402
from outils.temps import JOUR, decalage_ny, jour_de_seance  # noqa: E402

DONNEES = RACINE / "donnees"
SORTIE = RACINE / "rapports" / "etape1"
PAS = 5                       # minutes par tranche
N_TR = 24 * 60 // PAS         # 288 tranches par jour
DECALAGES = range(-36, 37)    # décalages essayés : -3 h à +3 h par pas de 5 minutes
SEUIL_DECALAGE = 3            # tranches (15 minutes) : au-delà, le mois est suspect
MARGE_CORRELATION = 0.05      # ... si le décalage améliore nettement l'alignement
PART_MOIS_SUSPECTS_MAX = 0.02
PART_TROUS_MAX = 0.02

# Fuseau de la bourse d'origine de chaque indice (sert seulement à exprimer l'heure locale).
FUSEAUX = {
    "USTEC": "America/New_York", "US500": "America/New_York", "US30": "America/New_York",
    "DE30": "Europe/Berlin", "FR40": "Europe/Paris", "STOXX50": "Europe/Berlin", "UK100": "Europe/London",
    "AUS200": "Australia/Sydney", "JP225": "Asia/Tokyo", "HK50": "Asia/Hong_Kong",
    "NETH25": "Europe/Amsterdam", "SPN35": "Europe/Madrid", "CHINAH": "Asia/Hong_Kong",
}
ABSENTS_SI_PAS_DE_DONNEES = "aucun historique de ticks public trouvé (voir docs/recherche/sources_donnees.md)"


def _mois(dossier: Path) -> dict[tuple[int, int], Path]:
    return {(int(f.name[:4]), int(f.name[5:7])): f for f in sorted(dossier.glob("*.json"))} if dossier.exists() else {}


def _decalage_local(t: np.ndarray, fuseau: str) -> np.ndarray:
    """Décalage (secondes) entre l'heure locale du fuseau et l'UTC, à chaque instant."""
    heures = np.unique(t // 3600)
    tz = ZoneInfo(fuseau)
    off = np.array([int(_dt.datetime.fromtimestamp(int(h) * 3600, tz).utcoffset().total_seconds()) for h in heures], dtype=np.int64)
    return off[np.searchsorted(heures, t // 3600)]


def profil_mois(sec: np.ndarray, mid: np.ndarray, fuseau: str) -> np.ndarray:
    """Agitation moyenne par tranche de 5 minutes en heure locale (normalisée ; NaN si trop peu de données)."""
    minute = sec // 60
    dernier = np.r_[np.flatnonzero(np.diff(minute)), sec.shape[0] - 1]
    m, p = minute[dernier], mid[dernier]
    suite = np.diff(m) == 1
    r = np.abs(np.diff(np.log(p)))[suite]
    t = m[1:][suite] * 60
    if t.shape[0] < 1000:
        return np.full(N_TR, np.nan)
    tr = ((t + _decalage_local(t, fuseau)) % JOUR) // (PAS * 60)
    somme = np.bincount(tr, weights=r, minlength=N_TR)
    compte = np.bincount(tr, minlength=N_TR)
    prof = np.where(compte >= 20, somme / np.maximum(compte, 1), np.nan)
    moy = np.nanmean(prof) if np.isfinite(prof).any() else np.nan
    return prof / moy if moy and np.isfinite(moy) and moy > 0 else np.full(N_TR, np.nan)


def _correlation(a: np.ndarray, b: np.ndarray) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 100:
        return float("nan")
    x, y = np.log(a[ok]), np.log(b[ok])
    if x.std() == 0 or y.std() == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def meilleur_decalage(prof: np.ndarray, reference: np.ndarray) -> dict:
    """Décalage (en tranches de 5 minutes) qui aligne le mieux le profil du mois sur le profil habituel."""
    cors = {k: _correlation(np.roll(prof, k), reference) for k in DECALAGES}
    c0 = cors[0]
    valides = {k: c for k, c in cors.items() if np.isfinite(c)}
    if not valides or not np.isfinite(c0):
        return {"mesurable": False}
    k = max(valides, key=lambda q: valides[q])
    return {"mesurable": True, "decalage_min": int(k * PAS), "correlation_0": round(c0, 4), "correlation_meilleure": round(valides[k], 4),
            "correlation_une_heure": round(float(np.nanmax([cors.get(-12, np.nan), cors.get(12, np.nan)])), 4),
            "suspect": bool(abs(k) >= SEUIL_DECALAGE and valides[k] - c0 > MARGE_CORRELATION)}


def _presence(sec: np.ndarray) -> dict:
    """Présence de cotation par journée de séance et par tranche de 5 minutes depuis 17:00 à New York."""
    depuis17 = (sec + decalage_ny(sec) + 7 * 3600) % JOUR
    js = jour_de_seance(sec)
    jours, nsec = np.unique(js, return_counts=True)
    jours = jours[nsec >= 3600]
    tr = depuis17 // (PAS * 60)
    cle = np.unique(js * 1000 + tr)
    j, c = cle // 1000, cle % 1000
    gard = np.isin(j, jours)
    j, c = j[gard], c[gard]
    grille = np.zeros((jours.shape[0], N_TR), dtype=bool)
    grille[np.searchsorted(jours, j), c] = True
    return {"jours": jours, "grille": grille}


def _de_recherche(annee: int, mois: int) -> bool:
    """Le mois entier est-il avant la zone de contrôle ? (seuls ces mois donnent leurs prix)"""
    return _dt.date(annee + (mois == 12), mois % 12 + 1, 1) <= scelle.date_debut("controle")


def analyser_mois(chemin_npz: str, fuseau: str, prix: bool = True) -> dict:
    """Mesures d'un mois. `prix=False` : l'heure des cotations seulement, sans ouvrir les prix (« profil » vide)."""
    z = np.load(chemin_npz)
    sec = z["sec"].astype(np.int64)
    if sec.shape[0] < 3600:
        return {"vide": True}
    prof = profil_mois(sec, (z["bc"].astype(np.float64) + z["ac"].astype(np.float64)) * 0.5, fuseau) if prix else np.full(N_TR, np.nan)
    pr = _presence(sec)
    grille, jours = pr["grille"], pr["jours"]
    nj = jours.shape[0]
    if nj == 0:
        return {"vide": True}
    attendu = grille.mean(axis=0) >= 0.6
    idx = np.flatnonzero(attendu)
    debut_min, fin_min = (int(idx[0] * PAS), int((idx[-1] + 1) * PAS)) if idx.shape[0] else (0, 0)
    # pauses habituelles à l'intérieur de la journée (tranches non attendues entre le début et la fin)
    pauses = []
    if idx.shape[0]:
        dedans = ~attendu[idx[0]: idx[-1] + 1]
        k = 0
        while k < dedans.shape[0]:
            if dedans[k]:
                k2 = k
                while k2 < dedans.shape[0] and dedans[k2]:
                    k2 += 1
                pauses.append([int((idx[0] + k) * PAS), int((idx[0] + k2) * PAS)])
                k = k2
            else:
                k += 1
    trous, min_attendues, min_trous, partielles = [], 0, 0, 0
    for a in range(nj):
        present = grille[a]
        if attendu.sum() == 0:
            continue
        part = float((present & attendu).sum() / attendu.sum())
        if part < 0.5:
            partielles += 1
            continue
        min_attendues += int(attendu.sum()) * PAS
        manque = attendu & ~present
        k = 0
        while k < N_TR:
            if manque[k]:
                k2 = k
                while k2 < N_TR and (manque[k2] or not attendu[k2]):
                    k2 += 1
                # ne compter que les tranches attendues
                n_att = int((attendu[k:k2] & ~present[k:k2]).sum())
                if n_att * PAS >= 30:
                    t0 = int(jours[a]) * JOUR - 7 * 3600 - int(decalage_ny(np.array([int(jours[a]) * JOUR]))[0]) + k * PAS * 60
                    trous.append([t0, n_att * PAS])
                    min_trous += n_att * PAS
                k = k2
            else:
                k += 1
    return {"vide": False, "profil": [None if not np.isfinite(v) else round(float(v), 5) for v in prof], "jours": int(nj),
            "debut_min": debut_min, "fin_min": fin_min, "pauses": pauses, "journees_ecourtees": partielles,
            "minutes_attendues": min_attendues, "minutes_de_trous": min_trous, "trous": sorted(trous, key=lambda x: -x[1])[:5]}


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
        meta = acces.meta_mois(sym, *cle)            # par le gardien : ni prix ni spread pour un mois scellé ou de contrôle
        for k in ("ticks_bruts", "ticks_gardes", "hors_ordre", "doublons_exacts", "spread_invalide", "pics_retires", "lignes_rejetees", "nb_trous_2min"):
            cumul[k] += int(meta.get(k, 0))
        if meta.get("ticks_gardes", 0) == 0 or meta.get("secondes", 0) == 0:
            vides.append(f"{cle[0]}-{cle[1]:02d}")
            continue
        par_an.setdefault(cle[0], []).append(meta["ticks_gardes"] / meta["secondes"])
        if "spread_median" in meta:
            spread_an.setdefault(cle[0], []).append(meta["spread_median"])
    fuseau = FUSEAUX[sym]
    mois = {}
    for cle in sorted(libres):
        mois[f"{cle[0]}-{cle[1]:02d}"] = analyser_mois(str(libres[cle].with_suffix(".npz")), fuseau, _de_recherche(*cle))
    recherche = {f"{y}-{m:02d}" for y, m in libres if _de_recherche(y, m)}
    profils = {k: np.array([np.nan if v is None else v for v in m["profil"]]) for k, m in mois.items() if not m.get("vide") and k in recherche}
    # profil habituel : médiane des mois (tranches connues dans au moins 30 % des mois)
    if profils:
        pile = np.vstack(list(profils.values()))
        connu = np.isfinite(pile).mean(axis=0) >= 0.3
        with np.errstate(all="ignore"):
            reference = np.where(connu, np.nanmedian(pile, axis=0), np.nan)
    else:
        reference = np.full(N_TR, np.nan)
    heures = {k: meilleur_decalage(p, reference) for k, p in profils.items()}
    suspects = [k for k, h in heures.items() if h.get("suspect")]
    non_mesurables = [k for k, h in heures.items() if not h.get("mesurable")]
    mesures = [h for h in heures.values() if h.get("mesurable")]
    # blocs d'horaires du courtier source
    blocs = []
    for k, m in mois.items():
        if m.get("vide"):
            continue
        h = (m["debut_min"], m["fin_min"], tuple(tuple(p) for p in m["pauses"]))
        if blocs and blocs[-1]["horaire"] == h:
            blocs[-1]["dernier"] = k
        else:
            blocs.append({"horaire": h, "premier": k, "dernier": k})
    blocs_txt = [{"du": b["premier"], "au": b["dernier"], "debut_min_depuis_17h_NY": b["horaire"][0], "fin_min_depuis_17h_NY": b["horaire"][1],
                  "pauses": [list(p) for p in b["horaire"][2]]} for b in blocs]
    min_att = sum(m.get("minutes_attendues", 0) for m in mois.values())
    min_trous = sum(m.get("minutes_de_trous", 0) for m in mois.values())
    trous = sorted([t for m in mois.values() for t in m.get("trous", [])], key=lambda x: -x[1])[:8]

    def iso(t):
        return _dt.datetime.fromtimestamp(t, _dt.timezone.utc).strftime("%Y-%m-%d %H:%M")

    conf = couts.config()["symboles"].get(sym, {})
    return {
        "symbole": sym, "fusion": conf.get("fusion"), "source": conf.get("source", "exness"), "fuseau_de_la_bourse": fuseau,
        "premier_mois": f"{y0}-{m0:02d}", "dernier_mois": f"{y1}-{m1:02d}", "n_mois": len(tous), "mois_manquants": manquants,
        "mois_vides": vides, "journees_de_seance_hors_scelle": int(sum(m.get("jours", 0) for m in mois.values())),
        **{k: int(v) for k, v in cumul.items()},
        "ticks_par_seconde_cotee_par_an": {str(a): round(float(np.mean(v)), 2) for a, v in sorted(par_an.items())},
        "spread_source_median_par_an": {str(a): round(float(np.nanmedian(v)), 2) for a, v in sorted(spread_an.items())},
        "heure": {
            "mois_a_mesurer": len(recherche), "mois_mesures": len(mesures), "mois_suspects": suspects, "mois_non_mesurables": non_mesurables,
            "correlation_moyenne_sans_decalage": round(float(np.mean([h["correlation_0"] for h in mesures])), 4) if mesures else None,
            "correlation_moyenne_decale_d_une_heure": round(float(np.mean([h["correlation_une_heure"] for h in mesures])), 4) if mesures else None,
            "decalages_trouves_min": dict(Counter(str(h["decalage_min"]) for h in mesures).most_common(6)),
            "details_des_mois_suspects": {k: heures[k] for k in suspects},
        },
        "horaires_du_courtier_source": blocs_txt,
        "journees_ecourtees": int(sum(m.get("journees_ecourtees", 0) for m in mois.values())),
        "minutes_attendues": int(min_att), "minutes_de_trous_inattendus": int(min_trous),
        "part_de_trous_inattendus": round(min_trous / min_att, 5) if min_att else None,
        "plus_longs_trous": [{"debut_utc": iso(a), "minutes": int(d)} for a, d in trous],
    }


def main() -> int:
    from outils import empreintes
    res = {"juge": "outils/qualite_donnees.py", "empreinte_juges": empreintes.empreinte_globale(),
           "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "sources": {"exness": "archive publique de ticks Exness (ticks.ex2archive.com)", "alpari": "archive publique de ticks Alpari (ticks.alpari.org)"},
           "debut_scelle": str(scelle.date_debut("scelle")), "symboles": {},
           "methode_erreurs_d_heure": "profil d'agitation par tranche de 5 minutes en heure locale de la bourse, comparé au profil habituel ; "
                                      f"mois suspect si un décalage d'au moins {SEUIL_DECALAGE * PAS} minutes améliore la corrélation de plus de {MARGE_CORRELATION}"}
    syms = list(couts.config()["symboles"])
    with ProcessPoolExecutor(max_workers=3) as ex:
        for sym, r in zip(syms, ex.map(controler, syms)):
            res["symboles"][sym] = r
            print(sym, {k: r.get(k) for k in ("n_mois", "mois_manquants", "hors_ordre", "doublons_exacts", "pics_retires", "part_de_trous_inattendus")},
                  "heure:", {k: (r.get("heure") or {}).get(k) for k in ("mois_mesures", "mois_suspects", "correlation_moyenne_sans_decalage",
                                                                         "correlation_moyenne_decale_d_une_heure", "decalages_trouves_min")}, flush=True)
    fusion_couverts = {s.get("fusion") for s in res["symboles"].values() if not s.get("erreur")}
    tous_fusion = ["NAS100", "US500", "US30", "GER40", "UK100", "FRA40", "EUSTX50", "AUS200", "JP225", "HK50", "NETH25", "CA60", "E35", "CHINAH"]
    res["indices_sans_donnees"] = {f: ABSENTS_SI_PAS_DE_DONNEES for f in tous_fusion if f not in fusion_couverts}
    problemes = []
    for sym, s in res["symboles"].items():
        if s.get("erreur"):
            problemes.append(f"{sym} : {s['erreur']}")
            continue
        if s.get("mois_manquants") or s.get("mois_vides"):
            problemes.append(f"{sym} : mois manquants ou vides {s.get('mois_manquants')} {s.get('mois_vides')}")
        h = s["heure"]
        if h["mois_mesures"] and len(h["mois_suspects"]) > PART_MOIS_SUSPECTS_MAX * h["mois_mesures"]:
            problemes.append(f"{sym} : {len(h['mois_suspects'])} mois aux horodatages suspects {h['mois_suspects']}")
        if h["mois_mesures"] < 0.8 * max(1, h["mois_a_mesurer"]):
            problemes.append(f"{sym} : test d'heure mesurable sur seulement {h['mois_mesures']} mois")
        if s["hors_ordre"] > 1e-6 * max(1, s["ticks_bruts"]):
            problemes.append(f"{sym} : {s['hors_ordre']} ticks hors ordre")
        if s["part_de_trous_inattendus"] is not None and s["part_de_trous_inattendus"] > PART_TROUS_MAX:
            problemes.append(f"{sym} : {100 * s['part_de_trous_inattendus']:.1f} % de trous inattendus")
    res["problemes"] = problemes
    res["verdict"] = "OK" if not problemes else "A_REVOIR"
    SORTIE.mkdir(parents=True, exist_ok=True)
    (SORTIE / "qualite_donnees.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    L = ["# Qualité de l'historique de ticks", "",
         "Sources : " + " ; ".join(f"{k} = {v}" for k, v in res["sources"].items()) + f". Verdict : **{res['verdict']}**.", "",
         "| Indice (Fusion) | Source | Mois | Manquants | Ticks lus | Hors ordre | Doublons retirés | Aberrants retirés | Ticks/s (première → dernière année) | "
         "Mois à l'heure suspecte | Alignement (sans décalage / décalé d'1 h) | Trous inattendus | Journées écourtées |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for sym, s in res["symboles"].items():
        if s.get("erreur"):
            L.append(f"| {sym} | {s['erreur']} ||||||||||||")
            continue
        d = s["ticks_par_seconde_cotee_par_an"]
        ans = sorted(d)
        h = s["heure"]
        L.append(f"| {sym} ({s['fusion']}) | {s['source']} | {s['n_mois']} ({s['premier_mois']} → {s['dernier_mois']}) | {len(s['mois_manquants'])} | "
                 f"{s['ticks_bruts']:,} | {s['hors_ordre']:,} | {s['doublons_exacts']:,} | {s['pics_retires']} | {d[ans[0]]} → {d[ans[-1]]} | "
                 f"{len(h['mois_suspects'])} sur {h['mois_mesures']} | {h['correlation_moyenne_sans_decalage']} / {h['correlation_moyenne_decale_d_une_heure']} | "
                 f"{100 * (s['part_de_trous_inattendus'] or 0):.2f} % | {s['journees_ecourtees']} |".replace(",", " "))
    L += ["", "Lecture : « alignement » = ressemblance (corrélation) entre le profil d'agitation du mois sur 24 heures et le profil habituel de l'indice ; "
          "elle doit être nettement plus forte sans décalage qu'avec une heure de décalage.", "",
          "Indices de Fusion sans historique de ticks public trouvé : " + (", ".join(res["indices_sans_donnees"]) or "aucun") + ".", "",
          "## Horaires de cotation du courtier source (minutes depuis 17:00 à New York)", ""]
    for sym, s in res["symboles"].items():
        if s.get("erreur"):
            continue
        L.append(f"- **{sym}** : " + " ; ".join(f"{b['du']} → {b['au']} : {b['debut_min_depuis_17h_NY']}–{b['fin_min_depuis_17h_NY']}"
                                                 + (f" (pauses {b['pauses']})" if b['pauses'] else "") for b in s["horaires_du_courtier_source"][:14])
                 + (" ; …" if len(s["horaires_du_courtier_source"]) > 14 else ""))
    L += ["", "Détails complets : `rapports/etape1/qualite_donnees.json`."]
    if problemes:
        L += ["", "## Points à revoir", ""] + [f"- {p}" for p in problemes]
    (SORTIE / "qualite_donnees.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("VERDICT", res["verdict"], problemes)
    return 0 if res["verdict"] == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
