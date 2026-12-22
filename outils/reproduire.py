"""JUGE — reproductibilité (§5, porte, ligne 5) : relancer l'étape donne les mêmes chiffres.

Chaque étape décrit comment refaire son résultat dans rapports/etape<N>/champion.json :
    {"description": "...",
     "relances": [{"commande": "python3 -m labo.experiences.e3_t012 --sortie {sortie}",
                   "enregistre": "rapports/etape3/tables/t012.parquet"}, ...]}

La liste d'ordres du champion couronné par la machine à boucles (rapports/boucles/etat.json) doit figurer parmi les
fichiers relancés. `reproduire.py` relance chaque commande vers un fichier temporaire, puis compare avec le fichier
enregistré : pour une liste d'ordres (.parquet, .csv), mêmes colonnes, mêmes lignes, valeurs numériques égales à 1e-9
près ; pour un fichier JSON, TOUTES les valeurs numériques à 1e-9 près. Il écrit rapports/etape<N>/reproductibilite.json.

HORS D'ATTEINTE. Une relance doit REFAIRE le résultat, pas le relire. Pendant chaque commande, le fichier enregistré et
toutes ses copies dans le projet (mêmes octets sous n'importe quel nom, donc l'archive des tables couronnées ; ou, pour
une liste d'ordres, même contenu dans un autre .parquet ou .csv) sont retirés de leur place, et git ne trouve plus
l'historique du dépôt : une commande qui lit ou copie le fichier attendu échoue donc. Les octets sont gardés, compressés,
dans rapports/.hors_d_atteinte/ et remis à la fin, même si la commande échoue ; si la machine s'arrête en route, le
prochain appel les remet (ou : python outils/reproduire.py --remettre). Rien d'autre ne doit travailler dans le dossier
du projet pendant une relance.
Ce que ce contrôle NE VOIT PAS : une commande qui porterait le résultat en elle, ou le lirait dans un fichier qui le
contient sous une autre forme. Les relances d'une étape (`commande`, `copies_mises_hors_d_atteinte`) sont dans le rapport.

    python outils/reproduire.py --etape 3 [--delai 7200]
    --delai N      secondes accordées à chaque commande
    --remettre     seulement remettre les fichiers d'une relance interrompue
Code retour : 0 si tout est identique, 1 sinon (fiche ou relance mal formée comprise : raison écrite dans le rapport).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import gzip
import hashlib
import json
import math
import os
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
TOLERANCE = 1e-9
DOSSIER_CACHE = Path("rapports") / ".hors_d_atteinte"
DOSSIERS_IGNORES = (".git", "donnees", "__pycache__")      # donnees/ : cours lus, aucune liste d'ordres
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

    a, b = _lire_liste(ancien), _lire_liste(nouveau)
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


# ------------------------------------------------------------------ mettre hors d'atteinte, puis remettre

def _lire_liste(c: Path):
    import pandas as pd
    return pd.read_parquet(c) if c.suffix == ".parquet" else pd.read_csv(c)


def _n_lignes(c: Path) -> int | None:
    """Nombre de lignes d'une liste d'ordres, sans la lire en entier (None si illisible)."""
    try:
        if c.suffix == ".parquet":
            import pyarrow.parquet as pq
            return int(pq.ParquetFile(c).metadata.num_rows)
        with open(c, "rb") as f:
            return sum(1 for ligne in f if ligne.strip()) - 1
    except Exception:
        return None


def copies_de(fichier: Path, racine: Path) -> list[Path]:
    """Le fichier et toutes ses copies dans le projet : mêmes octets, ou même liste d'ordres dans un autre fichier."""
    taille, sha = fichier.stat().st_size, _sha(fichier)
    est_liste = fichier.suffix in (".parquet", ".csv")
    n = _n_lignes(fichier) if est_liste else None
    trouves = [fichier]
    for dossier, sous, noms in os.walk(racine):
        sous[:] = [x for x in sous if x not in DOSSIERS_IGNORES and x != DOSSIER_CACHE.name]
        for nom in noms:
            c = Path(dossier) / nom
            try:
                if c == fichier or c.is_symlink() or not c.is_file():
                    continue
                pareil = c.stat().st_size == taille and _sha(c) == sha
                if not pareil and est_liste and c.suffix in (".parquet", ".csv") and n is not None and _n_lignes(c) == n:
                    pareil = not comparer_tables(fichier, c)
            except Exception:                                 # fichier illisible : ce n'est pas une copie utilisable
                continue
            if pareil:
                trouves.append(c)
    return trouves


