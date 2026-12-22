"""Étape 2 — banc d'essai commun aux indices : mesures heure par heure, signaux simples, modèle d'IA simple.

    python3 -m labo.banc.etape2 mesures    USTEC [...]                     -> rapports/etape2/mesures/<SYM>.json
    python3 -m labo.banc.etape2 banc       USTEC [...] --variante NOM [--protocole long|court|essai] [--fils 2]
                                              -> rapports/etape2/bancs/<NOM>/<SYM>_<protocole>.json  (+ _decisions.npz)
    python3 -m labo.banc.etape2 officiel   USTEC [...] --variante NOM [--protocole ...]
                                              -> .../<SYM>_<protocole>.parquet (liste d'ordres du moteur) et _score.json (juge)
    python3 -m labo.banc.etape2 classement --variante NOM                  -> rapports/etape2/bancs/<NOM>/classement.json

Une VARIANTE du banc est un fichier labo/banc/variantes/<NOM>.json (genre « ia » ou « signaux », trades proposés,
règle de sélection, réglages du modèle). Le même fichier sert à tous les indices.

Marche en avant, en journées de séance (jamais de réglage sur la période de test) :
  protocole « long »  (indices avec l'historique complet) : années de test 2021 à 2025 ; pour chacune, tout ce qui
                      précède sert à apprendre, les 6 derniers mois de cet apprentissage servent à valider.
  protocole « court » (les 13 indices, mêmes dates) : quatre périodes de test en 2025 ; apprentissage depuis 2024-03,
                      les 2 derniers mois servent à valider.
  protocole « essai » (mise au point du code seulement) : une période de test prise dans les données d'apprentissage
                      des deux autres protocoles ; ses chiffres ne servent à aucune décision.
Sélection glissante : le réglage utilisé sur une période de test est celui qui a la meilleure note sur la validation
du pli et sur les périodes de test PRÉCÉDENTES (déjà passées) ; aucun réglage retenu -> pas de trade.
Un jour d'isolement sépare apprentissage, validation et test.

Sur les journées de test, le banc ne mesure et ne publie QUE le réglage qu'il a choisi sans les voir : une seule
liste d'ordres par indice et par protocole. C'est elle qui est comptée comme essai (outils/essais.py, inscrit par
labo/banc/tour_etape2.py). Le score officiel vient du moteur (labo/moteur.py) et du juge (outils/score.py).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import couts, horaires, marche, moteur  # noqa: E402
from labo.banc import calculs, jeu, modele, signaux  # noqa: E402
from outils import empreintes, scelle, score, stats  # noqa: E402

DOSSIER = RACINE / "rapports" / "etape2"
VARIANTES = RACINE / "labo" / "banc" / "variantes"
FIN_RECHERCHE = "2025-11"
PERIODES = {"long": ("2021-01-01", "2025-12-01"), "court": ("2025-01-01", "2025-12-01")}
TRADES_MESURES = [(2.0, 2.0, 600), (4.0, 4.0, 1800), (8.0, 8.0, 7200)]   # profils décrits par la commande « mesures »
SANS_DONNEES = {"CA60": "aucune source publique de ticks trouvée pour cet indice (ni Exness, ni Alpari, ni Dukascopy) : "
                        "il sera mesuré sur le compte du propriétaire avec outils/mt5/ExporterTicks.mq5"}


def _j(iso: str) -> int:
    return (_dt.date.fromisoformat(iso) - _dt.date(1970, 1, 1)).days


def _s(iso: str) -> int:
    return _j(iso) * 86400


def source(sym: str) -> str:
    return couts.config()["symboles"][sym].get("source", "exness")


def symboles() -> list[str]:
    return list(couts.config()["symboles"].keys())


def debut_donnees(sym: str) -> str:
    return "2019-08" if source(sym) == "exness" else "2024-03"


def protocoles(sym: str) -> list[str]:
    return ["long", "court"] if source(sym) == "exness" else ["court"]


def lire_variante(nom: str) -> dict:
    v = json.loads((VARIANTES / f"{nom}.json").read_text(encoding="utf-8"))
    if v.get("nom") != nom:
        raise ValueError(f"variante {nom} : le champ « nom » ne correspond pas au fichier")
    return v


def empreinte_variante(v: dict) -> str:
    return hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def plis(sym: str, protocole: str) -> list[dict]:
    """Liste des plis : intervalles [début, fin) en journées de séance pour l'apprentissage, la validation et le test."""
    res = []
    if protocole == "essai":
        if source(sym) == "exness":
            return [{"nom": "essai", "ajust": (_j("2019-08-01"), _j("2019-11-15")), "valid": (_j("2019-11-16"), _j("2019-12-31")),
                     "test": (_j("2020-01-01"), _j("2020-07-01"))}]
        return [{"nom": "essai", "ajust": (_j("2024-03-01"), _j("2024-06-15")), "valid": (_j("2024-06-16"), _j("2024-07-31")),
                 "test": (_j("2024-08-01"), _j("2024-11-01"))}]
    if protocole == "court":
        for nom, v0, t0, t1 in (("2025T1", "2024-11-01", "2025-01-01", "2025-04-01"), ("2025T2", "2025-02-01", "2025-04-01", "2025-07-01"),
                                ("2025T3", "2025-05-01", "2025-07-01", "2025-10-01"), ("2025T4", "2025-08-01", "2025-10-01", "2025-12-01")):
            res.append({"nom": nom, "ajust": (_j("2024-03-01"), _j(v0) - 1), "valid": (_j(v0), _j(t0) - 1), "test": (_j(t0), _j(t1))})
        return res
    if protocole != "long":
        raise ValueError(f"protocole inconnu : {protocole}")
    if source(sym) != "exness":
        raise ValueError(f"{sym} : pas d'historique long, utiliser le protocole court")
    for an in (2021, 2022, 2023, 2024, 2025):
        res.append({"nom": str(an), "ajust": (_j("2019-08-01"), _j(f"{an - 1}-07-01") - 1),
                    "valid": (_j(f"{an - 1}-07-01"), _j(f"{an}-01-01") - 1),
                    "test": (_j(f"{an}-01-01"), _j(f"{an + 1}-01-01") if an < 2025 else _j("2025-12-01"))})
    return res


