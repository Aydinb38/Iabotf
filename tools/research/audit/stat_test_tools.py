"""Tests of tools/research/audit/stat_tools.py.     run: python3 -m pytest tools/research/audit/stat_test_tools.py -q

The tests on real data (replay of the US100 trades of 2023) are skipped when data/idx/US100.parquet is missing.
"""
import math
import os
import sys

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import oprlib as L  # noqa: E402
import stat_tools as S  # noqa: E402

NY = "America/New_York"


# ---------------------------------------------------------------------------------------------------------------------
# synthetic data
# ---------------------------------------------------------------------------------------------------------------------
def make_data(days, spread=1.0):
    """days: {date string: [(minute of the New York day, o, h, l, c), ...]} -> oprlib.Data with a constant spread."""
    rows = []
    for dte, bars in days.items():
        base = pd.Timestamp(dte).tz_localize(NY)
        for m, o, h, l, c in bars:
            rows.append(dict(ts=int((base + pd.Timedelta(minutes=int(m))).tz_convert("UTC").timestamp()), o=float(o), h=float(h),
                             l=float(l), c=float(c)))
    df = pd.DataFrame(rows)
    for k in ("so", "sh", "sl", "sc"):
        df[k] = float(spread)
    df["vol"] = 1.0
    return L.apply_calendar(L.Data("TEST", df, NY, 570, 960))


OR = [(570, 100, 105, 99, 104), (571, 104, 104, 95, 96)] + [(m, 96, 101, 96, 100) for m in range(572, 585)]   # range 95-105


def flat(m0, m1, p):
    return [(m, p, p, p, p) for m in range(m0, m1)]


def T(dates, R, fill=100.0, D=1.0, **extra):
    n = len(R)
    d = {"date": pd.to_datetime(list(dates)), "R": np.asarray(R, dtype=float), "fill": np.full(n, float(fill)),
         "D": np.full(n, float(D)), "in_idx": np.arange(n)}
    d.update(extra)
    return pd.DataFrame(d)


def random_walk_data(n_days, seed, drift=0.0, vol=0.6, start="2023-01-03"):
    """n_days sessions 09:30-16:00 of M1 bars. drift != 0: after 09:45 each day trends up or down (random sign) by
    `drift` points per minute - a world where the first breakout is right."""
    rng = np.random.default_rng(seed)
    days = {}
    for d in pd.bdate_range(start, periods=n_days):
        p = 1000.0
        sign = 1.0 if rng.random() < 0.5 else -1.0
        bars = []
        for m in range(570, 960):
            mu = sign * drift if m >= 585 else 0.0
            steps = p + np.cumsum(rng.normal(mu / 4.0, vol / 2.0, 4))
            o, c = p, float(steps[-1])
            bars.append((m, o, max(o, float(steps.max())), min(o, float(steps.min())), c))
            p = c
        days[d.strftime("%Y-%m-%d")] = bars
    return make_data(days, spread=0.2)


# ---------------------------------------------------------------------------------------------------------------------
# daily series
# ---------------------------------------------------------------------------------------------------------------------
def test_daily_r_zero_days_same_day_sums_and_errors():
    tr = T(["2024-01-02", "2024-01-02", "2024-01-05"], [1.0, -0.5, 2.0])
    d = S.daily_r(tr, "2024-01-01", "2024-01-13")
    assert len(d) == 10 and list(d.index[:2].strftime("%Y-%m-%d")) == ["2024-01-01", "2024-01-02"]     # Mon-Fri days only
    assert d.loc["2024-01-02", "R"] == 0.5 and d.loc["2024-01-02", "n"] == 2 and d.loc["2024-01-05", "R"] == 2.0
    assert d["R"].sum() == 2.5 and d["n"].sum() == 3 and (d["R"] == 0).sum() == 8
    d2 = S.daily_r(tr)                                   # default period: first trade .. last trade
    assert len(d2) == 4 and d2["R"].sum() == 2.5
    with pytest.raises(ValueError):
        S.daily_r(tr, "2024-01-03", "2024-01-13")        # a trade before the period
    with pytest.raises(ValueError):
        S.daily_r(T(["2024-01-06"], [1.0]), "2024-01-01", "2024-01-13")     # Saturday
    assert S.daily_r(tr.iloc[:0], "2024-01-01", "2024-01-06")["R"].tolist() == [0.0] * 5


