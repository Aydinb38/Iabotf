#!/usr/bin/env python3
"""Accès aux données Nasdaq 100 pour la recherche — avec VERROU du holdout.

Convention de temps : heure de New York (naïve), horodatage = OUVERTURE de la bougie M1.
Journée de bourse D = de 18:00 (veille) à 16:59 ; indice de minute m = minutes écoulées depuis 18:00 la veille :
    18:00 -> 0     00:00 -> 360     09:30 -> 930 (M_OPEN)     16:00 -> 1320 (M_CLOSE)     16:14 -> 1334

Le holdout (>= HOLDOUT_START) n'est JAMAIS chargé sauf `unlock_holdout=True`, réservé au test final unique
(docs/nas100/VALIDATION.md). Toute fonction de recherche passe par `load_bars` / `day_matrix`.

Le drapeau ne suffit pas : `unlock_holdout=True` est refusé tant que le témoin d'ouverture
reports/nas100/holdout_ouverture.json n'existe pas. Ce témoin n'est écrit que par tools/nas100/holdout.py, après ses
contrôles (pré-enregistrement publié, empreintes des données). Tous les outils qui lisent les données par ce module
(wf.py, tick_replay.py, compare_emu.py, reselect.py) héritent donc du même verrou.
"""
import os
import numpy as np
import pandas as pd

HOLDOUT_START = pd.Timestamp("2025-07-01")     # premier jour de bourse du holdout (jamais vu pendant la recherche)
EXPLO_END = pd.Timestamp("2019-01-01")         # fin de la période d'exploration (structure des stratégies)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data", "nas100")
MARK = os.path.join(ROOT, "reports", "nas100", "holdout_ouverture.json")   # témoin : la réserve a été ouverte par holdout.py


def holdout_opened():
    """Vrai si le test final a déjà eu lieu (le témoin d'ouverture existe)."""
    return os.path.exists(MARK)

N_MIN = 1380
M_OPEN = 930       # 09:30
M_CLOSE = 1320     # 16:00 (la dernière bougie de séance est 15:59 -> indice 1319)


def minute_index(hhmm):
    """'09:30' -> 930 (minutes depuis 18:00 la veille)."""
    h, m = int(hhmm[:2]), int(hhmm[3:5])
    return ((h - 18) % 24) * 60 + m


def load_bars(name="cfd", start=None, end=None, unlock_holdout=False):
    """name: cfd | nq | es | ticks. Renvoie le DataFrame M1 (index = heure NY naïve), holdout exclu par défaut."""
    path = os.path.join(DATA, {"cfd": "cfd_m1.parquet", "nq": "nq_m1.parquet", "es": "es_m1.parquet",
                               "ticks": "ticks_m1.parquet"}[name])
    if unlock_holdout and not holdout_opened():
        raise PermissionError("période de réserve verrouillée : elle ne s'ouvre que par tools/nas100/holdout.py --unlock-holdout "
                              f"(témoin absent : {os.path.relpath(MARK, ROOT)})")
    d = pd.read_parquet(path)
    limit = None if unlock_holdout else HOLDOUT_START - pd.Timedelta(hours=6)    # la séance du 1er juillet ouvre la veille à 18:00
    if end is not None:
        end = pd.Timestamp(end)
        if limit is not None and end > HOLDOUT_START:
            raise PermissionError(f"fin demandée {end} dans le holdout (>= {HOLDOUT_START.date()}) : unlock_holdout=True requis")
        limit = end - pd.Timedelta(hours=6) if limit is None else min(limit, end - pd.Timedelta(hours=6))
    if limit is not None:
        d = d[d.index < limit]
    if start is not None:
        d = d[d.index >= pd.Timestamp(start) - pd.Timedelta(hours=6)]
    return d


# ----------------------------------------------------------------------------------------------- calendrier boursier
def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    return pd.Timestamp(y, (h + el - 7 * m + 114) // 31, ((h + el - 7 * m + 114) % 31) + 1)


def _nth(y, m, dow, n):
    d = pd.Timestamp(y, m, 1)
    return d + pd.Timedelta(days=(dow - d.dayofweek) % 7 + 7 * (n - 1))


def _last(y, m, dow):
    d = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)
    return d - pd.Timedelta(days=(d.dayofweek - dow) % 7)


def _obs(d):
    """Férié tombant un samedi : fermé le vendredi ; un dimanche : fermé le lundi."""
    return d - pd.Timedelta(days=1) if d.dayofweek == 5 else (d + pd.Timedelta(days=1) if d.dayofweek == 6 else d)


def us_holidays(y):
    """Jours de fermeture programmés de la Bourse de New York pour l'année y (règles, connues à l'avance)."""
    H = set()
    ny = pd.Timestamp(y, 1, 1)
    if ny.dayofweek == 6:
        H.add(ny + pd.Timedelta(days=1))
    elif ny.dayofweek != 5:                      # un 1er janvier samedi n'est pas reporté
        H.add(ny)
    H.update([_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - pd.Timedelta(days=2), _last(y, 5, 0), _nth(y, 9, 0, 1),
              _nth(y, 11, 3, 4), _obs(pd.Timestamp(y, 7, 4)), _obs(pd.Timestamp(y, 12, 25))])
    if y >= 2022:
        H.add(_obs(pd.Timestamp(y, 6, 19)))
    return H


