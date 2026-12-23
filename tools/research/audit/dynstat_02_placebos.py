"""dynstat 2 - placebo tests of the paper configuration ("now" costs, US100, volatility-target sizing 2 % / max 4).

    python3 tools/research/audit/dynstat_02_placebos.py a      random direction on the same entry and exit bars
    python3 tools/research/audit/dynstat_02_placebos.py b      band profile of another day (level / time-of-day shape)
    python3 tools/research/audit/dynstat_02_placebos.py c      the same rules anchored on a fake open
    python3 tools/research/audit/dynstat_02_placebos.py d      (extra) the whole pipeline on sign-randomised minute bars

Every placebo reports the percentile of the real strategy inside the placebo distribution (100 = better than every
placebo) for the annualised Sharpe ratio of the daily returns and for the mean net return per trade.
"""
import copy
import sys
import time
import warnings

import numpy as np
import pandas as pd

import dynstat_common as C

Dn = C.Dn
SEED = 20240102


def positions(B):
    """Day indices (in data.days) of the sessions of each period, as oprdyn.daily_returns selects them."""
    return {p: np.flatnonzero(B.S.ok & B.masks[p]) for p in C.PERIODS}


def day_stats(s, n, lev, pos):
    """{period: (annualised Sharpe of the levered daily returns, mean bp per trade, trades)} from per-day sums."""
    out = {}
    for p, idx in pos.items():
        x = s[idx] * lev[idx]
        sd = x.std(ddof=1)
        nt = n[idx].sum()
        out[p] = (float(x.mean() / sd * np.sqrt(C.PPY)) if sd > 0 else 0.0, float(s[idx].sum() / nt * 1e4) if nt > 0 else float("nan"), int(nt))
    return out


def describe(real, null):
    null = np.asarray(null, dtype=float)
    q = np.quantile(null, [0.05, 0.5, 0.95])
    return dict(real=float(real), null_mean=float(null.mean()), null_sd=float(null.std(ddof=1)), null_p5=float(q[0]), null_med=float(q[1]),
                null_p95=float(q[2]), null_max=float(null.max()), pctile=C.pctile_of(real, null),
                p_one_sided=float((1 + (null >= real).sum()) / (len(null) + 1)), n=int(len(null)))


def line(tag, d, unit=""):
    return (f"  {tag:<34s} real {d['real']:7.2f}{unit} | placebo mean {d['null_mean']:6.2f} sd {d['null_sd']:5.2f} "
            f"[5% {d['null_p5']:6.2f} .. 95% {d['null_p95']:6.2f}] max {d['null_max']:6.2f} | percentile of the real {d['pctile']:6.2f}  p = {d['p_one_sided']:.4f}")


# ---------------------------------------------------------------------------------------------------------------------
# (a) random direction
# ---------------------------------------------------------------------------------------------------------------------
def mirror_returns(B, tr):
    """Net return of a LONG and of a SHORT held between the entry bar and the exit bar of every trade, with the fills of
    the engine: buys at bid + spread, sells at the bid, both at the open of the bar (reason 5 = the data of the day stopped
    before the flat time: exit on the last close)."""
    v = B.S.v
    i_in = tr["in_idx"].values
    i_out = np.searchsorted(v["ts"], tr["exit_ts"].values)
    assert (v["ts"][i_out] == tr["exit_ts"].values).all() and (v["ts"][i_in] == tr["entry_ts"].values).all()
    eod = tr["reason"].values == 5
    bid_in = v["o"][i_in]; ask_in = bid_in + v["so"][i_in]
    bid_out = np.where(eod, v["c"][i_out], v["o"][i_out])
    ask_out = bid_out + np.where(eod, v["sc"][i_out], v["so"][i_out])
    ret_long = (bid_out - ask_in) / ask_in
    ret_short = (bid_in - ask_out) / bid_in
    return ret_long, ret_short


