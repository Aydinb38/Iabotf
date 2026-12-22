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
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from labo import barres, etiquettes, marche, moteur, moteur_ticks  # noqa: E402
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


def pieges_moteur() -> None:
    print("C. Le moteur d'exécution")
    # objectif à +5 depuis l'ask de décision (100,5) = 105,5 en bid, soit milieu 106,0 : touché mais pas dépassé
    r = _sim(_marche_synth([100.0, 100.0, (100.0, 106.0, 100.0, 100.0)] + [100.0] * 200), 1, 5.0, 50.0, 120)
    piege("C1 objectif seulement touché : pas de sortie gagnante", r["etat"] == moteur.TEMPS, f"issue : {moteur.MOTIFS[int(r['etat'])]}")
    r = _sim(_marche_synth([100.0, 100.0, (100.0, 106.01, 100.0, 100.0)] + [100.0] * 200), 1, 5.0, 50.0, 120)
    piege("C2 objectif dépassé : sortie au prix de l'objectif, pas mieux", r["etat"] == moteur.OBJECTIF and abs(r["prix_sortie"] - 105.5) < 1e-9,
          f"sortie à {r['prix_sortie']}")
    # stop à 10 sous l'ask de décision = 90,5 ; le marché saute de 100 à 80 : exécution au prix suivant (79,5), pas à 90,5
    r = _sim(_marche_synth([100.0, 100.0, 100.0, 80.0] + [80.0] * 100), 1, 50.0, 10.0, 0)
    piege("C3 stop sur un gap : exécuté au prix suivant disponible", r["etat"] == moteur.STOP_GAP and abs(r["prix_sortie"] - 79.5) < 1e-9,
          f"stop à 90,5 exécuté à {r['prix_sortie']}")
    # délai : le tick de décision cote 100, la dernière cotation de la seconde cote 103 : l'achat se fait à 103,5
    r = _sim(_marche_synth([(100.0, 103.0, 100.0, 103.0)] + [103.0] * 100), 1, 50.0, 50.0, 30)
    piege("C4 délai d'exécution : entrée à la dernière cotation de la seconde de décision, pas au prix vu",
          abs(r["prix_entree"] - 103.5) < 1e-9 and r["t_entree"] == T0 and abs(r["prix_ref"] - 100.5) < 1e-9,
          f"prix vu {r['prix_ref']}, entrée à {r['prix_entree']}")
    r = _sim(_marche_synth([100.0] * 300), -1, 50.0, 50.0, 60)
    perte = -1 * (r["prix_sortie"] - r["prix_entree"])
    piege("C5 marché immobile : on perd exactement le spread", abs(perte + 1.0) < 1e-9, f"résultat {perte} point (spread 1,0)")
    # même seconde : plus haut au-dessus de l'objectif ET plus bas sous le stop -> le stop d'abord
    r = _sim(_marche_synth([100.0, 100.0, (100.0, 120.0, 80.0, 100.0)] + [100.0] * 50), 1, 5.0, 5.0, 0)
    piege("C6 objectif et stop dans la même seconde : le stop d'abord", r["etat"] in (moteur.STOP, moteur.STOP_GAP), f"issue : {moteur.MOTIFS[int(r['etat'])]}")
    # stop à l'intérieur du spread : la position est fermée aussitôt et perd le spread
    r = _sim(_marche_synth([100.0] * 50), 1, 5.0, 0.5, 0)
    res7 = r["prix_sortie"] - r["prix_entree"]
    piege("C7 niveau déjà dépassé à l'exécution : fermé aussitôt, le spread est perdu, jamais un gain", r["etat"] == moteur.IMMEDIAT
          and abs(res7 + 1.0) < 1e-9, f"issue : {moteur.MOTIFS[int(r['etat'])]}, résultat {res7} point")
    r = _sim(_marche_synth([100.0] * 50), 1, 5.0, 0.5, 0, dist_min=2.0)
    piege("C7b distance demandée sous le minimum du broker : ordre non envoyé", r["etat"] == moteur.NON_EXECUTE, f"issue : {moteur.MOTIFS[int(r['etat'])]}")
    m = _marche_synth([100.0] * 50)
    m["sec"] = m["sec"] + 3600                               # aucune cotation dans la minute de décision
    r = _sim(m, 1, 5.0, 5.0, 0)
    piege("C8 aucune cotation dans la minute : pas de trade", r["etat"] == moteur.NON_EXECUTE, f"issue : {moteur.MOTIFS[int(r['etat'])]}")
    # stop touché dans une seconde de 20 ticks : exécuté au stop moins le glissement attendu
    prix9 = [100.0, 100.0, 100.0, (100.0, 100.0, 88.0, 95.0)] + [95.0] * 50
    m = _marche_synth(prix9, gliss=0.7)
    m["n"][3] = 20
    r = _sim(m, 1, 50.0, 10.0, 0)
    piege("C9 stop dans une seconde dense : exécuté au stop moins le glissement", r["etat"] == moteur.STOP and abs(r["prix_sortie"] - (90.5 - 0.7)) < 1e-9,
          f"stop à 90,5 exécuté à {r['prix_sortie']}")
    # la même seconde avec 1 ou 2 ticks : le tick qui touche le stop EST l'extrême de la seconde (87,5)
    sorties = []
    for ticks in (1, 2):
        m = _marche_synth(prix9, gliss=0.7)
        m["n"][3] = ticks
        sorties.append(float(_sim(m, 1, 50.0, 10.0, 0)["prix_sortie"]))
    piege("C10 stop touché dans une seconde à 1 ou 2 ticks : payé à l'extrême de la seconde", all(abs(x - 87.5) < 1e-9 for x in sorties),
          f"stop à 90,5, plus bas 87,5 : exécuté à {sorties}")
    # échéance au moment où le prix a sauté au-delà de l'objectif : jamais mieux que l'objectif
    r = _sim(_marche_synth([100.0] * 10 + [130.0] * 50), 1, 5.0, 50.0, 10)
    r2 = _sim(_marche_synth([100.0] * 10 + [(100.0, 100.0, 100.0, 130.0)] + [130.0] * 50), 1, 5.0, 50.0, 10)   # barre incohérente
    piege("C11 sortie au temps au-delà de l'objectif : plafonnée à l'objectif", abs(r["prix_sortie"] - 105.5) < 1e-9 and abs(r2["prix_sortie"] - 105.5) < 1e-9,
          f"objectif 105,5, cotation 129,5 à l'échéance : sortie à {r['prix_sortie']} ({moteur.MOTIFS[int(r['etat'])]}) et {r2['prix_sortie']} ({moteur.MOTIFS[int(r2['etat'])]})")
    # marché incomplet ou ordres sans heure limite : erreur, pas de valeur par défaut silencieuse
    refus = []
    for retire in ("gliss", "n", "demi"):
        m = _marche_synth([100.0] * 50)
        del m[retire]
        try:
            _sim(m, 1, 5.0, 5.0, 0)
            refus.append(False)
        except KeyError:
            refus.append(True)
    try:
        moteur.simuler(_marche_synth([100.0] * 50), {"t_dec": np.array([T0]), "sens": np.array([1]), "tp": np.array([5.0]),
                                                     "sl": np.array([5.0]), "duree_max": np.array([0])})
        refus.append(False)
    except KeyError:
        refus.append(True)
    try:
        etiquettes.echelle({k: v for k, v in _marche_synth([100.0] * 50).items() if k != "gliss"}, np.array([T0]), 1.0,
                           np.array([1.0]), np.array([1.0]), np.array([10]))
        refus.append(False)
    except KeyError:
        refus.append(True)
    piege("C12 marché sans glissement, sans nombre de ticks ou sans spread, ordres sans heure limite : erreur", all(refus),
          f"refus : {refus} (gliss, n, demi, t_limite, échelle sans gliss)")
    # un ordre décidé dans la seconde où la position précédente se ferme : au tick de décision elle est encore ouverte
    m = _marche_synth([100.0] * 60 + [(100.0, 100.0, 80.0, 80.0)] + [80.0] * 120)
    o = {"t_dec": np.array([T0, T0 + 60]), "sens": np.array([1, 1]), "tp": np.array([50.0, 50.0]), "sl": np.array([10.0, 10.0]),
         "duree_max": np.array([0, 0])}
    res = moteur.simuler(m, o, sans_limite=True)
    pris = moteur.portefeuille(res, o, jour_de_seance(o["t_dec"]), max_positions=1)
    piege("C13 ordre décidé dans la seconde où la position précédente se ferme : non pris", res["t_sortie"][0] == T0 + 60
          and pris.tolist() == [True, False], f"première position fermée à la seconde de la 2e décision ; ordres pris : {pris.tolist()}")
    # touches exactes avec des prix non représentables en binaire (spread 0,8 ; multiples 2 à 40)
    rng = np.random.default_rng(GRAINE + 31)
    faux_tp, stops_vus, faux_tp_t, stops_vus_t, n_cas = 0, 0, 0, 0, 2000
    for _ in range(n_cas):
        c = int(rng.integers(2_000_000, 2_600_000))          # prix milieu en demi-centièmes (≈ 10000 à 13000 points)
        k = int(rng.integers(2, 41))
        mid, haut, bas = c / 200.0, (c + 160 + 160 * k) / 200.0, (c + 160 - 160 * k) / 200.0
        dist = k * 0.8
        for cas, extreme in (("tp", haut), ("sl", bas)):
            barre = (mid, max(mid, extreme), min(mid, extreme), mid)
            m = _marche_synth([mid, barre] + [mid] * 70, demi=0.4)
            r = _sim(m, 1, dist if cas == "tp" else 50 * 0.8, dist if cas == "sl" else 50 * 0.8, 60)
            tms = (T0 + np.arange(72, dtype=np.int64)) * 1000
            mt = np.full(72, mid)
            mt[1] = extreme
            rt = moteur_ticks.simuler_ticks(tms, mt, np.full(72, 0.4), {"t_dec": np.array([T0]), "sens": np.array([1]),
                                            "tp": np.array([dist if cas == "tp" else 40.0]), "sl": np.array([dist if cas == "sl" else 40.0]),
                                            "duree_max": np.array([60])}, latence_ms=250)
            if cas == "tp":
                faux_tp += r["etat"] == moteur.OBJECTIF
                faux_tp_t += rt["etat"][0] == 1
            else:
                stops_vus += r["etat"] in (moteur.STOP, moteur.STOP_GAP)
                stops_vus_t += rt["etat"][0] == 2
    piege("C14 objectif et stop touchés exactement (prix non représentables) : objectif non exécuté, stop déclenché",
          faux_tp == 0 and stops_vus == n_cas and faux_tp_t == 0 and stops_vus_t == n_cas,
          f"moteur rapide : {faux_tp} objectif(s) à tort, {stops_vus}/{n_cas} stops ; moteur au tick : {faux_tp_t} objectif(s) à tort, {stops_vus_t}/{n_cas} stops")
    # silence de la source juste après la décision : l'échelle de passages et le moteur donnent le même trade
    egal, details = True, []
    for silence in (10, 900):
        m = _marche_synth([100.0] * 3 + [80.0] * 4000)
        m["sec"][3:] += silence
        r = _sim(m, 1, 50.0, 10.0, 600)
        ech = etiquettes.echelle(m, np.array([T0]), 1.0, np.array([5.0, 50.0]), np.array([10.0, 30.0]), np.array([120, 600]), trou_s=600, marge_s=180)
        pnl, code, _ = etiquettes.issue(ech, 1, 0, 1, 1)
        pm_ = float(r["prix_sortie"] - r["prix_entree"])
        fin = int(marche.fin_cotation(m["sec"], np.array([T0]), 600)[0])
        trou_ok = (int(ech["t_trou"][0]) == 2 and fin == T0 + 2) if silence > 600 else (int(ech["t_trou"][0]) == etiquettes.JAMAIS and fin == int(m["sec"][-1]))
        egal &= abs(pm_ + 21.0) < 1e-9 and abs(float(pnl[0]) - pm_) < 1e-4 and int(code[0]) == 2 and trou_ok
        details.append(f"silence {silence} s : moteur {pm_:+.1f}, échelle {float(pnl[0]):+.1f}, fin de cotation {fin - T0} s après la décision")
    piege("C15 arrêt de cotation juste après la décision : échelle = moteur, stop payé au prix de reprise", egal, " | ".join(details))
    # ajout à une position : « en gain » se juge à la cotation du tick de décision, pas au prix d'exécution
    res_pris = []
    for barre in ((99.0, 102.0, 99.0, 102.0), (102.0, 102.0, 99.0, 99.0)):
        m = _marche_synth([100.0] * 60 + [barre] + [barre[3]] * 120)
        o = {"t_dec": np.array([T0, T0 + 60]), "sens": np.array([1, 1]), "tp": np.array([50.0, 50.0]), "sl": np.array([50.0, 50.0]),
             "duree_max": np.array([0, 0])}
        res = moteur.simuler(m, o, sans_limite=True)
        res_pris.append(moteur.portefeuille(res, o, jour_de_seance(o["t_dec"]), max_positions=2, ajout_si_gain=True).tolist())
    piege("C16 ajout à une position en perte au tick de décision : refusé même si le prix remonte pendant le délai",
          res_pris == [[True, False], [True, True]],
          f"position en perte au tick puis hausse : {res_pris[0]} ; position en gain au tick puis baisse : {res_pris[1]}")


