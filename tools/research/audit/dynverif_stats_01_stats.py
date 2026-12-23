"""Verifier step 1 - independent re-derivation of the auditor's findings 1, 3, 4, 5, 6 and 7 (US100, "now" costs 0.5 bp).

Everything comes from dynverif_stats_ind.py (own simulator, own bootstrap, own formulas); nothing from oprlib / oprdyn /
dynstat_*.  Each section prints the verifier's numbers next to the ones quoted in the auditor's report.

    python3 tools/research/audit/dynverif_stats_01_stats.py [1|3|4|5|6|7 ...]      (no argument = every section)
"""
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats as sps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dynverif_stats_ind as V  # noqa: E402

PER = ("DESIGN", "VALID", "ALL")


class Base:
    def __init__(self, cost="now", target_bps=0.50):
        self.raw = V.Raw("US100", cost, target_bps)
        self.view = V.View(self.raw, V.OPEN)
        self.p = V.Prep(self.view, anchor=570, first=600, step=30)
        self.sig = self.p.sigma(14)
        self.ub, self.lb = self.p.bands(self.sig, 1.0)
        self.nd = len(self.raw.days)
        self.idx = {k: np.flatnonzero(self.p.valid & self.raw.period(k)) for k in PER}
        self.tr = V.run(self.p, self.ub, self.lb, self.raw.period("ALL"))
        self.s, self.n = V.day_sums(self.tr, self.nd)
        self.lev = self.p.exposure(0.02, 4.0, 14)

    def dr(self, per, lev=None, s=None):
        i = self.idx[per]
        lev = self.lev if lev is None else lev
        s = self.s if s is None else s
        return pd.Series(s[i] * lev[i], index=self.raw.dates[i])


def years_of(index):
    return (index[-1] - index[0]).days / 365.25


def q(v, a):
    return float(np.quantile(v, a))


