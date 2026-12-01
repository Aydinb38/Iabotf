"""Module crypto 7j/7 (BTCUSD) : hypotheses ecrites avant le test, donnees Binance BTCUSDT H1 (proxy du CFD IC Markets).
Apprentissage 2018-2022, verification 2023 -> oct. 2026 (jamais utilise pour choisir).
Couts : 3 points de base par aller-retour (spread moyen IC ~6,5 USD sur 1 BTC ~ 1 pb + glissement), stress a 6 pb.
H1 saisonnalite horaire : acheter/vendre pendant les heures les plus fortes/faibles de l'apprentissage (sortie a la fin de l'heure).
H2 suivi de tendance intrajournalier (nouveaux plus hauts / plus bas sur N heures, stop 2 ATR, sortie a 24h ou au stop suiveur).
H3 retour a la moyenne apres un mouvement extreme d'une heure (> k ATR), sortie 4h plus tard."""
import glob, zipfile, io, numpy as np, pandas as pd
fr = []
for z in sorted(glob.glob("/home/user/Iabotf/data/raw/binance_btc_1h/*.zip")):
    with zipfile.ZipFile(z) as f:
        d = pd.read_csv(io.BytesIO(f.read(f.namelist()[0])), header=None, usecols=[0, 1, 2, 3, 4])
    fr.append(d)
d = pd.concat(fr); d.columns = ["t", "o", "h", "l", "c"]
d["t"] = np.where(d.t > 1e14, d.t // 1000, d.t)          # 2025+ : microsecondes
d = d.drop_duplicates("t").sort_values("t").reset_index(drop=True)
d["dt"] = pd.to_datetime(d.t, unit="ms"); d["hour"] = d.dt.dt.hour; d["dow"] = d.dt.dt.dayofweek
d["ret"] = np.log(d.c / d.o) * 1e4                       # rendement de l'heure en points de base
tr = np.maximum(d.h, d.c.shift()) - np.minimum(d.l, d.c.shift()); d["atr"] = tr.rolling(24).mean()
IS = d.dt < "2023-01-01"; OOS = ~IS
print(f"donnees {d.dt.min()} -> {d.dt.max()}  ({len(d)} heures)")
COST = 3.0
def rep(name, r, mask_is, mask_oos, cost=COST):
    out = {}
    for lab, m in (("IS", mask_is), ("OOS", mask_oos)):
        x = r[m] - cost; x = x[np.isfinite(x)]
        out[lab] = f"n={len(x)} moy={x.mean():+.1f}pb t={x.mean()/x.std()*np.sqrt(len(x)):+.2f} win={100*(x>0).mean():.0f}%" if len(x) > 1 else "n=0"
    print(f"{name:55s} IS: {out['IS']:45s} OOS: {out['OOS']}")
# H1 : 3 meilleures et 3 pires heures sur l'apprentissage
hr = d[IS].groupby("hour").ret.mean().sort_values()
best, worst = list(hr.index[-3:]), list(hr.index[:3])
print("heures fortes (IS):", best, "faibles:", worst, " moyenne IS par heure (pb):", hr.round(1).to_dict())
r1 = np.where(d.hour.isin(best), d.ret, np.where(d.hour.isin(worst), -d.ret, np.nan))
rep("H1 saisonnalite horaire (long fortes / short faibles)", pd.Series(r1), IS, OOS)
rd = d[IS].groupby("dow").ret.sum() / d[IS].groupby("dow").ret.count()
print("jour de semaine IS (pb/h):", rd.round(2).to_dict(), " OOS:", (d[OOS].groupby("dow").ret.mean()).round(2).to_dict())
# H2 : cassure de canal N heures, stop 2 ATR, sortie apres 24h (simulation horaire, stop teste sur haut/bas)
o, h, l, c, a = d.o.values, d.h.values, d.l.values, d.c.values, d.atr.values
def breakout(N, stop_k=2.0, hold=24, side=0):
    hh = pd.Series(h).rolling(N).max().shift(1).values; ll = pd.Series(l).rolling(N).min().shift(1).values
    res = np.full(len(c), np.nan); i = N + 25
    while i < len(c) - hold - 1:
        sig = 1 if c[i] > hh[i] and side >= 0 else (-1 if c[i] < ll[i] and side <= 0 else 0)
        if sig == 0 or not np.isfinite(a[i]): i += 1; continue
        e = o[i + 1]; st = e - sig * stop_k * a[i]; best = e; out = None
        for j in range(i + 1, i + 1 + hold):
            if sig > 0:
                if l[j] <= st: out = st; break
                best = max(best, h[j]); st = max(st, best - stop_k * a[i])
            else:
                if h[j] >= st: out = st; break
                best = min(best, l[j]); st = min(st, best + stop_k * a[i])
        if out is None: out = c[i + hold]
        res[i] = sig * np.log(out / e) * 1e4; i = j + 1
    return pd.Series(res)
for N in (24, 48, 96):
    for side, sname in ((1, "achats"), (0, "achats+ventes")):
        rep(f"H2 cassure {N}h {sname}, stop suiveur 2 ATR, max 24h", breakout(N, side=side), IS, OOS)
# H3 : retour a la moyenne apres une heure extreme
mv = (d.c - d.o) / d.atr
for k in (2.0, 3.0):
    fwd = np.log(d.c.shift(-4) / d.c) * 1e4
    r3 = np.where(mv > k, -fwd, np.where(mv < -k, fwd, np.nan))
    rep(f"H3 contre-tendance apres heure > {k} ATR, sortie +4h", pd.Series(r3), IS, OOS)
print("Stress couts 6 pb : H2 cassure 48h achats")
rep("H2 cassure 48h achats (cout 6 pb)", breakout(48, side=1), IS, OOS, cost=6.0)
