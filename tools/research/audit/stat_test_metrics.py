"""Audit of the MEASUREMENT layer of tools/research/oprlib.py: stats(), yearly(), equity().

Every figure is recomputed here with plain Python loops (no pandas resampling, no numpy cumulative tricks) and compared
with what oprlib returns.

  * tests named test_ok_*  : behaviour verified to be correct (or a documented convention);
  * tests named test_BUG_* : they assert what a correct / non-misleading measure would return and are marked
                             xfail(strict=True) because oprlib does not return it today. When oprlib is fixed they turn
                             into XPASS and fail the run, which tells that the marker can be removed.

run:            python3 -m pytest tools/research/audit/stat_test_metrics.py -q -rx
see the bugs:   python3 -m pytest tools/research/audit/stat_test_metrics.py -q --runxfail
"""
import datetime as dt
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import oprlib as L  # noqa: E402

BUG = dict(strict=True, raises=AssertionError)


# ---------------------------------------------------------------------------------------------------------------------
# helpers and independent reference implementations
# ---------------------------------------------------------------------------------------------------------------------
def T(dates, R, fill=100.0, D=1.0, in_idx=None, **extra):
    n = len(R)
    d = {"date": pd.to_datetime(list(dates)), "R": np.asarray(R, dtype=float),
         "fill": np.full(n, float(fill)) if np.isscalar(fill) else np.asarray(fill, dtype=float),
         "D": np.full(n, float(D)) if np.isscalar(D) else np.asarray(D, dtype=float),
         "in_idx": np.arange(n) if in_idx is None else np.asarray(in_idx)}
    d.update(extra)
    return pd.DataFrame(d)


def ref_stats(x):
    x = [float(v) for v in x]
    n = len(x)
    wins = [v for v in x if v > 0]; losses = [v for v in x if v < 0]
    mean = sum(x) / n
    var = sum((v - mean) ** 2 for v in x) / (n - 1) if n > 1 else 0.0
    t = mean / math.sqrt(var / n) if var > 0 else float("nan")
    worst = 0.0                                    # largest loss between any two points of the cumulative curve
    for i in range(n + 1):
        acc = 0.0
        for j in range(i, n):
            acc += x[j]
            worst = max(worst, -acc)
    return dict(n=n, win=100.0 * len(wins) / n, avgR=mean, pf=sum(wins) / -sum(losses) if losses else float("inf"),
                totR=sum(x), t=t, ddR=worst)


def business_days(first, last):
    out = []; d = first
    while d <= last:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def ref_equity(tr, risk_pct=1.0, lev_cap=20.0, start=10000.0, r="R", period=None):
    """Money account simulated trade by trade: units = min(risk / stop distance, lev_cap x equity / price).
    period=None reproduces the calendar convention of oprlib.equity (first trade date .. last trade date)."""
    rows = sorted((pd.Timestamp(d).date(), int(i), float(x), float(f), float(dd))
                  for d, i, x, f, dd in zip(tr["date"], tr["in_idx"], tr[r], tr["fill"], tr["D"]))
    E = start; close = {}; trade_curve = [start]; levs = []; capped = 0
    for day, _, x, fill, D in rows:
        units = (E * risk_pct / 100.0) / D
        cap_units = lev_cap * E / fill
        if units > cap_units:
            units = cap_units; capped += 1
        levs.append(units * fill / E)
        E += units * x * D                           # x R of a trade whose 1 R is D price units
        close[day] = E; trade_curve.append(E)
    first, last = (rows[0][0], rows[-1][0]) if period is None else period
    days = business_days(first, last)
    curve = []; cur = start
    for d in days:
        cur = close.get(d, cur); curve.append(cur)
    def max_dd(c):
        peak = c[0]; worst = 0.0
        for v in c:
            peak = max(peak, v); worst = max(worst, 1.0 - v / peak)
        return worst * 100.0
    daily = [curve[0] / start - 1.0] + [curve[k] / curve[k - 1] - 1.0 for k in range(1, len(curve))]
    mean = sum(daily) / len(daily)
    sd = math.sqrt(sum((v - mean) ** 2 for v in daily) / (len(daily) - 1)) if len(daily) > 1 else 0.0
    month_last = {}
    for d, v in zip(days, curve):
        month_last[(d.year, d.month)] = v
    keys = sorted(month_last)
    monthly = [month_last[keys[0]] / start - 1.0] + [month_last[keys[k]] / month_last[keys[k - 1]] - 1.0 for k in range(1, len(keys))]
    yrs = (days[-1] - days[0]).days / 365.25
    return dict(final=E, ret=(E / start - 1.0) * 100.0, cagr=((E / start) ** (1.0 / yrs) - 1.0) * 100.0 if yrs > 0 else float("nan"),
                dd=max_dd([start] + curve), dd_trade=max_dd(trade_curve), sharpe=mean / sd * math.sqrt(252) if sd > 0 else 0.0,
                months_pos=100.0 * sum(1 for v in monthly if v > 0) / len(monthly), worst_month=min(monthly) * 100.0,
                med_month=float(np.median(monthly)) * 100.0, avg_lev=sum(levs) / len(levs), capped=100.0 * capped / len(rows),
                days=days, curve=curve, monthly=monthly, n_days=len(days))


