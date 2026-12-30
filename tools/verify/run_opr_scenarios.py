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


def after_us_fall_back(utc_open):
    """True pour une entrée (heure universelle) dans les 14 jours qui suivent le retour à l'heure d'hiver américaine."""
    t = pd.Timestamp(utc_open)
    first = pd.Timestamp(t.year, 11, 1)
    sunday = first + pd.Timedelta(days=(6 - first.dayofweek) % 7)
    return sunday <= t < sunday + pd.Timedelta(days=14)


def same_outside_fall_back(base, got):
    """Sur un serveur sans heure d'été, la clôture de Wall Street recule d'une heure au serveur en novembre. Les
    cotations de ce jeu de données s'arrêtent 15 minutes après la clôture (un vrai CFD cote une heure de plus) : pendant
    deux semaines, le robot voit donc des semaines passées qui s'arrêtaient 45 minutes avant la nouvelle heure de
    clôture et, par prudence, ferme plus tôt. Retourne (trades identiques hors de ces semaines, trades hors de ces
    semaines, trades de ces semaines fermés plus tôt ou identiques, trades de ces semaines)."""
    out_b = [x for x in base if not after_us_fall_back(x[0])]
    out_g = set(x for x in got if not after_us_fall_back(x[0]))
    in_b = {(x[0], x[2]): x for x in base if after_us_fall_back(x[0])}
    in_g = {(x[0], x[2]): x for x in got if after_us_fall_back(x[0])}
    early = sum(1 for k, x in in_g.items() if k in in_b and x[1] <= in_b[k][1])
    return sum(1 for x in out_b if x in out_g), len(out_b), early, len(in_b)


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
        if mode == "eu":
            same = len(set(base) & set(got))
            check(len(tr) > 500 and same >= 0.995 * len(base) and abs(len(got) - len(base)) <= 3,
                  f"{label} : {same}/{len(base)} trades identiques en heure universelle ({len(got)} trades)")
        else:
            same, n_out, early, n_in = same_outside_fall_back(base, got)
            check(len(tr) > 500 and same >= 0.995 * n_out and abs(len(got) - len(base)) <= 3 and early >= n_in - 2,
                  f"{label} : {same}/{n_out} trades identiques en heure universelle ({len(got)} trades) ; dans les deux semaines qui suivent "
                  f"le retour à l'heure d'hiver américaine, {early}/{n_in} trades identiques ou fermés plus tôt par prudence (cotations "
                  f"du jeu de données arrêtées 15 minutes après la clôture)")
    # limites journalières : la journée est celle de New York, même quand la séance passe minuit au serveur
    lim = ["--set", "InpMaxTradesPerDay=1", "--set", "InpRiskProfile=3", "--set", "InpMaxDailyLossPct=1.5", "--set", "InpMaxDrawdownPct=0"]
    _, logb, trb = run("clock_base_lim", BASE + P3 + lim)
    _, logt, trt = run("clock_tokyo_lim", ["--data", os.path.join(TMP, "clock_tokyo.csv")] + acct + P3 + lim
                       + ["--set", "InpServerGMTWinter=9", "--set", "InpServerDST=2"])
    base, got = to_utc(trb, "ny7"), to_utc(trt, "tokyo")
    same, n_out, early, n_in = same_outside_fall_back(base, got)
    check(len(trb) > 300 and same >= 0.995 * n_out and abs(len(got) - len(base)) <= 3 and early >= n_in - 2,
          f"GMT+9 avec 1 trade max par jour et perte journalière max : {same}/{n_out} trades identiques hors des deux semaines de novembre ({len(got)} trades)")
    nb, nt = logb.count("perte journalière max atteinte"), logt.count("perte journalière max atteinte")
    check(nb > 3 and abs(nb - nt) <= 6,
          f"limite de perte déclenchée les mêmes jours ({nt} fois contre {nb} ; l'écart vient des fermetures avancées de novembre)")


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
    # 2 000 USD, lot minimum 0,1 : la taille est arrondie au lot le plus proche, l'exposition prise suit donc la cible du
    # jour en moyenne (arrondie au lot inférieur, elle restait 17 % en dessous)
    out, log, tr = run("lot01", ["--data", CSV, "--symbol", SYM, "--deposit", "2000", "--leverage", "20", "--vmin", "0.1", "--vstep", "0.1"] + P1)
    lines = re.findall(r"lot\(s\) @ [\d.]+  SL=[\d.]+  \(exposition x([\d.]+), volatilité ([\d.]+)%/jour", log)
    ratio = np.array([float(a) for a, _ in lines]) / np.minimum(4.0, 2.0 / np.array([float(b) for _, b in lines]))
    check(len(tr) > 150 and abs(ratio.mean() - 1.0) < 0.05 and ratio.max() < 1.36 and "capital trop faible" not in log,
          f"2 000 USD, lot minimum 0,1 : exposition prise égale à {ratio.mean():.2f} fois la cible du jour en moyenne (entre {ratio.min():.2f} et {ratio.max():.2f}), aucun signal refusé")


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
    # clôture vue avec retard par le terminal : le journal l'attribue au robot, seul un stop réellement touché est dit
    # « hors décision » (février 2021 : deux stops de protection touchés, les 23 et 26)
    _, log, tr = run("exec_async_stop", BASE + FEB21 + ["--async-pos", "--async-close", "--async-ticks", "3", "--queued-tick"])
    stops = int((tr.exit == "SL").sum())
    check(stops == 2 and log.count("position clôturée hors décision") == stops and log.count("clôture du robot confirmée") == len(tr) - stops,
          f"février 2021, positions visibles avec 3 cotations de retard : les {len(tr) - stops} clôtures du robot sont journalisées "
          f"« clôture du robot confirmée », seuls les {stops} stops touchés sont dits « hors décision »")
    # réponse de clôture perdue (ordre exécuté) alors que le terminal liste encore la position : même attribution
    _, log, tr = run("exec_close_async_stop", BASE + FEB21 + ["--close-timeout-filled-every", "2", "--async-close", "--async-ticks", "1"])
    stops = int((tr.exit == "SL").sum())
    check(stops == 2 and "retcode=10036" in log and log.count("position clôturée hors décision") == stops
          and log.count("clôture du robot confirmée") == len(tr) - stops,
          f"février 2021, une réponse de clôture sur deux perdue (ordre exécuté), liste en retard d'une cotation : les {len(tr) - stops} "
          f"clôtures du robot sont journalisées « clôture du robot confirmée », seuls les {stops} stops touchés sont dits « hors décision »")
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
    gap = ["--data", hole, "--symbol", SYM, "--deposit", "10000", "--leverage", "20", "--live", "--timer-in-gaps",
           "--from", "2023-01-01", "--to", f"{day + timedelta(days=3):%Y-%m-%d}"]
    _, log, tr = run("blk_hole", gap)
    x = tr[tr.open_time == t.open_time]
    flat = day + timedelta(hours=22, minutes=55)                        # 15h55 New York

    def on_time(lg):
        a = re.findall(r"^(\d{4})\.(\d\d)\.(\d\d) (\d\d:\d\d:\d\d)  ALERT: IABot: POSITION ENCORE OUVERTE", lg, re.M)
        return len(a) == 1 and timedelta(minutes=2) <= pd.Timestamp("-".join(a[0][:3]) + " " + a[0][3]) - flat <= timedelta(minutes=2, seconds=30)
    check(on_time(log), "cotations coupées avant la fermeture : alerte donnée par le minuteur 2 minutes après l'heure de fermeture, sans attendre une cotation")
    for skew, what in (("900", "en avance"), ("-900", "en retard")):
        _, lg, _ = run("blk_hole" + skew, gap + ["--pc-skew", skew])
        check(on_time(lg), f"même coupure, ordinateur {what} de 15 minutes : alerte à la même heure")
    check(len(x) == 1 and (x.iloc[0].close_time == h1 or x.iloc[0].exit == "SL") and "position d'une séance précédente" in log,
          "au retour des cotations, la position de la veille est fermée aussitôt")


