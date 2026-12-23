"""Check 3 - data quality of data/idx/<SYMBOL>.parquet, per symbol and year, inside the cash session.

Per year (weekdays; the exchange calendar of data_common is used where one is coded - not for Tokyo):
  exp          expected cash sessions (weekdays minus exchange holidays, inside the life of the file)
  with_data    sessions with at least 50 % of the session minutes
  missing      expected sessions with less than 50 % of the minutes (no_data = of which without any bar)
  or15_full    sessions whose first 15 minutes are complete (15 bars)
  or15_sim     sessions that oprlib accepts for a 15-minute range (>= 9 bars, first bar at the open or one minute later)
  or15_partial accepted by oprlib although the range is incomplete (9-14 bars)
  no_open_bar  sessions with data but no bar stamped at the open minute
  hole5/15/60  sessions with a hole longer than 5 / 15 / 60 minutes between two bars of the session (Tokyo lunch ignored)
  zero_sp      share of session minutes with a zero spread (%)
  wide_sp      sessions with a minute whose spread exceeds 10 x the median spread of that session and 5 bps of the price
  stale_open   sessions whose first cash bar opens at the previous print although the market gapped (cash-index feed:
               the bar swallows the overnight gap, the opening range is not tradable)
  frozen       sessions with at least 10 consecutive session minutes printing one single price
  spikes       isolated spike bars: range > 8 x the median range of the 20 surrounding bars, most of the move away
               from the previous close, and the next bar back near the previous close (sp_or = of which in the first hour)
  bad_ohlc     bars with high < max(open, close) or low > min(open, close)
  hol_sess     exchange holidays that nevertheless have at least 50 % of the session minutes (CFD quoted on a holiday)

Lists (dates) are printed after the table and written to DATA_AUDIT_OUT when it is set.

run: python3 -I tools/research/audit/data_03_quality.py [SYMBOL ...]
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_common as C  # noqa: E402

EPOCH = np.datetime64("1970-01-01", "D")


def dstr(dn):
    return str(EPOCH + np.timedelta64(int(dn), "D"))


def first_real_spread(day_ids, zero_share):
    """First session from which the daily share of zero-spread minutes stays below 5 % (at least 19 of the next 20
    sessions)."""
    ok = zero_share < 0.05
    for i in range(len(ok)):
        if ok[i] and ok[i:i + 20].sum() >= min(19, len(ok[i:i + 20])):
            return day_ids[i]
    return None


def analyse(sym):
    tz, op, cl = C.CASH[sym]
    L = cl - op
    full = C.load_idx(sym)
    full["i"] = np.arange(len(full))
    wk = full.wd.values < 5
    ses_mask = wk & (full["mod"].values >= op) & (full["mod"].values < cl)
    s = full[ses_mask]
    dn = s.dnum.values
    days, start = np.unique(dn, return_index=True)
    end = np.r_[start[1:], len(s)]
    mod = s["mod"].values
    o, h, l, c = s.o.values, s.h.values, s.l.values, s.c.values
    spm = s[["so", "sh", "sl", "sc"]].values.mean(axis=1)
    spw = s[["so", "sh", "sl", "sc"]].values.max(axis=1)

    # calendar
    y0, y1 = int(full.year.min()), int(full.year.max())
    hol = set()
    for y in range(y0, y1 + 1):
        hol |= {int((np.datetime64(pd.Timestamp(x).date(), "D") - EPOCH).astype(int)) for x in C.holidays(sym, y)}
    first_day, last_day = int(full.dnum.min()), int(full.dnum.max())
    alld = np.arange(first_day, last_day)          # the last (current, incomplete) day is not judged
    weekdays = alld[C._dow(alld) < 5]
    expected = np.array([d for d in weekdays if d not in hol])
    holiday_wd = np.array([d for d in weekdays if d in hol])

    # the previous print before each session (any hour): index in the full file
    fi = s["i"].values
    prev_close_all = np.r_[np.nan, full.c.values[:-1]]
    prev_ts_all = np.r_[0, full.ts.values[:-1]]

    rec = {}
    lunch = (690, 750) if sym == "JP225" else None
    for k, d in enumerate(days):
        a, b = start[k], end[k]
        m = mod[a:b]
        n = b - a
        gaps = np.diff(m) - 1
        if lunch is not None and len(gaps):
            # a gap that covers the Tokyo lunch break is not a hole
            covers = (m[:-1] <= lunch[0] + 5) & (m[1:] >= lunch[1] - 5)
            gaps = np.where(covers, np.maximum(gaps - (lunch[1] - lunch[0]), 0), gaps)
        maxgap = int(gaps.max()) if len(gaps) else 0
        nor = int((m < op + 15).sum())
        sp = spm[a:b]
        med_sp = float(np.median(sp))
        px = c[a:b]
        wide = bool(((spw[a:b] > 10 * max(med_sp, 1e-9)) & (spw[a:b] / px > 5e-4)).any()) if med_sp > 0 else False
        # frozen: >= 10 consecutive session minutes with one single price (o=h=l=c, same value)
        flat = (h[a:b] == l[a:b])
        same = flat[1:] & flat[:-1] & (c[a + 1:b] == c[a:b - 1]) & (np.diff(m) == 1)
        run, best = 0, 0
        for v in same:
            run = run + 1 if v else 0
            best = max(best, run)
        # stale open: the first cash bar starts from the previous print while the bar itself moves by > 10 bps and
        # there was no bar in the 30 minutes before the open
        i0 = fi[a]
        stale = False
        if m[0] <= op + 5 and i0 > 0:
            pc = prev_close_all[i0]
            quiet = (full.ts.values[i0] - prev_ts_all[i0]) > 30 * 60
            move = abs(c[a] - o[a]) / o[a]
            stale = bool(quiet and abs(o[a] - pc) / pc < 1e-4 and move > 1e-3)
        rec[int(d)] = dict(n=n, first=int(m[0]), last=int(m[-1]), nor=nor, maxgap=maxgap, zero=float((sp <= 0).mean()),
                           med_sp=med_sp, wide=wide, frozen=best + 1 if best else 0, stale=stale)
    R = pd.DataFrame.from_dict(rec, orient="index")
    R["year"] = (R.index.values.astype("int64") + EPOCH).astype("datetime64[Y]").astype(int) + 1970

    # spikes on the session bars (local median of the 20 surrounding bars of the same file order)
    rng = h - l
    med = pd.Series(rng).rolling(21, center=True, min_periods=7).median().values
    med = np.maximum(med, 1e-9)
    pc = np.r_[c[0], c[:-1]]
    nc = np.r_[c[1:], c[-1]]
    same_day_prev = np.r_[False, dn[1:] == dn[:-1]] & np.r_[False, np.diff(mod) == 1]
    same_day_next = np.r_[dn[1:] == dn[:-1], False] & np.r_[np.diff(mod) <= 2, False]
    away = np.maximum(h - pc, pc - l)
    spike = (rng > 8 * med) & (rng / c > 1e-3) & same_day_prev & same_day_next & (away > 0.75 * rng) & (np.abs(nc - pc) < 0.25 * rng)
    spk = pd.DataFrame({"date": [dstr(x) for x in dn[spike]], "time": [C.hhmm(x) for x in mod[spike]], "minute_of_session": mod[spike] - op,
                        "o": o[spike], "h": h[spike], "l": l[spike], "c": c[spike], "prev_close": pc[spike], "next_close": nc[spike],
                        "range_bps": np.round(rng[spike] / c[spike] * 1e4, 1), "x_local_median": np.round(rng[spike] / med[spike], 1)})
    spk["year"] = spk.date.str[:4].astype(int) if len(spk) else []
    bad_ohlc = (h < np.maximum(o, c) - 1e-9) | (l > np.minimum(o, c) + 1e-9)
    yr_bar = s.year.values

    rows, lists = [], {"missing": [], "holiday_sessions": [], "stale_open": [], "wide_spread": [], "frozen": [], "holes60": []}
    for y in range(y0, y1 + 1):
        ya = int((np.datetime64(f"{y}-01-01", "D") - EPOCH).astype(int)); yb = int((np.datetime64(f"{y + 1}-01-01", "D") - EPOCH).astype(int))
        exp = expected[(expected >= ya) & (expected < yb)]
        hd = holiday_wd[(holiday_wd >= ya) & (holiday_wd < yb)]
        r = R[R.year == y]
        have = r[r.n >= 0.5 * L]
        exp_set = set(exp.tolist())
        with_data = [d for d in have.index if d in exp_set]
        missing = [d for d in exp if d not in set(have.index)]
        nodata = [d for d in missing if d not in set(r.index)]
        hol_sess = [d for d in hd if d in set(have.index)]
        re = r[r.index.isin(exp_set)]
        sim_ok = re[(re.nor >= 9) & (re["first"] <= op + 1)]
        rows.append(dict(symbol=sym, year=y, exp=len(exp), with_data=len(with_data), missing=len(missing), no_data=len(nodata),
                         or15_full=int((re.nor == 15).sum()), or15_sim=len(sim_ok), or15_partial=int((sim_ok.nor < 15).sum()),
                         no_open_bar=int(((re["first"] > op) & (re.n >= 0.5 * L)).sum()),
                         hole5=int((re.maxgap > 5).sum()), hole15=int((re.maxgap > 15).sum()), hole60=int((re.maxgap > 60).sum()),
                         zero_sp=round(100.0 * float((spm[yr_bar == y] <= 0).mean()), 1) if (yr_bar == y).any() else np.nan,
                         wide_sp=int(re.wide.sum()), stale_open=int(re.stale.sum()), frozen=int((re.frozen >= 10).sum()),
                         spikes=int((spk.year == y).sum()) if len(spk) else 0,
                         sp_or=int(((spk.year == y) & (spk.minute_of_session < 60)).sum()) if len(spk) else 0,
                         bad_ohlc=int(bad_ohlc[yr_bar == y].sum()), hol_sess=len(hol_sess)))
        lists["missing"] += [dstr(d) for d in missing]
        lists["holiday_sessions"] += [dstr(d) for d in hol_sess]
        lists["stale_open"] += [dstr(d) for d in re.index[re.stale]]
        lists["wide_spread"] += [dstr(d) for d in re.index[re.wide]]
        lists["frozen"] += [f"{dstr(d)}({int(v)}min)" for d, v in zip(re.index, re.frozen) if v >= 10]
        lists["holes60"] += [f"{dstr(d)}({int(v)}min)" for d, v in zip(re.index, re.maxgap) if v > 60]
    T = pd.DataFrame(rows)
    frs = first_real_spread(R.index.values, R.zero.values)
    info = dict(symbol=sym, first_bar=dstr(first_day), last_bar=dstr(last_day), first_real_spread=dstr(frs) if frs is not None else "-",
                first_or15_full=dstr(R.index[R.nor == 15][0]) if (R.nor == 15).any() else "-")
    return T, lists, spk, info, R


if __name__ == "__main__":
    syms = sys.argv[1:] or C.SYMBOLS
    pd.set_option("display.width", 320); pd.set_option("display.max_rows", 2000); pd.set_option("display.max_columns", 60)
    infos, tabs = [], []
    for s in syms:
        T, lists, spk, info, R = analyse(s)
        infos.append(info); tabs.append(T)
        print(f"\n=== {s}  cash session {C.hhmm(C.CASH[s][1])}-{C.hhmm(C.CASH[s][2])} {C.CASH[s][0]}   {info}")
        print(T.drop(columns="symbol").to_string(index=False))
        for k, v in lists.items():
            C.write(f"03_{s}_{k}.txt", "\n".join(v) + "\n")
            show = v if len(v) <= 40 else v[:20] + ["..."] + v[-15:]
            print(f"  {k} ({len(v)}): {' '.join(show)}")
        C.write(f"03_{s}_spikes.csv", spk.to_csv(index=False))
        if len(spk):
            print(f"  spike bars ({len(spk)}), the 25 largest:")
            print("  " + spk.sort_values("range_bps", ascending=False).head(25).drop(columns="year").to_string(index=False).replace("\n", "\n  "))
        C.write(f"03_{s}_days.csv", R.assign(date=[dstr(d) for d in R.index]).to_csv(index=False))
    full = pd.concat(tabs, ignore_index=True)
    C.write("03_quality.csv", full.to_csv(index=False))
    print("\n=== start of usable data per symbol")
    print(pd.DataFrame(infos).to_string(index=False))