def random_table(seed, n=400, first="2019-01-07", last="2021-12-30", gap=("2020-03-01", "2020-06-15")):
    """Random trades on business days, several per day, no trade inside `gap`, stops between 0.02 % and 2 % of the price."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(first, last)
    days = days[(days < gap[0]) | (days >= gap[1])]
    pick = np.sort(rng.integers(0, len(days), n))
    R = np.where(rng.random(n) < 0.45, rng.uniform(0.2, 4.0, n), rng.uniform(-1.3, -0.5, n))
    R[rng.random(n) < 0.05] = 0.0
    fill = rng.uniform(5000, 20000, n)
    D = fill * rng.uniform(0.0002, 0.02, n)
    tr = T(days[pick], R, fill, D, in_idx=np.arange(n))
    return tr.sample(frac=1.0, random_state=seed)      # shuffled on purpose: equity() must sort by itself


def check(st, ref):
    assert st["ret"] == pytest.approx(ref["ret"], abs=0.051)
    assert st["cagr"] == pytest.approx(ref["cagr"], abs=0.0051 + 1e-9 * abs(ref["cagr"]))
    assert st["dd"] == pytest.approx(ref["dd"], abs=0.0051)
    assert st["sharpe"] == pytest.approx(ref["sharpe"], abs=0.0051)
    assert st["months_pos"] == pytest.approx(ref["months_pos"], abs=0.051)
    assert st["worst_month"] == pytest.approx(ref["worst_month"], abs=0.0051)
    assert st["med_month"] == pytest.approx(ref["med_month"], abs=0.0051)
    assert st["avg_lev"] == pytest.approx(ref["avg_lev"], abs=0.0051)
    assert st["capped"] == pytest.approx(ref["capped"], abs=0.051)


# ---------------------------------------------------------------------------------------------------------------------
# stats()
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(8))
def test_ok_stats_matches_reference(seed):
    rng = np.random.default_rng(seed)
    n = int(rng.integers(2, 300))
    x = np.round(rng.normal(0.05, 1.2, n), 2)
    x[rng.random(n) < 0.1] = 0.0                       # break-even trades
    s, ref = L.stats(x), ref_stats(x)
    assert s["n"] == ref["n"]
    assert s["win"] == pytest.approx(ref["win"], abs=0.051)
    assert s["avgR"] == pytest.approx(ref["avgR"], abs=5.1e-5)
    assert s["pf"] == pytest.approx(ref["pf"], abs=5.1e-4)
    assert s["totR"] == pytest.approx(ref["totR"], abs=0.051)
    assert s["t"] == pytest.approx(ref["t"], abs=0.0051)
    assert s["t"] == pytest.approx(float(sps.ttest_1samp(x, 0.0).statistic), abs=0.0051)     # ordinary one-sample t
    assert s["ddR"] == pytest.approx(ref["ddR"], abs=0.051)


def test_ok_stats_inputs_and_conventions():
    tr = T(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"], [1.0, -1.0, 0.0, 2.0], R2=[-1.0, -1.0, -1.0, 5.0])
    a = L.stats(tr); b = L.stats(tr["R"]); c = L.stats([1.0, -1.0, 0.0, 2.0]); d = L.stats(np.array([1.0, -1.0, 0.0, 2.0]))
    assert a == b == c == d
    assert a["win"] == 50.0                      # convention: a trade closed at exactly 0 R is not a win
    assert a["pf"] == 3.0 and a["totR"] == 2.0 and a["ddR"] == 1.0 and a["avgR"] == 0.5
    assert L.stats(tr, r="R2")["totR"] == 2.0 and L.stats(tr, r="R2")["ddR"] == 3.0
    assert L.stats(tr.iloc[:0]) == dict(n=0, win=0.0, avgR=0.0, pf=0.0, totR=0.0, t=0.0, ddR=0.0)
    assert L.stats([-1.0, -1.0, -1.0])["ddR"] == 3.0 and L.stats([-1.0, -1.0, -1.0])["pf"] == 0.0
    # the drawdown is measured in the ORDER OF THE ROWS: a table must be sorted by time before it is measured
    assert L.stats([1.0, 1.0, -1.0, -1.0])["ddR"] == 2.0 and L.stats([1.0, -1.0, 1.0, -1.0])["ddR"] == 1.0


@pytest.mark.xfail(reason="BUG stats(): profit factor is 0.0 (the worst possible value) when there is no losing trade", **BUG)
def test_BUG_stats_pf_without_loss():
    s = L.stats([1.0, 2.0, 0.5])
    assert s["pf"] > 1.0                          # inf (or nan) expected; 0.0 ranks a perfect sample below every other


@pytest.mark.xfail(reason="BUG stats(): t is 0.0 when all trades have the same non-zero result (zero variance)", **BUG)
def test_BUG_stats_t_constant_sample():
    assert L.stats([1.0, 1.0, 1.0, 1.0])["t"] > 0.0 and L.stats([-1.0, -1.0, -1.0])["t"] < 0.0


@pytest.mark.xfail(reason="BUG stats(): a NaN result is silently ignored by win and pf while avgR / totR / ddR become NaN", **BUG)
def test_BUG_stats_nan_is_half_ignored():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        s = L.stats([1.0, float("nan"), -1.0])
    finite = [math.isfinite(s[k]) for k in ("win", "avgR", "pf", "totR", "ddR")]
    assert all(finite) or not any(finite)         # either every figure ignores the NaN, or none of them is a number


# ---------------------------------------------------------------------------------------------------------------------
# yearly()
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", range(4))
def test_ok_yearly_matches_reference(seed):
    tr = random_table(seed, n=300, first="2018-01-02", last="2022-12-30", gap=("2020-01-01", "2021-01-01"))
    tr = tr[tr["R"] != tr["R"].iloc[0]]            # filtered frame: non-contiguous, shuffled index
    y = L.yearly(tr)
    ref = {}
    for d, x in zip(tr["date"], tr["R"]):
        ref.setdefault(pd.Timestamp(d).year, []).append(float(x))
    assert list(y.index) == sorted(ref)
    for year, xs in ref.items():
        assert y.loc[year, "n"] == len(xs)
        assert y.loc[year, "avgR"] == pytest.approx(sum(xs) / len(xs), abs=5.1e-4)
        assert y.loc[year, "totR"] == pytest.approx(sum(xs), abs=0.051)
        assert y.loc[year, "win"] == pytest.approx(100.0 * sum(1 for v in xs if v > 0) / len(xs), abs=0.051)
    assert 2020 not in y.index                     # convention: a year without trades has NO row (not a row of zeros)
    assert int(y["n"].sum()) == len(tr) and y["totR"].sum() == pytest.approx(tr["R"].sum(), abs=0.3)


def test_ok_yearly_empty_and_custom_column():
    tr = T(["2021-03-01", "2022-03-01"], [1.0, -1.0], R2=[2.0, 2.0])
    assert len(L.yearly(tr.iloc[:0])) == 0 and list(L.yearly(tr.iloc[:0]).columns) == ["n", "avgR", "totR", "win"]
    assert list(L.yearly(tr, r="R2")["totR"]) == [2.0, 2.0]


# ---------------------------------------------------------------------------------------------------------------------
# equity(): arithmetic of the compounding, leverage cap, daily curve
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed,risk,cap", [(0, 1.0, 20.0), (1, 0.5, 20.0), (2, 2.0, 20.0), (3, 3.0, 5.0), (4, 1.0, 1000.0), (5, 5.0, 2.0)])
def test_ok_equity_matches_money_account(seed, risk, cap):
    """Final equity, leverage cap, daily curve, end-of-day drawdown, Sharpe, monthly figures and CAGR all agree with a
    trade-by-trade money account once the calendar CONVENTION of oprlib.equity is used (first trade .. last trade,
    Monday-Friday days, days without a trade = 0 % return, Sharpe x sqrt(252), month-end to month-end returns, first
    month measured from the starting capital, months without a trade = 0 % and counted as not positive)."""
    tr = random_table(seed)
    st, curve = L.equity(tr, risk_pct=risk, lev_cap=cap, start=25000.0)
    ref = ref_equity(tr, risk, cap, 25000.0)
    check(st, ref)
    assert curve.iloc[-1] == pytest.approx(ref["final"], rel=1e-10)
    assert [d.date() for d in curve.index] == ref["days"]
    assert np.allclose(curve.values, ref["curve"], rtol=1e-10)
    if cap <= 5.0:
        assert st["capped"] > 0.0                  # the cap really binds in these cases
    assert any(abs(m) < 1e-15 for m in ref["monthly"])   # the random table has months without a trade (flat months)


def test_ok_equity_leverage_cap_by_hand():
    # price 100, stop 1 (1 % of the price): risking 1 % needs a notional of 1 x equity; risking 3 % needs 3 x equity
    tr = T(["2024-01-02", "2024-01-03", "2024-02-01"], [1.0, -1.0, 2.0])
    assert L.equity(tr, risk_pct=3.0, lev_cap=1000)[1].iloc[-1] == pytest.approx(10000 * 1.03 * 0.97 * 1.06)
    st, eq = L.equity(tr, risk_pct=3.0, lev_cap=2.0)             # capped at 2 x equity -> the trade risks 2 %
    assert eq.iloc[-1] == pytest.approx(10000 * 1.02 * 0.98 * 1.04) and st["capped"] == 100.0 and st["avg_lev"] == 2.0
    st, eq = L.equity(tr, risk_pct=3.0, lev_cap=3.0)             # exactly at the cap: not capped
    assert eq.iloc[-1] == pytest.approx(10000 * 1.03 * 0.97 * 1.06) and st["capped"] == 0.0
    # a wide stop (10 % of the price) with the ESMA cap of 20: leverage 0.1, never capped
    st, eq = L.equity(T(["2024-01-02"], [-1.0], fill=100.0, D=10.0), risk_pct=1.0, lev_cap=20.0)
    assert eq.iloc[-1] == pytest.approx(9900.0) and st["avg_lev"] == 0.1


def test_ok_equity_same_day_trades_compound_in_entry_order_and_day_keeps_the_last():
    tr = T(["2024-01-02", "2024-01-02", "2024-01-02", "2024-01-03"], [-1.0, 2.0, -1.0, 1.0], in_idx=[30, 10, 20, 5])
    st, eq = L.equity(tr, risk_pct=10.0, lev_cap=1000)
    assert list(eq.index.strftime("%Y-%m-%d")) == ["2024-01-02", "2024-01-03"]
    assert eq.iloc[0] == pytest.approx(10000 * 1.2 * 0.9 * 0.9) and eq.iloc[1] == pytest.approx(10000 * 1.2 * 0.9 * 0.9 * 1.1)
    assert st["ret"] == pytest.approx((1.2 * 0.9 * 0.9 * 1.1 - 1) * 100, abs=0.051)


def test_ok_equity_sharpe_counts_days_without_trade_as_zero():
    # trades on Monday 8 and Friday 12 January 2024: the daily series has 5 observations, three of them are 0 %
    tr = T(["2024-01-08", "2024-01-12"], [1.0, 2.0])
    st, eq = L.equity(tr, risk_pct=1.0, lev_cap=1000)
    daily = [0.01, 0.0, 0.0, 0.0, 0.02]
    assert len(eq) == 5
    assert st["sharpe"] == pytest.approx(np.mean(daily) / np.std(daily, ddof=1) * math.sqrt(252), abs=0.0051)
    # an exchange holiday (Monday 15 January 2024, MLK day) is a Monday-Friday day: it is in the series as a 0 % day
    tr = T(["2024-01-12", "2024-01-16"], [1.0, 2.0])
    assert len(L.equity(tr)[1]) == 3


def test_ok_equity_monthly_first_month_and_flat_months():
    # January +1 % (measured from the starting capital), February and March without a trade, April -1 %
    tr = T(["2024-01-10", "2024-04-10"], [1.0, -1.0])
    st, eq = L.equity(tr, risk_pct=1.0, lev_cap=1000)
    assert st["months_pos"] == 25.0                # 1 positive month out of 4: the two flat months are 'not positive'
    assert st["worst_month"] == -1.0 and st["med_month"] == 0.0
    # a losing first month is seen (the first month is not dropped by pct_change)
    st, _ = L.equity(T(["2024-01-10", "2024-02-12"], [-1.0, 1.0]), risk_pct=1.0, lev_cap=1000)
    assert st["worst_month"] == -1.0 and st["months_pos"] == 50.0


# ---------------------------------------------------------------------------------------------------------------------
# equity(): wrong or misleading figures
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.xfail(reason="BUG equity(): CAGR is +inf for a single winning trade and -100 % for a single losing one "
                          "(years = span between the first and the last trade, floored at 1e-9)", **BUG)
def test_BUG_equity_cagr_single_trade():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        win = L.equity(T(["2024-01-02"], [1.0]))[0]
        loss = L.equity(T(["2024-01-02"], [-1.0]))[0]
    assert math.isfinite(win["cagr"]) and win["cagr"] < 1000.0      # +1 % on the account is not an infinite growth rate
    assert loss["cagr"] > -99.0                                     # -1 % on the account is not a total loss


@pytest.mark.xfail(reason="BUG equity(): annualises over 'first trade -> last trade' instead of the tested period: two "
                          "+1 R trades on consecutive days give a CAGR above 100000 %", **BUG)
def test_BUG_equity_cagr_two_trades():
    st = L.equity(T(["2024-01-02", "2024-01-03"], [1.0, 1.0]))[0]
    assert st["ret"] == pytest.approx(2.0, abs=0.06) and st["cagr"] < 1000.0


@pytest.mark.xfail(reason="BUG equity(): CAGR / Sharpe / months_pos ignore the part of the tested period where the "
                          "strategy did not trade (a filter that trades 6 months out of 6 years looks 12 times better)", **BUG)
def test_BUG_equity_window_is_first_to_last_trade():
    """Same trades, same money made. Tested period 2019-2024 (6 years); the filter only fires from March to August 2021."""
    days = pd.bdate_range("2021-03-01", "2021-08-31")
    rng = np.random.default_rng(7)
    R = np.where(rng.random(len(days)) < 0.5, 1.5, -1.0)
    tr = T(days, R)
    st, _ = L.equity(tr, risk_pct=1.0)
    ref = ref_equity(tr, 1.0, 20.0, 10000.0, period=(dt.date(2019, 1, 1), dt.date(2024, 12, 31)))
    assert st["ret"] == pytest.approx(ref["ret"], abs=0.06)                 # the money is the same ...
    assert st["cagr"] == pytest.approx(ref["cagr"], rel=0.10)               # ... the growth RATE of the period is not
    assert st["sharpe"] == pytest.approx(ref["sharpe"], rel=0.10)
    assert st["months_pos"] == pytest.approx(ref["months_pos"], abs=5.0)


@pytest.mark.xfail(reason="BUG equity(): max drawdown uses the end-of-day equity only: a -1 R trade followed by a +1 R "
                          "trade the same day is reported as a 0.5 % drawdown instead of 5 %", **BUG)
def test_BUG_equity_drawdown_ignores_trades_inside_the_day():
    tr = T(["2024-01-02", "2024-01-02", "2024-01-03", "2024-01-03"], [-1.0, 1.0, -1.0, 1.0])
    st, _ = L.equity(tr, risk_pct=5.0, lev_cap=1000)
    ref = ref_equity(tr, 5.0, 1000.0, 10000.0)
    assert ref["dd_trade"] == pytest.approx(5.2375, abs=1e-3)       # 1 - 0.95 * 1.05 * 0.95 from the starting capital
    assert st["dd"] == pytest.approx(ref["dd_trade"], abs=0.01)


@pytest.mark.xfail(reason="BUG equity(): the dict returned for an empty trade list has no 'avg_lev' / 'capped' keys", **BUG)
def test_BUG_equity_empty_keys():
    full = L.equity(T(["2024-01-02"], [-1.0]))[0]
    empty = L.equity(T([], []))[0]
    assert set(empty) == set(full)


@pytest.mark.xfail(reason="BUG equity(): trades dated on a Saturday / Sunday are dropped from the daily curve "
                          "(bdate_range): the curve no longer ends at the final equity", **BUG)
def test_BUG_equity_weekend_trade_last():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        st, eq = L.equity(T(["2024-01-05", "2024-01-06"], [1.0, 5.0]), risk_pct=1.0, lev_cap=1000)
    assert eq.iloc[-1] == pytest.approx(10000 * 1.01 * 1.05)        # the Saturday trade is in 'ret' but not in the curve


@pytest.mark.xfail(reason="BUG equity(): a first trade dated on a week-end makes the drawdown NaN", **BUG)
def test_BUG_equity_weekend_trade_first():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        st, eq = L.equity(T(["2024-01-06", "2024-01-09"], [-1.0, 1.0]), risk_pct=1.0, lev_cap=1000)
    assert math.isfinite(st["dd"]) and st["dd"] == pytest.approx(1.0, abs=0.01)


@pytest.mark.xfail(reason="BUG equity(): Sharpe is a huge meaningless number when every daily return is (nearly) the "
                          "same: the 'std > 0' guard lets a rounding-noise std of 1e-17 through", **BUG)
def test_BUG_equity_sharpe_degenerate():
    tr = T(["2024-01-02", "2024-01-02", "2024-01-03", "2024-01-03"], [-1.0, 1.0, -1.0, 1.0])
    st, _ = L.equity(tr, risk_pct=1.0, lev_cap=1000)        # both days return exactly -0.01 %
    assert abs(st["sharpe"]) < 1000.0


# ---------------------------------------------------------------------------------------------------------------------
# conventions that are not bugs but bias the figures - documented with their size
# ---------------------------------------------------------------------------------------------------------------------
def test_ok_equity_sharpe_annualisation_is_conservative_by_two_percent():
    """The daily series holds every Monday-Friday day, exchange holidays included (about 261 per year), but the Sharpe
    is annualised with sqrt(252): it is understated by the factor sqrt(252 / 261) = 0.983."""
    days = pd.bdate_range("2021-01-01", "2024-12-31")
    rng = np.random.default_rng(3)
    tr = T(days, rng.normal(0.1, 1.0, len(days)))
    st, eq = L.equity(tr, risk_pct=1.0, lev_cap=1000)
    per_year = len(eq) / ((eq.index[-1] - eq.index[0]).days / 365.25)
    assert 260.0 < per_year < 262.0
    daily = eq.values / np.r_[10000.0, eq.values[:-1]] - 1.0
    honest = daily.mean() / daily.std(ddof=1) * math.sqrt(per_year)
    assert st["sharpe"] == pytest.approx(honest * math.sqrt(252.0 / per_year), abs=0.0051)
    assert st["sharpe"] / honest == pytest.approx(0.983, abs=0.003)
