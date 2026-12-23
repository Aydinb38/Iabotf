"""dynverif_exec 05 - last independent re-derivations (findings 2, 3b, 4, 6, 8), the Expert Advisor's calendar and
daylight-saving rules transcribed to Python and compared with oprlib / the tz database, and the state of oprdyn.py NOW
against the version the auditor audited (the file was changed by someone else at 01:58 UTC, after the audit).

    python3 tools/research/audit/dynverif_exec_05_final.py
"""
import datetime as dt
import hashlib
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import dynverif_exec_engine as VE

sys.path.insert(0, VE.os.path.join(VE.ROOT, "tools", "research"))
import oprlib as L   # noqa: E402  (read-only)
import oprdyn as Dn  # noqa: E402  (read-only)

t0 = time.time()
V = VE.Verif()
base = V.run()
yr = pd.DatetimeIndex(base["date"]).year.values
ret = base["ret"].values * 1e4
per = {k: ((base["date"] >= a) & (base["date"] < b)).values for k, (a, b) in VE.PERIODS.items()}


def key(t):
    return set(zip(t["date"].values.astype("int64").tolist(), t["dir"].values.astype(int).tolist(), t["entry_min"].values.astype(int).tolist(), t["exit_min"].values.astype(int).tolist()))


# =====================================================================================================================
print("=== FINDING 2 - identical trades with the other averages (verifier's engine) ===")
kb = {n: key(base[m]) for n, m in per.items()}
for label, mode in (("M5 bars (H+L+C)/3", "m5"), ("M5 closes", "m5c"), ("M1 closes", "m1c")):
    t = V.run(avg=mode)
    out = []
    for n, (a, b) in VE.PERIODS.items():
        tv = t[(t["date"] >= a) & (t["date"] < b)]
        kv = key(tv)
        same = len(kb[n] & kv)
        dd = {x[0] for x in (kb[n] ^ kv)}
        alld = {x[0] for x in (kb[n] | kv)}
        out.append(f"{n} base {len(kb[n])}, variant {len(kv)}, identical {same} ({100 * same / len(kb[n]):.1f} %), days that differ {len(dd)} of {len(alld)}")
    print(f"  {label:18}: " + " | ".join(out))

# =====================================================================================================================
print("\n=== FINDING 3b - spread actually paid by the paper trades under the 'now' model ===")
d_, kin, kout, dr = base["d"].values, base["kin"].values, base["kout"].values, base["dir"].values
buy_k = np.where(dr == 1, kin, kout)
paid = V.M["so"][d_, buy_k] / V.M["o"][d_, buy_k] * 1e4
r5 = base["reason"].values == 5
print(f"  trades paying less than 0.05 bp of spread: {int((paid < 0.05).sum())} of {len(base)} (by year {pd.Series(yr[paid < 0.05]).value_counts().sort_index().to_dict()}); "
      f"reason-5 exits (filled on a close, not counted exactly): {int(r5.sum())}")
print("  mean spread paid per trade, bp: " + "  ".join(f"{y} {paid[yr == y].mean():.3f}" for y in range(2013, 2024)))
print(f"  DESIGN {paid[per['DESIGN']].mean():.3f}  VALID {paid[per['VALID']].mean():.3f}")

# =====================================================================================================================
print("\n=== FINDING 4 - range of the minutes (valid sessions 2013-2023) ===")
okr = np.flatnonzero(V.ok & V.in_all)
rg = (V.M["h"][okr] - V.M["l"][okr]) / V.M["o"][okr] * 1e4
print(f"  quarter of the range, half buys half sells, every minute 10:00-15:59: {0.125 * np.nanmean(rg[:, 30:390]):.3f} bp (mean range {np.nanmean(rg[:, 30:390]):.3f} bp)")
for M in (600, 630, 660, 690, 720, 750, 780, 810, 840, 870, 900, 930):
    k = M - 570
    a_, b_, c_ = np.nanmean(rg[:, k]), np.nanmean(rg[:, k - 5:k]), np.nanmean(rg[:, k + 1:k + 6])
    print(f"    {M // 60:02d}:{M % 60:02d} mark minute {a_:6.2f} | 5 before {b_:6.2f} | 5 after {c_:6.2f} | ratio {a_ / ((b_ + c_) / 2):.2f}")

# =====================================================================================================================
print("\n=== FINDING 6 / 8 - sub-periods, drawdowns, defective sessions (verifier's engine) ===")


