#!/usr/bin/env python3
"""Essais des lecteurs Python des deux scripts MT5 du propriétaire (MesureCompte et ExporterTicks).

    python3 outils/mt5/essai/essais_lecteurs.py                 # essais rapides (quelques secondes)
    python3 outils/mt5/essai/essais_lecteurs.py --mois-reel     # ajoute l'aller-retour sur un mois réel (AUS200, mars 2025)

Jeux d'essai, écrits par les VRAIS scripts dans le MetaTrader 5 d'essai, hors ligne, sur des symboles personnalisés
fabriqués (aucun compte, aucun prix du courtier) :
    exemple_mesure_hors_ligne.json          MesureCompte sur NAS100.r, E35, AUS200.x ; CHINAH absent
    exemple_ScalpIA_ticks/ESSAI_HEURE/      ExporterTicks sur un tick par demi-heure, du 20/10 au 10/11/2025
                                            (les deux passages à l'heure d'hiver, européen puis américain)
Les valeurs d'un compte connecté sont FABRIQUÉES par `connecter` à partir du premier fichier.
"""
from __future__ import annotations

import contextlib
import copy
import datetime as dt
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[2]
sys.path[:0] = [str(RACINE), str(ICI.parent)]

import importer_ticks_mt5 as imp  # noqa: E402
import lire_mesure_compte as lec  # noqa: E402
from labo.donnees.exness import lire_zip  # noqa: E402

MESURE = json.loads((ICI / "exemple_mesure_hors_ligne.json").read_text(encoding="utf-8"))
TICKS = ICI / "exemple_ScalpIA_ticks" / "ESSAI_HEURE"
MOIS_REEL = False


def connecter() -> dict:
    """Le fichier hors ligne, complété comme le ferait un compte démo connecté (valeurs FABRIQUÉES)."""
    d = copy.deepcopy(MESURE)
    d["compte"] = {"societe": "Fusion Markets Pty Ltd", "serveur": "FusionMarkets-Demo", "type": "demo", "devise": "USD",
                   "devise_decimales": 2, "levier": 100, "mode_marge": "ACCOUNT_MARGIN_MODE_RETAIL_HEDGING",
                   "appel_de_marge": 90, "stop_out": 20, "stop_out_mode": "pourcent", "ordres_en_attente_max": 200,
                   "trading_autorise": True, "experts_autorises": True, "couverture_autorisee": True, "fermeture_fifo": False}
    d["terminal"].update(connecte=True, ping_ms=182.4)
    d["horloge"].update(decalage_brut_s=7201, decalage_mesure_s=7200, regle_confirmee_maintenant=True)
    x = d["indices"]["NAS100"]
    x["symbole"] = "NAS100"
    x["noms_correspondants"] = [{"nom": "NAS100", "mode_trading": "SYMBOL_TRADE_MODE_FULL"},
                                {"nom": "NAS100.r", "mode_trading": "SYMBOL_TRADE_MODE_FULL"}]
    x["fiche"].update(symbole_personnalise=False, tick_valeur=0.01, tick_valeur_profit=0.01, tick_valeur_perte=0.01)
    x["marges"].update(achat_1_lot=276.0, vente_1_lot=275.99, achat_lot_min=2.76, vente_lot_min=2.76,
                       valeur_point_achat_1_lot=0.01, valeur_point_vente_1_lot=0.01)
    x["swaps"].update(mode="SYMBOL_SWAP_MODE_INTEREST_CURRENT", long=-5.91, court=1.55, jour_triple=5)
    x["dernier_tick"].update(bid=27599.2, ask=27600.0, heure_serveur="2026-12-22T05:47:46", spread_points=80)
    for k in "12345":
        x["seances_trading"][k] = [["01:00", "24:00"]] if k == "1" else [["01:00", "23:59"]]
    x["erreurs"] = []
    return d


class Base(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.t)

    def lancer(self, programme, *args):
        so, se = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
            code = programme.main([str(a) for a in args])
        return code, so.getvalue(), se.getvalue()

    def mesure(self, contenu, *args):
        f = self.t / "m.json"
        if isinstance(contenu, bytes):
            f.write_bytes(contenu)
        else:
            f.write_text(contenu if isinstance(contenu, str) else json.dumps(contenu), encoding="utf-8")
        return self.lancer(lec, f, *args)


