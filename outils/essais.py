"""JUGE — le compteur automatique des essais (§6 : « tous les essais sont comptés automatiquement »).

Rien n'est déclaré à la main au moment du verdict : chaque mesure laisse une ligne ici au moment où elle est faite.

  variantes     un banc d'essai vient de mesurer `n` variantes sur les journées d'évaluation (il appelle `noter`) ;
  comparaison   une liste d'ordres a été présentée au juge outils/comparer.py (inscrite par le juge lui-même) ;
  score         une liste d'ordres a été notée par la commande outils/score.py, ou présentée au juge de la comparaison
                sans pouvoir être comparée (refusée, trop courte) ;
  decision      ce que le juge de la comparaison a décidé (« candidat », « champion » ou « indeterminee », au départage
                ou non) : ce n'est pas un essai ;
  champion      un champion d'étape vient d'être couronné (la machine à boucles appelle `couronner`) : ce n'est pas un
                essai, et cela ne change aucun compte ;
  ouverture     un tour de boucle vient de s'ouvrir : empreinte de ce qui a été écrit au journal des boucles (pari, reculs
                annoncés...). La machine à boucles la compare à la fermeture, et voit quelles listes ont été notées après.

Le journal sert à trois choses :
  1. le nombre total d'essais, pour le Deflated Sharpe Ratio (outils/stats.py) et le verdict final ;
  2. le RANG de chaque comparaison dans son étape : la k-ième comparaison doit passer un seuil k × (k + 1) fois
     plus sévère que la première (outils/stats.py, « dépense du risque d'erreur ») ;
  3. le nombre de variantes parmi lesquelles un candidat a été choisi (correction de Šidák) : TOUTES les variantes et
     listes notées dans l'étape depuis son début. Rien ne le remet jamais à zéro, ni une comparaison perdue, ni un
     couronnement, même après une vraie hausse : les variantes d'un banc déjà vu restent des essais, et la deuxième
     meilleure d'un banc de bruit, présentée après le couronnement de la meilleure, passait pour un progrès 8 fois sur 30.
     Le compte repart à l'étape suivante pour une idée neuve, mais une liste DÉJÀ INSCRITE à une étape antérieure garde le
     compte de son étape d'origine, ajouté à celui de l'étape en cours (`_etapes_d_origine`, D078), même jugée entre-temps ailleurs : sans cela, les suivantes d'un banc
     de 1 000 variantes de bruit passaient pour des progrès à l'étape d'après 25 fois sur 60.

Une même liste d'ordres (même empreinte) présentée deux fois ne compte qu'une fois. L'étape va de 1 à 11 : un autre
numéro est refusé (les essais inscrits sous un numéro inventé échapperaient à la correction). Un journal illisible est
une erreur (`JournalAbime`), jamais un compte plus petit ; une ligne qui le rendrait illisible n'est pas écrite (ValueError).
À côté du journal, `temoin.json` garde sa longueur, son empreinte et son total après chaque ajout : le journal ne peut que
s'allonger. Des lignes effacées ou réécrites se voient, même remplacées par d'autres : plus rien ne s'inscrit, ne se compare ni ne se ferme avant
qu'il soit remis depuis git. Pour réunir deux journaux : ajouter les lignes neuves à la fin. Un journal d'avant cette règle n'a pas de témoin : il en
reçoit un au premier ajout ; un tour de boucle ouvert depuis l'exige. Limite : le journal et son témoin ramenés ENSEMBLE à un état plus ancien
ne se voient ici que si le total descend sous celui que la machine à boucles a lu ; la porte, elle, relit l'histoire de git.
La lecture et l'ajout se font sous un verrou : deux juges lancés en même temps ne reçoivent pas le même rang, et personne ne
lit un journal absent pendant que git change de branche.

L'étape n'est pas un numéro libre : c'est celle du tour ouvert, lue dans le journal des boucles (`etape_du_tour`). Un essai
déclaré sous une autre étape est inscrit sous la bonne (`etape_declaree` garde le numéro donné) ; sans tour ouvert, seule
l'étape du dernier tour est acceptée. Ce qui est inscrit avant le tout premier tour porte `avant_tout_tour` : dès qu'un tour
s'ouvre, ces essais comptent dans la première étape notée (2 à 8) ouverte, quel que soit le numéro donné. Un essai des
étapes 2 à 8 est refusé pendant un tour d'une étape sans liste d'ordres : il n'y serait jamais corrigé. Chaque ligne porte
l'identifiant du tour pendant lequel elle a été inscrite (`tour`), s'il n'y a pas d'ambiguïté.

    python outils/essais.py compte [--etape 3]
    python outils/essais.py variantes --etape 3
    python outils/essais.py noter --etape 3 --origine "banc des sorties" --n 24 --jours 1250
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import fcntl
import hashlib
import json
import math
import os
import statistics
import sys
import threading
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
JOURNAL = RACINE / "rapports" / "essais" / "journal.jsonl"
GENRES = ("variantes", "comparaison", "score")
REPERES = ("decision", "champion", "ouverture")      # lignes qui ne sont pas des essais
DECISIONS = ("candidat", "champion", "indeterminee")
ETAPES = range(1, 12)
ETAPES_NOTEES = range(2, 9)                          # celles où des listes d'ordres sont comparées
SHARPE_EGAL = 1e-6                                   # deux listes au même Sharpe journalier, à ceci près, sur autant de journées : la même stratégie
SHARPE_DE_BANC = 1e-10                               # pareil, mais face à tous les Sharpe d'un banc : à 1e-6, un candidat neuf en croiserait un par hasard
N_MAX = 1_000_000_000                                # au-delà, un nombre d'essais, un rang ou une durée est une faute


class JournalAbime(ValueError):
    """Le journal des essais ne peut pas être lu en entier : aucun compte n'est rendu."""


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _entier(x, mini: int) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and mini <= x <= N_MAX


