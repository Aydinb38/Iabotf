"""Nettoyage des pointes (build_data.despike) : il regarde la bougie suivante et une médiane centrée (donc le futur).
Combien de bougies de séance a-t-il modifiées avant 2025-07, et cela change-t-il les résultats ?"""
from common import *
import glob, itertools
import build_data
import nasdata, engine, wf
from nasdata import Days, load_bars
from engine import Prep, run
from wf import GRID, kw_of, walk, daily_R

RAW = os.path.join(REPO, "data", "raw")
parts = []
for y in range(2011, 2016):
    parts.append(build_data.load_histdata_zip(os.path.join(RAW, "fxm1", "nsxusd", f"DAT_ASCII_NSXUSD_M1_{y}.zip")))
files = sorted(glob.glob(os.path.join(RAW, "darthh", "nasdaq100", "nas100-m1", "*", "*.parquet")))
files = [f for f in files if os.path.basename(f)[10:17] <= "2025-06"]            # aucun fichier de la période de réserve n'est ouvert
print("fichiers darthh lus :", len(files), os.path.basename(files[0]), "->", os.path.basename(files[-1]))
for f in files:
    p = pd.read_parquet(f, filters=[("time", "<", LIMIT)])                        # filtre poussé : rien après 2025-06-30 18:00
    p.index.name = "time"
    parts.append(p[["open", "high", "low", "close"]])
raw = build_data.clean_bars(pd.concat(parts))
assert raw.index.max() < LIMIT
cur = load_bars("cfd")[["open", "high", "low", "close", "spread"]]
assert cur.index.max() < LIMIT
print("bougies brutes nettoyées :", len(raw), "| fichier de recherche :", len(cur), "| mêmes horodatages :", raw.index.equals(cur.index))
j = raw.index.intersection(cur.index)
a, b = raw.loc[j], cur.loc[j]
print("ouvertures identiques :", bool((a.open.values == b.open.values).all()), "| clôtures identiques :", bool((a.close.values == b.close.values).all()))
dh = a.high.values - b.high.values; dl = b.low.values - a.low.values
chg = (dh != 0) | (dl != 0)
mod = j.hour * 60 + j.minute
rth = (mod >= 570) & (mod < 960) & (j.dayofweek < 5)
print(f"bougies dont le haut ou le bas a été reconstruit : {int(chg.sum())} (dont en séance 09:30-16:00 : {int((chg & rth).sum())})")
x = pd.DataFrame({"an": j.year[chg], "seance": rth[chg], "coupe_haut_pts": dh[chg], "coupe_bas_pts": dl[chg], "prix": a.close.values[chg]})
x["coupe_pb"] = np.maximum(x.coupe_haut_pts, x.coupe_bas_pts) / x.prix * 1e4
print(x.groupby("an").agg(n=("seance", "size"), en_seance=("seance", "sum"), coupe_pb_med=("coupe_pb", "median"), coupe_pb_max=("coupe_pb", "max")).round(1).to_string())
xs = x[x.seance]
print("en séance : coupe médiane %.1f pb, p90 %.1f pb, max %.1f pb" % (xs.coupe_pb.median(), xs.coupe_pb.quantile(0.9), xs.coupe_pb.max()))

# ---- effet sur la marche avant : mêmes données avec les hauts / bas d'origine
combos = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]
def wfrun(dfx):
    P = Prep(Days(dfx), nlook=14)
    dates = P.dates[P.kind == 0]
    res = {}
    for nl in GRID["nlook"]:
        P.set_nlook(nl)
        for c in combos:
            if c["nlook"] != nl: continue
            t, _ = run(P, journal=False, **kw_of(c, "hist"))
            res[tuple(c.values())] = (t, daily_R(t, dates))
    tab, oos = walk(combos, res, dates, last="2025-07-01")
    return tab, oos, res
def st(t):
    r = t.ret.values
    return f"n={len(r)} PF={r[r > 0].sum() / -r[r < 0].sum():.4f} moy={r.mean() * 1e4:+.3f} pb t={r.mean() / r.std(ddof=1) * np.sqrt(len(r)):.3f} somme R={t.R.sum():+.2f}"
tab0, oos0, res0 = wfrun(cur)
und = cur.copy(); und.loc[j, "high"] = a.high.values; und.loc[j, "low"] = a.low.values
tab1, oos1, res1 = wfrun(und)
G0 = pd.Timestamp("2019-01-01")
print("\nmarche avant 2019-2025H1, données du fichier (pointes reconstruites) :", st(oos0[oos0.date >= G0]))
print("marche avant 2019-2025H1, hauts/bas d'origine (sans reconstruction)  :", st(oos1[oos1.date >= G0]))
print("sélections identiques :", tab0[["k", "sl", "nlook", "tp", "max_tr"]].equals(tab1[["k", "sl", "nlook", "tp", "max_tr"]]))
nd = 0
for key in res0:
    t0, t1 = res0[key][0], res1[key][0]
    c = ["day", "t_in", "t_out", "reason", "exit"]
    if len(t0) != len(t1) or not np.array_equal(t0[c].values, t1[c].values):
        m = t0[c].merge(t1[c], on=["day", "t_in"], how="outer", suffixes=("_0", "_1"))
        nd += int(((m.t_out_0 != m.t_out_1) | (m.reason_0 != m.reason_1) | (m.exit_0 != m.exit_1)).sum())
print("trades modifiés sur les 108 combinaisons (2011-2025H1) :", nd, "sur", sum(len(v[0]) for v in res0.values()))
