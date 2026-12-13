#!/usr/bin/env python3
"""surveillance.py - suivi de la demo (ou du reel) d'IABot_Scalper contre des references fixees d'avance.

Commandes
  calibrer : bandes de reference tirees des trades 2020-2025 du candidat C6 (R nets de couts) par bootstrap
             circulaire par blocs : esperance cumulee, drawdown par profil de risque, taux de fausse alerte et de
             detection des regles d'arret.
  suivi    : lit l'export des trades de l'EA (et son journal de decisions) et applique les criteres d'arret
             de docs/SPEC.md (section 3.5).

Usage
  python3 -I outils/surveillance.py calibrer [--bloc 60] [--json reports/surveillance/calibration_C6.json]
  python3 -I outils/surveillance.py suivi --trades IABot_Scalper_EURUSD_26120101_<login>_trades.csv \
          [--journal IABot_Scalper_EURUSD_26120101_<login>_log.csv] --risque 0.5 --depot 5000 \
          [--devise-compte USD] [--entree-attendue auto] [--json etat.json]

Codes retour
  0 = rien a signaler ;
  1 = au moins un critere d'arret atteint (l'emporte sur le code 2) ;
  2 = erreur de lecture, fichier inattendu (colonnes absentes, fichiers inverses, reference trop courte, option
      invalide) ou anomalie a examiner avant de conclure : lignes du journal anterieures au premier trade de
      l'export, journal coupe (moins de lignes ENTREE que de trades sur la periode de l'export), entrees hors de
      l'heure prevue, plus de 10 % de trades sans risque initial, lignes illisibles.

Regles (fixees dans docs/SPEC.md avant toute demo, definitions precises ici)
  1. Cout reel : moyenne mesuree par aller-retour (demi-spread + glissement a l'entree et a la sortie, d'apres les
     cotes du journal, plus la commission de l'export) > 0,85 pb.
  2. Drawdown : drawdown maximal des trades clos sur une equity composee en R au risque du profil (multipliee par
     1 + risque x R a chaque trade, comme dans la simulation) au-dela du p99 du drawdown maximal simule de la meme
     facon sur le meme nombre de trades ; verifie apres chaque trade a partir du 20e. Ni le capital ni les depots
     et retraits n'y entrent ; le drawdown en argent depuis --depot n'est affiche que pour information.
  3. Esperance : somme des R realises sous le quantile 2,5 % de la somme de n R simules (bande a 95 %), verifiee
     apres chaque trade a partir du 20e.
  4. PF glissant : PF (en R) des 40 derniers trades evalue tous les 20 trades (40, 60, 80...) ; arret si deux
     evaluations consecutives sont < 0,8.
Ces regles sont des alertes : l'EA ne s'arrete pas tout seul sur elles (seuls ses garde-fous durs le font).

Simulations : bootstrap circulaire par blocs (Politis et Romano, 1992) de 60 trades consecutifs de la reference
(--bloc ; 1 = tirage independant). Les R de C6 sont faiblement mais durablement autocorreles : sur 2020-2025, la
variance de leur somme vaut 1,5 fois celle d'un tirage independant a 20 trades, 2,0 fois a 60 et 2,4 a 2,6 fois a
120-250 trades (commande calibrer). Un tirage independant donnerait des bandes et des drawdowns trop etroits.

Bibliotheque standard uniquement (Python 3.8 ou plus recent), pour tourner aussi sur le PC ou le VPS de MT5.
"""
import argparse
import csv
import json
import math
import os
import random
import re
import statistics as st
import sys
from array import array
from datetime import date, datetime, timedelta, timezone

ICI = os.path.dirname(os.path.abspath(__file__))
REF_DEFAUT = os.path.join(ICI, "..", "reports", "c2", "C6_trades.csv")
DEBUT_DEFAUT = "2020-01-01"
FIN_DEFAUT = "2025-12-01"      # holdout (>= 2025-12-01) exclu : jamais utilise pour une decision
K_STOP = 3.0                   # stop = 3 sigma (R = net_bp / (3 sigma x 1e4) dans la reference)
SEUIL_COUT_BP = 0.85
SEUIL_PF40 = 0.8
FENETRE_PF = 40
PAS_PF = 20
MIN_ESP = 20
BLOC_DEFAUT = 60
PART_SANS_RISQUE_MAX = 0.10    # au-dela : anomalie (code 2), les calculs en R ne representent plus le compte
TOL_ENTREE_S = 120             # l'EA entre pendant la minute prevue : deal accepte jusqu'a 2 minutes apres
MARGE_JOURNAL_S = 600          # tolerance autour de la periode de l'export pour les lignes du journal
PROFILS = ((0.25, 10.0), (0.5, 15.0), (1.0, 20.0))   # (risque % par trade, arret de l'EA a ce drawdown %)
FMT_MT5 = "%Y.%m.%d %H:%M:%S"
COLS_EXPORT = ("close_time", "net_pnl")
COLS_JOURNAL = ("server_time", "event", "module", "detail")


class ErreurEntree(Exception):
    """Fichier absent, illisible ou inattendu : code retour 2."""


