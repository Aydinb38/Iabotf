"""JUGE — empreintes SHA-256 des juges (§5 : « celui qui crée ne juge pas »).

À la fin de l'étape 1, l'empreinte de chaque juge est enregistrée dans docs/EMPREINTES.json.
Chaque porte la contrôle. Un juge ne change jamais pour faire passer un résultat ; s'il contient un vrai bug,
on le corrige, on le note (commande `regeler`, motif obligatoire, conservé dans l'historique) et on recalcule
tous les scores.

Ce qui est gardé :
* les juges (JUGES) et tout le code du projet qu'ils importent (`fermeture`, calculée en lisant le code source) ;
* l'absence d'intrus : un fichier de code inconnu dans outils/, dans labo/ hors des dossiers de recherche, ou à la
  racine, est un écart (un fichier outils/statistics.py prendrait la place du module standard du même nom) ;
* les données converties et les archives de ticks : docs/EMPREINTES_DONNEES.json (taille et SHA-256 de chaque fichier),
  écrit par `geler`, contrôlé à deux vitesses (`verifier_donnees`) ;
* les registres et les journaux eux-mêmes : `prolonge_git` dit si un fichier prolonge bien ses versions enregistrées
  dans git (rien d'effacé, aucun compteur qui baisse) ; un registre que git connaît ne se recrée jamais.

    python outils/empreintes.py geler --motif "fin de l'étape 1"
    python outils/empreintes.py verifier [--complet]   # 0 si rien n'a changé (données : tailles seules, ou tout relire)
    python outils/empreintes.py regeler --motif "bug corrigé dans ... : ..."
    python outils/empreintes.py regeler-donnees --motif "archive de tel mois ajoutée : ..."
    python outils/empreintes.py prolonge <registre ou journal> ...   # 0 si chacun prolonge ses versions de git
    python outils/empreintes.py globale                # empreinte unique de l'ensemble des juges
"""
from __future__ import annotations

import argparse
import ast
import datetime as _dt
import hashlib
import importlib.machinery
import json
import os
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
REGISTRE = RACINE / "docs" / "EMPREINTES.json"
NOM_DONNEES = "EMPREINTES_DONNEES.json"          # à côté du registre des juges
MOTIF_MIN = 20                                   # caractères d'un motif de regel

JUGES = [
    # le score et les méthodes statistiques
    "outils/score.py", "outils/stats.py", "outils/interdits.py", "outils/temps.py", "outils/essais.py",
    # la vérité des tests
    "outils/scelle.py", "outils/temoin.py", "outils/causalite.py", "outils/tests_pieges.py",
    # les boucles et les portes
    "outils/boucle.py", "outils/comparer.py", "outils/stabilite.py", "outils/reproduire.py", "outils/porte.py",
    "outils/empreintes.py",
    # la vérification finale
    "outils/verdict_final.py", "outils/verifier_livraison.py",
    # l'exécution simulée, les coûts, les horaires, l'accès aux données, le découpage
    "labo/moteur.py", "labo/moteur_ticks.py", "labo/etiquettes.py", "labo/couts.py", "labo/marche.py", "labo/horaires.py",
    "labo/calendrier.py", "labo/barres.py", "labo/donnees/acces.py", "labo/donnees/convertir.py",
    "labo/config/decoupage.json", "labo/config/couts.json", "labo/config/moteur.json", "labo/config/horaires_fusion.json",
    "labo/config/indices_fusion.json",
    # les lecteurs d'archives de ticks (alpari.py importe telecharger_secondaire.py)
    "labo/donnees/exness.py", "labo/donnees/alpari.py", "labo/donnees/telecharger_secondaire.py",
    # exécutés par tout « import labo... »
    "labo/__init__.py", "labo/donnees/__init__.py", "labo/mesures/__init__.py",
    # la vérification du moteur rapide contre le moteur exact au tick, et le rejeu au tick des champions
    "outils/verif_moteur.py", "outils/calibrer_moteur.py", "outils/rejouer_ticks.py",
    # les autres scripts dont la porte 1 lit le verdict
    "labo/mesures/niveau_prudent.py", "outils/qualite_donnees.py", "outils/verif_mt5.py",
]

