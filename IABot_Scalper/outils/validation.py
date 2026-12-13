#!/usr/bin/env python3
"""validation.py - statistiques, Monte Carlo et Sharpe degonfle (DSR) des trades exportes par l'EA.

Usage :
  python validation.py trades.csv --depot 2000 --essais 40 [--sims 10000] [--skip 0] [--bloc 60]
                       [--cout-lot 0] [--seuil-dd 20] [--min-trades 200] [--json sortie.json]

CSV attendu (export OnTester de l'EA) : close_time,direction,volume,gross_pnl,commission,swap,net_pnl
close_time au format MT5 "AAAA.MM.JJ HH:MM:SS". Bibliotheque standard uniquement.

Dependance entre trades (ajout du projet a l'annexe B de la methode) : les trades d'une meme strategie ne sont pas
toujours independants (periodes favorables ou defavorables qui durent). --bloc fixe l'horizon de cette dependance,
en trades :
  - Monte Carlo : bootstrap circulaire par blocs de --bloc trades consecutifs (1 = tirage independant) ;
  - porte du t : t de Newey et West (variance de long terme, noyau de Bartlett, --bloc retards) ; le t classique,
    qui suppose des trades independants, reste affiche.
Le bloc est ramene a n/5 trades au plus (au moins 5 blocs par chemin). Les trades sautes (--skip, 0 par defaut) ne
raccourcissent pas les chemins : on tire jusqu'a garder autant de trades que l'historique. Ce n'est donc pas un
stress : par blocs, sauter des trades coupe les blocs et abaisse meme un peu le drawdown simule.
"""
import argparse
import csv
import json
import math
import random
import statistics as st
from datetime import datetime
from statistics import NormalDist

EULER = 0.5772156649015329
N01 = NormalDist()
BLOC_DEFAUT = 60


def lire_trades(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        lec = csv.DictReader(f)
        manque = {"close_time", "net_pnl"} - set(lec.fieldnames or ())
        if manque:
            raise SystemExit(f"{path} : colonnes absentes ({', '.join(sorted(manque))}) : ce n'est pas un export de trades.")
        for r in lec:
            rows.append({
                "t": datetime.strptime(r["close_time"].strip(), "%Y.%m.%d %H:%M:%S"),
                "pnl": float(r["net_pnl"]),
                "vol": float(r.get("volume") or 0.0),
                "comm": float(r.get("commission") or 0.0),
            })
    rows.sort(key=lambda x: x["t"])
    if len(rows) < 2:
        raise SystemExit("Moins de 2 trades : rien a analyser.")
    return rows


def appliquer_couts(trades, cout_lot):
    """Retire un cout supplementaire par lot (commission manquante, slippage de stress)."""
    for tr in trades:
        tr["pnl"] -= cout_lot * tr["vol"]
    return trades


def rendements(trades, depot):
    """Rendement de chaque trade en fraction de l'equity avant le trade."""
    eq, out = depot, []
    for tr in trades:
        out.append(tr["pnl"] / eq)
        eq += tr["pnl"]
        if eq <= 0:
            break
    return out


def max_dd(rets):
    eq = peak = 1.0
    mdd = 0.0
    for r in rets:
        eq *= 1.0 + r
        if eq <= 0.0:
            return 1.0
        peak = max(peak, eq)
        mdd = max(mdd, 1.0 - eq / peak)
    return mdd


def moments(x):
    m, s = st.mean(x), st.pstdev(x)
    if s == 0:
        return 0.0, 3.0
    n = len(x)
    return (sum(((v - m) / s) ** 3 for v in x) / n,
            sum(((v - m) / s) ** 4 for v in x) / n)


def dsr(sr, T, essais, var_essais=None, skew=0.0, kurt=3.0):
    """Deflated Sharpe Ratio (Bailey & Lopez de Prado, 2014).
    sr : Sharpe NON annualise (par trade), T : nb d'observations, kurt : kurtosis non 'excess'.
    var_essais : variance des Sharpe de TOUS les essais ; a defaut 1/(T-1) (dispersion sous H0 : essais
    independants de Sharpe nul, hypothese optimiste quand les essais sont correles ou disperses)."""
    if T < 3:
        return float("nan")
    v = var_essais if var_essais else 1.0 / (T - 1)
    if essais <= 1:
        sr0 = 0.0
    else:
        sr0 = math.sqrt(v) * ((1 - EULER) * N01.inv_cdf(1 - 1 / essais)
                              + EULER * N01.inv_cdf(1 - 1 / (essais * math.e)))
    den = 1 - skew * sr + (kurt - 1) / 4 * sr ** 2
    if den <= 0:
        return float("nan")
    return N01.cdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(den))