def remettre(racine: Path = RACINE) -> list[str]:
    """Remet à leur place les fichiers d'une relance interrompue (machine arrêtée). Rend leurs chemins."""
    cache = racine / DOSSIER_CACHE
    remis = []
    for manifeste in sorted(cache.glob("*/manifeste.json")) if cache.exists() else []:
        for x in json.loads(manifeste.read_text(encoding="utf-8")):
            octets = gzip.decompress((manifeste.parent / x["garde"]).read_bytes())
            if hashlib.sha256(octets).hexdigest() != x["sha256"]:
                raise RuntimeError(f"copie de secours abîmée : {manifeste.parent / x['garde']} (pour {x['chemin']})")
            place = racine / x["chemin"]
            if place.is_symlink() or not place.is_file() or place.read_bytes() != octets:
                if place.is_dir() and not place.is_symlink():
                    shutil.rmtree(place)
                place.parent.mkdir(parents=True, exist_ok=True)
                provisoire = place.with_name(place.name + ".remise")
                provisoire.write_bytes(octets)
                os.chmod(provisoire, x["droits"])
                os.utime(provisoire, ns=(x["date_ns"], x["date_ns"]))
                os.replace(provisoire, place)
            remis.append(x["chemin"])
        shutil.rmtree(manifeste.parent)
    if cache.exists():                                        # sans manifeste, rien n'avait encore été retiré
        shutil.rmtree(cache)
    return remis


@contextlib.contextmanager
def hors_d_atteinte(fichiers: list[Path], racine: Path):
    """Retire des fichiers de leur place le temps d'une relance. Le manifeste est écrit avant tout retrait."""
    (racine / DOSSIER_CACHE).mkdir(parents=True, exist_ok=True)
    coffre = Path(tempfile.mkdtemp(dir=racine / DOSSIER_CACHE))
    manifeste = []
    for i, c in enumerate(fichiers):
        octets, etat = c.read_bytes(), c.stat()
        (coffre / f"{i}.gz").write_bytes(gzip.compress(octets, 1))
        manifeste.append({"chemin": str(c.relative_to(racine)), "garde": f"{i}.gz", "sha256": hashlib.sha256(octets).hexdigest(),
                          "droits": etat.st_mode & 0o7777, "date_ns": etat.st_mtime_ns})
    provisoire = coffre / "manifeste.provisoire"
    provisoire.write_text(json.dumps(manifeste, ensure_ascii=False), encoding="utf-8")
    os.replace(provisoire, coffre / "manifeste.json")
    try:
        for c in fichiers:
            c.unlink()
        yield
    finally:
        remettre(racine)


def _lancer(commande: str, racine: Path, delai: int) -> tuple[int, str]:
    """Lance une commande dans son propre groupe de processus (tout est arrêté au bout du délai), sans accès à git."""
    env = {**os.environ, "GIT_DIR": str(racine / DOSSIER_CACHE / "pas_de_depot")}
    p = subprocess.Popen(commande, shell=True, cwd=racine, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                         errors="replace", start_new_session=True)
    try:
        _, erreur = p.communicate(timeout=delai)
        return p.returncode, (erreur or "")[-2000:]
    except subprocess.TimeoutExpired:
        return -1, f"délai dépassé ({delai} s)"
    finally:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(p.pid, signal.SIGKILL)                  # rien ne doit survivre à la commande et lire les fichiers remis
        p.wait()


# ------------------------------------------------------------------ le juge

def _relances(fiche: Path) -> list[dict]:
    lu = json.loads(fiche.read_text(encoding="utf-8"))
    relances = lu.get("relances") if isinstance(lu, dict) else None
    if not isinstance(relances, list) or not relances or not all(isinstance(x, dict) for x in relances):
        raise ValueError("« relances » doit être une liste de {commande, enregistre}")
    return relances


def reproduire(etape: int, delai: int = 7200, racine: Path = RACINE) -> dict:
    """Relance les commandes de l'étape et compare. Déterministe si les commandes le sont ; une pièce absente ou mal
    formée donne « identique : faux » avec sa raison, jamais une erreur."""
    base = {"juge": "outils/reproduire.py", "etape": etape, "identique": False}
    try:
        remettre(racine)
        return base | _reproduire(int(etape), delai, Path(racine).resolve())
    except Exception as e:
        return base | {"raison": f"entrée refusée : {type(e).__name__} : {e}"[:500]}


