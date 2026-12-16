"""Test de perturbation : tout ce qui est postérieur à un instant est remplacé par du bruit ;
les grandeurs de décision et les trades antérieurs doivent être strictement identiques (égalité binaire)."""
from common import *
import time, sys, re
import nasdata, engine, wf
from nasdata import Days, load_bars, M_OPEN, M_CLOSE, N_MIN
from engine import Prep, run

START, END = "2022-06-01", "2025-01-01"
df0 = load_bars("cfd", START, END)[["open", "high", "low", "close", "spread"]]
assert df0.index.max() < LIMIT
rng = np.random.default_rng(12345)

CONFIGS = []
for c in [(1.2, 0.5, 60, 1.0, 2), (1.0, 0.35, 14, 0.0, 1), (1.0, 0.5, 14, 0.0, 2), (1.0, 0.75, 30, 1.0, 1), (1.5, 0.35, 30, 0.0, 2)]:
    CONFIGS.append(("C1G%s" % (c,), c[2], wf.kw_of(dict(zip(wf.GRID, c)), "hist")))
CONFIGS.append(("publiée (renversements)", 14, dict()))                                   # DEFAULTS : anchor pub, allow_rev=1, max_tr=3
CONFIGS.append(("ancre veille", 30, dict(anchor="pc", gap_min=0.1, max_tr=3)))
CONFIGS.append(("retard 2 bougies", 60, dict(wf.kw_of(dict(zip(wf.GRID, (1.2, 0.5, 60, 1.0, 2))), "hist"), xlag=2)))
CONFIGS.append(("pas 5 min, filtre vol", 14, dict(anchor="open", gap_min=0.0, P_in=5, P_out=5, max_tr=6, vol_min=0.5, vol_max=2.0, trail=1)))

def build(df):
    D = Days(df)
    P = {}
    for nl in (14, 30, 60):
        P[nl] = Prep(D, nlook=nl)
    return D, P

def runs(P):
    out = {}
    for name, nl, kw in CONFIGS:
        t, _ = run(P[nl], journal=False, **kw)
        out[name] = t
    return out

def perturb(df, cut, mode):
    d = df.copy()
    m = (d.index >= cut)
    n = int(m.sum())
    if n == 0:
        return d
    pos = np.flatnonzero(m)
    lastc = d.close.values[pos[0] - 1] if pos[0] > 0 else d.close.values[0]
    shift = rng.choice([-1.0, 1.0]) * rng.uniform(0.01, 0.06)
    c = lastc * np.exp(shift + np.cumsum(rng.normal(0, 8e-4, n)))
    o = c * np.exp(rng.normal(0, 3e-4, n))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 5e-4, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 5e-4, n)))
    d.iloc[pos, d.columns.get_loc("open")] = o
    d.iloc[pos, d.columns.get_loc("high")] = h
    d.iloc[pos, d.columns.get_loc("low")] = l
    d.iloc[pos, d.columns.get_loc("close")] = c
    d.iloc[pos, d.columns.get_loc("spread")] = d.spread.values[pos] * rng.uniform(0.3, 4.0, n)
    if mode == "drop":                      # supprime aussi 4 % des bougies postérieures (jamais la première)
        kill = pos[1:][rng.random(n - 1) < 0.04]
        keep = np.ones(len(d), dtype=bool); keep[kill] = False
        d = d[keep]
    elif mode == "dropfirst":               # supprime la première bougie perturbée (bougie d'exécution) et 4 % des suivantes
        kill = np.r_[pos[0], pos[1:][rng.random(n - 1) < 0.04]]
        keep = np.ones(len(d), dtype=bool); keep[kill] = False
        d = d[keep]
    elif mode == "truncate":                # tout le futur est supprimé
        d = d[~m]
    return d

SPCELLS = []
D0, P0 = build(df0)
T0 = runs(P0)
print("référence :", {k: len(v) for k, v in T0.items()})
dates0 = D0.dates

def eq(a, b):
    return np.array_equal(a, b, equal_nan=True)

