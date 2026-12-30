"""Contrôles du simulateur de la boucle n°2 (lab2.py) sur des bougies fabriquées à la main."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oprlib as L   # noqa: E402
import lab2 as B     # noqa: E402

T0 = int(pd.Timestamp("2021-03-01 14:30", tz="UTC").timestamp())     # lundi 1er mars 2021, 9h30 à New York


def make(bars, spread=1.0, t0=T0, step=60, symbol="US100"):
    """bars : liste de (o, h, l, c). Spread constant, une bougie par minute."""
    a = np.array(bars, dtype=float)
    df = pd.DataFrame({"ts": t0 + step * np.arange(len(a)), "o": a[:, 0], "h": a[:, 1], "l": a[:, 2], "c": a[:, 3]})
    for k in ("so", "sh", "sl", "sc"):
        df[k] = spread
    df["vol"] = 1.0
    d = L.Data(symbol, df, "America/New_York", 570, 960)
    d.dix = np.repeat(np.arange(len(d.i0)), d.i1 - d.i0).astype(np.int64)
    d.key = d.dix * 1440 + d.mod
    return d


FLAT = (100, 100, 100, 100)


def one(d, **kw):
    tr = B.brackets(d, [0], **kw)
    assert len(tr) == 1
    return tr.iloc[0]


def test_market_long_pays_the_spread_and_exits_on_time():
    d = make([FLAT, (100, 101, 100, 101), (101, 102, 101, 102), (102, 102, 102, 102)])
    t = one(d, side=1, stop=0.0, exit_at=3)
    assert t.entry == 101.0 and t.exit == 102.0 and t.reason == 3          # achat à l'ask (100 + 1), vente au bid
    assert t.ret == pytest.approx(1 / 101)


def test_market_short_buys_back_at_the_ask():
    d = make([FLAT, (100, 100, 99, 99), (99, 99, 98, 98), (98, 98, 98, 98)])
    t = one(d, side=-1, stop=0.0, exit_at=3)
    assert t.entry == 100.0 and t.exit == 99.0                              # rachat à 98 + 1
    assert t.ret == pytest.approx(0.01)


def test_long_stop_fills_at_the_stop_and_at_the_open_on_a_gap():
    d = make([FLAT, (100, 100, 100, 100), (100, 100, 97, 98), FLAT, FLAT])
    t = one(d, side=1, stop=98.0, exit_at=4)
    assert t.reason == 1 and t.exit == 98.0 and t.exit_bar == 2
    d = make([FLAT, (100, 100, 100, 100), (96, 97, 95, 96), FLAT, FLAT])
    t = one(d, side=1, stop=98.0, exit_at=4)
    assert t.reason == 1 and t.exit == 96.0                                 # ouverture sous le stop : sortie à l'ouverture


def test_short_stop_uses_the_ask():
    d = make([FLAT, (100, 100, 100, 100), (100, 101.2, 100, 100), FLAT, FLAT], spread=1.0)
    t = one(d, side=-1, stop=102.0, exit_at=4)
    assert t.reason == 1 and t.exit == 102.0                                # bid 101,2 + spread 1 = ask 102,2 >= 102
    d = make([FLAT, (100, 100, 100, 100), (100, 100.9, 100, 100), FLAT, FLAT], spread=1.0)
    t = one(d, side=-1, stop=102.0, exit_at=4)
    assert t.reason == 3                                                    # ask 101,9 : pas touché


def test_target_and_same_minute_conflict():
    d = make([FLAT, (100, 100, 100, 100), (100, 104, 100, 103), FLAT, FLAT])
    t = one(d, side=1, stop=97.0, tp=103.0, exit_at=4)
    assert t.reason == 2 and t.exit == 103.0
    d = make([FLAT, (100, 100, 100, 100), (100, 104, 96, 100), FLAT, FLAT])
    assert one(d, side=1, stop=97.0, tp=103.0, exit_at=4).reason == 1       # pessimiste : le stop d'abord
    d = make([FLAT, (100, 100, 100, 100), (100, 104, 96.5, 100), FLAT, FLAT])
    assert one(d, side=1, stop=97.0, tp=103.0, exit_at=4, pess=False).reason == 1   # chemin : le plus proche d'abord (bas à 3,5 < haut à 4)
    d = make([FLAT, (100, 100, 100, 100), (100, 103.2, 96, 100), FLAT, FLAT])
    assert one(d, side=1, stop=97.0, tp=103.0, exit_at=4, pess=False).reason == 2   # haut à 3,2 < bas à 4 : l'objectif d'abord


def test_limit_buy():
    # ask = bid + 1 ; limite d'achat à 99 : servie quand l'ask touche 99, soit bid 98
    d = make([FLAT, (100, 100, 98.5, 99), (99, 99, 98, 98.5), (98.5, 100, 98.5, 100), FLAT, FLAT])
    t = one(d, side=1, kind=1, px=99.0, stop=95.0, tp=0.0, fill_until=3, exit_at=5)
    assert t.entry_bar == 2 and t.entry == 99.0
    # non servie si l'ask ne descend pas jusqu'au prix
    d = make([FLAT, (100, 100, 98.5, 99), (99, 99, 98.1, 98.5), FLAT, FLAT])
    assert len(B.brackets(d, [0], side=1, kind=1, px=99.0, stop=95.0, fill_until=2, exit_at=4)) == 0
    # objectif sur la minute d'entrée : seulement si la minute clôture au-delà
    d = make([FLAT, (100, 100.5, 98, 99), FLAT, FLAT])
    t = one(d, side=1, kind=1, px=99.0, stop=95.0, tp=100.2, fill_until=1, exit_at=3)
    assert t.reason == 3                                                    # le haut à 100,5 a pu précéder l'entrée
    d = make([FLAT, (100, 100.5, 98, 100.3), FLAT, FLAT])
    t = one(d, side=1, kind=1, px=99.0, stop=95.0, tp=100.2, fill_until=1, exit_at=3)
    assert t.reason == 2 and t.exit == 100.2
    # stop sur la minute d'entrée : certain (pour aller au stop le prix passe par la limite)
    d = make([FLAT, (100, 100, 94, 96), FLAT, FLAT])
    t = one(d, side=1, kind=1, px=99.0, stop=95.0, fill_until=1, exit_at=3)
    assert t.reason == 1 and t.exit == 95.0


def test_stop_entry_buy():
    d = make([FLAT, (100, 101.5, 100, 101), (101, 101, 101, 101), FLAT, FLAT])
    t = one(d, side=1, kind=2, px=102.0, stop=99.0, fill_until=2, exit_at=4)
    assert t.entry_bar == 1 and t.entry == 102.0                            # ask 102,5 >= 102
    t = one(d, side=1, kind=2, px=102.0, stop=99.0, fill_until=2, exit_at=4, slip_bps=10)
    assert t.entry == pytest.approx(102.0 * 1.001)
    # stop de protection sur la minute d'entrée : compté (pessimiste)
    d = make([FLAT, (100, 101.5, 98.5, 101), FLAT, FLAT])
    t = one(d, side=1, kind=2, px=102.0, stop=99.0, fill_until=1, exit_at=3)
    assert t.reason == 1


def test_single_position_at_a_time():
    d = make([FLAT, FLAT, FLAT, FLAT, FLAT, FLAT, FLAT])
    tr = B.brackets(d, [0, 1, 4], side=1, stop=0.0, exit_at=[4, 5, 6])
    assert list(tr.sig) == [0, 4]                                           # le signal 1 arrive pendant le premier trade
    tr = B.brackets(d, [0, 1, 4], side=1, stop=0.0, exit_at=[4, 5, 6], single=False)
    assert list(tr.sig) == [0, 1, 4]


def test_financing_counts_the_weekend():
    fri = int(pd.Timestamp("2021-03-05 20:55", tz="UTC").timestamp())      # vendredi 15h55 à New York
    mon = int(pd.Timestamp("2021-03-08 14:30", tz="UTC").timestamp())      # lundi 9h30
    df = pd.DataFrame({"ts": [fri, fri + 60, mon, mon + 60], "o": 100.0, "h": 100.0, "l": 100.0, "c": 100.0, "so": 0.0, "sh": 0.0, "sl": 0.0, "sc": 0.0, "vol": 1.0})
    d = L.Data("US100", df, "America/New_York", 570, 960)
    d.dix = np.repeat(np.arange(len(d.i0)), d.i1 - d.i0).astype(np.int64); d.key = d.dix * 1440 + d.mod
    f = B.financing(d, [0], [2], 1, markup=0.025)
    assert f[0] == pytest.approx(3 * (0.0008 + 0.025) / 360)               # 3 nuits, taux de mars 2021 : 0,08 %
    assert B.financing(d, [0], [1], 1)[0] == 0.0                           # même journée : rien
    fs = B.financing(d, [0], [2], -1, markup=0.025)
    assert fs[0] == pytest.approx(3 * ((0.025 - 0.0008) / 360 + 0.009 / 365))
    tr = B.hold(d, [0], [2], 1)
    assert tr.ret.iloc[0] == pytest.approx(-f[0])


def test_daily_sizing():
    d = make([FLAT, (100, 101, 100, 101), (101, 102, 101, 102), (102, 102, 102, 102)], spread=0.0)
    tr = B.brackets(d, [0], side=1, stop=99.0, exit_at=3)
    r = B.daily(d, tr, start="2021-01-01", end="2022-01-01")
    assert len(r) == 1 and r.iloc[0] == pytest.approx(0.02)
    r = B.daily(d, tr, sizing="risk", risk=0.005, start="2021-01-01", end="2022-01-01")
    assert r.iloc[0] == pytest.approx(0.02 * 0.5)                           # stop à 1 % -> exposition 0,5
    r = B.daily(d, tr, sizing="risk", risk=0.5, lev_cap=20.0, start="2021-01-01", end="2022-01-01")
    assert r.iloc[0] == pytest.approx(0.02 * 20)                            # plafond x20


def test_bench_reads_nothing_after_2023():
    d = B.load("US100")
    assert str(d.days[-1]) < "2024-01-01"
    assert str(B.v1_daily().index[-1].date()) < "2024-01-01"
