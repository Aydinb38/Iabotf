"""Verifier step 2 - independent re-derivation of the auditor's placebo findings 2a, 2b, 2c, 2d (US100, "now" costs).

Own simulator (dynverif_stats_ind.py), own random draws, own synthetic-price generator.  Part d also measures the POWER
of the sign-randomised test by injecting a deliberate one-bar look-ahead: a test that cannot see a planted look-ahead
proves nothing.

    python3 tools/research/audit/dynverif_stats_02_placebos.py a|b|c|d|e
        e = the same power test pushed through the ENGINE's own compiled function and the auditor's SignNull generator
"""
import math
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dynverif_stats_ind as V  # noqa: E402

PER = ("DESIGN", "VALID", "ALL")
warnings.filterwarnings("ignore", category=RuntimeWarning)      # nanmean of the all-NaN rows (days without a profile)


class Ctx:
    def __init__(self, lo=570):
        self.raw = V.Raw("US100", "now", 0.50)
        self.view = V.View(self.raw, lo)
        self.p = V.Prep(self.view, anchor=570, first=600, step=30)
        self.sig = self.p.sigma(14)
        self.ub, self.lb = self.p.bands(self.sig, 1.0)
        self.nd = len(self.raw.days)
        self.mask = self.raw.period("ALL")
        self.idx = {k: np.flatnonzero(self.p.valid & self.raw.period(k)) for k in PER}
        self.lev = self.p.exposure(0.02, 4.0, 14)
        self.tr = V.run(self.p, self.ub, self.lb, self.mask)
        self.s, self.n = V.day_sums(self.tr, self.nd)

    def stats(self, s, n, lev=None):
        lev = self.lev if lev is None else lev
        out = {}
        for per, i in self.idx.items():
            nt = n[i].sum()
            out[per] = (V.sharpe(s[i] * lev[i]), s[i].sum() / nt * 1e4 if nt > 0 else float("nan"), int(nt))
        return out


def show(tag, real, null):
    null = np.asarray(null, float)
    return (f"  {tag:<40s} real {real:6.2f} | placebo mean {null.mean():6.2f} sd {null.std(ddof=1):5.2f} [5% {np.quantile(null, .05):6.2f} .. 95% {np.quantile(null, .95):6.2f}] "
            f"max {null.max():6.2f} | percentile of the real {V.pct_of(real, null):6.2f}")


