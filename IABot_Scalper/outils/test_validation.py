"""Tests de outils/validation.py (bootstrap par blocs, trades sautes, t de Newey-West, DSR)."""
import math
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validation as V  # noqa: E402


def test_dsr_exemple_de_bailey_et_lopez_de_prado():
    # SR annualise 2,5 sur 1 250 jours, 100 essais, variance annualisee 0,5, asymetrie -3, kurtosis 10 : 0,9004
    assert abs(V.dsr(2.5 / math.sqrt(250), 1250, 100, 0.5 / 250, -3.0, 10.0) - 0.9004) < 1e-4


def test_chemin_independant_identique_a_lannexe_b():
    rets = [0.001 * i for i in range(-20, 30)]
    a = V.tirer_chemin(rets, 50, 1, 0.0, random.Random(4))
    rnd = random.Random(4)
    b = [rets[rnd.randrange(len(rets))] for _ in range(50)]   # tirage de l'annexe B, sans trade saute
    assert a == b


def test_trades_sautes_ne_raccourcissent_pas_les_chemins():
    rets = [0.001 * ((i % 7) - 3) for i in range(300)]
    rnd = random.Random(9)
    for bloc in (1, 20, 60):
        for _ in range(50):
            assert len(V.tirer_chemin(rets, 300, bloc, 0.10, rnd)) == 300


def test_blocs_consecutifs_et_circulaires():
    rets = list(range(100))
    x = V.tirer_chemin(rets, 95, 20, 0.0, random.Random(2))
    for k in range(0, 95, 20):
        b = x[k:k + 20]
        assert all(v == (u + 1) % 100 for u, v in zip(b, b[1:]))
    assert V.bloc_effectif(60, 1444) == 60
    assert V.bloc_effectif(60, 100) == 20 and V.bloc_effectif(60, 3) == 1


def test_t_newey_west():
    rnd = random.Random(1)
    iid = [rnd.gauss(0.05, 1.0) for _ in range(3000)]
    n = len(iid)
    t0 = st_t = sum(iid) / n / math.sqrt(sum((v - sum(iid) / n) ** 2 for v in iid) / n / n)
    assert abs(V.t_hac(iid, 0) - t0) < 1e-9
    assert abs(V.t_hac(iid, 60) / st_t - 1.0) < 0.25          # sans autocorrelation : proche du t classique
    # regimes persistants : le t de Newey-West est nettement plus petit que le t classique
    reg = [(0.3 if (i // 150) % 2 == 0 else -0.2) + rnd.gauss(0, 1.0) for i in range(3000)]
    m = sum(reg) / len(reg)
    t_cl = m / math.sqrt(sum((v - m) ** 2 for v in reg) / len(reg) / len(reg))
    assert V.t_hac(reg, 60) < 0.7 * t_cl


def test_monte_carlo_blocs_plus_prudent_si_autocorrelation():
    rnd = random.Random(3)
    rets = [0.005 * ((0.25 if (i // 100) % 2 == 0 else -0.15) + rnd.gauss(0, 1.0)) for i in range(1500)]
    mc1 = V.monte_carlo(rets, 400, 0.0, 20.0, seed=5, bloc=1)
    mc60 = V.monte_carlo(rets, 400, 0.0, 20.0, seed=5, bloc=60)
    assert mc1["bloc"] == 1 and mc60["bloc"] == 60
    assert mc60["dd_p95_%"] > mc1["dd_p95_%"]


def test_cli_bloc_et_skip_invalides(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text("close_time,direction,volume,gross_pnl,commission,swap,net_pnl\n"
                 "2026.01.05 15:00:00,-1,0.1,5,-0.5,0,4.5\n2026.01.06 15:00:00,-1,0.1,-3,-0.5,0,-3.5\n",
                 encoding="utf-8")
    for extra in (["--bloc", "0"], ["--skip", "0.95"]):
        with pytest.raises(SystemExit) as e:
            V.main([str(p), "--depot", "1000", "--essais", "1"] + extra)
        assert e.value.code == 2
