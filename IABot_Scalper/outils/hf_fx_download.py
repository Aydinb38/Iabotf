#!/usr/bin/env python3
"""Lot 3 : historique long OANDA 1m pour les paires contre USD (test des fixings de change) + SPX500.
Telechargement sequentiel et poli (hf_get : 1,5 s entre requetes, respect des 429)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import hf_get
ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "hf")
NAMES = sys.argv[1:] or ["EURUSD_EURUSD", "GBPUSD_GBPUSD", "USDJPY_USDJPY", "AUDUSD_AUDUSD", "USDCAD_USDCAD",
                         "USDCHF_USDCHF", "NZDUSD_NZDUSD", "SPX500USD_US-SPX-500"]
items = []
for name in NAMES:
    ds = f"bunqi/OANDA_{name}"
    out = os.path.join(ROOT, ds.replace("/", "__"), "tree_1.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out):
        hf_get.fetch(f"https://huggingface.co/api/datasets/{ds}/tree/main/1", out)
    try:
        tree = json.load(open(out))
        files = sorted(x["path"] for x in tree if x.get("type") == "file" and x["path"].endswith(".parquet"))
    except Exception as e:
        print("arbre illisible", ds, e, flush=True); files = []
    print(f"{ds}: {len(files)} fichiers 1m ({files[0] if files else '-'} ... {files[-1] if files else '-'})", flush=True)
    items += [f"{ds}:{f}" for f in files]
lst = os.path.join(ROOT, "fx_list.txt")
open(lst, "w").write("\n".join(items))
print(len(items), "fichiers a telecharger", flush=True)
sys.argv = ["hf_get.py", ROOT, "--list", lst]
hf_get.main()
