"""OPR (opening-range breakout) research library for index CFDs.

Data: M1 bid candles + the real ask-bid spread of each minute (tools/data/build_indices.py, Dukascopy 2012 -> today).
The simulator walks every minute of the session with the same intrabar path as the MQL5 emulator
(open -> nearest extreme -> farthest extreme -> close) and fills orders on the right side of the book:
buys at the ask (bid + spread), sells at the bid; a long is stopped when the bid reaches its stop, a short when the
ask does. All results are in R (1 R = the planned risk of the trade), spread and slippage included.

Conventions
  * the opening range (OR) is built from BID prices, like an MT5 chart;
  * every trigger is evaluated on the bid: a long is opened when the bid crosses OR high + buffer and is filled at
    bid + spread; the stop of a short is shifted up by the spread so that both sides risk the same distance;
  * minutes are counted in the local time of the exchange (so US daylight saving time needs no special case).
"""
import os

import numpy as np
import pandas as pd
from numba import njit

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IDX_DIR = os.path.join(ROOT, "data", "idx")

# cash session of the underlying index: exchange time zone, open and close in minutes of the local day
SPEC = {
    "US100": ("America/New_York", 570, 960),
    "US500": ("America/New_York", 570, 960),
    "US30": ("America/New_York", 570, 960),
    "US2000": ("America/New_York", 570, 960),
    "GER40": ("Europe/Berlin", 540, 1050),
    "FRA40": ("Europe/Paris", 540, 1050),
    "EU50": ("Europe/Berlin", 540, 1050),
    "UK100": ("Europe/London", 480, 990),
    "JP225": ("Asia/Tokyo", 540, 900),
}

# today's median spread of the cash session in basis points of the price (last two years of the Dukascopy data)
NOW_BPS = {"US100": 0.50, "US500": 0.75, "US30": 0.45, "US2000": 1.38, "GER40": 0.56, "FRA40": 1.37, "UK100": 1.11, "JP225": 1.35}

# ---------------------------------------------------------------------------------------------------------------------
# parameters of one simulation (float vector, numba friendly)
# ---------------------------------------------------------------------------------------------------------------------
PARAMS = [
    ("or_start", 570),      # first minute of the opening range (local minutes of the day)
    ("or_len", 15),         # length of the opening range in minutes
    ("mode", 0),            # 0 stop order at the boundary, 1 close of a ctf-minute bar beyond it then market,
                            # 2 direction of the opening-range candle (Zarattini), 3 close beyond then limit on the retest
    ("ctf", 5),             # confirmation bar length in minutes (modes 1 and 3)
    ("buf_k", 0.0),         # breakout buffer as a fraction of the range
    ("direction", 0),       # 0 both, 1 long only, -1 short only
    ("stop_mode", 0),       # 0 opposite boundary, 1 stop_k x range, 2 stop_k x daily ATR, 3 stop_k % of price,
                            # 4 inside the range at stop_k x range from the broken boundary (0.5 = middle)
    ("stop_k", 1.0),
    ("tp_R", 0.0),          # take profit in R (0 = none)
    ("last_entry", 720),    # no new entry from this minute
    ("flat_time", 955),     # every position is closed at this minute
    ("max_trades", 1),      # entries per day
    ("same_dir", 0),        # 1 = a direction may be traded again after the price came back inside the range
    ("be_R", 0.0),          # move the stop to entry + be_off x R once the trade shows be_R (0 = off)
    ("be_off", 0.0),
    ("trail_mode", 0),      # 0 none, 1 chandelier: stop = best price - trail_k x R once trail_start R is reached
    ("trail_k", 1.0),
    ("trail_start", 1.0),
    ("part_R", 0.0),        # close part_frac of the position at part_R (0 = off)
    ("part_frac", 0.5),
    ("slip_bps", 0.0),      # adverse slippage on stop fills and market orders, in 1/10000 of the price
    ("min_rng", 0.0),       # skip the day when the range is below this % of the price
    ("max_rng", 1e9),       # ... or above this %
    ("max_sp", 1e9),        # skip the entry when the spread exceeds this fraction of the stop distance
    ("fc_body", 0.0),       # mode 2: minimum |close - open| of the range candle, as a fraction of the range
    ("retest_off", 0.0),    # mode 3: limit placed at boundary + retest_off x range
    ("sp_mult", 1.0),       # spread multiplier (stress test)
    ("comm_bps", 0.0),      # round-turn commission in 1/10000 of the price
    ("pess", 0),            # 1 = worst-case intrabar path for the open position / the entry of the bar
    ("tstop", 0),           # close the trade after this many minutes (0 = off)
    ("min_or_bars", 0.6),   # minimum share of the range minutes that must have a bar
    ("sp_add", 0.0),        # spread added to every minute, in price units (synthetic spread / stress test)
]
PIDX = {k: i for i, (k, _) in enumerate(PARAMS)}


def make_params(**kw):
    p = np.array([v for _, v in PARAMS], dtype=np.float64)
    for k, v in kw.items():
        p[PIDX[k]] = v     # KeyError on an unknown name
    return p