def periode_du_juge(sym: str, protocole: str) -> tuple[str, str]:
    if protocole in PERIODES:
        return PERIODES[protocole]
    p = plis(sym, protocole)
    return ((_dt.date(1970, 1, 1) + _dt.timedelta(days=p[0]["test"][0])).isoformat(),
            (_dt.date(1970, 1, 1) + _dt.timedelta(days=p[-1]["test"][1])).isoformat())


def _masque(jour: np.ndarray, bornes: tuple[int, int]) -> np.ndarray:
    return (jour >= bornes[0]) & (jour < bornes[1])


def jours_de(d: dict, masque: np.ndarray) -> np.ndarray:
    return np.unique(d["jour"][masque]).astype(np.int64)


def _ecrire(chemin: Path, res: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


def _note(echantillon: np.ndarray, sel: dict) -> float:
    """Note d'un réglage sur ses journées de sélection (validation + périodes de test déjà passées)."""
    if echantillon.shape[0] < 2:
        return float("-inf")
    if sel["critere"] == "borne_basse":
        return float(stats.borne_basse(echantillon, niveau=float(sel["niveau"])))
    if sel["critere"] == "moyenne":
        return float(echantillon.mean())
    raise ValueError(f"critère de sélection inconnu : {sel['critere']}")


def _fraction(d: dict, k: np.ndarray, sl: float, risque: float) -> np.ndarray:
    prix = d["prix"][k].astype(np.float64)
    dist = sl * d["unite"][k].astype(np.float64)
    return np.minimum(risque * prix / np.maximum(dist, 1e-12), calculs.LEVIER_MAX)


def _decisions(d: dict, k: np.ndarray, sens: np.ndarray, tr: tuple, risque: float, pnl: np.ndarray, duree: np.ndarray) -> dict:
    """Les décisions réellement prises, au format de labo/moteur.py et de outils/rejouer_ticks.py."""
    tp, sl, dmax = tr
    u = d["unite"][k].astype(np.float64)
    return {"t_dec": d["t_dec"][k].astype(np.int64), "sens": sens.astype(np.int64), "tp": tp * u, "sl": sl * u,
            "duree_max": np.full(k.shape[0], int(dmax), np.int64), "fraction": _fraction(d, k, sl, risque),
            "jour": d["jour"][k].astype(np.int64), "pnl_echelle": pnl.astype(np.float64), "duree_echelle": duree.astype(np.int64)}


def _vide() -> dict:
    z = np.zeros(0)
    zi = np.zeros(0, np.int64)
    return {"t_dec": zi, "sens": zi, "tp": z, "sl": z, "duree_max": zi, "fraction": z, "jour": zi, "pnl_echelle": z, "duree_echelle": zi}


def _concat(morceaux: list[dict]) -> dict:
    if not morceaux:
        return _vide()
    return {key: np.concatenate([m[key] for m in morceaux]) for key in morceaux[0]}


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
           "prix_median_recent": float(np.median(d["prix"][recent])), "spread_points_median_recent": float(np.median(2.0 * d["demi"][recent])),
           "spread_pb_median_recent": float(np.median(spread_pb[recent])),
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
    for (tp, sl, duree) in TRADES_MESURES:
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
def banc_signaux(sym: str, protocole: str, v: dict) -> tuple[dict, dict]:
    d = jeu.charger(sym, debut_donnees(sym), FIN_RECHERCHE)
    t, jour = d["t_dec"], d["jour"].astype(np.int64)
    sel = v["selection"]
    risque = float(v["risque"])
    regles = signaux.regles(d["X"], d["noms"])
    filtres = {f: signaux.filtre(d["X"], d["noms"], f) for f in v.get("filtres", signaux.FILTRES)}
    col = {n: i for i, n in enumerate(d["noms"])}
    heure = (d["X"][:, col["min_jour"]] // 60).astype(np.int64)
    pris: dict[tuple, dict] = {}
    for tr in [tuple(x) for x in v["trades"]]:
        tp, sl, duree = tr
        c = modele.cibles(d, tp, sl, int(duree))
        for nom, (famille, sens) in regles.items():
            for nf, mf in filtres.items():
                cand = c["ok"] & mf & (sens != 0)
                if cand.sum() < 200:
                    continue
                dur = np.where(sens > 0, c["da"], c["dv"])
                k = np.where(calculs.une_a_la_fois(t, dur, cand))[0]
                pnl = np.where(sens[k] > 0, c["pa"][k], c["pv"][k])
                r = calculs.rendement({"prix": d["prix"][k], "unite": d["unite"][k]}, pnl, sl, risque=risque)
                pris[(nom, nf, tr)] = {"k": k, "sens": sens[k], "pnl": pnl, "r": r, "jour": jour[k], "duree": dur[k], "famille": famille}
    res = {"symbole": sym, "fusion": horaires.nom_fusion(sym), "protocole": protocole, "genre": "signaux",
           "n_reglages_proposes": len(pris), "plis": []}
    hors = {"jours": [], "gains": []}
    dec, tous_r, toutes_heures = [], [], []
    for pli in plis(sym, protocole):
        m_app = _masque(jour, (pli["ajust"][0], pli["valid"][1]))
        m_test = _masque(jour, pli["test"])
        j_app, j_test = jours_de(d, m_app), jours_de(d, m_test)
        if j_app.shape[0] < 20 or j_test.shape[0] < 20:
            res["plis"].append({"pli": pli["nom"], "ecarte": "pas assez de données", "jours_apprentissage": int(j_app.shape[0]),
                                "jours_test": int(j_test.shape[0])})
            continue
        choix, note_c = None, 0.0
        for cle, x in pris.items():
            ma = _masque(x["jour"], (pli["ajust"][0], pli["valid"][1]))
            if ma.sum() < int(sel["min_trades"]):
                continue
            ga = calculs.gains_du_jour(x["jour"][ma], x["r"][ma], j_app)
            if ga.mean() <= 0:
                continue
            note = _note(ga, sel)
            if note > note_c:
                choix, note_c = cle, note
        if choix is None:
            g_test, r_test = np.zeros(j_test.shape[0]), np.zeros(0)
            ligne_choix = None
            hh = np.zeros(0, np.int64)
        else:
            x = pris[choix]
            mt = _masque(x["jour"], pli["test"])
            g_test = calculs.gains_du_jour(x["jour"][mt], x["r"][mt], j_test)
            r_test = x["r"][mt]
            hh = heure[x["k"][mt]]
            dec.append(_decisions(d, x["k"][mt], x["sens"][mt], choix[2], risque, x["pnl"][mt], x["duree"][mt]))
            ligne_choix = {"regle": choix[0], "famille": x["famille"], "filtre": choix[1], "trade": list(choix[2]),
                           "note_selection_pb": note_c * 1e4}
        res["plis"].append({"pli": pli["nom"], "jours_test": int(j_test.shape[0]), "choix": ligne_choix, "test": calculs.resume(g_test, r_test)})
        hors["jours"] += [int(x) for x in j_test]
        hors["gains"] += [float(x) for x in g_test]
        tous_r.append(r_test)
        toutes_heures.append(hh)
    return _fin_banc(res, hors, tous_r, toutes_heures), _concat(dec)


# ------------------------------------------------------------------ modèle d'IA simple
def banc_ia(sym: str, protocole: str, v: dict, fils: int = 2) -> tuple[dict, dict]:
    d = jeu.charger(sym, debut_donnees(sym), FIN_RECHERCHE)
    jour = d["jour"].astype(np.int64)
    sel = v["selection"]
    risque = float(v["risque"])
    col = {n: i for i, n in enumerate(d["noms"])}
    heure = (d["X"][:, col["min_jour"]] // 60).astype(np.int64)
    profils = [tuple(x) for x in v["trades"]]
    quantiles = [float(q) for q in v["quantiles"]]
    cib = {tr: modele.cibles(d, tr[0], tr[1], int(tr[2])) for tr in profils}
    reglages = [(tr, q) for tr in profils for q in quantiles]
    res = {"symbole": sym, "fusion": horaires.nom_fusion(sym), "protocole": protocole, "genre": "ia",
           "n_reglages_proposes": len(reglages), "plis": []}
    passe = {rg: [] for rg in reglages}                      # gains du jour des périodes de test déjà passées, par réglage
    hors = {"jours": [], "gains": []}
    dec, tous_r, toutes_heures = [], [], []
    for pli in plis(sym, protocole):
        m_aj, m_va, m_te = _masque(jour, pli["ajust"]), _masque(jour, pli["valid"]), _masque(jour, pli["test"])
        j_va, j_te = jours_de(d, m_va), jours_de(d, m_te)
        if m_aj.sum() < 20000 or j_va.shape[0] < 15 or j_te.shape[0] < 20:
            res["plis"].append({"pli": pli["nom"], "ecarte": "pas assez de données", "lignes_apprentissage": int(m_aj.sum()),
                                "jours_validation": int(j_va.shape[0]), "jours_test": int(j_te.shape[0])})
            continue
        iv, it = np.where(m_va)[0], np.where(m_te)[0]
        ligne = {"pli": pli["nom"], "jours_validation": int(j_va.shape[0]), "jours_test": int(j_te.shape[0]), "modeles": []}
        g_va, nb_va, suite = {}, {}, {}
        for tr in profils:
            c = cib[tr]
            t0 = time.time()
            m, cout = modele.entrainer(d, c, m_aj, m_va, reglages=v.get("modele"), fils=fils)
            sv, av = modele.avantage(d, m, cout, m_va)
            st, at = modele.avantage(d, m, cout, m_te)
            for q in quantiles:
                seuil = float(np.quantile(av, q))
                xv = modele.trades(d, c, iv, sv, av, seuil, risque=risque)
                g_va[(tr, q)] = calculs.gains_du_jour(xv["jour"], xv["r"], j_va)
                nb_va[(tr, q)] = int(xv["r"].shape[0])
                suite[(tr, q)] = (c, st, at, seuil)
            ligne["modeles"].append({"trade": list(tr), "arbres": int(m.best_iteration or 0), "cout_a_b": list(cout), "duree_s": round(time.time() - t0, 1),
                                     "importance": sorted(((float(g), n) for g, n in zip(m.feature_importance("gain"), list(d["noms"]) + ["cote"])), reverse=True)[:12]})
        # sélection glissante : meilleure note sur (périodes de test déjà passées + validation du pli)
        choix, note_c = None, 0.0
        for rg in reglages:
            if nb_va[rg] < int(sel["min_trades"]):
                continue
            note = _note(np.concatenate(passe[rg] + [g_va[rg]]), sel)
            if note > note_c:
                choix, note_c = rg, note
        # sur les journées de test : chaque réglage est joué pour nourrir la sélection des plis SUIVANTS (ces journées
        # seront alors du passé), mais seul le réglage choisi est publié
        x_choisi = None
        for rg in reglages:
            c, st, at, seuil = suite[rg]
            xt = modele.trades(d, c, it, st, at, seuil, risque=risque)
            passe[rg].append(calculs.gains_du_jour(xt["jour"], xt["r"], j_te))
            if rg == choix:
                x_choisi = xt
        if choix is None:
            g, r, hh = np.zeros(j_te.shape[0]), np.zeros(0), np.zeros(0, np.int64)
            ligne["choix"] = None
        else:
            g, r, hh = passe[choix][-1], x_choisi["r"], heure[x_choisi["k"]]
            dec.append(_decisions(d, x_choisi["k"], x_choisi["sens"], choix[0], risque, x_choisi["pnl"], x_choisi["duree"]))
            ligne["choix"] = {"trade": list(choix[0]), "quantile": choix[1], "note_selection_pb": note_c * 1e4,
                              "trades_validation": nb_va[choix]}
        ligne["test"] = calculs.resume(g, r)
        res["plis"].append(ligne)
        hors["jours"] += [int(x) for x in j_te]
        hors["gains"] += [float(x) for x in g]
        tous_r.append(r)
        toutes_heures.append(hh)
    return _fin_banc(res, hors, tous_r, toutes_heures), _concat(dec)


def _fin_banc(res: dict, hors: dict, tous_r: list, toutes_heures: list) -> dict:
    g = np.asarray(hors["gains"])
    r = np.concatenate(tous_r) if tous_r else np.zeros(0)
    hh = np.concatenate(toutes_heures) if toutes_heures else np.zeros(0, np.int64)
    res["hors_echantillon"] = {"jours": hors["jours"], "gains": hors["gains"], **calculs.resume(g, r)}
    res["par_heure"] = [{"heure_serveur": int(h), "trades": int((hh == h).sum()), "gain_total_pb": float(r[hh == h].sum()) * 1e4,
                         "gain_par_trade_pb": float(r[hh == h].mean()) * 1e4} for h in range(24) if (hh == h).sum() > 0]
    return res


def chemins(nom_variante: str, sym: str, protocole: str) -> dict:
    base = DOSSIER / "bancs" / nom_variante
    racine = f"{sym}_{protocole}"
    return {"rapport": base / f"{racine}.json", "decisions": base / f"{racine}_decisions.npz",
            "table": base / f"{racine}.parquet", "score": base / f"{racine}_score.json"}


def banc(sym: str, protocole: str, v: dict, fils: int = 2) -> dict:
    """Lance la variante sur un indice ; écrit le rapport et les décisions prises sur les journées de test."""
    t0 = time.time()
    if v["genre"] == "ia":
        res, dec = banc_ia(sym, protocole, v, fils)
    elif v["genre"] == "signaux":
        res, dec = banc_signaux(sym, protocole, v)
    else:
        raise ValueError(f"genre de variante inconnu : {v['genre']}")
    ordre = np.argsort(dec["t_dec"], kind="stable")
    dec = {key: x[ordre] for key, x in dec.items()}
    ch = chemins(v["nom"], sym, protocole)
    ch["rapport"].parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(ch["decisions"], **dec)
    res.update({"variante": v, "sha256_variante": empreinte_variante(v), "n_decisions": int(dec["t_dec"].shape[0]),
                "empreinte_juges": empreintes.empreinte_globale(), "temps_calcul_s": round(time.time() - t0, 1)})
    _ecrire(ch["rapport"], res)
    return res


# ------------------------------------------------------------------ table officielle (moteur) et score (juge)
def table_officielle(sym: str, dec: dict, motif: str) -> tuple:
    """Rejoue les décisions dans le moteur, mois par mois. Rend (liste d'ordres au format du juge, renseignements)."""
    import pandas as pd
    t_dec = dec["t_dec"]
    morceaux, ecart_max, n_ecarts, non_executes = [], 0.0, 0, 0
    frontiere = scelle.date_debut("controle")
    pm = marche.parametres_moteur()
    if t_dec.shape[0]:
        premier = _dt.datetime.fromtimestamp(int(t_dec[0]), _dt.timezone.utc).date().replace(day=1)
        dernier = _dt.datetime.fromtimestamp(int(t_dec[-1]), _dt.timezone.utc).date()
        d0 = premier
        while d0 <= dernier:
            d1 = (d0.replace(day=28) + _dt.timedelta(days=4)).replace(day=1)
            sel = np.where((t_dec >= _s(d0.isoformat())) & (t_dec < _s(d1.isoformat())))[0]
            if sel.shape[0]:
                fin = min(d1 + _dt.timedelta(days=2), frontiere)
                m = marche.charger(sym, d0.isoformat(), fin.isoformat(), motif=motif)
                o = {key: dec[key][sel] for key in ("t_dec", "sens", "tp", "sl", "duree_max")}
                o["t_limite"] = marche.limites(m, o["t_dec"], sym)["t_limite"]
                r = moteur.simuler(m, o, **pm)
                morceaux.append(moteur.vers_table(r, o, dec["fraction"][sel]))
                fait = r["etat"] > 0
                non_executes += int((~fait).sum())
                pnl = o["sens"] * (r["prix_sortie"] - r["prix_entree"])
                e = np.abs(pnl[fait] - dec["pnl_echelle"][sel][fait])
                if e.shape[0]:
                    ecart_max = max(ecart_max, float(e.max()))
                    n_ecarts += int((e > 1e-3 * np.maximum(1.0, np.abs(pnl[fait]))).sum())
            d0 = d1
    if morceaux:
        table = pd.concat(morceaux, ignore_index=True)
        table["groupe"] = np.arange(len(table))
    else:
        table = moteur.vers_table({"etat": np.zeros(0, np.int8), "t_entree": np.zeros(0, np.int64), "prix_entree": np.zeros(0),
                                   "t_sortie": np.zeros(0, np.int64), "prix_sortie": np.zeros(0), "prix_ref": np.zeros(0),
                                   "demi_entree": np.zeros(0)},
                                  {"t_dec": np.zeros(0, np.int64), "sens": np.zeros(0, np.int64), "tp": np.zeros(0), "sl": np.zeros(0)},
                                  np.zeros(0))
    chevauchements = int((table["t_entree"].to_numpy()[1:] < table["t_sortie"].to_numpy()[:-1]).sum()) if len(table) > 1 else 0
    return table, {"decisions": int(t_dec.shape[0]), "ordres": int(len(table)), "non_executes": non_executes,
                   "ecart_max_avec_l_echelle_points": ecart_max, "ecarts_avec_l_echelle": n_ecarts, "chevauchements": chevauchements}


def officiel(sym: str, protocole: str, v: dict) -> dict:
    """Liste d'ordres officielle (moteur) et score du juge pour la variante sur un indice."""
    ch = chemins(v["nom"], sym, protocole)
    z = np.load(ch["decisions"])
    dec = {key: z[key] for key in z.files}
    table, infos = table_officielle(sym, dec, f"étape 2 : table officielle {v['nom']} {sym} {protocole}")
    table.to_parquet(ch["table"], index=False)
    periode = periode_du_juge(sym, protocole)
    sc = score.calculer(table, periode)
    res = {"symbole": sym, "fusion": horaires.nom_fusion(sym), "protocole": protocole, "variante": v["nom"],
           "sha256_variante": empreinte_variante(v), "periode": list(periode), "table": str(ch["table"].relative_to(RACINE)),
           "sha256_table": hashlib.sha256(ch["table"].read_bytes()).hexdigest(), "moteur": infos,
           "score": {key: x for key, x in sc.items() if not key.startswith("_")},
           "empreinte_juges": empreintes.empreinte_globale()}
    _ecrire(ch["score"], res)
    return res


# ------------------------------------------------------------------ classement
def _lire(chemin: Path):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _cle(x: dict, protocole: str) -> tuple:
    """Ordre du classement sur un protocole : score du juge, puis trades gagnants par jour (§3), puis coût / agitation."""
    s = x.get(f"score_{protocole}")
    return (-(s if s is not None and np.isfinite(s) else -1e18), -(x.get(f"gagnants_par_jour_{protocole}") or 0.0),
            x.get("cout_sur_sigma") if x.get("cout_sur_sigma") is not None else 1e18)


def classement(v: dict) -> dict:
    """Classe les indices par le score du juge (§3) obtenu par la même variante du banc.

    Règle écrite avant les mesures (docs/DECISIONS.md, D052) : le premier et le challenger sont les deux meilleurs
    scores du protocole long (le plus de journées hors échantillon) ; un indice sans historique long ne prend l'une de
    ces places que si son score du protocole court dépasse celui de l'indice qu'il déloge, sur les mêmes journées.
    À score égal : le plus de trades gagnants par jour (§3), puis le coût le plus bas rapporté à l'agitation."""
    lignes = []
    for sym in symboles():
        me = _lire(DOSSIER / "mesures" / f"{sym}.json") or {}
        x = {"indice": horaires.nom_fusion(sym), "symbole_source": sym, "source": source(sym),
             "cout_sur_sigma": me.get("cout_sur_sigma_median_recent"), "spread_pb": me.get("spread_pb_median_recent"),
             "minutes_ouvertes_par_jour": me.get("minutes_ouvertes_par_jour"),
             "occasions_devin_par_jour": {f"{int(dv['objectif'])}x{int(dv['stop'])}_{dv['duree_s']}s": dv["occasions_par_jour_sans_chevauchement"]
                                          for dv in me.get("devin", [])}}
        for protocole in ("long", "court"):
            sc = (_lire(chemins(v["nom"], sym, protocole)["score"]) or {})
            s = sc.get("score") or {}
            if not sc:
                continue
            if sc.get("sha256_variante") != empreinte_variante(v):
                raise ValueError(f"{sym} {protocole} : score calculé avec une autre version de la variante")
            x.update({f"score_{protocole}": s.get("score"), f"verdict_{protocole}": s.get("verdict"),
                      f"gain_jour_{protocole}_pb": s.get("gain_jour_moyen_pb"), f"trades_par_jour_{protocole}": s.get("trades_par_jour"),
                      f"gagnants_par_jour_{protocole}": s.get("gagnants_par_jour"), f"win_rate_{protocole}": s.get("win_rate"),
                      f"part_journees_gagnantes_{protocole}": s.get("part_journees_gagnantes"), f"n_jours_{protocole}": s.get("n_jours"),
                      f"n_trades_{protocole}": s.get("n_trades"), f"table_{protocole}": sc.get("table"),
                      f"sha256_table_{protocole}": sc.get("sha256_table")})
        lignes.append(x)
    longs = sorted([x for x in lignes if x.get("score_long") is not None], key=lambda x: _cle(x, "long"))
    courts = [x for x in lignes if x.get("score_long") is None]
    ordre = list(longs)
    for x in sorted(courts, key=lambda x: _cle(x, "court")):
        # place d'un indice sans historique long : devant les indices qu'il bat sur le protocole court
        pos = next((i for i, y in enumerate(ordre) if _cle(x, "court") < _cle(y, "court")), len(ordre))
        ordre.insert(pos, x)
    for i, x in enumerate(ordre):
        x["rang"] = i + 1
    res = {"variante": v["nom"], "sha256_variante": empreinte_variante(v), "periodes": {k: list(p) for k, p in PERIODES.items()},
           "regle": classement.__doc__.split("\n\n", 1)[1].strip(), "classement": ordre, "indices_sans_donnees": dict(SANS_DONNEES),
           "premier": ordre[0]["indice"] if ordre else None, "challenger": ordre[1]["indice"] if len(ordre) > 1 else None,
           "empreinte_juges": empreintes.empreinte_globale()}
    _ecrire(DOSSIER / "bancs" / v["nom"] / "classement.json", res)
    return res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("commande", choices=("mesures", "banc", "officiel", "classement"))
    p.add_argument("symboles", nargs="*")
    p.add_argument("--variante", default=None)
    p.add_argument("--protocole", default=None, choices=("long", "court", "essai"))
    p.add_argument("--fils", type=int, default=2)
    a = p.parse_args()
    if a.commande == "classement":
        res = classement(lire_variante(a.variante))
        for x in res["classement"]:
            print(json.dumps({k: x.get(k) for k in ("rang", "indice", "score_long", "score_court", "trades_par_jour_long", "win_rate_long",
                                                    "trades_par_jour_court", "win_rate_court", "cout_sur_sigma")}, ensure_ascii=False, default=float))
        print(json.dumps({"premier": res["premier"], "challenger": res["challenger"]}, ensure_ascii=False))
        return 0
    v = lire_variante(a.variante) if a.commande != "mesures" else None
    for sym in a.symboles:
        t0 = time.time()
        if a.commande == "mesures":
            res = mesures(sym)
            res["empreinte_juges"] = empreintes.empreinte_globale()
            res["temps_calcul_s"] = round(time.time() - t0, 1)
            _ecrire(DOSSIER / "mesures" / f"{sym}.json", res)
            print(json.dumps({"commande": "mesures", "symbole": sym, "cout_sur_sigma": res["cout_sur_sigma_median_recent"],
                              "temps_s": res["temps_calcul_s"]}, ensure_ascii=False, default=float), flush=True)
            continue
        for protocole in ([a.protocole] if a.protocole else protocoles(sym)):
            if a.commande == "banc":
                res = banc(sym, protocole, v, a.fils)
                he = res["hors_echantillon"]
                print(json.dumps({"commande": "banc", "variante": v["nom"], "symbole": sym, "protocole": protocole, "score_pb": he.get("score_pb"),
                                  "gain_jour_pb": he.get("gain_jour_pb"), "trades_par_jour": he.get("trades_par_jour"), "win_rate": he.get("win_rate"),
                                  "temps_s": res["temps_calcul_s"]}, ensure_ascii=False, default=float), flush=True)
            else:
                res = officiel(sym, protocole, v)
                s = res["score"]
                print(json.dumps({"commande": "officiel", "variante": v["nom"], "symbole": sym, "protocole": protocole, "verdict": s.get("verdict"),
                                  "score": s.get("score"), "trades_par_jour": s.get("trades_par_jour"), "win_rate": s.get("win_rate"),
                                  "raisons": (s.get("raisons") or [])[:2], "moteur": res["moteur"], "temps_s": round(time.time() - t0, 1)},
                                 ensure_ascii=False, default=float), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
