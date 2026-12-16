"""Matérialité de la condition okb[d, t+1] (bougie d'exécution cotée) du noyau, et des exécutions sur bougies non cotées."""
from common import *
import nasdata, engine, wf
from engine import load_prep, run
from wf import GRID, kw_of, walk, daily_R
import itertools

P = load_prep("2011-01-01", "2025-07-01", cost="hist")
assert P.dates.max() < HOLD
okb0 = P.okb.copy()
exe = np.arange(30, 331, 30)             # bougies d'exécution des entrées (tt = 30 ... 330)
dec = exe - 1
P.set_nlook(60)
trad = P.ok.copy()
g = P.gap / P.dv
sided = trad & (np.abs(g) >= 0.1)
print("jours négociables (calendrier, nlook=60) :", int(trad.sum()), "| avec un sens autorisé :", int(sided.sum()))
for lab, m in (("2011-2025H1", np.ones(len(P.dates), bool)), ("2019-2025H1", P.dates >= "2019-01-01")):
    mm = sided & m
    nd_ok = okb0[mm][:, dec].sum(); n_all = mm.sum() * len(dec)
    blk = (okb0[mm][:, dec] & ~okb0[mm][:, exe])
    print(f"{lab}: contrôles d'entrée (jours avec sens) = {n_all} ; bougie de décision cotée = {int(nd_ok)} ; "
          f"décision cotée MAIS bougie d'exécution non cotée = {int(blk.sum())} sur {int((blk.sum(axis=1) > 0).sum())} jour(s)")
    w = np.where(blk)
    dd = P.dates[mm][w[0]]
    print("     ", [(str(d.date()), int(exe[j])) for d, j in zip(dd, w[1])][:40])
    # bougies de séance non cotées les jours négociables
    miss = (~okb0[mm]).sum()
    print(f"      bougies de séance non cotées ces jours-là : {int(miss)} sur {int(mm.sum()) * 390} ({100 * miss / (mm.sum() * 390):.3f} %) ; jours avec >= 1 bougie manquante : {int(((~okb0[mm]).sum(axis=1) > 0).sum())} ; jours avec > 10 manquantes : {int(((~okb0[mm]).sum(axis=1) > 10).sum())}")

combos = [dict(zip(GRID, v)) for v in itertools.product(*GRID.values())]
dates = P.dates[P.kind == 0]
def sim(okb):
    P.okb = np.ascontiguousarray(okb)
    res = {}
    for nl in GRID["nlook"]:
        P.set_nlook(nl)
        for c in combos:
            if c["nlook"] != nl: continue
            t, s = run(P, journal=False, **kw_of(c, "hist"))
            res[tuple(c.values())] = (t, daily_R(t, dates))
    return res

res0 = sim(okb0)
okb1 = okb0.copy(); okb1[:, exe] = True          # la bougie d'exécution n'est plus exigée (la bougie de décision, si)
res1 = sim(okb1)
P.okb = okb0
tab0, oos0 = walk(combos, res0, dates, last="2025-07-01")
tab1, oos1 = walk(combos, res1, dates, last="2025-07-01")
def st(t):
    r = t.ret.values
    return f"n={len(r)} PF={r[r > 0].sum() / -r[r < 0].sum():.4f} moy={r.mean() * 1e4:+.3f} pb t={r.mean() / r.std(ddof=1) * np.sqrt(len(r)):.3f} somme R={t.R.sum():+.2f}"
G0 = pd.Timestamp("2019-01-01")
print("\nmarche avant, fenêtres de décision 2019-2025H1 :")
print("  noyau actuel (exige okb[t+1])        :", st(oos0[oos0.date >= G0]))
print("  sans exiger la bougie d'exécution    :", st(oos1[oos1.date >= G0]))
print("  sélections identiques :", tab0[["k", "sl", "nlook", "tp", "max_tr"]].equals(tab1[["k", "sl", "nlook", "tp", "max_tr"]]))
# différences trade par trade sur les 108 combinaisons
ndiff = 0; tot0 = 0; ex = []
for key in res0:
    a = res0[key][0]; b = res1[key][0]
    tot0 += len(a)
    ka = set(zip(a.day, a.t_in)); kb = set(zip(b.day, b.t_in))
    d = kb ^ ka
    ndiff += len(d)
    if d and len(ex) < 3:
        ex.append((key, sorted([(str(P.dates[x[0]].date()), int(x[1])) for x in d])[:10]))
print(f"108 combinaisons, 2011-2025H1 : {tot0} trades au total ; entrées différentes (ajoutées ou retirées) quand on n'exige plus la bougie d'exécution : {ndiff}")
for e in ex: print("   ", e)

# exécutions de SORTIE sur une bougie non cotée (prix reporté = dernier cours connu)
t = oos0[oos0.date >= G0]
di = t.day.values; to = t.t_out.values.astype(int); ti = t.t_in.values.astype(int)
print("\nfenêtres de décision : sorties exécutées sur une bougie NON cotée :", int((~okb0[di, to]).sum()), "sur", len(t),
      "| entrées sur bougie non cotée :", int((~okb0[di, ti]).sum()))
print(t[~okb0[di, to]][["date", "t_in", "t_out", "dir", "entry", "exit", "reason", "R"]].to_string())
# jours négociables d'après le calendrier mais séance incomplète (2019-2025H1) et trades pris ces jours-là
inc = (P.kind == 0) & (~P.full) & (P.dates >= G0)
print("\njours 'normaux' au calendrier mais incomplets (2019-2025H1) :", [(str(d.date()), int(n)) for d, n in zip(P.dates[inc], P.okb[inc].sum(axis=1))])
print("trades de la marche avant ces jours-là :")
print(t[t.date.isin(P.dates[inc])][["date", "t_in", "t_out", "dir", "entry", "exit", "reason", "R"]].to_string())
