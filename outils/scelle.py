"""JUGE — gardien des données scellées et de la zone de contrôle (§6).

Le découpage (labo/config/decoupage.json) est fixé avant tout test :
    recherche  < contrôle < scellé  (dans l'ordre du temps)

* Une journée de séance appartient à la zone où elle COMMENCE : la frontière d'une zone est le début de la journée
  de séance qui porte la date écrite dans le découpage (17:00 à New York la veille), pas minuit UTC. Aucune journée
  n'est ainsi à cheval sur deux zones.
* Toute lecture de données passe par `verifier(debut, fin, motif, regard_controle)` :
    - si l'intervalle touche la zone scellée alors qu'elle est verrouillée, la lecture est REFUSÉE (exception)
      et la tentative est consignée ;
    - si l'intervalle touche la zone de contrôle, la lecture est REFUSÉE sans `regard_controle=(étape, motif)` ;
      avec, le regard est inscrit au registre et entre dans la correction du nombre d'essais.
* La zone scellée ne s'ouvre qu'une fois, à l'étape 10, en donnant l'empreinte du bot figé ET la période qui sera
  jugée (elle part de la première journée scellée) : la période n'est donc jamais choisie après avoir vu le résultat.
  Après usage elle passe à l'état UTILISE et ne se rouvre plus.

Commandes :
    python outils/scelle.py etat
    python outils/scelle.py ouvrir --etape 10 --empreinte <sha256 du .ex5 / de la configuration figée> --motif "..." \
           --periode 2026-06-01 2026-12-18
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


def _date(iso: str | None) -> _dt.date | None:
    return None if iso is None else _dt.date.fromisoformat(iso)


def _jour(d: _dt.date | None) -> int | None:
    return None if d is None else (d - _dt.date(1970, 1, 1)).days


def _debut_seance(jour: int | None) -> int | None:
    """Instant UTC du début de la journée de séance `jour` (17:00 à New York la veille)."""
    if jour is None:
        return None
    from outils.temps import debut_journee
    return int(debut_journee([jour])[0])


def _config() -> dict:
    return json.loads(DECOUPAGE.read_text(encoding="utf-8"))


def date_debut(zone: str) -> _dt.date:
    """Date (du serveur) de la première journée de séance de la zone."""
    return _date(_config()[zone]["debut"])


def jours_decoupage() -> dict:
    """Pour chaque zone : (première journée de séance, première journée qui n'en fait plus partie), en jours Unix."""
    d = _config()
    return {k: (_jour(_date(d[k]["debut"])), _jour(_date(d[k]["fin"]))) for k in ("recherche", "controle", "scelle")}


def decoupage() -> dict:
    """Pour chaque zone : (début, fin) en secondes UTC — débuts de journées de séance."""
    return {k: (_debut_seance(a), _debut_seance(b)) for k, (a, b) in jours_decoupage().items()}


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
    """Zone d'un instant UTC (secondes)."""
    d = decoupage()
    if t >= d["scelle"][0]:
        return "scelle"
    if t >= d["controle"][0]:
        return "controle"
    return "recherche"


def zone_de_jour(jour: int) -> str:
    """Zone d'une journée de séance (identifiant en jours Unix)."""
    d = jours_decoupage()
    if jour >= d["scelle"][0]:
        return "scelle"
    if jour >= d["controle"][0]:
        return "controle"
    return "recherche"


def verifier(debut_s: int, fin_s: int, motif: str = "", regard_controle: tuple | None = None) -> None:
    """Gardien de [debut_s, fin_s) (fin exclue).

    Lève AccesScelleRefuse si l'intervalle touche la zone scellée verrouillée, AccesControleRefuse s'il touche la
    zone de contrôle sans `regard_controle=(étape, motif)`. Un regard accepté est inscrit au registre."""
    ds = debut_scelle()
    if fin_s > ds:
        reg = lire_registre()
        if reg["etat"] != "OUVERT":
            reg["refus"].append({"quand": _maintenant(), "debut": int(debut_s), "fin": int(fin_s), "motif": motif})
            reg["refus"] = reg["refus"][-200:]
            reg["nb_refus"] = reg.get("nb_refus", 0) + 1
            _ecrire(reg)
            raise AccesScelleRefuse(
                f"Données scellées (à partir de la journée de séance du {date_debut('scelle')}) : "
                f"accès refusé tant que l'étape 10 ne les a pas ouvertes (état : {reg['etat']}).")
    if fin_s > debut_controle() and debut_s < ds:
        if not regard_controle or len(regard_controle) != 2 or not str(regard_controle[1]).strip():
            reg = lire_registre()
            reg["nb_refus_controle"] = reg.get("nb_refus_controle", 0) + 1
            _ecrire(reg)
            raise AccesControleRefuse(
                "Zone de contrôle : lecture refusée sans regard déclaré (donner regard_controle=(étape, motif)) ; "
                "chaque regard est compté dans la correction du nombre d'essais.")
        noter_regard_controle(int(regard_controle[0]), str(regard_controle[1]))


def noter_regard_controle(etape: int, motif: str) -> int:
    """Consigne un regard sur la zone de contrôle. Renvoie le nombre total de regards.

    Un regard est défini par (étape, motif, jour) : les lectures répétées qu'un même contrôle fait le même jour
    (plusieurs indices, plusieurs mois) sont un seul regard ; un autre motif ou un autre jour est un nouveau regard."""
    reg = lire_registre()
    quand = _maintenant()
    motif = str(motif).strip()
    for r in reg["regards_controle"]:
        if r.get("etape") == int(etape) and r.get("motif") == motif and str(r.get("quand", ""))[:10] == quand[:10]:
            r["lectures"] = int(r.get("lectures", 1)) + 1
            _ecrire(reg)
            return len(reg["regards_controle"])
    reg["regards_controle"].append({"quand": quand, "etape": int(etape), "motif": motif, "lectures": 1})
    _ecrire(reg)
    return len(reg["regards_controle"])


def ouvrir(etape: int, empreinte: str, motif: str, periode=None) -> None:
    """Ouvre la zone scellée, une seule fois. `periode` = (début, fin) ISO, fin exclue : la période qui sera jugée,
    annoncée avant de voir le moindre résultat ; elle commence à la première journée de la zone scellée."""
    reg = lire_registre()
    if reg["etat"] != "VERROUILLE":
        raise AccesScelleRefuse(f"Ouverture refusée : état {reg['etat']} (les données scellées ne servent qu'une fois).")
    if int(etape) != 10:
        raise AccesScelleRefuse("Ouverture refusée : seule l'étape 10 peut ouvrir les données scellées.")
    if not empreinte or len(empreinte) < 32:
        raise AccesScelleRefuse("Ouverture refusée : empreinte du bot figé absente.")
    try:
        d0, d1 = _date(str(periode[0])), _date(str(periode[1]))
        if len(periode) != 2:
            raise ValueError
    except (TypeError, ValueError, IndexError):
        raise AccesScelleRefuse("Ouverture refusée : annoncer la période jugée (début et fin, AAAA-MM-JJ).") from None
    if d0 != date_debut("scelle") or d1 <= d0:
        raise AccesScelleRefuse(f"Ouverture refusée : la période jugée doit partir du {date_debut('scelle')} "
                                f"(première journée scellée) et finir après.")
    reg["etat"] = "OUVERT"
    reg["ouvertures"].append({"quand": _maintenant(), "etape": 10, "empreinte_bot": empreinte, "motif": motif,
                              "periode": [d0.isoformat(), d1.isoformat()]})
    _ecrire(reg)


def refermer(pieces: dict | None = None) -> None:
    """Referme pour toujours. `pieces` : {nom de fichier: sha256} des pièces de l'épreuve, gardées au registre."""
    reg = lire_registre()
    if reg["etat"] == "OUVERT":
        reg["etat"] = "UTILISE"
        reg["ferme_le"] = _maintenant()
        if pieces:
            reg["pieces_epreuve"] = {str(k): str(v) for k, v in pieces.items()}
        _ecrire(reg)


def main() -> int:
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("etat")
    o = sp.add_parser("ouvrir")
    o.add_argument("--etape", type=int, required=True)
    o.add_argument("--empreinte", required=True)
    o.add_argument("--motif", required=True)
    o.add_argument("--periode", nargs=2, metavar=("DEBUT", "FIN"), required=True, help="période jugée, annoncée avant l'ouverture")
    r = sp.add_parser("refermer")
    r.add_argument("--dossier", default=None, help="dossier de l'épreuve : l'empreinte de ses fichiers est gardée au registre")
    a = p.parse_args()
    if a.cmd == "etat":
        reg = lire_registre()
        print(json.dumps({"etat": reg["etat"], "ouvertures": reg["ouvertures"], "nb_refus": reg.get("nb_refus", 0),
                          "nb_refus_controle": reg.get("nb_refus_controle", 0),
                          "regards_controle": len(reg["regards_controle"]),
                          "frontieres_utc": {k: [None if x is None else _dt.datetime.fromtimestamp(x, _dt.timezone.utc).strftime("%Y-%m-%d %H:%M") for x in v]
                                             for k, v in decoupage().items()},
                          "decoupage": _config()}, indent=1, ensure_ascii=False))
        return 0
    try:
        if a.cmd == "ouvrir":
            ouvrir(a.etape, a.empreinte, a.motif, a.periode)
            print("Données scellées OUVERTES (usage unique).")
        else:
            pieces = None
            if a.dossier:
                import hashlib
                pieces = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(Path(a.dossier).iterdir()) if f.is_file()}
            refermer(pieces)
            print("Données scellées refermées : état UTILISE.")
    except AccesScelleRefuse as e:
        print(str(e))
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
