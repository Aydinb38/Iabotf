"""Execution-realism audit of the "OPR dynamique" (tools/research/oprdyn.py) - shared code of the dynexec_* files.

oprlib / oprdyn are imported read-only and never modified.  Only data/idx_dv (design + validation, last bar 2023-12-29)
is opened: load() refuses a file that contains a bar dated 2024 or later.

Two independent re-implementations of the paper configuration live here, so that every execution variant is measured
twice with code that shares nothing but the input arrays:

  sim()      numba bar loop.  With the default switches it reproduces oprdyn._sim_dyn trade by trade (checked by
             dynexec_00_parity.py, exact equality of the fills).  Switches:
               delay       fills of the mark decisions at the open of the first bar >= M + delay minutes
               delay_flat  1 = the end-of-session close is late by the same number of minutes (needs the view to extend
                           past 16:00), 0 = it stays on the 15:59 bar
               avg_mode    0 anchored average of the M1 (H+L+C)/3 (oprdyn), 1 (H+L+C)/3 of the completed M5 bars,
                           2 M5 closes only, 3 M1 closes only
               fill_mode   0 open of the bar, 1 "worst of the first 15 seconds": buy at open + 0.25 x (high - open),
                           sell at open - 0.25 x (open - low)
               slip_bps    adverse slippage of every fill, 1/10000 of the price
               mark_mode   0 the decision needs a minute bar stamped exactly M (oprdyn), 1 the decision is taken on the
                           first bar of [M, M+5) = first tick of the new M5 bar (what an Expert Advisor does)
               band_mode   0 band of the minute of the previous existing bar (oprdyn), 1 band of minute M-1 (spec)
             the spread paid by a buy fill is whatever array is passed as `spb` (recorded, rescaled, 5-minute maximum).
  ref_run()  plain Python, one decision per half-hour mark on dense day x minute matrices (no bar loop, no numba).

Nothing in this file writes anything.
"""
import os
import sys

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(_k, "1")           # shared machine: one core per audit process

import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.dirname(HERE)
if RESEARCH not in sys.path:
    sys.path.insert(0, RESEARCH)

import oprlib as L  # noqa: E402
import oprdyn as Dn  # noqa: E402

IDX_DV = os.path.join(L.ROOT, "data", "idx_dv")
HOLDOUT_START = pd.Timestamp("2024-01-01")
PERIODS = {"DESIGN": L.DESIGN, "VALID": L.VALID}
PAPER = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)     # configuration under audit
TARGET_BPS = 0.50
OPEN_MIN, SESS_END, FIRST, STEP, FLAT = 570, 960, 600, 30, 959
VIEW_END = 965                # the late end-of-session fills need the bars of 16:00 .. 16:04


# ---------------------------------------------------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------------------------------------------------
def load_raw(symbol="US100"):
    """Data of data/idx_dv with the recorded spreads; refuses anything that reaches the holdout."""
    assert os.path.basename(IDX_DV) == "idx_dv"
    d = L.load(symbol, idx_dir=IDX_DV)
    last = pd.Timestamp(int(d.ts[-1]), unit="s")
    if last >= HOLDOUT_START:
        raise RuntimeError(f"holdout data in {IDX_DV}: last bar {last}")
    return d


@njit(cache=True)
def window_max(ts, x, half):
    """max of x over the bars whose open time is within +/- half seconds of the bar (two pointers, ts ascending)."""
    n = len(ts)
    out = np.empty(n, np.float64)
    lo = 0
    hi = 0
    for i in range(n):
        while ts[lo] < ts[i] - half:
            lo += 1
        if hi < i:
            hi = i
        while hi + 1 < n and ts[hi + 1] <= ts[i] + half:
            hi += 1
        m = x[lo]
        for j in range(lo + 1, hi + 1):
            if x[j] > m:
                m = x[j]
        out[i] = m
    return out


