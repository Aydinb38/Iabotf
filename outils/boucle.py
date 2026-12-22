"""JUGE — la machine à boucles (§5) : elle compte les tours, le temps, les progrès et les échecs à ma place.

Un tour de boucle = une idée, un seul changement, un pari écrit AVANT le test, un verdict clair APRÈS :
    AMÉLIORÉ · RIEN DE MIEUX · BLOQUÉ · PANNE        (une panne ou un test incomplet n'est jamais une réussite)
    POINT DE DÉPART                                  (premier champion d'une étape : un tour et un essai, jamais un progrès)

Règles appliquées par le script (pas par moi) :

Idées
  * deux échecs, ou trois pannes, de la même approche dans l'étape -> elle est INTERDITE, sauf si l'on écrit en au moins
    20 caractères (trois mots différents au moins) ce qui a changé d'important (--changement), avec une phrase nouvelle ;
  * plus de progrès (les 3 derniers tours de l'étape sont de la même famille, sans amélioration)
    -> une AUTRE FAMILLE d'idées est imposée ;
  * un nom déguisé ne trompe pas ces deux règles : les noms sont comparés sans casse, accents, chiffres, ponctuation,
    pluriels, petits mots, ordre des mots ni faute de frappe (`cle_nom`). Les symboles d'indice (US30, US500...) et les
    unités de temps (M1, M15, H1...) sont gardés : ils changent l'idée. Un même indice sous deux noms (DE30, GER40) reste
    le même. Famille quasi identique à une autre de l'étape : refusée, reprendre le nom exact ; si ce sont vraiment deux
    mots différents à une lettre près, l'écrire (--changement). Approche quasi identique : refusée sans --changement, et dans
    tous les cas ses échecs s'ajoutent à ceux de l'autre. Un synonyme passe : seul un humain peut le voir ;
  * une liste d'ordres déjà jugée dans un autre tour (même empreinte) n'est pas un nouvel essai : refusée, sauf si le juge
    l'avait donnée gagnante et qu'elle n'a jamais été couronnée (tour fermé par erreur, ou en panne) ;
  * un tour ne s'ouvre pas quand un autre est encore ouvert à une autre étape.

Verdicts
  * « AMÉLIORÉ » n'est jamais cru sur parole : le script relance LUI-MÊME le juge outils/comparer.py sur la liste
    d'ordres du candidat (--candidat) et sur celle du champion en place, dont il garde l'empreinte ; les scores
    inscrits au journal sont les scores OFFICIELS rendus par ce juge (une victoire au départage ne les change pas) ;
  * étape 2, --premier : la première liste d'ordres acceptée par le juge du score devient un POINT DE DÉPART ;
  * étapes 3 à 8 : on part du champion de l'étape précédente. --premier avec sa liste (ou sans --candidat) la reprend
    comme POINT DE DÉPART ; toute autre liste doit la battre par le juge de la comparaison ;
  * le candidat est jugé sur les journées du champion, ni plus ni moins. Zone scellée : refusée. Zone de contrôle :
    un regard déclaré est exigé (--regard-controle MOTIF) ;
  * si la comparaison liste des reculs (moins de trades, win rate plus bas, perte maximale plus grande...),
    « AMÉLIORÉ » exige une phrase qui les accepte (--reculs-acceptes) : « garde si le score monte au-delà du bruit
    et que rien d'autre ne recule » (§5), sauf décision écrite, car « le gain du jour tranche » (§2) ;
  * une comparaison que le juge ne peut pas trancher n'est jamais une victoire ;
  * chaque décision du juge reste au journal (`jugements`, `decision_du_juge`), même si la fermeture est refusée. Un tour
    fermé autrement que « AMÉLIORÉ » alors que le juge a donné une liste gagnante contre le champion porte
    `progres_refuse_par_le_chercheur: true`, même si cette liste n'a été vue que par outils/comparer.py, hors de la boucle.
    La marque est levée quand la liste est couronnée ensuite dans la même étape. Une liste présentée avec une PANNE n'est
    pas jugée (`candidat_non_juge`) : elle peut l'être plus tard.

Essais (outils/essais.py)
  * tous comptés, ratés compris : un tour fermé compte au moins un essai, PANNE comprise ; un candidat refusé avant la
    comparaison est inscrit avant le refus. `essais` = nombre d'essais inscrits pendant ce tour ;
  * aux étapes 2 à 8, fermer un échec sans liste d'ordres demande une raison d'au moins 20 caractères (--sans-candidat).

Traces
  * chaque tour vit sur sa branche git (exp/eN-tNNN) : gardé -> fusionné ; sinon -> annulé entièrement
    (seuls les rapports et le journal reviennent sur la branche principale) ;
  * avec --sans-branche, un échec ou une panne ne se ferme pas tant que des fichiers suivis par git ont changé pendant
    le tour (hors rapports/ et docs/IDEES.md). Changement déjà enregistré par un commit : même refus (hors docs/), sauf
    s'il appartient à un autre travail et que c'est écrit (--changements-etrangers). Fichier neuf que git ne suit pas : pareil ;
  * un tour avec branche ne s'ouvre pas sur un travail non enregistré (hors rapports/ et docs/IDEES.md) : un échec l'emporterait ;
  * les fichiers ignorés par git et modifiés pendant le tour (hors donnees/) sont listés dans le tour : git ne peut pas
    les remettre en état. Limite : un fichier ignoré qui a été effacé ne se voit pas ;
  * une liste d'ordres couronnée est copiée dans rapports/boucles/champions/<sha256 du fichier> et son tour porte ses
    empreintes et celles du champion battu : la porte peut refaire la comparaison. Ces copies sont suivies par git, et la
    machine s'en sert quand la liste d'origine manque ou a changé.

Étapes sans liste d'ordres (1, 9, 10, 11 : outils, code de l'EA, épreuve, livraison) : « AMÉLIORÉ » exige un rapport
JSON produit par un juge figé (champ "juge" présent dans outils/empreintes.py) et dont le champ "ok" est vrai.

Commandes :
  python outils/boucle.py ouvrir --etape 3 --idee ORB-1 --famille ouverture --approche "cassure ouverture, sortie fixe" \
         --pari "score +2 pb/j" --abandon "si le gain brut ne couvre pas le spread" [--sans-branche "raison"] \
         [--changement "ce qui a changé d'important"]
  python outils/boucle.py fermer --id 12 --verdict "RIEN DE MIEUX" --rapport rapports/etape3/t012.json --lecon "..." \
         [--candidat rapports/etape3/tables/t012.parquet --periode 2021-01-01 2025-12-01 | --sans-candidat "raison"] \
         [--premier] [--reculs-acceptes "moins de trades, mais ..."] [--regard-controle "motif"]
  python outils/boucle.py etat [--etape 3]
  python outils/boucle.py compte
"""
from __future__ import annotations

