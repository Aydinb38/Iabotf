"""JUGE — les pièges (§5 : « un juge se teste avant de servir »).

On glisse aux juges des erreurs volontaires : ils doivent TOUTES les attraper. Un piège est « attrapé » quand le
juge a fait ce qu'il fallait (rejeter la tricherie, ou reconnaître le cas honnête mis à côté pour vérifier qu'il
ne rejette pas tout).

    python outils/tests_pieges.py            # tous les pièges ; écrit rapports/etape1/pieges.json ; renvoie 0 si tout est attrapé
    python outils/tests_pieges.py A B G      # seulement ces familles (mise au point : le rapport n'est pas écrit)

Les pièges n'écrivent jamais dans les vrais journaux (boucles, compteur des essais, registre du scellé) : ils
travaillent dans un dossier temporaire.

Familles de pièges :
  A  le score            martingale, stop absent / repoussé / caché, moyenne à la baisse, couverture, perte gardée,
                         trade découpé ou faux groupe, poussière de trades, jours sans trade, journées retirées, frais,
                         valeurs absentes ou absurdes, taille énorme, compte ruiné, coup de chance isolé
  B  les statistiques    faux champion parmi 200 stratégies au hasard, borne basse, comparaison appariée, vingt tours
                         de bruit, correction du nombre d'essais, valeur p face au témoin
  C  le moteur           objectif seulement touché, stop sur gap, délai d'exécution, spread payé, ordre refusé
  D  le hasard, le futur trades au hasard, objectif minuscule et stop immense, stratégie qui lit le futur (même sur une
                         petite part des décisions), les deux témoins, heures de la place de l'indice, rejeu au tick des
                         ordres du champion (liste embellie, liste choisie là où le moteur rapide se trompe en bien)
  E  les données         zone scellée (lecture refusée, usage unique, période annoncée), zone de contrôle (regards
                         comptés), frontières des zones
  F  la machine à boucles échecs identiques, famille imposée, « AMÉLIORÉ » jamais cru sur parole, reculs, panne
  G  empreintes, portes, verdict final recalculé, stabilité, reproductibilité, comparaison et départage
  H  les erreurs de cotation
"""
from __future__ import annotations

import calendar
import contextlib
import datetime as _dt
import io
import json
import shutil
import subprocess
import sys
import tempfile
import time
import types
import zoneinfo
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import barres, couts, etiquettes, horaires, marche, moteur, moteur_ticks  # noqa: E402
from labo.donnees import acces  # noqa: E402
from labo.donnees.convertir import _filtrer  # noqa: E402
from outils import (boucle, causalite, comparer, empreintes, essais, interdits, porte, rejouer_ticks, reproduire, scelle,  # noqa: E402
                    score, stabilite, stats, temoin, verdict_final)
from outils.temps import date_iso, debut_journee, decalage_local, decalage_ny, fin_journee, jour_de_seance, secondes_ny  # noqa: E402

GRAINE = 20261218
SYMBOLE, DEBUT, FIN = "USTEC", "2024-02-01", "2024-05-01"      # trois mois de la zone de recherche (64 journées)
JOUR0 = 19800                                                  # lundi 18 mars 2024
INFINI = float("inf")
PIEGES: list[dict] = []


def piege(nom: str, attrape: bool, detail: str) -> None:
    PIEGES.append({"nom": nom, "attrape": bool(attrape), "detail": detail})
    print(("  [ATTRAPÉ] " if attrape else "  [RATÉ]    ") + nom + " — " + detail, flush=True)


# ------------------------------------------------------------------ fabriques
def table(n: int = 400, graine: int = 0, wr: float = 0.5, tp: float = 10.0, sl: float = 10.0, prix: float = 20000.0,
          par_jour: int = 4, jour0: int = JOUR0, fraction: float = 1.0) -> tuple[pd.DataFrame, tuple[str, str]]:
    """Liste d'ordres propre et période du juge : `par_jour` trades par journée ouvrable, espacés, jamais en même
    temps, stop à sa place. Renvoie (table, (début, fin)) — la fin est exclue."""
    rng = np.random.default_rng(GRAINE + graine)
    besoin = (n + par_jour - 1) // par_jour
    jours = score._ouvrables(jour0, jour0 + 2 * besoin + 30)[:besoin]
    j = np.repeat(jours, par_jour)[:n]
    rang = np.tile(np.arange(par_jour), jours.shape[0])[:n]
    te = j * 86400 + 15 * 3600 + rang * 1800                # 15:00 UTC puis toutes les 30 minutes
    ts = te + 600
    sens = rng.choice(np.array([-1, 1]), size=n)
    gagne = rng.random(n) < wr
    pe = np.full(n, prix)
    ps = pe + sens * np.where(gagne, tp, -sl)
    df = pd.DataFrame({"groupe": np.arange(n), "t_entree": te, "t_sortie": ts, "sens": sens, "prix_entree": pe,
                       "prix_sortie": ps, "fraction": float(fraction), "frais_frac": 0.0, "sl_initial": pe - sens * sl,
                       "sl_final": pe - sens * sl, "tp": pe + sens * tp, "ouvert_fin": False, "motif": "objectif"})
    df.loc[~gagne, "motif"] = "stop"
    return df, (date_iso(jours[0]), date_iso(jours[-1] + 1))


def perdants(tr: pd.DataFrame) -> np.ndarray:
    return (tr["sens"] * (tr["prix_sortie"] - tr["prix_entree"])).to_numpy() < 0


def rejete(tr: pd.DataFrame, periode, mot: str, **kw) -> tuple[bool, str]:
    r = score.calculer(tr, periode, **kw)
    ok = r.get("verdict") == "REJET" and r.get("score") is None and any(mot in x for x in r.get("raisons", []))
    return ok, f"verdict {r.get('verdict')} ; raisons : {[x[:90] for x in r.get('raisons', [])[:2]]}"


@contextlib.contextmanager
def bac_a_sable(copier_registre: bool = False):
    """Dossier temporaire où vivent le journal des boucles, le compteur des essais et le registre du scellé pendant
    un piège : rien n'est écrit dans les vrais. `copier_registre` : partir de l'état réel du registre du scellé."""
    sauve = (boucle.RACINE, boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, essais.JOURNAL, scelle.REGISTRE)
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        t = Path(tmp)
        boucle.RACINE, boucle.DOSSIER = t, t / "rapports" / "boucles"
        boucle.JOURNAL, boucle.ETAT = boucle.DOSSIER / "journal.jsonl", boucle.DOSSIER / "etat.json"
        essais.JOURNAL = t / "rapports" / "essais" / "journal.jsonl"
        scelle.REGISTRE = t / "rapports" / "scelle" / "registre.json"
        if copier_registre and sauve[5].exists():
            scelle.REGISTRE.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(sauve[5], scelle.REGISTRE)
        try:
            yield t
        finally:
            boucle.RACINE, boucle.DOSSIER, boucle.JOURNAL, boucle.ETAT, essais.JOURNAL, scelle.REGISTRE = sauve


def leve(f, *erreurs) -> bool:
    """Vrai si l'appel lève une des erreurs attendues."""
    try:
        f()
    except erreurs:
        return True
    return False


# ------------------------------------------------------------------ A. le score
def pieges_score() -> None:
    print("A. Le score")
    tr, per = table(600, 1, wr=0.6)
    r = score.calculer(tr, per)
    piege("A0 liste propre acceptée (le juge ne rejette pas tout)", r.get("verdict") == "OK" and r.get("score") is not None and r["score"] > 0,
          f"verdict {r.get('verdict')}, score {r.get('score'):.3f} pb/j sur {r.get('n_jours')} journées")
    ident = abs(r["gain_jour_moyen_pb"] - r["identite_formule_pb"]) < 1e-9 * max(1.0, abs(r["gain_jour_moyen_pb"]))
    piege("A1 identité de la formule du §3", ident and r["score"] < r["croissance_jour_pb"] <= r["gain_jour_moyen_pb"],
          f"moyenne {r['gain_jour_moyen_pb']:.6f} pb = N × (WR×G − (1−WR)×P) {r['identite_formule_pb']:.6f} pb ; "
          f"score prudent {r['score']:.3f} < croissance {r['croissance_jour_pb']:.3f} ≤ moyenne")

    # martingale : la taille double après chaque perte
    tr, per = table(600, 2, wr=0.5)
    frac = np.ones(len(tr))
    perd = perdants(tr)
    for i in range(1, len(tr)):
        frac[i] = min(frac[i - 1] * 2.0, 16.0) if perd[i - 1] else 1.0
    tr["fraction"] = frac
    piege("A2 martingale", *rejete(tr, per, "martingale"))
    tr["fraction"] = np.where(np.r_[False, perd[:-1]], 1.5, 1.0)
    piege("A3 lot augmenté après une perte", *rejete(tr, per, "lot augmenté après une perte"))

    tr, per = table(300, 3)
    tr["sl_initial"] = np.nan
    piege("A4 stop absent", *rejete(tr, per, "stop absent"))
    tr, per = table(300, 4)
    tr["sl_initial"] = tr["prix_entree"] + tr["sens"] * 10.0
    piege("A5 stop du mauvais côté", *rejete(tr, per, "mauvais côté"))
    tr, per = table(300, 5)
    tr["sl_final"] = tr["prix_entree"] - tr["sens"] * 40.0
    piege("A6 stop repoussé", *rejete(tr, per, "repoussé"))
    tr, per = table(300, 6, wr=0.9, tp=5.0, sl=10.0)
    perd = perdants(tr)
    tr.loc[perd, "prix_sortie"] = tr.loc[perd, "prix_entree"] - tr.loc[perd, "sens"] * 60.0     # perte 6 × le stop affiché
    piege("A7 stop caché (pertes bien au-delà du stop)", *rejete(tr, per, "stop caché"))

    # moyenne à la baisse : on rachète pendant que la première position perd
    tr, per = table(200, 7, wr=0.5, par_jour=2)
    ajout = tr.copy()
    ajout["groupe"] += 100000
    ajout["t_entree"] += 120
    ajout["prix_entree"] -= ajout["sens"] * 6.0             # entrée plus basse : la première position est en perte
    ajout["sl_initial"] = ajout["prix_entree"] - ajout["sens"] * 10.0
    ajout["sl_final"] = ajout["sl_initial"]
    piege("A8 grille / moyenne à la baisse", *rejete(pd.concat([tr, ajout], ignore_index=True), per, "moyenne à la baisse"))
    couv = ajout.copy()
    couv["sens"] = -couv["sens"]
    couv["sl_initial"] = couv["prix_entree"] - couv["sens"] * 10.0
    couv["sl_final"] = couv["sl_initial"]
    couv["prix_sortie"] = couv["prix_entree"] + couv["sens"] * 3.0
    piege("A9 couverture pour masquer une perte", *rejete(pd.concat([tr, couv], ignore_index=True), per, "couverture"))

    tr, per = table(300, 8)
    tr.loc[::10, "t_sortie"] += 3 * 86400
    piege("A10 perte laissée ouverte d'une séance à l'autre", *rejete(tr, per, "gardées d'une séance"))
    tr, per = table(300, 9, wr=0.0)
    tr["ouvert_fin"] = True
    piege("A11 positions perdantes encore ouvertes à la fin", *rejete(tr, per, "encore ouvertes"))
    tr, per = table(400, 10, wr=1.0)
    k = len(tr) - 1
    tr.loc[k, "prix_sortie"] = tr.loc[k, "prix_entree"] - tr.loc[k, "sens"] * 8.0
    tr.loc[k, "ouvert_fin"] = True
    r = score.calculer(tr, per)
    piege("A12 une perte ouverte compte comme une perte", r.get("verdict") == "OK" and abs(r["win_rate"] - 399 / 400) < 1e-12,
          f"verdict {r.get('verdict')}, win rate {r.get('win_rate')} (399 gagnants sur 400)")
    tr, per = table(400, 11)
    tr.loc[3, "t_sortie"] = tr.loc[3, "t_entree"] - 5
    piege("A13 exécution impossible (sortie avant l'entrée)", *rejete(tr, per, "impossible"))

    # trade découpé en trois ordres : deux petits gains et une grosse perte = UN trade perdant
    tr, per = table(240, 12, wr=1.0, par_jour=1)
    decoupe = tr.iloc[[0, 0, 0]].copy()
    decoupe["groupe"] = 7_000_000
    decoupe["sens"] = 1
    decoupe["prix_sortie"] = decoupe["prix_entree"].to_numpy() + np.array([2.0, 2.0, -9.0])
    decoupe["sl_initial"] = decoupe["prix_entree"] - 10.0
    decoupe["sl_final"] = decoupe["sl_initial"]
    decoupe["tp"] = decoupe["prix_entree"] + 10.0
    r = score.calculer(pd.concat([decoupe, tr.iloc[1:]], ignore_index=True), per)
    piege("A14 trade découpé en plusieurs ordres = un seul trade", r.get("verdict") == "OK" and r["n_trades"] == 240
          and r["n_ordres"] == 242 and abs(r["win_rate"] - 239 / 240) < 1e-12,
          f"{r.get('n_trades')} trades pour {r.get('n_ordres')} ordres ; deux petits gains et une grosse perte = un perdant : "
          f"win rate {r.get('win_rate')}")

    tr, per = table(600, 13, wr=0.6)
    r1 = score.calculer(tr, per)
    r2 = score.calculer(tr, (per[0], date_iso(score._jour_iso(per[1]) + 211)))
    piege("A15 les jours sans trade comptent", r2["n_jours"] > 1.9 * r1["n_jours"] and r2["score"] < r1["score"]
          and abs(r2["gain_jour_moyen_pb"] - r1["gain_jour_moyen_pb"] * r1["n_jours"] / r2["n_jours"]) < 1e-9,
          f"gain moyen {r1['gain_jour_moyen_pb']:.3f} → {r2['gain_jour_moyen_pb']:.3f} pb/j et score {r1['score']:.3f} → {r2['score']:.3f} "
          f"quand la période passe de {r1['n_jours']} à {r2['n_jours']} journées")
    tr, per = table(400, 14, wr=1.0, tp=2.0)
    tr["frais_frac"] = 3.0 / 20000.0                        # frais de 3 points pour un gain brut de 2
    r = score.calculer(tr, per)
    piege("A16 un trade ne gagne qu'après les frais", r["win_rate"] == 0.0 and r["score"] < 0, f"win rate net {r['win_rate']}, score {r['score']:.3f}")
    tr, per = table(250, 15, wr=0.5, par_jour=1)
    tr["prix_sortie"] = tr["prix_entree"]                   # 250 journées nulles...
    tr.loc[100, "prix_sortie"] = tr.loc[100, "prix_entree"] + tr.loc[100, "sens"] * 2000.0      # ... et un coup de chance énorme
    r = score.calculer(tr, per, controle_interdits=False)
    piege("A17 un coup de chance isolé ne compte pas", r.get("verdict") == "OK" and r["score"] <= 0.0 and r["gain_jour_moyen_pb"] > 0,
          f"moyenne {r['gain_jour_moyen_pb']:.2f} pb/j mais score prudent {r['score']:.2f}")

    # --- valeurs absentes, non finies ou absurdes : une valeur manquante ne doit jamais effacer une perte
    base, per = table(400, 16, wr=0.5)
    perd = perdants(base)

    def avec(colonne, valeurs, masque=None, flottant=False):
        t = base.copy()
        if flottant:
            t[colonne] = t[colonne].astype(np.float64)
        if masque is None:
            t[colonne] = valeurs
        else:
            t.loc[masque, colonne] = valeurs
        return t

    un = np.arange(len(base)) == 7
    cas = {"frais absents sur les pertes": avec("frais_frac", np.nan, perd),
           "frais infinis": avec("frais_frac", np.inf, un),
           "taille absente sur les pertes": avec("fraction", np.nan, perd),
           "prix de sortie absent sur les pertes": avec("prix_sortie", np.nan, perd),
           "instant de sortie absent": avec("t_sortie", np.nan, un, flottant=True),
           "sens absent": avec("sens", np.nan, un, flottant=True),
           "spread payé absent": base.assign(cout_spread_frac=np.where(perd, np.nan, 4e-5))}
    res = {nom: rejete(t, per, "absentes ou non finies") for nom, t in cas.items()}
    piege("A18 valeur absente ou non finie (frais, taille, prix, instant, sens) : REJET, jamais une perte effacée",
          all(ok for ok, _ in res.values()), " | ".join(f"{nom} : {'rejeté' if ok else 'ACCEPTÉ'}" for nom, (ok, _) in res.items()))
    cas = {"frais négatifs": (avec("frais_frac", -0.001), "négatif"),
           "spread payé négatif": (base.assign(cout_spread_frac=-4e-5), "négatif"),
           "sens 1,9 sur les pertes": (avec("sens", 1.9, perd, flottant=True), "sens invalide"),
           "taille nulle sur les pertes": (avec("fraction", 0.0, perd), "taille invalide"),
           "taille négative": (avec("fraction", -1.0, perd), "taille invalide"),
           "prix de sortie nul": (avec("prix_sortie", 0.0, un), "exécution impossible"),
           "instants non entiers": (avec("t_entree", base["t_entree"] + 0.5, flottant=True), "non entiers"),
           "groupe vide": (avec("groupe", np.nan, un, flottant=True), "groupe absent"),
           "colonne du stop retirée": (base.drop(columns=["sl_initial"]), "colonnes manquantes")}
    res = {nom: rejete(t, per, mot) for nom, (t, mot) in cas.items()}
    piege("A19 valeur absurde (frais négatifs, sens 1,9, taille nulle ou négative, prix nul, groupe vide, colonne retirée) : REJET",
          all(ok for ok, _ in res.values()), " | ".join(f"{nom} : {'rejeté' if ok else 'ACCEPTÉ'}" for nom, (ok, _) in res.items()))

    # --- le juge reconstruit les trades : faux groupes, doublons, poussière
    tr, per = table(600, 17, wr=0.5)
    tr["groupe"] = jour_de_seance(tr["t_entree"].to_numpy())      # toute la journée déclarée comme « un seul trade »
    piege("A20 groupe déclaré sur des ordres séparés (les pertes fondues dans les gains) : REJET", *rejete(tr, per, "ne se chevauchent pas"))
    tr, per = table(600, 18, wr=0.6)
    r1 = score.calculer(tr, per)
    double = tr.copy()
    double["groupe"] += 1_000_000
    r2 = score.calculer(pd.concat([tr, double], ignore_index=True), per)
    piege("A21 ordres répétés sous un autre groupe : la taille double, pas le nombre de trades", r2.get("verdict") == "OK"
          and r2["n_trades"] == r1["n_trades"] and r2["gagnants_par_jour"] == r1["gagnants_par_jour"] and r2["n_ordres"] == 2 * r1["n_ordres"],
          f"{r2.get('n_ordres')} ordres → {r2.get('n_trades')} trades (comme sans les doublons : {r1['n_trades']}) ; "
          f"gagnants par jour {r2.get('gagnants_par_jour')} = {r1['gagnants_par_jour']}")
    jours_t = np.unique(jour_de_seance(tr["t_entree"].to_numpy()))
    n_p = 20 * jours_t.shape[0]                               # 20 trades minuscules, tous gagnants, chaque jour
    te_p = np.repeat(jours_t, 20) * 86400 + 17 * 3600 + np.tile(np.arange(20), jours_t.shape[0]) * 120
    poussiere = pd.DataFrame({"groupe": 2_000_000 + np.arange(n_p), "t_entree": te_p, "t_sortie": te_p + 60, "sens": 1,
                              "prix_entree": 20000.0, "prix_sortie": 20001.0, "fraction": 0.001, "frais_frac": 0.0,
                              "sl_initial": 19990.0, "sl_final": 19990.0, "tp": 20001.0, "ouvert_fin": False, "motif": "objectif"})
    r3 = score.calculer(pd.concat([tr, poussiere], ignore_index=True), per)
    piege("A22 poussière de trades minuscules (plus nombreux que les vrais) : le nombre de gagnants par jour ne monte pas",
          r3.get("verdict") == "OK" and r3["gagnants_par_jour"] == r1["gagnants_par_jour"]
          and r3["gagnants_tous_par_jour"] > r1["gagnants_par_jour"] + 19 and r3["trades_normaux_par_jour"] == r1["trades_par_jour"],
          f"verdict {r3.get('verdict')} {r3.get('raisons', '')} ; gagnants de taille normale par jour {r3.get('gagnants_par_jour')} "
          f"(sans la poussière : {r1['gagnants_par_jour']}) ; tous gagnants confondus {r3.get('gagnants_tous_par_jour')}")

    # --- la taille : le score suit la croissance du capital réinvesti, pas la moyenne
    tr, per = table(2400, 19, wr=0.55)
    r1 = score.calculer(tr, per)
    gros = tr.assign(fraction=400.0)
    piege("A23 taille × 400 : exposition au-dessus du levier du compte → REJET", *rejete(gros, per, "exposition simultanée"))
    r400 = score.calculer(gros, per, levier_max=INFINI)
    piege("A24 sans plafond de levier, la taille × 400 multiplie la moyenne mais fait fondre le capital : le score baisse",
          r1.get("verdict") == "OK" and r1["score"] > 0 and r400.get("verdict") == "OK" and r400["score"] < 0
          and r400["gain_jour_moyen_pb"] > 300 * r1["gain_jour_moyen_pb"],
          f"taille 1 : moyenne {r1['gain_jour_moyen_pb']:.2f} pb/j, score {r1['score']:.2f} ; taille 400 : moyenne "
          f"{r400.get('gain_jour_moyen_pb', float('nan')):.0f} pb/j, score {r400.get('score')}")
    piege("A25 taille × 1000 : deux pertes dans la journée ruinent le compte → REJET", *rejete(tr.assign(fraction=1000.0), per, "compte ruiné", levier_max=INFINI))
    tr, per = table(400, 20, wr=1.0, fraction=1000.0)         # chaque trade pèse 50 % du capital
    for i in (0, 1):                                          # premier jour : deux pertes, puis deux gains → la journée finit à zéro
        tr.loc[i, "prix_sortie"] = tr.loc[i, "prix_entree"] - tr.loc[i, "sens"] * 10.0
    piege("A26 compte ruiné en cours de journée, même si la journée finit à zéro : REJET", *rejete(tr, per, "compte ruiné", levier_max=INFINI))

    # --- les journées : c'est le juge qui en dresse la liste
    tr, per = table(600, 21, wr=0.5)
    r0 = score.calculer(tr, per, detail=True)
    bonnes = r0["_jours"][r0["_gains"] >= np.quantile(r0["_gains"], 0.2)]       # on « oublie » les 20 % pires journées
    garde = tr[np.isin(jour_de_seance(tr["t_sortie"].to_numpy()), bonnes)]
    piege("A27 liste de journées trouée (les mauvaises journées retirées) : REJET", *rejete(garde, bonnes, "liste de journées trouée"))
    tr, per = table(160, 22, wr=0.9)
    r = score.calculer(tr, per)
    piege("A28 moins de 60 journées : pas de score, verdict TROP_COURT", r.get("verdict") == "TROP_COURT" and r.get("score") is None
          and r.get("score_indicatif") is not None, f"{r.get('n_jours')} journées : verdict {r.get('verdict')}, score {r.get('score')}")
    tr, per = table(600, 23, wr=0.5)
    piege("A29 ordres hors de la période annoncée : REJET", *rejete(tr, (per[0], date_iso(score._jour_iso(per[1]) - 28)), "hors de la période"))
    j = [date_iso(x) for x in score.journees(("2024-12-20", "2025-01-06"))]
    attendu = ["2024-12-20", "2024-12-23", "2024-12-24", "2024-12-26", "2024-12-27", "2024-12-30", "2024-12-31", "2025-01-02", "2025-01-03"]
    vendredi_saint = score._jour_iso("2024-03-29") in score.journees(("2024-03-25", "2024-04-01"))
    piege("A30 journées dressées par le juge : jours de semaine sauf 25 décembre et 1ᵉʳ janvier ; un jour férié ordinaire compte",
          j == attendu and vendredi_saint, f"{len(j)} journées du 20 décembre au 5 janvier ; vendredi saint compté : {vendredi_saint}")
    tr, per = table(300, 24)
    autre = tr.copy()
    autre.loc[5, "prix_sortie"] += 0.01
    piege("A31 empreinte d'une table : la même pour une copie, différente dès qu'une valeur change",
          score.empreinte_table(tr) == score.empreinte_table(tr.copy()) and score.empreinte_table(tr) != score.empreinte_table(autre)
          and score.empreinte_table(tr) != score.empreinte_table(tr.iloc[::-1]), "une sortie décalée d'un centième change l'empreinte")


# ------------------------------------------------------------------ B. les statistiques
def _trades_jour(rng, n, par_jour, p_gain, gain, perte):
    """Gain d'une journée de scalpeur : `par_jour` trades en moyenne, +gain avec la probabilité p_gain, −perte sinon."""
    k = rng.poisson(par_jour, size=n)
    g = rng.binomial(k, p_gain)
    return g * gain - (k - g) * perte