def part_a(n_draw=5000):
    B = C.Base()
    tr = B.run(period="ALL")
    rl, rs = mirror_returns(B, tr)
    dirs = tr["dir"].values
    rebuilt = np.where(dirs == 1, rl, rs)
    err = float(np.max(np.abs(rebuilt - tr["ret"].values)))
    print(f"(a) {len(tr)} trades; the long/short replay reproduces the engine's returns: max |diff| = {err:.2e}")
    assert err < 1e-12
    lev = B.lev()
    pos = positions(B)
    day = tr["day_idx"].values
    assert (np.diff(day) >= 0).all()
    starts = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    udays = day[starts]
    lev_tr = lev[day]
    dates = tr["date"].values
    rng = np.random.default_rng(SEED)

    def stats(R):
        """R: (draws, trades) unlevered returns -> {period: (sharpe[draws], avg_bp[draws])}"""
        R = np.atleast_2d(R)
        D = np.add.reduceat(R * lev_tr[None, :], starts, axis=1)
        out = {}
        for p, idx in pos.items():
            a, b = C.PERIODS[p]
            cols = np.isin(udays, idx)
            n = len(idx)
            Dp = D[:, cols]
            m = Dp.sum(axis=1) / n
            var = ((Dp ** 2).sum(axis=1) - n * m * m) / (n - 1)
            tsel = (dates >= np.datetime64(a)) & (dates < np.datetime64(b))
            out[p] = (m / np.sqrt(var) * np.sqrt(C.PPY), R[:, tsel].mean(axis=1) * 1e4, int(tsel.sum()))
        return out

    real = stats(rebuilt)
    # check against the daily series of the engine
    for p in pos:
        dr = B.daily(C.split_tr(tr, p), p)
        assert abs(C.sharpe(dr.values) - real[p][0][0]) < 1e-9, (p, C.sharpe(dr.values), real[p][0][0])
    coin = rng.random((n_draw, len(tr))) < 0.5
    null_coin = stats(np.where(coin, rl, rs))
    perm = np.empty((n_draw, len(tr)), dtype=bool)           # same number of longs and shorts as the strategy, per period
    for p in ("DESIGN", "VALID"):
        a, b = C.PERIODS[p]
        tsel = np.flatnonzero((dates >= np.datetime64(a)) & (dates < np.datetime64(b)))
        base = dirs[tsel] == 1
        for k in range(n_draw):
            perm[k, tsel] = rng.permutation(base)
    null_perm = stats(np.where(perm, rl, rs))
    fade = stats(np.where(dirs == 1, rs, rl))
    alll = stats(rl); alls = stats(rs)
    out = {"n_draw": n_draw, "trades": int(len(tr)), "replay_max_abs_diff": err, "periods": {}}
    for p in ("DESIGN", "VALID", "ALL"):
        a, b = C.PERIODS[p]
        tsel = (dates >= np.datetime64(a)) & (dates < np.datetime64(b))
        nl = int((dirs[tsel] == 1).sum()); ns = int((dirs[tsel] == -1).sum())
        long_bp = float(tr["ret"].values[tsel & (dirs == 1)].mean() * 1e4); short_bp = float(tr["ret"].values[tsel & (dirs == -1)].mean() * 1e4)
        r = dict(trades=real[p][2], longs=nl, shorts=ns, long_avg_bp=long_bp, short_avg_bp=short_bp,
                 real_sharpe=float(real[p][0][0]), real_avg_bp=float(real[p][1][0]),
                 fade_sharpe=float(fade[p][0][0]), fade_avg_bp=float(fade[p][1][0]),
                 always_long_sharpe=float(alll[p][0][0]), always_long_avg_bp=float(alll[p][1][0]),
                 always_short_sharpe=float(alls[p][0][0]), always_short_avg_bp=float(alls[p][1][0]),
                 round_trip_cost_bp=float(-(rl[tsel] + rs[tsel]).mean() / 2 * 1e4),     # long + short of the same bars = -(both spreads)
                 coin_sharpe=describe(real[p][0][0], null_coin[p][0]), coin_avg_bp=describe(real[p][1][0], null_coin[p][1]),
                 perm_sharpe=describe(real[p][0][0], null_perm[p][0]), perm_avg_bp=describe(real[p][1][0], null_perm[p][1]))
        out["periods"][p] = r
        print(f"\n=== {p}: {r['trades']} trades ({nl} long {long_bp:+.2f} bp, {ns} short {short_bp:+.2f} bp); spread cost of one round trip {r['round_trip_cost_bp']:.2f} bp")
        print(f"  real strategy          Sharpe {r['real_sharpe']:6.2f}   {r['real_avg_bp']:+6.2f} bp per trade")
        print(f"  fade (opposite side)   Sharpe {r['fade_sharpe']:6.2f}   {r['fade_avg_bp']:+6.2f} bp per trade")
        print(f"  always long same bars  Sharpe {r['always_long_sharpe']:6.2f}   {r['always_long_avg_bp']:+6.2f} bp per trade")
        print(f"  always short same bars Sharpe {r['always_short_sharpe']:6.2f}   {r['always_short_avg_bp']:+6.2f} bp per trade")
        print(line("coin flip, Sharpe", r["coin_sharpe"]))
        print(line("coin flip, bp per trade", r["coin_avg_bp"]))
        print(line("shuffled sides (same long share), Sharpe", r["perm_sharpe"]))
        print(line("shuffled sides, bp per trade", r["perm_avg_bp"]))
    print("\nwritten:", C.save("dynstat_02a_random_direction.json", out))