import argparse
import calendar
import datetime as _dt
import functools
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
DOSSIER = RACINE / "rapports" / "boucles"
JOURNAL = DOSSIER / "journal.jsonl"
ETAT = DOSSIER / "etat.json"
DEPART = "POINT DE DÉPART"
VERDICTS = ("AMÉLIORÉ", "RIEN DE MIEUX", "BLOQUÉ", "PANNE", DEPART)
ECHECS = ("RIEN DE MIEUX", "BLOQUÉ")
MAX_ECHECS_IDENTIQUES = 2
MAX_PANNES_IDENTIQUES = 3
RAISON_MIN = 20                                      # une raison écrite : au moins ce nombre de caractères
MOTS_MIN = 3                                         # et au moins ce nombre de mots différents
TOURS_SANS_PROGRES = 3
ETAPES_SANS_SCORE = (1, 9, 10, 11)
PREMIERE_ETAPE_NOTEE = 2                             # la seule qui n'a aucun champion avant elle
PETITS_MOTS = frozenset("le la les un une des de du au aux et ou en the of and bis ter version variante essai test encore "
                        "nouveau nouvelle nouvel v n no numero new suite final finale modifie modifiee ameliore amelioree corrige corrigee "
                        "optimise optimisee deuxieme troisieme".split())
NOMBRES = frozenset("deux trois quatre cinq six sept huit neuf dix onze douze quinze vingt trente quarante soixante cent "
                    "ii iii iv vi vii viii ix".split())
UNITES = frozenset("min mn m minute h heure s sec seconde j jour pt point pb tick pct e er ere eme nd nde".split())
UNITES_DE_TEMPS = frozenset("m1 m2 m3 m5 m10 m15 m30 h1 h2 h4 d1".split())
# un indice, une seule écriture : noms du broker, des sources de données (labo/config/couts.json) et noms courants
INDICES = {nom: indice for indice, noms in {
    "nas100": "ustec us100 nq100 nasdaq nasdaq100", "us500": "spx500 sp500 spx", "us30": "dj30 dowjones", "ger40": "ger30 de30 de40 dax dax30 dax40",
    "uk100": "ftse ftse100", "fra40": "fr40 cac cac40", "eustx50": "stoxx50 eu50 eurostoxx50", "aus200": "asx200", "jp225": "jpn225 nikkei nikkei225",
    "hk50": "hsi50", "neth25": "aex25", "e35": "spn35 es35 ibex35", "ca60": "", "us2000": "russell2000"}.items() for nom in (indice, *noms.split())}
# vrais mots à une lettre l'un de l'autre, relevés dans docs/ : ce ne sont pas des fautes de frappe
MOTS_VOISINS = frozenset(frozenset(x.split("/")) for x in ("contre/centre interieur/inferieur interieure/inferieure precision/prevision panier/palier atteinte/attente "
                                                           "faible/fiable retenue/revenue marque/manque").split())
LETTRES_FAUTE = 6                                    # une faute de frappe est tolérée dans un mot d'au moins 6 lettres


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sans_ligature(txt: str) -> str:
    return re.sub("[œŒ]", "oe", re.sub("[æÆ]", "ae", txt))


def _autre_alphabet(txt: str) -> bool:
    """Vrai si une lettre n'est pas latine : un « с » cyrillique dans « cassure » en ferait un autre nom, sans se voir."""
    return any(c.isalpha() and not c.isascii() for c in unicodedata.normalize("NFKD", _sans_ligature(txt)))


def _norme(txt: str) -> str:
    t = unicodedata.normalize("NFKD", _sans_ligature(txt)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def cle_nom(txt: str) -> tuple[str, ...]:
    """Ce qui reste d'un nom sans casse, accents, nombres et leur unité, ponctuation, petits mots, pluriels, répétition ni ordre
    des mots. Les indices et les unités de temps restent (« US30 », « M15 »). Une lettre seule n'est retirée que devant un autre
    mot (« stop à 12 », mais « famille A » garde son A)."""
    t = re.sub(r"\bs p ?500\b", "us500", _norme(txt)).replace("dow jones", "dowjones").replace("euro stoxx", "eurostoxx")
    t = re.sub(r"\b([a-z]+) ([0-9]+)\b", lambda x: x.group(1) + x.group(2) if x.group(1) + x.group(2) in INDICES                      # « US 500 », « M 15 »
               or (x.group(1) in ("m", "h") and x.group(1) + x.group(2) in UNITES_DE_TEMPS) else x.group(), t)
    brut = re.sub(r"\b(?:[a-z] ){2,}[a-z]\b", lambda x: x.group().replace(" ", ""), t).split()                # « O.R.B. » = « orb »
    mots = []
    for i, m in enumerate(brut):
        if m in INDICES or m in UNITES_DE_TEMPS:
            mots.append(INDICES.get(m, m))
            continue
        if m in NOMBRES:
            continue
        nombre = bool(re.search("[0-9]", m)) or (i > 0 and (brut[i - 1].isdigit() or brut[i - 1] in NOMBRES))
        m = re.sub(r"[0-9]+", "", m)
        if m in PETITS_MOTS or (m in ("a", "d", "l", "y") and i + 1 < len(brut)):
            continue
        m = re.sub(r"[sx]+$", "", m) if len(m) >= 4 else m
        if nombre and m in UNITES:
            continue
        if m:
            mots.append(m)
    return tuple(sorted(set(mots)))


def _une_faute(a: str, b: str) -> bool:
    """Vrai si les deux mots sont égaux à une lettre ajoutée, retirée, changée, ou à deux lettres voisines inversées près.
    La première lettre ne compte pas comme une faute (entrée / rentrée, barrière / arrière), ni un chiffre, ni un vrai mot voisin."""
    if a == b:
        return True
    if min(len(a), len(b)) < LETTRES_FAUTE or abs(len(a) - len(b)) > 1 or a[0] != b[0] or not (a + b).isalpha() or frozenset((a, b)) in MOTS_VOISINS:
        return False
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:] \
        or (a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:])


def meme_nom(a: str, b: str) -> bool:
    """Vrai si deux noms de famille ou d'approche sont identiques ou quasi identiques."""
    x, y = cle_nom(a), cle_nom(b)
    if _norme(a) == _norme(b) or x == y:
        return True
    if _norme(a).replace(" ", "") == _norme(b).replace(" ", ""):
        return True                                  # « pull back » et « pullback »
    if len(x) != len(y):
        return False
    reste = list(y)
    for m in x:
        proche = m if m in reste else next((z for z in reste if _une_faute(m, z)), None)
        if proche is None:
            return False
        reste.remove(proche)
    return True


def _ecrit(txt: str | None) -> bool:
    """Une raison écrite : au moins RAISON_MIN caractères et trois mots différents, sans compter la ponctuation ni les lettres seules."""
    n = _norme(txt) if isinstance(txt, str) else ""
    return len(n) >= RAISON_MIN and len({m for m in n.split() if len(m) > 1}) >= MOTS_MIN


def _verdict(txt: str) -> str:
    n = _norme(txt)
    for v in VERDICTS:
        if n and (_norme(v) == n or _norme(v).split()[0] == n.split()[0]):
            return v
    raise SystemExit(f"verdict inconnu : {txt!r} (attendu : {', '.join(VERDICTS)})")


def lire_journal() -> list[dict]:
    if not JOURNAL.exists():
        return []
    tours = []
    for i, ligne in enumerate(JOURNAL.read_text(encoding="utf-8").split("\n"), start=1):
        if not ligne.strip():
            continue
        try:
            t = json.loads(ligne)
        except (ValueError, RecursionError):
            t = None
        defaut = _defaut_du_tour(t)
        if defaut:
            raise ValueError(f"journal des boucles abîmé, ligne {i} : {defaut} ; le remettre depuis git")
        tours.append(t)
    return tours


