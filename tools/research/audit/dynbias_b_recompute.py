"""b. sigma(t), UB / LB, previous close PC, daily volatility (sizing) and anchored average recomputed "by hand".

The hand computation never touches oprlib / oprdyn: it starts from the raw parquet columns, converts UTC to New York
time with a hand-coded daylight-saving rule, takes the trading days from the exchange_calendars package (XNYS) and
follows the written specification with explicit loops:

    O_d      = bid open of the 09:30 bar
    C_d(t)   = bid close of minute t (a missing minute keeps the last close of the day; on a 13:00 close nothing after
               12:59 counts)
    sigma(t) = mean over the previous 14 valid sessions (today excluded) of |C_d(t) / O_d - 1|
    PC       = last close of the previous valid session
    UB(t)    = max(O, PC) (1 + sigma(t)),  LB(t) = min(O, PC) (1 - sigma(t))
    vol_d    = standard deviation (n - 1) of the 14 daily close-to-close returns of the 15 previous valid sessions
    A(t)     = running mean of (H + L + C) / 3 over the bars of today's session up to and including bar t

Part 1 compares every valid day of 2013-2023 with the engine (all 390 minutes).
Part 2 prints 20 random days in detail.
Part 3 reads, for the same 20 days, the values the ENGINE ITSELF holds when it takes each decision: the untouched
       python source of oprdyn._sim_dyn (numba's .py_func) is executed under sys.settrace and its local variables
       pc / pu / pl / avg are recorded right after they are read, then compared with the hand values of bar M - 1.

usage: dynbias_b_recompute.py [seed=20261223]
"""
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import dynbias_common as B

L, Dn = B.L, B.Dn
N = 390


# ---------------------------------------------------------------------------------------------------------------------
# hand computation (no engine code)
# ---------------------------------------------------------------------------------------------------------------------
class Hand:
    def __init__(self, cols, tolerant=False):
        """tolerant=False: a session is valid when its 09:30 bar exists (the written specification).
        tolerant=True : first bar at 09:30 or 09:31 (what oprdyn.Session documents: first_min <= open + 1)."""
        self.I = I = B.IndepDays(cols)
        self.cols = cols
        sessions, early, _ = B.nyse_calendar()
        self.early = early
        self.valid = []          # local-day positions of the valid sessions, in time order
        self.O = {}; self.prof = {}; self.close = {}
        o, c = cols["o"], cols["c"]
        for k, day in enumerate(I.day):
            if day not in sessions:
                continue
            cl = early.get(day, 960)
            mins, rows = I.session(k, 570, cl)
            if len(mins) == 0 or mins[0] > (571 if tolerant else 570):
                continue
            prof = np.full(N, np.nan)
            last = np.nan; p = 0
            for t in range(570, 960):                      # explicit forward fill, minute by minute
                while p < len(mins) and mins[p] <= t:
                    last = c[rows[p]]; p += 1
                prof[t - 570] = last
            self.valid.append(k)
            self.O[k] = o[rows[0]]
            self.prof[k] = prof
            self.close[k] = prof[-1]
        self.rank = {k: n for n, k in enumerate(self.valid)}

    def day_values(self, k, lookback=14, vol_n=14):
        """sigma profile (390), PC, daily vol, UB, LB of local day k (None when k is not a valid session)."""
        if k not in self.rank:
            return None
        r = self.rank[k]
        prev = self.valid[max(0, r - lookback):r]
        sig = np.full(N, np.nan)
        if len(prev) == lookback:
            moves = np.empty((lookback, N))
            for q, j in enumerate(prev):
                for t in range(N):
                    moves[q, t] = abs(self.prof[j][t] / self.O[j] - 1.0)
            for t in range(N):
                col = moves[:, t]
                sig[t] = col.sum() / lookback if not np.isnan(col).any() else np.nan
        pc = self.close[self.valid[r - 1]] if r >= 1 else np.nan
        vol = np.nan
        if r >= vol_n + 1:
            cl = [self.close[j] for j in self.valid[r - vol_n - 1:r]]          # 15 closes -> 14 returns
            rets = [cl[q + 1] / cl[q] - 1.0 for q in range(vol_n)]
            mu = sum(rets) / vol_n
            vol = (sum((x - mu) ** 2 for x in rets) / (vol_n - 1)) ** 0.5
        O = self.O[k]
        hi = max(O, pc) if pc == pc else O
        lo = min(O, pc) if pc == pc else O
        return dict(O=O, pc=pc, vol=vol, sig=sig, ub=hi * (1.0 + sig), lb=lo * (1.0 - sig))

    def anchored(self, k):
        """(minutes, A) of today's session bars: running mean of the typical price, bar by bar."""
        cl = self.early.get(self.I.day[k], 960)
        mins, rows = self.I.session(k, 570, 960)
        h, l, c = self.cols["h"], self.cols["l"], self.cols["c"]
        out = np.empty(len(rows)); s = 0.0
        for q, i in enumerate(rows):
            s += (h[i] + l[i] + c[i]) / 3.0
            out[q] = s / (q + 1)
        return mins, rows, out