# ------------------------------------------------------------------ lecture
def epoch(date_iso):
    return int(datetime.strptime(date_iso, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def lire_reference(path, debut, fin):
    """R nets de la reference et leur part de cout (en R), trades clos dans [debut, fin), dans l'ordre des dates."""
    t0, t1 = epoch(debut), epoch(fin)
    lignes = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        lec = csv.DictReader(f)
        manque = {"t_out", "r"} - set(lec.fieldnames or ())
        if manque:
            raise ErreurEntree(f"reference {path} : colonnes absentes ({', '.join(sorted(manque))})")
        for r in lec:
            t = int(float(r["t_out"]))
            if not (t0 <= t < t1):
                continue
            c = None
            sig = float(r.get("sigma") or 0.0)
            if sig > 0 and r.get("rw_bp") not in (None, "") and r.get("net_bp") not in (None, ""):
                c = (float(r["rw_bp"]) - float(r["net_bp"])) / (K_STOP * sig * 1e4)
            lignes.append((t, float(r["r"]), c))
    if len(lignes) < 100:
        raise ErreurEntree(f"reference trop courte ({len(lignes)} trades) : verifier --reference et la periode")
    lignes.sort(key=lambda x: x[0])   # le bootstrap par blocs suppose l'ordre chronologique
    return [x[1] for x in lignes], [x[2] for x in lignes if x[2] is not None]


def lire_date(s):
    return datetime.strptime((s or "").strip(), FMT_MT5)


def lire_export(path):
    """Export de l'EA (IABot_Scalper_<symbole>_<magic>_<login>_trades.csv), trie par date de cloture.
    Rend (trades, nombre de lignes illisibles)."""
    rows, rejets = [], 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        lec = csv.DictReader(f)
        manque = set(COLS_EXPORT) - set(lec.fieldnames or ())
        if manque:
            raise ErreurEntree(f"{path} n'est pas un export de trades de l'EA (colonnes absentes : "
                               f"{', '.join(sorted(manque))}) : --trades et --journal inverses ?")
        for r in lec:
            try:
                t = lire_date(r["close_time"])
                pnl = float(r["net_pnl"])
                risk = float(r.get("risk_money") or 0.0)
                vol = float(r.get("volume") or 0.0)
                comm = float(r.get("commission") or 0.0)
                prix = float(r.get("open_price") or 0.0)
                ouv = lire_date(r["open_time"]) if (r.get("open_time") or "").strip() else None
            except (AttributeError, TypeError, ValueError):
                rejets += 1
                continue
            rows.append({"t": t, "pnl": pnl, "vol": vol, "comm": comm, "open": prix, "ouv": ouv,
                         "risk": risk, "R": pnl / risk if risk > 0 else None,
                         "sortie": (r.get("exit_reason") or "").strip()})
    rows.sort(key=lambda x: x["t"])
    return rows, rejets


KV = re.compile(r"(\w+)=([^\s;]+)")


def lire_journal(path, fenetre=None):
    """Jambes executees (ENTREE, SORTIE) avec cotes, sorties au stop (FERMEE) et effet brut de chaque trade :
    mouvement du milieu de fourchette entre la decision d'entree et la sortie, en pb, dans le sens de la position
    (sortie au stop : prix execute a la place du milieu, l'ecart etant tres petit devant la distance du stop ; sans
    ces trades, l'effet serait surestime d'environ 0,3 pb).
    fenetre = (debut, fin) en heure du serveur : seules les lignes ENTREE, SORTIE et FERMEE de cette periode sont
    gardees ; les autres sont comptees dans 'avant', 'apres' ou 'sans_date'.
    'entrees' : nombre de lignes ENTREE gardees, avec ou sans cotes (une par trade ouvert par l'EA) ; avec une
    fenetre, 'premiere_entree' et 'derniere_entree' en donnent les dates (None sans ligne ENTREE)."""
    res = {"jambes": [], "stops": [], "effets": [], "entrees": 0, "premiere_entree": None, "derniere_entree": None,
           "avant": 0, "apres": 0, "sans_date": 0}
    ouvertes = {}
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        lec = csv.DictReader(f)
        manque = set(COLS_JOURNAL) - set(lec.fieldnames or ())
        if manque:
            raise ErreurEntree(f"{path} n'est pas un journal de l'EA (colonnes absentes : "
                               f"{', '.join(sorted(manque))}) : --trades et --journal inverses ?")
        for r in lec:
            ev = (r.get("event") or "").strip()
            if ev not in ("ENTREE", "SORTIE", "FERMEE"):
                continue
            if fenetre is not None:
                try:
                    t = lire_date(r.get("server_time"))
                except ValueError:
                    res["sans_date"] += 1
                    continue
                if t < fenetre[0]:
                    res["avant"] += 1
                    continue
                if t > fenetre[1]:
                    res["apres"] += 1
                    continue
                if ev == "ENTREE":
                    if res["premiere_entree"] is None or t < res["premiere_entree"]:
                        res["premiere_entree"] = t
                    if res["derniere_entree"] is None or t > res["derniere_entree"]:
                        res["derniere_entree"] = t
            if ev == "ENTREE":
                res["entrees"] += 1
            mod = (r.get("module") or "").strip()
            kv = dict(KV.findall(r.get("detail") or ""))
            try:
                if ev in ("ENTREE", "SORTIE") and {"sens", "bid", "ask", "prix_execute"} <= kv.keys():
                    bid, ask, px = float(kv["bid"]), float(kv["ask"]), float(kv["prix_execute"])
                    if bid > 0 and ask >= bid and px > 0:
                        res["jambes"].append({"ev": ev, "sens": kv["sens"], "bid": bid, "ask": ask, "px": px})
                        mid = (bid + ask) / 2.0
                        if ev == "ENTREE":
                            ouvertes[mod] = (kv["sens"], mid)
                        elif mod in ouvertes:
                            sens, mid_in = ouvertes.pop(mod)
                            signe = 1.0 if sens == "ACHAT" else -1.0
                            res["effets"].append(signe * (mid - mid_in) / mid_in * 1e4)
                elif ev == "FERMEE":
                    px, sl = float(kv.get("prix_execute", 0)), float(kv.get("stop", 0))
                    if mod in ouvertes:
                        sens, mid_in = ouvertes.pop(mod)
                        if px > 0:   # sortie au stop : prix execute pris pour le milieu (ecart << distance du stop)
                            signe = 1.0 if sens == "ACHAT" else -1.0
                            res["effets"].append(signe * (px - mid_in) / mid_in * 1e4)
                    if kv.get("motif") == "SL" and px > 0 and sl > 0:
                        res["stops"].append({"px": px, "sl": sl})
            except ValueError:
                continue
    return res


# ------------------------------------------------------------------ heure (regles de l'EA)
def nieme_dimanche(annee, mois, n):
    return 1 + (6 - date(annee, mois, 1).weekday()) % 7 + 7 * (n - 1)


def dernier_dimanche(annee, mois):
    fin = date(annee + (mois == 12), mois % 12 + 1, 1) - timedelta(days=1)
    return fin.day - (fin.weekday() + 1) % 7


def ete_us(utc):
    """Heure d'ete US (instant UTC) : depuis 2007, du 2e dimanche de mars 7:00 UTC au 1er dimanche de novembre
    6:00 UTC ; avant 2007, du 1er dimanche d'avril au dernier dimanche d'octobre."""
    y = utc.year
    if y >= 2007:
        a, b = datetime(y, 3, nieme_dimanche(y, 3, 2), 7), datetime(y, 11, nieme_dimanche(y, 11, 1), 6)
    else:
        a, b = datetime(y, 4, nieme_dimanche(y, 4, 1), 7), datetime(y, 10, dernier_dimanche(y, 10), 6)
    return a <= utc < b


def ete_ue(utc):
    """Heure d'ete de l'UE : du dernier dimanche de mars 1:00 UTC au dernier dimanche d'octobre 1:00 UTC."""
    y = utc.year
    return datetime(y, 3, dernier_dimanche(y, 3), 1) <= utc < datetime(y, 10, dernier_dimanche(y, 10), 1)


def serveur_vers_utc(t, hiver=2, dst="us"):
    """Heure du serveur -> UTC, comme ServerToUtc de l'EA (InpServerUtcWinter, InpServerDst)."""
    def decalage(u):
        ete = (dst == "us" and ete_us(u)) or (dst == "ue" and ete_ue(u))
        return timedelta(hours=hiver + (1 if ete else 0))
    return t - decalage(t - timedelta(hours=hiver))


def heure_francfort(t_serveur, hiver=2, dst="us"):
    utc = serveur_vers_utc(t_serveur, hiver, dst)
    return utc + timedelta(hours=2 if ete_ue(utc) else 1)


def minute_attendue(entree, jour):
    """Minute du jour (Francfort) de l'entree attendue ; 'auto' : 13:45, ou 14:00 avant le 01/07/2016 (regle
    d'ancrage du benchmark, InpBenchmarkAnchorRule)."""
    if entree == "auto":
        return 14 * 60 if jour < date(2016, 7, 1) else 13 * 60 + 45
    h, m = entree.split(":")
    return int(h) * 60 + int(m)


def entrees_hors_heure(trades, entree, hiver, dst):
    """Trades dont l'ouverture (heure du serveur convertie en heure de Francfort) n'est pas dans les 2 minutes qui
    suivent l'heure prevue : (ouverture serveur, ouverture Francfort)."""
    ecarts = []
    for t in trades:
        if t["ouv"] is None:
            continue
        fr = heure_francfort(t["ouv"], hiver, dst)
        s = (fr.hour * 60 + fr.minute) * 60 + fr.second - 60 * minute_attendue(entree, fr.date())
        if not 0 <= s < TOL_ENTREE_S:
            ecarts.append((t["ouv"], fr))
    return ecarts


def type_entree(v):
    v = v.strip().lower()
    if v in ("auto", "non"):
        return v
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", v)
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise argparse.ArgumentTypeError("attendu : auto, non ou HH:MM (heure de Francfort)")
    return f"{int(m.group(1)):02d}:{m.group(2)}"


# ------------------------------------------------------------------ statistiques
def pf(xs):
    g = sum(x for x in xs if x > 0)
    p = -sum(x for x in xs if x < 0)
    return g / p if p > 0 else float("inf")


def dd_courant(pnls, depot):
    """Drawdown maximal (%) atteint apres chaque trade, sur l'equity en argent des trades clos depuis 'depot'. Un
    depot ou un retrait pendant la periode le fausse (il n'est pas dans l'export) : information seulement dans
    suivi (la regle 2 utilise dd_courant_r)."""
    eq = peak = depot
    mdd = 0.0
    out = []
    for p in pnls:
        eq += p
        peak = max(peak, eq)
        if peak > 0:
            mdd = max(mdd, (peak - eq) / peak)
        out.append(100.0 * mdd)
    return out


def max_dd_pct(pnls, depot):
    c = dd_courant(pnls, depot)
    return c[-1] if c else 0.0


def dd_courant_r(R, risque):
    """Drawdown maximal (%) atteint apres chaque trade d'une equity composee en R au risque du profil (multipliee par
    1 + risque x R a chaque trade), calcule exactement comme dans table_dd : ni le capital de depart ni les depots et
    retraits n'y entrent, et la comparaison au p99 simule se fait a la meme echelle (regle 2)."""
    f = risque / 100.0
    eq = peak = 1.0
    mdd = 0.0
    out = []
    for r in R:
        eq *= 1.0 + f * r
        if eq > peak:
            peak = eq
        elif 1.0 - eq / peak > mdd:
            mdd = 1.0 - eq / peak
        out.append(100.0 * mdd)
    return out


def q(xs, p):
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, int(p * len(s))))]