def _entier(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x >= 1


def _defaut_du_tour(t) -> str | None:
    """Ce qui rend une ligne du journal inutilisable (None si elle est bonne)."""
    if not isinstance(t, dict):
        return "ce n'est pas un tour écrit en JSON"
    if not _entier(t.get("id")) or not _entier(t.get("etape")) or t["etape"] > 11:
        return "identifiant ou étape illisible"
    if not all(isinstance(t.get(k), str) for k in ("famille", "approche", "debut")):
        return "famille, approche ou date d'ouverture absente"
    if t.get("verdict") not in (None, *VERDICTS):
        return f"verdict inconnu {str(t['verdict'])[:30]!r}"
    vus = t.get("jugements") or []
    if not isinstance(vus, list) or not all(isinstance(x, dict) and all(isinstance(x.get(k), str) for k in ("empreinte", "decision", "quand")) for x in vus):
        return "jugements illisibles"
    return None


def _ecrire_journal(tours: list[dict]) -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    JOURNAL.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tours), encoding="utf-8")


def _inscrire_tour(tour: dict) -> None:
    """Écrit un tour dans le journal RELU à l'instant : un autre tour fermé pendant un long calcul n'est pas perdu."""
    tours = lire_journal()
    _ecrire_journal([tour if t["id"] == tour["id"] else t for t in tours])


def lire_etat() -> dict:
    """Les champions en place ; ValueError si le fichier existe mais ne peut pas être lu en entier."""
    if not ETAT.exists():
        return {"champions": {}}
    try:
        etat = json.loads(ETAT.read_text(encoding="utf-8"))
    except (ValueError, RecursionError):
        etat = None
    champions = etat.get("champions") if isinstance(etat, dict) else None
    bon = isinstance(champions, dict) and all(
        isinstance(c, dict) and all(isinstance(c.get(k), str) for k in ("table", "sha256", "empreinte_table")) and isinstance(c.get("periode"), list)
        and isinstance(c.get("score"), (int, float)) and isinstance(c.get("reference") or {}, dict) for c in champions.values())
    if not bon:
        raise ValueError(f"état des champions abîmé ({ETAT.name}) : le remettre depuis git")
    return etat


def _ecrire_etat(e: dict) -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    ETAT.write_text(json.dumps(e, indent=1, ensure_ascii=False), encoding="utf-8")


def _git(*args: str, verifier: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=RACINE, capture_output=True, text=True)
    if verifier and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} a échoué : {r.stderr.strip()}")
    return r.stdout.strip()


def _clos(tours: list[dict], etape: int | None = None) -> list[dict]:
    return [t for t in tours if t.get("verdict") and (etape is None or t["etape"] == etape)]


def controles_ouverture(tours: list[dict], etape: int, famille: str, approche: str, changement: str | None) -> list[str]:
    """Renvoie la liste des refus (vide si le tour peut s'ouvrir)."""
    refus = []
    for nom, txt in (("famille", famille), ("approche", approche)):
        if _autre_alphabet(txt):
            refus.append(f"{nom} « {txt} » : une lettre n'est pas de l'alphabet latin.")
        elif not cle_nom(txt):
            refus.append(f"{nom} « {txt} » : aucun mot ne dit de quoi il s'agit.")
    if refus:
        return refus
    deja = [t for t in tours if t["etape"] == etape]
    clos = _clos(tours, etape)
    autre = next((t for t in deja if meme_nom(t["famille"], famille) and _norme(t["famille"]) != _norme(famille)), None)
    if autre and not any(_norme(t["famille"]) == _norme(famille) for t in deja):
        voisins = cle_nom(famille) != cle_nom(autre["famille"]) and _norme(famille).replace(" ", "") != _norme(autre["famille"]).replace(" ", "")
        if not (voisins and _ecrit(changement)):
            refus.append(f"famille « {famille} » quasi identique à « {autre['famille']} » (tour {autre['id']}) : reprendre ce nom exact, "
                         + ("ou écrire en quoi ce sont deux idées différentes (--changement)." if voisins else "ou une famille vraiment différente."))
    if changement is not None and not _ecrit(changement):
        refus.append(f"--changement : écrire en au moins {RAISON_MIN} caractères et {MOTS_MIN} mots différents ce qui a changé d'important.")
        changement = None
    memes = [t for t in deja if meme_nom(t["approche"], approche)]
    if changement and any(t.get("changement") and _norme(t["changement"]) == _norme(changement) for t in memes):
        refus.append("--changement : cette phrase a déjà servi pour cette approche ; dire ce qui a changé DEPUIS.")
        changement = None
    if not changement:
        for verdicts, maxi, mot in ((ECHECS, MAX_ECHECS_IDENTIQUES, "échecs identiques"), (("PANNE",), MAX_PANNES_IDENTIQUES, "pannes")):
            identiques = [t for t in memes if t.get("verdict") in verdicts]
            if len(identiques) >= maxi:
                refus.append(f"approche interdite : déjà {len(identiques)} {mot} (tours {[t['id'] for t in identiques]}). "
                             f"Changer d'approche, ou préciser --changement.")
        if memes and not any(_norme(t["approche"]) == _norme(approche) for t in memes):
            refus.append(f"approche « {approche} » quasi identique à « {memes[-1]['approche']} » (tour {memes[-1]['id']}) : reprendre ce nom "
                         f"exact, ou écrire ce qui change (--changement).")
    ailleurs = sorted({t["etape"] for t in tours if not t.get("verdict") and t["etape"] != etape})
    if ailleurs:
        refus.append(f"un tour est encore ouvert à l'étape {ailleurs[0]} : le fermer d'abord (les essais se rangent dans l'étape du tour ouvert).")
    derniers = [t for t in clos if t["verdict"] not in ("PANNE", DEPART)][-TOURS_SANS_PROGRES:]
    if len(derniers) == TOURS_SANS_PROGRES and all(meme_nom(t["famille"], famille) for t in derniers) \
            and all(t["verdict"] != "AMÉLIORÉ" for t in derniers):
        refus.append(f"plus de progrès dans la famille « {famille} » ({TOURS_SANS_PROGRES} tours sans amélioration) : "
                     f"une autre famille d'idées est imposée.")
    return refus


# ------------------------------------------------------------------ git : ce qui a changé pendant un tour
def _depot() -> bool:
    """Vrai si le dossier du projet est la racine d'un dépôt git qui a au moins un commit."""
    haut = _git("rev-parse", "--show-toplevel", verifier=False)
    return bool(haut) and Path(haut).resolve() == RACINE.resolve() and bool(_git("rev-parse", "--verify", "HEAD", verifier=False))


def _liste_git(*args: str) -> list[str]:
    return [x for x in _git(*args).split("\0") if x]


def _surveille(chemin: str) -> bool:
    return not chemin.startswith("rapports/") and chemin != "docs/IDEES.md"


def _modifies() -> dict[str, str | None]:
    """Fichiers suivis qui diffèrent du dernier commit, avec leur empreinte (None : effacé)."""
    noms = [x for x in _liste_git("diff", "--name-only", "--no-renames", "-z", "HEAD") if _surveille(x)]
    return {x: _sha256(RACINE / x) if (RACINE / x).is_file() else None for x in noms}


def _non_suivis() -> dict[str, str | None]:
    """Fichiers que git ne suit pas et n'ignore pas, avec leur empreinte."""
    noms = [x for x in _liste_git("ls-files", "--others", "--exclude-standard", "-z") if _surveille(x)]
    return {x: _sha256(RACINE / x) if (RACINE / x).is_file() else None for x in noms}


