"""Tests de outils/surveillance.py sur des fichiers synthetiques (format des fichiers de l'EA v2.02)."""
import json
import os
import random
import sys
import types
from datetime import date, datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surveillance as sv  # noqa: E402

ENTETE_EXPORT = ("close_time,direction,volume,gross_pnl,commission,swap,net_pnl,open_time,open_price,close_price,"
                 "init_sl,risk_money,exit_reason\n")


def jour_du_trade(i):
    """Date du i-e trade (0 = premier) des exports synthetiques : un par jour, 28 jours par mois, depuis le
    01/01/2026."""
    return f"{2026 + i // 336}.{1 + (i // 28) % 12:02d}.{1 + i % 28:02d}"


def ecrire_export(path, pnls, risk=25.0, comm=-0.79, vol=0.15, prix=1.17, jours=None, ouverture="14:45:00",
                  fermeture="15:00:00"):
    """Un trade par jour ; dates de janvier a mars 2026 par defaut (heure d'hiver aux Etats-Unis et dans l'UE
    jusqu'au 7 mars : 14:45 serveur = 13:45 a Francfort). risk : nombre ou fonction de l'indice du trade."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(ENTETE_EXPORT)
        for i, p in enumerate(pnls):
            d = jours[i] if jours else jour_du_trade(i)
            rk = risk(i) if callable(risk) else risk
            f.write(f"{d} {fermeture},-1,{vol},{p - comm:.2f},{comm},0.00,{p:.2f},"
                    f"{d} {ouverture},{prix},{prix},{prix + 0.0016},{rk},EA\n")


def ecrire_journal(path, n, demi_spread=0.000015, glissement=0.0, jour="2026.01.05", jours=None):
    """n trades (ENTREE puis SORTIE), tous le meme jour, ou le jour jours[i] pour le i-e."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("server_time,utc_time,event,module,detail\n")
        for i in range(n):
            d = jours[i] if jours else jour
            bid = 1.17000
            ask = bid + 2 * demi_spread
            # entree en vente au bid (moins un glissement defavorable), sortie en achat a l'ask (plus le glissement)
            f.write(f"{d} 14:45:00,{d} 12:45:00,ENTREE,0,sens=VENTE lots=0.15 bid={bid:.5f} "
                    f"ask={ask:.5f} prix_execute={bid - glissement:.6f} stop=1.17160 risque_pct=0.50\n")
            f.write(f"{d} 15:00:00,{d} 13:00:00,SORTIE,0,heure de sortie du module sens=ACHAT "
                    f"bid={bid:.5f} ask={ask:.5f} prix_execute={ask + glissement:.6f}\n")


def args_suivi(trades, journal=None, depot=5000.0, **kw):
    a = types.SimpleNamespace(trades=trades, journal=journal, risque=0.5, depot=depot, contrat=100000.0,
                              sims=300, graine=1, reference=sv.REF_DEFAUT, debut=sv.DEBUT_DEFAUT,
                              fin=sv.FIN_DEFAUT, json=None, bloc=sv.BLOC_DEFAUT, devise_compte="USD",
                              entree_attendue="auto", serveur_utc_hiver=2, serveur_dst="us")
    for k, v in kw.items():
        setattr(a, k, v)
    return a


# ------------------------------------------------------------------ fonctions de base
def test_pf_et_drawdown():
    assert sv.pf([1.0, -0.5, 0.5]) == 3.0
    assert sv.pf([1.0]) == float("inf")
    # 1000 -> 1100 -> 990 : drawdown 10 % depuis le pic
    assert abs(sv.max_dd_pct([100.0, -110.0], 1000.0) - 10.0) < 1e-9
    # le drawdown maximal courant ne fait que croitre
    c = sv.dd_courant([100.0, -110.0, 50.0, 200.0, -10.0], 1000.0)
    assert [round(x, 6) for x in c[:3]] == [0.0, 10.0, 10.0]
    assert all(b >= a for a, b in zip(c, c[1:]))


class SansHasard(random.Random):
    """Blocs toujours commences au debut de la reference : le chemin simule est connu d'avance."""

    def randrange(self, *args, **kwargs):
        return 0


