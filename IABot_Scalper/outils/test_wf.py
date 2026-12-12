#!/usr/bin/env python3
"""Tests de wf.py (regle 'a plat') et de feat.drop_short_sessions."""
import numpy as np

import feat
import wf


def test_flat_when_no_positive_is():
    t_in = np.arange(0, 400 * 86400, 86400, dtype=np.int64)
    neg = {"t_in": t_in, "t_out": t_in + 60, "r": np.full(len(t_in), -0.1)}
    wins = wf.windows(0, int(t_in[-1]), 6, 3, 3)
    det, r, t, wfe, share = wf.walk_forward([neg, neg], (2,), wins, min_trades_is=10)
    assert len(r) == 0 and det["a_plat"].all(), det
    pos = {"t_in": t_in, "t_out": t_in + 60, "r": np.where(np.arange(len(t_in)) % 2 == 0, 0.5, -0.1)}
    det, r, t, wfe, share = wf.walk_forward([neg, pos], (2,), wins, min_trades_is=10)
    assert len(r) > 0 and not det["a_plat"].any() and (det["choix"] == 1).all(), det
    print("ok test_flat_when_no_positive_is")


def test_drop_short_sessions():
    L = 390
    rows = []
    for day, nbar in ((0, 390), (1, 200), (2, 390), (3, 385)):   # jour 1 : demi-seance ; jour 3 : finit 5 min tot
        for k in range(nbar):
            rows.append((day, k))
    day = np.array([r[0] for r in rows])
    k = np.array([r[1] for r in rows])
    S = {"sess": day.copy(), "k": k.copy(), "sopen": np.ones(len(k)), "vwap": np.ones(len(k)),
         "shi": np.ones(len(k)), "slo": np.ones(len(k))}
    S2, nd = feat.drop_short_sessions(S, L)
    assert nd == 1, nd
    assert np.all(S2["sess"][day == 1] == -1) and np.all(np.isnan(S2["vwap"][day == 1]))
    assert set(np.unique(S2["sess"][day != 1])) == {0, 1, 2}
    assert np.all(S2["sess"][day == 2] == 1) and np.all(S2["sess"][day == 3] == 2)
    print("ok test_drop_short_sessions")


if __name__ == "__main__":
    test_flat_when_no_positive_is()
    test_drop_short_sessions()
    print("tous les tests passent")