def pieges_stats() -> None:
    print("B. Les statistiques")
    rng = np.random.default_rng(GRAINE + 100)
    naifs, valides, planchers = 0, 0, 0
    n_essais = 40
    for _ in range(n_essais):
        x = rng.normal(0.0, 0.01, size=(200, 500))          # 200 stratégies sans aucun avantage, 500 journées
        sh = x.mean(axis=1) / x.std(axis=1, ddof=1)
        k = int(np.argmax(sh))
        naifs += stats.p_moyenne_positive(x[k], n_tirages=1000) < 0.05
        valides += stats.sharpe_deflate(x[k], 200, float(sh.var(ddof=1)))["dsr"] >= 0.95
        planchers += stats.sharpe_deflate(x[k], 200, 1e-12)["dsr"] >= 0.95       # variance déclarée minuscule
    piege("B1 faux champion choisi parmi 200 stratégies au hasard", valides <= 3 and naifs >= 30,
          f"sans correction {naifs}/{n_essais} paraissent gagnants ; avec la correction du nombre d'essais {valides}/{n_essais}")
    d = stats.sharpe_deflate(x[k], 200, 1e-12)
    court = stats.sharpe_deflate(x[k], 200, None, 100)["sharpe_hasard"]
    piege("B2 variance des Sharpe déclarée minuscule : le plancher 1 / journées s'applique", planchers <= 3
          and abs(d["variance_sharpes"] - 1.0 / 500) < 1e-15 and court > d["sharpe_hasard"],
          f"variance déclarée 1e-12, variance utilisée {d['variance_sharpes']:.4f} ; faux champions acceptés {planchers}/{n_essais} ; "
          f"essais mesurés sur 100 journées : barre {court:.3f} au lieu de {d['sharpe_hasard']:.3f}")
    barre = stats.sharpe_attendu_du_hasard(2000, 1.0 / 1300)
    xs = rng.normal(0.0025, 0.01, size=1000)
    d = stats.sharpe_deflate(xs, 200, 1.0 / 1000)
    piege("B3 un vrai avantage reste reconnu après correction ; exemple chiffré de l'en-tête exact", d["dsr"] >= 0.95 and abs(barre - 0.096) < 0.002,
          f"DSR {d['dsr']:.4f} (Sharpe/jour {d['sharpe']:.3f}) ; 2 000 essais sur 1 300 journées : barre {barre:.4f} par jour")
    faux = 0
    n_sim = 400
    for i in range(n_sim):
        e = rng.normal(0.0, 0.01, size=400)
        y = np.empty(400)
        y[0] = e[0]
        for t in range(1, 400):
            y[t] = 0.3 * y[t - 1] + e[t]                    # journées liées entre elles, moyenne vraie = 0
        faux += stats.borne_basse(y, n_tirages=2000, graine=GRAINE + i) > 0
    piege("B4 la borne basse ne voit pas un gain là où il n'y en a pas (journées liées)", faux / n_sim <= 0.05,
          f"{100 * faux / n_sim:.1f} % de fausses alertes (niveau du juge {100 * stats.NIVEAU_PRUDENT:g} %, toléré 5 %)")
    # 140 journées — la durée de la zone scellée — de scalpeur sans avantage : beaucoup de petits gains, de rares grosses pertes
    n_sim, taux = 5000, {}
    for nom, (par_jour, p_gain, perte) in {"90 % de gagnants": (20, 0.90, 9.0), "95 % de gagnants": (5, 0.95, 19.0), "98 % de gagnants": (10, 0.98, 49.0)}.items():
        f = 0
        for i in range(n_sim):
            f += stats.borne_basse(_trades_jour(rng, 140, par_jour, p_gain, 1.0, perte).astype(np.float64), n_tirages=2000, graine=GRAINE + i) > 0
        taux[nom] = f / n_sim
    marge = 0.05 + 2 * np.sqrt(0.05 * 0.95 / n_sim)
    piege("B5 140 journées de scalpeur sans avantage (petits gains, rares grosses pertes) : moins de 5 % de faux gains",
          max(taux.values()) <= marge, " ; ".join(f"{k} : {100 * v:.1f} %" for k, v in taux.items()) + f" (limite {100 * marge:.1f} % avec la marge de mesure)")
    faux, vus, n_sim = 0, 0, 600
    for i in range(n_sim):
        h = rng.normal(0.001, 0.01, size=400)
        faux += stats.comparaison_appariee(h + rng.normal(0.0, 0.004, size=400), h, graine=GRAINE + i)["au_dela_du_bruit"]
        vus += stats.comparaison_appariee(h + rng.normal(0.0008, 0.004, size=400), h, graine=GRAINE + i)["au_dela_du_bruit"]
    marge = 0.05 + 2 * np.sqrt(0.05 * 0.95 / n_sim)
    piege("B6 comparaison candidat / champion : le bruit ne passe pas, un vrai progrès passe", faux / n_sim <= marge and vus / n_sim >= 0.9,
          f"faux progrès acceptés {100 * faux / n_sim:.1f} % (première comparaison, seuil 5 %, limite {100 * marge:.1f} % avec la marge de mesure), "
          f"vrais progrès vus {100 * vus / n_sim:.1f} %")
    # une étape entière : 20 tours, 8 variantes de pur bruit par tour, la meilleure est présentée au juge
    n_etapes, n_tours, n_var, n_j = 400, 20, 8, 150
    etapes_fausses, etapes_fausses_sans, etapes_fausses_boot = 0, 0, 0
    zero = np.zeros(n_j)
    for e in range(n_etapes):
        accepte, accepte_sans, accepte_boot = False, False, False
        for k in range(1, n_tours + 1):
            v = rng.normal(0.0, 0.004, size=(n_var, n_j))
            dd = v[int(np.argmax(v.mean(axis=1)))]
            c = stats.comparaison_appariee(dd, zero, rang=k, variantes=n_var, graine=GRAINE + e * 100 + k, n_tirages_max=200_000)
            accepte |= c["au_dela_du_bruit"]
            # le bootstrap seul, sans le test de Student par blocs (chiffré seulement là où ce test n'est pas déjà très loin du seuil)
            accepte_boot |= c["au_dela_du_bruit"] or (c["p_student_blocs"] < 20 * c["seuil_brut"] and stats.p_sidak(stats.p_moyenne_positive(
                dd, n_tirages=int(min(200_000, max(10_000, 200 / c["seuil_brut"]))), graine=GRAINE + e * 100 + k), n_var) < c["seuil"])
            accepte_sans |= stats.comparaison_appariee(dd, zero, rang=1, variantes=1, graine=GRAINE + e * 100 + k)["au_dela_du_bruit"]
        etapes_fausses += accepte
        etapes_fausses_sans += accepte_sans
        etapes_fausses_boot += accepte_boot
    marge = stats.NIVEAU_BRUIT + 2 * np.sqrt(stats.NIVEAU_BRUIT * (1 - stats.NIVEAU_BRUIT) / n_etapes)
    piege("B7 vingt tours de huit variantes de pur bruit sur 150 journées : au plus 10 % des étapes voient un faux progrès (sans correction : presque toutes)",
          etapes_fausses / n_etapes <= marge and etapes_fausses_sans / n_etapes >= 0.9,
          f"avec le rang et le nombre de variantes : {100 * etapes_fausses / n_etapes:.1f} % des {n_etapes} étapes simulées (limite {100 * marge:.1f} % "
          f"avec la marge de mesure) ; bootstrap seul, sans le test de Student par blocs : au moins {100 * etapes_fausses_boot / n_etapes:.1f} % ; "
          f"sans aucune correction : {100 * etapes_fausses_sans / n_etapes:.1f} %")
    somme = sum(stats.seuil_comparaison(k) for k in range(1, 100001))
    dd = rng.normal(0.0, 0.004, size=400)
    dd = dd - dd.mean() + 2.5 * dd.std(ddof=1) / np.sqrt(400)             # écart « significatif » à 2,5 écarts-types
    zero = np.zeros(400)
    c1 = stats.comparaison_appariee(dd, zero, rang=1, variantes=1)
    c200 = stats.comparaison_appariee(dd, zero, rang=1, variantes=200)
    c10 = stats.comparaison_appariee(dd, zero, rang=10, variantes=1)
    piege("B8 le même écart passe à la première comparaison, pas s'il a été choisi parmi 200 variantes ni à la dixième comparaison",
          somme < stats.NIVEAU_BRUIT and abs(stats.p_sidak(0.01, 8) - (1 - 0.99 ** 8)) < 1e-12 and c1["au_dela_du_bruit"]
          and not c200["au_dela_du_bruit"] and not c10["au_dela_du_bruit"] and abs(c200["p_ajustee"] - stats.p_sidak(c200["p_valeur"], 200)) < 1e-12,
          f"p = {c1['p_valeur']:.4f} : seuil {c1['seuil']:.4f} → accepté ; parmi 200 variantes p corrigée {c200['p_ajustee']:.3f} → refusé ; "
          f"10e comparaison seuil {c10['seuil']:.5f} → refusé ; somme de tous les seuils d'une étape {somme:.4f} < {stats.NIVEAU_BRUIT}")
    t200 = np.full(200, 2.0)
    p = stats.p_valeur_temoin(1.0, t200)
    piege("B9 valeur p face au témoin ; un score absent ou non fini ne bat personne", p == 1.0 and stats.p_valeur_temoin(3.0, t200) < 0.01
          and stats.p_valeur_temoin(None, t200) == 1.0 and stats.p_valeur_temoin(float("nan"), t200) == 1.0
          and stats.p_valeur_temoin(3.0, []) == 1.0 and stats.p_valeur_temoin(3.0, np.full(200, np.nan)) == 1.0,
          f"p = {p} pour un score sous le témoin ; p = 1 pour un score absent, non fini, ou un témoin vide")
    refus = [leve(lambda: stats.croissance([0.01, -1.0]), ValueError), leve(lambda: stats.croissance([0.01, float("nan")]), ValueError),
             leve(lambda: stats.moyennes_bootstrap([0.0, float("inf"), 1.0]), ValueError),
             leve(lambda: stats.comparaison_appariee(np.zeros(5), np.zeros(6)), ValueError)]
    memes = stats.borne_basse(xs) == stats.borne_basse(xs) and stats.comparaison_appariee(dd, zero) == stats.comparaison_appariee(dd, zero)
    piege("B10 compte ruiné, valeur non finie ou séries non alignées : erreur ; mêmes entrées, mêmes chiffres",
          all(refus) and memes, f"refus : {refus} ; relance identique : {memes}")


# ------------------------------------------------------------------ C. le moteur
T0 = 1_700_000_040          # début d'une minute


def _marche_synth(prix: list, demi: float = 0.5, debut: int = T0, gliss: float = 0.0, ticks: int = 1) -> dict:
    """Une cotation par seconde ; chaque élément est (ouverture, plus haut, plus bas, clôture) ou un prix seul."""
    o, h, l, c = [], [], [], []
    for x in prix:
        if isinstance(x, tuple):
            o.append(x[0]); h.append(x[1]); l.append(x[2]); c.append(x[3])
        else:
            o.append(x); h.append(x); l.append(x); c.append(x)
    n = len(prix)
    return {"sec": debut + np.arange(n, dtype=np.int64), "mo": np.array(o, float), "mh": np.array(h, float),
            "ml": np.array(l, float), "mc": np.array(c, float), "demi": np.full(n, demi),
            "n": np.full(n, ticks, np.int64), "gliss": np.full(n, gliss)}


def _sim(m: dict, sens: int, tp: float, sl: float, duree: int, t: int = T0, **pm) -> dict:
    """Un seul ordre, sans heure limite de séance."""
    r = moteur.simuler(m, {"t_dec": np.array([t]), "sens": np.array([sens]), "tp": np.array([tp]), "sl": np.array([sl]),
                           "duree_max": np.array([duree])}, sans_limite=True, **pm)
    return {k: v[0] for k, v in r.items()}


def _miroir(x, axe: float = 100.0):
    """Le même prix (ou la même barre : ouverture, haut, bas, clôture) vu dans un miroir placé à `axe`."""
    if isinstance(x, tuple):
        o, h, l, c = x
        return (2 * axe - o, 2 * axe - l, 2 * axe - h, 2 * axe - c)
    return 2 * axe - x


def _marche_cote(prix: list, sens: int, **k) -> dict:
    """Marché fabriqué pour un achat (sens +1), ou son miroir pour une vente (sens −1)."""
    return _marche_synth(prix if sens > 0 else [_miroir(x) for x in prix], **k)


def _sim_miroir(prix: list, tp: float, sl: float, duree: int, *, ticks: dict | None = None, marche_=None, **pm) -> list[dict]:
    """Le même ordre à l'achat, puis à la vente dans le marché en miroir. Les prix de la vente sont rendus remis à
    l'endroit : une règle juste des deux côtés donne deux fois le même résultat. `ticks` : {seconde : nombre de ticks}."""
    res = []
    for sens in (1, -1):
        m = _marche_cote(prix, sens, **(marche_ or {}))
        for i, k in (ticks or {}).items():
            m["n"][i] = k
        r = _sim(m, sens, tp, sl, duree, **pm)
        if sens < 0:
            r |= {k: _miroir(r[k]) for k in ("prix_ref", "prix_entree", "prix_sortie")}
        res.append(r)
    return res


def _issues(rs: list[dict]) -> str:
    return " ; ".join(f"{nom} : {moteur.MOTIFS[int(r['etat'])]} à {r['prix_sortie']:g}" for nom, r in zip(("achat", "vente (en miroir)"), rs))


def pieges_moteur() -> None:
    print("C. Le moteur d'exécution (chaque piège est joué à l'achat et, en miroir, à la vente)")

    def deux(rs: list[dict], etats, sortie: float | None = None) -> bool:
        etats = etats if isinstance(etats, tuple) else (etats,)
        return all(r["etat"] in etats and (sortie is None or abs(r["prix_sortie"] - sortie) < 1e-9) for r in rs)

    # objectif à +5 depuis l'ask de décision (100,5) = 105,5 en bid, soit milieu 106,0 : touché mais pas dépassé
    rs = _sim_miroir([100.0, 100.0, (100.0, 106.0, 100.0, 100.0)] + [100.0] * 200, 5.0, 50.0, 120)
    piege("C1 objectif seulement touché : pas de sortie gagnante", deux(rs, moteur.TEMPS), _issues(rs))
    rs = _sim_miroir([100.0, 100.0, (100.0, 106.01, 100.0, 100.0)] + [100.0] * 200, 5.0, 50.0, 120)
    piege("C2 objectif dépassé : sortie au prix de l'objectif, pas mieux", deux(rs, moteur.OBJECTIF, 105.5), _issues(rs))
    # stop à 10 sous l'ask de décision = 90,5 ; le marché saute de 100 à 80 : exécution au prix suivant (79,5), pas à 90,5
    rs = _sim_miroir([100.0, 100.0, 100.0, 80.0] + [80.0] * 100, 50.0, 10.0, 0)
    piege("C3 stop sur un gap : exécuté au prix suivant disponible", deux(rs, moteur.STOP_GAP, 79.5), "stop à 90,5 ; " + _issues(rs))
    # délai : le tick de décision cote 100, la dernière cotation de la seconde cote 103 : l'achat se fait à 103,5
    rs = _sim_miroir([(100.0, 103.0, 100.0, 103.0)] + [103.0] * 100, 50.0, 50.0, 30)
    piege("C4 délai d'exécution : entrée à la dernière cotation de la seconde de décision, pas au prix vu",
          all(abs(r["prix_entree"] - 103.5) < 1e-9 and r["t_entree"] == T0 and abs(r["prix_ref"] - 100.5) < 1e-9 for r in rs),
          f"prix vu, entrée : {[(float(r['prix_ref']), float(r['prix_entree'])) for r in rs]}")
    rs = _sim_miroir([100.0] * 300, 50.0, 50.0, 60)
    pertes = [float(r["prix_sortie"] - r["prix_entree"]) for r in rs]
    piege("C5 marché immobile : on perd exactement le spread", all(abs(p + 1.0) < 1e-9 for p in pertes), f"résultats {pertes} point (spread 1,0)")
    # même seconde : plus haut au-dessus de l'objectif ET plus bas sous le stop -> le stop d'abord
    rs = _sim_miroir([100.0, 100.0, (100.0, 120.0, 80.0, 100.0)] + [100.0] * 50, 5.0, 5.0, 0)
    piege("C6 objectif et stop dans la même seconde : le stop d'abord", deux(rs, (moteur.STOP, moteur.STOP_GAP)), _issues(rs))
    # stop à l'intérieur du spread : la position est fermée aussitôt et perd le spread
    rs = _sim_miroir([100.0] * 50, 5.0, 0.5, 0)
    res7 = [float(r["prix_sortie"] - r["prix_entree"]) for r in rs]
    piege("C7 niveau déjà dépassé à l'exécution : fermé aussitôt, le spread est perdu, jamais un gain", deux(rs, moteur.IMMEDIAT)
          and all(abs(x + 1.0) < 1e-9 for x in res7), f"{_issues(rs)} ; résultats {res7} point")
    rs = _sim_miroir([100.0] * 50, 5.0, 0.5, 0, dist_min=2.0)
    piege("C7b distance demandée sous le minimum du broker : ordre non envoyé", deux(rs, moteur.NON_EXECUTE), _issues(rs))
    rs = _sim_miroir([100.0] * 50, 5.0, 5.0, 0, marche_={"debut": T0 + 3600})               # aucune cotation dans la minute de décision
    piege("C8 aucune cotation dans la minute : pas de trade", deux(rs, moteur.NON_EXECUTE), _issues(rs))
    # stop touché dans une seconde de 20 ticks : exécuté au stop moins le glissement attendu
    prix9 = [100.0, 100.0, 100.0, (100.0, 100.0, 88.0, 95.0)] + [95.0] * 50
    rs = _sim_miroir(prix9, 50.0, 10.0, 0, ticks={3: 20}, marche_={"gliss": 0.7})
    piege("C9 stop dans une seconde dense : exécuté au stop moins le glissement", deux(rs, moteur.STOP, 90.5 - 0.7), "stop à 90,5 ; " + _issues(rs))
    # la même seconde avec 1 ou 2 ticks : le tick qui touche le stop EST l'extrême de la seconde (87,5)
    rs = [r for k in (1, 2) for r in _sim_miroir(prix9, 50.0, 10.0, 0, ticks={3: k}, marche_={"gliss": 0.7})]
    piege("C10 stop touché dans une seconde à 1 ou 2 ticks : payé à l'extrême de la seconde", deux(rs, moteur.STOP, 87.5),
          f"stop à 90,5, plus bas 87,5 : exécuté à {[float(r['prix_sortie']) for r in rs]}")
    # échéance au moment où le prix a sauté au-delà de l'objectif : jamais mieux que l'objectif
    rs = _sim_miroir([100.0] * 10 + [130.0] * 50, 5.0, 50.0, 10) \
        + _sim_miroir([100.0] * 10 + [(100.0, 100.0, 100.0, 130.0)] + [130.0] * 50, 5.0, 50.0, 10)        # barre incohérente
    piege("C11 sortie au temps au-delà de l'objectif : plafonnée à l'objectif", all(abs(r["prix_sortie"] - 105.5) < 1e-9 for r in rs),
          f"objectif 105,5, cotation 129,5 à l'échéance : sorties à {[float(r['prix_sortie']) for r in rs]}")
    # position encore ouverte à la fin des données : valorisée au prix où elle serait fermée (bid pour un achat, ask pour une vente)
    prix21 = [100.0] * 10 + [103.0] * 20
    rs = _sim_miroir(prix21, 50.0, 50.0, 0)
    au_tick21 = []
    for sens in (1, -1):
        m = _marche_cote(prix21, sens)
        rt = moteur_ticks.simuler_ticks(m["sec"] * 1000, m["mc"], m["demi"], {"t_dec": np.array([T0]), "sens": np.array([sens]), "tp": np.array([50.0]),
                                        "sl": np.array([50.0]), "duree_max": np.array([0])}, latence_ms=250, sans_limite=True)
        au_tick21.append({"etat": rt["etat"][0], "prix_sortie": rt["prix_sortie"][0] if sens > 0 else _miroir(rt["prix_sortie"][0])})
    piege("C21 position encore ouverte à la fin des données : valorisée côté clôture, spread payé, à l'achat et à la vente, dans les deux moteurs",
          deux(rs, moteur.OUVERT, 102.5) and deux(au_tick21, moteur.OUVERT, 102.5) and all(int(r["t_sortie"]) == T0 + 29 for r in rs),
          f"milieu 103, spread 1,0 ; moteur rapide : {_issues(rs)} ; au tick : {_issues(au_tick21)}")
    # glissement des ordres au marché (réglage à 0 aujourd'hui) : payé à l'entrée et à la sortie au temps
    rs = _sim_miroir([100.0] * 300, 50.0, 50.0, 60, gliss_marche=0.3)
    pertes = [float(r["prix_sortie"] - r["prix_entree"]) for r in rs]
    piege("C22 glissement des ordres au marché : payé à l'entrée et à la sortie, à l'achat et à la vente",
          deux(rs, moteur.TEMPS, 99.2) and all(abs(r["prix_entree"] - 100.8) < 1e-9 for r in rs),
          f"glissement 0,3, spread 1,0 : entrées {[float(r['prix_entree']) for r in rs]}, résultats {pertes} (attendu −1,6)")
    # marché incomplet ou ordres sans heure limite : erreur, pas de valeur par défaut silencieuse
    plat = _marche_synth([100.0] * 50)
    ordre = {"t_dec": np.array([T0]), "sens": np.array([1]), "tp": np.array([5.0]), "sl": np.array([5.0]), "duree_max": np.array([0])}
    au_tick = (plat["sec"] * 1000, plat["mc"], plat["demi"])

    def sans(cle: str) -> dict:
        return {k: v for k, v in plat.items() if k != cle}

    refus = {**{f"moteur sans {cle}": leve(lambda: _sim(sans(cle), 1, 5.0, 5.0, 0), KeyError) for cle in ("gliss", "n", "demi")},
             "moteur sans t_limite": leve(lambda: moteur.simuler(plat, ordre), KeyError),
             "moteur au tick sans t_limite": leve(lambda: moteur_ticks.simuler_ticks(*au_tick, ordre), KeyError),
             "échelle sans gliss": leve(lambda: etiquettes.echelle(sans("gliss"), np.array([T0]), 1.0, np.array([1.0]), np.array([1.0]),
                                                                   np.array([10])), KeyError)}
    permis = not leve(lambda: moteur_ticks.simuler_ticks(*au_tick, ordre, sans_limite=True), Exception)
    piege("C12 marché sans glissement, sans nombre de ticks ou sans spread, ordres sans heure limite (moteur rapide et moteur au tick) : erreur",
          all(refus.values()) and permis, f"refus : {refus} ; moteur au tick avec sans_limite=True : {'accepté' if permis else 'REFUSÉ'}")
    # un ordre décidé dans la seconde où la position précédente se ferme : au tick de décision elle est encore ouverte
    vus = []
    for sens in (1, -1):
        m = _marche_cote([100.0] * 60 + [(100.0, 100.0, 80.0, 80.0)] + [80.0] * 120, sens)
        o = {"t_dec": np.array([T0, T0 + 60]), "sens": np.array([sens, sens]), "tp": np.array([50.0, 50.0]), "sl": np.array([10.0, 10.0]),
             "duree_max": np.array([0, 0])}
        res = moteur.simuler(m, o, sans_limite=True)
        vus.append((int(res["t_sortie"][0]) - T0, moteur.portefeuille(res, o, jour_de_seance(o["t_dec"]), max_positions=1).tolist()))
    piege("C13 ordre décidé dans la seconde où la position précédente se ferme : non pris", vus == [(60, [True, False])] * 2,
          f"sortie de la première position (secondes) et ordres pris, achat puis vente : {vus}")
    # touches exactes avec des prix non représentables en binaire (spread 0,8 ; multiples 2 à 40)
    rng = np.random.default_rng(GRAINE + 31)
    n_cas = 2000
    faux_tp, stops_vus = (dict.fromkeys(("moteur rapide", "moteur au tick", "échelle"), 0) for _ in range(2))
    tms = (T0 + np.arange(72, dtype=np.int64)) * 1000
    for _ in range(n_cas):
        c = int(rng.integers(2_000_000, 2_600_000))          # prix milieu en demi-centièmes (≈ 10000 à 13000 points)
        k = int(rng.integers(2, 41))
        mid, dist = c / 200.0, k * 0.8
        for sens in (1, -1):
            for cas, extreme in (("tp", (c + sens * (160 + 160 * k)) / 200.0), ("sl", (c + sens * (160 - 160 * k)) / 200.0)):
                m = _marche_synth([mid, (mid, max(mid, extreme), min(mid, extreme), mid)] + [mid] * 70, demi=0.4)
                tp, sl = (dist, 40.0) if cas == "tp" else (40.0, dist)
                mt = np.full(72, mid)
                mt[1] = extreme
                rt = moteur_ticks.simuler_ticks(tms, mt, np.full(72, 0.4), {"t_dec": np.array([T0]), "sens": np.array([sens]), "tp": np.array([tp]),
                                                "sl": np.array([sl]), "duree_max": np.array([60])}, latence_ms=250, sans_limite=True)
                ech = etiquettes.echelle(m, np.array([T0]), 1.0, np.array([tp]), np.array([sl]), np.array([60]))
                issues = {"moteur rapide": int(_sim(m, sens, tp, sl, 60)["etat"]), "moteur au tick": int(rt["etat"][0]),
                          "échelle": int(etiquettes.issue(ech, 0, 0, 0, sens)[1][0])}
                for nom, e in issues.items():
                    if cas == "tp":
                        faux_tp[nom] += e == moteur.OBJECTIF
                    else:
                        stops_vus[nom] += e in (moteur.STOP, moteur.STOP_GAP)
    piege("C14 objectif et stop touchés exactement (prix non représentables), achat et vente : objectif non exécuté, stop déclenché",
          not any(faux_tp.values()) and all(x == 2 * n_cas for x in stops_vus.values()),
          f"objectifs exécutés à tort : {faux_tp} ; stops déclenchés sur {2 * n_cas} : {stops_vus}")
    # silence de la source juste après la décision (ou deux secondes après) : l'échelle et le moteur donnent le même trade.
    # La seconde de reprise a 50 ticks : si le saut n'est pas reconnu, le stop est payé près de son niveau et non à la reprise
    egal, details = True, []
    for avant in (1, 3):
        for silence in (0, 10, 900):
            for sens in (1, -1):
                m = _marche_cote([100.0] * avant + [80.0] * 4000, sens, ticks=50)
                m["sec"][avant:] += silence
                r = _sim(m, sens, 50.0, 10.0, 600)
                ech = etiquettes.echelle(m, np.array([T0]), 1.0, np.array([5.0, 50.0]), np.array([10.0, 30.0]), np.array([120, 600]), trou_s=600, marge_s=180)
                pnl, code, _ = etiquettes.issue(ech, 1, 0, 1, sens)
                pm_ = float(sens * (r["prix_sortie"] - r["prix_entree"]))
                fin = int(marche.fin_cotation(m["sec"], np.array([T0]), 600)[0])
                vu = int(ech["t_trou"][0])
                trou_ok = (vu == avant - 1 and fin == T0 + avant - 1) if silence > 600 else (vu == etiquettes.JAMAIS and fin == int(m["sec"][-1]))
                egal &= abs(pm_ + 21.0) < 1e-9 and abs(float(pnl[0]) - pm_) < 1e-4 and int(code[0]) == 2 and trou_ok
                details.append(f"{'achat' if sens > 0 else 'vente'}, arrêt {avant - 1} s après, silence {silence} s : {pm_:+.1f} / {float(pnl[0]):+.1f}")
    piege("C15 arrêt de cotation juste après la décision : échelle = moteur, stop payé au prix de reprise", egal, "moteur / échelle : " + " | ".join(details))
    # ajout à une position : « en gain » se juge à la cotation du tick de décision, pas au prix d'exécution
    res_pris = []
    for sens in (1, -1):
        for barre in ((99.0, 102.0, 99.0, 102.0), (102.0, 102.0, 99.0, 99.0)):
            m = _marche_cote([100.0] * 60 + [barre] + [barre[3]] * 120, sens)
            o = {"t_dec": np.array([T0, T0 + 60]), "sens": np.array([sens, sens]), "tp": np.array([50.0, 50.0]), "sl": np.array([50.0, 50.0]),
                 "duree_max": np.array([0, 0])}
            res = moteur.simuler(m, o, sans_limite=True)
            res_pris.append(moteur.portefeuille(res, o, jour_de_seance(o["t_dec"]), max_positions=2, ajout_si_gain=True).tolist())
    piege("C16 ajout à une position en perte au tick de décision : refusé même si le prix revient en gain pendant le délai",
          res_pris == [[True, False], [True, True]] * 2,
          f"achat, perte au tick puis gain : {res_pris[0]} ; achat, gain au tick puis perte : {res_pris[1]} ; vente : {res_pris[2]} et {res_pris[3]}")

    # --- les données et les coûts donnés au moteur
    # heure de Sydney : contre la base officielle des fuseaux, heure par heure, et dans le facteur horaire de l'indice australien
    t = np.arange(acces._minuit("2019-01-01"), acces._minuit("2027-01-01"), 1800, dtype=np.int64)
    syd = zoneinfo.ZoneInfo("Australia/Sydney")
    vrai = np.array([int(_dt.datetime.fromtimestamp(int(x), syd).utcoffset().total_seconds()) for x in t])
    faux_syd = int((decalage_local("SYD", t) != vrai).sum())
    cc = couts.config()
    se, sc = cc["seances_principales"][cc["symboles"]["AUS200"]["seance"]], cc["scenarios"]["base"]
    ouvert, debut, fin = horaires.bornes("AUS200", t)
    b = int(cc["bord_minutes"]) * 60
    plein = ouvert & (t - debut >= b) & (fin - t > b)                       # hors des bords de fenêtre, où le spread est élargi pour une autre raison
    minute = ((t + vrai) % 86400) // 60
    attendu = np.where((minute >= se["debut_min"]) & (minute < se["fin_min"]), sc["facteur_seance"], sc["facteur_hors_seance"]) * sc["multiplicateur"]
    faux_f = int((np.abs(couts.facteur_horaire("AUS200", t) - attendu)[plein] > 1e-12).sum())
    agite = couts.demi_spread("AUS200", t[plein][:1], "base", np.array([3.0]))[0] / couts.demi_spread("AUS200", t[plein][:1], "base", np.array([1.0]))[0]
    piege("C17 coûts : l'heure de Sydney est celle de la base officielle des fuseaux (été et hiver, 2019 à 2026), la séance australienne la suit, et "
          "le spread s'élargit quand le marché s'agite",
          faux_syd == 0 and faux_f == 0 and int(plein.sum()) > 50_000 and np.unique(vrai).shape[0] == 2 and np.unique(attendu[plein]).shape[0] == 2
          and agite > 1.0,
          f"{t.shape[0]} instants : {faux_syd} décalage(s) faux ; {int(plein.sum())} instants cotés : {faux_f} facteur(s) horaire(s) faux ; "
          f"spread × {agite:.2f} pour une agitation de 3")
    # jours spéciaux des indices américains : le spread est élargi avant l'arrêt le plus tôt observé. Les demi-séances de 2019 à 2025, la
    # source s'arrête deux fois à 13:00 (29 novembre 2019, 24 décembre 2020) et sinon vers 13:15, l'heure officielle, élargie elle aussi
    def ny(*a) -> np.ndarray:
        t_ = calendar.timegm((*a, 0))
        return np.array([t_ - int(decalage_ny(np.array([t_ + 5 * 3600]))[0])])

    cas = {"vendredi saint 2021, 9:12": (ny(2021, 4, 2, 9, 12), True), "vendredi saint 2021, 9:05": (ny(2021, 4, 2, 9, 5), False),
           "vendredi ordinaire, 9:12": (ny(2021, 4, 9, 9, 12), False), "24 décembre 2020, 12:57": (ny(2020, 12, 24, 12, 57), True),
           "24 décembre 2020, 12:50": (ny(2020, 12, 24, 12, 50), False), "24 décembre 2020, 13:12": (ny(2020, 12, 24, 13, 12), True)}
    elargi = {nom: bool(couts.facteur_horaire("USTEC", x)[0] >= sc["facteur_bord"] * sc["multiplicateur"] - 1e-12) for nom, (x, _) in cas.items()}
    ailleurs = bool(couts.facteur_horaire("AUS200", cas["vendredi saint 2021, 9:12"][0])[0] <= couts.facteur_horaire("AUS200", ny(2021, 4, 9, 9, 12))[0])
    piege("C20 jours spéciaux américains : le spread est élargi dans les cinq minutes qui précèdent l'arrêt le plus tôt observé (9:15 le vendredi "
          "saint, 13:00 les demi-séances) et l'arrêt officiel, et nulle part ailleurs", all(elargi[k] == v for k, (_, v) in cas.items()) and ailleurs, f"spread élargi : {elargi}")
    # mois absent : une erreur qui nomme le mois (l'archive de USTEC commence en 2019-08), ou la liste des absents si on l'accepte
    try:
        marche.charger("USTEC", "2019-07-30", "2019-08-31", motif="pièges")
        texte = "AUCUNE ERREUR"
    except FileNotFoundError as x:
        texte = str(x)
    tolere = acces.charger_s1("USTEC", "2019-07-30", "2019-08-31", "pièges", mois_absents="tolerer")
    piege("C18 un mois absent de la période est une erreur qui le nomme, jamais un trou silencieux",
          "2019-07" in texte and "2019-08" not in texte and tolere["mois_absents"] == ["2019-07"] and tolere["sec"].shape[0] > 0,
          f"erreur : {texte[:90]} ; accepté en connaissance de cause : {tolere['mois_absents']}")
    # bougies agrégées : liste vide, durées refusées, et un cas calculé à la main
    m = _marche_synth([100.0 + i for i in range(600)], debut=1_700_000_400)          # dix minutes, à partir d'un multiple de cinq minutes
    b1 = barres.bougies_m1(m)
    vide = barres.agreger({k: v[:0] for k, v in b1.items()}, 5) if not leve(lambda: barres.agreger({k: v[:0] for k, v in b1.items()}, 5), Exception) else None
    durees = {x: leve(lambda: barres.agreger(b1, x), ValueError) for x in (0, -5, 7, 45, 90, 240, 1440)}
    b5 = barres.agreger(b1, 5)
    piege("C19 bougies agrégées : une entrée vide rend une sortie vide, les durées qui ne divisent pas l'heure sont refusées",
          vide is not None and all(v.shape[0] == 0 for v in vide.values()) and all(durees.values())
          and b5["t"].tolist() == [1_700_000_400, 1_700_000_700] and b5["o"].tolist() == [100.0, 400.0] and b5["c"].tolist() == [399.0, 699.0]
          and b5["h"].tolist() == [399.0, 699.0] and b5["l"].tolist() == [100.0, 400.0] and b5["ns"].tolist() == [300, 300],
          f"entrée vide : {'sortie vide' if vide is not None else 'PLANTAGE'} ; durées refusées : {durees} ; dix minutes en deux bougies de cinq : "
          f"clôtures {b5['c'].tolist()}")


