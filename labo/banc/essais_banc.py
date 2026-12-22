"""Essais du banc de l'étape 2 : rapides, sans aucune donnée réelle.

    python3 -m labo.banc.essais_banc            (code retour 0 si tout est vert)
    python3 -m labo.banc.essais_banc --seulement coupures tour          (mise au point : ces essais-là seulement)
    python3 -m labo.banc.essais_banc --silence-reel STOXX50 2023-05     (à part : des ordres pris dans un vrai arrêt de la source)
    python3 -m labo.banc.essais_banc --reel     (à part : le protocole « essai » sur le vrai USTEC, derrière le verrou de la machine)

Un marché est FABRIQUÉ (labo.donnees.acces.charger_milieu est remplacé pendant les essais) ; tout le reste est le vrai code :
coûts, horaires, indicateurs, jeu de données, moteur, juge, machine à boucles. Le premier indice revient vers sa moyenne (une
règle simple peut y gagner), le second est une marche au hasard. Tout s'écrit dans un dossier temporaire : ni les vrais
journaux, ni donnees/, ni rapports/ ne sont touchés, et l'essai le vérifie.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import importlib.util
import inspect
import io
import json
import os
import resource
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

import numba  # noqa: E402

numba.config.THREADING_LAYER = "workqueue"      # le juge de causalité se recopie : la couche par défaut ne le supporte pas ici

from labo import horaires, marche, moteur  # noqa: E402
from labo.banc import calculs, etape2, generateur, jeu, modele, pieces, recettes, signaux, tour_etape2, zones  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.mesures import capital  # noqa: E402
from outils import boucle, causalite, essais, interdits, rejouer_ticks, scelle, score, stabilite, stats, temoin  # noqa: E402
from outils.temps import date_iso  # noqa: E402
from outils.tests_pieges import bac_a_sable  # noqa: E402

BON, HASARD, PETIT = "USTEC", "US500", "HK50"            # PETIT : un indice au levier de 10
PAS_S = 10                                       # une cotation toutes les dix secondes : assez pour le moteur, et rapide
SURVEILLES = ("rapports",)                      # le code peut changer pendant les essais, pas les rapports
RATES: list[str] = []


def dire(nom: str, ok: bool, detail: object = "") -> None:
    print(f"  {'vert ' if ok else 'ROUGE'} {nom}" + (f" - {detail}" if detail != "" else ""), flush=True)
    if not ok:
        RATES.append(nom)


def leve(f, *erreurs) -> str | None:
    """Texte de l'erreur attendue, None si l'appel passe."""
    try:
        f()
    except erreurs as e:
        return str(e) or type(e).__name__
    return None


# ------------------------------------------------------------------ marché fabriqué
def _fabriquer(sym: str, graine: int, retour: bool) -> dict:
    sec = np.arange(acces._minuit("2019-06-01"), acces._minuit("2020-07-05"), PAS_S, dtype=np.int64)
    sec = sec[horaires.bornes(sym, sec)[0]]
    rng = np.random.default_rng(graine)
    n = sec.shape[0]
    lent = np.cumsum(rng.normal(0.0, 0.6e-4, n))
    if retour:                                   # écart qui revient vers zéro en quelques minutes
        bruit, x, ecart = rng.normal(0.0, 1.1e-4, n), 0.0, np.empty(n)
        for i in range(n):
            x = 0.97 * x + bruit[i]
            ecart[i] = x
        lent = 0.3 * lent + ecart
    mc = 8000.0 * np.exp(lent)
    mo = np.concatenate([mc[:1], mc[:-1]])
    return {"sec": sec, "mo": mo, "mh": np.maximum(mo, mc), "ml": np.minimum(mo, mc), "mc": mc, "n": np.full(n, 3, np.uint16),
            "spread_source": np.ones(n)}


@contextlib.contextmanager
def monde_fabrique():
    """Bac à sable complet : marché fabriqué, jeu de données, rapports et journaux dans un dossier temporaire."""
    marches = {BON: _fabriquer(BON, 1, True), HASARD: _fabriquer(HASARD, 2, False), PETIT: _fabriquer(PETIT, 3, True)}

    def lire(sym, debut, fin, motif="", regard_controle=None, mois_absents="erreur", elan_jours=0):
        m = marches[sym]
        i, j = np.searchsorted(m["sec"], [acces._s(debut) - elan_jours * 86400, acces._s(fin)])
        return {k: v[i:j].copy() for k, v in m.items()} | {"mois_absents": []}

    sauve = (acces.charger_milieu, jeu.DOSSIER, etape2.RACINE, etape2.DOSSIER)
    with bac_a_sable() as t:
        acces.charger_milieu, jeu.DOSSIER = lire, t / "jeux"
        etape2.RACINE, etape2.DOSSIER = t, t / "rapports" / "etape2"
        try:
            for sym in marches:
                for y, m in jeu.mois_entre("2019-08" if sym != PETIT else "2020-02", "2020-06" if sym != PETIT else "2020-02"):
                    jeu.construire_mois(sym, y, m)
            yield t
        finally:
            acces.charger_milieu, jeu.DOSSIER, etape2.RACINE, etape2.DOSSIER = sauve


def variante(nom: str, **plus) -> dict:
    return copy.deepcopy(etape2.lire_variante(nom)) | plus


# ------------------------------------------------------------------ point 2
def essai_niveau() -> None:
    print("Point 2. Niveau prudent")
    rng = np.random.default_rng(5)
    for n in (120, 499, 500, 900):
        g = rng.normal(2e-4, 3e-3, n)
        r = calculs.resume(g, g)
        voulu = float(np.expm1(stats.borne_basse(np.log1p(g), niveau=0.01 if n < 500 else 0.025))) * 1e4
        dire(f"{n} journées : le niveau du juge", r["niveau_borne"] == stats.niveau_prudent(n) and abs(r["score_pb"] - voulu) < 1e-9, r["niveau_borne"])
    court = rng.normal(2e-4, 3e-3, 99)
    dire("99 journées : aucun score", calculs.resume(court, court)["score_pb"] is None)
    dire("aucun niveau dans les variantes", all("niveau" not in json.loads(f.read_text())["selection"] for f in etape2.VARIANTES.glob("*.json")))
    plafonds = {s: calculs.levier_de(s) for s in ("HK50", "SPN35", "USTEC")}
    dire("plafond des tailles par indice : HK50 et SPN35 à 9,75, NAS100 à 19,5", plafonds == {"HK50": 9.75, "SPN35": 9.75, "USTEC": 19.5}, plafonds)
    dire("la taille demandée s'y arrête", calculs.fraction(np.array([1e4]), np.array([1.0]), 1.0, 0.005, plafonds["HK50"])[0] == 9.75)


# ------------------------------------------------------------------ point 3
def essai_zones() -> None:
    print("Point 3. Zone de recherche seulement")
    with bac_a_sable():
        refus = {"contrôle, un jour": lambda: zones.exiger_recherche("2025-11-01", "2025-12-02"),
                 "scellé": lambda: zones.exiger_recherche("2026-06-01", "2026-06-02"),
                 "marché": lambda: zones.charger_marche(BON, "2025-12-01", "2025-12-03", "essai"),
                 "jeu de données, contrôle": lambda: jeu.charger(BON, "2025-11", "2025-12"),
                 "jeu de données, scellé": lambda: jeu.charger(BON, "2026-06", "2026-06"),
                 "mesures": lambda: etape2.mesures(BON, "2025-10", "2026-01"),
                 "liste officielle": lambda: etape2.simuler_par_mois(BON, {"t_dec": np.zeros(0, np.int64), "fraction": np.zeros(0)}, ("2025-11-01", "2026-01-01"), "essai")}
        for nom, f in refus.items():
            dire(f"{nom} : refusé d'avance", leve(f, zones.HorsZoneDeRecherche) is not None)
        dire("aucune ligne au registre du scellé", not scelle.REGISTRE.exists() or not scelle.lire_registre().get("lectures"))
    dire("fin de recherche exclue acceptée", zones.exiger_recherche("2025-11-01", "2025-12-01") == ("2025-11-01", "2025-12-01"))
    dehors = [s for s in etape2.symboles() for p in etape2.protocoles(s) if etape2.mois_a_lire(s, p)[1] > "2025-11" or etape2.periode_du_juge(s, p)[1] > "2025-12-01"]
    dire("tous les protocoles finissent dans la zone", not dehors, dehors or "")
    courts = {s: len(score.journees(etape2.periode_du_juge(s, "essai"))) for s in etape2.symboles()}
    dire("protocole « essai » : assez de journées pour que les juges notent, sur tous les indices", min(courts.values()) >= score.JOURS_MIN, courts)
    blocs = jeu.blocs_de_mois("2019-08", "2025-11")
    dire("lecture par morceaux de trois mois au plus, sans trou", max(len(jeu.mois_entre(*b)) for b in blocs) == 3
         and [m for b in blocs for m in jeu.mois_entre(*b)] == jeu.mois_entre("2019-08", "2025-11"))


# ------------------------------------------------------------------ point 1
def _decisions(sym: str, d: dict, k: np.ndarray, taille: float) -> dict:
    """Décisions fabriquées à la main sur les lignes k du jeu (achats, objectif et stop de 4 unités, 30 minutes)."""
    u = d["unite"][k]
    c = calculs.issue({**d}, 4.0, 4.0, 1800, +1)
    return {"t_dec": d["t_dec"][k], "sens": np.ones(k.shape[0], np.int8), "tp": 4.0 * u, "sl": 4.0 * u, "duree_max": np.full(k.shape[0], 1800, np.int64),
            "fraction": np.full(k.shape[0], taille), "avantage": np.zeros(k.shape[0]), "pnl_echelle": c[0][k], "duree_echelle": c[2][k]}


def essai_liste_officielle() -> None:
    print("Point 1. Liste d'ordres officielle")
    periode = etape2.periode_du_juge(BON, "essai")
    v = variante("essai_signaux")
    res = etape2.banc(BON, "essai", v)
    h = res["hors_echantillon"]
    dire("banc de signaux : des trades sur l'indice qui a un avantage", h["n_trades"] > 100, f"{h['n_trades']} trades, {h['gain_jour_pb']:.1f} pb/j")
    off = etape2.officiel(BON, "essai", v)
    sc, inf = off["score"], off["moteur"]
    dire("score.calculer dit OK sans aucun refus", sc["verdict"] == "OK" and not sc.get("raisons"), sc.get("raisons") or f"score {sc['score']:.2f} pb/j")
    dire("le tri compte les mêmes journées que le juge", h["n_jours"] == sc["n_jours"] and set(score.journees(periode)) <= set(h["jours"]), h["n_jours"])
    ch = etape2.chemins(v["nom"], BON, "essai")
    table, (z, tailles) = score.lire_table(ch["table"]), rejouer_ticks.lire_decisions(ch["decisions"])
    dire("colonnes exigées présentes", {"frais_frac", "sl_initial", "sl_final", "tp", "motif", "cout_spread_frac", "ouvert_fin", "groupe"} <= set(table.columns))
    dire("fichier des décisions = liste d'ordres, ligne pour ligne", len(table) == z["t_dec"].shape[0] and np.array_equal(table["t_dec"], z["t_dec"])
         and np.array_equal(table["fraction"], tailles) and np.array_equal(table["sens"], z["sens"]), f"{len(table)} ordres")
    dire("les comptes de décisions tombent juste", inf["decisions"] == inf["hors_periode"] + inf["non_admises"] + inf["non_executees"]
         + inf["position_encore_ouverte"] + inf["sans_place"] + inf["ordres"], inf)
    dire("l'échelle du banc et le moteur donnent les mêmes trades", inf["ecarts_avec_l_echelle"] <= 0.01 * inf["ordres"], inf["ecarts_avec_l_echelle"])
    dec = {k: x for k, x in np.load(ch["decisions"]).items()}
    encore, _, _ = etape2.table_officielle(BON, dec, periode, "essai : refaire")
    dire("refaire la liste depuis le fichier des décisions redonne la même", score.empreinte_table(encore) == score.empreinte_table(table))
    dire("stabilité : une ligne par année et par mois", [x["periode"] for x in off["par_annee"]] == ["2020"] and len(off["par_mois"]) >= 6)

    # tailles : douze trades du même jour demandés à vingt-cinq fois le capital, au-dessus de ce que le compte permet
    d = jeu.charger(BON, "2020-02", "2020-02")
    ok = np.where(calculs.eligibles(d, 1800))[0]
    jour = np.unique(d["jour"][ok])[5]
    k = ok[d["jour"][ok] == jour][::60][:12]
    table, gardees, inf = etape2.table_officielle(BON, _decisions(BON, d, k, 25.0), periode, "essai : tailles")
    dire("tailles plafonnées et reportées dans les décisions", len(table) == k.shape[0] == inf["tailles_reduites"] and table["fraction"].max() <= score.LEVIER_DE_TAILLE and np.array_equal(gardees["fraction"], table["fraction"])
         and np.allclose(score.plafonner_tailles(table), table["fraction"], rtol=1e-12), inf)
    dire("le juge accepte la liste plafonnée", score.calculer(table, periode)["verdict"] == "OK")
    vraie, score.plafonner_tailles = score.plafonner_tailles, lambda tr, levier: np.where(np.arange(len(tr)) == 3, 0.0, 1.0)
    try:
        table, gardees, inf = etape2.table_officielle(BON, _decisions(BON, d, k, 1.0), periode, "essai : plus de place")
    finally:
        score.plafonner_tailles = vraie
    dire("ordre de taille nulle retiré de la liste et des décisions", inf["sans_place"] == 1 and len(table) == gardees["t_dec"].shape[0] == k.shape[0] - 1
         and k[3] not in np.searchsorted(d["t_dec"], gardees["t_dec"]))

    # chevauchement, non admise (la durée dépasse la fermeture)
    proche = _decisions(BON, d, k[[0, 0]] + np.array([0, 1]), 0.5)
    tard = ok[d["jour"][ok] == jour][-1]
    table, _, inf = etape2.table_officielle(BON, proche, periode, "essai : chevauchement")
    dire("une seule position à la fois", len(table) == 1 and inf["position_encore_ouverte"] == 1)
    longue = _decisions(BON, d, np.array([tard]), 0.5) | {"duree_max": np.array([80000])}
    dire("décision non admise retirée et comptée", etape2.table_officielle(BON, longue, periode, "essai")[2]["non_admises"] == 1)
    vide, _, inf = etape2.table_officielle(BON, {k: x[:0] for k, x in dec.items()}, periode, "essai : vide")
    dire("aucune décision : liste vide au bon format", len(vide) == 0 and score.calculer(vide, periode)["verdict"] == "OK")

    # fin de mois : la suite double tant qu'un ordre reste ouvert, sans dépasser la période jugée
    lus, vrai, inacheve = [], zones.charger_marche, rejouer_ticks._inacheve
    zones.charger_marche = lambda s, a, b, m: (lus.append((a, b)), vrai(s, a, b, m))[1]
    rejouer_ticks._inacheve = lambda r, fin_s: True
    try:
        etape2.table_officielle(BON, _decisions(BON, d, k[:1], 0.5), ("2020-01-01", "2020-04-01"), "essai : suite")
    finally:
        zones.charger_marche, rejouer_ticks._inacheve = vrai, inacheve
    fins = [b for _, b in lus]
    dire("fin de mois : 4, 8, 16 jours... puis la fin de la période jugée", fins[:3] == ["2020-03-05", "2020-03-09", "2020-03-17"] and fins[-1] == "2020-04-01", fins)
    connu = "sec" in inspect.signature(moteur.vers_table).parameters
    dire("colonne « silence » donnée seulement si le moteur la connaît", ("silence" in score.lire_table(ch["table"]).columns) == connu, "connue" if connu else "pas dans cette base")


def essai_ia() -> None:
    print("Point 1 (suite). Modèle d'IA simple")
    v = variante("essai_ia")
    v["modele"] |= {"tours_max": 30, "arret": 10}
    res = etape2.banc(BON, "essai", v)
    dire("grille complète comptée", res["n_reglages_essayes"] == 24 == etape2.taille_de_grille(v))
    s = res["sharpes_des_reglages"]
    dire("Sharpe de tous les réglages, rangés et sans nom", 0 < len(s) <= 24 and s == sorted(s), len(s))
    off = etape2.officiel(BON, "essai", v)
    dire("score.calculer dit OK", off["score"]["verdict"] == "OK", off["score"].get("raisons") or f"{off['moteur']['ordres']} ordres")
    d, c = etape2.lire_jeu(BON, "2019-08", "2019-12", [(4.0, 4.0, 1800)])
    tout = modele.cibles(jeu.charger(BON, "2019-08", "2019-12"), 4.0, 4.0, 1800)
    dire("lecture par morceaux = lecture d'un bloc", all(np.array_equal(c[(4.0, 4.0, 1800)][k], tout[k], equal_nan=k in ("pa", "pv")) for k in etape2.UTILES)
         and (np.diff(d["t_dec"]) > 0).all())
    ch = jeu.chemin(BON, 2019, 10)
    ch.rename(ch.with_suffix(".cache"))
    dire("mois absent : banc refusé", leve(lambda: etape2.lire_jeu(BON, "2019-08", "2019-12", [(4.0, 4.0, 1800)]), FileNotFoundError) is not None
         and etape2.mois_manquants(BON, "essai") == ["2019-10"])
    ch.with_suffix(".cache").rename(ch)


def _deux_plis(sym: str, protocole: str) -> list[dict]:
    """Comme les vrais protocoles : la validation du deuxième pli est à l'intérieur du test du premier."""
    j = etape2._j
    return [{"nom": "A", "ajust": (j("2019-08-01"), j("2019-11-15")), "valid": (j("2019-11-16"), j("2019-12-31")), "test": (j("2020-01-01"), j("2020-04-01"))},
            {"nom": "B", "ajust": (j("2019-08-01"), j("2020-02-14")), "valid": (j("2020-02-15"), j("2020-03-31")), "test": (j("2020-04-01"), j("2020-07-01"))}]


