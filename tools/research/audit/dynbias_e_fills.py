"""e. Fills and decisions checked by hand from the raw data (US100, paper parameters, 2013-2023).

Nothing of oprlib / oprdyn is used to build the "hand" side:
  * time conversion, trading days, sigma / UB / LB / PC / anchored average: class Hand of dynbias_b_recompute.py
    (raw parquet columns, hand-coded daylight-saving rule, exchange_calendars XNYS, explicit loops);
  * "now" cost model recomputed from its written definition: every recorded spread of a calendar year is multiplied by
    0.50 bp / (median over the 09:30-16:00 bars of that year of spread_at_close / bid_close in bp);
  * the strategy replayed mark by mark exactly as the specification is written:
        decision at mark M on bar M-1 (close c, UB, LB, A of bar M-1), executed at the OPEN of bar M,
        buy = bid open + spread at the open, sell = bid open, exit evaluated before the entry,
        everything closed at the open of the 15:59 bar (12:55 on a 13:00 close).

Part 1  the hand "now" spreads against the engine's, bar by bar.
Part 2  the complete hand trade list against the engine's trade list (every trade, not a sample).
Part 3  30 random trades printed with the raw numbers they come from.
Part 4  sizing and daily returns by hand against oprdyn.daily_returns / perf.

usage: dynbias_e_fills.py [seed=20261223]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B
from dynbias_b_recompute import Hand

L, Dn = B.L, B.Dn


def hhmm(m):
    return f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def hand_now_factor(cols, target_bps=0.50):
    """Per-bar multiplier of the recorded spreads, from the written definition of the 'now' cost model."""
    dnum, mod = B.ny_local(cols["ts"])
    year = dnum.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
    sess = (mod >= 570) & (mod < 960)
    f = np.zeros(len(mod)); med = {}
    for y in np.unique(year):
        m = sess & (year == y)
        med[int(y)] = float(np.median(cols["sc"][m] / cols["c"][m] * 1e4)) if m.any() else 0.0
        if med[int(y)] > 0.05:
            f[year == y] = target_bps / med[int(y)]
    return f, med, year


def replay_day(H, k, so, sc, strict):
    """Trades of local day k replayed from the specification. strict=True: a mark is only used when both bar M-1 and
    bar M exist; strict=False: when bar M-1 is missing the last existing bar is used (what the engine does)."""
    hv = H.day_values(k)
    if hv is None:
        return []
    cols = H.cols
    mins, rows, A = H.anchored(k)
    flat = 775 if H.I.day[k] in H.early else 959
    idx = {int(m): q for q, m in enumerate(mins)}
    pos = 0; out = []; cur = None
    log = []
    for M in B.MARKS:
        if M >= flat:
            break
        if M not in idx:                    # no bar at the mark: no open to trade at
            continue
        q = idx.get(M - 1) if strict else (idx[M] - 1 if idx[M] > 0 else None)
        if q is None:
            continue
        pm = int(mins[q])
        c = cols["c"][rows[q]]; ub = hv["ub"][pm - 570]; lb = hv["lb"][pm - 570]; a = A[q]
        i = rows[idx[M]]
        bid = cols["o"][i]; ask = bid + so[i]
        if pos == 1 and (c < ub or c < a):
            cur.update(exit_min=M, exit=bid, reason=4, x=dict(c=c, ub=ub, lb=lb, a=a, bid=bid, so=so[i], row=i)); out.append(cur); pos = 0
        elif pos == -1 and (c > lb or c > a):
            cur.update(exit_min=M, exit=ask, reason=4, x=dict(c=c, ub=ub, lb=lb, a=a, bid=bid, so=so[i], row=i)); out.append(cur); pos = 0
        if pos == 0 and ub == ub and lb == lb:
            e = 0
            if c > ub and c > a:
                e = 1
            elif c < lb and c < a:
                e = -1
            if e != 0:
                pos = e
                cur = dict(k=k, dir=e, entry_min=M, fill=ask if e == 1 else bid, e=dict(c=c, ub=ub, lb=lb, a=a, bid=bid, so=so[i], row=i, dec_min=pm))
    if pos != 0:
        later = [q for q, m in enumerate(mins) if m >= flat]
        if later:
            i = rows[later[0]]
            px = cols["o"][i] if pos == 1 else cols["o"][i] + so[i]
            cur.update(exit_min=int(mins[later[0]]), exit=px, reason=3, x=dict(bid=cols["o"][i], so=so[i], row=i))
        else:                               # the data of the day stop before the flat time
            i = rows[-1]
            px = cols["c"][i] if pos == 1 else cols["c"][i] + sc[i]
            cur.update(exit_min=int(mins[-1]), exit=px, reason=5, x=dict(bid=cols["c"][i], so=sc[i], row=i))
        out.append(cur)
    return out


def main(seed=20261223):
    cols = B.raw_cols()
    E = B.engine("now")
    S, d, dn, tr = E["S"], E["d"], E["dn"], E["tr"]
    days = d.days

    # ------------------------------------------------------------------------------------------------ Part 1
    f, med, year = hand_now_factor(cols)
    so_h = cols["so"] * f; sc_h = cols["sc"] * f
    print("Part 1 - 'now' cost model by hand. Median session spread per year (bp):", {y: round(v, 3) for y, v in med.items()})
    for name, mine, eng in (("so", so_h, dn.so), ("sc", sc_h, dn.sc), ("sh", cols["sh"] * f, dn.sh), ("sl", cols["sl"] * f, dn.sl)):
        m = year >= 2013
        print(f"   {name}: bars of 2013-2023 {int(m.sum())}, largest |hand - engine| = {np.abs(mine[m] - eng[m]).max():.2e} price units, identical bars {np.mean(mine[m] == eng[m]) * 100:.2f}%")

    # ------------------------------------------------------------------------------------------------ Part 2
    H = Hand(cols, tolerant=True)
    _dv = H.day_values; memo = {}
    H.day_values = lambda k: memo[k] if k in memo else memo.setdefault(k, _dv(k))     # same values, computed once per day
    first = int(np.searchsorted(days, np.datetime64(B.START)))
    print("\nPart 2 - complete replay of the specification against the engine (every day of 2013-2023)")
    for strict in (False, True):
        hand = []
        for k in H.valid:
            if k >= first:
                hand += replay_day(H, k, so_h, sc_h, strict)
        hk = {(t["k"], t["entry_min"]): t for t in hand}
        ek = {(int(r.day_idx), int(r.entry_min)): r for r in tr.itertuples()}
        both = sorted(set(hk) & set(ek))
        only_h = sorted(set(hk) - set(ek)); only_e = sorted(set(ek) - set(hk))
        nd = 0; mx_fill = 0.0; mx_exit = 0.0; diff = []
        for key in both:
            h, e = hk[key], ek[key]
            same = h["dir"] == e.dir and h["exit_min"] == e.exit_min and h["reason"] == e.reason
            mx_fill = max(mx_fill, abs(h["fill"] - e.fill))
            if same:
                mx_exit = max(mx_exit, abs(h["exit"] - e.exit))
            if not same or abs(h["fill"] - e.fill) > 1e-9 or abs(h["exit"] - e.exit) > 1e-9:
                nd += 1; diff.append(key)
        label = "literal spec (a mark needs bar M-1 AND bar M)" if strict else "spec + 'last existing bar when bar M-1 is missing'"
        print(f"   {label}: hand {len(hand)} trades, engine {len(tr)}; same (day, entry mark) {len(both)}; hand only {len(only_h)}; engine only {len(only_e)}; "
              f"of the common ones, different direction / exit mark / reason / price: {nd}; largest |fill difference| {mx_fill:.2e}, largest |exit price difference| {mx_exit:.2e}")
        if strict and (only_h or only_e or diff):
            show = [(str(days[k]), hhmm(m)) for k, m in (only_e + only_h + diff)[:12]]
            print(f"      days concerned (all have missing minutes): {sorted(set(x[0] for x in [(str(days[k]), 0) for k, m in only_e + only_h + diff]))[:25]}")
        if not strict:
            hand_ref = hand; hk_ref = hk
            hret = np.array([t["dir"] * (t["exit"] - t["fill"]) / t["fill"] for t in hand])
            print(f"   hand: average trade {hret.mean() * 1e4:.4f} bp, engine {tr.ret.mean() * 1e4:.4f} bp; sum of returns hand {hret.sum():.8f}, engine {tr.ret.sum():.8f}")

    # ------------------------------------------------------------------------------------------------ Part 3
    rng = np.random.default_rng(seed)
    pick = np.sort(rng.choice(len(tr), 30, replace=False))
    print("\nPart 3 - 30 random trades, raw numbers (prices of the raw parquet; spread = recorded spread x year factor)")
    print("  #  date        dir | decision bar: close      UB         LB         A      | entry bar: bid open  rec.spread  x factor = spread | fill hand   fill engine | exit  why   bar: bid open/close  spread | exit hand   exit engine | ret bp hand/engine")
    nok = 0
    for n, j in enumerate(pick):
        r = tr.iloc[j]
        h = hk_ref[(int(r.day_idx), int(r.entry_min))]
        e = h["e"]; x = h["x"]
        ok = (h["fill"] == r.fill) and (h["exit"] == r.exit) and h["exit_min"] == r.exit_min and h["dir"] == r["dir"]
        nok += ok
        # the raw rows really are the minutes claimed (independent time conversion)
        _, m_in = B.ny_local(cols["ts"][e["row"]:e["row"] + 1]); _, m_out = B.ny_local(cols["ts"][x["row"]:x["row"] + 1])
        assert m_in[0] == r.entry_min and m_out[0] == r.exit_min and cols["ts"][e["row"]] == r.entry_ts and cols["ts"][x["row"]] == r.exit_ts
        cond = (e["c"] > e["ub"] and e["c"] > e["a"]) if h["dir"] == 1 else (e["c"] < e["lb"] and e["c"] < e["a"])
        assert cond
        hret = h["dir"] * (h["exit"] - h["fill"]) / h["fill"]
        print(f" {n + 1:2d}  {days[int(r.day_idx)]}  {int(r['dir']):+d} | {hhmm(e['dec_min'])} {e['c']:10.3f} {e['ub']:10.3f} {e['lb']:10.3f} {e['a']:10.3f} | {hhmm(r.entry_min)} {e['bid']:10.3f}  "
              f"{cols['so'][e['row']]:6.3f} x {f[e['row']]:.4f} = {e['so']:6.4f} | {h['fill']:10.4f}  {r.fill:10.4f} | {hhmm(h['exit_min'])} {L.REASONS[h['reason']]:>8}  {x['bid']:10.3f}  {x['so']:6.4f} | "
              f"{h['exit']:10.4f}  {r.exit:10.4f} | {hret * 1e4:+8.3f} / {r.ret * 1e4:+8.3f}  {'OK' if ok else 'DIFFERENT'}")
    print(f"   {nok} of 30 trades identical to the last digit (entry fill, exit price, exit mark, direction)")
    lo = tr[tr["dir"] == 1]; sh = tr[tr["dir"] == -1]
    print(f"   side of the book: {len(lo)} longs bought at bid open + spread (fill > bid open on {np.mean(lo.fill.values >= cols['o'][np.searchsorted(cols['ts'], lo.entry_ts.values)]) * 100:.0f}%), "
          f"{len(sh)} shorts sold at the bid open (fill == bid open on {np.mean(sh.fill.values == cols['o'][np.searchsorted(cols['ts'], sh.entry_ts.values)]) * 100:.0f}%)")

    # ------------------------------------------------------------------------------------------------ Part 4
    print("\nPart 4 - sizing and daily returns by hand")
    for name, (a, b) in (("DESIGN 2013-2019", L.DESIGN), ("VALID 2020-2023", L.VALID), ("2013-2023", (B.START, B.END))):
        ka = int(np.searchsorted(days, np.datetime64(a))); kb = int(np.searchsorted(days, np.datetime64(b)))
        vd = [k for k in H.valid if ka <= k < kb]
        dr = {k: 0.0 for k in vd}
        nt = 0; rets = []
        for t in hand_ref:
            if ka <= t["k"] < kb:
                vol = H.day_values(t["k"])["vol"]
                expo = min(4.0, 0.02 / vol)
                r_ = t["dir"] * (t["exit"] - t["fill"]) / t["fill"]
                dr[t["k"]] += expo * r_; nt += 1; rets.append(r_)
        x = np.array([dr[k] for k in vd])
        sharpe = x.mean() / x.std(ddof=1) * np.sqrt(252)
        m = dn.subset(a, b)
        te = Dn.run_dyn(S, E["ub"], E["lb"], days_mask=m, **B.PAPER)
        de = Dn.daily_returns(te, S, "vol", days_mask=m, target=0.02, max_lev=4.0)
        pe = Dn.perf(de)
        print(f"   {name}: hand {nt} trades, {np.mean(rets) * 1e4:+.2f} bp per trade, {len(x)} days, Sharpe {sharpe:.3f} | engine {len(te)} trades, {te.ret.mean() * 1e4:+.2f} bp, {pe['days']} days, Sharpe {pe['sharpe']} "
              f"| largest |daily return difference| {np.abs(x - de.values).max():.2e}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20261223)
