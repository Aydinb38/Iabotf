"""strat_fix.py - jambes du cycle 2 : le W du dollar autour du benchmark europeen (docs/PREREG.md, addendum 2).

Ancre A (minute de Francfort) : 14:15 pour les jours locaux anterieurs au 2016-07-01, 14:00 ensuite.
Jambes (sens exprime en dollar, converti pour chaque paire) :
  S = achat de dollars de A - L a A ;
  L = vente de dollars de A a A + L (regime 14:15 : une sortie a 14:30 est avancee a 14:29) ;
  M = achat de dollars de 08:00 Francfort a A ;
  N = vente de dollars de 16:00 Londres a 16:00 New York.
Chaque regime d'ancre est calcule par strat_window.module_signals (memes conventions que l'EA), filtre par jour
local, puis les signaux sont fusionnes et simules ensemble (une position a la fois par jambe).
"""
import numpy as np

import calendrier
import fx
import strat_window as sw


def leg_window(leg, anchor, L, spec):
    """(zone_in, min_in, zone_out, min_out) d'une jambe pour une ancre donnee (minute de Francfort)."""
    old = anchor == int(spec["ancre"]["minute_avant"])
    if leg == "S":
        return "frankfurt", anchor - L, "frankfurt", anchor
    if leg == "L":
        out = anchor + L
        if old:
            out = int(spec["ancre"]["regime_ancien_sortie_remplacee"].get(str(out), out))
        return "frankfurt", anchor, "frankfurt", out
    if leg == "M":
        return "frankfurt", 480, "frankfurt", anchor
    if leg == "N":
        return "london", 960, "ny", 960
    raise ValueError(leg)


def leg_signals(d, leg, spec, sym, L=None, k=None, inverted=False, shift=0, excl=None):
    """Signaux d'une jambe sur toute la periode des donnees, ancre datee (inverted : ancres echangees, diagnostic D5).
    shift : decalage en minutes de l'entree ET de la sortie (stress d'execution retardee)."""
    L = int(spec["L"] if L is None else L)
    k = float(spec["k"] if k is None else k)
    direction = fx.pair_direction(sym, int(spec["jambes"][leg]["usd_dir"]))
    switch = calendrier.day_number(spec["ancre"]["bascule"])
    a_old, a_new = int(spec["ancre"]["minute_avant"]), int(spec["ancre"]["minute_apres"])
    if inverted:
        a_old, a_new = a_new, a_old
    parts = []
    for anchor, before in ((a_old, True), (a_new, False)):
        zi, mi, zo, mo = leg_window(leg, anchor, L, spec)
        s = sw.module_signals(d, zi, mi + shift, zo, mo + shift, direction, k, n_sigma=int(spec["n_sigma"]),
                              days_allowed=spec.get("jours", "12345"), exclude_days=excl)
        m = (s["day"] < switch) if before else (s["day"] >= switch)
        parts.append({key: v[m] for key, v in s.items()})
    out = {key: np.concatenate([p[key] for p in parts]) for key in parts[0]}
    order = np.argsort(out["sig_i"], kind="stable")
    return {key: v[order] for key, v in out.items()}


def leg_trades(d, cost, leg, spec, sym, **kw):
    """Trades simules d'une jambe, avec rendements en points de base :
    gross_bp = apres spread et glissement, avant commission ; net_bp = tous couts ; rw_bp = rendement de la fenetre
    (prix de reference, sans execution ni cout) dans le sens de la jambe, comparable aux chiffres publies."""
    s = leg_signals(d, leg, spec, sym, **kw)
    tr = sw.simulate_signals(d, cost, s)
    pos = np.searchsorted(s["sig_i"] + 1, tr["e"])
    px = np.asarray(d["o"], float)[tr["e"]]
    tr["leg"] = np.full(len(tr["e"]), leg)
    tr["sigma"] = s["sigma"][pos]
    tr["day"] = s["day"][pos]
    tr["gross_bp"] = tr["gross"] / px * 1e4
    tr["net_bp"] = tr["r"] * tr["dist"] / px * 1e4
    tr["rw_bp"] = s["sig_d"][pos] * s["r_window"][pos] * 1e4
    return tr


def variant_trades(d, cost, legs, spec, sym, **kw):
    """Concatenation des jambes d'une variante (chaque jambe = module independant de l'EA), triee par entree."""
    parts = [leg_trades(d, cost, leg, spec, sym, **kw) for leg in legs]
    out = {key: np.concatenate([p[key] for p in parts]) for key in parts[0]}
    order = np.argsort(out["t_in"], kind="stable")
    return {key: v[order] for key, v in out.items()}
