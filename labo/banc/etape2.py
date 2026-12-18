"""Étape 2 — banc d'essai commun aux indices : mesures heure par heure, signaux simples, modèle d'IA simple.

    python3 -m labo.banc.etape2 mesures  USTEC [...]            -> rapports/etape2/mesures/<SYM>.json
    python3 -m labo.banc.etape2 signaux  USTEC [...]            -> rapports/etape2/signaux/<SYM>.json
    python3 -m labo.banc.etape2 ia       USTEC [...] [--protocole long|court] [--fils 2]
                                                                -> rapports/etape2/ia/<SYM>_<protocole>.json

Marche en avant (jamais de réglage sur la période de test) :
  protocole « long »  (indices avec l'historique complet) : années de test 2021, 2022, 2023, 2024, 2025 ; pour chacune,
                      tout ce qui précède sert à apprendre, les 6 derniers mois de cet apprentissage servent à valider.
  protocole « court » (les 13 indices, mêmes dates) : quatre périodes de test en 2025 (trois trimestres, puis octobre
                      et novembre) ; apprentissage depuis 2024-03, les 2 derniers mois servent à valider.
Sélection glissante : le réglage utilisé sur une période de test est celui qui a le meilleur score sur la validation
du pli et sur les périodes de test PRÉCÉDENTES (déjà hors échantillon) ; aucun réglage gagnant -> pas de trade.
Un jour d'isolement sépare apprentissage, validation et test. Tous les essais sont comptés dans le rapport (`essais`).
Les chiffres de ce banc servent à CLASSER ; le score officiel du premier vient du moteur et du juge (labo/banc/officiel.py).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import couts, horaires  # noqa: E402
from labo.banc import calculs, jeu, modele, signaux  # noqa: E402
from outils import empreintes, stats  # noqa: E402

DOSSIER = RACINE / "rapports" / "etape2"
TRADES = [(2.0, 2.0, 600), (4.0, 4.0, 1800), (8.0, 8.0, 7200)]         # (objectif, stop) en unités, durée max en secondes
FIN_RECHERCHE = "2025-11"
ISOLEMENT_S = 86400


def _s(iso: str) -> int:
    return int((_dt.date.fromisoformat(iso) - _dt.date(1970, 1, 1)).days) * 86400


def source(sym: str) -> str:
    return couts.config()["symboles"][sym].get("source", "exness")


def debut_donnees(sym: str) -> str:
    return "2019-08" if source(sym) == "exness" else "2024-03"


def plis(sym: str, protocole: str) -> list[dict]:
    """Liste des plis : bornes (secondes Unix) de l'apprentissage, de la validation et du test."""
    res = []
    if protocole == "court":
        for nom, v0, t0, t1 in (("2025T1", "2024-11-01", "2025-01-01", "2025-04-01"), ("2025T2", "2025-02-01", "2025-04-01", "2025-07-01"),
                                ("2025T3", "2025-05-01", "2025-07-01", "2025-10-01"), ("2025T4", "2025-08-01", "2025-10-01", "2025-12-01")):
            res.append({"nom": nom, "ajust": (_s("2024-03-01"), _s(v0) - ISOLEMENT_S), "valid": (_s(v0), _s(t0) - ISOLEMENT_S),
                        "test": (_s(t0), _s(t1))})
        return res
    if source(sym) != "exness":
        raise ValueError(f"{sym} : pas d'historique long, utiliser le protocole court")
    for an in (2021, 2022, 2023, 2024, 2025):
        res.append({"nom": str(an), "ajust": (_s("2019-08-01"), _s(f"{an - 1}-07-01") - ISOLEMENT_S),
                    "valid": (_s(f"{an - 1}-07-01"), _s(f"{an}-01-01") - ISOLEMENT_S),
                    "test": (_s(f"{an}-01-01"), _s(f"{an + 1}-01-01") if an < 2025 else _s("2025-12-01"))})
    return res


