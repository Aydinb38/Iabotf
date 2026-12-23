#!/usr/bin/env python3
"""
dynref_common.py -- helpers shared by the dynref_* audit scripts:
running the engine under audit exactly as its author does, and putting its
trades and the reference trades in one comparable form.

HOLDOUT GUARD: everything is loaded from data/idx_dv only.
"""
from __future__ import annotations

import datetime as dt
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
IDX_DV = os.path.join(ROOT, "data", "idx_dv")
assert IDX_DV.endswith(os.path.join("data", "idx_dv"))
sys.path.insert(0, os.path.join(ROOT, "tools", "research"))
sys.path.insert(0, HERE)

START = dt.date(2013, 1, 1)
END = dt.date(2023, 12, 31)
ENGINE_KW = dict(first=600, step=30, xstep=30, trail=3, last_entry=960, flat_time=959)


def parquet_path(symbol: str = "US100") -> str:
    return os.path.join(IDX_DV, f"{symbol}.parquet")


def engine_load(symbol: str = "US100"):
    import oprlib as L
    return L.load(symbol, idx_dir=IDX_DV)


def engine_run(data, start="2013-01-01", end="2024-01-01", **kw):
    """the call of the task statement; returns (Session, ub, lb, mask, trades)"""
    import oprdyn as Dn
    S = Dn.Session(data)
    ub, lb = S.noise_bands(14, 1.0)
    dm = data.subset(start, end)
    args = dict(ENGINE_KW)
    args.update(kw)
    tr = Dn.run_dyn(S, ub, lb, days_mask=dm, **args)
    return S, ub, lb, dm, tr


def now_scale(target_bps: float = 0.5, symbol: str = "US100") -> dict:
    """{year: factor} that brings the median of sc/c (09:30-15:59 New York bars of the year) to target_bps.
    Computed from the raw parquet with zoneinfo, without oprlib.  Years without a recorded spread get 0."""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    df = pd.read_parquet(parquet_path(symbol), columns=["ts", "c", "sc"])
    ts = df["ts"].to_numpy()
    hours = np.unique(ts // 3600)
    off_h = {int(h): int(_dt.datetime.fromtimestamp(int(h) * 3600, ny).utcoffset().total_seconds()) for h in hours}
    loc = ts + np.array([off_h[int(h)] for h in (ts // 3600)], dtype=np.int64)
    minute = (loc % 86400) // 60
    year = pd.to_datetime((loc // 86400) * 86400, unit="s").year.to_numpy()
    m = (minute >= 570) & (minute <= 959)
    bps = df["sc"].to_numpy()[m] / df["c"].to_numpy()[m] * 1e4
    out = {}
    for y in np.unique(year[m]):
        med = float(np.median(bps[year[m] == y]))
        out[int(y)] = target_bps / med if med > 0.05 else 0.0
    return out


def engine_trades_frame(tr: pd.DataFrame) -> pd.DataFrame:
    """engine trades with the column names of the reference"""
    out = pd.DataFrame({
        "date": [pd.Timestamp(x).date() for x in tr["date"].values],
        "dir": tr["dir"].astype(int).values,
        "entry_min": tr["entry_min"].astype(int).values,
        "exit_min": tr["exit_min"].astype(int).values,
        "entry": tr["fill"].values,
        "exit": tr["exit"].values,
        "ret": tr["ret"].values,
        "reason": tr["reason"].astype(int).values,
    })
    return out


def by_day(trades: pd.DataFrame) -> dict:
    """{date: [(dir, entry_min, exit_min, entry, exit), ...]}"""
    out = {}
    for r in trades.itertuples(index=False):
        out.setdefault(r.date, []).append((int(r.dir), int(r.entry_min), int(r.exit_min), float(r.entry), float(r.exit)))
    return out


def same_trade(a, b, tol=1e-9) -> bool:
    return a[0] == b[0] and a[1] == b[1] and a[2] == b[2] and abs(a[3] - b[3]) <= tol and abs(a[4] - b[4]) <= tol


def same_day(la, lb, tol=1e-9) -> bool:
    return len(la) == len(lb) and all(same_trade(a, b, tol) for a, b in zip(la, lb))


def diff_days(da: dict, db: dict, tol=1e-9) -> list:
    """sorted list of the days whose trade lists differ"""
    out = []
    for d in sorted(set(da) | set(db)):
        if not same_day(da.get(d, []), db.get(d, []), tol):
            out.append(d)
    return out


def match_counts(da: dict, db: dict, tol=1e-9) -> dict:
    """trade-by-trade match statistics between two {date: trades} maps"""
    n_a = sum(len(v) for v in da.values())
    n_b = sum(len(v) for v in db.values())
    exact = 0
    same_entry = 0          # same date, direction, entry minute and entry price, another exit
    same_key = 0            # same date, direction, entry minute, exit minute, another price
    only_a = 0
    only_b = 0
    for d in set(da) | set(db):
        la = list(da.get(d, []))
        lb = list(db.get(d, []))
        used = [False] * len(lb)
        rest = []
        for a in la:
            hit = None
            for j, b in enumerate(lb):
                if not used[j] and same_trade(a, b, tol):
                    hit = j
                    break
            if hit is None:
                rest.append(a)
            else:
                used[hit] = True
                exact += 1
        lb_rest = [b for j, b in enumerate(lb) if not used[j]]
        used2 = [False] * len(lb_rest)
        for a in rest:
            kind = None
            for j, b in enumerate(lb_rest):
                if used2[j]:
                    continue
                if a[0] == b[0] and a[1] == b[1] and a[2] == b[2]:
                    kind = "key"
                elif a[0] == b[0] and a[1] == b[1] and abs(a[3] - b[3]) <= tol:
                    kind = "entry"
                if kind:
                    used2[j] = True
                    break
            if kind == "key":
                same_key += 1
            elif kind == "entry":
                same_entry += 1
            else:
                only_a += 1
        only_b += sum(1 for u in used2 if not u)
    return dict(n_a=n_a, n_b=n_b, exact=exact, same_key_other_price=same_key, same_entry_other_exit=same_entry,
                only_a=only_a, only_b=only_b)


def hhmm(minute) -> str:
    return f"{int(minute) // 60:02d}:{int(minute) % 60:02d}"


def fmt_trades(lst) -> str:
    if not lst:
        return "(no trade)"
    return "; ".join(f"{'L' if t[0] > 0 else 'S'} {hhmm(t[1])}->{hhmm(t[2])} {t[3]:.3f}->{t[4]:.3f} "
                     f"({1e4 * t[0] * (t[4] - t[3]) / t[3]:+.1f}bp)" for t in lst)


def day_sum(lst) -> float:
    return sum(t[0] * (t[4] - t[3]) / t[3] for t in lst)