# Code connu qui ne juge pas et qu'aucun juge n'importe : son contenu n'est pas gelé. outils/analyser_demo.py s'écrira après
# le gel (outils/verifier_livraison.py l'exige à l'étape 11) : le prévoir ici évite un regel.
HORS_JUGES = [
    "outils/analyser_demo.py",
    "outils/concordance.py", "outils/mt5/rapport_vers_csv.py",
    "outils/mt5/essai/exness_vers_ticks.py", "outils/mt5/essai/generer_ticks_essai.py",
    "labo/donnees/telecharger_exness.py", "labo/donnees/ranger_scelle.py",
]
# Dossiers de recherche : on y ajoute librement du code (sauf un fichier au nom d'un module importé par les juges).
DOSSIERS_RECHERCHE = ["labo/banc/", "labo/mesures/", "labo/experiences/"]
AUTRE_ROBOT = ("MQL5", "tools", "results")       # dossiers de la racine qui ne sont pas à ce projet : jamais regardés
DOSSIERS_DONNEES = ["donnees/s1", "donnees/brut", "donnees/scelle/s1", "donnees/scelle/brut"]
DOSSIERS_DONNEES_FACULTATIFS = ["donnees/secondaire/alpari"]       # ticks lus par labo/donnees/alpari.py
SUFFIXES_CODE = tuple(importlib.machinery.all_suffixes())          # .py, .pyc, .so... : tout ce que Python sait importer

# Sous-ensembles : un rapport long à refaire (calibrage du moteur, rejeu MQL5) reste valable tant que les fichiers
# dont il dépend n'ont pas changé, même si un autre juge a été corrigé. Un groupe contient la fermeture des imports de
# ses fichiers, sauf HORS_GROUPES : le gardien et les empreintes refusent ou comptent, ils ne changent aucun prix.
# labo/barres.py n'y est pas : seuls les pièges et le banc de recherche s'en servent.
HORS_GROUPES = ["outils/scelle.py", "outils/empreintes.py"]
_LECTEURS = ["labo/__init__.py", "labo/donnees/__init__.py", "labo/donnees/exness.py", "labo/donnees/alpari.py",
             "labo/donnees/telecharger_secondaire.py"]
GROUPES = {
    "moteur": ["labo/moteur.py", "labo/moteur_ticks.py", "labo/etiquettes.py", "labo/couts.py", "labo/marche.py",
               "labo/horaires.py", "labo/calendrier.py", "labo/donnees/acces.py", "labo/donnees/convertir.py",
               "labo/config/couts.json", "labo/config/moteur.json", "labo/config/horaires_fusion.json",
               "outils/temps.py", "outils/verif_moteur.py", "outils/calibrer_moteur.py", *_LECTEURS],
    "moteur_ticks": ["labo/moteur_ticks.py", "labo/donnees/convertir.py", "labo/config/moteur.json", "outils/temps.py", *_LECTEURS],
}


def sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def actuelles(racine: Path = RACINE) -> dict[str, str | None]:
    return {j: (sha256(racine / j) if (racine / j).exists() else None) for j in JUGES}


# ------------------------------------------------------------------ code importé par les juges, code inconnu
def _imports(chemin: Path) -> list[tuple[int, str, tuple[str, ...]]]:
    """Tous les imports d'un fichier, même tardifs : (niveau relatif, module, noms demandés)."""
    res = []
    for x in ast.walk(ast.parse(chemin.read_bytes(), filename=str(chemin))):
        if isinstance(x, ast.Import):
            res += [(0, a.name, ()) for a in x.names]
        elif isinstance(x, ast.ImportFrom):
            res.append((x.level, x.module or "", tuple(a.name for a in x.names)))
        elif isinstance(x, ast.Call) and x.args and isinstance(x.args[0], ast.Constant) and isinstance(x.args[0].value, str) \
                and (getattr(x.func, "attr", None) == "import_module" or getattr(x.func, "id", None) in ("import_module", "__import__")):
            res.append((0, x.args[0].value, ()))
    return res


def _fichiers_du_module(base: Path, module: str) -> list[Path]:
    """Fichiers exécutés par « import module » si le module est rangé sous `base` : les __init__.py puis le module."""
    res, d = [], base
    for m in (module.split(".") if module else []):
        d = d / m
        res += [f for f in (d / "__init__.py", d.with_name(m + ".py")) if f.is_file()]
    return res


def fermeture(fichiers, racine: Path = RACINE, arret=()) -> set[str]:
    """Fichiers .py du projet dont dépendent `fichiers`, eux compris : la fermeture des imports, lue dans le code source.
    `arret` : fichiers qu'on ne suit pas. Un module donné par un nom calculé (causalité : le générateur du candidat)
    ne peut pas être suivi."""
    racine = Path(racine)
    vus: set[str] = set()
    pile = [racine / f for f in fichiers if str(f).endswith(".py") and f not in arret and (racine / f).is_file()]
    while pile:
        f = pile.pop()
        rel = f.relative_to(racine).as_posix()
        if rel in vus or rel in arret:
            continue
        vus.add(rel)
        parent = f.parent
        while parent != racine:                                   # les __init__.py des dossiers qui le contiennent
            pile += [parent / "__init__.py"] if (parent / "__init__.py").is_file() else []
            parent = parent.parent
        for niveau, module, noms in _imports(f):
            # un script lancé directement cherche d'abord ses modules dans son propre dossier, puis à la racine
            bases = [f.parents[niveau - 1]] if niveau else [racine, f.parent]
            for base in bases:
                for nom in [module, *(f"{module}.{n}".strip(".") for n in noms)]:
                    pile += _fichiers_du_module(base, nom)
    return vus