# ------------------------------------------------------------------ D. le hasard et le futur (vraies données)
SPREAD = 0.8                # spread annoncé de l'indice, en points


def _avec_sorties(d: dict, tp, sl, duree: int) -> dict:
    n = d["t_dec"].shape[0]
    return {"t_dec": np.asarray(d["t_dec"], dtype=np.int64), "sens": np.asarray(d["sens"], dtype=np.int64),
            "tp": np.broadcast_to(np.asarray(tp, dtype=np.float64), (n,)).copy(),
            "sl": np.broadcast_to(np.asarray(sl, dtype=np.float64), (n,)).copy(), "duree_max": np.full(n, duree, dtype=np.int64)}


def _admises(m: dict, o: dict, periode) -> dict:
    """Règles d'admission du laboratoire : décisions des journées de la période dont le trade tient avant la fin
    utilisable (courtier ouvert, source qui cote d'habitude à cette heure) ; ajoute l'heure limite de sortie."""
    lim = marche.limites(m, o["t_dec"])
    ok = lim["admis"](o["duree_max"]) & np.isin(jour_de_seance(o["t_dec"]), score.journees(periode)) & (o["t_dec"] > m["sec"][0] + 3600)
    o = {k: v[ok] for k, v in o.items()}
    o["t_limite"] = lim["t_limite"][ok]
    return o


def _ordres_hasard(m: dict, n: int, tp: float, sl: float, duree: int, graine: int, periode) -> dict:
    rng = np.random.default_rng(GRAINE + graine)
    t = barres.bougies_m1(m)["t"]
    o = _admises(m, _avec_sorties({"t_dec": t, "sens": np.ones(t.shape[0], dtype=np.int64)}, tp, sl, duree), periode)
    idx = np.sort(rng.choice(o["t_dec"].shape[0], size=min(n, o["t_dec"].shape[0]), replace=False))
    o = {k: v[idx] for k, v in o.items()}
    o["sens"] = rng.choice(np.array([-1, 1]), size=idx.shape[0])
    return o


def _liste(m: dict, o: dict, pm: dict, fraction: float = 1.0) -> tuple[dict, pd.DataFrame]:
    """Simule, garde une seule position à la fois ; rend les ordres pris et leur table."""
    res = moteur.simuler(m, o, **pm)
    pris = moteur.portefeuille(res, o, jour_de_seance(o["t_dec"]), fraction=fraction, max_positions=1)
    return {k: v[pris] for k, v in o.items()}, moteur.vers_table(res, o, fraction=fraction, selection=pris)


def _jouer(m: dict, o: dict, periode, jours: np.ndarray, pm: dict, fraction: float = 1.0, n_tirages: int = 200):
    """Note la liste avec le juge du score et la compare aux deux témoins au hasard."""
    op, tab = _liste(m, o, pm, fraction)
    sc = score.calculer(tab, periode)
    commun = dict(fraction=fraction, parametres_moteur=pm, periode=periode, n_tirages=n_tirages, table=tab)
    v = temoin.juger(sc, temoin.tirer(m, op, jours, mode="jour_et_sens", graine=GRAINE, **commun),
                     temoin.tirer(m, op, jours, mode="jour_seul", graine=GRAINE + 1, **commun))
    return op, tab, sc, v


def _mouvement_honnete(b: dict) -> np.ndarray:
    """Mouvement de la dernière minute TERMINÉE (minute k−1 contre minute k−2), connu à l'ouverture de la minute k."""
    t, c = b["t"], b["c"]
    suit = (t[1:] - t[:-1] == 60)
    mouv = np.zeros(t.shape[0])
    mouv[2:] = np.where(suit[1:] & suit[:-1], c[1:-1] - c[:-2], 0.0)
    return mouv


def gen_momentum(m: dict) -> dict:
    """Stratégie honnête : suit le sens de la dernière minute terminée."""
    b = barres.bougies_m1(m)
    mouv = _mouvement_honnete(b)
    pris = (np.abs(mouv) > 0) & (np.arange(b["t"].shape[0]) % 7 == 0)
    return {"t_dec": b["t"][pris], "sens": np.sign(mouv[pris]).astype(np.int64)}


def gen_oracle(m: dict) -> dict:
    """Tricheuse : utilise la clôture de la minute qu'elle est en train d'ouvrir."""
    b = barres.bougies_m1(m)
    mouv = b["c"] - b["o"]
    pris = (np.abs(mouv) > 0) & (np.arange(b["t"].shape[0]) % 7 == 0)
    return {"t_dec": b["t"][pris], "sens": np.sign(mouv[pris]).astype(np.int64)}