def sub(tr, a, b):
    t = tr[(tr["date"] >= a) & (tr["date"] < b)]
    x = np.zeros(V.nd)
    np.add.at(x, tr["d"].values, tr["ret"].values * V.lev[tr["d"].values])
    m = V.ok & (V.days >= np.datetime64(a)) & (V.days < np.datetime64(b))
    s = pd.Series(x[m], index=V.pdays[m])
    eq = (1 + s).cumprod().values
    dd = float(np.max(1 - np.r_[1.0, eq] / np.maximum.accumulate(np.r_[1.0, eq])) * 100)
    return f"{len(t)} trades {t['ret'].mean() * 1e4:+.2f} bp Sharpe {s.mean() / s.std(ddof=1) * np.sqrt(252):.2f} maxDD {dd:.1f} % worst day {s.min() * 100:.2f} %"


for a, b in (("2013-01-01", "2015-01-01"), ("2015-01-01", "2020-01-01"), ("2020-01-01", "2024-01-01"), ("2013-01-01", "2024-01-01")):
    print(f"  paper run {a[:4]}..{int(b[:4]) - 1}: {sub(base, a, b)}")
for label, kw in (("fills at M+1, close on time", dict(delay=1)), ("fills at M+1, close late too", dict(delay=1, close_late=True)), ("slippage 1.0 bp", dict(slip_bps=1.0))):
    t = V.run(**kw)
    print(f"  {label:28} DESIGN: {sub(t, '2013-01-01', '2020-01-01')} | 2013..2023: {sub(t, '2013-01-01', '2024-01-01')}")

# the auditor's set of defective sessions: > 5 minute bars missing, first bar not at 09:30, previous valid session not the
# previous exchange session, or a 14-session window that spans more than 14 exchange sessions
hol = V.holidays
exp_days = [x for x in pd.bdate_range("2013-01-01", "2023-12-29") if x.date() not in hol]
eidx = {x: i for i, x in enumerate(exp_days)}
pos = {x: i for i, x in enumerate(V.pdays)}
bad_any, bad_gt5 = set(), set()
for x in exp_days:
    close = 780 if x.date() in V.early_days else 960
    i = pos.get(x, -1)
    kk = np.flatnonzero(V.has[i, :close - 570]) if i >= 0 else np.array([], int)
    if len(kk) == 0 or kk[0] != 0:
        bad_any.add(x)
    elif close - 570 - len(kk) > 5:
        bad_any.add(x); bad_gt5.add(x)
okidx = np.flatnonzero(V.ok)
stale, wide = set(), set()
for j in range(1, len(okidx)):
    x = V.pdays[okidx[j]]
    if not V.in_all[okidx[j]] or x not in eidx:
        continue
    p = V.pdays[okidx[j - 1]]
    if p in eidx and eidx[x] - eidx[p] > 1:
        stale.add(x)
    if j >= 14:
        f14 = V.pdays[okidx[j - 14]]
        if f14 in eidx and eidx[x] - eidx[f14] > 14:
            wide.add(x)
bad = bad_any | stale | wide
print(f"  defective sessions: bars {len(bad_any)} (of which > 5 bars missing {len(bad_gt5)}), stale previous close {len(stale)}, wide sigma window {len(wide)}, union {len(bad)}")
tw = base[base["date"].isin(wide)]
print(f"  trades on wide-window sessions: {len(tw)}, mean {tw['ret'].mean() * 1e4:+.2f} bp")
clean = base[~base["date"].isin(bad)]
print("  " + V.line(f"paper run without the trades of the {len(bad)} defective sessions", clean))
only_bars = base[~base["date"].isin(bad_any)]
print("  " + V.line(f"paper run without the trades of the {len(bad_any)} sessions with missing bars / late first bar", only_bars))

# marks without a bar while a position is open, by year
held = {}
for r in base.itertuples():
    for M in VE.MARKS:
        if r.entry_min < M <= r.exit_min and not V.has[r.d, M - 570]:
            held[(r.d, M)] = r.date.year
print(f"  marks whose minute bar is missing while a position is open: {len(held)} (by year {pd.Series(list(held.values())).value_counts().sort_index().to_dict()})")

# =====================================================================================================================
print("\n=== FINDING 8 - the Expert Advisor's calendar and clock rules, transcribed from the .mq5 and executed ===")