# ---------------------------------------------------------------------------------------------------------------------
# (b) band profile of another day
# ---------------------------------------------------------------------------------------------------------------------
def part_b(n_draw=500):
    B = C.Base()
    S = B.S
    F = C.Fast(B)
    lev = B.lev(); pos = positions(B); mask = B.masks["ALL"]
    sg = S.sigma(14)
    hi = np.fmax(S.O, S.prev_close); lo = np.fmin(S.O, S.prev_close)

    def bands(sgp):
        return (hi[:, None] * (1.0 + sgp))[S.day_of, S.k], (lo[:, None] * (1.0 - sgp))[S.day_of, S.k]

    ub0, lb0 = bands(sg)
    assert np.array_equal(ub0, B.ub, equal_nan=True) and np.array_equal(lb0, B.lb, equal_nan=True)
    s0, n0 = F.day_sums(ub0, lb0, mask)
    real = day_stats(s0, n0, lev, pos)
    tr = B.run(period="ALL")
    assert int(n0.sum()) == len(tr) and abs(s0.sum() - tr["ret"].sum()) < 1e-12      # the fast path is the engine's run
    cols = np.arange(29, 360, 30)                 # the 12 bars read by the decisions 10:00 ... 15:30 (bar M-1)
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lvl = np.nanmean(sg[:, cols], axis=1)     # level of the day's profile = its mean over the decision bars
    year = B.days.year.values
    usable = S.ok & mask & np.isfinite(lvl)
    pools = [np.flatnonzero(usable & (year == y)) for y in sorted(set(year[usable]))]
    allpool = np.flatnonzero(usable)
    print(f"(b) real: " + ", ".join(f"{p} Sharpe {real[p][0]:.2f} / {real[p][1]:+.2f} bp / {real[p][2]} trades" for p in real))
    print(f"    donor pools per year: {[len(x) for x in pools]}; level of the profile (mean sigma over the 12 decision bars), median per year in bp: "
          f"{[round(float(np.median(lvl[x]) * 1e4), 1) for x in pools]}")
    shape = sg / lvl[:, None]
    gen_shape = np.nanmean(shape[allpool], axis=0)
    sq = np.sqrt(np.arange(S.n) + 1.0); sq = sq / sq[cols].mean()
    print("    average shape sigma(t) / level at the decision bars:", np.round(gen_shape[cols], 2).tolist())
    print("    sqrt(t) shape at the decision bars:                 ", np.round(sq[cols], 2).tolist())
    # how different are two days of the same year?  ratio of the levels donor / own
    rng = np.random.default_rng(SEED + 1)

    def donors(pool_list):
        don = np.arange(len(lvl))
        for pool in pool_list:
            m = len(pool)
            j = rng.integers(0, m - 1, size=m)
            j += j >= np.arange(m)
            don[pool] = pool[j]
        return don

    variants = {
        "day_same_year": lambda don: sg[don],                                        # level and shape of another day
        "shape_same_year": lambda don: sg[don] * (lvl / lvl[don])[:, None],          # own level, shape of another day
        "level_same_year": lambda don: sg * (lvl[don] / lvl)[:, None],               # own shape, level of another day
        "day_any_year": lambda don: sg[don],
    }
    out = {"n_draw": n_draw, "real": real, "random": {}, "deterministic": {}}
    t0 = time.time()
    for name, f in variants.items():
        res = {p: ([], [], []) for p in pos}
        ratio = []; changed = []; corr = []
        for k in range(n_draw):
            don = donors([allpool] if name == "day_any_year" else pools)
            if k < 20:
                ratio.append(np.abs(np.log(lvl[don[allpool]] / lvl[allpool])))
            s, n = F.day_sums(*bands(f(don)), mask)
            if k < 20:                                # how much does the placebo change the trading?
                ia = pos["ALL"]
                traded = (n0[ia] > 0) | (n[ia] > 0)
                changed.append(float((np.abs(s[ia] - s0[ia]) > 1e-12)[traded].mean()))
                corr.append(float(np.corrcoef(s[ia] * lev[ia], s0[ia] * lev[ia])[0, 1]))
            st = day_stats(s, n, lev, pos)
            for p in pos:
                res[p][0].append(st[p][0]); res[p][1].append(st[p][1]); res[p][2].append(st[p][2])
        r = float(np.exp(np.median(np.concatenate(ratio))))
        out["random"][name] = {"median_level_ratio": r, "traded_days_with_a_different_pnl_pct": float(np.mean(changed) * 100),
                               "corr_daily_returns_with_real": float(np.mean(corr))}
        print(f"\n--- {name}: {n_draw} draws ({time.time() - t0:.0f} s); the donor's level differs from the day's own by a median factor {r:.2f}; "
              f"the placebo changes the P&L of {np.mean(changed) * 100:.0f} % of the traded days (correlation of its daily returns with the real strategy {np.mean(corr):.2f})")
        for p in ("DESIGN", "VALID", "ALL"):
            d1 = describe(real[p][0], res[p][0]); d2 = describe(real[p][1], res[p][1])
            out["random"][name][p] = dict(sharpe=d1, avg_bp=d2, trades_mean=float(np.mean(res[p][2])), trades_real=real[p][2])
            print(line(f"{p} Sharpe", d1))
            print(line(f"{p} bp per trade ({np.mean(res[p][2]):.0f} trades)", d2))
    det = {
        "flat (own level, no time shape)": np.repeat(lvl[:, None], S.n, axis=1),
        "sqrt(t) shape, own level": lvl[:, None] * sq[None, :],
        "average shape, own level": lvl[:, None] * gen_shape[None, :],
        "zero width (bands = open / previous close)": np.where(np.isfinite(sg), 0.0, np.nan),
        "half width (0.5 x sigma)": 0.5 * sg,
        "double width (2 x sigma)": 2.0 * sg,
        "triple width (3 x sigma)": 3.0 * sg,
    }
    print("\n--- deterministic profiles")
    for name, sgp in det.items():
        s, n = F.day_sums(*bands(sgp), mask)
        st = day_stats(s, n, lev, pos)
        out["deterministic"][name] = st
        print(f"  {name:<44s} " + " | ".join(f"{p} Sharpe {st[p][0]:5.2f} {st[p][1]:+5.2f} bp {st[p][2]:5d} tr" for p in ("DESIGN", "VALID", "ALL")))
    print(f"  {'real profile':<44s} " + " | ".join(f"{p} Sharpe {real[p][0]:5.2f} {real[p][1]:+5.2f} bp {real[p][2]:5d} tr" for p in ("DESIGN", "VALID", "ALL")))
    print("\nwritten:", C.save("dynstat_02b_random_days.json", out))


