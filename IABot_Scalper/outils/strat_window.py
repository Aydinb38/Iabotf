"""strat_window.py - modules a fenetre horaire fixe, conventions IDENTIQUES a l'EA IABot_Scalper.mq5.

Un module = (fuseau et minute d'entree, fuseau et minute de sortie, sens, k, N) :
- entree a l'ouverture de la barre M1 qui s'ouvre EXACTEMENT a l'instant d'entree (l'EA ne declenche qu'a cette
  minute ; barre absente -> pas de trade ce jour-la) ;
- sortie a l'ouverture de la premiere barre dont l'ouverture est >= instant de sortie (meme jour local du fuseau de
  sortie que l'instant d'entree, sinon le lendemain si la sortie tombe avant l'entree) ;
- stop dur = k x sigma x prix, prix = cloture de la barre precedant l'entree, sigma = racine de la moyenne des carres
  des rendements log de la MEME fenetre sur les N derniers jours ouvres valides (parcours de 2N jours calendaires au
  plus, au moins N/2 jours valides, sinon pas de trade) ; le prix d'une fenetre a l'instant T = cloture de la
  derniere barre ouverte au plus tard a T - 60 s, si elle date de moins de 10 minutes ;
- jours autorises (1 = lundi ... 5 = vendredi, jour local du fuseau d'entree), pas d'entree du 24/12 au 02/01 (date
  UTC), ni a moins de 60 minutes de minuit serveur (serveur = New York + 7 h), ni si la sortie prevue tombe apres
  le vendredi 23:50 serveur ou le week-end.
Aucune information posterieure a la decision n'est utilisee : sigma ne depend que des jours precedents.
"""
import numpy as np

import data
import strat_session as ss

ZONES = ("ny", "london", "frankfurt", "tokyo", "server", "utc")


def zone_offset(zone, t_utc):
    t_utc = np.atleast_1d(np.asarray(t_utc, np.int64))
    if zone == "ny":
        return data.ny_offset(t_utc).astype(np.int64)
    if zone == "london":
        return data.london_offset(t_utc).astype(np.int64)
    if zone == "frankfurt":
        return (data.london_offset(t_utc) + 3600).astype(np.int64)
    if zone == "tokyo":
        return np.full(len(t_utc), 9 * 3600, np.int64)
    if zone == "server":
        return (data.ny_offset(t_utc) + 7 * 3600).astype(np.int64)
    if zone == "utc":
        return np.zeros(len(t_utc), np.int64)
    raise ValueError(zone)


def local_minute_to_utc(zone, local_day, minute):
    """Instant UTC de la minute `minute` du jour local `local_day` (jours depuis l'epoch, heure locale du fuseau).
    Meme methode que ZoneMinuteToUtc de l'EA : decalage evalue pres de l'instant vise, puis corrige."""
    local = np.asarray(local_day, np.int64) * 86400 + int(minute) * 60
    utc = local - zone_offset(zone, local - 5 * 3600)
    return local - zone_offset(zone, utc)


def utc_to_local_day(zone, t_utc):
    t_utc = np.asarray(t_utc, np.int64)
    return (t_utc + zone_offset(zone, t_utc)) // 86400


def window_instants(zone_in, min_in, zone_out, min_out, days):
    """Instants UTC d'entree et de sortie pour chaque jour local `days` du fuseau d'entree."""
    tin = local_minute_to_utc(zone_in, days, min_in)
    out_day = utc_to_local_day(zone_out, tin)
    tout = local_minute_to_utc(zone_out, out_day, min_out)
    tout = np.where(tout <= tin, tout + 86400, tout)
    return tin, tout


def price_before(t, c, instants, max_age=600):
    """Cloture de la derniere barre ouverte au plus tard a instant - 60 s (NaN si plus vieille que max_age)."""
    ref = np.asarray(instants, np.int64) - 60
    idx = np.searchsorted(t, ref, side="right") - 1
    ok = idx >= 0
    out = np.full(len(ref), np.nan)
    j = idx[ok]
    fresh = (ref[ok] - t[j]) <= max_age
    vals = np.where(fresh, c[j], np.nan)
    out[ok] = vals
    return out