def _modules_reserves(racine: Path) -> set[str]:
    """Noms des modules standard et des paquets importés par les juges : aucun fichier de recherche ne les porte."""
    noms = set(sys.stdlib_module_names)
    for j in JUGES:
        if j.endswith(".py") and (racine / j).is_file():
            try:
                noms |= {m.split(".")[0] for niveau, m, _ in _imports(racine / j) if not niveau}
            except SyntaxError:
                pass                                              # juge illisible : déjà un écart d'empreinte
    return noms - {"labo", "outils", ""}


def _code_sous(racine: Path, dossier: str) -> list[str]:
    """Fichiers importables sous un dossier (liens suivis, caches de Python exclus)."""
    res, vus = [], set()
    for d, sous, noms in os.walk(racine / dossier, followlinks=True):
        reel = os.path.realpath(d)
        if reel in vus:
            sous[:] = []
            continue
        vus.add(reel)
        sous[:] = sorted(x for x in sous if x != "__pycache__")
        res += [(Path(d) / n).relative_to(racine).as_posix() for n in noms if n.endswith(SUFFIXES_CODE)]
    return sorted(res)


def fichiers_inconnus(racine: Path = RACINE) -> list[str]:
    """Fichiers de code qui n'ont rien à faire là : ni juges, ni connus (HORS_JUGES), ni de la recherche."""
    racine = Path(racine)
    connus = set(JUGES) | set(HORS_JUGES)
    reserves = _modules_reserves(racine)
    res = []
    for f in _code_sous(racine, "outils") + _code_sous(racine, "labo"):
        if f in connus:
            continue
        dossier = next((d for d in DOSSIERS_RECHERCHE if f.startswith(d)), None)
        if dossier is None or {x.split(".")[0] for x in f[len(dossier):].split("/")} & reserves:
            res.append(f)
    if racine.is_dir():
        for x in sorted(racine.iterdir()):                        # la racine est en tête du chemin d'import de chaque juge
            if x.name.startswith(".") or x.name in AUTRE_ROBOT + ("outils", "labo"):
                continue
            if x.is_file() and x.name.endswith(SUFFIXES_CODE):
                res.append(x.name)
            elif x.is_dir() and any((x / ("__init__" + s)).is_file() for s in SUFFIXES_CODE):
                res.append(x.name + "/")
    return res


def empreinte_globale(racine: Path = RACINE) -> str:
    """Empreinte unique des juges. Un fichier de code inconnu y entre : un rapport fait en sa présence ne porte pas
    l'empreinte des juges gelés."""
    a = actuelles(racine)
    a |= {f"inconnu:{f}": (sha256(racine / f) if (racine / f).is_file() else "dossier") for f in fichiers_inconnus(racine)}
    return hashlib.sha256("\n".join(f"{k}:{a[k]}" for k in sorted(a)).encode()).hexdigest()


def empreinte_groupe(nom: str, racine: Path = RACINE) -> str:
    """Empreinte unique d'un sous-ensemble de juges (GROUPES)."""
    fichiers = GROUPES[nom]
    assert all(f in JUGES for f in fichiers), "un groupe ne contient que des juges"
    a = {f: (sha256(racine / f) if (racine / f).exists() else None) for f in fichiers}
    return hashlib.sha256("\n".join(f"{k}:{a[k]}" for k in sorted(a)).encode()).hexdigest()


def lire(registre: Path = REGISTRE) -> dict | None:
    if not registre.exists():
        return None
    return json.loads(registre.read_text(encoding="utf-8"))


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _commit(racine: Path) -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=racine, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


# ------------------------------------------------------------------ registres et journaux : comparaison à git
class ErreurGit(RuntimeError):
    """Le fichier est dans un dépôt git, mais git ne répond pas : on ne peut rien prouver."""


def _depots(fichier: Path) -> list[Path]:
    """Dossiers portant un « .git » au-dessus de `fichier`, du plus proche au plus lointain. Le chemin est pris tel qu'il est
    écrit, sans suivre les liens. Pour un fichier du projet, on ne regarde pas plus haut que RACINE."""
    parents = list(Path(os.path.abspath(fichier)).parents)
    if RACINE in parents:
        parents = parents[:parents.index(RACINE) + 1]
    return [d for d in parents if os.path.lexists(d / ".git")]