# ---------------------------------------------------------------------------------------------------------------------
# (c) fake open
# ---------------------------------------------------------------------------------------------------------------------
def part_c(n_draw=2000):
    B = C.Base()
    S = B.S
    lev = B.lev(); pos = positions(B)
    mask = B.masks["ALL"] & S.ok                  # the fake sessions only trade the days of the real strategy
    F = C.Fast(B)
    s0, n0 = F.day_sums(B.ub, B.lb, mask)
    real = day_stats(s0, n0, lev, pos)
    ubn, lbn = S.noise_bands(14, 1.0, gap=False)
    sn, nn = F.day_sums(ubn, lbn, mask)
    real_nogap = day_stats(sn, nn, lev, pos)
    print("(c) real anchor 09:30:           " + " | ".join(f"{p} Sharpe {real[p][0]:5.2f} {real[p][1]:+5.2f} bp {real[p][2]:5d} tr" for p in ("DESIGN", "VALID", "ALL")))
    print("    real anchor, bands on the open only (no previous close): " + " | ".join(f"{p} Sharpe {real_nogap[p][0]:5.2f} {real_nogap[p][1]:+5.2f} bp {real_nogap[p][2]:5d} tr" for p in ("DESIGN", "VALID", "ALL")))
    anchors = list(range(575, 841, 5))            # 09:35 ... 14:00
    rows = []
    per_day = {"fake": [], "fake_pc": []}
    t0 = time.time()
    for A in anchors:
        d2 = copy.copy(B.dn); d2._views = {}; d2.open_min = A
        S2 = Dn.Session(d2)
        F2 = C.Fast(B, S2)
        kw = dict(first=A + 30, open_min=A)
        u1, l1 = S2.noise_bands(14, 1.0, gap=False)          # bands around the fake open only
        s1, n1 = F2.day_sums(u1, l1, mask, **kw)
        u2, l2 = S2.noise_bands(14, 1.0, gap=True)           # literal rule: max / min(fake open, yesterday's cash close)
        s2, n2 = F2.day_sums(u2, l2, mask, **kw)
        s3, n3 = F.day_sums(B.ub, B.lb, mask, first=A + 30)  # control: real anchor, decisions in the same window
        per_day["fake"].append(s1); per_day["fake_pc"].append(s2)
        rows.append(dict(anchor=A, hhmm=f"{A // 60:02d}:{A % 60:02d}", fake=day_stats(s1, n1, lev, pos), fake_pc=day_stats(s2, n2, lev, pos),
                         control=day_stats(s3, n3, lev, pos)))
    print(f"    {len(anchors)} fake anchors simulated in {time.time() - t0:.0f} s (decisions every 30 minutes from anchor + 30, flat 15:59)")
    out = {"real": real, "real_nogap": real_nogap, "anchors": rows, "summary": {}}
    for p in ("DESIGN", "VALID", "ALL"):
        print(f"\n=== {p}   (Sharpe / bp per trade / trades)")
        print("  anchor | fake open (bands on the fake open) | fake open + yesterday's close | REAL 09:30 anchor, same decision window")
        for r in rows:
            if r["anchor"] % 30 == 0:
                f1, f2, c = r["fake"][p], r["fake_pc"][p], r["control"][p]
                print(f"  {r['hhmm']}  | {f1[0]:6.2f} {f1[1]:+6.2f} {f1[2]:5d}            | {f2[0]:6.2f} {f2[1]:+6.2f} {f2[2]:5d}       | {c[0]:6.2f} {c[1]:+6.2f} {c[2]:5d}")
        summ = {}
        for key in ("fake", "fake_pc"):
            sh = np.array([r[key][p][0] for r in rows]); bp = np.array([r[key][p][1] for r in rows])
            csh = np.array([r["control"][p][0] for r in rows]); cbp = np.array([r["control"][p][1] for r in rows])
            summ[key] = dict(sharpe=describe(real[p][0], sh), avg_bp=describe(real[p][1], bp),
                             control_beats_fake_sharpe_pct=float((csh > sh).mean() * 100), control_beats_fake_bp_pct=float((cbp > bp).mean() * 100),
                             mean_control_minus_fake_sharpe=float((csh - sh).mean()), mean_control_minus_fake_bp=float((cbp - bp).mean()),
                             best_anchor=rows[int(np.argmax(sh))]["hhmm"])
            print(line(f"all {len(rows)} anchors [{key}] Sharpe", summ[key]["sharpe"]))
            print(line(f"all {len(rows)} anchors [{key}] bp/trade", summ[key]["avg_bp"]))
            print(f"      same decision window: the real anchor beats the fake one for {summ[key]['control_beats_fake_sharpe_pct']:.0f} % of the anchors on Sharpe "
                  f"(mean difference {summ[key]['mean_control_minus_fake_sharpe']:+.2f}), {summ[key]['control_beats_fake_bp_pct']:.0f} % on bp per trade "
                  f"(mean difference {summ[key]['mean_control_minus_fake_bp']:+.2f} bp); best fake anchor {summ[key]['best_anchor']}")
        out["summary"][p] = summ
    # anchors BEFORE the cash open: what a one-hour clock error of the robot (daylight saving) would do
    print("\n--- fake open before the cash open (same rules, decisions from anchor + 30; e.g. a clock error of the robot)")
    out["pre_open_anchors"] = []
    for A in (510, 540):
        d2 = copy.copy(B.dn); d2._views = {}; d2.open_min = A
        S2 = Dn.Session(d2)
        F2 = C.Fast(B, S2)
        u2, l2 = S2.noise_bands(14, 1.0, gap=True)
        s2, n2 = F2.day_sums(u2, l2, mask, first=A + 30, open_min=A)
        st = day_stats(s2, n2, lev, pos)
        out["pre_open_anchors"].append(dict(anchor=A, hhmm=f"{A // 60:02d}:{A % 60:02d}", stats=st))
        print(f"  anchor {A // 60:02d}:{A % 60:02d}: " + " | ".join(f"{p} Sharpe {st[p][0]:5.2f} {st[p][1]:+5.2f} bp {st[p][2]:5d} tr" for p in ("DESIGN", "VALID", "ALL")))
    # random draws: every day gets its own fake open, drawn among the anchors
    rng = np.random.default_rng(SEED + 2)
    nd = len(lev)
    out["random_anchor_per_day"] = {}
    print(f"\n--- a random fake open for every day ({n_draw} draws among the {len(anchors)} anchors)")
    for key in ("fake", "fake_pc"):
        M = np.vstack(per_day[key])                      # (anchors, days) unlevered day sums
        null = {p: [] for p in pos}
        for _ in range(n_draw):
            pick = rng.integers(0, len(anchors), size=nd)
            s = M[pick, np.arange(nd)]
            for p, idx in pos.items():
                x = s[idx] * lev[idx]
                null[p].append(x.mean() / x.std(ddof=1) * np.sqrt(C.PPY))
        out["random_anchor_per_day"][key] = {}
        for p in ("DESIGN", "VALID", "ALL"):
            d = describe(real[p][0], null[p])
            out["random_anchor_per_day"][key][p] = d
            print(line(f"{p} [{key}] Sharpe", d))
    print("\nwritten:", C.save("dynstat_02c_fake_open.json", out))