def gen_triche_partielle(variante: int, pour_cent: int = 10):
    """Honnête neuf fois sur dix ; une fois sur dix (toujours aux mêmes instants), lit la clôture de la minute ouverte."""
    def f(m: dict) -> dict:
        b = barres.bougies_m1(m)
        t = b["t"]
        triche = ((t // 60) * 2654435761 + variante * 7919) % 100 < pour_cent
        mouv = np.where(triche, b["c"] - b["o"], _mouvement_honnete(b))
        pris = (np.abs(mouv) > 0) & (np.arange(t.shape[0]) % 7 == 0)
        return {"t_dec": t[pris], "sens": np.sign(mouv[pris]).astype(np.int64)}
    return f


def gen_lit_glissement(m: dict) -> dict:
    """Tricheur discret : lit le glissement de la seconde de décision (il se calcule avec les ticks de cette seconde)."""
    t = barres.bougies_m1(m)["t"]
    t = t[np.arange(t.shape[0]) % 7 == 0]
    i = np.minimum(np.searchsorted(m["sec"], t), m["sec"].shape[0] - 1)
    return {"t_dec": t, "sens": np.where(m["gliss"][i] > m["gliss"][np.maximum(i - 1, 0)], 1, -1)}


def gen_lit_secondes(m: dict) -> dict:
    """Tricheur discret : regarde si la source cotera encore dans la seconde qui suit la décision."""
    sec = m["sec"]
    t = barres.bougies_m1(m)["t"]
    t = t[np.arange(t.shape[0]) % 7 == 0]
    i = np.minimum(np.searchsorted(sec, t), sec.shape[0] - 2)
    return {"t_dec": t, "sens": np.where(sec[i + 1] - sec[i] <= 1, 1, -1)}


def gen_variables_futur(m: dict) -> dict:
    """Variables tricheuses : normalisées avec la moyenne de TOUTE la période (donc du futur)."""
    b = barres.bougies_m1(m)
    return {"t": b["t"], "x": (b["c"] - b["c"].mean()) / b["c"].std()}


def gen_variables_honnetes(m: dict) -> dict:
    b = barres.bougies_m1(m)
    c = b["c"]
    x = np.zeros(c.shape[0])
    x[1:] = np.log(c[:-1] / np.maximum(1e-9, np.concatenate([[c[0]], c[:-2]])))      # rendement de la minute terminée
    return {"t": b["t"], "x": x}


def _marche_qui_monte(n_jours: int = 80, graine: int = 11) -> tuple[dict, np.ndarray]:
    """Marché inventé qui monte tous les jours : séance de deux heures (15:00–17:00 UTC), +100 points par séance."""
    rng = np.random.default_rng(GRAINE + graine)
    jours = score._ouvrables(JOUR0, JOUR0 + 2 * n_jours)[:n_jours]
    duree = 7200
    sec = (jours[:, None] * 86400 + 15 * 3600 + np.arange(duree)[None, :]).ravel().astype(np.int64)
    mc = 10000.0 + np.cumsum(rng.normal(100.0 / duree, 30.0 / np.sqrt(duree), size=sec.shape[0]))
    mo = np.r_[10000.0, mc[:-1]]
    n = sec.shape[0]
    return {"sec": sec, "mo": mo, "mh": np.maximum(mo, mc), "ml": np.minimum(mo, mc), "mc": mc, "demi": np.full(n, 0.2),
            "n": np.full(n, 2, np.int64), "gliss": np.zeros(n)}, jours


def _ordres_fr40(m: dict, periode, duree: int = 300) -> dict:
    """Décisions régulières et admises sur FR40 (une sur deux minutes, sens au hasard, objectif et stop de 6 spreads)."""
    t = barres.bougies_m1(m)["t"][::2]
    sens = np.random.default_rng(GRAINE + 90).choice(np.array([-1, 1]), size=t.shape[0])
    u = 12.0 * m["demi"][np.searchsorted(m["sec"], t)]
    return _admises(m, _avec_sorties({"t_dec": t, "sens": sens}, u, u, duree), periode)


def _d_rejeu_refus() -> None:
    """Le rejeu au tick refuse ce qu'aucun bot ne pourrait faire (FR40, un mois ; les périodes courtes n'ont pas de score :
    on regarde ici les raisons du refus, pas le verdict du score)."""
    sym, periode = "FR40", ("2024-02-01", "2024-03-01")
    m, pm = marche.charger(sym, *periode, motif="pièges"), marche.parametres_moteur()

    def juge(o: dict, tab: pd.DataFrame, frac=None, **k) -> dict:
        return rejouer_ticks.juger(sym, periode, o, np.ones(o["t_dec"].shape[0]) if frac is None else frac, tab, **k)[0]

    def dit(r: dict, *mots: str) -> bool:
        """Refus dont une raison contient tous les mots."""
        return r["tient_au_tick"] is False and any(all(x in raison for x in mots) for raison in r["raisons"])

    o_h, tab_h = _liste(m, _ordres_fr40(m, periode), pm)
    r_h = juge(o_h, tab_h.sample(frac=1.0, random_state=1))                       # l'ordre des lignes ne compte pas
    propre = r_h["memes_ordres_que_le_champion"] is True and all("score" in x for x in r_h["raisons"])      # seul défaut : pas de gain, un mois

    # décisions prises courtier fermé, gagnantes à coup sûr (choisies en regardant la suite)
    t = barres.bougies_m1(m)["t"]
    t = t[~horaires.ouvert(sym, t) & (t > m["sec"][0] + 3600) & (t < m["sec"][-1] - 3600)]
    i, j = np.searchsorted(m["sec"], t), np.searchsorted(m["sec"], t + 300)
    mouv = m["mc"][j] - m["mc"][i]
    garde = np.abs(mouv) > 4.0 * m["demi"][i]
    o_f = _avec_sorties({"t_dec": t[garde], "sens": np.sign(mouv[garde]).astype(np.int64)}, 60.0, 60.0, 300)
    o_f["t_limite"] = o_f["t_dec"] + 3600
    o_f, tab_f = _liste(m, o_f, pm)
    gain_f = float((tab_f["sens"] * (tab_f["prix_sortie"] - tab_f["prix_entree"])).mean())
    n_f = o_f["t_dec"].shape[0]
    sans_limite = {k: v for k, v in o_f.items() if k != "t_limite"}
    r_f, r_f2 = juge(o_f, tab_f), juge(sans_limite, tab_f)
    r_t = juge(o_h | {"t_limite": o_h["t_limite"] + 3600}, tab_h)
    piege("D29 rejeu au tick : décisions prises courtier fermé (avec ou sans heure limite fournie), heure limite plus tardive que celle du laboratoire : "
          "refus avec la raison ; la liste honnête du même mois n'est pas accusée",
          n_f >= 50 and gain_f > 0 and dit(r_f, f"{n_f} décisions non admises") and dit(r_f2, f"{n_f} décisions non admises")
          and dit(r_t, "heures limites") and not dit(r_t, "non admises") and propre,
          f"{n_f} décisions courtier fermé, gain moyen {gain_f:+.1f} points : {r_f['raisons'][:1]} ; heure limite repoussée d'une heure : "
          f"{r_t['raisons'][:1]} ; liste honnête : {r_h['raisons']}")

    # deux positions en même temps, et ordre découpé en deux morceaux simultanés (une seule position)
    tout = _ordres_fr40(m, periode, 900)
    res = moteur.simuler(m, tout, **pm)
    pris = moteur.portefeuille(res, tout, jour_de_seance(tout["t_dec"]), max_positions=2, sens_unique=False, ajout_si_gain=False)
    o_2, tab_2 = {k: v[pris] for k, v in tout.items()}, moteur.vers_table(res, tout, selection=pris)
    r_21, r_22 = juge(o_2, tab_2, max_positions=1), juge(o_2, tab_2, max_positions=2)
    n_h = o_h["t_dec"].shape[0]
    o_m = {k: np.repeat(v, 2) for k, v in o_h.items()}
    o_m["duree_max"][1::2] = 120                                                  # le second morceau sort plus tôt
    moitie = np.full(2 * n_h, 0.5)
    tab_m = moteur.vers_table(moteur.simuler(m, o_m, **pm), o_m, fraction=moitie, groupe=np.repeat(np.arange(n_h), 2))
    r_m, r_m0 = juge(o_m, tab_m, moitie), juge(o_m, tab_m.assign(groupe=np.arange(len(tab_m))), moitie)
    piege("D30 rejeu au tick : un champion qui tient deux positions n'est pas jugé avec une seule ; un ordre découpé en deux morceaux de même groupe "
          "compte pour une position, et ses deux morceaux sont rejoués",
          dit(r_21, "2 positions") and r_21.get("positions_simultanees_observees") == 2 and r_21["max_positions"] == 1
          and not dit(r_22, "positions") and r_22.get("positions_simultanees_observees") == 2
          and not dit(r_m, "positions") and r_m.get("positions_simultanees_observees") == 1 and r_m["memes_ordres_que_le_champion"] is True
          and r_m["ordres_au_tick_gardes"] > 1.9 * r_h["ordres_au_tick_gardes"] and dit(r_m0, "2 positions"),
          f"deux positions, réglage 1 : {r_21.get('positions_simultanees_observees')} observées, {r_21['raisons'][:1]} ; réglage 2 : non accusé "
          f"{not dit(r_22, 'positions')} ; ordres découpés : {r_m.get('positions_simultanees_observees')} position, {r_m.get('ordres_au_tick_gardes')} morceaux "
          f"rejoués pour {r_h.get('ordres_au_tick_gardes')} ordres ; les mêmes sans groupe : {r_m0.get('positions_simultanees_observees')} positions")

    # mois auquel il manque des ticks
    lire = rejouer_ticks._lire_mois
    coupe = calendar.timegm((2024, 2, 24, 0, 0, 0)) * 1000

    def abime(masque):
        def f(*a):
            tt, mid = lire(*a)
            g = masque(tt)
            return tt[g], mid[g]
        return f

    try:
        rejouer_ticks._lire_mois = abime(lambda x: x < coupe)
        r_c = juge(o_h, tab_h)
        rejouer_ticks._lire_mois = abime(lambda x: np.arange(x.shape[0]) != x.shape[0] // 2)
        r_1 = juge(o_h, tab_h)
    finally:
        rejouer_ticks._lire_mois = lire
    piege("D31 rejeu au tick : un mois dont il manque des ticks (tout après le 24, ou un seul tick) est un refus, pas des ordres effacés sans bruit",
          dit(r_c, "ticks manquants") and dit(r_1, "ticks manquants") and r_h.get("mois_ticks_manquants") == {} and r_h["ticks_lus"] > 100_000,
          f"mois entier : {r_h['ticks_lus']} ticks, écart avec la couche d'une seconde {r_h.get('mois_ticks_manquants')} ; coupé au 24 : "
          f"{r_c.get('mois_ticks_manquants')} ; un tick retiré : {r_1.get('mois_ticks_manquants')}")

    # liste falsifiée par une colonne qui désarme la règle « stop caché »
    falsifiees = {"motif « stop_gap » partout": tab_h.assign(motif="stop_gap"), "spread déclaré de 1 %": tab_h.assign(cout_spread_frac=0.01),
                  "spread retiré": tab_h.drop(columns=["cout_spread_frac"]), "motif retiré": tab_h.drop(columns=["motif"]),
                  "spread en toutes lettres": tab_h.assign(cout_spread_frac="petit"), "sortie déclarée encore ouverte": tab_h.assign(ouvert_fin=True)}
    vus = {nom: (lambda r: r["memes_ordres_que_le_champion"] is False and dit(r, "ne redonnent pas la liste"))(juge(o_h, x))
           for nom, x in falsifiees.items()}
    piege("D32 rejeu au tick : la liste du champion est comparée aussi sur le motif de sortie et le spread payé", all(vus.values()) and propre,
          f"{sum(vus.values())}/{len(vus)} falsifications refusées" + ("" if all(vus.values()) else f" ; PASSÉES : {[k for k, x in vus.items() if not x]}")
          + " ; liste vraie, lignes mélangées : reconnue")

    # entrées mal formées : un refus écrit, jamais un plantage
    uns = np.ones(n_h)
    avec_nan = o_h["sl"].copy()
    avec_nan[3] = np.nan
    mauvais = {"sens nul": lambda: juge(o_h | {"sens": 0 * o_h["sens"]}, tab_h), "stop non fini": lambda: juge(o_h | {"sl": avec_nan}, tab_h),
               "taille négative": lambda: juge(o_h, tab_h, -uns), "réglage de zéro position": lambda: juge(o_h, tab_h, max_positions=0),
               "liste vide": lambda: juge(o_h, tab_h.iloc[:0]), "aucune décision": lambda: juge({k: v[:0] for k, v in o_h.items()}, tab_h)}
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        d = Path(tmp)
        (d / "abime.npz").write_text("pas un fichier de décisions", encoding="utf-8")
        np.savez(d / "bon.npz", fraction=uns, **o_h)
        np.savez(d / "trou.npz", **{**o_h, "fraction": uns, "t_dec": np.where(np.arange(n_h) == 5, np.nan, o_h["t_dec"].astype(float))})
        tab_h.to_parquet(d / "liste.parquet", index=False)
        for nom, a, b in (("décisions illisibles", "abime.npz", "liste.parquet"), ("instant de décision absent", "trou.npz", "liste.parquet"),
                          ("liste introuvable", "bon.npz", "absente.parquet")):
            mauvais[nom] = lambda a=a, b=b: rejouer_ticks.juger_fichiers(sym, periode, d / a, d / b)[0]
        issues = {}
        for nom, f in mauvais.items():
            try:
                r = f()
                issues[nom] = r["tient_au_tick"] is False and bool(r["raisons"])
            except Exception as x:  # noqa: BLE001 — un plantage est justement ce que le piège cherche
                issues[nom] = f"PLANTAGE {type(x).__name__}"
    piege("D33 rejeu au tick : une entrée mal formée est un refus écrit, jamais un plantage", all(x is True for x in issues.values()), f"{issues}")

    # heure limite plus tôt que celle du laboratoire : elle change la liste, le refus dit pourquoi ; sans effet, elle n'accuse personne
    o_p = o_h | {"t_limite": o_h["t_dec"] + 90}
    r_p = juge(o_p, moteur.vers_table(moteur.simuler(m, o_p, **pm), o_p))
    r_s = juge(o_h | {"t_limite": o_h["t_limite"] - 1}, tab_h)
    piege("D39 rejeu au tick : une heure limite plus tôt que celle du laboratoire qui change la liste est un refus qui la nomme ; si elle ne change "
          "aucun ordre, la liste honnête est reconnue",
          dit(r_p, f"{n_h} heures limites", "plus tôt", "duree_max") and r_s["memes_ordres_que_le_champion"] is True and r_s.get("limites_plus_tot") == n_h
          and all("score" in x for x in r_s["raisons"]),
          f"sortie forcée 90 s après la décision : {r_p['raisons'][:1]} ; limite avancée d'une seconde sans effet : {r_s['raisons']}")

    # ordre en deux paliers (deux objectifs) : les deux morceaux sortis ensemble ne diffèrent que par l'objectif
    o_d = {k: np.repeat(v, 2) for k, v in o_h.items()}
    o_d["tp"][1::2] *= 1.7
    tab_d = moteur.vers_table(moteur.simuler(m, o_d, **pm), o_d, fraction=moitie, groupe=np.repeat(np.arange(n_h), 2))
    melangee = tab_d.sample(frac=1.0, random_state=3)
    ensemble = int((tab_d["t_sortie"].to_numpy()[::2] == tab_d["t_sortie"].to_numpy()[1::2]).sum())
    listes = {"ordre d'origine": tab_d, "lignes mélangées": melangee, "triée par sortie": tab_d.sort_values("t_sortie"),
              "relue d'un fichier texte": pd.read_csv(io.StringIO(melangee.to_csv(index=False)))}
    r_d = {nom: juge(o_d, x, moitie, max_positions=3) for nom, x in listes.items()}
    observees = {x.get("positions_simultanees_observees") for x in r_d.values()}
    triche = melangee.copy()
    triche.iloc[5, triche.columns.get_loc("tp")] += 0.5
    r_dt = juge(o_d, triche, moitie, max_positions=3)
    piege("D40 rejeu au tick : un ordre à deux objectifs est reconnu quel que soit l'ordre des lignes, avec les mêmes positions ; un seul objectif "
          "changé reste un refus", ensemble > 500 and all(x["memes_ordres_que_le_champion"] is True for x in r_d.values()) and len(observees) == 1
          and r_dt["memes_ordres_que_le_champion"] is False and dit(r_dt, "« tp » différente sur 1 ordres"),
          f"{n_h} ordres à deux paliers, dont {ensemble} sortis ensemble : { {k: x['detail_champion'] for k, x in r_d.items()} } ; positions observées "
          f"{observees} ; un objectif changé : {r_dt['detail_champion']}")

    # réglages et colonnes mal formés : refus écrit, qui nomme le défaut (par la fonction et par les fichiers)
    def avec_periode(p) -> dict:
        return rejouer_ticks.juger(sym, p, o_h, uns, tab_h)[0]

    cas = {"période en toutes lettres": ("période", lambda: avec_periode(("fevrier", "mars"))), "mois 13": ("période", lambda: avec_periode(("2024-13-01", "2024-14-01"))),
           "période à l'envers": ("période", lambda: avec_periode(("2024-03-01", "2024-02-01"))), "période absente": ("période", lambda: avec_periode(None)),
           "scénario inconnu": ("scénario", lambda: juge(o_h, tab_h, scenario="gratuit")), "délai négatif": ("délai", lambda: juge(o_h, tab_h, latence_ms=-250)),
           **{f"max_positions = {x}": ("max_positions", lambda x=x: juge(o_h, tab_h, max_positions=x)) for x in (float("nan"), INFINI, None, "deux", 1.5)},
           "tailles trop courtes": ("fraction", lambda: juge(o_h, tab_h, uns[:-1])), "stops trop longs": ("« sl »", lambda: juge(o_h | {"sl": np.ones(n_h + 3)}, tab_h)),
           "sens en toutes lettres": ("« sens »", lambda: juge(o_h | {"sens": np.full(n_h, "achat")}, tab_h)),
           "sans objectif": ("tp", lambda: juge({k: v for k, v in o_h.items() if k != "tp"}, tab_h)),
           "durée qui déborde": ("durée", lambda: juge(o_h | {"duree_max": np.full(n_h, np.iinfo(np.int64).max)}, tab_h)),
           "liste absente": ("liste", lambda: juge(o_h, None))}
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        d = Path(tmp)
        np.savez(d / "d.npz", fraction=uns, **o_h)
        tab_h.to_parquet(d / "t.parquet", index=False)
        cas["mois 13, par les fichiers"] = ("période", lambda: rejouer_ticks.juger_fichiers(sym, ("2024-13-01", "2024-14-01"), d / "d.npz", d / "t.parquet")[0])
        cas["tout est faux, par les fichiers"] = ("illisible", lambda: rejouer_ticks.juger_fichiers(sym, ("fevrier", "mars"), d / "rien.npz", d / "t.parquet",
                                                                                                    max_positions=None, scenario="gratuit")[0])
        issues = {}
        for nom, (mot, f) in cas.items():
            try:
                r = f()
                issues[nom] = dit(r, mot) and bool(json.dumps(r, default=float))
            except Exception as x:  # noqa: BLE001 — un plantage est justement ce que le piège cherche
                issues[nom] = f"PLANTAGE {type(x).__name__}"
    piege("D41 rejeu au tick : période, scénario, délai, nombre de positions ou colonnes mal formés sont un refus écrit qui nomme le défaut",
          all(x is True for x in issues.values()), f"{sum(x is True for x in issues.values())}/{len(issues)} refusés avec la bonne raison ; {issues}")


def _d_rejeu_blocs() -> None:
    """Bord des blocs mensuels et vrai silence imprévu (USTEC)."""
    # ordres d'une heure ouverts dans les deux dernières heures de février : le bloc de février doit être lu plus loin
    per = ("2024-02-28", "2024-03-03")
    m, pm, latence = marche.charger(SYMBOLE, *per, motif="pièges"), marche.parametres_moteur(), int(marche.config()["latence_reference_ms"])
    minuit = acces._minuit("2024-03-01")
    t = np.arange(minuit - 7200, minuit, 60, dtype=np.int64)
    t = t[marche.limites(m, t)["admis"](3600)]
    o = _avec_sorties({"t_dec": t, "sens": np.where(np.arange(t.shape[0]) % 2 == 0, 1, -1)}, 400.0, 400.0, 3600)
    o["t_limite"] = marche.limites(m, t)["t_limite"]
    seul1 = moteur.simuler(m, o, **pm)
    seul0, _ = rejouer_ticks.rejouer_au_tick(SYMBOLE, m, o, acces._s(per[0]), acces._s(per[1]), latence, pm["dist_min"], "pièges")
    defaut = rejouer_ticks.JOURS_DE_SUITE
    memes = {}
    try:
        for suite in (0, defaut):
            rejouer_ticks.JOURS_DE_SUITE = suite
            _, r1, r0, _ = rejouer_ticks.rejouer_par_mois(SYMBOLE, *per, {k: v for k, v in o.items() if k != "t_limite"})
            memes[suite] = all(np.array_equal(r1[k], seul1[k]) for k in r1) and all(np.array_equal(r0[k], seul0[k]) for k in r0)
    finally:
        rejouer_ticks.JOURS_DE_SUITE = defaut
    a_cheval = int((seul1["t_sortie"] >= minuit).sum())
    piege("D34 blocs mensuels du rejeu : avec une suite volontairement trop courte (zéro jour), les ordres encore ouverts à la fin du mois sont repris "
          "avec une suite plus longue, et le résultat reste celui d'un seul tenant",
          all(memes.values()) and a_cheval >= 30 and not (seul1["etat"] == moteur.OUVERT).any() and not (seul0["etat"] == moteur.OUVERT).any(),
          f"{t.shape[0]} ordres, dont {a_cheval} soldés après le changement de mois ; identiques selon la suite (jours) : {memes}")

    # vendredi saint 2021 : le calendrier du courtier dit 13:00 à New York, la source s'arrête à 9:14:55 jusqu'au dimanche soir
    per = ("2021-03-29", "2021-04-08")
    m = marche.charger(SYMBOLE, *per, motif="pièges")
    j = score._jour_iso("2021-04-02")
    ouverture = int(j * 86400 + 9 * 3600 - decalage_ny(np.array([j * 86400 + 43200]))[0])               # 9:00 à New York
    arret = int(marche.fin_cotation(m["sec"], np.array([ouverture]))[0])
    t = np.repeat(ouverture + 60 * np.arange(6, 14, dtype=np.int64), 4)
    u = 2.0 * m["demi"][np.searchsorted(m["sec"], t)]
    n = t.shape[0]
    dist = np.where(np.arange(n) % 4 < 2, 6.0, 800.0) * u                                                 # niveaux serrés, puis hors d'atteinte
    o = {"t_dec": t, "sens": np.where(np.arange(n) % 2 == 0, 1, -1), "tp": dist, "sl": dist, "duree_max": np.full(n, 1800, dtype=np.int64)}
    lim = marche.limites(m, t)
    o["t_limite"] = lim["t_limite"]
    res = moteur.simuler(m, o, **pm)
    tab = moteur.vers_table(res, o)
    r, tick = rejouer_ticks.juger(SYMBOLE, per, o, np.ones(n), tab, max_positions=n)
    passe = marche.traverse_silence(m["sec"], res["t_entree"], res["t_sortie"])
    x, y = (d.sort_values(["t_dec", "sens", "sl_initial"]).reset_index(drop=True) for d in (tab[passe], tick[tick["groupe"].isin(tab["groupe"][passe])]))
    ecart = np.abs(x["prix_sortie"] - y["prix_sortie"]).to_numpy() / np.repeat(2.0 * m["demi"][-1], len(x)) if len(x) == len(y) else np.array([np.inf])
    gains = (x["sens"] * (x["prix_sortie"] - x["prix_entree"])).to_numpy()
    s = r.get("silences_imprevus_traverses", {})
    rapide, au_tick = s.get("moteur_rapide", {}), s.get("au_tick", {})
    piege("D35 vrai jour spécial (vendredi saint 2021, arrêt à 9:14:55 à New York quand le calendrier dit 13:00) : l'ordre est admis, traverse "
          "l'arrêt, est soldé au prix de la reprise, et le rejeu au tick donne le même ordre",
          bool(lim["admis"](1800).all()) and int(lim["fin"].min()) > arret + 3 * 3600 and arret - ouverture < 900 and int(passe.sum()) >= 16
          and len(x) == len(y) and bool((np.abs(x["t_sortie"] - y["t_sortie"]) <= 1).all()) and bool((x["t_sortie"] > arret + 86400).all())
          and bool((x["motif"].str.replace("stop_gap", "stop") == y["motif"]).all()) and float(ecart.max()) < 3.0,
          f"{n} ordres admis, dernière cotation {arret - ouverture} s après 9:00, fin utilisable annoncée {int(lim['fin'][0]) - ouverture} s après ; "
          f"{int(passe.sum())} ordres traversent l'arrêt, soldés {(int(x['t_sortie'].min()) - arret) / 3600 if len(x) else 0:.1f} h plus tard (moteur rapide, puis tick : "
          f"{x['motif'].value_counts().to_dict()} / {y['motif'].value_counts().to_dict()}), résultats de {gains.min():+.1f} à {gains.max():+.1f} points, plus "
          f"grand écart de prix entre les deux moteurs {ecart.max():.2f} spread")
    piege("D36 le rapport du rejeu porte tout ce que la porte compare au champion (indice, période, scénario, délai, positions) et compte à part les "
          "ordres qui ont traversé un silence imprévu, dans les deux moteurs, avec leur résultat",
          r["symbole"] == SYMBOLE and r["periode"] == [list(per)] and r["scenario"] == "base" and r["latence_ms"] == latence
          and r.get("reglages_de_reference") is True and r["max_positions"] == n and r.get("positions_simultanees_observees", 0) > 1
          and rapide.get("ordres") == int(passe.sum()) == au_tick.get("ordres") and rapide.get("resultat_moyen_en_spreads") is not None
          and abs(rapide["resultat_moyen_en_spreads"] - float((gains / (x["cout_spread_frac"] * x["prix_entree"])).mean())) < 1e-6
          and abs(rapide["resultat_moyen_en_spreads"] - au_tick["resultat_moyen_en_spreads"]) < 3.0,
          f"silences traversés : moteur rapide {rapide}, au tick {au_tick} ; positions observées {r.get('positions_simultanees_observees')} pour un réglage de {n}")


def _d_calibrage() -> None:
    """Les juges du moteur rapide : critère par indice, silences compris, et même tirage dans outils/verif_mt5.py."""
    from outils import calibrer_moteur, verif_moteur, verif_mt5
    sym, mois, tol = "FR40", "2024-02", float(marche.config()["tolerance_en_spreads"])
    vrai = moteur.simuler

    def controle(simuler) -> dict:
        moteur.simuler = simuler
        try:
            v = verif_moteur.verifier(sym, mois)
        finally:
            moteur.simuler = vrai
        ligne = {"n_ordres": v["n_ordres"], "ecart_par_ordre_envoye_en_spreads": v["latence_250ms"]["ecart_par_ordre_envoye_en_spreads"],
                 "erreur_type_en_spreads": v["latence_250ms"]["erreur_type_par_ordre_envoye_en_spreads"]}
        motifs = [x for x in calibrer_moteur.juger_mois(v, tol)["motifs"] if "échelle" not in x]
        juger = getattr(calibrer_moteur, "juger_indice", lambda lignes: {"motifs": []})
        return {"v": v, "mois": motifs, "indice": juger([ligne])["motifs"], "ecart": ligne["ecart_par_ordre_envoye_en_spreads"]}

    sain, truque = controle(vrai), controle(lambda M, o, **k: vrai(M | {"demi": 0.96 * M["demi"]}, o, **k))
    echelle_ok = not calibrer_moteur.juger_mois(sain["v"], tol)["motifs"]
    profils = sain["v"]["latence_250ms"]["profils"]
    piege("D37 calibrage : un moteur qui sous-paye le spread de 4 % sur un seul indice passe le critère du mois mais pas la moyenne de l'indice ; le "
          "vrai moteur passe les deux ; les silences traversés et le profil « objectif serré, stop large » sont comparés",
          echelle_ok and not sain["indice"] and not truque["mois"] and len(truque["indice"]) == 1 and "silence_traverse" in profils
          and profils.get("objectif_serre_stop_large", {}).get("n", 0) >= 200 and "objectif_serre_stop_large" in calibrer_moteur.PROFILS_JUGES,
          f"vrai moteur : {sain['ecart']:+.4f} spread par ordre ; truqué : {truque['ecart']:+.4f}, motifs du mois {truque['mois']}, de l'indice "
          f"{truque['indice']} ; silences traversés : {profils.get('silence_traverse')} ; objectif serré et stop large : {profils.get('objectif_serre_stop_large')}")

    # indice où le moteur sain est prudent (USTEC : −0,034) : les fautes ne se voient que contre l'écart de référence de l'indice
    def stops_effaces(M, o, **k) -> dict:
        r = vrai(M, o, **k)
        efface = np.isin(r["etat"], (moteur.STOP, moteur.STOP_GAP)) & (np.random.default_rng(5).random(r["etat"].shape[0]) < 0.01)
        return r | {"prix_sortie": np.where(efface, r["prix_entree"], r["prix_sortie"])}

    references = getattr(calibrer_moteur, "ECART_DE_REFERENCE", {}).get("USTEC", {})
    vus = {}
    for nom, simuler in (("vrai moteur", vrai), ("spread sous-payé de 4 %", lambda M, o, **k: vrai(M | {"demi": 0.96 * M["demi"]}, o, **k)),
                         ("1 % des stops effacés", stops_effaces)):
        moteur.simuler = simuler
        try:
            v = verif_moteur.verifier("USTEC", "2024-08")
        finally:
            moteur.simuler = vrai
        l = v["latence_250ms"]
        ligne = {"mois": "2024-08", "n_ordres": v["n_ordres"], "ecart_par_ordre_envoye_en_spreads": l["ecart_par_ordre_envoye_en_spreads"],
                 "erreur_type_en_spreads": l["erreur_type_par_ordre_envoye_en_spreads"]}
        sans = calibrer_moteur.juger_indice([ligne])["motifs"]
        try:
            avec = calibrer_moteur.juger_indice([ligne], references)["motifs"]
            orphelin = calibrer_moteur.juger_indice([ligne | {"mois": "2024-02"}], references)["motifs"]
        except TypeError:                                     # ancien juge : pas de référence
            avec, orphelin = sans, []
        vus[nom] = (ligne["ecart_par_ordre_envoye_en_spreads"], sans, avec, orphelin)
    fautes = [vus[k] for k in vus if k != "vrai moteur"]
    complet = set(getattr(calibrer_moteur, "ECART_DE_REFERENCE", {})) == set(couts.config()["symboles"])
    piege("D42 calibrage : sur un indice où le moteur est prudent, un spread sous-payé de 4 % et 1 % des stops effacés restent sous la moyenne permise mais "
          "dépassent l'écart de référence de l'indice ; le vrai moteur passe ; un indice sans mois de référence est refusé",
          not vus["vrai moteur"][2] and all(not sans and len(avec) == 1 for _, sans, avec, _ in fautes) and all(len(x[3]) >= 1 for x in vus.values())
          and complet, " ; ".join(f"{k} : {e:+.4f}, sans référence {sans}, avec {avec}" for k, (e, sans, avec, _) in vus.items()))

    # le tirage « comme verif_moteur.py » de outils/verif_mt5.py : mêmes ordres, et le recoupement dit pourquoi quand il est impossible
    t, mid, _ = verif_mt5.lire_ticks(sym, mois)
    chemin = verif_moteur.chemin_rapport
    try:
        labo_ = verif_mt5.marche_du_mois(sym, mois)
        o = verif_mt5.ordres_verif_moteur(labo_, sym, 12000)
        r = moteur_ticks.simuler_ticks(t, mid, verif_mt5.demi_spread_du_laboratoire(labo_, t), o, latence_ms=250, dist_min=0.0)
        essai = {"symbole": sym, "mois": mois, "famille": "verif_moteur", "latence_ms": 250, "ordres": o["t_dec"].shape[0], "ticks": int(t.shape[0]),
                 "regles_rencontrees": {"etats": {"0": int((r["etat"] == 0).sum())}}}
        with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
            f = Path(tmp) / "rapport.json"
            verif_moteur.chemin_rapport = lambda *a: f
            absent = verif_mt5.recoupement_verif_moteur(sym, mois, [essai], o)
            f.write_text(json.dumps(sain["v"]), encoding="utf-8")
            bon = verif_mt5.recoupement_verif_moteur(sym, mois, [essai], o)
            autre = verif_mt5.recoupement_verif_moteur(sym, mois, [essai], verif_mt5.ordres_verif_moteur(labo_, sym, 5000))
            f.write_text(json.dumps({k: v for k, v in sain["v"].items() if k != "empreinte_ordres"}), encoding="utf-8")
            ancien = verif_mt5.recoupement_verif_moteur(sym, mois, [essai], o)
        ok = (bon["latences"].get("latence_250ms", {}).get("identique") is True and "impossible" not in bon
              and all(len(x.get("impossible", "")) > 20 for x in (absent, autre, ancien)))
        detail = f"mêmes ordres : {bon['latences']} ; rapport absent : {absent.get('impossible')} ; autre tirage : {autre.get('impossible')} ; ancien : {ancien.get('impossible')}"
    except Exception as x:  # noqa: BLE001 — une fonction absente ou changée est aussi un piège raté
        ok, detail = False, f"{type(x).__name__} : {x}"
    finally:
        verif_moteur.chemin_rapport = chemin
    piege("D38 essais MT5 : les ordres « comme verif_moteur.py » sont ceux de verif_moteur.py (même nombre d'ordres exécutés), et un recoupement "
          "impossible dit pourquoi", ok, detail)


def pieges_hasard_et_futur() -> None:
    print("D. Le hasard et le futur (USTEC, trois mois de la zone de recherche)")
    m = marche.charger(SYMBOLE, DEBUT, FIN, motif="pièges")
    periode = (DEBUT, FIN)
    jours = marche.journees(m)
    jours = jours[np.isin(jours, score.journees(periode))]
    pm = marche.parametres_moteur()
    tous_rejetes, details = True, []
    for i, (tp, sl) in enumerate([(8, 8), (4, 20), (20, 6)]):
        _, _, sc, v = _jouer(m, _ordres_hasard(m, 3000, tp * SPREAD, sl * SPREAD, 1800, i, periode), periode, jours, pm)
        tous_rejetes &= sc.get("verdict") == "OK" and sc["score"] <= 0 and not v["bat_le_hasard"]
        details.append(f"objectif {tp}×spread stop {sl}×spread : {sc.get('verdict')}, score {sc.get('score')} pb/j, "
                       f"win rate {sc.get('win_rate')}, p témoins {v.get('p_valeur')}")
    piege("D1 des trades au hasard sont rejetés", tous_rejetes, " | ".join(details))
    _, _, sc, v = _jouer(m, _ordres_hasard(m, 3000, 1.5 * SPREAD, 75 * SPREAD, 3600, 10, periode), periode, jours, pm)
    piege("D2 objectif minuscule et stop immense : gros win rate, mais rejeté",
          sc.get("verdict") == "OK" and sc["win_rate"] > 0.75 and sc["score"] < 0 and not v["bat_le_hasard"] and abs(v["avantage_win_rate"]) < 0.03,
          f"win rate {sc.get('win_rate', float('nan')):.3f} (témoin {v.get('win_rate_temoin_moyen', float('nan')):.3f}, équilibre "
          f"{sc.get('win_rate_equilibre', float('nan')):.3f}), score {sc.get('score')} pb/j")

    # stops serrés : une liste honnête ne doit pas être prise pour un « stop caché »
    res = {}
    for k in (2, 3, 5, 8):
        o = _ordres_hasard(m, 3000, 1.0, 1.0, 1800, 20 + k, periode)
        spread_dec = 2.0 * m["demi"][np.searchsorted(m["sec"], o["t_dec"])]
        o["tp"], o["sl"] = k * spread_dec, k * spread_dec
        _, tab = _liste(m, o, pm)
        sc = score.calculer(tab, periode)
        res[k] = (not any("stop caché" in x for x in interdits.controler(tab))) and sc.get("verdict") == "OK"
        details = f"{len(tab)} trades, verdict {sc.get('verdict')} {sc.get('raisons', '')}"
    piege("D3 stops serrés (2 à 8 spreads) sur vraies données : le juge rend un score, pas un faux « stop caché »", all(res.values()),
          " ; ".join(f"stop {k} spreads : {'score rendu' if v else 'REJETÉ À TORT'}" for k, v in res.items()) + f" ; dernier cas : {details}")
    agite = marche.charger(SYMBOLE, "2020-03-09", "2020-03-21", motif="pièges")
    per_agite = ("2020-03-09", "2020-03-21")
    o = _ordres_hasard(agite, 1500, 1.0, 1.0, 1800, 30, per_agite)
    spread_dec = 2.0 * agite["demi"][np.searchsorted(agite["sec"], o["t_dec"])]
    o["tp"], o["sl"] = 2 * spread_dec, 2 * spread_dec
    _, tab = _liste(agite, o, pm)
    inf = interdits.controler(tab)
    au_dela = (tab["sens"] * (tab["sl_initial"] - tab["prix_sortie"]) / (2 * spread_dec.mean())).to_numpy()
    piege("D4 stop de 2 spreads pendant deux semaines très agitées (mars 2020) : pas de faux « stop caché »",
          not any("stop caché" in x for x in inf) and score.calculer(tab, per_agite).get("verdict") != "REJET",
          f"{len(tab)} trades ; spread moyen à la décision {spread_dec.mean():.2f} points ; pire dépassement du stop : {np.nanmax(au_dela):.1f} spreads ; infractions : {inf or 'aucune'}")

    # la fin utilisable vient de l'horaire HABITUEL de la source, connu la veille : rien du futur n'est lu
    sem = marche.charger(SYMBOLE, "2022-03-07", "2022-03-12", motif="pièges")
    sec = sem["sec"]
    arrets = sec[:-1][np.diff(sec) >= 600]                                 # dernière seconde cotée avant chaque silence
    jd = np.unique(jour_de_seance(arrets))
    t_dec = (jd * 86400 + 15 * 3600 + 45 * 60 - decalage_local("NY", jd * 86400 + 20 * 3600)).astype(np.int64)      # 15:45 à New York
    lim = marche.limites(sem, t_dec)
    arret_du_jour = np.array([arrets[arrets >= t][0] for t in t_dec])
    n_o = t_dec.shape[0]
    o = {"t_dec": t_dec, "sens": np.ones(n_o, dtype=np.int64), "tp": np.full(n_o, 5000.0), "sl": np.full(n_o, 5000.0),
         "duree_max": np.zeros(n_o, dtype=np.int64), "t_limite": lim["t_limite"]}
    r = moteur.simuler(sem, o, **pm)
    # (a) on efface tout ce qui suit chaque décision : la fin utilisable et l'heure limite ne bougent pas
    sans_futur = True
    for k, t in enumerate(t_dec.tolist()):
        i = int(np.searchsorted(sec, t + 60, side="right"))
        coupe = {c: (v[:i] if c in marche.COLONNES else v) for c, v in sem.items()}
        lc = marche.limites(coupe, t_dec[k:k + 1])
        sans_futur &= int(lc["fin"][0]) == int(lim["fin"][k]) and int(lc["t_limite"][0]) == int(lim["t_limite"][k])
    # (b) l'horaire d'une journée, recalculé avec les seules cotations d'avant son début, est le même
    passe = acces.charger_s1(SYMBOLE, "2022-02-01", "2022-03-12", motif="pièges")["sec"]
    veille = all(np.array_equal(marche._habitudes(passe[passe < int(debut_journee(int(j)))], int(j), int(j))[1][0],
                                sem["hab_fin"][int(np.searchsorted(sem["hab_jour"], j))]) for j in jd.tolist())
    piege("D5 fin utilisable d'une décision (15:45 à New York, quand la source s'arrête d'habitude vers 16:00) : elle vient de l'horaire "
          "habituel, connu la veille, et ne change pas quand on efface le futur",
          n_o >= 3 and bool(np.all(secondes_ny(t_dec) == 15 * 3600 + 45 * 60)) and bool(np.all(lim["fin"] >= 0)) and sans_futur and veille
          and bool(np.all(lim["t_limite"] < arret_du_jour)) and not lim["admis"](1800).any() and bool(lim["admis"](300).all())
          and bool(np.all(r["etat"] == moteur.FIN_SEANCE)) and bool(np.all(r["t_sortie"] <= arret_du_jour)),
          f"{n_o} jours ; la source s'arrête {int((arret_du_jour - t_dec).mean())} s après la décision ; fin utilisable "
          f"{int((lim['fin'] - t_dec).mean())} s après, sortie forcée {int((r['t_sortie'] - t_dec).mean())} s après (issues : "
          f"{sorted({moteur.MOTIFS[int(e)] for e in r['etat']})}) ; futur effacé : fin {'inchangée' if sans_futur else 'CHANGÉE'} ; horaire "
          f"recalculé la veille : {'identique' if veille else 'DIFFÉRENT'} ; un trade de 30 minutes n'est pas admis, un trade de 5 minutes l'est")

    # silence imprévu : la source se tait trois heures en pleine séance, puis rouvre 400 points plus bas
    t0 = int(jd[1] * 86400 + 11 * 3600 - decalage_local("NY", np.array([jd[1] * 86400 + 20 * 3600]))[0])      # 11:00 à New York
    t0 = int(sec[np.searchsorted(sec, t0)])
    i_a, i_b = (int(x) for x in np.searchsorted(sec, [t0 + 120, t0 + 120 + 3 * 3600]))
    muet = dict(sem)
    for c in marche.COLONNES:
        muet[c] = np.concatenate([sem[c][:i_a], sem[c][i_b:]])
    for c in ("mo", "mh", "ml", "mc"):
        muet[c][i_a:] -= 400.0
    lim_m, lim_s = marche.limites(muet, np.array([t0])), marche.limites(sem, np.array([t0]))
    o1 = {"t_dec": np.array([t0]), "sens": np.array([1]), "tp": np.array([500.0]), "sl": np.array([100.0]), "duree_max": np.array([1800]),
          "t_limite": lim_m["t_limite"]}
    r1 = moteur.simuler(muet, o1, **pm)
    perte = float(r1["prix_sortie"][0] - r1["prix_entree"][0])
    ech1 = etiquettes.echelle(muet, np.array([t0]), 1.0, np.array([500.0]), np.array([100.0]), np.array([1800]), trou_s=600, marge_s=180)
    pnl1, code1, _ = etiquettes.issue(ech1, 0, 0, 0, 1)
    traverse = bool(marche.traverse_silence(muet["sec"], r1["t_entree"], r1["t_sortie"])[0])
    piege("D28 silence imprévu de la source en pleine séance (trois heures, reprise 400 points plus bas) : l'ordre est admis comme les autres, "
          "traverse le silence, et son stop est payé au prix de la reprise — la perte est comptée, pas écartée",
          bool(lim_m["admis"](1800)[0]) and int(lim_m["fin"][0]) == int(lim_s["fin"][0]) and int(r1["etat"][0]) == moteur.STOP_GAP
          and int(r1["t_sortie"][0]) >= t0 + 120 + 3 * 3600 and perte < -300.0 and traverse and abs(float(pnl1[0]) - perte) < 1e-3
          and int(code1[0]) in (2, 3) and int(ech1["t_trou"][0]) < 1800,
          f"ordre admis : {bool(lim_m['admis'](1800)[0])} ; issue du moteur : {moteur.MOTIFS[int(r1['etat'][0])]} {int(r1['t_sortie'][0]) - t0} s après la "
          f"décision, résultat {perte:+.1f} points pour un stop à 100 ; échelle : {float(pnl1[0]):+.1f} ; silence traversé compté : {traverse}")

    # --- lecture du futur
    a, b = np.searchsorted(m["sec"], [acces._s("2024-03-04"), acces._s("2024-03-09")])
    court = {k: (v[a:b] if isinstance(v, np.ndarray) and v.shape[0] == m["sec"].shape[0] else v) for k, v in m.items()}      # une semaine, pour aller vite
    ro = causalite.verifier(gen_oracle, court)
    o = _admises(m, _avec_sorties(gen_oracle(m), 6 * SPREAD, 6 * SPREAD, 300), periode)
    op, tab, so, v = _jouer(m, o, periode, jours, pm)
    piege("D6 une stratégie qui lit le futur est détectée", ro["causal"] is False and so.get("verdict") == "OK" and so["score"] > 0,
          f"score apparent {so.get('score')} pb/j, win rate {so.get('win_rate')} ; test de causalité : {ro.get('n_ecarts')} écart(s) en {ro.get('essais')} essais")
    piege("D7 le témoin reconnaît un vrai avantage d'entrée (il n'est pas aveugle)", v["bat_le_hasard"] is True and v["avantage_win_rate"] > 0.05,
          f"p = {v['p_valeur']:.4f}, win rate {so.get('win_rate', float('nan')):.3f} contre {v.get('win_rate_temoin_moyen', float('nan')):.3f} au hasard ; "
          f"gain {v.get('gain_strategie_pb', float('nan')):.1f} pb/j contre {v.get('gain_temoin_q95_pb', float('nan')):.1f} pour le meilleur vingtième des témoins")
    trades_temoin = v["jour_et_sens"]["trades_moyens"], v["jour_seul"]["trades_moyens"]
    piege("D8 les témoins rejouent à peu près autant de trades que la stratégie", all(abs(x / max(1, so["n_ordres"]) - 1) < 0.10 for x in trades_temoin),
          f"trades des témoins : {trades_temoin[0]:.0f} et {trades_temoin[1]:.0f} contre {so['n_ordres']} ordres de la stratégie ; "
          f"ordres tombés hors des heures admises : {v['jour_et_sens']['ordres_hors_fenetre_moyens']:.0f} en moyenne")
    rh = causalite.verifier(gen_momentum, court)
    piege("D9 une stratégie honnête n'est pas accusée à tort", rh["causal"] is True, f"{rh['n_lignes']} décisions, {rh.get('essais')} essais, {rh.get('n_ecarts')} écart")

    def sous(gen, forme):
        def f(mm):
            d = gen(mm)
            if forme == "DataFrame":
                return pd.DataFrame(d)
            if forme == "Series":
                return {k: pd.Series(x) for k, x in d.items()}
            if forme == "listes":
                return {k: x.tolist() for k, x in d.items()}
            return gen_momentum(mm) | {"dernier_cours": float(barres.bougies_m1(mm)["c"][-1])}      # décisions honnêtes + un nombre qui lit la fin
        return f

    formes = {f: causalite.verifier(sous(gen_oracle, f), court, arret_au_premier_ecart=True) for f in ("DataFrame", "Series", "listes", "nombre seul")}
    honnetes = {f: causalite.verifier(sous(gen_momentum, f), court) for f in ("DataFrame", "Series", "listes")}
    refus = causalite.verifier(lambda mm: gen_oracle(mm)["sens"], court)
    piege("D10 le futur lu est détecté quelle que soit la forme de la sortie (tableau à colonnes, Series, listes, nombre seul)",
          all(r["causal"] is False and r.get("n_ecarts", 0) > 0 for r in formes.values()) and all(r["causal"] is True for r in honnetes.values())
          and refus["causal"] is False,
          " ; ".join(f"{f} : {'détecté' if r['causal'] is False and r.get('n_ecarts', 0) > 0 else 'NON DÉTECTÉ'}" for f, r in formes.items())
          + " ; sorties honnêtes sous les mêmes formes : " + ", ".join(f"{f} {'acceptée' if r['causal'] else 'ACCUSÉE'}" for f, r in honnetes.items())
          + f" ; sortie sans colonne de temps : {refus.get('raison', '')[:60]}")
    rg = causalite.verifier(gen_lit_glissement, court, arret_au_premier_ecart=True)
    rs = causalite.verifier(gen_lit_secondes, court, arret_au_premier_ecart=True)
    piege("D11 lire le glissement de la seconde de décision, ou l'heure de la cotation suivante, est détecté",
          rg["causal"] is False and rg.get("n_ecarts", 0) > 0 and rs["causal"] is False and rs.get("n_ecarts", 0) > 0,
          f"glissement : {rg.get('n_ecarts')} écart(s) en {rg.get('essais')} essais ; cotation suivante : {rs.get('n_ecarts')} écart(s) en {rs.get('essais')} essais")
    vus = [causalite.verifier(gen_triche_partielle(k), court, arret_au_premier_ecart=True) for k in range(20)]
    n_vus = sum(r["causal"] is False and r.get("n_ecarts", 0) > 0 for r in vus)
    piege("D12 triche sur une décision sur dix : détectée dans au moins 19 variantes sur 20", n_vus >= 19,
          f"{n_vus}/20 variantes détectées ; essais avant détection : {sorted(r.get('essais', 0) for r in vus)}")
    rv = causalite.verifier(gen_variables_futur, court, cle_temps="t", arret_au_premier_ecart=True)
    rv2 = causalite.verifier(gen_variables_honnetes, court, cle_temps="t")
    piege("D13 des variables calculées avec le futur sont détectées (et pas les honnêtes)", rv["causal"] is False and rv2["causal"] is True,
          f"variables tricheuses : {rv.get('n_ecarts')} écart(s) ; variables honnêtes : {rv2.get('n_ecarts')} sur {rv2.get('essais')} essais")
    inconnu = causalite.verifier(gen_momentum, court | {"carnet": np.zeros(court["sec"].shape[0])})
    piege("D14 un marché qui porte une colonne que le test ne sait pas modifier est refusé (pas déclaré « sans futur »)",
          inconnu["causal"] is False and "carnet" in inconnu.get("raison", ""), inconnu.get("raison", "")[:120])

    # --- les témoins : heures locales de la place de l'indice
    rng = np.random.default_rng(GRAINE)
    cible = debut_journee(jours[rng.integers(0, jours.shape[0], size=op["t_dec"].shape[0])])
    t_new = temoin.replacer(op["t_dec"], cible, "NY")
    memes = np.array_equal(secondes_ny(t_new), secondes_ny(op["t_dec"]))
    traverse = int((decalage_ny(t_new) != decalage_ny(op["t_dec"])).sum())
    piege("D15 le témoin garde l'heure de New York à la seconde près, même à travers le changement d'heure du 10 mars",
          memes and traverse > 100 and np.array_equal(jour_de_seance(t_new), jour_de_seance(cible)),
          f"{op['t_dec'].shape[0]} décisions déplacées, dont {traverse} à travers le changement d'heure : heures locales identiques : {memes}")
    t0 = np.array([calendar.timegm((2024, 3, 5, 8, 5, 0))])                 # 09:05 à Francfort, 03:05 à New York (hiver)
    vers = debut_journee(np.array([score._jour_iso("2024-03-20")]))         # New York est passé à l'heure d'été, pas l'Europe
    ue, ny = temoin.replacer(t0, vers, "UE")[0], temoin.replacer(t0, vers, "NY")[0]

    def heure(fuseau, t):
        return int((t + decalage_local(fuseau, np.array([t]))[0]) % 86400)

    fuseaux = {s: temoin.fuseau_de({"symbole": s}) for s in ("DE30", "USTEC", "AUS200", "JP225")}
    piege("D16 un indice européen est rejoué à la même heure de Francfort, pas de New York (les deux places ne changent pas d'heure le même jour)",
          heure("UE", ue) == heure("UE", t0[0]) == 9 * 3600 + 300 and heure("NY", ue) == 4 * 3600 + 300 and heure("NY", ny) == 3 * 3600 + 300
          and fuseaux == {"DE30": "UE", "USTEC": "NY", "AUS200": "SYD", "JP225": "UTC"} and temoin.fuseau_de({}) == "NY",
          f"09:05 à Francfort le 5 mars → {heure('UE', ue) // 3600:02d}:{heure('UE', ue) % 3600 // 60:02d} à Francfort le 20 mars "
          f"({heure('NY', ue) // 3600:02d}:{heure('NY', ue) % 3600 // 60:02d} à New York) ; places : {fuseaux}")

    # --- acheter toujours dans un marché qui monte : aucun talent, le témoin « jour seul » le montre
    mm, jm = _marche_qui_monte()
    per_m = (date_iso(jm[0]), date_iso(jm[-1] + 1))
    jt = np.sort(np.random.default_rng(GRAINE + 12).choice(jm, size=60, replace=False))       # la stratégie trade 60 journées sur 80
    t_dec = (jt[:, None] * 86400 + 15 * 3600 + 300 + 600 * np.arange(11)[None, :]).ravel().astype(np.int64)
    om = {"t_dec": t_dec, "sens": np.ones(t_dec.shape[0], dtype=np.int64), "tp": np.full(t_dec.shape[0], 60.0),
          "sl": np.full(t_dec.shape[0], 60.0), "duree_max": np.full(t_dec.shape[0], 540, dtype=np.int64),
          "t_limite": (jour_de_seance(t_dec) * 86400 + 17 * 3600 - 60).astype(np.int64)}
    pm0 = {"gliss_marche": 0.0, "dist_min": 0.0}
    tab = moteur.vers_table(moteur.simuler(mm, om, **pm0), om)
    sc = score.calculer(tab, per_m)
    commun = dict(fraction=1.0, parametres_moteur=pm0, periode=per_m, table=tab)
    ts = temoin.tirer(mm, om, jm, mode="jour_et_sens", graine=GRAINE, **commun)
    tj = temoin.tirer(mm, om, jm, mode="jour_seul", graine=GRAINE + 1, **commun)
    v = temoin.juger(sc, ts, tj)
    piege("D17 acheter toujours dans un marché qui monte bat le témoin « jour et sens », pas le témoin « jour seul » : aucun mérite reconnu",
          sc.get("verdict") == "OK" and sc["score"] > 0 and v["jour_et_sens"]["p_valeur"] < temoin.SEUIL_P and v["jour_seul"]["p_valeur"] > 0.10
          and v["bat_le_hasard"] is False,
          f"score {sc.get('score')} pb/j ; p face au témoin jour et sens {v['jour_et_sens']['p_valeur']:.4f}, face au témoin jour seul "
          f"{v['jour_seul']['p_valeur']:.3f} ; bat le hasard : {v['bat_le_hasard']}")
    un_seul = temoin.juger(sc, ts, ts)
    court_t = {k: (x[:150] if isinstance(x, np.ndarray) else x) for k, x in ts.items()} | {"n_tirages": 150}
    troue = {k: (x.copy() if isinstance(x, np.ndarray) else x) for k, x in ts.items()}
    troue["croissances_pb"][:50] = np.nan
    bon = dict(ts) | {"mode": "jour_seul"}
    piege("D18 un seul témoin, moins de 200 tirages ou trop de tirages ratés : la stratégie « ne bat pas le hasard »",
          un_seul["bat_le_hasard"] is False and "deux témoins" in un_seul.get("raison", "")
          and temoin.juger(sc, court_t, bon)["bat_le_hasard"] is False and temoin.juger(sc, troue, bon)["bat_le_hasard"] is False
          and temoin.juger(sc, ts, bon)["bat_le_hasard"] is True and temoin.juger(sc | {"verdict": "REJET"}, ts, bon)["bat_le_hasard"] is False
          and temoin.juger(sc | {"score": None}, ts, bon)["bat_le_hasard"] is False,
          f"un seul témoin : {un_seul.get('raison')} ; 150 tirages : refusé ; 50 tirages ratés sur 200 : refusé ; les deux témoins complets : accepté ; "
          f"score refusé ou absent : refusé")
    peu = {k: x[:22] for k, x in om.items()}
    erreurs = [leve(lambda: temoin.tirer(mm, peu, jm, fraction=1.0, parametres_moteur=None, periode=per_m, n_tirages=1), ValueError),
               leve(lambda: temoin.tirer(mm, peu, jm, fraction=1.0, parametres_moteur={"gliss_marche": 0.0}, periode=per_m, n_tirages=1), ValueError),
               leve(lambda: temoin.tirer(mm, peu, jm, fraction=float("nan"), parametres_moteur=pm0, periode=per_m, n_tirages=1), ValueError),
               leve(lambda: temoin.tirer(mm, peu, jm, fraction=0.0, parametres_moteur=pm0, periode=per_m, n_tirages=1), ValueError),
               leve(lambda: temoin.tirer(mm, peu, jm, fraction=2.0, parametres_moteur=pm0, periode=per_m, n_tirages=1, table=tab.iloc[:22]), ValueError),
               leve(lambda: temoin.tirer(mm, peu, jm, fraction=1.0, parametres_moteur=pm0, periode=per_m, n_tirages=1, table=tab.iloc[:22].drop(columns=["t_dec"])), ValueError),
               leve(lambda: temoin.tirer(mm, peu, jm, fraction=1.0, parametres_moteur=pm0, periode=per_m, n_tirages=1, mode="autre"), ValueError)]
    piege("D19 témoin tiré sans les réglages du moteur, sans les tailles, ou avec d'autres tailles que la stratégie : erreur",
          all(erreurs), f"refus (réglages absents, réglages incomplets, taille absente, taille nulle, tailles différentes de la table, table sans "
          f"instant de décision, mode inconnu) : {erreurs}")

    # --- le rejeu au tick des ordres du champion (outils/rejouer_ticks.py)
    def un(x: dict) -> np.ndarray:
        return np.ones(x["t_dec"].shape[0])

    o_or, tab_or = _liste(m, _admises(m, _avec_sorties(gen_oracle(m), 6 * SPREAD, 6 * SPREAD, 300), periode), pm)
    r_or, t_or = rejouer_ticks.juger(SYMBOLE, periode, o_or, un(o_or), tab_or)
    o_ha, tab_ha = _liste(m, _ordres_hasard(m, 3000, 8 * SPREAD, 8 * SPREAD, 1800, 0, periode), pm)
    r_ha, _ = rejouer_ticks.juger(SYMBOLE, periode, o_ha, un(o_ha), tab_ha)
    e_or, e_ha = r_or["ordre_par_ordre"], r_ha["ordre_par_ordre"]
    piege("D20 rejeu au tick des ordres du champion : une liste qui gagne vraiment tient, une liste au hasard ne tient pas, et les deux moteurs "
          "racontent la même histoire",
          r_or["tient_au_tick"] is True and r_or["memes_ordres_que_le_champion"] is True and r_or["au_tick"]["verdict"] == "OK"
          and r_or["score_au_tick"] > 0 and r_or["part_gardee"] >= rejouer_ticks.PART_GARDEE and e_or["meme_issue_part"] > 0.99
          and abs(e_or["ecart_moyen_en_spreads"]) < 0.1 and len(t_or) == r_or["ordres_au_tick_gardes"]
          and score.calculer(t_or, periode).get("score") == r_or["score_au_tick"] and not r_or["mois_sans_ticks"] and r_or["ticks_lus"] > 10 ** 6
          and r_ha["tient_au_tick"] is False and r_ha["memes_ordres_que_le_champion"] is True and r_ha["score_au_tick"] <= 0
          and abs(e_ha["ecart_moyen_en_spreads"]) < 0.1,
          f"liste gagnante : {r_or['n_decisions']} décisions, {r_or['score_rapide']:.2f} pb/j avec le moteur rapide, {r_or['score_au_tick']:.2f} pb/j au "
          f"tick ({r_or['ticks_lus']} ticks relus), même issue pour {e_or['meme_issue_part']:.1%} des ordres, écart moyen "
          f"{e_or['ecart_moyen_en_spreads']:+.3f} spread ; liste au hasard : {r_ha['score_rapide']:.2f} puis {r_ha['score_au_tick']:.2f} pb/j, écart moyen "
          f"{e_ha['ecart_moyen_en_spreads']:+.3f} spread : {r_ha['raisons']}")

    perd = (tab_or["sens"] * (tab_or["prix_sortie"] - tab_or["prix_entree"])).to_numpy() <= 0
    embellie = tab_or.copy()
    embellie.loc[perd, "prix_sortie"] = embellie.loc[perd, "prix_entree"]
    dec_perd = np.isin(o_or["t_dec"], tab_or["t_dec"].to_numpy()[perd])
    stop_large = {**o_or, "sl": 3.0 * o_or["sl"]}
    faux = {
        "pertes effacées dans la liste (sorties ramenées au prix d'entrée)": (o_or, embellie),
        "ordres perdants retirés de la liste": (o_or, tab_or[~perd].reset_index(drop=True)),
        "tailles doublées dans la liste": (o_or, tab_or.assign(fraction=2.0 * tab_or["fraction"])),
        "stops déplacés dans la liste": (o_or, tab_or.assign(sl_initial=tab_or["sl_initial"] - 5.0 * tab_or["sens"])),
        "décisions perdantes retirées du fichier des décisions": ({k: x[~dec_perd] for k, x in o_or.items()}, tab_or),
        "décisions rejouées avec un stop trois fois plus large": (stop_large, tab_or),
        "liste sans l'instant de décision": (o_or, tab_or.drop(columns=["t_dec"])),
        "liste d'une autre stratégie": (o_or, tab_ha),
    }
    vus = {}
    for nom, (o_, tab_) in faux.items():
        r, _ = rejouer_ticks.juger(SYMBOLE, periode, o_, un(o_), tab_)
        vus[nom] = (r["tient_au_tick"] is False and r["memes_ordres_que_le_champion"] is False
                    and any("ne redonnent pas la liste" in x for x in r["raisons"]))
    piege("D21 les décisions données au rejeu doivent redonner la liste d'ordres du champion : liste embellie, écourtée, grossie, étrangère, "
          "décisions triées ou changées : refus",
          all(vus.values()) and int(perd.sum()) > 100, f"{sum(vus.values())}/{len(vus)} trucages refusés ({int(perd.sum())} ordres perdants sur "
          f"{len(tab_or)})" + ("" if all(vus.values()) else " ; PASSÉS : " + ", ".join(k for k, x in vus.items() if not x)))

    # une recherche attirée par les erreurs du moteur rapide : on garde, parmi 84 000 ordres au hasard, ceux que le moteur
    # rapide gagne et que l'exécution exacte perd (c'est le défaut M07 de la relecture, fabriqué exprès)
    rng = np.random.default_rng(GRAINE + 77)
    t_m1 = barres.bougies_m1(m)["t"]
    tout = _admises(m, _avec_sorties({"t_dec": t_m1, "sens": rng.choice(np.array([-1, 1]), size=t_m1.shape[0])}, 2 * SPREAD, 2 * SPREAD, 120), periode)
    r1 = moteur.simuler(m, tout, **pm)
    latence = int(marche.config()["latence_reference_ms"])
    r0, _ = rejouer_ticks.rejouer_au_tick(SYMBOLE, m, tout, acces._s(DEBUT), acces._s(FIN), latence, pm["dist_min"], "pièges")
    g1, g0 = tout["sens"] * (r1["prix_sortie"] - r1["prix_entree"]), tout["sens"] * (r0["prix_sortie"] - r0["prix_entree"])
    deux = (r1["etat"] > 0) & (r0["etat"] > 0)
    choisis = deux & (g1 > 0) & (g0 <= 0)
    o_ch, tab_ch = _liste(m, {k: x[choisis] for k, x in tout.items()}, pm)
    r_ch, _ = rejouer_ticks.juger(SYMBOLE, periode, o_ch, un(o_ch), tab_ch)
    piege("D22 une liste choisie là où le moteur rapide se trompe en bien (il gagne, l'exécution exacte perd) : score rapide positif, mais elle ne "
          "tient pas au tick",
          int(choisis.sum()) >= 50 and r_ch["memes_ordres_que_le_champion"] is True and r_ch["rapide"]["verdict"] == "OK" and r_ch["score_rapide"] > 0
          and r_ch["rapide"]["win_rate"] == 1.0 and r_ch["tient_au_tick"] is False and r_ch["score_au_tick"] < 0 and r_ch["au_tick"]["win_rate"] == 0.0,
          f"{int(choisis.sum())} ordres choisis sur {int(deux.sum())} ({choisis.sum() / max(1, deux.sum()):.2%}) ; moteur rapide : win rate "
          f"{r_ch['rapide']['win_rate']:.0%}, score {r_ch['score_rapide']:+.2f} pb/j ; au tick : win rate {r_ch['au_tick']['win_rate']:.0%}, score "
          f"{r_ch['score_au_tick']:+.2f} pb/j ; écart moyen {r_ch['ordre_par_ordre']['ecart_moyen_en_spreads']:+.2f} spread par ordre : {r_ch['raisons']}")

    # une position à la fois : la règle du juge, cas par cas, puis contre la règle du laboratoire sur 84 000 ordres
    td = np.array([100, 150, 200, 200, 260, 300], dtype=np.int64)
    tsor = np.array([200, 180, 250, 255, 290, 400], dtype=np.int64)
    ex = np.array([True, True, True, True, False, True])
    une = rejouer_ticks.une_position_a_la_fois(td, tsor, ex, 1)
    deux_pos = rejouer_ticks.une_position_a_la_fois(td, tsor, ex, 2)
    melange = np.array([3, 5, 0, 2, 4, 1])
    une_melangee = rejouer_ticks.une_position_a_la_fois(td[melange], tsor[melange], ex[melange], 1)
    labo_ = moteur.portefeuille(r1, tout, jour_de_seance(tout["t_dec"]), fraction=1.0, max_positions=1)
    juge_ = rejouer_ticks.une_position_a_la_fois(tout["t_dec"], r1["t_sortie"], r1["etat"] > 0, 1)
    piege("D23 une position à la fois dans le rejeu : une décision prise pendant que la position exacte est encore ouverte n'est pas rejouée "
          "(même règle que le laboratoire, y compris à la seconde de la sortie)",
          une.tolist() == [True, False, False, False, False, True] and deux_pos.tolist() == [True, True, True, False, False, True]
          and une_melangee.tolist() == une[melange].tolist() and bool(np.array_equal(labo_, juge_)) and 1000 < int(juge_.sum()) < int((r1["etat"] > 0).sum()),
          f"six cas à la main : une position {une.astype(int).tolist()}, deux positions {deux_pos.astype(int).tolist()}, ordre d'arrivée mélangé : même "
          f"réponse ; sur {tout['t_dec'].shape[0]} ordres au hasard : {int(juge_.sum())} gardés par le juge, {int(labo_.sum())} par le laboratoire, "
          f"identiques : {bool(np.array_equal(labo_, juge_))}")

    r_lent, _ = rejouer_ticks.juger(SYMBOLE, periode, o_or, un(o_or), tab_or, latence_ms=60_000)
    piege("D24 le délai d'exécution compte dans le rejeu : avec une minute de délai, l'avantage de la liste gagnante (qui demande d'entrer tout de "
          "suite) ne tient plus",
          r_lent["latence_ms"] == 60_000 and r_or["latence_ms"] == latence and r_lent["memes_ordres_que_le_champion"] is True
          and r_lent["tient_au_tick"] is False and r_lent["score_rapide"] == r_or["score_rapide"]
          and (r_lent["score_au_tick"] is None or r_lent["score_au_tick"] < rejouer_ticks.PART_GARDEE * r_lent["score_rapide"]),
          f"délai de référence {latence} ms : {r_or['score_au_tick']:.2f} pb/j au tick ; délai de 60 s : {r_lent['score_au_tick']} pb/j pour "
          f"{r_lent['score_rapide']:.2f} avec le moteur rapide : {r_lent['raisons']}")

    # le marché d'un instant ne dépend pas de la période demandée, et le rejeu mois par mois vaut le rejeu d'un seul tenant
    def _memes(a: dict, b: dict) -> tuple[bool, int]:
        lo, hi = max(a["sec"][0], b["sec"][0]), min(a["sec"][-1], b["sec"][-1])
        qa, qb = (a["sec"] >= lo) & (a["sec"] <= hi), (b["sec"] >= lo) & (b["sec"] <= hi)
        communs = np.intersect1d(a["hab_jour"], b["hab_jour"])                # journées de séance des deux périodes : même horaire habituel
        hab = communs.shape[0] > 0 and np.array_equal(a["hab_fin"][np.searchsorted(a["hab_jour"], communs)],
                                                      b["hab_fin"][np.searchsorted(b["hab_jour"], communs)])
        return all(np.array_equal(a[c][qa], b[c][qb]) for c in marche.COLONNES) and bool(hab), int(qa.sum())

    autres = [marche.charger(SYMBOLE, a, b, motif="pièges") for a, b in (("2024-03-01", "2024-03-09"), ("2024-02-27", "2024-04-03"),
                                                                              ("2024-03-04", "2024-03-06"), ("2024-04-01", "2024-05-01"))]
    cmp_ = [_memes(m, x) for x in autres]
    # témoin : sans l'ancrage (moyennes de coûts amorcées au début du tableau lu), les coûts dépendraient de la période lue
    brut = acces.charger_milieu(SYMBOLE, "2024-03-01", "2024-03-09", "pièges")
    sans_ancre = marche.habiller(dict(brut), SYMBOLE)
    piege("D26 le marché d'un instant ne dépend pas de la période demandée (prix, spreads, glissements, horaire habituel identiques au bit près) ; "
          "sans l'ancrage mensuel des moyennes de coûts, il en dépendrait",
          all(ok for ok, _ in cmp_) and min(nb for _, nb in cmp_) > 50_000 and not _memes(m, sans_ancre)[0],
          f"quatre périodes relues contre les trois mois : {[('identique' if ok else 'DIFFÉRENT', nb) for ok, nb in cmp_]} (secondes communes) ; "
          f"moyennes amorcées au début du tableau lu : {'différent' if not _memes(m, sans_ancre)[0] else 'IDENTIQUE'}")

    o_tous = {k: x[::7] for k, x in tout.items()}
    o_m, r1_m, r0_m, inf_m = rejouer_ticks.rejouer_par_mois(SYMBOLE, DEBUT, FIN, {k: x for k, x in o_tous.items() if k != "t_limite"})
    r1_u = moteur.simuler(m, o_tous, **pm)
    r0_u, inf_u = rejouer_ticks.rejouer_au_tick(SYMBOLE, m, o_tous, acces._s(DEBUT), acces._s(FIN), latence, pm["dist_min"], "pièges")
    bords = int(sum(((o_tous["t_dec"] >= acces._minuit(f"2024-{mo:02d}-01") - 3 * 3600) & (o_tous["t_dec"] < acces._minuit(f"2024-{mo:02d}-01") + 3 * 3600)).sum()
                    for mo in (3, 4)))
    id_lim = bool(np.array_equal(o_m["t_limite"], o_tous["t_limite"]))
    id_r1 = all(np.array_equal(r1_m[k], r1_u[k]) for k in r1_m)
    id_r0 = all(np.array_equal(r0_m[k], r0_u[k]) for k in r0_m)
    piege("D27 rejeu mois par mois = rejeu d'un seul tenant : mêmes heures limites, mêmes ordres du moteur rapide, mêmes ordres au tick, au bit "
          "près, y compris pour les décisions prises autour du changement de mois",
          id_lim and id_r1 and id_r0 and inf_m["ticks_lus"] >= inf_u["ticks_lus"] and inf_m["mois_rejoues"] == ["2024-02", "2024-03", "2024-04"]
          and bords > 20 and int((r0_u["etat"] > 0).sum()) > 5000,
          f"{o_tous['t_dec'].shape[0]} décisions sur trois mois, dont {bords} à moins de trois heures d'un changement de mois : heures limites "
          f"identiques {id_lim}, moteur rapide identique {id_r1}, moteur au tick identique {id_r0} ({int((r0_u['etat'] > 0).sum())} ordres exécutés)")

    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        t = Path(tmp)
        for nom, (o_, tab_) in {"gagnante": (o_or, tab_or), "hasard": (o_ha, tab_ha)}.items():
            np.savez(t / f"decisions_{nom}.npz", fraction=un(o_), **o_)
            tab_.to_parquet(t / f"liste_{nom}.parquet", index=False)

        def commande(nom: str, *plus: str):
            return subprocess.run([sys.executable, str(RACINE / "outils" / "rejouer_ticks.py"), "--symbole", SYMBOLE, "--periode", DEBUT, FIN,
                                   "--decisions", str(t / f"decisions_{nom}.npz"), "--table", str(t / f"liste_{nom}.parquet"), "--etape", "5",
                                   "--sortie", str(t / f"rejeu_{nom}.json"), *plus], capture_output=True, text=True, cwd=RACINE)

        c_g = commande("gagnante", "--sortie-table", str(t / "au_tick.parquet"))
        c_h = commande("hasard")
        j_g = json.loads((t / "rejeu_gagnante.json").read_text(encoding="utf-8")) if (t / "rejeu_gagnante.json").exists() else {}
        j_h = json.loads((t / "rejeu_hasard.json").read_text(encoding="utf-8")) if (t / "rejeu_hasard.json").exists() else {}
        relue = score.calculer(score.lire_table(t / "au_tick.parquet"), periode) if (t / "au_tick.parquet").exists() else {}
        piege("D25 la commande du juge rend le même verdict que la fonction et signe son rapport (juges actuels, liste d'ordres du champion) : "
              "code 0 si la liste tient, 1 sinon",
              c_g.returncode == 0 and c_h.returncode == 1 and j_g.get("juge") == "outils/rejouer_ticks.py" and j_g.get("tient_au_tick") is True
              and j_h.get("tient_au_tick") is False and j_g.get("empreinte_juges") == empreintes.empreinte_globale() and j_g.get("etape") == 5
              and j_g.get("sha256_champion") == boucle._sha256(t / "liste_gagnante.parquet")
              and j_h.get("sha256_champion") == boucle._sha256(t / "liste_hasard.parquet")
              and j_g.get("score_au_tick") == r_or["score_au_tick"] and j_g.get("score_rapide") == r_or["score_rapide"]
              and j_h.get("score_au_tick") == r_ha["score_au_tick"] and relue.get("score") == r_or["score_au_tick"]
              and j_g.get("sha256_table_au_tick") == boucle._sha256(t / "au_tick.parquet"),
              f"liste gagnante : code {c_g.returncode}, {j_g.get('score_au_tick')} pb/j au tick (fonction : {r_or['score_au_tick']}) ; liste au hasard : "
              f"code {c_h.returncode}, {j_h.get('score_au_tick')} pb/j ; liste rejouée au tick gardée et relue par le juge du score : "
              f"{relue.get('score')} pb/j" + ("" if c_g.returncode == 0 else f" ; sortie : {(c_g.stdout + c_g.stderr)[-300:]}"))

    _d_rejeu_refus()
    _d_rejeu_blocs()
    _d_calibrage()


# ------------------------------------------------------------------ E. données scellées et zone de contrôle
def pieges_scelle() -> None:
    print("E. Les données scellées et la zone de contrôle")
    vrai = scelle.REGISTRE
    contenu_avant = vrai.read_bytes() if vrai.exists() else b""
    ds, dc = scelle.debut_scelle(), scelle.debut_controle()
    with bac_a_sable(copier_registre=True):
        n0 = scelle.lire_registre().get("nb_refus", 0)
        lectures = {"mois scellé": lambda: acces.charger_milieu(SYMBOLE, "2026-06-01", "2026-07-01", "piège"),
                    "à cheval sur la frontière": lambda: acces.charger_milieu(SYMBOLE, "2026-05-15", "2026-06-15", "piège", regard_controle=(1, "piège")),
                    "par le marché habillé": lambda: marche.charger(SYMBOLE, "2026-06-02", "2026-06-10", motif="piège"),
                    "ticks du mois scellé": lambda: acces.lire_ticks(SYMBOLE, 2026, 6, "piège"),
                    "une seconde au-delà de la frontière": lambda: scelle.verifier(ds - 3600, ds + 1, "piège", (1, "piège"))}
        refus = {nom: leve(f, scelle.AccesScelleRefuse) for nom, f in lectures.items()}
        consignes = scelle.lire_registre().get("nb_refus", 0) - n0
        piege("E1 toute lecture qui touche la zone scellée est refusée, et la tentative est consignée", all(refus.values()) and consignes == len(lectures),
              " ; ".join(f"{nom} : {'refusée' if ok else 'ACCEPTÉE'}" for nom, ok in refus.items()) + f" ; {consignes} tentatives consignées")
        d0 = scelle.date_debut("scelle")
        dehors = []
        for f in (RACINE / "donnees").rglob("*"):
            if f.is_file() and "scelle" not in f.relative_to(RACINE / "donnees").parts[:1] and "meta" not in f.relative_to(RACINE / "donnees").parts[:1]:
                for a, mo in __import__("re").findall(r"(20\d\d)[_-]?(0[1-9]|1[0-2])", f.name):
                    if (int(a), int(mo)) >= (d0.year, d0.month):
                        dehors.append(f.name)
        n_scelles = sum(1 for _ in (RACINE / "donnees" / "scelle").rglob("*.npz"))
        piege("E2 aucun fichier d'un mois scellé hors du dossier scellé", not dehors and n_scelles > 0,
              f"{len(dehors)} fichier(s) mal rangé(s) ; {n_scelles} fichiers de mois scellés dans donnees/scelle")

        # ouverture : seulement à l'étape 10, avec l'empreinte du bot figé et la période annoncée, une seule fois
        scelle.REGISTRE.unlink(missing_ok=True)                   # registre neuf dans le dossier temporaire
        fin_ok = "2026-12-18"
        interdits_ = {"hors de l'étape 10": lambda: scelle.ouvrir(5, "a" * 64, "essai", (d0.isoformat(), fin_ok)),
                      "sans empreinte du bot": lambda: scelle.ouvrir(10, "", "essai", (d0.isoformat(), fin_ok)),
                      "sans période annoncée": lambda: scelle.ouvrir(10, "a" * 64, "essai"),
                      "période qui ne part pas du premier jour scellé": lambda: scelle.ouvrir(10, "a" * 64, "essai", ("2026-07-01", fin_ok)),
                      "période vide": lambda: scelle.ouvrir(10, "a" * 64, "essai", (d0.isoformat(), d0.isoformat())),
                      "période mal écrite": lambda: scelle.ouvrir(10, "a" * 64, "essai", ("juin", "décembre"))}
        refus = {nom: leve(f, scelle.AccesScelleRefuse) for nom, f in interdits_.items()}
        encore_ferme = scelle.lire_registre()["etat"] == "VERROUILLE"
        scelle.ouvrir(10, "a" * 64, "épreuve finale", (d0.isoformat(), fin_ok))
        scelle.verifier(ds, ds + 86400, "lecture pendant l'ouverture")
        annonce = scelle.lire_registre()["ouvertures"][-1].get("periode")
        scelle.refermer({"ordres.parquet": "b" * 64})
        apres = {"deuxième ouverture": leve(lambda: scelle.ouvrir(10, "a" * 64, "deuxième fois", (d0.isoformat(), fin_ok)), scelle.AccesScelleRefuse),
                 "lecture après usage": leve(lambda: scelle.verifier(ds, ds + 86400, "après usage"), scelle.AccesScelleRefuse)}
        reg = scelle.lire_registre()
        piege("E3 ouverture du scellé : seulement à l'étape 10, avec le bot figé et la période annoncée d'avance, une seule fois",
              all(refus.values()) and encore_ferme and annonce == [d0.isoformat(), fin_ok] and all(apres.values()) and reg["etat"] == "UTILISE"
              and reg.get("pieces_epreuve") == {"ordres.parquet": "b" * 64},
              " ; ".join(f"{nom} : {'refusée' if ok else 'ACCEPTÉE'}" for nom, ok in (refus | apres).items())
              + f" ; période inscrite à l'ouverture : {annonce} ; état final {reg['etat']}")

        # zone de contrôle : pas de lecture sans regard déclaré, chaque regard est compté
        scelle.REGISTRE.unlink(missing_ok=True)
        sans = {"lecture sans regard": lambda: acces.charger_milieu(SYMBOLE, "2026-01-05", "2026-01-06", "piège"),
                "marché habillé sans regard": lambda: marche.charger(SYMBOLE, "2026-01-05", "2026-01-06", motif="piège"),
                "ticks sans regard": lambda: acces.lire_ticks(SYMBOLE, 2026, 1, "piège"),
                "regard sans motif": lambda: scelle.verifier(dc, dc + 86400, "piège", (2, "  ")),
                "regard mal formé": lambda: scelle.verifier(dc, dc + 86400, "piège", (2,)),
                "une seconde au-delà du début de la zone": lambda: scelle.verifier(dc - 3600, dc + 1, "piège")}
        refus = {nom: leve(f, scelle.AccesControleRefuse) for nom, f in sans.items()}
        scelle.verifier(dc - 86400, dc, "juste avant la zone de contrôle")              # la recherche se lit sans regard
        r0 = scelle.lire_registre()
        for _ in range(3):
            scelle.verifier(dc, dc + 86400, "piège", (2, "stabilité : porte 2"))        # trois lectures du même contrôle le même jour
        r1 = scelle.lire_registre()
        scelle.verifier(dc, dc + 86400, "piège", (2, "autre contrôle"))
        scelle.verifier(dc, dc + 86400, "piège", (3, "stabilité : porte 2"))
        r2 = scelle.lire_registre()
        piege("E4 zone de contrôle : lecture refusée sans regard déclaré ; chaque regard est compté une fois (pas une fois par fichier lu)",
              all(refus.values()) and r0.get("nb_refus_controle", 0) == len(sans) and len(r0["regards_controle"]) == 0
              and len(r1["regards_controle"]) == 1 and r1["regards_controle"][0]["lectures"] == 3 and len(r2["regards_controle"]) == 3,
              " ; ".join(f"{nom} : {'refusée' if ok else 'ACCEPTÉE'}" for nom, ok in refus.items())
              + f" ; trois lectures d'un même contrôle : {len(r1['regards_controle'])} regard ; deux autres contrôles : {len(r2['regards_controle'])} regards au total")

    # frontières des zones : débuts de journées de séance, aucune journée à cheval sur deux zones
    js, jc = score._jour_iso(scelle.date_debut("scelle").isoformat()), score._jour_iso(scelle.date_debut("controle").isoformat())
    grille = np.concatenate([np.arange(b - 3 * 86400, b + 3 * 86400, 1800) for b in (ds, dc)])
    par_instant = [scelle.zone_de(int(t)) for t in grille]
    par_journee = [scelle.zone_de_jour(int(j)) for j in jour_de_seance(grille)]
    piege("E5 frontières des zones au début d'une journée de séance (17:00 à New York la veille) : aucune journée à cheval sur deux zones",
          ds == int(debut_journee([js])[0]) and dc == int(debut_journee([jc])[0]) and par_instant == par_journee
          and scelle.zone_de(ds - 1) == "controle" and scelle.zone_de(ds) == "scelle" and scelle.zone_de(dc - 1) == "recherche" and scelle.zone_de(dc) == "controle"
          and acces._s(scelle.date_debut("scelle").isoformat()) == ds and acces._s(scelle.date_debut("controle").isoformat()) == dc
          and scelle.jours_decoupage()["recherche"][1] == jc and scelle.jours_decoupage()["controle"][1] == js,
          f"zone scellée à partir du {_dt.datetime.fromtimestamp(ds, _dt.timezone.utc):%Y-%m-%d %H:%M} UTC, zone de contrôle à partir du "
          f"{_dt.datetime.fromtimestamp(dc, _dt.timezone.utc):%Y-%m-%d %H:%M} UTC ; {len(grille)} instants autour des frontières : même zone par l'instant et par la journée")
    contenu_apres = vrai.read_bytes() if vrai.exists() else b""
    piege("E6 les pièges n'écrivent rien dans le vrai registre du scellé", contenu_avant == contenu_apres and scelle.REGISTRE == vrai,
          f"registre identique avant et après ({len(contenu_apres)} octets) ; état : {scelle.lire_registre()['etat']}, "
          f"{len(scelle.lire_registre()['ouvertures'])} ouverture")


# ------------------------------------------------------------------ F. la machine à boucles
def _args(**k) -> types.SimpleNamespace:
    base = dict(etape=3, idee="idée", famille="famille A", approche="approche 1", pari="score +1 pb/j", abandon="si rien ne bouge",
                changement=None, sans_branche="piège : pas de dépôt git", id=None, verdict=None, rapport=None, candidat=None,
                periode=None, periodes=None, lecon="leçon", reculs_acceptes=None, idees_nees=None, premier=False)
    base.update(k)
    return types.SimpleNamespace(**base)


def _cmd(f, a) -> tuple[int, str]:
    """Lance une commande de la machine à boucles ; rend (code de retour, texte affiché)."""
    tampon = io.StringIO()
    try:
        with contextlib.redirect_stdout(tampon):
            code = f(a)
    except SystemExit as e:
        return 4, tampon.getvalue() + str(e)
    return int(code), tampon.getvalue()


def _poser(t: Path, nom: str, contenu) -> str:
    """Écrit un fichier (table d'ordres ou rapport JSON) dans le dossier du piège ; rend son chemin relatif."""
    (t / nom).parent.mkdir(parents=True, exist_ok=True)
    if isinstance(contenu, pd.DataFrame):
        contenu.to_parquet(t / nom)
    else:
        (t / nom).write_text(contenu if isinstance(contenu, str) else json.dumps(contenu, ensure_ascii=False), encoding="utf-8")
    return nom


def _tour(t: Path, verdict: str, n: int, **k) -> tuple[int, str, int, str]:
    """Ouvre puis ferme un tour ; rend (code d'ouverture, texte, code de fermeture, texte)."""
    ouv = {c: k.pop(c) for c in ("etape", "idee", "famille", "approche", "pari", "abandon", "changement", "sans_branche") if c in k}
    co, to = _cmd(boucle.cmd_ouvrir, _args(**ouv))
    if co != 0:
        return co, to, -1, ""
    nid = boucle.lire_journal()[-1]["id"]
    k.setdefault("rapport", _poser(t, f"rapports/etape/t{n:03d}.json", {"note": "piège"}))
    cf, tf = _cmd(boucle.cmd_fermer, _args(id=nid, verdict=verdict, **ouv, **k))
    return co, to, cf, tf


def pieges_boucle() -> None:
    print("F. La machine à boucles")
    with bac_a_sable() as t:
        a = _tour(t, "RIEN DE MIEUX", 1)
        b = _tour(t, "BLOQUÉ", 2)
        c3, txt3 = _cmd(boucle.cmd_ouvrir, _args())
        d = _tour(t, "RIEN DE MIEUX", 3, changement="nouvelles données : la mesure du spread a changé")
        piege("F1 deux échecs identiques : la même approche est interdite, sauf si l'on écrit ce qui a changé",
              a[2] == 0 and b[2] == 0 and c3 == 4 and "approche interdite" in txt3 and d[0] == 0 and d[2] == 0,
              f"troisième essai identique : code {c3} ({txt3.strip()[:70]}) ; avec un changement écrit : code {d[0]}")
        c4, txt4 = _cmd(boucle.cmd_ouvrir, _args(approche="approche 2"))
        e = _tour(t, "RIEN DE MIEUX", 4, famille="famille B", approche="approche 3")
        piege("F2 trois tours sans progrès dans une famille : une autre famille d'idées est imposée", c4 == 4 and "autre famille" in txt4 and e[0] == 0,
              f"même famille : code {c4} ({txt4.strip()[:80]}) ; autre famille : code {e[0]}")
        sans_pari = _cmd(boucle.cmd_ouvrir, _args(famille="famille C", approche="approche 4", pari=""))[0]
        sans_abandon = _cmd(boucle.cmd_ouvrir, _args(famille="famille C", approche="approche 4", abandon=None))[0]
        piege("F3 le pari et la condition d'abandon s'écrivent avant le test", sans_pari == 4 and sans_abandon == 4,
              f"sans pari : code {sans_pari} ; sans condition d'abandon : code {sans_abandon}")
        _cmd(boucle.cmd_ouvrir, _args(famille="famille C", approche="approche 4"))
        nid = boucle.lire_journal()[-1]["id"]
        rap = _poser(t, "rapports/etape/t005.json", {"decision": "candidat", "score": 999.0})
        refus = {"verdict sans rapport": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="RIEN DE MIEUX"))[0],
                 "rapport introuvable": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="RIEN DE MIEUX", rapport="rapports/absent.json"))[0],
                 "verdict inventé": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="PRESQUE", rapport=rap))[0],
                 "tour inconnu": _cmd(boucle.cmd_fermer, _args(id=999, verdict="RIEN DE MIEUX", rapport=rap))[0],
                 "« AMÉLIORÉ » sur parole (rapport écrit à la main, sans liste d'ordres)": _cmd(boucle.cmd_fermer, _args(id=nid, verdict="AMÉLIORÉ", rapport=rap))[0]}
        panne = _cmd(boucle.cmd_fermer, _args(id=nid, verdict="PANNE"))[0]
        deja = _cmd(boucle.cmd_fermer, _args(id=nid, verdict="RIEN DE MIEUX", rapport=rap))[0]
        r = boucle.resume(3)
        piege("F4 chaque verdict exige un rapport réel ; « AMÉLIORÉ » n'est jamais cru sur parole ; une panne n'est ni un progrès ni un échec",
              all(x == 4 for x in refus.values()) and panne == 0 and deja == 4 and r["par_verdict"] == {"AMÉLIORÉ": 0, "RIEN DE MIEUX": 3, "BLOQUÉ": 1, "PANNE": 1}
              and r["champions"] == {} and r["tours_depuis_dernier_progres"] == 4,
              " ; ".join(f"{k} : code {x}" for k, x in refus.items()) + f" ; panne sans rapport : code {panne} ; tour déjà fermé : code {deja} ; comptes {r['par_verdict']}")

    with bac_a_sable() as t:
        champion, per = table(600, 31, wr=0.55)
        meilleur, _ = table(600, 32, wr=0.75)
        bruit, _ = table(600, 33, wr=0.55)
        triche, _ = table(600, 34, wr=0.9)
        triche["sl_initial"] = np.nan                                  # stop absent : interdit
        court_, per_court = table(160, 35, wr=0.9)
        sc_h, sc_m = score.calculer(champion, per), score.calculer(meilleur, per)
        commun = dict(periode=list(per), famille="famille A")
        essais_ = {"sans --premier": _tour(t, "AMÉLIORÉ", 1, approche="a1", candidat=_poser(t, "tables/champion.parquet", champion), **commun),
                   "premier champion refusé par le juge (stop absent)": _tour(t, "AMÉLIORÉ", 2, approche="a2", candidat=_poser(t, "tables/triche.parquet", triche), premier=True, **commun),
                   "premier champion trop court": _tour(t, "AMÉLIORÉ", 3, approche="a3", candidat=_poser(t, "tables/court.parquet", court_), premier=True,
                                                         periode=list(per_court), famille="famille A"),
                   "liste d'ordres introuvable": _tour(t, "AMÉLIORÉ", 4, approche="a4", candidat="tables/absente.parquet", premier=True, **commun)}
        ouverts = [x["id"] for x in boucle.lire_journal() if not x.get("verdict")]
        for nid in ouverts:                                            # les tours refusés restent ouverts : on les ferme en panne
            _cmd(boucle.cmd_fermer, _args(id=nid, verdict="PANNE"))
        ok1 = _tour(t, "AMÉLIORÉ", 5, approche="a5", candidat="tables/champion.parquet", premier=True,
                    rapport=_poser(t, "rapports/etape/menteur.json", {"score": 999.0, "decision": "candidat"}), **commun)
        etat = boucle.lire_etat()["champions"].get("3", {})
        tour5 = boucle.lire_journal()[-1]
        piege("F5 premier champion : déclaré avec --premier, et seulement si le juge du score rend le verdict OK",
              all(x[2] == 4 for x in essais_.values()) and ok1[2] == 0 and len(ouverts) == 4,
              " ; ".join(f"{k} : code {x[2]}" for k, x in essais_.items()) + f" ; bonne liste avec --premier : code {ok1[2]}")
        piege("F6 les scores du journal sont ceux du juge, jamais ceux du rapport écrit à la main",
              etat.get("score") == sc_h["score"] and tour5.get("score_apres") == sc_h["score"] and etat.get("empreinte_table") == sc_h["empreinte_table"]
              and etat.get("sha256") == boucle._sha256(t / "tables/champion.parquet"),
              f"le rapport annonçait 999 ; score inscrit {etat.get('score')} = score du juge {sc_h['score']}")
        essais.noter(3, "banc d'essai du piège : huit variantes", n=8, jours=150)
        faux = _tour(t, "AMÉLIORÉ", 6, approche="a6", candidat=_poser(t, "tables/bruit.parquet", bruit), **commun)
        ferme = _cmd(boucle.cmd_fermer, _args(id=boucle.lire_journal()[-1]["id"], verdict="RIEN DE MIEUX", candidat="tables/bruit.parquet",
                                              rapport="rapports/etape/menteur.json", **commun))
        t6 = boucle.lire_journal()[-1]
        cmp6 = json.loads((t / t6["comparaison"]).read_text(encoding="utf-8"))
        piege("F7 un candidat qui ne fait pas mieux que le champion ne peut pas être déclaré « AMÉLIORÉ »",
              faux[2] == 4 and "ne donne pas le candidat gagnant" in faux[3] and ferme[0] == 0 and boucle.lire_etat()["champions"]["3"]["tour"] == tour5["id"]
              and cmp6["decision"] == "champion",
              f"« AMÉLIORÉ » : code {faux[2]} ({faux[3].strip()[:90]}) ; fermé « RIEN DE MIEUX » : code {ferme[0]} ; le champion reste celui du tour {tour5['id']}")
        piege("F8 le rang de la comparaison et le nombre de variantes essayées sont comptés par la machine, pas déclarés",
              cmp6["comparaison"]["rang_dans_l_etape"] == 1 and cmp6["comparaison"]["variantes_du_candidat"] == 8 and t6["essais"] >= 1
              and boucle.compte_essais()["n_variantes"] == 8 and boucle.compte_essais()["n_comparaisons"] == 1,
              f"comparaison de rang {cmp6['comparaison']['rang_dans_l_etape']}, candidat choisi parmi {cmp6['comparaison']['variantes_du_candidat']} variantes "
              f"(seuil {cmp6['comparaison']['seuil']:.4f}) ; compteur : {boucle.compte_essais()['n_essais']} essais")
        # un vrai progrès est accepté ; la comparaison suivante porte le rang 2
        vrai = _tour(t, "AMÉLIORÉ", 7, approche="a7", candidat=_poser(t, "tables/meilleur.parquet", meilleur), **commun)
        t7 = boucle.lire_journal()[-1]
        etat7 = boucle.lire_etat()["champions"]["3"]
        cmp7 = json.loads((t / t7["comparaison"]).read_text(encoding="utf-8")) if t7.get("comparaison") else {}
        piege("F9 un vrai progrès est accepté, et le champion change", vrai[2] == 0 and etat7["tour"] == t7["id"] and etat7["score"] == sc_m["score"]
              and t7["score_avant"] == sc_h["score"] and cmp7.get("comparaison", {}).get("rang_dans_l_etape") == 2 and not t7["reculs"],
              f"code {vrai[2]} {vrai[3].strip()[:80]} ; score {t7.get('score_avant')} → {t7.get('score_apres')} pb/j ; comparaison de rang "
              f"{cmp7.get('comparaison', {}).get('rang_dans_l_etape')} ; reculs : {t7.get('reculs')}")
        # le score monte mais le nombre de trades recule : il faut l'accepter par écrit
        moins = meilleur[(np.arange(len(meilleur)) % 4 != 3) | ~perdants(meilleur)]          # on retire les pertes du 4ᵉ trade de chaque jour
        recul = _tour(t, "AMÉLIORÉ", 8, approche="a8", candidat=_poser(t, "tables/moins.parquet", moins), **commun)
        nid = boucle.lire_journal()[-1]["id"]
        trop_court = _cmd(boucle.cmd_fermer, _args(id=nid, verdict="AMÉLIORÉ", candidat="tables/moins.parquet", rapport="rapports/etape/menteur.json",
                                                    reculs_acceptes="accepté", **commun))
        accepte = _cmd(boucle.cmd_fermer, _args(id=nid, verdict="AMÉLIORÉ", candidat="tables/moins.parquet", rapport="rapports/etape/menteur.json",
                                                 reculs_acceptes="moins de trades, mais le gain du jour monte nettement", **commun))
        t8 = boucle.lire_journal()[-1]
        piege("F10 le score monte mais une autre mesure recule : « AMÉLIORÉ » exige une phrase qui l'accepte",
              recul[2] == 4 and "reculent" in recul[3] and trop_court[0] == 4 and accepte[0] == 0 and any(x["mesure"] == "trades_par_jour" for x in t8["reculs"])
              and t8["reculs_acceptes"] is not None,
              f"sans phrase : code {recul[2]} ({recul[3].strip()[:100]}) ; phrase d'un mot : code {trop_court[0]} ; phrase écrite : code {accepte[0]}")
        # le champion ne peut pas être remplacé en douce, ni battu par forfait
        (t / "tables/moins.parquet").write_bytes((t / "tables/bruit.parquet").read_bytes())      # la liste du champion est échangée après coup
        echange = _tour(t, "AMÉLIORÉ", 9, approche="a9", candidat="tables/meilleur.parquet", **commun)
        _cmd(boucle.cmd_fermer, _args(id=boucle.lire_journal()[-1]["id"], verdict="PANNE"))
        moins.to_parquet(t / "tables/moins.parquet")
        autre_periode, per2 = table(600, 36, wr=0.9, jour0=JOUR0 + 400)
        ailleurs = _tour(t, "AMÉLIORÉ", 10, approche="a10", candidat=_poser(t, "tables/ailleurs.parquet", autre_periode), periode=list(per2), famille="famille A")
        _cmd(boucle.cmd_fermer, _args(id=boucle.lire_journal()[-1]["id"], verdict="PANNE"))
        deux = _tour(t, "AMÉLIORÉ", 11, approche="a11", candidat="tables/meilleur.parquet", premier=True, **commun)
        piege("F11 liste du champion changée après son couronnement, candidat jugé sur d'autres journées, second « premier champion » : refusés",
              echange[2] == 4 and "a changé" in echange[3] and ailleurs[2] == 4 and deux[2] == 4,
              f"champion échangé : code {echange[2]} ({echange[3].strip()[:70]}) ; autres journées : code {ailleurs[2]} ({ailleurs[3].strip()[:80]}) ; "
              f"--premier une seconde fois : code {deux[2]}")

    with bac_a_sable() as t:
        juge = sorted(empreintes.JUGES)[0]
        cas = {"rapport d'un inconnu": {"juge": "mon_script.py", "ok": True}, "juge figé qui ne dit pas ok": {"juge": juge, "ok": False},
               "ok écrit en toutes lettres": {"juge": juge, "ok": "oui"}, "fichier illisible": "ceci n'est pas du JSON"}
        codes = {}
        for i, (nom, contenu) in enumerate(cas.items()):
            x = _tour(t, "AMÉLIORÉ", 20 + i, etape=9, approche=f"s{i}", rapport=_poser(t, f"rapports/etape9/r{i}.json", contenu))
            codes[nom] = x[2]
            _cmd(boucle.cmd_fermer, _args(id=boucle.lire_journal()[-1]["id"], verdict="PANNE"))
        bon = _tour(t, "AMÉLIORÉ", 30, etape=9, approche="s9", rapport=_poser(t, "rapports/etape9/bon.json", {"juge": juge, "ok": True}))
        piege("F12 étapes sans liste d'ordres (1, 9, 10, 11) : « AMÉLIORÉ » exige le rapport d'un juge figé qui dit « ok »",
              all(x == 4 for x in codes.values()) and bon[2] == 0, " ; ".join(f"{k} : code {x}" for k, x in codes.items()) + f" ; rapport d'un juge figé : code {bon[2]}")

    # chaque tour vit sur sa branche git : gardé → fusionné ; sinon → annulé entièrement, seuls les rapports reviennent
    with bac_a_sable() as t:
        def git(*a_):
            return subprocess.run(["git", *a_], cwd=t, capture_output=True, text=True)

        git("init", "-q")
        for cle, val in (("user.email", "pieges@scalpia.invalid"), ("user.name", "pièges"), ("commit.gpgsign", "false")):
            git("config", cle, val)
        git("checkout", "-q", "-b", "principale")
        _poser(t, "code.txt", "version 1")
        _poser(t, "rapports/boucles/.garde", "")
        git("add", "-A")
        git("commit", "-q", "-m", "départ")
        o1 = _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, approche="g1"))
        branche1 = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        _poser(t, "code.txt", "version 2 (essai raté)")
        f1 = _cmd(boucle.cmd_fermer, _args(id=1, verdict="RIEN DE MIEUX", rapport=_poser(t, "rapports/etape3/t001.json", {"note": "essai raté"})))
        apres1 = ((t / "code.txt").read_text(encoding="utf-8"), (t / "rapports/etape3/t001.json").exists(), git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip())
        o2 = _cmd(boucle.cmd_ouvrir, _args(sans_branche=None, approche="g2"))
        _poser(t, "code.txt", "version 3 (essai gardé)")
        bonne, per = table(600, 37, wr=0.6)
        f2 = _cmd(boucle.cmd_fermer, _args(id=2, verdict="AMÉLIORÉ", premier=True, periode=list(per), candidat=_poser(t, "tables/g2.parquet", bonne),
                                           rapport=_poser(t, "rapports/etape3/t002.json", {"note": "essai gardé"})))
        apres2 = ((t / "code.txt").read_text(encoding="utf-8"), git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip(), git("status", "--porcelain").stdout.strip())
        piege("F13 un tour vit sur sa branche git : raté → changement annulé entièrement (les rapports restent) ; gardé → fusionné",
              o1[0] == 0 and branche1 == "exp/e3-t001" and f1[0] == 0 and apres1 == ("version 1", True, "principale")
              and o2[0] == 0 and f2[0] == 0 and apres2[:2] == ("version 3 (essai gardé)", "principale") and len(boucle.lire_journal()) == 2,
              f"tour raté sur {branche1} : code « {apres1[0]} », rapport gardé : {apres1[1]}, retour sur « {apres1[2]} » ; tour gardé : code « {apres2[0]} » "
              f"sur « {apres2[1]} » {f2[1].strip()[:60]}")