# ---------------------------------------------------------------------------------------------------------------------
def part_a(n_draw=5000):
    C = Ctx()
    tr = C.tr
    print("(a) random direction on the same entry and exit bars - own fills, own draws")
    print("auditor: coin flip D 99.98 | 99.98, V 99.96 | 99.36, A 100 | 100 (placebo mean Sharpe -0.17 / -0.12 / -0.15); shuffled sides D 100 | 99.96, V 99.92 | 98.98, A 100 | 100; "
          "fade Sharpe -1.46 / -1.79 / -1.57, -4.64 / -5.48 / -4.97 bp; always long -0.36 / +3.53 / +1.14 bp")
    rl, rs = tr["ret_long"].values, tr["ret_short"].values
    d = tr["dir"].values; day = tr["day"].values
    assert np.array_equal(np.where(d == 1, rl, rs), tr["ret"].values)
    rng = np.random.default_rng(987654321)
    lev = C.lev

    def stat(R, per):
        """R: (draws, trades) -> Sharpe of the sized daily returns and mean bp per trade, per draw (explicit per-day sums)."""
        i = C.idx[per]
        a, b = V.PERIODS[per]
        sel = (tr["date"].values >= np.datetime64(a)) & (tr["date"].values < np.datetime64(b))
        dd = day[sel]
        col = np.searchsorted(i, dd)
        assert (i[col] == dd).all()
        out_s = np.empty(len(R)); out_b = np.empty(len(R))
        for k in range(len(R)):
            x = np.bincount(col, weights=R[k, sel] * lev[dd], minlength=len(i))
            out_s[k] = x.mean() / x.std(ddof=1) * math.sqrt(252)
            out_b[k] = R[k, sel].mean() * 1e4
        return out_s, out_b

    coin = np.where(rng.random((n_draw, len(tr))) < 0.5, rl, rs)
    for per in PER:
        a, b = V.PERIODS[per]
        sel = (tr["date"].values >= np.datetime64(a)) & (tr["date"].values < np.datetime64(b))
        real_s, real_b = stat(tr["ret"].values[None, :], per)
        fade_s, fade_b = stat(np.where(d == 1, rs, rl)[None, :], per)
        long_s, long_b = stat(rl[None, :], per)
        cs, cb = stat(coin, per)
        # shuffled sides: the same number of longs and shorts as the strategy inside DESIGN and inside VALID
        perm = np.empty((n_draw, len(tr)), bool)
        for sub in ("DESIGN", "VALID"):
            a2, b2 = V.PERIODS[sub]
            ss = np.flatnonzero((tr["date"].values >= np.datetime64(a2)) & (tr["date"].values < np.datetime64(b2)))
            base = d[ss] == 1
            for k in range(n_draw):
                perm[k, ss] = base[rng.permutation(len(ss))]
        ps, pb = stat(np.where(perm, rl, rs), per)
        cost = -(rl[sel] + rs[sel]).mean() / 2 * 1e4
        print(f"\n=== {per}: {int(sel.sum())} trades; real Sharpe {real_s[0]:.2f}, {real_b[0]:+.2f} bp | fade Sharpe {fade_s[0]:.2f}, {fade_b[0]:+.2f} bp | always long {long_b[0]:+.2f} bp | "
              f"half of (long + short) = round-trip spread cost {cost:.2f} bp")
        print(show("coin flip, Sharpe", real_s[0], cs)); print(show("coin flip, bp per trade", real_b[0], cb))
        print(show("shuffled sides, Sharpe", real_s[0], ps)); print(show("shuffled sides, bp per trade", real_b[0], pb))
        # the coin-flip placebo is a sign-randomisation test of the mean trade return: compare with the plain t statistic
        r = tr["ret"].values[sel] * 1e4
        print(f"  for reference: t statistic of the mean trade return {r.mean() / r.std(ddof=1) * math.sqrt(len(r)):.2f}; "
              f"z of the real bp per trade inside the coin-flip null {(real_b[0] - cb.mean()) / cb.std(ddof=1):.2f}")