def commission_pb(t, contrat, devise):
    """Commission (valeur absolue) en pb du nominal. Compte USD : nominal = lots x contrat x prix d'entree (paire
    XXXUSD comme EURUSD) ; compte EUR : nominal = lots x contrat (paire EURXXX). None si incalculable."""
    if t["vol"] <= 0:
        return None
    if devise == "USD":
        if t["open"] <= 0:
            return None
        nominal = t["vol"] * contrat * t["open"]
    else:
        nominal = t["vol"] * contrat
    return abs(t["comm"]) / nominal * 1e4


def rapport_variance(R, k):
    """Variance des sommes de k R consecutifs (fenetres chevauchantes) divisee par k fois la variance des R :
    1 sans autocorrelation, plus de 1 quand les bonnes et les mauvaises periodes durent."""
    n = len(R)
    v = st.pvariance(R)
    if n < 2 * k or v <= 0:
        return float("nan")
    c = sum(R[:k])
    sommes = [c]
    for i in range(k, n):
        c += R[i] - R[i - k]
        sommes.append(c)
    return st.pvariance(sommes) / (k * v)


class Tireur:
    """Bootstrap circulaire par blocs (Politis et Romano, 1992) : chemins de k trades faits de blocs de 'bloc'
    trades consecutifs de la reference (dans l'ordre des dates), commences a des positions tirees au hasard et
    prolonges au debut de la reference quand ils en depassent la fin. bloc = 1 : tirage independant avec remise."""

    def __init__(self, ref, bloc, rnd):
        if bloc < 1:
            raise ErreurEntree("--bloc doit valoir au moins 1")
        self.ref = list(ref)
        self.n = len(self.ref)
        self.bloc = min(int(bloc), self.n)
        self.boucle = self.ref + self.ref[:self.bloc]
        self.rnd = rnd

    def tirer(self, k):
        if self.bloc == 1:
            return self.rnd.choices(self.ref, k=k)
        out = []
        while len(out) < k:
            s = self.rnd.randrange(self.n)
            out.extend(self.boucle[s:s + self.bloc])
        del out[k:]
        return out