def _reproduire(etape: int, delai: int, racine: Path) -> dict:
    from outils import boucle, empreintes
    fiche = racine / "rapports" / f"etape{etape}" / "champion.json"
    if not fiche.exists():
        return {"raison": "champion.json absent"}
    try:
        relances = _relances(fiche)
    except ValueError as e:
        return {"raison": f"champion.json illisible : {e}"[:300]}
    champion = (boucle.lire_etat().get("champions") or {}).get(str(etape)) or {}
    if not champion.get("table"):
        return {"raison": "aucun champion couronné par la machine à boucles pour cette étape"}
    if champion["table"] not in [x.get("enregistre") for x in relances]:
        return {"raison": f"la liste d'ordres du champion ({champion['table']}) n'est pas parmi les fichiers relancés"}
    if not (racine / champion["table"]).exists() or _sha(racine / champion["table"]) != champion.get("sha256"):
        return {"raison": "la liste d'ordres du champion a changé depuis son couronnement"}
    sha_fiche = _sha(fiche)
    fichiers, tous_ecarts = [], []
    debut = _dt.datetime.now(_dt.timezone.utc)
    for x in relances:
        commande, nom = x.get("commande"), x.get("enregistre")
        valide = isinstance(commande, str) and "{sortie}" in commande and isinstance(nom, str) and (racine / nom).is_file() \
            and (racine / nom).resolve().is_relative_to(racine)
        if not valide:
            return {"raison": f"relance invalide ou fichier enregistré absent : {nom}"}
        r = _une_relance(commande, (racine / nom).resolve(), delai, racine)
        if "raison" in r:
            return r
        fichiers.append({"enregistre": nom, "sha256": _sha(racine / nom), "commande": commande, "n_ecarts": len(r["ecarts"]),
                         "copies_mises_hors_d_atteinte": r["copies"]})
        tous_ecarts += [f"{nom} : {e}" for e in r["ecarts"]]
    if _sha(racine / champion["table"]) != champion["sha256"]:
        return {"raison": "la liste d'ordres du champion a changé pendant la relance"}
    return {"identique": not tous_ecarts, "ecarts": tous_ecarts[:50], "n_ecarts": len(tous_ecarts), "fichiers": fichiers,
            "sha256_champion": champion["sha256"], "sha256_fiche": sha_fiche,
            "empreinte_juges": empreintes.empreinte_globale(racine),
            "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "duree_s": (_dt.datetime.now(_dt.timezone.utc) - debut).total_seconds()}


def _une_relance(commande: str, enregistre: Path, delai: int, racine: Path) -> dict:
    """Relance une commande, le fichier enregistré et ses copies hors d'atteinte ; compare après les avoir remis."""
    copies = copies_de(enregistre, racine)
    with tempfile.TemporaryDirectory(prefix="scalpia_repro_") as tmp:
        sortie = Path(tmp) / ("resultat" + enregistre.suffix)
        with hors_d_atteinte(copies, racine):
            code, erreur = _lancer(commande.replace("{sortie}", shlex.quote(str(sortie))), racine, delai)
        if code != 0 or sortie.is_symlink() or not sortie.is_file():
            return {"raison": f"la relance a échoué (code {code}), le fichier enregistré et ses copies étant hors d'atteinte : {commande}",
                    "erreur": erreur}
        try:
            if enregistre.suffix in (".parquet", ".csv"):
                ecarts = comparer_tables(enregistre, sortie)
            else:
                ecarts = comparer_valeurs(json.loads(enregistre.read_text(encoding="utf-8")), json.loads(sortie.read_text(encoding="utf-8")))
        except Exception as e:
            return {"raison": f"résultat non comparable à {enregistre.name} : {type(e).__name__} : {e}"[:400]}
    return {"ecarts": ecarts, "copies": [str(c.relative_to(racine)) for c in copies[1:]]}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--etape", type=int, default=None)
    p.add_argument("--delai", type=int, default=7200)
    p.add_argument("--remettre", action="store_true", help="remettre les fichiers d'une relance interrompue, sans rien relancer")
    a = p.parse_args()
    if a.remettre:
        print("fichiers remis :", remettre() or "aucun")
        return 0
    if a.etape is None:
        p.error("--etape est exigé")
    res = reproduire(a.etape, a.delai)
    dossier = RACINE / "rapports" / f"etape{a.etape}"
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "reproductibilite.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("IDENTIQUE" if res["identique"] else "DIFFÉRENT : " + str(res.get("raison") or res.get("ecarts")))
    return 0 if res["identique"] else 1


if __name__ == "__main__":
    sys.exit(main())