@scenario("26. Horloge du serveur (compte simulé) : panne passagère sans effet, heure non confirmée = aucun trade")
def s_clock_faults(check):
    live = BASE + P1 + ["--live"]
    _, logb, trb = run("clk_base", live)
    check("Wall Street ouvre aujourd'hui à 16h30 heure serveur (09h30 à New York, 15h30 à Paris)" in logb
          and "quand il est 15h30 à Paris, l'horloge de cet ordinateur doit afficher 15h30" in logb,
          "contrôle de l'heure écrit dans le journal : ordinateur à l'heure de Paris, son horloge doit afficher 15h30 à l'ouverture")
    _, logz, trz = run("clk_vps", live + ["--pc-zone", "0"])
    check(sig(trz) == sig(trb) and "quand il est 15h30 à Paris, l'horloge de cet ordinateur doit afficher 14h30" in logz,
          "VPS réglé sur l'heure universelle : mêmes trades, le contrôle annonce 14h30 à son horloge (pas de fausse erreur)")
    short = BASE + ["--live", "--from", "2023-01-03", "--to", "2023-01-06"]
    _, logw, _ = run("clk_zone", short + ["--pc-tz", "-8"])
    m = re.search(r"quand il est 15h30 à Paris, l'horloge de cet ordinateur doit afficher (\d\dh\d\d)", logw)
    check(m is not None and m.group(1) != "15h30",
          f"fuseau horaire de Windows faux (horloge à l'heure de Paris) : le contrôle annonce {m.group(1) if m else '?'}, l'utilisateur voit l'erreur")
    _, logm, _ = run("clk_march", BASE + ["--live", "--from", "2023-03-14", "--to", "2023-03-17"])
    check("(09h30 à New York, 14h30 à Paris)" in logm and "quand il est 14h30 à Paris, l'horloge de cet ordinateur doit afficher 14h30" in logm,
          "semaines où les États-Unis changent d'heure avant l'Europe : le contrôle annonce 14h30 à Paris")
    # décalage GMT réglé à la main : l'horloge de l'ordinateur ne sert plus à situer les séances, le contrôle porte sur
    # l'heure du serveur et renvoie au réglage (ici 3 saisi pour un serveur à GMT+2 : 17h30 annoncé, le serveur affichera 16h30)
    srv = "quand il est 15h30 à Paris, l'heure du serveur (celle de la fenêtre « Observation du marché » de MetaTrader) doit être "
    _, logh, _ = run("clk_manual", short + ["--set", "InpAutoGMT=false", "--set", "InpServerGMTWinter=3"])
    check("Wall Street ouvre aujourd'hui à 17h30 heure serveur (09h30 à New York, 15h30 à Paris)" in logh and srv + "17h30. Sinon, le réglage" in logh
          and "corrigez ce réglage" in logh and "l'horloge de cet ordinateur doit afficher" not in logh and "dans Windows" not in logh,
          "décalage GMT réglé à la main et faux d'une heure : le contrôle annonce 17h30 à l'heure du serveur (qui affichera 16h30) et renvoie au réglage, pas à Windows")
    _, logh, _ = run("clk_manual_ok", short + ["--set", "InpAutoGMT=false", "--pc-tz", "-8"])
    check(srv + "16h30" in logh and "l'horloge de cet ordinateur doit afficher" not in logh,
          "décalage GMT réglé à la main et juste, fuseau horaire de Windows faux : le contrôle annonce 16h30 à l'heure du serveur (pas de fausse erreur)")
    for name, extra, what in (("clk_glitch", ["--clock-glitch", "1", "--glitch-ticks", "40", "--init-disconnected"],
                               "heure du terminal fausse pendant 10 minutes après la connexion"),
                              ("clk_stale", ["--stale-first", "3600"], "première cotation vieille d'une heure"),
                              ("clk_fast3", ["--pc-skew", "180", "--timer-in-gaps"], "ordinateur en avance de 3 minutes"),
                              ("clk_fast", ["--pc-skew", "900"], "ordinateur en avance de 15 minutes"),
                              ("clk_slow", ["--pc-skew", "-900"], "ordinateur en retard de 15 minutes")):
        _, log, tr = run(name, live + extra)
        check(sig(tr) == sig(trb) and "POSITION ENCORE OUVERTE" not in log,
              f"{what} : mêmes trades ({len(tr)}), aucune fausse alerte de fin de séance")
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


Q1 = ["--from", "2023-01-01", "--to", "2023-04-01"]
NO_AUTO_DST = ["--set", "InpAutoDST=false"]
FEB21 = ["--from", "2021-02-01", "--to", "2021-03-06"]          # deux stops de protection touchés (23 et 26 février)


@scenario("28. Redémarrage avec une horloge d'ordinateur fausse : la position en cours reste surveillée")
def s_restart_clock(check):
    _, _, trb = run("rc_base", BASE + ["--live"] + Q1)
    t = trb[(ny_min(trb.close_time) == 955) & (ny_min(trb.open_time) <= 840)].iloc[0]       # gardée jusqu'à la fermeture
    stop = t.open_time + timedelta(minutes=10)
    state = os.path.join(TMP, "rc_state.txt")
    run("rc_1", BASE + ["--live", "--from", "2023-01-01", "--stop-at", f"{stop:%Y-%m-%d %H:%M}", "--save-state", state])
    st = open(state, encoding="utf-8").read()
    check(re.search(r"^gv \S+_winter 11007200$", st, re.M) is not None,
          "décalage GMT confirmé du serveur mémorisé d'un lancement à l'autre (GMT+2 en hiver, règle américaine)")
    again = BASE + ["--live", "--from", f"{stop:%Y-%m-%d %H:%M}", "--to", f"{t.close_time.normalize() + timedelta(days=7):%Y-%m-%d}",
                    "--pc-skew", "1500", "--timer-in-gaps"]
    _, log, tr = run("rc_2", again + ["--load-state", state])
    x = tr[tr.open_time == t.open_time]
    check(len(x) == 1 and x.iloc[0].close_time == t.close_time and "heure du serveur non confirmée" in log,
          f"redémarrage en pleine position, ordinateur en avance de 25 minutes : position fermée à l'heure normale ({t.close_time:%d/%m %H:%M})")
    check((tr.open_time > stop).sum() == 0 and "POSITION ENCORE OUVERTE" not in log,
          "aucune nouvelle entrée tant que l'heure du serveur n'est pas confirmée, aucune fausse alerte")
    # même redémarrage sans décalage mémorisé (heure jamais confirmée auparavant) : la position n'est pas suivie, l'utilisateur est prévenu
    blind = os.path.join(TMP, "rc_blind.txt")
    with open(blind, "w", encoding="utf-8") as f:
        f.write("".join(line for line in st.splitlines(True) if "_winter " not in line))
    _, log, tr = run("rc_3", again + ["--load-state", blind])
    check("ALERT: IABot: ATTENTION - une position est ouverte sur US100 alors que l'heure du serveur n'a jamais pu être confirmée" in log,
          "heure du serveur jamais confirmée et position ouverte : alerte « elle n'est PAS surveillée »")