def colonnes(horizon, sims):
    return [array("d", bytes(8 * sims)) for _ in range(horizon)]


def regle_pf40(R):
    """Indices (nombre de trades) des evaluations du PF glissant et premier declenchement (ou None)."""
    evals, avant, decl = [], None, None
    for n in range(FENETRE_PF, len(R) + 1, PAS_PF):
        v = pf(R[n - FENETRE_PF:n])
        evals.append((n, v))
        if decl is None and avant is not None and avant < SEUIL_PF40 and v < SEUIL_PF40:
            decl = n
        avant = v
    return evals, decl


def bandes_cumul(tireur, horizon, sims):
    """Quantiles 2,5 / 50 / 97,5 % de la somme des n premiers R des chemins simules, pour n = 1..horizon."""
    cols = colonnes(horizon, sims)
    for s in range(sims):
        c = 0.0
        for i, r in enumerate(tireur.tirer(horizon)):
            c += r
            cols[i][s] = c
    return [(q(col, 0.025), q(col, 0.5), q(col, 0.975)) for col in cols]


def table_dd(tireur, horizon, risque, sims, p=0.99):
    """Quantile p du drawdown maximal (%) atteint apres chaque trade i = 1..horizon des chemins simules, au risque
    donne (interets composes). Le drawdown maximal ne fait que croitre le long d'un chemin : la table aussi."""
    f = risque / 100.0
    cols = colonnes(horizon, sims)
    for s in range(sims):
        eq = peak = 1.0
        mdd = 0.0
        for i, r in enumerate(tireur.tirer(horizon)):
            eq *= 1.0 + f * r
            if eq > peak:
                peak = eq
            elif 1.0 - eq / peak > mdd:
                mdd = 1.0 - eq / peak
            cols[i][s] = mdd
    return [100.0 * q(c, p) for c in cols]


def premier_franchissement(valeurs, limites, dessous):
    """Premier trade i >= MIN_ESP (compte a partir de 1) ou valeurs[i-1] passe sous (dessous=True) ou au-dessus de
    limites[i-1] ; None sinon."""
    for i in range(MIN_ESP, min(len(valeurs), len(limites)) + 1):
        v, lim = valeurs[i - 1], limites[i - 1]
        if (v < lim) if dessous else (v > lim):
            return i
    return None


