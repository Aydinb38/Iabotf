"""dynverif_exec 02 - independent re-derivation of the auditor's detailed numbers and adversarial probes.

    python3 tools/research/audit/dynverif_exec_02_probes.py
"""
import time

import numpy as np
import pandas as pd

import dynverif_exec_engine as VE

t0 = time.time()
V = VE.Verif()
base = V.run()
o, h, l, c = V.M["o"], V.M["h"], V.M["l"], V.M["c"]
per = {k: ((base["date"] >= a) & (base["date"] < b)).values for k, (a, b) in VE.PERIODS.items()}
print("years whose session median of spread/close is zero (the 'now' rescaling is undefined there):",
      [int(y) for y, v in V.year_med_close_bp.items() if not v > 0.05])


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan


# =====================================================================================================================
print("\n=== ITEM 1 - late fills (verifier's engine) ===")
late = {k: V.run(delay=k) for k in (1, 2)}
for k, t in late.items():
    assert len(t) == len(base) and (t["d"].values == base["d"].values).all() and (t["dir"].values == base["dir"].values).all()
    f0 = base["fill"].values; dr = base["dir"].values
    e = dr * (t["fill"].values - f0) / f0 * 1e4
    x = -dr * (t["exit"].values - base["exit"].values) / f0 * 1e4
    trail = base["reason"].values == 4
    tot = (base["ret"].values - t["ret"].values) * 1e4
    for name, m in per.items():
        print(f"  M+{k} {name:6}: entries {e[m].mean():+.3f}  trailing exits {(x[m] * trail[m]).sum() / m.sum():+.3f}  total {tot[m].mean():+.3f} bp per trade (paired t {tstat(tot[m]):.2f})")
    print(f"  M+{k} pooled: {tot.mean():+.3f} bp per trade (paired t {tstat(tot):.2f})")
k = 1
e1 = base["dir"].values * (late[1]["fill"].values - base["fill"].values) / base["fill"].values * 1e4
yr = pd.DatetimeIndex(base["date"]).year.values
print("  cost of the one-minute-late ENTRY by era and direction (bp per entry, + = late is worse; t in brackets)")
for lo, hi in ((2013, 2015), (2016, 2019), (2020, 2023)):
    m = (yr >= lo) & (yr <= hi)
    out = []
    for dname, dm in (("long", base["dir"].values == 1), ("short", base["dir"].values == -1), ("both", np.ones(len(base), bool))):
        x = e1[m & dm]
        out.append(f"{dname} n {len(x)} {x.mean():+.2f} ({tstat(x):+.1f})")
    print(f"    {lo}-{hi}: " + " | ".join(out))
print("  by year (mean bp per trade): base / M+1 / M+2 (session close on time)")
for y in range(2013, 2024):
    m = yr == y
    print(f"    {y}: {base['ret'].values[m].mean() * 1e4:6.2f} {late[1]['ret'].values[m].mean() * 1e4:6.2f} {late[2]['ret'].values[m].mean() * 1e4:6.2f}  n {m.sum()}")
# positions held to 15:59: path 15:59 -> 16:00 -> 16:01
held = base[(base["reason"] == 3) & (base["exit_min"] == 959)]
for name, (a, b) in VE.PERIODS.items():
    hh = held[(held["date"] >= a) & (held["date"] < b)]
    d_, s_ = hh["d"].values, hh["dir"].values
    out = []
    for m0, m1 in ((959, 960), (960, 961)):
        p0, p1 = o[d_, m0 - 570], o[d_, m1 - 570]
        okk = ~np.isnan(p0) & ~np.isnan(p1)
        mv = s_[okk] * (p1[okk] / p0[okk] - 1) * 1e4
        out.append(f"{m0 // 60}:{m0 % 60:02d}->{m1 // 60}:{m1 % 60:02d} {mv.mean():+.2f} bp (n {okk.sum()}, t {tstat(mv):+.1f})")
    print(f"  held to the close, {name}: " + " | ".join(out))