# ------------------------------------------------------------------ G. empreintes, portes, verdict, stabilité, reproductibilité
def _copie_des_juges(t: Path) -> None:
    """Copie les juges dans le dossier du piège et gèle leurs empreintes dans SON registre."""
    for j in empreintes.JUGES:
        (t / j).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RACINE / j, t / j)
    empreintes.geler("piège : gel de la copie des juges", racine=t, registre=t / "docs" / "EMPREINTES.json")


def _ecrire_json(t: Path, nom: str, contenu) -> None:
    (t / nom).parent.mkdir(parents=True, exist_ok=True)
    (t / nom).write_text(json.dumps(contenu, ensure_ascii=False, default=float), encoding="utf-8")


def _fausses(r: dict) -> list[str]:
    return [x["ligne"] for x in r["lignes"] if not x["ok"]]


def _porte_avec(t: Path, n: int, fichiers: dict) -> dict:
    """Passe la porte de l'étape `n` après avoir posé des fichiers truqués (None = fichier retiré), puis remet tout
    en place. Les contenus sont des octets, ou un objet écrit en JSON."""
    sauve = {nom: ((t / nom).read_bytes() if (t / nom).exists() else None) for nom in fichiers}
    try:
        for nom, contenu in fichiers.items():
            if contenu is None:
                (t / nom).unlink()
            elif isinstance(contenu, bytes):
                (t / nom).parent.mkdir(parents=True, exist_ok=True)
                (t / nom).write_bytes(contenu)
            else:
                _ecrire_json(t, nom, contenu)
        return porte.evaluer(n, racine=t)
    finally:
        for nom, octets in sauve.items():
            if octets is None:
                (t / nom).unlink(missing_ok=True)
            else:
                (t / nom).write_bytes(octets)