def _depot(fichier: Path) -> Path | None:
    """Racine du dépôt git qui contient `fichier` (le fichier et ses dossiers peuvent manquer), ou None hors d'un dépôt.

    Lève ErreurGit si le lien entre le fichier et son dépôt est brouillé : un second « .git » (même vide) posé entre les
    deux, un lien symbolique sur le chemin, ou une racine que git ne confirme pas. Sinon il suffirait de poser un de
    ceux-là pour que git réponde « jamais enregistré »."""
    depots = _depots(fichier)
    if not depots:
        return None
    chemin, depot = Path(os.path.abspath(fichier)), depots[-1]
    if len(depots) > 1:
        raise ErreurGit(f"un « .git » de trop dans {depots[0]} : il cache l'historique de {depot}")
    if RACINE in chemin.parents and depot != RACINE:
        raise ErreurGit(f"le « .git » de {depot} n'est pas celui du projet ({RACINE})")
    lien = next((p for p in (chemin, *chemin.parents) if depot in p.parents and p.is_symlink()), None)
    if lien is not None:
        raise ErreurGit(f"lien symbolique sur le chemin du registre : {lien}")
    code, sortie = _git(depot, "rev-parse", "--show-toplevel")
    if code != 0:
        raise ErreurGit("git refuse de lire ce dépôt")
    if os.path.realpath(os.fsdecode(sortie.rstrip(b"\n"))) != os.path.realpath(depot):
        raise ErreurGit(f"git ne reconnaît pas {depot} comme racine du dépôt")
    return depot


def _git(depot: Path, *args: str) -> tuple[int, bytes]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"GIT_LITERAL_PATHSPECS": "1", "GIT_NO_REPLACE_OBJECTS": "1"}
    try:
        r = subprocess.run(["git", *args], cwd=depot, capture_output=True, env=env)
    except OSError as e:
        raise ErreurGit(f"git introuvable : {e}") from None
    return r.returncode, r.stdout


def _a_un_commit(depot: Path) -> bool:
    """La branche courante a-t-elle un commit ? Lève ErreurGit si elle est vide alors que le dépôt en a (branche orpheline)."""
    if _git(depot, "rev-parse", "-q", "--verify", "HEAD")[0] == 0:
        return True
    code, sortie = _git(depot, "rev-list", "--all", "--reflog", "-n", "1")
    if code != 0 or sortie.strip():
        raise ErreurGit("la branche courante n'a aucun commit, alors que le dépôt en a")
    return False


def _contenu(depot: Path, commit: str, rel: str) -> bytes | None:
    """Le fichier `rel` dans ce commit ; None s'il n'y est vraiment pas. Un objet que git ne sait pas lire est une panne."""
    code, contenu = _git(depot, "show", f"{commit}:{rel}")
    if code == 0:
        return contenu
    code, sortie = _git(depot, "ls-tree", commit, "--", rel)
    if code != 0 or sortie.strip():
        raise ErreurGit(f"git ne sait pas lire la version du commit {commit[:8]} (dépôt abîmé ou incomplet)")
    return None


def versions_git(fichier: Path, partout: bool = False, brouille: bool = False) -> list[tuple[str, bytes]]:
    """Versions de `fichier` enregistrées sur la branche courante (ligne principale), de la plus récente à la plus
    ancienne : (commit, contenu). Vide hors d'un dépôt, ou si git ne l'a jamais connu. Lève ErreurGit si git échoue.
    `partout` : sur toutes les branches, et dans le journal local des branches (commits abandonnés compris).
    `brouille` : répondre avec le dépôt le plus haut même si le chemin est brouillé (voir `_depot`)."""
    depot = next(iter(_depots(fichier)[-1:]), None) if brouille else _depot(fichier)
    if depot is None or not _a_un_commit(depot):
        return []
    rel = Path(os.path.abspath(fichier)).relative_to(depot).as_posix()
    ou = ("--full-history", "--all", "--reflog") if partout else ("--first-parent",)
    code, sortie = _git(depot, "log", *ou, "--format=%H", "HEAD", "--", rel)
    if code != 0:
        raise ErreurGit("historique git illisible")
    versions = [(c, _contenu(depot, c, rel)) for c in sortie.decode().split()]
    return [(c, x) for c, x in versions if x is not None]          # None : le commit a effacé le fichier


def tete_git(fichier: Path) -> bytes | None:
    """Contenu de `fichier` dans le dernier commit de la branche courante ; None s'il n'y est pas (ou hors d'un dépôt)."""
    depot = _depot(fichier)
    if depot is None or not _a_un_commit(depot):
        return None
    return _contenu(depot, "HEAD", Path(os.path.abspath(fichier)).relative_to(depot).as_posix())