# ---------------------------------------------------------------------------------------------------------------------
# (a) stationary bootstrap
# ---------------------------------------------------------------------------------------------------------------------
def test_stationary_bootstrap_indices_structure():
    rng = np.random.default_rng(1)
    n = 500
    idx = S.stationary_bootstrap_indices(n, 10, 400, rng)
    assert idx.shape == (400, n) and idx.min() >= 0 and idx.max() == n - 1
    step = (idx[:, 1:] - idx[:, :-1]) % n
    cont = (step == 1).mean()                         # a block continues with probability 1 - 1/L (+ chance 1/(L n))
    assert cont == pytest.approx(0.9 + 0.1 / n, abs=0.005)
    runs = []                                         # block lengths are geometric with mean L
    for row in step[:50]:
        ln = 1
        for s in row:
            if s == 1:
                ln += 1
            else:
                runs.append(ln); ln = 1
    assert np.mean(runs) == pytest.approx(10.0, rel=0.1)
    counts = np.bincount(idx.ravel(), minlength=n)    # every observation is used equally often (circular wrap)
    assert counts.min() > 0.8 * counts.mean() and counts.max() < 1.2 * counts.mean()
    iid = S.stationary_bootstrap_indices(n, 1, 200, rng)
    assert (((iid[:, 1:] - iid[:, :-1]) % n) == 1).mean() < 0.01
    assert S.stationary_bootstrap_indices(n, 10, 3, rng, size=50).shape == (3, 50)
    a = S.stationary_bootstrap_indices(n, 5, 4, np.random.default_rng(9)); b = S.stationary_bootstrap_indices(n, 5, 4, np.random.default_rng(9))
    assert (a == b).all()                             # reproducible with the seed


def test_bootstrap_mean_ci_iid_equals_the_classical_interval():
    x = np.random.default_rng(2).normal(0.1, 1.0, 2000)
    ci = S.bootstrap_mean_ci(x, mean_block=1, n_boot=4000, seed=3)
    se = x.std(ddof=1) / math.sqrt(len(x))
    assert ci["mean"] == pytest.approx(x.mean()) and ci["se"] == pytest.approx(se, rel=0.06)
    assert ci["lo"] == pytest.approx(x.mean() - 1.96 * se, abs=0.2 * se) and ci["hi"] == pytest.approx(x.mean() + 1.96 * se, abs=0.2 * se)
    assert ci["p_le_0"] == pytest.approx(sps.norm.cdf(-x.mean() / se), abs=0.01)


def test_block_bootstrap_covers_an_autocorrelated_mean_where_the_iid_bootstrap_does_not():
    """AR(1) series with phi = 0.6 and a true mean of 0: the 90 % interval must contain 0 about 90 % of the time."""
    rng = np.random.default_rng(4)
    n, reps, hit_block, hit_iid = 600, 160, 0, 0
    for k in range(reps):
        e = rng.normal(0, 1, n + 50)
        x = np.empty(n + 50); x[0] = e[0]
        for t in range(1, n + 50):
            x[t] = 0.6 * x[t - 1] + e[t]
        x = x[50:]
        b = S.bootstrap_mean_ci(x, mean_block=25, n_boot=400, alpha=0.10, seed=k)
        i = S.bootstrap_mean_ci(x, mean_block=1, n_boot=400, alpha=0.10, seed=k)
        hit_block += b["lo"] <= 0.0 <= b["hi"]; hit_iid += i["lo"] <= 0.0 <= i["hi"]
    assert 0.80 <= hit_block / reps <= 0.96            # close to the nominal 90 % (block bootstraps under-cover a little)
    assert hit_iid / reps < 0.70                       # the iid bootstrap is far too confident (about 55 %)