# ------------------------------------------------------------------ calibrer
def calibrer(a):
    ref, cout = lire_reference(a.reference, a.debut, a.fin)
    rnd = random.Random(a.graine)
    tir = Tireur(ref, a.bloc, rnd)
    n_ref = len(ref)
    m_cout = st.mean(cout) if cout else float("nan")
    # scenario "avantage disparu" : memes ecarts et meme ordre (autocorrelation comprise), esperance = -cout moyen
    decal = st.mean(ref) + (m_cout if cout else 0.0)
    tir0 = Tireur([r - decal for r in ref], a.bloc, rnd)
    res = {"reference": {"fichier": os.path.relpath(a.reference), "debut": a.debut, "fin": a.fin, "trades": n_ref,
                         "esperance_R": st.mean(ref), "pf_R": pf(ref), "ecart_type_R": st.pstdev(ref),
                         "cout_moyen_R": m_cout,
                         "rapport_variance": {str(k): rapport_variance(ref, k) for k in (20, 60, 120, 250)}},
           "bootstrap": {"methode": "circulaire par blocs" if tir.bloc > 1 else "independant (avec remise)",
                         "bloc": tir.bloc},
           "sims": a.sims, "graine": a.graine}
    horizons = (60, 120, 250, n_ref)
    hmax = max(horizons)
    # chemins de la reference : drawdown par profil, esperance cumulee, regle PF40
    dd = {p[0]: {h: [] for h in horizons} for p in PROFILS}
    fin_r = {p[0]: {h: [] for h in horizons} for p in PROFILS}
    cum_h = {h: [] for h in horizons}
    pf40_ref = {60: 0, 120: 0, 250: 0}
    pf40_0 = {60: 0, 120: 0, 250: 0}
    for s in range(a.sims):
        path = tir.tirer(hmax)
        for risque, _ in PROFILS:
            f = risque / 100.0
            eq = peak = 1.0
            mdd = 0.0
            hi = 0
            for i, r in enumerate(path, 1):
                eq *= 1.0 + f * r
                if eq > peak:
                    peak = eq
                elif 1.0 - eq / peak > mdd:
                    mdd = 1.0 - eq / peak
                if i == horizons[hi]:
                    dd[risque][horizons[hi]].append(100.0 * mdd)
                    fin_r[risque][horizons[hi]].append(100.0 * (eq - 1.0))
                    hi += 1
                    if hi == len(horizons):
                        break
        c = 0.0
        hi = 0
        for i, r in enumerate(path, 1):
            c += r
            if i == horizons[hi]:
                cum_h[horizons[hi]].append(c)
                hi += 1
                if hi == len(horizons):
                    break
        _, d = regle_pf40(path[:250])
        for h in pf40_ref:
            pf40_ref[h] += (d is not None and d <= h)
        _, d0 = regle_pf40(tir0.tirer(250))
        for h in pf40_0:
            pf40_0[h] += (d0 is not None and d0 <= h)
    res["profils"] = {}
    for risque, arret in PROFILS:
        lig = {"risque_%": risque, "arret_dd_%": arret}
        for h in horizons:
            lig[f"h{h}"] = {"dd_p50_%": q(dd[risque][h], 0.5), "dd_p95_%": q(dd[risque][h], 0.95),
                            "dd_p99_%": q(dd[risque][h], 0.99),
                            "proba_dd_ge_arret_%": 100.0 * sum(x >= arret for x in dd[risque][h]) / a.sims,
                            "rendement_p05_%": q(fin_r[risque][h], 0.05), "rendement_p50_%": q(fin_r[risque][h], 0.5),
                            "rendement_p95_%": q(fin_r[risque][h], 0.95),
                            "proba_perte_%": 100.0 * sum(x < 0 for x in fin_r[risque][h]) / a.sims}
        res["profils"][str(risque)] = lig
    res["esperance_cumulee_R"] = {str(h): {"p2_5": q(cum_h[h], 0.025), "p50": q(cum_h[h], 0.5),
                                           "p97_5": q(cum_h[h], 0.975)} for h in horizons}
    res["regle_pf40"] = {"fausse_alerte_%": {str(h): 100.0 * v / a.sims for h, v in pf40_ref.items()},
                         "detection_si_avantage_disparu_%": {str(h): 100.0 * v / a.sims for h, v in pf40_0.items()}}
    # franchissement de la bande ponctuelle a 95 % (verifiee apres chaque trade a partir du 20e)
    hb = 250
    sims_b = max(1000, a.sims // 5)
    bas = [b[0] for b in bandes_cumul(tir, hb, sims_b)]

    def cumul(path):
        c, out = 0.0, []
        for r in path:
            c += r
            out.append(c)
        return out

    fa = {60: 0, 120: 0, 250: 0}
    de = {60: 0, 120: 0, 250: 0}
    for _ in range(sims_b):
        i = premier_franchissement(cumul(tir.tirer(hb)), bas, dessous=True)
        i0 = premier_franchissement(cumul(tir0.tirer(hb)), bas, dessous=True)
        for h in fa:
            fa[h] += (i is not None and i <= h)
            de[h] += (i0 is not None and i0 <= h)
    res["regle_esperance"] = {"sims": sims_b,
                              "fausse_alerte_%": {str(h): 100.0 * v / sims_b for h, v in fa.items()},
                              "detection_si_avantage_disparu_%": {str(h): 100.0 * v / sims_b for h, v in de.items()}}
    # drawdown au-dela du p99 de son propre horizon, verifie apres chaque trade (comme dans suivi)
    res["regle_drawdown"] = regle_dd_calibration(tir, tir0, sims_b)
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    imprimer_calibration(res)
    return 0


def regle_dd_calibration(tir, tir0, sims):
    """Fausse alerte et detection de la regle 'drawdown > p99 a horizon egal, verifie apres chaque trade a partir
    du 20e', au risque 0,5 % (le drawdown est presque proportionnel au risque : la regle l'est aussi). La table des
    p99 vient d'une simulation, les taux de chemins tires ensuite."""
    risque = 0.5
    hb = 250
    table = table_dd(tir, hb, risque, max(2000, sims))
    fa = {60: 0, 120: 0, 250: 0}
    de = {60: 0, 120: 0, 250: 0}
    for _ in range(sims):
        # meme calcul que la regle 2 de suivi (dd_courant_r)
        i = premier_franchissement(dd_courant_r(tir.tirer(hb), risque), table, dessous=False)
        i0 = premier_franchissement(dd_courant_r(tir0.tirer(hb), risque), table, dessous=False)
        for h in fa:
            fa[h] += (i is not None and i <= h)
            de[h] += (i0 is not None and i0 <= h)
    return {"risque_%": risque, "verifie": f"apres chaque trade a partir du {MIN_ESP}e", "sims": sims,
            "p99_par_horizon_%": {str(h): table[h - 1] for h in (20, 60, 120, 250)},
            "fausse_alerte_%": {str(h): 100.0 * v / sims for h, v in fa.items()},
            "detection_si_avantage_disparu_%": {str(h): 100.0 * v / sims for h, v in de.items()}}


def imprimer_calibration(res):
    r = res["reference"]
    b = res["bootstrap"]
    print(f"Reference : {r['fichier']} [{r['debut']} ; {r['fin']}[  {r['trades']} trades, esperance "
          f"{r['esperance_R']:+.4f} R, PF {r['pf_R']:.3f}, cout moyen {r['cout_moyen_R']:.4f} R")
    print("Rapport de variance des sommes de R (1 = trades independants) : "
          + "  ".join(f"{k} trades {v:.2f}" for k, v in r["rapport_variance"].items()))
    print(f"Simulations : {res['sims']} (graine {res['graine']}), bootstrap {b['methode']}"
          + (f", blocs de {b['bloc']} trades" if b["bloc"] > 1 else ""))
    print("\nProfils (interets composes)")
    for lig in res["profils"].values():
        print(f"  risque {lig['risque_%']} % / arret a {lig['arret_dd_%']} % de drawdown")
        for h, v in lig.items():
            if not h.startswith("h"):
                continue
            print(f"    {h[1:]:>5} trades : DD p50 {v['dd_p50_%']:.2f} %  p95 {v['dd_p95_%']:.2f} %  p99 {v['dd_p99_%']:.2f} %"
                  f"  P(DD >= arret) {v['proba_dd_ge_arret_%']:.2f} %  rendement p05 {v['rendement_p05_%']:+.2f} %"
                  f"  p50 {v['rendement_p50_%']:+.2f} %  p95 {v['rendement_p95_%']:+.2f} %  P(perte) {v['proba_perte_%']:.1f} %")
    print("\nEsperance cumulee (somme des R) : bande a 95 %")
    for h, v in res["esperance_cumulee_R"].items():
        print(f"  {h:>5} trades : p2,5 {v['p2_5']:+.2f}  p50 {v['p50']:+.2f}  p97,5 {v['p97_5']:+.2f}")
    p99 = res["regle_drawdown"]["p99_par_horizon_%"]
    print("\nregle_drawdown : p99 du drawdown maximal au risque 0,5 % apres "
          + "  ".join(f"{h} trades {v:.2f} %" for h, v in p99.items()))
    for nom in ("regle_pf40", "regle_esperance", "regle_drawdown"):
        v = res[nom]
        fa = "  ".join(f"{h} trades {x:.1f} %" for h, x in v["fausse_alerte_%"].items())
        de = "  ".join(f"{h} trades {x:.1f} %" for h, x in v["detection_si_avantage_disparu_%"].items())
        print(f"\n{nom} : fausse alerte (reference) {fa}\n{' ' * len(nom)}   detection (avantage disparu) {de}")


# ------------------------------------------------------------------ suivi
def suivi(a):
    trades, rejets = lire_export(a.trades)
    ref, _ = lire_reference(a.reference, a.debut, a.fin)
    rnd = random.Random(a.graine)
    tir = Tireur(ref, a.bloc, rnd)
    alertes, anomalies, notes = [], [], []
    n = len(trades)
    print(f"Export : {a.trades}  ({n} trades)")
    if rejets:
        anomalies.append(f"{rejets} ligne(s) illisible(s) dans l'export (fichier en cours d'ecriture ou abime ?)")
    if n == 0:
        print("Aucun trade clos : rien a evaluer.")
        for m in anomalies:
            print("  ANOMALIE :", m)
        return 2 if anomalies else 0
    R = [t["R"] for t in trades if t["R"] is not None]
    sans_risque = n - len(R)
    if sans_risque:
        msg = f"{sans_risque} trade(s) sur {n} sans risque initial connu (risk_money) : exclus des calculs en R"
        if sans_risque > PART_SANS_RISQUE_MAX * n:
            anomalies.append(msg + f" (plus de {PART_SANS_RISQUE_MAX:.0%} : regles en R peu fiables)")
        else:
            notes.append(msg)
    pnls = [t["pnl"] for t in trades]
    jours = max((trades[-1]["t"] - trades[0]["t"]).days, 1)
    gains = [x for x in R if x > 0]
    pertes = [x for x in R if x < 0]
    print(f"Periode : {trades[0]['t']:%Y-%m-%d} -> {trades[-1]['t']:%Y-%m-%d} ({jours} jours)")
    print(f"Taux de reussite {100.0 * len(gains) / max(len(R), 1):.1f} %  gain moyen {st.mean(gains) if gains else 0:+.3f} R  "
          f"perte moyenne {st.mean(pertes) if pertes else 0:+.3f} R  PF {pf(pnls):.3f}  esperance "
          f"{st.mean(R) if R else 0:+.4f} R  somme {sum(R):+.2f} R  resultat {sum(pnls):+.2f}")
    sorties = {}
    for t in trades:
        sorties[t["sortie"] or "?"] = sorties.get(t["sortie"] or "?", 0) + 1
    print("Sorties : " + ", ".join(f"{k} {v}" for k, v in sorted(sorties.items())))
    incub = n >= 50 and jours >= 90
    print(f"Incubation minimale (>= 50 trades et >= 3 mois) : {'atteinte' if incub else 'pas encore'}")
    print(f"Simulations : {a.sims}, bootstrap {'par blocs de %d trades' % tir.bloc if tir.bloc > 1 else 'independant'}")

    # 0. heure d'entree (controle de l'horloge : une entree hors de l'heure prevue fausse tout le reste)
    if a.entree_attendue != "non":
        avec = [t for t in trades if t["ouv"] is not None]
        if not avec:
            notes.append("heure d'entree non controlee : export sans open_time")
        else:
            ecarts = entrees_hors_heure(avec, a.entree_attendue, a.serveur_utc_hiver, a.serveur_dst)
            prevue = "13:45 (14:00 avant le 01/07/2016)" if a.entree_attendue == "auto" else a.entree_attendue
            if ecarts:
                ex = " ; ".join(f"{o:%Y.%m.%d %H:%M:%S} serveur = {fr:%H:%M:%S} Francfort" for o, fr in ecarts[:3])
                anomalies.append(f"{len(ecarts)} entree(s) sur {len(avec)} hors de l'heure prevue ({prevue} a Francfort, "
                                 f"2 minutes de tolerance) : {ex} ; verifier l'horloge (InpServerUtcWinter, InpServerDst ; "
                                 f"ici --serveur-utc-hiver {a.serveur_utc_hiver} --serveur-dst {a.serveur_dst}) et les "
                                 "modules actifs (--entree-attendue non si un autre module que C6 est active)")
            else:
                print(f"Heure d'entree : {len(avec)} entree(s), toutes a l'heure prevue ({prevue} a Francfort)")

    # 1. couts reels
    if a.journal:
        ouv = [t["ouv"] for t in trades if t["ouv"] is not None]
        debut = (min(ouv) if ouv else trades[0]["t"] - timedelta(hours=1)) - timedelta(seconds=MARGE_JOURNAL_S)
        fin = trades[-1]["t"] + timedelta(seconds=MARGE_JOURNAL_S)
        jr = lire_journal(a.journal, (debut, fin))
        if jr["avant"]:
            anomalies.append(f"journal : {jr['avant']} ligne(s) ENTREE/SORTIE/FERMEE anterieure(s) au premier trade de "
                             "l'export (autre periode ou autre compte ?) : ignorees ; prendre le journal et l'export "
                             "du meme compte et de la meme periode")
        if jr["sans_date"]:
            anomalies.append(f"journal : {jr['sans_date']} ligne(s) ENTREE/SORTIE/FERMEE sans date lisible : ignorees")
        if jr["apres"]:
            notes.append(f"journal : {jr['apres']} ligne(s) posterieure(s) au dernier trade clos de l'export "
                         "(position en cours ou export plus ancien que le journal) : ignorees")
        # journal coupe : l'EA ecrit une ligne ENTREE par trade ouvert ; sur la periode de l'export (lignes hors
        # periode ou sans date deja ecartees par lire_journal), il en faut au moins autant que de trades
        sans_entree = n - jr["entrees"]
        if sans_entree > 0 and jr["entrees"]:
            anomalies.append(f"journal : {sans_entree} trade(s) sur {n} sans ligne ENTREE sur la periode de l'export "
                             f"(lignes ENTREE du {jr['premiere_entree']:%Y.%m.%d} au {jr['derniere_entree']:%Y.%m.%d}, "
                             f"trades clos du {trades[0]['t']:%Y.%m.%d} au {trades[-1]['t']:%Y.%m.%d}) : journal coupe "
                             "(instance qui n'ecrit plus de lignes ?) ou incomplet ; la mesure du cout (et de l'effet "
                             f"brut) ne porte que sur une partie des trades ({jr['entrees']} entree(s) sur {n})")
        elif sans_entree > 0:
            anomalies.append(f"journal : aucune ligne ENTREE sur la periode de l'export ({n} trade(s) sans ligne "
                             "ENTREE) : journal coupe (instance qui n'ecrit plus de lignes ?) ou d'un autre compte ; "
                             "cout et effet brut non mesures")
        jambes, stops, effets = jr["jambes"], jr["stops"], jr["effets"]
        cj = {"ENTREE": [], "SORTIE": []}
        spreads = []
        for j in jambes:
            mid = (j["bid"] + j["ask"]) / 2.0
            side = 1.0 if j["sens"] == "ACHAT" else -1.0
            cj[j["ev"]].append(side * (j["px"] - mid) / mid * 1e4)
            spreads.append((j["ask"] - j["bid"]) / mid * 1e4)
        comm_bp = [c for c in (commission_pb(t, a.contrat, a.devise_compte) for t in trades) if c is not None]
        if cj["ENTREE"] and cj["SORTIE"] and comm_bp:
            cout = st.mean(cj["ENTREE"]) + st.mean(cj["SORTIE"]) + st.mean(comm_bp)
            print(f"Cout mesure par aller-retour : {cout:.3f} pb (entree {st.mean(cj['ENTREE']):.3f}, sortie "
                  f"{st.mean(cj['SORTIE']):.3f}, commission {st.mean(comm_bp):.3f}, compte en {a.devise_compte}) ; "
                  f"spread moyen a la decision {st.mean(spreads):.3f} pb ; modele de la validation : 0,57 pb ; "
                  f"seuil d'arret : {SEUIL_COUT_BP} pb")
            if cout > SEUIL_COUT_BP:
                alertes.append(f"cout reel {cout:.3f} pb > {SEUIL_COUT_BP} pb")
        else:
            notes.append("cout reel non mesurable : journal sans cotes (EA anterieur a la v2.01) ou sans sortie a "
                         "l'heure sur la periode de l'export")
        if len(effets) >= 2:
            m = st.mean(effets)
            se = st.stdev(effets) / math.sqrt(len(effets))
            print(f"Effet brut (milieu de fourchette, sens de la position, stops compris) : {m:+.3f} pb "
                  f"+/- {se:.3f} (erreur type, {len(effets)} trades) ; 2020-2025 : +0,88 pb ; holdout : +0,31 pb")
        if stops:
            gl = [(s["px"] - s["sl"]) for s in stops]   # vente : stop achat, positif = defavorable (cas de C6)
            notes.append(f"{len(stops)} sortie(s) au stop, glissement moyen {st.mean(gl) / stops[0]['sl'] * 1e4:+.3f} pb "
                         "(positif = defavorable pour une vente)")
    else:
        notes.append("pas de journal (--journal) : cout reel non mesure")

    # 2. drawdown apres chaque trade contre le p99 simule au meme nombre de trades, a la meme echelle que la
    #    simulation (table_dd) : equity composee en R au risque du profil, sans le capital ni les depots et retraits
    nr = len(R)
    dd = p99 = franch_dd = None
    if nr:
        table = table_dd(tir, max(nr, MIN_ESP), a.risque, a.sims)
        dd_c = dd_courant_r(R, a.risque)
        dd, p99 = dd_c[-1], table[nr - 1]
        franch_dd = premier_franchissement(dd_c, table, dessous=False)
        print(f"Drawdown (regle 2 : equity composee en R au risque du profil, {a.risque} % par trade, trades clos) : "
              f"{dd:.2f} % ; p99 simule apres {nr} trades : {p99:.2f} % (regle verifiee apres chaque trade a partir "
              f"du {MIN_ESP}e)")
        if franch_dd is not None:
            alertes.append(f"drawdown en R {dd_c[franch_dd - 1]:.2f} % > p99 {table[franch_dd - 1]:.2f} % "
                           f"(premier franchissement au trade {franch_dd})")
        elif nr < MIN_ESP:
            notes.append(f"regle de drawdown verifiee a partir de {MIN_ESP} trades")
    else:
        notes.append("regle de drawdown non evaluee : aucun trade avec risque initial connu")
    dd_argent = dd_courant(pnls, a.depot)[-1]
    print(f"Drawdown en argent depuis --depot {a.depot:.2f} (information seulement, hors regle 2 : faux apres un "
          f"depot ou un retrait) : {dd_argent:.2f} %")

    # 3. esperance cumulee contre la bande a 95 %
    franch_esp = None
    if len(R) >= MIN_ESP:
        bandes = bandes_cumul(tir, len(R), max(1000, a.sims // 2))
        cum, c = [], 0.0
        for r in R:
            c += r
            cum.append(c)
        franch_esp = premier_franchissement(cum, [b[0] for b in bandes], dessous=True)
        b = bandes[len(R) - 1]
        print(f"Somme des R : {c:+.2f} ; bande a 95 % apres {len(R)} trades : [{b[0]:+.2f} ; {b[2]:+.2f}] "
              f"(mediane {b[1]:+.2f})")
        if franch_esp is not None:
            alertes.append(f"esperance cumulee sous la bande a 95 % (premier franchissement au trade {franch_esp})")
    else:
        notes.append(f"bande d'esperance verifiee a partir de {MIN_ESP} trades")

    # 4. PF glissant sur 40 trades
    evals, decl = regle_pf40(R)
    if evals:
        print("PF glissant (40 trades) : " + "  ".join(f"{k}:{v:.2f}" for k, v in evals[-6:]))
        if decl is not None:
            alertes.append(f"PF sur 40 trades < {SEUIL_PF40} deux fois de suite (au trade {decl})")
    else:
        notes.append(f"PF glissant evalue a partir de {FENETRE_PF} trades")

    for m in notes:
        print("  note :", m)
    for m in anomalies:
        print("  ANOMALIE :", m)
    if alertes:
        code = 1
        verdict = "ARRETER ET ENQUETER -> " + " ; ".join(alertes)
        if anomalies:
            verdict += f" (et {len(anomalies)} anomalie(s) a examiner)"
    elif anomalies:
        code = 2
        verdict = "A EXAMINER AVANT DE CONCLURE -> " + " ; ".join(anomalies)
    else:
        code = 0
        verdict = "rien a signaler"
    print("VERDICT :", verdict)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"trades": n, "trades_avec_R": nr, "drawdown_%": dd, "p99_%": p99,
                       "drawdown_franchissement": franch_dd, "drawdown_argent_info_%": dd_argent,
                       "somme_R": sum(R), "esperance_franchissement": franch_esp, "alertes": alertes,
                       "anomalies": anomalies, "notes": notes, "incubation_atteinte": incub, "code": code,
                       "bloc": tir.bloc}, f, ensure_ascii=False, indent=2)
    return code


def analyser(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nom in ("calibrer", "suivi"):
        p = sub.add_parser(nom)
        p.add_argument("--reference", default=REF_DEFAUT, help="trades de reference (t_out, r, rw_bp, net_bp, sigma)")
        p.add_argument("--debut", default=DEBUT_DEFAUT)
        p.add_argument("--fin", default=FIN_DEFAUT)
        p.add_argument("--graine", type=int, default=42)
        p.add_argument("--bloc", type=int, default=BLOC_DEFAUT,
                       help="longueur des blocs du bootstrap, en trades (1 = tirage independant)")
        p.add_argument("--json", default=None)
    c = sub.choices["calibrer"]
    c.add_argument("--sims", type=int, default=10000)
    s = sub.choices["suivi"]
    s.add_argument("--trades", required=True, help="export de l'EA (dossier commun de MT5)")
    s.add_argument("--journal", default=None, help="journal de decisions de l'EA (meme dossier)")
    s.add_argument("--risque", type=float, required=True,
                   help="risque par trade du profil, en %% (regle 2 : equity composee en R a ce risque)")
    s.add_argument("--depot", type=float, required=True,
                   help="capital au debut du suivi : drawdown en argent, affiche pour information seulement (faux "
                        "apres un depot ou un retrait ; la regle 2 n'en depend pas)")
    s.add_argument("--contrat", type=float, default=100000.0, help="taille du contrat (EURUSD : 100 000)")
    s.add_argument("--devise-compte", type=str.upper, choices=("USD", "EUR"), default="USD",
                   help="devise du compte, pour la commission en pb (autre devise : non geree)")
    s.add_argument("--entree-attendue", type=type_entree, default="auto",
                   help="heure d'entree attendue a Francfort : auto (13:45 ; 14:00 avant le 01/07/2016), HH:MM ou non")
    s.add_argument("--serveur-utc-hiver", type=int, default=2, help="comme InpServerUtcWinter (Fusion Markets : 2)")
    s.add_argument("--serveur-dst", choices=("us", "ue", "aucune"), default="us",
                   help="comme InpServerDst (Fusion Markets : us)")
    s.add_argument("--sims", type=int, default=4000)
    a = ap.parse_args(argv)
    if a.sims < 100:
        ap.error("--sims doit valoir au moins 100")
    if a.bloc < 1:
        ap.error("--bloc doit valoir au moins 1")
    return a


def main(argv=None):
    a = analyser(argv)
    try:
        return calibrer(a) if a.cmd == "calibrer" else suivi(a)
    except ErreurEntree as e:
        print(f"ERREUR : {e}", file=sys.stderr)
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError, csv.Error) as e:
        print(f"ERREUR de lecture : {e.__class__.__name__} : {e}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
