"""Ticks de l'archive publique Alpari (https://ticks.alpari.org/mt5/) convertis vers la couche S1 (UTC).

Pourquoi : l'archive Exness ne contient pas NETH25, E35 (IBEX 35) ni CHINAH. Alpari les publie depuis mars 2024
(bid et ask, un fichier texte par jour, heure du serveur). Elle sert aussi de deuxième source indépendante
pour contrôler la concordance des dix autres indices (outils/concordance.py).

Heure : les fichiers sont en heure du serveur Alpari. Mesure (rapports/etape1/concordance.json) : UTC+2 en
hiver et UTC+3 en été, avec les dates EUROPÉENNES de changement d'heure. La conversion ci-dessous applique
cette règle ; elle est vérifiée par corrélation avec Exness et par le test d'heure de outils/qualite_donnees.py.

Un fichier mensuel couvre les jours du mois en heure serveur : les 2 ou 3 dernières heures UTC d'un mois sont
donc dans le fichier du mois suivant. `lire_mois_utc` recolle les deux fichiers pour rendre un mois UTC exact.

    python3 -m labo.donnees.alpari convertir NETH25 SPN35 CHINAH      (mois déjà téléchargés, hors zone scellée)
"""
from __future__ import annotations

import datetime as _dt
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from labo.donnees import convertir, telecharger_secondaire as ts  # noqa: E402
from outils import scelle  # noqa: E402
from outils.temps import heure_ete_ue  # noqa: E402

DOSSIER = RACINE / "donnees"
H = 3600 * 1000


def vers_utc_ms(t_serveur_ms: np.ndarray) -> np.ndarray:
    """Heure serveur Alpari (UTC+2 l'hiver, UTC+3 l'été, dates européennes) -> UTC, en millisecondes."""
    t = np.asarray(t_serveur_ms, dtype=np.int64)
    essai = t - 2 * H
    return np.where(heure_ete_ue(essai // 1000), t - 3 * H, essai)


def _zip(sym: str, y: int, m: int) -> Path:
    return ts.chemin_alpari(sym, y, m)


def _debut_mois_ms(y: int, m: int) -> int:
    return int((_dt.date(y, m, 1) - _dt.date(1970, 1, 1)).days) * 86400 * 1000


def _suivant(y: int, m: int) -> tuple[int, int]:
    return (y + 1, 1) if m == 12 else (y, m + 1)


def lire_mois_utc(sym: str, y: int, m: int):
    """Ticks du mois UTC (y, m) : (t_ms UTC, bid, ask, lignes rejetées). Recolle le fichier du mois suivant s'il existe."""
    d0, d1 = _debut_mois_ms(y, m), _debut_mois_ms(*_suivant(y, m))
    ts_, bs, as_ = [], [], []
    for (yy, mm) in ((y, m), _suivant(y, m)):
        z = _zip(sym, yy, mm)
        if not z.exists():
            continue
        x = ts.lire_alpari(z)
        t = vers_utc_ms(x["t_ms"])
        g = (t >= d0) & (t < d1)
        ts_.append(t[g]); bs.append(x["bid"][g]); as_.append(x["ask"][g])
    if not ts_:
        return np.zeros(0, np.int64), np.zeros(0), np.zeros(0), 0
    t, b, a = np.concatenate(ts_), np.concatenate(bs), np.concatenate(as_)
    ok = np.isfinite(b) & np.isfinite(a)
    return t[ok].astype(np.int64), b[ok].astype(np.float64), a[ok].astype(np.float64), int((~ok).sum())


def convertir_symbole(sym: str) -> list[dict]:
    """Convertit tous les mois téléchargés d'un symbole (zone scellée refusée) vers donnees/s1/<sym>/."""
    res = []
    dossier = DOSSIER / "secondaire" / "alpari" / sym
    mois = sorted({(int(f.name[:4]), int(f.name[4:6])) for f in dossier.glob("*_mt5_*.zip")})
    ds = scelle.debut_scelle() * 1000
    for (y, m) in mois:
        if _debut_mois_ms(y, m) >= ds:
            continue
        sortie = DOSSIER / "s1" / sym / f"{y}_{m:02d}.npz"
        if sortie.exists() and sortie.with_suffix(".json").exists():
            res.append({"mois": f"{y}-{m:02d}", "etat": "deja"})
            continue
        meta = convertir.convertir_mois(_zip(sym, y, m), sortie, lecteur=lambda: lire_mois_utc(sym, y, m), source="alpari")
        res.append({"mois": f"{y}-{m:02d}", "etat": "ok", **{k: meta.get(k) for k in ("ticks_bruts", "ticks_gardes", "hors_ordre", "doublons_exacts",
                                                                                 "pics_retires", "secondes", "spread_median", "echelle")}})
        print(sym, res[-1], flush=True)
    return res


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "convertir":
        for s in sys.argv[2:]:
            convertir_symbole(s)
    else:
        print(__doc__)
