"""Contrôle : les indicateurs v1 ne lisent pas le futur (juge outils/causalite.py).

    python3 -m labo.banc.controle_causalite USTEC 2024-07-01 2024-08-15 --sortie rapports/etape2/causalite_indicateurs_USTEC.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import barres, marche  # noqa: E402
from labo.banc import indicateurs  # noqa: E402
from outils import causalite, empreintes  # noqa: E402


def generateur_pour(sym: str):
    def generateur(m: dict) -> dict:
        b = barres.bougies_m1(m)
        ind = indicateurs.calculer(sym, b, np.asarray(m["demi"], dtype=np.float64)[b["premier"]])
        garde = ind["valide"]
        sortie = {"t_dec": b["t"][garde], "unite": ind["unite"][garde]}
        for i, nom in enumerate(ind["noms"]):
            sortie[nom] = ind["X"][garde, i]
        return sortie
    return generateur


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("symbole")
    p.add_argument("debut")
    p.add_argument("fin")
    p.add_argument("--coupes", type=int, default=12)
    p.add_argument("--sortie", default=None)
    a = p.parse_args()
    m = marche.charger(a.symbole, a.debut, a.fin, motif="controle de causalite des indicateurs")
    r = causalite.verifier(generateur_pour(a.symbole), m, n_coupes=a.coupes)
    r.update({"symbole": a.symbole, "periode": [a.debut, a.fin], "juge": "outils/causalite.py",
              "empreinte_juges": empreintes.empreinte_globale()})
    txt = json.dumps(r, indent=1, ensure_ascii=False, default=float)
    if a.sortie:
        Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
        Path(a.sortie).write_text(txt, encoding="utf-8")
    print("CAUSAL" if r["causal"] else "LIT LE FUTUR", json.dumps({k: r[k] for k in ("n_coupes", "n_lignes")}), r["ecarts"][:5])
    return 0 if r["causal"] else 1


if __name__ == "__main__":
    sys.exit(main())