def test_block_bootstrap_ci_statistics_of_a_trade_table():
    days = pd.bdate_range("2022-01-03", "2023-12-29")
    rng = np.random.default_rng(5)
    pick = days[rng.random(len(days)) < 0.4]                                    # trades 40 % of the days
    tr = T(pick, rng.normal(0.15, 1.1, len(pick)))
    ci = S.block_bootstrap_ci(tr, "2022-01-01", "2024-01-01", mean_block=10, n_boot=3000, seed=6)
    years = 730 / 365.25
    assert ci["n_trades"] == len(tr) and ci["n_days"] == len(days) and ci["years"] == pytest.approx(years, abs=1e-3)
    assert ci["avgR"] == pytest.approx(tr["R"].mean()) and ci["totR_year"] == pytest.approx(tr["R"].sum() / years)
    assert ci["avgR_lo"] < ci["avgR"] < ci["avgR_hi"] and ci["totR_year_lo"] < ci["totR_year"] < ci["totR_year_hi"]
    se = tr["R"].std(ddof=1) / math.sqrt(len(tr))                               # independent trades: classical s.e.
    assert ci["avgR_se"] == pytest.approx(se, rel=0.15)
    # the yearly total also carries the randomness of the NUMBER of trades: its relative error is larger than avgR's
    assert ci["totR_year_se"] / abs(ci["totR_year"]) > ci["avgR_se"] / abs(ci["avgR"])
    # constant result every day: no uncertainty at all
    c = S.block_bootstrap_ci(T(days, np.full(len(days), 0.25)), "2022-01-01", "2024-01-01", n_boot=200)
    assert c["avgR_lo"] == pytest.approx(0.25) and c["avgR_hi"] == pytest.approx(0.25) and c["p_le_0"] == 0.0
    assert c["totR_year"] == pytest.approx(0.25 * len(days) / years)
    # same trades, longer tested period: the yearly total shrinks, the mean per trade does not
    longer = S.block_bootstrap_ci(tr, "2020-01-01", "2024-01-01", n_boot=500, seed=6)
    assert longer["avgR"] == pytest.approx(ci["avgR"]) and longer["totR_year"] == pytest.approx(ci["totR_year"] / 2.0, rel=0.01)


# ---------------------------------------------------------------------------------------------------------------------
# (b) Probabilistic / Deflated Sharpe Ratio
# ---------------------------------------------------------------------------------------------------------------------
def test_deflated_sharpe_published_example():
    """Bailey & Lopez de Prado (2014), section 'A numerical example': annualised SR 2.5 on 1250 daily observations
    (250 per year), skewness -3, kurtosis 10, best of N = 100 trials whose annualised Sharpe ratios have a variance
    of 1/2  ->  SR0 = 0.1132 (daily) and DSR = 0.9004."""
    sr = 2.5 / math.sqrt(250.0)
    d = S.deflated_sharpe(sr, 1250, -3.0, 10.0, 100, 0.5 / 250.0)
    assert d["sr0"] == pytest.approx(0.1132, abs=5e-5)
    assert d["dsr"] == pytest.approx(0.9004, abs=5e-4)
    assert S.expected_max_sharpe(100, 0.5) == pytest.approx(0.1132 * math.sqrt(250.0), abs=1e-3)      # annualised units


def test_probabilistic_sharpe_formula_and_monotonicity():
    sr, n = 0.1, 500
    assert S.probabilistic_sharpe(sr, n) == pytest.approx(sps.norm.cdf(sr * math.sqrt(n - 1) / math.sqrt(1 + sr * sr / 2)))
    assert S.probabilistic_sharpe(0.0, n) == pytest.approx(0.5)
    assert S.probabilistic_sharpe(sr, n, skew=-2.0) < S.probabilistic_sharpe(sr, n) < S.probabilistic_sharpe(sr, n, skew=2.0)
    assert S.probabilistic_sharpe(sr, n, kurt=12.0) < S.probabilistic_sharpe(sr, n)
    assert S.probabilistic_sharpe(sr, 2000) > S.probabilistic_sharpe(sr, n) > S.probabilistic_sharpe(sr, n, sr_benchmark=0.05)
    assert math.isnan(S.probabilistic_sharpe(sr, 1)) and math.isnan(S.probabilistic_sharpe(1.0, 100, skew=5.0, kurt=1.0))


def test_probabilistic_sharpe_is_calibrated_by_simulation():
    """Returns without any edge: PSR(0) must exceed 0.95 in about 5 % of the samples, also with fat tails."""
    rng = np.random.default_rng(7)
    for draw in (lambda: rng.normal(0, 1, 300), lambda: rng.standard_t(5, 300)):
        hits = 0
        for _ in range(3000):
            m = S.sharpe_moments(draw())
            hits += S.probabilistic_sharpe(m["sr"], m["n"], m["skew"], m["kurt"]) > 0.95
        assert 0.035 < hits / 3000 < 0.065


