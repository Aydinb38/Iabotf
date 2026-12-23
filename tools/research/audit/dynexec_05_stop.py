"""dynexec 05 - protective stop at K x sigma_d x price from the entry (K = 0.5, 1, 2), executed inside the minute bars
by oprdyn itself (stop_dist = K * S.daily_vol(14) * S.O).

For each K: performance, how often the stop is hit, the worst trade in units of sigma_d, and whether a gap ever jumps
the stop (fill at the open of a bar beyond the level).  A worst-case bound is added: every stop filled at the extreme
of the bar that triggered it instead of at the level.

    python3 tools/research/audit/dynexec_05_stop.py
"""
import numpy as np
import pandas as pd

import dynexec_engine as E

ctx = E.Ctx()
S = ctx.S
v = ctx.view()
dvol = ctx.dvol


def add_cols(tr, K):
    tr = tr.copy()
    d = tr["day_idx"].values
    tr["sig"] = dvol[d]
    tr["ret_sig"] = tr["ret"] / tr["sig"]
    tr["out_idx"] = np.searchsorted(v["ts"], tr["exit_ts"].values)
    assert (v["ts"][tr["out_idx"].values] == tr["exit_ts"].values).all()
    if K is None:
        tr["stop"] = np.nan
    else:
        tr["stop"] = tr["fill"] - tr["dir"] * K * dvol[d] * S.O[d]
    return tr


rows = []
detail = []
runs = {}
for K in (None, 0.5, 1.0, 2.0):
    tr = ctx.oprdyn() if K is None else ctx.oprdyn(stop_dist=K * dvol * S.O)
    tr = add_cols(tr, K)
    runs[K] = tr
    label = "no stop (paper)" if K is None else f"stop at {K} x sigma_d"
    r = ctx.row(label, tr)
    rows.append(r)
    for name, (a, b) in E.PERIODS.items():
        t = tr[(tr["date"] >= a) & (tr["date"] < b)]
        st = t[t["reason"] == 1]
        oi = st["out_idx"].values
        is_long = st["dir"].values == 1
        ob = v["o"][oi]
        ask_open = ob + v["so"][oi]
        # gap: the bar opens beyond the stop (bid for a long, ask for a short) -> filled at that open, not at the stop
        gap = np.where(is_long, ob <= st["stop"].values, ask_open >= st["stop"].values)
        beyond = np.where(is_long, st["stop"].values - st["exit"].values, st["exit"].values - st["stop"].values) / st["fill"].values * 1e4
        same_bar = (st["out_idx"].values == st["in_idx"].values)
        # worst case: filled at the extreme of the trigger bar
        ext = np.where(is_long, v["l"][oi], v["h"][oi] + v["sh"][oi])
        ret_ext = st["dir"].values * (ext - st["fill"].values) / st["fill"].values
        extra_bp = (st["ret"].values - ret_ext) * 1e4
        worst_ext = (ret_ext / st["sig"].values).min() if len(st) else np.nan
        w = t.loc[t["ret_sig"].idxmin()]
        wb = t.loc[t["ret"].idxmin()]
        over = np.where(is_long, st["stop"].values - v["l"][oi], v["h"][oi] + v["sh"][oi] - st["stop"].values) / st["fill"].values * 1e4
        detail.append(dict(variant=label, period=name, trades=len(t), stops=len(st), stop_pct=round(100 * len(st) / len(t), 1),
                           stop_on_entry_bar=int(same_bar.sum()), gaps=int(gap.sum()),
                           max_gap_bp=round(float(beyond.max()), 2) if len(st) else 0.0,
                           worst_ret_sig=round(float(w["ret_sig"]), 3), its_bp=round(float(w["ret"] * 1e4), 1),
                           its_date=str(pd.Timestamp(w["date"]).date()), its_reason=int(w["reason"]),
                           worst_ret_bp=round(float(wb["ret"] * 1e4), 1), its_sig=round(float(wb["ret_sig"]), 3),
                           date_bp=str(pd.Timestamp(wb["date"]).date()),
                           mean_ret_sig_stopped=round(float(st["ret_sig"].mean()), 3) if len(st) else np.nan,
                           bar_beyond_stop_bp_mean=round(float(over.mean()), 2) if len(st) else 0.0,
                           bar_beyond_stop_bp_max=round(float(over.max()), 1) if len(st) else 0.0,
                           bound_worst_ret_sig=round(float(min(worst_ext, t.loc[t["reason"] != 1, "ret_sig"].min())), 3) if len(st) else round(float(t["ret_sig"].min()), 3)))
