"""JUGE — le compteur automatique des essais (§6 : « tous les essais sont comptés automatiquement »).

Rien n'est déclaré à la main au moment du verdict : chaque mesure laisse une ligne ici au moment où elle est faite.

  variantes     un banc d'essai vient de mesurer `n` variantes sur les journées d'évaluation (il appelle `noter`) ;
  comparaison   une liste d'ordres a été présentée au juge outils/comparer.py (inscrite par le juge lui-même) ;
  score         une liste d'ordres a été notée par la commande outils/score.py (inscrite par le juge lui-même).

Le journal sert à trois choses :
  1. le nombre total d'essais, pour le Deflated Sharpe Ratio (outils/stats.py) et le verdict final ;
  2. le RANG de chaque comparaison dans son étape : la k-ième comparaison doit passer un seuil k × (k + 1) fois
     plus sévère que la première (outils/stats.py, « dépense du risque d'erreur ») ;
  3. le nombre de variantes parmi lesquelles un candidat a été choisi : toutes les variantes inscrites pour l'étape
     depuis la comparaison précédente (correction de Šidák).

Une même liste d'ordres (même empreinte) présentée deux fois ne compte qu'une fois.

    python outils/essais.py compte [--etape 3]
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


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lire() -> list[dict]:
    if not JOURNAL.exists():
        return []
    return [json.loads(x) for x in JOURNAL.read_text(encoding="utf-8").splitlines() if x.strip()]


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
          genre: str = "variantes") -> dict:
    """Inscrit `n` essais faits pendant l'étape `etape`. `sharpes` : Sharpe journalier de chaque variante (facultatif) ;
    `jours` : nombre de journées sur lesquelles elles ont été mesurées. Renvoie la ligne inscrite (ou déjà présente)."""
    if genre not in GENRES:
        raise ValueError(f"genre inconnu : {genre}")
    etape, n = int(etape), int(n)
    if etape < 1 or n < 1 or not str(origine).strip():
        raise ValueError("essais.noter : étape ≥ 1, n ≥ 1 et origine écrite sont exigés")
    if empreinte:
        for x in lire():
            if x.get("genre") == genre and x.get("etape") == etape and x.get("empreinte") == empreinte:
                return x
    ligne = {"quand": _maintenant(), "etape": etape, "genre": genre, "origine": str(origine), "n": n,
             "empreinte": empreinte, "sharpes": _sharpes(sharpes), "jours": int(jours) if jours else None}
    _ajouter(ligne)
    return ligne


def enregistrer_comparaison(etape: int, empreinte_candidat: str, empreinte_champion: str, sharpe=None,
                            jours: int | None = None, origine: str = "outils/comparer.py") -> dict:
    """Inscrit une comparaison candidat / champion et renvoie son rang dans l'étape et le nombre de variantes
    parmi lesquelles le candidat a été choisi. La même paire présentée de nouveau retrouve son rang d'origine."""
    etape = int(etape)
    if etape < 1 or not empreinte_candidat or not empreinte_champion:
        raise ValueError("essais.enregistrer_comparaison : étape et empreintes exigées")
    lignes = [x for x in lire() if x.get("etape") == etape]
    comparaisons = [x for x in lignes if x.get("genre") == "comparaison"]
    for x in comparaisons:
        if x.get("empreinte") == empreinte_candidat and x.get("champion") == empreinte_champion:
            return {"rang": int(x["rang"]), "variantes": int(x["variantes"]), "deja_vue": True}
    en_attente = 0
    for x in reversed(lignes):
        if x.get("genre") == "comparaison":
            break
        if x.get("genre") == "variantes":
            en_attente += int(x.get("n", 1))
    rang = 1 + len(comparaisons)
    variantes = max(1, en_attente)
    _ajouter({"quand": _maintenant(), "etape": etape, "genre": "comparaison", "origine": origine, "n": 1,
              "empreinte": empreinte_candidat, "champion": empreinte_champion, "rang": rang, "variantes": variantes,
              "sharpes": _sharpes(sharpe), "jours": int(jours) if jours else None})
    return {"rang": rang, "variantes": variantes, "deja_vue": False}


def compte(etape: int | None = None, depuis: str | None = None) -> dict:
    """Nombre total d'essais, variance des Sharpe journaliers enregistrés, nombre de journées des essais.
    `depuis` : ne compter que les lignes inscrites à partir de cet instant (AAAA-MM-JJTHH:MM:SSZ)."""
    lignes = [x for x in lire() if (etape is None or x.get("etape") == etape) and (depuis is None or str(x.get("quand", "")) >= depuis)]
    n_variantes = sum(int(x.get("n", 1)) for x in lignes if x.get("genre") == "variantes")
    comparaisons = [x for x in lignes if x.get("genre") == "comparaison"]
    # un candidat choisi parmi des variantes inscrites est déjà compté avec elles
    n_cmp = sum(1 for x in comparaisons if int(x.get("variantes", 1)) <= 1)
    vus = {x.get("empreinte") for x in comparaisons}
    n_scores = len({x.get("empreinte") for x in lignes if x.get("genre") == "score" and x.get("empreinte") not in vus})
    sh = [s for x in lignes for s in x.get("sharpes") or []]
    jours = [int(x["jours"]) for x in lignes if x.get("jours")]
    return {"n_essais": int(n_variantes + n_cmp + n_scores), "n_variantes": int(n_variantes),
            "n_comparaisons": len(comparaisons), "n_scores": int(n_scores),
            "variance_sharpes": float(statistics.variance(sh)) if len(sh) >= 3 else None, "n_sharpes": len(sh),
            "jours_des_essais": int(statistics.median(jours)) if jours else None}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("compte")
    c.add_argument("--etape", type=int, default=None)
    n = sp.add_parser("noter")
    n.add_argument("--etape", type=int, required=True)
    n.add_argument("--origine", required=True)
    n.add_argument("--n", type=int, required=True)
    n.add_argument("--jours", type=int, default=None)
    a = p.parse_args()
    if a.cmd == "noter":
        print(json.dumps(noter(a.etape, a.origine, a.n, jours=a.jours), ensure_ascii=False))
    else:
        print(json.dumps(compte(a.etape), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