# Champs des registres .json qui ont le droit de changer
_LIBRES = ("dernier_gel", "commit", "globale", "n_fichiers", "octets", "refus")    # refus : 200 derniers, comptés par nb_refus
_REGELES = ("juges", "fichiers")                                                   # changent si l'historique dit pourquoi
_ETATS = ("VERROUILLE", "OUVERT", "UTILISE")


def _regels_mal_dits(avant: dict, apres: dict, champ: str) -> list[str]:
    """Empreintes changées entre deux versions d'un registre sans un regel complet : chaque entrée ajoutée à l'historique a
    une date et un motif, et ses valeurs avant/après mènent de l'ancienne empreinte à la nouvelle."""
    ajouts = (apres.get("historique") or [])[len(avant.get("historique") or []):]
    ecarts = [f"historique : regel ajouté sans date, sans motif d'au moins {MOTIF_MIN} caractères ou sans liste de changements" for h in ajouts
              if not (isinstance(h, dict) and isinstance(h.get("quand"), str) and h["quand"].strip() and isinstance(h.get("motif"), str)
                      and len(h["motif"].strip()) >= MOTIF_MIN and isinstance(h.get("changes"), dict) and h["changes"])]
    if ecarts:
        return ecarts[:1]
    a, b = avant[champ], apres[champ]
    for f in sorted(set(a) | set(b) | {f for h in ajouts for f in h["changes"]}):
        valeur = a.get(f)
        for h in ajouts:
            if f in h["changes"]:
                x = h["changes"][f]
                if not isinstance(x, dict) or "apres" not in x or x.get("avant") != valeur:
                    ecarts.append(f"{champ} : regel de {f} : valeurs avant/après fausses ou absentes")
                    break
                valeur = x["apres"]
        else:
            if valeur != b.get(f):
                ecarts.append(f"{champ} : {f} changé sans regel inscrit")
    return ecarts[:5]


def _reculs(avant, apres, ou: str = "") -> list[str]:
    """Ce qui a été effacé, baissé ou réécrit entre deux versions d'un registre (liste vide : c'est un prolongement).

    Un champ présent reste présent ; une liste ne fait que s'allonger par la fin ; un compteur (« nb_... »,
    « lectures ») ne baisse pas ; l'état du scellé n'avance que dans un sens ; toute autre valeur ne change plus.
    Une valeur vide (null) peut être remplie : c'est un tour de boucle qu'on ferme."""
    cle = ou.rsplit(".", 1)[-1].split("[")[0]
    if avant is None or avant == apres and type(avant) is type(apres):
        return []
    if type(avant) is not type(apres):
        return [f"{ou} : valeur remplacée"]
    if isinstance(avant, dict):
        ecarts = []
        for k, v in avant.items():
            nom = f"{ou}.{k}" if ou else str(k)
            if not ou and k in _LIBRES:
                continue
            if k not in apres:
                ecarts.append(f"{nom} : effacé")
            elif not ou and k in _REGELES and isinstance(v, dict) and isinstance(apres[k], dict):
                ecarts += _regels_mal_dits(avant, apres, k)
            else:
                ecarts += _reculs(v, apres[k], nom)
        return ecarts
    if isinstance(avant, list) and cle != "periode":
        if len(apres) < len(avant):
            return [f"{ou} : {len(avant)} entrées, il n'en reste que {len(apres)}"]
        return [e for i, (a, b) in enumerate(zip(avant, apres)) for e in _reculs(a, b, f"{ou}[{i}]")]
    if cle.startswith("nb_") or cle == "lectures":
        return [] if apres >= avant else [f"{ou} : le compteur baisse ({avant} → {apres})"]
    if cle == "etat" and avant in _ETATS and apres in _ETATS and _ETATS.index(apres) > _ETATS.index(avant):
        return []
    return [f"{ou} : réécrit"]


def _reculs_journal(avant: bytes, apres: bytes) -> list[str]:
    """Journal (une ligne JSON par événement) : les lignes d'avant sont le début du fichier actuel. Seule exception,
    un tour de boucle encore ouvert (« verdict » vide) peut avoir été fermé depuis : ses autres champs restent."""
    a, b = avant.splitlines(), apres.splitlines()
    if len(b) < len(a):
        return [f"{len(a)} lignes enregistrées, il n'en reste que {len(b)}"]
    for i, (x, y) in enumerate(zip(a, b), 1):
        if x == y:
            continue
        x, y = json.loads(x), json.loads(y)
        if not isinstance(x, dict) or x.get("verdict", "") is not None or not isinstance(y, dict) or _reculs(x, y):
            return [f"ligne {i} réécrite"]
    return []