def test_expected_max_sharpe_by_simulation_and_edge_cases():
    rng = np.random.default_rng(8)
    v = 1.0 / 250.0
    for n_trials in (10, 100, 1000):
        sim = (rng.normal(0, math.sqrt(v), (20000, n_trials)).max(axis=1)).mean()
        assert S.expected_max_sharpe(n_trials, v) == pytest.approx(sim, rel=0.03)
    assert S.expected_max_sharpe(1, v) == 0.0 and S.expected_max_sharpe(100, 0.0) == 0.0
    assert S.expected_max_sharpe(1000, v) > S.expected_max_sharpe(100, v) > S.expected_max_sharpe(10, v) > 0


def test_deflated_sharpe_from_returns_and_min_track_record():
    x = np.random.default_rng(9).normal(0.08, 1.0, 1500)
    one = S.deflated_sharpe_from_returns(x, n_trials=1, var_trial_sr=0.01)
    assert one["dsr"] == pytest.approx(one["psr0"]) and one["sr0"] == 0.0             # no selection: DSR = PSR(0)
    many = S.deflated_sharpe_from_returns(x, n_trials=200, var_trial_sr=0.5, annualised_var=True)
    assert many["sr0"] == pytest.approx(S.expected_max_sharpe(200, 0.5 / 252.0)) and many["dsr"] < one["dsr"]
    assert many["sr_ann"] == pytest.approx(x.mean() / x.std(ddof=1) * math.sqrt(252.0))
    m = S.sharpe_moments(x)
    assert m["skew"] == pytest.approx(sps.skew(x)) and m["kurt"] == pytest.approx(sps.kurtosis(x, fisher=False)) and m["n"] == 1500
    n_min = S.min_track_record_length(m["sr"], m["skew"], m["kurt"], 0.0, 0.95)
    assert S.probabilistic_sharpe(m["sr"], n_min, m["skew"], m["kurt"]) == pytest.approx(0.95, abs=1e-9)
    assert S.min_track_record_length(0.0) == float("inf")
    assert S.sharpe_moments([1.0, 1.0, 1.0])["sr"] == 0.0 and S.sharpe_moments([])["n"] == 0
    assert S.effective_trials(100, 0.0) == 100.0 and S.effective_trials(100, 1.0) == 1.0 and S.effective_trials(100, 0.5) == 50.5


# ---------------------------------------------------------------------------------------------------------------------
# (c) replay / random direction
# ---------------------------------------------------------------------------------------------------------------------
def test_replay_mirror_by_hand():
    # long: the bid crosses 105 -> bought at the ask 106, stop 95 (D 11), closed at 15:55 on the bid 110: R = +4/11.
    # mirror: sold at the bid 105 at the same instant, stop 11 higher on the ask (116), closed on the ask 111: R = -6/11.
    d = make_data({"2024-01-10": OR + [(585, 104, 107, 103.5, 106)] + flat(586, 955, 106) + [(955, 110, 110, 110, 110)]})
    tr = L.run(d, mode=0)
    same = S.replay_trades(L, d, tr, mode=0)
    mir = S.replay_trades(L, d, tr, flip=True, mode=0)
    assert tr.R.iloc[0] == pytest.approx(4 / 11) and same.R.iloc[0] == pytest.approx(4 / 11) and same.reason.iloc[0] == 3
    assert mir.fill.iloc[0] == pytest.approx(105.0) and mir.R.iloc[0] == pytest.approx(-6 / 11) and mir.exit_min.iloc[0] == 955
    assert tr.R.iloc[0] + mir.R.iloc[0] == pytest.approx(-2 * 1.0 / 11)             # together they pay two spreads
    # mirror stopped: the price runs to 115.2 -> the ask reaches 116 = stop of the short -> exactly -1 R
    d = make_data({"2024-01-10": OR + [(585, 104, 107, 103.5, 106)] + flat(586, 600, 106) + [(600, 106, 115.2, 106, 115)]
                   + flat(601, 956, 115)})
    tr = L.run(d, mode=0)
    mir = S.replay_trades(L, d, tr, flip=True, mode=0)
    assert tr.R.iloc[0] == pytest.approx((115 - 106) / 11) and mir.R.iloc[0] == pytest.approx(-1.0) and mir.reason.iloc[0] == 1
    assert mir.exit_min.iloc[0] == 600
    # take profit 1 R: actual long stopped at 95 (-1 R); the mirror short (fill 105, TP 94 on the ask = bid 93) is not
    # filled when the bid only falls to 93.5, it is when it falls to 92.9
    for low, expect in ((93.5, (105 - 97) / 11), (92.9, 1.0)):
        d = make_data({"2024-01-10": OR + [(585, 104, 107, 103.5, 106)] + flat(586, 600, 106) + [(600, 106, 106, low, 96)]
                       + flat(601, 956, 96)})
        tr = L.run(d, mode=0, tp_R=1.0)
        mir = S.replay_trades(L, d, tr, flip=True, mode=0, tp_R=1.0)
        assert tr.R.iloc[0] == pytest.approx(-1.0) and mir.R.iloc[0] == pytest.approx(expect)
    # short breakout and its mirror long: sold at the bid 95, mirror bought at the ask 96, stop 11 lower (bid 85)
    d = make_data({"2024-01-10": OR + [(585, 96, 96.2, 94, 94.5)] + flat(586, 955, 94.5) + [(955, 90, 90, 90, 90)]})
    tr = L.run(d, mode=0)
    mir = S.replay_trades(L, d, tr, flip=True, mode=0)
    assert tr.dir.iloc[0] == -1 and tr.R.iloc[0] == pytest.approx((95 - 91) / 11)
    assert mir.fill.iloc[0] == pytest.approx(96.0) and mir.R.iloc[0] == pytest.approx((90 - 96) / 11)


