"""Unit tests of the dynamic opening range engine on hand-built synthetic sessions.
run: python3 -m pytest tools/research/test_oprdyn.py -q"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oprlib as L  # noqa: E402
import oprdyn as D  # noqa: E402

NY = "America/New_York"


def session_dates(n, start="2023-09-05"):
    """n consecutive exchange sessions starting at `start` (weekends and holidays skipped)."""
    out, d = [], pd.Timestamp(start)
    while len(out) < n:
        if d.dayofweek < 5 and d not in L.us_holidays(d.year):
            out.append(d)
        d += pd.Timedelta(days=1)
    return out


def build(days, spread=0.5):
    """days: list of (date, {minute: price or (o, h, l, c)}). A minute that is not given does not exist in the file."""
    rows = []
    for date, bars in days:
        for m in sorted(bars):
            b = bars[m]
            o, h, l, c = (b, b, b, b) if np.isscalar(b) else b
            t = pd.Timestamp(date).tz_localize(NY) + pd.Timedelta(minutes=int(m))
            rows.append(dict(ts=int(t.tz_convert("UTC").timestamp()), o=float(o), h=float(h), l=float(l), c=float(c)))
    df = pd.DataFrame(rows)
    for k in ("so", "sh", "sl", "sc"):
        df[k] = float(spread)
    df["vol"] = 1.0
    data = L.Data("TEST", df, NY, 570, 960)
    L.apply_calendar(data)
    return data


def flat_day(price, m0=570, m1=960):
    return {m: price for m in range(m0, m1)}


def moving_day(open_price, move, m0=570, m1=960):
    """Opens at open_price (09:30 bar only) and sits at open_price * (1 + move) for the rest of the session."""
    d = {m: open_price * (1.0 + move) for m in range(m0, m1)}
    d[m0] = (open_price, max(open_price, open_price * (1.0 + move)), min(open_price, open_price * (1.0 + move)), open_price * (1.0 + move))
    return d


def history(n=15, price=100.0, move=0.01, start="2023-09-05"):
    """n quiet sessions: each opens at `price`, moves by +move and closes there... then the next one opens at `price`
    again (previous close = price * (1 + move))."""
    return [(d, moving_day(price, move)) for d in session_dates(n, start)]


def test_sigma_is_the_mean_absolute_move_of_the_previous_sessions_only():
    dates = session_dates(17)
    moves = [0.001 * (k + 1) * (-1) ** k for k in range(17)]
    data = build([(d, moving_day(100.0, mv)) for d, mv in zip(dates, moves)])
    s = D.Session(data)
    sg = s.sigma(14)
    assert np.isnan(sg[:14]).all()                                   # 14 complete sessions are required
    assert sg[14, 100] == pytest.approx(np.mean(np.abs(moves[0:14])))  # day 14 uses days 0..13, not itself
    assert sg[15, 100] == pytest.approx(np.mean(np.abs(moves[1:15])))
    assert sg[16, 389] == pytest.approx(np.mean(np.abs(moves[2:16])))


def test_bands_use_the_larger_of_open_and_previous_close():
    days = history(14, 100.0, 0.01)                                  # sigma = 1 %, previous close = 101
    last = session_dates(15)[-1]
    data = build(days + [(last, flat_day(102.0))])                   # gap up: open 102 > previous close 101
    s = D.Session(data)
    ub, lb = s.noise_bands(14, 1.0)
    v = s.v
    i = v["i0"][-1] + 100
    assert ub[i] == pytest.approx(102.0 * 1.01) and lb[i] == pytest.approx(101.0 * 0.99)
    ub2, lb2 = s.noise_bands(14, 2.0, gap=False)
    assert ub2[i] == pytest.approx(102.0 * 1.02) and lb2[i] == pytest.approx(102.0 * 0.98)


def test_previous_close_comes_from_the_previous_exchange_session_even_without_an_opening_bar():
    dates = session_dates(17)
    days = [(d, moving_day(100.0, 0.01)) for d in dates[:15]]
    days.append((dates[15], flat_day(120.0, m0=585)))                # opens late (trading halt): no clean open
    days.append((dates[16], flat_day(119.0)))
    data = build(days)
    s = D.Session(data)
    assert not s.ok[15] and s.cash[15]                               # not tradable, but it is an exchange session
    assert s.close[15] == pytest.approx(120.0)
    assert s.prev_close[16] == pytest.approx(120.0)                  # and not 101, the close of the last tradable session
    ub, lb = s.noise_bands(14, 1.0)
    i = s.v["i0"][16] + 100
    assert ub[i] == pytest.approx(120.0 * 1.01) and lb[i] == pytest.approx(119.0 * 0.99)
    # the late session is not part of the learned profile
    assert s.sigma(14)[16, 100] == pytest.approx(0.01)


def test_daily_volatility_uses_the_fifteen_previous_cash_closes():
    dates = session_dates(18)
    closes = [100.0 * (1.0 + 0.01 * np.sin(k)) for k in range(18)]
    data = build([(d, flat_day(c)) for d, c in zip(dates, closes)])
    s = D.Session(data)
    dv = s.daily_vol(14)
    assert np.isnan(dv[:15]).all()
    r = np.diff(closes) / np.array(closes[:-1])
    assert dv[15] == pytest.approx(np.std(r[0:14], ddof=1))          # closes 0..14, nothing of day 15
    assert dv[17] == pytest.approx(np.std(r[2:16], ddof=1))
    assert s.tradable(14).tolist() == [False] * 15 + [True] * 3


def test_stale_history_is_refused_after_a_hole_in_the_data():
    old = history(16, 100.0, 0.01, start="2023-03-01")
    new = history(16, 100.0, 0.02, start="2023-09-05")               # five months later
    data = build(old + new)
    s = D.Session(data)
    sg, dv = s.sigma(14), s.daily_vol(14)
    assert sg[15, 100] == pytest.approx(0.01) and not np.isnan(dv[15])
    for k in range(16, 16 + 14):
        assert np.isnan(sg[k, 100]), k                               # the 14 previous sessions are not all recent
    assert sg[16 + 14, 100] == pytest.approx(0.02)
    for k in range(16, 16 + 15):
        assert np.isnan(dv[k]), k                                    # 15 recent closes are needed
    assert not np.isnan(dv[16 + 15])


def test_early_close_session_keeps_its_closing_move_for_the_afternoon_profile():
    dates = [d for d in session_dates(30, "2023-11-01")]
    half = pd.Timestamp("2023-11-24")                                # day after Thanksgiving: 13:00 close
    assert half in dates
    days = []
    for d in dates:
        if d == half:
            bars = moving_day(100.0, 0.03, m1=780)
            bars.update({m: 150.0 for m in range(780, 960)})         # whatever the feed prints after 13:00 is ignored
            days.append((d, bars))
        else:
            days.append((d, moving_day(100.0, 0.01)))
    data = build(days)
    s = D.Session(data)
    k = dates.index(half)
    sg = s.sigma(14)
    assert sg[k + 1, 100] == pytest.approx((13 * 0.01 + 0.03) / 14)  # morning: the half-day counts like any other
    assert sg[k + 1, 300] == pytest.approx((13 * 0.01 + 0.03) / 14)  # 14:30: frozen at its 12:59 move
    assert s.close[k] == pytest.approx(103.0)                        # cash close of the half-day
    assert data.flatcap[k] == 775                                    # flat five minutes before the early close


def trading_day(marks):
    """Session opening at 100 with previous close 101 and sigma 1 % (bands 102.01 / 99.00): flat at 100 except the
    given {minute: price} levels, each kept until the next one."""
    bars, price = {}, 100.0
    for m in range(570, 960):
        if m in marks:
            price = marks[m]
        bars[m] = price
    return bars


def run_day(marks, **kw):
    days = history(15, 100.0, 0.01)
    last = session_dates(16)[-1]
    data = build(days + [(last, trading_day(marks))], spread=0.5)
    s = D.Session(data)
    ub, lb = s.noise_bands(14, 1.0)
    mask = data.subset(str(last.date()), None)
    kw.setdefault("flat_time", 955)
    return D.run_dyn(s, ub, lb, days_mask=mask, first=600, step=30, xstep=30, last_entry=960, trail=3, **kw)


def test_breakout_is_decided_on_the_closed_minute_and_filled_at_the_next_open():
    # the price jumps above the upper band (102.01) at 09:50: decision at 10:00 on the 09:59 close, buy at the ask
    tr = run_day({590: 103.0, 700: 104.0})
    assert len(tr) == 1
    t = tr.iloc[0]
    assert t.dir == 1 and t.entry_min == 600 and t.fill == pytest.approx(103.0 + 0.5)
    assert t.exit_min == 955 and t.exit == pytest.approx(104.0) and t.reason == 3            # flat time, sold at the bid
    assert t.ret == pytest.approx((104.0 - 103.5) / 103.5)


def test_no_entry_inside_the_noise_area_or_on_the_wrong_side_of_the_average():
    assert len(run_day({590: 101.5})) == 0                                                   # inside the bands
    # above the band but below the session average: spike to 130 first, then 103 (average far above 103)
    assert len(run_day({571: 130.0, 580: 103.0})) == 0


def test_breakout_seen_between_two_marks_waits_for_the_next_mark():
    tr = run_day({601: 103.0})                                                               # 10:01: too late for 10:00
    assert len(tr) == 1 and tr.iloc[0].entry_min == 630


def test_trailing_exit_then_opposite_entry_on_the_same_mark():
    # long at 10:00; before 10:30 the price falls under the lower band (99.00) and under the average:
    # the long is closed first, then the short is opened, both at the open of the 10:30 minute
    tr = run_day({590: 103.0, 620: 98.0})
    assert len(tr) == 2
    a, b = tr.iloc[0], tr.iloc[1]
    assert a.dir == 1 and a.exit_min == 630 and a.exit == pytest.approx(98.0) and a.reason == 4
    assert b.dir == -1 and b.entry_min == 630 and b.fill == pytest.approx(98.0)             # sold at the bid
    assert b.exit_min == 955 and b.exit == pytest.approx(98.0 + 0.5)                         # bought back at the ask


def test_trailing_exit_when_the_price_comes_back_inside_the_band():
    tr = run_day({590: 103.0, 640: 101.9})                                                   # below the band, above the average?
    t = tr.iloc[0]
    assert t.exit_min == 660 and t.reason == 4 and t.exit == pytest.approx(101.9)


def test_protective_stop_is_filled_at_its_level():
    days = history(15, 100.0, 0.01)
    last = session_dates(16)[-1]
    bars = trading_day({590: 103.0})
    bars[610] = (103.0, 103.0, 101.0, 103.0)                                                 # a dip inside one minute
    data = build(days + [(last, bars)], spread=0.5)
    s = D.Session(data)
    ub, lb = s.noise_bands(14, 1.0)
    sd = np.full(len(data.days), 2.0)
    tr = D.run_dyn(s, ub, lb, days_mask=data.subset(str(last.date()), None), stop_dist=sd, first=600, step=30, xstep=30,
                   last_entry=960, flat_time=955, trail=3)
    t = tr.iloc[0]
    assert t.fill == pytest.approx(103.5) and t.exit == pytest.approx(101.5) and t.reason == 1 and t.exit_min == 610


def test_daily_returns_scale_with_the_volatility_target_and_respect_the_cap():
    dates = session_dates(16)
    days = [(d, moving_day(100.0, 0.010 if k % 2 else 0.012)) for k, d in enumerate(dates[:15])]   # closes 101 / 101.2
    last = dates[-1]
    data = build(days + [(last, trading_day({590: 103.0, 700: 104.0}))], spread=0.5)
    s = D.Session(data)
    ub, lb = s.noise_bands(14, 1.0)
    mask = data.subset(str(last.date()), None)
    tr = D.run_dyn(s, ub, lb, days_mask=mask, first=600, step=30, xstep=30, last_entry=960, flat_time=955, trail=3)
    vol = s.daily_vol(14)[-1]
    assert vol > 0
    dr = D.daily_returns(tr, s, sizing="vol", target=vol * 2.0, max_lev=4.0, days_mask=mask)
    assert dr.iloc[-1] == pytest.approx(2.0 * tr.ret.iloc[0])
    dr = D.daily_returns(tr, s, sizing="vol", target=vol * 10.0, max_lev=4.0, days_mask=mask)
    assert dr.iloc[-1] == pytest.approx(4.0 * tr.ret.iloc[0])
