"""JUGE — le compteur automatique des essais (§6 : « tous les essais sont comptés automatiquement »).

Rien n'est déclaré à la main au moment du verdict : chaque mesure laisse une ligne ici au moment où elle est faite.

  variantes     un banc d'essai vient de mesurer `n` variantes sur les journées d'évaluation (il appelle `noter`) ;
  comparaison   une liste d'ordres a été présentée au juge outils/comparer.py (inscrite par le juge lui-même) ;
  score         une liste d'ordres a été notée par la commande outils/score.py, ou présentée au juge de la comparaison
                sans pouvoir être comparée (refusée, trop courte) ;
  champion      un champion d'étape vient d'être couronné (la machine à boucles appelle `couronner`) : ce n'est pas un
                essai, mais un repère pour le point 3.

Le journal sert à trois choses :
  1. le nombre total d'essais, pour le Deflated Sharpe Ratio (outils/stats.py) et le verdict final ;
  2. le RANG de chaque comparaison dans son étape : la k-ième comparaison doit passer un seuil k × (k + 1) fois
     plus sévère que la première (outils/stats.py, « dépense du risque d'erreur ») ;
  3. le nombre de variantes parmi lesquelles un candidat a été choisi (correction de Šidák) : TOUTES les variantes et
     listes notées dans l'étape depuis le dernier champion couronné par une vraie hausse du score, ou depuis le début
     de l'étape. Une comparaison perdue ne remet rien à zéro : sinon il suffirait de présenter un mauvais candidat,
     puis le meilleur du banc. Un premier champion ou une victoire au départage ne remettent rien à zéro non plus :
     aucun des deux n'a passé le seuil corrigé. (Après une vraie hausse, l'oubli est sans danger : la nouvelle
     référence a dépassé le seuil corrigé de toutes les variantes, le bruit du même banc ne peut plus la battre.)

Une même liste d'ordres (même empreinte) présentée deux fois ne compte qu'une fois. L'étape va de 1 à 11 : un autre
numéro est refusé (les essais inscrits sous un numéro inventé échapperaient à la correction). Un journal illisible est
une erreur (`JournalAbime`), jamais un compte plus petit.

L'étape n'est pas un numéro libre : c'est celle du tour ouvert, lue dans le journal des boucles (`etape_du_tour`). Un essai
déclaré sous une autre étape est inscrit sous la bonne (`etape_declaree` garde le numéro donné) ; sans tour ouvert, seule
l'étape du dernier tour est acceptée. Tant que le journal des boucles est vide, le numéro donné est gardé. Chaque ligne
porte l'identifiant du tour pendant lequel elle a été inscrite (`tour`), s'il n'y a pas d'ambiguïté.

    python outils/essais.py compte [--etape 3]
    python outils/essais.py variantes --etape 3
    python outils/essais.py noter --etape 3 --origine "banc des sorties" --n 24 --jours 1250
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import statistics
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
JOURNAL = RACINE / "rapports" / "essais" / "journal.jsonl"
GENRES = ("variantes", "comparaison", "score")
ETAPES = range(1, 12)


class JournalAbime(ValueError):
    """Le journal des essais ne peut pas être lu en entier : aucun compte n'est rendu."""


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _entier(x, mini: int) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x >= mini


def _defaut(x) -> str | None:
    """Ce qui rend une ligne du journal inutilisable (None si elle est bonne)."""
    if not isinstance(x, dict):
        return "ce n'est pas un objet"
    if x.get("genre") not in (*GENRES, "champion"):
        return f"genre inconnu {x.get('genre')!r}"
    if not _entier(x.get("etape"), 1) or x["etape"] not in ETAPES:
        return f"étape invalide {x.get('etape')!r}"
    if x["genre"] != "champion" and not _entier(x.get("n"), 1):
        return f"nombre d'essais invalide {x.get('n')!r}"
    if x["genre"] == "comparaison" and not (_entier(x.get("rang"), 1) and _entier(x.get("variantes"), 1)):
        return "rang ou nombre de variantes absent"
    if not isinstance(x.get("sharpes") or [], list) or not all(isinstance(s, (int, float)) and math.isfinite(s) for s in x.get("sharpes") or []):
        return "liste des Sharpe illisible"
    if x.get("jours") is not None and not _entier(x["jours"], 1):
        return f"nombre de journées invalide {x['jours']!r}"
    return None


