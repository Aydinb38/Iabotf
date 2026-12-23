"""dynstat 5 - drawdown and month statistics by risk profile ("now" costs, US100, paper configuration).

Stationary block bootstrap (mean block 10 days) of the 2013-2023 daily returns: 10 000 paths of 3 years (756 sessions),
the same resampled days for every profile.  Profiles: target daily volatility 1 / 2 / 3 / 4 % with a maximum exposure
of 4 / 6 / 8 / 10 (the specification's own sizing, 2 % / max 4, is shown as a reference).

For every profile: median and 95th percentile of the maximum drawdown, median CAGR, probability of a losing year
(252-session blocks of the paths), share of losing months (21-session blocks).

The drawdown is measured on END-OF-DAY equity (the daily return is the sum of the day's closed trades): the open-trade
excursion inside a day is not in it, and the bootstrap keeps streaks of about two weeks, not a whole bad year.

    python3 tools/research/audit/dynstat_05_risk_profiles.py
"""
import numpy as np

import dynstat_common as C

PROFILES = [("spec 2% / max 4", 0.02, 4.0), ("1% / max 4", 0.01, 4.0), ("2% / max 6", 0.02, 6.0), ("3% / max 8", 0.03, 8.0), ("4% / max 10", 0.04, 10.0)]
N_PATHS = 10000
HORIZON = 756
SEED = 20240105
HAIRCUT_BP = 2.0