# ---------------------------------------------------------------------------------------------------------------------
# simulation core
# ---------------------------------------------------------------------------------------------------------------------
@njit(cache=True)
def _simulate(i0, i1, mod, o, h, l, c, so, sh, sl, sc, atr, flatcap, P):
    or_start = int(P[0]); or_len = int(P[1]); mode = int(P[2]); ctf = max(1, int(P[3])); buf_k = P[4]; dirf = int(P[5])
    stop_mode = int(P[6]); stop_k = P[7]; tp_R = P[8]; last_entry = int(P[9]); flat_time = int(P[10]); max_tr = int(P[11])
    same_dir = P[12] > 0; be_R = P[13]; be_off = P[14]; trail_mode = int(P[15]); trail_k = P[16]; trail_start = P[17]
    part_R = P[18]; part_frac = P[19]; slip_bps = P[20]; min_rng = P[21]; max_rng = P[22]; max_sp = P[23]; fc_body = P[24]
    retest_off = P[25]; sp_mult = P[26]; comm_bps = P[27]; pess = P[28] > 0; tstop = int(P[29]); min_or_bars = P[30]
    sp_add = P[31]
    or_end = or_start + or_len
    nd = len(i0)
    cap = nd * max(1, max_tr) + 1
    t_day = np.empty(cap, np.int64); t_dir = np.empty(cap, np.int8); t_in = np.empty(cap, np.int64); t_out = np.empty(cap, np.int64)
    t_fill = np.empty(cap, np.float64); t_D = np.empty(cap, np.float64); t_R = np.empty(cap, np.float64)
    t_reason = np.empty(cap, np.int8); t_mfe = np.empty(cap, np.float64); t_mae = np.empty(cap, np.float64)
    t_rng = np.empty(cap, np.float64); t_spr = np.empty(cap, np.float64)
    d_rng = np.full(nd, np.nan); d_orh = np.full(nd, np.nan); d_orl = np.full(nd, np.nan)
    d_oro = np.full(nd, np.nan); d_orc = np.full(nd, np.nan)
    nt = 0
    for d in range(nd):
        a = i0[d]; b = i1[d]
        flat = flat_time if flatcap[d] > flat_time else flatcap[d]
        if flatcap[d] <= or_end or b <= a:
            continue
        k = a
        while k < b and mod[k] < or_start:
            k += 1
        j = k
        orh = -1e300; orl = 1e300; oro = 0.0; orc = 0.0; n_or = 0; first_min = -1
        while j < b and mod[j] < or_end:
            if n_or == 0:
                oro = o[j]; first_min = mod[j]
            if h[j] > orh: orh = h[j]
            if l[j] < orl: orl = l[j]
            orc = c[j]; n_or += 1; j += 1
        if n_or < 1 or n_or < min_or_bars * or_len or first_min > or_start + 1:
            continue
        rng = orh - orl
        if rng <= 0.0:
            continue
        d_rng[d] = rng; d_orh[d] = orh; d_orl[d] = orl; d_oro[d] = oro; d_orc[d] = orc
        if rng < min_rng * 0.01 * orc or rng > max_rng * 0.01 * orc:
            continue
        buf = buf_k * rng
        EL = orh + buf            # bid level that opens a long
        ES = orl - buf            # bid level that opens a short
        pos = 0; ntr = 0; took_long = False; took_short = False; armed_long = True; armed_short = True
        fill = 0.0; SLp = 0.0; TPp = 0.0; D = 1.0; frac = 1.0; realized = 0.0; mfe = 0.0; mae = 0.0
        be_done = False; part_done = False; moved = False; in_idx = 0; in_min = 0; espr = 0.0
        last_bk = -1; prev_close = orc
        lim_dir = 0; lim_lvl = 0.0       # mode 3: pending limit (bid trigger level)
        fc_used = False; s_lvl = 0.0; dd = 0.0; dist = 0.0; lv = 0.0
        last_i = j
        for i in range(j, b):
            m = mod[i]
            last_i = i
            ob = o[i]; osp = so[i] * sp_mult + sp_add
            if m >= flat or (tstop > 0 and pos != 0 and m - in_min >= tstop):
                if pos != 0:
                    xp = ob if pos == 1 else ob + osp
                    r = realized + frac * (xp - fill) * pos / D - comm_bps * 1e-4 * fill / D
                    t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fill[nt] = fill; t_D[nt] = D
                    t_R[nt] = r; t_reason[nt] = 3; t_mfe[nt] = mfe / D; t_mae[nt] = mae / D; t_rng[nt] = rng; t_spr[nt] = espr
                    nt += 1; pos = 0
                if m >= flat:
                    break
            can_enter = ntr < max_tr and m < last_entry
            if pos == 0 and not can_enter:
                break                      # nothing left to do today
            # ---- signals decided at the open of the bar (modes 1, 2, 3)
            sig = 0
            if pos == 0 and can_enter:
                if mode == 2:
                    if not fc_used and i == j:
                        body = orc - oro
                        if abs(body) >= fc_body * rng and body != 0.0:
                            sig = 1 if body > 0 else -1
                    fc_used = True
                elif mode == 1 or mode == 3:
                    bk = (m - or_end) // ctf
                    if bk > last_bk:
                        if last_bk >= 0:
                            if prev_close > EL and armed_long and (same_dir or not took_long):
                                sig = 1
                            elif prev_close < ES and armed_short and (same_dir or not took_short):
                                sig = -1
                        last_bk = bk
                    if sig != 0 and mode == 3:
                        lim_dir = sig
                        lim_lvl = orh + retest_off * rng if sig == 1 else orl - retest_off * rng
                        sig = 0
            elif mode == 1 or mode == 3:
                bk = (m - or_end) // ctf
                if bk > last_bk:
                    last_bk = bk
            if dirf != 0 and sig != dirf:
                sig = 0
            if not can_enter:
                lim_dir = 0
            # ---- intrabar path: open, nearest extreme, farthest extreme, close
            hi_first = abs(h[i] - ob) < abs(ob - l[i])
            if pess:
                if pos == 1:
                    hi_first = False
                elif pos == -1:
                    hi_first = True
                elif mode == 0 and can_enter:
                    if h[i] >= EL and armed_long:
                        hi_first = True
                    elif l[i] <= ES and armed_short:
                        hi_first = False
            if hi_first:
                x1 = h[i]; s1 = sh[i] * sp_mult + sp_add; x2 = l[i]; s2 = sl[i] * sp_mult + sp_add
            else:
                x1 = l[i]; s1 = sl[i] * sp_mult + sp_add; x2 = h[i]; s2 = sh[i] * sp_mult + sp_add
            csp = sc[i] * sp_mult + sp_add
            for leg in range(-1, 3):
                if leg == -1:
                    p0 = ob; p1 = ob; spr = osp
                elif leg == 0:
                    p0 = ob; p1 = x1; spr = osp if osp > s1 else s1
                elif leg == 1:
                    p0 = x1; p1 = x2; spr = s1 if s1 > s2 else s2
                else:
                    p0 = x2; p1 = c[i]; spr = s2 if s2 > csp else csp
                if leg >= 0 and p1 == p0:
                    continue
                up = p1 > p0
                cur = p0
                slip = slip_bps * 1e-4 * p1
                for _it in range(8):
                    ev = 0; xp = 0.0; xr = 0; edir = 0; efill = 0.0
                    if pos == 1:
                        if leg == -1:
                            if p1 <= SLp:
                                ev = 1; xp = p1 - slip; xr = 4 if moved else 1
                            elif TPp > 0.0 and p1 >= TPp:
                                ev = 1; xp = TPp; xr = 2
                        elif not up:
                            if p1 <= SLp:
                                lv = SLp if SLp < cur else cur
                                ev = 1; xp = lv - slip; xr = 4 if moved else 1; cur = lv
                        else:
                            if TPp > 0.0 and p1 >= TPp:
                                ev = 1; xp = TPp; xr = 2; cur = TPp
                        if ev == 1 and xr == 2 and part_R > 0.0 and not part_done and part_R < tp_R:
                            realized += part_frac * part_R; frac -= part_frac; part_done = True
                        if ev == 0:
                            fav = p1 - fill
                            if fav > mfe: mfe = fav
                            if -fav > mae: mae = -fav
                            if part_R > 0.0 and not part_done and fav >= part_R * D:
                                realized += part_frac * part_R; frac -= part_frac; part_done = True
                            if be_R > 0.0 and not be_done and fav >= be_R * D:
                                be_done = True
                                ns = fill + be_off * D
                                if ns > SLp:
                                    SLp = ns; moved = True
                            if trail_mode == 1 and fav >= trail_start * D:
                                ns = p1 - trail_k * D
                                if ns > SLp:
                                    SLp = ns; moved = True
                    elif pos == -1:
                        ask1 = p1 + spr
                        if leg == -1:
                            if ask1 >= SLp:
                                ev = 1; xp = ask1 + slip; xr = 4 if moved else 1
                            elif TPp > 0.0 and ask1 <= TPp:
                                ev = 1; xp = TPp; xr = 2
                        elif up:
                            if ask1 >= SLp:
                                lv = SLp if SLp > cur + spr else cur + spr
                                ev = 1; xp = lv + slip; xr = 4 if moved else 1; cur = lv - spr
                        else:
                            if TPp > 0.0 and ask1 <= TPp:
                                ev = 1; xp = TPp; xr = 2; cur = TPp - spr
                        if ev == 1 and xr == 2 and part_R > 0.0 and not part_done and part_R < tp_R:
                            realized += part_frac * part_R; frac -= part_frac; part_done = True
                        if ev == 0:
                            fav = fill - ask1
                            if fav > mfe: mfe = fav
                            if -fav > mae: mae = -fav
                            if part_R > 0.0 and not part_done and fav >= part_R * D:
                                realized += part_frac * part_R; frac -= part_frac; part_done = True
                            if be_R > 0.0 and not be_done and fav >= be_R * D:
                                be_done = True
                                ns = fill - be_off * D
                                if ns < SLp:
                                    SLp = ns; moved = True
                            if trail_mode == 1 and fav >= trail_start * D:
                                ns = ask1 + trail_k * D
                                if ns < SLp:
                                    SLp = ns; moved = True
                    else:
                        if leg == -1:
                            if sig != 0:
                                edir = sig; efill = p1 + spr + slip if sig == 1 else p1 - slip; sig = 0
                            elif mode == 0 and can_enter:
                                if dirf >= 0 and armed_long and (same_dir or not took_long) and p1 >= EL:
                                    edir = 1; efill = p1 + spr + slip
                                elif dirf <= 0 and armed_short and (same_dir or not took_short) and p1 <= ES:
                                    edir = -1; efill = p1 - slip
                            elif mode == 3 and lim_dir != 0:
                                if lim_dir == 1 and p1 <= lim_lvl:
                                    edir = 1; efill = p1 + spr
                                elif lim_dir == -1 and p1 >= lim_lvl:
                                    edir = -1; efill = p1
                        elif mode == 0 and can_enter:
                            # the level itself when it is crossed inside the leg, the current price when the bid is
                            # already beyond it (e.g. right after the stop of the opposite trade)
                            if up:
                                if dirf >= 0 and armed_long and (same_dir or not took_long) and p1 >= EL:
                                    lv = EL if EL > cur else cur
                                    edir = 1; efill = lv + spr + slip; cur = lv
                            else:
                                if dirf <= 0 and armed_short and (same_dir or not took_short) and p1 <= ES:
                                    lv = ES if ES < cur else cur
                                    edir = -1; efill = lv - slip; cur = lv
                        elif mode == 3 and lim_dir != 0:
                            if (not up) and lim_dir == 1 and p1 <= lim_lvl and lim_lvl <= cur:
                                edir = 1; efill = lim_lvl + spr; cur = lim_lvl
                            elif up and lim_dir == -1 and p1 >= lim_lvl and lim_lvl >= cur:
                                edir = -1; efill = lim_lvl; cur = lim_lvl
                        if edir != 0:
                            # stop level and planned risk
                            if stop_mode == 0:
                                s_lvl = orl - buf if edir == 1 else orh + buf + spr
                            elif stop_mode == 4:
                                s_lvl = orh - stop_k * rng if edir == 1 else orl + stop_k * rng + spr
                            else:
                                if stop_mode == 1:
                                    dist = stop_k * rng
                                elif stop_mode == 2:
                                    dist = stop_k * atr[d]
                                else:
                                    dist = stop_k * 0.01 * efill
                                s_lvl = efill - dist if edir == 1 else efill + dist
                            dd = (efill - s_lvl) * edir
                            if not (dd > 0.0) or spr > max_sp * dd:
                                # unusable stop or spread too wide: the signal is dropped for this bar
                                edir = 0
                                if mode == 3:
                                    lim_dir = 0
                            else:
                                ev = 2
                    if ev == 1:
                        r = realized + frac * (xp - fill) * pos / D - comm_bps * 1e-4 * fill / D
                        t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = i; t_fill[nt] = fill; t_D[nt] = D
                        t_R[nt] = r; t_reason[nt] = xr; t_mfe[nt] = mfe / D; t_mae[nt] = mae / D; t_rng[nt] = rng; t_spr[nt] = espr
                        nt += 1; pos = 0
                        if leg == -1:
                            break
                        continue
                    if ev == 2:
                        pos = edir; fill = efill; SLp = s_lvl; D = dd
                        TPp = fill + edir * tp_R * D if tp_R > 0.0 else 0.0
                        frac = 1.0; realized = 0.0; mfe = 0.0; mae = 0.0; be_done = False; part_done = False; moved = False
                        in_idx = i; in_min = m; espr = spr; ntr += 1; lim_dir = 0
                        if edir == 1:
                            took_long = True; armed_long = False
                        else:
                            took_short = True; armed_short = False
                        can_enter = ntr < max_tr and m < last_entry
                        if leg == -1:
                            break
                        continue
                    break
            # ---- end of the bar: a close back inside the range re-arms the side
            prev_close = c[i]
            if pos != 1 and c[i] <= orh:
                armed_long = True
            if pos != -1 and c[i] >= orl:
                armed_short = True
        if pos != 0:    # the day ended before the flat time (missing data): close on the last bar
            xp = c[last_i] if pos == 1 else c[last_i] + sc[last_i] * sp_mult + sp_add
            r = realized + frac * (xp - fill) * pos / D - comm_bps * 1e-4 * fill / D
            t_day[nt] = d; t_dir[nt] = pos; t_in[nt] = in_idx; t_out[nt] = last_i; t_fill[nt] = fill; t_D[nt] = D
            t_R[nt] = r; t_reason[nt] = 5; t_mfe[nt] = mfe / D; t_mae[nt] = mae / D; t_rng[nt] = rng; t_spr[nt] = espr
            nt += 1
    return (t_day[:nt], t_dir[:nt], t_in[:nt], t_out[:nt], t_fill[:nt], t_D[:nt], t_R[:nt], t_reason[:nt], t_mfe[:nt],
            t_mae[:nt], t_rng[:nt], t_spr[:nt], d_rng, d_orh, d_orl, d_oro, d_orc)