def lire() -> list[dict]:
    """Toutes les lignes du journal. Une seule ligne illisible → JournalAbime : on ne compte jamais à moitié."""
    if not JOURNAL.exists():
        return []
    try:
        textes = JOURNAL.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        raise JournalAbime(f"journal des essais illisible ({JOURNAL.name}) : {e}") from None
    lignes = []
    for i, texte in enumerate(textes, start=1):
        if not texte.strip():
            continue
        try:
            x = json.loads(texte)
        except ValueError:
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


def etape_du_tour(etape, tour: int | None = None, candidat: str | None = None, champion: str | None = None) -> tuple[int, int | None]:
    """(étape, identifiant du tour) sous lesquels un essai s'inscrit, d'après le journal des boucles ; ValueError si aucun
    tour ne correspond. `tour` : le tour déjà connu (la machine à boucles le donne). `candidat`, `champion` : une liste ou
    une comparaison déjà inscrite sous l'étape déclarée y reste (la porte peut refaire une comparaison plus tard)."""
    from outils import boucle
    etape = etape_valide(etape)
    tours = boucle.lire_journal()
    ouverts = [t for t in tours if not t.get("verdict")]
    if tour is not None:
        ouverts = [t for t in ouverts if t["id"] == tour]
        if not ouverts:
            raise ValueError(f"le tour {tour} n'est pas ouvert : aucun essai ne peut lui être rattaché")
    if not tours:
        return etape, None
    if tour is None and candidat and any(
            x["etape"] == etape and x.get("empreinte") == candidat and (x["genre"] == "score" or (champion and x.get("champion") == champion))
            for x in lire()):
        return etape, None
    if not ouverts:
        if etape != tours[-1]["etape"]:
            raise ValueError(f"étape {etape} refusée : aucun tour n'y est ouvert (dernier tour : étape {tours[-1]['etape']}) ; "
                             f"ouvrir un tour avant l'essai (outils/boucle.py ouvrir)")
        return etape, None
    memes = [t for t in ouverts if t["etape"] == etape]
    if not memes:
        if len({t["etape"] for t in ouverts}) > 1:
            raise ValueError(f"étape {etape} refusée : les tours ouverts sont aux étapes {sorted({t['etape'] for t in ouverts})}")
        memes = ouverts
    return int(memes[0]["etape"]), int(memes[0]["id"]) if len(memes) == 1 else None


def _ajouter(ligne: dict) -> None:
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def _sharpes(sharpes) -> list[float]:
    if sharpes is None:
        return []
    try:
        vals = [float(sharpes)]
    except (TypeError, ValueError):
        vals = [float(x) for x in sharpes]
    return [x for x in vals if math.isfinite(x)]


def noter(etape: int, origine: str, n: int = 1, sharpes=None, jours: int | None = None, empreinte: str | None = None,
          genre: str = "variantes", tour: int | None = None) -> dict:
    """Inscrit `n` essais faits pendant l'étape `etape`. `sharpes` : Sharpe journalier de chaque variante (facultatif) ;
    `jours` : nombre de journées sur lesquelles elles ont été mesurées ; `tour` : tour de boucle (lu dans le journal des
    boucles s'il n'est pas donné). Renvoie la ligne inscrite (ou déjà présente)."""
    if genre not in GENRES:
        raise ValueError(f"genre inconnu : {genre}")
    declaree, n = etape_valide(etape), int(n)
    if n < 1 or not str(origine).strip():
        raise ValueError("essais.noter : n ≥ 1 et origine écrite sont exigés")
    lignes = lire()                                  # lu même sans empreinte : on n'ajoute rien à un journal abîmé
    etape, tour = etape_du_tour(declaree, tour, candidat=empreinte if genre == "score" else None)
    if empreinte:
        for x in lignes:
            if x["genre"] == genre and x["etape"] == etape and x.get("empreinte") == empreinte and x["n"] >= n:
                return x
    ligne = {"quand": _maintenant(), "etape": etape, "genre": genre, "origine": str(origine), "n": n,
             "empreinte": empreinte, "sharpes": _sharpes(sharpes), "jours": int(jours) if jours else None, "tour": tour,
             **({"etape_declaree": declaree} if declaree != etape else {})}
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


def _depuis_champion(lignes: list[dict]) -> list[dict]:
    """Lignes inscrites après le dernier champion couronné par une vraie hausse du score (toutes s'il n'y en a pas)."""
    for i in range(len(lignes) - 1, -1, -1):
        if lignes[i]["genre"] == "champion" and lignes[i].get("remise_a_zero") is True:
            return lignes[i + 1:]
    return lignes