@pytest.mark.parametrize("kw", [
    dict(mode=0), dict(mode=0, tp_R=1.5), dict(mode=0, tp_R=2.0, pess=1), dict(mode=0, max_trades=2, tp_R=1.0),
    dict(mode=0, be_R=1.0, be_off=0.1, trail_mode=1, trail_k=1.0, trail_start=1.5), dict(mode=0, tp_R=3.0, part_R=1.0, part_frac=0.5),
    dict(mode=0, slip_bps=2.0, sp_mult=2.0, sp_add=0.3, comm_bps=0.5), dict(mode=1, ctf=5, tp_R=2.0), dict(mode=2, or_len=5),
    dict(mode=3, ctf=5, tp_R=1.0), dict(mode=0, stop_mode=4, stop_k=0.5, tp_R=2.0, tstop=60), dict(mode=0, stop_mode=1, stop_k=0.3, tp_R=3.0),
])
def test_replay_reproduces_oprlib_on_random_walk_days(kw):
    """flip=False must give back the R, exit reason and exit minute of oprlib for every trade: the replay is an
    independent re-write of the position management (stop / target / break-even / trailing / partial / time exit)."""
    d = random_walk_data(120, seed=11)
    tr = L.run(d, **kw)
    assert len(tr) > 60
    rp = S.replay_trades(L, d, tr, **kw)
    assert rp.ok.all()
    assert np.allclose(rp.R.values, tr.R.values, atol=1e-9) and (rp.reason.values == tr.reason.values).all()
    assert (rp.exit_min.values == tr.exit_min.values).all()


def test_random_direction_benchmark_no_skill_versus_trend_days():
    kw = dict(mode=0, or_len=15)
    noise = random_walk_data(250, seed=12)
    tr = L.run(noise, **kw)
    b = S.random_direction_benchmark(L, noise, tr, n_perm=3000, seed=1, **kw)
    assert b["n"] == len(tr) and b["n_unmatched"] == 0
    assert b["avgR_random"] == pytest.approx((b["avgR_actual"] + b["avgR_mirror"]) / 2)
    assert b["direction_edge"] == pytest.approx(b["avgR_actual"] - b["avgR_random"])
    # a coin pays about the spread (-0.06 R here; the standard error of 250 trades is 0.07 R, hence the wide bounds)
    assert -0.35 < b["avgR_random"] < 0.25
    assert b["random_lo"] < b["avgR_random"] < b["random_hi"]
    assert b["p_value"] > 0.001                                 # a random walk: the breakout side is worth nothing
    # days that trend after 09:45 (sign unknown in advance): the breakout side is right most of the time, and when it
    # is wrong the mirror rides the trend with the same tight stop. Result: a coin ALSO makes money with these exits
    # (stop = 1 range, hold to the close: the stop cuts the wrong side, the trend pays the right one) and the breakout
    # side adds a clear edge on top. This is the split the benchmark is made for.
    trend = random_walk_data(250, seed=12, drift=0.08)
    tr2 = L.run(trend, **kw)
    t = S.random_direction_benchmark(L, trend, tr2, n_perm=3000, seed=1, **kw)
    assert t["avgR_actual"] > 2.0 and t["avgR_random"] > 1.0                 # exits + trend persistence pay a coin too
    assert t["avgR_actual"] > t["avgR_mirror"] + 1.0 and t["direction_edge"] > 0.5
    assert t["avgR_actual"] > t["random_hi"] and t["p_value"] < 0.01
    stopped = (tr2.reason.values == 1)                                       # breakout stopped -> its mirror had the trend
    mir = S.replay_trades(L, trend, tr2, flip=True, **kw)
    assert mir.R.values[stopped].mean() > 1.0 and mir.R.values[~stopped].mean() < -0.5


