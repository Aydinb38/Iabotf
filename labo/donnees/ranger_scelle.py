"""Déplace physiquement les mois scellés hors des dossiers de recherche (donnees/s1 et donnees/brut)."""
from __future__ import annotations

import datetime as _dt
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
from outils import scelle  # noqa: E402

DOSSIER = RACINE / "donnees"


def main() -> None:
    ds = scelle.debut_scelle()
    d0 = _dt.date(1970, 1, 1) + _dt.timedelta(days=ds // 86400)
    n = 0
    for couche, motif in (("s1", "{y}_{m:02d}"), ("brut", "Exness_{sym}_{y}_{m:02d}")):
        base = DOSSIER / couche
        if not base.exists():
            continue
        for dsym in sorted(p for p in base.iterdir() if p.is_dir()):
            for f in sorted(dsym.iterdir()):
                nom = f.name
                try:
                    if couche == "s1":
                        y, m = int(nom[:4]), int(nom[5:7])
                    else:
                        morceaux = nom.split(".")[0].split("_")
                        y, m = int(morceaux[-2]), int(morceaux[-1])
                except ValueError:
                    continue
                if (y, m) >= (d0.year, d0.month):
                    dest = DOSSIER / "scelle" / couche / dsym.name
                    dest.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(f), str(dest / nom))
                    n += 1
    print(f"{n} fichiers scellés déplacés vers donnees/scelle/")


if __name__ == "__main__":
    main()