REASONS = {1: "SL", 2: "TP", 3: "TIME", 4: "TRAIL", 5: "EOD_DATA"}


# ---------------------------------------------------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------------------------------------------------
class Data:
    """M1 arrays of one symbol plus the per-day index in exchange local time."""

    def __init__(self, symbol, df, tz, open_min, close_min):
        self.symbol, self.tz, self.open_min, self.close_min = symbol, tz, open_min, close_min
        self.ts = df["ts"].values.astype(np.int64)
        for k in ("o", "h", "l", "c", "so", "sh", "sl", "sc"):
            setattr(self, k, np.ascontiguousarray(df[k].values, dtype=np.float64))
        self.vol = df["vol"].values.astype(np.float64) if "vol" in df else np.zeros(len(df))
        loc = pd.to_datetime(self.ts, unit="s", utc=True).tz_convert(tz)
        self.mod = (loc.hour * 60 + loc.minute).values.astype(np.int64)
        day = loc.tz_localize(None).normalize().values.astype("datetime64[D]")
        self.bar_day = day
        change = np.flatnonzero(day[1:] != day[:-1]) + 1
        self.i0 = np.r_[0, change].astype(np.int64)
        self.i1 = np.r_[change, len(day)].astype(np.int64)
        self.days = day[self.i0]
        self.atr = daily_atr(self)
        self.flatcap = np.full(len(self.days), 10 ** 6, dtype=np.int64)
        self._views = {}

    def view(self, lo, hi):
        """Arrays restricted to the minutes lo <= minute < hi of every day (same day list): a simulation only walks
        the session, which makes it several times faster than scanning the whole day."""
        key = (int(lo), int(hi))
        if key not in self._views:
            m = (self.mod >= lo) & (self.mod < hi)
            csum = np.r_[0, np.cumsum(m)].astype(np.int64)
            v = {k: np.ascontiguousarray(getattr(self, k)[m]) for k in ("ts", "mod", "o", "h", "l", "c", "so", "sh", "sl", "sc")}
            v["i0"] = csum[self.i0]; v["i1"] = csum[self.i1]
            self._views[key] = v
        return self._views[key]

    def set_calendar(self, closed_days=(), early_closes=None):
        """closed_days: dates without a cash session; early_closes: {date: close minute} (the flat time is capped
        5 minutes before the early close)."""
        closed = set(np.datetime64(pd.Timestamp(x).date(), "D") for x in closed_days)
        early = {np.datetime64(pd.Timestamp(k).date(), "D"): v for k, v in (early_closes or {}).items()}
        for n, dday in enumerate(self.days):
            wd = pd.Timestamp(dday).dayofweek
            if dday in closed or wd >= 5:
                self.flatcap[n] = -1
            elif dday in early:
                self.flatcap[n] = early[dday] - 5
        return self

    def subset(self, start=None, end=None):
        """Mask of the days inside [start, end) (dates as strings)."""
        m = np.ones(len(self.days), bool)
        if start is not None:
            m &= self.days >= np.datetime64(start, "D")
        if end is not None:
            m &= self.days < np.datetime64(end, "D")
        return m


