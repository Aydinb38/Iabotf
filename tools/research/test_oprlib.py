"""Unit tests of the OPR research simulator on hand-computed synthetic days.   run: python3 -m pytest tools/research/test_oprlib.py -q"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oprlib as L  # noqa: E402

NY = "America/New_York"


def mk(bars, spread=1.0, date="2024-01-10", extra_days=()):
    """bars: list of (minute_of_day, o, h, l, c) in New York time. The opening range 09:30-09:45 is added automatically
    (high 105, low 95, open 100, close 100) unless a bar before minute 585 is given."""
    rows = []
    for dte, bs in [(date, bars)] + list(extra_days):
        if not any(b[0] < 585 for b in bs):
            bs = [(570, 100, 105, 99, 104), (571, 104, 104, 95, 96)] + [(m, 96, 101, 96, 100) for m in range(572, 585)] + list(bs)
        for m, o, h, l, c in bs:
            t = pd.Timestamp(dte).tz_localize(NY) + pd.Timedelta(minutes=m)
            rows.append(dict(ts=int(t.tz_convert("UTC").timestamp()), o=float(o), h=float(h), l=float(l), c=float(c)))
    df = pd.DataFrame(rows)
    for k in ("so", "sh", "sl", "sc"):
        df[k] = float(spread)
    df["vol"] = 1.0
    d = L.Data("TEST", df, NY, 570, 960)
    L.apply_calendar(d)
    return d


def flat(m0, m1, price):
    return [(m, price, price, price, price) for m in range(m0, m1)]


def one(tr):
    assert len(tr) == 1, tr
    return tr.iloc[0]


def test_long_stop_entry_then_time_exit():
    # 09:45 bar: O 104 -> L 103.5 (nearest) -> H 107 -> C 106 : the bid crosses 105, long filled at the ask 106
    d = mk([(585, 104, 107, 103.5, 106)] + flat(586, 955, 106) + [(955, 110, 110, 110, 110)])
    t = one(L.run(d, mode=0, flat_time=955))
    assert t.dir == 1 and t.fill == pytest.approx(106.0) and t.D == pytest.approx(11.0)      # stop at the range low 95
    assert t.R == pytest.approx((110 - 106) / 11) and t.reason == 3 and t.entry_min == 585 and t.exit_min == 955


def test_short_entry_and_stop_on_the_ask():
    # short at the bid 95; its stop sits at range high + spread = 106 on the ask, i.e. when the bid reaches 105
    d = mk([(585, 96, 96.2, 94, 94.5)] + flat(586, 600, 94.5) + [(600, 94.5, 104.9, 94.5, 104.9), (601, 104.9, 105.2, 104.9, 105.1)]
           + flat(602, 960, 105.1))
    t = one(L.run(d, mode=0))
    assert t.dir == -1 and t.fill == pytest.approx(95.0) and t.D == pytest.approx(11.0)
    assert t.R == pytest.approx(-1.0) and t.reason == 1 and t.exit_min == 601


def test_take_profit_and_partial():
    d = mk([(585, 104, 107, 103.5, 106)] + flat(586, 600, 106) + [(600, 106, 130, 106, 129)] + flat(601, 960, 129))
    t = one(L.run(d, mode=0, tp_R=1.0))
    assert t.R == pytest.approx(1.0) and t.reason == 2                                     # TP at 106 + 11 = 117 on the bid
    t = one(L.run(d, mode=0, tp_R=2.0, part_R=1.0, part_frac=0.5))
    assert t.R == pytest.approx(0.5 * 1.0 + 0.5 * 2.0)
    t = one(L.run(d, mode=0, part_R=1.0, part_frac=0.5, flat_time=955))                      # no TP: rest closed at 129
    assert t.R == pytest.approx(0.5 * 1.0 + 0.5 * (129 - 106) / 11)


def test_gap_entry_uses_the_real_fill():
    d = mk([(585, 108, 108, 108, 108)] + flat(586, 955, 108) + [(955, 108, 108, 108, 108)])
    t = one(L.run(d, mode=0))
    assert t.fill == pytest.approx(109.0) and t.D == pytest.approx(14.0) and t.R == pytest.approx(-1 / 14)


def test_stop_and_reverse_in_the_same_leg():
    # long at 105 (ask 106), then one bar falls through the range low 95: long stopped at 95, short opened at 95
    d = mk([(585, 104, 107, 103.5, 106), (586, 106, 106, 90, 91)] + flat(587, 955, 91) + [(955, 91, 91, 91, 91)])
    tr = L.run(d, mode=0, max_trades=2)
    assert len(tr) == 2
    assert tr.iloc[0].dir == 1 and tr.iloc[0].R == pytest.approx(-1.0)
    assert tr.iloc[1].dir == -1 and tr.iloc[1].fill == pytest.approx(95.0) and tr.iloc[1].R == pytest.approx((95 - 92) / 11)
    assert len(L.run(d, mode=0, max_trades=1)) == 1


def test_break_even_and_trailing():
    d = mk([(585, 104, 107, 103.5, 106)] + flat(586, 600, 106) + [(600, 106, 118, 106, 117.5), (601, 117.5, 117.5, 100, 100)]
           + flat(602, 960, 100))
    t = one(L.run(d, mode=0, be_R=1.0, be_off=0.0))
    assert t.R == pytest.approx(0.0) and t.reason == 4
    t = one(L.run(d, mode=0, trail_mode=1, trail_k=0.5, trail_start=1.0))                    # stop trails 5.5 under 118
    assert t.R == pytest.approx((118 - 5.5 - 106) / 11) and t.reason == 4


def test_close_confirmation_enters_at_next_bar_open():
    # M5 bar 09:45-09:50 closes at 106 (> 105): market buy at the open of 09:50 (bid 106.5 -> ask 107.5)
    d = mk([(585, 104, 107, 103.5, 106)] + flat(586, 590, 106) + [(590, 106.5, 106.5, 106.5, 106.5)] + flat(591, 955, 106.5)
           + [(955, 106.5, 106.5, 106.5, 106.5)])
    t = one(L.run(d, mode=1, ctf=5))
    assert t.entry_min == 590 and t.fill == pytest.approx(107.5) and t.D == pytest.approx(12.5)
    assert t.R == pytest.approx(-1.0 / 12.5)
    # an intrabar spike that closes back inside the range gives no trade
    d = mk([(585, 104, 107, 103.5, 104)] + flat(586, 955, 104) + [(955, 104, 104, 104, 104)])
    assert len(L.run(d, mode=1, ctf=5)) == 0 and len(L.run(d, mode=0)) == 1


def test_first_candle_direction():
    # range candle: open 100, close 100 by default -> no trade; with a bullish range candle -> long at the next open
    d = mk([(570, 100, 105, 95, 96)] + [(m, 96, 104, 96, 103) for m in range(571, 585)] + flat(585, 955, 103) + [(955, 103, 103, 103, 103)])
    t = one(L.run(d, mode=2))
    assert t.dir == 1 and t.fill == pytest.approx(104.0) and t.D == pytest.approx(9.0) and t.entry_min == 585
    d = mk([(570, 100, 105, 95, 104)] + [(m, 104, 104, 96, 97) for m in range(571, 585)] + flat(585, 955, 97) + [(955, 97, 97, 97, 97)])
    t = one(L.run(d, mode=2))
    assert t.dir == -1 and t.fill == pytest.approx(97.0) and t.D == pytest.approx(105 + 1 - 97)


def test_intrabar_order_nearest_extreme_first_and_pessimistic_switch():
    # long from 106 (D 11, TP 117). Bar: O 110, H 118, L 94 -> the high is nearer: TP first. Pessimistic path: stop first.
    d = mk([(585, 104, 107, 103.5, 106)] + flat(586, 600, 110) + [(600, 110, 118, 94, 100)] + flat(601, 960, 100))
    assert one(L.run(d, mode=0, tp_R=1.0)).R == pytest.approx(1.0)
    assert one(L.run(d, mode=0, tp_R=1.0, pess=1)).R == pytest.approx(-1.0)


def test_retest_limit_entry():
    # M5 close above the range, then a pull-back to the range high 105: buy limit filled at 105 + spread
    d = mk([(585, 104, 107, 103.5, 106.5)] + flat(586, 590, 106.5) + [(590, 106.5, 106.5, 104.5, 105.5)] + flat(591, 955, 105.5)
           + [(955, 111, 111, 111, 111)])
    t = one(L.run(d, mode=3, ctf=5))
    assert t.entry_min == 590 and t.fill == pytest.approx(106.0) and t.R == pytest.approx((111 - 106) / 11)


def test_filters_spread_range_direction():
    d = mk([(585, 104, 107, 103.5, 106)] + flat(586, 955, 106) + [(955, 110, 110, 110, 110)])
    assert len(L.run(d, mode=0, direction=-1)) == 0
    assert len(L.run(d, mode=0, min_rng=20.0)) == 0            # range 10 on a price of 100 = 10 %
    assert len(L.run(d, mode=0, max_rng=5.0)) == 0
    assert len(L.run(d, mode=0, max_sp=0.05)) == 0             # spread 1 > 5 % of the 11-point stop
    assert len(L.run(d, mode=0, max_sp=0.10)) == 1
    assert one(L.run(d, mode=0, sp_mult=2.0)).fill == pytest.approx(107.0)
    assert one(L.run(d, mode=0, slip_bps=100.0)).fill == pytest.approx(106.0 + 0.01 * 107)   # slippage on the leg end price


def test_calendar_holiday_and_early_close():
    bars = [(585, 104, 107, 103.5, 106)] + flat(586, 955, 106) + [(955, 110, 110, 110, 110)]
    assert len(L.run(mk(bars, date="2024-07-04"), mode=0)) == 0          # Independence Day
    assert len(L.run(mk(bars, date="2024-03-29"), mode=0)) == 0          # Good Friday
    assert len(L.run(mk(bars, date="2024-01-13"), mode=0)) == 0          # Saturday
    t = one(L.run(mk(bars, date="2024-11-29"), mode=0))                   # day after Thanksgiving: flat at 12:55
    assert t.exit_min == 775
    hol = {y: set(x.strftime("%m-%d") for x in L.us_holidays(y)) for y in (2021, 2022, 2023, 2024, 2025)}
    assert hol[2024] == {"01-01", "01-15", "02-19", "03-29", "05-27", "06-19", "07-04", "09-02", "11-28", "12-25"}
    assert hol[2022] == {"01-17", "02-21", "04-15", "05-30", "06-20", "07-04", "09-05", "11-24", "12-26"}
    assert hol[2021] == {"01-01", "01-18", "02-15", "04-02", "05-31", "07-05", "09-06", "11-25", "12-24"}
    assert hol[2023] == {"01-02", "01-16", "02-20", "04-07", "05-29", "06-19", "07-04", "09-04", "11-23", "12-25"}
    assert "01-09" in hol[2025]
    assert set(k.strftime("%m-%d") for k in L.us_early_closes(2024)) == {"07-03", "11-29", "12-24"}
    assert set(k.strftime("%m-%d") for k in L.us_early_closes(2021)) == {"11-26"}      # 4 July on a Sunday, 24 Dec = holiday
    assert set(k.strftime("%m-%d") for k in L.us_early_closes(2023)) == {"07-03", "11-24"}  # 24 Dec on a Sunday


def test_missing_data_closes_on_last_bar_and_one_range_per_day():
    d = mk([(585, 104, 107, 103.5, 106)] + flat(586, 700, 108))
    t = one(L.run(d, mode=0))
    assert t.reason == 5 and t.R == pytest.approx((108 - 106) / 11)
    two = mk([(585, 104, 107, 103.5, 106)] + flat(586, 956, 106), extra_days=[("2024-01-11", [(585, 96, 96.2, 94, 94.5)] + flat(586, 956, 94.5))])
    tr = L.run(two, mode=0)
    assert list(tr.dir) == [1, -1] and list(tr.date.dt.strftime("%Y-%m-%d")) == ["2024-01-10", "2024-01-11"]


def test_stats_and_equity():
    tr = pd.DataFrame({"date": pd.to_datetime(["2024-01-02", "2024-01-03", "2024-02-01"]), "R": [1.0, -1.0, 2.0], "fill": [100.0] * 3,
                       "D": [1.0] * 3, "in_idx": [0, 1, 2]})
    s = L.stats(tr)
    assert s["n"] == 3 and s["totR"] == 2.0 and s["pf"] == 3.0 and s["ddR"] == 1.0
    st, eq = L.equity(tr, risk_pct=1.0, lev_cap=1000)
    assert eq.iloc[-1] == pytest.approx(10000 * 1.01 * 0.99 * 1.02)
    st, eq = L.equity(tr, risk_pct=1.0, lev_cap=0.5)             # 1 % risk on a 1 % stop = leverage 1 -> halved
    assert eq.iloc[-1] == pytest.approx(10000 * 1.005 * 0.995 * 1.01)
