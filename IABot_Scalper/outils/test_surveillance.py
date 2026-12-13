"""Tests de outils/surveillance.py sur des fichiers synthetiques (format des fichiers de l'EA v2.01)."""
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surveillance as sv  # noqa: E402

ENTETE_EXPORT = ("close_time,direction,volume,gross_pnl,commission,swap,net_pnl,open_time,open_price,close_price,"
                 "init_sl,risk_money,exit_reason\n")


def ecrire_export(path, pnls, risk=25.0, comm=-0.79, vol=0.15, prix=1.17):
    with open(path, "w", encoding="utf-8") as f:
        f.write(ENTETE_EXPORT)
        for i, p in enumerate(pnls):
            j = 1 + i % 28
            m = 1 + (i // 28) % 12
            y = 2026 + i // 336
            f.write(f"{y}.{m:02d}.{j:02d} 15:00:00,-1,{vol},{p - comm:.2f},{comm},0.00,{p:.2f},"
                    f"{y}.{m:02d}.{j:02d} 14:45:00,{prix},{prix},{prix + 0.0016},{risk},EA\n")


def ecrire_journal(path, n, demi_spread=0.000015, glissement=0.0):
    with open(path, "w", encoding="utf-8") as f:
        f.write("server_time,utc_time,event,module,detail\n")
        for i in range(n):
            bid = 1.17000
            ask = bid + 2 * demi_spread
            # entree en vente au bid (moins un glissement defavorable), sortie en achat a l'ask (plus le glissement)
            f.write(f"2026.01.05 14:45:00,2026.01.05 13:45:00,ENTREE,0,sens=VENTE lots=0.15 bid={bid:.5f} "
                    f"ask={ask:.5f} prix_execute={bid - glissement:.6f} stop=1.17160 risque_pct=0.50\n")
            f.write(f"2026.01.05 15:00:00,2026.01.05 14:00:00,SORTIE,0,heure de sortie du module sens=ACHAT "
                    f"bid={bid:.5f} ask={ask:.5f} prix_execute={ask + glissement:.6f}\n")


def args_suivi(trades, journal=None, depot=5000.0):
    return types.SimpleNamespace(trades=trades, journal=journal, risque=0.5, depot=depot, contrat=100000.0,
                                 sims=300, graine=1, reference=sv.REF_DEFAUT, debut=sv.DEBUT_DEFAUT,
                                 fin=sv.FIN_DEFAUT, json=None)


def test_pf_et_drawdown():
    assert sv.pf([1.0, -0.5, 0.5]) == 3.0
    assert sv.pf([1.0]) == float("inf")
    # 1000 -> 1100 -> 990 : drawdown 10 % depuis le pic
    assert abs(sv.max_dd_pct([100.0, -110.0], 1000.0) - 10.0) < 1e-9


def test_regle_pf40_deux_evaluations_consecutives():
    bon = [0.3, -0.25] * 20                 # PF 1,2
    mauvais = [0.2, -0.3] * 10              # PF 0,67 sur 20 trades
    # une seule evaluation sous 0,8 (trades 41-60 mauvais, puis bons) : pas de declenchement
    R = bon + mauvais + bon
    evals, decl = sv.regle_pf40(R)
    assert [n for n, _ in evals] == [40, 60, 80, 100]
    assert decl is None
    # 40 trades mauvais d'affilee apres 40 bons : evaluations 80 et 100 sous 0,8 -> declenchement a 100
    R = bon + mauvais * 4
    _, decl = sv.regle_pf40(R)
    assert decl == 100


def test_cout_mesure_depuis_le_journal(tmp_path):
    j = tmp_path / "log.csv"
    ecrire_journal(str(j), 5, demi_spread=0.000015, glissement=0.00001)
    jambes, stops, effets = sv.lire_journal(str(j))
    assert len(jambes) == 10 and not stops
    assert len(effets) == 5 and all(abs(e) < 1e-9 for e in effets)   # cotes identiques a l'entree et a la sortie
    for x in jambes:
        mid = (x["bid"] + x["ask"]) / 2
        side = 1.0 if x["sens"] == "ACHAT" else -1.0
        cout = side * (x["px"] - mid) / mid * 1e4
        # demi-spread 0,15 point + glissement 0,1 point, defavorables dans les deux sens
        assert abs(cout - (0.000015 + 0.00001) / mid * 1e4) < 1e-9


def test_suivi_rien_a_signaler_puis_cout_trop_eleve(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    j = tmp_path / "log.csv"
    pnls = [7.0, -6.0, 8.0, -5.0, 6.0] * 12          # 60 trades, PF > 1
    ecrire_export(str(t), pnls, comm=-0.79)            # commission 0,45 pb
    ecrire_journal(str(j), 60, demi_spread=0.000015)   # + 2 x 0,128 pb -> 0,71 pb
    assert sv.suivi(args_suivi(str(t), str(j))) == 0
    assert "rien a signaler" in capsys.readouterr().out
    ecrire_journal(str(j), 60, demi_spread=0.000015, glissement=0.00002)   # + 2 x 0,171 pb -> 1,05 pb
    assert sv.suivi(args_suivi(str(t), str(j))) == 1
    assert "cout reel" in capsys.readouterr().out


def test_suivi_esperance_effondree(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    ecrire_export(str(t), [-6.0, -5.0, 2.0] * 20)      # 60 trades tres perdants
    assert sv.suivi(args_suivi(str(t))) == 1
    out = capsys.readouterr().out
    assert "sous la bande a 95 %" in out and "deux fois de suite" in out


def test_effet_brut_vente(tmp_path):
    j = tmp_path / "log.csv"
    with open(j, "w", encoding="utf-8") as f:
        f.write("server_time,utc_time,event,module,detail\n")
        f.write("t,u,ENTREE,0,sens=VENTE lots=0.15 bid=1.10000 ask=1.10002 prix_execute=1.10000 stop=1.1016 risque_pct=0.50\n")
        f.write("t,u,SORTIE,0,heure de sortie du module sens=ACHAT bid=1.09989 ask=1.09991 prix_execute=1.09991\n")
        f.write("t,u,ENTREE,0,sens=VENTE lots=0.15 bid=1.10000 ask=1.10002 prix_execute=1.10000 stop=1.1016 risque_pct=0.50\n")
        f.write("t,u,FERMEE,0,position fermee (stop ou externe) motif=SL prix_execute=1.10161 stop=1.10160\n")
    _, stops, effets = sv.lire_journal(str(j))
    # milieu 1,10001 -> 1,09990 : baisse de 1,1 point, favorable a une vente
    assert len(effets) == 2 and abs(effets[0] - 0.00011 / 1.10001 * 1e4) < 1e-9
    # sortie au stop : prix execute 1,10161 pris pour le milieu -> hausse de 16 points, defavorable
    assert abs(effets[1] + 0.00160 / 1.10001 * 1e4) < 1e-9
    assert len(stops) == 1