# ---------------------------------------------------------------------------------------------------------------------
def sec1(B):
    print("\n################ 1. BOOTSTRAP (own stationary bootstrap, mean block 10, 10 000 resamples, own seed)")
    print("auditor: D 1.11 [0.54..1.66] mean 6.59 [3.06..10.23] CAGR 15.9 [6.6..26.3] P<=0 0.0015 | V 1.53 [0.89..2.17] 8.04 [4.58..11.47] 21.4 [11.3..32.2]"
          " | A 1.25 [0.82..1.66] 7.13 [4.54..9.71] 17.8 [10.7..25.4]")
    boots = {}
    for per in PER:
        dr = B.dr(per); x = dr.values; n = len(x); yrs = years_of(dr.index)
        lx = np.log1p(x)
        sh = np.empty(10000); mu = np.empty(10000); cg = np.empty(10000)
        for a in range(0, 10000, 1000):
            ii = V.sb_indices(n, 10.0, 1000, n, 777 + a + len(per))
            y = x[ii]
            sh[a:a + 1000] = y.mean(axis=1) / y.std(axis=1, ddof=1) * math.sqrt(252)
            mu[a:a + 1000] = y.mean(axis=1) * 1e4
            cg[a:a + 1000] = (np.exp(lx[ii].sum(axis=1) / yrs) - 1) * 100
        boots[per] = sh
        # second method: circular block bootstrap with fixed blocks of 10 sessions
        rng = np.random.default_rng(99)
        nb = int(math.ceil(n / 10))
        st = rng.integers(0, n, size=(4000, nb))
        ii2 = ((st[:, :, None] + np.arange(10)[None, None, :]) % n).reshape(4000, -1)[:, :n]
        y2 = x[ii2]; sh2 = y2.mean(axis=1) / y2.std(axis=1, ddof=1) * math.sqrt(252)
        print(f"  {per:<6s} days {n}  years {yrs:.2f}  sessions/year {n / yrs:.1f} | Sharpe {V.sharpe(x):.2f} [{q(sh, .05):.2f} .. {q(sh, .95):.2f}] se {sh.std(ddof=1):.3f} "
              f"95%: [{q(sh, .025):.2f} .. {q(sh, .975):.2f}] P(<=0) {(sh <= 0).mean():.4f} | mean {x.mean() * 1e4:.2f} bp [{q(mu, .05):.2f} .. {q(mu, .95):.2f}] | "
              f"CAGR {V.cagr(x, yrs) * 100:.2f} % [{q(cg, .05):.2f} .. {q(cg, .95):.2f}] | fixed-block check [{q(sh2, .05):.2f} .. {q(sh2, .95):.2f}]")
        print(f"         skew {sps.skew(x):.2f}  kurtosis {sps.kurtosis(x, fisher=False):.1f}  days without trade {np.mean(x == 0) * 100:.1f} %  "
              f"lag-1 autocorrelation {np.corrcoef(x[1:], x[:-1])[0, 1]:+.3f}")
    d = boots["VALID"] - boots["DESIGN"]
    print(f"  Sharpe VALID - DESIGN: {V.sharpe(B.dr('VALID').values) - V.sharpe(B.dr('DESIGN').values):+.2f} [{q(d, .05):+.2f} .. {q(d, .95):+.2f}]   (auditor +0.43 [-0.40..+1.28])")
    # per-trade ratio estimator
    print("  mean net return per trade, ratio bootstrap of the days (auditor D 3.68 [1.74..5.74] | V 4.57 [1.11..7.72] | A 4.02 [2.21..5.77]):")
    for per in PER:
        i = B.idx[per]; s = B.s[i]; n = B.n[i]
        est = np.empty(10000)
        for a in range(0, 10000, 1000):
            ii = V.sb_indices(len(i), 10.0, 1000, len(i), 4242 + a)
            est[a:a + 1000] = s[ii].sum(axis=1) / n[ii].sum(axis=1) * 1e4
        print(f"    {per:<6s} {s.sum() / n.sum() * 1e4:+.2f} bp [{q(est, .05):+.2f} .. {q(est, .95):+.2f}]  trades {int(n.sum())}")
    # sessions per calendar year and the 2013 hole
    dr = B.dr("ALL")
    per_year = dr.groupby(dr.index.year).size()
    print("  sessions per calendar year in the file:", per_year.to_dict())
    d13 = dr.index[dr.index.year == 2013]
    gaps = pd.Series(d13[1:] - d13[:-1], index=d13[1:])
    big = gaps[gaps > pd.Timedelta(days=5)]
    print("  holes of more than 5 calendar days between two valid sessions of 2013:",
          [(str((e - g_).date()), str(e.date()), int(g_.days)) for e, g_ in big.items()])
    xd = B.dr("DESIGN").values
    print(f"  DESIGN Sharpe with sqrt(252): {V.sharpe(xd):.3f}; with the file's own 240.0 sessions/year: {xd.mean() / xd.std(ddof=1) * math.sqrt(len(xd) / years_of(B.dr('DESIGN').index)):.3f}")
    print(f"  DESIGN CAGR on calendar time {V.cagr(xd, years_of(B.dr('DESIGN').index)) * 100:.2f} %; per 252 traded sessions {V.cagr(xd, len(xd) / 252.0) * 100:.2f} %")
    # acceptance rule quoted by the auditor
    se_all = boots["ALL"].std(ddof=1)
    se_h = se_all * math.sqrt(len(B.idx["ALL"]) / 750.0)
    print(f"  holdout rule: se(2013-2023) {se_all:.3f}; se for 750 sessions {se_h:.3f}; 1.25 - 1.645 x se_h = {1.2509 - 1.645 * se_h:.2f} (auditor 0.45); "
          f"with the uncertainty of BOTH estimates: 1.25 - 1.645 x sqrt(se_h^2 + se^2) = {1.2509 - 1.645 * math.sqrt(se_h ** 2 + se_all ** 2):.2f}; "
          f"size of the auditor's rule when both are uncertain: {sps.norm.cdf((0.45 - 1.2509) / math.sqrt(se_h ** 2 + se_all ** 2)) * 100:.1f} %")


