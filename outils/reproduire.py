"""JUGE — reproductibilité (§5, porte, ligne 5) : relancer l'étape donne les mêmes chiffres.

Chaque étape décrit comment refaire son résultat dans rapports/etape<N>/champion.json :
    {"description": "...",
     "relances": [{"commande": "python3 -m labo.experiences.e3_t012 --sortie {sortie}",
                   "enregistre": "rapports/etape3/tables/t012.parquet"}, ...]}

Si la liste d'ordres du champion n'est plus à sa place, la relance est comparée à la copie gardée à son couronnement
(`copie_table` de etat.json), et le rapport le dit (`compare_a`). Si elle y est, mais a changé, la relance est refusée : la
commande pourrait la relire et en refaire la bonne.

La liste d'ordres du champion couronné par la machine à boucles (rapports/boucles/etat.json) doit figurer parmi les
fichiers relancés. `reproduire.py` relance chaque commande vers un fichier temporaire, puis compare avec le fichier
enregistré : pour une liste d'ordres (.parquet, .csv), mêmes colonnes, mêmes lignes, valeurs numériques égales à 1e-9
près ; pour un fichier JSON, TOUTES les valeurs numériques à 1e-9 près. Il écrit rapports/etape<N>/reproductibilite.json.

HORS D'ATTEINTE. Une relance doit REFAIRE le résultat, pas le relire. Pendant chaque commande :
  - le fichier enregistré et toutes ses copies dans le projet (tous les dossiers sont fouillés, donnees/ et __pycache__
    compris : mêmes octets sous n'importe quel nom, donc l'archive des tables couronnées ; ou, pour une liste d'ordres,
    même contenu dans un autre .parquet ou .csv) sont retirés de leur place, ainsi que l'historique (.git) ;
  - les listes des autres champions gardées par la machine à boucles (rapports/boucles/champions/) aussi ;
  - ils sont gardés dans un coffre À CÔTÉ du projet, dossier au nom tiré au hasard qui n'est jamais donné à la commande. Si
    quelque chose l'ouvre quand même (même par `remettre`), cela se voit et la relance est refusée ;
  - à la fin de la commande, tous ses processus sont arrêtés, même détachés, et sa sortie est mise de côté, AVANT la
    remise des fichiers : attendre leur retour pour les copier ne sert à rien.
Tout est remis à la fin, même si la commande échoue ; si la machine s'arrête en route, le prochain appel remet les
fichiers et .git (ou : python outils/reproduire.py --remettre). Rien d'autre ne doit travailler dans le dossier du
projet pendant une relance, git compris.
RIEN D'AUTRE QUE LE PROJET. Le système lui-même (Landlock, Linux) refuse à la commande et à tout ce qu'elle lance de lire hors :
du projet, des dossiers de données que donnees/ désigne par un lien (LIENS_DE_DONNEES), de Python et de ses paquets, des dossiers
du système (SYSTEME), et de son propre dossier de travail (TMPDIR et HOME y sont mis). Elle ne peut ouvrir aucune prise réseau (TCP,
UDP, prise locale), ni mémoire partagée ou file de messages d'un autre programme (APPELS_REFUSES). Son environnement ne garde que les
variables de VARIABLES, de VARIABLE_MAX caractères au plus. Un résultat déjà prêt dans /tmp, dans un dossier personnel, en mémoire partagée, dans
une variable ou chez un autre programme ne peut donc pas être recopié. Si le système ne sait pas enfermer une commande, la relance est refusée.
Un calcul à plusieurs processus a besoin de /dev/shm : la commande en reçoit un neuf et vide, à elle seule. Si le système ne permet pas
d'en créer un (il faut être administrateur), le vrai n'est ouvert que s'il ne contient rien qui puisse porter un résultat ; sinon il reste
fermé, et la raison d'un échec le dit. Un gérant multiprocessing.Manager, qui passe par une prise locale, est refusé ; Pool, Process et
ProcessPoolExecutor marchent. Le rapport garde `lectures_permises` et `memoire_partagee`.
Ce que ce contrôle NE VOIT PAS : une commande qui porterait le résultat en elle, le lirait dans un fichier du projet qui le
contient sous une autre forme, ou dans un fichier rangé exprès parmi ceux du système ou des paquets de Python. Les relances
(`commande`, `copies_mises_hors_d_atteinte`) sont dans le rapport.

    python outils/reproduire.py --etape 3 [--delai 7200]
    --delai N      secondes accordées à chaque commande
    --remettre     seulement remettre les fichiers d'une relance interrompue
Code retour : 0 si tout est identique, 1 sinon (fiche ou relance mal formée comprise : raison écrite dans le rapport).
"""
from __future__ import annotations

