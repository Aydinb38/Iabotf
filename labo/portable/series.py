"""Series d'essai : bougies fabriquees, tirees au sort avec une graine ecrite, et series difficiles. Aucune donnee de marche."""
from __future__ import annotations

import numpy as np

from labo import horaires
from outils import temps

from .bougies import JAMAIS
from .heures import numero
from .primitives import BRUTES, serie

GRAINE = 20261231


def _heures(g, sym: str, debut: str, jours: int, absentes: float, longs_trous: int) -> np.ndarray:
    """Minutes ou le courtier est ouvert, moins une part tiree au sort et quelques longs trous (de 5 minutes a 3 jours)."""
    a = temps.secondes_depuis_date(debut)
    t = np.arange(a, a + jours * 86400, 60, dtype=np.int64)
    t = t[horaires.ouvert(sym, t)]
    garde = g.random(t.size) >= absentes
    for _ in range(longs_trous):
        i = int(g.integers(0, t.size))
        garde[i:i + int(np.exp(g.uniform(np.log(5), np.log(4300))))] = False
    return t[garde]


def _prix(g, n: int, depart: float, pas: float, grille: float) -> dict:
    """Marche au hasard sur une grille (prix milieu = nombre entier de demi-centiemes), bougies coherentes."""
    c = depart * np.exp(np.cumsum(g.standard_t(4, n) * pas))
    c = np.maximum(np.round(c / grille), 1.0)
    o = np.maximum(np.concatenate([c[:1], c[:-1]]) + np.round(g.standard_normal(n) * depart * pas * 0.3 / grille), 1.0)
    h = np.maximum(o, c) + np.floor(g.exponential(depart * pas * 0.5 / grille, n))
    b = np.maximum(np.minimum(o, c) - np.floor(g.exponential(depart * pas * 0.5 / grille, n)), 1.0)
    return {"o": o * grille, "h": h * grille, "l": b * grille, "c": c * grille}


def _ticks(g, n: int, spread: float) -> dict:
    nt = 1 + g.geometric(0.02, n)
    hau = g.binomial(nt - 1, 0.4)
    sx = np.round(spread * (1 + g.exponential(0.5, n)), 2)
    sm = spread * (0.8 + 0.2 * g.random(n))
    return {"n": nt, "hau": hau, "bai": g.binomial(nt - 1 - hau, 0.6), "sm": sm, "sx": np.maximum(sx, sm), "sd": sm}


def fabriquer(sym: str, debut: str, jours: int, graine: int, depart=18000.0, pas=2e-4, grille=0.005, absentes=0.02, longs_trous=6) -> dict:
    g = np.random.default_rng([GRAINE, graine])
    t = _heures(g, sym, debut, jours, absentes, longs_trous)
    return provisoires({"t": t} | _prix(g, t.size, depart, pas, grille) | _ticks(g, t.size, depart * 1e-4), graine)


