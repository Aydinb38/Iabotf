#!/usr/bin/env python3
"""Vérification automatique de l'Expert Advisor IABot_OPR dans l'émulateur MQL5.

usage : run_opr_scenarios.py <build_dir> <m1_data_dir> [rapport.md]

Chaque scénario exécute le vrai code de l'EA (traduit depuis le .mq5) sur les données réelles de l'indice et vérifie une
liste d'assertions. Code de sortie 0 seulement si tout passe. Les données postérieures à 2023 ne sont jamais lues ici :
elles sont réservées au test final hors échantillon (voir README).
"""
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "research"))
import oprlib as L          # noqa: E402

BUILD, DATA = sys.argv[1], sys.argv[2]
REPORT = sys.argv[3] if len(sys.argv) > 3 else None
TMP = os.path.join(BUILD, "scenarios")
os.makedirs(TMP, exist_ok=True)
EMU = os.path.join(BUILD, "emu")
SYM = "US100"
CSV = os.path.join(DATA, f"{SYM}_DUKA.csv")
END = "2023-12-31"                      # jamais au-delà : la suite est réservée au test hors échantillon
BASE = ["--data", CSV, "--symbol", SYM, "--deposit", "10000", "--leverage", "20"]
P3 = ["--from", "2021-01-01", "--to", END]          # 3 ans
P1 = ["--from", "2023-01-01", "--to", END]          # 1 an
MARKS = set(range(600, 931, 30))        # 10h00 ... 15h30 New York
results = []
SCENARIOS = []


def run(name, args, exe=EMU, expect_rc=0):
    log = os.path.join(TMP, name + ".log")
    trades = os.path.join(TMP, name + "_trades.csv")
    for f in (log, trades):
        if os.path.exists(f):
            os.remove(f)
    p = subprocess.run([exe] + args + ["--log", log, "--trades", trades], capture_output=True, text=True)
    out = p.stdout + p.stderr
    if p.returncode != expect_rc:
        raise AssertionError(f"code de sortie {p.returncode} (attendu {expect_rc}) :\n{out[-2000:]}")
    logtxt = open(log, encoding="utf-8").read() if os.path.exists(log) else ""
    tr = pd.read_csv(trades) if os.path.exists(trades) and os.path.getsize(trades) > 0 else pd.DataFrame()
    if len(tr):
        tr["open_time"] = pd.to_datetime(tr["open_time"], format="%Y.%m.%d %H:%M:%S")
        tr["close_time"] = pd.to_datetime(tr["close_time"], format="%Y.%m.%d %H:%M:%S")
    return out, logtxt, tr


def summary(out):
    s = {}
    m = re.search(r"final balance\s+: ([\d.]+)", out); s["balance"] = float(m.group(1)) if m else None
    m = re.search(r"trades\s+: (\d+)", out); s["trades"] = int(m.group(1)) if m else 0
    m = re.search(r"max equity drawdown\s+: [\d.]+ \(([\d.]+)%\)", out); s["dd"] = float(m.group(1)) if m else 0
    m = re.search(r"requests / modifies / rejected : (\d+) / (\d+) / (\d+)", out)
    s["requests"], s["modifies"], s["rejected"] = map(int, m.groups()) if m else (0, 0, 0)
    s["events"] = dict(re.findall(r"(\w+)=(\d+)", re.search(r"events\s+:(.*)", out).group(1))) if "events" in out else {}
    return s


def scenario(title):
    def deco(fn):
        def wrapper():
            checks = []

            def check(cond, what):
                checks.append((bool(cond), what))
            try:
                info = fn(check) or ""
                results.append((title, all(c for c, _ in checks), checks, info))
            except Exception as e:  # noqa
                results.append((title, False, checks + [(False, f"exception : {e}")], ""))
        wrapper.__name__ = fn.__name__
        SCENARIOS.append(wrapper)
        return wrapper
    return deco


# ---------------------------------------------------------------------------------------------------------------------
# outils
# ---------------------------------------------------------------------------------------------------------------------
def ny(t):
    """Heure de New York d'une heure serveur des fichiers de données (serveur = New York + 7 h toute l'année)."""
    return t - pd.Timedelta(hours=7)


def ny_min(t):
    n = ny(t)
    return n.dt.hour * 60 + n.dt.minute


def reference_calendar(y0, y1):
    """Séances et demi-séances du NYSE. Source indépendante (exchange_calendars) si elle est installée, sinon les
    règles du moteur de recherche."""
    try:
        import exchange_calendars as xc
        cal = xc.get_calendar("XNYS", start=f"{y0}-01-01", end=f"{y1}-12-31")
        sessions = set(d.date() for d in cal.sessions)
        early = set(d.date() for d in cal.early_closes)
        return sessions, early, "exchange_calendars (XNYS)"
    except Exception:  # noqa
        closed, early = set(), set()
        for y in range(y0, y1 + 1):
            closed |= set(pd.Timestamp(d).date() for d in L.us_holidays(y))
            early |= set(pd.Timestamp(d).date() for d in L.us_early_closes(y))
        days = pd.date_range(f"{y0}-01-01", f"{y1}-12-31", freq="B")
        return set(d.date() for d in days if d.date() not in closed), early, "règles du moteur de recherche"


def ea_sessions(log):
    """Jours pour lesquels l'EA a préparé une séance, et ceux qu'il a traités en demi-séance."""
    days, half = set(), set()
    for m in re.finditer(r"IABot: séance du (\d{4})\.(\d\d)\.(\d\d) prête[^\n]*", log):
        d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date()
        days.add(d)
        if "demi-séance" in m.group(0):
            half.add(d)
    return days, half


