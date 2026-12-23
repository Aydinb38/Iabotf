"""dynexec 06 - data gaps and what oprdyn does with them.

A. sessions per year: expected by the exchange calendar, absent from the file, 09:30 bar missing, more than 5 minute
   bars missing between 09:30 and the close (16:00, 13:00 on early closes);
B. what the engine does on those days (skipped / traded), and the trades taken on them;
C. decision marks whose minute bar is missing (the engine takes no decision at all at that mark), marks decided on a
   stale close (bar M-1 missing), trades whose exit bar is not the intended one (reason 5);
D. the previous-close / 14-session references after a hole in the file;
E. the same strategy with the decision taken on the first bar of the new M5 bar (what an Expert Advisor does).

    python3 tools/research/audit/dynexec_06_gaps.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E
import oprlib as L

ctx = E.Ctx()
d = ctx.dn
S = ctx.S
v = ctx.view()
base = ctx.oprdyn()
days = ctx.days
D = E.Dense(ctx, "open", end=E.SESS_END)

# ---- expected sessions from the exchange calendar (same rules as oprlib)
hol = set()
early = {}
for y in range(2013, 2024):
    hol |= set(pd.Timestamp(x).normalize() for x in L.us_holidays(y))
    early.update({pd.Timestamp(k).normalize(): m for k, m in L.us_early_closes(y).items()})
exp = [x for x in pd.bdate_range("2013-01-01", "2023-12-29") if x not in hol]
pos = {x: i for i, x in enumerate(days)}

rows = []
cat = {}                                   # date -> category
for x in exp:
    close = early.get(x, 960)
    n_exp = close - 570
    i = pos.get(x, -1)
    nb = 0; first = None
    if i >= 0:
        k = np.flatnonzero(D.has[i, :n_exp])
        nb = len(k)
        first = int(k[0]) + 570 if nb else None
    if nb == 0:
        c = "absent"
    elif first > 571:
        c = "open_late"                    # first bar after 09:31: oprdyn skips the day
    elif first == 571:
        c = "open_0931"                    # 09:30 missing, 09:31 present: oprdyn trades with O = open of 09:31
    else:
        c = "ok"
    miss = n_exp - nb
    cat[x] = (c, miss, nb, first, close)
    rows.append(dict(date=x, year=x.year, cat=c, missing=miss if nb else n_exp, early=close < 960))
G = pd.DataFrame(rows)
G["gt5"] = (G["cat"] != "absent") & (G["missing"] > 5)
G["no0930"] = G["cat"].isin(["open_late", "open_0931"])
tab = G.groupby("year").agg(expected=("cat", "size"), absent=("cat", lambda s: (s == "absent").sum()),
                            open_0931=("cat", lambda s: (s == "open_0931").sum()), open_later=("cat", lambda s: (s == "open_late").sum()),
                            more_than_5_missing=("gt5", "sum"), early_close=("early", "sum"))
G["any"] = (G["cat"] != "ok") | G["gt5"]
tab["any_defect"] = G.groupby("year")["any"].sum()
tab.loc["2013-19"] = tab.loc[2013:2019].sum()
tab.loc["2020-23"] = tab.loc[2020:2023].sum()
print("A. sessions by year (expected = weekdays that are not exchange holidays, 2013-01-01 .. 2023-12-29)")
print(tab.to_string())
print("   absent = no bar between 09:30 and the close; open_0931 = no 09:30 bar, first bar 09:31; open_later = first bar after 09:31;")
print("   more_than_5_missing = present, but more than 5 minute bars missing (early closes counted until 13:00)")
ab = G[G["cat"] == "absent"]
print("   absent sessions by month:", ab.groupby(ab["date"].dt.to_period("M")).size().to_dict())
m5 = G[G["gt5"]]
print("   missing minutes on the 'more than 5 missing' sessions: ", m5["missing"].describe().round(1).to_dict())

# ---- B. what the engine does
print("\nB. what oprdyn does on these sessions")
tr_by_day = base.groupby("date")
ntr = base.groupby("date").size()
G["trades"] = G["date"].map(ntr).fillna(0).astype(int)
G["sum_bp"] = G["date"].map(base.groupby("date")["ret"].sum() * 1e4).fillna(0.0)
G["S_ok"] = [bool(S.ok[pos[x]]) if x in pos else False for x in G["date"]]
G["period"] = np.where(G["year"] <= 2019, "DESIGN", "VALID")
for c, txt in (("absent", "absent from the file"), ("open_late", "first bar after 09:31"), ("open_0931", "first bar 09:31")):
    g = G[G["cat"] == c]
    print(f"   {txt:24}: {len(g)} sessions, in the engine's list of valid sessions: {int(g['S_ok'].sum())}, trades taken: {int(g['trades'].sum())}"
          f" (sum {g['sum_bp'].sum():+.0f} bp)")
g = G[G["gt5"] & G["S_ok"]]
for p in ("DESIGN", "VALID"):
    gg = g[g["period"] == p]
    allp = G[(G["period"] == p) & G["S_ok"] & ~G["gt5"]]
    print(f"   > 5 bars missing, traded as usual, {p}: {len(gg)} sessions, {int(gg['trades'].sum())} trades, mean {gg['sum_bp'].sum() / max(1, gg['trades'].sum()):+.2f} bp per trade"
          f"  | clean sessions: {len(allp)}, {int(allp['trades'].sum())} trades, mean {allp['sum_bp'].sum() / max(1, allp['trades'].sum()):+.2f} bp per trade")
# sessions in the engine's list that the calendar does not expect, and the reverse
eng = set(days[S.ok & ctx.mask_all])
print(f"   valid sessions of the engine 2013-2023: {len(eng)}; expected by the calendar: {len(exp)}; engine sessions that the calendar does not expect: {len(eng - set(exp))}")

# ---- C. marks
print("\nC. decision marks 10:00 .. 15:30 on the engine's valid sessions")
marks = list(range(E.FIRST, E.SESS_END, E.STEP))
rows = []
ok_days = np.flatnonzero(S.ok & ctx.mask_all)
# position held through each mark, from the baseline trades
held = {}
for r in base.itertuples():
    for M in marks:
        if r.entry_min < M <= r.exit_min:
            held[(r.day_idx, M)] = r.dir
n_marks = 0; miss_mark = 0; miss_prev = 0; miss_mark_pos = 0; miss_both5 = 0
miss_list = []
for di in ok_days:
    flat = min(E.FLAT, int(d.flatcap[di]))
    for M in marks:
        if M >= flat:
            break
        k = M - 570
        n_marks += 1
        if not D.has[di, k]:
            miss_mark += 1
            inpos = (di, M) in held
            miss_mark_pos += inpos
            w5 = D.has[di, k:k + 5].any()
            miss_both5 += (not w5)
            miss_list.append((days[di].date(), M, inpos, bool(w5), int(np.flatnonzero(D.has[di, k:])[0]) if D.has[di, k:].any() else -1))
        elif not D.has[di, k - 1]:
            miss_prev += 1
print(f"   marks: {n_marks}; minute bar of the mark missing (no decision taken): {miss_mark} ({100 * miss_mark / n_marks:.2f} %), "
      f"of which a position was open (trailing exit not checked): {miss_mark_pos}; no bar at all in [M, M+5): {miss_both5}")
print(f"   mark bar present but bar M-1 missing (decision on an older close): {miss_prev} ({100 * miss_prev / n_marks:.2f} %)")
ml = pd.DataFrame(miss_list, columns=["date", "mark", "in_position", "bar_within_5min", "minutes_to_next_bar"])
ml["year"] = pd.DatetimeIndex(ml["date"]).year
print("   missing mark bars by year:", ml.groupby("year").size().to_dict())
print("   ... by mark:", ml.groupby("mark").size().to_dict())
print("   ... with an open position:\n" + ml[ml["in_position"]].to_string(index=False))

r5 = base[base["reason"] == 5].copy()
print(f"\n   trades whose exit bar is not the intended one (reason 5 = no bar at the flat time, closed on the last bar's close): {len(r5)}")
for r in r5.itertuples():
    di = r.day_idx
    k = np.flatnonzero(D.has[di])
    flat = min(E.FLAT, int(d.flatcap[di]))
    v5 = ctx.view(E.VIEW_END)
    a, b = v5["i0"][di], v5["i1"][di]
    nxt = v5["mod"][a:b][v5["mod"][a:b] >= flat]
    full_next = d.mod[d.i0[di]:d.i1[di]]
    full_next = full_next[full_next >= flat]
    print(f"     {pd.Timestamp(r.date).date()} dir {r.dir:+d} entry {r.entry_min // 60:02d}:{r.entry_min % 60:02d} last bar {r.exit_min // 60:02d}:{r.exit_min % 60:02d}"
          f" (flat time {flat // 60:02d}:{flat % 60:02d}, bars in session {len(k)}, next bar of the day after the flat time: "
          f"{(str(full_next[0] // 60).zfill(2) + ':' + str(full_next[0] % 60).zfill(2)) if len(full_next) else 'none'}) ret {r.ret * 1e4:+.1f} bp")
print(f"     sum of these trades: {r5['ret'].sum() * 1e4:+.1f} bp")

# ---- D. stale references after holes
print("\nD. references that silently span a hole in the file")
okidx = np.flatnonzero(S.ok)
exp_idx = {x: i for i, x in enumerate(exp)}
stale_pc = []; span = []
for j, di in enumerate(okidx):
    x = days[di]
    if x not in exp_idx or j == 0 or not ctx.mask_all[di]:
        continue
    prev = days[okidx[j - 1]]
    gap_sessions = exp_idx[x] - exp_idx.get(prev, exp_idx[x] - 1) - 1 if prev in exp_idx else 0
    if gap_sessions > 0:
        stale_pc.append((x, prev, gap_sessions))
    if j >= 14:
        first14 = days[okidx[j - 14]]
        if first14 in exp_idx:
            span.append((x, exp_idx[x] - exp_idx[first14]))
sp = pd.DataFrame(stale_pc, columns=["date", "prev_valid", "sessions_skipped"])
print(f"   valid sessions whose 'previous close' is not the close of the previous exchange session: {len(sp)}"
      f" (by year {sp.groupby(sp['date'].dt.year).size().to_dict()})")
print(f"   largest holes: " + ", ".join(f"{r.date.date()} uses the close of {r.prev_valid.date()} ({r.sessions_skipped} sessions skipped)" for r in sp.nlargest(5, 'sessions_skipped').itertuples()))
tr_stale = base[base["date"].isin(sp["date"])]
print(f"   trades taken on those sessions: {len(tr_stale)}, mean {tr_stale['ret'].mean() * 1e4:+.2f} bp, sum {tr_stale['ret'].sum() * 1e4:+.0f} bp")
sn = pd.DataFrame(span, columns=["date", "exchange_sessions_spanned"])
wide = sn[sn["exchange_sessions_spanned"] > 14]
print(f"   sessions whose 14-session sigma window spans more than 14 exchange sessions: {len(wide)} (by year {wide.groupby(wide['date'].dt.year).size().to_dict()}); "
      f"more than 20: {(sn['exchange_sessions_spanned'] > 20).sum()}; max {sn['exchange_sessions_spanned'].max()}")
tr_wide = base[base["date"].isin(wide["date"])]
print(f"   trades taken on those sessions: {len(tr_wide)}, mean {tr_wide['ret'].mean() * 1e4:+.2f} bp")

# without the sessions that touch a hole: performance of the rest
rows = [ctx.row("oprdyn baseline", base)]
bad_dates = set(G.loc[G["gt5"] | (G["cat"] != "ok"), "date"]) | set(sp["date"]) | set(wide["date"])
clean = base[~base["date"].isin(bad_dates)]
rows.append(ctx.row(f"same, trades of the {len(bad_dates)} defective sessions removed (P&L 0 those days)", clean))
print(E.table(rows))

# ---- E. EA-like decisions
print("\nE. decision on the first bar of the new M5 bar (first tick of [M, M+5)) instead of 'the M1 bar stamped M must exist'")
rows = [ctx.row("oprdyn (mark needs the M1 bar of minute M)", base)]
ea = ctx.run(mark_mode=1)
rows.append(ctx.row("first bar of [M, M+5), band of the previous bar", ea))
ea2 = ctx.run(mark_mode=1, band_mode=1)
rows.append(ctx.row("first bar of [M, M+5), band of minute M-1", ea2))
b1 = ctx.run(band_mode=1)
rows.append(ctx.row("M1 bar of minute M, band of minute M-1", b1))
print(E.table(rows))
k0 = set(map(tuple, base[["day_idx", "dir", "entry_min", "exit_min"]].values.tolist()))
for name, t in (("first bar of [M, M+5)", ea), ("+ band of M-1", ea2), ("band of M-1 only", b1)):
    k1 = set(map(tuple, t[["day_idx", "dir", "entry_min", "exit_min"]].values.tolist()))
    print(f"   {name:24}: trades only in oprdyn {len(k0 - k1)}, only in the variant {len(k1 - k0)}, common {len(k0 & k1)}")

# ---- F. the sessions the engine skips, the pattern of the holes, and a causal test of the systematic holes
print("\nF. sessions skipped because the first bar comes after 09:31")
for x, (c, miss, nb, first, close) in cat.items():
    if c in ("open_late", "open_0931"):
        print(f"   {x.date()} first bar {first // 60:02d}:{first % 60:02d}, bars {nb} of {close - 570}  ->  {'traded (O = open of 09:31)' if c == 'open_0931' else 'skipped'}")

pat = {}
for di in ok_days:
    close = 960 if d.flatcap[di] > 900 else int(d.flatcap[di]) + 5
    miss = np.flatnonzero(~D.has[di, :close - 570]) + 570
    if len(miss) > 5:
        runs = []; s = miss[0]; p = miss[0]
        for m in miss[1:]:
            if m != p + 1:
                runs.append((s, p)); s = m
            p = m
        runs.append((s, p))
        key = "; ".join(f"{a // 60:02d}:{a % 60:02d}-{b // 60:02d}:{b % 60:02d}" for a, b in runs[:3]) + (" ..." if len(runs) > 3 else "")
        pat.setdefault(key, []).append(days[di])
print("\n   most frequent holes on the valid sessions with more than 5 missing bars:")
for key, lst in sorted(pat.items(), key=lambda kv: -len(kv[1]))[:4]:
    print(f"   {len(lst):3d} sessions  {key:40}  from {min(lst).date()} to {max(lst).date()}")

print("\n   causal test: the same holes are cut out of EVERY session of the file (raw parquet of data/idx_dv, rows removed),")
print("   everything is recomputed (session, sigma, bands, trades); periods where the original file has no such hole are comparable")
import os
df = pd.read_parquet(os.path.join(E.IDX_DV, "US100.parquet"))
assert pd.Timestamp(int(df["ts"].max()), unit="s") < E.HOLDOUT_START
loc = pd.to_datetime(df["ts"], unit="s", utc=True).dt.tz_convert("America/New_York")
mod_all = (loc.dt.hour * 60 + loc.dt.minute).values


def holed(drop):
    keep = np.ones(len(df), bool)
    for a, b in drop:
        keep &= ~((mod_all >= a) & (mod_all <= b))
    dd = L.Data("US100", df[keep].reset_index(drop=True), *L.SPEC["US100"])
    L.apply_calendar(dd)
    return E.Ctx(raw=dd)


rows = [ctx.row("original file", base)]
for label, drop in (("holes 14:15-14:29 and 15:00-15:04 on every session", [(855, 869), (900, 904)]),
                    ("hole 15:15-15:29 on every session", [(915, 929)]),
                    ("hole 15:00-15:04 only", [(900, 904)])):
    cx = holed(drop)
    t = cx.oprdyn()
    rows.append(cx.row(label, t))
    y = pd.DatetimeIndex(t["date"]).year
    yb = pd.DatetimeIndex(base["date"]).year
    cmp_ = pd.DataFrame({"base_n": base.groupby(yb).size(), "base_bp": base.groupby(yb)["ret"].mean() * 1e4,
                         "holed_n": t.groupby(y).size(), "holed_bp": t.groupby(y)["ret"].mean() * 1e4}).round(2)
    sel = cmp_.loc[2015:2023]
    tb = base[yb >= 2015]; th = t[y >= 2015]
    print(f"   {label}: 2015-2023 (years without that hole in the file) base {len(tb)} trades {tb['ret'].mean() * 1e4:+.2f} bp, "
          f"holed {len(th)} trades {th['ret'].mean() * 1e4:+.2f} bp; sum of trade returns {tb['ret'].sum() * 1e4:+.0f} -> {th['ret'].sum() * 1e4:+.0f} bp")
print(E.table(rows))