def _masque(t: np.ndarray, bornes: tuple[int, int]) -> np.ndarray:
    return (t >= bornes[0]) & (t < bornes[1])


def jours_de(d: dict, masque: np.ndarray, min_decisions: int = 1) -> np.ndarray:
    u, n = np.unique(d["jour"][masque], return_counts=True)
    return u[n >= min_decisions].astype(np.int64)


def _ecrire(chemin: Path, res: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


# ------------------------------------------------------------------ mesures descriptives
def mesures(sym: str) -> dict:
    """Coût réel heure par heure, mouvement exploitable, occasions par jour (avec un devin parfait)."""
    d = jeu.charger(sym, debut_donnees(sym), FIN_RECHERCHE)
    X = d["X"]
    col = {n: i for i, n in enumerate(d["noms"])}
    t = d["t_dec"]
    heure = (X[:, col["min_jour"]] // 60).astype(np.int64)
    cs = X[:, col["cout_sigma"]].astype(np.float64)
    sig_pb = np.exp(X[:, col["l_sigma_pb"]].astype(np.float64))
    spread_pb = 2.0 * d["demi"].astype(np.float64) / d["prix"].astype(np.float64) * 1e4
    recent = t >= _s("2024-03-01")
    jours = jours_de(d, np.ones(t.shape[0], bool))
    jours_recents = jours_de(d, recent)
    res = {"symbole": sym, "fusion": horaires.nom_fusion(sym), "source": source(sym), "periode": [debut_donnees(sym), FIN_RECHERCHE],
           "n_decisions": int(t.shape[0]), "n_jours": int(jours.shape[0]), "minutes_ouvertes_par_jour": float(t.shape[0] / max(1, jours.shape[0])),
           "prix_median_recent": float(np.median(d["prix"][recent])), "spread_pb_median_recent": float(np.median(spread_pb[recent])),
           "sigma_1min_pb_median_recent": float(np.median(sig_pb[recent])), "cout_sur_sigma_median_recent": float(np.median(cs[recent])),
           "cout_sur_sigma_median": float(np.median(cs))}
    # heure par heure (période récente commune à tous les indices : depuis 2024-03)
    par_heure = []
    for h in range(24):
        m = recent & (heure == h)
        if m.sum() < 500:
            continue
        par_heure.append({"heure_serveur": h, "n": int(m.sum()), "spread_pb": float(np.median(spread_pb[m])),
                          "sigma_1min_pb": float(np.median(sig_pb[m])), "cout_sur_sigma": float(np.median(cs[m]))})
    res["par_heure"] = par_heure
    # mouvement exploitable et occasions : pour chaque trade type, avec un devin qui choisit toujours le bon sens
    devin = []
    for (tp, sl, duree) in TRADES:
        c = modele.cibles(d, tp, sl, duree)
        ok = c["ok"] & recent
        u = d["unite"].astype(np.float64)
        sp = 2.0 * d["demi"].astype(np.float64)
        mieux = np.maximum(c["pa"], c["pv"])
        hasard = 0.5 * (c["pa"] + c["pv"])
        # occasion = le bon sens gagne au moins 3 fois le spread, net ; comptées sans chevauchement
        occasion = ok & (mieux >= 3.0 * sp)
        duree_m = np.where(c["pa"] >= c["pv"], c["da"], c["dv"])
        pris = calculs.une_a_la_fois(t, duree_m, occasion)
        devin.append({"objectif": tp, "stop": sl, "duree_s": duree,
                      "hasard_en_unites": float(np.mean(hasard[ok] / u[ok])), "hasard_en_spreads": float(np.mean(hasard[ok] / sp[ok])),
                      "devin_en_unites": float(np.mean(mieux[ok] / u[ok])), "devin_en_spreads": float(np.mean(mieux[ok] / sp[ok])),
                      "part_decisions_occasion": float(occasion.sum() / max(1, ok.sum())),
                      "occasions_par_jour_sans_chevauchement": float(pris.sum() / max(1, jours_recents.shape[0])),
                      "duree_moyenne_s": float(np.mean(duree_m[ok]))})
    res["devin"] = devin
    return res


# ------------------------------------------------------------------ banc de signaux simples
def banc_signaux(sym: str, protocole: str) -> dict:
    d = jeu.charger(sym, debut_donnees(sym), FIN_RECHERCHE)
    t = d["t_dec"]
    regles = signaux.regles(d["X"], d["noms"])
    filtres = {f: signaux.filtre(d["X"], d["noms"], f) for f in signaux.FILTRES}
    jours_tous = jours_de(d, np.ones(t.shape[0], bool))
    gains: dict[tuple, np.ndarray] = {}
    nb: dict[tuple, tuple] = {}
    for (tp, sl, duree) in TRADES:
        c = modele.cibles(d, tp, sl, duree)
        for nom, (famille, sens) in regles.items():
            for nf, mf in filtres.items():
                cand = c["ok"] & mf & (sens != 0)
                if cand.sum() < 200:
                    continue
                dur = np.where(sens > 0, c["da"], c["dv"])
                pris = calculs.une_a_la_fois(t, dur, cand)
                k = np.where(pris)[0]
                pnl = np.where(sens[k] > 0, c["pa"][k], c["pv"][k])
                r = calculs.rendement({"prix": d["prix"][k], "unite": d["unite"][k]}, pnl, sl)
                cle = (nom, nf, tp, sl, duree)
                gains[cle] = (d["jour"][k].astype(np.int64), r)
                nb[cle] = famille
    res = {"symbole": sym, "protocole": protocole, "n_variantes": len(gains), "plis": []}
    hors = {"jours": [], "gains": []}
    for pli in plis(sym, protocole):
        m_app = _masque(t, (pli["ajust"][0], pli["valid"][1]))
        m_test = _masque(t, pli["test"])
        j_app = jours_de(d, m_app)
        j_test = jours_de(d, m_test)
        if j_app.shape[0] < 20 or j_test.shape[0] < 20:
            continue
        meilleur, score_m = None, 0.0
        positifs_test = 0
        lignes = []
        for cle, (jj, r) in gains.items():
            ma = np.isin(jj, j_app)
            mt = np.isin(jj, j_test)
            ga = calculs.gains_du_jour(jj[ma], r[ma], j_app)
            gt = calculs.gains_du_jour(jj[mt], r[mt], j_test)
            positifs_test += gt.mean() > 0
            lignes.append((cle, float(ga.mean()), float(gt.mean()), int(ma.sum()), int(mt.sum())))
            if ga.mean() > 0 and ma.sum() >= 100:
                sc = stats.borne_basse(ga)
                if sc > score_m:
                    meilleur, score_m = cle, sc
        if meilleur is None:
            g_test = np.zeros(j_test.shape[0])
            choix = None
            r_test = np.zeros(0)
        else:
            jj, r = gains[meilleur]
            mt = np.isin(jj, j_test)
            g_test = calculs.gains_du_jour(jj[mt], r[mt], j_test)
            r_test = r[mt]
            choix = {"regle": meilleur[0], "famille": nb[meilleur], "filtre": meilleur[1], "objectif": meilleur[2], "stop": meilleur[3],
                     "duree_s": meilleur[4], "score_apprentissage_pb": score_m * 1e4}
        lignes.sort(key=lambda x: -x[1])
        res["plis"].append({"pli": pli["nom"], "jours_test": int(j_test.shape[0]), "choix": choix,
                            "test": calculs.resume(g_test, r_test), "variantes_gagnantes_en_test": int(positifs_test),
                            "dix_meilleures_en_apprentissage": [
                                {"regle": c[0], "filtre": c[1], "objectif": c[2], "stop": c[3], "duree_s": c[4],
                                 "gain_jour_apprentissage_pb": a * 1e4, "gain_jour_test_pb": b * 1e4, "trades_test": nt}
                                for (c, a, b, na, nt) in lignes[:10]]})
        hors["jours"] += [int(x) for x in j_test]
        hors["gains"] += [float(x) for x in g_test]
    g = np.asarray(hors["gains"])
    res["hors_echantillon"] = {"jours": hors["jours"], "gains": hors["gains"],
                               "score_pb": stats.borne_basse(g) * 1e4 if g.shape[0] >= 2 else None,
                               "gain_jour_pb": float(g.mean()) * 1e4 if g.shape[0] else None, "n_jours": int(g.shape[0])}
    res["essais"] = len(gains) * len(res["plis"])
    return res


# ------------------------------------------------------------------ modèle d'IA simple
def banc_ia(sym: str, protocole: str, fils: int = 2) -> dict:
    d = jeu.charger(sym, debut_donnees(sym), FIN_RECHERCHE)
    t = d["t_dec"]
    col = {n: i for i, n in enumerate(d["noms"])}
    heure = (d["X"][:, col["min_jour"]] // 60).astype(np.int64)
    cib = {tr: modele.cibles(d, *tr) for tr in TRADES}
    reglages = [(tr, q) for tr in TRADES for q in modele.QUANTILES]
    res = {"symbole": sym, "protocole": protocole, "plis": [], "trades_types": [list(x) for x in TRADES], "quantiles": list(modele.QUANTILES)}
    passe = {rg: [] for rg in reglages}                      # gains du jour des périodes de test précédentes, par réglage
    cumul = {rg: {"g": [], "r": []} for rg in reglages}     # tout le hors échantillon, par réglage (vue sans sélection)
    hors = {"jours": [], "gains": []}
    tous_r, toutes_heures = [], []
    essais = 0
    for pli in plis(sym, protocole):
        m_aj, m_va, m_te = _masque(t, pli["ajust"]), _masque(t, pli["valid"]), _masque(t, pli["test"])
        j_va, j_te = jours_de(d, m_va), jours_de(d, m_te)
        if m_aj.sum() < 20000 or j_va.shape[0] < 15 or j_te.shape[0] < 20:
            res["plis"].append({"pli": pli["nom"], "ecarte": "pas assez de données", "lignes_apprentissage": int(m_aj.sum()),
                                "jours_validation": int(j_va.shape[0]), "jours_test": int(j_te.shape[0])})
            continue
        iv, it = np.where(m_va)[0], np.where(m_te)[0]
        ligne = {"pli": pli["nom"], "jours_validation": int(j_va.shape[0]), "jours_test": int(j_te.shape[0]), "modeles": [], "grille": []}
        g_va, g_te, tr_te, nb_va = {}, {}, {}, {}
        for tr in TRADES:
            c = cib[tr]
            t0 = time.time()
            m, cout = modele.entrainer(d, c, m_aj, m_va, fils=fils)
            sv, av = modele.avantage(d, m, cout, m_va)
            st, at = modele.avantage(d, m, cout, m_te)
            for q in modele.QUANTILES:
                seuil = float(np.quantile(av, q))
                xv = modele.trades(d, c, iv, sv, av, seuil)
                xt = modele.trades(d, c, it, st, at, seuil)
                rg = (tr, q)
                g_va[rg] = calculs.gains_du_jour(xv["jour"], xv["r"], j_va)
                g_te[rg] = calculs.gains_du_jour(xt["jour"], xt["r"], j_te)
                tr_te[rg] = xt
                nb_va[rg] = int(xv["r"].shape[0])
            ligne["modeles"].append({"trade": list(tr), "arbres": int(m.best_iteration or 0), "cout_a_b": list(cout), "duree_s": round(time.time() - t0, 1),
                                     "importance": sorted(((float(g), n) for g, n in zip(m.feature_importance("gain"), list(d["noms"]) + ["cote"])), reverse=True)[:12]})
        # sélection glissante : meilleur score sur (périodes de test précédentes + validation du pli)
        choix, score_choix = None, 0.0
        for rg in reglages:
            essais += 1
            echantillon = np.concatenate(passe[rg] + [g_va[rg]])
            sc = stats.borne_basse(echantillon)
            ligne["grille"].append({"trade": list(rg[0]), "quantile": rg[1], "selection_score_pb": sc * 1e4, "selection_gain_jour_pb": float(echantillon.mean()) * 1e4,
                                    "selection_jours": int(echantillon.shape[0]), "validation_trades": nb_va[rg],
                                    "test": calculs.resume(g_te[rg], tr_te[rg]["r"])})
            if nb_va[rg] >= modele.MIN_TRADES_VALIDATION and sc > score_choix:
                choix, score_choix = rg, sc
        if choix is None:
            g, r, k = np.zeros(j_te.shape[0]), np.zeros(0), np.zeros(0, np.int64)
            ligne["choix"] = None
        else:
            g, r, k = g_te[choix], tr_te[choix]["r"], tr_te[choix]["k"]
            ligne["choix"] = {"trade": list(choix[0]), "quantile": choix[1], "selection_score_pb": score_choix * 1e4}
        ligne["test"] = calculs.resume(g, r)
        res["plis"].append(ligne)
        for rg in reglages:
            passe[rg].append(g_te[rg])
            cumul[rg]["g"].append(g_te[rg])
            cumul[rg]["r"].append(tr_te[rg]["r"])
        hors["jours"] += [int(x) for x in j_te]
        hors["gains"] += [float(x) for x in g]
        tous_r.append(r)
        toutes_heures.append(heure[k])
    g = np.asarray(hors["gains"])
    r = np.concatenate(tous_r) if tous_r else np.zeros(0)
    hh = np.concatenate(toutes_heures) if toutes_heures else np.zeros(0, np.int64)
    res["hors_echantillon"] = {"jours": hors["jours"], "gains": hors["gains"], **calculs.resume(g, r)}
    res["sans_selection"] = [{"trade": list(rg[0]), "quantile": rg[1], **calculs.resume(np.concatenate(v["g"]), np.concatenate(v["r"]))}
                             for rg, v in cumul.items() if v["g"]]
    res["par_heure"] = [{"heure_serveur": int(h), "trades": int((hh == h).sum()), "gain_total_pb": float(r[hh == h].sum()) * 1e4,
                         "gain_par_trade_pb": float(r[hh == h].mean()) * 1e4} for h in range(24) if (hh == h).sum() > 0]
    res["essais"] = essais
    return res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("commande", choices=("mesures", "signaux", "ia"))
    p.add_argument("symboles", nargs="+")
    p.add_argument("--protocole", default=None, choices=("long", "court"))
    p.add_argument("--fils", type=int, default=2)
    p.add_argument("--sortie", default=None, help="fichier de sortie (un seul symbole)")
    a = p.parse_args()
    for sym in a.symboles:
        t0 = time.time()
        protocole = a.protocole or ("long" if source(sym) == "exness" else "court")
        if a.commande == "mesures":
            res, chemin = mesures(sym), DOSSIER / "mesures" / f"{sym}.json"
        elif a.commande == "signaux":
            res, chemin = banc_signaux(sym, protocole), DOSSIER / "signaux" / f"{sym}_{protocole}.json"
        else:
            res, chemin = banc_ia(sym, protocole, a.fils), DOSSIER / "ia" / f"{sym}_{protocole}.json"
        res["empreinte_juges"] = empreintes.empreinte_globale()
        res["temps_calcul_s"] = round(time.time() - t0, 1)
        _ecrire(Path(a.sortie) if a.sortie else chemin, res)
        he = res.get("hors_echantillon") or {}
        print(json.dumps({"commande": a.commande, "symbole": sym, "protocole": protocole, "score_pb": he.get("score_pb"),
                          "gain_jour_pb": he.get("gain_jour_pb"), "trades_par_jour": he.get("trades_par_jour"), "win_rate": he.get("win_rate"),
                          "temps_s": res["temps_calcul_s"]}, ensure_ascii=False, default=float), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