def provisoires(b: dict, graine: int) -> dict:
    """Clotures provisoires (bougies.py) sur une bougie sur vingt : le dernier tick est suspect et ne sera juge que par un tick de la bougie
    suivante, ou d'une minute d'avant elle (tick retire, minute sans bougie). Une sur trois n'existait pas encore sans ce tick."""
    g = np.random.default_rng([GRAINE, graine, 2])
    t, n = b["t"], b["t"].size
    ecart = np.concatenate([np.diff(t) // 60, [1]])
    tj = t + 60 * (1 + np.floor(g.random(n) * ecart).astype(np.int64))
    tj[-1:] = JAMAIS
    cp = np.where(g.random(n) < 1 / 3, np.nan, b["c"] * np.where(g.random(n) < 0.5, 0.996, 1.004))
    doute = g.random(n) < 0.05
    return b | {"cp": np.where(doute, cp, b["c"]), "tj": np.where(doute, tj, t)}


def difficile(genre: str, graine: int) -> dict:
    b = fabriquer("USTEC", "2024-02-20", 30, graine)
    g = np.random.default_rng([GRAINE, graine, 1])
    n = b["t"].size
    prix = ("o", "h", "l", "c")
    if genre == "prix constant":
        for k in prix:
            b[k] = np.full(n, 17000.25)
        b["n"], b["hau"], b["bai"] = np.ones(n, np.int64), np.zeros(n, np.int64), np.zeros(n, np.int64)
    elif genre == "presque constant":
        saut = np.cumsum(g.random(n) < 0.002) * 0.005
        for k in prix:
            b[k] = 17000.0 + saut
    elif genre == "zeros":
        for k in (*prix, "sm", "n", "hau", "bai"):
            b[k] = np.where(g.random(n) < 0.02, 0, b[k])
        bloc = slice(n // 2, n // 2 + 3000)
        for k in prix:
            b[k][bloc] = 0.0
    elif genre == "enormes":
        for k in prix:
            b[k] = b[k] * np.where(g.random(n) < 0.3, 1e304, 1e300)
    elif genre == "minuscules":
        for k in prix:
            b[k] = b[k] * np.where(g.random(n) < 0.3, 1e-312, 1e-300)
    elif genre == "ordres de grandeur melanges":
        for k in prix:
            b[k] = 10.0 ** g.uniform(-300, 300, n)
    else:
        raise ValueError(genre)
    return provisoires(b, graine)


GENRES = ("prix constant", "presque constant", "zeros", "enormes", "minuscules", "ordres de grandeur melanges")
COURTES = (1, 2, 16, 400)
NOMS_SERIES = ("hasard USTEC 2024-02-20", "hasard DE30 2023-10-10", "hasard HK50 2022-03-01", "hasard AUS200 2021-09-20", "hasard USTEC 2024-10-14",
               "peu de ticks UK100", "pas de seance principale CA60", "hors du calendrier embarque", *GENRES, *(f"historique de {n} bougies" for n in COURTES))


def toutes() -> dict:
    """{nom: (serie, second indice)}. Le second indice cote a d'autres minutes que le premier."""
    def s(sym, b):
        return serie(numero(sym), b)
    r = {}
    for k, (sym, debut, autre) in enumerate((("USTEC", "2024-02-20", "US500"), ("DE30", "2023-10-10", "USTEC"), ("HK50", "2022-03-01", "JP225"),
                                             ("AUS200", "2021-09-20", "USTEC"), ("USTEC", "2024-10-14", "DE30"))):
        nom = f"hasard {sym} {debut}"
        r[nom] = s(sym, fabriquer(sym, debut, 32, 10 + k)), s(autre, fabriquer(autre, debut, 32, 30 + k, depart=5000.0, absentes=0.1))
    r["peu de ticks UK100"] = (s("UK100", fabriquer("UK100", "2024-05-01", 60, 50, absentes=0.6, longs_trous=25)),
                               s("DE30", fabriquer("DE30", "2024-05-01", 60, 51, absentes=0.5, longs_trous=25)))
    r["pas de seance principale CA60"] = s("CA60", fabriquer("CA60", "2024-06-01", 30, 52)), s("USTEC", fabriquer("USTEC", "2024-06-01", 30, 53))
    r["hors du calendrier embarque"] = (s("USTEC", fabriquer("USTEC", "2030-12-01", 45, 54)), s("US500", fabriquer("US500", "2030-12-01", 45, 55)))
    for k, genre in enumerate(GENRES):
        r[genre] = s("USTEC", difficile(genre, 60 + k)), s("US500", difficile(genre, 80 + k))
    court = fabriquer("USTEC", "2024-04-01", 3, 70)
    for n in COURTES:
        b = {k: v[:n] for k, v in court.items()}
        r[f"historique de {n} bougies"] = s("USTEC", b), s("US500", {k: v[: max(1, n // 2)] for k, v in court.items()})
    return r


assert set(BRUTES) == {"t", "o", "h", "l", "c", "n", "hau", "bai", "sm", "sx", "sd", "cp", "tj"}