# ---------------------------------------------------------------------------------------------------------------------
def sec3(B):
    print("\n################ 3. CONCENTRATION (own code)")
    print("auditor: best5 30.2/31.8/19.0 | best10 51.3/50.2/32.2 | best 1% 76.7 (17) / 53.6 (11) / 67.5 (27) | days for 100 %: 25/27/49 | "
          "without best 1%: Sharpe 0.31/0.84/0.49, CAGR 3.0/9.2/5.1 | months+ 59.8/68.8/63.1 | quarters+ 71.4/81.2/75.0 | years 5of7/4of4/9of11 | "
          "losing run 5/4/5 | under water 387/245/387 days | worst month -8.1/-5.2/-8.1 | maxDD 18.1/11.0/18.1")
    for per in PER:
        dr = B.dr(per); x = dr.values; n = len(x); yrs = years_of(dr.index)
        o = np.sort(x)[::-1]; tot = x.sum(); k1 = int(math.ceil(0.01 * n))
        cum = np.cumsum(o)
        need = int(np.flatnonzero(cum >= tot)[0] + 1)
        y = x.copy(); y[np.argsort(-x)[:k1]] = 0.0
        yw = x.copy(); yw[np.argsort(x)[:k1]] = 0.0
        mon = dr.groupby([dr.index.year, dr.index.month]).apply(lambda r: np.prod(1 + r.values) - 1)
        qu = dr.groupby([dr.index.year, dr.index.quarter]).apply(lambda r: np.prod(1 + r.values) - 1)
        yr = dr.groupby(dr.index.year).apply(lambda r: np.prod(1 + r.values) - 1)
        run = best = 0
        for v in (mon.values < 0):
            run = run + 1 if v else 0; best = max(best, run)
        eq = np.cumprod(1 + x); peak = np.maximum.accumulate(eq)
        # longest stretch below the previous high: from the date of the high to the last day still below it
        last_high = dr.index[0] - pd.Timedelta(days=1); hi = 1.0; longest = (0, None, None)
        for t_, e in zip(dr.index, eq):
            if e >= hi:
                hi = e; last_high = t_
            elif (t_ - last_high).days > longest[0]:
                longest = ((t_ - last_high).days, last_high, t_)
        m = mon.values
        roll = np.array([np.prod(1 + m[i:i + 12]) - 1 for i in range(len(m) - 11)])
        print(f"  {per:<6s} best5 {cum[4] / tot * 100:.1f} % | best10 {cum[9] / tot * 100:.1f} % | best 1 % ({k1} days) {cum[k1 - 1] / tot * 100:.1f} % | days for 100 %: {need} ({need / n * 100:.1f} %) | "
              f"without best 1 %: Sharpe {V.sharpe(y):.2f} CAGR {V.cagr(y, yrs) * 100:.1f} % | without worst 1 %: Sharpe {V.sharpe(yw):.2f}")
        print(f"         months {len(mon)}: {np.mean(mon.values > 0) * 100:.1f} % positive | quarters {np.mean(qu.values > 0) * 100:.1f} % | years {int((yr.values > 0).sum())} of {len(yr)} | "
              f"longest losing run {best} months | under water {longest[0]} days ({longest[1].date()} -> {longest[2].date()}) | worst month {mon.min() * 100:.1f} % {mon.idxmin()} | "
              f"maxDD {V.maxdd(x) * 100:.1f} % | rolling 12 months negative {np.mean(roll < 0) * 100:.1f} %, worst {roll.min() * 100:.1f} %")
    dr = B.dr("ALL")
    print("  per year, return % (Sharpe):  " + " | ".join(f"{y_} {(np.prod(1 + r.values) - 1) * 100:+.1f} ({V.sharpe(r.values):.2f})" for y_, r in dr.groupby(dr.index.year)))
    print("  auditor:                      2013 -3.3 (-0.27) | 2014 +24.4 (1.53) | 2015 +18.5 (1.31) | 2016 -0.4 (0.05) | 2017 +20.7 (1.21) | 2018 +59.0 (2.85) | 2019 +2.9 (0.31) | "
          "2020 +14.1 (0.98) | 2021 +19.7 (1.34) | 2022 +19.4 (1.51) | 2023 +32.7 (2.50)")
    d = B.dr("DESIGN"); k = d[d.index.year != 2018]
    print(f"  DESIGN without 2018: Sharpe {V.sharpe(k.values):.2f} (auditor 0.76)")
    tr = B.tr
    r = tr["ret"].values * 1e4
    held = tr["kout"].values < 0
    is_end = B.p.flat_is_data_end[tr["day"].values] & held
    tot = tr["ret"].sum()
    o = np.sort(tr["ret"].values)[::-1]; k1 = int(math.ceil(0.01 * len(o)))
    print(f"  trades {len(tr)}: win rate {np.mean(r > 0) * 100:.1f} % (auditor 39.6) | held to the flat time {int((held & ~is_end).sum())} at {r[held & ~is_end].mean():+.1f} bp (auditor 781 at +47.2) | "
          f"data ended {int(is_end.sum())} | trailing exits {int((~held).sum())} at {r[~held].mean():+.1f} bp (auditor 1540 at -18.0) | best 1 % of trades ({k1}) = {o[:k1].sum() / tot * 100:.0f} % (auditor 65) | "
          f"10:00 entries {tr.loc[tr.entry_min == 600, 'ret'].sum() / tot * 100:.0f} % of the profit (auditor 40)")
    # benchmark: what would a NORMAL return series with the same daily Sharpe and length show?
    rng = np.random.default_rng(5)
    x = B.dr("ALL").values; n = len(x); k1 = int(math.ceil(0.01 * n))
    sims = rng.normal(x.mean(), x.std(ddof=1), size=(2000, n))
    so = -np.sort(-sims, axis=1)
    tot_s = sims.sum(axis=1)
    share1 = so[:, :k1].sum(axis=1) / tot_s
    need = (np.cumsum(so, axis=1) >= tot_s[:, None]).argmax(axis=1) + 1
    wo = so[:, k1:]                                           # removing a day or zeroing it: use zeroing like the auditor
    z = np.concatenate([np.zeros((2000, k1)), wo], axis=1)
    sh_wo = z.mean(axis=1) / z.std(axis=1, ddof=1) * math.sqrt(252)
    print(f"  benchmark, Gaussian daily returns with the same mean and sd ({n} days, 2000 simulations): best 1 % of days = {np.median(share1) * 100:.0f} % of the profit (real 67.5 %), "
          f"days that make 100 %: median {np.median(need):.0f} = {np.median(need) / n * 100:.1f} % (real 49 = 1.8 %), Sharpe without the best 1 %: median {np.median(sh_wo):.2f} (real 0.49)")


