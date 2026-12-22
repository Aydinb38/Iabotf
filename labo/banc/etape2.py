"""Étape 2 — banc d'essai commun aux indices : mesures heure par heure, signaux simples, modèle d'IA simple.

    python3 -m labo.banc.etape2 mesures    USTEC [...] [--mois 2024-08 2024-08]  -> rapports/etape2/mesures/<SYM>.json
    python3 -m labo.banc.etape2 banc       USTEC [...] --variante NOM [--protocole long|court|essai] [--fils 2]
                                              -> rapports/etape2/bancs/<NOM>/<SYM>_<protocole>.json  (+ _proposees.npz)
                                                 et .../recettes/<SYM>_<protocole>/ (labo/banc/recettes.py)
    python3 -m labo.banc.etape2 officiel   USTEC [...] --variante NOM [--protocole ...]
                      -> .../<SYM>_<protocole>.parquet (liste d'ordres du moteur), _decisions.npz (les mêmes, à rejouer) et _score.json (juge)
    python3 -m labo.banc.etape2 officiel   USTEC --variante NOM --protocole P --sortie F     -> refait la liste à partir de rien dans F
    python3 -m labo.banc.etape2 duree      USTEC [...] --variante NOM [--protocole ...] [--fils 1]    -> durée et mémoire : chaque pli
                      s'arrête avant son propre test (sa validation joue des journées déjà passées, qui peuvent être le test d'un pli
                      précédent), et aucun gain n'est montré ni gardé
    python3 -m labo.banc.etape2 classement --variante NOM                  -> rapports/etape2/bancs/<NOM>/classement.json

Une VARIANTE du banc est un fichier labo/banc/variantes/<NOM>.json (genre : voir GENRES, trades proposés,
règle de sélection, réglages du modèle). Le même fichier sert à tous les indices.

Marche en avant, en journées de séance (jamais de réglage sur la période de test) :
  protocole « long »  (indices avec l'historique complet) : années de test 2021 à 2025 ; pour chacune, tout ce qui
                      précède sert à apprendre, les 6 derniers mois de cet apprentissage servent à valider.
  protocole « court » (les 13 indices, mêmes dates) : quatre périodes de test en 2025 ; apprentissage depuis 2024-03,
                      les 2 derniers mois servent à valider.
  protocole « essai » (mise au point du code seulement) : une période de test prise dans les données d'apprentissage
                      des deux autres protocoles ; ses chiffres ne servent à aucune décision.
Sélection glissante : le réglage utilisé sur une période de test est celui qui a la meilleure note sur les périodes de test
PRÉCÉDENTES (déjà passées) et sur la validation du pli, chaque journée comptée une seule fois ; aucun réglage retenu -> pas
de trade. Les journées de test sont celles du juge (`score.journees`) : un jour ouvrable sans décision compte pour zéro.
Un jour d'isolement sépare apprentissage, validation et test.

Sur les journées de test, le banc ne publie QUE le réglage qu'il a choisi sans les voir : une seule liste d'ordres par
indice et par protocole. TOUS les réglages de la grille sont pourtant des essais : le rapport donne leur nombre
(`n_reglages_essayes`) et leurs Sharpe journaliers, rangés du plus petit au plus grand et sans nom (on ne peut donc pas s'en
servir pour choisir). `banc` les inscrit lui-même au compteur (outils/essais.py), qu'il soit lancé par un tour
(labo/banc/tour_etape2.py) ou par la commande directe : la grille entière AVANT la mesure, puis une ligne de plus, qui compte
pour un essai, avec les Sharpe. `officiel` inscrit de même la liste d'ordres qu'il note, avant d'en écrire ou d'en montrer le score :
la machine à boucles sait ainsi qu'elle a été vue, et refuse un recul annoncé après coup (D080). Le protocole « essai » est refusé
quand le compteur est le vrai.
Le score officiel vient du moteur (labo/moteur.py) et du juge (outils/score.py). Tailles : celles que le compte permet
(`score.plafonner_tailles`, avec le levier de l'indice, D065), écrites dans la liste d'ordres ET dans le fichier des décisions, que relisent le rejeu au tick et
le témoin au hasard. Les données sont lues par morceaux de trois mois au plus, dans la zone de recherche seulement
(labo/banc/zones.py).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import fcntl
import hashlib
import inspect
import json
import os
import resource
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import couts, horaires, marche, moteur  # noqa: E402
from labo.banc import calculs, jeu, modele, recettes, signaux, zones  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.mesures import capital  # noqa: E402
from outils import empreintes, essais, interdits, rejouer_ticks, score, stats  # noqa: E402
from outils.temps import date_iso  # noqa: E402

DOSSIER = RACINE / "rapports" / "etape2"
VARIANTES = RACINE / "labo" / "banc" / "variantes"
ETAPE = 2
GENRES = ("signaux", "ia", "ia_filtre", "ia_trades")      # règles simples ; IA de direction ; IA qui filtre une règle ; IA qui choisit le trade
VRAI_COMPTEUR = RACINE / "rapports" / "essais" / "journal.jsonl"
FIN_RECHERCHE = "2025-11"
RECENT = "2024-03"                  # premier mois commun aux 13 indices : les mesures « récentes » partent de là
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
    if "niveau" in v["selection"]:
        raise ValueError(f"variante {nom} : le niveau de prudence ne se règle pas, c'est celui du juge (stats.niveau_prudent)")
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
                 "test": (_j("2024-08-01"), _j("2025-01-01"))}]         # au moins 100 journées : en dessous, aucun juge ne note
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


def mois_a_lire(sym: str, protocole: str) -> tuple[str, str]:
    """Premier et dernier mois (AAAA-MM) dont le protocole a besoin, pas un de plus."""
    p = plis(sym, protocole)
    return (max(date_iso(min(x["ajust"][0] for x in p))[:7], debut_donnees(sym)), date_iso(max(x["test"][1] for x in p) - 1)[:7])


def mois_manquants(sym: str, protocole: str) -> list[str]:
    """Mois du jeu de données que le protocole demande et qui ne sont pas construits. Le tout premier mois d'un indice peut
    manquer : ses premières semaines servent d'élan."""
    debut, fin = mois_a_lire(sym, protocole)
    mois = [(f"{y}-{m:02d}", jeu.chemin(sym, y, m)) for y, m in jeu.mois_entre(debut, fin)]
    return [nom for nom, ch in mois if not ch.exists() and nom != debut_donnees(sym)]


def _souder(morceaux: list[dict]) -> dict:
    """Met bout à bout des dictionnaires de tableaux, champ par champ, en libérant les morceaux au passage."""
    return {k: np.concatenate([m.pop(k) for m in morceaux]) for k in list(morceaux[0])}


BASE = ("t_dec", "jour", "X", "unite", "prix", "demi")
UTILES = ("pa", "pv", "da", "dv", "ok")


def lire_jeu(sym: str, debut: str, fin: str, profils: list[tuple], colonnes: list[str] | None = None) -> tuple[dict, dict]:
    """Lit le jeu de données par morceaux de trois mois au plus et ne garde que l'utile : (décisions, issues par profil).

    Les échelles complètes (tous les objectifs, stops et durées) sont réduites aux profils demandés avant de lire la suite.
    `colonnes` : indicateurs gardés (tous par défaut)."""
    bases, issues, noms = [], {tr: [] for tr in profils}, None
    for a, b in jeu.blocs_de_mois(debut, fin):
        premier = debut_donnees(sym)
        d = jeu.charger(sym, a, b, mois_absents="tolerer")
        absents = [x for x in d["mois_absents"] if x != premier]
        if absents:
            raise FileNotFoundError(f"jeu {jeu.VERSION} {sym} : mois absents : {', '.join(absents)}")
        noms = list(d["noms"])
        for tr in profils:
            c = modele.cibles(d, tr[0], tr[1], int(tr[2]))
            issues[tr].append({k: c[k] for k in UTILES})
        bases.append({k: d[k] for k in BASE})
        if colonnes is not None:
            bases[-1]["X"] = d["X"][:, [noms.index(x) for x in colonnes]].copy()
        del d
    res = _souder(bases) | {"noms": noms if colonnes is None else list(colonnes), "symbole": sym}
    return res, {tr: _souder(m) | {"tp": tr[0], "sl": tr[1], "duree": int(tr[2])} for tr, m in issues.items()}


def spreads_ecartes(d: dict, bornes_test: list[tuple[int, int]]) -> dict:
    """Décisions que le banc ne propose pas parce que le spread de l'instant dépasse le plafond du juge des interdits."""
    trop = ~calculs.spread_permis(d["prix"], d["demi"])
    test = np.zeros(trop.shape[0], bool)
    for b in bornes_test:
        test |= _masque(d["jour"], b)

    def compte(m: np.ndarray) -> dict:
        return {"decisions_lues": int(m.sum()), "ecartees": int((trop & m).sum()), "part": float((trop & m).sum() / max(1, m.sum()))}

    return {"plafond_part_du_prix": interdits.SPREAD_MAX, "toutes_les_journees": compte(np.ones(trop.shape[0], bool)), "journees_de_test": compte(test)}