def _texte(x) -> bool:
    return isinstance(x, str) and bool(x)


def _fini(x) -> bool:
    try:
        return isinstance(x, (int, float)) and math.isfinite(x)
    except OverflowError:                            # un entier de 400 chiffres
        return False


def _defaut(x) -> str | None:
    """Ce qui rend une ligne du journal inutilisable (None si elle est bonne)."""
    if not isinstance(x, dict):
        return "ce n'est pas un objet"
    genre = x.get("genre")
    if not isinstance(genre, str) or genre not in (*GENRES, *REPERES):
        return f"genre inconnu {genre!r}"
    if not _entier(x.get("etape"), 1) or x["etape"] not in ETAPES:
        return f"étape invalide {x.get('etape')!r}"
    if genre in GENRES and not _entier(x.get("n"), 1):
        return f"nombre d'essais invalide {str(x.get('n'))[:30]}"
    if genre == "comparaison" and not (_entier(x.get("rang"), 1) and _entier(x.get("variantes"), 1)):
        return "rang ou nombre de variantes absent"
    if genre == "comparaison" and any(k in x for k in ("etapes_d_origine", "variantes_d_origine", "comparaisons_d_origine")):
        origine = x.get("etapes_d_origine")
        if not (isinstance(origine, list) and origine and all(_entier(e, 1) and e < x["etape"] for e in origine)
                and _entier(x.get("variantes_d_origine"), 0) and x["variantes_d_origine"] <= x["variantes"]
                and _entier(x.get("comparaisons_d_origine"), 0) and x["comparaisons_d_origine"] < x["rang"]):
            return "étapes d'origine illisibles"
    if not (x.get("empreinte") is None or _texte(x["empreinte"])) or (genre in ("comparaison", *REPERES) and not x.get("empreinte")):
        return "empreinte illisible (un texte est attendu)"
    if genre in ("comparaison", "decision") and not _texte(x.get("champion")):
        return "empreinte du champion illisible (un texte est attendu)"
    if genre == "decision" and x.get("decision") not in DECISIONS:
        return f"décision inconnue {x.get('decision')!r}"
    if genre == "ouverture" and not _entier(x.get("tour"), 1):
        return "tour de l'ouverture absent"
    if not isinstance(x.get("sharpes") or [], list) or not all(_fini(v) for v in x.get("sharpes") or []):
        return "liste des Sharpe illisible"
    if x.get("jours") is not None and not _entier(x["jours"], 1):
        return f"nombre de journées invalide {str(x['jours'])[:30]}"
    if x.get("tour") is not None and not _entier(x["tour"], 1):
        return f"tour invalide {str(x['tour'])[:30]}"
    if not isinstance(x.get("avant_tout_tour", True), bool):
        return "marque « avant_tout_tour » illisible"
    return None


def lire() -> list[dict]:
    """Toutes les lignes du journal. Une seule ligne illisible → JournalAbime : on ne compte jamais à moitié."""
    try:
        with _verrou(lecture=True):
            if not JOURNAL.exists():
                return []
            textes = JOURNAL.read_text(encoding="utf-8").split("\n")    # pas splitlines : il coupe aussi sur des signes permis dans un texte
    except (OSError, UnicodeDecodeError) as e:
        raise JournalAbime(f"journal des essais illisible ({JOURNAL.name}) : {e}") from None
    lignes = []
    for i, texte in enumerate(textes, start=1):
        if not texte.strip():
            continue
        try:
            x = json.loads(texte)
        except (ValueError, RecursionError):
            raise JournalAbime(f"journal des essais abîmé, ligne {i} : ce n'est pas du JSON ; le remettre depuis git") from None
        defaut = _defaut(x)
        if defaut:
            raise JournalAbime(f"journal des essais abîmé, ligne {i} : {defaut} ; le remettre depuis git")
        lignes.append(x)
    return lignes


