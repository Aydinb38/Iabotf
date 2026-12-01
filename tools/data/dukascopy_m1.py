#!/usr/bin/env python3
"""Telecharge les bougies M1 BID et ASK de Dukascopy (flux ECN, horodatage UTC) jour par jour et ecrit un CSV
au format de l'emulateur : time (heure serveur GMT+2/+3 en secondes Unix), open, high, low, close (BID), spread (points).
usage : dukascopy_m1.py SYMBOLE AAAA-MM-JJ AAAA-MM-JJ sortie.csv [--cache dossier] [--point 1e-5]
Les fichiers bruts .bi5 sont mis en cache ; reprise automatique ; attente progressive sur 429/503."""
import argparse, lzma, os, struct, sys, time, urllib.request, urllib.error
from datetime import date, datetime, timedelta, timezone

URL = "https://datafeed.dukascopy.com/datafeed/{s}/{y:04d}/{m:02d}/{d:02d}/{side}_candles_min_1.bi5"


def fetch(url, path, tries=12):
    if os.path.exists(path):
        return open(path, "rb").read()
    wait = 2.0
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read()
            with open(path + ".tmp", "wb") as f:
                f.write(data)
            os.replace(path + ".tmp", path)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 404:
                open(path, "wb").close()
                return b""
            time.sleep(wait)
            wait = min(wait * 1.7, 60)
        except Exception:
            time.sleep(wait)
            wait = min(wait * 1.7, 60)
    raise RuntimeError("echec " + url)


def decode(raw, day0, point):
    if not raw:
        return {}
    buf = lzma.decompress(raw)
    out = {}
    for i in range(0, len(buf) - 23, 24):
        t, o, c, lo, hi, v = struct.unpack(">iiiiif", buf[i:i + 24])
        out[day0 + t] = (o * point, hi * point, lo * point, c * point, v)
    return out


def us_dst(ts):
    d = datetime.fromtimestamp(ts, timezone.utc)
    y = d.year
    m1 = date(y, 3, 1); s1 = m1 + timedelta(days=(6 - m1.weekday()) % 7 + 7)
    n1 = date(y, 11, 1); s2 = n1 + timedelta(days=(6 - n1.weekday()) % 7)
    start = datetime(s1.year, s1.month, s1.day, 7, tzinfo=timezone.utc).timestamp()
    end = datetime(s2.year, s2.month, s2.day, 6, tzinfo=timezone.utc).timestamp()
    return start <= ts < end


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sym"); ap.add_argument("start"); ap.add_argument("end"); ap.add_argument("out")
    ap.add_argument("--cache", default="data/raw/dukascopy"); ap.add_argument("--point", type=float, default=1e-5)
    ap.add_argument("--digits", type=int, default=5); ap.add_argument("--pause", type=float, default=0.3)
    a = ap.parse_args()
    cache = os.path.join(a.cache, a.sym); os.makedirs(cache, exist_ok=True)
    d = date.fromisoformat(a.start); end = date.fromisoformat(a.end)
    rows = 0
    with open(a.out + ".part", "w") as f:
        f.write("time,open,high,low,close,spread\n")
        while d <= end:
            if d.weekday() != 5:   # samedi : marche ferme
                day0 = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())
                sides = {}
                for side in ("BID", "ASK"):
                    url = URL.format(s=a.sym, y=d.year, m=d.month - 1, d=d.day, side=side)
                    p = os.path.join(cache, f"{d.isoformat()}_{side}.bi5")
                    sides[side] = decode(fetch(url, p), day0, a.point)
                    time.sleep(a.pause)
                bid, ask = sides["BID"], sides["ASK"]
                for t in sorted(bid):
                    o, h, l, c, v = bid[t]
                    if v <= 0 and t in ask and ask[t][4] <= 0:
                        continue   # minute sans cotation (flat)
                    sp = round((ask[t][3] - c) / (10 ** -a.digits)) if t in ask else 0
                    srv = t + (3 if us_dst(t) else 2) * 3600
                    f.write(f"{srv},{o:.{a.digits}f},{h:.{a.digits}f},{l:.{a.digits}f},{c:.{a.digits}f},{max(sp, 0)}\n")
                    rows += 1
            d += timedelta(days=1)
            if d.day == 1:
                print(d, rows, flush=True)
    os.replace(a.out + ".part", a.out)
    print("ecrit", a.out, rows, "lignes")


if __name__ == "__main__":
    main()
