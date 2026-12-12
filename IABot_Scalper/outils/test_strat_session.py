"""Tests synthetiques du simulateur 'zone de bruit' et du simulateur a sortie fixe (strat_session.py)."""
import numpy as np

import strat_session as ss

L = 390


def base(n_sess=1, price=100.0):
    n = L * n_sess
    o = np.full(n, price)
    h = o + 0.01
    lo = o - 0.01
    c = o.copy()
    sp = np.full(n, 0.02)
    sess = np.repeat(np.arange(n_sess), L)
    k = np.tile(np.arange(L), n_sess)
    ub = np.full(n, 100.5)
    lb = np.full(n, 99.5)
    vwap = np.full(n, 100.0)
    return o, h, lo, c, sp, sess, k, ub, lb, vwap


def run(o, h, lo, c, sp, sess, k, ub, lb, vwap, exit_mode=0, comm=0.0, slip=0.0, slip_stop=0.0, last_k=388):
    return ss._sim_noise(o, h, lo, c, sp, sess, k, ub, lb, vwap, 30, 30, last_k, 30, comm, slip, slip_stop,
                         exit_mode, True, True, 0.0, 0.01, False)


def test_long_eod():
    o, h, lo, c, sp, sess, k, ub, lb, vwap = base()
    c[29] = 101.0
    o[30:] = np.linspace(101.0, 102.0, L - 30)
    c[30:] = o[30:]
    h[30:] = o[30:] + 0.01
    lo[30:] = o[30:] - 0.01
    e, x, d, r, g, risk, code = run(o, h, lo, c, sp, sess, k, ub, lb, vwap)
    assert len(e) == 1 and e[0] == 30 and d[0] == 1 and code[0] == 4 and x[0] == 389, (e, x, d, code)
    entry = o[30] + sp[30]
    assert abs(g[0] - (o[389] - entry)) < 1e-12
    assert abs(risk[0] - (entry - 99.5)) < 1e-12


def test_decision_exit():
    o, h, lo, c, sp, sess, k, ub, lb, vwap = base()
    c[29] = 101.0
    o[30:59] = 101.0
    c[30:59] = 101.0
    h[30:59] = 101.01
    lo[30:59] = 100.99
    vwap[30:] = 100.2
    c[59] = 100.1           # sous max(ub=100.5, vwap=100.2) mais au-dessus de lb : sortie a l'ouverture de 60
    o[60:] = 100.1
    c[60:] = 100.1
    h[60:] = 100.11
    lo[60:] = 100.09
    e, x, d, r, g, risk, code = run(o, h, lo, c, sp, sess, k, ub, lb, vwap)
    assert len(e) == 1 and code[0] == 2 and x[0] == 60, (e, x, code)
    assert abs(g[0] - (100.1 - (101.0 + 0.02))) < 1e-12


def test_hard_stop_and_slippage():
    o, h, lo, c, sp, sess, k, ub, lb, vwap = base()
    c[29] = 101.0
    o[30:] = 101.0
    c[30:] = 101.0
    h[30:] = 101.01
    lo[30:] = 100.99
    lo[40] = 99.0           # traverse le stop dur (lb = 99.5) en cours de barre
    e, x, d, r, g, risk, code = run(o, h, lo, c, sp, sess, k, ub, lb, vwap, slip_stop=0.05)
    assert code[0] == 0 and x[0] == 40, (code, x)
    assert abs(g[0] - ((99.5 - 0.05) - 101.02)) < 1e-12
    assert abs(r[0] - g[0] / (101.02 - 99.5)) < 1e-12


def test_flip_to_short():
    o, h, lo, c, sp, sess, k, ub, lb, vwap = base()
    c[29] = 101.0
    o[30:59] = 101.0
    c[30:59] = 101.0
    h[30:59] = 101.01
    lo[30:59] = 100.99
    c[59] = 99.6            # cloture sous le stop suiveur et au-dessus de lb : sortie seulement
    o[60:89] = 99.6
    c[60:89] = 99.6
    h[60:89] = 99.61
    lo[60:89] = 99.59
    c[89] = 99.0            # cloture sous lb : entree vendeuse a l'ouverture de 90
    o[90:] = 99.0
    c[90:] = 99.0
    h[90:] = 99.01
    lo[90:] = 98.99
    e, x, d, r, g, risk, code = run(o, h, lo, c, sp, sess, k, ub, lb, vwap)
    assert list(d) == [1, -1] and e[1] == 90 and code[1] == 4, (d, e, code)
    # la vente sort au ask : o + sp
    assert abs(g[1] - (99.0 - (o[389] + sp[389]))) < 1e-12


def test_direct_flip():
    o, h, lo, c, sp, sess, k, ub, lb, vwap = base()
    c[29] = 101.0
    o[30:59] = 101.0
    c[30:59] = 101.0
    h[30:59] = 101.01
    lo[30:59] = 99.6        # ne touche pas lb (99.5)
    c[59] = 99.4            # sous lb a la decision : sortie du long ET entree vendeuse a l'ouverture de 60
    o[60:] = 99.4
    c[60:] = 99.4
    h[60:] = 99.41
    lo[60:] = 99.39
    lo[59] = 99.39          # touche lb dans la barre 59 -> stop dur d'abord (prudence)
    e, x, d, r, g, risk, code = run(o, h, lo, c, sp, sess, k, ub, lb, vwap)
    assert code[0] == 0 and x[0] == 59 and d[1] == -1 and e[1] == 60, (code, x, d, e)


