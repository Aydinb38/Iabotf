"""dynverif_exec 03 - spread statistics, hole test, calendar test (independent re-derivation) and extra probes
(10:00 entries, character of the feed by year, clock check of the 2013-2014 holed window).

    python3 tools/research/audit/dynverif_exec_03_more.py
"""
import time

import numpy as np
import pandas as pd

import dynverif_exec_engine as VE

t0 = time.time()
V = VE.Verif()
H = VE.Verif(model="hist")
base = V.run()
okr = np.flatnonzero(V.ok & V.in_all)
yr_day = V.pdays.year.values
yr_t = pd.DatetimeIndex(base["date"]).year.values
per = {k: ((base["date"] >= a) & (base["date"] < b)).values for k, (a, b) in VE.PERIODS.items()}
ret = base["ret"].values * 1e4


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan


# =====================================================================================================================
print("=== ITEM 3 - recorded spread at the open of the minute, bp of the price (verifier) ===")
so_bp = H.M["so"][:, :390] / H.M["o"][:, :390] * 1e4
sc_bp = H.M["sc"][:, :390] / H.M["c"][:, :390] * 1e4
fd = np.r_[base["d"].values, base["d"].values]; fk = np.r_[base["kin"].values, base["kout"].values]
fy = np.r_[yr_t, yr_t]
print("  year     session med / p90 / p99 (med at the close) | fills n med / p90 / p99 | ratio of the medians")
ymed = {}
for y in list(range(2013, 2024)) + [(2013, 2019), (2020, 2023)]:
    lo, hi = (y, y) if isinstance(y, int) else y
    rows = okr[(yr_day[okr] >= lo) & (yr_day[okr] <= hi)]
    s = so_bp[rows]; s = s[~np.isnan(s)]
    sc_ = sc_bp[rows]; sc_ = sc_[~np.isnan(sc_)]
    m = (fy >= lo) & (fy <= hi)
    x = so_bp[fd[m], fk[m]]
    if isinstance(y, int):
        ymed[y] = np.median(s)
    print(f"  {str(y):12} {np.median(s):6.3f} {np.quantile(s, .9):6.3f} {np.quantile(s, .99):6.3f} ({np.median(sc_):.3f}) | {len(x):5d} {np.median(x):6.3f} {np.quantile(x, .9):6.3f} {np.quantile(x, .99):7.3f} | {np.median(x) / np.median(s):.3f}")
rel = so_bp[okr] / np.array([ymed[y] for y in yr_day[okr]])[:, None]
cols = np.arange(390)
mk = np.isin(cols + 570, VE.MARKS)
other = (cols + 570 >= 600) & (cols + 570 < 959) & ~mk


def dist(x):
    x = x[~np.isnan(x)]
    return f"n {len(x):7d} mean {x.mean():.3f} median {np.median(x):.3f} p90 {np.quantile(x, .9):.3f} p99 {np.quantile(x, .99):.3f} share > 2x {100 * (x > 2).mean():.2f} %"


print("  ratio to the session median of the year, valid sessions 2013-2023")
print("    the 12 marks            :", dist(rel[:, mk]))
print("    other minutes 10:00-15:58:", dist(rel[:, other]))
for M in (570, 600, 630, 840, 959):
    print(f"    {M // 60:02d}:{M % 60:02d}                   :", dist(rel[:, M - 570]))
first_bd = pd.Series(okr).groupby(V.pdays[okr].year.values * 100 + V.pdays[okr].month.values).first().values
print("    10:00, first session of the month:", dist(so_bp[first_bd, 30] / np.array([ymed[y] for y in yr_day[first_bd]])))
mon = V.bar_day[V.sess_bar].astype("datetime64[M]")
g = pd.DataFrame({"m": mon, "z": H.raw["so"][V.sess_bar] <= 0, "bp": H.raw["so"][V.sess_bar] / H.raw["o"][V.sess_bar] * 1e4}).groupby("m").agg(n=("z", "size"), zero=("z", "mean"), med=("bp", "median"))
g = g[(g.index >= np.datetime64("2013-01")) & (g.index < np.datetime64("2014-07"))]
print("  session bars by month, 2013-01 .. 2014-06: bars / share with a zero recorded spread / median recorded spread bp")
print("   ", "; ".join(f"{str(i)[:7]} {int(r.n)} {r.zero:.2f} {r.med:.2f}" for i, r in g.iterrows()))
now_bp = V.M["so"][:, :390] / V.M["o"][:, :390] * 1e4
print("  spread the 'now' model charges at the open of the minute (median of the session bars, bp), target 0.5:")
print("   ", "  ".join(f"{y} {np.nanmedian(now_bp[okr[yr_day[okr] == y]]):.3f}" for y in range(2013, 2024)))
nowf = now_bp[fd, fk]
print(f"    at the fills of the paper trades: median {np.nanmedian(nowf[np.r_[per['DESIGN'], per['DESIGN']]]):.3f} (DESIGN), {np.nanmedian(nowf[np.r_[per['VALID'], per['VALID']]]):.3f} (VALID)")

