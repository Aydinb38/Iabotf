"""Répétition à blanc, SANS ouvrir la réserve, du contrôle holdout.check_past sur les 25 fenêtres publiées :
la marche avant recalculée aujourd'hui (données verrouillées) reproduit-elle reports/nas100/wf_hist.json avec les tolérances du script ?
Aucun fichier n'est écrit dans le dépôt ; main() de holdout.py n'est pas appelé."""
from common import *
import json, hashlib, inspect
import nasdata, engine, wf
import holdout                               # import seul : définitions, pas d'exécution (garde __main__)
src = inspect.getsource(holdout.check_past)
combos, res, dates = wf.simulate_all("hist", "2025-07-01", journal=False)       # unlock=False par défaut
assert dates.max() < pd.Timestamp("2025-07-01")
tab, oos = wf.walk(combos, res, dates, last="2025-07-01")
ok, msg = holdout.check_past(tab, pd.Timestamp("2025-07-01"))
print("check_past (25 fenêtres, données verrouillées) :", ok, "|", msg)
ref = json.load(open(os.path.join(REPO, "reports", "nas100", "wf_hist.json")))
print("fenêtres publiées :", len(ref["windows"]), "| première", ref["windows"][0]["oos"], "| dernière", ref["windows"][-1]["oos"], "| essais notés dans le rapport :", ref.get("essais"))
d = max(abs(a["sumR"] - b["sumR"]) for a, b in zip(ref["windows"], tab.to_dict(orient="records")))
print("écart max de sumR entre rapport publié et recalcul :", d)
g = oos[oos.date >= "2019-01-01"]
print("période de décision recalculée : n =", len(g), "| publié gate.n =", ref["gate"]["n"], "| FP recalculé %.4f | publié %.4f" % (g.ret[g.ret > 0].sum() / -g.ret[g.ret < 0].sum(), ref["gate"]["pf"]))
print("md5 essais.csv :", hashlib.md5(open(os.path.join(REPO, "research", "nas100", "essais.csv"), "rb").read()).hexdigest())
print("témoin d'ouverture présent :", os.path.exists(holdout.MARK))
