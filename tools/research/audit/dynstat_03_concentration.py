"""dynstat 3 - concentration of the result of the paper configuration ("now" costs, US100, sizing 2 % / max 4).

  * share of the total profit made by the best 5 / 10 days and by the best 1 % of the days, per period;
  * the result without the best 1 % of the days (they are set to zero: "the robot was off those days");
  * the result per calendar year;
  * longest run of losing months, longest time under water, share of positive months / quarters / years;
  * where the money is made: side, entry time, exit reason.

    python3 tools/research/audit/dynstat_03_concentration.py
"""
import numpy as np
import pandas as pd

import dynstat_common as C


def longest_run(neg):
    best = cur = 0
    for v in neg:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def underwater(dr):
    """Longest time between two equity highs: (sessions, calendar days, start, end)."""
    eq = np.r_[1.0, np.cumprod(1.0 + dr.values)]
    idx = [dr.index[0] - pd.Timedelta(days=1)] + list(dr.index)
    best = (0, 0, None, None); start = 0
    peak = eq[0]
    for i in range(1, len(eq)):
        if eq[i] >= peak:
            peak = eq[i]; start = i
        else:
            n = i - start
            if n > best[0]:
                best = (n, (idx[i] - idx[start]).days, str(pd.Timestamp(idx[start]).date()), str(pd.Timestamp(idx[i]).date()))
    return best


def conc(dr):
    x = dr.values
    n = len(x); tot = x.sum()
    order = np.sort(x)[::-1]
    k1 = int(np.ceil(0.01 * n))
    cum = np.cumsum(order)
    need = int(np.argmax(tot - cum <= 0) + 1) if (tot - cum <= 0).any() else n      # best days whose removal erases the profit
    years = C.years_of(dr.index)

    def without(k, worst=False):
        y = x.copy()
        sel = np.argsort(x)[:k] if worst else np.argsort(x)[::-1][:k]
        y[sel] = 0.0
        return dict(sharpe=C.sharpe(y), mean_bp=float(y.mean() * 1e4), cagr_pct=C.cagr(y, years) * 100, sum_pct=float(y.sum() * 100))

    return dict(days=n, sum_pct=float(tot * 100), sharpe=C.sharpe(x), cagr_pct=C.cagr(x, years) * 100,
                best5_share_pct=float(cum[4] / tot * 100), best10_share_pct=float(cum[9] / tot * 100),
                best1pct_days=k1, best1pct_share_pct=float(cum[k1 - 1] / tot * 100), days_that_make_all_profit=need,
                days_that_make_all_profit_pct=float(need / n * 100),
                best_day_pct=float(order[0] * 100), worst_day_pct=float(order[-1] * 100),
                best5_dates=[str(d.date()) for d in dr.sort_values(ascending=False).index[:5]],
                without_best5=without(5), without_best10=without(10), without_best1pct=without(k1),
                without_worst1pct=without(k1, worst=True),
                positive_days_pct=float((x > 0).mean() * 100), negative_days_pct=float((x < 0).mean() * 100), flat_days_pct=float((x == 0).mean() * 100))


def calendar(dr):
    mon = (1.0 + dr).groupby([dr.index.year, dr.index.month]).prod() - 1.0
    q = (1.0 + dr).groupby([dr.index.year, dr.index.quarter]).prod() - 1.0
    yr = (1.0 + dr).groupby(dr.index.year).prod() - 1.0
    # calendar months of the period without a single session in the data
    full = pd.period_range(dr.index[0], dr.index[-1], freq="M")
    have = set(pd.PeriodIndex(dr.index, freq="M"))
    missing = [str(p) for p in full if p not in have]
    uw = underwater(dr)
    worst_m = mon.idxmin(); best_m = mon.idxmax()
    # rolling 12-month windows
    m = mon.values
    roll12 = np.array([np.prod(1.0 + m[i:i + 12]) - 1.0 for i in range(0, len(m) - 11)]) if len(m) >= 12 else np.array([])
    return dict(months=int(len(mon)), months_pos_pct=float((mon > 0).mean() * 100), months_neg=int((mon < 0).sum()), months_zero=int((mon == 0).sum()),
                median_month_pct=float(mon.median() * 100), mean_month_pct=float(mon.mean() * 100),
                worst_month=f"{worst_m[0]}-{worst_m[1]:02d} {mon.min() * 100:.2f} %", best_month=f"{best_m[0]}-{best_m[1]:02d} {mon.max() * 100:.2f} %",
                p10_month_pct=float(mon.quantile(0.10) * 100),
                longest_losing_streak_months=longest_run((mon < 0).values), quarters=int(len(q)), quarters_pos_pct=float((q > 0).mean() * 100),
                longest_losing_streak_quarters=longest_run((q < 0).values),
                years=int(len(yr)), years_pos=int((yr > 0).sum()), months_without_data=missing,
                longest_underwater_sessions=uw[0], longest_underwater_calendar_days=uw[1], underwater_from=uw[2], underwater_to=uw[3],
                maxdd_pct=float(C.max_dd(dr.values) * 100),
                rolling12m_windows=int(len(roll12)), rolling12m_negative_pct=float((roll12 < 0).mean() * 100) if len(roll12) else float("nan"),
                rolling12m_min_pct=float(roll12.min() * 100) if len(roll12) else float("nan"))