import argparse
import contextlib
import ctypes
import datetime as _dt
import gzip
import hashlib
import json
import math
import os
import platform
import shlex
import shutil
import signal
import site
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
TOLERANCE = 1e-9
CHAMPIONS = Path("rapports") / "boucles" / "champions"     # copies des listes couronnées, gardées par la machine à boucles
PREFIXE_COFFRE = ".scalpia_coffre_"
JAMAIS_LU = 86400 * 10 ** 9                                # date de dernière lecture donnée aux fichiers du coffre : le 2 janvier 1970
IGNORER = ("quand", "duree_s", "duree", "date", "horodatage", "temps_calcul_s")


LIENS_DE_DONNEES = ("brut", "jeux", "meta", "s1", "secondaire")     # sous-dossiers de donnees/ qui peuvent être des liens vers le vrai rangement
SYSTEME = ("/usr", "/lib", "/lib32", "/lib64", "/bin", "/sbin", "/etc", "/proc", "/sys", "/dev/null", "/dev/zero", "/dev/full", "/dev/random", "/dev/urandom", "/dev/fd")
MEMOIRE_PARTAGEE = Path("/dev/shm")
SEMAPHORE = 32                                             # octets d'un sémaphore du système : un fichier plus gros en mémoire partagée peut porter un résultat
VUE_A_SOI, PRIVEE, RECURSIF = 0x20000, 1 << 18, 1 << 14    # CLONE_NEWNS, MS_PRIVATE, MS_REC
VARIABLES = ("PATH", "LANG", "LANGUAGE", "LC_ALL", "LC_CTYPE", "LC_NUMERIC", "TZ", "LD_LIBRARY_PATH", "VIRTUAL_ENV", "PYTHONPATH", "PYTHONHASHSEED", "PYTHONUTF8",
             "PYTHONIOENCODING", "PYTHONDONTWRITEBYTECODE", "PYTHONUNBUFFERED", "NUMBA_DISABLE_JIT", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS",
             "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS")
VARIABLE_MAX = 1000
# appels système refusés à la commande, par machine : (numéro de l'architecture, {appel : numéro})
APPELS_REFUSES = {
    "x86_64": (0xC000003E, {"socket": 41, "io_uring_setup": 425, "shmget": 29, "shmat": 30, "msgget": 68, "semget": 64, "mq_open": 240,
                            "add_key": 248, "request_key": 249, "keyctl": 250}),
    "aarch64": (0xC00000B7, {"socket": 198, "io_uring_setup": 425, "shmget": 194, "shmat": 196, "msgget": 186, "semget": 190, "mq_open": 180,
                             "add_key": 217, "request_key": 218, "keyctl": 219})}
CREER, REGLE, ENFERMER = 444, 445, 446                     # appels système de Landlock, les mêmes sur toutes les machines Linux
EXECUTER, LIRE_FICHIER, LIRE_DOSSIER, DEPLACER = 1 << 0, 1 << 2, 1 << 3, 1 << 13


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
        if Path(dossier) == racine:
            sous[:] = [x for x in sous if x != ".git"]        # retiré en entier pendant la relance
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


def _champions_gardes(racine: Path) -> list[Path]:
    """Tous les fichiers du dossier où la machine à boucles garde les listes couronnées (fichiers cachés compris)."""
    d = racine / CHAMPIONS
    return sorted(c for c in d.rglob("*") if c.is_file() and not c.is_symlink()) if d.is_dir() else []


def _nom_des_coffres(racine: Path) -> str:
    return PREFIXE_COFFRE + hashlib.sha256(str(racine).encode()).hexdigest()[:12] + "_"


def _places_des_coffres(racine: Path) -> list[Path]:
    """Dossiers où un coffre peut être : à côté du projet ; à défaut (autre disque, dossier interdit), dans le projet."""
    return [racine.parent, racine]


