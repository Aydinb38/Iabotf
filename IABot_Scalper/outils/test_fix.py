"""Tests du cycle 2 (calendrier, jambes a ancre datee, commission proportionnelle) sur donnees synthetiques."""
import datetime as dt
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendrier  # noqa: E402
import data  # noqa: E402
import exp_c2  # noqa: E402
import fx  # noqa: E402
import strat_fix as sf  # noqa: E402
import strat_window as sw  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SPEC = json.load(open(os.path.join(ROOT, "docs", "prereg_cycle2.json"), encoding="utf-8"))


def synth(start="2016-03-01", n_days=240, seed=11, w_bp=0.0, vol=0.4e-4):
    """Barres M1 du lundi au vendredi.  w_bp : derive injectee de -w_bp sur [A-15, A) puis +w_bp sur [A, A+15)
    (heure de Francfort), avec A = 14:15 avant le 2016-07-01 et 14:00 ensuite (sens EURUSD)."""
    rng = np.random.default_rng(seed)
    t0 = data.ts(start)
    ts = []
    for k in range(n_days * 7 // 5 + 7):
        day = t0 + k * 86400
        if ((day // 86400) + 3) % 7 >= 5:
            continue
        ts.append(np.arange(day, day + 86400, 60))
    t = np.concatenate(ts).astype(np.int64)
    lmin = ((t + sw.zone_offset("frankfurt", t)) % 86400) // 60
    switch = data.ts("2016-07-01")
    anchor = np.where(t < switch, 855, 840)
    mu = np.zeros(len(t))
    mu[(lmin >= anchor - 15) & (lmin < anchor)] = -w_bp * 1e-4 / 15.0
    mu[(lmin >= anchor) & (lmin < anchor + 15)] = w_bp * 1e-4 / 15.0
    c = 1.10 * np.exp(np.cumsum(mu + rng.normal(0.0, vol, len(t))))
    o = np.concatenate([[c[0]], c[:-1]])
    return {"t": t, "o": o, "h": np.maximum(o, c) * (1 + 0.05e-4), "l": np.minimum(o, c) * (1 - 0.05e-4), "c": c,
            "sp": np.full(len(t), 0.000003)}


COST = {"comm": 0.0, "comm_rel": 4.5e-5, "slip": 0.000005, "slip_stop": 0.000005}


def local_min(t, zone="frankfurt"):
    return ((t + sw.zone_offset(zone, t)) % 86400) // 60


def test_easter_and_target_days():
    known = {2008: (3, 23), 2011: (4, 24), 2016: (3, 27), 2019: (4, 21), 2024: (3, 31), 2025: (4, 20),
             2026: (4, 5)}
    for y, (m, d) in known.items():
        assert calendrier.easter(y) == dt.date(y, m, d)
    td = set(calendrier.target_days(2019, 2019).tolist())
    for s in ("2019-04-19", "2019-04-22", "2019-05-01"):
        assert calendrier.day_number(s) in td
    assert len(td) == 3


def test_bce_days_file():
    b = calendrier.bce_days()
    assert len(b) == 216
    assert b[0] == calendrier.day_number("2005-01-13") and b[-1] == calendrier.day_number("2026-10-29")
    assert calendrier.day_number("2016-12-08") in set(b.tolist())


def test_leg_windows_by_regime():
    assert sf.leg_window("S", 855, 15, SPEC) == ("frankfurt", 840, "frankfurt", 855)
    assert sf.leg_window("L", 855, 15, SPEC) == ("frankfurt", 855, "frankfurt", 869)   # 14:30 -> 14:29
    assert sf.leg_window("L", 855, 20, SPEC) == ("frankfurt", 855, "frankfurt", 875)
    assert sf.leg_window("S", 840, 15, SPEC) == ("frankfurt", 825, "frankfurt", 840)
    assert sf.leg_window("L", 840, 15, SPEC) == ("frankfurt", 840, "frankfurt", 855)   # pas d'exception
    assert sf.leg_window("M", 840, 15, SPEC) == ("frankfurt", 480, "frankfurt", 840)
    assert sf.leg_window("N", 840, 15, SPEC) == ("london", 960, "ny", 960)


def test_anchor_switch_entry_times():
    d = synth()
    for leg, before, after in (("S", 840, 825), ("L", 855, 840)):
        tr = sf.leg_trades(d, COST, leg, SPEC, "EURUSD")
        lm = local_min(tr["t_in"])
        pre = tr["t_in"] < data.ts("2016-07-01")
        assert pre.sum() > 30 and (~pre).sum() > 30
        assert np.all(lm[pre] == before) and np.all(lm[~pre] == after)
        lo = local_min(tr["t_out"])
        ok = tr["code"] != 0
        exp_out = {"S": (855, 840), "L": (869, 855)}[leg]
        assert np.all(lo[pre & ok] == exp_out[0]) and np.all(lo[~pre & ok] == exp_out[1])


def test_exclusions_remove_days():
    d = synth()
    excl = calendrier.excluded_days(2016, 2016)
    tr = sf.leg_trades(d, COST, "S", SPEC, "EURUSD", excl=excl)
    days = set(tr["day"].tolist())
    for s in ("2016-03-25", "2016-03-28", "2016-04-21", "2016-06-02", "2016-07-21", "2016-09-08"):
        assert calendrier.day_number(s) not in days          # Paques et decisions BCE 2016
    tr_all = sf.leg_trades(d, COST, "S", SPEC, "EURUSD")
    assert len(tr_all["r"]) - len(tr["r"]) >= 6


def test_relative_commission():
    d = synth(seed=3)
    zero = {"comm": 0.0, "comm_rel": 0.0, "slip": 0.0, "slip_stop": 0.0}
    rel = {"comm": 0.0, "comm_rel": 1e-4, "slip": 0.0, "slip_stop": 0.0}
    a = sf.leg_trades(d, zero, "S", SPEC, "EURUSD")
    b = sf.leg_trades(d, rel, "S", SPEC, "EURUSD")
    px = d["o"][a["e"]]
    assert np.allclose(a["r"] - b["r"], 1e-4 * px / a["dist"])
    assert np.allclose(b["net_bp"], a["net_bp"] - 1e-4 * 1e4, atol=1e-6)


def test_w_drift_is_captured_in_both_regimes_and_inverted_anchor_fails():
    d = synth(w_bp=3.0, seed=5)
    tr = sf.variant_trades(d, COST, ["S", "L"], SPEC, "EURUSD")
    pre = tr["t_in"] < data.ts("2016-07-01")
    assert tr["r"][pre].mean() > 0.05 and tr["r"][~pre].mean() > 0.05
    # rendement de fenetre dans le sens de la jambe : +3 pb environ
    assert abs(np.mean(tr["rw_bp"]) - 3.0) < 1.0
    inv = sf.variant_trades(d, COST, ["S", "L"], SPEC, "EURUSD", inverted=True)
    assert inv["r"].mean() < tr["r"].mean() - 0.05


def test_usd_direction_on_other_pairs():
    assert fx.pair_direction("USDJPY", SPEC["jambes"]["S"]["usd_dir"]) == 1      # avant l'ancre : achat de USDJPY
    assert fx.pair_direction("GBPUSD", SPEC["jambes"]["S"]["usd_dir"]) == -1
    assert fx.pair_direction("EURUSD", SPEC["jambes"]["L"]["usd_dir"]) == 1


def test_wf_decisive_windows_and_masks():
    tr = {"t_in": np.array([data.ts("2019-06-03 12:00"), data.ts("2021-03-01 12:00")], np.int64),
          "r": np.array([0.1, 0.2]), "t_out": np.array([data.ts("2019-06-03 12:15"), data.ts("2021-03-01 12:15")])}
    det, wfe, share, _ = exp_c2.wf_fixed(tr, SPEC["wf"]["debut_is_decisif"], SPEC["donnees"]["fin_dev"])
    assert len(det) == 12 and det["oos0"].iloc[0] == "2020-01-01" and det["oos1"].iloc[-1] == "2025-12-01"
    me = exp_c2.month_end_mask(np.array([calendrier.day_number(s) for s in
                                         ("2024-05-31", "2024-08-30", "2024-08-29", "2024-02-29")]))
    assert list(me) == [True, True, False, True]
    mm = exp_c2.mismatch_mask({"t_in": np.array([data.ts("2024-03-12 12:00"), data.ts("2024-04-10 12:00")])})
    assert list(mm) == [True, False]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
