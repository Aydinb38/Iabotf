"""data.py - chargeurs de donnees du projet IABot_Scalper.

Tous les chargeurs rendent un dict numpy : t (epoch UTC, ouverture de la barre M1), o, h, l, c (BID), sp (spread
en prix, NaN si inconnu), v (volume de ticks).  Les heures serveur MT5 (UTC+2 hiver / UTC+3 ete US) sont
converties en UTC par la regle des serveurs "cloture de New York".
"""
import glob
import io
import os
import re
import zipfile
from datetime import datetime, timezone

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HF = os.path.join(ROOT, "data", "hf")
CACHE = os.path.join(ROOT, "data", "cache")
os.makedirs(CACHE, exist_ok=True)
HOLDOUT_START = "2025-12-01"   # holdout : jamais lu sans allow_holdout=True (docs/PREREG.md)
_PERIODE = re.compile(r"_(\d{4}-\d{2}-\d{2})_to_\d{4}-\d{2}-\d{2}\.parquet$")


# ----------------------------------------------------------------------------------------------
# heure : regles des serveurs MT5 "cloture New York" et heure de New York / Londres
# ----------------------------------------------------------------------------------------------

def epoch_s(x):
    """Horodatages -> secondes epoch UTC (int64), quelle que soit l'unite interne de pandas (ns, us, ms, s)."""
    ts = pd.to_datetime(x, utc=True)
    return ((ts - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy(np.int64)

def _nth_sunday(year, month, n):
    d = datetime(year, month, 1)
    first = 1 + (6 - d.weekday()) % 7          # weekday(): lundi=0 ... dimanche=6
    return first + 7 * (n - 1)


def _last_sunday(year, month):
    if month == 12:
        nxt = datetime(year + 1, 1, 1)
    else:
        nxt = datetime(year, month + 1, 1)
    last = nxt.toordinal() - 1
    dd = datetime.fromordinal(last)
    return dd.day - (dd.weekday() + 1) % 7


def us_dst_utc_bounds(year):
    """Debut/fin de l'heure d'ete US en epoch UTC.
    Depuis 2007 : 2e dimanche de mars 2h locale -> 1er dimanche de novembre 2h locale.
    1987-2006   : 1er dimanche d'avril 2h locale -> dernier dimanche d'octobre 2h locale."""
    if year >= 2007:
        s = datetime(year, 3, _nth_sunday(year, 3, 2), 7, 0, tzinfo=timezone.utc).timestamp()   # 2h EST = 7h UTC
        e = datetime(year, 11, _nth_sunday(year, 11, 1), 6, 0, tzinfo=timezone.utc).timestamp()  # 2h EDT = 6h UTC
    else:
        s = datetime(year, 4, _nth_sunday(year, 4, 1), 7, 0, tzinfo=timezone.utc).timestamp()
        e = datetime(year, 10, _last_sunday(year, 10), 6, 0, tzinfo=timezone.utc).timestamp()
    return int(s), int(e)


def uk_dst_utc_bounds(year):
    s = datetime(year, 3, _last_sunday(year, 3), 1, 0, tzinfo=timezone.utc).timestamp()
    e = datetime(year, 10, _last_sunday(year, 10), 1, 0, tzinfo=timezone.utc).timestamp()
    return int(s), int(e)


def _dst_mask(t_utc, bounds_fn):
    t_utc = np.asarray(t_utc, np.int64)
    years = pd.to_datetime(t_utc, unit="s").year.values
    mask = np.zeros(len(t_utc), bool)
    for y in np.unique(years):
        s, e = bounds_fn(int(y))
        sel = years == y
        mask[sel] = (t_utc[sel] >= s) & (t_utc[sel] < e)
    return mask


def ny_offset(t_utc):
    """Decalage (secondes) de l'heure de New York : -5h ou -4h."""
    return np.where(_dst_mask(t_utc, us_dst_utc_bounds), -4 * 3600, -5 * 3600)


def london_offset(t_utc):
    return np.where(_dst_mask(t_utc, uk_dst_utc_bounds), 3600, 0)


def server_to_utc(t_server, winter=2):
    """Serveur 'cloture NY' : UTC+winter hors heure d'ete US, UTC+winter+1 pendant.
    L'heure d'ete est evaluee sur l'heure serveur approchee (erreur possible d'une heure pendant 1 h par an)."""
    t_server = np.asarray(t_server, np.int64)
    approx_utc = t_server - winter * 3600
    dst = _dst_mask(approx_utc, us_dst_utc_bounds)
    return t_server - (winter + dst.astype(np.int64)) * 3600


def london_to_utc(t_server):
    """Serveur a l'heure de Londres (UTC+0 hiver, UTC+1 ete britannique)."""
    t_server = np.asarray(t_server, np.int64)
    dst = _dst_mask(t_server - 3600, uk_dst_utc_bounds)
    return t_server - dst.astype(np.int64) * 3600


# Horloge des serveurs dont on utilise les donnees, verifiee sur la coupure quotidienne (17:00-18:00 New York),
# l'ouverture du cash US (9:30 NY), les annonces de 8:30 NY et l'ouverture de Francfort, y compris pendant les
# semaines ou les heures d'ete US et UK divergent (voir docs/ENVIRONNEMENT.md) :
#   heure serveur = heure de New York + k heures  <=>  decalage UTC "hiver" = k - 5 (+1 pendant l'heure d'ete US).
# Liste de (debut de validite en heure serveur, decalage hiver). FundedNext a avance son horloge d'une heure
# le 2024-07-08 vers 10:37 serveur (trou d'exactement 1 h sur tous les symboles, coupure deplacee de 21:00 a 22:00).
SERVER_CLOCK = {
    "FundedNext-Server-3": [(None, -1), ("2024-07-08 10:37", 0)],
    "FivePercentOnline-Real": [(None, 0)],
}


def tod(t_utc, offset):
    """Secondes depuis minuit dans le fuseau donne (offset en secondes, scalaire ou tableau)."""
    return (np.asarray(t_utc, np.int64) + offset) % 86400


# ----------------------------------------------------------------------------------------------
# chargeurs
# ----------------------------------------------------------------------------------------------
def _pack(df):
    out = {"t": df["t"].values.astype(np.int64)}
    for k in ("o", "h", "l", "c"):
        out[k] = df[k].values.astype(np.float64)
    out["sp"] = df["sp"].values.astype(np.float64) if "sp" in df else np.full(len(df), np.nan)
    out["v"] = df["v"].values.astype(np.float64) if "v" in df else np.zeros(len(df))
    return out


def load_bnq(server, symbol, tf="1m", winter=2, utc=True, tz=None):
    """Barres MT5 publiees par bnq-ii (heure serveur -> UTC selon SERVER_CLOCK ; tz='london'/'utc' pour forcer)."""
    files = sorted(glob.glob(os.path.join(HF, f"bnq-ii__MT5_{server}_{symbol}", tf, "*.parquet")))
    if not files:
        raise FileNotFoundError(f"aucune donnee bnq-ii pour {server} {symbol} {tf}")
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.rename(columns={"time": "t", "open": "o", "high": "h", "low": "l", "close": "c", "volume": "v"})
    df = df.drop_duplicates("t").sort_values("t").reset_index(drop=True)
    if utc:
        ts_server = df["t"].values.astype(np.int64)
        if tz == "london":
            df["t"] = london_to_utc(ts_server)
        elif tz == "utc":
            pass
        else:
            clock = SERVER_CLOCK.get(server, [(None, winter)])
            out = ts_server.copy()
            for k, (start, w) in enumerate(clock):
                lo = -np.inf if start is None else ts(start)
                hi = np.inf if k + 1 == len(clock) else ts(clock[k + 1][0])
                sel = (ts_server >= lo) & (ts_server < hi)
                out[sel] = server_to_utc(ts_server[sel], w)
            df["t"] = out
        df = df.drop_duplicates("t").sort_values("t").reset_index(drop=True)
    return _pack(df)


def load_oanda(name, gran="1", end=HOLDOUT_START, allow_holdout=False):
    """Bougies OANDA publiees par bunqi (UTC). name ex. 'XAUUSD_Gold' ou 'NAS100USD_US-Nas-100'.
    Seuls les fichiers mensuels qui commencent avant 'end' sont lus, et les barres >= end sont ecartees : sans
    allow_holdout=True, 'end' ne peut pas depasser le debut du holdout (le holdout n'est alors jamais lu)."""
    if not allow_holdout and (end is None or ts(end) > ts(HOLDOUT_START)):
        raise SystemExit(f"refus : la periode demandee touche le holdout (>= {HOLDOUT_START})")
    files = sorted(glob.glob(os.path.join(HF, f"bunqi__OANDA_{name}", gran, "*.parquet")))
    if end is not None:
        t_end = ts(end)
        garde = []
        for f in files:
            m = _PERIODE.search(os.path.basename(f))
            if m is None:
                raise SystemExit(f"nom de fichier inattendu (periode illisible) : {f}")
            if ts(m.group(1)) < t_end:
                garde.append(f)
        files = garde
    if not files:
        raise FileNotFoundError(name)
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    cols = {c.lower(): c for c in df.columns}
    tcol = cols.get("time")
    if np.issubdtype(df[tcol].dtype, np.number):
        t = df[tcol].values.astype(np.int64)
    else:
        t = epoch_s(df[tcol])
    out = pd.DataFrame({"t": t, "o": df[cols["open"]], "h": df[cols["high"]], "l": df[cols["low"]],
                        "c": df[cols["close"]], "v": df[cols.get("volume", cols["close"])]})
    out = out.drop_duplicates("t").sort_values("t").reset_index(drop=True)
    if end is not None:
        out = out[out["t"] < ts(end)].reset_index(drop=True)
    return _pack(out)


def ticks_to_m1(df, tcol="timestamp", bid="bid_price", ask="ask_price"):
    """Agrege des ticks bid/ask en barres M1 bid + spread median de la minute."""
    t = epoch_s(df[tcol]) if not np.issubdtype(
        df[tcol].dtype, np.integer) else df[tcol].values // 1000
    m = (t // 60) * 60
    g = pd.DataFrame({"m": m, "b": df[bid].values, "s": df[ask].values - df[bid].values})
    agg = g.groupby("m").agg(o=("b", "first"), h=("b", "max"), l=("b", "min"), c=("b", "last"),
                             sp=("s", "median"), v=("b", "size")).reset_index().rename(columns={"m": "t"})
    return agg


def load_binance(symbol, market="spot"):
    """Klines 1m Binance (zips mensuels deja telecharges dans data/binance/<symbol>/)."""
    files = sorted(glob.glob(os.path.join(ROOT, "data", "binance", market, symbol, "*.zip")))
    parts = []
    for f in files:
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        d = pd.read_csv(io.BytesIO(raw), header=None)
        if not str(d.iloc[0, 0]).isdigit():
            d = d.iloc[1:].astype(float)
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    t = d[0].astype(np.int64).values
    t = np.where(t > 10**14, t // 1000, t) // 1000     # microsecondes (2025+) ou millisecondes
    out = pd.DataFrame({"t": t, "o": d[1].astype(float), "h": d[2].astype(float), "l": d[3].astype(float),
                        "c": d[4].astype(float), "v": d[5].astype(float)})
    out = out.drop_duplicates("t").sort_values("t").reset_index(drop=True)
    return _pack(out)


def save_cache(name, d):
    np.savez_compressed(os.path.join(CACHE, name + ".npz"), **{k: v for k, v in d.items() if v is not None})


def load_cache(name):
    z = np.load(os.path.join(CACHE, name + ".npz"))
    return {k: z[k] for k in z.files}


def slice_time(d, t0=None, t1=None):
    t = d["t"]
    a = 0 if t0 is None else int(np.searchsorted(t, t0))
    b = len(t) if t1 is None else int(np.searchsorted(t, t1))
    return {k: (v[a:b] if isinstance(v, np.ndarray) and len(v) == len(t) else v) for k, v in d.items()}


def ts(s):
    """'2024-01-31' ou '2024-01-31 12:00' -> epoch UTC."""
    return int(pd.Timestamp(s, tz="UTC").timestamp())