def compare(cut, mode):
    """Renvoie la liste des différences trouvées avant l'instant `cut`."""
    dfp = perturb(df0, cut, mode)
    D1, P1 = build(dfp)
    diffs = []
    dstar = (cut + pd.Timedelta(hours=6)).normalize()
    mstar = int(((cut.hour - 18) % 24) * 60 + cut.minute)          # indice de minute de la coupure dans la journée de bourse
    if mstar >= N_MIN:                                             # coupure entre 17:00 et 18:00 : rien de la journée n'est touché... sauf rien
        mstar = N_MIN
    tstar = mstar - M_OPEN
    i0 = int(np.searchsorted(dates0.values, dstar.to_datetime64()))            # indice du jour de coupure dans la référence
    i1 = int(np.searchsorted(D1.dates.values, dstar.to_datetime64()))
    if not eq(dates0[:i0].values, D1.dates[:i1].values):
        diffs.append("liste des jours antérieurs différente"); return diffs, 0
    has_star0 = i0 < len(dates0) and dates0[i0] == dstar
    has_star1 = i1 < len(D1.dates) and D1.dates[i1] == dstar
    # ---- matrices [jour, minute]
    for nm in ("o", "h", "l", "c", "sp", "ok"):
        a, b = getattr(D0, nm), getattr(D1, nm)
        if not eq(a[:i0], b[:i1]):
            bad = ~((a[:i0] == b[:i1]) | (np.isnan(a[:i0].astype(float)) & np.isnan(b[:i1].astype(float))))
            w = np.where(bad)
            inrth = int(((w[1] >= M_OPEN) & (w[1] < M_CLOSE)).sum())
            SPCELLS.append((len(w[0]), inrth, int(w[1].min()), int(w[1].max()), int(D0.ok[:i0][bad].sum())))
            diffs.append(f"Days.{nm} jours antérieurs" + (" EN SÉANCE" if inrth else " hors séance"))
        if has_star0 and has_star1 and mstar > 0 and not eq(a[i0, :mstar], b[i1, :mstar]):
            bad = ~((a[i0, :mstar] == b[i1, :mstar]) | (np.isnan(a[i0, :mstar].astype(float)) & np.isnan(b[i1, :mstar].astype(float))))
            w = np.where(bad)[0]
            inrth = int(((w >= M_OPEN) & (w < M_CLOSE)).sum())
            SPCELLS.append((len(w), inrth, int(w.min()), int(w.max()), int(D0.ok[i0, :mstar][bad].sum())))
            diffs.append(f"Days.{nm} jour de coupure, minutes antérieures" + (" EN SÉANCE" if inrth else " hors séance"))
    for nm in ("full", "early", "kind", "rth_bars"):
        if not eq(getattr(D0, nm)[:i0], getattr(D1, nm)[:i1]):
            diffs.append(f"Days.{nm} jours antérieurs")
    # ---- grandeurs de décision
    both = has_star0 and has_star1
    hi0 = i0 + (1 if both else 0); hi1 = i1 + (1 if both else 0)
    for nl in (14, 30, 60):
        a, b = P0[nl], P1[nl]
        for nm in ("PC", "sig", "sigpc", "dv", "volreg", "kind"):             # connues dès la veille au soir : jour de coupure inclus
            if not eq(getattr(a, nm)[:hi0], getattr(b, nm)[:hi1]):
                diffs.append(f"Prep[{nl}].{nm} (jour de coupure inclus)")
        for nm in ("O", "gap", "ok", "full"):
            if not eq(getattr(a, nm)[:i0], getattr(b, nm)[:i1]):
                diffs.append(f"Prep[{nl}].{nm} jours antérieurs")
        if has_star0 and has_star1 and tstar >= 1:
            for nm in ("O", "gap", "ok"):
                if not eq(getattr(a, nm)[i0], getattr(b, nm)[i1]):
                    diffs.append(f"Prep[{nl}].{nm} jour de coupure (coupure après 09:30)")
            te = min(tstar, 390)
            for nm in ("avg", "okb", "c", "o", "h", "l", "sp"):
                if not eq(getattr(a, nm)[i0, :te], getattr(b, nm)[i1, :te]):
                    diffs.append(f"Prep[{nl}].{nm} jour de coupure, bougies antérieures")
    # ---- trades
    T1 = runs(P1)
    nchk = 0
    cols_all = ["date", "t_in", "t_out", "dir", "entry", "exit", "sld", "reason", "sp_paid"]
    for name in T0:
        a, b = T0[name], T1[name]
        # 1. trades entièrement antérieurs : jours précédents, ou sortie avant la bougie de coupure
        fa = a[(a.date < dstar) | ((a.date == dstar) & (a.t_out < tstar))][cols_all].reset_index(drop=True)
        fb = b[(b.date < dstar) | ((b.date == dstar) & (b.t_out < tstar))][cols_all].reset_index(drop=True)
        nchk += len(fa)
        if len(fa) != len(fb) or not fa.equals(fb):
            diffs.append(f"[{name}] trades clos avant la coupure : {len(fa)} contre {len(fb)}" + ("" if len(fa) != len(fb) else " (contenu différent)"))
        # 2. entrées exécutées avant la coupure (position encore ouverte à la coupure) : mêmes entrées
        ea = a[(a.date == dstar) & (a.t_in < tstar) & (a.t_out >= tstar)][["t_in", "dir", "entry", "sld"]].reset_index(drop=True)
        eb = b[(b.date == dstar) & (b.t_in < tstar) & (b.t_out >= tstar)][["t_in", "dir", "entry", "sld"]].reset_index(drop=True)
        nchk += len(ea)
        if not ea.equals(eb):
            diffs.append(f"[{name}] entrée antérieure à la coupure différente : {ea.values.tolist()} contre {eb.values.tolist()}")
        # 3. décisions prises avant la coupure et exécutées à l'ouverture de la bougie de coupure : mêmes décisions (le prix, lui, est du bruit)
        da = a[(a.date == dstar) & (a.t_in == tstar)][["t_in", "dir"]].reset_index(drop=True)
        db = b[(b.date == dstar) & (b.t_in == tstar)][["t_in", "dir"]].reset_index(drop=True)
        nchk += len(da)
        if not da.equals(db):
            diffs.append(f"[{name}] DÉCISION D'ENTRÉE à la bougie de coupure différente : {da.values.tolist()} contre {db.values.tolist()}")
        xa = a[(a.date == dstar) & (a.t_out == tstar) & (a.reason <= 2)][["t_in", "dir", "entry", "reason"]].reset_index(drop=True)
        xb = b[(b.date == dstar) & (b.t_out == tstar) & (b.reason <= 2)][["t_in", "dir", "entry", "reason"]].reset_index(drop=True)
        nchk += len(xa)
        if not xa.equals(xb):
            diffs.append(f"[{name}] DÉCISION DE SORTIE à la bougie de coupure différente : {xa.values.tolist()} contre {xb.values.tolist()}")
    return diffs, nchk

