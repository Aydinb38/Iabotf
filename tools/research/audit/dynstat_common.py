"""Shared helpers of the dynstat_* audit files: statistical robustness of the "OPR dynamique" (tools/research/oprdyn.py).

oprlib / oprdyn are used read-only.  Only data/idx_dv (design + validation, ends 2023-12-29) is ever opened: load()
refuses anything that contains a bar dated 2024 or later.

    python3 tools/research/audit/dynstat_01_bootstrap.py      (and 02 ... 06; each writes dynstat_NN_*.json next to it)
"""
import json
import os
import sys

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(_k, "1")           # the machine is shared: one core per audit process

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
for _p in (RESEARCH, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import oprlib as L  # noqa: E402
import oprdyn as Dn  # noqa: E402

IDX_DV = os.path.join(L.ROOT, "data", "idx_dv")
HOLDOUT_START = pd.Timestamp("2024-01-01")
PERIODS = {"DESIGN": L.DESIGN, "VALID": L.VALID, "ALL": (L.DESIGN[0], L.VALID[1])}
PAPER = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)    # the configuration under audit
TARGET_BPS = 0.50
PPY = 252.0


# ---------------------------------------------------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------------------------------------------------
def load(symbol="US100", model="now", target_bps=TARGET_BPS, mult=1.0):
    """Data of data/idx_dv with the requested spread model ('now' = the author's main cost model)."""
    assert os.path.basename(IDX_DV) == "idx_dv"
    d = L.load(symbol, idx_dir=IDX_DV)
    last = pd.Timestamp(int(d.ts[-1]), unit="s")
    if last >= HOLDOUT_START:
        raise RuntimeError(f"holdout data in {IDX_DV}: last bar {last}")
    return L.with_costs(d, model, target_bps=target_bps, mult=mult)


class Base:
    """Data + dense session + paper bands, and the paper run on any period."""

    def __init__(self, symbol="US100", model="now", target_bps=TARGET_BPS, mult=1.0, lookback=14, vm=1.0):
        self.dn = load(symbol, model, target_bps, mult)
        self.S = Dn.Session(self.dn)
        self.days = pd.DatetimeIndex(self.dn.days.astype("datetime64[ns]"))
        self.masks = {k: self.dn.subset(a, b) for k, (a, b) in PERIODS.items()}
        self.ub, self.lb = self.S.noise_bands(lookback, vm)

    def run(self, ub=None, lb=None, period="ALL", sess=None, **kw):
        p = dict(PAPER)
        p.update(kw)
        return Dn.run_dyn(sess or self.S, self.ub if ub is None else ub, self.lb if lb is None else lb,
                          days_mask=self.masks[period], **p)

    def lev(self, target=0.02, max_lev=4.0, vol_n=14):
        """Exposure of every day of data.days (0 where the volatility is unknown), as oprdyn.daily_returns."""
        return np.nan_to_num(np.minimum(max_lev, target / self.S.daily_vol(vol_n)), nan=0.0)

    def daily(self, tr, period="ALL", target=0.02, max_lev=4.0, col="ret"):
        """Daily returns on the sessions of the REAL cash session (also for trades of a fake session: day_idx is the
        index in data.days, which every Session of the same Data shares)."""
        return Dn.daily_returns(tr, self.S, "vol", days_mask=self.masks[period], target=target, max_lev=max_lev, col=col)

    def day_sums(self, tr, col="ret"):
        """(sum of the trade returns, number of trades) per day of data.days - unlevered."""
        nd = len(self.dn.days)
        s = np.zeros(nd); n = np.zeros(nd)
        if len(tr):
            np.add.at(s, tr["day_idx"].values, tr[col].values)
            np.add.at(n, tr["day_idx"].values, 1.0)
        return s, n


class Fast:
    """Direct call of oprdyn._sim_dyn with the arrays sliced once.  oprdyn.run_dyn re-slices the volume array and builds a
    DataFrame at every call (0.18 s on US100); the placebo loops need hundreds of runs.  The simulation itself is the
    engine's own compiled function, nothing is re-implemented; dynstat_test_tools.py checks that the trades are those of
    run_dyn."""

    def __init__(self, base, sess=None):
        self.S = sess or base.S
        self.data = self.S.data
        d = self.data
        self.volv = np.ascontiguousarray(d.vol[(d.mod >= d.open_min) & (d.mod < d.close_min)])
        self.sd = np.zeros(len(d.days))
        self.nd = len(d.days)

    def run(self, ub, lb, mask, **kw):
        """Returns (day index of every trade, net return of every trade)."""
        p = dict(PAPER)
        p.update(kw)
        p.setdefault("open_min", self.data.open_min)
        P = Dn.make_dparams(**p)
        v = self.S.v
        flatcap = np.where(mask, self.data.flatcap, -1)
        res = Dn._sim_dyn(v["i0"], v["i1"], v["mod"], v["o"], v["h"], v["l"], v["c"], v["so"], v["sh"], v["sl"], v["sc"],
                          self.volv, np.ascontiguousarray(ub), np.ascontiguousarray(lb), flatcap, self.sd, P)
        t_day, t_dir, t_fin, t_fout = res[0], res[1], res[4], res[5]
        return t_day, t_dir * (t_fout - t_fin) / t_fin

    def day_sums(self, ub, lb, mask, **kw):
        """(sum of the trade returns, number of trades) per day of data.days - unlevered."""
        t_day, ret = self.run(ub, lb, mask, **kw)
        return np.bincount(t_day, weights=ret, minlength=self.nd), np.bincount(t_day, minlength=self.nd).astype(float)