def daily_atr(data, n=14):
    """ATR(n) of the *previous* completed days (simple average of the true range, like iATR on D1), one value per local
    day, known before that day starts."""
    nd = len(data.i0)
    hi = np.array([data.h[a:b].max() for a, b in zip(data.i0, data.i1)])
    lo = np.array([data.l[a:b].min() for a, b in zip(data.i0, data.i1)])
    cl = data.c[data.i1 - 1]
    pc = np.r_[cl[0], cl[:-1]]
    tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
    atr = pd.Series(tr).rolling(n, min_periods=n).mean().shift(1).to_numpy(dtype=np.float64, copy=True)
    atr[np.isnan(atr)] = np.nanmean(tr[: max(n, 1)]) if nd else 0.0
    return atr


def load(symbol, idx_dir=IDX_DIR, calendar=True, session=None):
    """session: optional (time zone, open minute, close minute) to study another session of the same instrument, e.g.
    ("America/New_York", 570, 960) to trade the US cash open on a European index."""
    tz, op, cl = session or SPEC[symbol]
    df = pd.read_parquet(os.path.join(idx_dir, f"{symbol}.parquet"))
    data = Data(symbol, df, tz, op, cl)
    if calendar:
        apply_calendar(data)
    return data


# research protocol: parameters are chosen on DESIGN, confirmed on VALID, and HOLDOUT is looked at once at the very end
DESIGN = ("2013-01-01", "2020-01-01")
VALID = ("2020-01-01", "2024-01-01")
HOLDOUT = ("2024-01-01", "2027-01-01")


