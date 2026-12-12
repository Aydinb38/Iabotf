"""calendrier.py - jours exclus du trading au cycle 2 (docs/PREREG.md, addendum 2, point 5.3).

- Decisions de politique monetaire de la BCE : liste officielle telechargee (outils/donnees/bce_decisions.csv).
- Fermetures TARGET hors fin d'annee : Vendredi saint, lundi de Paques, 1er mai (Paques calculee).
Les jours sont rendus en numeros de jour depuis 1970-01-01 (jour calendaire local), comme strat_window.
"""
import datetime as dt
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BCE_CSV = os.path.join(HERE, "donnees", "bce_decisions.csv")
EPOCH = dt.date(1970, 1, 1)


def easter(year):
    """Dimanche de Paques du calendrier gregorien (algorithme anonyme, dit de Meeus/Jones/Butcher)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ll = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ll) // 451
    month, day = divmod(h + ll - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


def day_number(date):
    if isinstance(date, str):
        date = dt.date.fromisoformat(date)
    return (date - EPOCH).days


def target_days(year0, year1):
    """Vendredi saint, lundi de Paques et 1er mai de year0 a year1 inclus."""
    out = []
    for y in range(year0, year1 + 1):
        e = easter(y)
        out += [e - dt.timedelta(days=2), e + dt.timedelta(days=1), dt.date(y, 5, 1)]
    return np.array(sorted(day_number(x) for x in out), np.int64)


def bce_days(path=BCE_CSV):
    days = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#") or s == "date":
                continue
            days.append(day_number(s))
    return np.array(sorted(days), np.int64)


def excluded_days(year0=2000, year1=2027, path=BCE_CSV):
    return np.union1d(bce_days(path), target_days(year0, year1))