def test_trailing_mode1():
    o, h, lo, c, sp, sess, k, ub, lb, vwap = base()
    c[29] = 101.0
    o[30:] = 101.0
    c[30:] = 101.0
    h[30:] = 101.01
    lo[30:] = 100.99
    vwap[59:] = 100.8       # a la decision de k=59 : stop suiveur = max(100.5, 100.8) = 100.8
    lo[70] = 100.7          # touche le stop suiveur (mode 1) mais pas le stop dur
    e, x, d, r, g, risk, code = run(o, h, lo, c, sp, sess, k, ub, lb, vwap, exit_mode=1)
    assert code[0] == 1 and x[0] == 70, (code, x)
    assert abs(g[0] - (100.8 - 101.02)) < 1e-12


def test_no_entry_after_last_k():
    o, h, lo, c, sp, sess, k, ub, lb, vwap = base()
    c[389 - 30] = 101.0     # decision a k=359 -> entree a 360, puis sortie fin de seance a 389
    o[360:] = 101.0
    c[360:] = 101.0
    h[360:] = 101.01
    lo[360:] = 100.99
    e, x, d, r, g, risk, code = run(o, h, lo, c, sp, sess, k, ub, lb, vwap)
    assert len(e) == 1 and e[0] == 360 and code[0] == 4 and x[0] == 389, (e, code, x)


def test_fixed_exit():
    n = 50
    o = np.full(n, 100.0)
    h = o + 0.01
    lo = o - 0.01
    c = o.copy()
    sp = np.full(n, 0.02)
    o[11:] = 101.0
    h[11:] = 101.01
    lo[11:] = 100.99
    e, x, r, g, code = ss.sim_fixed_exit(o, h, lo, c, sp, np.array([9]), np.array([1]), np.array([20]),
                                         np.array([0.5]), 0.01, 0.0, 0.0)
    assert e[0] == 10 and x[0] == 20 and code[0] == 2
    assert abs(g[0] - (101.0 - 100.02)) < 1e-12 and abs(r[0] - (g[0] - 0.01) / 0.5) < 1e-12
    lo[15] = 99.0
    e, x, r, g, code = ss.sim_fixed_exit(o, h, lo, c, sp, np.array([9]), np.array([1]), np.array([20]),
                                         np.array([0.5]), 0.0, 0.0, 0.0)
    assert code[0] == 0 and x[0] == 15 and abs(g[0] + 0.5) < 1e-12


def test_levels_tp_after_5min():
    n = 60
    o = np.full(n, 100.0)
    h = o + 0.01
    lo = o - 0.01
    c = o.copy()
    sp = np.full(n, 0.02)
    h[12] = 101.0          # objectif touche 2 minutes apres l'entree (11) : ignore (regle des 5 minutes)
    h[20] = 101.0          # touche a nouveau apres 9 minutes : sortie a l'objectif
    e, x, d, r, g, risk, code = ss.sim_levels(o, h, lo, c, sp, np.array([10]), np.array([1]), np.array([50]),
                                              np.array([99.0]), np.array([100.9]), np.array([0.0]),
                                              0.0, 0.0, 0.0, 0.1, 5)
    assert code[0] == 1 and x[0] == 20 and abs(g[0] - (100.9 - 100.02)) < 1e-12, (code, x, g)
    assert abs(risk[0] - (100.02 - 99.0)) < 1e-12


def test_levels_short_tp_r_and_stop():
    n = 60
    o = np.full(n, 100.0)
    h = o + 0.01
    lo = o - 0.01
    c = o.copy()
    sp = np.full(n, 0.02)
    lo[30] = 97.0          # vente a 100 (bid), stop 101 -> R = 1 ; objectif 2R = 98 (sortie au ask : l + sp <= 98)
    e, x, d, r, g, risk, code = ss.sim_levels(o, h, lo, c, sp, np.array([10]), np.array([-1]), np.array([50]),
                                              np.array([101.0]), np.array([np.nan]), np.array([2.0]),
                                              0.0, 0.0, 0.0, 0.1, 5)
    assert code[0] == 1 and abs(r[0] - 2.0) < 1e-12, (code, r)
    h[15] = 101.5          # le stop est touche avant
    e, x, d, r, g, risk, code = ss.sim_levels(o, h, lo, c, sp, np.array([10]), np.array([-1]), np.array([50]),
                                              np.array([101.0]), np.array([np.nan]), np.array([2.0]),
                                              0.0, 0.0, 0.0, 0.1, 5)
    assert code[0] == 0 and x[0] == 15 and abs(r[0] + 1.0) < 1e-12, (code, x, r)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("tous les tests passent")