def session_spread_bps(data):
    """Median spread of the cash session per calendar year, in basis points of the price: the spread quoted at the open
    of the minute (where the simulators fill), minutes without a recorded spread left out."""
    m = (data.mod >= data.open_min) & (data.mod < data.close_min) & (data.so > 0)
    yr = data.bar_day[m].astype("datetime64[Y]").astype(int) + 1970
    bps = pd.Series(data.so[m] / data.o[m] * 1e4)
    return bps.groupby(yr).median()


def with_costs(data, model="hist", target_bps=None, mult=1.0):
    """Shallow copy of data with another spread model.
      'hist' : the spreads as recorded (what really happened; index CFDs cost 5 to 10 times more, relative to the
               price, in 2013 than today);
      'now'  : the recorded spreads rescaled year by year so that the median session spread, in basis points of the
               price, equals target_bps (default: the median of the last two calendar years of the data). The
               intraday shape (wider at the open) is kept. This answers "what would this pay at today's costs";
      'zero' : no spread (gross edge).
    mult multiplies the result (stress tests)."""
    import copy
    out = copy.copy(data)
    out._views = {}
    if model == "zero":
        f = np.zeros(len(data.ts))
        const = np.zeros(len(data.ts))
    else:
        med = session_spread_bps(data)
        if target_bps is None:
            target_bps = float(med.iloc[-2:].mean())
        yr = data.bar_day.astype("datetime64[Y]").astype(int) + 1970
        ymed = pd.Series(yr).map(med).values
        if model == "hist":
            f = np.ones(len(data.ts)); const = np.zeros(len(data.ts))
        elif model == "now":
            # years, and minutes, without a usable recorded spread get a flat one: no trade is free
            ok = (ymed > 0.05) & (data.so > 0)
            f = np.where(ok, target_bps / np.where(ok, ymed, 1.0), 0.0)
            const = np.where(ok, 0.0, target_bps * 1e-4 * data.c)
        else:
            raise ValueError(model)
    for k in ("so", "sh", "sl", "sc"):
        setattr(out, k, np.ascontiguousarray((getattr(data, k) * f + const) * mult))
    out.cost_model = (model, target_bps, mult)
    return out