# ---------------------------------------------------------------------------------------------------------------------
def part_b(n_draw=500):
    C = Ctx()
    p, raw = C.p, C.raw
    sg = C.sig                                                # sigma at the 12 decision bars (the only ones a decision reads)
    lvl = np.nanmean(np.where(np.isfinite(sg), sg, np.nan), axis=1)
    usable = p.valid & C.mask & np.isfinite(lvl)
    years = sorted(set(raw.year[usable]))
    pools = [np.flatnonzero(usable & (raw.year == y)) for y in years]
    allpool = np.flatnonzero(usable)
    real = C.stats(C.s, C.n)
    print("(b) band profile of another day - own simulator, own draws")
    print("    real:", {k: (round(v[0], 2), round(v[1], 2), v[2]) for k, v in real.items()})
    print("auditor percentiles (Sharpe | bp): same year 24.6|55.4, 86.0|61.0, 53.6|62.2 (mean Sharpe 1.20/1.31/1.24) ; other shape own level 23.8|37.8, 96.4|87.0, 66.4|75.6 ; "
          "other level own shape 32.2|63.2, 79.4|62.2, 54.2|68.2 ; any year 36.6|42.4, 83.8|83.6, 57.4|67.4")
    rng = np.random.default_rng(13579)

    def donors(pl):
        don = np.arange(len(lvl))
        for pool in pl:
            m = len(pool)
            sh = rng.integers(1, m, size=m)                    # a different day of the pool, uniformly
            don[pool] = pool[(np.arange(m) + sh) % m]
        return don

    def run_sig(sgp):
        ub, lb = p.bands(sgp, 1.0)
        tr = V.run(p, ub, lb, C.mask)
        return V.day_sums(tr, C.nd)

    variants = {"profile of another day, same year": (pools, lambda don: sg[don]),
                "other day's shape, own level": (pools, lambda don: sg[don] * (lvl / lvl[don])[:, None]),
                "other day's level, own shape": (pools, lambda don: sg * (lvl[don] / lvl)[:, None]),
                "profile of a day of any year": ([allpool], lambda don: sg[don])}
    t0 = time.time()
    for name, (pl, f) in variants.items():
        res = {per: ([], []) for per in PER}
        ratio = []; changed = []
        for k in range(n_draw):
            don = donors(pl)
            assert (don[allpool] != allpool).all()
            s, n = run_sig(f(don))
            st = C.stats(s, n)
            for per in PER:
                res[per][0].append(st[per][0]); res[per][1].append(st[per][1])
            if k < 20:
                ratio.append(np.abs(np.log(lvl[don[allpool]] / lvl[allpool])))
                i = C.idx["ALL"]; traded = (C.n[i] > 0) | (n[i] > 0)
                changed.append(np.mean(np.abs(s[i] - C.s[i])[traded] > 1e-12))
        print(f"\n--- {name}: {n_draw} draws ({time.time() - t0:.0f} s); median level factor donor / own {math.exp(np.median(np.concatenate(ratio))):.2f}; "
              f"P&L changed on {np.mean(changed) * 100:.0f} % of the traded days")
        for per in PER:
            print(show(f"{per} Sharpe", real[per][0], res[per][0])); print(show(f"{per} bp per trade", real[per][1], res[per][1]))
    print("\n--- fixed profiles (Sharpe D / V / A | bp per trade | trades)   auditor: flat 1.00/1.57/1.19 | zero 0.27/1.37/0.68 | 0.5x 1.13/1.79/1.36 | 2x 0.84/0.11/0.59 | 3x 0.65/0.27/0.52")
    gen_shape = np.nanmean((sg / lvl[:, None])[allpool], axis=0)
    fixed = {"flat, own level": np.repeat(lvl[:, None], sg.shape[1], axis=1), "average shape, own level": lvl[:, None] * gen_shape[None, :],
             "zero width": np.where(np.isfinite(sg), 0.0, np.nan), "0.5 x sigma": 0.5 * sg, "2 x sigma": 2 * sg, "3 x sigma": 3 * sg, "real": sg}
    for name, sgp in fixed.items():
        st = C.stats(*run_sig(sgp))
        print(f"  {name:<26s} " + " / ".join(f"{st[per][0]:.2f}" for per in PER) + " | " + " / ".join(f"{st[per][1]:+.2f}" for per in PER) + " | " + " / ".join(str(st[per][2]) for per in PER))
    # verifier's extra: profiles that use NO hindsight - the day's own profile as it was k sessions earlier
    print("\n--- verifier's extra: the day's own 14-day profile, but stale by k sessions (no future information at all)")
    vi = p.vi
    for k in (20, 60, 120, 250):
        sgp = np.full(sg.shape, np.nan)
        sgp[vi[k:]] = sg[vi[:-k]]
        st = C.stats(*run_sig(sgp))
        print(f"  stale by {k:3d} sessions: Sharpe " + " / ".join(f"{st[per][0]:.2f}" for per in PER) + " | bp " + " / ".join(f"{st[per][1]:+.2f}" for per in PER) + " | trades " + " / ".join(str(st[per][2]) for per in PER))


