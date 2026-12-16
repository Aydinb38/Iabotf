"""Simulateur de référence, écrit d'après docs/nas100/SPEC.md §3 et §4 uniquement (pas d'après engine.py).
Lent, séquentiel, sans matrice [jour, minute] partagée avec le moteur : sert à contredire le noyau numba."""
from common import *
from nasdata import session_kind          # seul emprunt : le calendrier par règles (vérifié à part)

def prepare(df):
    """Par date civile : tableaux de séance 09:30-15:59 (390 bougies), cours reportés, indicateur 'cotée'."""
    df = df.sort_index()
    days = {}
    close_all = df.close
    idx = df.index
    dates = pd.date_range(idx.min().normalize(), idx.max().normalize(), freq="D")
    pos_open = np.searchsorted(idx.values, (dates + pd.Timedelta(hours=9, minutes=30)).values)
    pos_close = np.searchsorted(idx.values, (dates + pd.Timedelta(hours=16)).values)
    O_, H_, L_, C_, S_ = df.open.values, df.high.values, df.low.values, df.close.values, df.spread.values
    for d, a, b in zip(dates, pos_open, pos_close):
        if a == 0:
            continue                                            # aucun cours connu avant : pas de report possible
        o = np.empty(390); h = np.empty(390); l = np.empty(390); c = np.empty(390); sp = np.empty(390)
        q = np.zeros(390, dtype=bool)
        last = C_[a - 1]                                        # dernière clôture connue avant 09:30
        lastsp = np.nan
        mins = ((idx.values[a:b] - (d + pd.Timedelta(hours=9, minutes=30)).to_datetime64()) / np.timedelta64(1, "m")).astype(int)
        j = 0
        for t in range(390):
            if j < len(mins) and mins[j] == t:
                o[t], h[t], l[t], c[t], sp[t] = O_[a + j], H_[a + j], L_[a + j], C_[a + j], S_[a + j]
                q[t] = True
                last = c[t]; lastsp = sp[t]
                j += 1
            else:                                               # cours reporté : o = h = l = c = dernière clôture connue
                o[t] = h[t] = l[t] = c[t] = last
                sp[t] = lastsp
        days[d] = dict(o=o, h=h, l=l, c=c, sp=sp, q=q, nq=int(q.sum()))
    return days

def simulate(days, k, s, N, p, maxtr, gmin=0.1, slip=0.25, sslip=0.5, require_exec_bar=False, log=None):
    dates = sorted(days)
    kind = dict(zip(dates, session_kind(pd.DatetimeIndex(dates))))
    hist = []                 # séances complètes passées : (O, clôtures reportées)
    trades = []
    for d in dates:
        S = days[d]
        O = S["o"][0]
        complete = S["nq"] >= 380
        tradable = kind[d] == 0 and len(hist) >= N
        if tradable:
            last = hist[-N:]
            sig = np.mean([np.abs(cc / oo - 1.0) for oo, cc in last], axis=0)      # σ(t), t = 0..389
            dv = sig[389]
            PC = hist[-1][1][389]
            g = (O / PC - 1.0) / dv
            side = 1 if g >= gmin else (-1 if g <= -gmin else 0)
            if log is not None:
                log.append((d, O, PC, dv, g, side))
            if side != 0:
                o, h, l, c, sp, q = S["o"], S["h"], S["l"], S["c"], S["sp"], S["q"]
                pos = 0; ntr = 0; want = 0; wexit = False
                ent = stop = tp = sld = 0.0; t_in = 0
                tp_sum = 0.0
                for t in range(390):
                    # ---- ouverture de la bougie t
                    if pos != 0 and (t == 385 or wexit):
                        px = o[t] - slip if pos > 0 else o[t] + sp[t] + slip
                        trades.append((d, t_in, t, pos, ent, px, sld, 1 if t == 385 else 2)); pos = 0
                    wexit = False
                    if t == 385:
                        break
                    if want != 0 and pos == 0:
                        sld = s * dv * O
                        if want > 0:
                            ent = o[t] + sp[t] + slip; stop = ent - sld; tp = ent + p * dv * O if p > 0 else 0.0
                        else:
                            ent = o[t] - slip; stop = ent + sld; tp = ent - p * dv * O if p > 0 else 0.0
                        pos = want; t_in = t; ntr += 1
                    want = 0
                    # ---- pendant la bougie t : stop d'abord, puis objectif
                    if pos > 0:
                        if l[t] <= stop:
                            trades.append((d, t_in, t, pos, ent, min(stop, o[t]) - sslip, sld, 3)); pos = 0
                        elif tp > 0 and h[t] >= tp:
                            trades.append((d, t_in, t, pos, ent, tp, sld, 4)); pos = 0
                    elif pos < 0:
                        if h[t] + sp[t] >= stop:
                            trades.append((d, t_in, t, pos, ent, max(stop, o[t] + sp[t]) + sslip, sld, 3)); pos = 0
                        elif tp > 0 and l[t] + sp[t] <= tp:
                            trades.append((d, t_in, t, pos, ent, tp, sld, 4)); pos = 0
                    # ---- contrôle tt = t + 1 (clôture de la bougie t)
                    tp_sum += (h[t] + l[t] + c[t]) / 3.0
                    tt = t + 1
                    if tt % 30 == 0 and 30 <= tt <= 360:
                        C = c[t]; UB = O * (1 + k * sig[t]); LB = O * (1 - k * sig[t]); A = tp_sum / tt
                        had = pos != 0
                        if pos > 0 and C < max(UB, A):
                            wexit = True
                        elif pos < 0 and C > min(LB, A):
                            wexit = True
                        if tt <= 330 and not had and ntr < maxtr and q[t] and (not require_exec_bar or q[t + 1]):
                            if side > 0 and C > UB:
                                want = 1
                            elif side < 0 and C < LB:
                                want = -1
        if complete:
            hist.append((O, S["c"].copy()))
    T = pd.DataFrame(trades, columns=["date", "t_in", "t_out", "dir", "entry", "exit", "sld", "reason"])
    T["ret"] = T.dir * (T.exit - T.entry) / T.entry
    T["R"] = T.dir * (T.exit - T.entry) / T.sld
    return T