def prolonge_git(fichier: Path, histoire: bool = True) -> dict:
    """Ce registre (.json) ou ce journal (.jsonl) prolonge-t-il ses versions enregistrées dans git ?

    Rend {"prolonge", "depot", "connu", "existe", "versions", "ecarts", "raison"}. `histoire` : comparer à toutes les
    versions de la branche courante (défaut : enregistrer dans git un fichier raccourci ne suffit donc pas à faire
    oublier le reste) ; sinon à la plus récente seulement.
    * fichier effacé alors que git le connaît, raccourci ou réécrit : prolonge = False ;
    * fichier que git n'a jamais connu : prolonge = True, connu = False (rien ne le contredit ; à l'appelant de dire
      s'il devait déjà être enregistré) ;
    * hors d'un dépôt git : prolonge = False et depot = False. Sans historique, rien ne peut être prouvé, et dans le
      doute le juge refuse : supprimer .git ne doit pas ouvrir la porte. Un bac à sable qui veut une réponse vraie
      fait « git init » et enregistre ses registres ;
    * git en panne, version que git ne sait pas lire, second « .git » ou lien symbolique sur le chemin : prolonge = False,
      connu = True (dans le doute, le fichier est tenu pour connu)."""
    fichier = Path(fichier)
    existe = fichier.is_file()
    rep = {"prolonge": False, "depot": bool(_depots(fichier)), "connu": False, "existe": existe, "versions": 0, "ecarts": []}
    if not rep["depot"]:
        return rep | {"raison": "hors d'un dépôt git : rien ne prouve que ce fichier est complet"}
    try:
        versions = versions_git(fichier)
    except ErreurGit as e:
        return rep | {"connu": True, "raison": str(e)}
    rep |= {"connu": bool(versions), "versions": len(versions)}
    if not versions:
        return rep | {"prolonge": True, "raison": "fichier jamais enregistré dans git"}
    if not existe:
        return rep | {"ecarts": ["fichier effacé"], "raison": f"fichier effacé alors que git le connaît (commit {versions[0][0][:8]})"}
    actuel = fichier.read_bytes()
    for commit, contenu in versions if histoire else versions[:1]:
        try:
            ecarts = _reculs_journal(contenu, actuel) if fichier.suffix == ".jsonl" else _reculs(json.loads(contenu), json.loads(actuel))
        except (ValueError, TypeError, AttributeError) as e:
            ecarts = [f"illisible : {e}"]
        if ecarts:
            return rep | {"ecarts": ecarts, "raison": f"ne prolonge pas la version du commit {commit[:8]} : " + " ; ".join(ecarts[:3])}
    return rep | {"prolonge": True, "raison": f"prolonge ses {len(versions)} version(s) enregistrée(s)"}


def _controler_registre(registre: Path, ancien: dict | None, regel: bool) -> None:
    """Refuse de créer un registre que git connaît, et de regeler un registre raccourci ou réécrit."""
    git = prolonge_git(registre)
    if ancien is None and git["connu"]:
        raise SystemExit(f"gel refusé : {registre.name} manque alors que git le connaît ({git['raison']}). "
                         f"Le remettre : git checkout HEAD -- {registre} (ou le reprendre dans l'historique).")
    if ancien is not None and not regel:
        raise SystemExit("gel refusé : les empreintes existent déjà (utiliser `regeler --motif ...` après un vrai bug corrigé)")
    if regel and ancien is None:
        raise SystemExit("regel refusé : aucun gel initial")
    if regel and git["depot"] and not git["prolonge"]:
        raise SystemExit(f"regel refusé : {registre.name} {git['raison']}")


# ------------------------------------------------------------------ données
def _fichiers_donnees(racine: Path) -> dict[str, int]:
    """Taille de chaque fichier des dossiers de données gelés (liens suivis)."""
    res = {}
    for dossier in DOSSIERS_DONNEES + DOSSIERS_DONNEES_FACULTATIFS:
        for d, _, noms in os.walk(Path(racine) / dossier, followlinks=True):
            for n in noms:
                f = Path(d) / n
                res[f.relative_to(racine).as_posix()] = f.stat().st_size
    return dict(sorted(res.items()))


def _photo_donnees(racine: Path) -> dict:
    """Taille et SHA-256 de chaque fichier de données. Un calcul sur des octets : aucun prix n'est décodé."""
    tailles = _fichiers_donnees(racine)
    vides = [d for d in DOSSIERS_DONNEES if not any(f.startswith(d + "/") for f in tailles)]
    if vides:
        raise SystemExit(f"gel des données refusé : dossiers absents ou vides : {vides}")
    return {f: {"octets": n, "sha256": sha256(Path(racine) / f)} for f, n in tailles.items()}