# ---------------------------------------------------------------------------------------------------------------------
def part_c(n_draw=2000):
    C = Ctx(lo=510)
    raw, view = C.raw, C.view
    real = C.stats(C.s, C.n)
    realv = C.p.valid
    print("(c) the same rules anchored on a fake open - own simulator")
    print("    real 09:30:", {k: (round(v[0], 2), round(v[1], 2), v[2]) for k, v in real.items()})
    ubn, lbn = C.p.bands(C.sig, 1.0, gap=False)
    st = C.stats(*V.day_sums(V.run(C.p, ubn, lbn, C.mask), C.nd))
    print("    real anchor, bands on the open only: " + " | ".join(f"{per} {st[per][0]:.2f} {st[per][1]:+.2f} bp {st[per][2]}" for per in PER) + "   (auditor 0.89 +2.47 2072 | 1.67 +4.19 1251 | 1.16 +3.12 3323)")
    anchors = list(range(575, 841, 5))
    rows = []; per_day = {"fake": [], "fake_pc": []}
    t0 = time.time()
    for A in anchors:
        pa = V.Prep(view, anchor=A, first=A + 30, step=30, real_valid=realv)
        sg = pa.sigma(14)
        r = {"A": A}
        for key, gap in (("fake", False), ("fake_pc", True)):
            ub, lb = pa.bands(sg, 1.0, gap=gap)
            s, n = V.day_sums(V.run(pa, ub, lb, C.mask), C.nd)
            r[key] = C.stats(s, n); per_day[key].append(s)
        pc = V.Prep(view, anchor=570, first=A + 30, step=30)             # control: real anchor, same decision window
        sgc = pc.sigma(14)
        ubc, lbc = pc.bands(sgc, 1.0)
        r["control"] = C.stats(*V.day_sums(V.run(pc, ubc, lbc, C.mask), C.nd))
        rows.append(r)
    print(f"    {len(anchors)} anchors in {time.time() - t0:.0f} s")
    print("auditor: fake mean Sharpe 0.41/0.69/0.52 (max 1.03/1.45/0.93), bp +1.05/+1.24/+1.12; fake_pc 0.40/0.70/0.51 (max 1.14/1.37/1.11), pct 98.1/100/100; "
          "control wins 87/83/94 % (+0.34/+0.32/+0.32 Sharpe, +1.97/+2.89/+2.33 bp)")
    for per in PER:
        print(f"\n=== {per}")
        for key in ("fake", "fake_pc"):
            sh = np.array([r[key][per][0] for r in rows]); bp = np.array([r[key][per][1] for r in rows])
            csh = np.array([r["control"][per][0] for r in rows]); cbp = np.array([r["control"][per][1] for r in rows])
            print(show(f"[{key}] Sharpe, {len(rows)} anchors", real[per][0], sh)); print(show(f"[{key}] bp per trade", real[per][1], bp))
            best = rows[int(np.argmax(sh))]["A"]
            print(f"      same decision window: real anchor better on Sharpe for {np.mean(csh > sh) * 100:.0f} % of the anchors (mean {np.mean(csh - sh):+.2f}), on bp for {np.mean(cbp > bp) * 100:.0f} % "
                  f"(mean {np.mean(cbp - bp):+.2f} bp); best fake anchor {best // 60:02d}:{best % 60:02d}; anchors with a positive Sharpe {int((sh > 0).sum())}/{len(sh)}")
        print("  every 30 minutes (fake | fake_pc | control): " + "; ".join(
            f"{r['A'] // 60:02d}:{r['A'] % 60:02d} {r['fake'][per][0]:.2f}|{r['fake_pc'][per][0]:.2f}|{r['control'][per][0]:.2f}" for r in rows if r["A"] % 30 == 0))
    print("\n--- anchors before the cash open (auditor: 08:30 ALL 0.74 +2.67 bp ; 09:00 ALL 0.71 +2.22 bp)")
    for A in (510, 540):
        pa = V.Prep(view, anchor=A, first=A + 30, step=30, real_valid=realv)
        ub, lb = pa.bands(pa.sigma(14), 1.0, gap=True)
        st = C.stats(*V.day_sums(V.run(pa, ub, lb, C.mask), C.nd))
        print(f"  anchor {A // 60:02d}:{A % 60:02d}: " + " | ".join(f"{per} {st[per][0]:.2f} {st[per][1]:+.2f} bp {st[per][2]}" for per in PER))
    rng = np.random.default_rng(24680)
    print(f"\n--- a random fake open for every day, {n_draw} draws (auditor fake 98.95 / 98.70 / 100.00)")
    for key in ("fake", "fake_pc"):
        M = np.vstack(per_day[key])
        null = {per: [] for per in PER}
        for _ in range(n_draw):
            s = M[rng.integers(0, len(anchors), size=C.nd), np.arange(C.nd)]
            for per, i in C.idx.items():
                null[per].append(V.sharpe(s[i] * C.lev[i]))
        for per in PER:
            print(show(f"{per} [{key}] Sharpe", real[per][0], null[per]))