# ---------------------------------------------------------------------------------------------------------------------
# (d) sign-randomised minute bars: the whole pipeline on prices without any intraday direction memory
# ---------------------------------------------------------------------------------------------------------------------
class SignNull:
    """Synthetic session bars: every minute bar of the cash session is mirrored (its move from the previous close, its
    body and its high / low) with probability 1/2, independently.  The size of every move, the volatility pattern of the
    day and of the year, the overnight gaps and the spreads (in % of the price) are those of the real data; the direction
    of a minute says nothing about the next one.  On such prices no rule can earn more than minus its costs, so
      * a positive average here would reveal a look-ahead in the engine or in the sizing,
      * the distribution is the null of the complete strategy (levels, anchored average, exits, sizing recomputed)."""

    def __init__(self, B):
        self.B = B
        v = B.S.v
        self.v = v
        lo, lc, lh, ll = np.log(v["o"]), np.log(v["c"]), np.log(v["h"]), np.log(v["l"])
        prev = np.r_[lo[0], lc[:-1]]
        self.a = lo - prev; self.b = lc - lo; self.hu = lh - lo; self.ld = ll - lo
        self.lc = lc; self.l0 = lo[0]
        first = np.zeros(len(lo), bool)
        i0 = v["i0"][v["i1"] > v["i0"]]
        first[i0] = True                              # the overnight gap keeps its sign
        self.first = first
        self.F = C.Fast(B)

    def session(self, rng):
        v = self.v
        s = np.where(rng.random(len(self.a)) < 0.5, -1.0, 1.0)
        a = np.where(self.first, self.a, s * self.a); b = s * self.b
        hu = np.where(s > 0, self.hu, -self.ld); ld = np.where(s > 0, self.ld, -self.hu)
        lc = self.l0 + np.cumsum(a + b)
        lo = lc - b
        scale = np.exp(lc - self.lc)
        view = dict(ts=v["ts"], mod=v["mod"], i0=v["i0"], i1=v["i1"], o=np.exp(lo), h=np.exp(lo + hu), l=np.exp(lo + ld), c=np.exp(lc),
                    so=v["so"] * scale, sh=v["sh"] * scale, sl=v["sl"] * scale, sc=v["sc"] * scale)
        d2 = copy.copy(self.B.dn)
        d2._views = {(int(d2.open_min), int(d2.close_min)): view}
        return Dn.Session(d2)

    def run(self, S2):
        F2 = copy.copy(self.F); F2.S = S2; F2.data = S2.data
        ub, lb = S2.noise_bands(14, 1.0)
        s, n = F2.day_sums(ub, lb, self.B.masks["ALL"])
        lev = np.nan_to_num(np.minimum(4.0, 0.02 / S2.daily_vol(14)), nan=0.0)
        return s, n, lev


