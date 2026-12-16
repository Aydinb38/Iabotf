#!/usr/bin/env python3
"""
Reimplementation independante (lente, lisible) de la strategie C1G.

Ecrite a partir de docs/nas100/SPEC.md §3 et §4 UNIQUEMENT (sans lire tools/nas100/engine.py).
N'importe aucun module du depot. Lit data/nas100/cfd_m1.parquet en filtrant < 2025-07-01
des le chargement (periode de reserve interdite).

Conventions (SPEC §4.1) :
  - index = heure de New York naive, horodatage = ouverture de la bougie M1 ;
  - bougie t (0..389) = minute qui commence t minutes apres 09:30 ;
  - controle tt = cloture de la bougie tt-1 ; execution a l'ouverture de la bougie tt.

Choix faits la ou la specification est muette (chacun est une option, voir OPTS) :
  A1  prix d'entree de reference du stop/objectif = prix execute (ecart + glissement compris) ;
  A2  le stop et l'objectif sont surveilles des la bougie d'entree ;
  A3  l'entree exige la bougie tt-1 cotee (§4.2) ET la bougie tt cotee (§4.4, colonne Moteur) ;
  A4  a un controle ou a 15:55, la sortie decidee (suiveuse / horaire) passe avant le stop
      meme si l'ouverture a franchi le stop ;
  A5  minute sans cotation : ecart = dernier ecart connu ;
  A6  objectif touche si haut >= objectif (achat) ou bas + ecart <= objectif (vente), execute a son prix ;
  A7  ouverture au-dela du stop d'une vente : jugee sur ouverture + ecart, executee a ouverture + ecart ;
  A8  les « seances completes » (sigma, PC) sont definies par le seul nombre de bougies cotees (>= 380),
      sans reference au calendrier.
"""
import datetime as dt
import os
import tempfile

import numpy as np
import pandas as pd

ICI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(ICI)))
PARQUET = os.path.join(REPO, 'data', 'nas100', 'cfd_m1.parquet')
# dossier de travail hors du depot (cache des seances, sorties)
OUT = os.environ.get('NAS100_VERIF_TMP') or os.path.join(tempfile.gettempdir(), 'nas100_verif')
os.makedirs(OUT, exist_ok=True)
HOLDOUT = pd.Timestamp('2025-07-01')
NB = 390  # bougies 09:30 .. 15:59


# --------------------------------------------------------------------------- donnees
def load_cfd():
    df = pd.read_parquet(PARQUET, filters=[('time', '<', HOLDOUT)])
    df = df[df.index < HOLDOUT]  # ceinture et bretelles
    assert df.index.max() < HOLDOUT
    assert df.index.is_monotonic_increasing and df.index.is_unique
    return df[['open', 'high', 'low', 'close', 'spread']]


class Session:
    __slots__ = ('date', 'quoted', 'o', 'h', 'l', 'c', 'sp', 'nq', 'O', 'complete', 'o930_missing')


def build_sessions(df):
    """Une Session par date ayant au moins une ligne dans les donnees (cours reportes §4.1)."""
    idx = df.index.values
    op = df['open'].values
    hi = df['high'].values
    lo = df['low'].values
    cl = df['close'].values
    sp = df['spread'].values
    days = np.unique(idx.astype('datetime64[D]'))
    out = {}
    for d in days:
        start = d.astype('datetime64[m]') + np.timedelta64(9 * 60 + 30, 'm')
        i0 = int(np.searchsorted(idx, start.astype(idx.dtype), side='left'))
        end = start + np.timedelta64(NB, 'm')
        i1 = int(np.searchsorted(idx, end.astype(idx.dtype), side='left'))
        s = Session()
        s.date = pd.Timestamp(d).date()
        s.quoted = np.zeros(NB, dtype=bool)
        s.o = np.full(NB, np.nan)
        s.h = np.full(NB, np.nan)
        s.l = np.full(NB, np.nan)
        s.c = np.full(NB, np.nan)
        s.sp = np.full(NB, np.nan)
        # derniere cloture connue avant 09:30 (peut venir d'un jour anterieur)
        last_close = cl[i0 - 1] if i0 > 0 else np.nan
        last_spread = sp[i0 - 1] if i0 > 0 else np.nan
        # position de chaque ligne dans la seance
        pos = {}
        for i in range(i0, i1):
            t = int((idx[i] - start.astype(idx.dtype)) / np.timedelta64(1, 'm'))
            pos[t] = i
        for t in range(NB):
            if t in pos:
                i = pos[t]
                s.quoted[t] = True
                s.o[t], s.h[t], s.l[t], s.c[t], s.sp[t] = op[i], hi[i], lo[i], cl[i], sp[i]
                last_close = cl[i]
                last_spread = sp[i]
            else:
                s.o[t] = s.h[t] = s.l[t] = s.c[t] = last_close
                s.sp[t] = last_spread  # choix A5
        s.nq = int(s.quoted.sum())
        s.o930_missing = not s.quoted[0]
        s.O = s.o[0]  # ouverture 09:30, ou derniere cloture connue avant 09:30 si elle manque
        s.complete = s.nq >= 380
        out[s.date] = s
    return out


