"""JUGE — comparaison d'un candidat avec le champion en place, sur les MÊMES journées (§5, « Décider »).

    garde si le score monte au-delà du bruit ; sinon, annule entièrement.

* Les deux listes d'ordres passent par le juge du score (outils/score.py) : une pratique interdite = candidat rejeté.
* Les gains du jour sont alignés journée par journée ; l'écart est jugé par bootstrap stationnaire apparié
  (outils/stats.py, borne basse à 10 %) : « au-delà du bruit » si cette borne est > 0.
* Départage (§3) : si l'écart est dans le bruit et que le candidat n'est pas plus bas, il ne gagne que s'il fait
  plus de trades gagnants par jour.
* Tout ce qui recule (nombre de trades, win rate, journées gagnantes, perte maximale, dépendance aux meilleurs
  jours) est listé dans « reculs » : quand deux objectifs s'opposent, le gain du jour tranche (§2), mais le recul
  est écrit noir sur blanc dans le rapport du tour.

    python outils/comparer.py --candidat c.parquet --champion h.parquet --jours jours.npy --sortie rapports/etape3/t012_cmp.json
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import score, stats  # noqa: E402

RESUME = ["score", "gain_jour_moyen_pb", "trades_par_jour", "gagnants_par_jour", "win_rate", "win_rate_equilibre",
          "part_journees_gagnantes", "perte_max", "sharpe_jour", "n_trades", "n_jours",
          "gain_jour_sans_5pct_meilleurs_trades_pb", "gain_jour_sans_5pct_meilleurs_jours_pb"]
SUIVIS = [("trades_par_jour", +1), ("gagnants_par_jour", +1), ("win_rate", +1), ("part_journees_gagnantes", +1),
          ("perte_max", +1), ("gain_jour_sans_5pct_meilleurs_jours_pb", +1)]      # +1 : plus grand = mieux


def empreinte_fichier(chemin: str | Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def aligner(jours_a, gains_a, jours_b, gains_b) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    tous = np.union1d(np.asarray(jours_a, np.int64), np.asarray(jours_b, np.int64))
    ga = np.zeros(tous.shape[0])
    gb = np.zeros(tous.shape[0])
    ga[np.searchsorted(tous, jours_a)] = gains_a
    gb[np.searchsorted(tous, jours_b)] = gains_b
    return tous, ga, gb


def comparer(tr_candidat: pd.DataFrame, tr_champion: pd.DataFrame, jours) -> dict:
    """Renvoie la décision ('candidat' ou 'champion') et toutes les mesures."""
    sc = score.calculer(tr_candidat, jours, detail=True)
    sh = score.calculer(tr_champion, jours, detail=True)
    res: dict = {"juge": "outils/comparer.py", "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if sc.get("verdict") != "OK":
        res.update({"decision": "champion", "raison": "candidat rejeté par le juge du score",
                    "raisons_rejet": sc.get("raisons", []), "candidat": {"verdict": sc.get("verdict")},
                    "champion": {k: sh.get(k) for k in RESUME} if sh.get("verdict") == "OK" else {"verdict": sh.get("verdict")}})
        return res
    if sh.get("verdict") != "OK":
        res.update({"decision": "candidat", "raison": "champion rejeté par le juge du score",
                    "raisons_rejet": sh.get("raisons", []), "candidat": {k: sc.get(k) for k in RESUME},
                    "champion": {"verdict": sh.get("verdict")}})
        return res
    _, gc, gh = aligner(sc["_jours"], sc["_gains"], sh["_jours"], sh["_gains"])
    cmp_ = stats.comparaison_appariee(gc, gh)
    choix = score.departager(sc, sh, cmp_)
    reculs = []
    for cle, signe in SUIVIS:
        a, b = sc.get(cle), sh.get(cle)
        if a is None or b is None or not (np.isfinite(a) and np.isfinite(b)):
            continue
        if signe * (a - b) < -1e-12:
            reculs.append({"mesure": cle, "champion": float(b), "candidat": float(a)})
    if choix == "a":
        raison = "score au-delà du bruit" if (cmp_["au_dela_du_bruit"] and sc["score"] > sh["score"]) \
            else "écart dans le bruit, mais plus de trades gagnants par jour (règle du §3)"
    else:
        raison = "pas d'amélioration au-delà du bruit"
    res.update({
        "decision": "candidat" if choix == "a" else "champion", "raison": raison,
        "comparaison": {"ecart_moyen_pb": cmp_["ecart_moyen"] * score.PB, "borne_basse_pb": cmp_["borne_basse"] * score.PB,
                        "proba_meilleur": cmp_["proba_meilleur"], "au_dela_du_bruit": cmp_["au_dela_du_bruit"],
                        "niveau": cmp_["niveau"]},
        "candidat": {k: sc.get(k) for k in RESUME}, "champion": {k: sh.get(k) for k in RESUME}, "reculs": reculs,
    })
    return res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--candidat", required=True)
    p.add_argument("--champion", required=True)
    p.add_argument("--jours", required=True)
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    jours = np.load(a.jours) if a.jours.endswith(".npy") else np.array(json.loads(Path(a.jours).read_text()))
    res = comparer(score.lire_table(a.candidat), score.lire_table(a.champion), jours)
    res["entrees"] = {"candidat": a.candidat, "champion": a.champion, "jours": a.jours,
                      "sha256_candidat": empreinte_fichier(a.candidat), "sha256_champion": empreinte_fichier(a.champion),
                      "sha256_jours": empreinte_fichier(a.jours)}
    Path(a.sortie).parent.mkdir(parents=True, exist_ok=True)
    Path(a.sortie).write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("decision", "raison") if k in res}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