def t_hac(x, retards):
    """t de la moyenne avec la variance de long terme de Newey et West (1987), noyau de Bartlett ; retards = 0 :
    t classique (variance de population)."""
    n = len(x)
    if n < 2:
        return 0.0
    m = st.mean(x)
    d = [v - m for v in x]
    lrv = sum(v * v for v in d) / n
    L = min(int(retards), n - 1)
    for k in range(1, L + 1):
        gk = sum(d[i] * d[i + k] for i in range(n - k)) / n
        lrv += 2.0 * (1.0 - k / (L + 1.0)) * gk
    if lrv <= 0:
        return float("nan")
    return m / math.sqrt(lrv / n)


def bloc_effectif(bloc, n):
    """Bloc ramene a n/5 trades au plus (au moins 5 blocs par chemin), et a 1 au moins."""
    return max(1, min(int(bloc), n // 5))


def statistiques(trades, rets, bloc=1):
    pnl = [t["pnl"] for t in trades[:len(rets)]]
    g = [p for p in pnl if p > 0]
    l = [p for p in pnl if p < 0]
    n = len(rets)
    mu = st.mean(rets)
    sd = st.stdev(rets) if n > 1 else 0.0
    pire = cour = 0
    for p in pnl:
        cour = cour + 1 if p < 0 else 0
        pire = max(pire, cour)
    annees = max((trades[n - 1]["t"] - trades[0]["t"]).days / 365.25, 1 / 365.25)
    final = math.prod(1 + r for r in rets)
    L = bloc_effectif(bloc, n)
    L = L if L > 1 else 0
    return {
        "trades": n,
        "trades_par_an": n / annees,
        "win_rate_%": 100 * len(g) / n,
        "profit_factor": (sum(g) / -sum(l)) if l else float("inf"),
        "gain_moyen": st.mean(g) if g else 0.0,
        "perte_moyenne": st.mean(l) if l else 0.0,
        "ratio_gain_perte": (st.mean(g) / -st.mean(l)) if g and l else float("nan"),
        "esperance_par_trade": st.mean(pnl),
        "rendement_total_%": 100 * (final - 1),
        "cagr_%": 100 * (final ** (1 / annees) - 1) if final > 0 else -100.0,
        "max_dd_%": 100 * max_dd(rets),
        "pertes_consecutives_max": pire,
        "sharpe_par_trade": mu / sd if sd else 0.0,
        "t_stat": mu / sd * math.sqrt(n) if sd else 0.0,
        "t_stat_hac": t_hac(rets, L) if L > 0 else (mu / sd * math.sqrt(n) if sd else 0.0),
        "retards_hac": L,
    }


def tirer_chemin(rets, n, bloc, skip, rnd):
    """Chemin de n trades : blocs circulaires de 'bloc' trades consecutifs (bloc 1 = tirage independant avec remise) ;
    chaque trade est saute avec la probabilite skip, et l'on tire jusqu'a en garder n."""
    N = len(rets)
    out = []
    while len(out) < n:
        s = rnd.randrange(N)
        for k in range(bloc):
            if skip > 0 and rnd.random() < skip:
                continue
            out.append(rets[(s + k) % N])
            if len(out) == n:
                break
    return out


def monte_carlo(rets, sims, skip, seuil_dd, seed=42, bloc=1):
    rnd = random.Random(seed)
    n = len(rets)
    b = bloc_effectif(bloc, n)
    dds, finals = [], []
    for _ in range(sims):
        tirage = tirer_chemin(rets, n, b, skip, rnd)
        dds.append(max_dd(tirage))
        finals.append(math.prod(1 + r for r in tirage) - 1)
    dds.sort()
    finals.sort()

    def q(xs, p):
        return xs[min(len(xs) - 1, int(p * len(xs)))]

    return {
        "dd_p50_%": 100 * q(dds, 0.50),
        "dd_p95_%": 100 * q(dds, 0.95),
        "dd_p99_%": 100 * q(dds, 0.99),
        "rendement_p05_%": 100 * q(finals, 0.05),
        "rendement_p50_%": 100 * q(finals, 0.50),
        "proba_dd_sup_seuil_%": 100 * sum(d >= seuil_dd / 100 for d in dds) / sims,
        "proba_perte_%": 100 * sum(f < 0 for f in finals) / sims,
        "bloc": b,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--depot", type=float, required=True, help="depot initial du test")
    ap.add_argument("--essais", type=int, required=True, help="nb TOTAL de variantes testees (JOURNAL_ESSAIS)")
    ap.add_argument("--var-essais", type=float, default=None, help="variance des Sharpe par trade de tous les essais")
    ap.add_argument("--sims", type=int, default=10000)
    ap.add_argument("--skip", type=float, default=0.0,
                    help="proportion de trades sautes ; ce n'est pas un stress : par blocs, elle abaisse un peu le "
                         "drawdown simule")
    ap.add_argument("--bloc", type=int, default=BLOC_DEFAUT,
                    help="horizon de dependance des trades : blocs du bootstrap et retards du t (1 = independants)")
    ap.add_argument("--cout-lot", type=float, default=0.0, help="cout supplementaire par lot aller-retour")
    ap.add_argument("--seuil-dd", type=float, default=20.0, help="drawdown max tolere en %%")
    ap.add_argument("--min-trades", type=int, default=200)
    ap.add_argument("--pf-min", type=float, default=1.25)
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    if a.bloc < 1:
        ap.error("--bloc doit valoir au moins 1")
    if not 0.0 <= a.skip < 0.9:
        ap.error("--skip doit etre dans [0 ; 0,9[")

    trades = lire_trades(a.csv)
    commission_totale = sum(abs(t["comm"]) for t in trades)
    trades = appliquer_couts(trades, a.cout_lot)
    rets = rendements(trades, a.depot)
    s = statistiques(trades, rets, a.bloc)
    sk, ku = moments(rets)
    s["skew"], s["kurtosis"] = sk, ku
    s["dsr"] = dsr(s["sharpe_par_trade"], len(rets), a.essais, a.var_essais, sk, ku)
    mc = monte_carlo(rets, a.sims, a.skip, a.seuil_dd, bloc=a.bloc)

    t_porte = s["t_stat_hac"]
    nom_t = (f"t-stat >= 2 (Newey-West, {s['retards_hac']} retards)" if s["retards_hac"] > 0
             else "t-stat >= 2")
    portes = {
        f"trades >= {a.min_trades}": s["trades"] >= a.min_trades,
        f"profit factor >= {a.pf_min}": s["profit_factor"] >= a.pf_min,
        nom_t: (t_porte == t_porte) and t_porte >= 2.0,
        "DSR >= 0.95": (s["dsr"] == s["dsr"]) and s["dsr"] >= 0.95,
        f"DD Monte Carlo p95 <= {a.seuil_dd}%": mc["dd_p95_%"] <= a.seuil_dd,
    }
    alerte = []
    if commission_totale == 0 and a.cout_lot == 0:
        alerte.append("Commission nulle dans l'export : relancer avec --cout-lot. Fusion Zero UE : 4,50 USD par "
                      "100 000 USD de notionnel, soit 4,5 x le cours EURUSD par lot (4.9 a 1,09 ; 5.3 a 1,17). Autre "
                      "courtier : sa commission aller-retour par lot (ex. 7 pour 3,5 USD par cote).")
    if s["win_rate_%"] > 85 and s["ratio_gain_perte"] < 0.3:
        alerte.append("Win rate tres eleve avec pertes moyennes >> gains moyens : profil martingale/grille a risque de ruine.")
    if s["profit_factor"] > 3 and s["trades"] > 200:
        alerte.append("Profit factor > 3 sur beaucoup de trades : chercher un biais (look-ahead, couts manquants) avant d'y croire.")
    if mc["bloc"] < a.bloc:
        alerte.append(f"Bloc ramene de {a.bloc} a {mc['bloc']} trades (au moins 5 blocs par chemin) : historique court.")

    res = {"statistiques": s, "monte_carlo": mc, "portes": portes, "alertes": alerte,
           "parametres": vars(a)}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2, default=str)

    print("=== Statistiques ===")
    for k, v in s.items():
        print(f"  {k:28s} {v:,.4f}" if isinstance(v, float) else f"  {k:28s} {v}")
    methode = f"blocs de {mc['bloc']} trades" if mc["bloc"] > 1 else "tirage independant"
    print("=== Monte Carlo ({} simulations, {}, {:.0%} de trades sautes) ===".format(a.sims, methode, a.skip))
    for k, v in mc.items():
        print(f"  {k:28s} {v:,.2f}" if isinstance(v, float) else f"  {k:28s} {v}")
    print("=== Portes de validation ===")
    for k, ok in portes.items():
        print(f"  [{'OK ' if ok else 'ECHEC'}] {k}")
    for m in alerte:
        print("  ALERTE :", m)
    print("VERDICT :", "VALIDE" if all(portes.values()) else "NON VALIDE")
    return 0


if __name__ == "__main__":
    main()
