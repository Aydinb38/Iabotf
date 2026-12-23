"""Independent re-computation of everything around the simulation core that the trade-by-trade comparison does not
cover because ref_sim reads it from oprlib.Data: local minute / local day of every bar, the per-day index, the daily
ATR, the US calendar, and the statistics / equity functions.

run: python3 -m pytest tools/research/audit/ref_test_periphery.py -q
"""
import datetime as dt
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import oprlib as L  # noqa: E402

_CACHE = {}


def data(symbol):
    if symbol not in _CACHE:
        _CACHE[symbol] = L.load(symbol)
    return _CACHE[symbol]


# ----------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("symbol", ["US100", "GER40", "UK100", "JP225"])
def test_local_minute_and_day_of_each_bar(symbol):
    """Data.mod / Data.bar_day against the standard library (zoneinfo), on every bar of the weeks around each daylight
    saving change of 2014-2025 (New York and Europe) plus a random sample."""
    d = data(symbol)
    tz = ZoneInfo(d.tz)
    rng = np.random.default_rng(7)
    idx = set(int(x) for x in rng.integers(0, len(d.ts), 20000))
    for year in range(2014, 2026):
        for month, day in ((3, 8), (3, 25), (10, 25), (11, 1)):          # windows that contain the US / EU changes
            a = int(dt.datetime(year, month, day, tzinfo=dt.timezone.utc).timestamp())
            lo, hi = np.searchsorted(d.ts, [a, a + 9 * 86400])
            idx.update(range(int(lo), int(hi), 7))
    bad = 0
    for i in idx:
        loc = dt.datetime.fromtimestamp(int(d.ts[i]), tz)
        if d.mod[i] != loc.hour * 60 + loc.minute or str(d.bar_day[i]) != loc.date().isoformat():
            bad += 1
    assert bad == 0, f"{bad} of {len(idx)} bars with a wrong local minute or local day"


@pytest.mark.parametrize("symbol", ["US100", "GER40"])
def test_day_index_is_a_partition_by_local_day(symbol):
    d = data(symbol)
    assert d.i0[0] == 0 and d.i1[-1] == len(d.ts) and (d.i0[1:] == d.i1[:-1]).all() and (d.i1 > d.i0).all()
    assert (np.diff(d.ts) > 0).all()
    assert (np.diff(d.days.astype("int64")) > 0).all()                    # one entry per local day, increasing
    for k in np.random.default_rng(3).integers(0, len(d.days), 400):
        assert (d.bar_day[d.i0[k]:d.i1[k]] == d.days[k]).all()


@pytest.mark.parametrize("symbol", ["US100", "GER40"])
def test_daily_atr_uses_only_previous_days(symbol):
    """ATR(14) = simple mean of the true range of the 14 previous local days (slow recomputation)."""
    d = data(symbol)
    nd = len(d.days)
    hi = [max(d.h[a:b]) for a, b in zip(d.i0, d.i1)]
    lo = [min(d.l[a:b]) for a, b in zip(d.i0, d.i1)]
    cl = [d.c[b - 1] for b in d.i1]
    tr = []
    for k in range(nd):
        pc = cl[k - 1] if k > 0 else cl[0]
        tr.append(max(hi[k] - lo[k], abs(hi[k] - pc), abs(lo[k] - pc)))
    for k in range(14, nd):
        want = sum(tr[k - 14:k]) / 14.0
        assert d.atr[k] == pytest.approx(want, rel=1e-12), (k, d.days[k])
    # the first 14 days have no history: the library fills them with the mean of the first 14 true ranges
    assert all(d.atr[k] == pytest.approx(sum(tr[:14]) / 14.0) for k in range(14))


def test_view_matches_a_plain_selection():
    d = data("US100")
    v = d.view(570, 985)
    k = int(np.searchsorted(d.days, np.datetime64("2020-03-09")))
    for kk in range(k, k + 30):
        a, b = d.i0[kk], d.i1[kk]
        sel = [i for i in range(a, b) if 570 <= d.mod[i] < 985]
        va, vb = v["i0"][kk], v["i1"][kk]
        assert vb - va == len(sel)
        assert list(v["ts"][va:vb]) == [d.ts[i] for i in sel]
        assert list(v["o"][va:vb]) == [d.o[i] for i in sel] and list(v["sc"][va:vb]) == [d.sc[i] for i in sel]


