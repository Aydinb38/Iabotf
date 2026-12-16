#!/usr/bin/env python3
"""Extension : les 108 combinaisons de la grille (SPEC §4.3) sur toute la periode hors reserve (2011 -> 2025-06),
moteur (journal=False) contre ma reimplementation. Rien n'est ecrit dans le depot."""
import itertools
import os
import sys
import time

import tempfile

os.environ.setdefault('PYTHONDONTWRITEBYTECODE', '1')
ICI = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('NAS100_VERIF_TMP') or os.path.join(tempfile.gettempdir(), 'nas100_verif')
os.makedirs(OUT, exist_ok=True)
os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(OUT, 'numba_cache'))
sys.dont_write_bytecode = True
sys.path.insert(0, ICI)
sys.path.insert(0, os.path.dirname(ICI))

import numpy as np
import pandas as pd

import reimpl
import compare as cmp
from engine import load_prep, run

REASON = cmp.REASON


def engine_trades(P, k, s_, p, m):
    t, s = run(P, journal=False, anchor='open', gap_min=0.1, trail=2, t_last=330, t_exit=385,
               k_in=k, k_out=k, sl_mult=s_, tp_mult=p, max_tr=m)
    assert (t['date'] < pd.Timestamp('2025-07-01')).all()
    e = t.copy()
    e['date'] = e['date'].dt.date
    e['t_in'] = e['t_in'].astype(int)
    e['t_out'] = e['t_out'].astype(int)
    e['side'] = e['dir'].astype(int)
    e['reason'] = e['reason'].astype(int).map(REASON)
    e['pts'] = (e['exit'] - e['entry']) * e['side']
    return e, s


if __name__ == '__main__':
    S = reimpl.get_sessions()
    rows = []
    alldiff = []
    t0 = time.time()
    for N in (14, 30, 60):
        P = load_prep('2011-01-01', '2025-07-01', nlook=N, cost='hist')
        assert P.dates.max() < pd.Timestamp('2025-07-01')
        for k, s_, p, m in itertools.product((1.0, 1.2, 1.5), (0.35, 0.5, 0.75), (0.0, 1.0), (1, 2)):
            e, st = engine_trades(P, k, s_, p, m)
            mine = reimpl.simulate(S, '2011-01-01', '2025-06-30', k, s_, N, p, m)
            res, oe, om, diff, both = cmp.compare(e, mine, verbose=False)
            res.update(k=k, s=s_, N=N, p=p, max=m)
            rows.append(res)
            for lab, x in (('seul_moteur', oe), ('seul_moi', om), ('diff', diff)):
                if len(x):
                    y = x.copy()
                    y['type'] = lab
                    y['k'], y['s'], y['N'], y['p'], y['max'] = k, s_, N, p, m
                    alldiff.append(y)
            print('N=%d k=%.1f s=%.2f p=%.1f max=%d : moteur %d, moi %d, identiques %d, seul_moteur %d, seul_moi %d, diff %d | somme %.3f / %.3f (%.0fs)' % (
                N, k, s_, p, m, res['n_engine'], res['n_mine'], res['n_identical'], res['only_engine'], res['only_mine'], res['differ'],
                res['sum_engine'], res['sum_mine'], time.time() - t0), flush=True)
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(OUT, 'grid_compare.csv'), index=False)
    if alldiff:
        pd.concat(alldiff).to_csv(os.path.join(OUT, 'grid_diffs.csv'), index=False)
    print('TOTAL combinaisons', len(r), '| trades moteur', r['n_engine'].sum(), '| moi', r['n_mine'].sum(), '| identiques', r['n_identical'].sum(),
          '| seul_moteur', r['only_engine'].sum(), '| seul_moi', r['only_mine'].sum(), '| diff', r['differ'].sum())