def apply_calendar(data):
    """Removes weekends, exchange holidays and caps the flat time on early-close days."""
    years = range(int(str(data.days[0])[:4]), int(str(data.days[-1])[:4]) + 1)
    if data.tz == "America/New_York":
        closed, early = [], {}
        for y in years:
            closed += us_holidays(y)
            early.update(us_early_closes(y))
        data.set_calendar(closed, early)
    else:
        data.set_calendar([])
    return data


# ---------------------------------------------------------------------------------------------------------------------
# US cash-market calendar (NYSE / Nasdaq rules, also coded in the Expert Advisor)
# ---------------------------------------------------------------------------------------------------------------------
def easter(year):
    a = year % 19; b = year // 100; c = year % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; i = c // 4; k = c % 4; l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31; day = (h + l - 7 * m + 114) % 31 + 1
    return pd.Timestamp(year, month, day)


def _nth_weekday(year, month, weekday, n):
    first = pd.Timestamp(year, month, 1)
    return first + pd.Timedelta(days=(weekday - first.dayofweek) % 7 + 7 * (n - 1))


def _last_weekday(year, month, weekday):
    last = pd.Timestamp(year, month, 1) + pd.offsets.MonthEnd(0)
    return last - pd.Timedelta(days=(last.dayofweek - weekday) % 7)


def _observed(day):
    if day.dayofweek == 5:
        return day - pd.Timedelta(days=1)
    if day.dayofweek == 6:
        return day + pd.Timedelta(days=1)
    return day


US_SPECIAL_CLOSURES = ["2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09"]   # hurricane Sandy, national days of mourning


def us_holidays(year):
    out = []
    ny = pd.Timestamp(year, 1, 1)
    if ny.dayofweek != 5:                       # a Saturday New Year's Day is not observed
        out.append(_observed(ny))
    out.append(_nth_weekday(year, 1, 0, 3))      # Martin Luther King Jr. Day
    out.append(_nth_weekday(year, 2, 0, 3))      # Presidents' Day
    out.append(easter(year) - pd.Timedelta(days=2))   # Good Friday
    out.append(_last_weekday(year, 5, 0))        # Memorial Day
    if year >= 2022:
        out.append(_observed(pd.Timestamp(year, 6, 19)))  # Juneteenth
    out.append(_observed(pd.Timestamp(year, 7, 4)))
    out.append(_nth_weekday(year, 9, 0, 1))      # Labor Day
    out.append(_nth_weekday(year, 11, 3, 4))     # Thanksgiving
    out.append(_observed(pd.Timestamp(year, 12, 25)))
    out += [pd.Timestamp(x) for x in US_SPECIAL_CLOSURES if x.startswith(str(year))]
    return out


