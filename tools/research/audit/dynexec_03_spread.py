"""dynexec 03 - the spread actually paid.

A. recorded spread (no rescaling) at the execution bars of the paper strategy against the median of the session, by year;
B. are the half-hour marks more expensive than the other minutes?  (all sessions, spread divided by the session median
   of its year so that the years can be pooled);
C. performance when the spread of the execution bar is replaced by the maximum spread of the 5 minutes around it.

    python3 tools/research/audit/dynexec_03_spread.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E

raw = E.load_raw()
ctx = E.Ctx(raw=raw)                              # 'now' costs
hist = E.Ctx(model="hist", raw=raw)               # recorded spreads
base = ctx.run()
bh = hist.run()
assert (bh[["day_idx", "in_idx", "out_idx"]].values == base[["day_idx", "in_idx", "out_idx"]].values).all()   # same trades

v = hist.view()
year_bar = (hist.dn.bar_day[hist.sel()].astype("datetime64[Y]").astype(int) + 1970)
day_bar = np.repeat(np.arange(hist.nd), v["i1"] - v["i0"])
in_sess = (hist.S.ok & hist.mask_all)[day_bar]
so_bp = v["so"] / v["o"] * 1e4
sc_bp = v["sc"] / v["c"] * 1e4
mx_bp = np.maximum(np.maximum(v["so"], v["sh"]), np.maximum(v["sl"], v["sc"])) / v["o"] * 1e4

# ---- A
print("A. recorded spread at the open of the minute, basis points of the price - session against execution bars")
is_long = bh["dir"].values == 1
buy_idx = np.where(is_long, bh["in_idx"].values, bh["out_idx"].values)       # the fill that pays the spread
sell_idx = np.where(is_long, bh["out_idx"].values, bh["in_idx"].values)
paid = np.where(bh["reason"].values == 5, np.where(is_long, so_bp[buy_idx], sc_bp[buy_idx]), so_bp[buy_idx])
rows = []
ty = pd.DatetimeIndex(bh["date"]).year.values
for y in list(range(2013, 2024)) + ["2013-19", "2020-23"]:
    if isinstance(y, int):
        mb = in_sess & (year_bar == y); mt = ty == y
    else:
        lo, hi = (2013, 2019) if y == "2013-19" else (2020, 2023)
        mb = in_sess & (year_bar >= lo) & (year_bar <= hi); mt = (ty >= lo) & (ty <= hi)
    s = so_bp[mb]
    allx = np.r_[so_bp[bh["in_idx"].values[mt]], so_bp[bh["out_idx"].values[mt]]]
    p = paid[mt]
    rows.append(dict(year=y, sess_med=np.median(s), sess_mean=s.mean(), sess_p90=np.quantile(s, 0.9), sess_p99=np.quantile(s, 0.99),
                     sess_med_close=np.median(sc_bp[mb]), fills=len(allx), ex_med=np.median(allx), ex_mean=allx.mean(),
                     ex_p90=np.quantile(allx, 0.9), ex_p99=np.quantile(allx, 0.99), ex_max=allx.max(),
                     buys=len(p), paid_med=np.median(p), paid_mean=p.mean(), paid_p90=np.quantile(p, 0.9), paid_p99=np.quantile(p, 0.99),
                     ratio_med=np.median(allx) / np.median(s), ratio_mean_paid=p.mean() / np.median(s)))
A = pd.DataFrame(rows).set_index("year")
with pd.option_context("display.width", 260, "display.max_columns", 40):
    print(A.round(3).to_string())
print("  sess_* = every minute 09:30-15:59 of the sessions; ex_* = bars of all fills (entries + exits); paid_* = the buy fill")
print("  of each trade (the only one that pays the spread: entry of a long, exit of a short)")

# ---- B
print("\nB. spread at the open of minute m divided by the session median of its year, all sessions 2013-2023")
ymed = pd.Series(so_bp[in_sess]).groupby(year_bar[in_sess]).median()
rel = so_bp / pd.Series(year_bar).map(ymed).values
relmx = mx_bp / pd.Series(year_bar).map(ymed).values
mod = v["mod"]
marks = list(range(600, 960, 30))


def line(label, m):
    x = rel[m]; z = relmx[m]
    return dict(minutes=label, n=int(m.sum()), mean=x.mean(), median=np.median(x), p90=np.quantile(x, 0.9), p99=np.quantile(x, 0.99),
                share_gt2x=100 * (x > 2).mean(), mean_max_in_minute=z.mean(), p99_max_in_minute=np.quantile(z, 0.99))


rows = [line("all session minutes", in_sess),
        line("all 12 marks 10:00..15:30", in_sess & np.isin(mod, marks)),
        line("minute before a mark (M-1)", in_sess & np.isin(mod, [m - 1 for m in marks])),
        line("minutes M+1, M+2", in_sess & np.isin(mod, [m + 1 for m in marks] + [m + 2 for m in marks])),
        line("not a mark, 10:00-15:58", in_sess & (mod >= 600) & (mod < 959) & ~np.isin(mod, marks))]
for m in [570, 571, 575] + marks + [958, 959]:
    rows.append(line(f"{m // 60:02d}:{m % 60:02d}", in_sess & (mod == m)))
B = pd.DataFrame(rows).set_index("minutes")
with pd.option_context("display.width", 260, "display.max_columns", 40):
    print(B.round(3).to_string())

# 10:00 against 10:30 by period, and the first business day of the month (ISM manufacturing at 10:00) as a news proxy
print("\n   10:00 in detail (ratio to the session median of the year)")
dts = pd.DatetimeIndex(hist.dn.days.astype("datetime64[ns]"))
sess_days = np.flatnonzero(hist.S.ok & hist.mask_all)
first_bd = np.zeros(hist.nd, bool)
ym = pd.Series(sess_days, index=[(dts[d].year, dts[d].month) for d in sess_days])
first_bd[ym.groupby(level=0).first().values] = True
for label, dm in (("2013-2019", hist.masks["DESIGN"]), ("2020-2023", hist.masks["VALID"])):
    for mm in (600, 630, 601):
        m = in_sess & (mod == mm) & dm[day_bar]
        x = rel[m]
        print(f"   {label} {mm // 60:02d}:{mm % 60:02d}: n {m.sum()}, mean {x.mean():.3f}, median {np.median(x):.3f}, p90 {np.quantile(x, 0.9):.3f}, p99 {np.quantile(x, 0.99):.3f}, max {x.max():.1f}")
m = in_sess & (mod == 600) & first_bd[day_bar]
x = rel[m]
print(f"   10:00 on the first session of the month (ISM day): n {m.sum()}, mean {x.mean():.3f}, median {np.median(x):.3f}, p90 {np.quantile(x, 0.9):.3f}, p99 {np.quantile(x, 0.99):.3f}")
m = in_sess & (mod == 600) & ~first_bd[day_bar]
x = rel[m]
print(f"   10:00 on the other sessions                      : n {m.sum()}, mean {x.mean():.3f}, median {np.median(x):.3f}, p90 {np.quantile(x, 0.9):.3f}, p99 {np.quantile(x, 0.99):.3f}")

# after the cash close (for the late session close of dynexec_01): spread at 16:00 / 16:01
v5 = hist.view(E.VIEW_END)
day5 = np.repeat(np.arange(hist.nd), v5["i1"] - v5["i0"])
yb5 = hist.dn.bar_day[hist.sel(E.VIEW_END)].astype("datetime64[Y]").astype(int) + 1970
rel5 = v5["so"] / v5["o"] * 1e4 / pd.Series(yb5).map(ymed).values
ins5 = (hist.S.ok & hist.mask_all)[day5] & (hist.dn.flatcap[day5] > 900)
for mm in (958, 959, 960, 961, 962):
    m = ins5 & (v5["mod"] == mm)
    x = rel5[m]
    print(f"   {mm // 60:02d}:{mm % 60:02d}: n {m.sum()}, mean ratio {x.mean():.3f}, median {np.median(x):.3f}, p90 {np.quantile(x, 0.9):.3f}, p99 {np.quantile(x, 0.99):.3f}")

# ---- C
print("\nC. performance with the spread of the fill bar replaced by the maximum of the 5 minutes m-2 .. m+2")
rows = [ctx.row("now 0.5 bp: spread at the open of the fill bar (baseline)", base)]
t1 = ctx.run(spread="max5o"); t2 = ctx.run(spread="max5")
rows.append(ctx.row("now 0.5 bp: max of the 5 open spreads", t1))
rows.append(ctx.row("now 0.5 bp: max of open/high/low/close spreads of the 5 minutes", t2))
h1 = hist.run(spread="max5o"); h2 = hist.run(spread="max5")
rows.append(hist.row("recorded spreads: spread at the open of the fill bar", bh))
rows.append(hist.row("recorded spreads: max of the 5 open spreads", h1))
rows.append(hist.row("recorded spreads: max of open/high/low/close spreads of the 5 minutes", h2))
print(E.table(rows))
zero = E.Ctx(model="zero", raw=raw).run()
print("\n   cost of the spread per trade (gross return of the trade minus net return), bp, mean by period")
for label, tr in (("now: open spread", base), ("now: max of 5 open spreads", t1), ("now: max of all spreads of 5 minutes", t2),
                  ("recorded: open spread", bh), ("recorded: max of 5 open spreads", h1), ("recorded: max of all spreads of 5 min", h2)):
    c = (zero["ret"].values - tr["ret"].values) * 1e4
    out = []
    for name, (a, b) in E.PERIODS.items():
        m = ((tr["date"] >= a) & (tr["date"] < b)).values
        out.append(f"{name} {c[m].mean():.3f}")
    print(f"   {label:40}: " + ", ".join(out))
print("   gross (no spread at all):", {k: round(E.Ctx(model='zero', raw=raw).measure(zero, k)['bp'], 2) for k in E.PERIODS})

# ---- D. what the yearly rescaling of the 'now' model does when the recorded spread of a year is not homogeneous
print("\nD. recorded spread by month where it is abnormal, and the spread the 'now' model charges there")
mon = hist.dn.bar_day[hist.sel()].astype("datetime64[M]")
vn = ctx.view()
now_bp = vn["so"] / vn["o"] * 1e4
g = pd.DataFrame({"month": mon[in_sess], "rec": so_bp[in_sess], "now": now_bp[in_sess], "zero": v["so"][in_sess] <= 0}).groupby("month").agg(
    bars=("rec", "size"), zero_share=("zero", "mean"), recorded_median_bp=("rec", "median"), now_median_bp=("now", "median"), now_mean_bp=("now", "mean"))
bad = g[(g["now_median_bp"] < 0.25) | (g["now_median_bp"] > 0.75)]
print(bad.round(3).to_string())
all_months = pd.period_range("2013-01", "2023-12", freq="M")
have = set(pd.PeriodIndex(g.index.astype("datetime64[ns]"), freq="M"))
print("   months of 2013-2023 without a single session bar:", [str(m) for m in all_months if m not in have])
tm = pd.DatetimeIndex(base["date"]).to_period("M")
cost = (zero["ret"].values - base["ret"].values) * 1e4
free = cost < 0.05
print(f"   trades of the 'now' run that pay less than 0.05 bp of spread: {int(free.sum())} of {len(base)} "
      f"({dict(pd.Series(tm[free].astype(str)).str[:4].value_counts().sort_index())})")
yc = pd.DataFrame({"y": pd.DatetimeIndex(base['date']).year, "c": cost}).groupby("y")["c"].agg(["mean", "median", "min", "max"]).round(3)
print("   spread cost per trade of the 'now' run by year, bp:")
print(yc.T.to_string())

# robustness: the same 0.5 bp charged on every buy, whatever was recorded; and a broker twice as expensive
flat = ctx.run(spread=0.5e-4 * vn["o"])
rows = [ctx.row("now 0.5 bp (yearly rescaling of the recorded spread)", base),
        ctx.row("constant 0.5 bp of the price on every buy", flat)]
c10 = E.Ctx(target_bps=1.0, raw=raw)
rows.append(c10.row("now model with 1.0 bp (2023 recorded level)", c10.run()))
c15 = E.Ctx(target_bps=1.5, raw=raw)
rows.append(c15.row("now model with 1.5 bp", c15.run()))
print(E.table(rows))

# ---- E. the fills themselves, by minute of the fill: spread relative to the session median of the year, and the trades by entry mark
print("\nE. recorded spread at the fills of the paper trades, by minute of the fill (ratio to the session median of the year)")
fi = np.r_[bh["in_idx"].values, bh["out_idx"].values]
fm = v["mod"][fi]
fr = rel[fi]
rowsE = []
for mm in marks + [959]:
    x = fr[fm == mm]
    if len(x):
        rowsE.append(dict(minute=f"{mm // 60:02d}:{mm % 60:02d}", fills=len(x), mean=x.mean(), median=np.median(x), p90=np.quantile(x, 0.9), p99=np.quantile(x, 0.99), max=x.max()))
x = fr[~np.isin(fm, marks + [959])]
rowsE.append(dict(minute="other", fills=len(x), mean=x.mean() if len(x) else np.nan, median=np.median(x) if len(x) else np.nan,
                  p90=np.quantile(x, 0.9) if len(x) else np.nan, p99=np.quantile(x, 0.99) if len(x) else np.nan, max=x.max() if len(x) else np.nan))
print(pd.DataFrame(rowsE).set_index("minute").round(3).to_string())

print("\n   paper trades by entry mark ('now' costs): number and mean bp per trade")
em = base["entry_min"].values
out = []
for mm in marks:
    r = {"entry": f"{mm // 60:02d}:{mm % 60:02d}"}
    for name, (a, b) in E.PERIODS.items():
        m = ((base["date"] >= a) & (base["date"] < b)).values & (em == mm)
        r[f"{name}_n"] = int(m.sum()); r[f"{name}_bp"] = round(float(base["ret"].values[m].mean() * 1e4), 2) if m.any() else np.nan
        r[f"{name}_t"] = round(float(base["ret"].values[m].mean() / base["ret"].values[m].std(ddof=1) * np.sqrt(m.sum())), 2) if m.sum() > 2 else np.nan
    out.append(r)
print(pd.DataFrame(out).set_index("entry").to_string())