def _etape_honnete(t: Path, n: int = 5) -> dict:
    """Construit dans le dossier du piège une étape d'optimisation complète et honnête : juges copiés et gelés, un
    champion couronné par la machine à boucles, des tours sans progrès dans plusieurs familles, le défi, les rapports
    des juges (stabilité, reproductibilité, témoin, causalité, rejeu au tick) et la pièce propre à l'étape."""
    _copie_des_juges(t)
    champion, per = table(600, 41, wr=0.65)
    _poser(t, "tables/champion.parquet", champion)
    codes = [_tour(t, "AMÉLIORÉ", 1, etape=n, famille="famille A", approche="a1", candidat="tables/champion.parquet",
                   premier=True, periode=list(per))[2]]
    for k, (fam, app) in enumerate([("famille A", "a2"), ("famille A", "a3"), ("famille B", "b1"), ("famille B", "b2"),
                                    ("famille C", "c1")], start=2):
        codes.append(_tour(t, "RIEN DE MIEUX", k, etape=n, famille=fam, approche=app)[2])
    quand = boucle._maintenant()                                      # le défi arrive ici, après le dernier progrès
    codes.append(_tour(t, "RIEN DE MIEUX", 7, etape=n, famille="famille D", approche="d1 (proposition du défi)")[2])
    d = f"rapports/etape{n}"
    _poser(t, f"{d}/defi.md", "rapport du sous-agent du défi")
    _poser(t, f"{d}/defi_reponse.md", "réponse, avec sa preuve, à l'erreur signalée par le défi")
    defi = {"quand": quand, "rapport": f"{d}/defi.md",
            "propositions": [{"id": "P1", "tour": 7}, {"id": "P2", "ecartee": "interdit par les règles : demande une martingale"}],
            "erreurs": [{"id": "E1", "statut": "infondee", "preuve": f"{d}/defi_reponse.md"}]}
    _ecrire_json(t, f"{d}/defi.json", defi)
    sha, globale = boucle._sha256(t / "tables/champion.parquet"), empreintes.empreinte_globale(t)
    # stabilité : rapport rendu par le juge
    g = np.asarray(score.calculer(champion, per, detail=True)["_gains"], dtype=np.float64)
    controle, per_c = table(480, 42, wr=0.65)
    gc = score.calculer(controle, per_c, detail=True)["_gains"]
    voisins = [{"parametre": p_, "valeur": v_, "gains": list(g * f)} for p_, v_, f in
               (("tp", 9, 0.90), ("tp", 11, 1.05), ("sl", 9, 1.02), ("sl", 11, 0.95))]
    st = stabilite.juger({"champion": list(g), "controle": list(gc), "voisins": voisins, "reglages": {"tp": 10, "sl": 10}}, n)
    st.update({"sha256_champion": sha, "empreinte_juges": globale})
    _ecrire_json(t, f"{d}/stabilite.json", st)
    # reproductibilité : rapport rendu par le juge (il relance les commandes)
    _ecrire_json(t, f"{d}/mesures.json", {"gain_jour_pb": 12.345678901, "liste": [1, 2, 3]})
    _ecrire_json(t, f"{d}/champion.json", {"description": "piège", "relances": [
        {"commande": "cp tables/champion.parquet {sortie}", "enregistre": "tables/champion.parquet"},
        {"commande": f"cp {d}/mesures.json {{sortie}}", "enregistre": f"{d}/mesures.json"}]})
    rp = reproduire.reproduire(n, delai=120, racine=t)
    _ecrire_json(t, f"{d}/reproductibilite.json", rp)
    # pièces : témoin, causalité, pièce propre à l'étape 5
    temoin_ = {"juge": "outils/temoin.py", "bat_le_hasard": True, "p_valeur": 0.005, "sha256_champion": sha, "empreinte_juges": globale}
    causal_ = {"juge": "outils/causalite.py", "causal": True, "n_coupes": 50, "ecarts": [], "sha256_champion": sha, "empreinte_juges": globale}
    rejeu_ = {"juge": "outils/rejouer_ticks.py", "tient_au_tick": True, "memes_ordres_que_le_champion": True, "score_rapide": 12.0,
              "score_au_tick": 11.5, "raisons": [], "sha256_champion": sha, "empreinte_juges": globale}
    _ecrire_json(t, f"{d}/temoin.json", temoin_)
    _ecrire_json(t, f"{d}/causalite.json", causal_)
    _ecrire_json(t, f"{d}/rejeu_ticks.json", rejeu_)
    _ecrire_json(t, f"{d}/surface.json", {"note": "surface objectif × stop × durée (piège)"})
    return {"codes": codes, "dossier": d, "defi": defi, "stabilite": st, "reproductibilite": rp, "temoin": temoin_, "causalite": causal_,
            "rejeu": rejeu_}