# ---------------------------------------------------------------------------------------------------------------------
class Synth:
    """Own generator of sign-randomised session bars: every minute keeps the size of its gap, body and wicks but is
    mirrored with probability 1/2; the first bar of a day keeps the sign of its overnight gap."""

    def __init__(self, C):
        v = C.view
        self.v = v
        self.lo, self.lc = np.log(v.o), np.log(v.c)
        self.up = np.log(v.h) - self.lo; self.dn = np.log(v.l) - self.lo
        self.body = self.lc - self.lo
        self.gap = np.r_[0.0, self.lo[1:] - self.lc[:-1]]
        self.first = np.r_[True, v.dayid[1:] != v.dayid[:-1]]
        self.rel_so = v.so / v.o; self.rel_sc = v.sc / v.c

    def draw(self, rng, zero_spread=False):
        flip = rng.random(len(self.lo)) < 0.5
        s = np.where(flip, -1.0, 1.0)
        step = np.where(self.first, self.gap, s * self.gap) + s * self.body
        lc = self.lo[0] - self.gap[0] + np.cumsum(step)
        lo = lc - s * self.body
        o = np.exp(lo); c = np.exp(lc)
        h = np.exp(lo + np.where(flip, -self.dn, self.up)); low = np.exp(lo + np.where(flip, -self.up, self.dn))
        k = 0.0 if zero_spread else 1.0
        return self.v.with_arrays(o=o, h=h, l=low, c=c, so=self.rel_so * o * k, sc=self.rel_sc * c * k)


def null_run(C, G, rng, peek=False, zero_spread=False):
    p2 = C.p.rebind(G.draw(rng, zero_spread))
    sg = p2.sigma(14)
    ub, lb = p2.bands(sg, 1.0)
    tr = V.run(p2, ub, lb, C.mask, peek=peek)
    s, n = V.day_sums(tr, C.nd)
    return C.stats(s, n, p2.exposure(0.02, 4.0, 14)), p2


def part_d(n_draw=500):
    C = Ctx()
    G = Synth(C)
    real = C.stats(C.s, C.n)
    print("(d) whole pipeline on sign-randomised minute bars - own generator, own simulator")
    # identity: no flip gives back the real strategy
    class NoFlip:
        @staticmethod
        def random(k):
            return np.ones(k)
    st, _ = null_run(C, G, NoFlip)
    print("    identity (no flip): " + " | ".join(f"{per} {st[per][0]:.4f} {st[per][1]:+.4f} bp {st[per][2]}" for per in PER))
    print("    real:               " + " | ".join(f"{per} {real[per][0]:.4f} {real[per][1]:+.4f} bp {real[per][2]}" for per in PER))
    rng = np.random.default_rng(112358)
    res = {per: ([], [], []) for per in PER}
    t0 = time.time()
    moves = []
    for k in range(n_draw):
        st, p2 = null_run(C, G, rng)
        for per in PER:
            for j in range(3):
                res[per][j].append(st[per][j])
        if k < 30:
            i = C.idx["ALL"]; cl = p2.cash_close()
            moves.append(np.nanmean(np.abs(cl[i] / p2.O[i] - 1)))
    i = C.idx["ALL"]
    print(f"    {n_draw} histories in {time.time() - t0:.0f} s; mean |open-to-close|: real {np.nanmean(np.abs(C.p.cash_close()[i] / C.p.O[i] - 1)) * 100:.3f} %, synthetic {np.mean(moves) * 100:.3f} % (auditor 0.732 / 0.695)")
    print("auditor: null bp per trade -0.470 (se 0.049) / -0.455 (0.096) / -0.472 (0.047); null Sharpe mean -0.19 / -0.14 / -0.17, sd 0.39 / 0.50 / 0.31, max 0.96 / 1.04 / 0.81; "
          "percentile of the real: Sharpe 100/100/100, bp 100/98.8/100")
    for per in PER:
        bp = np.array(res[per][1])
        print(show(f"{per} Sharpe", real[per][0], res[per][0])); print(show(f"{per} bp per trade ({np.mean(res[per][2]):.0f} trades)", real[per][1], bp))
        print(f"      null mean {bp.mean():+.3f} bp per trade, standard error {bp.std(ddof=1) / math.sqrt(len(bp)):.3f}")
    # exact expectation of the null: without any spread the mean must be 0
    rng = np.random.default_rng(271828)
    z = {per: [] for per in PER}
    for k in range(150):
        st, _ = null_run(C, G, rng, zero_spread=True)
        for per in PER:
            z[per].append(st[per][1])
    print("    zero-spread null (150 histories), mean bp per trade: " + " | ".join(f"{per} {np.mean(z[per]):+.3f} (se {np.std(z[per], ddof=1) / math.sqrt(150):.3f})" for per in PER))
    # POWER: a planted look-ahead (the decision reads the close of the mark's own bar, the fill is still that bar's open)
    rng = np.random.default_rng(314159)
    pk = {per: ([], []) for per in PER}
    for k in range(100):
        st, _ = null_run(C, G, rng, peek=True)
        for per in PER:
            pk[per][0].append(st[per][0]); pk[per][1].append(st[per][1])
    print("    PLANTED one-bar look-ahead on the same null (100 histories): " + " | ".join(
        f"{per} bp per trade {np.mean(pk[per][1]):+.2f} (se {np.std(pk[per][1], ddof=1) / 10:.2f}), Sharpe {np.mean(pk[per][0]):+.2f}, positive in {np.mean(np.array(pk[per][1]) > 0) * 100:.0f} % of the histories"
        for per in PER))
    tr_pk = V.run(C.p, C.ub, C.lb, C.mask, peek=True)
    stp = C.stats(*V.day_sums(tr_pk, C.nd))
    print("    the same planted look-ahead on the REAL data: " + " | ".join(f"{per} Sharpe {stp[per][0]:.2f} {stp[per][1]:+.2f} bp {stp[per][2]} trades" for per in PER))


