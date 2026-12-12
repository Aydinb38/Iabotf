"""Tests du simulateur de modules a fenetre horaire (donnees synthetiques)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import exp_wf2  # noqa: E402
import strat_window as sw  # noqa: E402


def synth(n_days=260, drift_bp=-20.0, seed=1, start="2019-01-07"):
    """Barres M1 24 h/24 du lundi au vendredi ; derive injectee entre 08:00 et 14:15 heure de Francfort."""
    rng = np.random.default_rng(seed)
    t0 = data.ts(start)
    ts = []
    for dday in range(n_days * 7 // 5 + 7):
        day = t0 + dday * 86400
        wd = ((day // 86400) + 3) % 7
        if wd >= 5:
            continue
        ts.append(np.arange(day, day + 86400, 60))
    t = np.concatenate(ts)
    lmin, _ = (lambda x: (x, None))(((t + sw.zone_offset("frankfurt", t)) % 86400) // 60)
    in_win = (lmin >= 480) & (lmin < 855)
    mu = np.where(in_win, drift_bp * 1e-4 / 375.0, 0.0)
    ret = mu + rng.normal(0.0, 0.5e-4, len(t))
    c = 1.10 * np.exp(np.cumsum(ret))
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) * (1 + 0.1e-4)
    lo = np.minimum(o, c) * (1 - 0.1e-4)
    return {"t": t.astype(np.int64), "o": o, "h": h, "l": lo, "c": c, "sp": np.full(len(t), 0.00003)}


COST = {"comm": 0.000045, "slip": 0.000005, "slip_stop": 0.000005}
KW = dict(zone_in="frankfurt", min_in=480, zone_out="frankfurt", min_out=855, k=3.0, n_sigma=20)


def test_captures_injected_drift():
    d = synth()
    short = sw.run_module(d, COST, direction=-1, **KW)
    long_ = sw.run_module(d, COST, direction=1, **KW)
    assert len(short["r"]) > 200
    assert short["r"].mean() > 0.2 and long_["r"].mean() < -0.2


def test_no_drift_means_cost_only():
    d = synth(drift_bp=0.0, seed=7)
    tr = sw.run_module(d, COST, direction=-1, **KW)
    # sans derive, l'esperance est le cout (negative, petite devant le stop de 3 sigma)
    assert abs(tr["r"].mean()) < 0.15


def test_sigma_uses_only_past_days():
    d = synth(seed=3)
    s1 = sw.module_signals(d, direction=-1, **KW)
    d2 = {k: v.copy() for k, v in d.items()}
    cut = len(d2["t"]) * 2 // 3
    d2["c"][cut:] *= 1.05        # on modifie le futur
    d2["o"][cut:] *= 1.05
    d2["h"][cut:] *= 1.05
    d2["l"][cut:] *= 1.05
    s2 = sw.module_signals(d2, direction=-1, **KW)
    early = s1["tin"] < d["t"][cut] - 86400
    n = int(early.sum())
    assert n > 50
    assert np.allclose(s1["sigma"][:n], s2["sigma"][:n])


def test_entry_exactly_at_local_minute_and_exit_after():
    d = synth(seed=5)
    tr = sw.run_module(d, COST, direction=-1, **KW)
    lmin_in = ((tr["t_in"] + sw.zone_offset("frankfurt", tr["t_in"])) % 86400) // 60
    lmin_out = ((tr["t_out"] + sw.zone_offset("frankfurt", tr["t_out"])) % 86400) // 60
    assert np.all(lmin_in == 480)
    stopped = tr["code"] == 0
    assert np.all(lmin_out[~stopped] == 855)


def test_no_entry_when_exit_after_friday_close():
    d = synth(seed=9)
    # entree 16:00 Londres, sortie 16:55 New York = 23:55 serveur : refusee le vendredi seulement
    tr = sw.run_module(d, COST, zone_in="london", min_in=960, zone_out="ny", min_out=1015, direction=1, k=3.0)
    wd = ((tr["t_in"] + sw.zone_offset("london", tr["t_in"])) // 86400 + 3) % 7
    assert len(tr["r"]) > 100 and not np.any(wd == 4)
    tr2 = sw.run_module(d, COST, zone_in="london", min_in=960, zone_out="ny", min_out=1005, direction=1, k=3.0)
    wd2 = ((tr2["t_in"] + sw.zone_offset("london", tr2["t_in"])) // 86400 + 3) % 7
    assert np.any(wd2 == 4)        # 16:45 New York = 23:45 serveur : autorise


def test_pair_direction_usd():
    assert exp_wf2.pair_direction("EURUSD", 1) == -1     # acheter des dollars = vendre EURUSD
    assert exp_wf2.pair_direction("USDJPY", 1) == 1
    assert exp_wf2.pair_direction("GBPUSD", -1) == 1


def test_fx_spread_rule():
    rule = {"liquide_debut": 420, "liquide_fin": 1200, "mult_liquide": 1.0, "mult_calme": 2.5,
            "mult_rollover": 6.0, "rollover_min": 60}
    t = np.array([data.ts("2024-01-15 10:00"), data.ts("2024-01-15 03:00"), data.ts("2024-01-15 22:10")])
    sp = exp_wf2.fx_spread(t, 1.0, rule)
    assert list(sp) == [1.0, 2.5, 6.0]     # 10:00 Londres liquide, 03:00 calme, 00:10 serveur = rollover


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
