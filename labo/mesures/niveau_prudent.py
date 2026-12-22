"""Mesure — quel quantile du bootstrap donne une borne basse vraiment prudente ?

On fabrique des séries de gains du jour SANS aucun gain vrai (moyenne exactement nulle), avec les défauts que l'on
attend d'un scalpeur : beaucoup de petits gains et de rares grosses pertes, journées liées entre elles, les deux à la
fois, queues épaisses, agitation qui change par périodes. Pour chaque série, on calcule la borne basse du juge
(outils/stats.py) à plusieurs niveaux, et l'on compte combien de fois elle est > 0 : ce sont des faux gains.

Le juge emploie deux niveaux : un pour les séries courtes (moins de `stats.JOURS_NIVEAU_PRUDENT` journées), un pour les
autres. Chacun est mesuré aux deux bouts de son domaine : le minimum de journées pour annoncer un score, la durée de la
zone scellée (140) et la limite ; puis la limite et la durée de la marche en avant (1 250).
Niveau retenu : le plus grand dont la part de faux gains, PLUS deux erreurs de mesure, reste sous 5 % dans tous les
scénarios. Un cas plus dur (pertes très rares et journées très liées à la fois) est mesuré à part, sans servir au choix :
c'est une limite connue, écrite dans `limites`. Le rapport porte l'empreinte de outils/stats.py et de cette mesure : il ne vaut que pour ces fichiers-là.

    python -m labo.mesures.niveau_prudent        → rapports/etape1/niveau_prudent.json (environ dix minutes, un cœur)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import empreintes, score, stats  # noqa: E402

NIVEAUX = (0.05, 0.03, 0.025, 0.02, 0.015, 0.0125, 0.01, 0.0075, 0.005)
GRAINE = 20261219
FAUX_GAINS_MAX = 0.05
LIMITE = stats.JOURS_NIVEAU_PRUDENT
MESURES = {score.JOURS_MIN: 6000, 140: 6000, LIMITE: 6000, 1250: 3000}       # journées → séries par scénario
COURTES, LONGUES = (score.JOURS_MIN, 140, LIMITE), (LIMITE, 1250)


def _trades(rng, forme, par_jour, p_gain):
    """Gain de chaque journée : `par_jour` trades (loi de Poisson), +1 avec la probabilité p_gain, sinon la perte qui
    annule le gain moyen."""
    k = rng.poisson(par_jour, size=forme)
    g = rng.binomial(k, p_gain)
    return g - (k - g) * (p_gain / (1.0 - p_gain))


def _liees(x, phi):
    """Chaque journée garde une part `phi` de la précédente ; les 50 premières servent à l'amorce."""
    x = x.astype(np.float64)
    for i in range(1, x.shape[1]):
        x[:, i] += phi * x[:, i - 1]
    return x[:, 50:]


def _agitation(rng, forme):
    phase = rng.uniform(0, 2 * np.pi, size=(forme[0], 1))
    return np.where(np.sin(np.arange(forme[1]) / 9.0 + phase) > 0.6, 3.0, 1.0) * _trades(rng, forme, 10, 0.9)


SCENARIOS = {
    "normale_independante": lambda rng, s, n: rng.normal(size=(s, n)),
    "journees_liees_0.3": lambda rng, s, n: _liees(rng.normal(size=(s, n + 50)), 0.3),
    "journees_liees_0.5": lambda rng, s, n: _liees(rng.normal(size=(s, n + 50)), 0.5),
    "queues_epaisses_student_3": lambda rng, s, n: rng.standard_t(3, size=(s, n)),
    "scalpeur_90pct_gagnants_20_trades": lambda rng, s, n: _trades(rng, (s, n), 20, 0.90),
    "scalpeur_95pct_gagnants_5_trades": lambda rng, s, n: _trades(rng, (s, n), 5, 0.95),
    "scalpeur_98pct_gagnants_10_trades": lambda rng, s, n: _trades(rng, (s, n), 10, 0.98),
    "scalpeur_95pct_et_journees_liees_0.3": lambda rng, s, n: _liees(_trades(rng, (s, n + 50), 5, 0.95), 0.3),
    "scalpeur_98pct_et_journees_liees_0.3": lambda rng, s, n: _liees(_trades(rng, (s, n + 50), 10, 0.98), 0.3),
    "agitation_par_periodes_et_pertes_lourdes": lambda rng, s, n: _agitation(rng, (s, n)),
}


