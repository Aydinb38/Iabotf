"""Tests du cycle 3 (jambe S de 30 minutes, regle << aucun ordre a 08:30 New York >>, voisinage par variante,
garde du holdout) sur donnees synthetiques."""
import json
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import exp_c2  # noqa: E402
import strat_fix as sf  # noqa: E402
from test_fix import COST, SPEC, local_min, synth  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SPEC3 = json.load(open(os.path.join(ROOT, "docs", "prereg_cycle3.json"), encoding="utf-8"))


def in_ranges(t, ranges):
    m = np.zeros(len(t), bool)
    for a, b in ranges:
        m |= (t >= data.ts(a)) & (t < data.ts(b))
    return m


def test_leg_lengths():
    assert sf.leg_length("S", SPEC3) == 30 and sf.leg_length("L", SPEC3) == 15
    assert sf.leg_length("S", SPEC) == 15 and sf.leg_length("L", SPEC) == 15
    assert sf.leg_length("S", SPEC3, {"S": 20}) == 20 and sf.leg_length("L", SPEC3, {"S": 20}) == 15
    assert sf.leg_length("S", SPEC3, 10) == 10 and sf.leg_length("L", SPEC3, 10) == 10


def test_leg_windows_cycle3():
    assert sf.leg_window("S", 855, 30, SPEC3) == ("frankfurt", 825, "frankfurt", 855)
    assert sf.leg_window("S", 840, 30, SPEC3) == ("frankfurt", 810, "frankfurt", 840)
    # plus de table de remplacement : la regle generale (08:30 NY) s'applique jour par jour
    assert sf.leg_window("L", 855, 15, SPEC3) == ("frankfurt", 855, "frankfurt", 870)
    assert sf.leg_window("L", 840, 15, SPEC3) == ("frankfurt", 840, "frankfurt", 855)


def test_new_regime_s30_entry_moves_to_1331_only_in_mismatch_weeks():
    for start, mism in (("2021-02-01", [("2021-03-15", "2021-03-27")]),
                        ("2021-09-20", [("2021-11-01", "2021-11-06")])):
        d = synth(start=start, n_days=80)
        tr = sf.leg_trades(d, COST, "S", SPEC3, "EURUSD")
        mm = in_ranges(tr["t_in"], mism)
        assert mm.sum() >= 4 and (~mm).sum() > 20
        lm, ny = local_min(tr["t_in"]), local_min(tr["t_in"], "ny")
        assert np.all(lm[mm] == 811) and np.all(ny[mm] == 511)          # 13:31 Berlin = 08:31 NY
        assert np.all(lm[~mm] == 810) and np.all(ny[~mm] == 450)        # 13:30 Berlin = 07:30 NY
        ok = tr["code"] != 0
        assert np.all(local_min(tr["t_out"])[ok] == 840)                # sortie 14:00 inchangee
        assert np.all(local_min(tr["t_in"], "ny") != 510) and np.all(local_min(tr["t_out"], "ny")[ok] != 510)


def test_old_regime_l15_exit_moves_to_1429_only_outside_mismatch_weeks():
    d = synth(start="2015-02-02", n_days=80)
    tr = sf.leg_trades(d, COST, "L", SPEC3, "EURUSD")
    mm = in_ranges(tr["t_in"], [("2015-03-09", "2015-03-28")])
    ok = tr["code"] != 0
    assert (mm & ok).sum() >= 8 and (~mm & ok).sum() > 20
    lo, ny = local_min(tr["t_out"]), local_min(tr["t_out"], "ny")
    assert np.all(lo[~mm & ok] == 869) and np.all(ny[~mm & ok] == 509)   # 14:29 Berlin = 08:29 NY
    assert np.all(lo[mm & ok] == 870) and np.all(ny[mm & ok] == 570)     # 14:30 Berlin = 09:30 NY
    assert np.all(local_min(tr["t_in"]) == 855)
    # cycle 2 : remplacement 14:30 -> 14:29 toutes les semaines (inchange)
    tr2 = sf.leg_trades(d, COST, "L", SPEC, "EURUSD")
    ok2 = tr2["code"] != 0
    assert np.all(local_min(tr2["t_out"])[ok2] == 869)


def test_old_regime_s30_window():
    d = synth(start="2015-02-02", n_days=80)
    tr = sf.leg_trades(d, COST, "S", SPEC3, "EURUSD")
    assert np.all(local_min(tr["t_in"]) == 825)
    ok = tr["code"] != 0
    assert np.all(local_min(tr["t_out"])[ok] == 855)


def test_s30_contains_the_15min_pressure_in_both_regimes():
    for start in ("2015-05-04", "2021-02-01"):
        d = synth(start=start, n_days=120, w_bp=3.0, seed=9)
        tr = sf.leg_trades(d, COST, "S", SPEC3, "EURUSD")
        # derive injectee sur [A-15, A) uniquement : la fenetre de 30 min la contient (y compris 13:31)
        assert abs(np.mean(tr["rw_bp"]) - 3.0) < 1.0
        assert tr["r"].mean() > 0.05


def test_neighbour_grids():
    g9 = exp_c2.neighbour_grid(SPEC3, "C9")
    g10 = exp_c2.neighbour_grid(SPEC3, "C10")
    g2 = exp_c2.neighbour_grid(SPEC, "C8")
    assert len(g9) == 8 and len(g10) == 26 and len(g2) == 8
    assert {"L": {"S": 30}, "k": 3.0} not in g9
    assert {"L": {"S": 30, "L": 15}, "k": 3.0} not in g10
    assert {"L": {"S": 40, "L": 10}, "k": 2.4} in g10
    assert all(isinstance(x["L"], int) for x in g2) and {"L": 15, "k": 3.0} not in g2
    assert exp_c2.n_essais(SPEC3) == 187 and exp_c2.n_essais(SPEC) == 185


def test_holdout_guard_scans_every_reports_folder():
    old = exp_c2.ROOT
    try:
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "reports", "c2"))
            os.makedirs(os.path.join(tmp, "reports", "c3"))
            exp_c2.ROOT = tmp
            assert exp_c2.holdout_already_touched() is None
            open(os.path.join(tmp, "reports", "c2", "holdout_C6.json"), "w").close()
            assert exp_c2.holdout_already_touched().endswith(os.path.join("reports", "c2"))
    finally:
        exp_c2.ROOT = old
    # le holdout a ete mesure une fois (reports/c2/holdout_C6.json) : la garde doit le voir
    assert exp_c2.holdout_already_touched().endswith(os.path.join("reports", "c2"))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