def nombre_variantes(etape: int, depuis_champion: bool = False) -> int:
    """Nombre de variantes essayées dans une étape (0 si rien n'est inscrit).

    Par défaut, toute l'étape : variantes des bancs, listes notées et listes comparées (empreintes distinctes) — le
    nombre N de « la meilleure de N » pour le témoin et la porte. `depuis_champion=True` : le nombre que le juge de la
    comparaison donne à la correction de Šidák (variantes et listes notées depuis le dernier champion)."""
    lignes = [x for x in lire() if x["etape"] == etape_valide(etape)]
    if depuis_champion:
        return _variantes(_depuis_champion(lignes))
    return _variantes(lignes, GENRES)


def enregistrer_comparaison(etape: int, empreinte_candidat: str, empreinte_champion: str, sharpe=None,
                            jours: int | None = None, origine: str = "outils/comparer.py", tour: int | None = None) -> dict:
    """Inscrit une comparaison candidat / champion et renvoie son rang dans l'étape et le nombre de variantes
    parmi lesquelles le candidat a été choisi. La même paire présentée de nouveau retrouve son rang d'origine."""
    declaree = etape_valide(etape)
    if not empreinte_candidat or not empreinte_champion:
        raise ValueError("essais.enregistrer_comparaison : empreintes exigées")
    etape, tour = etape_du_tour(declaree, tour, candidat=empreinte_candidat, champion=empreinte_champion)
    lignes = [x for x in lire() if x["etape"] == etape]
    comparaisons = [x for x in lignes if x["genre"] == "comparaison"]
    for x in comparaisons:
        if x.get("empreinte") == empreinte_candidat and x.get("champion") == empreinte_champion:
            return {"rang": x["rang"], "variantes": x["variantes"], "deja_vue": True}
    rang = 1 + max([len(comparaisons)] + [x["rang"] for x in comparaisons])
    variantes = max(1, _variantes(_depuis_champion(lignes)))
    _ajouter({"quand": _maintenant(), "etape": etape, "genre": "comparaison", "origine": origine, "n": 1,
              "empreinte": empreinte_candidat, "champion": empreinte_champion, "rang": rang, "variantes": variantes,
              "sharpes": _sharpes(sharpe), "jours": int(jours) if jours else None, "tour": tour,
              **({"etape_declaree": declaree} if declaree != etape else {})})
    return {"rang": rang, "variantes": variantes, "deja_vue": False}


def couronner(etape: int, empreinte: str, par_departage: bool = False) -> dict:
    """Repère écrit par la machine à boucles quand une liste d'ordres devient le champion de l'étape.

    Le nombre de variantes ne repart de zéro que si cette liste a passé une comparaison dans l'étape et n'a pas gagné
    au départage ; un premier champion ne remet donc rien à zéro. Ce n'est pas un essai : le compte ne change pas."""
    etape = etape_valide(etape)
    if not empreinte:
        raise ValueError("essais.couronner : empreinte du champion exigée")
    compare = any(x["etape"] == etape and x["genre"] == "comparaison" and x.get("empreinte") == empreinte for x in lire())
    ligne = {"quand": _maintenant(), "etape": etape, "genre": "champion", "empreinte": empreinte,
             "par_departage": bool(par_departage), "remise_a_zero": bool(compare and not par_departage)}
    _ajouter(ligne)
    return ligne


def compte(etape: int | None = None, depuis: str | None = None, tour: int | None = None) -> dict:
    """Nombre total d'essais, variance des Sharpe journaliers enregistrés, nombre de journées des essais.
    Toutes les comparaisons comptent, même celles d'un candidat venu d'un banc déjà inscrit (compter une fois de trop
    est prudent). `depuis` : ne compter que les lignes inscrites à partir de cet instant (AAAA-MM-JJTHH:MM:SSZ) ;
    `tour` : que celles inscrites pendant ce tour de boucle."""
    lignes = [x for x in lire() if (etape is None or x["etape"] == etape) and (depuis is None or str(x.get("quand", "")) >= depuis)
              and (tour is None or x.get("tour") == tour)]
    n_variantes = _variantes(lignes, ("variantes",))
    comparaisons = [x for x in lignes if x["genre"] == "comparaison"]
    vus = {x.get("empreinte") for x in comparaisons}
    n_scores = _variantes([x for x in lignes if x.get("empreinte") is None or x.get("empreinte") not in vus], ("score",))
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
            print(json.dumps({"etape": a.etape, "variantes": nombre_variantes(a.etape),
                              "depuis_le_dernier_champion": nombre_variantes(a.etape, depuis_champion=True)}, ensure_ascii=False))
        else:
            print(json.dumps(compte(a.etape), indent=1, ensure_ascii=False))
    except ValueError as e:                          # étape refusée, journal abîmé
        print("REFUS :", e)
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