def us_early_closes(y):
    """Clôtures anticipées à 13:00 : lendemain de Thanksgiving, 24 décembre et 3 juillet s'ils sont ouvrés."""
    H = us_holidays(y)
    E = {_nth(y, 11, 3, 4) + pd.Timedelta(days=1)}
    for d in (pd.Timestamp(y, 12, 24), pd.Timestamp(y, 7, 3)):
        if d.dayofweek < 5 and d not in H:
            E.add(d)
    return E


def session_kind(dates):
    """0 = séance normale, 1 = fermé (week-end ou férié), 2 = clôture anticipée. Ne dépend que de la date."""
    out = np.zeros(len(dates), dtype=np.int64)
    cache = {}
    for i, d in enumerate(dates):
        if d.year not in cache:
            cache[d.year] = (us_holidays(d.year), us_early_closes(d.year))
        H, E = cache[d.year]
        out[i] = 1 if (d.dayofweek >= 5 or d in H) else (2 if d in E else 0)
    return out


class Days:
    """Matrices [jour, minute] du CFD : o h l c (bid), sp (écart en points), ok (bougie réelle)."""

    def __init__(self, df):
        day = (df.index + pd.Timedelta(hours=6)).normalize()
        dates = pd.DatetimeIndex(sorted(day.unique()))
        di = np.searchsorted(dates.values, day.values)
        mi = (((df.index.hour.values - 18) % 24) * 60 + df.index.minute.values).astype(np.int64)
        keep = mi < N_MIN
        di, mi = di[keep], mi[keep]
        n = len(dates)
        self.dates = dates
        self.ok = np.zeros((n, N_MIN), dtype=np.bool_)
        self.ok[di, mi] = True
        for k, col in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close")):
            a = np.full((n, N_MIN), np.nan)
            a[di, mi] = df[col].values[keep]
            setattr(self, k, a)
        if "spread" in df.columns:
            a = np.full((n, N_MIN), np.nan)
            a[di, mi] = df["spread"].values[keep]
            self.sp = a
        else:
            self.sp = np.zeros((n, N_MIN))
        if "volume" in df.columns:
            a = np.zeros((n, N_MIN))
            a[di, mi] = df["volume"].values[keep]
            self.v = a
        self._fill()
        rth = self.ok[:, M_OPEN:M_CLOSE].sum(axis=1)
        aft = self.ok[:, minute_index("13:20"):M_CLOSE].sum(axis=1)
        self.rth_bars = rth
        self.full = rth >= 380                               # séance complète
        self.early = (~self.full) & (rth >= 200) & (aft < 60)  # clôture anticipée (13:00)
        self.dow = dates.dayofweek.values
        self.year = dates.year.values
        self.kind = session_kind(dates)                      # calendrier : 0 normale, 1 fermé, 2 clôture anticipée

    def _fill(self):
        """Minutes sans cotation : prix figés au dernier cours connu (o=h=l=c), écart reporté ; ok reste False."""
        c = self.c
        n = c.shape[0]
        last = np.nan
        for i in range(n):
            row_ok = self.ok[i]
            if not row_ok.all():
                idx = np.where(row_ok, np.arange(N_MIN), -1)
                np.maximum.accumulate(idx, out=idx)
                first_valid = idx >= 0
                cc = np.where(first_valid, c[i][np.maximum(idx, 0)], last)
                miss = ~row_ok
                for a in (self.o, self.h, self.l, self.c):
                    a[i][miss] = cc[miss]
                sp = self.sp[i]
                sidx = np.maximum(idx, 0)
                spf = np.where(first_valid, sp[sidx], np.nan)
                sp[miss] = spf[miss]
            last = self.c[i][-1]
        # écart manquant en tout début d'historique : médiane de la minute
        if np.isnan(self.sp).any():
            med = np.nanmedian(self.sp, axis=0)
            w = np.where(np.isnan(self.sp))
            self.sp[w] = med[w[1]]

    def select(self, mask):
        """Sous-ensemble de jours (vue copiée)."""
        d = Days.__new__(Days)
        for k, v in self.__dict__.items():
            setattr(d, k, v[mask] if isinstance(v, (np.ndarray, pd.DatetimeIndex)) and len(v) == len(self.dates) else v)
        return d


def load_days(name="cfd", start=None, end=None, unlock_holdout=False):
    return Days(load_bars(name, start, end, unlock_holdout))


if __name__ == "__main__":
    D = load_days("cfd")
    print("jours", len(D.dates), D.dates[0].date(), "->", D.dates[-1].date(), "| complets", int(D.full.sum()),
          "| clôtures anticipées", int(D.early.sum()))
    try:
        load_bars("cfd", end="2026-01-01")
    except PermissionError as e:
        print("verrou holdout OK :", e)