# ---------------------------------------------------------------------------------------------------------------------
def sec4(B):
    print("\n################ 4. DEFLATED SHARPE (own formulas, own grid)")
    raw, view = B.raw, B.view
    lev = B.lev
    rows = []
    preps = {30: B.p, 15: V.Prep(view, 570, 600, 15), 60: V.Prep(view, 570, 600, 60)}
    series = {}
    for step, p in preps.items():
        for lb_ in (7, 14, 30, 60):
            sg = p.sigma(lb_)
            for vm in (0.5, 0.75, 1.0, 1.25, 1.5):
                ub, lb = p.bands(sg, vm)
                for ex in (3, 1, 2, 0):
                    tr = V.run(p, ub, lb, raw.period("ALL"), exit_rule=ex)
                    s, n = V.day_sums(tr, B.nd)
                    r = dict(lookback=lb_, vm=vm, step=step, exit=ex)
                    for per in PER:
                        i = B.idx[per]
                        r[per] = V.sharpe(s[i] * lev[i])
                    rows.append(r)
                    series[(lb_, vm, step, ex)] = s[B.idx["DESIGN"]] * lev[B.idx["DESIGN"]]
    gdf = pd.DataFrame(rows)
    g60 = gdf[gdf.exit == 3]
    paper = g60[(g60.lookback == 14) & (g60.vm == 1.0) & (g60.step == 30)].iloc[0]
    out = {}
    for name, gg in (("G60", g60), ("G240", gdf)):
        v = gg["DESIGN"].values
        rank = int((v > paper["DESIGN"]).sum()) + 1
        best = gg.loc[gg["DESIGN"].idxmax()]
        keys = [(r_.lookback, r_.vm, r_.step, r_.exit) for r_ in gg.itertuples()]
        cc = np.corrcoef(np.vstack([series[k_] for k_ in keys]))
        avgc = (cc.sum() - len(keys)) / (len(keys) * (len(keys) - 1))
        out[name] = v.var(ddof=1)
        print(f"  {name}: {len(v)} configurations, DESIGN Sharpe {v.min():.2f} .. {v.max():.2f}, mean {v.mean():.2f}, sd {v.std(ddof=1):.3f}, positive {np.mean(v > 0) * 100:.0f} %, >1: {np.mean(v > 1) * 100:.0f} %; "
              f"paper {paper['DESIGN']:.2f} rank {rank}/{len(v)}; best: lookback {int(best.lookback)} vm {best.vm} step {int(best.step)} exit {int(best.exit)} -> DESIGN {best.DESIGN:.2f} VALID {best.VALID:.2f}; "
              f"Spearman DESIGN/VALID {sps.spearmanr(gg['DESIGN'], gg['VALID'])[0]:+.2f}; average pairwise correlation {avgc:.2f}")
    print("  auditor: G60 0.81..1.54, mean 1.14, sd 0.151, 100 % positive, 83 % > 1, rank 38/60, best (30, 1.0, 15) 1.54 -> 1.24, Spearman -0.37, corr 0.82 | G240 sd 0.283")
    print("  period   days   SR     skew   kurt  | PSR(0)   | N=250 G60: SR* / DSR | N=250 G240: SR* / DSR | N=250 unrelated: SR* / DSR")
    for per in PER:
        x = B.dr(per).values; n = len(x)
        sr = x.mean() / x.std(ddof=1); sk = float(sps.skew(x)); ku = float(sps.kurtosis(x, fisher=False))
        line = f"  {per:<6s} {n:5d}  {sr * math.sqrt(252):5.2f}  {sk:5.2f}  {ku:5.1f}  | {V.psr(sr, n, sk, ku):.5f} |"
        for name in ("G60", "G240"):
            s0 = V.expected_max_sr(250, out[name] / 252.0)
            line += f" {s0 * math.sqrt(252):.2f} / {V.psr(sr, n, sk, ku, s0):.4f}       |"
        s0 = V.expected_max_sr(250, 1.0 / (n - 1))
        line += f" {s0 * math.sqrt(252):.2f} / {V.psr(sr, n, sk, ku, s0):.4f}"
        print(line)
    print("  auditor: D 0.9989 | 0.43 / 0.970 | 0.80 / 0.799 | 1.10 / 0.506 ;  V 0.9995 | 0.991 | 0.942 | 1.42 / 0.594 ;  A 0.99999 | 0.998 | 0.943 | 0.87 / 0.910")
    # Monte-Carlo check of the expected-maximum formula
    rng = np.random.default_rng(1)
    mc = rng.normal(0, 1, (20000, 250)).max(axis=1).mean()
    print(f"  expected maximum of 250 standard normals: formula {V.expected_max_sr(250, 1.0):.4f}, Monte Carlo {mc:.4f}")
    # the same deflation with the dispersion measured on the period itself (the auditor uses the DESIGN dispersion for VALID and ALL)
    for per in ("VALID", "ALL"):
        x = B.dr(per).values; n = len(x)
        sr = x.mean() / x.std(ddof=1); sk = float(sps.skew(x)); ku = float(sps.kurtosis(x, fisher=False))
        for name, gg in (("G60", g60), ("G240", gdf)):
            var = gg[per].values.var(ddof=1)
            s0 = V.expected_max_sr(250, var / 252.0)
            print(f"  {per} deflated with the {name} dispersion measured on {per} itself (sd {math.sqrt(var):.3f}): SR* {s0 * math.sqrt(252):.2f}, DSR {V.psr(sr, n, sk, ku, s0):.4f}")


