"""JUGE — gardien des données scellées (§6).

Le découpage (labo/config/decoupage.json) est fixé avant tout test :
    recherche  < contrôle < scellé  (dans l'ordre du temps)

* Toute lecture de données passe par `verifier(debut, fin)` : si l'intervalle touche la zone scellée
  alors qu'elle est verrouillée, la lecture est REFUSÉE (exception) et la tentative est consignée.
* La zone scellée ne s'ouvre qu'une fois, à l'étape 10, en donnant l'empreinte du bot figé.
  Après usage elle passe à l'état UTILISE et ne se rouvre plus.
* Chaque regard sur la zone de contrôle est compté (il entre dans la correction du nombre d'essais) :
  labo/donnees/acces.py refuse toute lecture de cette zone sans `regard_controle=(étape, motif)` et inscrit le regard ici.

Commandes :
    python outils/scelle.py etat
    python outils/scelle.py ouvrir --etape 10 --empreinte <sha256 du .ex5 / de la configuration figée> --motif "..."
    python outils/scelle.py refermer
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

DECOUPAGE = RACINE / "labo" / "config" / "decoupage.json"
REGISTRE = RACINE / "rapports" / "scelle" / "registre.json"
JOUR = 86400


class AccesScelleRefuse(PermissionError):
    pass


class AccesControleRefuse(PermissionError):
    """Lecture de la zone de contrôle sans regard déclaré (voir labo/donnees/acces.py)."""


def _s(iso: str | None) -> int | None:
    if iso is None:
        return None
    d = _dt.date.fromisoformat(iso)
    return (d - _dt.date(1970, 1, 1)).days * JOUR


def decoupage() -> dict:
    d = json.loads(DECOUPAGE.read_text(encoding="utf-8"))
    return {k: (_s(d[k]["debut"]), _s(d[k]["fin"])) for k in ("recherche", "controle", "scelle")}


def lire_registre() -> dict:
    if REGISTRE.exists():
        return json.loads(REGISTRE.read_text(encoding="utf-8"))
    return {"etat": "VERROUILLE", "ouvertures": [], "refus": [], "regards_controle": []}


def _ecrire(reg: dict) -> None:
    REGISTRE.parent.mkdir(parents=True, exist_ok=True)
    REGISTRE.write_text(json.dumps(reg, indent=1, ensure_ascii=False), encoding="utf-8")


def _maintenant() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def debut_scelle() -> int:
    return decoupage()["scelle"][0]


def debut_controle() -> int:
    return decoupage()["controle"][0]


def zone_de(t: int) -> str:
    d = decoupage()
    if t >= d["scelle"][0]:
        return "scelle"
    if t >= d["controle"][0]:
        return "controle"
    return "recherche"


def verifier(debut_s: int, fin_s: int, motif: str = "") -> None:
    """Lève AccesScelleRefuse si [debut_s, fin_s) touche la zone scellée verrouillée. fin_s est exclue."""
    ds = debut_scelle()
    if fin_s > ds:
        reg = lire_registre()
        if reg["etat"] != "OUVERT":
            reg["refus"].append({"quand": _maintenant(), "debut": int(debut_s), "fin": int(fin_s), "motif": motif})
            reg["refus"] = reg["refus"][-200:]
            reg["nb_refus"] = reg.get("nb_refus", 0) + 1
            _ecrire(reg)
            raise AccesScelleRefuse(
                f"Données scellées (à partir du {_dt.date(1970, 1, 1) + _dt.timedelta(days=ds // JOUR)}) : "
                f"accès refusé tant que l'étape 10 ne les a pas ouvertes (état : {reg['etat']}).")


def noter_regard_controle(etape: int, motif: str) -> int:
    """Consigne un regard sur la zone de contrôle. Renvoie le nombre total de regards."""
    reg = lire_registre()
    reg["regards_controle"].append({"quand": _maintenant(), "etape": int(etape), "motif": motif})
    _ecrire(reg)
    return len(reg["regards_controle"])


def ouvrir(etape: int, empreinte: str, motif: str) -> None:
    reg = lire_registre()
    if reg["etat"] != "VERROUILLE":
        raise AccesScelleRefuse(f"Ouverture refusée : état {reg['etat']} (les données scellées ne servent qu'une fois).")
    if int(etape) != 10:
        raise AccesScelleRefuse("Ouverture refusée : seule l'étape 10 peut ouvrir les données scellées.")
    if not empreinte or len(empreinte) < 32:
        raise AccesScelleRefuse("Ouverture refusée : empreinte du bot figé absente.")
    reg["etat"] = "OUVERT"
    reg["ouvertures"].append({"quand": _maintenant(), "etape": 10, "empreinte_bot": empreinte, "motif": motif})
    _ecrire(reg)


def refermer() -> None:
    reg = lire_registre()
    if reg["etat"] == "OUVERT":
        reg["etat"] = "UTILISE"
        reg["ferme_le"] = _maintenant()
        _ecrire(reg)


def main() -> int:
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("etat")
    o = sp.add_parser("ouvrir")
    o.add_argument("--etape", type=int, required=True)
    o.add_argument("--empreinte", required=True)
    o.add_argument("--motif", required=True)
    sp.add_parser("refermer")
    a = p.parse_args()
    if a.cmd == "etat":
        reg = lire_registre()
        print(json.dumps({"etat": reg["etat"], "ouvertures": reg["ouvertures"], "nb_refus": reg.get("nb_refus", 0),
                          "regards_controle": len(reg["regards_controle"]),
                          "decoupage": json.loads(DECOUPAGE.read_text(encoding="utf-8"))}, indent=1, ensure_ascii=False))
        return 0
    try:
        if a.cmd == "ouvrir":
            ouvrir(a.etape, a.empreinte, a.motif)
            print("Données scellées OUVERTES (usage unique).")
        else:
            refermer()
            print("Données scellées refermées : état UTILISE.")
    except AccesScelleRefuse as e:
        print(str(e))
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