def split(x, period):
    """Rows of a date-indexed Series / DataFrame inside a period of PERIODS."""
    a, b = PERIODS[period]
    return x[(x.index >= pd.Timestamp(a)) & (x.index < pd.Timestamp(b))]


def split_tr(tr, period):
    a, b = PERIODS[period]
    return tr[(tr["date"] >= pd.Timestamp(a)) & (tr["date"] < pd.Timestamp(b))]


# ---------------------------------------------------------------------------------------------------------------------
# measures (same conventions as oprdyn.perf: std with ddof=1, sqrt(252), CAGR on calendar years first->last day)
# ---------------------------------------------------------------------------------------------------------------------
def sharpe(x, ppy=PPY):
    x = np.asarray(x, dtype=float)
    sd = x.std(ddof=1) if len(x) > 1 else 0.0
    return float(x.mean() / sd * np.sqrt(ppy)) if sd > 0 else 0.0


def years_of(index):
    return max((index[-1] - index[0]).days / 365.25, 1e-9)


def cagr(x, years):
    return float(np.exp(np.log1p(np.asarray(x, dtype=float)).sum() / years) - 1.0)


def max_dd(x):
    """Maximum drawdown (fraction) of the compounded curve of the returns x; x: 1-D or (paths, time)."""
    x = np.asarray(x, dtype=float)
    eq = np.cumprod(1.0 + x, axis=-1)
    eq = np.concatenate([np.ones(eq.shape[:-1] + (1,)), eq], axis=-1)
    return np.max(1.0 - eq / np.maximum.accumulate(eq, axis=-1), axis=-1)


def summary(dr, tr=None):
    """Compact performance dict of a daily-return Series (and its trade table)."""
    x = dr.values
    out = dict(days=int(len(x)), mean_bp_day=float(x.mean() * 1e4), sd_bp_day=float(x.std(ddof=1) * 1e4), sharpe=sharpe(x),
               cagr_pct=cagr(x, years_of(dr.index)) * 100, maxdd_pct=float(max_dd(x)) * 100,
               t_day=float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))))
    if tr is not None and len(tr):
        r = tr["ret"].values * 1e4
        out.update(trades=int(len(r)), avg_bp=float(r.mean()), win_pct=float((r > 0).mean() * 100),
                   t_trade=float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))))
    return out


def pctile_of(value, null):
    """Percentile (0-100) of `value` inside the sample `null`: share of the null strictly below + half of the ties."""
    null = np.asarray(null, dtype=float)
    return float(((null < value).sum() + 0.5 * (null == value).sum()) / len(null) * 100.0)


def boot_indices(n, mean_block, n_boot, rng, size=None):
    """Stationary bootstrap (Politis & Romano 1994): geometric block lengths of mean `mean_block`, circular.
    Same construction as stat_tools.stationary_bootstrap_indices (kept local so that this audit does not depend on a
    file that another audit may still change); dynstat_01 checks that both give the same matrix."""
    size = int(n if size is None else size)
    p = 1.0 / max(float(mean_block), 1.0)
    new = rng.random((n_boot, size)) < p
    new[:, 0] = True
    starts = rng.integers(0, n, size=(n_boot, size))
    t = np.arange(size)
    t0 = np.maximum.accumulate(np.where(new, t, 0), axis=1)
    s = np.take_along_axis(starts, t0, axis=1)
    return (s + (t - t0)) % n


def rnd(o, k=4):
    """Recursively round floats (JSON / printing)."""
    if isinstance(o, dict):
        return {str(a): rnd(b, k) for a, b in o.items()}
    if isinstance(o, (list, tuple)):
        return [rnd(a, k) for a in o]
    if isinstance(o, (float, np.floating)):
        return None if not np.isfinite(o) else round(float(o), k)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def save(name, obj):
    path = os.path.join(HERE, name)
    with open(path, "w") as f:
        json.dump(rnd(obj, 6), f, indent=1)
    return path
