"""Independent reference implementation of the OPR simulator SPEC (audit, differential testing).

Deliberately simple and slow: pure Python, one bar at a time, no numba, no vectorisation. Written FROM THE SPEC, not
from oprlib._simulate. numpy is only used to cut the bars of one day out of the Data arrays.

    trades = run_ref(data, days_mask=None, **params)      -> list of dicts (one per trade)

Interpretation switches (OPTS) exist only where the SPEC is ambiguous; the defaults are the literal reading.
"""
import collections

import numpy as np

COV = collections.Counter()     # how often each rule of the SPEC fired (coverage report of the differential tests)

# name -> default (same names as oprlib.PARAMS; ref_compare.py asserts the two tables agree)
DEFAULTS = dict(
    or_start=570, or_len=15, mode=0, ctf=5, buf_k=0.0, direction=0, stop_mode=0, stop_k=1.0, tp_R=0.0,
    last_entry=720, flat_time=955, max_trades=1, same_dir=0, be_R=0.0, be_off=0.0, trail_mode=0, trail_k=1.0,
    trail_start=1.0, part_R=0.0, part_frac=0.5, slip_bps=0.0, min_rng=0.0, max_rng=1e9, max_sp=1e9, fc_body=0.0,
    retest_off=0.0, sp_mult=1.0, comm_bps=0.0, pess=0, tstop=0, min_or_bars=0.6, sp_add=0.0,
)
INT_PARAMS = ("or_start", "or_len", "mode", "ctf", "direction", "stop_mode", "last_entry", "flat_time", "max_trades",
              "same_dir", "trail_mode", "pess", "tstop")

# SPEC ambiguities (default = literal reading of the SPEC)
OPTS = dict(
    # "On each [open tick and legs] events are processed ... If no exit: MFE/MAE ... partial ... break-even ...
    # trailing": True = the management rules also run on the open tick (with the open bid/ask) when nothing exited.
    open_tick_update=True,
    # pess=1 "a long open at the start of the bar": the path is chosen from the state before the open tick.
    # False = chosen after the open tick (a position opened on the open tick already counts).
    pess_before_open_tick=True,
    # reason 4 "stop moved by break-even/trailing": True = only when the stop level really changed,
    # False = as soon as the break-even / trailing rule fired (even if max()/min() kept the old level).
    moved_only_if_changed=True,
    # "D = |fill - SL| must be > 0": True = absolute value (literal reading: a stop on the WRONG side of the fill is
    # accepted), False = signed (fill - SL) * dir > 0 (an entry whose stop is not on the protective side is dropped).
    # oprlib uses the signed form; the literal form opens longs with a stop above the fill (mode 2 or mode 3 with
    # stop_mode 4), so the signed form is the default here and the wording of the SPEC is reported as an ambiguity.
    d_abs=False,
)

R_SL, R_TP, R_TIME, R_TRAIL, R_EOD = 1, 2, 3, 4, 5


