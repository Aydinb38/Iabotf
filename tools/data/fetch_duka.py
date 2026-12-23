#!/usr/bin/env python3
"""Downloads M1 BID and ASK candles of Dukascopy index CFDs (public chart API, 2012 -> today).

One gzip CSV per symbol / side / year in <out_dir>/<SYMBOL>/<side>_<year>.csv.gz with columns
  ts (UTC, milliseconds, start of the minute), open, high, low, close, volume
Finished years are skipped on a second run; the current year is always refreshed.

usage: fetch_duka.py <out_dir> [SYMBOL ...]        (default: every index below)
"""
import datetime as dt
import gzip
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

INSTRUMENTS = {
    "US100": "USATECH.IDX/USD",   # Nasdaq 100
    "US500": "USA500.IDX/USD",    # S&P 500
    "US30": "USA30.IDX/USD",      # Dow Jones 30
    "US2000": "USSC2000.IDX/USD", # Russell 2000 (history starts in 2018)
    "GER40": "DEU.IDX/EUR",       # DAX 40
    "FRA40": "FRA.IDX/EUR",       # CAC 40
    "UK100": "GBR.IDX/GBP",       # FTSE 100
    "JP225": "JPN.IDX/JPY",       # Nikkei 225
    "EU50": "EUS.IDX/EUR",        # Euro Stoxx 50
}
URL = "https://freeserv.dukascopy.com/2.0/index.php"
HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://freeserv.dukascopy.com/2.0/?path=chart/index"}
LIMIT = 30000          # server-side maximum per request
FIRST_YEAR = 2012
UTC = dt.timezone.utc


def ms(d):
    return int(d.timestamp() * 1000)


def fetch_chunk(session, instrument, side, cursor_ms):
    """Up to LIMIT one-minute candles starting at cursor_ms (ascending). Retries on transport or format errors."""
    params = {"path": "chart/json3", "instrument": instrument, "offer_side": side, "interval": "1MIN",
              "splits": "true", "stocks": "true", "limit": str(LIMIT), "time_direction": "N",
              "timestamp": str(cursor_ms), "jsonp": "cb"}
    last = None
    for attempt in range(8):
        try:
            r = session.get(URL, params=params, timeout=120)
            txt = r.text.strip().rstrip(";")      # JSONP: cb([...]);
            if r.status_code == 200 and txt.startswith("cb(") and txt.endswith(")"):
                rows = json.loads(txt[3:-1])
                return sorted(rows, key=lambda x: x[0])
            last = f"HTTP {r.status_code}: {txt[:80]!r}"
        except (requests.RequestException, ValueError) as e:
            last = repr(e)
        time.sleep(min(60, 2 ** attempt))
    raise RuntimeError(f"{instrument} {side} @{cursor_ms}: {last}")


def fetch_year(symbol, side, year, out_dir):
    path = os.path.join(out_dir, symbol, f"{side}_{year}.csv.gz")
    now = dt.datetime.now(UTC)
    if os.path.exists(path) and year < now.year:
        return symbol, side, year, -1
    start, end = ms(dt.datetime(year, 1, 1, tzinfo=UTC)), ms(dt.datetime(year + 1, 1, 1, tzinfo=UTC))
    session = requests.Session()
    session.headers.update(HEADERS)
    rows, cursor = {}, start
    while cursor < end and cursor < ms(now):
        chunk = fetch_chunk(session, INSTRUMENTS[symbol], side, cursor)
        fresh = [x for x in chunk if x[0] >= cursor]
        if not fresh:
            break
        for x in fresh:
            if start <= x[0] < end:
                rows[x[0]] = x
        nxt = fresh[-1][0] + 60000
        if nxt <= cursor:
            break
        cursor = nxt
        if len(chunk) < LIMIT:      # the server had nothing more to send
            break
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt") as f:
        f.write("ts,open,high,low,close,volume\n")
        for t in sorted(rows):
            x = rows[t]
            f.write(f"{x[0]},{x[1]:.3f},{x[2]:.3f},{x[3]:.3f},{x[4]:.3f},{x[5]:.6f}\n")
    os.replace(tmp, path)
    return symbol, side, year, len(rows)


if __name__ == "__main__":
    out_dir = sys.argv[1]
    symbols = sys.argv[2:] or list(INSTRUMENTS)
    this_year = dt.datetime.now(UTC).year
    jobs = [(s, side, y) for s in symbols for side in ("B", "A") for y in range(FIRST_YEAR, this_year + 1)]
    failed = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch_year, s, side, y, out_dir): (s, side, y) for s, side, y in jobs}
        for fut in as_completed(futures):
            try:
                s, side, y, n = fut.result()
                if n >= 0:
                    print(f"{s} {side} {y}: {n} candles", flush=True)
            except Exception as e:  # keep going: a second run resumes the missing years
                failed += 1
                print(f"FAILED {futures[fut]}: {e}", flush=True)
    sys.exit(1 if failed else 0)