print(E.table(rows))
with pd.option_context("display.width", 280, "display.max_columns", 40):
    print()
    print(pd.DataFrame(detail).to_string(index=False))

# distribution of the adverse excursion of the paper trades (no stop), in units of sigma_d
base = runs[None]
mae_sig = base["mae"] / base["sig"]
print("\nPaper trades (no stop): adverse excursion from the entry / sigma_d  (mae is measured on bid lows for a long, ask highs for a short)")
for name, (a, b) in E.PERIODS.items():
    m = (base["date"] >= a) & (base["date"] < b)
    x = mae_sig[m]
    print(f"  {name:6}: median {x.median():.3f}, p90 {x.quantile(0.9):.3f}, p99 {x.quantile(0.99):.3f}, max {x.max():.3f}; "
          f"share >= 0.5: {100 * (x >= 0.5).mean():.1f} %, >= 1: {100 * (x >= 1).mean():.1f} %, >= 2: {100 * (x >= 2).mean():.2f} %")
    r = base.loc[m, "ret_sig"]
    print(f"          trade return / sigma_d: min {r.min():.3f}, p1 {r.quantile(0.01):.3f}, p5 {r.quantile(0.05):.3f}, median {r.median():.3f}, p95 {r.quantile(0.95):.3f}, max {r.max():.3f}")

print("\nThe 5 worst trades without stop (return / sigma_d)")
w = base.nsmallest(5, "ret_sig")[["date", "dir", "entry_min", "exit_min", "reason", "ret", "sig", "ret_sig", "mae"]].copy()
w["ret_bp"] = (w["ret"] * 1e4).round(1); w["mae_bp"] = (w["mae"] * 1e4).round(1); w["sig_pct"] = (w["sig"] * 100).round(2)
print(w[["date", "dir", "entry_min", "exit_min", "reason", "ret_bp", "mae_bp", "sig_pct", "ret_sig"]].to_string(index=False))

# what happens to the trades that the stop cuts: would they have come back?
print("\nTrades stopped at K: what the same trade made without the stop (paper exit), mean bp")
key = ["day_idx", "in_idx"]
b = base.set_index(key)
for K in (0.5, 1.0, 2.0):
    st = runs[K][runs[K]["reason"] == 1].set_index(key)
    common = st.index.intersection(b.index)
    kept = b.loc[common, "ret"] * 1e4
    got = st.loc[common, "ret"] * 1e4
    print(f"  K={K}: {len(st)} stops, {len(common)} of them on a trade that exists in the paper run; with stop {got.mean():.1f} bp, without {kept.mean():.1f} bp; "
          f"{100 * (kept > got).mean():.0f} % would have ended better without the stop; trades in the stop run {len(runs[K])} vs {len(base)}")

# worst case for the stop fills: every stop filled at the extreme of the bar that triggered it (bid low for a long,
# ask high for a short).  The following trades are unchanged (the position is closed in both cases).
print("\nPerformance when every stop is filled at the extreme of its trigger bar instead of at the level (upper bound of the slippage)")
rows2 = []
for K in (0.5, 1.0, 2.0):
    t = runs[K].copy()
    st = (t["reason"] == 1).values
    oi = t["out_idx"].values
    ext = np.where(t["dir"].values == 1, v["l"][oi], v["h"][oi] + v["sh"][oi])
    t.loc[st, "exit"] = ext[st]
    t["ret"] = t["dir"] * (t["exit"] - t["fill"]) / t["fill"]
    rows2.append(ctx.row(f"stop at {K} x sigma_d, fills at the level (oprdyn)", runs[K]))
    rows2.append(ctx.row(f"stop at {K} x sigma_d, fills at the bar extreme", t))
print(E.table(rows2))
