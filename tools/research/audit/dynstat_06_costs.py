"""dynstat 6 - cost break-even of the paper configuration (US100, sizing 2 % / max 4).

  * mean net return per trade (bp) and Sharpe for an extra round-trip cost of 0, 1, 2, 3, 4 bp on top of the "now"
    spread model (0.5 bp median session spread).  The signals only read bid prices, so an extra cost is a pure
    subtraction; this is checked against the engine's own slip_bps parameter (slip_bps per fill = half the round trip);
  * the spread multiplier at which the Sharpe ratio falls to zero (engine parameter sp_mult), per period;
  * reference: no spread at all (gross edge) and the spreads as recorded ("hist").

    python3 tools/research/audit/dynstat_06_costs.py
"""
import numpy as np
from scipy.optimize import brentq

import dynstat_common as C

EXTRA = (0.0, 1.0, 2.0, 3.0, 4.0)
MULTS = (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0)
PER = ("DESIGN", "VALID", "ALL")


def main():
    B = C.Base()
    F = C.Fast(B)
    S = B.S
    lev = B.lev()
    mask = B.masks["ALL"]
    pos = {p: np.flatnonzero(S.ok & B.masks[p]) for p in C.PERIODS}
    days = B.days
    tr = B.run(period="ALL")
    out = {"extra_cost": {}, "spread_multiplier": {}, "break_even": {}, "models": {}}

    def stats(s, n):
        r = {}
        for p, idx in pos.items():
            x = s[idx] * lev[idx]
            yrs = C.years_of(days[idx])
            r[p] = dict(avg_bp=float(s[idx].sum() / n[idx].sum() * 1e4), sharpe=C.sharpe(x), cagr_pct=C.cagr(x, yrs) * 100, trades=int(n[idx].sum()),
                        maxdd_pct=float(C.max_dd(x) * 100))
        return r

    s0, n0 = F.day_sums(B.ub, B.lb, mask)
    base = stats(s0, n0)
    # spread really paid by the trades under the "now" model
    paid = np.where(tr["dir"].values == 1, tr["spr"].values / tr["fill"].values, np.nan)      # longs pay the entry spread (recorded in `spr`)
    print(f"spread at the entry bar under the 'now' model: mean {np.nanmean(tr['spr'].values / tr['fill'].values) * 1e4:.2f} bp, "
          f"median {np.nanmedian(tr['spr'].values / tr['fill'].values) * 1e4:.2f} bp, 95th percentile {np.nanquantile(tr['spr'].values / tr['fill'].values, 0.95) * 1e4:.2f} bp; "
          f"at 10:00 entries {np.mean((tr['spr'] / tr['fill'])[tr['entry_min'] == 600]) * 1e4:.2f} bp")
    out["spread_at_entry_bp"] = dict(mean=float(np.nanmean(tr["spr"].values / tr["fill"].values) * 1e4), median=float(np.nanmedian(tr["spr"].values / tr["fill"].values) * 1e4),
                                     p95=float(np.nanquantile(tr["spr"].values / tr["fill"].values, 0.95) * 1e4))
    del paid
    print("\n=== extra round-trip cost on top of the 'now' spreads (bp per trade | Sharpe | CAGR %)")
    print("  extra bp |        DESIGN          |         VALID          |          ALL")
    for e in EXTRA:
        r = stats(s0 - e * 1e-4 * n0, n0)
        out["extra_cost"][e] = r
        print(f"  {e:6.1f}   | " + " | ".join(f"{r[p]['avg_bp']:+6.2f} {r[p]['sharpe']:6.2f} {r[p]['cagr_pct']:+7.2f}" for p in PER))
    # the same through the engine (slip_bps is charged on each of the two fills)
    chk = []
    for e in (1.0, 2.0, 4.0):
        se, ne = F.day_sums(B.ub, B.lb, mask, slip_bps=e / 2.0)
        assert (ne == n0).all()
        re = stats(se, ne)
        chk.append(max(abs(re[p]["avg_bp"] - out["extra_cost"][e][p]["avg_bp"]) for p in PER))
    out["engine_slip_check_max_abs_diff_bp"] = float(max(chk))
    print(f"  check with the engine's slip_bps (extra / 2 per fill): largest difference of the mean per trade {max(chk):.4f} bp")
    print("\n=== break-even extra cost per round trip (bp)")
    for p in PER:
        idx = pos[p]
        f = lambda e: C.sharpe((s0[idx] - e * 1e-4 * n0[idx]) * lev[idx])       # noqa: E731
        be_sh = brentq(f, 0.0, 50.0)
        yrs = C.years_of(days[idx])
        g = lambda e: C.cagr((s0[idx] - e * 1e-4 * n0[idx]) * lev[idx], yrs)    # noqa: E731
        be_cg = brentq(g, 0.0, 50.0)
        out["break_even"][p] = dict(mean_per_trade_zero_at_bp=base[p]["avg_bp"], sharpe_zero_at_bp=float(be_sh), cagr_zero_at_bp=float(be_cg),
                                    trades_per_year=float(base[p]["trades"] / yrs))
        print(f"  {p}: mean per trade = 0 at +{base[p]['avg_bp']:.2f} bp; Sharpe = 0 at +{be_sh:.2f} bp; CAGR = 0 at +{be_cg:.2f} bp   ({base[p]['trades'] / yrs:.0f} trades per year)")
    print("\n=== spread multiplier (1 = 'now' model, 0.5 bp median session spread)")
    print("  mult  median spread |        DESIGN          |         VALID          |          ALL")
    cache = {}

    def at(m):
        if m not in cache:
            cache[m] = F.day_sums(B.ub, B.lb, mask, sp_mult=m)
        return cache[m]

    for m in MULTS:
        s, n = at(m)
        assert (n == n0).all()                                # the spread never changes a decision
        r = stats(s, n)
        out["spread_multiplier"][m] = r
        print(f"  {m:4.1f}  {m * C.TARGET_BPS:5.2f} bp      | " + " | ".join(f"{r[p]['avg_bp']:+6.2f} {r[p]['sharpe']:6.2f} {r[p]['cagr_pct']:+7.2f}" for p in PER))
    for p in PER:
        idx = pos[p]
        f = lambda m: C.sharpe(at(float(m))[0][idx] * lev[idx])                  # noqa: E731
        root = brentq(f, 1.0, 60.0, xtol=1e-4)
        g = lambda m: at(float(m))[0][idx].sum()                                 # noqa: E731
        root_bp = brentq(g, 1.0, 60.0, xtol=1e-4)
        out["break_even"][p].update(spread_mult_sharpe_zero=float(root), spread_bp_sharpe_zero=float(root * C.TARGET_BPS),
                                    spread_mult_mean_zero=float(root_bp), spread_bp_mean_zero=float(root_bp * C.TARGET_BPS))
        print(f"  {p}: Sharpe = 0 at a spread multiplier of {root:.2f} (median session spread {root * C.TARGET_BPS:.2f} bp); mean per trade = 0 at {root_bp:.2f} ({root_bp * C.TARGET_BPS:.2f} bp)")
    # other cost models
    print("\n=== cost models (bp per trade | Sharpe | CAGR % | max DD %)")
    for model in ("zero", "now", "hist"):
        Bm = B if model == "now" else C.Base(model=model)
        sm, nm = C.Fast(Bm).day_sums(Bm.ub, Bm.lb, mask)
        assert (nm == n0).all()
        r = stats(sm, nm)
        out["models"][model] = r
        print(f"  {model:<5s} | " + " | ".join(f"{p} {r[p]['avg_bp']:+6.2f} {r[p]['sharpe']:5.2f} {r[p]['cagr_pct']:+7.2f} {r[p]['maxdd_pct']:5.1f}" for p in PER))
    med = C.L.session_spread_bps(C.load(model="hist"))
    out["recorded_median_spread_bp_by_year"] = {int(k): float(v) for k, v in med.items()}
    print("  recorded median session spread by year (bp):", {int(k): round(float(v), 2) for k, v in med.items()})
    # the recorded spread in index points: is 0.5 bp of the price what the feed shows at the end of the data?
    import pandas as pd
    dh = C.load(model="hist")
    ms = (dh.mod >= dh.open_min) & (dh.mod < dh.close_min)
    yr = dh.bar_day[ms].astype("datetime64[Y]").astype(int) + 1970
    pts = pd.Series(dh.sc[ms]).groupby(yr).median(); px = pd.Series(dh.c[ms]).groupby(yr).median()
    out["recorded_median_spread_points_by_year"] = {int(k): float(v) for k, v in pts.items()}
    out["median_session_price_by_year"] = {int(k): float(v) for k, v in px.items()}
    last_y = int(pts.index[-1])
    out["price_needed_for_target_bps_at_last_point_spread"] = float(pts.iloc[-1] / (C.TARGET_BPS * 1e-4))
    print("  recorded median session spread by year (index points):", {int(k): round(float(v), 2) for k, v in pts.items()})
    print(f"  {last_y}: {pts.iloc[-1]:.2f} points at a median price of {px.iloc[-1]:.0f} = {pts.iloc[-1] / px.iloc[-1] * 1e4:.2f} bp; the 'now' model's {C.TARGET_BPS} bp "
          f"needs an index near {pts.iloc[-1] / (C.TARGET_BPS * 1e-4):.0f} with that point spread (last close of the file: {dh.c[-1]:.0f})")
    gross = out["models"]["zero"]
    print("  spread cost of the 'now' model per trade: " + ", ".join(f"{p} {gross[p]['avg_bp'] - base[p]['avg_bp']:.2f} bp" for p in PER))
    print("\nwritten:", C.save("dynstat_06_costs.json", out))


if __name__ == "__main__":
    main()