def etape_valide(etape) -> int:
    """Numéro d'étape, de 1 à 11 ; ValueError sinon."""
    try:
        e = int(etape)
        if isinstance(etape, bool) or e != float(etape) or e not in ETAPES:
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"étape {etape!r} refusée : un numéro de 1 à 11 est exigé") from None
    return e


def _tours() -> list[dict]:
    """Les tours du journal des boucles ; ValueError s'il ne peut pas être lu (l'étape d'un essai en dépend)."""
    from outils import boucle
    try:
        tours = boucle.lire_journal()
    except (OSError, ValueError, RecursionError) as e:
        raise ValueError(f"journal des boucles illisible : {e}") from None
    for i, t in enumerate(tours, start=1):
        if not isinstance(t, dict) or not _entier(t.get("id"), 1) or not _entier(t.get("etape"), 1) or t["etape"] not in ETAPES:
            raise ValueError(f"journal des boucles abîmé, tour n° {i} : identifiant ou étape illisible ; le remettre depuis git")
    return tours


def etape_du_tour(etape, tour: int | None = None, candidat: str | None = None, champion: str | None = None) -> tuple[int, int | None]:
    """(étape, identifiant du tour) sous lesquels un essai s'inscrit, d'après le journal des boucles ; ValueError si aucun
    tour ne correspond. `tour` : le tour déjà connu (la machine à boucles le donne). `candidat` seul : une liste déjà notée
    sous l'étape déclarée y reste ; `candidat` et `champion` : une comparaison déjà faite y reste (la porte peut la refaire
    plus tard), mais une liste seulement notée se compare sous l'étape du tour ouvert."""
    etape = etape_valide(etape)
    tours = _tours()
    ouverts = [t for t in tours if not t.get("verdict")]
    if tour is not None:
        ouverts = [t for t in ouverts if t["id"] == tour]
        if not ouverts:
            raise ValueError(f"le tour {tour} n'est pas ouvert : aucun essai ne peut lui être rattaché")
    if not tours:
        return etape, None
    if tour is None and candidat and any(
            x.get("empreinte") == candidat and (x.get("champion") == champion if champion else x["genre"] == "score")
            for x in _de_l_etape(lire(), etape)):
        return etape, None
    if not ouverts:
        if etape != tours[-1]["etape"]:
            raise ValueError(f"étape {etape} refusée : aucun tour n'y est ouvert (dernier tour : étape {tours[-1]['etape']}) ; "
                             f"ouvrir un tour avant l'essai (outils/boucle.py ouvrir)")
        return etape, None
    etapes = sorted({t["etape"] for t in ouverts})
    if len(etapes) > 1:                              # la machine à boucles ne l'ouvre pas ; un journal réuni à la main peut le porter
        raise ValueError(f"étape {etape} refusée : des tours sont ouverts à des étapes différentes ({etapes}) ; n'en garder qu'une")
    if etape in ETAPES_NOTEES and etapes[0] not in ETAPES_NOTEES:
        raise ValueError(f"étape {etape} refusée : le tour ouvert est à l'étape {etapes[0]}, où aucune liste d'ordres n'est comparée ; "
                         f"ouvrir un tour de l'étape {etape} avant l'essai")
    return int(etapes[0]), int(ouverts[0]["id"]) if len(ouverts) == 1 else None


def _de_l_etape(lignes: list[dict], etape: int) -> list[dict]:
    """Lignes qui comptent dans une étape. Ce qui a été inscrit avant tout tour appartient à la première étape notée ouverte :
    un banc noté d'avance sous un autre numéro ne sort pas de la correction du nombre de variantes."""
    premiere = None
    if any(x.get("avant_tout_tour") for x in lignes):
        premiere = next((t["etape"] for t in _tours() if t["etape"] in ETAPES_NOTEES), None)
    return [x for x in lignes if (premiere if premiere and x.get("avant_tout_tour") else x["etape"]) == etape]


def _marque_libre() -> dict:
    """À ajouter à une ligne inscrite alors qu'aucun tour n'a encore été ouvert."""
    return {} if _tours() else {"avant_tout_tour": True}


_FIL = threading.RLock()                             # un seul fil du programme à la fois
_TENU = {"fois": 0}                                  # combien de fois ce programme tient le verrou


