"""dynstat 7 - complements to the six requested items (paper configuration, "now" costs, US100).

  * how much of the Sharpe ratio comes from the volatility-target sizing: fixed exposure, and the real exposures shuffled
    among the days of the same year (2000 draws);
  * block-bootstrap 90 % interval of the mean net return PER TRADE (ratio estimator, days resampled in blocks of ~10);
  * mean return per trade by exposure tercile, by side and period;
  * open-trade excursions by risk profile (the strategy has no stop between two decision marks).

    python3 tools/research/audit/dynstat_07_extras.py
"""
import numpy as np

import dynstat_common as C

N_BOOT = 10000
SEED = 20240107


def main():
    B = C.Base()
    tr = B.run(period="ALL")
    s, n = B.day_sums(tr)
    lev = B.lev()
    year = B.days.year.values
    rng = np.random.default_rng(SEED)
    out = {"sizing": {}, "per_trade_ci": {}, "exposure_terciles": {}}
    print("=== sizing: volatility target (2 % / max 4) against a constant exposure")
    for p in ("DESIGN", "VALID", "ALL"):
        idx = np.flatnonzero(B.S.ok & B.masks[p])
        real = C.sharpe(s[idx] * lev[idx]); fix = C.sharpe(s[idx])
        null = np.empty(2000)
        for k in range(len(null)):
            l2 = lev[idx].copy()
            for y in np.unique(year[idx]):
                m = year[idx] == y
                l2[m] = rng.permutation(l2[m])
            null[k] = C.sharpe(s[idx] * l2)
        out["sizing"][p] = dict(sharpe_vol_target=real, sharpe_fixed_exposure=fix, mean_exposure=float(lev[idx].mean()),
                                shuffled_mean=float(null.mean()), shuffled_sd=float(null.std(ddof=1)), pctile_of_real=C.pctile_of(real, null))
        print(f"  {p:<6s} Sharpe with the volatility target {real:.2f} | constant exposure {fix:.2f} | exposures shuffled inside each year "
              f"{null.mean():.2f} (sd {null.std(ddof=1):.2f}), percentile of the real {C.pctile_of(real, null):.1f} | mean exposure {lev[idx].mean():.2f}")
    print("\n=== mean net return per trade, 90 % interval (stationary bootstrap of the days, block 10, ratio sum(returns) / sum(trades))")
    for p in ("DESIGN", "VALID", "ALL"):
        idx = np.flatnonzero(B.S.ok & B.masks[p])
        x = s[idx]; k = n[idx]
        est = np.empty(N_BOOT)
        for a in range(0, N_BOOT, 1000):
            ii = C.boot_indices(len(x), 10, 1000, rng)
            est[a:a + 1000] = x[ii].sum(axis=1) / k[ii].sum(axis=1)
        lo, hi = np.quantile(est, [0.05, 0.95])
        out["per_trade_ci"][p] = dict(avg_bp=float(x.sum() / k.sum() * 1e4), lo90=float(lo * 1e4), hi90=float(hi * 1e4), p_le_0=float((est <= 0).mean()), trades=int(k.sum()))
        print(f"  {p:<6s} {x.sum() / k.sum() * 1e4:+.2f} bp per trade  [{lo * 1e4:+.2f} .. {hi * 1e4:+.2f}]   P(<= 0) = {(est <= 0).mean():.4f}   ({int(k.sum())} trades)")
    print("\n=== mean unlevered return per trade by exposure tercile of the day (low exposure = volatile market)")
    tday = tr["day_idx"].values
    for p in ("DESIGN", "VALID", "ALL"):
        idx = np.flatnonzero(B.S.ok & B.masks[p])
        q = np.quantile(lev[idx], [1 / 3, 2 / 3])
        sel = np.isin(tday, idx)
        lt = lev[tday[sel]]; rt = tr["ret"].values[sel] * 1e4
        res = {}
        for name, m in (("low", lt <= q[0]), ("mid", (lt > q[0]) & (lt <= q[1])), ("high", lt > q[1])):
            res[name] = dict(trades=int(m.sum()), avg_bp=float(rt[m].mean()), sd_bp=float(rt[m].std(ddof=1)), mean_exposure=float(lt[m].mean()),
                             t=float(rt[m].mean() / rt[m].std(ddof=1) * np.sqrt(m.sum())))
        out["exposure_terciles"][p] = res
        print(f"  {p:<6s} " + " | ".join(f"{k_} exposure ({v['mean_exposure']:.2f}): {v['trades']} tr {v['avg_bp']:+.2f} bp (sd {v['sd_bp']:.0f}, t {v['t']:.2f})" for k_, v in res.items()))
    # ---- by side
    print("\n=== by side (unlevered bp per trade, t statistic of the trades; Sharpe of the side's daily returns with the sizing)")
    out["by_side"] = {}
    for p in ("DESIGN", "VALID", "ALL"):
        idx = np.flatnonzero(B.S.ok & B.masks[p])
        res = {}
        for name, d_ in (("long", 1), ("short", -1)):
            t = C.split_tr(tr, p); t = t[t["dir"] == d_]
            r = t["ret"].values * 1e4
            ss, _ = B.day_sums(t)
            res[name] = dict(trades=int(len(r)), avg_bp=float(r.mean()), t=float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))), win_pct=float((r > 0).mean() * 100),
                             sharpe=C.sharpe(ss[idx] * lev[idx]), share_of_profit_pct=float(t["ret"].sum() / C.split_tr(tr, p)["ret"].sum() * 100))
        out["by_side"][p] = res
        print(f"  {p:<6s} " + " | ".join(f"{k_}: {v['trades']} tr {v['avg_bp']:+.2f} bp (t {v['t']:.2f}), Sharpe {v['sharpe']:.2f}, {v['share_of_profit_pct']:.0f} % of the profit" for k_, v in res.items()))
    sh = tr[(tr["dir"] == -1)]
    ex18 = sh[sh["date"].dt.year != 2018]["ret"].values * 1e4
    in18 = sh[sh["date"].dt.year == 2018]["ret"].values * 1e4
    out["by_side"]["short_2018"] = dict(trades=int(len(in18)), avg_bp=float(in18.mean()), share_of_short_profit_pct=float(in18.sum() / (sh["ret"].sum() * 1e4) * 100))
    out["by_side"]["short_ex_2018"] = dict(trades=int(len(ex18)), avg_bp=float(ex18.mean()), t=float(ex18.mean() / ex18.std(ddof=1) * np.sqrt(len(ex18))))
    print(f"  shorts of 2018: {len(in18)} trades {in18.mean():+.2f} bp = {in18.sum() / (sh['ret'].sum() * 1e4) * 100:.0f} % of the whole short profit 2013-2023; "
          f"shorts of the 10 other years: {len(ex18)} trades {ex18.mean():+.2f} bp (t {ex18.mean() / ex18.std(ddof=1) * np.sqrt(len(ex18)):.2f})")
    # ---- what a position can lose between two decisions (there is no stop inside the 30 minutes)
    print("\n=== open-trade excursion (no protective stop between two decision marks): worst adverse move of a trade, in % of the equity")
    out["excursion"] = {}
    mae = tr["mae"].values; ret = tr["ret"].values; tday = tr["day_idx"].values
    print(f"  unlevered: worst adverse excursion of a trade {mae.max() * 100:.2f} % of the price, 99th percentile {np.quantile(mae, 0.99) * 100:.2f} %, "
          f"worst closed trade {ret.min() * 100:.2f} %, best {ret.max() * 100:.2f} %")
    out["excursion"]["unlevered"] = dict(worst_mae_pct=float(mae.max() * 100), p99_mae_pct=float(np.quantile(mae, 0.99) * 100), worst_trade_pct=float(ret.min() * 100),
                                          best_trade_pct=float(ret.max() * 100))
    for name, target, cap in (("spec 2% / max 4", 0.02, 4.0), ("1% / max 4", 0.01, 4.0), ("2% / max 6", 0.02, 6.0), ("3% / max 8", 0.03, 8.0), ("4% / max 10", 0.04, 10.0)):
        lv = B.lev(target, cap)[tday]
        k = int(np.argmax(mae * lv))
        out["excursion"][name] = dict(worst_floating_loss_pct=float((mae * lv).max() * 100), p99_floating_loss_pct=float(np.quantile(mae * lv, 0.99) * 100),
                                      worst_closed_trade_pct=float((ret * lv).min() * 100), date_of_worst=str(tr["date"].iloc[k].date()),
                                      loss_if_3pct_gap_at_cap_pct=float(3.0 * cap))
        print(f"  {name:<16s} worst floating loss of a trade {(mae * lv).max() * 100:5.2f} % ({tr['date'].iloc[k].date()}), 99th percentile {np.quantile(mae * lv, 0.99) * 100:5.2f} %, "
              f"worst closed trade {(ret * lv).min() * 100:6.2f} %; a 3 % adverse move at the maximum exposure = {3.0 * cap:.0f} % of the equity")
    print("\nwritten:", C.save("dynstat_07_extras.json", out))


if __name__ == "__main__":
    main()
