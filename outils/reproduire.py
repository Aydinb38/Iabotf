"""JUGE — reproductibilité (§5, porte, ligne 5) : relancer l'étape donne les mêmes chiffres.

Chaque étape décrit comment refaire son résultat dans rapports/etape<N>/champion.json :
    {"description": "...",
     "relances": [{"commande": "python3 -m labo.experiences.e3_t012 --sortie {sortie}",
                   "enregistre": "rapports/etape3/tables/t012.parquet"}, ...]}

La liste d'ordres du champion couronné par la machine à boucles (rapports/boucles/etat.json) doit figurer parmi les
fichiers relancés. `reproduire.py` relance chaque commande vers un fichier temporaire, puis compare avec le fichier
enregistré : pour une liste d'ordres (.parquet, .csv), mêmes colonnes, mêmes lignes, valeurs numériques égales à 1e-9
près ; pour un fichier JSON, TOUTES les valeurs numériques à 1e-9 près. Il écrit rapports/etape<N>/reproductibilite.json.

    python outils/reproduire.py --etape 3 [--delai 7200]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
TOLERANCE = 1e-9
IGNORER = ("quand", "duree_s", "duree", "date", "horodatage", "temps_calcul_s")


def comparer_valeurs(a, b, chemin: str = "") -> list[str]:
    """Liste des différences entre deux structures JSON (nombres comparés à 1e-9 près)."""
    ecarts: list[str] = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in IGNORER:
                continue
            if k not in a or k not in b:
                ecarts.append(f"{chemin}/{k} : présent d'un seul côté")
            else:
                ecarts += comparer_valeurs(a[k], b[k], f"{chemin}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            ecarts.append(f"{chemin} : longueurs {len(a)} et {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                ecarts += comparer_valeurs(x, y, f"{chemin}[{i}]")
                if len(ecarts) > 200:
                    break
    elif isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        if a != b:
            ecarts.append(f"{chemin} : {a!r} contre {b!r}")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        fa, fb = float(a), float(b)
        if math.isnan(fa) and math.isnan(fb):
            return ecarts
        if not (abs(fa - fb) <= TOLERANCE * max(1.0, abs(fa), abs(fb))):
            ecarts.append(f"{chemin} : {fa!r} contre {fb!r}")
    elif a != b:
        ecarts.append(f"{chemin} : types différents")
    return ecarts


def comparer_tables(ancien: Path, nouveau: Path) -> list[str]:
    """Différences entre deux listes d'ordres (.parquet ou .csv) : colonnes, nombre de lignes, valeurs."""
    import numpy as np
    import pandas as pd

    def lire(c: Path):
        return pd.read_parquet(c) if c.suffix == ".parquet" else pd.read_csv(c)

    a, b = lire(ancien), lire(nouveau)
    if sorted(map(str, a.columns)) != sorted(map(str, b.columns)):
        return [f"colonnes différentes : {sorted(set(map(str, a.columns)) ^ set(map(str, b.columns)))}"]
    if len(a) != len(b):
        return [f"nombre de lignes : {len(a)} contre {len(b)}"]
    ecarts = []
    for c in a.columns:
        x, y = a[c], b[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y) and not pd.api.types.is_bool_dtype(x):
            fx, fy = x.to_numpy(np.float64, na_value=np.nan), y.to_numpy(np.float64, na_value=np.nan)
            egal = (np.isnan(fx) & np.isnan(fy)) | (np.abs(fx - fy) <= TOLERANCE * np.maximum(1.0, np.maximum(np.abs(fx), np.abs(fy))))
        else:
            egal = (x.astype(str).to_numpy() == y.astype(str).to_numpy())
        if not egal.all():
            k = int(np.flatnonzero(~egal)[0])
            ecarts.append(f"colonne {c} : {int((~egal).sum())} lignes différentes (ligne {k} : {x.iloc[k]!r} contre {y.iloc[k]!r})")
    return ecarts


def _sha(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def reproduire(etape: int, delai: int = 7200, racine: Path = RACINE) -> dict:
    from outils import boucle, empreintes
    base = {"juge": "outils/reproduire.py", "etape": etape, "identique": False}
    dossier = racine / "rapports" / f"etape{etape}"
    fiche = dossier / "champion.json"
    if not fiche.exists():
        return base | {"raison": "champion.json absent"}
    try:
        relances = json.loads(fiche.read_text(encoding="utf-8")).get("relances") or []
    except ValueError:
        return base | {"raison": "champion.json illisible"}
    champion = (boucle.lire_etat().get("champions") or {}).get(str(etape)) or {}
    if not champion.get("table"):
        return base | {"raison": "aucun champion couronné par la machine à boucles pour cette étape"}
    if champion["table"] not in [x.get("enregistre") for x in relances]:
        return base | {"raison": f"la liste d'ordres du champion ({champion['table']}) n'est pas parmi les fichiers relancés"}
    if not (racine / champion["table"]).exists() or _sha(racine / champion["table"]) != champion.get("sha256"):
        return base | {"raison": "la liste d'ordres du champion a changé depuis son couronnement"}
    fichiers, tous_ecarts = [], []
    debut = _dt.datetime.now(_dt.timezone.utc)
    for x in relances:
        enregistre = racine / str(x.get("enregistre"))
        if not x.get("commande") or "{sortie}" not in x["commande"] or not enregistre.exists():
            return base | {"raison": f"relance invalide ou fichier enregistré absent : {x.get('enregistre')}"}
        with tempfile.TemporaryDirectory(prefix="scalpia_repro_") as tmp:
            sortie = Path(tmp) / ("resultat" + enregistre.suffix)
            commande = x["commande"].replace("{sortie}", shlex.quote(str(sortie)))
            try:
                r = subprocess.run(commande, shell=True, cwd=racine, capture_output=True, text=True, timeout=delai)
                code, erreur = r.returncode, r.stderr[-2000:]
            except subprocess.TimeoutExpired:
                code, erreur = -1, f"délai dépassé ({delai} s)"
            if code != 0 or not sortie.exists():
                return base | {"raison": f"la relance a échoué (code {code}) : {x['commande']}", "erreur": erreur}
            if enregistre.suffix in (".parquet", ".csv"):
                ecarts = comparer_tables(enregistre, sortie)
            else:
                ecarts = comparer_valeurs(json.loads(enregistre.read_text(encoding="utf-8")), json.loads(sortie.read_text(encoding="utf-8")))
        fichiers.append({"enregistre": str(x["enregistre"]), "sha256": _sha(enregistre), "commande": x["commande"], "n_ecarts": len(ecarts)})
        tous_ecarts += [f"{x['enregistre']} : {e}" for e in ecarts]
    return base | {"identique": not tous_ecarts, "ecarts": tous_ecarts[:50], "n_ecarts": len(tous_ecarts), "fichiers": fichiers,
                   "sha256_champion": champion["sha256"], "sha256_fiche": _sha(fiche),
                   "empreinte_juges": empreintes.empreinte_globale(racine),
                   "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "duree_s": (_dt.datetime.now(_dt.timezone.utc) - debut).total_seconds()}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--etape", type=int, required=True)
    p.add_argument("--delai", type=int, default=7200)
    a = p.parse_args()
    res = reproduire(a.etape, a.delai)
    dossier = RACINE / "rapports" / f"etape{a.etape}"
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "reproductibilite.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("IDENTIQUE" if res["identique"] else "DIFFÉRENT : " + str(res.get("raison") or res.get("ecarts")))
    return 0 if res["identique"] else 1


if __name__ == "__main__":
    sys.exit(main())