@contextlib.contextmanager
def _verrou(lecture: bool = False):
    """Un seul programme à la fois, de la lecture à l'ajout. Les lecteurs le prennent aussi (`lecture` : rien n'est créé) : sans
    lui, ils verraient un journal vide pendant que git change de branche. Le verrou porte sur le dossier rapports/ (celui du journal peut être
    retiré puis refait par git quand un tour change de branche) : aucun fichier de plus, et il tombe tout seul si le processus
    s'arrête. Il peut être repris par celui qui le tient. La machine à boucles, qui a son propre verrou, prend toujours le sien
    avant celui-ci ; pour seulement lire son journal, elle ne prend que celui-ci."""
    with _FIL:
        f = None
        if not _TENU["fois"]:
            if not lecture:
                JOURNAL.parent.mkdir(parents=True, exist_ok=True)
            if JOURNAL.parent.parent.is_dir():
                f = os.open(JOURNAL.parent.parent, os.O_RDONLY)
        try:
            if f is not None:
                fcntl.flock(f, fcntl.LOCK_EX)
            _TENU["fois"] += 1
            try:
                yield
            finally:
                _TENU["fois"] -= 1
        finally:
            if f is not None:
                os.close(f)


def remplacer(chemin: Path, octets: bytes) -> None:
    """Écrit un fichier en entier ou pas du tout : un autre programme lit l'ancien contenu ou le nouveau, jamais une moitié."""
    neuf = chemin.with_name(f"{chemin.name}.{os.getpid()}.tmp")
    try:
        neuf.write_bytes(octets)
        os.replace(neuf, chemin)
    finally:
        neuf.unlink(missing_ok=True)


def temoin() -> Path:
    """Le fichier qui garde la longueur et l'empreinte du journal, à côté de lui."""
    return JOURNAL.with_name("temoin.json")


def _contenu() -> bytes:
    return JOURNAL.read_bytes().rstrip(b"\n") if JOURNAL.exists() else b""


def _garder_temoin() -> None:
    octets = _contenu()
    remplacer(temoin(), json.dumps({"octets": len(octets), "sha256": hashlib.sha256(octets).hexdigest(), "quand": _maintenant()}).encode("utf-8"))


def _exiger_temoin(tour_neuf: int | None = None) -> None:
    """JournalAbime si le journal ne commence plus par ce qu'il contenait au dernier ajout, ou si son témoin a disparu. `tour_neuf` : le
    tour qui s'ouvre, dont l'ouverture va s'inscrire."""
    if not temoin().exists():
        if any(t.get("temoin_des_essais") and t["id"] != tour_neuf for t in _tours()):
            raise JournalAbime(f"le témoin du journal des essais ({temoin().name}) a disparu ; remettre le dossier depuis git")
        return
    try:
        garde = json.loads(temoin().read_text(encoding="utf-8"))
        n, sha = int(garde["octets"]), str(garde["sha256"])
    except (OSError, ValueError, KeyError, TypeError, RecursionError, OverflowError) as e:
        raise JournalAbime(f"témoin du journal des essais illisible ({type(e).__name__}) ; remettre le dossier depuis git") from None
    octets = _contenu()
    if n < 0 or hashlib.sha256(octets[:n]).hexdigest() != sha or octets[n:n + 1] not in (b"", b"\n"):
        raise JournalAbime("journal des essais changé : des lignes déjà inscrites ont été effacées ou réécrites ; le remettre depuis git")


def _ajouter(ligne: dict) -> None:
    """Ajoute une ligne, relue comme `lire` la relira : ce qui rendrait le journal illisible n'est jamais écrit, et rien ne s'ajoute à un
    journal qui a perdu des lignes."""
    defaut = _defaut(ligne)
    if defaut:
        raise ValueError(f"essai non inscrit : {defaut}")
    _exiger_temoin(ligne["tour"] if ligne["genre"] == "ouverture" else None)
    octets = (json.dumps(ligne, ensure_ascii=False) + "\n").encode("utf-8")
    with open(JOURNAL, "ab+") as f:
        if f.seek(0, os.SEEK_END):
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":                   # dernière ligne sans fin de ligne : ne pas s'y coller
                octets = b"\n" + octets
        f.write(octets)
    _garder_temoin()


def _duree(jours) -> int | None:
    """Nombre de journées entier (None s'il n'est pas donné) ; ValueError sinon."""
    if jours is None:
        return None
    try:
        n = int(jours)
        if isinstance(jours, bool) or n != jours or not _entier(n, 1):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"nombre de journées {str(jours)[:30]} refusé : un entier d'au moins 1 est attendu") from None
    return n