def test_random_direction_oprlib_enters_both_sides_at_the_end_of_the_range():
    d = random_walk_data(60, seed=13, drift=0.08)
    r = S.random_direction_oprlib(L, d, n_perm=300, seed=2, or_len=15, tp_R=2.0)
    base = dict(mode=0, buf_k=-1000.0, stop_mode=1, stop_k=1.0, max_trades=1, or_len=15, tp_R=2.0)
    lo = L.run(d, direction=1, **base); sh = L.run(d, direction=-1, **base)
    assert len(lo) == len(sh) == r["n_days"] == 58          # 60 business days minus two US holidays
    assert (lo.entry_min == 585).all() and (sh.entry_min == 585).all()
    assert (lo.dir == 1).all() and (sh.dir == -1).all()
    assert np.allclose(lo.D.values, lo.rng.values) and np.allclose(sh.D.values, sh.rng.values)      # stop = 1 x range
    assert r["avgR_long"] == pytest.approx(lo.R.mean()) and r["avgR_short"] == pytest.approx(sh.R.mean())
    assert r["avgR_random"] == pytest.approx((lo.R.mean() + sh.R.mean()) / 2) and r["random_lo"] < r["avgR_random"] < r["random_hi"]
    # same bar, same bid, stops too far to be hit: both sides are closed by the clock and, together, they lose exactly
    # the two spreads (each side crosses the book once)
    r2 = S.random_direction_oprlib(L, d, n_perm=50, seed=2, stop_k=50.0, or_len=15)
    wide = dict(base, stop_k=50.0, tp_R=0.0)
    lo = L.run(d, direction=1, **wide); sh = L.run(d, direction=-1, **wide)
    assert (lo.reason == 3).all() and (sh.reason == 3).all()
    assert np.allclose(lo.R.values + sh.R.values, -2 * 0.2 / lo.D.values, atol=1e-9)
    assert r2["avgR_random"] == pytest.approx(float((-0.2 / lo.D.values).mean()), abs=1e-9)
    assert r2["random_hi"] - r2["random_lo"] < 0.2                            # the coin only decides the sign of a tiny R


@pytest.mark.skipif(not os.path.exists(os.path.join(L.IDX_DIR, "US100.parquet")), reason="data/idx/US100.parquet missing")
def test_replay_on_real_us100_2023():
    d = L.load("US100")
    m = d.subset("2023-01-01", "2024-01-01")
    for kw in (dict(mode=0, or_len=15), dict(mode=0, or_len=15, tp_R=2.0, slip_bps=1.0), dict(mode=1, or_len=30, ctf=5, be_R=1.0)):
        tr = L.run(d, m, **kw)
        rp = S.replay_trades(L, d, tr, **kw)
        assert len(tr) > 200 and rp.ok.all() and np.allclose(rp.R.values, tr.R.values, atol=1e-9)
        assert (rp.reason.values == tr.reason.values).all() and (rp.exit_min.values == tr.exit_min.values).all()
    kw = dict(mode=0, or_len=15)
    tr = L.run(d, m, **kw)
    mir = S.replay_trades(L, d, tr, flip=True, **kw)
    # a trade and its mirror that are both closed by the clock at 15:55 lose, together, the spread of the entry plus
    # the spread of the exit (each side crosses the book once at each end)
    both = (tr.reason.values == 3) & (mir.reason.values == 3)
    v = d.view(570, 985)
    exit_spread = v["so"][np.searchsorted(v["ts"], tr.exit_ts.values)]
    assert both.sum() > 20
    assert np.allclose((tr.R.values + mir.R.values)[both], (-(tr.spr.values + exit_spread) / tr.D.values)[both], atol=1e-9)