def coffres(racine: Path) -> list[Path]:
    """Coffres d'une relance en cours, ou interrompue."""
    return sorted(c for p in _places_des_coffres(Path(racine).resolve()) if p.is_dir() for c in p.glob(_nom_des_coffres(Path(racine).resolve()) + "*"))


def _ecarter(place: Path) -> None:
    """Vide une place avant d'y remettre un original : un fichier est effacé, un dossier est gardé sous un autre nom."""
    if place.is_dir() and not place.is_symlink():
        os.rename(place, place.with_name(f"{place.name}.trouve_pendant_la_relance_{time.time_ns()}"))
    elif place.is_symlink() or place.exists():
        place.unlink()


def _remettre_un(x: dict, octets: bytes, racine: Path) -> None:
    if hashlib.sha256(octets).hexdigest() != x["sha256"]:
        raise RuntimeError(f"copie de secours abîmée (pour {x['chemin']})")
    place = racine / x["chemin"]
    if place.is_symlink() or not place.is_file() or place.read_bytes() != octets:
        _ecarter(place)
        place.parent.mkdir(parents=True, exist_ok=True)
        provisoire = place.with_name(place.name + ".remise")
        provisoire.write_bytes(octets)
        os.replace(provisoire, place)
    os.chmod(place, x["droits"])
    os.utime(place, ns=(x["date_ns"], x["date_ns"]))


def remettre(racine: Path = RACINE, en_memoire: dict | None = None) -> list[str]:
    """Remet à leur place les fichiers d'une relance interrompue (machine arrêtée). Rend leurs chemins. `en_memoire` : les
    mêmes octets compressés, gardés par le juge pendant sa propre relance, si le coffre a été abîmé."""
    racine = Path(racine).resolve()
    remis = []
    for coffre in coffres(racine):
        manifeste = coffre / "manifeste.json"
        if manifeste.exists():                                # sans manifeste, rien n'avait encore été retiré
            for x in reversed(json.loads(manifeste.read_text(encoding="utf-8"))):      # .git d'abord
                if x["garde"] == "git":
                    if (coffre / "git").exists():
                        _ecarter(racine / x["chemin"])
                        os.rename(coffre / "git", racine / x["chemin"])
                else:
                    _remettre_un(x, gzip.decompress((en_memoire or {}).get(x["garde"]) or (coffre / x["garde"]).read_bytes()), racine)
                remis.append(x["chemin"])
        shutil.rmtree(coffre)
    return remis


def _creer_coffre(racine: Path) -> Path:
    for p in _places_des_coffres(racine):
        with contextlib.suppress(OSError):
            if os.stat(p).st_dev != os.stat(racine).st_dev:   # .git est renommé : même disque, instantané, jamais à moitié fait
                continue
            return Path(tempfile.mkdtemp(prefix=_nom_des_coffres(racine), dir=p))
    raise RuntimeError("aucun dossier où garder les fichiers retirés")


def _pieges_de_lecture(coffre: Path) -> list[Path]:
    """Fichiers du coffre dont on surveille la date de dernière lecture."""
    g = coffre / "git"
    return [*coffre.glob("*.gz"), coffre / "manifeste.json", *([g] if g.is_file() else [g / "HEAD"] if (g / "HEAD").exists() else [])]


def _lectures_visibles(dossier: Path) -> bool:
    """Ce disque note-t-il la date de dernière lecture ? (non s'il est monté avec « noatime »)"""
    essai = dossier / "essai"
    essai.write_bytes(b"x")
    os.utime(essai, ns=(JAMAIS_LU, essai.stat().st_mtime_ns))
    essai.read_bytes()
    vu = essai.stat().st_atime_ns != JAMAIS_LU
    essai.unlink()
    return vu


def _coffre_ouvert(coffre: Path, surveilles: list[Path]) -> bool:
    try:
        return any(c.stat().st_atime_ns != JAMAIS_LU for c in surveilles)
    except OSError:
        return True


