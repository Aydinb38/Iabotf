"""Le contrôle check_past de holdout.py passera-t-il ? Deux vérifications SANS toucher à la réserve :
 (1) médiane globale de l'écart (nasdata._fill l.172-176) : marge avant qu'un prolongement de l'historique puisse la changer ;
 (2) analogue du prolongement : marche avant sur historique tronqué au 2024-01-01 contre historique complet avant réserve,
     comparée avec les tolérances de holdout.check_past (paramètres, n, sumR à 1e-6)."""
from common import *
import nasdata, engine, wf
from nasdata import Days, load_bars, N_MIN

df = load_bars("cfd")                      # verrouillé : < 2025-06-30 18:00
assert df.index.max() < LIMIT
D = Days(df)                               # _fill a déjà été appliqué ; on recalcule la matrice avant le remplissage par médiane
# reconstitution des cellules NaN avant médiane : cellules non cotées avant la première cotation du jour
ok = D.ok
first = np.where(ok.any(axis=1), ok.argmax(axis=1), N_MIN)
lead = np.arange(N_MIN)[None, :] < first[:, None]              # cellules remplies par la médiane globale
sp = D.sp.copy(); sp_valid = np.where(lead, np.nan, sp)
med = np.nanmedian(sp_valid, axis=0)
print("jours :", sp.shape[0], "| cellules remplies par la médiane globale :", int(lead.sum()), "| dont en séance (930..1319) :", int(lead[:, 930:1320].sum()))
print("médiane recalculée = valeur présente dans la matrice :", bool(np.allclose(sp[lead], np.broadcast_to(med, sp.shape)[lead], equal_nan=True)))
n = (~np.isnan(sp_valid)).sum(axis=0)
L = (sp_valid < med[None, :]).sum(axis=0); G = (sp_valid > med[None, :]).sum(axis=0); M = n - L - G
emax = 2 * (np.minimum(L + M, G + M) - 1) - n                 # nombre de jours ajoutés tolérés sans changer la médiane (pire cas)
cols = np.where(lead.any(axis=0))[0]
print("colonnes (minutes) concernées par le remplissage :", len(cols), "de", cols.min(), "à", cols.max())
print("part des jours à la valeur médiane, colonnes concernées : min %.3f, médiane %.3f" % ((M[cols] / n[cols]).min(), np.median(M[cols] / n[cols])))
print("marge (jours ajoutables sans changer la médiane, pire cas) sur les colonnes concernées : min", int(emax[cols].min()), "| sur toutes les colonnes : min", int(emax.min()))
sess = np.arange(930, 1320)
print("marge sur les minutes de séance : min", int(emax[sess].min()))
nb = len(pd.bdate_range("2025-07-01", "2026-11-30"))
print("jours ouvrés du 2025-07-01 au 2026-11-30 (borne haute du nombre de lignes ajoutées) :", nb, "-> médiane inchangée garantie :", bool(emax[cols].min() > nb))
# jours dont des cellules de séance sont remplies par la médiane
dsess = np.where(lead[:, 930:1320].any(axis=1))[0]
print("jours avec cellules de séance remplies par la médiane :", [(str(D.dates[i].date()), int(lead[i, 930:1320].sum()), int(D.kind[i])) for i in dsess])

# (2) analogue du prolongement
import time
t0 = time.time()
cA, rA, dA = wf.simulate_all("hist", "2024-01-01", journal=False)
tabA, oosA = wf.walk(cA, rA, dA, last="2024-01-01")
cB, rB, dB = wf.simulate_all("hist", "2025-07-01", journal=False)
tabB, oosB = wf.walk(cB, rB, dB, last="2025-07-01")
print("durée des deux marches avant : %.0f s" % (time.time() - t0))
ref = tabA.to_dict(orient="records"); cur = tabB[tabB.oos < "2024-01-01"].to_dict(orient="records")
print("fenêtres (tronqué) :", len(ref), "| fenêtres antérieures (complet) :", len(cur))
bad = 0; dmax = 0.0
for a, b in zip(ref, cur):
    same = (a["oos"] == b["oos"] and all(abs(float(a[k]) - float(b[k])) < 1e-12 for k in ("k", "sl", "nlook", "tp", "max_tr"))
            and int(a["n"]) == int(b["n"]) and abs(a["sumR"] - b["sumR"]) < 1e-6)
    dmax = max(dmax, abs(a["sumR"] - b["sumR"]))
    bad += (not same)
print("fenêtres différentes au sens de check_past :", bad, "| écart max de sumR :", dmax)
# trades identiques au bit près sur la partie commune, pour les 108 combinaisons
ndiff = 0; ntr = 0
for key in rA:
    a = rA[key][0]; b = rB[key][0]; b = b[b.date < "2024-01-01"]
    ntr += len(a)
    if len(a) != len(b) or not np.array_equal(a[["t_in", "t_out", "dir", "entry", "exit", "sld", "reason", "ret", "R"]].values, b[["t_in", "t_out", "dir", "entry", "exit", "sld", "reason", "ret", "R"]].values):
        ndiff += 1
print("combinaisons dont les trades < 2024-01-01 diffèrent entre historique tronqué et complet :", ndiff, "/ 108 | trades comparés :", ntr)
import hashlib
print("md5 essais.csv :", hashlib.md5(open(os.path.join(REPO, "research", "nas100", "essais.csv"), "rb").read()).hexdigest())
