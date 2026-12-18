"""Télécharge l'archive publique de ticks Exness et la convertit en barres d'une seconde.

Source : https://ticks.ex2archive.com/ticks/<SYMBOLE>/<AAAA>/<MM>/Exness_<SYMBOLE>_<AAAA>_<MM>.zip
(archive publique du broker Exness, sans compte ; flux « Pro », bid/ask à la milliseconde, UTC).

Usage :
    python -m labo.donnees.telecharger_exness                 # tous les indices, tout l'historique
    python -m labo.donnees.telecharger_exness USTEC US500     # seulement ces symboles
    python -m labo.donnees.telecharger_exness --garder-zip USTEC

Reprise automatique : un mois déjà converti (fichier .npz + .json présents) est sauté.
Téléchargeur poli : peu de connexions en parallèle, nouvelles tentatives espacées, aucun contournement.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
DOSSIER = RACINE / "donnees"
BASE = "https://ticks.ex2archive.com/ticks"
INDICES = ["USTEC", "US500", "US30", "DE30", "UK100", "FR40", "STOXX50", "AUS200", "JP225", "HK50"]
DEBUT = (2019, 8)


def _mois(debut=DEBUT, fin=None):
    import datetime as dt
    if fin is None:
        a = dt.datetime.now(dt.timezone.utc)
        fin = (a.year, a.month)
    y, m = debut
    while (y, m) <= fin:
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def _telecharger(url: str, dest: Path, essais: int = 5) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    for k in range(essais):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                attendu = int(r.headers.get("Content-Length") or 0)
                while True:
                    bloc = r.read(1 << 20)
                    if not bloc:
                        break
                    f.write(bloc)
            if attendu and tmp.stat().st_size != attendu:
                raise IOError(f"taille {tmp.stat().st_size} != {attendu}")
            tmp.replace(dest)
            return True
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False
            time.sleep(5 + 10 * k)
        except Exception:
            time.sleep(5 + 10 * k)
    return False


def traiter(sym: str, y: int, m: int, garder_zip: bool) -> dict:
    from labo.donnees.convertir import convertir_mois
    nom = f"Exness_{sym}_{y}_{m:02d}"
    zip_path = DOSSIER / "brut" / sym / f"{nom}.zip"
    npz = DOSSIER / "s1" / sym / f"{y}_{m:02d}.npz"
    js = npz.with_suffix(".json")
    if npz.exists() and js.exists() and (zip_path.exists() or not garder_zip):
        return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "deja"}
    if not zip_path.exists():
        ok = _telecharger(f"{BASE}/{sym}/{y}/{m:02d}/{nom}.zip", zip_path)
        if not ok:
            return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "absent"}
    try:
        if not (npz.exists() and js.exists()):
            meta = convertir_mois(zip_path, npz)
        else:
            meta = json.loads(js.read_text())
    except Exception as e:  # archive abîmée : on la retire pour qu'une relance la reprenne
        try:
            zip_path.unlink()
        except OSError:
            pass
        return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "erreur", "detail": repr(e)}
    if not garder_zip:
        zip_path.unlink(missing_ok=True)
    return {"sym": sym, "mois": f"{y}-{m:02d}", "etat": "ok", "ticks": meta.get("ticks_gardes"),
            "secondes": meta.get("secondes")}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("symboles", nargs="*", default=INDICES)
    p.add_argument("--garder-zip", action="store_true", help="conserver les archives brutes (vérifications au tick près)")
    p.add_argument("--processus", type=int, default=3)
    p.add_argument("--debut", default=None, help="AAAA-MM")
    p.add_argument("--fin", default=None, help="AAAA-MM")
    a = p.parse_args()
    debut = tuple(int(x) for x in a.debut.split("-")) if a.debut else DEBUT
    fin = tuple(int(x) for x in a.fin.split("-")) if a.fin else None
    taches = [(s, y, m) for s in a.symboles for (y, m) in _mois(debut, fin)]
    # les mois récents (les plus lourds) d'abord répartis : on alterne symboles et mois
    taches.sort(key=lambda x: (x[1], x[2], x[0]))
    journal = DOSSIER / "meta" / "telechargement.jsonl"
    journal.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    fait = 0
    with cf.ProcessPoolExecutor(a.processus) as ex, open(journal, "a") as jf:
        futs = [ex.submit(traiter, s, y, m, a.garder_zip) for (s, y, m) in taches]
        for f in cf.as_completed(futs):
            r = f.result()
            fait += 1
            jf.write(json.dumps(r) + "\n")
            jf.flush()
            if r["etat"] != "deja":
                print(f"[{fait}/{len(taches)}] {r} ({time.time() - t0:.0f}s)", flush=True)
    print("TERMINE", fait, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    sys.path.insert(0, str(RACINE))
    os.environ.setdefault("NUMBA_NUM_THREADS", "1")
    main()