class Ctx:
    """Everything a variant needs: data with a cost model, oprdyn session, band matrices, views, exposure."""

    def __init__(self, symbol="US100", model="now", target_bps=TARGET_BPS, raw=None):
        self.raw = raw if raw is not None else load_raw(symbol)
        self.dn = L.with_costs(self.raw, model, target_bps=target_bps)
        d = self.dn
        self.S = Dn.Session(d)
        self.days = pd.DatetimeIndex(d.days.astype("datetime64[ns]"))
        self.nd = len(d.days)
        self.masks = {k: d.subset(a, b) for k, (a, b) in PERIODS.items()}
        self.mask_all = d.subset(L.DESIGN[0], L.VALID[1])
        sg = self.S.sigma(14)
        hi = np.fmax(self.S.O, self.S.prev_close)
        lo = np.fmin(self.S.O, self.S.prev_close)
        self.sg = sg
        self.UB = np.ascontiguousarray(hi[:, None] * (1.0 + sg))        # same expressions as Session.noise_bands
        self.LB = np.ascontiguousarray(lo[:, None] * (1.0 - sg))
        self.dvol = self.S.daily_vol(14)
        self.lev = np.nan_to_num(np.minimum(4.0, 0.02 / self.dvol), nan=0.0)
        self._sp = {}

    # -- arrays ------------------------------------------------------------------------------------------------------
    def view(self, end=SESS_END):
        return self.dn.view(OPEN_MIN, end)

    def sel(self, end=SESS_END):
        return (self.dn.mod >= OPEN_MIN) & (self.dn.mod < end)

    def spread(self, kind="open", end=SESS_END):
        """Spread paid by a buy filled at the open of each bar of the view.
        'open'  spread recorded at the open of the minute (oprdyn);
        'max5o' maximum of the open spreads of the 5 minutes m-2 .. m+2;
        'max5'  maximum of the four recorded spreads (open, high, low, close) of the 5 minutes m-2 .. m+2."""
        key = (kind, end)
        if key not in self._sp:
            d = self.dn
            if kind == "open":
                full = d.so
            elif kind == "max5o":
                full = window_max(d.ts, d.so, 120)
            elif kind == "max5":
                full = window_max(d.ts, np.maximum(np.maximum(d.so, d.sh), np.maximum(d.sl, d.sc)), 120)
            else:
                raise ValueError(kind)
            self._sp[key] = np.ascontiguousarray(full[self.sel(end)])
        return self._sp[key]

    def flatcap(self, mask=None):
        m = self.mask_all if mask is None else mask
        return np.where(m, self.dn.flatcap, -1).astype(np.int64)

    # -- running -----------------------------------------------------------------------------------------------------
    def oprdyn(self, mask=None, **kw):
        """The engine under audit, paper configuration."""
        p = dict(PAPER)
        p.update(kw)
        ub, lb = self.S.noise_bands(14, 1.0)
        return Dn.run_dyn(self.S, ub, lb, days_mask=self.mask_all if mask is None else mask, **p)

    def run(self, mask=None, spread="open", delay=0, delay_flat=0, avg_mode=0, fill_mode=0, slip_bps=0.0, mark_mode=0,
            band_mode=0, UB=None, LB=None):
        end = VIEW_END if (delay_flat and delay > 0) else SESS_END
        v = self.view(end)
        spb = self.spread(spread, end) if isinstance(spread, str) else np.ascontiguousarray(spread, dtype=np.float64)
        assert len(spb) == len(v["o"])
        res = sim(v["i0"], v["i1"], v["mod"], v["o"], v["h"], v["l"], v["c"], spb, v["sc"],
                  self.UB if UB is None else UB, self.LB if LB is None else LB, self.flatcap(mask),
                  OPEN_MIN, SESS_END, FIRST, STEP, FLAT, int(delay), int(delay_flat), int(avg_mode), int(fill_mode),
                  float(slip_bps), int(mark_mode), int(band_mode))
        return frame(res, self.dn, v)

    # -- measuring ---------------------------------------------------------------------------------------------------
    def measure(self, tr, period):
        """Trades, mean bp per trade and Sharpe (exposure min(4, 2 % / sigma_d)) of one period, with oprdyn's own
        daily_returns / perf / trade_stats."""
        a, b = PERIODS[period]
        m = self.masks[period]
        sub = tr[(tr["date"] >= a) & (tr["date"] < b)]
        dr = Dn.daily_returns(tr, self.S, "vol", days_mask=m, target=0.02, max_lev=4.0)
        pf = Dn.perf(dr)
        ts = Dn.trade_stats(sub)
        sd = dr.std()
        return dict(n=int(ts.get("n", 0)), bp=float(sub["ret"].mean() * 1e4) if len(sub) else 0.0,
                    sharpe=float(dr.mean() / sd * np.sqrt(252)) if sd > 0 else 0.0, cagr=float(pf.get("cagr", 0.0)),
                    dd=float(pf.get("dd", 0.0)), win=float(ts.get("win", 0.0)), t=float(ts.get("t", 0.0)))

    def row(self, label, tr):
        de = self.measure(tr, "DESIGN")
        va = self.measure(tr, "VALID")
        return dict(variant=label, D_n=de["n"], D_bp=round(de["bp"], 2), D_sharpe=round(de["sharpe"], 2),
                    D_cagr=de["cagr"], D_dd=de["dd"], V_n=va["n"], V_bp=round(va["bp"], 2), V_sharpe=round(va["sharpe"], 2),
                    V_cagr=va["cagr"], V_dd=va["dd"])


