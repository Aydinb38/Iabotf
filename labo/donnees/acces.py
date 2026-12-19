"""JUGE — accès unique aux données de marché. Toute lecture passe ici et donc par le gardien du scellé.

* Zone scellée : refusée tant qu'elle est verrouillée (outils/scelle.py).
* Zone de contrôle : refusée sauf si l'appelant donne `regard_controle=(étape, motif)` ; le regard est alors inscrit
  au registre et entre dans la correction du nombre d'essais.
* Mois absent : erreur par défaut (`mois_absents="erreur"`), pour qu'un score ne soit jamais annoncé sur une période
  plus longue que celle réellement lue ; `mois_absents="tolerer"` l'accepte et rend la liste des mois manquants.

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


def _garde(d: int, f: int, motif: str, regard_controle: tuple | None) -> None:
    """Gardien commun : scellé refusé s'il est verrouillé ; zone de contrôle refusée sans regard déclaré."""
    scelle.verifier(d, f, motif)
    if f > scelle.debut_controle() and d < scelle.debut_scelle():
        if not regard_controle or len(regard_controle) != 2 or not str(regard_controle[1]).strip():
            raise scelle.AccesControleRefuse(
                "Zone de contrôle : lecture refusée sans regard déclaré (donner regard_controle=(étape, motif)) ; "
                "chaque regard est compté dans la correction du nombre d'essais.")
        scelle.noter_regard_controle(int(regard_controle[0]), f"{regard_controle[1]} [{motif}]")


def charger_s1(sym: str, debut: str, fin: str, motif: str = "", regard_controle: tuple | None = None,
               mois_absents: str = "erreur", elan_jours: int = 0) -> dict:
    """Barres d'une seconde de [debut − elan_jours, fin) (dates ISO, UTC, fin exclue). Prix en centièmes (int32).

    `elan_jours` : jours lus AVANT `debut` pour amorcer des moyennes ; les mois absents de cet élan sont tolérés.
    Le résultat contient « mois_absents » : la liste des mois de [debut, fin) sans fichier."""
    if mois_absents not in ("erreur", "tolerer"):
        raise ValueError("mois_absents : « erreur » ou « tolerer »")
    d, f = _s(debut), _s(fin)
    d_lu = d - int(elan_jours) * JOUR
    motif = motif or f"charger_s1 {sym} {debut} {fin}"
    _garde(d_lu, f, motif, regard_controle)
    morceaux = {k: [] for k in CHAMPS}
    echelle = None
    absents = []
    for (y, m) in _mois_entre(d_lu, f):
        ch = chemin_mois(sym, y, m)
        if not ch.exists():
            if _s(f"{y + (m == 12):04d}-{m % 12 + 1:02d}-01") > d:        # le mois touche [debut, fin)
                absents.append(f"{y:04d}-{m:02d}")
            continue
        z = np.load(ch)
        e = float(z["echelle"][0])
        if echelle is None:
            echelle = e
        elif e != echelle:
            raise ValueError(f"{sym}: échelle de prix variable ({echelle} puis {e})")
        sec = z["sec"]
        a = np.searchsorted(sec, d_lu, side="left")
        b = np.searchsorted(sec, f, side="left")
        if b > a:
            for k in CHAMPS:
                morceaux[k].append(z[k][a:b])
    if absents and mois_absents == "erreur":
        raise FileNotFoundError(f"{sym} : mois absents de la période demandée : {', '.join(absents)} "
                                f"(mois_absents=\"tolerer\" pour l'accepter en connaissance de cause)")
    if echelle is None:
        res = {k: np.zeros(0, np.int64 if k == "sec" else np.int32) for k in CHAMPS} | {"echelle": 100.0}
    else:
        res = {k: np.concatenate(morceaux[k]) if morceaux[k] else np.zeros(0, np.int64 if k == "sec" else np.int32) for k in CHAMPS}
        res["echelle"] = echelle
    res["mois_absents"] = absents
    return res


def charger_milieu(sym: str, debut: str, fin: str, motif: str = "", regard_controle: tuple | None = None,
                   mois_absents: str = "erreur", elan_jours: int = 0) -> dict:
    """Prix milieu (bid+ask)/2 par seconde, en points : sec, mo, mh, ml, mc (float64), n, et spread source (points)."""
    s = charger_s1(sym, debut, fin, motif, regard_controle=regard_controle, mois_absents=mois_absents, elan_jours=elan_jours)
    e = 2.0 * s["echelle"]
    return {
        "sec": s["sec"].astype(np.int64),
        "mo": (s["bo"].astype(np.float64) + s["ao"]) / e,
        "mh": (s["bh"].astype(np.float64) + s["ah"]) / e,
        "ml": (s["bl"].astype(np.float64) + s["al"]) / e,
        "mc": (s["bc"].astype(np.float64) + s["ac"]) / e,
        "n": s["n"],
        "spread_source": (s["ac"].astype(np.float64) - s["bc"]) / s["echelle"],
        "mois_absents": s["mois_absents"],
    }


def lire_ticks(sym: str, y: int, m: int, motif: str = "", regard_controle: tuple | None = None):
    """Ticks bruts d'un mois UTC, dans l'ordre du temps, quelle que soit l'archive d'origine :
    (t_ms, bid, ask, lignes rejetées).

    Passe par le gardien (scellé, zone de contrôle) comme toute autre lecture."""
    d = _s(f"{y:04d}-{m:02d}-01")
    f = _s(f"{y + (m == 12):04d}-{m % 12 + 1:02d}-01")
    _garde(d, f, motif or f"lire_ticks {sym} {y}-{m:02d}", regard_controle)
    from labo import couts
    source = couts.config()["symboles"].get(sym, {}).get("source", "exness")
    if source == "alpari":
        from labo.donnees import alpari
        t, bid, ask, rejets = alpari.lire_mois_utc(sym, y, m)
    else:
        from labo.donnees.exness import lire_zip
        zone = DOSSIER / "scelle" / "brut" if d >= scelle.debut_scelle() else DOSSIER / "brut"
        t, bid, ask, rejets = lire_zip(zone / sym / f"Exness_{sym}_{y}_{m:02d}.zip")
    # quelques archives contiennent des ticks hors de l'ordre du temps : on les remet en ordre (tri stable, comme
    # labo/donnees/convertir.py), sinon le moteur au tick et la couche d'une seconde ne verraient pas le même marché
    if t.shape[0] > 1 and (np.diff(t) < 0).any():
        ordre = np.argsort(t, kind="stable")
        t, bid, ask = t[ordre], bid[ordre], ask[ordre]
    return t, bid, ask, rejets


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
