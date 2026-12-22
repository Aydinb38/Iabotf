"""Points 6 a 8 sur la duree : depart a froid contre un calcul d'un seul tenant sur trois ans de vraies bougies, vitesse et memoire."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np

from . import bougies, essai_variables, series, variables
from .heures import numero
from .primitives import serie
from .variables import NOMS

ANNEES = ("DE30", [(y, m) for y in (2022, 2023, 2024) for m in range(1, 13)], "US500")
SIX_ANS_JOURS = 2192


def second_indice(sym: str, debut: str, fin: str) -> dict:
    """Bougies du laboratoire du second indice (les variables « autre » ne lisent que les heures et les clotures)."""
    from labo import barres
    from labo.donnees import acces
    m = barres.bougies_m1(acces.charger_milieu(sym, debut, fin, "socle portable : second indice"))
    n = len(m["t"])
    return {"t": m["t"], "o": m["o"], "h": m["h"], "l": m["l"], "c": m["c"], "n": m["nt"], "hau": np.zeros(n, np.int64),
            "bai": np.zeros(n, np.int64), "sm": np.zeros(n), "sx": np.zeros(n), "sd": np.zeros(n)}


def lire_annees():
    """Trois ans de vraies bougies (zone de recherche), un mois de ticks a la fois ; second indice par blocs de trois mois."""
    sym, mois, autre = ANNEES
    b = bougies.du_laboratoire(sym, mois)
    T = []
    for q in range(0, len(mois), 3):
        (y0, m0), (y1, m1) = mois[q], mois[q + 2]
        T.append(second_indice(autre, f"{y0}-{m0:02d}-01", f"{y1 + (m1 == 12):04d}-{m1 % 12 + 1:02d}-01"))
    return b, bougies.assembler(T)


def annees(b: dict, bT: dict, n_froid: int = 200, n_avenir: int = 60) -> dict:
    sym, mois, autre = ANNEES
    S, T = serie(numero(sym), b), serie(numero(autre), bT)
    t0 = time.time()
    froid = essai_variables.depart_a_froid(S, T, n_froid, 50)
    a = int(np.searchsorted(S.jour, S.jour[-1] - 60))              # avenir : sur les deux derniers mois, pour ne pas recopier trois ans
    futur = essai_variables.avenir(essai_variables.couper(S, a, len(S.t)), T, n_avenir, 51)
    return {"indice": sym, "second_indice": autre, "mois": [f"{y}-{m:02d}" for y, m in mois], "bougies": len(S.t), "bougies_second_indice": len(T.t),
            "journees": int(np.unique(S.jour).size), "duree_s": round(time.time() - t0), "depart_a_froid": froid, "avenir": {"egalites": futur}}


def _mesurer(S, T, a: int, b: int, pas: int = 100_000):
    """Temps de toute la table entre deux bougies, par morceaux ; rend (secondes, secondes par ligne de la table)."""
    par, t0 = {}, time.perf_counter()
    for x in range(a, b, pas):
        c = {}
        variables.evaluer(S, T, x, min(x + pas, b), chrono=c)
        for k, v in c.items():
            par[k] = par.get(k, 0.0) + v
    return time.perf_counter() - t0, par


def _memoire(cle: str) -> int:
    """Memoire du processus en Mo : VmRSS maintenant, VmHWM la plus grande depuis la remise a zero."""
    return next(int(x.split()[1]) // 1024 for x in Path("/proc/self/status").read_text().splitlines() if x.startswith(cle))


def vitesse() -> dict:
    """Un mois (30 jours, apres 40 jours d'historique) puis six ans d'un indice, ticks et prix fabriques : une minute sur 50 absente."""
    b = series.fabriquer("USTEC", "2019-01-01", SIX_ANS_JOURS, 90, pas=1e-4)
    bT = series.fabriquer("US500", "2019-01-01", SIX_ANS_JOURS, 91, depart=4000.0, pas=1e-4)
    S, T = serie(numero("USTEC"), b), serie(numero("US500"), bT)
    del b, bT
    variables._boucles.clear()
    t0 = time.perf_counter()
    variables.evaluer(S, T, 60_000, 60_010)
    compilation = time.perf_counter() - t0
    a, z = np.searchsorted(S.t, S.t[0] + np.array([40, 70]) * 86400)
    mois = min((_mesurer(S, T, int(a), int(z)) for _ in range(3)), key=lambda x: x[0])
    Path("/proc/self/clear_refs").write_text("5")                  # remet le maximum a zero
    avant = _memoire("VmRSS")
    six, par = _mesurer(S, T, 0, len(S.t))
    plus_haut = _memoire("VmHWM")
    return {"compilation_s": round(compilation, 1), "mois": {"bougies": int(z - a), "secondes": round(mois[0], 2), "us_par_bougie": round(mois[0] / (z - a) * 1e6, 1),
                                                          "memoire_des_colonnes_mo": round((z - a) * len(NOMS) * 8 / 1e6, 1)},
            "six_ans": {"bougies": len(S.t), "secondes": round(six, 1), "us_par_bougie": round(six / len(S.t) * 1e6, 1),
                        "memoire_si_toutes_les_colonnes_sont_gardees_mo": round(len(S.t) * len(NOMS) * 8 / 1e6),
                        "memoire_ajoutee_par_le_calcul_mo": plus_haut - avant, "bougies_des_deux_indices_mo": round(sum(x.nbytes for x in [*S[1:], *T[1:]]) / 1e6),
                        "bougies_par_morceau": 100_000},
            "lignes_les_plus_lentes_us_par_bougie": {k: round(v / len(S.t) * 1e6, 2) for k, v in sorted(par.items(), key=lambda x: -x[1])[:12]}}