def us_early_closes(year):
    """13:00 New York closes: day after Thanksgiving, Christmas Eve and the eve of Independence Day when they are
    trading days."""
    out = {}
    out[_nth_weekday(year, 11, 3, 4) + pd.Timedelta(days=1)] = 780
    xmas_eve = pd.Timestamp(year, 12, 24)
    if xmas_eve.dayofweek < 4:                  # Monday to Thursday (a Friday eve is the observed holiday)
        out[xmas_eve] = 780
    july4 = pd.Timestamp(year, 7, 4)
    if july4.dayofweek in (1, 2, 3, 4):         # 4 July Tuesday to Friday: the 3rd closes early
        out[july4 - pd.Timedelta(days=1)] = 780
    return out


# ---------------------------------------------------------------------------------------------------------------------
# running a configuration and measuring it
# ---------------------------------------------------------------------------------------------------------------------
def run(data, days_mask=None, **kw):
    """Simulates one configuration; returns the trades as a DataFrame (one row per trade, R net of costs)."""
    P = make_params(**kw)
    flatcap = data.flatcap if days_mask is None else np.where(days_mask, data.flatcap, -1)
    v = data.view(P[PIDX["or_start"]], P[PIDX["flat_time"]] + 30)   # a few minutes more: a missing flat-time bar
    res = _simulate(v["i0"], v["i1"], v["mod"], v["o"], v["h"], v["l"], v["c"], v["so"], v["sh"], v["sl"], v["sc"],
                    data.atr, flatcap, P)
    t_day, t_dir, t_in, t_out, t_fill, t_D, t_R, t_reason, t_mfe, t_mae, t_rng, t_spr = res[:12]
    tr = pd.DataFrame({
        "date": data.days[t_day].astype("datetime64[ns]"), "dir": t_dir, "entry_min": v["mod"][t_in], "exit_min": v["mod"][t_out],
        "fill": t_fill, "D": t_D, "R": t_R, "reason": t_reason, "mfe": t_mfe, "mae": t_mae, "rng": t_rng, "spr": t_spr,
        "day_idx": t_day, "in_idx": t_in, "entry_ts": v["ts"][t_in], "exit_ts": v["ts"][t_out],
    })
    tr.attrs["or"] = dict(rng=res[12], orh=res[13], orl=res[14], oro=res[15], orc=res[16])
    return tr


def stats(tr, r="R"):
    """Per-trade statistics in R."""
    x = np.asarray(tr[r] if isinstance(tr, pd.DataFrame) else tr, dtype=float)
    n = len(x)
    if n == 0:
        return dict(n=0, win=0.0, avgR=0.0, pf=0.0, totR=0.0, t=0.0, ddR=0.0)
    gp = x[x > 0].sum(); gl = -x[x < 0].sum()
    cum = np.cumsum(x)
    dd = float(np.max(np.maximum.accumulate(np.r_[0.0, cum]) - np.r_[0.0, cum]))
    sd = x.std(ddof=1) if n > 1 else 0.0
    return dict(n=n, win=round(100.0 * (x > 0).mean(), 1), avgR=round(float(x.mean()), 4), pf=round(float(gp / gl), 3) if gl > 0 else 0.0,
                totR=round(float(x.sum()), 1), t=round(float(x.mean() / sd * np.sqrt(n)), 2) if sd > 0 else 0.0, ddR=round(dd, 1))


def yearly(tr, r="R"):
    y = pd.DatetimeIndex(tr["date"]).year
    g = tr.groupby(y)[r]
    return pd.DataFrame({"n": g.size(), "avgR": g.mean().round(3), "totR": g.sum().round(1), "win": (g.apply(lambda s: (s > 0).mean()) * 100).round(1)})


def equity(tr, risk_pct=1.0, lev_cap=20.0, start=10000.0, r="R"):
    """Compounded equity curve: each trade risks risk_pct % of the current equity, the position being capped at
    lev_cap times the equity (ESMA limit for the major indices is 20). Returns (stats, daily equity series)."""
    if len(tr) == 0:
        return dict(ret=0.0, cagr=0.0, dd=0.0, sharpe=0.0, months_pos=0.0, worst_month=0.0, med_month=0.0), pd.Series(dtype=float)
    t = tr.sort_values(["date", "in_idx"])
    f = risk_pct / 100.0
    lev = f * t["fill"].values / t["D"].values                    # notional / equity needed to risk f
    scale = np.minimum(1.0, lev_cap / np.maximum(lev, 1e-12))
    ret = f * scale * t[r].values
    eq = start * np.cumprod(1.0 + ret)
    s = pd.Series(eq, index=pd.DatetimeIndex(t["date"].values)).groupby(level=0).last()
    full = s.reindex(pd.bdate_range(s.index[0], s.index[-1])).ffill()
    peak = np.maximum.accumulate(np.r_[start, full.values])
    dd = float(np.max(1.0 - np.r_[start, full.values] / peak) * 100.0)
    yrs = max((full.index[-1] - full.index[0]).days / 365.25, 1e-9)
    daily = full.pct_change().fillna(full.iloc[0] / start - 1.0)
    sharpe = float(daily.mean() / daily.std() * np.sqrt(252)) if daily.std() > 0 else 0.0
    monthly = full.resample("ME").last().pct_change()
    monthly.iloc[0] = full.resample("ME").last().iloc[0] / start - 1.0
    st = dict(ret=round((eq[-1] / start - 1.0) * 100.0, 1), cagr=round(((eq[-1] / start) ** (1.0 / yrs) - 1.0) * 100.0, 2),
              dd=round(dd, 2), sharpe=round(sharpe, 2), months_pos=round(float((monthly > 0).mean() * 100.0), 1),
              worst_month=round(float(monthly.min() * 100.0), 2), med_month=round(float(monthly.median() * 100.0), 2),
              avg_lev=round(float((lev * scale).mean()), 2), capped=round(float((scale < 1).mean() * 100.0), 1))
    return st, full