def test_drawdown_regle_2_calcule_comme_la_simulation():
    # equity composee en R au risque du profil : 1 R a 10 % -> 1,10 ; -1 R -> 0,99 : drawdown de 10 %
    assert [round(x, 9) for x in sv.dd_courant_r([1.0, -1.0], 10.0)] == [0.0, 10.0]
    # meme formule et meme echelle que table_dd : sur un chemin simule unique, la table des p99 est son drawdown
    ref = [0.3, -1.0, 0.25, -0.2, -1.0, 0.5, 0.1, -0.4]
    tir = sv.Tireur(ref, len(ref), SansHasard())
    assert tir.tirer(40) == ref * 5
    assert sv.table_dd(tir, 40, 0.5, 3) == sv.dd_courant_r(ref * 5, 0.5)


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


def test_tireur_bloc_1_identique_au_tirage_independant():
    ref = [0.1 * i for i in range(50)]
    a = sv.Tireur(ref, 1, random.Random(7)).tirer(30)
    b = random.Random(7).choices(ref, k=30)
    assert a == b


def test_tireur_blocs_consecutifs_et_circulaires():
    ref = list(range(10))
    tir = sv.Tireur(ref, 4, random.Random(3))
    for _ in range(200):
        x = tir.tirer(13)
        assert len(x) == 13
        # chaque bloc de 4 (le dernier tronque) suit l'ordre de la reference, en repartant au debut apres la fin
        for k in range(0, 13, 4):
            blocs = x[k:k + 4]
            assert all(b == (a + 1) % 10 for a, b in zip(blocs, blocs[1:]))
    # bloc plus long que la reference : ramene a sa longueur
    assert sv.Tireur(ref, 50, random.Random(1)).bloc == 10