@contextlib.contextmanager
def hors_d_atteinte(fichiers: list[Path], racine: Path):
    """Retire des fichiers et .git de leur place le temps d'une relance. Le manifeste est écrit avant tout retrait. Rend une
    fonction qui dit si le coffre a été ouvert depuis."""
    racine = Path(racine).resolve()
    coffre = _creer_coffre(racine)
    manifeste, gardes = [], {}
    for i, c in enumerate(fichiers):
        octets, etat = c.read_bytes(), c.stat()
        gardes[f"{i}.gz"] = gzip.compress(octets, 1)
        (coffre / f"{i}.gz").write_bytes(gardes[f"{i}.gz"])
        manifeste.append({"chemin": str(c.relative_to(racine)), "garde": f"{i}.gz", "sha256": hashlib.sha256(octets).hexdigest(),
                          "droits": etat.st_mode & 0o7777, "date_ns": etat.st_mtime_ns})
    git = racine / ".git"
    if git.exists() or git.is_symlink():
        manifeste.append({"chemin": ".git", "garde": "git"})
    provisoire = coffre / "manifeste.provisoire"
    provisoire.write_text(json.dumps(manifeste, ensure_ascii=False), encoding="utf-8")
    os.replace(provisoire, coffre / "manifeste.json")
    try:
        if manifeste and manifeste[-1]["garde"] == "git":
            os.rename(git, coffre / "git")
        for c in fichiers:
            c.unlink()
        surveilles = _pieges_de_lecture(coffre)
        for c in surveilles:
            os.utime(c, ns=(JAMAIS_LU, c.stat().st_mtime_ns))
        yield lambda: _coffre_ouvert(coffre, surveilles)
    finally:
        try:
            remettre(racine, gardes)
        finally:                                              # coffre détruit pendant la relance : les octets sont encore en mémoire
            for x in manifeste:
                if x["garde"] in gardes and not (racine / x["chemin"]).is_file():
                    _remettre_un(x, gzip.decompress(gardes[x["garde"]]), racine)


# ------------------------------------------------------------------ enfermer la commande

def _dossiers_de_donnees(racine: Path) -> list[Path]:
    """Les vrais dossiers de données quand ceux du projet sont des liens."""
    return sorted({(racine / "donnees" / x).resolve() for x in LIENS_DE_DONNEES if (racine / "donnees" / x).is_symlink() and (racine / "donnees" / x).is_dir()})


def _lectures_permises(racine: Path, travail: Path) -> list[Path]:
    """Tout ce qu'une relance a le droit de lire. RACINE est le projet de ce juge (le même que `racine`, sauf dans un piège)."""
    python = [sys.prefix, sys.base_prefix, *site.getsitepackages(), site.getusersitepackages()]
    places = [racine, RACINE, travail, *_dossiers_de_donnees(racine), *map(Path, python), *map(Path, SYSTEME)]
    return sorted({p.resolve() for p in places if p.exists() and p.resolve() != Path("/")})


class _Regles(ctypes.Structure):
    _fields_ = [("fichiers", ctypes.c_uint64), ("reseau", ctypes.c_uint64)]


class _Place(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("droits", ctypes.c_uint64), ("fd", ctypes.c_int32)]


class _Filtre(ctypes.Structure):
    _fields_ = [("n", ctypes.c_ushort), ("regles", ctypes.c_char_p)]


LIRE_FICHIERS = EXECUTER | LIRE_FICHIER | LIRE_DOSSIER


def _vue_a_soi(c) -> None:
    """Appliquée par la commande à elle-même : une vue des disques à elle, où /dev/shm est neuf et vide. Rien ne change pour les autres."""
    if c.unshare(VUE_A_SOI) != 0 or c.mount(b"none", b"/", None, ctypes.c_ulong(RECURSIF | PRIVEE), None) != 0 \
            or c.mount(b"tmpfs", str(MEMOIRE_PARTAGEE).encode(), b"tmpfs", ctypes.c_ulong(0), b"mode=1777") != 0:
        raise RuntimeError("mémoire partagée à soi impossible")