def _sharpes(sharpes) -> list[float]:
    if sharpes is None:
        return []
    try:
        vals = [float(sharpes)]
    except (TypeError, ValueError, OverflowError):
        try:
            vals = [float(x) for x in sharpes]
        except (TypeError, ValueError, OverflowError):
            raise ValueError("Sharpe des essais illisibles : un nombre ou une liste de nombres est attendu") from None
    return [x for x in vals if math.isfinite(x)]


def noter(etape: int, origine: str, n: int = 1, sharpes=None, jours: int | None = None, empreinte: str | None = None,
          genre: str = "variantes", tour: int | None = None) -> dict:
    """Inscrit `n` essais faits pendant l'étape `etape`. `sharpes` : Sharpe journalier de chaque variante (facultatif) ;
    `jours` : nombre de journées sur lesquelles elles ont été mesurées ; `tour` : tour de boucle (lu dans le journal des
    boucles s'il n'est pas donné). Renvoie la ligne inscrite (ou déjà présente)."""
    if genre not in GENRES:
        raise ValueError(f"genre inconnu : {genre}")
    declaree = etape_valide(etape)
    try:
        entier = int(n)
    except (TypeError, ValueError, OverflowError):
        entier = 0
    if not _entier(entier, 1) or not str(origine).strip():
        raise ValueError(f"essais.noter : n entre 1 et {N_MAX} et origine écrite sont exigés")
    ligne = {"quand": _maintenant(), "etape": declaree, "genre": genre, "origine": str(origine), "n": entier,
             "empreinte": empreinte, "sharpes": _sharpes(sharpes), "jours": _duree(jours), "tour": None}
    defaut = _defaut(ligne)
    if defaut:
        raise ValueError(f"essai non inscrit : {defaut}")
    with _verrou():
        lignes = lire()                              # lu même sans empreinte : on n'ajoute rien à un journal abîmé
        etape, tour = etape_du_tour(declaree, tour, candidat=empreinte if genre == "score" else None)
        if empreinte:
            for x in _de_l_etape(lignes, etape):
                if x["genre"] == genre and x.get("empreinte") == empreinte and x["n"] >= entier:
                    return x
        ligne.update({"etape": etape, "tour": tour, **({"etape_declaree": declaree} if declaree != etape else {}), **_marque_libre()})
        _ajouter(ligne)
    return ligne


def _variantes(lignes: list[dict], genres=("variantes", "score")) -> int:
    """Nombre de variantes distinctes : somme des `n`, une même empreinte n'étant comptée qu'une fois."""
    vues, total = set(), 0
    for x in lignes:
        if x["genre"] not in genres:
            continue
        e = x.get("empreinte")
        total += x["n"] - (1 if e and e in vues else 0)
        if e:
            vues.add(e)
    return total


def total_inscrit() -> int:
    """Nombre d'essais écrits dans tout le journal, doublons compris : il ne peut que monter. La machine à boucles le garde dans chaque
    tour ; un journal effacé ou raccourci se voit alors tout de suite (`exiger_rien_perdu`)."""
    return sum(x["n"] for x in lire() if x["genre"] in GENRES)


def exiger_rien_perdu() -> int:
    """Le compte lu maintenant, ou JournalAbime si des lignes ont été effacées ou réécrites depuis le dernier ajout (`_exiger_temoin`), ou
    s'il est plus petit que le dernier compte gardé par la machine à boucles."""
    with _verrou(lecture=True):
        _exiger_temoin()
    lu, garde = total_inscrit(), max((t["nb_essais_lus"] for t in _tours() if _entier(t.get("nb_essais_lus"), 0)), default=0)
    if lu < garde:
        raise JournalAbime(f"journal des essais raccourci : {lu} essais lus, la machine à boucles en avait lu {garde} ; le remettre depuis git")
    return lu


def nombre_variantes(etape: int) -> int:
    """Nombre de variantes essayées dans une étape, depuis son début (0 si rien n'est inscrit) : variantes des bancs, listes
    notées et listes comparées (empreintes distinctes). C'est le nombre N de « la meilleure de N » pour le témoin et la
    porte. Un couronnement ne le fait pas repartir de zéro."""
    return _variantes(_de_l_etape(lire(), etape_valide(etape)), GENRES)


def la_meme_liste(x: dict, empreinte: str, sharpe: float | None, jours: int | None) -> bool:
    """Cette ligne du compteur porte-t-elle sur cette liste (même empreinte), ou sur la même stratégie à peine réécrite (même
    Sharpe journalier sur autant de journées, la ligne n'en portant qu'un) ?"""
    vus = x.get("sharpes") or []
    return x["genre"] in GENRES and (x.get("empreinte") == empreinte or (
        x["genre"] != "variantes" and sharpe is not None and len(vus) == 1 and abs(vus[0] - sharpe) <= SHARPE_EGAL and x.get("jours") == jours))