# ----------------------------------------------------------------------------------------------------------------------
# NYSE / Nasdaq full-day closures and 13:00 closes 2012-2026, typed from the exchange calendars (not from the rules)
NYSE_CLOSED = """
2012-01-02 2012-01-16 2012-02-20 2012-04-06 2012-05-28 2012-07-04 2012-09-03 2012-10-29 2012-10-30 2012-11-22 2012-12-25
2013-01-01 2013-01-21 2013-02-18 2013-03-29 2013-05-27 2013-07-04 2013-09-02 2013-11-28 2013-12-25
2014-01-01 2014-01-20 2014-02-17 2014-04-18 2014-05-26 2014-07-04 2014-09-01 2014-11-27 2014-12-25
2015-01-01 2015-01-19 2015-02-16 2015-04-03 2015-05-25 2015-07-03 2015-09-07 2015-11-26 2015-12-25
2016-01-01 2016-01-18 2016-02-15 2016-03-25 2016-05-30 2016-07-04 2016-09-05 2016-11-24 2016-12-26
2017-01-02 2017-01-16 2017-02-20 2017-04-14 2017-05-29 2017-07-04 2017-09-04 2017-11-23 2017-12-25
2018-01-01 2018-01-15 2018-02-19 2018-03-30 2018-05-28 2018-07-04 2018-09-03 2018-11-22 2018-12-05 2018-12-25
2019-01-01 2019-01-21 2019-02-18 2019-04-19 2019-05-27 2019-07-04 2019-09-02 2019-11-28 2019-12-25
2020-01-01 2020-01-20 2020-02-17 2020-04-10 2020-05-25 2020-07-03 2020-09-07 2020-11-26 2020-12-25
2021-01-01 2021-01-18 2021-02-15 2021-04-02 2021-05-31 2021-07-05 2021-09-06 2021-11-25 2021-12-24
2022-01-17 2022-02-21 2022-04-15 2022-05-30 2022-06-20 2022-07-04 2022-09-05 2022-11-24 2022-12-26
2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-11-23 2023-12-25
2024-01-01 2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25
2025-01-01 2025-01-09 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25
2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25
""".split()
NYSE_EARLY = """
2012-07-03 2012-11-23 2012-12-24 2013-07-03 2013-11-29 2013-12-24 2014-07-03 2014-11-28 2014-12-24 2015-11-27 2015-12-24
2016-11-25 2017-07-03 2017-11-24 2018-07-03 2018-11-23 2018-12-24 2019-07-03 2019-11-29 2019-12-24 2020-11-27 2020-12-24
2021-11-26 2022-11-25 2023-07-03 2023-11-24 2024-07-03 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24
2026-11-27 2026-12-24
""".split()


def test_us_calendar_against_a_typed_table():
    closed, early = set(), set()
    for y in range(2012, 2027):
        closed.update(x.strftime("%Y-%m-%d") for x in L.us_holidays(y))
        early.update(k.strftime("%Y-%m-%d") for k in L.us_early_closes(y))
    assert closed == set(NYSE_CLOSED), (sorted(closed - set(NYSE_CLOSED)), sorted(set(NYSE_CLOSED) - closed))
    assert early == set(NYSE_EARLY), (sorted(early - set(NYSE_EARLY)), sorted(set(NYSE_EARLY) - early))
    d = data("US100")
    fc = dict(zip([str(x) for x in d.days], d.flatcap))
    assert all(fc[x] == -1 for x in NYSE_CLOSED if x in fc)
    assert all(fc[x] == 775 for x in NYSE_EARLY if x in fc)
    week_end = [str(x) for x in d.days if pd.Timestamp(x).dayofweek >= 5]
    assert all(fc[x] == -1 for x in week_end)
    normal = [x for x in fc if fc[x] not in (-1, 775)]
    assert all(fc[x] == 10 ** 6 for x in normal) and len(normal) > 3000