def _memoire_partagee() -> tuple[str, str]:
    """(« à elle », « ouverte » ou « fermée », ce qui l'a fait fermer) : ce que la commande aura pour /dev/shm."""
    if not MEMOIRE_PARTAGEE.is_dir():
        return "fermée", "ce système n'en a pas"
    with contextlib.suppress(OSError, AttributeError, subprocess.SubprocessError):
        c = ctypes.CDLL(None, use_errno=True)
        if subprocess.run([sys.executable, "-I", "-S", "-c", ""], preexec_fn=lambda: _vue_a_soi(c), stderr=subprocess.DEVNULL, timeout=60).returncode == 0:
            return "à elle", ""
    for x in MEMOIRE_PARTAGEE.iterdir():
        with contextlib.suppress(FileNotFoundError):          # effacé entre-temps par son programme
            if (x.is_dir() and not x.is_symlink() and any(x.iterdir())) or (not x.is_dir() and (x.is_symlink() or x.stat().st_size > SEMAPHORE)):
                return "fermée", f"{x} y attend et pourrait porter un résultat ; le retirer, ou relancer en administrateur"
    return "ouverte", ""


def _filtre_des_appels() -> _Filtre:
    """Le filtre du système (seccomp) qui refuse APPELS_REFUSES : la commande reçoit « opération interdite »."""
    if platform.machine() not in APPELS_REFUSES or sys.maxsize < 2 ** 32:
        raise RuntimeError(f"machine {platform.machine()} inconnue : ce juge ne sait pas y fermer le réseau, relance refusée")
    arch, appels = APPELS_REFUSES[platform.machine()]

    def regle(code: int, si: int, sinon: int, k: int) -> bytes:
        return struct.pack("HBBI", code, si, sinon, k)

    lire, egal, plus_grand, rendre, n = 0x20, 0x15, 0x35, 0x06, len(appels)
    regles = [regle(lire, 0, 0, 4), regle(egal, 0, n + 2, arch), regle(lire, 0, 0, 0), regle(plus_grand, n, 0, 0x40000000),       # autre jeu d'appels : refusé
              *(regle(egal, n - i - 1, int(i == n - 1), k) for i, k in enumerate(appels.values())),                                     # refusé, ou au suivant
              regle(rendre, 0, 0, 0x00050001), regle(rendre, 0, 0, 0x7FFF0000)]
    return _Filtre(len(regles), b"".join(regles))


def _ajouter_place(c, fd: int, place: Path, droits: int) -> None:
    la = os.open(place, os.O_PATH | os.O_CLOEXEC)
    try:
        if c.syscall(REGLE, fd, 1, ctypes.byref(_Place(droits, la)), 0) != 0:
            raise RuntimeError(f"enfermement refusé par le système pour {place}")
    finally:
        os.close(la)


@contextlib.contextmanager
def _enclos(places: list[Path], partagee: str = "fermée"):
    """Prépare l'enfermement ; rend la fonction que la commande applique à elle-même avant de démarrer. Écrire reste permis partout.
    `partagee` : ce qu'elle a pour mémoire partagée (`_memoire_partagee`)."""
    refus = RuntimeError("ce système ne sait pas empêcher une commande de lire hors du projet (Landlock absent) : relance refusée")
    try:
        c = ctypes.CDLL(None, use_errno=True)
        version = c.syscall(CREER, None, ctypes.c_size_t(0), 1)
    except (OSError, AttributeError):
        raise refus from None
    if version < 2:                                           # avant la version 2, déplacer un fichier d'un dossier à l'autre serait interdit partout
        raise refus
    filtre = _filtre_des_appels()
    regles = _Regles(LIRE_FICHIERS | DEPLACER, 3 if version >= 4 else 0)
    fd = c.syscall(CREER, ctypes.byref(regles), ctypes.c_size_t(16 if version >= 4 else 8), 0)
    if fd < 0:
        raise refus
    try:
        for place in places:
            _ajouter_place(c, fd, place, LIRE_FICHIERS if place.is_dir() else EXECUTER | LIRE_FICHIER)
        _ajouter_place(c, fd, Path("/"), DEPLACER)
        if partagee == "ouverte":
            _ajouter_place(c, fd, MEMOIRE_PARTAGEE, LIRE_FICHIERS)

        def s_enfermer() -> None:
            if partagee == "à elle":
                _vue_a_soi(c)
                _ajouter_place(c, fd, MEMOIRE_PARTAGEE, LIRE_FICHIERS)
            # 38 : PR_SET_NO_NEW_PRIVS ; 22, 2 : PR_SET_SECCOMP, filtre
            if c.prctl(38, 1, 0, 0, 0) != 0 or c.syscall(ENFERMER, fd, 0) != 0 or c.prctl(22, 2, ctypes.byref(filtre), 0, 0) != 0:
                raise RuntimeError("la commande n'a pas pu être enfermée")

        yield s_enfermer
    finally:
        os.close(fd)