# ---------------------------------------------------------------------------------------------------------------------
def sec5(B):
    print("\n################ 5. RISK PROFILES (own stationary bootstrap, 10 000 paths of 756 sessions, mean block 10)")
    profiles = [("spec 2% / 4", 0.02, 4.0), ("1% / 4", 0.01, 4.0), ("2% / 6", 0.02, 6.0), ("3% / 8", 0.03, 8.0), ("4% / 10", 0.04, 10.0)]
    i = B.idx["ALL"]
    xs = {}; xh = {}
    for name, tgt, cap in profiles:
        lv = B.p.exposure(tgt, cap, 14)
        xs[name] = B.s[i] * lv[i]
        xh[name] = (B.s[i] - 2e-4 * B.n[i]) * lv[i]
        x = xs[name]
        dr = pd.Series(x, index=B.raw.dates[i])
        yr = dr.groupby(dr.index.year).apply(lambda r: np.prod(1 + r.values) - 1)
        print(f"  history {name:<12s} mean exposure {lv[i].mean():.2f}  Sharpe {V.sharpe(x):.2f}  maxDD {V.maxdd(x) * 100:.1f} %  worst day {x.min() * 100:+.2f} %  losing years {int((yr < 0).sum())}/{len(yr)}")
    print("  auditor history: maxDD 18.1 / 11.5 / 21.7 / 29.5 / 36.7 %, worst day -4.47 / -3.50 / -6.65 / -8.93 / -11.17 %, losing years 2/11")
    n = len(i)
    res = {k: dict(dd=[], cg=[], yr=[], mo=[]) for k in list(xs) + [k + " haircut" for k in xs]}
    for a in range(0, 10000, 2000):
        ii = V.sb_indices(n, 10.0, 2000, 756, 31337 + a)
        for src, suffix in ((xs, ""), (xh, " haircut")):
            for name, x in src.items():
                lg = np.log1p(x[ii])
                eq = np.exp(np.cumsum(lg, axis=1)); eq = np.concatenate([np.ones((len(ii), 1)), eq], axis=1)
                r = res[name + suffix]
                r["dd"].append(np.max(1 - eq / np.maximum.accumulate(eq, axis=1), axis=1))
                r["cg"].append(np.exp(lg.sum(axis=1) / 3.0) - 1)
                r["yr"].append(np.exp(lg.reshape(len(ii), 3, 252).sum(axis=2)) - 1)
                r["mo"].append(np.exp(lg.reshape(len(ii), 36, 21).sum(axis=2)) - 1)
    print("  profile            maxDD median  maxDD 95%  CAGR median  losing year  losing months | 2 bp haircut: maxDD 95%  CAGR median  losing year  losing months")
    for name, _, _ in profiles:
        a = {k: np.concatenate(v) for k, v in res[name].items()}; h = {k: np.concatenate(v) for k, v in res[name + " haircut"].items()}
        print(f"  {name:<18s} {np.median(a['dd']) * 100:5.1f} %       {q(a['dd'], .95) * 100:5.1f} %    {np.median(a['cg']) * 100:5.1f} %      {np.mean(a['yr'] < 0) * 100:5.1f} %      {np.mean(a['mo'] < 0) * 100:5.1f} %"
              f"       | {q(h['dd'], .95) * 100:5.1f} %   {np.median(h['cg']) * 100:5.1f} %   {np.mean(h['yr'] < 0) * 100:5.1f} %   {np.mean(h['mo'] < 0) * 100:5.1f} %")
    print("  auditor:\n   spec 2% / 4        12.0          20.4       18.5         9.3          35.5          | 29.9   7.5  29.0  44.1\n   1% / 4              6.7          11.8        9.4         9.3          35.2          | 17.6   4.0  28.8  43.8\n"
          "   2% / 6             13.0          22.3       19.0         9.9          35.6          | 32.4   7.6  30.2  44.1\n   3% / 8             18.7          31.2       28.6        10.4          35.9          | 44.2  10.6  31.3  44.5\n"
          "   4% / 10            24.0          39.4       38.1        11.0          36.2          | 54.4  13.2  32.5  44.9")
    # calendar check of the bootstrap: real calendar years and months of the history (not resampled)
    dr = pd.Series(xs["spec 2% / 4"], index=B.raw.dates[i])
    mon = dr.groupby([dr.index.year, dr.index.month]).apply(lambda r: np.prod(1 + r.values) - 1)
    print(f"  history, spec sizing: losing calendar months {np.mean(mon.values < 0) * 100:.1f} % of {len(mon)}; losing calendar years 2/11 = 18.2 % (bootstrap: about 9 %)")


