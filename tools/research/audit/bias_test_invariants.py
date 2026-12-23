"""Metamorphic tests of oprlib._simulate: properties that must hold for ANY data if the simulator has no look-ahead and
books both sides of the book consistently. All of them are expected to PASS (they are the 'verified correct' part of
the bias audit); a failure prints the seed and the parameters that reproduce it.

run: python3 -m pytest tools/research/audit/bias_test_invariants.py -q
"""
import numpy as np
import pytest

from bias_common import L, COLS, build, q, rand_bars, rand_params, rand_spreads, same, trades

N = 250      # random days per property


def _desc(seed, p, a, b):
    return f"seed={seed} params={p}\n--- reference\n{a.to_string()}\n--- variant\n{b.to_string()}"


def _replace_after(rng, bars, minute, last=None):
    """bars with every bar later than `minute` replaced by a fresh random path (other prices, other minutes)."""
    head = [b for b in bars if b[0] <= minute]
    if last is None:
        last = max(b[0] for b in bars)
    if minute >= last:
        return head
    tail = rand_bars(rng, m0=minute + 1, n_or=0, n_sess=last - minute, vol=float(rng.choice([0.2, 0.6, 1.5])),
                     start=head[-1][4] + float(rng.choice([-3.0, 0.0, 3.0])), missing=0.15)
    return head + tail


def test_finished_trades_do_not_depend_on_later_bars():
    """Trade k is closed inside bar x_k: nothing after that bar may change trades 0..k (entry, fill, exit, R)."""
    checked = 0
    for seed in range(N):
        rng = np.random.default_rng(seed)
        bars = rand_bars(rng, vol=float(rng.choice([0.3, 0.6, 1.0])), missing=float(rng.choice([0.0, 0.1])))
        sp = rand_spreads(rng, bars)
        p = rand_params(rng, stop_modes=(0, 1, 3, 4))
        ref = trades(build(bars, spreads=sp), **p)
        for k in range(len(ref)):
            if ref.reason[k] == 5:
                continue                # closed because the data ended: by definition it depends on where the data ends
            nb = _replace_after(rng, bars, int(ref.exit_min[k]))
            sp2 = {**rand_spreads(rng, nb), **{m: v for m, v in sp.items() if m <= int(ref.exit_min[k])}}
            var = trades(build(nb, spreads=sp2), **p)
            assert same(ref, var, n=k + 1), _desc(seed, p, ref, var)
            checked += 1
    assert checked > 100


def test_entries_do_not_depend_on_bars_after_the_entry_bar():
    cols = ["dir", "entry_min", "fill", "D"]
    checked = 0
    for seed in range(N):
        rng = np.random.default_rng(1000 + seed)
        bars = rand_bars(rng, vol=float(rng.choice([0.3, 0.6, 1.0])), missing=float(rng.choice([0.0, 0.1])))
        sp = rand_spreads(rng, bars)
        p = rand_params(rng, stop_modes=(0, 1, 3, 4))
        ref = trades(build(bars, spreads=sp), **p)
        if len(ref) == 0:
            continue
        k = 0                                             # first trade of the day: no earlier exit can interfere
        nb = _replace_after(rng, bars, int(ref.entry_min[k]))
        sp2 = {**rand_spreads(rng, nb), **{m: v for m, v in sp.items() if m <= int(ref.entry_min[k])}}
        var = trades(build(nb, spreads=sp2), **p)
        assert len(var) >= 1 and same(ref, var, n=1, cols=cols), _desc(seed, p, ref, var)
        checked += 1
    assert checked > 50