# =====================================================================================================================
print("\n=== ITEM 4 - is 'the profit sits where real fills are worst' supported? ===")
d_, kin, dr = base["d"].values, base["kin"].values, base["dir"].values
long_ = dr == 1
oin = o[d_, kin]
adv = np.where(long_, h[d_, kin] - oin, oin - l[d_, kin]) / oin * 1e4          # the entry minute runs away from the fill
agn = np.where(long_, oin - l[d_, kin], h[d_, kin] - oin) / oin * 1e4          # the entry minute goes against the position
ret = base["ret"].values * 1e4
f1 = late[1]["fill"].values
ret_from_m1 = dr * (base["exit"].values - f1) / f1 * 1e4                        # same trade entered one minute later
first_min = ret - ret_from_m1                                                   # what the first minute contributed
rng_prev = np.array([np.nanmean((h[a, b - 5:b] - l[a, b - 5:b]) / o[a, b - 5:b]) * 1e4 for a, b in zip(d_, kin)])  # known before the entry
for name, m in per.items():
    print(f"  {name}:")
    for label, g in (("entry minute runs away from the fill by > 3 bp", adv > 3.0), ("... by <= 3 bp", adv <= 3.0),
                     ("entry minute goes AGAINST the position by > 3 bp", agn > 3.0), ("... by <= 3 bp", agn <= 3.0),
                     ("range of the 5 minutes BEFORE the entry above its median", rng_prev > np.nanmedian(rng_prev[m])),
                     ("... below", rng_prev <= np.nanmedian(rng_prev[m]))):
        q = g & m
        print(f"    {label:58} n {q.sum():4d} ({100 * q.sum() / m.sum():4.1f} %)  trade {ret[q].mean():+6.2f} bp | of which first minute {first_min[q].mean():+6.2f} | "
              f"same trade entered at M+1 {ret_from_m1[q].mean():+6.2f} (t {tstat(ret_from_m1[q]):+.1f})")
    q = m
    cc = np.corrcoef(adv[q], ret_from_m1[q])[0, 1]
    print(f"    correlation between the adverse range of the entry minute and the P&L AFTER that minute: {cc:+.3f}; with the trade P&L: {np.corrcoef(adv[q], ret[q])[0, 1]:+.3f}; "
          f"with the range of the 5 minutes before: {np.corrcoef(adv[q], rng_prev[q])[0, 1]:+.3f}")
    print(f"    quarter-of-range entry cost {0.25 * adv[q].mean():.3f} bp per entry, whole first minute in the trade direction {first_min[q].mean():+.3f} bp per entry")

# exposure-weighted break-even slippage (what cancels the ACCOUNT's return, not the unweighted mean trade)
print("\n  break-even slippage per fill: unweighted mean trade / 2, and weighted by the exposure of the day (account level)")
lev_t = V.lev[d_]
for name, m in per.items():
    cost_per_bp = (o[d_, kin] + np.where(np.isin(base["reason"].values, (3, 4)), o[d_, base["kout"].values], 0.0)) / base["fill"].values * 1e-4
    be_w = (lev_t[m] * base["ret"].values[m]).sum() / (lev_t[m] * cost_per_bp[m]).sum()
    print(f"    {name}: unweighted {ret[m].mean() / 2:.2f} bp, exposure-weighted {be_w:.2f} bp")
for s in (1.25, 1.5, 1.75, 2.5, 2.75, 3.0):
    t = V.run(slip_bps=s)
    a, b = V.stats(t, "DESIGN"), V.stats(t, "VALID")
    print(f"    slippage {s:4.2f} bp per fill: DESIGN Sharpe {a['sharpe']:+.2f} (mean day {V.daily(t, 'DESIGN').mean() * 1e4:+.2f} bp), VALID Sharpe {b['sharpe']:+.2f} (mean day {V.daily(t, 'VALID').mean() * 1e4:+.2f} bp)")

# =====================================================================================================================
print("\n=== ITEM 5 - protective stops (verifier's engine) ===")
sig_t = V.dvol
for K in (None, 0.5, 1.0, 2.0):
    t = V.run(stopK=K) if K else base
    te = V.run(stopK=K, stop_fill="extreme") if K else base
    for name, (a, b) in VE.PERIODS.items():
        m = ((t["date"] >= a) & (t["date"] < b)).values
        tt = t[m]; st = tt[tt["reason"] == 1]
        rs = tt["ret"].values / sig_t[tt["d"].values]
        rse = te[m]["ret"].values / sig_t[te[m]["d"].values]
        gaps = 0; over = []
        if K:
            stop = st["fill"].values - st["dir"].values * K * V.dvol[st["d"].values] * V.O[st["d"].values]
            ko = st["kout"].values; dd = st["d"].values
            ob = o[dd, ko]; ask = ob + V.M["so"][dd, ko]
            gaps = int(np.where(st["dir"].values == 1, ob <= stop, ask >= stop).sum())
            over = np.where(st["dir"].values == 1, stop - l[dd, ko], h[dd, ko] + V.M["sh"][dd, ko] - stop) / st["fill"].values * 1e4
        iw = int(np.argmin(rs))
        print(f"  K={K} {name}: trades {len(tt)}, stops {len(st)} ({100 * len(st) / len(tt):.1f} %), bar opening beyond the stop {gaps}; worst trade {rs.min():.3f} sigma_d "
              f"({tt['ret'].values[iw] * 1e4:+.1f} bp on {tt['date'].iloc[iw].date()}), with bar-extreme fills {rse.min():.3f}; "
              f"overshoot of the trigger bar mean {np.mean(over) if len(over) else 0:.2f} max {np.max(over) if len(over) else 0:.1f} bp; worst trade in bp {tt['ret'].min() * 1e4:.1f}")