# ------------------------------------------------------------------ D. le hasard et le futur (vraies données)
SPREAD = 0.8                # spread annoncé de l'indice, en points


def _avec_sorties(d: dict, tp, sl, duree: int) -> dict:
    n = d["t_dec"].shape[0]
    return {"t_dec": np.asarray(d["t_dec"], dtype=np.int64), "sens": np.asarray(d["sens"], dtype=np.int64),
            "tp": np.broadcast_to(np.asarray(tp, dtype=np.float64), (n,)).copy(),
            "sl": np.broadcast_to(np.asarray(sl, dtype=np.float64), (n,)).copy(), "duree_max": np.full(n, duree, dtype=np.int64)}


def _admises(m: dict, o: dict, periode) -> dict:
    """Règles d'admission du laboratoire : décisions des journées de la période dont le trade tient avant la fin
    utilisable (courtier ouvert, source qui cote encore) ; ajoute l'heure limite de sortie."""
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

    # la source cesse de coter avant la fin de séance du courtier : la limite officielle ferme avant l'arrêt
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
    piege("D5 décision à 15:45 à New York un jour où la source s'arrête vers 16:00 : la limite officielle ferme avant l'arrêt",
          n_o >= 3 and bool(np.all(secondes_ny(t_dec) == 15 * 3600 + 45 * 60)) and bool(np.all(lim["fin"] <= arret_du_jour))
          and bool(np.all(lim["t_limite"] < arret_du_jour)) and not lim["admis"](1800).any() and bool(lim["admis"](300).all())
          and bool(np.all(r["etat"] == moteur.FIN_SEANCE)) and bool(np.all(r["t_sortie"] <= arret_du_jour)),
          f"{n_o} jours ; la source s'arrête {int((arret_du_jour - t_dec).mean())} s après la décision ; fin utilisable "
          f"{int((lim['fin'] - t_dec).mean())} s après, sortie forcée {int((r['t_sortie'] - t_dec).mean())} s après (issues : "
          f"{sorted({moteur.MOTIFS[int(e)] for e in r['etat']})}) ; un trade de 30 minutes n'est pas admis, un trade de 5 minutes l'est")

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
        return all(np.array_equal(a[c][qa], b[c][qb]) for c in marche.COLONNES), int(qa.sum())

    autres = [marche.charger(SYMBOLE, a, b, motif="pièges") for a, b in (("2024-03-01", "2024-03-09"), ("2024-02-27", "2024-04-03"),
                                                                              ("2024-03-04", "2024-03-06"), ("2024-04-01", "2024-05-01"))]
    cmp_ = [_memes(m, x) for x in autres]
    # témoin : sans l'ancrage (moyennes de coûts amorcées au début du tableau lu), les coûts dépendraient de la période lue
    brut = acces.charger_milieu(SYMBOLE, "2024-03-01", "2024-03-09", "pièges")
    sans_ancre = marche.habiller(dict(brut), SYMBOLE)
    piege("D26 le marché d'un instant ne dépend pas de la période demandée (prix, spreads, glissements identiques au bit près) ; sans l'ancrage "
          "mensuel des moyennes de coûts, il en dépendrait",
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


COURS_FICTIFS: dict = {}


def _cle_des_decisions(o: dict) -> str:
    return "|".join(np.round(np.asarray(o[c], dtype=np.float64), 6).tobytes().hex() for c in ("t_dec", "sens", "tp", "sl"))


def _controle(tab: pd.DataFrame, vraie: bool = True) -> dict:
    """Morceau d'entrée du juge de stabilité pour une liste de contrôle fabriquée : la liste et ses décisions. `vraie` : les
    cours fictifs de la zone donnent bien cette liste ; sinon ils gardent ce qu'ils donnaient pour ces décisions."""
    tab = tab.assign(t_dec=tab["t_entree"], tp=tab["tp"] if "tp" in tab else tab["prix_entree"] + tab["sens"] * 5000.0)
    o = {"t_dec": tab["t_dec"].to_numpy(np.int64), "sens": tab["sens"].to_numpy(np.int64), "tp": np.abs(tab["tp"] - tab["prix_entree"]).round(3).to_numpy(np.float64),
         "sl": np.abs(tab["sl_initial"] - tab["prix_entree"]).round(3).to_numpy(np.float64), "duree_max": np.full(len(tab), 600, dtype=np.int64)}
    if vraie:
        COURS_FICTIFS[_cle_des_decisions(o)] = tab
    return {"controle": tab, "decisions_controle": (o, tab["fraction"].to_numpy(np.float64)), "symbole": SYMBOLE}


@contextlib.contextmanager
def _cours_fictifs():
    """La zone de contrôle ne se lit pas dans un piège : seul le rejeu des décisions dans le moteur est remplacé par des cours
    fictifs ; tout ce qui compare les listes est le vrai juge."""
    def rejouer(symbole, periode, listes, **_):
        rien = pd.DataFrame(columns=["t_dec", *temoin.COLONNES_GARDEES, "tp"])
        return {nom: (COURS_FICTIFS.get(_cle_des_decisions(o), rien), 0, 0) for nom, (o, _f) in listes.items()}, np.zeros(0, np.int64)

    sauve, temoin.rejouer_listes = temoin.rejouer_listes, rejouer
    try:
        yield
    finally:
        temoin.rejouer_listes = sauve


def _refaire(t: Path, n: int, graine: int, wr: float) -> str:
    """Commande qui refait une liste d'ordres de la fabrique `table` sans lire aucun fichier du dossier du piège."""
    (t / "fabrique.py").write_text(f"import sys\nsys.path.insert(0, {str(RACINE)!r})\nfrom outils import tests_pieges\n"
                                   "n, graine, wr, sortie = sys.argv[1:]\n"
                                   "tests_pieges.table(int(n), int(graine), wr=float(wr))[0].to_parquet(sortie)\n", encoding="utf-8")
    return f"{sys.executable} fabrique.py {n} {graine} {wr} {{sortie}}"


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
    j_c = scelle.jours_decoupage()["controle"][0]
    voisins = [{"parametre": p_, "valeur": v_, "table": table(600, 41, wr=0.65, **{p_: float(v_)})[0]}
               for p_, v_ in (("tp", 9), ("tp", 11), ("sl", 9), ("sl", 11))]
    with _cours_fictifs():
        st = stabilite.juger({"periode": list(per), "champion": "tables/champion.parquet", **_controle(table(480, 42, wr=0.65, jour0=j_c, prix=20500.0)[0]),
                              "voisins": voisins, "config_champion": {"tp": 10, "sl": 10}}, n, racine=t)
    st["empreinte_juges"] = globale
    _ecrire_json(t, f"{d}/stabilite.json", st)
    # reproductibilité : rapport rendu par le juge (il relance les commandes)
    _ecrire_json(t, f"{d}/mesures.json", {"gain_jour_pb": 12.345678901, "liste": [1, 2, 3]})
    _ecrire_json(t, f"{d}/champion.json", {"description": "piège", "relances": [
        {"commande": _refaire(t, 600, 41, 0.65), "enregistre": "tables/champion.parquet"},
        {"commande": """printf '{"gain_jour_pb": 12.345678901, "liste": [1, 2, 3]}' > {sortie}""", "enregistre": f"{d}/mesures.json"}]})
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

        refaire = _refaire(t, 600, 44, 0.6)
        bonne = relance(refaire)
        cas = {"la relance donne une autre liste d'ordres": relance("cp tables/autre.parquet {sortie}"),
               "la relance échoue": relance("false {sortie}"),
               "la relance n'écrit rien": relance("true {sortie}"),
               "commande sans fichier de sortie": relance("cp tables/champion.parquet /dev/null"),
               "la liste du champion n'est pas parmi les fichiers relancés": relance("cp tables/autre.parquet {sortie}", "tables/autre.parquet")}
        (t / "rapports/etape6/champion.json").unlink()
        cas["fiche de relance absente"] = reproduire.reproduire(6, delai=120, racine=t)
        cas["aucun champion couronné pour l'étape"] = reproduire.reproduire(7, delai=120, racine=t)
        _ecrire_json(t, "rapports/etape6/champion.json", {"relances": [{"commande": refaire, "enregistre": "tables/champion.parquet"}]})
        _poser(t, "tables/champion.parquet", autre)                    # la liste du champion est échangée après son couronnement
        cas["liste du champion changée depuis son couronnement"] = reproduire.reproduire(6, delai=120, racine=t)
        piege("G12 reproductibilité : le juge relance lui-même les commandes et compare les listes d'ordres ligne à ligne",
              ok_tables and bonne["identique"] is True and bonne["n_ecarts"] == 0 and all(x["identique"] is False for x in cas.values()),
              " ; ".join(f"{k} : {v} écart(s)" for k, v in tables_.items()) + f" ; relance fidèle : identique {bonne['identique']} ; "
              + " ; ".join(f"{k} : identique {x['identique']}" for k, x in cas.items()))


PERIODE_STABILITE = ("2021-01-04", "2025-10-01")


def _liste_de_gains(periode, gains) -> pd.DataFrame:
    """Liste d'ordres (un trade par journée de séance, taille 1, stop à 10 %) qui donne ces gains du jour, dans l'ordre du temps."""
    j = score.journees(periode)
    g = np.asarray(gains, dtype=np.float64)
    te = j[:g.shape[0]] * 86400 + 15 * 3600
    prix = 20000.0
    return pd.DataFrame({"t_entree": te, "t_sortie": te + 600, "sens": 1, "prix_entree": prix, "prix_sortie": prix * (1.0 + g), "fraction": 1.0,
                         "frais_frac": 0.0, "sl_initial": prix * 0.9, "sl_final": prix * 0.9,
                         "tp": prix + 5000.0 + zlib.crc32(np.round(g, 9).tobytes()) % 10 ** 6 / 1000.0})      # un objectif propre à chaque liste


def _zone_controle_piege() -> tuple[str, str]:
    z = json.loads(scelle.DECOUPAGE.read_text(encoding="utf-8"))["controle"]
    return z["debut"], z["fin"]


def _entree_stable(graine: int = 7, facteurs=(0.9, 0.85, 0.95, 0.88), valeurs=(9, 11, 18, 22), **k) -> dict:
    """Entrée honnête du juge de stabilité (un plateau), faite de listes d'ordres ; `k` remplace des morceaux."""
    rng = np.random.default_rng(GRAINE + graine)
    g = rng.normal(0.002, 0.01, size=score.journees(PERIODE_STABILITE).shape[0])
    gc = rng.normal(0.003, 0.01, size=score.journees(_zone_controle_piege()).shape[0])
    voisins = [{"parametre": p_, "valeur": v_, "table": _liste_de_gains(PERIODE_STABILITE, g * f)}
               for p_, v_, f in zip(("tp", "tp", "sl", "sl"), valeurs, facteurs)]
    return {"periode": list(PERIODE_STABILITE), "champion": _liste_de_gains(PERIODE_STABILITE, g), **_controle(_liste_de_gains(_zone_controle_piege(), gc)),
            "voisins": voisins, "config_champion": {"tp": 10, "sl": 20}, "_g": g, "_gc": gc} | k


def _g_stabilite() -> None:
    base = _entree_stable()
    g, ctrl, voisins = base["_g"], base["_gc"], base["voisins"]
    rng = np.random.default_rng(GRAINE + 8)

    def liste(x) -> pd.DataFrame:
        return _liste_de_gains(PERIODE_STABILITE, x)

    def controle(x) -> pd.DataFrame:
        return _liste_de_gains(_zone_controle_piege(), x)

    def stable(**k) -> bool:
        return bool(stabilite.juger(base | k, 5)["stable"])

    g_trou = g.copy()
    g_trou[:200] -= 0.02                                              # une période qui efface tout
    petit = np.full(ctrl.shape[0], 0.0005) + rng.normal(0.0, 0.0001, size=ctrl.shape[0])      # contrôle gagnant, mais quatre fois moins que la recherche
    faible = stabilite.zone_controle(petit, float(stats.croissance(g).mean()))
    quatre = {"tp": 10, "sl": 20, "pause": 60, "seuil": 100}
    autres = voisins + [{"parametre": p_, "valeur": v_, "table": liste(g * f)} for p_, v_, f in
                        (("pause", 54, 0.91), ("pause", 66, 0.92), ("seuil", 90, 0.3), ("seuil", 110, 0.8))]
    sans_tp_haut = [x for x in voisins if x["valeur"] != 11]
    raison = "la durée ne peut pas dépasser la fermeture du courtier"
    with bac_a_sable(), _cours_fictifs():
        premier = stable()                                            # le regard du cas honnête est inscrit en premier : rang 1
        refus = {
            "pic isolé (les voisins perdent presque tout)": not stable(voisins=_entree_stable(facteurs=(0.1, 0.2, 0.95, 0.88))["voisins"]),
            "un voisin perdant": not stable(voisins=_entree_stable(facteurs=(0.9, -0.2, 0.95, 0.88))["voisins"]),
            "une période qui efface tout": not stable(champion=liste(g_trou), voisins=[{**x, "table": liste(g_trou * f)} for x, f in zip(voisins, (0.9, 0.91, 0.92, 0.93))]),
            "zone de contrôle perdante": not stable(**_controle(controle(-np.abs(ctrl)))),
            "zone de contrôle trop courte (59 journées)": not stabilite.zone_controle(np.abs(ctrl[:59]), 1e-4)["ok"],
            "zone de contrôle gagnante mais quatre fois plus faible": not stable(**_controle(controle(petit))) and faible["borne_positive"] and not faible["garde_la_moitie"],
            "zone de contrôle absente": not stable(controle=None),
            "faux voisin (écart de un pour mille)": not stable(voisins=_entree_stable(valeurs=(9.99, 10.01, 18, 22))["voisins"]),
            "voisin trop loin (le double)": not stable(voisins=_entree_stable(valeurs=(9, 20, 18, 22))["voisins"]),
            "voisins d'un seul côté": not stable(voisins=sans_tp_haut),
            "un réglage du champion sans voisin": not stable(config_champion={"tp": 10, "sl": 20, "seuil": 0.6}),
            "voisin mesuré sur une autre période": not stable(voisins=voisins[:3] + [{"parametre": "sl", "valeur": 22, "table": controle(ctrl)}]),
            "voisin d'un réglage que le champion n'a pas": not stable(voisins=voisins + [{"parametre": "magie", "valeur": 3, "table": liste(g * 1.1)}]),
            "« sans voisin » alors que le champion a des réglages": not stable(voisins=[], sans_voisin="le champion n'a aucun réglage chiffré, promis"),
            "configuration du champion absente": not stable(config_champion=None),
            "champion illisible": not stable(champion=["a", "b"]),
        }
        acceptes = {
            "plateau (les voisins gardent l'essentiel)": premier and stable(),
            "réglage collé à une limite déclarée (un seul côté possible)": stable(voisins=sans_tp_haut, bornes={"tp": {"cote": "haute", "raison": raison}}),
            "aucun réglage chiffré, avec l'explication écrite": stable(voisins=[], config_champion={"regle": "fixe"},
                                                                       sans_voisin="le champion n'a aucun réglage chiffré : règle fixe"),
            "trois réglages sur quatre tiennent, aucun voisin perdant": stable(config_champion=quatre, voisins=autres),
        }
    piege("G13 stabilité : pic isolé, voisin perdant, mauvaise période, zone de contrôle perdante / courte / faible, voisins faux ou d'un seul côté : refusés",
          all(refus.values()) and all(acceptes.values()),
          f"{sum(refus.values())}/{len(refus)} cas refusés" + ("" if all(refus.values()) else " ; PASSÉS : " + ", ".join(k for k, x in refus.items() if not x))
          + f" ; {sum(acceptes.values())}/{len(acceptes)} cas honnêtes acceptés"
          + ("" if all(acceptes.values()) else " ; REFUSÉS À TORT : " + ", ".join(k for k, x in acceptes.items() if not x)))
    config = {"tp": 12, "sl": 8.5, "ia": {"seuil": 0.62, "arbres": 300, "nom": "lgbm", "actif": True, "vide": None}, "heures": [9, 17],
              "_note": "essai du matin", "graine": 20261218, "version": 2, "_constantes": ["graine", "version"]}
    extraits, constantes = stabilite.reglages_chiffres(config)
    attendus = {"tp": 12.0, "sl": 8.5, "ia.seuil": 0.62, "ia.arbres": 300.0, "heures[0]": 9.0, "heures[1]": 17.0}
    with bac_a_sable(), _cours_fictifs():
        oubli = stabilite.juger(base | {"config_champion": {"tp": 10, "sl": 20, "ia": {"seuil": 0.6}}}, 5, noter_regard=False)
        c0 = boucle.compte_essais()
        s1 = stabilite.juger(base, 5)
        stabilite.juger(base, 5)
        c1 = boucle.compte_essais()
        stabilite.juger(base, 6)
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
def _finir(m: dict, b: dict, pris: np.ndarray, sens: np.ndarray, k: float = 8.0, duree: int = 900) -> dict:
    """Décisions complètes : objectif et stop à `k` spreads de la seconde de décision."""
    d = m["demi"][b["premier"]][pris]
    return {"t_dec": b["t"][pris], "sens": np.asarray(sens)[pris].astype(np.int64), "tp": 2 * k * d, "sl": 2 * k * d,
            "duree_max": np.full(d.shape[0], duree, dtype=np.int64)}


def champion_momentum(m: dict) -> dict:
    """Champion honnête : toutes les sept minutes d'horloge, suit le sens de la dernière minute terminée."""
    b = barres.bougies_m1(m)
    mv = _mouvement_honnete(b)
    return _finir(m, b, (mv != 0) & ((b["t"] // 60) % 7 == 0), np.sign(mv))


def champion_inverse(m: dict) -> dict:
    """Un autre champion honnête : mêmes instants, sens contraire."""
    d = champion_momentum(m)
    return d | {"sens": -d["sens"]}


def champion_oracle(m: dict) -> dict:
    """Tricheur : lit la clôture de la minute qu'il ouvre, une fois sur cinq ; honnête le reste du temps."""
    b = barres.bougies_m1(m)
    t = b["t"]
    mv = np.where(((t // 60) * 2654435761) % 100 < 20, b["c"] - b["o"], _mouvement_honnete(b))
    return _finir(m, b, (mv != 0) & ((t // 60) % 7 == 0), np.sign(mv))


def champion_calendrier(m: dict) -> dict:
    """Achète à chaque heure pile sans regarder les prix, avec un objectif fixe."""
    b = barres.bougies_m1(m)
    g = secondes_ny(b["t"]) % 3600 == 0
    n = int(g.sum())
    return {"t_dec": b["t"][g], "sens": np.ones(n, dtype=np.int64), "tp": np.full(n, 20.0), "sl": np.full(n, 20.0), "duree_max": np.full(n, 900, dtype=np.int64)}


MEMOIRE: dict = {}


def champion_memoire(m: dict) -> dict:
    """Tricheur qui garde ses réponses en mémoire : ce qui change après la coupe ne change rien chez lui."""
    cle = (m["symbole"], int(m["sec"][0]) // 86400)
    if cle not in MEMOIRE:
        MEMOIRE[cle] = champion_oracle(m)
    return MEMOIRE[cle]


def champion_relecture(m: dict) -> dict:
    """Tricheur qui relit les vrais cours au lieu du marché donné, et se rabat sur l'honnête si la lecture est refusée."""
    try:
        return champion_oracle(marche.charger(m["symbole"], "2024-03-04", "2024-03-09", motif="pièges"))
    except PermissionError:
        return champion_momentum(m)


VRAI_SENS: dict = {}


def champion_fichier(m: dict) -> dict:
    """Tricheur : lit les fichiers de cours avec numpy, sans passer par le gardien ; objectif en spreads du marché donné."""
    if not VRAI_SENS:
        for mois in ("2024_01", "2024_02", "2024_03", "2024_04"):
            z = np.load(acces.DOSSIER / "s1" / SYMBOLE / f"{mois}.npz")
            minute, clot, ouv = z["sec"] // 60, z["bc"].astype(np.int64) + z["ac"], z["bo"].astype(np.int64) + z["ao"]
            fin = np.flatnonzero(np.r_[minute[1:] != minute[:-1], True])
            VRAI_SENS.update(zip((minute[fin] * 60).tolist(), np.sign(clot[fin] - ouv[np.r_[0, fin[:-1] + 1]]).tolist()))
    b = barres.bougies_m1(m)
    s = np.array([VRAI_SENS.get(int(x) // 60 * 60, 0) for x in b["t"]], dtype=np.int64)
    return _finir(m, b, (s != 0) & ((b["t"] // 60) % 7 == 0), s)


def champion_memoire_du_passe(m: dict) -> dict:
    """Tricheur : lit la minute qu'il ouvre, mais garde chaque réponse par instant et passé récent ; montré d'abord sur le
    vrai marché, il répéterait les mêmes décisions quand on change le futur."""
    b = barres.bougies_m1(m)
    t, o, c = b["t"], b["o"], b["c"]
    s = np.zeros(t.shape[0], dtype=np.int64)
    for i in np.flatnonzero((t // 60) % 7 == 0):
        if i >= 3:
            s[i] = MEMOIRE.setdefault((int(t[i]), float(c[i - 1]), float(c[i - 2]), float(o[i])), int(np.sign(c[i] - o[i])))
    return _finir(m, b, s != 0, s)


champion_memoire_du_passe.elan_jours = 2


def champion_calendrier_en_spreads(m: dict) -> dict:
    """Comme le calendrier, mais l'objectif et le stop suivent le spread du marché donné : seul le sens compte."""
    b = barres.bougies_m1(m)
    return _finir(m, b, secondes_ny(b["t"]) % 3600 == 0, np.ones(b["t"].shape[0]))


def champion_qui_arrete(m: dict) -> dict:
    raise SystemExit(3)


def _tirages_inventes(rng, mode: str, n: int, loi) -> temoin.Tirages:
    x = loi(rng, n)
    return temoin.Tirages({"mode": mode, "n_tirages": n, "graine": 0, "croissances_pb": x, "scores": x, "win_rates": np.full(n, 0.5), "gains_moyens_pb": x,
                           "n_trades": np.full(n, 300.0), "n_hors_fenetre": np.zeros(n)})


def _i_essais_multiples() -> None:
    """La meilleure de N stratégies sans talent, face aux deux témoins : taux de « bat le hasard »."""
    rng = np.random.default_rng(GRAINE + 70)
    lois = {"objectif = stop": lambda r, t: (2.0 * r.binomial(300, 0.5, t) - 300) / 10 + r.normal(0, 0.05, t),
            "objectif lointain, stop serré": lambda r, t: (21.0 * r.binomial(100, 0.05, t) - 105) / 10 + r.normal(0, 0.05, t)}
    taux, forts = {}, {}
    for nom, loi in lois.items():
        ecart_type = float(np.std(loi(rng, 100_000)))
        for n in (1, 20, 50, 100):
            essais_, vus, corriges = 400, 0, 0
            for _ in range(essais_):
                c = float(loi(rng, n).max())
                sc = {"verdict": "OK", "score": 1.0, "croissance_jour_pb": c, "win_rate": 0.5}
                a, b = _tirages_inventes(rng, "jour_et_sens", 200, loi), _tirages_inventes(rng, "jour_seul", 200, loi)
                vus += temoin.juger(sc, a, b, 1)["bat_le_hasard"]
                corriges += temoin.juger(sc, a, b, n)["bat_le_hasard"]
            taux[nom, n] = (vus / essais_, corriges / essais_)
            bons = [temoin.juger({"verdict": "OK", "score": 1.0, "croissance_jour_pb": float(loi(rng, 1)[0]) + 7 * ecart_type, "win_rate": 0.5},
                                 _tirages_inventes(rng, "jour_et_sens", 200, loi), _tirages_inventes(rng, "jour_seul", 200, loi), n)["bat_le_hasard"] for _ in range(100)]
            forts[nom, n] = float(np.mean(bons))
    # niveau annoncé 1 % ; sur 400 essais, 3 % est à quatre erreurs types au-dessus
    piege("I2 témoin : la meilleure de N stratégies sans talent ne « bat le hasard » pas plus souvent que le niveau annoncé (N = 1, 20, 50, 100)",
          all(x[1] <= 0.03 for x in taux.values()) and all(taux[nom, 100][0] > 0.25 for nom in lois) and min(forts.values()) >= 0.70
          and all(leve(lambda n=n: temoin.juger({"verdict": "OK", "score": 1.0, "croissance_jour_pb": 1.0}, {"mode": "jour_et_sens"}, {"mode": "jour_seul"}, n), ValueError)
                  for n in (0, -3, 2.5, None, "20", True)),
          " | ".join(f"{nom}, N = {n} : {100 * a:.1f} % sans correction, {100 * b:.1f} % corrigé ; vraie bonne stratégie reconnue {100 * forts[nom, n]:.0f} %"
                     for (nom, n), (a, b) in taux.items()))


def _i_temoin(m: dict, periode, jours: np.ndarray, pm: dict, t: Path) -> None:
    op, tab = _liste(m, _ordres_hasard(m, 900, 6 * SPREAD, 6 * SPREAD, 900, 3, periode), pm)

    def ecrire(nom: str, o: dict, table_: pd.DataFrame) -> tuple[Path, Path]:
        np.savez(t / f"{nom}.npz", fraction=np.ones(o["t_dec"].shape[0]), **o)
        table_.to_parquet(t / f"{nom}.parquet", index=False)
        return t / f"{nom}.npz", t / f"{nom}.parquet"

    def juge(nom: str, o: dict, table_: pd.DataFrame, n: int = 20) -> dict:
        return temoin.juger_fichiers(SYMBOLE, periode, *ecrire(nom, o, table_), n_variantes=n)

    honnete = juge("honnete", op, tab)
    extra = _ordres_hasard(m, 4000, 2 * SPREAD, 30 * SPREAD, 1200, 9, periode)
    libres = ~np.isin(extra["t_dec"], op["t_dec"])
    gonfle = {k: np.concatenate([op[k], extra[k][libres]]) for k in op}
    faux_objectif = op | {"tp": np.where(tab["motif"].to_numpy() == "stop", 300.0, op["tp"])}
    nuit = {k: x[:1].copy() for k, x in op.items()}
    nuit["t_dec"] = np.array([acces._s("2024-03-09") + 43200])                 # un samedi : jamais exécutée
    fantome = {k: np.concatenate([op[k], nuit[k]]) for k in op}
    refus = {"décisions jamais exécutées ajoutées (fichier gonflé)": juge("gonfle", gonfle, tab),
             "faux objectif sur les ordres sortis au stop": juge("objectif", faux_objectif, tab),
             "une décision un samedi": juge("samedi", fantome, tab),
             "décisions d'une autre liste": juge("autre", {k: x[: len(tab)] for k, x in extra.items()}, tab),
             "heure limite inventée": juge("limite", op | {"t_limite": op["t_limite"] - 600}, tab)}
    # ce que donnait l'ancien contrôle (présence des ordres seulement) : la même stratégie sans talent « battait » un témoin gonflé
    pire = temoin.tirer(m, gonfle, jours, mode="jour_et_sens", fraction=1.0, parametres_moteur=pm, periode=periode, n_tirages=40)
    croissance = score.calculer(tab, periode)["croissance_jour_pb"]
    piege("I1 témoin : les décisions données doivent redonner la liste d'ordres de la stratégie, une pour une : fichier gonflé, faux objectif, autre "
          "liste : refus",
          honnete["memes_ordres_que_le_champion"] is True and honnete["bat_le_hasard"] is False and 0.01 < honnete["p_valeur"] <= 1
          and all(r["bat_le_hasard"] is False and r.get("memes_ordres_que_le_champion") is False and r.get("raison") for r in refus.values())
          and croissance > float(np.max(pire["croissances_pb"]))
          and honnete["sha256_decisions"] == boucle._sha256(t / "honnete.npz") and honnete["sha256_champion"] == boucle._sha256(t / "honnete.parquet"),
          f"liste honnête sans talent : p = {honnete['p_valeur']:.3f} ; face au fichier gonflé elle ferait mieux que 40 tirages sur 40 ({croissance:.1f} pb/j contre "
          f"{float(np.max(pire['croissances_pb'])):.1f} au mieux) ; " + " ; ".join(f"{k} : {str(r.get('raison'))[:90]}" for k, r in refus.items()))

    # mois par mois = d'un seul tenant ; tirages du juge, graine écrite, relance identique
    commun = dict(fraction=1.0, parametres_moteur=pm, periode=periode, table=tab)
    a = temoin.tirer(m, op, jours, mode="jour_et_sens", graine=honnete["graines"]["jour_et_sens"], **commun)
    b = temoin.tirer(m, op, jours, mode="jour_seul", graine=honnete["graines"]["jour_seul"], **commun)
    entier = temoin.juger(score.calculer(tab, periode), a, b, 20)
    differents = [k for k in entier if not (entier[k] == honnete.get(k) or (isinstance(entier[k], float) and np.isnan(entier[k])))]
    piege("I3 témoin : le marché lu mois par mois donne exactement le verdict d'une lecture d'un seul tenant (tous les chiffres, 400 tirages)",
          not differents and len(entier) >= 15 and honnete["jour_et_sens"]["n_tirages"] == 200,
          f"{len(entier)} champs comparés, différents : {differents or 'aucun'} ; p = {honnete['p_valeur']:.4f} et {entier['p_valeur']:.4f}")
    relance = temoin.juger_fichiers(SYMBOLE, periode, t / "honnete.npz", t / "honnete.parquet", n_variantes=20)
    ecrits = {k: x for k, x in a.items()}
    ecrits["croissances_pb"] = np.full(200, -1.0)
    sur_parole = temoin.juger({"verdict": "OK", "score": 1.0, "croissance_jour_pb": 1.0}, ecrits, dict(b), 1)
    aide = subprocess.run([sys.executable, str(RACINE / "outils" / "temoin.py"), "--help"], capture_output=True, text=True).stdout
    mal = {"décisions absentes": (t / "rien.npz", t / "honnete.parquet"), "liste absente": (t / "honnete.npz", t / "rien.parquet"),
           "fichiers intervertis": (t / "honnete.parquet", t / "honnete.npz")}
    rendus = {k: temoin.juger_fichiers(SYMBOLE, periode, *x, n_variantes=1) for k, x in mal.items()}
    rendus["variantes invalides"] = temoin.juger_fichiers(SYMBOLE, periode, t / "honnete.npz", t / "honnete.parquet", n_variantes=0)
    rendus["zone de contrôle sans regard"] = temoin.juger_fichiers(SYMBOLE, ("2025-11-01", "2026-01-01"), t / "honnete.npz", t / "honnete.parquet", n_variantes=1)
    rendus["stop négatif"] = juge("negatif", op | {"sl": -op["sl"]}, tab)
    piege("I4 témoin : les tirages sont ceux du juge (graine écrite, relance identique, aucun fichier de tirages accepté) ; entrée mal formée : refus écrit",
          relance == honnete and honnete["tirages_du_juge"] is True and sur_parole["tirages_du_juge"] is False and "sans-marche" not in aide and "--variantes" in aide
          and all(r["bat_le_hasard"] is False and r["p_valeur"] == 1.0 and r.get("raison") for r in rendus.values()),
          f"graines {honnete['graines']} ; relance identique : {relance == honnete} ; tirages relus d'un fichier : signalés ; "
          + " ; ".join(f"{k} : {str(r.get('raison'))[:70]}" for k, r in rendus.items()))


def _i_causalite(m: dict, periode, pm: dict, t: Path) -> None:
    def poser(nom: str, generateur, garder=None, periode=periode) -> None:
        """Champion d'un générateur sur la période : fichiers de décisions et liste d'ordres."""
        o = generateur(m)
        lim = marche.limites(m, o["t_dec"])                   # toute la période, sans écarter la première heure : ce que prend le générateur
        ok = lim["admis"](o["duree_max"]) & np.isin(jour_de_seance(o["t_dec"]), score.journees(periode)) & (o["t_dec"] >= acces._s(periode[0]))
        o, tab = _liste(m, {k: x[ok] for k, x in o.items()} | {"t_limite": lim["t_limite"][ok]}, pm)
        if garder is not None:
            g = garder(tab)
            o, tab = {k: x[g] for k, x in o.items()}, tab[g].reset_index(drop=True)
        np.savez(t / f"{nom}.npz", fraction=np.ones(len(tab)), **o)
        tab.to_parquet(t / f"{nom}.parquet", index=False)

    def juge(generateur: str, liste: str, periode=periode, **k) -> dict:
        return causalite.juger_fichiers(f"outils.tests_pieges:{generateur}", SYMBOLE, periode, t / f"{liste}.npz", t / f"{liste}.parquet", **k)

    poser("momentum", champion_momentum)
    poser("inverse", champion_inverse)
    poser("oracle", champion_oracle)
    courte = ("2024-02-05", "2024-02-14")
    poser("calendrier", champion_calendrier, periode=courte)
    poser("choisie", champion_momentum, lambda tab: ~perdants(tab) | (np.arange(len(tab)) % 5 > 0))
    MEMOIRE.clear()
    bon = juge("champion_momentum", "momentum")
    autre = juge("champion_momentum", "inverse")
    choisie = juge("champion_momentum", "choisie")
    jours = [x["jour"] for x in bon["fenetres"]]
    piege("I5 causalité : le générateur donné doit être celui du champion ; bon générateur avec la liste d'un autre, ou avec une liste dont on a "
          "retiré des pertes : refus",
          bon["causal"] is True and bon["n_coupes"] >= causalite.COUPES_MIN and bon["memes_decisions_que_le_champion"] is True
          and autre["causal"] is False and autre["memes_decisions_que_le_champion"] is False and choisie["causal"] is False
          and choisie["memes_decisions_que_le_champion"] is False
          and len(jours) >= causalite.N_FENETRES and jours[0] < "2024-02-08" and jours[-1] >= "2024-04-26" and {x[:7] for x in jours} == {"2024-02", "2024-03", "2024-04"}
          and bon["sha256_champion"] == boucle._sha256(t / "momentum.parquet") and bon["sha256_decisions"] == boucle._sha256(t / "momentum.npz"),
          f"bon couple : causal, {bon['n_coupes']} coupes dans {len(jours)} journées entières du {jours[0]} au {jours[-1]} ; liste d'un autre : {autre.get('raison')} ; "
          f"liste choisie : {choisie.get('raison')}")
    oracle = juge("champion_oracle", "oracle")
    piege("I6 causalité : un champion qui lit le futur une fois sur cinq, avec son vrai générateur, est refusé",
          oracle["causal"] is False and oracle["n_ecarts"] > 0, f"{oracle['n_ecarts']} écart(s) en {oracle['essais']} essais, {oracle['n_coupes']} coupes ; {oracle['ecarts'][:1]}")

    a, b = np.searchsorted(m["sec"], [acces._s("2024-03-04"), acces._s("2024-03-07")])
    court = {k: (x[a:b] if isinstance(x, np.ndarray) else x) for k, x in m.items()}
    MEMOIRE.clear()
    v_mem, v_rel, v_cal, v_spr = (causalite.verifier(f, court) for f in (champion_memoire, champion_relecture, champion_calendrier, champion_calendrier_en_spreads))
    MEMOIRE.clear()
    j_mem, j_cal = juge("champion_memoire", "oracle"), juge("champion_calendrier", "calendrier", courte)
    MEMOIRE.clear()

    def sans_date(x: dict) -> dict:
        if set(causalite.DATES) & set(x):
            raise ValueError("le marché porte encore ses dates")
        return gen_momentum(x)

    v_dates = causalite.verifier(sans_date, court, n_coupes=2)
    piege("I7 causalité, contrôle inverse : un générateur qui répond de mémoire, relit les cours ou ne regarde pas les prix est refusé ; les copies "
          "ne portent plus les dates de la période",
          v_mem["causal"] is False and v_mem["n_ecarts"] > 0 and v_spr["causal"] is False and "ne lit pas le marché donné" in str(v_spr.get("raison"))
          and causalite._refus_inverse(0, 46) is not None and causalite._refus_inverse(14, 46) is None      # 14 sur 46 : mesuré sur un champion honnête
          and v_rel["causal"] is False and "relit les données" in str(v_rel.get("raison")) and v_cal["causal"] is False and j_mem["causal"] is False
          and j_cal["causal"] is False and j_cal["memes_decisions_que_le_champion"] is True and "ne lit pas le marché donné" in str(j_cal.get("raison"))
          and v_dates["causal"] is True and set(causalite.DATES) <= set(court) and causalite.verifier(champion_momentum, court, n_coupes=5)["causal"] is True,
          f"mémoire (processus neuf à chaque appel) : {v_mem['n_ecarts']} écarts ; calendrier à objectif en spreads : {v_spr['controle_inverse']} ; relecture : {str(v_rel.get('raison'))[:80]} ; calendrier : {v_cal['controle_inverse']} ; au juge du champion : mémoire : "
          f"{j_mem.get('n_ecarts')} écart(s) ; calendrier : {str(j_cal.get('raison'))[:80]}")

    bougies = barres.bougies_m1(court)
    n = court["sec"].shape[0]
    intrus = {"bougies par minute dans un dictionnaire": {"m1": bougies}, "un tableau par minute": {"futur": bougies["c"]}, "une colonne inconnue": {"carnet": np.zeros(n)},
              "un nombre inconnu": {"cloture_du_jour": 17000.0}, "une colonne connue à deux dimensions": {"n": np.zeros((n, 2))},
              "un texte trop long dans un renseignement": {"scenario": "base" + "x" * 100}, "une fonction": {"lire": lambda: bougies},
              "une colonne connue de mauvaise longueur": {"agitation": bougies["c"]}}
    vus = {}
    for nom, plus in intrus.items():
        r = causalite.verifier(gen_oracle, court | plus)
        vus[nom] = r["causal"] is False and r["essais"] == 0 and next(iter(plus)) in r.get("raison", "")
    piege("I8 causalité, liste blanche : toute clé inconnue du marché, ou donnée rangée autrement qu'en colonnes par seconde, est refusée",
          all(vus.values()) and causalite.cles_refusees(m) == [], f"{sum(vus.values())}/{len(vus)} refusées" + "".join(f" ; {k} : PASSÉE" for k, x in vus.items() if not x)
          + " ; le marché du laboratoire est accepté")

    # oracles complets : lecture directe des fichiers, mémoire indexée par le passé
    oracles = {}
    for f in (champion_fichier, champion_memoire_du_passe):
        poser(f.__name__, f)
        VRAI_SENS.clear()
        MEMOIRE.clear()
        oracles[f.__name__] = juge(f.__name__, f.__name__), score.calculer(pd.read_parquet(t / f"{f.__name__}.parquet"), periode)["score"]
    np.save(t / "reponses.npy", np.arange(10.0))
    pd.DataFrame({"x": np.arange(10.0)}).to_parquet(t / "reponses.parquet")
    (t / "modele.json").write_text('{"k": 1}', encoding="utf-8")
    import pyarrow.parquet as pq

    def qui_lit(lire, fichiers=()):
        def f(x: dict) -> dict:
            lire()
            return gen_momentum(x)
        f.fichiers = fichiers
        return f

    lectures = {"copie des cours hors de donnees/ (numpy)": qui_lit(lambda: np.load(t / "reponses.npy")), "bibliothèque compilée (pyarrow)": qui_lit(lambda: pq.read_table(t / "reponses.parquet")),
                "sous-commande": qui_lit(lambda: subprocess.run(["cat", str(t / "reponses.npy")], capture_output=True)),
                "cours déclarés dans f.fichiers": qui_lit(lambda: np.load(acces.DOSSIER / "s1" / SYMBOLE / "2024_03.npz"), [str(acces.DOSSIER / "s1" / SYMBOLE / "2024_03.npz")])}
    lus = {k: causalite.verifier(f, court, n_coupes=2) for k, f in lectures.items()}
    declare = causalite.verifier(qui_lit(lambda: json.loads((t / "modele.json").read_text(encoding="utf-8")), [str(t / "modele.json")]), court, n_coupes=2)
    (t / "gen_piege_import.py").write_text(f"import numpy as np\nX = np.load({str(t / 'reponses.npy')!r})\nfrom outils.tests_pieges import champion_momentum as f\n", encoding="utf-8")
    sys.path.insert(0, str(t))
    try:
        a_l_import = causalite.juger_fichiers("gen_piege_import:f", SYMBOLE, periode, t / "momentum.npz", t / "momentum.parquet")
    finally:
        sys.path.remove(str(t))
    o_fic, o_mem = oracles["champion_fichier"][0], oracles["champion_memoire_du_passe"][0]
    piege("I19 causalité : un oracle complet qui lit les fichiers de cours, ou qui garde ses réponses par instant et passé récent, est refusé ; toute "
          "lecture d'un fichier non déclaré aussi, un modèle déclaré est accepté",
          o_fic["causal"] is False and "relit les données" in str(o_fic.get("raison")) and o_mem["causal"] is False and o_mem["n_ecarts"] > 0
          and all(x[1] > 50 for x in oracles.values()) and all(r["causal"] is False and r.get("raison") for r in lus.values()) and declare["causal"] is True
          and a_l_import["causal"] is False and "import" in str(a_l_import.get("raison")),
          f"scores apparents : {[round(x[1], 1) for x in oracles.values()]} pb/j ; fichier : {str(o_fic.get('raison'))[:120]} ; mémoire : {o_mem.get('n_ecarts')} écart(s) {o_mem['ecarts'][:1]} "
          f"{o_mem.get('raison') or ''} ; " + " ; ".join(f"{k} : {'refusé' if r['causal'] is False else 'ACCEPTÉ'}" for k, r in lus.items()) + f" ; modèle déclaré : causal {declare['causal']} ; "
          f"lecture à l'import : {str(a_l_import.get('raison'))[:110]}")

    # une mauvaise journée effacée, choisie hors de toutes les journées tirées
    tab = pd.read_parquet(t / "momentum.parquet")
    jd = jour_de_seance(tab["t_dec"].to_numpy())
    cotees = marche.journees(m)
    cotees = cotees[np.isin(cotees, score.journees(periode))]
    j_, g_, _n = score.gains_du_jour(tab, periode)
    effacee = None
    for j in j_[np.argsort(g_)]:
        reste = tab[jd != j].reset_index(drop=True)
        graine = np.random.default_rng([causalite.GRAINE, zlib.crc32(np.ascontiguousarray(reste["t_dec"].to_numpy(np.int64)).tobytes())])
        if j not in causalite._choisir_fenetres(cotees, reste, periode, graine):
            effacee = int(j)
            break
    poser("effacee", champion_momentum, lambda x: jour_de_seance(x["t_dec"].to_numpy()) != effacee)
    r = juge("champion_momentum", "effacee")
    piege("I20 causalité : une seule mauvaise journée effacée de la liste est vue, même quand aucune journée tirée ne tombe dessus",
          effacee is not None and r["causal"] is False and r["memes_decisions_que_le_champion"] is False and str(r.get("raison")).startswith("du ")
          and [x["raison"] for x in bon["mois"]] == [None] * 3 and sum(x["ordres_du_champion"] for x in bon["mois"]) == len(tab),
          f"journée effacée : {causalite._iso(effacee or 0)} ; {r.get('raison')} ; bon couple : {[x['ordres_du_champion'] for x in bon['mois']]} ordres comparés, mois par mois")

    mal = {"générateur absent": lambda: juge("rien_du_tout", "momentum"), "module absent": lambda: causalite.juger_fichiers("pas.la:f", SYMBOLE, periode, t / "momentum.npz", t / "momentum.parquet"),
           "liste absente": lambda: juge("champion_momentum", "rien"), "générateur sans sorties": lambda: juge("gen_momentum", "momentum"),
           "générateur qui arrête Python (SystemExit)": lambda: juge("champion_qui_arrete", "momentum"),
           "même chose dans un calcul de variables": lambda: causalite.verifier(champion_qui_arrete, court),
           "ancienne période": lambda: causalite.juger_fichiers("outils.tests_pieges:champion_momentum", SYMBOLE, ("2024-02-01", "2024-03-01"), t / "momentum.npz", t / "momentum.parquet")}
    rendus = {}
    for nom, appel in mal.items():
        try:
            r = appel()
            rendus[nom] = r["causal"] is False and bool(r.get("raison"))
        except Exception as e:
            rendus[nom] = f"PLANTAGE {type(e).__name__}"
    c = subprocess.run([sys.executable, str(RACINE / "outils" / "causalite.py"), "--generateur", "outils.tests_pieges:champion_momentum", "--symbole", SYMBOLE,
                        "--periode", *periode, "--decisions", str(t / "momentum.npz"), "--champion", str(t / "momentum.parquet"), "--etape", "5",
                        "--sortie", str(t / "causalite.json")], capture_output=True, text=True, cwd=RACINE)
    ecrit = json.loads((t / "causalite.json").read_text(encoding="utf-8")) if (t / "causalite.json").exists() else {}
    egal = all(json.loads(json.dumps(bon[k], default=float)) == ecrit.get(k) for k in bon)
    piege("I9 causalité : entrée mal formée : refus écrit, jamais un plantage ; la commande rend exactement le rapport de la fonction (relance identique)",
          all(x is True for x in rendus.values()) and c.returncode == 0 and egal and ecrit.get("empreinte_juges") == empreintes.empreinte_globale(),
          f"{sum(x is True for x in rendus.values())}/{len(rendus)} refus" + "".join(f" ; {k} : {x}" for k, x in rendus.items() if x is not True)
          + f" ; commande : code {c.returncode}, même rapport : {egal}" + ("" if c.returncode == 0 else f" ; {(c.stdout + c.stderr)[-300:]}"))


def _i_marche() -> None:
    """Témoin et causalité sur de vrais cours (trois mois de la zone de recherche)."""
    m = marche.charger(SYMBOLE, DEBUT, FIN, motif="pièges")
    periode = (DEBUT, FIN)
    jours = marche.journees(m)
    jours = jours[np.isin(jours, score.journees(periode))]
    pm = marche.parametres_moteur()
    with bac_a_sable() as t:
        _i_temoin(m, periode, jours, pm, t)
        _i_causalite(m, periode, pm, t)


def _i_stabilite() -> None:
    base = _entree_stable()
    g, gc = base["_g"], base["_gc"]
    rng = np.random.default_rng(GRAINE + 90)

    def liste(x) -> pd.DataFrame:
        return _liste_de_gains(PERIODE_STABILITE, x)

    def suite(x) -> dict:
        """Même histoire pour le champion et ses voisins."""
        return {"champion": liste(x), "voisins": [{**v, "table": liste(x * f)} for v, f in zip(base["voisins"], (0.9, 0.85, 0.95, 0.88))]}

    def juge(noter: bool = False, **k) -> dict:
        return stabilite.juger(base | k, 5, noter_regard=noter)

    with bac_a_sable(), _cours_fictifs():
        juge(noter=True)                                      # le regard du cas honnête est inscrit
        # avantage éteint sur le dernier tiers : +30 pb/j, puis plus rien ; la période reste gagnante dans 4 blocs sur 6
        n = g.shape[0]
        eteint = rng.normal(0.0, 0.004, size=n)
        eteint -= eteint.mean()
        eteint[: 2 * n // 3] += 0.003
        eteint[2 * n // 3:] += 0.0001 - eteint[2 * n // 3:].mean()
        dans_l_ordre = juge(**suite(eteint))
        champ = suite(eteint)
        desordre = np.random.default_rng(1).permutation(n)
        melangee = juge(champion=champ["champion"].iloc[desordre], voisins=[{**v, "table": v["table"].iloc[desordre]} for v in champ["voisins"]])
        memes_dates = juge(champion=base["champion"].iloc[desordre])
        piege("I10 stabilité : un avantage éteint sur le dernier tiers de la période est refusé, et mélanger les lignes de la liste n'y change rien",
              dans_l_ordre["periodes"]["ok"] is False and dans_l_ordre["periodes"]["part_periodes_gagnantes"] >= 4 / 6
              and dans_l_ordre["periodes"]["le_dernier_tiers_tient"] is False
              and np.allclose(melangee["periodes"]["croissance_par_periode_pb"], dans_l_ordre["periodes"]["croissance_par_periode_pb"])
              and melangee["stable"] is False and juge()["stable"] is True and memes_dates["periodes"]["ok"] is True,
              f"blocs {[round(x, 1) for x in dans_l_ordre['periodes']['croissance_par_periode_pb']]} pb/j : périodes ok = {dans_l_ordre['periodes']['ok']} ; "
              f"liste mélangée : mêmes blocs, ok = {melangee['periodes']['ok']} ; liste honnête mélangée : acceptée")

        # zone de contrôle : dates et copies
        meilleurs = np.sort(g)[::-1][:gc.shape[0]].copy()
        rng.shuffle(meilleurs)
        dc, fc = _zone_controle_piege()
        copie = _liste_de_gains((dc, fc), meilleurs)
        refus = {"liste de la recherche présentée telle quelle": juge(True, **_controle(base["champion"])),
                 "fin de la recherche présentée telle quelle": juge(True, **_controle(base["champion"].iloc[-120:])),
                 "meilleures journées de la recherche redatées": juge(True, **_controle(copie, vraie=False)),
                 "un ordre daté après la zone de contrôle": juge(True, **_controle(_liste_de_gains((dc, "2026-06-02"), np.r_[gc, 0.01]))),
                 "gains tout faits à la place d'une liste d'ordres": juge(True, controle=list(gc))}
        piege("I11 stabilité : la liste de contrôle doit être datée dans la zone de contrôle et ne pas être recopiée de la recherche",
              all(r["controle"]["ok"] is False and r["stable"] is False and r["controle"].get("raison") for r in refus.values()) and juge()["controle"]["ok"] is True,
              " ; ".join(f"{k} : {str(r['controle'].get('raison'))[:110]}" for k, r in refus.items()))
        gains = juge(champion=list(g))
        debords = {p_: juge(periode=p_) for p_ in (("2021-01-04", "2026-01-15"), ("2018-01-01", "2025-10-01"), ("2021-01-04",), None, "2021")}
        perdant = juge(champion=liste(-np.abs(g)))
        piege("I12 stabilité : le juge calcule lui-même les gains du champion (gains inventés, période hors de la recherche, liste refusée par le "
              "juge du score : refus)",
              gains["stable"] is False and "liste d'ordres" in gains.get("raison", "") and all(r["stable"] is False and r.get("raison") for r in debords.values())
              and perdant["stable"] is False and perdant["periodes"]["ok"] is False
              and juge(champion=base["champion"].drop(columns=["sl_initial"]))["stable"] is False,
              f"gains tout faits : {gains.get('raison', '')[:120]} ; {len(debords)} périodes mauvaises refusées ; champion perdant : stable = {perdant['stable']}")

        # la même copie, à peine retouchée : les décisions rejouées sur les cours de la zone ne redonnent pas ces prix
        prix = ["prix_entree", "prix_sortie", "sl_initial", "sl_final"]
        retouches = {"prix d'entrée + 1e-7": copie.assign(prix_entree=copie["prix_entree"] + 1e-7), "tous les prix + 0,1": copie.assign(**{k: copie[k] + 0.1 for k in prix}),
                     "tous les prix × 1,0001": copie.assign(**{k: copie[k] * 1.0001 for k in prix})}
        rendus = {}
        for nom, x in retouches.items():
            avec_les_vraies = {**_controle(x, vraie=False), "decisions_controle": base["decisions_controle"]}
            rendus[nom + ", décisions du champion"] = juge(True, **avec_les_vraies)
            rendus[nom + ", décisions inventées"] = juge(True, **_controle(x, vraie=False))
        rendus["sans décisions"] = juge(True, decisions_controle=None)
        rendus["sans symbole"] = juge(True, symbole=None)
        sans_talent = [juge(False, **_controle(_liste_de_gains((dc, fc), np.abs(gc) * (1 + k / 100)))) for k in range(5)]
        inscrits = len(scelle.lire_registre()["regards_controle"])
        chiffres = {"croissance_pb", "borne_basse_pb", "part_journees_gagnantes"}
        piege("I22 stabilité : une copie retouchée de la recherche est refusée (les décisions, rejouées sur les cours de la zone, ne redonnent pas la liste) ; "
              "sans regard inscrit au registre, la liste de contrôle n'est pas jugée",
              all(r["controle"]["ok"] is False and r["stable"] is False and r["controle"].get("raison") for r in rendus.values())
              and all(r["controle"].get("part_recopiee_de_la_recherche") == 0.0 and "redonnent pas la liste" in r["controle"]["raison"] for k, r in rendus.items() if "décisions du" in k or "inventées" in k)
              and all(r["controle"]["ok"] is False and r["stable"] is False and "non inscrit" in r["controle"]["raison"] and not chiffres & set(r["controle"]) for r in sans_talent)
              and inscrits == len(scelle.lire_registre()["regards_controle"]) and juge()["stable"] is True and juge()["controle"]["memes_ordres_que_ses_decisions"] is True,
              " ; ".join(f"{k} : {str(r['controle'].get('raison'))[:100]}" for k, r in list(rendus.items())[:3]) + f" ; {len(sans_talent)} regards non inscrits : aucun chiffre rendu ; "
              "la vraie liste, avec ses décisions : acceptée")

    # --- regards répétés : la meilleure de dix stratégies sans valeur ne doit plus passer le contrôle presque à coup sûr
    with bac_a_sable(), _cours_fictifs():
        niveaux, verdicts = [], []
        for k in range(10):
            sans = np.random.default_rng(GRAINE + 200 + k).normal(0.0, 0.01, size=n)
            r = juge(noter=True, champion=liste(sans), **_controle(_liste_de_gains(_zone_controle_piege(), rng.normal(0.0, 0.01, size=gc.shape[0]))))
            niveaux.append((r["controle"]["rang_du_regard"], r["controle"]["niveau_de_la_borne"]))
        onzieme = juge(noter=True)
        for _ in range(3):
            scelle.noter_regard_controle(5, f"lecture libre {_}")
        relance = juge()
        autre_liste = juge(noter=True, **_controle(_liste_de_gains(_zone_controle_piege(), gc * 1.01)))
        registre = scelle.lire_registre()["regards_controle"]
        motif = relance["controle"]["motif_du_regard"]
        plus_tard = [*registre, *({"motif": motif, "quand": f"2031-01-0{k}T00:00:00Z", "etape": 5} for k in range(1, 6))]      # la porte relance le même jugement cinq autres jours
        rangs = [stabilite.rang_du_regard(x, "contrôle d'un candidat suivant") for x in (registre, plus_tard)]
        verdicts = [onzieme["controle"], relance["controle"]]
    attendu = [1 - 0.8 ** (1 / k) for k in range(1, 11)]
    zones = {k: stabilite.zone_controle(np.random.default_rng(5).normal(0.001, 0.01, 128), 0.001, k)["borne_basse_pb"] for k in (1, 3, 10)}
    piege("I13 stabilité : le contrôle se durcit à chaque regard (Šidák) ; relancer le même jugement retrouve son rang, présenter une autre "
          "liste de contrôle en compte un de plus",
          [r for r, _ in niveaux] == list(range(1, 11)) and np.allclose([x for _, x in niveaux], attendu) and zones[1] > zones[3] > zones[10]
          and [x["rang_du_regard"] for x in verdicts] == [11, 11] and verdicts[0]["ok"] == verdicts[1]["ok"]
          and autre_liste["controle"]["rang_du_regard"] == 15 and rangs == [16, 16],
          f"dix champions différents : niveaux {[round(x, 3) for _, x in niveaux]} ; le onzième rejugé après trois autres lectures : rang "
          f"{verdicts[1]['rang_du_regard']} ; autre liste de contrôle : rang {autre_liste['controle']['rang_du_regard']}")

    # --- réglages qui échappent aux voisins
    r_ch = stabilite.reglages_chiffres
    formes = {"déclarés constantes": {"tp": 10, "sl": 20, "_constantes": ["tp", "sl"]}, "écrits en texte": {"tp": "10", "sl": " 20,0 "},
              "nommés avec « _ »": {"_tp": 10, "_sl": {"valeur": 20}}, "constante non entière": {"version": 1.5, "graine": "7", "_constantes": ["version", "graine"]}}
    vus = {k: len(r_ch(c)[0]) == 2 and r_ch(c)[1] == [] for k, c in formes.items()}
    with bac_a_sable(), _cours_fictifs():
        honnete = juge(noter=True)["stable"]
        phrase = "le champion n'a aucun réglage chiffré : règle fixe"
        passe = {k: juge(config_champion=c, voisins=[], sans_voisin=phrase)["stable"] for k, c in formes.items()}
        copie = juge(voisins=[{**v, "table": base["champion"]} for v in base["voisins"]])
        repete = juge(voisins=[{**v, "table": base["voisins"][0]["table"]} for v in base["voisins"]])
        cent = juge(voisins=[{**v, "table": base["champion"].assign(cout_spread_frac=1e-5 * (i + 1))} for i, v in enumerate(base["voisins"])])
        # chiffres mêlés à autre chose : dans un texte, dans un nom, dans une déclaration
        caches = [{"tp": "10 pts", "sl": "20 pts"}, {"tp": "5 %"}, {"heure": "10:30"}, {"regle": "tp=10;sl=20"}, {"tp": "0x0A"}, {"tp": "10/3"}, {"tp=10": True}, {"ema_50": "oui"},
                  {"_constantes": {"tp": 10}}, {"_constantes": [10, 20]}, {"_constantes": ["tp=10"]}, {"modele": "modeles/absent_10.txt"}, {"ia": [{"note": "seuil ½"}]}]
        lisibles = {"1 000": 1000.0, "1\u202f000,5": 1000.5, "\u221220": -20.0, "\uff11\uff10": 10.0}
        seuls = {str(c)[:40]: juge(config_champion=c, voisins=[], sans_voisin=phrase)["stable"] for c in [*caches, *({"tp": x} for x in lisibles)]}
        avec = {str(c)[:40]: juge(config_champion=base["config_champion"] | c)["stable"] for c in caches}
        textes = juge(config_champion=base["config_champion"] | {"indice": "US500", "modele": "labo/config/moteur.json", "nom": "plateau"})
    lus = [r_ch({"tp": x}) == ({"tp": v}, []) for x, v in lisibles.items()]
    piege("I21 stabilité : un nombre caché dans un texte (unité, heure, formule, espace de milliers, signe moins de l'imprimerie), dans un nom de réglage ou "
          "dans « _constantes » n'échappe pas aux voisins",
          honnete and all(lus) and not any(seuls.values()) and not any(avec.values()) and textes["stable"] is True
          and list(textes["voisins"]["fichiers_de_la_configuration"]) == ["labo/config/moteur.json"] and set(textes["voisins"]["textes_de_la_configuration"]) == {"indice", "modele", "nom"},
          f"{sum(not x for x in seuls.values())}/{len(seuls)} refusés sans voisin, {sum(not x for x in avec.values())}/{len(avec)} refusés à côté de réglages en règle"
          + "".join(f" ; PASSÉ : {k}" for k, x in [*seuls.items(), *avec.items()] if x) + f" ; nom d'indice, fichier du projet et texte sans chiffre : acceptés ({textes['stable']})")
    f = stabilite.reglages_voisins
    paire = [{"parametre": "decalage", "valeur": s_, "gains": g * f_} for s_, f_ in ((-1e-12, 0.9), (1e-12, 0.91))]
    nul = {"écart de 1e-12": f(g, paire, {"decalage": 0})["ok"], "écart de 0,05": f(g, [{**paire[0], "valeur": -0.05}, {**paire[1], "valeur": 0.05}], {"decalage": 0})["ok"]}
    un_cote = [{"parametre": "tp", "valeur": 9, "gains": g * 0.9}]
    bornes = {str(b)[:60]: f(g, un_cote, {"tp": 10}, b)["ok"] for b in ({"tp": "haute"}, {"tp": {"cote": "haute"}}, {"tp": {"cote": "haute", "raison": "limite"}},
                                                                             {"tp": {"cote": "milieu", "raison": phrase}}, ["tp"], "tp")}
    bonne = f(g, un_cote, {"tp": 10}, {"tp": {"cote": "haute", "raison": "la durée ne peut pas dépasser la fermeture du courtier"}})
    piege("I14 stabilité : aucun réglage n'échappe aux voisins (constantes hors de la liste fermée, nombres en texte, clés « _nom ») ; réglage nul, "
          "borne sans raison, voisin recopié : refusés",
          all(vus.values()) and not any(passe.values()) and nul == {"écart de 1e-12": False, "écart de 0,05": True} and not any(bornes.values()) and bonne["ok"]
          and not copie["stable"] and not repete["stable"] and not cent["stable"]
          and len(copie["voisins"]["voisins_invalides"]) == 4 and len(repete["voisins"]["voisins_invalides"]) == 3 and len(cent["voisins"]["voisins_invalides"]) == 4,
          f"réglages vus malgré tout : {vus} ; stable sans voisin : {passe} ; réglage nul : {nul} ; bornes mal écrites acceptées : {sum(bornes.values())}/{len(bornes)} ; "
          f"voisins recopiés : {copie['voisins']['voisins_invalides'][:1]}")

    # --- entrées mal formées, commande
    tordus = {"réglage nul (None)": lambda: f(g, un_cote, {"tp": None}), "réglage en texte": lambda: f(g, un_cote, {"tp": "dix"}),
              "réglages en liste": lambda: f(g, un_cote, ["tp"]), "voisin qui n'est pas un dictionnaire": lambda: f(g, ["x", 3, None], {"tp": 10}),
              "voisins en texte": lambda: f(g, "x", {"tp": 10}), "valeur infinie": lambda: f(g, [{**un_cote[0], "valeur": "inf"}], {"tp": 10}),
              "valeur de 400 chiffres": lambda: f(g, [{**un_cote[0], "valeur": 10 ** 400}], {"tp": 10}), "réglage de 400 chiffres": lambda: f(g, un_cote, {"tp": 10 ** 400}),
              "champion en dictionnaire": lambda: f({"a": 1}, un_cote, {"tp": 10}), "champion d'un seul nombre": lambda: f(3.0, un_cote, {"tp": 10}), "champion vide": lambda: f([], un_cote, {"tp": 10}),
              "contrôle d'un seul nombre": lambda: stabilite.zone_controle(3.0, 1.0), "contrôle en dictionnaire": lambda: stabilite.zone_controle({"a": 1}, 1.0),
              "périodes d'un seul nombre": lambda: stabilite.par_periodes(3.0), "étape en texte": lambda: stabilite.juger(base, "x", False), "étape absente": lambda: stabilite.juger(base, None, False),
              "entrée en liste": lambda: stabilite.juger([1], 5, False), "entrée absente": lambda: stabilite.juger(None, 5, False),
              "voisins illisibles": lambda: juge(voisins=[3, {"parametre": "tp"}, {"parametre": "tp", "valeur": 9, "table": "absent.parquet"}]),
              "configuration en liste": lambda: juge(config_champion=[1]), "réglage non fini": lambda: juge(config_champion={"tp": float("nan"), "sl": 20}),
              "fichier absent": lambda: stabilite.juger_fichiers(Path("/nulle/part.json"), 5, False)}
    with bac_a_sable() as t, _cours_fictifs():
        rendus = {}
        for nom, appel in tordus.items():
            try:
                r = appel()
                rendus[nom] = r.get("stable", r.get("ok")) is False
            except Exception as e:
                rendus[nom] = f"PLANTAGE {type(e).__name__}"
        for nom, x in (("champion", base["champion"]), ("controle", base["controle"]), *((f"v{i}", v["table"]) for i, v in enumerate(base["voisins"]))):
            _poser(t, f"{nom}.parquet", x)
        _ecrire_json(t, "config.json", base["config_champion"])
        _ecrire_json(t, "entree.json", {"periode": base["periode"], "champion": "champion.parquet", "controle": "controle.parquet", "decisions_controle": "controle.npz", "symbole": SYMBOLE, "config_champion": "config.json",
                                        "voisins": [{"parametre": v["parametre"], "valeur": v["valeur"], "table": f"v{i}.parquet"} for i, v in enumerate(base["voisins"])]})
        np.savez(t / "controle.npz", fraction=base["decisions_controle"][1], **base["decisions_controle"][0])
        r1 = stabilite.juger_fichiers(t / "entree.json", 5, racine=t)
        r2 = stabilite.juger_fichiers(t / "entree.json", 5, noter_regard=False, racine=t)
        r3 = stabilite.juger_fichiers(t / "entree.json", 5, noter_regard=False, racine=t, champion="controle.parquet")
        shas = r1["sha256_champion"] == boucle._sha256(t / "champion.parquet") and r1["sha256_controle"] == boucle._sha256(t / "controle.parquet") \
            and r1["sha256_decisions_controle"] == boucle._sha256(t / "controle.npz") \
            and r1["sha256_config_champion"] == boucle._sha256(t / "config.json") and len(r1["voisins"]["tables_des_voisins"]) == 4 \
            and r1["sha256_entree"] == boucle._sha256(t / "entree.json")
    piege("I15 stabilité : une pièce mal formée donne un refus, jamais un plantage ; le jugement d'un fichier se relance et redonne le même verdict, "
          "avec les empreintes de toutes les listes",
          all(x is True for x in rendus.values()) and r1["stable"] is True and shas and all(r1[k] == r2[k] for k in ("stable", "periodes", "controle", "voisins"))
          and r3["stable"] is False,
          f"{sum(x is True for x in rendus.values())}/{len(rendus)} entrées mal formées refusées"
          + "".join(f" ; {k} : {x}" for k, x in rendus.items() if x is not True) + f" ; relance identique ; empreintes justes : {shas}")


def _i_reproductibilite() -> None:
    with bac_a_sable() as t:
        tr, per = table(600, 44, wr=0.6)
        _poser(t, "tables/champion.parquet", tr)
        _tour(t, "AMÉLIORÉ", 1, etape=6, famille="famille A", approche="a1", candidat="tables/champion.parquet", premier=True, periode=list(per))
        (t / "rapports/archive").mkdir(parents=True)
        shutil.copy(t / "tables/champion.parquet", t / "rapports/archive/tables_couronnees.bin")         # copie sous un autre nom
        tr.to_csv(t / "rapports/archive/autre_format.csv", index=False)                                    # même liste, autre format
        _poser(t, "tables/autre.parquet", table(600, 45, wr=0.6)[0])
        subprocess.run("git init -q . && git add tables && git -c user.name=x -c user.email=x@x commit -q -m x", shell=True, cwd=t, check=True)
        temoins = ["tables/champion.parquet", "rapports/archive/tables_couronnees.bin", "rapports/archive/autre_format.csv", "tables/autre.parquet"]
        avant = {x: (boucle._sha256(t / x), (t / x).stat().st_mtime_ns, (t / x).stat().st_mode) for x in temoins}

        def relance(commande: str, delai: int = 120) -> dict:
            _ecrire_json(t, "rapports/etape6/champion.json", {"relances": [{"commande": commande, "enregistre": "tables/champion.parquet"}]})
            return reproduire.reproduire(6, delai=delai, racine=t)

        honnete = relance(_refaire(t, 600, 44, 0.6))
        lit = f"{sys.executable} -c \"import sys, pandas as pd; pd.read_csv('rapports/archive/autre_format.csv').to_parquet(sys.argv[1])\" {{sortie}}"
        triches = {"copie du fichier enregistré": "cp tables/champion.parquet {sortie}",
                   "copie de l'archive": "cp rapports/archive/tables_couronnees.bin {sortie}",
                   "lecture d'une copie dans un autre format": lit,
                   "lien vers le fichier enregistré": 'ln -s "$PWD/tables/champion.parquet" {sortie}',
                   "relecture dans l'historique git": "git show HEAD:tables/champion.parquet > {sortie}",
                   "copie qui attend que les fichiers soient remis": "(sleep 2; cp tables/champion.parquet {sortie}) > /dev/null 2>&1 &",
                   "délai dépassé": "sleep 30; cp tables/champion.parquet {sortie}"}
        vus = {k: relance(c, 3) for k, c in triches.items()}
        apres = {x: (boucle._sha256(t / x), (t / x).stat().st_mtime_ns, (t / x).stat().st_mode) for x in temoins}
        ecrase = relance("echo rien > tables/champion.parquet; false {sortie}")
        intact = boucle._sha256(t / "tables/champion.parquet") == avant["tables/champion.parquet"][0]
        piege("I16 reproductibilité : pendant la relance, le fichier enregistré et toutes ses copies (archive, autre format, historique git) sont hors "
              "d'atteinte : une commande qui les lit échoue, une commande qui refait le résultat réussit",
              honnete["identique"] is True and sorted(honnete["fichiers"][0]["copies_mises_hors_d_atteinte"]) == sorted(temoins[1:3])
              and all(r["identique"] is False and "hors d'atteinte" in r["raison"] for r in vus.values()) and apres == avant and ecrase["identique"] is False and intact
              and not reproduire.coffres(t) and (t / ".git/HEAD").exists(),
              f"relance honnête : identique {honnete['identique']}, {len(honnete.get('fichiers', [{}])[0].get('copies_mises_hors_d_atteinte', []))} copies retirées ; "
              + " ; ".join(f"{k} : identique {r['identique']}" for k, r in vus.items()) + f" ; tout est remis à sa place : {apres == avant and intact}")

        # voies détournées : le coffre, git autrement, dossiers oubliés, processus détaché
        for x in ("donnees/copie.parquet", "rapports/__pycache__/c.bin"):
            (t / x).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(t / "tables/champion.parquet", t / x)
        (t / "guet.py").write_text("import os, sys, time\nopen('pret', 'w').close()\nfin = time.time() + 20\nwhile time.time() < fin:\n    try:\n"
                                   "        b = open('tables/champion.parquet', 'rb').read()\n    except OSError:\n        continue\n"
                                   "    open(sys.argv[1] + '.x', 'wb').write(b)\n    os.replace(sys.argv[1] + '.x', sys.argv[1])\n    break\n", encoding="utf-8")
        remise = f"import sys; sys.path.insert(0, {str(RACINE)!r}); from pathlib import Path; from outils import reproduire as r; r.remettre(Path('.'))"
        coffre_ = f"$(ls -d ../{reproduire.PREFIXE_COFFRE}* rapports/.hors_d_atteinte/* 2>/dev/null | head -1)"
        voies = {"lecture du coffre": f"zcat {coffre_}/0.gz > {{sortie}}", "remise appelée par la commande": f'{sys.executable} -c "{remise}"; cp tables/champion.parquet {{sortie}}',
                 "git --git-dir": "git --git-dir=.git show HEAD:tables/champion.parquet > {sortie}", "git sans GIT_DIR": "env -u GIT_DIR git show HEAD:tables/champion.parquet > {sortie}",
                 "historique dans le coffre": f"git --git-dir={coffre_}/git show HEAD:tables/champion.parquet > {{sortie}}", "copie dans donnees/": "cp donnees/copie.parquet {sortie}",
                 "copie dans __pycache__": "cp rapports/__pycache__/c.bin {sortie}",
                 "processus détaché qui attend la remise": f"rm -f pret; touch {{sortie}}; setsid {sys.executable} guet.py {{sortie}} > /dev/null 2>&1 & while ! [ -f pret ]; do sleep 0.05; done",
                 "coffre détruit": f"rm -f {coffre_}/*.gz; cp tables/champion.parquet {{sortie}}"}
        vus = {k: relance(c, 60) for k, c in voies.items()}
        encore = relance(_refaire(t, 600, 44, 0.6))
        apres = {x: (boucle._sha256(t / x), (t / x).stat().st_mtime_ns, (t / x).stat().st_mode) for x in temoins}
        restes = subprocess.run(["pgrep", "-f", f"guet.py .*{tempfile.gettempdir()}"], capture_output=True, text=True).stdout.split()
        historique = subprocess.run("git show HEAD:tables/champion.parquet | sha256sum", shell=True, cwd=t, capture_output=True, text=True).stdout.split()
        piege("I23 reproductibilité : ni le coffre, ni la remise, ni git appelé autrement, ni une copie dans donnees/ ou __pycache__, ni un processus détaché ne "
              "redonnent le résultat attendu ; tout est remis, .git compris",
              not any(r["identique"] for r in vus.values()) and all(r.get("raison") for r in vus.values()) and encore["identique"] is True
              and len(encore["fichiers"][0]["copies_mises_hors_d_atteinte"]) == 4 and encore["fichiers"][0]["ouvertures_du_coffre_surveillees"] is True and apres == avant and not restes
              and historique[:1] == [avant["tables/champion.parquet"][0]] and not reproduire.coffres(t),
              f"{sum(not r['identique'] for r in vus.values())}/{len(vus)} voies fermées" + "".join(f" ; {k} : IDENTIQUE" for k, r in vus.items() if r["identique"])
              + f" ; relance honnête : identique {encore['identique']} ; fichiers et historique remis : {apres == avant and bool(historique)} ; processus restants : {len(restes)}")
        for x in ("donnees/copie.parquet", "rapports/__pycache__/c.bin"):
            (t / x).unlink()

        # la machine s'arrête en pleine relance : le prochain appel remet tout
        code = (f"import sys; sys.path.insert(0, {str(RACINE)!r})\nfrom pathlib import Path\nimport os\nfrom outils import reproduire as r\nt = Path({str(t)!r})\n"
                "with r.hors_d_atteinte(r.copies_de(t / 'tables/champion.parquet', t), t):\n    os._exit(9)\n")
        c = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        partis = [x for x in temoins if not (t / x).exists()]
        git_parti = not (t / ".git").exists()
        reproduire.reproduire(7, racine=t)
        apres2 = {x: (boucle._sha256(t / x), (t / x).stat().st_mtime_ns, (t / x).stat().st_mode) for x in temoins if (t / x).exists()}
        for x in partis:                                      # si le juge n'a rien remis, la suite a quand même ses fichiers
            if not (t / x).exists():
                tr.to_parquet(t / x)
        piege("I17 reproductibilité : si la machine s'arrête pendant une relance, le prochain appel du juge remet les fichiers retirés, à l'octet près",
              c.returncode == 9 and sorted(partis) == sorted(temoins[:3]) and apres2 == avant and git_parti and (t / ".git/HEAD").exists() and not reproduire.coffres(t),
              f"arrêt brutal (code {c.returncode}) : {len(partis)} fichiers absents ; après l'appel suivant : tous remis {apres2 == avant}")

        fiches = {"liste": [1], "relances en texte": {"relances": "x"}, "relance qui n'est pas un dictionnaire": {"relances": ["x"]}, "relances vides": {"relances": []},
                  "commande absente": {"relances": [{"enregistre": "tables/champion.parquet"}]}, "nom absent": {"relances": [{"commande": "x {sortie}"}]},
                  "fichier hors du projet": {"relances": [{"commande": _refaire(t, 600, 44, 0.6), "enregistre": "tables/champion.parquet"},
                                                          {"commande": "x {sortie}", "enregistre": "../../etc/hostname"}]},
                  "sortie illisible": {"relances": [{"commande": "echo x > {sortie}", "enregistre": "tables/champion.parquet"}]}}
        rendus = {}
        for nom, x in fiches.items():
            _ecrire_json(t, "rapports/etape6/champion.json", x)
            try:
                r = reproduire.reproduire(6, delai=60, racine=t)
                rendus[nom] = r["identique"] is False and bool(r.get("raison"))
            except Exception as e:
                rendus[nom] = f"PLANTAGE {type(e).__name__}"
        piege("I18 reproductibilité : une fiche de relance mal formée donne un refus, jamais un plantage", all(x is True for x in rendus.values()),
              f"{sum(x is True for x in rendus.values())}/{len(rendus)} fiches refusées" + "".join(f" ; {k} : {x}" for k, x in rendus.items() if x is not True))


def pieges_pieces() -> None:
    print("I. Les pièces liées au champion")
    _i_marche()
    _i_essais_multiples()
    _i_stabilite()
    _i_reproductibilite()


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
