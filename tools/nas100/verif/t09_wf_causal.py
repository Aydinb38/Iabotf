"""Marche avant : (1) la sélection de chaque fenêtre est-elle inchangée quand les données postérieures au début de la
fenêtre de test n'existent pas ? (2) recalcul indépendant de la sélection, de l'agrégat, de l'efficacité et du compte."""
from common import *
import itertools, json, time
import nasdata, engine, wf
from nasdata import Days, load_bars
from engine import Prep, run
from wf import GRID, kw_of, walk, daily_R, sharpe, money

df = load_bars("cfd", "2011-01-01", "2025-07-01")
assert df.index.max() < LIMIT
combos = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]

def sim(dfx):
    P = Prep(Days(dfx), nlook=14)
    dates = P.dates[P.kind == 0]
    res = {}
    for nl in GRID["nlook"]:
        P.set_nlook(nl)
        for c in combos:
            if c["nlook"] != nl: continue
            t, _ = run(P, journal=False, **kw_of(c, "hist"))
            res[tuple(c.values())] = (t, daily_R(t, dates))
    return res, dates, P

t0 = time.time()
resF, datesF, PF = sim(df)
tabF, oosF = walk(combos, resF, datesF, last="2025-07-01")
print("simulation complète %.0fs ; fenêtres : %d" % (time.time() - t0, len(tabF)))

# ---- (1) troncature : pour chaque fenêtre, on ne garde que les données antérieures au début de la fenêtre de test
bad = 0; nseries = 0
for _, w in tabF.iterrows():
    oos0 = pd.Timestamp(w.oos); is0 = oos0 - pd.DateOffset(months=24)
    dfx = df[df.index < oos0 - pd.Timedelta(hours=6)]
    resT, datesT, _ = sim(dfx)
    best, bs = None, -1e9
    for c in combos:
        key = tuple(c.values())
        tT, drT = resT[key]; tFu, drF = resF[key]
        xT = drT[(drT.index >= is0) & (drT.index < oos0)]
        xF = drF[(drF.index >= is0) & (drF.index < oos0)]
        nseries += 1
        if not (xT.index.equals(xF.index) and np.array_equal(xT.values, xF.values)):
            bad += 1
        ntr = int(((tT.date >= is0) & (tT.date < oos0)).sum())
        sh = sharpe(xT.values)
        if ntr >= 60 and not np.isnan(sh) and sh > bs:
            best, bs = c, sh
    same = best is not None and all(best[k] == w[k] for k in GRID) and abs(bs - w.is_sharpe) < 1e-12
    print(f"  fenêtre {w.oos} : sélection sur données tronquées = {tuple(best.values()) if best else None} | marche avant complète = {(w.k, w.sl, int(w.nlook), w.tp, int(w.max_tr))} | identique : {same}")
print(f"séries journalières d'apprentissage comparées (108 x {len(tabF)}) : {nseries} ; différentes : {bad}")

# ---- (2) recalcul indépendant (sans les fonctions walk / stats)
G0, G1 = pd.Timestamp("2019-01-01"), pd.Timestamp("2025-07-01")
rows = []; parts = []
o = pd.Timestamp("2013-01-01")
while o < G1:
    i0 = o - pd.DateOffset(months=24); o1 = min(o + pd.DateOffset(months=6), G1)
    cal_is = datesF[(datesF >= i0) & (datesF < o)]
    best = None
    for key, (t, _) in resF.items():
        ti = t[(t.date >= i0) & (t.date < o)]
        if len(ti) < 60: continue
        x = ti.groupby("date").R.sum().reindex(cal_is, fill_value=0.0).values
        sh = x.mean() / x.std(ddof=1) * np.sqrt(252)
        if best is None or sh > best[0]:
            best = (sh, key, x.mean())
    sh, key, ism = best
    t = resF[key][0]
    to = t[(t.date >= o) & (t.date < o1)]
    cal_o = datesF[(datesF >= o) & (datesF < o1)]
    xo = to.groupby("date").R.sum().reindex(cal_o, fill_value=0.0).values
    rows.append((str(o.date()), key, sh, ism, len(to), to.R.sum(), xo.mean()))
    parts.append(to)
    o = o + pd.DateOffset(months=6)
I = pd.DataFrame(rows, columns=["oos", "key", "is_sharpe", "is_meanR", "n", "sumR", "meanR_day"])
same_sel = all(tuple(k) == (w.k, w.sl, int(w.nlook), w.tp, int(w.max_tr)) for k, (_, w) in zip(I.key, tabF.iterrows()))
print("\nrecalcul indépendant : sélections identiques à wf.walk :", same_sel, "| n identiques :", (I.n.values == tabF.n.values).all(), "| sumR identiques :", np.allclose(I.sumR.values, tabF.sumR.values))
allo = pd.concat(parts)
g = allo[allo.date >= G0]
r = g.ret.values
cal = datesF[(datesF >= G0) & (datesF < G1)]
x = g.groupby("date").R.sum().reindex(cal, fill_value=0.0).values
Ig = I[I.oos >= "2019-01-01"]
print(f"fenêtres de décision : n={len(g)} PF={r[r > 0].sum() / -r[r < 0].sum():.3f} moy={r.mean() * 1e4:+.2f} pb t={r.mean() / r.std(ddof=1) * np.sqrt(len(r)):.2f} "
      f"gagnants={100 * (r > 0).mean():.1f}% Sharpe(R/jour)={x.mean() / x.std(ddof=1) * np.sqrt(252):.2f} somme R={g.R.sum():+.1f} séances={len(cal)}")
print(f"efficacité : moyenne(R/jour test)/moyenne(R/jour apprentissage) = {Ig.meanR_day.mean() / Ig.is_meanR.mean():.3f} ; "
      f"médiane des ratios par fenêtre = {(Ig.meanR_day / Ig.is_meanR).median():.3f} ; fenêtres rentables {int((Ig.sumR > 0).sum())}/{len(Ig)}")
# compte simulé : composition à 0,5 % de risque
eq = 10000.0
for R in g.sort_values(["date", "t_in"]).R.values:
    eq *= 1 + 0.005 * R
m, eqm = money(g, 10000.0, 0.5)
print(f"compte simulé recalculé : {eq:.2f} | wf.money : {eqm:.2f}")
# R : cohérence avec la distance du stop ; pertes au stop
stp = g[g.reason == 3]
print(f"stops : {len(stp)} ; R moyen {stp.R.mean():.4f} ; min {stp.R.min():.4f} ; max {stp.R.max():.4f}")
print("par motif :", g.groupby("reason").R.agg(["count", "sum", "mean"]).round(3).to_dict("index"))
# chevauchement apprentissage/test : dernier jour d'apprentissage < premier jour de test, par fenêtre
print("dates : première séance %s, dernière %s ; dernier trade %s" % (datesF.min().date(), datesF.max().date(), allo.date.max().date()))