# how often does ANY session bar open beyond the previous bar's low / high by more than x bp (gap frequency of the feed)
ok_rows = np.flatnonzero(V.ok & V.in_all)
oo = o[ok_rows][:, 1:390]; pl_ = l[ok_rows][:, 0:389]; ph_ = h[ok_rows][:, 0:389]; pc_ = c[ok_rows][:, 0:389]
m_ = ~np.isnan(oo) & ~np.isnan(pc_)
gdn = ((pl_ - oo) / pc_ * 1e4)[m_]; gup = ((oo - ph_) / pc_ * 1e4)[m_]
print(f"  feed: bars opening below the previous bar's low {100 * (gdn > 0).mean():.2f} % (by more than 2 bp {100 * (gdn > 2).mean():.3f} %, max {gdn.max():.1f} bp); "
      f"above the previous high {100 * (gup > 0).mean():.2f} % (by more than 2 bp {100 * (gup > 2).mean():.3f} %, max {gup.max():.1f} bp)")

# =====================================================================================================================
print("\n=== ITEM 6 - sessions and holes (verifier's count) ===")
hol = V.holidays
exp_days = [x for x in pd.bdate_range("2013-01-01", "2023-12-29") if x.date() not in hol]
pos = {x: i for i, x in enumerate(V.pdays)}
rows = []
for x in exp_days:
    close = 780 if x.date() in V.early_days else 960
    i = pos.get(x, -1)
    kk = np.flatnonzero(V.has[i, :close - 570]) if i >= 0 else np.array([], int)
    cat = "absent" if len(kk) == 0 else ("0931" if kk[0] == 1 else ("later" if kk[0] > 1 else "ok"))
    rows.append((x.year, cat, (close - 570 - len(kk)) if len(kk) else 0, x))
G = pd.DataFrame(rows, columns=["year", "cat", "missing", "date"])
G["gt5"] = (G["cat"] != "absent") & (G["missing"] > 5)
G["any"] = (G["cat"] != "ok") | G["gt5"]
tab = G.groupby("year").agg(expected=("cat", "size"), absent=("cat", lambda s: (s == "absent").sum()), first_0931=("cat", lambda s: (s == "0931").sum()),
                            first_later=("cat", lambda s: (s == "later").sum()), gt5=("gt5", "sum"), any_defect=("any", "sum"))
tab.loc["2013-19"] = tab.loc[2013:2019].sum(); tab.loc["2020-23"] = tab.loc[2020:2023].sum()
print(tab.to_string())
n_marks = miss = miss_pos = 0
heldset = set()
for r in base.itertuples():
    for M in VE.MARKS:
        if r.entry_min < M <= r.exit_min:
            heldset.add((r.d, M))
for d in ok_rows:
    flat = min(959, int(V.flat_cap[d]))
    for M in VE.MARKS:
        if M >= flat:
            break
        n_marks += 1
        if not V.has[d, M - 570]:
            miss += 1; miss_pos += (d, M) in heldset
print(f"  marks on valid sessions: {n_marks}; without a bar stamped M: {miss} ({100 * miss / n_marks:.2f} %), with a position open: {miss_pos}")
r5 = base[base["reason"] == 5]
print(f"  exits on the last bar's close (no bar at the flat time): {len(r5)} trades, sum {r5['ret'].sum() * 1e4:+.1f} bp: "
      + ", ".join(f"{x.date.date()} {x.exit_min // 60}:{x.exit_min % 60:02d} {x.ret * 1e4:+.1f}" for x in r5.itertuples()))
r3 = base[base["reason"] == 3]
flat_nom = np.minimum(959, V.flat_cap[r3["d"].values])
odd = r3[r3["exit_min"].values != flat_nom]
print(f"  session closes filled on a later bar than the flat time (reason 3, bar at the flat time missing): {len(odd)} "
      + ", ".join(f"{x.date.date()} {x.exit_min // 60}:{x.exit_min % 60:02d} {x.ret * 1e4:+.1f}bp" for x in odd.itertuples()))
# stale previous close
okidx = np.flatnonzero(V.ok)
eidx = {x: i for i, x in enumerate(exp_days)}
stale = [(V.pdays[okidx[j]], V.pdays[okidx[j - 1]]) for j in range(1, len(okidx)) if V.in_all[okidx[j]] and V.pdays[okidx[j]] in eidx and V.pdays[okidx[j - 1]] in eidx
         and eidx[V.pdays[okidx[j]]] - eidx[V.pdays[okidx[j - 1]]] > 1]