class DaySim:
    """One day. bars = dict of python lists (ts, mod, o, h, l, c, so, sh, sl, sc) restricted to the simulated minutes."""

    def __init__(self, p, opts, day_idx, bars, atr, flatcap):
        self.p, self.opts, self.day_idx, self.b, self.atr, self.flatcap = p, opts, day_idx, bars, atr, flatcap
        self.trades = []
        self.log = []          # optional event trace for diagnostics
        # position
        self.pos = 0
        self.fill = self.SL = self.D = 0.0
        self.TP = None
        self.frac = 1.0
        self.realised = 0.0
        self.part_done = self.be_done = self.moved = False
        self.entry_j = -1
        self.entry_mod = -1
        self.entry_spr = 0.0
        self.mfe = self.mae = 0.0
        # day state
        self.n_entries = 0
        self.armed = {1: True, -1: True}
        self.taken = {1: False, -1: False}
        self.lim_dir = 0
        self.lim_level = 0.0

    # ------------------------------------------------------------------------------------------------ helpers
    def eff(self, s):
        return s * self.p["sp_mult"] + self.p["sp_add"]

    def can_enter(self, mod):
        return self.n_entries < self.p["max_trades"] and mod < self.p["last_entry"]

    def allowed(self, d):
        """mode 0: may the side d be opened now?"""
        p = self.p
        if d == 1 and not p["direction"] >= 0:
            return False
        if d == -1 and not p["direction"] <= 0:
            return False
        return self.armed[d] and (p["same_dir"] != 0 or not self.taken[d])

    def close(self, px, reason, j):
        p = self.p
        R = self.realised + self.frac * (px - self.fill) * self.pos / self.D - p["comm_bps"] / 10000.0 * self.fill / self.D
        b = self.b
        self.trades.append(dict(
            day_idx=self.day_idx, dir=self.pos, entry_j=self.entry_j, exit_j=j, entry_min=b["mod"][self.entry_j],
            exit_min=b["mod"][j], entry_ts=b["ts"][self.entry_j], exit_ts=b["ts"][j], fill=self.fill, D=self.D, R=R,
            reason=reason, exit_px=px, mfe=self.mfe, mae=self.mae, rng=self.rng, spr=self.entry_spr, SL=self.SL))
        self.log.append(("exit", b["mod"][j], px, reason))
        COV["exit reason %d" % reason] += 1
        if j == self.entry_j:
            COV["exit in the entry bar"] += 1
        self.pos = 0

    def stop_reason(self):
        return R_TRAIL if self.moved else R_SL

    def take_pending_partial(self):
        """A take profit beyond a still pending partial level realises the partial first."""
        p = self.p
        if p["part_R"] > 0 and not self.part_done and p["part_R"] < p["tp_R"]:
            self.realised += p["part_frac"] * p["part_R"]
            self.frac -= p["part_frac"]
            self.part_done = True
            COV["partial realised by the take profit"] += 1

    def enter(self, d, fill, sp, j):
        """ENTRY rule of the SPEC. Returns True when the position was opened."""
        p = self.p
        k = p["stop_k"]
        if p["stop_mode"] == 0:
            sl = self.orl - self.buf if d == 1 else self.orh + self.buf + sp
        elif p["stop_mode"] == 4:
            sl = self.orh - k * self.rng if d == 1 else self.orl + k * self.rng + sp
        else:
            if p["stop_mode"] == 1:
                dist = k * self.rng
            elif p["stop_mode"] == 2:
                dist = k * self.atr
            elif p["stop_mode"] == 3:
                dist = k / 100.0 * fill
            else:
                raise ValueError("stop_mode")
            sl = fill - dist if d == 1 else fill + dist
        D = abs(fill - sl) if self.opts["d_abs"] else (fill - sl) * d
        if not D > 0.0 or sp > p["max_sp"] * D:
            COV["entry dropped: stop on the wrong side" if not D > 0.0 else "entry dropped: spread > max_sp * D"] += 1
            self.log.append(("entry dropped", self.b["mod"][j], d, fill, sl, sp))
            return False
        self.pos, self.fill, self.SL, self.D = d, fill, sl, D
        self.TP = fill + d * p["tp_R"] * D if p["tp_R"] > 0 else None
        self.frac, self.realised = 1.0, 0.0
        self.part_done = self.be_done = self.moved = False
        self.entry_j, self.entry_mod, self.entry_spr = j, self.b["mod"][j], sp
        self.mfe = self.mae = 0.0
        self.taken[d] = True
        self.armed[d] = False
        self.n_entries += 1
        COV["entry #%d of the day" % min(self.n_entries, 3)] += 1
        self.log.append(("entry", self.b["mod"][j], d, fill, sl, sp))
        return True

    def manage(self, x):
        """No exit on this step: excursions, partial, break-even, trailing. x = bid (long) or ask (short)."""
        p = self.p
        d = self.pos
        fav = (x - self.fill) * d
        self.mfe = max(self.mfe, fav)
        self.mae = min(self.mae, fav)
        if p["part_R"] > 0 and not self.part_done and fav >= p["part_R"] * self.D:
            self.realised += p["part_frac"] * p["part_R"]
            self.frac -= p["part_frac"]
            self.part_done = True
            COV["partial"] += 1
        if p["be_R"] > 0 and not self.be_done and fav >= p["be_R"] * self.D:
            new = self.fill + d * p["be_off"] * self.D
            self.be_done = True
            COV["break-even"] += 1
            self.move_stop(new)
        if p["trail_mode"] == 1 and fav >= p["trail_start"] * self.D:
            new = x - d * p["trail_k"] * self.D
            self.move_stop(new)

    def move_stop(self, new):
        better = new > self.SL if self.pos == 1 else new < self.SL
        if better:
            self.SL = new
            self.moved = True
            COV["stop moved"] += 1
        elif not self.opts["moved_only_if_changed"]:
            self.moved = True

    # ------------------------------------------------------------------------------------------------ ticks
    def open_tick(self, j, O, sp, sig):
        p = self.p
        mod = self.b["mod"][j]
        slip = p["slip_bps"] / 10000.0 * O
        if self.pos == 1:
            if O <= self.SL:
                COV["open tick: long stopped (gap)"] += 1
                self.close(O - slip, self.stop_reason(), j)
            elif self.TP is not None and O >= self.TP:
                COV["open tick: long take profit"] += 1
                self.take_pending_partial()
                self.close(self.TP, R_TP, j)
            elif self.opts["open_tick_update"]:
                self.manage(O)
            return
        if self.pos == -1:
            ask = O + sp
            if ask >= self.SL:
                COV["open tick: short stopped (gap)"] += 1
                self.close(ask + slip, self.stop_reason(), j)
            elif self.TP is not None and ask <= self.TP:
                COV["open tick: short take profit"] += 1
                self.take_pending_partial()
                self.close(self.TP, R_TP, j)
            elif self.opts["open_tick_update"]:
                self.manage(ask)
            return
        # flat
        if sig != 0:                                   # modes 1 and 2: market order at the open
            COV["open tick: market entry (mode %d)" % p["mode"]] += 1
            self.enter(sig, O + sp + slip if sig == 1 else O - slip, sp, j)
            return
        if p["mode"] == 0:
            if self.can_enter(mod):
                if self.allowed(1) and O >= self.EL:
                    COV["open tick: mode 0 long (gap)"] += 1
                    self.enter(1, O + sp + slip, sp, j)
                elif self.allowed(-1) and O <= self.ES:
                    COV["open tick: mode 0 short (gap)"] += 1
                    self.enter(-1, O - slip, sp, j)
            return
        if p["mode"] == 3 and self.lim_dir != 0:
            if self.lim_dir == 1 and O <= self.lim_level:
                COV["open tick: long limit"] += 1
                self.lim_dir = 0                         # filled or dropped: either way the limit is gone
                self.enter(1, O + sp, sp, j)
            elif self.lim_dir == -1 and O >= self.lim_level:
                COV["open tick: short limit"] += 1
                self.lim_dir = 0
                self.enter(-1, O, sp, j)

    def leg(self, j, a, b, sp):
        """Monotone move of the bid from a to b (a != b); sp = effective spread of the leg."""
        p = self.p
        mod = self.b["mod"][j]
        up = b > a
        cur = a
        slip = p["slip_bps"] / 10000.0 * b
        events = 0
        while True:
            if self.pos == 1:
                if not up and b <= self.SL:
                    lv = min(self.SL, cur)
                    COV["leg: long stopped" + (" below its stop (stop already above the price)" if cur < self.SL else "")] += 1
                    COV["leg: exit after an entry in the same leg"] += events > 0
                    self.close(lv - slip, self.stop_reason(), j)
                    cur = lv
                    events += 1
                    continue
                if up and self.TP is not None and b >= self.TP:
                    COV["leg: long take profit"] += 1
                    COV["leg: exit after an entry in the same leg"] += events > 0
                    self.take_pending_partial()
                    self.close(self.TP, R_TP, j)
                    cur = max(cur, self.TP)
                    events += 1
                    continue
                self.manage(b)
                return
            if self.pos == -1:
                if up and b + sp >= self.SL:
                    lv = max(self.SL, cur + sp)          # ask level of the fill
                    COV["leg: short stopped" + (" above its stop (ask already beyond)" if cur + sp > self.SL else "")] += 1
                    COV["leg: exit after an entry in the same leg"] += events > 0
                    self.close(lv + slip, self.stop_reason(), j)
                    cur = lv - sp
                    events += 1
                    continue
                if not up and self.TP is not None and b + sp <= self.TP:
                    COV["leg: short take profit"] += 1
                    COV["leg: exit after an entry in the same leg"] += events > 0
                    self.take_pending_partial()
                    self.close(self.TP, R_TP, j)
                    cur = min(cur, self.TP - sp)
                    events += 1
                    continue
                self.manage(b + sp)
                return
            # flat
            if p["mode"] == 0 and self.can_enter(mod):
                if up and self.allowed(1) and b >= self.EL:
                    lv = max(self.EL, cur)
                    COV["leg: mode 0 long" + (" at the current price (already beyond EL)" if cur > self.EL else "")] += 1
                    if self.enter(1, lv + sp + slip, sp, j):
                        COV["leg: entry after an exit in the same leg"] += events > 0
                        cur = lv
                        events += 1
                        continue
                    return                              # dropped for this step
                if not up and self.allowed(-1) and b <= self.ES:
                    lv = min(self.ES, cur)
                    COV["leg: mode 0 short" + (" at the current price (already beyond ES)" if cur < self.ES else "")] += 1
                    if self.enter(-1, lv - slip, sp, j):
                        COV["leg: entry after an exit in the same leg"] += events > 0
                        cur = lv
                        events += 1
                        continue
                    return
            elif p["mode"] == 3 and self.lim_dir != 0:
                lvl = self.lim_level
                if not up and self.lim_dir == 1 and b <= lvl <= cur:
                    COV["leg: long limit"] += 1
                    self.lim_dir = 0
                    if self.enter(1, lvl + sp, sp, j):
                        cur = lvl
                        events += 1
                        continue
                    return
                if up and self.lim_dir == -1 and b >= lvl >= cur:
                    COV["leg: short limit"] += 1
                    self.lim_dir = 0
                    if self.enter(-1, lvl, sp, j):
                        cur = lvl
                        events += 1
                        continue
                    return
            return

    # ------------------------------------------------------------------------------------------------ the day
    def run(self):
        p, bb = self.p, self.b
        mod, o, h, l, c = bb["mod"], bb["o"], bb["h"], bb["l"], bb["c"]
        n = len(mod)
        or_start = p["or_start"]
        or_end = or_start + p["or_len"]

        # ---- opening range
        rb = [j for j in range(n) if or_start <= mod[j] < or_end]
        if len(rb) < max(1, p["min_or_bars"] * p["or_len"]):
            COV["day skipped: too few range bars"] += 1
            return self.trades
        if mod[rb[0]] > or_start + 1:
            COV["day skipped: first range bar late"] += 1
            return self.trades
        self.orh = max(h[j] for j in rb)
        self.orl = min(l[j] for j in rb)
        self.oro = o[rb[0]]
        self.orc = c[rb[-1]]
        self.rng = self.orh - self.orl
        if self.rng <= 0:
            COV["day skipped: range <= 0"] += 1
            return self.trades
        pct = 100.0 * self.rng / self.orc
        if pct < p["min_rng"] or pct > p["max_rng"]:
            COV["day skipped: min_rng / max_rng"] += 1
            return self.trades
        if self.flatcap <= or_end:
            COV["day skipped: flatcap <= end of the range"] += 1
            return self.trades
        COV["day simulated"] += 1
        self.buf = p["buf_k"] * self.rng
        self.EL = self.orh + self.buf
        self.ES = self.orl - self.buf
        flat = min(p["flat_time"], self.flatcap)

        session = [j for j in range(n) if mod[j] >= or_end]
        last_bucket = None
        prev_close = None
        first = True
        for j in session:
            m = mod[j]
            O, H, L, C = o[j], h[j], l[j], c[j]
            eso, esh, esl, esc = self.eff(bb["so"][j]), self.eff(bb["sh"][j]), self.eff(bb["sl"][j]), self.eff(bb["sc"][j])

            # ---- 1. time exits (at the open of the bar)
            if m >= flat:
                if self.pos != 0:
                    COV["flat time exit" + (" (early close cap)" if flat < p["flat_time"] else "")] += 1
                    self.close(O if self.pos == 1 else O + eso, R_TIME, j)
                return self.trades
            if p["tstop"] > 0 and self.pos != 0 and m - self.entry_mod >= p["tstop"]:
                COV["tstop exit"] += 1
                self.close(O if self.pos == 1 else O + eso, R_TIME, j)

            # ---- 2. may the day still open something?
            can = self.can_enter(m)
            if self.pos == 0 and not can:
                return self.trades

            # ---- 3. signals at the open of the bar
            sig = 0
            if p["mode"] == 2:
                if first and self.pos == 0 and can:
                    body = self.orc - self.oro
                    if abs(body) >= p["fc_body"] * self.rng and body != 0:
                        sig = 1 if body > 0 else -1
                    else:
                        COV["mode 2: no signal (body filter / doji)"] += 1
            elif p["mode"] in (1, 3):
                bucket = (m - or_end) // p["ctf"]
                if last_bucket is not None and bucket > last_bucket:        # the previous ctf bar is complete
                    if self.pos == 0 and can:
                        if prev_close > self.EL and self.armed[1] and (p["same_dir"] != 0 or not self.taken[1]):
                            sig = 1
                        elif prev_close < self.ES and self.armed[-1] and (p["same_dir"] != 0 or not self.taken[-1]):
                            sig = -1
                last_bucket = bucket
            if sig != 0 and p["direction"] != 0 and sig != p["direction"]:
                COV["signal dropped by the direction filter (mode %d)" % p["mode"]] += 1
                sig = 0
            if p["mode"] == 3:
                if sig != 0:
                    COV["mode 3: limit armed" + (" (replaces a pending one of the other side)" if self.lim_dir == -sig else "")] += 1
                if sig == 1:
                    self.lim_dir, self.lim_level = 1, self.orh + p["retest_off"] * self.rng
                elif sig == -1:
                    self.lim_dir, self.lim_level = -1, self.orl - p["retest_off"] * self.rng
                if not can:
                    self.lim_dir = 0
                sig = 0                                  # the signal itself does not enter
            first = False

            # ---- 4. intrabar path: open tick, then O -> X1 -> X2 -> C
            def path_high_first():
                hf = abs(H - O) < abs(O - L)             # nearest extreme first
                if abs(H - O) == abs(O - L):
                    COV["path: tie |H-O| == |O-L| (low first)"] += 1
                if p["pess"] == 1:
                    nearest = hf
                    if self.pos == 1:
                        hf = False
                    elif self.pos == -1:
                        hf = True
                    elif p["mode"] == 0 and can:
                        if H >= self.EL and self.armed[1]:
                            hf = True
                        elif L <= self.ES and self.armed[-1]:
                            hf = False
                    COV["path: changed by pess"] += hf != nearest
                return hf

            if self.opts["pess_before_open_tick"]:
                hf = path_high_first()
                self.open_tick(j, O, eso, sig)
            else:
                self.open_tick(j, O, eso, sig)
                hf = path_high_first()
            pts = [(O, eso), (H, esh), (L, esl), (C, esc)] if hf else [(O, eso), (L, esl), (H, esh), (C, esc)]
            for k in range(3):
                (a, sa), (b_, sb) = pts[k], pts[k + 1]
                if a == b_:
                    continue                              # no movement: no leg
                self.leg(j, a, b_, max(sa, sb))

            # ---- 5. end of the bar
            prev_close = C
            if self.pos != 1 and C <= self.orh:
                self.armed[1] = True
            if self.pos != -1 and C >= self.orl:
                self.armed[-1] = True

        # ---- the data of the day ended
        if self.pos != 0 and n > 0:
            j = n - 1
            COV["end of data exit"] += 1
            self.close(c[j] if self.pos == 1 else c[j] + self.eff(bb["sc"][j]), R_EOD, j)
        return self.trades


