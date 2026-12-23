"""Statistical helpers for the OPR research (audit, file prefix stat_).  oprlib is used read-only.

  (a) block_bootstrap_ci            stationary (Politis-Romano) bootstrap confidence intervals of the mean R per trade and
                                    of the total R per year, resampling whole trading days in blocks
  (b) probabilistic_sharpe,         Probabilistic / Deflated Sharpe Ratio of Bailey & Lopez de Prado, expected maximum
      deflated_sharpe ...           Sharpe of N trials, minimum track record length
  (c) replay_trades,                'random direction' benchmark: every trade of a table is replayed on the M1 data from
      random_direction_benchmark,   the same entry event with the same stop distance and exit rules but the opposite side;
      random_direction_oprlib       a coin then picks the side -> how much of a result is direction skill
  (d) mc_drawdown                   Monte-Carlo distribution of the maximum drawdown (R and %), daily R resampled in blocks
  (e) period_equity                 compounded equity measured on the *tested period* (oprlib.equity measures from the
                                    first to the last trade and only looks at end-of-day equity)

Every helper is tested in stat_test_tools.py:   python3 -m pytest tools/research/audit/stat_test_tools.py -q
"""
import math

import numpy as np
import pandas as pd
from numba import njit
from scipy import stats as sps

EULER_GAMMA = 0.5772156649015329


# ---------------------------------------------------------------------------------------------------------------------
# daily series
# ---------------------------------------------------------------------------------------------------------------------
def _day(x):
    return np.datetime64(pd.Timestamp(x).date(), "D")


def daily_r(tr, start=None, end=None, r="R"):
    """Daily table of a trade list over the tested period.

    Returns a DataFrame indexed by every business day (Monday-Friday, exchange holidays included: they are simply days
    without trades) of [start, end) with the columns  R = sum of the trade results of the day (0.0 without a trade) and
    n = number of trades.  start / end default to the first trade date / the day after the last one, but the tested
    period should be given whenever it is known: a strategy that stops trading is not a shorter backtest.
    Trades outside the period or dated on a week-end raise a ValueError instead of being dropped silently."""
    dates = pd.DatetimeIndex(pd.to_datetime(tr["date"])).normalize() if len(tr) else pd.DatetimeIndex([])
    if start is None or end is None:
        if len(tr) == 0:
            raise ValueError("an empty trade table needs an explicit period")
    s = pd.Timestamp(start) if start is not None else dates.min()
    e = pd.Timestamp(end) if end is not None else dates.max() + pd.Timedelta(days=1)
    days = pd.bdate_range(s, e - pd.Timedelta(days=1))
    out = pd.DataFrame({"R": 0.0, "n": 0}, index=days)
    if len(tr) == 0:
        return out
    pos = days.get_indexer(dates)
    if (pos < 0).any():
        bad = dates[pos < 0]
        raise ValueError(f"{len(bad)} trade(s) outside the business days of [{s.date()}, {e.date()}): first {bad[0].date()}")
    x = np.asarray(tr[r], dtype=float)
    out["R"] = np.bincount(pos, weights=x, minlength=len(days))
    out["n"] = np.bincount(pos, minlength=len(days))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# (a) stationary bootstrap
# ---------------------------------------------------------------------------------------------------------------------
def stationary_bootstrap_indices(n, mean_block, n_boot, rng, size=None):
    """Index matrix (n_boot, size) of the stationary bootstrap of Politis & Romano (1994).

    Each row is a resample of range(n): blocks start at a uniformly random position, their lengths are geometric with
    mean mean_block and they wrap around the end of the series (circular).  mean_block = 1 is the ordinary iid
    bootstrap.  size defaults to n."""
    n = int(n); size = int(n if size is None else size)
    if n < 1 or size < 1:
        raise ValueError("empty series")
    p = 1.0 / max(float(mean_block), 1.0)
    new = rng.random((n_boot, size)) < p
    new[:, 0] = True
    starts = rng.integers(0, n, size=(n_boot, size))
    t = np.arange(size)
    t0 = np.maximum.accumulate(np.where(new, t, 0), axis=1)          # position where the current block began
    s = np.take_along_axis(starts, t0, axis=1)                        # start index of that block in the series
    return (s + (t - t0)) % n


