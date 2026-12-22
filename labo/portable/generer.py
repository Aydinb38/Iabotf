"""Ecrit les morceaux MQL5 qui ne se tapent jamais a la main : genere/Tables.mqh (horaires, jours feries, seances, d'apres les
fichiers du laboratoire) et genere/Variables.mqh (la table des variables), et colle tous les morceaux en un seul texte.

    python3 -m labo.portable.generer            ecrit les deux fichiers
    python3 -m labo.portable.generer --verifier code 1 si les fichiers presents ne sont pas ceux que les sources donnent
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from . import heures

ICI = Path(__file__).resolve().parent
GENERE = ICI / "genere"
FONCTIONS = ICI.parent / "experiences" / "export_modele" / "FonctionsPortables.mqh"
AVIS = "//--- Ecrit par labo/portable/generer.py : ne pas modifier a la main.\n"


def _valeurs(a: np.ndarray) -> str:
    return str(int(a)) if a.ndim == 0 else "{" + ",".join(_valeurs(x) for x in a) + "}"


def _table(type_: str, nom: str, a: np.ndarray) -> str:
    return f"const {type_} {nom}{''.join(f'[{n}]' for n in a.shape)}={_valeurs(a)};\n"


def tables() -> str:
    r = AVIS + "//--- Sources : labo/config/horaires_fusion.json, labo/config/couts.json, labo/calendrier.py.\n"
    r += "//--- Indices, dans l'ordre : " + ", ".join(f"{i} {n}" for i, n in enumerate(heures.INDICES)) + "\n"
    r += f"#define NB_INDICES {len(heures.INDICES)}\n"
    r += "const string INDICES[NB_INDICES]={" + ",".join(f'"{n}"' for n in heures.INDICES) + "};\n"
    r += f"const string CALENDRIER_ANNEES=\"{heures.ANNEES[0]}-{heures.ANNEES[1]}\";\n"
    r += _table("long", "CALENDRIER", heures.CALENDRIER)
    for nom in ("NB_FENETRES", "FENETRES", "INDICE_US", "SEANCE", "FERIE_JOUR", "FERIE_TYPE"):
        r += _table("int", nom, getattr(heures, nom))
    return r


def fonctions() -> str:
    """Exponentielle et logarithme portables, repris tels quels de labo/experiences/export_modele."""
    return FONCTIONS.read_text(encoding="ascii").replace("PREFIXE_Log", "log_portable").replace("PREFIXE_", "Portable")


def bloc_heures() -> str:
    return tables() + (ICI / "Heures.mqh").read_text(encoding="ascii")


def fichiers() -> dict:
    from . import variables
    return {"Tables.mqh": tables(), "Variables.mqh": variables.mql5()}


def tout() -> str:
    """Le socle entier en un seul texte, dans l'ordre ou le robot (un seul fichier .mq5) doit le contenir."""
    from . import variables
    return "".join([bloc_heures(), fonctions(), (ICI / "Bougies.mqh").read_text(encoding="ascii"),
                    (ICI / "Primitives.mqh").read_text(encoding="ascii"), variables.mql5()])


def main() -> int:
    verifier, code = "--verifier" in sys.argv[1:], 0
    GENERE.mkdir(exist_ok=True)
    for nom, texte in fichiers().items():
        f = GENERE / nom
        if verifier:
            bon = f.exists() and f.read_text(encoding="ascii") == texte
            print(f"{f.name} : {'a jour' if bon else 'PERIME'}")
            code = code or (0 if bon else 1)
        else:
            f.write_text(texte, encoding="ascii")
            print(f"{f.name} : {len(texte)} octets")
    return code


if __name__ == "__main__":
    sys.exit(main())