@pytest.mark.parametrize("mode", [1, 2])
def test_market_entries_use_only_the_open_of_the_entry_bar(mode):
    """Modes 1 and 2 buy / sell at the open of a bar: the high, low, close and later spreads of that bar are the future."""
    cols = ["dir", "entry_min", "fill", "D"]
    checked = 0
    for seed in range(N):
        rng = np.random.default_rng(2000 + seed)
        bars = rand_bars(rng, vol=float(rng.choice([0.3, 0.6, 1.0])))
        sp = rand_spreads(rng, bars)
        p = rand_params(rng, modes=(mode,), stop_modes=(0, 1, 3, 4))
        ref = trades(build(bars, spreads=sp), **p)
        if len(ref) == 0:
            continue
        em = int(ref.entry_min[0])
        nb, sp2 = [], dict(sp)
        for (m, o, h, l, c) in bars:
            if m == em:                                   # same open, same spread at the open, everything else redrawn
                c2 = q(o + rng.normal(0, 2.0)); h2 = max(o, c2) + q(abs(rng.normal(0, 2.0)) + 1 / 64); l2 = min(o, c2) - q(abs(rng.normal(0, 2.0)) + 2 / 64)
                nb.append((m, o, h2, l2, c2)); sp2[m] = (sp[m][0], q(rng.uniform(0, 3)), q(rng.uniform(0, 3)), q(rng.uniform(0, 3)))
            elif m < em:
                nb.append((m, o, h, l, c))
        nb = _replace_after(rng, nb, em, last=max(b[0] for b in bars))
        for b in nb:
            sp2.setdefault(b[0], (0.25, 0.25, 0.25, 0.25))
        var = trades(build(nb, spreads=sp2), **p)
        assert len(var) >= 1 and same(ref, var, n=1, cols=cols), _desc(seed, p, ref, var)
        checked += 1
    assert checked > 30


def test_opening_range_and_atr_stop_ignore_the_session():
    for seed in range(60):
        rng = np.random.default_rng(3000 + seed)
        bars = rand_bars(rng)
        a = L.run(build(bars), mode=0)
        b = L.run(build(_replace_after(rng, bars, 584)), mode=0)
        for k in ("rng", "orh", "orl", "oro", "orc"):
            assert np.array_equal(a.attrs["or"][k], b.attrs["or"][k], equal_nan=True)


def _mirror(bars, s, K=400.0):
    """Mirror image of bid bars with a constant spread s: the bid of the mirror market is K - ask."""
    return [(m, K - o - s, K - l - s, K - h - s, K - c - s) for (m, o, h, l, c) in bars]


def test_long_short_mirror_symmetry():
    """Constant spread, no bps / % parameter: the mirror market must give the mirror trades with exactly the same R.
    Any asymmetry between the long and the short code path (a spread on the wrong side, a wrong sign in the break-even,
    trailing, partial or time-exit branch) breaks this."""
    n_trades = 0
    for seed in range(2 * N):
        rng = np.random.default_rng(4000 + seed)
        bars = rand_bars(rng, vol=float(rng.choice([0.3, 0.6, 1.0])), missing=float(rng.choice([0.0, 0.1])))
        s = float(rng.choice([0.0, 0.125, 0.5, 1.0]))
        p = rand_params(rng, pess=(0,), exact=True)
        a = trades(build(bars, spread=s), **p)
        b = trades(build(_mirror(bars, s), spread=s), **p)
        assert len(a) == len(b), _desc(seed, p, a, b)
        if len(a):
            assert np.array_equal(a.dir.values, -b.dir.values), _desc(seed, p, a, b)
            assert same(a, b, cols=["entry_min", "exit_min", "D", "reason"], tol=1e-9), _desc(seed, p, a, b)
            assert np.allclose(a.R.values, b.R.values, rtol=0, atol=1e-9), _desc(seed, p, a, b)
            n_trades += len(a)
    assert n_trades > 300


def test_mirror_symmetry_with_the_pessimistic_path():
    """pess=1 keeps the symmetry as long as no bar of a flat mode-0 day spans both triggers (there the code gives the
    priority to the long side by construction)."""
    n_trades = 0
    for seed in range(2 * N):
        rng = np.random.default_rng(4500 + seed)
        bars = rand_bars(rng, vol=float(rng.choice([0.3, 0.6])))
        s = float(rng.choice([0.0, 0.125, 0.5]))
        p = rand_params(rng, modes=(1, 2, 3), pess=(1,), exact=True)
        a = trades(build(bars, spread=s), **p)
        b = trades(build(_mirror(bars, s), spread=s), **p)
        assert len(a) == len(b) and np.array_equal(a.dir.values, -b.dir.values), _desc(seed, p, a, b)
        assert np.allclose(a.R.values, b.R.values, rtol=0, atol=1e-9), _desc(seed, p, a, b)
        n_trades += len(a)
    assert n_trades > 200