def dans_le_banc(x: dict, sharpe: float | None, jours: int | None) -> bool:
    """Un des Sharpe de cette ligne est-il celui de la liste, recalculé sur autant de journées ? Mesuré : le même calcul refait
    diffère de moins de 1e-12 ; un candidat neuf croise par hasard un banc de 50 000 Sharpe moins d'une fois sur 10 000."""
    return (x["genre"] in GENRES and sharpe is not None and jours is not None and x.get("jours") == jours
            and any(abs(v - sharpe) <= SHARPE_DE_BANC for v in x.get("sharpes") or []))


def variantes_d_origine(etape: int, empreinte: str, sharpe: float | None = None, jours: int | None = None) -> int:
    """Variantes des étapes d'avant où cette liste a déjà été inscrite : à ajouter à celles de l'étape quand on juge un champion venu
    d'une étape antérieure (il a été choisi parmi elles aussi). Au moins ce que dit sa ligne « comparaison » du journal."""
    etape, lignes = etape_valide(etape), lire()
    calcule = sum(_variantes(_de_l_etape(lignes, e), GENRES) for e in _etapes_d_origine(lignes, etape, empreinte, sharpe, _duree(jours)))
    ecrites = [x.get("variantes_d_origine", 0) for x in _de_l_etape(lignes, etape) if x["genre"] == "comparaison" and x.get("empreinte") == empreinte]
    return max([calcule, *ecrites])


def _etapes_d_origine(lignes: list[dict], etape: int, empreinte: str, sharpe: float | None, jours: int | None) -> list[int]:
    """Étapes antérieures à `etape` où cette liste a déjà été inscrite, seule ou dans un banc (D078). `lignes` : tout le journal.

    La trace est suivie de proche en proche : quand une ligne, même de l'étape en cours, porte sur cette liste seule, on cherche aussi
    avec l'empreinte, le Sharpe et la durée de cette ligne. Une liste d'un banc, jugée puis rejugée sur une autre période, garde ainsi son banc.

    Ce qui n'est pas reconnu : face à un banc, une liste dont un seul ordre change de gain (une liste notée ou comparée seule l'est
    encore jusqu'à un millionième d'écart de Sharpe) ; une liste d'un banc inscrit sans ses Sharpe, sans leur nombre de journées ni son
    empreinte ; une liste d'un banc jugée pour la première fois sur une autre période. Et une idée neuve peut être prise à tort pour une
    liste de banc si tous ses trades gagnent ou perdent exactement la même part du prix : son Sharpe ne dépend que du nombre de gagnants."""
    par_etape = {e: _de_l_etape(lignes, e) for e in range(1, etape + 1)}
    trouvees, vues, a_voir = set(), set(), [(empreinte, sharpe, jours)]
    while a_voir:
        qui = a_voir.pop()
        if qui in vues:
            continue
        vues.add(qui)
        for e, inscrites in par_etape.items():
            for x in inscrites:
                seule = la_meme_liste(x, *qui)
                if seule or dans_le_banc(x, *qui[1:]):
                    trouvees.add(e)
                if seule and len(x.get("sharpes") or []) == 1:
                    a_voir.append((x.get("empreinte") or empreinte, x["sharpes"][0], x.get("jours")))      # jamais « sans empreinte » : ce serait tous les bancs
    return sorted(trouvees - {etape})


def _nombre_comparaisons(lignes: list[dict]) -> int:
    """Nombre de comparaisons d'une étape, d'après leurs rangs ; ce qu'un rang doit à une étape d'origine n'y est pas compté."""
    rangs = [x["rang"] - x.get("comparaisons_d_origine", 0) for x in lignes if x["genre"] == "comparaison"]
    return max([len(rangs), *rangs])


def enregistrer_comparaison(etape: int, empreinte_candidat: str, empreinte_champion: str, sharpe=None,
                            jours: int | None = None, origine: str = "outils/comparer.py", tour: int | None = None) -> dict:
    """Inscrit une comparaison candidat / champion et renvoie son rang dans l'étape et le nombre de variantes
    parmi lesquelles le candidat a été choisi. La même paire présentée de nouveau retrouve son rang d'origine. Un candidat déjà
    inscrit à une étape antérieure porte en plus les variantes et les comparaisons de toute cette étape : la ligne le dit
    (`etapes_d_origine`, `variantes_d_origine`, `comparaisons_d_origine`). Une liste neuve n'en paie rien, même après lui."""
    declaree = etape_valide(etape)
    if not _texte(empreinte_candidat) or not _texte(empreinte_champion):
        raise ValueError("essais.enregistrer_comparaison : empreintes exigées")
    sharpes, jours = _sharpes(sharpe), _duree(jours)
    with _verrou():
        return _inscrire_comparaison(declaree, empreinte_candidat, empreinte_champion, sharpes, jours, origine, tour)