def write_clock_variant(path, mode):
    """Réécrit le fichier M1 avec une autre horloge serveur. 'eu' : GMT+2 avec heure d'été européenne ; 'utc' : GMT+0 ;
    'tokyo' : GMT+9 sans heure d'été (la séance de Wall Street y est à cheval sur minuit)."""
    df = pd.read_csv(CSV)
    df = df[(df["time"] >= pd.Timestamp("2020-11-15").value // 10 ** 9) & (df["time"] < pd.Timestamp("2024-01-01").value // 10 ** 9)]
    wall = pd.DatetimeIndex(pd.to_datetime(df["time"].values - 7 * 3600, unit="s"))
    utc = wall.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
    keep = ~utc.isna()
    df = df[keep].copy(); utc = utc[keep]
    if mode == "eu":
        local = utc.tz_convert("Europe/Athens").tz_localize(None)
    elif mode == "tokyo":
        local = utc.tz_convert("Asia/Tokyo").tz_localize(None)
    else:
        local = utc.tz_localize(None)
    df["time"] = local.as_unit("s").asi8
    df = df.drop_duplicates("time").sort_values("time")
    df.to_csv(path, index=False, float_format="%.2f")


def to_utc(tr, mode):
    """Heures d'ouverture / clôture des trades en UTC selon l'horloge du fichier utilisé."""
    def conv(col):
        if mode == "ny7":
            w = (tr[col] - pd.Timedelta(hours=7)).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
        elif mode == "eu":
            w = tr[col].dt.tz_localize("Europe/Athens", ambiguous="NaT", nonexistent="NaT")
        elif mode == "tokyo":
            w = tr[col].dt.tz_localize("Asia/Tokyo")
        else:
            w = tr[col].dt.tz_localize("UTC")
        return w.dt.tz_convert("UTC").dt.tz_localize(None)
    return list(zip(conv("open_time"), conv("close_time"), tr["type"], tr["open"].round(2), tr["close"].round(2)))


def sig(tr):
    return list(zip(tr["open_time"], tr["close_time"], tr["type"], tr["open"].round(2), tr["close"].round(2)))


def write_synthetic(path, y0, y1, seed=7):
    """Cotations synthétiques (marche aléatoire) tous les jours de y0 à y1, de 09h25 à 16h05 New York, pour contrôler le
    calendrier et l'horloge de l'EA sur des années futures sans toucher aux données réservées."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(f"{y0}-01-01", f"{y1}-12-31", freq="D")
    mins = np.arange(565, 965)
    t = (days.values.astype("datetime64[s]").astype(np.int64)[:, None] + mins[None, :] * 60 + 7 * 3600).ravel()   # serveur = NY + 7 h
    steps = rng.normal(0.0, 1.2, len(t))
    c = 20000.0 + np.cumsum(steps)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + np.abs(rng.normal(0.0, 0.4, len(t)))
    lo = np.minimum(o, c) - np.abs(rng.normal(0.0, 0.4, len(t)))
    pd.DataFrame({"time": t, "open": o, "high": h, "low": lo, "close": c, "spread": 100}).to_csv(path, index=False, float_format="%.2f")


# ---------------------------------------------------------------------------------------------------------------------
# scénarios
# ---------------------------------------------------------------------------------------------------------------------
@scenario("1. Référence US100 2021-2023 : horaires, une position à la fois, stop de protection, taille, rien la nuit")
def s_baseline(check):
    out, log, tr = run("baseline", BASE + P3)
    s = summary(out)
    check(s["trades"] >= 500, f"nombre de trades suffisant ({s['trades']})")
    em = ny_min(tr.open_time)
    check(em.isin(MARKS).all() and (tr.open_time.dt.second == 0).all(), "chaque entrée a lieu sur un repère de 30 minutes, de 10h00 à 15h30 New York")
    srt = tr.sort_values("open_time")
    check((srt.open_time.values[1:] >= srt.close_time.values[:-1]).all(), "jamais deux positions en même temps")
    same_day = (ny(tr.open_time).dt.date == ny(tr.close_time).dt.date).all()
    xm = ny_min(tr.close_time)
    check(same_day and (xm <= 955).all(), f"aucune position gardée la nuit : tout est fermé au plus tard à 15h55 New York (max {xm.max() // 60}h{xm.max() % 60:02d})")
    check((ny(tr.open_time).dt.dayofweek < 5).all(), "aucun trade le week-end")
    check((tr.init_sl > 0).all(), "chaque position a un stop de protection dès l'ouverture")
    lines = re.findall(r"IABot: (ACHAT|VENTE) ([\d.]+) lot\(s\) @ ([\d.]+)  SL=([\d.]+)  \(exposition x([\d.]+), volatilité ([\d.]+)%/jour, risque au stop ([\d.]+)%\)", log)
    expo = np.array([float(x[4]) for x in lines]); risk = np.array([float(x[6]) for x in lines]); vol = np.array([float(x[5]) for x in lines])
    check(len(lines) == len(tr) and expo.max() <= 4.0 + 1e-9, f"exposition jamais supérieure au maximum du profil (max x{expo.max():.2f} pour x4)")
    check(risk.max() <= 2.0 * 1.06, f"risque au stop de l'ordre de la volatilité visée (max {risk.max():.2f} % pour 2 %)")
    want = np.minimum(4.0, 2.0 / vol)
    check(np.abs(expo / want - 1.0).max() < 0.03, "exposition = volatilité visée / volatilité de l'indice (à l'arrondi du lot près)")
    dist = (tr.open - tr.init_sl).abs() / tr.open * 100
    ratio = dist.values / vol
    check(abs(np.median(ratio) - 1.0) < 0.01 and np.abs(ratio - 1.0).max() < 0.08,
          f"distance du stop = 1 x volatilité journalière (médiane {np.median(ratio):.3f}, de {ratio.min():.3f} à {ratio.max():.3f} selon l'écart à l'ouverture)")
    check(not re.search(r"échec|refusé|impossible|introuvable", log), "aucun échec d'ordre dans le journal")
    return f"{s['trades']} trades, solde final {s['balance']:.0f} USD, drawdown max {s['dd']:.1f} %"


@scenario("2. Fidélité au moteur de recherche : mêmes trades, à la minute et au prix près (OPR dynamique et classique)")
def s_parity(check):
    for mode, extra in (("dynamic", []), ("classic", ["--first", "15", "--step", "5"])):
        p = subprocess.run([sys.executable, os.path.join(HERE, "opr_parity.py"), "--emu", EMU, "--data", CSV, "--symbol", SYM,
                            "--from", "2015-01-01", "--to", END, "--mode", mode] + extra, capture_output=True, text=True)
        m = re.search(r"identical\s+: (\d+)\s+\(([\d.]+) % of the research trades, ([\d.]+) % of the EA trades", p.stdout)
        check(p.returncode == 0 and m is not None, f"OPR {'dynamique' if mode == 'dynamic' else 'classique'} : "
              + (f"{m.group(1)} trades identiques ({m.group(2)} % du moteur de recherche, {m.group(3)} % de l'EA)" if m else p.stdout[-300:] + p.stderr[-300:]))


@scenario("3. Calendrier de Wall Street 2013-2023 : jours fériés, demi-séances, fermetures exceptionnelles")
def s_calendar(check):
    out, log, tr = run("calendar", BASE + ["--from", "2013-01-01", "--to", END])
    sessions, early, src = reference_calendar(2013, 2023)
    days, half = ea_sessions(log)
    check(len(days) > 2400, f"séances préparées par l'EA : {len(days)}")
    extra = sorted(d for d in days if d not in sessions)
    check(not extra, f"aucune séance un jour férié ou un week-end ({len(extra)} en trop{': ' + str(extra[:5]) if extra else ''})")
    early_in = set(d for d in early if d in days)
    check(half == early_in, f"demi-séances reconnues : {len(half)} (référence : {len(early_in)}) {sorted(half ^ early_in)[:5] if half != early_in else ''}")
    hd = tr[ny(tr.open_time).dt.date.isin(early)]
    xm = ny_min(hd.close_time) if len(hd) else pd.Series([0])
    check(len(hd) > 5 and (xm <= 775).all(), f"demi-séances : positions fermées au plus tard à 12h55 New York ({len(hd)} trades, max {int(xm.max()) // 60}h{int(xm.max()) % 60:02d})")
    special = [d for d in (datetime(2018, 12, 5).date(),) if d in days]
    check(not special, "fermeture exceptionnelle du 5 décembre 2018 (deuil national) respectée")
    return f"calendrier de référence : {src}"


@scenario("4. Calendrier et heure d'été sur 2024-2031 (cotations synthétiques) : séances exactes, ouverture à 09h30 New York")
def s_future_calendar(check):
    path = os.path.join(TMP, "synthetic.csv")
    write_synthetic(path, 2024, 2031)
    out, log, tr = run("future", ["--data", path, "--symbol", SYM, "--deposit", "10000", "--leverage", "20"])
    sessions, early, src = reference_calendar(2024, 2031)
    days, half = ea_sessions(log)
    start = datetime(2024, 3, 1).date()
    ref = set(d for d in sessions if d >= start)
    got = set(d for d in days if d >= start)
    check(len(got) > 1900 and got == ref, f"séances de l'EA = séances du NYSE ({len(got)} jours ; écarts : {sorted(got ^ ref)[:6]})")
    ref_half = set(d for d in early if d >= start)
    check(half - set(d for d in half if d < start) == ref_half, f"demi-séances identiques ({len(ref_half)} ; écarts : {sorted((half ^ ref_half))[:6]})")
    ready = re.findall(r"^(\d{4}\.\d\d\.\d\d) (\d\d:\d\d:\d\d)  IABot: séance du", log, re.M)
    check(len(ready) > 1900 and all(t == "16:30:00" for _, t in ready), "niveaux calculés à la première cotation de 09h30 New York, été comme hiver")
    check(len(tr) > 200 and ny_min(tr.open_time).isin(MARKS).all(), f"entrées sur les repères de New York toute l'année ({len(tr)} trades)")
    return f"calendrier de référence : {src}"


@scenario("5. Autres horloges de courtier (GMT+2 heure d'été européenne, GMT+0, GMT+9) : mêmes trades qu'avec New York + 7 h")
def s_clocks(check):
    _, _, trb = run("clock_base", BASE + P3)
    base = to_utc(trb, "ny7")
    acct = ["--symbol", SYM, "--deposit", "10000", "--leverage", "20"]
    for mode, sets, label in (("eu", ["--set", "InpServerGMTWinter=2", "--set", "InpServerDST=1"], "GMT+2 / heure d'été européenne"),
                              ("utc", ["--set", "InpServerGMTWinter=0", "--set", "InpServerDST=2"], "GMT+0 sans heure d'été"),
                              ("tokyo", ["--set", "InpServerGMTWinter=9", "--set", "InpServerDST=2"], "GMT+9 (séance à cheval sur minuit)")):
        path = os.path.join(TMP, f"clock_{mode}.csv")
        write_clock_variant(path, mode)
        _, _, tr = run("clock_" + mode, ["--data", path] + acct + P3 + sets)
        got = to_utc(tr, mode)
        same = len(set(base) & set(got))
        check(len(tr) > 500 and same >= 0.995 * len(base) and abs(len(got) - len(base)) <= 3,
              f"{label} : {same}/{len(base)} trades identiques en heure universelle ({len(got)} trades)")
    # limites journalières : la journée est celle de New York, même quand la séance passe minuit au serveur
    lim = ["--set", "InpMaxTradesPerDay=1", "--set", "InpRiskProfile=3", "--set", "InpMaxDailyLossPct=1.5", "--set", "InpMaxDrawdownPct=0"]
    _, logb, trb = run("clock_base_lim", BASE + P3 + lim)
    _, logt, trt = run("clock_tokyo_lim", ["--data", os.path.join(TMP, "clock_tokyo.csv")] + acct + P3 + lim
                       + ["--set", "InpServerGMTWinter=9", "--set", "InpServerDST=2"])
    base, got = to_utc(trb, "ny7"), to_utc(trt, "tokyo")
    same = len(set(base) & set(got))
    check(len(trb) > 300 and same >= 0.995 * len(base) and abs(len(got) - len(base)) <= 3,
          f"GMT+9 avec 1 trade max par jour et perte journalière max : {same}/{len(base)} trades identiques ({len(got)} trades)")
    check(logb.count("perte journalière max atteinte") == logt.count("perte journalière max atteinte") > 3,
          f"limite de perte déclenchée les mêmes jours ({logt.count('perte journalière max atteinte')})")


@scenario("6. Compte réel ou démo simulé : détection automatique du décalage GMT du serveur")
def s_live(check):
    _, _, trb = run("live_base", BASE + P3)
    out, log, tr = run("live", BASE + P3 + ["--live"])
    check(sig(tr) == sig(trb), f"mêmes trades qu'en mode testeur ({len(tr)} trades)")
    check("serveur du courtier à GMT+" in log, "décalage GMT mesuré et journalisé")
    out, log, tr = run("live_wrong", BASE + P3 + ["--live", "--set", "InpServerGMTWinter=-5"])
    check(sig(tr) == sig(trb), "un réglage manuel erroné est ignoré quand la détection automatique est active")


@scenario("7. Compte netting : comportement identique")
def s_netting(check):
    _, _, trb = run("net_base", BASE + P1)
    out, log, tr = run("netting", BASE + P1 + ["--netting"])
    check(len(tr) > 100 and sig(tr) == sig(trb), f"mêmes trades qu'en hedging ({len(tr)})")
    check("compte netting" in log, "mode netting détecté")


@scenario("8. Requotes fréquents (30 %) : nouvelles tentatives, stop toujours posé")
def s_requote(check):
    _, _, trb = run("rq_base", BASE + P1)
    out, log, tr = run("requote", BASE + P1 + ["--requote-prob", "0.3"])
    s = summary(out)
    check(s["rejected"] > 30, f"requotes simulés ({s['rejected']})")
    check(abs(len(tr) - len(trb)) <= max(3, 0.03 * len(trb)), f"trades quasi identiques ({len(tr)} contre {len(trb)})")
    check((tr.init_sl > 0).all(), "stop toujours posé malgré les requotes")
    check((ny(tr.open_time).dt.date == ny(tr.close_time).dt.date).all(), "aucune position gardée la nuit")


@scenario("9. Courtier qui ignore le stop à l'ouverture : l'EA le pose immédiatement")
def s_ignore(check):
    out, log, tr = run("ignore_sl", BASE + P1 + ["--ignore-sltp-on-open"])
    n_fix = len(re.findall(r"pose du stop", log))
    check(len(tr) > 100 and n_fix == len(tr), f"stop posé après ouverture sur chaque trade ({n_fix}/{len(tr)})")
    check((tr.init_sl > 0).all(), "toutes les positions finissent protégées")


@scenario("10. Courtier qui refuse le stop : fermeture de sécurité immédiate (jamais de position sans stop)")
def s_reject(check):
    out, log, tr = run("reject_sl", BASE + P1 + ["--ignore-sltp-on-open", "--reject-sltp"])
    n_safety = len(re.findall(r"stop impossible à poser", log))
    check(len(tr) > 50 and n_safety == len(tr), f"fermeture de sécurité déclenchée à chaque fois ({n_safety} fois pour {len(tr)} trades)")
    check((tr.close_time == tr.open_time).all(), "chaque position non protégée est fermée dans la même seconde")
    check(tr.groupby(ny(tr.open_time).dt.date).size().max() == 1 and "refusé le stop de protection" in log, "plus aucune entrée le jour même après un refus")


@scenario("11. Stops level élevé et modes de remplissage FOK / IOC / RETURN : aucune requête invalide")
def s_levels(check):
    out, log, tr = run("levels", BASE + P1 + ["--stops-level", "3000", "--freeze-level", "500"])
    s = summary(out)
    check(len(tr) > 100, f"le robot trade toujours ({len(tr)})")
    check(s["events"].get("reject_10016", "0") == "0" and s["events"].get("reject_10029", "0") == "0", "aucun rejet 'invalid stops' ni 'frozen'")
    _, _, trb = run("fill_base", BASE + P1)
    for mode in ("FOK", "IOC", "RETURN"):
        out, log, tr = run("fill_" + mode, BASE + P1 + ["--filling", mode])
        check(len(tr) > 100 and sig(tr) == sig(trb), f"mode de remplissage {mode} : mêmes trades ({len(tr)})")


@scenario("12. Limite de perte journalière : plus de trade le jour même ; coupe-circuit drawdown : arrêt, puis réarmement")
def s_protections(check):
    out, log, tr = run("daily", BASE + P3 + ["--set", "InpRiskProfile=3", "--set", "InpMaxDailyLossPct=1.5", "--set", "InpMaxDrawdownPct=0"])
    hits = [datetime.strptime(m.group(1), "%Y.%m.%d %H:%M:%S") for m in re.finditer(r"^(\S+ \S+)  IABot: perte journalière max", log, re.M)]
    check(len(hits) > 5, f"limite journalière déclenchée ({len(hits)} jour(s))")
    bad = sum(((tr.open_time > h) & (tr.open_time.dt.date == h.date())).sum() for h in hits)
    late = sum(((tr.close_time > h + timedelta(seconds=1)) & (tr.open_time <= h) & (tr.open_time.dt.date == h.date())).sum() for h in hits)
    check(bad == 0 and late == 0, "position fermée au déclenchement, aucun nouveau trade le jour même")

    state = os.path.join(TMP, "dd_state.txt")
    args = BASE + ["--set", "InpRiskProfile=3", "--set", "InpMaxDrawdownPct=8", "--set", "InpMaxDailyLossPct=0"]
    out, log, tr = run("maxdd", args + ["--from", "2021-01-01", "--stop-at", "2023-06-01 00:00", "--save-state", state])
    m = re.search(r"^(\S+ \S+)  IABot: DRAWDOWN MAX ATTEINT", log, re.M)
    check(m is not None, "coupe-circuit drawdown déclenché")
    if m:
        t = pd.Timestamp(datetime.strptime(m.group(1), "%Y.%m.%d %H:%M:%S")).value // 10 ** 9
        # arrêt programmé de l'émulateur : les trades sont dans le fichier d'état (trade ticket type ouverture clôture ...)
        st = [l.split() for l in open(state, encoding="utf-8") if l.startswith("trade ")]
        still_open = [l for l in open(state, encoding="utf-8") if l.startswith("position ")]
        check(len(st) > 0 and all(int(x[3]) <= t for x in st) and all(int(x[4]) <= t + 1 for x in st) and not still_open,
              f"position fermée à l'arrêt et plus aucun trade ensuite ({len(st)} trade(s) avant l'arrêt)")
        out2, log2, tr2 = run("maxdd_resume", args + ["--from", "2023-06-01", "--to", END, "--load-state", state])
        after = lambda x: int((x.open_time > pd.Timestamp("2023-06-01")).sum()) if len(x) else 0   # noqa: E731
        check(after(tr2) == 0 and "à l'arrêt" in log2, "l'arrêt survit au redémarrage du terminal (aucun trade ensuite)")
        out3, log3, tr3 = run("maxdd_reset", args + ["--from", "2023-06-01", "--to", END, "--load-state", state, "--set", "InpResetProtection=true"])
        check(after(tr3) > 5 and "réarmée" in log3, f"reprise après 'Réarmer le robot' ({after(tr3)} trades)")


@scenario("13. Petits capitaux : jamais d'exposition au-delà du maximum ; capital insuffisant = aucun trade")
def s_small(check):
    out, log, tr = run("small", ["--data", CSV, "--symbol", SYM, "--deposit", "300", "--leverage", "20"] + P1)
    expo = np.array([float(x) for x in re.findall(r"lot\(s\) @ [\d.]+  SL=[\d.]+  \(exposition x([\d.]+)", log)])
    check(len(tr) > 50 and expo.max() <= 4.0 + 1e-9, f"300 USD : {len(tr)} trades, exposition max x{expo.max():.2f} (<= x4)")
    out, log, tr = run("tiny", ["--data", CSV, "--symbol", SYM, "--deposit", "25", "--leverage", "20"] + P1)
    check(len(tr) == 0 and "capital trop faible" in log, "25 USD : le lot minimum dépasserait l'exposition maximale, aucun trade")
    # lot minimum 0,1 avec 500 USD : le lot minimum n'est pris que s'il reste sous 1,5 fois l'exposition visée ce jour-là
    out, log, tr = run("minlot", ["--data", CSV, "--symbol", SYM, "--deposit", "500", "--leverage", "20", "--vmin", "0.1", "--vstep", "0.1"] + P1)
    lines = re.findall(r"lot\(s\) @ [\d.]+  SL=[\d.]+  \(exposition x([\d.]+), volatilité ([\d.]+)%/jour", log)
    expo = np.array([float(a) for a, _ in lines]); vol = np.array([float(b) for _, b in lines])
    cap = np.minimum(4.0, 1.5 * np.minimum(4.0, 2.0 / vol))
    refused = log.count("capital trop faible, il faudrait")
    check(len(tr) > 20 and (expo <= cap * 1.02 + 0.01).all() and refused > 20,
          f"500 USD, lot minimum 0,1 : {len(tr)} trades, exposition jamais au-delà de 1,5 fois la cible (max x{expo.max():.2f}), {refused} signaux refusés avec le capital nécessaire indiqué")


@scenario("14. Profils de risque : exposition proportionnelle (1 % / 2 % / 3 % / 4 % par jour), plafonds respectés")
def s_profiles(check):
    med = {}
    for k, (name, cap) in enumerate((("Prudent", 2.0), ("Équilibré", 4.0), ("Dynamique", 6.0), ("Maximum", 8.0))):
        out, log, tr = run(f"profile{k}", BASE + P1 + ["--set", f"InpRiskProfile={k}", "--set", "InpMaxDailyLossPct=0", "--set", "InpMaxDrawdownPct=0"])
        expo = np.array([float(x) for x in re.findall(r"\(exposition x([\d.]+)", log)])
        med[k] = np.median(expo)
        check(len(expo) > 100 and expo.max() <= cap + 1e-9, f"{name} : exposition médiane x{med[k]:.2f}, max x{expo.max():.2f} (plafond x{cap:g})")
    check(abs(med[1] / med[0] - 2.0) < 0.1 and abs(med[2] / med[0] - 3.0) < 0.15 and abs(med[3] / med[0] - 4.0) < 0.2, "exposition proportionnelle au profil")
    out, log, tr = run("custom", BASE + P1 + ["--set", "InpVolTargetPct=1.5", "--set", "InpMaxLeverage=1.0"])
    expo = np.array([float(x) for x in re.findall(r"\(exposition x([\d.]+)", log)])
    check(len(expo) > 100 and expo.max() <= 1.0 + 1e-9 and "profil Personnalisé" in log, f"réglage personnalisé : exposition plafonnée à x1 (max x{expo.max():.2f})")


@scenario("15. Options de la stratégie : sens unique, trades max par jour, dernière entrée, sorties, lot fixe")
def s_options(check):
    _, _, tr = run("opt_long", BASE + P1 + ["--set", "InpDirection=1"])
    check(len(tr) > 50 and (tr.type == "BUY").all(), f"achats uniquement ({len(tr)})")
    _, _, tr = run("opt_short", BASE + P1 + ["--set", "InpDirection=2"])
    check(len(tr) > 30 and (tr.type == "SELL").all(), f"ventes uniquement ({len(tr)})")
    _, _, tr = run("opt_max1", BASE + P1 + ["--set", "InpMaxTradesPerDay=1"])
    check(len(tr) > 100 and tr.groupby(ny(tr.open_time).dt.date).size().max() == 1, f"un trade par jour au maximum ({len(tr)} trades)")
    _, _, tr = run("opt_last", BASE + P1 + ["--set", "InpNoEntryLastMin=120"])
    check(len(tr) > 50 and ny_min(tr.open_time).max() < 840, "pas d'entrée dans les 2 dernières heures")
    _, log, tr = run("opt_hold", BASE + P1 + ["--set", "InpExitMode=0", "--set", "InpMaxDailyLossPct=0", "--set", "InpMaxDrawdownPct=0"])
    _, early, _ = reference_calendar(2023, 2023)
    flat = np.where(ny(tr.open_time).dt.date.isin(early), 775, 955)
    xm = ny_min(tr.close_time).values
    check(len(tr) > 50 and (((xm >= flat) & (xm < flat + 5)) | (tr.exit == "SL").values).all(), "sortie 'aucune' : positions gardées jusqu'à la fin de séance (ou stop)")
    _, log, tr = run("opt_fixed", BASE + P1 + ["--set", "InpRiskMode=2", "--set", "InpFixedLot=0.25"])
    check(len(tr) > 100 and (tr.volume == 0.25).all(), "lot fixe respecté")
    _, log, tr = run("opt_nostop", BASE + P1 + ["--set", "InpStopVolMult=0"])
    check(len(tr) > 100 and (tr.init_sl == 0).all() and "aucun stop de protection" in log, "stop désactivable (avertissement journalisé)")
    _, log, tr = run("opt_classic", BASE + P1 + ["--set", "InpMode=1", "--set", "InpFirstDecisionMin=15", "--set", "InpStepMin=5"])
    n_rng = len(re.findall(r"IABot: range d'ouverture [\d.]+ - [\d.]+ \(15 minutes\)", log))
    check(len(tr) > 200 and n_rng > 240 and ny_min(tr.open_time).min() >= 585, f"OPR classique : range 09h30-09h45 calculé chaque jour ({n_rng}), entrées à partir de 09h45 ({len(tr)} trades)")


@scenario("16. Jours fermés ajoutés par l'utilisateur")
def s_extra_holidays(check):
    _, _, trb = run("hol_base", BASE + P1)
    days = sorted(set(ny(trb.open_time).dt.date))
    pick = [days[10], days[40]]
    txt = ";".join(f"{d:%Y.%m.%d}" for d in pick)
    _, log, tr = run("hol", BASE + P1 + ["--set", f"InpExtraHolidays={txt}"])
    got = set(ny(tr.open_time).dt.date)
    check(not (set(pick) & got) and len(tr) > 100, f"aucun trade les jours ajoutés ({txt})")
    _, log, tr = run("hol_bad", BASE + P1 + ["--set", "InpExtraHolidays=2023.13.45;abc"])
    check(log.count("jour fermé illisible") == 2 and len(tr) == len(trb), "dates illisibles signalées et ignorées")


@scenario("17. Algo Trading désactivé : aucun ordre, raison journalisée")
def s_algo_off(check):
    out, log, tr = run("algo_off", BASE + P1 + ["--algo-off"])
    s = summary(out)
    check(len(tr) == 0 and s["requests"] == 0, "aucun ordre envoyé")
    check("Trading automatique désactivé" in log, "raison écrite dans le journal")


@scenario("18. Paramètres invalides : initialisation refusée")
def s_invalid(check):
    for k, bad in enumerate(("InpLookbackDays=1", "InpStepMin=7", "InpBandMult=0", "InpVolTargetPct=50", "InpStopVolMult=0.01",
                             "InpFlatBeforeCloseMin=0", "InpServerGMTWinter=20", "InpMagic=0")):
        run(f"invalid{k}", BASE + P1 + ["--set", bad], expect_rc=3)
    check(True, "INIT_PARAMETERS_INCORRECT renvoyé pour 8 réglages incohérents")


@scenario("19. Redémarrage du terminal en pleine position : reprise exacte (niveaux recalculés, position gérée)")
def s_restart(check):
    outA, logA, trA = run("restartA", BASE + P1)
    mid = trA[(trA.open_time > "2023-06-01") & (trA.close_time - trA.open_time > pd.Timedelta(minutes=100))].iloc[0]
    stop = mid.open_time + timedelta(minutes=47)
    state = os.path.join(TMP, "state.txt")
    o1, _, _ = run("restartB1", BASE + ["--from", "2023-01-01", "--stop-at", f"{stop:%Y-%m-%d %H:%M}", "--save-state", state])
    m_open = re.search(r"with (\d+) open position", o1)
    check(m_open is not None and int(m_open.group(1)) == 1, "une position ouverte au moment de l'arrêt")
    outB, logB, trB = run("restartB2", BASE + ["--from", f"{stop:%Y-%m-%d %H:%M}", "--to", END, "--load-state", state])
    a = trA[trA.open_time >= mid.open_time]; b = trB[trB.open_time >= mid.open_time]
    check(sig(a) == sig(b), f"mêmes trades après le redémarrage que sans interruption ({len(b)} trades)")
    bA, bB = summary(outA)["balance"], summary(outB)["balance"]
    check(abs(bA - bB) < 0.01, f"solde final identique ({bA:.2f} contre {bB:.2f})")


@scenario("20. Spread anormal : signal mis en attente puis abandonné, aucun ordre au-delà du spread maximum")
def s_spread(check):
    out, log, tr = run("spread", BASE + P1 + ["--spread-mult", "12"])
    check(len(tr) == 0 and "Spread trop large" in log, f"aucun trade avec un spread 12 fois plus large ({log.count('Spread trop large')} signaux bloqués)")
    out, log, tr = run("spread_off", BASE + P1 + ["--spread-mult", "12", "--set", "InpMaxSpreadPct=0"])
    check(len(tr) > 100, f"filtre désactivable ({len(tr)} trades)")


@scenario("21. Autres indices (US500, US30) : le robot fonctionne sans réglage propre au symbole")
def s_other(check):
    for sym in ("US500", "US30"):
        f = os.path.join(DATA, f"{sym}_DUKA.csv")
        if not os.path.exists(f):
            check(True, f"{sym} : données absentes, scénario ignoré")
            continue
        out, log, tr = run("other_" + sym, ["--data", f, "--symbol", sym, "--deposit", "10000", "--leverage", "20"] + P1)
        expo = np.array([float(x) for x in re.findall(r"\(exposition x([\d.]+)", log)])
        check(len(tr) > 100 and expo.max() <= 4.0 + 1e-9 and ny_min(tr.open_time).isin(MARKS).all() and not re.search(r"échec|refusé", log),
              f"{sym} : {len(tr)} trades, exposition max x{expo.max():.2f}, aucun échec d'ordre")


@scenario("22. Dépôts et retraits (compte simulé) : ni gain ni perte pour les protections")
def s_flows(check):
    live = BASE + P1 + ["--live"]
    _, logb, trb = run("flow_base", live)
    times = lambda x: list(zip(x.open_time, x.close_time, x.type))      # noqa: E731
    halted = lambda lg: "DRAWDOWN MAX" in lg or "perte journalière max" in lg   # noqa: E731
    pos = trb[(trb.open_time > "2023-03-01") & (trb.close_time - trb.open_time > pd.Timedelta(minutes=120))].iloc[0]
    mid = pos.open_time + timedelta(minutes=45)                         # en pleine position
    op = f"{mid:%Y-%m-%d %H:%M}"
    for name, amount, lag, what in (("flow_out", -3000, 0, "retrait de 3 000 USD en pleine position"),
                                    ("flow_in", 5000, 0, "dépôt de 5 000 USD en pleine position"),
                                    ("flow_lag", -3000, 2, "retrait visible dans l'historique avec 30 s de retard")):
        _, log, tr = run(name, live + ["--balance-op", f"{op}={amount}", "--balance-op-lag", str(lag)])
        check(times(tr) == times(trb) and not halted(log) and f"dépôt/retrait de {amount}" in log,
              f"{what} : mêmes trades ({len(tr)}), aucune pause ni arrêt")
    # retrait pendant que le terminal est éteint, position ouverte
    state = os.path.join(TMP, "flow_state.txt")
    stop, back = mid - timedelta(minutes=15), mid + timedelta(minutes=5)
    run("flow_r1", BASE + ["--live", "--from", "2023-01-01", "--stop-at", f"{stop:%Y-%m-%d %H:%M}", "--save-state", state])
    _, log, tr = run("flow_r2", BASE + ["--live", "--from", f"{back:%Y-%m-%d %H:%M}", "--to", END, "--load-state", state,
                                        "--balance-op", f"{op}=-3000", "--balance-op-lag", "2"])
    check(times(tr) == times(trb) and not halted(log), "retrait pendant que le terminal est éteint (position ouverte) : reprise sans pause ni arrêt")
    # dépôt du week-end, daté après la dernière cotation, puis premier démarrage du robot
    wk = ["--live", "--from", "2023-03-13", "--to", "2023-06-30"]
    _, loga, tra = run("flow_wk", BASE + wk + ["--balance-op", "2023-03-12 12:00=10000", "--balance-op-ahead", "3600"])
    _, _, trc = run("flow_wk_ref", ["--data", CSV, "--symbol", SYM, "--deposit", "20000", "--leverage", "20"] + wk)
    check(len(tra) > 30 and sig(tra) == sig(trc) and (tra.volume.values == trc.volume.values).all() and not halted(loga),
          f"dépôt fait le week-end avant le premier démarrage : mêmes trades qu'un compte ouvert avec ce capital ({len(tra)})")
    # retrait exécuté dans la seconde même d'un nouveau sommet d'equity, juste après lui : les références sont datées à
    # la seconde, c'est le numéro de l'opération qui départage. Le robot est lancé le matin d'un achat gagnant (sommet =
    # capital de départ) ; la cotation du plus haut de ce trade est donc un nouveau sommet.
    first = trb[trb.open_time.dt.normalize().diff() != pd.Timedelta(0)]            # premier trade de chaque jour
    lng = first[(first.type == "BUY") & (first.profit > 0) & (first.close_time - first.open_time > pd.Timedelta(minutes=60))].iloc[0]
    d0 = lng.open_time.normalize()
    bars = pd.read_csv(CSV)
    e0, e1 = lng.open_time.value // 10 ** 9, lng.close_time.value // 10 ** 9
    w = bars[(bars["time"] > e0) & (bars["time"] < e1 - 120)]
    b = w.loc[w["high"].idxmax()]                                                  # première bougie au plus haut du trade
    top = pd.Timestamp(int(b["time"]) + (15 if abs(b["high"] - b["open"]) < abs(b["open"] - b["low"]) else 30), unit="s")
    seen = top + timedelta(seconds=15)                                             # cotation suivante : le retrait y apparaît
    span = BASE + ["--live", "--from", f"{d0:%Y-%m-%d}", "--to", f"{d0 + timedelta(days=30):%Y-%m-%d}"]
    _, _, trr = run("flow_top_ref", span)
    _, logt, trt = run("flow_top", span + ["--balance-op", f"{seen:%Y-%m-%d %H:%M:%S}=-3000", "--balance-op-ahead", "-15"])
    premise = (len(trr) > 0 and trr.iloc[0].open_time == lng.open_time and b["high"] > lng.open
               and f"{seen:%Y.%m.%d %H:%M:%S}  EMU: balance operation" in logt)
    check(premise and "dépôt/retrait de -3000" in logt and times(trt) == times(trr) and not halted(logt),
          f"retrait exécuté dans la seconde même d'un nouveau sommet du capital ({top:%Y.%m.%d %H:%M:%S}) : retranché du sommet, aucun arrêt")
    # une vraie perte arrête toujours le robot : limite journalière le jour d'un dépôt
    lim = ["--set", "InpRiskProfile=3", "--set", "InpMaxDailyLossPct=1.5", "--set", "InpMaxDrawdownPct=0"]
    _, logd, _ = run("flow_day", live + lim)
    hits = re.findall(r"^(\d{4}\.\d\d\.\d\d) (\d\d:\d\d):\d\d  IABot: perte journalière max atteinte", logd, re.M)
    check(len(hits) >= 2, f"limite journalière de 1,5 % déclenchée {len(hits)} fois sans dépôt")
    if len(hits) >= 2:
        day, hm = hits[1]
        d = day.replace(".", "-")
        _, loge, _ = run("flow_day_in", live + lim + ["--balance-op", f"{d} 12:00=5000"])
        m = re.search(rf"^{re.escape(day)} (\d\d:\d\d):\d\d  IABot: perte journalière max atteinte \(([\d.]+)%\)", loge, re.M)
        check(m is not None and m.group(1) == hm and 1.5 <= float(m.group(2)) < 2.5,
              f"dépôt de 5 000 USD le matin du {day} : la limite journalière se déclenche quand même, à la même minute ({hm})")


@scenario("23. Réarmement à usage unique : un paramètre laissé sur true ne réarme pas le robot une seconde fois")
def s_rearm(check):
    args = BASE + ["--set", "InpRiskProfile=3", "--set", "InpMaxDrawdownPct=8", "--set", "InpMaxDailyLossPct=0"]
    st = [os.path.join(TMP, f"rearm{k}.txt") for k in range(4)]
    on = ["--set", "InpResetProtection=true"]
    nsig = lambda lg: len(re.findall(r"signal (?:d'ACHAT|de VENTE)", lg))     # noqa: E731
    _, log0, _ = run("rearm0", args + ["--from", "2021-01-01", "--stop-at", "2023-06-01 00:00", "--save-state", st[0]])
    check("DRAWDOWN MAX ATTEINT" in log0, "premier arrêt drawdown")
    _, log1, _ = run("rearm1", args + on + ["--from", "2023-06-01", "--stop-at", "2023-10-10 00:00", "--load-state", st[0], "--save-state", st[1]])
    check("protection drawdown réarmée" in log1 and nsig(log1) > 5, f"réarmé une fois : le robot reprend ({nsig(log1)} entrées)")
    check("DRAWDOWN MAX ATTEINT" in log1, "second arrêt drawdown après la reprise")
    _, log2, _ = run("rearm2", args + on + ["--from", "2023-10-10", "--stop-at", "2023-10-20 00:00", "--load-state", st[1], "--save-state", st[2]])
    check("est resté sur true" in log2 and "protection drawdown réarmée" not in log2 and nsig(log2) == 0,
          "paramètre resté sur true au redémarrage : le second arrêt tient (aucune entrée)")
    _, log3, _ = run("rearm3", args + ["--from", "2023-10-20", "--stop-at", "2023-10-25 00:00", "--load-state", st[2], "--save-state", st[3]])
    check("à l'arrêt" in log3 and nsig(log3) == 0, "paramètre remis sur false : toujours à l'arrêt")
    _, log4, _ = run("rearm4", args + on + ["--from", "2023-10-25", "--to", END, "--load-state", st[3]])
    check("protection drawdown réarmée" in log4 and nsig(log4) > 5, f"puis de nouveau sur true : réarmé ({nsig(log4)} entrées)")


@scenario("24. Pannes d'exécution : réponse du serveur perdue, position visible en retard, clôture perdue")
def s_exec_faults(check):
    _, _, trb = run("exec_base", BASE + P1)
    for name, extra, what in (("exec_lost", ["--timeout-filled-every", "3"], "une réponse d'ouverture sur trois perdue (ordre exécuté quand même)"),
                              ("exec_async", ["--async-pos", "--async-close", "--async-ticks", "3", "--queued-tick"], "positions visibles avec 3 cotations de retard"),
                              ("exec_close", ["--close-timeout-filled-every", "2"], "une réponse de clôture sur deux perdue"),
                              ("exec_zero", ["--res-price-zero"], "prix d'exécution absent de la réponse")):
        out, log, tr = run(name, BASE + P1 + extra)
        s = summary(out)
        srt = tr.sort_values("open_time")
        single = (srt.open_time.values[1:] >= srt.close_time.values[:-1]).all()
        check(sig(tr) == sig(trb) and single and int(s["events"].get("open", 0)) == len(trb),
              f"{what} : mêmes trades ({len(tr)}), aucune position en double")
    _, log, _ = run("exec_lost_log", BASE + ["--from", "2023-01-01", "--to", "2023-02-28", "--timeout-filled-every", "3"])
    check("réponse du serveur perdue" in log and "ordre non renvoyé" in log, "ordre jamais renvoyé après une réponse perdue (journal)")


def write_hole(path, t0, t1):
    """Copie du fichier M1 de 2023 sans les cotations de t0 (compris) à t1 (exclu), heures serveur."""
    df = pd.read_csv(CSV)
    a, b = pd.Timestamp("2022-11-01").value // 10 ** 9, pd.Timestamp("2024-01-01").value // 10 ** 9
    df = df[(df["time"] >= a) & (df["time"] < b)]
    h0, h1 = pd.Timestamp(t0).value // 10 ** 9, pd.Timestamp(t1).value // 10 ** 9
    df[~((df["time"] >= h0) & (df["time"] < h1))].to_csv(path, index=False, float_format="%.2f")


@scenario("25. Fermeture de fin de séance empêchée : Algo Trading coupé, puis coupure des cotations")
def s_close_blocked(check):
    _, _, trb = run("blk_base", BASE + P1 + ["--live"])
    sessions, _, _ = reference_calendar(2023, 2023)
    cand = trb[(ny_min(trb.close_time) == 955) & (ny_min(trb.open_time) <= 840) & (trb.open_time > "2023-04-01")]
    cand = cand[[(d + timedelta(days=1)) in sessions for d in ny(cand.close_time).dt.date]]      # lendemain = jour de séance
    t = cand.iloc[0]
    day = t.close_time.normalize()
    off, on = day + timedelta(hours=22, minutes=50), day + timedelta(hours=23, minutes=10)
    _, log, tr = run("blk_algo", BASE + ["--live", "--from", "2023-01-01", "--to", f"{day + timedelta(days=2):%Y-%m-%d}",
                                         "--algo-off-at", f"{off:%Y-%m-%d %H:%M}", "--algo-on-at", f"{on:%Y-%m-%d %H:%M}"])
    x = tr[tr.open_time == t.open_time]
    check("IMPOSSIBLE DE FERMER" in log, "Algo Trading coupé à l'heure de la fermeture : alerte après une minute d'échecs")
    check(len(x) == 1 and x.iloc[0].close_time == on, f"position fermée dès que le trading est rétabli ({on:%H:%M})")
    # coupure des cotations de 15h45 New York au lendemain 09h40 : alerte, puis fermeture au retour des cotations
    hole = os.path.join(TMP, "hole.csv")
    h0, h1 = day + timedelta(hours=22, minutes=45), day + timedelta(days=1, hours=16, minutes=40)
    write_hole(hole, h0, h1)
    _, log, tr = run("blk_hole", ["--data", hole, "--symbol", SYM, "--deposit", "10000", "--leverage", "20", "--live", "--timer-in-gaps",
                                  "--from", "2023-01-01", "--to", f"{day + timedelta(days=3):%Y-%m-%d}"])
    x = tr[tr.open_time == t.open_time]
    check("POSITION ENCORE OUVERTE" in log, "cotations coupées avant la fermeture : alerte donnée par le minuteur, sans attendre une cotation")
    check(len(x) == 1 and (x.iloc[0].close_time == h1 or x.iloc[0].exit == "SL") and "position d'une séance précédente" in log,
          "au retour des cotations, la position de la veille est fermée aussitôt")


@scenario("26. Horloge du serveur (compte simulé) : panne passagère sans effet, heure non confirmée = aucun trade")
def s_clock_faults(check):
    live = BASE + P1 + ["--live"]
    _, logb, trb = run("clk_base", live)
    check("Wall Street ouvre aujourd'hui à 16h30 heure serveur, soit 15h30 à l'heure de cet ordinateur" in logb,
          "heure d'ouverture écrite dans le journal à l'heure du serveur et à celle de l'ordinateur (contrôle par l'utilisateur)")
    for name, extra, what in (("clk_glitch", ["--clock-glitch", "1", "--glitch-ticks", "40", "--init-disconnected"],
                               "heure du terminal fausse pendant 10 minutes après la connexion"),
                              ("clk_stale", ["--stale-first", "3600"], "première cotation vieille d'une heure"),
                              ("clk_fast", ["--pc-skew", "900"], "ordinateur en avance de 15 minutes"),
                              ("clk_slow", ["--pc-skew", "-900"], "ordinateur en retard de 15 minutes")):
        _, log, tr = run(name, live + extra)
        check(sig(tr) == sig(trb), f"{what} : mêmes trades ({len(tr)})")
    for name, extra, what in (("clk_plus1", ["--clock-glitch", "2"], "heure du terminal fausse d'une heure en permanence"),
                              ("clk_skew25", ["--pc-skew", "1500"], "ordinateur en avance de 25 minutes")):
        out, log, tr = run(name, live + extra)
        check(len(tr) == 0 and summary(out)["requests"] == 0 and "heure du serveur non confirmée" in log,
              f"{what} : aucun ordre, alerte « heure du serveur non confirmée »")


@scenario("27. Testeur : modélisation « Prix d'ouverture uniquement » refusée clairement, horloge utilisée journalisée")
def s_tester_modes(check):
    out, log, tr = run("open_prices", BASE + ["--from", "2023-01-01", "--to", "2023-02-28", "--open-prices-only"])
    check(len(tr) == 0 and "Prix d'ouverture uniquement" in log and "Bougies M1 inaccessibles" in log,
          "prix d'ouverture uniquement : aucun trade, le journal dit quelle modélisation choisir")
    _, log, _ = run("tester_clock", BASE + ["--from", "2023-01-01", "--to", "2023-01-31"])
    check("réglage manuel GMT+2 en hiver, heure d'été américaine" in log and "de 16h30 à 23h00 heure serveur" in log,
          "l'horloge utilisée par le testeur est écrite au début du journal")


@scenario("28. Exécution instrumentée (AddressSanitizer + UBSan + division par zéro) : 2013-2023, deux modes, incidents")
def s_sanitize(check):
    san = os.path.join(BUILD, "emu_san")
    for name, args in (("san_dyn", BASE + ["--from", "2013-01-01", "--to", END]),
                       ("san_classic", BASE + ["--from", "2019-01-01", "--to", END, "--set", "InpMode=1", "--set", "InpFirstDecisionMin=15", "--set", "InpStepMin=5"]),
                       ("san_live_requote", BASE + P1 + ["--live", "--requote-prob", "0.3", "--netting"]),
                       ("san_reject", BASE + P1 + ["--ignore-sltp-on-open", "--reject-sltp"]),
                       ("san_tiny", ["--data", CSV, "--symbol", SYM, "--deposit", "25", "--leverage", "20"] + P1),
                       ("san_faults", BASE + P1 + ["--live", "--async-pos", "--async-close", "--timeout-filled-every", "3",
                                                   "--balance-op", "2023-03-10 20:15=-3000", "--balance-op-lag", "2"]),
                       ("san_clock", BASE + P1 + ["--live", "--clock-glitch", "1", "--glitch-ticks", "40", "--stale-first", "3600"])):
        out, log, tr = run(name, args, exe=san)
        check("ERROR" not in out and "runtime error" not in out and "warning: invalid floating" not in out,
              f"{name} : aucune erreur mémoire / UB / division par zéro / NaN ({len(tr)} trades)")


if __name__ == "__main__":
    only = os.environ.get("ONLY")
    for sc in SCENARIOS:
        if only and only not in sc.__name__:
            continue
        sc()
    lines = ["# Vérification automatique de IABot_OPR (OPR dynamique sur indice US)", ""]
    npass = 0
    for title, ok, checks, info in results:
        npass += ok
        lines.append(f"## {'✅' if ok else '❌'} {title}")
        if info:
            lines.append(f"_{info}_")
        for c, what in checks:
            lines.append(f"- {'OK ' if c else 'ÉCHEC'} {what}")
        lines.append("")
    lines.insert(1, f"**{npass}/{len(results)} scénarios réussis**")
    text = "\n".join(lines)
    print(text)
    if REPORT and not only:
        with open(REPORT, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    sys.exit(0 if npass == len(results) else 1)