# ---------------------------------------------------------------------------------------------------------------------
# day features (everything is known when the opening range ends)
# ---------------------------------------------------------------------------------------------------------------------
def features(data, or_start=None, or_len=15):
    """One row per day, indexed like data.days. Every column uses only information available at the end of the opening
    range: the range itself, the previous sessions and the pre-open minutes."""
    or_start = data.open_min if or_start is None else or_start
    nd = len(data.days)
    v = data.view(or_start, or_start + or_len)
    cash = data.view(data.open_min, data.close_min)
    pre = data.view(or_start - 60, or_start)
    f = pd.DataFrame(index=pd.DatetimeIndex(data.days.astype("datetime64[ns]")))
    orh = np.full(nd, np.nan); orl = np.full(nd, np.nan); oro = np.full(nd, np.nan); orc = np.full(nd, np.nan); orv = np.full(nd, np.nan)
    c_open = np.full(nd, np.nan); c_close = np.full(nd, np.nan); c_hi = np.full(nd, np.nan); c_lo = np.full(nd, np.nan)
    p_hi = np.full(nd, np.nan); p_lo = np.full(nd, np.nan)
    volv = data.vol[(data.mod >= or_start) & (data.mod < or_start + or_len)]
    for d in range(nd):
        a, b = v["i0"][d], v["i1"][d]
        if b - a >= max(1, int(0.6 * or_len)) and v["mod"][a] <= or_start + 1:
            orh[d] = v["h"][a:b].max(); orl[d] = v["l"][a:b].min(); oro[d] = v["o"][a]; orc[d] = v["c"][b - 1]; orv[d] = volv[a:b].sum()
        a, b = cash["i0"][d], cash["i1"][d]
        if b > a:
            c_open[d] = cash["o"][a]; c_close[d] = cash["c"][b - 1]; c_hi[d] = cash["h"][a:b].max(); c_lo[d] = cash["l"][a:b].min()
        a, b = pre["i0"][d], pre["i1"][d]
        if b > a:
            p_hi[d] = pre["h"][a:b].max(); p_lo[d] = pre["l"][a:b].min()
    sess = (data.flatcap > 0) & ~np.isnan(c_close)
    prev_close = pd.Series(np.where(sess, c_close, np.nan)).ffill().shift(1).values       # last cash close before today
    closes = pd.Series(np.where(sess, c_close, np.nan))
    sma20 = closes.dropna().rolling(20).mean().reindex(closes.index).ffill().shift(1).values
    sma50 = closes.dropna().rolling(50).mean().reindex(closes.index).ffill().shift(1).values
    ret5 = (closes.dropna() / closes.dropna().shift(5) - 1).reindex(closes.index).ffill().shift(1).values
    day_ret = pd.Series(np.where(sess, c_close / c_open - 1, np.nan)).ffill().shift(1).values
    atr = data.atr
    atr60 = pd.Series(atr).rolling(60, min_periods=20).mean().values
    rng = orh - orl
    f["or_rng"] = rng
    f["rng_atr"] = rng / atr
    f["rng_bps"] = rng / orc * 1e4
    f["atr_bps"] = atr / orc * 1e4
    f["vol_ratio"] = atr / atr60
    f["gap_atr"] = (oro - prev_close) / atr
    f["or_body"] = (orc - oro) / rng
    f["or_pos"] = (orc - orl) / rng
    f["pre_atr"] = (orc - prev_close) / atr
    f["trend20"] = (prev_close - sma20) / atr
    f["trend50"] = (prev_close - sma50) / atr
    f["ret5"] = ret5 / (atr / orc)
    f["prev_ret"] = day_ret / (atr / orc)
    f["pre_rng_atr"] = (p_hi - p_lo) / atr
    f["or_vol_rel"] = orv / pd.Series(orv).rolling(20, min_periods=10).mean().shift(1).values
    idx = f.index
    f["dow"] = idx.dayofweek
    f["month"] = idx.month
    f["dom"] = idx.day
    f["year"] = idx.year
    f["session"] = data.flatcap > 0
    return f