# ---------------------------------------------------------------------------------------------------------------------
# the engine's own local variables, read while its untouched python source runs
# ---------------------------------------------------------------------------------------------------------------------
_SRC, _START = inspect.getsourcelines(Dn._sim_dyn.py_func)
_REL = next(n for n, s in enumerate(_SRC) if "pc = c[i - 1]; pu = ub[i - 1]; pl = lb[i - 1]" in s)
LINE_AFTER_READ = _START + _REL + 1         # first statement executed after pc / pu / pl were read
LINE_AVG = _START + next(n for n, s in enumerate(_SRC) if "ww = w[i] if use_vol else 1.0" in s)


def trace_day(S, ub, lb, data, didx, P):
    v = S.v
    a, b = int(v["i0"][didx]), int(v["i1"][didx])
    sl = slice(a, b)
    args = (np.array([0], dtype=np.int64), np.array([b - a], dtype=np.int64), v["mod"][sl], v["o"][sl], v["h"][sl], v["l"][sl], v["c"][sl],
            v["so"][sl], v["sh"][sl], v["sl"][sl], v["sc"][sl], np.ones(b - a), ub[sl], lb[sl],
            np.array([data.flatcap[didx]], dtype=np.int64), np.zeros(1), P)
    rec = []
    code = Dn._sim_dyn.py_func.__code__

    def local(frame, event, arg):
        if event == "line":
            if frame.f_lineno == LINE_AFTER_READ:
                f = frame.f_locals
                rec.append(dict(i=int(f["i"]), m=int(f["m"]), pc=float(f["pc"]), pu=float(f["pu"]), pl=float(f["pl"]), avg=float(f["avg"]),
                                pos_before=int(f["pos"]), pos_after=None))
            elif frame.f_lineno == LINE_AVG and rec and rec[-1]["i"] == int(frame.f_locals["i"]):
                rec[-1]["pos_after"] = int(frame.f_locals["pos"])
        return local

    def tracer(frame, event, arg):
        return local if frame.f_code is code else None

    sys.settrace(tracer)
    try:
        res = Dn._sim_dyn.py_func(*args)
    finally:
        sys.settrace(None)
    return rec, res, a


