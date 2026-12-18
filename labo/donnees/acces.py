"""Accès unique aux données de marché. Toute lecture passe ici et donc par le gardien du scellé.

Disposition des fichiers (créée par telecharger_exness.py puis ranger_scelle.py) :
    donnees/s1/<SYMBOLE>/<AAAA>_<MM>.npz          zones recherche et contrôle
    donnees/scelle/s1/<SYMBOLE>/<AAAA>_<MM>.npz   zone scellée (illisible tant qu'elle est verrouillée)
"""
from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path

import numpy as np

from outils import scelle

RACINE = Path(__file__).resolve().parents[2]
DOSSIER = RACINE / "donnees"
JOUR = 86400
CHAMPS = ("sec", "bo", "bh", "bl", "bc", "ao", "ah", "al", "ac", "n")


def _s(iso: str) -> int:
    d = _dt.date.fromisoformat(iso)
    return (d - _dt.date(1970, 1, 1)).days * JOUR


def _mois_entre(debut_s: int, fin_s: int):
    d = _dt.date(1970, 1, 1) + _dt.timedelta(days=debut_s // JOUR)
    f = _dt.date(1970, 1, 1) + _dt.timedelta(days=(fin_s - 1) // JOUR)
    y, m = d.year, d.month
    while (y, m) <= (f.year, f.month):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def chemin_mois(sym: str, y: int, m: int) -> Path:
    debut_mois = _s(f"{y:04d}-{m:02d}-01")
    if debut_mois >= scelle.debut_scelle():
        return DOSSIER / "scelle" / "s1" / sym / f"{y}_{m:02d}.npz"
    return DOSSIER / "s1" / sym / f"{y}_{m:02d}.npz"


def charger_s1(sym: str, debut: str, fin: str, motif: str = "") -> dict:
    """Barres d'une seconde de [debut, fin) (dates ISO, UTC, fin exclue). Prix en centièmes (int32)."""
    d, f = _s(debut), _s(fin)
    scelle.verifier(d, f, motif or f"charger_s1 {sym} {debut} {fin}")
    morceaux = {k: [] for k in CHAMPS}
    echelle = None
    for (y, m) in _mois_entre(d, f):
        ch = chemin_mois(sym, y, m)
        if not ch.exists():
            continue
        z = np.load(ch)
        e = float(z["echelle"][0])
        if echelle is None:
            echelle = e
        elif e != echelle:
            raise ValueError(f"{sym}: échelle de prix variable ({echelle} puis {e})")
        sec = z["sec"]
        a = np.searchsorted(sec, d, side="left")
        b = np.searchsorted(sec, f, side="left")
        if b > a:
            for k in CHAMPS:
                morceaux[k].append(z[k][a:b])
    if echelle is None:
        return {k: np.zeros(0, np.int64 if k == "sec" else np.int32) for k in CHAMPS} | {"echelle": 100.0}
    res = {k: np.concatenate(morceaux[k]) if morceaux[k] else np.zeros(0, np.int32) for k in CHAMPS}
    res["echelle"] = echelle
    return res


def charger_milieu(sym: str, debut: str, fin: str, motif: str = "") -> dict:
    """Prix milieu (bid+ask)/2 par seconde, en points : sec, mo, mh, ml, mc (float64), n, et spread source (points)."""
    s = charger_s1(sym, debut, fin, motif)
    e = 2.0 * s["echelle"]
    return {
        "sec": s["sec"].astype(np.int64),
        "mo": (s["bo"].astype(np.float64) + s["ao"]) / e,
        "mh": (s["bh"].astype(np.float64) + s["ah"]) / e,
        "ml": (s["bl"].astype(np.float64) + s["al"]) / e,
        "mc": (s["bc"].astype(np.float64) + s["ac"]) / e,
        "n": s["n"],
        "spread_source": (s["ac"].astype(np.float64) - s["bc"]) / s["echelle"],
    }


def lire_ticks(sym: str, y: int, m: int, motif: str = ""):
    """Ticks bruts d'un mois UTC, quelle que soit l'archive d'origine : (t_ms, bid, ask, lignes rejetées).

    Passe par le gardien du scellé comme toute autre lecture."""
    d = _s(f"{y:04d}-{m:02d}-01")
    f = _s(f"{y + (m == 12):04d}-{m % 12 + 1:02d}-01")
    scelle.verifier(d, f, motif or f"lire_ticks {sym} {y}-{m:02d}")
    from labo import couts
    source = couts.config()["symboles"].get(sym, {}).get("source", "exness")
    if source == "alpari":
        from labo.donnees import alpari
        return alpari.lire_mois_utc(sym, y, m)
    from labo.donnees.exness import lire_zip
    zone = DOSSIER / "scelle" / "brut" if d >= scelle.debut_scelle() else DOSSIER / "brut"
    return lire_zip(zone / sym / f"Exness_{sym}_{y}_{m:02d}.zip")


def meta_mois(sym: str, y: int, m: int) -> dict | None:
    ch = chemin_mois(sym, y, m).with_suffix(".json")
    if not ch.exists():
        return None
    debut_mois = _s(f"{y:04d}-{m:02d}-01")
    if debut_mois >= scelle.debut_scelle():
        # les contrôles de qualité (trous, doublons, densité) restent consultables : ils ne contiennent aucun prix exploitable
        pass
    return json.loads(ch.read_text())


def symboles() -> list[str]:
    d = DOSSIER / "s1"
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.exists() else []