# ---------------------------------------------------------------------------------------------------------------------
# (d) Monte-Carlo drawdown
# ---------------------------------------------------------------------------------------------------------------------
def test_max_drawdown_helpers():
    x = [1.0, -2.0, 0.5, -1.0, 3.0, -0.5]
    assert S.max_drawdown_R(x) == pytest.approx(2.5)                 # from +1 down to -1.5
    assert S.max_drawdown_R([-1.0, -1.0]) == 2.0 and S.max_drawdown_R([1.0, 1.0]) == 0.0
    assert S.max_drawdown_pct([-1.0, -1.0, 5.0], 10.0) == pytest.approx(19.0)       # 1 - 0.9 * 0.9
    two = S.max_drawdown_R(np.array([x, x[::-1]]))
    assert two.shape == (2,) and two[0] == pytest.approx(2.5)
    best = 0.0
    y = np.random.default_rng(0).normal(0, 1, 60)
    for i in range(61):
        for j in range(i, 61):
            best = max(best, -y[i:j].sum())
    assert S.max_drawdown_R(y) == pytest.approx(best)


def test_mc_drawdown_deterministic_cases():
    z = S.mc_drawdown(np.zeros(50), n_sims=50)
    assert z["observed_ddR"] == 0.0 and all(v == 0.0 for v in z["ddR"].values()) and z["p_loss"] == 0.0
    lose = S.mc_drawdown(np.full(40, -1.0), n_sims=50, horizon=25, risk_pct=1.0, limits_pct=(10, 30))
    assert all(v == pytest.approx(25.0) for v in lose["ddR"].values()) and lose["observed_ddR"] == 40.0 and lose["horizon"] == 25
    assert all(v == pytest.approx((1 - 0.99 ** 25) * 100) for v in lose["dd_pct"].values())
    assert lose["p_exceed"] == {10.0: 1.0, 30.0: 0.0} and lose["p_loss"] == 1.0
    assert lose["observed_dd_pct"] == pytest.approx((1 - 0.99 ** 40) * 100)
    win = S.mc_drawdown(np.full(40, 1.0), n_sims=20)
    assert win["ddR"][0.99] == 0.0 and win["p_worse_than_observed"] == 0.0


def test_mc_drawdown_iid_matches_a_naive_simulation():
    rng = np.random.default_rng(14)
    x = np.where(rng.random(400) < 0.45, 1.5, -1.0)
    mc = S.mc_drawdown(x, n_sims=4000, mean_block=1, horizon=250, seed=15)
    naive = []
    r2 = np.random.default_rng(16)
    for _ in range(4000):
        path = x[r2.integers(0, len(x), 250)]
        peak = cum = worst = 0.0
        for v in path:
            cum += v; peak = max(peak, cum); worst = max(worst, peak - cum)
        naive.append(worst)
    for q in (0.5, 0.9, 0.95):
        assert mc["ddR"][q] == pytest.approx(np.quantile(naive, q), rel=0.08)
    assert mc["ddR"][0.5] <= mc["ddR"][0.9] <= mc["ddR"][0.95] <= mc["ddR"][0.99]


def test_mc_drawdown_blocks_keep_the_streaks():
    """Positively autocorrelated daily results (losing days follow losing days): the drawdowns of an iid reshuffle are
    much smaller than those of the block resampling, which keeps the streaks."""
    rng = np.random.default_rng(17)
    e = rng.normal(0, 1, 3000); x = np.empty(3000); x[0] = e[0]
    for t in range(1, 3000):
        x[t] = 0.8 * x[t - 1] + e[t]
    x -= x.mean()
    iid = S.mc_drawdown(x, n_sims=1500, mean_block=1, horizon=500, seed=18)
    blk = S.mc_drawdown(x, n_sims=1500, mean_block=40, horizon=500, seed=18)
    assert blk["ddR"][0.95] > 1.8 * iid["ddR"][0.95] and blk["ddR"][0.5] > 1.8 * iid["ddR"][0.5]


