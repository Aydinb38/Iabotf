#!/usr/bin/env python3
"""Lot 2 : FX/metaux/US30/UK100 FundedNext (1m, 36 mois) + historique long OANDA 1m (or, Nasdaq 100)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import hf_get
ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "hf")
items = []
for s in "XAGUSD XPTUSD US30 UK100 EURUSD GBPUSD USDJPY AUDUSD USDCAD USDCHF NZDUSD EURGBP EURJPY GBPJPY EURCHF AUDJPY".split():
    ds = f"bnq-ii/MT5_FundedNext-Server-3_{s}"
    out = os.path.join(ROOT, ds.replace("/", "__"), "manifest.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out):
        hf_get.fetch(f"https://huggingface.co/datasets/{ds}/resolve/main/manifest.json", out)
    try:
        m = json.load(open(out))
    except Exception as e:
        print("manifest illisible", ds, e, flush=True); continue
    months = sorted(m.get("1m", {}).keys())
    print(f"{ds}: 1m {months[0] if months else '-'} -> {months[-1] if months else '-'} ({len(months)} mois)", flush=True)
    items += [f"{ds}:{m['1m'][mo]['file']}" for mo in months]
for name in ("XAUUSD_Gold", "NAS100USD_US-Nas-100"):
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
lst = os.path.join(ROOT, "more_list.txt")
open(lst, "w").write("\n".join(items))
print(len(items), "fichiers a telecharger", flush=True)
sys.argv = ["hf_get.py", ROOT, "--list", lst]
hf_get.main()