# --------------------------------------------------------------------------- calendrier par regles
def _nth_weekday(year, month, weekday, n):
    d = dt.date(year, month, 1)
    while d.weekday() != weekday:
        d += dt.timedelta(days=1)
    return d + dt.timedelta(days=7 * (n - 1))


def _last_weekday(year, month, weekday):
    d = dt.date(year + (month == 12), (month % 12) + 1, 1) - dt.timedelta(days=1)
    while d.weekday() != weekday:
        d -= dt.timedelta(days=1)
    return d


def _easter(year):
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    L = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * L) // 451
    month = (h + L - 7 * m + 114) // 31
    day = ((h + L - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def _observed(d):
    if d.weekday() == 5:
        return d - dt.timedelta(days=1)
    if d.weekday() == 6:
        return d + dt.timedelta(days=1)
    return d


def nyse_holidays(year):
    hol = set()
    ny = dt.date(year, 1, 1)
    if ny.weekday() == 6:
        hol.add(dt.date(year, 1, 2))
    elif ny.weekday() != 5:  # samedi : pas de report au vendredi 31/12
        hol.add(ny)
    hol.add(_nth_weekday(year, 1, 0, 3))   # Martin Luther King
    hol.add(_nth_weekday(year, 2, 0, 3))   # Washington
    hol.add(_easter(year) - dt.timedelta(days=2))  # Vendredi saint
    hol.add(_last_weekday(year, 5, 0))     # Memorial Day
    if year >= 2022:
        hol.add(_observed(dt.date(year, 6, 19)))  # Juneteenth
    hol.add(_observed(dt.date(year, 7, 4)))
    hol.add(_nth_weekday(year, 9, 0, 1))   # Labor Day
    hol.add(_nth_weekday(year, 11, 3, 4))  # Thanksgiving
    hol.add(_observed(dt.date(year, 12, 25)))
    return hol


def nyse_early_closes(year):
    ec = set()
    ec.add(_nth_weekday(year, 11, 3, 4) + dt.timedelta(days=1))  # lendemain de Thanksgiving
    d = dt.date(year, 12, 24)
    if d.weekday() <= 3:  # lundi..jeudi (vendredi 24 = ferie observe)
        ec.add(d)
    d = dt.date(year, 7, 3)
    if d.weekday() <= 3:  # 4 juillet du mardi au vendredi
        ec.add(d)
    return ec


_CAL = {}


def is_calendar_day(d):
    """Lundi-vendredi, hors feries NYSE et hors clotures anticipees a 13:00 (calendrier par regles)."""
    if d.weekday() >= 5:
        return False
    if d.year not in _CAL:
        _CAL[d.year] = (nyse_holidays(d.year), nyse_early_closes(d.year))
    hol, ec = _CAL[d.year]
    return d not in hol and d not in ec


# --------------------------------------------------------------------------- strategie
SLIP_MKT = 0.25
SLIP_STOP = 0.50

OPTS = dict(
    stop_ref='fill',            # A1 : 'fill' | 'ask_noslip' | 'raw_open'
    stop_on_entry_bar=True,     # A2
    need_prev_bar=True,         # A3 (§4.2)
    need_exec_bar=True,         # A3 (§4.4)
    sched_exit_first=True,      # A4
    complete_needs_calendar=False,  # A8 (False = lecture litterale de la spec)
)


def day_stats(sessions, dates_sorted, complete_dates, d, N):
    """sigma(t) (t = 0..389), dv, PC pour le jour d, a partir des N dernieres seances completes < d."""
    # complete_dates est triee ; on prend celles strictement anterieures a d
    import bisect
    j = bisect.bisect_left(complete_dates, d)
    if j < N:
        return None
    prev = complete_dates[j - N:j]
    acc = np.zeros(NB)
    for pd_ in prev:
        s = sessions[pd_]
        acc += np.abs(s.c / s.O - 1.0)
    sigma = acc / N
    PC = sessions[prev[-1]].c[NB - 1]
    return sigma, sigma[NB - 1], PC


def simulate(sessions, start, end, k, s_mult, N, p_mult, max_tr, g_min=0.1, opts=None, diag=None):
    o = dict(OPTS)
    if opts:
        o.update(opts)
    start = pd.Timestamp(start).date()
    end = pd.Timestamp(end).date()
    dates_sorted = sorted(sessions)
    if o['complete_needs_calendar']:
        complete_dates = [d for d in dates_sorted if sessions[d].complete and is_calendar_day(d)]
    else:
        complete_dates = [d for d in dates_sorted if sessions[d].complete]
    trades = []
    for d in dates_sorted:
        if d < start or d > end:
            continue
        if not is_calendar_day(d):
            continue
        st = day_stats(sessions, dates_sorted, complete_dates, d, N)
        if st is None:
            continue
        sigma, dv, PC = st
        S = sessions[d]
        O = S.O
        g = (O / PC - 1.0) / dv
        if g >= g_min:
            side = 1
        elif g <= -g_min:
            side = -1
        else:
            side = 0
        if diag is not None:
            diag[d] = dict(O=O, PC=PC, dv=dv, g=g, side=side, nq=S.nq)
        if side == 0:
            continue

        pos = 0
        ntr = 0
        cur = None
        tp_sum = 0.0  # somme des (h+l+c)/3 des bougies 0..t-1
        for t in range(NB):
            # ---------------- decisions prises a la cloture de la bougie t-1, executees a l'ouverture de t
            sched_exit = None
            if pos != 0 and t == 385:
                sched_exit = 'horaire'
            is_check = (t % 30 == 0) and (30 <= t <= 360)
            if is_check:
                C = S.c[t - 1]
                UB = O * (1.0 + k * sigma[t - 1])
                LB = O * (1.0 - k * sigma[t - 1])
                A = tp_sum / t
                if pos != 0:
                    if pos > 0 and C < max(UB, A):
                        sched_exit = 'suiveur'
                    elif pos < 0 and C > min(LB, A):
                        sched_exit = 'suiveur'
                    # pas de nouvelle entree a un controle ou une position existait
                else:
                    ok = t <= 330 and ntr < max_tr
                    if o['need_prev_bar'] and not S.quoted[t - 1]:
                        ok = False
                    if o['need_exec_bar'] and not S.quoted[t]:
                        ok = False
                    if ok and ((side > 0 and C > UB) or (side < 0 and C < LB)):
                        raw = S.o[t]
                        spd = S.sp[t]
                        if side > 0:
                            fill = raw + spd + SLIP_MKT
                            ref = {'fill': fill, 'ask_noslip': raw + spd, 'raw_open': raw}[o['stop_ref']]
                            stop = ref - s_mult * dv * O
                            target = ref + p_mult * dv * O if p_mult > 0 else None
                        else:
                            fill = raw - SLIP_MKT
                            ref = {'fill': fill, 'ask_noslip': raw, 'raw_open': raw}[o['stop_ref']]
                            stop = ref + s_mult * dv * O
                            target = ref - p_mult * dv * O if p_mult > 0 else None
                        pos = side
                        ntr += 1
                        cur = dict(date=d, side=side, t_in=t, entry=fill, stop=stop, target=target,
                                   raw_in=raw, sp_in=spd, C=C, UB=UB, LB=LB, A=A, dv=dv, O=O, g=g,
                                   entry_bar=True)

            # ---------------- execution de la bougie t
            if pos != 0:
                op_, hi_, lo_, sp_ = S.o[t], S.h[t], S.l[t], S.sp[t]
                exit_px = None
                reason = None
                just_in = cur['t_in'] == t
                # ouverture au-dela du stop ?
                gap_stop = False
                if not just_in:
                    if pos > 0 and op_ <= cur['stop']:
                        gap_stop = True
                    if pos < 0 and op_ + sp_ >= cur['stop']:
                        gap_stop = True
                if sched_exit is not None and (o['sched_exit_first'] or not gap_stop):
                    exit_px = (op_ - SLIP_MKT) if pos > 0 else (op_ + sp_ + SLIP_MKT)
                    reason = sched_exit
                elif (not just_in) or o['stop_on_entry_bar']:
                    if pos > 0:
                        if lo_ <= cur['stop']:
                            exit_px = min(cur['stop'], op_) - SLIP_STOP if not just_in else cur['stop'] - SLIP_STOP
                            reason = 'stop'
                        elif cur['target'] is not None and hi_ >= cur['target']:
                            exit_px = cur['target']
                            reason = 'objectif'
                    else:
                        if hi_ + sp_ >= cur['stop']:
                            exit_px = (max(cur['stop'], op_ + sp_) + SLIP_STOP) if not just_in else cur['stop'] + SLIP_STOP
                            reason = 'stop'
                        elif cur['target'] is not None and lo_ + sp_ <= cur['target']:
                            exit_px = cur['target']
                            reason = 'objectif'
                if exit_px is not None:
                    cur['t_out'] = t
                    cur['exit'] = exit_px
                    cur['reason'] = reason
                    cur['pts'] = (exit_px - cur['entry']) * pos
                    cur['exit_quoted'] = bool(S.quoted[t])
                    trades.append(cur)
                    cur = None
                    pos = 0
            tp_sum += (S.h[t] + S.l[t] + S.c[t]) / 3.0
        if pos != 0:
            # ne devrait jamais arriver : la sortie horaire a 385 solde tout
            cur['t_out'] = NB
            cur['exit'] = np.nan
            cur['reason'] = 'OUVERT_EN_FIN_DE_JOUR'
            cur['pts'] = np.nan
            cur['exit_quoted'] = False
            trades.append(cur)
    cols = ['date', 'side', 't_in', 't_out', 'entry', 'exit', 'reason', 'pts', 'stop', 'target',
            'raw_in', 'sp_in', 'C', 'UB', 'LB', 'A', 'dv', 'O', 'g', 'exit_quoted']
    return pd.DataFrame(trades, columns=cols) if trades else pd.DataFrame(columns=cols)


def minute_label(t):
    m = 9 * 60 + 30 + int(t)
    return '%02d:%02d' % (m // 60, m % 60)


CACHE = os.path.join(OUT, 'sessions.pkl')


def get_sessions(rebuild=False):
    """Seances (cours reportes) avec cache local dans le dossier temporaire."""
    import pickle
    if os.path.exists(CACHE) and not rebuild:
        with open(CACHE, 'rb') as f:
            raw = pickle.load(f)
        out = {}
        for d, attrs in raw.items():
            s = Session()
            for a, v in attrs.items():
                setattr(s, a, v)
            out[d] = s
        return out
    sessions = build_sessions(load_cfd())
    assert max(sessions) < HOLDOUT.date()
    with open(CACHE, 'wb') as f:
        pickle.dump({d: {a: getattr(s, a) for a in Session.__slots__} for d, s in sessions.items()}, f)
    return sessions


PARAMS = {'A': (1.2, 0.5, 60, 1.0, 2), 'B': (1.0, 0.35, 14, 0.0, 1)}  # k, s, N, p, max

if __name__ == '__main__':
    import time
    t0 = time.time()
    sessions = get_sessions(rebuild=True)
    print('seances', len(sessions), min(sessions), max(sessions), '%.1fs' % (time.time() - t0))
    for name, (k, s_, N, p, m) in PARAMS.items():
        tr = simulate(sessions, '2022-01-01', '2024-12-31', k, s_, N, p, m)
        tr.to_csv(os.path.join(OUT, 'mine_%s.csv' % name), index=False)
        print(name, 'trades', len(tr), 'somme pts %.3f' % tr['pts'].sum(),
              tr['reason'].value_counts().to_dict())
