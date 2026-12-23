"""Shared helpers of the DATA audit (file prefix data_).  Nothing here imports oprlib: the time conversion and the
exchange calendars are re-derived from the legal rules so that they can be compared with the pipeline.

Run every script with  python3 -I tools/research/audit/data_XX.py  (isolated mode: the HistData archives are third-party
files, they are only read in memory, never extracted).
"""
import io
import glob
import os
import zipfile

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
IDX_DIR = os.path.join(ROOT, "data", "idx")
M1_DIR = os.path.join(ROOT, "data", "m1")
RAW_DUKA = os.path.join(ROOT, "data", "raw", "duka")
FXM1 = os.path.join(ROOT, "data", "raw", "fxm1")
OUT_DIR = os.environ.get("DATA_AUDIT_OUT")      # optional: directory that receives the detailed tables (CSV / text)

SYMBOLS = ["US100", "US500", "US30", "US2000", "GER40", "FRA40", "EU50", "UK100", "JP225"]

# cash session of the underlying index (exchange time zone, open minute, close minute of the continuous session)
CASH = {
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
HISTDATA = {"US100": "nsxusd", "US500": "spxusd", "GER40": "grxeur", "FRA40": "frxeur", "EU50": "etxeur", "UK100": "ukxgbp",
            "JP225": "jpxjpy"}

DAY = 86400


def hhmm(m):
    m = int(m)
    return f"{m // 60:02d}:{m % 60:02d}"


# ---------------------------------------------------------------------------------------------------------------------
# daylight saving time from the legal rules (independent of the tz database used by pandas / oprlib)
# ---------------------------------------------------------------------------------------------------------------------
def _dow(days):
    """Day of week of a day number since 1970-01-01 (Monday = 0). 1970-01-01 was a Thursday."""
    return (days + 3) % 7


def _day(y, m, d):
    return int((np.datetime64(f"{y:04d}-{m:02d}-{d:02d}", "D") - np.datetime64("1970-01-01", "D")).astype(int))


def _nth_sunday(y, m, n):
    first = _day(y, m, 1)
    return first + (6 - _dow(first)) % 7 + 7 * (n - 1)


def _last_sunday(y, m):
    nxt = _day(y + (m == 12), m % 12 + 1, 1)
    last = nxt - 1
    return last - (_dow(last) - 6) % 7


def us_dst_bounds(y):
    """US rule since 2007: second Sunday of March 02:00 EST (07:00 UTC) -> first Sunday of November 02:00 EDT (06:00 UTC)."""
    return _nth_sunday(y, 3, 2) * DAY + 7 * 3600, _nth_sunday(y, 11, 1) * DAY + 6 * 3600


def eu_dst_bounds(y):
    """EU / UK rule: last Sunday of March 01:00 UTC -> last Sunday of October 01:00 UTC."""
    return _last_sunday(y, 3) * DAY + 3600, _last_sunday(y, 10) * DAY + 3600


def _years(ts):
    return ts.astype("datetime64[s]").astype("datetime64[Y]").astype(np.int64) + 1970


def dst_flag(ts, rule):
    ts = np.asarray(ts, np.int64)
    yrs = _years(ts)
    out = np.zeros(len(ts), bool)
    for y in np.unique(yrs):
        a, b = us_dst_bounds(int(y)) if rule == "US" else eu_dst_bounds(int(y))
        m = yrs == y
        out[m] = (ts[m] >= a) & (ts[m] < b)
    return out


def utc_offset(ts, tz):
    """UTC offset in seconds of each UTC timestamp for the exchange time zone."""
    ts = np.asarray(ts, np.int64)
    if tz == "Asia/Tokyo":
        return np.full(len(ts), 9 * 3600, np.int64)
    if tz == "America/New_York":
        return -5 * 3600 + 3600 * dst_flag(ts, "US").astype(np.int64)
    if tz in ("Europe/Berlin", "Europe/Paris"):
        return 3600 + 3600 * dst_flag(ts, "EU").astype(np.int64)
    if tz == "Europe/London":
        return 3600 * dst_flag(ts, "EU").astype(np.int64)
    raise KeyError(tz)


def regime(ts):
    """winter (US and EU on standard time), summer (both on DST), gap_mar / gap_oct (US on DST, Europe not)."""
    us, eu = dst_flag(ts, "US"), dst_flag(ts, "EU")
    month = (np.asarray(ts, np.int64).astype("datetime64[s]").astype("datetime64[M]").astype(np.int64) % 12) + 1
    out = np.where(us & eu, "summer", np.where(~us & ~eu, "winter", np.where(month <= 6, "gap_mar", "gap_oct")))
    return out


def add_local(df, tz):
    """Adds mod (minute of the local day), dnum / day (local date), wd (Monday = 0) and year."""
    ts = df["ts"].values.astype(np.int64)
    loc = ts + utc_offset(ts, tz)
    df["mod"] = ((loc % DAY) // 60).astype(np.int32)
    dn = loc // DAY
    df["dnum"] = dn.astype(np.int32)                 # local day number since 1970-01-01
    df["day"] = dn.astype("datetime64[D]")           # (pandas stores it as datetime64[s])
    df["wd"] = _dow(dn).astype(np.int8)
    df["year"] = (df["day"].values.astype("datetime64[Y]").astype(np.int64) + 1970).astype(np.int32)
    return df


def load_idx(symbol, local=True):
    df = pd.read_parquet(os.path.join(IDX_DIR, f"{symbol}.parquet"))
    if local:
        add_local(df, CASH[symbol][0])
    return df


# ---------------------------------------------------------------------------------------------------------------------
# HistData (second source).  Returned time: wall-clock seconds exactly as written in the file ("clock"), no zone applied.
# ---------------------------------------------------------------------------------------------------------------------
def load_histdata(pair, years=None):
    files = sorted(glob.glob(os.path.join(FXM1, pair, f"DAT_ASCII_{pair.upper()}_M1_*.zip")))
    frames = []
    for zp in files:
        tag = os.path.basename(zp).split("_M1_")[1][:4]
        if years is not None and int(tag) not in years:
            continue
        with zipfile.ZipFile(zp) as z:
            name = [n for n in z.namelist() if n.endswith(".csv")][0]
            df = pd.read_csv(io.BytesIO(z.read(name)), sep=";", header=None, names=["dt", "o", "h", "l", "c", "v"])
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    t = pd.to_datetime(df["dt"], format="%Y%m%d %H%M%S")
    df["clock"] = ((t - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)).astype("int64")
    df = df.drop(columns=["dt", "v"]).drop_duplicates("clock").sort_values("clock").reset_index(drop=True)
    return df


def hist_to_utc(clock, hypothesis):
    """UTC seconds of a HistData wall clock under 'EST' (fixed UTC-5, what HistData documents for forex) or
    'NY' (New York local time with daylight saving)."""
    clock = np.asarray(clock, np.int64)
    if hypothesis == "EST":
        return clock + 5 * 3600
    # New York local -> UTC: the offset depends on the UTC instant; resolve with two passes
    utc = clock + 5 * 3600
    utc = clock - utc_offset(utc, "America/New_York")
    utc = clock - utc_offset(utc, "America/New_York")
    return utc


# ---------------------------------------------------------------------------------------------------------------------
# exchange calendars (full-day closures of the cash market), written from the exchanges' rules
# ---------------------------------------------------------------------------------------------------------------------
def easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; i = c // 4; k = c % 4; l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    return pd.Timestamp(y, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def _nth_wd(y, m, wd, n):
    first = pd.Timestamp(y, m, 1)
    return first + pd.Timedelta(days=(wd - first.dayofweek) % 7 + 7 * (n - 1))


def _last_wd(y, m, wd):
    last = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)
    return last - pd.Timedelta(days=(last.dayofweek - wd) % 7)


def _obs_us(d):
    return d - pd.Timedelta(days=1) if d.dayofweek == 5 else d + pd.Timedelta(days=1) if d.dayofweek == 6 else d


def holidays_us(y):
    out = []
    ny = pd.Timestamp(y, 1, 1)
    if ny.dayofweek != 5:
        out.append(_obs_us(ny))
    out += [_nth_wd(y, 1, 0, 3), _nth_wd(y, 2, 0, 3), easter(y) - pd.Timedelta(days=2), _last_wd(y, 5, 0)]
    if y >= 2022:
        out.append(_obs_us(pd.Timestamp(y, 6, 19)))
    out += [_obs_us(pd.Timestamp(y, 7, 4)), _nth_wd(y, 9, 0, 1), _nth_wd(y, 11, 3, 4), _obs_us(pd.Timestamp(y, 12, 25))]
    out += [pd.Timestamp(x) for x in ("2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09") if x.startswith(str(y))]
    return out


def holidays_xetra(y):
    """Frankfurt (Xetra) full closures.  Whit Monday was a holiday until 2021 (a trading day since 2022), 3 October
    until 2013 and again in... (not afterwards), 31 October 2017 (Reformation Day) one-off."""
    e = easter(y)
    out = [pd.Timestamp(y, 1, 1), e - pd.Timedelta(days=2), e + pd.Timedelta(days=1), pd.Timestamp(y, 5, 1),
           pd.Timestamp(y, 12, 24), pd.Timestamp(y, 12, 25), pd.Timestamp(y, 12, 26), pd.Timestamp(y, 12, 31)]
    if y <= 2021:
        out.append(e + pd.Timedelta(days=50))          # Whit Monday
    if y <= 2013:
        out.append(pd.Timestamp(y, 10, 3))
    if y == 2017:
        out.append(pd.Timestamp(2017, 10, 31))
    return out


def holidays_paris(y):
    e = easter(y)
    return [pd.Timestamp(y, 1, 1), e - pd.Timedelta(days=2), e + pd.Timedelta(days=1), pd.Timestamp(y, 5, 1),
            pd.Timestamp(y, 12, 25), pd.Timestamp(y, 12, 26)]


def holidays_london(y):
    e = easter(y)
    out = [e - pd.Timedelta(days=2), e + pd.Timedelta(days=1)]
    ny = pd.Timestamp(y, 1, 1)
    out.append(ny + pd.Timedelta(days={5: 2, 6: 1}.get(ny.dayofweek, 0)))
    # early May bank holiday (moved to 8 May in 2020 for VE day), spring bank holiday (moved in 2012 and 2022), summer
    out.append(pd.Timestamp(2020, 5, 8) if y == 2020 else _nth_wd(y, 5, 0, 1))
    if y == 2012:
        out += [pd.Timestamp(2012, 6, 4), pd.Timestamp(2012, 6, 5)]
    elif y == 2022:
        out += [pd.Timestamp(2022, 6, 2), pd.Timestamp(2022, 6, 3), pd.Timestamp(2022, 9, 19)]
    else:
        out.append(_last_wd(y, 5, 0))
    if y == 2023:
        out.append(pd.Timestamp(2023, 5, 8))               # coronation
    out.append(_last_wd(y, 8, 0))
    x = pd.Timestamp(y, 12, 25)
    if x.dayofweek == 5:
        out += [pd.Timestamp(y, 12, 27), pd.Timestamp(y, 12, 28)]
    elif x.dayofweek == 6:
        out += [pd.Timestamp(y, 12, 26), pd.Timestamp(y, 12, 27)]
    elif x.dayofweek == 4:
        out += [x, pd.Timestamp(y, 12, 28)]
    else:
        out += [x, pd.Timestamp(y, 12, 26)]
    return out


def holidays(symbol, y):
    tz = CASH[symbol][0]
    if symbol == "EU50":
        return holidays_paris(y)     # STOXX calendar: 1 January, Good Friday, Easter Monday, 1 May, 25 and 26 December
    if tz == "America/New_York":
        return holidays_us(y)
    if tz == "Europe/Berlin":
        return holidays_xetra(y)
    if tz == "Europe/Paris":
        return holidays_paris(y)
    if tz == "Europe/London":
        return holidays_london(y)
    return []        # Tokyo: no rule-based calendar here (the audit lists the weekdays without a session instead)


def write(name, text):
    """Saves a detailed table when DATA_AUDIT_OUT is set (nothing is written inside the repository by default)."""
    if not OUT_DIR:
        return None
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    with open(path, "w") as f:
        f.write(text)
    return path
