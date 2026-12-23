"""dynstat 1 - stationary block bootstrap of the daily returns of the paper configuration ("now" costs, US100).

90 % confidence intervals (5 % - 95 % percentiles) of the annualised Sharpe ratio, of the mean daily return and of the
CAGR, for DESIGN (2013-2019), VALID (2020-2023) and both together.  Mean block 10 days, 10 000 resamples; the block
length is varied (1, 5, 10, 20, 40) because a conclusion that depends on it is not a conclusion.

    python3 tools/research/audit/dynstat_01_bootstrap.py
"""
import numpy as np
import pandas as pd
from scipy import stats as sps

import dynstat_common as C

N_BOOT = 10000
BLOCKS = (1, 5, 10, 20, 40)
SEED = 20240101


def boot_stats(x, years, mean_block, n_boot=N_BOOT, seed=SEED, chunk=1000):
    """Bootstrap distributions of (annualised Sharpe, mean daily return, CAGR)."""
    rng = np.random.default_rng(seed)
    n = len(x)
    lx = np.log1p(x)
    sh = np.empty(n_boot); mu = np.empty(n_boot); cg = np.empty(n_boot)
    for a in range(0, n_boot, chunk):
        idx = C.boot_indices(n, mean_block, min(chunk, n_boot - a), rng)
        y = x[idx]
        m = y.mean(axis=1); s = y.std(axis=1, ddof=1)
        sh[a:a + len(idx)] = m / s * np.sqrt(C.PPY)
        mu[a:a + len(idx)] = m
        cg[a:a + len(idx)] = np.exp(lx[idx].sum(axis=1) / years) - 1.0
    return sh, mu, cg


def ci(v, point, scale=1.0):
    q = np.quantile(v, [0.05, 0.5, 0.95, 0.025, 0.975])
    return dict(point=point * scale, lo90=q[0] * scale, med=q[1] * scale, hi90=q[2] * scale, lo95=q[3] * scale, hi95=q[4] * scale,
                se=float(v.std(ddof=1)) * scale, p_le_0=float((v <= 0).mean()))


def main():
    B = C.Base()
    tr = B.run(period="ALL")
    dr_all = B.daily(tr, "ALL")
    out = {"n_boot": N_BOOT, "seed": SEED, "periods": {}}
    # the bootstrap index generator is the same construction as stat_tools' (when that helper is present)
    try:
        import stat_tools as ST
        a = C.boot_indices(500, 10, 50, np.random.default_rng(3)); b = ST.stationary_bootstrap_indices(500, 10, 50, np.random.default_rng(3))
        out["same_indices_as_stat_tools"] = bool((a == b).all())
    except Exception as e:           # noqa: BLE001
        out["same_indices_as_stat_tools"] = f"not checked: {e}"
    print("same index matrix as stat_tools.stationary_bootstrap_indices:", out["same_indices_as_stat_tools"])
    for per in ("DESIGN", "VALID", "ALL"):
        dr = C.split(dr_all, per)
        # the period run alone must give the same series (days are independent in the engine)
        alone = B.daily(B.run(period=per), per)
        assert np.allclose(alone.values, dr.values) and (alone.index == dr.index).all()
        x = dr.values
        years = C.years_of(dr.index)
        n = len(x)
        sr_d = x.mean() / x.std(ddof=1)
        sk = float(sps.skew(x)); ku = float(sps.kurtosis(x, fisher=False))
        se_iid = np.sqrt((1 - sk * sr_d + (ku - 1) / 4 * sr_d ** 2) / (n - 1)) * np.sqrt(C.PPY)      # Mertens / Lo (2002), iid
        ac = [float(pd.Series(x).autocorr(k)) for k in (1, 2, 3, 5, 10)]
        ac_abs = [float(pd.Series(np.abs(x)).autocorr(k)) for k in (1, 2, 3, 5, 10)]
        res = dict(days=n, years=years, days_per_year=n / years, zero_days_pct=float((x == 0).mean() * 100),
                   sharpe=C.sharpe(x), mean_bp=float(x.mean() * 1e4), cagr_pct=C.cagr(x, years) * 100, skew=sk, kurt=ku,
                   sharpe_se_analytic_iid=float(se_iid), autocorr_lags_1_2_3_5_10=ac, autocorr_abs_lags_1_2_3_5_10=ac_abs, blocks={})
        print(f"\n=== {per}: {n} days, {years:.2f} years ({n / years:.1f} sessions/year), Sharpe {res['sharpe']:.3f}, mean {res['mean_bp']:.2f} bp/day, "
              f"CAGR {res['cagr_pct']:.2f} %, skew {sk:.2f}, kurt {ku:.1f}, days without trade {res['zero_days_pct']:.1f} %")
        print(f"    autocorrelation of the daily returns (lags 1,2,3,5,10): {np.round(ac, 3).tolist()}; of |returns|: {np.round(ac_abs, 3).tolist()}")
        print(f"    analytic iid standard error of the Sharpe: {se_iid:.3f}")
        print("    block |  Sharpe  [5% .. 95%]  se   P(<=0) | mean bp/day [5% .. 95%] | CAGR %  [5% .. 95%]  P(<=0)")
        for mb in BLOCKS:
            sh, mu, cg = boot_stats(x, years, mb)
            r = dict(sharpe=ci(sh, res["sharpe"]), mean_bp=ci(mu, x.mean(), 1e4), cagr_pct=ci(cg, C.cagr(x, years), 100.0))
            res["blocks"][mb] = r
            print(f"    {mb:5d} | {r['sharpe']['point']:6.2f} [{r['sharpe']['lo90']:5.2f} .. {r['sharpe']['hi90']:5.2f}] {r['sharpe']['se']:.3f} {r['sharpe']['p_le_0']:.4f} |"
                  f" {r['mean_bp']['point']:6.2f} [{r['mean_bp']['lo90']:5.2f} .. {r['mean_bp']['hi90']:5.2f}] |"
                  f" {r['cagr_pct']['point']:6.2f} [{r['cagr_pct']['lo90']:6.2f} .. {r['cagr_pct']['hi90']:6.2f}] {r['cagr_pct']['p_le_0']:.4f}")
        out["periods"][per] = res
    # difference VALID - DESIGN: is the validation period significantly different from the design period?
    xd = C.split(dr_all, "DESIGN").values; xv = C.split(dr_all, "VALID").values
    shd, _, _ = boot_stats(xd, 1.0, 10, seed=SEED + 1); shv, _, _ = boot_stats(xv, 1.0, 10, seed=SEED + 2)
    diff = shv - shd
    out["valid_minus_design_sharpe"] = dict(point=C.sharpe(xv) - C.sharpe(xd), lo90=float(np.quantile(diff, 0.05)), hi90=float(np.quantile(diff, 0.95)))
    print(f"\nSharpe VALID - DESIGN = {out['valid_minus_design_sharpe']['point']:.2f}  90 % interval "
          f"[{out['valid_minus_design_sharpe']['lo90']:.2f} .. {out['valid_minus_design_sharpe']['hi90']:.2f}] (independent bootstraps, block 10)")
    print("\nwritten:", C.save("dynstat_01_bootstrap.json", out))


if __name__ == "__main__":
    main()