def _environnement(racine: Path, travail: Path) -> dict[str, str]:
    """Ce qu'une relance reçoit comme variables : celles de VARIABLES, courtes, et ses dossiers à elle."""
    gardees = {k: os.environ[k] for k in VARIABLES if len(os.environ.get(k, "x" * (VARIABLE_MAX + 1))) <= VARIABLE_MAX}
    return {**gardees, "GIT_DIR": str(racine / "pas_de_depot"), "TMPDIR": str(travail), "HOME": str(travail), "PYTHONUSERBASE": site.getuserbase()}


def _descendants(pid: int) -> set[int]:
    """Tous les processus nés de `pid`, d'après /proc."""
    parents: dict[int, list[int]] = {}
    for d in Path("/proc").glob("[0-9]*"):
        with contextlib.suppress(OSError, ValueError, IndexError):
            parents.setdefault(int((d / "stat").read_text(errors="replace").rpartition(")")[2].split()[1]), []).append(int(d.name))
    vus: set[int] = set()
    a_voir = [pid]
    while a_voir:
        enfants = [x for x in parents.get(a_voir.pop(), []) if x not in vus]
        vus.update(enfants)
        a_voir += enfants
    return vus


@contextlib.contextmanager
def _adopter_les_orphelins():
    """Un processus détaché par la commande (setsid, nohup) devient l'enfant du juge, qui peut donc l'arrêter (Linux)."""
    try:
        prctl = ctypes.CDLL(None, use_errno=True).prctl
    except (OSError, AttributeError):
        raise RuntimeError("arrêt des processus détachés impossible sur ce système") from None
    if prctl(36, 1, 0, 0, 0) != 0:                            # PR_SET_CHILD_SUBREAPER
        raise RuntimeError("arrêt des processus détachés impossible sur ce système")
    try:
        yield
    finally:
        prctl(36, 0, 0, 0, 0)


def _arreter_tout(deja_la: set[int]) -> None:
    """Arrête tout ce que la commande a lancé, jusqu'au dernier."""
    fin = time.time() + 30
    while restants := _descendants(os.getpid()) - deja_la:
        for x in restants:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.kill(x, signal.SIGKILL)
        for x in restants:
            with contextlib.suppress(ChildProcessError):
                os.waitpid(x, os.WNOHANG)
        if time.time() > fin:
            raise RuntimeError(f"des processus de la commande ne s'arrêtent pas : {sorted(restants)[:5]}")
        time.sleep(0.005)