def _changements_non_annules(tour: dict) -> tuple[list[str], list[str], list[str]]:
    """(fichiers suivis changés et non enregistrés, fichiers non suivis apparus ou changés, fichiers changés par des commits)
    depuis l'ouverture du tour."""
    depart = tour.get("etat_git")
    if not depart or not _depot():
        return [], [], []
    libres = _non_suivis() if "non_suivis" in depart else {}
    avant, apres = {**depart.get("non_suivis", {}), **depart["modifies"]}, {**libres, **_modifies()}
    fichiers = sorted(x for x in {*avant, *apres} if (x in avant) != (x in apres) or avant.get(x) != apres.get(x))
    gardes = {t["id"] for t in lire_journal() if t.get("verdict") in ("AMÉLIORÉ", DEPART)}
    commits = set()
    for ligne in _git("log", "--first-parent", "--format=%H %P%x09%s", f"{depart['commit']}..HEAD").splitlines():
        sommets, sujet = ligne.split("\t", 1)
        fusion = re.match(r"Tour (\d+) gardé", sujet)
        if fusion and int(fusion.group(1)) in gardes and len(sommets.split()) == 3:
            continue                                 # la fusion d'un autre tour, gardé par la machine
        h = sommets.split()[0]
        commits.update(x for x in _liste_git("diff-tree", "-r", "-m", "--first-parent", "--no-commit-id", "--name-only", "--no-renames", "-z", h)
                       if not x.startswith(("rapports/", "docs/")))
    # un fichier changé puis remis par un autre commit est annulé
    commits = {x for x in commits if _git("rev-parse", "-q", "--verify", f"{depart['commit']}:{x}", verifier=False)
               != _git("rev-parse", "-q", "--verify", f"HEAD:{x}", verifier=False)}
    fichiers = [x for x in fichiers if x not in commits]
    neufs = [x for x in fichiers if x in libres or x in depart.get("non_suivis", {})]
    return [x for x in fichiers if x not in neufs], neufs, sorted(commits)


def _ignores_modifies(debut: str) -> list[str]:
    """Fichiers ignorés par git (hors donnees/ et caches de Python) écrits depuis l'ouverture du tour."""
    if not _depot():
        return []
    t0 = calendar.timegm(_dt.datetime.strptime(debut, "%Y-%m-%dT%H:%M:%SZ").timetuple())
    vus = []
    for x in _liste_git("ls-files", "--others", "--ignored", "--exclude-standard", "-z"):
        if x.startswith("donnees/") or "__pycache__/" in x:
            continue
        try:
            s = (RACINE / x).lstat()
        except OSError:
            continue
        if max(s.st_mtime, s.st_ctime) >= t0:        # ctime : la date d'un fichier copié ou antidaté reste celle de l'écriture
            vus.append(x)
    return sorted(vus)


def _refus_propre(f):
    """Une entrée mal formée, un fichier illisible ou un journal abîmé donne un refus lisible, code 4, jamais un plantage."""
    @functools.wraps(f)
    def g(a) -> int:
        try:
            return f(a)
        except (OSError, ValueError, RecursionError) as e:
            print("REFUS :", e)
            return 4
    return g


@_refus_propre
def cmd_ouvrir(a) -> int:
    from outils import essais
    essais.etape_valide(a.etape)
    essais.lire()                                    # un tour dont les essais ne pourraient pas être comptés ne s'ouvre pas
    tours = lire_journal()
    refus = controles_ouverture(tours, a.etape, a.famille, a.approche, a.changement)
    if refus:
        for r in refus:
            print("REFUS :", r)
        return 4
    if not a.pari or not a.abandon:
        print("REFUS : le pari (--pari) et la condition d'abandon (--abandon) s'écrivent avant le test.")
        return 4
    nid = 1 + max([t["id"] for t in tours], default=0)
    branche = None
    principale = None
    etat_git = {"commit": _git("rev-parse", "HEAD"), "modifies": _modifies(), "non_suivis": _non_suivis()} if _depot() else None
    if not a.sans_branche:
        principale = _git("rev-parse", "--abbrev-ref", "HEAD")
        if principale.startswith("exp/"):
            print(f"REFUS : un tour est déjà en cours sur la branche {principale} ; fermez-le d'abord.")
            return 4
        en_cours = sorted({**etat_git["modifies"], **etat_git["non_suivis"]}) if etat_git else []
        if en_cours:
            print(f"REFUS : du travail n'est pas enregistré dans git ({', '.join(en_cours[:8])}{', ...' if len(en_cours) > 8 else ''}) : un tour raté "
                  f"l'emporterait avec sa branche. L'enregistrer d'abord, ou ouvrir le tour avec --sans-branche.")
            return 4
        branche = f"exp/e{a.etape}-t{nid:03d}"
        _git("checkout", "-q", "-b", branche)
    tour = {"id": nid, "etape": a.etape, "idee": a.idee, "famille": a.famille, "approche": a.approche,
            "pari": a.pari, "abandon_si": a.abandon, "changement": a.changement, "debut": _maintenant(),
            "branche": branche, "branche_principale": principale, "sans_branche": a.sans_branche,
            "etat_git": etat_git, "verdict": None}
    tours.append(tour)
    _ecrire_journal(tours)
    print(f"TOUR {nid} OUVERT (étape {a.etape}, famille « {a.famille} »)" + (f" sur la branche {branche}" if branche else ""))
    return 0


def _duree_s(debut: str, fin: str) -> int:
    f = "%Y-%m-%dT%H:%M:%SZ"
    return int((_dt.datetime.strptime(fin, f) - _dt.datetime.strptime(debut, f)).total_seconds())


def _sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def _periode(a, champion: dict | None):
    """Période du juge : celle donnée à la commande, sinon celle du champion en place."""
    if getattr(a, "periodes", None):
        lues = json.loads((RACINE / a.periodes).read_text(encoding="utf-8"))
        if not isinstance(lues, list) or not lues or not all(isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x) for x in lues):
            raise ValueError(f"période mal formée dans {a.periodes} : une liste [[\"début\", \"fin\"], ...] est attendue.")
        return lues
    if getattr(a, "periode", None) and a.periode[0] and a.periode[1]:
        return [a.periode[0], a.periode[1]]
    return champion.get("periode") if champion else None


def _vers_periode(p):
    """Forme attendue par outils/score.py : une paire (début, fin) ou une liste de paires."""
    if p and isinstance(p[0], str):
        return (p[0], p[1])
    return [tuple(x) for x in p]


