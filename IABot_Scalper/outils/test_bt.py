"""Tests unitaires du moteur bt.py (cas synthetiques a resultat connu).  python3 test_bt.py"""
import numpy as np

import bt

COST0 = dict(comm=0.0, slip=0.0, slip_stop=0.0)


def bars(rows, sp=0.0, t0=0):
    a = np.array(rows, float)
    n = len(a)
    return {"t": t0 + 60 * np.arange(n, dtype=np.int64), "o": a[:, 0], "h": a[:, 1], "l": a[:, 2],
            "c": a[:, 3], "sp": np.full(n, sp)}


def close(a, b, tol=1e-9):
    assert abs(a - b) < tol, (a, b)


def test_tp_long():
    d = bars([[100, 100, 100, 100], [100, 100.5, 99.8, 100.4], [100.4, 102.1, 100.3, 102]])
    tr = bt.run(d, [1], [1], [1.0], [2.0], COST0)
    close(tr["r"][0], 2.0)
    assert tr["code"][0] == bt.EX_TP


def test_sl_first_same_bar():
    d = bars([[100, 100, 100, 100], [100, 100, 100, 100], [100, 103, 98, 100]])
    tr = bt.run(d, [1], [1], [1.0], [2.0], COST0)
    close(tr["r"][0], -1.0)
    assert tr["code"][0] == bt.EX_SL


def test_gap_through_stop():
    d = bars([[100, 100, 100, 100], [100, 100.2, 99.9, 100], [97, 97.5, 96.5, 97]])
    tr = bt.run(d, [1], [1], [1.0], [0.0], COST0)
    close(tr["r"][0], -3.0)


def test_short_uses_ask():
    # spread 0.2 : vente au bid 100, stop a 101 touche quand ask = h + sp >= 101 -> h >= 100.8
    d = bars([[100, 100, 100, 100], [100, 100, 100, 100], [100, 100.85, 99.9, 100.1]], sp=0.2)
    tr = bt.run(d, [1], [-1], [1.0], [0.0], COST0)
    close(tr["r"][0], -1.0)
    # TP short a 99 : touche quand ask <= 99 -> l <= 98.8
    d2 = bars([[100, 100, 100, 100], [100, 100, 100, 100], [100, 100.1, 98.85, 99], [99, 99, 98.75, 98.8]], sp=0.2)
    tr2 = bt.run(d2, [1], [-1], [1.0], [1.0], COST0)
    close(tr2["r"][0], 1.0)
    assert tr2["x"][0] == 3


def test_long_pays_spread():
    d = bars([[100, 100, 100, 100], [100, 100, 100, 100], [100, 101.3, 99.95, 101.2]], sp=0.3)
    tr = bt.run(d, [1], [1], [1.0], [1.0], COST0)   # entree 100.3, TP 101.3
    close(tr["r"][0], 1.0)
    close(tr["entry"][0], 100.3)


def test_commission():
    d = bars([[100, 100, 100, 100], [100, 100, 100, 100], [100, 102.5, 99.5, 102]])
    tr = bt.run(d, [1], [1], [1.0], [2.0], dict(comm=0.1, slip=0.0, slip_stop=0.0))
    close(tr["r"][0], 2.0 - 0.1)


def test_partial_and_be():
    # +1R atteint (partiel 50 %), break-even a +1R verrouille 0 R, puis retour a l'entree
    d = bars([[100, 100, 100, 100], [100, 101.2, 99.9, 101], [101, 101.1, 99.5, 99.6]])
    tr = bt.run(d, [1], [1], [1.0], [3.0], COST0, be_r=1.0, be_lock_r=0.0, partial_r=1.0, partial_frac=0.5)
    close(tr["r"][0], 0.5)
    assert tr["code"][0] == bt.EX_BE


def test_eod_exit():
    # tod_off=0, sortie a 00:03 (180 s) : barres a 0,60,120,180,240 s
    d = bars([[100, 100, 100, 100], [100, 100.1, 99.9, 100], [100, 100.2, 99.9, 100.1],
              [100.5, 100.6, 100.4, 100.5], [100.5, 100.6, 100.4, 100.5]])
    tr = bt.run(d, [1], [1], [1.0], [0.0], COST0, exit_tod=180)
    close(tr["r"][0], 0.5)
    assert tr["code"][0] == bt.EX_EOD and tr["x"][0] == 3


def test_one_at_a_time():
    d = bars([[100, 100, 100, 100]] * 3 + [[100, 102.5, 99.9, 102]] + [[102, 102, 102, 102]] * 3)
    tr = bt.run(d, [1, 2, 5], [1, 1, 1], [1.0, 1.0, 1.0], [2.0, 2.0, 2.0], COST0)
    assert len(tr["r"]) == 2, tr["e"]   # le 2e signal (barre 2) est ignore : position ouverte jusqu'a la barre 3


def test_trailing():
    d = bars([[100, 100, 100, 100], [100, 102.0, 99.9, 101.9], [101.9, 103.0, 101.8, 102.9],
              [102.9, 102.9, 101.4, 101.5]])
    tr = bt.run(d, [1], [1], [1.0], [0.0], COST0, trail_start_r=1.0, trail_dist_r=1.5)
    # meilleur = +3R (103) -> stop a +1.5R (101.5) touche barre 3
    close(tr["r"][0], 1.5)
    assert tr["code"][0] == bt.EX_TRAIL


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)
    print("tous les tests passent")