def module_signals(d, zone_in, min_in, zone_out, min_out, direction, k, n_sigma=20, days_allowed="12345",
                   year_end=True, rollover_min=60, exclude_days=None):
    """Signaux d'un module sur toutes les journees des donnees.  Rend sig_i (barre de decision = entree - 1), sig_d,
    sig_exit (indice de la barre de sortie), sig_sl (distance du stop en prix), plus jour local et sigma.
    exclude_days : jours locaux (fuseau d'entree, numeros depuis 1970-01-01) sans entree ; ils restent dans le calcul
    de sigma, comme dans l'EA."""
    t = np.asarray(d["t"], np.int64)
    c = np.asarray(d["c"], float)
    day0 = int(utc_to_local_day(zone_in, t[:1])[0]) - 1
    day1 = int(utc_to_local_day(zone_in, t[-1:])[0]) + 1
    days = np.arange(day0, day1 + 1, dtype=np.int64)
    tin, tout = window_instants(zone_in, min_in, zone_out, min_out, days)
    p_in = price_before(t, c, tin)
    p_out = price_before(t, c, tout)
    r = np.log(p_out / p_in)                 # rendement de la fenetre de chaque jour (NaN si donnees absentes)
    wd = (days + 3) % 7                       # 1970-01-01 = jeudi -> 0 = lundi ... 6 = dimanche
    valid_r = np.isfinite(r) & (wd < 5)
    n = len(days)
    sigma = np.full(n, np.nan)
    need = n_sigma // 2
    for i in range(n):
        acc = 0.0
        cnt = 0
        for back in range(1, 2 * n_sigma + 1):
            j = i - back
            if j < 0 or cnt >= n_sigma:
                break
            if valid_r[j]:
                acc += r[j] * r[j]
                cnt += 1
        if cnt >= need and cnt > 0:
            sigma[i] = np.sqrt(acc / cnt)
    # barre d'entree : ouverture exactement a l'instant d'entree
    e = np.searchsorted(t, tin, side="left")
    has_bar = (e < len(t)) & (e > 0)
    has_bar[has_bar] = t[e[has_bar]] == tin[has_bar]
    x = np.searchsorted(t, tout, side="left")
    allowed = np.array([str(w + 1) in days_allowed for w in wd]) & (wd < 5)
    ok = has_bar & allowed & np.isfinite(sigma) & (sigma > 0) & (x < len(t)) & (x > e)
    if exclude_days is not None and len(exclude_days):
        ok &= ~np.isin(days, np.asarray(exclude_days, np.int64))
    if year_end:
        md = _month_day(tin)
        ok &= ~(((md[0] == 12) & (md[1] >= 24)) | ((md[0] == 1) & (md[1] <= 2)))
    if rollover_min > 0:
        srv_min = ((tin + zone_offset("server", tin)) % 86400) // 60
        ok &= ~((srv_min < rollover_min) | (srv_min >= 1440 - rollover_min))
    # sortie apres la cloture du vendredi (23:50 serveur) ou le week-end : pas d'entree (meme regle que l'EA)
    srv_out = tout + zone_offset("server", tout)
    wd_out = ((srv_out // 86400) + 3) % 7
    min_out_srv = (srv_out % 86400) // 60
    ok &= ~((wd_out >= 5) | ((wd_out == 4) & (min_out_srv > 1430)))
    sel = np.flatnonzero(ok)
    ei = e[sel]
    px = c[ei - 1]
    dist = k * sigma[sel] * px
    return {"sig_i": ei - 1, "sig_d": np.full(len(sel), int(direction), np.int64), "sig_exit": x[sel],
            "sig_sl": dist, "day": days[sel], "sigma": sigma[sel], "tin": tin[sel], "tout": tout[sel],
            "r_window": r[sel]}


def _month_day(t_utc):
    dt = np.asarray(t_utc, "datetime64[s]")
    m = (dt.astype("datetime64[M]").astype(np.int64) % 12) + 1
    dd = (dt - dt.astype("datetime64[M]")).astype("timedelta64[D]").astype(np.int64) + 1
    return m, dd


def run_module(d, cost, **kw):
    """Simule un module : rend un dict de trades (e, x, r en R net, gross, code, t_in, t_out, dist)."""
    return simulate_signals(d, cost, module_signals(d, **kw))


def simulate_signals(d, cost, s):
    """Simule des signaux de module_signals (tries par sig_i, une position a la fois)."""
    if len(s["sig_i"]) == 0:
        return {"e": np.zeros(0, np.int64), "x": np.zeros(0, np.int64), "r": np.zeros(0), "gross": np.zeros(0),
                "code": np.zeros(0, np.int64), "t_in": np.zeros(0, np.int64), "t_out": np.zeros(0, np.int64),
                "dist": np.zeros(0)}
    e, x, r, g, code = ss.sim_fixed_exit(d["o"], d["h"], d["l"], d["c"], d["sp"], s["sig_i"].astype(np.int64),
                                         s["sig_d"], s["sig_exit"].astype(np.int64), s["sig_sl"].astype(float),
                                         float(cost.get("comm", 0.0)), float(cost.get("slip", 0.0)),
                                         float(cost.get("slip_stop", 0.0)))
    t = np.asarray(d["t"], np.int64)
    # distance du stop de chaque trade simule (memes signaux, ordre conserve ; une position a la fois)
    pos = np.searchsorted(s["sig_i"] + 1, e)
    dist = s["sig_sl"][pos]
    comm_rel = float(cost.get("comm_rel", 0.0))
    if comm_rel > 0.0:
        # commission proportionnelle au notionnel en dollars (compte Zero, entite UE) : comm_rel x prix d'entree
        r = r - comm_rel * np.asarray(d["o"], float)[e] / dist
    return {"e": e, "x": x, "r": r, "gross": g, "code": code, "t_in": t[e], "t_out": t[x], "dist": dist}
