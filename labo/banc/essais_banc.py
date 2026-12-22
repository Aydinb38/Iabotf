"""Essais du banc de l'étape 2 : rapides, sans aucune donnée réelle.

    python3 -m labo.banc.essais_banc            (code retour 0 si tout est vert)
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
import inspect
import json
import resource
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import horaires, moteur  # noqa: E402
from labo.banc import calculs, etape2, jeu, modele, tour_etape2, zones  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.mesures import capital  # noqa: E402
from outils import boucle, essais, rejouer_ticks, scelle, score, stats  # noqa: E402
from outils.temps import date_iso  # noqa: E402
from outils.tests_pieges import bac_a_sable  # noqa: E402

BON, HASARD = "USTEC", "US500"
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
    marches = {BON: _fabriquer(BON, 1, True), HASARD: _fabriquer(HASARD, 2, False)}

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
                for y, m in jeu.mois_entre("2019-08", "2020-06"):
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
    dire("tailles du tri sous le plafond de la liste officielle", calculs.LEVIER_MAX == score.LEVIER_DE_TAILLE)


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
    vraie, score.plafonner_tailles = score.plafonner_tailles, lambda tr: np.where(np.arange(len(tr)) == 3, 0.0, 1.0)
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
    dire("grille complète comptée", res["n_reglages_essayes"] == 24 == tour_etape2.taille_de_grille(v))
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
    bons = {"USTEC": (3.0, 2.0), "US500": (5.0, 3.0), "NETH25": (None, 1.5)}
    me = etape2._lire(etape2.DOSSIER / "mesures" / f"{BON}.json")
    for sym, (long, court) in bons.items():
        m = copy.deepcopy(me)
        m["capital"]["exclu"] = sym == "US500"
        etape2._ecrire(etape2.DOSSIER / "mesures" / f"{sym}.json", m)
        for p, s in (("long", long), ("court", court)):
            if s is not None:
                etape2._ecrire(etape2.chemins(v["nom"], sym, p)["score"], {"sha256_variante": etape2.empreinte_variante(v), "empreinte_juges": "x", "moteur": {},
                               "par_annee": [{"periode": "2025"}], "par_mois": [{"croissance_jour_pb": 1.0}],
                               "score": {"verdict": "OK", "score": s, "n_trades": 500, "gagnants_par_jour": 2.0}})
    res = etape2.classement(v)
    dire("premier et challenger nommés, l'incompatible garde son rang", (res["premier"], res["challenger"]) == (horaires.nom_fusion("USTEC"), horaires.nom_fusion("NETH25"))
         and res["classement"][0]["indice"] == horaires.nom_fusion("US500"), (res["premier"], res["challenger"]))
    pieces = {"cout_heure_par_heure", "mouvement_exploitable", "occasions_devin_par_jour", "resultats_par_genre", "stabilite_par_annee_long", "capital"}
    dire("chaque indice porte les pièces demandées", pieces <= set(res["classement"][0]))
    dire("CA60 sans données, indices manquants nommés", "CA60" in res["indices_sans_donnees"] and not res["complet"] and len(res["indices_pas_encore_mesures"]) == len(etape2.symboles()) - 3)


# ------------------------------------------------------------------ point 4
PARI = {"idee": "B-03", "famille": "mise au point", "approche": "essai du banc sur marché fabriqué", "pari": "le tour se déroule jusqu'au bout",
        "abandon": "une étape du tour échoue", "changement": None, "reculs_acceptes": None}


APPROCHES = {"t1": "contre la hausse hors séance", "t2": "grille répétée sans rien de neuf", "t3": "grille élargie aux trois durées",
             "t7": "séance principale seulement, durée longue", "t8": "tailles au-dessus du plafond", "t4": "position énorme voulue", "t9": "marche aléatoire seule",
             "t5": "panne provoquée exprès", "t6": "machine arrêtée puis relancée"}


# la machine impose une autre famille après trois tours sans progrès : les essais alternent donc
FAMILLES = {n: ("signaux simples", "arbres boostés", "horaires")[i % 3] for i, n in enumerate(("t9", "t4", "t1", "t2", "t3", "t7", "t8", "t5", "t6"))}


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
    vraie, score.plafonner_tailles = score.plafonner_tailles, lambda tr: np.full(len(tr), 30.0)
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
    n = tour_etape2.taille_de_grille(petite)
    dire("tous les réglages de tous les indices sont comptés", essais.compte(2, tour=r1["tour"])["n_variantes"] == 2 * n, essais.compte(2, tour=r1["tour"]))
    dire("meilleur indice : celui qui a un avantage", r1["meilleur_indice"]["indice"] == BON)

    r2 = _tour("t2", petite)
    dire("même liste déjà jugée : RIEN DE MIEUX, jamais présentée deux fois", r2["ferme"] and r2["verdict"] == "RIEN DE MIEUX", r2.get("fermeture") or r2.get("erreur"))

    r3 = _tour("t3", v)
    reculs = (r3.get("decision_du_juge") or {}).get("reculs")
    if reculs:
        dire("gagnant qui recule ailleurs, sans phrase d'acceptation : tour laissé ouvert", not r3["ferme"], r3["fermeture"][:160])
        r3 = _tour("t3", v, pari={"reculs_acceptes": "le recul du win rate est accepté pour cet essai de mise au point"}, reprendre=r3["tour"])
    _verdict_du_juge("candidat meilleur que le champion", r3, "candidat")
    r7 = _tour("t7", v | {"trades": [[8.0, 8.0, 7200]], "filtres": ["seance_principale"]})
    _verdict_du_juge("candidat moins bon que le champion", r7, "champion")

    _liste_fautive("t8", v | {"trades": [[2.0, 2.0, 600]], "filtres": ["hors_seance"]}, "face au champion")

    sauve, etape2.banc = etape2.banc, lambda *a, **k: 1 / 0
    avant = essais.compte(2)
    try:
        r5 = _tour("t5", petite)
    finally:
        etape2.banc = sauve
    dire("erreur pendant le tour : PANNE, essais comptés quand même", r5["verdict"] == "PANNE" and r5["ferme"] and essais.compte(2)["n_variantes"] == avant["n_variantes"] + n, r5.get("fermeture"))

    # tour coupé puis repris : rien n'est refait ni compté deux fois
    sauve, etape2.officiel = etape2.officiel, lambda *a: (_ for _ in ()).throw(KeyboardInterrupt())
    try:
        coupe = leve(lambda: _tour("t6", v | {"trades": [[4.0, 4.0, 1800]]}), KeyboardInterrupt)
    finally:
        etape2.officiel = sauve
    tour = boucle.lire_journal()[-1]["id"]
    avant, refaits, vrai_banc = essais.compte(2, tour=tour), [], etape2.banc
    etape2.banc = lambda *a, **k: (refaits.append(a[0]), vrai_banc(*a, **k))[1]
    try:
        r6 = _tour("t6", v | {"trades": [[4.0, 4.0, 1800]]}, reprendre=tour)
    finally:
        etape2.banc = vrai_banc
    dire("tour coupé : repris sans rien refaire ni recompter", coupe is not None and r6["ferme"] and not refaits and r6["essais_inscrits"] == avant,
         (r6["verdict"], avant))
    dire("un rapport par tour", sorted(int(f.stem) for f in (etape2.DOSSIER / "tours").glob("*.json")) == [t["id"] for t in boucle.lire_journal()])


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
                                           "reculs_acceptes": "essai de mise au point : aucun recul ne compte ici"}, nom, [BON], ["essai"])
            off = r.get("officiel") or {}
            sc = off.get("score") or {}
            dire(f"{nom} : tour fermé par le juge", r["ferme"] and r["verdict"] != "PANNE", r.get("erreur") or r["fermeture"])
            dire(f"{nom} : liste acceptée sans refus", sc.get("verdict") == "OK" and not sc.get("raisons"), {k: sc.get(k) for k in ("score", "trades_par_jour", "win_rate")})
            dire(f"{nom} : échelle du banc = moteur", off["moteur"]["ecarts_avec_l_echelle"] == 0, off["moteur"])
            dire(f"{nom} : stabilité par mois", len(off["par_mois"]) == 6, [round(x["croissance_jour_pb"], 1) for x in off["par_mois"]])
            if nom == "essai_signaux":
                ch = etape2.chemins(nom, BON, "essai")
                tick, _ = rejouer_ticks.juger_fichiers(BON, periode, ch["decisions"], ch["table"])
                dire("rejeu au tick : la liste est bien celle des décisions", not [x for x in tick["raisons"] if "liste" in x or "refus" in x or "admis" in x],
                     {"tient": tick["tient_au_tick"], "rapide": tick["score_rapide"], "au tick": tick["score_au_tick"], "raisons": tick["raisons"]})
        m = etape2.mesures(BON, "2024-03", "2024-05")
        print("  mesures sur trois mois :", json.dumps({k: m[k] for k in ("cout_sur_sigma_median_recent", "minutes_ouvertes_par_jour", "devin")}, ensure_ascii=False))
        print("  capital :", json.dumps({k: v["raison"] for k, v in m["capital"]["hypotheses"].items()}, ensure_ascii=False))
        print(f"  mémoire au plus haut : {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} Go")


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
    essai_niveau()
    essai_zones()
    recent, etape2.RECENT = etape2.RECENT, "2020-03"            # le marché fabriqué s'arrête en juin 2020
    try:
        with monde_fabrique():
            print(f"(marché fabriqué prêt en {time.time() - t0:.0f} s, périodes jusqu'au {date_iso(acces._s('2020-06-30') // 86400)})")
            essai_liste_officielle()
            essai_ia()
            essai_capital()
            essai_classement()
            essai_tour()
    finally:
        etape2.RECENT = recent
    return _fin(t0, avant)


if __name__ == "__main__":
    sys.exit(main())