ts_ = base[base["date"].isin([a for a, _ in stale])]
print(f"  valid sessions whose previous valid session is not the previous exchange session: {len(stale)}; trades on them {len(ts_)}, mean {ts_['ret'].mean() * 1e4:+.2f} bp, sum {ts_['ret'].sum() * 1e4:+.0f} bp")
# trades on defective sessions against clean sessions, by era
bad = set(G.loc[G["any"], "date"])
isbad = base["date"].isin(bad).values
for lo, hi in ((2013, 2014), (2015, 2019), (2020, 2023)):
    m = (yr >= lo) & (yr <= hi)
    a, b = ret[m & isbad], ret[m & ~isbad]
    print(f"  {lo}-{hi}: trades on sessions with a defect {len(a)} mean {a.mean() if len(a) else 0:+.2f} bp (t {tstat(a):+.1f}) | on clean sessions {len(b)} mean {b.mean():+.2f} bp (t {tstat(b):+.1f})")

# =====================================================================================================================
print("\n=== ITEM 7 - days (verifier's engine) ===")
dly = V.daily(base)
s = np.zeros(V.nd); np.add.at(s, base["d"].values, base["ret"].values)
n = np.zeros(V.nd, int); np.add.at(n, base["d"].values, 1)
m = V.ok & V.in_all
T = pd.DataFrame({"date": V.pdays[m], "trades": n[m], "sum_bp": s[m] * 1e4, "sigma_pct": V.dvol[m] * 100, "exposure": V.lev[m], "sig": s[m] / V.dvol[m], "pct": s[m] * V.lev[m] * 100})
print(f"  sessions {len(T)}, with trades {(T['trades'] > 0).sum()}, mean exposure {T['exposure'].mean():.2f}, capped on {100 * (T['exposure'] >= 4 - 1e-12).mean():.1f} %")
print(T.nsmallest(10, "pct").round(2).to_string(index=False))
a = T.loc[T["sig"].idxmin()]; b = T.loc[T["pct"].idxmax()]
print(f"  worst in sigma_d: {a['sig']:.2f} on {a['date'].date()} ({a['pct']:.2f} %); best day {b['pct']:+.2f} % on {b['date'].date()} ({b['sig']:+.2f} sigma_d)")
print(f"  days < -2 %: {(T['pct'] < -2).sum()}, < -3 %: {(T['pct'] < -3).sum()}, < -4 %: {(T['pct'] < -4).sum()}; > +4 %: {(T['pct'] > 4).sum()}")
eq = (1 + T.set_index("date")["pct"] / 100).cumprod()
ddn = 1 - eq / eq.cummax()
mon = (1 + T.set_index("date")["pct"] / 100).groupby([T["date"].dt.year.values, T["date"].dt.month.values]).prod() - 1
print(f"  max drawdown {ddn.max() * 100:.1f} % (trough {ddn.idxmax().date()}); worst month {mon.min() * 100:+.2f} %; worst 5 sessions {T.set_index('date')['pct'].rolling(5).sum().min():+.2f} %")
# intraday low: realised before + worst adverse excursion of the open trade (bid low for a long, ask high for a short)
low = np.zeros(V.nd)
bs = base.sort_values(["d", "kin"])
cum = {}
for r in bs.itertuples():
    kk = np.arange(r.kin, r.kout + 1)
    kk = kk[V.has[r.d, kk]]
    if r.reason in (3, 4):
        kk = kk[:-1] if len(kk) > 1 else kk          # the exit bar only trades at its open
    if r.dir == 1:
        worst = (np.nanmin(l[r.d, kk]) - r.fill) / r.fill
    else:
        worst = -(np.nanmax(h[r.d, kk] + V.M["sh"][r.d, kk]) - r.fill) / r.fill
    pv = cum.get(r.d, 0.0)
    low[r.d] = min(low[r.d], pv + min(worst, 0.0), pv + r.ret)
    cum[r.d] = pv + r.ret
lowp = (low * V.lev * 100)[m]
iw = int(np.argmin(lowp))
print(f"  worst intraday low {lowp.min():.2f} % on {T['date'].iloc[iw].date()} (day ended {T['pct'].iloc[iw]:.2f} %); lows under -3 %: {(lowp < -3).sum()}, -4 %: {(lowp < -4).sum()}, -5 %: {(lowp < -5).sum()}, -6 %: {(lowp < -6).sum()}")
print(f"\n{time.time() - t0:.0f} s")