def test_price_scale_invariance():
    """R does not depend on the price unit: prices and spreads x 2 -> same R, fills and D x 2."""
    for seed in range(N):
        rng = np.random.default_rng(5000 + seed)
        bars = rand_bars(rng, missing=0.05)
        sp = rand_spreads(rng, bars)
        p = rand_params(rng, stop_modes=(0, 1, 3, 4))
        p.pop("sp_add", None)
        a = trades(build(bars, spreads=sp), **p)
        b2 = [(m, 2 * o, 2 * h, 2 * l, 2 * c) for (m, o, h, l, c) in bars]
        b = trades(build(b2, spreads={m: tuple(2 * x for x in v) for m, v in sp.items()}), **p)
        assert len(a) == len(b), _desc(seed, p, a, b)
        assert same(a, b, cols=["dir", "entry_min", "exit_min", "reason"]) and np.allclose(a.R, b.R, atol=1e-9) \
            and np.allclose(2 * a.fill, b.fill, atol=1e-9) and np.allclose(2 * a.D, b.D, atol=1e-9), _desc(seed, p, a, b)


def test_time_shift_invariance():
    """No minute is hard coded: the whole day 47 minutes earlier, with shifted parameters, gives the same trades."""
    sh = -47
    for seed in range(N):
        rng = np.random.default_rng(6000 + seed)
        bars = rand_bars(rng, missing=0.05)
        sp = rand_spreads(rng, bars)
        p = rand_params(rng)
        a = trades(build(bars, spreads=sp), **p)
        p2 = dict(p, or_start=570 + sh, last_entry=p["last_entry"] + sh, flat_time=p["flat_time"] + sh)
        b = trades(build([(m + sh, o, h, l, c) for (m, o, h, l, c) in bars], spreads={m + sh: v for m, v in sp.items()}), **p2)
        assert len(a) == len(b), _desc(seed, p, a, b)
        if len(a):
            assert np.array_equal(a.entry_min.values + sh, b.entry_min.values) and np.array_equal(a.exit_min.values + sh, b.exit_min.values)
            assert same(a, b, cols=["dir", "fill", "D", "R", "reason"]), _desc(seed, p, a, b)


def test_days_are_independent_and_trades_never_cross_a_day():
    """Three days simulated together == each day alone (stop modes that do not use the ATR): no state leaks."""
    dates = ["2024-01-09", "2024-01-10", "2024-01-11"]
    for seed in range(120):
        rng = np.random.default_rng(7000 + seed)
        days = [rand_bars(rng, n_sess=int(rng.choice([40, 120])), missing=float(rng.choice([0.0, 0.2]))) for _ in dates]
        p = rand_params(rng)
        s = float(rng.choice([0.125, 0.5]))
        full = L.run(build(days[0], spread=s, date=dates[0], extra_days=list(zip(dates[1:], days[1:]))), **p)
        got = []
        for dte, bars in zip(dates, days):
            t = L.run(build(bars, spread=s, date=dte), **p)
            assert (t.date.dt.strftime("%Y-%m-%d") == dte).all()
            got.append(t)
        alone = np.vstack([t[COLS].to_numpy(dtype=float) for t in got])
        assert len(full) == len(alone) and np.array_equal(full[COLS].to_numpy(dtype=float), alone), f"seed={seed} params={p}"
        assert list(full.date.dt.strftime("%Y-%m-%d")) == [dte for dte, t in zip(dates, got) for _ in range(len(t))]
        # entry and exit of every trade lie on the calendar day of the trade (New York time)
        ent = (np.asarray(full.entry_ts.values, dtype="int64")).astype("datetime64[s]"); ex = (np.asarray(full.exit_ts.values, dtype="int64")).astype("datetime64[s]")
        assert (ex >= ent).all()
        for e, x, dte in zip(ent, ex, full.date):
            lo = np.datetime64(dte.strftime("%Y-%m-%d") + "T05:00:00"); hi = lo + np.timedelta64(24, "h")   # NY winter day in UTC
            assert lo <= e < hi and lo <= x < hi