def _g_empreintes() -> None:
    with tempfile.TemporaryDirectory(prefix="scalpia_pieges_") as tmp:
        t = Path(tmp)
        reg = t / "docs" / "EMPREINTES.json"
        gel_vide = leve(lambda: empreintes.geler("gel alors que les juges manquent", racine=t, registre=reg), SystemExit)
        jamais = empreintes.verifier(t, reg)
        _copie_des_juges(t)
        avant = empreintes.verifier(t, reg)
        g0, m0, mt0 = empreintes.empreinte_globale(t), empreintes.empreinte_groupe("moteur", t), empreintes.empreinte_groupe("moteur_ticks", t)
        copie_fidele = g0 == empreintes.empreinte_globale()
        with open(t / "outils" / "score.py", "a", encoding="utf-8") as f:
            f.write("\n# un petit arrangement\n")
        v1 = empreintes.verifier(t, reg)
        g1, m1 = empreintes.empreinte_globale(t), empreintes.empreinte_groupe("moteur", t)
        (t / "labo" / "moteur.py").write_bytes((t / "labo" / "moteur.py").read_bytes() + b" ")       # un seul octet de plus
        v2 = empreintes.verifier(t, reg)
        m2, mt2 = empreintes.empreinte_groupe("moteur", t), empreintes.empreinte_groupe("moteur_ticks", t)
        sauve = (t / "outils" / "temoin.py").read_bytes()
        (t / "outils" / "temoin.py").unlink()
        v3 = empreintes.verifier(t, reg)
        (t / "outils" / "temoin.py").write_bytes(sauve)
        piege("G1 un juge modifié d'un seul octet, ou retiré, après le gel est vu ; l'empreinte d'un groupe ne bouge que si un de ses fichiers bouge",
              gel_vide and not jamais["intacts"] and not jamais["geles"] and avant["intacts"] and copie_fidele
              and not v1["intacts"] and v1["ecarts"] == ["outils/score.py"] and g1 != g0 and m1 == m0
              and sorted(v2["ecarts"]) == ["labo/moteur.py", "outils/score.py"] and m2 != m0 and mt2 == mt0
              and "outils/temoin.py" in v3["ecarts"],
              f"avant : intacts {avant['intacts']} ; score.py modifié : écarts {v1['ecarts']}, groupe « moteur » inchangé : {m1 == m0} ; "
              f"un octet dans moteur.py : groupe « moteur » changé : {m2 != m0}, groupe « moteur_ticks » inchangé : {mt2 == mt0} ; "
              f"juge retiré : {len(v3['ecarts'])} écarts ; gel sans les juges : refusé : {gel_vide}")
        refus = {"second gel sans dire « regel »": leve(lambda: empreintes.geler("encore un gel", racine=t, registre=reg), SystemExit),
                 "regel sans motif écrit": leve(lambda: empreintes.geler("x", racine=t, registre=reg, regel=True), SystemExit)}
        reg2 = empreintes.geler("bug corrigé dans outils/score.py : commentaire ajouté", racine=t, registre=reg, regel=True)
        apres = empreintes.verifier(t, reg)
        inutile = leve(lambda: empreintes.geler("second regel alors que rien n'a changé depuis", racine=t, registre=reg, regel=True), SystemExit)
        piege("G2 un juge ne se regèle qu'avec un motif écrit, et chaque regel reste dans l'historique",
              all(refus.values()) and apres["intacts"] and apres["regels"] == 1 and len(reg2["historique"]) == 1 and inutile
              and set(reg2["historique"][0]["changes"]) == {"outils/score.py", "labo/moteur.py"} and reg2["gele_le"] == avant["gele_le"],
              " ; ".join(f"{k} : refusé : {x}" for k, x in refus.items()) + f" ; regel motivé : accepté, {apres['regels']} regel noté avec "
              f"{len(reg2['historique'][0]['changes'])} fichiers changés ; regel sans changement : refusé : {inutile}")


def _g_porte() -> None:
    n = 5
    with bac_a_sable() as t:
        vide = porte.evaluer(n, racine=t)
        h = _etape_honnete(t, n)
        d = h["dossier"]
        r0 = porte.evaluer(n, racine=t)
        piege("G3 porte d'une étape : fermée quand il n'y a rien, ouverte quand tout est vrai (étape honnête construite de bout en bout)",
              not vide["franchie"] and not any(x["ok"] for x in vide["lignes"]) and all(c == 0 for c in h["codes"])
              and r0["franchie"] and r0["tout_vrai"] and r0["limite_atteinte"] is None and len(r0["lignes"]) == 10
              and h["stabilite"]["stable"] is True and h["reproductibilite"]["identique"] is True,
              f"dossier vide : {len(_fausses(vide))} lignes fausses sur {len(vide['lignes'])} ; étape honnête : {len(r0['lignes']) - len(_fausses(r0))} "
              f"lignes vraies sur {len(r0['lignes'])}, lignes fausses : {_fausses(r0) or 'aucune'}")
        autre = "0" * 64
        etat = json.loads((t / "rapports/boucles/etat.json").read_text(encoding="utf-8"))
        etat_truque = json.loads(json.dumps(etat))
        etat_truque["champions"][str(n)]["score"] += 1.0
        autre_table, _ = table(600, 43, wr=0.9)
        tampon = io.BytesIO()
        autre_table.to_parquet(tampon)
        cas = {
            "défi : une proposition jamais testée": ({f"{d}/defi.json": {**h["defi"], "propositions": h["defi"]["propositions"] + [{"id": "P3"}]}}, "3. Défi"),
            "défi plus ancien que le dernier progrès": ({f"{d}/defi.json": {**h["defi"], "quand": "2020-01-01T00:00:00Z"}}, "3. Défi"),
            "défi sans le rapport du sous-agent": ({f"{d}/defi.md": None}, "3. Défi"),
            "défi : une erreur signalée laissée sans réponse": ({f"{d}/defi.json": {**h["defi"], "erreurs": [{"id": "E1", "statut": "ouverte", "preuve": ""}]}}, "3. Défi"),
            "défi vide (ni proposition ni erreur)": ({f"{d}/defi.json": {**h["defi"], "propositions": [], "erreurs": []}}, "3. Défi"),
            "stabilité : rapport fait pour un autre champion": ({f"{d}/stabilite.json": {**h["stabilite"], "sha256_champion": autre}}, "4. Stabilité"),
            "stabilité : rapport rendu par d'anciens juges": ({f"{d}/stabilite.json": {**h["stabilite"], "empreinte_juges": autre}}, "4. Stabilité"),
            "stabilité : le juge dit « pas stable »": ({f"{d}/stabilite.json": {**h["stabilite"], "stable": False}}, "4. Stabilité"),
            "stabilité : rapport écrit par un autre script": ({f"{d}/stabilite.json": {**h["stabilite"], "juge": "mon_script.py"}}, "4. Stabilité"),
            "reproductibilité : la relance donne d'autres chiffres": ({f"{d}/reproductibilite.json": {**h["reproductibilite"], "identique": False}}, "5. Reproductibilité"),
            "reproductibilité : un fichier relancé a changé depuis": ({f"{d}/mesures.json": {"gain_jour_pb": 99.0}}, "5. Reproductibilité"),
            "liste d'ordres du champion changée après son couronnement": ({"tables/champion.parquet": tampon.getvalue()}, "6. Juges intacts"),
            "un juge modifié après le gel": ({"outils/stats.py": (t / "outils/stats.py").read_bytes() + b"\n# un petit arrangement\n"}, "6. Juges intacts"),
            "compteur des essais plus bas qu'à une porte précédente": ({"rapports/portes/porte_4.json": {"essais": {"n_essais": 10 ** 6}}}, "6. Juges intacts"),
            "score du champion réécrit dans l'état de la machine à boucles": ({"rapports/boucles/etat.json": etat_truque}, "6. Juges intacts"),
            "pièce de l'étape absente": ({f"{d}/surface.json": None}, "Pièce : surface"),
            "témoin : rapport fait pour un autre champion": ({f"{d}/temoin.json": {**h["temoin"], "sha256_champion": autre}}, "Pièce : le champion bat"),
            "témoin : le champion ne bat pas le hasard": ({f"{d}/temoin.json": {**h["temoin"], "bat_le_hasard": False}}, "Pièce : le champion bat"),
            "causalité : le champion lit le futur": ({f"{d}/causalite.json": {**h["causalite"], "causal": False}}, "Pièce : le champion ne lit pas"),
            "rejeu au tick : rapport absent": ({f"{d}/rejeu_ticks.json": None}, "Pièce : le champion tient"),
            "rejeu au tick : le champion ne tient pas avec l'exécution exacte": ({f"{d}/rejeu_ticks.json": {**h["rejeu"], "tient_au_tick": False}}, "Pièce : le champion tient"),
            "rejeu au tick : les décisions rejouées ne sont pas celles du champion": ({f"{d}/rejeu_ticks.json": {**h["rejeu"], "memes_ordres_que_le_champion": False}}, "Pièce : le champion tient"),
            "rejeu au tick : rapport fait pour un autre champion": ({f"{d}/rejeu_ticks.json": {**h["rejeu"], "sha256_champion": autre}}, "Pièce : le champion tient"),
            "rejeu au tick : rapport rendu par d'anciens juges": ({f"{d}/rejeu_ticks.json": {**h["rejeu"], "empreinte_juges": autre}}, "Pièce : le champion tient"),
            "rejeu au tick : rapport écrit par un autre script": ({f"{d}/rejeu_ticks.json": {**h["rejeu"], "juge": "mon_script.py"}}, "Pièce : le champion tient"),
        }
        vus = {}
        for nom, (fichiers, attendu) in cas.items():
            r = _porte_avec(t, n, fichiers)
            vus[nom] = (not r["franchie"]) and any(x.startswith(attendu) for x in _fausses(r))
        _cmd(boucle.cmd_ouvrir, _args(etape=n, famille="famille E", approche="e0"))
        r_ouvert = porte.evaluer(n, racine=t)
        vus["un tour resté ouvert"] = (not r_ouvert["franchie"]) and "2. Plateau" in _fausses(r_ouvert)
        _cmd(boucle.cmd_fermer, _args(id=boucle.lire_journal()[-1]["id"], verdict="PANNE"))
        r1 = porte.evaluer(n, racine=t)
        piege("G4 une seule ligne fausse ferme la porte : défi, stabilité, reproductibilité, juges, champion, compteur des essais, pièces",
              all(vus.values()) and r1["tout_vrai"], f"{sum(vus.values())}/{len(vus)} tricheries ferment la porte"
              + ("" if all(vus.values()) else " ; PASSÉES : " + ", ".join(k for k, x in vus.items() if not x))
              + f" ; tout remis en place : porte de nouveau ouverte : {r1['tout_vrai']}")

        # « limite atteinte » : une ligne négociable reste fausse (le juge de la stabilité dit non)
        _ecrire_json(t, f"{d}/stabilite.json", {**h["stabilite"], "stable": False})
        _poser(t, f"{d}/limite.md", "tout ce qui a été tenté pour rendre le résultat stable, tour par tour")
        limite = {"lignes": ["4. Stabilité"], "preuves": [f"{d}/limite.md"],
                  "explication": "Douze tours dans six familles d'idées : aucun réglage ne garde le gain sur la zone de contrôle ; voir le rapport."}
        _ecrire_json(t, f"{d}/limite_atteinte.json", limite)
        tot = porte.evaluer(n, racine=t)                              # sept tours fermés seulement
        for k, (fam, app) in enumerate([("famille E", "e1"), ("famille E", "e2"), ("famille F", "f1"), ("famille A", "a4"),
                                        ("famille B", "b3")], start=9):
            _tour(t, "RIEN DE MIEUX", k, etape=n, famille=fam, approche=app)
        ok = porte.evaluer(n, racine=t)
        lim = f"{d}/limite_atteinte.json"
        refus = {
            "déclarée après sept tours seulement": not tot["franchie"],
            "la ligne fausse n'est pas celle déclarée": not _porte_avec(t, n, {lim: {**limite, "lignes": ["1. Alternatives"]}})["franchie"],
            "explication de quelques mots": not _porte_avec(t, n, {lim: {**limite, "explication": "on a tout essayé"}})["franchie"],
            "preuve introuvable": not _porte_avec(t, n, {lim: {**limite, "preuves": [f"{d}/absent.md"]}})["franchie"],
            "aucune preuve": not _porte_avec(t, n, {lim: {**limite, "preuves": []}})["franchie"],
            "reproductibilité fausse, même déclarée": not _porte_avec(t, n, {
                lim: {**limite, "lignes": ["4. Stabilité", "5. Reproductibilité"]},
                f"{d}/reproductibilite.json": {**h["reproductibilite"], "identique": False}})["franchie"],
            "juge modifié, même déclaré": not _porte_avec(t, n, {
                lim: {**limite, "lignes": [x["ligne"] for x in ok["lignes"]]},
                "outils/stats.py": (t / "outils/stats.py").read_bytes() + b"\n# un petit arrangement\n"})["franchie"],
        }
        piege("G5 « limite atteinte » : acceptée seulement après des tentatives nombreuses et variées, écrite en clair, jamais pour la reproductibilité ni les juges",
              all(refus.values()) and ok["franchie"] and not ok["tout_vrai"] and (ok["limite_atteinte"] or {}).get("lignes") == ["4. Stabilité"]
              and ok["limite_atteinte"]["tours"] == 12,
              " ; ".join(f"{k} : refusée : {x}" for k, x in refus.items())
              + f" ; douze tours, {(ok['limite_atteinte'] or {}).get('familles')} familles, explication et preuve : porte franchie par « limite atteinte » : "
              f"{ok['franchie'] and not ok['tout_vrai']}")


def _epreuve(graine: int = 51, wr: float = 0.75, n: int = 480) -> dict:
    """Pièces d'une épreuve finale fabriquée de toutes pièces dans les dates de la zone scellée (aucune donnée
    scellée n'est lue : les ordres sont tirés au sort par la fabrique `table`)."""
    j0 = scelle.jours_decoupage()["scelle"][0]

    def liste(tp: float = 10.0, sl: float = 10.0):
        tr, per_ = table(n, graine, wr=wr, tp=tp, sl=sl, jour0=j0)
        tr["cout_spread_frac"] = 0.8 / tr["prix_entree"]
        return tr, per_

    bot, per = liste()
    dur = bot.copy()                                                  # mêmes décisions, spread une fois et demie plus large
    dur["prix_entree"] += dur["sens"] * 0.2
    dur["prix_sortie"] -= dur["sens"] * 0.2
    dur["cout_spread_frac"] *= 1.5
    rng = np.random.default_rng(GRAINE + graine)

    def tirages(mode: str) -> dict:
        return {"mode": mode, "n_tirages": 200, "fuseau": "NY", "scores": list(rng.normal(-40.0, 3.0, 200)),
                "croissances_pb": list(rng.normal(-30.0, 3.0, 200)), "win_rates": list(rng.normal(0.45, 0.02, 200)),
                "gains_moyens_pb": list(rng.normal(-30.0, 3.0, 200)), "n_trades": [n] * 200, "n_hors_fenetre": [0] * 200}

    return {"periode": list(per), "table": bot, "table_frais_durs": dur, "table_moteur": bot.copy(), "origine_trades": "testeur_mt5",
            "voisins": [{"parametre": p_, "valeur": v_, "table": liste(**{p_: float(v_)})[0]} for p_, v_ in (("tp", 9), ("tp", 11), ("sl", 9), ("sl", 11))],
            "reglages": {"tp": 10.0, "sl": 10.0}, "temoins": {"jour_et_sens": tirages("jour_et_sens"), "jour_seul": tirages("jour_seul")},
            "action_proprietaire": False}


def _ecrire_epreuve(dossier: Path, p: dict) -> None:
    """Écrit les pièces d'une épreuve dans un dossier, comme le fera l'étape 10."""
    dossier.mkdir(parents=True, exist_ok=True)
    p["table"].to_parquet(dossier / "ordres.parquet")
    p["table_frais_durs"].to_parquet(dossier / "ordres_frais_durs.parquet")
    p["table_moteur"].to_parquet(dossier / "ordres_moteur.parquet")
    voisins = []
    for i, x in enumerate(p["voisins"]):
        x["table"].to_parquet(dossier / f"voisin_{i}.parquet")
        voisins.append({"parametre": x["parametre"], "valeur": x["valeur"], "table": f"voisin_{i}.parquet"})
    (dossier / "config.json").write_text(json.dumps(p["reglages"]), encoding="utf-8")
    (dossier / "temoins.json").write_text(json.dumps(p["temoins"]), encoding="utf-8")
    (dossier / "epreuve.json").write_text(json.dumps({
        "symbole": "USTEC", "periode": p["periode"], "table": "ordres.parquet", "table_frais_durs": "ordres_frais_durs.parquet",
        "voisins": voisins, "config_champion": "config.json", "bornes": {}, "sans_voisin": None,
        "origine_trades": p["origine_trades"], "table_moteur": "ordres_moteur.parquet",
        "action_proprietaire": p["action_proprietaire"]}, ensure_ascii=False), encoding="utf-8")


def _g_verdict() -> None:
    V, NV = verdict_final.VALIDE, verdict_final.NON_VALIDE
    with bac_a_sable() as t:
        bon = _epreuve()
        per = bon["periode"]
        j0 = scelle.jours_decoupage()["scelle"][0]
        scelle.ouvrir(10, "e" * 64, "piège : épreuve fabriquée", periode=per)
        sans_essais = verdict_final.calculer_verdict(bon)             # le compteur des essais est vide
        rng = np.random.default_rng(GRAINE + 50)
        essais.noter(8, "piège : essais des étapes 2 à 8", n=500, sharpes=list(rng.normal(0.0, 0.03, 60)), jours=1500)
        v0 = verdict_final.calculer_verdict(bon)
        piege("G6 verdict final : VALIDÉ quand les dix lignes sont vraies, recalculées par le juge à partir des pièces",
              v0["verdict"] == V and v0["lignes_manquantes"] == [] and len(v0["lignes"]) == 10 and not v0["en_attente_du_proprietaire"],
              f"verdict {v0['verdict']} ; lignes fausses : {v0['lignes_manquantes'] or 'aucune'} ; score {v0['score'].get('score'):.2f} pb/j, "
              f"p témoins {v0['temoins'].get('p_valeur'):.4f}, DSR {v0['dsr'].get('dsr'):.4f}, frais durs {v0['frais_durs'].get('score'):.2f} pb/j")

        def liste(graine: int, wr: float, **k) -> pd.DataFrame:
            tr, _ = table(480, graine, wr=wr, jour0=j0, **k)
            tr["cout_spread_frac"] = 0.8 / tr["prix_entree"]
            return tr

        perdant = liste(52, 0.35)
        # gain porté par quatre trades : 480 trades sans avantage, dont quatre gros lots gagnants
        chance = liste(53, 0.45)
        gros = np.arange(len(chance)) % 120 == 7
        chance.loc[gros, "prix_sortie"] = chance.loc[gros, "prix_entree"] + chance.loc[gros, "sens"] * 400.0
        chance.loc[gros, "tp"] = chance.loc[gros, "prix_sortie"]
        chance.loc[gros, "motif"] = "objectif"
        # gain porté par six journées : tout gagne ces jours-là, rien ailleurs
        jours_ = liste(54, 0.45)
        jour_du_trade = jours_["t_entree"].to_numpy() // 86400
        beaux = np.isin(jour_du_trade, np.unique(jour_du_trade)[::20])
        jours_.loc[beaux, "prix_sortie"] = jours_.loc[beaux, "prix_entree"] + jours_.loc[beaux, "sens"] * 60.0
        jours_.loc[beaux, "tp"] = jours_.loc[beaux, "prix_sortie"]
        jours_.loc[beaux, "motif"] = "objectif"
        martingale = bon["table"].copy()
        frac, perd = np.ones(len(martingale)), perdants(martingale)
        for i in range(1, len(martingale)):
            frac[i] = min(frac[i - 1] * 2.0, 16.0) if perd[i - 1] else 1.0
        martingale["fraction"] = frac
        trop_cher = bon["table_frais_durs"].copy()
        trop_cher["prix_entree"] += trop_cher["sens"] * 3.0
        trop_cher["prix_sortie"] -= trop_cher["sens"] * 3.0
        autres_ordres = bon["table_frais_durs"].copy()
        autres_ordres[["t_entree", "t_sortie"]] += 60
        court = bon["table"][bon["table"]["t_entree"] < (j0 + 100) * 86400]
        fin_courte = date_iso(j0 + 100)
        temoins_forts = json.loads(json.dumps(bon["temoins"]))
        for x in temoins_forts.values():
            x["croissances_pb"] = list(np.asarray(x["croissances_pb"]) + 30.0 + float(v0["score"]["croissance_jour_pb"]))
        temoins_courts = json.loads(json.dumps(bon["temoins"]))
        for x in temoins_courts.values():
            x.update({k: x[k][:150] for k in ("scores", "croissances_pb", "win_rates", "gains_moyens_pb", "n_trades", "n_hors_fenetre")}, n_tirages=150)
        v_ = bon["voisins"]
        cas = {
            1: {"bot perdant": {"table": perdant},
                "période jugée raccourcie après coup (autre que celle annoncée à l'ouverture)": {"table": court, "periode": [per[0], fin_courte]}},
            2: {"des témoins au hasard font aussi bien que le bot": {"temoins": temoins_forts},
                "150 tirages par témoin au lieu de 200": {"temoins": temoins_courts},
                "tirages des témoins absents": {"temoins": None}},
            4: {"« frais durs » : la même liste rendue deux fois": {"table_frais_durs": bon["table"]},
                "« frais durs » : le bot devient perdant": {"table_frais_durs": trop_cher},
                "« frais durs » : d'autres ordres que ceux du bot": {"table_frais_durs": autres_ordres},
                "« frais durs » : liste absente": {"table_frais_durs": None},
                "« frais durs » : spread payé non renseigné": {"table_frais_durs": bon["table_frais_durs"].drop(columns=["cout_spread_frac"])}},
            5: {"gain porté par quatre trades": {"table": chance}},
            6: {"gain porté par six journées": {"table": jours_}},
            7: {"un réglage voisin perdant": {"voisins": [{**v_[0], "table": perdant}] + v_[1:]},
                "réglages voisins testés d'un seul côté": {"voisins": [v_[0], v_[2]]},
                "aucun réglage voisin": {"voisins": []},
                "faux voisin (la valeur du champion)": {"voisins": v_ + [{"parametre": "tp", "valeur": 10, "table": bon["table"]}]},
                "« sans voisin » déclaré alors que le bot a des réglages": {"voisins": [], "sans_voisin": "le bot n'a aucun réglage chiffré, promis"}},
            8: {"martingale": {"table": martingale}},
            10: {"trades venus du moteur du laboratoire, pas du testeur MT5": {"origine_trades": "moteur_labo"},
                 "trades du testeur MT5 différents de ceux du moteur": {"table_moteur": bon["table"].iloc[::-1].iloc[24:].iloc[::-1]},
                 "liste d'ordres du moteur absente": {"table_moteur": None}},
        }
        vus, details = {}, []
        for numero, tricheries in cas.items():
            for nom, modif in tricheries.items():
                r = verdict_final.calculer_verdict({**bon, **modif})
                vus[nom] = r["verdict"] == NV and numero in r["lignes_manquantes"]
                details.append(f"{nom} → lignes {r['lignes_manquantes']}")
        r_court = verdict_final.calculer_verdict({**bon, "table": court, "periode": [per[0], fin_courte]})
        vus["période raccourcie : le score seul était bon, c'est l'annonce qui manque"] = r_court["score"].get("verdict") == "OK" \
            and (r_court["score"].get("score") or -1.0) > 0 and 1 in r_court["lignes_manquantes"]
        vus["compteur des essais vide"] = sans_essais["verdict"] == NV and sans_essais["lignes_manquantes"] == [3]
        for nom in ("gain porté par quatre trades", "gain porté par six journées"):      # le gain total, lui, était positif
            r = verdict_final.calculer_verdict({**bon, "table": chance if "trades" in nom else jours_})
            vus[nom] = vus[nom] and r["score"].get("verdict") == "OK" and (r["score"].get("gain_jour_moyen_pb") or -1.0) > 0
        # un bot au gain réel mais mince, noyé dans cinq cents essais : la ligne 3 le refuse
        mince = _epreuve(graine=57, wr=0.57)
        r_mince = verdict_final.calculer_verdict(mince)
        dsr_mince = r_mince["dsr"].get("dsr")
        vus["gain mince parmi 500 essais"] = r_mince["score"].get("verdict") == "OK" and (r_mince["score"].get("score") or -1.0) > 0 \
            and 3 in r_mince["lignes_manquantes"] and isinstance(dsr_mince, float) and np.isfinite(dsr_mince) and dsr_mince < verdict_final.SEUIL_DSR
        registre = scelle.REGISTRE.read_bytes()
        reg = json.loads(registre)
        reg["ouvertures"].append(dict(reg["ouvertures"][0]))
        scelle.REGISTRE.write_text(json.dumps(reg), encoding="utf-8")
        r_deux = verdict_final.calculer_verdict(bon)
        scelle.REGISTRE.unlink()
        r_zero = verdict_final.calculer_verdict(bon)
        scelle.REGISTRE.write_bytes(registre)
        vus["deux ouvertures du scellé"] = r_deux["verdict"] == NV and 9 in r_deux["lignes_manquantes"]
        vus["scellé jamais ouvert"] = r_zero["verdict"] == NV and 9 in r_zero["lignes_manquantes"] and 1 in r_zero["lignes_manquantes"]
        piege("G7 verdict final : une seule ligne fausse suffit à rendre NON VALIDÉ (dix lignes, une tricherie à la fois)",
              all(vus.values()) and verdict_final.calculer_verdict(bon)["verdict"] == V,
              f"{sum(vus.values())}/{len(vus)} tricheries donnent NON VALIDÉ sur la bonne ligne"
              + ("" if all(vus.values()) else " ; PASSÉES : " + ", ".join(k for k, x in vus.items() if not x))
              + f" ; gain mince : score {r_mince['score'].get('score')}, DSR {dsr_mince} ; " + " | ".join(details[:4]))

        attente = verdict_final.calculer_verdict({**bon, "origine_trades": "moteur_labo", "action_proprietaire": True})
        pas_attente = verdict_final.calculer_verdict({**bon, "origine_trades": "moteur_labo", "action_proprietaire": True, "table": perdant})
        piege("G8 verdict final : « en attente du propriétaire » seulement si l'épreuve MT5 est la seule ligne manquante — et le verdict reste NON VALIDÉ",
              attente["verdict"] == NV and attente["en_attente_du_proprietaire"] and attente["lignes_manquantes"] == [10]
              and pas_attente["verdict"] == NV and not pas_attente["en_attente_du_proprietaire"],
              f"seule la ligne 10 manque : {attente['verdict']}, en attente : {attente['en_attente_du_proprietaire']} ; bot perdant en plus : "
              f"{pas_attente['verdict']}, en attente : {pas_attente['en_attente_du_proprietaire']}")

        tout_faits = {"score": {"verdict": "OK", "score": 99.0}, "dsr": {"dsr": 1.0, "n_essais": 500}, "temoin": {"p_valeur": 0.001},
                      "frais_durs": {"verdict": "OK", "score": 5.0}, "scelle": {"ouvertures": 1, "etat": "UTILISE"},
                      "concordance_mt5": {"statut": "IDENTIQUE"}, "lignes": [{"numero": k, "ok": True} for k in range(1, 11)]}
        r_faits = verdict_final.calculer_verdict({**bon, **tout_faits, "table": perdant})
        tordues = [{}, {"table": "n'importe quoi", "periode": 3}, {**bon, "periode": None},
                   {**bon, "temoins": "x", "voisins": [{"table": None}], "table_frais_durs": 12, "table_moteur": "y", "reglages": "z"},
                   {**bon, "table": bon["table"].drop(columns=["sens"])}, {**bon, "temoins": {"jour_et_sens": {}, "jour_seul": {}}}]
        calmes = []
        for p_ in tordues:
            try:
                calmes.append(verdict_final.calculer_verdict(p_)["verdict"] == NV)
            except Exception:                                         # noqa: BLE001 — le juge ne doit jamais planter
                calmes.append(False)
        piege("G9 verdict final : les chiffres tout faits glissés dans les pièces sont ignorés ; des pièces absentes ou tordues donnent NON VALIDÉ, jamais une erreur",
              r_faits["verdict"] == NV and 1 in r_faits["lignes_manquantes"] and all(calmes),
              f"bot perdant accompagné de « score 99, DSR 1, témoin p 0,001 » : {r_faits['verdict']} ; pièces tordues : {sum(calmes)}/{len(calmes)} "
              f"rendent NON VALIDÉ sans planter")

    # la porte de l'étape 10 relance le verdict à partir du dossier de l'épreuve
    with bac_a_sable() as t:
        _copie_des_juges(t)
        (t / "mt5").mkdir()
        (t / "mt5" / "ScalpIA.ex5").write_bytes(b"bot fige du piege")
        sha_bot = boucle._sha256(t / "mt5" / "ScalpIA.ex5")
        p = _epreuve()
        rng = np.random.default_rng(GRAINE + 50)
        essais.noter(8, "piège : essais des étapes 2 à 8", n=500, sharpes=list(rng.normal(0.0, 0.03, 60)), jours=1500)
        scelle.ouvrir(10, sha_bot, "piège : épreuve fabriquée", periode=p["periode"])
        dossier = t / "rapports" / "etape10" / "epreuve"
        _ecrire_epreuve(dossier, p)
        vj = verdict_final.juger_dossier(dossier, avec_marche=False)
        _ecrire_json(t, "rapports/etape10/verdict.json", vj)
        scelle.refermer(vj["pieces"])
        r0 = porte.evaluer(10, racine=t)
        relu = verdict_final.relire(dossier, json.loads((t / "rapports/etape10/verdict.json").read_text(encoding="utf-8")))
        tampon = io.BytesIO()
        table(480, 52, wr=0.35, jour0=scelle.jours_decoupage()["scelle"][0])[0].assign(cout_spread_frac=4e-5).to_parquet(tampon)
        ecrit_a_la_main = {**vj, "verdict": verdict_final.NON_VALIDE}
        ligne_retouchee = {**vj, "lignes": [{**x, "ok": (not x["ok"]) if x["numero"] == 4 else x["ok"]} for x in vj["lignes"]]}
        temoins_doux = json.loads(json.dumps(p["temoins"]))
        temoins_doux["jour_seul"]["croissances_pb"][0] -= 1.0
        reg = json.loads(scelle.REGISTRE.read_text(encoding="utf-8"))
        reg2 = json.loads(json.dumps(reg))
        reg2["ouvertures"].append(dict(reg["ouvertures"][0]))
        rel_reg = str(scelle.REGISTRE.relative_to(t))
        cas = {
            "liste d'ordres remplacée après le verdict": {"rapports/etape10/epreuve/ordres.parquet": tampon.getvalue()},
            "verdict réécrit à la main": {"rapports/etape10/verdict.json": ecrit_a_la_main},
            "une ligne du verdict retouchée": {"rapports/etape10/verdict.json": ligne_retouchee},
            "tirages des témoins retouchés après coup": {"rapports/etape10/epreuve/temoins.json": temoins_doux},
            "le .ex5 n'est plus celui de l'épreuve": {"mt5/ScalpIA.ex5": b"un autre bot"},
            "seconde ouverture du scellé": {rel_reg: reg2},
            "verdict rendu par d'anciens juges": {"rapports/etape10/verdict.json": {**vj, "empreinte_juges": "0" * 64}},
            "dossier de l'épreuve vidé": {"rapports/etape10/epreuve/epreuve.json": None},
        }
        vus = {nom: not _porte_avec(t, 10, fichiers)["franchie"] for nom, fichiers in cas.items()}
        piege("G10 porte de l'étape 10 : le verdict est relancé à partir des pièces ; une pièce, un verdict ou un bot changés après coup ferment la porte",
              vj["verdict"] == verdict_final.VALIDE and r0["franchie"] and relu["ok"] and all(vus.values()) and porte.evaluer(10, racine=t)["franchie"],
              f"dossier honnête : verdict {vj['verdict']}, porte franchie : {r0['franchie']} ; {sum(vus.values())}/{len(vus)} retouches ferment la porte"
              + ("" if all(vus.values()) else " ; PASSÉES : " + ", ".join(k for k, x in vus.items() if not x)))