def _registre_donnees(motif: str, racine: Path, registre: Path, regel: bool) -> dict:
    """Contenu du registre des données (sans l'écrire)."""
    ancien = lire(registre)
    _controler_registre(registre, ancien, regel)
    if regel and (not motif or len(motif.strip()) < MOTIF_MIN):
        raise SystemExit(f"regel refusé : motif obligatoire (au moins {MOTIF_MIN} caractères : quels fichiers, pourquoi)")
    photo = _photo_donnees(racine)
    historique = (ancien or {}).get("historique", [])
    if ancien is not None:
        av = ancien["fichiers"]
        changes = {f: {"avant": av.get(f), "apres": photo.get(f)} for f in sorted(set(av) | set(photo)) if av.get(f) != photo.get(f)}
        if not changes:
            raise SystemExit("regel inutile : aucun fichier de données n'a changé")
        historique.append({"quand": _maintenant(), "motif": motif.strip(), "changes": changes, "commit_avant": _commit(racine)})
    globale = hashlib.sha256("\n".join(f"{f}:{v['sha256']}" for f, v in photo.items()).encode()).hexdigest()
    return {"gele_le": (ancien or {}).get("gele_le", _maintenant()), "dernier_gel": _maintenant(),
            "motif_initial": (ancien or {}).get("motif_initial", motif.strip()), "commit": _commit(racine), "globale": globale,
            "n_fichiers": len(photo), "octets": sum(v["octets"] for v in photo.values()), "fichiers": photo, "historique": historique}


def _ecrire(registre: Path, reg: dict) -> None:
    registre.parent.mkdir(parents=True, exist_ok=True)
    registre.write_text(json.dumps(reg, indent=1, ensure_ascii=False), encoding="utf-8")


def geler_donnees(motif: str, racine: Path = RACINE, registre: Path | None = None, regel: bool = False) -> dict:
    """Écrit docs/EMPREINTES_DONNEES.json : taille et SHA-256 de chaque fichier de données. `regel` : après un ajout ou
    une correction de données, avec un motif gardé dans l'historique."""
    registre = Path(registre or Path(racine) / "docs" / NOM_DONNEES)
    reg = _registre_donnees(motif, racine, registre, regel)
    _ecrire(registre, reg)
    return reg


def verifier_donnees(racine: Path = RACINE, registre: Path | None = None, complet: bool = False) -> dict:
    """Les données sont-elles celles du gel ? `complet` = False : présence et tailles (moins d'une seconde) ;
    True : tous les SHA-256 sont recalculés (toutes les archives sont relues). Un remplacement à taille égale ne se voit
    qu'avec `complet`. Rend {"intacts", "gelees", "complet", "absents", "changes", "nouveaux", "n_fichiers"}."""
    registre = Path(registre or Path(racine) / "docs" / NOM_DONNEES)
    reg = lire(registre)
    geles = (reg or {}).get("fichiers") or {}
    if not geles:
        return {"intacts": False, "gelees": False, "complet": bool(complet), "absents": [], "changes": [], "nouveaux": [], "n_fichiers": 0}
    ici = _fichiers_donnees(racine)
    absents = [f for f in geles if f not in ici]
    nouveaux = [f for f in ici if f not in geles]
    changes = [f for f, n in ici.items() if f in geles and (n != geles[f]["octets"] or (complet and sha256(Path(racine) / f) != geles[f]["sha256"]))]
    return {"intacts": not (absents or changes or nouveaux), "gelees": True, "complet": bool(complet), "absents": absents,
            "changes": changes, "nouveaux": nouveaux, "n_fichiers": len(geles)}


# ------------------------------------------------------------------ gel des juges
def geler(motif: str, racine: Path = RACINE, registre: Path = REGISTRE, regel: bool = False) -> dict:
    """Gèle les juges ; le premier gel gèle aussi les données (si le dossier donnees/ existe)."""
    a = actuelles(racine)
    manquants = [k for k, v in a.items() if v is None]
    if manquants:
        raise SystemExit(f"gel refusé : juges absents : {manquants}")
    inconnus = fichiers_inconnus(racine)
    if inconnus:
        raise SystemExit(f"gel refusé : fichiers de code inconnus : {inconnus} (les retirer, les ranger dans un dossier de "
                         f"recherche, ou les ajouter à JUGES ou HORS_JUGES dans outils/empreintes.py)")
    try:
        oublies = sorted(fermeture(JUGES, racine) - set(JUGES))
    except SyntaxError as e:
        raise SystemExit(f"gel refusé : juge illisible : {e}") from None
    if oublies:
        raise SystemExit(f"gel refusé : fichiers importés par un juge sans être des juges : {oublies}")
    ancien = lire(registre)
    _controler_registre(registre, ancien, regel)
    if regel and (not motif or len(motif.strip()) < MOTIF_MIN):
        raise SystemExit(f"regel refusé : motif obligatoire (au moins {MOTIF_MIN} caractères : quel bug, dans quel juge)")
    historique = (ancien or {}).get("historique", [])
    if ancien is not None:
        av = ancien["juges"]
        changes = {k: {"avant": av.get(k), "apres": a.get(k)} for k in sorted(set(av) | set(a)) if av.get(k) != a.get(k)}
        if not changes:
            raise SystemExit("regel inutile : aucun juge n'a changé")
        historique.append({"quand": _maintenant(), "motif": motif.strip(), "changes": changes, "commit_avant": _commit(racine)})
    donnees = None
    if not regel and (Path(racine) / "donnees").is_dir():
        donnees = _registre_donnees(motif, racine, registre.parent / NOM_DONNEES, regel=False)
    reg = {"gele_le": (ancien or {}).get("gele_le", _maintenant()), "dernier_gel": _maintenant(),
           "motif_initial": (ancien or {}).get("motif_initial", motif.strip()), "commit": _commit(racine),
           "globale": empreinte_globale(racine), "juges": a, "historique": historique}
    if donnees is not None:
        _ecrire(registre.parent / NOM_DONNEES, donnees)
    _ecrire(registre, reg)
    return reg