# ----------------------------------------------------------------------------------------------------------------------
def slow_stats(R):
    n = len(R)
    wins = sum(1 for x in R if x > 0)
    gp = sum(x for x in R if x > 0)
    gl = -sum(x for x in R if x < 0)
    mean = sum(R) / n
    var = sum((x - mean) ** 2 for x in R) / (n - 1) if n > 1 else 0.0
    cum = peak = dd = 0.0
    for x in R:
        cum += x
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return dict(n=n, win=round(100.0 * wins / n, 1), avgR=round(mean, 4), pf=round(gp / gl, 3) if gl > 0 else 0.0,
                totR=round(sum(R), 1), t=round(mean / math.sqrt(var) * math.sqrt(n), 2) if var > 0 else 0.0, ddR=round(dd, 1))


def slow_equity(tr, risk_pct, lev_cap, start):
    rows = sorted(zip(tr["date"], tr["in_idx"], tr["fill"], tr["D"], tr["R"]), key=lambda x: (x[0], x[1]))
    f = risk_pct / 100.0
    eq = start
    by_day = {}
    levs, capped = [], 0
    for date, _, fill, D, R in rows:
        lev = f * fill / D
        scale = min(1.0, lev_cap / lev)
        capped += scale < 1
        levs.append(lev * scale)
        eq *= 1.0 + f * scale * R
        by_day[pd.Timestamp(date)] = eq
    days = pd.bdate_range(min(by_day), max(by_day))
    curve, last = [], None
    for day in days:
        last = by_day.get(day, last)
        curve.append(last)
    peak, dd = start, 0.0
    for v in curve:
        peak = max(peak, v)
        dd = max(dd, 1.0 - v / peak)
    yrs = (days[-1] - days[0]).days / 365.25
    rets = [curve[0] / start - 1.0] + [curve[i] / curve[i - 1] - 1.0 for i in range(1, len(curve))]
    mean = sum(rets) / len(rets)
    sd = math.sqrt(sum((x - mean) ** 2 for x in rets) / (len(rets) - 1))
    month_last = {}
    for day, v in zip(days, curve):
        month_last[(day.year, day.month)] = v
    keys = sorted(month_last)
    mrets = [month_last[keys[0]] / start - 1.0] + [month_last[keys[i]] / month_last[keys[i - 1]] - 1.0 for i in range(1, len(keys))]
    return dict(ret=round((eq / start - 1.0) * 100.0, 1), cagr=round(((eq / start) ** (1.0 / yrs) - 1.0) * 100.0, 2),
                dd=round(dd * 100.0, 2), sharpe=round(mean / sd * math.sqrt(252), 2),
                months_pos=round(100.0 * sum(1 for x in mrets if x > 0) / len(mrets), 1),
                worst_month=round(min(mrets) * 100.0, 2), med_month=round(float(np.median(mrets)) * 100.0, 2),
                avg_lev=round(sum(levs) / len(levs), 2), capped=round(100.0 * capped / len(levs), 1)), curve


@pytest.mark.parametrize("cfg", [
    dict(mode=0), dict(mode=0, max_trades=3, same_dir=1, stop_mode=4, stop_k=0.25, tp_R=2.0),
    dict(mode=1, ctf=5, stop_mode=1, stop_k=0.3, tp_R=3.0), dict(mode=2, or_len=5, stop_mode=2, stop_k=0.05, tp_R=10.0),
])
def test_stats_and_equity_against_slow_versions(cfg):
    d = data("US100")
    tr = L.run(d, d.subset("2018-01-01", "2024-01-01"), **cfg)
    assert len(tr) > 500
    assert L.stats(tr) == slow_stats(list(tr.R))
    for risk, cap in ((1.0, 20.0), (2.0, 5.0), (0.5, 1000.0)):
        got, curve = L.equity(tr, risk_pct=risk, lev_cap=cap, start=10000.0)
        want, wcurve = slow_equity(tr, risk, cap, 10000.0)
        for k in want:
            assert got[k] == pytest.approx(want[k], abs=0.011), (k, got[k], want[k], risk, cap)
        assert np.allclose(curve.values, np.array(wcurve), rtol=1e-12)