@scenario("29. Règle d'heure d'été du serveur mal réglée : alerte même si le terminal est relancé chaque week-end ; réglage manuel : contrôle redemandé")
def s_dst_restart(check):
    # depuis la correction automatique de la règle d'après les cotations (scénario 37), une règle fausse n'est plus
    # laissée telle quelle : ces contrôles portent sur les alertes quand cette correction est désactivée
    path = os.path.join(TMP, "clock_eu.csv")
    if not os.path.exists(path):
        write_clock_variant(path, "eu")
    acct = ["--data", path, "--symbol", SYM, "--deposit", "10000", "--leverage", "20", "--live", "--live-gmt", "2", "--live-rule", "eu"]
    for rule, expect, what in (("0", 2, "règle américaine (correction désactivée) sur un serveur à l'heure d'été européenne : alerte « le décalage GMT d'hiver du serveur a changé » aux deux changements d'heure de mars"),
                               ("1", 0, "règle européenne (le bon réglage) : aucune alerte")):
        sets = ["--set", "InpServerDST=" + rule] + NO_AUTO_DST
        st1, st2 = os.path.join(TMP, f"dst{rule}_1.txt"), os.path.join(TMP, f"dst{rule}_2.txt")
        _, l1, _ = run(f"dst{rule}_1", acct + sets + ["--from", "2023-03-01", "--stop-at", "2023-03-11 12:00", "--save-state", st1])
        _, l2, _ = run(f"dst{rule}_2", acct + sets + ["--from", "2023-03-12 12:00", "--stop-at", "2023-03-25 12:00", "--load-state", st1, "--save-state", st2])
        _, l3, tr = run(f"dst{rule}_3", acct + sets + ["--from", "2023-03-26 12:00", "--to", "2023-04-22", "--load-state", st2])
        n = (l1 + l2 + l3).count("ALERT: IABot: ATTENTION - le décalage GMT d'hiver du serveur a changé")
        check(n == expect and len(tr) > 20, f"terminal éteint les week-ends des 11 et 25 mars, {what} ({n})")
    # robot laissé en marche tout le mois : après chaque alerte, la ligne de contrôle de l'heure est réécrite avec la
    # nouvelle mesure (l'ancienne ligne validerait l'ancien état), et l'alerte ne dit plus qu'il n'y a « rien à faire »
    month = ["--from", "2023-03-01", "--to", "2023-04-01"]
    ctl = "  IABot: Wall Street ouvre aujourd'hui à "
    days = lambda lg, mark: [ln[:10] for ln in lg.splitlines() if mark in ln]      # noqa: E731
    _, log, tra = run("dst_auto", acct + month + NO_AUTO_DST)
    check(days(log, "ALERT: IABot: ATTENTION - le décalage GMT d'hiver du serveur a changé") == ["2023.03.13", "2023.03.27"]
          and days(log, ctl) == ["2023.03.01", "2023.03.13", "2023.03.27"] and "il n'y a rien à faire" not in log
          and log.count("même si vous venez de le corriger, refaites le contrôle de l'heure") == 4,
          "robot laissé en marche, règle américaine, correction désactivée : après chacune des 2 alertes, la ligne de contrôle de l'heure est réécrite et l'alerte demande de refaire le contrôle")
    # Réglage manuel : rien ne mesure l'heure du serveur, donc pas d'alerte « le décalage a changé ». La ligne de contrôle
    # est réécrite, avec une alerte, à chaque changement d'heure : une règle fausse s'y voit (16h30 annoncé le 13 mars
    # quand il est 14h30 à Paris, alors que ce serveur affiche 15h30) ; avec la bonne règle, 15h30 est annoncé.
    srv = "l'heure du serveur (celle de la fenêtre « Observation du marché » de MetaTrader) doit être "
    _, logr, trr = run("dst_auto_ok", acct + month + ["--set", "InpServerDST=1"])
    for rule, hour, what in (("0", "16h30", "règle américaine, correction désactivée : la ligne du 13 mars annonce 16h30 au serveur, qui affiche 15h30 (l'erreur se voit)"),
                             ("1", "15h30", "règle européenne (le bon réglage) : la ligne du 13 mars annonce 15h30, mêmes trades qu'en détection automatique")):
        _, log, tr = run("dst_manual" + rule, acct + month + ["--set", "InpAutoGMT=false", "--set", "InpServerDST=" + rule] + NO_AUTO_DST)
        again = [ln for ln in log.splitlines() if "ALERT: IABot: Wall Street ouvre aujourd'hui à " in ln]
        check("le décalage GMT d'hiver du serveur a changé" not in log and days(log, ctl) == ["2023.03.01", "2023.03.13", "2023.03.27"]
              and [ln[:10] for ln in again] == ["2023.03.13", "2023.03.27"]
              and "quand il est 14h30 à Paris, " + srv + hour + ". Sinon" in again[0] and "seul ce contrôle révèle un réglage faux" in again[0]
              and (rule == "0" or (len(trr) > 20 and sig(tr) == sig(trr))),
              f"réglage manuel, {what} ; contrôle redemandé par une alerte les 13 et 27 mars")
    # même réglage manuel, terminal éteint le week-end du changement d'heure : l'heure annoncée par la dernière ligne
    # est mémorisée, l'alerte vient donc au lancement suivant ; à un premier lancement, la ligne est écrite sans alerte
    st = os.path.join(TMP, "dstm_1.txt")
    manual = acct + ["--set", "InpAutoGMT=false"] + NO_AUTO_DST
    run("dstm_1", manual + ["--from", "2023-03-01", "--stop-at", "2023-03-11 12:00", "--save-state", st])
    _, log, _ = run("dstm_2", manual + ["--from", "2023-03-12 12:00", "--to", "2023-03-18", "--load-state", st])
    _, log0, _ = run("dstm_3", manual + ["--from", "2023-03-12 12:00", "--to", "2023-03-18"])
    check(re.search(r"^gv \S+_clk \d+$", open(st, encoding="utf-8").read(), re.M) is not None
          and days(log, "ALERT: IABot: Wall Street ouvre aujourd'hui à ") == ["2023.03.13"]
          and "ALERT: IABot: Wall Street" not in log0 and days(log0, ctl) == ["2023.03.13"],
          "réglage manuel, terminal éteint le week-end du 11 mars : l'alerte de contrôle vient au lancement suivant (dernière heure annoncée mémorisée) ; premier lancement : ligne écrite sans alerte")
    # terminal éteint pendant toute la semaine qui sépare les deux changements d'heure de l'automne (Europe le 29 octobre,
    # États-Unis le 5 novembre) : les heures annoncées sont redevenues celles de l'été, mais la saison a changé, et un
    # réglage juste en été peut être faux en hiver. L'alerte de contrôle vient quand même au lancement suivant ;
    # terminal laissé en marche : une alerte par changement d'heure, pas une de plus
    st = os.path.join(TMP, "dstw_1.txt")
    alert = "ALERT: IABot: Wall Street ouvre aujourd'hui à "
    _, l1, _ = run("dstw_1", manual + ["--from", "2023-10-20", "--stop-at", "2023-10-28 12:00", "--save-state", st])
    _, l2, _ = run("dstw_2", manual + ["--from", "2023-11-05 12:00", "--to", "2023-11-11", "--load-state", st])
    _, lon, _ = run("dstw_on", manual + ["--from", "2023-10-20", "--to", "2023-11-11"])
    same = [ln[21:] for ln in (l1 + "\n" + l2).splitlines() if ctl in ln]
    check(len(same) == 2 and same[0] == same[1] and alert not in l1 and days(l2, alert) == ["2023.11.06"]
          and days(lon, alert) == ["2023.10.30", "2023.11.06"],
          "réglage manuel, terminal éteint du 28 octobre au 5 novembre (les deux changements d'heure de l'automne) : la ligne annonce les "
          "mêmes heures qu'avant l'arrêt, l'alerte de contrôle vient quand même au lancement suivant ; terminal laissé en marche : "
          "alertes les 30 octobre et 6 novembre seulement")