def main():
    B = C.Base()
    tr = B.run(period="ALL")
    dr = B.daily(tr, "ALL")
    lev = B.lev()
    out = {"periods": {}, "years": {}}
    for per in ("DESIGN", "VALID", "ALL"):
        d = C.split(dr, per)
        c = conc(d); cal = calendar(d)
        out["periods"][per] = dict(concentration=c, calendar=cal)
        print(f"\n=== {per}: {c['days']} days, sum of the daily returns {c['sum_pct']:.1f} %, Sharpe {c['sharpe']:.2f}, CAGR {c['cagr_pct']:.2f} %")
        print(f"  best 5 days = {c['best5_share_pct']:.1f} % of the total profit, best 10 days = {c['best10_share_pct']:.1f} %, best 1 % ({c['best1pct_days']} days) = {c['best1pct_share_pct']:.1f} %")
        print(f"  the whole profit is made by the best {c['days_that_make_all_profit']} days ({c['days_that_make_all_profit_pct']:.1f} % of the days); "
              f"best day {c['best_day_pct']:+.2f} %, worst day {c['worst_day_pct']:+.2f} %; best 5: {c['best5_dates']}")
        print(f"  days: {c['positive_days_pct']:.1f} % positive, {c['negative_days_pct']:.1f} % negative, {c['flat_days_pct']:.1f} % without trade")
        for k in ("without_best5", "without_best10", "without_best1pct", "without_worst1pct"):
            w = c[k]
            print(f"  {k:<18s} Sharpe {w['sharpe']:5.2f}  mean {w['mean_bp']:5.2f} bp/day  CAGR {w['cagr_pct']:6.2f} %")
        print(f"  months: {cal['months']} ({cal['months_pos_pct']:.1f} % positive, {cal['months_neg']} negative), median {cal['median_month_pct']:+.2f} %, mean {cal['mean_month_pct']:+.2f} %, "
              f"10th percentile {cal['p10_month_pct']:+.2f} %, worst {cal['worst_month']}, best {cal['best_month']}")
        print(f"  longest run of losing months: {cal['longest_losing_streak_months']}; quarters {cal['quarters']} ({cal['quarters_pos_pct']:.1f} % positive, longest losing run "
              f"{cal['longest_losing_streak_quarters']}); years positive {cal['years_pos']}/{cal['years']}")
        print(f"  max drawdown {cal['maxdd_pct']:.1f} %; longest time under water {cal['longest_underwater_sessions']} sessions = {cal['longest_underwater_calendar_days']} calendar days "
              f"({cal['underwater_from']} -> {cal['underwater_to']})")
        print(f"  rolling 12-month windows: {cal['rolling12m_windows']}, negative {cal['rolling12m_negative_pct']:.1f} %, worst {cal['rolling12m_min_pct']:+.1f} %")
        if cal["months_without_data"]:
            print(f"  calendar months without any session in the data: {cal['months_without_data']}")
    print("\n=== per calendar year (sizing 2 % / max 4)")
    print("  year  days trades  bp/trade  win%   long bp  short bp  return%  Sharpe  maxDD%  months+  avg exposure")
    for y in sorted(set(dr.index.year)):
        d = dr[dr.index.year == y]; t = tr[tr["date"].dt.year == y]
        mon = (1.0 + d).groupby(d.index.month).prod() - 1.0
        r = t["ret"].values * 1e4
        lv = lev[np.flatnonzero(B.S.ok & B.masks["ALL"] & (B.days.year.values == y))]
        row = dict(days=int(len(d)), trades=int(len(t)), avg_bp=float(r.mean()), win_pct=float((r > 0).mean() * 100),
                   long_bp=float(r[t["dir"].values == 1].mean()), short_bp=float(r[t["dir"].values == -1].mean()),
                   ret_pct=float((np.prod(1.0 + d.values) - 1.0) * 100), sharpe=C.sharpe(d.values), maxdd_pct=float(C.max_dd(d.values) * 100),
                   months_pos=int((mon > 0).sum()), months=int(len(mon)), avg_exposure=float(lv.mean()), t_trade=float(r.mean() / r.std(ddof=1) * np.sqrt(len(r))))
        out["years"][int(y)] = row
        print(f"  {y}  {row['days']:4d} {row['trades']:6d}  {row['avg_bp']:+8.2f} {row['win_pct']:5.1f}  {row['long_bp']:+8.2f}  {row['short_bp']:+8.2f}  {row['ret_pct']:+7.1f}  {row['sharpe']:6.2f}  "
              f"{row['maxdd_pct']:6.1f}  {row['months_pos']:2d}/{row['months']:<2d}    {row['avg_exposure']:.2f}")
    # leave one calendar year out
    print("\n=== leave one year out: Sharpe / CAGR of the period without that year (the year is removed from the series)")
    out["leave_one_year_out"] = {}
    for per in ("DESIGN", "VALID", "ALL"):
        d = C.split(dr, per)
        res = {}
        for y in sorted(set(d.index.year)):
            k = d[d.index.year != y]
            yrs = C.years_of(d.index) * len(k) / len(d)
            res[int(y)] = dict(sharpe=C.sharpe(k.values), cagr_pct=C.cagr(k.values, yrs) * 100)
        out["leave_one_year_out"][per] = res
        worst = min(res, key=lambda y: res[y]["sharpe"])
        print(f"  {per}: " + "  ".join(f"-{y}: {v['sharpe']:.2f}" for y, v in res.items()))
        print(f"      lowest without {worst}: Sharpe {res[worst]['sharpe']:.2f}, CAGR {res[worst]['cagr_pct']:.1f} %  (full period {C.sharpe(d.values):.2f})")
    # where the money is made (unlevered trade returns)
    print("\n=== where the profit is made (sum of the unlevered trade returns, ALL)")
    tot = tr["ret"].sum()
    out["breakdown"] = {}
    tr = tr.assign(entry=tr["entry_min"].map(lambda m: f"{m // 60:02d}:{m % 60:02d}"), side=tr["dir"].map({1: "long", -1: "short"}),
                   exit_kind=tr["reason"].map({3: "held to the flat time", 4: "trailing exit (band / average)", 5: "data ended"}),
                   held=np.where(tr["exit_min"] - tr["entry_min"] <= 30, "exit at the next mark (<= 30 min)", "held longer"))
    for col in ("side", "entry", "exit_kind", "held"):
        g = tr.groupby(col)["ret"].agg(["size", "mean", "sum"])
        out["breakdown"][col] = {str(k): dict(trades=int(v["size"]), avg_bp=float(v["mean"] * 1e4), share_pct=float(v["sum"] / tot * 100)) for k, v in g.iterrows()}
        print(f"  by {col}: " + "; ".join(f"{k}: {int(v['size'])} tr {v['mean'] * 1e4:+.2f} bp {v['sum'] / tot * 100:+.0f} %" for k, v in g.iterrows()))
    r = np.sort(tr["ret"].values)[::-1]
    k1 = int(np.ceil(0.01 * len(r)))
    out["breakdown"]["best_1pct_trades_share_pct"] = float(r[:k1].sum() / tot * 100)
    out["breakdown"]["best_5pct_trades_share_pct"] = float(r[:5 * k1].sum() / tot * 100)
    print(f"  best 1 % of the trades ({k1}) = {r[:k1].sum() / tot * 100:.0f} % of the profit; best 5 % = {r[:5 * k1].sum() / tot * 100:.0f} %; "
          f"median trade {np.median(r) * 1e4:+.2f} bp, mean {r.mean() * 1e4:+.2f} bp, skew {pd.Series(r).skew():.2f}")
    print("\nwritten:", C.save("dynstat_03_concentration.json", out))


if __name__ == "__main__":
    main()