def test_view_gives_the_same_result_as_scanning_the_whole_day():
    """run() simulates on a view [or_start, flat_time+30): bars before / after must not matter, nor shift the days."""
    for seed in range(120):
        rng = np.random.default_rng(8000 + seed)
        p = rand_params(rng)
        dates = ["2024-01-09", "2024-01-10", "2024-01-11"]
        days = []
        for _ in dates:
            core = rand_bars(rng, n_sess=140)                                        # 570 .. 724, flat_time <= 700
            pre = rand_bars(rng, m0=int(rng.choice([300, 480, 540])), n_or=0, n_sess=int(rng.choice([0, 5, 30])))
            post = rand_bars(rng, m0=int(rng.choice([740, 900])), n_or=0, n_sess=int(rng.choice([0, 3, 60])))
            days.append([b for b in pre if b[0] < 570] + core + post)
        d = build(days[0], spread=0.25, date=dates[0], extra_days=list(zip(dates[1:], days[1:])))
        a = L.run(d, **p)
        P = L.make_params(**p)
        res = L._simulate(d.i0, d.i1, d.mod, d.o, d.h, d.l, d.c, d.so, d.sh, d.sl, d.sc, d.atr, d.flatcap, P)
        assert len(res[0]) == len(a), f"seed={seed} params={p}"
        assert np.array_equal(res[0], a.day_idx.values) and np.array_equal(res[1], a.dir.values)
        assert np.array_equal(d.ts[res[2]], a.entry_ts.values) and np.array_equal(d.ts[res[3]], a.exit_ts.values)
        assert np.array_equal(res[4], a.fill.values) and np.array_equal(res[6], a.R.values) and np.array_equal(res[7], a.reason.values)


def test_fills_are_prices_that_existed_in_the_bar():
    """Without partial close the exit price can be recovered from R: every entry / exit must be a price of its bar, on
    the right side of the book (long: buys at an ask, sells at a bid; short: the opposite)."""
    n = 0
    for seed in range(2 * N):
        rng = np.random.default_rng(9000 + seed)
        bars = rand_bars(rng, vol=float(rng.choice([0.3, 0.6, 1.0])), missing=float(rng.choice([0.0, 0.1])))
        sp = rand_spreads(rng, bars)
        p = rand_params(rng, exact=True)
        p.pop("part_R", None); p.pop("part_frac", None)
        t = trades(build(bars, spreads=sp), **p)
        B = {b[0]: b for b in bars}
        last = max(B)
        for r in t.itertuples():
            x = r.fill + r.dir * r.R * r.D                       # exit price
            _, eo, eh, el, ec = B[r.entry_min]; _, xo, xh, xl, xc = B[r.exit_min]
            es, xs = sp[r.entry_min], sp[r.exit_min]
            eps = 1e-9
            msg = f"seed={seed} params={p}\n{t.to_string()}\nrow {r}"
            if r.dir == 1:
                assert el + min(es) - eps <= r.fill <= eh + max(es) + eps, msg          # bought at an ask of the entry bar
            else:
                assert el - eps <= r.fill <= eh + eps, msg                              # sold at a bid of the entry bar
            if r.reason == 3:
                assert abs(x - (xo if r.dir == 1 else xo + xs[0])) < eps, msg
            elif r.reason == 5:
                assert r.exit_min == max(m for m in B if m < p["flat_time"] + 30) and abs(x - (xc if r.dir == 1 else xc + xs[3])) < eps, msg
            elif r.reason == 2:
                assert abs(r.R - p["tp_R"]) < eps, msg
                assert (xh >= x - eps) if r.dir == 1 else (xl + min(xs) <= x + eps), msg  # the take profit was reachable
            else:
                if r.dir == 1:
                    assert xl - eps <= x <= xh + eps, msg                                 # sold at a bid of the exit bar
                else:
                    assert xl + min(xs) - eps <= x <= xh + max(xs) + eps, msg             # bought back at an ask of the exit bar
                if r.reason == 1:
                    assert r.R <= -1.0 + eps, msg                                        # initial stop: never better than -1 R
            assert r.exit_min >= r.entry_min and r.D > 0
            n += 1
    assert n > 300