def table(rows, extra=()):
    cols = ["variant", "D_n", "D_bp", "D_sharpe", "D_cagr", "D_dd", "V_n", "V_bp", "V_sharpe", "V_cagr", "V_dd"] + list(extra)
    df = pd.DataFrame(rows)[cols]
    with pd.option_context("display.width", 250, "display.max_columns", 40, "display.max_colwidth", 70):
        return df.to_string(index=False)


def frame(res, data, v):
    t_day, t_dir, t_in, t_out, t_fin, t_fout, t_reason, t_mark = res
    tr = pd.DataFrame({
        "date": data.days[t_day].astype("datetime64[ns]"), "dir": t_dir, "entry_min": v["mod"][t_in], "exit_min": v["mod"][t_out],
        "fill": t_fin, "exit": t_fout, "reason": t_reason, "day_idx": t_day, "in_idx": t_in, "out_idx": t_out,
        "entry_ts": v["ts"][t_in], "exit_ts": v["ts"][t_out], "mark": t_mark,
    })
    tr["ret"] = tr["dir"] * (tr["exit"] - tr["fill"]) / tr["fill"]
    return tr


# ---------------------------------------------------------------------------------------------------------------------
# engine 1: numba bar loop
# ---------------------------------------------------------------------------------------------------------------------
@njit(cache=True)
def sim(i0, i1, mod, o, h, l, c, spb, sc, UB, LB, flatcap, open_min, sess_end, first, step, flat_time,
        delay, delay_flat, avg_mode, fill_mode, slip_bps, mark_mode, band_mode):
    nd = len(i0)
    cap = 16
    for d in range(nd):
        cap += max(0, (i1[d] - i0[d]) // step + 2)
    t_day = np.empty(cap, np.int64); t_dir = np.empty(cap, np.int8); t_in = np.empty(cap, np.int64); t_out = np.empty(cap, np.int64)
    t_fin = np.empty(cap, np.float64); t_fout = np.empty(cap, np.float64); t_reason = np.empty(cap, np.int8)
    t_mark = np.empty(cap, np.int64)
    nt = 0
    kf = delay if delay_flat > 0 else 0
    for d in range(nd):
        a = i0[d]; b = i1[d]
        if b <= a or flatcap[d] <= first:
            continue
        if mod[a] > open_min + 1:                    # no clean session open (same rule as oprdyn)
            continue
        flat = flat_time if flatcap[d] > flat_time else flatcap[d]
        pos = 0; fin = 0.0; in_idx = 0; in_mark = 0
        pend_exit = False; pend_entry = 0; pend_min = 0; pend_mark = 0
        last_mark = -1
        s1 = 0.0; n1 = 0.0; s1c = 0.0                # M1 sums: (H+L+C)/3 and closes
        b5 = -1; h5 = 0.0; l5 = 0.0; c5 = 0.0        # M5 bar being built
        s5 = 0.0; s5c = 0.0; n5 = 0.0                # sums over the completed M5 bars
        last_i = a
        for i in range(a, b):
            m = mod[i]
            last_i = i
            bk = (m - open_min) // 5
            if b5 >= 0 and bk != b5:                 # the previous M5 bar is complete
                s5 += (h5 + l5 + c5) / 3.0; s5c += c5; n5 += 1.0; b5 = -1
            ob = o[i]
            slip = slip_bps * 1e-4 * ob
            if fill_mode == 1:
                buy = ob + 0.25 * (h[i] - ob) + spb[i] + slip
                sell = ob - 0.25 * (ob - l[i]) - slip
            else:
                buy = ob + spb[i] + slip
                sell = ob - slip
            # ---- end of the session
            if m >= flat + kf:
                if pos != 0:
                    t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fin[nt] = fin
                    t_fout[nt] = sell if pos == 1 else buy; t_reason[nt] = 3; t_mark[nt] = in_mark; nt += 1; pos = 0
                break
            # ---- a late fill decided at an earlier mark comes first (only possible when delay > 0)
            if (pend_exit or pend_entry != 0) and m >= pend_min:
                if pend_exit:
                    t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fin[nt] = fin
                    t_fout[nt] = sell if pos == 1 else buy; t_reason[nt] = 4; t_mark[nt] = in_mark; nt += 1; pos = 0
                    pend_exit = False
                if pend_entry != 0:
                    pos = pend_entry; in_idx = i; in_mark = pend_mark
                    fin = buy if pos == 1 else sell
                    pend_entry = 0
            # ---- decision of a half-hour mark, taken with the bars before this one
            if i > a and m >= first and m < sess_end and m < flat:
                mk = first + ((m - first) // step) * step
                is_mark = (m == mk) if mark_mode == 0 else (m - mk < 5)
                if is_mark and mk > last_mark:
                    last_mark = mk
                    pc = c[i - 1]
                    kb = mod[i - 1] - open_min if band_mode == 0 else mk - 1 - open_min
                    pu = UB[d, kb]; pl = LB[d, kb]
                    if avg_mode == 0:
                        av = s1 / n1 if n1 > 0.0 else np.nan
                    elif avg_mode == 1:
                        av = s5 / n5 if n5 > 0.0 else np.nan
                    elif avg_mode == 2:
                        av = s5c / n5 if n5 > 0.0 else np.nan
                    else:
                        av = s1c / n1 if n1 > 0.0 else np.nan
                    will_flat = pos == 0
                    if pos == 1 and (pc < pu or pc < av):
                        pend_exit = True; will_flat = True
                    elif pos == -1 and (pc > pl or pc > av):
                        pend_exit = True; will_flat = True
                    if will_flat and pu == pu and pl == pl:
                        if pc > pu and pc > av:
                            pend_entry = 1
                        elif pc < pl and pc < av:
                            pend_entry = -1
                    if pend_exit or pend_entry != 0:
                        pend_min = m + delay; pend_mark = mk
            # ---- fills of the decision just taken (delay = 0: same bar)
            if (pend_exit or pend_entry != 0) and m >= pend_min:
                if pend_exit:
                    t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fin[nt] = fin
                    t_fout[nt] = sell if pos == 1 else buy; t_reason[nt] = 4; t_mark[nt] = in_mark; nt += 1; pos = 0
                    pend_exit = False
                if pend_entry != 0:
                    pos = pend_entry; in_idx = i; in_mark = pend_mark
                    fin = buy if pos == 1 else sell
                    pend_entry = 0
            # ---- the bar that just traded enters the anchored averages
            s1 += (h[i] + l[i] + c[i]) / 3.0; s1c += c[i]; n1 += 1.0
            if b5 < 0:
                b5 = bk; h5 = h[i]; l5 = l[i]; c5 = c[i]
            else:
                if h[i] > h5: h5 = h[i]
                if l[i] < l5: l5 = l[i]
                c5 = c[i]
        if pos != 0:      # no bar at the flat time: close on the last bar of the view (oprdyn's reason 5)
            xp = c[last_i] if pos == 1 else c[last_i] + sc[last_i]
            t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = last_i; t_fin[nt] = fin; t_fout[nt] = xp
            t_reason[nt] = 5; t_mark[nt] = in_mark; nt += 1
    return (t_day[:nt], t_dir[:nt], t_in[:nt], t_out[:nt], t_fin[:nt], t_fout[:nt], t_reason[:nt], t_mark[:nt])


# ---------------------------------------------------------------------------------------------------------------------
# engine 2: plain Python on dense matrices, one decision per mark (independent check of engine 1)
# ---------------------------------------------------------------------------------------------------------------------
class Dense:
    """Day x minute matrices of the view (NaN = no bar)."""

    def __init__(self, ctx, spread="open", end=VIEW_END):
        v = ctx.view(end)
        nd = ctx.nd
        n = end - OPEN_MIN
        cnt = v["i1"] - v["i0"]
        day = np.repeat(np.arange(nd), cnt)
        k = (v["mod"] - OPEN_MIN).astype(np.int64)
        self.n = n
        self.idx = np.full((nd, n), -1, np.int64)
        self.idx[day, k] = np.arange(len(k))
        for name, arr in (("o", v["o"]), ("h", v["h"]), ("l", v["l"]), ("c", v["c"]), ("sc", v["sc"]),
                          ("spb", ctx.spread(spread, end))):
            M = np.full((nd, n), np.nan)
            M[day, k] = arr
            setattr(self, name, M)
        self.has = self.idx >= 0


def ref_run(ctx, dense, mask=None, delay=0, delay_flat=0, avg_mode=0, fill_mode=0, slip_bps=0.0, mark_mode=0, band_mode=0):
    """Mark-driven reference.  Same rules as sim(), written without a bar loop."""
    D = dense
    flatcap = ctx.flatcap(mask)
    kf = delay if delay_flat else 0
    last_col = (VIEW_END if kf > 0 else SESS_END) - OPEN_MIN          # bars the variant may use
    rows = []

    def buy(d, k):
        ob = D.o[d, k]
        return ob + (0.25 * (D.h[d, k] - ob) if fill_mode == 1 else 0.0) + D.spb[d, k] + slip_bps * 1e-4 * ob

    def sell(d, k):
        ob = D.o[d, k]
        return ob - (0.25 * (ob - D.l[d, k]) if fill_mode == 1 else 0.0) - slip_bps * 1e-4 * ob

    def first_bar(d, k0, k1):
        """first existing bar with k0 <= column < k1, or -1"""
        if k0 >= k1:
            return -1
        w = np.flatnonzero(D.has[d, k0:k1])
        return int(k0 + w[0]) if len(w) else -1

    for d in range(ctx.nd):
        if flatcap[d] <= FIRST:
            continue
        cols = np.flatnonzero(D.has[d, :SESS_END - OPEN_MIN])
        if len(cols) == 0 or cols[0] > 1:
            continue
        flat = min(FLAT, int(flatcap[d]))
        kflat = flat + kf - OPEN_MIN
        pos = 0; fin = 0.0; kin = -1; mk_in = 0
        closed = False
        for M in range(FIRST, SESS_END, STEP):
            if M >= flat:
                break
            kM = M - OPEN_MIN
            kdec = kM if mark_mode == 0 else first_bar(d, kM, kM + 5)
            if kdec < 0 or not D.has[d, kdec]:
                continue                                     # no bar for this mark: nothing happens
            if kdec >= kflat:
                break
            prev = cols[cols < kdec]
            kp = int(prev[-1])
            pc = D.c[d, kp]
            kb = kp if band_mode == 0 else kM - 1
            pu = ctx.UB[d, kb]; pl = ctx.LB[d, kb]
            if avg_mode in (0, 3):
                av = float(np.mean((D.h[d, prev] + D.l[d, prev] + D.c[d, prev]) / 3.0)) if avg_mode == 0 else float(np.mean(D.c[d, prev]))
            else:
                tp = []
                for b5 in range(0, kdec // 5):               # M5 bars completed before the decision bar
                    w = prev[(prev >= 5 * b5) & (prev < 5 * b5 + 5)]
                    if len(w):
                        c5 = D.c[d, w[-1]]
                        tp.append((D.h[d, w].max() + D.l[d, w].min() + c5) / 3.0 if avg_mode == 1 else c5)
                av = float(np.mean(tp)) if tp else np.nan
            want_exit = (pos == 1 and (pc < pu or pc < av)) or (pos == -1 and (pc > pl or pc > av))
            entry = 0
            if (pos == 0 or want_exit) and pu == pu and pl == pl:
                if pc > pu and pc > av:
                    entry = 1
                elif pc < pl and pc < av:
                    entry = -1
            if not want_exit and entry == 0:
                continue
            kx = first_bar(d, kdec + delay, last_col)        # bar that fills the decision
            if kx < 0 or kx >= kflat:
                # the fill bar does not come before the end of the session: the exit becomes the session close below,
                # the entry is dropped
                continue
            if want_exit:
                rows.append((d, pos, kin, kx, fin, sell(d, kx) if pos == 1 else buy(d, kx), 4, mk_in)); pos = 0
            if entry != 0:
                pos = entry; kin = kx; mk_in = M
                fin = buy(d, kx) if pos == 1 else sell(d, kx)
        if pos != 0:
            kx = first_bar(d, kflat, last_col)
            if kx >= 0:
                rows.append((d, pos, kin, kx, fin, sell(d, kx) if pos == 1 else buy(d, kx), 3, mk_in))
            else:
                allc = np.flatnonzero(D.has[d, :last_col])
                kl = int(allc[-1])
                xp = D.c[d, kl] if pos == 1 else D.c[d, kl] + D.sc[d, kl]
                rows.append((d, pos, kin, kl, fin, xp, 5, mk_in))
    cols_ = ["day_idx", "dir", "kin", "kout", "fill", "exit", "reason", "mark"]
    tr = pd.DataFrame(rows, columns=cols_)
    tr["entry_min"] = tr["kin"] + OPEN_MIN
    tr["exit_min"] = tr["kout"] + OPEN_MIN
    tr["date"] = ctx.dn.days[tr["day_idx"].values].astype("datetime64[ns]")
    tr["ret"] = tr["dir"] * (tr["exit"] - tr["fill"]) / tr["fill"]
    return tr


def same_trades(a, b, tol=0.0):
    """(identical?, text) - compares day, direction, entry / exit minute, reason and both fill prices."""
    if len(a) != len(b):
        return False, f"{len(a)} vs {len(b)} trades"
    bad = 0
    for col in ("day_idx", "dir", "entry_min", "exit_min", "reason"):
        bad += int((a[col].values != b[col].values).sum())
    df = max(float(np.max(np.abs(a["fill"].values - b["fill"].values))) if len(a) else 0.0,
             float(np.max(np.abs(a["exit"].values - b["exit"].values))) if len(a) else 0.0)
    return (bad == 0 and df <= tol), f"{len(a)} trades, {bad} field mismatches, max |price difference| {df:.3g}"