def _masque(jour: np.ndarray, bornes: tuple[int, int]) -> np.ndarray:
    return (jour >= bornes[0]) & (jour < bornes[1])


def jours_de(d: dict, masque: np.ndarray) -> np.ndarray:
    return np.unique(d["jour"][masque]).astype(np.int64)


def journees_du_juge(bornes: tuple[int, int]) -> np.ndarray:
    """Journées que le juge compte sur [début, fin) : tous les jours ouvrables, même sans aucune décision du banc."""
    return score.journees((date_iso(bornes[0]), date_iso(bornes[1])))


def _comme_le_juge(bornes: tuple[int, int], jours: np.ndarray, g: np.ndarray, jours_des_trades: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(journées, gains) à publier : celles du juge, plus celles où un trade a eu lieu un jour qu'il tient pour férié (il fait de même)."""
    m = np.isin(jours, journees_du_juge(bornes)) | np.isin(jours, jours_des_trades)
    return jours[m], g[m]


def une_fois_par_jour(jours_passes: list[np.ndarray], gains_passes: list[np.ndarray], j_va: np.ndarray, g_va: np.ndarray) -> np.ndarray:
    """Gains du jour qui notent un réglage : les tests déjà passés, puis les journées de validation qui n'y sont pas.

    Une journée présente des deux côtés garde la valeur du test passé : le modèle qui l'a jouée ne l'avait jamais vue, alors que
    la validation du pli a servi à arrêter l'entraînement et à fixer le seuil. Comptée deux fois, elle rendrait la borne trop optimiste."""
    neuves = ~np.isin(j_va, np.concatenate(jours_passes)) if jours_passes else np.ones(j_va.shape[0], bool)
    return np.concatenate([*gains_passes, g_va[neuves]])


def _ecrire(chemin: Path, res: dict) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    provisoire = chemin.with_name(chemin.name + ".part")              # une coupure ne laisse jamais un rapport à moitié écrit
    provisoire.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    provisoire.replace(chemin)


def _note(echantillon: np.ndarray, sel: dict) -> float:
    """Note d'un réglage sur ses journées de sélection, chacune comptée une seule fois."""
    if echantillon.shape[0] < 2:
        return float("-inf")
    if sel["critere"] == "borne_basse":
        return float(stats.borne_basse(echantillon))          # au niveau de prudence du juge pour cette durée
    if sel["critere"] == "moyenne":
        return float(echantillon.mean())
    raise ValueError(f"critère de sélection inconnu : {sel['critere']}")


def _decisions(d: dict, x: dict, risque: float, levier: float) -> dict:
    """Les décisions réellement prises (`x` : trades de recettes.jouer), au format de labo/moteur.py et de outils/rejouer_ticks.py."""
    k = x["k"]
    u = d["unite"][k].astype(np.float64)
    return {"t_dec": d["t_dec"][k].astype(np.int64), "sens": x["sens"].astype(np.int64), "tp": x["tp"] * u, "sl": x["sl"] * u,
            "duree_max": x["duree_max"], "fraction": calculs.fraction(d["prix"][k], d["unite"][k], x["sl"], risque, levier),
            "jour": x["jour"], "pnl_echelle": x["pnl"].astype(np.float64), "duree_echelle": x["duree"]}


def _vide() -> dict:
    z = np.zeros(0)
    zi = np.zeros(0, np.int64)
    return {"t_dec": zi, "sens": zi, "tp": z, "sl": z, "duree_max": zi, "fraction": z, "jour": zi, "pnl_echelle": z, "duree_echelle": zi}


def _concat(morceaux: list[dict]) -> dict:
    if not morceaux:
        return _vide()
    return {key: np.concatenate([m[key] for m in morceaux]) for key in morceaux[0]}


# ------------------------------------------------------------------ mesures descriptives
def mesures(sym: str, debut: str | None = None, fin: str | None = None) -> dict:
    """Coût réel heure par heure, mouvement exploitable, occasions par jour (avec un devin parfait), compatibilité avec le
    capital. Mois [debut, fin] (AAAA-MM, inclus) : toute la zone de recherche par défaut."""
    debut, fin = debut or debut_donnees(sym), fin or FIN_RECHERCHE
    d, cib = lire_jeu(sym, debut, fin, TRADES_MESURES, ["min_jour", "cout_sigma", "l_sigma_pb"])
    X = d["X"]
    col = {n: i for i, n in enumerate(d["noms"])}
    t = d["t_dec"]
    heure = (X[:, col["min_jour"]] // 60).astype(np.int64)
    cs = X[:, col["cout_sigma"]].astype(np.float64)
    sig_pb = np.exp(X[:, col["l_sigma_pb"]].astype(np.float64))
    prix, u = d["prix"].astype(np.float64), d["unite"].astype(np.float64)
    sp = 2.0 * d["demi"].astype(np.float64)
    spread_pb = sp / prix * 1e4
    recent = t >= _s(RECENT + "-01")
    if not recent.any():
        raise ValueError(f"{sym} : aucune décision depuis {RECENT} entre {debut} et {fin}, rien à décrire")
    jours = jours_de(d, np.ones(t.shape[0], bool))
    jours_recents = jours_de(d, recent)
    dernier = t >= _s(date_iso(int(t[-1]) // 86400)[:7] + "-01")
    res = {"symbole": sym, "fusion": horaires.nom_fusion(sym), "source": source(sym), "periode": [debut, fin], "recent_depuis": RECENT,
           "n_decisions": int(t.shape[0]), "n_jours": int(jours.shape[0]), "minutes_ouvertes_par_jour": float(t.shape[0] / max(1, jours.shape[0])),
           "prix_median_recent": float(np.median(prix[recent])), "prix_median_dernier_mois": float(np.median(prix[dernier])),
           "spread_points_median_recent": float(np.median(sp[recent])),
           "spread_pb_median_recent": float(np.median(spread_pb[recent])),
           "sigma_1min_pb_median_recent": float(np.median(sig_pb[recent])), "cout_sur_sigma_median_recent": float(np.median(cs[recent])),
           "cout_sur_sigma_median": float(np.median(cs))}
    # heure par heure (période récente commune à tous les indices)
    par_heure = []
    for h in range(24):
        m = recent & (heure == h)
        if m.sum() < 500:
            continue
        par_heure.append({"heure_serveur": h, "n": int(m.sum()), "spread_pb": float(np.median(spread_pb[m])),
                          "sigma_1min_pb": float(np.median(sig_pb[m])), "cout_sur_sigma": float(np.median(cs[m]))})
    res["par_heure"] = par_heure
    # mouvement exploitable et occasions : pour chaque trade type, avec un devin qui choisit toujours le bon sens
    devin, stops = [], {}
    for (tp, sl, duree) in TRADES_MESURES:
        c = cib[(tp, sl, duree)]
        ok = c["ok"] & recent
        mieux = np.maximum(c["pa"], c["pv"])
        hasard = 0.5 * (c["pa"] + c["pv"])
        # occasion = le bon sens gagne au moins 3 fois le spread, net ; comptées sans chevauchement
        occasion = ok & (mieux >= 3.0 * sp)
        duree_m = np.where(c["pa"] >= c["pv"], c["da"], c["dv"])
        pris = calculs.une_a_la_fois(t, duree_m, occasion)
        stops[f"{tp:g}x{sl:g}_{duree}s"] = float(np.median(sl * u[ok] / prix[ok]))
        devin.append({"objectif": tp, "stop": sl, "duree_s": duree,
                      "hasard_en_unites": float(np.mean(hasard[ok] / u[ok])), "hasard_en_spreads": float(np.mean(hasard[ok] / sp[ok])),
                      "devin_en_unites": float(np.mean(mieux[ok] / u[ok])), "devin_en_spreads": float(np.mean(mieux[ok] / sp[ok])),
                      "part_decisions_occasion": float(occasion.sum() / max(1, ok.sum())),
                      "occasions_par_jour_sans_chevauchement": float(pris.sum() / max(1, jours_recents.shape[0])),
                      "stop_median_pb": 1e4 * stops[f"{tp:g}x{sl:g}_{duree}s"], "duree_moyenne_s": float(np.mean(duree_m[ok]))})
    res["devin"] = devin
    res["capital"] = capital.compatibilite(res["fusion"], res["prix_median_dernier_mois"], stops, calculs.RISQUE)
    return res


# ------------------------------------------------------------------ banc de signaux simples
def nombre_de_regles() -> int:
    """Nombre de règles simples du banc (elles ne dépendent pas des données)."""
    noms = list(jeu.indicateurs.NOMS)
    return len(signaux.regles(np.zeros((1, len(noms)), np.float32), noms))


def banc_signaux(sym: str, protocole: str, v: dict) -> dict:
    """Rend {res, dec, plis (fiches de la recette), d, cib}, comme `banc_ia`."""
    profils = [tuple(x) for x in v["trades"]]
    d, cib = lire_jeu(sym, *mois_a_lire(sym, protocole), profils)
    t, jour = d["t_dec"], d["jour"].astype(np.int64)
    sel = v["selection"]
    risque, levier = float(v["risque"]), calculs.levier_de(sym)
    regles = signaux.regles(d["X"], d["noms"])
    filtres = {f: signaux.filtre(d["X"], d["noms"], f) for f in v.get("filtres", signaux.FILTRES)}
    col = {n: i for i, n in enumerate(d["noms"])}
    heure = (d["X"][:, col["min_jour"]] // 60).astype(np.int64)
    pris: dict[tuple, dict] = {}
    for tr in profils:
        sl, c = tr[1], cib[tr]
        for nom, (famille, sens) in regles.items():
            for nf, mf in filtres.items():
                cand = c["ok"] & mf & (sens != 0)
                if cand.sum() < 200:
                    continue
                dur = np.where(sens > 0, c["da"], c["dv"])
                k = np.where(calculs.une_a_la_fois(t, dur, cand))[0]
                pnl = np.where(sens[k] > 0, c["pa"][k], c["pv"][k])
                r = calculs.rendement({"prix": d["prix"][k], "unite": d["unite"][k]}, pnl, sl, risque, levier)
                pris[(nom, nf, tr)] = {"k": k, "sens": sens[k], "pnl": pnl, "r": r, "jour": jour[k], "duree": dur[k], "famille": famille}
    res = {"symbole": sym, "fusion": horaires.nom_fusion(sym), "protocole": protocole, "genre": "signaux",
           "n_reglages_essayes": len(regles) * len(filtres) * len(profils), "n_reglages_avec_assez_de_signaux": len(pris), "plis": []}
    res["spread_trop_large"] = spreads_ecartes(d, [p["test"] for p in plis(sym, protocole)])
    hors = {"jours": [], "gains": []}
    dec, tous_r, toutes_heures, fiches = [], [], [], []
    for pli in plis(sym, protocole):
        fiches.append({k: pli[k] for k in ("nom", *recettes.DATES)} | {"jeu": None})
        m_app = _masque(jour, (pli["ajust"][0], pli["valid"][1]))
        m_test = _masque(jour, pli["test"])
        j_app, cotes = jours_de(d, m_app), jours_de(d, m_test)
        if j_app.shape[0] < 20 or cotes.shape[0] < 20:
            res["plis"].append({"pli": pli["nom"], "ecarte": "pas assez de données", "jours_apprentissage": int(j_app.shape[0]),
                                "jours_test": int(cotes.shape[0])})
            _sans_trade(hors, pli["test"])
            continue
        j_test = np.union1d(journees_du_juge(pli["test"]), cotes)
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
            g_test, r_test, j_trades = np.zeros(j_test.shape[0]), np.zeros(0), np.zeros(0, np.int64)
            ligne_choix = None
            hh = np.zeros(0, np.int64)
        else:
            jeu_du_pli = {"genre": "signaux", "regle": choix[0], "filtre": choix[1], "trades": [list(choix[2])], "seuil": 1.0}
            idx = np.where(m_test)[0]
            notes = recettes.noter(jeu_du_pli, d["X"][idx], d["noms"], [], recettes.permis_de(cib, [choix[2]], idx))
            x = recettes.jouer(d, cib, [choix[2]], idx, notes, 1.0, risque, levier)
            g_test = calculs.gains_du_jour(x["jour"], x["r"], j_test)
            r_test, j_trades = x["r"], x["jour"]
            hh = heure[x["k"]]
            dec.append(_decisions(d, x, risque, levier))
            fiches[-1]["jeu"] = jeu_du_pli
            ligne_choix = {"regle": choix[0], "famille": pris[choix]["famille"], "filtre": choix[1], "trade": list(choix[2]),
                           "note_selection_pb": note_c * 1e4}
        j_test, g_test = _comme_le_juge(pli["test"], j_test, g_test, j_trades)
        res["plis"].append({"pli": pli["nom"], "jours_test": int(j_test.shape[0]), "choix": ligne_choix, "test": calculs.resume(g_test, r_test)})
        hors["jours"] += [int(x) for x in j_test]
        hors["gains"] += [float(x) for x in g_test]
        tous_r.append(r_test)
        toutes_heures.append(hh)
    jt = np.asarray(hors["jours"], dtype=np.int64)
    par_reglage = []
    for x in pris.values():
        m = np.isin(x["jour"], jt)
        par_reglage.append(calculs.gains_du_jour(x["jour"][m], x["r"][m], jt))
    res["sharpes_des_reglages"] = _sharpes(par_reglage)
    return {"res": _fin_banc(res, hors, tous_r, toutes_heures), "dec": _concat(dec), "plis": fiches, "d": d, "cib": cib}


# ------------------------------------------------------------------ bancs d'IA
def cles_ia(v: dict) -> list[tuple]:
    """Ce que la variante apprend à part, dans l'ordre de la grille : chaque clé, jouée à chaque quantile, est un réglage."""
    trades = [tuple(x) for x in v["trades"]]
    if v["genre"] == "ia":
        return trades
    if v["genre"] == "ia_filtre":
        return [(r, tr) for r in v["regles"] for tr in trades]
    if v["genre"] == "ia_trades":
        inconnus = set(v["criteres"]) - set(recettes.CRITERES)
        if inconnus:
            raise ValueError(f"critères inconnus : {inconnus}")
        return [(c,) for c in v["criteres"]]
    raise ValueError(f"genre de variante inconnu : {v['genre']}")


def _apprendre_le_pli(d: dict, cib: dict, v: dict, m_aj: np.ndarray, m_va: np.ndarray, fils: int) -> tuple[dict, list[dict]]:
    """Modèles d'un pli : ({clé: (fiche du jeu, modèles relus)}, une ligne de rapport par modèle). Une clé sans assez d'exemples manque."""
    noms, trades, jeux, lignes = list(d["noms"]) + ["cote"], [tuple(x) for x in v["trades"]], {}, []

    def ligne(m, t0: float, **plus) -> dict:
        return plus | {"arbres": int(m.best_iteration or 0), "duree_s": round(time.time() - t0, 1),
                       "importance": sorted(((float(g), n) for g, n in zip(m.feature_importance("gain"), noms)), reverse=True)[:12]}

    if v["genre"] == "ia_filtre":
        heures = v.get("filtre", "toutes_heures")
        garde = signaux.filtre(d["X"], d["noms"], heures)
        for regle in v["regles"]:
            sens = np.where(garde, signaux.regles(d["X"], d["noms"], seulement=regle)[regle][1], 0)
            for tr in trades:
                t0 = time.time()
                m = modele.entrainer_filtre(d, cib[tr], sens, m_aj, m_va, v.get("modele"), fils)
                if m is None:
                    lignes.append({"regle": regle, "trade": list(tr), "ecarte": "pas assez de signaux"})
                    continue
                texte, fige = modele.figer(m, fils)
                jeux[(regle, tr)] = ({"genre": "ia_filtre", "regle": regle, "filtre": heures, "trades": [list(tr)], "modeles": [{"texte": texte}]}, [fige])
                lignes.append(ligne(m, t0, regle=regle, trade=list(tr)))
        return jeux, lignes
    fiches, figes = [], []
    for tr in trades:
        t0 = time.time()
        m, cout = modele.entrainer(d, cib[tr], m_aj, m_va, reglages=v.get("modele"), fils=fils)
        texte, fige = modele.figer(m, fils)
        fiches.append({"texte": texte, "cout": list(cout)})
        figes.append(fige)
        lignes.append(ligne(m, t0, trade=list(tr), cout_a_b=list(cout)))
    if v["genre"] == "ia":
        return {tr: ({"genre": "ia", "trades": [list(tr)], "modeles": [f]}, [m]) for tr, f, m in zip(trades, fiches, figes)}, lignes
    return {(c,): ({"genre": "ia_trades", "critere": c, "trades": [list(tr) for tr in trades], "modeles": fiches}, figes) for c in v["criteres"]}, lignes


def _nom_du_choix(jeu: dict) -> dict:
    return {k: jeu[k] for k in ("regle", "filtre", "critere") if k in jeu} | ({"trade": jeu["trades"][0]} if len(jeu["trades"]) == 1 else {"trades": jeu["trades"]})


def banc_ia(sym: str, protocole: str, v: dict, fils: int = 2, sans_test: bool = False) -> dict:
    """Marche en avant d'un genre d'IA (ia, ia_filtre, ia_trades). Rend {res, dec, plis (fiches de la recette), d, cib}.

    `sans_test` : s'arrête, dans chaque pli, avant tout calcul sur ses journées de test (apprentissage et notes de validation
    seulement) ; rien de ce qui a été mesuré n'est rendu, sauf les durées. La validation d'un pli peut jouer des journées qui sont le
    test d'un pli PRÉCÉDENT, comme dans la vraie marche en avant. Le dernier test n'est même pas lu."""
    profils = [tuple(x) for x in v["trades"]]
    mois = mois_a_lire(sym, protocole)
    if sans_test:
        mois = (mois[0], date_iso(max(p["valid"][1] for p in plis(sym, protocole)) - 1)[:7])
    d, cib = lire_jeu(sym, *mois, profils)
    jour = d["jour"].astype(np.int64)
    sel = v["selection"]
    risque, levier = float(v["risque"]), calculs.levier_de(sym)
    heure = (d["X"][:, d["noms"].index("min_jour")] // 60).astype(np.int64)
    quantiles = [float(q) for q in v["quantiles"]]
    reglages = [(cle, q) for cle in cles_ia(v) for q in quantiles]
    res = {"symbole": sym, "fusion": horaires.nom_fusion(sym), "protocole": protocole, "genre": v["genre"],
           "n_reglages_essayes": len(reglages), "plis": []}
    if not sans_test:
        res["spread_trop_large"] = spreads_ecartes(d, [p["test"] for p in plis(sym, protocole)])
    passe = {rg: [] for rg in reglages}                      # gains du jour des périodes de test déjà passées, par réglage
    j_passes: list[np.ndarray] = []                          # leurs journées, dans le même ordre
    hors = {"jours": [], "gains": []}
    dec, tous_r, toutes_heures, fiches = [], [], [], []
    for pli in plis(sym, protocole):
        t0 = time.time()
        fiches.append({k: pli[k] for k in ("nom", *recettes.DATES)} | {"jeu": None})
        m_aj, m_va = _masque(jour, pli["ajust"]), _masque(jour, pli["valid"])
        j_va = jours_de(d, m_va)
        it = np.zeros(0, np.int64) if sans_test else np.where(_masque(jour, pli["test"]))[0]
        cotes = np.unique(jour[it])
        if m_aj.sum() < 20000 or j_va.shape[0] < 15 or (cotes.shape[0] < 20 and not sans_test):
            res["plis"].append({"pli": pli["nom"], "ecarte": "pas assez de données", "lignes_apprentissage": int(m_aj.sum()),
                                "jours_validation": int(j_va.shape[0]), "jours_test": int(cotes.shape[0])})
            _sans_trade(hors, pli["test"])
            continue
        iv = np.where(m_va)[0]
        jeux, lignes = _apprendre_le_pli(d, cib, v, m_aj, m_va, fils)
        t1 = time.time()
        g_va, nb_va, suite = {}, {}, {}
        for cle, (jeu_du_pli, modeles) in jeux.items():
            trades = [tuple(t) for t in jeu_du_pli["trades"]]
            nv = recettes.noter(jeu_du_pli, d["X"][iv], d["noms"], modeles, recettes.permis_de(cib, trades, iv))
            finies = nv[0][np.isfinite(nv[0])]
            if finies.shape[0] == 0:
                continue
            nt = None if sans_test else recettes.noter(jeu_du_pli, d["X"][it], d["noms"], modeles, recettes.permis_de(cib, trades, it))
            for q in quantiles:
                seuil = float(np.quantile(finies, q))
                xv = recettes.jouer(d, cib, trades, iv, nv, seuil, risque, levier)
                g_va[(cle, q)] = calculs.gains_du_jour(xv["jour"], xv["r"], j_va)
                nb_va[(cle, q)] = int(xv["r"].shape[0])
                suite[(cle, q)] = (jeu_du_pli, trades, nt, seuil)
        if sans_test:
            res["plis"].append({"pli": pli["nom"], "lignes_apprentissage": int(m_aj.sum()), "apprentissage_s": round(t1 - t0, 1),
                                "validation_s": round(time.time() - t1, 1), "modeles": [{k: x[k] for k in x if k != "importance"} for x in lignes]})
            continue
        j_te = np.union1d(journees_du_juge(pli["test"]), cotes)
        ligne = {"pli": pli["nom"], "jours_validation": int(j_va.shape[0]), "jours_test": int(j_te.shape[0]), "modeles": lignes}
        # sélection glissante : meilleure note sur les tests déjà passés et la validation du pli, une fois par journée
        choix, note_c = None, 0.0
        for rg in reglages:
            if nb_va.get(rg, 0) < int(sel["min_trades"]):
                continue
            note = _note(une_fois_par_jour(j_passes, passe[rg], j_va, g_va[rg]), sel)
            if note > note_c:
                choix, note_c = rg, note
        # sur les journées de test : chaque réglage est joué pour nourrir la sélection des plis SUIVANTS (ces journées
        # seront alors du passé), mais seul le réglage choisi est publié
        x_choisi = None
        for rg in reglages:
            if rg not in suite:                                                # rien appris pour ce réglage : aucun trade
                passe[rg].append(np.zeros(j_te.shape[0]))
                continue
            _, trades, nt, seuil = suite[rg]
            xt = recettes.jouer(d, cib, trades, it, nt, seuil, risque, levier)
            passe[rg].append(calculs.gains_du_jour(xt["jour"], xt["r"], j_te))
            if rg == choix:
                x_choisi = xt
        j_passes.append(j_te)
        if choix is None:
            g, r, hh, j_trades = np.zeros(j_te.shape[0]), np.zeros(0), np.zeros(0, np.int64), np.zeros(0, np.int64)
            ligne["choix"] = None
        else:
            g, r, hh, j_trades = passe[choix][-1], x_choisi["r"], heure[x_choisi["k"]], x_choisi["jour"]
            dec.append(_decisions(d, x_choisi, risque, levier))
            fiches[-1]["jeu"] = suite[choix][0] | {"seuil": suite[choix][3]}
            ligne["choix"] = _nom_du_choix(suite[choix][0]) | {"quantile": choix[1], "note_selection_pb": note_c * 1e4, "trades_validation": nb_va[choix]}
        j_te, g = _comme_le_juge(pli["test"], j_te, g, j_trades)
        ligne["jours_test"], ligne["test"] = int(j_te.shape[0]), calculs.resume(g, r)
        res["plis"].append(ligne)
        hors["jours"] += [int(x) for x in j_te]
        hors["gains"] += [float(x) for x in g]
        tous_r.append(r)
        toutes_heures.append(hh)
    if sans_test:
        return {"res": res}
    res["sharpes_des_reglages"] = _sharpes([np.concatenate(x) for x in passe.values() if x])
    return {"res": _fin_banc(res, hors, tous_r, toutes_heures), "dec": _concat(dec), "plis": fiches, "d": d, "cib": cib}


def _sans_trade(hors: dict, bornes: tuple[int, int]) -> None:
    """Pli écarté faute de données : ses journées comptent pour zéro, comme chez le juge."""
    jours = journees_du_juge(bornes)
    hors["jours"] += [int(x) for x in jours]
    hors["gains"] += [0.0] * jours.shape[0]


def _sharpes(gains: list[np.ndarray]) -> list[float]:
    """Sharpe journalier de chaque réglage de la grille sur les journées de test, rangés par valeur : ils ne disent pas lequel
    est lequel. Ils ne servent qu'à la correction du nombre d'essais (variance des Sharpe, outils/stats.py)."""
    s = [stats.sharpe(np.log1p(np.maximum(g, -0.999999))) for g in gains]
    return sorted(round(x, 6) for x in s if np.isfinite(x))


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
    return {"rapport": base / f"{racine}.json", "proposees": base / f"{racine}_proposees.npz", "decisions": base / f"{racine}_decisions.npz",
            "table": base / f"{racine}.parquet", "score": base / f"{racine}_score.json", "recette": base / "recettes" / racine / "recette.json"}


def _sha256(chemin: Path) -> str:
    with open(chemin, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def empreinte_du_code() -> str:
    """Empreinte des programmes du banc qui font les chiffres (dossier libre : il n'est pas dans les juges)."""
    h = hashlib.sha256()
    for nom in ("calculs", "etape2", "indicateurs", "jeu", "modele", "recettes", "signaux"):
        h.update(Path(__file__).with_name(f"{nom}.py").read_bytes())
    return h.hexdigest()


def taille_de_grille(v: dict) -> int:
    """Nombre de réglages que la variante essaie sur un indice et un protocole."""
    if v["genre"] == "signaux":
        return len(v["trades"]) * len(v.get("filtres", signaux.FILTRES)) * nombre_de_regles()
    return len(cles_ia(v)) * len(v["quantiles"])


def empreinte_essai(sym: str, protocole: str, v: dict) -> str:
    """Empreinte d'un banc, connue avant la mesure : variante, code, juges, indice, protocole et contenu des mois lus. Refaire la
    même mesure n'est pas un nouvel essai ; changer un seul de ces éléments en est un."""
    h = hashlib.sha256("|".join((empreinte_variante(v), empreinte_du_code(), empreintes.empreinte_globale(), sym, protocole)).encode())
    for y, m in jeu.mois_entre(*mois_a_lire(sym, protocole)):
        ch = jeu.chemin(sym, y, m)
        h.update(f"|{ch.name}:{_sha256(ch) if ch.exists() else 'absent'}".encode())
    return h.hexdigest()


def calculer(sym: str, protocole: str, v: dict, fils: int, dossier: Path) -> tuple[dict, dict]:
    """Le calcul d'un banc, sans compteur ni rapport : (résultats, décisions dans l'ordre du temps). Écrit la recette du champion
    dans `dossier`, la relit du disque et exige qu'elle redonne exactement les décisions."""
    x = banc_signaux(sym, protocole, v) if v["genre"] == "signaux" else banc_ia(sym, protocole, v, fils)
    d, cib, risque, levier = x["d"], x["cib"], float(v["risque"]), calculs.levier_de(sym)
    chemin = recettes.ecrire(dossier, {"symbole": sym, "protocole": protocole, "variante": v["nom"], "sha256_variante": empreinte_variante(v), "genre": v["genre"],
                                       "risque": risque, "periode": list(periode_du_juge(sym, protocole)), "mois_lus": list(mois_a_lire(sym, protocole))}, x["plis"])
    refaites = _concat([_decisions(d, y, risque, levier) for y in recettes.refaire(chemin, d, cib)])
    autres = [k for k in refaites if not np.array_equal(refaites[k], x["dec"][k])]
    if autres:
        raise RuntimeError(f"la recette relue ne redonne pas les décisions du banc : {autres}")
    ordre = np.argsort(x["dec"]["t_dec"], kind="stable")
    return x["res"], {k: y[ordre] for k, y in x["dec"].items()}


def _refuser_le_vrai_compteur(protocole: str) -> None:
    if protocole == "essai" and essais.JOURNAL.resolve() == VRAI_COMPTEUR.resolve():
        raise ValueError("le protocole « essai » ne sert qu'à la mise au point : ses chiffres n'entrent pas dans le vrai compteur des "
                         "essais ; le lancer dans un bac à sable (python3 -m labo.banc.essais_banc --reel)")


def _reglages_essayes(sym: str, protocole: str, v: dict) -> str:
    """Ce qu'un banc essaie, sans le nom de la variante ni ses textes, et sans l'empreinte du code : une variante renommée, ou un
    commentaire changé dans le code, n'efface pas ce qui a déjà été vu."""
    x = {k: y for k, y in v.items() if k not in ("nom", "famille", "description")}
    return f"{sym} {protocole} (réglages {empreinte_variante(x)[:16]})"


def _origine(sym: str, protocole: str, v: dict) -> str:
    return f"banc {v['nom']} {_reglages_essayes(sym, protocole, v)}"


def premiere_vue(sym: str, protocole: str, v: dict, lignes: list[dict]) -> int | None:
    """Place, dans les lignes du compteur, du premier banc de ces réglages sur cet indice et ce protocole (None : jamais fait)."""
    return next((i for i, x in enumerate(lignes) if x["genre"] == "variantes" and str(x.get("origine")).startswith("banc ")
                 and str(x["origine"]).endswith(_reglages_essayes(sym, protocole, v))), None)


def _inscrire_la_grille(sym: str, protocole: str, v: dict, empreinte: str, tour: int | None) -> int:
    """Toute la grille au compteur, une seule fois par empreinte (le compteur rend la ligne déjà écrite). Rend sa taille."""
    n = taille_de_grille(v)
    essais.noter(ETAPE, _origine(sym, protocole, v), n, empreinte=empreinte, tour=tour)
    return n


def _inscrire_les_sharpes(sym: str, protocole: str, v: dict, res: dict, tour: int | None) -> None:
    """La ligne des Sharpe d'un banc fini, une seule fois aussi."""
    if res["sharpes_des_reglages"]:
        essais.noter(ETAPE, f"{_origine(sym, protocole, v)} : Sharpe des {res['n_reglages_essayes']} réglages", 1, sharpes=res["sharpes_des_reglages"],
                     jours=res["hors_echantillon"]["n_jours"] or None, tour=tour,
                     empreinte=hashlib.sha256(f"{res['empreinte_essai']}|{res['sha256_proposees']}".encode()).hexdigest())


def _sans_duree(x):
    if isinstance(x, dict):
        return {k: _sans_duree(y) for k, y in x.items() if k not in ("duree_s", "temps_calcul_s", "sha256_contenu")}
    return [_sans_duree(y) for y in x] if isinstance(x, list) else x


def empreinte_du_contenu(rapport: dict) -> str:
    """Empreinte de tout ce que dit le rapport d'un banc, durées mises à part (elles changent d'un passage à l'autre)."""
    x = _sans_duree(json.loads(json.dumps(rapport, default=float)))
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode("utf-8")).hexdigest()


@contextlib.contextmanager
def seul_sur_le_banc(nom_variante: str, sym: str, protocole: str, attendre: bool = True):
    """Un seul programme à la fois calcule un banc donné. Rend vrai quand la place est prise ; faux si un autre programme y
    travaille et que `attendre` est faux. Le verrou porte sur le dossier de la recette et tombe tout seul si le programme est tué."""
    dossier = chemins(nom_variante, sym, protocole)["recette"].parent
    dossier.mkdir(parents=True, exist_ok=True)
    f = os.open(dossier, os.O_RDONLY)
    try:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | (0 if attendre else fcntl.LOCK_NB))
        except BlockingIOError:
            yield False
        else:
            yield True
    finally:
        os.close(f)


def banc_fini(sym: str, protocole: str, v: dict, fils: int, tour: int) -> dict | None:
    """Rapport d'un banc déjà fini pendant CE tour (avant une coupure, ou par un second programme) ; None s'il est à faire.

    Il n'est relu que si rien n'a changé : variante, code, juges et données (`empreinte_essai`), nombre de fils, chiffres du rapport
    (`empreinte_du_contenu`), décisions, recette et chacun de ses modèles. Ses deux lignes du compteur sont redemandées : déjà là, elles ne sont pas comptées deux fois."""
    ch = chemins(v["nom"], sym, protocole)
    res = _lire(ch["rapport"])
    if not res or res.get("tour") != tour or res.get("fils") != fils or res.get("empreinte_essai") != empreinte_essai(sym, protocole, v):
        return None
    if res.get("sha256_contenu") != empreinte_du_contenu(res):
        return None
    try:
        if _sha256(ch["proposees"]) != res["sha256_proposees"]:
            return None
        recettes.exiger_intacte(ch["recette"], res["sha256_recette"])
    except (OSError, ValueError, KeyError):
        return None
    _inscrire_la_grille(sym, protocole, v, res["empreinte_essai"], tour)
    _inscrire_les_sharpes(sym, protocole, v, res, tour)
    return res


def banc(sym: str, protocole: str, v: dict, fils: int = 2, tour: int | None = None) -> dict:
    """Lance la variante sur un indice ; écrit le rapport et les décisions prises sur les journées de test.

    La grille entière est inscrite au compteur des essais AVANT la mesure (une panne ou une coupure ne l'efface pas), puis une
    ligne de plus avec les Sharpe, avant que le résultat soit écrit. `tour` : tour de boucle ouvert, s'il y en a un."""
    t0 = time.time()
    _refuser_le_vrai_compteur(protocole)
    empreinte = empreinte_essai(sym, protocole, v)
    n = _inscrire_la_grille(sym, protocole, v, empreinte, tour)
    ch = chemins(v["nom"], sym, protocole)
    ch["rapport"].parent.mkdir(parents=True, exist_ok=True)
    res, dec = calculer(sym, protocole, v, fils, ch["recette"].parent)
    if res["n_reglages_essayes"] != n:
        raise RuntimeError(f"{_origine(sym, protocole, v)} : {res['n_reglages_essayes']} réglages essayés, {n} inscrits au compteur")
    np.savez_compressed(ch["proposees"], **dec)
    res.update({"variante": v, "sha256_variante": empreinte_variante(v), "sha256_code": empreinte_du_code(),
                "sha256_proposees": _sha256(ch["proposees"]), "recette": str(ch["recette"].relative_to(RACINE)),
                "sha256_recette": _sha256(ch["recette"]), "fils": int(fils), "mois_lus": list(mois_a_lire(sym, protocole)), "n_decisions": int(dec["t_dec"].shape[0]),
                "empreinte_juges": empreintes.empreinte_globale(), "empreinte_essai": empreinte, "tour": tour, "temps_calcul_s": round(time.time() - t0, 1)})
    res["sha256_contenu"] = empreinte_du_contenu(res)
    _inscrire_les_sharpes(sym, protocole, v, res, tour)
    _ecrire(ch["rapport"], res)
    return res


def duree(sym: str, protocole: str, v: dict, fils: int) -> dict:
    """Durée et mémoire d'un banc d'IA : rien n'est calculé sur le test du pli en cours (`banc_ia`, `sans_test`) et aucun gain n'est
    montré. Rien à inscrire au compteur des essais, rien d'écrit."""
    if v["genre"] == "signaux":
        raise ValueError("la commande « duree » mesure les bancs qui apprennent (genres d'IA)")
    t0 = time.time()
    res = banc_ia(sym, protocole, v, fils, sans_test=True)["res"]
    return {"commande": "duree", "variante": v["nom"], "symbole": sym, "protocole": protocole, "fils": fils, "duree_s": round(time.time() - t0, 1),
            "memoire_au_plus_haut_go": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2), "plis": res["plis"]}


# ------------------------------------------------------------------ table officielle (moteur) et score (juge)
def _avec_silences(m: dict) -> dict:
    """Option `sec` de moteur.vers_table (colonne « silence »), si cette version du moteur la connaît ; sinon rien."""
    return {"sec": m["sec"]} if "sec" in inspect.signature(moteur.vers_table).parameters else {}


def simuler_par_mois(sym: str, dec: dict, periode: tuple[str, str], motif: str) -> tuple:
    """Rejoue les décisions dans le moteur, mois par mois, avec la règle de fin de lecture du rejeu au tick : quelques jours
    de suite après chaque mois, doublés tant qu'un ordre reste ouvert, jamais au-delà de la période jugée (donc jamais
    au-delà de la zone de recherche). Rend (liste d'ordres où `groupe` est le rang de la décision, décisions non admises)."""
    import pandas as pd
    debut, fin = zones.exiger_recherche(*periode)
    t_dec, fin_s, pm = dec["t_dec"], acces._s(fin), marche.parametres_moteur()
    tables, non_admises = [], np.zeros(t_dec.shape[0], bool)
    for bloc in rejouer_ticks._blocs(debut, fin):
        sel = np.where((t_dec >= bloc["d"]) & (t_dec < bloc["f"]))[0]
        if sel.shape[0] == 0:
            continue
        suite = rejouer_ticks.JOURS_DE_SUITE
        while True:
            iso_b = rejouer_ticks._fin_de_bloc(bloc, fin, suite)
            b = min(acces._s(iso_b), fin_s)
            m = None                                                  # libère l'ancien marché avant de lire le nouveau
            m = zones.charger_marche(sym, bloc["iso_a"], iso_b, motif)
            o = {k: dec[k][sel] for k in ("t_dec", "sens", "tp", "sl", "duree_max")}
            lim = marche.limites(m, o["t_dec"], sym)
            o["t_limite"] = lim["t_limite"]
            r = moteur.simuler(m, o, **pm)
            if b >= fin_s or not rejouer_ticks._inacheve(r, b):
                break
            suite = max(1, 2 * suite)
        admis = lim["admis"](o["duree_max"])
        non_admises[sel] = ~admis
        tables.append(moteur.vers_table(r, o, dec["fraction"][sel], selection=admis, groupe=sel, **_avec_silences(m)))
    if tables:
        return pd.concat(tables, ignore_index=True), non_admises
    r = {k: np.zeros(0, np.int8 if k == "etat" else np.int64 if k.startswith("t_") else np.float64)
         for k in ("etat", "t_entree", "prix_entree", "t_sortie", "prix_sortie", "prix_ref", "demi_entree")}
    o = {k: dec[k][:0] for k in ("t_dec", "sens", "tp", "sl")}
    return moteur.vers_table(r, o, np.zeros(0), **_avec_silences({"sec": np.zeros(0, np.int64)})), non_admises


def table_officielle(sym: str, dec: dict, periode: tuple[str, str], motif: str) -> tuple:
    """Liste d'ordres officielle d'une suite de décisions. Rend (liste au format du juge, décisions gardées, renseignements).

    Sont retirées : les décisions hors de la période jugée ou non admises par `marche.limites` (le rejeu au tick les
    refuserait), celles prises alors que la position précédente est encore ouverte dans le moteur, celles que le moteur
    n'exécute pas, et les ordres pour lesquels le compte n'a plus de place (taille 0 rendue par `score.plafonner_tailles`).
    Les décisions gardées portent les tailles de la liste, ligne pour ligne : les rejouer redonne exactement la liste."""
    t_dec = dec["t_dec"]
    if (np.diff(t_dec) < 0).any():
        raise ValueError("décisions non triées par instant")
    dehors = (t_dec < acces._s(periode[0])) | (t_dec >= acces._s(periode[1]))
    table, non_admises = simuler_par_mois(sym, dec, periode, motif)
    executes = len(table)
    table, comptes = calculs.retenir(table, calculs.levier_de(sym))
    k = table["groupe"].to_numpy(np.int64)
    gardees = {key: x[k] for key, x in dec.items()} | {"fraction": table["fraction"].to_numpy(np.float64)}
    table["groupe"] = np.arange(len(table), dtype=np.int64)
    pnl = (table["sens"] * (table["prix_sortie"] - table["prix_entree"])).to_numpy(np.float64)
    ecart = np.abs(pnl - gardees["pnl_echelle"])
    stops = (np.abs(table["prix_entree"] - table["sl_initial"]) / table["prix_entree"]).to_numpy(np.float64)
    return table, gardees, {
        "decisions": int(t_dec.shape[0]), "hors_periode": int(dehors.sum()), "non_admises": int(non_admises.sum()),
        "non_executees": int(t_dec.shape[0] - dehors.sum() - non_admises.sum()) - executes, **comptes, "ordres": int(len(table)),
        "encore_ouverts_a_la_fin": int(table["ouvert_fin"].astype(bool).sum()),
        "silences_traverses": int(table["silence"].sum()) if "silence" in table.columns else None,
        **spreads_declares(table), "stop_median_part_du_prix": float(np.median(stops)) if len(table) else None,
        "ecart_max_avec_l_echelle_points": float(ecart.max()) if len(table) else 0.0,
        "ecarts_avec_l_echelle": int((ecart > 1e-3 * np.maximum(1.0, np.abs(pnl))).sum())}


def spreads_declares(table) -> dict:
    """Médiane des spreads déclarés de la liste (pb du prix), et ce que le juge des interdits dirait des spreads si les coûts étaient
    multipliés par 1,5 (liste de la stabilité « frais × 1,5 ») : mesure seulement, aucun seuil ne bouge."""
    if not len(table):
        return {"spread_median_pb": None, "spread_refuse": None, "spread_refuse_a_une_fois_et_demie": None}
    s = table["cout_spread_frac"].to_numpy(np.float64)

    def refuse(x: np.ndarray) -> bool:
        return bool((x > interdits.SPREAD_MAX).sum() > interdits._limite(x.shape[0], interdits.PART_ORDRES_AU_DELA) or np.median(x) > interdits.SPREAD_MEDIAN_MAX)

    return {"spread_median_pb": float(np.median(s)) * 1e4, "spread_refuse": refuse(s), "spread_refuse_a_une_fois_et_demie": refuse(1.5 * s)}


def par_periode(sc: dict, longueur: int) -> list[dict]:
    """Résultat du juge découpé par année (`longueur` = 4 caractères de la date) ou par mois (7) : stabilité."""
    noms = np.array([date_iso(j)[:longueur] for j in sc["_jours"]])
    trades = np.array([date_iso(j)[:longueur] for j in sc["_trades"]["jour"]], dtype=noms.dtype)
    r = sc["_trades"]["r"].to_numpy(np.float64)
    res = []
    for nom in np.unique(noms):
        m, mt = noms == nom, trades == nom
        res.append({"periode": str(nom), "n_jours": int(m.sum()), "croissance_jour_pb": float(np.expm1(sc["_croissances"][m].mean())) * score.PB,
                    "trades_par_jour": float(mt.sum() / m.sum()), "win_rate": float((r[mt] > 0).mean()) if mt.any() else None,
                    "part_journees_gagnantes": float((sc["_gains"][m] > 0).mean())})
    return res


def refaire_la_liste(sym: str, protocole: str, v: dict, sortie: Path, fils: int) -> dict:
    """Refait la liste d'ordres officielle à partir de RIEN (lecture du jeu, apprentissage, choix, moteur) dans le fichier `sortie`,
    sans lire ni écrire aucun résultat du banc : c'est la commande que relance outils/reproduire.py. Le compteur des essais ne bouge
    pas : refaire la même mesure n'est pas un nouvel essai."""
    with tempfile.TemporaryDirectory(prefix="scalpia_banc_") as tmp:
        _, dec = calculer(sym, protocole, v, fils, Path(tmp))
    table, _, infos = table_officielle(sym, dec, periode_du_juge(sym, protocole), f"étape 2 : liste refaite {v['nom']} {sym} {protocole}")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(sortie, index=False)
    return infos


def rapport_a_jour(sym: str, protocole: str, v: dict) -> dict:
    """Rapport du banc de cette version de la variante. Refusé si ses chiffres, les décisions ou la recette ont changé depuis qu'il est écrit."""
    ch = chemins(v["nom"], sym, protocole)
    rapport = _lire(ch["rapport"])
    if not rapport or rapport.get("sha256_variante") != empreinte_variante(v) or rapport.get("sha256_proposees") != _sha256(ch["proposees"]):
        raise ValueError(f"{sym} {protocole} : pas de banc à jour pour cette version de la variante {v['nom']} (relancer la commande « banc »)")
    if rapport.get("sha256_contenu") != empreinte_du_contenu(rapport):
        raise ValueError(f"{sym} {protocole} : le rapport du banc a été changé depuis qu'il est écrit (relancer la commande « banc »)")
    recettes.lire(ch["recette"], rapport["sha256_recette"])
    return rapport


def officiel(sym: str, protocole: str, v: dict) -> dict:
    """Liste d'ordres officielle (moteur) et score du juge pour la variante sur un indice, avec le levier de cet indice (D065).

    La liste est inscrite au compteur (genre « score », avec son empreinte et son Sharpe) avant que rien ne soit écrit ni rendu :
    dans un tour ou hors d'un tour, coupé ou non, qui a pu voir ce score laisse une trace. Une même liste n'y est qu'une fois."""
    _refuser_le_vrai_compteur(protocole)
    ch = chemins(v["nom"], sym, protocole)
    rapport_a_jour(sym, protocole, v)
    z = np.load(ch["proposees"])
    dec = {key: z[key] for key in z.files}
    periode = periode_du_juge(sym, protocole)
    table, gardees, infos = table_officielle(sym, dec, periode, f"étape 2 : table officielle {v['nom']} {sym} {protocole}")
    sc = score.calculer(table, periode, detail=True, levier_max=score.levier_du_compte(sym))
    essais.noter(ETAPE, f"liste officielle {v['nom']} {sym} {protocole}", 1, sharpes=sc.get("sharpe_jour"), jours=sc.get("n_jours") or None,
                 empreinte=score.empreinte_table(table), genre="score")
    table.to_parquet(ch["table"], index=False)
    np.savez_compressed(ch["decisions"], **gardees)
    ok = sc.get("verdict") == "OK"
    res = {"symbole": sym, "fusion": horaires.nom_fusion(sym), "protocole": protocole, "variante": v["nom"],
           "sha256_variante": empreinte_variante(v), "periode": list(periode), "table": str(ch["table"].relative_to(RACINE)),
           "sha256_table": _sha256(ch["table"]), "decisions": str(ch["decisions"].relative_to(RACINE)),
           "sha256_decisions": _sha256(ch["decisions"]), "levier_du_compte": score.levier_du_compte(sym), "moteur": infos,
           "score": {key: x for key, x in sc.items() if not key.startswith("_")},
           "par_annee": par_periode(sc, 4) if ok else [], "par_mois": par_periode(sc, 7) if ok else [],
           "empreinte_juges": empreintes.empreinte_globale()}
    _ecrire(ch["score"], res)
    return res


# ------------------------------------------------------------------ classement
def _lire(chemin: Path):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _score_valable(x: dict, protocole: str) -> float | None:
    """Score du juge s'il conclut (verdict « OK », nombre fini) ; un score seulement indicatif ne classe rien."""
    s = x.get(f"score_{protocole}")
    return float(s) if x.get(f"verdict_{protocole}") == "OK" and s is not None and np.isfinite(s) else None


def _cle(x: dict, protocole: str) -> tuple:
    """Ordre du classement sur un protocole : score du juge, puis trades gagnants par jour (§3), puis coût / agitation."""
    s = _score_valable(x, protocole)
    return (1e18 if s is None else -s, -(x.get(f"gagnants_par_jour_{protocole}") or 0.0),
            x.get("cout_sur_sigma") if x.get("cout_sur_sigma") is not None else 1e18)


def _comparaison(devant: dict, derriere: dict, protocole: str) -> dict:
    scores = [_score_valable(devant, protocole), _score_valable(derriere, protocole)]
    return {"devant": devant["indice"], "derriere": derriere["indice"], "protocole": protocole, "periode": list(PERIODES[protocole]),
            "scores": scores, "comparable": None not in scores}


def ranger(lignes: list[dict]) -> tuple[list[dict], list[dict]]:
    """Range les indices (règle D052) et dit sur quelle période chaque comparaison a été faite. Rend (ordre, comparaisons).

    Les indices à historique long se rangent entre eux sur le protocole « long ». Un indice à historique court se place juste
    derrière le dernier indice long qu'il ne bat PAS sur le protocole « court » (mêmes journées) : il ne passe donc devant un
    indice long que s'il l'a battu sur la période commune. Les indices courts se rangent entre eux sur « court ».
    Sans score valable du juge des deux côtés sur la période commune, personne n'est battu : l'indice court reste derrière, et
    la comparaison est écrite « comparable : false ». Un indice sans score valable sur son propre protocole finit la liste."""
    longs = sorted([x for x in lignes if x.get("verdict_long")], key=lambda x: _cle(x, "long"))
    courts = sorted([x for x in lignes if not x.get("verdict_long") and x.get("verdict_court")], key=lambda x: _cle(x, "court"))
    sans_score = [x for x in longs if _score_valable(x, "long") is None] + [x for x in courts if _score_valable(x, "court") is None]
    longs, courts = [x for x in longs if x not in sans_score], [x for x in courts if x not in sans_score]
    comparaisons = [_comparaison(a, b, "long") for a, b in zip(longs, longs[1:])]
    places = []
    for x in courts:
        battus = [_score_valable(y, "court") is not None and _cle(x, "court") < _cle(y, "court") for y in longs]
        places.append(max([i + 1 for i, bat in enumerate(battus) if not bat], default=0))
        comparaisons += [_comparaison(x, y, "court") if bat else _comparaison(y, x, "court") for y, bat in zip(longs, battus)]
    comparaisons += [_comparaison(a, b, "court") for a, b in zip(courts, courts[1:])]
    ordre = []
    for i in range(len(longs) + 1):
        ordre += [x for x, p in zip(courts, places) if p == i] + longs[i:i + 1]
    return ordre + sans_score, comparaisons


def refus_de_place(x: dict) -> str | None:
    """Raison pour laquelle un indice classé ne peut être ni premier ni challenger (le challenger peut devenir le premier)."""
    p = "long" if x.get("verdict_long") else "court"
    if _score_valable(x, p) is None:
        return f"pas de score valable du juge sur le protocole {p} (verdict {x.get(f'verdict_{p}')})"
    if not x.get(f"n_trades_{p}"):
        return "aucun trade : la variante n'a rien trouvé à y jouer, son score nul ne mesure rien"
    c = x.get("capital")
    if not c:
        return "compatibilité avec le capital pas encore mesurée (commande « mesures »)"
    if c["exclu"]:
        return f"incompatible avec {c['capital_usd']:g} USD pour les deux lots minimaux supposés"
    return None


def _resultats(sym: str) -> dict:
    """Ce que chaque variante déjà passée au banc a donné sur l'indice, par genre (signaux simples, modèle d'IA simple)."""
    res: dict = {g: {} for g in GENRES}
    for f in sorted((DOSSIER / "bancs").glob(f"*/{sym}_*.json")):
        x = _lire(f) or {}
        if x.get("genre") not in res or x.get("protocole") not in PERIODES or f.name != f"{sym}_{x['protocole']}.json":
            continue
        h = x.get("hors_echantillon") or {}
        sc = _lire(f.with_name(f"{sym}_{x['protocole']}_score.json")) or {}
        s = (sc.get("score") or {}) if sc.get("sha256_variante") == x.get("sha256_variante") else {}
        res[x["genre"]].setdefault(x["variante"]["nom"], {})[x["protocole"]] = {
            "score_du_tri_pb": h.get("score_pb"), "gain_jour_pb": h.get("gain_jour_pb"), "trades_par_jour": h.get("trades_par_jour"),
            "win_rate": h.get("win_rate"), "score_officiel": s.get("score"), "verdict_officiel": s.get("verdict")}
    return res


def _capital(me: dict, stop: float | None, risque: float) -> dict | None:
    """Compatibilité avec le capital : le stop médian de la liste d'ordres si elle existe, sinon ceux des mesures."""
    if "capital" not in me:
        return None
    return capital.compatibilite(me["fusion"], me["prix_median_dernier_mois"], {"stop médian de la liste d'ordres": stop}, risque) if stop else me["capital"]


def classement(v: dict) -> dict:
    """Classe les indices par le score du juge (§3) obtenu par la même variante du banc.

    Règle écrite avant les mesures (docs/DECISIONS.md, D052) : le premier et le challenger sont les deux meilleurs
    scores du protocole long (le plus de journées hors échantillon) ; un indice sans historique long ne passe devant un
    indice que s'il l'a battu sur le protocole court, sur les mêmes journées.
    À score égal : le plus de trades gagnants par jour (§3), puis le coût le plus bas rapporté à l'agitation.
    Un indice sans score, sans aucun trade, ou incompatible avec le capital pour les deux lots minimaux supposés garde son
    rang mais ne peut être ni premier ni challenger. Un indice à qui il manque un de ses protocoles n'est pas rangé ; tant qu'il
    manque un protocole ou les mesures à un seul indice, le classement est incomplet et ne nomme ni premier ni challenger."""
    lignes, juges, manques = [], set(), {}
    for sym in symboles():
        me = _lire(DOSSIER / "mesures" / f"{sym}.json") or {}
        x = {"indice": horaires.nom_fusion(sym), "symbole_source": sym, "source": source(sym),
             "cout_sur_sigma": me.get("cout_sur_sigma_median_recent"), "spread_pb": me.get("spread_pb_median_recent"),
             "minutes_ouvertes_par_jour": me.get("minutes_ouvertes_par_jour"),
             "cout_heure_par_heure": me.get("par_heure"),
             "mouvement_exploitable": {f"{dv['objectif']:g}x{dv['stop']:g}_{dv['duree_s']}s": {"devin_en_spreads": dv["devin_en_spreads"],
                                                                                             "devin_en_unites": dv["devin_en_unites"]}
                                       for dv in me.get("devin", [])},
             "occasions_devin_par_jour": {f"{dv['objectif']:g}x{dv['stop']:g}_{dv['duree_s']}s": dv["occasions_par_jour_sans_chevauchement"]
                                          for dv in me.get("devin", [])},
             "resultats_par_genre": _resultats(sym)}
        stop = None
        for protocole in ("court", "long"):
            sc = (_lire(chemins(v["nom"], sym, protocole)["score"]) or {})
            s = sc.get("score") or {}
            if not sc:
                continue
            if sc.get("sha256_variante") != empreinte_variante(v):
                raise ValueError(f"{sym} {protocole} : score calculé avec une autre version de la variante")
            juges.add(sc.get("empreinte_juges"))
            stop = (sc.get("moteur") or {}).get("stop_median_part_du_prix") or stop
            x.update({f"score_{protocole}": s.get("score"), f"verdict_{protocole}": s.get("verdict"),
                      f"gain_jour_{protocole}_pb": s.get("gain_jour_moyen_pb"), f"trades_par_jour_{protocole}": s.get("trades_par_jour"),
                      f"gagnants_par_jour_{protocole}": s.get("gagnants_par_jour"), f"win_rate_{protocole}": s.get("win_rate"),
                      f"part_journees_gagnantes_{protocole}": s.get("part_journees_gagnantes"), f"n_jours_{protocole}": s.get("n_jours"),
                      f"part_journees_sans_trade_{protocole}": s.get("part_journees_sans_trade"),
                      f"n_trades_{protocole}": s.get("n_trades"), f"table_{protocole}": sc.get("table"),
                      f"sha256_table_{protocole}": sc.get("sha256_table"), f"stabilite_par_annee_{protocole}": sc.get("par_annee"),
                      f"part_mois_positifs_{protocole}": float(np.mean([m["croissance_jour_pb"] > 0 for m in sc["par_mois"]])) if sc.get("par_mois") else None})
        x["capital"] = _capital(me, stop, float(v["risque"]))
        manque = [f"score du protocole {p}" for p in protocoles(sym) if not x.get(f"verdict_{p}")] + ([] if x["capital"] else ["mesures"])
        if manque:
            manques[x["indice"]] = manque
        lignes.append(x)
    if len(juges) > 1:
        raise ValueError("classement : les scores ont été calculés avec des juges différents ; relancer la commande « officiel » sur tous les indices")
    ordre, comparaisons = ranger([x for x in lignes if not any(m.startswith("score") for m in manques.get(x["indice"], []))])
    for i, x in enumerate(ordre):
        x["rang"], x["refus_de_place"] = i + 1, refus_de_place(x)
    places = [x["indice"] for x in ordre if x["refus_de_place"] is None]
    res = {"variante": v["nom"], "sha256_variante": empreinte_variante(v), "periodes": {k: list(p) for k, p in PERIODES.items()},
           "indices_par_protocole": {p: [x["indice"] for x in ordre if x.get(f"verdict_{p}")] for p in ("long", "court")},
           "regle": classement.__doc__.split("\n\n", 1)[1].strip(), "classement": ordre, "comparaisons": comparaisons,
           "indices_sans_donnees": dict(SANS_DONNEES), "indices_pas_encore_mesures": list(manques), "pieces_manquantes": manques, "complet": not manques,
           "premier": places[0] if places and not manques else None, "challenger": places[1] if len(places) > 1 and not manques else None,
           "juges_a_jour": juges <= {empreintes.empreinte_globale()}, "empreinte_juges": empreintes.empreinte_globale()}
    _ecrire(DOSSIER / "bancs" / v["nom"] / "classement.json", res)
    return res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("commande", choices=("mesures", "banc", "officiel", "classement", "duree"))
    p.add_argument("symboles", nargs="*")
    p.add_argument("--variante", default=None)
    p.add_argument("--protocole", default=None, choices=("long", "court", "essai"))
    p.add_argument("--fils", type=int, default=1, help="fils d'exécution de l'apprentissage")
    p.add_argument("--sortie", default=None, help="officiel : refaire la liste à partir de rien dans ce fichier, et rien d'autre (outils/reproduire.py)")
    p.add_argument("--mois", nargs=2, default=(None, None), metavar=("DEBUT", "FIN"), help="mesures : mois lus (AAAA-MM, inclus)")
    a = p.parse_args()
    if a.commande == "classement":
        res = classement(lire_variante(a.variante))
        for x in res["classement"]:
            print(json.dumps({k: x.get(k) for k in ("rang", "indice", "score_long", "score_court", "trades_par_jour_long", "win_rate_long",
                                                    "trades_par_jour_court", "win_rate_court", "cout_sur_sigma", "refus_de_place")}
                             | {"capital": (x.get("capital") or {}).get("verdicts")}, ensure_ascii=False, default=float))
        print(json.dumps({k: res[k] for k in ("premier", "challenger", "complet", "pieces_manquantes")}, ensure_ascii=False))
        return 0
    v = lire_variante(a.variante) if a.commande != "mesures" else None
    if a.sortie:
        if a.commande != "officiel" or len(a.symboles) != 1 or not a.protocole:
            p.error("--sortie : commande « officiel », un seul indice, et --protocole")
        infos = refaire_la_liste(a.symboles[0], a.protocole, v, Path(a.sortie), a.fils)
        print(json.dumps({"commande": "officiel --sortie", "symbole": a.symboles[0], "ordres": infos["ordres"]}, ensure_ascii=False))
        return 0
    for sym in a.symboles:
        t0 = time.time()
        if a.commande == "mesures":
            res = mesures(sym, *a.mois)
            res["empreinte_juges"] = empreintes.empreinte_globale()
            res["temps_calcul_s"] = round(time.time() - t0, 1)
            _ecrire(DOSSIER / "mesures" / f"{sym}.json", res)
            print(json.dumps({"commande": "mesures", "symbole": sym, "cout_sur_sigma": res["cout_sur_sigma_median_recent"],
                              "temps_s": res["temps_calcul_s"]}, ensure_ascii=False, default=float), flush=True)
            continue
        for protocole in ([a.protocole] if a.protocole else protocoles(sym)):
            if a.commande == "duree":
                print(json.dumps(duree(sym, protocole, v, a.fils), ensure_ascii=False, default=float), flush=True)
            elif a.commande == "banc":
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