def _inscrire_comparaison(declaree: int, empreinte_candidat: str, empreinte_champion: str, sharpes: list[float], jours: int | None,
                          origine: str, tour: int | None) -> dict:
    """La suite de `enregistrer_comparaison`, sous le verrou."""
    etape, tour = etape_du_tour(declaree, tour, candidat=empreinte_candidat, champion=empreinte_champion)
    toutes = lire()
    lignes = _de_l_etape(toutes, etape)
    for x in lignes:
        if x["genre"] == "comparaison" and x.get("empreinte") == empreinte_candidat and x.get("champion") == empreinte_champion:
            return {"rang": x["rang"], "variantes": x["variantes"], "deja_vue": True}
    rang, variantes, trace = 1 + _nombre_comparaisons(lignes), _variantes(lignes), {}      # toute l'étape, couronnements compris
    etapes = _etapes_d_origine(toutes, etape, empreinte_candidat, sharpes[0] if len(sharpes) == 1 else None, jours)
    if etapes:
        avant = [_de_l_etape(toutes, e) for e in etapes]
        trace = {"etapes_d_origine": etapes, "variantes_d_origine": sum(_variantes(x) for x in avant),
                 "comparaisons_d_origine": sum(_nombre_comparaisons(x) for x in avant)}
        rang, variantes = rang + trace["comparaisons_d_origine"], variantes + trace["variantes_d_origine"]
    variantes = max(1, variantes)
    _ajouter({"quand": _maintenant(), "etape": etape, "genre": "comparaison", "origine": origine, "n": 1,
              "empreinte": empreinte_candidat, "champion": empreinte_champion, "rang": rang, "variantes": variantes,
              "sharpes": sharpes, "jours": jours, "tour": tour, **trace,
              **({"etape_declaree": declaree} if declaree != etape else {}), **_marque_libre()})
    return {"rang": rang, "variantes": variantes, "deja_vue": False}


def inscrire_decision(etape: int, empreinte_candidat: str, empreinte_champion: str, decision: str, par_departage: bool = False,
                      tour: int | None = None) -> None:
    """Écrit par outils/comparer.py : ce que le juge a décidé d'une comparaison déjà inscrite, et pendant quel tour. Rien n'est
    ajouté si la dernière décision inscrite pour cette paire est la même. Ce n'est pas un essai : aucun compte ne change."""
    etape, paire = etape_valide(etape), (empreinte_candidat, empreinte_champion)
    with _verrou():
        lignes = [x for x in _de_l_etape(lire(), etape) if (x.get("empreinte"), x.get("champion")) == paire]
        if not any(x["genre"] == "comparaison" for x in lignes):
            raise ValueError("essais.inscrire_decision : cette comparaison n'est pas inscrite dans l'étape")
        ligne = {"quand": _maintenant(), "etape": etape, "genre": "decision", "empreinte": empreinte_candidat, "champion": empreinte_champion,
                 "decision": decision, "par_departage": bool(par_departage), "tour": tour}
        deja = [x for x in lignes if x["genre"] == "decision"]
        if not deja or any(deja[-1].get(k) != ligne[k] for k in ("decision", "par_departage")):
            _ajouter(ligne)


def gagnants(etape: int, empreinte_champion: str, tour: int) -> list[str]:
    """Empreintes des listes que le juge de la comparaison a données gagnantes contre ce champion, pendant ce tour ou hors de
    tout tour : la machine à boucles s'en sert pour voir un gagnant que personne ne lui a présenté."""
    derniere = {x["empreinte"]: x for x in lire() if x["genre"] == "decision" and x["etape"] == etape and x["champion"] == empreinte_champion}
    return [e for e, x in derniere.items() if x["decision"] == "candidat" and x.get("tour") in (tour, None)]


def inscrire_ouverture(etape: int, tour: int, empreinte: str) -> None:
    """Repère écrit par la machine à boucles à l'ouverture d'un tour : empreinte de ce que le tour annonce. Une seule par tour :
    après coup, personne n'en écrit une autre par cette fonction."""
    with _verrou():
        if any(x["genre"] == "ouverture" and x["tour"] == tour for x in lire()):
            raise ValueError(f"l'ouverture du tour {tour} est déjà inscrite")
        _ajouter({"quand": _maintenant(), "etape": etape_valide(etape), "genre": "ouverture", "empreinte": empreinte, "tour": tour})


