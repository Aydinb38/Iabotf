"""Vérifie, indice par indice, que le moteur rapide (S1) donne le même résultat moyen que le moteur exact au tick,
sur plusieurs mois (dense, clairsemé, agité), avec le glissement de stop du projet :

    glissement de stop attendu = K × écart-type du pas entre deux ticks        (K = 0,5826 : valeur théorique du
    dépassement moyen d'une barrière par une marche au hasard ; rien n'est ajusté indice par indice)

Tolérance : l'écart moyen par ordre entre les deux moteurs doit rester sous 5 % du spread, pour chaque mois testé,
au délai de référence (250 ms) ; l'échelle de passages doit redonner les trades du moteur rapide.

    python3 outils/calibrer_moteur.py [SYMBOLES...] [--mois 2025-10 2022-03 2024-08]

Écrit rapports/etape1/calibrage_moteur.json (+ un rapport verif_moteur par indice et par mois).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from labo import couts, marche  # noqa: E402
from outils import verif_moteur  # noqa: E402

RAPPORTS = RACINE / "rapports" / "etape1"


def controler(sym: str, mois: list[str], n: int) -> dict:
    tol = marche.config()["tolerance_en_spreads"]
    lignes = []
    for mo in mois:
        v = verif_moteur.verifier(sym, mo, n)
        (RAPPORTS / f"verif_moteur_{sym}_{mo}.json").write_text(json.dumps(v, indent=1, ensure_ascii=False))
        l = v["latence_250ms"]
        lignes.append({"mois": mo, "ticks_par_seconde_active": v["ticks_par_seconde_active"],
                       "ecart_moyen_en_spreads": l["ecart_moyen_en_spreads"], "erreur_type_en_spreads": l["ecart_erreur_type_en_spreads"],
                       "ecart_par_ordre_envoye_en_spreads": l["ecart_par_ordre_envoye_en_spreads"],
                       "ecart_stops_serres_en_spreads": l["ecart_stops_serres_en_spreads"],
                       "ecart_0ms_en_spreads": v["latence_0ms"]["ecart_moyen_en_spreads"],
                       "ecart_1000ms_en_spreads": v["latence_1000ms"]["ecart_moyen_en_spreads"],
                       "meme_issue_part": l["meme_issue_part"], "echelle_identique_part": v["echelle_vs_moteur_s1"]["identiques_part"],
                       "echelle_ecart_moyen_points": v["echelle_vs_moteur_s1"]["ecart_moyen_points"],
                       "rapport": f"rapports/etape1/verif_moteur_{sym}_{mo}.json"})
    ok = all(abs(x["ecart_moyen_en_spreads"]) <= tol and abs(x["ecart_par_ordre_envoye_en_spreads"]) <= tol
             and abs(x["echelle_ecart_moyen_points"]) <= 0.01 * couts.spread_annonce(sym) for x in lignes)
    return {"symbole": sym, "spread_annonce": couts.spread_annonce(sym), "k_gliss": marche.config()["k_gliss"],
            "tolerance_en_spreads": tol, "verifications": lignes, "ok": ok}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("symboles", nargs="*")
    p.add_argument("--mois", nargs="+", default=None, help="par défaut : 2025-10 2022-03 2024-08 (archives depuis 2019), "
                                                             "ou 2025-10 2024-04 2024-08 pour les indices dont l'archive commence en 2024")
    p.add_argument("--n", type=int, default=12000)
    a = p.parse_args()
    syms = a.symboles or list(couts.config()["symboles"])
    RAPPORTS.mkdir(parents=True, exist_ok=True)
    fichier = RAPPORTS / "calibrage_moteur.json"
    res = json.loads(fichier.read_text()) if fichier.exists() else {}
    for s in syms:
        try:
            recent = couts.config()["symboles"][s].get("source", "exness") != "exness"
            res[s] = controler(s, a.mois or (["2025-10", "2024-04", "2024-08"] if recent else ["2025-10", "2022-03", "2024-08"]), a.n)
        except Exception as e:  # noqa: BLE001
            res[s] = {"symbole": s, "ok": False, "erreur": repr(e)}
        fichier.write_text(json.dumps(res, indent=1, ensure_ascii=False))
        print(s, "OK" if res[s].get("ok") else "HORS TOLÉRANCE", json.dumps(res[s], ensure_ascii=False)[:900], flush=True)
    return 0 if all(v.get("ok") for v in res.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
