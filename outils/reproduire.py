"""JUGE — reproductibilité (§5, porte, ligne 5) : relancer l'étape donne les mêmes chiffres.

Chaque étape enregistre son champion dans rapports/etape<N>/champion.json :
    {"tour": 12, "commande": "python3 -m labo.experiences.e3_t012 --sortie {sortie}",
     "sortie": "rapports/etape3/t012_score.json", "description": "..."}

`reproduire.py` relance la commande dans un fichier temporaire, puis compare TOUTES les valeurs numériques avec le
résultat enregistré (tolérance relative 1e-9). Il écrit rapports/etape<N>/reproductibilite.json.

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


def reproduire(etape: int, delai: int = 7200, racine: Path = RACINE) -> dict:
    dossier = racine / "rapports" / f"etape{etape}"
    fiche = dossier / "champion.json"
    if not fiche.exists():
        return {"juge": "outils/reproduire.py", "etape": etape, "identique": False, "raison": "champion.json absent"}
    champion = json.loads(fiche.read_text(encoding="utf-8"))
    enregistre = racine / champion["sortie"]
    if not enregistre.exists():
        return {"juge": "outils/reproduire.py", "etape": etape, "identique": False, "raison": f"résultat enregistré absent : {champion['sortie']}"}
    with tempfile.TemporaryDirectory(prefix="scalpia_repro_") as tmp:
        sortie = Path(tmp) / "resultat.json"
        commande = champion["commande"].replace("{sortie}", shlex.quote(str(sortie)))
        debut = _dt.datetime.now(_dt.timezone.utc)
        try:
            r = subprocess.run(commande, shell=True, cwd=racine, capture_output=True, text=True, timeout=delai)
            code, erreur = r.returncode, r.stderr[-2000:]
        except subprocess.TimeoutExpired:
            code, erreur = -1, f"délai dépassé ({delai} s)"
        duree = (_dt.datetime.now(_dt.timezone.utc) - debut).total_seconds()
        if code != 0 or not sortie.exists():
            return {"juge": "outils/reproduire.py", "etape": etape, "identique": False,
                    "raison": f"la relance a échoué (code {code})", "erreur": erreur, "duree_s": duree}
        nouveau = json.loads(sortie.read_text(encoding="utf-8"))
    ancien = json.loads(enregistre.read_text(encoding="utf-8"))
    ecarts = comparer_valeurs(ancien, nouveau)
    return {"juge": "outils/reproduire.py", "etape": etape, "identique": not ecarts, "ecarts": ecarts[:50],
            "n_ecarts": len(ecarts), "commande": champion["commande"], "sortie": champion["sortie"],
            "sha256_champion": hashlib.sha256(fiche.read_bytes()).hexdigest(),
            "sha256_resultat": hashlib.sha256(enregistre.read_bytes()).hexdigest(),
            "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "duree_s": duree}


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