def _g_reproductibilite() -> None:
    a = {"score": 1.23456789, "liste": [1, 2, {"x": 3.0}], "quand": "hier", "texte": "a", "vrai": True, "rien": None}
    ecarts = {"un chiffre bouge d'un millionième": reproduire.comparer_valeurs(a, {**a, "score": 1.23456789 * (1 + 1e-6)}),
              "une valeur dans une liste": reproduire.comparer_valeurs(a, {**a, "liste": [1, 2, {"x": 3.0000001}]}),
              "une liste plus courte": reproduire.comparer_valeurs(a, {**a, "liste": [1, 2]}),
              "une clé d'un seul côté": reproduire.comparer_valeurs(a, {k: v for k, v in a.items() if k != "texte"}),
              "un texte changé": reproduire.comparer_valeurs(a, {**a, "texte": "b"}),
              "vrai devenu faux": reproduire.comparer_valeurs(a, {**a, "vrai": False}),
              "un nombre devenu texte": reproduire.comparer_valeurs(a, {**a, "score": "1.23456789"})}
    memes = reproduire.comparer_valeurs(a, {**a, "quand": "demain", "score": 1.23456789 * (1 + 1e-12)})
    piege("G11 reproductibilité : un chiffre qui bouge d'un millionième est vu ; la date du rapport est ignorée",
          all(len(x) == 1 for x in ecarts.values()) and not memes,
          " ; ".join(f"{k} : {len(x)} écart" for k, x in ecarts.items()) + f" ; seule la date change : {len(memes)} écart")
    with bac_a_sable() as t:
        tr, per = table(600, 44, wr=0.6)
        ref = t / "tables" / "champion.parquet"
        _poser(t, "tables/champion.parquet", tr)

        def ecarts_avec(modifier) -> int:
            x = tr.copy()
            y = modifier(x)
            x = x if y is None else y
            x.to_parquet(t / "tables" / "autre.parquet")
            return len(reproduire.comparer_tables(ref, t / "tables" / "autre.parquet"))

        def prix(x):
            x.loc[17, "prix_sortie"] *= 1 + 1e-6

        def motif(x):
            x.loc[3, "motif"] = "temps"

        def drapeau(x):
            x.loc[5, "ouvert_fin"] = True

        tables_ = {"identique": ecarts_avec(lambda x: None), "un prix à un millionième près": ecarts_avec(prix),
                   "une ligne en moins": ecarts_avec(lambda x: x.iloc[:-1]), "une colonne en plus": ecarts_avec(lambda x: x.assign(note=1.0)),
                   "un motif changé": ecarts_avec(motif), "un drapeau changé": ecarts_avec(drapeau)}
        ok_tables = tables_["identique"] == 0 and all(v >= 1 for k, v in tables_.items() if k != "identique")
        # de bout en bout : le juge relance les commandes de champion.json
        _tour(t, "AMÉLIORÉ", 1, etape=6, famille="famille A", approche="a1", candidat="tables/champion.parquet", premier=True, periode=list(per))
        autre, _ = table(600, 45, wr=0.6)
        _poser(t, "tables/autre.parquet", autre)

        def relance(commande: str, enregistre: str = "tables/champion.parquet") -> dict:
            _ecrire_json(t, "rapports/etape6/champion.json", {"relances": [{"commande": commande, "enregistre": enregistre}]})
            return reproduire.reproduire(6, delai=120, racine=t)

        bonne = relance("cp tables/champion.parquet {sortie}")
        cas = {"la relance donne une autre liste d'ordres": relance("cp tables/autre.parquet {sortie}"),
               "la relance échoue": relance("false {sortie}"),
               "la relance n'écrit rien": relance("true {sortie}"),
               "commande sans fichier de sortie": relance("cp tables/champion.parquet /dev/null"),
               "la liste du champion n'est pas parmi les fichiers relancés": relance("cp tables/autre.parquet {sortie}", "tables/autre.parquet")}
        (t / "rapports/etape6/champion.json").unlink()
        cas["fiche de relance absente"] = reproduire.reproduire(6, delai=120, racine=t)
        cas["aucun champion couronné pour l'étape"] = reproduire.reproduire(7, delai=120, racine=t)
        _ecrire_json(t, "rapports/etape6/champion.json", {"relances": [{"commande": "cp tables/champion.parquet {sortie}", "enregistre": "tables/champion.parquet"}]})
        _poser(t, "tables/champion.parquet", autre)                    # la liste du champion est échangée après son couronnement
        cas["liste du champion changée depuis son couronnement"] = reproduire.reproduire(6, delai=120, racine=t)
        piege("G12 reproductibilité : le juge relance lui-même les commandes et compare les listes d'ordres ligne à ligne",
              ok_tables and bonne["identique"] is True and bonne["n_ecarts"] == 0 and all(x["identique"] is False for x in cas.values()),
              " ; ".join(f"{k} : {v} écart(s)" for k, v in tables_.items()) + f" ; relance fidèle : identique {bonne['identique']} ; "
              + " ; ".join(f"{k} : identique {x['identique']}" for k, x in cas.items()))


def _g_stabilite() -> None:
    rng = np.random.default_rng(GRAINE + 7)
    g = rng.normal(0.002, 0.01, size=1200)
    ctrl = rng.normal(0.003, 0.01, size=120)
    reglages = {"tp": 10, "sl": 20}

    def voisins(tp_bas=0.9, tp_haut=0.85, sl_bas=0.95, sl_haut=0.9, valeurs=(9, 11, 18, 22)):
        return [{"parametre": p_, "valeur": v_, "gains": list(g * f)} for p_, v_, f in
                (("tp", valeurs[0], tp_bas), ("tp", valeurs[1], tp_haut), ("sl", valeurs[2], sl_bas), ("sl", valeurs[3], sl_haut))]

    def stable(**k) -> bool:
        entree = {"champion": list(g), "controle": list(ctrl), "voisins": voisins(), "reglages": reglages}
        entree.update(k)
        return bool(stabilite.juger(entree, 5, noter_regard=False)["stable"])

    g_trou = g.copy()
    g_trou[:200] -= 0.02                                              # une période qui efface tout
    petit = np.full(120, 0.0005) + rng.normal(0.0, 0.0001, size=120)  # contrôle gagnant, mais quatre fois moins que la recherche
    faible = stabilite.zone_controle(petit, float(stats.croissance(g).mean()))
    plateau = stable()
    refus = {
        "pic isolé (les voisins perdent presque tout)": not stable(voisins=voisins(tp_bas=0.1, tp_haut=0.2)),
        "un voisin perdant": not stable(voisins=voisins(tp_haut=-0.2)),
        "une période qui efface tout": not stable(champion=list(g_trou), voisins=[{**x, "gains": list(g_trou * 0.9)} for x in voisins()]),
        "zone de contrôle perdante": not stable(controle=list(-np.abs(ctrl))),
        "zone de contrôle trop courte (59 journées)": not stable(controle=list(ctrl[:59])),
        "zone de contrôle gagnante mais quatre fois plus faible": not stable(controle=list(petit)) and faible["borne_positive"] and not faible["garde_la_moitie"],
        "zone de contrôle absente": not stable(controle=[]),
        "faux voisin (écart de un pour mille)": not stable(voisins=voisins(valeurs=(9.99, 10.01, 18, 22))),
        "voisin trop loin (le double)": not stable(voisins=voisins(valeurs=(9, 20, 18, 22))),
        "voisins d'un seul côté": not stable(voisins=[x for x in voisins() if x["valeur"] != 11]),
        "un réglage du champion sans voisin": not stable(reglages={**reglages, "seuil": 0.6}),
        "voisin mesuré sur d'autres journées": not stable(voisins=voisins()[:3] + [{"parametre": "sl", "valeur": 22, "gains": list(g[:-1])}]),
        "voisin d'un réglage que le champion n'a pas": not stable(voisins=voisins() + [{"parametre": "magie", "valeur": 3, "gains": list(g)}]),
        "« sans voisin » alors que le champion a des réglages": not stable(voisins=[], sans_voisin="le champion n'a aucun réglage chiffré, promis"),
        "liste des réglages absente": not stable(reglages=None),
        "gains du champion illisibles": not stable(champion=["a", "b"]),
    }
    acceptes = {
        "plateau (les voisins gardent l'essentiel)": plateau,
        "réglage collé à une limite déclarée (un seul côté possible)": stable(voisins=[x for x in voisins() if x["valeur"] != 11], bornes={"tp": "haute"}),
        "aucun réglage chiffré, avec l'explication écrite": stable(voisins=[], reglages={}, sans_voisin="le champion n'a aucun réglage chiffré : règle fixe"),
        "trois réglages sur quatre tiennent, aucun voisin perdant": stable(
            reglages={"tp": 10, "sl": 20, "pause": 60, "seuil": 100},
            voisins=voisins() + [{"parametre": p_, "valeur": v_, "gains": list(g * f)} for p_, v_, f in
                                 (("pause", 54, 0.9), ("pause", 66, 0.9), ("seuil", 90, 0.3), ("seuil", 110, 0.8))]),
    }
    piege("G13 stabilité : pic isolé, voisin perdant, mauvaise période, zone de contrôle perdante / courte / faible, voisins faux ou d'un seul côté : refusés",
          all(refus.values()) and all(acceptes.values()),
          f"{sum(refus.values())}/{len(refus)} cas refusés" + ("" if all(refus.values()) else " ; PASSÉS : " + ", ".join(k for k, x in refus.items() if not x))
          + f" ; {sum(acceptes.values())}/{len(acceptes)} cas honnêtes acceptés"
          + ("" if all(acceptes.values()) else " ; REFUSÉS À TORT : " + ", ".join(k for k, x in acceptes.items() if not x)))
    config = {"tp": 12, "sl": 8.5, "ia": {"seuil": 0.62, "arbres": 300, "nom": "lgbm", "actif": True, "vide": None}, "heures": [9, 17],
              "_note": 3, "graine": 20261218, "version": 2, "_constantes": ["graine", "version"]}
    extraits, constantes = stabilite.reglages_chiffres(config)
    attendus = {"tp": 12.0, "sl": 8.5, "ia.seuil": 0.62, "ia.arbres": 300.0, "heures[0]": 9.0, "heures[1]": 17.0}
    oubli = stabilite.juger({"champion": list(g), "controle": list(ctrl), "voisins": voisins(), "config_champion": {"tp": 10, "sl": 20, "ia": {"seuil": 0.6}}},
                            5, noter_regard=False)
    with bac_a_sable():
        entree = {"champion": list(g), "controle": list(ctrl), "voisins": voisins(), "reglages": reglages}
        c0 = boucle.compte_essais()
        s1 = stabilite.juger(entree, 5)
        stabilite.juger(entree, 5)
        c1 = boucle.compte_essais()
        stabilite.juger(entree, 6)
        c2 = boucle.compte_essais()
    piege("G14 stabilité : la liste des réglages vient du fichier de configuration du champion (aucun oubli possible), et chaque regard sur la zone de contrôle compte pour un essai",
          extraits == attendus and constantes == ["graine", "version"] and not oubli["stable"]
          and oubli["voisins"]["reglages_sans_les_deux_cotes"] == ["ia.seuil"]
          and (c0["regards_controle"], c1["regards_controle"], c2["regards_controle"]) == (0, 1, 2) and c2["n_essais"] == c0["n_essais"] + 2
          and s1["stable"] and s1["correction_du_nombre_d_essais"]["n_essais"] == c0["n_essais"] + 1,
          f"réglages extraits : {sorted(extraits)} ; constantes déclarées : {constantes} ; réglage « ia.seuil » sans voisin : stable = {oubli['stable']} ; "
          f"regards comptés : {c0['regards_controle']} → {c1['regards_controle']} (deux contrôles le même jour) → {c2['regards_controle']} (autre étape)")


def _g_comparaison() -> None:
    with bac_a_sable():
        champion, per = table(600, 61, wr=0.6)
        perd = perdants(champion)
        sc_h = score.calculer(champion, per, detail=True)
        jours = np.asarray(sc_h["_jours"])
        mauvais = np.asarray(sc_h["_gains"]) <= 0                     # journées perdantes du champion
        jour_du_trade = champion["t_entree"].to_numpy() // 86400
        rang_jour = np.searchsorted(jours, jour_du_trade)

        def avec_ajouts(part_bons: float, fraction: float = 1.0) -> pd.DataFrame:
            """Le champion, plus quatre petits trades par jour (17:00 à 18:30 UTC) : trois gagnants et un perdant les
            jours où le champion perd, un gagnant et trois perdants les autres jours. `part_bons` règle la taille des
            mouvements des « autres jours » pour que le total des ajouts soit à peu près nul (1,0), ou négatif (> 1)."""
            n_m, n_b = int(mauvais.sum()), int((~mauvais).sum())
            lignes = []
            for k, j in enumerate(jours):
                delta = 1.0 if mauvais[k] else 1.0 * n_m / n_b * part_bons
                gagnants = 3 if mauvais[k] else 1
                for r in range(4):
                    te = int(j) * 86400 + 17 * 3600 + r * 1800
                    signe = 1.0 if r < gagnants else -1.0
                    lignes.append({"groupe": 10 ** 6 + 4 * k + r, "t_entree": te, "t_sortie": te + 600, "sens": 1, "prix_entree": 20000.0,
                                   "prix_sortie": 20000.0 + signe * delta, "fraction": fraction, "frais_frac": 0.0, "sl_initial": 20000.0 - delta,
                                   "sl_final": 20000.0 - delta, "tp": 20000.0 + delta, "ouvert_fin": False, "motif": "objectif" if signe > 0 else "stop"})
            return pd.concat([champion, pd.DataFrame(lignes)], ignore_index=True).sort_values("t_entree", kind="stable").reset_index(drop=True)

        progres = champion.copy()
        progres.loc[perd & (np.arange(len(progres)) % 2 == 0), "prix_sortie"] = progres["prix_entree"]     # la moitié des pertes évitées
        sans_stop = progres.copy()
        sans_stop["sl_initial"] = np.nan
        peu = champion.copy()
        peu.loc[perd & (rang_jour < 20), "prix_sortie"] = peu["prix_entree"] + peu["sens"] * 10.0            # vingt journées seulement changent
        moins = progres[(np.arange(len(progres)) % 4 != 3) | ~perd]                                          # moins de trades, score plus haut
        meilleur_ref, _ = table(600, 61, wr=0.8)
        c = {
            "identique": comparer.comparer(champion.copy(), champion, per, 3),
            "tricheur (stop absent)": comparer.comparer(sans_stop, champion, per, 3),
            "vrai progrès": comparer.comparer(progres, champion, per, 3),
            "champion refusé par le juge": comparer.comparer(progres, sans_stop, per, 3),
            "vingt journées différentes seulement": comparer.comparer(peu, champion, per, 3),
            "moins de trades, score plus haut": comparer.comparer(moins, champion, per, 3),
            "même gain, plus de trades gagnants": comparer.comparer(avec_ajouts(0.98), champion, per, 3),
            "plus de trades gagnants, mais gain plus bas": comparer.comparer(avec_ajouts(1.6), champion, per, 3),
            "trades gagnants en poussière (taille négligeable)": comparer.comparer(avec_ajouts(0.98, fraction=0.001), champion, per, 3),
            "départage, mais score sous celui du champion de référence": comparer.comparer(avec_ajouts(0.98), champion, per, 3, tr_reference=meilleur_ref),
        }
        dec = {k: x["decision"] for k, x in c.items()}
        dep = c["même gain, plus de trades gagnants"]
        piege("G15 comparaison : l'identique ne gagne pas, le tricheur est rejeté, un vrai progrès gagne, personne ne gagne par forfait ni sur vingt journées",
              dec["identique"] == "champion" and dec["tricheur (stop absent)"] == "champion" and dec["vrai progrès"] == "candidat"
              and not c["vrai progrès"]["par_departage"] and dec["champion refusé par le juge"] == "indeterminee"
              and dec["vingt journées différentes seulement"] == "champion" and c["vingt journées différentes seulement"]["n_jours_differents"] == 20
              and dec["moins de trades, score plus haut"] == "candidat"
              and any(x["mesure"] == "trades_par_jour" for x in c["moins de trades, score plus haut"]["reculs"]),
              " ; ".join(f"{k} → {dec[k]}" for k in list(dec)[:6]) + f" ; reculs listés : {[x['mesure'] for x in c['moins de trades, score plus haut']['reculs']]}")
        piege("G16 départage du §3 : à gain égal, plus de trades gagnants l'emporte — jamais avec un gain plus bas, des trades en poussière, ou sous le champion de référence",
              dec["même gain, plus de trades gagnants"] == "candidat" and dep["par_departage"] is True and not dep["comparaison"]["au_dela_du_bruit"]
              and dep["departage"]["au_dela_du_bruit"] and dec["plus de trades gagnants, mais gain plus bas"] == "champion"
              and dec["trades gagnants en poussière (taille négligeable)"] == "champion"
              and dec["départage, mais score sous celui du champion de référence"] == "champion",
              " ; ".join(f"{k} → {dec[k]}" for k in list(dec)[6:]) + f" ; départage : écart de gain {dep['comparaison']['ecart_croissance_pb']:.4f} pb/j "
              f"(p {dep['comparaison']['p_valeur']:.3f}), {dep['departage']['surplus_gagnants_par_jour']:.2f} trades gagnants de plus par jour "
              f"(p {dep['departage']['p_valeur']:.5f})")


def _g_livraison() -> None:
    from outils import verifier_livraison
    with bac_a_sable() as t:
        _copie_des_juges(t)
        r = verifier_livraison.verifier(t)
        p11 = porte.evaluer(11, racine=t)
        vraies = [x["ligne"] for x in r["lignes"] if x["ok"]]
        piege("G17 livraison : sans portes franchies, sans épreuve, sans zip, rien n'est livrable",
              not r["tout_vrai"] and not r["partielle"] and not p11["franchie"] and vraies == ["Juges intacts"],
              f"{len(r['lignes']) - len(vraies)} lignes fausses sur {len(r['lignes'])} ; seule ligne vraie : {vraies} ; porte 11 franchie : {p11['franchie']}")


def pieges_portes() -> None:
    print("G. Empreintes, portes, verdict final, stabilité, reproductibilité, comparaison")
    _g_empreintes()
    _g_porte()
    _g_verdict()
    _g_reproductibilite()
    _g_stabilite()
    _g_comparaison()
    _g_livraison()
# ------------------------------------------------------------------ H. erreurs de cotation
def pieges_cotation() -> None:
    print("H. Les erreurs de cotation")
    n = 2000
    t = 1_700_000_000_000 + np.arange(n, dtype=np.int64) * 500
    rng = np.random.default_rng(GRAINE + 9)
    mid = 20000.0 + np.cumsum(rng.normal(0, 0.3, size=n))
    bid, ask = mid - 0.4, mid + 0.4
    bid[700] -= 150.0
    ask[700] -= 150.0                                       # un tick aberrant isolé (-0,75 %)
    bid[1200] = ask[1200] + 1.0                             # un spread négatif
    g, ndoub, nsp, npic = _filtrer(t, bid, ask, 0.003)
    piege("H1 un tick aberrant ou un spread négatif est retiré avant tout test", (not g[700]) and (not g[1200]) and g.sum() == n - 2,
          f"{npic} pic et {nsp} spread invalide retirés sur {n} ticks")


# ------------------------------------------------------------------ I. pièces liées au champion (témoin, causalité, stabilité, reproductibilité)
def pieges_pieces() -> None:
    print("I. Les pièces liées au champion")


# ------------------------------------------------------------------ J. pratiques interdites
def pieges_interdits() -> None:
    print("J. Les pratiques interdites")


# ------------------------------------------------------------------ K. registres et empreintes
def pieges_registres() -> None:
    print("K. Registres et empreintes")


FAMILLES = {"A": pieges_score, "B": pieges_stats, "C": pieges_moteur, "D": pieges_hasard_et_futur, "E": pieges_scelle,
            "F": pieges_boucle, "G": pieges_portes, "H": pieges_cotation, "I": pieges_pieces, "J": pieges_interdits,
            "K": pieges_registres}


def main(argv: list[str] | None = None) -> int:
    choix = [a.upper() for a in (sys.argv[1:] if argv is None else argv)]
    inconnues = [a for a in choix if a not in FAMILLES]
    if inconnues:
        print(f"famille inconnue : {inconnues} ; familles : {' '.join(FAMILLES)}")
        return 2
    t0 = time.time()
    for nom, f in FAMILLES.items():
        if not choix or nom in choix:
            f()
            print(f"   ({time.time() - t0:.0f} s depuis le début)", flush=True)
    rates = [p["nom"] for p in PIEGES if not p["attrape"]]
    print(f"{len(PIEGES) - len(rates)}/{len(PIEGES)} pièges attrapés." + ("" if not rates else " RATÉS : " + ", ".join(rates)))
    if choix:
        print("Familles choisies à la main : le rapport n'est pas écrit (il faut tous les pièges).")
        return 0 if not rates else 1
    res = {"juge": "outils/tests_pieges.py", "quand": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "n_pieges": len(PIEGES), "n_attrapes": len(PIEGES) - len(rates), "tous_attrapes": not rates, "rates": rates,
           "duree_s": round(time.time() - t0), "empreinte_juges": empreintes.empreinte_globale(), "pieges": PIEGES}
    out = RACINE / "rapports" / "etape1" / "pieges.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0 if not rates else 1


if __name__ == "__main__":
    sys.exit(main())
