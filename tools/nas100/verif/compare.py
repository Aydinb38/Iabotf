#!/usr/bin/env python3
"""Comparaison trade par trade : moteur contre la reimplementation independante (fonction compare, utilisee par compare_grid.py)."""

import numpy as np
import pandas as pd

REASON = {1: 'horaire', 2: 'suiveur', 3: 'stop', 4: 'objectif'}
TOL = 0.02


def compare(e, m, verbose=True):
    key = ['date', 't_in']
    j = e.merge(m, on=key, how='outer', suffixes=('_e', '_m'), indicator=True)
    only_e = j[j['_merge'] == 'left_only']
    only_m = j[j['_merge'] == 'right_only']
    both = j[j['_merge'] == 'both'].copy()
    both['d_entry'] = (both['entry_e'] - both['entry_m']).abs()
    both['d_exit'] = (both['exit_e'] - both['exit_m']).abs()
    both['same'] = ((both['side_e'] == both['side_m']) & (both['d_entry'] <= TOL) & (both['d_exit'] <= TOL)
                    & (both['t_out_e'] == both['t_out_m']) & (both['reason_e'] == both['reason_m']))
    diff = both[~both['same']]
    res = dict(n_engine=len(e), n_mine=len(m), n_identical=int(both['same'].sum()),
               only_engine=len(only_e), only_mine=len(only_m), differ=len(diff),
               sum_engine=float(e['pts'].sum()), sum_mine=float(m['pts'].sum()),
               max_d_entry=float(both['d_entry'].max()), max_d_exit=float(both['d_exit'].max()))
    if verbose:
        print(res)
        if len(only_e):
            print('--- seulement moteur'); print(only_e[['date', 't_in', 'side_e', 't_out_e', 'entry_e', 'exit_e', 'reason_e']].to_string())
        if len(only_m):
            print('--- seulement moi'); print(only_m[['date', 't_in', 'side_m', 't_out_m', 'entry_m', 'exit_m', 'reason_m']].to_string())
        if len(diff):
            print('--- differents')
            print(diff[['date', 't_in', 'side_e', 'side_m', 't_out_e', 't_out_m', 'entry_e', 'entry_m', 'exit_e', 'exit_m',
                        'reason_e', 'reason_m', 'd_entry', 'd_exit']].to_string())
    return res, only_e, only_m, diff, both