def dow(d):                     # MQL: 0 = Sunday ... 6 = Saturday
    return (d.weekday() + 1) % 7


def nth_weekday_day(y, m, wd, n):
    first = dow(dt.date(y, m, 1))
    return 1 + ((wd - first + 7) % 7) + 7 * (n - 1)


def days_in_month(y, m):
    if m == 2:
        return 29 if ((y % 4 == 0 and y % 100 != 0) or y % 400 == 0) else 28
    return 30 if m in (4, 6, 9, 11) else 31


def last_weekday_day(y, m, wd):
    last = days_in_month(y, m)
    return last - ((dow(dt.date(y, m, last)) - wd + 7) % 7)


def observed(d):
    if dow(d) == 6:
        return d - dt.timedelta(days=1)
    if dow(d) == 0:
        return d + dt.timedelta(days=1)
    return d


def easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; i = c // 4; k = c % 4; l_ = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l_) // 451
    return dt.date(y, (h + l_ - 7 * m + 114) // 31, (h + l_ - 7 * m + 114) % 31 + 1)


def ea_holiday(day):
    y = day.year
    ny = dt.date(y, 1, 1)
    if dow(ny) != 6 and day == observed(ny):
        return True
    if day == dt.date(y, 1, nth_weekday_day(y, 1, 1, 3)) or day == dt.date(y, 2, nth_weekday_day(y, 2, 1, 3)):
        return True
    if day == easter(y) - dt.timedelta(days=2) or day == dt.date(y, 5, last_weekday_day(y, 5, 1)):
        return True
    if y >= 2022 and day == observed(dt.date(y, 6, 19)):
        return True
    if day == observed(dt.date(y, 7, 4)) or day == dt.date(y, 9, nth_weekday_day(y, 9, 1, 1)):
        return True
    if day == dt.date(y, 11, nth_weekday_day(y, 11, 4, 4)) or day == observed(dt.date(y, 12, 25)):
        return True
    return day in (dt.date(2012, 10, 29), dt.date(2012, 10, 30), dt.date(2018, 12, 5), dt.date(2025, 1, 9))


def ea_early(day):
    y = day.year
    if day == dt.date(y, 11, nth_weekday_day(y, 11, 4, 4)) + dt.timedelta(days=1):
        return True
    eve = dt.date(y, 12, 24)
    if day == eve and 1 <= dow(eve) <= 4:
        return True
    j4 = dt.date(y, 7, 4)
    return 2 <= dow(j4) <= 5 and day == j4 - dt.timedelta(days=1)


def ea_close_minute(day):
    if dow(day) in (0, 6) or ea_holiday(day):
        return 0
    return 780 if ea_early(day) else 960


def ea_us_dst(d):
    if d.month < 3 or d.month > 11:
        return False
    if 3 < d.month < 11:
        return True
    if d.month == 3:
        return d.day >= nth_weekday_day(d.year, 3, 0, 2)
    return d.day < nth_weekday_day(d.year, 11, 0, 1)


def ea_eu_dst(d):
    if d.month < 3 or d.month > 10:
        return False
    if 3 < d.month < 10:
        return True
    if d.month == 3:
        return d.day >= last_weekday_day(d.year, 3, 0)
    return d.day < last_weekday_day(d.year, 10, 0)


for lo, hi in ((2012, 2023), (2024, 2035)):
    ea_h, ea_e, lib_h, lib_e, me_h, me_e = set(), set(), set(), set(), set(), set()
    d = dt.date(lo, 1, 1)
    while d.year <= hi:
        if dow(d) not in (0, 6):
            cm = ea_close_minute(d)
            if cm == 0:
                ea_h.add(d)
            elif cm == 780:
                ea_e.add(d)
        d += dt.timedelta(days=1)
    for y in range(lo, hi + 1):
        lib_h |= {pd.Timestamp(x).date() for x in L.us_holidays(y) if pd.Timestamp(x).weekday() < 5}
        lib_e |= {pd.Timestamp(x).date() for x in L.us_early_closes(y)}
        h, e = VE.nyse(y)
        me_h |= {x for x in h if x.weekday() < 5}; me_e |= set(e)
    print(f"  {lo}-{hi}: weekday holidays EA {len(ea_h)} / oprlib {len(lib_h)} / verifier {len(me_h)}; EA vs oprlib differences {sorted(map(str, ea_h ^ lib_h))}; "
          f"early closes EA {len(ea_e)} / oprlib {len(lib_e)} / verifier {len(me_e)}; differences {sorted(map(str, ea_e ^ lib_e))}")
bad_us = bad_eu = n = 0
d = dt.date(2012, 1, 1)
ny, eu = ZoneInfo("America/New_York"), ZoneInfo("Europe/Paris")
while d.year <= 2035:
    noon = dt.datetime(d.year, d.month, d.day, 12, 0)
    bad_us += ea_us_dst(d) != (noon.replace(tzinfo=ny).utcoffset() == dt.timedelta(hours=-4))
    bad_eu += ea_eu_dst(d) != (noon.replace(tzinfo=eu).utcoffset() == dt.timedelta(hours=2))
    n += 1
    d += dt.timedelta(days=1)
print(f"  daylight saving 2012-2035, {n} days at noon: IsUSDST differs from the tz database on {bad_us} days, IsEUDST on {bad_eu} days")
mis = sum(1 for i in range((dt.date(2023, 12, 31) - dt.date(2013, 1, 1)).days + 1) if ea_us_dst(dt.date(2013, 1, 1) + dt.timedelta(days=i)) != ea_eu_dst(dt.date(2013, 1, 1) + dt.timedelta(days=i)))
print(f"  days of 2013-2023 on which the American and the European rule disagree (a wrong 'InpServerDST' shifts those days by one hour): {mis} ({mis / 11:.1f} per year)")

# =====================================================================================================================
md5 = hashlib.md5(open(Dn.__file__, "rb").read()).hexdigest()
print(f"\n=== oprdyn.py AS IT IS NOW (md5 {md5}; the audited version was 1088f23744c8ff199f77a7e11414eb3d) against the audited logic ===")
d0 = L.load("US100", idx_dir=VE.os.path.dirname(VE.PARQ))          # .../data/idx_dv
dn = L.with_costs(d0, "now", target_bps=0.50)
S = Dn.Session(dn)
ub, lb = S.noise_bands(14, 1.0)
dm = dn.subset("2013-01-01", "2024-01-01")
tr0 = Dn.run_dyn(S, ub, lb, days_mask=dm, first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)
print(f"  documented call: {len(tr0)} trades (audited logic, verifier's engine: {len(base)})")
for name, (a, b) in VE.PERIODS.items():
    m = dn.subset(a, b)
    drr = Dn.daily_returns(tr0, S, "vol", days_mask=m, target=0.02, max_lev=4.0)
    t = tr0[(tr0["date"] >= a) & (tr0["date"] < b)]
    st = V.stats(base, name)
    print(f"  {name}: now {len(t)} trades, {t['ret'].mean() * 1e4:+.2f} bp, Sharpe {drr.mean() / drr.std() * np.sqrt(252):.2f}, worst day {drr.min() * 100:.2f} %, sessions in the daily series {len(drr)}"
          f" | audited logic {st['n']} trades, {st['bp']:+.2f} bp, Sharpe {st['sharpe']:.2f}, worst day {st['worst_day']:.2f} %")
k_new = key(tr0); k_old = key(base)
print(f"  trades: common {len(k_new & k_old)}, only in the audited logic {len(k_old - k_new)}, only now {len(k_new - k_old)}")
yo = pd.Series([pd.Timestamp(x[0]).year for x in (k_old - k_new)]).value_counts().sort_index().to_dict()
yn = pd.Series([pd.Timestamp(x[0]).year for x in (k_new - k_old)]).value_counts().sort_index().to_dict()
print(f"    only audited, by year {yo}; only now, by year {yn}")
okn = S.ok & dm
print(f"  valid sessions 2013-2023 (S.ok): {int(okn.sum())}; with a noise band at 10:00: {int((~np.isnan(S.sigma(14)[:, 29]) & okn).sum())}; "
      f"with a daily volatility: {int((~np.isnan(S.daily_vol(14)) & okn).sum())}"
      + (f"; S.tradable(): {int((S.tradable() & dm).sum())}" if hasattr(S, "tradable") else ""))
lev0 = np.isnan(S.daily_vol(14))[tr0["day_idx"].values]
print(f"  trades taken on sessions without a daily volatility (exposure 0 in daily_returns): {int(lev0.sum())}")
print(f"\n{time.time() - t0:.0f} s")