# ---------------------------------------------------------------------------------------------------------------------
def sec6(B):
    print("\n################ 6. COSTS (own code)")
    lev = B.lev
    print("  extra bp |      DESIGN      |      VALID       |       ALL          (bp per trade, Sharpe)")
    for e in (0, 1, 2, 3, 4):
        row = []
        for per in PER:
            i = B.idx[per]
            s = B.s[i] - e * 1e-4 * B.n[i]
            row.append(f"{s.sum() / B.n[i].sum() * 1e4:+6.2f} ({V.sharpe(s * lev[i]):5.2f})")
        print(f"  {e:5d}    | " + " | ".join(row))
    print("  auditor  0: +3.68 (1.11) +4.57 (1.53) +4.02 (1.25) | 1: +2.68 (0.74) +3.57 (1.25) +3.02 (0.91) | 2: +1.68 (0.37) +2.57 (0.96) +2.02 (0.57) | "
          "3: +0.68 (0.00) +1.57 (0.68) +1.02 (0.24) | 4: -0.32 (-0.36) +0.57 (0.40) +0.02 (-0.10)")
    for per in PER:
        i = B.idx[per]
        be = (B.s[i] * lev[i]).sum() / (B.n[i] * lev[i]).sum() * 1e4          # closed form: exposure-weighted mean return per trade
        print(f"  {per}: Sharpe = 0 at an extra cost of {be:.2f} bp per round trip (exposure-weighted mean per trade); unweighted mean per trade {B.s[i].sum() / B.n[i].sum() * 1e4:.2f} bp")
    print("  auditor: +3.01 / +5.42 / +3.70 bp")

    def sh_mult(m):
        tr = V.run(B.p, B.ub, B.lb, B.raw.period("ALL"), spread_mult=m)
        s, n = V.day_sums(tr, B.nd)
        assert (n == B.n).all()
        return {per: (V.sharpe(s[B.idx[per]] * lev[B.idx[per]]), s[B.idx[per]].sum() / n[B.idx[per]].sum() * 1e4) for per in PER}

    for m in (0.0, 1.0, 2.0, 3.0):
        r = sh_mult(m)
        print(f"  spread x{m:.0f} ({0.5 * m:.1f} bp): Sharpe " + " / ".join(f"{r[p][0]:.2f}" for p in PER) + "   bp per trade " + " / ".join(f"{r[p][1]:+.2f}" for p in PER))
    print("  auditor: none 1.28/1.66/1.41 | 0.5 bp 1.11/1.53/1.25 | 1.0 bp 0.93/1.41/1.09 | 1.5 bp 0.76/1.28/0.94")
    for per in PER:
        lo, hi = 1.0, 40.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if sh_mult(mid)[per][0] > 0:
                lo = mid
            else:
                hi = mid
        print(f"  {per}: Sharpe = 0 at a spread multiplier of {lo:.2f} = median session spread {lo * 0.5:.2f} bp   (auditor 7.37 / 13.24 / 8.99)")
    Bh = Base("hist")
    print("  spreads as recorded: Sharpe " + " / ".join(f"{V.sharpe(Bh.dr(p).values):.2f}" for p in PER) + "  bp per trade "
          + " / ".join(f"{Bh.s[Bh.idx[p]].sum() / Bh.n[Bh.idx[p]].sum() * 1e4:+.2f}" for p in PER) + "   (auditor 0.31 / 1.39 / 0.68)")
    raw = B.raw
    print("  recorded median session spread, bp of the price:", {int(k): round(float(v), 2) for k, v in raw.recorded_median_bp.items()})
    print("  recorded median session spread, index points:   ", {int(k): round(float(v), 2) for k, v in raw.recorded_median_pts.items()})
    y = int(raw.recorded_median_pts.index[-1])
    print(f"  {y}: {raw.recorded_median_pts.iloc[-1]:.2f} points, median price {raw.recorded_median_px.iloc[-1]:.0f} -> {raw.recorded_median_bp.iloc[-1]:.2f} bp; 0.5 bp at that point spread needs an index of "
          f"{raw.recorded_median_pts.iloc[-1] / 0.5e-4:.0f}; last close in the file {raw.c[-1]:.0f}")
    # how constant is the recorded spread inside the session, and is it wider at the decision bars?
    ins = (raw.mod >= 570) & (raw.mod < 960)
    for yy in (2015, 2019, 2021, 2023):
        m = ins & (raw.year_bar == yy)
        so = raw.so_rec[m]
        mk = m & np.isin(raw.mod, np.arange(600, 960, 30))
        m10 = m & (raw.mod == 600)
        print(f"  recorded spread at the open of the minute, {yy}: 5 / 50 / 95 / 99 % = {q(so, .05):.2f} / {q(so, .5):.2f} / {q(so, .95):.2f} / {q(so, .99):.2f} points; "
              f"mean over the session {so.mean():.2f}, at the 12 decision bars {raw.so_rec[mk].mean():.2f}, at 10:00 {raw.so_rec[m10].mean():.2f}, first 5 minutes {raw.so_rec[m & (raw.mod < 575)].mean():.2f}")
    tr = B.tr
    sp_in = tr["spr_in"].values / tr["bid_in"].values * 1e4
    print(f"  'now' model, spread at the entry bar: mean {sp_in.mean():.2f} bp, median {np.median(sp_in):.2f}, 95th percentile {q(sp_in, .95):.2f} (auditor 0.47 / 0.49 / 0.77)")


