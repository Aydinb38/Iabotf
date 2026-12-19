"""Mesure — quel quantile du bootstrap donne une borne basse vraiment prudente ?

On fabrique des séries de gains du jour SANS aucun gain vrai (moyenne exactement nulle), avec les défauts que l'on
attend d'un scalpeur : beaucoup de petits gains et de rares grosses pertes, journées liées entre elles, queues épaisses,
agitation qui change par périodes. Pour chaque série, on calcule la borne basse du juge (outils/stats.py) à plusieurs
niveaux, et l'on compte combien de fois elle est > 0 : ce sont des faux gains.
Le niveau retenu est le plus grand pour lequel aucun scénario ne dépasse 5 % de faux gains (marge d'échantillonnage
comprise) sur 140 journées — la durée de la zone scellée — et sur 1 250 journées — celle de la marche en avant.

    python -m labo.mesures.niveau_prudent        → rapports/etape1/niveau_prudent.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from outils import stats  # noqa: E402

NIVEAUX = (0.05, 0.04, 0.03, 0.025, 0.02, 0.01)
GRAINE = 20261219


def _trades(rng, n, par_jour, p_gain, gain, perte):
    """Somme de `par_jour` trades par jour (loi de Poisson) : +gain avec la probabilité p_gain, −perte sinon."""
    k = rng.poisson(par_jour, size=n)
    g = rng.binomial(k, p_gain)
    return g * gain - (k - g) * perte


def series(rng, n: int) -> dict:
    """Une série par scénario ; toutes ont une moyenne vraie nulle."""
    e = rng.normal(0.0, 1.0, size=n + 50)
    ar = np.empty(n + 50)
    ar[0] = e[0]
    for i in range(1, n + 50):
        ar[i] = 0.3 * ar[i - 1] + e[i]
    regime = np.where(np.sin(np.arange(n) / 9.0 + rng.uniform(0, 6.28)) > 0.6, 3.0, 1.0)     # agitation par périodes
    scal = _trades(rng, n, 20, 0.9, 1.0, 9.0)
    return {
        "normale_independante": rng.normal(0.0, 1.0, size=n),
        "journees_liees_ar_0.3": ar[50:],
        "scalpeur_90pct_gagnants_20_trades": scal,
        "scalpeur_95pct_gagnants_5_trades": _trades(rng, n, 5, 0.95, 1.0, 19.0),
        "scalpeur_98pct_gagnants_10_trades": _trades(rng, n, 10, 0.98, 1.0, 49.0),
        "queues_epaisses_student_3": rng.standard_t(3, size=n),
        "agitation_par_periodes_et_pertes_lourdes": regime * _trades(rng, n, 10, 0.9, 1.0, 9.0),
    }


def mesurer(n: int, n_sim: int, n_tirages: int) -> dict:
    rng = np.random.default_rng(GRAINE + n)
    faux = {}
    for s in range(n_sim):
        for nom, x in series(rng, n).items():
            d = stats.moyennes_bootstrap(x.astype(np.float64), n_tirages=n_tirages, graine=stats.GRAINE + s)
            q = np.quantile(d, NIVEAUX)
            f = faux.setdefault(nom, np.zeros(len(NIVEAUX)))
            f += q > 0
    return {nom: {f"{nv:g}": float(v) / n_sim for nv, v in zip(NIVEAUX, f)} for nom, f in faux.items()}


def main() -> int:
    res = {"juge": "labo/mesures/niveau_prudent.py", "niveaux": list(NIVEAUX), "mesures": {}}
    for n, n_sim in ((140, 6000), (1250, 2500)):
        m = mesurer(n, n_sim, 2000)
        res["mesures"][str(n)] = {"n_series_par_scenario": n_sim, "faux_gains": m,
                                  "erreur_type_a_5pct": float(np.sqrt(0.05 * 0.95 / n_sim))}
        print(f"{n} journées ({n_sim} séries par scénario) — part de faux gains selon le niveau")
        print("  " + " " * 44 + "  ".join(f"{nv:>6g}" for nv in NIVEAUX))
        for nom, v in m.items():
            print(f"  {nom:<44}" + "  ".join(f"{100 * v[f'{nv:g}']:5.1f}%" for nv in NIVEAUX), flush=True)
    pire = {f"{nv:g}": max(max(v[f"{nv:g}"] for v in res["mesures"][k]["faux_gains"].values()) for k in res["mesures"])
            for nv in NIVEAUX}
    retenu = max((nv for nv in NIVEAUX if pire[f"{nv:g}"] <= 0.05), default=min(NIVEAUX))
    res["pire_scenario_par_niveau"] = pire
    res["niveau_retenu"] = retenu
    res["niveau_du_juge"] = stats.NIVEAU_PRUDENT
    res["conforme"] = bool(stats.NIVEAU_PRUDENT <= retenu)
    out = RACINE / "rapports" / "etape1" / "niveau_prudent.json"
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("pire scénario par niveau :", {k: round(100 * v, 2) for k, v in pire.items()}, "→ niveau retenu", retenu,
          "| niveau du juge", stats.NIVEAU_PRUDENT, "| conforme", res["conforme"])
    return 0 if res["conforme"] else 1


if __name__ == "__main__":
    sys.exit(main())