def bootstrap_mean_ci(x, mean_block=10, n_boot=5000, alpha=0.05, seed=0):
    """Stationary-bootstrap percentile confidence interval of the mean of a (possibly autocorrelated) series.
    Returns dict(mean, lo, hi, se, p_le_0): p_le_0 is the share of bootstrap means <= 0."""
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot)
    chunk = max(1, min(n_boot, 4_000_000 // max(len(x), 1)))
    for a in range(0, n_boot, chunk):
        idx = stationary_bootstrap_indices(len(x), mean_block, min(chunk, n_boot - a), rng)
        means[a:a + len(idx)] = x[idx].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return dict(mean=float(x.mean()), lo=float(lo), hi=float(hi), se=float(means.std(ddof=1)), p_le_0=float((means <= 0).mean()))


def block_bootstrap_ci(tr, start=None, end=None, mean_block=10, n_boot=5000, alpha=0.05, seed=0, r="R"):
    """Stationary-bootstrap confidence intervals of a trade table, resampling *trading days in blocks*.

    The unit that is resampled is the business day of the tested period [start, end) (see daily_r), so that
      * several trades of the same day stay together,
      * days without a trade keep their weight (a filter that trades rarely gets a wide interval for its yearly total),
      * volatility clusters / losing streaks survive inside the blocks (mean length mean_block days).
    Statistics:  avgR      = sum(R) / number of trades of the resample (a ratio: the number of trades is random too)
                 totR_year = sum(R) of the resample / years of the tested period.
    Returns a dict with the point estimates, the (alpha/2, 1-alpha/2) percentile bounds, the bootstrap standard errors
    and p_le_0, the share of resamples with a total <= 0.  Try mean_block = 5, 10 and 20: a conclusion that depends on
    the block length is not a conclusion."""
    d = daily_r(tr, start, end, r)
    x = d["R"].values; k = d["n"].values.astype(float)
    n = len(x)
    years = (d.index[-1] - d.index[0]).days + 1
    if start is not None and end is not None:
        years = (pd.Timestamp(end) - pd.Timestamp(start)).days
    years = max(years / 365.25, 1e-9)
    rng = np.random.default_rng(seed)
    tot = np.empty(n_boot); cnt = np.empty(n_boot)
    chunk = max(1, min(n_boot, 4_000_000 // max(n, 1)))
    for a in range(0, n_boot, chunk):
        idx = stationary_bootstrap_indices(n, mean_block, min(chunk, n_boot - a), rng)
        tot[a:a + len(idx)] = x[idx].sum(axis=1)
        cnt[a:a + len(idx)] = k[idx].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        avg = np.where(cnt > 0, tot / cnt, np.nan)
    q = [alpha / 2, 1 - alpha / 2]
    a_lo, a_hi = np.nanquantile(avg, q) if np.isfinite(avg).any() else (np.nan, np.nan)
    t_lo, t_hi = np.quantile(tot / years, q)
    ntr = int(k.sum())
    return dict(n_trades=ntr, n_days=n, years=round(years, 3), mean_block=mean_block, n_boot=n_boot,
                avgR=float(x.sum() / ntr) if ntr else float("nan"), avgR_lo=float(a_lo), avgR_hi=float(a_hi),
                avgR_se=float(np.nanstd(avg, ddof=1)) if np.isfinite(avg).sum() > 1 else float("nan"),
                totR_year=float(x.sum() / years), totR_year_lo=float(t_lo), totR_year_hi=float(t_hi),
                totR_year_se=float((tot / years).std(ddof=1)), p_le_0=float((tot <= 0).mean()))


# ---------------------------------------------------------------------------------------------------------------------
# (b) Probabilistic and Deflated Sharpe Ratio (Bailey & Lopez de Prado 2012, 2014)
# ---------------------------------------------------------------------------------------------------------------------
def sharpe_moments(x):
    """Per-period Sharpe ratio (mean / std with ddof=1, NOT annualised), skewness, kurtosis (normal = 3) and length of a
    return series (daily R, daily % returns or R per trade)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    sd = x.std(ddof=1) if n > 1 else 0.0
    if not sd > 0:
        return dict(sr=0.0, skew=0.0, kurt=3.0, n=n)
    return dict(sr=float(x.mean() / sd), skew=float(sps.skew(x)), kurt=float(sps.kurtosis(x, fisher=False)), n=n)


def probabilistic_sharpe(sr, n, skew=0.0, kurt=3.0, sr_benchmark=0.0):
    """PSR(SR*) = Prob[true Sharpe > sr_benchmark] given an observed per-period Sharpe sr over n observations whose
    returns have the given skewness and kurtosis (Bailey & Lopez de Prado 2012, eq. 9):

        PSR = Phi( (sr - sr_benchmark) * sqrt(n - 1) / sqrt(1 - skew * sr + (kurt - 1) / 4 * sr^2) )

    sr and sr_benchmark are NOT annualised (same frequency as the n observations).  Negative skew and fat tails lower
    the confidence.  Returns nan when the variance term is not positive or n < 2."""
    if n < 2:
        return float("nan")
    v = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    if not v > 0:
        return float("nan")
    return float(sps.norm.cdf((sr - sr_benchmark) * math.sqrt(n - 1.0) / math.sqrt(v)))


def expected_max_sharpe(n_trials, var_trial_sr):
    """Expected maximum Sharpe ratio of n_trials independent strategies WITHOUT any skill, whose estimated Sharpe ratios
    have the variance var_trial_sr (Bailey & Lopez de Prado 2014, eq. 7; 'False Strategy' theorem):

        SR0 = sqrt(V) * ((1 - g) * Z^-1[1 - 1/N] + g * Z^-1[1 - 1/(N e)])        g = Euler-Mascheroni constant

    Units: the result is in the units of sqrt(var_trial_sr) (per-period Sharpe ratios -> per-period SR0).  One trial
    (no selection) gives 0."""
    n_trials = float(n_trials)
    if n_trials <= 1.0 or not var_trial_sr > 0:
        return 0.0
    z1 = sps.norm.ppf(1.0 - 1.0 / n_trials)
    z2 = sps.norm.ppf(1.0 - 1.0 / (n_trials * math.e))
    return float(math.sqrt(var_trial_sr) * ((1.0 - EULER_GAMMA) * z1 + EULER_GAMMA * z2))


def deflated_sharpe(sr, n, skew, kurt, n_trials, var_trial_sr):
    """Deflated Sharpe Ratio = PSR against the Sharpe ratio expected from the best of n_trials unskilled trials.

    sr, var_trial_sr : per-period (not annualised) Sharpe of the selected strategy and variance of the per-period Sharpe
                       ratios of ALL the configurations that were tried (annualised variance / periods per year);
    n_trials         : number of *independent* trials (see effective_trials for correlated grids).
    Returns dict(sr0, dsr): the strategy is credible at 95 % when dsr > 0.95."""
    sr0 = expected_max_sharpe(n_trials, var_trial_sr)
    return dict(sr0=sr0, dsr=probabilistic_sharpe(sr, n, skew, kurt, sr0))


def deflated_sharpe_from_returns(x, n_trials, var_trial_sr, annualised_var=False, periods_per_year=252.0):
    """DSR of a return series (daily R or R per trade).  var_trial_sr is the variance of the trial Sharpe ratios, in
    per-period units unless annualised_var=True (then it is divided by periods_per_year).
    Returns dict(sr, sr_ann, skew, kurt, n, sr0, psr0 = PSR against 0, dsr)."""
    m = sharpe_moments(x)
    v = var_trial_sr / periods_per_year if annualised_var else var_trial_sr
    d = deflated_sharpe(m["sr"], m["n"], m["skew"], m["kurt"], n_trials, v)
    return dict(sr=m["sr"], sr_ann=m["sr"] * math.sqrt(periods_per_year), skew=m["skew"], kurt=m["kurt"], n=m["n"], sr0=d["sr0"],
                psr0=probabilistic_sharpe(m["sr"], m["n"], m["skew"], m["kurt"], 0.0), dsr=d["dsr"])


def min_track_record_length(sr, skew=0.0, kurt=3.0, sr_benchmark=0.0, prob=0.95):
    """Number of observations needed for PSR(sr_benchmark) >= prob (Bailey & Lopez de Prado 2012, eq. 11).
    inf when sr <= sr_benchmark."""
    if not sr > sr_benchmark:
        return float("inf")
    v = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    return float(1.0 + v * (sps.norm.ppf(prob) / (sr - sr_benchmark)) ** 2)


def effective_trials(n_trials, avg_corr):
    """Rough number of independent trials of a grid whose configurations have an average pairwise correlation avg_corr
    (Bailey & Lopez de Prado 2014, section 6: N = rho + (1 - rho) * M).  With a doubt, use n_trials itself."""
    rho = min(max(float(avg_corr), 0.0), 1.0)
    return rho + (1.0 - rho) * float(n_trials)


# ---------------------------------------------------------------------------------------------------------------------
# (c) replay of a trade table with another direction - 'random direction' benchmark
# ---------------------------------------------------------------------------------------------------------------------
@njit(cache=True)
def _replay(e_idx, e_end, tdir, tfill, tspr, tD, tsl, tflat, flip, mode, view_hi, mod, o, h, l, c, so, sh, sl, sc,
            tp_R, be_R, be_off, trail_mode, trail_k, trail_start, part_R, part_frac, slip_bps, sp_mult, sp_add, comm_bps,
            pess, tstop):
    """Position management of oprlib._simulate, rewritten for one given entry (see replay_trades)."""
    nt = len(e_idx)
    out_R = np.full(nt, np.nan); out_reason = np.zeros(nt, np.int8); out_exit = np.full(nt, -1, np.int64)
    out_fill = np.full(nt, np.nan); out_status = np.zeros(nt, np.int8)
    px = np.empty(4); spx = np.empty(4)
    tol = 1e-7
    for k in range(nt):
        i = e_idx[k]
        ob = o[i]
        hi_first = abs(h[i] - ob) < abs(ob - l[i])
        if pess and mode == 0:
            hi_first = tdir[k] == 1
        px[0] = ob; spx[0] = so[i] * sp_mult + sp_add
        if hi_first:
            px[1] = h[i]; spx[1] = sh[i] * sp_mult + sp_add; px[2] = l[i]; spx[2] = sl[i] * sp_mult + sp_add
        else:
            px[1] = l[i]; spx[1] = sl[i] * sp_mult + sp_add; px[2] = h[i]; spx[2] = sh[i] * sp_mult + sp_add
        px[3] = c[i]; spx[3] = sc[i] * sp_mult + sp_add
        # ---- which leg of the entry bar carried the entry, and at which bid level
        eleg = -9; lv = 0.0; espr = 0.0
        for leg in range(-1, 3):
            if leg == -1:
                p0 = px[0]; p1 = px[0]; spr = spx[0]
            else:
                p0 = px[leg]; p1 = px[leg + 1]; spr = spx[leg] if spx[leg] > spx[leg + 1] else spx[leg + 1]
                if p1 == p0:
                    continue
            if abs(spr - tspr[k]) > tol:
                continue
            slip = slip_bps * 1e-4 * p1
            cand = tfill[k] - spr - slip if tdir[k] == 1 else tfill[k] + slip
            if leg == -1:
                ok = abs(cand - p0) <= tol
            else:
                up = p1 > p0
                want_up = (tdir[k] == 1) if mode == 0 else (tdir[k] == -1)     # stop orders with the move, limits against it
                lo_ = p0 if p0 < p1 else p1; hi_ = p1 if p1 > p0 else p0
                ok = (mode == 0 or mode == 3) and up == want_up and cand >= lo_ - tol and cand <= hi_ + tol
            if ok:
                eleg = leg; lv = cand; espr = spr
                break
        if eleg == -9:
            out_status[k] = 1
            continue
        pos = -tdir[k] if flip else tdir[k]
        D = tD[k]
        slip = slip_bps * 1e-4 * (px[0] if eleg == -1 else px[eleg + 1])
        if flip:
            fill = lv + espr + slip if pos == 1 else lv - slip
            SLp = fill - pos * D
        else:
            fill = tfill[k]
            SLp = tsl[k] if not np.isnan(tsl[k]) else fill - pos * D
        TPp = fill + pos * tp_R * D if tp_R > 0.0 else 0.0
        out_fill[k] = fill
        frac = 1.0; realized = 0.0; be_done = False; part_done = False; moved = False
        in_min = mod[i]
        done = False; xp = 0.0; xr = 0
        first_bar = True
        j = i
        last = i
        while j < e_end[k] and mod[j] < view_hi and not done:
            last = j
            m = mod[j]
            if not first_bar:
                ob = o[j]; osp = so[j] * sp_mult + sp_add
                if m >= tflat[k] or (tstop > 0 and m - in_min >= tstop):
                    xp = ob if pos == 1 else ob + osp
                    xr = 3; done = True
                    break
                hi_first = abs(h[j] - ob) < abs(ob - l[j])
                if pess:
                    hi_first = pos == -1
                px[0] = ob; spx[0] = osp
                if hi_first:
                    px[1] = h[j]; spx[1] = sh[j] * sp_mult + sp_add; px[2] = l[j]; spx[2] = sl[j] * sp_mult + sp_add
                else:
                    px[1] = l[j]; spx[1] = sl[j] * sp_mult + sp_add; px[2] = h[j]; spx[2] = sh[j] * sp_mult + sp_add
                px[3] = c[j]; spx[3] = sc[j] * sp_mult + sp_add
            for leg in range(-1, 3):
                if first_bar and (leg < eleg or (leg == -1 and eleg == -1)):
                    continue                     # before the entry; an entry at the open is not re-examined at the open
                if leg == -1:
                    p0 = px[0]; p1 = px[0]; spr = spx[0]
                else:
                    p0 = px[leg]; p1 = px[leg + 1]; spr = spx[leg] if spx[leg] > spx[leg + 1] else spx[leg + 1]
                    if p1 == p0:
                        continue
                cur = lv if (first_bar and leg == eleg) else p0
                up = p1 > p0
                slip = slip_bps * 1e-4 * p1
                ev = False
                if pos == 1:
                    if leg == -1:
                        if p1 <= SLp:
                            ev = True; xp = p1 - slip; xr = 4 if moved else 1
                        elif TPp > 0.0 and p1 >= TPp:
                            ev = True; xp = TPp; xr = 2
                    elif not up:
                        if p1 <= SLp:
                            ev = True; xp = (SLp if SLp < cur else cur) - slip; xr = 4 if moved else 1
                    else:
                        if TPp > 0.0 and p1 >= TPp:
                            ev = True; xp = TPp; xr = 2
                    fav = p1 - fill
                else:
                    ask1 = p1 + spr
                    if leg == -1:
                        if ask1 >= SLp:
                            ev = True; xp = ask1 + slip; xr = 4 if moved else 1
                        elif TPp > 0.0 and ask1 <= TPp:
                            ev = True; xp = TPp; xr = 2
                    elif up:
                        if ask1 >= SLp:
                            ev = True; xp = (SLp if SLp > cur + spr else cur + spr) + slip; xr = 4 if moved else 1
                    else:
                        if TPp > 0.0 and ask1 <= TPp:
                            ev = True; xp = TPp; xr = 2
                    fav = fill - ask1
                if ev:
                    if xr == 2 and part_R > 0.0 and not part_done and part_R < tp_R:
                        realized += part_frac * part_R; frac -= part_frac; part_done = True
                    done = True
                    break
                if part_R > 0.0 and not part_done and fav >= part_R * D:
                    realized += part_frac * part_R; frac -= part_frac; part_done = True
                if be_R > 0.0 and not be_done and fav >= be_R * D:
                    be_done = True
                    ns = fill + pos * be_off * D
                    if (pos == 1 and ns > SLp) or (pos == -1 and ns < SLp):
                        SLp = ns; moved = True
                if trail_mode == 1 and fav >= trail_start * D:
                    ns = p1 - trail_k * D if pos == 1 else p1 + spr + trail_k * D
                    if (pos == 1 and ns > SLp) or (pos == -1 and ns < SLp):
                        SLp = ns; moved = True
            first_bar = False
            if not done:
                j += 1
        if not done:                              # the data of the day ended before the flat time
            xp = c[last] if pos == 1 else c[last] + sc[last] * sp_mult + sp_add
            xr = 5; j = last
        out_R[k] = realized + frac * (xp - fill) * pos / D - comm_bps * 1e-4 * fill / D
        out_reason[k] = xr; out_exit[k] = j
    return out_R, out_reason, out_exit, out_fill, out_status


def replay_trades(L, data, tr, flip=False, sl=None, **kw):
    """Replays every trade of `tr` (a table returned by oprlib.run(data, **kw)) from its own entry event.

    flip=False : same direction -> must reproduce tr.R (this is how the replay is validated, see the tests);
    flip=True  : the OPPOSITE order is sent at the same instant: where the breakout bought at the ask, the mirror sells
                 at the bid of the same tick (and conversely), with the same stop distance D on the other side, the same
                 take profit in R, break-even / trailing / partial rules, flat time, spread model and slippage.
    kw are the parameters that were given to oprlib.run (exit rules and cost model are read from them).  `sl` (optional)
    gives the exact stop prices for flip=False.  Returns a DataFrame aligned with tr: R, reason, exit_min, fill, ok
    (ok=False: the entry leg could not be identified from the fill price - not expected for oprlib tables)."""
    P = L.make_params(**kw)
    g = lambda name: float(P[L.PIDX[name]])
    ts = np.asarray(tr["entry_ts"], dtype=np.int64)
    e_idx = np.searchsorted(data.ts, ts)
    if len(tr) and not (data.ts[np.minimum(e_idx, len(data.ts) - 1)] == ts).all():
        raise ValueError("entry timestamps not found in the data: is this the Data object that produced the table?")
    day = np.asarray(tr["day_idx"], dtype=np.int64)
    flat_time = int(g("flat_time"))
    tflat = np.where(data.flatcap[day] > flat_time, flat_time, data.flatcap[day]).astype(np.int64)
    tsl = np.full(len(tr), np.nan) if sl is None else np.asarray(sl, dtype=np.float64)
    R, reason, xi, fill, status = _replay(
        e_idx.astype(np.int64), data.i1[day].astype(np.int64), np.asarray(tr["dir"], dtype=np.int64),
        np.asarray(tr["fill"], dtype=np.float64), np.asarray(tr["spr"], dtype=np.float64), np.asarray(tr["D"], dtype=np.float64),
        tsl, tflat, bool(flip), int(g("mode")), flat_time + 30, data.mod, data.o, data.h, data.l, data.c, data.so, data.sh,
        data.sl, data.sc, g("tp_R"), g("be_R"), g("be_off"), int(g("trail_mode")), g("trail_k"), g("trail_start"),
        g("part_R"), g("part_frac"), g("slip_bps"), g("sp_mult"), g("sp_add"), g("comm_bps"), g("pess") > 0, int(g("tstop")))
    ok = status == 0
    return pd.DataFrame({"R": R, "reason": reason, "exit_min": np.where(ok, data.mod[np.maximum(xi, 0)], -1), "fill": fill,
                         "ok": ok}, index=tr.index)


def random_direction_benchmark(L, data, tr, n_perm=5000, seed=0, alpha=0.05, **kw):
    """How much of a result is DIRECTION skill, how much is the exit structure?

    For every trade of `tr` (= oprlib.run(data, **kw)) the mirror trade is simulated (replay_trades(flip=True)): same
    day, same instant, same stop distance, same exit rules and costs, opposite side.  A trader who flips a coin at each
    of these entry events earns, on average, (R_actual + R_mirror) / 2 per trade: this is what the *exit structure and
    the costs* pay without any view on the direction (about minus the costs when prices are a martingale).  The rest,
    (R_actual - R_mirror) / 2, is what choosing the breakout side adds.
    The null distribution of the mean R under random directions is obtained by drawing the side of every trade n_perm
    times.  Returns a dict:
      avgR_actual, avgR_mirror, avgR_random (mean of the null), random_lo / random_hi (central 1-alpha band of the null),
      direction_edge = avgR_actual - avgR_random,  p_value = P(null mean >= actual mean)  (one-sided, +1 smoothing),
      n, n_unmatched (trades whose mirror could not be built; they are left out of every figure).
    Use p_value / the band to decide whether the breakout side matters; use avgR_random to see what a coin would have
    made with the same stops and targets (if it is close to avgR_actual, the 'edge' is not a directional one)."""
    mir = replay_trades(L, data, tr, flip=True, **kw)
    ok = mir["ok"].values & np.isfinite(mir["R"].values)
    ra = np.asarray(tr["R"], dtype=float)[ok]; rm = mir["R"].values[ok]
    n = len(ra)
    if n == 0:
        return dict(n=0, n_unmatched=int((~ok).sum()), avgR_actual=float("nan"), avgR_mirror=float("nan"), avgR_random=float("nan"),
                    random_lo=float("nan"), random_hi=float("nan"), direction_edge=float("nan"), p_value=float("nan"))
    rng = np.random.default_rng(seed)
    null = np.empty(n_perm)
    chunk = max(1, min(n_perm, 4_000_000 // n))
    for a in range(0, n_perm, chunk):
        b = rng.random((min(chunk, n_perm - a), n)) < 0.5
        null[a:a + len(b)] = np.where(b, ra, rm).mean(axis=1)
    lo, hi = np.quantile(null, [alpha / 2, 1 - alpha / 2])
    act = float(ra.mean())
    return dict(n=n, n_unmatched=int((~ok).sum()), avgR_actual=act, avgR_mirror=float(rm.mean()),
                avgR_random=float((ra.mean() + rm.mean()) / 2.0), random_lo=float(lo), random_hi=float(hi),
                direction_edge=float((ra.mean() - rm.mean()) / 2.0), p_value=float((1 + (null >= act).sum()) / (n_perm + 1)))


def random_direction_oprlib(L, data, days_mask=None, n_perm=2000, seed=0, stop_k=1.0, **kw):
    """The same question answered with oprlib alone (no replay code): a coin-flip trade at the END of the opening range.

    oprlib has no 'random side' mode, but a stop order whose trigger level is already crossed is filled at once:
        L.run(data, mask, mode=0, buf_k=-1000, direction=+1, stop_mode=1, stop_k=stop_k, max_trades=1, **exits)   # long
        L.run(data, mask, mode=0, buf_k=-1000, direction=-1, stop_mode=1, stop_k=stop_k, max_trades=1, **exits)   # short
    (buf_k=-1000 puts the buy trigger far below and the sell trigger far above the price; stop_mode=1 keeps the stop
    at stop_k x range from the fill, the opposite-boundary stops 0 and 4 are meaningless with such a buffer).  Both runs
    trade every valid day at the first minute after the range, with all the exit rules and costs of oprlib; a coin then
    picks one of the two per day.  kw: the remaining oprlib parameters (or_start, or_len, tp_R, be_R, flat_time,
    sp_mult, slip_bps ...).  Returns dict(n_days, avgR_long, avgR_short, avgR_random, random_lo, random_hi) - compare
    avgR_random and its 95 % band with the avgR of the breakout strategy that uses the same stop distance and exits."""
    base = {k: v for k, v in kw.items() if k not in ("mode", "buf_k", "direction", "stop_mode", "stop_k", "max_trades")}
    base.update(mode=0, buf_k=-1000.0, stop_mode=1, stop_k=stop_k, max_trades=1)
    lo_ = L.run(data, days_mask, direction=1, **base)
    sh_ = L.run(data, days_mask, direction=-1, **base)
    # built from plain arrays: with pandas 3, concat / merge of two oprlib tables raises (numpy arrays in tr.attrs["or"])
    both = pd.concat([pd.Series(lo_["R"].values, index=pd.DatetimeIndex(lo_["date"].values), name="long"),
                      pd.Series(sh_["R"].values, index=pd.DatetimeIndex(sh_["date"].values), name="short")], axis=1).dropna()
    n = len(both)
    if n == 0:
        return dict(n_days=0, avgR_long=float("nan"), avgR_short=float("nan"), avgR_random=float("nan"), random_lo=float("nan"),
                    random_hi=float("nan"))
    rng = np.random.default_rng(seed)
    a = both["long"].values; b = both["short"].values
    null = np.array([np.where(rng.random(n) < 0.5, a, b).mean() for _ in range(n_perm)])
    lo, hi = np.quantile(null, [0.025, 0.975])
    return dict(n_days=n, avgR_long=float(a.mean()), avgR_short=float(b.mean()), avgR_random=float((a.mean() + b.mean()) / 2),
                random_lo=float(lo), random_hi=float(hi))


# ---------------------------------------------------------------------------------------------------------------------
# (d) Monte-Carlo drawdown
# ---------------------------------------------------------------------------------------------------------------------
def max_drawdown_R(x):
    """Largest peak-to-valley loss of the cumulative sum of x (the curve starts at 0). x: 1-D or (paths, time)."""
    x = np.asarray(x, dtype=float)
    cum = np.cumsum(x, axis=-1)
    cum = np.concatenate([np.zeros(cum.shape[:-1] + (1,)), cum], axis=-1)
    return np.max(np.maximum.accumulate(cum, axis=-1) - cum, axis=-1)


def max_drawdown_pct(x, risk_pct):
    """Largest peak-to-valley loss in % of the compounded curve prod(1 + risk_pct/100 * x) (the curve starts at 1)."""
    x = np.asarray(x, dtype=float)
    eq = np.cumprod(1.0 + risk_pct / 100.0 * x, axis=-1)
    eq = np.concatenate([np.ones(eq.shape[:-1] + (1,)), eq], axis=-1)
    return np.max(1.0 - eq / np.maximum.accumulate(eq, axis=-1), axis=-1) * 100.0


def mc_drawdown(daily, n_sims=5000, mean_block=10, horizon=None, risk_pct=None, seed=0, quantiles=(0.5, 0.75, 0.9, 0.95, 0.99),
                limits_pct=()):
    """Monte-Carlo distribution of the maximum drawdown by resampling the DAILY R series in blocks.

    daily      : R per business day of the tested period, zeros included (daily_r(tr, start, end)["R"]);
    mean_block : mean block length in days of the stationary bootstrap (losing streaks / volatility clusters are kept
                 inside the blocks; 1 = iid shuffle with replacement, which understates clustered drawdowns);
    horizon    : length of every simulated path in days (default: the length of the series; 252 ~ 'one year ahead');
    risk_pct   : when given, the drawdown is also computed in % of a compounded account risking risk_pct % per R
                 (the R of a day is applied at once: intraday sequences and open-trade excursions are not in it);
    limits_pct : drawdown levels in % (e.g. (10, 20)) whose probability of being exceeded is reported.
    Returns a dict: observed_ddR (and observed_dd_pct), ddR = {quantile: value}, dd_pct = {quantile: value},
    p_worse_than_observed (share of paths with a deeper R drawdown than the historical order), p_exceed = {limit: prob},
    p_loss = share of paths that end below their start, n_sims, horizon, mean_block.
    Reading: the historical drawdown is ONE draw of this distribution; size the risk on the 95 % quantile, not on it."""
    x = np.asarray(daily, dtype=float)
    n = len(x)
    horizon = int(n if horizon is None else horizon)
    rng = np.random.default_rng(seed)
    ddr = np.empty(n_sims); ddp = np.empty(n_sims); tot = np.empty(n_sims)
    chunk = max(1, min(n_sims, 4_000_000 // max(horizon, 1)))
    for a in range(0, n_sims, chunk):
        idx = stationary_bootstrap_indices(n, mean_block, min(chunk, n_sims - a), rng, size=horizon)
        y = x[idx]
        ddr[a:a + len(y)] = max_drawdown_R(y)
        tot[a:a + len(y)] = y.sum(axis=1)
        if risk_pct is not None:
            ddp[a:a + len(y)] = max_drawdown_pct(y, risk_pct)
    obs = float(max_drawdown_R(x))
    out = dict(n_sims=n_sims, horizon=horizon, mean_block=mean_block, observed_ddR=obs,
               ddR={q: float(np.quantile(ddr, q)) for q in quantiles}, p_worse_than_observed=float((ddr > obs).mean()),
               p_loss=float((tot < 0).mean()))
    if risk_pct is not None:
        out["observed_dd_pct"] = float(max_drawdown_pct(x, risk_pct))
        out["dd_pct"] = {q: float(np.quantile(ddp, q)) for q in quantiles}
        out["p_exceed"] = {float(lim): float((ddp >= lim).mean()) for lim in limits_pct}
    return out


# ---------------------------------------------------------------------------------------------------------------------
# (e) equity statistics over the tested period
# ---------------------------------------------------------------------------------------------------------------------
def period_equity(tr, start, end, risk_pct=1.0, lev_cap=20.0, start_equity=10000.0, r="R"):
    """Compounded equity like oprlib.equity (each trade risks risk_pct % of the current equity, position capped at
    lev_cap x equity) but measured on the tested period [start, end) and with three drawdown definitions.

    Differences with oprlib.equity:
      * CAGR, Sharpe and the monthly statistics use the whole tested period, not 'first trade -> last trade';
      * Sharpe: daily returns of every business day of the period (0 on days without a trade), annualised with the
        real number of such days per year (about 261: exchange holidays are in the calendar as flat days);
      * months: every calendar month of the period, months without a trade count as 0 (reported in months_flat);
      * dd_eod   : drawdown of the end-of-day equity (what oprlib.equity reports);
        dd_trade : drawdown of the equity after every closed trade (several trades per day);
        dd_float : the same plus the open-trade excursions known from the mfe / mae columns - worst floating loss of
                   each trade against the previous peak and give-back from the floating high to the exit. It is a LOWER
                   bound of the 'equity drawdown' a MT5 report shows (the order of mfe and mae inside a trade is unknown).
    Returns (dict, daily equity Series)."""
    s = pd.Timestamp(start); e = pd.Timestamp(end)
    days = pd.bdate_range(s, e - pd.Timedelta(days=1))
    f = risk_pct / 100.0
    years = max((e - s).days / 365.25, 1e-9)
    t = tr.sort_values(["date", "in_idx"]) if len(tr) else tr
    if len(t):
        dates = pd.DatetimeIndex(pd.to_datetime(t["date"])).normalize()
        pos = days.get_indexer(dates)
        if (pos < 0).any():
            raise ValueError("trades outside the business days of the period")
        lev = f * t["fill"].values / t["D"].values
        scale = np.minimum(1.0, lev_cap / np.maximum(lev, 1e-12))
        g = f * scale
        ret = g * t[r].values
        eq = start_equity * np.cumprod(1.0 + ret)
    else:
        pos = np.zeros(0, int); ret = np.zeros(0); eq = np.zeros(0); g = np.zeros(0); lev = np.zeros(0); scale = np.zeros(0)
    # end-of-day equity on the full calendar
    eod = np.full(len(days), np.nan)
    if len(t):
        eod[pos] = eq                                       # later trades of a day overwrite the earlier ones
    full = pd.Series(eod, index=days).ffill().fillna(start_equity)
    curve = np.r_[start_equity, full.values]
    dd_eod = float(np.max(1.0 - curve / np.maximum.accumulate(curve)) * 100.0)
    tcurve = np.r_[start_equity, eq]
    dd_trade = float(np.max(1.0 - tcurve / np.maximum.accumulate(tcurve)) * 100.0)
    dd_float = dd_trade
    if len(t) and "mae" in t and "mfe" in t:
        before = tcurve[:-1]
        mae = np.maximum(t["mae"].values, 0.0); mfe = np.maximum(t["mfe"].values, 0.0)
        peak = start_equity; worst = 0.0
        for k in range(len(eq)):
            low = before[k] * (1.0 - g[k] * mae[k])
            worst = max(worst, 1.0 - low / peak)
            peak = max(peak, before[k] * (1.0 + g[k] * mfe[k]), eq[k])
            worst = max(worst, 1.0 - eq[k] / peak)
        dd_float = float(worst * 100.0)
    daily = full.values / np.r_[start_equity, full.values[:-1]] - 1.0
    sd = daily.std(ddof=1) if len(daily) > 1 else 0.0
    per_year = len(days) / years
    sharpe = float(daily.mean() / sd * math.sqrt(per_year)) if sd > 0 else 0.0
    me = full.groupby([full.index.year, full.index.month]).last()
    monthly = me.values / np.r_[start_equity, me.values[:-1]] - 1.0
    ntr_m = pd.Series(1, index=days[pos]).groupby([days[pos].year, days[pos].month]).size() if len(t) else pd.Series(dtype=int)
    final = float(eq[-1]) if len(eq) else start_equity
    st = dict(ret=round((final / start_equity - 1.0) * 100.0, 1), cagr=round(((final / start_equity) ** (1.0 / years) - 1.0) * 100.0, 2),
              dd_eod=round(dd_eod, 2), dd_trade=round(dd_trade, 2), dd_float=round(dd_float, 2), sharpe=round(sharpe, 2),
              months=int(len(monthly)), months_flat=int(len(monthly) - len(ntr_m)),
              months_pos=round(float((monthly > 0).mean() * 100.0), 1) if len(monthly) else 0.0,
              worst_month=round(float(monthly.min() * 100.0), 2) if len(monthly) else 0.0,
              med_month=round(float(np.median(monthly) * 100.0), 2) if len(monthly) else 0.0,
              avg_lev=round(float((lev * scale).mean()), 2) if len(t) else 0.0,
              capped=round(float((scale < 1).mean() * 100.0), 1) if len(t) else 0.0, years=round(years, 3), n=int(len(t)))
    return st, full