# --------------------------------------------------------------------------- campagne
alldays = dates0[(dates0 >= "2023-01-01") & (dates0 < "2025-01-01") & (D0.kind == 0)]
tot = {}
def campaign(label, cuts, mode):
    nd, nchk, bad = 0, 0, []
    t0 = time.time()
    for cut in cuts:
        diffs, n = compare(cut, mode)
        nchk += n
        if diffs:
            nd += 1; bad.append((cut, diffs))
    from collections import Counter
    cat = Counter()
    for cut, diffs in bad:
        for x in set(re.sub(r"\[.*?\] ", "", re.sub(r" : \[\[.*", "", y)) for y in diffs):
            cat[x] += 1
    print(f"{label:<70s} coupures={len(cuts):4d}  avec différence={nd:3d}  trades/décisions comparés={nchk}  ({time.time() - t0:.0f}s)", flush=True)
    for k, v in cat.most_common():
        print(f"      {v:4d} coupure(s) : {k}")
    if SPCELLS:
        z = np.array(SPCELLS)
        print(f"      cellules d'écart modifiées : total {z[:,0].sum()}, dont en séance {z[:,1].sum()}, minute min {z[:,2].min()} max {z[:,3].max()}, dont bougies réellement cotées {z[:,4].sum()}")
        SPCELLS.clear()
    tot[label] = (len(cuts), nd)
    return bad

# A. coupure au début d'un jour de bourse (18:00 la veille) : « tous les jours suivants »
cutsA = [d - pd.Timedelta(hours=6) for d in rng.choice(alldays, 40, replace=False)]
campaign("A. jours suivants remplacés (prix+écarts)", cutsA, "prices")
campaign("A'. jours suivants remplacés + 4 % de bougies supprimées", cutsA, "drop")
campaign("A''. futur supprimé (troncature)", cutsA, "truncate")
# B. coupure à une minute quelconque de la séance
cutsB = [pd.Timestamp(d) + pd.Timedelta(hours=9, minutes=30 + int(rng.integers(0, 390))) for d in rng.choice(alldays, 150, replace=True)]
campaign("B. minute quelconque de séance (prix+écarts)", cutsB, "prices")
campaign("B'. idem + 4 % de bougies supprimées (pas la première)", cutsB, "drop")
# C. coupure exactement sur une bougie d'exécution où la référence prend une entrée
ref = T0["C1G(1.2, 0.5, 60, 1.0, 2)"]
ref = ref[(ref.date >= "2023-01-01")]
cutsC = [pd.Timestamp(r.date) + pd.Timedelta(hours=9, minutes=30 + int(r.t_in)) for r in ref.sample(60, random_state=1).itertuples()]
campaign("C. coupure sur la bougie d'entrée (prix+écarts, bougie conservée)", cutsC, "prices")
badC = campaign("C'. coupure sur la bougie d'entrée, BOUGIE D'EXÉCUTION SUPPRIMÉE", cutsC, "dropfirst")
# D. coupure sur une bougie de contrôle quelconque (10:00, 10:30, ...), bougie conservée
cutsD = [pd.Timestamp(d) + pd.Timedelta(hours=9, minutes=30 + int(rng.choice(np.arange(30, 391, 30)))) for d in rng.choice(alldays, 120, replace=True)]
campaign("D. coupure sur une bougie de contrôle (prix+écarts)", cutsD, "prices")
# E. coupure hors séance (nuit, pré-ouverture)
cutsE = [pd.Timestamp(d) - pd.Timedelta(hours=6) + pd.Timedelta(minutes=int(rng.integers(1, 930))) for d in rng.choice(alldays, 60, replace=True)]
campaign("E. coupure la nuit ou avant l'ouverture (prix+écarts+suppressions)", cutsE, "drop")
print("\nBILAN :", tot)
