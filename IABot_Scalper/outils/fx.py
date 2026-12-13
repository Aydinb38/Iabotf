"""fx.py - paires FX OANDA du cycle 2 : sens exprime en dollar, regle de spread horaire, chargement avec couts.

Couts (docs/PREREG.md, addendum 2, point 5.5) : spread moyen publie Fusion x multiplicateur horaire, glissement par
cote, commission proportionnelle au notionnel en dollars (4,50 USD par 100 000 USD aller-retour, soit comm_rel x prix
d'entree en unite de prix, pour les paires cotees en dollars comme pour celles dont le dollar est la base).
Le holdout (>= 2025-12-01) n'est lu que sur demande explicite (allow_holdout=True) : sans elle, data.load_oanda
ne lit que les fichiers mensuels anterieurs a la fin demandee.
"""
import json
import os

import numpy as np

import data
import strat_window as sw

HERE = os.path.dirname(os.path.abspath(__file__))
HOLDOUT_START = "2025-12-01"
COSTS = json.load(open(os.path.join(HERE, "couts_fusion.json"), encoding="utf-8"))

# paire -> (nom OANDA, dollar US en devise de base ?)
FX = {
    "EURUSD": ("EURUSD_EURUSD", False), "GBPUSD": ("GBPUSD_GBPUSD", False), "AUDUSD": ("AUDUSD_AUDUSD", False),
    "NZDUSD": ("NZDUSD_NZDUSD", False), "USDJPY": ("USDJPY_USDJPY", True), "USDCAD": ("USDCAD_USDCAD", True),
    "USDCHF": ("USDCHF_USDCHF", True),
}


def fx_spread(t_utc, base, rule):
    """Spread modele = spread moyen publie x multiplicateur horaire pre-enregistre."""
    lon = sw.zone_offset("london", t_utc)
    lmin = ((np.asarray(t_utc, np.int64) + lon) % 86400) // 60
    srv = sw.zone_offset("server", t_utc)
    smin = ((np.asarray(t_utc, np.int64) + srv) % 86400) // 60
    m = np.where((lmin >= rule["liquide_debut"]) & (lmin < rule["liquide_fin"]), rule["mult_liquide"],
                 rule["mult_calme"])
    roll = (smin >= 1440 - rule["rollover_min"]) | (smin < rule["rollover_min"])
    m = np.where(roll, rule["mult_rollover"], m)
    return base * m


def pair_direction(sym, usd_dir):
    """Sens sur la paire pour un sens donne sur le dollar (+1 = achat de dollars)."""
    return int(usd_dir) if FX[sym][1] else -int(usd_dir)


def load_fx(sym, end, rule, comm_rel, cost_mult=1.0, fixed_bp=None, start=None, allow_holdout=False):
    """Barres M1 BID + spread modele, et dictionnaire de couts pour strat_window.simulate_signals.
    fixed_bp : cout total fixe par aller-retour en points de base (spread et glissement nuls, commission = fixed_bp)."""
    name, _ = FX[sym]
    if not allow_holdout and data.ts(end) > data.ts(HOLDOUT_START):
        raise SystemExit("refus : la periode demandee touche le holdout")
    d = data.load_oanda(name, end=end, allow_holdout=allow_holdout)
    keep = d["t"] < data.ts(end)
    if start is not None:
        keep &= d["t"] >= data.ts(start)
    n = len(keep)
    d = {k: (v[keep] if isinstance(v, np.ndarray) and len(v) == n else v) for k, v in d.items()}
    c = COSTS[sym]
    if fixed_bp is not None:
        sp = np.zeros(len(d["t"]))
        cost = {"comm": 0.0, "comm_rel": float(fixed_bp) * 1e-4, "slip": 0.0, "slip_stop": 0.0}
    else:
        sp = fx_spread(d["t"], c["spread"] * cost_mult, rule)
        slip = c["slippage_par_cote"] * cost_mult
        cost = {"comm": 0.0, "comm_rel": float(comm_rel) * cost_mult, "slip": slip, "slip_stop": slip}
    for k in ("o", "h", "l", "c"):
        d[k] = d[k] - sp / 2.0                 # OANDA = prix moyen -> BID
    d["sp"] = sp
    return d, cost