# =====================================================================================================================
print("\n=== ITEM 6 - hole test repeated with the verifier's engine (rows removed from every day, everything recomputed) ===")
b15 = base[yr_t >= 2015]
print(f"  original file, 2015-2023: {len(b15)} trades, {b15['ret'].mean() * 1e4:+.2f} bp, sum {b15['ret'].sum() * 1e4:+.0f} bp")
for label, drop in (("14:15-14:29 and 15:00-15:04", [(855, 869), (900, 904)]), ("15:15-15:29", [(915, 929)]), ("15:00-15:04", [(900, 904)])):
    Vh = VE.Verif(drop=drop)
    t = Vh.run()
    t15 = t[pd.DatetimeIndex(t["date"]).year.values >= 2015]
    a, b = Vh.stats(t, "DESIGN"), Vh.stats(t, "VALID")
    print(f"  holes {label:28}: 2015-2023 {len(t15)} trades, {t15['ret'].mean() * 1e4:+.2f} bp, sum {t15['ret'].sum() * 1e4:+.0f} bp | DESIGN {a['n']} {a['bp']:.2f} {a['sharpe']:.2f} | VALID {b['n']} {b['bp']:.2f} {b['sharpe']:.2f}")

print("\n=== ITEM 8 - no exchange calendar (weekends only), verifier's engine ===")
Vn = VE.Verif(calendar=False)
t = Vn.run()
hol = set()
for y in range(2013, 2024):
    hol |= set(VE.nyse(y)[0])
is_h = np.array([pd.Timestamp(x).date() in hol for x in Vn.pdays])
print("  " + Vn.line("without the calendar", t))
print(f"  weekday holidays 2013-2023: {sum(1 for x in hol if x.weekday() < 5 and x.year >= 2013)}; of them valid sessions without the calendar: {int((Vn.ok & Vn.in_all & is_h).sum())}; "
      f"trades on those days: {int(is_h[t['d'].values].sum())}")
k0 = set(map(tuple, base[["date", "dir", "entry_min", "exit_min"]].astype({"date": "int64"}).values.tolist()))
k1 = set(map(tuple, t[["date", "dir", "entry_min", "exit_min"]].astype({"date": "int64"}).values.tolist()))
print(f"  trades only with the calendar {len(k0 - k1)}, only without {len(k1 - k0)}, common {len(k0 & k1)}")

# =====================================================================================================================
print("\n=== EXTRA 1 - the 10:00 entries (US macro releases) under worse fills ===")
late1 = V.run(delay=1); pess = V.run(pess=True); s05 = V.run(slip_bps=0.5)
assert all(len(x) == len(base) and (x["d"].values == base["d"].values).all() for x in (late1, pess, s05))
em = base["entry_min"].values
for name, m in per.items():
    tot = ret[m].sum()
    for label, q in (("entries at 10:00", em == 600), ("entries at 10:30-15:30", em != 600)):
        qq = q & m
        print(f"  {name:6} {label:22} n {qq.sum():4d}  paper {ret[qq].mean():+6.2f} bp (t {tstat(ret[qq]):+.1f}, {100 * ret[qq].sum() / tot:4.1f} % of the period's summed returns) | "
              f"0.5 bp slippage {s05['ret'].values[qq].mean() * 1e4:+6.2f} | M+1 {late1['ret'].values[qq].mean() * 1e4:+6.2f} | quarter-of-range {pess['ret'].values[qq].mean() * 1e4:+6.2f}")