@scenario("30. Compte netting : liste des positions en retard, réponse de clôture perdue - jamais de position inverse")
def s_netting_faults(check):
    net = BASE + ["--live", "--netting"] + Q1
    _, _, trb = run("nf_base", net)
    seen = []
    # serveur netting qui ne tient pas compte du numéro de position : un ordre de clôture de trop ouvre une position inverse
    for name, extra, what in (("nf_late", ["--async-close", "--async-ticks", "3"], "position clôturée encore listée pendant 3 cotations"),
                              ("nf_lost", ["--close-timeout-filled-every", "5", "--async-close", "--async-ticks", "1"],
                               "une réponse de clôture sur cinq perdue (ordre exécuté), liste en retard d'une cotation"),
                              ("nf_queued", ["--close-timeout-filled-every", "5", "--async-close", "--async-ticks", "1", "--queued-tick"],
                               "même panne, cotation arrivée pendant l'envoi de l'ordre"),
                              ("nf_worst", ["--close-timeout-filled-every", "2", "--async-close", "--async-ticks", "3", "--queued-tick"],
                               "une réponse sur deux perdue, liste en retard de 3 cotations")):
        out, log, tr = run(name, net + ["--netting-ignore-position"] + extra)
        seen.append((log, tr))
        check(len(trb) > 40 and sig(tr) == sig(trb) and "stop impossible" not in log and "IMPOSSIBLE DE FERMER" not in log,
              f"{what} : mêmes trades ({len(tr)}), aucune position inverse")
    _, log, tr = run("nf_strict", net + ["--close-timeout-filled-every", "2", "--async-close", "--async-ticks", "3", "--queued-tick"])
    seen.append((log, tr))
    check(sig(tr) == sig(trb), "mêmes pannes sur un serveur netting qui refuse un numéro de position périmé : mêmes trades")
    # aucun stop n'est touché sur cette période : dans ces 5 exécutions, chaque position disparaît parce que l'ordre du
    # robot a été exécuté, y compris quand sa réponse s'est perdue ; le journal ne doit jamais l'attribuer à un stop
    check(all(int((t.exit == "SL").sum()) == 0 and lg.count("position clôturée hors décision") == 0
              and lg.count("clôture du robot confirmée") == len(t) for lg, t in seen)
          and sum(lg.count("réponse du serveur perdue") for lg, t in seen) > 40,
          f"ces 5 exécutions, aucun stop touché : les {sum(len(t) for lg, t in seen)} clôtures sont journalisées « clôture du robot confirmée », "
          "aucune « hors décision (stop de protection ou intervention manuelle) », même après une réponse perdue")
    # ordre de clôture réellement perdu (non exécuté) : il est renvoyé quelques secondes plus tard, la position ne reste pas ouverte
    _, log, tr = run("nf_really_lost", net + ["--netting-ignore-position", "--close-timeout-lost-every", "2"])
    late = (tr.close_time.values - trb.close_time.values) / np.timedelta64(1, "s") if len(tr) == len(trb) else np.array([9e9])
    check(len(tr) == len(trb) and (tr.open_time.values == trb.open_time.values).all() and late.min() >= 0 and 0 < late.max() <= 30
          and "ordre non renvoyé (compte netting)" in log and "IMPOSSIBLE DE FERMER" not in log,
          f"un ordre de clôture sur deux réellement perdu : renvoyé à la cotation suivante (retard maximal {late.max():.0f} s), aucune position gardée")
    # ordre de clôture accepté par le serveur (réponse DONE, sans numéro de transaction) puis jamais exécuté : une réponse
    # DONE ne prouve pas l'exécution, l'ordre doit être renvoyé
    out, log, tr = run("nf_ack_unfilled", net + ["--netting-ignore-position", "--close-ack-unfilled-every", "3"])
    late = (tr.close_time.values - trb.close_time.values) / np.timedelta64(1, "s") if len(tr) == len(trb) else np.array([9e9])
    check("close_ack_unfilled=" in out and len(tr) == len(trb) and (tr.open_time.values == trb.open_time.values).all()
          and late.min() >= 0 and 0 < late.max() <= 30 and "IMPOSSIBLE DE FERMER" not in log,
          f"un ordre de clôture sur trois accepté (réponse DONE sans transaction) puis jamais exécuté : renvoyé à la cotation suivante (retard maximal {late.max():.0f} s), aucune position gardée")
    # même réponse, mais l'ordre attend chez le courtier et n'est exécuté que 3 cotations plus tard : tant qu'il est
    # actif, aucun second ordre ne part (il ouvrirait une position inverse)
    out, log, tr = run("nf_ack_late", net + ["--netting-ignore-position", "--close-ack-late-every", "3", "--close-ack-late-ticks", "3"])
    late = (tr.close_time.values - trb.close_time.values) / np.timedelta64(1, "s") if len(tr) == len(trb) else np.array([9e9])
    check("working_order_filled=" in out and len(tr) == len(trb) and (tr.open_time.values == trb.open_time.values).all()
          and late.min() >= 0 and 30 <= late.max() <= 120 and "IMPOSSIBLE DE FERMER" not in log,
          f"un ordre de clôture sur trois exécuté 3 cotations plus tard (ordre encore actif chez le courtier) : aucun second ordre, aucune position inverse (retard maximal {late.max():.0f} s)")
    # tous les ordres de clôture acceptés sans transaction puis exécutés 2 cotations plus tard, sur un mois où deux stops
    # sont touchés : l'exécution de l'ordre du robot est journalisée comme telle, pas comme un stop ou une intervention
    _, log, tr = run("nf_ack_stop", BASE + ["--live", "--netting", "--netting-ignore-position", "--close-ack-late-every", "1", "--close-ack-late-ticks", "2"] + FEB21)
    stops, acks = int((tr.exit == "SL").sum()), log.count("exécution à confirmer")
    check(stops == 2 and acks == len(tr) - stops and log.count("clôture du robot confirmée") == acks and log.count("position clôturée hors décision") == stops,
          f"février 2021, chaque ordre de clôture exécuté 2 cotations après son acceptation : après « exécution à confirmer » ({acks}), "
          f"le journal écrit « clôture du robot confirmée » ({acks}) ; seuls les {stops} stops touchés sont dits « hors décision »")
    # même mois, une réponse de clôture sur deux perdue (ordre exécuté) : les vrais stops restent dits « hors décision »
    _, log, tr = run("nf_lost_stop", BASE + ["--live", "--netting", "--netting-ignore-position", "--close-timeout-filled-every", "2",
                                             "--async-close", "--async-ticks", "1"] + FEB21)
    stops, lost = int((tr.exit == "SL").sum()), log.count("réponse du serveur perdue")
    check(stops == 2 and lost > 5 and log.count("clôture du robot confirmée") == len(tr) - stops and log.count("position clôturée hors décision") == stops,
          f"février 2021, une réponse de clôture sur deux perdue ({lost}), ordre exécuté : les {len(tr) - stops} clôtures du robot sont "
          f"journalisées « clôture du robot confirmée », seuls les {stops} stops touchés sont dits « hors décision »")