def main(seed=20261223):
    cols = B.raw_cols()
    E = B.engine("now")
    S, d, tr = E["S"], E["d"], E["tr"]
    sig_e = S.sigma(14); dvol_e = S.daily_vol(14)
    days = d.days
    first = int(np.searchsorted(days, np.datetime64(B.START)))
    for tolerant in (False, True):
        H = Hand(cols, tolerant=tolerant)
        assert np.array_equal(H.I.day, days)                      # same list of local days (independent conversion)
        label = "09:30 or 09:31 first bar (engine's documented tolerance)" if tolerant else "09:30 bar required (written spec)"
        hand_valid = np.zeros(len(days), bool); hand_valid[H.valid] = True
        m = np.arange(len(days)) >= first
        print(f"\n=== Part 1 - every day of 2013-2023, hand rule: {label}")
        print(f"valid sessions: hand {int((hand_valid & m).sum())}, engine (Session.ok) {int((S.ok & m).sum())}; "
              f"hand only {[str(x) for x in days[hand_valid & ~S.ok & m]]}; engine only {[str(x) for x in days[~hand_valid & S.ok & m]]}")
        both = np.flatnonzero(hand_valid & S.ok & m)
        worst = dict(O=0.0, pc=0.0, vol=0.0, sig=0.0, ub=0.0, lb=0.0)
        nbad = dict(O=0, pc=0, vol=0, sig=0, ub=0, lb=0); badsig = []; nanmis = 0
        vts = S.v["ts"]
        for k in both:
            hv = H.day_values(k)
            a, b = S.v["i0"][k], S.v["i1"][k]
            kk = S.k[a:b]
            for name, he, ee in (("O", hv["O"], S.O[k]), ("pc", hv["pc"], S.prev_close[k]), ("vol", hv["vol"], dvol_e[k])):
                if (he != he) != (ee != ee):
                    nbad[name] += 1
                elif he == he:
                    diff = abs(he - ee) / abs(ee)
                    worst[name] = max(worst[name], diff)
                    nbad[name] += diff > 1e-12
            for name, he, ee in (("sig", hv["sig"], sig_e[k]), ("ub", hv["ub"][kk], E["ub"][a:b]), ("lb", hv["lb"][kk], E["lb"][a:b])):
                nn = np.isnan(he) != np.isnan(ee)
                ok = ~np.isnan(he) & ~np.isnan(ee)
                diff = np.abs(he[ok] - ee[ok]) / np.abs(ee[ok]) if ok.any() else np.zeros(1)
                if nn.any() or diff.max() > 1e-10:
                    nbad[name] += 1
                    if name == "sig":
                        badsig.append(str(days[k])); nanmis += int(nn.sum())
                worst[name] = max(worst[name], float(diff.max()))
        print(f"days compared (valid for both): {len(both)} x 390 minutes")
        print("days with a mismatch (relative tolerance 1e-10 for profiles, 1e-12 for scalars):", {k: int(v) for k, v in nbad.items()})
        print("largest relative difference where both are defined:", {k: f"{v:.2e}" for k, v in worst.items()})
        if badsig:
            print(f"days whose sigma profile differs ({len(badsig)}, {nanmis} minute cells defined on one side only): {badsig[:40]}")

    # ---------------------------------------------------------------- Part 2: 20 random days in detail
    H = Hand(cols, tolerant=False)
    rng = np.random.default_rng(seed)
    cand = np.flatnonzero(S.ok & (np.arange(len(days)) >= first))
    pick = np.sort(rng.choice(cand, 20, replace=False))
    print("\n=== Part 2 - 20 random days (hand | engine); sigma in basis points of the open")
    print("date        O hand     O engine   PC hand    PC engine  vol14 hand  vol14 eng   expo  sig10:00 h/e      sig12:00 h/e      sig15:30 h/e      UB10:00 hand  UB10:00 eng   LB10:00 hand  LB10:00 eng   max|d sig| max|d UB|  max|d LB|")
    expo = B.exposure(S)
    for k in pick:
        hv = H.day_values(k)
        a, b = S.v["i0"][k], S.v["i1"][k]; kk = S.k[a:b]
        ubd = np.full(N, np.nan); lbd = np.full(N, np.nan); ubd[kk] = E["ub"][a:b]; lbd[kk] = E["lb"][a:b]
        x = lambda t: t - 570
        print(f"{days[k]}  {hv['O']:9.3f}  {S.O[k]:9.3f}  {hv['pc']:9.3f}  {S.prev_close[k]:9.3f}  {hv['vol']:.8f}  {dvol_e[k]:.8f}  {expo[k]:5.3f} "
              f"{hv['sig'][x(600)] * 1e4:7.3f}/{sig_e[k][x(600)] * 1e4:7.3f}  {hv['sig'][x(720)] * 1e4:7.3f}/{sig_e[k][x(720)] * 1e4:7.3f}  {hv['sig'][x(930)] * 1e4:7.3f}/{sig_e[k][x(930)] * 1e4:7.3f}  "
              f"{hv['ub'][x(600)]:12.4f}  {ubd[x(600)]:12.4f}  {hv['lb'][x(600)]:12.4f}  {lbd[x(600)]:12.4f}  "
              f"{np.nanmax(np.abs(hv['sig'] - sig_e[k])):.1e}  {np.nanmax(np.abs(hv['ub'] - ubd)):.1e}  {np.nanmax(np.abs(hv['lb'] - lbd)):.1e}")
        min_expo = min(4.0, 0.02 / hv["vol"])
        assert abs(min_expo - expo[k]) < 1e-9, (min_expo, expo[k])

    # ---------------------------------------------------------------- Part 3: what the engine really reads at each bar
    print("\n=== Part 3 - same 20 days: local variables of oprdyn._sim_dyn at every bar (pc, pu, pl, avg) vs hand values of the PREVIOUS bar")
    print(f"(engine source lines watched: {LINE_AFTER_READ} = first statement after 'pc = c[i - 1]; pu = ub[i - 1]; pl = lb[i - 1]', {LINE_AVG} = update of the average)")
    P = Dn.make_dparams(open_min=570, **B.PAPER)
    print("date        bars  bars checked  marks checked  max|pc-c(M-1)|  max|pu-UB(M-1)|  max|pl-LB(M-1)|  max|avg-A(M-1)|  prev bar is M-1  py trades == compiled trades")
    tot_marks = 0; tot_bars = 0; glob = np.zeros(4)
    for k in pick:
        rec, res, a = trace_day(S, E["ub"], E["lb"], E["dn"], k, P)
        hv = H.day_values(k); mins, rows, A = H.anchored(k)
        pos_of = {int(mm): q for q, mm in enumerate(mins)}
        mx = np.zeros(4); nm = 0; allprev = True
        for r in rec:
            q = pos_of[r["m"]]                     # this bar in the hand arrays; the engine must have read bar q - 1
            pm = int(mins[q - 1])
            if pm != r["m"] - 1:
                allprev = False
            hand = (cols["c"][rows[q - 1]], hv["ub"][pm - 570], hv["lb"][pm - 570], A[q - 1])
            eng = (r["pc"], r["pu"], r["pl"], r["avg"])
            for z in range(4):
                if hand[z] == hand[z] or eng[z] == eng[z]:
                    mx[z] = max(mx[z], abs(hand[z] - eng[z]))
            nm += r["m"] in B.MARKS
        glob = np.maximum(glob, mx); tot_marks += nm; tot_bars += len(rec)
        # trades of the traced python run against the compiled run used for the reported numbers
        t = tr[tr.day_idx == k]
        same = (len(res[0]) == len(t) and np.array_equal(res[2] + a, t.in_idx.values) and np.array_equal(res[4], t.fill.values)
                and np.array_equal(res[5], t.exit.values) and np.array_equal(res[1], t["dir"].values) and np.array_equal(res[6], t.reason.values))
        print(f"{days[k]}  {len(mins):4d}  {len(rec):12d}  {nm:13d}  {mx[0]:14.1e}  {mx[1]:15.1e}  {mx[2]:15.1e}  {mx[3]:15.1e}  {str(allprev):>15}  {same} ({len(t)} trades)")
    print(f"total: {tot_bars} bars and {tot_marks} decision marks checked on 20 days; largest absolute differences pc {glob[0]:.1e}, pu {glob[1]:.1e}, pl {glob[2]:.1e}, avg {glob[3]:.1e} (price units)")

    # ---------------------------------------------------------------- Part 4: the awkward days, same reading of the engine's variables
    print("\n=== Part 4 - awkward days (hand rule with the 09:31 tolerance): first bar at 09:31, day after the 62-session hole, data stopping early,")
    print("    13:00 closes, circuit-breaker day, day with 48 bars, days without a 15:00 bar")
    HT = Hand(cols, tolerant=True)
    special = ["2013-10-02", "2013-10-04", "2013-05-23", "2015-11-02", "2017-07-03", "2019-07-03", "2020-03-12", "2016-05-16", "2014-01-14", "2013-12-11", "2018-02-02", "2023-11-24"]
    print("date        bars  bars checked  max|pc-c(prev)|  max|pu-UB(prev)|  max|pl-LB(prev)|  max|avg-A(prev)|  cells NaN on one side only  trades (engine)  py == compiled")
    for sday in special:
        k = int(np.searchsorted(days, np.datetime64(sday)))
        rec, res, a = trace_day(S, E["ub"], E["lb"], E["dn"], k, P)
        hv = HT.day_values(k); mins, rows, A = HT.anchored(k)
        pos_of = {int(mm): q for q, mm in enumerate(mins)}
        mx = np.zeros(4); one_side = 0
        for r in rec:
            q = pos_of[r["m"]]; pm = int(mins[q - 1])
            hand = (cols["c"][rows[q - 1]], hv["ub"][pm - 570], hv["lb"][pm - 570], A[q - 1])
            eng = (r["pc"], r["pu"], r["pl"], r["avg"])
            for z in range(4):
                if (hand[z] == hand[z]) != (eng[z] == eng[z]):
                    one_side += 1
                elif hand[z] == hand[z]:
                    mx[z] = max(mx[z], abs(hand[z] - eng[z]))
        t = tr[tr.day_idx == k]
        same = (len(res[0]) == len(t) and np.array_equal(res[2] + a, t.in_idx.values) and np.array_equal(res[4], t.fill.values)
                and np.array_equal(res[5], t.exit.values) and np.array_equal(res[6], t.reason.values))
        desc = ", ".join(f"{int(x.dir):+d} {int(x.entry_min) // 60:02d}:{int(x.entry_min) % 60:02d}->{int(x.exit_min) // 60:02d}:{int(x.exit_min) % 60:02d} {L.REASONS[int(x.reason)]}" for x in t.itertuples())
        print(f"{sday}  {len(mins):4d}  {len(rec):12d}  {mx[0]:15.1e}  {mx[1]:16.1e}  {mx[2]:16.1e}  {mx[3]:16.1e}  {one_side:26d}  {desc if desc else '-':s}  {same}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20261223)
