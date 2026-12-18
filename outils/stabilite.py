"""JUGE — stabilité d'un résultat (§5, porte, ligne 4) : il tient sur plusieurs périodes ET avec des réglages voisins.

Trois contrôles, tous exigés :

  PÉRIODES   les journées testées (zone de recherche, hors échantillon) sont coupées en N_BLOCS blocs consécutifs
             de même taille ; le gain moyen du jour doit être > 0 dans au moins PART_BLOCS des blocs, et le pire
             bloc ne doit pas perdre plus que ce que gagne le bloc moyen (pas de période qui efface tout).
  CONTRÔLE   sur la zone de contrôle (jamais utilisée pour régler), le gain moyen du jour est > 0.
             Chaque regard est compté (outils/scelle.py) et entre dans la correction du nombre d'essais.
  VOISINS    pour chaque réglage chiffré, on teste une valeur un peu plus basse et une un peu plus haute
             (écart de 5 % à 25 %, ou la valeur d'à côté pour un réglage entier) ; au moins PART_VOISINS des voisins
             gardent au moins PART_GAIN du gain moyen du champion : on est sur un plateau, pas sur un pic.

Entrée : un fichier JSON
    {"jours": [...], "champion": [gain de chaque jour], "controle": [gain de chaque jour de la zone de contrôle],
     "voisins": [{"parametre": "tp", "valeur_champion": 12, "valeur": 10, "gains": [...]}, ...],
     "sans_voisin": "raison écrite si l'étape n'a aucun réglage chiffré"}

    python outils/stabilite.py --entree rapports/etape5/stabilite_entree.json --sortie rapports/etape5/stabilite.json --etape 5
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import scelle, stats  # noqa: E402

N_BLOCS = 6
PART_BLOCS = 2.0 / 3.0
PART_VOISINS = 0.75
PART_GAIN = 0.50
ECART_MIN, ECART_MAX = 0.05, 0.25
PB = 1e4


def par_periodes(gains, n_blocs: int = N_BLOCS) -> dict:
    g = np.asarray(gains, dtype=np.float64)
    n = g.shape[0]
    if n < 2 * n_blocs:
        return {"ok": False, "raison": f"trop peu de journées ({n}) pour {n_blocs} périodes"}
    bords = np.linspace(0, n, n_blocs + 1).astype(int)
    moy = np.array([g[bords[i]:bords[i + 1]].mean() for i in range(n_blocs)])
    part = float((moy > 0).mean())
    pire = float(moy.min())
    ok = bool(part >= PART_BLOCS - 1e-12 and g.mean() > 0 and pire >= -abs(float(moy.mean())))
    return {"ok": ok, "gain_moyen_par_periode_pb": [float(x) * PB for x in moy], "part_periodes_gagnantes": part,
            "pire_periode_pb": pire * PB, "gain_moyen_pb": float(g.mean()) * PB, "n_periodes": n_blocs, "n_jours": int(n)}


def zone_controle(gains) -> dict:
    g = np.asarray(gains, dtype=np.float64)
    if g.shape[0] < 20:
        return {"ok": False, "raison": f"zone de contrôle trop courte ({g.shape[0]} journées)"}
    bas, haut = stats.intervalle(g)
    return {"ok": bool(g.mean() > 0), "gain_moyen_pb": float(g.mean()) * PB, "ic90_pb": [bas * PB, haut * PB],
            "part_journees_gagnantes": float((g > 0).mean()), "n_jours": int(g.shape[0])}


def reglages_voisins(champion, voisins: list[dict], sans_voisin: str | None = None) -> dict:
    g0 = float(np.mean(np.asarray(champion, dtype=np.float64)))
    if not voisins:
        if sans_voisin and len(sans_voisin.strip()) >= 20:
            return {"ok": True, "raison": "aucun réglage chiffré : " + sans_voisin.strip(), "n_voisins": 0}
        return {"ok": False, "raison": "aucun réglage voisin testé", "n_voisins": 0}
    lignes = []
    invalides = []
    par_param: dict[str, set] = {}
    for v in voisins:
        nom = str(v["parametre"])
        vc, vv = float(v["valeur_champion"]), float(v["valeur"])
        entier = float(vc).is_integer() and float(vv).is_integer() and abs(vv - vc) == 1
        ecart = abs(vv - vc) / abs(vc) if vc != 0 else float("inf")
        if not entier and not (ECART_MIN - 1e-9 <= ecart <= ECART_MAX + 1e-9):
            invalides.append(f"{nom}={vv} (champion {vc}) : écart {100 * ecart:.0f} % hors de [5 %, 25 %]")
            continue
        gm = float(np.mean(np.asarray(v["gains"], dtype=np.float64)))
        garde = bool(g0 > 0 and gm >= PART_GAIN * g0)
        lignes.append({"parametre": nom, "valeur": vv, "valeur_champion": vc, "gain_moyen_pb": gm * PB, "garde": garde})
        par_param.setdefault(nom, set()).add(-1 if vv < vc else 1)
    un_seul_cote = sorted(p for p, c in par_param.items() if len(c) < 2)
    part = float(np.mean([x["garde"] for x in lignes])) if lignes else 0.0
    ok = bool(lignes and not invalides and part >= PART_VOISINS - 1e-12 and g0 > 0)
    return {"ok": ok, "part_voisins_qui_tiennent": part, "gain_champion_pb": g0 * PB, "voisins": lignes,
            "voisins_invalides": invalides, "reglages_testes_d_un_seul_cote": un_seul_cote, "n_voisins": len(lignes)}


def juger(entree: dict, etape: int, noter_regard: bool = True) -> dict:
    p = par_periodes(entree["champion"])
    if noter_regard:
        scelle.noter_regard_controle(etape, "contrôle de stabilité de la porte")
    c = zone_controle(entree.get("controle", []))
    v = reglages_voisins(entree["champion"], entree.get("voisins", []), entree.get("sans_voisin"))
    return {"juge": "outils/stabilite.py", "etape": int(etape),
            "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "stable": bool(p["ok"] and c["ok"] and v["ok"]), "periodes": p, "controle": c, "voisins": v}


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--entree", required=True)
    a.add_argument("--sortie", required=True)
    a.add_argument("--etape", type=int, required=True)
    a.add_argument("--champion", default=None, help="fichier du champion (son empreinte est notée dans le rapport)")
    x = a.parse_args()
    brut = Path(x.entree).read_bytes()
    res = juger(json.loads(brut), x.etape)
    res["sha256_entree"] = hashlib.sha256(brut).hexdigest()
    if x.champion:
        res["sha256_champion"] = hashlib.sha256(Path(x.champion).read_bytes()).hexdigest()
    Path(x.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(x.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("STABLE" if res["stable"] else "PAS STABLE", json.dumps({k: res[k]["ok"] for k in ("periodes", "controle", "voisins")}))
    return 0 if res["stable"] else 1


if __name__ == "__main__":
    sys.exit(main())