# ---------------------------------------------------------------------------------------------------------------------
def sec7(B):
    print("\n################ 7. SIZING AND SIDES (own code)")
    lev = B.lev; tr = B.tr
    rng = np.random.default_rng(2024)
    for per in PER:
        i = B.idx[per]
        real = V.sharpe(B.s[i] * lev[i]); const = V.sharpe(B.s[i])
        yr = B.raw.year[i]
        null = np.empty(2000)
        for k in range(2000):
            l2 = lev[i].copy()
            for y in np.unique(yr):
                m = yr == y
                l2[m] = rng.permutation(l2[m])
            null[k] = V.sharpe(B.s[i] * l2)
        print(f"  {per:<6s} Sharpe volatility target {real:.2f} | constant exposure {const:.2f} | exposures shuffled inside each year {null.mean():.2f} (sd {null.std(ddof=1):.2f}), "
              f"percentile of the real {V.pct_of(real, null):.1f} | mean exposure {lev[i].mean():.2f}")
    print("  auditor: D 1.11 | 1.16 | 1.07, pct 62.5 ; V 1.53 | 1.11 | 1.15 (sd 0.20), pct 98.2 ; A 1.25 | 1.12 | 1.08, pct 95.3")
    nd = B.nd
    for per in PER:
        i = B.idx[per]
        a, b = V.PERIODS[per]
        t = tr[(tr.date >= a) & (tr.date < b)]
        out = []
        for name, d_ in (("long", 1), ("short", -1)):
            tt = t[t["dir"] == d_]; r = tt["ret"].values * 1e4
            s, _ = V.day_sums(tt, nd)
            out.append(f"{name}: {len(r)} tr {r.mean():+.2f} bp (t {r.mean() / r.std(ddof=1) * math.sqrt(len(r)):.2f}), Sharpe with sizing {V.sharpe(s[i] * lev[i]):.2f}, "
                       f"{tt['ret'].sum() / t['ret'].sum() * 100:.0f} % of the unlevered profit, {(s[i] * lev[i]).sum() / (B.s[i] * lev[i]).sum() * 100:.0f} % of the sized profit")
        print(f"  {per:<6s} " + " | ".join(out))
    print("  auditor: D long 754 +3.58 (t 2.59) Sharpe 0.96, short 673 +3.80 (t 1.77) 0.67 | V long 475 +8.06 (t 3.23) 1.86, short 424 +0.65 (t 0.19) 0.51 | A long 1229 +5.31 (4.14) 1.28, short 1097 +2.58 (1.39) 0.61")
    sh = tr[tr["dir"] == -1]
    in18 = sh[sh.date.dt.year == 2018]; ex18 = sh[sh.date.dt.year != 2018]
    r = ex18["ret"].values * 1e4
    print(f"  shorts of 2018: {len(in18)} trades {in18['ret'].mean() * 1e4:+.2f} bp = {in18['ret'].sum() / sh['ret'].sum() * 100:.0f} % of the unlevered short profit; "
          f"other years: {len(ex18)} trades {r.mean():+.2f} bp (t {r.mean() / r.std(ddof=1) * math.sqrt(len(r)):.2f})   (auditor 94 / +25.03 / 83 % ; 1003 / +0.48 / t 0.26)")
    # the same question WITH the sizing (what the account actually earns from the short side outside 2018)
    i = B.idx["ALL"]; yr = B.raw.year[i]
    s_sh, _ = V.day_sums(sh, nd); s_lg, _ = V.day_sums(tr[tr["dir"] == 1], nd)
    x_sh = s_sh[i] * lev[i]; x_lg = s_lg[i] * lev[i]; x_all = B.s[i] * lev[i]
    m = yr != 2018
    print(f"  sized daily returns 2013-2023 excluding 2018: shorts Sharpe {V.sharpe(x_sh[m]):.2f} (mean {x_sh[m].mean() * 1e4:+.2f} bp/day, t {x_sh[m].mean() / x_sh[m].std(ddof=1) * math.sqrt(m.sum()):.2f}), "
          f"longs Sharpe {V.sharpe(x_lg[m]):.2f}, both {V.sharpe(x_all[m]):.2f}; share of the sized profit made by the shorts outside 2018: {x_sh[m].sum() / x_all[m].sum() * 100:.0f} %")
    print(f"  full 2013-2023: long-only Sharpe {V.sharpe(x_lg):.2f}, short-only {V.sharpe(x_sh):.2f}, both {V.sharpe(x_all):.2f}; correlation of the two sides' daily returns {np.corrcoef(x_lg, x_sh)[0, 1]:+.2f}; "
          f"shorts = {x_sh.sum() / x_all.sum() * 100:.0f} % of the sized profit")
    per_year = pd.DataFrame({"y": yr, "sh": x_sh, "lg": x_lg}).groupby("y").sum() * 100
    print("  sized profit of the short side per year, % of equity (sum of daily returns): " + " | ".join(f"{int(y)} {v:+.1f}" for y, v in per_year["sh"].items()))
    print("  sized profit of the long side per year:                                     " + " | ".join(f"{int(y)} {v:+.1f}" for y, v in per_year["lg"].items()))
    # 2020: unlevered trade mean vs sized return
    t20 = tr[tr.date.dt.year == 2020]
    print(f"  2020: mean unlevered trade {t20['ret'].mean() * 1e4:+.2f} bp (auditor -0.94)")


if __name__ == "__main__":
    want = sys.argv[1:] or ["1", "3", "4", "5", "6", "7"]
    B = Base()
    print(f"own simulator: {len(B.tr)} trades 2013-2023, " + ", ".join(f"{p} {int(B.n[B.idx[p]].sum())} trades {B.s[B.idx[p]].sum() / B.n[B.idx[p]].sum() * 1e4:+.2f} bp Sharpe {V.sharpe(B.dr(p).values):.2f}" for p in PER))
    for k, f in (("1", sec1), ("3", sec3), ("4", sec4), ("5", sec5), ("6", sec6), ("7", sec7)):
        if k in want:
            f(B)