@scenario("31. Symbole du graphique ou numéro magique changé en cours de position : alerte immédiate")
def s_chart_change(check):
    span = BASE + ["--live", "--from", "2023-03-01", "--to", "2023-03-10"]
    _, logb, trb = run("cc_base", span)
    t = trb[trb.close_time - trb.open_time >= pd.Timedelta(hours=3)].iloc[0]
    at, back = t.open_time + timedelta(minutes=70), t.open_time + timedelta(minutes=80)
    lost = "ALERT: IABot: ATTENTION - le symbole du graphique ou le numéro magique vient d'être changé alors que le robot a 1 position(s) ouverte(s) sur "
    alerts = lambda lg: lg.count("ALERT:")      # noqa: E731
    _, log, tr = run("cc_symbol", span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|3|symbol=USTEC"])
    check(lost + "US100" in log and alerts(log) == 1, "autre symbole glissé sur le graphique : alerte « il ne les surveille plus »")
    _, log, tr = run("cc_magic", span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|5|InpMagic=777"])
    check(lost + "US100" in log and alerts(log) == 1, "numéro magique modifié dans les paramètres : même alerte")
    _, log, tr = run("cc_round", span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|3|symbol=USTEC", "--reinit", f"{back:%Y-%m-%d %H:%M}|3|symbol=US100"])
    check(lost + "US100" in log and alerts(log) == 1 and sig(tr) == sig(trb),
          "symbole d'origine remis 10 minutes plus tard : la position est retrouvée et suivie normalement (mêmes trades)")
    # retour 30 minutes plus tard, après une entrée prise sous le second symbole : cette position aussi est laissée derrière
    late = at + timedelta(minutes=30)
    _, log, tr = run("cc_round2", span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|3|symbol=USTEC", "--reinit", f"{late:%Y-%m-%d %H:%M}|3|symbol=US100"])
    n2 = len(tr[(tr.open_time > at) & (tr.open_time < late) & (tr.close_time > late)])
    check(n2 > 0 and log.count(lost) == 2 and log.count(lost + "US100") == 1 and log.count(lost + "USTEC") == 1,
          f"aller-retour entre deux symboles avec une entrée prise entre-temps ({n2}) : chaque position laissée derrière est signalée")
    for name, ev, what in (("cc_period", "3|", "unité de temps du graphique changée"), ("cc_param", "5|InpVerboseLog=true", "autre paramètre modifié")):
        _, log, tr = run(name, span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|{ev}"])
        check(alerts(log) == 0 and sig(tr) == sig(trb) and "EMU: chart re-init" in log, f"{what} en cours de position : aucune alerte, mêmes trades")
    _, log, _ = run("cc_bad", span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|5|InpServerGMTWinter=99"])
    check("paramètres invalides - le robot ne démarre pas (détail dans l'onglet Experts) - ATTENTION : une position est ouverte, elle n'est plus surveillée" in log,
          "paramètres refusés en cours de position : l'alerte précise que la position n'est plus surveillée")


@scenario("32. Compte identifié après le démarrage du robot (terminal pas encore connecté) : arrêt drawdown conservé")
def s_login_late(check):
    args = BASE + ["--live", "--set", "InpRiskProfile=3", "--set", "InpMaxDrawdownPct=8", "--set", "InpMaxDailyLossPct=0"]
    state = os.path.join(TMP, "login_state.txt")
    nsig = lambda lg: len(re.findall(r"signal (?:d'ACHAT|de VENTE)[^\n]*\n[^\n]*IABot: (?:ACHAT|VENTE) ", lg))     # noqa: E731
    _, log0, _ = run("login_0", args + ["--from", "2021-01-01", "--stop-at", "2021-03-01 00:00", "--save-state", state])
    check("DRAWDOWN MAX ATTEINT" in log0, "arrêt drawdown atteint, puis terminal fermé")
    _, log1, tr1 = run("login_1", args + ["--from", "2021-03-01", "--to", "2021-04-01", "--load-state", state, "--login-late"])
    check("identifié après le démarrage du robot" in log1 and "le robot est à l'arrêt" in log1 and nsig(log1) == 0
          and (tr1.open_time >= "2021-03-01").sum() == 0,
          "numéro de compte inconnu pendant le démarrage : les protections sont relues à la première cotation, le robot reste à l'arrêt")
    _, log2, _ = run("login_2", args + ["--from", "2021-03-01", "--to", "2021-04-01", "--login-late"])
    check("identifié après le démarrage du robot" in log2 and nsig(log2) > 3, f"même démarrage sans arrêt mémorisé : le robot trade normalement ({nsig(log2)} entrées)")


@scenario("33. Dépôt fait pendant l'arrêt du robot, visible dans le solde avant l'historique : compté une seule fois")
def s_flow_startup(check):
    state = os.path.join(TMP, "fs_state.txt")
    at = "2023-03-10 22:55"                                             # vendredi soir : le dépôt est daté du samedi
    run("fs_0", BASE + ["--live", "--from", "2023-01-01", "--stop-at", at, "--save-state", state])
    st = open(state, encoding="utf-8").read()
    wk = ["--live", "--to", "2023-03-15", "--balance-op-ahead", "43200"]
    dd = lambda out: float(re.findall(r"Drawdown : ([\d.]+)%", out)[-1])      # noqa: E731
    # Robot lancé pour la première fois un week-end : il démarre sur la dernière cotation du vendredi (23:14:45), le dépôt
    # du samedi est déjà dans le solde mais pas encore dans l'historique, et les cotations suivantes sont celles du lundi
    # (dans un vrai terminal, aucune cotation ne peut suivre un dépôt en portant une date antérieure à la sienne).
    last = "2023-03-10 23:14:45"
    _, _, trw = run("fs_week", BASE + ["--live", "--to", "2023-03-15", "--from", last, "--balance-op", last + "=10000"])
    for lag in ("1", "3"):
        out, log, tr = run("fs_first" + lag, BASE + wk + ["--from", last, "--balance-op", last + "=10000", "--balance-op-lag", lag])
        monday = [ln for ln in log.splitlines() if "IABot:" in ln and not ln.startswith("2023.03.10")]
        check("DRAWDOWN MAX" not in log and "perte journalière" not in log and dd(out) < 5.0
              and log.startswith("2023.03.10 23:14:45  EMU: balance operation +10000.00") and len(monday) > 0
              and monday[0].startswith("2023.03.13 01:00") and len(trw) > 0 and len(tr) == len(trw)
              and (tr.open_time.values == trw.open_time.values).all(),
              "premier démarrage un week-end, dépôt de 10 000 USD du samedi absent de l'historique au démarrage du robot"
              + (" (présent dès la première cotation du lundi) : " if lag == "1" else f" puis pendant {int(lag) - 1} cotations du lundi : ") +
              f"ni arrêt drawdown ni pause « perte journalière », mêmes {len(trw)} trades que sans retard (drawdown affiché {dd(out):.2f} %)")
    out, log, _ = run("fs_again", BASE + wk + ["--from", at, "--load-state", state, "--balance-op", at + "=12000", "--balance-op-lag", "2"])
    check("DRAWDOWN MAX" not in log and "perte journalière" not in log and dd(out) < 5.0
          and log.count("dépôt/retrait de 12000.00") + log.count("le sommet est décalé d'autant") == 1,
          f"redémarrage, dépôt de 12 000 USD absent de l'historique au démarrage du robot puis à la cotation suivante : compté une fois, ni arrêt ni pause (drawdown affiché {dd(out):.2f} %)")
    # robot en drawdown (sommet 13 000), renfloué de 4 000 USD terminal éteint : le sommet devient 17 000, le drawdown n'est pas effacé
    low, saved = os.path.join(TMP, "fs_low.txt"), os.path.join(TMP, "fs_saved.txt")
    with open(low, "w", encoding="utf-8") as f:
        f.write(re.sub(r"(_peak) [\d.]+$", r"\1 13000", st, flags=re.M))
    run("fs_refill", BASE + ["--live", "--from", at, "--stop-at", "2023-03-10 22:58", "--load-state", low, "--save-state", saved,
                             "--balance-op", at + "=4000", "--balance-op-lag", "2"])
    m = re.search(r"_peak ([\d.]+)$", open(saved, encoding="utf-8").read(), re.M)
    check(m is not None and abs(float(m.group(1)) - 17000.0) < 0.01,
          f"compte en drawdown renfloué de 4 000 USD pendant l'arrêt : sommet décalé de 13 000 à {float(m.group(1)) if m else 0:.0f}, la perte en cours reste comptée")


@scenario("34. Terminal connecté à un autre compte en cours de position : alerte dès que le robot repart")
def s_account_change(check):
    span = BASE + ["--live", "--from", "2023-03-01", "--to", "2023-03-10"]
    _, logb, trb = run("ac_base", span)
    t = trb[trb.close_time - trb.open_time >= pd.Timedelta(hours=3)].iloc[0]
    at, back = t.open_time + timedelta(minutes=70), t.open_time + timedelta(minutes=80)
    flat = t.open_time.normalize() + timedelta(hours=9)                     # le matin : aucune position n'est gardée la nuit
    gone = ("ALERT: IABot: ATTENTION - le terminal est maintenant connecté au compte 777, alors que le robot avait une position "
            "ouverte sur US100 sur le compte 5012345")
    alerts = lambda lg: lg.count("ALERT:")      # noqa: E731
    _, log, tr = run("ac_switch", span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|6|login=777"])
    check(gone in log and alerts(log) == 1, "autre compte ouvert dans le terminal pendant qu'une position est ouverte : alerte « elle n'est plus surveillée »")
    _, log, tr = run("ac_round", span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|6|login=777", "--reinit", f"{back:%Y-%m-%d %H:%M}|6|login=5012345"])
    check(gone in log and alerts(log) == 1 and sig(tr) == sig(trb),
          "retour sur le premier compte 10 minutes plus tard : la position est retrouvée et suivie normalement (mêmes trades)")
    _, log, tr = run("ac_same", span + ["--reinit", f"{at:%Y-%m-%d %H:%M}|6|"])
    check(alerts(log) == 0 and sig(tr) == sig(trb) and "changement de compte ou reconnexion au courtier" in log,
          "simple reconnexion au même compte en cours de position : aucune alerte, mêmes trades")
    _, log, tr = run("ac_flat", span + ["--reinit", f"{flat:%Y-%m-%d %H:%M}|6|login=777"])
    check(alerts(log) == 0 and "EMU: chart re-init" in log, "changement de compte sans position ouverte : aucune alerte")
    # terminal fermé en cours de position, puis relancé sur un autre compte (numéro de compte connu seulement à la première cotation)
    state = os.path.join(TMP, "ac_state.txt")
    stop = t.open_time + timedelta(minutes=10)
    run("ac_stop", BASE + ["--live", "--from", "2023-03-01", "--stop-at", f"{stop:%Y-%m-%d %H:%M}", "--save-state", state])
    st = open(state, encoding="utf-8").read()
    check(re.search(r"^gv IAB_pos_26111604_US100 5012345$", st, re.M) is not None,
          "le compte qui porte la position est mémorisé dans le terminal (variable commune à tous les comptes)")


@scenario("35. Exécution instrumentée (AddressSanitizer + UBSan + division par zéro) : 2013-2023, deux modes, incidents")
def s_sanitize(check):
    san = os.path.join(BUILD, "emu_san")
    for name, args in (("san_dyn", BASE + ["--from", "2013-01-01", "--to", END]),
                       ("san_classic", BASE + ["--from", "2019-01-01", "--to", END, "--set", "InpMode=1", "--set", "InpFirstDecisionMin=15", "--set", "InpStepMin=5"]),
                       ("san_live_requote", BASE + P1 + ["--live", "--requote-prob", "0.3", "--netting"]),
                       ("san_reject", BASE + P1 + ["--ignore-sltp-on-open", "--reject-sltp"]),
                       ("san_tiny", ["--data", CSV, "--symbol", SYM, "--deposit", "25", "--leverage", "20"] + P1),
                       ("san_faults", BASE + P1 + ["--live", "--async-pos", "--async-close", "--timeout-filled-every", "3",
                                                   "--balance-op", "2023-03-10 20:15=-3000", "--balance-op-lag", "2"]),
                       ("san_clock", BASE + P1 + ["--live", "--clock-glitch", "1", "--glitch-ticks", "40", "--stale-first", "3600"]),
                       ("san_netting", BASE + Q1 + ["--live", "--netting", "--netting-ignore-position", "--close-timeout-filled-every", "2",
                                                    "--async-close", "--async-ticks", "3", "--queued-tick", "--timer-in-gaps", "--pc-skew", "900"]),
                       ("san_reinit", BASE + ["--live", "--from", "2023-03-01", "--to", "2023-03-10", "--login-late", "--pc-zone", "0",
                                              "--reinit", "2023-03-03 18:10|3|symbol=USTEC", "--reinit", "2023-03-03 18:40|3|symbol=US100",
                                              "--balance-op", "2023-03-06 20:15=2500", "--balance-op-lag", "3"]),
                       ("san_ack", BASE + Q1 + ["--live", "--netting", "--netting-ignore-position", "--close-ack-unfilled-every", "3",
                                                "--close-ack-late-every", "2", "--close-ack-late-ticks", "3", "--queued-tick"]),
                       ("san_account", BASE + ["--live", "--from", "2023-03-01", "--to", "2023-03-10",
                                               "--reinit", "2023-03-03 18:10|6|login=777", "--reinit", "2023-03-03 18:20|6|login=5012345",
                                               "--reinit", "2023-03-07 18:10|6|login=777"])):
        out, log, tr = run(name, args, exe=san)
        check("ERROR" not in out and "runtime error" not in out and "warning: invalid floating" not in out,
              f"{name} : aucune erreur mémoire / UB / division par zéro / NaN ({len(tr)} trades)")


FRIDAY_EARLY = "1-4=00:00-24:00;5=00:00-22:55"       # le courtier s'arrête le vendredi à 22h55 heure serveur (15h55 New York)


def held_overnight(tr):
    return int((tr.open_time.dt.normalize() != tr.close_time.dt.normalize()).sum())


def last_friday_close(tr):
    f = tr[tr.open_time.dt.dayofweek == 4]
    return f.close_time.dt.strftime("%H:%M").max()


def follows_friday(day):
    """True si la séance de Wall Street qui précède ce jour est un vendredi (lundi, ou mardi après un lundi férié)."""
    d = pd.Timestamp(day).normalize() - pd.Timedelta(days=1)
    while d.dayofweek >= 5 or d in L.us_holidays(d.year):
        d -= pd.Timedelta(days=1)
    return d.dayofweek == 4


PRECAUTION = "IABot: précaution - Wall Street vient de changer d'heure à l'horloge du serveur"


@scenario("36. Courtier qui s'arrête avant la clôture de Wall Street (le vendredi) : aucune position gardée le week-end")
def s_broker_close(check):
    _, logb, trb = run("bc_base", BASE + P1)
    check("ce courtier" not in logb and held_overnight(trb) == 0 and last_friday_close(trb) == "22:55",
          "courtier qui cote jusqu'à la clôture : fermeture à 15h55 New York comme avant, aucune ligne dans le journal")
    week = lambda tr: sig(tr[tr.open_time.dt.dayofweek != 4])
    # quand les cotations du vendredi s'arrêtent à 22h55, la « clôture de la veille » du lundi est la dernière cotation du
    # vendredi (15h55 New York) : seule la séance qui suit un vendredi peut donc changer
    midweek = lambda tr: sig(tr[(tr.open_time.dt.dayofweek != 4) & ~tr.open_time.dt.normalize().map(follows_friday)])
    # cotations arrêtées le vendredi à 22h55, annoncées dans les horaires du symbole
    _, logq, trq = run("bc_quote", BASE + P1 + ["--quote-sessions", FRIDAY_EARLY])
    check(held_overnight(trq) == 0 and last_friday_close(trq) == "22:50" and "arrête les cotations de US100 à 22h55 heure serveur" in logq,
          f"cotations arrêtées le vendredi à 22h55 (horaires annoncés) : tout est fermé à 22h50, rien n'est gardé le week-end ({len(trq)} trades)")
    check(midweek(trq) == midweek(trb) and len(midweek(trq)) > 100,
          f"du mardi au jeudi, les trades sont exactement ceux du cas normal ({len(midweek(trq))} trades ; le lundi part de la dernière cotation du vendredi)")
    # mêmes cotations, horaires non annoncés par le courtier : le robot les déduit de l'historique
    _, logh, trh = run("bc_hidden", BASE + P1 + ["--quote-sessions", FRIDAY_EARLY, "--sessions-hidden"])
    check(sig(trh) == sig(trq) and "n'a plus coté US100 après 22h55 heure serveur" in logh and PRECAUTION not in logh,
          "horaires non annoncés : l'arrêt est lu dans les cotations des dernières semaines, mêmes trades")
    # négociation fermée le vendredi à 22h40 alors que les cotations continuent
    _, logt, trt = run("bc_trade", BASE + P1 + ["--trade-sessions", "1-4=00:00-24:00;5=00:00-22:40"])
    check(held_overnight(trt) == 0 and last_friday_close(trt) == "22:35" and "ferme la négociation de US100 à 22h40 heure serveur" in logt
          and "IMPOSSIBLE DE FERMER" not in logt,
          f"négociation fermée le vendredi à 22h40 : tout est fermé à 22h35, aucun ordre refusé pour marché fermé ({len(trt)} trades)")
    check(week(trt) == week(trb), "du lundi au jeudi, les trades sont exactement ceux du cas normal")
    # négociation fermée le vendredi à 22h36 : une entrée prise au repère de 22h30 serait refermée une minute plus tard
    _, _, trs = run("bc_short", BASE + P3 + ["--trade-sessions", "1-4=00:00-24:00;5=00:00-22:36"])
    fri = trs[trs.open_time.dt.dayofweek == 4]
    check(len(fri) > 100 and held_overnight(trs) == 0 and fri.open_time.dt.strftime("%H:%M").max() == "22:00",
          f"négociation fermée le vendredi à 22h36 : aucune entrée au repère de 22h30, qui serait refermée une minute plus tard ({len(fri)} trades du vendredi sur 3 ans)")
    # « pas d'entrée dans les X dernières minutes » se compte depuis la fermeture avancée, pas depuis la clôture de Wall Street
    _, _, trn = run("bc_noentry", BASE + P3 + ["--trade-sessions", "1-4=00:00-24:00;5=00:00-22:00", "--set", "InpNoEntryLastMin=60"])
    last = lambda tr: tr.open_time.dt.strftime("%H:%M").max()
    fri = trn[trn.open_time.dt.dayofweek == 4]
    check(len(fri) > 100 and last(fri) == "20:30" and last(trn[trn.open_time.dt.dayofweek != 4]) == "21:30",
          "négociation fermée le vendredi à 22h00 et « pas d'entrée dans les 60 dernières minutes » : dernière entrée du vendredi à 13h30 New York, une heure avant les autres jours")
    # Serveur à heure d'été européenne, courtier qui cote jusqu'à la clôture. Au printemps 2020, les changements d'heure
    # américain et européen sont séparés de trois semaines, pendant lesquelles Wall Street ferme une heure plus tôt au
    # serveur. Dans les deux semaines suivantes, ces journées ne doivent pas être prises pour un arrêt des cotations.
    path = os.path.join(TMP, "bc_eu.csv")
    write_dst_variant(path, "eu", start="2019-11-01", end="2020-07-01")
    acct = ["--symbol", SYM, "--deposit", "10000", "--leverage", "20", "--from", "2020-02-01", "--to", "2020-05-31"]
    _, _, trs = run("bc_spring_base", ["--data", CSV] + acct)
    _, loge, tre = run("bc_spring_eu", ["--data", path] + acct + ["--set", "InpServerDST=1"])
    same = len(set(to_utc(trs, "ny7")) & set(to_utc(tre, "eu")))
    check("ce courtier" not in loge and same == len(trs) == len(tre) and len(trs) > 50,
          f"serveur à heure d'été européenne, printemps 2020 (trois semaines d'écart entre les changements d'heure) : la fermeture n'est "
          f"jamais avancée, {same}/{len(trs)} trades identiques à ceux du serveur de référence en heure universelle")
    # Même serveur, arrêt NOUVEAU : à partir du vendredi 18 mars 2022, en pleine période d'écart, le courtier cesse de
    # coter le vendredi à 15h55 New York sans l'annoncer. Une fois la période d'écart passée, les semaines qui ont le
    # même écart avec New York qu'aujourd'hui sont celles d'avant l'arrêt : elles ne doivent pas le faire ignorer.
    # Trois vendredis suffisent pour l'apprendre (18 mars, 25 mars, 1er avril) : fermeture avancée dès le 8 avril.
    path = os.path.join(TMP, "bc_eu_new.csv")
    write_dst_variant(path, "eu", start="2021-06-01", end="2022-09-01", friday_stop="2022-03-18")
    _, logw, trw = run("bc_new_stop", ["--data", path, "--symbol", SYM, "--deposit", "10000", "--leverage", "20",
                                       "--from", "2022-01-03", "--to", "2022-06-30", "--set", "InpServerDST=1"])
    days = sorted(set(l[:10] for l in logw.split("\n") if "ce courtier n'a plus coté" in l))
    fridays = [d.strftime("%Y.%m.%d") for d in pd.date_range("2022-04-08", "2022-06-24", freq="W-FRI") if d.strftime("%m-%d") != "04-15"]
    after = trw[trw.open_time >= pd.Timestamp("2022-04-02")]
    check(days == fridays and held_overnight(after) == 0 and len(after) > 40,
          f"même serveur, arrêt nouveau du vendredi à 15h55 New York apparu pendant la période d'écart de mars 2022 : appris en trois "
          f"vendredis, fermeture avancée chaque vendredi du 8 avril à fin juin ({len(days)} séances), plus aucune position gardée le week-end")
    # Serveur sans heure d'été. Au retour à l'heure d'hiver américaine, la clôture de Wall Street passe de 22h00 à 23h00 au
    # serveur et aucune des semaines précédentes n'est comparable : rien ne distingue alors un courtier qui suit New York
    # d'un courtier qui s'arrête à heure fixe du serveur (ici les cotations cessent 15 minutes après la clôture). Par
    # prudence la fermeture est avancée, le temps que deux journées comparables existent : deux semaines.
    path = os.path.join(TMP, "bc_none.csv")
    write_dst_variant(path, "none", start="2022-07-01", end="2023-01-01")
    _, logn, trn = run("bc_nov_none", ["--data", path, "--symbol", SYM, "--deposit", "10000", "--leverage", "20",
                                       "--from", "2022-09-01", "--to", "2022-12-31", "--set", "InpServerDST=2"])
    days = sorted(set(l[:10] for l in logn.split("\n") if "ce courtier n'a plus coté" in l))
    said = sorted(set(l[:10] for l in logn.split("\n") if PRECAUTION in l))
    check(len(days) == 10 and days[0] == "2022.11.07" and days[-1] == "2022.11.18" and held_overnight(trn) == 0 and len(trn) > 40
          and said == days,
          f"serveur sans heure d'été, novembre 2022 : fermeture avancée par prudence pendant les deux semaines qui suivent le changement d'heure "
          f"américain ({len(days)} séances), jamais avant ni après, annoncée chaque fois comme une précaution, aucune position gardée la nuit")


ADOPTED = " : elle est adoptée."        # fin de la ligne du journal qui annonce une autre règle d'heure d'été


def write_dst_variant(path, rule, start="2020-01-01", end="2024-01-01", friday_stop=None):
    """Les mêmes cotations vues par un serveur GMT+2 qui suit l'heure d'été européenne ('eu') ou aucune ('none').
    friday_stop : jour à partir duquel le courtier cesse de coter le vendredi à 15h55 New York."""
    df = pd.read_csv(CSV)
    df = df[(df["time"] >= pd.Timestamp(start).value // 10 ** 9) & (df["time"] < pd.Timestamp(end).value // 10 ** 9)]
    wall = pd.DatetimeIndex(pd.to_datetime(df["time"].values - 7 * 3600, unit="s"))
    if friday_stop:
        cut = (wall.dayofweek == 4) & (wall.hour * 60 + wall.minute >= 15 * 60 + 55) & (wall >= pd.Timestamp(friday_stop))
        df = df[~cut]
        wall = wall[~cut]
    utc = wall.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
    keep = ~utc.isna()
    df = df[keep].copy(); utc = utc[keep]
    local = utc.tz_convert("Europe/Athens").tz_localize(None) if rule == "eu" else (utc + pd.Timedelta(hours=2)).tz_localize(None)
    df["time"] = local.as_unit("s").asi8
    df = df.drop_duplicates("time").sort_values("time")
    df.to_csv(path, index=False, float_format="%.2f")


@scenario("37. Testeur avec un mauvais réglage de l'heure d'été du serveur : la règle est corrigée d'après les cotations")
def s_auto_dst(check):
    acct = ["--symbol", SYM, "--deposit", "10000", "--leverage", "20"]
    switch = ADOPTED
    _, logb, _ = run("dst_base", BASE + P3)
    check(switch not in logb and "d'après les cotations des" not in logb,
          "bon réglage (2021-2023) : la règle n'est jamais changée, aucun avertissement d'horloge")
    for rule, good, label in (("eu", "1", "européenne"), ("none", "2", "aucune")):
        path = os.path.join(TMP, f"dst_{rule}.csv")
        write_dst_variant(path, rule)
        _, _, trg = run(f"dst_{rule}_good", ["--data", path] + acct + P1 + ["--set", "InpServerDST=" + good])
        # réglage par défaut (règle américaine) : faux pour ce serveur
        _, log, tr = run(f"dst_{rule}_auto", ["--data", path] + acct + P1)
        lines = [l for l in log.split("\n") if switch in l] or [""]      # deux lignes pour « aucune » : américaine -> européenne -> aucune
        check(sig(tr) == sig(trg) and len(tr) > 150 and f"à l'heure de la règle {label}" in lines[-1] and lines[0].startswith("2023.01.03 01:0")
              and lines[-1].startswith("2023.01.03 01:0"),
              f"serveur à heure d'été {label}, réglage par défaut : règle corrigée dès la première cotation, {len(tr)} trades identiques au bon réglage")
        _, logo, tro = run(f"dst_{rule}_off", ["--data", path] + acct + P1 + ["--set", "InpAutoDST=false"])
        check(switch not in logo and sig(tro) != sig(trg),
              f"serveur à heure d'été {label}, correction désactivée : le réglage est appliqué tel quel ({len(set(sig(trg)) - set(sig(tro)))} trades décalés)")
    # sans historique des semaines d'écart : la règle est apprise à la première semaine d'écart (mars 2021), en 3 séances
    path = os.path.join(TMP, "dst_eu_short.csv")
    write_dst_variant(path, "eu", start="2020-11-16")          # l'historique commence après la semaine d'écart d'octobre 2020
    _, _, trg = run("dst_learn_good", ["--data", path] + acct + ["--from", "2021-01-01", "--to", "2021-12-31", "--set", "InpServerDST=1"])
    _, log, tr = run("dst_learn_auto", ["--data", path] + acct + ["--from", "2021-01-01", "--to", "2021-12-31"])
    lines = [l for l in log.split("\n") if switch in l]
    lost = len(set(sig(trg)) - set(sig(tr)))
    check(len(lines) == 1 and lines[0].startswith("2021.03.18") and lost <= 6,
          f"historique trop court pour trancher au départ : règle corrigée le 18 mars 2021, 4e séance de la période d'écart ({lost} trades décalés sur {len(trg)})")
    # compte (décalage GMT mesuré) : les séances passées sont replacées, la mesure du jour reste la référence
    path = os.path.join(TMP, "dst_eu.csv")
    _, _, trg = run("dst_live_good", ["--data", path] + acct + P1 + ["--live", "--live-gmt", "2", "--live-rule", "eu", "--set", "InpServerDST=1"])
    _, log, tr = run("dst_live_auto", ["--data", path] + acct + P1 + ["--live", "--live-gmt", "2", "--live-rule", "eu"])
    check(sig(tr) == sig(trg) and "à l'heure de la règle européenne" in log and "le décalage GMT d'hiver du serveur a changé" not in log,
          f"compte sur un serveur à heure d'été européenne, réglage par défaut : règle corrigée, {len(tr)} trades identiques, pas de fausse alerte au changement d'heure")
    # même compte, détection automatique du décalage désactivée (réglage manuel GMT+2, règle américaine par défaut)
    _, log, tr = run("dst_live_manual", ["--data", path] + acct + P1 + ["--live", "--live-gmt", "2", "--live-rule", "eu", "--set", "InpAutoGMT=false"])
    check(sig(tr) == sig(trg) and "à l'heure de la règle européenne" in log,
          f"même compte en réglage manuel : règle corrigée d'après les cotations, {len(tr)} trades identiques au bon réglage")
    # Réglage manuel, terminal relancé plus tard : la règle adoptée est mémorisée. Au second lancement, l'historique
    # chargé ne contient plus aucune semaine d'écart (il commence en avril 2023) : sans cette mémoire, les trois
    # premières séances de la semaine d'écart d'octobre seraient placées une heure trop tard.
    late = os.path.join(TMP, "dst_eu_late.csv")
    write_dst_variant(late, "eu", start="2023-04-03")
    man = acct + ["--live", "--live-gmt", "2", "--live-rule", "eu", "--set", "InpAutoGMT=false"]
    st = os.path.join(TMP, "dst_manual_rule.txt")
    fall = ["--from", "2023-10-23", "--to", "2023-11-10", "--load-state", st]
    recent = lambda t: [x for x in sig(t) if x[0] >= pd.Timestamp("2023-10-23")] if len(t) else []      # noqa: E731
    _, l1, _ = run("dst_manual_a", ["--data", path] + man + ["--from", "2023-03-01", "--stop-at", "2023-03-25 12:00", "--save-state", st])
    _, l2, tr = run("dst_manual_b", ["--data", late] + man + fall)
    _, _, trg = run("dst_manual_good", ["--data", late] + man + fall + ["--set", "InpServerDST=1"])
    check(switch in l1 and switch not in l2 and "règle européenne reprise" in l2 and recent(tr) == recent(trg) and len(recent(tr)) > 10,
          f"réglage manuel, terminal relancé sans les semaines d'écart dans l'historique : règle européenne reprise au démarrage, {len(recent(tr))} trades de la semaine d'écart d'octobre identiques au bon réglage")
    # la règle mémorisée ne vaut que pour les réglages qui l'ont fait adopter : contrôle désactivé, c'est le réglage qui compte
    _, l3, _ = run("dst_manual_off", ["--data", late] + man + ["--from", "2023-10-30", "--to", "2023-11-03", "--load-state", st] + NO_AUTO_DST)
    check("reprise" not in l3 and switch not in l3 and "2023.10.30 07:00:00  IABot: Wall Street ouvre aujourd'hui à 16h30 heure serveur" in l3
          and "2023.10.30 06:00:00  IABot: Wall Street ouvre aujourd'hui à 15h30 heure serveur" in l2,
          "même relance avec le contrôle désactivé : la règle mémorisée n'est pas reprise, le réglage s'applique tel quel (16h30 annoncé le 30 octobre, 15h30 avec la règle reprise)")


@scenario("38. Contrôle de l'heure d'été d'après les cotations : cotations incomplètes, flux arrêté tôt, courtier qui cote après la clôture, décalage GMT faux")
def s_dst_evidence(check):
    acct = ["--symbol", SYM, "--deposit", "10000", "--leverage", "20"]
    warn = "d'après les cotations des"
    # Serveur sans heure d'été, bien réglé. En octobre 2013 les cotations de plusieurs séances commencent en retard ou
    # manquent : elles ne doivent pas faire abandonner la bonne règle.
    path = os.path.join(TMP, "ev_none.csv")
    write_dst_variant(path, "none", start="2012-06-01", end="2014-06-01")
    per = ["--from", "2013-06-01", "--to", "2014-04-30", "--set", "InpServerDST=2"]
    _, logn, trn = run("ev_none_auto", ["--data", path] + acct + per)
    _, _, tro = run("ev_none_off", ["--data", path] + acct + per + ["--set", "InpAutoDST=false"])
    check(ADOPTED not in logn and sig(trn) == sig(tro) and len(trn) > 50,
          f"serveur sans heure d'été bien réglé, cotations incomplètes d'octobre 2013 : la règle n'est jamais changée ({len(trn)} trades identiques avec et sans le contrôle)")
    # Même serveur, réglage par défaut (règle américaine, fausse), test lancé le 11 novembre 2013. Le 17 octobre, les
    # cotations ne commencent qu'à 10h30 New York : cette séance sans première heure ne doit pas passer pour une
    # ouverture une heure plus tard, ce qui laisserait le robot sur la règle européenne jusqu'au 3 avril 2014.
    per = ["--from", "2013-11-11", "--to", "2014-04-30"]
    _, _, trg = run("ev_none_good", ["--data", path] + acct + per + ["--set", "InpServerDST=2"])
    _, logh, trh = run("ev_none_hole", ["--data", path] + acct + per)
    last = ([l for l in logh.split("\n") if ADOPTED in l] or [""])[-1]
    check(sig(trh) == sig(trg) and len(trh) > 50 and "à l'heure de la règle aucune" in last and last.startswith("2013.11.11"),
          f"même serveur, réglage par défaut, une séance récente sans cotations dans sa première heure (17 octobre 2013) : règle corrigée dès la première cotation, {len(trh)} trades identiques au bon réglage")
    # Horloge juste, flux arrêté à 15h00 New York du 2 au 5 novembre 2015 : l'heure qui suit est vide, ce qui ressemble à
    # une clôture une heure plus tôt. Ni changement de règle ni avertissement.
    _, logs, trs = run("ev_stop15", BASE + ["--from", "2015-10-01", "--to", "2015-12-15"])
    check(ADOPTED not in logs and warn not in logs and len(trs) > 20,
          "bon réglage, cotations arrêtées à 15h00 New York quatre jours de suite (novembre 2015) : ni changement de règle ni avertissement d'horloge")
    # Serveur à heure d'été européenne lu avec la règle américaine, sur des semaines où le flux cote jusqu'à 17h00 New
    # York (mars 2015) : l'activité retombe moins après la clôture, la règle doit quand même être corrigée tout de suite.
    path = os.path.join(TMP, "ev_eu.csv")
    write_dst_variant(path, "eu", start="2014-06-01", end="2015-08-01")
    per = ["--from", "2015-03-25", "--to", "2015-06-30"]
    _, _, trg = run("ev_eu_good", ["--data", path] + acct + per + ["--set", "InpServerDST=1"])
    _, log, tr = run("ev_eu_auto", ["--data", path] + acct + per)
    first = ([l for l in log.split("\n") if ADOPTED in l] + [""])[0]
    check(sig(tr) == sig(trg) and len(tr) > 40 and "à l'heure de la règle européenne" in first and first.startswith("2015.03.25 0"),
          f"serveur à heure d'été européenne, flux coté jusqu'à 17h00 New York (mars 2015) : règle corrigée dès la première cotation, {len(tr)} trades identiques au bon réglage")
    # Mauvais décalage GMT (GMT+3 réglé pour un serveur à GMT+2) : aucune règle ne l'explique, l'utilisateur est prévenu.
    _, logw, _ = run("ev_gmt3", BASE + ["--from", "2023-01-01", "--to", "2023-02-28", "--set", "InpServerGMTWinter=3"])
    wl = ([l for l in logw.split("\n") if warn in l] + [""])[0]
    check("Wall Street ouvre une heure plus tôt" in wl and wl.startswith("2023.01.0") and ADOPTED not in logw,
          "décalage GMT du serveur réglé une heure trop à l'est : avertissement « Wall Street ouvre une heure plus tôt » dès les premiers jours, aucune règle d'heure d'été adoptée à la place")
    _, logw, _ = run("ev_gmt1", BASE + ["--from", "2023-01-01", "--to", "2023-02-28", "--set", "InpServerGMTWinter=1"])
    wl = ([l for l in logw.split("\n") if warn in l] + [""])[0]
    check("plus tard que l'heure calculée" in wl and wl.startswith("2023.01.0") and ADOPTED not in logw,
          "décalage GMT du serveur réglé une heure trop à l'ouest : avertissement « Wall Street ouvre une heure plus tard » dès les premiers jours, aucune règle d'heure d'été adoptée à la place")
    # L'avertissement n'est donné qu'une fois par mois. Si l'utilisateur modifie alors ses paramètres sans corriger le
    # décalage, il doit revenir tout de suite : son silence ferait croire que le réglage est devenu juste.
    _, logr, _ = run("ev_gmt3_again", BASE + ["--from", "2023-01-01", "--to", "2023-01-31", "--set", "InpServerGMTWinter=3",
                                              "--reinit", "2023-01-17 12:00|5|InpVerboseLog=true"])
    wr = [l for l in logr.split("\n") if warn in l]
    check(len(wr) == 2 and wr[0].startswith("2023.01.0") and wr[1].startswith("2023.01.17 12:00") and "EMU: chart re-init" in logr,
          "paramètres modifiés en cours de mois sans corriger le décalage : l'avertissement d'horloge est redonné aussitôt")
    # Compte dont l'ordinateur est réglé sur un fuseau horaire faux d'une heure : le décalage GMT mesuré est faux toute
    # l'année, changements d'heure compris. Aucune règle d'heure d'été ne doit être adoptée pour « l'expliquer » (elle
    # ferait croire, au changement d'heure suivant, que le serveur a changé de décalage) : seule reste l'alerte mensuelle
    # qui dit quoi vérifier.
    live = BASE + ["--from", "2022-01-03", "--to", "2022-12-31", "--live", "--live-gmt", "2", "--live-rule", "us"]
    for tz, what in (("-1", "plus tôt"), ("1", "plus tard")):
        _, logt, trt = run(f"ev_pctz{tz}", live + ["--pc-tz", tz])
        _, _, tro = run(f"ev_pctz{tz}_off", live + ["--pc-tz", tz] + NO_AUTO_DST)
        al = [l for l in logt.split("\n") if "ALERT: IABot: ATTENTION - " + warn in l]
        check(ADOPTED not in logt and "le décalage GMT d'hiver du serveur a changé" not in logt and len(al) == 12
              and all(f"Wall Street ouvre une heure {what}" in l and "Vérifiez l'heure et le fuseau horaire de l'ordinateur." in l for l in al)
              and sig(trt) == sig(tro) and len(trt) > 150,
              f"compte, fuseau horaire de l'ordinateur faux d'une heure ({tz}) sur toute l'année 2022 : aucune règle adoptée, aucune alerte « le décalage a changé », alerte « Wall Street ouvre une heure {what} » chaque mois ({len(al)}), {len(trt)} trades identiques avec et sans le contrôle")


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