def simulate(xs, mean_block, n_paths=N_PATHS, horizon=HORIZON, seed=SEED, chunk=2500):
    """xs: {name: daily returns}; the same index matrix is used for every series."""
    rng = np.random.default_rng(seed)
    n = len(next(iter(xs.values())))
    res = {k: dict(dd=[], cagr=[], year=[], month=[]) for k in xs}
    for a in range(0, n_paths, chunk):
        idx = C.boot_indices(n, mean_block, min(chunk, n_paths - a), rng, size=horizon)
        for k, x in xs.items():
            y = x[idx]
            lg = np.log1p(y)
            res[k]["dd"].append(C.max_dd(y))
            res[k]["cagr"].append(np.exp(lg.sum(axis=1) / (horizon / C.PPY)) - 1.0)
            res[k]["year"].append(np.exp(lg.reshape(len(idx), horizon // 252, 252).sum(axis=2)) - 1.0)
            res[k]["month"].append(np.exp(lg.reshape(len(idx), horizon // 21, 21).sum(axis=2)) - 1.0)
    return {k: {m: np.concatenate(v[m]) for m in v} for k, v in res.items()}


def table(r):
    dd, cg, yr, mo = r["dd"], r["cagr"], r["year"], r["month"]
    return dict(dd_med=float(np.median(dd) * 100), dd_p95=float(np.quantile(dd, 0.95) * 100), dd_p99=float(np.quantile(dd, 0.99) * 100),
                cagr_med=float(np.median(cg) * 100), cagr_p5=float(np.quantile(cg, 0.05) * 100), cagr_p95=float(np.quantile(cg, 0.95) * 100),
                p_losing_year=float((yr < 0).mean() * 100), losing_months=float((mo < 0).mean() * 100),
                p_loss_3y=float((cg < 0).mean() * 100), month_med=float(np.median(mo) * 100), month_p5=float(np.quantile(mo, 0.05) * 100),
                month_p1=float(np.quantile(mo, 0.01) * 100), year_p5=float(np.quantile(yr, 0.05) * 100),
                p_dd_20=float((dd >= 0.20).mean() * 100), p_dd_30=float((dd >= 0.30).mean() * 100), p_dd_50=float((dd >= 0.50).mean() * 100),
                max_losing_month_run_med=float(np.median([_run(m) for m in (mo[:2000] < 0)])))


def _run(neg):
    best = cur = 0
    for v in neg:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def main():
    B = C.Base()
    tr = B.run(period="ALL")
    idx = np.flatnonzero(B.S.ok & B.masks["ALL"])
    xs = {}; hist = {}
    print("=== profiles on the history 2013-2023 (2681 sessions)")
    print("  profile            avg exposure  at the cap  daily vol  CAGR    Sharpe  maxDD   worst day  best day  months+  losing years")
    for name, target, cap in PROFILES:
        dr = B.daily(tr, "ALL", target=target, max_lev=cap)
        x = dr.values
        lv = B.lev(target, cap)[idx]
        mon = (1.0 + dr).groupby([dr.index.year, dr.index.month]).prod() - 1.0
        yr = (1.0 + dr).groupby(dr.index.year).prod() - 1.0
        h = dict(avg_exposure=float(lv.mean()), at_cap_pct=float((lv >= cap - 1e-12).mean() * 100), daily_vol_pct=float(x.std(ddof=1) * 100),
                 cagr_pct=C.cagr(x, C.years_of(dr.index)) * 100, sharpe=C.sharpe(x), maxdd_pct=float(C.max_dd(x) * 100), worst_day_pct=float(x.min() * 100),
                 best_day_pct=float(x.max() * 100), months_pos_pct=float((mon > 0).mean() * 100), losing_years=int((yr < 0).sum()), years=int(len(yr)),
                 worst_month_pct=float(mon.min() * 100), worst_year_pct=float(yr.min() * 100))
        xs[name] = x; hist[name] = h
        print(f"  {name:<18s} {h['avg_exposure']:6.2f}        {h['at_cap_pct']:5.1f} %    {h['daily_vol_pct']:5.2f} %  {h['cagr_pct']:6.1f}  {h['sharpe']:5.2f}  {h['maxdd_pct']:5.1f}  "
              f"{h['worst_day_pct']:+7.2f}   {h['best_day_pct']:+7.2f}   {h['months_pos_pct']:5.1f}   {h['losing_years']}/{h['years']} (worst month {h['worst_month_pct']:+.1f} %, worst year {h['worst_year_pct']:+.1f} %)")
    out = {"n_paths": N_PATHS, "horizon_days": HORIZON, "history": hist, "bootstrap": {}}
    for mb in (10, 5, 20, 60):
        sim = simulate(xs, mb)
        out["bootstrap"][mb] = {}
        print(f"\n=== bootstrap, mean block {mb} days, {N_PATHS} paths of {HORIZON} sessions (3 years)" + ("   <-- main table" if mb == 10 else "   (sensitivity)"))
        print("  profile            maxDD median  maxDD 95%  maxDD 99% | CAGR median [5% .. 95%] | losing year  losing months  P(3 y loss) | month median / 5% / 1% | P(DD>=20%) P(DD>=30%) P(DD>=50%)")
        for name, _, _ in PROFILES:
            t = table(sim[name])
            out["bootstrap"][mb][name] = t
            print(f"  {name:<18s} {t['dd_med']:6.1f} %      {t['dd_p95']:6.1f} %   {t['dd_p99']:6.1f} %  | {t['cagr_med']:6.1f} % [{t['cagr_p5']:6.1f} .. {t['cagr_p95']:6.1f}] | "
                  f"{t['p_losing_year']:5.1f} %      {t['losing_months']:5.1f} %       {t['p_loss_3y']:5.2f} %     | {t['month_med']:+5.2f} / {t['month_p5']:+6.2f} / {t['month_p1']:+6.2f} | "
                  f"{t['p_dd_20']:5.1f} %    {t['p_dd_30']:5.1f} %    {t['p_dd_50']:5.1f} %")
    # the same table with the edge cut in half: every trade pays 2 bp more (4.02 -> 2.02 bp per trade on 2013-2023)
    F = C.Fast(B)
    s0, n0 = F.day_sums(B.ub, B.lb, B.masks["ALL"])
    xs2 = {}
    for name, target, cap in PROFILES:
        lv = B.lev(target, cap)[idx]
        assert np.allclose(s0[idx] * lv, xs[name])
        xs2[name] = (s0[idx] - HAIRCUT_BP * 1e-4 * n0[idx]) * lv
    sim = simulate(xs2, 10)
    out["bootstrap_haircut"] = {"extra_cost_bp": HAIRCUT_BP, "profiles": {}}
    print(f"\n=== stress: every trade pays {HAIRCUT_BP:.0f} bp more (the edge per trade is cut in half), mean block 10 days")
    print("  profile            Sharpe hist | maxDD median  maxDD 95%  maxDD 99% | CAGR median [5% .. 95%] | losing year  losing months  P(3 y loss) | P(DD>=20%) P(DD>=30%) P(DD>=50%)")
    for name, _, _ in PROFILES:
        t = table(sim[name]); t["sharpe_hist"] = C.sharpe(xs2[name])
        out["bootstrap_haircut"]["profiles"][name] = t
        print(f"  {name:<18s} {t['sharpe_hist']:5.2f}       | {t['dd_med']:6.1f} %      {t['dd_p95']:6.1f} %   {t['dd_p99']:6.1f} %  | {t['cagr_med']:6.1f} % [{t['cagr_p5']:6.1f} .. {t['cagr_p95']:6.1f}] | "
              f"{t['p_losing_year']:5.1f} %      {t['losing_months']:5.1f} %       {t['p_loss_3y']:5.2f} %     | {t['p_dd_20']:5.1f} %    {t['p_dd_30']:5.1f} %    {t['p_dd_50']:5.1f} %")
    print("\nwritten:", C.save("dynstat_05_risk_profiles.json", out))


if __name__ == "__main__":
    main()
