"""dynexec 07 - the worst and best days of the paper strategy, 2013-2023 ('now' costs).

Daily result = sum of the trade returns of the day; in units of sigma_d (standard deviation of the 14 previous daily
returns, known before the session) and in % of the equity at the exposure min(4, 2 % / sigma_d).

    python3 tools/research/audit/dynexec_07_days.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E
import oprdyn as Dn

ctx = E.Ctx()
base = ctx.oprdyn()
S = ctx.S
ok = S.ok & ctx.mask_all
nd = ctx.nd
s = np.zeros(nd); n = np.zeros(nd, int)
np.add.at(s, base["day_idx"].values, base["ret"].values)
np.add.at(n, base["day_idx"].values, 1)
dr_engine = Dn.daily_returns(base, S, "vol", days_mask=ctx.mask_all, target=0.02, max_lev=4.0)
T = pd.DataFrame({"date": ctx.days[ok], "trades": n[ok], "sum_bp": s[ok] * 1e4, "sigma_pct": ctx.dvol[ok] * 100, "exposure": ctx.lev[ok],
                  "ret_sig": s[ok] / ctx.dvol[ok], "ret_pct": s[ok] * ctx.lev[ok] * 100}).reset_index(drop=True)
assert np.allclose(T["ret_pct"].values / 100, dr_engine.values)             # same series as oprdyn.daily_returns
print(f"sessions 2013-2023: {len(T)}, with at least one trade: {(T['trades'] > 0).sum()}; exposure: mean {T['exposure'].mean():.2f}, "
      f"capped at 4 on {100 * (T['exposure'] >= 4 - 1e-12).mean():.1f} % of the sessions, min {T['exposure'].min():.2f}")
print(f"sigma_d: median {T['sigma_pct'].median():.2f} %, min {T['sigma_pct'].min():.2f} %, max {T['sigma_pct'].max():.2f} %")


def trades_of(date):
    t = base[base["date"] == date]
    return " | ".join(f"{'L' if r.dir == 1 else 'S'} {r.entry_min // 60:02d}:{r.entry_min % 60:02d}-{r.exit_min // 60:02d}:{r.exit_min % 60:02d} {r.ret * 1e4:+.0f}bp" for r in t.itertuples())


def show(df):
    out = df.copy()
    out["date"] = out["date"].dt.date
    out["detail"] = [trades_of(pd.Timestamp(x)) for x in out["date"]]
    with pd.option_context("display.width", 250, "display.max_colwidth", 120):
        print(out.round({"sum_bp": 1, "sigma_pct": 2, "exposure": 2, "ret_sig": 2, "ret_pct": 2}).to_string(index=False))


for name, m in (("2013-2023", T["date"] >= "2013-01-01"), ("DESIGN 2013-2019", T["date"] < "2020-01-01"), ("VALID 2020-2023", T["date"] >= "2020-01-01")):
    t = T[m]
    a = t.loc[t["ret_pct"].idxmin()]; b = t.loc[t["ret_pct"].idxmax()]
    c = t.loc[t["ret_sig"].idxmin()]; e = t.loc[t["ret_sig"].idxmax()]
    print(f"\n{name}:")
    print(f"  largest loss in %      : {a['ret_pct']:+.2f} % on {a['date'].date()} ({a['ret_sig']:+.2f} sigma_d, exposure {a['exposure']:.2f}, sigma_d {a['sigma_pct']:.2f} %)")
    print(f"  largest loss in sigma_d: {c['ret_sig']:+.2f} sigma_d on {c['date'].date()} ({c['ret_pct']:+.2f} %, exposure {c['exposure']:.2f}, sigma_d {c['sigma_pct']:.2f} %)")
    print(f"  largest gain in %      : {b['ret_pct']:+.2f} % on {b['date'].date()} ({b['ret_sig']:+.2f} sigma_d, exposure {b['exposure']:.2f}, sigma_d {b['sigma_pct']:.2f} %)")
    print(f"  largest gain in sigma_d: {e['ret_sig']:+.2f} sigma_d on {e['date'].date()} ({e['ret_pct']:+.2f} %, exposure {e['exposure']:.2f}, sigma_d {e['sigma_pct']:.2f} %)")
    x = t["ret_pct"]
    print(f"  daily return %: p0.1 {x.quantile(0.001):+.2f}, p1 {x.quantile(0.01):+.2f}, p5 {x.quantile(0.05):+.2f}, median {x.median():+.2f}, p95 {x.quantile(0.95):+.2f}, p99 {x.quantile(0.99):+.2f}; "
          f"days worse than -2 %: {(x < -2).sum()}, worse than -3 %: {(x < -3).sum()}, worse than -4 %: {(x < -4).sum()}; days better than +4 %: {(x > 4).sum()}")
    tt = t[t["trades"] > 0]
    print(f"  days with trades: {len(tt)}, losing {100 * (tt['ret_pct'] < 0).mean():.1f} %, mean loss {tt.loc[tt['ret_pct'] < 0, 'ret_pct'].mean():+.2f} %, mean gain {tt.loc[tt['ret_pct'] > 0, 'ret_pct'].mean():+.2f} %")

print("\nThe 10 worst days in % of the equity (2013-2023)")
show(T.nsmallest(10, "ret_pct"))
print("\nThe 10 worst days in units of sigma_d (2013-2023)")
show(T.nsmallest(10, "ret_sig"))
print("\nThe 10 best days in % of the equity (2013-2023)")
show(T.nlargest(10, "ret_pct"))

# worst runs
eq = (1 + T.set_index("date")["ret_pct"] / 100).cumprod()
dd = 1 - eq / eq.cummax()
print(f"\nmax drawdown of the compounded curve 2013-2023: {dd.max() * 100:.1f} % (trough {dd.idxmax().date()}); longest losing streak of trading days: ", end="")
tt = T[T["trades"] > 0]
streak = 0; best = 0; worst_sum = 0.0; cur = 0.0
for r in tt["ret_pct"].values:
    if r < 0:
        streak += 1; cur += r
        if streak > best:
            best = streak; worst_sum = cur
    else:
        streak = 0; cur = 0.0
print(f"{best} days ({worst_sum:+.1f} % summed)")
w5 = T.set_index("date")["ret_pct"].rolling(5).sum()
print(f"worst 5-session sum: {w5.min():+.2f} % (ending {w5.idxmin().date()}); worst calendar month: "
      f"{((1 + T.set_index('date')['ret_pct'] / 100).groupby([T['date'].dt.year.values, T['date'].dt.month.values]).prod() - 1).min() * 100:+.2f} %")

# the same worst days with a protective stop
print("\nWorst day (in %) with a protective stop at K x sigma_d (oprdyn stop_dist, fills at the stop level)")
for K in (0.5, 1.0, 2.0):
    t = ctx.oprdyn(stop_dist=K * ctx.dvol * S.O)
    dr = Dn.daily_returns(t, S, "vol", days_mask=ctx.mask_all, target=0.02, max_lev=4.0) * 100
    sig = pd.Series(ctx.dvol[ok], index=dr.index); lev = pd.Series(ctx.lev[ok], index=dr.index)
    rs = dr / 100 / lev / sig
    print(f"  K={K}: worst day {dr.min():+.2f} % on {dr.idxmin().date()} ({rs[dr.idxmin()]:+.2f} sigma_d); worst in sigma_d {rs.min():+.2f} on {rs.idxmin().date()}; "
          f"days worse than -2 %: {(dr < -2).sum()}, worse than -3 %: {(dr < -3).sum()}; best day {dr.max():+.2f} %")

# a cap on the number of entries per day (oprdyn max_trades): does it bound the bad days?
print("\nEntries per day capped (oprdyn max_trades) - the worst days are days with 3 to 5 losing trades")
rows = []
for mt in (99, 3, 2, 1):
    t = ctx.oprdyn(max_trades=mt)
    dr = Dn.daily_returns(t, S, "vol", days_mask=ctx.mask_all, target=0.02, max_lev=4.0) * 100
    r = ctx.row(f"max {mt} entries per day" if mt < 99 else "no cap (paper)", t)
    r["worst_day_pct"] = round(float(dr.min()), 2); r["worst_day"] = str(dr.idxmin().date()); r["days_lt_-3pct"] = int((dr < -3).sum())
    rows.append(r)
print(E.table(rows, extra=["worst_day_pct", "worst_day", "days_lt_-3pct"]))
print("   trades per day with trades:", base.groupby("date").size().value_counts().sort_index().to_dict())

# the minute of the emergency rate cut of 2020-03-03 (10:00 New York): what the engine did
print("\n2020-03-03 (Federal Reserve emergency cut announced at 10:00): trades of the paper run")
t = base[base["date"] == "2020-03-03"]
v = ctx.view()
di = int(np.flatnonzero(ctx.days == pd.Timestamp("2020-03-03"))[0])
for r in t.itertuples():
    print(f"   {'long' if r.dir == 1 else 'short'} entry {r.entry_min // 60:02d}:{r.entry_min % 60:02d} at {r.fill:.2f}, exit {r.exit_min // 60:02d}:{r.exit_min % 60:02d} at {r.exit:.2f}, "
          f"reason {r.reason}, {r.ret * 1e4:+.1f} bp, adverse excursion {r.mae * 1e4:.0f} bp; sigma_d {ctx.dvol[di] * 100:.2f} %, exposure {ctx.lev[di]:.2f}, "
          f"day {T.loc[T['date'] == '2020-03-03', 'ret_pct'].iloc[0]:+.2f} %")
a, b = v["i0"][di], v["i1"][di]
for i in range(a, b):
    if 598 <= v["mod"][i] <= 602:
        print(f"   bar {v['mod'][i] // 60:02d}:{v['mod'][i] % 60:02d}  o {v['o'][i]:.2f} h {v['h'][i]:.2f} l {v['l'][i]:.2f} c {v['c'][i]:.2f}  range {(v['h'][i] - v['l'][i]) / v['o'][i] * 1e4:.0f} bp")

# ---- intraday low of the day: realised result of the earlier trades of the day + worst adverse excursion of the open trade
# (oprdyn's 'mae' column: bid lows for a long, ask highs for a short), at the exposure of the day. A daily loss limit that
# watches the equity (the EA has one) sees this number, not the end-of-day result.
print("\nIntraday low of the day (earlier trades of the day + adverse excursion of the open trade), % of the equity at the exposure of the day")
b = base.sort_values(["day_idx", "in_idx"]).reset_index(drop=True)
prev = b.groupby("day_idx")["ret"].cumsum() - b["ret"]                 # realised before this trade
low_trade = prev - b["mae"].clip(lower=0.0)
low_day = np.zeros(nd)
np.minimum.at(low_day, b["day_idx"].values, low_trade.values)
T["low_pct"] = (np.minimum(low_day, 0.0) * ctx.lev * 100)[ok]
for name, m in (("2013-2023", T["date"] >= "2013-01-01"), ("DESIGN 2013-2019", T["date"] < "2020-01-01"), ("VALID 2020-2023", T["date"] >= "2020-01-01")):
    t = T[m]
    w = t.loc[t["low_pct"].idxmin()]
    print(f"  {name:17}: worst intraday low {w['low_pct']:+.2f} % on {w['date'].date()} (day ended {w['ret_pct']:+.2f} %); days with a low under -3 %: {(t['low_pct'] < -3).sum()}, "
          f"under -4 %: {(t['low_pct'] < -4).sum()}, under -5 %: {(t['low_pct'] < -5).sum()}, under -6 %: {(t['low_pct'] < -6).sum()}")
w5 = T.nsmallest(5, "low_pct")[["date", "trades", "sigma_pct", "exposure", "low_pct", "ret_pct"]].copy()
w5["date"] = w5["date"].dt.date
print(w5.round(2).to_string(index=False))
hit = T[T["low_pct"] < -6]
print(f"  days whose low passes -6 % (default daily loss limit of the EA's balanced profile, 3 x the 2 % target): {len(hit)}; "
      f"their end-of-day results: {[round(float(x), 2) for x in hit['ret_pct']]}")