class LectureMesure(Base):
    def test_fichier_ecrit_par_mt5(self):
        code, sortie, _ = self.mesure(MESURE)
        self.assertEqual(code, 0)
        self.assertIn("n'était PAS connecté", sortie)
        self.assertIn("ABSENT chez ce courtier", sortie)

    def test_compte_connecte(self):
        code, sortie, _ = self.mesure(connecter())
        self.assertEqual(code, 0)
        nas = sortie.split("\nNAS100\n")[1].split("\nE35\n")[0]
        self.assertIn("nouveau   lot_min : 0,01 lots", nas)
        self.assertNotIn("CONTREDIT symbole_fusion", nas)
        self.assertIn("levier réel sur cet indice : 1:100", nas)
        self.assertIn("un mouvement de 1,00 sur l'indice vaut 1 pour 1 lot", nas)
        self.assertIn("CONTREDIT, plus cher de 88 %", nas)              # spread fabriqué : 1,50 contre 0,80 annoncé
        self.assertIn("01:00-23:59 ; attendu 01:00-23:59 : confirmé", nas)
        self.assertIn("lundi : 01:00-24:00", nas)
        self.assertIn("proche : le swap change chaque jour", nas)        # -5,91 % par an = -4,53 par nuit
        self.assertNotIn("CONTREDIT triple_swap", nas)

    def test_ecrire_propose_sans_toucher_a_la_config(self):
        avant = {p.name: p.read_bytes() for p in lec.CONFIG.iterdir() if p.is_file()}
        code, _, _ = self.mesure(connecter(), "--ecrire", self.t / "propose")
        self.assertEqual(code, 0)
        self.assertEqual(avant, {p.name: p.read_bytes() for p in lec.CONFIG.iterdir() if p.is_file()})
        p = {f.name: json.loads(f.read_text(encoding="utf-8")) for f in (self.t / "propose").iterdir()}
        self.assertEqual(set(p), {"indices_fusion.mesure.json", "horaires_fusion.mesure.json", "spreads_par_heure.mesure.json"})
        ind = p["indices_fusion.mesure.json"]["indices"]
        self.assertEqual((ind["NAS100"]["lot_min"], ind["NAS100"]["stops_level"], ind["NAS100"]["triple_swap"]), (0.01, 0, "vendredi"))
        self.assertIsNone(ind["CHINAH"]["lot_min"])                      # absent : rien d'inventé
        self.assertNotIn("mesure", ind["CHINAH"])
        hor = p["horaires_fusion.mesure.json"]["indices"]
        config = json.loads((lec.CONFIG / "horaires_fusion.json").read_text(encoding="utf-8"))["indices"]
        self.assertEqual(hor["NAS100"], config["NAS100"])
        self.assertEqual(hor["E35"], {"hiver": [["00:00", "24:00"]], "ete": config["E35"]["ete"]})
        self.assertEqual(p["spreads_par_heure.mesure.json"]["indices"]["NAS100"]["heure_serveur"]["1"]["median"], 0.95)

    def test_ecrire_refuse_labo_config(self):
        self.assertEqual(self.mesure(connecter(), "--ecrire", lec.CONFIG)[0], 2)

    def test_secrets_refuses_sans_repeter_la_valeur(self):
        cas = []
        for cle in ("login", "ACCOUNT_LOGIN", "numero_compte", "numero_de_compte", "nom_titulaire", "account name", "mot_de_passe"):
            d = connecter()
            d["compte"][cle] = "87654321"
            cas.append(d)
            d = connecter()
            d["terminal"][cle] = "87654321"                              # caché ailleurs que dans « compte »
            cas.append(d)
        d = connecter()
        d["compte"]["serveur"] = "FusionMarkets-Demo 87654321"
        cas.append(d)
        d = connecter()
        d["compte"]["divers"] = 87654321
        cas.append(d)
        d = connecter()
        d["dossier"] = "C:\\Users\\87654321\\AppData"
        cas.append(d)
        for d in cas:
            code, so, se = self.mesure(d)
            self.assertEqual(code, 3)
            self.assertIn("REFUSÉ", se)
            self.assertNotIn("87654321", so + se)
        # même tronqué, un fichier avec un numéro est refusé pour cette raison
        self.assertEqual(self.mesure(json.dumps(cas[0])[:2000])[0], 3)

    def test_tronque_a_tous_les_endroits(self):
        texte = json.dumps(connecter(), indent=1)
        for n in range(0, len(texte.rstrip()) - 1, 997):
            code, _, se = self.mesure(texte[:n])
            self.assertEqual(code, 1, n)
            self.assertIn("ERREUR", se)

    def test_messages_clairs(self):
        d = connecter()
        d["indices"]["NAS100"]["fiche"]["lot_min"] = "0.01"
        del d["indices"]["NAS100"]["marges"]["achat_1_lot"]
        code, _, se = self.mesure(d)
        self.assertEqual(code, 1)
        self.assertIn("indices.NAS100.fiche.lot_min : un nombre attendu, trouvé : un nombre écrit entre guillemets", se)
        self.assertIn("indices.NAS100.marges.achat_1_lot : champ absent", se)
        for contenu in (b"", b"\x80\x81\x82", b"[1,2]", b"{}", b'{"format": "ScalpIA_mesure_compte", "version": 2}', b"NaN"):
            self.assertEqual(self.mesure(contenu)[0], 1, contenu)
        self.assertEqual(self.lancer(lec, self.t / "nexiste_pas.json")[0], 1)

    def test_jamais_de_plantage(self):
        """Chaque valeur du fichier est tour à tour supprimée puis remplacée par des valeurs absurdes."""
        d = connecter()
        d["indices"] = {k: d["indices"][k] for k in ("NAS100", "CHINAH")}
        for h in range(3, 24):                                          # moins d'heures : essai plus rapide
            d["indices"]["NAS100"]["ticks"]["par_heure_utc"][str(h)] = None
        chemins = []

        def parcourir(o, c):
            for k, v in list(o.items() if isinstance(o, dict) else enumerate(o)):
                chemins.append(c + [k])
                if isinstance(v, (dict, list)):
                    parcourir(v, c + [k])

        parcourir(d, [])
        essais = 0
        for c in chemins:
            for valeur in ("SUPPRIMER", None, "texte", 0, -1.5, True, [], {}, [[1, 2]]):
                e = copy.deepcopy(d)
                o = e
                for k in c[:-1]:
                    o = o[k]
                if valeur == "SUPPRIMER":
                    del o[c[-1]]
                else:
                    o[c[-1]] = valeur
                with self.subTest(chemin=c, valeur=valeur):
                    self.assertIn(self.mesure(e, "--ecrire", self.t / "p")[0], (0, 1, 3))
                essais += 1
        self.assertGreater(essais, 1000)