def _preuve_sans_score(rapport: str | None) -> str | None:
    """Étapes sans liste d'ordres : le rapport doit venir d'un juge figé et dire "ok": true. Renvoie le refus, ou None."""
    from outils import empreintes
    if not rapport or not (RACINE / rapport).exists():
        return "un rapport JSON produit par un juge figé est exigé (--rapport)"
    try:
        r = json.loads((RACINE / rapport).read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return "le rapport n'est pas un fichier JSON lisible"
    if not isinstance(r, dict) or r.get("juge") not in empreintes.JUGES:
        return f"le rapport ne vient pas d'un juge figé (champ juge : {r.get('juge') if isinstance(r, dict) else None!r})"
    if r.get("ok") is not True:
        return "le rapport du juge ne dit pas « ok »"
    return None


def _lire_liste(chemin: Path):
    """Lit une liste d'ordres ; ValueError si le fichier n'en est pas une."""
    from outils import score
    try:
        tr = score.lire_table(chemin)
        return tr, score.empreinte_table(tr)
    except Exception as e:  # noqa: BLE001 — pandas et pyarrow lèvent des erreurs très diverses sur un fichier abîmé
        raise ValueError(f"liste d'ordres illisible ({chemin.name}) : {type(e).__name__} {e}") from None


def champion_de_depart(etat: dict, etape: int) -> tuple[dict | None, int | None]:
    """Champion à battre dans une étape : le sien, sinon celui de l'étape précédente la plus proche. (champion, son étape)."""
    for n in range(etape, PREMIERE_ETAPE_NOTEE - 1, -1):
        if etat["champions"].get(str(n)):
            return etat["champions"][str(n)], n
    return None, None


def _refus_de_periode(periode, champion: dict | None, regard: tuple | None) -> str | None:
    """Période mal formée, qui touche le scellé, le contrôle sans regard, ou qui n'est pas celle du champion."""
    from outils import scelle, score
    from outils.temps import debut_journee
    try:
        jours = score.journees(_vers_periode(periode))
    except (TypeError, ValueError, OverflowError, IndexError) as e:
        return f"période refusée : {e}"
    if not len(jours):
        return "période refusée : aucune journée de séance"
    zone = scelle.zone_de_jour(int(jours[-1]))
    if zone == "scelle":
        debut, fin = (int(x) for x in debut_journee([int(jours[0]), int(jours[-1]) + 1]))
        try:
            scelle.verifier(debut, fin, "machine à boucles", regard)          # la tentative est inscrite au registre
        except PermissionError:
            pass
        return "la période touche la zone scellée : elle ne sert jamais à choisir ni à couronner un champion (étape 10 seulement)"
    if zone == "controle" and not regard:
        return "la période touche la zone de contrôle : un regard déclaré est exigé (--regard-controle MOTIF)"
    if champion is not None:
        attendues = score.journees(_vers_periode(champion["periode"]))
        if list(jours) != list(attendues):
            return (f"la période du candidat ({len(jours)} journées) n'est pas celle du champion ({len(attendues)} journées, {champion['periode']}) : "
                    f"le champion n'a pas été testé sur les mêmes journées. Pour changer de période, rejouer d'abord le champion")
    return None


def _fichier_couronne(x: dict, nom: str = "du champion") -> str:
    """Chemin de la liste couronnée : l'original s'il est intact, sinon la copie gardée au couronnement ; ValueError si les deux manquent."""
    for chemin in (x.get("table"), x.get("copie_table")):
        if chemin and (RACINE / chemin).is_file() and _sha256(RACINE / chemin) == x.get("sha256"):
            return chemin
    raise ValueError(f"la liste d'ordres {nom} ({x.get('table')}) est absente ou a changé depuis son couronnement, et sa copie aussi.")


def _liste_du_champion(champion: dict):
    """(liste d'ordres du champion, liste de la référence du score officiel ou None) ; ValueError si l'une est perdue."""
    ref = champion.get("reference") or {}
    autre = ref.get("table") and ref.get("sha256") != champion["sha256"]
    return (_lire_liste(RACINE / _fichier_couronne(champion))[0],
            _lire_liste(RACINE / _fichier_couronne(ref, "du champion de référence"))[0] if autre else None)


def _noter_jugement(tour: dict, infos: dict, empreinte: str, decision: str) -> None:
    """Garde au journal, tout de suite, ce que le juge vient de dire : une fermeture refusée ne l'efface pas."""
    jugement = {"empreinte": empreinte, "candidat": infos.get("candidat"), "decision": decision, "quand": _maintenant()}
    vus = tour.setdefault("jugements", [])
    rang = next((i for i, x in enumerate(vus) if x["empreinte"] == empreinte), len(vus))
    vus[rang:rang + 1] = [jugement]
    _inscrire_tour(tour)


def _comparer(a, tour: dict, infos: dict, tr_c, champion: dict, regard: tuple | None) -> dict:
    """Relance le juge de la comparaison contre le champion, garde son rapport et inscrit sa décision au journal."""
    from outils import comparer
    tr_h, tr_r = _liste_du_champion(champion)
    res = comparer.comparer(tr_c, tr_h, _vers_periode(infos["periode"]), tour["etape"], tr_reference=tr_r,
                            score_officiel=champion["score"], regard_controle=regard, tour=tour["id"])
    res["entrees"] = {"candidat": a.candidat, "champion": _fichier_couronne(champion), "periode": infos["periode"],
                      "sha256_candidat": infos["sha256_candidat"], "sha256_champion": champion["sha256"],
                      "sha256_reference": (champion.get("reference") or {}).get("sha256") if tr_r is not None else None,
                      "score_officiel": champion["score"]}
    deja = [x["empreinte"] for x in tour.get("jugements") or []]
    rang = deja.index(infos["empreinte_table"]) if infos["empreinte_table"] in deja else len(deja)
    sortie = DOSSIER / "comparaisons" / (f"t{tour['id']:03d}" + (f"_{rang + 1}" if rang else "") + ".json")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    cmp_ = res.get("comparaison") or {}
    infos.update({"comparaison": str(sortie.relative_to(RACINE)), "decision_du_juge": res.get("decision"), "raison_du_juge": res.get("raison"),
                  "mesures_du_juge": {**{k: cmp_.get(k) for k in ("p_valeur", "p_ajustee", "seuil", "rang_dans_l_etape", "variantes_du_candidat",
                                                                  "au_dela_du_bruit", "hors_de_portee", "ecart_croissance_pb")},
                                      "departage": res.get("departage")} if cmp_ else None,
                  "par_departage": bool(res.get("par_departage")), "score_avant": res.get("score_officiel_avant"),
                  "score_apres": res.get("score_officiel"), "score_mesure": (res.get("candidat") or {}).get("score"),
                  "reculs": res.get("reculs", []),
                  "champion_battu": {k: champion.get(k) for k in ("tour", "sha256", "empreinte_table", "copie_table")}})
    _noter_jugement(tour, infos, infos["empreinte_table"], str(res.get("decision")))
    return res


def _depart(tour: dict, infos: dict, tr_c, precedent: dict | None, regard: tuple | None) -> str | None:
    """Premier champion d'une étape sans comparaison : première liste de l'étape 2, ou reprise du champion précédent."""
    from outils import essais, score
    sc = score.calculer(tr_c, _vers_periode(infos["periode"]), regard_controle=regard)
    if precedent is None:                            # une reprise n'est pas une nouvelle liste : le tour compte, pas la liste
        essais.noter(tour["etape"], f"boucle tour {tour['id']} (point de départ)", 1, sharpes=sc.get("sharpe_jour"), jours=sc.get("n_jours"),
                     empreinte=infos["empreinte_table"], genre="score", tour=tour["id"])
    infos.update({"verdict_du_juge": sc.get("verdict"), "raisons_du_juge": sc.get("raisons", []), "score_mesure": sc.get("score"),
                  "score_avant": None, "score_apres": precedent["score"] if precedent else sc.get("score")})
    infos["reference"] = (precedent or {}).get("reference")
    infos["par_departage"] = bool((precedent or {}).get("par_departage"))
    if sc.get("verdict") != "OK":
        return f"le juge du score refuse le premier champion ({sc.get('verdict')} : {sc.get('raisons', [])[:2]})."
    _noter_jugement(tour, infos, infos["empreinte_table"], "depart")
    return None


def _juger_candidat(a, tour: dict, etat: dict, v: str, premier: bool) -> tuple[str | None, str, dict]:
    """Relance les juges sur la liste d'ordres du candidat. Renvoie (refus ou None, verdict à inscrire, ce qui va au journal)."""
    from outils import essais, score
    etape, infos = tour["etape"], {}
    champion, venu_de = champion_de_depart(etat, etape)
    propre = venu_de == etape
    if premier:
        if propre:
            return "--premier alors qu'un champion existe déjà pour cette étape.", v, infos
        if champion is None and etape != PREMIERE_ETAPE_NOTEE:
            return ("aucun champion dans les étapes précédentes : le champion de départ d'une étape vient de l'étape d'avant "
                    f"(le tout premier se déclare à l'étape {PREMIERE_ETAPE_NOTEE})."), v, infos
        if not a.candidat and champion is not None:
            a.candidat = _fichier_couronne(champion)
    if not a.candidat:
        if v in ECHECS:
            return None if _ecrit(a.sans_candidat) else (
                f"un échec sans liste d'ordres demande une raison écrite d'au moins {RAISON_MIN} caractères et {MOTS_MIN} mots différents (--sans-candidat)."), v, infos
        return "« AMÉLIORÉ » exige la liste d'ordres du candidat (--candidat) : le juge est relancé par la machine.", v, infos
    chemin = RACINE / a.candidat
    if not chemin.is_file():
        return f"liste d'ordres introuvable ({a.candidat}).", v, infos
    sha = _sha256(chemin)
    tr_c, empreinte = _lire_liste(chemin)
    infos.update({"candidat": a.candidat, "sha256_candidat": sha, "empreinte_table": empreinte})

    def refuser(raison: str) -> tuple[str, str, dict]:
        """Refus avant la comparaison : la liste présentée est inscrite au compteur avant d'être refusée."""
        essais.noter(etape, f"boucle tour {tour['id']} (candidat refusé avant la comparaison)", 1, empreinte=empreinte, genre="score", tour=tour["id"])
        return raison, v, infos

    reprise = premier and champion is not None and empreinte == champion.get("empreinte_table")
    tours = lire_journal()
    deja = sorted((x["quand"], t["id"], x["decision"]) for t in tours if t["id"] != tour["id"] for x in t.get("jugements") or []
                  if x["empreinte"] == empreinte and x["decision"] not in ("indeterminee", "notee"))
    gagnant_oublie = bool(deja) and deja[-1][2] == "candidat" and empreinte not in _couronnees(tours)
    if deja and not reprise and not gagnant_oublie:
        return refuser(f"cette liste d'ordres a déjà été jugée (tour {deja[-1][1]}) : ce n'est pas un nouvel essai. "
                       f"Un échec peut se fermer sans elle (--sans-candidat).")
    regard = (etape, f"tour {tour['id']}, liste {empreinte[:12]} : {a.regard_controle.strip()}") if str(a.regard_controle or "").strip() else None
    periode = infos["periode"] = _periode(a, champion)
    if not periode:
        return refuser("période absente (--periode DÉBUT FIN ou --periodes fichier.json).")
    refus = _refus_de_periode(periode, champion, regard)
    if refus:
        return refuser(refus + ".")
    if champion is None:
        if v == "AMÉLIORÉ" and not premier:
            return refuser("aucun champion pour cette étape : le premier se déclare avec --premier.")
        refus = _depart(tour, infos, tr_c, None, regard)
        if premier:
            return refus, DEPART, infos
        _noter_jugement(tour, infos, empreinte, "refuse" if refus else "notee")      # un échec : la liste est notée, rien d'autre
        return None, v, infos
    if reprise:
        _liste_du_champion(champion)                 # sa liste et celle de sa référence sont intactes
        return _depart(tour, infos, tr_c, champion, regard), DEPART, infos
    res = _comparer(a, tour, infos, tr_c, champion, regard)
    if v not in ("AMÉLIORÉ", DEPART):
        return None, v, infos
    if res.get("decision") != "candidat":
        return f"le juge ne donne pas le candidat gagnant (décision : {res.get('decision')!r} — {res.get('raison')}).", v, infos
    if res.get("reculs") and not _ecrit(a.reculs_acceptes):
        noms = ", ".join(x["mesure"] for x in res["reculs"])
        return f"le score monte mais d'autres mesures reculent ({noms}) : écrire pourquoi c'est accepté (--reculs-acceptes).", v, infos
    return None, "AMÉLIORÉ", infos


def _couronnees(tours: list[dict]) -> set[str]:
    """Empreintes des listes qui sont, ou ont été, champion d'une étape."""
    return {t.get("empreinte_table") for t in tours if t.get("verdict") in ("AMÉLIORÉ", DEPART)}


def _gagnants_du_tour(tour: dict, etat: dict) -> list[str]:
    """Listes données gagnantes par le juge et jamais couronnées : celles présentées à la boucle pendant ce tour, et celles que
    outils/comparer.py a vues seul, contre le champion en place, pendant ce tour ou hors de tout tour (dites une seule fois)."""
    from outils import essais
    vus = [x["empreinte"] for x in tour.get("jugements") or [] if x["decision"] == "candidat"]
    champion = champion_de_depart(etat, tour["etape"])[0] if tour["etape"] not in ETAPES_SANS_SCORE else None
    if champion:
        tours = lire_journal()
        connus = _couronnees(tours) | {e for t in tours for e in t.get("gagnants_du_juge") or []}
        vus += [e for e in essais.gagnants(tour["etape"], champion["empreinte_table"], tour["id"]) if e not in vus and e not in connus]
    return vus


def _lever_les_marques(tour: dict) -> None:
    """Le gagnant qu'un tour précédent de l'étape avait refusé est maintenant couronné : ce tour ne bloque plus le plateau."""
    tours = lire_journal()
    for t in tours:
        if t["etape"] == tour["etape"] and t.get("progres_refuse_par_le_chercheur") and tour["empreinte_table"] in (t.get("gagnants_du_juge") or []):
            t.update({"progres_refuse_par_le_chercheur": False, "progres_couronne_au_tour": tour["id"]})
    _ecrire_journal(tours)


def _garder_copie(infos: dict) -> str:
    """Copie la liste couronnée dans rapports/boucles/champions/, sous le nom de son empreinte."""
    octets = (RACINE / infos["candidat"]).read_bytes()
    if hashlib.sha256(octets).hexdigest() != infos["sha256_candidat"]:
        raise ValueError(f"la liste d'ordres {infos['candidat']} a changé pendant le jugement")
    copie = DOSSIER / "champions" / (infos["sha256_candidat"] + Path(infos["candidat"]).suffix)
    copie.parent.mkdir(parents=True, exist_ok=True)
    copie.write_bytes(octets)
    (copie.parent / ".gitignore").write_text("# les listes couronnées sont suivies par git, même si rapports/ ignore les tables\n!*\n", encoding="utf-8")
    return str(copie.relative_to(RACINE))


def _couronner(tour: dict, infos: dict, ancien: dict | None) -> None:
    """Inscrit le nouveau champion de l'étape dans etat.json et son repère dans le compteur des essais."""
    from outils import essais
    reference = {"tour": tour["id"], "score": infos["score_apres"], "table": infos["candidat"], "sha256": infos["sha256_candidat"],
                 "copie_table": tour["copie_table"]}
    if tour["verdict"] == DEPART:
        reference = infos.get("reference") or reference          # une reprise garde la référence de l'étape précédente
    elif infos["par_departage"]:
        reference = ancien.get("reference") or reference         # une victoire au départage ne déplace pas la référence du score
    etat = lire_etat()
    etat["champions"][str(tour["etape"])] = {
        "tour": tour["id"], "verdict": tour["verdict"], "score": infos["score_apres"], "score_mesure": infos["score_mesure"],
        "rapport": tour["rapport"], "quand": tour["fin"], "idee": tour["idee"], "table": infos["candidat"], "sha256": infos["sha256_candidat"],
        "empreinte_table": infos["empreinte_table"], "copie_table": tour["copie_table"], "periode": infos["periode"],
        "par_departage": infos["par_departage"], "reference": reference}
    _ecrire_etat(etat)
    essais.couronner(tour["etape"], infos["empreinte_table"], par_departage=infos["par_departage"])


def _refus_traces(a, tour: dict, v: str) -> str | None:
    """Un échec sans branche ne se ferme que si ses changements ont été annulés."""
    if tour.get("branche"):
        courant = _git("rev-parse", "--abbrev-ref", "HEAD")
        return None if courant == tour["branche"] else f"la branche courante est {courant}, pas {tour['branche']}."
    if v in ("AMÉLIORÉ", DEPART):
        return None
    tour.pop("changements_etrangers", None)
    fichiers, neufs, commits = _changements_non_annules(tour)
    if fichiers:
        return (f"tour sans branche fermé « {v} » alors que des fichiers suivis par git ont changé ({', '.join(fichiers[:8])}"
                f"{', ...' if len(fichiers) > 8 else ''}) : annuler ces changements d'abord.")
    if neufs and not _ecrit(a.changements_etrangers):
        return (f"tour sans branche fermé « {v} » alors que des fichiers que git ne suit pas sont apparus ou ont changé ({', '.join(neufs[:8])}"
                f"{', ...' if len(neufs) > 8 else ''}) : les retirer, ou écrire à quel autre travail ils appartiennent (--changements-etrangers).")
    if commits and not _ecrit(a.changements_etrangers):
        return (f"tour sans branche fermé « {v} » alors que des commits faits pendant le tour ont changé {', '.join(commits[:8])}"
                f"{', ...' if len(commits) > 8 else ''} : les annuler, ou écrire à quel autre travail ils appartiennent (--changements-etrangers).")
    if neufs or commits:
        tour["changements_etrangers"] = {"fichiers": sorted({*neufs, *commits}), "raison": a.changements_etrangers.strip()}
    return None


def _fermer_branche(tour: dict, v: str) -> None:
    """Garder (fusion) ou annuler entièrement (seuls les rapports et le journal reviennent)."""
    _git("add", "-A")
    _git("commit", "-q", "--allow-empty", "-m", f"exp t{tour['id']:03d} (etape {tour['etape']}) : {v} - {tour['idee']}")
    _git("checkout", "-q", tour["branche_principale"])
    if v in ("AMÉLIORÉ", DEPART):
        r = subprocess.run(["git", "merge", "-q", "--no-ff", tour["branche"], "-m", f"Tour {tour['id']} gardé : {tour['idee']} ({v})"],
                           cwd=RACINE, capture_output=True, text=True)
        if r.returncode != 0:
            _git("merge", "--abort", verifier=False)
            _git("checkout", "-q", tour["branche"])
            raise ValueError(f"la fusion de {tour['branche']} a échoué, rien n'est gardé, le tour reste ouvert : {(r.stderr or r.stdout).strip()}")
        return
    for chemin in ("rapports", "docs/IDEES.md"):
        _git("checkout", tour["branche"], "--", chemin, verifier=False)
    _inscrire_tour(tour)
    for chemin in ("rapports", "docs/IDEES.md"):                      # un par un : un chemin absent ferait échouer l'ajout des deux
        _git("add", "-A", chemin, verifier=False)
    _git("commit", "-q", "--allow-empty", "-m", f"Tour {tour['id']} annulé ({v}) : {tour['idee']} - rapports conservés")


@_refus_propre
def cmd_fermer(a) -> int:
    from outils import essais

    def refuser(raison: str) -> int:
        print("REFUS : " + raison)
        return 4

    essais.lire()                                    # journal des essais abîmé : rien ne se ferme, rien ne se perd
    tour = next((t for t in lire_journal() if t["id"] == a.id), None)
    if tour is None:
        return refuser(f"tour {a.id} inconnu.")
    if tour.get("verdict"):
        return refuser(f"tour {a.id} déjà fermé ({tour['verdict']}).")
    v = _verdict(a.verdict)
    premier = bool(a.premier) or v == DEPART
    if premier and v not in ("AMÉLIORÉ", DEPART):
        return refuser(f"--premier déclare un champion de départ : il ne va pas avec « {v} ».")
    if a.rapport and not (RACINE / a.rapport).exists():
        return refuser(f"rapport introuvable ({a.rapport}). Chaque chiffre vient d'un test réellement exécuté.")
    if v != "PANNE" and not a.rapport:
        return refuser("un verdict autre que PANNE exige le chemin du rapport (--rapport).")
    refus = _refus_traces(a, tour, v)
    if refus:
        return refuser(refus)
    etat, infos = lire_etat(), {}
    if tour["etape"] in ETAPES_SANS_SCORE:
        if premier:
            return refuser("cette étape n'a pas de liste d'ordres : elle n'a pas de champion de départ.")
        refus = _preuve_sans_score(a.rapport) if v == "AMÉLIORÉ" else None
        if refus:
            return refuser("« AMÉLIORÉ » à une étape sans liste d'ordres : " + refus + ".")
    elif v == "PANNE":
        if a.candidat and (RACINE / a.candidat).is_file():             # une panne n'est pas jugée, mais sa liste est comptée
            try:
                infos = {"candidat": a.candidat, "empreinte_table": _lire_liste(RACINE / a.candidat)[1], "candidat_non_juge": True}
                essais.noter(tour["etape"], f"boucle tour {tour['id']} (panne)", 1, empreinte=infos["empreinte_table"], genre="score", tour=tour["id"])
            except ValueError as e:
                print("NOTE :", e)
    else:
        refus, v, infos = _juger_candidat(a, tour, etat, v, premier)
        if refus:
            return refuser(refus)
    # --- le tour compte au moins un essai, inscrit ici si rien ne l'a été pendant le tour
    if essais.compte(tour["etape"], tour=tour["id"])["n_essais"] < 1:
        essais.noter(tour["etape"], f"boucle tour {tour['id']} ({v}, aucun essai inscrit pendant le tour)", 1, genre="score", tour=tour["id"])
    gagnants = _gagnants_du_tour(tour, etat)
    fin = _maintenant()
    tour.update({"fin": fin, "duree_s": _duree_s(tour["debut"], fin), "verdict": v, "rapport": a.rapport,
                 **{k: infos.get(k) for k in ("score_avant", "score_apres", "score_mesure", "comparaison", "candidat", "sha256_candidat",
                                              "empreinte_table", "periode", "decision_du_juge", "raison_du_juge", "mesures_du_juge", "champion_battu")},
                 "par_departage": bool(infos.get("par_departage")), "reculs": infos.get("reculs", []),
                 "reculs_acceptes": a.reculs_acceptes if v == "AMÉLIORÉ" else None,
                 "sans_candidat": a.sans_candidat if v in ECHECS and not a.candidat else None,
                 "candidat_non_juge": bool(infos.get("candidat_non_juge")), "gagnants_du_juge": gagnants,
                 "progres_refuse_par_le_chercheur": bool(gagnants) and v != "AMÉLIORÉ",
                 "essais": int(essais.compte(tour["etape"], tour=tour["id"])["n_essais"]),
                 "ignores_modifies": _ignores_modifies(tour["debut"]), "lecon": a.lecon, "idees_nees": a.idees_nees})
    if gagnants and v != "AMÉLIORÉ":
        noms = {x["empreinte"]: x.get("candidat") for x in tour.get("jugements") or []}
        print(f"NOTE : le juge a donné gagnante la liste {noms.get(gagnants[-1]) or 'd’empreinte ' + gagnants[-1][:12]}, mais le tour est fermé « {v} » : "
              f"c'est écrit dans le tour. Elle peut encore être présentée dans un autre tour.")
    garde = tour["etape"] not in ETAPES_SANS_SCORE and v in ("AMÉLIORÉ", DEPART)
    sauve = {f: f.read_bytes() if f.exists() else None for f in (JOURNAL, ETAT, essais.JOURNAL)}
    try:
        if garde:
            tour["copie_table"] = _garder_copie(infos)
            _couronner(tour, infos, champion_de_depart(etat, tour["etape"])[0])
        _inscrire_tour(tour)
        if v == "AMÉLIORÉ" and garde:
            _lever_les_marques(tour)
        if tour.get("branche"):
            _fermer_branche(tour, v)
    except (OSError, ValueError, SystemExit):        # pas de tour « AMÉLIORÉ » sans champion, ni l'inverse
        for f, octets in sauve.items():
            f.unlink(missing_ok=True) if octets is None else f.write_bytes(octets)
        raise
    if tour["ignores_modifies"]:
        print(f"NOTE : {len(tour['ignores_modifies'])} fichier(s) ignoré(s) par git ont changé pendant le tour, git ne peut pas les remettre en état : "
              + ", ".join(tour["ignores_modifies"][:8]))
    suite = f", score officiel {tour['score_avant']} → {tour['score_apres']} pb/j" if garde and v != DEPART else \
        f", score officiel de départ {tour['score_apres']} pb/j" if garde else ""
    print(f"TOUR {tour['id']} FERMÉ : {v} (durée {tour['duree_s']} s, essais comptés pendant le tour : {tour['essais']}{suite})")
    return 0


def resume(etape: int | None = None) -> dict:
    tours = lire_journal()
    clos = _clos(tours, etape)
    par_verdict = {v: sum(1 for t in clos if t["verdict"] == v) for v in VERDICTS}
    interdites = []
    for t in clos:                                   # une approche par groupe de noms quasi identiques
        memes = [x for x in clos if x["etape"] == t["etape"] and meme_nom(x["approche"], t["approche"])]
        if memes[0] is t and (sum(x["verdict"] in ECHECS for x in memes) >= MAX_ECHECS_IDENTIQUES
                              or sum(x["verdict"] == "PANNE" for x in memes) >= MAX_PANNES_IDENTIQUES):
            interdites.append(f"e{t['etape']}:{_norme(t['approche'])}")
    familles = sorted({t["famille"] for t in clos if t["verdict"] != "PANNE"})
    utiles = [t for t in clos if t["verdict"] != "PANNE"]
    derniers = utiles[-TOURS_SANS_PROGRES:]
    sans_progres = 0
    for t in reversed(utiles):
        if t["verdict"] == "AMÉLIORÉ":
            break
        sans_progres += 1
    return {
        "etape": etape, "tours_ouverts": [t["id"] for t in tours if not t.get("verdict") and (etape is None or t["etape"] == etape)],
        "tours_fermes": len(clos), "par_verdict": par_verdict, "temps_total_s": sum(t.get("duree_s", 0) for t in clos),
        "essais_comptes": compte_essais()["n_essais"], "familles": familles,
        "approches_interdites": sorted(interdites), "tours_depuis_dernier_progres": sans_progres,
        "familles_des_derniers_tours": [t["famille"] for t in derniers],
        "dernier_progres": next((t["id"] for t in reversed(utiles) if t["verdict"] == "AMÉLIORÉ"), None),
        "progres_refuses": [t["id"] for t in clos if t.get("progres_refuse_par_le_chercheur")],
        "champions": lire_etat()["champions"],
    }


def compte_essais() -> dict:
    """Nombre total d'essais (toutes étapes), variance des Sharpe journaliers enregistrés et nombre de journées des
    essais : entrées du Deflated Sharpe. Tout vient du compteur automatique (outils/essais.py) ; chaque regard sur
    la zone de contrôle compte pour un essai de plus."""
    from outils import essais, scelle
    c = essais.compte()
    regards = len(scelle.lire_registre().get("regards_controle", []))
    return {"n_essais": int(c["n_essais"] + regards), "n_tours": len(_clos(lire_journal())), "regards_controle": regards,
            "n_variantes": c["n_variantes"], "n_comparaisons": c["n_comparaisons"], "n_scores": c["n_scores"],
            "variance_sharpes": c["variance_sharpes"], "n_sharpes": c["n_sharpes"], "jours_des_essais": c["jours_des_essais"]}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    o = sp.add_parser("ouvrir")
    o.add_argument("--etape", type=int, required=True)
    o.add_argument("--idee", required=True)
    o.add_argument("--famille", required=True)
    o.add_argument("--approche", required=True)
    o.add_argument("--pari", required=True)
    o.add_argument("--abandon", required=True)
    o.add_argument("--changement", default=None, help="ce qui a changé d'important (au moins 20 caractères) si l'approche a déjà échoué")
    o.add_argument("--sans-branche", default=None, help="raison pour laquelle ce tour n'a pas de branche git (ex. mesure sans changement de code)")
    f = sp.add_parser("fermer")
    f.add_argument("--id", type=int, required=True)
    f.add_argument("--verdict", required=True)
    f.add_argument("--rapport", default=None)
    f.add_argument("--candidat", default=None, help="liste d'ordres du candidat (.parquet ou .csv) : les juges sont relancés dessus")
    f.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), default=None, help="période jugée (fin exclue)")
    f.add_argument("--periodes", default=None, help="fichier JSON de plusieurs périodes")
    f.add_argument("--lecon", required=True)
    f.add_argument("--reculs-acceptes", default=None, help="phrase qui accepte les reculs listés par le juge")
    f.add_argument("--sans-candidat", default=None, help="raison pour laquelle un échec n'a pas de liste d'ordres (étapes 2 à 8)")
    f.add_argument("--regard-controle", default=None, help="motif du regard si la période touche la zone de contrôle")
    f.add_argument("--changements-etrangers", default=None, help="à quel autre travail appartiennent les commits et les fichiers neufs apparus pendant un tour sans branche")
    f.add_argument("--idees-nees", default=None)
    f.add_argument("--premier", action="store_true", help="champion de départ de l'étape : première liste (étape 2) ou champion de l'étape précédente")
    e = sp.add_parser("etat")
    e.add_argument("--etape", type=int, default=None)
    sp.add_parser("compte")
    a = p.parse_args()
    if a.cmd == "ouvrir":
        return cmd_ouvrir(a)
    if a.cmd == "fermer":
        return cmd_fermer(a)
    if a.cmd == "etat":
        print(json.dumps(resume(a.etape), indent=1, ensure_ascii=False))
        return 0
    print(json.dumps(compte_essais(), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
