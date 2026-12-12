#!/usr/bin/env python3
"""Telecharge (poliment) les manifestes puis les fichiers 1m des datasets MT5 bnq-ii de l'univers du scan."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import hf_get

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "hf")
UNIV = {
    "FivePercentOnline-Real": "XAUUSD XAGUSD XPTUSD NAS100 SP500 US30 UK100 BTCUSD ETHUSD SOLUSD XRPUSD EURUSD GBPUSD USDJPY AUDUSD USDCAD USDCHF NZDUSD EURGBP EURJPY GBPJPY EURCHF AUDJPY EURAUD GBPAUD".split(),
    "FundedNext-Server-3": "GER30 JP225 FRA40 EUSTX50 AUS200 HK50 US2000 NDX100 SPX500 XAUUSD".split(),
    "MetaQuotes-Demo": "WTI".split(),
}
items = []
for srv, syms in UNIV.items():
    for s in syms:
        ds = f"bnq-ii/MT5_{srv}_{s}"
        out = os.path.join(ROOT, ds.replace("/", "__"), "manifest.json")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if not os.path.exists(out):
            hf_get.fetch(f"https://huggingface.co/datasets/{ds}/resolve/main/manifest.json", out)
        try:
            m = json.load(open(out))
        except Exception as e:
            print("manifest illisible", ds, e, flush=True)
            continue
        months = sorted(m.get("1m", {}).keys())
        print(f"{ds}: 1m {months[0] if months else '-'} -> {months[-1] if months else '-'} ({len(months)} mois)", flush=True)
        for mo in months:
            items.append(f"{ds}:{m['1m'][mo]['file']}")
lst = os.path.join(ROOT, "scan_1m_list.txt")
with open(lst, "w") as f:
    f.write("\n".join(items))
print(len(items), "fichiers 1m a telecharger", flush=True)
sys.argv = ["hf_get.py", ROOT, "--list", lst]
hf_get.main()