def verifier(racine: Path = RACINE, registre: Path = REGISTRE) -> dict:
    """Renvoie {"intacts": bool, "ecarts": [...], "inconnus": [...], "geles": bool, "regels": n}. Un fichier de code
    inconnu est un écart. Les données ont leur propre contrôle (`verifier_donnees`)."""
    reg = lire(registre)
    if reg is None:
        return {"intacts": False, "geles": False, "ecarts": ["empreintes jamais enregistrées"], "inconnus": [], "regels": 0}
    a = actuelles(racine)
    inconnus = fichiers_inconnus(racine)
    ecarts = [k for k in JUGES if a.get(k) is None or reg["juges"].get(k) != a[k]]
    ecarts += [k for k in reg["juges"] if k not in a]
    ecarts += [f"{k} (fichier inconnu)" for k in inconnus]
    return {"intacts": not ecarts, "geles": True, "ecarts": ecarts, "inconnus": inconnus, "regels": len(reg.get("historique", [])),
            "globale": reg.get("globale"), "gele_le": reg.get("gele_le")}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("geler")
    g.add_argument("--motif", required=True)
    r = sp.add_parser("regeler")
    r.add_argument("--motif", required=True)
    d = sp.add_parser("regeler-donnees")
    d.add_argument("--motif", required=True)
    v = sp.add_parser("verifier")
    v.add_argument("--complet", action="store_true", help="données : recalculer tous les SHA-256 (sinon : tailles seules)")
    f = sp.add_parser("prolonge")
    f.add_argument("fichiers", nargs="+")
    sp.add_parser("globale")
    a = p.parse_args()
    if a.cmd == "geler":
        reg = geler(a.motif)
        d = lire(REGISTRE.parent / NOM_DONNEES) or {}
        print(f"{len(reg['juges'])} juges gelés. Empreinte globale : {reg['globale']}")
        print(f"{d.get('n_fichiers', 0)} fichiers de données gelés ({d.get('octets', 0) / 1e9:.1f} Go).")
        return 0
    if a.cmd == "regeler-donnees":
        reg = geler_donnees(a.motif, regel=True)
        print(f"Données regelées : {len(reg['historique'][-1]['changes'])} fichier(s) changé(s), {reg['n_fichiers']} en tout.")
        return 0
    if a.cmd == "prolonge":
        reps = {f: prolonge_git(Path(f)) for f in a.fichiers}
        for f, x in reps.items():
            print(("[OUI] " if x["prolonge"] else "[NON] ") + f"{f} : {x['raison']}")
        return 0 if all(x["prolonge"] for x in reps.values()) else 1
    if a.cmd == "regeler":
        reg = geler(a.motif, regel=True)
        print(f"Juges regelés ({len(reg['historique'])} regel(s) au total). Recalculer tous les scores. Globale : {reg['globale']}")
        return 0
    if a.cmd == "globale":
        print(empreinte_globale())
        return 0
    v, d = verifier(), verifier_donnees(complet=a.complet)
    print(f"JUGES INTACTS ({len(JUGES)} fichiers, {v['regels']} regel(s) noté(s))." if v["intacts"] else "JUGES MODIFIÉS : " + ", ".join(v["ecarts"]))
    if d["intacts"]:
        print(f"DONNÉES INTACTES ({d['n_fichiers']} fichiers, {'empreintes complètes' if d['complet'] else 'tailles seules'}).")
    elif not d["gelees"]:
        print("DONNÉES JAMAIS GELÉES")
    else:
        print("DONNÉES MODIFIÉES : " + " ; ".join(f"{len(d[k])} {k} {d[k][:5]}" for k in ("absents", "changes", "nouveaux") if d[k]))
    return 0 if v["intacts"] and d["intacts"] else 1


if __name__ == "__main__":
    sys.exit(main())