LIMITES = {"scalpeur_98pct_et_journees_liees_0.5": lambda rng, s, n: _liees(_trades(rng, (s, n + 50), 10, 0.98), 0.5)}


def mesurer(n: int, n_sim: int, n_tirages: int = 2000, scenarios: dict = SCENARIOS) -> dict:
    """Part de faux gains par scénario et par niveau, sur `n_sim` séries de `n` journées."""
    res = {}
    for k, (nom, tirer) in enumerate(scenarios.items()):
        x = np.ascontiguousarray(tirer(np.random.default_rng((GRAINE, n, k)), n_sim, n), dtype=np.float64)
        faux = np.zeros(len(NIVEAUX))
        for i in range(n_sim):
            faux += np.quantile(stats.moyennes_bootstrap(x[i], n_tirages=n_tirages, graine=stats.GRAINE + i), NIVEAUX) > 0
        res[nom] = {f"{nv:g}": float(v) / n_sim for nv, v in zip(NIVEAUX, faux)}
    return res


def _borne_du_pire(mesures: dict, durees) -> dict:
    """Par niveau : la plus grande part de faux gains, augmentée de deux erreurs de mesure."""
    def borne(p: float, n_sim: int) -> float:
        return p + 2.0 * float(np.sqrt(p * (1.0 - p) / n_sim))
    return {f"{nv:g}": max(borne(v[f"{nv:g}"], mesures[str(n)]["n_series_par_scenario"])
                           for n in durees for v in mesures[str(n)]["faux_gains"].values()) for nv in NIVEAUX}


def main() -> int:
    mesures, limites = {}, {}
    for n, n_sim in MESURES.items():
        m = mesurer(n, n_sim)
        limites[str(n)] = mesurer(n, n_sim, scenarios=LIMITES)
        mesures[str(n)] = {"n_series_par_scenario": n_sim, "faux_gains": m,
                           "erreur_type_a_5pct": float(np.sqrt(0.05 * 0.95 / n_sim))}
        print(f"{n} journées ({n_sim} séries par scénario) — part de faux gains selon le niveau")
        print("  " + " " * 44 + "  ".join(f"{nv:>6g}" for nv in NIVEAUX))
        for nom, v in {**m, **{f"(limite) {k}": v for k, v in limites[str(n)].items()}}.items():
            print(f"  {nom:<44}" + "  ".join(f"{100 * v[f'{nv:g}']:5.1f}%" for nv in NIVEAUX), flush=True)
    pires = {"court": _borne_du_pire(mesures, COURTES), "long": _borne_du_pire(mesures, LONGUES)}
    retenus = {k: max((nv for nv in NIVEAUX if v[f"{nv:g}"] <= FAUX_GAINS_MAX), default=0.0) for k, v in pires.items()}
    res = {
        "juge": "labo/mesures/niveau_prudent.py", "niveaux": list(NIVEAUX), "mesures": mesures, "limites": limites,
        "faux_gains_max": FAUX_GAINS_MAX, "jours_min_pour_un_score": score.JOURS_MIN, "limite_series_courtes": LIMITE,
        "pire_scenario_plus_deux_erreurs": pires,
        "niveau_retenu": retenus["long"], "niveau_du_juge": stats.NIVEAU_PRUDENT,
        "niveau_retenu_series_courtes": retenus["court"], "niveau_du_juge_series_courtes": stats.NIVEAU_PRUDENT_COURT,
        "conforme": bool(stats.NIVEAU_PRUDENT <= retenus["long"] and stats.NIVEAU_PRUDENT_COURT <= retenus["court"]),
        "empreintes": {f: empreintes.sha256(RACINE / f) for f in ("outils/stats.py", "labo/mesures/niveau_prudent.py")},
    }
    (RACINE / "rapports" / "etape1" / "niveau_prudent.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in pires.items():
        print(f"série {k}, pire scénario + 2 erreurs :", {nv: round(100 * x, 2) for nv, x in v.items()}, "→ niveau retenu", retenus[k])
    print("niveaux du juge", stats.NIVEAU_PRUDENT, stats.NIVEAU_PRUDENT_COURT, "| conforme", res["conforme"])
    return 0 if res["conforme"] else 1


if __name__ == "__main__":
    sys.exit(main())