def essai_journees() -> None:
    print("Journées comptées une seule fois (sélection de l'IA) et comme chez le juge (tri)")
    a, b = np.array([10, 11, 12]), np.array([12, 13])
    dire("journée déjà jouée en test : sa valeur de test, une seule fois", etape2.une_fois_par_jour([a], [np.array([1.0, 2.0, 3.0])], b, np.array([9.0, 4.0])).tolist() == [1, 2, 3, 4]
         and etape2.une_fois_par_jour([], [], b, np.array([9.0, 4.0])).tolist() == [9, 4])
    v = variante("essai_ia") | {"nom": "essai_ia_plis", "trades": [[4.0, 4.0, 1800]], "quantiles": [0.9]}
    v["modele"] |= {"tours_max": 20, "arret": 5}
    longueurs, plis, note = [], etape2.plis, etape2._note
    etape2.plis, etape2._note = _deux_plis, lambda x, sel: (longueurs.append(x.shape[0]), note(x, sel))[1]
    try:
        res = etape2.banc(BON, "essai", v, 1)
    finally:
        etape2.plis, etape2._note = plis, note
    test_a = score.journees(("2020-01-01", "2020-04-01"))
    dire("deuxième pli : la note porte sur les journées du premier test, sans les répéter", longueurs[1] in (test_a.shape[0], test_a.shape[0] + 1)      # + le 1er janvier, coté sur le marché fabriqué
         and res["plis"][1]["jours_validation"] > 20, (longueurs, res["plis"][1]["jours_validation"]))

    # trois semaines sans aucune cotation : le juge compte ces journées, le tri aussi (signaux, IA et pli écarté)
    lire = jeu.charger
    trou = (etape2._j("2020-02-03"), etape2._j("2020-02-22"))

    def troue(*x, **k):
        d = lire(*x, **k)
        garde, n = ~etape2._masque(d["jour"], trou), d["t_dec"].shape[0]
        return {c: (y[..., garde] if y.shape[0] != n else y[garde]) if isinstance(y, np.ndarray) and n in y.shape else y for c, y in d.items()}

    jeu.charger = troue
    try:
        juge = list(score.journees(etape2.periode_du_juge(BON, "essai")))
        for w in (variante("essai_signaux") | {"nom": "essai_trou", "trades": [[8.0, 8.0, 7200]], "filtres": ["toutes_heures"]}, v | {"nom": "essai_ia_trou"}):
            h = etape2.banc(BON, "essai", w, 1)["hors_echantillon"]
            sc = etape2.officiel(BON, "essai", w)["score"]
            dire(f"jours sans décision comptés pour zéro ({w['genre']})", set(juge) <= set(h["jours"]) and h["n_jours"] == sc["n_jours"] and h["n_trades"] > 0
                 and abs(h["gain_jour_pb"] - sc["gain_jour_moyen_pb"]) < 0.05 * abs(sc["gain_jour_moyen_pb"]), (h["n_jours"], h["gain_jour_pb"], sc["gain_jour_moyen_pb"]))
    finally:
        jeu.charger = lire
    hors = {"jours": [], "gains": []}
    etape2._sans_trade(hors, (etape2._j("2020-01-01"), etape2._j("2020-07-01")))
    dire("pli écarté : ses journées comptent pour zéro", hors["jours"] == juge and not any(hors["gains"]))


# ------------------------------------------------------------------ partie B1
def _jour_plein(sym: str, mois: str, rang: int) -> tuple[dict, np.ndarray]:
    """(jeu du mois, lignes admises pour 30 minutes de sa `rang`-ième journée)."""
    d = jeu.charger(sym, mois, mois)
    ok = np.where(calculs.eligibles(d, 1800))[0]
    return d, ok[d["jour"][ok] == np.unique(d["jour"][ok])[rang]]


def essai_petit_levier() -> None:
    print("B1, point 1. Levier par indice")
    periode = etape2.periode_du_juge(BON, "essai")
    d, k = _jour_plein(PETIT, "2020-02", 5)
    table, _, inf = etape2.table_officielle(PETIT, _decisions(PETIT, d, k[::60][:8], 25.0), periode, "essai : petit indice")
    dire("liste d'un petit indice plafonnée à 9,75", len(table) > 3 and table["fraction"].max() == 9.75 and inf["tailles_reduites"] == len(table), inf["ordres"])
    dire("elle passe le juge avec un levier de 10", score.calculer(table, periode, levier_max=10)["verdict"] == "OK")
    dire("la même à 19,5 serait refusée", score.calculer(table.assign(fraction=19.5), periode, levier_max=10)["verdict"] != "OK")