# ---------------------------------------------------------------------------------------------------------------------
def part_e(n_draw=60):
    """Power of the AUDITOR's own test: his SignNull histories pushed through the engine's compiled _sim_dyn, once as it is
    and once with a planted look-ahead (the fill price of bar i replaced by the open of bar i-1, i.e. the order is filled
    one minute BEFORE the close that triggered it)."""
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import dynstat_common as DC
    import dynstat_02_placebos as P2
    Dn = DC.Dn
    B = DC.Base()
    pos = P2.positions(B)
    N = P2.SignNull(B)
    rng = np.random.default_rng(55)
    P = Dn.make_dparams(open_min=570, **DC.PAPER)
    mask = B.masks["ALL"]
    flatcap = np.where(mask, B.dn.flatcap, -1)
    out = {"clean": {p: [] for p in pos}, "planted": {p: [] for p in pos}}
    for k in range(n_draw):
        S2 = N.session(rng)
        v = S2.v
        ub, lb = S2.noise_bands(14, 1.0)
        lev = np.nan_to_num(np.minimum(4.0, 0.02 / S2.daily_vol(14)), nan=0.0)
        for name in ("clean", "planted"):
            o = v["o"] if name == "clean" else np.r_[v["o"][0], v["o"][:-1]]
            so = v["so"] if name == "clean" else np.r_[v["so"][0], v["so"][:-1]]
            res = Dn._sim_dyn(v["i0"], v["i1"], v["mod"], np.ascontiguousarray(o), v["h"], v["l"], v["c"], np.ascontiguousarray(so), v["sh"], v["sl"], v["sc"],
                              N.F.volv, np.ascontiguousarray(ub), np.ascontiguousarray(lb), flatcap, N.F.sd, P)
            t_day, t_dir, t_fin, t_fout = res[0], res[1], res[4], res[5]
            ret = t_dir * (t_fout - t_fin) / t_fin
            s = np.bincount(t_day, weights=ret, minlength=N.F.nd); n = np.bincount(t_day, minlength=N.F.nd).astype(float)
            st = P2.day_stats(s, n, lev, pos)
            for p in pos:
                out[name][p].append(st[p][1])
    print(f"(e) auditor's SignNull generator + engine _sim_dyn, {n_draw} histories, mean bp per trade (standard error):")
    for name in ("clean", "planted"):
        print(f"    {name:<8s} " + " | ".join(f"{p} {np.mean(out[name][p]):+.3f} ({np.std(out[name][p], ddof=1) / math.sqrt(n_draw):.3f})" for p in ("DESIGN", "VALID", "ALL")))
    print("    planted = every fill taken at the open of the PREVIOUS minute (one bar before the close that triggered the order)")


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "a"
    {"a": part_a, "b": part_b, "c": part_c, "d": part_d, "e": part_e}[part]()
