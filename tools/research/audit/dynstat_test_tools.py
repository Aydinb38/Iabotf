"""Tests of the dynstat_* helpers (statistical audit of oprdyn).  Only data/idx_dv is read.

    python3 -m pytest tools/research/audit/dynstat_test_tools.py -q -p no:cacheprovider
"""
import copy
import math
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dynstat_common as C  # noqa: E402
import dynstat_02_placebos as P2  # noqa: E402
import dynstat_04_deflated_sharpe as P4  # noqa: E402

Dn = C.Dn


@pytest.fixture(scope="module")
def B():
    return C.Base()


@pytest.fixture(scope="module")
def TR(B):
    return B.run(period="ALL")


# ---------------------------------------------------------------------------------------------------------------------
# pure helpers
# ---------------------------------------------------------------------------------------------------------------------
def test_measures_on_a_hand_made_series():
    x = np.array([0.10, -0.50, 0.20, 0.0])
    assert C.max_dd(x) == pytest.approx(0.5)                       # 1.10 -> 0.55
    assert C.max_dd(np.array([0.1, 0.1])) == 0.0
    assert C.max_dd(np.array([[0.1, -0.2], [-0.5, 1.0]])) == pytest.approx([0.2, 0.5])
    assert C.cagr(np.array([0.21]), 2.0) == pytest.approx(0.1)     # 1.21 over two years
    y = np.array([0.01, -0.01, 0.02, 0.0])
    assert C.sharpe(y) == pytest.approx(y.mean() / y.std(ddof=1) * math.sqrt(252))
    assert C.sharpe(np.zeros(5)) == 0.0
    assert C.pctile_of(3.0, [1, 2, 3, 4]) == pytest.approx(62.5)   # two below + half of the tie
    assert C.pctile_of(9.0, [1, 2, 3, 4]) == 100.0


def test_stationary_bootstrap_indices():
    rng = np.random.default_rng(1)
    n, mb = 1000, 10
    idx = C.boot_indices(n, mb, 400, rng)
    assert idx.shape == (400, n) and idx.min() >= 0 and idx.max() < n
    step = (idx[:, 1:] - idx[:, :-1]) % n
    cont = (step == 1).mean()                                       # a block continues with probability 1 - 1/mb (+ chance)
    assert abs(cont - (1 - 1 / mb + 1 / mb / n)) < 0.003
    assert abs(idx.mean() - (n - 1) / 2) < 5 and np.bincount(idx.ravel(), minlength=n).min() > 250      # uniform coverage, circular
    iid = C.boot_indices(n, 1, 200, np.random.default_rng(2))
    assert abs((((iid[:, 1:] - iid[:, :-1]) % n) == 1).mean() - 1 / n) < 0.002
    short = C.boot_indices(n, mb, 50, np.random.default_rng(3), size=37)
    assert short.shape == (50, 37)


def test_bootstrap_interval_covers_a_known_sharpe():
    """iid normal returns with a true annual Sharpe of 1: the 90 % percentile interval must contain it in about 90 % of
    the samples (binomial tolerance on 300 samples)."""
    rng = np.random.default_rng(7)
    n, true_sr = 1000, 1.0
    hit = 0; reps = 300
    for _ in range(reps):
        x = rng.normal(true_sr / math.sqrt(252) * 0.01, 0.01, n)
        idx = C.boot_indices(n, 10, 400, rng)
        y = x[idx]
        sh = y.mean(axis=1) / y.std(axis=1, ddof=1) * math.sqrt(252)
        lo, hi = np.quantile(sh, [0.05, 0.95])
        hit += lo <= true_sr <= hi
    assert 0.84 <= hit / reps <= 0.95, hit / reps


def test_psr_and_expected_maximum():
    assert P4.psr(0.0, 1000, 0.0, 3.0) == pytest.approx(0.5)
    assert P4.psr(0.1, 401, 0.0, 3.0) == pytest.approx(float(__import__("scipy").stats.norm.cdf(0.1 * 20 / math.sqrt(1 + 0.5 * 0.01))))
    assert P4.psr(0.1, 401, -1.0, 6.0) < P4.psr(0.1, 401, 0.0, 3.0) < P4.psr(0.1, 401, 1.0, 3.0)        # skew / tails
    assert P4.expected_max(1, 0.5) == 0.0
    rng = np.random.default_rng(0)
    mc = rng.normal(0, 1, (20000, 250)).max(axis=1).mean()          # expected maximum of 250 unskilled trials
    assert P4.expected_max(250, 1.0) == pytest.approx(mc, rel=0.02)
    assert P4.expected_max(250, 0.04) == pytest.approx(0.2 * P4.expected_max(250, 1.0))
    assert P4.min_trl(0.05, 0.0, 3.0, 0.1) == float("inf")