def couronner(etape: int, empreinte: str, par_departage: bool = False) -> dict:
    """Repère écrit par la machine à boucles quand une liste d'ordres devient le champion de l'étape. Ce n'est pas un essai :
    aucun compte ne change, et le nombre de variantes de l'étape ne repart pas de zéro. Rend la ligne écrite."""
    etape = etape_valide(etape)
    if not _texte(empreinte):
        raise ValueError("essais.couronner : empreinte du champion exigée")
    with _verrou():
        lire()                                       # on n'ajoute rien à un journal abîmé
        ligne = {"quand": _maintenant(), "etape": etape, "genre": "champion", "empreinte": empreinte, "par_departage": bool(par_departage)}
        _ajouter(ligne)
    return ligne


def retirer_couronnement(ligne: dict) -> None:
    """Défait un couronnement qui n'a pas pu aller au bout (fusion git ratée) : enlève cette ligne-là, et elle seule. Ce
    qu'un autre programme a écrit entre-temps reste."""
    if ligne.get("genre") != "champion":
        raise ValueError("essais.retirer_couronnement : seul un repère de champion peut être retiré, jamais un essai")
    texte = json.dumps(ligne, ensure_ascii=False)
    with _verrou():
        _exiger_temoin()
        lignes = JOURNAL.read_text(encoding="utf-8").split("\n") if JOURNAL.exists() else []
        if texte in lignes:
            del lignes[len(lignes) - 1 - lignes[::-1].index(texte)]
            remplacer(JOURNAL, "\n".join(lignes).encode("utf-8"))
            _garder_temoin()


def compte(etape: int | None = None, depuis: str | None = None, tour: int | None = None) -> dict:
    """Nombre total d'essais, variance des Sharpe journaliers enregistrés, nombre de journées des essais.
    Toutes les comparaisons comptent, même celles d'un candidat venu d'un banc déjà inscrit (compter une fois de trop
    est prudent). `depuis` : ne compter que les lignes inscrites à partir de cet instant (AAAA-MM-JJTHH:MM:SSZ) ;
    `tour` : que celles inscrites pendant ce tour de boucle."""
    etape = None if etape is None else etape_valide(etape)
    lignes = lire() if etape is None else _de_l_etape(lire(), etape)
    lignes = [x for x in lignes if (depuis is None or str(x.get("quand", "")) >= depuis) and (tour is None or x.get("tour") == tour)]
    n_variantes = _variantes(lignes, ("variantes",))
    comparaisons = [x for x in lignes if x["genre"] == "comparaison"]
    # une liste notée puis comparée ne compte qu'une fois, sauf dans deux tours différents : tout tour compte au moins un essai
    vus = {(x.get("empreinte"), t) for x in comparaisons for t in (x.get("tour"), None)}
    n_scores = _variantes([x for x in lignes if x.get("empreinte") is None or (x.get("empreinte"), x.get("tour")) not in vus], ("score",))
    sh = [s for x in lignes for s in x.get("sharpes") or []]
    jours = [x["jours"] for x in lignes if x.get("jours")]
    return {"n_essais": int(n_variantes + len(comparaisons) + n_scores), "n_variantes": int(n_variantes),
            "n_comparaisons": len(comparaisons), "n_scores": int(n_scores),
            "variance_sharpes": float(statistics.variance(sh)) if len(sh) >= 3 else None, "n_sharpes": len(sh),
            "jours_des_essais": int(statistics.median(jours)) if jours else None}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("compte")
    c.add_argument("--etape", type=int, default=None)
    v = sp.add_parser("variantes")
    v.add_argument("--etape", type=int, required=True)
    n = sp.add_parser("noter")
    n.add_argument("--etape", type=int, required=True)
    n.add_argument("--origine", required=True)
    n.add_argument("--n", type=int, required=True)
    n.add_argument("--jours", type=int, default=None)
    a = p.parse_args()
    try:
        if a.cmd == "noter":
            print(json.dumps(noter(a.etape, a.origine, a.n, jours=a.jours), ensure_ascii=False))
        elif a.cmd == "variantes":
            print(json.dumps({"etape": a.etape, "variantes": nombre_variantes(a.etape)}, ensure_ascii=False))
        else:
            print(json.dumps(compte(a.etape), indent=1, ensure_ascii=False))
    except ValueError as e:                          # étape refusée, journal abîmé
        print("REFUS :", e)
        return 4
    return 0


if __name__ == "__main__":
    # Lancé comme un script, ce fichier serait chargé deux fois (ici, puis par la machine à boucles sous le nom
    # outils.essais) : deux copies du verrou, et la seconde attendrait la première sans fin. On passe la main à la copie
    # que tout le monde charge.
    from outils import essais as _le_module
    sys.exit(_le_module.main())
