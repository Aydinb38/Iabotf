"""Données synthétiques violentes (sauts entre bougies, bougies manquantes, écarts variables) : le noyau et la référence
écrite d'après la SPEC doivent donner les mêmes trades ; on vérifie à la main les chemins rares (stop traversé à l'ouverture,
stop et objectif dans la même bougie, côté vente)."""
from common import *
import nasdata, engine, wf
from nasdata import Days, session_kind
from engine import Prep, run
from refsim import prepare, simulate

rng = np.random.default_rng(7)
days = pd.bdate_range("2021-01-04", "2022-12-30")
rows = []
px = 13000.0
for d in days:
    # bougies de 09:00 à 16:14 (quelques minutes avant l'ouverture pour le « dernier cours connu »)
    t = pd.date_range(d + pd.Timedelta(hours=9), d + pd.Timedelta(hours=16, minutes=14), freq="min")
    n = len(t)
    px *= np.exp(rng.normal(0, 0.006))                                    # écart de nuit
    trend = rng.normal(0, 2.5e-5)
    steps = rng.normal(trend, 5e-4, n) + (rng.random(n) < 0.01) * rng.normal(0, 4e-3, n)     # sauts
    c = px * np.exp(np.cumsum(steps))
    o = np.r_[px, c[:-1]] * np.exp(rng.normal(0, 2e-4, n) + (rng.random(n) < 0.01) * rng.normal(0, 3e-3, n))   # ouvertures décalées (trous)
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 4e-4, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 4e-4, n)))
    sp = rng.uniform(0.5, 6.0, n)
    keep = rng.random(n) > (0.08 if rng.random() < 0.1 else 0.004)        # 10 % des jours très troués (séances incomplètes)
    px = c[-1]
    rows.append(pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "spread": sp}, index=t)[keep])
df = pd.concat(rows).round(3)
df["high"] = df[["open", "high", "low", "close"]].max(axis=1); df["low"] = df[["open", "high", "low", "close"]].min(axis=1)
D = Days(df)
print("jours synthétiques :", len(D.dates), "| complets :", int(D.full.sum()), "| négociables au calendrier :", int((D.kind == 0).sum()))
R0 = prepare(df)
cols = ["date", "t_in", "t_out", "dir", "entry", "exit", "sld", "reason"]
tot = 0; nbad = 0
for c in [(1.0, 0.35, 14, 1.0, 2), (1.2, 0.5, 30, 0.0, 2), (1.0, 0.75, 14, 1.0, 1), (1.5, 0.35, 30, 1.0, 2), (0.6, 0.2, 14, 0.3, 2), (0.6, 0.15, 14, 0.15, 2)]:
    P = Prep(D, nlook=c[2])
    kw = wf.kw_of(dict(zip(wf.GRID, c)), "hist")
    E, _ = run(P, journal=False, **kw); E = E[cols].copy()
    for req in (True, False):
        R = simulate(R0, c[0], c[1], c[2], c[3], c[4], require_exec_bar=req)
        for col in ("t_in", "t_out", "dir", "reason"):
            E[col] = E[col].astype(int); R[col] = R[col].astype(int)
        m = R.merge(E, on=["date", "t_in"], how="outer", suffixes=("_r", "_e"), indicator=True)
        both = m[m._merge == "both"]
        dpx = np.maximum((both.entry_r - both.entry_e).abs(), (both.exit_r - both.exit_e).abs()).max()
        dother = int(((both.t_out_r != both.t_out_e) | (both.dir_r != both.dir_e) | (both.reason_r != both.reason_e)).sum())
        print(f"{c} bougie d'exécution exigée={req}: référence {len(R)}, moteur {len(E)}, appariés {len(both)}, réf. seule {(m._merge == 'left_only').sum()}, moteur seul {(m._merge == 'right_only').sum()}, écart prix max {dpx:.1e}, autres diff. {dother}")
        if req:
            tot += len(both); nbad += (m._merge != "both").sum() + dother
    # chemins rares dans le moteur
    T, _ = run(P, journal=False, **kw)
    di = T.day.values.astype(int); to = T.t_out.values.astype(int)
    o_ = P.o[di, to]; h_ = P.h[di, to]; l_ = P.l[di, to]; sp_ = P.sp[di, to]
    stop = np.where(T.dir > 0, T.entry - T.sld, T.entry + T.sld)
    tp = np.where(T.dir > 0, T.entry + c[3] * P.dv[di] * P.O[di], T.entry - c[3] * P.dv[di] * P.O[di])
    s3 = (T.reason == 3).values
    gapL = s3 & (T.dir > 0).values & (o_ < stop) & (to > T.t_in.values); gapS = s3 & (T.dir < 0).values & (o_ + sp_ > stop) & (to > T.t_in.values)
    okL = np.allclose(T.exit.values[gapL], o_[gapL] - 0.5); okS = np.allclose(T.exit.values[gapS], o_[gapS] + sp_[gapS] + 0.5)
    atstop = s3 & ~gapL & ~gapS
    okA = np.allclose(T.exit.values[atstop], np.where(T.dir > 0, stop - 0.5, stop + 0.5)[atstop])
    both_hit = s3 & (c[3] > 0) & np.where(T.dir > 0, h_ >= tp, l_ + sp_ <= tp)
    s4 = (T.reason == 4).values
    tp_ok = np.allclose(T.exit.values[s4], tp[s4]) if s4.any() else True
    tp_side = bool(np.all(np.where(T.dir > 0, h_ >= tp, l_ + sp_ <= tp)[s4])) and bool(np.all(~np.where(T.dir > 0, l_ <= stop, h_ + sp_ >= stop)[s4]))
    print(f"     stops {int(s3.sum())} : traversés à l'ouverture achats {int(gapL.sum())} (prix = ouverture - 0,5 : {okL}), ventes {int(gapS.sum())} (prix = ouverture + écart + 0,5 : {okS}) ; au prix du stop {int(atstop.sum())} ({okA}) ; "
          f"stop ET objectif dans la même bougie -> stop retenu {int(both_hit.sum())} fois ; objectifs {int(s4.sum())} (prix exact : {tp_ok}, bon côté du carnet et stop non touché : {tp_side})")
print("total apparié (bougie d'exécution exigée) :", tot, "| désaccords :", int(nbad))