def part_d(n_draw=500):
    B = C.Base()
    pos = positions(B)
    N = SignNull(B)
    s0, n0 = N.F.day_sums(B.ub, B.lb, B.masks["ALL"])
    real = day_stats(s0, n0, B.lev(), pos)
    # identity check: without any flip the synthetic session is the real one
    class _NoFlip:
        @staticmethod
        def random(k):
            return np.ones(k)
    S_id = N.session(_NoFlip)
    s_id, n_id, lev_id = N.run(S_id)
    idc = day_stats(s_id, n_id, lev_id, pos)
    print("(d) no flip (identity) through the synthetic path: " + ", ".join(f"{p} Sharpe {idc[p][0]:.4f} / {idc[p][1]:+.4f} bp / {idc[p][2]}" for p in ("DESIGN", "VALID", "ALL")))
    print("    real strategy:                                  " + ", ".join(f"{p} Sharpe {real[p][0]:.4f} / {real[p][1]:+.4f} bp / {real[p][2]}" for p in ("DESIGN", "VALID", "ALL")))
    assert all(idc[p][2] == real[p][2] and abs(idc[p][1] - real[p][1]) < 1e-6 and abs(idc[p][0] - real[p][0]) < 1e-6 for p in pos)
    rng = np.random.default_rng(SEED + 3)
    res = {p: ([], [], []) for p in pos}
    absmove = []
    t0 = time.time()
    for k in range(n_draw):
        S2 = N.session(rng)
        s, n, lev = N.run(S2)
        st = day_stats(s, n, lev, pos)
        for p in pos:
            res[p][0].append(st[p][0]); res[p][1].append(st[p][1]); res[p][2].append(st[p][2])
        if k < 50:
            ok = S2.ok & B.masks["ALL"]
            absmove.append(float(np.nanmean(np.abs(S2.close[ok] / S2.O[ok] - 1.0))))
    okr = B.S.ok & B.masks["ALL"]
    real_move = float(np.nanmean(np.abs(B.S.close[okr] / B.S.O[okr] - 1.0)))
    out = {"n_draw": n_draw, "real": real, "mean_abs_open_to_close_real_pct": real_move * 100, "mean_abs_open_to_close_null_pct": float(np.mean(absmove) * 100), "periods": {}}
    print(f"    {n_draw} synthetic histories in {time.time() - t0:.0f} s; mean |open-to-close move|: real {real_move * 100:.3f} %, synthetic {np.mean(absmove) * 100:.3f} %")
    for p in ("DESIGN", "VALID", "ALL"):
        d1 = describe(real[p][0], res[p][0]); d2 = describe(real[p][1], res[p][1])
        bp = np.array(res[p][1])
        se = float(bp.std(ddof=1) / np.sqrt(len(bp)))
        out["periods"][p] = dict(sharpe=d1, avg_bp=d2, trades_mean=float(np.mean(res[p][2])), trades_real=real[p][2], null_avg_bp_se=se)
        print(line(f"{p} Sharpe", d1))
        print(line(f"{p} bp per trade ({np.mean(res[p][2]):.0f} trades)", d2))
        print(f"      mean of the null {d2['null_mean']:+.3f} bp per trade, standard error {se:.3f} bp  (expected without look-ahead: minus the spread cost, about -0.47 bp)")
    print("\nwritten:", C.save("dynstat_02d_sign_null.json", out))


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "a"
    {"a": part_a, "b": part_b, "c": part_c, "d": part_d}[part]()