# =====================================================================================================================
print("\n=== EXTRA 2 - character of the feed by year (valid sessions, consecutive minute bars 09:30-15:59) ===")
c = V.M["c"][:, :390]; o = V.M["o"][:, :390]
print("  year  bars/session  mean |1-min return| bp  lag-1 autocorrelation of the 1-min returns  open == previous close %")
for y in range(2013, 2024):
    rows = okr[yr_day[okr] == y]
    r = c[rows][:, 1:] / c[rows][:, :-1] - 1
    a, b = r[:, :-1], r[:, 1:]
    mm = ~np.isnan(a) & ~np.isnan(b)
    eqo = (o[rows][:, 1:] == c[rows][:, :-1])[~np.isnan(o[rows][:, 1:]) & ~np.isnan(c[rows][:, :-1])]
    print(f"  {y}  {np.mean((~np.isnan(c[rows])).sum(axis=1)):6.1f}  {np.nanmean(np.abs(r)) * 1e4:6.3f}  {np.corrcoef(a[mm], b[mm])[0, 1]:+.4f}  {100 * eqo.mean():5.1f}")

print("\n=== EXTRA 3 - 2013-2014 by month: sessions, recorded spread, lag-1 autocorrelation, trades ===")
tm = pd.DatetimeIndex(base["date"]).to_period("M")
dm_ = V.pdays.to_period("M")
print("  month    sessions  bars/session  recorded spread med bp  autocorr  trades  mean bp  sum bp")
for p in pd.period_range("2013-01", "2014-12", freq="M"):
    rows = okr[dm_[okr] == p]
    if len(rows) == 0:
        print(f"  {p}   0")
        continue
    r = c[rows][:, 1:] / c[rows][:, :-1] - 1
    a, b = r[:, :-1], r[:, 1:]
    mm = ~np.isnan(a) & ~np.isnan(b)
    q = (tm == p)
    sp_ = so_bp[rows]; sp_ = sp_[~np.isnan(sp_)]
    print(f"  {p}  {len(rows):3d}  {np.mean((~np.isnan(c[rows])).sum(axis=1)):6.1f}  {np.median(sp_):6.2f}  {np.corrcoef(a[mm], b[mm])[0, 1]:+.3f}  {int(q.sum()):3d}  {ret[q].mean() if q.any() else 0:+7.2f}  {ret[q].sum():+8.0f}")

print("\n=== EXTRA 4 - clock check: where is the burst of the cash open in the holed window? (mean |close/open - 1| of the minute bar, bp) ===")
ab = np.abs(V.raw["c"] / V.raw["o"] - 1) * 1e4
for label, a_, b_ in (("2013-11-04 .. 2014-03-07 (winter holes 14:15 / 15:00)", "2013-11-04", "2014-03-08"),
                      ("2013-09-09 .. 2013-11-01 (summer hole 15:15)", "2013-09-09", "2013-11-02"),
                      ("2014-03-10 .. 2014-05-09 (summer hole 15:15)", "2014-03-10", "2014-05-10"),
                      ("2015-11-02 .. 2016-03-11 (winter, control)", "2015-11-02", "2016-03-12"),
                      ("2015-03-09 .. 2015-10-30 (summer, control)", "2015-03-09", "2015-10-31")):
    w = (V.bar_day >= np.datetime64(a_)) & (V.bar_day < np.datetime64(b_))
    prof = pd.Series(ab[w]).groupby(V.mod[w]).mean()
    cnt = pd.Series(ab[w]).groupby(V.mod[w]).size()
    top = prof[cnt > 0.5 * cnt.max()].nlargest(3)
    pick = [509, 510, 511, 569, 570, 571, 599, 600, 629, 630, 631, 959, 960]
    print(f"  {label}: largest minutes " + ", ".join(f"{int(k) // 60:02d}:{int(k) % 60:02d} {v:.1f}" for k, v in top.items())
          + " | " + " ".join(f"{k // 60:02d}:{k % 60:02d}={prof.get(k, np.nan):.1f}" for k in pick))
    missing = [k for k in range(570, 960) if cnt.get(k, 0) < 0.5 * cnt.max()]
    print(f"      session minutes present on fewer than half of the days: {len(missing)}" + (f" ({missing[0] // 60:02d}:{missing[0] % 60:02d} .. {missing[-1] // 60:02d}:{missing[-1] % 60:02d})" if missing else ""))
print(f"\n{time.time() - t0:.0f} s")