def test_rapport_de_variance():
    rnd = random.Random(5)
    iid = [rnd.gauss(0, 1) for _ in range(4000)]
    assert 0.8 < sv.rapport_variance(iid, 20) < 1.2
    # regimes persistants : periodes de 100 trades a +0,5 puis -0,5, plus un bruit
    regimes = [(0.5 if (i // 100) % 2 == 0 else -0.5) + rnd.gauss(0, 1) for i in range(4000)]
    assert sv.rapport_variance(regimes, 60) > 3.0


def test_table_dd_croissante_et_plus_large_avec_les_blocs():
    ref, _ = sv.lire_reference(sv.REF_DEFAUT, sv.DEBUT_DEFAUT, sv.FIN_DEFAUT)
    t1 = sv.table_dd(sv.Tireur(ref, 1, random.Random(2)), 250, 0.5, 800)
    t60 = sv.table_dd(sv.Tireur(ref, 60, random.Random(2)), 250, 0.5, 800)
    for t in (t1, t60):
        assert all(b >= a for a, b in zip(t, t[1:])) and t[0] > 0
    # R autocorreles : les drawdowns simules par blocs sont plus grands a long horizon
    assert t60[249] > t1[249]


def test_heure_francfort_et_semaines_de_decalage():
    f = sv.heure_francfort
    assert f(datetime(2026, 1, 15, 14, 45)) == datetime(2026, 1, 15, 13, 45)    # hiver partout
    assert f(datetime(2026, 7, 15, 14, 45)) == datetime(2026, 7, 15, 13, 45)    # ete partout
    assert f(datetime(2026, 3, 10, 15, 45)) == datetime(2026, 3, 10, 13, 45)    # ete US, hiver UE (8-29 mars)
    assert f(datetime(2026, 3, 10, 14, 45)) == datetime(2026, 3, 10, 12, 45)
    assert f(datetime(2026, 10, 28, 15, 45)) == datetime(2026, 10, 28, 13, 45)  # 25 oct.-1er nov. 2026
    assert f(datetime(2021, 11, 3, 15, 45)) == datetime(2021, 11, 3, 13, 45)    # 1er-5 nov. 2021 (GUIDE)
    assert f(datetime(2006, 3, 28, 13, 45)) == datetime(2006, 3, 28, 13, 45)    # avant 2007 : UE avant US
    assert sv.minute_attendue("auto", date(2016, 6, 30)) == 14 * 60
    assert sv.minute_attendue("auto", date(2016, 7, 1)) == 13 * 60 + 45
    assert sv.minute_attendue("09:05", date(2026, 1, 1)) == 9 * 60 + 5


def test_commission_selon_la_devise_du_compte():
    t = {"vol": 0.15, "open": 1.17, "comm": -0.79}
    # compte USD : 0,79 USD sur 0,15 x 100 000 x 1,17 USD
    assert abs(sv.commission_pb(t, 100000.0, "USD") - 0.79 / (15000 * 1.17) * 1e4) < 1e-12
    # compte EUR : 0,79 EUR sur 15 000 EUR
    assert abs(sv.commission_pb(t, 100000.0, "EUR") - 0.79 / 15000 * 1e4) < 1e-12
    assert sv.commission_pb({"vol": 0.0, "open": 1.17, "comm": -0.79}, 100000.0, "USD") is None


# ------------------------------------------------------------------ journal
def test_cout_mesure_depuis_le_journal(tmp_path):
    j = tmp_path / "log.csv"
    ecrire_journal(str(j), 5, demi_spread=0.000015, glissement=0.00001)
    jr = sv.lire_journal(str(j))
    assert len(jr["jambes"]) == 10 and not jr["stops"]
    assert len(jr["effets"]) == 5 and all(abs(e) < 1e-9 for e in jr["effets"])   # memes cotes en entree et sortie
    for x in jr["jambes"]:
        mid = (x["bid"] + x["ask"]) / 2
        side = 1.0 if x["sens"] == "ACHAT" else -1.0
        cout = side * (x["px"] - mid) / mid * 1e4
        # demi-spread 0,15 point + glissement 0,1 point, defavorables dans les deux sens
        assert abs(cout - (0.000015 + 0.00001) / mid * 1e4) < 1e-9


def test_effet_brut_vente(tmp_path):
    j = tmp_path / "log.csv"
    with open(j, "w", encoding="utf-8") as f:
        f.write("server_time,utc_time,event,module,detail\n")
        f.write("t,u,ENTREE,0,sens=VENTE lots=0.15 bid=1.10000 ask=1.10002 prix_execute=1.10000 stop=1.1016 risque_pct=0.50\n")
        f.write("t,u,SORTIE,0,heure de sortie du module sens=ACHAT bid=1.09989 ask=1.09991 prix_execute=1.09991\n")
        f.write("t,u,ENTREE,0,sens=VENTE lots=0.15 bid=1.10000 ask=1.10002 prix_execute=1.10000 stop=1.1016 risque_pct=0.50\n")
        f.write("t,u,FERMEE,0,position fermee (stop ou externe) motif=SL prix_execute=1.10161 stop=1.10160\n")
    jr = sv.lire_journal(str(j))
    effets = jr["effets"]
    # milieu 1,10001 -> 1,09990 : baisse de 1,1 point, favorable a une vente
    assert len(effets) == 2 and abs(effets[0] - 0.00011 / 1.10001 * 1e4) < 1e-9
    # sortie au stop : prix execute 1,10161 pris pour le milieu -> hausse de 16 points, defavorable
    assert abs(effets[1] + 0.00160 / 1.10001 * 1e4) < 1e-9
    assert len(jr["stops"]) == 1
    # avec une fenetre, des dates illisibles sont comptees et ignorees
    jr = sv.lire_journal(str(j), (datetime(2026, 1, 1), datetime(2026, 2, 1)))
    assert jr["sans_date"] == 4 and not jr["jambes"]


# ------------------------------------------------------------------ suivi
def test_suivi_rien_a_signaler_puis_cout_trop_eleve(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    j = tmp_path / "log.csv"
    pnls = [7.0, -6.0, 8.0, -5.0, 6.0] * 12          # 60 trades, PF > 1
    ecrire_export(str(t), pnls, comm=-0.79)            # commission 0,45 pb
    ecrire_journal(str(j), 60, demi_spread=0.000015)   # + 2 x 0,128 pb -> 0,71 pb
    assert sv.suivi(args_suivi(str(t), str(j))) == 0
    out = capsys.readouterr().out
    assert "rien a signaler" in out and "toutes a l'heure prevue" in out
    ecrire_journal(str(j), 60, demi_spread=0.000015, glissement=0.00002)   # + 2 x 0,171 pb -> 1,05 pb
    assert sv.suivi(args_suivi(str(t), str(j))) == 1
    assert "cout reel" in capsys.readouterr().out


def test_suivi_esperance_effondree(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    ecrire_export(str(t), [-6.0, -5.0, 2.0] * 20)      # 60 trades tres perdants
    assert sv.suivi(args_suivi(str(t))) == 1
    out = capsys.readouterr().out
    assert "sous la bande a 95 %" in out and "deux fois de suite" in out


def test_suivi_drawdown_verifie_apres_chaque_trade(tmp_path, capsys):
    # 20 petits gains, 8 pertes de 1 R (3,9 % de drawdown au 28e trade), puis 92 petits gains : le drawdown final
    # reste sous le p99 a 120 trades, mais il a depasse le p99 de son horizon vers le 26e trade
    t = tmp_path / "trades.csv"
    s = tmp_path / "etat.json"
    ecrire_export(str(t), [5.0] * 20 + [-25.0] * 8 + [5.0] * 92)
    assert sv.suivi(args_suivi(str(t), json=str(s))) == 1
    etat = json.loads(s.read_text(encoding="utf-8"))
    assert etat["drawdown_franchissement"] is not None and 21 <= etat["drawdown_franchissement"] <= 28
    assert etat["drawdown_%"] < etat["p99_%"]     # une verification en fin de periode seulement ne verrait rien
    assert "premier franchissement au trade" in capsys.readouterr().out


MOTIF = [7.0, -6.0, 8.0, -5.0, 6.0]    # pour un risque de 25 : R = 0,28 / -0,24 / 0,32 / -0,2 / 0,24


def suivi_echelle(tmp_path, nom, pnls, echelle):
    """Export de pnls (risque de 25 par trade) dont le P&L et le risque du trade i sont multiplies par echelle(i)
    (depot ou retrait : memes R) ; rend (code, etat JSON)."""
    t = tmp_path / f"{nom}.csv"
    s = tmp_path / f"{nom}.json"
    ecrire_export(str(t), [p * echelle(i) for i, p in enumerate(pnls)], risk=lambda i: 25.0 * echelle(i))
    code = sv.suivi(args_suivi(str(t), json=str(s)))
    return code, json.loads(s.read_text(encoding="utf-8"))


def test_suivi_drawdown_insensible_a_un_depot(tmp_path):
    # pic au 25e trade, 4 pertes de 1 R, puis la suite ; second export : un depot double le capital (P&L et risque
    # doubles) apres le 25e trade, avec les memes R
    pnls = MOTIF * 5 + [-25.0] * 4 + MOTIF * 4
    code_a, a = suivi_echelle(tmp_path, "sans_depot", pnls, lambda i: 1.0)
    code_b, b = suivi_echelle(tmp_path, "depot", pnls, lambda i: 1.0 if i < 25 else 2.0)
    assert code_a == code_b == 0
    # regle 2 identique : equity composee en R au risque de 0,5 %, 4 pertes de 1 R = 1,99 % sous le p99
    for k in ("trades_avec_R", "drawdown_%", "p99_%", "drawdown_franchissement"):
        assert a[k] == b[k]
    assert abs(b["drawdown_%"] - 100.0 * (1.0 - 0.995 ** 4)) < 1e-9 and b["drawdown_franchissement"] is None
    # le drawdown en argent depuis --depot (information seulement) double : 100 puis 200 perdus depuis le pic de 5 050 ;
    # au-dessus du p99, il aurait declenche une fausse alerte avant la correction
    assert abs(a["drawdown_argent_info_%"] - 100 * 100 / 5050) < 1e-9
    assert abs(b["drawdown_argent_info_%"] - 100 * 200 / 5050) < 1e-9
    assert b["drawdown_argent_info_%"] > b["p99_%"] > b["drawdown_%"]


def test_suivi_retrait_puis_pertes_alerte_au_bon_trade(tmp_path, monkeypatch):
    # pic au 25e trade, retrait de la moitie du capital (P&L et risque divises par deux), puis 8 pertes de 1 R
    pnls = MOTIF * 5 + [-25.0] * 8 + MOTIF * 3
    echelles = {"sans_retrait": lambda i: 1.0, "retrait": lambda i: 1.0 if i < 25 else 0.5}
    # p99 simule : meme premier franchissement avec ou sans retrait, pendant la serie de pertes
    code_a, a = suivi_echelle(tmp_path, "sans_retrait", pnls, echelles["sans_retrait"])
    code_b, b = suivi_echelle(tmp_path, "retrait", pnls, echelles["retrait"])
    assert code_a == code_b == 1
    assert a["drawdown_franchissement"] == b["drawdown_franchissement"] and 26 <= b["drawdown_franchissement"] <= 33
    # en argent depuis --depot, 8 pertes de 12,5 ne font que 1,98 % : l'alerte etait manquee avant la correction
    assert abs(b["drawdown_argent_info_%"] - 100 * 100 / 5050) < 1e-9 and b["drawdown_argent_info_%"] < b["p99_%"]
    # p99 remplace par une limite fixe de 2,7 % : drawdown en R de 2,48 % apres 5 pertes (30e trade), 2,96 % apres 6
    # -> alerte au 31e trade, avec ou sans retrait ; le calcul en argent du retrait (1,98 % au plus) ne la voyait pas
    monkeypatch.setattr(sv, "table_dd", lambda tir, h, risque, sims, p=0.99: [2.7] * h)
    for nom, echelle in echelles.items():
        code, etat = suivi_echelle(tmp_path, nom + "_limite_fixe", pnls, echelle)
        assert code == 1 and etat["drawdown_franchissement"] == 31
        assert any(m.startswith("drawdown en R 2.96 % > p99 2.70 %") and m.endswith("au trade 31)")
                   for m in etat["alertes"])
    assert etat["drawdown_argent_info_%"] < 2.7


def test_journal_hors_periode(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    j = tmp_path / "log.csv"
    ecrire_export(str(t), [7.0, -6.0, 8.0, -5.0, 6.0] * 12)    # trades du 01/01/2026 au 04/03/2026
    ecrire_journal(str(j), 60)
    lignes = open(j, encoding="utf-8").read().splitlines()
    # deux jambes d'un trade anterieur (autre periode ou autre compte) : anomalie, code 2
    with open(j, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes[:1] + [x.replace("2026.01.05", "2025.12.15") for x in lignes[1:3]] + lignes[1:]) + "\n")
    assert sv.suivi(args_suivi(str(t), str(j))) == 2
    out = capsys.readouterr().out
    assert "anterieure(s) au premier trade" in out and "A EXAMINER" in out
    # deux jambes posterieures (position en cours) : simple note, code 0
    with open(j, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes + [x.replace("2026.01.05", "2026.03.20") for x in lignes[1:3]]) + "\n")
    assert sv.suivi(args_suivi(str(t), str(j))) == 0
    assert "posterieure(s) au dernier trade clos" in capsys.readouterr().out


def test_journal_coupe(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    j = tmp_path / "log.csv"
    s = tmp_path / "etat.json"
    ecrire_export(str(t), MOTIF * 12)                    # 60 trades, un par jour du 01/01/2026 au 04/03/2026
    jours = [jour_du_trade(i) for i in range(60)]
    # une ligne ENTREE par trade, a sa date : rien a signaler
    ecrire_journal(str(j), 60, jours=jours)
    assert sv.suivi(args_suivi(str(t), str(j))) == 0
    capsys.readouterr()
    # instance qui n'ecrit plus de lignes apres le 40e trade : anomalie, code 2 ; cout mesure sur 40 trades seulement
    ecrire_journal(str(j), 40, jours=jours)
    assert sv.suivi(args_suivi(str(t), str(j), json=str(s))) == 2
    out = capsys.readouterr().out
    assert "20 trade(s) sur 60 sans ligne ENTREE sur la periode de l'export" in out and "journal coupe" in out
    assert "lignes ENTREE du 2026.01.01 au 2026.02.12" in out
    assert "ne porte que sur une partie des trades (40 entree(s) sur 60)" in out
    assert "Cout mesure par aller-retour" in out and "A EXAMINER AVANT DE CONCLURE" in out
    etat = json.loads(s.read_text(encoding="utf-8"))
    assert etat["code"] == 2 and len(etat["anomalies"]) == 1 and "sans ligne ENTREE" in etat["anomalies"][0]
    base = ["suivi", "--trades", str(t), "--journal", str(j), "--risque", "0.5", "--depot", "5000", "--sims", "200"]
    assert sv.main(base) == 2
    capsys.readouterr()
    # les lignes hors de la periode de l'export (ecartees par lire_journal) ne comblent pas le manque
    with open(j, "a", encoding="utf-8") as f:
        for d in ("2025.12.15", "2026.03.20"):
            f.write(f"{d} 14:45:00,{d} 12:45:00,ENTREE,0,sens=VENTE lots=0.15 bid=1.17000 ask=1.17003 "
                    "prix_execute=1.170000 stop=1.17160 risque_pct=0.50\n")
    assert sv.suivi(args_suivi(str(t), str(j))) == 2
    out = capsys.readouterr().out
    assert "20 trade(s) sur 60 sans ligne ENTREE" in out and "anterieure(s) au premier trade" in out
    # un critere d'arret l'emporte (code 1) ; l'anomalie reste dans le verdict
    ecrire_journal(str(j), 40, glissement=0.00002, jours=jours)
    assert sv.suivi(args_suivi(str(t), str(j))) == 1
    out = capsys.readouterr().out
    assert "ARRETER ET ENQUETER -> cout reel" in out and "(et 1 anomalie(s) a examiner)" in out
    # aucune ligne ENTREE sur la periode : anomalie aussi (avant : simple note "cout reel non mesurable")
    ecrire_journal(str(j), 0)
    assert sv.suivi(args_suivi(str(t), str(j))) == 2
    assert "aucune ligne ENTREE sur la periode de l'export (60 trade(s) sans ligne ENTREE)" in capsys.readouterr().out


def test_entree_hors_heure(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    jours = [f"2026.03.{d:02d}" for d in (9, 10, 11, 12, 13, 16, 17, 18, 19, 20, 23, 24, 25, 26, 27)] * 2
    pnls = [7.0, -6.0, 8.0, -5.0, 6.0] * 6
    # semaines de decalage de mars 2026 : l'EA doit entrer a 15:45 serveur ; 14:45 serait 12:45 a Francfort
    ecrire_export(str(t), pnls, jours=jours, ouverture="15:45:02", fermeture="16:00:00")
    assert sv.suivi(args_suivi(str(t))) == 0
    capsys.readouterr()
    ecrire_export(str(t), pnls, jours=jours, ouverture="14:45:02", fermeture="15:00:00")
    assert sv.suivi(args_suivi(str(t))) == 2
    assert "hors de l'heure prevue" in capsys.readouterr().out
    assert sv.suivi(args_suivi(str(t), entree_attendue="non")) == 0


def test_trades_sans_risque_initial(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    pnls = [7.0, -6.0, 8.0, -5.0, 6.0] * 12
    ecrire_export(str(t), pnls, risk=lambda i: 0.0 if i % 20 == 0 else 25.0)    # 3 sur 60 : note
    assert sv.suivi(args_suivi(str(t))) == 0
    capsys.readouterr()
    ecrire_export(str(t), pnls, risk=lambda i: 0.0 if i % 5 == 0 else 25.0)     # 12 sur 60 : anomalie
    assert sv.suivi(args_suivi(str(t))) == 2
    assert "sans risque initial" in capsys.readouterr().out


# ------------------------------------------------------------------ codes retour
def test_fichiers_inverses_code_2(tmp_path, capsys):
    t = tmp_path / "trades.csv"
    j = tmp_path / "log.csv"
    ecrire_export(str(t), [7.0, -6.0] * 30)
    ecrire_journal(str(j), 60)
    base = ["suivi", "--risque", "0.5", "--depot", "5000", "--sims", "200"]
    assert sv.main(base + ["--trades", str(j), "--journal", str(t)]) == 2
    assert "inverses" in capsys.readouterr().err
    assert sv.main(base + ["--trades", str(t), "--journal", str(t)]) == 2       # export donne comme journal
    assert sv.main(base + ["--trades", str(tmp_path / "absent.csv")]) == 2    # fichier absent


def test_reference_trop_courte_code_2(tmp_path, capsys):
    r = tmp_path / "ref.csv"
    with open(r, "w", encoding="utf-8") as f:
        f.write("t_in,t_out,leg,r,gross_bp,net_bp,rw_bp,code,sigma,dist\n")
        for i in range(50):
            f.write(f"{1600000000 + i * 86400},{1600000900 + i * 86400},S,0.1,1,0.5,1,2,0.0008,0.003\n")
    assert sv.main(["calibrer", "--reference", str(r), "--sims", "100"]) == 2
    assert "reference trop courte" in capsys.readouterr().err


def test_options_invalides_code_2(tmp_path):
    t = tmp_path / "trades.csv"
    ecrire_export(str(t), [7.0, -6.0] * 30)
    base = ["suivi", "--trades", str(t), "--risque", "0.5", "--depot", "5000"]
    for extra in (["--devise-compte", "GBP"], ["--entree-attendue", "25:00"], ["--bloc", "0"], ["--sims", "10"]):
        with pytest.raises(SystemExit) as e:
            sv.main(base + extra)
        assert e.value.code == 2
    assert sv.main(base + ["--devise-compte", "eur", "--sims", "200"]) == 0