def _lancer(commande: str, racine: Path, delai: int, travail: Path, partagee: str) -> tuple[int, str]:
    """Lance une commande sans accès à git ni à rien hors du projet ; à la fin (ou au bout du délai), tous ses processus sont
    arrêtés, même détachés. `travail` : son dossier temporaire et personnel."""
    env = _environnement(racine, travail)
    deja_la = _descendants(os.getpid())
    with _adopter_les_orphelins(), tempfile.TemporaryFile() as erreurs, _enclos(_lectures_permises(racine, travail), partagee) as s_enfermer:
        p = subprocess.Popen(commande, shell=True, cwd=racine, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=erreurs,
                             start_new_session=True, preexec_fn=s_enfermer)
        try:
            code = p.wait(timeout=delai)
        except subprocess.TimeoutExpired:
            return -1, f"délai dépassé ({delai} s)"
        finally:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            _arreter_tout(deja_la)
        erreurs.seek(0, os.SEEK_END)
        erreurs.seek(max(0, erreurs.tell() - 2000))
        return code, erreurs.read().decode("utf-8", errors="replace")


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
    presente = os.path.lexists(racine / champion["table"])
    intacte = champion["table"] if presente else champion.get("copie_table")
    if not (intacte and (racine / intacte).is_file() and _sha(racine / intacte) == champion.get("sha256")):
        return {"raison": "la liste d'ordres du champion a changé depuis son couronnement" if presente else
                "la liste d'ordres du champion a disparu, et sa copie du couronnement a disparu ou changé"}
    sha_fiche = _sha(fiche)
    fichiers, tous_ecarts = [], []
    debut = _dt.datetime.now(_dt.timezone.utc)
    for x in relances:
        commande, nom = x.get("commande"), x.get("enregistre")
        reference = intacte if nom == champion["table"] else nom
        valide = isinstance(commande, str) and "{sortie}" in commande and isinstance(nom, str) and (racine / reference).is_file() \
            and (racine / reference).resolve().is_relative_to(racine)
        if not valide:
            return {"raison": f"relance invalide ou fichier enregistré absent : {nom}"}
        r = _une_relance(commande, (racine / reference).resolve(), delai, racine)
        if "raison" in r:
            return r
        fichiers.append({"enregistre": nom, "compare_a": reference, "sha256": _sha(racine / reference), "commande": commande, "n_ecarts": len(r["ecarts"]),
                         "copies_mises_hors_d_atteinte": r["copies"], "ouvertures_du_coffre_surveillees": r["surveille"], "lectures_permises": r["permises"],
                         "memoire_partagee": r["partagee"]})
        tous_ecarts += [f"{nom} : {e}" for e in r["ecarts"]]
    if _sha(racine / intacte) != champion["sha256"]:
        return {"raison": "la liste d'ordres du champion a changé pendant la relance"}
    return {"identique": not tous_ecarts, "ecarts": tous_ecarts[:50], "n_ecarts": len(tous_ecarts), "fichiers": fichiers,
            "sha256_champion": champion["sha256"], "sha256_fiche": sha_fiche,
            "empreinte_juges": empreintes.empreinte_globale(racine),
            "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "duree_s": (_dt.datetime.now(_dt.timezone.utc) - debut).total_seconds()}


def _une_relance(commande: str, enregistre: Path, delai: int, racine: Path) -> dict:
    """Relance une commande, le fichier enregistré et ses copies hors d'atteinte ; met sa sortie de côté avant de les
    remettre, puis compare."""
    copies = copies_de(enregistre, racine)
    copies += [c for c in _champions_gardes(racine) if c not in copies]
    dehors = [c for d in _dossiers_de_donnees(racine) for c in copies_de(enregistre, d) if c != enregistre]
    if dehors:
        return {"raison": f"une copie du fichier enregistré est dans les données, hors du projet : {dehors[0]}"}
    with tempfile.TemporaryDirectory(prefix="scalpia_repro_") as tmp, tempfile.TemporaryDirectory(prefix="scalpia_repro_") as cote:
        sortie, gardee = Path(tmp) / ("resultat" + enregistre.suffix), Path(cote) / ("resultat" + enregistre.suffix)
        surveille = _lectures_visibles(Path(cote))
        partagee, pourquoi = _memoire_partagee()
        with hors_d_atteinte(copies, racine) as coffre_ouvert:
            code, erreur = _lancer(commande.replace("{sortie}", shlex.quote(str(sortie))), racine, delai, Path(tmp), partagee)
            permises = [str(p) for p in _lectures_permises(racine, Path(tmp)) if p != Path(tmp).resolve()]
            ouvert = coffre_ouvert()
            if code == 0 and sortie.is_file() and not sortie.is_symlink():
                gardee.write_bytes(sortie.read_bytes())
        if ouvert:
            return {"raison": f"les fichiers mis hors d'atteinte ont été ouverts pendant la relance (par la commande, ou par un autre programme) : {commande}"}
        if not gardee.is_file():
            return {"raison": f"la relance a échoué (code {code}), le fichier enregistré et ses copies étant hors d'atteinte : {commande}"
                    + (f" ; la mémoire partagée lui est restée fermée ({pourquoi}) : un calcul à plusieurs processus échoue alors" if partagee == "fermée" else ""),
                    "erreur": erreur}
        try:
            if enregistre.suffix in (".parquet", ".csv"):
                ecarts = comparer_tables(enregistre, gardee)
            else:
                ecarts = comparer_valeurs(json.loads(enregistre.read_text(encoding="utf-8")), json.loads(gardee.read_text(encoding="utf-8")))
        except Exception as e:
            return {"raison": f"résultat non comparable à {enregistre.name} : {type(e).__name__} : {e}"[:400]}
    return {"ecarts": ecarts, "copies": [str(c.relative_to(racine)) for c in copies[1:]], "surveille": surveille, "permises": permises,
            "partagee": partagee}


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