class ImportTicks(Base):
    def copie(self) -> Path:
        d = self.t / "ticks"
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(TICKS, d)
        return d

    def info(self, d: Path, **heure) -> dict:
        f = next(d.glob("*_info.json"))
        i = json.loads(f.read_text())
        i["heure"].update(heure)
        f.write_text(json.dumps(i))
        return i

    def test_heure_contre_la_base_des_fuseaux(self):
        """La conversion est comparée à zoneinfo, qui ne partage rien avec outils/temps.py ni avec le script MQL5."""
        def attendu(ms, zone, heures):
            local = dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=int(ms)) - dt.timedelta(hours=heures)
            u = local.replace(tzinfo=ZoneInfo(zone), fold=0).astimezone(dt.timezone.utc)
            return round((u - dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)).total_seconds() * 1000)
        t0 = 1546300800000                                               # 2019-01-01, un point toutes les 7 h 13 min, 9 ans
        points = np.arange(t0, t0 + 9 * 366 * 86400000, (7 * 60 + 13) * 60000)
        for regle, zone, heures in (("new_york_7", "America/New_York", 7), ("europe_est", "Europe/Paris", 1)):
            calcule = imp.vers_utc_ms(points, (regle, 0))
            faux = [int(p) for p, c in zip(points, calcule) if c != attendu(p, zone, heures)]
            self.assertEqual(faux, [])
        # colonne UTC écrite par le vrai script MQL5, autour des deux changements d'heure d'automne
        n = 0
        for f in TICKS.glob("*.csv"):
            x, rejets = imp.lire_csv(f)
            self.assertEqual(rejets, 0)
            for u, s in zip(x["utc"], x["serveur"]):
                self.assertEqual(int(u), attendu(s, "America/New_York", 7))
                n += 1
        self.assertEqual(n, 1008)

    def test_import_simple(self):
        code, _, se = self.lancer(imp, TICKS, "--sortie", self.t / "s", "--s1")
        self.assertEqual((code, se), (0, ""))
        t, b, a, rejets = lire_zip(self.t / "s/brut/ESSAI_HEURE/Fusion_ESSAI_HEURE_2025_10.zip")
        x, _ = imp.lire_csv(TICKS / "ESSAI_HEURE_2025_10.csv")
        self.assertTrue(np.array_equal(t, x["utc"]) and np.array_equal(b, x["bid"]) and np.array_equal(a, x["ask"]))
        r = json.loads((self.t / "s/brut/ESSAI_HEURE/resume_import.json").read_text(encoding="utf-8"))
        self.assertEqual(r["ticks_ecrits"], 1008)
        self.assertTrue((self.t / "s/s1/ESSAI_HEURE/2025_10.npz").exists())

    def test_regle_contredite(self):
        self.assertEqual(self.lancer(imp, TICKS, "--sortie", self.t / "s", "--regle", "europe_est")[0], 1)
        code, so, _ = self.lancer(imp, TICKS, "--sortie", self.t / "s", "--regle", "europe_est", "--forcer")
        self.assertEqual(code, 0)
        self.assertIn("346 ticks n'ont pas la même heure UTC", so)       # du 26/10 04:00 (serveur) au 02/11 09:00
        d = self.copie()
        self.info(d, decalage_mesure_s=10800)                            # serveur à UTC+3 en décembre : pas New York + 7
        code, _, se = self.lancer(imp, d, "--sortie", self.t / "s")
        self.assertEqual(code, 1)
        self.assertIn("+10800", se)
        d = self.copie()
        self.info(d, decalage_mesure_s=7200)
        code, so, _ = self.lancer(imp, d, "--sortie", self.t / "s")
        self.assertEqual(code, 0)
        self.assertNotIn("pas été mesuré", so)

    def modifier(self, d: Path, f) -> None:
        """Change les lignes du mois d'octobre et met à jour ce qu'annonce _info.json."""
        c = d / "ESSAI_HEURE_2025_10.csv"
        lignes = c.read_text().splitlines()
        lignes = [lignes[0]] + f(lignes[1:])
        c.write_bytes(("\r\n".join(lignes) + "\r\n").encode())
        g = next(d.glob("*_info.json"))
        i = json.loads(g.read_text())
        i["mois"][0].update(octets=c.stat().st_size, ticks=len(lignes) - 1)
        g.write_text(json.dumps(i))

    def test_defauts_comptes(self):
        d = self.copie()

        def abimer(l):
            q = [x.split(",") for x in l]
            q[10][2] = "0.00"                                            # sans bid
            q[20][3] = q[20][2]                                          # spread nul
            q[30][3] = "900.00"                                          # spread négatif
            q[40][4] = "24"                                              # dernier prix et volume seulement
            q[50], q[51] = q[51], q[50]                                  # hors ordre
            q.insert(60, list(q[59]))                                    # doublon exact
            l = [",".join(x) for x in q]
            l[70] = "ceci n'est pas un tick"
            return l
        self.modifier(d, abimer)
        code, so, se = self.lancer(imp, d, "--sortie", self.t / "s")
        self.assertEqual((code, se), (0, ""))
        r = json.loads((self.t / "s/brut/ESSAI_HEURE/resume_import.json").read_text(encoding="utf-8"))
        self.assertEqual((r["sans_prix"], r["sans_bid_ni_ask"], r["lignes_rejetees"], r["reculs_serveur"]), (1, 1, 1, 1))
        m = r["mois"][0]
        self.assertEqual((m["spreads_nuls"], m["spreads_negatifs"], m["hors_ordre"], m["doublons_exacts"]), (1, 1, 1, 1))
        self.assertEqual(m["ticks"], 582 + 1 - 3)

    def test_fichiers_abimes(self):
        def tronquer(d): (d / "ESSAI_HEURE_2025_10.csv").write_bytes((d / "ESSAI_HEURE_2025_10.csv").read_bytes()[:-9])
        def supprimer(d): (d / "ESSAI_HEURE_2025_11.csv").unlink()
        def entete(d): self.modifier(d, lambda l: l); f = d / "ESSAI_HEURE_2025_10.csv"; f.write_bytes(f.read_bytes()[5:])
        def sans_info(d): next(d.glob("*_info.json")).unlink()
        def info_coupe(d): f = next(d.glob("*_info.json")); f.write_bytes(f.read_bytes()[:700])
        def info_type(d): f = next(d.glob("*_info.json")); f.write_text(f.read_text().replace('"decimales": 2', '"decimales": "2"'))
        def utc_modifie(d): self.modifier(d, lambda l: ["1" + l[0][1:].replace("0", "1", 1)] + l[1:])
        for f in (tronquer, supprimer, entete, sans_info, info_coupe, info_type, utc_modifie):
            with self.subTest(cas=f.__name__):
                d = self.copie()
                f(d)
                code, _, se = self.lancer(imp, d, "--sortie", self.t / "s")
                self.assertEqual(code, 1)
                self.assertIn("ERREUR", se)

    def test_sortie_donnees_refusee(self):
        for s in ("donnees", "donnees/brut", "donnees/scelle/brut"):
            self.assertEqual(self.lancer(imp, TICKS, "--sortie", RACINE / s)[0], 2)

    def test_zone_scellee_rangee_a_part(self):
        """Un export de juillet 2026 (zone scellée) va dans scelle/, sans couche à une seconde."""
        d = self.t / "ticks"
        d.mkdir()
        x, _ = imp.lire_csv(TICKS / "ESSAI_HEURE_2025_10.csv")
        s = x["serveur"] + 260 * 86400000                                # du 7 au 19 juillet 2026
        u = s - 3 * 3600000
        c = d / "ESSAI_HEURE_2026_07.csv"
        c.write_bytes((imp.ENTETE + "\r\n" + "".join(f"{a},{b},{q:.2f},{r:.2f},6\r\n" for a, b, q, r in
                                                     zip(u, s, x["bid"], x["ask"]))).encode())
        i = json.loads(next(TICKS.glob("*_info.json")).read_text())
        i["mois"] = [{"mois": "2026-07", "etat": "complet", "ticks": len(s), "octets": c.stat().st_size, "jours_vides": []}]
        (d / "ESSAI_HEURE_info.json").write_text(json.dumps(i))
        code, so, se = self.lancer(imp, d, "--sortie", self.t / "s", "--s1")
        self.assertEqual((code, se), (0, ""))
        self.assertIn("ZONE SCELLÉE", so)
        self.assertTrue((self.t / "s/scelle/brut/ESSAI_HEURE/Fusion_ESSAI_HEURE_2026_07.zip").exists())
        self.assertFalse((self.t / "s/s1").exists())

    def test_aller_retour_mois_reel(self):
        """Mars 2025, AUS200 (Exness, zone de recherche) : UTC -> heure du serveur -> CSV -> import -> même mois."""
        if not MOIS_REEL:
            self.skipTest("lancer avec --mois-reel")
        from labo.donnees.acces import lire_ticks
        t, bid, ask, _ = lire_ticks("AUS200", 2025, 3, motif="essai aller-retour de l'importeur MT5")
        fuseau = ZoneInfo("America/New_York")                            # aller fait avec zoneinfo, retour avec outils/temps
        heures = {h: int(dt.datetime.fromtimestamp(h * 3600, fuseau).utcoffset().total_seconds()) for h in np.unique(t // 3600000).tolist()}
        serveur = t + (np.array([heures[h] for h in (t // 3600000).tolist()]) + 7 * 3600) * 1000
        self.assertEqual(np.unique(serveur - t).tolist(), [7200000, 10800000])     # le mois contient le changement d'heure
        d = self.t / "ticks"
        d.mkdir()
        c = d / "AUS200_2025_03.csv"
        with open(c, "w", newline="") as f:
            f.write(imp.ENTETE + "\r\n")
            f.writelines(f"{a},{b},{p:.2f},{q:.2f},6\r\n" for a, b, p, q in zip(t.tolist(), serveur.tolist(), bid.tolist(), ask.tolist()))
        i = json.loads(next(TICKS.glob("*_info.json")).read_text())
        i.update(symbole="AUS200", nom_de_fichier="AUS200", ticks=len(t))
        i["mois"] = [{"mois": "2025-03", "etat": "complet", "ticks": len(t), "octets": c.stat().st_size, "jours_vides": []}]
        (d / "AUS200_info.json").write_text(json.dumps(i))
        code, _, se = self.lancer(imp, d, "--sortie", self.t / "s", "--s1")
        self.assertEqual((code, se), (0, ""))
        t2, b2, a2, _ = lire_zip(self.t / "s/brut/AUS200/Fusion_AUS200_2025_03.zip")
        self.assertTrue(np.array_equal(t, t2) and np.array_equal(bid, b2) and np.array_equal(ask, a2))
        x = np.load(self.t / "s/s1/AUS200/2025_03.npz")
        y = np.load(RACINE / "donnees/s1/AUS200/2025_03.npz")
        for k in y.files:
            self.assertTrue(np.array_equal(x[k], y[k]), k)
        print(f"\nmois réel : {len(t)} ticks identiques, {len(y['sec'])} secondes identiques")


if __name__ == "__main__":
    MOIS_REEL = "--mois-reel" in sys.argv
    unittest.main(argv=[a for a in sys.argv if a != "--mois-reel"], verbosity=1)