def essai_spread() -> None:
    print("B1, point 2. Spread trop large")
    dire("le plafond est la constante du juge", bool(calculs.spread_permis(np.array([1.0]), np.array([interdits.SPREAD_MAX / 2]))[0])
         and not calculs.spread_permis(np.array([1.0]), np.array([interdits.SPREAD_MAX / 2 * 1.0001]))[0])
    lire = jeu.charger

    def heure_chere(t: np.ndarray) -> np.ndarray:
        return (t // 3600) % 24 == 15

    def jeu_cher(*a, **k):
        d = lire(*a, **k)
        d["demi"] = np.where(heure_chere(d["t_dec"]), 0.0012 * d["prix"], d["demi"])
        return d

    v = variante("essai_signaux") | {"nom": "essai_spread", "trades": [[4.0, 4.0, 1800]], "filtres": ["toutes_heures"]}
    jeu.charger = jeu_cher
    try:
        res = etape2.banc(BON, "essai", v)
    finally:
        jeu.charger = lire
    dec = np.load(etape2.chemins(v["nom"], BON, "essai")["proposees"])
    x = res["spread_trop_large"]["journees_de_test"]
    dire("aucune décision proposée quand le spread dépasse le plafond", dec["t_dec"].shape[0] > 100 and not heure_chere(dec["t_dec"]).any(), dec["t_dec"].shape[0])
    dire("décisions écartées comptées dans le rapport", 0 < x["ecartees"] < x["decisions_lues"] and abs(x["part"] - x["ecartees"] / x["decisions_lues"]) < 1e-12, x)

    m = marche.charger(BON, "2020-01-25", "2020-03-10", motif="essai")
    m["demi"] = np.where(heure_chere(m["sec"]), 0.0012 * m["mo"], m["demi"])
    o = generateur.pour(etape2.chemins(v["nom"], BON, "essai")["recette"])(m)
    dire("le générateur suit la même règle", o["t_dec"].shape[0] > 50 and not heure_chere(o["t_dec"]).any(), o["t_dec"].shape[0])


def essai_fin_de_source(t: Path) -> None:
    print("Relecture B1, D1. La source s'arrête avant la fin de la période (JP225, 28 novembre 2025)")
    periode, vrai = etape2.periode_du_juge(BON, "essai"), acces.charger_milieu
    _, fin_f = horaires.bornes(BON, np.array([acces._s("2020-06-30") + 14 * 3600]))[1:]
    arret = int(fin_f[0]) - 2 * 3600                                      # plus une cotation après, jusqu'au bout des données

    def coupe(*a, **o):
        m = vrai(*a, **o)
        g = m["sec"] < arret
        return {c: x[g] if isinstance(x, np.ndarray) else x for c, x in m.items()}

    trade = (8.0, 8.0, 3600)
    v = {"symbole": BON, "protocole": "essai", "variante": "fin de source", "genre": "signaux", "risque": 0.005, "periode": list(periode)}
    jeu_du_pli = {"genre": "signaux", "regle": "toujours_acheter", "filtre": "toutes_heures", "trades": [list(trade)], "seuil": 1.0}
    j = etape2._j
    pli = {"nom": "juin", "ajust": (j("2020-01-01"), j("2020-03-01")), "valid": (j("2020-03-02"), j("2020-05-31")), "test": (j("2020-06-01"), j("2020-07-01")), "jeu": jeu_du_pli}
    ch = recettes.ecrire(t / "fin_de_source", v, [pli])
    acces.charger_milieu = coupe
    try:
        jeu.construire_mois(BON, 2020, 6, ecraser=True)
        d, cib = etape2.lire_jeu(BON, "2020-05", "2020-06", [trade])      # le 1er juin commence le 31 mai au soir
        dec = etape2._concat([etape2._decisions(d, y, 0.005, calculs.levier_de(BON)) for y in recettes.refaire(ch, d, cib)])
        table, gardees, inf = etape2.table_officielle(BON, dec, periode, "essai : fin de source")
        m = zones.charger_marche(BON, "2020-04-20", periode[1], "essai : fin de source")
        o, liste = pieces.listes_du_generateur(BON, periode, ch, {"champion": {}}, "essai : fin de source", table)["champion"]
        seul = generateur.pour(ch)(m)
        limite = int(seul["t_dec"][-2]) + 60                               # le marché tel que le bot le voit, son avant-dernier ordre ouvert
        court = generateur.pour(ch)({c: x[m["sec"] < limite] if isinstance(x, np.ndarray) and x.shape == m["sec"].shape else x for c, x in m.items()})
    finally:
        acces.charger_milieu = vrai
        jeu.construire_mois(BON, 2020, 6, ecraser=True)
    dire("des décisions sans échéance observée sont gardées par le banc", int(gardees["t_dec"][-1]) + trade[2] > arret and inf["encore_ouverts_a_la_fin"] == 1, inf)
    dire("le générateur prend exactement les mêmes, et la même liste", not (e := generateur.ecarts(o, gardees) + generateur.ecarts(seul, gardees))
         and score.empreinte_table(liste) == score.empreinte_table(table), e)
    dire("le moteur et l'échelle valorisent pareil l'ordre resté ouvert", inf["ecarts_avec_l_echelle"] == 0, inf["ecart_max_avec_l_echelle_points"])
    dire("le juge accepte la liste", score.calculer(table, periode)["verdict"] == "OK")
    dire("couper le marché plus tôt ne change aucune décision déjà prise", not (e := generateur.ecarts(court, {c: x[:-1] for c, x in seul.items()})), e or court["t_dec"].shape[0])


def essai_silence() -> None:
    print("B1, point 3. Ordre piégé par un arrêt imprévu de la source")
    periode = etape2.periode_du_juge(BON, "essai")
    d, k = _jour_plein(BON, "2020-02", 7)
    k = k[[k.shape[0] // 3]]
    t = int(d["t_dec"][k[0]])
    vrai = acces.charger_milieu

    def coupe(fin: int):
        def lire(*a, **o):
            m = vrai(*a, **o)
            g = (m["sec"] < t + 300) | (m["sec"] >= fin)
            return {c: x[g] if isinstance(x, np.ndarray) else x for c, x in m.items()}
        return lire

    try:
        acces.charger_milieu = coupe(t + 300 + 3 * 3600)
        loin = _decisions(BON, d, k, 0.5)
        loin |= {"tp": 200.0 * d["unite"][k], "sl": 200.0 * d["unite"][k]}
        dans_la_seance = etape2.table_officielle(BON, loin, periode, "essai : silence")[0]
        acces.charger_milieu = coupe(t + 300 + 26 * 3600)
        lendemain = etape2.table_officielle(BON, loin, periode, "essai : silence")[0]
    finally:
        acces.charger_milieu = vrai
    dire("arrêt de trois heures au milieu d'un ordre : l'ordre est marqué", dans_la_seance["silence"].tolist() == [1] and dans_la_seance["t_sortie"][0] >= t + 3 * 3600)
    dire("arrêt jusqu'au lendemain : marqué, et le juge des interdits le tolère", lendemain["silence"].tolist() == [1] and not interdits.controler(lendemain), interdits.controler(lendemain))
    dire("sans la marque, le juge le refuse", bool(interdits.controler(lendemain.assign(silence=0))), (interdits.controler(lendemain.assign(silence=0)) or [""])[0][:90])


def _petite_ia(nom: str, **plus) -> dict:
    v = variante("essai_ia") | {"nom": nom, "trades": [[4.0, 4.0, 1800]], "quantiles": [0.9]} | plus
    v["modele"] |= {"tours_max": 25, "arret": 8}
    return v


def _exact(v: dict, sym: str = BON) -> list[str]:
    """Écarts entre le générateur (recette relue, marché seul) et la liste officielle, sur deux mois du protocole « essai »."""
    ch = etape2.chemins(v["nom"], sym, "essai")
    o = generateur.pour(ch["recette"])(marche.charger(sym, "2020-01-25", "2020-05-06", motif="essai"))
    a, b = etape2._j("2020-03-02"), etape2._j("2020-04-30")
    dec = generateur.dans_les_journees(dict(np.load(ch["decisions"])), a, b)
    return generateur.ecarts(generateur.dans_les_journees(o, a, b), dec) if dec["t_dec"].shape[0] > 50 else ["trop peu de décisions pour conclure"]


def essai_recette(t: Path) -> None:
    print("B1, points 4 et 5. Recette du champion et générateur")
    v = _petite_ia("essai_recette")
    etape2.banc(BON, "essai", v, 1)
    etape2.officiel(BON, "essai", v)
    ch = etape2.chemins(v["nom"], BON, "essai")
    rec = recettes.lire(ch["recette"])
    modeles = sorted(ch["recette"].parent.glob("*.txt"))
    dire("recette complète : dates, réglage, modèle et empreintes", [[p[c] for c in recettes.DATES] for p in rec["plis"]] == [[["2019-08-01", "2019-11-15"], ["2019-11-16", "2019-12-31"], ["2020-01-01", "2020-07-01"]]] and rec["plis"][0]["jeu"]["seuil"] is not None
         and {f.name: etape2._sha256(f) for f in modeles} == rec["fichiers"] and len(modeles) == 1, rec["fichiers"])
    textes = {}
    for fils in (1, 2):
        etape2.calculer(BON, "essai", v, fils, t / f"recette_{fils}")
        textes[fils] = (t / f"recette_{fils}" / modeles[0].name).read_bytes()
    dire("réapprendre avec le même nombre de fils redonne le même modèle, octet pour octet", textes[1] == modeles[0].read_bytes())
    print(f"  (deux fils au lieu d'un : modèle {'identique' if textes[2] == textes[1] else 'DIFFÉRENT'})")
    dire("la commande --sortie refait la même liste à partir de rien", (etape2.refaire_la_liste(BON, "essai", v, t / "refaite.parquet", 1)["ordres"] > 0)
         and score.empreinte_table(score.lire_table(t / "refaite.parquet")) == score.empreinte_table(score.lire_table(ch["table"])))
    dire("générateur : les décisions de la liste officielle, au bit près", not (e := _exact(v)), e)
    dire("mêmes règles que le jeu de données (400 bougies, 35 jours d'élan)", generateur.MIN_BOUGIES_AVANT == jeu.MIN_BOUGIES_AVANT and generateur.ELAN_JOURS * 7 / 5 >= jeu.ELAN_JOURS)
    # le contrat du juge de causalité : module « nom:fonction », fichiers déclarés, marché donné seulement, rien du futur
    sys.path.insert(0, str(t / "champions"))
    generateur.ecrire_module(ch["recette"], t / "champions", "etape2_essai_causal")
    m = {c: x for c, x in marche.charger(BON, "2020-02-10", "2020-03-20", motif="essai").items() if c not in ("hab_jour", "hab_fin")}
    r = causalite.verifier("etape2_essai_causal:decisions", m, n_coupes=12)
    dire("le juge de causalité relance le générateur : il ne lit pas le futur", r["causal"], {c: r.get(c) for c in ("n_coupes", "essais", "n_ecarts", "raison")})
    texte = modeles[0].read_text()
    modeles[0].write_text(texte + "\n")
    dire("modèle retouché : refusé", leve(lambda: _exact(v), ValueError) is not None)
    modeles[0].write_text(texte)
    _recette_retouchee(t, v, ch)


def _recette_retouchee(t: Path, v: dict, ch: dict) -> None:
    """Relecture B1, D2 et D3 : l'isolement se vérifie sur la recette seule, et une recette changée n'est jamais jouée."""
    texte = ch["recette"].read_text(encoding="utf-8")
    faux = json.loads(texte)
    faux["plis"][0]["jeu"]["seuil"] /= 2
    try:
        etape2._ecrire(ch["recette"], faux)
        c = pieces.Champion(BON, "essai", v)
        spec = importlib.util.spec_from_file_location("etape2_retouche", t / "champions" / "etape2_essai_causal.py")
        for nom, f in {"commande « officiel »": lambda: etape2.officiel(BON, "essai", v), "trousse des pièces": lambda: pieces.faire(c, "generateur"),
                       "module du champion": lambda: spec.loader.exec_module(importlib.util.module_from_spec(spec))}.items():
            dit = leve(f, ValueError)
            dire(f"seuil changé dans la recette, {nom} : refusé", dit is not None and "recette changée" in dit, dit)
        dire("la trousse garde la trace de l'étape manquée", "jamais finie" in json.loads((c.dossier / "pieces.json").read_text())["etapes"]["generateur"]["panne"])
    finally:
        ch["recette"].write_text(texte, encoding="utf-8")
    dire("recette remise : acceptée", leve(lambda: etape2.rapport_a_jour(BON, "essai", v), ValueError) is None)
    plis = json.loads(texte)["plis"]
    mauvais = {"validation collée au test": {"valid": ["2019-11-16", "2020-01-01"]}, "apprentissage collé à la validation": {"ajust": ["2019-08-01", "2019-11-16"]},
               "journées jouées hors du test écrit": {"jours": [0, 1]}}
    dire("isolement d'un jour vérifié à la lecture de la recette", leve(lambda: recettes.exiger_isolement(plis), ValueError) is None
         and all(leve(lambda x=x: recettes.exiger_isolement([plis[0] | x]), ValueError) for x in mauvais.values())
         and leve(lambda: recettes.exiger_isolement(plis * 2), ValueError) is not None, list(mauvais))
    tous = [[{"nom": p["nom"], "jours": list(p["test"]), **{c: [recettes._iso(x) for x in p[c]] for c in recettes.DATES}} for p in etape2.plis(s, q)]
            for s in etape2.symboles() for q in (*etape2.protocoles(s), "essai")]
    dire("les plis de tous les indices et protocoles sont isolés", not [x for x in tous if leve(lambda x=x: recettes.exiger_isolement(x), ValueError)], f"{len(tous)} bancs")


def essai_pieces() -> None:
    print("B1, point 6. Trousse des pièces")
    v = _petite_ia("essai_pieces")
    c = pieces.Champion(BON, "essai", v)
    pieces.faire(c, "banc")
    g = pieces.faire(c, "generateur")
    dire("générateur : mêmes décisions et même liste d'ordres sur toute la période", g["memes_decisions_au_bit_pres"] and g["meme_liste_d_ordres"], g["decisions"])
    x = pieces.faire(c, "voisins")
    entree = json.loads((c.dossier / "stabilite_entree.json").read_text())
    dire("deux voisins par réglage du jeu, chacun avec sa liste", x["voisins"] == 10 and not x["reglages_sans_effet"] and all((etape2.RACINE / y["table"]).is_file() for y in entree["voisins"]), x["voisins"])
    dire("aucune liste de contrôle préparée", "controle" not in entree and "decisions_controle" not in entree)
    s = pieces.faire(c, "stabilite")
    dire("le juge de stabilité lit les voisins sans en refuser un seul", s["voisins"]["n_voisins"] == 10 and not s["voisins"]["voisins_invalides"] and not s["voisins"]["reglages_sans_les_deux_cotes"], s)
    dire("il s'arrête avant la zone de contrôle", not s["stable"] and s["controle"] is not None and not (scelle.lire_registre().get("regards_controle") if scelle.REGISTRE.exists() else None), s["controle"])
    f = pieces.faire(c, "relances")["relances"][0]
    dire("relance au format de outils/reproduire.py", "--sortie {sortie}" in f["commande"] and (etape2.RACINE / f["enregistre"]).is_file(), f["commande"])
    v0 = variante("essai_signaux") | {"nom": "essai_sans_trade", "selection": {"critere": "moyenne", "min_trades": 10 ** 6}}
    c0 = pieces.Champion(HASARD, "essai", v0)
    pieces.faire(c0, "banc")
    g = pieces.faire(c0, "generateur")
    dire("aucun réglage retenu : liste vide, générateur vide, pas de panne", g["decisions"] == 0 and g["memes_decisions_au_bit_pres"] and g["meme_liste_d_ordres"])
    x = pieces.faire(c0, "voisins")
    dire("ses réglages n'ont aucun effet : ils sont tous nommés, la pièce est faite", x["voisins"] == 0 and len(x["reglages_sans_effet"]) == 4 and "risque" in x["reglages_sans_effet"], x)
    pieces.faire(c0, "stabilite")
    tout = pieces.config_du_champion(c, True)
    dire("configuration sans aucun chiffre caché", not [k for k, y in stabilite.reglages_chiffres(tout, etape2.RACINE)[0].items() if y != y], len(tout["modele"]))


def essai_pannes() -> None:
    print("Relecture B1, D4 et D7. Une panne ne compte jamais comme une réussite ; les voisins ont les fils du banc jugé")
    v = _petite_ia("essai_pieces")                                         # son banc et ses voisins sont faits par l'essai précédent
    c = pieces.Champion(BON, "essai", v)
    oui = {"memes_ordres_que_le_champion": True, "memes_decisions_que_le_champion": True, "raison": None, "raisons": []}
    voisins = {"ok": False, "raison": None, "voisins_invalides": []}
    refus = "entrée refusée : KeyError : 'iso_b'"
    cas = [("temoin", oui | {"bat_le_hasard": False}, False), ("temoin", oui | {"raison": refus}, True), ("temoin", oui | {"memes_ordres_que_le_champion": False}, True),
           ("causalite", oui | {"causal": False, "raison": "la sortie ne change pas"}, False), ("causalite", oui | {"memes_decisions_que_le_champion": False, "raison": "du 1 au 2 : 3 décisions"}, True),
           ("causalite", oui | {"raison": refus}, True),
           # relecture B2a, D2 : un juge qui n'a pas pu noter n'a pas répondu non
           ("banc", {"verdict": "OK"}, False), ("banc", {"verdict": "REJET", "raisons": ["ordres répétés"]}, True), ("banc", {"verdict": "TROP_COURT"}, True),
           ("causalite", oui | {"causal": False, "raison": "12 coupes seulement (minimum 50)"}, True),
           ("rejeu", oui | {"raisons": ["score au tick : REJET ['ordres répétés']"], "score_rapide": 1.0}, True), ("rejeu", oui | {"raisons": ["score au tick : TROP_COURT"], "score_rapide": None}, True),
           ("rejeu", oui | {"raisons": ["le score au tick (0.100 pb/j) garde moins de 50% du score rapide (2.0 pb/j)"], "score_rapide": 2.0}, False),
           ("rejeu", oui | {"raisons": ["le score au tick (0.100 pb/j) garde moins de 50% du score rapide (None pb/j)"], "score_rapide": None}, True),
           ("stabilite", oui | {"stable": False, "raison_des_periodes": "trop peu de journées (9) pour 6 périodes", "voisins": voisins}, True), ("rejeu", oui | {"raisons": ["score au tick négatif ou nul : -57.600 pb/j"]}, False), ("rejeu", oui | {"raisons": ["mois sans ticks : ['2020-03']"]}, True),
           ("rejeu", oui | {"memes_ordres_que_le_champion": None}, True), ("stabilite", oui | {"stable": False, "voisins": voisins}, False), ("stabilite", oui | {"raison": refus, "voisins": voisins}, True),
           ("stabilite", oui | {"voisins": voisins | {"voisins_invalides": ["x"]}}, True),
           ("stabilite", oui | {"voisins_sans_ordre": ["a=1", "b=2"], "voisins": voisins | {"voisins_invalides": ["b=2 : exactement les gains de « a=1 » (liste recopiée)"]}}, False),
           ("stabilite", oui | {"voisins_sans_ordre": ["b=2"], "voisins": voisins | {"voisins_invalides": ["b=2 : exactement les gains de « champion » (liste recopiée)"]}}, True), ("reproduction", {"identique": True}, False), ("reproduction", {"identique": False, "raison": None, "n_ecarts": 3}, True),
           ("generateur", {"memes_decisions_au_bit_pres": False, "meme_liste_d_ordres": True, "ecarts": ["2 contre 1"]}, True), ("generateur", {"memes_decisions_au_bit_pres": True, "meme_liste_d_ordres": False, "ecarts": []}, True)]
    faux = [(e, r) for e, r, attendu in cas if bool(pieces.panne(e, r)) != attendu]
    dire("un juge qui répond non n'est pas en panne ; un juge qui refuse l'entrée l'est", not faux, faux or f"{len(cas)} cas")

    def lancer(etape: str, fils: str = "1") -> int:
        argv, lire = sys.argv, etape2.lire_variante
        sys.argv = ["pieces", BON, "--variante", v["nom"], "--protocole", "essai", "--bac-a-sable", str(etape2.RACINE), "--seulement", etape, "--fils", fils]
        etape2.lire_variante = lambda nom: v
        try:
            return pieces.main()
        finally:
            sys.argv, etape2.lire_variante = argv, lire

    vrai = temoin._juger_fichiers
    temoin._juger_fichiers = lambda *a: {}["iso_b"]
    try:
        code = lancer("temoin")
    finally:
        temoin._juger_fichiers = vrai
    lu = json.loads((c.dossier / "pieces.json").read_text())["etapes"]
    dire("juge en panne (KeyError) : code 1 et raison écrite", code == 1 and "KeyError" in lu["temoin"]["panne"], lu["temoin"]["panne"])
    dire("vraie réponse négative (pas stable) : code 0", lancer("stabilite") == 0 and lu["stabilite"]["panne"] is None and not lu["stabilite"]["stable"])
    dec = dict(np.load(c.ch["decisions"]))
    octets = c.ch["decisions"].read_bytes()
    np.savez_compressed(c.ch["decisions"], **{k: x[:-1] for k, x in dec.items()})
    try:
        code = lancer("generateur")
    finally:
        c.ch["decisions"].write_bytes(octets)
    lu = json.loads((c.dossier / "pieces.json").read_text())["etapes"]
    dire("générateur avec une seule décision de trop : code 1", code == 1 and "décisions contre" in lu["generateur"]["panne"], lu["generateur"]["panne"])
    code, dit = pieces.bilan({"generateur": 1, "temoin": 0, "relances": -9}, {"generateur": lu["generateur"], "temoin": {"bat_le_hasard": False, "panne": None}, "relances": {}})
    dire("la dernière phrase nomme les pannes et les réponses négatives", code == 1 and dit.startswith("EN PANNE : generateur (") and "relances (code -9)" in dit and dit.endswith("non : temoin"), dit)
    vrai = score.calculer
    score.calculer = lambda *a, **k: vrai(*a, **k) | {"verdict": "TROP_COURT", "score": None}
    try:
        code = lancer("banc")
    finally:
        score.calculer = vrai
    lu = json.loads((c.dossier / "pieces.json").read_text())["etapes"]
    dire("liste du banc trop courte pour être notée : code 1", code == 1 and "TROP_COURT" in lu["banc"]["panne"], lu["banc"]["panne"])
    pieces.faire(c, "banc")
    dire("sans panne : PIÈCES FAITES, code 0, et le non est dit", pieces.bilan({"temoin": 0}, {"temoin": {"bat_le_hasard": False}}) == (0, "PIÈCES FAITES. Le juge a répondu non : temoin"))

    vus, calculer = [], etape2.calculer
    etape2.calculer = lambda s, p, w, fils, dossier: (vus.append(fils), calculer(s, p, w, fils, dossier))[1]
    try:
        lignes = pieces._voisins_de_l_apprentissage(pieces.Champion(BON, "essai", v, fils=2), pieces._a_essayer({"modele": {"learning_rate": 0.05}}, ("modele",)))
    finally:
        etape2.calculer = calculer
    dire("voisins de l'apprentissage : les fils du banc jugé (1), pas ceux de la commande (2)", vus == [1, 1] and len(lignes) == 2 and all(len(x["liste"]) for x in lignes), vus)
    # B2a : une série de voisins coupée se reprend sans refaire ce qui est fait
    config, neufs = pieces._a_essayer({"modele": {"learning_rate": 0.05, "feature_fraction": 0.6}}, ("modele",)), []
    c1 = pieces.Champion(BON, "essai", v)
    etape2.calculer = lambda s, p, w, fils, dossier: (neufs.append((w["modele"]["learning_rate"], w["modele"]["feature_fraction"])), calculer(s, p, w, fils, dossier))[1]
    try:
        dit = leve(lambda: pieces._voisins_de_l_apprentissage(c1, config, pause_apres=0), pieces.EnPause)
        dire("pause : les deux voisins déjà gardés sont relus, un seul est appris", dit is not None and dit.startswith("3 voisins") and "sur 4" in dit and len(neufs) == 1, (dit, neufs))
        abime = c1.dossier / "voisins_appris" / "learning_rate_haut.parquet"
        abime.write_bytes(abime.read_bytes()[:-1])
        neufs.clear()
        encore = pieces._voisins_de_l_apprentissage(c1, config)
        dire("reprise : le voisin qui manque et celui dont le fichier a changé sont appris, les autres relus", len(encore) == 4 and len(neufs) == 2, neufs)
        dire("les listes relues sont celles qui avaient été apprises", [score.empreinte_table(x["liste"]) for x in encore[:2]] == [score.empreinte_table(x["liste"]) for x in lignes])
    finally:
        etape2.calculer = calculer
    # un seul côté sans effet : le juge refuse une copie du champion, une valeur plus éloignée est donc essayée de ce côté
    dire("valeurs plus loin : 25 % au plus, entières pour un entier, du même côté", pieces.valeurs_plus_loin(31, 34) == [35, 37, 38] and pieces.valeurs_plus_loin(31, 28) == [27, 25, 24]
         and pieces.valeurs_plus_loin(0.6, 0.66) == [0.69, 0.72, 0.75] and pieces.valeurs_plus_loin(3, 4) == [], pieces.valeurs_plus_loin(31, 34))
    apprendre, du_jeu, config_du_champion = pieces._voisin_appris, pieces._voisins_du_jeu, pieces.config_du_champion
    champion = score.lire_table(c1.ch["table"])
    sans = lambda n: champion.iloc[np.r_[:200, 200 + n:len(champion)]]      # retire n ordres au milieu : mêmes journées, autres gains  # noqa: E731
    try:
        pieces.config_du_champion = lambda c, a: {"facteurs": {}, "risque": 0.005, "modele": {"num_leaves": 31, "max_bin": 63}}
        pieces._voisins_du_jeu = lambda c, valeurs: [{"parametre": n, "valeur": y, "etiquette": e, "liste": sans(5 if y > x else 6)} for n, x, y, e in valeurs]
        for nom, seuil, attendu in (("effet trouvé plus loin", 37, {"modele.num_leaves": 37}), ("aucun effet jusqu'à 25 %", 99, {})):
            essayes = []

            def faux_voisin(c, etiquette, w, fils):
                if etiquette.startswith("max_bin"):
                    return sans(w["modele"]["max_bin"]), True
                essayes.append(w["modele"]["num_leaves"])
                return sans(0 if 31 < essayes[-1] < seuil else essayes[-1]), True

            pieces._voisin_appris = faux_voisin
            r = pieces.faire(c1, "voisins", True)
            s = pieces.faire(c1, "stabilite")
            refuses = [x for x in s["voisins"]["voisins_invalides"]]
            dire(f"un côté sans effet, {nom}", r["valeurs_eloignees"] == attendu and max(essayes) == (37 if attendu else 38) and bool(refuses) is bool(not attendu) and bool(s["panne"]) is bool(not attendu)
                 and not r["reglages_sans_effet"], (r["valeurs_eloignees"], sorted(set(essayes)), refuses))
    finally:
        pieces._voisin_appris, pieces._voisins_du_jeu, pieces.config_du_champion = apprendre, du_jeu, config_du_champion


def essai_familles() -> None:
    print("B1, point 7. Deux autres familles")
    familles = {json.loads(f.read_text())["famille"] for f in etape2.VARIANTES.glob("*.json") if not f.stem.startswith("essai")}
    dire("quatre familles d'idées dans les variantes", len(familles) == 4, sorted(familles))
    entiere, noms = variante("ia_filtre_regles"), list(jeu.indicateurs.NOMS)
    regles, toutes = set(entiere["regles"]), signaux.regles(np.zeros((1, len(noms)), np.float32), noms)
    par_famille = {}                                                       # D085 : un représentant par famille, aucun choix à soupçonner
    for r in regles:
        par_famille.setdefault(toutes[r][0], set()).add(r.rpartition("_")[0])
    dire("règles filtrées : un représentant de chacune des neuf familles du banc de signaux", set(par_famille) == {f for f, _ in toutes.values()} - {"temoin"}
         and len(par_famille) == 9 and all(len(x) == 1 for x in par_famille.values()), {f: min(x) for f, x in par_famille.items()})
    dire("180 réglages comptés", etape2.taille_de_grille(entiere) == 180)
    dire("règles filtrées : chacune dans ses deux sens", len(regles) == 18 and {r.replace("_suivre", "_contre") if "suivre" in r else r.replace("_contre", "_suivre") for r in regles} == regles)
    for nom, plus in (("ia_filtre_regles", {"regles": ["elan15_1_contre", "cassure60_contre"], "trades": [[4.0, 4.0, 1800]], "quantiles": [0.5, 0.8]}),
                      ("ia_choix_du_trade", {"trades": [[2.0, 2.0, 600], [4.0, 2.0, 1800], [8.0, 4.0, 3600]], "quantiles": [0.8, 0.95]})):
        entiere = variante(nom)
        dire(f"{nom} : grille comptée", etape2.taille_de_grille(entiere) == len(etape2.cles_ia(entiere)) * len(entiere["quantiles"]) > 0, etape2.taille_de_grille(entiere))
        v = entiere | plus | {"nom": f"{nom}_essai", "selection": {"critere": "moyenne", "min_trades": 5}}
        v["modele"] |= {"tours_max": 25, "arret": 8}
        res = etape2.banc(BON, "essai", v, 1)
        off = etape2.officiel(BON, "essai", v)
        dire(f"{nom} : des trades sur l'indice qui a un avantage, liste acceptée", off["score"]["verdict"] == "OK" and off["moteur"]["ordres"] > 100 and off["moteur"]["ecarts_avec_l_echelle"] == 0,
             (off["moteur"]["ordres"], res["plis"][0]["choix"]))
        dire(f"{nom} : le générateur redonne ses décisions", not (e := _exact(v)), e)


def essai_duree() -> None:
    print("B1, point 8. Durée sans rien calculer sur le test")
    pli, vus, lus = etape2.plis(BON, "essai")[0], [], []
    noter, jouer, lire = recettes.noter, recettes.jouer, jeu.charger
    recettes.jouer = lambda d, cib, tr, idx, *a: (vus.append(int(d["jour"][idx].max())), jouer(d, cib, tr, idx, *a))[1]
    recettes.noter = lambda *a: (vus.append(0), noter(*a))[1]
    jeu.charger = lambda s, a, b, **k: (lus.append(b), lire(s, a, b, **k))[1]
    avant = essais.compte(2)["n_variantes"]
    try:
        r = etape2.duree(BON, "essai", _petite_ia("essai_duree"), 1)
    finally:
        recettes.noter, recettes.jouer, jeu.charger = noter, jouer, lire
    dire("aucune ligne des journées de test n'est jouée, ni même lue", 0 < max(vus) < pli["valid"][1] and max(lus) == "2019-12", (date_iso(max(vus)), max(lus)))
    dire("durées et mémoire seulement : aucun gain montré, rien au compteur", not any(x in json.dumps(r) for x in ("gain", "score", "sharpe", "choix", "win_rate"))
         and r["memoire_au_plus_haut_go"] > 0 and essais.compte(2)["n_variantes"] == avant, r["plis"])
    # relecture B1, D6 : ce que la notice promet, pli par pli (la validation du second pli est dans le test du premier)
    joues, plis = [], etape2.plis
    recettes.jouer = lambda d, cib, tr, idx, *a: (joues.append((int(d["jour"][idx].min()), int(d["jour"][idx].max()))), jouer(d, cib, tr, idx, *a))[1]
    etape2.plis = _deux_plis
    try:
        etape2.duree(BON, "essai", _petite_ia("essai_duree_plis"), 1)
    finally:
        recettes.jouer, etape2.plis = jouer, plis
    a, b = _deux_plis(BON, "essai")
    dire("deux plis : chacun ne joue que sa validation, jamais son propre test", len(joues) == 2 and all(p["valid"][0] <= x[0] <= x[1] < p["valid"][1] < p["test"][0] for x, p in zip(joues, (a, b)))
         and a["test"][0] < joues[1][0] < a["test"][1], [(date_iso(x), date_iso(y)) for x, y in joues])


# ------------------------------------------------------------------ point 5
def essai_capital() -> None:
    print("Point 5. Compatibilité avec 2 000 USD")
    x = capital.compatibilite("NAS100", 20000.0, {"a": 0.001}, 0.005)
    petit, gros = x["hypotheses"]["0.01"], x["hypotheses"]["0.1"]
    dire("0,01 lot de NAS100 à 20 000 : 200 USD, levier 0,1", abs(petit["plus_petit_ordre_usd"] - 200) < 1e-9 and abs(petit["levier_du_plus_petit_ordre"] - 0.1) < 1e-12)
    dire("perte au stop de 0,1 %", abs(petit["perte_au_stop_pct"] - 0.01) < 1e-12 and abs(gros["perte_au_stop_pct"] - 0.1) < 1e-12)
    dire("finesse 2 % puis 20 %", abs(petit["finesse"] - 0.02) < 1e-12 and abs(gros["finesse"] - 0.2) < 1e-12)
    dire("verdicts", (petit["verdict"], gros["verdict"]) == (capital.OK, capital.RESERVE) and not x["exclu"])
    y = capital.compatibilite("JP225", 50000.0, {"a": 0.001}, 0.005)
    dire("JP225 : contrat de 10, yens convertis", abs(y["valeur_du_lot_usd"] - 50000 * 10 * capital._changes()["JPY"]) < 1e-9)
    z = capital.compatibilite("NAS100", 20000.0, {"a": 0.001, "b": 0.02}, 0.005, capital=100.0)
    dire("compte trop petit : incompatible dans les deux hypothèses", z["exclu"], z["hypotheses"]["0.01"]["raison"])
    lev = capital.juger("NAS100", 20000.0, {"a": 0.0001}, 0.005, 0.1, capital=90.0)
    dire("levier au-dessus de 20 : incompatible, avec le chiffre", lev["verdict"] == capital.NON and "levier" in lev["raison"], lev["raison"])
    lev = capital.juger("HK50", 25000.0, {"a": 0.0001}, 0.005, 0.1, capital=25.0)
    dire("petit indice : jugé avec son levier de 10", lev["verdict"] == capital.NON and "au-dessus de 10" in lev["raison"] and lev["levier_du_compte"] == 10
         and max(x["taille_visee"] for x in lev["par_stop"].values()) == 9.75, lev["raison"])
    tous = [i for i, v in capital._indices().items() if v["taille_contrat"] and v["devise"] in capital._changes()]
    dire("taille de contrat et change connus pour tous les indices", len(tous) == len(capital._indices()), f"{len(tous)} indices")
    m = etape2.mesures(BON, "2019-08", "2020-06")
    dire("commande « mesures » : verdict de capital par indice", set(m["capital"]["verdicts"]) == {"0.01", "0.1"} and len(m["devin"]) == 3 and len(m["par_heure"]) > 10,
         m["capital"]["verdicts"])
    etape2._ecrire(etape2.DOSSIER / "mesures" / f"{BON}.json", m)


# ------------------------------------------------------------------ point 6
def _ligne(nom: str, long: float | None, court: float | None, exclu: bool = False, trades: int = 100) -> dict:
    x = {"indice": nom, "cout_sur_sigma": 1.0, "capital": {"exclu": exclu, "capital_usd": 2000.0}}
    for p, s in (("long", long), ("court", court)):
        if s is not None:
            x |= {f"score_{p}": s, f"verdict_{p}": "OK", f"gagnants_par_jour_{p}": 1.0, f"n_trades_{p}": trades}
    return x


def essai_classement() -> None:
    print("Point 6. Classement")
    lignes = [_ligne("L1", 3.0, 1.0), _ligne("L2", 2.0, 4.0), _ligne("L3", 1.0, 0.5), _ligne("C1", None, 2.0), _ligne("C2", None, 5.0), _ligne("C3", None, 0.1)]
    ordre, comp = etape2.ranger(lignes)
    noms = [x["indice"] for x in ordre]
    dire("un indice court ne passe que devant ceux qu'il a battus", noms == ["C2", "L1", "L2", "C1", "L3", "C3"], noms)
    dire("chaque comparaison dit son protocole et sa période", all(c["periode"] == list(etape2.PERIODES[c["protocole"]]) for c in comp)
         and all(c["protocole"] == "court" for c in comp if "C" in c["devant"][0] + c["derriere"][0]))
    dire("incompatible, sans trade ou sans score : jamais premier", all(etape2.refus_de_place(x) for x in (_ligne("X", 9.0, None, exclu=True), _ligne("X", 0.0, None, trades=0),
         _ligne("X", 9.0, None) | {"score_long": None}, _ligne("X", 9.0, None) | {"capital": None})) and etape2.refus_de_place(lignes[0]) is None)

    # classement complet sur des scores fabriqués, écrit par la vraie commande
    v = variante("essai_signaux")
    bons = {s: ((-1.0, -1.0) if "long" in etape2.protocoles(s) else (None, -2.0)) for s in etape2.symboles()} | {
        "USTEC": (3.0, 1.0), "US500": (5.0, 3.0), "NETH25": (None, 1.5)}
    me = etape2._lire(etape2.DOSSIER / "mesures" / f"{BON}.json")
    for sym, (long, court) in bons.items():
        m = copy.deepcopy(me)
        m["fusion"], m["capital"]["exclu"] = horaires.nom_fusion(sym), sym == "US500"
        etape2._ecrire(etape2.DOSSIER / "mesures" / f"{sym}.json", m)
        for p, s in (("long", long), ("court", court)):
            if s is not None:
                etape2._ecrire(etape2.chemins(v["nom"], sym, p)["score"], {"sha256_variante": etape2.empreinte_variante(v), "empreinte_juges": "x", "moteur": {},
                               "par_annee": [{"periode": "2025"}], "par_mois": [{"croissance_jour_pb": 1.0}],
                               "score": {"verdict": "OK", "score": s, "n_trades": 500, "gagnants_par_jour": 2.0}})
    res = etape2.classement(v)
    dire("premier et challenger nommés, l'incompatible garde son rang", (res["premier"], res["challenger"]) == (horaires.nom_fusion("NETH25"), horaires.nom_fusion("USTEC"))
         and res["classement"][0]["indice"] == horaires.nom_fusion("US500") and res["complet"], (res["premier"], res["challenger"]))
    pieces = {"cout_heure_par_heure", "mouvement_exploitable", "occasions_devin_par_jour", "resultats_par_genre", "stabilite_par_annee_long", "capital"}
    dire("chaque indice porte les pièces demandées", pieces <= set(res["classement"][0]))
    dire("CA60 sans données, indices manquants nommés", "CA60" in res["indices_sans_donnees"] and not res["indices_pas_encore_mesures"])

    # une pièce manquante : jamais de premier (relecture, D1)
    def sans(*fichiers: Path) -> dict:
        for f in fichiers:
            f.rename(f.with_suffix(".cache"))
        try:
            return etape2.classement(v)
        finally:
            for f in fichiers:
                f.with_suffix(".cache").rename(f)

    def fichier(sym: str, p: str) -> Path:
        return etape2.chemins(v["nom"], sym, p)["score"]

    longs = [s for s in etape2.symboles() if "long" in etape2.protocoles(s)]
    for nom, fichiers, manquants in (("sans « long » sur un indice long", [fichier("US500", "long")], ["US500"]), ("sans « court » sur les indices longs", [fichier(s, "court") for s in longs], longs),
                                     ("indice court sans score", [fichier("NETH25", "court")], ["NETH25"]), ("mesures absentes", [etape2.DOSSIER / "mesures" / "US500.json"], ["US500"])):
        r = sans(*fichiers)
        dire(f"{nom} : incomplet, ni premier ni challenger", not r["complet"] and r["premier"] is None and r["challenger"] is None
             and set(r["pieces_manquantes"]) == {horaires.nom_fusion(s) for s in manquants} == set(r["indices_pas_encore_mesures"]), r["pieces_manquantes"] if len(manquants) == 1 else len(manquants))
    ordre, comp = etape2.ranger([_ligne("L1", 1.0, None), _ligne("C1", None, 9.0)])
    dire("sans score sur la période commune, personne n'est battu", [x["indice"] for x in ordre] == ["L1", "C1"] and [c["comparable"] for c in comp] == [False], comp)
    # score seulement indicatif (relecture, D6)
    faible = _ligne("L2", 50.0, 50.0) | {"verdict_long": "TROP_COURT", "verdict_court": "TROP_COURT"}
    ordre, _ = etape2.ranger([faible, _ligne("L1", 1.0, 1.0), _ligne("C1", None, 2.0)])
    dire("verdict TROP_COURT : dernier rang et refusé, il ne gêne personne", [x["indice"] for x in ordre] == ["C1", "L1", "L2"] and etape2.refus_de_place(faible) is not None)
    dire("score qui n'est pas un nombre : refusé", etape2.refus_de_place(_ligne("L", float("nan"), None)) is not None)


# ------------------------------------------------------------------ point 4
PARI = {"idee": "B-03", "famille": "mise au point", "approche": "essai du banc sur marché fabriqué", "pari": "le tour se déroule jusqu'au bout",
        "abandon": "une étape du tour échoue", "changement": None, "mesures_en_recul": None, "reculs_acceptes": None}


NEUTRE = {"remarque": "champ sans aucun effet : la même liste d'ordres sort de réglages écrits autrement"}
APPROCHES = {"t1": "contre la hausse hors séance", "t2": "grille répétée sans rien de neuf", "t3": "grille élargie aux trois durées", "t3b": "annonce venue trop tard",
             "t3c": "risque plus petit, prix annoncé d'avance", "t7": "séance principale seulement, durée longue", "t8": "tailles au-dessus du plafond",
             "t4": "position énorme voulue", "t9": "marche aléatoire seule", "t5": "panne provoquée exprès", "t6": "machine arrêtée puis relancée",
             "t10": "coupure pendant la mesure", "t11": "coupure avant le résultat", "t13": "journal retouché en route", "t14": "journal retouché avant la reprise"}


# la machine impose une autre famille après trois tours sans progrès : les essais alternent donc
FAMILLES = {n: ("signaux simples", "arbres boostés", "horaires")[i % 3]
            for i, n in enumerate(("t9", "t4", "t1", "t2", "t3", "t3b", "t3c", "t7", "t8", "t5", "t6", "t13", "t14", "t10", "t11"))}


def _tour(nom: str, v: dict, indices=(BON, HASARD), pari: dict | None = None, **plus) -> dict:
    """Écrit la variante dans le bac à sable et lance un vrai tour."""
    dossier = etape2.DOSSIER / "variantes_essai"
    etape2._ecrire(dossier / f"{nom}.json", v | {"nom": nom})
    sauve, etape2.VARIANTES = etape2.VARIANTES, dossier
    try:
        return tour_etape2.lancer(PARI | {"approche": APPROCHES[nom], "famille": FAMILLES[nom]} | (pari or {}), nom, list(indices), ["essai"], **plus)
    finally:
        etape2.VARIANTES = sauve


def _verdict_du_juge(nom: str, r: dict, voulu: str) -> None:
    juge = (r.get("decision_du_juge") or {}).get("decision")
    verdict = {"candidat": "AMÉLIORÉ", "champion": "RIEN DE MIEUX"}[voulu]
    dire(f"{nom} : {verdict}", juge == voulu and r["ferme"] and r["verdict"] == verdict, r.get("fermeture") or r.get("erreur"))


def _liste_fautive(nom: str, v: dict, quand: str) -> None:
    """Des tailles de trente fois le capital, écrites exprès : le juge doit refuser la liste."""
    vraie, score.plafonner_tailles = score.plafonner_tailles, lambda tr, levier: np.full(len(tr), 30.0)
    try:
        r = _tour(nom, v)
    finally:
        score.plafonner_tailles = vraie
    dire(f"liste refusée par le juge, {quand} : BLOQUÉ, tour fermé", r["verdict"] == "BLOQUÉ" and r["ferme"], r.get("fermeture") or r.get("erreur"))


def essai_tour() -> None:
    print("Point 4. Tour de boucle")
    v = variante("essai_signaux")
    dire("pari incomplet : refusé", leve(lambda: tour_etape2.lire_pari(None, {"pari": "x"}), tour_etape2.Refus) is not None)
    vrai = boucle.JOURNAL
    boucle.JOURNAL = tour_etape2.VRAI_JOURNAL
    dire("protocole « essai » refusé avec les vrais journaux", "essai" in (leve(lambda: tour_etape2._controles(v, [BON], ["essai"]), tour_etape2.Refus) or ""))
    boucle.JOURNAL = vrai
    dire("rien d'ouvert après un refus", not boucle.lire_journal())

    petite = v | {"trades": [[8.0, 8.0, 7200]], "filtres": ["hors_seance"]}
    r0 = _tour("t9", petite, indices=(HASARD,))
    dire("aucun trade : pas de champion, RIEN DE MIEUX", r0["verdict"] == "RIEN DE MIEUX" and r0["ferme"], r0.get("fermeture") or r0.get("erreur"))
    _liste_fautive("t4", petite, "sans champion")
    premier = len(boucle.lire_journal())
    r1 = _tour("t1", petite)
    dire("première liste : POINT DE DÉPART, tour fermé", r1["verdict"] == boucle.DEPART and r1["ferme"], r1.get("fermeture") or r1.get("erreur"))
    dire("le pari est inscrit avant la mesure", boucle.lire_journal()[premier]["pari"] == PARI["pari"])
    n = etape2.taille_de_grille(petite)
    lignes = [x for x in essais.lire() if x.get("tour") == r1["tour"] and x["genre"] == "variantes"]
    dire("tous les réglages de tous les indices sont comptés, plus une ligne de Sharpe par banc", [x["n"] for x in lignes] == [n, 1, n, 1]
         and [bool(x["sharpes"]) for x in lignes] == [False, True, False, True], essais.compte(2, tour=r1["tour"]))
    dire("meilleur indice : celui qui a un avantage", r1["meilleur_indice"]["indice"] == BON)

    r2 = _tour("t2", petite)
    dire("même liste déjà jugée : RIEN DE MIEUX, jamais présentée deux fois", r2["ferme"] and r2["verdict"] == "RIEN DE MIEUX", r2.get("fermeture") or r2.get("erreur"))

    # un recul s'annonce à l'ouverture, ou jamais (D080)
    r3 = _tour("t3", v)
    reculs = [x["mesure"] for x in (r3.get("decision_du_juge") or {}).get("reculs") or []]
    dire("la grille élargie gagne au score mais recule ailleurs", reculs and r3["decision_du_juge"]["decision"] == "candidat", reculs)
    inscrit = boucle.lire_journal()[-1]
    dire("recul non annoncé : demandé AMÉLIORÉ, fermé RIEN DE MIEUX ; le rapport dit le verdict du journal", r3["ferme"] and r3["verdict_demande"] == "AMÉLIORÉ"
         and r3["verdict"] == inscrit["verdict"] == "RIEN DE MIEUX" and inscrit["reculs_annonces"] is None and all(x in r3["raison_de_la_fermeture"] for x in reculs), r3["raison_de_la_fermeture"])
    dire("le champion n'a pas bougé, la leçon ne parle pas de progrès", boucle.lire_etat()["champions"]["2"]["tour"] == r1["tour"] and "AMÉLIORÉ" not in inscrit["lecon"], inscrit["lecon"])
    dit = io.StringIO()
    with contextlib.redirect_stdout(dit):
        code = tour_etape2._dire(r3)
    dire("la ligne affichée dit RIEN DE MIEUX, code 0", code == 0 and json.loads(dit.getvalue())["verdict"] == "RIEN DE MIEUX", dit.getvalue().strip()[:200])
    annonce = {"mesures_en_recul": reculs, "reculs_acceptes": "essai de mise au point : gagner plus par jour vaut ce prix"}
    ouverts = len(boucle.lire_journal())
    dit = leve(lambda: _tour("t3b", v, pari=annonce), tour_etape2.Refus)
    dire("les mêmes réglages représentés avec l'annonce : tour non ouvert, trop tard", dit is not None and "trop tard" in dit and len(boucle.lire_journal()) == ouverts, dit)
    r3 = _tour("t3b", v | NEUTRE, pari=annonce)
    dire("la même liste venue d'une variante réécrite, avec l'annonce : trop tard, RIEN DE MIEUX", r3["ferme"] and r3["verdict"] == "RIEN DE MIEUX" and r3["decision_du_juge"] is None
         and "déjà été jugée" in boucle.lire_journal()[-1]["sans_candidat"], r3["fermeture"])
    autre = v | {"risque": 0.0045}
    r3 = _tour("t3c", autre, pari=annonce)
    _verdict_du_juge("autre liste, recul annoncé à l'ouverture", r3, "candidat")
    inscrit = boucle.lire_journal()[-1]
    dire("l'annonce est au journal, avec les noms exacts et la raison", inscrit["reculs_annonces"] == {"mesures": sorted(reculs), "raison": annonce["reculs_acceptes"]}
         and inscrit["reculs"] and inscrit["reculs_acceptes"] == annonce["reculs_acceptes"], inscrit["reculs_annonces"])
    avant = len(boucle.lire_journal())
    for nom, faux in (("phrase sans nom de mesure", annonce | {"mesures_en_recul": None}), ("mesure sans raison", annonce | {"reculs_acceptes": None}),
                      ("nom de mesure inventé", annonce | {"mesures_en_recul": ["trades"]}), ("quatre mesures", annonce | {"mesures_en_recul": list(boucle.MESURES_SUIVIES[:4])})):
        dit = leve(lambda: _tour("t7", petite, pari=faux), tour_etape2.Refus)
        dire(f"annonce mal faite, {nom} : tour non ouvert", dit is not None and len(boucle.lire_journal()) == avant, dit)
    dire("dans le fichier du pari aussi, les deux champs vont ensemble", leve(lambda: tour_etape2.lire_pari(None, PARI | {"reculs_acceptes": "une raison toute seule"}), tour_etape2.Refus) is not None)
    r7 = _tour("t7", v | {"trades": [[8.0, 8.0, 7200]], "filtres": ["seance_principale"]})
    _verdict_du_juge("candidat moins bon que le champion", r7, "champion")

    _liste_fautive("t8", v | {"trades": [[2.0, 2.0, 600]], "filtres": ["hors_seance"]}, "face au champion")

    sauve, etape2.banc_signaux = etape2.banc_signaux, lambda *a, **k: 1 / 0
    avant = essais.compte(2)
    try:
        r5 = _tour("t5", petite)
    finally:
        etape2.banc_signaux = sauve
    dire("erreur pendant le tour : PANNE, essais comptés quand même", r5["verdict"] == "PANNE" and r5["ferme"] and essais.compte(2)["n_variantes"] == avant["n_variantes"] + n, r5.get("fermeture"))

    # tour coupé puis repris : rien n'est refait ni compté deux fois
    sauve, etape2.officiel = etape2.officiel, lambda *a: (_ for _ in ()).throw(KeyboardInterrupt())
    try:
        coupe = leve(lambda: _tour("t6", v | {"trades": [[4.0, 4.0, 1800]]}), KeyboardInterrupt)
    finally:
        etape2.officiel = sauve
    tour = boucle.lire_journal()[-1]["id"]
    _reprises_refusees(tour, v | {"trades": [[4.0, 4.0, 1800]]})
    avant, refaits, vrai_banc = essais.compte(2, tour=tour), [], etape2.banc
    etape2.banc = lambda *a, **k: (refaits.append(a[0]), vrai_banc(*a, **k))[1]
    try:
        r6 = _tour("t6", v | {"trades": [[4.0, 4.0, 1800]]}, reprendre=tour)
    finally:
        etape2.banc = vrai_banc
    dire("tour coupé : repris sans rien refaire ni recompter", coupe is not None and r6["ferme"] and not refaits and r6["essais_inscrits"] == avant,
         (r6["verdict"], avant))
    dire("le rapport garde ce qui était écrit avant la reprise", [len(x["bancs"]) for x in r6["avant_reprise"]] == [2] and r6["avant_reprise"][0]["bancs"] == r6["bancs"])

    _ouvertures_retouchees(petite)

    # machine arrêtée pendant la mesure, tour fermé à la main sans reprise : la grille est comptée (relecture, D4)
    vrai_ecrire = etape2._ecrire
    for nom, cible, faux in (("pendant la mesure", "banc_signaux", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt())),
                             ("juste avant l'écriture du résultat", "_ecrire", lambda ch, x: (_ for _ in ()).throw(KeyboardInterrupt()) if "bancs" in ch.parts else vrai_ecrire(ch, x))):
        cle = "t10" if cible == "banc_signaux" else "t11"
        neuve = petite | {"risque": 0.004 if cle == "t10" else 0.003}
        sauve = getattr(etape2, cible)
        setattr(etape2, cible, faux)
        try:
            coupe = leve(lambda: _tour(cle, neuve, indices=(BON,)), KeyboardInterrupt)
        finally:
            setattr(etape2, cible, sauve)
        t = boucle.lire_journal()[-1]["id"]
        code, _ = tour_etape2._fermer(t, "PANNE", tour_etape2.chemin_rapport(t), "machine arrêtée")
        dire(f"coupure {nom}, tour fermé à la main : grille comptée", coupe is not None and code == 0 and essais.compte(2, tour=t)["n_variantes"] in (n, n + 1), essais.compte(2, tour=t))
    _commande_directe(petite | {"nom": "directe", "risque": 0.002}, n)
    dire("un rapport par tour", sorted(int(f.stem) for f in (etape2.DOSSIER / "tours").glob("*.json")) == [t["id"] for t in boucle.lire_journal()])


def essai_apres_coup(t: Path) -> None:
    """Relecture B2a, D1. Un recul ne s'annonce plus dès que le résultat a pu être vu, par quelque chemin que ce soit."""
    print("Relecture B2a, D1. Aucun recul accepté après avoir vu le résultat")
    v = variante("essai_signaux")
    annonce = {"mesures_en_recul": ["win_rate"], "reculs_acceptes": "essai de mise au point : gagner plus par jour vaut ce prix"}
    base = t / "bac_apres_coup"
    with _dans(base):
        _tour("t1", v | {"trades": [[8.0, 8.0, 7200]], "filtres": ["hors_seance"]}, indices=(BON,))

    def bac(nom: str):
        return _dans(Path(shutil.copytree(base, t / f"bac_apres_coup_{nom}")))

    def refuse(nom: str, w: dict = v, pari: dict = annonce, **plus) -> None:
        avant = boucle.JOURNAL.read_bytes(), essais.compte(2)
        dit = leve(lambda: _tour("t3", w, pari=pari, **plus), tour_etape2.Refus)
        dire(f"{nom} : tour non ouvert, rien au compteur", dit is not None and "trop tard" in dit and (boucle.JOURNAL.read_bytes(), essais.compte(2)) == avant, dit)

    def couper(cible, nom: str, **plus) -> int:
        """Tour coupé à l'appel de `cible.nom`, puis fermé en PANNE à la main ; rend son numéro."""
        sauve = getattr(cible, nom)
        setattr(cible, nom, lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))
        try:
            leve(lambda: _tour("t3", v, indices=(BON,), **plus), KeyboardInterrupt)
        finally:
            setattr(cible, nom, sauve)
        n = boucle.lire_journal()[-1]["id"]
        tour_etape2._fermer(n, "PANNE", tour_etape2.chemin_rapport(n), "coupure de la machine")
        return n

    with bac("commandes"):                                                # chemin 1 : « banc » puis « officiel », hors de tout tour
        w = v | {"nom": "t3"}
        etape2.banc(BON, "essai", w, 1)
        refuse("« banc » lancé avant l'ouverture, puis recul annoncé", indices=(BON,))
        refuse("les mêmes réglages sous un autre nom et d'autres textes", v | {"famille": "autre", "description": "autre"}, indices=(BON,))
        sauve, etape2.empreinte_du_code = etape2.empreinte_du_code, lambda: "un commentaire changé dans le code"
        try:
            refuse("code du banc changé entre-temps", indices=(BON,))
        finally:
            etape2.empreinte_du_code = sauve
        avant = essais.compte(2)["n_scores"]
        off = etape2.officiel(BON, "essai", w)
        etape2.officiel(BON, "essai", w)
        lignes = [x for x in essais.lire() if x["genre"] == "score" and str(x["origine"]).startswith("liste officielle")]
        vraie = score.empreinte_table(score.lire_table(etape2.RACINE / off["table"]))
        dire("« officiel » inscrit la liste au compteur, une seule fois, avec l'empreinte que lit la machine à boucles", [x["empreinte"] for x in lignes[-1:]] == [vraie]
             and essais.compte(2)["n_scores"] == avant + 1 and abs(lignes[-1]["sharpes"][0] - off["score"]["sharpe_jour"]) < 1e-12, lignes[-1]["origine"])
        r = _tour("t3", v | NEUTRE, indices=(BON,), pari=annonce)         # réglages réécrits : le tour s'ouvre, la machine reconnaît la liste
        dire("score vu par « officiel », puis recul annoncé : demandé AMÉLIORÉ, inscrit RIEN DE MIEUX", (r["verdict_demande"], r["verdict"]) == ("AMÉLIORÉ", "RIEN DE MIEUX"), r["raison_de_la_fermeture"])
        vrai, essais.JOURNAL = essais.JOURNAL, etape2.VRAI_COMPTEUR
        try:
            dit = leve(lambda: etape2.officiel(BON, "essai", w), ValueError)
        finally:
            essais.JOURNAL = vrai
        dire("« officiel » : protocole « essai » refusé avec le vrai compteur", dit is not None and "essai" in dit, dit)

    with bac("pause"):                                                    # chemin 2 : pause, lecture du banc, PANNE, réouverture
        r = _tour("t3", v, pause_apres=0)
        tour_etape2._fermer(r["tour"], "PANNE", tour_etape2.chemin_rapport(r["tour"]), "coupure de la machine")
        refuse("tour en pause, win rate lu, fermé en PANNE, puis recul annoncé", indices=(BON, HASARD))
        r = _tour("t3", v, indices=(BON,))
        dire("sans annonce, le même tour s'ouvre ; son recul l'annule", (r["verdict_demande"], r["verdict"]) == ("AMÉLIORÉ", "RIEN DE MIEUX"), r["raison_de_la_fermeture"])

    with bac("coupe"):                                                    # chemin 3 : coupé entre la liste officielle et le juge
        couper(tour_etape2, "juger")
        refuse("tour coupé après la liste officielle, fermé en PANNE, puis recul annoncé", indices=(BON,))
        r = _tour("t3", v | NEUTRE, indices=(BON,), pari=annonce)
        dire("la même liste par des réglages réécrits : RIEN DE MIEUX", (r["verdict_demande"], r["verdict"]) == ("AMÉLIORÉ", "RIEN DE MIEUX"), r["raison_de_la_fermeture"])

    with bac("honnete"):                                                  # une vraie panne ne doit pas coûter son annonce à un tour honnête
        couper(tour_etape2, "juger", pari=annonce)
        refuse("une mesure de plus que le premier tour", pari=annonce | {"mesures_en_recul": ["win_rate", "trades_par_jour"]}, indices=(BON,))
        r = _tour("t3", v, indices=(BON,), pari=annonce)
        dire("recul annoncé dès le premier tour, coupé par une panne : la même annonce vaut toujours, AMÉLIORÉ", r["verdict"] == "AMÉLIORÉ", r["fermeture"])


def _ouvertures_retouchees(petite: dict) -> None:
    """Le journal des boucles est retouché à la main après l'ouverture : la seule fermeture possible est PANNE."""
    def retoucher() -> None:
        tours = boucle.lire_journal()
        tours[-1]["reculs_annonces"] = {"mesures": ["win_rate"], "raison": "annonce ajoutée à la main après avoir vu le résultat"}
        boucle._ecrire_journal(tours)

    officiel = etape2.officiel
    etape2.officiel = lambda *a: (officiel(*a), retoucher())[0]
    try:
        r = _tour("t13", petite | {"risque": 0.0042}, indices=(BON,))
    finally:
        etape2.officiel = officiel
    dire("ouverture retouchée pendant le tour : PANNE au journal comme au rapport", r["ferme"] and r["verdict"] == boucle.lire_journal()[-1]["verdict"] == "PANNE" and tour_etape2._dire(r) == 1, r["fermeture"])
    etape2.officiel = lambda *a: (_ for _ in ()).throw(KeyboardInterrupt())
    neuve = petite | {"risque": 0.0043}
    try:
        leve(lambda: _tour("t14", neuve, indices=(BON,)), KeyboardInterrupt)
    finally:
        etape2.officiel = officiel
    retoucher()
    tour, compte = boucle.lire_journal()[-1]["id"], essais.compte(2)
    r = _tour("t14", neuve, indices=(BON,), reprendre=tour)
    dire("ouverture retouchée avant la reprise : PANNE, sans rien mesurer", r["ferme"] and r["verdict"] == "PANNE" and not r["bancs"] and essais.compte(2) == compte, r["fermeture"])


def _reprises_refusees(tour: int, v: dict) -> None:
    """Reprendre un tour en changeant ce qui était annoncé, après avoir vu des résultats : refusé (relecture, D2)."""
    chemin, avant = tour_etape2.chemin_rapport(tour), boucle.JOURNAL.read_bytes()
    texte = chemin.read_text(encoding="utf-8")
    faux = json.loads(texte)
    faux["indices"] = [HASARD]
    essais_faits = {"autres indices": lambda: _tour("t6", v, indices=(HASARD,), reprendre=tour), "ordre des indices changé": lambda: _tour("t6", v, indices=(HASARD, BON), reprendre=tour),
                    "autre pari": lambda: _tour("t6", v, pari={"pari": "pari réécrit après coup"}, reprendre=tour),
                    "autre condition d'abandon": lambda: _tour("t6", v, pari={"abandon": "jamais"}, reprendre=tour),
                    "recul accepté après coup": lambda: _tour("t6", v, pari={"mesures_en_recul": ["win_rate"], "reculs_acceptes": "accepté après avoir vu le résultat"}, reprendre=tour),
                    "autre nombre de fils": lambda: _tour("t6", v, reprendre=tour, fils=2),
                    "autre protocole": lambda: tour_etape2.lancer(None, "t6", None, ["long"], reprendre=tour),
                    "autre variante": lambda: _tour("t6", v | {"risque": 0.001}, reprendre=tour)}
    dossier = etape2.DOSSIER / "variantes_essai"
    for nom, f in essais_faits.items():
        sauve, etape2.VARIANTES = etape2.VARIANTES, dossier
        try:
            dit = leve(f, tour_etape2.Refus)
        finally:
            etape2.VARIANTES = sauve
        dire(f"reprise avec {nom} : refusée", dit is not None and chemin.read_text(encoding="utf-8") == texte and boucle.JOURNAL.read_bytes() == avant, dit)
    etape2._ecrire(chemin, faux)
    dit = leve(lambda: _tour("t6", v, indices=(HASARD,), reprendre=tour), tour_etape2.Refus)
    dire("rapport du tour réécrit à la main : reprise refusée", dit is not None and "journal" in dit, dit)
    chemin.write_text(texte, encoding="utf-8")
    sauve, etape2.empreinte_du_code = etape2.empreinte_du_code, lambda: "autre code"
    try:
        dit = leve(lambda: _tour("t6", v, reprendre=tour), tour_etape2.Refus)
    finally:
        etape2.empreinte_du_code = sauve
    dire("code du banc changé pendant la coupure : reprise refusée", dit is not None and "code du banc" in dit, dit)


def _commande_directe(v: dict, n: int) -> None:
    """La commande « banc », hors de tout tour, compte ses essais (relecture, D3)."""
    dossier = etape2.DOSSIER / "variantes_essai"
    etape2._ecrire(dossier / f"{v['nom']}.json", v)
    sauve, etape2.VARIANTES, argv = etape2.VARIANTES, dossier, sys.argv
    sys.argv = ["etape2", "banc", BON, "--variante", v["nom"], "--protocole", "essai", "--fils", "1"]
    comptes = [essais.compte(2)["n_variantes"]]
    try:
        for _ in range(2):
            etape2.main()
            comptes.append(essais.compte(2)["n_variantes"])
        vrai, essais.JOURNAL = essais.JOURNAL, etape2.VRAI_COMPTEUR
        try:
            dit = leve(etape2.main, ValueError)
        finally:
            essais.JOURNAL = vrai
    finally:
        etape2.VARIANTES, sys.argv = sauve, argv
    dire("commande « banc » : grille comptée, une seule fois si on la relance", [c - comptes[0] for c in comptes] == [0, n + 1, n + 1], comptes)
    dire("commande « banc » : protocole « essai » refusé avec le vrai compteur", dit is not None and "essai" in dit)


# ------------------------------------------------------------------ B2a, point 2 : coupures, pauses, deux programmes
HORLOGE = ("quand", "debut", "fin", "duree_s", "temps_calcul_s", "etat_git", "fermeture")          # ce qui dit l'heure, et rien d'autre


def _sans_horloge(x):
    if isinstance(x, dict):
        return {k: _sans_horloge(y) for k, y in x.items() if k not in HORLOGE}
    return [_sans_horloge(y) for y in x] if isinstance(x, list) else x


def photo_du_tour(bac: Path, tour: int, dans_l_ordre: bool = True) -> dict[str, bytes]:
    """Tout ce qu'un tour laisse derrière lui, fichier par fichier, sans les heures : deux façons de le mener doivent donner les mêmes
    octets. `dans_l_ordre` : l'ordre des lignes du compteur compte aussi (deux programmes à la fois peuvent les croiser)."""
    res = {}
    for f in sorted(x for x in (bac / "rapports").rglob("*") if x.is_file()):
        nom, octets = str(f.relative_to(bac)), f.read_bytes()
        if f.suffix == ".json":
            x = _sans_horloge(json.loads(octets))
            if f == bac / "rapports" / "etape2" / "tours" / f"{tour}.json":
                x["avant_reprise"] = []                                  # le seul champ qui raconte les coupures
            octets = json.dumps(x, ensure_ascii=False).encode()
        elif f.suffix == ".jsonl":
            lignes = [_sans_horloge(json.loads(y)) for y in octets.decode().splitlines()]
            lignes = [json.dumps(y | ({"empreinte": None} if y.get("genre") == "ouverture" else {}), ensure_ascii=False) for y in lignes]     # l'heure d'ouverture y entre
            octets = "\n".join(lignes if dans_l_ordre else sorted(lignes)).encode()
        res[nom] = octets
    return res


@contextlib.contextmanager
def _dans(bac: Path):
    sauve = (etape2.RACINE, etape2.DOSSIER, boucle.RACINE, boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, essais.JOURNAL, scelle.REGISTRE)
    try:
        pieces.installer(bac)
        yield bac
    finally:
        etape2.RACINE, etape2.DOSSIER, boucle.RACINE, boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, essais.JOURNAL, scelle.REGISTRE = sauve


def _enfant(f) -> int:
    """Lance `f` dans un autre programme (une copie de celui-ci) ; rend son numéro."""
    sys.stdout.flush()
    pid = os.fork()
    if pid:
        return pid
    code = 1
    try:
        f()
        code = 0
    except BaseException as e:  # noqa: BLE001 — le parent lit le code retour
        print("  enfant :", type(e).__name__, str(e)[:300], flush=True)
    finally:
        sys.stdout.flush()
        os._exit(code)


def _tue(module, nom: str, fois: int, apres: bool = False):
    """Remplace `module.nom` : au bout de `fois` appels, le programme est tué net (SIGKILL), avant ou après l'appel."""
    vrai, vus = getattr(module, nom), []

    def f(*a, **k):
        vus.append(1)
        if len(vus) == fois and not apres:
            os.kill(os.getpid(), signal.SIGKILL)
        r = vrai(*a, **k)
        if len(vus) == fois:
            os.kill(os.getpid(), signal.SIGKILL)
        return r
    setattr(module, nom, f)


def essai_coupures(t: Path) -> None:
    print("B2a, point 2. Tour tué puis repris, tour en pauses, deux programmes à la fois")
    ia = _petite_ia("t6", quantiles=[0.8, 0.9])
    base = t / "bac_depart"
    with _dans(base):
        r = _tour("t1", variante("essai_signaux") | {"trades": [[8.0, 8.0, 7200]], "filtres": ["hors_seance"]}, indices=(BON,))
        dire("un champion est en place avant ces essais", r["verdict"] == boucle.DEPART, r.get("erreur") or r["fermeture"])

    def mener(**plus) -> dict:
        return _tour("t6", ia, **plus)

    def bac(nom: str) -> Path:
        return Path(shutil.copytree(base, t / f"bac_{nom}"))

    with _dans(bac("reference")) as b:
        r0 = mener()
        modele_ = photo_du_tour(b, 2)
        compte = essais.compte(2, tour=2)
    dire("tour d'un seul tenant : fermé par le juge", r0["ferme"] and r0["verdict"] in ("AMÉLIORÉ", "RIEN DE MIEUX") and r0["officiel"]["moteur"]["ordres"] > 100, (r0["verdict"], compte))

    def comparer(nom: str, b: Path, **plus) -> None:
        autre, ref = photo_du_tour(b, 2, **plus), modele_
        if plus:
            with _dans(t / "bac_reference") as x:
                ref = photo_du_tour(x, 2, **plus)
        diff = [k for k in sorted({*autre, *ref}) if autre.get(k) != ref.get(k)]
        dire(f"{nom} : mêmes octets partout (rapport, bancs, modèles, liste officielle, journaux)", not diff and essais.compte(2, tour=2) == compte, diff or f"{len(ref)} fichiers, {essais.compte(2, tour=2)['n_essais']} essais")

    refaits: list[str] = []
    vrai_banc = etape2.banc
    for nom, coups, attendus in (("tué au milieu du second banc", (recettes, "refaire", 2), [HASARD]),
                                 ("tué quand le second banc allait écrire son rapport", (etape2, "_inscrire_les_sharpes", 2, True), [HASARD]),
                                 ("tué pendant la liste officielle", (etape2, "table_officielle", 1, True), []),
                                 ("tué pendant la fermeture, juste après le juge", (boucle, "_noter_jugement", 1, True), []),
                                 ("tué juste après la fermeture", (boucle, "cmd_fermer", 1, True), [])):
        with _dans(bac(nom.replace(" ", "_").replace(",", ""))) as b:
            _, statut = os.waitpid(_enfant(lambda: (_tue(*coups), mener())), 0)
            refaits.clear()
            etape2.banc = lambda *a, **k: (refaits.append(a[0]), vrai_banc(*a, **k))[1]
            try:
                r = mener(reprendre=2)
            finally:
                etape2.banc = vrai_banc
            dire(f"{nom} : le programme est bien mort, seul ce qui manquait est refait", os.WIFSIGNALED(statut) and refaits == attendus and r["ferme"], (refaits, r["fermeture"]))
            comparer(nom, b)

    # relecture B2a, D4 : des lignes du compteur perdues dans la coupure (compteur remis par git, par exemple) sont remises
    with _dans(bac("lignes_perdues")) as b:
        mener(pause_apres=0)
        lignes = essais.JOURNAL.read_text(encoding="utf-8").splitlines(keepends=True)
        gardees = [x for x in lignes if f"banc t6 {BON}" not in x]
        essais.JOURNAL.write_text("".join(gardees), encoding="utf-8")
        mener(reprendre=2)
        dire("deux lignes du compteur effacées pendant la coupure : elles sont remises", len(lignes) - len(gardees) == 2, len(lignes) - len(gardees))
        comparer("lignes du compteur perdues puis remises", b, dans_l_ordre=False)

    with _dans(bac("pauses")) as b:
        r, n = mener(pause_apres=0), 1
        dire("pause demandée : tour ouvert, code 5", tour_etape2._dire(r) == 5 and not r["ferme"] and not (boucle.lire_journal()[-1].get("verdict")), r["fermeture"])
        while not r["ferme"] and n < 9:
            r, n = mener(reprendre=2, pause_apres=0), n + 1
        comparer(f"tour mené en {n} fois", b)

    with _dans(bac("deux")) as b:
        def premier():
            vrai, faits = etape2.banc, []
            etape2.banc = lambda *a, **k: (faits.append(a[0]), (time.sleep(3) if len(faits) == 1 else None), vrai(*a, **k))[2]      # l'aide a le temps d'arriver
            mener()
            (b / "premier.txt").write_text(" ".join(faits))
        a = _enfant(premier)
        while not tour_etape2.chemin_rapport(2).is_file():
            time.sleep(0.05)
        dit = leve(lambda: mener(reprendre=2), tour_etape2.Refus)
        dire("un tour déjà mené ne se reprend pas à côté", dit is not None and "autre programme" in dit, dit)
        sauve, etape2.VARIANTES = etape2.VARIANTES, etape2.DOSSIER / "variantes_essai"
        try:
            faits = tour_etape2.aider(2, "t6")
        finally:
            etape2.VARIANTES = sauve
        _, statut = os.waitpid(a, 0)
        dire("deux programmes : chacun son banc, aucun fait deux fois", statut == 0 and faits == [f"{HASARD} essai"] and (b / "premier.txt").read_text() == BON, (faits, (b / "premier.txt").read_text()))
        (b / "premier.txt").unlink()
        comparer("deux programmes à la fois", b, dans_l_ordre=False)

    with _dans(bac("abime")):                                             # ce qui a changé sur le disque n'est jamais relu
        leve(lambda: mener(pause_apres=0), KeyboardInterrupt)
        ch, sauve = etape2.chemins("t6", BON, "essai"), {}
        v = ia | {"nom": "t6"}
        dire("banc fini pendant ce tour : relu", etape2.banc_fini(BON, "essai", v, 1, 2) is not None)
        dire("fini pendant un autre tour, ou avec d'autres fils : refait", etape2.banc_fini(BON, "essai", v, 1, 3) is None and etape2.banc_fini(BON, "essai", v, 2, 2) is None)
        for nom, f in (("modèle", next(ch["recette"].parent.glob("*.txt"))), ("recette", ch["recette"]), ("décisions", ch["proposees"])):
            sauve = f.read_bytes()
            f.write_bytes(sauve + b"\n")
            dire(f"{nom} retouché pendant la coupure : banc refait", etape2.banc_fini(BON, "essai", v, 1, 2) is None)
            f.write_bytes(sauve)
        texte = ch["rapport"].read_text(encoding="utf-8")                  # relecture B2a, D3 : un chiffre du rapport retouché
        for nom, cle, faux in (("score", "score_pb", -5.0), ("nombre de trades", "n_trades", 0)):
            x = json.loads(texte)
            x["hors_echantillon"][cle] = faux
            etape2._ecrire(ch["rapport"], x)
            dire(f"{nom} retouché dans le rapport du banc : banc refait, liste officielle refusée", etape2.banc_fini(BON, "essai", v, 1, 2) is None
                 and "changé" in (leve(lambda: etape2.rapport_a_jour(BON, "essai", v), ValueError) or ""))
        ch["rapport"].write_text(texte, encoding="utf-8")
        mois = jeu.chemin(BON, 2020, 3)                                    # relecture B2a, D4 : les données ont changé pendant la coupure
        octets = mois.read_bytes()
        try:
            mois.write_bytes(octets + b"x")
            dire("un mois du jeu de données changé pendant la coupure : banc refait", etape2.banc_fini(BON, "essai", v, 1, 2) is None)
        finally:
            mois.write_bytes(octets)
        dire("tout est remis comme avant : relu", etape2.banc_fini(BON, "essai", v, 1, 2) is not None)
        # coupé entre l'inscription du champion et celle du tour : la machine ne peut pas le voir, la reprise le dit
        etat = boucle.lire_etat()
        etat["champions"]["2"]["tour"] = 2
        boucle._ecrire_etat(etat)
        dit = leve(lambda: mener(reprendre=2), tour_etape2.Refus)
        dire("champion inscrit mais tour encore ouvert : reprise refusée, avec le remède", dit is not None and "etat.json" in dit, dit)


def essai_git(t: Path) -> None:
    """Un tour ne s'ouvre que si la variante et le code du banc sont, tels quels, dans le dernier commit (relecture, D7)."""
    print("Point 4 (suite). Variante et code enregistrés dans git")
    def g(*a):
        subprocess.run(["git", "-c", "user.name=essai", "-c", "user.email=essai@essai", *a], cwd=t, check=True, capture_output=True)
    dossier, code = t / "labo" / "variantes", t / "labo" / "code_du_banc.py"
    v = variante("essai_signaux") | {"nom": "t12", "trades": [[8.0, 8.0, 7200]], "filtres": ["hors_seance"], "risque": 0.001}
    etape2._ecrire(dossier / "t12.json", v)
    code.write_text("x = 1\n")
    (t / ".gitignore").write_text("jeux/\nrapports/\n")
    g("init", "-q")
    g("add", ".gitignore", "labo/code_du_banc.py")
    g("commit", "-qm", "départ")
    sauve = etape2.VARIANTES, tour_etape2.CODE_DU_BANC
    etape2.VARIANTES, tour_etape2.CODE_DU_BANC = dossier, (code,)
    avant = len(boucle.lire_journal())
    pari = PARI | {"approche": "variante enregistrée avant le tour", "famille": "dépôt propre"}
    def ouvrir():
        return tour_etape2.lancer(pari, "t12", [HASARD], ["essai"])
    try:
        dit = leve(ouvrir, tour_etape2.Refus)
        dire("variante jamais enregistrée : tour refusé", dit is not None and "t12.json" in dit, dit)
        g("add", "labo")
        g("commit", "-qm", "variante")
        code.write_text("x = 2\n")
        dit = leve(ouvrir, tour_etape2.Refus)
        dire("code du banc changé depuis le dernier commit : tour refusé", dit is not None and "code_du_banc.py" in dit, dit)
        g("checkout", "-q", "labo/code_du_banc.py")
        dire("rien d'ouvert après ces refus", len(boucle.lire_journal()) == avant)
        r = ouvrir()
        dire("tout est enregistré : le tour s'ouvre et se ferme", r["ferme"] and r["verdict"] == "RIEN DE MIEUX", r.get("fermeture") or r.get("erreur"))
    finally:
        etape2.VARIANTES, tour_etape2.CODE_DU_BANC = sauve


@contextlib.contextmanager
def monde_reel():
    """Vraies données de la zone de recherche, mais journaux, registre et rapports dans un dossier temporaire."""
    sauve = (etape2.RACINE, etape2.DOSSIER)
    with bac_a_sable(copier_registre=True) as t:
        etape2.RACINE, etape2.DOSSIER = t, t / "rapports" / "etape2"
        try:
            yield t
        finally:
            etape2.RACINE, etape2.DOSSIER = sauve


def passe_reelle() -> None:
    """Protocole « essai » sur le vrai USTEC : un tour par genre de banc, puis le juge du rejeu au tick, puis les mesures."""
    print("Passe réelle : USTEC, protocole « essai » (mise au point, aucune décision)")
    periode = etape2.periode_du_juge(BON, "essai")
    with monde_reel():
        for nom in ("essai_signaux", "essai_ia"):
            r = tour_etape2.lancer(PARI | {"approche": {"essai_signaux": "règles simples", "essai_ia": "arbres boostés"}[nom],
                                           "mesures_en_recul": ["win_rate"], "reculs_acceptes": "essai de mise au point : aucun recul ne compte ici"}, nom, [BON], ["essai"])
            off = r.get("officiel") or {}
            sc = off.get("score") or {}
            dire(f"{nom} : tour fermé par le juge", r["ferme"] and r["verdict"] != "PANNE", r.get("erreur") or r["fermeture"])
            dire(f"{nom} : liste acceptée sans refus", sc.get("verdict") == "OK" and not sc.get("raisons"), {k: sc.get(k) for k in ("score", "trades_par_jour", "win_rate")})
            dire(f"{nom} : échelle du banc = moteur", off["moteur"]["ecarts_avec_l_echelle"] == 0, off["moteur"])
            dire(f"{nom} : stabilité par mois", len(off["par_mois"]) == 6, [round(x["croissance_jour_pb"], 1) for x in off["par_mois"]])
            c = pieces.Champion(BON, "essai", etape2.lire_variante(nom))
            g = pieces.faire(c, "generateur")
            dire(f"{nom} : le générateur redonne les décisions et la liste au bit près, sur les six mois", g["memes_decisions_au_bit_pres"] and g["meme_liste_d_ordres"], (g["decisions"], g["ecarts"]))
            if nom == "essai_signaux":
                ch = etape2.chemins(nom, BON, "essai")
                tick, _ = rejouer_ticks.juger_fichiers(BON, periode, ch["decisions"], ch["table"])
                dire("rejeu au tick : la liste est bien celle des décisions", not [x for x in tick["raisons"] if "liste" in x or "refus" in x or "admis" in x],
                     {"tient": tick["tient_au_tick"], "rapide": tick["score_rapide"], "au tick": tick["score_au_tick"], "raisons": tick["raisons"]})
        m = etape2.mesures(BON, "2024-03", "2024-05")
        print("  mesures sur trois mois :", json.dumps({k: m[k] for k in ("cout_sur_sigma_median_recent", "minutes_ouvertes_par_jour", "devin")}, ensure_ascii=False))
        print("  capital :", json.dumps({k: v["raison"] for k, v in m["capital"]["hypotheses"].items()}, ensure_ascii=False))
        print(f"  mémoire au plus haut : {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} Go")


def silence_reel(sym: str, mois: str) -> None:
    """Un mois réel où la source s'arrête sans prévenir : des ordres sans limite atteignable, toutes les dix minutes, dont ceux qui
    traversent l'arrêt doivent porter la marque, et eux seuls."""
    print(f"Passe réelle : silences de {sym}, {mois}")
    y, mo = int(mois[:4]), int(mois[5:])
    periode = (f"{mois}-01", f"{y + mo // 12:04d}-{mo % 12 + 1:02d}-01")
    with monde_reel():
        d = jeu.charger(sym, mois, mois)
        k = np.where(calculs.eligibles(d, 7200))[0][::10]
        dec = _decisions(sym, d, k, 0.5) | {"duree_max": np.full(k.shape[0], 7200, np.int64)}
        dec |= {"tp": 100.0 * d["unite"][k], "sl": 100.0 * d["unite"][k]}
        table, _, inf = etape2.table_officielle(sym, dec, periode, "essai : silence réel")
        m = zones.charger_marche(sym, *periode, "essai : silence réel")
        vrais = marche.traverse_silence(m["sec"], table["t_entree"].to_numpy(np.int64), table["t_sortie"].to_numpy(np.int64))
    marques = table["silence"].to_numpy(np.int64) > 0
    dire("des ordres réels traversent un arrêt et portent la marque", marques.sum() > 0 and np.array_equal(marques, vrais), {"ordres": len(table), "marqués": int(marques.sum())})
    dire("le juge des interdits ne refuse pas la liste", not interdits.controler(table), interdits.controler(table))
    print("  sans les marques :", interdits.controler(table.assign(silence=0)) or "aucun refus non plus")


def _etat_du_depot() -> str:
    """Empreinte de ce que git voit dans rapports/ et du contenu des journaux : la même avant et après les essais."""
    statut = subprocess.run(["git", "status", "--porcelain", "--", *SURVEILLES], cwd=RACINE, capture_output=True, text=True, check=True).stdout
    h = hashlib.sha256(statut.encode())
    for d in ("boucles", "essais", "scelle"):
        for f in sorted((RACINE / "rapports" / d).glob("*")):
            h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def _fin(t0: float, avant: str) -> int:
    dire("ni les vrais journaux ni le dépôt n'ont bougé", _etat_du_depot() == avant)
    print(f"{'TOUT EST VERT' if not RATES else 'ROUGE : ' + ' ; '.join(RATES)} ({time.time() - t0:.0f} s)")
    return 1 if RATES else 0


def main() -> int:
    t0, avant = time.time(), _etat_du_depot()
    if sys.argv[1:] == ["--reel"]:
        passe_reelle()
        return _fin(t0, avant)
    if sys.argv[1:2] == ["--silence-reel"]:                     # par exemple STOXX50 2023-05
        silence_reel(*sys.argv[2:4])
        return _fin(t0, avant)
    essai_niveau()
    essai_zones()
    recent, etape2.RECENT = etape2.RECENT, "2020-03"            # le marché fabriqué s'arrête en juin 2020
    try:
        with monde_fabrique() as t:
            print(f"(marché fabriqué prêt en {time.time() - t0:.0f} s, périodes jusqu'au {date_iso(acces._s('2020-06-30') // 86400)})")
            # « coupures » d'abord : elle se recopie (fork), avant que d'autres essais n'aient lancé plusieurs fils d'apprentissage
            tous = {"coupures": lambda: essai_coupures(t), "liste": essai_liste_officielle, "ia": essai_ia, "journees": essai_journees, "levier": essai_petit_levier,
                    "spread": essai_spread, "silence": essai_silence, "fin_de_source": lambda: essai_fin_de_source(t), "recette": lambda: essai_recette(t),
                    "pieces": essai_pieces, "pannes": essai_pannes, "familles": essai_familles, "duree": essai_duree, "capital": essai_capital,
                    "classement": essai_classement, "tour": essai_tour, "apres_coup": lambda: essai_apres_coup(t), "git": lambda: essai_git(t)}
            for nom in sys.argv[2:] if sys.argv[1:2] == ["--seulement"] else tous:
                debut = time.time()
                tous[nom]()
                print(f"  ({nom} : {time.time() - debut:.0f} s)")
    finally:
        etape2.RECENT = recent
    return _fin(t0, avant)


if __name__ == "__main__":
    sys.exit(main())
