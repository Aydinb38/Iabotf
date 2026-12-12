#!/usr/bin/env python3
"""hf_get.py - telechargement poli de fichiers publics Hugging Face (datasets).

Respecte les limites de debit : intervalle minimal entre requetes, et en cas de 429 attente
de la duree indiquee par le serveur (Retry-After / retryAfter) avant de reessayer.
Aucun contournement : pas d'en-tete trompeur, pas de parallelisme.

Usage :
  python3 hf_get.py DEST_DIR dataset:path [dataset:path ...]
  python3 hf_get.py DEST_DIR --list fichier.txt        (une entree dataset:path par ligne)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

MIN_INTERVAL = 1.5   # secondes entre deux requetes
_last = [0.0]


def _wait_slot():
    dt = time.time() - _last[0]
    if dt < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - dt)
    _last[0] = time.time()


def fetch(url, dest, tries=10):
    for k in range(tries):
        _wait_slot()
        req = urllib.request.Request(url, headers={"User-Agent": "IABot-Scalper-research/1.0 (python-urllib)"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            tmp = dest + ".part"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, dest)
            return len(data)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 30.0
                ra = e.headers.get("Retry-After")
                try:
                    if ra:
                        wait = float(ra)
                    else:
                        body = json.loads(e.read().decode("utf-8", "replace"))
                        wait = float(body.get("retryAfter", wait))
                except Exception:
                    pass
                wait = min(max(wait, 5.0), 900.0) + 2.0
                print(f"  429 -> attente {wait:.0f} s ({url.split('/resolve/')[-1]})", flush=True)
                time.sleep(wait)
                continue
            if e.code in (404, 410):
                print(f"  {e.code} absent : {url}", flush=True)
                return -1
            print(f"  HTTP {e.code} essai {k + 1} : {url}", flush=True)
            time.sleep(10 * (k + 1))
        except Exception as e:  # reseau
            print(f"  erreur {type(e).__name__} essai {k + 1} : {e}", flush=True)
            time.sleep(10 * (k + 1))
    return -2


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    dest_dir = sys.argv[1]
    items = sys.argv[2:]
    if items[0] == "--list":
        with open(items[1]) as f:
            items = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    ok = miss = fail = 0
    for i, it in enumerate(items):
        ds, path = it.split(":", 1)
        out = os.path.join(dest_dir, ds.replace("/", "__"), path)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out) and os.path.getsize(out) > 0:
            ok += 1
            continue
        url = f"https://huggingface.co/datasets/{ds}/resolve/main/{path}"
        n = fetch(url, out)
        if n >= 0:
            ok += 1
        elif n == -1:
            miss += 1
        else:
            fail += 1
        if (i + 1) % 25 == 0:
            print(f"[{i + 1}/{len(items)}] ok={ok} absents={miss} echecs={fail}", flush=True)
    print(f"TERMINE ok={ok} absents={miss} echecs={fail}", flush=True)


if __name__ == "__main__":
    main()
