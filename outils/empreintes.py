"""JUGE — empreintes SHA-256 des juges (§5 : « celui qui crée ne juge pas »).

À la fin de l'étape 1, l'empreinte de chaque juge est enregistrée dans docs/EMPREINTES.json.
Chaque porte la contrôle. Un juge ne change jamais pour faire passer un résultat ; s'il contient un vrai bug,
on le corrige, on le note (commande `regeler`, motif obligatoire, conservé dans l'historique) et on recalcule
tous les scores.

    python outils/empreintes.py geler --motif "fin de l'étape 1"
    python outils/empreintes.py verifier            # renvoie 0 si rien n'a changé
    python outils/empreintes.py regeler --motif "bug corrigé dans ... : ..."
    python outils/empreintes.py globale             # empreinte unique de l'ensemble des juges
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
REGISTRE = RACINE / "docs" / "EMPREINTES.json"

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
    "labo/calendrier.py", "labo/donnees/acces.py", "labo/donnees/convertir.py",
    "labo/config/decoupage.json", "labo/config/couts.json", "labo/config/moteur.json", "labo/config/horaires_fusion.json",
    # la vérification du moteur rapide contre le moteur exact au tick, et le rejeu au tick des champions
    "outils/verif_moteur.py", "outils/calibrer_moteur.py", "outils/rejouer_ticks.py",
]

# Sous-ensembles : un rapport long à refaire (calibrage du moteur, rejeu MQL5) reste valable tant que les fichiers
# dont il dépend n'ont pas changé, même si un autre juge a été corrigé.
GROUPES = {
    "moteur": ["labo/moteur.py", "labo/moteur_ticks.py", "labo/etiquettes.py", "labo/couts.py", "labo/marche.py",
               "labo/horaires.py", "labo/calendrier.py", "labo/donnees/acces.py", "labo/donnees/convertir.py",
               "labo/config/couts.json", "labo/config/moteur.json", "labo/config/horaires_fusion.json",
               "outils/temps.py", "outils/verif_moteur.py", "outils/calibrer_moteur.py"],
    "moteur_ticks": ["labo/moteur_ticks.py", "labo/donnees/convertir.py", "labo/config/moteur.json"],
}


def sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def actuelles(racine: Path = RACINE) -> dict[str, str | None]:
    return {j: (sha256(racine / j) if (racine / j).exists() else None) for j in JUGES}


def empreinte_globale(racine: Path = RACINE) -> str:
    a = actuelles(racine)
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


def geler(motif: str, racine: Path = RACINE, registre: Path = REGISTRE, regel: bool = False) -> dict:
    a = actuelles(racine)
    manquants = [k for k, v in a.items() if v is None]
    if manquants:
        raise SystemExit(f"gel refusé : juges absents : {manquants}")
    ancien = lire(registre)
    if ancien is not None and not regel:
        raise SystemExit("gel refusé : les empreintes existent déjà (utiliser `regeler --motif ...` après un vrai bug corrigé)")
    if regel and ancien is None:
        raise SystemExit("regel refusé : aucun gel initial")
    if regel and (not motif or len(motif.strip()) < 20):
        raise SystemExit("regel refusé : motif obligatoire (au moins 20 caractères : quel bug, dans quel juge)")
    historique = (ancien or {}).get("historique", [])
    if ancien is not None:
        changes = {k: {"avant": ancien["juges"].get(k), "apres": v} for k, v in a.items() if ancien["juges"].get(k) != v}
        if not changes:
            raise SystemExit("regel inutile : aucun juge n'a changé")
        historique.append({"quand": _maintenant(), "motif": motif.strip(), "changes": changes, "commit_avant": _commit(racine)})
    reg = {"gele_le": (ancien or {}).get("gele_le", _maintenant()), "dernier_gel": _maintenant(),
           "motif_initial": (ancien or {}).get("motif_initial", motif.strip()), "commit": _commit(racine),
           "globale": empreinte_globale(racine), "juges": a, "historique": historique}
    registre.parent.mkdir(parents=True, exist_ok=True)
    registre.write_text(json.dumps(reg, indent=1, ensure_ascii=False), encoding="utf-8")
    return reg


def verifier(racine: Path = RACINE, registre: Path = REGISTRE) -> dict:
    """Renvoie {"intacts": bool, "ecarts": [...], "geles": bool, "regels": n}."""
    reg = lire(registre)
    if reg is None:
        return {"intacts": False, "geles": False, "ecarts": ["empreintes jamais enregistrées"], "regels": 0}
    a = actuelles(racine)
    ecarts = [k for k in JUGES if reg["juges"].get(k) != a.get(k)]
    ecarts += [k for k in reg["juges"] if k not in a]
    return {"intacts": not ecarts, "geles": True, "ecarts": ecarts, "regels": len(reg.get("historique", [])),
            "globale": reg.get("globale"), "gele_le": reg.get("gele_le")}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("geler")
    g.add_argument("--motif", required=True)
    r = sp.add_parser("regeler")
    r.add_argument("--motif", required=True)
    sp.add_parser("verifier")
    sp.add_parser("globale")
    a = p.parse_args()
    if a.cmd == "geler":
        reg = geler(a.motif)
        print(f"{len(reg['juges'])} juges gelés. Empreinte globale : {reg['globale']}")
        return 0
    if a.cmd == "regeler":
        reg = geler(a.motif, regel=True)
        print(f"Juges regelés ({len(reg['historique'])} regel(s) au total). Recalculer tous les scores. Globale : {reg['globale']}")
        return 0
    if a.cmd == "globale":
        print(empreinte_globale())
        return 0
    v = verifier()
    if v["intacts"]:
        print(f"JUGES INTACTS ({len(JUGES)} fichiers, {v['regels']} regel(s) noté(s)).")
        return 0
    print("JUGES MODIFIÉS :", ", ".join(v["ecarts"]))
    return 1


if __name__ == "__main__":
    sys.exit(main())