KEYS = ("ts", "mod", "o", "h", "l", "c", "so", "sh", "sl", "sc")


def norm_params(kw):
    p = dict(DEFAULTS)
    for k, v in kw.items():
        if k not in p:
            raise KeyError(k)
        p[k] = v
    for k in INT_PARAMS:
        p[k] = int(p[k])
    p["ctf"] = max(1, p["ctf"])
    return p


def day_bars(data, d, lo, hi):
    """Bars of local day d with lo <= minute < hi, as python lists (cut from the full arrays, not from Data.view)."""
    a, b = int(data.i0[d]), int(data.i1[d])
    m = data.mod[a:b]
    sel = np.flatnonzero((m >= lo) & (m < hi)) + a
    return {k: getattr(data, k)[sel].tolist() for k in KEYS}


def run_ref(data, days_mask=None, opts=None, want_log=False, **kw):
    p = norm_params(kw)
    o = dict(OPTS)
    o.update(opts or {})
    lo, hi = p["or_start"], p["flat_time"] + 30
    out, logs = [], {}
    for d in range(len(data.days)):
        fc = int(data.flatcap[d])
        if days_mask is not None and not days_mask[d]:
            fc = -1
        if fc < 0:
            continue
        bars = day_bars(data, d, lo, hi)
        if not bars["mod"]:
            continue
        sim = DaySim(p, o, d, bars, float(data.atr[d]), fc)
        out += sim.run()
        if want_log:
            logs[d] = sim.log
    return (out, logs) if want_log else out