# ---------------------------------------------------------------------------------------------------------------------
# helpers that touch the engine
# ---------------------------------------------------------------------------------------------------------------------
def test_data_stops_before_the_holdout(B):
    assert pd.Timestamp(int(B.dn.ts[-1]), unit="s") < C.HOLDOUT_START
    assert os.path.basename(C.IDX_DV) == "idx_dv"


def test_author_numbers_are_reproduced(B):
    exp = {"DESIGN": (1427, 3.68, 1.11), "VALID": (899, 4.57, 1.53)}
    for p, (n, bp, sr) in exp.items():
        tr = B.run(period=p)
        dr = B.daily(tr, p)
        st = C.summary(dr, tr)
        assert st["trades"] == n and round(st["avg_bp"], 2) == bp and round(st["sharpe"], 2) == sr
        assert round(Dn.perf(dr)["sharpe"], 2) == sr                 # same convention as the engine's own measure


def test_fast_path_is_the_engine(B, TR):
    F = C.Fast(B)
    day, ret = F.run(B.ub, B.lb, B.masks["ALL"])
    assert len(day) == len(TR) and (day == TR["day_idx"].values).all() and np.array_equal(ret, TR["ret"].values)
    s, n = F.day_sums(B.ub, B.lb, B.masks["ALL"])
    s2, n2 = B.day_sums(TR)
    assert np.allclose(s, s2, atol=1e-15) and (n == n2).all()
    # another parameter set goes through the same way
    tr2 = B.run(period="ALL", step=60, xstep=60, trail=1)
    d2, r2 = F.run(B.ub, B.lb, B.masks["ALL"], step=60, xstep=60, trail=1)
    assert np.array_equal(r2, tr2["ret"].values) and len(tr2) != len(TR)


def test_periods_are_independent(B, TR):
    """Running a period alone gives the trades of that period inside the full run (no state crosses a day)."""
    for p in ("DESIGN", "VALID"):
        a = B.run(period=p)
        b = C.split_tr(TR, p)
        assert len(a) == len(b) and np.array_equal(a["ret"].values, b["ret"].values)


def test_mirror_returns(B, TR):
    rl, rs = P2.mirror_returns(B, TR)
    d = TR["dir"].values
    assert np.array_equal(np.where(d == 1, rl, rs), TR["ret"].values)
    v = B.S.v
    i_in = TR["in_idx"].values
    cost = -(rl + rs)                                               # a long and a short on the same bars lose both spreads
    assert (cost > -1e-12).all()
    assert np.median(cost) * 1e4 == pytest.approx(2 * 0.5, abs=0.15)  # 'now' model: 0.5 bp median spread, paid twice
    reg = TR["reason"].values != 5                                   # regular exits: sold at the bid open of the exit bar
    i_out = np.searchsorted(v["ts"], TR["exit_ts"].values)
    assert np.allclose(((1 + rl) * (v["o"][i_in] + v["so"][i_in]))[reg], v["o"][i_out][reg], rtol=1e-12)
    assert np.allclose(((1 - rs) * v["o"][i_in])[reg], (v["o"][i_out] + v["so"][i_out])[reg], rtol=1e-12)
    assert reg.sum() > 2300 and (~reg).sum() == 5


def test_fake_session_code_path_reproduces_the_real_open(B, TR):
    """The fake-open machinery of placebo (c), pointed at the real open, must give the audited strategy."""
    d2 = copy.copy(B.dn); d2._views = {}; d2.open_min = 570
    S2 = Dn.Session(d2)
    F2 = C.Fast(B, S2)
    u, lo = S2.noise_bands(14, 1.0, gap=True)
    s, n = F2.day_sums(u, lo, B.masks["ALL"] & B.S.ok, first=600, open_min=570)
    s0, n0 = B.day_sums(TR)
    assert (n == n0).all() and np.allclose(s, s0, atol=1e-15)


def test_extra_cost_is_a_pure_subtraction(B, TR):
    F = C.Fast(B)
    s0, n0 = F.day_sums(B.ub, B.lb, B.masks["ALL"])
    s1, n1 = F.day_sums(B.ub, B.lb, B.masks["ALL"], slip_bps=1.0)   # 1 bp on each of the two fills
    assert (n1 == n0).all()
    assert (s0.sum() - s1.sum()) / n0.sum() * 1e4 == pytest.approx(2.0, abs=0.02)
    s2, n2 = F.day_sums(B.ub, B.lb, B.masks["ALL"], sp_mult=3.0)
    assert (n2 == n0).all() and s2.sum() < s0.sum()


def test_sizing_uses_only_past_closes(B):
    """Exposure of day d = min(4, 2 % / std of the 14 daily returns that end at the previous session's close)."""
    S = B.S
    ok = np.flatnonzero(S.ok)
    closes = S.close[ok]
    lev = B.lev()
    for j in (100, 500, 1500, len(ok) - 1):
        r = closes[j - 14:j] / closes[j - 15:j - 1] - 1.0            # the last of these returns ends at session j-1
        assert lev[ok[j]] == pytest.approx(min(4.0, 0.02 / r.std(ddof=1)), rel=1e-9)