# ---------------------------------------------------------------------------------------------------------------------
# (e) equity on the tested period
# ---------------------------------------------------------------------------------------------------------------------
def test_period_equity_by_hand():
    tr = T(["2024-01-02", "2024-01-02", "2024-02-06"], [-1.0, 1.0, 2.0], mfe=[0.2, 3.0, 2.5], mae=[1.0, 0.5, 0.8])
    st, eq = S.period_equity(tr, "2024-01-01", "2025-01-01", risk_pct=10.0, lev_cap=1000)
    final = 10000 * 0.9 * 1.1 * 1.2
    assert eq.iloc[-1] == pytest.approx(final) and len(eq) == len(pd.bdate_range("2024-01-01", "2024-12-31"))
    assert eq.iloc[0] == 10000.0 and eq.loc["2024-01-02"] == pytest.approx(9900.0)
    assert st["ret"] == pytest.approx((final / 10000 - 1) * 100, abs=0.051) and st["years"] == pytest.approx(1.002, abs=1e-3)
    assert st["cagr"] == pytest.approx(((final / 10000) ** (1 / (366 / 365.25)) - 1) * 100, abs=0.0051)
    assert st["dd_eod"] == pytest.approx(1.0, abs=0.0051)           # end of day: 10000 -> 9900
    assert st["dd_trade"] == pytest.approx(10.0, abs=0.0051)        # after the first trade: 9000
    # floating: 2nd trade peaks at 9000 * 1.3 = 11700 and closes at 9900 (-15.38 %); 3rd dips to 9900 * 0.92 = 9108 (-22.15 % of 11700)
    assert st["dd_float"] == pytest.approx((1 - 9108 / 11700) * 100, abs=0.0051)
    assert st["months"] == 12 and st["months_flat"] == 10 and st["months_pos"] == pytest.approx(100 / 12, abs=0.051)
    assert st["worst_month"] == pytest.approx(-1.0, abs=0.0051) and st["med_month"] == 0.0 and st["n"] == 3
    daily = eq.values / np.r_[10000.0, eq.values[:-1]] - 1.0
    assert st["sharpe"] == pytest.approx(daily.mean() / daily.std(ddof=1) * math.sqrt(len(eq) / st["years"]), abs=0.0051)


def test_period_equity_versus_oprlib_and_empty():
    days = pd.bdate_range("2021-01-04", "2022-12-30")
    rng = np.random.default_rng(19)
    tr = T(days, np.where(rng.random(len(days)) < 0.45, 1.5, -1.0))
    tr["fill"] = 15000.0; tr["D"] = rng.uniform(5.0, 150.0, len(days))         # some stops need more than 20 x leverage
    st, eq = S.period_equity(tr, "2021-01-04", "2022-12-31", risk_pct=2.0, lev_cap=20.0)
    lst, leq = L.equity(tr, risk_pct=2.0, lev_cap=20.0)
    # one trade per day from the first to the last day of the period: both measures agree (except the Sharpe scaling)
    assert np.allclose(eq.values, leq.values) and st["ret"] == lst["ret"] and st["dd_eod"] == lst["dd"] == st["dd_trade"]
    assert st["capped"] == lst["capped"] > 0 and st["avg_lev"] == lst["avg_lev"]
    assert st["months_pos"] == lst["months_pos"] and st["worst_month"] == lst["worst_month"] and st["med_month"] == lst["med_month"]
    assert st["cagr"] == pytest.approx(lst["cagr"], rel=0.01)
    assert st["sharpe"] == pytest.approx(lst["sharpe"] * math.sqrt(261 / 252), rel=0.01)
    # the same trades inside a period three times longer: same money, lower growth rate, lower Sharpe, flat months
    st3, _ = S.period_equity(tr, "2019-01-01", "2025-01-01", risk_pct=2.0, lev_cap=20.0)
    assert st3["ret"] == st["ret"] and st3["months"] == 72 and st3["months_flat"] == 48
    assert st3["cagr"] == pytest.approx(((1 + st["ret"] / 100) ** (1 / 6.0) - 1) * 100, abs=0.02)
    assert abs(st3["sharpe"]) < abs(st["sharpe"]) and st3["months_pos"] == pytest.approx(st["months_pos"] / 3, abs=0.1)
    e, eq0 = S.period_equity(tr.iloc[:0], "2021-01-01", "2022-01-01")
    assert e["ret"] == 0.0 and e["cagr"] == 0.0 and e["dd_eod"] == e["dd_trade"] == e["dd_float"] == 0.0 and e["sharpe"] == 0.0
    assert e["months"] == 12 and e["months_flat"] == 12 and e["n"] == 0 and (eq0 == 10000.0).all()
    with pytest.raises(ValueError):
        S.period_equity(tr, "2021-06-01", "2022-12-31")
